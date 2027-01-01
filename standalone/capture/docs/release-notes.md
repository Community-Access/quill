# QUILL Capture 1.0.0 release notes

QUILL Capture 1.0.0 is the first version. It is a small recorder for tutorials,
demos and voice notes, and a live broadcaster. It records your microphone, your
programs, your screen reader, your screen and your camera, in any mix you
choose. You do not need QUILL Studio or an account, and nothing leaves your
computer unless you go live or ask an AI.

Version 1.0.0 is not released yet. These notes describe what it does.

## Your first recording

### Guided Setup

Guided Setup opens the first time you start Capture, if you answer **Yes**. It is
always at **Help > Guided Setup**. Four short steps choose what to record, your
sources and your microphone, then make a five-second test.

### Four tabs, and only the buttons you need

**Ctrl+Tab** moves between **What to Record**, **Mix and Rehearse**, **Recordings**
and **Options**. **Alt+O** goes straight to Options. Buttons appear only when they
apply: **Stop and save** is there while you record, and **Play last file** once
there is a file.

### Record, and stop

Choose **Check** (Alt+C) to test your choices, then **Record** (Alt+D). Choose
**Stop and save** (Alt+T) at the end. You should hear that the file is saved, and
focus moves to **Play last file**, so Enter plays it.

## Choose what to record

### Programs and screen readers

**Sources**, on What to Record, lists programs by name, such as "Visual Studio
Code". NVDA, JAWS and Narrator are listed whenever they are running.

- **Space** includes or leaves out the row you are on. The row says so: "Zoom,
  Recorded, 2 of 3".
- Type in **Filter apps**, just before the list, to narrow it. Type "recorded" or
  "playing" to see only those.
- **Alt+Up** and **Alt+Down** move a source in the recording order. **Ctrl+I** says
  the whole order.
- The **Applications** key opens the row's menu, with level, track, stereo
  position, effects and **Start this app muted**.

### Screen and camera

Choose a display or the full desktop in **Screen source**. A display recording
includes notifications and anything else shown there. Choose a camera to record
it full frame, or as a small inset in the corner of a screen recording.
**Recording > Check Camera Framing** guides you, in words, to the centre.

To record sound only, choose **Audio only** in **Recording mode** on Options.

### Keep a setup for next time

**File > Save choices as preset** keeps your setup. Capture loads it for you to
review the next time it opens. It never starts a recording.

## Your microphone

### Choose it, and keep it

Check **Include microphone**, then choose one in **Microphone device**. **Windows
default microphone** says which one that is right now. Once a take starts, the
device does not change, even if Windows changes its default.

### Clean up your voice

**Microphone sound**, on Options, has gain, a rumble filter, a gate, a compressor
and a limiter. The rumble filter and limiter are on to begin with. You hear each
change at once, and it applies to recordings and broadcasts.

**Microphone channels** is for a two-input interface. Record both inputs mixed, or
only the one your microphone is plugged into.

### Hear yourself

**Mix > Hear my microphone** plays your microphone to you. Use headphones, or it
will howl.

### Hide devices you never use

In **File > Preferences**, **Devices**, **Manage hidden devices** hides a
microphone or camera in Capture only.

## Mix each source

### Sources being recorded

The list at the top of **Mix and Rehearse** has a row for every source, and reads
its level, stereo position, track and effects. The controls after it change the
row you chose:

- **Level** (Alt+L), from 0 to 200 percent
- **Stereo position** (Alt+P), from full left to full right
- **Track** (Alt+T)
- **Effects** (Alt+E)

### Effects for each source

Compression, a gate, a bass cut and a limiter are heard while you rehearse and
recorded as they sound. Equalization, a de-esser, noise reduction, hum removal
and loudness are applied when the recording is saved.

### Separate tracks

For a multitrack editor, choose **Separate tracks**, or **Both**, in **File >
Preferences**, **File format**, **Sound tracks**. Each track is a WAV file beside
the recording. They all start together and are the same length, so they line up.

### Hear the mix before you record

**Ctrl+F8** rehearses the mix on your headphones while you change it, and
**Ctrl+Shift+F8** stops. **Recording > Five-second rehearsal** makes a short file
instead, with the picture too. Play it with **Play last file**, and delete it with
**Discard last rehearsal**.

## While you record

### Warnings

Capture tells you once when the microphone sends nothing for three seconds, and
once more when sound returns. It does the same for a black or frozen picture. A
desktop that is simply still is not called frozen.

### Ask what is being recorded

**Alt+Shift+A** says the microphone and each program, and whether its sound is
reaching the recording. **F6** opens the status bar. Its **Time** cell shows how
long you have been recording, and never reads itself out.

### Mark a moment

**Ctrl+Alt+Shift+B** marks a place to find again. The marks are saved in a CUE
sheet beside the recording, and QUILL Studio can use them as chapters.

### Private moments

**Hide screen** (Alt+N) records black instead of your screen. The camera and sound
carry on. **Mute microphone** (Alt+M) is separate, and **Alt+Shift+M** mutes every
program but not the microphone. **Pause** (Alt+U) leaves out picture and sound
until you resume.

### Control it from another program

**Recording > Global Recording Shortcuts** gives keys to start, rehearse, pause,
hide, mute, mark, stop and ask for the status, from any program. None are set
until you choose them. Capture can also sit in the system tray, where its menu
has the same commands.

## Save the recording

### Your name, folder and format

Press **Ctrl+Shift+S** or **F12** for **File > Save recording as**. **Save as type**
sets the format and quality together:

- WAV, 16 or 24-bit
- FLAC
- MP3, from 32 kbps for speech up to 320
- M4A, Opus or Ogg Vorbis
- MP4, as recorded, when there is a picture

When it is done, Capture says one sentence, such as "Saved interview.mp3, MP3 64
kbps, 12 minutes." **Ctrl+S** saves again in the same place. **Escape** stops a
save and removes only the unfinished file.

### A take you have not saved

Before it closes, or records another take, Capture asks: **Save**, **Don't Save**
or **Cancel**. **Don't Save** does not delete the take. It stays in the recordings
folder.

### Edit it, or go again

After a take, **Edit in Studio** (Alt+S) opens it in QUILL Studio, if you have it.
**Record again** (Alt+G) makes another take with the same choices.

## Check what you recorded

### On your computer

**Ctrl+Shift+F5** opens **Check last recording**. It says whether the file has the
picture and sound you chose, looks at a few moments of the picture, and finds the
words you expect on screen. Nothing is sent. **Copy Report** copies the result.

### With an AI, if you want

**Ctrl+F5** asks an AI about one moment of the picture. Capture shows you the exact
picture details and question first, and sends nothing until you choose Yes. This
needs your ChatGPT plan or your own AI key. **Ctrl+6** asks about the last check,
without the picture or the recording.

In Safe Mode, or with AI turned off, nothing is sent.

## Go live

Press **Ctrl+Alt+Shift+G** for **Broadcast > Go live**. Capture sends your
microphone, programs and system sound to your own Icecast or SHOUTcast server,
each at its own level. It uses the same window as QUILL Studio, and a server's
password saved in one works in the other. You can record or broadcast, but not
both at once.

### Check before you go on air

**Check** (Alt+K) lists what listeners will hear, and anything that is wrong. **Test
the connection** (Alt+O) tries each server without anyone hearing. Capture says
"On air" only once sound is reaching a server, and tries again if a connection
drops.

### Several servers at once

Add more under **Other servers**, each with its own name, password and sound
quality, such as a smaller stream for phones. If one drops, the others carry on,
and Capture names the one with the problem.

### Your screen reader stays off the air

System sound leaves your screen reader out. If a second screen reader starts,
system sound goes silent for listeners until it closes, and Capture says why. You
can put your screen reader in on purpose; Capture asks first.

### While you are live

- **Alt+Shift+H** lets you hear what listeners hear, on headphones.
- **Ctrl+Alt+Shift+A** says how many people are listening.
- **Ctrl+Alt+Shift+Z** mutes everything public. Press it again for sound.
- **Ctrl+Alt+Shift+E** ends the show.

### Keep a copy, and send titles

**Save a copy of the show on this computer** writes FLAC, WAV or MP3, as one file or
a new one every 15 to 120 minutes. Muting the stream does not mute the copy. Type
the title listeners see in the live window, or let Capture read it from a text
file your music player writes.

## Find your way around

- **F1** says what the control you are on does, and what the window is for.
- **Ctrl+Shift+P** finds any command by name.
- **Ctrl+,** opens Preferences, where you can search for a setting.
- **Help > Repeat last announcement** says the last message again.

## Record one window (experimental)

Capture can record one window, all of one program's windows, or two windows side
by side, and nothing else on your screen. We have not yet tested this on enough
computers to promise that it keeps the rest private, so it is off to begin with.

To try it, open **File > Preferences**, go to **Experimental** and check **Offer
recording one window or an app's windows**. Do not use it near anything private
yet. If a window cannot give its own picture, Capture stops. It never records the
whole screen instead.

## The portable edition

The portable edition keeps its settings, temporary files and recordings in a
folder called `data`, beside the program.

## More help

The [user guide](userguide.html) has the steps for everything here, and the
[keyboard reference](keyboard-reference.html) lists every key. If you get stuck,
write to support@community-access.org.
