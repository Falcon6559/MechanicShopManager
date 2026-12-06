@echo off
setlocal
cd /d "%~dp0"
title Building Mechanic Shop Manager

echo.
echo === Step 1 of 3: Checking Python ===
python --version >nul 2>&1
if errorlevel 1 (
  echo Python was not found. Install it from https://www.python.org/downloads/
  echo and tick "Add Python to PATH" during setup, then run this file again.
  pause
  exit /b 1
)

echo.
echo === Step 2 of 3: Building MechanicShopManager.exe ===
python -m pip install --upgrade pip
python -m pip install --upgrade pyinstaller pyserial bleak
if errorlevel 1 (
  echo Could not install the build tools. Check your internet connection.
  pause
  exit /b 1
)
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
python -m PyInstaller --noconfirm --clean --windowed --name MechanicShopManager ^
  --icon app.ico --collect-all bleak --hidden-import serial.tools.list_ports ^
  MechanicShopManager.py
if errorlevel 1 (
  echo The exe build failed. See the messages above.
  pause
  exit /b 1
)
echo.
echo Done: dist\MechanicShopManager\MechanicShopManager.exe

echo.
echo === Step 3 of 3: Building the installer ===
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" (
  echo Inno Setup was not found, so the installer was not made.
  echo Install it free from https://jrsoftware.org/isdl.php then run this file again.
  echo You can still run the app from dist\MechanicShopManager\MechanicShopManager.exe
  pause
  exit /b 0
)
"%ISCC%" installer.iss
if errorlevel 1 (
  echo The installer build failed. See the messages above.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo  SUCCESS!  Your installer is here:
echo  installer_output\MechanicShopManager_Setup.exe
echo ============================================================
explorer installer_output
pause
