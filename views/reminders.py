import streamlit as st
from database.db_manager import mark_reminder_paid
from utils.helpers import format_inr


def render_reminders(rem_df):
    st.markdown("## ⏰ Smart Reminders & Bill Alerts")
    st.caption("Stay ahead of credit card due dates, utility bills, and upcoming OTT auto-debits.")

    overdue_df = rem_df[rem_df["status"] == "Overdue"]
    due_soon_df = rem_df[rem_df["status"] == "Due Soon"]
    upcoming_df = rem_df[rem_df["status"] == "Upcoming"]
    paid_df = rem_df[rem_df["status"] == "Paid"]

    r1, r2, r3 = st.columns(3)
    with r1:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Overdue Payments</div>
            <div class="vv-kpi-value" style="color:#F87171;">{format_inr(overdue_df['amount'].sum())}</div>
            <div class="vv-kpi-delta-warn">{len(overdue_df)} immediate action required</div>
        </div>
        """, unsafe_allow_html=True)
    with r2:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Due Within 7 Days</div>
            <div class="vv-kpi-value" style="color:#FBBF24;">{format_inr(due_soon_df['amount'].sum())}</div>
            <div class="vv-kpi-delta-warn">{len(due_soon_df)} upcoming bills</div>
        </div>
        """, unsafe_allow_html=True)
    with r3:
        st.markdown(f"""
        <div class="vv-kpi-card">
            <div class="vv-kpi-label">Scheduled Later This Month</div>
            <div class="vv-kpi-value">{format_inr(upcoming_df['amount'].sum())}</div>
            <div class="vv-kpi-delta-pos">{len(upcoming_df)} scheduled renewals</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("### 🔔 Payment Schedule")

    for _, row in rem_df.iterrows():
        status = row["status"]
        if status == "Overdue":
            badge = "<span class='badge-red'>🚨 OVERDUE</span>"
        elif status == "Due Soon":
            badge = "<span class='badge-amber'>⏳ DUE SOON</span>"
        elif status == "Paid":
            badge = "<span class='badge-green'>✓ PAID</span>"
        else:
            badge = "<span class='badge-purple'>📅 UPCOMING</span>"

        autopay_txt = "AutoPay Enabled" if row["autopay"] == 1 else "Manual Payment Required"

        c_card, c_act = st.columns([4, 1.1])
        with c_card:
            st.markdown(f"""
            <div class="vv-card" style="padding:14px 18px; margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div>
                        <span style="font-weight:700; font-size:1.02rem;">{row['title']}</span>
                        <span style="color:#94A3B8; font-size:0.85rem;"> • {row['merchant']}</span>
                    </div>
                    <div style="font-weight:800; font-size:1.15rem;">{format_inr(row['amount'])}</div>
                </div>
                <div style="margin-top:8px; font-size:0.82rem; color:#CBD5E1;">
                    {badge}  •  <strong>Due Date:</strong> {row['due_date']}  •  {row['category']}  •  <em>{autopay_txt}</em>
                </div>
            </div>
            """, unsafe_allow_html=True)

        with c_act:
            st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
            if status != "Paid":
                if st.button("Mark Paid ✓", key=f"pay_{row['id']}", use_container_width=True):
                    mark_reminder_paid(row["id"])
                    st.toast(f"Marked '{row['title']}' as Paid!", icon="✅")
                    st.rerun()
            else:
                st.button("Settled", key=f"done_{row['id']}", disabled=True, use_container_width=True)

    if len(paid_df) == len(rem_df):
        st.success("All scheduled bills and renewals are settled!")