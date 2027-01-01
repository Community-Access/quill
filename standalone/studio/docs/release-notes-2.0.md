# QUILL Studio 2.0.0 - Release Notes

QUILL Studio 2.0 has not been released yet. These notes describe what will be
in it.

Picture a teacher who cannot see her screen, about to record a lesson for her
students. She wants them to see the browser and hear it, and to hear her
explain each step. She does not want them to hear her screen reader chattering
underneath, and she has no way to glance at a preview to check that her face is
in the camera's corner. Until now that recording meant a second person, or a
lot of hoping.

QUILL Studio 2.0 is built for her. She sets the recording up from lists and
check boxes, hears one spoken summary of exactly what will be captured, and
after she presses Stop, Studio opens the file again and tells her what is
really in it. Her screen reader stays out of the recording unless she invites
it in. That one idea, that you should never have to guess what you made, runs
through the whole release.

## Start here

If you only read one part of these notes, read this one. QUILL Studio 2.0
brings:

- **A new name.** QUILL Audio Studio is now QUILL Studio, and an installed copy
  upgrades in place.
- **Recording what you show.** Record the screen, your camera, the sound of the
  program you are demonstrating, and your microphone, each one your choice,
  checked before you start and again when you finish.
- **Broadcasting live** to your own Icecast or SHOUTcast server, with an
  emergency mute that silences listeners at once.
- **A mixer for the sound you hear**, so a browser can play on the speakers
  while your screen reader stays in your headset.
- **Screenshots and AI help with pictures**, every request approved by you
  before anything is sent.
- **Descriptions for a whole folder of pictures**, and a description you can keep
  inside a copy of each photo.
- **Captions, transcripts and chapters** made on your computer, including a
  speech engine that never invents words out of silence.
- **New English voices** to narrate with, downloaded only when you ask, and
  narration made for you by Scribe for Documents.
- **Quicker installs and one-click updates**, through the runtime every
  QuillVille app shares.

Each of these has its own chapter below, in that order, followed by the fixes
and the things worth knowing before you begin.

## A new name: QUILL Studio

QUILL Audio Studio is now **QUILL Studio**. The window, the tray, the wizard,
the installer and the shortcuts all use the new name. Nothing else moves: an
installed copy upgrades in place, your books, voices and settings stay where
they are, and the old command-line name still works.

Studio 2.0 follows Audio Studio 1.0. A build that was once numbered 2.2 was
never published, and it became 2.0 with the new name. Studio shares its runtime
with the other QuillVille apps, but each app keeps its own version number.

## Record a demonstration

**Capture > Record a demonstration...** (Ctrl+Alt+Shift+V) records what you
are showing, and lets people hear only what you choose. You build the recording
from two check boxes, Include the screen picture and Include the camera picture,
and a list of sound sources. That covers the screen alone, the screen with your
camera in a corner, the camera alone, or sound only. A sound-only recording is
saved as M4A, MP3, WAV, FLAC or Opus. A video with no sound gets a silent
soundtrack by default, because some websites refuse a video without one.

You choose a named window, one display or the whole desktop, at 15, 24, 30 or
60 frames a second, optionally scaled to 1080p or 720p, with or without the
mouse pointer, and Studio counts you in aloud before it starts.

### Your screen reader stays private

Each program's sound is recorded straight from that program, so the browser
you are demonstrating is recorded without your screen reader. System sound can
be recorded with the screen reader left out, too. Screen reader speech is a
separate source of its own: it starts left out, and Studio asks before it goes
in.

Every sound is your choice: the program you are demonstrating, system sound,
any other program, everything on one sound card, your microphone and your
screen reader. Each is in or out, with its own level from minus 60 to plus 12
decibels, and each can also be kept as its own WAV file for editing later. The
microphone starts left out every time, so you never broadcast a cough by
accident. The **Microphone sound** button, just after Microphone channels,
offers gain, a rumble filter, a gate, a compressor and a limiter; the rumble
filter and limiter start switched on. It is the same window QUILL Capture uses,
and it shapes your voice in recordings and broadcasts alike.

### The camera, framed for you

Put your camera in any corner, at the size you choose. **Check camera
framing** (Ctrl+Alt+Shift+C) tells you as you move whether your face is in
view and which way to move, using the face detection built into Windows, on
your own computer. During a recording Studio can tell you when your face leaves
the picture. If the face detector stops answering, Studio replaces it, and if
it has to give up, it says so out loud rather than going quiet.

### One spoken check before you start

While you record, Studio keeps the computer awake and turns on Do Not Disturb,
so nothing sleeps and no notification slides into the picture or the sound.
Both are put back exactly as they were afterwards, even after a crash.

Before you begin, **Check** takes a trial picture, records three seconds to see
whether the computer keeps up, opens each sound source, and looks at the
camera, the folder, free space, the battery and any Windows Update restart that
is waiting. Then it tells you, in one summary, what will be recorded, which
sounds are in, which are left out, and every problem it found, each marked
Stop or Warn. It even catches a microphone that Windows privacy settings have
silenced. If you want to be sure, **Record a quick test** makes a rehearsal of
5 seconds to 10 minutes with exactly these settings, checks it, plays it to
you, and then deletes it.

### While you record

Pause, add a marker, mute the microphone, hear a spoken status, or stop in an
emergency and discard, from the Capture menu, the tray icon's menu, or
system-wide keys you assign. The Recording status window never takes focus, and
it can stay visible to magnifiers and screen sharing. If something goes wrong
(a window closes, a program or your screen reader quits, a microphone is
unplugged, a display changes, the camera stops, or the disk runs low), you hear
about it once, and the moment is marked in the recording. Studio never swaps in
a different microphone behind your back.

Studio records in short pieces, so nothing is lost if Studio or the computer
stops. **Recover unfinished recordings** (Ctrl+Alt+Shift+N) finishes and checks
whatever was recorded.

### When you press Stop

The finished file is opened again and checked on its own: its streams, its
length, its frame count, clean playback at the start, middle and end, any black
stretches, and whether each sound source is really there. You hear one
sentence, and the result is Verified, Needs review or Failed. A readable report
and a JSON report are saved beside the video, and your markers are saved as a
CUE sheet too, which the Chapter Workbench offers as chapters.

From the result window you can make SRT and VTT captions and a plain
transcript on your computer, with the speech recognition you already use.
Nothing is sent anywhere.

## Broadcast live to Icecast or SHOUTcast

**Capture > Broadcast live...** (Ctrl+Alt+Shift+G) streams a show to your own
Icecast or SHOUTcast server. Quality is chosen in plain words, Speech, Talk and
music, or Music, with Custom there when you want to pick the format (MP3, AAC,
Ogg Vorbis, Ogg Opus or FLAC), the bit rate, stereo or mono, and the sample
rate. Loudness can hold the stream steady at talk, music or broadcast level.

What listeners hear is up to you, separately from any recording. Choose the
**Microphone for the stream** (remembered by name, and never swapped for
another), system sound without the screen reader, the screen reader's speech,
and any program, each with its own level. Everything starts left out, and
Studio's own sounds never reach listeners. If a second screen reader starts
during the show, system sound is silenced for listeners until it closes, and
the check names which reader is being kept out.

Fill in the show's title, description, genre, website and public listing, and
change the Now playing title while you are live, or let Studio pick up titles
from a now-playing file your music player writes. Before you go on air,
**Check** says where the stream goes, what is in it, and every problem,
including an upload speed too slow for the quality you chose, and **Test the
connection** tries your address and password privately with two seconds of
silence.

Once you are live, **Mute everything public** (Ctrl+Alt+Shift+Z) gives
listeners silence at once without disconnecting, and **Stop the live
broadcast** (Ctrl+Alt+Shift+E) ends the show. Both can also be system-wide keys.
**Hear the broadcast** (Alt+Shift+H) plays exactly what listeners hear into
your headphones, and **Who is listening** (Ctrl+Alt+Shift+A) reads each
server's public listener count. If the connection drops, you hear about it once
and Studio retries by itself.

You can send the same show to several servers at once under **Other servers**,
each with its own spoken name, password, secure connection and, if you like,
its own quality, such as a small stream for phones beside the main one. A
server that drops or refuses its password costs only its own listeners. If you
want a copy of the show, Studio saves one on your computer as FLAC, WAV or MP3,
in one file or a new file every 15 to 120 minutes, with a list of every title
and when it played. Muting the public no longer silences that copy, and with
Loudness on the copy matches the stream. Your password is kept in Windows
Credential Manager, never in settings or logs.

QUILL Capture has the same Broadcast live, on the same keys, with the same
saved passwords.

## The Studio Mixer, and sound where you want it

**Capture > Studio Mixer...** (Ctrl+Alt+Shift+M) is one window for the sound
you hear. The Programs tab lists every program playing sound: mute one with
Space, set its volume from 0 to 100 percent, or move it to another sound card
the way Windows Settings does. Send a browser to the speakers while your screen
reader stays in your headset. The Devices tab sets the default and
communications devices, and a microphone's recording level and mute.

Studio's own sounds have a place of their own, too. The **App Sounds Play
On...** button in **Studio > Preferences...** (Ctrl+,) sends them to the system
default, to any sound card or headset by name, or nowhere. **Alt+Shift+M**
turns them off and back on where they were, and **Studio > App Sounds** shows a
check mark while they are on. Your screen reader is never moved.

If you use a professional audio interface with an ASIO driver, Studio can now
use it as a microphone with the lowest delay. Turn on **Use ASIO sound cards**
in Preferences and restart Studio. It is off until you choose it.

## Screenshots and the Screenshot Inspector

The new **Capture** menu brings screenshots into Studio, and none of it needs
AI. **Capture screen** (Ctrl+Alt+Shift+S) lists the windows you would see in
Alt+Tab, by title, so the list stays short enough to read. In its advanced
options, **Show all windows** adds tool and helper windows, and **Window
properties...** gives you the details behind each one. You can also take the active window
(Ctrl+Alt+Shift+F5) or the whole desktop (Ctrl+Alt+Shift+F6) straight away,
and **Capture global hotkeys...** (Ctrl+Alt+Shift+H) lets you choose keys that
work from any program. The Studio Wizard (Ctrl+N) has a Capture journey too.

The **Screenshot Inspector** (Ctrl+Alt+Shift+I) reads the text in a picture on
your computer, with no key and nothing sent. When you want more, **Ask AI** and
**Suggest alt text** send the picture to a picture-capable service under **My
own key**, which needs a billing-enabled API key; those charges are separate
from any chat subscription. Before anything goes, you review the picture, where
it is going and what you asked, and **No** is the default answer. Whatever is
in the picture is visible to the service that receives it. Automatic inspection
of future screenshots is off until you approve it separately, and Studio says
once, not with every screenshot, when it is paused. Turn it off before you
capture anything private.

## Ask, describe and make pictures with AI

Studio now has the family's **AI** menu. **Ask...** (Ctrl+6) answers on the AI
you choose in **Choose Your AI...** (Ctrl+4). One of the choices is the free AI
the QUILL project hosts; others are your own ChatGPT plan or your own API key.
**Which AI Am I Using** (Ctrl+8) tells you which one is answering. **Describe a
Picture** (Ctrl+F5) and its neighbours need a connection that can see pictures,
and **Recording Pre-flight Check** (Ctrl+3) needs an AI that can carry out a
task; the menu says so beside each one.

**Capture > Ask AI questions about a video...** (Ctrl+Alt+Shift+K) asks about
the whole video or a stretch you choose. Studio lays out 4 to 16 frames as one
picture with each frame's time written on it, adds the transcript of that
stretch when there are captions, and opens the same conversation window as the
Screenshot Inspector, under the same approval. Answers cite the frame times
they rely on. Studio draws fewer, bigger frames, labels their times clearly,
and asks the AI to say when text is too small to read rather than guess.

**Capture > New picture with AI...** (Ctrl+Alt+Shift+J) makes a picture from
your words with a supported image service and a billing-enabled API key.
Choose **Inspect selected version** to review a result on your computer, or
**Revise this copy** to ask for changes; each revision becomes a new version,
and each one asks for your approval before it is sent.

**Capture > Make a YouTube video from a picture and sound...**
(Ctrl+Alt+Shift+Y) turns a recording or any audio file into a video YouTube
accepts, with your picture for the whole length. Choose YouTube, square,
vertical or the picture's own size, a slow zoom, and a sound wave along the
bottom. A recording's markers become YouTube chapters, and a text file beside
the video holds the title and a description with chapter times, ready to
paste.

### Describe a folder, or what is in front of the camera

**AI > Describe a Folder...** (Ctrl+Shift+F5) describes every picture in a
folder and opens the descriptions as one document in QUILL, with a heading for
each picture. Before anything is sent, one question says how many pictures will
go and who receives them. If you stop, the next run carries on where you left
off. Correct a description in that document, save it, and Studio keeps your
words.

- **Describe Again** (Ctrl+Alt+F5) adds another description in a different
  style, and keeps the first.
- **Save Described Copies** (Ctrl+Alt+F6) puts each description inside a copy of
  its picture. Your own pictures are never changed.
- **Copy Picture with Description** (Ctrl+Shift+F6) copies a picture with its
  description as alt text, ready to paste into Word or an email.
- **Describe from Camera** (Ctrl+Alt+C) reads a letter, a label or a packet you
  hold up. Studio asks every time before the camera turns on.
- **Check AI Description** (Alt+Shift+F3) sends one sample picture, to tell you
  whether the AI you chose can describe pictures at all.

### Let an AI watch or write for you

**Start Watching for Changes** (Ctrl+F9) tells you when something on screen
changes, such as an installer finishing. **Stop Watching for Changes** is
Ctrl+Shift+F9. **Narrate a Recording...** (Ctrl+Shift+3) writes up what is seen
and said in a video, for you to read before it is saved. If you go to another
program while an AI task runs, **AI Task Notifications...** in Preferences can
have Windows tell you when it needs you. It is off until you turn it on.

Several of these ideas came from Kelly Ford's Quick Describe, a free,
open-source app that describes the screen with Windows' own AI, and from the
lessons Kelly has shared so openly. Thank you, Kelly, for the ideas and for all
you give to the community.

## Captions, transcripts and chapters

**Voices > Generate Captions (Offline)...** (Ctrl+Shift+C) uses the same local
speech models as QUILL, and respects the model you chose. Review your models
with **Voices > Manage Speech Models...** (Ctrl+Shift+M). WebVTT captions keep
the times and speaker names you supplied, and when you save beside a recording,
existing files stay where they are and Studio tells you each new file's name.

Whisper, the engine much offline transcription runs on, has one famous flaw:
fed silence, it sometimes invents text, so a pause can come back as a phantom
"thank you" that nobody said. Studio now offers **Parakeet 3**, an NVIDIA model
that only writes down words it actually heard, so silence produces nothing.
That matters for exactly what a studio transcribes: long recordings full of
pauses. It covers 25 languages, detects which one is being spoken, runs on any
ordinary processor with no graphics card, and is about a 650 MB download from
the same model manager as every other engine. Every engine and model there now
states what it can do in plain words before you download, such as "detects the
spoken language; never invents text from silence".

Two quieter helpers go with it. Studio trims the silent lead-in and tail from
captured audio before any engine hears it, and your custom vocabulary of names,
product words and jargon is matched into finished transcripts, so a name the
engine mangles still comes back spelled your way.

When a recording needs chapters, **Studio > Find Chapters in a Recording...**
(Ctrl+Shift+R) opens any MP3, M4A or M4B, a lecture or a meeting as much as a
book, in the Chapter Workbench and starts proposing chapters from its
silences. Proposals are titled "Proposed chapter 1", "Proposed chapter 2" and
so on, so a guess is never mistaken for a real title. If the recording already
has chapters, Studio asks whether to keep them and add only new boundaries
(the default) or replace them; nothing is replaced silently. Press the button
again, now called **Stop proposing chapters**, to stop.

## New English voices for narration

Studio keeps its local speech engine, and now offers **Phonon** English voices
as well: a one-time download of about 75 MB for the model and 37 English
voices. Open **Voices > Speech Hub (Voices and Engines)...** (Ctrl+Shift+H),
choose **Phonon** on **Speech (Offline)**, and press **Enter** in Voices.
**No** keeps your current voice; **Yes** fetches the files from Gradium on
huggingface.co. No account is needed, and your text and recordings stay on
your computer. If you already have a copy, it works as before.

While the voices download, you can keep using the system voice.
**Help > Progress...** (Ctrl+Shift+PageUp) lets you stop or retry the download,
and **Say Progress** (Ctrl+Shift+PageDown) reads its status. Once downloaded,
the voices work offline. If you are in another program when a download
finishes, Windows can show the result as a notification; choose it to go
straight to that download in Progress. Quiet Hours can hold back a success, but
a failure always reaches you.

### Narration from Scribe for Documents

**Studio > Narration from Scribe for Documents...** (Alt+Shift+F6) sends a
document to Scribe for Documents, a service from Pneuma Solutions, and brings
back an MP3 and a DAISY book. Studio writes the document's headings into the MP3
as chapters, and you can open it in the Chapter Workbench. You use your own
Scribe account and pay Scribe for your own pages. Nothing is sent until you
press **Send and Convert**.

The default chapter transition is now an original page-turn-like sound made
for QUILL. You can still choose your own.

## Editing and converting audio

**Voices > Copy Sections...** (Ctrl+Shift+S) lets you keep the good parts of a
recording while you listen. Mark where a piece starts and ends, hear exactly
what you marked, add it to the list, and go and find the next one. Four quotes
from a long interview, or six songs from a four-hour broadcast, become one new
file in the order you choose, or go on the end of a file you already have. The
original is never changed.

**Voices > Convert Audio...** (Ctrl+Shift+V) changes audio between formats
(MP3, M4A and M4B, Opus, Ogg, FLAC, WAV, AAC and more) and pulls the sound out
of video files along the way. It uses the FFmpeg Studio already has, so
nothing new is installed, nothing is uploaded, and it works in Safe Mode. Build
a queue of files and whole folders, pick a destination, and choose one of ten
presets: Just convert, MP3 at 320, 192 or 128 kbps, Podcast, Audiobook M4B,
Voice memo, Web voice (Opus), Archival (FLAC), and Hearing-aid mono. The
format list only offers what your copy of FFmpeg can really make, so a long
batch never fails halfway for a missing piece. Several files convert at once
in the background, Cancel really cancels, and the spoken summary at the end
names any file that failed rather than quietly reporting success.

When you want more control, the Advanced panel offers loudness normalization
to audiobook (ACX) or podcast level, gain, a high-pass filter, silence
trimming, tempo that keeps the pitch, a compressor, a night-mode leveler,
fades in and out, and a safety limiter. It changes nothing until you ask.

**Voices > Convert from URL...** (Ctrl+Shift+L) takes a link from YouTube or
one of the many other sites the downloader supports, fetches the audio, and
drops it straight into the converter. The downloader is not included with
Studio: it installs when you first need it, after a one-time consent and rights
notice, and the whole feature is unavailable in Safe Mode.

**WordPress > Post an Episode to WordPress...** (Ctrl+Shift+W) uploads a finished
recording to your own site and writes a draft post with a player, the chapters
and the transcript. Nothing is published until you publish the draft yourself,
in QUILL.

If you polish your sound with Auphonic, **Book Tools > Process with Auphonic in
Quill Converter...** (Alt+Shift+Q) hands the file over. A result whose name is
already in the folder is saved beside it rather than over it, a cancelled
download leaves nothing half written, and long recordings travel a piece at a
time. Studio and Quill Converter share one Auphonic token, so you enter it
once.

## Listening comfortably

The player's sliders now move the way most people expect, in every Quill app.
Up and Page Up raise Position and Volume, Down and Page Down lower them, Home
is the top of a volume slider and End the bottom. If you prefer the keys a
standard Windows slider uses, choose **Slider Keys...** in Preferences and pick
**As Windows sliders**. Right is always more and Left less, each press tells
your screen reader the new value, and Ctrl+Up and Ctrl+Down, the volume keys
that work from anywhere in the apps that have them, are unchanged.

The **Speed** choice now runs from a quarter of normal speed to five times, a
quarter step at a time, with the voice kept at its own pitch. To go further,
**Fastest Speed...** in Preferences allows anything up to 100 times, and
**Speed Steps...** beside it chooses how far the speed keys move. Both of
these, like Slider Keys, are one choice for every Quill app at once.

## Staying oriented

Studio's status bar is now something you can read. Press **F6** to move into
it, Left and Right to move between its cells (Activity, Progress, Sleep timer,
Your books and Time), Enter to act on the one you are on, and Escape or F6
again to leave. The Progress cell follows a narration or build as it runs,
with the percentage, how many files are done and the current step, and Studio
writes the same words into its tray tooltip, so an overnight narration stays
easy to check with the window tucked away. **View > Show Status Bar**
(Ctrl+Alt+B) turns the bar on or off and remembers your choice.

**Help > Activity...** (Shift+F9) keeps recent results, including speech model
downloads, even after a restart. To forget a saved download record, select it
in Progress and choose **Forget**; the installed files stay.

Everything Studio says now reaches your braille display too. Braille is
written at the same moment as speech, so no message is left out, and a braille
problem never costs you the speech. Messages are never cut short to fit the
display, an identical message within two seconds is not written twice, and a
quick burst of messages settles on the newest rather than flickering past;
errors always come straight through. Studio shares these settings with QUILL,
so the braille style, how long a repeated message is held back, whether errors
stay on the display, and which messages interrupt speech can be set once, in
QUILL, for both.

A few more comforts round it out. Text stays sharp at 125, 150 and 200
percent display scaling and across monitors with different scaling. Controls
that had no spoken name, in Convert Audio, the wizard's summary and the
translated speech export, now have one. **View > Library Window...**
(Ctrl+Alt+Y) is where you browse and manage your books, so the main window can
stay quiet, and **Studio > Minimize to Tray** (Ctrl+Alt+T) tucks Studio away
without closing it. Leaving Preferences updates the status line without
speaking over you. **Help > What's New** (Ctrl+Shift+F1) opens what is new in this version, and
**Help > Changelog** (Alt+Shift+F12) lists every change. In the Library Window,
F2 renames one of your folders and Delete removes it, without removing any
book. The user guide now explains the speech recognition engines and how to download
them, with a keyboard reference that matches the menus: Alt+V is View and
Alt+I is Voices.

## Installing and updating

Every Quill app now shares one engine, the **QuillVille Runtime**, installed
once for your Windows account and used by all of them. Install it with any
Quill app, and every app you add afterwards starts straight away instead of
bringing its own copy of everything. The runtime stays as long as any app
still needs it, so removing one app never leaves another unable to start. The
same care applies to FFmpeg and the other parts the apps share.

Studio comes as two downloads. The **portable** zip runs from a USB stick with
no installation and no internet, and carries the offline speech and
text-to-speech engines with it. The **installer** adds the shared runtime if
it is not already there, then Studio, and lets you choose Full, Compact (the
program without the bundled documentation), or Custom. The small "Lite"
installer and "Companion" zip from earlier test builds are gone: take the
installer or the portable zip instead.

Studio now starts through a small program of its own. Earlier versions used a
renamed copy of Python's launcher, which some antivirus tools mistook for a
threat, so those warnings should be much rarer. Piper voices now come from the
project's own mirror.

When an update is ready, choose **Download**, then **Install and restart
now**. Studio applies it itself and starts again with every setting, voice and
book position kept. **Help > Check for Updates...** (Ctrl+Alt+U) finds Studio's
own download among the family's releases, so an update to Quill Radio is never
mistaken for one to Studio.

And Studio finally has a face of its own. It used to share Quill Radio's
icon, file for file, so several different apps looked identical in the
taskbar and the notification area. Every app in the family now has its own
picture on the family's rounded tile. Studio's is three waveform bars on a dark
slate tile, drawn with real gaps between them so it still reads as a waveform
at the tiny size the notification area uses.

## Fixed

**Alt+B opens the Book Tools menu again.** A button on the main window had
claimed the same key, so Alt+B started a new book instead.

**Edit a Book opens again.** It had stopped with an error before its window
appeared. It opens now, and **Sleep Timer** (Ctrl+Shift+T) and **Play Queue**
(Ctrl+Shift+Q) work inside it.

**Resume Last Book on Launch is now Ctrl+Alt+F10.** Its old key was also Quill
Radio's system-wide show and hide key, so with Radio running it never fired.

**Kokoro narration no longer stops partway through on a portable copy.** A
long, dense passage could overflow what the voice can take at once, and the
portable copy then said "Kokoro voices need one more component", for a
component you already had, 29 chapters into a run. Studio now splits that
passage safely and carries on, translated editions included. If a passage
truly cannot be spoken, the message names the real cause and where the report
is.

## Good to know before you start

**Some things have not been tried with real equipment yet.** Recording with a
real microphone and camera, face detection with a person in front of the
camera, a live Icecast or SHOUTcast server, a real AI picture request, a
ChatGPT plan answering about a picture, and full passes with JAWS, NVDA,
Narrator and braille displays are all still to come. If something does not
behave as these notes say, please tell us.

**A window recording records that part of the screen.** A window that covers
it is recorded too, and if you move the window, the recording does not follow
it.

**Windows SmartScreen may warn the first time you run Studio.** Choose "More
info", then "Run anyway".

**Windows first, with macOS support.** SAPI 5 and DECtalk are Windows engines,
and saved secrets use Windows Credential Manager. On other systems those fields
work for the session but are not kept.

**DECtalk is no longer included.** QUILL does not download or pass on DECtalk
while its terms for sharing are unclear. A copy you installed yourself still
works.

**Quillins are not here yet.** QUILL's small add-ons run in QUILL, Quill Radio
and QUILL Cast, but not in Studio so far.

**About the shared runtime's licence.** Installed Studio uses the shared
QuillVille Runtime, which includes PyMuPDF 1.28.2 under the AGPL-3.0 licence
through GLOW. Studio does not itself offer GLOW. The exact source of PyMuPDF,
and of every other GPL part, is published with each release, and the portable
package leaves it out.
