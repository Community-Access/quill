#ifndef ScanVersion
#define ScanVersion "1.4.0"
#endif
#ifndef ScanBuild
#define ScanBuild "1"
#endif
#define AppName "QUILL Scan"
#ifndef TargetArch
#define TargetArch "x64"
#endif

[Setup]
LicenseFile=..\LICENSE.txt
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

[Types]
Name: "full"; Description: "Full installation (recommended)"
Name: "compact"; Description: "Compact installation (program only, no bundled documentation)"
Name: "custom"; Description: "Custom installation"; Flags: iscustom

[Components]
Name: "main"; Description: "{#AppName} (required)"; Types: full compact custom; Flags: fixed
Name: "docs"; Description: "Documentation (User Guide, Release Notes, Product Requirements)"; Types: full custom

[INI]
; The app's installed version (quill.core.app_version reads it beside the exe).
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version"; String: "{#ScanVersion}"
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "version_build"; String: "{#ScanVersion}+{#ScanBuild}"

[Files]
Source: "..\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\QuillScan\*"; DestDir: "{app}"; Excludes: "\docs\*"; Flags: recursesubdirs createallsubdirs ignoreversion

; The guides are the Documentation box's; the changelog and this version's
; What's New always go in, because Help opens them (quill.ui.whats_new).
Source: "..\dist\QuillScan\docs\CHANGELOG.html"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillScan\docs\CHANGELOG.md"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillScan\docs\whats-new-*.html"; DestDir: "{app}\docs"; Components: main; Flags: ignoreversion
Source: "..\dist\QuillScan\docs\*"; DestDir: "{app}\docs"; Excludes: "CHANGELOG.html,CHANGELOG.md,whats-new-*.html"; Components: docs; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName} User Guide"; Filename: "{app}\docs\userguide.html"; Components: docs
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\QuillScan.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\QuillScan.exe"; Check: WantsDesktopIcon

; The desktop icon and "Launch ... now" boxes every family installer offers
; (Additional Tasks page and Finished page). Native checkboxes, not [Tasks] or
; postinstall [Run] entries: test_installer_accessible_checkboxes.py says why.
#define FamilyLaunchExe "QuillScan.exe"
#include "..\..\..\installer\desktop-and-launch.isi"

// The documentation box on the Additional Tasks page.
#include "..\..\..\installer\components-as-tasks.isi"

#include "..\..\..\installer\license-radio-group.isi"
