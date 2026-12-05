#ifndef ScanVersion
#define ScanVersion "1.0.0"
#endif
#ifndef ScanBuild
#define ScanBuild "1"
#endif
#ifndef ScanFileVersion
#define ScanFileVersion "1.0.0.1"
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
VersionInfoVersion={#ScanFileVersion}
AppPublisher=Community Access
AppPublisherURL=https://quillforall.org
AppCopyright=Copyright (c) 2026 Jeff Bishop
AppSupportURL=https://quillforall.org/support
AppUpdatesURL=https://github.com/Community-Access/quill/releases
DefaultDirName={localappdata}\Programs\QUILL Scan
PrivilegesRequired=lowest
ArchitecturesAllowed={#TargetArch}
ArchitecturesInstallIn64BitMode={#TargetArch}
OutputDir=..\dist
OutputBaseFilename=QuillScan-Setup-{#ScanVersion}
UninstallDisplayIcon={app}\QuillScan.exe
UninstallDisplayName=QUILL Scan {#ScanVersion}
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\QuillScan\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[INI]
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version"; String: "{#ScanVersion}"
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version_build"; String: "{#ScanVersion}+{#ScanBuild}"

[Icons]
Name: "{autoprograms}\QUILL Scan"; Filename: "{app}\QuillScan.exe"
