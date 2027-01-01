# QuillVille 1.1 Release Notes

*Version 1.2.0. Help > About QuillVille shows the exact build you have.*

QuillVille 1.2.0 installs apps without setup pages, and tells you what is
happening from the download to the result. The notes for 1.1 follow it. Your
apps, settings and choices carry over when you update.

## 1.2.0

### Installs without setup pages

Choose **Apps > Install** (**Ctrl+I**), Update (**Ctrl+U**) or Repair
(**Ctrl+R**), and QuillVille does the rest. There is nothing to answer and no
window to hunt for. A first install puts an icon on your desktop and leaves out
the documentation, which is always on the QUILL website and in each app's Help
menu. An update keeps the choices you made before.

### Hear how the install is going

The download window stays open once the download is in, and its title changes to
"Installing". Its first line says each step: "Preparing to install", "Closing
programs that use the files being replaced", "Installing the shared runtime",
"Installing QUILL Scan: 60 percent", "Finishing", and then the result. Read it
again with the arrow keys at any time. In QuillVille's main window you hear each
new step, at most every thirty seconds.

### Know why an install failed

If an install cannot finish, QuillVille says why and what to do, for example
"QUILL Cast 2.1.0 could not be updated: a file it needed to replace was in use.
Close QUILL Cast and try again." It also says where the installer's log is, in
case support asks for it. The installer puts back what it had changed.

### Cancel only while it is safe

**Cancel** stops downloads. Once every download is in, the button says **Close**.
It closes the window and leaves the installer running, because stopping it
part-way could leave an app broken. You still hear how it ended.

### See the setup pages if you want them

Turn on **Options > Show Each Installer's Full Setup Window**
(**Ctrl+Shift+J**). Each installer then opens its own pages, brought to the
front. It is off to begin with, and the other QUILL apps follow it when they
update themselves.

### Follow an app as it updates itself

When QuillVille or another QUILL app updates with **Install and restart now**, a
small window titled "Updating" says each step after the app closes. **Cancel** is
there until something has changed. **Close**, or Escape, closes only the window.
The app opens again by itself and says "Updated to" its new version. The update
to 1.2.0 is run by the version you have now, so you may first meet this window
with the update after it.

### Fixes in 1.2.0

- Closing QuillVille from the taskbar while one of its windows is waiting for an
  answer, or when an update or Windows closes it, now closes all of it. Before,
  it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in
  JAWS, then the line you were reading comes back.
- QuillVille is now built on wxPython 4.4.0, the toolkit that draws its windows,
  menus and lists. Nothing you use has moved.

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
