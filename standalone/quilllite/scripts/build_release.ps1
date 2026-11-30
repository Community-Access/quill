# Builds every QUILL Lite release artifact from one onedir build:
#
#   dist\QuillLite\                        the staged app folder
#   dist\QuillLite-Portable-<ver>.zip      portable (with its data\ folder)
#   dist\QuillLite-Setup-Shared-<ver>.exe  the installer (bundles the runtime)
#
# TWO artifacts, not four (2026-09-15). QUILL Lite used to publish the thin
# "Lite" installer and the launcher-only Companion zip as well, and both were
# wrong for THIS product. The Companion zip installs nothing, so it binds to
# whatever shared runtime is already on the machine -- including one built
# before QUILL Lite existed, which fails at launch with "No module named
# quill.apps.lite" and cannot self-heal, because the bootstrap only fires when
# NO runtime resolves and a stale one resolves fine. The thin installer traded
# a 114 MB download for a 110 MB first-launch download plus a network
# dependency, on the one app people install BECAUSE they have nothing else --
# so the runtime is usually absent and the saving is notional. And it was
# called Lite twice.
#
# Retiring them is safe for anyone already on one: both installers share an
# AppId, so the full one upgrades a thin install in place, and the updater
# falls through to an installable asset when a release publishes none for the
# running edition (core/updates.py::_pick_app_asset). The other eight apps are
# unchanged and still ship all four.
#
# Usage:
#   .\scripts\build_release.ps1 [-Python <python.exe>] [-Iscc <path>]
#                               [-SkipSharedRuntime] [-Sign]
#
# QUILL Lite uses ffmpeg (and ffprobe) for one command, WordPress > More Media
# > Make a Listening Version, which turns the recorded speech into an MP3
# (2026-11-23). It stages the same pinned copy Radio and QUILL ship: into the
# shared runtime's tools\ffmpeg for the installer, and into the portable's own
# tools\ffmpeg. -FfmpegDir picks a vetted directory; without it the pinned
# build\deps\ffmpeg is used. It uses no libmpv; -LibmpvDir is still accepted
# so an existing build command keeps working, and is unused.
# It also uses five of the shared runtime's tools (Copilot, Codex, Node.js, the
# language servers and WordPress Playground): the installer gets them from the
# runtime, and the portable zip carries its own copy in tools\, staged from the
# same pinned build\deps cache (quill\core\lite\portable_needs.py says which
# and why). Pass -SkipSharedRuntime to reuse a runtime another app already
# built. Everything is bundled; the installer and the zip perform no downloads.

param(
    [string]$Python = "",
    # A vetted ffmpeg directory (ffmpeg.exe, ffprobe.exe); default: the pinned
    # build\deps\ffmpeg from scripts\fetch_build_deps.py. libmpv is unused.
    [string]$FfmpegDir = "",
    [string]$LibmpvDir = "",
    [string]$Iscc = "",
    [string]$QuillRepo = "",
    [switch]$SkipSharedRuntime,
    [switch]$SkipPublishedCheck,
    # A Dev build's version (dev-builds.yml): 3.3.0-dev.20261003.1. Release
    # builds never pass it; the literal below stays the app's real version.
    [string]$DevVersion = "",
    [int]$Build = 0,
    [switch]$Sign
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$version = "2.0.0"
if ($DevVersion) { $version = $DevVersion }

# Authenticode code signing is opt-in (docs/code-signing.md). -Sign turns it on
# for this run via QUILL_SIGN, read by QUILL\scripts\code_signing.py. Without it
# the sign-build steps below are no-ops, so a plain build is unchanged.
if ($Sign) { $env:QUILL_SIGN = "1" }

# -- resolve the toolchain ----------------------------------------------------
# standalone\quilllite -> standalone -> the QUILL checkout root.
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
$build, $fileVersion = Resolve-QuillReleaseBuild -QuillRepo $QuillRepo -Python $Python -App "quilllite" -Version $version -Build $Build -Dev:([bool]$DevVersion) -OfflineOk:$SkipPublishedCheck

# Beta and Dev builds are never code-signed (owner decision 2026-10-04). For a
# -dev, -alpha, -beta or -rc version, or a Dev build, this says so in one line
# and switches -Sign off for the whole build, Inno's /DSign included; a
# final-numbered build (a Stable candidate) signs as before. The rule is
# scripts\code_signing.py build-decision; see docs\code-signing.md.
$null = Resolve-QuillSigning -QuillRepo $QuillRepo -Python $Python -Version $version -Dev:([bool]$DevVersion)

# GATE-SIBVER (2026-09-30): the runtime this build ships carries every app's
# version constant, so no sibling may be ahead of its published release here.
Assert-QuillSiblingVersions -QuillRepo $QuillRepo -Python $Python -Releasing @("quilllite") -Skip:$SkipPublishedCheck

# -- render docs (html + epub from the markdown source) -----------------------
& (Join-Path $PSScriptRoot "render_docs.ps1") -Python $Python

# -- no feedback token (2026-09-26) ------------------------------------------
# This build used to generate and embed the bundled GitHub "feedback token", and
# a public release FAILED without one. It no longer does either: every piece of
# feedback from QUILL Lite -- Get Help from Support -- goes
# to support@community-access.org through the reader's own mail program, and
# nothing is filed as a GitHub issue, so there is no credential to ship.
# -TokenFile and -SkipToken were removed with it; nothing else here used them.
# No build regenerates quill\_feedback_token.py now, and the shared runtime spec
# (..\runtime\quillville-runtime.spec) excludes it and
# refuses to freeze it or feedback_hub (scripts\check_no_credentials.py), so
# a stale gitignored copy left in the checkout can no longer ride along.

# -- shared QuillVille Runtime (the onedir the per-app installer ships) -----
# The shared runtime at ..\..\runtime\dist\QuillVilleRuntime\ is what the
# per-app installer (quill-lite.iss) installs into
# %LOCALAPPDATA%\QuillVille\Runtime\3.14\ on first use. It no longer carries
# ffmpeg or libmpv, so this is a plain runtime build with nothing to stage.
$sharedRuntimeDist = Join-Path $repoRoot "..\runtime\dist\QuillVilleRuntime"
if ($SkipSharedRuntime -and (Test-Path (Join-Path $sharedRuntimeDist "QuillVilleRuntime.exe"))) {
    Write-Host "Reusing existing shared runtime at $sharedRuntimeDist (--SkipSharedRuntime)."
} else {
    # Nothing is staged into the runtime here, and that is the point. QUILL Lite
    # declares no components, so it contributes no ffmpeg, no ffprobe and no
    # libmpv -- 304 MB, 41% of what this installer used to carry, for tools it
    # can never call. Staging is opt-in (scripts\StageMediaTools.ps1), so there
    # is no per-app exclusion list to keep in step.
    #
    # This also retires an ordering dependency nothing documented: build_runtime
    # used to refuse to run without a vetted ffmpeg AND libmpv directory, so
    # every QUILL Lite build failed unless some other app had already produced the
    # runtime, and the -FfmpegDir the caller reached for was silently swallowed
    # into $args.
    Push-Location (Join-Path $repoRoot "..\runtime")
    try {
        & (Join-Path $repoRoot "..\runtime\build_runtime.ps1") -Python $Python
        if ($LASTEXITCODE -ne 0) { throw "Shared QuillVille Runtime build failed." }
    } finally {
        Pop-Location
    }
}

# -- the runtime must actually contain this app -------------------------------
# Compiling and installing are not evidence that the thing runs. The shared
# runtime carries its OWN frozen copy of the quill package, so a runtime built
# before QUILL Lite existed does not contain quill.apps.lite -- and the installer
# compiles, installs, and then fails on first launch with "No module named
# quill.apps.lite". That shipped once, on 2026-09-08, because -SkipSharedRuntime
# reused a runtime from three weeks earlier. One import is the cheapest check
# that catches it, and it runs whether or not the runtime was rebuilt here.
Assert-QuillRuntimeHasModule -RuntimeDir $sharedRuntimeDist -Module "quill.apps.lite" -ProbeArgs "--check"

# -- ffmpeg (Make a Listening Version), in both downloads ---------------------
# quill.apps.lite REQUIRED_COMPONENTS = ("ffmpeg",), so QUILL Lite stages it the
# way Radio and Cast do: the pinned, SHA-256-verified copy from
# scripts\fetch_build_deps.py (never PATH), into the shared runtime for the
# installer (quilllite.iss sets ToolFfmpeg) and into the portable below.
if (-not $FfmpegDir) {
    & $Python (Join-Path $QuillRepo "scripts\fetch_build_deps.py") --only ffmpeg
    if ($LASTEXITCODE -ne 0) { throw "Could not stage ffmpeg (see scripts/fetch_build_deps.py)." }
    $FfmpegDir = Join-Path $QuillRepo "build\deps\ffmpeg"
}
if (-not (Test-Path (Join-Path $FfmpegDir "ffmpeg.exe"))) {
    throw "ffmpeg.exe not found in -FfmpegDir '$FfmpegDir'."
}
if (-not (Test-Path (Join-Path $FfmpegDir "ffprobe.exe"))) {
    throw "ffprobe.exe not found in -FfmpegDir '$FfmpegDir' (it measures the listening version)."
}
. (Join-Path $QuillRepo "scripts\StageMediaTools.ps1")
Stage-QuillMediaTools -RuntimeDist $sharedRuntimeDist -FfmpegDir $FfmpegDir

# -- dictation models -------------------------------------------------------
# Fetched from sherpa-onnx's releases and checked against the SHA-256 digests
# pinned in quill/core/windows_dictation/engines.py; a mismatch fails the build.
# Staged beside the launcher in both artifacts, never inside the shared
# runtime, which every QuillVille app installs.
$modelsDir = Join-Path $QuillRepo "build\dictation-models"
# The installer also carries the sherpa-onnx package itself: an installed copy
# runs in the shared runtime, which deliberately does not freeze it in. The
# portable zip has it in its own site-packages (the live-dictation group).
$dictationPython = Join-Path $QuillRepo "build\dictation-python"
& $Python (Join-Path $QuillRepo "scripts\fetch_dictation_models.py") --out $modelsDir --package-out $dictationPython
if ($LASTEXITCODE -ne 0) { throw "Dictation models are missing or failed verification." }

# -- the runtime tools the portable carries too -------------------------------
# The same pinned, verified cache stage_runtime_tools.ps1 fills the shared
# runtime from; a component already complete there is not fetched again, so
# after a runtime build this only checks. build_portable.py fails if any is
# missing, and its list must match this one (test_lite_portable_needs.py).
$portableTools = @("codex", "copilot", "language-servers", "nodejs", "wp-playground-cli")
$fetchArgs = @()
foreach ($tool in $portableTools) { $fetchArgs += @("--only", $tool) }
& $Python (Join-Path $QuillRepo "scripts\fetch_build_deps.py") @fetchArgs
if ($LASTEXITCODE -ne 0) { throw "Could not stage the portable's runtime tools (see scripts/fetch_build_deps.py)." }

# -- portable bundle (self-contained, genuine embeddable runtime) -------------
# NOT a PyInstaller onedir and NOT a stamped pythonw.exe. See build_portable.py
# and docs/design/native-launcher-2026-07-24.md: genuine unmodified
# python.exe/pythonw.exe + the native C launcher (QuillLite.exe) spawning
# `pythonw.exe -m quill.apps.lite`. ffmpeg and the runtime tools above go in
# its tools\; no mpv and no speech engines.
$appDir = Join-Path $repoRoot "dist\QuillLite"
& $Python (Join-Path $QuillRepo "standalone\studio\scripts\build_portable.py") `
    --product quilllite `
    --out $appDir `
    --source-root $QuillRepo `
    --ffmpeg-dir $FfmpegDir `
    --version $version
if ($LASTEXITCODE -ne 0) { throw "Portable bundle build failed." }
if (-not (Test-Path (Join-Path $appDir "QuillLite.exe"))) {
    throw "Portable build did not produce the native QuillLite.exe launcher."
}
# The installer ships its own launcher (with the runtime self-heal URL); the
# portable's has none, so a damaged portable never offers a download.
$installerLauncherDir = Join-Path $repoRoot "dist\QuillLite-installer"
if (-not (Test-Path (Join-Path $installerLauncherDir "QuillLite.exe"))) {
    throw "Portable build did not produce the installer's QuillLite.exe launcher."
}
if (-not (Test-Path (Join-Path $appDir "pythonw.exe"))) {
    throw "Portable build did not stage the genuine pythonw.exe interpreter."
}
# Beside QuillLite.exe, where quill.core.windows_dictation.engines looks first
# (QUILL_APP_ROOT is the portable folder). After the inventory gate above, which
# counts the Python payload rather than the data beside it.
$portableModels = Join-Path $appDir "dictation-models"
if (Test-Path $portableModels) { Remove-Item $portableModels -Recurse -Force }
Copy-Item $modelsDir $portableModels -Recurse

# FFmpeg ships with its licence: fail here, before anything is zipped or
# compiled, if any ffmpeg.exe in the portable or the runtime payload lacks it.
& $Python (Join-Path $QuillRepo "scripts\check_ffmpeg_notices.py") $appDir $sharedRuntimeDist
if ($LASTEXITCODE -ne 0) { throw "A bundle ships ffmpeg.exe without its licence notices." }

# -- code signing (payload) ---------------------------------------------------
# Sign every exe/dll in the shared runtime and the portable app BEFORE they are
# zipped or embedded in the installer. Opt-in via -Sign / QUILL_SIGN; else no-op.
$signer = Join-Path $QuillRepo "scripts\code_signing.py"
& $Python $signer sign-build $sharedRuntimeDist $appDir $installerLauncherDir $dictationPython --label "quilllite payload"
if ($LASTEXITCODE -ne 0) { throw "Code signing (payload) failed." }

# Release channels: a portable copy names its own version, as the installer's
# quill-app-version.ini does -- a Dev build's version is not the code constant,
# and the update helper's health check waits for exactly this version to start.
Set-Content -LiteralPath (Join-Path $appDir "quill-app-version.ini") -Value "[app]`r`nversion=$version`r`nversion_build=$version+$build" -Encoding ascii
$zipPath = Join-Path $repoRoot "dist\QuillLite-Portable-$version.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
Write-Host "Compressing portable bundle -> $zipPath ..."
# Every shipped .md leaves with its .html and .epub (scripts\complete_docs_folder.py).
Complete-QuillDocsFolders -Python $Python -Root (Join-Path (Split-Path -Parent $PSScriptRoot) "dist") -QuillRepo $QuillRepo
Compress-Archive -Path $appDir -DestinationPath $zipPath

# -- strip staged libmpv from the runtime payload -----------------------------
# The shared runtime dist is a COMMUNAL work area: a media app's build (Radio,
# Studio, Converter) stages libmpv into its tools\ and leaves it there. Packed
# wholesale, it costs this installer 110 MB for a player QUILL Lite never
# calls -- the 2026-08-18 rebuild shipped exactly that because it ran after
# Radio's. ffmpeg stays: QUILL Lite declares it (staged above) since
# 2026-11-23, and quilllite.iss packs only what ToolFfmpeg names.
foreach ($tool in @("mpv")) {
    $staged = Join-Path $sharedRuntimeDist "tools\$tool"
    if (Test-Path $staged) {
        Remove-Item $staged -Recurse -Force
        Write-Host "Stripped staged $tool from the runtime payload (QUILL Lite does not declare it)."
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
& $Iscc @innoSign "/dAppVersion=$version" "/dAppBuild=$build" "/dAppFileVersion=$fileVersion" (Join-Path $repoRoot "installer\quilllite.iss") "/O$(Join-Path $repoRoot 'dist')"
if ($LASTEXITCODE -ne 0) { throw "ISCC failed with exit code $LASTEXITCODE" }

Write-Host ""
Write-Host "Release artifacts in $(Join-Path $repoRoot 'dist'):"
Get-ChildItem (Join-Path $repoRoot "dist") -File | ForEach-Object {
    Write-Host ("  {0}  {1:N1} MB" -f $_.Name, ($_.Length / 1MB))
}
