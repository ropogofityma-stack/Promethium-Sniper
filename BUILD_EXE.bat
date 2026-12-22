@echo off
setlocal
cd /d "%~dp0"
title Promethium Sniper - Windows EXE Builder
color 0B

echo.
echo  ==========================================================
echo                  PROMETHIUM SNIPER v2.0
echo                      EXE BUILDER
echo  ==========================================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    set "PY=py"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo [ERROR] Python was not found. Install Python 3.10+ from python.org.
        echo Then run this file again.
        pause
        exit /b 1
    )
    set "PY=python"
)

echo [1/3] Installing or updating PyInstaller...
%PY% -m pip install --upgrade pyinstaller
if errorlevel 1 (
    echo [ERROR] Could not install PyInstaller.
    pause
    exit /b 1
)

echo.
echo [2/3] Building PromethiumSniper.exe...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name PromethiumSniper promethium_sniper.py
if errorlevel 1 (
    echo [ERROR] Build failed. Review the messages above.
    pause
    exit /b 1
)

echo.
echo [3/3] Build complete.
echo Your EXE is here:
echo %CD%\dist\PromethiumSniper.exe

echo.
echo Copy the EXE to a writable folder. Your settings and saved candidates
necho will be stored beside the EXE.
echo.
pause
