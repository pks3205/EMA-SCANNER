@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\activate.bat" (
  echo [.venv missing] Pehle yeh chalao:
  echo   python -m venv .venv
  echo   .venv\Scripts\activate
  echo   pip install -r backend\requirements.txt
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
cd backend
set PYTHONPATH=.
echo Backend start ho raha hai http://127.0.0.0:8000
echo Is window ko BAND MAT KARO.
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause
