@echo off
setlocal
cd /d "%~dp0"
if exist ".env" (
  findstr /I /C:"yourdomain.com" /C:"user:password@localhost:5432/smartretail" /C:"replace-with-a-long-random-secret-key" ".env" >nul
  if not errorlevel 1 (
    echo [SmartRetail] Placeholder production settings detected in .env. Repairing...
    powershell -ExecutionPolicy Bypass -File "setup.ps1"
    if errorlevel 1 (
      echo Setup failed.
      pause
      exit /b 1
    )
  )
)
if not exist ".venv\Scripts\python.exe" (
  echo [SmartRetail] Virtual environment not found. Running setup...
  powershell -ExecutionPolicy Bypass -File "setup.ps1"
  if errorlevel 1 (
    echo Setup failed.
    pause
    exit /b 1
  )
)
echo [SmartRetail] Starting server...
echo Open http://127.0.0.1:8000/ in your browser.
echo Login: elissa  (change password after first login)
echo.
start "" "http://127.0.0.1:8000/"
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000