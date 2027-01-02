#ifndef CaptureVersion
#define CaptureVersion "1.0.0"
#endif
#ifndef CaptureBuild
#define CaptureBuild "1"
#endif
#define AppName "QUILL Capture"
#ifndef CaptureFileVersion
#define CaptureFileVersion "1.0.0.1"
#endif

[Setup]
LicenseFile=..\LICENSE.txt
AppId={{1DF20025-73A5-4D55-AEE8-76A7B193AB07}
AppName={#AppName}
AppVersion={#CaptureVersion}
VersionInfoVersion={#CaptureFileVersion}
AppPublisher=Community Access
DefaultDirName={localappdata}\Programs\{#AppName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
SetupIconFile=..\assets\quill-capture.ico
OutputDir=..\dist
OutputBaseFilename=QuillCapture-Setup-{#CaptureVersion}-x64os
UninstallDisplayIcon={app}\QuillCapture.exe
Compression=lzma2
SolidCompression=yes
#ifdef Sign
SignTool=quilltrusted
SignedUninstaller=yes
#endif

[Types]
Name: "full"; Description: "Full installation (recommended)"
Name: "compact"; Description: "Compact installation (program only, no bundled documentation)"
Name: "custom"; Description: "Custom installation"; Flags: iscustom

[Components]
Name: "main"; Description: "{#AppName} (required)"; Types: full compact custom; Flags: fixed
Name: "docs"; Description: "Documentation (User Guide, Release Notes, Product Requirements)"; Types: full custom

[INI]
; The app's installed version (quill.core.app_version reads it beside the exe).
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version"; String: "{#CaptureVersion}"
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version_build"; String: "{#CaptureVersion}+{#CaptureBuild}"

[Files]
Source: "..\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\QuillCapture\*"; DestDir: "{app}"; Excludes: "\docs\*,\capture-portable.flag,\data\*,\LICENSE.txt,\THIRD-PARTY-NOTICES.txt"; Flags: recursesubdirs createallsubdirs ignoreversion

; The guides are the Documentation box's; the changelog and this version's
; What's New always go in, because Help opens them (quill.ui.whats_new).
Source: "..\dist\QuillCapture\docs\CHANGELOG.html"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillCapture\docs\CHANGELOG.md"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillCapture\docs\whats-new-*.html"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillCapture\docs\*"; DestDir: "{app}\docs"; Excludes: "CHANGELOG.html,CHANGELOG.md,whats-new-*.html"; Components: docs; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName} User Guide"; Filename: "{app}\docs\userguide.html"; Components: docs
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\QuillCapture.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\QuillCapture.exe"; WorkingDir: "{app}"; Check: WantsDesktopIcon

; The desktop icon and "Launch ... now" boxes every family installer offers
; (Additional Tasks page and Finished page). Native checkboxes, not [Tasks] or
; postinstall [Run] entries: test_installer_accessible_checkboxes.py says why.
#define FamilyLaunchExe "QuillCapture.exe"
#include "..\..\..\installer\desktop-and-launch.isi"

// The documentation box on the Additional Tasks page.
#include "..\..\..\installer\components-as-tasks.isi"

#include "..\..\..\installer\license-radio-group.isi"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\capture-portable.flag')) then
    Result := 'This folder contains a portable copy of QUILL Capture. Choose a different installation folder to keep its data separate.';
end;
