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

[INI]
; The app's installed version (quill.core.app_version reads it beside the exe).
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version"; String: "{#CaptureVersion}"
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version_build"; String: "{#CaptureVersion}+{#CaptureBuild}"

[Files]
Source: "..\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\QuillCapture\*"; DestDir: "{app}"; Excludes: "\capture-portable.flag,\data\*,\LICENSE.txt,\THIRD-PARTY-NOTICES.txt"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\QuillCapture.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\QuillCapture.exe"; WorkingDir: "{app}"; Check: WantsDesktopIcon

; The desktop icon and "Launch ... now" boxes every family installer offers
; (Additional Tasks page and Finished page). Native checkboxes, not [Tasks] or
; postinstall [Run] entries: test_installer_accessible_checkboxes.py says why.
#define FamilyLaunchExe "QuillCapture.exe"
#include "..\..\..\installer\desktop-and-launch.isi"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\capture-portable.flag')) then
    Result := 'This folder contains a portable copy of QUILL Capture. Choose a different installation folder to keep its data separate.';
end;
