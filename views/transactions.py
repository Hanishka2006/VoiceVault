import json
import pandas as pd
import streamlit as st
from utils.helpers import format_inr


def render_transactions(tx_df: pd.DataFrame):
    st.markdown("## 💳 Transactions Ledger")
    st.caption("Search, filter, and inspect itemized digital receipts across all Indian payment rails.")

    if tx_df.empty:
        st.info("No transactions in your ledger yet. Go to **Import Statements** in the sidebar to upload a bank PDF or stream live SMS alerts.")
        return

    # Search & Filter Controls
    f1, f2, f3, f4 = st.columns([2, 1.2, 1.3, 1.5])
    with f1:
        search_q = st.text_input("Search Merchant, UPI Ref, or Note", placeholder="e.g., Swiggy, Netflix, 499, UPI...")
    with f2:
        categories = ["All"] + sorted(tx_df["category"].dropna().unique().tolist())
        sel_cat = st.selectbox("Category", categories)
    with f3:
        methods = ["All"] + sorted(tx_df["payment_method"].dropna().unique().tolist())
        sel_method = st.selectbox("Payment Method", methods)
    with f4:
        valid_dates = pd.to_datetime(tx_df["tx_date"], errors="coerce").dropna()
        min_dt = valid_dates.min().date()
        max_dt = valid_dates.max().date()
        date_range = st.date_input("Date Range", value=(min_dt, max_dt), min_value=min_dt, max_value=max_dt)

    # Apply Filters
    filtered = tx_df.copy()
    if search_q.strip():
        sq = search_q.strip().lower()
        filtered = filtered[
            filtered["merchant"].str.lower().str.contains(sq, na=False)
            | filtered["description"].str.lower().str.contains(sq, na=False)
            | filtered["upi_ref"].str.lower().str.contains(sq, na=False)
            | filtered["amount"].astype(str).str.contains(sq, na=False)
        ]
    if sel_cat != "All":
        filtered = filtered[filtered["category"] == sel_cat]
    if sel_method != "All":
        filtered = filtered[filtered["payment_method"] == sel_method]
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_s = date_range[0].strftime("%Y-%m-%d")
        end_s = date_range[1].strftime("%Y-%m-%d")
        filtered = filtered[(filtered["tx_date"] >= start_s) & (filtered["tx_date"] <= end_s)]

    # Summary Strip
    st.markdown(
        f"**Showing {len(filtered)} transactions** • Total Filtered Volume: **{format_inr(filtered['amount'].sum())}**"
    )

    if filtered.empty:
        st.warning("No transactions match your current filters. Try clearing the search box or widening the date range.")
        return

    # Master-Detail Split Layout
    list_col, detail_col = st.columns([1.6, 1.1])

    with list_col:
        for _, row in filtered.iterrows():
            c_left, c_right = st.columns([3.2, 1.2])
            with c_left:
                st.markdown(f"""
                <div class="vv-card" style="margin-bottom:8px; padding:14px 16px;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span style="font-weight:700; font-size:1rem;">{row['merchant']}</span>
                        <span style="font-weight:700; color:#F8FAFC;">-{format_inr(row['amount'])}</span>
                    </div>
                    <div style="font-size:0.8rem; color:#94A3B8; margin-top:4px;">
                        <span class="badge-purple">{row['category']}</span> • {row['tx_date']} ({row['tx_time']}) • {row['payment_method']}
                    </div>
                    <div style="font-size:0.82rem; color:#CBD5E1; margin-top:6px;">{row['description']}</div>
                </div>
                """, unsafe_allow_html=True)
            with c_right:
                st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
                if st.button("Inspect Receipt", key=f"insp_{row['id']}", use_container_width=True):
                    st.session_state["selected_tx_id"] = row["id"]

    with detail_col:
        sel_id = st.session_state.get("selected_tx_id", filtered.iloc[0]["id"])
        match = filtered[filtered["id"] == sel_id]
        tx = match.iloc[0] if not match.empty else filtered.iloc[0]

        st.markdown("### 🧾 Transaction & Receipt Details")
        st.markdown(f"""
        <div class="vv-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span class="badge-green">✓ {tx['status']}</span>
                <span style="font-size:0.8rem; color:#94A3B8;">ID: {tx['id']}</span>
            </div>
            <h3 style="margin:10px 0 2px 0;">{tx['merchant']}</h3>
            <div style="font-size:1.75rem; font-weight:800; color:#A78BFA; margin-bottom:10px;">
                {format_inr(tx['amount'], decimals=2)}
            </div>
            <p style="font-size:0.85rem; color:#CBD5E1; margin:4px 0;"><strong>Date & Time:</strong> {tx['tx_date']} at {tx['tx_time']} IST</p>
            <p style="font-size:0.85rem; color:#CBD5E1; margin:4px 0;"><strong>Payment Rail:</strong> {tx['payment_method']}</p>
            <p style="font-size:0.85rem; color:#CBD5E1; margin:4px 0;"><strong>Reference ID:</strong> <code>{tx['upi_ref']}</code></p>
            <p style="font-size:0.85rem; color:#CBD5E1; margin:4px 0;"><strong>Merchant Address:</strong> {tx['merchant_address']}</p>
        </div>
        """, unsafe_allow_html=True)

        # Digital Receipt Preview
        if tx["receipt_json"]:
            receipt = json.loads(tx["receipt_json"])
            items_html = "".join(
                f"<div style='display:flex; justify-content:space-between; margin:4px 0;'>"
                f"<span>{it['qty']}x {it['name']}</span><span>{format_inr(it['price'], 2)}</span></div>"
                for it in receipt.get("items", [])
            )
            st.markdown(f"""
            <div class="vv-receipt">
                <div style="text-align:center; font-weight:700; border-bottom:1px dashed #475569; padding-bottom:8px; margin-bottom:8px;">
                    TAX INVOICE • {receipt.get('invoice', 'N/A')}
                </div>
                {items_html}
                <div style="display:flex; justify-content:space-between; color:#94A3B8; margin-top:8px; border-top:1px dashed #475569; padding-top:6px;">
                    <span>GST / Taxes</span><span>{format_inr(receipt.get('gst', 0), 2)}</span>
                </div>
                <div style="display:flex; justify-content:space-between; font-weight:700; color:#34D399; margin-top:6px;">
                    <span>TOTAL PAID</span><span>{format_inr(tx['amount'], 2)}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("No itemized merchant receipt attached to this bank/card statement entry.")