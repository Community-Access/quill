# Changelog -- QuillVille

All notable changes to QuillVille are recorded here. The fuller version lives
in `docs/CHANGELOG.md` (and its HTML and EPUB twins) and ships with the app.

## 1.2.0

- **Help always opens the guide.** If you installed without the documentation, the
  same page opens on the website.
- **Built on wxPython 4.4.0 (wxWidgets 3.4.0).** QuillVille moves up from wxPython
  4.3.2, the toolkit that draws its windows, menus and lists. Nothing you use
  has moved and your settings carry over.
- **Closing QuillVille while one of its windows is waiting for an answer now
  closes all of it.** Before, closing it from the taskbar, or when an update or
  Windows asked it to close, could leave it running with no window.
- **Messages no longer hold a JAWS braille display.** A message shows for the
  flash time set in JAWS, then the line you were reading comes back by itself.
- **Installers run quietly, and QuillVille says what each one is doing.**
  Install, Update and Repair run the app's installer with no setup pages to
  answer. The download window's line carries on after the download:
  "Preparing to install", "Closing programs that use the files being
  replaced", "Installing the shared runtime", "Installing QUILL Scan: 60
  percent", "Finishing", then the result. Each new step is spoken at most
  every thirty seconds while QuillVille's main window is in front.
- **A first install gives you a desktop icon and leaves out the
  documentation.** An update keeps the choices you made before.
- **A failure says why, and where the log is.** For example "QUILL Cast 2.1.0
  could not be updated: a file it needed to replace was in use. Close QUILL
  Cast and try again. The setup's log is ...". A setup that stops at an error
  puts back what it had changed, and is no longer described as cancelled.
- **Cancel only while it is safe.** Cancel stops downloads. Once every
  download is in, the button says Close: it closes the window and leaves the
  installer running.
- **Options > Show Each Installer's Full Setup Window (Ctrl+Shift+J)**, off to
  begin with, shows each installer's own pages instead, brought to the front.
  The other QUILL apps follow it when they update themselves.
- **Install and restart now has a window of its own.** When QuillVille, or any
  QUILL app on the shared runtime, updates itself, a small window titled
  "Updating" follows the update after the app closes, offers Cancel while
  nothing has been changed yet, and closes with Close or Escape without
  stopping the update. The app opens again and says "Updated to" its new
  version.

## 1.1.1

Build 2 (2026-12-28).

- **Installs and updates are much faster.** QuillVille now lays down about 2,400
  files instead of about 8,500 when you install it, and about 2,200 instead of
  about 11,400 as a portable copy. Installing it, or unzipping a new portable
  copy, over an older one now also removes the files the older version left
  behind. Your settings are not touched.

Build 1 (2026-12-27). Restore Family Settings reads the new family backups.
The QUILL apps now write a fuller backup (format 2): abbreviations, personal
dictionaries, macros, snippets, sound schemes, Quillin settings, blogs and
publishing accounts without their passwords, and much more of what Radio,
Cast, Player, Weather and Scan keep. QuillVille 1.1.0 could restore only part
of one; 1.1.1 restores all of it, and its own Back Up Family Settings writes
the same fuller backup. Back Up and Restore name the accounts to sign in to
again on the new computer, and Back Up names any large folder it leaves out,
with where it is and its size, also listed in "What is in this backup.txt"
inside the zip. Older backups still restore. When a backup holds the settings
every app shares, Restore waits until every QUILL app is closed. Help > What's
New always opens. Details are in `docs/CHANGELOG.md`.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

## 1.1.0

Build 1 (2026-12-26). The arrows always land on an app: in the app list, on
the What's New page and on the Notifications page the row you move to is
selected and focused, so the screen reader no longer says "not selected", and
a check for updates keeps you on the row you were reading. View > Refresh (F5)
names any app the family has added since you last looked, with what it does;
a background check stays quiet. Each notification reads its title first, then
its date ("26 December 2026"). Notifications you have read can be cleared
(Delete or Ctrl+D, Clear All Read on Ctrl+Shift+D), shown again
(Ctrl+Shift+V) and restored (Ctrl+Shift+Z); clearing reaches Family News in
every app. Release and update notes read as plain text. Install, Update and
Repair open a download window that says in words what is happening, with
Cancel. Details are in `docs/CHANGELOG.md`.

## 1.0.0 - 2026-12-24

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
