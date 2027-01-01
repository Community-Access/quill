# QUILL Transcribe 1.0 Release Notes

*Version 1.0.0 is being prepared for release. Help > About QUILL Transcribe
shows the exact build you have.*

It is late, the reply to your landlord is half written in a web form, and you
would much rather say the rest than type it. You press one key, talk, and your
sentences appear in the form as you pause. Nothing is copied, nothing is
pasted, and your screen reader does not chatter "period, period, period" in
your ear while you think. When you are done, you press the key again.

That is QUILL Transcribe. It sits quietly in your notification area, and
whenever you press its key, in any field of any program, what you say is typed
right there. It uses the same speech models you know from QUILL and QUILL
Lite, and your voice stays on your computer unless you choose an internet
service yourself.

## Start here

Three steps are all it takes:

1. The first time QUILL Transcribe opens, a single setup page asks for a
   microphone, with a quick test, a speech model, and whether to start with
   Windows. Skip changes nothing.
2. Put the cursor wherever you want to write, press **Alt+Shift+Backslash**,
   and speak. Each phrase is typed when you pause.
3. Press the key again, or say "stop dictation", to stop.

If you would like to rehearse first, **Practice Dictation** (**Ctrl+Alt+P**)
gives you a field of its own and a recognition test, and **Help >
Tutorials** (**Ctrl+Alt+F1**) has five short lessons. The rest of these notes
walk through each part of the app in the order you are likely to meet it.

## Dictating into any program

The start and stop key is **Alt+Shift+Backslash** unless you change it. To
choose another, open **Start and Stop Key** (**Ctrl+Alt+Shift+D**) on the File
menu, then type the key or press Record Key and simply press it. If you empty
the box, the tray menu starts and stops dictation instead.

Some people like to hold the key down while they talk, and some prefer to say
"Quill dictate" to begin. Both are in More Dictation Settings, and both stay
off until you turn them on. The File menu also lets you choose keys of your
own for Dictation Status, for resuming, and for discarding held words, so you
can do those things from whichever program you are in.

### Quiet beside your screen reader

A phrase arrives faster than a screen reader can read it, so on its own the
reader would say only the last character it saw, which is usually "period".
QUILL Transcribe gently hushes that echo straight after typing, so what you
hear is a soft tone, or nothing, rather than a stream of punctuation. If you
would rather hear each phrase read back in full, choose that, and you hear
everything, punctuation included.

While a slow phrase is being worked on, a soft tick tells you it has not been
forgotten. The words heard so far appear on your braille display, and
**Dictation Status** (**Alt+F9**) tells you in one sentence what dictation is
doing right now.

### Your words never land in the wrong place

Suppose you switch to another program in the middle of a sentence. QUILL
Transcribe stops typing at once and tells you. Whatever you say next is held,
not typed anywhere, until you decide: **Resume** (**Ctrl+R**) types it where
you started, **Resume in This Field** (**Ctrl+Shift+R**) types it where you
are now, and **Discard Held Words** (**Ctrl+Shift+D**) lets it go. Anything
that could not be typed waits in **Recent Phrases** (**Shift+F11**) until you
type it or throw it away.

Some places are never typed into at all: password fields, programs running as
administrator, QUILL's own windows, and any program you add to the list of
programs dictation never types into, in More Dictation Settings. When QUILL
Transcribe declines, it tells you why. It never reads what is already in the
other program.

### Fixing things by voice

Say "QUILL" before a command and it is never typed. "QUILL scratch that"
removes the last phrase, "replace Tuesday with Wednesday" fixes a single word,
and "delete last sentence" does what it says. These work in other programs, on
the words QUILL Transcribe typed itself. If you would rather not say "QUILL"
first, choose **Next Phrase Is a Dictation Command** on the Dictation menu and
then say the command.

You can spell an address across several pauses, say a Markdown link, and
insert your snippets, abbreviations and clips by voice. When you want to hear
a phrase before it goes in, **Review Dictation** (**Shift+F4**) holds it for
you to check. **Dictation Commands** (**Ctrl+Shift+C**) lists everything you
can say.

### Making it yours

**My Words and Phrases** (**Alt+Shift+F10**) teaches dictation the names and
terms you use, and it imports and exports, so a list built elsewhere comes
straight in. **Dictation Profile** (**Ctrl+Shift+F**) and a dictation style
shape how your words are written. Your dictation settings can be shared with
QUILL, QUILL Lite and Quill Inkwell, so you set things up once for the whole
family. A history of what you said is kept only if you turn it on.

## Choosing a speech model

The built-in Moonshine is chosen for you. It works the moment QUILL Transcribe
is installed, with nothing to download and no internet. The built-in Whisper
is there too, and both understand Spanish as well as English.

**Choose Model** (**Ctrl+M**) shows every model with the things that matter:
whether it runs on your computer or sends your speech over the internet, its
tier (Lightweight, Balanced or High accuracy), which languages it knows, and
whether it is downloaded yet. At the top, Recommended for this computer names
the model that suits your machine, and tells you why.

That advice comes from listening to real people, not a synthetic voice. On a
typical computer with 8 GB of memory and four cores, it recommends NVIDIA
Parakeet Unified 0.6B for English, which got about half as many words wrong as
the built-in Moonshine on audiobooks no model had heard before. For Spanish it
recommends Parakeet Ultra 0.6B, a further-trained version of the model that
made a small fraction of the built-in Whisper's mistakes in our tests. We have
not tested Ultra itself yet. On a computer with 4 GB, the built-in models
remain the best advice.

Larger models download from the **Model Library** (**Ctrl+L**) only when you
ask. There, Switch to Recommended Model makes the recommended one your model
in a single press and changes nothing else. If it is not downloaded yet, you
are taken to its row so you can fetch it first. When you move away from a
model you downloaded, QUILL Transcribe offers to delete the old one and says
how much space that frees, with No as the answer if you just press Enter.
QUILL, QUILL Lite and QUILL Transcribe share these files, and the question
says so.

If your recordings are full of names, look for **Whisper with names** in the
Model Library. These four models are told the words in My Words and Phrases
before each phrase, so they can spell names better. They are for recordings, not
live dictation.

The model you choose is the one that runs. If it cannot run, you are told,
and nothing else is quietly used in its place. When you just want to keep
going, **Use the Built-in Model This Time** (**Ctrl+B**) does exactly that,
once.

### Dictating in Spanish

**Switch Dictation Language** (**Ctrl+Shift+F11**) moves between English and
Spanish. The first time you dictate in Spanish on a computer that could run
the better Spanish model, you hear one sentence suggesting it, with its size.
Nothing is downloaded or changed, and you hear it once across every QuillVille
program. In Spanish, the spoken commands stay in English for now.

### Using your own speech account

If you already pay for a speech service, OpenAI with your own key, or any of
twelve speech companies from Microsoft Azure to IBM Watson, can do the
listening instead. Set them up in **Dictation Settings** (**Ctrl+,**) with the
Speech Providers button. Keys are kept in Windows Credential Manager, nothing
is sent until you say yes, and No is the default. Choose Model does not list
these providers yet, so choose them in Dictation Settings.

## Transcribing a recording

Dictation is for the words you are about to say. For words already spoken, in
an interview, a lecture or a voice memo, there is **Transcribe a Recording**
(**Shift+F5**). Choose an audio or video file, and QUILL Transcribe turns it
into text in the background while you carry on with something else. It can
even translate a Spanish recording into English as it goes.

Before you start, you can choose the output format, with Word as the starting
choice, and decide whether to add sections, speaker labels and timestamps. To
check that a model suits the recording, try the first minute with a model on
your computer. That preview never sends your audio anywhere.

### Finding who spoke

Turn on Find speakers and QUILL Transcribe works out who is talking before it
writes the words, so a new speaker starts a new paragraph at the right word,
even in the middle of a sentence. The first time, it offers to download the
speaker model, which is about 121 MB. You can tell it how many people are in
the recording, from two to eight, or leave it to work out. In our listening
tests it gave more than nine turns in ten to the right speaker, with two
voices and with four. Review the labels before you share a transcript, all
the same, especially when three or more people are talking. If speaker finding
fails, the words are kept, and if only one voice is heard you simply get plain
text.

### Reading the transcript

When a transcript is finished, it opens in Review Transcript, where you read
it privately and then choose Type into a Field, Copy All, Save As, or Open in
QUILL. Opening it in QUILL makes a separate copy you can edit, and your
original stays untouched.

A long transcript is much easier to follow in the transcript reader. Open it
with **Read Transcript** on the File menu. The reader answers single letters,
the way a screen reader's browse mode does: S moves to the next change of
speaker, Alt+S follows one person from turn to turn, H moves by section, and W
tells you who is speaking, where you are and how long this turn runs. Ctrl+Shift+F
lists every speaker, with how long each one talks and how many turns they
take, and Enter on a name takes you to their next turn. F2 renames a speaker
everywhere in the transcript, V shows or hides the names, and T chooses how
timestamps appear.

### Letting the AI tidy it up

If you use AI, **Speakers, Sections and Summary** (**Ctrl+F3**) on the AI
menu reads the transcript as text, suggests names for the speakers from what
they say, adds section headings, and writes a summary and a list of actions.
You see the whole result before anything changes, and only Apply puts it in.
This needs an AI that can run tasks, such as your ChatGPT plan, GitHub Copilot
or Codex. The AI only ever sees the words, never your recording.

**Ask** (**Ctrl+Shift+8**) lets you ask questions about the transcript you
last reviewed, or the phrases you dictated this session. It answers on the AI
you picked in **Choose Your AI** (**Ctrl+Shift+F8**), which can be the free AI
hosted by the QUILL project. **Which AI Am I Using**
(**Ctrl+F8**) tells you in one line which one is answering.

### Sending a recording to a cloud service

A model on your computer is always the default for recordings. If you would
rather use Google Gemini, OpenAI or Microsoft Azure with your own key, set it
up with Set Up Cloud Transcription, under Accounts and Usage on the AI menu.
Before you commit, Test asks before it sends three seconds of generated
silence, so you can check the connection without sending anything of yours.
Check the estimated cost and the privacy details, and you are asked yes or no
again for each file. Safe Mode blocks cloud transcription altogether.

## Keeping track of background work

Transcription takes a while, so QUILL Transcribe makes it easy to check in
without losing your place. **Say Progress** (**Ctrl+Shift+PageDown**) tells
you how a job is going while you keep working. **Progress**
(**Ctrl+Shift+PageUp**) opens the full list, where you can pause a job at its
next safe break, resume it, open a finished result, or read how to recover
from a failure. Press F1 on any control there to hear what it does, and
Escape to return to your work.

When a job finishes while you are in the app, you hear the result once and
can read it on your braille display. If you are in another program, you get a
Windows notification instead, and if Windows cannot show one, the app speaks.
**Notifications** (**Ctrl+Shift+N**) on the File menu keeps them all, and
choosing one takes you straight to the transcript or to the job that needs
attention. Quiet Hours can hold a success for later, but a failure always gets
through. **Activity** (**Shift+F9**) reviews recent speech model downloads,
even after a restart.

## Working with the rest of the family

Only one program dictates at a time. While QUILL Transcribe runs, Quill
Inkwell's Dictate Anywhere key is passed to it, and the first time QUILL
Transcribe starts, it brings over the settings and key you chose there.

Quill Cast and Quill Radio have no speech engine of their own. Their Dictate
Here command on the Edit menu (Ctrl+F11) asks QUILL Transcribe to dictate into
the box you are in, starting it in the tray if it is not already running.

## Good to know

- Dictation understands English and Spanish.
- Nothing is recorded until you start, and recordings of your voice are never
  kept. Words that could not be typed are kept, sealed to your Windows account,
  until you type or discard them.
- Press F1 on any window or control to hear what it is for. **What's New**
  (**Ctrl+Shift+F1**) on the Help menu opens what is new in this version, and
  **Changelog** (**Alt+Shift+F12**) lists every change.
- You can put your Quill Inkwell abbreviations and your clips into any program
  by voice: say "QUILL insert abbreviation" or "QUILL insert clip" and its name.
  Inkwell does not need to be running.
- **App Sounds Play On** (**Ctrl+Shift+S**) on the Options menu chooses where
  QUILL Transcribe's sounds play, and **App Sounds** (**Alt+Shift+M**) turns
  them off.
- QUILL Transcribe stays sharp at any display scaling, at 125, 150 and 200
  percent and across monitors with different scaling.
- **Stable, Beta or Dev: you choose.** Help > Release Channel sets which
  versions your copy is offered. Every copy starts on Stable. Joining Beta
  saves a copy of your settings first, and you can always come back.

Questions or problems? Choose **Get Help from Support** (**Ctrl+Alt+F2**) on
the Help menu, or write to support@community-access.org.

## If you tried a test build

Everything in QUILL Transcribe is new to most people, but if you tried a test
build, a few changes are worth knowing about. The full list, grouped by area,
is in the changelog in the docs folder.

**Five English-only models were removed.** Distil-Whisper small.en, Whisper
small.en, Distil-Whisper medium.en, Whisper medium.en and Distil-Whisper
large-v3 are no longer offered, because NVIDIA Parakeet Unified 0.6B made
fewer mistakes than any of them on real recordings, and ran faster. Whisper
base.en and every Whisper model without ".en" in its name stay. If one of the
five was your model, you now use Parakeet Unified if you have already
downloaded it, or the built-in model if not, and you are told once, the next
time dictation starts. Nothing is downloaded for you.

The old files are not deleted. They stay in
`%LOCALAPPDATA%\QuillVille\Dictation\models` (in a portable copy,
`data\dictation\models` inside the portable folder), in a folder named
`whisper-small.en-int8`, `whisper-distil-small.en-int8`,
`whisper-medium.en-int8`, `whisper-distil-medium.en-int8` or
`whisper-distil-large-v3-int8`. Delete that folder to free the space.

**Moonshine base keeps every word of a long phrase.** It no longer drops
phrases longer than about eight and a half seconds, and no longer loses a word
where a long phrase is cut in two.

**Pinned to the taskbar, QUILL Transcribe opens as itself.** An older pin that
asks "Several QuillVille apps are installed" now opens the app you pick, with
all of its settings. To replace an old pin, unpin it and pin QUILL Transcribe
again after you update.

## A note on the shared runtime's licence

Installed QUILL Transcribe uses the shared QuillVille Runtime, which includes
PyMuPDF 1.28.2 under the AGPL-3.0 licence through GLOW. QUILL Transcribe does
not itself expose GLOW. The exact source of PyMuPDF, and of every other GPL
part, is published with each release, and the portable package leaves it out.
