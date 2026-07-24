"""
Model training pipeline for Telco Customer Churn prediction.

- Train/test split
- Baseline models WITHOUT SMOTE vs WITH SMOTE (comparison saved to reports/)
- 5-model comparison: Logistic Regression, Decision Tree, Random Forest,
  XGBoost, Gradient Boosting
- Stratified k-fold cross-validation
- Hyperparameter tuning (RandomizedSearchCV) for the tree ensembles
- Full evaluation suite: accuracy, precision, recall, F1, ROC-AUC, confusion
  matrix, ROC curve, precision-recall curve
- Feature importance (XGBoost native + permutation importance) + SHAP
- Saves the best model (by ROC-AUC) to models/best_model.joblib

Run:
    python src/train.py
"""

import json
import warnings

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay, PrecisionRecallDisplay, RocCurveDisplay,
    accuracy_score, f1_score, precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import (
    RandomizedSearchCV, StratifiedKFold, cross_val_score, train_test_split,
)
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from utils import MODEL_READY_CSV, FIGURES_DIR, MODELS_DIR, REPORTS_DIR, TARGET_COL, get_logger, load_csv

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid")
logger = get_logger("train")

RANDOM_STATE = 42


def load_model_matrix():
    df = load_csv(MODEL_READY_CSV)
    y = df[TARGET_COL]
    X = df.drop(columns=[TARGET_COL])
    return X, y


MODEL_ZOO = {
    "Logistic Regression": LogisticRegression(max_iter=1000, random_state=RANDOM_STATE),
    "Decision Tree": DecisionTreeClassifier(random_state=RANDOM_STATE),
    "Random Forest": RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=-1),
    "XGBoost": XGBClassifier(
        random_state=RANDOM_STATE, eval_metric="logloss", n_jobs=-1
    ),
    "Gradient Boosting": GradientBoostingClassifier(random_state=RANDOM_STATE),
}

PARAM_GRIDS = {
    "Random Forest": {
        "n_estimators": [200, 300, 500],
        "max_depth": [None, 8, 12, 16],
        "min_samples_split": [2, 5, 10],
        "min_samples_leaf": [1, 2, 4],
    },
    "XGBoost": {
        "n_estimators": [200, 300, 500],
        "max_depth": [3, 4, 5, 6],
        "learning_rate": [0.01, 0.05, 0.1],
        "subsample": [0.7, 0.85, 1.0],
        "colsample_bytree": [0.7, 0.85, 1.0],
    },
}


def evaluate(model, X_test, y_test, name):
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    return {
        "model": name,
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred),
        "recall": recall_score(y_test, y_pred),
        "f1": f1_score(y_test, y_pred),
        "roc_auc": roc_auc_score(y_test, y_proba),
    }


def compare_smote_effect(X_train, y_train, X_test, y_test):
    """Train a Logistic Regression + Random Forest with and without SMOTE to
    quantify the effect of class rebalancing on minority-class recall."""
    rows = []
    for name, base_model in [
        ("Logistic Regression", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)),
        ("Random Forest", RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=-1)),
    ]:
        base_model.fit(X_train, y_train)
        rows.append({**evaluate(base_model, X_test, y_test, name), "smote": False})

        sm = SMOTE(random_state=RANDOM_STATE)
        X_res, y_res = sm.fit_resample(X_train, y_train)
        smote_model = base_model.__class__(**base_model.get_params())
        smote_model.fit(X_res, y_res)
        rows.append({**evaluate(smote_model, X_test, y_test, name), "smote": True})

    df = pd.DataFrame(rows)
    df.to_csv(REPORTS_DIR / "smote_comparison.csv", index=False)
    logger.info("SMOTE comparison:\n%s", df.to_string(index=False))
    return df


def _smote_pipeline(model):
    """SMOTE resampling wrapped in an imblearn Pipeline so oversampling is
    fit ONLY on each training fold, never on validation data -- applying
    SMOTE before cross-validation (a common mistake) leaks synthetic
    neighbors across folds and inflates CV scores relative to true
    held-out performance."""
    return ImbPipeline([
        ("smote", SMOTE(random_state=RANDOM_STATE)),
        ("clf", model),
    ])


def train_and_compare_models(X_train, y_train, X_test, y_test):
    """Train all 5 models with SMOTE applied inside a fold-safe pipeline,
    5-fold CV, and record comparison metrics."""
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    results = []
    fitted_models = {}

    for name, model in MODEL_ZOO.items():
        pipeline = _smote_pipeline(model)
        cv_scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=-1)
        pipeline.fit(X_train, y_train)
        metrics = evaluate(pipeline, X_test, y_test, name)
        metrics["cv_roc_auc_mean"] = cv_scores.mean()
        metrics["cv_roc_auc_std"] = cv_scores.std()
        results.append(metrics)
        fitted_models[name] = pipeline
        logger.info("%s -> ROC-AUC (test)=%.4f | CV ROC-AUC=%.4f (+/- %.4f)",
                     name, metrics["roc_auc"], cv_scores.mean(), cv_scores.std())

    results_df = pd.DataFrame(results).sort_values("roc_auc", ascending=False)
    results_df.to_csv(REPORTS_DIR / "model_comparison.csv", index=False)
    return results_df, fitted_models


def tune_hyperparameters(X_train, y_train, model_name):
    """RandomizedSearchCV over a SMOTE + classifier pipeline; SMOTE is
    refit on each inner training fold, keeping the search leakage-free."""
    logger.info("Running RandomizedSearchCV for %s ...", model_name)
    base_model = MODEL_ZOO[model_name].__class__()
    pipeline = _smote_pipeline(base_model)
    param_distributions = {f"clf__{k}": v for k, v in PARAM_GRIDS[model_name].items()}

    search = RandomizedSearchCV(
        pipeline,
        param_distributions=param_distributions,
        n_iter=15,
        scoring="roc_auc",
        cv=3,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    search.fit(X_train, y_train)
    logger.info("Best params for %s: %s", model_name, search.best_params_)
    return search.best_estimator_, search.best_params_, search.best_score_


def get_classifier(model):
    """Unwrap the underlying classifier if `model` is a SMOTE pipeline."""
    return model.named_steps["clf"] if hasattr(model, "named_steps") else model


def plot_confusion_matrix(model, X_test, y_test, name):
    fig, ax = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay.from_estimator(
        model, X_test, y_test, display_labels=["No Churn", "Churn"],
        cmap="Blues", ax=ax, colorbar=False,
    )
    ax.set_title(f"Confusion Matrix — {name}")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "confusion_matrix.png", dpi=150)
    plt.close(fig)


def plot_roc_pr_curves(models_dict, X_test, y_test):
    fig, ax = plt.subplots(figsize=(6, 5))
    for name, model in models_dict.items():
        RocCurveDisplay.from_estimator(model, X_test, y_test, ax=ax, name=name)
    ax.plot([0, 1], [0, 1], linestyle="--", color="gray", label="Chance")
    ax.set_title("ROC Curves — Model Comparison")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "roc_curves.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 5))
    for name, model in models_dict.items():
        PrecisionRecallDisplay.from_estimator(model, X_test, y_test, ax=ax, name=name)
    ax.set_title("Precision-Recall Curves — Model Comparison")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "precision_recall_curves.png", dpi=150)
    plt.close(fig)


def plot_feature_importance(model, feature_names, X_test, y_test):
    clf = get_classifier(model)
    # Native importance (works for tree models / XGBoost)
    if hasattr(clf, "feature_importances_"):
        imp = pd.Series(clf.feature_importances_, index=feature_names).sort_values(ascending=False).head(15)
        fig, ax = plt.subplots(figsize=(8, 6))
        sns.barplot(x=imp.values, y=imp.index, ax=ax, color="#4C78A8")
        ax.set_title("Top 15 Feature Importances (Native)")
        ax.set_xlabel("Importance")
        fig.tight_layout()
        fig.savefig(FIGURES_DIR / "feature_importance_native.png", dpi=150)
        plt.close(fig)
        imp.to_csv(REPORTS_DIR / "feature_importance_native.csv")

    # Permutation importance (model-agnostic, more reliable)
    perm = permutation_importance(model, X_test, y_test, n_repeats=8, random_state=RANDOM_STATE, n_jobs=-1)
    perm_imp = pd.Series(perm.importances_mean, index=feature_names).sort_values(ascending=False).head(15)
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.barplot(x=perm_imp.values, y=perm_imp.index, ax=ax, color="#F58518")
    ax.set_title("Top 15 Permutation Importances")
    ax.set_xlabel("Mean decrease in ROC-AUC")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "feature_importance_permutation.png", dpi=150)
    plt.close(fig)
    perm_imp.to_csv(REPORTS_DIR / "feature_importance_permutation.csv")


def plot_shap_summary(model, X_test, feature_names):
    try:
        clf = get_classifier(model)
        sample = X_test.sample(min(500, len(X_test)), random_state=RANDOM_STATE)
        explainer = shap.TreeExplainer(clf)
        shap_values = explainer.shap_values(sample)
        if isinstance(shap_values, list):
            shap_values = shap_values[1]

        plt.figure(figsize=(8, 6))
        shap.summary_plot(shap_values, sample, feature_names=feature_names, show=False)
        plt.title("SHAP Summary — Feature Impact on Churn Prediction")
        plt.tight_layout()
        plt.savefig(FIGURES_DIR / "shap_summary.png", dpi=150, bbox_inches="tight")
        plt.close()
    except Exception as e:
        logger.warning("SHAP plotting skipped: %s", e)


def main():
    X, y = load_model_matrix()
    feature_names = X.columns.tolist()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE
    )
    logger.info("Train shape: %s | Test shape: %s", X_train.shape, X_test.shape)
    logger.info("Train churn rate: %.2f%% | Test churn rate: %.2f%%",
                y_train.mean() * 100, y_test.mean() * 100)

    # 1) SMOTE effect comparison
    compare_smote_effect(X_train, y_train, X_test, y_test)

    # 2) Train + compare all 5 models (SMOTE applied inside a fold-safe pipeline)
    results_df, fitted_models = train_and_compare_models(
        X_train, y_train, X_test, y_test
    )
    logger.info("Model comparison:\n%s", results_df.to_string(index=False))

    # 3) Hyperparameter tuning for the two ensemble models
    tuned = {}
    tuning_summary = []
    for model_name in ["Random Forest", "XGBoost"]:
        best_est, best_params, best_cv_score = tune_hyperparameters(X_train, y_train, model_name)
        tuned[model_name] = best_est
        metrics = evaluate(best_est, X_test, y_test, f"{model_name} (Tuned)")
        tuning_summary.append({**metrics, "best_params": json.dumps(best_params), "cv_roc_auc": best_cv_score})

    tuning_df = pd.DataFrame(tuning_summary)
    tuning_df.to_csv(REPORTS_DIR / "tuning_results.csv", index=False)
    logger.info("Tuning results:\n%s", tuning_df.drop(columns=["best_params"]).to_string(index=False))

    # 4) Pick overall best model by test ROC-AUC across baseline + tuned
    all_candidates = {**fitted_models, **{f"{k} (Tuned)": v for k, v in tuned.items()}}
    scored = {name: evaluate(m, X_test, y_test, name)["roc_auc"] for name, m in all_candidates.items()}
    best_name = max(scored, key=scored.get)
    best_model = all_candidates[best_name]
    logger.info("BEST MODEL: %s (ROC-AUC=%.4f)", best_name, scored[best_name])

    # 5) Evaluation artifacts for the best model
    plot_confusion_matrix(best_model, X_test, y_test, best_name)
    plot_roc_pr_curves({k: v for k, v in all_candidates.items()}, X_test, y_test)
    plot_feature_importance(best_model, feature_names, X_test, y_test)
    if hasattr(get_classifier(best_model), "feature_importances_"):
        plot_shap_summary(best_model, X_test, feature_names)

    final_metrics = evaluate(best_model, X_test, y_test, best_name)
    final_metrics["best_model_name"] = best_name
    with open(REPORTS_DIR / "final_metrics.json", "w") as f:
        json.dump(final_metrics, f, indent=2)

    # 6) Persist best model + metadata
    joblib.dump(best_model, MODELS_DIR / "best_model.joblib")
    joblib.dump(feature_names, MODELS_DIR / "feature_names.joblib")
    with open(MODELS_DIR / "model_metadata.json", "w") as f:
        json.dump({"best_model_name": best_name, "metrics": final_metrics}, f, indent=2, default=str)

    logger.info("Saved best model -> %s", MODELS_DIR / "best_model.joblib")


if __name__ == "__main__":
    main()
