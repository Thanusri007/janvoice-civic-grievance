$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $Root "backend\.venv\Scripts\python.exe"
$PidFile = Join-Path $Root "data\janvoice.pids.json"

if (-not (Test-Path $VenvPython)) {
    Write-Error "Backend virtual environment not found. Run .\scripts\setup.ps1 first."
    exit 1
}

# Check port conflicts
foreach ($port in @(8000, 3000)) {
    $inUse = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($inUse) {
        Write-Error "Port $port is already in use. Stop the existing process or run .\scripts\stop.ps1."
        exit 1
    }
}

New-Item -ItemType Directory -Force -Path (Join-Path $Root "data") | Out-Null

Write-Host "[INFO] Starting JanVoice FastAPI backend on http://127.0.0.1:8000 ..."
$backendProc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory (Join-Path $Root "backend") `
    -PassThru -WindowStyle Minimized

Write-Host "[INFO] Starting JanVoice Next.js frontend on http://localhost:3000 ..."
$frontendProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory (Join-Path $Root "frontend") `
    -PassThru -WindowStyle Minimized

@{
    backend_pid = $backendProc.Id
    frontend_pid = $frontendProc.Id
} | ConvertTo-Json | Set-Content $PidFile

Write-Host "`n=== JanVoice is running! ===" -ForegroundColor Green
Write-Host "Frontend: http://localhost:3000"
Write-Host "Backend:  http://127.0.0.1:8000/health"
Write-Host "Run .\scripts\stop.ps1 to stop JanVoice."
