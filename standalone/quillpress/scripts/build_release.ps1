# Build the QuillPress portable ZIP and system installer.
param(
    [string]$Python = "",
    [string]$Iscc = "",
    [string]$QuillRepo = "",
    [switch]$SkipSharedRuntime,
    [switch]$SkipPublishedCheck,
    [string]$DevVersion = "",
    [int]$Build = 0,
    [switch]$Sign
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$version = "1.0.0"
if ($DevVersion) { $version = $DevVersion }
if ($Sign) { $env:QUILL_SIGN = "1" }

if (-not $QuillRepo) {
    $QuillRepo = Split-Path -Parent (Split-Path -Parent $repoRoot)
}
. (Join-Path $QuillRepo "scripts\BuildEnv.ps1")
$QuillRepo = Resolve-QuillRepo -Preferred $QuillRepo
$Python = Resolve-QuillPython -Preferred $Python -QuillRepo $QuillRepo
$Iscc = Resolve-QuillIscc -Preferred $Iscc
$build, $fileVersion = Resolve-QuillReleaseBuild -QuillRepo $QuillRepo -Python $Python -App "quillpress" -Version $version -Build $Build -Dev:([bool]$DevVersion) -OfflineOk:$SkipPublishedCheck
$null = Resolve-QuillSigning -QuillRepo $QuillRepo -Python $Python -Version $version -Dev:([bool]$DevVersion)
Assert-QuillSiblingVersions -QuillRepo $QuillRepo -Python $Python -Releasing @("quillpress") -Skip:$SkipPublishedCheck

$sharedRuntimeDist = Join-Path $repoRoot "..\runtime\dist\QuillVilleRuntime"
if ($SkipSharedRuntime -and (Test-Path (Join-Path $sharedRuntimeDist "QuillVilleRuntime.exe"))) {
    Write-Host "Reusing existing shared runtime at $sharedRuntimeDist."
} else {
    Push-Location (Join-Path $repoRoot "..\runtime")
    try {
        & (Join-Path $repoRoot "..\runtime\build_runtime.ps1") -Python $Python -SkipPodcastIndexCredential
        if ($LASTEXITCODE -ne 0) { throw "Shared QuillVille Runtime build failed." }
    } finally { Pop-Location }
}
Assert-QuillRuntimeHasModule -RuntimeDir $sharedRuntimeDist -Module "quill.apps.quillpress"

$appDir = Join-Path $repoRoot "dist\QuillPress"
& $Python (Join-Path $QuillRepo "standalone\studio\scripts\build_portable.py") `
    --product quillpress --out $appDir --source-root $QuillRepo --version $version
if ($LASTEXITCODE -ne 0) { throw "Portable bundle build failed." }
if (-not (Test-Path (Join-Path $appDir "QuillPress.exe"))) {
    throw "Portable build did not produce QuillPress.exe."
}

$signer = Join-Path $QuillRepo "scripts\code_signing.py"
& $Python $signer sign-build $sharedRuntimeDist $appDir --label "QuillPress payload"
if ($LASTEXITCODE -ne 0) { throw "Code signing failed." }
Set-Content -LiteralPath (Join-Path $appDir "quill-app-version.ini") -Value "[app]`r`nversion=$version`r`nversion_build=$version+$build" -Encoding ascii

$zipPath = Join-Path $repoRoot "dist\Quill-Press-Portable-$version.zip"
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
# Windows' own tar, not Compress-Archive, whose entry names use backslashes under
# Windows PowerShell 5.1 (unzippers then flatten the folder; QUILL Scan, 2026-12-08).
& "$env:SystemRoot\System32\tar.exe" -a -c -f $zipPath -C (Split-Path -Parent $appDir) (Split-Path -Leaf $appDir)
if ($LASTEXITCODE -ne 0) { throw "Could not make the portable ZIP." }

foreach ($tool in @("ffmpeg", "mpv")) {
    $staged = Join-Path $sharedRuntimeDist "tools\$tool"
    if (Test-Path $staged) { Remove-Item $staged -Recurse -Force }
}

$innoSign = @()
if ($env:QUILL_SIGN -eq "1") {
    $innoSign = @("/DSign", "/Squilltrusted=`$q$Python`$q `$q$signer`$q sign `$f")
}
& $Iscc @innoSign "/dAppVersion=$version" "/dAppBuild=$build" "/dAppFileVersion=$fileVersion" (Join-Path $repoRoot "installer\quill-press.iss") "/O$(Join-Path $repoRoot 'dist')"
if ($LASTEXITCODE -ne 0) { throw "ISCC failed." }

Write-Host "QuillPress artifacts:"
Write-Host $zipPath
Write-Host (Join-Path $repoRoot "dist\Quill-Press-Setup-Shared-$version.exe")
