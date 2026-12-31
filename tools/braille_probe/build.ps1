#Requires -Version 7.0

<#
.SYNOPSIS
    Builds the QUILL Braille and Speech Probe as a portable zip.

.DESCRIPTION
    1. Self-tests from source: every scenario must build.
    2. Freezes the probe with PyInstaller (a folder, not one file, so it starts fast
       and antivirus tools are less likely to object).
    3. Self-tests the frozen executable, so a control that only fails when frozen
       is caught here and not on a tester's machine.
    4. Writes dist\QuillBrailleProbe-<version>-portable.zip.
    5. Only with -Installer: compiles a setup program with Inno Setup.

    The zip also carries braille.md from the repository root: the plan the
    steps decide, so a tester can read what each answer is for.

    Uses the system Python. Needs PyInstaller.

.PARAMETER Installer
    Also build a setup program. The portable zip is the normal deliverable.

.EXAMPLE
    .\build.ps1
#>
[CmdletBinding()]
param([switch]$Installer)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$here = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $here '..\..')).Path
Set-Location $here

$version = (Select-String -Path (Join-Path $here 'braille_probe.py') -Pattern '^VERSION = "(.+)"').Matches[0].Groups[1].Value
Write-Host "Building QUILL Braille and Speech Probe $version"

$dist = Join-Path $here 'dist'
$work = Join-Path $here 'build'
$app = Join-Path $dist 'QuillBrailleProbe'
$report = Join-Path $work 'selftest-source.txt'
$null = New-Item -ItemType Directory -Force -Path $work, $dist

Write-Host 'Step 1 of 5: unit tests, then self-test from source.'
& python -m pytest (Join-Path $here 'tests') -q -p no:cacheprovider
if ($LASTEXITCODE -ne 0) { throw 'The unit tests failed.' }
& python (Join-Path $here 'braille_probe.py') --selftest $report
if ($LASTEXITCODE -ne 0) { throw "Self-test from source failed. See $report" }

Write-Host 'Step 2 of 5: freezing with PyInstaller. This takes a few minutes.'
# Prism keeps its compiled extension in prism\_native and adds that folder to
# the package path at import time. PyInstaller copies the DLL beside it but
# not the extension, so the frozen probe would quietly fall back to another
# speech bridge and no longer behave like the real apps.
$prismNative = & python -c "import prism, pathlib; print(pathlib.Path(prism.__file__).parent / '_native')"
$prismPyd = Get-ChildItem $prismNative -Filter '_prism_cffi*.pyd' | Select-Object -First 1
if (-not $prismPyd) { throw "Prism's compiled extension was not found in $prismNative" }
# Step R04 shows a web page in Edge WebView2; wx loads this DLL by name at run time.
$webLoader = & python -c "import wx, pathlib; print(pathlib.Path(wx.__file__).parent / 'WebView2Loader.dll')"
if (-not (Test-Path $webLoader)) { throw "WebView2Loader.dll was not found at $webLoader" }
# The drive sometimes reports "directory is not empty" while it is still
# releasing files; a second attempt succeeds.
foreach ($attempt in 1..5) {
    if (-not (Test-Path $app)) { break }
    try { Remove-Item $app -Recurse -Force -ErrorAction Stop } catch {
        if ($attempt -eq 5) { throw }
        Start-Sleep -Seconds 2
    }
}
$pyi = @(
    '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--log-level', 'WARN',
    '--name', 'QuillBrailleProbe',
    '--distpath', $dist, '--workpath', (Join-Path $work 'pyi'), '--specpath', $work,
    '--paths', $here, '--paths', $repo,
    '--hidden-import', 'scenarios_standard', '--hidden-import', 'quill_cases', '--hidden-import', 'bridges', '--hidden-import', 'jaws_setting',
    '--hidden-import', 'scenarios_v15', '--hidden-import', 'scenarios_v15b', '--hidden-import', 'checks',
    '--hidden-import', 'decisions', '--hidden-import', 'probelog', '--hidden-import', 'surfaces',
    '--hidden-import', 'surfaces.offsets', '--hidden-import', 'surfaces.undo', '--hidden-import', 'surfaces.richfmt',
    '--hidden-import', 'wx.html2', '--add-binary', "$webLoader;wx",
    '--hidden-import', 'comtypes.client', '--hidden-import', 'comtypes.stream',
    # Prism is a cffi extension; without the backend it imports nowhere when frozen.
    '--hidden-import', '_cffi_backend', '--collect-all', 'cffi',
    '--add-binary', "$($prismPyd.FullName);prism\_native",
    '--collect-all', 'prism', '--collect-all', 'accessible_output2',
    '--collect-data', 'quill',
    '--exclude-module', 'torch', '--exclude-module', 'tensorflow', '--exclude-module', 'matplotlib',
    '--exclude-module', 'pytest', '--exclude-module', 'IPython',
    # QUILL's optional engines (dictation, audio, AI) are imported lazily and
    # the probe never reaches them. Left in, they make the download 180 MB.
    # Step 3 proves nothing the probe needs was cut.
    '--exclude-module', 'llvmlite', '--exclude-module', 'numba', '--exclude-module', 'scipy',
    '--exclude-module', 'av', '--exclude-module', 'ctranslate2', '--exclude-module', 'faster_whisper',
    '--exclude-module', 'onnxruntime', '--exclude-module', 'sherpa_onnx', '--exclude-module', 'pandas',
    '--exclude-module', 'tokenizers', '--exclude-module', 'hf_xet', '--exclude-module', 'huggingface_hub',
    '--exclude-module', 'transformers', '--exclude-module', 'sklearn', '--exclude-module', 'soundfile',
    '--exclude-module', 'psycopg', '--exclude-module', 'psycopg_binary', '--exclude-module', 'sqlalchemy',
    (Join-Path $here 'braille_probe.py')
)
& python @pyi
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }
Copy-Item (Join-Path $here 'README.txt') $app
Copy-Item (Join-Path $repo 'braille.md') $app

Write-Host 'Step 3 of 5: self-test of the frozen executable.'
$frozen = Join-Path $work 'selftest-frozen.txt'
if (Test-Path $frozen) { Remove-Item $frozen }
$run = Start-Process -FilePath (Join-Path $app 'QuillBrailleProbe.exe') -ArgumentList '--selftest', "`"$frozen`"" -Wait -PassThru
if ($run.ExitCode -ne 0 -or -not (Test-Path $frozen)) { throw "The frozen executable failed its self-test (exit code $($run.ExitCode)). See $frozen" }
if (Select-String -Path $frozen -Pattern 'Prism could not be loaded' -Quiet) { throw "Prism is missing from the frozen executable. See $frozen" }
$steps = (Select-String -Path $frozen -Pattern 'Steps shown: (\d+)').Matches[0].Groups[1].Value
Write-Host "  All $steps steps build in the frozen executable."
if (Select-String -Path $frozen -Pattern 'COULD NOT BE BUILT' -Quiet) { throw "A step could not be built when frozen. See $frozen" }
# The screen scaling switch only means something if the frozen program's
# manifest does not force DPI awareness before our own call runs.
$unaware = Join-Path $work 'selftest-frozen-unaware.txt'
if (Test-Path $unaware) { Remove-Item $unaware }
$run = Start-Process -FilePath (Join-Path $app 'QuillBrailleProbe.exe') -ArgumentList '--dpi', 'unaware', '--selftest', "`"$unaware`"" -Wait -PassThru
if ($run.ExitCode -ne 0 -or -not (Test-Path $unaware)) { throw "The frozen executable failed its self-test with scaling off (exit code $($run.ExitCode))." }
if (-not (Select-String -Path $unaware -Pattern 'dpi_awareness_actual: unaware' -Quiet)) { throw "The frozen executable cannot turn DPI awareness off. See $unaware" }
Write-Host '  The screen scaling switch works in the frozen executable.'

Write-Host 'Step 4 of 5: portable zip.'
$zip = Join-Path $dist "QuillBrailleProbe-$version-portable.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path $app -DestinationPath $zip
$size = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "  $zip ($size MB)"

if (-not $Installer) { Write-Host 'Done. Portable only; pass -Installer for a setup program too.'; exit 0 }

Write-Host 'Step 5 of 5: installer.'
$iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 7\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup (ISCC.exe) was not found.' }
& $iscc "/DAppVersion=$version" "/DSourceDir=$app" '/Qp' (Join-Path $here 'installer.iss')
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed.' }
$setup = Join-Path $dist "QuillBrailleProbe-Setup-$version.exe"
$size = [math]::Round((Get-Item $setup).Length / 1MB, 1)
Write-Host "  $setup ($size MB)"
Write-Host 'Done.'
