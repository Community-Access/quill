# QUILL Capture development preview release notes

A teacher wants to show a colleague how to fill in a form. It will take five
minutes to explain, and she has done this before: ten minutes of careful
talking, only to find afterwards that the microphone was muted the whole time.
This time she opens QUILL Capture, makes a five-second rehearsal, and plays it
back. She hears her own voice and the screen reader, so she presses Record and
starts the real take knowing it will work.

That is the heart of QUILL Capture. It is a small recorder for short tutorials,
demos and voice notes, and now a live broadcaster too. Record sound, video or
both without opening QUILL Studio, or go live to an Icecast or SHOUTcast
server. Capture and Studio share the same recording engine and the same
broadcasting, so what you learn in one works in the other.

## Start here

This is a development preview, not a public release. It runs from a copy of
the source code on Windows, and there is no installer, release date or public
announcement yet. The last chapter, "What still needs checking", says what has
to be confirmed first.

Here is what the preview can do, with a chapter for each below:

- **Choose exactly what is recorded**: a display, your microphone, individual
  programs and your screen reader, each listed by name.
- **Rehearse first**: a five-second rehearsal you can play back and throw away.
- **Know it is working while you record**, with spoken warnings for a silent
  microphone or a black picture, and marks you can drop as you go.
- **Save it your way**, in the format and quality you choose.
- **Check what you recorded**, all on your own computer.
- **Go live** to one server or several, with your screen reader kept off the
  air.

## Choosing what to record

The window has four tabs: What to Record, Mix and Rehearse, Recordings, and
Options (**Alt+O**). **Ctrl+Tab** moves between them. The first tab holds only
the summary, the sources and Record, and the window shows only what applies:
Stop and save and the other recording buttons appear while you record, and Stop
rehearsal while a rehearsal plays.

Choose a display or desktop for video, then pick your microphone, individual
programs, or your screen reader's audio separately, where Windows supports it.
NVDA, JAWS and Narrator are listed as rows in the Sources list whenever they
are running, JAWS included, even though it speaks through its own speech
engine.

Programs are listed by name, "Visual Studio Code" rather than a file name and
a number, and a screen reader's own speech process is never offered as an
ordinary program. Type in **Filter apps**, just before the list, to narrow it
down. Each row says its state and place, such as "Zoom, Recorded, 2 of 3", and
Space includes or leaves out each program. Filters show all apps, only those
playing now, or only those included.

To put the recorded sources in order, use **Alt+Up** and **Alt+Down**. You hear
what each one now sits between, and **Ctrl+I** says the whole order. Each row
also has its own menu on the Applications key, with include, exclude, move,
start muted, level, track and stereo position.

You can also add your camera. Record it full frame, or put a small inset of the
presenter in the corner of a screen demo, and use **Recording > Check Camera
Framing...** for spoken guidance on getting centred. When you have a setup you
like, **File > Save choices as preset** keeps it for next time, without
starting a recording.

## Your microphone

**Microphone channels** records both inputs of a two-input interface mixed
together, which is the default, or only the input your microphone is plugged
into. **Microphone sound** offers gain, a rumble filter, a gate that turns the
sound down between phrases but never off, a compressor, and a limiter so a
shout cannot distort. The rumble filter and the limiter are on to begin with.
Changes are heard at once, even while recording or live, and apply to
recordings and broadcasts alike.

**Mix > Hear my microphone** lets you listen on headphones while you test.
**Microphone device** includes a Windows default choice that tells you which
microphone that is right now, and once Check has found a device, the take keeps
it even if Windows changes its default. In **File > Preferences**, under
**Devices**, **Manage hidden devices** hides a microphone or camera in Capture
alone, and you can show it again even while it is unplugged. A newly detected
device never replaces the source of a take.

## Rehearse first

**Recording > Check sources** lets you hear a source check. **Recording >
Five-second rehearsal** records a short test you can play back and then
discard, so you find out whether the microphone was on before you spend ten
minutes explaining something. On the Mix and Rehearse tab, **Rehearse the mix**
(**Ctrl+F8**) plays your mix as you change it, and **Stop rehearsal**
(**Ctrl+Shift+F8**) ends it.

## While you record

Capture keeps watch so you do not have to. If an open microphone sends nothing
for three seconds, you hear about it once, and once more when sound returns. A
black or frozen picture is reported the same way, and a desktop that is simply
still is never called frozen. Press **F6** for the interactive status bar,
where a Time cell shows how long you have been recording without ever reading
itself out.

**Recording > Mark this moment** (**Ctrl+Alt+Shift+B**) drops a mark. Marks are
saved in a CUE sheet beside the recording, which QUILL Studio's Chapter
Workbench offers as chapters.

When you need a private moment, hiding the picture and muting the microphone
are separate controls, and Capture tells you which one changed. Hiding the
picture leaves the camera and sound running. **Pause or resume** leaves both
picture and sound out of the saved recording until you resume, and the start
and stop sounds are yours to configure.

If you want to control a recording without leaving the program you are
demonstrating, **Recording > Global Recording Shortcuts...** lets you assign
keys to start or rehearse a checked setup, pause or resume, hide or show the
screen, mute or unmute the microphone, ask for status, and stop and save.
Nothing is assigned until you choose.

## Saving the recording

**File > Save recording as...** (**Ctrl+Shift+S**, or **F12**) opens the
standard Save As window. **Save as type** chooses the format and quality
together: WAV at 16 or 24 bits, FLAC, MP3 from 32 kbps for speech up to 320,
M4A, Opus, Ogg Vorbis, or MP4 as recorded for a take with a picture. A take with
separate tracks can be saved as one mixed file, a file per track, or both.

Saving runs in the background and ends with one sentence, such as "Saved
interview.mp3, MP3 64 kbps, 12 minutes." Capture remembers your folder and
format. **File > Save recording** (**Ctrl+S**) saves again where you saved last,
and **File > Save a copy...** writes another file. To stop a save, press
Escape or choose **File > Cancel save**; only the unfinished file is removed,
and closing during a save asks whether to stop it or keep going.

A take you have not saved is never lost by accident. Before closing, and before
recording another, Capture asks: Save, Don't Save or Cancel. Don't Save never
deletes the take. For sound-only recordings, the file format in Preferences
can be M4A, MP3, WAV, FLAC or Opus, and **Effects...** groups its choices into
two named groups your screen reader announces as you Tab into them.

## Checking what you recorded

**Recording > Check last recording...** (**Ctrl+Shift+F5**) reads the saved
file's check, looks at a few moments of the picture, and finds the words you
expect on screen, all on this computer. **Copy Report** copies the result for a
bug report. **View > Recording details** shows the setup and the last message,
**File > Open save folder** opens your recordings, and **Help > Repeat last
announcement** says Capture's last message again.

If you want a second opinion, the **AI** menu offers **Ask About a Moment...**
(**Ctrl+F5**), which asks an AI about one moment of the recording only after you
approve the exact picture and question. **Ask...** (**Ctrl+6**) asks about the
last check, and it answers with the AI you picked in **Choose Your AI...**
(**Ctrl+4**). One choice is the free AI the QUILL project hosts; you can also
use your own ChatGPT subscription or your own AI key. **Which AI Am I Using**
(**Ctrl+8**) tells you which one is active, and an Accounts and Usage submenu
holds the rest. In Safe Mode, or with AI turned off, nothing is sent.

## Going live

**Broadcast > Go live...** (**Ctrl+Alt+Shift+G**) sends your microphone,
programs, system sound or screen reader, each at its own level, to your Icecast
or SHOUTcast server. It is QUILL Studio's broadcasting, shared, so the window,
the check and every spoken sentence are the same in both apps, and a server's
password set up in one works in the other. Choose the microphone for the stream
in the live window. It is remembered by name, and if it is not connected, the
check stops rather than quietly using a different one.

You can send to several servers at once. Add servers or mounts under **Other
servers**, each with its own name, password, secure connection and, if you
like, its own sound quality, such as a small stream for phones beside the main
one. Each server has its own connection, so one that drops, or refuses its
password, costs only its own listeners, and Capture names it when it speaks
about it.

Your screen reader stays off the air. If a second screen reader is running, or
one starts during the show, system sound is silenced for listeners at once,
with a sentence saying why, until it closes. The check tells you which reader
is being kept out.

While you are live:

- **Hear the broadcast** (**Alt+Shift+H**) plays it on your headphones exactly
  as listeners hear it.
- **Who is listening** (**Ctrl+Alt+Shift+A**) gives the listener counts from
  each server.
- **Mute everything public** (**Ctrl+Alt+Shift+Z**) silences the stream while
  the saved copy keeps recording.
- **Stop the live broadcast** (**Ctrl+Alt+Shift+E**) ends the show.

Capture can keep a saved copy while you are live, as FLAC, WAV or MP3, in one
file or a new file every 15 to 120 minutes, written separately so a slow
connection never touches it. With Loudness on, the saved copy gets the same
loudness as the stream. Titles for listeners can be typed in the live window or
taken from a now-playing file your music player writes; they go to every
server and are listed with their times beside the saved copy.

Connections can be secure, and a check before you go live blocks the show if
something is wrong, naming each warning. You can privately test every server
first, you only count as on air once sound reaches a server, and a dropped
connection is retried with growing pauses. Recording and broadcasting happen
one at a time, and closing Capture while live asks first.

## Finding your way around

**Help > Guided Setup...** walks you to a first recording. **Help > Command
Palette...** (**Ctrl+Shift+P**) finds any action by name, **F1** gives help for
the window and the control you are on, and **File > Preferences...**
(**Ctrl+,**) lets you search by setting or browse by category. Announcements
from a menu wait until the menu has closed, so your screen reader no longer
cuts them off. If you turn on the tray menu, it gives you the recording status,
Check, Record checked setup, Pause, Hide, Mute, Stop and save, and Play last
file.

## Experimental: recording one window

Recording one window, all of one program's windows, or two windows side by side
is built, but it is off to begin with. Its whole purpose is to keep the rest of
your screen private, and that has not yet been checked on enough real Windows
computers and with every screen reader. If you would like to try it, turn on
**Offer recording one window or an app's windows** under **Experimental** in
Preferences. It never falls back to recording the whole screen. The user guide
lists what it promises and what Windows itself limits, such as menus being
separate windows.

## What still needs checking

Before QUILL Capture has a public release, several things need hands-on checks
on real computers: installed recording on 64-bit Windows, how JAWS, NVDA and
Narrator behave, the boundaries between programs' sound, hiding the picture
while live, global shortcuts arriving from other programs, the runtime setup,
the installer and the update downloads. Until then, this page makes no promise
of a release date, an installer or automatic updates.

## Try it from a Windows checkout

Run `run-quill-capture.bat` from the repository root. Its `--check` option
confirms that Capture can find FFmpeg and ffprobe without opening a window. The
instructions for building the installer and the portable ZIP are in the source
README. The portable edition keeps its settings, temporary files and default
recordings beside the program, in a folder called `data`.
