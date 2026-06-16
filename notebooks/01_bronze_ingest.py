"""
Bronze Layer — Raw Ingest from CascadiaMES SQL Server
======================================================
Reads all 14 tables from the CascadiaMES SQL Server database via JDBC and writes
each one as a Delta table to the Bronze layer of the Fabric Lakehouse. No
transformations are applied — Bronze is an exact landing of the source.

Tables ingested:
  dbo schema (12): dim_line, dim_station, dim_product, dim_defect_code,
                   dim_downtime_reason, dim_customer, dim_shift, dim_date,
                   fact_production_event, fact_downtime_event,
                   fact_quality_qn, fact_order_fulfillment
  cmapss schema (2): engine_cycles, engine_rul

Prerequisites (Fabric environment):
  - On-Premises Data Gateway configured for localhost SQL Server (Windows auth)
  - Gateway data source named in the JDBC connection string below
  - Lakehouse created and attached to this notebook

Fill in the two constants below before running.
"""

# ── Connection constants (fill in before running) ────────────────────────────
JDBC_CONNECTION_STRING = (
    "jdbc:sqlserver://<gateway-server>;databaseName=CascadiaMES;"
    "integratedSecurity=true;trustServerCertificate=true"
)
LAKEHOUSE_PATH = "abfss://<workspace>@onelake.dfs.fabric.microsoft.com/<lakehouse>.Lakehouse/Tables/Bronze"
# ─────────────────────────────────────────────────────────────────────────────

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

# All source tables: (schema, table)
TABLES = [
    ("dbo", "dim_line"),
    ("dbo", "dim_station"),
    ("dbo", "dim_product"),
    ("dbo", "dim_defect_code"),
    ("dbo", "dim_downtime_reason"),
    ("dbo", "dim_customer"),
    ("dbo", "dim_shift"),
    ("dbo", "dim_date"),
    ("dbo", "fact_production_event"),
    ("dbo", "fact_downtime_event"),
    ("dbo", "fact_quality_qn"),
    ("dbo", "fact_order_fulfillment"),
    ("cmapss", "engine_cycles"),
    ("cmapss", "engine_rul"),
]


def ingest_table(schema: str, table: str) -> None:
    """Read one SQL Server table via JDBC and overwrite its Bronze Delta table."""
    full_source = f"{schema}.{table}"
    delta_path = f"{LAKEHOUSE_PATH}/{schema}__{table}"

    df = (
        spark.read.format("jdbc")
        .option("url", JDBC_CONNECTION_STRING)
        .option("dbtable", full_source)
        .option("driver", "com.microsoft.sqlserver.jdbc.SQLServerDriver")
        # Partition fact_production_event on date_key for parallel reads
        .option("partitionColumn", "date_key" if table.startswith("fact_") else None)
        .option("lowerBound", "20240101" if table.startswith("fact_") else None)
        .option("upperBound", "20261231" if table.startswith("fact_") else None)
        .option("numPartitions", "8" if table.startswith("fact_") else "1")
        .load()
    )

    row_count = df.count()

    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(delta_path)
    )

    print(f"[bronze] {full_source}: {row_count:,} rows → {delta_path}")


for schema, table in TABLES:
    ingest_table(schema, table)

print("\nBronze ingest complete.")
