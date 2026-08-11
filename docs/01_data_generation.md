# Explainer 01 — Synthetic MES Data Generation

## What this is
A Python script (`generator/generate_mes_data.py`) that creates the factory's "operational data" — about 7M production events, plus quality nonconformances (QNs), downtime events, and order fulfillment records for a fictional 3-line medical device plant (Cascadia Medical Devices), spanning Jan 2024 – May 2026.

## Why it's here
A portfolio project needs data that behaves like real manufacturing data: shift patterns, seasonality, defect Paretos that aren't uniform, and KPIs that interact (a slow station drags FPY, which drags OTIF). Public datasets with all of that don't exist — real MES data is proprietary. So the MES layer is synthetic-but-principled, and it's paired with real NASA C-MAPSS sensor data for the reliability analysis. The generator is deterministic (fixed seed): anyone cloning the repo reproduces the exact dataset, which makes the whole pipeline verifiable.

## The embedded story
Starting Aug 2025, station L2-ST02 (SMT Placement 2) degrades over ~8 months: cycle time +22%, placement/solder defects ×5, unplanned equipment downtime ×2.6. Effect chain: Line 2 FPY 96%→90%, UP-220 OTIF 92%→~70%. A second, smaller pattern: Line 3 changeover downtime spikes every Q4. Neither is labeled anywhere — the dashboard has to reveal them.

## What I'd say in an interview
**30,000 ft:** "I generated a statistically realistic MES dataset — millions of unit-level station events with seasonality, shifts, and an engineered degradation story — because real MES data is proprietary. I disclose that openly; the NASA turbofan data alongside it is real. The point was to prove the pipeline and the analytics, and synthetic data with known ground truth actually makes validation stronger: I know what the dashboard *should* find."

**One level deeper:** "Each unit gets a serial number and flows through six stations per line. Cycle times are normally distributed around station ideals; failures generate QN records with weighted defect codes and rework or scrap dispositions, so FPY is computed honestly — first-pass at every station — rather than stored as a number. Downtime is Poisson-arrival with lognormal durations and reason codes. OEE's three factors each have an independent data source: availability from downtime events, performance from cycle vs. ideal, quality from first-pass results. That separation is what makes the KPI layer defensible."
