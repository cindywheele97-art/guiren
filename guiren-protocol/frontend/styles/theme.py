"""
贵人阁 — Streamlit 主题配置

赛博朋克 / 霓虹暗黑风格 (Cyberpunk / Neon-on-dark)
参考自 elvis.so design tokens
"""

GUIREN_THEME = {
    "primaryColor": "#00f3ff",
    "backgroundColor": "#050505",
    "secondaryBackgroundColor": "#0a0a0a",
    "textColor": "#c0c0c0",
    "font": "monospace",
}

# CSS 样式注入
CUSTOM_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Mono:ital,wght@0,400;0,700;1,400&family=Noto+Serif+SC:wght@400;700&display=swap');

    :root {
      --bg-color: #050505;
      --text-main: silver;
      --text-dim: #666;
      --neon-cyan: #00f3ff;
      --neon-pink: #ff00ff;
      --neon-green: #0aff0a;
      --neon-red: #ff3333;
      --neon-gold: gold;
      --glass-bg: rgba(255, 255, 255, 0.02);
      --glass-border-color: rgba(0, 243, 255, 0.2);
    }

    /* ─── Keyframes ─── */

    @keyframes badge-glow {
      0%, 100% { box-shadow: 0 0 5px rgba(0,243,255,0.3); }
      50%      { box-shadow: 0 0 12px rgba(0,243,255,0.6), 0 0 20px rgba(0,243,255,0.2); }
    }

    @keyframes cursor-blink {
      0%, 100% { opacity: 1; }
      50%      { opacity: 0; }
    }

    @keyframes flicker {
      0%  { opacity: 0.97; }
      50% { opacity: 1; }
      100% { opacity: 0.97; }
    }

    @keyframes neon-pulse {
      0%, 100% { text-shadow: 0 0 8px rgba(0,243,255,0.5); }
      50%      { text-shadow: 0 0 16px rgba(0,243,255,0.8), 0 0 30px rgba(0,243,255,0.3); }
    }

    /* ─── Laser Border Keyframes ─── */
    @property --border-angle {
      syntax: "<angle>";
      inherits: true;
      initial-value: 0turn;
    }

    @keyframes laser-spin {
      to {
        --border-angle: 1turn;
      }
    }

    /* ─── Global ─── */

    html, body, [class*="css"] {
        font-family: 'Space Mono', 'Noto Serif SC', monospace !important;
        background-color: var(--bg-color) !important;
        color: var(--text-main) !important;
    }

    /* ─── Headings — Neon glow ─── */

    h1, h2, h3 {
        color: var(--neon-cyan) !important;
        text-shadow: 0 0 8px rgba(0, 243, 255, 0.5);
        font-family: 'Space Mono', 'Noto Serif SC', monospace !important;
        letter-spacing: 1.5px;
        -webkit-text-fill-color: unset !important;
        background: none !important;
    }

    h1 {
        animation: neon-pulse 3s ease-in-out infinite;
    }

    h4, h5, h6 {
        color: var(--text-main) !important;
        font-family: 'Space Mono', monospace !important;
    }

    /* ─── App container — subtle scanlines ─── */

    .stApp {
        background-color: var(--bg-color) !important;
        background-image:
            repeating-linear-gradient(
                to bottom,
                transparent,
                transparent 3px,
                rgba(0,0,0,0.15) 3px,
                rgba(0,0,0,0.15) 4px
            );
        animation: flicker 4s ease-in-out infinite;
    }

    /* ─── Tabs ─── */

    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background-color: transparent;
        border-bottom: 1px solid var(--glass-border-color);
    }

    .stTabs [data-baseweb="tab"] {
        background: transparent;
        color: var(--text-dim);
        border: none;
        border-bottom: 2px solid transparent;
        transition: color 0.3s, text-shadow 0.3s, border-color 0.3s;
    }

    .stTabs [aria-selected="true"] {
        color: var(--neon-cyan) !important;
        text-shadow: 0 0 8px rgba(0,243,255,0.7) !important;
        border-bottom: 2px solid var(--neon-cyan) !important;
        background: transparent !important;
    }

    .stTabs [data-baseweb="tab"]:hover {
        color: var(--neon-cyan) !important;
        text-shadow: 0 0 5px rgba(0,243,255,0.4);
    }

    /* ─── Metric Cards — glass with laser border ─── */

    .metric-card {
        background: linear-gradient(var(--bg-color), var(--bg-color)) padding-box,
                    conic-gradient(from var(--border-angle), transparent 25%, var(--neon-cyan), var(--neon-green) 90%, transparent) border-box;
        border: 1px solid transparent;
        border-radius: 4px;
        padding: 20px;
        margin: 8px 0;
        transition: all 0.3s ease;
        position: relative;
        animation: laser-spin 4s linear infinite;
        box-shadow: inset 0 0 10px rgba(0, 243, 255, 0.05);
    }

    .metric-card:hover {
        background: linear-gradient(rgba(10,255,10,0.05), rgba(10,255,10,0.02)) padding-box,
                    conic-gradient(from var(--border-angle), transparent 25%, var(--neon-green), var(--neon-cyan) 90%, transparent) border-box;
        box-shadow: 0 0 20px rgba(10, 255, 10, 0.2), inset 0 0 15px rgba(10,255,10,0.1);
        animation: laser-spin 2s linear infinite;
    }

    .metric-card:hover .score-big {
        text-shadow: 0 0 20px rgba(255, 215, 0, 1);
    }

    /* ─── Report Container — laser neon glow ─── */

    .report-container {
        background: linear-gradient(var(--bg-color), var(--bg-color)) padding-box,
                    conic-gradient(from var(--border-angle), transparent 50%, rgba(0, 243, 255, 0.5), rgba(255, 0, 255, 0.5) 90%, transparent) border-box;
        border: 1.5px solid transparent;
        border-radius: 4px;
        padding: 32px;
        margin: 16px 0;
        line-height: 1.8;
        transition: all 0.3s ease;
        animation: laser-spin 6s linear infinite reverse;
    }

    .report-container:hover {
        box-shadow: 0 0 30px rgba(0, 243, 255, 0.15), inset 0 0 15px rgba(255,0,255,0.05);
        background: linear-gradient(rgba(0,243,255,0.02), rgba(255,0,255,0.02)) padding-box,
                    conic-gradient(from var(--border-angle), transparent 50%, var(--neon-cyan), var(--neon-pink) 90%, transparent) border-box;
    }

    /* ─── Score Display ─── */

    .score-big {
        font-size: 56px;
        font-weight: 700;
        color: var(--neon-gold) !important;
        text-shadow: 0 0 12px rgba(255, 215, 0, 0.8);
        text-align: center;
        line-height: 1.2;
        -webkit-text-fill-color: unset !important;
        background: none !important;
    }

    .score-label {
        font-size: 13px;
        color: var(--text-dim);
        text-align: center;
        letter-spacing: 2px;
        text-transform: uppercase;
        font-family: 'Space Mono', monospace;
    }

    /* ─── Progress bar inside cards ─── */

    .neon-bar-track {
        height: 4px;
        background: rgba(255,255,255,0.06);
        border-radius: 2px;
        overflow: hidden;
        margin-top: 12px;
    }

    .neon-bar-fill {
        height: 100%;
        border-radius: 2px;
        transition: width 0.8s ease;
    }

    /* ─── Buttons — neon outline ─── */

    .stButton > button,
    .stButton button,
    button[kind="primary"],
    button[kind="secondary"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-primary"] {
        background: transparent !important;
        background-color: transparent !important;
        color: var(--neon-cyan) !important;
        border: 1px solid var(--neon-cyan) !important;
        border-radius: 2px !important;
        font-family: 'Space Mono', monospace !important;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        padding: 12px 32px !important;
        transition: all 0.3s ease !important;
    }

    .stButton > button:hover,
    .stButton button:hover,
    [data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stBaseButton-primary"]:hover {
        background: var(--neon-cyan) !important;
        background-color: var(--neon-cyan) !important;
        color: var(--bg-color) !important;
        box-shadow: 0 0 15px var(--neon-cyan) !important;
    }

    .stButton > button:active,
    .stButton button:active,
    [data-testid="stBaseButton-secondary"]:active,
    [data-testid="stBaseButton-primary"]:active {
        background: transparent !important;
        background-color: transparent !important;
        color: var(--neon-cyan) !important;
        box-shadow: 0 0 25px var(--neon-cyan) !important;
    }

    /* Prevent Streamlit's blue focus ring — keep outline style */
    .stButton > button:focus,
    .stButton button:focus,
    .stButton > button:focus:not(:hover),
    .stButton button:focus:not(:hover),
    [data-testid="stBaseButton-secondary"]:focus,
    [data-testid="stBaseButton-primary"]:focus,
    [data-testid="stBaseButton-secondary"]:focus:not(:active),
    [data-testid="stBaseButton-primary"]:focus:not(:active) {
        outline: none !important;
        background: transparent !important;
        background-color: transparent !important;
        color: var(--neon-cyan) !important;
        box-shadow: 0 0 8px var(--neon-cyan) !important;
    }

    /* ─── Download button ─── */

    .stDownloadButton > button {
        background: transparent !important;
        color: var(--neon-green) !important;
        border: 1px solid var(--neon-green) !important;
        border-radius: 2px !important;
        font-family: 'Space Mono', monospace !important;
        text-transform: uppercase;
        letter-spacing: 1px;
        transition: all 0.3s ease !important;
    }

    .stDownloadButton > button:hover {
        background: var(--neon-green) !important;
        color: var(--bg-color) !important;
        box-shadow: 0 0 15px var(--neon-green) !important;
    }

    /* ─── Inputs — underline style ─── */

    .stTextInput > div > div > input,
    .stDateInput > div > div > input,
    .stNumberInput > div > div > input {
        background: transparent !important;
        border: none !important;
        border-bottom: 1px solid var(--text-dim) !important;
        border-radius: 0 !important;
        color: var(--neon-cyan) !important;
        font-family: 'Space Mono', monospace !important;
        transition: border-color 0.3s ease !important;
    }

    .stTextInput > div > div > input:focus,
    .stDateInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus {
        border-bottom-color: var(--neon-cyan) !important;
        box-shadow: 0 1px 0 var(--neon-cyan) !important;
    }

    /* Selectbox */
    .stSelectbox > div > div {
        background: var(--glass-bg) !important;
        border: 1px solid var(--glass-border-color) !important;
        border-radius: 2px !important;
        color: var(--neon-cyan) !important;
    }

    /* Time input */
    .stTimeInput > div > div > input {
        background: transparent !important;
        border: none !important;
        border-bottom: 1px solid var(--text-dim) !important;
        border-radius: 0 !important;
        color: var(--neon-cyan) !important;
        font-family: 'Space Mono', monospace !important;
    }

    /* Labels */
    .stTextInput label,
    .stDateInput label,
    .stSelectbox label,
    .stNumberInput label,
    .stTimeInput label,
    .stRadio label,
    .stSlider label {
        color: var(--text-dim) !important;
        font-family: 'Space Mono', monospace !important;
        font-size: 13px !important;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    /* Radio buttons */
    .stRadio > div {
        color: var(--text-main) !important;
    }

    /* Slider */
    .stSlider [data-baseweb="slider"] {
        background: transparent;
    }

    /* ─── Expander ─── */

    .streamlit-expanderHeader {
        background: var(--glass-bg) !important;
        border: 1px solid var(--glass-border-color) !important;
        color: var(--text-dim) !important;
        border-radius: 2px;
    }

    .streamlit-expanderContent {
        background: var(--glass-bg) !important;
        border: 1px solid var(--glass-border-color) !important;
        border-top: none !important;
    }

    /* ─── Alerts / Status ─── */

    .stAlert {
        border-radius: 2px !important;
        font-family: 'Space Mono', monospace !important;
    }

    /* Success */
    [data-testid="stAlert"][data-baseweb="notification"]:has(.st-emotion-cache-success),
    .element-container .stSuccess {
        border-color: var(--neon-green) !important;
    }

    /* ─── Metric widget ─── */

    [data-testid="stMetric"] {
        background: var(--glass-bg);
        border: 1px solid var(--glass-border-color);
        border-radius: 4px;
        padding: 12px 8px;
        overflow: visible;
    }

    [data-testid="stMetricValue"] {
        color: var(--neon-gold) !important;
        text-shadow: 0 0 8px rgba(255,215,0,0.5);
        font-size: 1.6rem !important;
        overflow: visible !important;
        white-space: nowrap !important;
    }

    [data-testid="stMetricLabel"] {
        color: var(--text-dim) !important;
        font-size: 12px !important;
    }

    /* ─── Sidebar ─── */

    section[data-testid="stSidebar"] {
        background-color: var(--bg-color) !important;
        border-right: 1px solid var(--glass-border-color);
    }

    /* ─── Divider ─── */

    hr {
        border: none;
        height: 1px;
        background: linear-gradient(
            90deg,
            transparent 0%,
            rgba(0,243,255,0.3) 50%,
            transparent 100%
        );
        margin: 24px 0;
    }

    /* ─── Spinner ─── */

    .stSpinner > div {
        border-top-color: var(--neon-cyan) !important;
    }

    /* ─── JSON display ─── */

    .stJson {
        background: var(--glass-bg) !important;
        border: 1px solid var(--glass-border-color) !important;
    }

    /* ─── Hide Streamlit chrome ─── */

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
"""


# 应用主题的辅助函数
def apply_theme():
    """注入自定义 CSS"""
    import streamlit as st
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
