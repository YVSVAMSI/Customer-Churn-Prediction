"""Cached data/model loading helpers shared across dashboard pages."""

import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

DATA_PROCESSED_DIR = ROOT_DIR / "data" / "processed"
MODELS_DIR = ROOT_DIR / "models"
REPORTS_DIR = ROOT_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"


@st.cache_data
def load_featured_data():
    return pd.read_csv(DATA_PROCESSED_DIR / "churn_features.csv")


@st.cache_data
def load_model_comparison():
    path = REPORTS_DIR / "model_comparison.csv"
    return pd.read_csv(path) if path.exists() else None


@st.cache_data
def load_smote_comparison():
    path = REPORTS_DIR / "smote_comparison.csv"
    return pd.read_csv(path) if path.exists() else None


@st.cache_data
def load_final_metrics():
    path = REPORTS_DIR / "final_metrics.json"
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)


@st.cache_data
def load_feature_importance(kind: str = "native"):
    path = REPORTS_DIR / f"feature_importance_{kind}.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path)
    df.columns = ["feature", "importance"]
    return df.sort_values("importance", ascending=False).reset_index(drop=True)


@st.cache_resource
def load_predictor():
    from predict import ChurnPredictor
    return ChurnPredictor(models_dir=MODELS_DIR)


def figure_path(name: str) -> Path:
    return FIGURES_DIR / name
