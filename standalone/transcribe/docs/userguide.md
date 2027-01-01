# QUILL Transcribe User Guide

QUILL Transcribe types what you say into the program you are using. Write an
email in Outlook, fill in a form in Edge, Chrome or Firefox, add a note in
Notepad or a paragraph in Word, all by speaking, without leaving the program.

It uses the same speech models and the same dictation as QUILL and QUILL Lite.
If you already dictate in QUILL, the words, punctuation and commands you know
work here too.

Version 1.0.0, not yet released. It will be the first public release.
Help > About shows the exact build you have.

## What it promises

- **Your words go where you started.** Dictation writes into the field that had
  the focus when you started it, and only that field. If you move somewhere
  else, dictation pauses and keeps your words until you say where they go.
- **It never reads the other program.** QUILL Transcribe types into the field.
  It does not read what is already there, what the page says, or what is in
  your email.
- **Your speech stays on your computer.** The built-in models run on this
  computer. Your speech only goes over the internet if you choose an internet
  model yourself, and you are asked first.
- **The model you choose is the model it uses.** It never switches models on
  its own.
- **Nothing listens until you start.** The microphone opens when you start
  dictation and closes when you stop.

## Getting started

### Installing

The installer offers **Create a desktop icon**; it starts unchecked, and an
update keeps whatever you chose last time. The installer's last page has
**Launch QUILL Transcribe now**, already checked, so QUILL Transcribe opens when
you choose **Finish** there.

### The first time

The first time QUILL Transcribe opens, it shows **Set Up QUILL Transcribe**.
It has one page:

1. **About QUILL Transcribe** - a short description to read with the arrow keys.
2. **Microphone** - the Windows default, or a microphone you name. Press
   **Test Microphone** to record four seconds and hear how loud it was and what
   it heard. The test stays on your computer and nothing is kept.
3. **Speech model** (Alt+D) - the models already on this computer, each with
   its tier (see "Choosing a model"). Moonshine is chosen to begin with, and
   is a good place to start: it is built in, quick, works with nothing
   downloaded, and adds punctuation for you. Below it, **Recommended for this computer**
   (Alt+P) is one line naming the model that suits your computer and why. It
   is only advice: the model in the box above is the one you get.
4. **Start and stop key** - the key that starts and stops dictation from any
   program. It is **Alt+Shift+Backslash** (`Alt+Shift+\`) unless you change it.
   Type another, for example Ctrl+Alt+PageUp, or press **Record Key** (Alt+C)
   and then press the combination you want: it is written into the box for you.
   Leave the box empty for no key. A key another QuillVille app already uses is
   refused with the name of the app that uses it. If a key does something else
   when you press it in Record Key, another program already uses it: type it, or
   choose another.
5. **Command key** - optional, and empty unless you choose one. Press it in
   the field you are dictating into and the next thing you say is a command,
   as if you had said QUILL first (see "The command word"). Type a key, or
   press **Record Command Key** (Alt+N) and press it. It must not be the start
   and stop key.
6. **Start QUILL Transcribe when I sign in to Windows** - off unless you check
   it. When it is on, QUILL Transcribe opens in the tray. It still does not
   listen until you start dictation.

Press **Finish** to keep your choices or **Skip** to change nothing. You can
open setup again at any time from the Help menu (Ctrl+Alt+S).

Either way, QUILL Transcribe then names the place to try dictation safely:
"Practice Dictation (Ctrl+Alt+P) types only into its own box, a safe place to begin."

### The tray

QUILL Transcribe lives in the notification area, the system tray. To reach it
from the keyboard, press Windows+B, find QUILL Transcribe with the arrow keys,
and press the Applications key or Shift+F10 for its menu.

The menu starts with three lines you can read but not press: what dictation is
doing, which model it uses, and which dictation profile is in use. Then:

- **Start Dictation** or **Stop Dictation**
- **Resume**, **Resume in This Field** and **Discard Held Words**, when dictation is paused
- **Choose Model**, **Choose Microphone**, **Dictation Settings**, **Dictation Profile** and **Model Library**
- **Transcribe a Recording**
- **Progress**
- **User Guide** and **Check for Updates**
- **Show QUILL Transcribe** and **Exit QUILL Transcribe**

The tray icon's name also says what dictation is doing, for example
"QUILL Transcribe - Listening". With a profile other than Standard it says that
too: "QUILL Transcribe - Listening - Email profile".

If Windows has no notification area for QUILL Transcribe, its window stays open
instead, and closing it puts it on the taskbar. QUILL Transcribe says so when it
starts.

### The window

Press Enter on **Show QUILL Transcribe** in the tray menu, or your show and
hide key if you chose one. The window shows:

- **State** (Alt+E) - Ready, Listening, Hearing you, Paused, or Waiting for you to
  switch to a field.
- **Start Dictation** - the button changes to Stop Dictation while dictation is on.
- **Resume** (Alt+R), **Resume in This Field** (Alt+T) and **Discard Held Words** (Alt+C) - for when dictation is paused.
- **Model and microphone** - the model, microphone, dictation profile (and
  whether it is locked) and keys in use.
- **What happens next** - what starting dictation will do, or why it paused or
  could not start.
- **Choose Model**, **Choose Microphone** and **Dictation Settings**.
- **AI** - which AI QUILL Transcribe uses, for example "AI: ChatGPT plan".
  Press Enter on it to open Choose Your AI. It has no Alt letter; Tab gets
  there.

Closing the window keeps QUILL Transcribe running in the tray. To quit, choose
**Exit** in the File menu (Ctrl+Q) or **Exit QUILL Transcribe** in the tray menu.

## Practice and lessons

New to dictation, or to a new microphone or model? Practise in QUILL
Transcribe's own window first. Nothing you say there goes into another program.

### Practice Dictation

Open **Practice Dictation** from the Dictation menu (Ctrl+Alt+P). The window
has, in Tab order:

- **Sentence to read aloud** - a sentence for the recognition test.
- **Practice field** - QUILL Transcribe's own field. The focus starts here.
- **Result** - the last recognition test's score.
- **Start Dictation Here** (Alt+H) - starts dictation in the practice field, or
  stops it. Ctrl+F11 does the same while you are in this window.
- **Read This Sentence** (Alt+T) - the recognition test, below.
- **Score the Field** (Alt+S) - scores everything in the practice field
  against the sentence.
- **Next Sentence** (Alt+N) - shows another of eight sentences.
- **Close** (Escape) - stops dictation in the field and closes the window.

Everywhere else, starting dictation from QUILL Transcribe's own window waits
for you to switch to another program, because the window itself is never
dictated into. The practice field is the one exception: Start Dictation Here
writes into it straight away. The same checks as any start still apply (Safe
Mode, the microphone, your model), and if dictation is already on in another
program you are asked to stop it first.

Everything works in the practice field as it does elsewhere: punctuation by
voice, "QUILL scratch that", "QUILL caps on", snippets, Review Dictation, and
your profile. Formatting profiles (Document, Email) treat the field as plain
text, as they would Notepad. When dictation stops, by any route, it goes back
to working in other programs as usual.

**Example.** Press Ctrl+Alt+P, then Alt+H. You hear "Dictation on". Say
"this is my first dictation period" and pause. You hear your words read back,
and the practice field holds "This is my first dictation."

### The recognition test

Press **Read This Sentence** (Alt+T). The practice field is cleared, dictation
starts in it if it was off, and the status bar shows the sentence. Read the
sentence aloud at your usual pace, then pause. The first thing written is
compared with the sentence word for word, and you hear the result once; it
also stays in the Result field. For example:

- "All 9 words right. Recognition is working well."
- "78 percent right: 2 differences in 9 words. Not heard as said: jumps, lazy.
  Try speaking a little slower, moving closer to the microphone, or a larger
  model in Choose Model."

Capitals and punctuation do not count; the test is about the words. Below 80
percent you are given the three suggestions above. If you said the sentence
in two breaths, only the first part is scored; press **Score the Field**
(Alt+S) to score everything in the field instead. The score uses the same
word-error count as QUILL's dictation benchmark, so it means the same thing.

Limits: the sentences are in English, and the test checks your microphone,
model and voice together. It cannot tell which of the three to change.

### Tutorials

**Tutorials** in the Help menu (Ctrl+Alt+F1) opens five short lessons in the
same Tutorials window as QUILL and QUILL Lite:

1. Your first dictation, in the Practice window.
2. Pause and resume in another program.
3. Commands with the command word.
4. Snippets and clips by voice.
5. Review before it is typed.

Each step says what to do, why, and what you should hear. Where a step names a
command, **Try it** runs it for you. The same lessons are in the tutorial book,
`tutorials.html` beside this guide.

## Dictating

### With your key

1. Go to the field you want to write in: the body of an email, a box on a web
   page, a document.
2. Press your start and stop key. You hear the dictation tone and "Dictation on".
3. Speak. When you pause, what you said is typed where the cursor is.
4. Press the key again, or say "stop dictation", to stop. Anything you were
   still saying is written first.

### Holding the key to talk

If you would rather hold a key while you speak, as with a walkie-talkie, open
**Dictation Settings**, choose **More Dictation Settings**, and check **Hold
the dictation key to talk** (Alt+H). It is off until you turn it on, and it is
the same setting QUILL and QUILL Lite have for Ctrl+F11. Then:

- Hold your start and stop key and talk. When you let go, dictation stops,
  keeping your last phrase.
- What you say while the key is down is typed the moment you let go, not
  before. Your start and stop key has Alt or Ctrl in it, and letters typed
  while one of those is held would reach the other program as shortcuts.
- A quick press still turns dictation on, and the next press turns it off.

Keys with Ctrl in them make most screen readers stop talking while they are
held, so a key with Alt, such as the default Alt+Shift+Backslash, works best
for holding.

### Starting with your voice: the wake phrase

You can start dictation by saying the wake phrase, "Quill dictate" unless you
change it, instead of pressing a key. Open **Dictation Settings** and check
**Listen for the wake phrase while dictation is off** (Alt+H in that window);
the **Wake phrase** box (Alt+W) is where you change the words. It is off until
you turn it on, and when you turn it on you hear "Listening for your wake
phrase whenever another program is in front."

While it is on:

- The microphone stays open whenever another program is in front, and the
  State field and the tray say **Listening for your wake phrase**. Nothing it
  hears is written, kept or sent anywhere until it hears the wake phrase at the
  start of what you say.
- Say "Quill dictate" in the field you want, and dictation starts there.
  Anything you say after the wake phrase in the same breath is typed: "Quill
  dictate dear Sam comma" writes "Dear Sam,".
- When you stop, it goes back to listening for the wake phrase, and says so.
- It does not listen while QUILL Transcribe's own window, QUILL or QUILL Lite
  is in front (they have their own dictation), or while a program on your
  never-type list is in front, such as a password manager.

### From the tray or the window

When you start from the tray or the window, QUILL Transcribe has the focus, and
it never types into itself. So it waits: QUILL Transcribe says "Switch to the
field you want", and dictation starts as soon as you are back in another
program. Alt+Tab, or Escape out of the tray menu, takes you there. If no other
program comes forward within 20 seconds, it gives up and says so. Choosing the
same command again while it waits cancels it.

### What you hear

You hear a tone when dictation starts and stops, and after each phrase. Your
screen reader already reads what is typed, so QUILL Transcribe does not read the
words back unless you ask it to in **Dictation Settings**.

With a large model there can be a few seconds between your pause and the text.
So that the wait is not silent, QUILL Transcribe plays a soft tick once a second
while a phrase is still being worked on. There is no tick for a phrase that
arrives within a second. The first time in a session that a phrase takes four
seconds, you also hear "Still working on that phrase." The ticks stop as soon as
the text arrives, or if recognition fails. While a tick plays, the microphone is
not listened to for a moment, as with every QUILL sound, so the tick is never
typed as speech. To turn the tick off, open **Dictation Settings**, choose
**More Dictation Settings**, and clear **Tick while a phrase is being worked
on**. It is on by default here and off in QUILL and QUILL Lite.

**What you hear after each phrase** in Dictation Settings decides the tick
too. Set to nothing, there is no tick and no sentence. Set to words only, there
is no tick; you hear "Still working on that phrase." when a phrase has taken
four seconds, each time that happens. If your sound pack has no tick sound, you
hear the sentence at four seconds instead of the ticks, each time.

**Hear Start, Phrase and Stop**, the button after those three choices, plays
what dictation will do with them as they are in the window now: dictation
starting, a phrase being written, and dictation stopping, a moment apart. Try
a choice, listen, and press Cancel if you would rather keep what you had:
nothing is saved until OK. Press the button again, or Escape, to stop it;
Escape then does not close the window. If your sounds are off, or a choice is
silent, it says so.

It speaks when something happens that your screen reader cannot tell you: that
dictation paused, that it could not start and why, that a phrase may be
incomplete.

**On a braille display**, while you are working in the other program, you see
the words heard so far ("Hearing: dear Sam") with a model that shows them
while you speak, and the changes dictation shows without saying them: Command
mode, Waiting for a command, and Listening for your wake phrase. These go to
the display only and are not spoken. To hear the words so far as well, choose
**Show it, and say new words quietly** for **While you speak, the words heard
so far** in More Dictation Settings. You then hear each word once, when the
model has settled on it, never a word it is still changing its mind about,
and never the same word twice.

**Dictation Status** (Alt+F9 in the window, as in QUILL and QUILL Lite) says in
one sentence what dictation is doing, the program it is writing into, the model,
and how many phrases are held, for example "Dictation is paused in OUTLOOK,
using Moonshine, with 2 phrases held." To ask from another program, choose
a Dictation Status Key (see Keys).

## When the focus moves: paused, not lost

If you move to another field, another program or another window while
dictating, QUILL Transcribe stops typing. It does not follow you. You hear
"Dictation paused" and the reason.

The field you started in is known by its program, its window and the field
itself, never by what it says. The same program closed and opened again counts
as a different place, and so does a moment when Windows cannot say which field
has the focus: in both cases the words are held, not typed.

While it is paused, it keeps listening and holds what you say. Nothing is
typed anywhere. Then you choose:

- **Resume** (Ctrl+R in the window) - go back to the field you started in
  first. The held words are typed there and dictation carries on.
- **Resume in This Field** (Ctrl+Shift+R) - make the field you are in now the
  one dictation writes into. It gets the same safety checks as a fresh start.
  If you choose it from the tray or the window, it waits for you to switch to
  the field, as starting does. Choose it again to cancel the wait; your words
  stay held.
- **Discard Held Words** (Ctrl+Shift+D) - throw away what was held. Dictation
  stays paused until you resume or stop.

While paused, "scratch that" takes back the last held phrase, and "stop
dictation" stops. If you stop or exit while words are held, you are told how
many were not written, and exiting asks before throwing them away.

Up to 50 phrases are held. Held words are also kept on this computer, sealed
for your Windows account, so a crash, a sleep or exiting loses nothing. Resume
and Discard Held Words delete them. If you stop or exit while words are held,
they stay for next time: stopping says "They are kept in Recent Phrases", and
the next start says how many are waiting. A phrase Windows stopped typing
part-way through is kept the same way.

To resume or discard without coming back to QUILL Transcribe's window, choose a
**Resume Key** and a **Discard Held Words Key** in the File menu (see Keys).
Pressed in the field you started in, the Resume Key types the held words there
and carries on; the Discard Held Words Key throws them away.

## Where it will not type

QUILL Transcribe refuses, with a sentence saying why, when:

- the field is a password field;
- the program is running as administrator and QUILL Transcribe is not, because
  Windows does not allow it;
- the focus is in QUILL Transcribe itself, or in a QUILL or QUILL Lite window.
  You hear "This is a QUILL window: press Ctrl+F11 to dictate here." Both
  editors dictate into their own documents with Ctrl+F11;
- the program is on your list of programs dictation never types into. You hear,
  for example, "Dictation does not type into KeePass. Move to another
  program." The list starts with the common password managers and the Windows
  sign-in, lock and administrator prompts. Change it in **More Dictation
  Settings**, with **Programs Dictation Never Types Into...** (Alt+N).
  Programs are matched by file name, like keepass.exe, never by a window title,
  and words already held stay held;
- the chosen model or microphone is not available.

While you use OpenAI or a speech provider, the state line ends "Speech goes
to" and the company's name, for example "Speech goes to OpenAI.", because
those are the only choices that send your voice off this computer (see
Models).

If Windows does not take all of a phrase, QUILL Transcribe stops and says part
of it may be missing. Check the field before you carry on. It never says a
phrase went in when it is not sure.

## Programs and how well dictation works in them

QUILL Transcribe is made to type into almost any program with a text field. The
programs below are the ones we measure, by typing the same short dictation into
each and checking that every phrase arrived exactly. **None of them has been
measured yet**, so every row says Untested. That does not mean dictation fails
there. Try a short sentence first, and check what was typed.

- **Supported**: at least 95 out of every 100 phrases arrived exactly.
- **Best effort**: at least half did. Dictation works, but check what was
  typed.
- **Unsupported**: fewer than half did.
- **Untested**: not tried yet on that version.

Programs update often, so each row says when it was checked and when it is
due to be checked again. If a program you use behaves differently from its
row, tell us which version you have.

<!-- compatibility:start -->
| Program | Version | Result | Phrases exact | Checked | Review by | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| Notepad | 11.2607.14.0 | Untested | - | 2026-10-15 | 2027-01-13 | The test run was interrupted before it finished, so nothing was measured yet. |
| WordPad | - | Untested | - | 2026-10-15 | 2027-01-13 | WordPad was removed from Windows 11 in version 24H2. |
| Microsoft Word | 16.0.20430.20146 | Untested | - | 2026-10-15 | 2027-01-13 | Installed on the test computer, not run yet. |
| Microsoft Outlook | 16.0.20430.20146 | Untested | - | 2026-10-15 | 2027-01-13 | Installed on the test computer, not run yet. |
| Microsoft Edge | 155.0.4283.45 | Untested | - | 2026-10-15 | 2027-01-13 | Installed on the test computer, not run yet. |
| Google Chrome | 155.0.8059.84 | Untested | - | 2026-10-15 | 2027-01-13 | Installed on the test computer, not run yet. |
| Mozilla Firefox | 157.0.1.583 | Untested | - | 2026-10-15 | 2027-01-13 | Installed on the test computer, not run yet. |
| Visual Studio Code | 1.142.0.0 | Untested | - | 2026-10-15 | 2027-01-13 | Installed on the test computer, not run yet. |

Each tested program was sent the same 12 phrases. A phrase counts as
exact when the program's text, read back afterwards, grew by exactly that
phrase. A program's own formatting, such as Word's curly quotes, and its
own line ending are not counted as changes.
<!-- compatibility:end -->

## Commands while dictating into other programs

### The command word

In QUILL Transcribe a command starts with the command word, **QUILL**:
"QUILL scratch that", "QUILL caps on", "QUILL start spelling". Said on its own,
"scratch that" is typed as words, because a command typed into an email by
mistake is much harder to take back than one in a document. Only the stop
phrase, "stop dictation", works without the word, and "stop spelling" while
you are spelling. This is called strict mode,
and it is on in QUILL Transcribe; QUILL and QUILL Lite leave it off.

- QUILL counts only as the first word after a pause. "I told Quill about it"
  is typed as words.
- Whatever follows "QUILL" is never typed. If it is not a command, you hear
  the error sound and "Not a command. Say it again, or say QUILL type that to
  write it." Saying **"QUILL type that"** types those words after all, once.
- To type the word itself, say **"literal QUILL"**.
- Say **"QUILL"** on its own and pause, and the next thing you say is a
  command. A short rising tone tells you it was heard.
- **"QUILL command mode"** takes several commands in a row without the word.
  You hear the tone and "Command mode", and the State field and the tray icon's
  name say Command mode. Say **"dictation mode"** to go back. With no command
  for eight seconds it ends by itself with a falling tone, and what you say
  next is typed.
- The **Command Key**, if you chose one, does the same from the field you are
  in: press it, then say the command. Press it twice for command mode, and
  once more to go back. If dictation is off, it starts dictation in that field
  first. In the QUILL Transcribe window, **Next Phrase Is a Dictation Command**
  on the Dictation menu does the same. It has no key: in QUILL and QUILL Lite,
  F11 is now the Command Key, which never touches dictation.

The command word, strict mode, and how long command mode waits are in
**More Dictation Settings** (see "Dictation Settings").

### What works in another program

These work in any program, after the command word:

- "stop dictation" (with or without the word)
- "scratch that" - removes the last phrase, but only while you are still in the
  same field
- spelling: "start spelling" and "stop spelling". While spelling, each phrase
  joins the letters you spelled just before it with no space, so you can spell
  an address a few characters at a time: "juliet oscar", a pause, "at sign
  echo x-ray", a pause, "dot charlie oscar" types *jo@ex.co*. Say "space" for a
  space; a whole word such as "smith" is not a letter and is left out
- capitals and spacing: "caps on", "all caps on", "no space on" and their "off" forms
- "switch to Spanish" and "switch to English"
- punctuation and layout: "comma", "period", "new line", "new paragraph" and the rest.
  A Markdown link works too: "open bracket the guide close bracket open paren
  page close paren" types `[the guide](page)`, with no space between the
  bracket and the parenthesis
- emoji and rarer characters: a word in My Words that is replaced with an
  emoji is typed as one character, even in a plain box such as the Run box
  (Windows+R). A program whose font has no picture for it may show a box,
  but your screen reader reads it by name
- your snippets, abbreviations and clips: "insert snippet" and the snippet's
  name, "insert abbreviation" and the abbreviation, "insert clip" and a clip's
  number or name ("paste clip" and a number works too). They come from the
  same lists QUILL and Quill Inkwell use, and are typed as one phrase, so
  "scratch that" takes all of it back. See "Inserting your abbreviations and
  clips" below
- "what can I say" for a short spoken answer
- correcting the words dictation itself typed: "correct that" and "choose one"
  to "choose three", "capitalize that", "all caps that", "no caps that",
  "replace" some words "with" new ones, "change that to" and new words, "delete
  last sentence" and "delete previous paragraph". See "Correcting in another
  program" below

A snippet with blanks asks for each one before anything is typed. Say "QUILL
insert snippet bug report" and you hear the snippet's name, how many blanks it
has, and the first blank's name, like "Summary?". Say the answer; spoken
punctuation works in it. For a choice you hear the options, "Choose NVDA, JAWS
or Narrator.": say one, or "choose two". Say "skip" to leave a blank empty,
"scratch that" to answer the one before again, or "cancel" to type nothing.
The command word is allowed before an answer but not needed. When the last
blank is answered, the whole snippet is typed as one phrase, so "QUILL scratch
that" takes all of it back. A date or time in a snippet comes from this
computer's clock.

One limit: where a snippet or an abbreviation would put the cursor in the
middle, the cursor stays at the end, because QUILL Transcribe cannot move it
inside another program's text without reading it. For the same reason, "QUILL
read that" reads back what dictation typed, all of it, but "read last
sentence" and the other commands that read a document work only in QUILL.

Commands that need to read the other program's text, such as "select that",
"go to", "correct" and a word, or "copy all", only work in QUILL's own
documents. In another program you hear "That works in QUILL's own documents"
and nothing changes.

### Inserting your abbreviations and clips

Your Quill Inkwell abbreviations and your clip slots can be put in by voice,
in whatever program you are dictating into. Quill Inkwell does not need to be
running.

- **"QUILL insert abbreviation sig"** types what *sig* expands to, and you hear
  "Inserted sig". "QUILL expand abbreviation sig" does the same.
- **"QUILL insert clip 3"** types clip slot 3, and **"QUILL insert clip
  address"** types the slot you named Address. "QUILL paste clip 3" still
  works too. The clip slots are the same twelve as Quill Inkwell's clip slots
  and QUILL's Copy Tray.

Say the abbreviation the way it sounds. Capitals, spaces and punctuation do
not matter, so "sig" finds *;sig*, and so does "semicolon sig". Letters
spelled one at a time count ("s i g"), and a number can be said as a word
("addr two" finds *addr2*). You can also say an abbreviation's description, or
the first words of it: "QUILL insert abbreviation home address" finds the entry
described as "Home address, full".

Which entry is used is decided the way Quill Inkwell decides it: your own
abbreviations first, then each library you subscribe to, in the order you set
in Inkwell. An exact match on an abbreviation always comes before a match on a
description. If two entries match equally well, QUILL Transcribe does not
guess: you hear "2 abbreviations match sig. Nothing was typed." When nothing
matches you hear "No abbreviation called sig", and the words you said are not
typed either. If you add an abbreviation in Inkwell while you are dictating,
it is ready by your next phrase.

What goes in is what Inkwell would type:

- dates, times and the other variables are filled in from this computer's
  clock, an abbreviation that includes another one brings it in, and one that
  uses the clipboard uses its text;
- bold, italic and other formatting goes in as plain text;
- the expansion goes in exactly as it is written in the entry, because spoken
  words carry no capitals;
- where an abbreviation would put the cursor in the middle, the cursor stays at
  the end.

**Questions by voice.** An abbreviation that asks you something before it is
typed, like a name, a number or a choice, asks it out loud. You hear the
abbreviation, how many questions it has and the first one, like "Abbreviation
dear, 1 question. Say cancel to stop. Name?". Say the answer, and spoken
punctuation works in it. For a choice you hear the options: say one, or
"choose two". Say "skip" to keep the starting value, "scratch that" to answer
the one before again, or "cancel" to type nothing. When the last question is
answered, the whole abbreviation is typed as one phrase. Your answers are not
remembered for next time.

Some abbreviations cannot be put in by voice, and you hear why:

- one that asks for a date, a choice of several items, a check box, or a
  section that repeats. Insert it from Quill Inkwell's Quick Insert instead;
- one that presses keys, like Tab or Enter, or waits. Dictation can only type,
  so insert it from Quill Inkwell's Quick Insert. One from a library where keys
  are not allowed stays off, as it does in Inkwell;
- one that uses the selected text, because QUILL Transcribe never reads the
  other program's text;
- one that is switched off, is in a group that is switched off, or is kept to
  other programs.

Putting an abbreviation in by voice changes nothing in Inkwell: it is not
counted as used, and Inkwell does not expand it again or learn from it.

To turn this off, uncheck **Insert Abbreviations and Clips by Voice** on the
**Options** menu (Alt+O, then V). It is on unless you turn it off. While it is
off, "insert abbreviation", "insert clip", "paste clip" and "insert snippet"
say that it is off and type nothing.

### Correcting in another program

QUILL Transcribe never reads the other program's text. What it can do is
remember the words it typed there itself, since the focus last moved, and
change those: it takes them back with Backspace and types the corrected words,
starting from the first letter that changes.

- **"QUILL correct that"**, then **"QUILL choose two"**: with Moonshine,
  Whisper or a downloaded model, the other built-in engine listens to your
  last phrase again, and you hear both answers, for example "1: the whether is
  nice. 2: the weather is nice. Say choose and the number." With Windows speech
  recognition you hear its own other guesses. The phrase is retyped with the
  one you choose.
- **"QUILL replace Tuesday with Wednesday"** looks only in the phrase you
  dictated last. If you said "see you on Tuesday at noon", Backspace takes back
  "Tuesday at noon" and "Wednesday at noon" is typed. If the words are not in
  that phrase, you hear "Not found." and nothing changes.
- **"QUILL change that to see you Friday"** puts the new words in place of the
  last phrase, keeping its capital and closing full stop.
- **"QUILL all caps that"**, **"QUILL capitalize that"** and **"QUILL no caps
  that"** change the capitals of the last phrase.
- **"QUILL delete last sentence"** and **"QUILL delete previous paragraph"**
  take back the end of what dictation typed, never anything before it.

With strict mode off, you can say these without QUILL.

To keep your own typing safe, a correction is refused, with one sentence, and
nothing is sent, when:

- **the focus has moved** since dictation typed the words: "The focus has moved
  since dictation typed those words, so they were left alone."
- **you have typed, clicked or moved the mouse** since then, because the cursor
  may no longer be where dictation left it: "You have typed or clicked since
  dictation typed those words, so they were left alone. Change them with the
  keyboard, or say them again." Windows tells QUILL Transcribe only *when* a key
  or the mouse was last used, never which key. Reading keys count too, so if
  you arrow back to check a word, change it with the keyboard instead.
- **the program is Word or Outlook**, for the commands that retype words.
  Those programs change words as you type them (AutoCorrect), so the count of
  letters to take back could be wrong: "Word can change words as they are
  typed, so dictation does not retype them there. Say scratch that and say it
  again." "Scratch that" and the two delete commands still work there, because
  they only take words away.

Whatever a correction replaced goes into **Recent Phrases** (Shift+F11),
marked "(before correction)", so you can type it again with Insert Again.

### What can I say

Saying "what can I say" while you dictate does not open a window, because a
window would take the focus and pause dictation. Instead you hear: "In another
program, you can say QUILL scratch that, new line, QUILL start spelling, QUILL
insert snippet and its name, or stop dictation. For the full list, open
Dictation Commands from the Dictation menu, Ctrl+Shift+C." With strict mode
off, the commands are said without QUILL.

**Dictation Commands** (Ctrl+Shift+C, in the Dictation menu) lists exactly
what works in other programs, and nothing that does not, followed by your own
words and phrases from My Words and Phrases.

## Review before it is typed

Sometimes you want to hear and check what you said before it goes into the
email. Say **"QUILL review that"**: the last phrase is backspaced away again
(or, if dictation was paused, the words it was holding are taken) and opened in
the **Review Dictation** window. Nothing more is typed into the other program
until you insert it.

- **Read the words** with the arrow keys. They are in an ordinary text box, so
  your screen reader reads them by line, word and character, and a braille
  display shows them. Type to change them, or keep talking: while the window is
  open, what you say is written into it, and the program you were in is left
  alone. This is an expected pause, so you do not hear "Dictation paused".
- **Ask the AI to change them**: say **"QUILL make it shorter"**, **"QUILL
  more formal"** or **"QUILL fix the grammar only"**, or type the instruction
  in **Ask the AI to change it** (Alt+K) and press Enter. You hear "Working",
  then what changed, in two sentences at most, such as "Changed next Thursday
  to Friday. Removed um, so." QUILL Transcribe works that out by comparing the
  words itself, never from the AI's own account. **Talk about it** (Alt+A)
  makes everything you say an instruction, without the command word.
- **Insert** (Ctrl+Enter, or say **"QUILL insert it"**) goes back to the field
  you were dictating into and types the words there once, with the same checks
  as every phrase: the same field, no password field, nothing on the list of
  programs it never types into. If the field cannot be typed into, nothing is
  typed, you are told why, and the words are in Recent Phrases (Shift+F11) for
  Insert Again. "QUILL scratch that" takes the inserted words back out.

The window's other keys: Ctrl+R reads all the words ("QUILL read it back"),
Ctrl+D says again what changed ("QUILL what changed"), Ctrl+Z undoes the AI's
last change ("QUILL undo that change"), Ctrl+Shift+Z goes back to exactly what
you said ("QUILL back to what I said"), and Escape stops a request on its way
or discards the words ("QUILL discard it"). From the QUILL Transcribe window,
**Review Dictation** (Shift+F4, in the Dictation menu, the key QUILL and QUILL
Lite use) opens it too, empty if there is nothing to take.

**The AI.** The review uses the AI you chose in QUILL Transcribe's own AI menu
(see "AI: Choose Your AI and Ask" below): your ChatGPT plan, GitHub Copilot or
your own key. QUILL's free AI does not change your words. Without one of them,
or in Safe Mode, AI is off: "QUILL review that" says "AI is off. Your words
were written as you said them." and leaves the phrase typed, and the window
still opens from Shift+F4 to edit and insert by hand. The first time, QUILL Transcribe asks before anything is sent
and names who receives it; No is the default and sends nothing. Only the words
in the window and your instruction are sent, with My Dictation Instructions if
you wrote any; nothing is ever read from the other program. Each change you ask
for is one request.

To send everything you say to the review window first, turn on **Send
dictation to review first** (Alt+V) in More Dictation Settings.

### Polishing what you said, only when you ask

**Polish** tidies punctuation, capital letters and small slips without
rewording anything, before the words are typed into the other program. It is
one request you ask for each time, it is off until you turn it on, and it never
runs by itself.

1. Open **Dictation Settings** (Ctrl+,), press **More Dictation
   Settings**, and check **Allow polishing my dictation with AI when I ask**
   (Alt+G). Press OK in both windows.
2. Dictate into your email as usual. When you want the last phrase polished,
   say **"QUILL polish that"** (or "QUILL polish it"). The phrase is backspaced
   away and opened in Review Dictation, then the polish request is made there.
   If Review Dictation is already open, the words in it are polished.
3. In the Review Dictation window you can also press **Polish** (Ctrl+P). The
   button is there only while polishing is allowed.
4. You hear "Polishing", then what changed. Read the words, then **Insert**
   (Ctrl+Enter, or "QUILL insert it") types them into the field once, or Undo
   Change (Ctrl+Z) takes the polish back.

The AI is asked to fix punctuation, capital letters, spelling and obvious
grammar slips only, and to keep your words, meaning, order and tone. It uses
the same AI and the same first-time question as the rest of the review: nothing
is sent until you say yes, and only the words in the window go. With AI off the
Polish button is greyed out, and with polishing not allowed "QUILL polish that"
says "Polish my dictation is off" and sends nothing.

### Correcting yourself as you talk

With **Fix it when I correct myself, like Thursday, no, Friday** (Alt+X)
checked in Dictation Settings, QUILL Transcribe types only what you meant when
you correct yourself in the middle of a sentence:

| You say | QUILL Transcribe types |
|---|---|
| meet on Thursday, no, Friday at noon | meet on Friday at noon |
| in June, no I mean July | in July |
| I have two no three cats | I have three cats |
| call me at 5, sorry, 6 | call me at 6 |
| send it to Ana, sorry, Maria (both names in My Words) | send it to Maria |

The marking words are "no", "I mean", "no I mean", "sorry" and "scratch that
word", and a correction is made only between two days, two months, two numbers
or two names from the Vocabulary list in My Words and Phrases. Everything else
is typed as you said it: "no, I don't think so" and "Is it Thursday? No,
Friday." stay as they are. The fix happens on this computer before anything is
typed, with no AI. It is off until you turn it on.

**Dictation style** (Alt+Y), in the same window, sets these choices together:
**Verbatim** (every word as you say it), **Clean** (no filler words, and your
corrections fixed) or, only when AI is set up in QUILL Transcribe, **Polished** (Clean,
plus Send dictation to review first and Allow polishing my dictation with AI).
Choosing Polished sends nothing by itself. Change a check box yourself and the
style shows **Your own mix of the settings below**.

**Remembering a correction.** When you fix the same word the same way twice
with "QUILL correct that" and then "QUILL choose two" (see "Correcting in
another program"), QUILL Transcribe offers to add it to My Words and Phrases,
so it comes out right next time. The question is spoken, never shown in a
window that would take the focus from your field: "Add a correction: Ann
becomes Anne? Say QUILL yes to add it, or QUILL no." Answer within 30 seconds.
Yes adds it to the Corrections list, which you can change in My Words and
Phrases (Alt+Shift+F10); No, silence or anything else adds nothing. Each pair
is offered once each time QUILL Transcribe runs, and only a word or a short
phrase of up to four words.

## Profiles: the kind of writing you are doing

A dictation profile changes dictation for one kind of writing, without you
changing several settings each time. There are seven:

| Profile | Fillers | Punctuation | Pause | Headings, bold and italic |
|---|---|---|---|---|
| Standard | As your settings say | As your settings say | As your settings say | Markdown marks |
| Email | Removed | Added | As your settings say | Formatted where the document holds formatting; elsewhere nothing, and you are told why |
| Document | As your settings say | As your settings say | As your settings say | Formatted, the same way |
| Markdown | As your settings say | As your settings say | As your settings say | Markdown marks, in any program |
| Chat | Removed | As your settings say | As your settings say | Plain text |
| Coding | Removed | Not added: you say every mark | Long | Markdown marks |
| Verbatim | Kept | As your settings say | As your settings say | Plain text |

Standard is where everybody starts, and is your Dictation Settings exactly as
they are.

### Choosing a profile

- **Dictation Profile** in the Dictation menu (Ctrl+Shift+F), or in the tray
  menu, lists the seven with a sentence about the one you are on, and has the
  **Lock the profile** check box (Alt+L). OK uses it from your next phrase.
- **By voice**, after the command word: "QUILL email mode", "QUILL markdown
  mode", "QUILL standard mode", and so on ("email profile" works too). You
  hear "Email profile." and the choice is kept.
- **More Dictation Settings** in Dictation Settings has the same choice
  (Alt+A) and lock (Alt+B).

**Lock Profile** (Dictation menu, Ctrl+Shift+L) stops a spoken profile name
from switching profiles: you hear "Lock Profile is on, so the profile stays
Email." You can still choose one from the menu. QUILL Transcribe never switches
profiles on its own, for example by which program you are in.

The profile in use shows in the window's Model and microphone field, the
tray's third line, the tray icon's name and Dictation Status.

### Headings, bold and italic in other programs

QUILL Transcribe never reads the other program's text, so:

- In **Markdown** and **Coding**, "heading two" at the start of a phrase types
  "## " before your words, and "QUILL bold that" retypes the phrase you just
  dictated with two asterisks either side, as one step that "QUILL scratch
  that" takes back. "QUILL italic that" uses one asterisk.
- In **Document** and **Email**, other programs cannot be formatted by
  keystrokes QUILL Transcribe can trust, so "heading two" starts a new line,
  writes your words and says "Headings work in QUILL documents or the
  Markdown profile." Bold and italic say the same about themselves.
- In **Chat** and **Verbatim**, "heading two" starts a new line with your words
  and nothing else, and bold and italic say "This profile writes plain text, so
  nothing was formatted."

**Example.** In an email, choose the Email profile, then say "um thanks for
the notes" and pause. "Thanks for the notes." is typed: the filler is gone and
the full stop added.

**Profiles and the Dictation style.** While a profile other than Standard is
on, its own choice about filler words wins over the **Dictation style** in
Dictation Settings: Verbatim keeps fillers even if the style is Clean, and
Email, Chat and Coding remove them even if the style is Verbatim. A profile
never changes **Fix it when I correct myself** or polishing. Standard leaves
your style exactly as it is.

The settings are stored as `windows_dictation_profile` and
`windows_dictation_profile_locked`, under the same names as QUILL's and QUILL
Lite's, in QUILL Transcribe's own copy of the dictation settings.

## Models

A speech model is the part that turns what you say into words. QUILL
Transcribe works the moment it is installed: the built-in **Moonshine** is
chosen for you, and it needs nothing downloaded and no internet. Everything
in this chapter is optional. Read it when you want fewer mistakes, faster
text, Spanish, or a speech company you already pay for.

### What you can choose from

| Choice | Where your speech goes | Punctuates by itself | Download | Listed in Choose Model |
|---|---|---|---|---|
| Moonshine, built in (the default) | Stays on this computer | Yes | None: about 124 MB, already installed | Yes |
| Whisper, built in | Stays on this computer | Yes | None: about 104 MB, already installed | Yes |
| Windows speech recognition | Stays on this computer | No: say "comma", "period" | None: part of Windows | Yes |
| A model you download | Stays on this computer | Yes | 141 MB to 1.6 GB, once | Yes, marked "not downloaded" until it is |
| OpenAI, with your own key | Sent to OpenAI | Yes | None | Only once an OpenAI key is saved |
| A speech provider, with your own account | Sent to that company | Yes | None | No: choose it in Dictation Settings |

- **Moonshine** is the quickest. In our tests with real recordings it took
  about a twentieth of a second of computing for each second you speak, used
  at most 584 MB of memory, and got 6.5 percent of words wrong on audiobooks
  no model was trained on. Your words arrive about a fifth of a second after
  you pause. It knows only English: with the dictation language set to
  Spanish, QUILL Transcribe uses the built-in multilingual Whisper instead,
  without you changing anything.
- **Whisper** is a little slower, used at most 521 MB, and got 8.3 percent of
  English words wrong. It knows English and Spanish, but in Spanish it got
  about one word in four wrong (30.5 and 27.0 percent), so on a computer with
  8 GB a downloaded model does much better in Spanish.
- **Windows speech recognition** is Windows' own recogniser. It needs nothing
  extra and works in any speech language installed in Windows, but it does
  not punctuate by itself, and it often mishears a voice it has not been
  trained on. Its row says "the languages Windows has" and has no tier.
- **Windows voice typing** (Windows+H) is in the Speech engine list in
  Dictation Settings, because QUILL and QUILL Lite can hand over to it. It is
  Windows' own feature, so QUILL Transcribe does not run it: with it chosen,
  dictation does not start, and you are told to press Windows+H instead.

Moonshine and Whisper come in the installer and the portable zip, with the
part that runs them, so nothing is fetched the first time you dictate.

### Choosing a model

Open **Choose Model** from the Model menu (Ctrl+M). The focus starts in the
**Models** list (Alt+M). Each row says, in this order:

- whether it runs **on this computer** or **sends your speech over the internet**;
- its tier: **Lightweight**, **Balanced** or **High accuracy** (Windows speech
  recognition and OpenAI have none, because they are not models on this
  computer);
- the languages it knows;
- "not downloaded", if it is not on this computer yet.

For example: "Moonshine (on this computer; Lightweight; English and Spanish)",
or "Whisper small (on this computer; High accuracy; English and Spanish; not
downloaded)". The built-in Moonshine row says English and Spanish because, in
Spanish, the multilingual Whisper does its listening.

**About this model** (Alt+A) says more about the row you are on: whether your
speech leaves the computer, whether it is ready, what its tier means, its
languages and size, who publishes it, its licence, and one line on what it is
good for. Press Enter, or **Use This Model**, to choose it. It stays your model
until you choose another. A model that is not downloaded is listed so you know
it exists; choosing it says it is not downloaded yet and points you to
**Model Library...** (Alt+L), which is also a button in this window.

You can also choose in the **Speech engine** list in **Dictation Settings**
(Ctrl+,). That list shows the built-in engines, the models you have
downloaded (not the ones you have not), OpenAI when a key is saved, and the
speech providers you have set up. Both windows change the same setting.

### What the tiers mean

The tier says how much work a model is for your computer, in the same words
everywhere in QuillVille:

- **Lightweight**: keeps up comfortably even on a modest computer. The
  built-in Moonshine and Whisper, Moonshine base, Whisper base.en, and the
  Parakeet models.
- **Balanced**: more work than the built-in engines; keeps up on a computer
  with four or more cores. Nemotron and Whisper base.
- **High accuracy**: the most work; needs a capable computer, or patience.
  Whisper small and large-v3-turbo. Despite the name, none of these that we tested on
  real recordings made fewer mistakes than Parakeet Unified.

The tiers follow how fast each model ran on real speech.

"Keeps up" means your words arrive soon after you pause. A model that does
not keep up still writes everything, only later: you hear the soft working
sound once a second while you wait (see What you hear).

### The models you can download

All of these run on the processor, so no graphics card is needed, and one
would not make them faster. All of them keep your speech on this computer.
"Fits a computer with" is the smallest amount of memory the model runs in
beside a screen reader.

"Words wrong" is the percentage of words each model got wrong on public-domain
audiobooks no model was trained on (see "How we chose: tested on real
speech"); lower is better, and a dash means it was not tested there.

| Model | Languages | Download | Tier | Fits a computer with | Words wrong |
|---|---|---|---|---|---|
| NVIDIA Parakeet Unified 0.6B | English | 663 MB | Lightweight | 8 GB | 3.2% |
| Parakeet Ultra 0.6B | English and Spanish | 671 MB | Lightweight | 8 GB | not tested yet |
| Moonshine base | English | 141 MB | Lightweight | 4 GB | 5.9% |
| Whisper base.en | English | 161 MB | Lightweight | 4 GB | 5.9% |
| NVIDIA Nemotron 3.5 ASR Streaming 0.6B | English and Spanish | 682 MB | Balanced | 8 GB | 5.3% |
| Whisper base | English and Spanish | 161 MB | Balanced | 8 GB | 7.4% |
| Whisper small | English and Spanish | 375 MB | High accuracy | 8 GB | 4.7% |
| Whisper large-v3-turbo | English and Spanish | 1.0 GB | High accuracy | 16 GB | - |

**Models that listen for names.** Four more Whisper models are grouped as
**Whisper with names** in the Model Library. Before each phrase they are told the
words in your My Words and Phrases, so they can spell names and unusual words
better. They transcribe recordings only, so they are never used for live
dictation, and they are slower than the other models.

| Model | Languages | Download | Suits a computer with |
|---|---|---|---|
| Whisper base with names | English and Spanish | 148 MB | Most computers |
| Whisper small with names | English and Spanish | 486 MB | 8 GB and four cores |
| Distil-Whisper large-v3 with names | English | 1.5 GB | 16 GB and four cores |
| Whisper large-v3-turbo with names | English and Spanish | 1.6 GB | 16 GB and four cores |

To use one, download it in the Model Library (Ctrl+L), then choose it under
**Speech model** in Transcribe a Recording.

A few differences worth knowing:

- **Parakeet Unified** made the fewest English mistakes of every model that
  keeps up on one processor thread, and is what QUILL Transcribe recommends
  for English on a computer with 8 GB of memory and four cores.
- **Parakeet Ultra** is the one for Spanish. It replaces Parakeet TDT v3,
  which was the most accurate model for Spanish in our tests (4.4 and 7.3
  percent of words wrong on the two Spanish sets); Ultra is v3 trained
  further, and makes fewer mistakes than v3 in each of its 25 languages on
  its maker's tests. We have not run it through our own test yet.
- **Nemotron** shows your words while you are still talking: on a braille
  display you see "Hearing:" and the words so far. The others write each
  phrase when you pause.
- **Parakeet** never invents words out of silence. Whisper models sometimes
  write a phantom "thank you" when you said nothing.
- **Moonshine base** hears a long phrase in pieces that overlap, and joins
  them.
- **Whisper large-v3-turbo** is very slow on most computers, and too slow
  for us to test on real speech. It is the one for languages the Parakeet
  models do not know.

Whisper medium, Whisper large-v3 and Parakeet TDT v3 are no longer offered
for download; see "Models no longer offered for download" below.

### Models removed in October 2026

Five English-only models were removed on 22 October 2026: Distil-Whisper
small.en, Whisper small.en, Distil-Whisper medium.en, Whisper medium.en and
Distil-Whisper large-v3. Whisper base.en and every Whisper model without
".en" in its name stay. In our tests with real recordings, NVIDIA Parakeet
Unified 0.6B got 3.2 percent of words wrong on the held-out audiobooks,
against 3.6 to 6.3 for these five. It also ran faster on one processor
thread, in the same or a smaller memory tier.

If one of them was your model:

- When you update, your model becomes Parakeet Unified if you have already
  downloaded it, and otherwise the built-in model. Nothing is downloaded.
- The next time dictation starts, you hear one sentence saying which model
  was removed and what dictation uses now. You hear it once across every
  QuillVille program, not once in each.
- Its downloaded files are not deleted. They stay in
  `%LOCALAPPDATA%\QuillVille\Dictation\models` (in a portable copy,
  `data\dictation\models` inside the portable folder), in a folder named
  `whisper-small.en-int8`, `whisper-distil-small.en-int8`,
  `whisper-medium.en-int8`, `whisper-distil-medium.en-int8` or
  `whisper-distil-large-v3-int8`. Delete that folder to free the space.
- To use Parakeet Unified instead, press **Ctrl+L** for the Model Library,
  move to NVIDIA Parakeet Unified 0.6B, press **Download...** (Alt+D), and
  then **Use for Dictation** (Alt+U). If it is already downloaded, choose it
  in Choose Model (Ctrl+M).

### Models no longer offered for download

**What changed (December 2026).** Three models are no longer offered as new
downloads: Whisper medium, Whisper large-v3 and NVIDIA Parakeet TDT 0.6B v3.
Parakeet Ultra 0.6B takes v3's place in the list.

- **If you already have one, nothing breaks.** It stays in your model list,
  stays your model if you chose it, and dictates and transcribes as before.
- **Nothing is deleted.** If you want the space back, press **Ctrl+L** for the Model Library, move to the model, and press **Remove** (Alt+R). Whisper
  medium frees 946 MB, Whisper large-v3 1.8 GB and Parakeet TDT v3 670 MB.
  Once removed, it leaves the list and cannot be downloaded again.

#### Why, in plain numbers

| Model | Download | An hour of recording, on a capable computer | Languages the model knows |
|---|---|---|---|
| Parakeet Unified 0.6B | 663 MB | about 8 minutes | English |
| Parakeet Ultra 0.6B | 671 MB | about 7 minutes | 25 European languages |
| Whisper large-v3-turbo | 1.0 GB | about 2 and a half hours | 99 |
| Whisper medium (no longer offered) | 946 MB | about 1 hour 45 minutes | 99 |
| Whisper large-v3 (no longer offered) | 1.8 GB | about 4 hours 40 minutes | 99 |

The times are QUILL's own estimates from the speed measured for each model on
a computer with four or more cores (large-v3's from its size, because it is
too slow to measure whole). A modest computer takes about two and a half
times as long.

- **Large-v3: turbo does the same job in half the time.** Whisper
  large-v3-turbo is OpenAI's own faster version of large-v3: the same model
  with a much smaller decoder, 4 layers instead of 32. OpenAI says it gives up
  only a little quality.
- **English: Parakeet Unified makes fewer mistakes than any Whisper.** It gets
  5.91 percent of words wrong, averaged over the Hugging Face Open ASR
  Leaderboard's English recordings (NVIDIA's model card), against about 7.4
  percent for large-v3 in a published comparison. It is also about twenty
  times quicker than turbo.
- **Spanish and 23 other European languages: Parakeet Ultra.** It makes fewer
  mistakes than Parakeet TDT v3 in every one of its 25 languages, 9.55
  percent on average on FLEURS against 11.62 (Moondream's model card), with
  the same design and size.
- **Medium: a middle step that no longer earns its place.** It is a little
  quicker than turbo, but in English Parakeet Unified gets 1.63 percent of
  words wrong on LibriSpeech test-clean (NVIDIA's model card) where medium
  gets 2.9 (OpenAI's Whisper paper), and Parakeet is about fifteen times
  quicker.
- **Every other language: Whisper large-v3-turbo stays.** It knows 99
  languages. Today the dictation and transcription language list offers
  English and Spanish.

#### What to choose instead

| If you used medium or large-v3 for | Choose |
|---|---|
| English | Parakeet Unified 0.6B |
| Spanish, or another European language | Parakeet Ultra 0.6B |
| Any other language | Whisper large-v3-turbo |
| A slow or older computer | With 8 GB of memory, Parakeet Unified (English) or Parakeet Ultra (Spanish): both are Lightweight. With 4 GB, Moonshine base or Whisper base.en (English), or the built-in Whisper (Spanish) |

To switch, press **Ctrl+L** for the Model Library, move to the model, press **Download...** (Alt+D), then **Use for Dictation** (Alt+U). If it is already downloaded, choose it in Choose Model (Ctrl+M).

#### What it means for privacy

Nothing changes. Every one of these models runs on your computer. After the
download it needs no account and no internet, and your voice and your
recordings stay on your computer.

### Which one should I choose?

Start from what matters most to you.

- **Privacy, and working offline.** Every built-in and downloaded model keeps
  your speech on this computer and works with no internet. Only OpenAI and
  the speech providers send it away.
- **Speed.** Moonshine. Nothing else answers as quickly, on any computer.
- **Fewer mistakes.** On a computer with 8 GB of memory and four cores,
  NVIDIA Parakeet Unified 0.6B: 3.2 percent of words wrong, against
  Moonshine's 6.5. With two cores, Parakeet Ultra is lighter and nearly as
  good.
- **Memory.** On a computer with 4 GB, or with little memory free, stay with
  the built-in Moonshine (English) or Whisper (Spanish), or the 4 GB rows
  above, because your screen reader needs its share too.
- **Spanish.** On a computer with 8 GB, Parakeet Ultra. On 4 GB, the
  built-in Whisper. Nemotron and the Whisper models without ".en" in their
  names know Spanish too.
- **No downloads, in any language Windows has.** Windows speech recognition,
  if you do not mind saying the punctuation aloud.

If you are not sure, keep Moonshine and read the recommendation.

### The recommendation

**Recommended for this computer** (Alt+C in Choose Model) is a read-only box.
It names the model that suits your computer and your dictation language, and
says why: whether it keeps up, about how soon your words appear after you
pause, its tier, and how big the download is, or that it is already
installed. Set Up QUILL Transcribe has the same line (Alt+P).

The **Model Library** has four controls for it:

- **What matters most** (Alt+W): **A balance of speed and accuracy** (where it
  starts), **The quickest response**, or **The fewest mistakes**.
- **Recommendation** (Alt+C): the advice for that choice.
- **Show Recommended Model** (Alt+S): moves to that model in the list, so you
  can read its details and download it.
- **Switch to Recommended Model** (Alt+H): makes that model your model and
  changes nothing else. The Model Library closes. It never downloads
  anything: if the model is not on this computer yet, you hear "... is not on
  this computer yet. Download it, then switch.", and you are taken to its row
  so you can press **Download...** (Alt+D). While a model is downloading, it
  asks you to wait for the download or press **Cancel Download** first. If you
  opened the Model Library from Dictation Settings, press **OK** there to keep
  the change; Dictation Settings says "Speech engine:" and the model's name,
  then "Press OK to keep it."

It is only advice. QUILL Transcribe never changes your model by itself, and
OpenAI and the speech providers are never recommended. The figures come from our tests with real recordings, on one
computer, and the advice says so; yours may differ.

What it recommends depends on memory as well as speed. A model must fit
beside your screen reader: up to 600 MB on a computer with 4 GB, and up to
1.6 GB on a computer with 8 GB. It must also fit in what
is free when you ask, less half a gigabyte kept back, so on a busy computer
it may name a lighter model than usual. As a guide, this is what it usually
suggests:

| Computer | A balance | The quickest response | The fewest mistakes |
|---|---|---|---|
| 4 GB of memory, 2 cores | Moonshine | Moonshine | Moonshine base |
| 8 GB of memory, 2 cores | Parakeet Ultra | Moonshine | Parakeet Unified |
| 8 GB of memory, 4 cores | Parakeet Unified | Moonshine | Parakeet Unified |
| 16 GB of memory, 8 cores | Parakeet Unified | Moonshine | Parakeet Unified |
| 4 GB, 2 cores, dictating in Spanish | Whisper | Whisper | Whisper |
| 8 GB, dictating in Spanish | Parakeet Ultra | Whisper | Parakeet Ultra |

On a slower computer, or one with little memory free, it names a lighter
model, down to the built-in Moonshine or Whisper.

### How we chose: tested on real speech

The advice and the tiers come from a test on 22 October 2026 with recordings
of real people, never a synthetic voice. The fairest set is public-domain
audiobooks published on LibriVox after every model was trained, so no model
can have learned them. Each model heard each recording one phrase at a time,
on one processor thread, as it does when you dictate. "Speed per thread" is
seconds of computing per second of speech; dictation's budget is 0.25, a
quarter of a core, leaving the rest for your screen reader.

English, percent of words wrong (lower is better):

| Model | Held-out audiobooks | FLEURS | Speed per thread | Peak memory | Decision |
|---|---|---|---|---|---|
| NVIDIA Parakeet Unified 0.6B | 3.2% | 6.3% | 0.21 | 1.2 GB | Recommended on 8 GB with four cores |
| NVIDIA Parakeet TDT 0.6B v3 | 3.8% | 9.0% | 0.11 | 1.1 GB | Replaced by Parakeet Ultra in December 2026 |
| NVIDIA Nemotron 3.5 Streaming 0.6B | 5.3% | 13.7% | 0.37 | 1.5 GB | Kept; streams words while you speak |
| Moonshine base | 5.9% | 15.1% | 0.05 | 378 MB | Kept; fixed for long phrases |
| Whisper base.en | 5.9% | 7.4% | 0.13 | 820 MB | Kept; light, good on varied voices |
| Moonshine tiny (built in) | 6.5% | 13.2% | 0.06 | 584 MB | Kept; the default, and the pick on 4 GB |
| Whisper tiny (built in) | 8.3% | 11.7% | 0.07 | 521 MB | Kept; built in |

The five English-only models removed after this test got 3.6 to 6.3 percent of
words wrong on the held-out audiobooks (see "Models removed in October 2026").

Parakeet Ultra, which replaced Parakeet TDT v3 in December 2026, has not been
through this test yet. Until it has, the recommendation uses v3's figures for
it and says so; its maker's own tests put it ahead of v3 in every language.

Spanish, percent of words wrong (lower is better):

| Model | FLEURS Spanish | Held-out Spanish audiobooks | Speed per thread | Peak memory | Decision |
|---|---|---|---|---|---|
| NVIDIA Parakeet TDT 0.6B v3 | 4.4% | 7.3% | 0.12 | 1.1 GB | Replaced by Parakeet Ultra in December 2026 |
| Whisper small | 6.0% | 7.8% | 0.57 | 1.4 GB | Kept; needs two threads |
| NVIDIA Nemotron 3.5 Streaming 0.6B | 6.4% | 8.0% | 0.50 | 1.5 GB | Kept |
| Whisper base | 12.6% | 16.1% | 0.18 | 821 MB | Kept; lighter |
| Whisper tiny (built in) | 30.5% | 27.0% | 0.10 | 521 MB | Kept; built in, the pick on 4 GB |

The test ran on one fast laptop, so the apps judge speed against the built-in
Moonshine's speed on your own computer, measured by a two-second check. What
it did not settle: how a real 4 GB computer behaves with NVDA or JAWS
running, which still needs a person to try.

### A worked example

Sam has a laptop with 8 GB of memory and four cores, and dictates emails in
English. Moonshine is quick, but Sam would like fewer mistakes.

1. Sam presses **Ctrl+L** for the Model Library.
2. In **What matters most** (Alt+W), Sam chooses **The fewest mistakes**.
   **Recommendation** (Alt+C) now names NVIDIA Parakeet Unified 0.6B, says it
   keeps up on this computer, and that it is a 663 MB download.
3. Sam presses **Show Recommended Model** (Alt+S), then **Download...**
   (Alt+D). A question names the size, the licence and where it will be
   saved. Sam answers Yes, and carries on working while it downloads.
4. When it has finished, Sam presses **Use for Dictation** (Alt+U), or
   **Switch to Recommended Model** (Alt+H). From the next phrase Parakeet Unified is the model, and the window's Model and
   microphone field says so.
5. A colleague's name still comes out wrong, so Sam adds it to **My Words and
   Phrases** (Alt+Shift+F10).

If Parakeet Unified turns out to be too slow while other programs are busy,
Sam presses **Ctrl+M**, moves to Moonshine, and presses Enter. A question
offers to delete Parakeet Unified to free its space; Sam presses Enter for
No, and Parakeet Unified stays downloaded for another day.

### The Model Library

**Model Library** (Ctrl+L, in the Model menu) is the same Speech Models window
QUILL and QUILL Lite open from Dictation Settings with **Better Accuracy:
Speech Models...** (Alt+B); that button is in QUILL Transcribe's Dictation
Settings too. It lists every model you can download. For the one you are on:

- **Details** (Alt+T) says what it is good for, its tier, its size, the
  accuracy its publisher reports, its licence and where it is saved. The
  publisher's figure comes from their own tests; the recommendation uses
  ours, on real recordings (see "How we chose: tested on real speech").
- **Download...** (Alt+D) asks first, naming the size, the licence and where
  it goes. Nothing is fetched until you answer Yes. On a metered connection it
  asks about that too. It checks the free space first, shows **Progress**
  (Alt+P), and carries on from where it stopped if the connection drops.
- **Cancel Download** (Alt+L) stops it.
- **Use for Dictation** (Alt+U) makes it your model.
- **Switch to Recommended Model** (Alt+H) makes the recommended model your
  model, when it is on this computer (see "The recommendation").
- **Remove** (Alt+R) deletes it from this computer. **Progress** then says how
  much space was freed, and focus goes back to the list.

**When you change model, you can free the old one's space.** After you choose
another model in Choose Model or the Model Library, and the one you were
using is a downloaded model still on this computer, a question titled
**Delete Old Speech Model** asks, for example: "Now using NVIDIA Parakeet
Unified 0.6B. Delete Whisper medium to free 946 MB?" It adds that QUILL,
QUILL Lite and QUILL Transcribe share its files, so any of them still set to
it will need it downloaded again. No is the default, so pressing Enter keeps
the files. Yes deletes them, and you hear the model's name, "deleted", and
the space freed. If it cannot be deleted, you are told that something may
still be using it ("Remove it in Speech Models later": Speech Models is the
Model Library's window). The question
is not asked while dictation is running (remove the old model later in the
Model Library), or when you move away from a built-in engine.

Every file comes from Hugging Face, is pinned to one exact version, and is
checked before it is used. A download that did not finish is never marked
ready. Models are saved in `%LOCALAPPDATA%\QuillVille\Dictation\models` (a
portable copy keeps them in its own `data\dictation\models` folder). That
folder is shared with QUILL and QUILL Lite, so you only
download a model once. In Safe Mode nothing downloads.

### When your model cannot run

If your chosen model is missing or will not load, QUILL Transcribe does not
quietly use another one. It says which model could not run and what to do,
for example "Whisper small is not on this computer yet. Download it in the
Model Library, choose another model, or use the built-in model this time."

To dictate anyway, choose **Use the Built-in Model This Time** in the Dictation
menu (Ctrl+B). It uses Moonshine for one session and says so. Your chosen model
stays your choice, and the next session tries it again.

### OpenAI

If you have an OpenAI account, QUILL Transcribe can send your speech to
OpenAI to be recognised. It is very accurate and punctuates, and it needs the
internet.

1. Save your OpenAI key. Open **Dictation Settings** (Ctrl+,), press
   **More Dictation Settings...**, and press **Add or Change OpenAI Key...**
   (Alt+K). A key you already saved in QUILL's **Use My Own AI Key** is used
   here too. The key is kept in Windows Credential Manager.
2. OpenAI now appears in Choose Model, as "OpenAI (sends your speech over the
   internet; many languages)", and in the Speech engine list. It is never
   chosen for you.
3. Choose it. The first time, QUILL Transcribe tells you exactly what is sent
   and where. **No is the default**, and with No nothing is sent.

Which OpenAI model listens is chosen in More Dictation Settings: one writes
your words as you speak, the other writes each phrase when you pause. OpenAI
bills your own account. QUILL's free AI never carries your speech. Safe Mode
refuses OpenAI. While OpenAI has your speech, the window's state line ends
"Speech goes to OpenAI."

### Speech providers: your own account

QUILL Transcribe can also use a speech company you already have an account
with. There are twelve: Microsoft Azure AI Speech, Google Cloud Speech-to-Text
(Chirp 3), Amazon Transcribe, Deepgram, AssemblyAI, Speechmatics, ElevenLabs
Scribe, Gladia, Rev.ai, Groq, Mistral Voxtral and IBM Watson Speech to Text.

To set one up:

1. Open **Dictation Settings** (Ctrl+,) and press **Speech
   Providers...** (Alt+V). The focus is in the **Providers** list.
2. Choose the company. **About this provider** says what it is and what it
   needs. Fill in its fields, such as the key, the region or the project:
   press F1 on a field to hear where to find it in your account.
3. Press **Test Connection** (Alt+T). It asks the company whether the account
   works, and never sends speech. **Last result** says what happened.
4. Press **Save** (Alt+S), then Close. **Remove** (Alt+M) deletes a
   provider's details.
5. Back in Dictation Settings, choose the company in the **Speech engine**
   list, where it is listed as, for example, "Deepgram (your own account;
   sends your speech to Deepgram)". You are told exactly what is sent and
   where. **No is the default**, and with No nothing is sent. Press OK.

What you should know:

- **Choose Model does not list the providers yet.** Choose them in Dictation
  Settings.
- **Keys** go straight to Windows Credential Manager, never into a settings
  file or a log. The region and other plain details are kept with your
  dictation settings when you press OK.
- **What is sent:** your speech while you dictate, and the words in My Words
  and Phrases as hints, where the company accepts them. Nothing is sent while
  you are silent.
- **Words while you speak:** Azure, Amazon, Deepgram, AssemblyAI,
  Speechmatics, ElevenLabs, Gladia, Rev.ai and IBM Watson show your words as
  you talk. Google, Groq and Mistral write each phrase when you pause.
- **When something goes wrong:** if the network drops, that phrase is lost,
  you hear one sentence, and dictation keeps listening. A refused key or an
  empty account stops dictation. QUILL Transcribe never moves to another
  model by itself; **Use the Built-in Model This Time** (Ctrl+B) is there if
  you need to keep going.
- **Cost:** the company bills you. QUILL Transcribe shows no prices.
- Providers are for dictation. Transcribe a Recording does not use them.
- They are new, and have not yet been tried against every company's real
  accounts. Safe Mode refuses them. While one has your speech, the state line
  ends "Speech goes to" and the company.

### Dictating in Spanish

Dictation understands English, or **Spanish (new; commands stay in English
for now)**. Change it in Dictation Settings, with **Switch Dictation
Language** (Ctrl+Shift+F11), or by saying "switch to Spanish" and "cambiar a
inglés".

- The built-in Moonshine and Whisper both use the built-in multilingual
  Whisper for Spanish, which gets about one word in four wrong. On a computer
  with 8 GB, Parakeet Ultra 0.6B is recommended instead: it replaces Parakeet
  TDT v3, which got 4.4 percent of words wrong. Nemotron and the Whisper models
  without ".en" know Spanish too.
- **A better Spanish model, said once.** If your computer can run Parakeet
  Ultra (in practice, 8 GB of memory and four cores) and your Spanish would
  otherwise go to the built-in Whisper, the first time you dictate in Spanish
  you hear one sentence saying so, for example: "For Spanish, Parakeet Ultra
  0.6B improves on a model that got about 6 percent of words wrong, against 29
  for the built-in model. It is a 671 MB download in the model list." Nothing is downloaded or
  changed. You hear it once, in whichever QuillVille program you dictate in
  first. A computer with 4 GB hears nothing.
- A downloaded model that knows only English does not start in Spanish: you
  are told, and can choose another model or language.
- Windows speech recognition needs Spanish installed in Windows.
- **Commands stay in English.** Say "QUILL scratch that", not a Spanish
  command. The wake phrase and stop phrase have Spanish forms: "Quill dicta"
  and "deja de dictar".
- Spanish punctuation words such as "coma" and "punto" work while automatic
  punctuation is off, or with Windows speech recognition.

### Limits

- Choose Model does not list the speech providers yet, nor Windows voice
  typing, which QUILL Transcribe does not run.
- The speed and accuracy figures come from tests with real recordings on one
  computer, so yours may differ. Whisper large-v3-turbo was too slow to test
  on real speech, Parakeet Ultra has not been tested yet, and a
  real 4 GB computer with a screen reader running has not yet been tried.
- A graphics card does not speed up any of these models.
- The recognition test's sentences are in English.

## Settings

### Microphone

**Choose Microphone** (Ctrl+Shift+M) lists your microphones. The Windows
default follows whatever Windows is set to. A named microphone stays chosen even
if the default changes.

**Too quiet, and it may not hear you at all.** If the microphone's level is set
very low, or you speak very softly or far from it, dictation can miss a whole
sentence, especially just after something louder. In our tests with very quiet
recordings it missed some entirely. Move closer, or raise the level in Windows'
sound settings.

### Dictation Settings

**Dictation Settings** (Ctrl+, opens it, as it opens settings in every
QuillVille app; Alt+Shift+F6, the key QUILL and QUILL Lite use, also works) is the same window QUILL and QUILL Lite use: language,
punctuation, filler words, the dictation style and fixing it when you correct
yourself (see Correcting yourself as you talk), how long a pause ends a phrase,
what you hear after each phrase, and your dictation word list. **Share dictation settings with every QuillVille program**
(Alt+Q, in More Dictation Settings) decides whether they are shared: when it
is checked, what you save here is used by QUILL and QUILL Lite
too, and what you save in any of them is used here within a second. See
Sharing dictation settings with the family, below. The wake
phrase and holding the key to talk work here too, both off until you turn them
on (see Holding the key to talk, and Starting with your voice).

**More Dictation Settings** in that window has **Tick while a phrase is being
worked on**, on by default in QUILL Transcribe (see What you hear). Its
**Commands** group has the **Command word** (Alt+C; QUILL unless you change it,
and empty for none, so only the Command Key gives commands), **Commands only
after the command word (strict mode)** (Alt+E; on in QUILL Transcribe), and
**Seconds command mode waits for a command** (Alt+D; 8, from 5 to 30). A
common word, or one of your own words in My Words and Phrases, cannot be the
command word, and you are told why.

### Sharing dictation settings with the family

When **Share dictation settings with every QuillVille program** is checked, QUILL,
QUILL Lite and QUILL Transcribe use one set of dictation settings.

- **What is shared:** the model and engine, the language, the microphone,
  automatic punctuation, the pause, filler words, the wake phrase, the command
  word, review first, the never-type list and the other dictation choices.
- **What stays QUILL Transcribe's own:** its keys and tray, the working tick
  and strict mode (both on here), what you hear after each phrase, and every
  permission to send your speech to a company.
- **When:** saving Dictation Settings with OK, or changing the language,
  shares at once. A change saved in QUILL or QUILL Lite is used here within a
  second, without a word from QUILL Transcribe: it is your own change.
- **To begin with:** checked for a new install; unchecked if you had already
  changed your dictation settings, so nothing you chose is replaced. Check it
  when you want to join in.
- **Nothing is lost:** the first time QUILL Transcribe takes settings from the
  family, its own are saved as `before-sharing-transcribe.json` in
  `%LOCALAPPDATA%\QuillVille\Dictation`. If two programs save at once, the
  last one saved wins. If the shared copy cannot be saved, you hear "Saved
  here, but the other QuillVille programs will not see this change", and why.

For example: in QUILL, choose a different model in Dictation Settings and
press OK. The next phrase you dictate into Outlook with QUILL Transcribe uses
that model.

### Your words, the language, and your last phrases

- **Recent Phrases** (Shift+F11, in the Dictation menu) lists the last 20
  phrases you dictated, newest first, in the same window as QUILL and QUILL
  Lite. **Insert Again** types the phrase into the program you go back to:
  QUILL Transcribe says "Switch to the field you want. The phrase is typed
  there.", and types it, with the same checks as dictation, as soon as you are
  back in another program. **Copy** puts it on the clipboard and says "Copied"
  and the phrase. This run's phrases are kept in memory only. After them come
  the words kept from before: "Not written" (held while paused, or typing that
  stopped), "Review not finished", and, with **Keep a dictation history** on,
  "Earlier" phrases. Insert Again types one and then deletes it from the
  computer; **Discard** (Alt+D) deletes it unwritten; **Clear History**
  (Alt+H) deletes the history after asking, with No as the answer unless you
  choose Yes.
  When a correction changed a phrase, the words it replaced are in the list
  too, marked "(before correction)"; Insert Again and Copy leave the label out.
- **Keep a dictation history** (Alt+Y in More Dictation Settings) is Off unless
  you choose One day, Seven days or Thirty days. Only the text is kept, never
  the sound, sealed for your Windows account. Turning it off deletes it.
- **My Words and Phrases** (Alt+Shift+F10, in the Dictation menu) is the same
  window as in QUILL and QUILL Lite, over the same word list as QUILL, so a
  word you teach one is known to the other. The list lives in
  `%LOCALAPPDATA%\QuillVille\Dictation`; the first time it is needed after
  the update it is copied there from QUILL's data folder, and the old file is
  left as it was, as a backup. QUILL Lite shares it once you
  check **Use the shared word list** in its own My Words and Phrases window.
  **Export...** saves the list to a Markdown or CSV (comma-separated values) file, and **Import...**
  adds the new entries from one after showing you what it will add; nothing
  you have is replaced. You hear the counts, such as "Imported 12 words, 3
  already there."
- **Switch Dictation Language** (Ctrl+Shift+F11, in the Dictation menu) changes
  between English and Spanish and keeps the choice for next time. You hear
  "Español." or "English." If dictation is on, the next phrase is heard in the
  new language. Saying "switch to Spanish" or "switch to English" does the same.

### The same keys as QUILL and QUILL Lite

Where QUILL Transcribe has the same dictation command as the editors, it has the
same key: Ctrl+F11 starts and stops, Alt+Shift+F6 also opens Dictation Settings
(whose menu row shows Ctrl+,, the family's settings key),
Alt+Shift+F10 opens My Words and Phrases, Ctrl+Shift+F11 switches the language,
Shift+F11 opens Recent Phrases, Shift+F4 is Review
Dictation, Alt+F9 is Dictation Status, Shift+F5 transcribes a recording, and
Ctrl+Shift+PageUp opens Progress. The keys
from version 1.0 (Ctrl+D, Ctrl+, and Ctrl+O) still work. These work in the
QUILL Transcribe window; from other programs, use your start and stop key.

Three of the editors' dictation commands are not in QUILL Transcribe, because
they work on a document and QUILL Transcribe has none: Live Transcript,
Dictation Context and Tidy Dictated Text.

If you choose **Dictate in Other Programs** in QUILL or QUILL Lite while QUILL
Transcribe is running, your editor's dictation settings are handed to QUILL
Transcribe.

### Keys

There are six keys you can choose, all in the File menu. Only the start and
stop key has one to begin with; the others are not set, and nothing is taken
from other programs, until you choose them:

- **Start and Stop Key** (Ctrl+Alt+Shift+D) - chooses the key that starts and
  stops dictation from any program: Alt+Shift+Backslash unless you change it.
  Type the key, or press **Record Key** and press it.
- **Command Key** (Ctrl+Alt+Shift+K) - chooses the key that makes the next
  thing you say a command, from any program (see "The command word").
- **Show and Hide Key** (Ctrl+Alt+Shift+H) - shows and hides the QUILL
  Transcribe window from any program.
- **Dictation Status Key** (Ctrl+Alt+Shift+A) - says Dictation Status's one
  sentence from any program.
- **Resume Key** (Ctrl+Alt+Shift+U) - when dictation is paused, types the held
  words into the field you started in and carries on.
- **Discard Held Words Key** (Ctrl+Alt+Shift+Y) - when dictation is paused,
  throws the held words away.

Type the key, or leave the box empty for none. If the family already uses the
key, you are told which app uses it. If another program has already taken it,
Windows says so, but Windows does not say which program, so neither can QUILL
Transcribe.

### Options

- **Start QUILL Transcribe with Windows** (Ctrl+Alt+W) - opens it in the tray when you sign in.
- **Start minimized to the tray** (Ctrl+Alt+M) - QUILL Transcribe opens in the tray whenever you start it.
- **Start minimized when Windows starts** (Ctrl+Alt+L) - opens it in the tray only when Windows starts it for you. It is unavailable in a portable copy.
- **Close button keeps QUILL Transcribe running** (Ctrl+Alt+C) - on by default.
- **Insert Abbreviations and Clips by Voice** (Alt+O, then V) - on by default.
  "QUILL insert abbreviation" and "QUILL insert clip" while dictating; see
  "Inserting your abbreviations and clips".

Open **Options** with **Alt+O**. Press **N** for **Notify When a Transcription
or Model Download Finishes** or **D** for **Show Windows Notifications for
Transcriptions and Downloads**. Both start checked. Turn off the first to hear
successes instead of seeing pop-ups. Turn off the second for speech even when
a job fails. The notice stays in Notifications.

## Transcribing a recording

**Transcribe a Recording** (Shift+F5 in the window, as in QUILL and QUILL Lite;
Ctrl+O still works) turns an audio or video file
into text with the same models, using the same window as QUILL. Choose the file
and the model; it is transcribed in the background while you carry on.

Check the language with **Alt+L** and the speech model with **Alt+M**.
When a compatible local model is ready, it is selected for you.

Press **Alt+D** for **Get More Models**, even if a local model is
already available. Browse with the arrow keys. **Details** (**Alt+T**)
shows size, source, licence and folder. The suggestion is a missing saved
model or the smallest download for your language. No audio is sent.

- **Download** (**Alt+D** in Speech Models) keeps your current selection.
  Use **Alt+M** back in the recording window to choose the new model.
  **Use for Recording** (**Alt+U** in Speech Models) selects an installed
  model without starting.
- For one file, set your options first. **Download and Transcribe**
  (**Alt+B**) starts that job once the model is ready and verified.
- **Alt+L** cancels the download. On failure, choose **Retry Download**
  or **Use Another Model**. Your recording and options stay selected.
  A missing voice detector or runtime needs a repair or a fresh portable
  copy.

For cloud transcription, **Alt+V** opens setup where available. Sign in
with the provider to get an API key. Microsoft Azure also needs a Speech
region or endpoint. Save or press **Escape** to return. Choose a service
model with **Alt+M**. Setup alone sends no recording. Before each upload,
check the provider and estimated cost in US dollars at list price.
Actual charges may differ. An unknown duration or rate means there is no
estimate and you may still be charged. Choose **No** to decline. Safe
Mode blocks downloads and cloud use.

Before a long recording, **Try the First Minute** (Alt+I) transcribes only its
first minute with the model, language and options you chose, and shows the words
and a measured estimate for the whole recording in **About this model and this
recording**. Nothing is queued or saved. The preview works only with a model
on this computer. If you selected a cloud model, press **Alt+M** and choose
a local one first. No preview audio is sent.

For a recording in Spanish, check **Translate into English** (Alt+E) and the
transcript is written in English instead. It needs a model that translates: the
built-in Whisper, or a multilingual Whisper you downloaded (not the ones marked
English). With any other model, or for an English recording, the box is
unavailable.

#### Choose the sections, voices and times to show

Open a result to read it in **Review Transcript**. **Save As** starts with
Word. To change the first format offered for this job, choose it before
starting the recording. You can still change it when you save.

Press **Alt+U** in **Transcribe a Recording** to open **Output and
Sections**. Press **Tab** to move, use arrow keys in lists and **Space** on
a checkbox. Press **F1** for help. **Enter** keeps the choices for the
recordings in this job. **Escape** goes back without changing them.

- **Output format** (**Alt+F**) chooses what to offer first when you save.
  Word, Markdown, plain text and HTML are for reading. WebVTT, SubRip
  and JSON need a timed transcript. Captions keep their timing even if you
  hide the times in the reader. Each app remembers its last format.
- **Sections** (**Alt+S**) starts at **Use existing chapters**. If the
  recording has no chapters, this leaves the text together. For a long
  meeting, choose **Find chapters from the words and pauses** to use
  Cast's chapter finder on this computer. Check its guesses by reading a
  little on either side of each heading. Choose **No sections** to omit
  headings.
- **Show speakers** (**Alt+H**) changes the display. To tell voices
  apart in the first place, go back to the recording window and use
  **Find speakers** (**Alt+F**) and **How many speakers** (**Alt+H**).
- **Timestamps** (**Alt+T**) starts with section headings. Choose none,
  section headings, each turn, each paragraph, or every few minutes.
  For the last choice press **Alt+M** and enter 1 to 1,440 minutes.
  The reader remembers your display choices. **Add timestamps** on the
  first screen is a separate switch for the private text copy.

#### Finding who is speaking

Press **Shift+F5** to open **Transcribe a Recording**. Choose a recording
and check **Find speakers** with **Alt+F**. If the model is installed, Find speakers starts checked in QUILL Transcribe.
Clear it to switch it off. The app remembers your choice.

1. If no speaker model is on this computer, you can open **Speech Models**
   on the **Speaker finding (Nemotron)** row. Choose **No** to carry on
   without labels.
   Nothing downloads when you open either window.
2. To get the models, choose **Download...**, check the source, size,
   licence and folder, and confirm. Keep **Speech Models** open until the
   download finishes. A metered connection needs a separate confirmation.
   Safe Mode blocks downloads. Close Speech Models to return to the recording.
3. Press **Alt+H** for **How many speakers**. Use the arrow keys to choose
   **Not sure** or a number from **2** to **8**. If you know the count, give
   it. Speaker finding never finds more voices than the number you give.
   The count applies to the selected recordings. It survives a queue
   restart and resets to **Not sure** when you open a new dialog.
4. Press **F1** on either control for help. Choose **Transcribe**.
   **Progress** shows **Finding speakers** first, then **Transcribing**.
   Press **Ctrl+Shift+PageUp** to check the job. Stop can take time to finish
   while the local engine is busy. A stopped job saves no transcript.

The first person to speak is Speaker 1. A new voice starts a new paragraph,
even in the middle of a sentence: the speaker model works out who is talking
before the words are written, so each piece is written already knowing who
said it.
A speaker who continues into a second paragraph keeps the same label without
having it repeated. If you asked for timestamps, the time comes first.

    [00:00:00] Speaker 1: Welcome to the show.
    [00:00:05] Speaker 2: Thanks for having me.

If only one voice is detected, the text has no labels. If the model is
missing or the speaker step fails, you still get the words. The completion
notice explains what happened. For a failed model download, select it in
Progress and choose **Retry**. On a metered connection, go back to **Speech
Models** to confirm first.

**Check the labels before sharing.** QUILL's December tests used short turns
from ten readers. With the Nemotron model, about 94 percent of turns went to
the right speaker with two voices, and about 93 percent with three or four.
On an 80-minute podcast with two hosts it found two speakers. Overlapping or
similar voices and background noise can make results worse. On the test
computer it took about 3 minutes per hour of recording. Slower computers can
take longer.

**A copy from a test build.** If a test build downloaded the earlier speaker
finding models, **Speech Models** lists them as **Earlier speaker finding
models**, marked not used. Find speakers never uses them. Select the row and
choose **Remove** to free about 42 MB.

**What stays on your computer.** Speaker finding runs locally. If you
separately choose cloud transcription and approve it, the transcription
service receives audio. No recording is sent to download the local model,
about 121 MB from Hugging Face: NVIDIA's
[Nemotron-3-Diarization](https://huggingface.co/nvidia/Nemotron-3-Diarization)
in onnx-community's ONNX conversion, under the
[OpenMDW-1.1 licence](https://openmdw.ai/license/1-1/), which QUILL saves
beside the model. Where the program does not already have onnxruntime, the
library that runs it, about 17 MB more comes from PyPI (pypi.org) with the
same download, under the MIT licence; the confirmation says so before
anything downloads.
Remove it in **Dictation Settings**, **Speech Models**.
The apps sharing this models folder will all lose access to it.
Removing a model leaves saved transcripts intact.

#### Reviewing a finished recording

When it finishes, you hear how long the recording was and how many words came
out. Open **Notifications** (Ctrl+Shift+N) and press Enter on the transcript to
review it. If you stop it, you hear "Stopped transcribing meeting.mp3. No
transcript was kept; transcribe it again to start over." The **Review
Transcript** window shows it read-only, with:

- **Type into a Field** - types the transcript, or only the part you
  selected, into another program. QUILL Transcribe says "Switch to the field
  you want. The phrase is typed there.", and types it once you are there, with
  the same checks as dictation;
- **Copy All** - puts the whole transcript on the clipboard;
- **Save As** offers Word initially, then your last format. Choose a folder. You hear the file
  and its folder, for example "Saved meeting.txt in Documents.", and the same
  sentence stays in **Activity** (Shift+F9), where **Open Folder** shows you
  the file. **Repeat Last Result** (F9) says it again;
- **Open in QUILL** - opens it in QUILL to edit, or in QUILL Lite when QUILL
  is not installed. You hear "Opening the transcript in QUILL." With neither
  editor installed, Transcribe says so, and Save As keeps a copy.

**Progress** is the family's window for every long job in the background:
recordings being transcribed and speech models downloading. It opens by itself
when a transcription starts, with the new job selected (turn that off with
**Show this window when work starts** at its foot). Press
**Ctrl+Shift+PageUp**, or choose **File > Progress...**, to bring it back. It
lists running work first, then what waits in the order it will run, then the
last fifty finished jobs, each with its kind, state, percent, time taken, time
left and engine; **Details** tells the rest, including why a job failed and what
to try. **Stop**, **Retry**, **Move Up** and **Move Down** (which change the
order the queue runs in), **Open Result**, **Open Folder**, **Copy Details** and
**Forget** work on the selected job; forgetting a row never deletes its saved
transcript. Choose **Pause** (Alt+P) to hold a job at its next safe break.
The row changes from **Pausing** to **Paused**. **Resume** (Alt+E) carries
on from that point. Stop and Retry start the recording over. **Settings**
(Alt+T) opens Dictation Settings. **Minimize to Status Bar** (Alt+M) or Escape
hides Progress and returns you to your work. F1 explains the focused control.

While anything runs, the **Background work** field, after What happens next,
says it in one line: "Transcribing meeting, 42%, 6 minutes left." It is a
field of its own, so it never changes under you while you read the other one,
and it waits while you are in it. Press **F6** to reach the field. **Enter**
or the **Progress...** button opens the selected job. F6 again goes back to
Start. When the queue is idle, the field hides and F6 says so. **Say Progress**
(**Ctrl+Shift+PageDown**, Help menu) speaks it in full words without opening
anything. Closing
QUILL Transcribe requeues the current local job for the next app start; QUILL
can take it over from the same shared QUILL data folder. Only one app runs a
recording at a time. The queue stores recording paths and choices, never
transcript text, document content or an API key, and Safe Mode leaves cloud
work queued.

Nothing is typed, copied or saved unless you choose it.

### When your transcript or download is ready

While you work in the app, you hear the result once and can read it on a
braille display. In another program, you get a Windows notification. If
Windows cannot show it, the app speaks instead. Quiet Hours can hold a
background success for later. Failures always get through.

For example, you might hear “Transcript ready, Episode 212, 58 minutes, 3
speakers.” A missing count is left out. The speaker count appears only when at
least two speakers were found. The app that did the work reports the result.
Other apps can read the same history without announcing it again.

Open **File > Notifications** (**Ctrl+Shift+N**). A completed transcript opens
in **Review Transcript**. Read it privately, then choose Copy, Save As, or
Open in QUILL. Opening the notice alone makes no extra file. **Open in QUILL**
creates a separate editable copy.

Choose the notification or press Enter on its entry in **Notifications**. A
failed transcription or a model download opens **Progress** on that attempt.
Read **Details** and choose **Retry** if offered. If a dialog is in front,
finish or close it first. Press **Ctrl+Shift+PageUp** to return to Progress at
any time.

Press **Shift+F9** for **Activity**. Recent speech model downloads are still
there after you restart. **Clear List** clears the session. To remove a saved
download record, select it in **Progress** and choose **Forget**. This keeps
the installed files.

Your sound pack may add a short completion tone. The words are still
available. See **Options** above for the two notification settings.

### Read a transcript by speaker, section or time

Open a completed notice for **Review Transcript**. **Type into a Field**
uses your selection if you made one. **Copy All** takes every turn.
**Save As** starts on Word and remembers the format you choose.

To read a file you already have, choose **File > Read Transcript...**
(**Alt+F, S**). Choose a WebVTT, SubRip, JSON or UTF-8 text file.
The reader opens locally without queuing a new transcription.

In **Progress** (**Ctrl+Shift+PageUp**), select a finished recording.
Press **Alt+A** for **Read Transcript**. Opening the reader leaves your
current document alone. **Open Result** still opens the result in its
usual place.

**If a saved transcript will not open.** You hear the problem once.
Choose **Open Folder** in Progress and keep the original. If another
program changed the file, open it in that program and save a separate
copy as UTF-8 text. Choose **Read Transcript...** from the menu to open
that copy. Use a file of at most 32 MB with at least one line of text.
If the file is empty or missing, use a backup. These steps send no audio.

In the read-only transcript, **Alt+N** opens **Navigate**. Press **D**
to explore the reader keys without running them. Try **S**, then press
**Escape** to stop describing keys. In a document or a text entry box,
these letters still type normally. Press **F1** for help on a control.

Try following one guest. Find a phrase with **Ctrl+F**, then press **W**
to hear the speaker, time, section and turn when available. Press **Alt+S**
to move to that person's next turn. Press **F** to read only that person's
turns. Press **F** again or **Escape** to show everyone. Your place stays
on the words you were reading. A section list needs chapter headings. A
plain text transcript has no audio times.

| Reader key | What happens |
|---|---|
| Down | Moves to the next line: the next turn, or the next paragraph of a long one. |
| Up | Moves to the line above. |
| S | Moves to the next time somebody else starts speaking, skipping the rest of this speaker's paragraphs. |
| Shift+S | Moves back to where the previous speaker started. |
| Alt+S | Moves to the next turn by the person speaking on this line. |
| Alt+Shift+S | Moves to the previous turn by the person speaking on this line. |
| H | Moves to the next section heading, which says when the section starts. |
| Shift+H | Moves to the heading of the section you are in, or the one before it. |
| Ctrl+Shift+H | Lists every section with its time. Enter goes to the one you choose. |
| Ctrl+Shift+F | Lists each speaker in the order first heard, with how long they talk, their share of the talking and their number of turns. Enter goes to their next turn. |
| Ctrl+G | Goes to a time you type: minutes ("10"), minutes and seconds ("10:00"), or hours, minutes and seconds ("1:02:30"). |
| Ctrl+. | Moves to the line being played now. Playback never moves your place by itself. |
| Enter | Plays from the line you are on, when this transcript's recording is playing. |
| W | Says who is speaking, the section, the time, which turn this is and how long the turn runs. |
| Ctrl+F | Finds words in the transcript and says when they were said and by whom. |
| F3 | Finds the same words again, further on. |
| Shift+F3 | Finds the same words again, further back. |
| Ctrl+Shift+L | Lists every web address in the transcript, to open or copy. |
| F2 | Names the speaker on this line everywhere in the transcript, and keeps the name for next time. A name another speaker has offers to merge the two. |
| V | Show or hide speaker names without moving off the current words. |
| T | Choose none, section headings, each turn, each paragraph or a regular interval. |
| Shift+T | Hide times or restore the last visible timestamp setting. |
| F | Shows only the turns of the speaker on this line. F again, or Escape, shows everyone. |
| D | Describe a reader key without running it. D or Escape exits. |
| Ctrl+Shift+N | Starts every paragraph with the speaker's name, not only the first one of each turn. Off unless you turn it on; kept for every transcript. |

**Who talked, and for how long.** Press **Ctrl+Shift+F** for the Speakers
List. Each row says a speaker's name, how long they talk, their share of the
talking, their number of turns and when they were first heard, in the order
people first speak. For example: "Mike, 41 minutes, 52 percent, 63 turns,
first heard at 24 seconds." Press **Enter** to go to that person's next turn
after where you are reading. After their last turn it goes back to their
first, and says so. If **F** is showing only someone else, the list shows
everyone again so you can see the turn. **W** now also says how long the turn
you are on runs, such as "2 minutes 10 seconds long". A transcript without
times lists turns only.

**Names and times**

Press **V** to show or hide speakers. Press **T** to choose no timestamps,
section headings only, each speaker turn, each paragraph, or every 1 to
1,440 minutes. **Shift+T** hides times or restores the last visible choice.
Names and times are independent. Hiding either keeps the data. You can
still jump to a turn or a time and ask where you are. These choices carry
over to the next transcript in the family of apps.

On a speaker's line press **F2**. Enter the name once to change it throughout
this transcript. Clear the name to restore its number. A name already in
use offers to merge the two voices. **No** is selected. Check carefully
before choosing **Yes** because the merge has no Undo command. If there
are no speaker labels to begin with, a rename cannot add them.

**Save a copy**

Press **Alt+A** for **Save As**. Choose Word, Markdown, plain text or HTML.
For a timed source, WebVTT, SubRip and podcast JSON are available too.
You can choose names and times for just this file. Captions always keep
times. Export always includes all turns, even during a speaker filter.
The original recording and transcript stay as they were unless you
deliberately replace a file.

Local name edits go into a companion file ending in
.quill-transcript.json beside the original. For an online episode or video
the edited copy stays in the local transcript-edits folder. A changed
source can make previous edits inapplicable. Keep the companion file
private, just as you would the original transcript.

### Cloud transcription with Google Gemini, OpenAI or Microsoft Azure

Press **Shift+F5** for **Transcribe a Recording**. The suggested model
runs on your computer at no charge. Choose a local model for private
material. A cloud model sends audio to a company and may cost money.

| Service and model | Approximate US price per hour of audio | Speaker labels | Recording limit |
|---|---|---|---|
| Google Gemini Transcribe 1 | 20 cents on a paid account | Up to 8 per request | Up to 8 hours and 2 GB |
| OpenAI gpt-transcribe | 27 cents | Available through local Find speakers | Speech goes in pieces of about one minute |
| Microsoft Azure Fast Transcription | 36 cents | Optional | Less than 2 hours and less than 250 MB |
| Microsoft MAI-Transcribe-2 | 54 cents | Optional for shorter recordings | Less than 2 hours and less than 250 MB |

Estimates use December 2026 list prices. Check your account for current
prices, availability, taxes and limits. Google bills for both audio and
returned text. The amount depends on how much people say. Its free tier
lists 300 requests a day per project. A single recording can take many
requests.

**Connect a service**

1. Open **AI > Accounts and Usage > Set Up Cloud Transcription**.
   You can also press **Alt+V** in Transcribe a Recording, or choose
   **Settings** in Progress and then **Set Up Cloud Transcription**.
2. Press **Alt+S** for Service and use the arrow keys. Read **About this
   service** with **Alt+A** and **Privacy** with **Alt+P**. Press **F1**
   for help where you are. **Alt+G** opens the company's key page.
3. Press **Alt+K** and paste with **Ctrl+V**, or choose **Paste Key**
   with **Alt+Y**. The key stays hidden. Clear your clipboard afterwards.
   Leave Key empty to use a saved key. Never paste a key into Ask.
4. For Azure, press **Alt+R**. Enter the Speech resource region such as
   eastus, or its HTTPS endpoint, from **Keys and Endpoint** in the Azure
   portal. Paste Key 1 in **Key**, never in the region box.
5. **Alt+T** tests the connection. Choose Yes to send three seconds of
   generated silence. This may use credit. Test uses neither your file
   nor the microphone. It does not save your key or approve a recording.
   If the control you are using becomes unavailable, focus moves to
   **About this service** before the test starts. You hear the result
   and can read it again with **Alt+A**.
6. Press **Alt+V** to save. Press **Escape** to close. If you came from
   Transcribe a Recording, focus returns to Speech model. Give the list
   a moment to refresh. Pick the service yourself.

Gemini shares the key from **Choose Your AI**. OpenAI shares the key from
**Use My Own AI Key**. When OpenAI is enabled, opening the model list
checks which models your key can use. No audio goes with that check.
Keys use Windows Credential Manager or the portable copy's encrypted store.
**Remove** (**Alt+M**) asks first. If you confirm, focus returns to
**Service**. Azure forgets the key and region.
For Gemini or OpenAI this turns off recordings only. To forget a shared
key, remove it in the AI account settings. Save turns recordings back on.

**Choose who hears each recording**

Check the price estimate in About this model and this recording. Choose
**Transcribe** and review the file name, company, model and privacy notice.
Only send a file you have the right to share, with the speakers' agreement.
The default is **No** for each file. You can decline one and approve the
next. If you have vocabulary in **My Words and Phrases**, up to 1,000
entries can go to Gemini, 200 to MAI or 100 to OpenAI. Azure Fast gets
no vocabulary. Choose a local model if those terms are private.

- Google may use free-tier recordings and transcripts to improve products.
  People at Google may read them. Keep sensitive, confidential and personal
  content off that tier. Use a paid account in the EEA, UK and Switzerland.
  With billing enabled, Google can retain data for abuse checks.
- OpenAI may keep data for abuse checks for up to 30 days by default. It
  does not train on API content by default.
- Microsoft processes the file at your Azure Speech resource. Check the
  selected region and your organization's terms.

Interrupted jobs may resume after restart. Changed files, settings or
privacy terms can require new permission. **Retry** in Progress asks
again and may incur another charge. **Safe Mode** blocks cloud setup
and cloud transcription.

**Find speakers** (**Alt+F**) asks Microsoft or Google for labels. They
choose the number of speakers. Use Azure Fast for longer conversations.
Gemini gets pieces of up to 14 minutes with overlaps. Check the labels
where pieces join. With OpenAI, Find speakers uses the local speaker
models after transcription. A single generic speaker label stays out
of the plain text.

**Which AI Am I Using** names the active transcription engine or the one
used for the last completed recording. In **Ask**, try "How do I get
speaker labels from Microsoft?" QUILL recognizes this question locally
and offers to open Azure setup. You choose whether to open it.

**Messages you might hear:**

- **"... did not accept the saved key"** or **"Microsoft Azure did not accept
  the key, or the Speech resource has used up its allowance"**: check the key,
  and for Azure the region and the resource's pricing tier.
- **"OpenAI says the account is out of credit or sending too fast"**, or
  **"Google Gemini says this key has reached its rate limit or its daily
  quota"**: wait, or check your account's plan and credit.
- **"This recording is too large for ..."**: each service's own limit, above.
  Split the recording, or choose a model on this computer.
- **"... could not be reached. Check the internet connection"**: no
  connection, or the company is not answering.
- **"Microsoft Azure is limiting requests"**: wait a minute and try again.

## If you used Dictate Anywhere in Quill Inkwell

Quill Inkwell no longer dictates: it expands your abbreviations, and dictating
into other programs is QUILL Transcribe's job. If you used Dictate Anywhere in
an earlier test build of Quill Inkwell, QUILL Transcribe brings its settings
and key over once, the first time it starts, so you carry on with the key you
already know.

## Dictate Here from Quill Cast and Quill Radio

Quill Cast and Quill Radio have no speech engine of their own. Their **Edit >
Dictate Here** (Ctrl+F11) asks QUILL Transcribe to dictate into the field you
are in, such as Cast's Add Podcast box or Radio's Search Stations box.

- If QUILL Transcribe is running, it starts dictating there, just as if you had
  pressed your start and stop key, and you hear its usual "Dictation on".
- If it is not running, it starts in the tray and begins dictating when it is
  ready; Cast or Radio says "Starting QUILL Transcribe. Dictation starts here
  when it is ready." The first time, when QUILL Transcribe opens its window to
  set up, it does not start dictating; finish setting up, go back to the field
  and press Ctrl+F11 again.
- If you move away from the box before QUILL Transcribe is ready -- to
  another box or another program -- dictation does not start anywhere else.
  You hear "Dictation did not start, because you moved away from the box you
  pressed Dictate Here in; go back to that box and press Dictate Here again."
  The box is known by its program, its window and the box itself, never by
  what it says.

Your words, commands and never-type list all work as usual, because it is
QUILL Transcribe doing the dictating. Stop with your start and stop key, or say
"stop dictation".

For example, in Quill
Radio press Ctrl+F to search for stations, press Ctrl+F11 in the station name
box, say "jazz", pause, and press Enter.

## The other QuillVille apps

QUILL Transcribe is one of the QuillVille family of free apps. Each app is
opened on its own, from the Start menu or its desktop shortcut; QUILL
Transcribe has no menu that opens the others, and they have none that opens
it. What the apps still do together is hand a job across: Dictate Here in Quill
Cast and Quill Radio passes the dictating to QUILL Transcribe.

## One microphone: QUILL, QUILL Lite and QUILL Transcribe

Only one program listens at a time, so the same words are never written twice.
The microphone belongs to whichever of QUILL, QUILL Lite and QUILL Transcribe
started dictating first, for as long as it is dictating. QUILL
Transcribe waiting in the tray does not hold it, unless the wake phrase is on:
then it holds the microphone while it listens for the wake phrase, and lets go
whenever QUILL or QUILL Lite comes to the front.

- If QUILL or QUILL Lite is dictating when you press your start and stop key,
  QUILL Transcribe does not start, and says who is and the key that stops it,
  for example "QUILL Lite is dictating. Press Ctrl+F11 in QUILL Lite to stop
  it, then try again." QUILL's Locked Dictation (Ctrl+F9) counts too.
- If QUILL Transcribe is listening when you press Ctrl+F11 in QUILL or QUILL
  Lite, the editor does not start a second microphone. It names your start and
  stop key: "QUILL Transcribe is listening. Press Alt+Shift+Backslash to stop
  it, then try again." With no key chosen, it says "Stop it from its tray icon"
  instead.

The microphone is let go when dictation stops, when it stops because something
went wrong, when the window closes, and when the program exits for any reason.

## Where QUILL Transcribe's own sounds play

QUILL Transcribe makes short sounds of its own, such as the ones that mark dictation starting and stopping. You choose where they play, and you can turn them off.

- **Alt+Shift+M** turns QUILL Transcribe's sounds off. Press it again and they come back, on the same sound card as before. You hear a short sound as they go off, and another where they now play when they come back on, and both are spoken too. **Options > App Sounds** has a check mark that shows whether they are on.
- **Options > App Sounds Play On... (Ctrl+Shift+S)** lets you pick where they play:
  - **System default**. This is where it starts. The sounds go where Windows sends sound.
  - **None (no sounds)**. QUILL Transcribe makes no sounds at all. Everything it tells you is still spoken.
  - **Any sound card or headset in the list.** The sounds get a device of their own.

After you choose, one sound plays on the new device, so you know straight away where it went.

If the device you chose is unplugged or asleep, you still hear every sound, on the system default, and QUILL Transcribe tells you once. When the device comes back, the sounds go back to it by themselves.

This changes QUILL Transcribe only. Your other QUILL apps keep their own choice, unless you have checked "Share these choices with my other Quill apps", which copies a change here to the others that share. Your screen reader is never moved.

Which sounds you hear comes from the family's sound scheme, and two come with it: Ink, QUILL's own and the one every app starts with, and VS Code Signals, the accessibility signal sounds from Visual Studio Code, used under the MIT licence. Choose one in the Sound Scheme window of QUILL or QUILL Lite, and QUILL Transcribe plays it too, from the next time it starts. Anything VS Code Signals has no sound for stays quiet, or is spoken instead.

## What's New

**What's New** (Ctrl+Shift+F1, on the Help menu) opens what is new in the
version you have, in your browser. If your copy has no page for its version, it asks whether to open the full
changelog instead: Yes, the default, opens it, and No closes the question.

**Changelog** (Alt+Shift+F12, beside it) opens QUILL Transcribe's changelog:
everything that changed, grouped by area. Both are on the same keys in every
standalone QuillVille app. If a copy has no changelog, it opens the one on
quillforall.org instead and says so.

## Updates and release channels

**Check for Updates** (Ctrl+Alt+U, on the Help menu and the tray menu) looks
for a newer QUILL Transcribe and offers to download and install it. Nothing is
installed unless you say so.

QUILL Transcribe comes in three flavours, and you choose which one your copy
follows. They are called release channels.

- **Stable** is the version we recommend. It has been checked with JAWS and
  NVDA, and it is what most people use. Every copy starts here.
- **Beta** gets new features a few weeks early. It is mostly finished, but some
  things may not work right yet.
- **Dev** is the work in progress. Things will break. Only choose it if a
  developer asked you to, or you enjoy testing.

1. Open the **Help** menu, then choose **Release Channel...** (press **Alt+H**,
   then **L**).
2. Arrow through Stable, Beta and Dev. The box below tells you what each one
   means and what choosing it would do. Nothing changes yet.
3. Press **Switch** to move, or **Close** (Escape) to leave things as they are.
4. For Beta or Dev, a short warning comes first: what could go wrong, how your
   settings are protected, and how to come back. Read it, check the **I
   understand** box, and choose **Move to Beta** (or **Move to Dev**). **Stay on
   Stable**, or Escape, changes nothing.

Before it moves, QUILL Transcribe saves a copy of your settings and dictation
choices. If it cannot, it stays where it is and tells you why. Your recordings
and transcripts are not copied, and updates do not change them. Then it checks
for updates on the new channel straight away. After that, Check for Updates
offers the newest version on your channel.

Dev builds and some Beta versions are not signed, so Windows SmartScreen can
warn you about them.
Run a file Windows warns about only if QUILL Transcribe itself offered it.

**When other QuillVille apps are installed too.** They run on one shared engine
on your computer. When an app moves to Beta or Dev, it gets its own copy of that
engine, about 335 MB, so the apps you leave on Stable are never touched. It goes
away by itself when your last app comes back to Stable.

Different products can use different channels together. Transcribe itself has
one channel at a time: moving it to Beta changes the copy you have, and does not
add a second one.

**If an update doesn't start.** After an update, QUILL Transcribe checks that
the new version really opens. If it doesn't open within two minutes, the update
undoes itself and puts back the version you had, and the next time QUILL
Transcribe starts it tells you so.

**Coming back to Stable.** Open Release Channel again and choose **Stable**. If
you have a newer Beta or Dev version, QUILL Transcribe first checks that Stable
can read your settings; if it can't yet, it offers to wait for Stable or to put
back the copy saved when you joined, and saves a copy of how things are now
first, so nothing is thrown away.

## Moving to a new computer

QUILL Transcribe has no backup command of its own, because
the family backup already carries its settings. Make the backup from any QUILL
app: **Tools > Back Up Family Settings...** in QuillVille (Ctrl+Shift+B), or
**Back Up Family Settings...** in the File menu of QUILL,
QUILL Lite, QUILL Player or QUILL Scan, the Station menu of Quill Radio or the
Podcasts menu of QUILL Cast. They all make the same file: one ordinary zip with
the settings of every QUILL app on the computer.

On the new computer, install QUILL Transcribe and restore the file with **Tools > Restore
Family Settings...** in QuillVille (Ctrl+Shift+R), or **Restore Family
Settings...** in any of those apps. Close QUILL Transcribe first. The restore says which
apps it will change and writes nothing until you choose Yes.

Caches, logs, recordings and downloads stay behind. So do passwords, keys and
sign-ins: Windows protects them for the old computer only, so you sign in again
on the new one. The whole story, with where each app keeps its data, is on the
website: [Moving to a new computer](https://community-access.github.io/quill/moving-to-a-new-computer.html).

## AI: Choose Your AI and Ask

QUILL Transcribe has its own **AI** menu (Alt+A), the same one Quill Radio,
QUILL Cast and the editors have.

- **Choose Your AI** (Ctrl+Shift+F8) picks where the AI comes from: QUILL's
  free AI, your ChatGPT plan, GitHub Copilot, Codex or your own key. Arrow
  through the list; each row says whether it is in use, signed in or not set
  up. Enter uses the one you are on, or signs in to it.
- **Which AI Am I Using** (Ctrl+F8) says the AI in use and its model in one
  line. Press it twice quickly to open Choose Your AI.
- **Ask** (Ctrl+Shift+8) opens a conversation about your dictation. With each
  message goes the transcript you last opened in Review Transcript, or, when
  there is none, the phrases you dictated this session. Your voice never goes.
  Quick questions has **Who said what?** and **What was decided?**, and **What
  can I do here?**, which is answered on this computer and sends nothing.
- **Speakers, Sections and Summary...** (Ctrl+F3) tidies a transcript into
  something you can read back. See the next section.
- **Use My ChatGPT Subscription** (Alt+F5), **Use My Own AI Key** (Alt+F2),
  **AI Usage** (Ctrl+Alt+Shift+F2) and **Privacy Agreement** (Alt+Shift+F2).

**QUILL Transcribe signs in on its own.** Signing in to your ChatGPT plan in
QUILL does not sign QUILL Transcribe in. Sign in once from Choose Your AI. If you use your own key, the provider and model you chose in QUILL
are copied over the first time, and the key itself stays in Windows Credential
Manager as before.

Ctrl+1 to Ctrl+9 are the Window menu's keys here, so Ask, Which AI and Choose
Your AI use the same keys as in Quill Radio and QUILL Cast rather than the
editors' Ctrl+6, Ctrl+8 and Ctrl+4.

### AI task notifications

When you start an AI task or ask the AI something and then go to another program, QUILL Transcribe can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open **Choose Your AI** in the AI menu and choose a level in **Notify me about AI tasks**. Your choice is saved at once.

What to expect:

- A notification appears only while QUILL Transcribe is in the background. When QUILL Transcribe is in front, it tells you the usual way instead.
- QUILL Transcribe never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

### Speakers, sections and summary

In the **AI** menu, choose **Speakers, Sections and Summary...**
(**Ctrl+F3**). Close **Review Dictation** first if you want to work on the
last timed recording opened in **Review Transcript**.

For a timed recording, this optional task works on the transcript.
When you start it, your chosen AI gets the words, numbered turns and
speaker labels. The task does not send the audio. Review the transcript
for private information before starting.

Read the proposed summary, section headings and speaker names before
accepting them. Each proposed name must come from an introduction in
that speaker's own turn. Check it against what you hear. You can
decline the whole suggestion. Approval saves the summary at the top
and preserves the words, timing and existing authored chapters. Reopen
the transcript to read the changes. If another window saved an edit,
reopen the latest copy before asking again.

If **Review Dictation** is open, the command works on that text instead.
For dictation or untimed text it offers the existing document task. Review
the proposed text before allowing changes. In Review Dictation, **Undo
Change** (**Ctrl+Z**) restores the previous words. If you have words kept
from another session, insert or discard them first.

The task needs an AI that can run tasks: your ChatGPT plan, GitHub Copilot,
Codex, or your own key with a model that supports tools. QUILL's free AI cannot
run it. With a different AI selected, you can switch before starting.

## Safe Mode

In Safe Mode, QUILL Transcribe does not listen, registers no keys, downloads no
models, uses no AI and sends nothing over the internet. The window and tray menu still open
so you can look at your settings.

## Privacy

- Nothing is recorded before you start dictation.
- Recordings of your dictation are never kept. Words that were not written
  (held while paused, or typing that stopped part-way) are kept on this
  computer, sealed for your Windows account, until you write or discard them
  in Recent Phrases.
- The text of what you dictate is kept only if you turn on **Keep a dictation
  history**, for one, seven or thirty days; Clear History deletes it, and
  turning it off deletes it too. It is off unless you choose it.
- Words waiting in Review Dictation are kept in a file in QUILL's data folder
  while the window is open, so a crash does not lose them, and the file is
  deleted when you insert or discard them. Close keeps them for next time.
- QUILL Transcribe never writes what you said, or what is in other programs, to
  its logs.
- To insert your abbreviations and clips by voice, QUILL Transcribe reads Quill
  Inkwell's abbreviation files and your clip slots on this computer. It never
  changes them and never sends them anywhere.
- There is no usage tracking of any kind.
- Uninstalling QUILL Transcribe leaves your downloaded models, your dictation
  word list and your settings in place, because QUILL and the other apps use
  them too.

## Licences and notices

QUILL Transcribe is free and released under the MIT License. It also includes software,
data and sounds from other projects, each under its own licence.

To read them, open the Help menu, choose About QUILL Transcribe, and then choose the
Licences and Notices button. The list opens as a plain text file, with one
heading for each component: what it is, its licence, who holds the copyright
and what the licence asks of us. The full licence texts are at the end.

The same file, THIRD-PARTY-NOTICES.txt, and QUILL Transcribe's own licence, LICENSE.txt,
are also in the folder where QUILL Transcribe is installed or unpacked, so you can open
them without starting the app.

If QuillVille is not on this computer, About tells you about it in one line,
with a Get QuillVille button. The button opens the QuillVille download page in
your browser. QuillVille is free, and you do not need it: QUILL Transcribe works
the same without it. Once QuillVille is installed, the line and the button go
away.

## Keyboard shortcuts

In the QUILL Transcribe window:

| Command | Key |
|---|---|
| Start or stop dictation | Ctrl+F11 (or Ctrl+D) |
| Resume | Ctrl+R |
| Resume in this field | Ctrl+Shift+R |
| Discard held words | Ctrl+Shift+D |
| Use the built-in model this time | Ctrl+B |
| Dictation status | Alt+F9 |
| Next phrase is a dictation command | Alt+D, then M (the Dictation menu; no key of its own) |
| Review dictation | Shift+F4 |
| Recent phrases | Shift+F11 |
| Switch dictation language | Ctrl+Shift+F11 |
| My words and phrases | Alt+Shift+F10 |
| Dictation commands | Ctrl+Shift+C |
| Dictation profile | Ctrl+Shift+F |
| Lock profile | Ctrl+Shift+L |
| Practice dictation | Ctrl+Alt+P |
| Choose model | Ctrl+M |
| Choose microphone | Ctrl+Shift+M |
| Model library | Ctrl+L |
| Dictation settings | Ctrl+, (or Alt+Shift+F6) |
| Transcribe a recording | Shift+F5 (or Ctrl+O) |
| Find speakers in Transcribe a Recording | Alt+F |
| How many speakers, when Find speakers is checked | Alt+H |
| Progress | Ctrl+Shift+PageUp |
| Background work, then back to Start | F6 |
| Pause or Resume in Progress | Alt+P or Alt+E |
| Say Progress (Help menu) | Ctrl+Shift+PageDown |
| Notifications | Ctrl+Shift+N |
| Minimize to tray | Ctrl+W |
| Exit | Ctrl+Q |
| User guide | Ctrl+F1 |
| Key card: the keys used most, on one page | Alt+Shift+/ |
| Tutorials | Ctrl+Alt+F1 |
| Command palette | Ctrl+Shift+P |
| Changelog | Alt+Shift+F12 |
| Get help from Support | Ctrl+Alt+F2 |
| Start with Windows | Ctrl+Alt+W |
| Start minimized to the tray | Ctrl+Alt+M |
| Start minimized when Windows starts | Ctrl+Alt+L |
| Close button keeps QUILL Transcribe running | Ctrl+Alt+C |
| App Sounds on or off | Alt+Shift+M |
| App Sounds Play On | Ctrl+Shift+S |
| Set up QUILL Transcribe | Ctrl+Alt+S |
| What's new | Ctrl+Shift+F1 |
| Activity: this session's results, with Open Folder (Help menu) | Shift+F9 |
| Repeat Last Result (Help menu) | F9 |
| Check for updates | Ctrl+Alt+U |
| About QUILL Transcribe | Ctrl+Alt+I |
| Ask | Ctrl+Shift+8 |
| Which AI am I using | Ctrl+F8 |
| Choose Your AI | Ctrl+Shift+F8 |
| Use my ChatGPT subscription | Alt+F5 |
| Use my own AI key | Alt+F2 |
| AI usage | Ctrl+Alt+Shift+F2 |
| AI privacy agreement | Alt+Shift+F2 |
| Speakers, sections and summary | Ctrl+F3 |

In the Practice Dictation window, Ctrl+F11 starts or stops dictation in the
practice field, and Escape closes it.

From any program, only these: your start and stop key (Alt+Shift+Backslash
unless you changed it), and your Command Key, show and hide key, Dictation
Status Key, Resume Key and Discard Held Words Key if you chose them.

F1 anywhere in QUILL Transcribe says what the window is for and what the
control you are on does.

## Getting help

Choose **Get Help from Support** in the Help menu (Ctrl+Alt+F2), or write to
support@community-access.org.
