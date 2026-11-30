from datetime import datetime, timedelta
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils.helpers import format_inr


def render_insights(tx_df: pd.DataFrame):
    st.markdown("## 📈 Spending Insights & Anomaly Analytics")
    st.caption("Interactive Plotly breakdown across Food, Shopping, Travel, Bills, Entertainment, and Others.")

    today = datetime.now().date()
    cutoff_30 = (today - timedelta(days=30)).strftime("%Y-%m-%d")
    cutoff_60 = (today - timedelta(days=60)).strftime("%Y-%m-%d")

    curr_df = tx_df[tx_df["tx_date"] >= cutoff_30]
    prev_df = tx_df[(tx_df["tx_date"] < cutoff_30) & (tx_df["tx_date"] >= cutoff_60)]

    cat_curr = curr_df.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
    highest_cat = cat_curr.iloc[0]["category"] if not cat_curr.empty else "N/A"
    highest_val = cat_curr.iloc[0]["amount"] if not cat_curr.empty else 0.0

    # Unusual Spending Detection (Transactions > 2.2x category median)
    unusual_list = []
    for cat, grp in curr_df.groupby("category"):
        med = grp["amount"].median()
        outliers = grp[grp["amount"] > max(med * 2.2, 1500)]
        for _, o in outliers.iterrows():
            unusual_list.append(o)

    # Top Insight Highlights
    i1, i2, i3 = st.columns(3)
    with i1:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Highest Spending Category (30d)</div>
            <div class="vv-kpi-value">{highest_cat}</div>
            <div class="vv-kpi-delta-warn">{format_inr(highest_val)} total outflow</div>
        </div>
        """, unsafe_allow_html=True)
    with i2:
        daily_avg = curr_df["amount"].sum() / 30.0
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Daily Burn Rate (30d Avg)</div>
            <div class="vv-kpi-value">{format_inr(daily_avg)}/day</div>
            <div class="vv-kpi-delta-pos">Across {len(curr_df)} transactions</div>
        </div>
        """, unsafe_allow_html=True)
    with i3:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Unusual Spending Alerts</div>
            <div class="vv-kpi-value">{len(unusual_list)} Flagged</div>
            <div class="vv-kpi-delta-warn">High-value spikes detected</div>
        </div>
        """, unsafe_allow_html=True)

    if unusual_list:
        for u in unusual_list:
            st.warning(
                f"🚨 **Unusual Spend Spike:** **{format_inr(u['amount'])}** at **{u['merchant']}** ({u['category']}) "
                f"on **{u['tx_date']}** — significantly above your typical {u['category']} ticket size."
            )

    # Row 1: Monthly Expense Bar Chart & Category Donut Chart
    c1, c2 = st.columns(2)
    with c1:
        tx_m = tx_df.copy()
        tx_m["Month"] = tx_m["tx_date"].str.slice(0, 7)
        m_grp = tx_m.groupby(["Month", "category"], as_index=False)["amount"].sum()
        fig_bar = px.bar(
            m_grp,
            x="Month",
            y="amount",
            color="category",
            title="Monthly Expense Breakdown by Category (₹)",
            barmode="stack",
            color_discrete_sequence=["#7C3AED", "#3B82F6", "#10B981", "#F59E0B", "#EC4899", "#6366F1"],
        )
        fig_bar.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#E2E8F0",
            height=360,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with c2:
        fig_donut = px.pie(
            cat_curr,
            names="category",
            values="amount",
            hole=0.55,
            title="Category-Wise Spending Share (Last 30 Days)",
            color_discrete_sequence=["#7C3AED", "#3B82F6", "#10B981", "#F59E0B", "#EC4899", "#6366F1"],
        )
        fig_donut.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#E2E8F0",
            height=360,
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    # Row 2: Daily Spending Trend & Month-over-Month Category Comparison
    c3, c4 = st.columns(2)
    with c3:
        daily_grp = curr_df.groupby("tx_date", as_index=False)["amount"].sum().sort_values("tx_date")
        fig_line = px.area(
            daily_grp,
            x="tx_date",
            y="amount",
            title="Daily Spending Trend (Last 30 Days)",
            markers=True,
            color_discrete_sequence=["#3B82F6"],
        )
        fig_line.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#E2E8F0",
            height=350,
            xaxis_title="Date",
            yaxis_title="Amount (₹)",
        )
        st.plotly_chart(fig_line, use_container_width=True)

    with c4:
        all_cats = ["Food", "Shopping", "Travel", "Bills", "Entertainment", "Others"]
        curr_map = curr_df.groupby("category")["amount"].sum().to_dict()
        prev_map = prev_df.groupby("category")["amount"].sum().to_dict()

        fig_mom = go.Figure(data=[
            go.Bar(name="Prior 30 Days", x=all_cats, y=[prev_map.get(c, 0) for c in all_cats], marker_color="#3B82F6"),
            go.Bar(name="Current 30 Days", x=all_cats, y=[curr_map.get(c, 0) for c in all_cats], marker_color="#7C3AED"),
        ])
        fig_mom.update_layout(
            barmode="group",
            title="Month-over-Month Category Comparison (₹)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#E2E8F0",
            height=350,
        )
        st.plotly_chart(fig_mom, use_container_width=True)