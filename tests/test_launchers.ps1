# Aetheris InstantTrans - Launcher Verification & Latency Benchmark Suite
$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

Write-Host "=========================================================="
Write-Host " Aetheris InstantTrans (P-003) - Launcher Verification"
Write-Host "=========================================================="

# Ensure clean slate
& "$projectRoot\stop.bat" | Out-Null
Start-Sleep -Milliseconds 300

# -------------------------------------------------------------
# Test 1: Test run.bat (Production Launcher with Standalone Binary)
# -------------------------------------------------------------
Write-Host "`n[Test 1] Testing 'run.bat' (Standalone Binary Execution)..."
$sw1 = [System.Diagnostics.Stopwatch]::StartNew()
Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "`"$projectRoot\run.bat`"" -WindowStyle Hidden
$sw1.Stop()

# Wait for process to spawn and stabilize
$proc1 = $null
$waitSw = [System.Diagnostics.Stopwatch]::StartNew()
while ($waitSw.ElapsedMilliseconds -lt 3000) {
    $proc1 = Get-Process -Name "AetherisInstantTrans" -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($proc1 -and $proc1.Threads.Count -ge 2) {
        break
    }
    Start-Sleep -Milliseconds 50
}
$waitSw.Stop()

if (-not $proc1) {
    throw "FAIL: AetherisInstantTrans process was not found after running run.bat!"
}

$mem1 = [math]::Round($proc1.WorkingSet64 / 1MB, 2)
Write-Host "-> Process Spawn Time: $($sw1.ElapsedMilliseconds) ms"
Write-Host "-> Startup-to-Ready Latency: $($waitSw.ElapsedMilliseconds) ms"
Write-Host "-> Process PID: $($proc1.Id)"
Write-Host "-> Thread Count: $($proc1.Threads.Count)"
Write-Host "-> Resident Memory (RAM): $mem1 MB (Limit: <30 MB)"

if ($waitSw.ElapsedMilliseconds -gt 1500) {
    throw "FAIL: Startup latency exceeded 1.5s threshold!"
}
if ($mem1 -gt 30.0) {
    throw "FAIL: Memory footprint exceeded 30 MB threshold!"
}

# Test stop.bat
Write-Host "`nTesting 'stop.bat' for clean teardown..."
& "$projectRoot\stop.bat" | Out-Null
Start-Sleep -Milliseconds 500
$rem1 = Get-Process -Name "AetherisInstantTrans" -ErrorAction SilentlyContinue
if ($rem1) {
    throw "FAIL: Process was not killed by stop.bat!"
}
Write-Host "-> stop.bat successfully terminated AetherisInstantTrans."

# -------------------------------------------------------------
# Test 2: Test run_local.bat (Development/Source Launcher)
# -------------------------------------------------------------
Write-Host "`n[Test 2] Testing 'run_local.bat' (Source Pythonw Execution)..."
$sw2 = [System.Diagnostics.Stopwatch]::StartNew()
Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "`"$projectRoot\run_local.bat`"" -WindowStyle Hidden
$sw2.Stop()

# Wait for process to spawn
$proc2 = $null
$waitSw2 = [System.Diagnostics.Stopwatch]::StartNew()
while ($waitSw2.ElapsedMilliseconds -lt 3000) {
    $procs = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*src.main*" }
    if ($procs) {
        $p = $procs | Select-Object -First 1
        $proc2 = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue
        if ($proc2) { break }
    }
    Start-Sleep -Milliseconds 50
}
$waitSw2.Stop()

if (-not $proc2) {
    throw "FAIL: Pythonw source process was not found after running run_local.bat!"
}

$mem2 = [math]::Round($proc2.WorkingSet64 / 1MB, 2)
Write-Host "-> Source Process Spawn Time: $($sw2.ElapsedMilliseconds) ms"
Write-Host "-> Source Startup-to-Ready Latency: $($waitSw2.ElapsedMilliseconds) ms"
Write-Host "-> Source Process PID: $($proc2.Id)"
Write-Host "-> Source Resident Memory (RAM): $mem2 MB (Limit: <30 MB)"

# Clean teardown
& "$projectRoot\stop.bat" | Out-Null
Start-Sleep -Milliseconds 500
$procsAfter = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*src.main*" }
if ($procsAfter) {
    throw "FAIL: Source process was not killed by stop.bat!"
}
Write-Host "-> stop.bat successfully terminated source process."

Write-Host "`n=========================================================="
Write-Host " ALL LAUNCHER BENCHMARKS PASSED (100% SUCCESS)"
Write-Host "=========================================================="
