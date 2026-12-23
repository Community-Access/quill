<#
.SYNOPSIS
    QUILL Emergency Removal Tool: finds every QUILL product on this computer
    and removes the ones you choose.

.DESCRIPTION
    Use this when an ordinary uninstall did not work: a product cannot be
    uninstalled, an antivirus blocked its uninstaller, or removed apps still
    start when Windows starts. The tool looks for every QUILL product, current
    and old (including QUILL for All 0.9.x), installed or portable, and the
    pieces they leave behind. It lists what it found, asks about each product,
    shows one summary, and changes nothing until you say yes.

    It never touches your own documents. It only removes folders, registry
    entries and settings that QUILL's installers and apps create, by exact
    name, and it refuses anything outside those places.

    How to run it: right-click the file and choose Run with PowerShell. Or,
    in a PowerShell or Command Prompt window, type:
        powershell -ExecutionPolicy Bypass -File QuillRemovalTool.ps1

    The user guide is docs/emergency-removal.md in the QUILL repository.

.PARAMETER DryRun
    Find everything and print the plan, but change nothing. -WhatIf does the
    same.

.PARAMETER Log
    Where to write the log. The default is a file on your Desktop.

.PARAMETER All
    For helpers: remove every installed QUILL product and leftover without
    asking. Combine with -KeepData, -BackupData or -RemoveData (one is
    required). Portable copies are only included with -IncludePortable.

.PARAMETER KeepData
    With -All: keep settings, data and offline models.

.PARAMETER BackupData
    With -All: back settings and data up to a zip on the Desktop, then remove
    them. Offline models are kept unless -RemoveModels is given.

.PARAMETER RemoveData
    With -All: remove settings and data without a backup. Offline models are
    kept unless -RemoveModels is given.

.PARAMETER RemoveModels
    With -All: also remove the offline speech, dictation and OCR models.

.PARAMETER IncludePortable
    With -All: also remove portable copies found in the usual folders.

.PARAMETER PortableFolder
    Also check these folders for a portable copy.

.PARAMETER ExecutePlan
    Internal. The administrator half of a run reads its plan from this file.

.NOTES
    Works in Windows PowerShell 5.1 and PowerShell 7. Needs no modules, no
    network and no installation. Issue #5101.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [switch]$DryRun,
    [string]$Log,
    [switch]$All,
    [switch]$KeepData,
    [switch]$BackupData,
    [switch]$RemoveData,
    [switch]$RemoveModels,
    [switch]$IncludePortable,
    [string[]]$PortableFolder = @(),
    [string]$ExecutePlan
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$script:ToolVersion = '1.0.0'
$script:IsDryRun = [bool]($DryRun.IsPresent -or $WhatIfPreference)
# The tool decides for itself what a dry run skips; cmdlets inside must not
# second-guess it (the log is written either way).
$WhatIfPreference = $false
$script:ExitCode = 0

# ---------------------------------------------------------------------------
# The catalogue. Every name here comes from the repository: the Inno Setup
# scripts (installer\quill.iss, standalone\*\installer\*.iss and their
# retired siblings in git history), the apps' own startup and scheduled-task
# modules (quill\platform\windows\*_startup.py, scheduled_task.py,
# recording_wake_task.py) and the data-folder code (quill\core\paths.py,
# quill\core\lite\paths.py, quill\io\scanning\scan_paths.py,
# quill\core\capture_paths.py, quill\apps\social\paths.py). The pytest suite
# tests\unit\tools\test_quill_removal_tool.py checks the AppIds against the
# installer scripts, so a new product cannot be forgotten here quietly.
# ---------------------------------------------------------------------------

function New-ProductDef {
    param(
        [string]$Id, [string]$Name, [string[]]$Guids, [string[]]$Folders,
        [string[]]$Exes, [string[]]$RunValues = @(), [string[]]$Tasks = @(),
        [string[]]$Groups = @(), [string[]]$Shortcuts = @(), [string[]]$SendTo = @(),
        [string[]]$ClassKeys = @(), [string[]]$ProgIds = @(), [string[]]$OpenWithList = @(),
        [string[]]$AppKeys = @(), [string[]]$RegisteredApps = @(), [string[]]$VerbPrefixes = @(),
        [bool]$SharedRuntime = $false, [string]$RefId = '', [string[]]$Data = @(),
        [string[]]$Models = @(), [bool]$UsesFamilyData = $true, [string]$Notepad = ''
    )
    [pscustomobject]@{
        Id = $Id; Name = $Name; Guids = $Guids; Folders = $Folders; Exes = $Exes
        RunValues = $RunValues; Tasks = $Tasks; Groups = $Groups; Shortcuts = $Shortcuts
        SendTo = $SendTo; ClassKeys = $ClassKeys; ProgIds = $ProgIds; OpenWithList = $OpenWithList
        AppKeys = $AppKeys; RegisteredApps = $RegisteredApps; VerbPrefixes = $VerbPrefixes
        SharedRuntime = $SharedRuntime; RefId = $RefId; Data = $Data; Models = $Models
        UsesFamilyData = $UsesFamilyData; Notepad = $Notepad
    }
}

$script:Catalogue = @(
    # installer\quill.iss. AppName was "Quill" up to 0.7.0 and "QUILL for All"
    # from 0.7.0 Beta 1, including every 0.9.x beta; the AppId never changed.
    (New-ProductDef -Id 'quill' -Name 'QUILL for All' `
        -Guids @('6E0A1C52-4A90-4C6E-A8A1-3C2A16E2B7F2') `
        -Folders @('QUILL for All', 'Quill') -Exes @('quill.exe') `
        -RunValues @('Quill') -Groups @('QUILL for All', 'Quill') `
        -Shortcuts @('QUILL for All.lnk', 'Quill.lnk') `
        -SendTo @('Convert with Scribe for Documents.lnk') `
        -ClassKeys @('Quill.Document', 'Quill.Text', 'Quill.Markup', 'Quill.HTML', 'Applications\quill.exe') `
        -ProgIds @('Quill.Document', 'Quill.Text', 'Quill.Markup', 'Quill.HTML') `
        -OpenWithList @('quill.exe') -AppKeys @('Software\QUILL') -RegisteredApps @('QUILL') `
        -VerbPrefixes @('Quill.') -RefId 'quill' -Notepad 'quill.exe'),
    (New-ProductDef -Id 'radio' -Name 'Quill Radio' `
        -Guids @('35DAB52F-94BB-475C-BA97-A5059C85B3D1') -Folders @('Quill Radio') `
        -Exes @('QuillRadio.exe') -RunValues @('QuillRadio') `
        -Tasks @('QuillRadioScheduledRecordingWake') -Groups @('Quill Radio') `
        -Shortcuts @('Quill Radio.lnk') `
        -ClassKeys @('QuillRadio.Media', 'Applications\QuillRadio.exe') -ProgIds @('QuillRadio.Media') `
        -AppKeys @('Software\QuillRadio') -RegisteredApps @('Quill Radio') `
        -VerbPrefixes @('QuillRadio.') -SharedRuntime $true -RefId 'radio'),
    (New-ProductDef -Id 'cast' -Name 'QUILL Cast' `
        -Guids @('316B5D30-E16B-4973-95B6-968F5D897FD7') -Folders @('QUILL Cast') `
        -Exes @('QuillCast.exe') -RunValues @('QuillCast') -Groups @('QUILL Cast') `
        -Shortcuts @('QUILL Cast.lnk') `
        -ClassKeys @('QUILLCast.opml', 'quill-cast', 'quillcast') -ProgIds @('QUILLCast.opml') `
        -SharedRuntime $true -RefId 'cast'),
    (New-ProductDef -Id 'weather' -Name 'Quill Weather' `
        -Guids @('7B0C2E14-9A3D-4F6B-B1E2-8C5D3A9F0E21') -Folders @('Quill Weather') `
        -Exes @('QuillWeather.exe') -RunValues @('QuillWeather') -Tasks @('QuillWeatherAlertCheck') `
        -Groups @('Quill Weather') -Shortcuts @('Quill Weather.lnk') -SharedRuntime $true -RefId 'weather'),
    (New-ProductDef -Id 'studio' -Name 'QUILL Studio' `
        -Guids @('64D6B5F9-01E3-47D5-B49F-794DFC0106BF') -Folders @('QUILL Audio Studio') `
        -Exes @('QuillAudioStudio.exe') -Groups @('QUILL Audio Studio') `
        -Shortcuts @('QUILL Studio.lnk', 'QUILL Audio Studio.lnk') -SharedRuntime $true -RefId 'studio'),
    (New-ProductDef -Id 'lite' -Name 'QUILL Lite' `
        -Guids @('3F1B6C08-2D47-4A19-9E63-5C7A08B41D22') -Folders @('QuillLite') `
        -Exes @('QuillLite.exe') -Groups @('QUILL Lite', 'QuillLite') -Shortcuts @('QUILL Lite.lnk') `
        -SendTo @('Convert with Scribe for Documents in QUILL Lite.lnk') `
        -ClassKeys @('QuillLite.Document', 'Applications\QuillLite.exe') -ProgIds @('QuillLite.Document') `
        -AppKeys @('Software\QuillLite') -RegisteredApps @('QUILL Lite') `
        -SharedRuntime $true -RefId 'quilllite' -Data @('LocalAppData|QuillLite') -Notepad 'quilllite.exe'),
    (New-ProductDef -Id 'converter' -Name 'Quill Converter' `
        -Guids @('9E16BE7C-500F-4932-9F24-9DB221552FD7', '43530606-3B45-4A97-A860-E21F4BF43117') `
        -Folders @('Quill Converter') -Exes @('QuillConverter.exe') -Groups @('Quill Converter') `
        -Shortcuts @('Quill Converter.lnk') -VerbPrefixes @('QuillConverter.') `
        -SharedRuntime $true -RefId 'converter'),
    (New-ProductDef -Id 'inkwell' -Name 'Quill Inkwell' `
        -Guids @('79279363-D560-49BF-9246-0CA5089F4DB2') -Folders @('Quill Inkwell') `
        -Exes @('QuillInkwell.exe') -RunValues @('QuillInkwell') -Groups @('Quill Inkwell') `
        -Shortcuts @('Quill Inkwell.lnk') -SharedRuntime $true -RefId 'inkwell'),
    (New-ProductDef -Id 'player' -Name 'QUILL Player' `
        -Guids @('DC84BC50-3ACF-453A-B140-A68A70F83079') -Folders @('QUILL Player') `
        -Exes @('QuillPlayer.exe', 'QuillMediaPlayer.exe') -Groups @('QUILL Player') `
        -Shortcuts @('QUILL Player.lnk') -SharedRuntime $true -RefId 'player'),
    (New-ProductDef -Id 'transcribe' -Name 'QUILL Transcribe' `
        -Guids @('41BFB2AF-516C-4B79-BE05-0424D4A8C06D') -Folders @('QUILL Transcribe') `
        -Exes @('QuillTranscribe.exe') -RunValues @('QuillTranscribe') -Groups @('QUILL Transcribe') `
        -Shortcuts @('QUILL Transcribe.lnk') -SharedRuntime $true -RefId 'transcribe'),
    (New-ProductDef -Id 'scan' -Name 'QUILL Scan' `
        -Guids @('1B55B896-E9BB-5935-9C00-4C1E74CEC01C') -Folders @('QUILL Scan') `
        -Exes @('QuillScan.exe') -RunValues @('QuillScan') -Shortcuts @('QUILL Scan.lnk') `
        -Data @('AppData|QUILL Scan', 'LocalAppData|QuillVille\Scan') `
        -Models @('LocalAppData|QuillVille\Scan\ocr-models') -UsesFamilyData $false),
    (New-ProductDef -Id 'capture' -Name 'QUILL Capture' `
        -Guids @('1DF20025-73A5-4D55-AEE8-76A7B193AB07') -Folders @('QUILL Capture') `
        -Exes @('QuillCapture.exe') -Shortcuts @('QUILL Capture.lnk') `
        -Data @('AppData|QUILL Capture') -UsesFamilyData $false),
    (New-ProductDef -Id 'beacon' -Name 'Quill Beacon' `
        -Guids @('6B1F0E92-3A7D-4C15-9E28-BEAC0FADE001') -Folders @('Quill Beacon', 'QuillBeacon') `
        -Exes @('QuillBeacon.exe') -Groups @('Quill Beacon', 'QuillBeacon') `
        -Shortcuts @('Quill Beacon.lnk', 'QuillBeacon.lnk') -ClassKeys @('quillsync') `
        -SharedRuntime $true -RefId 'beacon'),
    (New-ProductDef -Id 'social' -Name 'QUILL Social' `
        -Guids @('76E44E58-70E4-492C-ACAE-B59BE03C94DC') -Folders @('QUILL Social') `
        -Exes @('QuillSocial.exe') -Groups @('QUILL Social') -Shortcuts @('QUILL Social.lnk') `
        -SharedRuntime $true -RefId 'social' -Data @('AppData|QuillSocial')),
    (New-ProductDef -Id 'quillville' -Name 'QuillVille' `
        -Guids @('29E58428-3465-422F-9699-EC8310798F73') -Folders @('QuillVille') `
        -Exes @('QuillVille.exe') -RunValues @('QuillVille') -Groups @('QuillVille') `
        -Shortcuts @('QuillVille.lnk') -SharedRuntime $true -RefId 'quillville'),
    (New-ProductDef -Id 'github' -Name 'Quill GitHub' `
        -Guids @('8E5C7B1A-3F22-47D9-9A61-9C0FE54D9204') -Folders @('Quill GitHub') `
        -Exes @('QuillGitHub.exe') -Groups @('Quill GitHub') -SharedRuntime $true -RefId 'quillgithub'),
    (New-ProductDef -Id 'press' -Name 'QuillPress' `
        -Guids @('B6A5DE30-4C63-4B3A-A7CE-2D1C5A63F901') -Folders @('QuillPress') `
        -Exes @('QuillPress.exe') -Groups @('QuillPress') -SharedRuntime $true -RefId 'quillpress')
)

# standalone\runtime\installer\quillville-runtime.iss: one AppId per slot.
# 3.13 is {...9137}, 3.13-beta {...9138}, later slots {...9137}-<slot>.
$script:RuntimeGuidStem = '6D6B0E7C-51A4-4B5E-9E0D-2F8B4C0A913'
$script:RuntimeExe = 'QuillVilleRuntime.exe'

# The family's shared data folder (%APPDATA%\Quill, quill\core\paths.py) and
# what inside it is a large, re-downloadable offline model.
$script:FamilyModelNames = @('models', 'speech-models', 'kokoro-models', 'piper-models',
    'speech-engine', 'engine-packs', 'speech', 'ocr')

# What QUILL itself may create in a custom data folder: the list installer\quill.iss
# RemoveQuillOwnedEntries uses. In a custom folder only these names are touched.
$script:CustomFolderNames = @('QuillVille', 'agents', 'ai', 'ai-activity', 'ai_audio_settings.json',
    'audio-studio-recent-audiobooks.json', 'audio-studio-recent-source-folders.json', 'autosave',
    'backups', 'bookmarks.json', 'browser-preview', 'browser-reader', 'cache', 'comtypes_gen',
    'converter', 'crash-reports', 'custom-profiles.json', 'diagnostics', 'dictionaries',
    'engine-packs', 'features.json', 'github-temp', 'github_documents', 'github_inbox_rules.json',
    'header_footer.json', 'inbox', 'installed.json', 'ipc', 'keyboard-shortcuts', 'keymap.json',
    'keys.enc', 'kokoro-models', 'library', 'logs', 'macros.json', 'media_bookmarks.json',
    'menu_customization.json', 'mobi-pictures', 'models', 'new-install-marker-consumed.json', 'ocr',
    'ocr_jobs', 'palette-usage.json', 'piper-models', 'podcast-chapter-ai', 'podcast-clips.json',
    'podcasts', 'prompts.json', 'radio', 'radio_recordings', 'recent-pinned.json', 'recent.json',
    'recovery', 'recovery_state.json', 'restore_points', 'running.pid', 'safety', 'scribe',
    'search-history.json', 'sessions', 'settings.json', 'shared', 'skills', 'speech', 'speech-engine',
    'speech-models', 'speech-providers', 'speech-settings.json', 'spell', 'ssh', 'ssh-temp',
    'sticky-notes.json', 'studio-capture-ai.json', 'studio-capture-workspaces.json', 'studio-captures',
    'studio-descriptions', 'tools', 'trusted_locations.json', 'undo', 'unlock_codes.json', 'updates',
    'user-guide', 'vendor', 'voice-blacklist.json', 'watch', 'webview2', 'whats-new',
    'storage-mode.json', 'pending-data-location.json', 'data-location-migration-notice.json',
    'pending-legacy-import.json', 'legacy-import-declined.json')

# File extensions the installers register (union of every [Registry] section);
# HKLM is searched only for these, since walking every class there is slow.
$script:KnownExtensions = @('.3g2', '.3gp', '.aa3', '.aac', '.ac3', '.aif', '.aifc', '.aiff', '.alac',
    '.amr', '.ape', '.asf', '.au', '.avi', '.awb', '.bmp', '.bwf', '.caf', '.csv', '.dff', '.divx',
    '.docx', '.dsf', '.dts', '.dv', '.eac3', '.ec3', '.epub', '.f4v', '.flac', '.flv', '.gif', '.gsm',
    '.heic', '.heif', '.htm', '.html', '.it', '.jpeg', '.jpg', '.json', '.log', '.m2t', '.m2ts',
    '.m3u', '.m3u8', '.m4a', '.m4b', '.m4r', '.m4v', '.markdown', '.md', '.mdx', '.mka', '.mkv',
    '.mlp', '.mod', '.mov', '.mp1', '.mp2', '.mp3', '.mp4', '.mpa', '.mpc', '.mpe', '.mpeg', '.mpg',
    '.mts', '.mxf', '.nut', '.odt', '.oga', '.ogg', '.ogv', '.oma', '.opml', '.opus', '.pdf', '.pls',
    '.png', '.qaf', '.qt', '.ra', '.rf64', '.rm', '.rmvb', '.rst', '.rtf', '.s3m', '.shn', '.snd',
    '.spx', '.tak', '.text', '.thd', '.tif', '.tiff', '.tta', '.txt', '.vob', '.voc', '.w64', '.wav',
    '.weba', '.webm', '.webp', '.wma', '.wmv', '.wtv', '.wv', '.xhtml', '.xm')

$script:RunKey = 'Software\Microsoft\Windows\CurrentVersion\Run'
$script:RunOnceKey = 'Software\Microsoft\Windows\CurrentVersion\RunOnce'
$script:UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall'
$script:NotepadKey = 'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\notepad.exe'

# ---------------------------------------------------------------------------
# Environment: the real computer, or the test sandbox.
# ---------------------------------------------------------------------------

function Initialize-Environment {
    $testRoot = [Environment]::GetEnvironmentVariable('QUILL_REMOVAL_TEST_ROOT')
    $testReg = [Environment]::GetEnvironmentVariable('QUILL_REMOVAL_TEST_REGISTRY')
    $e = @{}
    if ($testRoot) {
        # Test mode: every folder lives under the sandbox and every registry
        # key under HKCU\Software\QuillRemovalToolTest\..., so a test can
        # never reach the real computer. Nothing outside is run or changed.
        if (-not $testReg -or -not $testReg.StartsWith('Software\QuillRemovalToolTest\', [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Test mode needs QUILL_REMOVAL_TEST_REGISTRY under Software\QuillRemovalToolTest\.'
        }
        $root = [IO.Path]::GetFullPath($testRoot)
        $e.TestMode = $true
        $e.TestRoot = $root
        $e.TestRegistry = $testReg.TrimEnd('\')
        $e.IsAdmin = ([Environment]::GetEnvironmentVariable('QUILL_REMOVAL_TEST_ADMIN') -eq '1')
        $e.UserProfile = Join-Path $root 'User'
        $e.AppData = Join-Path $root 'User\AppData\Roaming'
        $e.LocalAppData = Join-Path $root 'User\AppData\Local'
        $e.ProgramFiles = Join-Path $root 'Program Files'
        $e.ProgramFilesX86 = Join-Path $root 'Program Files (x86)'
        $e.ProgramData = Join-Path $root 'ProgramData'
        $e.Desktop = Join-Path $root 'User\Desktop'
        $e.Documents = Join-Path $root 'User\Documents'
        $e.PublicDesktop = Join-Path $root 'Public\Desktop'
        $e.Windows = Join-Path $root 'Windows'
        $e.Temp = Join-Path $root 'Temp'
    }
    else {
        $e.TestMode = $false
        $e.TestRoot = ''
        $e.TestRegistry = ''
        $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
        $e.IsAdmin = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
        $e.UserProfile = [Environment]::GetFolderPath('UserProfile')
        $e.AppData = [Environment]::GetFolderPath('ApplicationData')
        $e.LocalAppData = [Environment]::GetFolderPath('LocalApplicationData')
        $e.ProgramFiles = $env:ProgramW6432
        if (-not $e.ProgramFiles) { $e.ProgramFiles = [Environment]::GetFolderPath('ProgramFiles') }
        $e.ProgramFilesX86 = ${env:ProgramFiles(x86)}
        if (-not $e.ProgramFilesX86) { $e.ProgramFilesX86 = $e.ProgramFiles }
        $e.ProgramData = [Environment]::GetFolderPath('CommonApplicationData')
        $e.Desktop = [Environment]::GetFolderPath('Desktop')
        $e.Documents = [Environment]::GetFolderPath('MyDocuments')
        $e.PublicDesktop = [Environment]::GetFolderPath('CommonDesktopDirectory')
        $e.Windows = [Environment]::GetFolderPath('Windows')
        $e.Temp = [IO.Path]::GetTempPath()
    }
    $e.Downloads = Join-Path $e.UserProfile 'Downloads'
    $e.UserPrograms = Join-Path $e.LocalAppData 'Programs'
    $e.StartMenu = Join-Path $e.AppData 'Microsoft\Windows\Start Menu\Programs'
    $e.CommonStartMenu = Join-Path $e.ProgramData 'Microsoft\Windows\Start Menu\Programs'
    $e.Startup = Join-Path $e.StartMenu 'Startup'
    $e.CommonStartup = Join-Path $e.CommonStartMenu 'Startup'
    $e.SendTo = Join-Path $e.AppData 'Microsoft\Windows\SendTo'
    $e.RuntimeRoot = Join-Path $e.LocalAppData 'QuillVille\Runtime'
    $e.FamilyData = Join-Path $e.AppData 'Quill'
    $e.Stamp = (Get-Date).ToString('yyyyMMdd-HHmmss')
    return $e
}

$script:E = Initialize-Environment

# ---------------------------------------------------------------------------
# Output, log and questions. Plain sentences only: no colour, no tables, no
# progress bars and no clearing the screen, so a screen reader reads every
# line in order and nothing is lost.
# ---------------------------------------------------------------------------

$script:LogPath = ''
$script:LogLines = New-Object System.Collections.Generic.List[string]

function Add-LogLine([string]$Text) {
    $line = '{0}  {1}' -f (Get-Date).ToString('HH:mm:ss'), $Text
    $script:LogLines.Add($line)
    if ($script:LogPath) {
        try { [IO.File]::AppendAllText($script:LogPath, $line + [Environment]::NewLine, (New-Object Text.UTF8Encoding($false))) }
        catch { $script:LogPath = '' }
    }
}

function Say([string]$Text = '') {
    Write-Host $Text
    Add-LogLine $Text
}

function Initialize-Log {
    $path = $Log
    if (-not $path) { $path = Join-Path $script:E.Desktop ('QuillRemovalTool-{0}.log' -f $script:E.Stamp) }
    try {
        $full = [IO.Path]::GetFullPath($path)
        $dir = Split-Path -Parent $full
        if ($dir -and -not (Test-Path -LiteralPath $dir)) { [void](New-Item -ItemType Directory -Path $dir -Force) }
        [IO.File]::AppendAllText($full, '', (New-Object Text.UTF8Encoding($false)))
        $script:LogPath = $full
        foreach ($line in $script:LogLines) {
            [IO.File]::AppendAllText($full, $line + [Environment]::NewLine, (New-Object Text.UTF8Encoding($false)))
        }
    }
    catch {
        $script:LogPath = ''
        Write-Host "The log could not be written to $path. The tool will continue without a log file."
    }
}

class NoAnswerException : System.Exception {
    NoAnswerException() : base('No answer was given.') {}
}

function Read-Answer([string]$Prompt) {
    if ([Console]::IsInputRedirected) {
        Write-Host $Prompt
        $answer = [Console]::In.ReadLine()
    }
    else {
        $answer = Read-Host -Prompt $Prompt
    }
    if ($null -eq $answer) { throw [NoAnswerException]::new() }
    Add-LogLine ('Answer: {0}' -f $answer)
    return $answer.Trim()
}

# Ask one question with numbered choices. Each choice is @(label, words...).
# Returns the 1-based number chosen. Repeats the question on a wrong answer.
function Ask-Choice([string]$Question, [object[]]$Choices) {
    for ($attempt = 0; $attempt -lt 10; $attempt++) {
        Say ''
        Say $Question
        for ($i = 0; $i -lt $Choices.Count; $i++) {
            Say ('{0}. {1}' -f ($i + 1), $Choices[$i][0])
        }
        $answer = Read-Answer ('Type a number from 1 to {0}, then press Enter' -f $Choices.Count)
        $number = 0
        if ([int]::TryParse($answer, [ref]$number) -and $number -ge 1 -and $number -le $Choices.Count) {
            return $number
        }
        $word = $answer.ToLowerInvariant()
        for ($i = 0; $i -lt $Choices.Count; $i++) {
            $words = @($Choices[$i] | Select-Object -Skip 1)
            if ($words -contains $word) { return ($i + 1) }
        }
        Say ('"{0}" is not one of the choices. Please type a number from 1 to {1}. The question again:' -f $answer, $Choices.Count)
    }
    throw [NoAnswerException]::new()
}

function Ask-YesNo([string]$Question, [string]$YesLabel, [string]$NoLabel) {
    $n = Ask-Choice $Question @(@($YesLabel, 'yes', 'y'), @($NoLabel, 'no', 'n'))
    return ($n -eq 1)
}

# ---------------------------------------------------------------------------
# Paths and safety. Nothing is ever deleted unless it is inside a folder this
# run verified as QUILL's, and never a protected folder itself.
# ---------------------------------------------------------------------------

$script:AllowedRoots = New-Object System.Collections.Generic.List[string]

function Get-FullPath([string]$Path) {
    if (-not $Path) { return '' }
    $expanded = [Environment]::ExpandEnvironmentVariables($Path.Trim().Trim('"'))
    try { return [IO.Path]::GetFullPath($expanded).TrimEnd('\') } catch { return '' }
}

function Test-SamePath([string]$A, [string]$B) {
    return [string]::Equals((Get-FullPath $A), (Get-FullPath $B), [StringComparison]::OrdinalIgnoreCase)
}

function Test-Inside([string]$Path, [string]$Root) {
    $p = Get-FullPath $Path
    $r = Get-FullPath $Root
    if (-not $p -or -not $r) { return $false }
    if ([string]::Equals($p, $r, [StringComparison]::OrdinalIgnoreCase)) { return $true }
    return $p.StartsWith($r + '\', [StringComparison]::OrdinalIgnoreCase)
}

function Get-ProtectedRoots {
    $e = $script:E
    $list = @($e.UserProfile, $e.AppData, $e.LocalAppData, $e.UserPrograms, $e.ProgramFiles,
        $e.ProgramFilesX86, $e.ProgramData, $e.Desktop, $e.Documents, $e.Downloads,
        $e.PublicDesktop, $e.Windows, $e.Temp, $e.StartMenu, $e.CommonStartMenu, $e.Startup,
        $e.CommonStartup, $e.SendTo, (Join-Path $e.LocalAppData 'QuillVille'), $e.RuntimeRoot)
    if ($e.TestMode) { $list += $e.TestRoot }
    return @($list | Where-Object { $_ })
}

function Test-ProtectedPath([string]$Path) {
    $p = Get-FullPath $Path
    if (-not $p) { return $true }
    # A drive root, or a share root such as \\server\share.
    if ($p -match '^[A-Za-z]:\\?$' -or $p -match '^\\\\[^\\]+\\[^\\]+$') { return $true }
    foreach ($root in Get-ProtectedRoots) {
        if (Test-SamePath $p $root) { return $true }
    }
    return $false
}

function Add-AllowedRoot([string]$Path) {
    $p = Get-FullPath $Path
    if (-not $p -or (Test-ProtectedPath $p)) { return }
    if ($script:E.TestMode -and -not (Test-Inside $p $script:E.TestRoot)) { return }
    foreach ($r in $script:AllowedRoots) { if (Test-SamePath $r $p) { return } }
    $script:AllowedRoots.Add($p)
}

function Test-ReparseInPath([string]$Path, [string]$Root) {
    # True when the path, or any folder between it and the verified root,
    # is a junction or symbolic link.
    $current = Get-FullPath $Path
    $stop = Get-FullPath $Root
    while ($current -and $current.Length -ge $stop.Length) {
        try {
            $item = Get-Item -LiteralPath $current -Force -ErrorAction Stop
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { return $true }
        }
        catch { }
        if (Test-SamePath $current $stop) { break }
        $current = Split-Path -Parent $current
    }
    return $false
}

function Assert-SafeToDelete([string]$Path) {
    $p = Get-FullPath $Path
    if (-not $p) { throw 'The path is empty.' }
    if (Test-ProtectedPath $p) { throw "Refused: $p is a protected folder, not one of QUILL's." }
    if ($script:E.TestMode -and -not (Test-Inside $p $script:E.TestRoot)) { throw "Refused: $p is outside the test sandbox." }
    $root = $null
    foreach ($r in $script:AllowedRoots) { if (Test-Inside $p $r) { $root = $r; break } }
    if (-not $root) { throw "Refused: $p is not inside a folder this tool verified as QUILL's." }
    $parent = Split-Path -Parent $root
    if ((Test-Path -LiteralPath $p) -and (Test-ReparseInPath (Split-Path -Parent $p) $root)) {
        throw "Refused: $p is reached through a link, which the tool does not follow."
    }
    [void]$parent
}

function Get-FolderSize([string]$Path) {
    $total = [int64]0
    if (-not (Test-Path -LiteralPath $Path)) { return $total }
    $stack = New-Object System.Collections.Generic.Stack[string]
    $stack.Push($Path)
    while ($stack.Count -gt 0) {
        $dir = $stack.Pop()
        try { $children = @(Get-ChildItem -LiteralPath $dir -Force -ErrorAction Stop) } catch { continue }
        foreach ($c in $children) {
            if ($c.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
            if ($c.PSIsContainer) { $stack.Push($c.FullName) } else { $total += $c.Length }
        }
    }
    return $total
}

function Format-Size([int64]$Bytes) {
    if ($Bytes -ge 1GB) { return ('{0:N1} gigabytes' -f ($Bytes / 1GB)) }
    if ($Bytes -ge 1MB) { return ('{0:N0} megabytes' -f ($Bytes / 1MB)) }
    if ($Bytes -ge 1KB) { return ('{0:N0} kilobytes' -f ($Bytes / 1KB)) }
    return ('{0} bytes' -f $Bytes)
}

# Delete a file or folder without ever following a junction or symbolic link:
# a link is removed as a link, and what it points to is left alone.
function Remove-TreeSafely([string]$Path, [System.Collections.Generic.List[string]]$Failed, [string[]]$Except = @()) {
    try { $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop } catch { return }
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        try {
            if ($item.PSIsContainer) { [IO.Directory]::Delete($Path, $false) } else { [IO.File]::Delete($Path) }
        }
        catch { $Failed.Add($Path) }
        return
    }
    if ($item.PSIsContainer) {
        $kept = $false
        try { $children = @(Get-ChildItem -LiteralPath $Path -Force -ErrorAction Stop) } catch { $Failed.Add($Path); return }
        foreach ($child in $children) {
            if ($Except -contains $child.Name) { $kept = $true; continue }
            Remove-TreeSafely $child.FullName $Failed
        }
        if ($kept) { return }
        try { [IO.Directory]::Delete($Path, $false) }
        catch {
            # Not empty because something inside was locked; that is already listed.
            if (@(Get-ChildItem -LiteralPath $Path -Force -ErrorAction SilentlyContinue).Count -eq 0) { $Failed.Add($Path) }
        }
    }
    else {
        try {
            if ($item.IsReadOnly) { $item.IsReadOnly = $false }
            [IO.File]::Delete($Path)
        }
        catch { $Failed.Add($Path) }
    }
}

# ---------------------------------------------------------------------------
# Registry access through .NET, so both 32- and 64-bit views can be read and
# the test sandbox can stand in for HKCU and HKLM.
# ---------------------------------------------------------------------------

function Open-RegBase([string]$Hive, [string]$View) {
    if ($script:E.TestMode) {
        $cu = [Microsoft.Win32.RegistryKey]::OpenBaseKey([Microsoft.Win32.RegistryHive]::CurrentUser, [Microsoft.Win32.RegistryView]::Default)
        $sub = $cu.CreateSubKey(('{0}\{1}{2}' -f $script:E.TestRegistry, $Hive, $View))
        $cu.Dispose()
        return $sub
    }
    $h = [Microsoft.Win32.RegistryHive]::CurrentUser
    if ($Hive -eq 'HKLM') { $h = [Microsoft.Win32.RegistryHive]::LocalMachine }
    $v = [Microsoft.Win32.RegistryView]::Default
    if ($View -eq '64') { $v = [Microsoft.Win32.RegistryView]::Registry64 }
    if ($View -eq '32') { $v = [Microsoft.Win32.RegistryView]::Registry32 }
    return [Microsoft.Win32.RegistryKey]::OpenBaseKey($h, $v)
}

function Get-RegViews {
    # HKCU has one view; HKLM is searched in both.
    return @(@('HKCU', ''), @('HKLM', '64'), @('HKLM', '32'))
}

function Get-RegSubKeyNames([string]$Hive, [string]$View, [string]$Path) {
    $base = Open-RegBase $Hive $View
    try {
        $key = $base.OpenSubKey($Path)
        if (-not $key) { return @() }
        try { return @($key.GetSubKeyNames()) } finally { $key.Dispose() }
    }
    catch { return @() }
    finally { $base.Dispose() }
}

function Test-RegKey([string]$Hive, [string]$View, [string]$Path) {
    $base = Open-RegBase $Hive $View
    try {
        $key = $base.OpenSubKey($Path)
        if ($key) { $key.Dispose(); return $true }
        return $false
    }
    catch { return $false }
    finally { $base.Dispose() }
}

function Get-RegValueMap([string]$Hive, [string]$View, [string]$Path) {
    $map = @{}
    $base = Open-RegBase $Hive $View
    try {
        $key = $base.OpenSubKey($Path)
        if (-not $key) { return $map }
        try {
            foreach ($name in $key.GetValueNames()) {
                $map[$name] = [string]$key.GetValue($name, '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
            }
        }
        finally { $key.Dispose() }
    }
    catch { }
    finally { $base.Dispose() }
    return $map
}

function Remove-RegKeyTree([string]$Hive, [string]$View, [string]$Path) {
    $base = Open-RegBase $Hive $View
    try {
        $key = $base.OpenSubKey($Path)
        if (-not $key) { return 'Already gone' }
        $key.Dispose()
        $base.DeleteSubKeyTree($Path, $false)
        return 'Done'
    }
    finally { $base.Dispose() }
}

function Remove-RegValue([string]$Hive, [string]$View, [string]$Path, [string]$Name) {
    $base = Open-RegBase $Hive $View
    try {
        $key = $base.OpenSubKey($Path, $true)
        if (-not $key) { return 'Already gone' }
        try {
            if ($key.GetValueNames() -notcontains $Name) { return 'Already gone' }
            $key.DeleteValue($Name, $false)
            return 'Done'
        }
        finally { $key.Dispose() }
    }
    finally { $base.Dispose() }
}

function Set-RegString([string]$Hive, [string]$View, [string]$Path, [string]$Name, [string]$Value) {
    $base = Open-RegBase $Hive $View
    try {
        $key = $base.CreateSubKey($Path)
        try { $key.SetValue($Name, $Value, [Microsoft.Win32.RegistryValueKind]::String) } finally { $key.Dispose() }
    }
    finally { $base.Dispose() }
}

function Get-RegLabel([string]$Hive, [string]$View, [string]$Path, [string]$Name = '') {
    $label = $Hive
    if ($View -eq '32') { $label = 'HKLM (32-bit view)' }
    $text = '{0}\{1}' -f $label, $Path
    if ($Name) { $text = '{0}, value {1}' -f $text, $Name }
    return $text
}

# ---------------------------------------------------------------------------
# Small helpers for commands and shortcuts.
# ---------------------------------------------------------------------------

function Get-CommandExe([string]$Command) {
    # The program a Run value or shortcut starts: the first, possibly quoted, token.
    $text = ''
    if ($Command) { $text = $Command.Trim() }
    if (-not $text) { return '' }
    if ($text.StartsWith('"')) {
        $end = $text.IndexOf('"', 1)
        if ($end -gt 0) { return $text.Substring(1, $end - 1) }
        return $text.Substring(1)
    }
    $lower = $text.ToLowerInvariant()
    $at = $lower.IndexOf('.exe')
    if ($at -gt 0) { return $text.Substring(0, $at + 4) }
    return ($text -split ' ')[0]
}

$script:Shell = $null
function Get-ShortcutTarget([string]$Path) {
    try {
        if (-not $script:Shell) { $script:Shell = New-Object -ComObject WScript.Shell }
        $link = $script:Shell.CreateShortcut($Path)
        return [string]$link.TargetPath
    }
    catch { return '' }
}

function Get-IniValue([string]$Path, [string]$Section, [string]$Key) {
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    $current = ''
    try { $lines = [IO.File]::ReadAllLines($Path) } catch { return '' }
    foreach ($raw in $lines) {
        $line = $raw.Trim()
        if ($line -match '^\[(.+)\]$') { $current = $Matches[1].Trim(); continue }
        if ($current -ieq $Section -and $line -match '^([^=]+)=(.*)$' -and $Matches[1].Trim() -ieq $Key) {
            return $Matches[2].Trim()
        }
    }
    return ''
}

function Get-ProductByExe([string]$ExePath) {
    if (-not $ExePath) { return $null }
    $leaf = Split-Path -Leaf $ExePath
    foreach ($d in $script:Catalogue) {
        foreach ($x in $d.Exes) { if ($x -ieq $leaf) { return $d } }
    }
    return $null
}

# ---------------------------------------------------------------------------
# Detection.
# ---------------------------------------------------------------------------

function New-Found([object]$Def) {
    [pscustomobject]@{
        Def = $Def
        Entries = New-Object System.Collections.Generic.List[object]
        Folders = New-Object System.Collections.Generic.List[object]
        Portables = New-Object System.Collections.Generic.List[object]
        Unverified = New-Object System.Collections.Generic.List[string]
        Shortcuts = New-Object System.Collections.Generic.List[object]
        Startup = New-Object System.Collections.Generic.List[object]
        Tasks = New-Object System.Collections.Generic.List[object]
        # What the product took over in Windows: Notepad, file types and
        # Open With, links (URL protocols), right-click verbs and Send To.
        Takeovers = New-Object System.Collections.Generic.List[object]
        Restore = @{}
        Processes = New-Object System.Collections.Generic.List[object]
        Data = New-Object System.Collections.Generic.List[object]
        Models = New-Object System.Collections.Generic.List[object]
        Slots = New-Object System.Collections.Generic.List[string]
        Version = ''
        Remove = $false
        RemovePortable = $false
        DataChoice = 'keep'
        ModelChoice = 'keep'
    }
}

$script:Found = [ordered]@{}
foreach ($d in $script:Catalogue) { $script:Found[$d.Id] = New-Found $d }
$script:Runtimes = New-Object System.Collections.Generic.List[object]
$script:Family = [pscustomobject]@{
    Data = New-Object System.Collections.Generic.List[object]
    Models = New-Object System.Collections.Generic.List[object]
    Custom = ''
    Credentials = New-Object System.Collections.Generic.List[string]
    DataChoice = 'keep'
    ModelChoice = 'keep'
    CredentialChoice = 'keep'
}
$script:ExtraProcesses = New-Object System.Collections.Generic.List[object]

function Get-ProductFolders([object]$F) {
    $all = New-Object System.Collections.Generic.List[object]
    foreach ($x in $F.Folders) { $all.Add($x) }
    foreach ($x in $F.Portables) { $all.Add($x) }
    return ,$all
}

function Get-Scope([string]$Path) {
    foreach ($r in @($script:E.ProgramFiles, $script:E.ProgramFilesX86, $script:E.ProgramData, $script:E.PublicDesktop)) {
        if ($r -and (Test-Inside $Path $r)) { return 'Machine' }
    }
    return 'User'
}

function Add-Folder([object]$F, [string]$Path, [string]$Kind, [string]$Version = '') {
    $p = Get-FullPath $Path
    foreach ($x in $F.Folders) { if (Test-SamePath $x.Path $p) { return } }
    $F.Folders.Add([pscustomobject]@{ Path = $p; Kind = $Kind; Scope = (Get-Scope $p); Version = $Version })
    Add-AllowedRoot $p
}

function Test-ProductFolder([object]$Def, [string]$Path) {
    # A folder counts as this product's only with evidence inside it: its
    # launcher, the version file every current installer writes, or an
    # Inno uninstaller whose log names this product.
    if (-not (Test-Path -LiteralPath $Path -PathType Container)) { return $false }
    foreach ($x in $Def.Exes) { if (Test-Path -LiteralPath (Join-Path $Path $x)) { return $true } }
    if (Test-Path -LiteralPath (Join-Path $Path 'quill-app-version.ini')) { return $true }
    $dat = Join-Path $Path 'unins000.dat'
    if (Test-Path -LiteralPath $dat) {
        try {
            $bytes = [IO.File]::ReadAllBytes($dat)
            $text = [Text.Encoding]::ASCII.GetString($bytes, 0, [Math]::Min($bytes.Length, 4096))
            foreach ($g in $Def.Guids) { if ($text.IndexOf($g, [StringComparison]::OrdinalIgnoreCase) -ge 0) { return $true } }
        }
        catch { }
    }
    return $false
}

function Find-UninstallEntries {
    foreach ($hv in Get-RegViews) {
        $hive = $hv[0]; $view = $hv[1]
        foreach ($name in Get-RegSubKeyNames $hive $view $script:UninstallKey) {
            $upper = $name.ToUpperInvariant()
            $path = '{0}\{1}' -f $script:UninstallKey, $name
            if ($upper.Contains($script:RuntimeGuidStem)) {
                $v = Get-RegValueMap $hive $view $path
                $script:RuntimeEntries.Add([pscustomobject]@{ Hive = $hive; View = $view; Path = $path; Values = $v })
                continue
            }
            foreach ($d in $script:Catalogue) {
                $match = $false
                foreach ($g in $d.Guids) { if ($upper.Contains($g)) { $match = $true } }
                if (-not $match) { continue }
                $v = Get-RegValueMap $hive $view $path
                $location = ''
                foreach ($k in @('InstallLocation', 'Inno Setup: App Path')) {
                    if ($v.ContainsKey($k) -and $v[$k]) { $location = Get-FullPath $v[$k]; break }
                }
                $uninstaller = ''
                if ($v.ContainsKey('UninstallString')) { $uninstaller = Get-FullPath (Get-CommandExe $v['UninstallString']) }
                $entry = [pscustomobject]@{
                    Hive = $hive; View = $view; Path = $path
                    DisplayName = $(if ($v.ContainsKey('DisplayName')) { $v['DisplayName'] } else { $d.Name })
                    Version = $(if ($v.ContainsKey('DisplayVersion')) { $v['DisplayVersion'] } else { '' })
                    Location = $location; Uninstaller = $uninstaller
                    LocationExists = [bool]($location -and (Test-Path -LiteralPath $location))
                    UninstallerExists = [bool]($uninstaller -and (Test-Path -LiteralPath $uninstaller))
                    Scope = $(if ($hive -eq 'HKLM') { 'Machine' } else { 'User' })
                }
                $f = $script:Found[$d.Id]
                $f.Entries.Add($entry)
                if ($entry.Version -and -not $f.Version) { $f.Version = $entry.Version }
                if ($entry.LocationExists -and -not (Test-ProtectedPath $location)) { Add-Folder $f $location 'install' $entry.Version }
            }
        }
    }
}
$script:RuntimeEntries = New-Object System.Collections.Generic.List[object]

function Find-InstallFolders {
    foreach ($d in $script:Catalogue) {
        $f = $script:Found[$d.Id]
        foreach ($name in $d.Folders) {
            foreach ($base in @($script:E.UserPrograms, $script:E.ProgramFiles, $script:E.ProgramFilesX86)) {
                if (-not $base) { continue }
                $candidate = Join-Path $base $name
                if (-not (Test-Path -LiteralPath $candidate -PathType Container)) { continue }
                if (Test-ProductFolder $d $candidate) { Add-Folder $f $candidate 'install' }
                else {
                    $already = $false
                    foreach ($x in $f.Folders) { if (Test-SamePath $x.Path $candidate) { $already = $true } }
                    if (-not $already) { $f.Unverified.Add((Get-FullPath $candidate)) }
                }
            }
        }
        foreach ($folder in $f.Folders) {
            if (-not $f.Version) {
                $ver = Get-IniValue (Join-Path $folder.Path 'quill-app-version.ini') 'app' 'version'
                if ($ver) { $f.Version = $ver; $folder.Version = $ver }
            }
        }
    }
}

function Test-PortableEvidence([string]$Path) {
    # quill\core\storage_mode.py _has_portable_evidence: a launcher with a
    # data folder beside it, the legacy run-quill.cmd, or Capture's flag file.
    if (Test-Path -LiteralPath (Join-Path $Path 'run-quill.cmd')) { return (Get-ProductByExe 'quill.exe') }
    if ((Test-Path -LiteralPath (Join-Path $Path 'QuillCapture.exe')) -and (Test-Path -LiteralPath (Join-Path $Path 'capture-portable.flag'))) {
        return (Get-ProductByExe 'QuillCapture.exe')
    }
    if (-not (Test-Path -LiteralPath (Join-Path $Path 'data') -PathType Container)) { return $null }
    foreach ($d in $script:Catalogue) {
        foreach ($x in $d.Exes) { if (Test-Path -LiteralPath (Join-Path $Path $x)) { return $d } }
    }
    return $null
}

function Add-PortableCandidate([string]$Path, [bool]$Typed) {
    $p = Get-FullPath $Path
    if (-not $p -or (Test-ProtectedPath $p)) { return $false }
    if (-not (Test-Path -LiteralPath $p -PathType Container)) { return $false }
    try { if ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { return $false } } catch { return $false }
    $def = Test-PortableEvidence $p
    if (-not $def) { return $false }
    foreach ($f in $script:Found.Values) {
        foreach ($x in $f.Folders) { if (Test-SamePath $x.Path $p) { return $true } }
        foreach ($x in $f.Portables) { if (Test-SamePath $x.Path $p) { return $true } }
    }
    $f = $script:Found[$def.Id]
    $ver = Get-IniValue (Join-Path $p 'quill-app-version.ini') 'app' 'version'
    $f.Portables.Add([pscustomobject]@{ Path = $p; Version = $ver; Scope = (Get-Scope $p); Typed = $Typed })
    Add-AllowedRoot $p
    return $true
}

function Find-Portables {
    $roots = @($script:E.Desktop, $script:E.Downloads, $script:E.Documents, $script:E.UserProfile)
    foreach ($root in $roots) {
        if (-not $root -or -not (Test-Path -LiteralPath $root -PathType Container)) { continue }
        try { $level1 = @(Get-ChildItem -LiteralPath $root -Directory -Force -ErrorAction Stop) } catch { continue }
        foreach ($d1 in $level1) {
            if ($d1.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
            if ($d1.Name -ieq 'AppData') { continue }
            if (Add-PortableCandidate $d1.FullName $false) { continue }
            try { $level2 = @(Get-ChildItem -LiteralPath $d1.FullName -Directory -Force -ErrorAction Stop) } catch { continue }
            foreach ($d2 in $level2) {
                if ($d2.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
                [void](Add-PortableCandidate $d2.FullName $false)
            }
        }
    }
    foreach ($typed in $PortableFolder) {
        if (-not (Add-PortableCandidate $typed $true)) {
            Say ('The folder {0} does not look like a portable QUILL copy, so it will be left alone.' -f $typed)
        }
    }
}

function Find-RuntimeSlots {
    $root = $script:E.RuntimeRoot
    if (Test-Path -LiteralPath $root -PathType Container) {
        foreach ($dir in @(Get-ChildItem -LiteralPath $root -Directory -Force -ErrorAction SilentlyContinue)) {
            if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
            $marker = Join-Path $dir.FullName 'quillville-runtime.json'
            $exe = Join-Path $dir.FullName $script:RuntimeExe
            $python = ''
            if (Test-Path -LiteralPath $marker) {
                try {
                    $text = [IO.File]::ReadAllText($marker)
                    if ($text -match '"python"\s*:\s*"([^"]+)"') { $python = $Matches[1] }
                }
                catch { }
            }
            $complete = (Test-Path -LiteralPath $marker) -and (Test-Path -LiteralPath $exe)
            $script:Runtimes.Add([pscustomobject]@{
                    Slot = $dir.Name; Path = $dir.FullName; Python = $python; Complete = $complete
                    Size = (Get-FolderSize $dir.FullName); Users = New-Object System.Collections.Generic.List[string]
                    Entries = New-Object System.Collections.Generic.List[object]; Remove = $false
                })
            Add-AllowedRoot $dir.FullName
        }
    }
    foreach ($entry in $script:RuntimeEntries) {
        $location = ''
        foreach ($k in @('InstallLocation', 'Inno Setup: App Path')) {
            if ($entry.Values.ContainsKey($k) -and $entry.Values[$k]) { $location = Get-FullPath $entry.Values[$k]; break }
        }
        $slot = $null
        foreach ($r in $script:Runtimes) { if ($location -and (Test-SamePath $r.Path $location)) { $slot = $r } }
        if (-not $slot) {
            $name = Split-Path -Leaf $location
            if (-not $name) { $name = 'unknown' }
            $slot = [pscustomobject]@{
                Slot = $name; Path = $location; Python = ''; Complete = $false; Size = [int64]0
                Users = New-Object System.Collections.Generic.List[string]
                Entries = New-Object System.Collections.Generic.List[object]; Remove = $false
            }
            $script:Runtimes.Add($slot)
        }
        $slot.Entries.Add($entry)
    }
}

function Find-RuntimeUsers {
    # Which present products run on which runtime slot. The installers write
    # [runtime] slot= into {app}\quill-app-version.ini (installer\shared-runtime.iss);
    # an app installed before that runs on an older Stable slot, so it keeps
    # every Stable slot, as quill\core\runtime_reclaim.py does.
    foreach ($f in $script:Found.Values) {
        if (-not $f.Def.SharedRuntime) { continue }
        foreach ($folder in $f.Folders) {
            if (-not (Test-Path -LiteralPath $folder.Path)) { continue }
            if ((Test-Path -LiteralPath (Join-Path $folder.Path 'python.exe')) -or (Test-Path -LiteralPath (Join-Path $folder.Path '_internal\python.exe'))) { continue }
            $hasLauncher = $false
            foreach ($x in $f.Def.Exes) { if (Test-Path -LiteralPath (Join-Path $folder.Path $x)) { $hasLauncher = $true } }
            if (-not $hasLauncher) { continue }
            $slot = Get-IniValue (Join-Path $folder.Path 'quill-app-version.ini') 'runtime' 'slot'
            foreach ($r in $script:Runtimes) {
                $uses = $false
                if ($slot) { $uses = ($r.Slot -ieq $slot) }
                else { $uses = ($r.Slot -notmatch '-') }
                if ($uses -and -not $r.Users.Contains($f.Def.Id)) { $r.Users.Add($f.Def.Id) }
            }
            if ($slot -and -not $f.Slots.Contains($slot)) { $f.Slots.Add($slot) }
        }
    }
}

function Find-Shortcuts {
    $verified = @()
    foreach ($f in $script:Found.Values) { foreach ($x in $f.Folders) { $verified += , @($f, $x.Path) }; foreach ($x in $f.Portables) { $verified += , @($f, $x.Path) } }
    $owner = {
        param([string]$Target)
        if (-not $Target) { return $null }
        foreach ($pair in $verified) { if (Test-Inside $Target $pair[1]) { return $pair[0] } }
        foreach ($r in $script:Runtimes) { if ($r.Path -and (Test-Inside $Target $r.Path)) { return 'runtime' } }
        return $null
    }
    # Start menu groups: the folder named for the product (DefaultGroupName).
    foreach ($menu in @($script:E.StartMenu, $script:E.CommonStartMenu)) {
        foreach ($f in $script:Found.Values) {
            foreach ($g in $f.Def.Groups) {
                $dir = Join-Path $menu $g
                if (-not (Test-Path -LiteralPath $dir -PathType Container)) { continue }
                $links = @(Get-ChildItem -LiteralPath $dir -Filter '*.lnk' -Force -ErrorAction SilentlyContinue)
                $ok = $false
                $names = @($f.Def.Name) + @($f.Def.Groups) + @($f.Def.Folders)
                foreach ($l in $links) {
                    $t = Get-ShortcutTarget $l.FullName
                    $o = & $owner $t
                    $leaf = ''
                    if ($t) { $leaf = Split-Path -Leaf $t }
                    $base = [IO.Path]::GetFileNameWithoutExtension($l.Name)
                    if ($o -eq $f -or ($f.Def.Exes -contains $leaf) -or (@($names | ForEach-Object { 'Uninstall ' + $_ }) -contains $base)) { $ok = $true }
                }
                if ($ok) {
                    $f.Shortcuts.Add([pscustomobject]@{ Path = (Get-FullPath $dir); Target = ''; Scope = (Get-Scope $dir); Folder = $true })
                    Add-AllowedRoot $dir
                }
            }
            foreach ($s in $f.Def.Shortcuts) {
                $file = Join-Path $menu $s
                if (Test-Path -LiteralPath $file) {
                    $t = Get-ShortcutTarget $file
                    $o = & $owner $t
                    if ($o -eq $f -or -not $t -or -not (Test-Path -LiteralPath $t)) {
                        $f.Shortcuts.Add([pscustomobject]@{ Path = (Get-FullPath $file); Target = $t; Scope = (Get-Scope $file); Folder = $false })
                        Add-AllowedRoot $file
                    }
                }
            }
        }
    }
    # Desktop, Send To and Startup: any shortcut into a QUILL folder, or one
    # with a product's own name whose target is gone.
    foreach ($place in @($script:E.Desktop, $script:E.PublicDesktop, $script:E.SendTo, $script:E.Startup, $script:E.CommonStartup)) {
        if (-not $place -or -not (Test-Path -LiteralPath $place -PathType Container)) { continue }
        foreach ($l in @(Get-ChildItem -LiteralPath $place -Filter '*.lnk' -Force -ErrorAction SilentlyContinue)) {
            $t = Get-ShortcutTarget $l.FullName
            $o = & $owner $t
            $isStartup = (Test-SamePath $place $script:E.Startup) -or (Test-SamePath $place $script:E.CommonStartup)
            if (-not $o) {
                $byName = $null
                foreach ($f in $script:Found.Values) {
                    if ($f.Def.Shortcuts -contains $l.Name -or $f.Def.SendTo -contains $l.Name) { $byName = $f }
                    $d = Get-ProductByExe $t
                    if ($d -and $d.Id -eq $f.Def.Id -and $d.Exes[0] -ne 'quill.exe') { $byName = $f }
                }
                if ($byName -and (-not $t -or -not (Test-Path -LiteralPath $t))) { $o = $byName }
            }
            if (-not $o) { continue }
            $item = [pscustomobject]@{ Path = $l.FullName; Target = $t; Scope = (Get-Scope $l.FullName); Folder = $false }
            if ($o -eq 'runtime') {
                $d = $null
                foreach ($f in $script:Found.Values) { foreach ($s in $f.Def.Shortcuts) { if ($s -ieq $l.Name) { $d = $f } } }
                if (-not $d) { continue }
                $o = $d
            }
            if (Test-SamePath $place $script:E.SendTo) {
                Add-Takeover $o 'sendto' 'Shortcut' '' '' $l.FullName '' ('the Send To menu item {0}' -f [IO.Path]::GetFileNameWithoutExtension($l.Name))
                Add-AllowedRoot $l.FullName
                continue
            }
            Add-AllowedRoot $l.FullName
            if ($isStartup) { $o.Startup.Add([pscustomobject]@{ Kind = 'StartupShortcut'; Path = $l.FullName; Command = $t; Scope = $item.Scope; Orphan = (-not $t -or -not (Test-Path -LiteralPath $t)) }) }
            else { $o.Shortcuts.Add($item) }
        }
    }
}

function Find-StartupEntries {
    # Each app writes its own HKCU Run value when "Start with Windows" is on
    # (quill\platform\windows\*_startup.py); no uninstaller removes it.
    foreach ($hv in @(@('HKCU', ''), @('HKLM', '64'), @('HKLM', '32'))) {
        $map = Get-RegValueMap $hv[0] $hv[1] $script:RunKey
        foreach ($name in $map.Keys) {
            $command = $map[$name]
            $exe = Get-FullPath (Get-CommandExe $command)
            $owner = $null
            foreach ($f in $script:Found.Values) { if ($f.Def.RunValues -contains $name) { $owner = $f } }
            if (-not $owner) {
                foreach ($f in $script:Found.Values) {
                    foreach ($x in (Get-ProductFolders $f)) { if ($exe -and (Test-Inside $exe $x.Path)) { $owner = $f } }
                }
            }
            if (-not $owner -and $exe -and (Split-Path -Leaf $exe) -ieq $script:RuntimeExe -and $command -match '-m\s+quill\.apps\.(\w+)') {
                $module = $Matches[1].ToLowerInvariant()
                $map2 = @{ radio = 'radio'; weather = 'weather'; podcasts = 'cast'; cast = 'cast'; studio = 'studio'; inkwell = 'inkwell'; transcribe = 'transcribe'; quillville = 'quillville'; lite = 'lite'; converter = 'converter'; player = 'player'; beacon = 'beacon' }
                if ($map2.ContainsKey($module)) { $owner = $script:Found[$map2[$module]] }
            }
            if (-not $owner) { continue }
            # The value "Quill" is generic; it is QUILL's only when it starts quill.exe.
            if ($name -eq 'Quill' -and $exe -and (Split-Path -Leaf $exe) -ine 'quill.exe' -and (Split-Path -Leaf $exe) -ine 'pythonw.exe') { continue }
            $owner.Startup.Add([pscustomobject]@{
                    Kind = 'RunValue'; Hive = $hv[0]; View = $hv[1]; Name = $name; Command = $command
                    Scope = $(if ($hv[0] -eq 'HKLM') { 'Machine' } else { 'User' })
                    Orphan = (-not $exe -or -not (Test-Path -LiteralPath $exe))
                })
        }
    }
}

function Test-TaskExists([string]$Name) {
    if ($script:E.TestMode) { return (Test-Path -LiteralPath (Join-Path $script:E.TestRoot ('Tasks\' + $Name))) }
    $schtasks = Join-Path $script:E.Windows 'System32\schtasks.exe'
    try {
        $null = & $schtasks /Query /TN $Name 2>$null
        return ($LASTEXITCODE -eq 0)
    }
    catch { return $false }
}

function Find-Tasks {
    foreach ($f in $script:Found.Values) {
        foreach ($t in $f.Def.Tasks) {
            if (Test-TaskExists $t) { $f.Tasks.Add([pscustomobject]@{ Name = $t; Scope = 'User' }) }
        }
    }
}

function Add-Takeover([object]$F, [string]$Category, [string]$Kind, [string]$Hive, [string]$View, [string]$Path, [string]$Name, [string]$Detail, [hashtable]$Extra = @{}) {
    foreach ($t in $F.Takeovers) {
        if ($t.Kind -eq $Kind -and $t.Hive -eq $Hive -and $t.View -eq $View -and $t.Path -ieq $Path -and $t.Name -ieq $Name) { return }
    }
    $item = [ordered]@{
        Category = $Category; Kind = $Kind; Hive = $Hive; View = $View; Path = $Path; Name = $Name
        Scope = $(if ($Hive -eq 'HKLM' -or (($Kind -eq 'Shortcut') -and (Get-Scope $Path) -eq 'Machine')) { 'Machine' } else { 'User' })
        Detail = $Detail; Orphan = $false; Command = ''; Ext = ''
    }
    foreach ($k in $Extra.Keys) { $item[$k] = $Extra[$k] }
    $F.Takeovers.Add([pscustomobject]$item)
    if (-not $F.Restore.ContainsKey($Category)) { $F.Restore[$Category] = $false }
}

$script:ProtocolNames = @('quill-cast', 'quillcast', 'quillsync')

function Get-ProgIdOwner([string]$ProgId) {
    # A ProgID, or an Applications\<exe> name, that one of the products registers.
    if (-not $ProgId) { return $null }
    foreach ($f in $script:Found.Values) {
        if ($f.Def.ProgIds -contains $ProgId) { return $f }
        foreach ($x in $f.Def.Exes) { if ($ProgId -ieq ('Applications\' + $x)) { return $f } }
        if ($f.Def.ClassKeys -contains $ProgId -and $script:ProtocolNames -contains $ProgId) { return $f }
    }
    return $null
}

function Find-Associations {
    # Every name searched for comes from the installers' [Registry] sections
    # and quill\core\windows_editor.py; nothing else under Classes is touched.
    $hives = @(@('HKCU', '', 'User'), @('HKLM', '64', 'Machine'))
    foreach ($h in $hives) {
        $hive = $h[0]; $view = $h[1]; $scope = $h[2]
        $classes = 'Software\Classes'
        $extensions = @()
        if ($hive -eq 'HKCU') { $extensions = @(Get-RegSubKeyNames $hive $view $classes | Where-Object { $_.StartsWith('.') }) }
        else { $extensions = $script:KnownExtensions }
        foreach ($f in $script:Found.Values) {
            $d = $f.Def
            foreach ($k in $d.ClassKeys) {
                $path = '{0}\{1}' -f $classes, $k
                if (-not (Test-RegKey $hive $view $path)) { continue }
                if ($script:ProtocolNames -contains $k) {
                    Add-Takeover $f 'protocol' 'Key' $hive $view $path '' ('{0}: links opened in a browser or another app start {1}' -f $k, $d.Name)
                }
                else {
                    Add-Takeover $f 'filetypes' 'Key' $hive $view $path '' ('the registration {0}' -f $k)
                }
            }
            foreach ($k in $d.AppKeys) {
                if (Test-RegKey $hive $view $k) { Add-Takeover $f 'filetypes' 'Key' $hive $view $k '' ('its entry in Settings, Default apps ({0})' -f $k) }
            }
            if ($d.RegisteredApps.Count -gt 0) {
                $map = Get-RegValueMap $hive $view 'Software\RegisteredApplications'
                foreach ($n in $d.RegisteredApps) {
                    if ($map.ContainsKey($n)) { Add-Takeover $f 'filetypes' 'Value' $hive $view 'Software\RegisteredApplications' $n ('its name in the Default apps list ({0})' -f $n) }
                }
            }
        }
        foreach ($ext in $extensions) {
            $owp = '{0}\{1}\OpenWithProgids' -f $classes, $ext
            $map = Get-RegValueMap $hive $view $owp
            foreach ($f in $script:Found.Values) {
                foreach ($p in $f.Def.ProgIds) {
                    if ($map.ContainsKey($p)) { Add-Takeover $f 'filetypes' 'Value' $hive $view $owp $p ('the Open With entry for {0} files' -f $ext) @{ Ext = $ext } }
                }
                foreach ($w in $f.Def.OpenWithList) {
                    $owl = '{0}\{1}\OpenWithList\{2}' -f $classes, $ext, $w
                    if (Test-RegKey $hive $view $owl) { Add-Takeover $f 'filetypes' 'Key' $hive $view $owl '' ('the Open With entry for {0} files' -f $ext) @{ Ext = $ext } }
                }
            }
            $shell = '{0}\SystemFileAssociations\{1}\shell' -f $classes, $ext
            foreach ($verb in Get-RegSubKeyNames $hive $view $shell) {
                foreach ($f in $script:Found.Values) {
                    foreach ($prefix in $f.Def.VerbPrefixes) {
                        if ($verb.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
                            Add-Takeover $f 'verbs' 'Key' $hive $view ('{0}\{1}' -f $shell, $verb) '' ('the right-click command {0} on {1} files' -f $verb, $ext) @{ Ext = $ext }
                        }
                    }
                }
            }
        }
    }
    # Per-user choices. Windows stores the default app for a type under
    # FileExts\<ext>\UserChoice with a hash only Windows can write, so a
    # choice that points at a QUILL ProgID cannot be rewritten; deleting it
    # lets Windows fall back to its own default.
    $fileExts = 'Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts'
    foreach ($ext in Get-RegSubKeyNames 'HKCU' '' $fileExts) {
        foreach ($leaf in @('UserChoice', 'UserChoiceLatest')) {
            $uc = '{0}\{1}\{2}' -f $fileExts, $ext, $leaf
            $progId = ''
            $map = Get-RegValueMap 'HKCU' '' $uc
            if ($map.ContainsKey('ProgId')) { $progId = $map['ProgId'] }
            else {
                $map = Get-RegValueMap 'HKCU' '' ($uc + '\ProgId')
                if ($map.ContainsKey('ProgId')) { $progId = $map['ProgId'] }
            }
            $owner = Get-ProgIdOwner $progId
            if ($owner) { Add-Takeover $owner 'filetypes' 'UserChoice' 'HKCU' '' $uc '' ('{0} files open in {1} by default' -f $ext, $owner.Def.Name) @{ Ext = $ext } }
        }
        $owp = '{0}\{1}\OpenWithProgids' -f $fileExts, $ext
        $map = Get-RegValueMap 'HKCU' '' $owp
        foreach ($n in $map.Keys) {
            $owner = Get-ProgIdOwner $n
            if ($owner) { Add-Takeover $owner 'filetypes' 'Value' 'HKCU' '' $owp $n ('the Open With entry for {0} files' -f $ext) @{ Ext = $ext } }
        }
    }
    $urls = 'Software\Microsoft\Windows\Shell\Associations\UrlAssociations'
    foreach ($proto in $script:ProtocolNames) {
        foreach ($leaf in @('UserChoice', 'UserChoiceLatest')) {
            $uc = '{0}\{1}\{2}' -f $urls, $proto, $leaf
            if (Test-RegKey 'HKCU' '' $uc) {
                $owner = Get-ProgIdOwner $proto
                if ($owner) { Add-Takeover $owner 'protocol' 'UserChoice' 'HKCU' '' $uc '' ('your saved choice for {0} links' -f $proto) @{ Ext = ($proto + ':') } }
            }
        }
    }
}

function Split-CommandLine([string]$Command) {
    $exe = Get-CommandExe $Command
    $text = $Command.Trim()
    $rest = ''
    if ($text.StartsWith('"')) {
        $end = $text.IndexOf('"', 1)
        if ($end -gt 0) { $rest = $text.Substring($end + 1) }
    }
    elseif ($exe -and $text.Length -gt $exe.Length) { $rest = $text.Substring($exe.Length) }
    return @($exe, $rest.Trim())
}

function Get-DebuggerOwner([string]$Value) {
    # quill\core\windows_editor.py is_ours: a Debugger value is QUILL's only
    # when it carries --notepad and its program is quill or quilllite (the
    # exe_stems), or it runs "-m quill" or "-m quill.apps.lite". Never by a
    # substring, and wherever the program is, even if it no longer exists.
    if (-not $Value -or -not $Value.Trim()) { return $null }
    $parts = Split-CommandLine $Value
    $words = @($parts[1] -split '\s+' | Where-Object { $_ } | ForEach-Object { $_.Trim('"') })
    if (@($words | Where-Object { $_.ToLowerInvariant() -eq '--notepad' }).Count -eq 0) { return $null }
    $stem = ''
    try { $stem = [IO.Path]::GetFileNameWithoutExtension($parts[0]).ToLowerInvariant() } catch { $stem = '' }
    if ($stem -eq 'quilllite') { return 'lite' }
    if ($stem -eq 'quill') { return 'quill' }
    for ($i = 0; $i -lt $words.Count - 1; $i++) {
        if ($words[$i] -eq '-m') {
            if ($words[$i + 1] -eq 'quill.apps.lite') { return 'lite' }
            if ($words[$i + 1] -eq 'quill') { return 'quill' }
        }
    }
    return $null
}

function Get-NotepadKeys {
    # The parent key (Windows 10) and each per-path subkey (Windows 11 sets
    # UseFilter on the parent and FilterFullPath in each subkey).
    $keys = @($script:NotepadKey)
    foreach ($sub in Get-RegSubKeyNames 'HKLM' '64' $script:NotepadKey) { $keys += ('{0}\{1}' -f $script:NotepadKey, $sub) }
    return $keys
}

function Find-Notepad {
    # QUILL and QUILL Lite can open in place of Notepad through the
    # Image File Execution Options "Debugger" value (Open QUILL Lite Instead
    # of Notepad). A stale one makes Notepad start a program that is gone,
    # and stops QUILL's own uninstaller. Only that value is ever removed:
    # never Microsoft's keys, UseFilter, FilterFullPath, or anyone else's.
    foreach ($k in Get-NotepadKeys) {
        $map = Get-RegValueMap 'HKLM' '64' $k
        if (-not $map.ContainsKey('Debugger')) { continue }
        $value = $map['Debugger']
        $id = Get-DebuggerOwner $value
        if (-not $id) { continue }
        $owner = $script:Found[$id]
        $exe = Get-FullPath (Get-CommandExe $value)
        $orphan = (-not $exe -or -not (Test-Path -LiteralPath $exe))
        Add-Takeover $owner 'notepad' 'Value' 'HKLM' '64' $k 'Debugger' ('Notepad opens {0} instead' -f $owner.Def.Name) @{ Command = $value; Orphan = $orphan; Exe = $exe }
    }
}

function Get-QuillNotepadHooks {
    $left = @()
    foreach ($k in Get-NotepadKeys) {
        $map = Get-RegValueMap 'HKLM' '64' $k
        if ($map.ContainsKey('Debugger') -and (Get-DebuggerOwner $map['Debugger'])) { $left += $k }
    }
    return $left
}

function Get-ProcessList {
    if ($script:E.TestMode) {
        $file = Join-Path $script:E.TestRoot 'processes.txt'
        $list = @()
        if (Test-Path -LiteralPath $file) {
            foreach ($line in [IO.File]::ReadAllLines($file)) {
                $parts = $line.Split('|')
                if ($parts.Count -ge 3) { $list += [pscustomobject]@{ Id = [int]$parts[0]; Name = $parts[1]; Path = $parts[2] } }
            }
        }
        return $list
    }
    $list = @()
    foreach ($p in @(Get-Process -ErrorAction SilentlyContinue)) {
        if ($p.Id -eq $PID) { continue }
        $path = ''
        try { $path = [string]$p.Path } catch { $path = '' }
        $list += [pscustomobject]@{ Id = $p.Id; Name = $p.ProcessName; Path = $path }
    }
    return $list
}

function Find-Processes {
    foreach ($p in Get-ProcessList) {
        $owner = $null
        foreach ($f in $script:Found.Values) {
            foreach ($x in (Get-ProductFolders $f)) { if ($p.Path -and (Test-Inside $p.Path $x.Path)) { $owner = $f } }
        }
        if (-not $owner) {
            foreach ($r in $script:Runtimes) { if ($p.Path -and $r.Path -and (Test-Inside $p.Path $r.Path)) { $owner = 'runtime' } }
        }
        if (-not $owner -and -not $p.Path) {
            # No path (another account's process): match by the launcher's
            # unique name. quill.exe and pythonw.exe are too generic for that.
            $exe = $p.Name + '.exe'
            $d = Get-ProductByExe $exe
            if ($d -and $exe -ine 'quill.exe') { $owner = $script:Found[$d.Id] }
            if ($exe -ieq $script:RuntimeExe) { $owner = 'runtime' }
        }
        if (-not $owner) { continue }
        if ($owner -eq 'runtime') { $script:ExtraProcesses.Add($p) } else { $owner.Processes.Add($p) }
    }
}

function Find-Data {
    $e = $script:E
    foreach ($f in $script:Found.Values) {
        foreach ($spec in $f.Def.Data) {
            $parts = $spec.Split('|')
            $base = $e[$parts[0]]
            $path = Join-Path $base $parts[1]
            if (Test-Path -LiteralPath $path -PathType Container) {
                $f.Data.Add([pscustomobject]@{ Path = (Get-FullPath $path); Size = (Get-FolderSize $path); Except = @('ocr-models') })
                Add-AllowedRoot $path
            }
        }
        foreach ($spec in $f.Def.Models) {
            $parts = $spec.Split('|')
            $path = Join-Path $e[$parts[0]] $parts[1]
            if (Test-Path -LiteralPath $path -PathType Container) {
                $f.Models.Add([pscustomobject]@{ Path = (Get-FullPath $path); Size = (Get-FolderSize $path) })
                Add-AllowedRoot $path
            }
        }
    }
    # The family's shared folder: QUILL, Radio, Cast, Weather and the rest.
    $fam = $e.FamilyData
    if (Test-Path -LiteralPath $fam -PathType Container) {
        $size = [int64]0
        foreach ($c in @(Get-ChildItem -LiteralPath $fam -Force -ErrorAction SilentlyContinue)) {
            if ($script:FamilyModelNames -contains $c.Name) {
                $script:Family.Models.Add([pscustomobject]@{ Path = $c.FullName; Size = (Get-FolderSize $c.FullName) })
            }
            elseif ($c.PSIsContainer) { $size += Get-FolderSize $c.FullName }
            else { $size += $c.Length }
        }
        $script:Family.Data.Add([pscustomobject]@{ Path = (Get-FullPath $fam); Size = $size; Except = $script:FamilyModelNames })
        Add-AllowedRoot $fam
        # A custom data folder (Settings, Data Folder) is recorded in
        # storage-mode.json (quill\core\storage_mode.py).
        $mode = Join-Path $fam 'storage-mode.json'
        if (Test-Path -LiteralPath $mode) {
            try {
                $json = [IO.File]::ReadAllText($mode) | ConvertFrom-Json
                if ($json.mode -eq 'custom' -and $json.path) {
                    $custom = Get-FullPath ([string]$json.path)
                    if ($custom -and -not (Test-ProtectedPath $custom) -and (Test-Path -LiteralPath $custom -PathType Container) -and -not (Test-Inside $custom $fam) -and -not (Test-Inside $fam $custom)) {
                        $script:Family.Custom = $custom
                    }
                }
            }
            catch { }
        }
    }
    $dict = Join-Path $e.LocalAppData 'QuillVille\Dictation'
    if (Test-Path -LiteralPath $dict -PathType Container) {
        $script:Family.Data.Add([pscustomobject]@{ Path = (Get-FullPath $dict); Size = (Get-FolderSize $dict); Except = @('models') })
        Add-AllowedRoot $dict
        $dm = Join-Path $dict 'models'
        if (Test-Path -LiteralPath $dm -PathType Container) {
            $script:Family.Models.Add([pscustomobject]@{ Path = (Get-FullPath $dm); Size = (Get-FolderSize $dm) })
        }
    }
    if ($script:Family.Custom) {
        # Only the entries QUILL itself creates; the folder and anything else stay.
        foreach ($n in $script:CustomFolderNames) {
            $p = Join-Path $script:Family.Custom $n
            if (Test-Path -LiteralPath $p) {
                if ($script:FamilyModelNames -contains $n) {
                    $script:Family.Models.Add([pscustomobject]@{ Path = (Get-FullPath $p); Size = (Get-FolderSize $p) })
                }
                Add-AllowedRoot $p
            }
        }
    }
}

function Get-CredentialList {
    if ($script:E.TestMode) {
        $file = Join-Path $script:E.TestRoot 'credentials.txt'
        if (Test-Path -LiteralPath $file) { return @([IO.File]::ReadAllLines($file) | Where-Object { $_ }) }
        return @()
    }
    $targets = @()
    try {
        $cmdkey = Join-Path $script:E.Windows 'System32\cmdkey.exe'
        foreach ($line in @(& $cmdkey /list 2>$null)) {
            if ($line -match 'LegacyGeneric:target=(.+)$') { $targets += $Matches[1].Trim() }
        }
    }
    catch { }
    return $targets
}

function Test-QuillCredential([string]$Target) {
    # Targets the family writes all start with "QUILL" or "quill" followed by
    # a separator (QUILL:assistant:api-key, quill:radio:acoustid:key,
    # quill-spotify-tokens, QUILL/services/...), or belong to the keyring
    # services "Quill" and "QUILL Social".
    if ($Target -match '^(?i)quill([:/_.\- ]|$)') { return $true }
    if ($Target -match '(?i)@(quill|quill social)$') { return $true }
    return $false
}

function Find-Credentials {
    foreach ($t in Get-CredentialList) {
        if (Test-QuillCredential $t) { $script:Family.Credentials.Add($t) }
    }
}

function Invoke-Detection {
    Find-UninstallEntries
    Find-InstallFolders
    Find-Portables
    Find-RuntimeSlots
    Find-RuntimeUsers
    Find-StartupEntries
    Find-Shortcuts
    Find-Tasks
    Find-Associations
    Find-Notepad
    Find-Processes
    Find-Data
    Find-Credentials
}

function Test-Present([object]$F) {
    return ($F.Entries.Count + $F.Folders.Count + $F.Portables.Count + $F.Shortcuts.Count + $F.Startup.Count +
        $F.Tasks.Count + $F.Takeovers.Count + $F.Processes.Count + $F.Data.Count + $F.Models.Count) -gt 0
}

function Test-Installed([object]$F) {
    # A working install: a folder with its launcher, not just leftovers.
    foreach ($x in $F.Folders) {
        foreach ($exe in $F.Def.Exes) { if (Test-Path -LiteralPath (Join-Path $x.Path $exe)) { return $true } }
    }
    return $false
}

# ---------------------------------------------------------------------------
# Describing what was found, in plain sentences.
# ---------------------------------------------------------------------------

function Get-ScopeWords([string]$Scope) {
    if ($Scope -eq 'Machine') { return 'for all users' }
    return 'for you only'
}

function Show-Product([object]$F) {
    $d = $F.Def
    $title = $d.Name
    if ($F.Version) { $title = '{0}, version {1}' -f $d.Name, $F.Version }
    Say ''
    Say ('{0}.' -f $title)
    $state = 'Only leftovers were found. The program itself is gone.'
    if (Test-Installed $F) { $state = 'It is installed.' }
    elseif ($F.Portables.Count -gt 0 -and $F.Entries.Count -eq 0 -and $F.Folders.Count -eq 0) { $state = 'A portable copy was found.' }
    Say ('  {0}' -f $state)
    foreach ($x in $F.Entries) {
        $note = ''
        if (-not $x.UninstallerExists) { $note = ' Its uninstaller is missing, so this entry is left over.' }
        elseif (-not $x.LocationExists) { $note = ' Its folder is missing, so this entry is left over.' }
        Say ('  It is listed in Add or Remove Programs {0}.{1}' -f (Get-ScopeWords $x.Scope), $note)
    }
    foreach ($x in $F.Folders) { Say ('  Program folder, {0}: {1}' -f (Get-ScopeWords $x.Scope), $x.Path) }
    foreach ($x in $F.Portables) { Say ('  Portable copy: {0}' -f $x.Path) }
    foreach ($x in $F.Unverified) { Say ('  A folder named {0} exists but does not look like QUILL''s, so it will be left alone.' -f $x) }
    foreach ($x in $F.Startup) {
        $what = 'a startup entry'
        if ($x.Kind -eq 'StartupShortcut') { $what = 'a shortcut in the Startup folder' }
        $tail = '.'
        if ($x.Orphan) { $tail = ', but the program it starts is missing. This is a leftover that can cause an error message when Windows starts.' }
        Say ('  It starts with Windows through {0}{1}' -f $what, $tail)
    }
    foreach ($x in $F.Tasks) { Say ('  Scheduled task: {0}.' -f $x.Name) }
    if ($F.Shortcuts.Count -gt 0) { Say ('  Shortcuts: {0} found in the Start menu, on the Desktop or in Send To.' -f $F.Shortcuts.Count) }
    Show-TakeoverSummary $F
    if ($F.Processes.Count -gt 0) { Say ('  It is running now ({0} program windows or background processes).' -f $F.Processes.Count) }
    foreach ($x in $F.Data) { Say ('  Its own settings and data: {0}, {1}.' -f $x.Path, (Format-Size $x.Size)) }
    foreach ($x in $F.Models) { Say ('  Its offline models: {0}, {1}.' -f $x.Path, (Format-Size $x.Size)) }
    foreach ($r in $script:Runtimes) {
        if ($r.Users.Contains($d.Id)) { Say ('  It uses the shared QuillVille Runtime {0}.' -f $r.Slot) }
    }
}

function Show-Inventory {
    $present = @($script:Found.Values | Where-Object { Test-Present $_ })
    Say ''
    Say 'Here is everything the tool found, product by product.'
    foreach ($f in $present) { Show-Product $f }
    foreach ($r in $script:Runtimes) {
        Say ''
        $state = 'It is complete.'
        if (-not $r.Complete) { $state = 'It is incomplete or missing files, so no app can start from it.' }
        if (-not $r.Path -or -not (Test-Path -LiteralPath $r.Path)) { $state = 'Its folder is gone; only its Add or Remove Programs entry is left over.' }
        Say ('Shared QuillVille Runtime {0}. {1}' -f $r.Slot, $state)
        if ($r.Path -and (Test-Path -LiteralPath $r.Path)) { Say ('  Folder: {0}, {1}.' -f $r.Path, (Format-Size $r.Size)) }
        $names = @($r.Users | ForEach-Object { $script:Found[$_].Def.Name })
        if ($names.Count -gt 0) { Say ('  Used by: {0}.' -f ($names -join ', ')) } else { Say '  No installed QUILL product uses it.' }
    }
    if ($script:Family.Data.Count -gt 0 -or $script:Family.Models.Count -gt 0 -or $script:Family.Credentials.Count -gt 0) {
        Say ''
        Say 'Shared QUILL settings and data, used by QUILL for All and most of the apps.'
        foreach ($x in $script:Family.Data) { Say ('  Settings and data: {0}, {1}, not counting offline models.' -f $x.Path, (Format-Size $x.Size)) }
        if ($script:Family.Custom) { Say ('  Your chosen data folder: {0}. Only the files QUILL created there would ever be touched.' -f $script:Family.Custom) }
        $modelSize = [int64]0
        foreach ($m in $script:Family.Models) { $modelSize += $m.Size }
        if ($script:Family.Models.Count -gt 0) { Say ('  Offline speech, dictation and OCR models: {0}, in {1}.' -f (Format-Size $modelSize), (Join-Words @($script:Family.Models | ForEach-Object { $_.Path }) 4)) }
        if ($script:Family.Credentials.Count -gt 0) { Say ('  Saved sign-ins and keys in Windows Credential Manager: {0}, all named for QUILL.' -f $script:Family.Credentials.Count) }
    }
}

# ---------------------------------------------------------------------------
# Questions.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Takeovers: what a product changed in Windows itself. Each kind is shown,
# explained and asked about on its own, and put back only where it is
# QUILL's.
# ---------------------------------------------------------------------------

$script:TakeoverOrder = @('notepad', 'filetypes', 'protocol', 'verbs', 'sendto')

function Get-Takeovers([object]$F, [string]$Category) {
    return @($F.Takeovers | Where-Object { $_.Category -eq $Category })
}

function Join-Words([string[]]$Items, [int]$Max = 8) {
    $list = @($Items | Where-Object { $_ } | Select-Object -Unique)
    if ($list.Count -le $Max) { return ($list -join ', ') }
    return ('{0}, and {1} more' -f (($list | Select-Object -First $Max) -join ', '), ($list.Count - $Max))
}

function Get-NotepadSentence([object]$F) {
    $items = @(Get-Takeovers $F 'notepad')
    if ($items.Count -eq 0) { return '' }
    $first = $items[0]
    $exe = $first.Exe
    if (-not $exe) { $exe = Get-CommandExe $first.Command }
    $state = 'which is still there'
    if ($first.Orphan) { $state = 'which is no longer installed' }
    $where = ''
    if ($items.Count -gt 1) { $where = (' It is recorded in {0} places, one for each copy of Notepad Windows knows about.' -f $items.Count) }
    return ('Notepad is set to open {0} instead ({1}, {2}).{3}' -f $F.Def.Name, $exe, $state, $where)
}

function Get-TakeoverLines([object]$F, [string]$Category) {
    $items = @(Get-Takeovers $F $Category)
    $lines = @()
    if ($items.Count -eq 0) { return $lines }
    $name = $F.Def.Name
    switch ($Category) {
        'notepad' {
            $lines += (Get-NotepadSentence $F)
            $lines += ('Whenever you, or any program, starts Notepad, Windows starts {0} in its place. This setting is for every user of this computer.' -f $name)
            if (@($items | Where-Object { $_.Orphan }).Count -gt 0) { $lines += ('Because {0} is gone, Notepad may not open at all until this is put back.' -f $name) }
        }
        'filetypes' {
            $defaults = @($items | Where-Object { $_.Kind -eq 'UserChoice' } | ForEach-Object { $_.Ext })
            $openWith = @($items | Where-Object { $_.Kind -ne 'UserChoice' -and $_.Ext } | ForEach-Object { $_.Ext })
            $other = @($items | Where-Object { -not $_.Ext })
            if ($defaults.Count -gt 0) { $lines += ('You chose {0} as the default app for these file types: {1}.' -f $name, (Join-Words $defaults)) }
            if ($openWith.Count -gt 0) { $lines += ('{0} is offered in the Open With menu for {1} file types: {2}.' -f $name, (@($openWith | Select-Object -Unique).Count), (Join-Words $openWith)) }
            if ($other.Count -gt 0) { $lines += ('{0} is also registered with Windows as an app that opens files, which puts it in Settings, Default apps.' -f $name) }
        }
        'protocol' {
            $names = @($items | ForEach-Object { if ($_.Kind -eq 'UserChoice') { $_.Ext.TrimEnd(':') } else { Split-Path -Leaf $_.Path } })
            $lines += ('Links that start with {0} open {1}.' -f (Join-Words ($names | ForEach-Object { $_ + ':' })), $name)
        }
        'verbs' {
            $verbs = @($items | ForEach-Object { Split-Path -Leaf $_.Path })
            $exts = @($items | ForEach-Object { $_.Ext })
            $lines += ('{0} adds right-click commands in File Explorer ({1}) to {2} file types: {3}.' -f $name, (Join-Words $verbs 4), (@($exts | Select-Object -Unique).Count), (Join-Words $exts))
        }
        'sendto' {
            $lines += ('The Send To menu in File Explorer has: {0}.' -f (Join-Words ($items | ForEach-Object { [IO.Path]::GetFileNameWithoutExtension($_.Path) })))
        }
    }
    return $lines
}

function Show-TakeoverSummary([object]$F) {
    foreach ($c in $script:TakeoverOrder) {
        foreach ($line in Get-TakeoverLines $F $c) { Say ('  ' + $line) }
    }
}

function Ask-Takeovers {
    $any = @($script:Found.Values | Where-Object { $_.Takeovers.Count -gt 0 })
    if ($any.Count -eq 0) { return }
    Say ''
    Say 'Next, the places where a QUILL product took something over in Windows itself. Each one is asked about separately.'
    foreach ($f in $any) {
        $name = $f.Def.Name
        $going = $f.Remove -or $f.RemovePortable
        foreach ($c in $script:TakeoverOrder) {
            $items = @(Get-Takeovers $f $c)
            if ($items.Count -eq 0) { continue }
            Say ''
            foreach ($line in Get-TakeoverLines $f $c) { Say $line }
            $advice = ''
            if ($going -or -not (Test-Installed $f)) { $advice = (' {0} is being removed or is already gone, so putting this back is recommended.' -f $name) }
            switch ($c) {
                'notepad' {
                    Say ('Putting Notepad back removes only the setting {0} added. Windows'' own Notepad settings, and any other program''s, are left exactly as they are. It needs administrator rights, so Windows will ask for permission.{1}' -f $name, $advice)
                    $f.Restore[$c] = Ask-YesNo 'Put Notepad back, so that Notepad opens Notepad again?' `
                        'Yes, put Notepad back.' ('No, leave Notepad opening {0}.' -f $name)
                }
                'filetypes' {
                    Say ('Putting file types back removes {0} from Open With and from Default apps. Where it is the default, Windows goes back to its own choice, such as Notepad for text files. Other programs'' file types are not touched.{1}' -f $name, $advice)
                    $f.Restore[$c] = Ask-YesNo ('Remove {0} from your file types?' -f $name) `
                        'Yes, put the file types back.' ('No, leave {0} in Open With and Default apps.' -f $name)
                }
                'protocol' {
                    Say ('Removing this means those links no longer start {0}.{1}' -f $name, $advice)
                    $f.Restore[$c] = Ask-YesNo ('Remove the links {0} handles?' -f $name) 'Yes, remove them.' 'No, keep them.'
                }
                'verbs' {
                    Say ('Removing them takes these commands off the right-click menu. Your files are not changed.{0}' -f $advice)
                    $f.Restore[$c] = Ask-YesNo ('Remove the right-click commands of {0}?' -f $name) 'Yes, remove them.' 'No, keep them.'
                }
                'sendto' {
                    Say ('Removing it takes this item off the Send To menu.{0}' -f $advice)
                    $f.Restore[$c] = Ask-YesNo ('Remove the Send To item of {0}?' -f $name) 'Yes, remove it.' 'No, keep it.'
                }
            }
        }
    }
}

function Get-TakeoverGroup([string]$Category, [string]$Name) {
    switch ($Category) {
        'notepad' { return ('Put Notepad back: remove the setting that makes Notepad open {0}' -f $Name) }
        'filetypes' { return ('Put file types back: take {0} out of Open With and Default apps, and clear any default-app choice that points at it' -f $Name) }
        'protocol' { return ('Remove the links {0} handles' -f $Name) }
        'verbs' { return ('Remove the right-click commands of {0}' -f $Name) }
        'sendto' { return ('Remove the Send To item of {0}' -f $Name) }
    }
    return $Name
}

function Add-TakeoverSteps([object]$F) {
    $name = $F.Def.Name
    $first = $script:Plan.Count
    foreach ($t in $F.Takeovers) {
        if (-not $F.Restore[$t.Category]) { continue }
        $before = $script:Plan.Count
        switch ($t.Category) {
            'notepad' {
                Add-Step 15 'DeleteRegValue' 'Machine' ('Put Notepad back: remove the Debugger value that makes Notepad open {0}, in {1}' -f $name, (Get-RegLabel $t.Hive $t.View $t.Path)) @{ Hive = $t.Hive; View = $t.View; Path = $t.Path; Name = 'Debugger'; Check = 'notepad'; Verify = $true }
            }
            'sendto' { Add-DeleteStep 66 $t.Path ('Remove the Send To item {0}' -f $t.Path) }
            default {
                $label = Get-RegLabel $t.Hive $t.View $t.Path $t.Name
                $check = 'classes'
                if ($t.Kind -eq 'UserChoice') { $check = 'userchoice' }
                elseif ($t.Path -like 'Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\*') { $check = 'fileexts' }
                $advice = ''
                if ($t.Kind -eq 'UserChoice') {
                    $advice = ('If Windows refuses, choose the default app yourself: open Settings, then Apps, then Default apps, type {0} in the search box, and choose the app you want.' -f $t.Ext)
                    Add-Step 64 'DeleteRegKey' $t.Scope ('Clear the saved choice that opens {0} with {1}, so Windows uses its own default again' -f $t.Ext, $name) @{ Hive = $t.Hive; View = $t.View; Path = $t.Path; Check = $check; Verify = $true; Advice = $advice }
                }
                elseif ($t.Kind -eq 'Key') {
                    Add-Step 65 'DeleteRegKey' $t.Scope ('Remove {0}: the registry key {1}' -f $t.Detail, $label) @{ Hive = $t.Hive; View = $t.View; Path = $t.Path; Check = $check; Verify = $true }
                }
                else {
                    Add-Step 65 'DeleteRegValue' $t.Scope ('Remove {0}: the registry value {1}' -f $t.Detail, $label) @{ Hive = $t.Hive; View = $t.View; Path = $t.Path; Name = $t.Name; Check = $check; Verify = $true }
                }
            }
        }
        for ($i = $before; $i -lt $script:Plan.Count; $i++) { $script:Plan[$i].Group = Get-TakeoverGroup $t.Category $name }
    }
    [void]$first
}

function Test-StepUndone([object]$Step) {
    # Read the change back. True when what was removed is really gone.
    if ($Step.Kind -eq 'DeleteRegKey') { return -not (Test-RegKey $Step.Hive $Step.View $Step.Path) }
    if ($Step.Kind -eq 'DeleteRegValue') { return -not (Get-RegValueMap $Step.Hive $Step.View $Step.Path).ContainsKey($Step.Name) }
    return $true
}

function Ask-DataChoice([string]$What) {
    $n = Ask-Choice ('What should happen to {0}?' -f $What) @(
        @('Keep them. Choose this if you will reinstall and want your settings back.', 'keep', 'k'),
        @('Back them up to a zip file on your Desktop, then remove them.', 'backup', 'back up', 'b'),
        @('Remove them. They cannot be recovered.', 'remove', 'r', 'delete'))
    return @('keep', 'backup', 'remove')[$n - 1]
}

function Ask-ModelChoice([string]$What, [int64]$Size) {
    $keep = Ask-YesNo ('{0} take up {1}. They can be downloaded again later. Keep them?' -f $What, (Format-Size $Size)) `
        'Yes, keep them.' 'No, remove them.'
    if ($keep) { return 'keep' }
    return 'remove'
}

function Invoke-Questions {
    $present = @($script:Found.Values | Where-Object { Test-Present $_ })
    foreach ($f in $present) {
        $d = $f.Def
        $hasInstall = ($f.Entries.Count + $f.Folders.Count + $f.Shortcuts.Count + $f.Startup.Count + $f.Tasks.Count) -gt 0
        if ($hasInstall) {
            $what = 'Remove {0}?' -f $d.Name
            if (-not (Test-Installed $f)) { $what = 'Remove what is left of {0}?' -f $d.Name }
            $f.Remove = Ask-YesNo $what ('Yes, remove {0}.' -f $d.Name) ('No, keep {0} as it is.' -f $d.Name)
        }
        foreach ($p in $f.Portables) {
            $f.RemovePortable = Ask-YesNo ('Remove the portable copy of {0} in {1}? This deletes that whole folder, including anything you saved inside it yourself.' -f $d.Name, $p.Path) `
                'Yes, delete the portable copy.' 'No, keep the portable copy.'
            if ($f.RemovePortable -and (Test-Path -LiteralPath (Join-Path $p.Path 'data'))) {
                $f.DataChoice = Ask-DataChoice ('the settings and data inside the portable copy, in its data folder')
            }
        }
        if (($f.Remove -or $f.RemovePortable) -and $f.Data.Count -gt 0) {
            $f.DataChoice = Ask-DataChoice ('the settings and data of {0}' -f $d.Name)
        }
        if (($f.Remove -or $f.RemovePortable) -and $f.Models.Count -gt 0) {
            $size = [int64]0; foreach ($m in $f.Models) { $size += $m.Size }
            $f.ModelChoice = Ask-ModelChoice ('The offline models of {0}' -f $d.Name) $size
        }
    }
    if ($script:Family.Data.Count -gt 0 -or $script:Family.Models.Count -gt 0) {
        $keptUsers = @($script:Found.Values | Where-Object { $_.Def.UsesFamilyData -and (Test-Installed $_) -and -not $_.Remove })
        Say ''
        if ($keptUsers.Count -gt 0) {
            Say ('These products you are keeping use the shared settings: {0}. Removing the shared settings resets them.' -f (($keptUsers | ForEach-Object { $_.Def.Name }) -join ', '))
        }
        else { Say 'No product you are keeping uses the shared QUILL settings and data.' }
        if ($script:Family.Data.Count -gt 0) { $script:Family.DataChoice = Ask-DataChoice 'the shared QUILL settings and data (preferences, dictionaries, favourites, podcasts, recordings lists, autosaves and logs)' }
        if ($script:Family.Models.Count -gt 0) {
            $size = [int64]0; foreach ($m in $script:Family.Models) { $size += $m.Size }
            $script:Family.ModelChoice = Ask-ModelChoice 'The shared offline speech, dictation and OCR models' $size
        }
    }
    if ($script:Family.Credentials.Count -gt 0) {
        $keep = Ask-YesNo ('{0} saved sign-ins and keys for QUILL are stored in Windows Credential Manager, such as AI keys and podcast passwords. Keep them?' -f $script:Family.Credentials.Count) `
            'Yes, keep them.' 'No, remove them from Credential Manager.'
        $script:Family.CredentialChoice = $(if ($keep) { 'keep' } else { 'remove' })
    }
    Ask-Takeovers
    Resolve-RuntimeChoices -Interactive $true
}

function Get-KeptRuntimeUsers([object]$Runtime) {
    return @($Runtime.Users | Where-Object { -not $script:Found[$_].Remove })
}

function Resolve-RuntimeChoices([bool]$Interactive) {
    foreach ($r in $script:Runtimes) {
        $kept = @(Get-KeptRuntimeUsers $r)
        if ($kept.Count -gt 0) {
            $names = ($kept | ForEach-Object { $script:Found[$_].Def.Name }) -join ', '
            Say ''
            Say ('The shared QuillVille Runtime {0} will be kept, because {1} still needs it.' -f $r.Slot, $names)
            $r.Remove = $false
            continue
        }
        if ($Interactive) {
            $r.Remove = Ask-YesNo ('No product you are keeping needs the shared QuillVille Runtime {0}. Remove it?' -f $r.Slot) `
                'Yes, remove the runtime.' 'No, keep the runtime.'
        }
        else { $r.Remove = $true }
    }
}

function Set-NonInteractiveChoices {
    $dataChoice = 'keep'
    if ($BackupData) { $dataChoice = 'backup' }
    if ($RemoveData) { $dataChoice = 'remove' }
    $modelChoice = $(if ($RemoveModels) { 'remove' } else { 'keep' })
    foreach ($f in $script:Found.Values) {
        if (-not (Test-Present $f)) { continue }
        $f.Remove = $true
        $f.RemovePortable = [bool]$IncludePortable
        $f.DataChoice = $dataChoice
        $f.ModelChoice = $modelChoice
        foreach ($c in @($f.Restore.Keys)) { $f.Restore[$c] = $true }
    }
    $script:Family.DataChoice = $dataChoice
    $script:Family.ModelChoice = $modelChoice
    $script:Family.CredentialChoice = $(if ($dataChoice -eq 'keep') { 'keep' } else { 'remove' })
    Resolve-RuntimeChoices -Interactive $false
}

# ---------------------------------------------------------------------------
# The plan: an ordered list of single, checkable actions.
# ---------------------------------------------------------------------------

$script:Plan = New-Object System.Collections.Generic.List[object]

function Add-Step([int]$Order, [string]$Kind, [string]$Scope, [string]$Text, [hashtable]$Data = @{}) {
    $step = [ordered]@{ Order = $Order; Seq = $script:Plan.Count; Kind = $Kind; Scope = $Scope; Text = $Text; Result = ''; Group = $Text }
    foreach ($k in $Data.Keys) { $step[$k] = $Data[$k] }
    $script:Plan.Add([pscustomobject]$step)
}

function Add-DeleteStep([int]$Order, [string]$Path, [string]$Text, [string[]]$Except = @(), [string]$Group = '', [string]$NeedsBackup = '') {
    foreach ($s in $script:Plan) {
        if ($s.Kind -eq 'DeletePath' -and (Test-SamePath $s.Path $Path)) { return }
    }
    $data = @{ Path = (Get-FullPath $Path); Except = $Except }
    if ($Group) { $data.Group = $Group }
    # Data is deleted only once its backup is known to be good.
    if ($NeedsBackup) { $data.NeedsBackup = $NeedsBackup }
    Add-Step $Order 'DeletePath' (Get-Scope $Path) $Text $data
}

function Build-Plan {
    $stamp = $script:E.Stamp
    # 1. Running programs.
    $procs = New-Object System.Collections.Generic.List[object]
    foreach ($f in $script:Found.Values) {
        if ($f.Remove -or $f.RemovePortable) { foreach ($p in $f.Processes) { $procs.Add(@($f.Def.Name, $p)) } }
    }
    $anyRuntimeRemoved = @($script:Runtimes | Where-Object { $_.Remove }).Count -gt 0
    if ($anyRuntimeRemoved -or $procs.Count -gt 0) {
        foreach ($p in $script:ExtraProcesses) { $procs.Add(@('the shared runtime', $p)) }
    }
    foreach ($pair in $procs) {
        Add-Step 10 'StopProcess' 'User' ('Close {0} (process {1}, number {2}).' -f $pair[0], $pair[1].Name, $pair[1].Id) @{ ProcessId = $pair[1].Id; ProcessName = $pair[1].Name }
    }
    # 2. Keep the runtime registered for apps that stay, before any
    #    uninstaller drops the last reference it knows about.
    foreach ($r in $script:Runtimes) {
        if ($r.Remove -or -not $r.Complete) { continue }
        foreach ($id in Get-KeptRuntimeUsers $r) {
            $f = $script:Found[$id]
            $anyRemoved = @($script:Found.Values | Where-Object { $_.Remove -and $_.Def.SharedRuntime }).Count -gt 0
            if (-not $anyRemoved) { continue }
            Add-Step 20 'RegisterRuntime' 'User' ('Record that {0} still needs the shared runtime {1}, so no uninstaller removes it.' -f $f.Def.Name, $r.Slot) @{ Exe = (Join-Path $r.Path $script:RuntimeExe); RefId = $f.Def.RefId; Slot = $r.Slot }
        }
    }
    foreach ($f in $script:Found.Values) {
        $d = $f.Def
        if ($f.Remove) {
            # 4. The product's own uninstaller.
            foreach ($x in $f.Entries) {
                if ($x.UninstallerExists) {
                    Add-Step $(if ($x.Scope -eq 'Machine') { 30 } else { 40 }) 'RunUninstaller' $x.Scope ('Run the uninstaller of {0} silently: {1}' -f $d.Name, $x.Uninstaller) @{ Exe = $x.Uninstaller; Hive = $x.Hive; View = $x.View; Path = $x.Path; Product = $d.Name }
                }
            }
            # 5. Leftovers.
            foreach ($x in $f.Entries) {
                Add-Step 50 'DeleteRegKey' $x.Scope ('Remove the Add or Remove Programs entry of {0}, if it is still there.' -f $d.Name) @{ Hive = $x.Hive; View = $x.View; Path = $x.Path; Check = 'uninstall' }
            }
            foreach ($x in $f.Folders) { Add-DeleteStep 55 $x.Path ('Delete the program folder {0}' -f $x.Path) }
            foreach ($x in $f.Shortcuts) { Add-DeleteStep 60 $x.Path ('Delete the shortcut {0}' -f $x.Path) @() ('Delete the Start menu and Desktop shortcuts of {0}' -f $d.Name) }
            foreach ($x in $f.Startup) {
                if ($x.Kind -eq 'RunValue') {
                    Add-Step 60 'DeleteRegValue' $x.Scope ('Remove the startup entry {0}, which runs {1}' -f $x.Name, $x.Command) @{ Hive = $x.Hive; View = $x.View; Path = $script:RunKey; Name = $x.Name; Check = 'run' }
                }
                else { Add-DeleteStep 60 $x.Path ('Delete the startup shortcut {0}' -f $x.Path) }
            }
            foreach ($t in $f.Tasks) { Add-Step 60 'DeleteTask' 'User' ('Delete the scheduled task {0}.' -f $t.Name) @{ Name = $t.Name } }
        }
        Add-TakeoverSteps $f
        if ($f.RemovePortable) {
            foreach ($p in $f.Portables) {
                $data = Join-Path $p.Path 'data'
                $hasData = Test-Path -LiteralPath $data
                $zip = ''
                if ($hasData -and $f.DataChoice -eq 'backup') {
                    $zip = Join-Path $script:E.Desktop ('QUILL-backup-{0}-portable-{1}.zip' -f $d.Id, $stamp)
                    Add-Step 70 'Backup' 'User' ('Back up the portable data of {0} to the Desktop.' -f $d.Name) @{ Paths = @($data); Exclude = @(); Zip = $zip }
                }
                if ($hasData -and $f.DataChoice -eq 'keep') {
                    Add-DeleteStep 75 $p.Path ('Delete the portable copy {0}, keeping its data folder' -f $p.Path) @('data')
                }
                elseif ($zip) {
                    # The program goes either way; its data only after a good backup.
                    Add-DeleteStep 75 $p.Path ('Delete the portable copy {0}, keeping its data folder' -f $p.Path) @('data')
                    Add-DeleteStep 76 $data ('Delete the data folder of the portable copy, {0}' -f $data) @() '' $zip
                }
                else { Add-DeleteStep 75 $p.Path ('Delete the portable copy {0}' -f $p.Path) }
            }
        }
        if (($f.Remove -or $f.RemovePortable) -and $f.Data.Count -gt 0 -and $f.DataChoice -ne 'keep') {
            $zip = ''
            if ($f.DataChoice -eq 'backup') {
                $zip = Join-Path $script:E.Desktop ('QUILL-backup-{0}-{1}.zip' -f $d.Id, $stamp)
                Add-Step 70 'Backup' 'User' ('Back up the settings and data of {0} to the Desktop.' -f $d.Name) @{ Paths = @($f.Data | ForEach-Object { $_.Path }); Exclude = @('ocr-models'); Zip = $zip }
            }
            foreach ($x in $f.Data) {
                $except = @()
                if ($f.ModelChoice -eq 'keep') { $except = $x.Except }
                Add-DeleteStep 80 $x.Path ('Delete the settings and data of {0}: {1}' -f $d.Name, $x.Path) $except '' $zip
            }
        }
        if (($f.Remove -or $f.RemovePortable) -and $f.ModelChoice -eq 'remove') {
            foreach ($x in $f.Models) { Add-DeleteStep 82 $x.Path ('Delete the offline models of {0}: {1}' -f $d.Name, $x.Path) }
        }
    }
    # 6. Shared data, models and credentials.
    $fam = $script:Family
    if ($fam.DataChoice -ne 'keep' -and $fam.Data.Count -gt 0) {
        $zip = ''
        if ($fam.DataChoice -eq 'backup') {
            $paths = @($fam.Data | ForEach-Object { $_.Path })
            if ($fam.Custom) { $paths += @($script:CustomFolderNames | ForEach-Object { Join-Path $fam.Custom $_ } | Where-Object { Test-Path -LiteralPath $_ }) }
            $zip = Join-Path $script:E.Desktop ('QUILL-backup-shared-settings-{0}.zip' -f $stamp)
            Add-Step 70 'Backup' 'User' 'Back up the shared QUILL settings and data to the Desktop (offline models are not included).' @{ Paths = $paths; Exclude = @($script:FamilyModelNames); Zip = $zip }
        }
        foreach ($x in $fam.Data) {
            $except = @()
            if ($fam.ModelChoice -eq 'keep') { $except = $x.Except }
            Add-DeleteStep 85 $x.Path ('Delete the shared QUILL settings and data in {0}' -f $x.Path) $except '' $zip
        }
        if ($fam.Custom) {
            foreach ($n in $script:CustomFolderNames) {
                $p = Join-Path $fam.Custom $n
                if (-not (Test-Path -LiteralPath $p)) { continue }
                if ($fam.ModelChoice -eq 'keep' -and $script:FamilyModelNames -contains $n) { continue }
                Add-DeleteStep 85 $p ('Delete {0} from your chosen data folder (QUILL created it)' -f $p) @() '' $zip
            }
        }
    }
    if ($fam.ModelChoice -eq 'remove') {
        foreach ($x in $fam.Models) { Add-DeleteStep 87 $x.Path ('Delete the offline models in {0}' -f $x.Path) }
    }
    if ($fam.CredentialChoice -eq 'remove') {
        foreach ($c in $fam.Credentials) { Add-Step 88 'DeleteCredential' 'User' ('Remove the saved credential {0} from Windows Credential Manager.' -f $c) @{ Target = $c } }
    }
    # 7. The runtime last: nothing may be running from it by then.
    foreach ($r in $script:Runtimes) {
        if (-not $r.Remove) { continue }
        $uninst = if ($r.Path) { Join-Path $r.Path 'unins000.exe' } else { '' }
        if ($uninst -and (Test-Path -LiteralPath $uninst)) {
            Add-Step 90 'RunUninstaller' 'User' ('Run the uninstaller of the shared QuillVille Runtime {0} silently.' -f $r.Slot) @{ Exe = $uninst; Hive = ''; View = ''; Path = ''; Product = 'QuillVille Runtime' }
        }
        if ($r.Path -and (Test-Path -LiteralPath $r.Path)) { Add-DeleteStep 92 $r.Path ('Delete the shared QuillVille Runtime folder {0}' -f $r.Path) }
        foreach ($x in $r.Entries) {
            Add-Step 93 'DeleteRegKey' $(if ($x.Hive -eq 'HKLM') { 'Machine' } else { 'User' }) ('Remove the Add or Remove Programs entry of the QuillVille Runtime {0}, if it is still there.' -f $r.Slot) @{ Hive = $x.Hive; View = $x.View; Path = $x.Path; Check = 'uninstall' }
        }
    }
    $anyRemoval = @($script:Plan | Where-Object { $_.Kind -eq 'DeletePath' }).Count -gt 0
    if ($anyRemoval) {
        foreach ($p in @((Join-Path $script:E.LocalAppData 'QuillVille\Runtime'), (Join-Path $script:E.LocalAppData 'QuillVille'))) {
            if (Test-Path -LiteralPath $p) { Add-Step 99 'RemoveIfEmpty' 'User' ('Remove the folder {0} if nothing is left in it.' -f $p) @{ Path = $p } }
        }
    }
    $sorted = @($script:Plan | Sort-Object Order, Seq)
    $script:Plan.Clear()
    foreach ($s in $sorted) { $script:Plan.Add($s) }
}

function Show-Plan {
    Say ''
    if ($script:Plan.Count -eq 0) {
        Say 'You chose to keep everything, so there is nothing to do.'
        return
    }
    $groups = @(Get-StepGroups $script:Plan)
    Say ('Here is exactly what will be done, in this order, in {0} steps. Every single change is also listed in the log.' -f $groups.Count)
    $i = 0
    foreach ($g in $groups) {
        $i++
        $tail = ''
        if (@($g.Steps | Where-Object { $_.Scope -eq 'Machine' }).Count -gt 0) { $tail = ' This needs administrator rights.' }
        $count = ''
        if ($g.Steps.Count -gt 1) { $count = (' ({0} changes)' -f $g.Steps.Count) }
        Say ('Step {0}. {1}{2}.{3}' -f $i, $g.Name.TrimEnd('.'), $count, $tail)
        foreach ($s in $g.Steps) { Add-LogLine ('  Planned: {0}' -f $s.Text) }
    }
    $kept = @($script:Found.Values | Where-Object { (Test-Present $_) -and -not $_.Remove -and -not $_.RemovePortable })
    if ($kept.Count -gt 0) { Say ('Kept as they are: {0}.' -f (($kept | ForEach-Object { $_.Def.Name }) -join ', ')) }
    Say 'Your own documents are not touched, wherever they are.'
}

# ---------------------------------------------------------------------------
# Doing it.
# ---------------------------------------------------------------------------

$script:Locked = New-Object System.Collections.Generic.List[string]

function Test-StepAllowed([object]$Step) {
    # The final check before every change, also run by the administrator
    # half on a plan it read from disk.
    switch ($Step.Kind) {
        'DeletePath' { Assert-SafeToDelete $Step.Path }
        'RemoveIfEmpty' {
            $ok = $false
            foreach ($p in @((Join-Path $script:E.LocalAppData 'QuillVille\Runtime'), (Join-Path $script:E.LocalAppData 'QuillVille'))) { if (Test-SamePath $p $Step.Path) { $ok = $true } }
            if (-not $ok) { throw 'Refused: not a QUILL folder.' }
        }
        'RunUninstaller' {
            $leaf = Split-Path -Leaf $Step.Exe
            if ($leaf -notmatch '^(?i)unins\d{3}\.exe$') { throw "Refused: $leaf is not an Inno Setup uninstaller." }
            Assert-SafeToDelete (Split-Path -Parent $Step.Exe)
        }
        { $_ -in @('DeleteRegKey', 'DeleteRegValue') } {
            $p = [string]$Step.Path
            $ok = $false
            if ($Step.Check -eq 'uninstall') {
                $guids = @($script:Catalogue | ForEach-Object { $_.Guids }) + $script:RuntimeGuidStem
                foreach ($g in $guids) { if ($p.StartsWith($script:UninstallKey + '\', [StringComparison]::OrdinalIgnoreCase) -and $p.ToUpperInvariant().Contains($g)) { $ok = $true } }
            }
            elseif ($Step.Check -eq 'run') {
                $names = @($script:Catalogue | ForEach-Object { $_.RunValues })
                $current = Get-RegValueMap $Step.Hive $Step.View $p
                $command = $(if ($current.ContainsKey($Step.Name)) { $current[$Step.Name] } else { '' })
                $leaf = Split-Path -Leaf (Get-CommandExe $command)
                $ok = ($p -ieq $script:RunKey) -and (($names -contains $Step.Name) -or (Get-ProductByExe $leaf) -or ($leaf -ieq $script:RuntimeExe) -or -not $command)
            }
            elseif ($Step.Check -eq 'notepad') {
                # Only the Debugger value, and only while it is still QUILL's.
                $current = Get-RegValueMap $Step.Hive $Step.View $p
                $ok = $Step.Hive -eq 'HKLM' -and $Step.Kind -eq 'DeleteRegValue' -and $Step.Name -eq 'Debugger' -and
                    ($p -ieq $script:NotepadKey -or $p.StartsWith($script:NotepadKey + '\', [StringComparison]::OrdinalIgnoreCase)) -and
                    (-not $current.ContainsKey('Debugger') -or (Get-DebuggerOwner $current['Debugger']))
            }
            elseif ($Step.Check -eq 'userchoice') {
                $ok = $Step.Hive -eq 'HKCU' -and $Step.Kind -eq 'DeleteRegKey' -and
                    ($p -like 'Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\*\UserChoice*' -or $p -like 'Software\Microsoft\Windows\Shell\Associations\UrlAssociations\*\UserChoice*')
            }
            elseif ($Step.Check -eq 'fileexts') {
                $ok = $Step.Hive -eq 'HKCU' -and $Step.Kind -eq 'DeleteRegValue' -and $p -like 'Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\*\OpenWithProgids' -and (Get-ProgIdOwner $Step.Name)
            }
            elseif ($Step.Check -eq 'classes') {
                $ok = $p.StartsWith('Software\Classes\', [StringComparison]::OrdinalIgnoreCase) -or $p -ieq 'Software\RegisteredApplications' -or @('Software\QUILL', 'Software\QuillLite', 'Software\QuillRadio') -contains $p
            }
            if (-not $ok) { throw "Refused: $p is not a QUILL registry entry." }
        }
    }
}

function Invoke-Uninstaller([object]$Step) {
    if ($script:E.TestMode) { return 'Done (test mode: the uninstaller was not started)' }
    $exe = $Step.Exe
    if (-not (Test-Path -LiteralPath $exe)) { return 'Skipped: the uninstaller is missing; its leftovers are removed by the next steps' }
    try {
        $proc = Start-Process -FilePath $exe -ArgumentList @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART') -PassThru -Wait
    }
    catch {
        return ('Failed to start, perhaps blocked by an antivirus ({0}). Its leftovers are removed by the next steps' -f $_.Exception.Message)
    }
    # Inno's uninstaller hands the work to a copy of itself and exits at once;
    # wait for that copy to remove the uninstaller (up to three minutes).
    $deadline = (Get-Date).AddMinutes(3)
    while ((Test-Path -LiteralPath $exe) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 2 }
    if (Test-Path -LiteralPath $exe) { return ('Finished with exit code {0}, but it did not remove itself; the next steps clean up' -f $proc.ExitCode) }
    return 'Done'
}

function Invoke-Backup([object]$Step) {
    $zip = $Step.Zip
    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $count = 0
    $skippedFiles = 0
    $stream = [IO.File]::Open($zip, [IO.FileMode]::CreateNew)
    try {
        $archive = New-Object IO.Compression.ZipArchive($stream, [IO.Compression.ZipArchiveMode]::Create)
        try {
            foreach ($root in $Step.Paths) {
                if (-not (Test-Path -LiteralPath $root)) { continue }
                $rootItem = Get-Item -LiteralPath $root -Force
                $prefix = $rootItem.Name
                $stack = New-Object System.Collections.Generic.Stack[object]
                if ($rootItem.PSIsContainer) { $stack.Push(@($rootItem.FullName, $prefix)) }
                else {
                    [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $rootItem.FullName, $prefix)
                    $count++
                }
                while ($stack.Count -gt 0) {
                    $pair = $stack.Pop()
                    foreach ($c in @(Get-ChildItem -LiteralPath $pair[0] -Force -ErrorAction SilentlyContinue)) {
                        if ($c.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
                        if ($pair[0] -eq $rootItem.FullName -and $Step.Exclude -contains $c.Name) { continue }
                        $name = '{0}/{1}' -f $pair[1], $c.Name
                        if ($c.PSIsContainer) { $stack.Push(@($c.FullName, $name)); continue }
                        try { [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $c.FullName, $name); $count++ }
                        catch { $skippedFiles++; Add-LogLine ('Could not back up {0}: {1}' -f $c.FullName, $_.Exception.Message) }
                    }
                }
            }
        }
        finally { $archive.Dispose() }
    }
    finally { $stream.Dispose() }
    # Read it back: a backup that cannot be opened, or is missing files, is no
    # backup, and the data it was for is kept.
    $check = [IO.Compression.ZipFile]::OpenRead($zip)
    try { $entries = $check.Entries.Count } finally { $check.Dispose() }
    if ($entries -ne $count) { throw ('the backup {0} holds {1} files, not {2}' -f $zip, $entries, $count) }
    if ($skippedFiles -gt 0) { throw ('{0} files could not be read into the backup {1}' -f $skippedFiles, $zip) }
    return ('Done: {0} files saved in {1}' -f $count, $zip)
}

function Remove-Credential([string]$Target) {
    if (-not (Test-QuillCredential $Target)) { throw 'Refused: not a QUILL credential.' }
    if ($script:E.TestMode) {
        $file = Join-Path $script:E.TestRoot 'credentials.txt'
        $lines = @([IO.File]::ReadAllLines($file) | Where-Object { $_ -and $_ -ne $Target })
        [IO.File]::WriteAllLines($file, [string[]]$lines)
        return 'Done'
    }
    $cmdkey = Join-Path $script:E.Windows 'System32\cmdkey.exe'
    $null = & $cmdkey ('/delete:LegacyGeneric:target={0}' -f $Target) 2>$null
    if ($LASTEXITCODE -ne 0) { $null = & $cmdkey ('/delete:{0}' -f $Target) 2>$null }
    if ($LASTEXITCODE -eq 0) { return 'Done' }
    return 'Failed: Credential Manager did not remove it'
}

function Remove-Task([string]$Name) {
    if ($script:E.TestMode) {
        $file = Join-Path $script:E.TestRoot ('Tasks\' + $Name)
        if (-not (Test-Path -LiteralPath $file)) { return 'Already gone' }
        Remove-Item -LiteralPath $file -Force
        return 'Done'
    }
    $schtasks = Join-Path $script:E.Windows 'System32\schtasks.exe'
    $null = & $schtasks /Delete /TN $Name /F 2>$null
    if ($LASTEXITCODE -eq 0) { return 'Done' }
    if (-not (Test-TaskExists $Name)) { return 'Already gone' }
    return 'Failed: Task Scheduler did not delete it'
}

function Invoke-Step([object]$Step) {
    Test-StepAllowed $Step
    switch ($Step.Kind) {
        'StopProcess' {
            if ($script:E.TestMode) { return 'Done (test mode: no process was stopped)' }
            $p = Get-Process -Id $Step.ProcessId -ErrorAction SilentlyContinue
            if (-not $p) { return 'Already closed' }
            Stop-Process -Id $Step.ProcessId -Force
            Start-Sleep -Milliseconds 500
            return 'Done'
        }
        'RegisterRuntime' {
            if ($script:E.TestMode) { return 'Done (test mode: the runtime was not started)' }
            if (-not (Test-Path -LiteralPath $Step.Exe)) { return 'Skipped: the runtime is incomplete' }
            $proc = Start-Process -FilePath $Step.Exe -ArgumentList @('-m', 'quill.core.runtime_cli', 'register', $Step.RefId, $Step.Slot) -WindowStyle Hidden -PassThru -Wait
            if ($proc.ExitCode -eq 0) { return 'Done' }
            return ('Failed with exit code {0}' -f $proc.ExitCode)
        }
        'RunUninstaller' { return (Invoke-Uninstaller $Step) }
        'DeleteRegKey' { return (Remove-RegKeyTree $Step.Hive $Step.View $Step.Path) }
        'DeleteRegValue' { return (Remove-RegValue $Step.Hive $Step.View $Step.Path $Step.Name) }
        'DeleteTask' { return (Remove-Task $Step.Name) }
        'DeleteCredential' { return (Remove-Credential $Step.Target) }
        'Backup' { return (Invoke-Backup $Step) }
        'RemoveIfEmpty' {
            if (-not (Test-Path -LiteralPath $Step.Path)) { return 'Already gone' }
            if (@(Get-ChildItem -LiteralPath $Step.Path -Force -ErrorAction SilentlyContinue).Count -gt 0) { return 'Kept: it still has other files in it' }
            [IO.Directory]::Delete($Step.Path, $false)
            return 'Done'
        }
        'DeletePath' {
            if (-not (Test-Path -LiteralPath $Step.Path)) { return 'Already gone' }
            $failed = New-Object System.Collections.Generic.List[string]
            Remove-TreeSafely $Step.Path $failed ([string[]]@($Step.Except))
            if ($failed.Count -eq 0) { return 'Done' }
            foreach ($x in $failed) { $script:Locked.Add($x) }
            return ('Partly done: {0} items are in use or locked and were left, for example {1}' -f $failed.Count, $failed[0])
        }
    }
    throw ('Unknown step {0}' -f $Step.Kind)
}

function Get-StepGroups([object[]]$Steps) {
    $order = New-Object System.Collections.Generic.List[string]
    $map = @{}
    foreach ($s in $Steps) {
        $key = $s.Text
        if ($s -is [System.Collections.IDictionary]) { if ($s.Contains('Group') -and $s['Group']) { $key = $s['Group'] } }
        elseif ($s.PSObject.Properties['Group'] -and $s.Group) { $key = $s.Group }
        if (-not $map.ContainsKey($key)) { $map[$key] = New-Object System.Collections.Generic.List[object]; $order.Add($key) }
        $map[$key].Add($s)
    }
    foreach ($name in $order) { [pscustomobject]@{ Name = $name; Steps = $map[$name] } }
}

function Say-GroupResults([object[]]$Steps) {
    foreach ($g in @(Get-StepGroups $Steps)) {
        $bad = @($g.Steps | Where-Object { $_.Result -notlike 'Done*' -and $_.Result -notlike 'Already*' -and $_.Result -notlike 'Kept*' })
        if ($g.Steps.Count -eq 1) { Say ('{0}. Result: {1}.' -f $g.Name.TrimEnd('.'), ([string]$g.Steps[0].Result).TrimEnd('.')); continue }
        if ($bad.Count -eq 0) { Say ('{0}. Result: done.' -f $g.Name.TrimEnd('.')); continue }
        Say ('{0}. Result: {1} of {2} changes did not succeed.' -f $g.Name.TrimEnd('.'), $bad.Count, $g.Steps.Count)
        foreach ($s in $bad) { Say ('  {0} Result: {1}.' -f $s.Text.TrimEnd('.'), $s.Result.TrimEnd('.')) }
    }
}

function Invoke-Steps([object[]]$Steps) {
    foreach ($s in $Steps) {
        if (-not $script:IsDryRun -and $s.PSObject.Properties['NeedsBackup'] -and $s.NeedsBackup) {
            $backup = @($script:Plan | Where-Object { $_.Kind -eq 'Backup' -and $_.Zip -eq $s.NeedsBackup })
            if ($backup.Count -eq 0 -or $backup[0].Result -notlike 'Done*') {
                $s.Result = 'Skipped: the backup did not succeed, so this data was kept'
                Add-LogLine ('{0} Result: {1}.' -f $s.Text.TrimEnd('.'), $s.Result)
                continue
            }
        }
        try {
            $s.Result = Invoke-Step $s
            if ($s.PSObject.Properties['Verify'] -and $s.Verify -and $s.Result -like 'Done*' -and -not $script:IsDryRun -and -not (Test-StepUndone $s)) {
                $s.Result = 'Failed: it is still there after removing it'
            }
        }
        catch {
            $s.Result = 'Failed: ' + $_.Exception.Message
            if ($_.Exception -is [UnauthorizedAccessException] -or $_.Exception -is [Security.SecurityException]) { $s.Result = 'Failed: Windows did not allow the change' }
        }
        Add-LogLine ('{0} Result: {1}.' -f $s.Text.TrimEnd('.'), $s.Result.TrimEnd('.'))
    }
    Say-GroupResults $Steps
}

function Invoke-ElevatedHalf([object[]]$Steps) {
    $planFile = Join-Path $script:E.Temp ('QuillRemovalTool-plan-{0}.json' -f $script:E.Stamp)
    $resultFile = $planFile + '.results.json'
    $payload = [pscustomobject]@{ Steps = $Steps; AllowedRoots = @($script:AllowedRoots); Log = $script:LogPath }
    [IO.File]::WriteAllText($planFile, ($payload | ConvertTo-Json -Depth 6), (New-Object Text.UTF8Encoding($false)))
    $shell = (Get-Process -Id $PID).Path
    $arguments = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"{0}"' -f $PSCommandPath), '-ExecutePlan', ('"{0}"' -f $planFile))
    if ($script:LogPath) { $arguments += @('-Log', ('"{0}"' -f $script:LogPath)) }
    try {
        $proc = Start-Process -FilePath $shell -ArgumentList $arguments -Verb RunAs -Wait -PassThru
        [void]$proc
    }
    catch {
        foreach ($s in $Steps) { $s.Result = 'Skipped: administrator rights were not given' }
        return
    }
    if (Test-Path -LiteralPath $resultFile) {
        $results = [IO.File]::ReadAllText($resultFile) | ConvertFrom-Json
        foreach ($s in $Steps) {
            foreach ($r in @($results)) { if ($r.Seq -eq $s.Seq -and $r.Order -eq $s.Order) { $s.Result = [string]$r.Result } }
            if (-not $s.Result) { $s.Result = 'Unknown: the administrator window did not report it' }
        }
        Remove-Item -LiteralPath $resultFile -Force -ErrorAction SilentlyContinue
    }
    else { foreach ($s in $Steps) { $s.Result = 'Unknown: the administrator window did not report back' } }
    Remove-Item -LiteralPath $planFile -Force -ErrorAction SilentlyContinue
}

function Invoke-ExecutePlanMode {
    # The administrator half: run only the steps that need administrator
    # rights, each re-checked against the catalogue, then report back.
    Initialize-Log
    Say 'QUILL Emergency Removal Tool, administrator steps.'
    if (-not $script:E.IsAdmin) { Say 'This window does not have administrator rights, so it changes nothing.'; return }
    $payload = [IO.File]::ReadAllText($ExecutePlan) | ConvertFrom-Json
    # Machine steps may only touch what the catalogue names in the
    # machine-wide places, never anything the plan file merely claims.
    foreach ($d in $script:Catalogue) {
        foreach ($name in $d.Folders) {
            foreach ($base in @($script:E.ProgramFiles, $script:E.ProgramFilesX86)) { if ($base) { Add-AllowedRoot (Join-Path $base $name) } }
        }
        foreach ($g in $d.Groups) { Add-AllowedRoot (Join-Path $script:E.CommonStartMenu $g) }
        foreach ($s in $d.Shortcuts) { Add-AllowedRoot (Join-Path $script:E.PublicDesktop $s); Add-AllowedRoot (Join-Path $script:E.CommonStartMenu $s) }
    }
    $results = @()
    foreach ($s in @($payload.Steps)) {
        if ($s.Scope -ne 'Machine') { continue }
        $step = [pscustomobject]@{}
        foreach ($p in $s.PSObject.Properties) { $step | Add-Member -NotePropertyName $p.Name -NotePropertyValue $p.Value }
        try {
            if ($step.Kind -eq 'DeletePath' -and -not ((Test-Inside $step.Path $script:E.ProgramFiles) -or (Test-Inside $step.Path $script:E.ProgramFilesX86) -or (Test-Inside $step.Path $script:E.CommonStartMenu) -or (Test-Inside $step.Path $script:E.PublicDesktop))) {
                throw 'Refused: not a machine-wide QUILL location.'
            }
            if ($step.Kind -in @('DeleteRegKey', 'DeleteRegValue') -and $step.Hive -ne 'HKLM') { throw 'Refused: not a machine-wide registry entry.' }
            $step.Result = Invoke-Step $step
        }
        catch { $step.Result = 'Failed: ' + $_.Exception.Message }
        Say ('{0} Result: {1}.' -f $step.Text.TrimEnd('.'), ([string]$step.Result).TrimEnd('.'))
        $results += [pscustomobject]@{ Seq = $step.Seq; Order = $step.Order; Result = [string]$step.Result }
    }
    [IO.File]::WriteAllText($ExecutePlan + '.results.json', (ConvertTo-Json -InputObject @($results) -Depth 4), (New-Object Text.UTF8Encoding($false)))
}

function Invoke-Plan([bool]$Interactive) {
    $machine = @($script:Plan | Where-Object { $_.Scope -eq 'Machine' })
    $useElevation = $false
    if ($machine.Count -gt 0 -and -not $script:E.IsAdmin) {
        if ($Interactive -and -not $script:E.TestMode) {
            Say ''
            Say ('{0} of the steps are for products installed for all users, and need administrator rights.' -f $machine.Count)
            $useElevation = Ask-YesNo 'How should the tool handle them?' `
                'Ask Windows for administrator rights for those steps. A Windows security prompt will appear, and a second window will do them and close.' `
                'Skip those steps. Everything else is still done.'
        }
        if (-not $useElevation) {
            foreach ($s in $machine) { $s.Result = 'Skipped: needs administrator rights' }
        }
    }
    $runNow = @($script:Plan | Where-Object { $_.Scope -ne 'Machine' -or $script:E.IsAdmin })
    $first = @($runNow | Where-Object { $_.Order -lt 30 })
    $rest = @($runNow | Where-Object { $_.Order -ge 30 })
    Say ''
    Say 'Working. Each step is reported as it finishes.'
    Invoke-Steps $first
    if ($useElevation) {
        Say 'Asking Windows for administrator rights for the all-users steps.'
        Invoke-ElevatedHalf $machine
        Say-GroupResults $machine
    }
    elseif ($machine.Count -gt 0 -and -not $script:E.IsAdmin) { Say-GroupResults $machine }
    Invoke-Steps $rest
}

function Request-RebootCleanup([bool]$Interactive) {
    if ($script:Locked.Count -eq 0) { return }
    Say ''
    Say ('{0} files or folders could not be removed because a program is still using them.' -f $script:Locked.Count)
    $schedule = $true
    if ($Interactive) {
        $schedule = Ask-YesNo 'What should happen to them?' `
            'Remove them the next time you sign in to Windows. Choose this, then restart the computer.' `
            'Leave them. You can run this tool again after a restart.'
    }
    if (-not $schedule) { return }
    $top = New-Object System.Collections.Generic.List[string]
    foreach ($x in $script:Locked) {
        $covered = $false
        foreach ($t in $top) { if (Test-Inside $x $t) { $covered = $true } }
        if (-not $covered) { $top.Add($x) }
    }
    $n = 0
    foreach ($path in $top) {
        try {
            Assert-SafeToDelete $path
            $n++
            $isDir = Test-Path -LiteralPath $path -PathType Container
            $cmd = $(if ($isDir) { 'cmd.exe /d /c rd /s /q "{0}"' -f $path } else { 'cmd.exe /d /c del /f /q "{0}"' -f $path })
            Set-RegString 'HKCU' '' $script:RunOnceKey ('QuillRemovalToolCleanup{0}' -f $n) $cmd
            Say ('{0} will be removed the next time you sign in.' -f $path)
        }
        catch { Say ('{0} was left: {1}' -f $path, $_.Exception.Message) }
    }
    $script:NeedsRestart = $true
}
$script:NeedsRestart = $false

function Show-Report {
    $done = @($script:Plan | Where-Object { $_.Result -like 'Done*' -or $_.Result -like 'Already*' -or $_.Result -like 'Kept*' }).Count
    $failed = @($script:Plan | Where-Object { $_.Result -like 'Failed*' -or $_.Result -like 'Partly*' -or $_.Result -like 'Unknown*' })
    $skipped = @($script:Plan | Where-Object { $_.Result -like 'Skipped*' })
    Say ''
    Say 'Finished.'
    Say ('{0} of {1} changes succeeded.' -f $done, $script:Plan.Count)
    if ($failed.Count -gt 0) {
        $script:ExitCode = 1
        Say ('{0} changes did not fully succeed:' -f $failed.Count)
        foreach ($s in $failed) { Say ('  {0} Result: {1}.' -f $s.Text.TrimEnd('.'), $s.Result.TrimEnd('.')) }
    }
    if ($skipped.Count -gt 0) {
        Say ('{0} changes were skipped. The steps they belong to:' -f $skipped.Count)
        foreach ($g in @(Get-StepGroups $skipped)) { Say ('  {0}. Result: {1}.' -f $g.Name.TrimEnd('.'), $g.Steps[0].Result.TrimEnd('.')) }
    }
    foreach ($s in $failed) {
        if ($s.PSObject.Properties['Advice'] -and $s.Advice) { Say $s.Advice }
    }
    $notepadSteps = @($script:Plan | Where-Object { $_.PSObject.Properties['Check'] -and $_.Check -eq 'notepad' })
    if ($notepadSteps.Count -gt 0) {
        $left = @(Get-QuillNotepadHooks)
        if ($left.Count -eq 0) { Say 'Checked: Notepad opens Notepad again.' }
        else {
            Say ('Notepad is still set to open a QUILL product, in {0} places. Run this tool again and allow administrator rights when Windows asks, or ask an administrator to run it.' -f $left.Count)
            $script:ExitCode = 1
        }
    }
    if ($script:NeedsRestart) { Say 'Restart the computer to finish removing the files that were in use.' }
}

function Show-Ending {
    Say ''
    Say 'To install QUILL products again, fresh, download them from the QUILL releases page:'
    Say '  https://github.com/Community-Access/quill/releases'
    Say 'Instructions for this tool are in the guide Emergency Removal of QUILL Products:'
    Say '  https://github.com/Community-Access/quill/blob/main/docs/emergency-removal.md'
    if ($script:LogPath) { Say ('A log of everything this tool did is in {0}' -f $script:LogPath) }
}

# ---------------------------------------------------------------------------
# Main.
# ---------------------------------------------------------------------------

function Invoke-Main {
    if ($ExecutePlan) { Invoke-ExecutePlanMode; return }
    $interactive = -not $All
    if ($All -and -not ($KeepData -or $BackupData -or $RemoveData)) {
        Write-Host 'With -All, also choose what happens to settings and data: -KeepData, -BackupData or -RemoveData.'
        $script:ExitCode = 2
        return
    }
    Initialize-Log
    Say ('QUILL Emergency Removal Tool, version {0}.' -f $script:ToolVersion)
    Say 'This tool finds every QUILL product on this computer, current or old, installed or portable, and what they left behind.'
    Say 'It lists what it found, then asks about each product: whether to remove it, and what to do with its settings and data.'
    Say 'Nothing is changed until you have seen a full summary and answered yes.'
    Say 'Your own documents are never touched.'
    if ($script:IsDryRun) { Say 'This is a dry run: the tool shows what it would do and changes nothing.' }
    if ($script:E.TestMode) { Say ('Test mode: using the sandbox in {0}.' -f $script:E.TestRoot) }
    Say ''
    Say 'Looking for QUILL products. This can take a minute.'
    Invoke-Detection
    $present = @($script:Found.Values | Where-Object { Test-Present $_ })
    if ($present.Count -eq 0 -and $script:Runtimes.Count -eq 0 -and $script:Family.Data.Count -eq 0 -and $script:Family.Models.Count -eq 0 -and $script:Family.Credentials.Count -eq 0) {
        Say ''
        foreach ($f in $script:Found.Values) {
            foreach ($x in $f.Unverified) { Say ('A folder named {0} exists but does not look like QUILL''s, so it will be left alone.' -f $x) }
        }
        Say 'No QUILL products, leftovers or QUILL settings were found on this computer. Nothing needs removing.'
        Show-Ending
        return
    }
    Show-Inventory
    if ($interactive) {
        Say ''
        Say 'Now a few questions, one at a time.'
        Invoke-Questions
    }
    else { Set-NonInteractiveChoices }
    Build-Plan
    Show-Plan
    if ($script:Plan.Count -eq 0) { Show-Ending; return }
    if ($script:IsDryRun) {
        Say ''
        Say 'Dry run: nothing was changed.'
        Show-Ending
        return
    }
    $stops = @($script:Plan | Where-Object { $_.Kind -eq 'StopProcess' })
    if ($interactive) {
        if ($stops.Count -gt 0) {
            Say ''
            Say ('{0} QUILL programs are running and will be closed first. Anything unsaved in them will be lost.' -f $stops.Count)
        }
        $go = Ask-YesNo 'Do you want to go ahead with all of these steps?' 'Yes, do it now.' 'No, stop here and change nothing.'
        if (-not $go) {
            Say 'Stopped. Nothing was changed.'
            Show-Ending
            return
        }
    }
    Invoke-Plan $interactive
    Request-RebootCleanup $interactive
    Show-Report
    Show-Ending
}

try {
    Invoke-Main
}
catch [NoAnswerException] {
    Say ''
    Say 'No answer was given, so the tool stopped. Anything already reported as done stays done; nothing else was changed.'
    $script:ExitCode = 3
}
catch {
    Say ''
    Say ('The tool stopped because of an unexpected problem: {0}' -f $_.Exception.Message)
    Add-LogLine ($_ | Out-String)
    Say 'Please send the log file to the QUILL team. Nothing more was changed.'
    if ($script:LogPath) { Say ('The log is in {0}' -f $script:LogPath) }
    $script:ExitCode = 1
}
finally {
    if ($script:Shell) { try { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($script:Shell) } catch { } }
}
exit $script:ExitCode
