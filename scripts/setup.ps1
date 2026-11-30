$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Assert-LastExitCode {
    param([string]$StepName)
    if ($LASTEXITCODE -ne 0) {
        Write-Host "`n[ERROR] Setup failed during: $StepName (exit code $LASTEXITCODE)" -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

Write-Host "=== JanVoice Setup (100% Local, Zero Paid APIs) ===" -ForegroundColor Cyan

# 1. Check Python
$pyVersion = python --version 2>&1
Assert-LastExitCode "Python check"
Write-Host "[OK] $pyVersion"

# 2. Check Node.js & npm
$nodeVersion = node --version 2>&1
Assert-LastExitCode "Node.js check"
$npmVersion = npm --version 2>&1
Assert-LastExitCode "npm check"
Write-Host "[OK] Node $nodeVersion, npm $npmVersion"

# 3. Create Python virtual environment
$VenvDir = Join-Path $Root "backend\.venv"
if (-not (Test-Path $VenvDir)) {
    Write-Host "[INFO] Creating Python virtual environment..."
    python -m venv $VenvDir
    Assert-LastExitCode "Create Python virtual environment"
}

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "[ERROR] Virtual environment Python not found at $VenvPython" -ForegroundColor Red
    exit 1
}

# 4. Install pinned backend dependencies (use python -m pip to avoid Windows pip.exe lock)
Write-Host "[INFO] Upgrading pip in virtual environment..."
& $VenvPython -m pip install --upgrade pip
Assert-LastExitCode "Upgrade pip"

Write-Host "[INFO] Installing backend dependencies..."
& $VenvPython -m pip install -r (Join-Path $Root "backend\requirements.txt")
Assert-LastExitCode "Install backend dependencies"

# 5. Install frontend dependencies
Write-Host "[INFO] Installing frontend dependencies..."
Push-Location (Join-Path $Root "frontend")
npm install
$npmExit = $LASTEXITCODE
Pop-Location
if ($npmExit -ne 0) {
    Write-Host "`n[ERROR] Setup failed during: Install frontend dependencies (exit code $npmExit)" -ForegroundColor Red
    exit $npmExit
}

# 6. Download local Whisper model once using the virtual environment Python
Write-Host "[INFO] Checking/downloading local Whisper model using $VenvPython..."
& $VenvPython (Join-Path $Root "scripts\download_model.py")
Assert-LastExitCode "Download local Whisper model"

Write-Host "`n=== Setup Complete! Run .\scripts\start.ps1 to start JanVoice ===" -ForegroundColor Green
