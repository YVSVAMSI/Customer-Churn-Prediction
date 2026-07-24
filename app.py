"""
Streamlit entry point for the Customer Churn Analysis & Prediction dashboard.

Run:
    streamlit run app.py
"""

import sys
from pathlib import Path

import streamlit as st

DASHBOARD_DIR = Path(__file__).resolve().parent / "dashboard"
DASHBOARD_PAGES_DIR = DASHBOARD_DIR / "pages"
for p in (DASHBOARD_DIR, DASHBOARD_PAGES_DIR):
    if str(p) not in sys.path:
        sys.path.append(str(p))

import overview, kpis, visualizations, model_performance, predict_churn  # noqa: E402
from theme import inject_global_css, top_nav  # noqa: E402

st.set_page_config(
    page_title="Customer Churn Analysis & Prediction",
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_global_css()

PAGES = {
    "Overview": overview,
    "KPIs": kpis,
    "Visualizations": visualizations,
    "Model Insights": model_performance,
    "Predict Churn": predict_churn,
}

selection = top_nav(list(PAGES.keys()))

PAGES[selection].render()

st.markdown(
    "<div style='margin-top:3rem; padding-top:1rem; border-top:1px solid #E7E2D9; "
    "font-size:0.78rem; color:#96917F;'>"
    "Python &middot; SQL &middot; PySpark &middot; Pandas &middot; Scikit-learn &middot; "
    "XGBoost &middot; Imbalanced-learn &middot; Streamlit"
    "</div>",
    unsafe_allow_html=True,
)
