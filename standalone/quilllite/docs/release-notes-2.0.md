# QUILL Lite 2.0

*Version 2.0.0, the beta, November 2026. The last published version is 1.1.2.
Help > About (Alt+F1) shows the exact build you have.*

Welcome to QUILL Lite 2.0. It's the first release since 1.1.2, and it's a big
one. QUILL Lite is still the small, quick editor you know, the one that opens
in a blink and stays out of your way. But now you can talk to it, tell it what
you want in your own words, publish to your website from it, and pick which AI (artificial intelligence)
helps you, or none at all.

Here are the moments we think you'll love most. Each one has its own section
further down, with every key and every detail.

### Talk, and it writes

Press **Ctrl+F11** and just talk. Your words land in the document as you
pause, the words heard so far scroll across the status bar and your braille
display while you speak, and stopping mid-sentence never costs you the
sentence. Wander off with the cursor while a phrase is still being recognised?
It still lands where you were speaking.

Then the fun part: fix it by voice. "QUILL scratch that." "Replace Tuesday with
Wednesday." "QUILL review that", and your phrase waits in a window so you can
hear it before it goes in. Pick a dictation profile for the kind of writing
you're doing, and switch to **Spanish** with one key (**Ctrl+Shift+F11**).
Nothing you say is ever lost: a phrase that couldn't be written waits for you.

It all runs on your own computer, free. Want even more accuracy? The same speech
models VS Code uses are one download away, and QUILL Lite tells you which one
suits this computer, from our own tests on real voices. Got a voice memo, an
interview or a lecture? **Transcribe a Recording** (**Shift+F5**) writes it out
while you get on with something else. See "Dictation" and "Turn a recording
into text".

### Just say what you want

You know what you want; you just don't know where it lives. Press **F11** and
type it the way you'd say it: "make this bold", "go to line 120", "how many
words". Done. It only does what this window can do right now, it asks before
anything that closes or clears, and it's free and offline. Say yes, and Jev or
your own AI helps with the trickier requests: in our live test that took the
right answers from 154 of 232 everyday requests to 211. **What Can I Say
Here?** (**Ctrl+Alt+Shift+F1**) lists everything you can ask. See "Say or Type
a Command".

### Your AI, your choice

QUILL's free AI is still here for everyone, no account, no key. Now it has
company. **Choose Your AI** (**Ctrl+4**) lines up your ChatGPT plan, your GitHub
Copilot, Codex and your own key, each saying what it can do, who gets your text
and what it costs. **Which AI Am I Using** (**Ctrl+8**) answers in one line.
And **Do a Document Task** (**Ctrl+3**) hands Copilot, Codex or a supported
provider you chose in My own key a whole job,
asking you before every single change. See "Choose Your AI, with GitHub Copilot
and Codex" and "AI help".

### Your website, from your editor

Look after a WordPress site? Write, check and publish its pages and posts
right here. Blocks read as plain lines, Ctrl+S never publishes by accident, and
Publish checks the page the way a visitor will meet it first. **Forms** go
further: write an accessible form as plain text, hear its rules as sentences,
fill it in yourself before anyone else does, take payments with Stripe or
PayPal, then publish it, or print it in large print or braille. See
"WordPress" and "Forms".

### Word documents and PDFs, without the fuss

Word documents open and save as Word, headers and footers and all. PDFs open
as text you can read and search, with text recognition on your own computer
when a page is only a picture. See "Word documents, PDFs and other files".

### Never miss a thing

QUILL Lite now remembers everything it has told you. **Activity**
(**Shift+F9**) lists it, newest first, with what you can do about each one,
and **F9** says the last thing again. If something finishes while you're busy
elsewhere, it waits for you instead of slipping past. See "Knowing what
happened".

### The right word, and tables everywhere

A **thesaurus** (**Shift+F7**) that finds the word you're really on, a
**dictionary** (**Alt+F10**) that works without the internet, and an AI
dictionary that reads your word in its own sentence and tells you whether it's
the right one. **Insert > Table** (**Ctrl+Alt+T**) works in every kind of
document, and the arrows read a table cell by cell. See "Finding the right
word" and "Tables in every document".

### For people who write code

The language servers VS Code uses now live inside QUILL Lite. Type
`console.lo`, press **Ctrl+.**, and hear "log, method". A Problems pane lists
what's wrong as you work, and Quick Fix mends it in one step. In the new
Developer profile an AI can work on a whole folder of code, and nothing is
written until you've read it. GitHub comes along too, from signing in to a
merged pull request. See "For people who write code".

### And a lot more

Find in Open Documents searches everything at once. Spell check reads only
what you wrote, skipping web addresses and code. Ctrl+Enter is a page break, as
in Word. You can hear the clipboard without pasting it. The Command Palette
reaches every command in every profile. "Things that work better now" and
"Keys new in 2.0" have the rest.

Everything works from the keyboard and tells you how it went, the way QUILL
Lite always has.

---

## Try this first

1. Put the cursor on a word you are not happy with and press **Shift+F7**.
   Arrow through the meanings, press **Tab** to reach the words, and press
   **Enter** on one you like. It goes into your sentence in the right form.
2. On another word, press the **Applications** key. You find two new
   submenus, **Thesaurus for** that word and **Dictionary for** that word.
3. Press **Alt+F10** for **Look Up Word**. It works without the internet, and
   tells you more if you let it go online.
4. Press **Ctrl+,** for Preferences and type "spelling" in **Find a setting**.
   Press Down, then Enter, and you are on that setting.
5. Press **Shift+F9** for **Activity**, the list of everything QUILL Lite has
   told you since you opened it. Press **F9** any time to hear the last
   important thing again.

---

## If you already use QUILL Lite

Your settings, recent
files and recovered work come with you exactly as they are, and **Help >
Check for Updates** (**Ctrl+Alt+U**) offers 2.0.0 like any other update.

**If you use the portable QUILL Lite 1.1.2, update by hand this time.** In
that copy, **Install and restart now** can delete everything in its `data`
folder: your settings, keys and recovered work. The fault is in the updater
inside 1.1.2, so 2.0.0 cannot fix it for you; 2.0.0 carries a fixed one. An
installed copy is not affected. Instead of Install and restart now:

1. Close QUILL Lite.
2. Copy the `data` folder next to `QuillLite.exe` somewhere safe.
3. Download the new `QuillLite-Portable` zip and unzip it into a new folder
   next to the old one, not on top of it.
4. Copy everything from your saved `data` folder into the new folder's `data`
   folder, and choose to replace files with the same name.
5. Start the new copy, check **Help > About** and your settings, then delete
   the old folder when you are sure.

If your settings are already gone, QUILL Lite cannot bring them back; look for
a backup or your computer's File History.

Some keys have moved:

- **Tools > Keyboard Manager** is now **Ctrl+Alt+Shift+Space**. Its old key,
  Ctrl+Alt+Shift+R, shows and hides Quill Radio from anywhere, so while Quill
  Radio was running the Keyboard Manager never opened. QUILL moved its
  Keyboard Manager to the same key, so the two still match.
- **Trim Trailing Spaces** is now **Ctrl+Alt+R**, as in QUILL; **Ctrl+Alt+T** is
  Insert Table.
- **Remove Quote Marks** is now **Alt+Shift+.** (the period), and
  **Snippets** is **Ctrl+Alt+Shift+Home**.
- **Collect Selection** is now **Alt+Shift+C**; **Alt+Shift+S** is the
  clipboard collector, as in QUILL.
- **Alt+Shift+1** to **Alt+Shift+8** reopen your first eight recent files, and
  **Alt+Shift+9** is always **AutoCorrect Entries**. The ninth file is in
  **File > Recent Documents** (**Alt+Shift+0**).

---

## Dictation

Dictation is the biggest change in QUILL Lite 2.0. It keeps up with you, it
lets you fix what you said without touching the keyboard, it speaks Spanish,
and it can use the same speech models VS Code does, all on your own computer.
Everything here is in QUILL too, on the same keys.

### Dictation that keeps up with you

Dictation learned a lot this time, much of it from studying how VS Code does
it. Everything here is in QUILL too, on the same keys.

- **Hold Ctrl+F11 to talk, if you like.** Ctrl+F11 still starts dictation
  with one press and stops it with the next. If you would rather hold the keys
  down while you talk, turn on **Hold the dictation key to talk** in **More
  Dictation Settings**: say what you want and let go, and your last phrase is
  written and dictation turns off. A quick press still works either way.
- **Stopping never cuts you off.** Press or let go of Ctrl+F11 while you are
  still finishing a sentence, and that phrase is written before dictation
  stops.
- **See your words while you speak.** With Nemotron or OpenAI, the words heard
  so far show in the status bar and on a braille display as you talk, and the
  final words go in when you pause. Nothing is spoken unless you ask for it,
  so nothing talks over you. Nemotron's questions now end with a question
  mark.
- **Your words go where you started.** Move the cursor, or even switch
  windows, while a phrase is being recognised, and it still goes where you
  were speaking. You hear "Written where you started".
- **"Correct that."** With Windows speech recognition, say "correct that" to
  hear its other guesses, then "choose two" to swap one in.
- **Talk to the AI.** Press Ctrl+F11 in the AI Conversation window and ask
  out loud. Your message is sent when you pause, the reply is read aloud, and
  the microphone waits until the reading is done. Dictation uses its own
  Talking to AI settings there by itself.
- **OpenAI dictation, with your own key.** If you have your own OpenAI key,
  you can choose OpenAI as the speech engine. It is off until you choose it,
  it asks you first in plain words, and it says exactly what is sent: your
  speech goes to OpenAI and is billed to your account. You pick the model from
  OpenAI's own current list. Your computer's own engines stay the default.
- **My Dictation Instructions** tell Tidy Dictated Text (**Ctrl+F3**) how you
  like your writing: "write numbers as digits", "British spelling".
- **Kinder to an older computer.** Speech models are put away a few minutes
  after you stop dictating, giving their memory back, and an optional model
  that cannot keep up hands over to the built-in engine and tells you why.

**More Dictation Settings...** (**Alt+A** in Dictation Settings) holds the new
choices. The user guide's chapter on writing by voice has a section for each,
and there is a new lesson, "Write by talking", in **Help > Tutorials...**.

### Dictation: more you can do by voice

There is a lot more you can do just by talking now. All of it is in **Tools >
Dictation**, all of it is in QUILL too on the same keys, and five new lessons
in the "Working in a document" track of **Help > Tutorials...** walk you
through it.

- **Hear the punctuation.** When a phrase is read back, its marks are said by
  name: "Hello comma world period", whatever your screen reader's punctuation
  level. The status bar and braille still show the real characters. Uncheck
  **Say punctuation marks in the read-back** in **More Dictation Settings** to
  hear just the words.
- **Select and move by voice.** Say "select" and some words, and dictation
  selects the nearest place they appear; whatever you say next replaces them.
  "Go to", "go after", "correct", "select again", "select previous", "select
  sentence" and "select paragraph" work too. You hear where you landed, such
  as "Selected: the cat". If the words are not there, your phrase is written
  as ordinary text and you hear "Not found, written as text."
- **Snippets and clips by voice.** Say "insert snippet" and its name, "paste
  clip three", or "insert abbreviation" and the abbreviation. "Copy all",
  "copy that", "show clips" and "show snippets" work too. A snippet goes in as
  one phrase, so one "scratch that" takes it back out.
- **Letters, symbols and Markdown.** "Caps on", "all caps on" and "no space
  on" (handy for web addresses and file names). "Spell" and a word spells just
  that word, and "spell that" lets you spell out a word dictation got wrong.
  New marks for Markdown and code: backtick, code fence, tilde, vertical bar
  and caret. Start a phrase with "bullet", "numbered item", "block quote" or
  "heading two" to begin that kind of line.
- **Switch between English and Spanish** with **Ctrl+Shift+F11**, or by
  saying "switch to Spanish" and "cambiar a inglés". You hear "Español." or
  "English.", and dictation remembers your choice.
- **Live transcripts.** **Ctrl+Alt+Shift+PageDown** writes everything you say
  into a new document of its own, for a meeting, a lecture or thinking out
  loud. It keeps going while you work in another document, starts a new
  paragraph at each long pause, and can put the time at the start of each
  paragraph if you check **Time stamps in live transcripts**.
- **More time to think.** **Pause before a phrase is written** has two new
  choices, Longer (2 seconds) and Longest (3 seconds). And when a phrase stops
  on a word like "the" or "and", the next phrase carries on the same sentence
  instead of starting a new one.
- **Dictation context for each document.** **Ctrl+Alt+Shift+PageUp** lets you
  say what a document is, such as a formal letter or meeting notes, so OpenAI
  dictation and Tidy Dictated Text get your words right.
- **Dictation Status.** **Alt+F9**, also **Tools > Dictation > Dictation
  Status**, tells you what dictation is doing: on or off, the engine, the
  language, and any caps or spacing mode.
- **Dictate in other programs.** Press **Dictate in Other Programs...** in
  More Dictation Settings, and Quill Inkwell takes your settings and starts.
  Choose a key, and you can dictate into your browser, your email or any other
  program.

### Dictating in Spanish

New, and ready for you to try: you can dictate in Spanish. Open Dictation
Settings (**Alt+Shift+F6**), choose **Spanish** under **Dictation language**,
and press Enter. Or press **Ctrl+Shift+F11** to switch between English and
Spanish at any time, even while you are dictating.

- Your words come out in Spanish, accents and all, using Whisper's
  multilingual speech model. It comes with QUILL Lite, so nothing is
  downloaded.
- The commands stay in English for now. "Scratch that", "new paragraph" and
  the rest work as they always have. Spanish commands come next, once a native
  speaker has checked them.
- With automatic punctuation on, Whisper punctuates for you. Turn it off and
  you can say the Spanish words instead: "coma", "punto", "punto y coma",
  "dos puntos", "abrir interrogación", "cerrar interrogación" and more.
- The wake and stop phrases become "Quill dicta" and "deja de dictar".

QUILL has the same thing, in the same place. The user guide's "Dictating in
Spanish" has the whole list. If something comes out wrong, tell us through
**Help > Get Help from Support**. We're keen to hear how it goes.

### Better accuracy: optional speech models

Dictation works the moment you install. If you want more accuracy, you can
now download a larger model: the same local models VS Code offers for its own
dictation, plus the rest of the Whisper family.

Open Dictation Settings (**Alt+Shift+F6**) and press **Better Accuracy:
Speech Models...** (**Alt+B**). The list starts with NVIDIA's
**Nemotron 3.5 ASR Streaming** (VS Code's default), then NVIDIA's two
**Parakeet** models, **Whisper** small, base and tiny, the rest of Whisper from
base.en to large-v3, and a lighter **Moonshine base**. Each one says what it is
good for, how big it is, which languages it knows, which computers suit it and
whether yours should keep up.

- Nothing downloads until you press **Download...** and say yes to a question
  that names where it comes from, its size, its licence and where it will be
  saved. On a metered connection you are asked first.
- They are free and run on your computer's processor; no graphics card
  needed. Your voice never leaves the computer.
- A download you cancel carries on later from where it stopped, every file is
  checked before it is used, and **Remove** frees the space.
- QUILL and QUILL Lite share the models on the same computer. In a portable
  copy, models are saved inside the portable folder, so everything travels
  together.
- Moonshine stays the engine until you choose another. If a downloaded model
  goes missing, dictation tells you in one sentence and uses the built-in one.

The **Recommendation** box (**Alt+C**) names the model that suits this
computer, from our tests on real speech (see "Advice from real speech" under
"Choosing a speech engine", below). The user guide's "Better accuracy: optional speech models"
has every model's published accuracy, what we measured on real speech, and
"Nemotron or Parakeet: which should I try?".

### Shape and fix what you say

- **Dictation profiles.** Choose the kind of writing in More Dictation
  Settings: Email, Document, Markdown, Chat, Coding, Verbatim or Standard.
  Each changes pauses, filler words, punctuation and headings. Say "QUILL
  email mode" to switch, and "QUILL bold that" or "QUILL italic that" to
  format. See "Dictation profiles: the kind of writing you are doing".
- **Dictation style and fixing your corrections.** Choose Verbatim, Clean or,
  with AI help, Polished. **Fix it when I correct myself** writes only "Friday"
  for "meet on Thursday, no, Friday". It is off until you turn it on.
- **Polish when you ask, and learning from you.** With polishing allowed,
  "QUILL polish that" asks the AI once to tidy punctuation and slips. Correct
  the same word the same way twice and QUILL Lite offers to remember it; No
  is the default.
- **The command word.** Say "QUILL" before a command and it is never written:
  "QUILL scratch that". **Next Phrase Is a Dictation Command**, on the
  Dictation menu, does the same from the keyboard (F11 is Say or Type a
  Command now). The user guide's section on the command word has the details.
- **Review Dictation** (**Shift+F4**). Say "QUILL review that" to hold your
  last phrase in a window, change it by typing, dictating or asking the AI,
  then insert it as one undo step. See "Review before inserting".
- **Fix words without retyping.** "Replace Tuesday with Wednesday", "change
  that to" and "delete previous paragraph". "Correct that" now works with
  Moonshine and Whisper too, and words a correction replaced wait in Recent
  Phrases. See "Replace and change that".
- **Nothing you said is lost.** A phrase that could not be written is kept
  privately, even through a crash, until you write or discard it from
  **Recent Phrases** (**Shift+F11**). A dictation history, text only, is
  there if you turn it on.
- **Reading back more.** "read that" reads all of what last went in, and
  "read last sentence", "read last paragraph" and "read selection" are new.
  They work in a read-only document too.
- **Spell an address with pauses.** While spelling, letters join the ones
  before them, so you can pause mid-address. Say "space" for a space.
- **A Markdown link by voice** now comes out as a working link.
- **A calmer spoken preview.** Each word heard so far is said once, when the
  engine is sure of it.
- **A tick while a phrase is worked on**, if you turn it on in More Dictation
  Settings.

### Choosing a speech engine

- **Speech providers.** **Speech Providers...** in Dictation Settings lets you
  dictate with your own account at Azure, Google, Deepgram and others. You are
  asked before anything is sent. See "Speech providers: dictation with your
  own account".
- **Which model suits this computer.** Speech Models now recommends one model
  and says why. It is only advice. The user guide's new "Which engine should I
  choose?" explains the choices in plain words.
- **Advice from real speech.** We tested every dictation model on recordings
  of real people, including audiobooks no model had been trained on, and the
  recommendation now uses those results instead of a computer voice. In
  English, **NVIDIA Parakeet Unified 0.6B** got 3.2 percent of words wrong,
  against 6.5 for the built-in Moonshine. In Spanish, **NVIDIA Parakeet TDT
  0.6B v3** got 4.4 percent wrong on Google's FLEURS Spanish, against 30.5 for
  the built-in Whisper. So Speech Models now recommends:
  - Parakeet Unified for English on a computer with 8 GB of memory and four
    cores;
  - Parakeet TDT v3 for English on 8 GB with two cores, and for Spanish on
    8 GB;
  - the built-in Moonshine (English) and Whisper (Spanish) on 4 GB, or when
    little memory is free.

  A computer with 8 GB may now give dictation 1.6 GB beside your screen
  reader (it was 1 GB), and never more than is free, less half a gigabyte.
  The tiers follow the real speeds: Parakeet TDT v3, Parakeet Unified and
  Whisper base.en are now Lightweight, and Nemotron is Balanced. The user
  guide's new "How we chose: tested on real speech" has the tables, and
  "Nemotron or Parakeet: which should I try?" is rewritten: Parakeet makes
  fewer mistakes, and Nemotron is still the one that shows your words while
  you speak.
- **Switch to Recommended Model.** Speech Models has a new button beside Show
  Recommended Model: **Switch to Recommended Model** (**Alt+H**). It chooses
  the recommended model and changes nothing else. Dictation Settings then says
  "Speech engine:" and the model's name, then "Press OK to keep it." If the
  model is not on this computer yet, nothing is downloaded: you are told, and
  taken to its row so you can download it first. While a download is running,
  it asks you to wait or cancel first.
- **Free the space of a model you stopped using.** When you switch away from
  a downloaded model and press **OK** in Dictation Settings, a question
  offers to delete the old one. For example: "Now using NVIDIA Parakeet
  Unified 0.6B. Delete Whisper medium to free 946 MB?" No is the default.
  QUILL, QUILL Lite and QUILL Transcribe share the model's files, and the
  question says so. It is not asked while dictation is running or waiting for
  the wake phrase; remove the model later in Speech Models instead. **Remove**
  there now says how much space was freed, and focus goes back to the list.
- **Removed: five English-only models.** Distil-Whisper small.en, Whisper
  small.en, Distil-Whisper medium.en, Whisper medium.en and Distil-Whisper
  large-v3 are no longer in the list. On the held-out audiobooks, NVIDIA
  Parakeet Unified 0.6B got 3.2 percent of words wrong, against 3.6 to 6.3
  for these five. It was also faster on one thread, in the same or a smaller memory
  tier. Whisper base.en and every many-language Whisper size stay.

  If you were using one, dictation switches to Parakeet Unified when you
  update, if you have already downloaded it; otherwise it uses the built-in
  model. Nothing is downloaded. The next time dictation starts, you hear one
  sentence, once across every QuillVille program. For example: "Whisper
  small.en was removed in this release. Dictation now uses Parakeet Unified,
  which you already have." Or: "Whisper small.en was removed in this release,
  so dictation uses the built-in model. Parakeet Unified, in the model list,
  is more accurate."

  Your downloaded files are not deleted. They stay in
  `%LOCALAPPDATA%\QuillVille\Dictation\models` (in a portable copy,
  `data\dictation\models` inside the portable folder), in folders named
  whisper-small.en-int8, whisper-distil-small.en-int8,
  whisper-medium.en-int8, whisper-distil-medium.en-int8 and
  whisper-distil-large-v3-int8. Delete the folder to free the space.

  To choose Parakeet Unified instead, open Dictation Settings
  (**Alt+Shift+F6**), press **Better Accuracy: Speech Models...**
  (**Alt+B**), choose NVIDIA Parakeet Unified 0.6B, press **Download...**
  (**Alt+D**), then **Use for Dictation** (**Alt+U**).
- **A better Spanish model, said once.** The built-in Whisper is the only
  Spanish model that comes with QUILL Lite, and it gets about one word in four
  wrong. If your computer can run NVIDIA Parakeet TDT 0.6B v3 (in practice, 8
  GB of memory and four cores), the first time you dictate in Spanish you hear
  one sentence saying so. For example: "For Spanish, NVIDIA Parakeet TDT 0.6B
  v3 gets about 6 percent of words wrong, against 29 for the built-in model.
  It is a 670 MB download in the model list." Nothing is downloaded or
  changed. You hear it once across every QuillVille program, and a computer
  with 4 GB hears nothing. If another start sentence is due, such as a removed
  model, that one comes first and this one waits for a later start.

### Dictation and the rest of the family

- **Shared settings and words.** You can share dictation settings and your
  word list with QUILL, QUILL Transcribe and Quill Inkwell, and import or
  export My Words and Phrases (**Alt+Shift+F10**) as Markdown or CSV (comma-separated values).
- **Programs dictation never types into.** Password managers and Windows
  sign-in prompts are on the list to begin with, and you can add more. See
  "Programs dictation never types into".
- **One microphone at a time.** If QUILL Transcribe is already listening,
  Ctrl+F11 tells you instead of opening a second microphone. QUILL Transcribe
  and Quill Inkwell keep out of QUILL Lite's window.
- **QUILL Transcribe**, new in November 2026, is now in the user
  guide's list of QuillVille apps.
- **Translate a recording into English.** In Transcribe a Recording
  (**Shift+F5**), check **Translate into English** for a Spanish recording.
- **The Dictation commands guide** now ends with worked examples. The **After
  each phrase is written, give me** list has moved beside the other sounds.

### Fixed in dictation

- **"Quill dictate" is heard the way the engines write it.** Reported on
  QUILLVille: QUILL Lite loaded the chosen speech engine but never answered
  the wake phrase. The built-in engines often write it as "Quilt it take",
  "Quiltic tape" or "Quilldictate", and QUILL Lite only accepted the two
  words exactly. It now accepts a phrase that sounds like the wake phrase at
  the start of what you say, while ordinary openings such as "Will it take
  long" or "Kill it today" still do nothing; the command word and the stop
  phrase forgive in the same way. If another QuillVille program is already
  using the microphone, QUILL Lite now says once that the wake phrase is not
  being listened for, and which program has the microphone, instead of
  waiting in silence. If the wake phrase is still missed, start QUILL Lite
  with the environment variable `QUILL_DICTATION_TRACE=1`: `quill.log` then
  records what the engine heard each time, to send to support.
- **A backslash in My Words and Phrases is kept**, so a folder path reads back
  as you typed it.
- **Moonshine base hears long phrases.** It used to write nothing at all for a
  phrase longer than about eight and a half seconds. It now hears a long
  phrase in pieces and joins them. The pieces overlap by half a second, so a
  word that falls where two pieces meet is not lost.
- **Kinder to a headset.** QUILL Lite no longer writes down your screen
  reader reading back what you said, saying the same phrase twice writes it
  twice, and the sound for a written phrase is a soft tone instead of
  something that sounded like the letter "c".
- **Nemotron keeps its last word.** Short phrases no longer lose their last word. Saying "choose one" used to give you just "Choose." It now waits for a little more quiet before it finishes, the same as in QUILL.

---

## Turn a recording into text

Got a voice note, an interview or a lecture you need in writing? Press
**Shift+F5** (or **Tools > Dictation > Transcribe a Recording...**), choose the
file, and keep working while QUILL Lite listens to it in the background. It
uses the same speech engines you dictate with:

- **Any model you have.** The two built-in ones, any you downloaded in Speech
  Models, or OpenAI's with your own key. The most accurate one on your
  computer is chosen for you, and the window tells you how long the recording
  is and about how long it will take.
- **MP3, M4A, AAC, WAV, Ogg, Opus, FLAC and WMA**, read with parts of Windows
  already on your computer, so there is nothing to download.
- **A new document when it is ready.** There is no destination picker and the
  transcript is not inserted into the document you were editing. Paragraphs
  start where the recording pauses. Timestamps, like [00:01:23], are off unless
  you check Add timestamps.
- **Never in your way.** You hear the percentage at each quarter and one
  sentence when it is done. Press **Shift+F5** again to see how far it has got,
  or to stop it. Choose several files and they are done one after another.
- **A length and time estimate.** QUILL Lite reads duration from the audio
  metadata, and on Windows can use Media Foundation when another reader cannot
  determine the length.
- **Private unless you say otherwise.** With the models on your computer,
  nothing leaves it. OpenAI is never chosen for you, and asks before each
  recording is sent.

The user guide's "Transcribing an audio file" has the whole story, including
which model suits which recording.

A finished transcript is saved privately and linked from its notice in
Notifications. Open it when you are ready; it stays separate from the
document you were editing.

---

### Check a background job without losing your place

Press **Ctrl+Shift+PageDown** to hear progress while you work. Press
**Ctrl+Shift+PageUp** to open Progress. Select the job and Tab to Details.
When Pause is available, **Alt+P** holds the job at its next safe break.
**Alt+E** resumes it. **F1** explains each control. **Escape** returns
you to your work. You can reopen Progress to find a result or read how to
recover from a failure.

## Say or Type a Command

Sometimes you know exactly what you want and not where it lives. Press
**F11**, type it in your own words, such as "turn it down a bit", "go to line
120" or "make this bold", and press Enter. QUILL Lite does it.

It only does what this window can do right now. If a command is switched off
here, you hear why, and it is never swapped for the next nearest thing.
Commands that close, clear or stop something ask first. Exiting, signing in,
sending, deleting and settings are never done from a sentence, and you are
told where to find them instead. When QUILL Lite is not sure what you meant, a Did
You Mean list shows each choice with its key, so next time you can press the
key yourself. "Undo that" and "do that again" work on the box's own last
actions.

The matcher that does this is free, works offline, and keeps everything you
type on your computer. Jev and your own AI, below, are only ever asked if you
say yes.

**What Can I Say Here?** (**Ctrl+Alt+Shift+F1**, in the Help menu) lists
everything this window can do right now, menu by menu, with one way of saying
each and its key. Press Enter on one to do it. Typing "what can I say" in the
box opens it too, and "what can I say about bookmarks" narrows it down. It
replaces What Can I Do Here?, on the same key.

> **A note from QUILLBee:** Commanding and dictating never share a key.
> **F11** only ever runs commands. Dictation keeps **Ctrl+F11**.


### Jev, and your own AI, when the matcher is not sure

The first time either could help, QUILL Lite asks once, with three equal
answers: **Use Jev**, **Use My Own AI Instead**, or **Match on This Computer
Only**. Escape means Match on This Computer Only.

- **Jev** is TypeSafe's decision model. If this computer is signed in to
  QUILL's free AI, the request goes to Community Access's service, which holds
  the key and asks Jev for you; no key of your own is needed. If you stored
  your own TypeSafe key, QUILL Lite asks TypeSafe directly.
- **Only what is needed is sent:** the words you typed or said, the app's name
  and the ids of the commands this window can do right now. Never document
  text, file names, places or accounts. The service keeps counts, never what
  you typed. TypeSafe keep the requests they receive, and say they do not
  train on them.
- **Your own AI** is the one you chose in Choose Your AI (**Ctrl+4**): your
  ChatGPT plan, GitHub Copilot, Codex or your own key. With Use My Own AI
  Instead, it is asked one question, to pick one of this window's commands or
  none, and nothing goes to Jev. With Use Jev, it is the next step when Jev
  cannot answer. QUILL's free AI is never asked this question.
- **Nothing runs on a guess.** Jev's pick runs only when it is clearly sure.
  Your AI's pick runs only when it agrees with the matcher and the command is
  safe. Otherwise you get the Did You Mean list, and anything that closes,
  clears or stops something still asks first.
- **When they cannot answer**, because you are offline, a limit is reached or
  credit is spent, you hear one line, once, and the matcher carries on.

Jev was tested live on 9 November 2026: 2,883 requests with no errors, most
answers within a quarter of a second, and 211 of 232 everyday requests right
against the matcher's 154 alone. The full report is
[Jev, tested live](https://www.quillforall.org/docs/jev-live-test-2026-11-09.html).

---

## Choose Your AI, with GitHub Copilot and Codex

- **Choose Your AI** (**Ctrl+4**, Tools > AI). One window lists where your AI
  can come from: QUILL's free AI, your ChatGPT plan, your GitHub Copilot,
  Codex, or your own key. Arrow to one and press Enter to use it or sign in.
  Each row tells you whether it is in use, signed in or not set up, and one
  line says what it can do, who gets your text and what it costs. QUILL Lite
  speaks only what happened, such as "Now using My ChatGPT plan."
- **Auto is a choice, not a default.** Choose the Auto row to use a ready
  provider that supports each action. QUILL Lite says who will receive your
  request before sending; for Ollama on this computer, it says nothing leaves
  your computer. A connectivity retry for an ordinary request needs your
  confirmation and names its destination and possible provider limits or
  billing. Agent tasks are never automatically retried.
- **GitHub Copilot.** Sign in with a short code from GitHub. The code is
  spaced so your screen reader reads it one character at a time, and it is
  already on the clipboard, so you only have to paste it on GitHub's page.
  QUILL Lite includes the SDK runtime, not a Copilot subscription. GitHub
  determines account eligibility, available models, usage limits and billing;
  QUILL Lite does not provide free Copilot usage.
- **Codex** uses the same sign-in as your ChatGPT plan, so once you are signed
  in it is one key away.
- **Which AI Am I Using** (**Ctrl+8**) tells you in one line which AI is in
  use, the model, and one thing about usage. Press it twice to open Choose
  Your AI. The status bar's AI cell says the same thing in short.
- **Usage** (**Ctrl+Alt+Shift+F9**) is one plain list with a sentence for each
  AI you have set up, saying whose count it is. No meters, no charts.
- **Do a Document Task** (**Ctrl+3**) gives GitHub Copilot or Codex a job with
  several steps, such as "Fix the heading levels, then build a table of
  contents." QUILL's own document tools ask before every change and send each
  edit through Review AI Changes, where Ctrl+Z undoes it. Copilot's own file,
  shell and web tools are off until enabled for a project. Each use still
  asks first, but vendor edits write directly to disk without Review AI
  Changes, and the shell runs with your account permissions. MCP and
  unsupported permissions are refused.
- **My own key can run multi-step tasks** through the Copilot SDK with
  OpenAI-compatible or Gemini providers, without GitHub sign-in. Your own
  provider's key, terms and billing apply.
- **Copilot options in AI Hub > Sessions** let you opt into local session
  retention, resumption and deletion; sharing enabled AI Library skills; and
  longer tasks that summarize older context. These choices start off, and
  context summaries may use additional Copilot account usage. A specifically
  selected provider never changes automatically.
- **No dead ends.** When the AI you are using cannot do something, the command
  stays where it was, its name says what it needs, and pressing it offers to
  switch instead of failing quietly. With Auto selected, it instead chooses a
  ready provider that can perform the action and announces it before sending.
- **An explicitly selected provider never switches by itself.** Sign out of the AI in use and no AI is in
  use until you choose one; the next AI command says "No AI is in use. Choose
  one." A missing key, an ended sign-in or a reached limit is said once, and
  nothing is sent anywhere else. If GitHub sign-in is unavailable or the
  bundled runtime cannot start, QUILL Lite says so and leaves the other AI
  choices available. Auto is a separate opt-in and announces its provider
  before sending.
- **Plan Options...**, beside your ChatGPT plan's row, holds Allow web search
  and Forget on This Computer. Every AI answer is text, never a chart.
- **Shared with QUILL.** Use My Own AI Key (Alt+F2) now offers Anthropic
  Claude, OpenRouter, Ollama Cloud, a custom service and Ollama on this
  computer, and your saved prompts are the same list QUILL uses. A key or a
  prompt saved in either editor works in both.

See "Choose Your AI" and "Do a Document Task" in the user guide.

---

## AI help

- **Asked before switching AI.** If your own key or ChatGPT sign-in stops
  working, QUILL Lite asks before sending anything to QUILL's free AI instead,
  and No sends nothing. See "If the AI you use is not available".
- **The AI tries again when it is busy.** A busy or timed-out answer is tried
  up to three times, quietly. See "When the AI service is busy".
- **Answers read as words.** Answers are read without Markdown symbols, so no
  "star star". What goes into your document is the answer exactly as it came.
  See "How answers are read aloud".
- **Keep some words of a change.** In Review AI Changes, **Words in this
  change** lets you drop single word edits and keep the rest. See "Keeping
  some words of a change and not others".
- **Go back over a conversation.** In the AI Conversation window, **Alt+1** to
  **Alt+0** read the newest ten messages, **Messages...** lists them all, and
  **Export Conversation...** saves it as a Word document or text file.
  Conversations are saved as you go, and **Saved Conversations** opens one
  again. See "Going back over a conversation".
- **Prompt Library, the Chat Key and web search.** **Prompt Library**
  (**Ctrl+7**) is QUILL's library of prompts. **Ask AI a Question**
  (**Ctrl+6**) opens straight on a question. On the free AI, **Search the
  web** gives ten searches a month, and **Web Searches Left** (**Ctrl+9**) says
  how many remain. The AI Assistant can put the answer in its window, at the
  cursor, or on the clipboard, and QUILL's free service can add new tools
  without an update.

### AI help with your own key

**Use My Own AI Key** (**Alt+F2**), which used to be called Use My Own OpenAI
Key, now opens on a **Provider** list: OpenAI, Google Gemini, Anthropic
Claude, OpenRouter, Ollama Cloud, a custom OpenAI-compatible service, or Ollama
on this computer. Choose one, paste that company's key (Ollama on this
computer needs none), and everything follows your choice: where your text
goes, which models you can pick, and what they cost. QUILL Lite never guesses
from the key or the model name.

You can keep both keys saved and switch with the Provider list. With a Gemini
key, **Ask About an Image** (**Ctrl+F5**) works too, and so do the AI
dictionary and Tidy Dictated Text.

If you use your ChatGPT plan in more than one Quill app, each app now keeps
its own sign-in. Signing out of one leaves the others signed in, and **Use My
ChatGPT Subscription** (**Alt+F5**) now opens Choose Your AI on your plan's
row, ready to sign in. If your browser is already signed in to ChatGPT,
signing in here is one Allow.

---

## WordPress

If you look after a WordPress website, QUILL Lite now writes, opens, checks
and publishes its pages and posts, and looks after the site itself. It is the
WordPress area, on in the Recommended, Everything and Developer profiles.
The WordPress and Forms guide walks through every command:
https://www.quillforall.org/docs/wordpress-forms-guide.html

### Connecting your sites

- **Connect a site** with **File > WordPress > Connect a Site...**. Press
  **Get Password with My Browser**, approve QUILL on your site's own page, and
  the application password comes back by itself. On an older WordPress, the
  site shows you the password and QUILL Lite waits for you to paste it. You
  can also type the address, your username and an application password
  yourself.
- **As many sites as you look after**, self-hosted or WordPress.com.
  **Switch Site...** chooses the one you are working on, and **Sites...**
  sets the default and says which password each one uses.
- **The password is checked before it is saved**, so a wrong one is caught
  straight away, in words. It is kept in Windows Credential Manager, and
  **Sign Out This Site** takes it away on the site itself.
- **WordPress.com:** a plan that allows plugins connects with an application
  password at the site's own address. The direct WordPress.com sign-in is not
  in this build yet, and choosing it says so.

### Writing and publishing

- **Three saves, kept apart.** **Ctrl+S** saves on this computer. **Save
  Draft to Site** sends a draft nobody else can see. **Publish or Update...**
  checks the page first, for missing alternative text, vague links and
  skipped heading levels, then asks, naming the site.
- **Nobody's work is overwritten.** If someone changed the page while you
  worked, nothing is sent until you have compared the two.
- **Schedule a post, go back to an earlier version, restore from the Trash,
  and keep working offline.** Your page is autosaved every two minutes. A send
  that cannot reach the site waits, and QUILL Lite tells you when it goes
  through.
- **Open by Web Address...** opens the page you were just reading on the
  site, so you can fix one sentence.

### Blocks, made plain

A page opens as writing, not code. Paragraphs, headings, lists, pictures and
tables are plain Markdown. Buttons, columns and other blocks are short `:::`
lines you can read and type. Anything QUILL Lite cannot turn into plain text
and back exactly stays one protected line, an island, and goes back to the
site unchanged, so opening a page and sending it back never changes a block
you did not touch.

- **Edit > WordPress** has **Next Block**, **Previous Block** and **Where Am
  I**, which say each block's kind, place and first words.
- **Insert > WordPress Block...** offers every block, your site's patterns and
  WordPress.org's free patterns, each with a short form to fill in.
- **View > WordPress Blocks...** moves, duplicates, removes and groups
  blocks, one Undo step each, and **Preview Blocks** reads what your site
  makes of them.
- **Format > WordPress > Block Settings...** names the theme's colours and
  sizes and tells you the contrast of each colour.

### Pictures, sound and video

- **The Media Library** (**Tools > WordPress**) lists everything on your site.
  Enter plays a sound or video file and inserts anything else. It can say
  where a picture is used, attach it, make it the featured image, and suggest
  alternative text, which only fills the field until you save it.
- **Upload many files at once**, paste a picture straight from the clipboard,
  upload from a web address, make a smaller copy, and crop or turn a picture
  on the site into a new one. **Alt Text Review** goes through every picture
  in the page.
- **Captions, transcripts and a listening version** of a page are made on
  this computer, and a sound or video file plays straight from the site with
  Quill Media Player's keys.

### Checking the page the way a visitor meets it

- **Check This Page** runs the published page through axe-core, which comes
  with QUILL Lite, in the Edge or Chrome you already have. Each problem has a
  plain explanation and **Go to It**.
- **Check the Whole Site...** groups every problem with counts, and fixes the
  safe ones in bulk, with a preview, one confirmation and **Undo Site Fix**.
- **Contrast and reading level** are checked too: Palette Report tries every
  colour on every background, and Properties gives a reading-level line.
- **Visual Review...** describes what a sighted visitor sees, on a desktop and
  on a phone, and tells you what it will send to the AI first.

### Looking after the site

**Tools > WordPress** has Comments, with replies under the comment they answer
and many comments at once; Categories and Tags, as check boxes your screen
reader reads; Menus as a readable tree; Site Check, with every Site Health
test; Site Settings; and the **Manage** submenu, with Users, Application
Passwords, Plugins, Themes, Fonts, Widgets, the Site Map, Bulk Edit and Page
Order. Every window reads your role first and never offers a button the site
would refuse. Anything that changes many things asks once, naming how many,
and can be undone.

### Where the commands are, and the keys

- **Where Word keeps them.** File > WordPress for the whole page and the site;
  Insert, Format, View and Edit for what happens inside a page; Tools >
  WordPress for the checks and the site. The page commands are dimmed unless a
  WordPress page or post is in front of you.
- **The WordPress keys.** Press **Ctrl+Alt+Shift+Grave** (Grave is the key
  below Escape), then a letter. The everyday ones are in the table below; the
  rest are in the user guide, and the menus show every one.
- **Alt+F, W** opens File > WordPress, and every command is in the Command
  Palette.
- **Seven lessons** in **Help > Tutorials** take you from connecting your site
  to answering comments.

| Keys | Command |
|---|---|
| **Ctrl+Alt+Shift+Grave, O** | Open Page or Post... |
| **Ctrl+Alt+Shift+Grave, N** | New Post... |
| **Ctrl+Alt+Shift+Grave, G** | New Page... |
| **Ctrl+Alt+Shift+Grave, D** | Save Draft to Site |
| **Ctrl+Alt+Shift+Grave, P** | Publish or Update... |
| **Ctrl+Alt+Shift+Grave, K** | Check Before Publishing... |
| **Ctrl+Alt+Shift+Grave, M** | Media Library... |
| **Ctrl+Alt+Shift+Grave, S** | Switch Site... |
| **Ctrl+Alt+Shift+Grave, W** | Open by Web Address... |

QUILL has the same commands in the same places. Chapter 14 of the user guide
has the whole story.

### The WordPress key on any keyboard layout

The WordPress key, `Ctrl+Alt+Shift+Grave`, now finds the grave key by where it
sits, the key just above Tab, rather than by what it types. On a German,
French or Nordic layout that key types `^`, `²` or `§`, and the WordPress key
used to need a US layout there. Now it works on any layout, and you hear
"WordPress keys" just as before. QUILL makes the same check for its QUILL key.

---

## Forms

Write accessible forms, such as a contact form, an event sign-up or a
survey, as plain text you can read line by line. It is the Forms area, on in
the Recommended, Everything and Developer profiles. The WordPress and Forms
guide has every step:
https://www.quillforall.org/docs/wordpress-forms-guide.html

- **File > New Form...** starts from a template: a blank form, a contact form,
  event registration, membership renewal, a survey, accessibility feedback or
  volunteer sign-up.
- **The QAF form language.** Each question is a line or two of plain words:
  its type, its label and its choices. A form is saved as a `.qaf` file, and
  the same form definition is used by **QUILL Accessible Forms**, the
  WordPress plugin formerly called BITS Accessible Forms.
- **Insert > Form Field...** adds a question, **View > Form Outline...** lists
  and moves the questions, and **Format > Form Rules...** reads each rule as a
  sentence, such as "Show Company name when Type is Business."
- **Tools > Forms > Check This Form...** tells you what to fix, one sentence
  each, with Go to It.
- **Fill It In Yourself...** lets you try the form the way a visitor would,
  in each of its languages, with its rules working as you answer. Nothing is
  sent.
- **On your website,** with QUILL Accessible Forms installed: **Publish
  Form...**, **Insert Form Into Page...**, **Test on Site**, and
  **Responses...**, to read what people sent and export it to a spreadsheet
  or a Word document. Without the plugin, **Save As Web Page...** makes a
  form page that stands on its own.
- **On paper:** Save As Word Document, Save As Large Print and Save As
  Braille-Ready Text.
- **With AI, if you choose:** Draft a Form, Plain Language and Suggest
  Autofill Hints. Summarise Responses asks before it sends anything.
- **No keys of their own.** Every Forms command has its menu letters and is in
  the Command Palette. Seven lessons in **Help > Tutorials** teach it.

QUILL has the same Forms commands in the same places. Chapter 15 of the user
guide covers them.

### Taking payments with your forms

Chapter 16 of the guide is new: "Taking payments with your forms", the whole
process from what you need to going live, including what the person paying
hears with a screen reader. Insert Payment Field now names the form's amount
fields, QUILL Lite catches amounts and statement descriptors the site would
refuse before publishing, Test on Site tells you which test card to use, and
Responses say payment states in words.

### Stripe and PayPal form setup

Tools > Forms now includes Insert Payment Field, Form Payments Setup and
Verify Payment Setup, shared with QUILL. Configure fixed payments or donations,
choose Stripe and/or PayPal, and keep test mode on while checking your form.
Publishing requires matching site mode and ready providers/webhooks; Test on
Site refuses a published live-payment form. Responses show payment metadata
and include it in CSV/Word exports; Refresh Payment Status rereads the site.

Checkout needs the separately installed QAF (QUILL Accessible Forms) WordPress plugin to implement
payment contract version 1. Provider credentials, charging and webhooks stay
in WordPress. This update does not deploy that plugin or certify live checkout.

---

## Word documents, PDFs and other files

- **Edit Word documents.** A `.docx` now opens as rich text, and **Ctrl+S**
  saves it as a real Word document. Headings, lists, bold, italic, fonts,
  colours, links and tables come through, and Word still finds your headings.
  If a save would lose something, such as pictures, comments or tracked
  changes, QUILL Lite names it first and lets you read only, edit (after
  making a backup copy) or edit a copy. **Save As** has a Word document row.
  The user guide's "Word documents" has the details.
- **Other Office files open as readable text.** Excel, PowerPoint,
  OpenDocument and Word files with macros open with headings, lists and
  tables you can read, each sheet and slide named, instead of unreadable raw
  contents. **Ctrl+S** never writes over them; it offers a text file instead.
  The user guide's "Office files at a glance" sets out what happens to each
  kind.
- **Word files read better.** Numbered items read 1, 2, 3 instead of 1, 1, 1,
  equations come through as text, a Word file opened as text appears in about
  a second, and saving twice no longer turns Heading 5s into bold text or adds
  blank paragraphs.
- **Page breaks, with Word's key.** **Ctrl+Enter** (**Insert > Page Break**)
  starts a new page in a Word or Rich Text document, and the page breaks
  already in a Word file stay put when you save it. In Markdown it writes a
  page-break line that takes effect when you export.
- **Highlighted passages.** In a Word file opened as text, or a rich text
  document, **Navigate > Highlighted Passages** takes you to the
  highlighter marks. **Alt+PageDown** and **Alt+PageUp** go to the next and
  previous one and say its colour and words, and **Ctrl+F2** lists them all.
  See "Finding the highlighted passages in a Word document".
- **Read a table cell by cell.** **Navigate > Table** has QUILL's eight table
  keys: **Ctrl+Alt+Right** and **Ctrl+Alt+Left** for the next and previous
  cell, **Ctrl+Alt+Down** and **Ctrl+Alt+Up** for the cell below and above,
  **Alt+Home** and **Alt+End** for the first and last cell in the row, and
  **Ctrl+Alt+Home** and **Ctrl+Alt+End** for the first and last cell of the
  table. You hear what changed and what is there, such as "Column 3, Role:
  Lead". It works in Markdown tables, real tables in rich text and Word
  documents. See "Moving through a table".
- **QUILL Lite opens PDFs.** Press **Ctrl+O** and choose one. It opens as its
  text, page by page, and **Go To** (**Ctrl+G**) takes you to a page or to an
  entry in the PDF's own outline. A locked PDF asks for its password and never
  saves it, and QUILL Lite never writes to a PDF. When it opens, you hear which
  pages may read poorly. Page breaks are a pause, never "form feed". See
  "Opening a PDF".
- **PDFs in the portable copy.** The portable QUILL Lite now reads PDFs and
  has Windows OCR (optical character recognition) too, like the installed copy. The portable zip is about
  25 MB bigger.
- **Import / Convert Document.** **File > Import / Convert Document
  (OCR)...**, QUILL's command, turns a document, an e-book, a PDF or a picture
  of a page into a new, untitled document, so nothing you were writing is
  replaced. A scanned PDF asks before reading it with OCR on this computer.
  Nothing is uploaded. See "Importing and converting a document".
- **OCR without Tesseract.** A picture of a page is read with Windows' own OCR
  when Tesseract is not installed, instead of stopping with a message about
  installing it.

---

## Opening a document however it arrives

Copy a file in File Explorer, a path from a chat or a link from an email, then
press **Ctrl+Alt+Shift+Enter** (**File > Open from Clipboard**). QUILL Lite
opens it. **File > Open from URL...** asks before it downloads anything,
naming the website and the size, and shows you how the download is going. You
can also drag files onto the window to open them.

---

## Knowing what happened

### Activity and Repeat Last Result

**Help > Activity** (**Shift+F9**) lists everything QUILL Lite has told you
since you opened it, newest first. Each row offers what you can do about it:

- **Retry** tries the same thing again.
- **Open Folder** shows you the file in File Explorer.
- **Copy Details** copies the row, ready to paste into a message to support.

If work finishes after you closed the window that started it, the result
lands here instead of being lost. A large file you opened while you were busy
elsewhere is here too, as Opened or Could not open.

**Help > Repeat Last Result** (**F9**) says the last important thing again.
That is QUILL Lite's own last message, not the last thing your screen reader
read. Both keys do the same in QUILL, Quill Radio and QUILL Cast.

### When your settings cannot be saved

Sometimes Windows will not let QUILL Lite save your settings, perhaps because
the disk is full. Now you are told once, with the reason. Your choices keep
working for the rest of the session, the warning stays in the status bar's
Message cell, and Activity offers Retry. When a later save works, you hear
that too. Preferences no longer says "saved" when it was not.

### Sounds, speech and braille

- **A second sound scheme: VS Code Signals.** The **Scheme** list in **Tools >
  Sound Scheme...** (**Ctrl+Alt+Shift+O**) offers VS Code Signals beside
  QUILL's own Ink: the accessibility signal sounds from Visual Studio Code,
  used under the MIT licence. They play for errors, saving, printing,
  corrected words, dictation starting and stopping, and undo and redo;
  anything they have no sound for stays quiet, or is spoken instead. Choose it
  here and QUILL and the other QuillVille apps play it too. Ink stays the
  default.
- **App Sounds and Alt+Shift+M.** The **App Sounds Play On...** button in
  **Tools > Sound Scheme...** (**Ctrl+Alt+Shift+O**) chooses where QUILL Lite's
  own sounds play: the system default, none, or a sound card or headset by
  name. **Alt+Shift+M** turns QUILL Lite's sounds off and back on, and
  **Tools > App Sounds** shows a check mark while they are on. It now silences only
  the app you are in, not QUILL too. Your screen reader is never moved. See
  "Where QUILL Lite's sounds play, and turning them off".
- **If your screen reader stops, your work is saved first.** QUILL Lite
  checks that NVDA or JAWS is still running. If it stops, every document with
  unsaved changes is saved to its spare copy at once and the status bar tells
  you. QUILL Lite keeps running. There is nothing to turn on. See "If your
  screen reader stops".
- **No more braille flicker.** Messages that arrive in a quick burst, such as
  dictation's live preview, settle on your braille display instead of
  replacing each other faster than you can read. Speech is unchanged. See "On
  a braille display".

### Hear the clipboard, the time and what is open

You copied something, but did it work, and what did you get? Press
**Alt+Shift+Home** (**Edit > Clipboard > Say Clipboard**) and QUILL Lite reads
you the clipboard without pasting it. Long text is read up to its first 2,000
characters, and then you hear how many more there are. Files copied in File
Explorer are counted and named: "2 files on the clipboard: report.docx,
notes.txt". Press it twice, quickly, to hear the text spelled letter by
letter, with capitals said as "cap", or each file's full path. Press it three
times to open a read-only window titled Clipboard and read it line by line
with the arrow keys; Escape closes it. An empty clipboard says "The clipboard
is empty", and a picture says so too.

**Alt+Shift+End** (**Append Selection to Clipboard**) adds what you selected
to the end of the clipboard's text, on a new line, and tells you the total:
"Appended 5 characters to the clipboard, which now holds 11 characters".
Gather a name, an address and a phone number from three places, then paste
them once.

**Save Clipboard to File...** (Alt+E, B, F) saves the clipboard's text as a
UTF-8 file, offering a name such as "clipboard 2026-11-06 1405.txt", and
**Clear Clipboard** (Alt+E, B, B) empties it, which is worth doing after you
copy a password. Neither has a key: no chord was free in both editors, and a
key that could clear the clipboard by accident would be a trap.

Two more quick questions. **Alt+Shift+Space** (**Tools > Say Time and
Date**) says the time, "2:05 PM", and on a quick second press the date,
"Friday, November 6, 2026". **Ctrl+Shift+Space** (**Window >
Say Windows Open**, Alt+W, S) says "3 documents open", and on a quick second
press names your document windows in order, marking the one you are in
"(current)".

When support asks for your log, **Help > Copy Log** (Alt+H, L) puts this
session's `quill.log` on the clipboard as a file and as its path. Paste into an
email and it is attached; paste into a document or a form and you get where
it is.

Every press answers straight away, and a quick press is one within half a
second of the last. QUILL has all seven commands, from the same code, on the
same keys.

---

## Finding the right word

### The thesaurus

Press **Shift+F7**, the same key as in Word and QUILL, or choose
**Tools > Thesaurus**. It opens on the word you are on.

A thesaurus lists plain forms of words, *run* rather than *running*. QUILL
Lite works your word back for you, so "running" finds "run", "happier" finds
"happy" and "stopped" finds "stop", and it tells you so. Then it puts your
choice back in the form your sentence needs. Choose *sprint* for *running* and
you get *sprinting*. Choose *glad* for *Happier* and you get *More glad*,
capital letter and all.

It is the same thesaurus QUILL uses, and it comes inside QUILL Lite. Nothing
is downloaded and nothing is sent anywhere.

Want the short version without a window? **Say Word Summary**
(**Ctrl+Alt+Shift+[**) tells you what the thesaurus knows about a word: how
many meanings it has, the first few replacements, and its opposites.

### Look Up, the dictionary without AI

Press **Alt+F10**, or choose **Tools > Look Up Word**. Offline, you get
synonyms, opposites and related words from the word list inside QUILL Lite.

Check **Use online sources** and you also get definitions with examples, more
words, rhymes and a short Wikipedia summary. Only the word is sent, never your
sentence or your document, and only after you check the box. QUILL Lite
remembers your choice.

Press **Enter** on a word to put it in place of yours. **Add to Dictionary**
teaches a word to your spell checker.

### The AI dictionary

A thesaurus knows every meaning of *bank*. It cannot tell which one your
sentence means. **Tools > Dictionary** can, because it sends the word and the
sentence it is in (never the rest of your document) and answers in plain words
written to be listened to.

There are twelve questions to ask, each with a key of its own:

- **Define in Context** (**Ctrl+Alt+Shift+'**) says what the word means here.
- **Synonyms That Fit**, **Simpler Word**, **More Formal Word** and **More
  Vivid Word** offer replacements that suit this sentence.
- **Is This the Right Word?** settles affect or effect, complement or
  compliment.
- **Opposites**, **Use It in a Sentence**, **Where It Comes From**, **How to
  Say It** and **Rhymes** do just what they say.
- **Word Explorer** (**Ctrl+F10**) does them all at once.
- **Find the Word For** (**Ctrl+Alt+Shift+]**) is the other way round: you
  describe the meaning, and it suggests the word you are reaching for.

When an answer offers words, Tab to **Choices** and press Enter, or choose
**Use This Word**. It goes into your document as one step, and one Ctrl+Z
takes it back.

The AI dictionary works on any AI except the free one: your ChatGPT plan,
GitHub Copilot, Codex or your own key. It does not use QUILL's free AI service, because a dictionary gets asked many times a
day and would use up the free allowance quickly.

### Checking your word lists

**Tools > Spelling > Dictionary Status** (**Alt+Shift+;**) tells you how many
words your personal dictionary and this document's own list hold, where each
file is kept, and whether the thesaurus is there.

If you would rather not have any of this, turn off **Dictionary and
thesaurus** in **Tools > Customize Features** (**Ctrl+Alt+F10**). It is on to begin with, and off
in the WordPad and Notepad profiles.

---

## Tables in every document

The same table work as in QUILL, on the same keys.

### Making a table

- **Insert > Table...** (**Ctrl+Alt+T**, QUILL's key) asks how many columns and
  rows and whether the first row is a header, then leaves the cursor in the
  first cell. In a rich text document it makes a **real table**: a grid on
  screen, and a table to your screen reader, to Word and to WordPad, with no
  `|` characters. In Markdown and plain text it makes rows of cells divided by
  `|`; in HTML, a `<table>` whose header cells are marked for screen readers.
- A Word or RTF document's tables open as real tables too. Saved as RTF or
  Word, a table's first row is marked as the header row. Switching a rich
  document to Markdown or plain text turns its tables into `|` rows, and back.
- **Trim Trailing Spaces** moves to **Ctrl+Alt+R**, as in QUILL, to give
  Insert Table its key.

### Reading a table

- **The arrows read a table cell by cell.** Up and Down go to the cell above
  and below and say it ("Row 3: Ann"), instead of your screen reader reading
  the whole row. Right at the end of a cell and Left at its start step to the
  next or previous cell; inside a cell they move letter by letter as always.
  Down onto a table lands in its first cell and says its shape, such as
  "Table, 3 rows, 2 columns". It works the same with JAWS, NVDA and Narrator,
  with nothing to install.
- **Tab and Shift+Tab** move cell to cell, as in Word, and Tab in the last cell
  adds a row.
- A move says only what changed: the column, with its header when the table
  has a header row ("Column 3, Role: Lead"), the row, or both. With Announce
  Headings on, arrowing into a table says its shape and leaving it says "Out
  of table".

### Changing a table

- **Navigate > Table** gains **Insert Row Below**, **Insert Column Right**,
  **Delete Row**, **Delete Column** and **Tidy Table**. As in Word they have no
  keys: press **Alt+N**, then **T**. Each is one undo step. In a real table
  they keep the text in the cells, but not bold or other formatting inside
  them.
- A blank row is no longer skipped by the table keys.

---

## For people who write code

If you write code, QUILL Lite now understands it. Everything for developers
is gathered here: the language servers behind IntelliSense, Word Prediction
that knows your names, the Problems pane, checking a document, project tasks
in the Developer profile, and GitHub from the editor.

### Your code, understood

QUILL Lite now carries the language servers VS Code uses: HTML, CSS, JSON,
Markdown, JavaScript, TypeScript and Python. Press **Ctrl+.** in `console.lo`
and you hear "log, method". Check This File finds the problems a compiler
would, and does it in code files as well as Markdown and HTML. **Quick
Fix...** on a problem in the Problems pane fixes it in one step, and
**Navigate > Code > Parameter Hints** tells you which argument you're on.
It all comes in the box, it never uses the internet, and **Navigate > Code >
Language Servers...** switches any of it off.

### Word Prediction knows your code

In a code file, the list offers the file's own names with their kinds, such as
"count_words, function", instead of dictionary words, and then names from
the rest of the project.

### Word Prediction, everywhere

Press **Ctrl+.** halfway through a word and QUILL Lite offers a short list of
words and tags. Up and Down say each one, Enter puts it in, and Escape leaves
your text alone. It's QUILL's list, on QUILL's key.

### A Problems pane that stays open

Turn on **View > Problems > Show Pane** and the problems Check This File finds stay
under the document while you fix them, in every window. F6 reaches the pane,
Enter goes to a problem, and Escape comes back without closing it. Saving
checks again, and so can a pause in typing, and the pane can list every open
window's problems at once. It's QUILL's pane, shared with
QUILL.

### Moving by block and indentation, and checking a document

**Navigate > Code** is new, and it is the same submenu QUILL has, on the same keys.

**Next Block** and **Previous Block** move a paragraph at a time. In an HTML document they move between headings and landmarks such as `nav`, `main` and `footer`, which is how you skim a web page you are writing. They have no key, as in QUILL: press **Alt+N**, **C**, then **N** or **P**.

**Next Indent Change** (**Alt+Shift+PageDown**) and **Previous Indent Change** (**Alt+Shift+PageUp**) jump to the next line whose indentation differs from yours, skipping blank lines, and say how far in it is, such as "4 spaces".

**Check This File...** (**Ctrl+Alt+/**) looks through a Markdown or HTML document and lists every problem it finds, with the line and column first: a heading level that skips, a picture with no alt text, a link with no text or no address, a link to a file that is not there, a tag closed in the wrong order or never closed, or the same `id` used twice. Press Enter on one to go to it. **Next Problem** (**Ctrl+Alt+.**) and **Previous Problem** (**Ctrl+Alt+,**) go to the next or previous one without the list and say what it is. QUILL checks code and data files too.

### Project tasks, in the Developer profile

- **A Developer profile**, the fifth: Recommended plus a new **Coding** area,
  20 of the 24 areas. Coding is off in every other profile.
- **Do a Project Task.** Open a folder with **File > Open Project Folder...**
  and **Ctrl+3** works on the whole project. The AI plans, reads, and proposes
  changes to several files; **Review Changes** shows each one with line
  numbers, and nothing is written until you accept it.
- **Commands ask first.** **Run This Command?** shows the exact command, with a
  warning when QUILL Lite sees a risk. Test results come back as one sentence.
  **Commands Allowed in This Project** is your own list, kept in QUILL Lite and
  never in the project.
- **Undo Last Agent Turn** and **Stop Agent** are in **Edit > Agent Work**.
  Undo puts every file back, and refuses rather than lose an edit of yours.
- **Coach mode** has the agent teach while you type. **Explain Last Turn**
  says what it changed and why.
- **Engines:** GitHub Copilot, Codex, and on your own key Claude or Ollama on
  this computer, which is practice mode and sends nothing.
- A tutorial, *Your first project task*, appears in the Developer profile.

See "Coding: project tasks, in the Developer profile" in the user guide.

### GitHub, from the editor

#### Connecting to GitHub

Choose **File > Manage GitHub Accounts...** (**Alt+F**, then **H**) and press
**Sign In with GitHub...**. QUILL Lite puts a short code on the clipboard and
opens GitHub's page; paste the code there, approve QUILL Lite, and you're
signed in. That's all most people ever need. QUILL and QUILL Lite share the
same accounts, so signing in once covers both.

If you open the GitHub Workbench before signing in, it offers to sign you in
first, and **Continue as Guest** still opens public repositories. If you'd
rather use a personal access token, you can add one there too; the GitHub
Guide explains when you might want to.

With GitHub Workbench Mode on, a **Workbench** cell on the status bar names the
repository you're in.

Export as HTML gave up its access letter, H, to make room; **Ctrl+Alt+Shift+End**
still exports.

#### A GitHub menu, when you want one

Turn on **View > GitHub Workbench Mode** (press Alt+V, then K) and a
**GitHub** menu (Alt+G) joins the menu bar after Tools, with the GitHub rows
from the File menu in it and rows that open your inbox, your work, your
notifications, a repository's issues and pull requests, its Actions runs and
its releases in one step. Turn it off and the rows go back. It's the same menu
as QUILL's, less the rows only QUILL has. **File > Clone Repository...**
(Alt+F, then Y) is new too: it copies a repository to your computer, private
ones included, and then offers to open a file from it.

#### The GitHub Workbench

**File > GitHub Workbench...** (Alt+F, then G) opens the **GitHub
Workbench**, the one window for everything GitHub, shared with QUILL. It
replaces the GitHub Items and Explore GitHub windows, and it is a window of its
own, not a dialog, so the editor stays usable beside it.

- **A tree, a list and details,** like Outlook or File Explorer. Needs My
  Attention holds your Inbox, notifications, invitations and review requests,
  team requests included. Every repository has the same places, in the same
  order: Issues, Pull Requests, Discussions, Actions, Code, Releases,
  Projects, Security, Settings and Insights. **Ctrl+1** to **Ctrl+0** go to a
  place, **Ctrl+Shift+1** to **Ctrl+Shift+0** to a part of the repository, and
  **Alt+1** to **Alt+9** say something without moving you.
- **Alt+Enter on anything** opens its Properties: an issue, a pull request,
  a repository, a ruleset, a team. Change what GitHub lets you change, on one
  item or many at once, and **Ctrl+Z** takes it back. **Change History**
  (Ctrl+Shift+H) lists every change the Workbench made, with Undo where GitHub
  allows it.
- **It asks before it matters.** Organizing changes save at once and can be
  undone; access and settings changes show a preview in words; anything
  destructive wants its name typed. Each account has a Workbench level, Read
  Only, Organize or Full, and **Dry Run** (Ctrl+Alt+D) tries any command
  without sending it.
- **Filter on anything:** GitHub's own words in the filter box (Ctrl+E), the
  Filter Builder, Quick Filters, and Sort By and Group By on every list.
- **Pull requests:** the review outline with its one-sentence summary, the
  diff read as numbered changes, comments on a line or a range, suggestions,
  viewed files, Why Can't I Merge?, auto-merge and the merge queue, and Merge
  Selected for several at once.
- **Actions:** What Failed (Ctrl+Shift+W) in one key, Re-run Failed Jobs
  (Ctrl+Shift+F5), jobs and logs you can follow while they run, artifacts,
  caches, runners, environments and deployments, and workflows you can edit
  as plain controls.
- **Across Repositories** (Ctrl+0) reads one kind of thing from many
  repositories at once, and changes a label, tag, secret, webhook or rule by
  name everywhere, after a preview.
- **Who has access:** My Access Here, Why Can't They?, View As Role, Access
  Review, Bulk Access Changes and Access Templates, read from GitHub's own
  answers. **Compare Accounts** shows two of your accounts side by side, and
  **Act As Another Account** sends one action as another of them.
- **More than github.com:** an account can live on a GitHub Enterprise
  Server, and **Use GitHub CLI Sign-In...** adds the account `gh` already
  uses.
- **Help everywhere:** F1 on every place and control, Shift+F1 for what you
  can do here, the GitHub glossary, Search Help, and **Help > Practice on
  GitHub...** (Ctrl+Alt+P), a private repository to learn on, with ten
  lessons in **Help > Tutorials** that use it.

Reading works signed out, on any public repository. A few rows lean on
things only QUILL has, such as its local Git, and are greyed here with the
reason. When GitHub hands a log or an artifact
to another server, QUILL fetches it without your sign-in attached. The
[GitHub Guide](github-guide/lite-github-guide.html) walks through all of it in
14 chapters, and its Chapter 14 lists what differs in QUILL Lite.

#### A complete GitHub guide

QUILL Lite now ships a book on doing GitHub work with a screen reader, shared
with QUILL: [The GitHub Guide for QUILL and QUILL Lite](github-guide/lite-github-guide.html).
It covers the Workbench a place at a time, reading issues, reviewing a pull
request line by line, what failed in a workflow run, code and releases,
discussions and security, who has access, and what to do when GitHub says no,
with a keyboard reference for every window. Where QUILL Lite differs from
QUILL, a short note says so, and Chapter 14 puts every difference in one
place. It is in the user guide, after the reference
chapters.

---

## Writing and editing

- **AutoCorrect.** Check **Correct common misspellings as I type** in
  Preferences, and a space or Enter after a misspelling such as "teh" puts the
  right word in, keeping your capital letter. You hear what was corrected, and
  **Ctrl+Z** straight afterwards puts back what you typed. It is off until you
  turn it on, and never touches code, web addresses or words in capitals.
- **AutoCorrect Entries.** **Tools > AutoCorrect Entries...** lists every
  correction. Add your own, edit one, or turn off one that keeps changing a
  word you meant. See "Correcting misspellings as you type".
- **Read-Only Guard.** **Tools > Read-Only Guard** (**Ctrl+Alt+Backspace**,
  the same key as QUILL) locks a document you are only reading. Typing does
  nothing, and commands that would change it say "Document is read-only", but
  Find, Go To, bookmarks and notes still work. QUILL Lite remembers the lock
  for that file.
- **Enter keeps a Markdown list going.** In a Markdown document, Enter at the
  end of a list item starts the next one, and on an empty item ends the list.
  One **Ctrl+Z** takes it back. See "Pressing Enter in a list".
- **Hear which lines have notes.** A soft sound plays when the cursor arrives
  on a line with an inline note. Preferences lets you hear "note" or nothing
  instead. See "Hearing which lines have notes".
- **Bold italic stays bold italic.** A Markdown word written with three
  asterisks on each side now becomes bold italic in rich text, without a stray
  asterisk.
- **Emoji no longer throw commands off.** After an emoji, Change Case, Copy,
  Find, Replace and spelling suggestions now work on exactly the text you
  selected.
- **Typing a name in a list.** In Snippets and other pick-one lists, a space
  while you type a name is part of the name. Manage Abbreviations now opens
  and searches a big list at once.
- **Every Alt key in Preferences works.** No two controls share an Alt letter
  any more.

### Notes on your document

QUILL Lite now has **inline notes**, the same ones QUILL has, on the same keys.
A note is a comment on a line or a selection: a question, a reminder, or what
you think of a plan somebody sent you. They are on **Tools > Inline Notes**.

- **Alt+Shift+I** adds a note. The window shows the start of the text it is on,
  so you know you are in the right place.
- **Alt+Shift+J** and **Alt+Shift+K** move to the next and previous note, and
  **Alt+Shift+H** reads the one you are on (twice to change it).
- **Alt+Shift+Delete** deletes a note, after asking.
- **Alt+Shift+Enter** lists every note in the document. From there you can go
  to one, change or delete it, remove them all, copy them all, or save them as
  a Markdown or JSON file.

Notes are private unless you say otherwise. In a Markdown or HTML document you
can write a note **into the file** instead, as a hidden comment that anyone who
opens the file can read, including an AI assistant. That makes QUILL Lite a
good way to review a plan an AI wrote: leave your notes in it and hand the file
back. A script can then list or clear them with `QuillLite.exe --notes`.

**Snippets** moved to **Ctrl+Alt+Shift+Home** to make room for the notes on
the same keys as QUILL. Alt+Shift+I is now Add Inline Note.

### Checking off tasks

Put the cursor on a task line, such as `- [ ] Write the tests`, and press
**Ctrl+Alt+Enter** (**Format > Toggle Task Done**). The box is checked and you
hear how many tasks in the list are done. Press it again to uncheck, or select
several tasks to check them together. **Ctrl+Z** takes it back.

### A web page you can share

**File > Export as HTML...** (**Ctrl+Alt+Shift+End**) saves a copy of your
document as one web page, ready to email or put on a website. Task lists
show as check boxes. Your document stays as it was.

Equations in a Markdown document go into the page as MathML. The page shows
them without any script or internet connection, and NVDA and JAWS read them
as maths, so you can move through a fraction part by part with your screen
reader's own math commands. QUILL writes its pages the same way.

### Paste a copied file, and replace jobs you can save

Copy a file in File Explorer and press **Ctrl+V**, and usually nothing useful
happens. **Edit > Clipboard > Paste Copied Files...** (**Alt+E**, **B**, **D**) asks
what you meant: each file's text, read the way QUILL Lite opens it, so a Word
document or a PDF comes in as words, or each file's full path. Files over 5 MB,
folders and pictures are left out, and you hear which.

**Edit > Replace Jobs** (**Alt+E**, **J**) keeps find-and-replace lists you use
again and again. **Manage Replace Jobs...** makes them, step by step, each with
Regular expression and Match case, and **Run Replace Job...** runs one on the
selection or the whole document as a single change that one **Ctrl+Z** takes
back. Three are there to start with: Tidy spaces, Straighten quote marks and
Close up blank lines.

Abbreviations can ask you something now. Put `${field:Name}` in one, or
`${choice:Reminder|first|second}`, and a small form asks before the text goes
in, from Snippets or when you type the short form. And when the AI's Translate
hands your text back unchanged, you hear so rather than getting it as a
translation. QUILL has all of this from the same code.

### Document Statistics, pressed twice

View > Document Statistics (Ctrl+Shift+G) still says words, lines and
characters straight away. Press it twice quickly to hear paragraphs,
sentences, how many sentences run over 30 words, the reading time and the
reading grade as well. Select some text first and it counts just that. QUILL
says the same words on the same key.

---

## Find in Open Documents, folder search and the clipboard collector

Press **Ctrl+Alt+Shift+F8** to find and replace across every document you have open, not just the one in front of you. It searches what is in each window right now, including changes you have not saved and documents you have never saved. Find Next moves from document to document and tells you each one's name, Find All lists every match, and Replace All tells you how many it found before it changes anything, lets you undo each document on its own, and saves nothing. Afterwards, F3 keeps searching across your documents until you start an ordinary Find. QUILL has it too, on Ctrl+Shift+F10. Thanks to Chris Nova for asking.

QUILL Lite also has QUILL's folder search now: **Search in Files** (**Ctrl+Alt+Shift+F**) and **Replace Across Files** (**Ctrl+Shift+R**), on the **Edit** menu itself, just below **Replace...** and Find in Open Documents. They search, or change, every file in a folder without opening them, and Replace Across Files shows you every change and asks first. **Edit > Matches** keeps All Matches and Count Occurrences, the two about the document in front of you.

And QUILL Lite now has QUILL's **clipboard collector**. Press **Alt+Shift+S** in a window and everything you copy, in any program, lands at the end of it, until you press **Alt+Shift+S** again. Collect Selection, which used that key, is now on **Alt+Shift+C**.

### Your recent documents, one key away

New: press **Alt+Shift+0** (or choose **File > Recent Documents...**) to see
every document you opened recently, newest first, and press Enter on the one
you want. The list was always there, under **File > Open Recent**, but it was
easy to miss. Now it has a key and a window of its own.

- **Pin** the documents you come back to, and they stay at the top however many
  others you open.
- **Remove from List** takes one off. The file is not touched.
- **Open Containing Folder** shows the file in File Explorer.
- **Clear Unpinned...** empties the list after asking. Pinned documents stay.
- Choose how many documents to remember, from 1 to 50, and whether files
  deleted from this computer drop off by themselves.

**Alt+Shift+1** to **Alt+Shift+8** reopen the first eight straight away,
and pinned documents now come first there too. QUILL has the same window on
the same key, and the same quick keys on its Open Recent menu. The user
guide's "Opening something you worked on recently" has the details.

---

## Searches that say more

The lists you narrow by typing now understand a small query, the same one QUILL
uses, from the same code:

- **`&` needs both words**, and two words side by side mean the same:
  `#budget & 2026`.
- **`|` takes either:** `#introduction | summary` lists both kinds of heading.
- **`!` leaves a word out:** `#chapter !draft` skips the drafts.
- **`*` and `?` stand for letters** inside a word, any number or exactly one:
  `#chap*` finds Chapter and Chapters.
- **Double quotes match exact text**, spaces included: `#"to do"`.

`!` is read first, then `&`, then `|`. It works in Go To Anything
(**Ctrl+Alt+Shift+A**), including its `#` search for headings, in
**Insert > Markdown Tag...** (**Ctrl+Alt+I**) and **Insert > HTML Tag...**
(**Ctrl+Alt+O**), and in both lists of **Move Section To...**
(**Ctrl+Alt+Shift+F5**). The **File pattern** of Search in Files
(**Ctrl+Alt+Shift+F**) combines patterns the same way, so `*.md | *.txt`
searches both kinds of file and `* !*.bak` leaves the backups out. A search
with none of those characters works exactly as before, and F1 in any of these
search boxes gives a short reminder. Chapters 2 and 4 of the user guide have
the details.

---

## Spell check, recovery and sharp text

- **Spell check skips web addresses, email addresses, file paths and file
  names**, so `www.example.com` is no longer three misspellings. The file's
  extension picks what is read: everything in plain text, the writing but
  not the code or link addresses in Markdown, the text and the readable
  attributes in a web page or XML file, and only the strings and comments in
  code, in over sixty kinds of source and settings file from Python and
  JavaScript to PowerShell, SQL and JSON. Suggested by Chris Nova of Mystic
  Access. See "What spell check reads" in the user guide.
- **The recovery window quotes how each document begins**, so you can tell
  which piece of work is which.
- **Sharp text at any display scaling.** QUILL Lite handles each monitor's
  scaling itself, so text stays sharp at 150 and 200 percent and on mixed
  monitors. See "Text looks blurry, or a window is the wrong size".
- **A spoken name for the profile description** in Preferences.
- **The shared runtime under the hood.** Windows OCR now uses PyWinRT 4.0.3
  and the Windows SDK (software development kit) 10.0.28000.2705 projections. Reading a scanned page works
  as before; nothing new is added to OCR.
- **Licensing of the shared runtime.** The installed QUILL Lite uses the
  QuillVille Runtime, which includes PyMuPDF 1.28.2 under AGPL-3.0 through
  GLOW. QUILL Lite does not itself expose GLOW. The exact source of PyMuPDF,
  and of every other GPL part, is published with each release, and the
  portable package leaves it out. The Licences and Notices button in Help >
  About has the details.

---

## Describe Formatting names the colour

In a rich text document, **Ctrl+Shift+D** (Format > Describe Formatting at
Cursor) now names coloured text, just before any highlight: "Calibri, 11
point, red, yellow highlight". Common colours such as red, green and orange
are named exactly; any other shade is named after the nearest one, so you
hear a word rather than a number. Ordinary text says nothing about colour:
not when nobody coloured it, not when it is black, and not for the light text
the dark theme paints on the page. QUILL gives the same answer, from the same
code.

---

## Careful with your files

- An older file that is not UTF-8 now keeps every byte when you save it. Before
  2.0, five rare characters in such a file could be lost. QUILL Lite also tells
  you, once, when a file is not UTF-8.
- If an old file's letters come out wrong, **Reopen with Encoding...** in the
  File Encoding and Line Endings window (**Ctrl+Alt+E**) reads it again in the
  encoding you choose.
- If another program changed your file since you opened it, **Ctrl+S** asks
  before writing over that change.
- QUILL Lite now notices that change as it happens, not only when you save.
  If you have not touched the document, it can reload it for you, keeping
  your cursor on the same line, and tell you once. Otherwise it asks: **Keep
  Mine**, **Reload from Disk** or **Save As...**, with Keep Mine on Enter. A
  file deleted or moved away is said once, and your text stays. The settings
  are in Preferences under **When another program changes the file**, the same
  ones QUILL has. A remembered Reload never throws away unsaved edits; QUILL
  Lite asks instead.

These ideas come from **PlanCake**, a small app by Andre of Oire Software for
reviewing AI-written plans. Thank you, Andre.

### Replace all and backups you can trust

**Replace all puts in what you typed.** In Normal and Extended search, a
backslash in **Replace with** is just a backslash, so replacing with
`C:\new\reports` puts exactly that into every match. With the **Regular
expression** search mode, `\1` and `\2` still bring back the parts of the
match, and asking for a part the search does not have changes nothing and
tells you why.

**A backup that fails is said.** With timestamped backups switched on in
**Tools > Customize Features**, a save whose backup could not be written now
says "Saved notes.txt, but could not write a backup", and your braille display
shows the same. Your file is saved either way.

---

## The Command Palette, in every profile

- **Press Ctrl+Shift+P**, type part of a command's name, and press Enter. Its
  key, if it has one, is read beside it, which is a good way to learn keys.
- **Every profile has it**, WordPad and Notepad included: it is how you find
  a command when you do not know where it is.
- **It reaches everything:** every command, plus what the menus build as you
  work, such as each open window and each recent file. The WordPress and
  Forms commands, most of which have no key, are all there.
- **It is in Tools now**, first in the menu, where QUILL keeps it.

---

## Menus and help

- **Pinned to the taskbar, QUILL Lite opens as itself.** Reported on
  QUILLVille: QUILL Lite pinned to the taskbar from its running window asked
  "Several QuillVille apps are installed. Which one do you want to open?",
  and the copy it then opened ignored your settings and said its speech
  engines were not included. Windows had pinned the shared QuillVille runtime
  instead of QUILL Lite. QUILL Lite's shortcuts now carry its own taskbar
  identity, so a new pin opens QUILL Lite through its own launcher, like the
  desktop icon. An older pin still asks once which app you want, then opens
  it the same proper way. To replace an old pin, unpin it and pin QUILL Lite
  again after you update. Every QuillVille app has the same fix.
- **Help > What's New** opens the changelog in your browser. It has no key:
  press **Alt+H**, then **W**. Every QUILL family app has the same item.
- **A full menu bar with every document closed.** Close the last document and
  the window still has **File** (New, Open, Recent Documents, Reopen Last
  Session and Exit), **Tools** (Preferences, the Keyboard Manager, the Sound
  Scheme, and backing up and restoring settings) and **Help**, on the same
  keys as a document window.

### Finding a setting

Preferences (**Ctrl+,**) has a **Find a setting** box at the top. Type a word,
press **Down** to reach the matches, and press **Enter** on one to go straight
to it. **Ctrl+F** takes you back to the box. Searching never changes a
setting, and OK and Cancel work just as before. Quill Radio and QUILL Cast
have the same box in their Preferences.

### The guides, from the Help menu

**Help > Open User Guide** (Ctrl+Shift+F1, the same key as in QUILL) opens this
guide, and **Help > Open GitHub Guide** (press Alt+H, then I) opens the
[GitHub Guide](github-guide/lite-github-guide.html), both in your browser and both with
no document open as well. F1 in any GitHub window offers the GitHub Guide too.
The Compact installation now includes the documentation, and the Start menu has
a shortcut to the GitHub Guide.

---

## Updates and installing

- **A portable update keeps your settings** where QUILL Lite looks for them.
- **A failed update undoes itself properly**, and an update never asks for
  administrator approval.
- **The Beta engine's 335 MB come back** when your last app returns to Stable.
- **The user guide's menu paths are checked** against the real menus before
  each release.
- **Runs on Python 3.14.** The installer removes the older Python 3.13
  runtime once no QuillVille app on your computer uses it.
- **Settings save in the background**, and a failed save still reaches you
  through Activity.
- **Secure connections use the Windows certificate store**, checking
  certificates and host names as Windows does.
- **Installed for you alone.** The installer is current-user only and never
  asks for administrator approval.

### Choose Stable, Beta or Dev

New in this version: **Release Channel...**, on the Help menu. Every copy
stays on **Stable**, the version we check with JAWS and NVDA, unless you choose
otherwise. **Beta** gets new features a few weeks early; **Dev** is the work in
progress, for testers.

Arrowing through the three only explains them. If you choose Beta or Dev, a
short warning says plainly what could go wrong and how to come back, and
nothing moves until you check **I understand** and choose **Move**. Before it
moves, QUILL Lite saves a copy of your settings, keys and recent files list. Your documents are not copied, and updates don't change them.

Coming back to Stable is safe. If Stable can read everything you have saved,
QUILL Lite offers to go straight back. If it can't yet, QUILL Lite says so plainly and
lets you either wait for Stable to catch up (it moves you across by itself), or
go back to the copy of your settings saved when you joined. A copy of how things
are right now is saved first, so nothing is thrown away.

On Beta and Dev, QUILL Lite downloads new versions in the background so they are
ready when you are, and never installs one without asking. It waits on a
metered connection, during Quiet Hours, and while Quill Radio is recording.

Quill Radio and QUILL Cast share one engine with QUILL Lite on your computer. When one of you moves
to Beta or Dev, it gets its own copy of the engine, so the apps you leave on
Stable are never touched. That copy uses about 335 MB of disk space until your
last app comes back to Stable.

If an update ever fails to start, it undoes itself, puts back the version you
had, and tells you so the next time QUILL Lite opens. The window's **Update
History** button shows everything the updater has done.

Help > About shows a build number after the version, such as **2.0.0 (build
1)**. If a newer build is
published to your update channel without a new version number, Check for
Updates offers it to you. Uploading a testing package alone does not publish
it to an update channel.

### Making QUILL Lite your text editor

The installer is for your Windows account only. It does not offer an all-users
install or need administrator approval. The separate option below that opens
QUILL Lite whenever a program asks for Notepad changes a computer-wide setting,
so Windows still asks for administrator approval for that action.

Every QUILL Lite install now tells Windows that QUILL Lite can open text,
Markdown, rich text, HTML and CSV files. It takes nothing over. QUILL Lite
simply shows up in **Open with**, and in Windows Settings under Default apps,
where you choose which app opens what. The Custom install's checkbox for
opening .txt and .rtf files is gone, because there is nothing left to ask.

Open Preferences (**Ctrl+,**) and look under **Windows and your files**. A
line there tells you what opens in place of Notepad right now.

The **Make QUILL Lite My Text Editor...** button takes you the rest of the way.
It explains what Windows lets an app do and what you choose, then opens the
Default apps page for QUILL Lite. Choose .txt, pick QUILL Lite, and choose Set
default. It works from a portable copy too.

Some programs still open Notepad by name. If you would like QUILL Lite to open
for those as well, check **Open QUILL Lite instead of Notepad** and press OK. It
is off to begin with. It changes Notepad for everyone on the computer, so
Windows asks for administrator approval, and clearing the box puts Notepad
back. On Windows 11, QUILL Lite also shows you where to turn off the newer
Notepad's app execution alias. Uninstalling QUILL Lite puts Notepad back for
you.

QUILL for All has both of these too, in its own Settings. Only one program can
open in place of Notepad, so if QUILL already does, QUILL Lite tells you before
it takes over, and QUILL does the same.

---

## Things that work better now

- **Built on wxPython 4.3.2.** QUILL Lite now runs on wxPython 4.3.2
  (wxWidgets 3.3.4). Controls whose spoken names used to be set by a
  workaround now carry them the way Windows expects, so your screen reader
  reads them straight from the control.
- Portable copies now start from a folder whose name has a space in it.
- **Coming back with Alt+Tab** puts your focus in your document, even when
  Windows is slow about it. It leaves the Find box and menus alone.
- **Big files and network drives no longer freeze the window.** You hear
  "Opening" and the file's name, the document is read-only until the text
  arrives, and closing the window cancels it. If it cannot be read, you are
  offered Try Again.
- **Two copies at once** no longer undo each other's preferences. Each keeps
  the changes you made in it.
- **Remove Quote Marks has a key that works.** It is now **Alt+Shift+.**
  (Alt, Shift and the period), under **Edit > Lines**. Its old key was also
  the key that shows and hides QUILL from anywhere in Windows, so whenever
  QUILL was running, QUILL Lite never heard it. QUILL's Unquote Lines moved to
  the same new key.
- **Closing QUILL Lite is tidier.** Documents sent to it while it closes are
  opened next time, an update check never starts on the way out, and an error
  message some people saw while exiting is gone.
- **Insert > Markdown Tag appears only in Markdown documents.** In a plain or
  rich text document it used to sit on the menu greyed out, which told you
  nothing. Now it is not there at all, and if you press **Ctrl+Alt+I** in one
  of those documents, QUILL Lite says "Markdown tags are for Markdown
  documents." QUILL does the same.
- **Next and Previous Heading say the heading once.** In a rich document you
  used to hear it twice, "Heading 1: Two" and then "Heading 1, Two" a moment
  later. Now you hear it once. QUILL had the same echo and is fixed too.

---

## Keys new in 2.0

| Key | What it does |
|---|---|
| **Shift+F7** | Thesaurus |
| **Ctrl+Alt+Shift+[** | Say Word Summary |
| **Alt+F10** | Look Up Word |
| **Ctrl+F10** | Word Explorer |
| **Ctrl+Alt+Shift+'** | Define in Context |
| **Ctrl+Alt+Shift+]** | Find the Word For |
| **Alt+Shift+;** | Dictionary Status |
| **Alt+Shift+.** | Remove Quote Marks, on its new key |
| **Alt+Shift+0** | Recent Documents |
| **Shift+F9** | Activity |
| **F9** | Repeat Last Result |
| **Alt+Shift+I** | Add Inline Note |
| **Alt+Shift+J** / **Alt+Shift+K** | Next and Previous Inline Note |
| **Alt+Shift+H** | Speak Inline Note |
| **Alt+Shift+Delete** | Delete Inline Note |
| **Alt+Shift+Enter** | List Inline Notes |
| **Ctrl+Alt+Shift+Home** | Snippets, on its new key |
| **Ctrl+Alt+Enter** | Toggle Task Done |
| **Ctrl+Alt+Shift+End** | Export as HTML |
| **Ctrl+Alt+Shift+Enter** | Open from Clipboard |
| **Ctrl+Alt+Shift+Space** | Keyboard Manager, on its new key |
| **Ctrl+Shift+F11** | Switch Dictation Language |
| **Ctrl+Alt+Shift+PageDown** | Start or Stop Live Transcript |
| **Ctrl+Alt+Shift+PageUp** | Dictation Context for This Document |
| **Alt+F9** | Dictation Status |
| **Ctrl+Alt+Backspace** | Read-Only Guard |
| **Ctrl+Alt+T** | Insert Table |
| **Ctrl+Alt+R** | Trim Trailing Spaces, on its new key |
| **Ctrl+Alt+Right** / **Ctrl+Alt+Left** | Next and Previous Cell in a table |
| **Ctrl+Alt+Down** / **Ctrl+Alt+Up** | Cell Below and Cell Above |
| **Alt+Home** / **Alt+End** | First and Last Cell in the row |
| **Ctrl+Alt+Home** / **Ctrl+Alt+End** | First and Last Cell of the table |
| **Alt+PageDown** / **Alt+PageUp** | Next and Previous Highlighted Passage |
| **Ctrl+F2** | List Highlighted Passages |
| **Alt+Shift+9** | AutoCorrect Entries |
| **Alt+Shift+S** | Clipboard Collector |
| **Ctrl+Alt+Shift+F** | Search in Files |
| **Ctrl+Shift+R** | Replace Across Files |
| **Ctrl+6** | Ask AI a Question |
| **Ctrl+7** | Prompt Library |
| **Ctrl+9** | Web Searches Left |
| **Ctrl+8** | Which AI Am I Using |
| **Ctrl+4** | Choose Your AI |
| **Ctrl+3** | Do a Document Task |
| **F11** | Say or Type a Command |
| **Shift+F4** | Review Dictation |
| **Ctrl+Enter** | Page Break |
| **Alt+Shift+Home** | Say Clipboard |
| **Alt+Shift+End** | Append Selection to Clipboard |
| **Alt+Shift+Space** | Say Time and Date |
| **Ctrl+Shift+Space** | Say Windows Open |
| **Ctrl+Alt+Shift+Grave**, then a letter | The WordPress keys |

The rest of the AI dictionary's keys are in the user guide. All of these are in
QUILL too, on the same keys.

---

## Where to learn more

The QUILL Lite User Guide, in the Start menu beside QUILL Lite, covers
everything here in fifteen chapters:

- Chapter 7, Checking your writing, for the thesaurus, Look Up and the AI
  dictionary.
- Chapter 8, What you hear, for Activity and Repeat Last Result.
- Chapter 9, Writing by voice, for holding Ctrl+F11, the live preview,
  talking to the AI and OpenAI dictation.
- Chapter 10, AI help, for Choose Your AI, your own key, your ChatGPT plan,
  GitHub Copilot, Codex and document tasks. QUILL Lite's AI guide covers the
  same ground step by step.
- Chapter 11, Making QUILL Lite yours, for Find a setting and for making
  QUILL Lite your text editor.
- Chapter 12, Your files, updates and QUILL for All, for keeping QUILL Lite
  up to date.
- Chapter 14, WordPress, and Chapter 15, Forms. The WordPress and Forms guide,
  shared with QUILL, goes further:
  https://www.quillforall.org/docs/wordpress-forms-guide.html

**Help > Tutorials** (**Ctrl+Alt+F1**) has short lessons for the editor and
for dictation, seven for WordPress, seven for Forms, and in the Developer
profile one for project tasks, if you would like a guided start.

If you get stuck, choose **Help > Get Help from Support** (**Ctrl+Alt+F2**),
or write to support@community-access.org. A person at Community Access reads
every message.

## Finding a finished job

Use **Help > Notifications...** (**Alt+H, N**) for earlier results.

While you work in the app, you hear the result once and can read it on a
braille display. In another program, you get a Windows notification. If
Windows cannot show it, the app speaks instead. Quiet Hours can hold a
background success for later. Failures always get through.

Choose a notification to read the transcript or reach the exact failed
recording or download in **Progress**. Press **Ctrl+Shift+PageUp** to open
Progress, or **Shift+F9** to review recent speech model downloads after a
restart.

## Tell Word which language you write in

Open **Preferences** with **Ctrl+,**. Press **Alt+L** for **Spelling and
document language**. Pick a language and press **OK**. A new Word file can
now tell Word and your screen reader that you wrote in French, for example.
An existing Word file keeps its own language.

You can decline the optional spelling dictionary. The Word language still
applies. Spelling may fall back to English until the dictionary is available.
For **Reload automatically**, use **Alt+A** and then **Tab**.

## Choose the sections and format for a recording

Press **Shift+F5**, then **Alt+U** for **Output and Sections**.
Open your transcript in a new document or insert it at the cursor when
you open the result. A selection stays intact. Pick a format, use existing
chapters or find them on this computer, then choose the speaker labels
and times you want to read.

## Follow one voice in a transcript

Moving between speakers and sections is faster in long transcripts.
If a saved transcript is unreadable, opening its notification gives you
one explanation. Your original stays untouched. **Open Result** opens a
copy of older jobs that have no saved destination.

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
Find speakers starts off. This editor remembers your choice. Use **Alt+H** to give the number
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
