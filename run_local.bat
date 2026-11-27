@echo off
setlocal
cd /d "%~dp0"

:: ============================================================================
:: Aetheris InstantTrans (P-003) - 1-Click Local Runner (Development/Source)
:: Zero-console background launcher directly from source (<0.5s startup)
:: ============================================================================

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

start "" /B python -m src.main
exit /b 0
