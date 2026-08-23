"""EDA visualizations page: static figures + live interactive Plotly charts."""

import plotly.express as px
import streamlit as st

from data_loader import figure_path, load_featured_data
from theme import CHURN_COLORS, SEQUENCE_COLORS, apply_chart_style, figure_title, section

STATIC_FIGURES = [
    ("churn_distribution.png", "Churn Distribution"),
    ("gender_vs_churn.png", "Gender vs. Churn"),
    ("contract_vs_churn.png", "Contract Type vs. Churn"),
    ("monthly_charges_distribution.png", "Monthly Charges Distribution"),
    ("tenure_distribution.png", "Tenure Distribution"),
    ("correlation_heatmap.png", "Correlation Heatmap"),
]


def render():
    df = load_featured_data()

    section("Static charts", "Distributions generated during exploratory analysis.")
    cols = st.columns(2)
    for i, (fname, title) in enumerate(STATIC_FIGURES):
        path = figure_path(fname)
        if path.exists():
            with cols[i % 2]:
                figure_title(title)
                st.image(str(path), width="stretch")

    st.write("")
    section("Interactive charts", "Filter the live dataset to explore churn patterns.")

    filter_cols = st.columns(2)
    contracts = filter_cols[0].multiselect(
        "Contract type", options=sorted(df["Contract"].unique()), default=sorted(df["Contract"].unique()),
    )
    internet = filter_cols[1].multiselect(
        "Internet service", options=sorted(df["InternetService"].unique()), default=sorted(df["InternetService"].unique()),
    )

    filtered = df[df["Contract"].isin(contracts) & df["InternetService"].isin(internet)]
    if filtered.empty:
        st.info("No records match the selected filters.")
        return

    fig1 = px.histogram(
        filtered, x="Contract", color="Churn", barmode="group",
        color_discrete_map=CHURN_COLORS,
        title="Churn Count by Contract Type",
    )
    apply_chart_style(fig1, y_title="Customers", show_legend=True, legend_title="Churn", height=400)
    fig1.update_xaxes(title_text=None)
    st.plotly_chart(fig1, width="stretch")

    fig2 = px.scatter(
        filtered.sample(min(1500, len(filtered)), random_state=1),
        x="tenure", y="MonthlyCharges", color="Churn",
        color_discrete_map=CHURN_COLORS, opacity=0.6,
        hover_data=["Contract", "InternetService", "PaymentMethod"],
        title="Tenure vs. Monthly Charges",
    )
    apply_chart_style(fig2, x_title="Tenure (months)", y_title="Monthly charges ($)",
                      show_legend=True, legend_title="Churn", height=450)
    st.plotly_chart(fig2, width="stretch")

    fig3 = px.sunburst(
        filtered, path=["Contract", "InternetService", "Churn"],
        color_discrete_sequence=SEQUENCE_COLORS,
        title="Churn Breakdown: Contract → Internet Service",
    )
    apply_chart_style(fig3, height=500)
    st.plotly_chart(fig3, width="stretch")
