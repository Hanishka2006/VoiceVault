from datetime import datetime, timedelta
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from utils.helpers import format_inr, get_text


def render_dashboard(tx_df, sub_df, rem_df):
    lang = st.session_state.get("language", "English")
    today = datetime.now()

    # Header Welcome Bar
    col_head, col_date = st.columns([3, 1])
    with col_head:
        st.markdown(f"## {get_text(lang, 'greeting')}")
        st.caption(get_text(lang, "subtitle"))
    with col_date:
        st.markdown(
            f"<div style='text-align:right; padding-top:12px;'>"
            f"<span class='badge-purple'>📅 {today.strftime('%d %b %Y, %A')}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

    # Empty State Guard
    if tx_df.empty:
        st.info("Your VoiceVault ledger is currently empty. Go to **Import Statements** in the left sidebar to upload a bank PDF or stream live SMS alerts.")
        return

    # Period Selector so older statement months (like Sept 2026) never show ₹0
    available_months = sorted(tx_df["tx_date"].str.slice(0, 7).unique().tolist(), reverse=True)
    filter_options = ["All Imported Transactions"] + [f"Statement Month: {m}" for m in available_months] + ["Last 30 Days"]

    f_col1, f_col2 = st.columns([2, 3])
    with f_col1:
        selected_window = st.selectbox("📅 Dashboard Period", filter_options, index=0)

    debits_all = tx_df[tx_df["tx_type"] == "DEBIT"] if "tx_type" in tx_df.columns else tx_df
    credits_all = tx_df[tx_df["tx_type"] == "CREDIT"] if "tx_type" in tx_df.columns else tx_df.iloc[0:0]

    if selected_window == "All Imported Transactions":
        active_df = tx_df.copy()
        active_debits = debits_all.copy()
        active_credits = credits_all.copy()
        period_sub = f"{tx_df['tx_date'].min()} to {tx_df['tx_date'].max()}"
    elif selected_window.startswith("Statement Month: "):
        ym = selected_window.replace("Statement Month: ", "").strip()
        active_df = tx_df[tx_df["tx_date"].str.startswith(ym)]
        active_debits = debits_all[debits_all["tx_date"].str.startswith(ym)]
        active_credits = credits_all[credits_all["tx_date"].str.startswith(ym)]
        period_sub = f"Month {ym}"
    else:
        cutoff_30 = (today.date() - timedelta(days=30)).strftime("%Y-%m-%d")
        active_df = tx_df[tx_df["tx_date"] >= cutoff_30]
        active_debits = debits_all[debits_all["tx_date"] >= cutoff_30]
        active_credits = credits_all[credits_all["tx_date"] >= cutoff_30]
        period_sub = "Rolling 30 Days"

    total_spending = active_debits["amount"].sum()
    total_credits = active_credits["amount"].sum()
    tx_count = len(active_df)

    # Auto-detect recurring candidates from imported data if subscriptions table is empty
    if sub_df.empty:
        auto_mask = active_debits["payment_method"].str.contains("AutoPay|Mandate", case=False, na=False)
        detected_subs = active_debits[auto_mask]["merchant"].nunique()
        sub_label = f"{detected_subs} AutoPay detected"
        sub_val = str(detected_subs)
    else:
        active_subs = sub_df[sub_df["status"] == "Active"]
        sub_val = str(len(active_subs))
        sub_label = f"{format_inr(active_subs['amount'].sum())} billed cycle"

    # Latest available closing balance if present in statement
    latest_bal_series = active_df["balance"].dropna() if "balance" in active_df.columns else []
    latest_balance = float(latest_bal_series.iloc[0]) if len(latest_bal_series) > 0 else total_credits

    # 4 Financial Summary Cards
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Total Spending (Debits)</div>
            <div class="vv-kpi-value">{format_inr(total_spending)}</div>
            <div class="vv-kpi-delta-warn">{period_sub}</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Total Transactions</div>
            <div class="vv-kpi-value">{tx_count}</div>
            <div class="vv-kpi-delta-pos">● {len(active_debits)} Debits • {len(active_credits)} Credits</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Recurring / AutoPay</div>
            <div class="vv-kpi-value">{sub_val}</div>
            <div class="vv-kpi-delta-warn">{sub_label}</div>
        </div>
        """, unsafe_allow_html=True)

    with c4:
        bal_title = "Latest Statement Balance" if len(latest_bal_series) > 0 else "Total Credits Inflow"
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">{bal_title}</div>
            <div class="vv-kpi-value">{format_inr(latest_balance)}</div>
            <div class="vv-kpi-delta-pos">● Verified from ledger</div>
        </div>
        """, unsafe_allow_html=True)

    # Prominent Hero Voice Assistant Section
    st.markdown(f"""
    <div class="vv-voice-hero">
        <span class="badge-purple">🎙️ {get_text(lang, 'lang_badge')}</span>
        <h2 style="margin-top:12px; margin-bottom:4px; font-size:1.85rem;">{get_text(lang, 'ask_heading')}</h2>
        <p style="color:#94A3B8; margin-bottom:6px;">{get_text(lang, 'ask_sub')}</p>
        <div class="vv-mic-orb-wrap">
            <div class="vv-mic-orb">🎙️</div>
        </div>
        <div class="vv-soundwave">
            <div class="vv-bar"></div><div class="vv-bar"></div><div class="vv-bar"></div>
            <div class="vv-bar"></div><div class="vv-bar"></div><div class="vv-bar"></div>
            <div class="vv-bar"></div>
        </div>
        <p style="color:#CBD5E1; font-size:0.92rem; margin-top:8px;">{get_text(lang, 'mic_hint')}</p>
    </div>
    """, unsafe_allow_html=True)

    # Interactive Voice Launch / Text Input Bar
    q_col1, q_col2, q_col3 = st.columns([1.2, 3.5, 1.1])
    with q_col1:
        if st.button("🎙️ Open Voice Studio", use_container_width=True, type="primary"):
            st.session_state["nav_page"] = "Ask My Money"
            st.rerun()
    with q_col2:
        quick_query = st.text_input(
            "Ask a question",
            placeholder="Ask about your imported transactions, e.g., How many times did I send 100 rupees?",
            label_visibility="collapsed",
            key="dash_quick_input",
        )
    with q_col3:
        if st.button("Ask AI →", use_container_width=True):
            if quick_query.strip():
                st.session_state["pending_voice_query"] = quick_query.strip()
                st.session_state["nav_page"] = "Ask My Money"
                st.rerun()

    # Suggested Question Chips
    st.markdown("**Suggested Questions:**")
    suggestions = [
        "Show all my transactions from last month",
        "How many times did I send 100 rupees?",
        "How much money did I spend on food?",
        "Identify my recurring subscriptions",
    ]
    scols = st.columns(4)
    for idx, prompt_text in enumerate(suggestions):
        with scols[idx]:
            if st.button(prompt_text, key=f"sug_{idx}", use_container_width=True):
                st.session_state["pending_voice_query"] = prompt_text
                st.session_state["nav_page"] = "Ask My Money"
                st.rerun()

    st.markdown("---")

    # Spending Overview Charts
    st.markdown("### 📊 Spending Overview")
    ch1, ch2, ch3 = st.columns([1.2, 1.1, 1.1])

    with ch1:
        tx_copy = debits_all.copy()
        tx_copy["Month"] = tx_copy["tx_date"].str.slice(0, 7)
        monthly_grp = tx_copy.groupby("Month", as_index=False)["amount"].sum().sort_values("Month")
        fig_bar = px.bar(
            monthly_grp,
            x="Month",
            y="amount",
            title="Monthly Debits (₹)",
            text_auto=".2s",
            color_discrete_sequence=["#7C3AED"],
        )
        fig_bar.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#E2E8F0",
            height=300,
            margin=dict(l=10, r=10, t=40, b=10),
            xaxis_title="",
            yaxis_title="",
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with ch2:
        cat_grp = active_debits.groupby("category", as_index=False)["amount"].sum()
        fig_donut = px.pie(
            cat_grp,
            names="category",
            values="amount",
            hole=0.58,
            title="Category Share",
            color_discrete_sequence=["#7C3AED", "#3B82F6", "#10B981", "#F59E0B", "#EC4899", "#6366F1"],
        )
        fig_donut.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#E2E8F0",
            height=300,
            margin=dict(l=10, r=10, t=40, b=10),
            showlegend=True,
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    with ch3:
        comp_df = {
            "Flow": ["Credits (Inflow)", "Debits (Outflow)"],
            "Amount": [total_credits, total_spending],
        }
        fig_comp = go.Figure(
            data=[
                go.Bar(
                    x=comp_df["Flow"],
                    y=comp_df["Amount"],
                    marker_color=["#10B981", "#7C3AED"],
                    text=[format_inr(v) for v in comp_df["Amount"]],
                    textposition="auto",
                )
            ]
        )
        fig_comp.update_layout(
            title="Inflow vs. Outflow (₹)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#E2E8F0",
            height=300,
            margin=dict(l=10, r=10, t=40, b=10),
        )
        st.plotly_chart(fig_comp, use_container_width=True)

    # Recent Transactions (Top 5 from active period)
    st.markdown("### 🧾 Recent Transactions")
    recent_5 = active_df.head(5)
    for _, row in recent_5.iterrows():
        is_credit = str(row.get("tx_type", "DEBIT")).upper() == "CREDIT"
        amt_prefix = "+" if is_credit else "-"
        amt_color = "#34D399" if is_credit else "#F8FAFC"
        st.markdown(f"""
        <div class="vv-card" style="display:flex; justify-content:space-between; align-items:center; padding:14px 18px;">
            <div>
                <div style="font-weight:700; font-size:1rem; color:#F8FAFC;">{row['merchant']}</div>
                <div style="font-size:0.8rem; color:#94A3B8;">
                    <span class="badge-purple">{row['category']}</span>  •  {row['tx_date']}  •  {row['payment_method']}
                </div>
            </div>
            <div style="text-align:right;">
                <div style="font-weight:700; font-size:1.1rem; color:{amt_color};">{amt_prefix}{format_inr(row['amount'], 2)}</div>
                <div class="badge-green" style="display:inline-block; margin-top:4px;">{row.get('tx_type', 'DEBIT')}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)