@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    call setup.bat
    if errorlevel 1 exit /b 1
)
".venv\Scripts\python.exe" scripts\run_public_demo.py
if errorlevel 1 (
    echo Demo failed. Check Python and run: python -m pip install -r requirements.txt
    exit /b 1
)
echo Demo finished. See the output folder for results.
endlocal
