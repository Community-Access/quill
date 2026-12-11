# QUILL Capture (development)

A small, local recorder for QUILL. Its source launcher does not start or
require QUILL Studio. Both use the same recording, sound capture, and file
finalization code.

## Run from source on Windows

From a QUILL checkout, run `run-quill-capture.bat` at the repository root
or open `standalone\capture\run-quill-capture.bat` in File Explorer. Either
entry point works when your current directory is somewhere else. This runs
the checkout, not an installed app or a portable binary.

The launcher uses the family's Python search: `QUILL_PYTHON` if set and
usable, then an active virtual environment or Conda environment, the repo
virtual environment, and candidates on PATH. If the launcher cannot find
Python with wxPython, create a local development environment from the repo
root:

```bat
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[ui,dev]"
```

Run `run-quill-capture.bat --print-python` to see the chosen interpreter
without opening a window. Run `run-quill-capture.bat --check` to check
FFmpeg and ffprobe using Capture's regular discovery, also without opening
a window. Provide both tools on PATH or in `tools\ffmpeg` under the
reviewed `QUILL_APP_ROOT` you set. The batch file does not install packages
or download tools. Its source-test settings and default recording folders
are under `%USERPROFILE%\quill-capture-dev-data`, separate from an installed
or portable copy. An explicitly set `QUILL_DATA_DIR` under your user profile
takes precedence.


1. Choose Audio only, Video only, or Video and audio.
2. For video, choose a display or the full desktop. Either can include private
   windows and notifications if they appear onscreen. Single-window and
   app-group recording are developer experiments, hidden unless turned on as
   described below. Capture never substitutes desktop capture for them.
3. For audio, select a microphone, one listed application's audio, or a
   listed screen-reader audio session. Microphone, app audio, and reader audio
   are optional and off on first launch. The microphone can still pick up
   sound from speakers. If an app doesn't appear, play a sound in it first
   and refresh. The capture stops following a process when that instance ends.
4. Press Check and read Recording details. Run Five-second rehearsal to get
   an actual local file before the full recording, then Play last file. Use
   Discard last rehearsal to delete that test and its diagnostics only.
   Nothing is silently deleted when Capture closes.
5. Press Record. Use Hide screen to replace the picture with black frames.
   Mute microphone is separate. The black frame switch starts a new media
   segment; continuity and its exact transition timing require Windows
   verification. If the display changed, Capture will not restore the picture.
6. Press Stop and save, then use Play last file. Recordings and rehearsals
   default to separate local folders under the QUILL data folder.

The optional preset remembers mode, microphone choice and destination.
Display and process audio are always picked again; no recording starts
automatically. Press F1 while on a control for its help.

## Known limits

The isolated-window and app-group modes are developer-only experiments.
Global shortcuts are configurable. Native Windows package startup, shortcut delivery
while another app has focus, and hands-on screen-reader testing are still open.
No cloud upload. Live broadcasting goes only to the Icecast or SHOUTcast
servers you enter, only when you choose Go live. AI is used only when you ask,
from the AI menu, after you approve what is sent; see the user guide.

## Help and documentation

Open **Help > User Guide**, **Keyboard Reference**, or **Release Notes**.
They are also in **Command Palette** (Ctrl+Shift+P). Ctrl+F1 opens the
user guide; F1 opens help for the focused control. **Help > Check for
Updates** explains why the source preview is not updated as an installed app.
**Recording > Check last recording** (Ctrl+Shift+F5) confirms what the last
saved file holds, on this computer.

- [User guide](docs/userguide.md)
- [Keyboard reference](docs/keyboard-reference.md)
- [Release notes](docs/release-notes.md)
- [Changelog](CHANGELOG.md)
- [Announcement draft](docs/announcement-draft.md) (not published)
- [Product requirements](docs/PRD.md)
- [Windows verification](docs/windows-verification.md)


## Developer-only isolated-window experiment

The normal source launcher keeps window recording hidden until native
verification. On a disposable Windows x64 developer machine with a reviewed
`windows-capture` 2.0.1 installation, set `QUILL_CAPTURE_TEST_WINDOW=1`
before launching to expose the experimental single-window, app-group, and two-window choices. It remains off by default in packaged builds. Keep the screen recording test limited to synthetic
or disposable windows. If the optional provider is missing or the selected
window can't supply isolated frames, the check stops. No desktop crop is tried.

The automated tests validate approved identities and the frame-to-file path
using synthetic input, not the Windows provider or assistive technology.

For an app group, review the listed windows in Recording details. Focus a
reviewed window to record its isolated picture. Unrelated foreground windows
produce black video, not an image from another app. With new windows off,
only the originally reviewed identities are allowed. Turning it on lets
the reviewed process instances add new windows; a new process needs a fresh
review. A failing source is stopped rather than switched to a display.

For the side-by-side mode, choose two exact windows and review the left/right
order in Recording details. A lost window leaves its own black slot; background
windows and new windows are not substituted. Hide screen hides both slots.

A Linux synthetic video test verified the encoded file contains the two
approved test colors and black between them, and that no feed opened for
the unrelated window. This does not prove that actual applications or dialogs
are isolated on Windows, or that the app's UI is accessible in JAWS, NVDA, and
Narrator. Those are release gates.

## Build the Windows installer and portable ZIP

On Windows x64, install native x64 Python 3.13 and Inno Setup 7 (Inno Setup 6
is not supported). From the repository root in PowerShell:

```powershell
./standalone/capture/scripts/build_release.ps1 -Iscc '<path to Inno Setup 7>\ISCC.exe'
```

Capture has no published release yet, so a tester build that should not look
up published versions (for example, offline) adds `-SkipPublishedCheck`. Add
`-Sign` only for a signed build, with a current `az login`.

The script creates a fresh build environment, stages QUILL's pinned FFmpeg and
its notices, and writes both packages to `standalone/capture/dist`:

- `QuillCapture-Setup-<version>-x64os.exe`: per-user installer, no elevation.
  Open **QUILL Capture** from Start. Its profile is under
  `%APPDATA%\QUILL Capture`.
- `QuillCapture-Portable-<version>-amd64.zip`: extract the entire ZIP into a
  writable folder. Run `QuillCapture.exe` from the extracted `QuillCapture`
  folder. Keep `capture-portable.flag` beside the executable. Settings,
  scratch files and recordings saved to the default location stay in the
  neighboring `data` folder. Removing only `data` starts fresh and keeps the
  portable edition portable. Back up your recordings before resetting.
  Windows and other applications may still keep their own system history.

Windows does not need another QUILL app installed. Both editions include
the guide and keyboard reference. Development packages are unsigned by
default. `-Sign` uses QUILL's existing signing configuration on an authorized
build machine; it does not publish an update or create a signed feed.
The **QUILL Capture package** workflow builds unsigned test artifacts and
smoke-tests native startup, portable isolation and uninstall. A passing smoke
test is not a real recording or screen-reader test.
