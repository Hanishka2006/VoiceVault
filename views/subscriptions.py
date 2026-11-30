import streamlit as st
from utils.helpers import format_inr


def render_subscriptions(sub_df):
    st.markdown("## 🔄 Subscription Watch")
    st.caption("Track recurring OTT, cloud, telecom, and membership auto-debits in one place.")

    active_df = sub_df[sub_df["status"] == "Active"]
    monthly_total = sum(
        r["amount"] / 12.0 if r["frequency"] == "Annual" else r["amount"]
        for _, r in active_df.iterrows()
    )
    annual_total = monthly_total * 12.0
    dups_df = active_df[active_df["duplicate_flag"] == 1]

    # Top KPI Strip
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Monthly Recurring (Normalized)</div>
            <div class="vv-kpi-value">{format_inr(monthly_total)}</div>
            <div class="vv-kpi-delta-pos">Includes prorated annual plans</div>
        </div>
        """, unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Annual Recurring Projection</div>
            <div class="vv-kpi-value">{format_inr(annual_total)}</div>
            <div class="vv-kpi-delta-warn">12-month commitment</div>
        </div>
        """, unsafe_allow_html=True)
    with k3:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Active Subscriptions</div>
            <div class="vv-kpi-value">{len(active_df)}</div>
            <div class="vv-kpi-delta-pos">UPI AutoPay & Cards</div>
        </div>
        """, unsafe_allow_html=True)
    with k4:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Duplicate / Overlap Alerts</div>
            <div class="vv-kpi-value">{len(dups_df)}</div>
            <div class="vv-kpi-delta-warn">Potential savings identified</div>
        </div>
        """, unsafe_allow_html=True)

    # Possible Duplicate Payment Alert Banner
    if not dups_df.empty:
        dup_names = " & ".join(dups_df["service_name"].tolist())
        dup_save = dups_df["amount"].min() * 12
        st.warning(
            f"⚠️ **Possible Duplicate / Overlapping Subscriptions Detected:** You are paying for both **{dup_names}** "
            f"under *Cloud Storage*. Consolidating to one plan could save up to **{format_inr(dup_save)}/year**."
        )

    st.markdown("### 📋 Active Recurring Plans")
    cols = st.columns(2)
    for idx, (_, sub) in enumerate(active_df.iterrows()):
        with cols[idx % 2]:
            dup_badge = "<span class='badge-amber'>⚠️ Overlap Alert</span>" if sub["duplicate_flag"] == 1 else "<span class='badge-green'>Active</span>"
            st.markdown(f"""
            <div class="vv-card">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="font-weight:700; font-size:1.08rem;">{sub['service_name']}</span>
                    {dup_badge}
                </div>
                <div style="font-size:1.45rem; font-weight:800; color:#A78BFA; margin:8px 0;">
                    {format_inr(sub['amount'])} <span style="font-size:0.82rem; font-weight:500; color:#94A3B8;">/ {sub['frequency']}</span>
                </div>
                <div style="font-size:0.83rem; color:#CBD5E1;">
                    <strong>Next Renewal:</strong> {sub['next_renewal']}  •  <strong>Category:</strong> {sub['category']}
                </div>
                <div style="font-size:0.8rem; color:#94A3B8; margin-top:4px;">
                    <strong>Rail:</strong> {sub['payment_method']} — {sub['notes']}
                </div>
            </div>
            """, unsafe_allow_html=True)