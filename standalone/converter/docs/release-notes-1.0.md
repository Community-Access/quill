# Quill Converter 1.0.0 Release Notes

*Version 1.0.0. Help > About shows the exact build you have.*

Somewhere between "I recorded this in the wrong format" and "my player will not
open this," almost everybody hits the wall of media conversion. The usual answer
is a website that wants you to upload your file, sit through an advertisement,
and trust a stranger with your recording -- or a program whose every button is
unlabeled to a screen reader.

Quill Converter is the other answer. It runs entirely on your own computer, it
was built for screen readers from the first line, and with 1.0.0 it converts
video as well as sound.

This is Quill Converter's first public release. The app was first built in July
2026 as an audio converter; it did not ship then, and the months since went
into making it the converter we wanted to hand people: video, effects you can
hear before you commit, chapters that survive every conversion, joining and
splitting, an Explorer right-click, and reasons instead of error codes when
something fails. Everything that was built along the way is in this one
version.

Here are the moments we think you'll love. Each one has its own part under
"What is new, and why".

- **Hear it before you commit.** Pick an effect named for the problem it
  solves, such as **Clean up speech**, press **Ctrl+P**, and hear fifteen
  seconds exactly as the result will sound. **Ctrl+Alt+O** plays the same
  stretch as it is now, so you can compare.
- **Right-click to convert.** Select files in File Explorer, press
  **Shift+F10**, and convert them without opening anything else.
- **A link becomes a file.** Paste a video, a whole playlist or a channel,
  choose what you want, and Converter downloads and converts it in one go.
- **Video as well as sound**, from 82 formats in to 34 out, each telling you
  what it is for.
- **Chapters that survive.** Chapters and cover art come through every
  conversion, and the Chapter Workbench lets you hear, name and move them.
- **See one moment first.** **Ctrl+Alt+P** shows a converted video frame
  beside its source, and saves a safe, described copy of it.
- **Join and split** recordings without counting seconds by hand.
- **Reasons, not error codes.** When something fails, you hear why, in a
  sentence, and what to try next.

## Try this first

1. Open Quill Converter. With nothing queued, focus is on a Getting started
   line that says how to add files; once files are queued, it opens on the
   list of files to convert.
2. Press **Alt+A** and choose a recording, or copy one in File Explorer and
   press **Ctrl+V** here.
3. Press **Alt+T** and arrow through **Convert to**. Each format tells you what
   it is for. MP3 plays everywhere, so it is a good first choice.
4. Press **Alt+E** and try **Clean up speech**, then **Ctrl+P** to hear fifteen
   seconds exactly as the result will sound. **Ctrl+Alt+O** plays the same
   fifteen seconds as they are now, so you can compare.
5. Press **Ctrl+Enter**. Progress is spoken as it goes, and the new file lands
   in a folder called Converted beside the original. Your original is never
   changed.
6. Press **F1** on anything you are unsure of. It tells you what the window is
   for and what that control does.

---

## What is new, and why

### A video, a whole playlist, or a channel

Paste a link into **Convert from URL** (Ctrl+U). One video downloads its
audio. A playlist asks whether you want all of it or the first few; a YouTube
channel asks which section (videos, Shorts, live streams), how many of the
newest, and from how recently. Every video's audio joins the queue in order,
numbered and tagged as one album with track numbers, ready for Ctrl+Enter --
or for Join into One File, which makes a lecture series one audiobook with a
chapter per video. Paste the same link next week and only the new videos
download. A private or removed video is listed in the report rather than
stopping the rest, and Stop works mid-download like everywhere else.

### Right-click to convert

The installer adds **Convert with Quill Converter** to the File Explorer
right-click menu for every audio and video type the app reads. It is checked by
default, applies to your Windows account only, and the uninstaller removes it.
Select fifty files, choose it once, and all fifty arrive in one window, in one
queue -- not fifty windows, and not one file and forty-nine lost. The fastest
way to convert a file is from where you already are.

### 34 formats out, 82 in

Quill Converter writes 25 sound formats and 9 video formats, and reads 82 file
types: everyday audio, lossless and archival formats such as WavPack, APE and
DSD, film sound such as AC-3 and DTS, phone formats such as AMR, older formats
such as RealAudio and Musepack, tracker music, and 30 kinds of video file.

Each format is spoken with what it is for -- "M4B audiobook -- remembers your
place in book players" -- so you choose by purpose, not by acronym. And the list
only offers what the bundled FFmpeg can really write, so a hundred-file batch
never dies half way because an encoder was missing.

Some formats are fussy, and that is now the converter's problem instead of
yours. A format that only accepts certain sample rates (AC-3, E-AC-3, MP2, Opus,
WebM audio, Speex, AMR) gets the nearest rate it accepts; AMR is made mono;
lossless formats ignore a bit rate that means nothing to them.

Speech does not need a big file. Bit rate in the Advanced section goes down
to 32 kbps, so a talk or a podcast can be a small MP3, AAC or Opus file at
64 kbps or less. Ogg Vorbis cannot go that low, so it is given 48 kbps
instead of failing.

### Video

Converting a video to a sound format keeps its sound. Converting it to a video
format keeps it a video: MP4 (H.264 or H.265), MKV, WebM, MOV, AVI, WMV, MPEG-2
or Ogg Theora. The video presets are named for the result, not the codec
setting: **Same quality**, **Phones and the web, up to 1080p**, **Smaller file,
up to 720p**, **Smallest file, up to 480p**, and **Change the container only**,
which copies the picture and sound untouched in seconds.

H.264 and H.265 run on the computer's graphics chip when it has a video
encoder -- NVIDIA, Intel or AMD, which most Windows computers have -- usually
faster than the processor alone. It is tried once with a moment of test
picture and used only if it works, and any file it fails on is converted again
on the processor. Nothing to set.

A film's described-audio track and its second language come through in MP4,
MKV, MOV and WebM, and MKV keeps the subtitles. We would rather a converter
never quietly drop the one track a blind viewer needed.

### Check the picture before you convert

Before you spend an hour on a film, see one moment of it. Select a queued
video, choose its output settings and press **Ctrl+Alt+P** (Convert >
Compare Converted Picture...). Type the time to check, in seconds; a time
that is not a number of seconds, 0 or more, is refused with a sentence that
says so. Quill Converter encodes up to two seconds from there, on your own
computer, and opens the comparison on the converted frame. The arrow keys
switch to the source frame and back, and Tab reads each one's measured
dimensions, frame rate, duration and tracks. **Alt+Enter** in the queue
reports which tracks the chosen format will lose before you convert, and the
measured output after.

The frames are shown in the family's picture panel, the same one QUILL Scan
and its Picture Maker use. It fits the window as you resize it and is never a
Tab stop: it is for anyone looking with you, and the words beside it already
say what it shows.

**Save safe copy of selected frame** covers anything private with solid black
rectangles and makes a new PNG from fresh pixels, with none of the original's
metadata. **Review or suggest alt text** starts with **Purpose of the
picture** (Alt+P): Informative, Decorative, Functional, Image of text or
Complex, in the W3C images tutorial's order. A decorative picture's
alternative text is empty on purpose, so screen readers skip it; nothing is
sent to AI, and the words you had written are kept, read only, until you
choose another purpose. The purpose steers any suggestion: a functional
picture is described by what it does, an image of text by its exact words
(only the ones that can be read), and a complex one by its point, with the
detail in the long description. Four lengths, Concise to Long, are yours to
edit, copy or save as text, and embedding them in the PNG is off until you
check it. A suggestion is one request you approve, after seeing the exact
picture, the named service and model, and which account pays: your own API
key, or the ChatGPT plan you are signed in with. **Revise this copy with AI** asks for a change to a non-sensitive still
and shows the result as a separate candidate to compare, keep or discard.

**Copy picture with description** (Alt+C in the safe copy review) copies the
safe copy so its short alternative text arrives as alt text when you paste
it into Word, an Outlook email or a web editor. A list chooses the format:
the picture with its description, the picture or the description alone, the
picture as a file, or all of them at once. Nothing is sent or saved. An AI
suggestion arrives as plain words: any Markdown and invisible characters are
removed before you see it.

Have QUILL Studio too? **Inspect in QUILL Studio...** (Alt+I in Compare
pictures), or **Convert > Inspect Compared Frames in Studio...**
(Ctrl+Alt+Shift+O), opens the two frames in Studio's picture inspector, only
when you ask. Without Studio, you are offered a PNG copy of the frame
instead.

### Effects named for the problem they solve

A new **Effects** choice on the main window offers twelve recipes named for
what is wrong: Clean up speech, Podcast ready, Audiobook ACX ready (ACX is Audible's Audiobook Creation Exchange), Clearer voice
for listening, Louder dialogue for films and TV, Night listening, music and
broadcast loudness, hum, noise, long silences, and bass. You should not have to
know what a de-esser is to fix sibilance.

**Custom Effects** (Ctrl+E) puts every switch on one page, starting from the
recipe you chose, so you can take "Podcast ready" and change one thing. It also
has loudness targets, gain, speed, fades, and "keep from" and "keep until" for
trimming an intro or making a ringtone. Effects apply to the sound of video
conversions too.

### Hear it before you convert

**Preview** (Ctrl+P) plays fifteen seconds exactly as the result will sound: the
clip is really encoded in the chosen format with the chosen effects, then played
back. **Hear Original** (Ctrl+Alt+O) plays the same fifteen seconds untouched.
Compare them, change something, compare again -- before you spend an hour
converting a whole audiobook.

### Chapters, through every conversion

Chapter marks are how somebody who cannot glance at a waveform finds their way
around a long recording, so Quill Converter treats them as content, not as
metadata that may or may not survive. A new **Chapter marks** choice on the
main window (Alt+K) says where they come from:

- **Keep each file's own chapters** -- the default.
- **Use the chapter list beside each file** -- chapters you wrote yourself.
- **Find chapters at the pauses** -- a pause of two seconds or more, and no
  chapter shorter than 20 seconds.
- **A chapter every 5, 10, 15, 30 or 60 minutes** -- Part 1, Part 2 and so on.
- **Remove all chapters.**

You can define chapters for any format with a plain text file. Beside
`Lecture 3.mp3`, save `Lecture 3.chapters.txt` with lines such as
`0:00 Welcome`, `1:30 Questions` and `1:02:05 Summary`, and choose "Use the
chapter list beside each file". A `.cue` sheet, Podcasting 2.0 `.chapters.json`,
Audacity labels (`.labels.txt`) or a plain `.txt` that reads as a chapter list
work too. A file with no list keeps its own chapters.

Chapters land wherever the format can hold them. FFmpeg writes them inside MP3
(ID3 CHAP and CTOC), M4B, M4A, Apple Lossless, M4R, MP4, MOV, MKV, MKA, WebM,
Opus and WMA. Ogg Vorbis, FLAC, Speex and Ogg video get the CHAPTER001 comments
their players read. Every other format -- WAV, AIFF, WavPack, AC-3 and the rest
-- has no place for chapters, so a `.cue` sheet is written beside the converted
file. Nothing is silently lost. Keep from and Keep until trim the chapters to the part you keep.

The **Chapter Workbench** (Queue > Chapter Workbench..., Ctrl+H) opens the
highlighted MP3, M4B or M4A in the Audio Studio's Chapter Workbench, with a
player: rename, split at the playhead, set a start to the playhead, merge, find
chapters at silences, import and export chapter lists (Audacity labels, CUE,
timestamps, Podcasting 2.0 JSON, and CSV, which is comma-separated values, edit the book's details or, with All
tags..., every tag in the Tag Editor, save, and split into files. The player is libmpv, now bundled in both downloads, so it seeks
exactly.

### Join and split

**Join into One File** (Ctrl+J) puts the whole queue, in order, into one sound
file with one chapter per source, named from its title or a tidied file name --
inside the file for every format that holds chapters, MP3 included, and as
comments or a `.cue` sheet for the rest. A folder of MP3 chapters becomes one
audiobook your book player can navigate.

**Split by Chapters** (Ctrl+Shift+S) goes the other way: one file per chapter,
numbered, titled and tagged, in a folder named after the book. It follows the
Chapter marks choice, so "A chapter every 30 minutes" cuts a ten-hour recording into
30-minute files, "Find chapters at the pauses" cuts at the pauses, and a
chapter list beside the file cuts exactly where you said.

### Advanced Options, in the main window

The exact encoder settings are on the main window, not in a second window.
**View > Advanced Options** (Ctrl+Alt+V) shows or hides an Advanced section and
moves focus into it: quality (bit rate), sample rate, channels, bit depth, what
to do if a file already exists (number it, skip it or replace it), Broadcast
polish where the build has the OptiLab Core engine, and "Look in subfolders
too". Each starts on its neutral choice, so showing them changes nothing until
you change one, and they shape the same Convert as everything else on the page.

### A queue you can work with

Paste files you copied in File Explorer (Ctrl+V), drop them on the list, reorder
with Alt+Up and Alt+Down, clear with Ctrl+Shift+Delete. **File Properties**
(Alt+Enter) tells you what is inside a file -- its length, tracks, languages,
cover art and chapters -- in plain words, before you convert it, and ends
with the drive it is on and how much room is left there. **Edit Tags**
(Ctrl+T) opens Audio Studio's Tag Editor right inside Quill Converter: every
tag of an MP3, M4A, M4B or MP4 over five pages, and its cover art. The
Applications key or Shift+F10 on a file offers File Properties, Remove from
Queue, Move Up and Move Down.

### Reasons, not error codes

When a file fails, the report says why in words you can act on -- "The file is
copy-protected and cannot be converted", "The output drive is full" -- followed
by FFmpeg's own line for support. The **Conversion Report** (Ctrl+R) lists every
file and has a Copy All button for an email.

Convert becomes Stop while it runs, and Stop is immediate: the file being
converted stops as well, its unfinished output is removed, and the report
lists what was not converted as "Not converted (stopped)". Progress is counted
inside each file from FFmpeg's own progress output, so one long audiobook
moves from 0 to 100 percent rather than sitting silent until it ends. It is
spoken at 25, 50 and 75 percent; the status bar and tray tooltip update about
once a second with the percentage and about how long is left ("Converting
Book.m4b: 42 percent, about 3 minutes left"); and a progress bar under the
buttons fills as it goes. The bar stays out of the Tab order, since the status
bar already says the same in words. Cover art is carried into MP3, MP2, M4A,
M4B, M4R, FLAC, Ogg, Opus, Speex, WAV and AIFF copies where FFmpeg would have
dropped it. And your format, presets, effects and output folder are remembered
for next time, along with the queue itself.

The end of a run says where the files went ("Converted all 12 files into the
folder Converted in Music."), and Stop says what is left. **Help >
Activity...** (Shift+F9) keeps the result, with Open Folder and a Retry that
converts only the files that failed or were not reached.

### Help that matches the family

The Help menu now has the same doors as Quill Radio and QUILL Lite, on the same
keys: F1 for the window you are in, the User Guide, Release Notes, What's New
(the changelog, Ctrl+Shift+F1) and Product Requirements, a Keyboard Shortcuts list (Ctrl+Alt+K), Get Help from
Support (Ctrl+Alt+F2), Get FFmpeg for repair, and Check for Updates.

Support is by email, to a person: **support@community-access.org**. Get Help
from Support writes the message in your own mail program, with the app's version
filled in, and nothing goes until you send it.

### Out of the way when you want it

**Minimize to Tray** (Ctrl+W) tucks Quill Converter into the notification area,
and a conversion carries on. If you would like one key that brings it back from
any program, choose it in **File > Show and Hide Key...** (Ctrl+Alt+Shift+H).
There is none until you choose one, on purpose: a key like that works
everywhere in Windows, so it would take the key away from any program that
uses it. If another QuillVille app already uses the key you type, Quill
Converter says which app and lets you pick another.

Quill Converter's own sounds play where you choose: the **App Sounds Play
On...** button in **File > Preferences...** (Ctrl+,) sends them to the
system default, any sound card or headset by name, or nowhere, and
**Alt+Shift+M** turns them off and on. Your screen reader is never moved.

### Find any command by name

Can't remember which menu something is in? **Help > Find a Setting or
Command** (Ctrl+Shift+P) searches every menu at once. Type part of a name,
such as "tags", arrow to the row you want and press Enter. An option also says
whether it is on or off.

### Documents, with Scribe for Documents

**File > Convert Documents with Scribe for Documents...** (Alt+Shift+F6)
sends PDFs, pictures of text, Office files and ebooks to Scribe for
Documents, a service from Pneuma Solutions, and brings back Word, accessible
HTML, tagged PDF, EPUB, DAISY, MP3 or braille, into Converter's own output
folder. Nothing is sent until you have read what will go and pressed Send and
Convert. The jobs are in **Conversions on This Computer** (Alt+Shift+F7),
not the audio queue, and Scribe's MP3 or a DAISY book's audio can join the
queue as a second step you choose.

### Auphonic, only when you ask (a work in progress)

**Since the update after 1.0.0, Auphonic is a beta you switch on.** Check
**Auphonic (beta)** in File > Preferences (Ctrl+,) and everything below appears
in the Convert menu at once; uncheck it and it is hidden again, with your
token, history and waiting work kept. If you had already used Auphonic in
Quill Converter, it starts on for you.

Auphonic is a work in progress in this version: it has not yet had its full
test with a real Auphonic account, so the menu and the confirmation both say
so. Check the results before you rely on them.

If you have an Auphonic account, **Convert > Process with Auphonic (Work in Progress)...**
(Ctrl+Shift+A) sends the queue's sound files to it for post-production, as
separate productions or as one multitrack production, and saves the results
under your output folder. One confirmation lists every file that will and will
not be sent, and every choice, before anything is uploaded.

- **Tags, Cover and Chapter Marks** sets an artist, album, cover picture and
  chapter marks, and **More Options** sets your own loudness and noise
  reduction, reverb and breath reduction, a second format, captions with a
  transcript, and chapters and show notes written by Auphonic.
- A production Auphonic has started is remembered, so **Auphonic Work
  Waiting** (Ctrl+Alt+A) fetches it later, after Stop, a lost connection or
  closing the app.
- **Production History** (Ctrl+Alt+H) lists every production you have sent.
  Press Enter on one to download its results again, never over a file you
  already have.
- **Auphonic Account** (Ctrl+Alt+Shift+A) shows your credits and plan, and
  signs you in or out. If Windows will not store or remove the token, it says
  so instead of claiming it worked.

Nothing contacts Auphonic until you ask, Safe Mode turns it off, and
converting itself stays on your computer.

### AI, if you want it

A new **AI** menu (Alt+I) does nothing until you use it. **Choose Your AI**
(Ctrl+Shift+F8) picks the free AI (artificial intelligence), your ChatGPT
subscription, GitHub Copilot, Codex or your own key. **Ask** (Ctrl+Shift+8)
knows the queue's file details and the last report. **Will This Play on My
Device?** (Ctrl+Shift+D) says whether the queued files will play on the
device you name, and what to convert them to if not. **Make This Right for My
Player...** (Ctrl+F3) starts one conversion from a sentence, after telling you
what it will do; it needs an AI that runs tasks. **Check AI Description...**
(Alt+Shift+F3) sends one small sample picture that comes with Quill
Converter, nothing of yours, after asking, and tells you whether the AI in
use can describe pictures. About your files, the AI gets their details,
never folders or the sound, and Safe Mode turns the menu off.

If a key you save cannot be kept, because the file that holds your keys is
locked or damaged, Use My Own AI Key says "Your key was not saved" and why,
and the keys you saved before are never lost to it.

### Your WordPress site

**File > Upload to WordPress...** (Ctrl+Alt+W) puts what Quill Converter made
into your site's Media Library, with progress spoken and the web addresses on
the clipboard when it is done. You connect the site once, in QUILL or QUILL
Lite.

---

## Everything is included

Nothing downloads the first time you use a feature. Both downloads carry:

- **FFmpeg and ffprobe**, which do the converting and read what is inside a
  file.
- **libmpv**, the mpv playback engine, as the Chapter Workbench's player.
- **yt-dlp**, for Convert from URL (a web address), and **deno**, the JavaScript runtime it
  needs for YouTube.
- **mutagen**, for carrying cover art and chapters into the converted copy.
- **The OptiLab Core adapter**, for broadcast polish in Advanced Options, in
  builds that include it.

Conversion never touches the network, and neither does the picture
comparison. The things that do -- Check for Updates, Convert from URL,
Auphonic, Scribe for Documents, the AI menu, picture suggestions and
WordPress -- each run only when you ask.

---

## Downloads

Two downloads. Choose one.

- **Quill-Converter-Setup-Shared-1.0.0.exe** -- the installer, recommended. It
  installs the shared QuillVille runtime if the computer does not already have
  it, then the app, with a Start Menu entry and an uninstaller.
- **Quill-Converter-Portable-1.0.0.zip** -- unpack anywhere, a USB stick
  or a folder with spaces in its name included. It unpacks into one
  `QuillConverter` folder, whichever unzipping program you use. It keeps its
  settings in its own `data` folder next to the app and writes nothing to the
  computer it runs on.

---

## Fixes found before release

- **Mono stays audible at its expected level.** Converting mono audio with
  Channels set to Mono no longer loses 6 dB.
- **Long fade-outs use far less memory.** When the output length is known, the
  converter applies a direct fade instead of holding the decoded recording
  in memory.
- **Damaged remembered settings no longer stop startup.** Infinite or
  overflowing values are replaced with safe defaults, field by field.
- **DAISY tracks and Auphonic presets keep their meaning.** Numbered DAISY
  audio uses natural order, and a remembered preset that is no longer in the
  account is named before Quill Converter selects the account default.
- **AIFF output works.** AIFF and AU are written in the byte order those formats
  require; AIFF files from the July build failed.
- **32-bit WAV is real 32-bit float**, as the Bit depth setting says.
- **Several Explorer selections make one queue**, not a string of lost launches.
- **A format's constraints no longer fail a file** half way through a batch.
- **More secure sites connect.** A site whose name has capital letters
  connects, and one whose first address drops the connection is tried at its
  next address, as a web browser does.

---

## Known limits

- **WebM (VP9) video is slow**, and so is H.265 on a computer whose graphics
  chip has no video encoder. MP4 H.264 is the fastest choice. Video files are
  converted one at a time.
- **Change the container only can fail** when a file's picture or sound does
  not fit the new container. The report says so in those words; choose Same
  quality instead.
- **Copy-protected (DRM) files cannot be converted**, such as protected Audible
  books or iTunes purchases. The report says so.
- **The Chapter Workbench saves MP3, M4B and M4A.** For other formats, write a
  chapter list beside the file and choose it in Chapter marks, or convert to M4B or
  MP3 first.
- **Preview ignores chapters**; it plays fifteen seconds of sound.

---

## Your version, and updates

Help > About says your version and build, such as **1.0.0 (build 2)**. If a fix
comes out without a new
version number, it is a newer build, and **Help > Check for Updates...**
(Ctrl+Alt+U) offers it to you. Check for Updates only looks when you ask, and
it offers the same kind of download you have, the installer or the portable
zip. Release installers are signed by Community Access, so Windows knows who
they are from.

### Sharp at any display scaling

Quill Converter handles each monitor's scaling itself, so text stays sharp at 125, 150
and 200 percent and on monitors with different scaling, and windows and list
columns keep their proportions.

---

## Getting help

Press **F1** anywhere to hear what the window is for and what the control you
are on does. The user guide (Help > User Guide, Ctrl+F1) walks through
everything in eleven chapters, starting with your first conversion, and the
Quill Converter Keyboard Reference, beside it, lists every key.

Write to **support@community-access.org**, or use Help > Get Help from
Support... (Ctrl+Alt+F2). Community Access reads every message.
