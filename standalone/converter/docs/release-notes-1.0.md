# Quill Converter 1.0.0 Release Notes

*Version 1.0.0, the beta, November 2026. Help > About shows the exact build
you have.*

## Unreleased updates in development

The features in this section are not a promise about an existing download.
Local validation is in progress; live AI and Auphonic tests and manual
screen-reader testing remain outstanding. In particular, manual keyboard,
NVDA, JAWS and Narrator verification of the new local document and single-image
workflows has not yet been completed.

- Auphonic checks credit before each production and warns before an uncertain
  or longer-than-balance upload. MP3, AAC and Opus offer bitrates; AAC offers
  M4A or MP4, and WAV offers 16-bit and 24-bit output. These additions still
  need live Auphonic and manual screen-reader verification.
- The Auphonic tags window also accepts a title, subtitle, summary, episode
  number and website. Review shows these before submission.
- Auphonic production reports show available input and output measurements in
  Production History and the Conversion Report. Live verification is pending.

### Convert documents locally

**File > Convert documents Locally...** (Alt+Shift+F5) converts one or more
documents using the Pandoc installed on this computer. Choose an available
Pandoc writer and an output folder. Work runs locally and off the UI thread;
each selected file gets its own result, and Pandoc warnings are included in
Conversion Report (Ctrl+R). Originals and existing outputs are never
replaced. Pandoc cannot be interrupted mid-file. Stop waits for the current
process to finish; if Stop arrives before its output is published, that output
is discarded. Completed outputs stay saved, and later files are reported as
not started.

Pandoc is optional and is never downloaded automatically by this command.
Not every input/output pairing works. PDF input and output are not supported;
Pandoc does not read PDFs, even when they contain selectable text, and it does
not perform OCR. Scribe for Documents is a separate online alternative that
sends files only after approval. Sandboxed conversion may omit images or other
linked resources, so read the diagnostics in the report.

### Convert one image locally

**Convert > Convert an image...** (Ctrl+Alt+Shift+I) converts one image per
run using formats supported by the installed Pillow plugins. It asks for a
new output name, never changes the original or replaces an existing file, and
runs image inspection and conversion in the background. When a conversion
would lose animation frames or transparency, Converter asks first; it reports
metadata and pixel changes. A format can still fail for a particular image.
HEIC/HEIF need the optional `pillow-heif` plugin and a working encoder. On the
verified 1.8.1 path, lossless conversion preserves alpha byte-for-byte and
checks it after writing; multi-picture HEIF asks before saving its first
frame. Missing or broken HEIF support and encoder notices appear in the result.
Batch image conversion is not included.

Manual screen-reader and keyboard verification of this image workflow remains
pending; no manual NVDA, JAWS or Narrator pass is claimed here.

### Your settings, your presets

Use the simple format and preset choices for an everyday conversion, or open
**View > Advanced Options** (Ctrl+Alt+V) to choose bit rate, sample rate,
channels and bit depth. You can save, load and delete named presets containing
your own effects and settings.

WAV, Wave64, CAF, AIFF and AU offer explicit 32-bit integer, 32-bit float and
64-bit float, in addition to the existing choices. **Match source PCM depth
and representation** matches supported PCM inputs per file; unsupported
inputs or output formats fail with an explanation. Join needs an explicit
depth. The report identifies a verified match or warns if verification failed.
Effects and other processing can still change sample values. The default
remains the preset or format default and may reduce source depth.

### Make a video from a picture and sound

Choose **Convert > Make a video from a picture and sound**
(Ctrl+Alt+Shift+Y). Browse for a picture and sound, or optionally create a
picture with AI. The default shape is **YouTube video, 1920 by 1080**; other
shapes, slow zoom and a waveform are available. Converter creates an H.264
MP4 with stereo AAC audio; the originals are not changed.

Picture Maker lets you describe what you want, read a separate AI review
against your instructions, ask questions, generate revisions and select a
version. Reviews can be mistaken, and revisions are newly generated pictures,
not pixel edits. Creating pictures currently requires your own OpenAI or
Google Gemini API key; a signed-in ChatGPT subscription alone does not enable
picture generation in this version. Each request asks for approval and may
incur provider charges; audio is not sent to the picture service.

**AI > Accounts and Usage > AI Usage** can show available usage information and open known
provider billing pages. A request limit is not a money balance, and the app
does not claim to know a balance that the provider has not supplied.

Somewhere between "I recorded this in the wrong format" and "my player will not
open this," almost everybody hits the wall of media conversion. The usual answer
is a website that wants you to upload your file, sit through an advertisement,
and trust a stranger with your recording -- or a program whose every button is
unlabeled to a screen reader.

Quill Converter is the other answer. Local conversion runs on your own computer.
It was built for screen readers from the first line, and with 1.0.0 it converts
video as well as sound. Optional online services are described below.

This is Quill Converter's first public release. The app was first built in July
2026 as an audio converter; it did not ship then, and the months since went
into making it the converter we wanted to hand people: video, effects you can
hear before you commit, chapters that survive every conversion, joining and
splitting, an Explorer right-click, and reasons instead of error codes when
something fails.

Here are the moments we think you'll love. Each one has its own part under
"What is new, and why".

- **Hear it before you commit.** Pick an effect named for the problem it
  solves, such as **Clean up speech**, press **Ctrl+P**, and hear fifteen
  seconds through the chosen format and effects. **Ctrl+Shift+P** plays the same
  stretch as it is now, so you can compare.
- **Right-click to convert.** Select files in File Explorer, press
  **Shift+F10**, and convert them without opening anything else.
- **A link becomes a file.** Paste a video, a whole playlist or a channel,
  choose what you want, and Converter downloads and converts it in one go.
- **Video as well as sound**, from 82 formats in to 34 out, each telling you
  what it is for.
- **Chapters that survive.** Chapters and cover art come through every
  conversion, and the Chapter Workbench lets you hear, name and move them.
- **Join and split** recordings without counting seconds by hand.
- **Reasons, not error codes.** When something fails, you hear why, in a
  sentence, and what to try next.

## Try this first

1. Open Quill Converter. Focus is already on the list of files to convert.
2. Press **Alt+A** and choose a recording, or copy one in File Explorer and
   press **Ctrl+V** here.
3. Press **Alt+T** and arrow through **Convert to**. Each format tells you what
   it is for. MP3 plays everywhere, so it is a good first choice.
4. Press **Alt+E** and try **Clean up speech**, then **Ctrl+P** to hear fifteen
   seconds through the chosen format and effects. **Ctrl+Shift+P** plays the same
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

### Video

Converting a video to a sound format keeps its sound. Converting it to a video
format keeps it a video: MP4 (H.264 or H.265), MKV, WebM, MOV, AVI, WMV, MPEG-2
or Ogg Theora. The video presets are named for the result, not the codec
setting: **Same quality**, **Phones and the web, up to 1080p**, **Smaller file,
up to 720p**, **Smallest file, up to 480p**, and **Change the container only**,
which copies the picture and sound untouched in seconds.

H.264 and H.265 run on the computer's graphics chip when it has a video
encoder -- NVIDIA, Intel or AMD, which most Windows computers have -- typically
several times faster than the processor alone: on our test laptop a 1080p film
to H.265 went from half the speed of playback to five times it, with a file
the same size. It is tried once with a moment of test picture and used only if
it works, and any file it fails on is converted again on the processor.
Nothing to set.

A film's described-audio track and its second language come through in MP4,
MKV, MOV and WebM, and MKV keeps the subtitles. We would rather a converter
never quietly drop the one track a blind viewer needed.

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

**Preview** (Ctrl+P) encodes fifteen seconds in the chosen format with the
chosen built-in effects, then plays it back. It does not apply Exact OptiLab
broadcast polish. **Hear Original** (Ctrl+Shift+P) plays the same fifteen seconds.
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
cover art and chapters -- in plain words, before you convert it. **Edit Tags**
(Ctrl+T) opens Audio Studio's Tag Editor right inside Quill Converter: every
tag of an MP3, M4A, M4B or MP4 over five pages, and its cover art.

### Reasons, not error codes

When a file fails, the report says why in words you can act on -- "The file is
copy-protected and cannot be converted", "The output drive is full" -- followed
by FFmpeg's own line for support. The **Conversion Report** (Ctrl+R) lists every
file and has a Copy All button for an email.

Convert becomes Stop while it runs, and Stop is immediate: the file being
converted stops as well, its unfinished output is removed, and the report
lists it as skipped. Progress is counted inside each file from FFmpeg's own
progress output, so one long audiobook moves from 0 to 100 percent rather than
sitting silent until it ends. It is spoken at 25, 50 and 75 percent; the status
bar and tray tooltip update about once a second with the percentage and about
how long is left ("Converting Book.m4b: 42 percent, about 3 minutes left");
and a progress bar under the buttons fills as it goes. The bar stays out of
the Tab order, since the status bar already says the same in words. Cover art is carried into MP3, M4A, M4B, FLAC, Ogg
and Opus copies where FFmpeg would have dropped it. And your format, presets,
effects and output folder are remembered for next time.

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

### Find any command by name

Can't remember which menu something is in? **Help > Find a Setting or
Command** (Ctrl+Alt+Shift+S) searches every menu at once. Type part of a name,
such as "tags", arrow to the row you want and press Enter. An option also says
whether it is on or off.

### In the family

QUILL's **Convert with Quill** Explorer entry can open Quill Converter. The
former QuillVille menu entries between apps were later removed.

### AI, if you want it

A new **AI** menu (Alt+I) does nothing until you use it. **Choose Your AI**
(Ctrl+Shift+F8) picks the free AI (artificial intelligence), your ChatGPT subscription or your own key.
**Ask** (Ctrl+Shift+8) knows the queue's file details and the last report.
**Will This Play on My Device?** (Ctrl+Shift+D) says whether the queued files
will play on the device you name, and what to convert them to if not. **Make
This Right for My Player...** (Ctrl+F3) starts one conversion from a sentence,
after telling you what it will do; it needs GitHub Copilot or Codex. File-advice
AI gets file details, not folders or the sound. Picture Maker separately sends
the approved instructions and generated picture for review, not audio. Safe
Mode turns AI off.

### New in build 2

- **Process with Auphonic.** If you have an Auphonic account, **Auphonic >
  Process with Auphonic...** (Ctrl+Shift+A) sends the queue's sound files to it
  for post-production, as separate productions or as one multitrack production,
  and saves the results under your output folder. One confirmation lists every
  file that will and will not be sent before anything is uploaded. A production
  Auphonic has started is remembered, so **Auphonic > Auphonic Work Waiting...**
  (Ctrl+Alt+A) fetches it later. Nothing contacts Auphonic until you ask, Safe
  Mode turns it off, and converting itself stays on your computer.
- **File Properties tells you about the drive.** File Properties (Alt+Enter)
  ends with the drive the file is on: its letter or share, label, kind, file
  system, capacity, used and free space, so you can check there is room before a
  long conversion.
- **Your own sounds, where you want them.** **App Sounds Play On...** in **File >
  Preferences...** sends Quill Converter's sounds to the system default, any sound
  card or headset by name, or nowhere, and **Alt+Shift+M** turns them off and on.
- **Help > What's New** (Ctrl+Shift+F1) opens the changelog in your browser; it
  was called Changelog until now, on the same key.
- **QUILL Transcribe** was once offered on the QuillVille menu. That menu was
  later removed. Quill Converter does not transcribe; the user guide points to
  QUILL Transcribe and QUILL for that.

### More from Auphonic

- **Production History** (Ctrl+Alt+H) lists every production you have sent,
  with its status and folder. Press Enter on one to download its results
  again, never over a file you already have. Refresh from Auphonic brings the
  statuses up to date and adds productions you made elsewhere.
- **Auphonic Account** (Ctrl+Alt+Shift+A) shows your credits and plan, and
  signs you in or out. If Windows will not store or remove the token, it
  says so instead of claiming it worked.
- In Process with Auphonic, **Tags, Cover and Chapter Marks** sets an artist,
  album, cover picture and chapter marks, and **More Options** sets your own
  loudness and noise reduction, a second format, and captions with a
  transcript. The confirmation lists all of it before anything is uploaded.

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

Local conversion does not upload your files. Optional features can use the
network: URL downloads, updates, FFmpeg repair, Auphonic, Scribe for Documents,
WordPress and AI. Media sent to a service requires the relevant user action and
consent.

---

## Downloads

Two downloads. Choose one.

- **Quill-Converter-Setup-Shared-1.0.0.exe** -- the installer, recommended. It
  installs the shared QuillVille runtime if the computer does not already have
  it, then the app, with a Start Menu entry and an uninstaller.
- **Quill-Converter-Portable-1.0.0.zip** -- unpack anywhere, a USB stick
  or a folder with spaces in its name included. It keeps its settings in its own `data` folder next to the app and
  writes nothing to the computer it runs on.

---

## Fixes since the July build

- **AIFF output works.** AIFF and AU are written in the byte order those formats
  require; AIFF files from the July build failed.
- **32-bit WAV is real 32-bit float**, as the Bit depth setting says.
- **Several Explorer selections make one queue**, not a string of lost launches.
- **A format's constraints no longer fail a file** half way through a batch.

---

## Known limits

- **Advanced controls are not exhaustive.** Dithering and additional video
  controls are deferred to 1.1; other deeper format-specific settings are not
  yet exposed. Picture generation through a signed-in ChatGPT subscription is
  not available.
- **Live provider and manual screen-reader verification remain outstanding**
  for the unreleased picture and Auphonic work.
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
zip. The installer is signed by Community Access, so Windows knows who it is
from.

### Sharp at any display scaling

Quill Converter handles each monitor's scaling itself, so text stays sharp at 125, 150
and 200 percent and on monitors with different scaling, and windows and list
columns keep their proportions.

---

## Getting help

Press **F1** anywhere to hear what the window is for and what the control you
are on does. The user guide (Help > User Guide, Ctrl+F1) walks through
everything in eight short chapters, starting with your first conversion.

Write to **support@community-access.org**, or use Help > Get Help from
Support... (Ctrl+Alt+F2). Community Access reads every message.
