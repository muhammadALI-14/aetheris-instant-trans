@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

:: Strip trailing backslash from directory path
set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"

:: Target standalone executable or fallback to production launcher
set "TARGET_EXE=%APP_DIR%\AetherisInstantTrans.exe"
if not exist "%TARGET_EXE%" set "TARGET_EXE=%APP_DIR%\run.bat"

:: Create shortcut in user's Startup folder using safe environment variable passing
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([System.IO.Path]::Combine($env:APPDATA, 'Microsoft\Windows\Start Menu\Programs\Startup\AetherisInstantTrans.lnk')); $s.TargetPath = $env:TARGET_EXE; $s.WorkingDirectory = $env:APP_DIR; $s.Description = 'Aetheris InstantTrans Background Translation'; $s.Save()"

if %ERRORLEVEL% EQU 0 (
    echo =======================================================
    echo [SUCCESS] Aetheris InstantTrans will now start
    echo           automatically whenever you turn on Windows!
    echo =======================================================
    echo تم تفعيل التشغيل التلقائي بنجاح مع إقلاع الويندوز.
) else (
    echo =======================================================
    echo [ERROR] Failed to create startup shortcut.
    echo =======================================================
)
timeout /t 3 >nul 2>&1
exit /b 0
