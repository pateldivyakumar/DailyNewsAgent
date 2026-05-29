@echo off
REM ═══════════════════════════════════════════════════
REM  Daily News Agent — Windows Task Scheduler Setup
REM  Creates a scheduled task to run the agent daily
REM ═══════════════════════════════════════════════════

echo.
echo  ╔═══════════════════════════════════════════════╗
echo  ║   Daily News Agent — Scheduler Setup          ║
echo  ╚═══════════════════════════════════════════════╝
echo.

REM Configuration
set TASK_NAME=DailyNewsAgent
set PYTHON_SCRIPT=%~dp0main.py
set RUN_TIME=07:00

REM Find Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo  ❌ Python not found! Please install Python and add to PATH.
    pause
    exit /b 1
)

for /f "delims=" %%i in ('where python') do set PYTHON_PATH=%%i

echo  📍 Python:  %PYTHON_PATH%
echo  📍 Script:  %PYTHON_SCRIPT%
echo  ⏰ Time:    %RUN_TIME% daily
echo.

REM Delete existing task if present
schtasks /query /tn "%TASK_NAME%" >nul 2>&1
if %errorlevel% equ 0 (
    echo  🔄 Removing existing scheduled task...
    schtasks /delete /tn "%TASK_NAME%" /f >nul 2>&1
)

REM Create the scheduled task
echo  📝 Creating scheduled task...
schtasks /create ^
    /tn "%TASK_NAME%" ^
    /tr "\"%PYTHON_PATH%\" \"%PYTHON_SCRIPT%\"" ^
    /sc daily ^
    /st %RUN_TIME% ^
    /rl HIGHEST ^
    /f

if %errorlevel% equ 0 (
    echo.
    echo  ✅ Scheduled task created successfully!
    echo  📅 The agent will run daily at %RUN_TIME%
    echo.
    echo  ℹ️  To change the time, edit RUN_TIME in this script
    echo  ℹ️  To remove: schtasks /delete /tn "%TASK_NAME%" /f
    echo  ℹ️  To run now: schtasks /run /tn "%TASK_NAME%"
) else (
    echo.
    echo  ❌ Failed to create scheduled task.
    echo  ℹ️  Try running this script as Administrator.
)

echo.
pause
