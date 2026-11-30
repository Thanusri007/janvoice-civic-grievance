$Root = Split-Path -Parent $PSScriptRoot
$PidFile = Join-Path $Root "data\janvoice.pids.json"

if (-not (Test-Path $PidFile)) {
    Write-Host "[INFO] No JanVoice PID file found."
    exit 0
}

$pids = Get-Content $PidFile | ConvertFrom-Json
foreach ($p in @($pids.backend_pid, $pids.frontend_pid)) {
    if ($p) {
        Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
    }
}
Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
Write-Host "[OK] JanVoice processes stopped." -ForegroundColor Green
