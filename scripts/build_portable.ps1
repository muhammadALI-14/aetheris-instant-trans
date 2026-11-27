# Aetheris InstantTrans - PyInstaller 1-Click Portable Build Script
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { $py = "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" }
if (-not (Test-Path $py)) {
    $py = "python"
}
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $scriptDir
Set-Location $projectRoot

Write-Host "Building portable single-file binary for Aetheris InstantTrans..."
& $py -m pip install --upgrade pyinstaller
& $py -m PyInstaller --onefile --noconsole --name "AetherisInstantTrans" --clean src/main.py
Write-Host "Build complete! Portable executable output at: $projectRoot\dist\AetherisInstantTrans.exe"
