@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    call setup.bat
    if errorlevel 1 goto failed
)
if not exist "data\public_samples\orl\s1\8.pgm" (
    ".venv\Scripts\python.exe" -B scripts\download_assets.py
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -B scripts\show_attendance.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Extract the ZIP, install Python 3.10 to 3.12 with Tk support and run setup.bat.
echo See README.txt or open the .ipynb file in Google Colab.
pause
exit /b 1
