# PySpark Pipeline

`preprocessing.py` reimplements the cleaning + feature-encoding pipeline from
`src/preprocessing.py` / `src/feature_engineering.py` using Spark's
distributed DataFrame and ML `Pipeline` APIs (StringIndexer → OneHotEncoder →
VectorAssembler → StandardScaler), so the same logic can scale past what fits
comfortably in pandas.

This has been verified to run end-to-end (produces 9,950 cleaned rows,
matching the pandas pipeline exactly) given a local Spark + Java runtime.

## Setup

```bash
pip install pyspark
```

You also need a JDK (11 or 17) on `JAVA_HOME`:

```bash
# Windows (winget)
winget install --id EclipseAdoptium.Temurin.17.JDK -e
```

**Windows only:** Spark's Hadoop filesystem layer needs `winutils.exe` +
`hadoop.dll` on `HADOOP_HOME`, or writes will fail with
`HADOOP_HOME and hadoop.home.dir are unset`:

```bash
mkdir -p /c/hadoop/bin
curl -L -o /c/hadoop/bin/winutils.exe https://github.com/cdarlint/winutils/raw/master/hadoop-3.3.6/bin/winutils.exe
curl -L -o /c/hadoop/bin/hadoop.dll   https://github.com/cdarlint/winutils/raw/master/hadoop-3.3.6/bin/hadoop.dll
export HADOOP_HOME=/c/hadoop
export PATH="$HADOOP_HOME/bin:$PATH"
```

## Run

```bash
cd pyspark
python preprocessing.py \
    --input ../data/raw/telco_customer_churn.csv \
    --output ../data/processed/spark_churn_processed.parquet
```
