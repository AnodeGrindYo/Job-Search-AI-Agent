<# 
.SYNOPSIS
  Launch FastJobCrawler in continuous autopilot mode.

.DESCRIPTION
  This script bootstraps the database and launches the full 9-step autopilot pipeline:
    1. seed_discovery        – Find new source candidates from curated seeds
    2. source_expansion      – Expand the source registry  
    3. candidate_promotion   – Promote discovered candidates into registry
    4. crawl_openings        – Crawl registered sources, create job openings
    5. company_evidence_harvest – Harvest evidence for companies
    6. company_intelligence  – Build company intelligence snapshots
    7. motivation_letters    – Generate cover letters & emails via local LLM
    8. master_tracker_refresh – Rebuild master tracker projection (local)
    9. sheets_sync           – Sync master tracker to Google Sheets (if configured)

.PARAMETER SpreadsheetId
  Google Sheets spreadsheet ID for syncing the master tracker.
  If not provided, checks $env:FASTJOBCRAWLER_SPREADSHEET_ID.
  If neither is set, Sheets sync step is skipped.

.PARAMETER Once
  Run a single cycle then exit (no looping).

.PARAMETER SleepSeconds
  Seconds to wait between cycles (default: 300 = 5 min).

.PARAMETER MaxCycles
  Maximum number of cycles before stopping (default: unlimited).

.PARAMETER DryRun
  Preview the pipeline without persisting anything.

.EXAMPLE
  # Single cycle with Sheets sync:
  .\scripts\run_autopilot.ps1 -SpreadsheetId "1abc...xyz" -Once

.EXAMPLE
  # Continuous mode, 10 min between cycles:
  .\scripts\run_autopilot.ps1 -SleepSeconds 600

.EXAMPLE
  # Dry run to see what would happen:
  .\scripts\run_autopilot.ps1 -Once -DryRun
#>

param(
    [string]$SpreadsheetId,
    [switch]$Once,
    [int]$SleepSeconds = 60,
    [int]$MaxCycles = 0,
    [switch]$DryRun,
    [switch]$ContinueOnError,

    # Budget controls (0 = no limit)
    [int]$MaxSourcesExpand = 5,
    [int]$MaxCandidatePromotions = 10,
    [int]$MaxSourcesCrawl = 5,
    [int]$MaxCompaniesHarvest = 10,
    [int]$MaxCompaniesIntelligence = 10,
    [int]$MaxMotivationLetters = 5,
    [int]$PageLimit = 3,
    [int]$LinksPerPageLimit = 20,
    [double]$MinConfidence = 0.0
)

$ErrorActionPreference = "Stop"

# ------------------------------------------------------------------
# Resolve paths
# ------------------------------------------------------------------
$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "ERROR: Virtual environment not found at $VenvPython" -ForegroundColor Red
    Write-Host "Run:  python -m venv .venv && python dev.py install"
    exit 1
}

# ------------------------------------------------------------------
# Resolve spreadsheet ID
# ------------------------------------------------------------------
if (-not $SpreadsheetId) {
    $SpreadsheetId = $env:FASTJOBCRAWLER_SPREADSHEET_ID
}

if (-not $SpreadsheetId) {
    Write-Host "[WARN] No spreadsheet ID provided. Sheets sync will be skipped." -ForegroundColor Yellow
    Write-Host "       Set -SpreadsheetId or `$env:FASTJOBCRAWLER_SPREADSHEET_ID"
    Write-Host ""
}

# ------------------------------------------------------------------
# Bootstrap DB if needed
# ------------------------------------------------------------------
Write-Host "Bootstrapping database..." -ForegroundColor Cyan
& $VenvPython dev.py bootstrap
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: bootstrap failed" -ForegroundColor Red
    exit 1
}

# ------------------------------------------------------------------
# Build CLI arguments
# ------------------------------------------------------------------
$CliArgs = @("workflow", "autopilot")

if ($Once) { $CliArgs += "--once" }
if ($DryRun) { $CliArgs += "--dry-run" }
if ($ContinueOnError) { $CliArgs += "--continue-on-error" }

$CliArgs += "--sleep-seconds", $SleepSeconds

if ($MaxCycles -gt 0) { $CliArgs += "--max-cycles", $MaxCycles }

if ($SpreadsheetId) {
    $CliArgs += "--spreadsheet-id", $SpreadsheetId
}

# Budget controls
if ($MaxSourcesExpand -gt 0) { $CliArgs += "--max-sources-expand", $MaxSourcesExpand }
if ($MaxCandidatePromotions -gt 0) { $CliArgs += "--max-candidate-promotions", $MaxCandidatePromotions }
if ($MaxSourcesCrawl -gt 0) { $CliArgs += "--max-sources-crawl", $MaxSourcesCrawl }
if ($MaxCompaniesHarvest -gt 0) { $CliArgs += "--max-companies-harvest", $MaxCompaniesHarvest }
if ($MaxCompaniesIntelligence -gt 0) { $CliArgs += "--max-companies-intelligence", $MaxCompaniesIntelligence }
if ($MaxMotivationLetters -gt 0) { $CliArgs += "--max-motivation-letters", $MaxMotivationLetters }
if ($PageLimit -gt 0) { $CliArgs += "--page-limit", $PageLimit }
if ($LinksPerPageLimit -gt 0) { $CliArgs += "--links-per-page-limit", $LinksPerPageLimit }
if ($MinConfidence -gt 0) { $CliArgs += "--min-confidence", $MinConfidence }

# ------------------------------------------------------------------
# Launch autopilot
# ------------------------------------------------------------------
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Write-Host ""
Write-Host "=============================================" -ForegroundColor Green
Write-Host "  FastJobCrawler Autopilot" -ForegroundColor Green
Write-Host "  Started: $timestamp" -ForegroundColor Green
Write-Host "  Mode: $(if ($Once) {'single cycle'} else {'continuous loop'})" -ForegroundColor Green
if ($SpreadsheetId) {
    Write-Host "  Sheets: https://docs.google.com/spreadsheets/d/$SpreadsheetId" -ForegroundColor Green
} else {
    Write-Host "  Sheets: (disabled)" -ForegroundColor Yellow
}
Write-Host "  Sleep between cycles: ${SleepSeconds}s" -ForegroundColor Green
Write-Host "=============================================" -ForegroundColor Green
Write-Host ""
Write-Host "Running: fastjobcrawler $($CliArgs -join ' ')" -ForegroundColor DarkGray
Write-Host "Press Ctrl+C to stop gracefully." -ForegroundColor DarkGray
Write-Host ""

& $VenvPython -m app.cli.main $CliArgs

$exitCode = $LASTEXITCODE
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Write-Host ""
Write-Host "Autopilot finished at $timestamp (exit code: $exitCode)" -ForegroundColor Cyan
exit $exitCode
