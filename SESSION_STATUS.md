# Session Status — Portfolio Project
*Newest entry first. Next session: read this file to resume.*

## 2026-06-11 — Session 2: Phase 1 SQL complete — all data in SQL Server ✓
**Phase: 1 DONE — ready for Phase 2 (git push + Fabric trial)**

Done this session:
- `C:\Projects\manufacturing-analytics` repo initialized (git init, .gitignore).
- Generator script copied into `generator/`.
- CascadiaMES database created on localhost SQL Server 2025.
- Full DDL: 7 dims + dim_date (1,096 rows, 2024–2026) + 4 fact tables + cmapss schema.
- BULK INSERT load: all 29 monthly files × 4 fact types. Totals: 5,927,483 production events, 6,490 downtime events, 40,729 QNs, 2,540 orders.
- C-MAPSS extracted from nested zip, loaded via Python/pyodbc: 265,256 cycle rows, 707 RUL records (FD001–FD004 train+test).
- `date_key` added post-load as computed persisted INT (YYYYMMDD) with non-clustered index on all 4 fact tables.
- Row-count validation: 14/14 tables OK.
- Docs: explainer 02_source_sql_layer.md written; Interview_Talking_Points.md Layer 1 section added.

Key lessons / watch-outs for future sessions:
- `FORMAT='CSV'` BULK INSERT fails with persisted computed columns (IColumnsInfo error); fix = load first, add computed cols after (11b_add_date_keys.sql pattern).
- `fact_production_event.event_id` is per-month sequential (resets to 1 each file) → table is a heap (no PK); other three fact natural keys are globally sequential.
- sqlcmd with `-i` file flag works only via PowerShell, not Git Bash on this machine.
- pyodbc installed: `pip install pyodbc` (pyodbc 5.3.0, ODBC Driver 18 for SQL Server).

**Next session tasks (Phase 2 — Fabric):**
1. **Git push** to GitHub (RobbinsAnalytics) — first commit of the repo.
2. **Start Fabric trial** — do NOT cancel; 60-day clock starts on activation.
3. **Install On-Premises Data Gateway** (standard mode) on this machine.
4. Configure gateway data source for CascadiaMES (localhost, Windows auth).
5. Create Fabric workspace "Cascadia Analytics".
6. Phase 2 Lakehouse + ingestion pipeline (Bronze → Silver → Gold medallion layers).

**HANDOFF TO CLAUDE CODE — next session prompt suggestion:**
"Read C:\Users\Ajayr\OneDrive\Claude Projects\Portfolio Project\docs\SESSION_STATUS.md. Phase 2: push repo to GitHub (RobbinsAnalytics/manufacturing-analytics), start Fabric trial, install On-Premises Data Gateway, and begin the medallion lakehouse build (Bronze/Silver/Gold). SQL Server source is localhost CascadiaMES (Windows auth). Continue free-tier only."

Division of labor reminder: Cowork = browser Fabric/portal steps (trial activation, workspace creation, gateway UI). Claude Code = local scripts, git operations, any config files.

---

## 2026-06-11 — Session 2: Phase 1 complete, repo public, Fabric trial blocked
**Phase: 2 (Fabric) — blocked on trial capacity; retry pending**

Done:
- Phase 1 COMPLETE (via Claude Code): CascadiaMES DB on localhost — 5.93M production events, 4 facts, 7 dims + dim_date, cmapss schema (265K cycles, 707 RUL). Full build ~2 min via scripts/run_phase1.ps1. Row counts validated.
- Repo public: github.com/RobbinsAnalytics/manufacturing-analytics (master branch). README: disclosure, NASA citation, KPI definitions, MIT. Data excluded via .gitignore.
- Fabric: trial capacity START BLOCKED — "unable to start trial," HTTP 200 policy refusal (new-tenant guard; tenant home region US Central per cluster URI). The "59 days left" banner = Power BI individual trial, NOT capacity. Workspace "Cascadia Manufacturing Analytics" created (Pro mode for now). Tenant setting "Users can create Fabric items" = enabled.
- MFA set up on org account (Authenticator). Claude Code permissions: "Bash"/"PowerShell" allow-all rules in .claude/settings.local.json (effective next session).

Open items:
1. Retry trial: Account manager → Start trial (waited 1hr; retry next morning). If still blocked → PLAN B: Azure F2 PAYG capacity on $200 credit, pause when idle (~$0 in credit window; flag any real cost). Assign workspace to F2.
2. Gateway install pending: aka.ms/gateway, standard mode, org account, name thinkcentre-gw, save recovery key.
3. Optional repo tweaks: move story spoilers from README to docs/ground_truth.md; rename master→main.
4. Phase 4 reminder logged: harvest screenshots + import-mode PBIX snapshot ~week 7 before trial/capacity teardown.

Next session: resolve capacity (retry or F2) → gateway → Dataflow Gen2/pipeline → bronze lakehouse. Claude Code can pre-build silver/gold notebook code in repo meanwhile.
**Phase: 1 — data done; next is SQL build (recommended in Claude Code)**

Done since last entry:
- All installs complete: SQL Server 2025 Enterprise Developer (instance MSSQLSERVER, v17.0.1000.7, Windows auth, connect as `localhost` + "Trust Server Certificate" checked), SSMS 22.7 (core only), Power BI Desktop, Python 3.14.6 + numpy, Git, VS Code + Claude Code extension, GitHub account **RobbinsAnalytics**.
- Full-scale MES generation complete: `C:\PortfolioData\mes` (~5.8M events, 29 months, dims/ + facts/ CSVs). Generator deterministic seed=42; rerun-safe (overwrites).
- C-MAPSS downloaded + verified: `Portfolio Project\data\cmapss\` (nested zip; inner CMAPSSData.zip has FD001–FD004 train/test/RUL, 26 cols: unit, cycle, 3 op settings, 21 sensors).

**HANDOFF TO CLAUDE CODE — next session prompt suggestion:**
"Read C:\Users\Ajayr\OneDrive\Claude Projects\Portfolio Project\docs\SESSION_STATUS.md. Create repo at C:\Projects\manufacturing-analytics (NOT in OneDrive). Build Phase 1: SQL Server DDL (database CascadiaMES: dims + facts matching the CSV headers in C:\PortfolioData\mes, plus dim_date; star-schema-ready), BULK INSERT load scripts, C-MAPSS schema + load (extract zip from Portfolio Project\data\cmapss), row-count validation. Copy generator script into repo. Write explainer 02 (source SQL layer) to Portfolio Project\docs\explainers and append the Layer 1 section to Interview_Talking_Points.md. Free tier only; SQL Server is localhost Windows auth, TrustServerCertificate=yes."

Division of labor reminder: Cowork = browser-guided Fabric/portal work, docs, PBI coaching. Claude Code = local SQL/Git/code execution.

## 2026-06-10 — Session 1: Tenant setup + Phase 1 generator
**Phase: 1 (local source system) — in progress**

Done:
- Tenant: Azure free account created (card on file, $0 — verification only). Own Entra tenant `ajayrobbinshotmail.onmicrosoft.com` exists. Org user `aaron@ajayrobbinshotmail.onmicrosoft.com` created with Global Admin + Fabric Administrator. Fabric initialized. **Trial NOT started (deliberate — start after Phase 1 data is loaded).** M365 Dev Program ruled out (now requires VS subscription).
- Edge profile "Robbins Analytics" set up for the org user ("No, this app only" on device-registration prompt). Personal profile for everything else.
- Project structure created in Portfolio Project folder (data/, sql/, generator/, fabric/, docs/, portfolio_site/).
- MES generator built + validated at small scale: `generator/generate_mes_data.py`. Story confirmed in output: L2 FPY 95.5→90.2, L2-ST02 cycle 58→69s, UP-220 OTIF 92→69% while control lines/products stay flat. Deterministic, seed=42.
- Docs started: explainers/01_data_generation.md, Interview_Talking_Points.md (Layer 0 section).

Aaron's open to-dos:
1. Install: SQL Server 2022 Dev, SSMS, Power BI Desktop, Git, VS Code, **Python 3.12+** (added — needed to run the generator locally; check "Add python.exe to PATH" in installer).
2. Download C-MAPSS: NASA PCoE Data Set Repository → "Turbofan Engine Degradation Simulation" zip → save into `data/cmapss/`. Fallback: Kaggle "NASA CMAPSS" dataset (same files).
3. GitHub account if not already.

Next session:
- Aaron runs generator full-scale locally: `python generate_mes_data.py --outdir C:\PortfolioData\mes` (NOT into OneDrive — ~0.5GB of CSVs; expect 10–20 min).
- Claude: SQL Server DDL (star-schema-ready operational DB) + BULK INSERT load scripts + dim_date; C-MAPSS load script; explainer 02.
- Then: Git repo init, GitHub push; then start Fabric trial (task #10) and Phase 2.

Watch-outs:
- Fabric trial: never click Cancel trial (non-restartable). 60-day clock starts only on activation.
- OneDrive: keep bulk CSV output OUT of synced folders.
