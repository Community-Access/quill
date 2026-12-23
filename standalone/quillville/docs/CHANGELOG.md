# QuillVille Changelog

All notable changes to QuillVille are recorded here, newest first. The release
notes (`release-notes-1.0.md`) tell the same story as a narrative; this file is
the itemized list.

## 1.0.0 - unreleased

Build 1. QuillVille 1.0.0 is the first release, so everything here is new in
it.

### Its own signed update list, and installers Windows has checked (2026-12-23)

- **Help > Check for Updates** reads QuillVille's own signed list of versions
  from the family's website, as the other apps do, and Help > Release Channel
  chooses Stable or Beta for QuillVille itself.
- **Before it runs an installer**, QuillVille asks Windows who signed it. A
  download that is not signed by the family is deleted and nothing runs:
  "QUILL Scan was not installed: the download could not be verified. Nothing
  on your computer was changed." An unsigned Beta still runs on its published
  checksum, because Beta builds are never signed.

### Check for Updates reads QuillVille's own releases (2026-12-22)

- **Help > Check for Updates** read the QUILL editor's releases, so QuillVille
  could be offered QUILL's installer. It now reads only QuillVille's own
  downloads.

### The Command Palette key (2026-12-14)

- **Help > Find a Setting or Command** opens on Ctrl+Shift+P, the key that
  opens the Command Palette in every QUILL app. It was Ctrl+Alt+Shift+S.

### The app list

- One list of every QUILL app, read from a signed catalogue the family
  publishes, with the one it last verified and the one built into it as
  fallbacks, so it works offline and a new app needs no new QuillVille.
- Each app's status (Not installed, Installed, Update available, Running,
  Working, Needs a newer QuillVille) and its installed and available
  versions, read from this computer and the published releases.
- A search box that finds the app for a task you describe, offline and
  without AI.

### Actions

- Open, Install, Update, Update All, Repair and Uninstall, with progress in
  the row and the status bar and one sentence when each finishes.
- What's New for the selected app, and its user guide in the browser.
- Start QuillVille with Windows, in the notification area, where it checks
  for updates in the background (every twelve hours, while Check for Updates
  Automatically is on) and can install them for apps that are not running.

### Family tools

- Back Up Family Settings and Restore Family Settings.
- Check the Family, a copyable report for support.
- Open the Data Folder.

### Installing

- An installer for the current user, on the shared QuillVille Runtime, and a
  portable zip that installs the portable copy of each app beside itself.
