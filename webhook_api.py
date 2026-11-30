import os
from datetime import datetime
from typing import Optional
import pandas as pd
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from database.db_manager import init_db, insert_verified_transactions
from utils.sms_parser import SMSParseError, parse_indian_bank_sms

# Ensure SQLite schema exists on startup
init_db(force_reset=False)

app = FastAPI(
    title="VoiceVault Real-Time SMS Webhook API",
    description="Receives Indian bank debit/credit SMS alerts and writes them into voicevault.db",
    version="1.0.0",
)

# Change this token or set VOICEVAULT_WEBHOOK_SECRET in your environment
WEBHOOK_SECRET = os.getenv("VOICEVAULT_WEBHOOK_SECRET", "voicevault-local-secret-2026")


class IncomingSMSPayload(BaseModel):
    sender: str = Field(default="BANK-SMS", description="SMS Sender ID, e.g., AD-BANDHN, VM-HDFCBK")
    message: str = Field(..., description="Raw bank transaction SMS text")
    received_at: Optional[str] = Field(default=None, description="ISO timestamp from phone")


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "VoiceVault SMS Webhook"}


@app.post("/api/v1/sms-webhook")
def ingest_bank_sms(
    payload: IncomingSMSPayload,
    x_webhook_secret: Optional[str] = Header(default=None),
):
    if x_webhook_secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid or missing X-Webhook-Secret header.")

    try:
        parsed = parse_indian_bank_sms(
            sms_text=payload.message,
            sender=payload.sender,
            received_at=payload.received_at,
        )
    except SMSParseError as exc:
        # Return 200 with ignored status so phone forwarders don't endlessly retry OTPs
        return {"status": "ignored", "reason": str(exc)}

    df = pd.DataFrame([parsed])
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    batch_id = f"SMS-{datetime.now().strftime('%Y%m%d')}"

    inserted, skipped = insert_verified_transactions(
        df=df,
        batch_id=batch_id,
        filename=f"Live SMS ({parsed['sender']})",
        bank_name=parsed["sender"],
        account_label=parsed["account_label"],
        statement_month=parsed["tx_date"][:7],
        imported_at=now_str,
    )

    return {
        "status": "inserted" if inserted > 0 else "duplicate_skipped",
        "inserted": inserted,
        "skipped": skipped,
        "parsed_transaction": parsed,
    }