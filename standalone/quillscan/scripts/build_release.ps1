# Build on a native Windows host using a wheel produced by quillscan-pagescan.yml.
param([string]$Python = "python", [string]$Iscc = "iscc",
      [string]$Wheel = $env:QUILL_SCAN_WHEEL, [switch]$SkipPublishedCheck, [switch]$Sign,
      [ValidateSet("stable", "dev")][string]$Channel = "stable")

$ErrorActionPreference = "Stop"
if (-not $Wheel) { throw "Pass -Wheel pointing to the verified native PageScan wheel." }
$Wheel = (Resolve-Path $Wheel).Path
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$app = (Resolve-Path "$PSScriptRoot\..").Path
Push-Location $root
try {
    . "$root\scripts\BuildEnv.ps1"
    Assert-QuillSiblingVersions -QuillRepo $root -Python $Python -Releasing @("quillscan") -Skip:$SkipPublishedCheck -Channel $Channel
    $version = (& $Python -c "from quill.apps.scan_version import VERSION; print(VERSION)").Trim()
    if ($LASTEXITCODE) { throw "Could not read scanner version." }
    if ($Sign) { $env:QUILL_SIGN = "1" }
    $build, $fileVersion = Resolve-QuillReleaseBuild -QuillRepo $root -Python $Python -App "quillscan" -Version $version -Dev:($Channel -eq "dev") -OfflineOk:$SkipPublishedCheck
    $null = Resolve-QuillSigning -QuillRepo $root -Python $Python -Version $version -Dev:($Channel -eq "dev")
    & $Python "$PSScriptRoot\render_docs.py"
    if ($LASTEXITCODE) { throw "Could not render QUILL Scan documentation." }
    $arch = (& $Python -c "import platform; print(platform.machine().lower())").Trim()
    if ($arch -ne "amd64") { throw "Initial QUILL Scan builds require Windows x64." }
    & $Python "$PSScriptRoot\verify_pagescan.py" $arch $Wheel
    if ($LASTEXITCODE) { throw "Wheel verification failed." }
    & $Python -m venv "$app\build\env"
    if ($LASTEXITCODE) { throw "Could not create build environment." }
    $builder = "$app\build\env\Scripts\python.exe"
    $packages = & $builder -c "import tomllib; e=tomllib.load(open('pyproject.toml','rb'))['project']['optional-dependencies']; print(next(x for x in e['ui'] if x.startswith('wxPython=='))); print(*e['ocr'],sep='\n')"
    if ($LASTEXITCODE) { throw "Could not read QUILL dependency pins." }
    & $builder -m pip install --only-binary=:all: $Wheel @packages "truststore==0.10.4" "prismatoid==0.18.2" "comtypes==1.4.17" "pyinstaller==6.22.3"
    if ($LASTEXITCODE) { throw "Native build wheels unavailable." }
    & $builder -m PyInstaller --noconfirm --clean --windowed --icon "$app\assets\quill-scan.ico" --onedir --name QuillScan --paths $root --distpath "$app\dist" --workpath "$app\build\freeze" --specpath "$app\build" --hidden-import pagescan._native --collect-all prismatoid --hidden-import prism --collect-all pagescan --collect-all rapidocr --collect-all onnxruntime --collect-all cv2 --collect-all openvino --copy-metadata pneuma-pagescan --copy-metadata rapidocr --collect-submodules winrt --exclude-module quill._feedback_token "$app\launcher.py"
    if ($LASTEXITCODE) { throw "Freezing QUILL Scan failed." }
    & $builder "$PSScriptRoot\stage_notices.py" "$app\dist\QuillScan\licenses"
    if ($LASTEXITCODE) { throw "Could not stage offline notices." }
    Copy-Item "$root\LICENSE" "$app\dist\QuillScan\QUILL-LICENSE.txt"
    Copy-Item "$app\docs" "$app\dist\QuillScan\docs" -Recurse -Force
    Copy-Item "$app\README.md" "$app\dist\QuillScan\README.txt"
    Copy-Item "$app\THIRD-PARTY-NOTICES.txt" "$app\dist\QuillScan"
    Set-Content -LiteralPath "$app\dist\QuillScan\quill-app-version.ini" -Value "[app]`r`nversion=$version`r`nversion_build=$version+$build" -Encoding ascii
    $signer = Join-Path $root "scripts\code_signing.py"
    & $Python $signer sign-build "$app\dist\QuillScan" --label "QUILL Scan payload"
    if ($LASTEXITCODE) { throw "Payload signing failed." }
    $portable = "$app\dist\QuillScan-Portable-$version.zip"
    if (Test-Path $portable) { Remove-Item $portable -Force }
    Compress-Archive "$app\dist\QuillScan" $portable -Force
    $target = "x64os"
    $innoSign = @()
    if ($env:QUILL_SIGN -eq "1") {
        $innoSign = @("/DSign", "/Squilltrusted=`$q$Python`$q `$q$signer`$q sign `$f")
    }
    & $Iscc @innoSign "/DTargetArch=$target" "/DScanVersion=$version" "/DScanBuild=$build" "/DScanFileVersion=$fileVersion" "$app\installer\quill-scan.iss"
    if ($LASTEXITCODE) { throw "Installer compilation failed." }
    $setup = "$app\dist\QuillScan-Setup-$version.exe"
    $sums = "$app\dist\SHA256SUMS.txt"
    @($portable, $setup) |
        ForEach-Object {
            $hash = (Get-FileHash -LiteralPath $_ -Algorithm SHA256).Hash.ToUpperInvariant()
            "$hash  $(Split-Path $_ -Leaf)"
        } |
        Set-Content -LiteralPath $sums -Encoding ascii
} finally {
    Pop-Location
}
