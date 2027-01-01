# QuillVille User Guide

QuillVille is the front door to every QUILL app. It is one window that lists
the whole family -- QUILL, QUILL Lite, Quill Radio, QUILL Cast, Quill Weather,
QUILL Transcribe and the rest -- and tells you, for each one, whether it is on
this computer, whether it is running, and whether a newer version is out. From
the same window you can find an app by saying what you want to do, install it,
open it, update it, repair it or remove it, and read what changed.

This guide covers version 1.2.0. Help > About QuillVille (**Ctrl+Alt+I**) shows
the exact build you have.

## What it promises

- **A new app appears without a new QuillVille.** The list of apps is
  published by the family and checked by QuillVille. When the family gains an
  app, it shows up in your list the next time QuillVille checks, with its name,
  what it does, and a working Install.
- **Nothing it shows is a guess.** "Installed", "Running" and "Update
  available" are read from this computer and from the published release. When
  QuillVille cannot tell, it says so.
- **It only runs what the family published.** QuillVille ignores an app list
  that is not signed by the family. It downloads only release files from the
  family's own repository, checks each one before running it, runs an
  installer only when Windows confirms the family signed it, and opens only
  programs it found inside the folder the app's own installer chose.
- **It works offline.** Without a connection it still lists every app, still
  opens the ones you have, and says plainly that it could not check for
  updates.
- **It is quiet.** It tells you what your screen reader cannot know -- an
  install finished, two updates are ready -- and nothing your screen reader
  already says.

## The welcome

If you install QuillVille with its installer, Setup offers **Create a desktop
icon**; it starts unchecked, and an update keeps whatever you chose last time.
The last page has **Launch QuillVille now**, already checked, so QuillVille
opens when you choose **Finish**.

The first time QuillVille opens, a short welcome comes up before the list.
It has four pages, and the window's title names the page you are on, for
example "Installed or Portable? (2 of 4)". Each page starts on its first
control. **Next** (Alt+N) moves on, **Back** (Alt+B) goes back, and on the last
page **Finish** (Alt+F) takes your answers. **Skip**, or Escape, closes the
welcome at any point and changes nothing; it is not shown again by itself.
Help > Welcome Again (**Ctrl+Shift+F3**) brings it back whenever you like.

1. **What QuillVille is**, in one paragraph.
2. **Installed or Portable?** Installed (recommended) puts apps in Program
   Files, in Start and in Add or Remove Programs, and lets them update
   themselves. Portable puts apps in a folder you choose, for example on a USB
   stick, and writes nothing to Windows. The answer already chosen matches how
   QuillVille itself was started, so a portable QuillVille starts on Portable.
   With Portable, **Folder for portable apps** (Alt+D) says where they go, and
   **Browse** (Alt+O) chooses it.
3. **Updates.** Whether to install updates automatically or ask you first, and
   the release channel new apps start on: Stable, or Beta for people who want
   to test.
4. **Your First Apps.** Up to four things you might want to do first, such as
   "Listen to the radio: Quill Radio", each a checkbox naming the app that does
   it. Apps already on this computer are left out. Finish installs every app
   you checked, with the choices you made; Finish with nothing checked just
   opens the list.

Every answer can be changed later on the Options menu: Install Updates
Automatically, Install New Apps as Portable and Put New Apps on Beta. One app
can still be installed the other way, with Install with Installer or Install as
Portable.

## The window

The window has a menu bar (File, View, Apps, Tools, Options and Help), three
pages -- Apps, What's New and Notifications -- and a status bar. Control+Tab
moves between the pages, and so do View > Apps Page (**Alt+1**), View >
What's New Page (**Alt+2**) and View > Notifications Page (**Alt+3**).

Whenever the window opens -- when QuillVille starts, when the welcome closes,
and when you bring it back from the notification area -- focus is on the app
list on the Apps page.

QuillVille lists every app in the family except itself: it keeps itself up to
date from Help > Check for Updates, as every QUILL app does.

### Which apps are listed

QuillVille lists an app only when it is really ready for you: it has a signed
download you can get, its version is on the family's signed update list, it
has a What's New page, a user guide and a key card, and someone has checked
every part of it with a screen reader. Nobody switches an app on by hand; the
family's list is rebuilt from those facts and signed every time the website
is published, so a new app appears in your list the next time QuillVille
checks, without a new QuillVille. An app still being built is not listed at
all, so there are no "coming soon" rows and no downloads that fail.

QuillVille offers six apps today: **Perspective Meetings**, **QUILL Cast**,
**QUILL Player**, **QUILL Scan**, **Quill Radio** and **Quill Weather**. Each app
is tested in QuillVille before it is offered here, and the others join as they
are ready.

An app that is not offered yet does not appear anywhere in QuillVille: not in
the list, in a search, in the status bar, on the What's New page or on the
Notifications page, even when it is installed on your computer. It is still
released, and it still updates itself from its own Help > Check for Updates.

If an app stops being ready -- for example its download is taken down --
QuillVille notices on its next check. An app you do not have leaves the list
until it is back. An app you have stays installed and keeps working, and its
description says why no update is offered, for example "Updates for Quill
Radio are not offered right now: its download is not available. Nothing on
your computer was changed." When you press Refresh, QuillVille says that
sentence once at the end; a background check says nothing.

### Apps released from their own repository

A few apps QuillVille offers are written and released outside the QUILL
family's own repository. The first is **Perspective Meetings**, which keeps
your meeting links, calendar and reminders in one keyboard-friendly place. Its
code and downloads live in its own GitHub repository,
Community-Access/perspective-meetings-windows, and QuillVille treats it like
every other app: it is listed only when all of its signs are real, its
download is checked against the family's signed update list before anything
runs, and Install, Update, Uninstall, Open Its Folder and Copy Its Download
Link all work as they do for a family app.

Three things differ. Release Channel says the app has no release channels yet,
because it publishes only one kind of release. QuillVille is where you
update it: its own Check for Updates is not yet connected to the family's
signed list, and QuillVille never changes its files while it is running. And
its portable copy may carry libraries exactly as their makers shipped them,
signed by their makers or not signed at all; QuillVille accepts those, still
refuses any damaged signature, and still requires the app's own program to
carry the family's signature.

### The Apps page

The Apps page is where QuillVille opens, with the app list focused. From top
to bottom:

1. **What do you want to do?** A search box. Type a few words, such as "record
   a podcast" or "read a scanned letter", and the list is narrowed to the apps
   that do it, best match first. The best match is selected, the description
   says why it was chosen, and once you stop typing QuillVille says it too, for
   example "Best match: QUILL Studio: record a podcast". Typing part of an
   app's name works too. Enter moves to the list; Escape clears the box.
   Tools > Find the Right App (**Ctrl+F**) comes back here from anywhere.
2. **The app list.** One row per app, with four columns: Name, Status,
   Installed (the version on this computer, or No) and Available (the newest
   published version, None published, or Not checked when QuillVille could not
   read the releases). Enter opens the selected app, Delete uninstalls it after
   asking, and the Applications key (or Shift+F10) lists everything you can do
   with it.
3. **The description** of the selected app: its status in one sentence, what
   it is for, and, after a search, why it was chosen. Read it with the arrow
   keys.
4. **The update notes** of the selected app, when it has an update: what
   changed in every version newer than the one on this computer, newest first.
   Each version starts with a line such as "Version 3.2.0, released 23
   December 2026"; a version whose notes were never published says "No notes
   were published for this version." Alt+E moves here. When there is no
   update, the box says why in one line: the app is not on this computer (Release
   Notes then lists every version), it is up to date, the only newer version is
   a Beta test build and the app follows Stable, or a newer version is published
   but is not offered here yet, with the reason.
5. **Three buttons.** The first does whatever the selected app needs most and
   is named for it: Open, Install, Update, or Update QuillVille when this
   QuillVille is too old to install the app. The second, **Release Notes**
   (**Alt+R**), opens the same window as Update Notes for This App: what changed
   in every version newer than the one you have, or every version of an app you
   do not have, newest first, with Copy. The third, User Guide, opens the app's
   user guide in your browser.

The View menu chooses which apps the list shows: All Apps (**Ctrl+Shift+1**),
Installed (**Ctrl+Shift+2**), Updates Available (**Ctrl+Shift+3**) or Not
Installed (**Ctrl+Shift+4**).

### The What's New page

The new releases of the apps QuillVille offers, newest first: which app,
which version, and when. The notes of the selected release are below the
list. When the list is checked again, you stay on the release you were
reading. An app's releases are listed from the version QuillVille first offered
it at, so older releases never appear here. To see what an update to an app
you have would change, use Update Notes for This App, below.

### The Notifications page

The QUILL family's messages for the apps on this computer: news, such as a new
app; tips, on getting more out of the apps; and notices or urgent messages. A
tip, a notice or an urgent message says so before its title. The selected
message is in full in the box below the list: its title, the date it was
published and then all of its text, so you can read it with the arrow keys.
**Open in Browser** opens the same message on its own page on the QUILL
website. A message that points somewhere else as well, such as an app's page
or a download, also has a **More Information** button. Help > Notifications
(**Ctrl+Alt+Shift+F3**) and Help > Family News (**Ctrl+Alt+PageDown**) both
open this page.

Each row is the message's title, then the date it was published, said as
"26 December 2026". When the list is checked again, you stay on the message
you were reading.

A tip is never counted as new and never shown to you unasked: it is there for
when you look.

### Clearing notifications

Once you have read a message, you can clear it from the list. These commands
are on the View menu and on the list's context menu (the Applications key or
Shift+F10):

- **Clear This Notification** (**Ctrl+D**, or Delete in the list) takes the
  selected message off the list. You land on the next message, or on the one
  before it if you cleared the last, and QuillVille tells you how many are
  left, for example "Cleared. 3 left." When none are left, the focus moves to
  the box below the list, which says so.
- **Clear All Read Notifications** (**Ctrl+Shift+D**) clears every message you
  have read. When more than five would go, QuillVille asks first, and the
  question answers No if you just press Enter.
- **Show Cleared Notifications** (**Ctrl+Shift+V**) lists the cleared messages
  again, each starting with "Cleared". Press it again to hide them. QuillVille
  hides them again each time it starts.
- **Restore This Notification** (**Ctrl+Shift+Z**) puts a cleared message back.

A message you clear here is cleared in Help > Family News in every QUILL app
too, and a cleared message is never counted as new.

### When a notice opens by itself

A notice, or an urgent message, is shown to you once, in a window of its own,
the next time you open QuillVille. The whole message is in a box you can read
with the arrow keys, and the focus starts there. **Read Online** opens the
message's own page on the QUILL website, and **More Information** is there
when the message points somewhere else as well. **Remind Me Later** shows it
once more, the next time the window opens, and **Close** (or Escape) closes
it. An urgent message also raises one Windows notification.

### How many notifications are new

While there are messages you have not read yet, the page's tab says how many,
for example "Notifications (2 new)", and so does the window's title:
"QuillVille, 1 new notification" or "QuillVille, 3 new notifications". With
none left they are plain "Notifications" and "QuillVille" again. The same
count is on the Help menu, as Notifications (2 new), and in the status bar.

A message stops being new once you have read it anywhere: on the
Notifications page, in Help > Family News in any QUILL app, or in the window a
notice opens in. The title and the menu follow straight away, and QuillVille
does not read the new title out: your screen reader says it when you come
back to the window. News more than a month old is never counted as new.

### The status bar

A row of cells along the bottom of the window. **F6** moves into it, Left and
Right move between its cells, Enter does the cell's job, the Applications key
offers Copy and Help for This Cell, and Escape or F6 again takes you back to
where you were. Tab never stops in it. From left to right:

- **App**: the selected app, the version on this computer and whether an
  update is ready, for example "Quill Weather 3.2.0, up to date". Enter goes
  to the app list.
- **Download**: an install, update or repair in progress and how far it has
  got. It is there only while one is running.
- **Updates**: how many updates are ready. Enter shows only those apps.
- **Installed**: how many apps are on this computer. Enter shows only those.
- **Notifications**: how many messages are new. Enter opens the
  Notifications page.
- **Catalogue**: when the list was last checked, or that it could not be
  checked. Enter checks again.

View > Read Status Bar (**Shift+F6**) says every cell at once without moving
focus, and View > Status Bar (**Alt+Shift+B**) hides or shows it; QuillVille
remembers which.

## What each status means

| Status | What it means |
|---|---|
| Not installed | The app is not on this computer. Install gets it. |
| Installed | The app is here. Open starts it. The description says whether it is up to date. |
| Update available | A newer version is published. Update installs it. |
| Running | The app is open right now. Open brings it to the front. "Running, update available" means a newer version is out too. |
| Working | An install, update, repair or removal is in progress. |
| Needs a newer QuillVille | The app needs a newer QuillVille than this one. Update QuillVille first, from Help > Check for Updates. |

An app that is new to the family says **New** in its status until you have
selected it once.

## Doing things with an app

Select the app in the list, then choose from the Apps menu or the context menu.
Every command on the Apps menu has a key, and the Alt path works too:
Alt+A, then I installs the selected app, and Alt+A, then O opens it.

- **Open** (**Ctrl+O**, or Enter in the list) starts the app. If it is already
  running, it comes to the front instead of opening a second copy.
- **Install** (**Ctrl+I**) downloads the app and installs it the way you chose
  in the welcome: the installer, or the portable copy unpacked in the folder
  for portable apps. Until you choose, an installed QuillVille gets the
  installer and a portable QuillVille gets the portable copy, beside its own
  folder, so the whole family can live together on one stick. A download
  window opens, described below, the row says Working, and you hear one
  sentence when it is done. If QuillVille has not
  read the published versions yet (it could not reach them, or Check for
  Updates Automatically is off), Install reads them first, then installs.
  Some installers bring a newer copy of the QuillVille Runtime, the shared
  program QuillVille itself runs on; that installer has to close QuillVille to
  finish. The install still completes, QuillVille opens again when it is done,
  and it tells you what was installed. Any other app you checked in the
  welcome is installed after it.
  If you chose portable copies and an app's portable copy cannot be
  installed -- it could not be verified, or the app does not publish one --
  but the app has an installer, QuillVille asks whether to install it with
  its installer instead. Yes installs it that way; No changes nothing.
- **Update** (**Ctrl+U**) does the same for a newer version, in the same
  download window. First it shows
  what the update changes -- the same notes as the Apps page, in a box you
  read with the arrow keys -- with **Update** and **Cancel**: Enter or Alt+U
  updates, Escape changes nothing. If the app is open, QuillVille then asks,
  for example "Quill Radio is open. Close it and update?"; No leaves it as it
  is. Update All does not stop to show notes.
- **Update All** (**Ctrl+Shift+U**) updates every app that has an update, one
  after another, and ends with one summary, such as "Updated 3 apps." An app
  that is open is left for later, and the summary says so.
- **Repair** (**Ctrl+R**) reinstalls the version you already have, in the
  same download window. Use it when an app will not start or something in it
  seems damaged.
- **Uninstall** (**Ctrl+Shift+Delete**, or Delete in the list) asks first,
  naming the app, then runs the app's own uninstaller. For a portable app it
  deletes the app's folder, after a second question that names the folder.
- **Update Notes for This App** (**Ctrl+Shift+N**) shows what changed in
  every version of the selected app newer than the one you have, newest first,
  in a window with Copy. For an app you do not have, it shows every version.
- **User Guide for This App** (**Ctrl+Shift+G**) opens the app's guide in your
  browser.
- **Install with Installer** (**Ctrl+Shift+E**) and **Install as Portable**
  (**Ctrl+Shift+T**) install the selected app the way you name, whatever the
  default is, and remember it for that app. With Installer runs the app's own
  installer: it goes in Program Files, appears in Start and updates itself. As
  Portable unpacks it into your portable apps folder and writes nothing to
  Windows. Both are for an app that is not on this computer yet; to switch an
  app you have, uninstall it first. If the app has no download of that
  kind yet, QuillVille says so and changes nothing; it never quietly offers the
  other kind instead.
- **Release Channel for This App** (**Ctrl+Shift+C**) chooses Stable or Beta
  for the selected app alone.
- **Open Its Folder** (**Ctrl+Shift+F**) opens the folder an installed app is
  in, in File Explorer.
- **Copy Its Download Link** (**Ctrl+Shift+L**) copies the address of the
  download QuillVille would use for the app, to share or to download yourself.

### The download window

When Install, Update or Repair starts a download, a window opens with a title
such as "Downloading QUILL Scan 1.3.0". The focus starts in a box that says
what is happening, for example "Downloading the installer: 48 MB of 230 MB,
about 1 minute left", then "Checking the download", then "Starting the
installer", and at the end the result. Read it again with the arrow keys at
any time. A progress bar beside it shows the same.

Installers run quietly: no setup pages to answer and nothing to press. Once
the download is in, the title says "Installing QUILL Scan 1.3.0" and the same
box goes on to say what the installer is doing: "Preparing to install",
"Closing programs that use the files being replaced", "Installing the shared
runtime", "Installing QUILL Scan: 60 percent", "Finishing", and then the
result, for example "QUILL Scan 1.3.0 is installed." A first install puts an
icon on your desktop and leaves out the documentation, which is always on the
QUILL website and in each app's Help menu. An update keeps the choices you
made before.

If an installer cannot finish, the result says why and what to do, for
example "QUILL Cast 2.1.0 could not be updated: a file it needed to replace
was in use. Close QUILL Cast and try again." It also says where the
installer's own log is, in case support asks for it. Nothing is left half
installed: the installer puts back what it had changed.

If you would rather answer each installer's pages yourself, turn on **Show
Each Installer's Full Setup Window** (**Ctrl+Shift+J**) on the Options menu.
Each installer then opens its own window and comes to the front, with your
choices, and QuillVille says how it ended. It is off to begin with, and the
other QUILL apps follow it too when they update themselves.

The window has its own place in Alt+Tab, so you can go back to QuillVille's
main window while the download goes on. While you are in the main window,
QuillVille tells you each quarter of the way, or every thirty seconds on a
slow connection. While you are in the download window, or in another program,
it stays quiet until the result.

When you install several apps at once, each one has its own line in the same
window, named for its app. **Cancel** (or Escape) stops every download still
going in the window, deletes what had arrived, and tells you, for example
"QUILL Scan 1.3.0: download cancelled. Nothing was installed." Cancel is
there only while something is still downloading. Once every download is in,
the button says **Close**: it closes the window and leaves an installer
running, because stopping an installer part-way could leave an app broken.
You still hear how it ended. When everything has finished, the title says
so.

Update All and Install Updates Automatically work in the background and do
not open this window; their progress is in the status bar's Download cell.

### The context menu

The context menu of a row (the Applications key or Shift+F10) has every one of
these commands, each with its key in the label, and each is available only
when the app can take it.

Every question QuillVille asks answers No if you just press Enter. Your
settings, documents and recordings are never touched by Install, Update,
Repair or Uninstall. Versions are offered on the release channel you chose for
each app, so an app on Beta is offered its Beta releases.

Before it runs an installer, QuillVille checks the download against the
checksum the family published and then asks Windows who signed it. If the
download is not signed by the family, nothing is run, the download is
deleted, and QuillVille says so in one sentence, for example "QUILL Scan was
not installed: the download could not be verified. Nothing on your computer
was changed." Beta versions are not signed, so for them the published
checksum is the check; a Beta that does carry a signature must still be the
family's.

## Keeping up to date

QuillVille can check for updates in the background, every twelve hours. Two
settings on the Options menu decide what it does:

- **Check for Updates Automatically** (**Ctrl+Shift+A**, on to begin with).
  QuillVille checks when it starts and then every twelve hours, and when
  updates are found it says so once.
- **Install Updates Automatically** (**Ctrl+Shift+I**, off to begin with).
  When it is on, QuillVille also installs the updates it finds, for apps that
  are not running.

While Check for Updates Automatically is on, closing the window keeps
QuillVille running in the notification area, so the checks go on; click its
icon to bring the window back, and use File > Exit (**Ctrl+Q**) to close it
for good. File > Minimize to Tray (**Ctrl+W**) hides the window there too.

Two more settings hold the welcome's answers:

- **Install New Apps as Portable** (**Ctrl+Shift+K**). When it is on, an app
  that is not installed yet is downloaded as a portable copy, into the folder
  you chose in the welcome; when it is off, it is installed in Program Files.
  An app you chose Install with Installer or Install as Portable for keeps its
  own choice.
- **Put New Apps on Beta** (**Ctrl+Shift+Y**). When it is on, each app
  QuillVille installs from now on starts on the Beta channel, unless you
  already chose a channel for it. Apps already installed keep their channel.

**Show Each Installer's Full Setup Window** (**Ctrl+Shift+J**, off to begin
with) shows each installer's own pages instead of installing quietly; see The
download window, above.

**Start QuillVille with Windows** (**Ctrl+Shift+W**), also on the Options
menu, starts it in the notification area each time you sign in. A portable
QuillVille does not offer it, because it must not leave anything behind on a
computer it visits.

To check now, use View > Refresh (**F5**). When the family has added an app
since you last looked, Refresh says so first, with what the app does, for
example "New in QuillVille: QUILL Scan. Scan paper and turn it into a page image
and text you can read and edit. The app list is up to date.", with a short
sound. A check
in the background never says this; the app's row says New until you select it. QuillVille updates itself the same
way every QUILL app does: Help > Check for Updates (**Ctrl+Alt+U**), from its
own signed list of versions on the family's website. Help > Release Channel
chooses Stable or Beta for QuillVille itself.

## Family tools

The Tools menu has tools for the whole family.

- **Back Up Family Settings** (**Ctrl+Shift+B**) writes one zip file holding
  the settings of every app in the family's data folder. Caches, logs and
  recordings are left out. Passwords and keys protected by Windows are left out
  too, because they cannot be read on another computer, and the backup says so.
- **Restore Family Settings** (**Ctrl+Shift+R**) reads such a zip back. It
  tells you which apps it will change, asks you to close any of them that are
  open, and writes nothing until you say Yes.
- **Check the Family** (**Ctrl+Shift+H**) reports, for each installed app,
  whether its program is where it should be, its version, and whether it is
  registered with the shared QuillVille Runtime. The report can be copied,
  which is the quickest way to give support what they need.
- **Open the Data Folder** (**Ctrl+Shift+O**) opens the family's data folder in
  File Explorer.
- **Emergency Removal** (**Ctrl+Shift+X**) is for when you want everything
  gone, or an uninstall left things behind. See Troubleshooting, below.

## Moving to a new computer

1. On the old computer, press **Ctrl+Shift+B** (Tools > Back Up Family
   Settings) and save the zip file. Copy it to the new computer by memory
   stick, email or a cloud folder.
2. On the new computer, install QuillVille and the apps you use.
3. Press **Ctrl+Shift+R** (Tools > Restore Family Settings) and choose the
   file. QuillVille says which apps it will change and asks you to close any of
   them that are open. When you choose Yes, it restores straight away.

You do not need QuillVille for this. QUILL, QUILL Lite, Quill Radio, QUILL
Cast, QUILL Player and QUILL Scan have the same two commands (in the Station
menu in Quill Radio, the Podcasts menu in QUILL Cast, and the File menu in the
others), and they make and read the very same file. Restoring from inside one of
those apps is made ready while it is open and finished the next time a QUILL app
starts with no other QUILL app open.

Passwords, keys and sign-ins stay behind, and you enter them again on the new
computer. To keep two computers in step all the time, use the **Data Folder**
option in the Preferences of QUILL, Quill Radio or QUILL Cast instead. The whole
story, with where each app keeps its data, is on the website: [Moving to a new
computer](https://community-access.github.io/quill/moving-to-a-new-computer.html).

## Find a command, or hear a result again

- **Help > Find a Setting or Command...** (**Ctrl+Shift+P**) searches every menu.
  Type part of what you want, press Down to reach the list, and press Enter to
  run the command.
- **Help > Repeat Last Result** (**F9**) says the last result again, in case you
  missed it.
- **Help > Activity...** (**Shift+F9**) lists the results from this session.
- **Help > Key Card** (**Alt+Shift+/**) opens every key on one page.

## Keys

| Key | Command |
|---|---|
| **Ctrl+O** | Open |
| **Ctrl+I** | Install |
| **Ctrl+U** | Update |
| **Ctrl+Shift+U** | Update All |
| **Ctrl+R** | Repair |
| **Ctrl+Shift+Delete** | Uninstall... |
| **Ctrl+Shift+N** | Update Notes for This App... |
| **Ctrl+Shift+G** | User Guide for This App |
| **Ctrl+Shift+E** | Install with Installer |
| **Ctrl+Shift+T** | Install as Portable |
| **Ctrl+Shift+C** | Release Channel for This App... |
| **Ctrl+Shift+F** | Open Its Folder |
| **Ctrl+Shift+L** | Copy Its Download Link |
| **F5** | Refresh |
| **Ctrl+Shift+1** | All Apps |
| **Ctrl+Shift+2** | Installed |
| **Ctrl+Shift+3** | Updates Available |
| **Ctrl+Shift+4** | Not Installed |
| **Ctrl+F** | Find the Right App |
| **Alt+1** | Apps Page |
| **Alt+2** | What's New Page |
| **Alt+3** | Notifications Page |
| **Ctrl+D** | Clear This Notification |
| **Ctrl+Shift+D** | Clear All Read Notifications |
| **Ctrl+Shift+V** | Show Cleared Notifications |
| **Ctrl+Shift+Z** | Restore This Notification |
| **Alt+Shift+B** | Status Bar |
| **Shift+F6** | Read Status Bar |
| **Ctrl+Shift+B** | Back Up Family Settings... |
| **Ctrl+Shift+R** | Restore Family Settings... |
| **Ctrl+Shift+H** | Check the Family... |
| **Ctrl+Shift+O** | Open the Data Folder |
| **Ctrl+Shift+X** | Emergency Removal... |
| **Ctrl+Shift+K** | Install New Apps as Portable |
| **Ctrl+Shift+Y** | Put New Apps on Beta |
| **Ctrl+Shift+J** | Show Each Installer's Full Setup Window |
| **Ctrl+Shift+A** | Check for Updates Automatically |
| **Ctrl+Shift+I** | Install Updates Automatically |
| **Ctrl+Shift+W** | Start QuillVille with Windows |
| **Ctrl+W** | Minimize to Tray |
| **Ctrl+Q** | Exit |
| **Ctrl+Shift+P** | Find a Setting or Command... |
| **Alt+Shift+/** | Key Card |
| **Shift+F9** | Activity... |
| **F9** | Repeat Last Result |
| **Ctrl+Alt+Shift+F3** | Notifications |
| **Ctrl+Alt+PageDown** | Family News... |
| **Ctrl+F1** | QuillVille User Guide |
| **Ctrl+Shift+F3** | Welcome Again... |
| **Ctrl+Shift+F1** | What's New in QuillVille |
| **Alt+Shift+F12** | Changelog |
| **Ctrl+Alt+U** | Check for Updates... |
| **Ctrl+Alt+F2** | Get Help from Support... |
| **Ctrl+Alt+I** | About QuillVille |

Every key can be changed: the menus always show the key that is bound now.

## Safe Mode

Started in Safe Mode, QuillVille goes online for nothing: it shows the apps it
already knows, opens and uninstalls them, and says that it does not check for
updates or download apps.

## Privacy and the network

QuillVille makes three kinds of connection, and only these:

1. It fetches the family's signed lists from the family's website: the list
   of apps, and, when it checks for its own updates, the list of QuillVille's
   versions.
2. It asks the family's GitHub repository which versions are published, and
   asks the GitHub repository of each app released from its own repository
   (today only Perspective Meetings) the same question.
3. It downloads an app's installer or portable copy when you ask it to
   install, update or repair one, or when automatic installing is on.

The background check makes the first two only while Check for Updates
Automatically is on. QuillVille sends nothing about you, keeps no account, and
listens for nothing.

## Troubleshooting

### An app will not uninstall, or left things behind

First try the app's own Uninstall, in the Apps menu or in Windows Settings,
then Apps, then Installed apps. If that does not work, or an app you removed
still starts with Windows, or Notepad opens QUILL or QUILL Lite instead of
Notepad, use **Tools > Emergency Removal** (**Ctrl+Shift+X**).

A window explains the QUILL Emergency Removal Tool: it finds every QUILL
product on the computer, current and old, installed or portable, and what an
uninstall left behind, and removes the ones you choose. It asks one question
at a time and changes nothing until you have heard a summary and answered
yes. It never touches your own documents.

- **Run the Tool** checks that QuillVille's copy of the tool is signed by the
  QUILL family, starts it in a PowerShell window of its own, and closes
  QuillVille, because the tool can remove QuillVille too. A copy that is not
  signed by the family is not started, and QuillVille says so. If PowerShell
  asks whether to run software from Jeffrey Bishop, who signs every QUILL app,
  type R and press Enter.
- **Read the Guide** opens the tool's full guide on the QUILL website.
- **Close** changes nothing.

If QuillVille itself will not open, the guide says where to download the
signed tool and how to check its signature.

### Something else seems wrong

**Check the Family** (**Ctrl+Shift+H**) writes a report you can copy and send
to support.

## Getting help

Press F1 anywhere in QuillVille to hear what the focused control does and
then what the window is for. On the app list, F1 also reads the selected app's
four columns and says what Enter will do for it. Help > About QuillVille
shows the version, the support address, and the licences.

Help > Get Help from Support (**Ctrl+Alt+F2**) writes to the QUILL support
team at support@community-access.org. Fill in the form, then choose one of
two buttons:

- **Send** puts the address, the subject and your whole message on your
  clipboard, then asks Windows to open your mail program with the message
  written out. Nothing is sent until you press Send in your mail program. If
  no mail program opens -- Windows sometimes says one did when it did not --
  paste the message into any email or webmail and send it to the address.
- **Copy Message and Address** (**Alt+C**) puts the same things on your
  clipboard and opens nothing. Use it when you write email in a browser or in
  a mail program Windows does not know about.
