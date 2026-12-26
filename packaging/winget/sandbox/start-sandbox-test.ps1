# Opens the WinGet install test in Windows Sandbox. Run on the host computer:
#
#     powershell -ExecutionPolicy Bypass -File C:\QUILL\packaging\winget\sandbox\start-sandbox-test.ps1
#
# Windows Sandbox must be turned on first (once, as administrator, then restart):
#
#     Enable-WindowsOptionalFeature -Online -FeatureName Containers-DisposableClientVM -All
#
# Nothing is installed on this computer. The test runs inside the Sandbox and
# writes its results to C:\QUILL\build\winget-sandbox\winget-sandbox-results.txt.
# The Sandbox window says "Finished" when it is done; closing it discards it.

$ErrorActionPreference = 'Stop'
$results = 'C:\QUILL\build\winget-sandbox'
New-Item -ItemType Directory -Force $results | Out-Null
$sandbox = Join-Path $env:SystemRoot 'System32\WindowsSandbox.exe'
if (-not (Test-Path $sandbox)) {
    Write-Host 'Windows Sandbox is not turned on. Turn it on with the command at the top of this script, restart, and run this again.'
    exit 1
}
Start-Process -FilePath (Join-Path $PSScriptRoot 'winget-test.wsb')
Write-Host "Windows Sandbox is starting. Results will be in $results."
