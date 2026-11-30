import io
import os
import tempfile
import speech_recognition as sr
import streamlit as st
from utils.voice_engine import answer_financial_query

try:
    import pyttsx3
    HAS_PYTTSX3 = True
except ImportError:
    HAS_PYTTSX3 = False

try:
    from gtts import gTTS
    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

LANG_CODES = {
    "English": ("en-IN", "en"),
    "Hindi": ("hi-IN", "hi"),
    "Telugu": ("te-IN", "te"),
}


def transcribe_wav_bytes(audio_bytes: bytes, stt_lang: str) -> str:
    recognizer = sr.Recognizer()
    with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
        audio_data = recognizer.record(source)
    return recognizer.recognize_google(audio_data, language=stt_lang)


def generate_tts_audio(text: str, tts_lang: str, rate: int = 175) -> tuple[bytes, str]:
    """
    Uses offline pyttsx3 (WAV) on Windows when available, and automatically
    falls back to gTTS (MP3) on Linux / Streamlit Cloud servers.
    """
    clean_text = (
        text.replace("**", "")
        .replace("`", "")
        .replace("#", "")
        .replace("*", "")
        .replace("₹", "Rupees ")
    )

    if HAS_PYTTSX3:
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".wav")
        os.close(tmp_fd)
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", rate)
            engine.setProperty("volume", 1.0)
            for v in engine.getProperty("voices"):
                if any(k in v.name.lower() for k in ["heera", "ravi", "india", "zira"]):
                    engine.setProperty("voice", v.id)
                    break
            engine.save_to_file(clean_text, tmp_path)
            engine.runAndWait()
            engine.stop()
            with open(tmp_path, "rb") as f:
                return f.read(), "audio/wav"
        except Exception:
            pass
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    if HAS_GTTS:
        tts = gTTS(text=clean_text, lang=tts_lang, slow=False)
        mp3_fp = io.BytesIO()
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        return mp3_fp.read(), "audio/mp3"

    raise RuntimeError("No TTS engine available. Install pyttsx3 or gTTS.")


def render_ask_my_money(tx_df, sub_df):
    lang = st.session_state.get("language", "English")
    stt_lang, tts_lang = LANG_CODES.get(lang, ("en-IN", "en"))

    st.markdown("## 🎙️ Ask My Money — Live Voice Finance Studio")
    st.caption(f"Speak into your microphone in **{lang}** ({stt_lang}) or type your question below.")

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

            if st.button("🔊 Listen to Answer", key=f"tts_btn_{idx}"):
                with st.spinner("Generating voice response..."):
                    try:
                        audio_bytes, audio_fmt = generate_tts_audio(msg["text"], tts_lang)
                        st.audio(audio_bytes, format=audio_fmt, autoplay=True)
                    except Exception as e:
                        st.error(f"Audio playback error: {e}")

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