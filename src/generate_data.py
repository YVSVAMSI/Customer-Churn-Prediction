"""
Synthetic Telco-style customer churn data generator.

Produces a ~10,000-row dataset that mirrors the schema of the well-known
IBM/Kaggle "Telco Customer Churn" dataset, but is generated programmatically so
the project is fully reproducible and license-free. The generator injects a
realistic churn signal (contract type, tenure, charges, support services,
payment method, etc. all move churn probability in the directions observed in
the real-world dataset) plus deliberate data-quality issues (missing values,
duplicate rows, outliers, inconsistent string formatting) so the cleaning
notebook has genuine work to do.

Run:
    python src/generate_data.py
"""

import numpy as np
import pandas as pd
import string
from pathlib import Path

RANDOM_SEED = 42
N_ROWS = 9950          # unique customers before duplicates are injected
N_DUPLICATES = 50       # duplicate rows appended -> 10,000 total records

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

US_STATES = [
    "California", "Texas", "New York", "Florida", "Illinois", "Pennsylvania",
    "Ohio", "Georgia", "North Carolina", "Michigan", "New Jersey", "Virginia",
    "Washington", "Arizona", "Massachusetts", "Tennessee", "Indiana", "Missouri",
    "Maryland", "Wisconsin", "Colorado", "Minnesota", "South Carolina", "Alabama",
    "Louisiana", "Kentucky", "Oregon", "Oklahoma", "Connecticut", "Utah",
]


def _customer_id(rng, i):
    digits = "".join(rng.choice(list(string.digits), 4))
    letters = "".join(rng.choice(list(string.ascii_uppercase), 5))
    return f"{digits}-{letters}"


def generate_raw_dataframe(n_rows=N_ROWS, seed=RANDOM_SEED):
    rng = np.random.default_rng(seed)

    gender = rng.choice(["Male", "Female"], size=n_rows)
    senior_citizen = rng.choice([0, 1], size=n_rows, p=[0.84, 0.16])
    partner = rng.choice(["Yes", "No"], size=n_rows, p=[0.48, 0.52])
    # Dependents correlated with Partner
    dependents = np.where(
        partner == "Yes",
        rng.choice(["Yes", "No"], size=n_rows, p=[0.55, 0.45]),
        rng.choice(["Yes", "No"], size=n_rows, p=[0.12, 0.88]),
    )

    tenure = rng.integers(0, 73, size=n_rows)  # 0-72 months

    phone_service = rng.choice(["Yes", "No"], size=n_rows, p=[0.90, 0.10])
    multiple_lines = np.where(
        phone_service == "No",
        "No phone service",
        rng.choice(["Yes", "No"], size=n_rows, p=[0.42, 0.58]),
    )

    internet_service = rng.choice(
        ["DSL", "Fiber optic", "No"], size=n_rows, p=[0.34, 0.44, 0.22]
    )

    def internet_dependent_col(p_yes):
        col = np.where(
            internet_service == "No",
            "No internet service",
            rng.choice(["Yes", "No"], size=n_rows, p=[p_yes, 1 - p_yes]),
        )
        return col

    online_security = internet_dependent_col(0.29)
    online_backup = internet_dependent_col(0.35)
    device_protection = internet_dependent_col(0.34)
    tech_support = internet_dependent_col(0.29)
    streaming_tv = internet_dependent_col(0.38)
    streaming_movies = internet_dependent_col(0.39)

    contract = rng.choice(
        ["Month-to-month", "One year", "Two year"], size=n_rows, p=[0.55, 0.21, 0.24]
    )
    paperless_billing = rng.choice(["Yes", "No"], size=n_rows, p=[0.59, 0.41])
    payment_method = rng.choice(
        [
            "Electronic check",
            "Mailed check",
            "Bank transfer (automatic)",
            "Credit card (automatic)",
        ],
        size=n_rows,
        p=[0.34, 0.23, 0.22, 0.21],
    )

    state = rng.choice(US_STATES, size=n_rows)

    # ---- Monthly charges: base fee + service add-ons ----
    base = np.where(internet_service == "Fiber optic", 60.0,
             np.where(internet_service == "DSL", 35.0, 20.0))
    addon_cols = [multiple_lines, online_security, online_backup,
                  device_protection, tech_support, streaming_tv, streaming_movies]
    addon_cost = np.zeros(n_rows)
    for col in addon_cols:
        addon_cost += np.where(col == "Yes", rng.uniform(4, 8, size=n_rows), 0.0)
    noise = rng.normal(0, 3, size=n_rows)
    monthly_charges = np.clip(base + addon_cost + noise, 18.0, 130.0).round(2)

    total_charges = (monthly_charges * tenure + rng.normal(0, 15, size=n_rows)).clip(min=0).round(2)
    # Brand-new customers legitimately have 0 tenure -> TotalCharges essentially 0
    total_charges = np.where(tenure == 0, 0.0, total_charges)

    signup_date = pd.Timestamp("2024-07-24") - pd.to_timedelta(tenure * 30, unit="D")

    customer_id = np.array([_customer_id(rng, i) for i in range(n_rows)])

    # ---------------- Churn signal (logistic model) ----------------
    z = (
        -1.55
        + np.where(contract == "Month-to-month", 1.35, 0.0)
        + np.where(contract == "One year", 0.15, 0.0)
        - 0.045 * tenure
        + 0.014 * (monthly_charges - 65)
        + np.where(internet_service == "Fiber optic", 0.55, 0.0)
        + np.where(tech_support == "No", 0.45, 0.0)
        + np.where(online_security == "No", 0.30, 0.0)
        + np.where(payment_method == "Electronic check", 0.40, 0.0)
        + np.where(paperless_billing == "Yes", 0.20, 0.0)
        + np.where(senior_citizen == 1, 0.25, 0.0)
        - np.where(partner == "Yes", 0.20, 0.0)
        - np.where(dependents == "Yes", 0.25, 0.0)
        + rng.normal(0, 0.55, size=n_rows)
    )
    churn_prob = 1 / (1 + np.exp(-z))
    churn = np.where(rng.uniform(size=n_rows) < churn_prob, "Yes", "No")

    df = pd.DataFrame(
        {
            "customerID": customer_id,
            "gender": gender,
            "SeniorCitizen": senior_citizen,
            "Partner": partner,
            "Dependents": dependents,
            "tenure": tenure,
            "PhoneService": phone_service,
            "MultipleLines": multiple_lines,
            "InternetService": internet_service,
            "OnlineSecurity": online_security,
            "OnlineBackup": online_backup,
            "DeviceProtection": device_protection,
            "TechSupport": tech_support,
            "StreamingTV": streaming_tv,
            "StreamingMovies": streaming_movies,
            "Contract": contract,
            "PaperlessBilling": paperless_billing,
            "PaymentMethod": payment_method,
            "MonthlyCharges": monthly_charges,
            "TotalCharges": total_charges,
            "State": state,
            "SignupDate": signup_date.strftime("%Y-%m-%d"),
            "Churn": churn,
        }
    )
    return df, rng


def inject_data_quality_issues(df, rng):
    """Deliberately dirty the data so the cleaning notebook has real work."""
    df = df.copy()
    n = len(df)

    # 1. Missing TotalCharges represented as blank strings (mirrors the real
    #    Telco dataset quirk where new customers have a blank TotalCharges).
    blank_idx = rng.choice(n, size=25, replace=False)
    df["TotalCharges"] = df["TotalCharges"].astype(object)
    df.loc[blank_idx, "TotalCharges"] = " "

    # 2. A handful of genuinely missing numeric/categorical values.
    for col, k in [("MonthlyCharges", 15), ("tenure", 10), ("InternetService", 12),
                   ("PaymentMethod", 8)]:
        idx = rng.choice(n, size=k, replace=False)
        df.loc[idx, col] = np.nan

    # 3. Outliers in MonthlyCharges (data-entry errors).
    outlier_idx = rng.choice(n, size=6, replace=False)
    df.loc[outlier_idx, "MonthlyCharges"] = rng.uniform(400, 600, size=6).round(2)

    # 4. Inconsistent casing / whitespace in categorical text columns.
    messy_idx = rng.choice(n, size=40, replace=False)
    half = len(messy_idx) // 2
    df.loc[messy_idx[:half], "gender"] = df.loc[messy_idx[:half], "gender"].str.lower()
    df.loc[messy_idx[half:], "Churn"] = df.loc[messy_idx[half:], "Churn"].apply(
        lambda v: f" {v} "
    )

    # 5. Duplicate rows (exact copies of random existing customers).
    dup_rows = df.sample(n=N_DUPLICATES, random_state=42, replace=False)
    df = pd.concat([df, dup_rows], ignore_index=True)

    # Shuffle so duplicates / dirty rows aren't clustered at the end.
    df = df.sample(frac=1, random_state=7).reset_index(drop=True)
    return df


def main():
    df, rng = generate_raw_dataframe()
    dirty_df = inject_data_quality_issues(df, rng)

    out_path = RAW_DIR / "telco_customer_churn.csv"
    dirty_df.to_csv(out_path, index=False)

    print(f"Saved {len(dirty_df):,} rows -> {out_path}")
    print(f"Churn rate (raw, ignoring dirty rows): {(df['Churn'] == 'Yes').mean():.3%}")
    print(dirty_df.isna().sum()[lambda s: s > 0])


if __name__ == "__main__":
    main()
