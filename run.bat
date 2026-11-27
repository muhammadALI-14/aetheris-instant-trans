@echo off
setlocal
cd /d "%~dp0"

:: ============================================================================
:: Aetheris InstantTrans - 1-Click Client Launcher (Production)
:: Zero-friction, background tray launcher (<1s startup, zero console window)
:: ============================================================================

:: 0. Ensure single running instance by terminating any zombie/previous process
taskkill /F /IM AetherisInstantTrans.exe >nul 2>&1

:: 1. Launch standalone binary if present
if exist "%~dp0AetherisInstantTrans.exe" (
    start "" "%~dp0AetherisInstantTrans.exe"
    exit /b 0
)

if exist "%~dp0dist\AetherisInstantTrans.exe" (
    start "" "%~dp0dist\AetherisInstantTrans.exe"
    exit /b 0
)

:: 2. Fallback to pythonw (pure GUI mode without terminal window)
if exist "%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe" (
    start "" "%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe" -m src.main
    exit /b 0
)

where pythonw >nul 2>&1
if %ERRORLEVEL% equ 0 (
    start "" pythonw -m src.main
    exit /b 0
)

where pyw >nul 2>&1
if %ERRORLEVEL% equ 0 (
    start "" pyw -3 -m src.main
    exit /b 0
)

:: 3. Universal Python fallback in detached mode
start "" /B python -m src.main
exit /b 0
