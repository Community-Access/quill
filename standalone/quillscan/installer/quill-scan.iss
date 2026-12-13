#ifndef ScanVersion
#define ScanVersion "1.0.1"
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
ChangesAssociations=yes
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

[Registry]
; Per-user verbs only. Leave default applications and other Quill verbs intact.
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.png\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpg\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.jpeg\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.heic\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.heif\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.bmp\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tif\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.tiff\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.webp\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\QuillScan.Recognize"; ValueType: string; ValueName: ""; ValueData: "Recognize text with QUILL Scan"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\QuillScan.Recognize"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Document"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\QuillScan.Recognize\command"; ValueType: string; ValueName: ""; ValueData: """{app}\QuillScan.exe"" --recognize ""%1"""
