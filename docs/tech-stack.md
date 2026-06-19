# Cascadia Manufacturing Analytics — Tech Stack

## Source layer — ThinkCentre-AI (local machine)

| Component | Details |
|---|---|
| SQL Server | 2022 (v17.0.1000.7), default instance, server name: `ThinkCentre-AI` |
| Database | `CascadiaMES` — 14 tables: 7 dims, 4 facts, 2 C-MAPSS tables |
| Data volume | 5.93M+ rows synthetic MES data + 265K NASA C-MAPSS engine sensor rows |
| Data generator | `generator/generate_mes_data.py` — 3 production lines, 18 stations, 29 months (Jan 2024 – May 2026) |

**Source tables:**
- `dim_customer`, `dim_date`, `dim_defect_code`, `dim_downtime_reason`, `dim_line`, `dim_product`, `dim_shift`, `dim_station`
- `fact_production_event` (5.93M rows), `fact_downtime_event` (6,500 rows), `fact_quality_qn` (41K rows), `fact_order_fulfillment`
- `engine_cycles` (265K rows — NASA C-MAPSS), `engine_rul` (707 rows — NASA C-MAPSS)

---

## Bridge layer

| Component | Details |
|---|---|
| On-premises data gateway | Name: `thinkcentre-gw`, version 3000.318.11, Central US |
| Function | Tunnels Microsoft Fabric cloud queries to local SQL Server over TLS — no inbound firewall rule required |
| Auth method | Basic (SQL Server auth), unencrypted local connection |

---

## Platform layer — Microsoft Fabric (Central US)

| Component | Details |
|---|---|
| Azure capacity | `cascadiafabric` — F2 SKU, Central US, resource group `rg-cascadia-analytics` |
| Workspace | Cascadia Manufacturing Analytics |
| Lakehouse | `cascadia_lakehouse` — all medallion tables stored as Delta Lake files in OneLake |
| Ingest | `bronze_full_load` Copy job — full load, 14 tables, 6.24M rows |
| Transform runtime | Managed Fabric Spark pool (PySpark) |

### Medallion architecture

#### Bronze
- Raw Delta copy of all 14 source tables
- Ingested via Fabric Copy job (full load / overwrite)
- 6.24M rows total
- Notebook: `notebooks/01_bronze_ingest.py`

#### Silver
- Type-cast, null-quarantined, column-standardized, enriched Delta tables
- 12 MES tables (C-MAPSS Silver pending)
- Key transforms: type casts, null quarantine, column renames (`reason_code → downtime_reason_code`, `defect_code → qn_defect_code`), date enrichment join, station ideal cycle time join
- Notebook: `notebooks/02_silver_transform.py`

#### Gold — KPI marts

| Table | Rows | Description |
|---|---|---|
| `gold_fpy_by_station_date` | 13,608 | First Pass Yield by station and date. FPY = units_first_pass / units_started |
| `gold_oee_by_line_date` | 2,268 | OEE (Availability × Performance × Quality) by line and date |
| `gold_otif_by_customer_period` | 232 | On-Time In-Full rate by customer, year, and month |
| `gold_downtime_by_reason_date` | 5,264 | Downtime event counts and durations by reason code and date |

- Notebook: `notebooks/03_gold_mart.py`

---

## BI layer (in progress)

| Component | Details |
|---|---|
| Semantic model | Direct Lake — reads Gold Delta files from OneLake directly, no import or scheduled refresh |
| Power BI report | Manufacturing Ops page + Predictive Maintenance page |
| Key DAX measures | FPY, OEE, OTIF, Takt; date intelligence: WTD / MTD / YTD / rolling 90-day |

**Manufacturing Ops page visuals (planned):**
- OEE waterfall (Availability → Performance → Quality → OEE)
- FPY trend line + station heatmap
- OTIF scorecards by customer / region
- Downtime Pareto by reason code

**Predictive Maintenance page visuals (planned):**
- C-MAPSS RUL curves by engine unit
- Sensor reading trends (pending C-MAPSS Silver/Gold completion)

---

## Version control

| Component | Details |
|---|---|
| Repository | [RobbinsAnalytics/manufacturing-analytics](https://github.com/RobbinsAnalytics/manufacturing-analytics) |
| Contents | SQL DDL, Python data generator, PySpark notebooks, validation scripts, architecture diagram |

---

## Key metrics being tracked

| KPI | Definition |
|---|---|
| FPY (First Pass Yield) | units passing QC first time / total units started |
| OEE | Availability × Performance × Quality |
| Availability | (Scheduled time − Downtime) / Scheduled time |
| Performance | (Ideal cycle time × Units produced) / Run time |
| Quality | Units first pass / Total units started |
| OTIF | Orders delivered on-time and in-full / Total orders |
| Takt time | Available production time / Customer demand rate |
| RUL | Remaining useful life of engine units (NASA C-MAPSS dataset) |
