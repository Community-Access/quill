# WinGet install, upgrade and uninstall test. RUNS ONLY INSIDE WINDOWS SANDBOX.
#
# winget-test.wsb starts this at Sandbox logon. It refuses to run anywhere
# else, because it installs and removes software. For each draft manifest set
# in C:\winget\drafts\manifests it:
#
#   1. installs the package with `winget install --manifest`, silently;
#   2. checks the Apps & Features entry against the manifest: the uninstall
#      key (ProductCode), the display name, the version and the publisher;
#   3. records what `winget list` says;
#   4. uninstalls with `winget uninstall --manifest` and checks what is left;
#   5. where an older Stable release exists, installs that one directly, then
#      upgrades it with `winget upgrade --manifest`, checks that one entry with
#      the new version remains, and uninstalls again.
#
# Results go to C:\results\winget-sandbox-results.txt (on the host computer:
# C:\QUILL\build\winget-sandbox). Each line starts PASS, FAIL or NOTE.
#
# Optional: -App QuillRadio (a package folder name) tests one app only.

param([string]$App = '')

$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'

if ($env:USERNAME -ne 'WDAGUtilityAccount') {
    Write-Host 'This test installs software, so it runs only inside Windows Sandbox. Nothing was done.'
    exit 1
}

$log = 'C:\results\winget-sandbox-results.txt'
$drafts = 'C:\winget\drafts\manifests\c\CommunityAccess'
Set-Content -Path $log -Value "WinGet Sandbox test, $(Get-Date -Format 'yyyy-MM-dd HH:mm')" -Encoding UTF8

function Write-Result([string]$Text) {
    Add-Content -Path $log -Value $Text -Encoding UTF8
    Write-Host $Text
}

# The previous Stable installer of each app, for the upgrade test, with the
# SHA-256 GitHub publishes for it. QuillVille has only ever shipped 1.0.0.
$older = @{
    'QuillLite'           = @('https://github.com/Community-Access/quill/releases/download/quill-lite-v1.1.1/QuillLite-Setup-Shared-1.1.1.exe', '3EF301525CDF5D569B29549D2CFF54132039DD1D0B76F47C4C8579301E7335A9')
    'QuillRadio'          = @('https://github.com/Community-Access/quill/releases/download/quill-radio-v3.0.3/Quill-Radio-Setup-Shared-3.0.3.exe', '0BDA819DD77C754E11EA835062E3C88E3AA7BFA2762F998D05FA538038C8A1E5')
    'QuillWeather'        = @('https://github.com/Community-Access/quill/releases/download/quill-weather-v3.2.0-build.2/Quill-Weather-Setup-Shared-3.2.0.exe', 'C3081B82E24FD4CDFC99E248C3EA3650F9A4BA7E583F74565F8754847A6EFDD5')
    'QuillScan'           = @('https://github.com/Community-Access/quill/releases/download/quill-quillscan-v1.1.1-build.1/QuillScan-Setup-1.1.1-x64os.exe', 'C03CC282B271A507ECC7440C4ED7B9974B8931D424945B13118F8A5A395A6B9D')
    'PerspectiveMeetings' = @('https://github.com/Community-Access/perspective-meetings-windows/releases/download/v2.1.1/Perspective-Meetings-2.1.1-setup.exe', '586ACF020DCCB1E023E5039D160FA640E27A1D095D7F9D3A8E802F9F5EA0C7D1')
}

function Get-ManifestValue([string]$Text, [string]$Key) {
    $match = [regex]::Match($Text, "(?m)^\s*(?:- )?$Key\s*:\s*(.+?)\s*$")
    if (-not $match.Success) { return '' }
    $value = $match.Groups[1].Value
    if ($value.StartsWith("'") -and $value.EndsWith("'")) {
        $value = $value.Substring(1, $value.Length - 2).Replace("''", "'")
    }
    return $value
}

function Get-UninstallEntry([string]$KeyName) {
    foreach ($root in 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall',
                      'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall',
                      'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall') {
        $path = Join-Path $root $KeyName
        if (Test-Path -LiteralPath $path) { return Get-ItemProperty -LiteralPath $path }
    }
    return $null
}

function Test-Entry($Entry, [string]$Name, [string]$Version, [string]$Publisher, [string]$Label) {
    if ($null -eq $Entry) { Write-Result "FAIL $Label`: no Apps & Features entry under the manifest's ProductCode."; return }
    Write-Result "PASS $Label`: Apps & Features entry found under the manifest's ProductCode."
    foreach ($pair in @(@('DisplayName', $Entry.DisplayName, $Name), @('DisplayVersion', $Entry.DisplayVersion, $Version), @('Publisher', $Entry.Publisher, $Publisher))) {
        if ($pair[1] -eq $pair[2]) { Write-Result "PASS $Label`: $($pair[0]) is '$($pair[1])'." }
        else { Write-Result "FAIL $Label`: $($pair[0]) is '$($pair[1])'; the manifest says '$($pair[2])'." }
    }
}

function Invoke-WinGet([string[]]$Arguments, [string]$Label) {
    $output = & winget @Arguments 2>&1 | Out-String
    $code = $LASTEXITCODE
    $last = ($output -split "`r?`n" | Where-Object { $_.Trim() } | Select-Object -Last 1)
    if ($code -eq 0) { Write-Result "PASS $Label (exit 0): $last" }
    else { Write-Result "FAIL $Label (exit $code): $last" }
    return $code
}

function Write-Leftovers([string]$Location, [string]$Label) {
    if ($Location -and (Test-Path -LiteralPath $Location)) {
        $count = @(Get-ChildItem -LiteralPath $Location -Recurse -Force -ErrorAction SilentlyContinue).Count
        Write-Result "NOTE $Label`: install folder still exists with $count items: $Location"
    } elseif ($Location) {
        Write-Result "PASS $Label`: install folder removed."
    }
    $runtime = Join-Path $env:LOCALAPPDATA 'QuillVille\Runtime'
    Write-Result "NOTE $Label`: shared runtime folder present afterwards: $(Test-Path $runtime)"
}

# -- WinGet itself: Windows Sandbox has no working client until it is repaired.
Write-Result 'NOTE Setting up the WinGet client (Microsoft.WinGet.Client, Repair-WinGetPackageManager).'
try {
    Install-PackageProvider -Name NuGet -Force -Scope AllUsers | Out-Null
    Install-Module -Name Microsoft.WinGet.Client -Force -Repository PSGallery -Scope AllUsers | Out-Null
    Repair-WinGetPackageManager -AllUsers -Latest | Out-Null
} catch {
    Write-Result "FAIL Could not set up WinGet: $($_.Exception.Message)"
}
$version = (& winget --version 2>&1 | Out-String).Trim()
Write-Result "NOTE WinGet client: $version"
& winget settings --enable LocalManifestFiles 2>&1 | Out-Null
$common = @('--silent', '--accept-package-agreements', '--accept-source-agreements', '--disable-interactivity')

$folders = Get-ChildItem $drafts -Directory | Where-Object { -not $App -or $_.Name -eq $App }
foreach ($package in $folders) {
    foreach ($set in Get-ChildItem $package.FullName -Directory) {
        $label = "$($package.Name) $($set.Name)"
        Write-Result ''
        Write-Result "== $label"
        $installerText = Get-Content -Raw (Get-ChildItem $set.FullName -Filter '*.installer.yaml').FullName
        $productCode = Get-ManifestValue $installerText 'ProductCode'
        $displayName = Get-ManifestValue $installerText 'DisplayName'
        $publisher = (Get-ManifestValue ([regex]::Match($installerText, '(?s)AppsAndFeaturesEntries:.*').Value) 'Publisher')
        $packageVersion = Get-ManifestValue $installerText 'PackageVersion'

        Invoke-WinGet (@('validate', '--manifest', $set.FullName)) "$label validate" | Out-Null
        $code = Invoke-WinGet (@('install', '--manifest', $set.FullName) + $common) "$label install"
        $entry = Get-UninstallEntry $productCode
        Test-Entry $entry $displayName $packageVersion $publisher "$label install"
        $location = if ($entry) { $entry.InstallLocation } else { '' }
        $list = (& winget list --name $displayName.Split(' ')[0] --disable-interactivity 2>&1 | Out-String).Trim()
        Write-Result "NOTE $label winget list:"
        Write-Result $list
        if ($code -eq 0) {
            Invoke-WinGet (@('uninstall', '--manifest', $set.FullName) + $common) "$label uninstall" | Out-Null
            if ($null -eq (Get-UninstallEntry $productCode)) { Write-Result "PASS $label uninstall: Apps & Features entry removed." }
            else { Write-Result "FAIL $label uninstall: Apps & Features entry is still there." }
            Write-Leftovers $location "$label uninstall"
        }

        if (-not $older.ContainsKey($package.Name)) {
            Write-Result "NOTE $label upgrade: no earlier Stable version to upgrade from."
            continue
        }
        $url, $sha = $older[$package.Name]
        $setup = Join-Path $env:TEMP (Split-Path $url -Leaf)
        try { Invoke-WebRequest -Uri $url -OutFile $setup -UseBasicParsing } catch { Write-Result "FAIL $label upgrade: could not download $url"; continue }
        if ((Get-FileHash $setup -Algorithm SHA256).Hash -ne $sha) { Write-Result "FAIL $label upgrade: the older installer's SHA-256 does not match."; continue }
        $process = Start-Process -FilePath $setup -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait -PassThru
        $before = Get-UninstallEntry $productCode
        Write-Result "NOTE $label upgrade: older installer exit $($process.ExitCode), installed version '$($before.DisplayVersion)'."
        Invoke-WinGet (@('upgrade', '--manifest', $set.FullName) + $common) "$label upgrade" | Out-Null
        $after = Get-UninstallEntry $productCode
        Test-Entry $after $displayName $packageVersion $publisher "$label upgrade"
        $same = @(Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall' | Where-Object { (Get-ItemProperty $_.PSPath).DisplayName -like "$($displayName.Split(' ')[0])*" }).Count
        Write-Result "NOTE $label upgrade: Apps & Features entries with this name afterwards: $same (expected 1)."
        $location = if ($after) { $after.InstallLocation } else { '' }
        Invoke-WinGet (@('uninstall', '--manifest', $set.FullName) + $common) "$label uninstall after upgrade" | Out-Null
        Write-Leftovers $location "$label uninstall after upgrade"
    }
}

Write-Result ''
Write-Result 'Finished. Close the Sandbox window to discard everything it installed.'
