# Cascadia Manufacturing Analytics
# Notebook: 03_gold_mart.py
# Layer: Gold — KPI marts
# Runtime: Microsoft Fabric Spark pool (PySpark)
#
# Note: Gold mart logic is also embedded at the end of 02_silver_transform.py
# This standalone script can be run independently to refresh Gold tables
# without re-running the full Silver transform.

from pyspark.sql import functions as F

SCHEDULED_MIN = 1440  # minutes per day (24h)


def write_gold(df, name):
    df.write.format("delta").mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(f"gold_{name}")
    print(f"gold_{name}: {df.count():,} rows")


# ─────────────────────────────────────────────
# gold_fpy_by_station_date
# FPY = units_first_pass / units_started
# ─────────────────────────────────────────────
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


# ─────────────────────────────────────────────
# gold_oee_by_line_date
# OEE = Availability × Performance × Quality
# Availability = (SCHEDULED_MIN - downtime_min) / SCHEDULED_MIN
# Performance  = (ideal_cycle_time_s × units_produced) / (run_time_min × 60)
# Quality      = units_first_pass / units_started
# ─────────────────────────────────────────────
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


# ─────────────────────────────────────────────
# gold_otif_by_customer_period
# OTIF rate = otif_orders / total_orders
# ─────────────────────────────────────────────
orders = spark.table("silver_fact_order_fulfillment")
dim_date = spark.table("silver_dim_date").select("date_id", "year", "month")

otif = orders.join(dim_date, on="date_id", how="left") \
    .groupBy("customer_id", "year", "month").agg(
        F.count("order_id").alias("total_orders"),
        F.sum("otif").alias("otif_orders"),
    ).withColumn("otif_rate", F.round(F.col("otif_orders") / F.col("total_orders"), 4))

write_gold(otif, "otif_by_customer_period")


# ─────────────────────────────────────────────
# gold_downtime_by_reason_date
# ─────────────────────────────────────────────
dim_date = spark.table("silver_dim_date").select("date_id", "full_date")

dtr = downtime.join(dim_date, on="date_id", how="left") \
    .groupBy("downtime_reason_code", "full_date").agg(
        F.count("downtime_event_id").alias("event_count"),
        F.sum("duration_min").alias("total_duration_min"),
        F.avg("duration_min").alias("avg_duration_min"),
    )

write_gold(dtr, "downtime_by_reason_date")

print("\nGold layer complete.")
