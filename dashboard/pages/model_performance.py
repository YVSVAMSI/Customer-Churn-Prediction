"""Model performance and explainability page."""

import plotly.express as px
import streamlit as st

from data_loader import (
    figure_path,
    load_feature_importance,
    load_final_metrics,
    load_model_comparison,
    load_smote_comparison,
)
from theme import section, status_pill

EVAL_FIGURES = [
    ("confusion_matrix.png", "Confusion Matrix"),
    ("roc_curves.png", "ROC Curves"),
    ("precision_recall_curves.png", "Precision-Recall Curves"),
]

CHART_LAYOUT = dict(
    font_family="Inter, sans-serif",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=30, b=10),
    showlegend=False,
)


def _importance_chart(df, top_n=10):
    top = df.head(top_n).sort_values("importance")
    fig = px.bar(top, x="importance", y="feature", orientation="h")
    fig.update_traces(marker_color="#3B5D52")
    fig.update_layout(**CHART_LAYOUT, xaxis_title="Relative importance", yaxis_title=None)
    return fig


def render():
    metrics = load_final_metrics()

    if metrics:
        model_name = metrics.get("best_model_name", metrics.get("model"))
        header_l, header_r = st.columns([2.4, 1], vertical_alignment="center")
        with header_l:
            section("Deployed model", f"{model_name} is the model currently serving predictions.")
        with header_r:
            status_pill("Deployed", tone="positive")

        cols = st.columns(5)
        cols[0].metric("Accuracy", f"{metrics['accuracy']:.1%}")
        cols[1].metric("Precision", f"{metrics['precision']:.1%}")
        cols[2].metric("Recall", f"{metrics['recall']:.1%}")
        cols[3].metric("F1 Score", f"{metrics['f1']:.1%}")
        cols[4].metric("ROC-AUC", f"{metrics['roc_auc']:.3f}")

    st.write("")
    comparison_df = load_model_comparison()
    if comparison_df is not None:
        section("Model comparison", "How the deployed model stacks up against alternatives evaluated during training.")
        st.dataframe(comparison_df, width="stretch", hide_index=True)

    smote_df = load_smote_comparison()
    if smote_df is not None:
        st.write("")
        section("Class balancing (SMOTE)", "Effect of rebalancing the minority churn class before training.")
        st.dataframe(smote_df, width="stretch", hide_index=True)
        st.caption(
            "SMOTE rebalances the training classes to improve recall on the minority "
            "(churn) class, typically at some cost to precision — the right trade-off "
            "for a retention use case where missing a churner is costlier than a false alarm."
        )

    st.write("")
    section("Evaluation curves")
    cols = st.columns(3)
    for i, (fname, title) in enumerate(EVAL_FIGURES):
        path = figure_path(fname)
        if path.exists():
            with cols[i]:
                st.markdown(f"**{title}**")
                st.image(str(path), width="stretch")

    st.write("")
    section("Feature importance & explainability", "What the model weighs most heavily when scoring churn risk.")

    native_df = load_feature_importance("native")
    permutation_df = load_feature_importance("permutation")

    if native_df is not None or permutation_df is not None:
        tab_native, tab_perm = st.tabs(["Native importance", "Permutation importance"])
        with tab_native:
            if native_df is not None:
                st.plotly_chart(_importance_chart(native_df), width="stretch")
        with tab_perm:
            if permutation_df is not None:
                st.plotly_chart(_importance_chart(permutation_df), width="stretch")

    shap_path = figure_path("shap_summary.png")
    if shap_path.exists():
        st.markdown("**SHAP summary**")
        st.image(str(shap_path), width="stretch")
