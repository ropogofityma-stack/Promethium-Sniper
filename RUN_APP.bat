@echo off
setlocal
cd /d "%~dp0"
title Promethium Sniper - Source Launcher
color 0B
where py >nul 2>nul
if %errorlevel%==0 (
    py promethium_sniper.py
) else (
    python promethium_sniper.py
)
if errorlevel 1 (
    echo.
    echo Promethium Sniper exited with an error. Check promethium_sniper_error.log.
    pause
)
