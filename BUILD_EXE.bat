@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (set "PY=python") else (set "PY=py")
%PY% -m pip install -r requirements-build.txt
if errorlevel 1 goto failed
%PY% -m unittest discover -s tests -v
if errorlevel 1 goto failed
%PY% -m PyInstaller --noconfirm --clean PromethiumSniper.spec
if errorlevel 1 goto failed
%PY% -m PyInstaller --noconfirm --clean PromethiumSniperSetup.spec
if errorlevel 1 goto failed
echo Build complete. Executables are in dist.
pause
exit /b 0
:failed
echo Build failed. Review the output above.
pause
exit /b 1
