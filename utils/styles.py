import streamlit as st


def inject_custom_css():
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

        :root {
            --bg-primary: #090D16;
            --bg-card: #111827;
            --bg-card-hover: #172033;
            --border-subtle: rgba(148, 163, 184, 0.14);
            --accent-purple: #7C3AED;
            --accent-blue: #3B82F6;
            --accent-green: #10B981;
            --accent-amber: #F59E0B;
            --accent-red: #EF4444;
            --text-main: #F8FAFC;
            --text-muted: #94A3B8;
        }

        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
            background-color: var(--bg-primary);
            color: var(--text-main);
        }

        h1, h2, h3, h4 {
            font-family: 'Plus Jakarta Sans', sans-serif;
            letter-spacing: -0.02em;
        }

        /* Hide default Streamlit chrome */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header[data-testid="stHeader"] {
            background: rgba(9, 13, 22, 0.75);
            backdrop-filter: blur(10px);
        }

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0B101D 0%, #0F172A 100%);
            border-right: 1px solid var(--border-subtle);
        }

        /* Brand Logo Box */
        .vv-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 8px 4px 18px 4px;
            border-bottom: 1px solid var(--border-subtle);
            margin-bottom: 14px;
        }
        .vv-logo-icon {
            width: 40px;
            height: 40px;
            border-radius: 12px;
            background: linear-gradient(135deg, #7C3AED 0%, #3B82F6 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            box-shadow: 0 0 20px rgba(124, 58, 237, 0.45);
        }
        .vv-brand-title {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-weight: 800;
            font-size: 1.25rem;
            background: linear-gradient(90deg, #FFFFFF 20%, #A78BFA 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            line-height: 1.1;
        }
        .vv-brand-sub {
            font-size: 0.72rem;
            color: var(--text-muted);
        }

        /* Fintech KPI Metric Cards */
        .vv-kpi-card {
            background: linear-gradient(145deg, #111827 0%, #0F172A 100%);
            border: 1px solid var(--border-subtle);
            border-radius: 16px;
            padding: 20px;
            transition: all 0.25s ease;
            position: relative;
            overflow: hidden;
        }
        .vv-kpi-card:hover {
            transform: translateY(-3px);
            border-color: rgba(124, 58, 237, 0.5);
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.4);
        }
        .vv-kpi-label {
            font-size: 0.82rem;
            color: var(--text-muted);
            font-weight: 500;
            margin-bottom: 8px;
        }
        .vv-kpi-value {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 1.65rem;
            font-weight: 700;
            color: #FFFFFF;
            margin-bottom: 6px;
        }
        .vv-kpi-delta-pos {
            font-size: 0.78rem;
            color: #10B981;
            font-weight: 600;
        }
        .vv-kpi-delta-warn {
            font-size: 0.78rem;
            color: #F59E0B;
            font-weight: 600;
        }

        /* Hero Voice Assistant Card */
        .vv-voice-hero {
            background: radial-gradient(circle at top right, rgba(124, 58, 237, 0.22), transparent 55%),
                        radial-gradient(circle at bottom left, rgba(59, 130, 246, 0.16), transparent 55%),
                        #111827;
            border: 1px solid rgba(124, 58, 237, 0.35);
            border-radius: 22px;
            padding: 32px 24px;
            text-align: center;
            margin: 18px 0 24px 0;
            box-shadow: 0 20px 45px rgba(0, 0, 0, 0.45);
        }

        /* Glowing Circular Microphone Orb */
        .vv-mic-orb-wrap {
            display: flex;
            justify-content: center;
            align-items: center;
            margin: 18px 0 12px 0;
        }
        .vv-mic-orb {
            width: 86px;
            height: 86px;
            border-radius: 50%;
            background: linear-gradient(135deg, #7C3AED 0%, #3B82F6 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 34px;
            color: white;
            box-shadow: 0 0 0 0 rgba(124, 58, 237, 0.7);
            animation: pulse-ring 2.2s infinite;
        }
        @keyframes pulse-ring {
            0% { box-shadow: 0 0 0 0 rgba(124, 58, 237, 0.65); }
            70% { box-shadow: 0 0 0 22px rgba(124, 58, 237, 0); }
            100% { box-shadow: 0 0 0 0 rgba(124, 58, 237, 0); }
        }

        /* Animated Soundwave Bars */
        .vv-soundwave {
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 5px;
            height: 28px;
            margin: 10px auto;
        }
        .vv-bar {
            width: 4px;
            height: 10px;
            border-radius: 4px;
            background: linear-gradient(180deg, #A78BFA, #3B82F6);
            animation: wave 1.1s ease-in-out infinite;
        }
        .vv-bar:nth-child(2) { animation-delay: 0.15s; }
        .vv-bar:nth-child(3) { animation-delay: 0.30s; }
        .vv-bar:nth-child(4) { animation-delay: 0.45s; }
        .vv-bar:nth-child(5) { animation-delay: 0.30s; }
        .vv-bar:nth-child(6) { animation-delay: 0.15s; }
        .vv-bar:nth-child(7) { animation-delay: 0.05s; }
        @keyframes wave {
            0%, 100% { height: 8px; opacity: 0.55; }
            50% { height: 26px; opacity: 1; }
        }

        /* Standard Fintech Surface Card */
        .vv-card {
            background: #111827;
            border: 1px solid var(--border-subtle);
            border-radius: 16px;
            padding: 18px 20px;
            margin-bottom: 14px;
            transition: border-color 0.2s ease;
        }
        .vv-card:hover {
            border-color: rgba(59, 130, 246, 0.45);
        }

        /* Status Badges */
        .badge-green {
            background: rgba(16, 185, 129, 0.15);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.35);
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        .badge-purple {
            background: rgba(124, 58, 237, 0.18);
            color: #C4B5FD;
            border: 1px solid rgba(124, 58, 237, 0.4);
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        .badge-amber {
            background: rgba(245, 158, 11, 0.15);
            color: #FBBF24;
            border: 1px solid rgba(245, 158, 11, 0.35);
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        .badge-red {
            background: rgba(239, 68, 68, 0.16);
            color: #F87171;
            border: 1px solid rgba(239, 68, 68, 0.35);
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
        }

        /* Chat Bubbles */
        .chat-user {
            background: linear-gradient(135deg, #4C1D95 0%, #312E81 100%);
            border: 1px solid rgba(167, 139, 250, 0.35);
            border-radius: 18px 18px 4px 18px;
            padding: 14px 18px;
            margin: 10px 0 10px auto;
            max-width: 82%;
            color: #F8FAFC;
        }
        .chat-ai {
            background: #111827;
            border: 1px solid rgba(59, 130, 246, 0.3);
            border-radius: 18px 18px 18px 4px;
            padding: 16px 20px;
            margin: 10px auto 10px 0;
            max-width: 88%;
            color: #E2E8F0;
        }

        /* Digital Receipt Styling */
        .vv-receipt {
            background: #0B1120;
            border: 1px dashed rgba(148, 163, 184, 0.35);
            border-radius: 14px;
            padding: 16px;
            font-family: 'Courier New', monospace;
            font-size: 0.85rem;
        }

        /* Button Polish */
        .stButton > button {
            border-radius: 12px;
            font-weight: 600;
            border: 1px solid rgba(124, 58, 237, 0.4);
            transition: all 0.2s ease;
        }
        .stButton > button:hover {
            border-color: #3B82F6;
            transform: translateY(-1px);
        }

        /* Profile Footer Card */
        .vv-profile-card {
            background: rgba(17, 24, 39, 0.85);
            border: 1px solid var(--border-subtle);
            border-radius: 14px;
            padding: 12px;
            margin-top: 16px;
        }

        @media (max-width: 768px) {
            .vv-kpi-value { font-size: 1.35rem; }
            .vv-voice-hero { padding: 22px 14px; }
        }
    </style>
    """, unsafe_allow_html=True)