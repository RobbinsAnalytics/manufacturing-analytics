# Explainer 02 — Source SQL Layer (CascadiaMES)

## What this is
A SQL Server database (`CascadiaMES`) that is the operational source system for the analytics pipeline. It holds the full synthetic MES dataset plus NASA C-MAPSS sensor data, loaded from CSV files into a star-schema-ready relational model. This is Layer 1 of the portfolio stack — everything downstream (Fabric lakehouse, semantic model, Power BI) pulls from here.

## Schema overview

**MES layer** (`dbo` schema, 7 dims + 4 facts + dim_date):

| Table | Rows | Notes |
|---|---|---|
| `dim_line` | 3 | L1/L2/L3 |
| `dim_station` | 18 | 6 stations × 3 lines |
| `dim_product` | 3 | PM-4000, UP-220, VM-310 |
| `dim_defect_code` | 8 | Weighted defect taxonomy |
| `dim_downtime_reason` | 9 | Planned vs. unplanned reasons |
| `dim_customer` | 8 | 4 regions, 3 customer types |
| `dim_shift` | 3 | Day/Swing/Night |
| `dim_date` | 1,096 | 2024-01-01 → 2026-12-31, pre-built with year/quarter/week/weekend flags |
| `fact_production_event` | ~5.9M | One row per unit×station pass (including rework passes) |
| `fact_downtime_event` | ~6,500 | One row per downtime occurrence, with duration |
| `fact_quality_qn` | ~41K | One row per quality nonconformance, with disposition |
| `fact_order_fulfillment` | ~2,540 | One row per customer order |

**C-MAPSS layer** (`cmapss` schema):

| Table | Rows | Notes |
|---|---|---|
| `cmapss.engine_cycles` | 265,256 | FD001–FD004 train+test; 26 columns (unit, cycle, 3 op settings, 21 sensors) |
| `cmapss.engine_rul` | 707 | True RUL at end of each test series |

## Design decisions

**Star-schema-ready, not strict star schema.** Foreign keys are intentionally omitted on the fact tables for two reasons: BULK INSERT runs faster without FK validation, and FK integrity is enforced at the semantic model layer (Power BI/Fabric). The relational shape — int/varchar surrogate keys, dims with natural PKs, facts with FK columns — is star-schema-compatible. Any tool that auto-detects relationships will wire it up correctly.

**`date_key` as computed persisted column (added post-load).** Each fact table has a `date_key INT` column (format: YYYYMMDD) that is a persisted computed column derived from `event_date` or `order_date`. It was added after bulk loading because SQL Server BULK INSERT without a format file cannot skip computed columns during the load. The standard industry pattern — bulk load first, add derived columns after — is used here. A non-clustered index on `date_key` is included for star-schema join performance.

**Monthly partitioned CSV files → single table per fact type.** The source CSVs are partitioned by month (e.g., `fact_production_event_2024_01.csv`). The load script uses T-SQL dynamic SQL to iterate through months, loading all 29 months per table in a single script run. The files stay on disk at `C:\PortfolioData\mes\` (outside the repo) and the monthly structure makes surgical re-runs easy — re-drop and re-load a single month if needed.

**`fact_production_event` is a heap (no clustered PK).** The generator assigns `event_id` as a per-month sequence that resets to 1 each month, so there is no globally unique natural key. Rather than generate a separate surrogate, the table is a heap. Analytics queries on it use `event_date` and `line_id` for filtering, and the `date_key` non-clustered index handles that access pattern efficiently.

**C-MAPSS loaded via Python, not BULK INSERT.** The source files are space-delimited `.txt` with no header, nested inside two zips. Python (`pyodbc`) handles the extraction and parsing cleanly; trying to pre-process them into CSVs and use BULK INSERT added unnecessary steps.

**`dim_date` generated in-database.** A T-SQL WHILE loop populates dim_date for 2024–2026 at CREATE time. No external calendar file needed; re-running the DDL script regenerates it idempotently.

## What I'd say in an interview

**30,000 ft:** "The SQL Server layer is the operational source system in the pipeline. It's a star-schema-ready relational database: seven dimension tables, four fact tables, a date dimension, and a separate schema for the NASA C-MAPSS sensor data. The full 5.9 million MES events load in about 20 seconds via BULK INSERT. It's the boundary between the raw data files and the analytics pipeline — everything downstream reads from here."

**One level deeper:** "I hit one interesting design decision: I used computed persisted columns for the date surrogate key on the fact tables, but SQL Server BULK INSERT without a format file can't skip computed columns in the column count. The fix was the standard production pattern — bulk load into tables without the computed column, then ALTER TABLE to add it after. I added that as a separate post-load script step so the pattern is explicit and the reason is documented."

**On C-MAPSS:** "The turbofan data has a completely different structure — 26-column space-delimited text files, nested inside two zips, four dataset variants each with train/test/RUL components. I loaded that via Python and pyodbc rather than forcing it through BULK INSERT, and it lives in its own `cmapss` schema in the same database to keep the two analytical workloads — manufacturing KPI analytics and predictive maintenance — co-located at the source."
