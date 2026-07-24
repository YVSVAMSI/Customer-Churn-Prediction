"""
Inference module: load the trained model + preprocessing artifacts and score
new customer records.

Usage as a library (used by the Streamlit dashboard):

    from predict import ChurnPredictor
    predictor = ChurnPredictor()
    result = predictor.predict_one({...raw customer fields...})

Usage as a CLI (batch scoring of a CSV of raw customer records):

    python src/predict.py --input path/to/customers.csv --output scored.csv
"""

import argparse

import joblib
import pandas as pd

from feature_engineering import add_business_features
from preprocessing import clean_data
from utils import MODELS_DIR, TARGET_COL, get_logger

logger = get_logger("predict")


class ChurnPredictor:
    def __init__(self, models_dir=MODELS_DIR):
        self.model = joblib.load(models_dir / "best_model.joblib")
        self.feature_names = joblib.load(models_dir / "feature_names.joblib")
        self.scaler = joblib.load(models_dir / "scaler.joblib")
        self.numeric_cols = joblib.load(models_dir / "numeric_cols.joblib")
        self.encoded_cols = joblib.load(models_dir / "encoded_columns.joblib")

    def _prepare(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """Run the same cleaning + feature engineering + encoding pipeline
        used at training time, so a raw customer row can be scored."""
        df = raw_df.copy()

        # clean_data() drops rows with invalid Churn; inference rows won't
        # have a real target, so add a placeholder before cleaning and drop
        # it back out afterwards.
        had_target = TARGET_COL in df.columns
        if not had_target:
            df[TARGET_COL] = "No"

        cleaned = clean_data(df)
        featured = add_business_features(cleaned)

        drop_cols = ["customerID", "SignupDate", TARGET_COL]
        X = featured.drop(columns=[c for c in drop_cols if c in featured.columns])

        categorical_cols = X.select_dtypes(include="object").columns.tolist()
        X_encoded = pd.get_dummies(X, columns=categorical_cols, drop_first=True)
        bool_cols = X_encoded.select_dtypes(include="bool").columns
        X_encoded[bool_cols] = X_encoded[bool_cols].astype(int)

        # Align to the exact training-time column set (missing dummy columns
        # -> 0, unseen columns dropped) so the scaler/model always see the
        # same schema regardless of which categories appear in this batch.
        X_encoded = X_encoded.reindex(columns=self.encoded_cols, fill_value=0)

        X_encoded[self.numeric_cols] = self.scaler.transform(X_encoded[self.numeric_cols])
        return X_encoded

    def predict(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        X = self._prepare(raw_df)
        proba = self.model.predict_proba(X)[:, 1]
        pred = (proba >= 0.5).astype(int)
        out = raw_df.copy().reset_index(drop=True)
        out["churn_probability"] = proba
        out["churn_prediction"] = pd.Series(pred).map({1: "Yes", 0: "No"})
        return out

    def predict_one(self, record: dict) -> dict:
        raw_df = pd.DataFrame([record])
        scored = self.predict(raw_df)
        row = scored.iloc[0]
        return {
            "churn_probability": float(row["churn_probability"]),
            "churn_prediction": row["churn_prediction"],
            "risk_tier": (
                "High" if row["churn_probability"] >= 0.6
                else "Medium" if row["churn_probability"] >= 0.3
                else "Low"
            ),
        }


def main():
    parser = argparse.ArgumentParser(description="Batch-score raw customer records for churn risk.")
    parser.add_argument("--input", required=True, help="CSV of raw customer records (same schema as data/raw).")
    parser.add_argument("--output", required=True, help="Where to write the scored CSV.")
    args = parser.parse_args()

    predictor = ChurnPredictor()
    raw_df = pd.read_csv(args.input)
    scored = predictor.predict(raw_df)
    scored.to_csv(args.output, index=False)
    logger.info("Scored %d records -> %s", len(scored), args.output)


if __name__ == "__main__":
    main()
