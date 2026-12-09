# QuillVille User Guide

QuillVille is the front door to every QUILL app. It is one window that lists
the whole family -- QUILL, QUILL Lite, Quill Radio, QUILL Cast, Quill Weather,
QUILL Transcribe and the rest -- and tells you, for each one, whether it is on
this computer, whether it is running, and whether a newer version is out. From
the same window you can find an app by saying what you want to do, install it,
open it, update it, repair it or remove it, and read what changed.

Version 1.0.0 (build 1), not yet released. Help > About QuillVille shows the
exact build you have.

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
  family's own repository, checks each one before running it, and opens only
  programs it found inside the folder the app's own installer chose.
- **It works offline.** Without a connection it still lists every app, still
  opens the ones you have, and says plainly that it could not check for
  updates.
- **It is quiet.** It tells you what your screen reader cannot know -- an
  install finished, two updates are ready -- and nothing your screen reader
  already says.

## The window

The window has a menu bar (File, View, Apps, Tools, Options and Help), three
pages, and a status bar. Control+Tab moves between the pages, and so do
View > Apps Page (**Alt+1**), View > What's New Page (**Alt+2**) and
View > News Page (**Alt+3**).

QuillVille lists every app in the family except itself: it keeps itself up to
date from Help > Check for Updates, as every QUILL app does.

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
4. **Two buttons.** The first does whatever the selected app needs most and is
   named for it: Open, Install, Update, or Update QuillVille when this
   QuillVille is too old to install the app. The second, User Guide, opens the
   app's user guide in your browser.

The View menu chooses which apps the list shows: All Apps (**Ctrl+Shift+1**),
Installed (**Ctrl+Shift+2**), Updates Available (**Ctrl+Shift+3**) or Not
Installed (**Ctrl+Shift+4**).

### The What's New page

Recent releases across the whole family, newest first: which app, which
version, and when. The notes of the selected release are below the list.

### The News page

Announcements from the QUILL family, such as a new app or a change that
affects every app. The summary of the selected one is below the list, and
Open in Browser shows the whole announcement on the QUILL website.

### The status bar

How many apps are installed, how many updates are ready, and when the list was
last checked -- or, when it could not be, that it could not be checked.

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
- **Install** (**Ctrl+I**) downloads the app and installs it. An installed
  QuillVille gets the installer; a portable QuillVille gets the portable copy
  and unpacks it in a folder beside its own, so the whole family can live
  together on one stick. Progress is shown in the status bar, the row says
  Working, and you hear one sentence when it is done.
- **Update** (**Ctrl+U**) does the same for a newer version. If the app is
  open, QuillVille asks first, for example "Quill Radio is open. Close it and
  update?"; No leaves it as it is.
- **Update All** (**Ctrl+Shift+U**) updates every app that has an update, one
  after another, and ends with one summary, such as "Updated 3 apps." An app
  that is open is left for later, and the summary says so.
- **Repair** (**Ctrl+R**) reinstalls the version you already have. Use it when
  an app will not start or something in it seems damaged.
- **Uninstall** (**Ctrl+Shift+Delete**, or Delete in the list) asks first,
  naming the app, then runs the app's own uninstaller. For a portable app it
  deletes the app's folder, after a second question that names the folder.
- **What's New for This App** (**Ctrl+Shift+N**) shows the selected app's
  release notes for every version newer than the one you have, in a window
  with Copy.
- **User Guide for This App** (**Ctrl+Shift+G**) opens the app's guide in your
  browser.

Every question QuillVille asks answers No if you just press Enter. Your
settings, documents and recordings are never touched by Install, Update,
Repair or Uninstall. Versions are offered on the release channel you chose for
each app, so an app on Beta is offered its Beta releases.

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

**Start QuillVille with Windows** (**Ctrl+Shift+W**), also on the Options
menu, starts it in the notification area each time you sign in. A portable
QuillVille does not offer it, because it must not leave anything behind on a
computer it visits.

To check now, use View > Refresh (**F5**). QuillVille updates itself the same
way every QUILL app does: Help > Check for Updates (**Ctrl+Alt+U**).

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

## Keys

| Key | Command |
|---|---|
| **Ctrl+O** | Open |
| **Ctrl+I** | Install |
| **Ctrl+U** | Update |
| **Ctrl+Shift+U** | Update All |
| **Ctrl+R** | Repair |
| **Ctrl+Shift+Delete** | Uninstall... |
| **Ctrl+Shift+N** | What's New for This App... |
| **Ctrl+Shift+G** | User Guide for This App |
| **F5** | Refresh |
| **Ctrl+F** | Find the Right App |
| **Alt+1** | Apps Page |
| **Alt+2** | What's New Page |
| **Alt+3** | News Page |
| **Ctrl+Shift+B** | Back Up Family Settings... |
| **Ctrl+Shift+R** | Restore Family Settings... |
| **Ctrl+Shift+H** | Check the Family... |
| **Ctrl+Shift+O** | Open the Data Folder |
| **Ctrl+F1** | QuillVille User Guide |
| **Ctrl+Shift+F1** | What's New in QuillVille |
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

1. It fetches the family's signed list of apps from the family's website.
2. It asks the family's GitHub repository which versions are published.
3. It downloads an app's installer or portable copy when you ask it to
   install, update or repair one, or when automatic installing is on.

The background check makes the first two only while Check for Updates
Automatically is on. QuillVille sends nothing about you, keeps no account, and
listens for nothing.

## Getting help

Press F1 anywhere in QuillVille to hear what the window is for and what the
focused control does. Help > Get Help from Support writes to the QUILL support
team; Help > About QuillVille shows the version, the support address, and the
licences.
