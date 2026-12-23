# Quill Converter 1.0.0 Release Notes

*Version 1.0.0, the first public release, which is being prepared now. Help >
About shows the exact build you have.*

A podcaster finishes an interview at midnight. The recording is a two-hour WAV
file, far too big to send, and the guest's voice has a low hum running under
every word. She knows what she wants: a small MP3, the hum gone, chapters at
each new question. What she does not want is to upload the file to a website,
sit through an advertisement and trust a stranger with her recording, or fight
a program whose every button is unlabeled to her screen reader.

Quill Converter is built for that midnight. It runs entirely on your own
computer, it was made for screen readers from the first line, and it converts
video as well as sound. She chooses MP3, picks **Remove electrical hum**,
listens to fifteen seconds to be sure, asks for chapters at the pauses, and
presses **Ctrl+Enter**. Progress is spoken as it goes, and when it finishes she
hears where the new file went.

## Start here

This is Quill Converter's first public release. It began as a small audio
converter, and the months since went into making it the converter we wanted to
hand people. Here is what you will find, with a chapter for each further down.

- **Hear it before you commit.** Effects are named for the problem they solve,
  and **Ctrl+P** plays fifteen seconds exactly as the result will sound.
- **Convert from wherever you are.** Right-click files in File Explorer, paste
  them into the queue, or paste a link to a video, a playlist or a channel.
- **Sound and video, 82 formats in and 34 out**, each one telling you what it
  is for.
- **Chapters that survive**, plus a Chapter Workbench to hear, name and move
  them, and commands to join and split recordings.
- **Check one frame of a video** before you convert it, and save a safe,
  described copy of it.
- **Reasons, not error codes.** When something fails, you hear why, in a
  sentence, and what to try next.

## Try this first

1. Open Quill Converter. With nothing queued, focus starts on a Getting started
   line that says how to add files. Once files are queued, it opens on the list
   of files to convert.
2. Press **Alt+A** to add a recording, or copy one in File Explorer and press
   **Ctrl+V** here.
3. Press **Alt+T** and arrow through **Convert to**. Each format tells you what
   it is for. MP3 plays everywhere, so it is a good first choice.
4. Press **Alt+E**, choose **Clean up speech**, and press **Ctrl+P** to hear
   fifteen seconds exactly as the result will sound. **Ctrl+Alt+O** plays the
   same fifteen seconds as they are now, so you can compare.
5. Press **Ctrl+Enter**. Progress is spoken as it goes, and the new file lands
   in a folder called Converted beside the original. Your original is never
   changed.
6. Press **F1** on anything you are unsure of. It tells you what the window is
   for and what that control does.

## Getting files into the queue

The fastest way to convert a file is from where you already are. The installer
adds **Convert with Quill Converter** to the File Explorer right-click menu for
every sound and video type the app reads. It is checked by default, applies to
your Windows account only, and the uninstaller removes it. Select fifty files,
choose it once, and all fifty arrive in one window, in one queue, rather than
fifty windows or one file and forty-nine lost.

Inside the app, you can paste files you copied in File Explorer with
**Ctrl+V**, drop them on the list, reorder them with **Alt+Up** and
**Alt+Down**, and clear the queue with **Ctrl+Shift+Delete**. The Applications
key or **Shift+F10** on a file offers File Properties, Remove from Queue, Move
Up and Move Down.

### From a link

Paste a link into **Convert from URL** (**Ctrl+U**). One video downloads its
sound. A playlist asks whether you want all of it or just the first few. A
YouTube channel asks which section you want (videos, Shorts or live streams),
how many of the newest, and from how recently. Every video's sound joins the
queue in order, numbered and tagged as one album with track numbers, ready for
**Ctrl+Enter**. Or use Join into One File, and a lecture series becomes one
audiobook with a chapter per video.

Paste the same link next week and only the new videos download. A private or
removed video is listed in the report instead of stopping the rest, and Stop
works in the middle of a download just as it does everywhere else.

### Know what is inside a file

**File Properties** (**Alt+Enter**) tells you what is inside a file in plain
words before you convert it: its length, its tracks and their languages, its
cover art and its chapters. It ends with the drive the file is on and how much
room is left there. **Edit Tags** (**Ctrl+T**) opens a full tag editor right
inside Quill Converter: every tag of an MP3, M4A, M4B or MP4 file over five
pages, cover art included.

## Choosing what to make

Quill Converter writes 25 sound formats and 9 video formats, and it reads 82
file types: everyday audio, lossless and archival formats such as WavPack, APE
and DSD, film sound such as AC-3 and DTS, phone formats such as AMR, older
formats such as RealAudio and Musepack, tracker music, and 30 kinds of video
file.

Each format is spoken with what it is for, so you choose by purpose rather than
by acronym. M4B, for instance, is announced as the audiobook format that
remembers your place in book players. The list only offers formats the
converter can really write, so a hundred-file batch never stops halfway because
something was missing.

Some formats are fussy, and that is now the converter's problem instead of
yours. A format that only accepts certain sample rates, such as AC-3, MP2,
Opus or AMR, gets the nearest rate it accepts. AMR is made mono. Lossless
formats simply ignore a bit rate that means nothing to them.

### Video

Converting a video to a sound format keeps its sound. Converting it to a video
format keeps it a video: MP4 (H.264 or H.265), MKV, WebM, MOV, AVI, WMV, MPEG-2
or Ogg Theora. The video presets are named for the result rather than the
settings behind it: **Same quality**, **Phones and the web, up to 1080p**,
**Smaller file, up to 720p**, **Smallest file, up to 480p**, and **Change the
container only**, which copies the picture and sound untouched in seconds.

H.264 and H.265 run on the computer's graphics chip when it has a video
encoder, and most Windows computers from NVIDIA, Intel or AMD do. That is
usually much faster than the processor alone. Quill Converter tries it once
with a moment of test picture and uses it only if it works, and any file it
fails on is converted again on the processor. There is nothing to set.

A film's described-audio track and its second language come through in MP4,
MKV, MOV and WebM, and MKV keeps the subtitles. We would rather a converter
never quietly drop the one track a blind viewer needed.

### Advanced Options, right in the main window

The exact encoder settings live on the main window, not in a second window.
**View > Advanced Options** (**Ctrl+Alt+V**) shows or hides an Advanced section
and moves focus into it. There you will find quality (bit rate), sample rate,
channels, bit depth, what to do when a file already exists (number it, skip it
or replace it), and "Look in subfolders too". Every one starts on its neutral
choice, so showing them changes nothing until you change one.

Speech does not need a big file. Bit rate goes down to 32 kbps, so a talk or a
podcast can be a small MP3, AAC or Opus file at 64 kbps or less. Ogg Vorbis
cannot go that low, so it is given 48 kbps instead of failing.

## Making it sound right

The **Effects** choice on the main window offers twelve recipes named for what
is wrong: Clean up speech, Podcast ready, Audiobook ACX ready (ACX is Audible's
Audiobook Creation Exchange), Clearer voice for listening, Louder dialogue for
films and TV, Night listening, music and broadcast loudness, hum, background
noise, long silences, and bass. You should not have to know what a de-esser is
to fix sibilance.

**Custom Effects** (**Ctrl+E**) puts every switch on one page, starting from the
recipe you chose, so you can take Podcast ready and change just one thing. It
also has loudness targets, gain, speed, fades, and "keep from" and "keep until"
for trimming an intro or making a ringtone. Effects apply to the sound of video
conversions too.

### Hear it before you convert

**Preview** (**Ctrl+P**) plays fifteen seconds exactly as the result will
sound. The clip really is converted in the chosen format with the chosen
effects, then played back. **Preview Original** (**Ctrl+Alt+O**), the Hear
Original button on the main window, plays the same fifteen seconds untouched. Compare them, change something, and compare again,
all before you spend an hour converting a whole audiobook.

## Chapters, joining and splitting

Chapter marks are how somebody who cannot glance at a waveform finds their way
around a long recording, so Quill Converter treats them as part of the content
rather than as extras that may or may not survive. The **Chapter marks** choice
on the main window (**Alt+K**) says where they come from:

- **Keep each file's own chapters**, the default.
- **Use the chapter list beside each file**, for chapters you wrote yourself.
- **Find chapters at the pauses**, at a pause of two seconds or more, with no
  chapter shorter than 20 seconds.
- **A chapter every 5, 10, 15, 30 or 60 minutes**, named Part 1, Part 2 and so
  on.
- **Remove all chapters.**

Writing your own list is simple. Beside `Lecture 3.mp3`, save
`Lecture 3.chapters.txt` with lines such as `0:00 Welcome`, `1:30 Questions`
and `1:02:05 Summary`, then choose "Use the chapter list beside each file". A
CUE sheet, a Podcasting 2.0 chapters file, Audacity labels or a plain text file
that reads as a chapter list all work too. A file with no list keeps its own
chapters.

Chapters land wherever the format can hold them, inside the file for MP3, M4B,
M4A, MP4, MKV, WebM, Opus and many more. A format with no place for chapters,
such as WAV or AIFF, gets a CUE sheet written beside the converted file, so
nothing is silently lost. Keep from and Keep until trim the chapters to the part
you keep.

### The Chapter Workbench

The **Chapter Workbench** (**Queue > Chapter Workbench...**, **Ctrl+H**) opens
the highlighted MP3, M4B or M4A file with a player. You can rename chapters,
split at the playhead, move a start to the playhead, merge, find chapters at
silences, import and export chapter lists, edit the book's details, save, and
split into files. The player is included in the download, so it seeks exactly.

### Join and split

**Join into One File** (**Ctrl+J**) puts the whole queue, in order, into one
sound file with one chapter per source, named from its title or a tidied file
name. A folder of MP3 tracks becomes one audiobook your book player can
navigate.

**Split by Chapters** (**Ctrl+Shift+S**) goes the other way: one file per
chapter, numbered, titled and tagged, in a folder named after the book. It
follows the Chapter marks choice, so "A chapter every 30 minutes" cuts a
ten-hour recording into 30-minute files, "Find chapters at the pauses" cuts at
the pauses, and a chapter list beside the file cuts exactly where you said.

## Checking a video frame before you convert

Before you spend an hour on a film, see one moment of it. Select a queued video,
choose its output settings and press **Ctrl+Alt+P** (**Convert > Compare
Converted Picture...**). Type the time to check, in seconds. Quill Converter
converts up to two seconds from there, on your own computer, and opens the
comparison on the converted frame. The arrow keys switch to the source frame
and back, and Tab reads each one's dimensions, frame rate, duration and tracks.
Back in the queue, **Alt+Enter** reports which tracks the chosen format will
lose before you convert, and what the output really holds afterwards.

The frames appear in the same picture panel QUILL Scan uses. It fits the window
as you resize it and is never a Tab stop: it is there for anyone looking with
you, and the words beside it already say what it shows.

### A safe, described copy

**Save safe copy of selected frame** covers anything private with solid black
rectangles and makes a new PNG from fresh pixels, with none of the original's
hidden details. **Review or suggest alt text** then starts with **Purpose of
the picture** (**Alt+P**): Informative, Decorative, Functional, Image of text
or Complex. A decorative picture's alternative text is empty on purpose, so
screen readers skip it, and nothing is sent anywhere.

The purpose also steers any suggestion you ask for. A functional picture is
described by what it does, an image of text by its exact words, and a complex
one by its main point, with the detail in a longer description. You get four
lengths, from Concise to Long, to edit, copy or save as text, and embedding them
in the PNG stays off until you check it. A suggestion is one request you
approve after seeing the exact picture, the named service and model, and which
account pays: your own API key, or the ChatGPT plan you are signed in with.
**Revise this copy with AI** asks for a change to a still that holds nothing
sensitive, and shows the result as a separate picture to compare, keep or
discard.

**Copy picture with description** (**Alt+C** in the safe copy review) copies the
safe copy so its short description arrives as alternative text when you paste
it into Word, an Outlook email or a web editor. A list lets you choose what to
copy: the picture with its description, the picture or the description alone,
the picture as a file, or all of them at once. Nothing is sent or saved.

If you have QUILL Studio too, **Convert > Inspect Compared Frames in Studio...**
(**Ctrl+Alt+Shift+O**) opens the two frames in Studio's picture inspector, only
when you ask. Without Studio, you are offered a PNG copy of the frame instead.

## While it converts, and after

Convert becomes Stop while it runs, and Stop is immediate. The file being
converted stops as well, its unfinished output is removed, and the report lists
what was left as "Not converted (stopped)".

Progress is counted inside each file, so one long audiobook moves steadily from
0 to 100 percent rather than sitting silent until it ends. You hear it at 25,
50 and 75 percent. The status bar and the tray icon's tooltip update about once
a second with the percentage and about how long is left ("Converting Book.m4b:
42 percent, about 3 minutes left"), and a progress bar under the buttons fills
as it goes. The bar stays out of the Tab order, since the status bar already
says the same thing in words.

When a file fails, the report says why in words you can act on, such as "The
file is copy-protected and cannot be converted" or "The output drive is full",
followed by a technical line for support. The **Conversion Report**
(**Ctrl+R**) lists every file and has a Copy All button for an email.

The end of a run tells you where the files went: "Converted all 12 files into
the folder Converted in Music." **Help > Activity...** (**Shift+F9**) keeps the
result, with Open Folder and a Retry that converts only the files that failed
or were not reached. Cover art is carried into MP3, M4A, M4B, FLAC, Ogg, Opus,
WAV and AIFF copies, among others. And your format, presets, effects, output
folder and the queue itself are all remembered for next time.

## Documents and websites too

**File > Convert Documents with Scribe for Documents...** (**Alt+Shift+F6**)
sends PDFs, pictures of text, Office files and ebooks to
Scribe for Documents, a service from Pneuma Solutions, and brings back Word,
accessible HTML, tagged PDF, EPUB, DAISY, MP3 or braille into Quill Converter's
own output folder. Nothing is sent until you have read what will go and pressed
Send and Convert. The jobs appear in **File > Scribe for Documents > Conversions on This Computer**
(**Alt+Shift+F7**) rather than the sound queue, and Scribe's MP3, or a DAISY
book's audio, can join the queue as a second step you choose.

**File > Upload to WordPress...** (**Ctrl+Alt+W**) puts what Quill Converter
made into your site's Media Library, with progress spoken and the web addresses
on the clipboard when it is done. You connect the site once, in QUILL or QUILL
Lite.

## AI, if you want it

The **AI** menu (**Alt+I**) does nothing until you use it. **Choose Your AI**
(**Ctrl+Shift+F8**) picks which AI answers you. One choice is the free AI the
QUILL project hosts; others include your own ChatGPT subscription and your own
API key. Whatever you choose there is what answers everything below.

- **Ask** (**Ctrl+Shift+8**) knows the queue's file details and the last
  report.
- **Will This Play on My Device?** (**Ctrl+Shift+D**) says whether the queued
  files will play on the device you name, and what to convert them to if not.
- **Make This Right for My Player...** (**Ctrl+F3**) starts one conversion from
  a sentence, after telling you what it will do. It needs an AI that can carry
  out tasks.
- **Check AI Description...** (**Alt+Shift+F3**) sends one small sample picture
  that comes with Quill Converter, nothing of yours, after asking, and tells you
  whether the AI you are using can describe pictures.

About your files, the AI is told their details, never your folders and never
the sound itself. Safe Mode turns the AI menu off.

If a key you save cannot be kept, because the file that holds your keys is
locked or damaged, Use My Own AI Key says "Your key was not saved" and why, and
the keys you saved before are never lost.

## Auphonic, a beta you switch on

Auphonic is an online post-production service, and in this first release its
support is a beta you turn on yourself. Check **Auphonic (beta)** in **File >
Preferences** (**Ctrl+,**) and its commands appear in the Convert menu. Uncheck
it and they are hidden again, with your sign-in, history and waiting work kept.

It is still a work in progress: it has not yet had its full trial with a real
Auphonic account, and the menu and the confirmation both say so. Please check
the results before you rely on them.

If you have an Auphonic account, **Convert > Process with Auphonic (Work in
Progress)...** (**Ctrl+Shift+A**) sends the queue's sound files to it, as
separate productions or as one multitrack production, and saves the results
under your output folder. One confirmation lists every file that will and will
not be sent, and every choice, before anything is uploaded. From there:

- **Tags, Cover and Chapter Marks** sets an artist, album, cover picture and
  chapter marks, and **More Options** sets your own loudness, noise reduction,
  reverb and breath reduction, a second format, captions with a transcript,
  and chapters and show notes written by Auphonic.
- **Auphonic Work Waiting** (**Ctrl+Alt+A**) fetches a production Auphonic
  already started, even after Stop, a lost connection or closing the app.
- **Auphonic Production History** (**Ctrl+Alt+H**) lists every production you
  have sent. Press Enter on one to download its results again, never over a
  file you already have.
- **Auphonic Account** (**Ctrl+Alt+Shift+A**) shows your credits and plan, and
  signs you in or out. If Windows will not store or remove your sign-in, it says
  so instead of claiming it worked.

Nothing contacts Auphonic until you ask, Safe Mode turns it off, and converting
itself stays on your computer.

## Fitting into your day

**Minimize to Tray** (**Ctrl+W**) tucks Quill Converter into the notification
area, and a conversion carries on. If you would like one key that brings it back
from any program, choose it in **File > Show and Hide Key...**
(**Ctrl+Alt+Shift+H**). There is none until you choose one, on purpose: a key
like that works everywhere in Windows, so it would take the key away from any
program that uses it. If another QuillVille app already uses the key you type,
Quill Converter tells you which app and lets you pick another.

Quill Converter's own sounds play where you choose. The **App Sounds Play
On...** button in **File > Preferences...** (**Ctrl+,**) sends them to the
system default, to any sound card or headset by name, or nowhere, and
**Alt+Shift+M** turns them off and on. Your screen reader is never moved.

Can't remember which menu something is in? **Help > Find a Setting or
Command** (**Ctrl+Shift+P**) searches every menu at once. Type part of a name,
such as "tags", arrow to the row you want and press Enter. A setting also says
whether it is on or off.

Quill Converter also handles each monitor's display scaling itself, so text
stays sharp at 125, 150 and 200 percent, and windows and list columns keep
their proportions.

## Everything is included

Nothing downloads the first time you use a feature. Both downloads carry:

- **FFmpeg and ffprobe**, which do the converting and read what is inside a
  file.
- **The mpv playback engine**, as the Chapter Workbench's player.
- **yt-dlp**, for Convert from URL, and **deno**, the helper it needs for
  YouTube.
- **mutagen**, for carrying cover art and chapters into the converted copy.

Converting never touches the internet, and neither does the frame comparison.
The things that do, Check for Updates, Convert from URL, Auphonic, Scribe for
Documents, the AI menu, picture suggestions and WordPress, each run only when
you ask.

## Downloads

There are two downloads. Choose one.

- **Quill-Converter-Setup-Shared-1.0.0.exe** is the installer, and the one we
  recommend. It installs the shared QuillVille runtime if the computer does not
  already have it, then the app, with a Start Menu entry and an uninstaller.
- **Quill-Converter-Portable-1.0.0.zip** unpacks anywhere, a USB stick or a
  folder with spaces in its name included. It always unpacks into one
  `QuillConverter` folder, whichever unzipping program you use, keeps its
  settings in its own `data` folder next to the app, and writes nothing to the
  computer it runs on.

## Small things, done right

A first release still has a history, and these are the rough edges smoothed
before anyone else met them.

- **Mono stays at its proper level.** Converting mono audio with Channels set
  to Mono no longer makes it quieter.
- **Long fade-outs use far less memory**, even on a very long recording.
- **Damaged remembered settings never stop the app from starting.** A value
  that makes no sense is replaced with a safe default, one setting at a time.
- **DAISY tracks stay in order**, and an Auphonic preset that is no longer in
  your account is named before Quill Converter chooses the account's default.
- **AIFF and AU files are written correctly**, and 32-bit WAV is real 32-bit
  float, as the Bit depth setting says.
- **Several File Explorer selections make one queue**, not a string of lost
  launches.
- **A format's limits never fail a file** halfway through a batch.
- **More secure sites connect.** A site whose name has capital letters
  connects, and one whose first address drops the connection is tried at its
  next address, as a web browser does.

## Known limits

- **WebM (VP9) video is slow**, and so is H.265 on a computer whose graphics
  chip has no video encoder. MP4 with H.264 is the fastest choice. Video files
  are converted one at a time.
- **Change the container only can fail** when a file's picture or sound does
  not fit the new container. The report says so in those words, and Same
  quality is the choice to make instead.
- **Copy-protected files cannot be converted**, such as protected Audible books
  or iTunes purchases. The report says so.
- **The Chapter Workbench saves MP3, M4B and M4A.** For other formats, write a
  chapter list beside the file and choose it in Chapter marks, or convert to M4B
  or MP3 first.
- **Preview ignores chapters.** It plays fifteen seconds of sound.

## Your version, and updates

Help > About says your version and build, such as **1.0.0 (build 2)**. If a fix
comes out without a new version number, it is a newer build, and **Help > Check
for Updates...** (**Ctrl+Alt+U**) offers it to you. Check for Updates only looks
when you ask, and it offers the same kind of download you already have, the
installer or the portable ZIP.

## Getting help

Press **F1** anywhere to hear what the window is for and what the control you
are on does. The user guide (**Help > User Guide**, **Ctrl+F1**) walks through
everything, starting with your first conversion, and the Quill Converter
Keyboard Reference beside it lists every key. **Help > Release Notes**
(**Shift+F1**) brings you back to this page.

Write to **support@community-access.org**, or use **Help > Get Help from
Support...** (**Ctrl+Alt+F2**), which writes the message in your own mail
program with the app's version filled in, and sends nothing until you do. A
person at Community Access reads every message.
