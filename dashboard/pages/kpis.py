"""Business KPI page."""

import plotly.express as px
import streamlit as st

from data_loader import load_featured_data
from theme import section

CHART_LAYOUT = dict(
    font_family="Inter, sans-serif",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=40, b=10),
    title_font_size=15,
)


def render():
    df = load_featured_data()
    is_churn = df["Churn"] == "Yes"

    total_customers = len(df)
    churn_rate = is_churn.mean() * 100
    total_mrr = df["MonthlyCharges"].sum()
    mrr_at_risk = df.loc[is_churn, "MonthlyCharges"].sum()
    avg_tenure_active = df.loc[~is_churn, "tenure"].mean()
    avg_ltv = df["TotalCharges"].mean()

    section("Revenue exposure", "Recurring revenue currently at risk from churned accounts.")
    row1 = st.columns(3)
    row1[0].metric("Churn rate", f"{churn_rate:.1f}%")
    row1[1].metric("Total monthly recurring revenue", f"${total_mrr:,.0f}")
    row1[2].metric(
        "MRR at risk (churned)", f"${mrr_at_risk:,.0f}",
        delta=f"-{mrr_at_risk / total_mrr:.1%} of total", delta_color="inverse",
    )

    row2 = st.columns(3)
    row2[0].metric("Annualized revenue lost", f"${mrr_at_risk * 12:,.0f}")
    row2[1].metric("Avg. tenure (active customers)", f"{avg_tenure_active:.1f} mo")
    row2[2].metric("Avg. customer lifetime value to date", f"${avg_ltv:,.0f}")

    st.write("")
    left, right = st.columns(2)

    with left:
        section("Retention by contract type")
        retention = (
            df.groupby("Contract")["Churn"]
            .apply(lambda s: (s == "No").mean() * 100)
            .sort_values(ascending=False)
            .reset_index(name="retention_rate")
        )
        fig = px.bar(
            retention, x="Contract", y="retention_rate",
            text=retention["retention_rate"].round(1).astype(str) + "%",
        )
        fig.update_traces(marker_color="#3B5D52", textposition="outside")
        fig.update_layout(**CHART_LAYOUT, yaxis_title="Retention rate (%)", xaxis_title=None, showlegend=False)
        st.plotly_chart(fig, width="stretch")

    with right:
        section("Revenue at risk by state", "Top 10 states by churned monthly revenue.")
        revenue_at_risk = (
            df[is_churn].groupby("State")["MonthlyCharges"].sum()
            .sort_values(ascending=False).head(10).reset_index(name="revenue_at_risk")
        )
        fig2 = px.bar(revenue_at_risk, x="revenue_at_risk", y="State", orientation="h")
        fig2.update_traces(marker_color="#A93C26")
        fig2.update_layout(
            **CHART_LAYOUT, xaxis_title="Monthly revenue at risk ($)", yaxis_title=None,
            yaxis=dict(autorange="reversed"), showlegend=False,
        )
        st.plotly_chart(fig2, width="stretch")
