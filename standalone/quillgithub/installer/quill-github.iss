; Quill GitHub system installer -- shared QuillVille Runtime.
#define AppName "Quill GitHub"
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
#define AppRefId "quillgithub"

[Setup]
#ifdef Sign
; Code signing (opt-in): only when ISCC gets /DSign and /Squilltrusted=<cmd>.
; See docs/code-signing.md.
SignTool=quilltrusted
SignedUninstaller=yes
#endif
AppId={{8E5C7B1A-3F22-47D9-9A61-9C0FE54D9204}}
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
VersionInfoDescription={#AppName} accessible GitHub workbench and repository editor
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableDirPage=no
DisableProgramGroupPage=auto
AllowNoIcons=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=Quill-GitHub-Setup-Shared-{#AppVersion}
SetupArchitecture=x64
Compression=lzma2/ultra
LZMADictionarySize=131072
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
RestartApplications=no
SetupIconFile=..\assets\quill-github.ico
LicenseFile=..\LICENSE.txt

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "full"; Description: "Full installation (recommended)"
Name: "compact"; Description: "Compact installation (program only, no bundled documentation)"
Name: "custom"; Description: "Custom installation"; Flags: iscustom

[Components]
Name: "runtime"; Description: "Shared QuillVille runtime (Python) -- installed once, reused by every QuillVille app"; Types: full compact custom; Flags: fixed
Name: "main"; Description: "{#AppName} (required)"; Types: full compact custom; Flags: fixed
Name: "docs"; Description: "Documentation (User Guide, Release Notes)"; Types: full custom

[Files]
Source: "..\assets\quill-github.ico"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillGitHub-installer\QuillGitHub.exe"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\LICENSE.txt"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Components: main; Flags: ignoreversion
Source: "..\docs\*"; DestDir: "{app}\docs"; Components: docs; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "CHANGELOG.html,CHANGELOG.md,whats-new-*.html"
; The guides are the Documentation box's; the changelog and this version's
; What's New always go in, because Help opens them (quill.ui.whats_new).
Source: "..\docs\CHANGELOG.html"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion
Source: "..\docs\CHANGELOG.md"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion
Source: "..\docs\whats-new-*.html"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion

; A developer app, so it offers Codex (quill.core.ai.app_connections.CODEX_APPS).
#define ToolCodex
#include "..\..\..\installer\shared-runtime.iss"

[Icons]
Name: "{group}\{#AppName} User Guide"; Filename: "{app}\docs\userguide.html"; Components: docs
Name: "{group}\{#AppName}"; Filename: "{app}\QuillGitHub.exe"; IconFilename: "{app}\quill-github.ico"; AppUserModelID: "CommunityAccess.QuillGitHub"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\QuillGitHub.exe"; IconFilename: "{app}\quill-github.ico"; AppUserModelID: "CommunityAccess.QuillGitHub"; Check: WantsDesktopIcon

; The desktop icon and "Launch ... now" boxes every family installer offers
; (Additional Tasks page and Finished page). Native checkboxes, not [Tasks] or
; postinstall [Run] entries: test_installer_accessible_checkboxes.py says why.
#define FamilyLaunchExe "QuillGitHub.exe"
#include "..\..\..\installer\desktop-and-launch.isi"

[INI]
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version"; String: "{#AppVersion}"
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version_build"; String: "{#AppVersion}+{#AppBuild}"

#include "..\..\..\installer\license-radio-group.isi"
