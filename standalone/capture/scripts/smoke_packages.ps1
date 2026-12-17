# Windows CI smoke: no recording, personal data, publishing, or SR claims.
$ErrorActionPreference = "Stop"
$dist = Join-Path $PSScriptRoot "..\dist"
$base = Join-Path ([System.IO.Path]::GetTempPath()) ("capture-package-" + [guid]::NewGuid())
$originalAppData = $env:APPDATA
$originalLocal = $env:LOCALAPPDATA
$completed = $false

function Launch-Capture([string]$Exe, [switch]$FirstRun) {
    $p = Start-Process $Exe -WorkingDirectory (Split-Path $Exe) -PassThru
    try {
        & "$PSScriptRoot\close_smoke_window.ps1" -Capture $p -FirstRun:$FirstRun
    } finally {
        if (-not $p.HasExited) {
            Stop-Process -Id $p.Id -Force
            $p.WaitForExit()
        }
        $p.Dispose()
    }
}

try {
    $env:APPDATA = Join-Path $base "profile\Roaming"
    $env:LOCALAPPDATA = Join-Path $base "profile\Local"
    New-Item -ItemType Directory -Path $env:APPDATA, $env:LOCALAPPDATA -Force | Out-Null
    $archive = Get-ChildItem $dist -Filter 'QuillCapture-Portable-*.zip' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $portable = Join-Path $base "portable"
    Expand-Archive -LiteralPath $archive.FullName -DestinationPath $portable
    $app = Join-Path $portable "QuillCapture"
    Launch-Capture "$app\QuillCapture.exe" -FirstRun
    if (-not (Test-Path "$app\data\temp")) { throw "Portable scratch not found." }
    if (Get-ChildItem "$base\profile" -Recurse -File -Force) { throw "Portable launch wrote into AppData." }
    if (Test-Path "$env:APPDATA\QUILL Capture") { throw "Portable launch initialized installed settings." }

    # The marker, not existing settings, keeps the ZIP edition portable.
    Remove-Item "$app\data" -Recurse -Force
    Launch-Capture "$app\QuillCapture.exe" -FirstRun
    if (-not (Test-Path "$app\data\temp")) { throw "Portable data was not recreated." }
    if (Get-ChildItem "$base\profile" -Recurse -File -Force) { throw "Portable reset wrote into AppData." }

    $installer = Get-ChildItem $dist -Filter 'QuillCapture-Setup-*.exe' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $installed = Join-Path $base "installed"
    $setup = Start-Process $installer.FullName -ArgumentList "/VERYSILENT /NORESTART /DIR=`"$installed`"" -Wait -PassThru
    if ($setup.ExitCode -or (Test-Path "$installed\capture-portable.flag")) { throw "Installed package was not isolated from portable." }
    Launch-Capture "$installed\QuillCapture.exe" -FirstRun
    Launch-Capture "$installed\QuillCapture.exe"
    if (-not (Test-Path "$env:APPDATA\QUILL Capture")) { throw "Installed profile not found." }
    if (Test-Path "$installed\data") { throw "Installed app created an unexpected data folder." }
    $remove = Start-Process "$installed\unins000.exe" -ArgumentList '/VERYSILENT /NORESTART' -Wait -PassThru
    if ($remove.ExitCode -or (Test-Path "$installed\QuillCapture.exe")) { throw "Uninstall failed." }
    $completed = $true
} finally {
    $env:APPDATA = $originalAppData
    $env:LOCALAPPDATA = $originalLocal
    if (Test-Path $base) {
        try { Remove-Item $base -Recurse -Force } catch {
            if ($completed) { throw }
            Write-Warning "Cleanup also failed: $_"
        }
    }
}
