# QUILL Lite 2.0

*Version 2.0.0 is being prepared. The version you can download today is
1.1.2. Help > About QUILL Lite (Shift+F1) shows the exact build you have.*

It is late, the report is due in the morning, and your hands are tired. You
press **Ctrl+F11** and simply talk. The words land in your document each time
you pause, and they scroll across the status bar and your braille display
while you are still speaking. You say "replace Tuesday with Wednesday", and
it is done. You say "QUILL scratch that", and the last phrase is gone. When
you stop for a cup of tea, nothing you said has been lost.

That is the heart of QUILL Lite 2.0. It is still the small, quick editor you
know, the one that opens in a blink and stays out of your way. But now you can
talk to it, tell it what you want in your own words, turn a recording into
text, and choose which AI (artificial intelligence) helps you, or none at all.
It is the first release since 1.1.2, and it is the biggest one yet.

## Start here

If you only read one part of these notes, read this one. Each idea below has a
chapter of its own further down, with every key and every detail.

**You can write by voice.** Dictation now keeps up with you, lets you fix what
you said without touching the keyboard, speaks Spanish as well as English, and
can use larger speech models for better accuracy, all on your own computer and
all free. See "Writing by voice".

**You can turn a recording into text.** A voice memo, an interview or a
lecture becomes a transcript while you get on with something else, and QUILL
Lite can even work out who was speaking. See "Turning a recording into text".

**You can save a document as speech audio.** **File > Export to Speech Audio**
(**Alt+F**, then **H**) turns a document, or the part you selected, into an
audio file. Use the voices already in Windows, the more natural offline voice
Phonon, or Google Gemini or ElevenLabs with your own key. See "Saving a
document as speech audio".

**You can say what you want.** Press **F11**, type "make this bold" or "go to
line 120", and QUILL Lite does it. See "Say or Type a Command".

**You choose your AI.** QUILL's free AI is still here for everyone, with no
account and no key. Beside it, **Choose Your AI** (**Ctrl+4**) now offers your
ChatGPT plan, GitHub Copilot, Codex and your own key, and each one tells you
what it can do, who receives your text and what it costs. AI help stays off
until you turn it on in **Customize Features** (**Ctrl+Alt+F10**). See
"Choosing your AI".

**Word documents and PDFs just open.** A Word document opens and saves as
Word. A PDF opens as text you can read and search. See "Word documents, PDFs
and other files".

**Nothing slips past you.** **Activity** (**Shift+F9**) keeps everything QUILL
Lite has told you, and **F9** says the last thing again. See "Knowing what
happened".

**The right word is one key away.** A thesaurus on **Shift+F7**, a dictionary
on **Alt+F10** that works without the internet, and an AI dictionary that
reads your word in its own sentence. See "Finding the right word".

**You choose how much is on the menus.** Five profiles, from Notepad to
Everything, set it in one step. See "Choosing how much QUILL Lite has".

**Tables work everywhere.** **Insert > Table** (**Ctrl+Alt+T**) works in every
kind of document, and the arrow keys read a table cell by cell. See "Tables in
every document".

**People who write code get a real coding editor.** Code completion, a
Problems pane and, in the new Developer profile, an AI that can work on a whole
folder while you approve every change. See "For people who write code".

---

## Try this first

Five minutes with these and you will have met the best of 2.0.

1. Put the cursor on a word you are not happy with and press **Shift+F7**.
   Arrow through the meanings, press **Tab** to reach the words, and press
   **Enter** on one you like. It goes into your sentence in the right form.
2. On another word, press the **Applications** key. You will find two new
   submenus there, a thesaurus and a dictionary for that word.
3. Press **Ctrl+F11** and say a sentence. Pause, and it is written. Press
   **Ctrl+F11** again to stop.
4. Press **Ctrl+,** for Preferences and type "spelling" in **Find a setting**.
   Press Down, then Enter, and you are on that setting.
5. Press **Shift+F9** for **Activity**, the list of everything QUILL Lite has
   told you since you opened it.

---

## If you already use QUILL Lite

Your settings, recent files and recovered work come with you exactly as they
are, and **Help > Check for Updates** (**Ctrl+Alt+U**) offers 2.0.0 like any
other update.

**If you use the portable QUILL Lite 1.1.2, update by hand this time.** In
that copy, **Install and restart now** can delete everything in its `data`
folder: your settings, keys and recovered work. The fault is in the updater
inside 1.1.2, so 2.0.0 cannot fix it for you, although 2.0.0 carries a fixed
one for next time. An installed copy is not affected. Instead of Install and
restart now:

1. Close QUILL Lite.
2. Copy the `data` folder next to `QuillLite.exe` somewhere safe.
3. Download the new `QuillLite-Portable` zip and unzip it into a new folder
   next to the old one, not on top of it.
4. Copy everything from your saved `data` folder into the new folder's `data`
   folder, and choose to replace files with the same name.
5. Start the new copy, check **Help > About QUILL Lite** and your settings,
   then delete the old folder when you are sure.

If your settings are already gone, QUILL Lite cannot bring them back; look for
a backup or your computer's File History.

A few keys have moved, each for a good reason:

- **Keyboard Manager** is now **Ctrl+Alt+Shift+Space**. Its old key,
  Ctrl+Alt+Shift+R, shows and hides Quill Radio from anywhere in Windows, so
  while Quill Radio was running the Keyboard Manager never opened. QUILL moved
  its Keyboard Manager to the same key, so the two still match.
- **Trim Trailing Spaces** is now **Ctrl+Alt+R**, as in QUILL, so that
  **Ctrl+Alt+T** can be Insert Table.
- **Remove Quote Marks** is now **Alt+Shift+.** (the period). Its old key also
  showed and hid QUILL from anywhere, so whenever QUILL was running, QUILL Lite
  never heard it.
- **Snippets** is now **Ctrl+Alt+Shift+Home**, to make room for inline notes.
- **Collect Selection** is now **Alt+Shift+C**, because **Alt+Shift+S** is now
  the clipboard collector, as in QUILL.
- **Alt+Shift+1** to **Alt+Shift+8** reopen your first eight recent files, and
  **Alt+Shift+9** is always **AutoCorrect Entries**. The ninth file is in
  **Recent Documents** (**Alt+Shift+0**).
- **F11** is now Say or Type a Command. Dictation stays on **Ctrl+F11**, so
  commanding and dictating never share a key.

---

## Writing by voice

Dictation is the biggest change in QUILL Lite 2.0, and everything in this
chapter is in QUILL too, on the same keys. New lessons in **Help >
Tutorials** (**Ctrl+Alt+F1**) walk you through it, starting with "Write by
talking".

### Talk, and it writes

Press **Ctrl+F11** to start dictation and press it again to stop. If you would
rather hold the keys down while you talk, like a walkie-talkie, turn on **Hold
the dictation key to talk** in **More Dictation Settings**: speak, let go, and
your last phrase is written as dictation turns off. Either way, stopping never
cuts you off. A phrase you were still finishing is written before dictation
stops.

With the Nemotron speech model or OpenAI, the words heard so far appear in the
status bar and on a braille display as you talk, and the final words go in
when you pause. Nothing is spoken unless you ask for it, so nothing talks over
you. And if you move the cursor, or even switch windows, while a phrase is
still being recognised, it goes where you were speaking, and you hear "Written
where you started".

When a phrase is read back, its punctuation is said by name, "Hello comma world
period", whatever your screen reader's punctuation level. Your status bar and
braille display still show the real characters. If you would rather hear just
the words, clear **Say punctuation marks in the read-back** in More Dictation
Settings.

Need more time to think? **Pause before a phrase is written** has two new
choices, Longer and Longest. And when a phrase stops on a word like "the" or
"and", the next phrase carries on the same sentence instead of starting a new
one.

Two keys tell you where you are. **Dictation Status** (**Alt+F9**) says
whether dictation is on, which engine and language it is using, and any caps
or spacing mode. **Dictation Settings** (**Alt+Shift+F6**) now has a **Hear
Start, Phrase and Stop** button, so you can hear what dictation will sound like
before you press OK.

### Fixing and shaping what you said

This is where dictation becomes fun. Say "QUILL" before a command and it is
never written down: "QUILL scratch that" takes back the last phrase. If you
prefer the keyboard, **Next Phrase Is a Dictation Command** on the Dictation
menu does the same.

- **Fix words without retyping.** Say "replace Tuesday with Wednesday",
  "change that to", or "delete previous paragraph". "Correct that" offers the
  engine's other guesses, and "choose two" swaps one in.
- **Select and move by voice.** Say "select" and some words, and dictation
  selects the nearest place they appear; whatever you say next replaces them.
  "Go to", "go after", "select sentence" and "select paragraph" work too. You
  hear where you landed, such as "Selected: the cat".
- **Hold a phrase before it goes in.** Say "QUILL review that" and your last
  phrase waits in **Review Dictation** (**Shift+F4**), where you can change it
  by typing, dictating or asking the AI, then insert it as one undo step.
- **Letters, symbols and Markdown.** "Caps on", "all caps on" and "no space
  on" are handy for web addresses and file names. "Spell" and a word spells
  just that word. Start a phrase with "bullet", "numbered item", "block quote"
  or "heading two" to begin that kind of line, and say "backtick", "tilde" or
  "code fence" when you write code.
- **Snippets and clips by voice.** Say "insert snippet" and its name, "paste
  clip three", or "insert abbreviation". A snippet goes in as one phrase, so
  one "scratch that" takes it back out.
- **Read it back.** "Read that", "read last sentence", "read last paragraph"
  and "read selection" all work, even in a read-only document.

You can also shape the kind of writing you are doing. **Dictation profiles**
in More Dictation Settings (Email, Document, Markdown, Chat, Coding, Verbatim
and Standard) change pauses, filler words, punctuation and headings, and you
can switch by saying "QUILL email mode". **Fix it when I correct myself**
writes only "Friday" when you say "meet on Thursday, no, Friday"; it is off
until you turn it on. With AI help allowed, "QUILL polish that" asks the AI
once to tidy punctuation and slips, and **My Dictation Instructions** tell
**Tidy Dictated Text** (**Ctrl+F3**) how you like your writing, such as "write
numbers as digits". Correct the same word the same way twice, and QUILL Lite
offers to remember it, with No as the default.

For a meeting, a lecture or thinking out loud, **Start or Stop Live
Transcript** (**Ctrl+Alt+Shift+PageDown**) writes everything you say into a
new document of its own. It keeps going while you work elsewhere, starts a new
paragraph at each long pause, and can put the time at the start of each
paragraph. **Dictation Context for This Document**
(**Ctrl+Alt+Shift+PageUp**) lets you say what a document is, such as a formal
letter or meeting notes, so the AI-assisted parts of dictation get your words
right.

Above all, nothing you say is lost. A phrase that could not be written is kept
privately, even through a crash, until you write or discard it from **Recent
Phrases** (**Shift+F11**).

### Dictating in Spanish

You can now dictate in Spanish. Choose **Spanish** under **Dictation
language** in Dictation Settings, or press **Switch Dictation Language**
(**Ctrl+Shift+F11**) at any time, even mid-dictation. Saying "switch to
Spanish" and "cambiar a inglés" works too, and you hear "Español." or
"English." Dictation remembers your choice.

Your words come out in Spanish, accents and all, using a speech model that
comes with QUILL Lite, so nothing needs downloading. With automatic
punctuation off, you can say the Spanish marks instead: "coma", "punto",
"punto y coma", "abrir interrogación" and more. The wake and stop phrases
become "Quill dicta" and "deja de dictar". The other commands stay in English
for now; Spanish ones will follow once a native speaker has checked them.

The built-in Spanish model makes a fair number of mistakes. If your computer
can run a more accurate one, the first time you dictate in Spanish you hear a
single sentence naming it. Nothing is downloaded or changed unless you choose.
If something comes out wrong, please tell us through **Help > Get Help from
Support** (**Ctrl+Alt+F2**). We would love to hear how it goes.

### Choosing a speech model

Dictation works the moment you install. If you want more accuracy, open
Dictation Settings and press **Better Accuracy: Speech Models...**. The list
includes NVIDIA's Nemotron, which shows your words while you speak; NVIDIA's
Parakeet Unified and the new Parakeet Ultra, which make the fewest mistakes;
several sizes of Whisper, including versions that learn the names you use;
and a lighter Moonshine. Each one says what it is good for, how big it is,
which languages it knows and whether this computer should keep up.

QUILL Lite also recommends one model for this computer and says why. That
advice comes from testing every model on recordings of real people, including
audiobooks no model had been trained on, rather than on a computer voice.
**Switch to Recommended Model** chooses it and changes nothing else. If it is
not on this computer yet, you are taken to its row so you can download it
first.

The models are free, run on your computer's processor with no graphics card,
and your voice never leaves the computer. Nothing downloads until you press
**Download...** and say yes to a question that names where it comes from, its
size, its licence and where it will be saved. A cancelled download picks up
where it stopped, every file is checked before it is used, and **Remove**
frees the space and tells you how much. When you switch away from a model you
downloaded, QUILL Lite offers to delete the old one, with No as the default.
QUILL, QUILL Lite and QUILL Transcribe share the same model files, and in a
portable copy the models stay inside the portable folder.

Some older models are no longer offered. Five English-only Whisper models were
removed because Parakeet Unified beat every one of them, and three more
(Parakeet TDT v3, Whisper medium and Whisper large-v3) are no longer offered
for download because newer models do the same job better or faster. If you
were using a removed model, dictation moves to Parakeet Unified if you already
have it, or to the built-in model if not, and tells you once. If you already
have one of the three that are no longer offered, it keeps working. Nothing is
deleted behind your back; **Remove** in Speech Models gives the space back
whenever you like.

If you would rather use a speech service you already pay for, **Speech
Providers...** in Dictation Settings lets you dictate with your own account at
Azure, Google, Deepgram and others, and with your own OpenAI key you can choose
OpenAI as the engine. Both are off until you choose them, both ask you first in
plain words, and both say exactly what is sent and who bills you. Your
computer's own engines stay the default.

### Dictation and the rest of the family

Dictation is a family affair now. You can share your dictation settings and
your word list with QUILL, QUILL Transcribe and Quill Inkwell, and import or
export **My Words and Phrases** (**Alt+Shift+F10**) as Markdown or a
spreadsheet file. **Dictate in Other Programs...**, in More Dictation Settings,
hands your settings to Quill Inkwell, so you can dictate into your browser,
your email or any other program. Password managers and Windows sign-in prompts
are on a list of programs dictation never types into, and you can add more.
And if QUILL Transcribe is already listening, **Ctrl+F11** tells you so
instead of opening a second microphone.

### Fixed in dictation

- **"Quill dictate" is heard the way the engines write it.** The speech
  engines often wrote the wake phrase as something like "Quilt it take", and
  QUILL Lite only accepted the two words exactly. It now accepts a phrase that
  sounds like the wake phrase, while ordinary openings such as "Will it take
  long" still do nothing. If another program already has the microphone,
  QUILL Lite says so once instead of waiting in silence.
- **Moonshine hears long phrases.** It used to write nothing at all for a
  phrase longer than about eight and a half seconds. Now it hears every word.
- **Nemotron keeps its last word.** Saying "choose one" used to give you just
  "Choose." It now waits for a little more quiet before it finishes.
- **Kinder to a headset.** QUILL Lite no longer writes down your screen reader
  reading back what you said, and the sound for a written phrase is now a soft
  tone.
- **A backslash in My Words and Phrases is kept**, so a folder path reads back
  as you typed it.
- **Kinder to an older computer.** Speech models are put away a few minutes
  after you stop dictating, giving their memory back, and a model that cannot
  keep up hands over to the built-in engine and tells you why.

---

## Turning a recording into text

Got a voice note, an interview or a lecture you need in writing? Press
**Transcribe a Recording** (**Shift+F5**), choose the file, and keep working
while QUILL Lite listens to it in the background. It reads MP3, M4A, AAC, WAV,
Ogg, Opus, FLAC and WMA files with parts of Windows already on your computer,
so there is nothing extra to install. It uses the same speech models you
dictate with, suggests the best one for the recording's language, and tells you
how long the recording is and roughly how long the work will take. Choose
several files and they are done one after another. For a Spanish recording,
check **Translate into English** if you want the English.

**Output and Sections...** (**Alt+U** in that window) lets you decide what you
get: a new document or the text at the cursor, the format, chapters found on
this computer, and the speaker labels and times you want. Timestamps are off
unless you ask for them.

### Who said what

Check **Find speakers** (**Alt+F**) and QUILL Lite labels a conversation by
who is talking. Tell it how many speakers there are, from 2 to 8, in **How
many speakers** (**Alt+H**), or choose Not sure. The speaker model is an
optional download of about 121 MB in Speech Models, and it runs entirely on
your computer. It notices a change of speaker at the right word, even in the
middle of a sentence, and a quick "yes" from the other person stays theirs. If
speaker finding fails, the words are still kept. Please review the labels
before you share a transcript, especially with three or more voices.

Then read the transcript by person. In the transcript reader, **S** jumps to
the next change of speaker, **Alt+S** follows one person, **W** tells you who
is speaking and how long this turn runs, and **F2** renames a speaker. The
**Speakers List** (**Ctrl+Shift+F**) shows everyone with how long they talked,
their share of the conversation and their number of turns, and **Enter** on a
name goes to their next turn.

### Trying a cloud service, if you want one

Models on your computer stay the default, and nothing leaves it unless you
say so. If you would like a cloud service for a particular recording, **Set Up
Cloud Transcription...** (in **Tools > Dictation**, or in **Tools > AI > Accounts and Usage** while AI help is on) connects
Google Gemini, OpenAI or Microsoft Azure with your own key. Before anything is
sent, you see the estimated cost, the company and its privacy details, and
you answer Yes or No for each file, with No selected. **Try the First Minute**
(**Alt+I**) previews a recording with a model on this computer, so you can
compare without sending a thing.

### Keeping an eye on long work

**Progress** (**Ctrl+Shift+PageUp**) is one window for every long job running
in the background: transcriptions and speech model downloads together. You
can stop, retry, reorder or forget a job, open its result or its folder, and
pause a job at its next safe break. **Say Progress** (**Ctrl+Shift+PageDown**)
tells you how things are going without leaving your document. Jobs survive a
restart, so closing QUILL Lite never throws away a half-finished transcript.

When a job finishes, you hear the result once while you are in QUILL Lite, or
get a Windows notification while you are in another program. Failures always
reach you. **Help > Notifications...** keeps earlier results, so you can open a
finished transcript or go straight to a job that failed.

---

## Saving a document as speech audio

**File > Export to Speech Audio...** (**Alt+F**, then **H**) saves your
document as an audio file you can play on a phone, a player or another
computer. Select some text first to save only that part. Markdown and HTML are
turned into ordinary text, so you do not hear the tags.

- **It works straight away.** The voices that come with Windows need no
  download and no account, and save as WAV.
- **Phonon is a more natural voice that works offline.** It is one download of
  about 75 MB, and you are asked first. Kokoro, Piper, eSpeak NG and your own
  licensed DECtalk are there too.
- **WAV needs nothing extra. Other formats need FFmpeg.** Choose **Install
  FFmpeg...** in the same window once, and MP3, M4A, M4B, OGG, Opus and FLAC
  join the list.
- **Listen before you save.** **Preview document audio** reads the start of
  your document with the voice and speed you chose, and saves nothing.
- **Online voices are your choice.** Google Gemini and ElevenLabs use your own
  API key, send your text to that company and may cost money. QUILL Lite asks
  each time. With an offline voice, your document stays on your computer.

- **You can follow it and stop it.** A progress window shows how it is going,
  and **Cancel** stops it. If you cancel, or the export fails, your document
  and any earlier audio file are kept.

This makes a file. It does not read your document aloud while you work. The
lesson *Save a document as speech audio*, in **Help > Tutorials**
(**Ctrl+Alt+F1**), takes you through it.

---

## Say or Type a Command

Sometimes you know exactly what you want, but not where it lives. Press
**F11**, type it in your own words, such as "turn it down a bit", "go to line
120" or "make this bold", and press Enter. QUILL Lite does it.

It only does what this window can do right now. If a command is switched off
here, you hear why, and it is never swapped for the next nearest thing.
Commands that close, clear or stop something ask first, and exiting, signing
in, sending, deleting and changing settings are never done from a sentence;
you are told where to find them instead. When QUILL Lite is not sure what you
meant, a Did You Mean list shows each choice with its key, so next time you can
press the key yourself.

The matcher that does this is free, works offline and keeps everything you
type on your computer. **What Can I Say Here?** (**Ctrl+Alt+Shift+F1**) lists
everything this window can do, menu by menu, with one way of saying each and
its key.

### A little extra help, if you say yes

For the trickier requests, QUILL Lite can ask for help, but only if you agree.
The first time it could, it asks once, with three equal answers: **Use Jev**,
**Use My Own AI Instead**, or **Match on This Computer Only**. Escape means
Match on This Computer Only.

**Jev** is TypeSafe's decision model. If you use QUILL's free AI, your request
goes through Community Access's service, so you need no key of your own. Only
what is needed is sent: the words you typed or said, the app's name and the
names of the commands this window can do. Never your document, file names or
accounts. **Your own AI** is the one you picked in Choose Your AI; it is asked
one question, to pick one of this window's commands or none.

Nothing runs on a guess. A suggestion runs only when it is clearly sure and
safe; otherwise you get the Did You Mean list, so you choose.

---

## Choosing your AI

QUILL's free AI is still here for everyone, with no account, no password and
no card. Like every part that sends your text over the internet, AI help is off
on a new install: turn on **AI help** in **Customize Features**
(**Ctrl+Alt+F10**), or choose the Everything profile there, and the AI
commands appear. What is new is choice. **Choose Your AI** (**Ctrl+4**, in **Tools >
AI**) is one window listing where your AI can come from: QUILL's free AI, your
ChatGPT plan, GitHub Copilot, Codex or your own key. Arrow to one and press
Enter to use it or sign in. Each row says whether it is in use, signed in or
not set up, with one line on what it can do, who receives your text and what it
costs. When you choose, QUILL Lite says only what happened, such as "Now using
My ChatGPT plan." In a copy that cannot offer GitHub Copilot or Codex
yet, that row says Not available yet, and you can choose another.

There is also an **Auto** row, which picks a ready AI for each action and
tells you who will receive your request before it is sent. It is a choice, not
a default. If you pick a particular AI, it never changes behind your back:
sign out of it and no AI is in use until you choose another, and a missing
key, an ended sign-in or a reached limit is said once, with nothing sent
anywhere else.

**GitHub Copilot** signs in with a short code from GitHub. The code is spaced
so your screen reader reads it one character at a time, and it is already on
the clipboard, so you only need to paste it on GitHub's page. QUILL Lite does
not provide a Copilot subscription; GitHub decides what your account can use.
**Codex** uses the same sign-in as your ChatGPT plan, so once you are signed in
it is one key away. It is being verified on real plans.

Three keys keep you informed. **Which AI Am I Using** (**Ctrl+8**) tells you in
one line which AI and model are in use; press it twice to open Choose Your AI.
**Usage** (**Ctrl+Alt+Shift+F9**) is a plain list with one sentence for each
AI you have set up. And **Web Searches Left** (**Ctrl+9**) says how many of the
free AI's monthly web searches remain.

### Bigger jobs, with you in charge

**Do a Document Task** (**Ctrl+3**) gives an AI a job with several steps, such
as "fix the heading levels, then build a table of contents." It works with
your ChatGPT plan, GitHub Copilot, Codex, or a supported provider on your own
key. On your ChatGPT plan only QUILL Lite's own tools go to OpenAI, each step
counts toward your plan's usage, and a usage limit pauses the task with the
limit sound. QUILL Lite's
own document tools ask before every change and send each edit through **Review
AI Changes**, where **Ctrl+Z** undoes it, and **Words in this change** lets you
keep some word edits and drop others. If you allow Copilot's own file and
command tools for a project, each use still asks first, but those edits go
straight to disk rather than through Review AI Changes, so read what you are
approving.

### Read a long AI conversation your way

In the agent window, **Agent Look** lets you choose how a conversation is laid
out. Press **Ctrl+Shift+L**, or press **F10** and look in that window's own
View menu. Keep **Classic**, or try **Answer List**, **Terminal**,
**Workbench**, **Outline**, **Document**, **Changes**, **Braille-first** or
**Guided**. Your conversation and anything you have typed stay as they are.

- **Alt+F2** opens the message you are on in a box you can read line by line.
- **Alt+F1** explains the part of the window you are reading, and **F1** the
  control you are on.
- **Plan First** has the AI write a plan before it does any work. You can read
  the plan, change it, and then say yes or no.
- **Sessions** takes you back to a task you left open.
- **Talking to an agent** is optional and starts off. What you say is written
  down for you to check, and nothing is sent until you send it.

Nothing the AI wants to change goes ahead until you say so from the keyboard.
Chapter 10 of the user guide has every key.

### Your own key

**Use My Own AI Key** (**Alt+F2**) now opens on a **Provider** list: OpenAI,
Google Gemini, Anthropic Claude, OpenRouter, Ollama Cloud, a custom
OpenAI-compatible service, or Ollama on this computer, which needs no key at
all. Everything follows your choice: where your text goes, which models you
can pick and what they cost. You can keep more than one key saved, and a key or
a saved prompt from QUILL works here too. With your own OpenAI key and no model
chosen, QUILL Lite now asks for OpenAI's newest recommended model, because the
older ones it used are being retired.

If you use your ChatGPT plan in more than one QUILL app, each now keeps its
own sign-in, and **Use My ChatGPT Subscription** (**Alt+F5**) opens Choose Your
AI on your plan's row, ready to sign in.

### Conversations and answers

Answers are read as words, without Markdown symbols, so you never hear "star
star"; what goes into your document is the answer exactly as it came. In the
AI Conversation window, **Alt+1** to **Alt+0** read the ten newest messages,
**Messages...** lists them all, and **Export Conversation...** saves it as a
Word document or a text file. Conversations are saved as you go, and **Saved
Conversations** opens one again. Press **Ctrl+F11** in the native
conversation message field where supported to dictate into the draft.
Stop, review or edit it, then choose Send yourself. Pausing and reply
playback do not send another message or automatically start listening.

**Ask AI a Question** (**Ctrl+6**) opens straight on a question, and **Prompt
Library** (**Ctrl+7**) is QUILL's library of prompts. If the AI is busy, QUILL
Lite quietly tries again a few times. And if your own key or ChatGPT sign-in
stops working, QUILL Lite asks before sending anything to the free AI instead;
No sends nothing.

### Describe what is on the screen

**Tools > AI > Describe** has your AI describe the whole screen, the window in
front, the item that has focus, or a picture on the clipboard. You hear a
one-sentence summary at once, and the whole description waits in a window to
read. Text on the screen is read on your computer first, so the AI is asked
only about the rest. It uses your own AI, asks first, and deletes the captured
picture once the answer is back unless you press **Save the Picture**. The
idea comes from Kelly Ford's QuickDescribe.

---

## Finding the right word

### The thesaurus

Press **Shift+F7**, the same key as in Word and QUILL, and the thesaurus opens
on the word you are on. A thesaurus lists plain forms of words, *run* rather
than *running*, so QUILL Lite works your word back for you, and then puts your
choice back in the form your sentence needs. Choose *sprint* for *running* and
you get *sprinting*. It is the same thesaurus QUILL uses, it comes inside
QUILL Lite, and nothing is sent anywhere. Want the short version without a
window? **Say Word Summary** (**Ctrl+Alt+Shift+[**) tells you how many
meanings a word has, the first few replacements and its opposites.

### Look Up, the dictionary without AI

**Look Up Word** (**Alt+F10**) gives you synonyms, opposites and related words
from the word list inside QUILL Lite, with no internet needed. Check **Use
online sources** and you also get definitions with examples, rhymes and a
short Wikipedia summary. Only the word is sent, never your sentence or your
document, and only after you check the box. Press **Enter** on a word to put
it in place of yours.

### The AI dictionary

A thesaurus knows every meaning of *bank*. It cannot tell which one your
sentence means. **Tools > Dictionary** can, because it sends the word and the
sentence it is in, never the rest of your document, and answers in plain words
written to be listened to.

- **Define in Context** (**Ctrl+Alt+Shift+'**) says what the word means here.
- **Synonyms That Fit**, **Simpler Word**, **More Formal Word** and **More
  Vivid Word** offer replacements that suit this sentence.
- **Is This the Right Word?** settles affect or effect, complement or
  compliment.
- **Opposites**, **Use It in a Sentence**, **Where It Comes From**, **How to
  Say It** and **Rhymes** do just what they say.
- **Word Explorer** (**Ctrl+F10**) does them all at once.
- **Find the Word For** (**Ctrl+Alt+Shift+]**) works the other way round: you
  describe the meaning, and it suggests the word you are reaching for.

When an answer offers words, choose one and it goes into your document as one
step that **Ctrl+Z** takes back. The AI dictionary is part of AI help, so it
appears once AI help is on in Customize Features, and it works with your ChatGPT
plan, GitHub Copilot, Codex or your own key, but not with QUILL's free AI,
because a dictionary gets asked many times a day and would use up the free
allowance quickly.

**Dictionary Status** (**Alt+Shift+;**) tells you how many words your personal
dictionary and this document's own list hold, and where they are kept. If you
would rather not have any of this, turn off **Dictionary, thesaurus and word prediction** in
**Customize Features** (**Ctrl+Alt+F10**).

---

## Tables in every document

QUILL Lite now makes tables and reads them to you one cell at a time, the same
way QUILL does, on the same keys.

**Insert > Table...** (**Ctrl+Alt+T**) asks how many columns and rows you want
and whether the first row is a header, then leaves you in the first cell. In a
rich text document it makes a real table, which your screen reader, Word and
WordPad all see as a table. In Markdown and plain text it makes rows of cells
divided by `|`, and in a web page, a proper HTML table with its header cells
marked. A Word or RTF document's tables open as real tables too.

Inside a table, the arrow keys move by cell. Up and Down go to the cell above
and below and say what is there, so you no longer hear the whole row at once.
Arrowing onto a table tells you its shape, such as "Table, 3 rows, 2 columns",
and each move says only what changed, such as "Column 3, Role: Lead". **Tab**
and **Shift+Tab** move cell to cell, as in Word, and Tab in the last cell adds
a row. There is nothing to install.

**Navigate > Table** has the eight table keys from QUILL, for the next and
previous cell (**Ctrl+Alt+Right** and **Ctrl+Alt+Left**), the cell below and
above (**Ctrl+Alt+Down** and **Ctrl+Alt+Up**), the first and last cell in the
row (**Alt+Home** and **Alt+End**) and the first and last cell of the table
(**Ctrl+Alt+Home** and **Ctrl+Alt+End**). It also has **Insert Row Below**,
**Insert Column Right**, **Delete Row**, **Delete Column** and **Tidy Table**,
each one undo step. As in Word, those five have no keys: press **Alt+N**, then
**T**.

---

## Word documents, PDFs and other files

**Word documents open and save as Word.** A `.docx` now opens as rich text,
and **Ctrl+S** saves it as a real Word document, with its headings, lists,
fonts, colours, links and tables, and Word still finds your headings. If a
save would lose something, such as pictures, comments or tracked changes,
QUILL Lite names it first and lets you read only, edit after making a backup,
or edit a copy. Numbered items now read 1, 2, 3 instead of 1, 1, 1, equations
come through as text, and the page breaks in a Word file stay put when you
save. To start a new page yourself, press **Page Break** (**Ctrl+Enter**), as
in Word.

A new Word file can also tell Word and your screen reader which language you
wrote in. Choose it in Preferences (**Ctrl+,**) under **Spelling and document
language** (**Alt+L**). A Word file that already has a language keeps it.

**Highlighted passages are easy to find.** In a Word or rich text document,
**Next Highlighted Passage** (**Alt+PageDown**) and **Previous Highlighted
Passage** (**Alt+PageUp**) say each highlight's colour and words, and **List
Highlighted Passages** (**Ctrl+F2**) lists them all. And **Describe Formatting
at Cursor** (**Ctrl+Shift+D**) now names coloured text, such as "Calibri, 11
point, red, yellow highlight", with a colour word rather than a number.

**Other Office files open as readable text.** Excel, PowerPoint and
OpenDocument files open with headings, lists and tables you can read, each
sheet and slide named. **Ctrl+S** never writes over them; it offers a text
file instead.

**PDFs open too.** Press **Ctrl+O** and choose one. It opens as its text, page
by page, and **Go To** (**Ctrl+G**) takes you to a page or to an entry in the
PDF's own outline. A locked PDF asks for its password and never saves it, and
QUILL Lite never writes to a PDF. When it opens, you hear which pages may read
poorly. The portable QUILL Lite now reads PDFs as well, which makes its zip
about 25 MB bigger.

**Pictures of pages become words.** **File > Import / Convert Document
(OCR)...** turns a document, an e-book, a PDF or a picture of a page into a
new, untitled document, so nothing you were writing is replaced. It reads
scanned pages with the text recognition built into Windows, on your own
computer, and asks first.

**Scribe for Documents, when you want it.** For a scan or a badly made file
that needs more than that, QUILL Lite can send a document you choose to
Pneuma Solutions' Scribe for Documents, which rebuilds it as accessible Word,
HTML, tagged PDF, EPUB, DAISY, audio or braille. It is off until you turn it
on in **Customize Features**, you sign in with your own Scribe account, and
nothing is sent until you press **Send and Convert**. Everything is on **File
> Scribe for Documents**, and chapter 17 of the user guide has the whole story.

**However a document arrives, it opens.** Copy a file in File Explorer, a path
from a chat or a link from an email, then press **Open from Clipboard**
(**Ctrl+Alt+Shift+Enter**). **File > Open from URL...** asks before it
downloads anything, naming the website and the size. You can also drag files
onto the window.

---

## Writing and editing

A lot of small things make everyday writing smoother in 2.0.

**AutoCorrect.** Turn on **Autocorrect while typing** in **Customize
Features** (**Ctrl+Alt+F10**), then check **Correct common misspellings as I
type** in Preferences. A space or Enter after a slip such as "teh" then puts
the right word in, keeping your capital letter. You hear what was corrected, and
**Ctrl+Z** straight afterwards puts back what you typed. It never touches
code, web addresses or words in capitals.
**AutoCorrect Entries...** (**Alt+Shift+9**) lists every correction, so you can
add your own or turn off one that keeps changing a word you meant.

**Inline notes.** A note is a comment on a line or a selection: a question, a
reminder, or what you think of a plan somebody sent you. **Add Inline Note**
(**Alt+Shift+I**) adds one, **Next Inline Note** and **Previous Inline Note**
(**Alt+Shift+J** and **Alt+Shift+K**) move between them, **Alt+Shift+H** reads
the one you are on (press it twice to change it), and **List Inline Notes**
(**Alt+Shift+Enter**) shows them all. A soft sound plays when the cursor
arrives on a line with a note. Notes are private unless you say otherwise; in
a Markdown or HTML document you can write one into the file as a hidden
comment, which makes QUILL Lite a good way to review a plan an AI wrote and
hand it back.

**Read-Only Guard** (**Ctrl+Alt+Backspace**) locks a document you are only
reading. Typing does nothing, and commands that would change it say "Document
is read-only", while Find, Go To, bookmarks and notes still work. QUILL Lite
remembers the lock for that file.

**Lists and tasks.** In a Markdown document, Enter at the end of a list item
starts the next one, and Enter on an empty item ends the list. Put the cursor
on a task line such as `- [ ] Write the report` and press **Toggle Task Done**
(**Ctrl+Alt+Enter**): the box is checked, and you hear how many tasks in the
list are done.

**A web page you can share.** **Export as HTML...** (**Ctrl+Alt+Shift+End**)
saves a copy of your document as one web page, ready to email or put online,
and tells you where it went. Task lists show as check boxes, and equations in
a Markdown document become maths that NVDA and JAWS can read part by part.

**Paste a copied file.** Copy a file in File Explorer and press **Ctrl+V**, and
usually nothing useful happens. **Edit > Clipboard > Paste Copied Files...**
asks what you meant: each file's text, read the way QUILL Lite opens it, or
each file's full path.

**Replace jobs you can keep.** **Edit > Replace Jobs** keeps find-and-replace
lists you use again and again. **Run Replace Job...** runs one on the
selection or the whole document as a single change that one **Ctrl+Z** takes
back. Three come ready to use: Tidy spaces, Straighten quote marks and Close
up blank lines.

**Abbreviations that ask.** Put `${field:Name}` or
`${choice:Reminder|first|second}` in an abbreviation, and a small form asks
before the text goes in.

**Post what you wrote.** **Tools > Share** (**Alt+T**, then **V**) sends your
selection or document to Mastodon, or publishes it to Micro.blog, WriteFreely
or Ghost. You see it first, and nothing is sent until you choose to send it.

**Document Statistics, pressed twice.** **Document Statistics**
(**Ctrl+Shift+G**) still says words, lines and characters straight away.
Press it twice quickly to hear paragraphs, sentences, long sentences, the
reading time and the reading grade as well.

---

## Finding things

**Find in Open Documents** (**Ctrl+Alt+Shift+F8**) finds and replaces across
every document you have open, including changes you have not saved and
documents you have never saved. Find Next moves from document to document and
tells you each one's name, and Replace All tells you how many it found before
it changes anything. Thanks to Chris Nova for asking.

For whole folders, **Search in Files** (**Ctrl+Alt+Shift+F**) and **Replace
Across Files** (**Ctrl+Shift+R**) search, or change, every file in a folder
without opening them, and Replace Across Files shows you every change and asks
first.

**Recent Documents** (**Alt+Shift+0**) shows every document you opened
recently, newest first. **Pin** the ones you come back to and they stay at the
top, and **Open Containing Folder** shows a file in File Explorer.

The lists you narrow by typing, such as **Insert > Markdown Tag...**, the file
pattern in Search in Files and **Go To Anything** (**Ctrl+Alt+Shift+A**, which
you turn on in Customize Features), now understand a small search language:

| Type | To find |
|---|---|
| `budget 2026` or `budget & 2026` | entries with both words |
| `introduction \| summary` | entries with either word |
| `chapter !draft` | chapters that are not drafts |
| `chap*` | Chapter, Chapters and anything else starting "chap" |
| `"to do"` | the exact text, spaces included |

A search without any of those characters works exactly as before, and **F1**
in any of these search boxes gives a short reminder.

And for gathering, **Clipboard Collector** (**Alt+Shift+S**) collects
everything you copy, in any program, at the end of a document until you press
it again.

---

## Knowing what happened

QUILL Lite has always told you how things went. Now it also remembers.

**Activity** (**Shift+F9**) lists everything QUILL Lite has told you since you
opened it, newest first, and each row offers what you can do about it:
**Retry**, **Open Folder**, or **Copy Details**, ready to paste into a message
to support. If work finishes after you closed the window that started it, the
result lands here instead of being lost. **Repeat Last Result** (**F9**) says
the last important thing again. That is QUILL Lite's own last message, not the
last thing your screen reader read.

If Windows will not let QUILL Lite save your settings, perhaps because the
disk is full, you are now told once, with the reason. Your choices keep
working for the rest of the session, Activity offers Retry, and Preferences no
longer says "saved" when it was not.

### Hear the clipboard, the time and what is open

- **Say Clipboard** (**Alt+Shift+Home**) reads the clipboard without pasting
  it. Files copied in File Explorer are counted and named. Press it twice
  quickly to hear the text spelled out, or three times to read it line by line
  in a window of its own.
- **Append Selection to Clipboard** (**Alt+Shift+End**) adds what you selected
  to the end of the clipboard, so you can gather a name, an address and a
  phone number from three places and paste them once.
- **Say Time and Date** (**Alt+Shift+Space**) says the time, and the date on a
  second press.
- **Say Windows Open** (**Ctrl+Shift+Space**) says how many documents are open,
  and names them on a second press.
- **Save Clipboard to File...** and **Clear Clipboard** are on **Edit >
  Clipboard**. Clearing is worth doing after you copy a password.
- **Copy Log**, on the Help menu, puts this session's log on the clipboard
  when support asks for it.

### Sounds, speech and braille

- **A second sound scheme.** **Sound Scheme...** (**Ctrl+Alt+Shift+O**) now
  offers VS Code Signals, the accessibility sounds from Visual Studio Code,
  beside QUILL's own Ink. Choose it here and the other QuillVille apps play it
  too. Ink stays the default.
- **Your sounds, your speakers.** **App Sounds Play On...**, in the same
  window, chooses which sound card or headset QUILL Lite's sounds use, and
  **App Sounds** (**Alt+Shift+M**) turns them off and on for this app alone.
  Your screen reader is never moved.
- **If your screen reader stops, your work is saved first.** QUILL Lite checks
  that NVDA or JAWS is still running. If it stops, every document with unsaved
  changes is saved to its spare copy at once. There is nothing to turn on.
- **No more braille flicker.** Messages that arrive in a quick burst, such as
  dictation's live preview, settle on your braille display instead of
  replacing each other faster than you can read. The editor also uses the same
  two settings QUILL does to put text in the first braille cell and show the
  selection with dots 7 and 8.
- **JAWS braille comes back to your line.** A message now shows for the flash
  time you set in JAWS, and then the line you were reading returns by itself.

---

## Looking after your files

**A change on disk never takes you by surprise.** If another program changes
your file, QUILL Lite notices as it happens. If you have not touched the
document, it can reload it for you, keeping your place, and tell you once.
Otherwise it asks: **Keep Mine**, **Reload from Disk** or **Save As...**, with
Keep Mine on Enter. A file deleted or moved away is said once, and your text
stays. These ideas come from PlanCake, a small app by Andre of Oire Software
for reviewing AI-written plans. Thank you, Andre.

**Back to the sentence you left.** Reopening a document puts the cursor back
in the sentence you were in, even if another program added or removed text
above it. Closing QUILL Lite with Alt+F4, or Windows signing you out, now
keeps your place too.

**No means no.** Answering **No** to "Save changes?" when you close QUILL Lite
now really discards that text, instead of offering it back as recovered work
the next time you start.

**When something fails, you hear why.** A file that will not open or a save
that does not work now says what did not happen, why, and what was kept, with
the next step as its first button: **Retry**, **Choose Another File...** or
**Save As...**.

**Every byte is kept.** An older file that is not UTF-8 now keeps every
character when you save it, and QUILL Lite tells you once that it is not
UTF-8. If its letters come out wrong, **Reopen with Encoding...** in **File
Encoding and Line Endings** (**Ctrl+Alt+E**) reads it again in the encoding
you choose.

**Replace All puts in what you typed.** A backslash in **Replace with** is
just a backslash, so `C:\new\reports` goes in exactly as you wrote it. With
regular expressions, `\1` and `\2` still bring back parts of the match.

**A backup that fails is said.** With timestamped backups on, a save whose
backup could not be written says so. Your file is saved either way. And the
recovery window now quotes how each document begins, and how it differs from
its saved file, so you can tell which piece of work is which.

---

## For people who write code

If you write code, QUILL Lite now understands it, with nothing to install and
no internet needed.

**Code completion and checking.** QUILL Lite carries the same language
servers VS Code uses, for HTML, CSS, JSON, Markdown, JavaScript, TypeScript
and Python. Type `console.lo`, press **Word Prediction** (**Ctrl+.**), and
hear "log, method". In a code file, Word Prediction offers the file's own names
with their kinds, then names from the rest of the project. **Navigate > Code >
Parameter Hints** tells you which argument you are on, and **Language
Servers...** on the same menu switches any of it off.

**A Problems pane that stays open.** Turn on **View > Problems > Show Pane**
and the problems **Check This File** (**Ctrl+Alt+/**) finds stay under the
document while you fix them. **F6** reaches the pane, Enter goes to a problem,
and Escape comes back without closing it. Quick Fix mends many problems in one
step, and **Next Problem** (**Ctrl+Alt+.**) and **Previous Problem**
(**Ctrl+Alt+,**) move between them without the list. In Markdown and HTML,
Check This File also finds skipped heading levels, pictures with no alt text,
empty or broken links and tags closed in the wrong order.

**Moving through code.** **Next Indent Change** (**Alt+Shift+PageDown**) and
**Previous Indent Change** (**Alt+Shift+PageUp**) jump to the next line whose
indentation differs and say how far in it is. **Next Block** and **Previous
Block** move a paragraph at a time, or between headings and landmarks in a web
page.

**Project tasks, in the Developer profile.** The new Developer profile, which
you choose in **Customize Features** (**Ctrl+Alt+F10**), adds a Coding area. Open a folder with **File > Open Project Folder...**, and **Do a
Project Task** asks an AI to work on the whole project. It plans, reads and
proposes changes to several files, and **Review Changes** shows each one with
line numbers; nothing is written until you accept it. **Run This Command?**
shows the exact command before it runs, **Commands Allowed in This Project...**
is your own list, kept in QUILL Lite rather than in the project, and **Edit >
Agent Work** has **Undo Last Agent Turn**, which puts every file back, and
**Stop Agent**. **Explain Last Turn** says what the agent changed and why. A
lesson, "Your first project task", is waiting in Help > Tutorials.

---

## Choosing how much QUILL Lite has

**Tools > Customize Features** (**Ctrl+Alt+F10**) has five profiles and 27
separate switches. Choose a profile and press **Save**. It changes the menus
too: what it switches off leaves its menu, and its keys stop working. Nothing is
lost. Choose another profile, or check one switch, and it comes back.

### The five profiles

- **Recommended** is for most people, and is what you start with. It keeps rich
  text, headings, bookmarks, spell check, the clipboard history, tables and
  dictation. It leaves off AI help, Scribe for Documents, autocorrect, dated
  backups, Go To Anything and coding. The menus are nearly full.
- **Everything** is for people who want every writing tool. It adds all of
  those except coding. It has the longest menus, including the full AI menu and
  Scribe for Documents, which can send text or documents online when you ask.
- **Developer** is for people who write code. It is Recommended plus Coding,
  with project items on the File, Edit, View and Tools menus. It is new in 2.0.
- **WordPad** is for letters and other formatted documents. It keeps rich text,
  headings, tables, spell check and printing. Bookmarks, line tools, the
  clipboard history, dictation, Markdown and HTML, AI help and the other writing
  tools go. The menus are about half as long as Recommended's.
- **Notepad** is for quick notes, logs and settings files. It keeps printing,
  text size and the Command Palette, and nearly all of the Format menu goes.
  The menus are about a third as long as Recommended's.

### Four new switches

**Tables**, **Inline notes and highlighted passages**, **Code tools and
folding** and **Sharing to Mastodon, blogs and Ghost** used to be in every
profile, with no way to turn them off. Now each has its own switch. All four are
on in Recommended, Everything and Developer. WordPad keeps only Tables, and
Notepad turns all four off. Snippets now goes with the clip library, Word
Prediction with the dictionary, and Replace Jobs with Matches.

**Already using Notepad or WordPad?** The four new switches start on for you.
Choose the profile again and press **Save** to get the shorter menus. Snippets,
Word Prediction and Replace Jobs leave at once, because their areas are off in
those profiles.

### The AI agreement is easier to reach

While AI help is off, the agreement is one item on the Tools menu: **Tools > AI
Privacy Agreement...** (**Ctrl+Alt+Shift+K**). It used to be two submenus down.

Chapter 11 of the user guide, "Making QUILL Lite yours", lists what each profile
keeps and removes.

---

## Menus, help and the Command Palette

**The Command Palette** (**Ctrl+Shift+P**) is now in every profile, WordPad
and Notepad included, first on the Tools menu where QUILL keeps it. Type part
of a command's name and press Enter. It reaches every command, plus what the
menus build as you work, such as each open window and recent file, and it
reads each command's key beside it, which is a lovely way to learn keys.

**Find a setting.** Preferences (**Ctrl+,**) has a **Find a setting** box at
the top. Type a word, press **Down** to reach the matches, and press **Enter**
on one to go straight to it. Quill Radio and QUILL Cast have the same box.

**A full menu bar, even with nothing open.** Close the last document and the
window still has File, Tools and Help, and QUILL Lite says once how to begin.

**What's New and the guide.** **Help > What's New** opens the short tour of
this version, **Help > Changelog** opens the full list of changes, and **Open
User Guide** (**Ctrl+Shift+F1**) opens the guide, all even with no document
open. The Compact installation now includes
the documentation.

**Pinned to the taskbar, QUILL Lite opens as itself.** A QUILL Lite pinned from
its running window used to ask which QuillVille app to open, then ignore your
settings. A new pin now opens QUILL Lite properly. If you pinned it before,
unpin it and pin it again after you update.

---

## Updates and installing

### Choose Stable, Beta or Dev

New on the Help menu: **Release Channel...**. Every copy stays on **Stable**,
the finished version, unless you choose otherwise.
**Beta** gets new features a few weeks early, and **Dev** is the work in
progress, for people who like to try things first.

Arrowing through the three only explains them. If you choose Beta or Dev, a
short warning says plainly what could go wrong and how to come back, and
nothing moves until you check **I understand** and choose **Move**. Before it
moves, QUILL Lite saves a copy of your settings, keys and recent files list.
Your documents are not copied, and updates do not change them.

Coming back to Stable is safe. If Stable can read everything you have saved,
QUILL Lite offers to go straight back. If it cannot yet, QUILL Lite says so and
lets you either wait for Stable to catch up, or go back to the copy of your
settings saved when you joined.

On Beta and Dev, new versions download in the background so they are ready
when you are, and none is installed without asking. Downloads wait on a
metered connection, during Quiet Hours and while Quill Radio is recording.
Quill Radio and QUILL Cast share an engine with QUILL Lite, so an app that moves
to Beta or Dev gets its own copy of it, and the apps you leave on Stable are
never touched. That copy uses about 335 MB until your last app comes back to
Stable.

The daily update check now waits for a quiet moment: until the first minute
has passed, until you stop dictating, and until QUILL Lite is the window you
are using. If an update ever fails to start, it undoes itself, puts back the
version you had, and tells you next time. **Update History** shows everything
the updater has done.

### Making QUILL Lite your text editor

The installer is for your Windows account only, so it never asks for
administrator approval. Every install now tells Windows that QUILL Lite can
open text, Markdown, rich text, HTML and CSV files. It takes nothing over:
QUILL Lite simply shows up in **Open with**, and in Windows Settings under
Default apps, where you choose which app opens what.

In Preferences (**Ctrl+,**), under **Windows and your files**, a line tells you
what opens in place of Notepad right now. **Make QUILL Lite My Text Editor...**
explains what Windows lets an app do, then opens the Default apps page for
QUILL Lite. It works from a portable copy too. Some programs still open
Notepad by name, so there is also a check box to open QUILL Lite instead of
Notepad. It is off to begin with, and because it changes Notepad for everyone
on the computer, Windows asks for administrator approval for that one step.
Uninstalling QUILL Lite puts Notepad back.

### Smaller changes to updating

- A portable update keeps your settings where QUILL Lite looks for them, and
  portable copies now start from a folder whose name has a space in it.
- A failed update undoes itself properly.
- Settings save in the background, and a failed save still reaches you
  through Activity.
- Secure connections are checked the way Windows checks them.
- The **Licences and Notices** button in **Help > About QUILL Lite** lists the
  parts QUILL Lite is built from and their licences.

---

## Things that work better now

- **Controls speak for themselves.** QUILL Lite now gives its controls their
  spoken names the way Windows expects, so your screen reader reads them
  straight from the control.
- **Coming back with Alt+Tab** puts your focus in your document, even when
  Windows is slow about it, and leaves the Find box and menus alone.
- **Big files and network drives no longer freeze the window.** You hear
  "Opening" and the file's name, the document stays read-only until the text
  arrives, and closing the window cancels it.
- **QUILL Lite starts sooner**, because everything that is not needed for the
  first document now starts after it.
- **A newer toolkit underneath.** QUILL Lite is now built on wxPython 4.4.0,
  which draws its windows and controls. There is nothing for you to do.
- **Two copies at once** no longer undo each other's preferences.
- **Closing is tidier.** Documents sent to QUILL Lite while it closes open next
  time, and an error some people saw while exiting is gone.
- **Spell check reads only what you wrote**, skipping web addresses, email
  addresses and file paths. In code, it reads only the strings and comments.
  Suggested by Chris Nova of Mystic Access.
- **Sharp text at any display scaling**, at 150 and 200 percent and on mixed
  monitors.
- **Insert > Markdown Tag appears only in Markdown documents**, rather than
  sitting greyed out where it tells you nothing.
- **Next and Previous Heading say the heading once**, not twice.
- **Emoji no longer throw commands off.** After an emoji, Change Case, Copy,
  Find, Replace and spelling suggestions work on exactly the text you selected.
- **Bold italic stays bold italic** when Markdown becomes rich text.
- **Every Alt key in Preferences works**, because no two controls share a
  letter any more.

---

## Keys new in 2.0

| Key | What it does |
|---|---|
| **F11** | Say or Type a Command |
| **Ctrl+Alt+Shift+F1** | What Can I Say Here? |
| **Shift+F4** | Review Dictation |
| **Alt+F9** | Dictation Status |
| **Ctrl+Shift+F11** | Switch Dictation Language |
| **Ctrl+Alt+Shift+PageDown** | Start or Stop Live Transcript |
| **Ctrl+Alt+Shift+PageUp** | Dictation Context for This Document |
| **Ctrl+Shift+PageUp** | Progress |
| **Ctrl+Shift+PageDown** | Say Progress |
| **Ctrl+4** | Choose Your AI |
| **Ctrl+8** | Which AI Am I Using |
| **Ctrl+3** | Do a Document Task |
| **Ctrl+6** | Ask AI a Question |
| **Ctrl+7** | Prompt Library |
| **Ctrl+9** | Web Searches Left |
| **Shift+F7** | Thesaurus |
| **Ctrl+Alt+Shift+[** | Say Word Summary |
| **Alt+F10** | Look Up Word |
| **Ctrl+F10** | Word Explorer |
| **Ctrl+Alt+Shift+'** | Define in Context |
| **Ctrl+Alt+Shift+]** | Find the Word For |
| **Alt+Shift+;** | Dictionary Status |
| **Ctrl+Alt+T** | Insert Table |
| **Ctrl+Alt+Right** / **Ctrl+Alt+Left** | Next and Previous Cell |
| **Ctrl+Alt+Down** / **Ctrl+Alt+Up** | Cell Below and Cell Above |
| **Alt+Home** / **Alt+End** | First and Last Cell in Row |
| **Ctrl+Alt+Home** / **Ctrl+Alt+End** | First and Last Cell |
| **Ctrl+Enter** | Page Break |
| **Alt+PageDown** / **Alt+PageUp** | Next and Previous Highlighted Passage |
| **Ctrl+F2** | List Highlighted Passages |
| **Shift+F9** | Activity |
| **F9** | Repeat Last Result |
| **Alt+Shift+I** | Add Inline Note |
| **Alt+Shift+J** / **Alt+Shift+K** | Next and Previous Inline Note |
| **Alt+Shift+H** | Speak Inline Note |
| **Alt+Shift+Delete** | Delete Inline Note |
| **Alt+Shift+Enter** | List Inline Notes |
| **Ctrl+Alt+Enter** | Toggle Task Done |
| **Ctrl+Alt+Backspace** | Read-Only Guard |
| **Alt+Shift+9** | AutoCorrect Entries |
| **Ctrl+Alt+Shift+End** | Export as HTML |
| **Ctrl+Alt+Shift+Enter** | Open from Clipboard |
| **Alt+Shift+0** | Recent Documents |
| **Ctrl+Alt+Shift+F8** | Find in Open Documents |
| **Ctrl+Alt+Shift+F** | Search in Files |
| **Ctrl+Shift+R** | Replace Across Files |
| **Alt+Shift+S** | Clipboard Collector |
| **Alt+Shift+Home** | Say Clipboard |
| **Alt+Shift+End** | Append Selection to Clipboard |
| **Alt+Shift+Space** | Say Time and Date |
| **Ctrl+Shift+Space** | Say Windows Open |
| **Ctrl+Alt+Shift+Space** | Keyboard Manager, on its new key |
| **Ctrl+Alt+R** | Trim Trailing Spaces, on its new key |
| **Alt+Shift+.** | Remove Quote Marks, on its new key |
| **Ctrl+Alt+Shift+Home** | Snippets, on its new key |
| **Alt+Shift+C** | Collect Selection, on its new key |

The AI keys, AutoCorrect Entries and the AI dictionary work once AI help and
Autocorrect while typing are on in Customize Features. The rest of the AI
dictionary's keys are in the user guide and on the Tools menu. All of these
are in QUILL too, on the same keys.

---

## Where to learn more

The QUILL Lite User Guide, in the Start menu beside QUILL Lite and on **Help >
Open User Guide** (**Ctrl+Shift+F1**), covers everything here, one chapter at
a time:

- Chapter 7, "Checking your writing", for the thesaurus, Look Up and the AI
  dictionary.
- Chapter 8, "What you hear", for saving speech audio, braille, Activity and
  Repeat Last Result.
- Chapter 9, "Writing by voice", for dictation, speech models and turning a
  recording into text.
- Chapter 10, "AI help", for Choose Your AI, your own key, your ChatGPT plan,
  GitHub Copilot, Codex and document tasks. QUILL Lite's AI guide covers the
  same ground step by step.
- Chapter 11, "Making QUILL Lite yours", for the five profiles, Find a setting
  and making QUILL Lite your text editor.
- Chapter 12, "Your files, updates and QUILL for All", for release channels
  and keeping QUILL Lite up to date.
- Chapter 17, "Scribe for Documents".

**Help > Tutorials** (**Ctrl+Alt+F1**) has short lessons for the editor, for
dictation and for saving speech audio, if you would like a guided start. The
Developer profile adds one for project tasks.

If you get stuck, choose **Help > Get Help from Support** (**Ctrl+Alt+F2**),
or write to support@community-access.org. A person at Community Access reads
every message, and everything in this release is here because somebody asked.
