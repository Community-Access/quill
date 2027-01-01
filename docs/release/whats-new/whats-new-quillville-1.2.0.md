# What's new in QuillVille 1.2.0

Installing an app from QuillVille used to open the app's own setup pages, often behind QuillVille's window. Now every installer runs quietly, and QuillVille tells you what it is doing the whole way through. Your apps, settings and choices carry over when you update.

## Installs are quiet

There are no setup pages to answer and nothing to press. A first install puts an icon on your desktop and leaves out the documentation, which is always on the QUILL website and in each app's Help menu. An update keeps the choices you made before.

## You hear how it is going

The download window keeps talking after the download: "Preparing to install", "Installing QUILL Scan: 60 percent", "Finishing", and then the result. While you are in QuillVille's main window you hear each new step, at most every thirty seconds.

## A failure says why

For example, "QUILL Cast 2.1.0 could not be updated: a file it needed to replace was in use. Close QUILL Cast and try again." It also says where the installer's own log is, in case support asks for it. Nothing is left half installed.

## Cancel is there only while it is safe

Cancel stops a download. Once every download is in, the button says Close, which closes the window and leaves the installer running, because stopping it part-way could leave an app broken.

## Prefer the setup pages?

Turn on Options > Show Each Installer's Full Setup Window (Ctrl+Shift+J). Each installer then opens its own pages, brought to the front where you can find them. It is off to begin with, and the other QUILL apps follow it when they update themselves.

## Apps that update themselves

When QuillVille or another QUILL app updates with Install and restart now, a small window titled "Updating" says what is happening. Cancel is there until something has changed, and Close or Escape closes the window without stopping the update. The app opens again by itself and says "Updated to" its new version.

## Fixes

- Closing QuillVille from the taskbar while one of its windows is waiting for an answer now closes all of it. Before, it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in JAWS, then the line you were reading comes back.
- QuillVille is built on wxPython 4.4.0, the toolkit that draws its windows. Nothing you use has moved.

## Learn more

Press Ctrl+F1 for the user guide, or read the [QuillVille user guide online](https://www.quillforall.org/docs/quillville-userguide.html). If you get stuck, Help > Get Help from Support (Ctrl+Alt+F2) reaches a person, or write to support@community-access.org.
