# Native Windows x64 package. Nothing is tagged or published here.
param(
    [string]$Python = "python", [string]$Iscc = "iscc",
    [switch]$Sign, [switch]$SkipPublishedCheck,
    [ValidateSet("stable", "dev")][string]$Channel = "dev"
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$app = (Resolve-Path "$PSScriptRoot\..").Path
Push-Location $root
try {
    . "$root\scripts\BuildEnv.ps1"
    $arch = & $Python -c "import platform, sys; print(platform.machine().lower() if sys.platform == 'win32' else sys.platform)"
    if ($LASTEXITCODE -or $arch -ne "amd64" -or $env:PROCESSOR_ARCHITEW6432 -eq "ARM64" -or $env:PROCESSOR_ARCHITECTURE -eq "ARM64") {
        throw "Build QUILL Capture with a native 64-bit Python on Windows x64."
    }
    Assert-QuillSiblingVersions -QuillRepo $root -Python $Python -Releasing @("capture") -Skip:$SkipPublishedCheck -Channel $Channel
    $version = & $Python -c "from quill.core.release_catalog import version_parts; print(version_parts('capture')[0])"
    if ($LASTEXITCODE -or -not $version) { throw "Could not read Capture version." }
    if ($Sign) { $env:QUILL_SIGN = "1" }
    $build, $fileVersion = Resolve-QuillReleaseBuild -QuillRepo $root -Python $Python -App "capture" -Version $version -Dev:($Channel -eq "dev") -OfflineOk:$SkipPublishedCheck
    $null = Resolve-QuillSigning -QuillRepo $root -Python $Python -Version $version -Dev:($Channel -eq "dev")
    # No venv (system Python only, build scaffolding included). The pins go
    # into a plain folder, emptied first, and every build step runs the system
    # Python under -I -S with that folder alone beside the standard library, so
    # PyInstaller still bundles nothing else from this machine
    # (scripts/isolated_build_python.py).
    $site = "$app\build\site"
    if (Test-Path $site) { Remove-Item -Recurse -Force $site }
    New-Item -ItemType Directory -Force $site | Out-Null
    $builder = { & $Python -I -S "$root\scripts\isolated_build_python.py" $site @args }
    $packages = & $builder -c "import tomllib; p=tomllib.load(open('pyproject.toml','rb'))['project']; e=p['optional-dependencies']; print(*(x for x in p['dependencies'] if x.split('>=')[0] in {'requests','platform_utils','regex','defusedxml'}), *e['packaging'], *(p for g in ['ui','ocr'] for p in e[g] if p.split('=')[0] in {'wxPython','sounddevice','opencv-python-headless'}), *(p for p in e['ocr'] if p.startswith('winrt-')), sep='\n')"
    if ($LASTEXITCODE) { throw "Could not read repository dependency pins." }
    & $Python -m pip install --disable-pip-version-check --no-warn-script-location --only-binary=:all: --target $site @packages "numpy" "comtypes==1.4.17" "pywin32>=312" "psutil>=5.9,<9" "prismatoid==0.18.2" "accessible_output2>=0.17" "pynacl" "truststore==0.10.4" "Pillow==13.0.0" "windows-capture==2.0.1"
    if ($LASTEXITCODE) { throw "Native build wheels unavailable." }

    # Match Scan’s onedir payload, keeping both editions independently installable.
    $staged = "$app\dist\QuillCapture"
    $freeze = @(
        "--noconfirm", "--clean", "--windowed", "--onedir", "--name", "QuillCapture",
        "--icon", "$app\assets\quill-capture.ico", "--paths", $root,
        "--distpath", "$app\dist", "--workpath", "$app\build\freeze", "--specpath", "$app\build",
        "--collect-all", "prism", "--copy-metadata", "prismatoid", "--hidden-import", "_cffi_backend",
        "--add-binary", "$site\prism\_native\_prism_cffi.pyd;prism\_native",
        "--collect-all", "accessible_output2", "--collect-all", "sounddevice",
        "--collect-all", "_sounddevice_data", "--collect-all", "windows_capture", "--copy-metadata", "windows-capture",
        # Check Last Recording reads words with Windows OCR: the "ocr" group's winrt-*
        # packages, collected as QUILL Scan's build does. Without them no word is read.
        "--collect-submodules", "winrt",
        "--add-data", "$root\quill\assets\sound_packs\ink;quill\assets\sound_packs\ink",
        "--exclude-module", "quill._feedback_token", "$app\launcher.py"
    )
    & $builder -m PyInstaller @freeze
    if ($LASTEXITCODE -or -not (Test-Path "$staged\QuillCapture.exe")) { throw "Freezing QUILL Capture failed." }
    Copy-Item "$app\LICENSE.txt" "$staged\LICENSE.txt"
    Copy-Item "$app\THIRD-PARTY-NOTICES.txt" "$staged\THIRD-PARTY-NOTICES.txt"
    Copy-Item "$app\README.md" "$staged\README.txt"
    Copy-Item "$app\CHANGELOG.md" "$staged\CHANGELOG.txt"
    Copy-Item "$app\docs" "$staged\docs" -Recurse -Force
    # Help > Changelog and What's New's offer open docs\CHANGELOG.html (quill.ui.whats_new);
    # Capture keeps its changelog beside the docs folder, so it is staged into it.
    Copy-Item "$app\CHANGELOG.html" "$staged\docs\CHANGELOG.html" -Force
    Copy-Item "$app\CHANGELOG.md" "$staged\docs\CHANGELOG.md" -Force
    Copy-Item "$app\CHANGELOG.epub" "$staged\docs\CHANGELOG.epub" -Force
    & $Python "$root\scripts\complete_docs_folder.py" "$staged\docs" --check
    if ($LASTEXITCODE) { throw "One or more packaged guides lack HTML or EPUB." }

    # Use the same pinned redistributable FFmpeg and verified source offer as Scan.
    # The native certificate-store dependency (truststore) is in the pinned folder.
    & $builder "$root\scripts\fetch_build_deps.py" --only ffmpeg
    if ($LASTEXITCODE) { throw "Could not stage FFmpeg and FFprobe." }
    $tools = "$staged\tools\ffmpeg"
    New-Item -ItemType Directory -Path $tools -Force | Out-Null
    foreach ($exe in @("ffmpeg.exe", "ffprobe.exe")) {
        Copy-Item "$root\build\deps\ffmpeg\$exe" $tools
    }
    foreach ($notice in @("LICENSE.GPLv3.txt", "README-SOURCE.txt")) {
        Copy-Item "$root\quill\data\notices\ffmpeg\$notice" $tools
    }
    & $Python "$root\scripts\check_ffmpeg_notices.py" $staged
    if ($LASTEXITCODE) { throw "FFmpeg licence notice verification failed." }
    & $builder "$PSScriptRoot\verify_payload.py" $staged
    if ($LASTEXITCODE) { throw "Capture payload verification failed." }
    $signer = "$root\scripts\code_signing.py"
    & $Python $signer sign-build $staged --label "QUILL Capture payload"
    if ($LASTEXITCODE) { throw "Payload signing failed." }
    # Its own version, beside the exe, for both the ZIP and the installer made
    # from this folder (quill.core.app_version reads it before any constant).
    Set-Content -LiteralPath (Join-Path $staged "quill-app-version.ini") -Value "[app]`r`nversion=$version`r`nversion_build=$version+$build" -Encoding ascii
    $innoSign = @()
    if ($env:QUILL_SIGN -eq "1") {
        $innoSign = @("/DSign", "/Squilltrusted=`$q$Python`$q `$q$signer`$q sign `$f")
    }
    & $Iscc @innoSign "/DCaptureVersion=$version" "/DCaptureBuild=$build" "/DCaptureFileVersion=$fileVersion" "$app\installer\quill-capture.iss"
    if ($LASTEXITCODE) { throw "Installer compilation failed." }
    # Mark the portable edition only after compiling the installer. Never copy
    # profile data into either build. Windows tar creates standard ZIP paths.
    $zip = "$app\dist\QuillCapture-Portable-$version-amd64.zip"
    if (Test-Path $zip) { Remove-Item -Force $zip }
    New-Item -ItemType Directory -Path "$staged\data" | Out-Null
    try {
        Set-Content -Encoding ascii "$staged\capture-portable.flag" "QUILL Capture Portable"
        Set-Content -Encoding ascii "$staged\data\README.txt" "Keep this folder next to QuillCapture.exe. Settings, private scratch files, and default recordings stay here."
        & "$env:SystemRoot\System32\tar.exe" -a -c -f $zip -C "$app\dist" QuillCapture
        if ($LASTEXITCODE) { throw "Could not make the portable ZIP." }
        & $builder "$PSScriptRoot\verify_payload.py" $zip
        if ($LASTEXITCODE) { throw "Portable ZIP verification failed." }
    } finally {
        Remove-Item "$staged\capture-portable.flag" -Force -ErrorAction SilentlyContinue
        Remove-Item "$staged\data" -Recurse -Force
    }
    Write-Host "Windows x64 test artifacts: $app\dist"
} finally {
    Pop-Location
}
