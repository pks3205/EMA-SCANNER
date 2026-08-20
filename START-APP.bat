@echo off
cd /d "%~dp0"
echo EMA OI RADAR — Windows start
echo.

if not exist ".venv\Scripts\activate.bat" (
  echo Python venv nahi mila. Pehle PowerShell mein:
  echo   cd C:\Users\LENOVO\Downloads\MA-SCANNER
  echo   python -m venv .venv
  echo   .venv\Scripts\activate
  echo   pip install -r backend\requirements.txt
  pause
  exit /b 1
)

echo [1/2] Backend window khul rahi hai...
start "EMA RADAR API" cmd /k "cd /d "%~dp0" && call .venv\Scripts\activate.bat && cd backend && set PYTHONPATH=. && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

echo 8 second wait — backend load ho raha hai...
timeout /t 8 /nobreak >nul

echo [2/2] Frontend window khul rahi hai...
start "EMA RADAR UI" cmd /k "cd /d "%~dp0frontend" && npm.cmd run dev"

timeout /t 4 /nobreak >nul
start http://localhost:5173

echo.
echo Browser khulna chahiye: http://localhost:5173
echo DO windows khuli rakhna: EMA RADAR API  aur  EMA RADAR UI
pause
