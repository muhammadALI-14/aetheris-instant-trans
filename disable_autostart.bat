@echo off
chcp 65001 >nul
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
    echo لم يكن التشغيل التلقائي مفعلاً مسبقاً.
)
timeout /t 3 >nul 2>&1
exit /b 0
