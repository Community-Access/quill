# Changelog -- QuillVille

All notable changes to QuillVille are recorded here. The fuller version lives
in `docs/CHANGELOG.md` (and its HTML and EPUB twins) and ships with the app.

## 1.0.0 - unreleased

Build 3 (2026-12-25) installs Perspective Meetings, and any app released from
its own repository, as a portable copy: its libraries may now carry their
makers' signatures or none, while a broken signature is still refused and its
program must still be signed by the family. When the portable copy cannot be
installed and the app has an installer, QuillVille asks whether to use the
installer instead. Get Help from Support always puts the address, subject and
message on the clipboard before it opens your mail program, and has a new Copy
Message and Address button. A computer missing one of the signing
certificates now lets Windows fetch it and checks again. The release checks now use the same signature rule
as QuillVille's installs. Details are in `docs/CHANGELOG.md`.

Build 2 (2026-12-24) fixes installing an app from QuillVille: an installer
that brings a newer QuillVille Runtime now finishes, and QuillVille opens again
when it is done and says what was installed; installers run one at a time; an
app QuillVille opens stays open when QuillVille closes; and Install works
straight after QuillVille starts, instead of waiting for F5. Details are in
`docs/CHANGELOG.md`.

Build 1, the first release, so everything is new in it:

- Help > Find a Setting or Command on Ctrl+Shift+P, the key that opens the
  Command Palette in every QUILL app (it was Ctrl+Alt+Shift+S until
  2026-12-14).
- One list of every QUILL app, from a signed catalogue the family publishes,
  with each app's status and its installed and available versions.
- Open, Install, Update, Update All, Repair and Uninstall, What's New and the
  user guide for any app.
- A search box that finds the app for a task you describe.
- Back Up Family Settings, Restore Family Settings and Check the Family.
