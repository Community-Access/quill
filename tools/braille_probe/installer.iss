; QUILL Braille and Speech Probe: per-user installer, no administrator rights.
; Built by build.ps1, which passes /DAppVersion and /DSourceDir.

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "dist\QuillBrailleProbe"
#endif

[Setup]
AppId={{6E0B1E0C-6C0F-4B7B-9A52-7B1D0C5A9F31}
AppName=QUILL Braille and Speech Probe
AppVersion={#AppVersion}
AppVerName=QUILL Braille and Speech Probe {#AppVersion}
AppPublisher=Community Access
DefaultDirName={localappdata}\Programs\QUILL Braille Probe
DefaultGroupName=QUILL Braille and Speech Probe
DisableProgramGroupPage=yes
DisableDirPage=yes
DisableReadyPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=QuillBrailleProbe-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
UninstallDisplayName=QUILL Braille and Speech Probe
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\QUILL Braille and Speech Probe"; Filename: "{app}\QuillBrailleProbe.exe"
Name: "{group}\Uninstall QUILL Braille and Speech Probe"; Filename: "{uninstallexe}"
Name: "{userdesktop}\QUILL Braille and Speech Probe"; Filename: "{app}\QuillBrailleProbe.exe"

[Run]
Filename: "{app}\QuillBrailleProbe.exe"; Description: "Start the probe now"; Flags: nowait postinstall skipifsilent
