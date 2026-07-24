"""
Data cleaning pipeline for the Telco Customer Churn dataset.

Handles: missing values, duplicates, outliers, categorical normalization,
and type coercion. Mirrors notebooks/01_data_cleaning.ipynb.
"""

import numpy as np
import pandas as pd

from utils import (
    RAW_CSV, CLEANED_CSV, NUMERIC_COLS, TARGET_COL,
    get_logger, load_csv, save_csv,
)

logger = get_logger("preprocessing")


def strip_and_title_case_text(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize whitespace/casing inconsistencies in object columns."""
    df = df.copy()
    obj_cols = df.select_dtypes(include="object").columns
    for col in obj_cols:
        df[col] = df[col].astype(str).str.strip()
    # gender and Churn have known casing issues in the raw feed
    if "gender" in df.columns:
        df["gender"] = df["gender"].str.capitalize()
    if TARGET_COL in df.columns:
        df[TARGET_COL] = df[TARGET_COL].str.capitalize()
    return df


def fix_total_charges(df: pd.DataFrame) -> pd.DataFrame:
    """TotalCharges arrives as an object column with blank strings for a
    handful of brand-new customers; coerce to numeric and impute with 0
    (consistent with tenure == 0)."""
    df = df.copy()
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    zero_tenure_mask = df["TotalCharges"].isna() & (df["tenure"].fillna(0) == 0)
    df.loc[zero_tenure_mask, "TotalCharges"] = 0.0
    return df


def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """Impute remaining missing values: median for numeric, mode for
    categorical. Logged so the notebook can display before/after counts."""
    df = df.copy()
    missing_before = df.isna().sum()
    missing_before = missing_before[missing_before > 0]
    logger.info("Missing values before imputation:\n%s", missing_before)

    for col in NUMERIC_COLS:
        if df[col].isna().any():
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)

    obj_cols = df.select_dtypes(include="object").columns
    for col in obj_cols:
        if df[col].isna().any() or (df[col] == "nan").any():
            df[col] = df[col].replace("nan", np.nan)
            mode_val = df[col].mode(dropna=True)[0]
            df[col] = df[col].fillna(mode_val)

    return df


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    n_before = len(df)
    df = df.drop_duplicates(subset="customerID", keep="first").reset_index(drop=True)
    n_after = len(df)
    logger.info("Removed %d duplicate rows (%d -> %d)", n_before - n_after, n_before, n_after)
    return df


def treat_outliers(df: pd.DataFrame, cols=("MonthlyCharges",), method="iqr_cap") -> pd.DataFrame:
    """Cap outliers using the IQR rule rather than dropping rows, to avoid
    losing otherwise-valid customer records."""
    df = df.copy()
    for col in cols:
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        n_outliers = ((df[col] < lower) | (df[col] > upper)).sum()
        logger.info("%s: capping %d outliers to [%.2f, %.2f]", col, n_outliers, lower, upper)
        df[col] = df[col].clip(lower=lower, upper=upper)
    return df


def coerce_types(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["tenure"] = df["tenure"].round().astype(int)
    df["SeniorCitizen"] = df["SeniorCitizen"].astype(int)
    df["SignupDate"] = pd.to_datetime(df["SignupDate"], errors="coerce")
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Full cleaning pipeline, in order."""
    df = strip_and_title_case_text(df)
    df = fix_total_charges(df)
    df = handle_missing_values(df)
    df = remove_duplicates(df)
    df = treat_outliers(df)
    df = coerce_types(df)
    df = df[df[TARGET_COL].isin(["Yes", "No"])].reset_index(drop=True)
    return df


def run(raw_path=RAW_CSV, out_path=CLEANED_CSV) -> pd.DataFrame:
    logger.info("Loading raw data from %s", raw_path)
    raw_df = load_csv(raw_path)
    logger.info("Raw shape: %s", raw_df.shape)

    cleaned_df = clean_data(raw_df)
    logger.info("Cleaned shape: %s", cleaned_df.shape)
    logger.info("Remaining nulls: %d", cleaned_df.isna().sum().sum())

    save_csv(cleaned_df, out_path)
    logger.info("Saved cleaned data -> %s", out_path)
    return cleaned_df


if __name__ == "__main__":
    run()
