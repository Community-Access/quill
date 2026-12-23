# Builds the full QuillBeacon installer and portable ZIP from one onedir build:
#
#   dist\QuillBeacon\                          the staged app folder
#   dist\Quill-Beacon-Portable-<ver>.zip       portable (with its data\ folder)
#   dist\Quill-Beacon-Setup-Shared-<ver>.exe   system installer
#
# Usage:
#   .\scripts\build_release.ps1 [-Python <python.exe>] [-LibmpvDir <dir>]
#                               [-Iscc <path>]
#
# QuillBeacon plays through the shared audio engine (quill.ui.audio), whose
# DEFAULT backend is wx.media / WMP -- so unlike radio there is NO required
# ffmpeg/mpv. libmpv is the OPT-IN backend (gapless, exact seeking,
# output-device routing); if a libmpv-2.dll is found it is staged under
# tools\mpv so the opt-in path works offline, but its absence is only a
# warning, never a build failure.

# Every path below defaults to "" and is resolved from the checkout itself (see
# scripts\BuildEnv.ps1), so a clone builds on any machine and any drive. These
# used to be literal "S:\QUILL..." defaults, which made this script runnable on
# exactly one computer.
param(
    [string]$Python = "",
    [string]$LibmpvDir = "",
    [string]$Iscc = "",
    [string]$QuillRepo = "",
    # A Dev build, or one app of a joint release whose sibling check
    # build-quill-apps.ps1 already ran once for every app (GATE-SIBVER).
    [switch]$SkipPublishedCheck,
    [string]$DevVersion = "",
    [int]$Build = 0,
    [switch]$Sign
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$version = "0.1.0"
if ($DevVersion) { $version = $DevVersion }

# -- resolve the toolchain ----------------------------------------------------
# standalone\beacon -> standalone -> the QUILL checkout root.
if (-not $QuillRepo) {
    $QuillRepo = Split-Path -Parent (Split-Path -Parent $repoRoot)
}
. (Join-Path $QuillRepo "scripts\BuildEnv.ps1")
$QuillRepo = Resolve-QuillRepo -Preferred $QuillRepo
$Python = Resolve-QuillPython -Preferred $Python -QuillRepo $QuillRepo
$Iscc = Resolve-QuillIscc -Preferred $Iscc

# The build number: -Build, else the next one after the newest tag published
# for $version. It must equal the app's build constant in source, which the
# runtime carries; the installer records it and Windows shows X.Y.Z.B.
$build, $fileVersion = Resolve-QuillReleaseBuild -QuillRepo $QuillRepo -Python $Python -App "beacon" -Version $version -Build $Build -Dev:([bool]$DevVersion) -OfflineOk:$SkipPublishedCheck

# Authenticode code signing is opt-in (docs/code-signing.md). -Sign turns it on
# for this run via QUILL_SIGN, read by QUILL\scripts\code_signing.py. Without it
# the sign-build steps below are no-ops, so a plain build is unchanged. This
# must come BEFORE Resolve-QuillSigning: that call clears QUILL_SIGN for a
# Dev/Beta build, and setting it afterwards would undo that and re-enable
# Inno's /DSign (the compile then fails at the last step).
if ($Sign) { $env:QUILL_SIGN = "1" }

# Beta and Dev builds are never code-signed (owner decision 2026-10-04). For a
# -dev, -alpha, -beta or -rc version, or a Dev build, this says so in one line
# and switches -Sign off for the whole build, Inno's /DSign included; a
# final-numbered build (a Stable candidate) signs as before. The rule is
# scripts\code_signing.py build-decision; see docs\code-signing.md.
$null = Resolve-QuillSigning -QuillRepo $QuillRepo -Python $Python -Version $version -Dev:([bool]$DevVersion)
Assert-QuillSiblingVersions -QuillRepo $QuillRepo -Python $Python -Releasing @("beacon") -Skip:$SkipPublishedCheck
Assert-QuillBuildEnv -Python $Python -QuillRepo $QuillRepo

# -- optional libmpv (the opt-in backend; NOT required) -----------------------
if (-not $LibmpvDir) {
    $packDir = Join-Path $env:APPDATA "Quill\engine-packs\mpv"
    if (Test-Path (Join-Path $packDir "libmpv-2.dll")) { $LibmpvDir = $packDir }
}
$stageMpv = $LibmpvDir -and (Test-Path (Join-Path $LibmpvDir "libmpv-2.dll"))
if (-not $stageMpv) {
    Write-Warning "libmpv-2.dll not found -- shipping the wx.media default only (opt-in gapless/output-device playback will require an on-demand mpv download)."
}
# -- onedir build -------------------------------------------------------------
Push-Location $repoRoot
try {
    & $Python -m PyInstaller quill-beacon.spec --noconfirm --distpath dist --workpath build
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
} finally {
    Pop-Location
}
$appDir = Join-Path $repoRoot "dist\QuillBeacon"
if (-not (Test-Path (Join-Path $appDir "QuillBeacon.exe"))) {
    throw "Onedir build did not produce QuillBeacon.exe"
}

# -- stage the optional libmpv engine (GPL license texts alongside) -----------
if ($stageMpv) {
    $mpvDir = Join-Path $appDir "tools\mpv"
    New-Item -ItemType Directory -Force $mpvDir | Out-Null
    Copy-Item (Join-Path $LibmpvDir "libmpv-2.dll") $mpvDir -Force
    Get-ChildItem $LibmpvDir -File | Where-Object { $_.Extension -eq ".txt" } | ForEach-Object {
        Copy-Item $_.FullName $mpvDir -Force
    }
}

# -- stage docs (Help > User Guide / PRD; prefers pre-rendered .html) ----------
$docsDir = Join-Path $appDir "docs"
New-Item -ItemType Directory -Force $docsDir | Out-Null
# The licences (quill/tools/build_third_party_notices.py) sit beside the
# program in every artifact, where Help > About > Licences and Notices looks.
foreach ($legal in @("THIRD-PARTY-NOTICES.txt", "LICENSE.txt")) {
    Copy-Item (Join-Path $repoRoot $legal) $appDir -Force
}
Get-ChildItem (Join-Path $repoRoot "docs") -File | ForEach-Object { Copy-Item $_.FullName $docsDir -Force }
Copy-Item (Join-Path $repoRoot "README.md") (Join-Path $appDir "README-QuillBeacon.md") -Force

# -- portable zip (adds the data\ folder = portable-mode evidence) ------------
$dataDir = Join-Path $appDir "data"
New-Item -ItemType Directory -Force $dataDir | Out-Null
Set-Content (Join-Path $dataDir "README.txt") @"
This folder makes QuillBeacon portable: your library, captures, and settings
live here, right next to the app, so the whole thing travels on a stick.
Delete this folder and the app uses %APPDATA%\QuillBeacon instead.
"@
# -- code signing (payload) ---------------------------------------------------
# Sign every exe/dll in the app BEFORE it is zipped or embedded in the installer.
# Opt-in via -Sign / QUILL_SIGN; a no-op otherwise.
$signer = Join-Path $QuillRepo "scripts\code_signing.py"
& $Python $signer sign-build $appDir --label "beacon payload"
if ($LASTEXITCODE -ne 0) { throw "Code signing (payload) failed." }

# Give the portable copy its own version (quill.core.app_version): the
# shared runtime's constant is not this app's once a sibling is ahead.
Set-Content -LiteralPath (Join-Path $appDir "quill-app-version.ini") -Value "[app]`r`nversion=$version`r`nversion_build=$version+$build" -Encoding ascii

$zipPath = Join-Path $repoRoot "dist\Quill-Beacon-Portable-$version.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
# Every shipped .md leaves with its .html and .epub (scripts\complete_docs_folder.py).
Complete-QuillDocsFolders -Python $Python -Root (Join-Path (Split-Path -Parent $PSScriptRoot) "dist") -QuillRepo $QuillRepo
# Windows' own tar, not Compress-Archive, whose entry names use backslashes under
# Windows PowerShell 5.1 (unzippers then flatten the folder; QUILL Scan, 2026-12-08).
& "$env:SystemRoot\System32\tar.exe" -a -c -f $zipPath -C (Split-Path -Parent $appDir) (Split-Path -Leaf $appDir)
if ($LASTEXITCODE -ne 0) { throw "Could not make the portable ZIP." }
# The installed flavor must NOT carry the data folder (it would flip the
# installed copy into portable mode), so remove it before the installer runs.
Remove-Item $dataDir -Recurse -Force

# -- shared-runtime installer --------------------------------------------------
# Beacon now consumes the shared QuillVille Runtime like Radio, Weather,
# Studio and Inkwell (2026-08-18): quill.apps.beacon already lives in the
# shared quill package, so the installed app is a native launcher + docs.
# Setup-Shared supersedes the old self-contained Setup -- same AppId, so it
# upgrades it in place. The onedir above remains the Portable zip's payload.
$innoSign = @()
if ($env:QUILL_SIGN -eq "1") {
    $innoSign = @("/DSign", "/Squilltrusted=`$q$Python`$q `$q$signer`$q sign `$f")
}
$sharedRuntimeDist = Join-Path $repoRoot "..\runtime\dist\QuillVilleRuntime"
if (-not (Test-Path (Join-Path $sharedRuntimeDist "QuillVilleRuntime.exe"))) {
    Push-Location (Join-Path $repoRoot "..\runtime")
    try {
        & (Join-Path $repoRoot "..\runtime\build_runtime.ps1") -Python $Python
        if ($LASTEXITCODE -ne 0) { throw "Shared QuillVille Runtime build failed." }
    } finally { Pop-Location }
}
# Beacon declares no media components; the runtime dist is a communal work
# area, so strip anything a media app's build left staged there.
foreach ($tool in @("ffmpeg", "mpv")) {
    $staged = Join-Path $sharedRuntimeDist "tools\$tool"
    if (Test-Path $staged) {
        Remove-Item $staged -Recurse -Force
        Write-Host "Stripped staged $tool from the runtime payload (Beacon declares no media tools)."
    }
}
$launcherDir = Join-Path $repoRoot "dist\QuillBeacon-shared"
& $Python (Join-Path $QuillRepo "scripts\build_native_launcher.py") --product beacon --out $launcherDir
if ($LASTEXITCODE -ne 0) { throw "Native launcher build failed." }
New-Item -ItemType Directory -Force (Join-Path $launcherDir "docs") | Out-Null
Copy-Item (Join-Path $appDir "docs\*") (Join-Path $launcherDir "docs") -Recurse -Force
& $Python $signer sign-build $sharedRuntimeDist $launcherDir --label "beacon shared payload"
if ($LASTEXITCODE -ne 0) { throw "Code signing (shared payload) failed." }
# Every shipped .md leaves with its .html and .epub (scripts\complete_docs_folder.py).
Complete-QuillDocsFolders -Python $Python -Root (Join-Path (Split-Path -Parent $PSScriptRoot) "dist") -QuillRepo $QuillRepo
& $Iscc @innoSign "/dAppVersion=$version" "/dAppBuild=$build" "/dAppFileVersion=$fileVersion" (Join-Path $repoRoot "installer\quill-beacon-shared.iss") "/O$(Join-Path $repoRoot 'dist')"
if ($LASTEXITCODE -ne 0) { throw "ISCC (Setup-Shared) failed with exit code $LASTEXITCODE" }

Write-Host ""
Write-Host "Release artifacts in $(Join-Path $repoRoot 'dist'):"
Get-ChildItem (Join-Path $repoRoot "dist") -File | ForEach-Object {
    Write-Host ("  {0}  {1:N1} MB" -f $_.Name, ($_.Length / 1MB))
}
