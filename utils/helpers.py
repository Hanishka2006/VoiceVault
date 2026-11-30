def format_inr(amount: float, decimals: int = 0) -> str:
    """Formats numbers in Indian numbering system (e.g., ₹1,24,500)."""
    is_neg = amount < 0
    amount = abs(float(amount))
    if decimals > 0:
        formatted = f"{amount:.{decimals}f}"
        int_part, dec_part = formatted.split(".")
    else:
        int_part = str(int(round(amount)))
        dec_part = None

    if len(int_part) > 3:
        last_three = int_part[-3:]
        rest = int_part[:-3]
        parts = []
        while len(rest) > 2:
            parts.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.append(rest)
        int_part = ",".join(reversed(parts)) + "," + last_three

    res = f"₹{int_part}"
    if dec_part:
        res += f".{dec_part}"
    return f"-{res}" if is_neg else res


UI_STRINGS = {
    "English": {
        "greeting": "Good Morning! Welcome to VoiceVault.",
        "subtitle": "Understand your money through simple conversations.",
        "ask_heading": "Ask Your Money",
        "ask_sub": "Your money. Your questions. Simple answers.",
        "mic_hint": "Tap the microphone and ask anything about your money.",
        "lang_badge": "Active Voice & NLP Language: English (India)",
    },
    "Hindi": {
        "greeting": "सुप्रभात! VoiceVault में आपका स्वागत है।",
        "subtitle": "सरल बातचीत के माध्यम से अपने पैसों को समझें।",
        "ask_heading": "अपने पैसों से पूछें (Ask Your Money)",
        "ask_sub": "आपका पैसा। आपके सवाल। सरल जवाब।",
        "mic_hint": "माइक्रोफ़ोन पर टैप करें और अपने खर्चों के बारे में कुछ भी पूछें।",
        "lang_badge": "सक्रिय भाषा: हिन्दी (Hindi - India)",
    },
    "Telugu": {
        "greeting": "శుభోదయం! VoiceVault కి స్వాగతం.",
        "subtitle": "సరళమైన సంభాషణల ద్వారా మీ ఖర్చులను అర్థం చేసుకోండి.",
        "ask_heading": "మీ డబ్బును అడగండి (Ask Your Money)",
        "ask_sub": "మీ డబ్బు. మీ ప్రశ్నలు. సులభమైన సమాధానాలు.",
        "mic_hint": "మైక్రోఫోన్ నొక్కి మీ ఖర్చుల గురించి ఏదైనా అడగండి.",
        "lang_badge": "యాక్టివ్ భాష: తెలుగు (Telugu - India)",
    },
}


def get_text(lang: str, key: str) -> str:
    return UI_STRINGS.get(lang, UI_STRINGS["English"]).get(key, UI_STRINGS["English"][key])