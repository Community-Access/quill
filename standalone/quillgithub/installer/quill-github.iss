# Quill GitHub system installer -- shared QuillVille Runtime.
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

[Files]
Source: "..\assets\quill-github.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\QuillGitHub-installer\QuillGitHub.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\*"; DestDir: "{app}\docs"; Flags: ignoreversion recursesubdirs createallsubdirs

#include "..\..\..\installer\shared-runtime.iss"

[Icons]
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
