@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
    if errorlevel 1 (
        echo Install Python 3.10, 3.11 or 3.12, then run setup.bat again.
        exit /b 1
    )
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -B scripts\download_assets.py
if errorlevel 1 exit /b 1
echo Setup complete. Run OPEN_DEMO.bat for the interactive demonstration.
endlocal
