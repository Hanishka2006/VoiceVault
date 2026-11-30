from datetime import datetime
import uuid
import streamlit as st
from database.db_manager import (
    delete_statement_batch,
    get_statement_imports_df,
    insert_verified_transactions,
)
from utils.helpers import format_inr
from utils.pdf_parser import (
    PDFDecryptionError,
    PDFExtractionError,
    inspect_pdf_encryption,
    parse_bank_statement_pdf,
    unlock_pdf_in_memory,
)


def render_import_statements():
    st.markdown("## 📄 Import Bank Statement PDFs")
    st.caption("Upload monthly Indian bank account statements — including password-protected PDFs (e.g., Account Number / Customer ID locked).")

    st.success(
        "🔒 **Privacy & Zero-Storage Password Policy:** Your PDF is decrypted strictly in volatile memory (RAM) to extract transactions. "
        "VoiceVault **never** saves, logs, or transmits your PDF opening password, and **never** asks for net banking logins, UPI PINs, or OTPs."
    )

    c1, c2, c3 = st.columns([2.2, 1.2, 1.1])
    with c1:
        uploaded_pdf = st.file_uploader(
            "Upload Monthly Bank Statement (PDF only)",
            type=["pdf"],
            help="Supports digital and scanned Indian bank statements.",
        )
    with c2:
        account_label = st.text_input("Account Label", value="Primary Savings Account", placeholder="e.g., SBI Savings ••4821")
    with c3:
        default_month = datetime.now().strftime("%Y-%m")
        statement_month = st.text_input("Statement Month (YYYY-MM)", value=default_month)

    if uploaded_pdf is not None:
        pdf_bytes = uploaded_pdf.getvalue()
        is_encrypted = inspect_pdf_encryption(pdf_bytes)

        pdf_password = None
        if is_encrypted:
            st.warning("🔐 **Password-Protected Statement Detected:** Enter the PDF opening password (such as your Account Number or bank-specified password).")
            pdf_password = st.text_input(
                "PDF Opening Password (Never Saved)",
                type="password",
                key="ephemeral_pdf_pwd",
                placeholder="Enter statement PDF password...",
            )

        if st.button("🔓 Unlock & Extract Transactions", type="primary"):
            try:
                with st.spinner("Decrypting PDF in memory and parsing statement rows..."):
                    unlocked_bytes = unlock_pdf_in_memory(pdf_bytes, pdf_password)
                    pdf_password = None
                    extracted_df, detected_bank, method_used = parse_bank_statement_pdf(unlocked_bytes)

                st.session_state["extracted_preview_df"] = extracted_df
                st.session_state["extracted_meta"] = {
                    "filename": uploaded_pdf.name,
                    "bank_name": detected_bank,
                    "method": method_used,
                }
                st.success(f"Extracted **{len(extracted_df)}** transactions from **{detected_bank}** using *{method_used}*.")

            except PDFDecryptionError as e:
                st.error(f"🔐 Decryption Failed: {e}")
                st.session_state.pop("extracted_preview_df", None)
            except PDFExtractionError as e:
                st.error(f"⚠️ Extraction Failed: {e}")
                st.session_state.pop("extracted_preview_df", None)
            except Exception as e:
                st.error(f"Unexpected error reading PDF: {e}")
                st.session_state.pop("extracted_preview_df", None)

    if "extracted_preview_df" in st.session_state:
        meta = st.session_state["extracted_meta"]
        preview_df = st.session_state["extracted_preview_df"]

        st.markdown("---")
        st.markdown(f"### ✅ Verify & Edit Extracted Transactions ({meta['bank_name']})")
        st.caption("Review dates, merchant names, categories, and amounts before saving to your VoiceVault SQLite database.")

        edited_df = st.data_editor(
            preview_df,
            use_container_width=True,
            num_rows="dynamic",
            column_config={
                "Select": st.column_config.CheckboxColumn("Import?", default=True),
                "tx_date": st.column_config.TextColumn("Date (YYYY-MM-DD)"),
                "merchant": st.column_config.TextColumn("Merchant / Payee"),
                "description": st.column_config.TextColumn("Statement Narration"),
                "amount": st.column_config.NumberColumn("Amount (₹)", format="₹%.2f"),
                "tx_type": st.column_config.SelectboxColumn("Type", options=["DEBIT", "CREDIT"]),
                "balance": st.column_config.NumberColumn("Balance (₹)", format="₹%.2f"),
                "category": st.column_config.SelectboxColumn(
                    "Category",
                    options=["Food", "Shopping", "Travel", "Bills", "Entertainment", "Others"],
                ),
                "payment_method": st.column_config.TextColumn("Payment Method"),
                "upi_ref": st.column_config.TextColumn("Reference / UTR"),
            },
        )

        selected_rows = edited_df[edited_df["Select"] == True].copy()
        debit_sum = selected_rows[selected_rows["tx_type"] == "DEBIT"]["amount"].sum()
        credit_sum = selected_rows[selected_rows["tx_type"] == "CREDIT"]["amount"].sum()

        m1, m2, m3 = st.columns(3)
        m1.metric("Selected Rows", len(selected_rows))
        m2.metric("Total Debits", format_inr(debit_sum, 2))
        m3.metric("Total Credits", format_inr(credit_sum, 2))

        b1, b2 = st.columns([1.6, 1])
        with b1:
            if st.button("💾 Confirm & Import into VoiceVault", type="primary", use_container_width=True):
                if selected_rows.empty:
                    st.warning("Select at least one transaction row to import.")
                else:
                    batch_id = f"STMT-{uuid.uuid4().hex[:8].upper()}"
                    inserted, skipped = insert_verified_transactions(
                        df=selected_rows,
                        batch_id=batch_id,
                        filename=meta["filename"],
                        bank_name=meta["bank_name"],
                        account_label=account_label.strip() or "Primary Account",
                        statement_month=statement_month.strip(),
                        imported_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    )
                    st.session_state.pop("extracted_preview_df", None)
                    st.session_state.pop("extracted_meta", None)
                    st.success(
                        f"Imported **{inserted} new transactions** into VoiceVault! "
                        f"({skipped} duplicate entries automatically skipped.)"
                    )
                    st.rerun()
        with b2:
            if st.button("Discard Preview", use_container_width=True):
                st.session_state.pop("extracted_preview_df", None)
                st.session_state.pop("extracted_meta", None)
                st.rerun()

    st.markdown("---")
    st.markdown("### 🗂️ Imported Statement History & Data Deletion")
    imports_df = get_statement_imports_df()

    if imports_df.empty:
        st.info("No PDF bank statements imported yet. Upload a PDF above to populate your dashboard and Ask My Money.")
    else:
        for _, imp in imports_df.iterrows():
            col_a, col_b = st.columns([4, 1])
            with col_a:
                st.markdown(f"""
                <div class="vv-card" style="padding:12px 16px; margin-bottom:8px;">
                    <strong>{imp['filename']}</strong> • <span class="badge-purple">{imp['bank_name']}</span>
                    <div style="font-size:0.82rem; color:#94A3B8; margin-top:4px;">
                        Account: <strong>{imp['account_label']}</strong> • Month: <strong>{imp['statement_month']}</strong> •
                        Imported: {imp['row_count']} transactions on {imp['imported_at']}
                    </div>
                </div>
                """, unsafe_allow_html=True)
            with col_b:
                st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)
                if st.button("🗑️ Delete", key=f"del_{imp['batch_id']}", use_container_width=True):
                    delete_statement_batch(imp["batch_id"])
                    st.toast(f"Deleted statement '{imp['filename']}' and its transactions.", icon="🗑️")
                    st.rerun()