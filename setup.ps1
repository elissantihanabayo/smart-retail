$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot
Write-Host '[SmartRetail] Setup starting...' -ForegroundColor Cyan
if (-not (Test-Path '.venv\Scripts\python.exe')) {
  Write-Host '[SmartRetail] Creating virtual environment...'
  py -m venv .venv
}
Write-Host '[SmartRetail] Installing dependencies...'
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path '.env')) {
  Copy-Item '.env.example' '.env'
  Write-Host '[SmartRetail] Created .env from .env.example. Please review it.'
} elseif (Select-String -Path '.env' -Pattern 'yourdomain\.com|user:password@localhost:5432/smartretail|replace-with-a-long-random-secret-key' -Quiet) {
  Write-Host '[SmartRetail] Existing .env contains placeholder production values. Replacing with local defaults...' -ForegroundColor Yellow
  Copy-Item '.env.example' '.env' -Force
}
Write-Host '[SmartRetail] Applying migrations...'
.\.venv\Scripts\python.exe manage.py migrate
Write-Host '[SmartRetail] Loading demo data (safe to re-run)...'
.\.venv\Scripts\python.exe manage.py seed_smartretail
Write-Host ''
Write-Host '[SmartRetail] Setup complete.' -ForegroundColor Green
Write-Host 'Run Start-SmartRetail.bat to launch the app.'
