"""EDA visualizations page: static figures + live interactive Plotly charts."""

import plotly.express as px
import streamlit as st

from data_loader import figure_path, load_featured_data
from theme import section

STATIC_FIGURES = [
    ("churn_distribution.png", "Churn Distribution"),
    ("gender_vs_churn.png", "Gender vs. Churn"),
    ("contract_vs_churn.png", "Contract Type vs. Churn"),
    ("monthly_charges_distribution.png", "Monthly Charges Distribution"),
    ("tenure_distribution.png", "Tenure Distribution"),
    ("correlation_heatmap.png", "Correlation Heatmap"),
]

CHURN_COLORS = {"No": "#C9C4B7", "Yes": "#A93C26"}
CHART_LAYOUT = dict(
    font_family="Inter, sans-serif",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=40, b=10),
    title_font_size=15,
    legend_title_text="Churn",
)


def render():
    df = load_featured_data()

    section("Static charts", "Distributions generated during exploratory analysis.")
    cols = st.columns(2)
    for i, (fname, title) in enumerate(STATIC_FIGURES):
        path = figure_path(fname)
        if path.exists():
            with cols[i % 2]:
                st.markdown(f"**{title}**")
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
    fig1.update_layout(**CHART_LAYOUT, yaxis_title="Customers", xaxis_title=None)
    st.plotly_chart(fig1, width="stretch")

    fig2 = px.scatter(
        filtered.sample(min(1500, len(filtered)), random_state=1),
        x="tenure", y="MonthlyCharges", color="Churn",
        color_discrete_map=CHURN_COLORS, opacity=0.6,
        hover_data=["Contract", "InternetService", "PaymentMethod"],
        title="Tenure vs. Monthly Charges",
    )
    fig2.update_layout(**CHART_LAYOUT, xaxis_title="Tenure (months)", yaxis_title="Monthly charges ($)")
    st.plotly_chart(fig2, width="stretch")

    fig3 = px.sunburst(
        filtered, path=["Contract", "InternetService", "Churn"],
        color_discrete_sequence=["#3B5D52", "#8A9E93", "#C9C4B7", "#DCC9A3", "#A93C26", "#C77B5E"],
        title="Churn Breakdown: Contract → Internet Service",
    )
    fig3.update_layout(**{k: v for k, v in CHART_LAYOUT.items() if k != "legend_title_text"})
    st.plotly_chart(fig3, width="stretch")
