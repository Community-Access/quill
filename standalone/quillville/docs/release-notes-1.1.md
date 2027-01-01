# QuillVille 1.1 Release Notes

*Version 1.2.0. Help > About QuillVille shows the exact build you have.*

You arrow up the list of apps and your screen reader says "not selected"
instead of the app's name. QuillVille 1.1 fixes that in every list it has. It
also tells you when the QUILL family adds an app, lets you clear the
notifications you have read, and shows each download in a window of its own.
Your apps, settings and choices carry over when you update.

## 1.2.0

QuillVille 1.2.0 runs every app's installer quietly and tells you what it is
doing: preparing, installing with its percentage, finishing, then the result.
There are no setup pages to answer. If something fails, it says why and where
the log is. To see the installers' own pages instead, turn on Options > Show
Each Installer's Full Setup Window (**Ctrl+Shift+J**).

### A newer toolkit, and two fixes

- QuillVille is now built on wxPython 4.4.0, the toolkit that draws its windows, menus and lists. Nothing you use has moved, and your settings carry over.
- If you close QuillVille from the taskbar while one of its windows is waiting for an answer, or an update or Windows closes it, all of it closes now. Before, it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in JAWS, then the line you were reading comes back.

## 1.1.1

QuillVille 1.1.1 restores the new family backups in full. The QUILL apps now
write a fuller backup, with abbreviations, personal dictionaries, macros,
snippets, sound schemes, Quillin settings, publishing accounts without their
passwords and much more of what Radio, Cast, Player, Weather and Scan keep, and
QuillVille 1.1.0 could put back only part of one. Tools > Restore Family
Settings (**Ctrl+Shift+R**) now restores all of it, and Tools > Back Up Family
Settings (**Ctrl+Shift+B**) writes the same fuller file. Both name the
accounts to sign in to again on the new computer, Back Up names any large
folder it leaves out with its size, and older backups still restore. Help >
What's New always opens, online if your copy has no changelog.

## The arrows always land on an app

In the app list, on the What's New page and on the Notifications page, the row
you move to is now selected as well as focused, so your screen reader reads
it. Before, the What's New and Notifications lists were filled in again at
every check with no row focused, so your first arrow press only found the
list, and Up Arrow then seemed to do nothing. When QuillVille checks for
updates while you are reading, you now stay on the row you were on. Quill
Beacon's Down Arrow from its search box had the same fault and is fixed too.

## New apps are announced when you refresh

When the family adds an app, **View > Refresh** (**F5**) says so before
anything else, with what the app does, for example "New in QuillVille: QUILL
Scan. Scan paper and turn it into a page image and text you can read and
edit." Two or more new apps are named together. Each one is announced once,
because QuillVille remembers the apps it has already offered you. A check in
the background stays quiet, and the new app's row says New until you select
it.

## Notifications read the title first

Each row on the Notifications page is now the message's title, then the date
it was published, said as "26 December 2026". Help > Family News in the other
QUILL apps reads them the same way.

## Clear the notifications you have read

Once you have read a message, you can take it off the list. The commands are
on the View menu and on the list's context menu:

- **Clear This Notification** (**Ctrl+D**, or Delete in the list) clears the
  selected message and tells you how many are left.
- **Clear All Read Notifications** (**Ctrl+Shift+D**) clears every message you
  have read, and asks first when more than five would go.
- **Show Cleared Notifications** (**Ctrl+Shift+V**) lists the cleared messages
  again, and **Restore This Notification** (**Ctrl+Shift+Z**) puts one back.

A message you clear in QuillVille is cleared in Family News in every QUILL app
too, and a cleared message is never counted as new.

## Notes read as plain text

Release notes and update notes no longer read out symbols such as number signs
and asterisks, in the What's New box or in the update notes.

## A window for each download

**Install**, **Update** and **Repair** now open a window named for the
download, such as "Downloading QUILL Scan 1.3.0", with a line that says in
words what is happening: "Downloading the installer: 48 MB of 230 MB, about 1
minute left", then "Checking the download" and "Starting the installer". A
progress bar sits beside it. **Cancel**, or Escape, stops the download and
deletes what had arrived. Several downloads share the one window, a line
each. While you are in QuillVille's main window, the progress is also spoken
at each quarter, or every thirty seconds on a slow connection.

## Getting QuillVille 1.1

Help > Check for Updates offers 1.2.0 to QuillVille 1.0.0, 1.1.0 and 1.1.1. QuillVille also
comes two ways:

- `Quill-QuillVille-Setup-1.2.0.exe` installs QuillVille for you alone, with
  no administrator rights needed, and adds the shared QuillVille Runtime if it
  is not already on your computer.
- `Quill-QuillVille-Portable-1.2.0.zip` runs from any folder or USB stick.

To learn the app, open Help > QuillVille User Guide (**Ctrl+F1**), or press F1
anywhere in QuillVille to hear what the window is for and what the focused
control does. If you get stuck, Help > Get Help from Support (**Ctrl+Alt+F2**)
reaches a person. QuillVille is free, as every QUILL app is.
