# Builds the shared installer and portable QUILL Player release artifacts:
#
#   dist\QuillPlayer\                          the staged portable folder
#   dist\Quill-Player-Portable-<ver>.zip       portable (with its data\ folder)
#   dist\Quill-Player-Setup-Shared-<ver>.exe   shared installer
#
# Usage:
#   .\scripts\build_release.ps1 [-Python <python.exe>] [-Iscc <path>]
#                               [-LibmpvDir <dir>] [-SkipSharedRuntime]
#                               [-SkipPublishedCheck] [-Build <n>] [-Sign]
#
# QUILL Player (Quill Media Player before 1.0) got its own installer on
# 2026-12-15 (owner decision). It is
# packaged exactly like Quill Weather (per-app C launcher + docs, the program in
# the shared QuillVille Runtime), plus the one media tool it declares: libmpv,
# the engine for audio effects, gapless playback and wider format reach
# (quill.apps.player OPTIONAL_COMPONENTS = ("mpv",); the PRD bundles it). It is
# staged into the shared runtime's tools\mpv for the installer and into the
# portable's tools\mpv, from QUILL's pinned, SHA-256-verified pack. No ffmpeg:
# the player declares none. Neither artifact downloads anything.

# Every path below defaults to "" and is resolved from the checkout itself, so a
# clone builds on any machine.
param(
    [string]$Python = "",
    [string]$LibmpvDir = "",
    [string]$Iscc = "",
    [string]$QuillRepo = "",
    [switch]$SkipSharedRuntime,
    [switch]$SkipPublishedCheck,
    [string]$DevVersion = "",
    [int]$Build = 0,
    [switch]$Sign,
    [switch]$EnableExplorerBatch
)

$ErrorActionPreference = "Stop"
# The native Explorer COM server is under Windows acceptance review.
if ($EnableExplorerBatch -and -not $DevVersion) { throw "Explorer batch helper is developer-build only pending native acceptance." }
$repoRoot = Split-Path -Parent $PSScriptRoot
$version = "1.1.0"
if ($DevVersion) { $version = $DevVersion }

# Authenticode code signing is opt-in (docs/code-signing.md). -Sign turns it on
# for this run via QUILL_SIGN, read by QUILL\scripts\code_signing.py. Without it
# the sign-build steps below are no-ops, so a plain build is unchanged. It must
# come before the signing decision below, which clears QUILL_SIGN for a Dev or
# Beta build.
if ($Sign) { $env:QUILL_SIGN = "1" }

# -- resolve the toolchain ----------------------------------------------------
# standalone\player -> standalone -> the QUILL checkout root.
if (-not $QuillRepo) {
    $QuillRepo = Split-Path -Parent (Split-Path -Parent $repoRoot)
}
. (Join-Path $QuillRepo "scripts\BuildEnv.ps1")
$QuillRepo = Resolve-QuillRepo -Preferred $QuillRepo
$Python = Resolve-QuillPython -Preferred $Python -QuillRepo $QuillRepo
$Iscc = Resolve-QuillIscc -Preferred $Iscc

# The build number: -Build, else the next one after the newest tag published
# for $version. It must equal the app's build constant in source (_BUILD in
# quill\apps\player.py), which the runtime carries; the installer records it
# and Windows shows X.Y.Z.B.
$build, $fileVersion = Resolve-QuillReleaseBuild -QuillRepo $QuillRepo -Python $Python -App "player" -Version $version -Build $Build -Dev:([bool]$DevVersion) -OfflineOk:$SkipPublishedCheck

# Beta and Dev builds are never code-signed (owner decision 2026-10-04); a
# final-numbered build signs as before. See docs\code-signing.md.
$null = Resolve-QuillSigning -QuillRepo $QuillRepo -Python $Python -Version $version -Dev:([bool]$DevVersion)
Assert-QuillSiblingVersions -QuillRepo $QuillRepo -Python $Python -Releasing @("player") -Skip:$SkipPublishedCheck

# -- the version is one number ---------------------------------------------
# The app's _VERSION, this script's $version and the .iss fallback must agree,
# or Check for Updates compares against the wrong number.
$appSource = Get-Content -Raw (Join-Path $QuillRepo "quill/apps/player.py")
if ($appSource -notmatch '(?m)^_VERSION\s*=\s*"([^"]+)"') {
    throw "Could not read _VERSION from quill/apps/player.py."
}
if (-not $DevVersion -and $Matches[1] -ne $version) {
    throw "quill/apps/player.py says $($Matches[1]) but this script builds $version -- bump them together."
}

# -- render docs (html + epub from the markdown source) -----------------------
& (Join-Path $PSScriptRoot "render_docs.ps1")

# -- libmpv to bundle ----------------------------------------------------------
# SECURITY: copied verbatim into the release, so never the user-writable
# %APPDATA%\Quill\engine-packs\mpv copy; absent an explicit vetted directory,
# QUILL's pinned, SHA-256-verified pack (scripts/fetch_build_deps.py).
if (-not $LibmpvDir) {
    Write-Host "Staging libmpv from QUILL's pinned release assets..."
    & $Python (Join-Path $QuillRepo "scripts\fetch_build_deps.py") --only libmpv
    if ($LASTEXITCODE -ne 0) { throw "Could not stage libmpv (see scripts/fetch_build_deps.py)." }
    $LibmpvDir = Join-Path $QuillRepo "build\deps\mpv"
}
if (-not (Test-Path (Join-Path $LibmpvDir "libmpv-2.dll"))) {
    throw "libmpv-2.dll not found in -LibmpvDir '$LibmpvDir'."
}

# -- shared QuillVille Runtime (the onedir the per-app installer ships) -----
$sharedRuntimeDist = Join-Path $repoRoot "..\runtime\dist\QuillVilleRuntime"
if ($SkipSharedRuntime -and (Test-Path (Join-Path $sharedRuntimeDist "QuillVilleRuntime.exe"))) {
    Write-Host "Reusing existing shared runtime at $sharedRuntimeDist (-SkipSharedRuntime)."
} else {
    Push-Location (Join-Path $repoRoot "..\runtime")
    try {
        & (Join-Path $repoRoot "..\runtime\build_runtime.ps1") -Python $Python
        if ($LASTEXITCODE -ne 0) { throw "Shared QuillVille Runtime build failed." }
    } finally {
        Pop-Location
    }
}

# The shared runtime dist is a COMMUNAL work area: another media app's build
# (Radio, Studio, Cast, Converter) stages ffmpeg into its tools\ and leaves it
# there. The player declares no ffmpeg, so strip it -- build order must not
# decide what this installer signs and carries -- and re-stage mpv fresh.
foreach ($tool in @("ffmpeg", "mpv")) {
    $staged = Join-Path $sharedRuntimeDist "tools\$tool"
    if (Test-Path $staged) {
        Remove-Item $staged -Recurse -Force
        Write-Host "Stripped staged $tool from the runtime payload."
    }
}
. (Join-Path $QuillRepo "scripts\StageMediaTools.ps1")
Stage-QuillMediaTools -RuntimeDist $sharedRuntimeDist -LibmpvDir $LibmpvDir

# A reused runtime must carry this checkout's player. The installer otherwise
# compiles successfully with stale player code inside it.
Assert-QuillRuntimeHasModule -RuntimeDir $sharedRuntimeDist -Module "quill.apps.player"

# -- portable bundle (self-contained, genuine embeddable runtime) -------------
# NOT a PyInstaller onedir and NOT a stamped pythonw.exe. See build_portable.py
# and docs/design/native-launcher-2026-07-24.md: genuine unmodified
# python.exe/pythonw.exe + the native C launcher (QuillPlayer.exe)
# spawning `pythonw.exe -m quill.apps.player`, with libmpv in tools\mpv.
$appDir = Join-Path $repoRoot "dist\QuillPlayer"
& $Python (Join-Path $QuillRepo "standalone\studio\scripts\build_portable.py") `
    --product player `
    --out $appDir `
    --source-root $QuillRepo `
    --mpv-dir $LibmpvDir `
    --version $version
if ($LASTEXITCODE -ne 0) { throw "Portable bundle build failed." }
foreach ($required in @("QuillPlayer.exe", "pythonw.exe", "tools\mpv\libmpv-2.dll")) {
    if (-not (Test-Path (Join-Path $appDir $required))) {
        throw "Portable build is missing $required."
    }
}
if (-not (Test-Path (Join-Path $repoRoot "dist\QuillPlayer-installer\QuillPlayer.exe"))) {
    throw "Portable build did not produce the separate installer launcher."
}

# -- separately compiled installer-only Explorer helper (developer gate) ------
if ($EnableExplorerBatch) {
    & $Python (Join-Path $QuillRepo "scripts\build_player_explorer.py") --out (Join-Path $repoRoot "dist\QuillPlayer-installer")
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path (Join-Path $repoRoot "dist\QuillPlayer-installer\QuillPlayerExplorer.exe"))) {
        throw "Player Explorer batch helper build failed."
    }
}

# -- code signing (payload) ---------------------------------------------------
# Sign the shared runtime, portable app and separate installer launcher before
# packaging. Opt-in via -Sign / QUILL_SIGN; otherwise this is a no-op.
$signer = Join-Path $QuillRepo "scripts\code_signing.py"
$installerPayload = @((Join-Path $repoRoot "dist\QuillPlayer-installer\QuillPlayer.exe"))
if ($EnableExplorerBatch) { $installerPayload += (Join-Path $repoRoot "dist\QuillPlayer-installer\QuillPlayerExplorer.exe") }
& $Python $signer sign-build $sharedRuntimeDist $appDir @installerPayload --label "player payload"
if ($LASTEXITCODE -ne 0) { throw "Code signing (payload) failed." }

# Give the portable copy the version that the updater expects, including Dev
# versions whose exact string differs from the source's stable constant.
Set-Content -LiteralPath (Join-Path $appDir "quill-app-version.ini") -Value "[app]`r`nversion=$version`r`nversion_build=$version+$build" -Encoding ascii

$zipPath = Join-Path $repoRoot "dist\Quill-Player-Portable-$version.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
Write-Host "Compressing portable bundle -> $zipPath ..."
# Every shipped .md leaves with its .html and .epub (scripts\complete_docs_folder.py).
Complete-QuillDocsFolders -Python $Python -Root (Join-Path (Split-Path -Parent $PSScriptRoot) "dist") -QuillRepo $QuillRepo
# Windows' own tar, not Compress-Archive, whose entry names use backslashes under
# Windows PowerShell 5.1 (unzippers then flatten the folder; QUILL Scan, 2026-12-08).
Remove-QuillPruneMarkers -AppDir $appDir
& "$env:SystemRoot\System32\tar.exe" -a -c -f $zipPath -C (Split-Path -Parent $appDir) (Split-Path -Leaf $appDir)
if ($LASTEXITCODE -ne 0) { throw "Could not make the portable ZIP." }

# -- installer (Inno signs Setup.exe + the uninstaller when signing is on) ----
# When QUILL_SIGN=1, pass /DSign plus the /Squilltrusted sign-command mapping so
# the .iss SignTool/SignedUninstaller directives activate ($q -> ", $f -> file).
# Without it, $innoSign is empty and the build compiles unsigned.
$innoSign = @()
if ($env:QUILL_SIGN -eq "1") {
    $innoSign = @("/DSign", "/Squilltrusted=`$q$Python`$q `$q$signer`$q sign `$f")
}
$explorerDefine = @()
if ($EnableExplorerBatch) { $explorerDefine = @("/dEnableExplorerBatch") }
& $Iscc @innoSign @explorerDefine "/dAppVersion=$version" "/dAppBuild=$build" "/dAppFileVersion=$fileVersion" (Join-Path $repoRoot "installer\quill-player.iss") "/O$(Join-Path $repoRoot 'dist')"
if ($LASTEXITCODE -ne 0) { throw "ISCC failed with exit code $LASTEXITCODE" }

Write-Host ""
Write-Host "Release artifacts in $(Join-Path $repoRoot 'dist'):"
@($zipPath, (Join-Path $repoRoot "dist\Quill-Player-Setup-Shared-$version.exe")) | ForEach-Object {
    $artifact = Get-Item -LiteralPath $_
    Write-Host ("  {0}  {1:N1} MB" -f $artifact.Name, ($artifact.Length / 1MB))
}
