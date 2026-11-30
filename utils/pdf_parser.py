import io
import re
from datetime import datetime
from typing import Optional
import fitz  # PyMuPDF
import pandas as pd
import pdfplumber
from pypdf import PdfReader, PdfWriter


class PDFDecryptionError(Exception):
    pass


class PDFExtractionError(Exception):
    pass


def inspect_pdf_encryption(pdf_bytes: bytes) -> bool:
    """Checks whether the uploaded PDF requires an opening password."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    return reader.is_encrypted


def unlock_pdf_in_memory(pdf_bytes: bytes, password: Optional[str] = None) -> bytes:
    """
    Decrypts a password-protected PDF strictly in memory and returns unlocked PDF bytes.
    Never logs or persists the password.
    """
    reader = PdfReader(io.BytesIO(pdf_bytes))
    if not reader.is_encrypted:
        return pdf_bytes

    if not password:
        raise PDFDecryptionError(
            "This PDF is password-protected. Please enter the PDF opening password (such as your account number or bank-specified password)."
        )

    status = reader.decrypt(password.strip())
    if status == 0:
        raise PDFDecryptionError(
            "Incorrect PDF password. Please check your bank's PDF password format (e.g., Account Number / Customer ID / Name+DOB) and try again."
        )

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    unlocked_stream = io.BytesIO()
    writer.write(unlocked_stream)
    return unlocked_stream.getvalue()


def detect_indian_bank(text: str, filename: str = "") -> str:
    combined = f"{filename}\n{text[:1500]}".upper()  # Check filename & top header only, not UPI narrations
    if "BANDHAN" in combined or "BDBL" in combined:
        return "Bandhan Bank"
    if "HDFC BANK" in combined:
        return "HDFC Bank"
    if "STATE BANK OF INDIA" in combined or "SBIN" in combined:
        return "State Bank of India (SBI)"
    if "ICICI BANK" in combined:
        return "ICICI Bank"
    if "AXIS BANK" in combined:
        return "Axis Bank"
    if "KOTAK MAHINDRA" in combined:
        return "Kotak Mahindra Bank"
    return "Indian Bank Statement"


def classify_payment_method(desc: str) -> str:
    u = desc.upper()
    if "UPI" in u or "@OK" in u or "@YBL" in u or "@AXL" in u or "@IBL" in u:
        return "UPI"
    if "ACH" in u or "NACH" in u or "SI-" in u or "AUTOPAY" in u or "MANDATE" in u:
        return "AutoPay / eMandate"
    if "ATM" in u or "CASH WDL" in u or "NWD-" in u:
        return "ATM Withdrawal"
    if "POS" in u or "DEBIT CARD" in u or "ECOM" in u or "VISA" in u or "MASTERCARD" in u or "RUPAY" in u:
        return "Debit Card"
    if "NEFT" in u:
        return "NEFT Transfer"
    if "IMPS" in u:
        return "IMPS Transfer"
    if "RTGS" in u:
        return "RTGS Transfer"
    return "Bank Transfer / Deduction"


def infer_category_from_description(desc: str) -> str:
    u = desc.upper()
    if any(k in u for k in ["SWIGGY", "ZOMATO", "RESTAURANT", "COFFEE", "CAFE", "FOOD", "BAKERY", "BLINKIT", "ZEPTO", "INSTAMART", "BIGBASKET"]):
        return "Food"
    if any(k in u for k in ["AMAZON", "FLIPKART", "MYNTRA", "AJIO", "CROMA", "RELIANCE RETAIL", "DMART", "DECATHLON"]):
        return "Shopping"
    if any(k in u for k in ["UBER", "OLA", "IRCTC", "INDIGO", "MAKEMYTRIP", "PETROL", "HPCL", "BPCL", "IOCL", "METRO", "FASTAG"]):
        return "Travel"
    if any(k in u for k in ["ELECTRICITY", "BESCOM", "TSSPDCL", "JIO", "AIRTEL", "VI ", "BROADBAND", "WATER", "GAS", "INSURANCE", "LIC"]):
        return "Bills"
    if any(k in u for k in ["NETFLIX", "SPOTIFY", "YOUTUBE", "PRIME", "HOTSTAR", "BOOKMYSHOW", "PVR", "INOX", "GOOGLE ONE", "ICLOUD"]):
        return "Entertainment"
    return "Others"


def extract_merchant_from_narration(desc: str) -> str:
    clean = re.sub(r"\s+", " ", desc).strip()
    upi_parts = [p.strip() for p in clean.split("/") if p.strip()]
    if len(upi_parts) >= 3 and "UPI" in upi_parts[0].upper():
        for part in upi_parts[1:]:
            if not part.isdigit() and "@" not in part and len(part) > 2:
                return part[:45]
    return clean[:45] if clean else "Unlabeled Bank Entry"


def extract_reference_number(desc: str) -> str:
    ref_match = re.search(r"(?:UPI|IMPS|NEFT|RTGS|REF|UTR|CHQ)[/\-\s:]*([A-Z0-9]{8,22})", desc.upper())
    if ref_match:
        return ref_match.group(1)
    num_match = re.search(r"\b(\d{10,16})\b", desc)
    return num_match.group(1) if num_match else ""


def normalize_date(raw_date: str) -> Optional[str]:
    raw = raw_date.strip().replace(".", "/").replace("-", "/")
    formats = ["%d/%m/%Y", "%d/%m/%y", "%Y/%m/%d", "%d %b %Y", "%d %b %y"]
    for fmt in formats:
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def parse_amount(val: str) -> Optional[float]:
    if val is None:
        return None
    s = str(val).replace(",", "").replace("₹", "").replace("INR", "").strip()
    s = re.sub(r"(Cr|Dr)$", "", s, flags=re.IGNORECASE).strip()
    if not s or s in ["-", "--", "0.00", "0"]:
        return None
    try:
        num = float(s)
        return num if num > 0 else None
    except ValueError:
        return None


def _ocr_pdf_pages(unlocked_bytes: bytes) -> str:
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise PDFExtractionError(
            "This PDF appears to be a scanned image, and OCR libraries (pytesseract/Pillow) are not installed."
        ) from exc

    doc = fitz.open(stream=unlocked_bytes, filetype="pdf")
    ocr_texts = []
    for page in doc:
        pix = page.get_pixmap(dpi=220)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        ocr_texts.append(pytesseract.image_to_string(img))
    return "\n".join(ocr_texts)


def parse_bank_statement_pdf(unlocked_bytes: bytes) -> tuple[pd.DataFrame, str, str]:
    """
    Parses unlocked Indian bank statement PDF bytes into a structured DataFrame.
    Returns (extracted_df, detected_bank, extraction_method).
    """
    full_text_chunks = []
    table_rows = []

    with pdfplumber.open(io.BytesIO(unlocked_bytes)) as pdf:
        for page in pdf.pages:
            txt = page.extract_text() or ""
            full_text_chunks.append(txt)
            tables = page.extract_tables() or []
            for tbl in tables:
                for row in tbl:
                    if row and any(cell and cell.strip() for cell in row):
                        table_rows.append([c.strip() if c else "" for c in row])

    combined_text = "\n".join(full_text_chunks).strip()
    extraction_method = "Digital PDF Text & Table Parser"

    if len(combined_text) < 40:
        combined_text = _ocr_pdf_pages(unlocked_bytes).strip()
        extraction_method = "Scanned PDF OCR Engine"

    if not combined_text:
        raise PDFExtractionError("No readable text or transaction tables could be extracted from this PDF.")

    detected_bank = detect_indian_bank(combined_text)
    records = []

    # Strategy 1: Structured Table Extraction
    for row in table_rows:
        if len(row) < 4:
            continue
        norm_dt = normalize_date(row[0])
        if not norm_dt:
            continue

        numeric_vals = []
        desc_parts = []
        for cell in row[1:]:
            amt = parse_amount(cell)
            if amt is not None and re.fullmatch(
                r"[\d,]+(?:\.\d{1,2})?(?:\s*(?:Cr|Dr))?",
                cell.replace("₹", "").strip(),
                re.IGNORECASE,
            ):
                numeric_vals.append((cell, amt))
            else:
                if cell and not normalize_date(cell):
                    desc_parts.append(cell.replace("\n", " "))

        description = " ".join(desc_parts).strip()
        if not description or not numeric_vals:
            continue

        balance = numeric_vals[-1][1] if len(numeric_vals) >= 2 else None
        tx_amount = numeric_vals[0][1]
        tx_type = "CREDIT" if any(k in row[-2].upper() for k in ["CR"]) and len(numeric_vals) >= 2 else "DEBIT"

        if len(row) >= 6:
            w_amt = parse_amount(row[-3])
            d_amt = parse_amount(row[-2])
            b_amt = parse_amount(row[-1])
            if w_amt and not d_amt:
                tx_amount, tx_type, balance = w_amt, "DEBIT", b_amt
            elif d_amt and not w_amt:
                tx_amount, tx_type, balance = d_amt, "CREDIT", b_amt

        records.append({
            "Select": True,
            "tx_date": norm_dt,
            "merchant": extract_merchant_from_narration(description),
            "description": description,
            "amount": tx_amount,
            "tx_type": tx_type,
            "balance": balance,
            "category": infer_category_from_description(description),
            "payment_method": classify_payment_method(description),
            "upi_ref": extract_reference_number(description),
        })

    # Strategy 2: Line-by-Line Regex Fallback
    if not records:
        line_pattern = re.compile(
            r"^(\d{2}[/-]\d{2}[/-]\d{2,4})\s+(.+?)\s+([\d,]+\.\d{2})(?:\s+(Cr|Dr))?(?:\s+([\d,]+\.\d{2}))?$",
            re.IGNORECASE,
        )
        for line in combined_text.splitlines():
            m = line_pattern.match(line.strip())
            if m:
                norm_dt = normalize_date(m.group(1))
                desc = m.group(2).strip()
                amt = parse_amount(m.group(3))
                cr_dr = (m.group(4) or "DR").upper()
                bal = parse_amount(m.group(5)) if m.group(5) else None
                if norm_dt and amt:
                    records.append({
                        "Select": True,
                        "tx_date": norm_dt,
                        "merchant": extract_merchant_from_narration(desc),
                        "description": desc,
                        "amount": amt,
                        "tx_type": "CREDIT" if cr_dr == "CR" else "DEBIT",
                        "balance": bal,
                        "category": infer_category_from_description(desc),
                        "payment_method": classify_payment_method(desc),
                        "upi_ref": extract_reference_number(desc),
                    })

    if not records:
        raise PDFExtractionError(
            "The PDF was unlocked, but no valid transaction rows were detected. "
            "Ensure the file is a monthly bank account statement containing dates, descriptions, and amounts."
        )

    df = pd.DataFrame(records)
    return df, detected_bank, extraction_method