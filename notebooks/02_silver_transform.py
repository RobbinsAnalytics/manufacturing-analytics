# Cascadia Manufacturing Analytics
# Notebook: 02_silver_transform.py
# Layer: Silver (cleanse + enrich) + Gold (KPI marts)
# Runtime: Microsoft Fabric Spark pool (PySpark)

from pyspark.sql import functions as F
from pyspark.sql.types import (
    IntegerType, FloatType, DateType, TimestampType, StringType
)

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def write_silver(df, name):
    df.write.format("delta").mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(f"silver_{name}")
    print(f"silver_{name}: {df.count():,} rows")


def write_gold(df, name):
    df.write.format("delta").mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(f"gold_{name}")
    print(f"gold_{name}: {df.count():,} rows")


def drop_null_keys(df, cols, name):
    """Quarantine rows where any key column is null."""
    filt = F.lit(False)
    for c in cols:
        filt = filt | F.col(c).isNull()
    bad = df.filter(filt)
    if bad.count() > 0:
        print(f"  quarantined {bad.count():,} rows from {name}")
    return df.filter(~filt)


# ─────────────────────────────────────────────
# SILVER — DIMENSIONS
# ─────────────────────────────────────────────

# dim_customer
df = spark.table("dim_customer")
df = drop_null_keys(df, ["customer_id"], "dim_customer")
df = df.withColumn("customer_id", F.col("customer_id").cast(IntegerType()))
write_silver(df, "dim_customer")

# dim_date
df = spark.table("dim_date")
df = drop_null_keys(df, ["date_id"], "dim_date")
df = df.withColumn("date_id", F.col("date_id").cast(IntegerType())) \
       .withColumn("full_date", F.col("full_date").cast(DateType()))
write_silver(df, "dim_date")

# dim_defect_code
df = spark.table("dim_defect_code")
df = drop_null_keys(df, ["defect_code_id"], "dim_defect_code")
write_silver(df, "dim_defect_code")

# dim_downtime_reason
df = spark.table("dim_downtime_reason")
df = drop_null_keys(df, ["downtime_reason_id"], "dim_downtime_reason")
write_silver(df, "dim_downtime_reason")

# dim_line
df = spark.table("dim_line")
df = drop_null_keys(df, ["line_id"], "dim_line")
write_silver(df, "dim_line")

# dim_product
df = spark.table("dim_product")
df = drop_null_keys(df, ["product_id"], "dim_product")
write_silver(df, "dim_product")

# dim_shift
df = spark.table("dim_shift")
df = drop_null_keys(df, ["shift_id"], "dim_shift")
write_silver(df, "dim_shift")

# dim_station
df = spark.table("dim_station")
df = drop_null_keys(df, ["station_id"], "dim_station")
df = df.withColumn("ideal_cycle_time_s", F.col("ideal_cycle_time_s").cast(FloatType()))
write_silver(df, "dim_station")

# ─────────────────────────────────────────────
# SILVER — FACTS
# ─────────────────────────────────────────────

# fact_production_event (enriched with date + station)
df = spark.table("fact_production_event")
df = drop_null_keys(df, ["production_event_id", "station_id", "date_id"], "fact_production_event")
df = df.withColumn("units_started", F.col("units_started").cast(IntegerType())) \
       .withColumn("units_first_pass", F.col("units_first_pass").cast(IntegerType())) \
       .withColumn("units_produced", F.col("units_produced").cast(IntegerType())) \
       .withColumn("actual_cycle_time_s", F.col("actual_cycle_time_s").cast(FloatType())) \
       .withColumn("run_time_min", F.col("run_time_min").cast(FloatType()))

# Enrich: join dim_date for year/quarter/month
dim_date = spark.table("silver_dim_date").select("date_id", "year", "quarter", "month", "full_date")
df = df.join(dim_date, on="date_id", how="left")

# Enrich: join dim_station for ideal_cycle_time_s
dim_station = spark.table("silver_dim_station").select("station_id", "ideal_cycle_time_s")
df = df.join(dim_station, on="station_id", how="left")

write_silver(df, "fact_production_event")

# fact_downtime_event
df = spark.table("fact_downtime_event")
df = drop_null_keys(df, ["downtime_event_id", "station_id", "date_id"], "fact_downtime_event")
df = df.withColumnRenamed("reason_code", "downtime_reason_code") \
       .withColumn("duration_min", F.col("duration_min").cast(FloatType())) \
       .withColumn("event_start", F.col("event_start").cast(TimestampType())) \
       .withColumn("event_end", F.col("event_end").cast(TimestampType()))
write_silver(df, "fact_downtime_event")

# fact_quality_qn
df = spark.table("fact_quality_qn")
df = drop_null_keys(df, ["qn_id", "station_id", "date_id"], "fact_quality_qn")
df = df.withColumnRenamed("defect_code", "qn_defect_code") \
       .withColumn("units_affected", F.col("units_affected").cast(IntegerType()))
write_silver(df, "fact_quality_qn")

# fact_order_fulfillment
df = spark.table("fact_order_fulfillment")
df = drop_null_keys(df, ["order_id", "customer_id", "date_id"], "fact_order_fulfillment")
df = df.withColumn("on_time", F.col("on_time").cast(IntegerType())) \
       .withColumn("in_full", F.col("in_full").cast(IntegerType())) \
       .withColumn("otif", F.col("otif").cast(IntegerType()))
write_silver(df, "fact_order_fulfillment")

print("\nSilver layer complete.")

# ─────────────────────────────────────────────
# GOLD — KPI MARTS
# ─────────────────────────────────────────────

SCHEDULED_MIN = 1440  # minutes per day (24h)

# gold_fpy_by_station_date
# FPY = units_first_pass / units_started
prod = spark.table("silver_fact_production_event")
fpy = prod.groupBy("station_id", "full_date").agg(
    F.sum("units_started").alias("units_started"),
    F.sum("units_first_pass").alias("units_first_pass"),
    F.sum("units_produced").alias("units_produced"),
    F.avg("actual_cycle_time_s").alias("avg_actual_cycle_time_s"),
    F.avg("ideal_cycle_time_s").alias("avg_ideal_cycle_time_s"),
    F.sum("run_time_min").alias("total_run_time_min"),
).withColumn(
    "fpy_rate",
    F.round(F.col("units_first_pass") / F.col("units_started"), 4)
)
write_gold(fpy, "fpy_by_station_date")

# gold_oee_by_line_date
# Availability = (SCHEDULED_MIN - downtime_min) / SCHEDULED_MIN
# Performance  = (ideal_cycle_time_s * units_produced) / (run_time_min * 60)
# Quality      = units_first_pass / units_started
# OEE          = Availability * Performance * Quality

downtime = spark.table("silver_fact_downtime_event")
downtime_by_line_date = downtime.join(
    spark.table("silver_dim_station").select("station_id", "line_id"),
    on="station_id", how="left"
).groupBy("line_id", "date_id").agg(
    F.sum("duration_min").alias("total_downtime_min")
)

oee_base = prod.join(
    spark.table("silver_dim_station").select("station_id", "line_id"),
    on="station_id", how="left"
).groupBy("line_id", "date_id").agg(
    F.sum("units_started").alias("units_started"),
    F.sum("units_first_pass").alias("units_first_pass"),
    F.sum("units_produced").alias("units_produced"),
    F.avg("ideal_cycle_time_s").alias("ideal_cycle_time_s"),
    F.sum("run_time_min").alias("run_time_min"),
)

oee = oee_base.join(downtime_by_line_date, on=["line_id", "date_id"], how="left") \
    .fillna(0, subset=["total_downtime_min"]) \
    .withColumn("availability", F.round(
        (F.lit(SCHEDULED_MIN) - F.col("total_downtime_min")) / F.lit(SCHEDULED_MIN), 4)) \
    .withColumn("performance_rate", F.round(
        (F.col("ideal_cycle_time_s") * F.col("units_produced")) / (F.col("run_time_min") * 60), 4)) \
    .withColumn("quality_rate", F.round(
        F.col("units_first_pass") / F.col("units_started"), 4)) \
    .withColumn("oee", F.round(
        F.col("availability") * F.col("performance_rate") * F.col("quality_rate"), 4))

write_gold(oee, "oee_by_line_date")

# gold_otif_by_customer_period
orders = spark.table("silver_fact_order_fulfillment")
dim_date = spark.table("silver_dim_date").select("date_id", "year", "month")
otif = orders.join(dim_date, on="date_id", how="left") \
    .groupBy("customer_id", "year", "month").agg(
        F.count("order_id").alias("total_orders"),
        F.sum("otif").alias("otif_orders"),
    ).withColumn("otif_rate", F.round(F.col("otif_orders") / F.col("total_orders"), 4))
write_gold(otif, "otif_by_customer_period")

# gold_downtime_by_reason_date
downtime_gold = spark.table("silver_fact_downtime_event")
dim_date = spark.table("silver_dim_date").select("date_id", "full_date")
dtr = downtime_gold.join(dim_date, on="date_id", how="left") \
    .groupBy("downtime_reason_code", "full_date").agg(
        F.count("downtime_event_id").alias("event_count"),
        F.sum("duration_min").alias("total_duration_min"),
        F.avg("duration_min").alias("avg_duration_min"),
    )
write_gold(dtr, "downtime_by_reason_date")

print("\nGold layer complete.")
