#ifndef ScanVersion
#define ScanVersion "1.0.0"
#endif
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
AppName=QUILL Scan
AppVersion={#ScanVersion}
AppPublisher=Community Access
DefaultDirName={localappdata}\Programs\QUILL Scan
PrivilegesRequired=lowest
ArchitecturesAllowed={#TargetArch}
ArchitecturesInstallIn64BitMode={#TargetArch}
OutputDir=..\dist
OutputBaseFilename=QuillScan-Setup-{#ScanVersion}-{#TargetArch}
UninstallDisplayIcon={app}\QuillScan.exe
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\QuillScan\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\QUILL Scan"; Filename: "{app}\QuillScan.exe"
