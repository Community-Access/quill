; QUILL Studio installer -- shared-runtime layout.
;
; Promoted from the onedir layout to the shared QuillVille Runtime
; (2026-07-24). See standalone\radio\installer\quill-radio.iss for the
; full rationale; Audio Studio follows the same pattern (per-app C
; launcher + docs only; the program itself lives in the shared runtime,
; launched via `{code:RuntimeExe} -m quill.apps.studio`). ffmpeg and
; the mpv engine are bundled into the shared runtime's tools\ by
; standalone\runtime\build_runtime.ps1 -- the per-app install no
; longer needs them.
;
; Build inputs (must exist before ISCC runs):
;   - the shared runtime at ..\..\runtime\dist\QuillVilleRuntime
;     (built by ..\..\runtime\quillville-runtime.spec, marker stamped,
;     ffmpeg/mpv staged into its tools\ so Studio finds them via
;     QUILL_APP_ROOT);
;   - the per-app QuillAudioStudio.exe at
;     ..\dist\QuillAudioStudio\QuillAudioStudio.exe (built by
;     build_native_launcher.py);
;   - the per-app icon at ..\assets\quill-audio-studio.ico;
;   - the rendered Studio docs at ..\dist\QuillAudioStudio\docs.

#define AppName "QUILL Studio"
; Version is single-sourced from build_release.ps1, which passes
; /dAppVersion=<version> to ISCC. The literal below is only the fallback for a
; manual ISCC run and must be kept in step with build_release.ps1's $version.
#ifndef AppVersion
  #define AppVersion "2.0.0"
#endif
; The build of this version and the Windows file version (X.Y.Z.B)
; (docs/release/RELEASE.md, "Build numbers"). build_release.ps1 passes
; /dAppBuild= and /dAppFileVersion=; these literals are only the fallback.
#ifndef AppBuild
  #define AppBuild "2"
#endif
#ifndef AppFileVersion
  #define AppFileVersion "2.0.0.2"
#endif
#define AppPublisher "Community Access"
#define AppURL "https://github.com/Community-Access/quill"

; -- shared runtime parameters (read by installer\shared-runtime.iss) ----------
; AppRefId is the stable per-app key the fragment uses in
; runtime.state.json. It MUST stay "studio" forever -- renaming it
; would orphan the previous reference and double-count, leaving a
; phantom install that the uninstaller cannot reclaim.
#define RuntimeVersion "3.14.8"
#define RuntimeSourceDir "..\..\runtime\dist\QuillVilleRuntime"
#define AppRefId "studio"
; quill.apps.studio REQUIRED_COMPONENTS = ("ffmpeg", "mpv") -- mpv for the
; player preview this build has always bundled.
#define ToolFfmpeg
#define ToolMpv

[Setup]
#ifdef Sign
; Code signing (opt-in). Present only when ISCC is invoked with /DSign plus a
; matching /Squilltrusted=<sign command>; Inno then signs the compiled Setup.exe
; and the generated uninstaller. A plain build passes neither, so these
; directives are absent and the unsigned build compiles unchanged. See
; docs/code-signing.md.
SignTool=quilltrusted
SignedUninstaller=yes
#endif
; Same AppId as the legacy onedir installer: it is the same product, so
; installing this variant upgrades an existing Audio Studio in place
; rather than sitting beside it.
AppId={{64D6B5F9-01E3-47D5-B49F-794DFC0106BF}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppCopyright=Copyright (c) 2026 Jeff Bishop
VersionInfoCopyright=Copyright (c) 2026 Jeff Bishop
AppSupportURL={#AppURL}
AppUpdatesURL={#AppURL}
VersionInfoVersion={#AppFileVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} accessible audio production studio (shared runtime)
DefaultDirName={autopf}\QUILL Audio Studio
DefaultGroupName=QUILL Audio Studio
DisableDirPage=no
DisableProgramGroupPage=auto
AllowNoIcons=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
; The -Shared suffix matches the per-app pattern; drop once the
; shared-runtime install is the only shipping layout.
#ifdef Offline
; The Offline Edition: build_release.ps1 -Offline stages the whisper.cpp
; engine and a starter model into the runtime payload before ISCC runs
; (scripts\stage_offline_speech.py), so this flavor dictates with zero
; network access -- and, because the runtime is shared, so does every other
; QuillVille app on the machine.
OutputBaseFilename=QUILL-Audio-Studio-Offline-Setup-{#AppVersion}
#else
OutputBaseFilename=QUILL-Audio-Studio-Setup-Shared-{#AppVersion}
#endif
; Kept in step with quill-radio.iss (2026-08-17): 64-bit Setup (Inno 7) +
; 128 MB LZMA dictionary, which dedupes the embedded runtime's near-identical
; ffmpeg.exe/ffprobe.exe pair in the solid stream (-27 MB measured on Radio).
SetupArchitecture=x64
Compression=lzma2/ultra
LZMADictionarySize=131072
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
RestartApplications=no
UninstallDisplayName={#AppName} {#AppVersion}
UninstallDisplayIcon={app}\quill-audio-studio.ico
SetupIconFile=..\assets\quill-audio-studio.ico
LicenseFile=..\LICENSE
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "full"; Description: "Full installation (recommended)"
Name: "compact"; Description: "Compact installation (program only, no bundled documentation)"
Name: "custom"; Description: "Custom installation"; Flags: iscustom

[Components]
; The runtime component is Flags: fixed -- it is part of every install
; type. Without it the per-app C launcher has no Python to spawn, and
; the app cannot launch. ffmpeg and the mpv engine are part of the
; shared runtime's payload, installed by the fragment below.
Name: "runtime"; Description: "Shared QuillVille runtime (Python) -- installed once, reused by every QuillVille app"; Types: full compact custom; Flags: fixed
Name: "main"; Description: "{#AppName} (required)"; Types: full compact custom; Flags: fixed
Name: "docs"; Description: "Documentation (User Guide)"; Types: full custom

[INI]
; The app's installed version, independent of whichever shared runtime is present.
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version"; String: "{#AppVersion}"
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version_build"; String: "{#AppVersion}+{#AppBuild}"

[Files]
; Audio Studio's own payload is tiny: just its icon, the per-app C
; launcher (the portable-mode anchor), and (optionally) its docs.
; The program itself lives in the shared runtime, installed by the
; fragment below. ffmpeg.exe / libmpv-2.dll are part of the shared
; runtime's tools\, not {app}, so they are not listed here.
; The licences: this app's own (MIT) and every third-party component it
; includes, generated by quill/tools/build_third_party_notices.py and opened
; from Help > About > Licences and Notices. No skipifsourcedoesntexist: an
; installer must not compile without them.
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\LICENSE.txt"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\assets\quill-audio-studio.ico"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillAudioStudio\QuillAudioStudio.exe"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillAudioStudio\docs\*"; DestDir: "{app}\docs"; Components: docs; Flags: ignoreversion recursesubdirs createallsubdirs

; The shared runtime (install-if-absent) + reference registration + orphan
; removal on uninstall. Defines RuntimeDir/RuntimeExe used by [Icons]/[Run].
#include "..\..\..\installer\shared-runtime.iss"

[Icons]
; There is no [Tasks] section and no postinstall [Run] entry, on purpose.
; Both put their checkboxes in the wizard's TNewCheckListBox, a custom-drawn
; control that does not expose its checked state: a screen reader announces
; every box as "not checked" whatever it is. The [Code] section at the end of
; this script builds the same choices, with the same defaults, out of native
; Windows checkboxes (TNewCheckBox), which announce checked and not checked.
; tests/unit/scripts/test_installer_accessible_checkboxes.py keeps it so.
; Every shortcut launches through the shared runtime. WorkingDir is the
; shared runtime dir so `python -m quill.apps.studio` finds the per-app
; quill package at the shared location's sitecustomize path.
Name: "{group}\{#AppName}"; Filename: "{app}\QuillAudioStudio.exe"; IconFilename: "{app}\quill-audio-studio.ico"; AppUserModelID: "CommunityAccess.QuillAudioStudio"; Components: main
Name: "{group}\{#AppName} User Guide"; Filename: "{app}\docs\userguide.html"; Components: docs
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\QuillAudioStudio.exe"; IconFilename: "{app}\quill-audio-studio.ico"; AppUserModelID: "CommunityAccess.QuillAudioStudio"; Check: WantsDesktopIcon; Components: main

[InstallDelete]
; Remove only the old product's known shortcuts during the in-place rename.
Type: files; Name: "{group}\QUILL Audio Studio.lnk"
Type: files; Name: "{group}\QUILL Audio Studio User Guide.lnk"
Type: files; Name: "{group}\Uninstall QUILL Audio Studio.lnk"
Type: files; Name: "{autodesktop}\QUILL Audio Studio.lnk"

[UninstallDelete]
; Remove only Audio Studio's own {app} payload. The shared runtime is
; left to the fragment's CurUninstallStepChanged, which deletes it
; only when unreferenced. The {app}\_internal tree that the old onedir
; layout used is gone in the shared layout.
Type: filesandordirs; Name: "{app}"

; Audio Studio shares its settings, library, and recordings store
; (%APPDATA%\Quill) with QUILL and the other apps; uninstall never
; touches that data. The full QUILL uninstaller owns that decision.

[Code]
var
  { Native checkboxes; see the note at the top of [Icons]. }
  DesktopIconCheck: TNewCheckBox;
  LaunchCheck: TNewCheckBox;

procedure InitializeWizard;
var
  TasksPage: TWizardPage;
begin
  { The page the [Tasks] section used to produce, in the same place in the
    wizard (after the Start Menu folder page), rebuilt from announcing
    controls. Unchecked by default, as the tasks were. }
  TasksPage := CreateCustomPage(wpSelectProgramGroup,
    SetupMessage(msgWizardSelectTasks), SetupMessage(msgSelectTasksDesc));
  DesktopIconCheck := TNewCheckBox.Create(TasksPage);
  DesktopIconCheck.Parent := TasksPage.Surface;
  DesktopIconCheck.Left := 0;
  DesktopIconCheck.Top := ScaleY(8);
  DesktopIconCheck.Width := TasksPage.SurfaceWidth;
  DesktopIconCheck.Caption := 'Create a &desktop icon';
  DesktopIconCheck.Checked := False;
end;

function WantsDesktopIcon(): Boolean;
begin
  Result := (DesktopIconCheck <> nil) and DesktopIconCheck.Checked;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  { Built when the Finished page is reached, because its label is only laid
    out by then. Unchecked by default, matching the run entry this replaces.
    Never offered in a silent install (the entry was skipifsilent), nor when
    the page is asking to restart (Setup hides its run list then too). }
  if (CurPageID = wpFinished) and (LaunchCheck = nil) and not WizardSilent
     and not WizardForm.YesRadio.Visible then
  begin
    LaunchCheck := TNewCheckBox.Create(WizardForm);
    LaunchCheck.Parent := WizardForm.FinishedPage;
    LaunchCheck.Left := WizardForm.FinishedLabel.Left;
    LaunchCheck.Top := WizardForm.FinishedLabel.Top +
      WizardForm.FinishedLabel.Height + ScaleY(16);
    LaunchCheck.Width := WizardForm.FinishedLabel.Width;
    LaunchCheck.Caption := '&Launch {#AppName}';
    LaunchCheck.Checked := False;
  end;
end;

{ The Finish button arrives in NextButtonClick as wpFinished. ewNoWait, like
  the nowait run entry it replaces, and as the original (non-elevated) user,
  which is what Setup does for a postinstall entry. }
procedure LaunchIfChosen(CurPageID: Integer);
var
  LaunchResult: Integer;
begin
  if (CurPageID = wpFinished) and (LaunchCheck <> nil) and LaunchCheck.Checked
     and not WizardSilent then
    ExecAsOriginalUser(ExpandConstant('{app}\QuillAudioStudio.exe'), '', ExpandConstant('{app}'),
      SW_SHOWNORMAL, ewNoWait, LaunchResult);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  LaunchIfChosen(CurPageID);
end;

#include "..\..\..\installer\license-radio-group.isi"
