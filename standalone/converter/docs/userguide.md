# Quill Converter User Guide: Converting Audio and Video on Your Own Computer

Version 2.0.0

## Introduction

Quill Converter changes audio and video files from one format into another, on
your own computer, without uploading anything to a website unless you ask it
to. Sound to sound, video to sound, and video to video. It can clean up the
sound on the way through, let you hear the result before you commit, join a
pile of files into one audiobook, and split a chaptered book back into its
chapters. The features that go online, each only when you ask, are picture
suggestions (Chapter 2), sending to WordPress (Chapter 5), downloading from a
link (Chapter 6), Auphonic (Chapter 7), the AI (Chapter 8) and Scribe for
Documents (Chapter 11).

It is a small window with a queue, a few choices and a Convert button. When it
opens, focus is on the Getting started line while the queue is empty, and on
the queue once something is in it. Every control has a name, most have an
access key, and everything runs from the keyboard. It was built for screen
readers from the first line: every action says what it did, and the status bar
always carries the same words.

### What you will be able to do

By the end of this guide you will be able to:

- turn a recording into the format your player, phone or editor wants;
- pull the sound out of a video, or make a video smaller;
- clean up speech, even out loudness, and hear the result before you convert;
- keep, write, find and edit chapters, so a long recording stays easy to move
  around in;
- join a folder of files into one audiobook, or split a book into its chapters;
- download the sound of a video, a playlist or a channel from a link;
- send recordings to your own Auphonic account for post-production (a beta,
  off until you switch on **Auphonic (beta)** in Preferences), and get the
  results back, without opening Auphonic's website;
- ask an AI (artificial intelligence) of your choosing whether your files will play on a phone, a car
  stereo or a smart speaker, and what to convert them to if they will not;
- check one moment of a video's picture before you convert it, and save a
  described, safe copy of that frame;
- convert documents through Scribe for Documents.

### How this guide is laid out

Each chapter starts with what it covers and ends with a short summary of what
you learned and where to go next. You do not have to read them in order.

1. **Getting started** -- installing, your first conversion, and the main
   window.
2. **Formats** -- what Quill Converter reads and writes, video included.
3. **Making it sound right** -- presets, effects, and hearing a preview.
4. **Chapters** -- keeping them, writing your own, the Chapter Workbench, and
   joining and splitting.
5. **Working with the queue** -- adding, ordering, tags, the report, and
   Advanced Options.
6. **Converting from a link** -- one video, a playlist, or a channel.
7. **Processing online with Auphonic** -- optional post-production through
   your own Auphonic account, a beta you switch on with **Auphonic (beta)**.
8. **Asking the AI** -- choosing an AI, asking about your files, and Will This
   Play on My Device?
9. **Out of the way, and easy to find** -- the tray, a key to show and hide
   Quill Converter, and finding any command by name.
10. **When you need a hand** -- F1, troubleshooting, updates and support.
11. **Documents, with Scribe for Documents** -- converting documents through
    an online service, with your say each time.

Every key is in the **Quill Converter Keyboard Reference**, a separate
document in the same folder as this guide (`keyboard-reference.html`, with an
EPUB beside it for a book reader or braille display), and on the web at
https://www.quillforall.org/docs/converter-keyboard-reference.html. It is
grouped by menu and by window, with every access key. Inside the app,
**Help > Keyboard Shortcuts...** (Ctrl+Alt+K) lists the menu keys.

### Reading this guide with a screen reader

Every chapter is a level 2 heading and every topic inside it is a level 3
heading, so your screen reader's heading keys move through the guide a topic at
a time. Keys are written the way you press them, such as Ctrl+Enter. A menu
path such as **File > Add Files...** means open the File menu and choose Add
Files. Help > User Guide (Ctrl+F1) opens this guide from inside the app.

## Chapter 1: Getting started

This chapter gets Quill Converter onto your computer and walks you through one
conversion from start to finish. Then it tours the main window, so you know
where everything is.

### Installing

There are two downloads. Choose one.

- **Quill-Converter-Setup-Shared-2.0.0.exe** -- the installer, recommended for
  most people. It installs the shared QuillVille runtime if this computer does
  not have it yet (the same runtime QUILL and Quill Radio use), then the app,
  with a Start Menu entry and an uninstaller.
- **Quill-Converter-Portable-2.0.0.zip** -- the portable copy. Unpack it
  anywhere, including a USB stick or a folder with spaces in its name, and run
  `QuillConverter.exe`. It unpacks into one folder, `QuillConverter`, with
  everything inside it, whichever unzipping program you use. It keeps its
  settings in its own `data` folder next to the app and writes nothing to the
  computer it runs on.

Nothing downloads the first time you use a feature. Both downloads already
contain everything the app needs: FFmpeg and ffprobe (which do the converting
and reading), libmpv (the mpv playback engine, the Chapter Workbench's player),
yt-dlp (for Convert from URL, which takes a web address), mutagen (for carrying cover art and chapters
across) and, in builds that include it, the OptiLab Core broadcast-polish
adapter.

#### The File Explorer right-click menu

The installer offers three choices, each a standard Windows checkbox: **Create
a desktop icon** (off on a first install; an update keeps whatever you chose
last time), **Add "Convert with Quill Converter" to the File Explorer
right-click menu** (on by default), and, on the last page, **Launch Quill
Converter now**, already checked, so Quill Converter opens when you choose
**Finish**. With the File Explorer entry on,
right-click any audio or video file Quill Converter reads and choose **Convert
with Quill Converter**. The file opens in Quill Converter, already queued.

- Select many files first and choose it once: they all land in the same window,
  in one queue. Quill Converter only ever runs one copy of itself, so a second
  launch hands its files to the window that is already open.
- The entry is added for your Windows account only, and the uninstaller removes
  it.
- `.ts` files are left off this menu, because on many computers `.ts` is a
  TypeScript source file rather than video. Add Files and Add Folder still take
  them.

QUILL has its own, separate setting for a **Convert with Quill** entry; it also
opens Quill Converter. You do not need both.

### Your first conversion

1. Start Quill Converter from the Start Menu. While nothing is queued, focus
   is on a line called **Getting started**, just before the list, which reads
   "Nothing to convert yet. Add Files (Ctrl+O) chooses audio or video files,
   or Add Folder (Ctrl+Shift+O) brings a whole folder." The line goes away as
   soon as something is in the queue; after that, Quill Converter opens on
   the **Files to convert** list. On later starts, the files and folders you
   left in that list are already there, in the same order; opening the app
   never starts a conversion.
2. Press Alt+A (**Add Files...**) and choose one or more files. Or press Alt+O
   (**Add Folder...**) to add a whole folder, sub-folders included. You can
   also paste files you copied in File Explorer with Ctrl+V, or drop them on
   the list.
3. Press Alt+T to reach **Convert to** and choose a format with the arrow keys.
   Each format is spoken with what it is for, for example "MP3 audio -- plays
   everywhere".
4. Press Alt+P for **Preset** and choose how the result is made, or leave it on
   "Just convert (no processing)".
5. If you want the sound improved, press Alt+E for **Effects** and choose a
   recipe named for the problem it solves, such as "Clean up speech".
6. If the files have chapters, or you want some, press Alt+K for **Chapter marks**.
   The default, "Keep each file's own chapters", carries them across as they
   are. See [Where chapters come from](#where-chapters-come-from).
7. Press Alt+Y (**Play Preview**) to hear fifteen seconds exactly as the converted
   file will sound. Press it again to stop.
8. Press the **Convert** button, or Ctrl+Enter from anywhere in the window.

Progress is announced at 25, 50 and 75 percent, counted inside each file as well
as across the queue, so one long audiobook is not silence until it ends. The status
bar says how far it has got and, once it can tell, about how long is left, and the
**Progress** bar under the buttons fills as it goes. The run ends
with one sentence: how many files converted and the folder they went into
("Converted all 12 files into the folder Converted in Music."), and the name of
any that did not. If anything failed, Ctrl+R opens the Conversion Report with
the reason for each one. Two failed files with the same name are named with
their folders.

The result is also kept in **Help > Activity...** (Shift+F9), with **Open
Folder**, and **Help > Repeat Last Result** (F9) says it again if you missed it.
If some files failed, or you stopped the run, choose **Retry** there: it
converts only the files that are left, to the names they would have had, and
never converts again the files that already worked. Pressing Convert again
instead would convert the whole queue a second time.

Converted files go to the **Output folder**. Leave it empty and Quill Converter
makes a folder named `Converted` beside the first file in the queue. Your
originals are never changed, and an existing file is not overwritten: a
converted file whose name is taken is numbered instead, unless you choose
otherwise in [Advanced Options](#advanced-options).

Quill Converter remembers your format, presets, effects, custom effects, the
keep-from and keep-until times, the Chapter marks choice, the Advanced Options, and
the output folder between runs, so the next job starts where the last one
ended. The editable queue is kept separately, with each file or folder and its
original folder root, so queue work survives restarting the app without being
mixed into settings.

### The main window

Tab order, top to bottom, with each control's access key:

- **Getting started** -- a read-only line, there only while the queue is
  empty, saying how to add files. Focus starts on it until something is
  queued.
- **Files to convert** -- the queue (focus starts here once something is
  queued). A folder reads as "name (folder)". A disconnected or moved item
  stays in the list as "(missing)" and can still be removed.
- **Add Files...** (Alt+A), **Add Folder...** (Alt+O), **Remove** (Alt+R).
- **Convert to** (Alt+T) -- the output format. Sound formats come first, then
  video.
- **Preset** (Alt+P) -- quality settings chosen for a purpose. The list changes
  with the format: sound presets for a sound format, video presets for a video
  format.
- **Effects** (Alt+E) and **Custom Effects...** (Alt+S).
- **Chapter marks** (Alt+K) -- where the converted files' chapters come from -- and
  **Chapter Workbench...**.
- **Output folder** (Alt+D) and **Browse...** (Alt+B).
- The **Advanced** section, when View > Advanced Options (Ctrl+Alt+V) is
  checked. See [Advanced Options](#advanced-options).
- **Convert** (Ctrl+Enter), **Play Preview** (Alt+Y), **Hear Original** (Alt+G),
  **From URL...** (Alt+L).
- **Progress** -- a progress bar, named "Conversion progress", under the
  buttons. It shows how far a conversion has got, counting inside each file as
  well as across the queue, and is empty when nothing is converting. It is not
  in the Tab order, because a progress bar never takes focus; review the window
  to find it, or simply listen to the status bar, which says the same in words
  with about how long is left.
- **AI** -- a read-only line saying which AI is in use. Press Enter on it to
  open Choose Your AI. See [Chapter 8](#chapter-8-asking-the-ai).

The menu bar is File, Queue, View, Convert, AI, Help and Window, and
no control on the window uses a menu's letter, so Alt+F always opens the File
menu and Alt+I the AI menu.

While a conversion runs, the Convert button becomes **Stop Converting**, and
Ctrl+Enter stops as well.

Press F1 on any control to hear what it does, after a sentence about what the
window is for.

After a conversion, F1 on a row of the queue also says what happened to that
file last time: what it converted to, why it failed, or that it was skipped
because you stopped. On a folder it counts its files, and after Split by
Chapters it says how many parts the file was split into. A file left out
before the run started (a name already taken, or a sound file for a video
format) is counted only in the spoken summary. The rows stay in the queue, so
you can check each one without opening the report.

### What you learned, and where to go next

You can install Quill Converter, add files, choose a format, and press
Ctrl+Enter. You know that your originals are never changed, and that the
converted copies go to the output folder. Next, Chapter 2 explains the formats,
so you can choose one by what it is for.

## Chapter 2: Formats

Quill Converter reads 82 kinds of file and writes 34. This chapter lists them,
explains what the fussier formats decide for you, and covers video.

### What it reads

Quill Converter reads 82 file types. Sound files:

- **Everyday:** MP3, WAV, FLAC, OGG, OGA, Opus, M4A, M4B, AAC, WMA, AIFF, AIF,
  AIFC, ALAC, CAF, MKA, WEBA, M4R.
- **Lossless and archival:** APE (Monkey's Audio), WV (WavPack), TTA, TAK, SHN
  (Shorten), W64, RF64, BWF, DSF, DFF.
- **Film and broadcast:** AC3, EAC3, EC3, DTS, THD, MLP, MP2, MP1, MPA.
- **Phones, voice and telephony:** AMR, AWB, SPX (Speex), GSM, AU, SND, VOC.
- **Older and specialist:** MPC (Musepack), RA (RealAudio), OMA, AA3.
- **Tracker music:** MOD, XM, IT, S3M.

Video files:

- MP4, M4V, MKV, MOV, QT, WebM, AVI, DIVX, FLV, F4V, WMV, ASF, MPG, MPEG, MPE,
  VOB, TS, MTS, M2TS, M2T, 3GP, 3G2, OGV, RM, RMVB, MXF, DV, WTV, DVR-MS, NUT.

A file with a name ending in one of these that turns out to be damaged, or not
really that kind of file, fails on its own; the rest of the batch carries on.

### What it writes

34 formats: 25 sound and 9 video. The **Convert to** list only shows the ones
the bundled FFmpeg can actually write, so a batch never stops half way because
an encoder was missing.

Sound formats, in the order the list offers them:

- MP3 audio -- plays everywhere
- M4A audio (AAC) -- Apple devices and phones
- M4B audiobook -- remembers your place in book players
- Opus audio -- smallest files for speech
- Ogg Vorbis audio -- open format
- FLAC -- lossless, smaller than WAV
- WAV -- uncompressed, for editing
- AAC audio stream (.aac)
- AIFF -- uncompressed, Apple
- Apple Lossless (ALAC, .m4a)
- WMA -- Windows Media Audio
- CAF -- Core Audio Format
- AC-3 (Dolby Digital) -- DVD and home theater
- E-AC-3 (Dolby Digital Plus)
- MP2 -- broadcast and DVD audio
- WavPack -- lossless
- TTA (True Audio) -- lossless
- MKA -- Matroska audio, lossless FLAC inside
- WebM audio (Opus) -- for web pages
- M4R -- iPhone ringtone
- Speex -- low bit rate speech
- AMR narrowband -- phone voice memos
- AMR wideband -- clearer phone voice
- AU -- Sun and Java audio
- Wave64 -- WAV for files over 4 GB

Video formats:

- MP4 video (H.264) -- plays everywhere
- MP4 video (H.265, HEVC) -- half the size, newer devices
- MKV video (H.264) -- keeps every audio and subtitle track
- WebM video (VP9) -- for the web
- MOV video (H.264) -- QuickTime and Apple editing
- AVI video (Xvid) -- older players and TVs
- WMV video -- Windows Media
- MPEG-2 video -- DVD players
- Ogg video (Theora) -- open format

#### What the formats decide for you

Some formats only accept certain settings. Quill Converter makes the file right
rather than letting it fail:

- **Sample rates.** AC-3, E-AC-3, MP2, Opus, WebM audio, Speex and AMR only
  accept certain sample rates. If a preset or Advanced Options asks for one
  they do not accept, the file gets the nearest rate the format does accept.
  AMR narrowband is always 8 kHz and AMR wideband 16 kHz.
- **Channels.** AMR is always mono, so a stereo file is mixed down.
- **Bit rates.** Lossless and uncompressed formats (WAV, FLAC, AIFF, ALAC, CAF,
  WavPack, TTA, MKA, AU, Wave64) ignore a bit rate, because it means nothing to
  them.
- **Byte order.** AIFF and AU are written the way those formats require, so an
  AIFF made by Quill Converter opens everywhere.
- **32-bit.** Choosing 32-bit in Advanced Options for WAV, Wave64 or CAF
  gives real 32-bit floating point.

### Converting video

- **Video to a sound format** keeps its sound. This is how you get the audio
  out of a recorded lecture, a film or a music video.
- **Video to a video format** keeps it a video, with the picture re-encoded in
  the new format.
- **A sound file queued for a video format** is skipped, because a video needs
  a picture. The end-of-run summary says how many were skipped and why.
- **Every audio track is kept** in MP4, MKV, MOV and WebM -- a described-audio
  track or a second language comes through. The other video formats keep the
  first audio track.
- **Subtitles** are kept in MKV.
- **Effects apply to the sound** of a video conversion too, so "Louder dialogue
  for films and TV" on a film gives you a new film with clearer speech.
- **Video files are converted one at a time**, because a video encoder already
  uses every core of the computer. Several at once would only make each slower.
- **The graphics card does the heavy lifting when it can.** MP4, MKV and MOV
  video (H.264) and MP4 H.265 are encoded on the computer's graphics chip when it
  has a video encoder -- NVIDIA, Intel or AMD, which most Windows computers
  have -- typically several times faster than on the processor. Quill
  Converter tries it once per session with a fraction of a second of test
  picture and uses it only if it works; if a real conversion on it ever fails,
  that file is converted again on the processor, and the processor is used for
  the rest of the session. There is nothing to set. WebM (VP9), AVI, WMV,
  MPEG-2 and Ogg Theora always use the processor.

#### Video presets

When the format is a video format, the Preset list offers:

- **Same quality (recommended)** -- looks the same as the original, at the
  original size.
- **Phones and the web, up to 1080p** -- good quality in a noticeably smaller
  file.
- **Smaller file, up to 720p** -- for sharing and messaging; about a quarter of
  the size.
- **Smallest file, up to 480p** -- for slow connections and small screens.
- **Change the container only (fastest, no quality loss)** -- copies the
  picture and sound untouched into the new format. It takes seconds rather than
  minutes, but effects cannot apply (you are told they were skipped), and some
  combinations of picture and sound do not fit every container. When that
  happens the file fails with a reason that says so; choose one of the other
  presets instead.

A size limit never makes a picture bigger: a 480p video on "up to 1080p" stays
480p.


### Compare the converted picture

Before you convert a whole film, you can check how one moment of its picture
will look with your settings. This runs on your own computer and needs no key
and no account.

1. Select a video in the queue and choose the video output format and settings.
   Press **Alt+Enter** to read the source properties and which tracks the
   chosen format can keep.
2. Press **Ctrl+Alt+P** (**Convert > Compare Converted Picture...**). Type a
   time in seconds from the start of the trimmed output, such as 90 for a
   minute and a half in, and press **Enter**. The time must be 0 or more:
   anything else, "nan", "inf" and a negative number included, is refused with
   "Enter a time in seconds, 0 or more." A time at or after the end of the
   part you kept is refused with "Choose a time inside the trimmed output.",
   and one past the end of the video with "The selected time is past the end
   of the source." Quill Converter encodes up to two seconds starting there.
   Press **Ctrl+Enter** while it works to stop.
3. The **Compare pictures** window opens on **Converted**. Use the Up and Down
   arrow keys to switch to **Source** and back. Tab to read each file's
   measured dimensions, frame rate, duration and track details. The encoded
   sample has its own measured duration.
4. The frame is shown in the family's picture panel, the same one QUILL Scan
   and its Picture Maker use. It fits the window as you make the window larger
   or smaller, and it is never a Tab stop: it is there for anyone looking with
   you, and your screen reader says nothing about it, because the measured
   properties beside it already say what it shows.
5. To inspect a frame in another app, choose **Save selected picture as
   PNG...** (Alt+S) and give a new file name. The saved frame is at most 960
   pixels wide. Press **Escape** to close the comparison.
6. To look closer in QUILL Studio, choose **Inspect in QUILL Studio...**
   (Alt+I). See "Inspect the frames in QUILL Studio" below.
7. After a full conversion, select the queue item and press **Alt+Enter** to
   read the properties of its finished output from the last batch.

The comparison works for video that is re-encoded. Audio-only output, Change
the container only and Broadcast polish cannot supply this preview; it says
"Picture comparison requires a video re-encode with local encoder settings."
A track is called described audio when its metadata marks it that way.

#### Inspect the frames in QUILL Studio

QUILL Studio's picture inspector can look at a frame more closely than
Quill Converter does. Quill Converter only hands the frames over, and only
when you ask; it does not describe them itself and sends nothing anywhere.

- In **Compare pictures**, select **Source** or **Converted** and choose
  **Inspect in QUILL Studio...** (Alt+I).
- Or, after closing the comparison, press **Ctrl+Alt+Shift+O** (**Convert >
  Inspect Compared Frames in Studio...**). It uses the last comparison and
  starts with the converted frame. If you have not compared a picture yet, it
  says "Compare a converted picture first, with Ctrl+Alt+P."

QUILL Studio opens your chosen frame in its inspector. When you close the
inspector, the other frame opens. If Studio is already running, it opens them
once you close any window open in it. Anything after that, AI included,
follows Studio's own settings and asks Studio's own questions. Quill Converter
keeps both frames as PNG files in its data folder, under
`converter-studio-frames`, for a week.

If QUILL Studio is not installed beside Quill Converter, you are told so and
asked whether to save the selected picture as a PNG instead. Choose **Yes** to
pick a file name; you can open that copy in Studio later with its **Open
picture in Inspector...** command (Ctrl+Alt+Shift+O in Studio).

#### Save a safe copy of a frame

**Save safe copy of selected frame...** (Alt+F) makes a new PNG you can share.
First it asks for black rectangles to cover anything private, one a line:
left, top, width and height, each as a percentage of the picture. Leave it
empty to keep every pixel, then Tab to OK. The **Review safe picture copy**
window then shows the result, its size and the rectangles, with two boxes of
your own words: **Short alternative text** and **Extended description**.

Check **Embed this reviewed text in this PNG copy** (Alt+E) only if you want
those words saved inside this PNG; it is off by default. If Embed is checked
while both boxes are empty, nothing is saved and you are told "Enter
accessibility text before approving it." The short text goes in the IPTC Alt
Text (Accessibility) field that websites and publishing tools read, the
extended description in Extended Description (Accessibility), and both in the
description photo apps show, with a note that you approved them in Quill
Converter and when. The copy is opened again and checked before it is saved.
**Choose new file...** asks for a new file name, and an existing file is never
written over. The copy starts from fresh pixels with none of the original's
metadata, and the video and the finished conversion are not changed.

**Copy picture with description...** (Alt+C) copies this safe copy, black
rectangles and all, so its **Short alternative text** arrives as alt text when
you paste it into Word, an Outlook email or a web editor. A list asks how to
copy it: **Picture with its description as alt text** (the first choice),
**Picture only, as a bitmap**, **Picture only, as PNG**, **Description only,
as text**, **Picture as a file** (for File Explorer or an email attachment),
or **All of these at once**, where each program takes what it understands. The
list opens on the choice you made last; that is remembered until you close
Quill Converter. You hear once what was copied. A decorative picture copies
with empty alt text, so screen readers skip it. Nothing is sent or saved. The
idea is from Kelly Ford's QuickDescribe.

#### Write a description for the selected version

In **Review safe picture copy**, choose **Review or suggest alt text...**
(Alt+S). The **Alternative text** window is laid out in the order of the job,
which is also its Tab order.

1. **Purpose of the picture** (Alt+P), where focus starts, says why the
   picture is there. The choices are in the order the W3C images tutorial
   uses:
   - **Informative** -- it shows something that matters where it is used. The
     default.
   - **Decorative** -- it adds nothing. Its alternative text is empty on
     purpose, so screen readers skip it, and nothing is sent to AI. You hear
     "Decorative: the alternative text is empty on purpose, so screen readers
     skip the picture. Your words are kept, read only, until you choose
     another purpose." The words you had written stay in the window, read
     only, so you can still read them; choose another purpose to edit them
     again.
   - **Functional** -- a link or a button. Its description says what it does
     or where it goes, not what it looks like.
   - **Image of text** -- mostly words. Its description gives the words
     exactly as written, in reading order, and only the words that can be
     read.
   - **Complex** -- a chart, diagram, map or form. The shorter lengths name it
     and give its main point, and the long description gives the data or
     detail in plain sentences. Choosing Complex moves Description length to
     Long.
2. **Nearby context or intended use** (Alt+C), optional: a sentence about
   where the picture will go helps any suggestion fit.
3. **Description length** (Alt+L): Concise (a phrase), Short (one sentence,
   the default), Medium (two or three sentences) or Long / extended
   description. Each length keeps its own words.
4. **Suggest alt text...** (Alt+S), described below.
5. **Alternative text** (Alt+T): the words for the chosen length. Write
   them, or let a suggestion arrive here to read and change. There is one
   box, so nothing has to be copied across.
6. **Save alternative text as...** (Alt+A) saves the words for the chosen
   length in a new text file.
7. **Copy picture with description...** (Alt+W) copies the picture with the
   words for the chosen length as its alt text, in the format you choose, as
   described above.

Close the window with **Escape**. The Short and Long words come back into the
two boxes of **Review safe picture copy**, ready for optional embedding.
**Embed** is always unchecked when you come back, even if you had checked it,
so that only words you have read go into the copy: read the two boxes, then
check **Embed** (Alt+E) again if you want them saved. For a decorative picture
the two boxes stay empty and read only, **Embed** is unavailable, and a
sentence says why: nothing is written into the copy. The words you kept are
not lost; choose another purpose to use them again.

Suggestions are optional. They need a model that can see pictures, on either
of two choices in **Choose Your AI**: **My ChatGPT plan**, signed in with
**AI > Accounts and Usage > Use My ChatGPT Subscription** (Alt+F5), which counts toward your plan's
allowance and needs no API key; or **My own key**, with billing turned on.
QUILL's free AI does not describe pictures. The purpose steers what the AI
writes. **Suggest alt text** first shows the selected picture's fingerprint,
the service (on the plan, your ChatGPT account), the endpoint, the model, the
instructions and, for your own key, the separate API billing, and asks once. Approving sends the reviewed PNG pixels and those
instructions once, for all four lengths. The suggestion arrives in the
**Alternative text** box as plain words: any Markdown, such as stars for bold
or hashes for headings, and any invisible characters are removed first. Lengths
with no words get theirs too; if the box held words of your own, you are asked
first whether to replace them. If you change the purpose, drafts
written for the old one are cleared.

If the question names an unexpected service or model, choose **No**. You can
still type or copy text. If a request fails or returns incomplete drafts, your
words stay as they were. Choosing **Suggest alt text** again
starts a new approval and may cost again. Safe Mode keeps suggestions off. To
keep words beyond this review, save a text file or embed the reviewed
description before closing.

If a destination already exists, choose another file name. To check another
set of rectangles, go back and review the new version before attaching its
text. Press **F1** for help with the focused control.

#### Revise a non-sensitive still as a separate candidate

For example, you might want a different background in a still from a video
of a toy train. In **Compare pictures**, select **Source** or **Converted**,
open **Save safe copy of selected frame**, and review the prepared pixels.
Choose **Revise this copy with AI...** (Alt+V). Check **I confirm this is a
non-sensitive picture** (Alt+N), type the change in **Requested change**
(Alt+C), and choose **Review request...** (Alt+R).

Read the selected frame label, PNG fingerprint, named service, endpoint,
model, instructions and separate billing notice. Choose **No** to return
without sending. Approving sends that still and the requested change once.
A supported picture-edit service and a billing-enabled own key are required.
The result may change details beyond those named in your instructions.

When the candidate arrives, use the arrow keys in **Compare versions**.
**Save candidate as a new PNG...** (Alt+S) keeps it. Close the window to
discard the candidate. Closing a request already sent can discard its result,
but the provider may still charge for processing. Your recording, conversion
output and original descriptions remain available. Review descriptions afresh
for the candidate. For privacy masking use the local black rectangles.
Safe Mode, missing credentials and a declined or failed request leave local
editing and export available.

### What you learned, and where to go next

You know what goes in and what comes out, and that a video can become sound or
stay a video. When a format is fussy, Quill Converter makes the file right
rather than letting it fail. Ctrl+Alt+P shows you one moment of the converted
picture first, and a frame can be saved as a safe, described copy. Chapter 3
is about how the result sounds.

## Chapter 3: Making it sound right

A preset decides the quality of the result. An effect fixes something in the
sound on the way through. A preview lets you hear both before you spend time
converting a whole batch.

### Sound presets

When the format is a sound format, the Preset list offers:

- **Just convert (no processing)** -- a pure format change. The default.
- **MP3 320 kbps (maximum quality)**, **MP3 192 kbps**, **MP3 128 kbps
  (small)**.
- **Podcast (MP3, spoken word)** -- mono MP3 for talk, with a rumble filter.
- **Audiobook (M4B)** -- mono M4B at a compact bit rate.
- **Voice memo (small MP3)** -- mono, 22 kHz, tiny files for spoken notes.
- **Web voice (Opus)** -- mono Opus at a low bit rate, the smallest for the
  web.
- **Archival (FLAC, lossless)** -- keeps the original rate and channels.
- **Hearing-aid mono** -- everything mixed down to one channel.

Each preset is spoken with a sentence about what it is for. The **Convert to**
choice always wins over a preset's own format, so you can take the Podcast
preset and still ask for Opus. Quill Converter remembers your last sound preset
and your last video preset separately.

### Effects

The **Effects** choice (Alt+E) is what to do to the sound on the way through.
Each recipe is named for the problem it solves, so you do not need to know what
a de-esser is to use one.

- **No effects** -- the sound is converted exactly as it is.
- **Clean up speech** -- removes rumble, hum and steady background hiss, softens
  harsh s sounds, and sets a comfortable listening level.
- **Podcast ready** -- cleans the voice, evens out loud and quiet speakers, and
  meets the podcast loudness standard of -16 LUFS (loudness units relative to full scale).
- **Audiobook, ACX ready** -- rumble filter, gentle noise reduction and the ACX (Audiobook Creation Exchange)
  loudness window of -20 LUFS with peaks held under -3 dB, as Audible requires.
- **Clearer voice for listening** -- lifts the frequencies that carry
  consonants, trims muddiness, and evens out the level; easier on the ears and
  on hearing aids.
- **Louder dialogue for films and TV** -- brings speech forward over music and
  effects, then evens out the loudness so explosions and whispers sit closer
  together.
- **Night listening** -- quiet parts come up and loud parts come down, so you
  can listen at low volume without reaching for the control.
- **Music, streaming loudness** -- normalizes to -14 LUFS, the level Spotify,
  YouTube and Apple Music play at, with a safety limiter.
- **Broadcast standard, EBU R128** -- normalizes to -23 LUFS, the loudness
  standard for television and radio.
- **Remove electrical hum** -- notches out 50 and 60 Hz mains hum and its first
  harmonic, and the rumble below it.
- **Reduce background noise** -- takes down steady hiss, fan and
  air-conditioner noise.
- **Remove long silences** -- cuts every pause longer than half a second;
  lectures and voice memos get shorter without losing a word.
- **Bass boost** -- adds warmth and weight to thin-sounding music or small
  speakers.
- **Custom** -- the effects you chose in the Custom Effects dialog.

#### Custom Effects

**Custom Effects...** (Alt+S on the main window, or Ctrl+E from anywhere) puts
every effect on one page. It opens showing exactly what the current Effects
choice does, so you can pick "Podcast ready", open Custom Effects, and change
one thing. Pressing OK makes the result your **Custom** recipe and selects it.

Check boxes, in the order they are applied:

- **Remove low rumble** -- cuts the rumble below 30 Hz: traffic, handling noise,
  air conditioning.
- **Remove electrical hum** -- the 50 and 60 Hz mains hum a ground loop or a
  cheap cable adds.
- **Reduce background noise** -- steady hiss and fan noise, gently.
- **Remove long silences** -- every pause longer than half a second.
- **De-ess (soften harsh s sounds)**.
- **Voice clarity** -- lifts consonants and trims muddiness.
- **Bass boost** -- six decibels of warmth below 100 Hz.
- **Treble boost** -- brightness above 4 kHz.
- **Dialogue boost (films and TV)** -- speech forward over music and effects.
  The result is stereo.
- **Compress dynamics** -- evens out loud and quiet passages.
- **Speech leveling** -- brings each phrase to a similar level, quickly; good
  for a speaker who drifts away from the microphone.
- **Night mode leveler** -- slowly rides the volume for listening quietly.
- **Peak limiter** -- stops any peak going above -1 dB, so a loudness boost can
  never clip. Recommended whenever loudness or gain is on.

Then:

- **Loudness target** -- no normalization, Audiobook / ACX (-20 LUFS), Podcast /
  streaming (-16 LUFS), Music streaming (-14 LUFS), or Broadcast TV and radio,
  EBU (European Broadcasting Union) R128 (-23 LUFS).
- **Gain in decibels** -- a flat volume change from -30 to +30. 0 changes
  nothing.
- **Playback speed** -- from 0.5 to 2.0, without changing pitch. 1.0 is
  unchanged.
- **Fade in** and **Fade out**, in seconds, up to 30.
- **Keep from, seconds into each file** -- start every converted file this far
  in. Handy for trimming an intro, or making a ringtone.
- **Keep until, seconds** -- stop every converted file here. 0 keeps everything
  to the end.

Keep from and Keep until apply to every file in the run, whichever effect
recipe is chosen, and they are remembered until you change them. When they are
set, Quill Converter says so as part of what Convert will do. Chapters follow
the cut: a chapter partly inside the kept part is trimmed to it, one wholly
outside is dropped, and the rest are shifted so the first starts at zero.

### Preview: hear it before you convert

- **Play Preview** (Alt+Y, or Ctrl+P) plays fifteen seconds of the highlighted file,
  or of the first file in the queue, exactly as it will sound after conversion.
  The clip is really encoded through the chosen format and effects and then
  played back, so a low bit rate sounds like a low bit rate.
- **Hear Original** (Alt+G, or Ctrl+Alt+O) plays the same fifteen seconds
  untouched, so you can compare the two back to back.
- Press either one again to stop.

The fifteen seconds start a quarter of the way into the file, and never more
than 30 seconds in, because the first seconds of most recordings are silence, a
jingle or somebody asking whether the microphone is on. For a video format you
hear the sound the new video will have.

Play Preview also times its own encode. While it plays, the status bar says what
the whole queue should take and how large it should be on this computer, scaled
from those fifteen seconds, for example "Preview estimate: The sample took 2
seconds to make. At that pace converting the 3 files in the queue should take
about 4 minutes and be about 96.0 MB on this computer. This is an estimate."
It also says that fifteen seconds of one file do not prove the rest. The line
is written, not spoken, so it never talks over the preview; read the status bar
to hear it. It stays until the next thing the Converter does replaces it, so
press Play Preview again after changing a setting. There is no estimate for a
video format (the preview encodes only the sound), for copying the sound
without re-encoding, or when the batch keeps only part of each file.

### What you learned, and where to go next

Choose a preset for the quality, an effect for the problem, and press Ctrl+P to
hear fifteen seconds before you commit. Custom Effects (Ctrl+E) lets you take a
recipe and change one thing. Chapter 4 is about chapters.

## Chapter 4: Chapters

Chapter marks are how you find your way around a long recording without seeing
a waveform, so Quill Converter treats them as part of the content. This chapter
covers where they come from, writing your own, where they end up, editing them
in the Chapter Workbench, and joining and splitting files by chapter.

### Where chapters come from

The **Chapter marks** choice (Alt+K) says where the converted files' chapters
come from:

- **Keep each file's own chapters** -- the default. Chapters already in the
  file are carried across as they are.
- **Use the chapter list beside each file (.cue, .chapters.txt, Audacity
  labels, .chapters.json)** -- chapters you wrote yourself. See below.
- **Find chapters at the pauses** -- a chapter starts at every pause of two
  seconds or more, and no chapter is shorter than 20 seconds.
- **A chapter every 5 minutes**, and every **10**, **15**, **30** or **60
  minutes** -- evenly spaced chapters titled Part 1, Part 2 and so on, for a
  lecture or a ten-hour recording. A last piece under a minute joins the one
  before it.
- **Remove all chapters** -- the converted files have none.

To see whether a file already has chapters, highlight it and press Alt+Enter
(File Properties).

#### Writing your own chapters

You can define chapters for any file, in any format, with a text file. Put it
beside the source with the same name and `.chapters.txt` on the end: for
`Lecture 3.mp3`, that is `Lecture 3.chapters.txt`. One chapter per line, the
time first:

```
0:00 Welcome
1:30 Questions
1:02:05 Summary
```

Times are minutes and seconds, or hours, minutes and seconds (h:mm:ss). Then
choose **Use the chapter list beside each file** and convert.

Quill Converter also accepts, beside the file and with the same name:

- `name.cue` -- a CUE sheet.
- `name.chapters.json` -- Podcasting 2.0 chapters.
- `name.labels.txt` -- labels exported from Audacity.
- `name.txt` -- if it reads as a chapter list. A transcript or other text is
  ignored.

A file with no chapter list beside it keeps its own chapters.

#### Where chapters land

- **Inside the file**, written by FFmpeg: MP3 (ID3 CHAP and CTOC frames), M4B,
  M4A, Apple Lossless, M4R, MP4, MOV, MKV, MKA, WebM, WebM audio, Opus, and
  WMA and WMV.
- **As chapter comments** (CHAPTER001, CHAPTER001NAME and so on, the
  convention their players read): Ogg Vorbis, FLAC, Speex and Ogg video.
- **In a .cue sheet beside the file**: every other format -- WAV, AIFF,
  WavPack, AC-3, the AAC stream, MP2 and the rest -- has no place for chapters
  inside the file, so a `.cue` sheet with the same name is written next to the
  converted file.

Nothing is silently lost: where a format cannot hold chapters inside the file,
look beside the converted file for its `.cue` sheet.

#### Chapter Workbench

**Queue > Chapter Workbench...** (Ctrl+H, or the **Chapter Workbench...**
button) opens the highlighted MP3, M4B or M4A in the Chapter Workbench,
the same one QUILL's Audio Studio uses. It has a player, so you can hear the
book and work at the playhead:

- rename a chapter, split one at the playhead, set a chapter's start to the
  playhead, and merge chapters;
- find chapters at silences;
- import and export chapter lists: Audacity labels, CUE, timestamps,
  Podcasting 2.0 JSON and CSV (comma-separated values);
- edit the book's details -- book title, author, narrator, genre and year --
  and, with **All tags...**, every other tag and the cover art in the Tag
  Editor (see [Editing tags](#editing-tags));
- save: an MP3 is saved in place, with only its tags rewritten; an M4B or M4A
  whose tags alone changed is also saved in place, while changed chapters in
  one are saved as a new file (Save As), losslessly;
- split the book into one file per chapter.

The player is libmpv, bundled with both downloads, so it seeks exactly in every
format.

For any other format, the Workbench explains the other routes: write a chapter
list beside the file and choose it in Chapter marks, or convert the file to M4B or
MP3 first and open that.

Preview and Hear Original ignore chapters; they play fifteen seconds of sound.

### Join into One File

**Convert > Join into One File...** (Ctrl+J) joins every file in the queue, in
queue order, into one sound file. A folder in the queue contributes its files in
name order.

1. Put the files in order. Alt+Up and Alt+Down move the highlighted file.
2. Choose a sound format, preset and effects as usual.
3. Press Ctrl+J and choose where to save the joined file.

The joined file gets one chapter per source. Each chapter is named from the
source's title tag, or from a tidied file name when it has none: "01 - Intro"
becomes "Intro". The chapters go wherever the format keeps them (see [Where
chapters land](#where-chapters-land)): inside the file for MP3, M4B, M4A, Apple
Lossless, MKA, M4R, Opus and the other formats that hold chapters; as chapter
comments for Ogg Vorbis, FLAC and Speex; and in a `.cue` sheet beside the file
for the rest. Files with different sample rates or channel counts join cleanly.

Join needs at least two files and a sound format; a video format is refused with
a reason.

### Split by Chapters

**Convert > Split by Chapters** (Ctrl+Shift+S) makes one file per chapter from
every queued file that has chapters: an audiobook, a podcast episode, a film.

Split uses the same **Chapter marks** choice as Convert, so it can cut where the
file has no chapters of its own:

- **Keep each file's own chapters** and Split cuts at the chapters already in
  the file.
- **A chapter every 30 minutes** and Split cuts a ten-hour recording into
  30-minute files.
- **Find chapters at the pauses** and Split cuts at the pauses.
- **Use the chapter list beside each file** and Split cuts exactly where your
  list says.
- **Remove all chapters** is about what a converted copy keeps, so Split uses
  each file's own chapters instead, and the summary says so.

The pieces go into a folder named after the source, inside the output folder.
Each file is named with its number and chapter title, for example "01 - Chapter
title", and tagged with that title and its track number. The chosen format,
preset and effects apply to every piece. Files without chapters are named in
the summary and left alone.

### What you learned, and where to go next

You can keep a file's chapters, write your own in a plain text file, find them
at the pauses, or have one every few minutes. You know where they land in each
format, and that nothing is silently lost. Join (Ctrl+J) makes many files one
book, and Split (Ctrl+Shift+S) makes one book many files. Chapter 5 is about
the queue.

## Chapter 5: Working with the queue

The queue is the list of files waiting to be converted. This chapter covers
filling it and ordering it, editing tags, what happens during and after a
conversion, and the Advanced Options for when a preset is not quite right.
Closing Quill Converter does not clear it: add, reorder, remove and clear
changes are written locally, and the same editable list returns at the next
launch. Nothing in that list starts by itself.

### Managing the queue

- **Add files:** Alt+A, or File > Add Files... (Ctrl+O).
- **Add a folder:** Alt+O, or File > Add Folder... (Ctrl+Shift+O). A folder is
  scanned right through its sub-folders, and the output reproduces its folder
  layout. To take only the top level, clear **Look in subfolders too** in
  Advanced Options.
- **Paste files** copied in File Explorer: Ctrl+V. In a text box, such as the
  Output folder, Ctrl+V pastes text as usual.
- **Drag and drop** files or folders onto the list.
- **Reorder:** Alt+Up and Alt+Down move the highlighted row.
- **Remove:** Delete in the list, the Remove button (Alt+R), or Queue > Remove
  from Queue (Ctrl+Delete). Nothing is deleted from disk.
- **Clear the queue:** Queue > Clear Queue (Ctrl+Shift+Delete).
- **Keep working after a missing path:** if a file is moved or a drive is
  disconnected, its row says "missing" instead of disappearing. The row can
  be removed, reordered or cleared; reconnect the drive or move the path back
  and the row is usable again.
- **When the queue cannot be saved:** the files remain active in the open
  window. Help > Activity (Shift+F9) records the write failure with **Retry**
  and **Open Folder**. Retry saves the queue as it is now, including changes
  made after the first failure.
- **File Properties:** Alt+Enter describes the highlighted file: its length,
  size, container, overall bit rate, tags, each video, audio and subtitle track,
  whether it has cover art, and its chapters. The last lines describe **the
  drive the file is on**: its letter or network share name, its label, what
  kind of drive it is (local disk, removable drive, network drive, CD or DVD
  drive) and its file system, then **Drive capacity**, **Drive used** (with
  the percentage) and **Drive free**. Sizes use File Explorer's units (KB, MB,
  GB, TB, counted in 1,024s) followed by the exact number of bytes. Check
  **Drive free** before a long conversion into the same folder: for example
  "Drive free: 1.48 GB (1,589,137,408 bytes)" is too little for a two-hour
  WAV. If the drive cannot be read (removed, not ready, an unreachable network
  share, or not allowed), that is one line saying why and everything else
  still shows. The window only reads; nothing on the drive changes.

Adding the same file twice queues it once. A file that is not a media file is
left out, and the announcement says how many were. Queue persistence is local
only: it makes no network request, and in Safe Mode it has the same no-start
behaviour as an ordinary launch.

### Editing tags

**Queue > Edit Tags...** (Ctrl+T) opens the Tag Editor on the highlighted file:
the same editor Audio Studio uses, built into Quill Converter so nothing else
needs installing. Its 26 fields and the cover art are spread over five pages:

- **Main** -- title, subtitle, artist, album, album artist, track and disc
  (each a number of a total), genre and year.
- **Details** -- original release date, comment, lyrics or transcript,
  grouping, language, beats per minute, and a Part of a compilation check box.
- **Publishing** -- composer, conductor, publisher, copyright, encoded by and
  ISRC (International Standard Recording Code).
- **Sort order** -- sort title, sort artist, sort album and sort album artist.
- **Cover art** -- what the current cover is, with **Load image...** (a JPEG
  or PNG, up to 8 MB), **Save image as...** and **Remove image**.

Control+Tab moves to the next page and Control+Shift+Tab to the previous one;
Tab moves between the fields.

Press OK and the tags are written into the file; the sound itself is not
touched, and chapter marks are kept. Cancel changes nothing.

The Tag Editor works on MP3, M4A, M4B and MP4 files. For another format, such
as FLAC or WAV, Quill Converter says so rather than risk damaging it: convert it
to one of those four first -- its tags come along -- and edit the converted copy.
Tags also travel through every conversion by themselves, and the Chapter
Workbench has the five fields an audiobook needs in its Book details, with an
**All tags...** button that opens this same editor.

### During and after a conversion

- **Stop:** Ctrl+Enter or the Stop Converting button. Stop is immediate: the file
  being converted stops too, and its unfinished output is removed, so nothing
  half-written is left in the output folder. Files already finished are kept.
  The run ends by saying so: how many converted and where, how many were not,
  and that Retry in Activity (Shift+F9) converts only those. The Conversion
  Report lists the stopped ones as "Not converted (stopped)". A Join stops
  the same way, part way through a file, and saves nothing. A finished Join
  names the file and its folder, and is kept in Activity with Open Folder.
- **Progress** is counted inside each file, not only by files finished: a single
  two-hour audiobook moves from 0 to 100 like a queue of fifty songs does. It is
  announced at 25, 50 and 75 percent, and the status bar and the tray icon's
  tooltip update about once a second -- "Converting Book.m4b: 42 percent, about 3
  minutes left", or "Converted 3 of 10, 47 percent overall" for a queue -- so a
  conversion running in the tray is still something you can check on. The time
  left appears once there is enough to estimate from. The **Progress** bar under
  the buttons moves with it.
- **Conversion Report** (Ctrl+R) lists every file: converted (with its new
  name, and a note when there is one -- where its chapters went, or that
  subtitles a container cannot hold were left out), skipped, or failed with the
  reason. It also says what settings were
  used, where the files went and how long it took. **Copy All** puts the whole
  report on the clipboard, ready to paste into an email.
- **Open Output Folder** (Ctrl+Shift+F) opens the folder in File Explorer.
- **Open Output Folder When Done** (Ctrl+Shift+W) is a check item on the Convert
  menu: when checked, the output folder opens by itself when a conversion
  finishes.
- **Cover art** is carried into the converted copy where FFmpeg would drop it:
  MP3, MP2, M4A, M4B, M4R, FLAC, Ogg, Opus, Speex, WAV and AIFF. Text tags
  such as title, artist and album are normally kept as well.

#### Why a file failed

A failure is explained in plain words first, then FFmpeg's own last line, which
support may ask for. The explanations are:

- The file has no track of the kind this format needs -- for example, a sound
  file cannot become a video.
- The file could not be found; it may have been moved, renamed or deleted.
- The file is damaged, or is not really the kind of file its name says.
- Windows refused access to the file or the output folder.
- The output drive is full.
- That combination of tracks cannot be copied into this container; choose a
  preset that converts rather than copies.
- The chosen format could not accept this file's sound or picture settings.
- The file is copy-protected and cannot be converted.
- This file uses a codec the bundled FFmpeg cannot read.
- The file has no sound track to convert -- for example, a video with no audio.

### Advanced Options

**View > Advanced Options** (Ctrl+Alt+V) is a check item that shows or hides an
**Advanced** section in the main window, just above the Convert button. Showing
it moves focus to its first control, and Quill Converter remembers whether it
is shown. Its settings shape the same Convert as everything else on the page.

Every setting starts on its neutral choice -- use the preset, or keep the
file's own -- so showing the section to look around changes nothing.

- **Bit rate (size and quality)** (Alt+Z) -- 32 to 320 kbps for compressed formats.
  For speech, such as a voice recording or a podcast, 64 kbps is plenty, and
  32 or 48 kbps keep a spoken file smallest; choose Mono under Channels too,
  which halves the size again. Use 128 kbps and up for music. Ogg Vorbis cannot
  go below 48 kbps, so a lower choice gives an Ogg file at 48; for the smallest
  speech file, choose Opus. Lossless formats ignore the bit rate.
- **Sample rate** (Alt+M) -- resample every file to this rate. A format that
  cannot take it gets the nearest rate it can.
- **Channels** (Alt+N) -- mono or stereo. Mono halves the size of speech.
- **Bit depth** -- 16, 24 or 32-bit float for WAV, AIFF, FLAC and the
  other lossless formats. Compressed formats ignore it.
- **If a file already exists** (Alt+X) -- number the new one (the default,
  which never destroys anything), skip it, or replace it.
- **Broadcast polish** -- runs each converted file through the OptiLab
  Core engine: Podcast Leveler for speech, Stream Polish for music, Smooth
  Limiter for peaks. Off by default, and unavailable when the build does not
  include it.
- **Look in subfolders too** -- a check box, on by default. When a
  folder is in the queue, its subfolders are converted too, and the same folder
  layout is rebuilt in the output folder.

### Sending files to WordPress

If you look after a WordPress website, Quill Converter can put what it made
straight into your site's Media Library. Choose
**File > Upload to WordPress...** (**Ctrl+Alt+W**). The file window opens in
your last output folder; choose one file or several.

Each file is checked first: if the same file is already on the site, you are
asked whether to use the one there. As each file goes you hear how far along
it is, such as "Uploading 2 of 5". When they are done, their web addresses
are on the clipboard, one per line, ready to paste into a page.

You connect your site once, in QUILL or QUILL Lite, with Connect a Site in
the WordPress submenu of their File menu.

### What you learned, and where to go next

You can add, reorder and remove files, see what is inside one with
Alt+Enter, and edit its tags with Ctrl+T. Ctrl+Enter stops a conversion as
well as starting it, and the Conversion Report (Ctrl+R) says what happened to
every file and why. Chapter 6 is about converting from a link.

## Chapter 6: Converting from a link

Quill Converter can download the sound of a video from YouTube and many other
sites, and of a whole playlist or channel, and put it straight into the queue.

### Convert from URL

**From URL...** (Alt+L, or File > Convert from URL..., Ctrl+U) takes a web
address -- YouTube and many other sites -- and downloads its audio. Quill
Converter first reads the link, without downloading anything, to find out what
it is:

- **One video.** Its audio downloads, with progress in the status bar, and
  joins the queue.
- **A playlist.** The **Download a Playlist or Channel** window says how many
  videos it has and asks **How many**: all of it, or the first 10, 25 or 100.
  A link to one video inside a playlist (a YouTube address with both `v=` and
  `list=`) also asks **What to download**: only that video, or the whole
  playlist.
- **A YouTube channel.** The same window asks which **Section** -- Videos,
  Shorts or Live streams; only the ones the channel has are listed -- **How
  many** of the newest (10, 25, 100, or all of it, which can be thousands),
  and **Published**: any date, or only the past week, month or year.

Either way, **Skip videos already downloaded from here** is checked: Quill
Converter remembers what it has fetched from each playlist and channel, so
pasting the same link next week downloads only what is new. Clear it to fetch
everything again.

A playlist or channel downloads as one job, exactly like a conversion: the
progress bar, the status bar ("Downloading 7 of 42: the video's title") and
25, 50 and 75 percent spoken; Ctrl+Enter or Stop Converting stops it at once;
and every video that downloaded joins the queue, in order. A playlist's files
are numbered in playlist order ("001 - ..."), a channel's are named by date,
and all of them are tagged with the playlist or channel as the **album** and a
**track number**, so they play in order in any player -- and **Join into One
File** (Ctrl+J) turns a lecture series into one audiobook with a chapter per
video. A video that cannot be downloaded (private, removed, or blocked where
you are) does not stop the rest; the summary counts them and **Conversion
Report** (Ctrl+R) lists each with the site's reason. Long runs pause a few
seconds between videos, so the site does not block your computer.

The downloads are kept in a temporary folder, so when the Output folder is
empty the converted copies go to `Converted` inside your Downloads folder -- a
playlist or channel into its own folder there, named after it.

The downloader, yt-dlp, and the JavaScript runtime it needs for YouTube, deno,
are both included, so nothing is installed. Only download content you have the
right to use; no account or password of yours is sent to the site. Anything
that is not a full `http://` or `https://` address is refused with a plain
explanation. Convert from URL is unavailable in Safe Mode.

### What you learned, and where to go next

Paste a link into Convert from URL (Ctrl+U). One video downloads at once; a
playlist or channel asks how much you want first, and pasting the same link
later fetches only what is new. Chapter 7 is about Auphonic, which processes
your recordings online, and only when you ask.

## Chapter 7: Processing online with Auphonic

### Auphonic (beta)

Auphonic is a beta in Quill Converter, so it is **off until you turn it on**.
While it is off you will not find it anywhere: the four Auphonic rows are not
in the Convert menu, their keys do nothing, and Find a Setting or Command and
Keyboard Shortcuts do not list them. Nothing else in Quill Converter needs it.

To turn it on:

1. Press **Ctrl+,** to open **File > Preferences...**.
2. Check **Auphonic (beta)** (Alt+A), then press Enter.

The Convert menu gains **Process with Auphonic** (Ctrl+Shift+A), **Auphonic
Work Waiting** (Ctrl+Alt+A), **Auphonic Production History** (Ctrl+Alt+H) and
**Auphonic Account** (Ctrl+Alt+Shift+A) straight away, with no restart. Uncheck
it to hide them again. Turning it off only hides Auphonic: your stored token,
your Production History and any work still waiting are all kept, ready for
when you turn it back on.

If you had already used Auphonic in Quill Converter before this switch
arrived -- an Auphonic token stored on this computer, a production in your
history, or work waiting -- it starts on for you, so nothing you rely on
disappears. Everyone else starts with it off.

### What Auphonic does

Auphonic (auphonic.com) is an online service that evens out levels, sets a
standard loudness, filters the sound and can reduce background noise. If you
have an Auphonic account, Quill Converter can send the files in its queue to
it and save the results back here, so you never need Auphonic's website. It
is entirely optional, and no recording leaves your computer until you have
read a confirmation and chosen to send.

**Auphonic is a work in progress in this version.** It has not yet had its
full test with a real Auphonic account, so the menu row reads **Process with
Auphonic (Work in Progress)...** and the confirmation says so first, before
anything is sent. Check the results before you rely on them. Everything else in
Quill Converter works without it.

Everything from here on assumes **Auphonic (beta)** is on.

### Before you start

You need your own Auphonic account and its **API token**, which is on the
account settings page on auphonic.com. Processing uses your Auphonic credits,
exactly as it would on the website; Quill Converter does not estimate what a
production will cost.

The token is kept in **Windows Credential Manager**, never in Quill
Converter's settings, and it is the same stored token the Audio Studio in
QUILL uses -- enter it in either place and both find it.

### Files sent from Studio, Radio and Cast

Three family apps can put a finished file in this queue for you:

- QUILL Studio: **Book Tools > Process with Auphonic in Quill Converter...**
- Quill Radio: **Process with Auphonic in Quill Converter...** in the
  Recordings window
- QUILL Cast: **Episode > Process with Auphonic in Quill Converter...**

The key is **Alt+Shift+Q** in all three. Quill Converter opens, or comes to
the front if it is already running, with the files in the queue in the order
they were sent.

That is all the other app does. It uploads nothing and it does not start
Process with Auphonic. You still choose **Convert > Process with Auphonic**
here, and the confirmation still asks before every upload, with **Cancel**
as the default answer.

The other apps send nothing while **Auphonic (beta)** is off here, or while
they are running in Safe Mode. They say so in one sentence.

### Process with Auphonic

Queue the sound files, then choose **Convert > Process with Auphonic (Work in Progress)...**
(Ctrl+Shift+A). Quill Converter first checks the queue on this computer: a
folder, an empty file, a file larger than the upload limit (8 GB unless you
changed it; see **Where results are saved, and the upload limit** below), or
any sound format other than MP3, WAV, FLAC, Ogg, Opus, M4A, M4B, AAC or AIFF is left
out, and you are told why. A cover image is
fine. A video file is sent too, whole; **Sending a video** below says what
that means. If nothing can be sent, it says so and stops.

The **Process with Auphonic** window then asks for everything at once:

- **Files to send, in queue order.** The files that will go; a video's row
  ends with "(video)". To change the
  order, rename or remove tracks, or add files, use **Multitrack Tracks...**
  (Alt+L) for a multitrack production; for separate productions, use
  Alt+Up and Alt+Down in the queue.
- **How to send them.** **Separate productions** processes each file on its
  own, one after another, all with the same preset. **One multitrack
  production** mixes the files as tracks of one recording -- each person's
  microphone in a conversation, say -- into one result. Track names are the
  file names, in queue order, and it needs at least two files.
- **Production title.** For a multitrack production only: its title, which
  also names the folder its result is saved in. It starts as the first file's
  name. Separate productions use each file's own title instead.
- **Auphonic API token** and **Remember the token on this computer.** Filled
  in for you when a token is already stored. Leave Remember checked to store a
  new one when you send; clear it to use the token this once.
- **Check Account and Load Presets** (Alt+A). Asks Auphonic who the token
  belongs to, how many credit hours are left, and which presets you have
  saved, and shows the answer in the **Account** box. It uploads nothing. If
  the check fails, the reason is shown and the preset list is left alone.
- **Preset.** Your account's default preset, or one of your saved presets.
  The one you used last time is offered even before you check the account.
- **Show only my presets** (Alt+Y). Leaves the presets Auphonic supplies out of
  the list, so only the ones you saved are offered. A preset you have already
  chosen stays in the list even if Auphonic supplied it, and Quill says so.
  If Auphonic's list does not say which presets are its own, nothing is hidden
  and Quill tells you. The choice is remembered for next time.
- **Processing.** **Use the preset's settings** leaves the preset alone.
  **Quick cleanup** uses Auphonic's filtering, leveling and loudness
  normalization instead, at Auphonic's usual settings, and enables **Reduce
  background noise**, which is off unless you turn it on because it can also
  take out quiet background sounds you wanted to keep. **Custom processing**
  uses values you choose yourself in **More Options** (see "More options"
  below). **The preset, with some settings changed one by one** keeps the
  preset and replaces only the settings you pick in **Presets and Audition**
  (see below).
- **Output format** (Alt+F). **Use the preset's outputs**, or one format for
  every production: MP3; AAC, in an M4A file; AAC, in an MP4 file (sound only,
  not a video); Opus; FLAC; WAV, 16-bit; or WAV, 24-bit. A multitrack
  production saves only the final mix. When a video is in the queue the list
  has one more row, **Video, with the processed sound**.
- **Output bitrate** (Alt+B). For MP3, AAC and Opus: how much data each second
  of sound uses, in kilobits per second. Higher keeps more detail and makes a
  larger file. **Use the format's default**, the first choice, lets Auphonic
  pick and sends no bitrate at all. Only rates that format offers are listed;
  changing the format keeps your rate if the new format has it and otherwise
  goes back to the format's default. WAV, FLAC, a video and the preset's own
  outputs have no bitrate, so the list is unavailable and Tab passes it. The
  bitrate belongs to this format only, not to **Also save as** in More
  Options, and it is not stored in a preset you save. Both choices are
  remembered for next time. A bitrate is not a sampling rate: Quill cannot ask
  Auphonic for a particular sampling rate.
- **Tags, Cover and Chapter Marks...** (Alt+M), **More Options...**
  (Alt+O), **Multitrack Tracks...** (Alt+L, multitrack only) and **Presets
  and Audition...** (Alt+D). Four buttons that open smaller windows for the
  extras described below. Nothing is sent
  from any of them; what you choose there is used for this submission and is
  listed in the confirmation.

Press **Review**. If something is missing -- no token, too few files
for a multitrack production, no title -- you are told what, and the window
stays open.

### Multitrack Tracks

Choose **One multitrack production**, then **Multitrack Tracks...** (Alt+L) to
set up the mix. Nothing is sent from this window; **OK** keeps your work for
this submission and **Cancel** throws it away.

The **Tracks, in mix order** list (Alt+T) shows one line per track: its number,
its name and what it will get, such as `2. Music: ducking background role,
gain -6 decibels`. It is a plain list, so you can arrow through it and select
more than one track with Control+Arrow and Control+Space.

- **Move Up** (Alt+U) and **Move Down** (Alt+D), or **Alt+Up** and
  **Alt+Down** from the list. They move every selected track, and the track
  keeps its settings. Quill says where it went, such as "Music moved to
  position 2 of 4."
- **Rename...** (Alt+R). The track's name, which is what Auphonic and the
  summary call it. The file keeps its own name. A name that is empty or taken
  is refused with the reason.
- **Remove** (Alt+V), or the Delete key. Takes the selected tracks out of the
  mix. Your files are not touched and stay in the queue.
- **Add Files...** (Alt+A). Adds sound files as the last tracks. A file that
  cannot be sent is listed with the reason.
- **Track Settings...** (Alt+S). Opens the settings of the selected tracks:
  **Role in the mix** (Automatic, Foreground, Background, Ducking background,
  Unchanged), **Track gain**, **Background gain** and **Ducking fade time**
  (for background and ducking tracks only), **Compression**, **Leveler
  strength**, **Noise method**, **Voice filtering**, **Filtering method**,
  **Noise reduction amount**, **Breath reduction**, **Hum frequency** and
  **Hum reduction amount**, **Loop and trim**, **Keep start offset when syncing**,
  **Speech or music**, **Pan** and **Start offset in seconds**. The advanced
  choices are validated against the surrounding settings; for example, breath
  reduction requires a compatible noise method. Studio Voice (beta) remains
  available through Presets and Audition with its separate consent. Every choice
  begins with **Not chosen**, which sends nothing and
  leaves the preset or Auphonic to decide. When more than one track is
  selected, the window shows the values of the first one selected, and
  **only the settings you change are applied to all of the selected tracks**.
  A setting you leave alone keeps each track's own value, so editing three
  tracks at once never flattens two of them to the first one's.
- **Split Channels...** (Alt+H). Select one multichannel source track, then
  choose Split Channels. The local splitter accepts a single audio stream
  with 2 to 32 channels, writing separate mono WAVs in a new folder beside
  the source. Stop discards unfinished files. **Add Files to Mix** adds the
  completed files as new tracks in channel order; the original remains in
  the mix until you remove it. Nothing is uploaded or overwritten.
- **Preview Selected Tracks...** (Alt+P). Select one track to hear it alone,
  or several to hear together and mute the others. **Play** prepares up to
  fifteen seconds of local sound with the selected gain, pan and approximate
  local effects. **Stop** ends preparation or playback. Nothing is sent or
  retained, and no source is changed. This does not reproduce Auphonic
  processing, start offsets, sync, ducking or final mix loudness.
- **Final Mix Settings...** (Alt+M). What belongs to the whole mix: **Even out
  the levels**, **Normalize loudness**, **Loudness measurement** (program,
  dialogue or RMS), **Loudness target**, **Peak limit**, **Dual mono** and
  **Track timing**. Choose "The tracks already start together" when they were
  recorded together; ask Auphonic to line them up only when they have to be,
  which needs about a minute of sound the tracks share. Quill never assumes:
  the summary says which you chose, or that you chose nothing.
- **Summary of the mix** (Alt+X). A read-only text, in plain words, of what
  will be sent: every track in order with the file it comes from, its name
  and its settings, then the final mix, and then anything that stops the mix
  from being sent yet. It changes as you edit, so you can read it before you
  press OK. **OK** stays open and tells you why while the mix cannot be sent,
  such as fewer than two tracks, a ducking fade on a track that is not a
  ducking track, or a ducking track with no foreground or automatic track to
  be lowered under. Nothing is dropped silently.

Per-track settings cannot be combined with **Quick cleanup** or **Custom
processing**, because one would replace the other: Review tells you so. Renaming
and reordering alone can be combined with either. The confirmation lists every
track in order with its settings, so what you approve is what is sent.

#### Timing, track files and the report afterward

If you chose **Ask Auphonic to line the tracks up (Sync Tracks)**, Quill
measures the tracks before it asks you to confirm. Auphonic needs about a
minute of sound the tracks share, and its own limit is about 70 seconds, so a
shorter track is named in the confirmation, under **Before you send**, with its
length. It is a warning, not a refusal: you can still send, or go back and
choose that the tracks already start together.

In **More Options**, **Save each track as** (Alt+K, multitrack only) asks
Auphonic for every track as it was processed, as FLAC or WAV, besides the final
mix. It needs an output format chosen. Quill downloads the zip the way it
downloads everything else, never replacing a file, then unpacks it into a new
folder beside the mix, named after it with "tracks" added, and removes the zip
once every track is out. If the zip is not safe to unpack (a name that would
land outside the folder, too many files, or an impossible size), nothing is
unpacked, the zip is kept as it came, and the report says why. When captions
and a transcript are on, the confirmation also names the tracks as the speakers
the transcript will have, so name each track after the person on it.

When a multitrack production finishes, the report says in plain words what
Auphonic did about timing: which tracks it shifted and by how much, which one
was the reference and did not move, which it could not line up, and, if you
did not ask for Sync Tracks, whether Auphonic suggests it. Auphonic's timing
report has not yet been checked against a real production, so this wording may
change; if Auphonic says nothing about timing, neither does Quill.

### Mix Locally (no account, no upload)

**Mix Locally...** (Alt+L) in Multitrack Tracks mixes the same tracks and the
same settings on your own computer with FFmpeg. It needs no Auphonic account,
sends nothing anywhere, uses no credit and works with no network at all, so it
is also the way to hear what a set of settings does before you spend credit on
a real production.

**It is not Auphonic's result.** Auphonic's levelers, noise reduction,
speech-and-music detection and loudness processing are its own and are not
available offline, so the same settings sound different here. The window says
so first, in the text called **What this does on this computer** (Alt+W), which
lists every track in order with its settings, the loudness steps, and what a
local mix leaves out or does differently. Read it before you rely on the mix.

What a local mix does with your settings:

- **Gain, pan and start offset** are applied exactly. Pan places the sound by
  lowering the far side.
- **Compression** uses the same three strengths as Quill Cast. **Leveler
  strength** evens the level more as the percentage rises. **Denoising** and
  **hum removal** use FFmpeg's noise reduction and notch filters at the amount
  and frequency you chose; hum needs 50 or 60 hertz, because automatic hum
  detection is Auphonic's.
- **Ducking background** lowers the track while a foreground track speaks. It
  is done by a compressor that listens to the foreground tracks, so the drop is
  roughly the size you chose, not exactly. A mix with a ducking track needs at
  least one foreground track.
- **Unchanged** tracks keep their sound; only their start offset is applied.
- **Loudness target and peak limit** are reached in two passes: the mix is
  measured, then adjusted to the target with the peaks kept under the ceiling.
  If you turn normalization off, nothing is adjusted except a limiter that keeps
  the peaks under the ceiling.
- **Dual mono** makes both channels identical.
- Left out, and named in the text: Voice AutoEQ and Studio Voice, breath
  reduction, keeping only the speech, speech-or-music choices, loop and trim,
  dialogue and RMS loudness, and Sync Tracks (a local mix puts the tracks
  together as they are, with only the offsets you set).

In the window, **Save the mix as** (Alt+A) chooses WAV, FLAC or MP3. **Also
save each processed track as its own WAV** (Alt+T) writes every track after its
own settings, still lined up, so you can finish the edit in another editor; a
ducking track is saved without its ducking. **Mix Now** (Alt+M) starts the mix;
**Progress** (Alt+G) says where it is, and Quill speaks it every fifteen
seconds. **Stop** (Alt+S) ends it at once and saves nothing.

The mix is saved beside the first track as `<name> - Local mix`, and a name that
is taken gets `(2)`, `(3)` and so on: nothing is ever replaced and your own
files are never changed. Safe Mode does not turn Mix Locally off, because it
only works on files you chose, on this computer.

If you recorded with QUILL Capture or QUILL Studio and kept separate tracks, the
tracks already start together and are as long as the take, so no alignment is
needed; the shared mixing code can take such a take or a folder of takes as its
list of tracks.

### Presets and Audition

**Presets and Audition...** (Alt+D) changes a preset one setting at a time and
lets you hear the first three minutes before you send the whole thing. Opening
it sends nothing.

**Fields.** The list names every setting you can take over from the preset:
even out the levels, loudness target, peak limit, voice filtering, noise,
reverb and breath reduction, leveler strength, how loudness is measured
(program, dialogue or RMS), hum reduction (automatic, 50 or 60 hertz), the
compression method and the voice filtering method. Each
line says whose value it is. For the field you
are on, **This field** chooses **Use the preset's value** (the usual choice:
Quill sends nothing for it, so Auphonic applies the preset's own), **Set it
myself**, or, where the field can be turned off, **Turn it off**; **Value** picks
your value from the field's own list. Every field you leave alone stays exactly
as the preset has it. This is different from **Custom processing**, which
replaces all of the preset's processing at once. **Read Preset Settings** asks
Auphonic what the preset says, in one request that changes nothing, so a line can
read "replacing the preset's -16 LUFS" instead of not knowing. **Use These
Settings** sets Processing to the preset with your changes.

**Compression method** holds back brief loud moments: **Auto** lets Auphonic
decide, and **Soft**, **Medium** and **Hard** hold them back more and more
firmly. Hard makes speech very even and can sound flat. **Turn it off** switches
compression off and leaves the leveler working. This is about loudness; it has
nothing to do with making the file smaller. A compression method needs the
leveler on: with **Even out the levels** turned off, Quill says so instead of
sending both.

**Voice filtering method** chooses how the voice's tone is treated: **High-pass
filter** for low rumble from a desk or stand, **Voice AutoEQ** for a muddy or
sharp voice, **Voice AutoEQ with bandwidth extension** for a muffled telephone
voice, or **Studio Voice (beta)**. It has no off of its own; to have no
filtering, turn **Voice filtering** off. In a multitrack production both of
these settings go to every track, the same as choosing them for each track.

**Studio Voice (beta)** rebuilds a damaged or distorted voice far more than the
other methods, and it can change how a person sounds. It is still a beta at
Auphonic. The moment you choose it, **Use Studio Voice (Beta)?** asks first, in
a window whose default is Cancel, so Enter declines. It says that a production
using it is paid for from your own Auphonic credit like every production, and
that Quill could not confirm what Auphonic charges for Studio Voice and cannot
show a price, so check Auphonic's pricing if the cost matters. Cancel leaves the
field as it was. Nothing is sent from that window, and the **Send to
Auphonic?** confirmation names Studio Voice again before anything is uploaded.
Audition it before using it on a recording that matters.

The new format rows, the bitrate, and compression and voice filtering method on
a single production have not yet been checked against a real Auphonic account.
Quill sends each of them only when you chose it: left alone, nothing is sent
and the preset decides.

**Multitrack presets.** A multitrack preset remembers each track by name, never
by file, with its settings and the final mix. After **Read Preset Settings**,
**Apply Multitrack Preset...** matches the saved names to your tracks and shows
the match before changing anything: which tracks have saved settings, which have
none (a renamed track is the usual reason), and which saved names no track
carries. Only Yes applies it, and a track with no match keeps what it has. A
track's start offset and the Sync Tracks choice are not part of a preset, since
they describe these recordings.

**Save as Preset...** writes your choices to your Auphonic account as a new
preset, or updates the one you read. It asks first, in a window that defaults to
Cancel and says exactly what is stored: settings only, never audio, tags, cover
art or chapter marks. Updating a multitrack preset changes only its final mix and
output; its saved tracks stay as they are. Saving uses no credit. Quill never
deletes a preset or a production from your account; to remove one, use
auphonic.com.

**Audition...** is a separate production, and it is billed. Quill cuts the first
three minutes of the file (or of every track, for a multitrack production) on
this computer, all of them before anything is uploaded; if one cannot be
prepared, nothing is sent. Its own confirmation, which defaults to Cancel, names
the credit it uses, which is at least three minutes. The samples are processed
with your settings, with no transcript or extras, and come back as a WAV. The
**Auphonic Audition** window shows where it is and says so about every fifteen
seconds, then **Play**, **Pause** (Alt+U), **Back 10 Seconds** (Alt+B),
**Forward 10 Seconds** (Alt+F) and **Stop** play the result: Pause holds the
place and Play carries on from it, and Back and Forward say where you are, such
as "At 1:15 of 3:00". If no audio engine can start on the computer, Play and
Stop still work, Pause, Back and Forward are dimmed, and the window says so.
A multitrack audition
reports the same timing sentences as the full production. **Return to
Settings** deletes the temporary sound and does not send the full production:
that is the ordinary **Review**, with its own confirmation, and it uses credit
again. Auphonic's preset and audition requests have not yet been checked against
a real account, so this wording may change.

### The confirmation

The **Send to Auphonic?** window shows, in one read-only text you can arrow
through: first, that Auphonic is a work in progress in this version; then that the files go to Auphonic using your account and credits; every
file that will be sent and every one that will not, with the reason; for a
video, that the whole video is uploaded, its size and the credit it uses; whether
these are separate productions or one multitrack production, with its title
and track order; the preset; the processing, the noise choice and the format,
saying plainly when they replace the preset's own; and where the results will
be saved. **Upload and Process** sends them. **Cancel** (Escape) sends
nothing at all, and it is the button Enter presses: sending takes a deliberate
choice.

Each separate production carries its file's title, artist and album, and its
chapter marks, to Auphonic. A multitrack production carries only its title:
tags and chapters from different tracks are never mixed together. Anything
you typed in **Tags, Cover and Chapter Marks** replaces those, and the
confirmation says so in its own lines. Programme information you typed there
(see below) is listed too.

### Sending a video

Auphonic can take a video, process its sound and hand the video back. Quill
Converter sends a video file as it is, the **whole file, picture and sound**,
as a separate production: one video, or several in a batch, mixed with sound
files if you like. Nothing is taken out of the video on this computer first.
A video is a file with a moving picture in it; a cover image is not one.

Two things are different from a sound file, and the **Send to Auphonic?**
window says both before anything is uploaded:

- **The picture leaves this computer.** The window says that the whole video
  is uploaded, names each video with its size and at least how much Auphonic
  credit it uses (its length, and never less than three minutes), and says that
  Auphonic's own terms decide how long it keeps the video. Cancel is the
  button Enter presses.
- **The upload is large.** A video goes up a piece at a time, so its size does
  not matter to this computer's memory, and the progress is spoken as it is for
  any file. Press Ctrl+Enter to stop: a production stopped during its upload
  is never started and uses no credit. A file larger than the upload limit
  is not sent at all. That limit is 8 GB unless you change it in Preferences
  (anything from 1 to 64 GB), and it is Quill Converter's own, to stop a file
  queued by mistake; Auphonic may have a different one.

What comes back depends on **Output format**:

- **Video, with the processed sound** returns the video with its new sound.
  Every file in the batch must be a video for this choice.
- **Any sound format** (MP3, AAC, Opus, FLAC or WAV) returns sound only. The picture is
  uploaded but not returned.
- **Use the preset's outputs** returns whatever the preset asks for: a video
  only if the preset makes one.

The result is saved like any other: in a folder named after the file inside
the output folder, or beside the original, or in the folder you chose (**Where
results are saved, and the upload limit**, above). It is never saved over a
file that is already there: a second "film.mp4" becomes "film (2).mp4". Your
original video is not changed.

These video formats are sent: MP4, M4V, MOV, MKV, WebM and AVI. Any other
video is left out with the reason; convert it to MP4 first, which Quill
Converter does on this computer. A video cannot be a track of a multitrack
production, which takes sound files only, and **Review** says so.

A video production waits, resumes and is remembered like a sound one.
**Auphonic Work Waiting** and **Production History** both say which
productions were videos, and fetching one later saves its video too.

Sending video has not yet been checked against a real Auphonic account. In
particular, the name Quill Converter uses to ask for a video back, the video
formats Auphonic accepts and any size limit of Auphonic's own are unconfirmed,
so this may change.

### Tags, cover art and chapter marks

The **Tags, Cover and Chapter Marks** window (Alt+M in Process with Auphonic)
sets what your productions carry besides their sound:

- **Programme information.** Six facts about the episode, sent to Auphonic with
  the production: **Author or artist** (Alt+A), **Series or album** (Alt+L),
  **Short description** (Alt+S), **Long description** (Alt+N), **Episode
  number** (Alt+E) and **Website** (Alt+W). The author and series replace each
  file's own artist and album tags in every production. Leave a box empty to
  send nothing for it (the files' own artist and album are kept). They work for
  a multitrack production too, because they are yours rather than something
  merged from the tracks. The short description is up to 255 characters, the
  long one up to 4000, the episode number a short number or label, and the
  website an address starting with http:// or https://; OK stays closed and
  says which one is wrong. Programme information belongs to this one
  production: it is never kept for next time and never saved in a preset. Each
  production's Production History entry lists what it was sent with.
- **Cover image**, with **Choose Cover Image...** (Alt+C) and **Remove
  Cover** (Alt+R). Pick a JPEG or PNG picture of up to 10 MB; it is uploaded
  with each production and Auphonic puts it into the results as cover art.
  The picture file itself is not changed. A GIF, an empty file or one that is
  too large is refused with the reason.
- **Send these chapter marks instead of the file's own** (Alt+M) and the
  **Chapter marks** box (Alt+H). Only for one production at a time: a single
  file, or a multitrack production. The box starts with the file's own
  chapters; check the box above it to edit them. Write one chapter a line,
  its start time, a space, then its title. Times are hours, minutes and
  seconds, or just minutes and seconds. Checking the box and leaving the list
  empty sends no chapters at all.

**OK** keeps your choices for this submission; **Cancel** changes nothing. A
chapter line that cannot be read is named by its number, such as "Chapter
line 3 needs a start time and a title", and the window stays open.

**Example.** You are sending one interview, `interview.wav`, and want it
tagged for your show with two chapters. Press Ctrl+Shift+A, then Alt+M. Type
`Jeff Bishop` in Author or artist and `Access Hour` in Series or album, press Alt+C and choose
`show-art.png`, then check Send these chapter marks and type:

    0:00:00 Welcome
    0:04:30 The interview

Press Enter for OK, then Review. The confirmation now includes "Tags you
typed, replacing the files' own: artist Jeff Bishop, album Access Hour",
"Cover image uploaded with each production: show-art.png" and "Chapter marks:
the 2 you edited."

**Limits.** Edited chapter marks need exactly one production; with several
separate files, each keeps its own chapters. The title is still each file's
own (or the multitrack title). Your choices here are not remembered for next
time.

### More options: custom processing, a second format, captions, chapters and show notes

The **More Auphonic Options** window (Alt+O in Process with Auphonic) has
three parts.

**Custom processing.** Used only when **Processing** is set to **Custom
processing**; otherwise these values are ignored.

- **Even out the levels** (Alt+E) and **Filter the sound** (Alt+F): Auphonic's
  leveler and filtering, both on unless you turn them off.
- **Loudness target** (Alt+L): how loud the result is overall. Podcast
  loudness, -16 LUFS, is the usual choice; there are also music streaming
  (-14), a quieter podcast (-18), a mono podcast (-19), audiobook (-20) and
  European and American broadcast (-23 and -24).
- **Peak limit** (Alt+P): how loud the loudest moment may be: -1, -2 or -3 dB.
  -2 leaves room for MP3 and AAC; -3 suits audiobook stores.
- **Noise reduction** (Alt+N): Off, Auphonic's default, Light, Medium, Strong,
  or As much as possible. Auphonic's default means automatic with its usual
  method, but full strength with the three named methods below.
- **Noise reduction method** (Alt+M), when noise reduction is on: Auphonic's
  usual method, steady noise only (hum and hiss), changing noise too
  (traffic, other voices), or **Keep only the speech**, which removes music
  and every other sound as well.
- **Reverb reduction** (Alt+R): takes out the echo of a room, such as a
  kitchen or a bare office. It is offered with the steady noise, changing
  noise and keep only the speech methods. With those, Auphonic already
  reduces reverb fully, so **Auphonic's default** keeps that, and you can
  choose Off to keep the room's sound, or Light, Medium or Strong.
- **Breath reduction** (Alt+B): makes breaths between phrases quieter. It is
  offered with the changing noise and keep only the speech methods, and is
  off unless you choose a strength.

A multitrack production filters and denoises each track and levels and sets
the loudness of the final mix.

**Also save as** (Alt+S). A second format for every result, beside the
**Output format** chosen in Process with Auphonic: for example FLAC to keep
and MP3 to share.

**Make captions and a transcript** (Alt+T) and **Transcript language**
(Alt+G). Auphonic's own speech recognition writes down what is said: you get
captions (an SRT file) and a plain-text transcript (a TXT file), saved beside
the sound. Choose the language spoken: English, German, Spanish, French,
Italian, Dutch or Portuguese. This uses more of your Auphonic credits.

**Generate chapters and show notes** (Alt+C), with captions and a transcript
on. Auphonic listens to the recording and writes:

- **chapter marks**, put into the saved sound file and saved as a chapters
  file beside it;
- **show notes**: a subtitle, a brief summary, a long summary and tags, saved
  beside the sound as a text file named "<title> show notes.txt", for you to
  read, edit and paste wherever you publish.

This is for paying Auphonic accounts; with a free one, Auphonic may refuse the
production, and the summary says so. It cannot be used together with chapter
marks you edited in Tags, Cover and Chapter Marks, because Auphonic writes
chapters only when none are given; Review tells you if both are chosen.

**Example.** For an audiobook chapter you want -20 LUFS, peaks at -3 dB,
light noise reduction, a FLAC master and an MP3 copy, and a transcript. In
Process with Auphonic choose Custom processing and Output format FLAC, then
press Alt+O. Set Loudness target to Audiobook loudness, Peak limit to -3 dB,
Noise reduction to Light, Also save as to MP3, and check Make captions and a
transcript. OK, then Review: the confirmation says "Custom processing, which
replaces the preset's own: ... -20 LUFS, peaks no louder than -3 dB, noise
reduction light ..." and "saved as FLAC and MP3 instead of the preset's
outputs, with captions and a transcript in English".

**Limits.** A second format or a transcript needs an **Output format** chosen
too, because asking Auphonic for extra files replaces the preset's own
outputs; Review tells you if one is missing. Custom processing's values are
not remembered for next time (the choice of Custom processing is). Per-track
settings for a multitrack production, Auphonic's automatic cutting of
silence, filler words or coughs, video, and more than two formats are not
offered. Only the sound, captions, the transcript, the chapters file and the
show notes are saved, never other files Auphonic makes.

### While it works, and when it is done

Sending is a job like a conversion: the progress bar, the status bar
("Uploading talk.wav, 2 of 5: 40 percent", then "Auphonic is processing
talk.wav, 2 of 5: Audio Processing", then "Downloading..."), and 25, 50 and 75
percent spoken. Separate productions go one at a time, and with more than one
file each file's outcome is spoken as it finishes. If one fails, the rest still
go.

Unless you chose otherwise (see **Where results are saved, and the upload
limit** below), results are saved under the **Output folder** (or the usual
Converted folder
when it is empty): each separate production in a folder named after its file,
and a multitrack production in a folder named after its title. Only sound
files are downloaded; if Auphonic also made other files, such as a report or
a waveform image, the summary says how many were left there. A file already in
the folder is never replaced -- the new one is numbered -- and your originals
are not touched.

The summary is spoken when it finishes. **Conversion Report** (Ctrl+R) lists
every file's outcome, with the confirmation you agreed to, and **Open Output
Folder** (Ctrl+Shift+F) opens where the results went. With **Open Output
Folder When Done** checked, it opens by itself.

### Where results are saved, and the upload limit

Two things about Process with Auphonic are yours to decide. Both are in
**File > Preferences...** (Ctrl+,), in the **Auphonic** box with the Auphonic
(beta) switch, and both are remembered.

**Auphonic results are saved** (Alt+R) is where what Auphonic sends back is
put, sound and video alike. It has three choices:

- **In a folder named after each file, inside the output folder.** The
  Converter's own rule, and what it does until you change it: the **Output
  folder** on the main window, or a folder called Converted beside the original
  when that box is empty, with a folder inside it for each production.
- **Beside each original file.** Each result goes straight into the folder its
  original is in. A multitrack production's mix goes beside its first track. A
  file that came from a web address has no folder of its own, so its results
  follow the first rule.
- **In a folder you choose.** Every result goes straight into one folder. Press
  **Choose the Auphonic Results Folder...** (Alt+C) to pick it; that also
  selects this choice, and the folder is remembered as soon as you pick it. If
  you select this choice without ever having picked a folder, you are asked for
  one when you press OK, and cancelling that leaves the choice as it was.

Whichever you choose, **no file is ever replaced**. A result whose name is
taken is numbered instead: beside an original called "film.mp4", the processed
video is saved as "film (2).mp4" and the original is not touched.

The folder you chose is the one Quill Converter checks **before anything is
uploaded**. If it cannot be created or written to, the files it was for are not
sent, you are told why, and no credit is used; with **Beside each original
file**, only the files in the folder that cannot be written to are left out.
The **Send to Auphonic?** window names the folder before you agree.

Work fetched later is saved where it was going when you sent it. If you stop
waiting and fetch a production from **Auphonic Work Waiting**, or download it
again from **Production History**, it goes to the folder that was in force when
it was sent, even if you have changed the choice since. A production that
**Refresh from Auphonic** finds in your account, made somewhere else, goes to
the folder you chose, or follows the first rule when your choice is Beside each
original file, because it has no original here.

**Auphonic upload limit, in gigabytes (1 to 64)** (Alt+U) is the largest file
Process with Auphonic uploads. It is **8** unless you change it. Type a whole
number from 1 to 64; a number outside that range is brought to the nearer end,
and you are told what the limit became. Something that is not a number changes
nothing, and you are told that too. A file over the limit is left out when the
queue is checked, with its size and the limit, and it is checked once more just
before it is sent, in case the file has grown. **This limit is Quill
Converter's own guard**, so that a very large file queued by mistake is refused
before the upload instead of hours into it. It is not a limit set by Auphonic,
and raising it does not raise anything at Auphonic: your account's own limits
and credits still apply.

**Example.** You keep each podcast episode in its own folder and want the
processed file next to the recording. Press Ctrl+, then Alt+R, choose **Beside
each original file** and press Enter. You hear "Auphonic results are now saved
beside each original file." Send `D:\Shows\Episode 12\interview.wav` with an
MP3 output, and the result is saved in `D:\Shows\Episode 12`.

**Limits.** These two settings are for Process with Auphonic only; ordinary
conversions keep using the Output folder. The upload limit is in whole
gigabytes, and cannot be set below 1 or above 64.

### Stopping, and work still at Auphonic

**Ctrl+Enter** (or **Stop Converting**) stops at any point, and what you are
told depends on how far it had got:

- **While uploading**, the upload stops and nothing further is sent. That
  production was never started, so it used no credits, though your Auphonic
  account may list it, unstarted.
- **Once Auphonic has started a production**, it carries on there whatever
  Quill Converter does. Stop then only stops waiting, and the production is
  remembered on this computer so you can fetch it later. The same happens if
  the connection drops, or if Auphonic is still busy after four hours.

Quill Converter never sends a production again by itself, because that could
make a second, paid copy. If Auphonic did not confirm that a production
started, you are told to check your Auphonic account before sending it again.

Before anything is uploaded, Quill Converter checks that the finished-files
folder exists (or can be made) and can be written to. If not, it tells you in
one sentence and sends nothing, so no credit is spent. If a started production's
waiting or history record cannot be saved, you are told once; the production
still continues, but it will not be listed in Work Waiting or History if the app
closes.

**Convert > Auphonic Work Waiting...** (Ctrl+Alt+A) lists the productions
waiting to be fetched -- the list is kept on this computer and opening it
contacts nobody. **Resume All** waits for every one in the list, not only the highlighted
one, and saves its results where it was going; **Dismiss** (Alt+D) forgets the highlighted one on this computer,
and it stays in your Auphonic account. When Quill Converter starts with work
waiting, it says so once, without contacting Auphonic.

### Production History

**Convert > Auphonic Production History...** (Ctrl+Alt+H) lists every
production Quill Converter has sent to Auphonic, newest first, whether it
finished, failed or is still at Auphonic. The list is kept on this computer
(up to 1000 productions), and opening it contacts nobody.

- **Productions, newest first** (Alt+P). Each row says the title, its last
  known status -- results saved, processing at Auphonic, still at Auphonic
  and not fetched, or failed -- how many files were saved, and when it was
  sent. Arrow through it.
- **Details** (Alt+E). A read-only box with everything known about the
  highlighted production: its status and what Auphonic last said, the files
  sent, the preset, its results folder, every file saved, the last outcome in
  words, and its Auphonic production id.
- **Refresh from Auphonic** (Alt+R). Asks Auphonic for your account's 100 most
  recent productions and brings every status in the list up to date.
  Productions you made on Auphonic's website, or from another computer, are
  added below the rest; their results would be saved in a folder named after
  their title inside the Output folder, or in the folder you chose for Auphonic
  results in Preferences. Nothing is uploaded and no credits are
  used. What it found is spoken, such as "Auphonic listed 12 recent
  productions: 3 brought up to date, 9 added."
- **Load Older** (Alt+D). After a Refresh, asks Auphonic for the next 100 older
  productions and adds them below the rest, so a long history can be read a
  page at a time. It says how many were added, and dims when there are no
  older ones.
- **Production Report** (Alt+T). Puts what Auphonic said about the highlighted
  production into Details, in plain words: how it ended (and the error if it
  failed), each warning, the length, the loudness measured before and after,
  and the processing time used. Quill reads it once when a production you sent
  ends, and keeps it with the entry, so it is still there next week; this
  button reads it for one that has none, and does not keep a report for a
  production that is still processing. Anything Auphonic did not report is
  left out rather than guessed.
- **Download File...** (Alt+F). Lists the files the production holds at
  Auphonic, asks which one you want and where to save it (Save As), then saves
  just that file. It never replaces a file: if the name is taken, the new copy
  is numbered, and Quill says so. Nothing is used from your credits.
- **Download Again** (Enter in the list, or the Download Again button). Fetches the highlighted production's results
  from Auphonic once more, into its results folder, as an ordinary Converter
  job: the progress bar, Stop with Ctrl+Enter, and the outcome in the
  Conversion Report. A file already in the folder is never replaced; the new
  copy is numbered, such as "talk (2).mp3". If the production is still
  processing, it waits for it. Downloading uses no credits.
- **Open Folder** (Alt+O). Opens the highlighted production's results folder
  in File Explorer, or says the folder does not exist yet.
- **Remove from List** (Alt+M, or Delete in the list). Forgets the highlighted production on this
  computer. It stays in your Auphonic account, and the files already saved
  stay where they are.

**Example.** Last week you sent a talk and deleted the MP3 by mistake. Press
Ctrl+Alt+H, arrow to the talk, and press Enter. Quill Converter fetches the
result again into the same folder and says "talk: 1 file saved in ...". If
Auphonic no longer has the result, the reason is said and nothing is saved.

**Limits.** Auphonic keeps results for a limited time under its own terms;
Download Again can only fetch what is still there. Removing an entry here
never deletes anything at Auphonic. The history starts with this version:
productions sent before it appear only after Refresh from Auphonic.

### Your Auphonic account

**Convert > Auphonic Account...** (Ctrl+Alt+Shift+A) shows whether you are
signed in -- that is, whether an Auphonic token is stored on this computer --
and lets you sign in and out without opening Process with Auphonic. Opening
it contacts nobody.

- **Account details** (Alt+D). A read-only box. It starts by saying "Signed
  in" or "Not signed in", and after a check it lists the account name and
  email, the credits left in hours, split into one-time and recurring credits
  when Auphonic reports them, and the plan: a recurring plan's hours each
  month and the date more are added, or "one-time credits only".
- **Check Account** (Alt+C). Asks Auphonic about the stored token's account.
  Nothing is uploaded and no credits are used.
- **API token to sign in with** (Alt+K) and **Sign In** (Alt+S). Paste your
  token from the account settings page on auphonic.com and choose Sign In.
  The token is checked with Auphonic first and stored only if Auphonic
  accepts it; a wrong token is reported and nothing is stored.
- **Sign Out** (Alt+O). Removes the stored token from this computer after
  asking you to confirm. The Audio Studio in QUILL uses the same token, so it
  is signed out too. Your Auphonic account and its productions are not
  touched.

If Windows Credential Manager will not store or remove the token, the
details box says so and says whether you are still signed in. You never hear
"Signed in" or "Signed out" unless that is really what happened. If you
press Check Account or Sign In again before Auphonic answers, only the
newest answer is used, and an answer that turns up after you signed out
cannot sign you back in.

**Example.** To see how many hours you have left before a long batch, press
Ctrl+Alt+Shift+A, then Alt+C. You hear "Signed in: an Auphonic token is stored
on this computer. Account: jeff. Plan: A recurring plan: 9 hours each month,
next added on 2026-11-01." and the details box holds the full breakdown.

**Limits.** Sign-in is by API (application programming interface) token only; signing in through Auphonic's
website in a browser is not offered. Quill Converter shows the credits
Auphonic reports and never estimates what a production will cost.

### Privacy

Nothing is sent to Auphonic by opening Quill Converter, adding files, opening
the Process with Auphonic window or choosing a preset, nor by opening
Production History, the Auphonic Account window or Presets and Audition.
Read Preset Settings reads one preset, and Save as Preset and Audition ask
their own questions first. The account check, Sign
In and Refresh from Auphonic send only your token and read your account; a
cover image goes up with the files, after the same confirmation. Production
History is kept on this computer and holds titles, file names, folders and
statuses, never your token or your recordings. A video is uploaded whole,
its picture included, and only after the confirmation has said so. Files are uploaded only
after the confirmation, over a secure connection, and are then handled under Auphonic's own terms -- Quill Converter
cannot promise when Auphonic deletes them. Your token, and the contents of your
files, are never written to Quill Converter's settings, logs or reports.

### What you learned, and where to go next

Process with Auphonic (Ctrl+Shift+A) sends the queue's sound files to your own
Auphonic account, as separate productions or one multitrack production, after
one confirmation that names everything, with your own tags, cover art,
chapter marks, custom processing, a second format and a transcript when you
want them. Stop is safe at every stage, and Auphonic Work Waiting
(Ctrl+Alt+A) fetches anything Auphonic finished later. Production History
(Ctrl+Alt+H) finds any past production again, and Auphonic Account
(Ctrl+Alt+Shift+A) shows your credits and plan and signs you in or out.
Chapter 8 is about asking an AI about your files.

## Chapter 8: Asking the AI

Quill Converter can ask an AI about the files in your queue: whether they will
play on your phone or in your car, what a setting means, or how to make them
smaller. It is all in the **AI** menu (Alt+I), and none of it is needed to
convert anything. Nothing is sent to any AI until you choose one and ask.

The AI never hears your audio. About your files, what it gets is the same
text File Properties (Alt+Enter) shows you: each file's name, length, size,
format, sample rate, channels, tags and chapters. It gets the file's name,
never the folder it is in. A picture is sent only after you are asked:
Check AI Description sends a sample picture that comes with Quill
Converter, and Suggest alt text and Revise this copy with AI (Chapter 2)
send the safe copy of the frame you are working on.

### Choosing your AI

**AI > Choose Your AI...** (Ctrl+Shift+F8) lists where the AI can come from:
QUILL's free AI, your ChatGPT plan, GitHub Copilot, Codex, or your own key from
a provider. Arrow to one and press Enter to use it, or to sign in to it. Quill
Converter signs in on its own, as QUILL Converter, so signing it in or out does
not touch QUILL or any other app in the family.

**AI > Which AI Am I Using** (Ctrl+F8) says which one is in use. The same words
are on the **AI** line near the bottom of the main window; Tab to it and press
Enter to open Choose Your AI.

The rest of the AI menu is in its **Accounts and Usage** submenu: **Use My
Own AI Key...** (Alt+F2), **Use My ChatGPT Subscription...** (Alt+F5), **AI
Usage...** (Ctrl+Alt+Shift+F2), which says how much each AI you have set up
has been used, and **Privacy Agreement...** (Ctrl+Alt+Shift+K).

When you save a key in Use My Own AI Key and it cannot be kept, because the
file that holds your keys is locked by another program or damaged, you hear
"Your key was not saved" and why. It never says a key was saved when it was
not, and a failed save never costs the other keys you have already saved. A
damaged key file is set aside beside the new one rather than deleted.

### AI task notifications

When you start an AI task or ask the AI something and then go to another program, Quill Converter can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, press **AI Task Notifications...** in Preferences and choose a level. You can also choose it in **Notify me about AI tasks** in **Choose Your AI**, in the AI menu.

What to expect:

- A notification appears only while Quill Converter is in the background. When Quill Converter is in front, it tells you the usual way instead.
- Quill Converter never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

### Will This Play on My Device?

Queue your files, then choose **AI > Will This Play on My Device?...**
(Ctrl+Shift+D). It asks which device you mean. Type something like "iPhone",
"2015 Honda car stereo" or "Echo Dot", or leave it empty and the answer covers
a phone, a car stereo playing from a USB stick, and a smart speaker. Cancel
sends nothing.

Quill Converter then reads the queued files, which takes a moment for a long
queue, and asks. The answer goes file kind by file kind: yes or no, why, and
when it is no, what to choose in Convert to so it will play. It is read out
and also shown in a window you can arrow through and copy. With an empty queue
it tells you so and asks nothing.

### Check AI Description

**AI > Check AI Description...** (Alt+Shift+F3) tells you whether the AI you
chose can describe pictures at all, so when descriptions come back empty or
wrong you know whether the picture, the account or the model is at fault. It
sends one small sample picture that comes with Quill Converter -- a red
circle, a blue square and a green triangle on white, nothing of yours -- to
the AI in use, and checks that the answer names each shape and each colour.
Words that mean the same count: a crimson disc is a red circle.

1. Choose **AI > Check AI Description...** (Alt+Shift+F3). While the AI in use
   cannot see pictures, the menu row says "(needs a connection that sees)",
   and choosing it offers to switch AI instead of sending anything.
2. The first time a picture would go to the AI in use, Quill Converter asks
   where pictures go, in a question called **Pictures and your AI**. No is the
   default. It asks this once for each AI, and again only when you change to
   another.
3. Then it asks whether to send the sample, naming who receives it. No is the
   default, and No sends nothing.
4. You hear the result once: passed, partly passed (and what it missed),
   failed, or why it could not finish. The last result, with which AI and
   model answered, is kept on your computer.

Check AI Description follows Kelly Ford's MyPhotoLibraryDescribed, which has
the same check. Thank you, Kelly.

### Make This Right for My Player

**AI > Make This Right for My Player...** (Ctrl+F3) hands the whole job to the
AI. You say what you want in your own words, such as "make these 40 MP3s one
M4B audiobook with a chapter per file, small enough for my phone", and it works
it out: it lists the queue, reads each file's details the way File Properties
does, checks which formats this computer can write, and picks the format,
preset, bit rate and chapter marks.

Before anything starts it asks you, and the question names everything: the
files, the format, the bit rate, and whether it will convert each file, join
them into one, or split them at their chapters. Choose Allow once, Allow for
this task, or Don't allow. On a yes it sets the main window's own choices,
so you can see exactly what it picked, and starts Convert Now, Join into One
File or Split by Chapters, the same as if you had pressed them. A joined file
goes in the output folder under a new name; nothing is ever written over.

This needs an AI that can run tasks: My ChatGPT plan, GitHub Copilot, Codex,
or your own key with a provider that runs tasks. With any other AI in use the menu item says
"(needs an AI that runs tasks)", and choosing it offers to switch instead
of sending anything. While a task runs,
anything you type goes to it as a follow-up. When it finishes it tells you what
it started and anything it could not do.

### Ask

**AI > Ask...** (Ctrl+Shift+8) opens a conversation about your files. Every
message carries the queue's details, the Convert to choice, and the last
conversion's report, so you can ask "why did two of these fail?" right after a
conversion. Quick questions holds a few ready-made ones, such as "Will this
play in my car?" and "Make this smaller without losing much".

A file Quill Converter has not read yet is sent by name only, and read in the
background, so the next message has its details. Asking never makes the window
wait.

### What you learned, and where to go next

Choose Your AI (Ctrl+Shift+F8) picks the AI, Will This Play on My Device?
(Ctrl+Shift+D) checks the queue against a device, Make This Right for My
Player (Ctrl+F3) works out and starts the conversion for you after asking, and
Ask (Ctrl+Shift+8) is a conversation about your files. These send only the
files' details, never the sound or the folders; Check AI Description
(Alt+Shift+F3) sends a sample picture, and only after asking. Safe Mode turns
all of it off. Chapter 9 is about keeping Quill Converter out of the way while
it works.

## Chapter 9: Out of the way, and easy to find

A long conversion can run in the notification area while you do something else.
This chapter covers the tray, choosing a key to show and hide Quill Converter
from anywhere, and finding any command when you cannot remember which menu it
is in.

### The tray

- **Minimize to Tray** (File > Minimize to Tray, Ctrl+W) hides the window to the
  notification area; the same command brings it back. A conversion keeps
  running.
- **File > Show and Hide Key...** (Ctrl+Alt+Shift+H) lets you choose one key
  that shows or hides Quill Converter from anywhere in Windows. There is no key
  until you choose one. Type the key you want, or leave the box empty for none.
  If another QuillVille app already uses it, Quill Converter tells you whose it
  is and lets you try another. If you tried a test copy before 2.0.0,
  Ctrl+Alt+Shift+C did this; other QuillVille apps use that key for menu
  commands, so it is off now, and Quill Converter tells you so once.
- The tray icon's menu has Show and Exit.
- **Exit** (File > Exit, Ctrl+Q) really exits. So does Alt+F4, or closing
  the window any other way; to keep Quill Converter running out of sight,
  use Minimize to Tray instead.
- If you exit while a batch is converting, Quill Converter asks first and says
  how far it got, for example "Converting 5 files: 3 finished, 2 left. Stop and
  exit?" Stopping keeps the files that finished, removes the one being
  converted, and does not convert the rest. Your original files are not
  changed. No is the default.

### Finding a setting or a command

Most of Quill Converter's options are on its menus and its main window, so
**Help > Find a Setting or Command** (**Ctrl+Shift+P**) searches every
menu at once. **File > Preferences...** (Ctrl+,) holds the few switches that
are not on a menu of their own, with a **Find a setting** box at its top.
One of them is **Auphonic (beta)**, off unless you check it, which shows or
hides everything to do with Auphonic (Chapter 7). In the same box are where
Auphonic results are saved and the largest file it uploads.

1. Press **Ctrl+Shift+P**.
2. Type part of what you are looking for, such as "tags". The list
   below narrows as you type, and each row says which menu the command is in.
   An option also says whether it is on or off.
3. Press **Down** to move into the list, and **Enter** on the one you want.

Enter does exactly what choosing that row from its menu would do. For an
option, it switches it and tells you whether it is now on or off. Escape
closes the window without doing anything.

### Where Quill Converter's own sounds play

Quill Converter makes short sounds of its own, such as the ones that mark a
conversion finishing or failing. You choose where they play, and you can turn
them off.

- **Alt+Shift+M** turns Quill Converter's sounds off. Press it again and they
  come back, on the same sound card as before. You hear a short sound as they
  go off, and another where they now play when they come back on, and both are
  spoken too. **File > App Sounds** has a check mark that shows whether they
  are on.
- The **App Sounds Play On...** button in **File > Preferences...** (Ctrl+,)
  lets you pick where they play:
  - **System default**. This is where it starts. The sounds go where Windows
    sends sound.
  - **None (no sounds)**. Quill Converter makes no sounds at all. Everything
    it tells you is still spoken.
  - **Any sound card or headset in the list.** The sounds get a device of
    their own.

After you choose, one sound plays on the new device, so you know straight away
where it went.

If the device you chose is unplugged or asleep, you still hear every sound, on
the system default, and Quill Converter tells you once. When the device comes
back, the sounds go back to it by themselves.

This changes Quill Converter only. Your other QUILL apps keep their own
choice, unless you have checked "Share these choices with my other Quill
apps", which copies a change here to the others that share. Your screen reader
is never moved.

Which sounds you hear comes from the family's sound scheme, and two come with
it: Ink, QUILL's own and the one every app starts with, and VS Code Signals,
the accessibility signal sounds from Visual Studio Code, used under the MIT
licence. Choose one in the Sound Scheme window of QUILL or QUILL Lite, and
Quill Converter plays it too, from the next time it starts. Anything VS Code
Signals has no sound for stays quiet, or is spoken instead.

### What you learned, and where to go next

Ctrl+W tucks Quill Converter into the tray and brings it back. If you want one
key that works from any program, choose it in File > Show and Hide Key...
(Ctrl+Alt+Shift+H). Ctrl+Shift+P finds any command by name, and Alt+Shift+M
turns Quill Converter's own sounds off and on. Chapter 10 is for when
something goes wrong.

## Chapter 10: When you need a hand

Everybody gets stuck sometimes. This chapter covers the help that is always one
key away, what to do when something does not work, where your settings live,
updates, and how to reach a person.

### Help where you are

Press **F1** on any control to hear what the window is for and what that
control does. Help > User Guide (Ctrl+F1) opens this guide, and Help >
Keyboard Shortcuts... (Ctrl+Alt+K) lists every menu key in a window you can
arrow through. The **Quill Converter Keyboard Reference**
(`keyboard-reference.html` beside this guide) adds every window's access
keys.

### Troubleshooting

- **Quill Converter does not open.** It never fails silently: if the app's
  engine cannot start, it opens a plain message box. It says "Quill Converter
  did not start", gives the reason in words, names the launch log that holds
  the details, and gives the support address. If it says the zip was opened
  from inside, extract the whole zip first (Applications key on the zip, then
  **Extract All...**) and open `QuillConverter.exe` from the extracted folder.
  If it names a missing file or DLL, extract the zip again into an empty
  folder and check your antivirus quarantine. If it says "Python reported",
  send the launch log to support: `data\logs\launch.log` beside a portable
  copy, or `%APPDATA%\Quill\logs\QuillConverter-launch.log` for an installed
  one. If nothing at all happens and there is no message, a Quill Converter is
  probably already running; check the notification area and Task Manager.
- **"Quill Converter cannot find FFmpeg."** FFmpeg is installed with the app,
  so this means it was removed or damaged. Help > Get FFmpeg... (Ctrl+Alt+F)
  puts it back.
- **Only a few formats are listed.** The list shows what the FFmpeg in use can
  write. The same fix applies: Get FFmpeg.
- **Sound files were skipped.** The format is a video format, and a sound file
  has no picture. Choose a sound format for them.
- **"Change the container only" failed.** That picture and sound cannot be
  copied into that container as they are. Choose Same quality instead, which
  converts rather than copies.
- **A video is taking a long time.** On a computer whose graphics chip has no
  video encoder, H.264 runs at about the speed of playback and H.265 slower;
  WebM (VP9) is slow everywhere. MP4 H.264 is the fastest choice. The status
  bar and tray tooltip say how far the file has got and about how long is
  left.
- **A file failed as copy-protected.** Files with DRM (digital rights management), such as purchased
  Audible books or protected iTunes purchases, cannot be converted.
- **Preview is silent.** Preview plays through the Windows default sound device.
  Check that it is the one you are listening on.
- **Text looks blurry, or a window is the wrong size.** Quill Converter scales itself for each monitor. Text stays sharp at 125, 150 or 200
  percent, and when you move a window to a monitor with different scaling;
  windows and list columns keep their proportions. If a window looks wrong at
  your scaling, you can turn this off to see whether it is the cause. Search
  Windows for "Edit environment variables for your account", add a variable
  named `QUILL_DPI_UNAWARE` with the value `1`, and start Quill Converter again.
  Windows then stretches it the old way, so text is blurrier. Delete the
  variable to put scaling back, and tell support what you saw.

### Settings and Safe Mode

Your choices are kept in `converter.json` in the app's data folder: the shared
QuillVille data folder for the installed app, or the `data` folder beside the
program for the portable copy. Uninstalling never deletes the shared data
folder; another app in the family may still be using it.

Starting with the environment variable `QUILL_SAFE_MODE=1` runs Quill Converter
in Safe Mode. Everything local still works, the picture comparison included;
Convert from URL, Process with Auphonic, Auphonic Work Waiting, Upload to
WordPress, Scribe for Documents, picture suggestions and revisions, and
everything in the AI menu are refused.

Your AI choice is kept in its own file, `converter-ai.json`, in the same data
folder.

### Your version and updates

**Help > About Quill Converter** (Alt+F1) shows your version with a build
number, such as 2.0.0 (build 1). The build number tells you which build of a
version you have: when a fix comes out without a new version number, it is a
newer build.

**Help > Check for Updates...** (Ctrl+Alt+U) asks whether a newer Quill
Converter is out. If one is, it shows you what changed and offers to download
it, with progress spoken as it goes. It only checks when you ask, and it offers
the same kind of download you have: the installer if you installed, or the
portable zip if you unpacked one. It reads Quill Converter's signed feed and
cannot offer QUILL, Radio or Weather by mistake.

**Help > Release Channel...** chooses Stable, Beta or Dev for Converter. Every
copy starts on Stable. Opening the window changes nothing; Beta and Dev show a
risk confirmation and save a copy of your small Converter settings before a
move. Different QuillVille products can use different channels on the same
computer, while Converter itself has one active channel at a time. Return to
Stable from the same window.

### Moving to a new computer

Quill Converter has no backup command of its own, because
the family backup already carries its settings and its queue. Make the backup from any QUILL
app: **Tools > Back Up Family Settings...** in QuillVille (Ctrl+Shift+B), or
**Back Up Family Settings...** in the File menu of QUILL,
QUILL Lite, QUILL Player or QUILL Scan, the Station menu of Quill Radio or the
Podcasts menu of QUILL Cast. They all make the same file: one ordinary zip with
the settings of every QUILL app on the computer.

On the new computer, install Quill Converter and restore the file with **Tools > Restore
Family Settings...** in QuillVille (Ctrl+Shift+R), or **Restore Family
Settings...** in any of those apps. Close Quill Converter first. The restore says which
apps it will change and writes nothing until you choose Yes.

The files you converted are wherever you saved them, so copy those yourself.

Caches, logs, recordings and downloads stay behind. So do passwords, keys and
sign-ins: Windows protects them for the old computer only, so you sign in again
on the new one. The whole story, with where each app keeps its data, is on the
website: [Moving to a new computer](https://community-access.github.io/quill/moving-to-a-new-computer.html).

### Getting help

Support is run by **Community Access**, and the address is
**support@community-access.org**. A person reads it, and replies come back by
email.

The quickest way there is **Help > Get Help from Support...** (Ctrl+Alt+F2).
It asks what kind of message this is, a subject, what happened, and -- if you
want an answer somewhere other than the address you send from -- an email
address. What you expected and how to reproduce it are optional, and worth more
than anything else when you can give them.

Press Send and your **own mail program opens with the whole message already
written**, addressed to support, with Quill Converter's name and version and
your Windows version filled in at the bottom. Nothing is sent until you send it
there, so you can read it over, add anything, or change your mind.

If this computer has no mail program set up -- webmail only, say -- the app puts
the whole message on your clipboard and tells you the address, so nothing you
typed is lost. Writing to **support@community-access.org** yourself always
works just as well. Say which app you were using and what happened. If a
conversion failed, open the Conversion Report (Ctrl+R), press Copy All, and
paste it into your message.

### What you learned, and where to go next

F1 explains wherever you are, Troubleshooting covers the common problems, and
Help > Get Help from Support... (Ctrl+Alt+F2) writes to a person. The Quill
Converter Keyboard Reference lists every key, so it is a good page to come
back to. Chapter 11 is about converting documents.

## Chapter 11: Documents, with Scribe for Documents

Quill Converter converts audio and video on your computer. With Scribe for
Documents, a service from Pneuma Solutions, it converts documents too:
scanned or badly made PDFs, pictures of text, Office files and ebooks, into
accessible Word, accessible HTML, tagged PDF, EPUB, Kindle, DAISY with
audio, MP3 audio or braille. This part of Converter is Powered by Scribe for
Documents.

Scribe does the work on Pneuma's computers, not yours, so nothing leaves
your computer until you say so. Before each upload Converter shows you what
will be sent, and where, and waits for you to press **Send and Convert**.

### Where it is

| Menu | What is there |
|---|---|
| **File > Convert Documents with Scribe for Documents...** | Choose one or more documents to convert |
| **File > Scribe for Documents** | Conversions on This Computer, Documents in My Scribe Account, Scribe Status, Repeat Last Scribe Message, Scribe for Documents Options |

### Signing in

The first time you use a Scribe command, your browser opens at Scribe's
own sign-in page, and you hear "Your browser is open at Scribe for
Documents. Sign in there, then come back to Quill Converter." Sign in, come back, and
press **Continue**. One sign-in covers every QUILL app on this computer, and
Quill Converter never sees your Scribe password. You use your own Scribe account and
pay Scribe for your own pages; a new account has 100 free pages.

### Converting documents, step by step

1. Choose **File > Convert Documents with Scribe for Documents...**, or
   press Alt+Shift+F6.
2. The file picker shows only the files Scribe takes. Choose one or several
   and press Open.
3. The Convert with Scribe for Documents dialog opens on **What will be
   sent**. For several files it lists them and says they go one after
   another without asking again.
4. Press Tab and check the formats you want back, such as **Word** and
   **MP3 audio**. The settings for language, voice and braille follow.
5. Press **Send and Convert**. You hear "Scribe for Documents: sending
   Notes.pdf, for Word and MP3 audio."
6. You hear each stage once. When the last file is done you hear one
   sentence for them all, naming what was made and what was not.

### Where the results go

Converter's own rules, not Scribe's: if the **Output folder** box has a
folder, the results go there; otherwise they go into a **Converted** folder
beside the first document, just as Converter's audio does. A file already
there is never written over; the new one gets "(2)" in its name.

### Document jobs and the audio queue

The documents do not join the audio queue. They are in **Conversions on This
Computer** (File > Scribe for Documents > Conversions on This Computer, or
Alt+Shift+F7), the window every QUILL app shares for Scribe jobs, with each
job's stage, its percent and every command on it. The audio queue stays the
list you edit, and nothing in it moves while a document converts. Effect
recipes and Converter's audio settings do not apply to documents.

If you add a document to the audio queue with Add Files, a drop or Paste
Files, it is left out, and the one sentence that says what was added also
says where documents go, for example: "Added 2 to the queue, 2 in all.
Notes.pdf is a document. To convert it, use File, Convert Documents with
Scribe for Documents."

### Audio, then Converter's own steps

When Scribe has made MP3 audio, or a DAISY book, you can take it on through
Converter as a second step you choose: louder and more even, another
format, chapters. In Conversions on This Computer, choose the row, press **Next
Steps...**, and choose **Add to the Converter Queue (MP3 audio)** or **Add
to the Converter Queue (DAISY (text and audio))**. You hear, for example,
"Notes.mp3 added to the Converter queue, 3 in all." and focus stays where it
was. Then use Convert Now as usual. Scribe is not used again.

Next Steps also offers **Open in QUILL** for a Word, HTML or EPUB result
(QUILL Lite when QUILL is not installed), and **Send to Media Player** for
audio. Converter never opens a result by itself: the result sentence ends
"Open it from the Conversions on This Computer window.", and Open Result or Next Steps opens it
when you choose.

### Keys and commands

| Command | Menu | Key | What it does |
|---|---|---|---|
| Convert Documents with Scribe for Documents | File | **Alt+Shift+F6** | Chooses documents and opens the Convert dialog |
| Conversions on This Computer | File > Scribe for Documents | **Alt+Shift+F7** | Every Scribe job on this computer, and what it is doing |
| Documents in My Scribe Account | File > Scribe for Documents | **Alt+Shift+F8** | Your documents on Scribe, and the Trash |
| Scribe Status | File > Scribe for Documents | **Alt+Shift+F9** | Says what the running job is doing, once |
| Repeat Last Scribe Message | File > Scribe for Documents | **Alt+Shift+F10** | Says the last Scribe message again |
| Scribe for Documents Options | File > Scribe for Documents | **Alt+Shift+F11** | Sign in or out, your account, the download folder, how much is spoken |

Inside the Scribe windows:

| Where | Key | What it does |
|---|---|---|
| Conversions on This Computer list | Enter | Open Result |
| Conversions on This Computer list | Delete | Remove from List |
| Conversions on This Computer and Documents in My Scribe Account lists | Applications key or Shift+F10 | Every command for the row |
| Conversions on This Computer | Escape | Closes it, back to where you were |
| Documents in My Scribe Account list | Enter | Download Formats |
| Convert dialog, What will be sent | Enter | Send and Convert |
| Convert dialog, while a voice sample plays | Escape | Stops the sample |
| Any Scribe window | F1 | The control you are on, then what the window is for |

These keys are the same in Quill Media Player, Quill Converter, QUILL
Studio, QUILL Cast, Quill Beacon and QUILL Social. QUILL and QUILL Lite are
different: there Alt+Shift with F6 to F11 are editing commands, and the
Scribe commands have no key until you give them one in the Keymap Editor.

### Troubleshooting

When something goes wrong, you hear one sentence that names Scribe for
Documents and the file, and usually Scribe's own reason. Quill Converter adds a code,
such as QUILL-SCRIBE-PAGES, which you never hear. It is in the Details box in
Conversions on This Computer and in **Copy Details**, for when you ask for help.

| Code | What you hear | What to do |
|---|---|---|
| QUILL-SCRIBE-SIGNIN | "Your Scribe for Documents sign-in has ended. Conversions are paused until you sign in again." | In Conversions on This Computer, press **Sign In...** on the job. It carries on when you are signed in. |
| QUILL-SCRIBE-SIGNIN-LOCAL | That no port could be opened to receive the sign-in, or that the browser could not be opened | Allow QUILL apps in your security software, then **Try Again**. Or press **Copy Sign-in Link** and paste it into any browser. |
| QUILL-SCRIBE-PAGES | "Scribe for Documents could not convert Notes.pdf:", Scribe's message, then "Use Buy Pages in the Conversions on This Computer window, then Retry." | Press **Buy Pages**, buy pages in your browser, then **Retry**. Without pages, Scribe still makes a free preview of the first two pages. |
| QUILL-SCRIBE-PASSWORD | "Notes.pdf needs its password. Open the Conversions on This Computer window to enter it." | Press **Enter Password...** on the job. After three wrong tries, press **Retry** for three more. |
| QUILL-SCRIBE-BUSY | "Scribe for Documents asked Quill Converter to slow down; trying again in a minute." | Nothing. Quill Converter waits a minute and carries on. |
| QUILL-SCRIBE-NOTDOC | "Scribe for Documents cannot convert Data.xml: it takes PDF, pictures, Office, OpenDocument, text, EPUB and MOBI files, not web pages." | Save the file as Word or PDF and send that. |
| QUILL-SCRIBE-TOOBIG | "Video.pdf is 612 MB. Scribe for Documents takes files up to 500 MB." | Split the document, or save a copy with smaller pictures. Nothing was sent. |
| QUILL-SCRIBE-GONE | Scribe's reason; the row says "No longer in your Scribe account" | Press **Remove from List**, and convert the file again if you need it. |
| QUILL-SCRIBE-OFFLINE | "Reconnecting to Scribe for Documents; your conversion is still running there." | Nothing, usually. Quill Converter reconnects by itself without uploading again, and says nothing when it is back. |
| QUILL-SCRIBE-SAVE | That the download folder is not writable or could not be made | Free some space or choose another **Download folder** in Options, then **Retry**. No more pages are used. |
| QUILL-SCRIBE-OFF | "Scribe for Documents is disabled in Safe Mode." | Start Quill Converter normally. Nothing was queued. |
| QUILL-SCRIBE-FAILED | "Scribe for Documents could not convert Notes.pdf:" and Scribe's reason | Press **Retry**. If it fails again, press **Copy Details** and send that to support. |

### Questions people ask

**Does Quill Converter send anything without asking?** No. Every upload needs **Send
and Convert** in the Convert dialog, which first says exactly what will be
sent and where. There is no "don't ask again".

**Will a second format cost more pages?** No. Pages are charged once for each
document. Use **Download Formats...** in Documents in My Scribe Account for another
format of a document already in your account.

**Can I use Quill Converter and QUILL at the same time?** Yes. Every QUILL app on this
computer shares one sign-in, one queue and one Options window. Only one
sends at a time, and only the app running the job speaks; the others show
the same rows quietly. If another QUILL app is running the job, the result
sentence ends "Open it from the Conversions on This Computer window."

**Can I stop a conversion?** Scribe cannot be stopped once it starts.
**Cancel Waiting** stops Quill Converter waiting and downloading, and says so.

**What happens if I close Quill Converter during a conversion?** Nothing is lost. The
next QUILL app to start downloads what was made and tells you once.

**Where is the privacy information?** In Scribe for Documents Options, under
**Powered by Scribe for Documents**, and in the QUILL user guide's Scribe for
Documents chapter: where documents go, how long they are kept, and how to
delete them.

**Why is my document not in the queue list?** Document jobs are in Conversions on This
Computer, not the audio queue. Press Alt+Shift+F7.

### F1 in the Scribe windows

| Window | What F1 tells you |
|---|---|
| Convert with Scribe for Documents | What is sent and where, the formats, the settings, and the pages it uses |
| Conversions on This Computer | The jobs, their stages, and every command on a job |
| Documents in My Scribe Account | Your documents and the Trash, and what each button does |
| Scribe for Documents Options | The family's one set of Scribe choices |
| Sign In to Scribe for Documents | Signing in on Scribe's own page, in your browser |
| Password for Notes.pdf | A PDF's password, used once and never saved |

### What you learned, and where to go next

You can convert documents with Scribe for Documents, find the results in
Converter's output folder, follow them in Conversions on This Computer, and take the
audio on through Converter. The QUILL user guide's Scribe for Documents
chapter has the Convert dialog control by control, and the privacy notes.

## Licences and notices

Quill Converter is free and released under the MIT License. It also includes software,
data and sounds from other projects, each under its own licence.

To read them, open the Help menu, choose About Quill Converter, and then choose the
Licences and Notices button. The list opens as a plain text file, with one
heading for each component: what it is, its licence, who holds the copyright
and what the licence asks of us. The full licence texts are at the end.

The same file, THIRD-PARTY-NOTICES.txt, and Quill Converter's own licence, LICENSE.txt,
are also in the folder where Quill Converter is installed or unpacked, so you can open
them without starting the app.

If QuillVille is not on this computer, About tells you about it in one line,
with a Get QuillVille button. The button opens the QuillVille download page in
your browser. QuillVille is free, and you do not need it: Quill Converter works
the same without it. Once QuillVille is installed, the line and the button go
away.

## Keyboard reference

Every key in Quill Converter, grouped by menu and by window with every access
key, is in the **Quill Converter Keyboard Reference**: `keyboard-reference.html`
in the same folder as this guide, with an EPUB beside it, and on the web at
https://www.quillforall.org/docs/converter-keyboard-reference.html. In the
app, Help > Keyboard Shortcuts... (Ctrl+Alt+K) shows every menu key in a
read-only window you can arrow through.

The keys you will use most:

| Command | Key |
| --- | --- |
| Add Files... | Ctrl+O |
| Convert Now (Stop while running) | Ctrl+Enter |
| Preview with Your Settings | Ctrl+P |
| Preview Original | Ctrl+Alt+O |
| Compare Converted Picture... | Ctrl+Alt+P |
| File Properties... | Alt+Enter |
| Conversion Report... | Ctrl+R |
| Activity... | Shift+F9 |
| Find a Setting or Command... | Ctrl+Shift+P |
| Help for This Window | F1 |

### Turning a recording into text

Quill Converter changes recordings from one format to another; it does not
listen to them or write down what is said, and it has no speech engine of its
own. To turn a recording into text, open QUILL Transcribe from the Start menu and
choose Transcribe a Recording... on its File menu (Shift+F5 in QUILL
Transcribe), or in QUILL choose Transcribe Audio or Video (Offline)... under
Tools, then Speech. Both can do the work entirely on your own computer, with
the speech engine you chose in that app.
