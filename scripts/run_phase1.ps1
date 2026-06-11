# run_phase1.ps1
# Executes the full Phase 1 SQL build + load pipeline.
# Run from the repo root:  .\scripts\run_phase1.ps1
# Prerequisites: sqlcmd on PATH, Python 3 with pyodbc, SQL Server running on localhost.

param(
    [string]$Server   = "localhost",
    [string]$SqlCmd   = "sqlcmd",
    [string]$Python   = "python"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Invoke-Sql {
    param([string]$File, [string]$Database = "CascadiaMES")
    Write-Host "  >> $File" -ForegroundColor Cyan
    & $SqlCmd -S $Server -d $Database -E -b -i $File
    if ($LASTEXITCODE -ne 0) { throw "sqlcmd failed on $File (exit $LASTEXITCODE)" }
}

$root = Split-Path $PSScriptRoot -Parent

Write-Host "`n=== Phase 1: CascadiaMES — build + load ===" -ForegroundColor Green

Write-Host "`n[1/5] Create database"
Invoke-Sql "$root\sql\01_create_database.sql" -Database "master"

Write-Host "`n[2/5] DDL — dims"
Invoke-Sql "$root\sql\02_ddl_dims.sql"

Write-Host "`n[3/5] DDL — facts"
Invoke-Sql "$root\sql\03_ddl_facts.sql"

Write-Host "`n[4/5] DDL — C-MAPSS schema"
Invoke-Sql "$root\sql\04_ddl_cmapss.sql"

Write-Host "`n[5a/5] Load dims"
Invoke-Sql "$root\sql\load\10_load_dims.sql"

Write-Host "`n[5b/5] Load facts (29 months x 4 tables — may take a few minutes)"
Invoke-Sql "$root\sql\load\11_load_facts.sql"

Write-Host "`n[5c/5] Load C-MAPSS via Python"
& $Python "$root\sql\load\12_load_cmapss.py"
if ($LASTEXITCODE -ne 0) { throw "C-MAPSS load failed" }

Write-Host "`n[6/6] Validate row counts"
Invoke-Sql "$root\sql\load\13_validate_rowcounts.sql"

Write-Host "`n=== Phase 1 complete ===" -ForegroundColor Green
