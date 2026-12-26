param(
  [string]$RunId,
  [string]$JobsJson,
  [string]$JobLog,
  [string]$SummaryOut,
  [string]$ExtractOut
)
$j = Get-Content -Raw -Encoding UTF8 $JobsJson | ConvertFrom-Json
$jobs = $j.jobs
$success = @($jobs | Where-Object { $_.conclusion -eq 'success' }).Count
$failed = @($jobs | Where-Object { $_.conclusion -ne 'success' }).Count
$lines = @()
$lines += "run=$RunId total_jobs=$($jobs.Count) success=$success non_success=$failed"
foreach ($job in $jobs) {
  $lines += ("job_id={0} conclusion={1} name={2}" -f $job.id, $job.conclusion, $job.name)
}
Set-Content -Path $SummaryOut -Value $lines -Encoding UTF8

$raw = Get-Content -Encoding UTF8 $JobLog
$extract = @()
foreach ($line in $raw) {
  if ($line -match 'PostGIS geography spatial-index benchmark' -and
      $line -match 'dataset=|reference_backend=|postgis_geography_backend=|postgis_geography_available=|postgis_geography_expected=|parity=ok|availability_criterion=ok|criterion=ok' -and
      $line -notmatch 'grep|postgis-geography-benchmark\.txt') {
    $extract += $line
  }
}
Set-Content -Path $ExtractOut -Value $extract -Encoding UTF8
Write-Output ($lines[0])
Write-Output ("extract_lines=" + $extract.Count)