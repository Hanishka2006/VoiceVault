import hashlib
import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path(__file__).parent.parent / "voicevault.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(force_reset: bool = False):
    if force_reset and DB_PATH.exists():
        DB_PATH.unlink()

    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS statement_imports (
            batch_id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            bank_name TEXT NOT NULL,
            account_label TEXT NOT NULL,
            statement_month TEXT NOT NULL,
            imported_at TEXT NOT NULL,
            row_count INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id TEXT PRIMARY KEY,
            tx_hash TEXT UNIQUE,
            batch_id TEXT,
            tx_date TEXT NOT NULL,
            tx_time TEXT NOT NULL,
            merchant TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            tx_type TEXT DEFAULT 'DEBIT',
            balance REAL,
            payment_method TEXT NOT NULL,
            upi_ref TEXT,
            description TEXT,
            status TEXT DEFAULT 'Completed',
            merchant_address TEXT,
            verified_lat REAL,
            verified_lon REAL,
            sim_user_lat REAL,
            sim_user_lon REAL,
            location_type TEXT,
            receipt_json TEXT
        );

        CREATE TABLE IF NOT EXISTS subscriptions (
            id TEXT PRIMARY KEY,
            service_name TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            frequency TEXT NOT NULL,
            next_renewal TEXT NOT NULL,
            payment_method TEXT NOT NULL,
            status TEXT DEFAULT 'Active',
            duplicate_flag INTEGER DEFAULT 0,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS reminders (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            merchant TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            due_date TEXT NOT NULL,
            status TEXT NOT NULL,
            autopay INTEGER DEFAULT 0
        );
    """)

    conn.commit()
    conn.close()


def compute_tx_hash(account_label: str, tx_date: str, description: str, amount: float, tx_type: str, upi_ref: str) -> str:
    raw = (
        f"{account_label.strip().lower()}|{tx_date.strip()}|"
        f"{description.strip().lower()}|{round(float(amount), 2)}|"
        f"{tx_type.upper()}|{(upi_ref or '').strip().lower()}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def insert_verified_transactions(
    df: pd.DataFrame,
    batch_id: str,
    filename: str,
    bank_name: str,
    account_label: str,
    statement_month: str,
    imported_at: str,
) -> tuple[int, int]:
    conn = get_connection()
    cur = conn.cursor()

    inserted = 0
    skipped = 0

    for _, row in df.iterrows():
        tx_date = str(row["tx_date"]).strip()
        description = str(row["description"]).strip()
        merchant = str(row.get("merchant") or description[:40]).strip()
        category = str(row.get("category") or "Others").strip()
        amount = float(row["amount"])
        tx_type = str(row.get("tx_type") or "DEBIT").strip().upper()
        balance = float(row["balance"]) if pd.notna(row.get("balance")) and row.get("balance") != "" else None
        payment_method = str(row.get("payment_method") or "Bank Transfer").strip()
        upi_ref = str(row.get("upi_ref") or "").strip()

        tx_hash = compute_tx_hash(account_label, tx_date, description, amount, tx_type, upi_ref)
        tx_id = f"TXN-{tx_hash[:10].upper()}"

        try:
            cur.execute("""
                INSERT INTO transactions (
                    id, tx_hash, batch_id, tx_date, tx_time, merchant, category,
                    amount, tx_type, balance, payment_method, upi_ref, description,
                    status, merchant_address, verified_lat, verified_lon,
                    sim_user_lat, sim_user_lon, location_type, receipt_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                tx_id,
                tx_hash,
                batch_id,
                tx_date,
                "00:00",
                merchant,
                category,
                amount,
                tx_type,
                balance,
                payment_method,
                upi_ref,
                description,
                "Completed",
                "Not specified in bank statement",
                17.4485,
                78.3908,
                17.4485,
                78.3908,
                "Bank Statement Record",
                None,
            ))
            inserted += 1
        except sqlite3.IntegrityError:
            skipped += 1

    if inserted > 0:
        cur.execute("""
            INSERT OR REPLACE INTO statement_imports
            (batch_id, filename, bank_name, account_label, statement_month, imported_at, row_count)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (batch_id, filename, bank_name, account_label, statement_month, imported_at, inserted))

    conn.commit()
    conn.close()
    return inserted, skipped


def get_statement_imports_df() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM statement_imports ORDER BY imported_at DESC", conn)
    conn.close()
    return df


def delete_statement_batch(batch_id: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM transactions WHERE batch_id = ?", (batch_id,))
    cur.execute("DELETE FROM statement_imports WHERE batch_id = ?", (batch_id,))
    conn.commit()
    conn.close()


def delete_all_imported_data():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM transactions")
    cur.execute("DELETE FROM statement_imports")
    conn.commit()
    conn.close()


def get_transactions_df() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM transactions ORDER BY tx_date DESC, id DESC", conn)
    conn.close()
    return df


def get_subscriptions_df() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM subscriptions ORDER BY amount DESC", conn)
    conn.close()
    return df


def get_reminders_df() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM reminders ORDER BY due_date ASC", conn)
    conn.close()
    return df


def mark_reminder_paid(reminder_id: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE reminders SET status = 'Paid' WHERE id = ?", (reminder_id,))
    conn.commit()
    conn.close()