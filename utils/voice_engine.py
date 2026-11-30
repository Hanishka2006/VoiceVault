import re
import pandas as pd
from utils.helpers import format_inr


def answer_financial_query(question: str, tx_df: pd.DataFrame, sub_df: pd.DataFrame, lang: str = "English") -> dict:
    if tx_df.empty:
        return {
            "answer": "No bank statement transactions found. Please import a statement first.",
            "highlight_metric": "0 Transactions",
            "highlight_label": "Empty Ledger",
            "matched_tx_id": None,
        }

    q = question.strip().lower()
    debits = tx_df[tx_df["tx_type"] == "DEBIT"] if "tx_type" in tx_df.columns else tx_df

    # 1. Exact amount & count queries (e.g., "how many times i used to send 100 rupees" or "why was 499 deducted")
    amount_match = re.search(r"₹?\s*(\d+(?:\.\d+)?)", q)
    if amount_match and any(w in q for w in ["how many", "times", "why", "where", "deducted", "spent", "send", "sent", "paid", "rupees", "₹"]):
        target_amt = float(amount_match.group(1))
        matches = tx_df[tx_df["amount"].round(0) == round(target_amt)]
        if not matches.empty:
            lines = [
                f"- **{r['tx_date']}** | {r['merchant']} — **{format_inr(r['amount'], 2)}** ({r['tx_type']}) • `{r['description'][:50]}`"
                for _, r in matches.head(10).iterrows()
            ]
            return {
                "answer": f"Found **{len(matches)} transaction(s)** of **{format_inr(target_amt)}** in your imported statements:\n\n" + "\n".join(lines),
                "highlight_metric": f"{len(matches)}x ({format_inr(matches['amount'].sum())})",
                "highlight_label": f"Matches for {format_inr(target_amt)}",
                "matched_tx_id": matches.iloc[0]["id"],
            }
        return {
            "answer": f"No transactions of **{format_inr(target_amt)}** were found in your imported statements.",
            "highlight_metric": "0 Matches",
            "highlight_label": format_inr(target_amt),
            "matched_tx_id": None,
        }

    # 2. Category-specific spending
    categories = ["food", "shopping", "travel", "bills", "entertainment", "others"]
    matched_cat = next((c for c in categories if c in q), None)
    if matched_cat:
        cat_proper = matched_cat.capitalize()
        cat_df = debits[debits["category"] == cat_proper]
        total = cat_df["amount"].sum()
        return {
            "answer": f"You spent **{format_inr(total, 2)}** on **{cat_proper}** across **{len(cat_df)} transactions**.",
            "highlight_metric": format_inr(total, 2),
            "highlight_label": f"{cat_proper} Spend",
            "matched_tx_id": None,
        }

    # 3. Overall Imported Statement Summary (All dates in ledger)
    total_debit = debits["amount"].sum()
    cat_breakdown = debits.groupby("category")["amount"].sum().sort_values(ascending=False)
    top_cat = cat_breakdown.index[0] if not cat_breakdown.empty else "None"
    top_val = cat_breakdown.iloc[0] if not cat_breakdown.empty else 0.0
    date_min, date_max = tx_df["tx_date"].min(), tx_df["tx_date"].max()

    return {
        "answer": (
            f"Across your imported statement (**{date_min}** to **{date_max}**), total debits are **{format_inr(total_debit, 2)}** across **{len(debits)} transactions**.\n\n"
            f"- **Highest Spending Category:** {top_cat} ({format_inr(top_val, 2)})\n"
            f"- **Tip:** Ask about a specific amount (e.g., *100 rupees*), category, or merchant."
        ),
        "highlight_metric": format_inr(total_debit, 2),
        "highlight_label": f"Total Debits ({date_min} to {date_max})",
        "matched_tx_id": None,
    }


def get_voice_pipeline_status() -> dict:
    return {
        "stt_ready": True,
        "stt_engine": "Ready for Whisper / Google Cloud Speech-to-Text API (en-IN, hi-IN, te-IN)",
        "tts_ready": True,
        "tts_engine": "Ready for Neural TTS / Coqui / Edge-TTS (en-IN, hi-IN, te-IN)",
        "live_mic_active": False,
    }