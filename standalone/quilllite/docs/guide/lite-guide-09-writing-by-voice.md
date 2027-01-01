# Chapter 9: Writing by voice

Press **Ctrl+F11**, say a sentence, and pause. Your words should appear at the
cursor. You should hear a short, soft tone, and then your words read back.
Keep talking for as long as you like. To stop, press **Ctrl+F11** again or say
"stop dictation".

You do not have to say punctuation. The built-in engines put in full stops,
commas, question marks and capital letters for you. When you want a particular
mark, say it, like "comma" or "new paragraph". What you say always wins.

Dictation works on your own computer. There is nothing to download, nothing you
say is sent anywhere, and no recording is kept. You can choose an online speech
service with your own account instead, but that is off unless you turn it on.

If you have a recording to turn into text, go to "Transcribing an audio file".
If something is not working, go to "When something goes wrong".

## Getting started

### Your first dictation, step by step

1. Put the cursor where you want the words to go. If you select some text
   first, the first thing you say replaces it.
2. Press **Ctrl+F11**. You should hear two rising tones and "Dictation on". The
   first time after you open QUILL Lite, this takes a second or two.
3. Say a sentence the way you would say it to a friend.
4. Pause. You should hear the soft tone, and then your words read back.
5. Say the next sentence. You do not need to press anything in between.
6. When you are finished, press **Ctrl+F11**, or say "stop dictation". You
   should hear two falling tones and "Dictation off".

If you hear a low double tone, something went wrong, and QUILL Lite says what to
do. If you hear nothing at all after you speak, press **Alt+F9**, which says
whether dictation is on, and then see "If it keeps mishearing you".

Your words are written once you have been quiet for a little under a second.
If a pause splits a sentence, QUILL Lite tries to join the two parts again. If
you often stop to think, make the pause longer; see "Longer pauses, and
sentences you finish later".

### Holding Ctrl+F11 to talk

You can hold the key while you talk, like the button on a walkie-talkie. Turn on
**Hold the dictation key to talk; a quick press still turns it on and off** in
**More Dictation Settings**. Then:

1. Put the cursor where you want the words.
2. Press **Ctrl+F11** and keep it held down. You should hear "Dictation on".
3. Say what you want to say.
4. Let go. Your last phrase is written, and you should hear "Dictation off".

A quick press still works as before: dictation stays on until you press
**Ctrl+F11** again. Half a second or more counts as a hold.

Stopping never cuts you off. If you stop while you are finishing a sentence,
dictation writes that phrase first.

### What you hear

| When | Tones | Words |
|---|---|---|
| Dictation starts | two rising tones | "Dictation on" |
| A phrase is written | one short, soft tone | the words that were written |
| Dictation stops | two falling tones | "Dictation off" |
| Something goes wrong | a low double tone | what happened, and what to do |
| A phrase takes more than a second (only if you turn it on) | a soft tick once a second | "Still working on that phrase", once a session, after four seconds |

You can change any of these in **Dictation Settings**, and you can change or
silence any tone in **Tools > Sound Scheme**. Two things always speak, though:
a problem, and the answer to a command you gave.

**The tick while a phrase is worked on.** A large model can take a few seconds
after you pause. To hear a soft tick while you wait, check **Tick while a phrase
is being worked on** (**Alt+R**) in **More Dictation Settings**. It starts
unchecked. If you set "After each phrase is written, give me" to nothing, there
is no tick either.

The soft tone plays only once your words are in the document. So when you hear
it, you know they arrived.

#### Hearing the punctuation that went in

When your words are read back, the punctuation is read too, by the same names
you would use to dictate it. If you say "hello comma world period", you hear
"Hello comma world period" back, and you know the comma really went in. A
sentence that ends in a question mark ends with "question mark", a quotation
starts with "open quote", and a new paragraph is read as "new paragraph". This
happens whatever punctuation level your screen reader is set to, so a full
stop the engine

A few things stay quiet because they are part of a word or a number. The
apostrophe in *don't*, the hyphen in *well-known*, and the full stop or comma
inside *3.5* or *1,000* are not read out. A web address is read the way you
would say it: *example.com* is "example dot com". When you dictate in Spanish,
the marks are read with their Spanish names, like "coma" and "punto".

Only the read-back says the names. The status bar and a braille display show
the real characters, for example "Dictated: Hello, world." If you would rather
hear the words alone, open **More Dictation Settings** and uncheck **Say
punctuation marks in the read-back** (**Alt+S**). It starts checked.

**Use headphones if you have the read-back on.** Through speakers, the
microphone can hear the read-back and write it down a second time. If you use
speakers, set "After each phrase is written, give me" to a sound only.

### Choosing a speech engine

You do not have to choose one. Dictation starts with Moonshine, which is built
in. To change it, open **Dictation Settings** (**Alt+Shift+F6**). Focus is on
**Speech engine**. Arrow to one and press **Enter**.

| Engine | What it is like |
|---|---|
| **Moonshine** (the one it starts with) | Built in. The quickest, and puts in punctuation for you. English only: when the dictation language is Spanish, the built-in Whisper listens instead. |
| **Whisper** | Built in. Puts in punctuation for you, and is a little slower. Try it if Moonshine often mishears your voice or your microphone. English and Spanish. |
| **Windows speech recognition** | Windows' own recogniser. It does not add punctuation, so you say every mark. It can use any speech language you have installed in Windows. |
| **Windows voice typing (Windows+H)** | Opens Windows' own voice typing panel. Windows does the listening and the typing, so the commands, tones, read-back and wake phrase in this chapter do not apply. |
| **A model you downloaded** | Listed with "(downloaded)" after the name. Stays on your computer. See "Better accuracy: optional speech models". |
| **OpenAI** (only with your own key) | Sends your speech to OpenAI. See "OpenAI dictation, with your own key". |
| **A speech provider** (only with your own account) | Sends your speech to that company. See "Speech providers: dictation with your own account". |

### Which engine should I choose?

**Start with Moonshine, and change only if you have a reason.** It is the
quickest, it needs no download, and your voice never leaves the computer.

Reasons to change:

- **It mishears you.** Try the built-in Whisper first. Then try a download. In
  our tests with real recordings, NVIDIA Parakeet Unified 0.6B made about half
  the mistakes Moonshine did.
- **You dictate in Spanish.** The built-in Whisper got more than one word in
  four wrong in our tests. With 8 GB of memory, Parakeet Ultra 0.6B is well
  worth the download.
- **You want to follow your words while you talk.** NVIDIA Nemotron shows them
  in the status bar and on a braille display as you speak.

Reasons to stay with a built-in engine: a computer with 4 GB of memory, a
computer running on battery, or a screen reader that must never slow down.

**Let QUILL Lite recommend one:**

1. Open **Dictation Settings** (**Alt+Shift+F6**).
2. Tab to **Recommended for this computer**. It names the model that suits this
   computer and your dictation language, and says why.
3. If it names a model you do not have, follow the steps in "Better accuracy:
   optional speech models".

This is only advice. QUILL Lite never changes your engine for you, and it never
recommends a service that sends your speech away.

Press **Dictation Status** (**Alt+F9**) at any time to hear which engine and
language you are using.

### Speech providers: dictation with your own account

If you already have an account with a speech company, QUILL Lite can use it.
There are twelve: Microsoft Azure AI Speech, Google Cloud Speech-to-Text
(Chirp 3), Amazon Transcribe, Deepgram, AssemblyAI, Speechmatics, ElevenLabs
Scribe, Gladia, Rev.ai, Groq, Mistral Voxtral and IBM Watson Speech to Text. You
do not need any of them, and they are off until you choose one.

**What is sent.** Each phrase you say goes to that company over an encrypted
connection. Names and terms from **My Words and Phrases** go too, where the
company accepts them. Nothing is sent while nobody is speaking, and nothing goes
through QUILL's servers. The company bills you and its own policies apply. QUILL
Lite shows no prices, so look at the company's usage page. None of this works in
Safe Mode.

**Setting one up, step by step:**

1. Open **Dictation Settings** (**Alt+Shift+F6**) and press **Speech
   Providers...** (**Alt+V**). The focus is on the **Providers** list.
2. Arrow to the company. **About this provider** says whether it shows your
   words while you speak, whether it learns your words from My Words and
   Phrases (and how many), where your speech goes, and its usage page.
3. Tab to its fields and fill them in: usually a key, sometimes a region, a
   project or an address. Press **F1** on a field to hear where that company's
   console shows it. A key is never shown again once saved; leaving a key field
   empty keeps the one already saved.
4. Press **Test Connection** (**Alt+T**). QUILL Lite asks the company about
   your account, never with your speech, and says what it answered, such as
   "Azure answered: ready, region westeurope." If something is wrong it says
   which field, such as "The key was refused. Check Key.", and puts you there.
   **Last result** keeps what it said, so you can read it again.
5. Press the Save button (Alt+S). Keys go to **Windows Credential Manager** at
   once, and are never written in QUILL Lite's settings or logs. The other
   details, such as a region, are kept when you press OK in Dictation Settings.
6. Close the page. The company is now in the **Speech engine** list, as, for
   example, "Deepgram (your own account; sends your speech to Deepgram)".
   Choose it, and a question says exactly what will be sent and to whom.
   **No** is the default: if you just press Enter, nothing is sent and you keep
   the engine you had. Choose **Yes** to agree.
7. Press **OK** in Dictation Settings, then **Ctrl+F11**, and talk.

**Remove** (**Alt+M**) forgets everything saved for that company, keys
included. To stop sending your speech, choose another engine in Dictation
Settings.

**Which ones show words while you speak.** Azure, Amazon, Deepgram,
AssemblyAI, Speechmatics, ElevenLabs, Gladia, Rev.ai and IBM Watson show the
words heard so far in the status bar and on braille. Google, Groq and Mistral
send each phrase when you pause, so with them nothing appears until you stop.

**If the connection goes.** A lost phrase is said in one sentence, for example
"Groq could not be reached. Check the internet connection.", and dictation
keeps listening. A refused key or an account with no credit left stops
dictation and says so. QUILL Lite never switches to another engine by itself.

**Limits for now.** The providers are for dictating as you talk: Transcribe a
Recording offers your computer's models and OpenAI, not these. They have not
yet been tried against every company's live accounts, so if one does not
behave, tell us with **Help > Get Help from Support**. Your agreement to each
company is kept by QUILL Lite alone, even when you share dictation settings
with the family.

### The dictation keys

Everything here is also on **Tools > Dictation**, so you can find it by
walking the menu too.

| Key | Command |
|---|---|
| **Ctrl+F11** | Dictation On (press again to stop) |
| **Alt+Shift+F6** | Dictation Settings... |
| **Shift+F11** | Recent Phrases... |
| **Alt+Shift+F10** | My Words and Phrases... |
| **Shift+F5** | Transcribe a Recording... |
| **Ctrl+Shift+PageUp** | Progress... |
| **Ctrl+Shift+F11** | Switch Dictation Language |
| **Ctrl+Alt+Shift+PageDown** | Start or Stop Live Transcript |
| **Ctrl+Alt+Shift+PageUp** | Dictation Context for This Document... |
| **Alt+F9** | Dictation Status |
| **Shift+F4** | Review Dictation... (read, change and insert the last phrase once) |
| **Ctrl+F3** | Tidy Dictated Text... (in Tools > AI) |

## Saying things

### Punctuation and layout

You can say these anywhere in a sentence:

- **Punctuation:** "period" or "full stop", "comma", "question mark",
  "exclamation point", "colon", "semicolon", "ellipsis", "apostrophe", "open
  quote" and "close quote", "open single quote" and "close single quote".
- **Brackets:** "open parenthesis" and "close parenthesis", "open bracket" and
  "close bracket", "open brace" and "close brace".
- **Joining:** "hyphen", "dash", "slash", "backslash", "underscore".
- **Symbols:** "at sign", "hash sign", "dollar sign", "percent sign",
  "ampersand", "asterisk", "plus sign", "minus sign", "equals sign".
- **Layout:** "new line" ends the line, "new paragraph" leaves a blank line,
  and "tab" or "tab key" types a tab.

QUILL Lite puts the spaces where they belong. There is no space before a
comma, one after a full stop, and none at the start of a line. The first word
of each sentence gets its capital letter. You decide what "dash" writes in
Dictation Settings: an em dash, a spaced en dash, or two hyphens.

Sometimes you want the word itself. Say **"literal"** first: "literal new line"
writes *new line*, and "literal comma" writes *comma*.

There are more marks for Markdown and code, like "backtick", "tilde" and
"vertical bar", and words that start a heading or a list item. They are in
"Letters, numbers and symbols", a little further on.

### Commands

A command works only when it is **the whole phrase**, said on its own after a
pause. If you say "delete that line of text" in the middle of a longer
sentence, it is just written as words.

**Fixing what you just said:**

| Say | What happens |
|---|---|
| "scratch that" or "delete that" | Removes the phrase you dictated last. Say it again to remove the one before. |
| "undo that" or "undo" | The same as Ctrl+Z. |
| "select that" | Selects the last phrase, so you can fix it with the keyboard. The next phrase you say replaces it. |
| "capitalize that" | Gives every word of the last phrase a capital. |
| "all caps that" | Puts the last phrase in capitals. |
| "no caps that" | Puts the last phrase in small letters. |
| "delete word" | Deletes the word before the cursor. |
| "delete sentence" | Deletes the sentence the cursor is at the end of. |
| "delete previous paragraph" | Deletes the paragraph just before the cursor. |
| "replace" the words "with" the new words | Puts the new words in place of the nearest old ones: "replace Tuesday with Wednesday". |
| "change that to" and the new words | Puts the new words in place of the phrase you dictated last. |
| "read that" or "repeat that" | Reads aloud again all of what last went in: a phrase, a whole snippet or clip, or reviewed words. |
| "read last sentence" | Reads the sentence just before the cursor, with its punctuation said. |
| "read last paragraph" or "read this paragraph" | Reads the paragraph the cursor is in. |
| "read selection" | Reads what is selected. |
| "spell that" | Selects the last phrase, and the next thing you say is spelled out letter by letter to replace it. |
| "copy that" | Copies the last phrase to the clipboard. |

**Checking your work by ear.** Say "read last sentence", "read last paragraph"
or "read selection" on its own. QUILL Lite reads that part aloud, and names each
mark when **Say punctuation marks in the read-back** is checked. For example,
after you dictate "First idea. Can you send it, please?" and pause:

- "read last sentence" says "Can you send it comma please question mark".
- "read last paragraph" says "First idea period Can you send it comma please
  question mark".
- Select "send it" with Shift and the arrow keys, then say "read selection":
  you hear "send it".

Nothing in your document changes and the cursor stays where it was, so a
read-only document can be read back too. If there is nothing to read you hear
"There is no sentence here." (or paragraph), or "Nothing is selected." In
Spanish, say "lee la última frase", "lee el último párrafo" or "lee la
selección"; "leer" works as well as "lee". In another program only "read that"
works, because dictation reads only the words it typed there.

**Moving the cursor:** "go to beginning of line", "go to end of line", "go to
top", "go to end of document", "go to start of paragraph" and "go to end of
paragraph". You can also go to, select or correct any words you can see in
your document; see "Moving and selecting by voice".

**Capitals and spaces:** "caps on" and "caps off", "all caps on" and "all caps
off", "no space on" and "no space off". See "Letters, numbers and symbols".

**Copying, clips and snippets:** "copy all", "show clips", "show snippets",
"paste clip three", "insert snippet" and a name. See "Snippets and clips by
voice".

**Dictation itself:** "start spelling" and "stop spelling" (see "Spelling a
word"), "switch to Spanish" (see "Switching between English and Spanish"),
"dictation context" and a name (see "Dictation Context for This Document"),
"what can I say" (opens the full list), and "stop dictation".

The commands that change your last phrase only work while it is still exactly
as it was written. If you have typed into it since, QUILL Lite leaves it alone
and tells you, so your own typing is never changed by mistake.

### Correct that: choosing another guess

Sometimes the engine was not sure what you said, and had a second idea. Say
**"correct that"** straight after the phrase, and you hear up to three other
guesses, numbered, for example: "1: right to Ann. 2: write two Ann. Say choose
and the number." Then say **"choose one"**, **"choose two"** or **"choose
three"**, and that guess takes the place of what was written. You should hear
"Changed to:" and the new words.

**Windows speech recognition** keeps its own other guesses. Moonshine,
Whisper and the optional models give one answer each, so with them "correct
that" asks for a **second opinion** instead: the other built-in engine listens
to your last phrase again. You should hear "Listening again with Whisper." (or
Moonshine), and a moment later both answers: "1: the whether is nice. 2: the
weather is nice. Say choose and the number." Say **"choose two"** to take the
second. If both engines heard the same words, you are told so, and nothing
changes. Whisper listens again after Moonshine, and Moonshine after Whisper or
a downloaded model.

The second opinion uses only the sound of your last phrase, kept in memory
until you say the next one: nothing is saved to disk and nothing goes over the
internet. It is not offered in Spanish, where only Whisper understands you, or
with OpenAI or a speech company. Then "correct that" tells you there is nothing
to choose from: say "scratch that" and say it again, or add a correction in
**My Words and Phrases** so it comes out right next time.

Whatever a correction replaced is not lost. It goes into **Recent Phrases**
(**Shift+F11**, **Tools > Dictation > Recent Phrases...**) marked "(before correction)", just after the corrected
words, so you can put it back with Insert Again or copy it.

To fix a word further back, say **"correct"** and the word itself, like
"correct Ann". The word is selected, and what you say next takes its place.
"Moving and selecting by voice" explains how.

### Replace and change that: fixing words without retyping them

Two commands put new words in place of old ones, so you do not have to
select anything first. Say each one at the start of a phrase.

**"replace" the words "with" the new words.** Say "replace Tuesday with
Wednesday" and the nearest "Tuesday" before the cursor becomes "Wednesday";
if there is none before the cursor, QUILL Lite looks after it. The new words take
the capital and the closing full stop of the old ones, and the cursor stays
where it was, so you can carry on dictating. You should hear "Replaced Tuesday with
Wednesday." If the words are not there, what you said is written as ordinary
text, as with "select" (you hear "Not found, written as text."; say "scratch
that" to take it away). After the command word, "QUILL replace Tuesday with
Wednesday", nothing is written when the words are not found.

**"change that to" and the new words** replaces the whole phrase you dictated
last. You said "see you Thursday." and meant Friday: say "change that to see
you Friday", and you hear "Changed to: See you Friday." The leading space, the
capital and the closing full stop stay as they were.

**"delete previous paragraph"** (or "delete last paragraph") deletes the
paragraph just before the cursor, from its start up to the cursor, with the
blank line in front of it. Say it again to delete the one before. If text is
selected, the selection is deleted instead.

Replace and change that keep what they replaced in Recent Phrases, marked
"(before correction)". "Scratch that" straight after a replace inside your last
phrase takes away the whole corrected phrase.

### Spelling a word

Some names the engine will never get right. For those, say **"start
spelling"**. Until you say **"stop spelling"**, everything you say is written
as letters:

- Say letters by name, like "bee" or "see". The phonetic alphabet works much
  better, though: alpha, bravo, charlie, delta, echo, foxtrot, golf, hotel,
  india, juliet, kilo, lima, mike, november, oscar, papa, quebec, romeo,
  sierra, tango, uniform, victor, whiskey, x-ray, yankee, zulu.
- Say "capital" before a letter for a capital, and "space" for a space.
- Numbers are written as digits: "one", "two" and so on.

For example, say "start spelling", then "capital bravo alpha delta", then
"stop spelling", and you get *Bad*. Each letter is read back as it is written,
so you hear a wrong one straight away. Say "scratch that" to take back the
last run of letters.

### Letters, numbers and symbols

Some things are not words at all: an email address, a file name, a heading
mark, a shout in capitals. This section is about writing exactly the
characters you want.

#### Spelling an email address or a web address

While you are spelling, punctuation goes in with no spaces around it, so an
address comes out whole. Say "start spelling", then "juliet alpha yankee dot
sierra mike india tango hotel at sign echo x-ray alpha mike papa lima echo dot
charlie oscar mike", then "stop spelling", and you get *jay.smith@example.com*.
Plain letter names work too ("jay", "bee", "see"), but every part must be
letters: a whole word such as "smith" is not a letter and is left out, so
"jay dot smith" writes only *j.*. Spell the word instead.

You do not have to say the address in one breath. While spelling, each phrase
joins the letters you spelled just before it, with no space: "juliet oscar", a
pause, "at sign echo x-ray", a pause, "dot charlie oscar" writes *jo@ex.co*.
Say "space" when you want a space. If you move the cursor between phrases, the
next letters start fresh, with a space in front as usual.

While you are spelling, "dot" and "point" both mean a full stop. Outside
spelling they are just words, so "the main point" stays as you said it.

Say **"all caps"** while spelling, and the letters after it are capitals until
you say **"no caps"** or the phrase ends. "All caps november alpha sierra
alpha" writes *NASA*.

#### Spelling one word, without spelling mode

For a single word, you do not need to start and stop spelling mode. Say
**"spell"** and the letters, all in one breath: "spell bravo alpha delta"
writes *bad*, and dictation carries straight on in words. This only happens
when "spell" is the first word of the phrase and the rest is letters. A
sentence like "spell it out for me" is written as words.

#### Spelling over what was just written

When the engine has just written a name wrong, say **"spell that"**. The last
phrase is selected, and the next thing you say is spelled out letter by letter
and put in its place. It works for that one next phrase only, then dictation
goes back to words. For example, you say "my friend Siobhan", it comes out
*my friend Shivon*, you say "spell that", and then "capital sierra india oscar
bravo hotel alpha november".

#### Capitals and spaces that stay on

These last until you turn them off, or until dictation stops. The Dictation
part of the status bar shows which are on, and Dictation Status (**Alt+F9**)
tells you too.

| Say | What happens |
|---|---|
| "caps on" (or "capitals on") | Every word starts with a capital: handy for a title or a name. "Caps off" stops it. |
| "all caps on" | Everything is written in capitals. "All caps off" stops it. |
| "no space on" | Words are joined with no spaces, and no automatic capitals: handy for a web address or a file name. "No space off" stops it. |

For example: say "no space on", then "my summer notes", then "no space off",
and you get *mysummernotes*. Outside spelling, "dot" is a word, so for the full
stop in a file name or an address, spell that part: "spell dot tango x-ray
tango" writes *.txt*. For a whole address, spelling mode is usually quickest.

#### Marks for Markdown and code

You can say these anywhere in a phrase:

| Say | Writes |
|---|---|
| "backtick" or "back quote" | a backtick. The first on a line opens, the next one closes, so the spaces come out right. |
| "triple backtick" or "code fence" | three backticks on a line of their own, to start or end a block of code |
| "tilde" | `~` |
| "vertical bar" or "pipe symbol" | the vertical bar, used between table columns |
| "caret" | `^` |
| "greater than sign" | `>` |
| "less than sign" | `<` |

#### Starting a heading or a list item

These count only as the **first words** of a phrase. If the cursor is not at
the start of a line, a new line comes first.

| Say first | Writes |
|---|---|
| "bullet" or "list item" | a dash and a space, starting a bulleted item |
| "numbered item" | 1, a full stop and a space |
| "block quote" | `>` and a space |
| "heading one" to "heading six" (or "heading 1" to "heading 6") | one to six # marks and a space |

So "heading two Our plans for spring" starts a level two heading, and
"bullet buy more coffee" starts a list item. In the middle of a sentence they
are ordinary words: "the heading two lines down" is written just as you said
it.

### Moving and selecting by voice

You can move around your document by saying the words you want to get to.
These work with every engine, and they are said at the **start** of a phrase,
followed by words that are already in your document.

| Say | What happens |
|---|---|
| "select" and some words | Those words are selected. What you say next replaces them. |
| "select" some words "through" some more words | Everything from the first words to the last is selected. |
| "go to" (or "go before") and some words | The cursor goes just before those words. |
| "go after" and some words | The cursor goes just after them. |
| "correct" and some words | The words are selected, and you hear "Correcting" and the words, then "Say the new words". What you say next takes their place. |
| "select again" or "select next" | The next place the same words appear. |
| "select previous" | The place before. |

And these, said on their own: "select sentence" (or "select this sentence"),
"select line", "select paragraph", "go to start of paragraph" and "go to end
of paragraph".

**Where it looks.** QUILL Lite looks first in the text before the cursor,
nearest first, because that is usually what you have just said and want to
change. If the words are not there, it looks after the cursor.

**How it matches.** Capitals, punctuation and accents do not matter, and
numbers match both ways, so "select two cats" finds *2 cats*. Your corrections
in My Words and Phrases are applied first, so a word the engine always mishears
is still found.

**What you hear.** One short sentence: "Selected: the cat", "Before the cat"
or "After the cat". If the place is three lines or more from where you were,
the line is added, like "Selected: the cat, line 40", so you know you have
travelled.

**If the words are not there.** What you said is written as ordinary text, and
you hear "Not found, written as text." Say "scratch that" to take it away. That
way a sentence that happens to start with "select" or "correct" is never lost.

The exact commands still come first: "select that" selects your last phrase,
and "go to top" goes to the top.

**A small example.** You dictate "The meeting is on Tuesday at ten." Then you
remember it moved. Say "correct Tuesday", hear "Correcting Tuesday. Say the new
words", and say "Thursday". The sentence now reads *The meeting is on Thursday
at ten.*

### Snippets and clips by voice

The things you keep for reuse can be reached by voice too: the twelve Copy
Tray slots, your snippets (the abbreviations in the **Snippets** gallery,
**Ctrl+Alt+Shift+Home**), and copying.

Said on their own:

| Say | What happens |
|---|---|
| "copy all", "copy everything" or "copy document" | Copies the whole document, the same as Copy All on the Edit menu. |
| "copy that" | Copies the phrase you dictated last. |
| "show clips", "open copy tray" or "show copy tray" | Opens **Paste from Tray** (**Ctrl+Alt+V**), so you can choose a slot. |
| "show snippets" | Opens **Snippets** (**Ctrl+Alt+Shift+Home**). |

Said at the start of a phrase, with words after:

| Say | What happens |
|---|---|
| "paste clip three" or "paste slot three" | Writes Copy Tray slot 3. Any slot from one to twelve. If the slot is empty you are told, and nothing is written. |
| "insert snippet" and a name | Writes that snippet. |
| "insert abbreviation" or "expand abbreviation" and an abbreviation | Writes what that abbreviation expands to. |

**Finding the snippet you mean.** You do not need the name exactly. Capitals,
punctuation and spaces do not matter. An exact name wins first, then a name
that starts with what you said, then a name containing your words. If several
match, you hear how many and the Snippets gallery opens so you can choose. If
none match, you hear "No snippet called" and what you said, and nothing is
written. In QUILL Lite, "insert snippet" and "insert abbreviation" both reach
the same library, so use whichever comes to mind.

**One phrase, one undo.** A snippet or a slot goes in as one dictated phrase.
**Ctrl+Z** or "scratch that" takes the whole thing back. The read-back keeps
it short: you hear "Snippet sign off" or "Pasted slot 3", not the whole text
read out.

These are commands, so they do not work while **Just write what I say** is
on.

### The full list of what you can say

While you are dictating, say **"what can I say"**. You can also press
**Dictation Commands...** in Dictation Settings. A window opens with every
phrase dictation understands, including your own phrases and your wake phrase.
Read it with the arrow keys, and press Escape to close it.

The same list is a document you can keep open beside you: the **Dictation
commands** file (dictation-commands.md), next to this guide. Near its end are
**Worked examples**, which show what you have, what you say and what you get,
and the **Limits**, including what cannot work when you dictate into another
program.

### The command word: "QUILL scratch that"

Commands work when you say them on their own, after a pause. To be sure a
command is taken as a command and never written, say the command word first:
**"QUILL scratch that"**, **"QUILL select the cat"**, **"QUILL caps on"**.
Every command in the list works this way.

- QUILL counts only as the first word after a pause, so "I told Quill about
  it" is written as words.
- If what follows is not a command, nothing is written. You should hear the error
  sound and "Not a command. Say it again, or say QUILL type that to write it."
  **"QUILL type that"** writes those words after all, once.
- To write the word itself, say **"literal QUILL"**.
- Say **"QUILL"** on its own and pause, and the next thing you say is a
  command. A short rising tone tells you it was heard.
- **"QUILL command mode"** takes commands without the word: you hear the tone
  and "Command mode", and the Dictation cell in the status bar says Command
  mode. Say **"dictation mode"** to go back. If you give no command for eight
  seconds, it ends by itself with a falling tone, and what you say next is
  written.
- **Next Phrase Is a Dictation Command**, on the Dictation menu, does the same
  without the word. Choose it, then say the command. Choose it twice for
  command mode, and once more to leave. If dictation is off, it starts
  dictation first. It has no key. **F11** is **Say or Type a Command**, which
  is for QUILL Lite's own commands.

More Dictation Settings has three choices for it:

- **Command word** (**Alt+C**). Leave it empty for none. A common word, or one
  of your own words in My Words and Phrases, cannot be the command word; you are
  told why.
- **Commands only after the command word (strict mode)** (**Alt+E**). "Scratch
  that" on its own is then written as words, and only the stop phrase works
  without the word. It starts unchecked.
- **Seconds command mode waits for a command** (**Alt+D**), from 5 to 30.

### Dictation profiles: the kind of writing you are doing

A dictation profile changes dictation for one kind of writing in one step,
instead of changing several settings each time. There are seven:

| Profile | What it changes |
|---|---|
| Standard | Nothing: your Dictation Settings as they are. Headings are written as Markdown marks. Everybody starts here. |
| Email | Removes filler words and adds punctuation. Headings, bold and italic use QUILL Lite's own formatting. |
| Document | Headings, bold and italic use QUILL Lite's own formatting. |
| Markdown | Headings, bold and italic are written as Markdown marks. |
| Chat | Removes filler words; plain text, with no heading marks. |
| Coding | Removes filler words, adds no punctuation of its own (you say every mark), and waits longer for a pause. Markdown marks. |
| Verbatim | Keeps every word you say, fillers too; plain text. |

**Choosing one.** Open Dictation Settings (**Alt+Shift+F6**), press **More Dictation
Settings...**, and choose in **Dictation profile, for the kind of writing**
(**Alt+A**). Or, while dictating, say the profile's name after the command
word: "QUILL email mode", "QUILL markdown mode", "QUILL standard mode" ("email
profile" works too). You should hear "Email profile." and the choice is kept for next
time. The status bar shows a profile other than Standard beside the dictation
modes, so a braille display shows it too.

**Lock the profile so it cannot be switched by voice** (**Alt+B**, in More
Dictation Settings) stops a spoken profile name from switching: you hear "Lock
Profile is on, so the profile stays Email." Nothing ever switches profiles on
its own.

**Profiles and the Dictation style.** While a profile other than Standard is
on, its own choice about filler words wins over the **Dictation style** in
Dictation Settings: Verbatim keeps fillers even if the style is Clean, and
Email, Chat and Coding remove them even if the style is Verbatim. A profile
never changes **Fix it when I correct myself** or polishing. Standard leaves
your style exactly as it is.

**Headings, bold and italic by voice.** "heading one" to "heading six" at the
start of a phrase, and "QUILL bold that" and "QUILL italic that" (or
"italicize that"), act on the selection, or on the phrase you dictated last.
What happens depends on the profile:

- **Markdown** and **Coding**, and **Standard** for headings: the marks are
  written. "bold that" puts two asterisks either side, "italic that" one; one
  Ctrl+Z takes it back.
- **Document** and **Email**: in a rich text document, QUILL Lite's own Heading,
  Bold and Italic commands apply the style, as if you had pressed their keys. In
  a plain text document nothing is typed for the heading, and you hear "Headings
  work in QUILL documents or the Markdown profile." Bold and italic say the same
  about themselves.
- **Chat** and **Verbatim**: "heading two" starts a new line with your words
  and nothing else, and bold and italic say "This profile writes plain text, so
  nothing was formatted."

**Example.** In a letter written as a rich text document, choose the Document
profile, then say "heading two dear Sam" and pause. "Dear Sam" goes on a line
of its own with the Heading 2 style. Select a word, say "QUILL bold that", and
it is bold.

### Review before inserting

When you want to check what you said before it goes into the document, review
it first. Your words wait in the **Review Dictation** window, and nothing goes
into the document until you insert them.

- **Say "QUILL review that"**, or press **Review Dictation** (**Shift+F4**, in
  **Tools > Dictation**), while dictating. The last phrase is taken back out of
  the document and opened in the window. Press Shift+F4 with dictation off and
  the window opens empty.
- **Read the words** with the arrow keys. They are in an ordinary text box, so
  your screen reader reads them by line, word and character, and a braille
  display shows them. Type to change them, or keep talking: while the window is
  open, what you dictate is written into it, not into the document.
- **Ask the AI to change them.** Type an instruction such as "make it shorter"
  in **Ask the AI to change it** (**Alt+K**) and press Enter, or say it after
  the command word: **"QUILL make it shorter"**, **"QUILL more formal"**,
  **"QUILL fix the grammar only"**. You should hear "Working", then what changed, in
  two sentences at most, such as "Changed next Thursday to Friday. Removed um,
  so." QUILL Lite works that out by comparing the words itself, never from the
  AI's own account, and says "Large change" when more than half the words
  changed. **Talk about it** (**Alt+A**) makes everything you say an
  instruction, without the command word.
- **Insert** (**Ctrl+Enter**, or say **"QUILL insert it"**) puts the words
  where they came from, as one step that Ctrl+Z takes back. The words as you
  said them and as they went in both go into Recent Phrases.

| Key | What it does | Say, after the command word |
|---|---|---|
| **Ctrl+Enter** | Insert the words | "insert it" |
| **Ctrl+R** | Read all the words aloud | "read it back" |
| **Ctrl+D** | Say again what the last change did | "what changed" |
| **Ctrl+Z** | Undo the AI's last change; with none, undo your typing | "undo that change" |
| **Ctrl+Shift+Z** | Back to the words exactly as you said them | "back to what I said" |
| **Escape** | Stop a request on its way; otherwise discard the words, asking first if the AI changed them | "discard it" |

Changing words with AI needs AI help switched on in Customize Features and an
AI other than the free one, as Tidy Dictated Text does; it never
uses the free service's allowance, and each change you ask for is one request.
The first time, QUILL Lite asks before anything is sent and names who receives
it; No is the default and sends nothing. Only the words in the window and your
instruction are sent, with My Dictation Instructions if you wrote any; this
document's dictation context goes too only if you check **Include this
document's dictation context with requests** (**Alt+O**). With AI off, "QUILL
review that" says "AI is off. Your words were written as you said them." and
leaves them where they were, and Shift+F4 still opens the window to edit and
insert by hand.

If you close the window with Close, or QUILL Lite closes or stops unexpectedly,
your words are kept: the next time it starts it says so, and Review Dictation
brings them back. Discard throws them away. To send everything you dictate to
the window first, turn on **Send dictation to review first** (**Alt+V**) in More
Dictation Settings.

### Polishing your dictation with AI, only when you ask

**Polish** tidies punctuation, capitals and small slips without rewording
anything. It is one request you ask for each time, it is off until you turn it
on, and it never runs by itself.

1. Open **Dictation Settings** (**Alt+Shift+F6**), press **More Dictation
   Settings...** (**Alt+A**), and check **Allow polishing my dictation with AI
   when I ask** (**Alt+G**). Press OK in both windows.
2. Dictate as usual. When you want a phrase polished, say **"QUILL polish
   that"** or "QUILL polish it". The last phrase is taken back out and opened in
   Review Dictation, and the polish request is made there. If Review Dictation
   is already open, the words in it are polished.
3. In the Review Dictation window you can also press **Polish** (**Ctrl+P**).
   The button is there only while polishing is allowed.
4. You should hear "Polishing", then what changed. Read the words, then press
   **Insert** (**Ctrl+Enter**), or take the change back with **Undo Change**
   (**Ctrl+Z**).

The AI is asked to fix punctuation, capital letters, spelling and obvious
grammar slips only, and to keep your words, meaning, order and tone. Polish
uses the same AI, account and first-time question as the rest of Review
Dictation: nothing is sent until you say yes, and only the words in the window
are sent. With AI off the Polish button is greyed out, and with polishing not
allowed "QUILL polish that" says "Polish my dictation is off" and sends nothing.

### Correcting yourself as you talk

With **Fix it when I correct myself, like Thursday, no, Friday** (**Alt+X**)
checked in Dictation Settings, QUILL Lite writes only what you meant when you
correct yourself mid-sentence:

| You say | QUILL Lite writes |
|---|---|
| meet on Thursday, no, Friday at noon | meet on Friday at noon |
| in June, no I mean July | in July |
| I have two no three cats | I have three cats |
| call me at 5, sorry, 6 | call me at 6 |
| send it to Ana, sorry, Maria (both names in My Words) | send it to Maria |

The marking words are "no", "I mean", "no I mean", "sorry" and "scratch that
word", and a correction is made only between two days, two months, two numbers
or two names from the Vocabulary list in My Words and Phrases. Anything else is
written as you said it: "no, I don't think so" and "Is it Thursday? No,
Friday." stay exactly as they are. It works on this computer with no AI, it is
off until you turn it on, and live transcripts never use it.

**Dictation style** (**Alt+Y**) sets these choices together: **Verbatim**
(every word as you say it), **Clean** (no filler words, and your corrections
fixed) or, only when AI help is on, **Polished** (Clean, plus Send dictation to
review first and Allow polishing my dictation with AI). Choosing Polished sends
nothing by itself. Change a check box yourself and the style shows **Your own
mix of the settings below**.

### Learning from your corrections

When you correct the same word the same way twice, by "correct that" and then
"choose two", or by "correct Ann" and then the new words, a window called **Add
a Correction** asks, for example, "Add a correction: Ann becomes Anne?" **No**
is the default. **Yes** adds it to the Corrections list in My Words and Phrases
(**Alt+Shift+F10**), where you can change or remove it, and the next phrase
uses it. Each pair is asked about once each time QUILL Lite runs, only words
and short phrases of up to four words are offered, and nothing is saved unless
you say yes.

## Starting and stopping with your voice

### The wake phrase

If you would rather not reach for the keyboard, you can start dictation by
voice. In Dictation Settings, turn on **Listen for the wake phrase while
dictation is off**. Then say the wake phrase to start. It is **"Quill
dictate"** unless you choose something else.

- Say the wake phrase, pause, and start talking. Or say it and carry straight
  on: "Quill dictate, dear Sam, thank you for your letter" starts dictation and
  writes *Dear Sam, thank you for your letter.*
- "Stop dictation" (or Ctrl+F11) stops writing and goes back to waiting for the
  wake phrase.
- The wake phrase only counts at the start of what you say. If you say "I told
  Quill to dictate this" while chatting, nothing starts.
- It forgives a near miss. "Quil dictate" still works.

**Choosing your own wake phrase.** Type any phrase in the **Wake phrase** box.
It needs at least two words. Pick something you would not say in passing; a
name and a verb works well. QUILL Lite will not accept a single word, so
dictation does not start by accident.

**What happens with your microphone.** While the wake phrase is on, the
microphone is open whenever QUILL Lite is the window in front. Anything it
hears that does not start with the wake phrase is dropped straight away. It is
never written, kept or sent anywhere. When you switch to another program, the
microphone closes, and dictation stops if it was running. When you come back
to QUILL Lite, it listens for the wake phrase again. It never listens while
QUILL Lite is in the background, so it will not pull you away from whatever
else you are doing. The wake phrase is off until you turn it on.

The wake phrase works with Moonshine, Whisper and Windows speech recognition.
It does not work with Windows voice typing, because Windows runs that itself.

### The stop phrase

Say **"stop dictation"** on its own, after a pause, and dictation stops. You
can add your own words too. Type them in the **Stop phrase** box in Dictation
Settings, and saying them stops dictation just the same. "Stop dictation"
keeps working either way.

- The stop phrase counts only when it is **everything you said** in that
  breath. If you say "I will stop dictation for today" in the middle of a
  paragraph, it is written down, not obeyed.
- Like the wake phrase, it forgives a near miss, and it needs at least two
  words so ordinary talk does not stop you by accident.
- With the wake phrase on, stopping takes you back to listening for the wake
  phrase. That way you can start and stop without touching the keyboard at
  all.

## Making dictation fit you

### Your own words and phrases

You can teach dictation the words you use. Press **Alt+Shift+F10**
(**Tools > Dictation > My Words and Phrases...**), or press the **My Words and
Phrases...** button in Dictation Settings. A window lists everything you have
taught it, one line each. Whatever you change is used from your very next
phrase. There are three kinds:

- **Words.** Names, jargon and acronyms, spelled the way you want them. When
  the engine writes something that sounds or looks close, it is fixed to your
  spelling. Add *Tucson*, and "tuxon" becomes *Tucson*. **Add Word...** asks
  for the word.
- **Phrases.** Something short you say that writes something longer. **Add
  Phrase...** asks what you will say (*my email address*) and what it should
  write (your address). Press Enter in the second box for a new line, so a
  signature can be two lines.
- **Corrections.** Something the engine keeps getting wrong, and what to write
  instead. **Add Correction...** asks what it writes now (*quill light*) and
  what it should write (*QUILL Lite*). Corrections work on every phrase, with
  any capitals, on every engine.

**Edit...** (or Enter on a line) changes the one you are on, and **Remove**
takes it out. Each change is saved straight away and read back to you. If you
like working in a file, **Open the File...** opens the same list as a plain
text file called `dictation.md`.

### Moving and sharing your word list

**Export...** in My Words and Phrases saves your whole list to a file you name.
Choose **Word list in Markdown** for the same kind of file as `dictation.md`, or
**Spreadsheet, say and write columns** for a CSV (comma-separated values) file with three columns: `say`,
`write` and `kind` (word, phrase or correction). You should hear how many were saved,
such as "Exported 15 entries to my-dictation-words.md."

**Import...** reads a Markdown word list or a CSV file and adds what is new. A
CSV file needs a `say` column; `write` and `kind` are optional. Before anything
changes, a window shows how many entries will be added and how many are already
in your list, with the new ones listed. Press **Add Them** to add them, or
**Cancel** to change nothing. Then you hear, for example, "Imported 12 words, 3
already there." Import never replaces anything: where the file has a word or
phrase you already have, written differently, yours is kept. Your list as it was
is saved first, as `dictation-before-import.md` beside `dictation.md`. To undo
an import, copy that file over `dictation.md`.

**Use the shared word list** is the check box at the top of the window. QUILL and
QUILL Transcribe share one list on this computer. QUILL Lite keeps its own until
you check this box.

1. Check the box. A window shows which of your words will be added to the shared
   list.
2. Press **Use the Shared List**.

From then on, a word you add in one program is used by all of them. Your
dictation instructions and dictation contexts come with the list. Uncheck the box
to go back to QUILL Lite's own list, which is just as you left it. A portable
copy always keeps its own list, so it does not show the box.

Your own phrases show up in the "what can I say" list along with everything
else.

### Choosing the microphone

**Dictation Settings** lists every microphone by name. The first choice uses
whatever Windows is using as the default recording device. Choose a named
microphone if you always want that one, whatever the default becomes. If the
microphone you chose is unplugged, QUILL Lite tells you when you start
dictation. It never quietly listens on a different one.

### Talking in one long run: Just write what I say

Some people think out loud in one long run and pause wherever the thought
pauses. Normally, each pause ends a phrase: it gets a full stop, a tone plays,
and the words are read back. If that gets in your way, turn on **Just write
what I say: nothing happens at a pause** in Dictation Settings. Then a pause
does nothing at all:

- **No full stop just because you paused.** Your words carry on as one
  sentence until you say "period", "question mark" or another mark. Moonshine
  and Whisper still put in marks inside what you say.
- **No tone and no read-back** after each phrase, so nothing talks over you.
- **No voice commands.** "Scratch that" or "select that" said on its own is
  written as words. Punctuation and layout you say, like "comma" or "new
  paragraph", still work. So does the **stop phrase**, so you can always stop
  by voice.

Your words are still written as you go, and **Ctrl+Z** still takes back one
phrase at a time. Turn it off again when you want the commands back.

### The finer choices

- **Automatic punctuation (Moonshine and Whisper).** When it is on, the engine
  puts in full stops, commas and question marks for you. When it is off, it
  adds none, and you say every mark, just as with Windows speech recognition.
- **Pause before a phrase is written.** Short (half a second), Normal (under a
  second), Long (about a second and a half), Longer (2 seconds) or Longest (3
  seconds). If dictation cuts you off while you are still thinking, choose
  Long, and go further if you need to; see "Longer pauses, and sentences you
  finish later" just below. Windows speech recognition uses the same length.
- **Remove filler words like um and uh.** Hesitations like um, uh, erm and hmm
  are left out. Real words are never removed.
- **Dictation style** (**Alt+Y**). Verbatim, Clean or, with AI on, Polished:
  a quick way to set the next two choices together. See "Correcting yourself
  as you talk".
- **Fix it when I correct myself, like Thursday, no, Friday** (**Alt+X**).
  "Thursday, no, Friday" writes Friday. Off at first.
- **Stop dictation after silence.** Never, or after 1, 5 or 10 minutes of
  hearing nothing, so dictation is not left writing in an empty room. With the
  wake phrase on, it goes back to waiting for the wake phrase instead. You should hear
  why it stopped, for example "Dictation off after 5 minutes of silence."
- **Test Microphone.** This button is beside the microphone list. Press it,
  wait for "Speak now", and talk for four seconds. You should hear how loud the
  microphone was (almost nothing, quiet, working, or very loud). With Moonshine
  or Whisper, you also hear exactly what the engine understood. Nothing is
  kept. The result stays in the box beside the button, so you can read it
  again.

### Longer pauses, and sentences you finish later

Everybody stops to think sometimes. If dictation keeps writing half a sentence
while you are still looking for the next word, give yourself more time. In
Dictation Settings (**Alt+Shift+F6**), set **Pause before a phrase is
written** to one of the two longest choices:

- **Longer (2 seconds; words appear later)**
- **Longest (3 seconds; words appear later still)**

Every phrase then waits that long after you stop talking before it is
written. That is the trade: more room to think, and a little longer to wait
before you hear your words back. Start with Longer. Move to Longest only if
Longer still cuts you off.

Even on the usual setting, QUILL Lite tries not to break a sentence you have
not finished. If a phrase ends on a word that no sentence ends on, the full
stop the engine put there is taken back, and your next phrase joins on. These
are words like *a*, *an*, *the*, *of*, *to*, *in*, *on*, *at*, *by*, *for*,
*with*, *from*, *into*, *about*, *and*, *but*, *or*, *my*, *your*, *his*,
*her*, *its*, *our*, *their*, *very*, *really* and *so*. Say "this is a very",
stop to think, then say "good test", and you get one sentence: *This is a
very good test.*

A full stop you **said** is never taken back. If you say "period", you meant
it.

### Dictation Context for This Document

Some engines do better when they know what you are writing. A letter to your
bank, a note to a friend and a page of computer instructions use very
different words. **Dictation Context for This Document...**
(**Ctrl+Alt+Shift+PageUp**, in **Tools > Dictation**) lets you tell it, in a
sentence.

The window has:

- **This document is:** a box where you describe it in your own words, like
  "A letter to my landlord about the boiler" or "Notes from the Tuesday book
  club".
- **Start from a saved context:** a list of contexts to start from. Yours come
  first, then five starters: Formal letter, Note to a friend, Technical
  writing, Meeting notes and Story.
- **Also save it as a context named:** type a name here to keep this one for
  other documents.
- **Who uses it:** a read-only line that tells you which parts of QUILL Lite
  will use what you wrote.

The context is remembered for this document, so next time you open it, it is
already there. An untitled document keeps its context until you close QUILL
Lite.

**Who uses it.** OpenAI dictation, with your own key, uses it to understand
you better. **Tidy Dictated Text** (**Ctrl+F3**) uses it too, alongside your
My Dictation Instructions, so a tidied letter sounds like a letter. The
engines on your own computer cannot use a context, and the window tells you
so when one of them is chosen. It costs nothing to write one anyway, ready for
when you tidy.

**By voice.** Say **"dictation context"** and the name of a saved one, like
"dictation context meeting notes", and that context is used for this
document.

**Privacy.** The context only goes where your speech or your text is already
going: to OpenAI when you use OpenAI dictation, and to the AI when you use
Tidy Dictated Text. It never goes anywhere on its own.

### Dictation Settings, every option

Open **Tools > Dictation > Dictation Settings...** (**Alt+Shift+F6**). The
window has two columns. The left side is about what is heard and written. The
right side is about starting and stopping.

| Option | What it does | Starts as |
|---|---|---|
| Speech engine | Moonshine, Whisper, Windows speech recognition, Windows voice typing, any model you downloaded, OpenAI with your own key, or a speech provider you set up; see "Which engine should I choose?" | Moonshine |
| Dictation language | English, or Spanish (see "Dictating in Spanish"). Ctrl+Shift+F11 switches it without opening this window. | English |
| Automatic punctuation (Moonshine and Whisper) | The engine puts in the marks you do not say | On |
| Language for Windows speech recognition | Which installed Windows speech language to use; the other engines follow the dictation language | Windows default |
| Microphone | Which microphone to listen on | Windows default |
| Test Microphone (button) | Four seconds of listening: how loud, and what was heard | (a button) |
| After each phrase is written, give me | A sound, speech (the words read back), both, or neither | Both |
| Saying "dash" writes | Em dash, spaced en dash, or two hyphens | Em dash |
| Pause before a phrase is written | Short, Normal, Long, Longer (2 seconds) or Longest (3 seconds) | Normal |
| Remove filler words like um and uh | Leave hesitations out | Off |
| Dictation style (Alt+Y) | Verbatim, Clean, or Polished when AI is on; sets the choices below | Verbatim |
| Fix it when I correct myself, like Thursday, no, Friday (Alt+X) | Writes only the second of two days, months, numbers or names from My Words | Off |
| Just write what I say: nothing happens at a pause | No full stop, sound, read-back or command at a pause | Off |
| Play sounds when dictation starts, stops or fails | The start, stop and error tones | On |
| Say "Dictation on" and "Dictation off" | The words that go with those tones | On |
| Hear Start, Phrase and Stop (button) | Plays the three choices above as they are now, before you press OK; again or Escape stops it | (a button) |
| Listen for the wake phrase while dictation is off | Start dictation by voice | Off |
| Wake phrase | The words that start it | Quill dictate |
| Stop phrase | The words that stop it, said on their own | stop dictation |
| Stop dictation after silence | Never, or after 1, 5 or 10 minutes | Never |
| Better Accuracy: Speech Models (button, Alt+B) | Optional larger models to download, remove or choose (see "Better accuracy: optional speech models") | (a button) |
| Speech Providers (button, Alt+V) | Set up a speech company you have your own account with (see "Speech providers: dictation with your own account") | (a button) |
| Recommended for this computer | The model that suits this computer and why, in one line to read; only advice | (read-only) |

Three buttons sit below the options. **Dictation Commands...** opens the full
list of what you can say. **My Words and Phrases...** saves your settings and
opens the window described in "Your own words and phrases" above. **More
Dictation Settings...** (**Alt+A**) opens the window below.

### More Dictation Settings, every option

Press **More Dictation Settings...** (**Alt+A**) in Dictation Settings. What
you change here is saved when you press OK in Dictation Settings.

| Option | What it does | Starts as |
|---|---|---|
| Hold the dictation key to talk; a quick press still turns it on and off | Also lets you hold Ctrl+F11 while you talk and let go to stop | Off |
| While you speak, the words heard so far | Show them in the status bar and on braille, also say new words quietly, or do not show them | Show them |
| Say punctuation marks in the read-back (Alt+S) | The read-back says "comma", "period" and the rest by name, so you hear what went in | Checked |
| Tick while a phrase is being worked on (Alt+R) | A soft tick once a second while a phrase takes more than a second to turn into text | Unchecked (checked in QUILL Transcribe) |
| Time stamps in live transcripts (Alt+T) | Each new paragraph of a live transcript starts with the time, like [10:42] | Unchecked |
| Send a dictated message to the AI | Not used by AI Conversation, where nothing is sent until you choose Send | When I pause |
| Pause before the message is written | Short, Normal or Long, when talking to the AI | Long |
| Remove filler words when talking to the AI | Leave um and uh out of what you say to the AI | On |
| Automatic punctuation when talking to the AI | Let the engine punctuate what you say to the AI | On |
| Let OpenAI dictation send my speech to OpenAI | Your agreement, which you can take back here | Off |
| OpenAI speech model | The model OpenAI dictation uses, from OpenAI's own list | The newest |
| Add or Change OpenAI Key (button, Alt+K) | Saves your settings and opens Use My Own AI Key | (a button) |
| My Dictation Instructions (button, Alt+I) | Opens the file Tidy Dictated Text follows | (a button) |
| Dictate in Other Programs (button, Alt+O) | Saves your settings and hands them to QUILL Transcribe, starting it if it is installed and not running; see "Dictating into other programs" | (a button) |
| Programs Dictation Never Types Into (button, Alt+N) | The programs dictation never types into from QUILL Transcribe, such as your password manager; see "Programs dictation never types into" | The common password managers and the Windows sign-in prompts |
| Command word (Alt+C) | The word you say before a command, like QUILL scratch that; empty for none; see "The command word" | QUILL |
| Commands only after the command word (strict mode) (Alt+E) | A command said on its own is written as words; the stop phrase always works | Unchecked (checked in QUILL Transcribe) |
| Seconds command mode waits for a command (Alt+D) | How long command mode lasts with no command, from 5 to 30 | 8 |
| Send dictation to review first (Alt+V) | What you dictate goes into Review Dictation instead, to insert once; see "Review before inserting" | Unchecked |
| Allow polishing my dictation with AI when I ask (Alt+G) | "QUILL polish that" and the Polish button in Review Dictation ask the AI to fix punctuation and small slips, keeping your words | Unchecked |
| Keep a dictation history (Alt+Y) | Off, One day, Seven days or Thirty days of the text you dictate, never the sound, listed in Recent Phrases; turning it off deletes it; see "Recent phrases" | Off |
| Dictation profile, for the kind of writing (Alt+A) | Standard, Email, Document, Markdown, Chat, Coding or Verbatim; see "Dictation profiles" | Standard |
| Lock the profile so it cannot be switched by voice (Alt+B) | A spoken profile name does not switch profiles | Unchecked |
| Share dictation settings with every QuillVille program (Alt+Q) | Your dictation settings are the same in QUILL Lite, QUILL and QUILL Transcribe; see "Sharing dictation settings with the family" | Checked for a new install; unchecked if you had changed your settings before |

### Sharing dictation settings with the family

Check **Share dictation settings with every QuillVille program** (**Alt+Q**) in
More Dictation Settings, and the dictation settings you save are the same in
QUILL, QUILL Lite and QUILL Transcribe on this computer. For example, choose
Spanish in QUILL Transcribe, switch to QUILL Lite, and **Ctrl+F11** dictates in
Spanish.

- **What is shared:** the engine and model, the language, the microphone,
  automatic punctuation, the pause that ends a phrase, filler words, the wake
  phrase, the command word, review first, the never-type list and the other
  dictation choices.
- **What QUILL Lite keeps to itself:** its keys, the working tick, strict mode,
  what you hear after each phrase, dictation history, Find speakers, and every
  permission to send your speech to a company.
- **To begin with** it is checked for a new install. If you had already changed
  your dictation settings, it starts unchecked, so nothing you chose is replaced.
- **A portable copy** shares only with the programs in its own folder.

When settings arrive from another program, the status bar says "Dictation
settings updated from the family." If the shared copy cannot be saved, you hear
why, and QUILL Lite's own copy is still saved.

### Dictating in Spanish

You can dictate in Spanish. It is new, so please tell us how it goes.

**To switch it on**, open Dictation Settings (**Alt+Shift+F6**), move to
**Dictation language**, choose **Spanish**, and press Enter. To go back,
choose English the same way. There is a quicker way too, described next.

#### Switching between English and Spanish

If you write in both languages, you do not need the settings window at all.

- **By key:** press **Ctrl+Shift+F11** (**Switch Dictation Language**, in
  **Tools > Dictation**). Each press switches between English and Spanish, and
  you hear "Español." or "English."
- **By voice, in English:** say "switch to Spanish" or "Spanish dictation".
- **By voice, in Spanish:** say "cambiar a inglés" or "dictado en inglés". You
  can leave the accent off; "cambiar a ingles" works just as well.

You can switch while dictation is running. The engine starts again in the new
language, which can take a moment the first time. The very first switch to
Spanish while you are using Moonshine takes a little longer, because Whisper
has to get ready. After that, both stay ready until you close QUILL Lite, so
switching back and forth is quick.

The language you choose is saved, so the next time you dictate, you start in
the language you used last. QUILL Lite never guesses the language from what
you say; it is always your choice. Dictation Status (**Alt+F9**) tells you
which language you are in.

#### What works in Spanish

**What works now:**

- **Your words come out in Spanish**, accents and all. QUILL Lite uses
  Whisper's multilingual speech model for this. It comes with QUILL Lite, so
  there is nothing to download. Moonshine only knows English, so in Spanish
  you get Whisper whichever of the two you chose.
- **A better Spanish model.** If your computer can run Parakeet Ultra 0.6B, you
  should hear one sentence about it the first time you dictate in Spanish.
  Nothing is downloaded or changed unless you choose it.
- **Windows speech recognition** needs Spanish installed in Windows: add
  Spanish (Spain or Mexico) in Windows Settings, Time and language, Speech. If
  it isn't there, dictation tells you when you start.
- **The wake and stop phrases** become "Quill dicta" and "deja de dictar".
  If you typed your own, yours stay.

**Commands stay in English for now.** "Scratch that", "select that", "new
paragraph" and the others work just as they do in English. The one exception
is switching back: "cambiar a inglés" and "dictado en inglés" work in Spanish.
More Spanish commands will come once a native speaker has checked them.

**Punctuation.** With automatic punctuation on (the usual setting), Whisper
adds the commas, full stops and question marks for you, so just talk. The
Spanish punctuation words only work when automatic punctuation is off, or
with Windows speech recognition. That's because "coma" and "punto" are
everyday words too, and nobody wants "que coma" turned into a comma. When
they are on, you can say:

- "coma" for a comma, "punto" (or "punto y seguido") for a full stop, and
  "punto y aparte" for a full stop and a new paragraph
- "punto y coma", "dos puntos" and "puntos suspensivos"
- "abrir interrogación" and "cerrar interrogación" for the question marks at
  each end, and "abrir exclamación" and "cerrar exclamación" the same way
- "abrir paréntesis", "cerrar paréntesis", "abrir comillas", "cerrar comillas"
- "guion", "guion largo" and "arroba"
- "nueva línea", "nuevo párrafo" and "tabulador"

Say "literal" first to write the word itself: "literal coma" writes *coma*.
Say "what can I say" while dictating to see the full list.

**It's new, and your feedback helps.** If a word keeps coming out wrong, or
something doesn't work the way you expect, use **Help > Get Help from
Support** and tell us what you said and what was written.

### Better accuracy: optional speech models

Dictation works without any of these. If you want fewer mistakes, you can
download a larger model. They are free, they run on your computer's processor,
and your voice never leaves the computer. Nothing downloads on its own.

**To download one:**

1. Open **Dictation Settings** (**Alt+Shift+F6**) and press **Better Accuracy:
   Speech Models...** (**Alt+B**).
2. Arrow through the list. Each row says what the model is good for, how big
   it is, and whether it is already here. **Details** (**Alt+T**) says more:
   what it is better at, its languages, its download and disk size, which
   computers suit it, whether this computer should keep up, its published
   accuracy, its licence, and the folder it will be saved in.
3. Press **Download...** (**Alt+D**). A question tells you where the model
   comes from, how big it is, its licence and where it will be saved. Answer
   Yes to start. On a metered connection you are asked about that first.
4. You should hear "Downloading", then how far it has got at each quarter.
   **Cancel Download** (**Alt+L**) stops it. What has arrived is kept, so
   pressing Download again carries on from there.
5. When it says the model is downloaded, press **Use for Dictation**
   (**Alt+U**).
6. Press **OK** in Dictation Settings.

If a file arrives damaged, it is deleted and you are told. Download it again.

**Which model should I use?** The **Recommendation** box (**Alt+C**), near the
top of Speech Models, names the one that suits this computer and your dictation
language.

- **What matters most** (**Alt+W**) changes the advice: a balance, the quickest
  response, or the fewest mistakes.
- **Show Recommended Model** (**Alt+S**) moves to that model in the list, so you
  can download it.
- **Switch to Recommended Model** (**Alt+H**) chooses it once it is downloaded.
  Speech Models closes. Press **OK** in Dictation Settings to keep it. It never
  downloads anything.

What it usually names:

| This computer | A balance | The quickest |
|---|---|---|
| 4 GB of memory, 2 cores | Moonshine | Moonshine |
| 8 GB, 2 cores | Parakeet Ultra 0.6B | Moonshine |
| 8 GB or more, 4 cores | Parakeet Unified 0.6B | Moonshine |
| 4 GB, dictating in Spanish | Whisper | Whisper |
| 8 GB, dictating in Spanish | Parakeet Ultra 0.6B | Whisper |

It also looks at how much memory is free when you ask. If little is free, it
names the built-in engine. A graphics card makes no difference.

**What the tiers mean.** Each model has one of three labels:

- **Lightweight** keeps up even on a modest computer.
- **Balanced** needs a computer with four or more cores.
- **High accuracy** does the most work, and needs a capable computer or
  patience.

**Will my computer keep up?** Speech Models spends about two seconds testing this
computer when it opens. **Details** (**Alt+T**) then says whether each model
should keep up comfortably, should keep up but may slow your screen reader a
little, or "may lag behind your speech on this computer".

**To remove a model:**

1. Choose it in Speech Models. If dictation is using it, choose another engine
   first.
2. Press **Remove** (**Alt+R**). The **Progress** box says how much space was
   freed.

QUILL, QUILL Lite and QUILL Transcribe share one models folder,
`%LOCALAPPDATA%\QuillVille\Dictation\models`. A model downloaded in one is there
for the others, and removing it removes it for all of them. A portable copy keeps
its models in its own folder.

**When you switch away from a downloaded model**, a question titled **Delete Old
Speech Model** may offer to delete it and free the space. **No** is the default
and keeps the files.

**If a downloaded model goes missing**, dictation carries on with the built-in
engine and says so.

#### The models you can download

| Model | Good for | Download | Languages |
|---|---|---|---|
| NVIDIA Nemotron 3.5 ASR Streaming 0.6B | Shows your words while you speak | 682 MB | English, Spanish |
| NVIDIA Parakeet Unified 0.6B | The fewest mistakes in English in our tests, of the models that keep up | 663 MB | English |
| Parakeet Ultra 0.6B | Spanish, and English on a computer with 8 GB and two cores | 671 MB | English, Spanish |
| Whisper small | English and Spanish on a capable computer | 375 MB | English, Spanish |
| Whisper base | A lighter model for English and Spanish | 161 MB | English, Spanish |
| Whisper tiny | Built in already. Fastest and lightest, weakest accuracy | (built in) | English, Spanish |
| Whisper base.en | Light and quick, a little better in English than base | 161 MB | English |
| Whisper large-v3-turbo | Recordings, where you can wait | 1.0 GB | English, Spanish |
| Moonshine base | A light step up from the built-in Moonshine | 141 MB | English |

#### Models no longer offered for download

**Whisper medium, Whisper large-v3 and NVIDIA Parakeet TDT 0.6B v3** are no
longer offered as new downloads. If you already have one, it stays in your list
and works as before. To free the space, choose it in Speech Models and press
**Remove** (**Alt+R**). Once removed, it cannot be downloaded again.

**Distil-Whisper small.en, medium.en and large-v3, and Whisper small.en and
medium.en** have been removed. If you were using one, dictation uses Parakeet
Unified if you have it, or the built-in model if not, and says so once. Your
downloaded files are not deleted. To free the space, delete their folders from
the models folder: whisper-small.en-int8, whisper-distil-small.en-int8,
whisper-medium.en-int8, whisper-distil-medium.en-int8 and
whisper-distil-large-v3-int8.

What to choose instead:

| For | Choose |
|---|---|
| English | Parakeet Unified 0.6B |
| Spanish | Parakeet Ultra 0.6B |
| A computer with 4 GB of memory | Moonshine base or Whisper base.en (English), or the built-in Whisper (Spanish) |

#### How we chose: tested on real speech

In October 2026 we tested the models on recordings of real people. This is the
share of words each one got wrong, so lower is better.

| Model | English audiobooks | Spanish sentences | Most memory used |
|---|---|---|---|
| NVIDIA Parakeet Unified 0.6B | 3.2% | English only | 1.2 GB |
| NVIDIA Parakeet TDT 0.6B v3 | 3.8% | 4.4% | 1.1 GB |
| Whisper small | 4.7% | 6.0% | 1.4 GB |
| NVIDIA Nemotron 3.5 Streaming 0.6B | 5.3% | 6.4% | 1.5 GB |
| Moonshine base | 5.9% | English only | 378 MB |
| Whisper base.en | 5.9% | English only | 820 MB |
| Moonshine (built in) | 6.5% | English only | 584 MB |
| Whisper base | 7.4% | 12.6% | 821 MB |
| Whisper (built in) | 8.3% | 30.5% | 521 MB |

This was one fast computer, so your results may differ. We have not yet measured
a real 4 GB computer with a screen reader running. Parakeet Ultra has not been
through this test yet: until it has, the advice uses Parakeet TDT v3's figures
for it and says so. Whisper large-v3-turbo was too slow to test again.

#### Nemotron or Parakeet: which should I try?

**For the fewest mistakes, try Parakeet.** On real speech it made fewer
mistakes than Nemotron, ran faster and used less memory, in English and in
Spanish. Nemotron is still the one to choose if you want to follow your words
while you speak.

- **Parakeet** writes each whole phrase after you pause. Nothing appears until
  then. **Parakeet Unified 0.6B** is English only. **Parakeet Ultra 0.6B** also
  knows Spanish.
- **Nemotron** shows your words in the status bar and on braille while you talk,
  and writes each phrase when you pause. It knows English and Spanish. It needs a
  computer with four or more cores. A full stop it wrote can turn into a question
  mark a moment later, once it hears what comes next.

#### How to tell which is more accurate for you

Your own voice is the one that matters.

1. Download one model, choose it, and dictate the way you normally do for a
   day.
2. Each time a phrase comes out wrong, note it. **Recent Phrases**
   (**Shift+F11**) shows what was written, so you can compare.
3. Switch to another model in the Speech engine list and do the same.
4. Keep the one that made fewer mistakes, and remove the other to free the
   space.

### OpenAI dictation, with your own key

If you have your own OpenAI key, you can have OpenAI recognise your speech
instead of your computer. It is very accurate, punctuates well, gets names
right that it has never met, and can show your words while you speak. It is
off unless you choose it, and your computer's own engines stay the default.

**Before you choose it, please know this: what you say is sent to OpenAI.**
While dictation is on with this engine, each phrase you speak goes over an
encrypted connection to OpenAI, with your own key, and the words come back.
OpenAI bills your account for it. Nothing goes through QUILL's servers, and
QUILL keeps no copy of your voice. OpenAI's own policies apply to what it
receives; read them at openai.com/policies. Silence is never sent, only the
speech dictation heard. The built-in engines never send anything anywhere.

**What you need:** your own OpenAI key, saved in **Use My Own AI Key** (see
the AI help chapter). QUILL's free AI is never used for dictation. OpenAI
dictation does not work in Safe Mode.

**Adding your key from here.** You don't have to go looking for it: in
Dictation Settings (Alt+Shift+F6), choose **More Dictation Settings...**, and
under "OpenAI, with your own key" press **Add or Change OpenAI Key...**
(Alt+K). Your settings are saved, Use My Own AI Key opens, and once you paste
your key, OpenAI appears in the speech engine list. You can also open Use My
Own AI Key any time with Alt+F2.

**Setting it up, step by step:**

1. Open **Dictation Settings** (**Alt+Shift+F6**).
2. In **Speech engine**, choose **OpenAI (your own key; sends your speech to
   OpenAI)**. It is only in the list on a computer where an OpenAI key is
   saved.
3. A question says exactly what is sent. Read it, then choose **Yes** to
   agree, or **No** to keep the engine you had. If you just press Enter, the
   answer is No, and nothing is sent.
4. **More Dictation Settings** opens with the cursor on **OpenAI speech
   model**. QUILL Lite asks OpenAI which speech models your key can use and lists
   them, newest first. The newest is already chosen.
5. Press **Enter** to close More Dictation Settings, and **Enter** again to
   save Dictation Settings.
6. Press **Ctrl+F11** and talk, just as before.

**Which model?** The list comes from OpenAI, so it can change. Two you may find
there:

- **gpt-live-transcribe** shows your words in the status bar and on braille as
  you speak.
- **gpt-transcribe** sends each phrase when you pause, and the words arrive a
  moment later.

**If your model goes away.** If OpenAI stops offering the model you chose,
More Dictation Settings tells you once, and leaves the choice empty so you can
pick another. If you are dictating when it happens, dictation stops and tells
you. It never moves to a different model on its own.

**Your words help.** The names and terms in **My Words and Phrases** are sent
with your speech as words to expect, so they come out spelled your way.

**To stop sending your speech,** choose another engine in Dictation Settings,
or turn off **Let OpenAI dictation send my speech to OpenAI** in More
Dictation Settings.

**What it costs.** OpenAI charges your account by the minute of speech. QUILL
keeps no count; your OpenAI account's usage page has the real figures.

**What you might hear:**

- "OpenAI dictation needs your own OpenAI key. Save one in Use My Own AI Key,
  in the AI menu, first."
- "OpenAI dictation is not switched on." Choose OpenAI in Dictation Settings
  and agree to the question.
- "OpenAI could not be reached. Check the internet connection." That phrase
  is lost, and dictation keeps listening.
- "OpenAI did not accept the saved key." Check your key in Use My Own AI Key.
- "The OpenAI model ... is no longer available to your key." Choose another in
  More Dictation Settings.

## While you dictate

### Knowing what dictation is doing

- **The status bar** has a **Dictation** part. It says Off, Listening, Hearing
  you, Writing, Spelling, or Waiting for wake phrase. With Nemotron or OpenAI
  it says Hearing and the words so far. Press F6 to reach the status bar and
  arrow to it. Press Enter there to start or stop dictation.
- **Tools > Dictation > Dictation On** is checked while dictation is writing.
- **The tones and the words** tell you when it starts and stops.
- **Dictation Status** (**Alt+F9**) tells you everything at once, in one
  sentence. See the next section.

### Dictation Status

Press **Alt+F9** (**Tools > Dictation > Dictation Status**) any time, whether
dictation is on or off, and QUILL Lite tells you in one sentence what
dictation is doing. Nothing changes; it only answers. For example:

- "Dictation is off. Moonshine, in English." when it is off, so you know what
  you will get when you press Ctrl+F11.
- "Dictation on, Whisper, in Spanish." while you are dictating. If capitals
  or no-space are switched on, or you are spelling, that is added, so you
  always know why your words are coming out the way they are. In command
  mode, it ends "Command mode.", so a braille display can show it too.
- "Waiting for the wake phrase, Quill dictate." when the wake phrase is
  listening.
- "Live transcript: 12 minutes, 1,840 words." while a live transcript is
  running.

It is the quickest answer to "is it still listening?" and "which language am
I in?", and it never moves your cursor.

### Seeing the words while you speak

With most engines, your words appear when you pause. With **Nemotron** (an
optional download, see "Better accuracy: optional speech models") or **OpenAI
dictation**, QUILL Lite knows the words while you are still saying them, and shows
them to you:

- The status bar shows the words so far after the word **Hearing**, for
  example "Hearing: Can you send me the".
- If you use a braille display, the same words appear on it as they arrive.
- They are not in your document yet, because the engine may still change its
  mind as it hears more. When you pause, the final words go into the
  document, and the preview goes away.

You do not hear these words spoken, so nothing talks over you. If you would like
to hear them, open **More Dictation Settings** and set **While you speak, the
words heard so far** to **Show it, and say new words quietly**. You should then
hear new words every couple of seconds. Choose **Do not show it** to turn the
preview off.

### Where the words go

Your words go into the document you started dictation in, at the cursor. Each
phrase, with its punctuation and capitals, is one step for **Ctrl+Z**. So
"scratch that" and Ctrl+Z always take back the same thing, even when the
phrase replaced a selection. With the wake phrase, the words go into whichever
document is in front when you say it.

Your words go where you were when you started speaking. If you move the
cursor, or even switch to another window, while a phrase is still being
recognised, it is still written where you were speaking. Your cursor is put
back where you moved it, and you hear "Written where you started", with the
document's name if you were somewhere else by then. If that spot has changed
in the meantime, the words go at the cursor in that document instead, and you
are told.

After that, dictation stops by itself if you close that document, switch it
between plain and rich text, or speak while another program or a dialog is in
front. QUILL Lite tells you why it stopped.

There is only one microphone. So if dictation is running in one document and
you press **Ctrl+F11** in a second document, dictation moves there and tells
you: "Dictation moved to Letter.txt".

Dictation will not start in a document you cannot change, such as the
read-only copy Compare opens. You should hear "This document is read-only, so
dictation cannot write here." and the microphone stays closed.

### Cancelling a phrase with Escape

While a phrase is being heard (the Dictation part of the status bar says
"hearing you"), press **Escape** to throw it away. Nothing is written, the
words heard so far go too, and you hear "Cancelled". Ctrl+F11 still stops
dictation and keeps what you said. When nothing is being heard, Escape does
what it always does.

### Dictating into Find, Replace and the AI question box

You can dictate into more than your document. Press **Ctrl+F11** in the Find
box, either Replace box, the question box of the AI pad, or the message box of
the AI Conversation window, and you dictate into that box. It uses the same engine and the same words, and Escape still
cancels a phrase. "New line" and "new paragraph" become a space in a one-line
box, and commands that move around a document do nothing there. Press Ctrl+F11
again to stop.

### Recent phrases

Press **Shift+F11** (**Tools > Dictation > Recent Phrases...**) to see the last
twenty phrases you dictated, newest first. Arrow to one and press **Enter**
(Insert Again) to write it at the cursor as one undo step, or press **Copy** to
put it on the clipboard. This is your rescue if "scratch that" took away one
phrase too many. When "choose", "replace" or "change that to" changed a
phrase, the words it had before are in the list too, marked "(before
correction)"; Insert Again and Copy leave that label out. This session's
phrases last only until you close QUILL Lite.

After them come words kept from before, so nothing you said is lost:

- **Not written**: a phrase that could not be written, or words held while
  dictation was paused. They stay on this computer, even through a crash,
  until you write or discard them, and QUILL Lite says once at start how many
  are waiting.
- **Review not finished**: the words of a review you closed without inserting.
- **Earlier**: with **Keep a dictation history** on in More Dictation Settings,
  the phrases from earlier days, newest first.

**Insert Again** writes one at the cursor and deletes it from the computer;
**Discard** (**Alt+D**) deletes it without writing it; **Clear History**
(**Alt+H**) deletes the whole history after asking, with No as the answer
unless you choose Yes. Kept words and the history are sealed for your Windows
account, never kept as sound, and never written to the log.

For example, if the computer restarts while two phrases are waiting, QUILL Lite
should say "2 dictated phrases were not written last time and are kept. Recent
Phrases, Shift+F11, brings them back." the next time it starts. To write one:

1. Press **Shift+F11**.
2. Arrow to the first "Not written" entry.
3. Press **Enter** to write it at the cursor, or **Alt+D** to discard it.

Limits: only text is kept, never sound; the history keeps at most 2000
phrases; and a kept entry is deleted only when it is written, discarded or
cleared, never by copying it.

## Talking to the AI

You can dictate a question to the AI instead of typing it. Nothing is sent until
you choose Send.

1. Press **Ctrl+6** (**Ask AI a Question**). Leave the cursor in **Your
   message**.
2. Press **Ctrl+F11** and say your message.
3. Press **Ctrl+F11** again to stop.
4. Read what was written, and fix anything you like.
5. Press **Alt+S** (**Send**).

To dictate the next message, press **Ctrl+F11** again. The microphone never
comes back on by itself after a reply.

The AI gets your text, never your voice. If you chose OpenAI or a speech provider
as your speech engine, that company still receives your speech, as it does
everywhere else. Chapter 10 covers the AI, including the separate **Agent voice
controls**, which can read replies aloud.

## Live transcripts

Ordinary dictation is for writing: you speak, pause, hear your words, and
carry on. A live transcript is for **listening**: a lecture, a meeting, a
talk, a long voice memo you are speaking out loud. You start it, and QUILL
Lite writes down everything it hears until you stop it.

### Starting and stopping a live transcript

1. Press **Ctrl+Alt+Shift+PageDown** (**Tools > Dictation > Start or Stop Live
   Transcript**).
2. A new, untitled document opens, and the transcript is written into it.
   It never writes into the document you were working on.
3. Let it run. You can go back to your own document, or to another program
   altogether, and the transcript carries on.
4. To stop, press **Ctrl+Alt+Shift+PageDown** again, or **Ctrl+F11**. You should hear
   how much was written, for example "Live transcript stopped, 1,840 words."

The very first time, you hear one sentence: "Please record other people only
when they have agreed." It is said once, and never again.

### How a transcript differs from dictation

A transcript is built to stay out of your way for an hour or more:

- **No commands.** Everything heard is written down as words. If the speaker
  says "scratch that", that is what goes in the transcript. The one thing
  that still works is your stop phrase.
- **No tone and no read-back** for each phrase, so nothing talks over the
  speaker or over you.
- **No wake phrase**, and it **never stops on silence**, so a quiet stretch in
  a meeting does not end it.
- **Filler words are left out**, and **automatic punctuation is on**, whatever
  you chose for dictation.
- **Paragraphs come from pauses.** When the speaker stops for four seconds or
  more, the next words start a new paragraph.
- **Time stamps, if you like.** Check **Time stamps in live transcripts** in
  More Dictation Settings, and each paragraph starts with the time in square
  brackets, like this:

      [10:42] Thank you all for coming. The first thing on the list is the budget.

### Working while it runs

The new words always go at the **end** of the transcript, wherever you are.
So you can go back into the transcript, read what was said a few minutes ago,
even add a note of your own in the middle, and your cursor stays where you put
it while the new words keep arriving at the bottom.

To check on it, look at the Dictation part of the status bar, which says
something like "Live transcript: 12 minutes, 1,840 words", or press **Alt+F9**
for Dictation Status, which says the same thing aloud.

### Keeping it

When you stop, the transcript stays open, untitled and not yet saved. Press
**Ctrl+S** to save it wherever you like. Until you do, QUILL Lite's usual
recovery protects it the same way it protects any document you have not saved
yet, so a power cut does not lose the meeting.

A live transcript listens to your microphone only. It cannot yet hear sound
your computer is playing, such as the other side of a video call coming
through your speakers; for a recording you already have, use "Transcribing an
audio file", below.

## Dictating into other programs

You can dictate into almost any program on your computer: an email, a web
form, a chat window, another word processor. That is done by another
QuillVille program, **QUILL Transcribe**, the family app made for exactly
this. QUILL Lite hands it your dictation settings, so it starts out working
the way you already like.

### What you need first

**QUILL Transcribe must be installed.** It is a separate, free member of the
QuillVille family. If it is not on your computer, pressing **Dictate in Other
Programs...** tells you so: "Dictating into other programs needs QUILL
Transcribe, which is not installed with this copy. Dictation in this editor
still works." Install it, then come back to these steps.

### Setting it up, step by step

1. In QUILL Lite, open **Dictation Settings** (**Alt+Shift+F6**) and set it up
   the way you like it: engine, microphone, language, pause and so on.
2. Press **More Dictation Settings...** (**Alt+A**).
3. Press **Dictate in Other Programs...** (**Alt+O**). Your settings are
   saved and handed to QUILL Transcribe. If it is running, it takes them; if
   it is installed but not running, it is started and takes them. Either way
   you hear "QUILL Transcribe has your dictation settings. Use its start and
   stop key, or its tray menu, in the program you want to dictate into."

From then on, QUILL Transcribe's own user guide is the one to read: its start
and stop key, its tray menu, what it does when the focus moves, what you can
say in another program, and where it will not type. If you change your
settings in QUILL Lite later, press **Dictate in Other Programs...** again to
hand them over once more, or check **Share dictation settings with every
QuillVille program** so they follow you on their own (see "Sharing dictation
settings with the family").

QUILL Transcribe does not type into QUILL Lite's own window. In QUILL Lite,
use **Ctrl+F11**, which does much more.

### Programs dictation never types into

Some programs should never receive dictation at all, such as your password
manager. Press **Programs Dictation Never Types Into...** (**Alt+N**) in More
Dictation Settings to see and change that list, which QUILL Transcribe uses.
It starts with the common password managers and the Windows sign-in, lock and
administrator prompts. If you dictate into one of them, you hear something
like "Dictation does not type into KeePass. Move to another program." and
nothing is typed. Programs are matched by their file name, like keepass.exe,
never by the title of a window.

- To remove a program, choose it in the list and press **Delete**, or press
  **Remove**.
- To add the program you were just using, go to it, come back to QUILL Lite,
  open the settings again, and press **Add Front Program**. The button says
  which program it will add.
- To add a program by name, type its file name in **Program file name** and
  press **Enter**, or **Add by Name**. You can leave off .exe: "KeePass" adds
  keepass.exe. A name you typed but did not add is kept when you press OK.

The list is saved when you press OK in Dictation Settings.

### One microphone at a time

QUILL Lite, QUILL and QUILL Transcribe never listen at once, so the same words
are never written twice. The microphone belongs to whichever started
dictating first, until it stops.

- If QUILL Transcribe is listening when you press **Ctrl+F11**, QUILL Lite does
  not open a second microphone. You should hear its key, for example "QUILL
  Transcribe is listening. Press Alt+Shift+Backslash to stop it, then try
  again."
- If QUILL is dictating, you hear "QUILL is dictating. Press Ctrl+F11 in QUILL
  to stop it, then try again."
- If you press QUILL Transcribe's key while QUILL Lite is dictating, QUILL
  Transcribe says "QUILL Lite is dictating. Press Ctrl+F11 in QUILL Lite to
  stop it, then try again."

QUILL Transcribe waiting in the tray does not hold the microphone, so
**Ctrl+F11** works as usual. The microphone is let go when dictation stops,
when it stops because something went wrong, when you close QUILL Lite, and if
QUILL Lite ever closes unexpectedly.

QUILL Transcribe does not type into QUILL Lite's window. If you press its key
there, you hear "This is a QUILL window: press Ctrl+F11 to dictate here."

## Transcribing an audio file

Sometimes the words you want are already in a recording: a voice note from
your phone, an interview, a lecture, a meeting somebody recorded for you. QUILL
Lite can listen to the recording and write down what was said, using the same
speech engines you dictate with. It works in the background, so you can keep
writing while it listens, and it tells you when it is done.

### Your first transcription, step by step

1. Press **Shift+F5**, or choose **Tools > Dictation >
   Transcribe a Recording...**. The Transcribe a Recording window opens with
   the cursor in **Recording**.
2. Type the full path of the file, or press **Browse...** (Alt+B) and choose
   it. You can also drag a file from File Explorer and drop it on the window.
3. Check **Language spoken in the recording** (Alt+L): English or Spanish.
4. Check **Speech model** (**Alt+M**). The list starts with compatible
   models on this computer. When one is ready, it is selected for you.
   **About this model and this recording** describes it and estimates
   the time. Use **Get More Models** (**Alt+D**) to add another.

   To check the language and model, press **Try the First Minute** (**Alt+I**).
   Read the sample and time estimate in **About this model and this recording**.
   Press **Alt+I** again to stop. Nothing is queued or saved. The preview needs
   a local model. If you selected a cloud model, press **Alt+M** to choose one
   on this computer. No preview audio is sent.
5. Press **Alt+U** to choose **Output and Sections**. For a first try,
   keep **In a new document** and **Document**. Press **Enter** to return.
6. Press **Enter**. You should hear "Transcribing meeting.mp3 in the
   background."
7. Carry on with your writing. You should hear how far it has got at each
   quarter. When it is done you should hear a sentence such as "Transcribed
   meeting.mp3: 12 minutes, 1,804 words, in 6 minutes." and where to find the
   transcript.
8. Press **Ctrl+Shift+PageUp** for **Progress**. Choose the recording, and press
   **Open Result** (**Alt+O**). The text opens in a new document.

If you hear that it could not be transcribed, the sentence says why. See
"Messages you might hear" below.

### What the text looks like

The text is written the way dictation writes it: full stops, commas, question
marks and capital letters put in by the speech engine, with the spacing tidied
between sentences. A few more things happen on the way:

- **Paragraphs.** A new paragraph starts wherever the recording goes quiet for
  two seconds or more. If somebody talks for more than two minutes without a
  long pause, the next pause of any length starts a new paragraph, so you never
  get one enormous block.
- **Timestamps, if you want them.** Timestamps are off unless you turn them
  on. Check **Add timestamps** (Alt+T) and every paragraph begins with the
  hours, minutes and seconds where it was said, like this:

      [00:01:23] The budget for the spring term is nearly final.

  It makes it easy to find a passage again in the recording.
- **Your own words.** The corrections in **My Words and Phrases** are used, so
  a name the engine always mishears comes out your way.
- **Filler words.** If you have **Remove filler words** turned on in
  Dictation Settings, the ums and ahs are left out here too.
- **Spoken punctuation.** In a recording, somebody who says "new paragraph" or
  "comma" usually means the words, so they are written as words. If you
  recorded yourself dictating on purpose, check **Obey spoken punctuation and
  commands** (Alt+O): then "comma", "period", "new line", "new paragraph" and
  "scratch that" work just as they do when you dictate. Commands that move the
  cursor are ignored, because there is no cursor in a recording.
- **Translation into English.** For a recording in Spanish, check **Translate
  into English** (Alt+E) and the transcript is written in English instead of
  Spanish. It needs a model that translates: the built-in Whisper, or a
  multilingual Whisper you downloaded (not the ones marked English). With any
  other model, or for an English recording, the box is unavailable. Off
  unless you check it.

### Finding who is speaking

Press **Shift+F5** to open **Transcribe a Recording**. Choose a recording
and check **Find speakers** with **Alt+F**. Find speakers starts off. This editor remembers your choice.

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
even in the middle of a sentence. A speaker who
having it repeated. If you asked for timestamps, the time comes first.

    [00:00:00] Speaker 1: Welcome to the show.
    [00:00:05] Speaker 2: Thanks for having me.

If only one voice is detected, the text has no labels. If the model is
missing or the speaker step fails, you still get the words. The completion
notice explains what happened. For a failed model download, select it in
Progress and choose **Retry**. On a metered connection, go back to **Speech
Models** to confirm first.

**Check the labels before sharing.** They are not always right. In our tests
with clear, short turns, about 93 or 94 percent went to the right speaker.
Overlapping or similar voices and background noise make that worse. It took
about 3 minutes for each hour of recording on our test computer, and slower
computers can take longer.

**Your recording stays on your computer.** Speaker finding runs locally. The
download is about 121 MB and comes from Hugging Face:
[Nemotron-3-Diarization](https://huggingface.co/nvidia/Nemotron-3-Diarization)
by NVIDIA, under the [OpenMDW-1.1 licence](https://openmdw.ai/license/1-1/). Some
copies need about 17 MB more; the question says so before anything downloads. If
you separately choose a cloud service to transcribe, that service receives the
recording.

To remove the model, open **Speech Models**, choose its row and press **Remove**.
Transcripts you already have are not changed. If you see **Earlier speaker
finding models** there, they are not used, and you can remove them too.

### Which model for which recording

- **Voice notes and dictated letters.** One clear voice, close to the
  microphone. The built-in **Moonshine** is the fastest by far and does this
  well. Try Whisper if Moonshine mishears an accent.
- **Interviews, meetings and lectures.** In English, choose **NVIDIA Parakeet
  Unified 0.6B**. Add names and special words to My Words and Phrases first, and
  you will spend less time correcting.
- **Noisy rooms and harder voices.** Parakeet again. The built-in models make
  many more mistakes here.
- **Spanish.** Choose Spanish as the language first, then **Parakeet Ultra
  0.6B**. The list shows only the models that know the language you chose.

A model that is too slow for live dictation is fine for a recording. The estimate
tells you the wait before you start.

To add a model:

1. In **Transcribe a Recording**, press **Get More Models** (**Alt+D**).
2. Arrow to a model. **Details** (**Alt+T**) says its size, source and licence.
3. Press **Download...** (**Alt+D**). If it fails, choose **Retry Download** or
   **Use Another Model**. Your recording and options stay as they were.
4. When it has downloaded, press **Use for Recording** (**Alt+U**).

To do it in one go for a single file, press **Download and Transcribe**
(**Alt+B**) in step 3 instead. The recording starts once the model is ready.

The list also shows any online service you have set up, but never selects one for
you. Those send your recording to a company; see "Cloud transcription with Google
Gemini, OpenAI or Microsoft Azure".

### How long it takes

It depends on the model and your computer. These are our estimates for a one-hour
recording. A modest computer here has two processor cores and 4 GB of memory. A
capable one has four or more cores and 8 GB or more.

| Model | Modest computer | Capable computer |
|---|---|---|
| Moonshine tiny (built in) | 6 minutes | 3 minutes |
| Whisper tiny (built in) | 12 minutes | 6 minutes |
| Parakeet Ultra 0.6B | 15 minutes | 7 minutes |
| Parakeet Unified 0.6B | 18 minutes | 8 minutes |
| Nemotron | 27 minutes | 12 minutes |
| Whisper small | 1 hour 49 minutes | 46 minutes |
| Whisper large-v3-turbo | about 6 hours | about 2 and a half hours |

Transcribing uses two of your processor's cores, so your screen reader should
stay quick.

### Where the text goes

**Put the transcript** (**Alt+P**) starts at **In a new document** each
time. Choose **At the cursor** if you want to add the words to an open
document. Nothing is inserted while transcription runs.

To try this, type a heading in a draft, put the cursor on the next line,
then open **Progress** (**Ctrl+Shift+PageUp**). Choose the finished
recording and **Open Result**. Activating its notification does the same.
The words go into the current writable document in the app where you made
the choice. If you selected text, the highlight clears and the transcript
follows those words. To listen first without inserting anything, use **Read
Transcript** in Progress. Opening a result in a different editor creates a
new document there.

**Document** is the initial format. Each turn has its own paragraph.
A rich document uses heading levels. In plain text, Markdown marks the
headings. Save normally with **Ctrl+S**. If you chose a file format,
**Save Transcript As** opens after the text arrives. Cancelling the save
keeps the text in the editor.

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

### Several recordings, checking on it, and stopping

- **Several at once.** In Browse, hold **Ctrl** and choose more than one file.
  They are transcribed one after another with the same choices, and each one
  is saved with its own completion notice in **Notifications** when it
  finishes. If one is already running
  when you start another, you hear "Added to the queue".
- **The Progress window.** It opens by itself when a transcription starts,
  with the new job selected (turn that off with **Show this window when work
  starts** at its foot). Press **Ctrl+Shift+PageUp**, or choose **Progress...**
  in Tools > Dictation, to bring it back. It is the family's window for every
  long job in the background, speech model downloads too: running work first,
  then waiting work in the order it will run, then the last fifty finished.
  It stays on this computer across restarts. Its title is "Progress - QUILL
  Lite", and F1 in it says what it is for. If a dialog is waiting for an
  answer when work starts, it does not open; you hear one sentence instead.
- **How far has it got?** Arrow through **Jobs**. Each row says the state, the
  percent, the time taken and the time left. **Details** says the rest,
  including why a job failed and what to try.
- **The buttons** work on the selected job: **Stop**, **Retry**, **Move Up**
  (Alt+U), **Move Down** (Alt+W), **Open Result**, **Open Folder**, **Copy
  Details** and **Forget**. Move Up and Move Down change the order the queue
  runs in. Stop on a waiting job takes it out of the queue. Forgetting a row
  does not delete its saved transcript.
- **Pause** (Alt+P) waits for the next safe break in a running job. The
  row changes from **Pausing** to **Paused**. Press **Resume** (Alt+E) to
  keep your place. Stop and Retry start the recording over. **Settings**
  (Alt+T) opens Dictation Settings. A download can show only the steps its
  provider reports. In Speech Models the dialog keeps focus and you can
  still use its Cancel Download button.
- **Out of the way.** **Minimize to Status Bar** (Alt+M), or Escape, hides the
  window, returns you to where you were, and the work carries on; **Close**
  closes it. While anything runs, the status bar's **Progress** cell says it in
  one line ("Transcribing meeting, 42%, 6 minutes left"): Enter or a click
  brings the window back. **Say Progress** (**Ctrl+Shift+PageDown**, Help
  menu) speaks it in full words.
- **Stopping everything queued from the command.** Press **Shift+F5** again.
  In Transcribe a Recording, **Stop Transcribing** (Alt+S) stops the current
  recording and cancels the recordings waiting in that run.
- **If you missed the result sentence.** **Shift+F9** opens Activity, which
  keeps the transcription outcome and any failure reason for this session.
  To open the saved transcript, activate its completion notice in
  **Notifications**. Open **Help > Notifications...** (**Alt+H, N**).

### When your transcript or download is ready

While you are in QUILL Lite, you should hear one sentence, such as "Transcribed
meeting.mp3: 12 minutes, 1,804 words, 3 speakers, in 6 minutes.", and then where
to read the transcript. Speakers are counted only when at least two were found.

If you are in another program, you should get a Windows notification instead:
"Transcript ready", then the name, the length and the number of speakers. If
Windows cannot show it, QUILL Lite speaks. Quiet Hours can hold a success for
later. Failures always get through.

Open the finished result when you are ready. The default is a new
document. Use **At the cursor** in **Output and Sections** before you
start if you want to insert it instead. A job that found no words says so.

Choose the notification or press Enter on its entry in **Notifications**. A
failed transcription or a model download opens **Progress** on that attempt.
Read **Details** and choose **Retry** if offered. If a dialog is in front,
finish or close it first. Press **Ctrl+Shift+PageUp** to return to Progress at
any time.

Press **Shift+F9** for **Activity**. Recent speech model downloads are still
there after you restart. **Clear List** clears the session. To remove a saved
download record, select it in **Progress** and choose **Forget**. This keeps
the installed files.

Chapter 11 has the two settings for these Windows notifications.

If you close QUILL Lite while a recording is being transcribed, that recording
goes back in the queue, and work on this computer carries on the next time you
open QUILL Lite.

### Which files it can read

MP3, M4A, AAC, WAV, Ogg, Opus, FLAC and WMA, and also the sound in an MP4 file
and AIFF. QUILL Lite reads all of them itself, using parts of Windows that are
already on your computer, so there is nothing extra to download and no other
program to install. Files with copy protection, such as some bought audiobooks,
cannot be read.

### Privacy, and OpenAI with your own key

With the models on your computer, **nothing leaves your computer**. The
recording is read, not copied, and nothing is kept afterwards except the text.

If you have your own OpenAI key saved in Use My Own AI Key, OpenAI's speech
models appear at the bottom of the list a moment after the window opens. OpenAI
is very accurate, especially with several voices, accents and noise, but
**it sends your recording to OpenAI**, so it is never chosen for you, and it is
never offered in Safe Mode. When you choose it and press Enter, a question says
exactly what will be sent. The answer is No unless you choose Yes, every time.
If you agree:

- the speech in the recording is sent over an encrypted connection to OpenAI,
  about a minute at a time, with your own key, and the words come back;
- OpenAI bills your account by the minute of audio;
- the names in My Words and Phrases are sent as words to expect;
- nothing goes through QUILL's servers, and QUILL keeps no copy;
- OpenAI's own policies apply to what it receives; you can read them at
  openai.com/policies.

Please only send recordings you have the right to share, and that the people
speaking in them have agreed to. The live model, gpt-live-transcribe, is not
in this list: it is made for a microphone, not a file.

### Read a transcript by speaker, section or time

Choose **Tools > Dictation > Read Transcript...** (Alt+T, D, E)
to open a local WebVTT, SRT, podcast or QUILL JSON, or UTF-8 plain
text file up to 32 MB. This opens a file without starting a new recording.

In **Progress** (**Ctrl+Shift+PageUp**), select a finished recording.
Press **Alt+A** for **Read Transcript**. Opening the reader leaves your
current document alone. **Open Result** still opens the result in its
usual place.

For an older job without a destination, **Open Result** gives you a new
untitled copy. Your private file stays as it was.

**If a saved transcript will not open.** You should hear the problem once.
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
everyone again so you can see the turn. **W** also says how long the turn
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

Estimates use December 2026 list prices. Your real charge may differ, and if
there is no estimate you may still be charged. Check your account for current
prices, availability, taxes and limits. Google bills for both audio and
returned text. The amount depends on how much people say. Its free tier
lists 300 requests a day per project. A single recording can take many
requests.

**Connect a service**

1. Open **Tools > Dictation > Set Up Cloud Transcription...** While AI help
   is on, it is in **Tools > AI > Accounts and Usage** instead.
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
   **About this service** before the test starts. You should hear the result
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

### Messages you might hear

- **"meeting.mp3 was not found."** The file was moved or renamed. Choose it
  again with Browse.
- **"meeting.mp3 could not be read as a recording."** It is not one of the
  formats above, or it is damaged or protected.
- **"meeting.mp3 was read to the end, but no speech was found in it."** The
  recording is silent, or very quiet. Nothing is written.
- **"... could not be loaded, so this used the built-in engine."** A
  downloaded model would not load, so Moonshine did the work instead.
  Removing and downloading the model again in Speech Models may help.
- **"Stopped transcribing meeting.mp3. No transcript was kept; transcribe it
  again to start over."** You pressed Stop Transcribing. Nothing was written,
  and the recording is unchanged.
- **"Could not transcribe meeting.mp3"**, followed by the reason, for
  anything else. You should hear the error tone, and the reason stays in Activity.

## When something goes wrong

### If the microphone drops

If the microphone is unplugged, a Bluetooth headset drops out, or the sound
goes completely silent for a few seconds, you hear "The microphone stopped.
Dictation is paused and will resume when it comes back." Dictation stays on,
writes nothing, and waits for the microphone. When it comes back you hear
"Microphone back. Listening." and you carry on. Meanwhile, the Dictation part
of the status bar says "paused, microphone lost".

If the speech engine itself stops answering, QUILL Lite quietly restarts it
once, and you will not notice. If it fails again, dictation stops and tells
you, for example "Moonshine stopped working. Try Whisper in Dictation
Settings."

### On a modest computer

Dictation is built to be kind to an older computer, so your screen reader
stays quick:

- **Nothing runs while dictation is off.** The speech model is loaded the
  first time you start dictation, kept ready while you use it, and put away a
  few minutes after you stop, which gives its memory back.
- **If the computer cannot keep up.** If an optional model you downloaded
  falls behind your voice, because the computer is busy or on battery saver,
  you hear "This computer is busy, so dictation switched to the faster
  built-in engine for now. Your choice in Dictation Settings is unchanged."
  Dictation carries on with Moonshine. Next time you start, it tries your
  model again.

### Messages you might hear

Dictation always tells you what happened and what to do. These are the usual
ones:

- **No microphone was found.** Connect one and press Ctrl+F11 again.
- **The microphone you chose is not connected.** Plug it in, or choose another
  one in Dictation Settings.
- **The microphone could not be opened.** In Windows Settings, go to Privacy
  and security, then Microphone, and make sure desktop apps are allowed to use
  it.
- **A speech engine is not included in this copy.** Choose another engine in
  Dictation Settings. Reinstalling QUILL Lite puts the missing one back.
- **With Windows speech recognition: no speech recogniser is installed.** Add
  a speech language in Windows Settings, under Time and language, then Speech.
- **"This document is read-only, so dictation cannot write here."** Dictate
  into a document you can type in.
- **"Moonshine stopped working. Try Whisper in Dictation Settings."** Choose the
  other engine. If it keeps happening, write to support.
- **"Written where you started."** You moved while a phrase was being
  recognised, and it went where you were speaking. Nothing is wrong.
- **"This computer is busy, so dictation switched to the faster built-in
  engine for now."** See "On a modest computer" above.
- **OpenAI's messages** are listed in "OpenAI dictation, with your own key".

### If it keeps mishearing you

- Try Whisper instead of Moonshine, or the other way round.
- Try a downloaded model; see "Which engine should I choose?".
- Use a headset microphone instead of a laptop's built-in one.
- If you are using speakers, set the read-back to a sound only.
- Add names you use often to **My Words and Phrases**.

### Turning dictation off completely

Dictation is on in every profile except WordPad and Notepad. You can switch it
off in **Customize Features** like any other area. That removes the menu, the
keys and the wake phrase.

## Dictating well

A few good habits make the biggest difference.

### Your microphone and your room

- **A headset microphone beats anything else.** A microphone that sits a
  finger's width from the corner of your mouth hears you clearly and hears the
  room hardly at all. A laptop's built-in microphone hears the fan, the
  keyboard and the television.
- **Keep it in the same place.** Too close and your breath pops; too far and
  you sound thin. Find a spot and leave it there.
- **Use Test Microphone** in Dictation Settings once, when you first set up.
  If it says "quiet", move the microphone closer or turn up its level in
  Windows. If it says "very loud", the other way.
- **Do not be too quiet.** If you speak very softly or far from the microphone,
  dictation can miss a whole sentence.
- **Quieten the room if you can.** Close a window, turn off music, move away
  from a humming fridge. Bigger models cope better with noise, but nothing
  copes as well as quiet.

### How to speak

- **Speak the way you would to a friend across the table**: a normal pace and
  a normal voice. Shouting and slowing right down both make recognition worse,
  not better.
- **Say a whole thought, then pause.** A sentence or two at a time works best.
  The engine uses the words around a word to work out what you meant, so a
  full sentence comes out better than one word at a time.
- **Think first, then speak.** If you need to stop and think in the middle,
  that is fine, but it helps to know roughly what you will say before you
  start.

### Choosing the pause

The pause is how long you have to be quiet before a phrase is written.

- **Normal** suits most people.
- If dictation keeps writing half your sentence while you are still thinking,
  choose **Long**.
- If you take long breaks in the middle of a sentence, or you are still
  getting used to dictating, try **Longer (2 seconds)**.
- Choose **Longest (3 seconds)** only if Longer still cuts you off. Your words
  arrive a little later, but you have plenty of room.
- If you are quick and fluent and the wait feels slow, try **Short**.

Remember that a phrase ending on a word like *the* or *very* waits for the
rest of the sentence anyway; see "Longer pauses, and sentences you finish
later".

### Punctuation habits

- **Let the engine do the ordinary marks.** Moonshine, Whisper and the
  optional models put in full stops, commas and question marks for you. Talk
  naturally, and pause at the end of a sentence.
- **Say a mark when it matters.** A comma in a list, a colon before a list, a
  question mark on a question that does not sound like one. What you say
  always wins.
- **Say "new paragraph" between paragraphs.** A pause alone never starts one.
- **Listen to the read-back.** With **Say punctuation marks in the read-back**
  checked, you hear "comma" and "period" where they went in, so you know
  straight away whether your sentence is punctuated the way you wanted.

### Fixing mistakes: the correction loop

You do not have to reach for the keyboard to fix most mistakes. Work through
these from the top, and stop at the first one that does the job:

1. **"Scratch that"** takes back the phrase you just said. Then say it again,
   a little more clearly. This is the quickest fix of all.
2. **"Correct" and the wrong word** fixes something further back: "correct
   Tuesday", then "Thursday". Or **"select"** and the words, then say what
   should be there instead. See "Moving and selecting by voice".
3. **"Spell that"** is for a name the engine will never get: the last phrase
   is selected and you spell it out. See "Letters, numbers and symbols".
4. **Recent Phrases** (**Shift+F11**) is your rescue if you scratched one
   phrase too many. Arrow to the phrase and press Enter to put it back.
5. **Tidy Dictated Text** (**Ctrl+F3**) is for the end, not the middle. When
   you have dictated a long passage, select it and let the AI tidy the small
   slips all at once. Your My Dictation Instructions, and your Dictation
   Context for This Document, tell it how you like your writing.

And when the same word goes wrong again and again, stop fixing it and teach
it: add it in **My Words and Phrases** (**Alt+Shift+F10**), and it comes out
right from then on.

### With your screen reader running

Two voices can tell you about your words: QUILL Lite's read-back, and your
screen reader.

- **QUILL Lite's read-back** says the whole phrase once it is written, with
  its punctuation. It waits a quarter of a second so your screen reader can
  finish first. This is usually the most useful.
- **Your screen reader** may also say the words as they appear, if it is set
  to echo typed text or to read new text in the document. If you hear
  everything twice, turn one off. Many people keep QUILL Lite's read-back and
  turn the screen reader's typing echo down while dictating; others set
  "After each phrase is written, give me" to a sound only and listen to the
  screen reader instead.

**Use headphones.** Through speakers, the microphone can hear the read-back,
or your screen reader, and write it down a second time. If you must use
speakers, set the read-back to a sound only, and keep the screen reader's
voice down while you dictate.

### On an older computer

- Stay with **Moonshine**. It is the kindest to your computer.
- Close what you are not using while you dictate, especially a web browser with
  many pages open.
- Leave the big models for recordings, where nobody is waiting at the end of each
  sentence.

### Two short paragraphs to practise on

Put the cursor in a new, empty document, press **Ctrl+F11**, and try these.
Pause where you see a full stop. Say the marks in quotation marks as words.

**Practice one: punctuation.** Say:

> The book club meets on Thursday "comma" in the library "period" Please bring
> your copy "comma" your questions "comma" and a friend "period" "new
> paragraph"

What should come out:

> The book club meets on Thursday, in the library. Please bring your copy,
> your questions, and a friend.

You should hear the read-back say the commas and full stops, and the new
paragraph. If a comma is missing, say "scratch that" and say that phrase
again.

**Practice two: fixing a name.** Say:

> My neighbour Siobhan grows tomatoes and beans "period"

Listen to the read-back. The engine may well write the name some other way,
say *Shivon*. If it does, say "correct Shivon" (whatever you heard), then
"spell capital sierra india oscar bravo hotel alpha november". What should
come out:

> My neighbour Siobhan grows tomatoes and beans.

Now add Siobhan in **My Words and Phrases**, scratch the sentence, and say it
again. This time the name should come out right first time.

### More practice: the tutorials

Help > Tutorials (**Ctrl+Alt+F1**) has *Write by talking* and six more short
lessons in the *Working in a document* track. Each takes a few minutes and tells
you what you should hear:

- *Punctuation and symbols by voice*: saying marks, starting a heading and a
  list, and spelling a web address.
- *Fix a word by voice*: selecting and correcting a word you said, and
  spelling a name.
- *Snippets and clips by voice*: copying, pasting a Copy Tray slot, and
  putting in a snippet.
- *Switch to Spanish and back*: the language key and the voice commands.
- *Make a live transcript*: starting one, asking how it is going, and
  stopping and saving it.
- *Transcribe a recording*: turning an audio file into text.

## What you learned, and where to go next

**Ctrl+F11** starts and stops dictation, "scratch that" takes back the last
phrase, and **Alt+F9** tells you what dictation is doing. **My Words and
Phrases** (**Alt+Shift+F10**) teaches it your own words. **Shift+F5** turns a
recording into text. When you want more to say, say "what can I say" while you
dictate.

To practise, open **Help > Tutorials...** (**Ctrl+Alt+F1**) and choose *Write by
talking*. To change the tones you hear, see *Sounds* in Chapter 8.

Next, Chapter 10, AI help, includes Tidy Dictated Text, which cleans up a long
dictated passage.

---

- Previous: [Chapter 8: What you hear](lite-guide-08-what-you-hear.html)
- Next: [Chapter 10: AI help](lite-guide-10-ai-help.html)
- [Contents](../userguide.html)
