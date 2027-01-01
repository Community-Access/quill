# QUILL Studio

Make audiobooks, record what you show on screen, and broadcast live, all from the keyboard and with your screen reader in mind. QUILL Studio is a free Windows app from the QUILL project. It used to be called QUILL Audio Studio.

## What it does

- **Narrate documents.** Turn Word, Markdown, HTML or text files into speech, or into one audiobook with chapters. The voices can run on your own computer.
- **Build a book from recordings.** Each file in a folder becomes a chapter.
- **Edit a book by ear.** Move, split, merge and name chapters, edit the tags, and check the loudness against the ACX audiobook limits.
- **Record a demonstration.** Record your screen, your camera, or sound alone. You choose every sound that goes in, and your screen reader stays out unless you add it.
- **Broadcast live** to your own Icecast or SHOUTcast server.
- **Mix the sound you hear.** Send each program to the sound card you want.
- **Caption and convert.** Make captions on your own computer, and change audio from one format to another.
- **Describe pictures.** Take screenshots, and describe a picture or a whole folder with the AI you choose.
- **Publish** as a podcast feed, over SFTP, or through Auphonic.

Studio shares its voices and settings with QUILL, Quill Radio and QUILL Cast.

## Install

QUILL Studio 2.0.0 has **not been released yet**, so there is nothing to download today. When it is released, it will be on the [QUILL download page](https://www.quillforall.org). There will be two downloads:

- **`QUILL-Audio-Studio-Setup-Shared-<version>.exe`** -- the installer. It adds a Start Menu entry and an uninstaller, and installs the QuillVille Runtime that every QuillVille app shares, if you do not have it. Your settings are kept in your Windows profile, in `%APPDATA%\Quill`.
- **`QUILL-Audio-Studio-Portable-Lean-<version>.zip`** -- extract anywhere (a USB stick included) and run `QuillAudioStudio\QuillAudioStudio.exe`. It needs no installation and no internet. Your settings stay inside the app folder, so they travel with it.

FFmpeg comes with both. Larger voices and speech models are downloaded only when you ask for them.

Once Studio is installed, **Help > Check for Updates...** (Ctrl+Alt+U) finds the right download for your copy and can install it and restart Studio for you.

### If Windows SmartScreen warns you

Windows may warn the first time you run the installer or the portable app. Choose **More info**, then **Run anyway**.

## How it is built

The app itself is in the [quill](https://github.com/Community-Access/quill) package (`quill.apps.studio`) and uses the same audio code as QUILL. This folder holds the launcher, the installer and Studio's own documentation. The executable, package and download names still say "Audio Studio", so that older copies can update.

## Run from source

```powershell
pip install ".[ui]"
python -m quill.apps.studio
# or, for quick dev testing against a local QUILL checkout:
.\run-quill-studio.bat
```

## Build a release

```powershell
# One command, both artifacts (staged portable folder -> portable zip + installer).
# Needs: the quill package in the Python env, Inno Setup 6.3+ and an ffmpeg.exe to
# bundle. No GitHub token is embedded: feedback goes by email to
# support@community-access.org (2026-09-26).
.\scripts\build_release.ps1 -FfmpegDir C:\path\to\ffmpeg\bin
```

The portable bundle is a genuine, unmodified CPython embeddable runtime with a small native launcher -- not a PyInstaller onedir, and not a renamed `pythonw.exe`, the pattern antivirus tools used to flag. One staged folder feeds both the portable zip and the installer. It pulls the entire `quill` package -- code and data -- and excludes the heavy speech/science stacks, which are fetched on demand.

## Documentation

- [User Guide](docs/userguide.md)
- [What's New in 2.0.0](docs/whats-new-2.0.0.md)
- [Key Card](docs/key-card.md) -- the keys used most, on one page
- [Release Notes 2.0](docs/release-notes-2.0.md) -- the current build
- [Release Notes 1.0](docs/release-notes-1.0.md) -- the first release
- [Changelog](CHANGELOG.md)
- [Product Requirements](docs/prd.md)

## License

MIT, same as QUILL. See [LICENSE](LICENSE).
