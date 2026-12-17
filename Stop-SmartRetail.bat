@echo off
cd /d "%~dp0"
echo Stopping SmartRetail (python manage.py runserver)...
for /f "tokens=2" %%a in ('tasklist /fi "imagename eq python.exe" /fo list ^| findstr /i "PID:"') do (
  for /f "tokens=*" %%c in ('wmic process where "ProcessId=%%a" get CommandLine /value 2^>nul ^| findstr /i "manage.py runserver"') do (
    echo Stopping PID %%a
    taskkill /PID %%a /F >nul 2>nul
  )
)
echo Done.
pause