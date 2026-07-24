"""
Feature engineering for the Telco Customer Churn dataset.

Builds derived business features on top of the cleaned dataset and produces
the model-ready encoded/scaled matrix. Mirrors
notebooks/03_feature_engineering.ipynb.
"""

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from utils import (
    CLEANED_CSV, FEATURED_CSV, MODEL_READY_CSV, MODELS_DIR, TARGET_COL,
    get_logger, load_csv, save_csv,
)

logger = get_logger("feature_engineering")

CONTRACT_DURATION_MAP = {"Month-to-month": 1, "One year": 12, "Two year": 24}

SERVICE_COLS = [
    "MultipleLines", "OnlineSecurity", "OnlineBackup", "DeviceProtection",
    "TechSupport", "StreamingTV", "StreamingMovies",
]


def add_business_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["ChargesPerTenure"] = df["TotalCharges"] / df["tenure"].replace(0, 1)
    df["AvgMonthlySpend"] = df["TotalCharges"] / (df["tenure"] + 1)

    df["IsSeniorCitizen"] = df["SeniorCitizen"].astype(int)
    df["IsLongTermCustomer"] = (df["tenure"] >= 24).astype(int)

    df["ContractDurationMonths"] = df["Contract"].map(CONTRACT_DURATION_MAP)

    df["ServiceCount"] = sum((df[c] == "Yes").astype(int) for c in SERVICE_COLS)

    internet_tier_weight = df["InternetService"].map({"Fiber optic": 2, "DSL": 1, "No": 0})
    df["TotalServiceScore"] = df["ServiceCount"] + internet_tier_weight

    df["TenureCategory"] = pd.cut(
        df["tenure"], bins=[-1, 12, 24, 48, 72],
        labels=["0-12", "13-24", "25-48", "49-72"],
    ).astype(str)

    df["HasInternetService"] = (df["InternetService"] != "No").astype(int)

    p75 = df["MonthlyCharges"].quantile(0.75)
    df["HighMonthlyCharge"] = (df["MonthlyCharges"] > p75).astype(int)

    df["IsAutoPayment"] = df["PaymentMethod"].str.contains("automatic").astype(int)

    return df


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df = add_business_features(df)
    logger.info("Added %d engineered features", 10)
    return df


def encode_and_scale(df: pd.DataFrame):
    """One-hot encode categoricals and scale numeric columns. Returns the
    model-ready dataframe (features + target) plus the fitted scaler and
    the list of numeric columns it was fit on (needed at inference time)."""
    df = df.copy()

    y = (df[TARGET_COL] == "Yes").astype(int)

    drop_cols = ["customerID", "SignupDate", TARGET_COL]
    X = df.drop(columns=[c for c in drop_cols if c in df.columns])

    numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = X.select_dtypes(include="object").columns.tolist()

    X_encoded = pd.get_dummies(X, columns=categorical_cols, drop_first=True)
    bool_cols = X_encoded.select_dtypes(include="bool").columns
    X_encoded[bool_cols] = X_encoded[bool_cols].astype(int)

    scaler = StandardScaler()
    X_encoded[numeric_cols] = scaler.fit_transform(X_encoded[numeric_cols])

    model_df = X_encoded.copy()
    model_df[TARGET_COL] = y.values

    return model_df, scaler, numeric_cols, X_encoded.columns.tolist()


def run(in_path=CLEANED_CSV, out_path=FEATURED_CSV, model_ready_path=MODEL_READY_CSV) -> pd.DataFrame:
    logger.info("Loading cleaned data from %s", in_path)
    df = load_csv(in_path)

    featured_df = build_features(df)
    save_csv(featured_df, out_path)
    logger.info("Saved human-readable feature-engineered data -> %s (shape=%s)", out_path, featured_df.shape)

    model_df, scaler, numeric_cols, encoded_cols = encode_and_scale(featured_df)
    save_csv(model_df, model_ready_path)
    logger.info("Saved model-ready encoded data -> %s (shape=%s)", model_ready_path, model_df.shape)

    joblib.dump(scaler, MODELS_DIR / "scaler.joblib")
    joblib.dump(numeric_cols, MODELS_DIR / "numeric_cols.joblib")
    joblib.dump([c for c in encoded_cols if c != TARGET_COL], MODELS_DIR / "encoded_columns.joblib")

    return featured_df


if __name__ == "__main__":
    run()
