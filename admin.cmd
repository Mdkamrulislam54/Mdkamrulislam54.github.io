@echo off
cd /d "%~dp0"
echo Starting the portfolio admin panel...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8787 ^| findstr LISTENING') do (
  echo Closing a previous admin panel on port 8787...
  taskkill /F /PID %%a >nul 2>&1
)
python agent\admin.py
pause
