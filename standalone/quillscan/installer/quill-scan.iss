#ifndef ScanVersion
#define ScanVersion "1.3.3"
#endif
#ifndef ScanBuild
#define ScanBuild "1"
#endif
#define AppName "QUILL Scan"
#ifndef TargetArch
#define TargetArch "x64"
#endif

[Setup]
SetupIconFile=..\assets\quill-scan.ico
#ifdef Sign
SignTool=quilltrusted
SignedUninstaller=yes
#endif
AppId={{1B55B896-E9BB-5935-9C00-4C1E74CEC01C}
AppName={#AppName}
AppVersion={#ScanVersion}
AppPublisher=Community Access
DefaultDirName={localappdata}\Programs\{#AppName}
PrivilegesRequired=lowest
ArchitecturesAllowed={#TargetArch}
ArchitecturesInstallIn64BitMode={#TargetArch}
OutputDir=..\dist
OutputBaseFilename=QuillScan-Setup-{#ScanVersion}-{#TargetArch}
UninstallDisplayIcon={app}\QuillScan.exe
Compression=lzma2
SolidCompression=yes

[INI]
; The app's installed version (quill.core.app_version reads it beside the exe).
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version"; String: "{#ScanVersion}"
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version_build"; String: "{#ScanVersion}+{#ScanBuild}"

[Files]
Source: "..\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\QuillScan\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\QuillScan.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\QuillScan.exe"; Check: WantsDesktopIcon

; The desktop icon and "Launch ... now" boxes every family installer offers
; (Additional Tasks page and Finished page). Native checkboxes, not [Tasks] or
; postinstall [Run] entries: test_installer_accessible_checkboxes.py says why.
#define FamilyLaunchExe "QuillScan.exe"
#include "..\..\..\installer\desktop-and-launch.isi"
