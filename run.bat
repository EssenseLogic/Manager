@echo off
REM Manager Square (Manager²) - Windows Launcher
REM Quick launcher for the management productivity tool

echo Starting Manager Square...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Check if the single-file version exists
if exist "managersquare_single.py" (
    echo Running single-file version with all features...
    python managersquare_single.py
) else if exist "managersquare\app.py" (
    echo Running modular version...
    python -m managersquare.app
) else (
    echo ERROR: Manager Square files not found
    echo Please ensure you're running this from the correct directory
    pause
    exit /b 1
)

if errorlevel 1 (
    echo.
    echo ERROR: Manager Square failed to start
    echo Please check the error messages above
    pause
)
