"""Live churn prediction form + batch scoring."""

import pandas as pd
import streamlit as st

from data_loader import load_feature_importance, load_predictor
from theme import risk_badge_html, section

RECOMMENDED_ACTIONS = {
    "High": [
        "Route to customer success for a proactive, personal check-in this week.",
        "Offer a contract or loyalty incentive to increase switching cost.",
        "Review recent support interactions for unresolved friction.",
    ],
    "Medium": [
        "Add to the next retention outreach campaign rather than an urgent one.",
        "Send a satisfaction survey to surface issues before they escalate.",
        "Monitor usage and billing changes over the next billing cycle.",
    ],
    "Low": [
        "No immediate action required; continue standard engagement.",
        "Consider for upsell or cross-sell opportunities given the low churn risk.",
    ],
}


def _customer_form():
    with st.form("customer_form"):
        section("Customer profile")
        c1, c2, c3 = st.columns(3)

        with c1:
            gender = st.selectbox("Gender", ["Female", "Male"])
            senior_citizen = st.selectbox("Senior citizen", [0, 1], format_func=lambda v: "Yes" if v else "No")
            partner = st.selectbox("Has partner", ["Yes", "No"])
            dependents = st.selectbox("Has dependents", ["Yes", "No"])
            tenure = st.slider("Tenure (months)", 0, 72, 12)
            state = st.selectbox("State", [
                "California", "Texas", "New York", "Florida", "Illinois", "Pennsylvania",
                "Ohio", "Georgia", "North Carolina", "Michigan", "Other",
            ])

        with c2:
            phone_service = st.selectbox("Phone service", ["Yes", "No"])
            multiple_lines = st.selectbox("Multiple lines", ["Yes", "No", "No phone service"])
            internet_service = st.selectbox("Internet service", ["DSL", "Fiber optic", "No"])
            online_security = st.selectbox("Online security", ["Yes", "No", "No internet service"])
            online_backup = st.selectbox("Online backup", ["Yes", "No", "No internet service"])
            device_protection = st.selectbox("Device protection", ["Yes", "No", "No internet service"])

        with c3:
            tech_support = st.selectbox("Tech support", ["Yes", "No", "No internet service"])
            streaming_tv = st.selectbox("Streaming TV", ["Yes", "No", "No internet service"])
            streaming_movies = st.selectbox("Streaming movies", ["Yes", "No", "No internet service"])
            contract = st.selectbox("Contract", ["Month-to-month", "One year", "Two year"])
            paperless_billing = st.selectbox("Paperless billing", ["Yes", "No"])
            payment_method = st.selectbox("Payment method", [
                "Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)",
            ])

        st.write("")
        section("Billing")
        b1, b2 = st.columns(2)
        with b1:
            monthly_charges = st.slider("Monthly charges ($)", 18.0, 130.0, 70.0)
        with b2:
            total_charges = st.number_input(
                "Total charges to date ($)", min_value=0.0, value=float(monthly_charges * tenure),
            )

        st.write("")
        submitted = st.form_submit_button("Predict churn risk", width="stretch")

    if not submitted:
        return None

    return {
        "customerID": "DASHBOARD-INPUT",
        "gender": gender, "SeniorCitizen": senior_citizen, "Partner": partner, "Dependents": dependents,
        "tenure": tenure, "PhoneService": phone_service, "MultipleLines": multiple_lines,
        "InternetService": internet_service, "OnlineSecurity": online_security, "OnlineBackup": online_backup,
        "DeviceProtection": device_protection, "TechSupport": tech_support, "StreamingTV": streaming_tv,
        "StreamingMovies": streaming_movies, "Contract": contract, "PaperlessBilling": paperless_billing,
        "PaymentMethod": payment_method, "MonthlyCharges": monthly_charges, "TotalCharges": total_charges,
        "State": state, "SignupDate": "2024-01-01",
    }


def _render_result(result):
    st.write("")
    with st.container(border=True):
        section("Prediction result")
        top = st.columns(3)
        top[0].metric("Prediction", result["churn_prediction"])
        top[1].metric("Churn probability", f"{result['churn_probability']:.1%}")
        with top[2]:
            st.markdown(
                "<div style='font-size:0.78rem; font-weight:500; color:var(--text-secondary); "
                "text-transform:uppercase; letter-spacing:0.04em; margin-bottom:0.5rem;'>Risk tier</div>",
                unsafe_allow_html=True,
            )
            st.markdown(risk_badge_html(result["risk_tier"]), unsafe_allow_html=True)

        st.progress(min(max(result["churn_probability"], 0.0), 1.0))

        st.write("")
        left, right = st.columns(2)
        with left:
            st.markdown("**Recommended actions**")
            for action in RECOMMENDED_ACTIONS.get(result["risk_tier"], []):
                st.markdown(f"- {action}")

        with right:
            st.markdown("**Top contributing factors**")
            st.caption("Features the deployed model relies on most heavily overall.")
            importance_df = load_feature_importance("native")
            if importance_df is not None:
                for _, row in importance_df.head(5).iterrows():
                    st.markdown(f"- {row['feature']}")


def render():
    tab_single, tab_batch = st.tabs(["Single customer", "Batch upload"])

    with tab_single:
        st.caption("Fill in customer attributes and get a live churn-risk prediction from the deployed model.")
        record = _customer_form()
        if record is not None:
            predictor = load_predictor()
            result = predictor.predict_one(record)
            _render_result(result)

    with tab_batch:
        section("Batch scoring", "Upload a CSV of raw customer records (same schema as `data/raw/telco_customer_churn.csv`) to score in bulk.")
        uploaded = st.file_uploader("Upload CSV", type="csv")
        if uploaded is not None:
            raw_df = pd.read_csv(uploaded)
            predictor = load_predictor()
            scored = predictor.predict(raw_df)
            st.success(f"Scored {len(scored)} customers.")
            st.dataframe(scored, width="stretch")
            st.download_button(
                "Download scored CSV",
                scored.to_csv(index=False).encode("utf-8"),
                file_name="scored_customers.csv",
                mime="text/csv",
            )
