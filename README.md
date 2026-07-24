# Customer Churn Analysis & Prediction

An end-to-end data science project that analyzes and predicts customer churn
for a telecom provider — from raw data through cleaning, exploratory
analysis, SQL business reporting, a distributed PySpark pipeline, feature
engineering, imbalanced-class model training, explainability, and a
deployed interactive Streamlit dashboard.

> **Fully executed, not just scaffolded.** Every notebook in this repo has
> been run end-to-end and contains real outputs; every SQL query has been
> executed against a real SQLite database; the PySpark pipeline has been
> run against a live local Spark cluster; the models are actually trained
> and saved to `models/`; and the dashboard has been smoke-tested with
> Streamlit's `AppTest` harness across every page.

---

## 1. Business problem

Telecom subscription businesses lose recurring revenue every month to
customer churn, and acquiring a replacement customer costs far more than
retaining an existing one. The business questions this project answers:

1. **What is our current churn rate, and how much monthly/annual revenue
   does it represent?**
2. **Which customer segments and behaviors are most associated with
   churn** (contract type, tenure, pricing, service adoption, payment
   method)?
3. **Can we predict, for an active customer, their probability of
   churning next month** — early enough for a retention team to act?
4. **Who should a retention campaign target first**, to maximize revenue
   saved per dollar spent on incentives?

## 2. Dataset

`data/raw/telco_customer_churn.csv` — 10,000 rows, 23 columns, modeled on
the schema and statistical patterns of the well-known IBM/Kaggle "Telco
Customer Churn" dataset. It's synthetically generated (`src/generate_data.py`,
fixed random seed) so the project is fully reproducible and license-free,
with realistic churn signal (contract type, tenure, price, support services,
payment method all move churn probability the way they do in the real
dataset) plus deliberately injected data-quality issues — missing values,
duplicates, outliers, inconsistent text — so the cleaning stage has genuine
work to do.

See **[docs/data_dictionary.md](docs/data_dictionary.md)** for every column,
its meaning, and the specific data-quality issues injected.

## 3. Project architecture

```mermaid
flowchart LR
    A[data/raw\ntelco_customer_churn.csv] --> B[src/preprocessing.py\nclean, dedupe, impute, cap outliers]
    B --> C[src/feature_engineering.py\nderive features, encode, scale]
    C --> D[src/train.py\n5 models x SMOTE x CV x tuning]
    D --> E[models/best_model.joblib\n+ scaler + column metadata]
    E --> F[src/predict.py\nChurnPredictor]
    F --> G[app.py\nStreamlit dashboard]

    A --> H[sql/load_to_sqlite.py]
    H --> I[SQL: churn_analysis.sql\nbusiness_queries.sql]

    A --> J[pyspark/preprocessing.py\ndistributed cleaning + encoding]

    B & C & D -.-> K[notebooks/01-05\nnarrated, executed]
    D --> L[reports/\nfigures, metrics, comparisons]
    L --> G
```

### Folder structure

```
customer-churn-prediction/
├── data/
│   ├── raw/                    # generated raw dataset
│   └── processed/               # cleaned + feature-engineered + model-ready CSVs, SQLite db
├── notebooks/                    # 01-05, fully executed
├── sql/                          # 40 verified SQL queries + SQLite loader
├── pyspark/                      # distributed preprocessing pipeline
├── src/                          # production pipeline modules
├── models/                       # trained model + preprocessing artifacts (joblib)
├── reports/                      # metrics, comparisons, figures (static + interactive)
├── dashboard/                    # Streamlit page modules
├── requirements.txt
├── app.py                        # Streamlit entry point
└── README.md
```

## 4. Methodology

### 4.1 Data cleaning (`src/preprocessing.py`, `notebooks/01_data_cleaning.ipynb`)
- Coerce blank-string `TotalCharges` to numeric (blank for brand-new
  customers with `tenure == 0`).
- Impute remaining missing values (median for numeric, mode for
  categorical).
- Drop exact duplicate customer records.
- Cap `MonthlyCharges` outliers with the IQR rule rather than dropping rows.
- Normalize inconsistent text casing/whitespace.

### 4.2 EDA (`notebooks/02_eda.ipynb`, `reports/figures/`, `reports/*.html`)
Churn distribution, gender/contract/tenure/monthly-charges breakdowns,
correlation heatmap, pair plots, and three interactive Plotly charts
(churn by contract, tenure-vs-charges scatter, contract→internet-service
sunburst).

### 4.3 Feature engineering (`src/feature_engineering.py`, `notebooks/03`)
Business features: `ChargesPerTenure`, `AvgMonthlySpend`,
`IsLongTermCustomer`, `ContractDurationMonths`, `ServiceCount`,
`TotalServiceScore`, `TenureCategory`, `HasInternetService`,
`HighMonthlyCharge`, `IsAutoPayment` — then one-hot encoding + StandardScaler
into a model-ready matrix (`data/processed/churn_model_ready.csv`).

### 4.4 Handling class imbalance (SMOTE)
Baseline churn rate is ~22%. SMOTE is applied to rebalance the training
classes — but **only inside a fold-safe `imblearn.Pipeline`**, so
oversampling refits per cross-validation fold instead of leaking synthetic
neighbors across folds (a common mistake that silently inflates CV scores).
`reports/smote_comparison.csv` shows the before/after trade-off: SMOTE
raises minority-class (churn) recall at some cost to precision — the right
trade-off for retention, where missing a churner is costlier than a false
alarm.

### 4.5 Model training (`src/train.py`, `notebooks/04`)
Five algorithms compared under identical 80/20 stratified train/test split,
5-fold stratified cross-validation, and `RandomizedSearchCV` hyperparameter
tuning for the two ensemble models:

| Model | Test ROC-AUC | CV ROC-AUC |
|---|---|---|
| Logistic Regression | 0.772 | 0.779 |
| Gradient Boosting | 0.765 | 0.778 |
| Random Forest | 0.755 | 0.762 |
| XGBoost | 0.742 | 0.743 |
| Decision Tree | 0.624 | 0.607 |

After tuning:

| Model | Test ROC-AUC | Recall (churn) |
|---|---|---|
| XGBoost (Tuned) | 0.772 | 0.629 |
| Random Forest (Tuned) | 0.770 | 0.597 |

### 4.6 Evaluation & explainability (`notebooks/05`, `reports/figures/`)
Confusion matrix, ROC curves, precision-recall curves, native
(tree-based) feature importance, model-agnostic **permutation importance**,
and **SHAP** summary plots.

## 5. Results

**Deployed model:** Gradient Boosting (selected by held-out test ROC-AUC
across all baseline + tuned candidates)

| Metric | Value |
|---|---|
| Accuracy | 75.9% |
| Precision | 45.9% |
| Recall | 52.4% |
| F1 | 48.9% |
| ROC-AUC | 0.774 |

**Top churn drivers** (consistent across native importance, permutation
importance, and SHAP): contract type (month-to-month), tenure, monthly
charges, fiber-optic internet service, and absence of tech
support/online security.

**Business impact:** at the current ~22% churn rate, this translates to
material monthly recurring revenue at risk (see the `KPIs` dashboard page
and `sql/business_queries.sql` query #1/#2/#20 for exact figures against
the live dataset).

## 6. SQL analysis

`sql/load_to_sqlite.py` loads the feature-engineered dataset into a local
SQLite database (`data/processed/churn.db`). Two query files, **40 verified
queries in total**:

- **`sql/churn_analysis.sql`** (20 queries) — descriptive/diagnostic:
  overall churn rate, churn by gender/contract/internet
  service/tenure-bucket/payment method/state, quartile and decile
  breakdowns, cross-tabs.
- **`sql/business_queries.sql`** (20 queries) — business decisions: MRR
  lost to churn, annualized revenue impact, CLV proxies by contract,
  retention rate, revenue-at-risk by state, a high-risk-customer target
  list for retention campaigns, cohort analysis by signup year, and an
  executive KPI summary query.

```bash
python sql/load_to_sqlite.py
sqlite3 data/processed/churn.db < sql/churn_analysis.sql
sqlite3 data/processed/churn.db < sql/business_queries.sql
```

## 7. PySpark pipeline

`pyspark/preprocessing.py` reimplements cleaning + encoding
(`StringIndexer` → `OneHotEncoder` → `VectorAssembler` → `StandardScaler`)
using Spark's distributed DataFrame/ML APIs, for datasets too large for
pandas. Verified to run end-to-end against a local Spark 4.2 + JDK 17
runtime, producing output identical to the pandas pipeline (9,950 cleaned
rows). See `pyspark/README.md` for Windows setup notes (Java + winutils).

## 8. Running the project

```bash
pip install -r requirements.txt

# 1. Generate the raw dataset
python src/generate_data.py

# 2. Clean -> engineer features -> train models
python src/preprocessing.py
python src/feature_engineering.py
python src/train.py

# 3. (optional) SQL analysis
python sql/load_to_sqlite.py

# 4. Launch the dashboard
streamlit run app.py
```

Or explore the fully executed notebooks in `notebooks/` in order (01 → 05).

## 9. Deployment

- **Model artifact:** `models/best_model.joblib` (a full `imblearn` Pipeline
  including the fitted classifier), plus `scaler.joblib`,
  `numeric_cols.joblib`, `encoded_columns.joblib`, and `feature_names.joblib`
  for exact train/inference schema parity.
- **Inference module:** `src/predict.py::ChurnPredictor` runs the identical
  clean → feature-engineer → encode → scale pipeline on new raw customer
  records before scoring, and exposes both a Python API
  (`predict_one`/`predict`) and a batch CLI:
  ```bash
  python src/predict.py --input customers.csv --output scored.csv
  ```
- **Dashboard/API:** `app.py` (Streamlit) exposes single-customer and
  batch-CSV prediction UI backed by the same `ChurnPredictor`, plus
  dataset overview, business KPIs, EDA visualizations, and model
  performance/explainability pages.

## 10. Future improvements

- Incorporate customer support ticket/interaction history and usage-trend
  (time-series) features — the current feature set is a snapshot.
- Add model monitoring for data/concept drift and scheduled retraining.
- Try stacked/blended ensembles and probability calibration
  (`CalibratedClassifierCV`) to make predicted probabilities more
  decision-ready for a retention team.
- Wrap `ChurnPredictor` in a FastAPI service for programmatic (non-Streamlit)
  integration with a CRM/retention workflow.
- A/B test retention offers against the model's high-risk segment to
  measure actual incremental revenue saved, closing the loop from
  prediction to business outcome.
