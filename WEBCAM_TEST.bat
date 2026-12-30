@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    call setup.bat
    if errorlevel 1 goto failed
)
if not exist "data\public_samples\orl\s1\1.pgm" (
    ".venv\Scripts\python.exe" -B scripts\download_assets.py
    if errorlevel 1 goto failed
)
echo This opens the camera. Only you should be in view.
echo Press SPACE to start and after each step. Esc closes the preview.
".venv\Scripts\python.exe" -B scripts\webcam_test.py
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo See README.txt for setup and camera help.
pause
exit /b 1
