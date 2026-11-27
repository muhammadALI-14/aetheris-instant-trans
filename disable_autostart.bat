@echo off
setlocal
set "SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\AetherisInstantTrans.lnk"

if exist "%SHORTCUT%" (
    del /f /q "%SHORTCUT%"
    echo =======================================================
    echo [SUCCESS] Aetheris InstantTrans removed from Startup.
    echo =======================================================
    echo تم إيقاف التشغيل التلقائي بنجاح.
) else (
    echo =======================================================
    echo [INFO] Autostart was not active.
    echo =======================================================
)
timeout /t 5
exit /b 0
