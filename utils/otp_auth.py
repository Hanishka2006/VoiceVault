import os
import re
import secrets
import time
import requests


class OTPAuthError(Exception):
    pass


def normalize_indian_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    if len(digits) != 10 or digits[0] not in "6789":
        raise OTPAuthError("Enter a valid 10-digit Indian mobile number.")
    return f"+91{digits}"


def send_phone_otp(phone_e164: str, session_state: dict) -> str:
    """
    Sends an OTP via Twilio Verify if configured in environment variables;
    otherwise generates a local test OTP in session_state for development.
    """
    twilio_sid = os.getenv("TWILIO_ACCOUNT_SID")
    twilio_token = os.getenv("TWILIO_AUTH_TOKEN")
    verify_sid = os.getenv("TWILIO_VERIFY_SERVICE_SID")

    if twilio_sid and twilio_token and verify_sid:
        url = f"https://verify.twilio.com/v2/Services/{verify_sid}/Verifications"
        resp = requests.post(
            url,
            data={"To": phone_e164, "Channel": "sms"},
            auth=(twilio_sid, twilio_token),
            timeout=10,
        )
        if resp.status_code not in (200, 201):
            raise OTPAuthError(f"SMS gateway error: {resp.text}")
        session_state["otp_mode"] = "twilio"
        session_state["otp_phone"] = phone_e164
        return "OTP sent via SMS to your mobile number."

    # Local Sandbox Fallback (No SMS gateway keys set yet)
    code = f"{secrets.randbelow(900000) + 100000}"
    session_state["otp_mode"] = "sandbox"
    session_state["otp_phone"] = phone_e164
    session_state["otp_code"] = code
    session_state["otp_expires_at"] = time.time() + 300  # 5 minutes
    return f"Sandbox Mode (Set TWILIO_* env vars for live SMS) — Your OTP is: {code}"


def verify_phone_otp(phone_e164: str, entered_otp: str, session_state: dict) -> bool:
    otp_clean = entered_otp.strip()
    if not otp_clean.isdigit() or len(otp_clean) != 6:
        raise OTPAuthError("OTP must be a 6-digit number.")

    if session_state.get("otp_mode") == "twilio":
        url = f"https://verify.twilio.com/v2/Services/{os.getenv('TWILIO_VERIFY_SERVICE_SID')}/VerificationCheck"
        resp = requests.post(
            url,
            data={"To": phone_e164, "Code": otp_clean},
            auth=(os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN")),
            timeout=10,
        )
        data = resp.json()
        if resp.status_code == 200 and data.get("status") == "approved":
            return True
        raise OTPAuthError("Invalid or expired SMS OTP.")

    # Local Sandbox Verification
    if session_state.get("otp_phone") != phone_e164:
        raise OTPAuthError("Phone number mismatch. Request a new OTP.")
    if time.time() > session_state.get("otp_expires_at", 0):
        raise OTPAuthError("OTP expired. Please request a new one.")
    if secrets.compare_digest(otp_clean, session_state.get("otp_code", "")):
        session_state.pop("otp_code", None)
        return True
    raise OTPAuthError("Incorrect OTP. Please try again.")