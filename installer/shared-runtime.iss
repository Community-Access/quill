; Shared QuillVille Runtime -- includable Inno Setup fragment.
;
; The shared runtime (one CPython + wxPython + the shared packages, built by
; standalone\runtime\quillville-runtime.spec) is installed ONCE per user and
; reused by every QuillVille app. An app installer includes this fragment to:
;   1. install the runtime into {localappdata}\QuillVille\Runtime, but ONLY when
;      a matching version is not already there (a sibling app installed it);
;   2. register this app's reference so the runtime survives until the last app
;      that needs it is uninstalled (quill.core.runtime_cli -> runtime_refs);
;   3. remove the shared runtime on uninstall only when it becomes unreferenced.
;
; RELEASE CHANNEL SLOTS (release-channels plan 6.5, 2026-10). Each channel has
; its own runtime folder: Runtime\3.14 (Stable, the folder that always existed),
; Runtime\3.14-beta and Runtime\3.14-dev. Within a slot the newest build wins,
; as before; across slots nothing is shared, so a Beta Quill Radio can never put
; Beta code under a Stable QUILL Lite. The slot comes from /CHANNEL=stable|beta|dev
; on the command line -- the updater always passes it -- or, for a hand install,
; from the version: Stable for a final number, Beta for any pre-release. The
; slot and channel are written into {app}\quill-app-version.ini ([runtime] slot=,
; [app] channel=), where the native launcher reads slot= (runtime_resolve.c).
; Python mirror: quill/core/updater/runtime_slots.py.
;
; The app installer must define these BEFORE #include-ing this file:
;   #define RuntimeVersion   "3.14.8"     ; the CPython version the runtime ships
;   #define RuntimeSourceDir "..\..\runtime\dist\QuillVilleRuntime"  ; built payload
;   #define AppRefId         "radio"      ; this app's stable id in runtime_refs
; and, for a media app, one define per tool it declares in REQUIRED_COMPONENTS:
;   #define ToolFfmpeg                    ; quill.apps.radio declares "ffmpeg"
;   #define ToolMpv                       ; ...and "mpv"
; plus, for an app that plays YouTube (Radio), the JavaScript runtime yt-dlp
; solves YouTube's challenges with, and for Radio the OptiLab Core adapter:
;   #define ToolDeno                      ; tools\deno\deno.exe + DENO-LICENSE.txt
;   #define ToolOptiLab                   ; quill-optilab.exe + its LICENSE/NOTICE
; (tools\copilot and tools\codex need no define: every runtime carries them.)
; and, for an app whose features run on the bundled Node.js (#2503):
;   #define ToolNode                     ; tools\nodejs (code language servers, WordPress Practice Site)
;   #define ToolLanguageServers           ; tools\language-servers (a node_modules tree)
;   #define ToolWpPlayground              ; tools\wp-playground-cli (WordPress Practice Site)
;   #define ToolRipgrep                   ; tools\ripgrep (fast search)
; The Studio Offline Edition (/DOffline) also packs tools\speech and the bundled
; speech model, which the gated runtime wildcard skips.
; and its [Icons]/[Run] should launch the app via:
;   {code:RuntimeExe} -m <the app's module>     (e.g. -m quill.apps.radio)

[Files]
; The payload's own marker, extracted to {tmp} before anything is copied, so
; RuntimeNeedsInstall can compare the build this setup CARRIES against the
; build already installed. Without it the check could only see one side.
Source: "{#RuntimeSourceDir}\quillville-runtime.json"; Flags: dontcopy noencryption
; The runtime itself, gated by RuntimeNeedsInstall so a second app skips it.
; tools\ and the OptiLab adapter are excluded here and installed
; unconditionally below -- see why.
Source: "{#RuntimeSourceDir}\*"; DestDir: "{code:RuntimeDir}"; Components: runtime; \
  Excludes: "tools,tools\*,quill-optilab.exe,OptiLabCore-LICENSE.txt,OptiLabCore-NOTICE.txt"; \
  Check: RuntimeNeedsInstall; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall

; -- the media tools, installed in EVERY order ------------------------------
;
; WHY THESE ARE NOT GATED BY RuntimeNeedsInstall
; ----------------------------------------------
; The runtime is one shared thing; the media tools beside it are contributed
; per app (scripts\StageMediaTools.ps1), because ffmpeg + libmpv are 306 MB and
; four of the seven apps never call them. Those two facts used to meet in one
; [Files] line: tools\ rode along inside the gated runtime wildcard, so whether
; a machine ended up with libmpv depended on the ORDER the apps were installed
; in. Install Cast (ffmpeg only, newer runtime build) and then Radio (ffmpeg +
; mpv, older build) and Radio's whole payload was skipped -- mpv never landed,
; Radio dropped to Windows Media, and it lost Ogg/Opus/HLS stations, output
; device selection and the DVR buffer. Reinstalling could not fix it either:
; the reinstall hit the same skip, which made media_health's "reinstalling
; restores it" advice untrue in exactly the case it was written for.
;
; So the tools are their own entries with no Check. Each app always lays down
; what it declares, whoever installed first, and a machine's tools become the
; UNION of what its apps need rather than whatever the newest runtime build
; happened to carry. It costs install-time copying and nothing in download
; size -- these bytes are already in this installer's payload -- and it is what
; makes a media app repairable by reinstalling it, on its own, in any order.
;
; ignoreversion + the same-content payload make a repeat install a no-op copy.
; An app that declares no media tools defines neither symbol and ships none,
; which also stops it silently packing 306 MB another app's build happened to
; leave in the communal runtime dist.
; Pinned by tests\unit\structure\test_shared_runtime_installer.py.
#ifdef ToolFfmpeg
#pragma message "shared-runtime: packing tools\ffmpeg (this app declares ffmpeg)"
Source: "{#RuntimeSourceDir}\tools\ffmpeg\*"; DestDir: "{code:RuntimeDir}\tools\ffmpeg"; \
  Components: runtime; \
  Excludes: "LICENSE.GPLv3.txt,README-SOURCE.txt"; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall
; FFmpeg's licence and source offer (quill\data\notices\ffmpeg, staged by
; scripts\StageMediaTools.ps1). Named one by one, with no wildcard and no
; skipifsourcedoesntexist, so ISCC refuses to compile an installer that would
; ship this GPLv3 build of FFmpeg without them.
Source: "{#RuntimeSourceDir}\tools\ffmpeg\LICENSE.GPLv3.txt"; DestDir: "{code:RuntimeDir}\tools\ffmpeg"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
Source: "{#RuntimeSourceDir}\tools\ffmpeg\README-SOURCE.txt"; DestDir: "{code:RuntimeDir}\tools\ffmpeg"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
#endif
#ifdef ToolMpv
#pragma message "shared-runtime: packing tools\mpv (this app declares mpv)"
Source: "{#RuntimeSourceDir}\tools\mpv\*"; DestDir: "{code:RuntimeDir}\tools\mpv"; \
  Components: runtime; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall
#endif
; deno: yt-dlp's JavaScript runtime for YouTube's signature and "n" challenges
; (quill.core.js_runtime.find_deno). Same reasoning as the tools above --
; ungated, or a second app installed after a newer runtime would skip it and
; YouTube would degrade with nothing downloaded to repair it (2026-09-27).
#ifdef ToolDeno
#pragma message "shared-runtime: packing tools\deno (this app plays YouTube)"
Source: "{#RuntimeSourceDir}\tools\deno\*"; DestDir: "{code:RuntimeDir}\tools\deno"; \
  Components: runtime; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall
#endif
; The AI engines: the Copilot SDK native runtime and OpenAI Codex app-server. Not
; per app -- standalone\runtime\build_runtime.ps1 stages both into every shared
; runtime (codex.md section 9) -- so no Tool define. Ungated for the same reason as
; the tools above. Each required file and its licence are named one by one,
; with no skipifsourcedoesntexist, so ISCC refuses to compile an installer that
; would ship either engine without its licence. Copilot is SDK 2's native
; runtime library and licence only; no CLI executable or wrapper is shipped.
Source: "{#RuntimeSourceDir}\tools\copilot\runtime.node"; DestDir: "{code:RuntimeDir}\tools\copilot"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
Source: "{#RuntimeSourceDir}\tools\copilot\COPILOT-CLI-LICENSE.txt"; DestDir: "{code:RuntimeDir}\tools\copilot"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
Source: "{#RuntimeSourceDir}\tools\codex\codex-app-server.exe"; DestDir: "{code:RuntimeDir}\tools\codex"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
; Codex's code-mode helper: the pinned models call tools only from inside the
; exec tool, which runs in it (docs\engineering\codex-g3-live-check.md, option 1).
Source: "{#RuntimeSourceDir}\tools\codex\codex-code-mode-host.exe"; DestDir: "{code:RuntimeDir}\tools\codex"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
Source: "{#RuntimeSourceDir}\tools\codex\CODEX-LICENSE.txt"; DestDir: "{code:RuntimeDir}\tools\codex"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
Source: "{#RuntimeSourceDir}\tools\codex\CODEX-NOTICE.txt"; DestDir: "{code:RuntimeDir}\tools\codex"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
; Node.js and what runs on it, staged into every runtime by
; standalone\runtime\stage_runtime_tools.ps1 and gated in runtime-inventory.json,
; but excluded from the gated wildcard above like every tools\ folder -- so until
; 2026-11-30 (#2503) an installed app never got them: Navigate > Code language
; servers and the WordPress Practice Site reported their tools missing, though
; the portable copies carried them. Per app, behind a define, so an app that
; never starts a language server does not pack Node.js. The destination is the
; runtime folder quill.core.lsp.servers and workbench_practice.find_cli search.
#ifdef ToolNode
#pragma message "shared-runtime: packing tools\nodejs"
Source: "{#RuntimeSourceDir}\tools\nodejs\*"; DestDir: "{code:RuntimeDir}\tools\nodejs"; \
  Components: runtime; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall
#endif
#ifdef ToolLanguageServers
#pragma message "shared-runtime: packing tools\language-servers"
Source: "{#RuntimeSourceDir}\tools\language-servers\*"; DestDir: "{code:RuntimeDir}\tools\language-servers"; \
  Components: runtime; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall
#endif
#ifdef ToolWpPlayground
#pragma message "shared-runtime: packing tools\wp-playground-cli"
Source: "{#RuntimeSourceDir}\tools\wp-playground-cli\*"; DestDir: "{code:RuntimeDir}\tools\wp-playground-cli"; \
  Components: runtime; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall
#endif
#ifdef ToolRipgrep
#pragma message "shared-runtime: packing tools\ripgrep"
Source: "{#RuntimeSourceDir}\tools\ripgrep\*"; DestDir: "{code:RuntimeDir}\tools\ripgrep"; \
  Components: runtime; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall
#endif
; The Studio Offline Edition's whisper.cpp engine and starter model
; (scripts\stage_offline_speech.py). tools\speech is excluded from the gated
; wildcard and the model rides inside it, so without these entries
; quill-audio-studio.iss -DOffline compiled an installer that never carried the
; engine, and skipped the model whenever a runtime of the same build was there.
#ifdef Offline
#pragma message "shared-runtime: packing tools\speech and speech-models-bundled (Offline Edition)"
Source: "{#RuntimeSourceDir}\tools\speech\*"; DestDir: "{code:RuntimeDir}\tools\speech"; \
  Components: runtime; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall
Source: "{#RuntimeSourceDir}\speech-models-bundled\*"; DestDir: "{code:RuntimeDir}\speech-models-bundled"; \
  Components: runtime; \
  Flags: ignoreversion recursesubdirs createallsubdirs uninsneveruninstall
#endif
; The OptiLab Core adapter sits beside QuillVilleRuntime.exe (where
; exact_optilab looks), so it used to ride inside the gated runtime wildcard
; and a second app skipped it -- exactly the install-order trap the tools had.
#ifdef ToolOptiLab
#pragma message "shared-runtime: packing quill-optilab.exe (this app declares OptiLab)"
Source: "{#RuntimeSourceDir}\quill-optilab.exe"; DestDir: "{code:RuntimeDir}"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
Source: "{#RuntimeSourceDir}\OptiLabCore-LICENSE.txt"; DestDir: "{code:RuntimeDir}"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
Source: "{#RuntimeSourceDir}\OptiLabCore-NOTICE.txt"; DestDir: "{code:RuntimeDir}"; \
  Components: runtime; \
  Flags: ignoreversion uninsneveruninstall
#endif

[INI]
; Which runtime slot this install runs from, and the channel it was made for.
; The launcher beside this file reads slot=; with none it uses Runtime\3.14.
Filename: "{app}\quill-app-version.ini"; Section: "runtime"; Key: "slot"; String: "{code:RuntimeSlot}"
Filename: "{app}\quill-app-version.ini"; Section: "app"; Key: "channel"; String: "{code:InstallChannel}"

[Run]
; Record that this app needs this runtime SLOT (idempotent). Keyed by slot
; ("3.14", "3.14-beta") so a Beta slot is removed when its last app leaves
; (runtime_refs.slot_of treats an older "3.13.1" key as the Stable slot). Runs
; the shared runtime's own Python so the tested refcount logic does the work.
Filename: "{code:RuntimeExe}"; Parameters: "-m quill.core.runtime_cli register {#AppRefId} {code:RuntimeSlot}"; \
  StatusMsg: "Registering the shared runtime..."; Flags: runhidden waituntilterminated
; Then, only when this setup laid the runtime down, delete what an older build
; left behind. The copy above never deletes, so a runtime installed over one
; of a different shape kept every file the new one no longer ships -- the 6,547
; loose .py copies the 2026-12-28 runtime dropped would otherwise stay on disk
; for good. The new runtime's own manifest (quillville-runtime-files.txt) says
; what it ships; quill.core.runtime_prune deletes the rest of _internal and
; nothing outside it (tools\, the root files and every user folder are never
; touched). A file another running app holds open is skipped until the next
; install. Always exits 0. Pinned by test_shared_runtime_installer.py.
Filename: "{code:RuntimeExe}"; Parameters: "-m quill.core.runtime_cli prune-stale ""{code:RuntimeDir}"""; \
  StatusMsg: "Removing files the previous runtime left behind..."; Check: RuntimeNeedsInstall; \
  Flags: runhidden waituntilterminated
; Then free a slot no installed app can still need (about 335 MB each): an
; older Python's (Runtime\3.13) -- the last app to move to the new Python is the
; one that reclaims it -- and, since 2026-10-15, a Beta or Dev slot of this
; Python that its last app has left (Runtime\3.14-beta once every Beta app is
; back on Stable). quill.core.runtime_reclaim keeps any slot an app is
; registered on, any slot an installed app's ini names, any slot a shortcut
; runs from, and every older Stable slot while any installed app's ini predates
; slot=. Never the slot being installed into. Always exits 0.
Filename: "{code:RuntimeExe}"; Parameters: "-m quill.core.runtime_cli reclaim-old-slots {code:RuntimeSlot}"; \
  StatusMsg: "Removing runtimes no app uses any more..."; Flags: runhidden waituntilterminated
; Repair a "start with Windows" entry an older build wrote as the bare runtime
; exe. The app repairs its own entry at launch, but that needs a launch -- and
; this is the entry that PREVENTS one: before 3.0.2 the bare runtime met the
; listener with PyInstaller's "Unhandled exception in script" box at every
; login, and nothing suggested that opening the app by hand would cure it
; (reported 2026-09-29). {app} is passed so the repaired entry names this app's
; native launcher, whose path survives a runtime upgrade. Always exits 0, so a
; locked-down registry costs the repair and not the install.
Filename: "{code:RuntimeExe}"; Parameters: "-m quill.core.runtime_cli heal-launch-entries ""{app}"""; \
  StatusMsg: "Checking the startup entry..."; Flags: runhidden waituntilterminated

[Code]
function RuntimeMajor(): string;
var
  Version: string;
  Dot: Integer;
begin
  // "3.14.8" -> "3.14": the runtime is keyed by MAJOR, never overwritten in
  // place, so a future Python major lands alongside rather than on top of it.
  Version := '{#RuntimeVersion}';
  Dot := Pos('.', Version);
  if Dot = 0 then begin Result := Version; exit; end;
  Result := Copy(Version, 1, Dot);
  Version := Copy(Version, Dot + 1, Length(Version));
  Dot := Pos('.', Version);
  if Dot = 0 then Result := Result + Version
  else Result := Result + Copy(Version, 1, Dot - 1);
end;

// The channel this install is for: /CHANNEL= when given (the updater always
// gives it), else Stable for a final version and Beta for any pre-release, so
// a hand install from the website lands somewhere sensible.
function InstallChannel(Param: string): string;
begin
  Result := Lowercase(ExpandConstant('{param:CHANNEL|}'));
  if (Result <> 'stable') and (Result <> 'beta') and (Result <> 'dev') then
  begin
#ifdef AppVersion
    if Pos('-dev', '{#AppVersion}') > 0 then
      Result := 'dev'
    else if Pos('-', '{#AppVersion}') > 0 then
      Result := 'beta'
    else
      Result := 'stable';
#else
    Result := 'stable';
#endif
  end;
end;

// "3.14" for Stable, "3.14-beta", "3.14-dev".
function RuntimeSlot(Param: string): string;
begin
  Result := RuntimeMajor();
  if InstallChannel('') <> 'stable' then
    Result := Result + '-' + InstallChannel('');
end;

function RuntimeDir(Param: string): string;
begin
  // MUST match the launcher: quill/native/launcher/runtime_resolve.c probes
  // %LOCALAPPDATA%\QuillVille\Runtime\<major>\quillville-runtime.json, and
  // the design's side-by-side-by-major rule depends on that segment. This
  // installed to the UNVERSIONED folder, so a fresh install laid the runtime
  // somewhere the launcher never looks and the app could not start at all --
  // "Quill Radio could not find a Python runtime" (found 2026-08-16).
  // tests/unit/structure/test_shared_runtime_installer.py pins the agreement.
  Result := ExpandConstant('{localappdata}\QuillVille\Runtime') + '\' + RuntimeMajor();
  // A Beta or Dev install gets its own slot beside Stable's (see the header).
  if InstallChannel('') <> 'stable' then
    Result := Result + '-' + InstallChannel('');
end;

function RuntimeExe(Param: string): string;
begin
  Result := RuntimeDir('') + '\QuillVilleRuntime.exe';
end;

// Read one value out of a quillville-runtime.json marker with plain string ops
// (the marker is a tiny, fixed-shape JSON object, so a full parser is overkill
// and would not be available in Pascal anyway). '' when absent or unreadable.
function MarkerValue(MarkerFile, Key: string): string;
var
  Content: AnsiString;
  Text, Quoted: string;
  P, Q: Integer;
begin
  Result := '';
  if not FileExists(MarkerFile) then
    exit;
  if not LoadStringFromFile(MarkerFile, Content) then
    exit;
  Text := String(Content);
  Quoted := '"' + Key + '"';
  P := Pos(Quoted, Text);
  if P = 0 then
    exit;
  // Move past the key and its colon to the opening quote of the value.
  Text := Copy(Text, P + Length(Quoted), Length(Text));
  P := Pos('"', Text);
  if P = 0 then
    exit;
  Text := Copy(Text, P + 1, Length(Text));
  Q := Pos('"', Text);
  if Q = 0 then
    exit;
  Result := Copy(Text, 1, Q - 1);
end;

function InstalledMarkerFile(): string;
begin
  Result := RuntimeDir('') + '\quillville-runtime.json';
end;

function InstalledRuntimeVersion(): string;
begin
  Result := MarkerValue(InstalledMarkerFile(), 'python');
end;

// The [Files] Check: install the shared runtime unless what is already there is
// the same CPython AND at least as new as the payload this setup carries.
//
// The version-only test this replaced was the whole bug: the runtime carries
// the entire `quill` package -- every app's actual code -- so two builds on the
// same CPython are NOT interchangeable. An update installed beside an existing
// runtime skipped the copy and the app kept running the old code, with the
// installer reporting success (#1217 was the same fault with a coarser
// symptom; the build id gained time granularity here so two builds on one day
// are no longer indistinguishable).
//
// Newer-or-equal installed build is left alone, so installing an older sibling
// app never downgrades the shared runtime. An unreadable or missing build on
// either side means install: correctness beats bandwidth.
// Mirrors quill.core.runtime_marker.needs_install, which is unit-tested.
var
  gRuntimeChecked: Boolean;
  gRuntimeNeeded: Boolean;

function RuntimeNeedsInstall(): Boolean;
var
  PayloadBuild, InstalledBuild: string;
begin
  if not gRuntimeChecked then
  begin
    gRuntimeChecked := True;
    gRuntimeNeeded := True;
    if InstalledRuntimeVersion() = '{#RuntimeVersion}' then
    begin
      ExtractTemporaryFile('quillville-runtime.json');
      PayloadBuild := MarkerValue(
        ExpandConstant('{tmp}\quillville-runtime.json'), 'build');
      InstalledBuild := MarkerValue(InstalledMarkerFile(), 'build');
      // Build ids are sortable stamps (yyyy-mm-ddThh:mm:ssZ), so a plain
      // string compare orders them.
      if (PayloadBuild <> '') and (InstalledBuild <> '')
         and (InstalledBuild >= PayloadBuild)
         // Repair an incomplete install of this build. An older sibling
         // must never replace newer shared code, even during repair.
         and ((InstalledBuild > PayloadBuild) or FileExists(RuntimeExe(''))) then
        gRuntimeNeeded := False;
    end;
  end;
  Result := gRuntimeNeeded;
end;

// -- the Select Components page ---------------------------------------------
//
// The runtime row is Flags: fixed, so it is always checked and Space does
// nothing -- and a screen reader does not say the box is unavailable, so a
// tester heard a checkbox that looked broken, even when the runtime was
// already installed. A listener must never meet a box they cannot change
// without being told why, so:
//   1. a components page where no row can be changed is skipped outright;
//   2. where a row can be changed (the documentation, today), the page stays
//      and the runtime row says it is always installed -- or that it is
//      already installed, when RuntimeNeedsInstall finds this build or a
//      newer one in place.
// QuillVille starts an app's setup with no arguments (install_handoff.py), so
// its installs and updates meet this same page; the updater runs /VERYSILENT
// and meets no page at all. Pinned by tests/unit/structure/test_components_page.py.
const
  FamilyRuntimeRowPrefix = 'Shared QuillVille runtime';

function FamilyNoComponentCanChange(): Boolean;
var
  I: Integer;
begin
  Result := True;
  for I := 0 to WizardForm.ComponentsList.Items.Count - 1 do
    if WizardForm.ComponentsList.ItemEnabled[I] then
    begin
      Result := False;
      exit;
    end;
end;

procedure FamilyLabelRuntimeRow();
var
  I: Integer;
begin
  for I := 0 to WizardForm.ComponentsList.Items.Count - 1 do
    if Pos(FamilyRuntimeRowPrefix, WizardForm.ComponentsList.ItemCaption[I]) = 1 then
    begin
      if RuntimeNeedsInstall() then
        WizardForm.ComponentsList.ItemCaption[I] :=
          'Shared QuillVille runtime (Python): always installed, cannot be turned off; ' +
          'reused by every QuillVille app'
      else
        WizardForm.ComponentsList.ItemCaption[I] :=
          'Shared QuillVille runtime (Python): already installed and up to date, ' +
          'cannot be turned off';
    end;
end;

<event('ShouldSkipPage')>
function ShouldSkipPage_FamilyFixedComponents(PageID: Integer): Boolean;
begin
  Result := (PageID = wpSelectComponents) and FamilyNoComponentCanChange();
end;

<event('CurPageChanged')>
procedure CurPageChanged_FamilyRuntimeRow(CurPageID: Integer);
begin
  if CurPageID = wpSelectComponents then
    FamilyLabelRuntimeRow();
end;

// On uninstall: drop this app's reference. runtime_cli exits 10 when the slot
// is now unreferenced -- then, and only then, remove that slot's folder. The
// slot is read from the marker BEFORE the app's files go (an uninstall has no
// /CHANNEL), so a Beta app removes the Beta slot and never Stable's.
var
  gUninstallSlot: string;

// -- what the app left running and at logon (#5101) ------------------------
//
// THE REBOOT BUG. An app's own "start with Windows" option writes an HKCU Run
// value (radio_startup.py and its siblings); no installer ever wrote it, so
// no uninstaller removed it. And a running tray app keeps its launcher open
// (launcher.c waits on the child), so the per-user uninstall -- which has no
// Restart Manager and cannot queue reboot deletes -- left the launcher
// behind while this fragment, below, deleted the runtime. At the next logon
// the Run value started the orphaned launcher, which said "The QuillVille
// Runtime is missing". So, before any file goes: close what runs from {app}
// (asking first, unless silent), and remove the Run value that points here.
#ifndef AppRunValue
  #if AppRefId == "radio"
    #define AppRunValue "QuillRadio"
  #elif AppRefId == "cast"
    #define AppRunValue "QuillCast"
  #elif AppRefId == "weather"
    #define AppRunValue "QuillWeather"
  #elif AppRefId == "inkwell"
    #define AppRunValue "QuillInkwell"
  #elif AppRefId == "transcribe"
    #define AppRunValue "QuillTranscribe"
  #elif AppRefId == "quillville"
    #define AppRunValue "QuillVille"
  #else
    #define AppRunValue ""
  #endif
#endif

const
  QuillRunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';

function AppProcessScript(Stop: Boolean): string;
var
  AppDir: string;
begin
  // Every process whose program is inside {app}, and the runtime process
  // each one started. Matched by full path, never by name, so a portable
  // copy elsewhere is not touched. The exit code is how many were found.
  AppDir := AddBackslash(ExpandConstant('{app}'));
  StringChangeEx(AppDir, '''', '''''', True);
  Result := '-NoProfile -NonInteractive -ExecutionPolicy Bypass -Command "' +
    '$a=''' + AppDir + '''; $all=@(Get-CimInstance Win32_Process); ' +
    '$own=@($all | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith($a, [StringComparison]::OrdinalIgnoreCase) -and $_.Name -notlike ''unins*'' }); ' +
    '$ids=@($own | ForEach-Object { $_.ProcessId }); ' +
    '$kids=@($all | Where-Object { $ids -contains $_.ParentProcessId } | ForEach-Object { $_.ProcessId }); ';
  if Stop then
    Result := Result + '($kids + $ids) | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }; Start-Sleep -Milliseconds 500; ';
  Result := Result + 'exit [Math]::Min($own.Count, 100)"';
end;

procedure StopRunningApp();
var
  Found: Integer;
begin
  if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'), AppProcessScript(False),
              '', SW_HIDE, ewWaitUntilTerminated, Found) then
    exit;
  if Found <= 0 then
    exit;
  if not UninstallSilent() then
    if MsgBox('{#SetupSetting("AppName")} is still running. It has to close before it can be removed.' + #13#10#13#10 +
              'Close it now? Anything not saved in it will be lost.' + #13#10#13#10 +
              'Choose No to close it yourself first; files that are still in use are left behind.',
              mbConfirmation, MB_YESNO) <> IDYES then
      exit;
  Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'), AppProcessScript(True),
       '', SW_HIDE, ewWaitUntilTerminated, Found);
end;

procedure RemoveStartupEntries();
var
  Names: TArrayOfString;
  I: Integer;
  Data, AppDir, RuntimeRoot: string;
begin
  // A Run value that starts a program inside {app}, whatever its name; and
  // this app's own value when it starts the shared runtime instead (the
  // interpreter form app_command writes when no launcher is known). A value
  // pointing anywhere else -- a portable copy -- is left alone.
  AppDir := Lowercase(AddBackslash(ExpandConstant('{app}')));
  RuntimeRoot := Lowercase(ExpandConstant('{localappdata}\QuillVille\Runtime\'));
  if not RegGetValueNames(HKCU, QuillRunKey, Names) then
    exit;
  for I := 0 to GetArrayLength(Names) - 1 do
    if RegQueryStringValue(HKCU, QuillRunKey, Names[I], Data) then
      if (Pos(AppDir, Lowercase(Data)) > 0) or
         (('{#AppRunValue}' <> '') and (CompareText(Names[I], '{#AppRunValue}') = 0) and
          (Pos(RuntimeRoot, Lowercase(Data)) > 0)) then
        RegDeleteValue(HKCU, QuillRunKey, Names[I]);
end;

function UninstallRuntimeDir(): string;
begin
  Result := ExpandConstant('{localappdata}\QuillVille\Runtime') + '\' + gUninstallSlot;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ResultCode: Integer;
begin
  if CurUninstallStep = usUninstall then
  begin
    StopRunningApp();
    RemoveStartupEntries();
    gUninstallSlot := GetIniString('runtime', 'slot', RuntimeMajor(),
                                   ExpandConstant('{app}\quill-app-version.ini'));
    if gUninstallSlot = '' then
      gUninstallSlot := RuntimeMajor();
  end;
  if CurUninstallStep = usPostUninstall then
  begin
    if gUninstallSlot = '' then
      gUninstallSlot := RuntimeMajor();
    // Accept only slots this installer can write. Leave an unfamiliar or
    // damaged entry alone before constructing a path or invoking a runtime.
    if (gUninstallSlot <> RuntimeMajor()) and
       (gUninstallSlot <> RuntimeMajor() + '-beta') and
       (gUninstallSlot <> RuntimeMajor() + '-dev') then
      exit;
    if FileExists(UninstallRuntimeDir() + '\QuillVilleRuntime.exe') then
    begin
      if Exec(UninstallRuntimeDir() + '\QuillVilleRuntime.exe',
              '-m quill.core.runtime_cli unregister {#AppRefId} ' + gUninstallSlot,
              '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
      begin
        if ResultCode = 10 then
          DelTree(UninstallRuntimeDir(), True, True, True);
      end;
    end;
  end;
end;
