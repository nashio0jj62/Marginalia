@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist .venv\Scripts\python.exe (
    py -3.12 -m venv .venv || goto failed
)
if not exist .venv\marginalia-installed (
    .venv\Scripts\python.exe -m pip install -r requirements.txt || goto failed
    echo installed > .venv\marginalia-installed
)
if not exist dist\index.html (
    call npm ci --no-audit --no-fund || goto failed
    call npm run build || goto failed
)
.venv\Scripts\python.exe launch.py %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. See README.md for prerequisites and troubleshooting.
pause
exit /b 1
