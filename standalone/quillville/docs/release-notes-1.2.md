# QuillVille 1.2 Release Notes

*Version 1.2.0. Help > About QuillVille shows the exact build you have.*

QuillVille 1.2.0 installs apps without setup pages, and tells you what is
happening from the download to the result. Your apps, settings and choices carry
over when you update. The [QuillVille 1.1
release notes](https://quillforall.org/docs/quillville-release-notes-1.1.html)
have a page of their own.

## Installs without setup pages

Choose **Apps > Install** (**Ctrl+I**), Update (**Ctrl+U**) or Repair
(**Ctrl+R**), and QuillVille does the rest. There is nothing to answer and no
window to hunt for. A first install puts an icon on your desktop and leaves out
the documentation, which is always on the QUILL website and in each app's Help
menu. An update keeps the choices you made before.

## Hear how the install is going

The download window stays open once the download is in, and its title changes to
"Installing". Its first line says each step: "Preparing to install", "Closing
programs that use the files being replaced", "Installing the shared runtime",
"Installing QUILL Scan: 60 percent", "Finishing", and then the result. Read it
again with the arrow keys at any time. In QuillVille's main window you hear each
new step, at most every thirty seconds.

## Know why an install failed

If an install cannot finish, QuillVille says why and what to do, for example
"QUILL Cast 2.1.0 could not be updated: a file it needed to replace was in use.
Close QUILL Cast and try again." It also says where the installer's log is, in
case support asks for it. The installer puts back what it had changed.

## Cancel only while it is safe

**Cancel** stops downloads. Once every download is in, the button says **Close**.
It closes the window and leaves the installer running, because stopping it
part-way could leave an app broken. You still hear how it ended.

## See the setup pages if you want them

Turn on **Options > Show Each Installer's Full Setup Window**
(**Ctrl+Shift+J**). Each installer then opens its own pages, brought to the
front. It is off to begin with, and the other QUILL apps follow it when they
update themselves.

## Follow an app as it updates itself

When QuillVille or another QUILL app updates with **Install and restart now**, a
small window titled "Updating" says each step after the app closes. **Cancel** is
there until something has changed. **Close**, or Escape, closes only the window.
The app opens again by itself and says "Updated to" its new version. The update
to 1.2.0 is run by the version you have now, so you may first meet this window
with the update after it.

## Fixes in 1.2.0

- Closing QuillVille from the taskbar while one of its windows is waiting for an
  answer, or when an update or Windows closes it, now closes all of it. Before,
  it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in
  JAWS, then the line you were reading comes back.
- QuillVille is now built on wxPython 4.4.0, the toolkit that draws its windows,
  menus and lists. Nothing you use has moved.

## Getting QuillVille 1.2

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
