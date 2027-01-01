# QuillBeacon

QuillBeacon saves your bookmarks, and your place inside them: a heading on a web
page, a moment in a podcast, a radio station, a file or a folder. It is a free
Windows app from Community Access, made for screen readers and the keyboard.

- Save a place with Ctrl+N, and say why in a note.
- Find it again by any word you remember, or by when you saved it.
- Group bookmarks into collections, smart collections and trails.
- Listen to podcasts and save the exact second you want to return to.
- Sync between your own computers, encrypted with your passphrase.
- Your library stays on your computer unless you turn sync on.

Version 0.1.0 is the first release and has not been published yet. When it is, get
it from the [QUILL download page](https://www.quillforall.org).

- [User guide](docs/userguide.md)
- [Sync guide](docs/USER-GUIDE-QuillSync.md)
- [What's new](docs/whats-new-0.1.0.md)
- [Release notes](docs/release-notes-0.1.md)
- [Changelog](docs/CHANGELOG.md)

For help, write to **support@community-access.org**.

## Run from source

Requires Python 3.13+ and wxPython.

```
pip install wxPython
run-quill-beacon.bat        # Windows
python launcher.py         # any platform
```

The local store lives under the platform app-data directory
(`%APPDATA%\QuillBeacon` on Windows), or next to the exe in portable mode.

## Where the code lives

The app is in `quill/apps/beacon` in the QUILL repository, and its tests are in
`tests/unit/apps/beacon`. This folder holds the launcher, installer, browser
extensions, sync server and documents. The
[product requirements](docs/PRD.md) are in `docs`.

## License

MIT.
