<#
Rebuild the Susenas analysis files (rawdata/susmar<year>*.parquet) from raw Susenas.

    powershell -ExecutionPolicy Bypass -File prep\run_prep.ps1
    powershell -ExecutionPolicy Bypass -File prep\run_prep.ps1 -Years 2025
    powershell -ExecutionPolicy Bypass -File prep\run_prep.ps1 -Susenas E:\susenas

Steps:
  1. Checks that every raw Susenas file listed in prep\years\<year>.do exists.
  2. Runs all requested years in ONE Stata launch, headless, with /e.
     (Never -b: on Windows that opens the Stata GUI with modal dialogs.)
     The Stata log is rawdata\_run.log.
  3. Converts the CSV exports to parquet (prep\to_parquet.py).

Then continue with the website build (see README):
  python build\precompute.py ; python build\verify_against_old.py ; python build\export_static.py

Machine-specific settings can also come from environment variables:
  SUSENAS_DIR  raw Susenas root   (default C:\data\susenas)
  STATA_EXE    Stata executable   (default C:\Program Files\Stata19\StataMP-64.exe)
#>
param(
    [string[]]$Years = @("2023", "2024", "2025"),
    [string]$Susenas = $(if ($env:SUSENAS_DIR) { $env:SUSENAS_DIR } else { "C:\data\susenas" }),
    [string]$Stata = $(if ($env:STATA_EXE) { $env:STATA_EXE } else { "C:\Program Files\Stata19\StataMP-64.exe" })
)
$ErrorActionPreference = "Stop"

$prep = $PSScriptRoot
$repo = Split-Path $prep -Parent
$out = Join-Path $repo "rawdata"
New-Item -ItemType Directory -Force $out | Out-Null

# 1. Check inputs before paying for a Stata launch.
if (-not (Test-Path $Stata)) { throw "Stata not found at '$Stata'. Pass -Stata <path> or set STATA_EXE." }
$missing = @()
foreach ($y in $Years) {
    $yf = Join-Path $prep "years\$y.do"
    if (-not (Test-Path $yf)) { throw "No settings file for $y : $yf (copy the previous year's and edit it)" }
    $refs = Select-String -Path $yf -Pattern '"\$SUSENAS/([^"]+)"' -AllMatches |
        ForEach-Object { $_.Matches } | ForEach-Object { $_.Groups[1].Value }
    foreach ($r in $refs) {
        $p = Join-Path $Susenas ($r -replace '/', '\')
        if (-not (Test-Path $p)) { $missing += "$y : $p" }
    }
    foreach ($lk in @("plmar$y", "provname$y", "kabname$y")) {
        $p = Join-Path $prep "lookup\$lk.dta"
        if (-not (Test-Path $p)) { $missing += "$y : $p" }
    }
}
if ($missing.Count -gt 0) {
    Write-Host "Missing input files:" -ForegroundColor Red
    $missing | ForEach-Object { Write-Host "  $_" }
    exit 1
}

# 2. One Stata launch for all years.
$fwd = { param($s) $s -replace '\\', '/' }
$runDo = Join-Path $out "_run.do"
$lines = @(
    "clear all",
    "set more off",
    "global SUSENAS `"$(& $fwd $Susenas)`"",
    "global PREP `"$(& $fwd $prep)`"",
    "global OUT `"$(& $fwd $out)`"",
    "foreach y in $($Years -join ' ') {",
    "    do `"`$PREP/iemonitor_prep.do`" ``y'",
    "}"
)
Set-Content -Path $runDo -Value $lines -Encoding ASCII
$log = Join-Path $out "_run.log"
if (Test-Path $log) { Remove-Item $log }

Write-Host "Running Stata for $($Years -join ', ') ... (log: $log)"
$proc = Start-Process -FilePath $Stata -ArgumentList "/e", "do", "`"$runDo`"" `
    -WorkingDirectory $out -Wait -PassThru -WindowStyle Hidden
if (-not (Test-Path $log)) { throw "Stata wrote no log (exit code $($proc.ExitCode))." }
$err = Select-String -Path $log -Pattern '^r\(\d+\);' | Select-Object -First 1
if ($err) {
    Write-Host "Stata stopped with an error, see $log line $($err.LineNumber):" -ForegroundColor Red
    Get-Content $log | Select-Object -Skip ([Math]::Max(0, $err.LineNumber - 15)) -First 16
    exit 1
}
Write-Host "Stata finished."

# 3. CSV -> parquet.
python (Join-Path $prep "to_parquet.py") --years $Years
if ($LASTEXITCODE -ne 0) { throw "to_parquet.py failed" }
Write-Host "Done. Next: python build\precompute.py, then verify_against_old.py and export_static.py"
