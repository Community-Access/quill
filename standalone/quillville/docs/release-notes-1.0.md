# QuillVille 1.0 Release Notes

*Version 1.0.0 was released on 24 December 2026; build 2 followed the same
day, and build 3 on 25 December. Help > About QuillVille shows the exact build
you have.*

## Build 3: Perspective Meetings installs as a portable copy

If you chose portable copies, build 2 could not install Perspective Meetings:
it said the download could not be verified. Perspective Meetings is made
outside the QUILL family's own build, and its portable copy carries libraries
as their makers shipped them, some signed by Microsoft or the Python Software
Foundation and some not signed at all. Build 2 expected every one of them to
carry the family's signature. Build 3 accepts, for an app released from its own
repository, a library that is unsigned or properly signed by its maker. A
damaged signature is still refused, and the app's own program must still carry
the family's signature. Apps the family builds are checked as strictly as
before.

When a portable copy cannot be installed, or an app publishes none, and the app
has an installer, QuillVille now asks whether to install it with its installer
instead. Nothing else happens unless you say yes.

Get Help from Support now puts the address, the subject and your whole message
on the clipboard every time, before it asks Windows to open your mail program,
and tells you so. If no mail program opens, paste them into any email or
webmail. **Copy Message and Address** (Alt+C) copies them and opens nothing.

A computer that had never fetched one of the certificates behind the family's
signature could also refuse a correctly signed download. QuillVille now lets
Windows fetch the missing certificate and checks again, still refusing any
signature Windows does not trust or that was revoked. If it still cannot
check, it tells you to connect to the internet, let Windows Update finish, and
try again.

Help > Check for Updates offers build 3 to builds 1 and 2.

## Build 2: installing an app finishes

Build 1 could not install Quill Weather 3.2.0. Weather's installer brings a
newer copy of the QuillVille Runtime, the shared program QuillVille itself
runs on, so it has to close QuillVille to replace it -- and build 1 had
started the installer in a way that closed it as well, leaving Weather
uninstalled. In build 2 the installer runs on its own. It finishes, QuillVille
opens again when it is done, and QuillVille tells you what was installed. An
installer that does not replace the runtime leaves QuillVille open, as
before. Installers now run one at a time, so the apps you check in the welcome
are installed one after another, and an app QuillVille opens stays open when
QuillVille closes.

Build 2 also fixes Install after a restart. Opened again within twelve hours
of its last check, build 1 said "Could not check for a version to install" for
every app you did not have, and Install stayed dimmed until you pressed F5.
QuillVille now reads the published versions at every start while Check for
Updates Automatically is on; with it off, Install reads them first.

Help > Check for Updates offers build 2 to build 1. If Weather did not
install, install it again from QuillVille after updating.

A friend tells you about the QUILL app that records podcasts. You go looking
for it, find a release page, wonder which file is the right one, and somewhere
along the way forget whether you already have Quill Radio, or which version of
it. Every QUILL app used to start like that: as something you had to find on
your own.

QuillVille is where that ends. It is one window that knows the whole QUILL
family. It tells you which apps you have, which you do not, and which have
something new, and it gets any of them for you with one key.

## Start here

Open QuillVille and you land on a list of every app in the family, with the
search box above it. Type what you want to do, select the app it finds, and
press its main button: Open, Install or Update. That is the whole idea, and
the rest of these notes are the details that make it trustworthy.

## Find the app for the job

You do not need to know that recording a podcast is Quill Studio or that
reading a scanned letter is QUILL Scan. Type a few words such as "record a
podcast" into the box called What do you want to do?, and the best match is
selected, with a line explaining why it was chosen. Typing part of an app's
name works too. It all happens on your computer, with no internet and no AI,
and **Ctrl+F** brings you back to the box from anywhere.

## One list you can believe

Every app in the family has a row that says Not installed, Installed, Update
available or Running, along with the version you have and the newest one
published. None of it is a guess. It is read from this computer and from the
published releases, and when QuillVille cannot tell, it says so instead of
pretending. The View menu narrows the list to the apps you have, the ones with
updates, or the ones you have not tried yet.

When the family gains an app, your QuillVille shows it the next time it
checks, marked New, without you installing a new QuillVille.

Two more pages sit beside the list. The What's New page shows the new releases
of the apps QuillVille offers, newest first, with the notes for each. The
Notifications page carries the QUILL family's messages, its tab saying how many
are new, with the full story one key away in your browser. A status bar along
the bottom, reached with F6, says the selected app's state, any download in
progress, the updates ready and the new messages.

## Install, open and update in one place

Select an app and its main button does what that app needs most. Open starts
it, or brings it to the front if it is already running. Install fetches it and
sets it up. Update brings it up to date, and asks first if the app is open.

When several apps have news at once, **Update All** (**Ctrl+Shift+U**) brings
every one up to date and finishes with a single sentence, such as "Updated 3
apps." **Repair** reinstalls the version you already have, for the day an app
will not start. **Uninstall** names the app and asks before it removes
anything. Your settings, documents and recordings are never touched by any of
these, and every question QuillVille asks answers No if you just press Enter.

If you would rather not think about updates at all, the Options menu can check
for them in the background and, if you turn it on, install them for apps that
are not running.

## Safe to trust

A program that installs other programs has to earn your trust, so QuillVille
keeps a short list of promises. It ignores any list of apps that the family
did not sign. It downloads only the family's own release files, checks each
one before running it, and opens only programs it found inside the folder the
app's own installer chose. Without a connection it still lists every app and
opens the ones you have, and it tells you plainly that it could not check for
updates.

## The whole family's settings, in one file

Moving to a new computer used to mean setting up each app again. Now **Back Up
Family Settings** (**Ctrl+Shift+B**) saves the settings of every app in one zip
file, and **Restore Family Settings** (**Ctrl+Shift+R**) puts them back. It
tells you which apps it will change and writes nothing until you say yes.
Passwords and keys that Windows protects stay behind, because they cannot be
read on another computer, and the backup tells you so.

When something seems wrong, **Check the Family** (**Ctrl+Shift+H**) writes a
short report of what is installed and where, ready to copy and send to
support.

## Getting QuillVille

QuillVille comes two ways:

- `Quill-QuillVille-Setup-1.0.0.exe` installs QuillVille for you alone, with
  no administrator rights needed, and adds the shared QuillVille Runtime if it
  is not already on your computer.
- `Quill-QuillVille-Portable-1.0.0.zip` runs from any folder or USB stick. A
  portable QuillVille installs the portable copy of each app in a folder
  beside its own, so the whole family can travel together.

Press F1 anywhere in QuillVille to hear what the window is for and what the
focused control does. QuillVille is free, as every QUILL app is.
