# How to Run This Project

## 0. Prerequisites
- Python 3.10+
- (Optional, only for the PySpark pipeline) Java JDK 11/17

## 1. Install dependencies
```bash
cd customer-churn-prediction
pip install -r requirements.txt
```

## 2. Generate the dataset
```bash
python src/generate_data.py
```
→ creates `data/raw/telco_customer_churn.csv` (10,000 rows)

## 3. Run the ML pipeline
```bash
python src/preprocessing.py        # cleans data -> data/processed/churn_cleaned.csv
python src/feature_engineering.py  # engineers features -> data/processed/churn_features.csv, churn_model_ready.csv
python src/train.py                # trains 5 models, tunes, evaluates -> models/best_model.joblib, reports/
```

## 4. (Optional) SQL analysis
```bash
python sql/load_to_sqlite.py
sqlite3 data/processed/churn.db < sql/churn_analysis.sql
sqlite3 data/processed/churn.db < sql/business_queries.sql
```

## 5. (Optional) PySpark pipeline
```bash
# needs JAVA_HOME set; on Windows also needs winutils.exe (see pyspark/README.md)
cd pyspark
python preprocessing.py --input ../data/raw/telco_customer_churn.csv --output ../data/processed/spark_churn_processed.parquet
cd ..
```

## 6. Launch the dashboard
```bash
streamlit run app.py
```
Opens at `http://localhost:8501` — Overview, KPIs, Visualizations, Model
Performance, and Predict Churn (single customer form + batch CSV upload).

## 7. (Optional) Batch-score customers via CLI
```bash
python src/predict.py --input path/to/customers.csv --output scored.csv
```

## 8. (Optional) Explore the notebooks
Open `notebooks/01_data_cleaning.ipynb` → `05_model_evaluation.ipynb` in
Jupyter/VS Code, in order. All 5 are already executed with saved outputs,
so you can just read them — or re-run to reproduce.

---

**Fastest path (steps 2, 3, 6 only):**
```bash
pip install -r requirements.txt
python src/generate_data.py && python src/preprocessing.py && python src/feature_engineering.py && python src/train.py
streamlit run app.py
```
