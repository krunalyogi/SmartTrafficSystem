@echo off
echo ==================================================
echo      AI Smart Traffic Control System v1.0
echo ==================================================
echo.
echo Launching with Python 3.11 (GPU Support)...
echo.

:: Check if Python 3.11 is available
py -3.11 --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.11 is not found! 
    echo Please install Python 3.11 from python.org or via 'winget install Python.Python.3.11'
    pause
    exit /b
)

:: Run the system
py -3.11 run.py

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Application crashed. See error above.
)

pause
