# Builds the full QuillVille installer and portable ZIP from one onedir build:
#
#   dist\QuillVille\                            the staged app folder
#   dist\Quill-QuillVille-Portable-<ver>.zip    portable (with its data\ folder)
#   dist\Quill-QuillVille-Setup-<ver>.exe       system installer
#
# Usage:
#   .\scripts\build_release.ps1 [-Python <python.exe>] [-Iscc <path>]
#                               [-SkipSharedRuntime] [-SkipPublishedCheck]
#                               [-DevVersion <ver>] [-Build <n>] [-Sign]
#
# QuillVille is a small app: a list of apps, a downloader and an installer
# runner. No ffmpeg, no mpv, no media/AI stacks -- so there is nothing to stage
# under its own tools\. Pass -SkipSharedRuntime to reuse a runtime another app
# already built. It is versioned and released on its own (tag quill-quillville-v).
# Everything is bundled; the installer and zip perform no downloads.

# Every path below defaults to "" and is resolved from the checkout itself, so a
# clone builds on any machine. Hardcoded D:\ defaults used to make this script
# runnable on exactly one computer.
param(
    [string]$Python = "",
    # QuillVille bundles neither ffmpeg nor mpv, and the shared QuillVille
    # Runtime no longer bundles them either -- the apps that declare them
    # (Radio, Cast, Studio) stage them in themselves. Both switches are accepted
    # so a family build command passing them keeps working; they are unused.
    [string]$FfmpegDir = "",
    [string]$LibmpvDir = "",
    [string]$Iscc = "",
    [string]$QuillRepo = "",
    [switch]$SkipSharedRuntime,
    # A Dev build, or one app of a joint release whose sibling check
    # build-quill-apps.ps1 already ran once for every app (GATE-SIBVER).
    [switch]$SkipPublishedCheck,
    [string]$DevVersion = "",
    [int]$Build = 0,
    [switch]$Sign
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$version = "1.2.0"
if ($DevVersion) { $version = $DevVersion }

# Authenticode code signing is opt-in (docs/code-signing.md). -Sign turns it on
# for this run via QUILL_SIGN, read by QUILL\scripts\code_signing.py. Without it
# the sign-build steps below are no-ops, so a plain build is unchanged.
if ($Sign) { $env:QUILL_SIGN = "1" }

# -- resolve the toolchain ----------------------------------------------------
# standalone\quillville -> standalone -> the QUILL checkout root.
if (-not $QuillRepo) {
    $QuillRepo = Split-Path -Parent (Split-Path -Parent $repoRoot)
}
# The interpreter/ISCC resolution this script used to carry privately now
# lives in scripts\BuildEnv.ps1, shared by every standalone build script so the
# seven copies stop drifting apart.
. (Join-Path $QuillRepo "scripts\BuildEnv.ps1")
$QuillRepo = Resolve-QuillRepo -Preferred $QuillRepo
$Python = Resolve-QuillPython -Preferred $Python -QuillRepo $QuillRepo
$Iscc = Resolve-QuillIscc -Preferred $Iscc

# The build number: -Build, else the next one after the newest tag published
# for $version. It must equal the app's build constant in source, which the
# runtime carries; the installer records it and Windows shows X.Y.Z.B.
$build, $fileVersion = Resolve-QuillReleaseBuild -QuillRepo $QuillRepo -Python $Python -App "quillville" -Version $version -Build $Build -Dev:([bool]$DevVersion) -OfflineOk:$SkipPublishedCheck

# Beta and Dev builds are never code-signed (owner decision 2026-10-04). For a
# -dev, -alpha, -beta or -rc version, or a Dev build, this says so in one line
# and switches -Sign off for the whole build, Inno's /DSign included; a
# final-numbered build (a Stable candidate) signs as before. The rule is
# scripts\code_signing.py build-decision; see docs\code-signing.md.
$null = Resolve-QuillSigning -QuillRepo $QuillRepo -Python $Python -Version $version -Dev:([bool]$DevVersion)
Assert-QuillSiblingVersions -QuillRepo $QuillRepo -Python $Python -Releasing @("quillville") -Skip:$SkipPublishedCheck

# -- render docs (html + epub from the markdown source) -----------------------
& (Join-Path $PSScriptRoot "render_docs.ps1")

# -- no feedback token (2026-09-26) ------------------------------------------
# Builds used to generate and embed a bundled GitHub "feedback token" here. No
# QuillVille build does any more: all feedback goes to support@community-access.org
# by email, so there is no credential to ship. -TokenFile and -SkipToken went with
# it. The shared runtime spec (..\runtime\quillville-runtime.spec) excludes
# quill._feedback_token and refuses to freeze it or
# feedback_hub (scripts\check_no_credentials.py), so a stale gitignored copy in
# the checkout can no longer ride along.

# -- shared QuillVille Runtime (the onedir the per-app installer ships) -----
# The shared runtime at ..\..\runtime\dist\QuillVilleRuntime\ is what the
# per-app installer (quill-quillville.iss) installs into
# %LOCALAPPDATA%\QuillVille\Runtime\3.14\ on first use. It no longer carries
# ffmpeg or libmpv, so this is a plain runtime build with nothing to stage.
$sharedRuntimeDist = Join-Path $repoRoot "..\runtime\dist\QuillVilleRuntime"
if ($SkipSharedRuntime -and (Test-Path (Join-Path $sharedRuntimeDist "QuillVilleRuntime.exe"))) {
    Write-Host "Reusing existing shared runtime at $sharedRuntimeDist (--SkipSharedRuntime)."
} else {
    # Nothing is staged into the runtime here, and that is the point.
    # QuillVille declares no components, so it contributes no ffmpeg, no
    # ffprobe and no libmpv. Staging is opt-in (scripts\StageMediaTools.ps1),
    # so there is no per-app exclusion list to keep in step.
    Push-Location (Join-Path $repoRoot "..\runtime")
    try {
        & (Join-Path $repoRoot "..\runtime\build_runtime.ps1") -Python $Python
        if ($LASTEXITCODE -ne 0) { throw "Shared QuillVille Runtime build failed." }
    } finally {
        Pop-Location
    }
}

# -- portable bundle (self-contained, genuine embeddable runtime) -------------
# NOT a PyInstaller onedir and NOT a stamped pythonw.exe. See build_portable.py
# and docs/design/native-launcher-2026-07-24.md: genuine unmodified
# python.exe/pythonw.exe + the native C launcher (QuillVille.exe) spawning
# `pythonw.exe -m quill.apps.quillville`. QuillVille is small -- no ffmpeg/mpv/engines.
$appDir = Join-Path $repoRoot "dist\QuillVille"
& $Python (Join-Path $QuillRepo "standalone\studio\scripts\build_portable.py") `
    --product quillville `
    --out $appDir `
    --source-root $QuillRepo `
    --version $version
if ($LASTEXITCODE -ne 0) { throw "Portable bundle build failed." }
if (-not (Test-Path (Join-Path $appDir "QuillVille.exe"))) {
    throw "Portable build did not produce the native QuillVille.exe launcher."
}
if (-not (Test-Path (Join-Path $appDir "pythonw.exe"))) {
    throw "Portable build did not stage the genuine pythonw.exe interpreter."
}

# -- the Emergency Removal Tool (Tools > Emergency Removal) -------------------
# QuillVille ships the family's removal tool beside its program, as
# tools\QuillRemovalTool.ps1, and refuses to start a copy that is not signed by
# the family (quill\core\quillville\removal_tool.py). The copy staged is the
# Authenticode-signed one the site serves (docs\site\tools\), so every build
# carries a signed tool -- a Beta, which is never code-signed, included. The
# drift check first: a site copy older than tools\QuillRemovalTool.ps1 fails
# the build rather than shipping yesterday's tool
# (scripts\sign_removal_tool.py; python scripts\sign_removal_tool.py sign
# refreshes it).
& $Python (Join-Path $QuillRepo "scripts\sign_removal_tool.py") check
if ($LASTEXITCODE -ne 0) { throw "The signed Emergency Removal Tool on the site is stale; run scripts\sign_removal_tool.py sign." }
$removalTool = Join-Path $appDir "tools\QuillRemovalTool.ps1"
New-Item -ItemType Directory -Force (Split-Path -Parent $removalTool) | Out-Null
Copy-Item -LiteralPath (Join-Path $QuillRepo "docs\site\tools\QuillRemovalTool.ps1") -Destination $removalTool -Force

# -- code signing (payload) ---------------------------------------------------
# Sign every exe/dll in the shared runtime and the portable app BEFORE they are
# zipped or embedded in the installer. Opt-in via -Sign / QUILL_SIGN; else no-op.
# The removal tool is named on its own (a directory walk signs only *.exe and
# *.dll): with -Sign it is signed again here, with a fresh timestamp; without
# it, it keeps the site copy's signature.
$signer = Join-Path $QuillRepo "scripts\code_signing.py"
& $Python $signer sign-build $sharedRuntimeDist $appDir $removalTool --label "quillville payload"
if ($LASTEXITCODE -ne 0) { throw "Code signing (payload) failed." }

# Give the portable copy its own version (quill.core.app_version): the
# shared runtime's constant is not this app's once a sibling is ahead.
Set-Content -LiteralPath (Join-Path $appDir "quill-app-version.ini") -Value "[app]`r`nversion=$version`r`nversion_build=$version+$build" -Encoding ascii

$zipPath = Join-Path $repoRoot "dist\Quill-QuillVille-Portable-$version.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
Write-Host "Compressing portable bundle -> $zipPath ..."
# Every shipped .md leaves with its .html and .epub (scripts\complete_docs_folder.py).
Complete-QuillDocsFolders -Python $Python -Root (Join-Path (Split-Path -Parent $PSScriptRoot) "dist") -QuillRepo $QuillRepo
# Windows' own tar, not Compress-Archive, whose entry names use backslashes under
# Windows PowerShell 5.1 (unzippers then flatten the folder; QUILL Scan, 2026-12-08).
Remove-QuillPruneMarkers -AppDir $appDir
& "$env:SystemRoot\System32\tar.exe" -a -c -f $zipPath -C (Split-Path -Parent $appDir) (Split-Path -Leaf $appDir)
if ($LASTEXITCODE -ne 0) { throw "Could not make the portable ZIP." }

# -- strip staged media tools from the runtime payload -----------------------
# QuillVille declares no media components, but the shared runtime dist is a
# COMMUNAL work area: a media app's build (Radio, Studio, Cast) stages
# ffmpeg/libmpv into its tools\ and leaves them there. Packed wholesale, they
# would cost this installer 304 MB for tools QuillVille can never call.
# Stripping here makes build order irrelevant; a media app's own build
# re-stages what it declares every time.
foreach ($tool in @("ffmpeg", "mpv")) {
    $staged = Join-Path $sharedRuntimeDist "tools\$tool"
    if (Test-Path $staged) {
        Remove-Item $staged -Recurse -Force
        Write-Host "Stripped staged $tool from the runtime payload (QuillVille declares no media tools)."
    }
}

# -- installer (Inno signs Setup.exe + the uninstaller when signing is on) ----
# When QUILL_SIGN=1, pass /DSign plus the /Squilltrusted sign-command mapping so
# the .iss SignTool/SignedUninstaller directives activate ($q -> ", $f -> file).
# Without it, $innoSign is empty and the build compiles unsigned.
$innoSign = @()
if ($env:QUILL_SIGN -eq "1") {
    $innoSign = @("/DSign", "/Squilltrusted=`$q$Python`$q `$q$signer`$q sign `$f")
}
# Every shipped .md leaves with its .html and .epub (scripts\complete_docs_folder.py).
Complete-QuillDocsFolders -Python $Python -Root (Join-Path (Split-Path -Parent $PSScriptRoot) "dist") -QuillRepo $QuillRepo
& $Iscc @innoSign "/dAppVersion=$version" "/dAppBuild=$build" "/dAppFileVersion=$fileVersion" (Join-Path $repoRoot "installer\quill-quillville.iss") "/O$(Join-Path $repoRoot 'dist')"
if ($LASTEXITCODE -ne 0) { throw "ISCC failed with exit code $LASTEXITCODE" }


Write-Host ""
Write-Host "Release artifacts in $(Join-Path $repoRoot 'dist'):"
Get-ChildItem (Join-Path $repoRoot "dist") -File | ForEach-Object {
    Write-Host ("  {0}  {1:N1} MB" -f $_.Name, ($_.Length / 1MB))
}
