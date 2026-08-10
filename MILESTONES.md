# Project Milestones — Manufacturing Analytics Portfolio
*Feeds the portfolio site's "build journey" deck (Phase 4). One line per milestone, newest last.*

| Date | Milestone | Notes for deck |
|------|-----------|----------------|
| 2026-06-10 | Project kickoff: architecture defined | SQL Server → Fabric medallion lakehouse → Direct Lake semantic model → Power BI; DP-600-aligned |
| 2026-06-10 | Free Microsoft tenant provisioned | Own Entra tenant + org admin user from a personal account; Fabric initialized, 60-day trial held in reserve |
| 2026-06-10 | Full local toolchain installed | SQL Server 2025 Enterprise Dev, SSMS 22, Power BI Desktop, Python 3.14, Git, VS Code + Claude Code |
| 2026-06-10 | Synthetic MES dataset generated (~5.8M events) | 3-line device factory, 29 months, deterministic; engineered root-cause story: station degradation → FPY → OTIF |
| 2026-06-10 | Real NASA C-MAPSS dataset staged | Run-to-failure turbofan sensor data (FD001–FD004) for Weibull/survival reliability analytics |

| 2026-06-10 | Phase 1 complete: operational SQL database built + loaded | CascadiaMES: 5.9M production events, 4 fact tables, 8 dims, dim_date, C-MAPSS schema (265K sensor rows); BULK INSERT full load in ~20s; built via Claude Code with human review |

| 2026-06-11 | Public GitHub repo live | github.com/RobbinsAnalytics/manufacturing-analytics — full disclosure README, NASA citation, MIT license, reproducible build (run_phase1.ps1) |
| 2026-06-11 | Fabric trial blocked on new tenant → fallback designed | Hit Microsoft's trial guard (HTTP 200 policy refusal); retry window + Azure F2 pay-as-you-go contingency with pause-based cost control |

<!-- Next expected: SQL Server operational DB built + loaded · GitHub repo public · Fabric trial started · Bronze/silver/gold lakehouse · Semantic model · First report page · Publish-to-web · Portfolio site live -->
