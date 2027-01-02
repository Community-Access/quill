; QuillPress system installer -- shared QuillVille Runtime.
;
; Follows standalone\weather\installer\quill-weather.iss: the per-app C
; launcher, licences and docs, with the program itself in the shared runtime
; (installer\shared-runtime.iss, which needs the "runtime" component below).
#define AppName "QuillPress"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#ifndef AppBuild
  #define AppBuild "1"
#endif
#ifndef AppFileVersion
  #define AppFileVersion "1.0.0.1"
#endif
#define AppPublisher "Community Access"
#define AppURL "https://github.com/Community-Access/quill"
#define RuntimeVersion "3.14.8"
#define RuntimeSourceDir "..\..\runtime\dist\QuillVilleRuntime"
#define AppRefId "quillpress"

[Setup]
#ifdef Sign
; Code signing (opt-in): only when ISCC gets /DSign and /Squilltrusted=<cmd>.
; See docs/code-signing.md.
SignTool=quilltrusted
SignedUninstaller=yes
#endif
AppId={{B6A5DE30-4C63-4B3A-A7CE-2D1C5A63F901}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
AppUpdatesURL={#AppURL}
AppCopyright=Copyright (c) 2026 Jeff Bishop
VersionInfoCopyright=Copyright (c) 2026 Jeff Bishop
VersionInfoVersion={#AppFileVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} accessible WordPress publishing and form authoring
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableDirPage=no
DisableProgramGroupPage=auto
AllowNoIcons=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=Quill-Press-Setup-Shared-{#AppVersion}
SetupArchitecture=x64
Compression=lzma2/ultra
LZMADictionarySize=131072
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
RestartApplications=no
SetupIconFile=..\assets\quill-press.ico
LicenseFile=..\LICENSE.txt
UninstallDisplayName={#AppName} {#AppVersion}
UninstallDisplayIcon={app}\quill-press.ico
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "full"; Description: "Full installation (recommended)"
Name: "compact"; Description: "Compact installation (program only, no bundled documentation)"
Name: "custom"; Description: "Custom installation"; Flags: iscustom

[Components]
; The runtime component is fixed: without it the C launcher has no Python.
Name: "runtime"; Description: "Shared QuillVille runtime (Python) -- installed once, reused by every QuillVille app"; Types: full compact custom; Flags: fixed
Name: "main"; Description: "{#AppName} (required)"; Types: full compact custom; Flags: fixed
Name: "docs"; Description: "Documentation (User Guide, Release Notes)"; Types: full custom

[Files]
Source: "..\assets\quill-press.ico"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillPress-installer\QuillPress.exe"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\LICENSE.txt"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\docs\*"; DestDir: "{app}\docs"; Components: docs; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "CHANGELOG.html,CHANGELOG.md,whats-new-*.html"
; The changelog and this version's What's New are in the required component,
; not in docs: Help > What's New and Help > Changelog open them (quill.ui.whats_new),
; and a Compact or Custom install without Documentation would leave both with
; nothing to open. They are excluded from the docs line so the two never fight.
Source: "..\docs\CHANGELOG.html"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion
Source: "..\docs\CHANGELOG.md"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\docs\whats-new-*.html"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion skipifsourcedoesntexist

#include "..\..\..\installer\shared-runtime.iss"

[Icons]
Name: "{group}\{#AppName} User Guide"; Filename: "{app}\docs\userguide.html"; Components: docs
Name: "{group}\{#AppName}"; Filename: "{app}\QuillPress.exe"; IconFilename: "{app}\quill-press.ico"; AppUserModelID: "CommunityAccess.QuillPress"; Components: main
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\QuillPress.exe"; IconFilename: "{app}\quill-press.ico"; AppUserModelID: "CommunityAccess.QuillPress"; Check: WantsDesktopIcon; Components: main

; The desktop icon and "Launch ... now" boxes every family installer offers
; (Additional Tasks page and Finished page). Native checkboxes, not [Tasks] or
; postinstall [Run] entries: test_installer_accessible_checkboxes.py says why.
#define FamilyLaunchExe "QuillPress.exe"
#include "..\..\..\installer\desktop-and-launch.isi"

[UninstallDelete]
; Only Press's own payload; the shared runtime is the fragment's to remove.
Type: filesandordirs; Name: "{app}"

[INI]
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version"; String: "{#AppVersion}"
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version_build"; String: "{#AppVersion}+{#AppBuild}"

#include "..\..\..\installer\license-radio-group.isi"
