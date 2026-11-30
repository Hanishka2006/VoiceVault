import io
import os
import tempfile
import pyttsx3
import speech_recognition as sr
import streamlit as st
from utils.voice_engine import answer_financial_query

LANG_CODES = {
    "English": "en-IN",
    "Hindi": "hi-IN",
    "Telugu": "te-IN",
}


def transcribe_wav_bytes(audio_bytes: bytes, stt_lang: str) -> str:
    recognizer = sr.Recognizer()
    with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data, language=stt_lang)


def generate_pyttsx3_wav(text: str, rate: int = 175) -> bytes:
    """
    Synthesizes speech offline using Windows SAPI5 via pyttsx3,
    writes to a temporary WAV file, and returns raw bytes for browser playback.
    """
    clean_text = (
        text.replace("**", "")
        .replace("`", "")
        .replace("#", "")
        .replace("*", "")
        .replace("₹", "Rupees ")
    )

    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".wav")
    os.close(tmp_fd)

    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", rate)
        engine.setProperty("volume", 1.0)

        # Prefer an Indian English or female voice if installed on Windows
        voices = engine.getProperty("voices")
        for v in voices:
            if any(k in v.name.lower() for k in ["heera", "ravi", "india", "zira"]):
                engine.setProperty("voice", v.id)
                break

        engine.save_to_file(clean_text, tmp_path)
        engine.runAndWait()
        engine.stop()

        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def render_ask_my_money(tx_df, sub_df):
    lang = st.session_state.get("language", "English")
    stt_lang = LANG_CODES.get(lang, "en-IN")

    st.markdown("## 🎙️ Ask My Money — Live Voice Finance Studio")
    st.caption(f"Speak into your microphone in **{lang}** ({stt_lang}) with offline **pyttsx3** voice responses.")

    if "vv_chat_history" not in st.session_state:
        st.session_state["vv_chat_history"] = [
            {
                "role": "assistant",
                "text": "Namaste! Tap the microphone recorder below, speak your question, and I will answer from your VoiceVault ledger.",
                "metric": f"{len(tx_df)} Records",
                "label": "Ledger Connected",
            }
        ]

    if "recognized_transcript" not in st.session_state:
        st.session_state["recognized_transcript"] = ""

    # Handle incoming quick query from Dashboard
    pending = st.session_state.pop("pending_voice_query", None)
    if pending:
        res = answer_financial_query(pending, tx_df, sub_df, lang)
        st.session_state["vv_chat_history"].append({"role": "user", "text": pending})
        st.session_state["vv_chat_history"].append({
            "role": "assistant",
            "text": res["answer"],
            "metric": res["highlight_metric"],
            "label": res["highlight_label"],
        })

    # Real Browser Microphone Recorder
    st.markdown("### 🎤 Record Your Voice Question")
    audio_file = st.audio_input(f"Click the mic icon to record ({lang})", key="live_mic_recorder")

    if audio_file is not None:
        audio_bytes = audio_file.getvalue()
        audio_sig = hash(audio_bytes)
        if st.session_state.get("last_audio_sig") != audio_sig:
            with st.spinner(f"Transcribing your {lang} voice ({stt_lang})..."):
                try:
                    transcript = transcribe_wav_bytes(audio_bytes, stt_lang)
                    st.session_state["recognized_transcript"] = transcript
                    st.session_state["last_audio_sig"] = audio_sig
                    st.success(f"Recognized: **{transcript}**")
                except sr.UnknownValueError:
                    st.warning("Could not understand the audio clearly. Please speak closer to the mic and try again.")
                except sr.RequestError as e:
                    st.error(f"Speech recognition service error: {e}")

    # Editable Recognized Text + Send Button
    edit_col, send_col = st.columns([4, 1])
    with edit_col:
        edited_query = st.text_input(
            "Recognized Question (Editable before sending)",
            value=st.session_state["recognized_transcript"],
            placeholder="Your spoken words appear here — or type directly...",
        )
    with send_col:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        send_clicked = st.button("Send Question ➤", type="primary", use_container_width=True)

    if send_clicked and edited_query.strip():
        q_clean = edited_query.strip()
        res = answer_financial_query(q_clean, tx_df, sub_df, lang)
        st.session_state["vv_chat_history"].append({"role": "user", "text": q_clean})
        st.session_state["vv_chat_history"].append({
            "role": "assistant",
            "text": res["answer"],
            "metric": res["highlight_metric"],
            "label": res["highlight_label"],
        })
        st.session_state["recognized_transcript"] = ""
        st.rerun()

    st.markdown("---")
    st.markdown("### 💬 Conversation History")

    for idx, msg in enumerate(st.session_state["vv_chat_history"]):
        if msg["role"] == "user":
            st.markdown(f"<div class='chat-user'><strong>You:</strong> {msg['text']}</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="chat-ai">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span class="badge-purple">VoiceVault AI</span>
                    <span class="badge-green">{msg.get('label', '')}: <strong>{msg.get('metric', '')}</strong></span>
                </div>
                <div>{msg['text']}</div>
            </div>
            """, unsafe_allow_html=True)

            # Offline pyttsx3 WAV Playback
            if st.button("🔊 Listen to Answer", key=f"tts_btn_{idx}"):
                with st.spinner("Synthesizing offline voice response..."):
                    try:
                        wav_bytes = generate_pyttsx3_wav(msg["text"])
                        st.audio(wav_bytes, format="audio/wav", autoplay=True)
                    except Exception as e:
                        st.error(f"pyttsx3 audio error: {e}")

    follow_up = st.chat_input("Ask a follow-up question...")
    if follow_up:
        res = answer_financial_query(follow_up, tx_df, sub_df, lang)
        st.session_state["vv_chat_history"].append({"role": "user", "text": follow_up})
        st.session_state["vv_chat_history"].append({
            "role": "assistant",
            "text": res["answer"],
            "metric": res["highlight_metric"],
            "label": res["highlight_label"],
        })
        st.rerun()