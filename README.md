# 🎙️ VoiceVault – Your Personal Finance Voice Assistant

**VoiceVault** is a conversational personal finance web application built with **Python, Streamlit, FastAPI, SQLite, and Plotly**. Designed for Indian banking and UPI workflows, it lets users unlock and import monthly bank statement PDFs, ingest real-time bank SMS alerts via a FastAPI webhook, and ask natural-language voice or text questions about their money in **English, Hindi, and Telugu**.

---

## ✨ Key Features

- **🔐 Mobile OTP Authentication & Data Isolation:** 2-step mobile number OTP login gate (`+91`) with per-user SQLite data isolation (`user_phone`).
- **📄 Encrypted Bank Statement PDF Parser:** Decrypts password-protected Indian bank statements (Bandhan Bank, HDFC, SBI, ICICI, Axis, Kotak, etc.) strictly in volatile RAM without saving passwords, extracts debit/credit tables and UPI references, supports OCR fallback for scanned PDFs, and prevents duplicate imports via SHA-256 transaction hashing.
- **⚡ Real-Time SMS Webhook (`FastAPI`):** Receives instant Indian bank debit/credit SMS alerts via `POST /api/v1/sms-webhook`, filters out OTP/promotional messages, extracts merchants and UPI RRNs, and writes straight to `voicevault.db`.
- **🎙️ Ask My Money (Multilingual Voice & Chat Studio):** Live browser microphone recording (`st.audio_input` + `SpeechRecognition` in `en-IN`, `hi-IN`, `te-IN`), editable transcripts, ledger-grounded Q&A, and cross-platform Text-to-Speech (`pyttsx3` offline on Windows, `gTTS` fallback on Linux/Cloud).
- **📊 Interactive Analytics & Ledger Views:**
  - **Dashboard:** INR-formatted KPIs (`₹`), statement-period filters, Plotly bar/donut charts, and recent activity.
  - **Transactions:** Multi-filter search across merchants, categories, payment methods, and date ranges with itemized receipt previews.
  - **SpendTrace:** Interactive map (`Plotly Scattermap`) separating verified merchant addresses from simulated fallback coordinates.
  - **Subscription Watch:** Recurring AutoPay detection, annualized projections, and duplicate subscription alerts.
  - **Spending Insights & Smart Reminders:** Daily burn trends, anomaly spike detection, and overdue/upcoming bill tracking.

---

## 🏗️ Project Structure

```text
VoiceVault/
├── .streamlit/
│   └── config.toml              # Dark fintech theme configuration
├── app.py                       # Main Streamlit entry point & Mobile OTP login gate
├── webhook_api.py               # FastAPI real-time SMS ingestion server
├── requirements.txt             # Python dependencies
├── packages.txt                 # System packages (tesseract-ocr) for Linux/Cloud
├── database/
│   ├── __init__.py
│   └── db_manager.py            # SQLite schema, SHA-256 deduplication & user isolation
├── utils/
│   ├── __init__.py
│   ├── helpers.py               # Indian Rupee (₹) formatting & EN/HI/TE strings
│   ├── otp_auth.py              # Indian phone validation & OTP verification
│   ├── pdf_parser.py            # In-memory PDF decryption, table/regex parser & OCR
│   ├── sms_parser.py            # Indian bank SMS regex parser & OTP blocker
│   ├── styles.py                # Custom dark fintech CSS
│   └── voice_engine.py          # Deterministic ledger-grounded Q&A engine
└── views/
    ├── __init__.py
    ├── ask_my_money.py          # Live mic STT, chat history & TTS playback
    ├── dashboard.py             # KPIs, period selector & spending overview
    ├── import_statements.py     # PDF upload, unlock, editable preview & batch deletion
    ├── insights.py              # Interactive Plotly category & trend analytics
    ├── reminders.py             # Upcoming & overdue payment tracker
    ├── settings.py              # Language, voice, privacy & database controls
    ├── spend_trace.py           # Merchant address vs. simulated map trace
    ├── subscriptions.py         # Recurring payment & overlap monitor
    └── transactions.py          # Searchable ledger & receipt inspector