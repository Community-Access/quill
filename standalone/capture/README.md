# QUILL Capture

QUILL Capture records your microphone, your programs, your screen reader and your
screen to your own computer. It is a small recorder for tutorials, demos and
voice notes, and it can broadcast live to Icecast and SHOUTcast servers. You do
not need QUILL Studio, an account or the internet to record.

Version 1.0.0 is not released yet.

## What Capture can do

- **Record** sound, video or both. Choose each program and screen reader by name,
  a display or the full desktop, a microphone and a camera.
- **Mix each source** with its own level, stereo position, track and effects, and
  hear the mix on headphones first.
- **Rehearse** with a five-second test you can play and throw away.
- **Watch the recording for you**: it says when the microphone goes silent or the
  picture goes black, and marks a moment when you ask.
- **Save** as WAV, FLAC, MP3, M4A, Opus, Ogg Vorbis or MP4, as one mix or separate
  tracks.
- **Check the last recording** on your own computer.
- **Broadcast live** to one server or several, and keep a copy.

Nothing leaves the computer unless you go live or ask an AI. Capture shows you
what an AI question will send, and waits for your answer.

## Make a first recording

1. Open Capture and choose **Yes** to **Guided Setup**. It is also on the **Help**
   menu.
2. Choose what to record, your sources and your microphone.
3. Make the five-second test and play it back.
4. Choose **Record** (Alt+D).
5. Choose **Stop and save** (Alt+T).
6. Press **Ctrl+Shift+S** to save it as a file of your own.

The [user guide](docs/userguide.md) explains each step.

## Run from source on Windows

From a QUILL checkout, run `run-quill-capture.bat` at the repository root, or
open `standalone\capture\run-quill-capture.bat` in File Explorer. Either works
from any folder. This runs the checkout, not an installed or portable copy.

The launcher looks for Python in this order: `QUILL_PYTHON`, an active virtual
environment or Conda environment, the repository's virtual environment, then
PATH. If it cannot find a Python with wxPython, create an environment from the
repository root:

```bat
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[ui,dev]"
```

- `run-quill-capture.bat --print-python` says which Python it chose, without
  opening a window.
- `run-quill-capture.bat --check` looks for FFmpeg and ffprobe, without opening a
  window. Put both on PATH, or in `tools\ffmpeg` under the `QUILL_APP_ROOT` you
  set.

The launcher installs and downloads nothing. Settings and recordings go in
`%USERPROFILE%\quill-capture-dev-data`, apart from an installed or portable copy.
A `QUILL_DATA_DIR` you set under your user profile is used instead.

## Documentation

- [User guide](docs/userguide.md)
- [Keyboard reference](docs/keyboard-reference.md)
- [What's new](docs/whats-new-1.0.0.md)
- [Release notes](docs/release-notes.md)
- [Changelog](CHANGELOG.md)
- [Announcement draft](docs/announcement-draft.md), not published
- [Product requirements](docs/PRD.md)
- [Windows verification](docs/windows-verification.md)

## Window recording (experimental)

Recording one window, an app's windows or two windows side by side is off to
begin with. Turn it on in **File > Preferences**, **Experimental**, **Offer
recording one window or an app's windows**. It is stored as `window_recording` in
`capture-recording.json`, and needs the `windows-capture` 2.0.1 package.

If a window cannot give its own picture, the check stops. Capture never records
the desktop in its place. The automated tests use synthetic windows, so use
windows that hold nothing private when you test. See the
[user guide](docs/userguide.md#single-window-app-window-and-two-window-recording)
for what it promises and what Windows limits, and
[Windows verification](docs/windows-verification.md) for the open checks.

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
