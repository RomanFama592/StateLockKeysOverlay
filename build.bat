@echo off
setlocal

echo ==============================
echo StateLockOverlay - Build Script
echo ==============================

REM Ensure correct Python
python --version || (
    echo Python not found
    pause
    exit /b 1
)

REM Ensure PyInstaller is installed
python -m PyInstaller --version >nul 2>&1 || (
    echo Installing PyInstaller...
    python -m pip install pyinstaller
)

REM Clean previous builds
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo Building executable...
python -m PyInstaller --noconfirm StateLockOverlay.spec

if errorlevel 1 (
    echo Build failed
    pause
    exit /b 1
)

echo Build completed successfully
echo Output: dist\StateLockOverlay.exe
pause
