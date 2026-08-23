"""Centralized design system for the dashboard.

Single home for every presentation concern:
- Design tokens (CSS custom properties, mirrored from .streamlit/config.toml)
- Global stylesheet (scoped, component-specific selectors — no broad overrides)
- Reusable component helpers (nav bar, cards, pills, insight cards, KPI labels)
- Chart styling helpers (unified Plotly layout + shared palette)

Native Streamlit theming (config.toml) owns widget colors/radii/borders/fonts;
this module only styles what native theming cannot reach. Presentation only —
no model, prediction, or data logic lives here.
"""

from contextlib import contextmanager

import streamlit as st

# ---------------------------------------------------------------------------
# Tokens (keep aligned with .streamlit/config.toml)
# ---------------------------------------------------------------------------

ACCENT = "#3B5D52"
ACCENT_DARK = "#2E4A41"
RUST = "#A93C26"
AMBER = "#93690E"

TEXT = "#26251F"
TEXT_SECONDARY = "#6E6A60"
TEXT_TERTIARY = "#99937E"

CHART_FONT = "Inter, sans-serif"
# Churn encoding used by every chart that splits on the target
CHURN_COLORS = {"No": "#CBC5B6", "Yes": RUST}
# Categorical sequence for multi-class charts (sunburst etc.)
SEQUENCE_COLORS = ["#3B5D52", "#A93C26", "#D9A441", "#7E988B", "#94A7BD", "#C2A36B"]

TONES = {
    "neutral": {"fg": TEXT_SECONDARY, "bg": "#F1EEE7", "border": "#E0DBCE", "dot": TEXT_TERTIARY},
    "positive": {"fg": "#2F6B4C", "bg": "#E9F3ED", "border": "#CBE2D3", "dot": "#2F6B4C"},
    "warning": {"fg": AMBER, "bg": "#FBF2DD", "border": "#EFDFAF", "dot": "#B8860B"},
    "negative": {"fg": RUST, "bg": "#FAECE8", "border": "#F0CDC2", "dot": RUST},
}

RISK_TONES = {
    "Low": TONES["positive"],
    "Medium": TONES["warning"],
    "High": TONES["negative"],
}

# ---------------------------------------------------------------------------
# Stylesheet
# ---------------------------------------------------------------------------

_CSS = """
<style>
/* ---- design tokens (mirror of .streamlit/config.toml) ---- */
:root {
    --ds-bg: #F7F5F1;
    --ds-surface: #FFFFFF;
    --ds-surface-muted: #F1EEE7;
    --ds-border: #E6E1D7;
    --ds-border-strong: #D6D0C2;
    --ds-text: #26251F;
    --ds-text-secondary: #6E6A60;
    --ds-text-tertiary: #99937E;
    --ds-accent: #3B5D52;
    --ds-accent-dark: #2E4A41;
    --ds-accent-soft: #EAEFEA;
    --ds-radius-card: 10px;
    --ds-radius-control: 8px;
    --ds-shadow-xs: 0 1px 2px rgba(38, 37, 31, 0.05);
    --ds-shadow-sm: 0 1px 3px rgba(38, 37, 31, 0.06), 0 4px 12px rgba(38, 37, 31, 0.04);
}

/* ---- base ---- */
.stApp {
    background-color: var(--ds-bg);
    color: var(--ds-text);
}

/* Streamlit's fixed header bar occludes content at low padding and only
   hosts the deploy/status menu; remove it and reclaim the space. */
header[data-testid="stHeader"] { display: none; }

[data-testid="stMainBlockContainer"] {
    max-width: 1400px;
    margin: 0 auto;
    padding: 2rem 2.5rem 3.5rem 2.5rem;
}

h1, h2, h3 {
    color: var(--ds-text);
    letter-spacing: -0.01em;
}

hr {
    border: none;
    border-top: 1px solid var(--ds-border);
    margin: 1.75rem 0;
}

.stApp ::selection { background: var(--ds-accent-soft); }

.stApp ::-webkit-scrollbar { width: 10px; height: 10px; }
.stApp ::-webkit-scrollbar-thumb {
    background: #DDD7CA;
    border-radius: 8px;
    border: 3px solid var(--ds-bg);
}
.stApp ::-webkit-scrollbar-track { background: transparent; }

footer { visibility: hidden; }

/* ---- header / brand ---- */
.brand-title {
    font-size: 1.28rem;
    font-weight: 600;
    color: var(--ds-text);
    letter-spacing: -0.01em;
    line-height: 1.25;
}
.brand-caption {
    font-size: 0.85rem;
    color: var(--ds-text-secondary);
    margin-top: 0.1rem;
}
.nav-divider {
    border-top: 1px solid var(--ds-border);
    margin: 0.9rem 0 1.6rem 0;
}
.page-intro {
    font-size: 0.95rem;
    color: var(--ds-text-secondary);
    margin-top: -0.35rem;
}

/* ---- navigation (segmented control) ----
   Streamlit >= 1.60 renders st.segmented_control as a button group whose
   options carry data-testid="stBaseButton-segmented_control" / "...Active".
   The native active style is a low-opacity accent fill with accent-colored
   text (illegible); these scoped rules replace it with solid surfaces and a
   high-contrast active state. !important is confined to the three properties
   where native pseudo-class rules would otherwise win specificity. */
div[data-testid="stButtonGroup"] [data-testid="stBaseButton-segmented_control"],
div[data-testid="stButtonGroup"] [data-testid="stBaseButton-segmented_controlActive"] {
    background-color: var(--ds-surface) !important;
    color: var(--ds-text-secondary) !important;
    border: 1px solid var(--ds-border) !important;
    box-shadow: var(--ds-shadow-xs);
    padding: 0.42rem 1.05rem;
    font-size: 0.875rem;
    font-weight: 500;
    letter-spacing: -0.005em;
    transition: background-color 0.16s ease, color 0.16s ease,
                border-color 0.16s ease, box-shadow 0.16s ease;
}

div[data-testid="stButtonGroup"] [data-testid="stBaseButton-segmented_control"]:hover:not(:disabled) {
    background-color: var(--ds-surface-muted) !important;
    color: var(--ds-text) !important;
    border-color: var(--ds-border-strong) !important;
}

div[data-testid="stButtonGroup"] [data-testid="stBaseButton-segmented_controlActive"],
div[data-testid="stButtonGroup"] [data-testid="stBaseButton-segmented_controlActive"]:hover:not(:disabled) {
    background-color: var(--ds-accent) !important;
    color: #FFFFFF !important;
    border-color: var(--ds-accent) !important;
    font-weight: 600;
    box-shadow: 0 2px 6px rgba(59, 93, 82, 0.18);
}

div[data-testid="stButtonGroup"] [data-testid^="stBaseButton-segmented_control"]:focus-visible {
    outline: 2px solid var(--ds-accent);
    outline-offset: 2px;
}

/* ---- section headers & micro labels ---- */
.section-title {
    font-size: 1.05rem;
    font-weight: 600;
    color: var(--ds-text);
    margin-bottom: 0.15rem;
}
.section-desc {
    font-size: 0.88rem;
    color: var(--ds-text-secondary);
    margin-bottom: 1rem;
}
.kpi-label {
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--ds-text-tertiary);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 0.45rem;
}
.figure-title {
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--ds-text);
    margin-bottom: 0.4rem;
}

/* ---- cards ----
   Bordered containers are marked with an invisible anchor span (see card());
   :has() promotes their block to a card. Scoped via a direct-child check so
   no ancestor block is affected. */
.ds-card-anchor { display: none; }
div[data-testid="stElementContainer"]:has(.ds-card-anchor),
div[data-testid="stMarkdownContainer"]:has(.ds-card-anchor) {
    margin: 0;
    padding: 0;
    line-height: 0;
    font-size: 0;
}
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .ds-card-anchor) {
    background: var(--ds-surface);
    border: 1px solid var(--ds-border);
    border-radius: var(--ds-radius-card);
    box-shadow: var(--ds-shadow-sm);
    padding-top: 0.55rem;
}

/* ---- metrics ---- */
div[data-testid="stMetric"] {
    background: var(--ds-surface);
    border: 1px solid var(--ds-border);
    border-radius: var(--ds-radius-card);
    box-shadow: var(--ds-shadow-xs);
    padding: 1rem 1.15rem 0.9rem 1.15rem;
}
div[data-testid="stMetricLabel"] {
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--ds-text-tertiary);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
div[data-testid="stMetricValue"] {
    font-weight: 600;
    font-variant-numeric: tabular-nums;
}

/* ---- tabs ---- */
div[data-testid="stTabs"] [role="tablist"]::after {
    background-color: var(--ds-border);
}
div[data-testid="stTabs"] [data-testid="stTab"] {
    font-size: 0.875rem;
    font-weight: 500;
    color: var(--ds-text-secondary);
}
div[data-testid="stTabs"] [data-testid="stTab"]:hover { color: var(--ds-accent); }
div[data-testid="stTabs"] [data-testid="stTab"][data-selected] {
    color: var(--ds-accent);
    font-weight: 600;
}
div[data-testid="stTabs"] [data-testid="stTab"][data-selected] .react-aria-SelectionIndicator {
    background-color: var(--ds-accent);
}

/* ---- dataframes / tables ---- */
div[data-testid="stDataFrame"] {
    border: 1px solid var(--ds-border);
    border-radius: var(--ds-radius-card);
    overflow: hidden;
    background: var(--ds-surface);
}

/* ---- alerts ---- */
div[data-testid="stAlertContainer"] {
    border-radius: var(--ds-radius-control);
}

/* ---- expanders ---- */
div[data-testid="stExpander"] {
    border: 1px solid var(--ds-border);
    border-radius: var(--ds-radius-card);
    background: var(--ds-surface);
}

/* ---- file uploader ---- */
div[data-testid="stFileUploaderDropzone"] {
    border-radius: var(--ds-radius-card);
    border: 1px dashed var(--ds-border-strong);
    background: var(--ds-surface);
    transition: border-color 0.16s ease, background-color 0.16s ease;
}
div[data-testid="stFileUploaderDropzone"]:hover {
    border-color: var(--ds-accent);
    background: var(--ds-surface-muted);
}

/* ---- custom components ---- */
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

.insight-card {
    border: 1px solid var(--ds-border);
    border-radius: var(--ds-radius-card);
    background: var(--ds-surface);
    box-shadow: var(--ds-shadow-xs);
    padding: 1rem 1.2rem;
    height: 100%;
}
.insight-label {
    font-size: 0.74rem;
    font-weight: 600;
    color: var(--ds-text-tertiary);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 0.35rem;
}
.insight-text {
    font-size: 0.92rem;
    color: var(--ds-text);
    line-height: 1.5;
}

.app-footer {
    margin-top: 3rem;
    padding-top: 1rem;
    border-top: 1px solid var(--ds-border);
    font-size: 0.78rem;
    color: var(--ds-text-tertiary);
}

/* ---- responsive ---- */
@media (max-width: 1280px) {
    [data-testid="stMainBlockContainer"] { padding-left: 1.75rem; padding-right: 1.75rem; }
}
@media (max-width: 1100px) {
    [data-testid="stMainBlockContainer"] { padding-left: 1.5rem; padding-right: 1.5rem; }
}
@media (max-width: 820px) {
    [data-testid="stMainBlockContainer"] {
        padding-left: 1rem;
        padding-right: 1rem;
        padding-top: 1.25rem;
    }
    .brand-caption { display: none; }
    div[data-testid="stButtonGroup"] {
        max-width: 100%;
        overflow-x: auto;
        scrollbar-width: none;
    }
    div[data-testid="stButtonGroup"]::-webkit-scrollbar { display: none; }
}

@media (prefers-reduced-motion: reduce) {
    .stApp * { transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
}
</style>
"""


def inject_global_css():
    st.markdown(_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------

def top_nav(labels, key="primary_nav", title="Customer Churn Analytics",
            caption="Retention intelligence and prediction"):
    """Render the app header (brand + segmented navigation) and return the
    active page label."""
    state_key = f"_{key}_active"
    if state_key not in st.session_state:
        st.session_state[state_key] = labels[0]

    left, right = st.columns([1.2, 2.2], vertical_alignment="center")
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


@contextmanager
def card():
    """A bordered container promoted to a design-system card via the
    .ds-card-anchor + :has() pattern (Streamlit >= 1.60 has no dedicated
    testid for bordered containers)."""
    with st.container(border=True):
        st.markdown('<span class="ds-card-anchor"></span>', unsafe_allow_html=True)
        yield


def section(title, description=None):
    """A consistent section header used throughout the pages."""
    html = f'<div class="section-title">{title}</div>'
    if description:
        html += f'<div class="section-desc">{description}</div>'
    st.markdown(html, unsafe_allow_html=True)


def kpi_label(text):
    """Uppercase micro-label for KPI-style groupings beside widgets."""
    st.markdown(f'<div class="kpi-label">{text}</div>', unsafe_allow_html=True)


def figure_title(title):
    """Consistent title above static chart images."""
    st.markdown(f'<div class="figure-title">{title}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Badges & cards
# ---------------------------------------------------------------------------

def status_pill(text, tone="neutral"):
    t = TONES.get(tone, TONES["neutral"])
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


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def apply_chart_style(fig, title=None, x_title=None, y_title=None,
                      show_legend=False, legend_title=None, height=None):
    """Apply the unified dashboard look to any Plotly figure.

    Owns fonts, colors, margins, gridlines, hover and legend treatment so all
    pages share one visual language. Call after building the figure.

    Note: object-valued layout keys (title, legend) must only be included when
    actually set — passing None would serialize as an empty object and
    plotly.js renders that as a literal "undefined" title.
    """
    layout = dict(
        font=dict(family=CHART_FONT, size=13, color=TEXT_SECONDARY),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=44 if title else 12, b=8),
        colorway=SEQUENCE_COLORS,
        showlegend=show_legend,
        hoverlabel=dict(
            bgcolor="#FFFFFF", bordercolor="#E6E1D7",
            font=dict(family=CHART_FONT, size=12.5, color=TEXT),
        ),
    )
    if height:
        layout["height"] = height
    if title:
        layout["title"] = dict(
            text=title,
            font=dict(family=CHART_FONT, size=15, weight=600, color=TEXT),
            x=0, xanchor="left",
        )
    if show_legend:
        legend = dict(
            orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1,
            font=dict(size=12.5),
        )
        if legend_title:
            legend["title"] = dict(text=legend_title, font=dict(size=12))
        layout["legend"] = legend
    fig.update_layout(**layout)
    axis = dict(
        gridcolor="#EDE9DF", zeroline=False,
        tickfont=dict(size=12, color=TEXT_SECONDARY), automargin=True,
        title_font=dict(size=12.5, color=TEXT_SECONDARY),
    )
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    if x_title is not None:
        fig.update_xaxes(title_text=x_title)
    if y_title is not None:
        fig.update_yaxes(title_text=y_title)
    return fig
