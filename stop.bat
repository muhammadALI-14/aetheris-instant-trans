@echo off
setlocal

:: ============================================================================
:: Aetheris InstantTrans (P-003) - Graceful Process Killer / Stop Script
:: ============================================================================

taskkill /F /IM AetherisInstantTrans.exe >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Aetheris InstantTrans*" >nul 2>&1

:: If running via pythonw/python with src.main, wmic/powershell selective kill
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*src.main*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1

echo Aetheris InstantTrans has been stopped.
exit /b 0
