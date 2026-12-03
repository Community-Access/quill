[Setup]
AppId=CommunityAccess.QuillScan
AppName=QUILL Scan
AppVersion={#ScanVersion}
AppPublisher=Community Access
DefaultDirName={localappdata}\Programs\QUILL Scan
PrivilegesRequired=lowest
ArchitecturesAllowed={#TargetArch}
ArchitecturesInstallIn64BitMode={#TargetArch}
OutputDir=..\dist
OutputBaseFilename=QuillScan-Development-{#TargetArch}
UninstallDisplayIcon={app}\QuillScan.exe
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\dist\QuillScan\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\QUILL Scan"; Filename: "{app}\QuillScan.exe"
