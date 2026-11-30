import streamlit as st
from database.db_manager import init_db


def render_settings():
    st.markdown("## ⚙️ Settings & Security Controls")
    st.caption("Manage language, voice preferences, permissions, and local demo data.")

    # Security Assurance Banner (Explicitly prohibits UPI PINs, OTPs, Passwords)
    st.success(
        "🔒 **Zero-Credential Security Guarantee:** VoiceVault operates in read-only ledger intelligence mode. "
        "We **never** ask for, store, or process your bank passwords, UPI PINs, CVVs, or SMS OTPs."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🌐 Language & Voice Assistant")
        current_lang = st.session_state.get("language", "English")
        new_lang = st.selectbox(
            "Preferred Assistant Language",
            ["English", "Hindi", "Telugu"],
            index=["English", "Hindi", "Telugu"].index(current_lang),
        )
        if new_lang != current_lang:
            st.session_state["language"] = new_lang
            st.rerun()

        tts_voice = st.selectbox(
            "Voice Response Profile",
            ["Priya (Warm Indian English / Multilingual)", "Aarav (Clear Neutral)", "Ananya (Expressive)"],
        )
        speech_rate = st.slider("Voice Playback Speed", min_value=0.75, max_value=1.50, value=1.0, step=0.05)
        auto_tts = st.toggle("Auto-play voice responses after query", value=False)

        st.markdown("### 🔔 Notification Preferences")
        st.checkbox("Alert me 3 days before bill or credit card due dates", value=True)
        st.checkbox("Notify on duplicate or overlapping subscriptions", value=True)
        st.checkbox("Flag unusual category spending spikes (>2x median)", value=True)

    with col2:
        st.markdown("### 🛡️ Privacy & Device Permissions")
        mic_perm = st.toggle("Microphone Access (Required for live STT capture)", value=False)
        if mic_perm:
            st.caption("Microphone toggle enabled in UI preferences. Connect browser WebAudio / Whisper backend to stream live voice.")
        else:
            st.caption("Microphone is currently muted. Text and simulated voice prompts remain active.")

        loc_perm = st.toggle("Location Evidence Matching (Merchant Verification)", value=True)
        st.caption(
            "When enabled, SpendTrace compares verified merchant addresses against simulated city-level coordinates. "
            "No background GPS tracking is performed."
        )

        st.markdown("---")
        st.markdown("### 🗄️ Sample Data Management")
        st.markdown(
            "Reset the local SQLite database (`voicevault.db`) to restore all 35 original Indian transactions, "
            "receipts, subscriptions, and overdue reminders."
        )
        if st.button("🔄 Reset Sample Database to Defaults", type="primary"):
            init_db(force_reset=True)
            st.session_state.pop("vv_chat_history", None)
            st.session_state.pop("selected_tx_id", None)
            st.success("Sample database reset successfully!")
            st.rerun()