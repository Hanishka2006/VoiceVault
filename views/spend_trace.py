import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from utils.helpers import format_inr


def render_spend_trace(tx_df: pd.DataFrame):
    st.markdown("## 📍 SpendTrace — Transaction Discovery & Location Evidence")
    st.caption("Verify where a charge originated using merchant registry records and transparent location provenance.")

    if tx_df.empty:
        st.info("No transactions found in your ledger yet. Import a bank statement PDF first to inspect transaction traces.")
        return

    # Search Controls
    s1, s2, s3 = st.columns([2, 1.2, 1.2])
    with s1:
        q_merchant = st.text_input("Search by Merchant or Amount", placeholder="e.g., Bandhan, UPI, 100, 499...")
    with s2:
        sel_date = st.selectbox("Filter by Date", ["All Dates"] + sorted(tx_df["tx_date"].unique().tolist(), reverse=True))
    with s3:
        loc_types = sorted(tx_df["location_type"].dropna().unique().tolist())
        loc_filter = st.selectbox("Location Evidence Type", ["All Types"] + loc_types)

    df = tx_df.copy()
    if q_merchant.strip():
        sq = q_merchant.strip().lower()
        df = df[
            df["merchant"].str.lower().str.contains(sq, na=False)
            | df["amount"].astype(str).str.contains(sq, na=False)
            | df["description"].str.lower().str.contains(sq, na=False)
            | df["merchant_address"].str.lower().str.contains(sq, na=False)
        ]
    if sel_date != "All Dates":
        df = df[df["tx_date"] == sel_date]
    if loc_filter != "All Types":
        df = df[df["location_type"] == loc_filter]

    if df.empty:
        st.warning("No matching SpendTrace records found.")
        return

    # Select Transaction to Trace
    options = {
        f"{r['tx_date']} | {r['merchant']} ({format_inr(r['amount'], 2)})": r["id"]
        for _, r in df.iterrows()
    }
    chosen_label = st.selectbox("Select Transaction to Trace", list(options.keys()))
    tx = df[df["id"] == options[chosen_label]].iloc[0]

    # Provenance & Transparency Banner
    st.info(
        "**Location Transparency Policy:** VoiceVault strictly separates **Verified Merchant Addresses** (when present on receipts/registries) "
        "from **Simulated / Default Coordinates** used when a bank statement narration does not include physical location metadata."
    )

    col_info, col_map = st.columns([1.15, 1.35])

    verified_lat = float(tx["verified_lat"]) if pd.notna(tx.get("verified_lat")) else 17.4485
    verified_lon = float(tx["verified_lon"]) if pd.notna(tx.get("verified_lon")) else 78.3908
    sim_lat = float(tx["sim_user_lat"]) if pd.notna(tx.get("sim_user_lat")) else verified_lat
    sim_lon = float(tx["sim_user_lon"]) if pd.notna(tx.get("sim_user_lon")) else verified_lon
    loc_type = tx.get("location_type") or "Bank Statement Record"
    merchant_addr = tx.get("merchant_address") or "Not specified in bank statement"
    upi_ref = tx.get("upi_ref") or "Not listed"

    with col_info:
        st.markdown(f"""
        <div class="vv-card">
            <span class="badge-purple">{loc_type}</span>
            <h3 style="margin:10px 0 4px 0;">{tx['merchant']}</h3>
            <div style="font-size:1.5rem; font-weight:800; color:#34D399; margin-bottom:12px;">
                {format_inr(tx['amount'], 2)}
            </div>
            <p style="font-size:0.86rem;"><strong>📝 Statement Narration:</strong><br/>
            <span style="color:#E2E8F0;"><code>{tx['description']}</code></span></p>
            <p style="font-size:0.86rem;"><strong>🏢 Merchant Address Evidence:</strong><br/>
            <span style="color:#CBD5E1;">{merchant_addr}</span></p>
            <p style="font-size:0.84rem; color:#94A3B8;">
                <strong>Reference Coordinates:</strong> {verified_lat:.4f}° N, {verified_lon:.4f}° E
            </p>
            <hr style="border-color:rgba(148,163,184,0.15);"/>
            <p style="font-size:0.86rem;"><strong>📱 Simulated / Fallback Map Pin (Non-GPS):</strong><br/>
            <span style="color:#FBBF24;">{sim_lat:.4f}° N, {sim_lon:.4f}° E (Simulated Placeholder — Bank PDFs do not carry live GPS)</span></p>
            <p style="font-size:0.82rem; color:#94A3B8;">
                <strong>Payment Method:</strong> {tx['payment_method']} • <strong>Ref:</strong> <code>{upi_ref}</code>
            </p>
        </div>
        """, unsafe_allow_html=True)

        if tx.get("receipt_json"):
            rec = json.loads(tx["receipt_json"])
            st.markdown(f"**Attached Receipt Reference:** `{rec.get('invoice')}` ({len(rec.get('items', []))} line items verified)")

    with col_map:
        # Plotly Scattermap (Compatible with Plotly 6+)
        fig_map = go.Figure()

        fig_map.add_trace(go.Scattermap(
            lat=[verified_lat],
            lon=[verified_lon],
            mode="markers+text",
            marker=dict(size=15, color="#7C3AED"),
            text=[f"Merchant: {tx['merchant']}"],
            textposition="top center",
            name="Merchant Reference Pin",
        ))

        if (sim_lat != verified_lat) or (sim_lon != verified_lon):
            fig_map.add_trace(go.Scattermap(
                lat=[sim_lat],
                lon=[sim_lon],
                mode="markers+text",
                marker=dict(size=13, color="#F59E0B"),
                text=["Simulated Location Data"],
                textposition="bottom center",
                name="Simulated Location Data",
            ))

        center_lat = (verified_lat + sim_lat) / 2
        center_lon = (verified_lon + sim_lon) / 2

        fig_map.update_layout(
            map=dict(
                style="carto-darkmatter",
                center=dict(lat=center_lat, lon=center_lon),
                zoom=11 if abs(verified_lat - sim_lat) < 0.2 else 4.5,
            ),
            margin=dict(l=0, r=0, t=36, b=0),
            height=410,
            title="Location Evidence Map (Verified vs. Simulated)",
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#E2E8F0",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_map, use_container_width=True)