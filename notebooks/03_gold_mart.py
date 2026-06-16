"""
Gold Layer — Analytical Marts
==============================
Reads Silver Delta tables and produces four analytical mart tables:

  oee_by_line_shift_date
    OEE = Availability × Performance × Quality, aggregated per line/shift/date.
    - Availability  = (480 − total_downtime_min) / 480     [assuming 8-hr shift]
    - Performance   = (ideal_cycle_time_s × units_run) / (actual_cycle_time_s × units_run)
                    = ideal_cycle_time_s / mean_actual_cycle_time_s
    - Quality       = first_pass_units / total_units_started
    OEE component values are clamped to [0, 1] to absorb data noise.

  fpy_by_line_station_date
    First Pass Yield per production line, station, and date.
    FPY = units with pass_flag=TRUE and is_rework=FALSE on FIRST occurrence
          / distinct serial_numbers started at that station.
    Rework rows (is_rework=TRUE) are excluded from both numerator and denominator
    so that FPY counts first-time-through only.

  otif_by_customer_period
    On-Time In-Full order performance aggregated by customer and calendar month.
    OTIF rate = COUNT(otif_flag=TRUE) / COUNT(*).
    Also surfaces fill_rate = SUM(shipped_qty) / SUM(order_qty).

  cmapss_rul_mart
    Joins engine_cycles (Silver) with engine_rul (Silver) to produce a per-engine
    per-cycle RUL estimate table suitable for predictive-maintenance visualisation.
    - For train split: RUL at cycle c = max_cycle_for_unit − c
    - For test split: RUL at final cycle = rul_cycles from engine_rul; earlier
      cycles are extrapolated as rul_cycles + (max_cycle − c).
    Selected high-signal sensors (2, 3, 4, 7, 8, 9, 11, 12, 13, 14, 15, 17, 20, 21)
    are included based on standard C-MAPSS literature.

Fill in the two constants below before running.
"""

# ── Connection constants (fill in before running) ────────────────────────────
JDBC_CONNECTION_STRING = (
    "jdbc:sqlserver://<gateway-server>;databaseName=CascadiaMES;"
    "integratedSecurity=true;trustServerCertificate=true"
)
LAKEHOUSE_PATH = "abfss://<workspace>@onelake.dfs.fabric.microsoft.com/<lakehouse>.Lakehouse/Tables"
# ─────────────────────────────────────────────────────────────────────────────

from pyspark.sql import SparkSession, DataFrame, Window
from pyspark.sql import functions as F

spark = SparkSession.builder.getOrCreate()

SILVER = f"{LAKEHOUSE_PATH}/Silver"
GOLD   = f"{LAKEHOUSE_PATH}/Gold"

SHIFT_MINUTES = 480  # 8-hour shift in minutes


def read_silver(name: str) -> DataFrame:
    return spark.read.format("delta").load(f"{SILVER}/{name}")


def write_gold(df: DataFrame, name: str) -> None:
    path = f"{GOLD}/{name}"
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(path)
    print(f"[gold] {name}: {df.count():,} rows → {path}")


# ── Load Silver tables ───────────────────────────────────────────────────────

fpe = read_silver("fact_production_event")
fde = read_silver("fact_downtime_event")
fof = read_silver("fact_order_fulfillment")
fqn = read_silver("fact_quality_qn")      # noqa: F841  (available for extension)
dim_line    = read_silver("dim_line")
dim_station = read_silver("dim_station")
dim_shift   = read_silver("dim_shift")
dim_customer = read_silver("dim_customer")
ec = read_silver("cmapss__engine_cycles")
er = read_silver("cmapss__engine_rul")


# ── oee_by_line_shift_date ───────────────────────────────────────────────────

# Availability: total downtime per line/shift/date
downtime_agg = (
    fde.groupBy("line_id", "shift_id", "date_key", "event_date")
    .agg(F.sum("duration_min").alias("total_downtime_min"))
)

# Performance + Quality: aggregate production events
prod_agg = (
    fpe.groupBy("line_id", "shift_id", "date_key", "event_date")
    .agg(
        F.count("*").alias("units_run"),
        F.avg("cycle_time_s").alias("mean_actual_cycle_time_s"),
        F.avg("ideal_cycle_time_s").alias("ideal_cycle_time_s"),
        F.sum(F.when(F.col("pass_flag") & ~F.col("is_rework"), 1).otherwise(0)).alias("first_pass_units"),
        F.countDistinct("serial_number").alias("distinct_units_started"),
    )
)

oee = (
    prod_agg
    .join(downtime_agg, ["line_id", "shift_id", "date_key", "event_date"], "left")
    .withColumn("total_downtime_min", F.coalesce(F.col("total_downtime_min"), F.lit(0.0)))
    .withColumn("availability", F.least(F.lit(1.0), (F.lit(SHIFT_MINUTES) - F.col("total_downtime_min")) / F.lit(SHIFT_MINUTES)))
    .withColumn("availability", F.greatest(F.lit(0.0), F.col("availability")))
    .withColumn(
        "performance",
        F.when(
            F.col("mean_actual_cycle_time_s") > 0,
            F.least(F.lit(1.0), F.col("ideal_cycle_time_s") / F.col("mean_actual_cycle_time_s"))
        ).otherwise(F.lit(0.0))
    )
    .withColumn(
        "quality",
        F.when(
            F.col("distinct_units_started") > 0,
            F.col("first_pass_units") / F.col("distinct_units_started")
        ).otherwise(F.lit(0.0))
    )
    .withColumn("oee", F.col("availability") * F.col("performance") * F.col("quality"))
    .join(F.broadcast(dim_line.select("line_id", "line_code", "line_name")), "line_id", "left")
    .join(F.broadcast(dim_shift.select("shift_id", "shift_name")), "shift_id", "left")
    .select(
        "date_key", "event_date", "line_id", "line_code", "line_name",
        "shift_id", "shift_name",
        "units_run", "distinct_units_started", "first_pass_units",
        "total_downtime_min", "mean_actual_cycle_time_s", "ideal_cycle_time_s",
        "availability", "performance", "quality", "oee",
    )
    .orderBy("event_date", "line_id", "shift_id")
)

write_gold(oee, "oee_by_line_shift_date")


# ── fpy_by_line_station_date ─────────────────────────────────────────────────

# First-pass rows: not rework, pass or fail (either way they count as first attempt)
# FPY = those that passed on first attempt / all first-attempt units
first_pass_only = fpe.filter(~F.col("is_rework"))

fpy = (
    first_pass_only
    .groupBy("line_id", "station_id", "date_key", "event_date")
    .agg(
        F.countDistinct("serial_number").alias("units_started"),
        F.sum(F.when(F.col("pass_flag"), 1).otherwise(0)).alias("units_passed_first"),
    )
    .withColumn(
        "fpy",
        F.when(F.col("units_started") > 0, F.col("units_passed_first") / F.col("units_started"))
        .otherwise(F.lit(0.0))
    )
    .join(F.broadcast(dim_line.select("line_id", "line_code", "line_name")), "line_id", "left")
    .join(
        F.broadcast(dim_station.select("station_id", "station_code", "station_name", "station_seq")),
        "station_id", "left"
    )
    .select(
        "date_key", "event_date", "line_id", "line_code", "line_name",
        "station_id", "station_code", "station_name", "station_seq",
        "units_started", "units_passed_first", "fpy",
    )
    .orderBy("event_date", "line_id", "station_seq")
)

write_gold(fpy, "fpy_by_line_station_date")


# ── otif_by_customer_period ──────────────────────────────────────────────────

otif = (
    fof
    .withColumn("year",  F.year("order_date"))
    .withColumn("month", F.month("order_date"))
    .groupBy("customer_id", "year", "month")
    .agg(
        F.count("*").alias("total_orders"),
        F.sum(F.when(F.col("otif_flag"), 1).otherwise(0)).alias("otif_orders"),
        F.sum("order_qty").alias("total_order_qty"),
        F.sum("shipped_qty").alias("total_shipped_qty"),
    )
    .withColumn("otif_rate",   F.col("otif_orders") / F.col("total_orders"))
    .withColumn("fill_rate",   F.col("total_shipped_qty") / F.col("total_order_qty"))
    .join(
        F.broadcast(dim_customer.select("customer_id", "customer_name", "customer_type", "region")),
        "customer_id", "left"
    )
    .select(
        "year", "month", "customer_id", "customer_name", "customer_type", "region",
        "total_orders", "otif_orders", "otif_rate",
        "total_order_qty", "total_shipped_qty", "fill_rate",
    )
    .orderBy("year", "month", "customer_id")
)

write_gold(otif, "otif_by_customer_period")


# ── cmapss_rul_mart ──────────────────────────────────────────────────────────

HIGH_SIGNAL_SENSORS = [2, 3, 4, 7, 8, 9, 11, 12, 13, 14, 15, 17, 20, 21]

# Max cycle per unit/dataset/split (needed to compute RUL for train set)
w_unit = Window.partitionBy("dataset_id", "split", "unit_id")
ec_with_max = ec.withColumn("max_cycle", F.max("cycle").over(w_unit))

# Join true RUL (test split final-cycle RUL from engine_rul)
ec_joined = ec_with_max.join(
    er.withColumnRenamed("rul_cycles", "true_rul_at_eol"),
    ["dataset_id", "unit_id"],
    "left",
)

rul_mart = (
    ec_joined
    .withColumn(
        "estimated_rul",
        F.when(
            F.col("split") == "train",
            (F.col("max_cycle") - F.col("cycle")).cast("int")
        ).otherwise(
            # test: shift true RUL by remaining cycles
            (F.col("true_rul_at_eol") + (F.col("max_cycle") - F.col("cycle"))).cast("int")
        )
    )
    .select(
        "dataset_id", "split", "unit_id", "cycle", "max_cycle", "estimated_rul",
        "op_setting_1", "op_setting_2", "op_setting_3",
        *[f"sensor_{i}" for i in HIGH_SIGNAL_SENSORS],
    )
    .orderBy("dataset_id", "split", "unit_id", "cycle")
)

write_gold(rul_mart, "cmapss_rul_mart")


print("\nGold mart build complete.")
