# Build on a native Windows host using a wheel produced by quillscan-pagescan.yml.
param([string]$Python = "python", [string]$Iscc = "iscc",
      [string]$Wheel = $env:QUILL_SCAN_WHEEL, [switch]$SkipPublishedCheck, [switch]$Sign,
      [ValidateSet("stable", "dev")][string]$Channel = "stable", [string]$DevVersion = "")

$ErrorActionPreference = "Stop"
# The nightly Dev build (dev-builds.yml) leaves QUILL Scan out: it needs the native
# PageScan wheel (release_feed_dev.DEV_BUILD_EXCLUDED). Use -Channel dev for an unsigned test build.
if ($DevVersion) { throw "QUILL Scan has no nightly Dev build; use -Channel dev for an unsigned test build." }
if (-not $Wheel) { throw "Pass -Wheel pointing to the verified native PageScan wheel." }
$Wheel = (Resolve-Path $Wheel).Path
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$app = (Resolve-Path "$PSScriptRoot\..").Path
Push-Location $root
try {
    . "$root\scripts\BuildEnv.ps1"
    # The unsigned Dev package tests an existing checkout. It publishes no app.
    # Compare every app (including Scan) with GitHub, rejecting stale versions.
    # A release must additionally advance Scan beyond its published build.
    if ($Channel -eq "dev" -and -not $Sign -and $env:QUILL_SIGN -ne "1") {
        Assert-QuillSiblingVersions -QuillRepo $root -Python $Python -Channel $Channel
    } else {
        Assert-QuillSiblingVersions -QuillRepo $root -Python $Python -Releasing @("quillscan") -Skip:$SkipPublishedCheck -Channel $Channel
    }
    $version = (& $Python -c "from quill.apps.scan_version import VERSION; print(VERSION)").Trim()
    if ($LASTEXITCODE) { throw "Could not read scanner version." }
    if ($Sign) { $env:QUILL_SIGN = "1" }
    # -DevVersion is refused above, so a Dev build here is only ever -Channel dev;
    # carrying it in $DevVersion gives both helpers the family's one Dev switch.
    if ($Channel -eq "dev") { $DevVersion = $version }
    $build, $fileVersion = Resolve-QuillReleaseBuild -QuillRepo $root -Python $Python -App "quillscan" -Version $version -Dev:([bool]$DevVersion) -OfflineOk:$SkipPublishedCheck
    $null = Resolve-QuillSigning -QuillRepo $root -Python $Python -Version $version -Dev:([bool]$DevVersion)
    $arch = (& $Python -c "import platform; print(platform.machine().lower())").Trim()
    if ($arch -ne "amd64") { throw "Initial QUILL Scan builds require Windows x64." }
    & $Python "$PSScriptRoot\verify_pagescan.py" $arch $Wheel
    if ($LASTEXITCODE) { throw "Wheel verification failed." }
    # No venv (system Python only, build scaffolding included). The pins go
    # into a plain folder, and every build step runs the system Python under
    # -I -S with that folder alone beside the standard library, so PyInstaller
    # still bundles nothing else from this machine (scripts/isolated_build_python.py).
    $site = "$app\build\site"
    if (Test-Path $site) { Remove-Item -Recurse -Force $site }
    New-Item -ItemType Directory -Force $site | Out-Null
    $builder = { & $Python -I -S "$root\scripts\isolated_build_python.py" $site @args }
    $packages = & $builder -c "import tomllib; p=tomllib.load(open('pyproject.toml','rb'))['project']; e=p['optional-dependencies']; print(next(x for x in e['ui'] if x.startswith('wxPython=='))); print(*e['ocr'],sep='\n'); print(*(x for x in p['dependencies'] if x.startswith('regex')),sep='\n')"
    if ($LASTEXITCODE) { throw "Could not read QUILL dependency pins." }
    & $Python -m pip install --disable-pip-version-check --no-warn-script-location --only-binary=:all: --target $site $Wheel @packages "olefile==0.47" "websockets==15.0.1" "truststore==0.10.4" "Pillow==13.0.0" "pypdf==7.2.0" "pypdfium2==5.13.0" "prismatoid==0.18.2" "comtypes==1.4.17" "zxing-cpp==3.2.1" "pyinstaller==6.22.3"
    if ($LASTEXITCODE) { throw "Native build wheels unavailable." }
    & $builder -m PyInstaller --noconfirm --clean --windowed --icon "$app\assets\quill-scan.ico" --onedir --name QuillScan --paths $root --distpath "$app\dist" --workpath "$app\build\freeze" --specpath "$app\build" --hidden-import pagescan._native --hidden-import olefile --hidden-import PIL.BmpImagePlugin --collect-all zxingcpp --collect-all prism --copy-metadata prismatoid --add-binary "$site\prism\_native\_prism_cffi.pyd;prism\_native" --hidden-import _cffi_backend --collect-all pagescan --copy-metadata pneuma-pagescan --collect-all rapidocr --collect-submodules bidi --collect-all openvino --collect-submodules onnxruntime --collect-all pypdfium2_raw --collect-submodules winrt --add-data "$root\quill\assets\sound_packs\ink;quill\assets\sound_packs\ink" --add-data "$root\quill\data\ai_check;quill\data\ai_check" --add-data "$root\quill\io\scanning\docling_requirements.txt;quill\io\scanning" --exclude-module quill._feedback_token "$app\launcher.py"
    if ($LASTEXITCODE) { throw "Freezing QUILL Scan failed." }
    # The frozen app must carry what it loads by name at run time. PyInstaller
    # leaves a package it was told to collect under the wrong name out without
    # a word: "--collect-all prismatoid" (the install name of the package that
    # imports as prism) shipped a build with no screen-reader speech at all.
    & $Python "$PSScriptRoot\verify_frozen_payload.py" "$app\dist\QuillScan"
    if ($LASTEXITCODE) { throw "The frozen QUILL Scan build is missing files it needs at run time." }
    # Exercise this exact windowed executable on a disposable, driver-free runner.
    if ($env:GITHUB_ACTIONS -eq "true" -and $env:RUNNER_ENVIRONMENT -eq "github-hosted" -and $Channel -eq "dev" -and -not $Sign -and $env:QUILL_SIGN -ne "1") {
        & $builder -m standalone.quillscan.tests.twain_smoke
        if ($LASTEXITCODE) { throw "Frozen TWAIN discovery or WIA fallback failed." }
    }
    & $builder "$PSScriptRoot\stage_notices.py" "$app\dist\QuillScan\licenses"
    if ($LASTEXITCODE) { throw "Could not stage offline notices." }
    Copy-Item "$root\LICENSE" "$app\dist\QuillScan\QUILL-LICENSE.txt"
    Copy-Item "$app\docs" "$app\dist\QuillScan\docs" -Recurse -Force
    Copy-Item "$app\README.md" "$app\dist\QuillScan\README.txt"
    Copy-Item "$app\THIRD-PARTY-NOTICES.txt" "$app\dist\QuillScan"
    # FFmpeg, for Picture Maker's "Make a video with this picture": the pinned
    # build from QUILL's release assets (never whatever is on PATH), in
    # tools\ffmpeg beside QuillScan.exe, where find_ffmpeg looks first. It is a
    # GPLv3 build, so its licence and source offer ship beside it, and
    # check_ffmpeg_notices.py fails the build if they do not.
    & $builder "$root\scripts\fetch_build_deps.py" --only ffmpeg
    if ($LASTEXITCODE) { throw "Could not stage ffmpeg (see scripts/fetch_build_deps.py)." }
    $ffmpegDir = "$root\build\deps\ffmpeg"
    $toolsDir = "$app\dist\QuillScan\tools\ffmpeg"
    New-Item -ItemType Directory -Force $toolsDir | Out-Null
    foreach ($exe in @("ffmpeg.exe", "ffprobe.exe")) {
        if (-not (Test-Path "$ffmpegDir\$exe")) { throw "$exe not found in $ffmpegDir." }
        Copy-Item "$ffmpegDir\$exe" $toolsDir -Force
    }
    foreach ($notice in @("LICENSE.GPLv3.txt", "README-SOURCE.txt")) {
        $noticePath = "$root\quill\data\notices\ffmpeg\$notice"
        if (-not (Test-Path $noticePath)) { throw "FFmpeg licence notice '$noticePath' not found." }
        Copy-Item $noticePath $toolsDir -Force
    }
    & $Python "$root\scripts\check_ffmpeg_notices.py" "$app\dist\QuillScan"
    if ($LASTEXITCODE) { throw "QUILL Scan would ship ffmpeg.exe without its licence notices." }
    $signer = Join-Path $root "scripts\code_signing.py"
    & $Python $signer sign-build "$app\dist\QuillScan" --label "QUILL Scan payload"
    if ($LASTEXITCODE) { throw "Payload signing failed." }
    # Its own version, beside the exe, for both the ZIP and the installer made
    # from this folder (quill.core.app_version reads it before any constant).
    Set-Content -LiteralPath (Join-Path "$app\dist\QuillScan" "quill-app-version.ini") -Value "[app]`r`nversion=$version`r`nversion_build=$version+$build" -Encoding ascii
    # The folder itself goes in the ZIP, as in every other QuillVille portable:
    # it extracts to QuillScan\ instead of spilling files into the chosen folder.
    # A data folder beside QuillScan.exe is what makes a copy portable: it keeps
    # every setting, log, model and temporary file inside the folder and never
    # writes to this computer's AppData (quill/io/scanning/scan_paths.py). The
    # ZIP gets one; the installer, compiled from the same folder next, must not.
    New-Item -ItemType Directory -Force "$app\dist\QuillScan\data" | Out-Null
    Set-Content -Encoding utf8 "$app\dist\QuillScan\data\README.txt" "QUILL Scan keeps its settings, logs, recovery copy, downloaded models and temporary files in this folder, so this portable copy never writes to the computer's AppData folder. Keep this folder with QuillScan.exe. Delete it to start afresh."
    # Not Compress-Archive: under Windows PowerShell 5.1 it writes every entry
    # name with backslashes (QuillScan\data\README.txt), which the ZIP standard
    # forbids and 7-Zip and other unzippers turn into flat files (2026-12-08).
    # Windows' own tar writes forward slashes under either PowerShell. Named by
    # its full path: Git's GNU tar is often first on PATH and cannot write a ZIP.
    $zip = "$app\dist\QuillScan-Portable-$version-$arch.zip"
    if (Test-Path $zip) { Remove-Item -Force $zip }
    & "$env:SystemRoot\System32\tar.exe" -a -c -f $zip -C "$app\dist" QuillScan
    if ($LASTEXITCODE) { throw "Could not make the portable ZIP." }
    Remove-Item -Recurse -Force "$app\dist\QuillScan\data"
    $target = "x64os"
    $innoSign = @()
    if ($env:QUILL_SIGN -eq "1") {
        $innoSign = @("/DSign", "/Squilltrusted=`$q$Python`$q `$q$signer`$q sign `$f")
    }
    & $Iscc @innoSign "/DTargetArch=$target" "/DScanVersion=$version" "/DScanBuild=$build" "$app\installer\quill-scan.iss"
    if ($LASTEXITCODE) { throw "Installer compilation failed." }
} finally {
    Pop-Location
}
