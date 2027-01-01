# QUILL Transcribe

Say it, and it is typed into the program you are using: an email in Outlook, a
form in your browser, a note in Notepad, a document in Word. QUILL Transcribe is
a free dictation app for Windows from Community Access, made for people who use
a screen reader.

- It waits in the system tray until you press its key, Alt+Shift+Backslash.
- The speech models it comes with run on your own computer.
- It types only into the field you started in. If you move away, it pauses and
  keeps your words until you say where they go.
- It also turns recordings into text, and can tell you who is speaking.

Version 1.0.0 has not been released yet. It will be the first public release, and
it will be on the [QUILL download page](https://www.quillforall.org) then.

- [User guide](docs/userguide.md)
- [What's new](docs/whats-new-1.0.0.md)
- [Release notes](docs/release-notes-1.0.md)
- [Tutorials](docs/tutorials.md)
- [Key card](docs/key-card.md)
- [Changelog](docs/CHANGELOG.md)

## Downloads

- `QUILL-Transcribe-Setup-Shared-1.0.0.exe` -- the installer (recommended).
  Installs the shared QuillVille runtime if it is absent, then the app with its
  speech models. For the current user only; no administrator rights needed.
- `QUILL-Transcribe-Portable-1.0.0.zip` -- unpack anywhere; settings stay in its
  own `data` folder next to the app.

Neither download fetches anything on first use. Both include the built-in
Moonshine (the default) and Whisper speech models, Whisper's multilingual model
for Spanish, and the engine that runs them. Larger models, from 141 MB to
1.6 GB, download only when you ask, from Model > Model Library (Ctrl+L). OpenAI
and twelve speech
providers can be used with your own account, after a question whose default
is No. The user guide's "Models" chapter explains how to choose.

## This folder

The app itself lives in the shared `quill` package (`quill/apps/transcribe*.py`,
with its speech code in `quill/core/windows_dictation/`). This folder carries
only the launcher, the installer, the icon and these documents.

Build both downloads with `scripts\build_release.ps1`.
