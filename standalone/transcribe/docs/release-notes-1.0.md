# QUILL Transcribe 1.0 Release Notes

*Version 1.0.0, the beta, November 2026. Help > About shows the exact build
you have.*

Imagine dictating straight into your email, a web form, a chat window or a
spreadsheet cell, with the same speech models you know from QUILL and QUILL
Lite, and never once copying and pasting. That is QUILL Transcribe. It sits in
your tray, and when you press your key in any field, in any program, what you
say is typed right there.

Here are the moments we think you'll love. Each has its own part further down.

### Talk anywhere

Put the cursor where you want to write, press **Alt+Shift+Backslash**, and
speak. Each phrase is typed when you pause. Press the key again, or say "stop
dictation", to stop. Prefer to hold the key while you talk, or to
say "Quill dictate" to start? Turn either on in More Dictation Settings.

### It never talks over your screen reader

A phrase arrives faster than a screen reader can echo it, so you would hear
"period" after every sentence. QUILL Transcribe quietly hushes the echo, so
what you hear is your own words, or a soft tone, never a stream of
punctuation.

### Your words never land in the wrong place

Move to another program mid-sentence, and QUILL Transcribe stops typing and
tells you. What you say next is held, not typed anywhere, until you choose
Resume, Resume in This Field, or Discard.

### Fix it by voice, even in other programs

Say "QUILL" before a command and it is never typed: "QUILL scratch that",
"replace Tuesday with Wednesday", "delete last sentence". They work in other
programs, on the words QUILL Transcribe typed itself. "QUILL review that"
(**Shift+F4**) lets you hear a phrase before it goes in.

### The right model, chosen for you

The built-in Moonshine works the moment you install, with no internet.
**Recommended for this computer** names the model that suits your computer,
from our own tests on real voices: on a typical 8 GB computer, NVIDIA
Parakeet gets about half as many words wrong in English, and a fraction as
many in Spanish. One button switches to it.

### Recordings, too

**Transcribe a Recording** turns an audio or video file into text in the
background, and can even translate Spanish into English.

### Learn it in minutes

**Practice Dictation** (**Ctrl+Alt+P**) has its own field and a
recognition test, and **Help > Tutorials** (**Ctrl+Alt+F1**) has five short
lessons.

Your speech stays on your computer unless you choose an internet model
yourself.

## What is in 1.0

### Dictation into any program

Put the cursor where you want to write, press your start and stop key, and
speak. Each phrase is typed when you pause. Press the key again, or say "stop
dictation", to stop.

The start and stop key is **Alt+Shift+Backslash** unless you change it. To
change it, choose File > Start and Stop Key... (Ctrl+Alt+Shift+D): type the
key, or press **Record Key...** and press it. If you empty the box, the tray
menu starts and stops dictation instead: choose Start Dictation, switch to the
field you want, and dictation starts there.

### Quiet with your screen reader

Your screen reader echoes what is typed, and because a phrase arrives faster
than it can speak, you would hear only the last character: "period" after
every sentence. When your phrase feedback is a tone or nothing, QUILL
Transcribe presses Ctrl on its own straight after the words, which every
screen reader takes as "stop talking". When you have chosen to hear phrases
read back, you hear everything, punctuation included.

### Paused, never misplaced

If you move to another field or program while dictating, QUILL Transcribe stops
typing and tells you. What you say next is held, not typed anywhere. Go back and
choose Resume to have it typed where you started, choose Resume in This Field to
write where you are now, or discard it.

### The model you chose

The built-in Moonshine is chosen for you and works with nothing downloaded and
no internet; the built-in Whisper is there too, and both know Spanish (Moonshine
through Whisper's multilingual model). Choose Model (Ctrl+M) shows every model
with what matters: whether it runs on your computer or sends your speech over
the internet, its tier (Lightweight, Balanced or High accuracy), which
languages it knows, and whether it is downloaded. **Recommended for this
computer** names the model that suits your computer, and why, from our tests
with real recordings. Ten larger models, from 141 MB to 1.8 GB, download
from the Model Library (Ctrl+L) only when you ask.

The one you choose is the one that runs. If it cannot run, you are told, and
nothing else is quietly used instead. Use the Built-in Model This Time (Ctrl+B)
is there when you want to keep going anyway.

### Your own account, if you want it

OpenAI, with your own key, and twelve speech companies, from Microsoft Azure
to IBM Watson, can do the listening instead. Set them up in Dictation Settings
(Speech Providers...); keys go to Windows Credential Manager. Nothing is sent
until you say yes, and No is the default. Choose Model does not list the
providers yet: choose them in Dictation Settings.

### Set up in one page

The first time it opens, QUILL Transcribe asks for a microphone, with a quick
test, a model, a key if you want one, and whether to start with Windows. Skip
changes nothing.

### Recordings too

Transcribe a Recording turns an audio or video file into text in the
background. Review the transcript, then copy it, save it, or open it in QUILL.

### With Quill Inkwell

Only one program dictates at a time. While QUILL Transcribe runs, Inkwell's
Dictate Anywhere key is passed to it. The first time it runs, QUILL Transcribe
brings over the settings and key you chose for Dictate Anywhere in Inkwell.

### Dictate Here in Quill Cast and Quill Radio

Quill Cast and Quill Radio have no speech engine of their own. Their Edit >
Dictate Here (Ctrl+F11) asks QUILL Transcribe to dictate into the box you are
in, starting it in the tray if it is not running.

---

### Check a background job without losing your place

Press **Ctrl+Shift+PageDown** to hear progress while you work. Press
**Ctrl+Shift+PageUp** to open Progress. Select the job and Tab to Details.
When Pause is available, **Alt+P** holds the job at its next safe break.
**Alt+E** resumes it. **F1** explains each control. **Escape** returns
you to your work. You can reopen Progress to find a result or read how to
recover from a failure.

## If you tried a test build

Everything in QUILL Transcribe is new, but if you tried a test build, these
are the things that arrived since. The full list, grouped by area, is in the
changelog (`CHANGELOG` in the docs folder); each part of the user guide named
here explains one in full.

**Starting and stopping.** The start and stop key is **Alt+Shift+Backslash**
from the start, chosen in **File > Start and Stop Key...**
(**Ctrl+Alt+Shift+D**), and every key box has **Record Key**. Hold the key
to talk, or say the wake phrase "Quill dictate" (both off until you turn
them on). Three more keys you can choose ask for Dictation Status, resume, or
discard held words from the program you are in. A list of programs
dictation never types into is in More Dictation Settings (**Alt+N**).

**What you hear.** Your screen reader no longer says "c" or "period" after
each phrase. A soft tick plays while a slow phrase is worked on. The words
heard so far appear on a braille display, and **Dictation Status**
(**Alt+F9**) says what dictation is doing in one sentence. Emoji are typed
whole.

**Commands and correcting.** Say "QUILL" before a command so it is never
typed ("QUILL scratch that"), or choose **Next Phrase Is a Dictation
Command** on the Dictation menu (**Alt+D**, then **M**) and say it. Spell an address
across pauses, say a Markdown link, and insert snippets, abbreviations and
clips by voice. "Correct that", "replace Tuesday with Wednesday" and
"delete last sentence" work in other programs on the words QUILL
Transcribe typed itself. Dictation profiles (**Ctrl+Shift+F**), a dictation
style, and "QUILL review that" (**Shift+F4**) are there when you want
them. See "Commands while dictating into other programs".

**Your words and settings.** Your dictation settings can be shared with
QUILL, QUILL Lite and Quill Inkwell (**Alt+Q** in More Dictation
Settings). My Words and Phrases (**Alt+Shift+F10**) imports and exports.
**Recent Phrases** (**Shift+F11**) keeps what could not be typed until you
type or discard it, and a dictation history is kept only if you turn it on.

**Models.** **Recommended for this computer** says which model suits your
computer and why, every model has a tier, and twelve speech providers can be
used with your own account. See "Models".

**Advice tested on real speech.** The recommendation now rests on tests with
recordings of real people, not a synthetic voice. For English on a computer
with 8 GB of memory and four cores it names NVIDIA Parakeet Unified 0.6B,
which got 3.2 percent of words wrong on audiobooks no model was trained on,
against 6.5 for the built-in Moonshine. For Spanish on 8 GB it names NVIDIA
Parakeet TDT 0.6B v3: 4.4 percent wrong, against 30.5 for the built-in
Whisper. On 4 GB the built-in models are still the advice. Moonshine base no
longer drops phrases longer than about eight and a half seconds, and no
longer loses a word where a long phrase is cut: the pieces overlap by half a
second. See "How we chose: tested on real speech".

**A better Spanish model, said once.** The first time you dictate in Spanish
on a computer that can run Parakeet TDT v3 (in practice, 8 GB of memory and
four cores), while your Spanish would go to the built-in Whisper, you hear
one sentence. For example: "For Spanish, NVIDIA Parakeet TDT 0.6B v3 gets
about 6 percent of words wrong, against 29 for the built-in model. It is a
670 MB download in the model list." Nothing is downloaded or changed. You
hear it once across every QuillVille program, and a computer with 4 GB hears
nothing. See "Dictating in Spanish".

**Switch to Recommended Model, and free the old one.** The Model Library
(**Ctrl+L**) has a new button, **Switch to Recommended Model** (**Alt+H**).
It makes the recommended model your model and changes nothing else. If the
model is not on this computer yet, nothing is downloaded: you are told, and
taken to its row so you can download it first. When you move away from a
downloaded model, in Choose Model or the Model Library, a question offers to
delete the old one. For example: "Now using NVIDIA Parakeet Unified 0.6B.
Delete Whisper medium to free 946 MB?" No is the default, and the question
says that QUILL, QUILL Lite and QUILL Transcribe share its files. It is not
asked while dictation is running. **Remove** now says how much space was
freed. See "The recommendation" and "The Model Library".

**Removed: five English-only models.** Distil-Whisper small.en, Whisper
small.en, Distil-Whisper medium.en, Whisper medium.en and Distil-Whisper
large-v3 are no longer offered. Whisper base.en and every Whisper model
without ".en" in its name stay. On real recordings, NVIDIA Parakeet Unified
0.6B got 3.2 percent of words wrong on the held-out audiobooks, against 3.6
to 6.3 for these five. It also ran faster on one processor thread, in the
same or a smaller memory tier. If one of them was your model, it becomes Parakeet
Unified if you have already downloaded it, and otherwise the built-in model.
Nothing is downloaded, and you are told once, the next time dictation starts.
The downloaded files are not deleted: they stay in
`%LOCALAPPDATA%\QuillVille\Dictation\models` (in a portable copy,
`data\dictation\models` inside the portable folder), in a folder named
`whisper-small.en-int8`, `whisper-distil-small.en-int8`,
`whisper-medium.en-int8`, `whisper-distil-medium.en-int8` or
`whisper-distil-large-v3-int8`. Delete that folder to free the space. To use
Parakeet Unified, open the Model Library (**Ctrl+L**), download it, and press
**Use for Dictation** (**Alt+U**). See "Models removed in October 2026".

**Practice.** **Practice Dictation** (**Ctrl+Alt+P**) has a field of its
own and a recognition test, and **Help > Tutorials...** (**Ctrl+Alt+F1**)
has five lessons. See "Practice and lessons".

**Recordings and sounds.** Transcribe a Recording can translate Spanish into
English (**Alt+E**), and Review Transcript can type the transcript into a
field (**Alt+F**). **Options > App Sounds Play On...** (**Ctrl+Shift+S**)
chooses where QUILL Transcribe's sounds play, and **Alt+Shift+M** turns them
off. In the window, **Alt+W** opens the Window menu and **Discard Held
Words** is **Alt+C**.

### In the last test build

**Help > What's New** (Ctrl+Shift+F1) opens QUILL Transcribe's changelog in
your browser, on the same key as in every standalone QuillVille app.

**Pinned to the taskbar, QUILL Transcribe opens as itself.** Its shortcuts now carry
its own taskbar identity, as Quill Radio's have since 3.0.2, so pinning
the running QUILL Transcribe pins its shortcut. An older pin that asks "Several
QuillVille apps are installed" now opens the app you pick through its own
launcher, with all of its settings. To replace an old pin, unpin it and pin
QUILL Transcribe again after you update. Reported on QUILLVille for QUILL Lite; every
QuillVille app has the fix.

**Sharp at any display scaling.** QUILL Transcribe handles each monitor's
scaling itself, so its windows stay sharp at 125, 150 and 200 percent and on
monitors with different scaling.

---

## Good to know

- QUILL Transcribe never reads what is already in the other program.
- It will not type into password fields, into programs running as
  administrator, into QUILL's own windows, or into a program on your list of
  programs dictation never types into (More Dictation Settings, Alt+N), and it
  says why.
- Dictation speaks English or Spanish. In Spanish, commands stay in English for
  now.
- Nothing is recorded until you start, and recordings of your voice are never
  kept. Words that could not be typed are kept, sealed for your Windows
  account, until you write or discard them; a history of what you said is kept
  only if you turn it on.
- F1 on any window or control says what it is for, and **Help > What's New**
  (Ctrl+Shift+F1) opens the changelog in your browser.
- **Stable, Beta or Dev: you choose.** Help > Release Channel... (Alt+H, L)
  sets which versions your copy is offered. Every copy starts on Stable;
  joining Beta saves a copy of your settings first, and you can come back.

Questions and problems: Get Help from Support in the Help menu, or
support@community-access.org.

---

## A note on the shared runtime's licence

Installed Transcribe uses the shared QuillVille Runtime, which includes
PyMuPDF 1.28.2 under AGPL-3.0 through GLOW. Transcribe does not itself expose
GLOW. The exact source of PyMuPDF, and of every other GPL part, is published
with each release, and the portable package leaves it out.

## Finding a finished job

Open **File > Notifications** (**Ctrl+Shift+N**). A completed transcript opens
in **Review Transcript**. Read it privately, then choose Copy, Save As, or
Open in QUILL. Opening the notice alone makes no extra file. **Open in QUILL**
creates a separate editable copy.

While you work in the app, you hear the result once and can read it on a
braille display. In another program, you get a Windows notification. If
Windows cannot show it, the app speaks instead. Quiet Hours can hold a
background success for later. Failures always get through.

Choose a notification to read the transcript or reach the exact failed
recording or download in **Progress**. Press **Ctrl+Shift+PageUp** to open
Progress, or **Shift+F9** to review recent speech model downloads after a
restart.

## Choose the sections and format for a recording

In **Transcribe a Recording** (**Shift+F5**), press **Alt+U**
to choose a format, find sections on this computer and control speaker
labels and timestamps. Word is the initial save format. With a timed
recording and Review Dictation closed, **Ctrl+F3** lets you review an AI
summary, headings and names before applying them. Audio stays out of
the AI review.

## Follow one voice in a transcript

Moving between speakers and sections is faster in long transcripts.
If a saved transcript is unreadable, opening its notification gives you
one explanation. Your original stays untouched.

In **Progress** (**Ctrl+Shift+PageUp**), select a finished recording.
Press **Alt+A** for **Read Transcript**. Opening the reader leaves your
current document alone. **Open Result** still opens the result in its
usual place.

Press **Alt+N** in a read-only transcript to explore the commands.
Use **S** to skip to a change of speaker or **Alt+S** to stay with one
person. Press **W** to ask where you are. **F2** renames a speaker.
**V** controls names and **T** chooses timestamps. **Alt+A** saves
every turn in your chosen format. Timed captions keep their times.

## Choose who transcribes a recording

Use **Alt+I** to try the first minute with a model on this computer.
The preview never sends audio. In cloud setup you can keep reading the
details during Test. Removing a service returns focus to **Service**.

Press **Shift+F5**, then **Alt+V** to set up Google Gemini, OpenAI or
Microsoft Azure with your own key. Test asks before sending three seconds
of generated silence. Check the estimated cost and privacy details first.
Choose Yes or No separately for each file. A model on your computer is
still the default. Safe Mode blocks cloud transcription.

## Follow a conversation by speaker

Press **Shift+F5** and use **Alt+F** for **Find speakers**. The first time,
you can download the speaker model in **Speech Models** (about 121 MB,
plus about 17 MB of supporting software if the program needs it).
If the model is installed, Find speakers starts checked in QUILL Transcribe.
Clear it to switch it off. The app remembers your choice. Use **Alt+H** to give the number
of speakers, from 2 to 8, or choose **Not sure**. Review the labels before
sharing, especially with three or more voices.

The speaker step runs locally, before the words. It notices who is talking
every 10 milliseconds, so a new speaker starts a new paragraph at the right
word, even in the middle of a sentence. In our tests it gave 94 percent of
turns to the right speaker with two voices and 93 percent with three or
four. On the test computer it took about 3 minutes for an hour of
recording. Press **Ctrl+Shift+PageUp** to review Progress. You can stop a
job at any point. If speaker finding fails, the words are kept. If only one
voice is heard, you get plain text without speaker labels.

Then read the transcript by person. In the reader, **S** jumps to the next
change of speaker and **Alt+S** follows one person. **Ctrl+Shift+F** opens
the Speakers List: everyone, with how long they talk, their share of the
talking and their number of turns. Press **Enter** on a name to go to their
next turn. **W** tells you who is speaking, where you are and how long this
turn runs. The user guide explains the test results, the licences and how
to remove the download.
