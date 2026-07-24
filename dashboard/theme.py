"""Shared design system for the dashboard: global styling + small,
reusable presentation helpers (nav bar, cards, badges).

Presentation only — no model, prediction, or data logic lives here.
"""

import streamlit as st

ACCENT = "#3B5D52"
ACCENT_DARK = "#2E4A41"

RISK_TONES = {
    "Low": {"fg": "#2F6B4C", "bg": "#E7F1EC", "border": "#C9DECD"},
    "Medium": {"fg": "#93690E", "bg": "#FBF0DC", "border": "#EAD9AE"},
    "High": {"fg": "#A93C26", "bg": "#FBEAE5", "border": "#EAC5B9"},
}

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

:root {
    --app-bg: #FAF8F5;
    --card-bg: #FFFFFF;
    --border: #E7E2D9;
    --text: #23221E;
    --text-secondary: #6E6A61;
    --text-tertiary: #96917F;
    --accent: #3B5D52;
    --accent-dark: #2E4A41;
    --accent-soft: #EAF0EC;
}

.stApp {
    background-color: var(--app-bg);
}

footer { visibility: hidden; }

section.main > div.block-container {
    max-width: 1180px;
    padding-top: 1.75rem;
    padding-bottom: 4rem;
}

h1, h2, h3 {
    color: var(--text);
    font-weight: 600;
    letter-spacing: -0.01em;
}

p, li, span, label, div {
    color: var(--text);
}

hr {
    border: none;
    border-top: 1px solid var(--border);
    margin: 1.75rem 0;
}

/* ---- top navigation ---- */
.brand-title {
    font-size: 1.28rem;
    font-weight: 600;
    color: var(--text);
    letter-spacing: -0.01em;
    line-height: 1.25;
}
.brand-caption {
    font-size: 0.85rem;
    color: var(--text-secondary);
    margin-top: 0.1rem;
}
.nav-divider {
    border-top: 1px solid var(--border);
    margin: 0.9rem 0 1.6rem 0;
}

div[data-testid="stSegmentedControl"] label {
    font-size: 0.86rem;
}

/* ---- generic section header ---- */
.section-title {
    font-size: 1.05rem;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 0.15rem;
}
.section-desc {
    font-size: 0.88rem;
    color: var(--text-secondary);
    margin-bottom: 1rem;
}

/* ---- bordered containers used as cards ---- */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--card-bg);
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
}
div[data-testid="stVerticalBlockBorderWrapper"] > div {
    border-radius: 10px;
}

/* ---- metrics ---- */
div[data-testid="stMetric"] {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1rem 1.15rem 0.9rem 1.15rem;
}
div[data-testid="stMetricLabel"] {
    font-size: 0.78rem;
    font-weight: 500;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
div[data-testid="stMetricValue"] {
    font-size: 1.65rem;
    font-weight: 600;
    color: var(--text);
}
div[data-testid="stMetricDelta"] {
    font-size: 0.8rem;
}

/* ---- buttons ---- */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
    background-color: var(--accent);
    color: #FFFFFF;
    border: 1px solid var(--accent);
    border-radius: 8px;
    font-weight: 500;
    padding: 0.5rem 1.1rem;
    transition: background-color 0.12s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
    background-color: var(--accent-dark);
    border-color: var(--accent-dark);
    color: #FFFFFF;
}

/* ---- tabs ---- */
button[data-baseweb="tab"] {
    font-weight: 500;
    color: var(--text-secondary);
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: var(--accent);
}
div[data-baseweb="tab-highlight"] {
    background-color: var(--accent);
}
div[data-baseweb="tab-border"] {
    background-color: var(--border);
}

/* ---- dataframes / tables ---- */
div[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
}

/* ---- expander ---- */
div[data-testid="stExpander"] {
    border: 1px solid var(--border);
    border-radius: 10px;
    background: var(--card-bg);
}

/* ---- inputs ---- */
div[data-baseweb="select"] > div, .stNumberInput input, .stTextInput input {
    border-radius: 8px !important;
    border-color: var(--border) !important;
}
div[data-testid="stFileUploaderDropzone"] {
    border-radius: 10px;
    border: 1px dashed var(--border);
    background: var(--card-bg);
}

/* ---- pills (status / risk badges) ---- */
.pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.28rem 0.7rem;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 500;
    border: 1px solid transparent;
    line-height: 1.3;
}
.pill-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    display: inline-block;
}

/* ---- insight / summary cards ---- */
.insight-card {
    border: 1px solid var(--border);
    border-radius: 10px;
    background: var(--card-bg);
    padding: 1rem 1.2rem;
    height: 100%;
}
.insight-label {
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--text-tertiary);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 0.35rem;
}
.insight-text {
    font-size: 0.92rem;
    color: var(--text);
    line-height: 1.5;
}
</style>
"""


def inject_global_css():
    st.markdown(_CSS, unsafe_allow_html=True)


def top_nav(labels, key="primary_nav", title="Customer Churn Analytics",
            caption="Retention intelligence and prediction"):
    """Render the app header (brand + segmented navigation) and return the
    active page label."""
    state_key = f"_{key}_active"
    if state_key not in st.session_state:
        st.session_state[state_key] = labels[0]

    left, right = st.columns([1.3, 2.1], vertical_alignment="center")
    with left:
        st.markdown(
            f'<div class="brand-title">{title}</div>'
            f'<div class="brand-caption">{caption}</div>',
            unsafe_allow_html=True,
        )
    with right:
        choice = st.segmented_control(
            "Navigate",
            labels,
            default=st.session_state[state_key],
            label_visibility="collapsed",
            key=key,
        )
    if choice:
        st.session_state[state_key] = choice
    st.markdown('<div class="nav-divider"></div>', unsafe_allow_html=True)
    return st.session_state[state_key]


def section(title, description=None):
    """A consistent section header used throughout the pages."""
    html = f'<div class="section-title">{title}</div>'
    if description:
        html += f'<div class="section-desc">{description}</div>'
    st.markdown(html, unsafe_allow_html=True)


def status_pill(text, tone="neutral"):
    tones = {
        "neutral": {"fg": "var(--text-secondary)", "bg": "#F1EFE9", "border": "#E4DFD3", "dot": "#96917F"},
        "positive": {"fg": "#2F6B4C", "bg": "#E7F1EC", "border": "#C9DECD", "dot": "#3B7A57"},
        "warning": {"fg": "#93690E", "bg": "#FBF0DC", "border": "#EAD9AE", "dot": "#B8860B"},
    }
    t = tones.get(tone, tones["neutral"])
    st.markdown(
        f'<span class="pill" style="color:{t["fg"]};background:{t["bg"]};border-color:{t["border"]};">'
        f'<span class="pill-dot" style="background:{t["dot"]};"></span>{text}</span>',
        unsafe_allow_html=True,
    )


def risk_badge_html(tier):
    t = RISK_TONES.get(tier, RISK_TONES["Medium"])
    return (
        f'<span class="pill" style="color:{t["fg"]};background:{t["bg"]};border-color:{t["border"]};">'
        f'<span class="pill-dot" style="background:{t["fg"]};"></span>{tier} risk</span>'
    )


def insight_card(label, text):
    st.markdown(
        f'<div class="insight-card"><div class="insight-label">{label}</div>'
        f'<div class="insight-text">{text}</div></div>',
        unsafe_allow_html=True,
    )
