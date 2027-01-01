# QuillVille

The front door to every QUILL app. QuillVille is an accessible,
screen-reader-first window from Community Access that lists the whole QUILL
family, says which apps are on this computer, which are running and which have
an update, and installs, opens, updates, repairs or removes any of them. Type
what you want to do, such as "listen to the radio" or "read a scanned letter",
and it finds the app that does it.

This is version 1.2.0. See `docs/userguide.md`, `docs/release-notes-1.1.md`
(which covers 1.1 and 1.2) and `docs/CHANGELOG.md`; the full product
requirements are in
`docs/Product Requirement Documents and Specifications/quillville-hub.md`.

## Downloads

- `Quill-QuillVille-Setup-1.2.0.exe` -- the installer (recommended). Installs
  the shared QuillVille runtime if it is absent, then the app. For the current
  user only; no administrator rights needed.
- `Quill-QuillVille-Portable-1.2.0.zip` -- unpack anywhere; settings stay in
  its own `data` folder next to the app, and the apps it installs are unpacked
  beside it.

## This folder

The app itself lives in the shared `quill` package (`quill/apps/quillville*.py`,
with its wx-free half in `quill/core/quillville/`). This folder carries only the
launcher, the installer, the icon and these documents.

Build both downloads with `scripts\build_release.ps1`.
