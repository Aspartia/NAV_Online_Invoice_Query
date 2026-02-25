# run.ps1
# Usage (from anywhere):
#   .\run.ps1
#   .\run.ps1 -DateFrom 2025-01-01 -DateTo 2025-10-26 -OutDir "~\Nav_Online_Invoice_Query\docs" -OpenFile -LogLevel DEBUG

param(
  [string]$DateFrom = "2025-01-01",
  [string]$DateTo   = "2025-10-26",
  [int]$MaxPagesPerSlice = 100,
  [string]$OutDir   = "docs",
  [switch]$OpenFile,
  [ValidateSet("DEBUG","INFO","WARNING","ERROR")]
  [string]$LogLevel = "INFO",
  [double]$SleepSeconds = 6.0
)

# Always run from the script's directory (repo root)
Set-Location -Path $PSScriptRoot
$env:PYTHONPATH = "$PSScriptRoot\src"

python -m nav_invoice_exporter.cli `
  --date-from $DateFrom `
  --date-to $DateTo `
  --max-pages-per-slice $MaxPagesPerSlice `
  --out-dir $OutDir `
  --log-level $LogLevel `
  --sleep-seconds $SleepSeconds `
  $(if ($OpenFile) { "--open-file" } else { "" })