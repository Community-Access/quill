# Quill Inkwell 1.0 Release Notes

Version 1.0.0 (build 2), the first public release.

You are filling in your fourth web form of the morning. Name, address, phone,
the same polite sentence about your access needs. Your screen reader reads
back every character, and every character is one more chance to mistype your
postcode. Now picture typing `addr` and a space, and hearing your whole address
arrive, correct, in the field where you are.

That is Quill Inkwell. It expands abbreviations in every Windows program. Type
a short word, press space, and Inkwell types what you saved in its place: a
phrase, an email address, a signature, a paragraph, or a template that leaves
the cursor exactly where you need it.

It is for anyone who types the same things again and again, and it was built
for screen reader users from the start. It is part of the QUILL family, and it
is free. Best of all, its abbreviations are the same ones QUILL's editor
expands: there is one list, shared by both.

## Start here

Inkwell runs quietly in the notification area. Type an abbreviation in your
browser, your email or a form, then a space or a punctuation mark, and it
expands. If you did not want it, press **Backspace** straight away and your
abbreviation comes back. Nothing you type is kept, and nothing is sent
anywhere.

These notes start with abbreviations, then cover the tools, the optional
features, the downloads, the keys, privacy and the limits.

## What you can do with it

### Expand abbreviations anywhere you type

Inkwell works in browsers, email, chat, forms, office programs, code editors,
terminals and dialog boxes. An abbreviation can be anything you can type
without a space, such as `addr`, `sig` or `;;date`. The space or punctuation
you typed stays where it is, so `btw.` keeps its full stop. A few common ones,
such as `btw`, `imo` and `asap`, are built in, so there is something to try
the moment Inkwell starts.

### One list with QUILL

Inkwell and QUILL read and write the same abbreviations. Add one in QUILL's
Abbreviation Manager and it works everywhere in Windows within moments. Add
one in Inkwell and QUILL's editor knows it. Neither program needs restarting.
Inside QUILL's own editor, QUILL does the expanding itself and Inkwell stays
out of the way, so a word is never expanded twice.

### Manage your list

**Abbreviations > Manage Abbreviations...** (**Ctrl+M**) lists everything.
Search it, filter it by category, and add, edit, turn on, turn off or delete
entries. The search finds words in any order, and a list of ten thousand
abbreviations opens and searches as quickly as a list of ten.

The fastest way to add one is **Abbreviations > New from Clipboard...**
(**Ctrl+Shift+N**). Copy some text anywhere, press Ctrl+Shift+N, and the text
is already filled in; you only choose the abbreviation. When you want to move
your list or keep a copy, **Import...** and **Export...** in the manager save
and load the whole thing, with every setting.

### Settings for each abbreviation

Each abbreviation decides for itself:

- whether it is on;
- whether only the exact spelling matches;
- its category;
- what expands it: a space or punctuation, a space only, punctuation only, or
  never;
- the programs it works in, or never works in;
- what is spoken when it expands: nothing, the abbreviation, or the text;
- whether it plays a sound;
- whether to add a space after the punctuation that expanded it.

For an abbreviation that is not case sensitive, your typing sets the case.
`btw` expands as you wrote it, `Btw` capitalises each word, and `BTW` puts it
all in capitals.

### Dates, the clipboard, and the cursor

An expansion can hold the date, the time, the day, the month, the year, your
Windows user name, or whatever is on the clipboard right now. `${cursor}` puts
the cursor at that spot once the text is typed. The user guide lists every
one.

### Templates, built step by step

You do not have to type any template code. **Build with Wizard...**, in the
window where you edit an abbreviation, lets you type the words that stay the
same and add what changes from a list: a question, a date in your format, an
optional section and more. A preview shows what it will type. **Insert
Variable...** (**Alt+V**) adds one piece at the cursor. When you press OK,
Inkwell checks the entry and says any problem in words.

### Expansions that ask you something

Put a field in an expansion, such as `${field:Name}`, and Inkwell asks for it
before typing. A small form has one labelled box per field, and a name used
twice is asked once and filled in both places. Escape cancels, and cancelling
leaves your abbreviation exactly as you typed it.

### Groups

Every category is also a group. **Groups...** (**Alt+G**) in Manage Abbreviations
turns a whole group off or on and sets the programs it works in. It also lists
abbreviations that clash.

### Libraries, and importing from other programs

**Abbreviations > Libraries...** (**Ctrl+L**) subscribes to a set of
abbreviations somebody else keeps up to date: a file, a shared folder, a web
address you agree to, a built-in set, or one of the reviewed **Community
Libraries**. Your own abbreviations always come first. **Export Group as
Library...** (**Ctrl+Shift+L**) shares one of yours.

**Abbreviations > Import Abbreviations...** (**Ctrl+O**) reads Espanso,
AutoHotkey, Beeftext, Raycast and Clipman files, and Word's AutoCorrect list. It
shows you what will come in first. **Undo Last Import** (**Ctrl+Shift+Z**) takes
it back.

### Quick Insert

Sometimes you remember what you want but not what you called it.
**Abbreviations > Quick Insert...** (**Ctrl+K**) opens a list of every
abbreviation you have turned on, with the ones you use most at the top. Type a
few letters, arrow to the one you want, and press Enter, and the text is typed
into the program you were working in. Quick Insert is also the way to reach an
abbreviation you have set never to expand on its own. In Inkwell's window, the
**Quick Insert...** button is **Alt+I**. **Hear** (**Alt+H**) reads a whole entry
without typing it, and **Review** (**Alt+R**) shows the finished text first.

### Expand on demand, and take one back

**Abbreviations > Expand the Word I Just Typed** (**Ctrl+Alt+E**) expands the
word before the cursor without waiting for a space. It works in the middle of
a word, at the end of a line, and for abbreviations set never to expand by
themselves.

If an abbreviation expands when you did not want it, press **Backspace**
before you type anything else, and Inkwell puts back exactly what you typed and
says "Undone." There is no time limit, and it works in every program Inkwell
expands in. Your screen reader's reading keys, such as Insert+Up Arrow to hear
the line, do not count as typing, so you can check first and then undo.

### Keys that work from any program

Some keys can work in every program: one to show or hide Inkwell's window, one for
Quick Insert, one to expand the word you just typed, and others to test expansion,
say whether Inkwell is running, or copy a file's path or a page's web address. None
of them exists until you choose it, because a key like that is taken away from
every other program. Choose them on the **Keys** page of **Tools >
Preferences...** (**Ctrl+,**), each with a **Change** button and a **Clear**
button.

Type the key you want and press Enter, and Inkwell says the key back. If
another QuillVille app or another program already uses it, Inkwell tells you,
and your old choice stays.

### The Inkwell key

The **Inkwell key** is one key of your choosing that runs any of Inkwell's tools
from any program. Press it, then a letter: **S** for spell check, **C** for Insert
by Alt Code, **Q** for Quick Note. **F1** after it lists the letters. Choose it
with **Change Inkwell Key** on the Keys page.

### Tools for the text in any program

These work on the text you selected, or the word you just typed, in the program
behind Inkwell. They are on the **Tools** menu, and each has a letter after the
Inkwell key.

- **Spell Check the Selection** (**F7**).
- **Spell and Define the Word** (**Shift+F7**): its letters, meanings and
  synonyms. Press Enter on a synonym to use it.
- **Change Case of the Selection** (**Shift+F3**) and **Count the Selection**
  (**Ctrl+Alt+Shift+C**).
- **Symbols and Emoji** (**Ctrl+Shift+F2**), found by name, and **Insert by Alt
  Code** (**Ctrl+Shift+F3**).
- **Copy a Table** (**Ctrl+Alt+T**): the table, row, column or cell you are in.
- **Quick Note** (**Ctrl+Alt+N**) and **Notes for Programs**
  (**Ctrl+Alt+Shift+N**).

What a tool changes goes back only where it came from, and a password field is
never read.

### Suggestions from your typing, if you want them

Inkwell can notice a phrase you type often and offer to make it an abbreviation. It
is off until you turn it on. What it learns is encrypted for your Windows account
and never sent anywhere. **Abbreviations > Suggestions from Your Typing...**
(**Ctrl+Shift+G**) lists them. Turning it off deletes everything it learned.

### Learn a list, and catch slips

- **Learn Mode** (**Ctrl+Shift+R**) says what an abbreviation would type, and types
  nothing. Use it to explore a library.
- On the **Expansion** and **Sound and Speech** pages of Preferences you can turn on
  fixes for common typos in every program, a tone for a misspelled word, and a tone
  when a word is one letter away from an abbreviation. All are off at first.

### Is it working?

- **Test Expansion Here** (**Ctrl+T**) types a test sentence in the field you were
  in, reads it back, says whether it passed, and takes it out again.
- **Statistics...** (**Ctrl+Shift+T**) says how many expansions you made this week
  and the minutes they saved. It keeps counts, never what you typed.
- **Edit > Copy Unconfirmed Text** (**Ctrl+Shift+C**) gets back an expansion that may
  not have arrived.

### A clipboard history, if you want one

Inkwell can keep a history of what you copy in any program. It is off until
you turn on **Keep a history of what I copy** on the **Clipboard** page of
Preferences. While it is on, **Alt+Shift+1** to **Alt+Shift+8** paste your
recent copies in any program, and **Clipboard > Clipboard History...**
(**Ctrl+H**) lists them all: search, pin, name, mark entries with Space and
paste them in order with Ctrl+V, or combine them into one. Copies from password
managers, sign-in windows and password fields are never kept, the history is
encrypted for your Windows account, and turning it off deletes it. If you use
Clipman, Inkwell asks before keeping a second history, and the
**Clipboard > Clipman** submenu works with it without ever changing Clipman's
own history.

### A little help from AI, if you want it

Inkwell never needs AI, and the AI never sees what you type in other
programs. If you would like help building your list, the **AI** menu is
there. **Rewrite the Selection...** (**Ctrl+Shift+W**) works on text you selected in any
program: fix its grammar, shorten it, translate it, or follow your own
instruction. You see the answer first, and can accept or reject each change.

**Ask...** (**Ctrl+Shift+8**) answers questions about your
abbreviations on the AI you choose in **Choose Your AI...**
(**Ctrl+Shift+F8**). One of the choices is the free AI the QUILL project
hosts; others are your own ChatGPT plan or your own API key. **Which AI Am I
Using** (**Ctrl+F8**) tells you which one is answering.

**Suggest Abbreviations from a Document...** (**Ctrl+Shift+A**) reads a plain
text, Markdown, Word or rich text document you choose, asks before any of its
text is sent, and shows the suggestions in a list where every check box starts
cleared. Only the ones you check are added, and a suggestion can
never overwrite an abbreviation you already have. **Add Abbreviations from a
Document...** (**Ctrl+F3**) goes a step further: it talks the list over with
you before adding anything, and needs an AI that can carry out a task, as the
menu says beside it. Either way, only the document's text goes, never its name
or folder, and only after you say yes.

### Everything else

- **Tools > Preferences...** (**Ctrl+,**) has every setting, in seven pages:
  General, Expansion, Excluded Applications, Sound and Speech, Clipboard,
  Suggestions, and Keys. Sound
  and Speech has **Play a sound when text expands**, on at first, and **App
  Sounds Play On...**, to choose where Inkwell's own sounds play.
  **Alt+Shift+M** turns those sounds off and on.
- In every list, the Applications key or Shift+F10 opens a menu of what you can
  do with the selected row, and a menu command that cannot act right now is
  dimmed.
- **Help > Find a Setting or Command...** (**Ctrl+Shift+P**) searches every
  menu at once. Type part of a name and press Enter on the row you want.
- **Help > Ask Inkwell How To...** (**Ctrl+F1**) answers a question in your own
  words from the user guide, on your computer.
- **Help > User Guide** (**Shift+F1**) opens the full guide.
- **Help > What's New** (**Ctrl+Shift+F1**) opens the short version of these notes,
  and **Help > Changelog** (**Alt+Shift+F12**) lists every change.
- **File > Back Up Family Settings...** (**Ctrl+Shift+F10**) saves the settings of
  every QUILL app on this computer in one file, and **Restore Family Settings...**
  (**Ctrl+Shift+F11**) brings them back.
- **Help > Key Card** (**Alt+Shift+/**) is one page of the keys you will use
  most.
- Inkwell keeps text sharp at 125, 150 and 200 percent display scaling and on
  monitors with different scaling, and its windows and list columns keep their
  proportions.

## Getting it

There are two downloads. Choose one.

- **Quill-Inkwell-Setup-Shared-1.0.0.exe**, the installer. It installs the
  shared QuillVille runtime if your computer does not have it yet, then
  Inkwell, with a Start menu entry and an uninstaller. It does not need
  administrator rights.
- **Quill-Inkwell-Portable-1.0.0.zip**, the portable copy. Unpack it anywhere,
  such as a USB stick. It keeps your abbreviations and settings in its own
  `data` folder beside the program. A portable QUILL in the same place shares
  them, and nothing is left on the computer when you take the stick away.

Inkwell runs on 64-bit Windows 10 and Windows 11, and nothing downloads the
first time you use it.

Most people let it start by itself: turn on **Start Quill Inkwell with
Windows** on the General page of Preferences (**Ctrl+,**). Closing the window
keeps expansion running; turn off **Close button keeps Quill Inkwell running**
on the same page if you want the close button to exit instead.

## Essential keys

| What | Keys |
| --- | --- |
| Manage abbreviations | **Ctrl+M** |
| Quick Insert | **Ctrl+K** |
| New abbreviation from the clipboard | **Ctrl+Shift+N** |
| Expand the word I just typed | **Ctrl+Alt+E** |
| Turn expansion on or off | **Ctrl+Shift+E** |
| Take back the expansion that just fired | **Backspace**, before you type anything else |
| Minimize to the tray | **Ctrl+W** |
| Edit the selected abbreviation | **Ctrl+E**, or **Enter** in the list |
| Copy the selected abbreviation's expansion | **Ctrl+C** |
| Preferences, where you choose your keys | **Ctrl+,** |
| The menu for the selected row of a list | **Applications** key, or **Shift+F10** |
| Turn Inkwell's sounds off or on | **Alt+Shift+M** |
| Find a setting or command | **Ctrl+Shift+P** |
| Get help from support | **Ctrl+Alt+F2** |

Every dialog works the same way: Escape cancels, Enter presses the default
button, and every control has a name your screen reader reads. Press **F1** on
any window or control to hear what it is for.

## Privacy

Inkwell has to notice what you type to recognise an abbreviation. Here is
exactly what that means.

- It holds at most 64 characters at a time, in memory only.
- Expansion never saves, logs or sends what you type. The one feature that learns
  from your typing, Suggestions, is off until you turn it on, and it sends nothing.
- That memory is cleared after every expansion, on Escape, on arrow and other
  movement keys, on any Ctrl or Alt combination, when you switch windows, and
  when expansion is off.
- It never decides anything from what you typed. Where to expand is decided
  only from which window is in front.
- It never expands in password managers, the Windows sign-in and lock screens,
  the Windows credential prompt, or the administrator permission prompt. You
  can add programs of your own on the Excluded Applications page of
  Preferences.
- An ordinary expansion never touches your clipboard. The clipboard is read
  only for an expansion that asks for it, and is never stored by expansion.
  The clipboard history is separate, off until you turn it on, and deletes
  everything it kept when you turn it off.
- **Ctrl+Shift+E** stops it. Safe Mode never starts it.

The AI features send only what you choose to send: your question and your
abbreviation list for Ask, a document's text after you say yes for the two
document commands, the text you selected for Rewrite the Selection, or one word for
Define with AI.

## Known limits

- **Programs running as administrator.** Windows does not let a normal program
  see what you type there, so nothing expands there. Inkwell tells you the
  first time. To use it there, start Inkwell as
  administrator too.
- **Some programs drop fast typing.** If text arrives scrambled or cut short
  in one program, turn on **Offer a copy to paste instead of typing** on the
  Expansion page of Preferences. Inkwell then offers Copy Replacement or Cancel without
  changing the text you typed. The user guide explains how to do this for one
  program only.
- **Formatting only where it is accepted.** A formatted abbreviation keeps its
  bold, italic, links and lists in Word, Outlook and web editors that accept
  formatting. Everywhere else it is typed as plain text.
- **Windows only.** There is no Mac version.

## Not done yet

- **Trying it program by program is not finished.** Inkwell is meant to work
  wherever you can type, but a careful round in particular programs, such as
  Notepad, Edge, Chrome, Firefox, Word and Outlook, with NVDA, JAWS and
  Narrator, is still to come. Press **Ctrl+T** to test a field. If something does not
  expand where you expect, please tell us where.
- **Abbreviations from Quillins.** QUILL's editor expands abbreviations that
  Quillins add. Inkwell does not yet.

Inkwell has no macros or scripting. That is on purpose.

## Your version, and updates

**Help > About Quill Inkwell** (**Ctrl+Alt+I**) says **1.0.0 (build 2)**. A
fix that comes out without a new version number is a newer build.
**Help > Check for Updates...** (**Ctrl+Alt+U**) offers it, and only looks
when you ask.

## About the shared runtime's licence

Installed Inkwell uses the shared QuillVille Runtime, which includes PyMuPDF
1.28.2 under the AGPL-3.0 licence through GLOW. Inkwell does not itself offer
GLOW. The exact source of PyMuPDF, and of every other GPL part, is published
with each release, and the portable package leaves it out.

## Getting help

The Quill Inkwell User Guide explains everything here in full, including a
troubleshooting section for when nothing expands.

Support is run by Community Access. Write to
**support@community-access.org**, or use **Help > Get Help from Support...**
(**Ctrl+Alt+F2**). It writes the message in your own mail program, with
Inkwell's version filled in, and nothing is sent until you send it. A person
reads every message.
