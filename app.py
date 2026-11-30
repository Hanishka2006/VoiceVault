import streamlit as st
from database.db_manager import (
    get_reminders_df,
    get_subscriptions_df,
    get_transactions_df,
    init_db,
)
from utils.otp_auth import (
    OTPAuthError,
    normalize_indian_phone,
    send_phone_otp,
    verify_phone_otp,
)
from utils.styles import inject_custom_css
from views.ask_my_money import render_ask_my_money
from views.dashboard import render_dashboard
from views.import_statements import render_import_statements
from views.insights import render_insights
from views.reminders import render_reminders
from views.settings import render_settings
from views.spend_trace import render_spend_trace
from views.subscriptions import render_subscriptions
from views.transactions import render_transactions

st.set_page_config(
    page_title="VoiceVault – Your Personal Finance Voice Assistant",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize SQLite DB and Custom Fintech Theme
init_db(force_reset=False)
inject_custom_css()

# Session Authentication & Navigation Defaults
if "vault_authenticated" not in st.session_state:
    st.session_state["vault_authenticated"] = False
if "user_phone" not in st.session_state:
    st.session_state["user_phone"] = ""
if "nav_page" not in st.session_state:
    st.session_state["nav_page"] = "Dashboard"
if "language" not in st.session_state:
    st.session_state["language"] = "English"


def render_login_gate():
    _, center_col, _ = st.columns([1.1, 1.5, 1.1])
    with center_col:
        st.markdown("<div style='height:40px;'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div class="vv-voice-hero" style="padding:28px 24px;">
            <div style="font-size:40px; margin-bottom:8px;">📱</div>
            <h2 style="margin-bottom:4px;">Sign in with Mobile OTP</h2>
            <p style="color:#94A3B8; font-size:0.9rem;">
                Verify your phone number to access your private VoiceVault ledger, uploaded statements, and real-time SMS webhook feed.
            </p>
        </div>
        """, unsafe_allow_html=True)

        phone_raw = st.text_input(
            "Mobile Number (+91)",
            placeholder="e.g., 9876543210",
            key="login_phone_input",
        )

        if st.button("📩 Send 6-Digit OTP", type="primary", use_container_width=True):
            try:
                phone_e164 = normalize_indian_phone(phone_raw)
                status_msg = send_phone_otp(phone_e164, st.session_state)
                st.session_state["otp_sent"] = True
                st.info(status_msg)
            except OTPAuthError as e:
                st.error(str(e))

        if st.session_state.get("otp_sent"):
            otp_input = st.text_input(
                "Enter 6-Digit OTP",
                max_chars=6,
                placeholder="••••••",
                key="login_otp_input",
            )
            if st.button("✅ Verify & Unlock Vault", type="primary", use_container_width=True):
                try:
                    phone_e164 = normalize_indian_phone(phone_raw)
                    if verify_phone_otp(phone_e164, otp_input, st.session_state):
                        st.session_state["vault_authenticated"] = True
                        st.session_state["user_phone"] = phone_e164
                        st.session_state.pop("otp_sent", None)
                        st.rerun()
                except OTPAuthError as e:
                    st.error(str(e))

        st.caption(
            "🔒 Zero-Knowledge Local Storage: VoiceVault never asks for bank passwords, UPI PINs, or net banking credentials."
        )


# Block all financial views until authenticated via Mobile OTP
if not st.session_state["vault_authenticated"]:
    render_login_gate()
    st.stop()

NAV_ITEMS = [
    ("Dashboard", "🏠"),
    ("Import Statements", "📄"),
    ("Ask My Money", "🎙️"),
    ("Transactions", "💳"),
    ("SpendTrace", "📍"),
    ("Subscription Watch", "🔄"),
    ("Spending Insights", "📈"),
    ("Smart Reminders", "⏰"),
    ("Settings", "⚙️"),
]

# Left Sidebar Navigation
with st.sidebar:
    st.markdown("""
    <div class="vv-brand">
        <div class="vv-logo-icon">🎙️</div>
        <div>
            <div class="vv-brand-title">VoiceVault</div>
            <div class="vv-brand-sub">Personal Finance Voice AI</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    for label, icon in NAV_ITEMS:
        is_active = st.session_state["nav_page"] == label
        btn_type = "primary" if is_active else "secondary"
        if st.button(f"{icon}  {label}", key=f"nav_{label}", use_container_width=True, type=btn_type):
            st.session_state["nav_page"] = label
            st.rerun()

    st.markdown("---")

    # Multilingual Selector (English, Hindi, Telugu)
    selected_lang = st.selectbox(
        "🌐 Assistant Language",
        ["English", "Hindi", "Telugu"],
        index=["English", "Hindi", "Telugu"].index(st.session_state["language"]),
    )
    if selected_lang != st.session_state["language"]:
        st.session_state["language"] = selected_lang
        st.rerun()

    # Authenticated User Profile Footer
    masked_phone = st.session_state.get("user_phone", "+91 XXXXXXXXXX")
    st.markdown(f"""
    <div class="vv-profile-card">
        <div style="display:flex; align-items:center; gap:10px;">
            <div style="width:36px; height:36px; border-radius:50%; background:linear-gradient(135deg,#10B981,#3B82F6);
                        display:flex; align-items:center; justify-content:center; font-weight:700; color:#090D16;">
                VV
            </div>
            <div>
                <div style="font-weight:700; font-size:0.88rem; color:#F8FAFC;">{masked_phone}</div>
                <div style="font-size:0.74rem; color:#34D399;">● OTP Verified • Unlocked</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    if st.button("🔒 Lock & Sign Out", use_container_width=True):
        st.session_state["vault_authenticated"] = False
        st.session_state["user_phone"] = ""
        st.session_state.pop("otp_sent", None)
        st.rerun()

# Load Fresh Data from SQLite
tx_df = get_transactions_df()
sub_df = get_subscriptions_df()
rem_df = get_reminders_df()

# Route Active Page
page = st.session_state["nav_page"]

if page == "Dashboard":
    render_dashboard(tx_df, sub_df, rem_df)
elif page == "Import Statements":
    render_import_statements()
elif page == "Ask My Money":
    render_ask_my_money(tx_df, sub_df)
elif page == "Transactions":
    render_transactions(tx_df)
elif page == "SpendTrace":
    render_spend_trace(tx_df)
elif page == "Subscription Watch":
    render_subscriptions(sub_df)
elif page == "Spending Insights":
    render_insights(tx_df)
elif page == "Smart Reminders":
    render_reminders(rem_df)
elif page == "Settings":
    render_settings()