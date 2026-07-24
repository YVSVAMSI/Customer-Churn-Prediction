"""Dataset overview page — also serves as the application's landing view."""

import pandas as pd
import streamlit as st

from data_loader import ROOT_DIR, load_featured_data, load_final_metrics
from theme import insight_card, section, status_pill


def _business_summary(df: pd.DataFrame) -> list[str]:
    is_churn = df["Churn"] == "Yes"
    churn_rate = is_churn.mean() * 100

    by_contract = df.groupby("Contract")["Churn"].apply(lambda s: (s == "Yes").mean() * 100)
    worst_contract = by_contract.idxmax()

    charge_gap = df.loc[is_churn, "MonthlyCharges"].mean() - df.loc[~is_churn, "MonthlyCharges"].mean()

    top_state = (
        df.loc[is_churn, "State"].value_counts().idxmax() if "State" in df.columns else None
    )

    lines = [
        f"{churn_rate:.1f}% of the customer base has churned to date, representing the "
        f"population the retention program should prioritize.",
        f"Customers on a {worst_contract.lower()} contract churn at the highest rate of any "
        f"contract type, making contract structure the strongest lever available.",
        f"Churned customers pay on average ${charge_gap:,.0f} more per month than retained "
        f"customers, suggesting price sensitivity plays a role at the higher end.",
    ]
    if top_state:
        lines.append(f"{top_state} accounts for the largest concentration of churned customers by state.")
    return lines


def render():
    df = load_featured_data()
    metrics = load_final_metrics()

    st.markdown(
        "<div class='section-desc' style='font-size:0.95rem; margin-top:-0.4rem;'>"
        "A snapshot of the customer base, the deployed model, and where retention risk "
        "is concentrated."
        "</div>",
        unsafe_allow_html=True,
    )
    st.write("")

    top = st.columns([1, 1, 1, 1.4], vertical_alignment="center")
    top[0].metric("Total customers", f"{len(df):,}")
    top[1].metric("Tracked features", f"{df.shape[1] - 1}")
    top[2].metric("Churned to date", f"{(df['Churn'] == 'Yes').sum():,}")
    with top[3]:
        st.markdown(
            "<div style='font-size:0.78rem; font-weight:500; color:var(--text-secondary); "
            "text-transform:uppercase; letter-spacing:0.04em; margin-bottom:0.45rem;'>Model status</div>",
            unsafe_allow_html=True,
        )
        if metrics:
            status_pill(f"{metrics.get('best_model_name', metrics.get('model'))} · deployed", tone="positive")
            st.caption(f"ROC-AUC {metrics['roc_auc']:.3f} on the held-out test set")
        else:
            status_pill("No model artifact found", tone="warning")

    st.write("")
    section("Business summary", "What the data says about churn drivers today.")
    summary_lines = _business_summary(df)
    cols = st.columns(2)
    cols[0].markdown(
        f'<div class="insight-card"><div class="insight-label">Headline</div>'
        f'<div class="insight-text">{summary_lines[0]}</div></div>',
        unsafe_allow_html=True,
    )
    cols[1].markdown(
        f'<div class="insight-card"><div class="insight-label">Strongest lever</div>'
        f'<div class="insight-text">{summary_lines[1]}</div></div>',
        unsafe_allow_html=True,
    )

    st.write("")
    section("Recent insights")
    cols2 = st.columns(2)
    with cols2[0]:
        insight_card("Pricing", summary_lines[2])
    with cols2[1]:
        insight_card("Geography", summary_lines[3] if len(summary_lines) > 3 else "State-level detail not available.")

    st.write("")
    section("Sample records")
    st.dataframe(df.head(20), width="stretch")

    section("Column summary")
    col_summary = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "missing": df.isna().sum(),
        "unique_values": df.nunique(),
    })
    st.dataframe(col_summary, width="stretch")

    dd_path = ROOT_DIR / "docs" / "data_dictionary.md"
    if dd_path.exists():
        with st.expander("Data dictionary"):
            st.markdown(dd_path.read_text(encoding="utf-8"))
