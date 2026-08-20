@echo off
cd /d "%~dp0frontend"
echo Frontend start ho raha hai http://localhost:5173
echo Is window ko BAND MAT KARO.
echo.
npm.cmd install
npm.cmd run dev
pause
