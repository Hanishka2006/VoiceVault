import re
from datetime import datetime
from typing import Optional
from utils.pdf_parser import classify_payment_method, infer_category_from_description


class SMSParseError(Exception):
    pass


# Security filter: Never process or store OTPs, login codes, or spam
OTP_KEYWORDS = [
    "OTP",
    "ONE TIME PASSWORD",
    "VERIFICATION CODE",
    "DO NOT SHARE",
    "SECRET CODE",
    "CVV",
    "PIN",
]


def is_otp_or_non_transactional(sms_text: str) -> bool:
    upper = sms_text.upper()
    if any(kw in upper for kw in OTP_KEYWORDS):
        return True
    has_currency = bool(re.search(r"(?:RS\.?|INR|₹)\s*[\d,]+", upper))
    has_tx_verb = any(
        v in upper
        for v in ["DEBITED", "CREDITED", "SENT", "PAID", "SPENT", "WITHDRAWN", "RECEIVED", "DEDUCTED", "PURCHASE"]
    )
    return not (has_currency and has_tx_verb)


def extract_amount(sms_text: str) -> Optional[float]:
    match = re.search(r"(?:RS\.?|INR|₹)\s*([\d,]+(?:\.\d{1,2})?)", sms_text, re.IGNORECASE)
    if not match:
        return None
    try:
        val = float(match.group(1).replace(",", ""))
        return val if val > 0 else None
    except ValueError:
        return None


def extract_tx_type(sms_text: str) -> str:
    upper = sms_text.upper()
    if any(w in upper for w in ["CREDITED", "RECEIVED", "DEPOSITED", "REFUND"]):
        return "CREDIT"
    return "DEBIT"


def extract_available_balance(sms_text: str) -> Optional[float]:
    bal_match = re.search(
        r"(?:AVL\.?\s*BAL|AVAIL\.?\s*BAL|AVAILABLE\s*BALANCE|BAL(?:ANCE)?)\s*(?:IS|:)?\s*(?:RS\.?|INR|₹)?\s*([\d,]+(?:\.\d{1,2})?)",
        sms_text,
        re.IGNORECASE,
    )
    if not bal_match:
        return None
    try:
        return float(bal_match.group(1).replace(",", ""))
    except ValueError:
        return None


def extract_reference_id(sms_text: str) -> str:
    patterns = [
        r"(?:UPI\s*REF(?:\s*NO)?|REF(?:\s*NO)?|UTR|IMPS|NEFT|TXN\s*ID)[\s:./-]*([A-Z0-9]{8,22})",
        r"\b(\d{12})\b",  # Standard 12-digit Indian UPI RRN
    ]
    for pat in patterns:
        m = re.search(pat, sms_text, re.IGNORECASE)
        if m:
            return m.group(1).upper()
    return ""


def extract_account_mask(sms_text: str) -> str:
    m = re.search(r"(?:A/C|AC|ACCT|ACCOUNT|CARD)\s*(?:NO\.?)?\s*([X*\d]{3,12})", sms_text, re.IGNORECASE)
    return f"A/c {m.group(1).upper()}" if m else "Primary Account"


def extract_merchant_name(sms_text: str) -> str:
    """
    Extracts payee/merchant name from common Indian bank SMS patterns:
    - 'to VPA merchant@okaxis (Merchant Name)'
    - 'to Third Wave Coffee via UPI'
    - 'at AMAZON INDIA on ...'
    - 'Info: UPI/123456/Swiggy'
    """
    patterns = [
        r"(?:TO|AT|PAID TO|SENT TO|INFO[:\s]+UPI/\d+/)\s*([A-Za-z0-9 &._@-]{3,42}?)(?:\s+(?:ON|VIA|REF|UPI|AVL|BAL|FOR|FROM|\()|\.|,|$)",
        r"\(([A-Za-z0-9 &.-]{3,35})\)",
    ]
    for pat in patterns:
        m = re.search(pat, sms_text, re.IGNORECASE)
        if m:
            candidate = m.group(1).strip(" .:-")
            if candidate and not candidate.isdigit() and candidate.upper() not in ["UPI", "IMPS", "NEFT", "BANK"]:
                return candidate[:45]
    return "UPI / Bank Merchant"


def extract_sms_date(sms_text: str, received_at: Optional[str] = None) -> str:
    # Check explicit date inside SMS (e.g., 29-11-2026 or 29/11/26 or 29Nov26)
    m = re.search(r"\b(\d{2})[-/]([A-Za-z]{3}|\d{2})[-/](\d{2,4})\b", sms_text)
    if m:
        day, mon, yr = m.group(1), m.group(2), m.group(3)
        if len(yr) == 2:
            yr = f"20{yr}"
        for fmt in ("%d-%m-%Y", "%d-%b-%Y"):
            try:
                return datetime.strptime(f"{day}-{mon}-{yr}", fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue

    if received_at:
        try:
            return datetime.fromisoformat(received_at.replace("Z", "+00:00")).strftime("%Y-%m-%d")
        except ValueError:
            pass

    return datetime.now().strftime("%Y-%m-%d")


def parse_indian_bank_sms(
    sms_text: str,
    sender: str = "BANK-SMS",
    received_at: Optional[str] = None,
) -> dict:
    """
    Parses a single Indian bank transaction SMS into a structured dictionary
    compatible with database.db_manager.insert_verified_transactions().
    """
    clean_sms = re.sub(r"\s+", " ", sms_text).strip()
    if not clean_sms:
        raise SMSParseError("Empty SMS payload.")

    if is_otp_or_non_transactional(clean_sms):
        raise SMSParseError("Ignored non-transactional or OTP SMS message.")

    amount = extract_amount(clean_sms)
    if amount is None:
        raise SMSParseError("Could not extract a valid INR transaction amount from SMS.")

    tx_type = extract_tx_type(clean_sms)
    tx_date = extract_sms_date(clean_sms, received_at)
    merchant = extract_merchant_name(clean_sms)
    upi_ref = extract_reference_id(clean_sms)
    balance = extract_available_balance(clean_sms)
    account_label = extract_account_mask(clean_sms)
    payment_method = classify_payment_method(clean_sms)
    category = infer_category_from_description(f"{merchant} {clean_sms}")

    return {
        "tx_date": tx_date,
        "merchant": merchant,
        "description": clean_sms,
        "amount": amount,
        "tx_type": tx_type,
        "balance": balance,
        "category": category,
        "payment_method": payment_method,
        "upi_ref": upi_ref,
        "account_label": account_label,
        "sender": sender,
    }