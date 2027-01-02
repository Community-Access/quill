# QuillVille Changelog

All notable changes to QuillVille are recorded here, newest first. The release
notes (`release-notes-1.2.md`, `release-notes-1.1.md` and `release-notes-1.0.md`)
tell the same story as a narrative; this file is the itemized list.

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

### Build 2 (2026-12-28)

- **Installs and updates are much faster.** QuillVille now lays down about 2,400
  files instead of about 8,500 when you install it, and about 2,200 instead of
  about 11,400 as a portable copy. Installing it, or unzipping a new portable
  copy, over an older one now also removes the files the older version left
  behind. Your settings are not touched.

### Build 1 (2026-12-27)

- **Restore Family Settings reads the new family backups.** Every QUILL app
  that backs up the family's settings now writes a fuller backup (format 2):
  abbreviations, personal dictionaries, macros, snippets, sound schemes,
  Quillin settings, blogs and publishing accounts without their passwords,
  and much more of what Quill Radio, QUILL Cast, QUILL Player, Quill Weather
  and QUILL Scan keep, including QUILL Lite's own folder. QuillVille 1.1.0
  carries the older copy of the backup engine and would have restored only
  part of such a backup. 1.1.1 restores all of it. Backups made before this
  change still restore.
- **Back Up Family Settings (Ctrl+Shift+B) writes the same fuller backup.**
- **Sign in again, by name.** The backup message, the restore question and
  "What is in this backup.txt" inside the zip name the accounts to sign in to
  again on the new computer, for example Mastodon or WordPress, because
  passwords, keys and sign-ins never travel.
- **Large folders are named.** Back Up names anything large it leaves out,
  such as recordings or podcast downloads, with its folder and size, so you
  can copy it by hand.
- **Restore waits for every app to close** when the backup holds the settings
  every QUILL app shares (sounds, quiet hours and speech), because any open
  app would write its own copy back when it closed.
- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.
- **Moving to a new computer** is a new section in the user guide.

## 1.1.0

### Build 1 (2026-12-26)

- **The arrows always land on an app.** Up Arrow to an earlier row made the
  screen reader say "not selected". The What's New and Notifications lists
  were rebuilt on every check with the first row selected but no row focused,
  so the first arrow press only focused that row and Up then moved nothing.
  Every QuillVille list now keeps the row you are on, by identity, focused
  and selected together across a refresh. Quill Beacon's Down Arrow from its
  search box had the same fault and is fixed too.
- **New apps are named on F5.** View > Refresh says "New in QuillVille: QUILL
  Scan." and what the app does, with a short sound, before the rest of the
  refresh sentence; two or more are named together. QuillVille remembers the
  apps it has offered you, so each is announced once. A background check says
  nothing, and the new row's status says New until you select it.
- **Each notification reads its title first, then its date**, said as "26
  December 2026". Family News in the other apps reads the same.
- **Clear notifications you have read.** Clear This Notification (Delete in
  the list, or Ctrl+D), Clear All Read Notifications (Ctrl+Shift+D, which asks
  first above five), Show Cleared Notifications (Ctrl+Shift+V) and Restore
  This Notification (Ctrl+Shift+Z), on the View menu and the list's context
  menu. Cleared messages are kept in the family's shared messages file, so
  they are cleared in Family News in every app and never counted as new.
- **Notes read as plain text** in the What's New box and the update notes.
- **A download window.** Install, Update and Repair open a window titled for
  the download ("Downloading QUILL Scan 1.3.0") with a line that says what is
  happening, a progress bar, and Cancel, which stops the download and deletes
  what had arrived. Several downloads share the window, one line each. Progress
  is spoken only while you are in QuillVille's main window, at each quarter or
  every thirty seconds on a slow line.

## 1.0.0 - 2026-12-24

Builds 1, 2 and 3. QuillVille 1.0.0 is the first release, so everything here is
new in it.

### Build 3: Perspective Meetings installs as a portable copy (2026-12-25)

- **Perspective Meetings installs as a portable copy.** Build 2 said
  "Perspective Meetings was not installed: the download could not be
  verified" when you chose portable copies. Perspective Meetings is built
  outside the QUILL family's own build, and its portable copy carries
  libraries exactly as their makers shipped them: some signed by Microsoft or
  the Python Software Foundation, some not signed at all. For an app released
  from its own repository, QuillVille now accepts a library that is unsigned or
  validly signed by its maker. A damaged or unreadable signature is still
  refused, and the app's own program must still carry the family's signature.
  Apps built by the family are checked as strictly as before.
- **QuillVille offers the installer when a portable copy cannot be had.** If
  the portable copy is refused, or the app publishes none, and the app has an
  installer, QuillVille asks whether to install it with its installer instead.
  No leaves everything as it was.
- **Get Help from Support always copies the message.** Before it opens your
  mail program, it puts the address, the subject and the whole message on your
  clipboard, and says so, because Windows can report that a mail program
  opened when none did. The new **Copy Message and Address** button (Alt+C)
  copies them and opens nothing. The crash report's Copy button does the same.
- **A computer that has not yet fetched a signing certificate can still
  install.** Windows first checks a download's signature from the
  certificates it already has. When one it needs was never fetched, QuillVille
  now lets Windows fetch it and asks again, this time also checking that no
  certificate was revoked; an untrusted or revoked signature is still refused.
  If the check still cannot be completed, the message says to connect to the
  internet, let Windows Update finish and try again.
- **The release checks agree with QuillVille.** The check that lets a release
  reach Stable now uses the same signature rule as QuillVille's installs, so a
  download QuillVille would refuse is never offered on Stable.

### Build 2: installing an app no longer stops halfway (2026-12-24)

- **"Out of window IDs" no longer appears when QuillVille closes.** Each
  right-click menu and tray menu kept its window IDs until QuillVille ended,
  and a rebuilt menu bar kept the old one's. They are given back now.
- **An app's installer that brings a newer QuillVille Runtime now finishes.**
  QuillVille runs on that runtime, so the installer has to close QuillVille to
  replace it. Build 1 started the installer in a way that closed it too, so
  Quill Weather 3.2.0 was left uninstalled. The installer now runs on its own:
  it finishes, QuillVille opens again when it is done and says what was
  installed, and an app the welcome was still waiting to install is installed
  next. An installer that does not replace the runtime leaves QuillVille open,
  as before.
- **Installers run one at a time.** Finish in the welcome installs each
  checked app after the one before it, not all at once.
- **An app QuillVille opens stays open when QuillVille closes.**
- **Install works straight after QuillVille starts.** Opened again within
  twelve hours of its last check, QuillVille said "Could not check for a
  version to install" and dimmed Install until you pressed F5. It now reads
  the published versions at every start while Check for Updates
  Automatically is on, and Install reads them first when it is off.

### Release Notes button, clearer help (2026-12-23)

- **Release Notes** (Alt+R), a new button on the Apps page beside Open and
  User Guide, opens the same window as Update Notes for This App, so the notes
  are one Tab away instead of only on a menu.
- **The Update notes box says why it is empty.** Instead of "No update is
  waiting", it says the app is not on this computer (and that Release Notes
  lists every version), that it is up to date, that the only newer version is
  a Beta test build while the app follows Stable, or that a newer version is
  published but not offered here, with the reason.
- **Install with Installer** is the new name for Install as Installed, on the
  Apps menu and the context menu; the key is still Ctrl+Shift+E.
- **F1 starts with the control you are on**, then says what the window is
  for. This is the same in every QUILL app. On the app list, F1 also reads the
  selected app's four columns and says what Enter will do; the page tabs and
  the What's New and Notifications lists now say what their columns are.

### Emergency Removal (2026-12-23)

- **Tools > Emergency Removal** (Ctrl+Shift+X) explains the QUILL Emergency
  Removal Tool, for when an uninstall does not work or leaves things behind,
  and runs it: QuillVille checks that its copy is signed by the QUILL family,
  starts it in a PowerShell window of its own, and closes, because the tool
  can remove QuillVille too. Read the Guide opens its guide.
- Check the Family and the welcome point to it.

### What an update changes, before you update (2026-12-23)

- **Update notes on the Apps page.** When the selected app has an update, the
  new Update notes box (Alt+E) shows what changed in every version newer than
  yours, newest first, each under a line such as "Version 3.2.0, released 23
  December 2026". A version whose notes were never published says so.
- **Update shows the notes first**, with Update and Cancel, so you can read
  what changes before anything is downloaded.
- **Update Notes for This App** (Ctrl+Shift+N, on the Apps menu) replaces What's
  New for This App and shows the same notes in a window with Copy.
- The notes are the ones published with each app's signed list of versions,
  so what you read is what the family published.
- An app QuillVille does not offer yet no longer reaches the Notifications
  page through a message meant for it, even when it is installed.

### Every message in full, in the app and online (2026-12-23)

- **The whole message, not just its summary.** The box below the Notifications
  list, Family News in every app, and the window a notice opens in show a
  message's title, its date and then all of its text, to read with the arrow
  keys.
- **Every message has its own page** on the QUILL website, with the same text.
  Open in Browser on the Notifications page, Open Details in Family News, and
  the new **Read Online** in a notice's window all open it, and are always
  there.
- **More Information**, when a message points somewhere else as well, such as
  an app's page or a download. A message without such a link has no button.
- **Tips**: a new kind of message, marked "Tip". It is listed like news, but
  never counted as new and never shown to you unasked.
- A notice's **Close** button now closes its window, as Escape always did.

### Notifications, a status bar, and focus where you expect it (2026-12-23)

- **Focus lands on the app list** every time the window opens: at start, when
  the welcome closes, and back from the notification area. The welcome's first
  page starts in its read-only box.
- **A status bar** like the other apps': F6 moves into it, Left and Right move
  between its cells -- the selected app and its state, a download in progress,
  the updates ready, the apps installed, the new messages and when the list was
  last checked -- and Enter does each cell's job. View > Read Status Bar
  (Shift+F6) says it all at once; View > Status Bar (Alt+Shift+B) hides it.
- **The News page is now Notifications**, and its tab says how many messages
  are new: "Notifications (2 new)". Help > Notifications and Help > Family
  News open it. Only messages written for QuillVille are shown there, so
  nothing from before QuillVille appears.
- **What's New lists only the apps QuillVille offers**, from the version each
  was first offered at, so older releases never appear as news.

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
