"""
PySpark preprocessing pipeline for the Telco Customer Churn dataset.

Demonstrates the same cleaning/encoding logic as `src/preprocessing.py` and
`src/feature_engineering.py`, implemented with Spark's distributed
DataFrame API and ML `Pipeline` so it can scale to much larger datasets
than fit comfortably in pandas.

Steps:
    1. Read the raw CSV with an explicit schema.
    2. Handle missing values (median imputation for numeric, mode for
       categorical, blank-string coercion for TotalCharges).
    3. StringIndexer on every categorical column.
    4. OneHotEncoder on the indexed categorical columns.
    5. VectorAssembler to combine numeric + one-hot columns into a single
       feature vector.
    6. StandardScaler on the assembled feature vector.
    7. Write the processed DataFrame to Parquet (partition-friendly format).

Requires a local Spark + Java runtime, e.g.:
    pip install pyspark
    # JAVA_HOME must point at a JDK 11/17 install

Run:
    spark-submit pyspark/preprocessing.py \
        --input ../data/raw/telco_customer_churn.csv \
        --output ../data/processed/spark_churn_processed.parquet
"""

import argparse

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import (
    DoubleType, IntegerType, StringType, StructField, StructType,
)
from pyspark.ml import Pipeline
from pyspark.ml.feature import (
    Imputer, OneHotEncoder, StandardScaler, StringIndexer, VectorAssembler,
)

RAW_SCHEMA = StructType([
    StructField("customerID", StringType(), True),
    StructField("gender", StringType(), True),
    StructField("SeniorCitizen", IntegerType(), True),
    StructField("Partner", StringType(), True),
    StructField("Dependents", StringType(), True),
    StructField("tenure", DoubleType(), True),
    StructField("PhoneService", StringType(), True),
    StructField("MultipleLines", StringType(), True),
    StructField("InternetService", StringType(), True),
    StructField("OnlineSecurity", StringType(), True),
    StructField("OnlineBackup", StringType(), True),
    StructField("DeviceProtection", StringType(), True),
    StructField("TechSupport", StringType(), True),
    StructField("StreamingTV", StringType(), True),
    StructField("StreamingMovies", StringType(), True),
    StructField("Contract", StringType(), True),
    StructField("PaperlessBilling", StringType(), True),
    StructField("PaymentMethod", StringType(), True),
    StructField("MonthlyCharges", DoubleType(), True),
    StructField("TotalCharges", StringType(), True),   # raw text; coerced below
    StructField("State", StringType(), True),
    StructField("SignupDate", StringType(), True),
    StructField("Churn", StringType(), True),
])

NUMERIC_COLS = ["tenure", "MonthlyCharges", "TotalCharges"]
CATEGORICAL_COLS = [
    "gender", "SeniorCitizen", "Partner", "Dependents", "PhoneService",
    "MultipleLines", "InternetService", "OnlineSecurity", "OnlineBackup",
    "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies",
    "Contract", "PaperlessBilling", "PaymentMethod", "State",
]


def get_spark_session(app_name="ChurnPreprocessing"):
    return (
        SparkSession.builder
        .appName(app_name)
        .config("spark.sql.shuffle.partitions", "8")
        .getOrCreate()
    )


def read_raw_data(spark, path):
    df = spark.read.csv(path, header=True, schema=RAW_SCHEMA)
    return df


def clean_missing_values(df):
    """Coerce TotalCharges blanks to null, normalize text columns, dedupe,
    then median/mode-impute."""
    df = df.withColumn(
        "TotalCharges",
        F.when(F.trim(F.col("TotalCharges")) == "", None)
         .otherwise(F.col("TotalCharges").cast(DoubleType())),
    )

    # Raw feed has inconsistent whitespace/casing in a few text columns
    # (e.g. " Yes " or "male"); normalize before any downstream filtering.
    df = df.withColumn("Churn", F.initcap(F.trim(F.col("Churn"))))
    df = df.withColumn("gender", F.initcap(F.trim(F.col("gender"))))

    df = df.dropDuplicates(["customerID"])

    # New customers (tenure == 0) legitimately have TotalCharges == 0.
    df = df.withColumn(
        "TotalCharges",
        F.when(F.col("TotalCharges").isNull() & (F.col("tenure") == 0), F.lit(0.0))
         .otherwise(F.col("TotalCharges")),
    )

    imputer = Imputer(
        strategy="median",
        inputCols=NUMERIC_COLS,
        outputCols=[f"{c}_imputed" for c in NUMERIC_COLS],
    )
    df = imputer.fit(df).transform(df)
    for c in NUMERIC_COLS:
        df = df.drop(c).withColumnRenamed(f"{c}_imputed", c)

    # Mode-impute categorical nulls.
    for c in CATEGORICAL_COLS:
        mode_row = (
            df.filter(F.col(c).isNotNull())
              .groupBy(c).count()
              .orderBy(F.desc("count"))
              .first()
        )
        if mode_row is not None:
            df = df.fillna({c: mode_row[c]})

    return df


def treat_outliers(df, col="MonthlyCharges"):
    """Cap outliers to the IQR fence rather than dropping rows."""
    q1, q3 = df.approxQuantile(col, [0.25, 0.75], 0.01)
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return df.withColumn(
        col,
        F.when(F.col(col) < lower, lower)
         .when(F.col(col) > upper, upper)
         .otherwise(F.col(col)),
    )


def build_feature_pipeline():
    """StringIndexer -> OneHotEncoder -> VectorAssembler -> StandardScaler."""
    indexers = [
        StringIndexer(inputCol=c, outputCol=f"{c}_idx", handleInvalid="keep")
        for c in CATEGORICAL_COLS
    ]
    encoder = OneHotEncoder(
        inputCols=[f"{c}_idx" for c in CATEGORICAL_COLS],
        outputCols=[f"{c}_ohe" for c in CATEGORICAL_COLS],
    )
    assembler = VectorAssembler(
        inputCols=NUMERIC_COLS + [f"{c}_ohe" for c in CATEGORICAL_COLS],
        outputCol="features_raw",
    )
    scaler = StandardScaler(
        inputCol="features_raw", outputCol="features", withMean=True, withStd=True
    )
    label_indexer = StringIndexer(inputCol="Churn", outputCol="label", handleInvalid="keep")

    return Pipeline(stages=indexers + [encoder, assembler, scaler, label_indexer])


def run(input_path, output_path):
    spark = get_spark_session()
    try:
        df = read_raw_data(spark, input_path)
        print(f"Raw row count: {df.count()}")

        df = clean_missing_values(df)
        df = treat_outliers(df)
        df = df.filter(F.col("Churn").isin("Yes", "No"))
        print(f"Cleaned row count: {df.count()}")

        pipeline = build_feature_pipeline()
        model = pipeline.fit(df)
        processed_df = model.transform(df)

        processed_df.select(
            "customerID", "features", "label", "Churn", "tenure", "MonthlyCharges", "State"
        ).write.mode("overwrite").parquet(output_path)

        print(f"Saved processed data -> {output_path}")
        processed_df.groupBy("Churn").count().show()
    finally:
        spark.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PySpark churn preprocessing pipeline.")
    parser.add_argument("--input", default="../data/raw/telco_customer_churn.csv")
    parser.add_argument("--output", default="../data/processed/spark_churn_processed.parquet")
    args = parser.parse_args()
    run(args.input, args.output)
