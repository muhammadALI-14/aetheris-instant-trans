@echo off
setlocal
cd /d "%~dp0"

:: Aetheris InstantTrans - Enable Autostart on Windows Boot
set "TARGET_EXE=%~dp0AetherisInstantTrans.exe"
if not exist "%TARGET_EXE%" set "TARGET_EXE=%~dp0run.bat"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([System.IO.Path]::Combine($env:APPDATA, 'Microsoft\Windows\Start Menu\Programs\Startup\AetherisInstantTrans.lnk')); $s.TargetPath = '%TARGET_EXE%'; $s.WorkingDirectory = '%~dp0'; $s.Description = 'Aetheris InstantTrans Background Translation'; $s.Save()"

if %ERRORLEVEL% EQU 0 (
    echo =======================================================
    echo [SUCCESS] Aetheris InstantTrans will now start
    echo           automatically whenever you turn on Windows!
    echo =======================================================
    echo تم تفعيل التشغيل التلقائي بنجاح مع إقلاع الويندوز.
) else (
    echo [ERROR] Failed to create startup shortcut.
)
timeout /t 5
exit /b 0
