"""
Silver Layer — Cleanse, Type-cast, and Enrich
==============================================
Reads each Bronze Delta table, applies type normalization and null handling,
joins dimension data for denormalisation, and conforms column naming across
all tables. Writes results to the Silver layer as Delta tables.

Design decisions:
  - Timestamps (event_start, event_end, downtime_start/end, qn_open/close_ts)
    are cast to TimestampType() in case JDBC reads them as strings.
  - date_key (INT YYYYMMDD) is kept as-is; full_date is joined from dim_date
    and surfaced as event_date_dt (DateType) for downstream aggregations.
  - Conformed column renaming: 'reason_code' → 'downtime_reason_code',
    'defect_code' → 'qn_defect_code' to avoid ambiguity after joins.
  - cmapss sensor columns are normalised to FLOAT (already float from SQL Server).
  - Rows with NULL on mandatory keys (line_id, station_id, date_key) are quarantined
    to a Silver/_quarantine/<table> path rather than silently dropped.

Fill in the two constants below before running.
"""

# ── Connection constants (fill in before running) ────────────────────────────
JDBC_CONNECTION_STRING = (
    "jdbc:sqlserver://<gateway-server>;databaseName=CascadiaMES;"
    "integratedSecurity=true;trustServerCertificate=true"
)
LAKEHOUSE_PATH = "abfss://<workspace>@onelake.dfs.fabric.microsoft.com/<lakehouse>.Lakehouse/Tables"
# ─────────────────────────────────────────────────────────────────────────────

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    TimestampType, DateType, IntegerType, FloatType, StringType
)

spark = SparkSession.builder.getOrCreate()

BRONZE = f"{LAKEHOUSE_PATH}/Bronze"
SILVER = f"{LAKEHOUSE_PATH}/Silver"


def read_bronze(schema: str, table: str) -> DataFrame:
    return spark.read.format("delta").load(f"{BRONZE}/{schema}__{table}")


def write_silver(df: DataFrame, name: str) -> None:
    path = f"{SILVER}/{name}"
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(path)
    print(f"[silver] {name}: {df.count():,} rows → {path}")


def quarantine_nulls(df: DataFrame, key_cols: list, name: str) -> DataFrame:
    """Splits df into clean rows and rows with NULLs on any key column."""
    null_filter = F.lit(False)
    for col in key_cols:
        null_filter = null_filter | F.col(col).isNull()

    bad = df.filter(null_filter)
    if bad.count() > 0:
        qpath = f"{SILVER}/_quarantine/{name}"
        bad.write.format("delta").mode("overwrite").save(qpath)
        print(f"[silver] quarantined {bad.count():,} rows from {name} → {qpath}")

    return df.filter(~null_filter)


# ── Dimensions ─────────────────────────────────────────────────────────────

dim_date = read_bronze("dbo", "dim_date").select(
    F.col("date_key"),
    F.col("full_date").cast(DateType()).alias("full_date"),
    F.col("year").cast(IntegerType()).alias("year"),
    F.col("quarter").cast(IntegerType()).alias("quarter"),
    F.col("month").cast(IntegerType()).alias("month"),
    F.col("month_name"),
    F.col("week_of_year").cast(IntegerType()).alias("week_of_year"),
    F.col("day_of_week").cast(IntegerType()).alias("day_of_week"),
    F.col("day_name"),
    F.col("is_weekend").cast("boolean").alias("is_weekend"),
    F.col("is_business_day").cast("boolean").alias("is_business_day"),
)
write_silver(dim_date, "dim_date")

dim_line = read_bronze("dbo", "dim_line")
write_silver(dim_line, "dim_line")

dim_station = read_bronze("dbo", "dim_station").select(
    F.col("station_id"),
    F.col("station_code"),
    F.col("station_name"),
    F.col("line_id"),
    F.col("station_seq").cast(IntegerType()).alias("station_seq"),
    F.col("ideal_cycle_time_s").cast(FloatType()).alias("ideal_cycle_time_s"),
)
write_silver(dim_station, "dim_station")

write_silver(read_bronze("dbo", "dim_product"), "dim_product")
write_silver(read_bronze("dbo", "dim_defect_code"), "dim_defect_code")
write_silver(read_bronze("dbo", "dim_downtime_reason"), "dim_downtime_reason")
write_silver(read_bronze("dbo", "dim_customer"), "dim_customer")
write_silver(read_bronze("dbo", "dim_shift"), "dim_shift")


# ── fact_production_event ────────────────────────────────────────────────────

fpe = read_bronze("dbo", "fact_production_event").select(
    F.col("event_id"),
    F.col("serial_number"),
    F.col("line_id").cast(IntegerType()),
    F.col("station_id").cast(IntegerType()),
    F.col("product_code"),
    F.col("shift_id").cast(IntegerType()),
    F.col("event_start").cast(TimestampType()),
    F.col("event_end").cast(TimestampType()),
    F.col("cycle_time_s").cast(FloatType()),
    F.col("pass_flag").cast("boolean"),
    F.col("is_rework").cast("boolean"),
    F.col("event_date").cast(DateType()),
    F.col("date_key").cast(IntegerType()),
)
fpe = quarantine_nulls(fpe, ["line_id", "station_id", "date_key"], "fact_production_event")
fpe = fpe.join(F.broadcast(dim_date.select("date_key", "year", "quarter", "month")), "date_key", "left")
fpe = fpe.join(F.broadcast(dim_station.select("station_id", "ideal_cycle_time_s")), "station_id", "left")
write_silver(fpe, "fact_production_event")


# ── fact_downtime_event ──────────────────────────────────────────────────────

fde = read_bronze("dbo", "fact_downtime_event").select(
    F.col("downtime_id").cast(IntegerType()),
    F.col("line_id").cast(IntegerType()),
    F.col("station_id").cast(IntegerType()),
    F.col("reason_code").alias("downtime_reason_code"),
    F.col("shift_id").cast(IntegerType()),
    F.col("downtime_start").cast(TimestampType()),
    F.col("downtime_end").cast(TimestampType()),
    F.col("duration_min").cast(FloatType()),
    F.col("event_date").cast(DateType()),
    F.col("date_key").cast(IntegerType()),
)
fde = quarantine_nulls(fde, ["line_id", "date_key"], "fact_downtime_event")
fde = fde.join(F.broadcast(dim_date.select("date_key", "year", "quarter", "month")), "date_key", "left")
write_silver(fde, "fact_downtime_event")


# ── fact_order_fulfillment ───────────────────────────────────────────────────

fof = read_bronze("dbo", "fact_order_fulfillment").select(
    F.col("order_id").cast(IntegerType()),
    F.col("customer_id").cast(IntegerType()),
    F.col("product_code"),
    F.col("order_date").cast(DateType()),
    F.col("order_qty").cast(IntegerType()),
    F.col("promised_date").cast(DateType()),
    F.col("actual_ship_date").cast(DateType()),
    F.col("shipped_qty").cast(IntegerType()),
    F.col("otif_flag").cast("boolean"),
    F.col("date_key").cast(IntegerType()),
)
fof = quarantine_nulls(fof, ["customer_id", "date_key"], "fact_order_fulfillment")
fof = fof.join(F.broadcast(dim_date.select("date_key", "year", "quarter", "month")), "date_key", "left")
write_silver(fof, "fact_order_fulfillment")


# ── fact_quality_qn ──────────────────────────────────────────────────────────

fqn = read_bronze("dbo", "fact_quality_qn").select(
    F.col("qn_id").cast(IntegerType()),
    F.col("serial_number"),
    F.col("line_id").cast(IntegerType()),
    F.col("station_id").cast(IntegerType()),
    F.col("defect_code").alias("qn_defect_code"),
    F.col("qn_open_ts").cast(TimestampType()),
    F.col("qn_close_ts").cast(TimestampType()),
    F.col("disposition"),
    F.col("event_date").cast(DateType()),
    F.col("date_key").cast(IntegerType()),
)
fqn = quarantine_nulls(fqn, ["line_id", "station_id", "date_key"], "fact_quality_qn")
fqn = fqn.join(F.broadcast(dim_date.select("date_key", "year", "quarter", "month")), "date_key", "left")
write_silver(fqn, "fact_quality_qn")


# ── cmapss.engine_cycles ─────────────────────────────────────────────────────

sensor_cols = [F.col(f"sensor_{i}").cast(FloatType()).alias(f"sensor_{i}") for i in range(1, 22)]
ec = read_bronze("cmapss", "engine_cycles").select(
    F.col("row_id"),
    F.col("dataset_id"),
    F.col("split"),
    F.col("unit_id").cast(IntegerType()),
    F.col("cycle").cast(IntegerType()),
    F.col("op_setting_1").cast(FloatType()),
    F.col("op_setting_2").cast(FloatType()),
    F.col("op_setting_3").cast(FloatType()),
    *sensor_cols,
)
write_silver(ec, "cmapss__engine_cycles")


# ── cmapss.engine_rul ────────────────────────────────────────────────────────

er = read_bronze("cmapss", "engine_rul").select(
    F.col("dataset_id"),
    F.col("unit_id").cast(IntegerType()),
    F.col("rul_cycles").cast(IntegerType()),
)
write_silver(er, "cmapss__engine_rul")


print("\nSilver transform complete.")
