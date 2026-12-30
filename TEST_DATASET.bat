@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    call setup.bat
    if errorlevel 1 exit /b 1
)
start "Attendance without a register" ".venv\Scripts\pythonw.exe" -B "laptop\attendance_window.py" --orl
