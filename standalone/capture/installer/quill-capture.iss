#ifndef CaptureVersion
#define CaptureVersion "0.1.0"
#endif
#ifndef CaptureBuild
#define CaptureBuild "1"
#endif
#ifndef CaptureFileVersion
#define CaptureFileVersion "0.1.0.1"
#endif

[Setup]
AppId={{1DF20025-73A5-4D55-AEE8-76A7B193AB07}
AppName=QUILL Capture
AppVersion={#CaptureVersion}
VersionInfoVersion={#CaptureFileVersion}
AppPublisher=Community Access
DefaultDirName={localappdata}\Programs\QUILL Capture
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
Name: "{autoprograms}\QUILL Capture"; Filename: "{app}\QuillCapture.exe"; WorkingDir: "{app}"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\capture-portable.flag')) then
    Result := 'This folder contains a portable copy of QUILL Capture. Choose a different installation folder to keep its data separate.';
end;
