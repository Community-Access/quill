# Chapter 11: Making QUILL Lite yours

QUILL Lite comes ready to use, and you never have to change a thing. But it is
yours. Every everyday setting is in one window, a profile makes QUILL Lite as
small or as full as you like, and you can change the key for any command. You
can always put things back.

## Settings

All of QUILL Lite's everyday settings are in one window.

### Opening Preferences

Press **Ctrl+,** to open **Tools > Preferences**. It is one long column of
controls, with **OK** and **Cancel** at the bottom.

- **Tab** moves down the column, and **Shift+Tab** moves back up.
- **F1** on any control tells you what that one control does.
- **Nothing you change is saved until you press OK.** So Escape is always safe.

### Finding a setting

A **Find a setting** box at the top searches the
names of the settings, what your screen reader calls them, and their help text.

1. Type a word, such as "spelling".
2. Press **Down** to reach Matching settings.
3. Arrow to the one you want and press **Enter**. Focus moves to that control.

**Ctrl+F** takes you back to the search box. In the search, Enter moves you to a
setting; it does not save. Escape clears what you typed first, and closes the
window if the box is already empty. Searching never changes a setting for you,
and OK and Cancel work just as before.

### Choosing the default document folder

**Default document folder** chooses where Open and Save As start when you are
working in a new document. Leave it blank to use your Windows **Documents**
folder, or type a path or use **Choose default folder...** to pick another
existing folder. A document you already saved continues to use its own folder.

### If your settings could not be saved

Sometimes Windows will not let QUILL Lite save your settings, for example if the
disk is full. If that happens:

- Your new settings still work until you close QUILL Lite.
- QUILL Lite tells you, and the warning stays in the status bar's Message cell.
  Press **F6**, then **End**, to read it again.
- Free up some space, or fix access to the settings folder, then open
  Preferences again. QUILL Lite tries again by itself. You do not need to change
  anything or press OK.

When it works, the warning goes away. QUILL Lite also tries to save whenever you
change a setting and when you exit normally. This warning is only about your
settings. It does not mean your document was not saved.

### Every setting, in order

Here is each control in the order you meet it.

#### Profile

**Feature profile** is the same choice that Customize Features has: the five
profiles and Custom, with the same description underneath. See [Making QUILL Lite smaller (or
larger)](#making-quill-lite-smaller-or-larger), later in this chapter.

#### New documents are

**New documents are:** **Plain text** or **Rich text**. This only decides what
**Ctrl+N** makes. **New Plain Text Document** (**Ctrl+Alt+N**) and **New Rich
Text Document** (**Alt+Shift+T**) always make what their names say.

If you choose the **Notepad** or **WordPad** profile, this control changes to
match, right in front of you. So you can see what the profile chose and change
it before you press OK.

#### Theme

**Theme:** **Dark** or **Follow the system**. **Follow the system is the
default.** It uses the colours you have already chosen in Windows, so if you
have a high-contrast or dark setting there, QUILL Lite follows it. Choose
**Dark** if you want QUILL Lite dark whatever Windows is set to.

The theme only changes the screen. The colours never go into your files, so
nobody you send a document to will get grey text.

You can also switch dark mode straight from the View menu with **Alt+Shift+D**.
It says "Dark mode on" or "Dark mode off".

#### Startup and recovery

**Reopen the documents I had open last time** is on. Turn it off and QUILL Lite
starts with only what you open yourself. This is not the same as recovering
unsaved work after a crash, which happens either way.

**Offer untitled unsaved work back after a crash** is on. An untitled document
has never been saved to a file, so this copy is the only one there is. Turn it
off if you use QUILL Lite as a scratchpad and would rather it forgot.

**Write new inline notes into the file** is off, so a note stays private to
you. Turn it on and **Add Inline Note**, in a Markdown or HTML document, starts
with its "write this note into the file" box checked. Anyone who opens the file
can then read the note.

**When the caret reaches a line with an inline note:** **Play a sound**, **Say
"note"** or **Nothing**. A sound is the default.

**Problems pane lists all open files at first** is off, so the Problems pane
starts with the document you are in. Turn it on to start with every open
document.

**Start with a blank document** is on, just like Notepad and WordPad. If you
always open an existing file, turn it off, so you are not handed an empty
Untitled to close every time. Files you open by double-clicking, last session's
documents and recovered work all still appear.

#### Sharing with QUILL

**Share QUILL's abbreviation library** is off. Turn it on and QUILL Lite uses
QUILL for All's list of short forms instead of its own, so a short form you add
in either program works in both. It does nothing if QUILL is not installed.

**Share QUILL's dictionary of taught words** is off. It works the same way for
spelling: a word you teach in either editor is known to both.

In the portable copy both switches are off and cannot be turned on. A portable
copy keeps to its own folder, so it never reads or writes the QUILL on the
computer you plug it into.

#### Clipboard and updates

**Keep everything I copy in the clip library** is off. Turn it on and every
Ctrl+C is saved in the clip library by itself, not just the ones you keep with
**Ctrl+Alt+M**. The library keeps the last two hundred. It is a file on this
computer, so remember that a password you copy in QUILL Lite would be in it.

**Save after every clip the clipboard collector adds** (**Alt+Y**) is on. While
the clipboard collector is running, a document that already has a file name is
saved after each piece it collects, and you should hear "Collected and saved".
Turn it off and the collected text waits for you to save.

**Look for updates when QUILL Lite starts** is on. It looks once a day and only
speaks up if there is something new. **Ctrl+Alt+U** checks whenever you like.

**Release channel** shows which channel you are on. **Change release
channel...** opens the same window as **Help > Release Channel...**. See
[Release channels](lite-guide-12-your-files-updates-and-quill-for-all.html#release-channels),
in Chapter 12.

**Data folder...** shows where your settings are kept, and lets you move them.
A portable copy does not have this button. See [Where your files are
kept](lite-guide-12-your-files-updates-and-quill-for-all.html#where-your-files-are-kept),
in Chapter 12.

#### Spelling and autocorrect

**Check spelling as I type** is on. It is the same switch as **Tools > Spelling >
Check While Typing** (**Ctrl+Alt+F7**), which is quicker to reach while you are
writing.

**Spelling and document language** starts at English (United States).
Press **Alt+L** in Preferences. Arrow to a language. Press **F1** for help
or **OK** to keep it. Press **Escape** to leave your settings as they were.

Try French (France) with a new rich text document. Save it as a new Word file.
Word can now proof it in French. A screen reader that changes voices by
language can use a French voice. A Word file that came with its own language
keeps it. The setting does not translate the text.

If a language says "download", QUILL Lite asks before it gets the spelling
dictionary. **No** is the default. **Yes** starts a download. You can follow
the progress or cancel. QUILL Lite checks the file before using it. Safe Mode
blocks downloads. Until the dictionary is available, spelling may fall back
to English. New Word files still use your choice. To ask again, choose an
installed language and press **OK**. Open Preferences and choose French again.

**Curl quotes as I type** is off. It turns a straight quote into a matching
curly one.

**Turn two hyphens into an em dash** is off. When you type the second hyphen of
`--`, both become one long dash.

Both of these also need **Autocorrect while typing** switched on in Customize
Features. Neither ever runs in a plain text, source code or settings document.

**Correct common misspellings as I type** is off. It changes `teh` to `the`
when you type the space after it. It also needs **Autocorrect while typing** in
Customize Features, and unlike the two above it does run in plain text, because
a misspelling is as wrong in a `.txt` file as anywhere. It never runs in source
code or settings files. *Correcting misspellings as you type*, below, has the
details.

**Continue lists in plain text** is off. With it on, **Enter** in a plain text
list starts the next item, as it always does in Markdown. Chapter 6 has the
details, under *Pressing Enter in a list*.

#### What you hear

**When a command does something, give me:** **Play a sound**, **Speak the
action**, **Both a sound and speech**, or **Neither**. This is how QUILL Lite tells you that a cut, copy,
paste, undo or new selection worked. A sound is the default. Spoken words are
easier while you are still learning the sounds.

Two things happen whatever you choose. If your sound pack has no sound for a
command, QUILL Lite speaks instead of staying silent. And if a command could not
do what you asked, QUILL Lite **always says so in words**.

**When a search misses:** has the same four choices, set separately. You often
press F3 several times in a row, and hearing "Not found" spoken each time gets
tiring fast, so the sound works well here. The words are always in the
status bar too.

**Notify when a transcription or model download finishes** is on. It shows a
Windows notification when QUILL Lite is in the background. Turn it off to hear
successful results instead.

**Show Windows notifications for transcriptions and downloads** is on. Turn it
off to stop every notification for this work, failures included, and hear them
instead. Either way, each result is kept in **Help > Notifications...**.

**Notify me about AI tasks** starts at **Off**. Choose **Only when a task needs
me** to hear about questions and stopped tasks, or **Every finished turn** to
hear about each answer too.

**Spoken progress of AI tasks** is how much an AI task says while it works.
**Outcomes**, the default, says what each turn came to. **Steps** also says each
finished step. **Quiet** says only failures, results with a count, and
questions for you.

**Key that sends an AI prompt** starts at **Enter sends; Shift+Enter makes a new
line**. Choose **Control+Enter sends; Enter makes a new line** if you write long
prompts. Ctrl+Enter sends either way.

**Step budget for a project task** and **Request budget for a project task** are
for the Developer profile. Each is how much one turn of a project task may use
before it stops and asks you. 0 means no limit.

**Say a heading's level:** **before the text** or **after the text**. Before
means QUILL Lite says it all in one go, like "Heading 2, Installing". You will
still hear it after a jump, such as Ctrl+Home or landing on a search result.
After means your screen reader reads the line and QUILL Lite adds the level
afterwards, which is quieter when you are reading line by line.

#### Searching and wrapping

**Searching carries on from the other end** is on. When Find Next reaches the
end, it starts again at the top and tells you so. Turn it off and it stops and
tells you which end you are at. Then you know the word is not missing, you are
just at the bottom.

**Wrap long lines to the window** is on. Turn it off and long lines run past the
right edge of the window. **Alt+Z** on the View menu is the same switch.

#### Timing

**Shortest gap between spoken messages (ms):** from 0 to 2000. The default is 0,
which says everything as it happens. A bigger number skips anything QUILL Lite
would say too soon after the last thing. That helps if holding a key down makes
your screen reader talk too much. You do not lose anything: every message still
goes to the status bar, and **F6**, then **End**, reads it back.

**Copy unsaved work aside every (seconds):** from 15 to 600, and 30 by default.
This is how often a changed document is copied to the recovery folder. The copy
is kept beside your file, never on top of it, and it is removed as soon as you
save.

#### Editor font

**Editor font:** a read-only box showing the font and size, and a **Change
Font...** button that opens the font chooser. When you pick a font, the box
updates and QUILL Lite says the new font out loud. The same chooser is on
**Ctrl+Alt+F** (**Format > Editor Font**), where Notepad has always kept it. It
stays on the Format menu even if you switch rich text off.

#### AI help

**Use QUILL's free AI help** is off. This one works straight away, without
waiting for OK. Checking it shows you the whole agreement right then and saves
your answer. Unchecking it takes your agreement back right then. If you decline
the agreement, the check mark goes away again and QUILL Lite tells you so. See
[Chapter 10, AI help](lite-guide-10-ai-help.html#chapter-10-ai-help).

#### Windows and your files

**Make QUILL Lite My Text Editor...** and **Open QUILL Lite instead of Notepad**
are explained in [Making QUILL Lite your text
editor](#making-quill-lite-your-text-editor), later in this chapter.

#### When another program changes the file

**Watch the open file for external changes** is on. **Reload automatically
when you have no unsaved edits** is off. **Ask before discarding unsaved edits
on a conflict** is on. **External-change debounce (milliseconds)** is 750.
**Forget remembered file-change answers** takes back every "Do not ask me again"
answer when you press OK. What each one does is in [When another program
changes your file](lite-guide-03-opening-saving-and-printing.html#when-another-program-changes-your-file), in Chapter 3.

### What is not in here, and where it is instead

Some switches are on a menu instead, because you change them while you are
working. Dark mode and word wrap are in both places.

| Not in Preferences | Where it is |
|---|---|
| Announce Headings, Announce Lists | **View** (**Ctrl+Alt+F3**, **Ctrl+Alt+F5**) |
| Overwrite mode, Tab key behaviour, the status bar | **View** |
| App sounds on or off | **Tools > App Sounds** (**Alt+Shift+M**) |
| Which sound each event makes | **Tools > Sound Scheme** (**Ctrl+Alt+Shift+O**) |
| Each of the 27 areas by itself | **Tools > Customize Features** (**Ctrl+Alt+F10**) |
| What any key does | **Tools > Keyboard Manager** (**Ctrl+Alt+Shift+Space**) |
| The twelve spelling announcement settings | **Tools > Spelling > Announcements** (**Ctrl+Alt+Shift+F7**) |
| Whether you are asked about last session | The **Reopen Last Session** window itself (**Alt+Shift+F12**) |

People often look for that last one in Preferences. It lives in the window that
asks the question. See [Reopening what you had
open](lite-guide-03-opening-saving-and-printing.html#reopening-what-you-had-open), in Chapter 3.

### Taking your settings with you

**Tools > Back Up Settings...** (**Ctrl+Alt+F11**) saves your settings to a
`.qsf` file. **Tools > Restore Settings...** (**Ctrl+Alt+F12**) reads one back,
for example on a new computer.

The backup holds your preferences. It leaves out the things that only make
sense on this computer: your recent files, the documents QUILL Lite reopens at
startup, the window size, and when it last checked for an update. The backup
tells you how many file locations it left out.

When you restore, QUILL Lite tells you what happened: how many settings came
across, how many are new since the backup was made (those keep their usual
values), and how many it did not recognise. If the file has nothing QUILL Lite
recognises at all, nothing is changed, so picking the wrong file cannot reset
your editor. QUILL Lite reads only its own backups, not QUILL's.

## Making QUILL Lite smaller (or larger)

QUILL Lite has a lot in it. You may not want all of it, and you do not have to
keep it. **Tools > Customize Features** (**Ctrl+Alt+F10**) lets you switch whole
parts of the app off.

When you switch something off, it leaves the menus and its keys stop working.
You have fewer things to arrow past and fewer keys to press by accident. It is
not deleted: check it again and it comes back.

### Profiles: five ways to say it in one word

You do not have to go through the checkboxes one by one. The **Profile** box at
the top of the window offers five ready-made choices. **Choosing one sets every
checkbox below it straight away.** There is no second button to press.

Nothing is saved until you press **Save**. So you can try a profile, look at
what it would do, and change your mind.

#### Hearing what a profile does

Under the Profile box is a **read-only description you can read line by line**.
It tells you two things. First, what the profile is. Then what it would do to
your copy of QUILL Lite: how many of the 27 areas it keeps and which ones, which
ones it removes, and anything else it changes. Notepad, for example, also makes
**Ctrl+N** create a plain text document. Press **F1** on the Profile box to hear
the same thing.

When you choose a profile, QUILL Lite says a short version, like this: "Notepad
profile: 3 of 27 features on. New documents will be plain text. Nothing is saved
until you press Save." Your screen reader already reads the profile's name, and
the longer description is there for you to read at your own pace.

#### Changing your mind

**Custom puts everything back.** If you arrow onto a profile you did not mean,
choose **Custom**. Every checkbox goes back to how it was when you opened the
window.

The box also says Custom as soon as you check or uncheck anything yourself.
That is not a warning.

After you choose a profile, the checkboxes are still ordinary checkboxes. You
can change any of them. If you have changed a few and want to start the profile
over, press **Use Profile**.

#### The same profiles in Preferences

**The same five profiles are in Preferences** too, at the top, with the same
description underneath. So if you think of "make this like Notepad" as a
setting, you will find it where your other settings are. The 27 separate
checkboxes are only in Customize Features.

#### The five profiles at a glance

| Profile | Who it is for | Areas on | Ctrl+N makes |
|---|---|---|---|
| **Recommended** | Most people | 21 of 27 | plain text (unchanged) |
| **Everything** | People who want every writing tool | 26 of 27 | plain text (unchanged) |
| **Developer** | People who write code with an AI | 22 of 27 | plain text (unchanged) |
| **WordPad** | Letters and other formatted documents | 7 of 27 | **rich text** |
| **Notepad** | Quick notes, logs and settings files | 3 of 27 | **plain text** |

#### What a profile does to the menus

A profile changes the menus, not just the checkboxes. When an area is off:

- its items are gone from the menus, not greyed out;
- a submenu with nothing left in it is gone too;
- its keys do nothing;
- its commands are not in the Command Palette.

The same nine menus are there in every profile: File, Edit, View, Insert,
Format, Navigate, Tools, Window and Help. What changes is how long they are.
Everything has the longest menus. Recommended and Developer are close to each
other and a little shorter. WordPad's are about half as long as Recommended's,
and Notepad's are about a third as long.

Some items belong to no area, so **every profile keeps them**, Notepad too:

- **File:** opening, saving and recent documents, Import / Convert Document,
  Export as HTML and Export to Speech Audio.
- **Edit:** Undo, Cut, Copy and Paste, Find and Replace, and Go To Line.
- **Insert:** the date, special characters, emoji, links and breaks.
- **Navigate:** the status bar.
- **Tools:** Say or Type a Command, Say Time and Date, Indenting, the Read-Only
  Guard, File Encoding and Line Endings, Expand Abbreviations, Preferences,
  Customize Features, the Keyboard Manager and the sounds.
- **The AI Privacy Agreement** (**Ctrl+Alt+Shift+K**), so you can read it before
  you turn AI help on, and take your agreement back later. While AI help is off
  it is **Tools > AI Privacy Agreement...**. While AI help is on it is with the
  other account windows, in **Tools > AI > Accounts and Usage**.
- **View**, **Window** and **Help**, almost entirely.

The menu you open with the **Applications key** or **Shift+F10** follows the
same rule. With spell check off it has no corrections, and with the dictionary
off it has no Thesaurus or Dictionary submenu.

**If you chose Notepad or WordPad before 2.0,** the new switches start on for
you, so tables, notes, the code tools and Share are still in your menus.
Snippets, Word Prediction and Replace Jobs go, because the areas they now belong
to are off in those profiles. To get the shorter menus, choose the profile again
and press **Save**.

To get one thing back without changing profile, open **Tools > Customize
Features** (**Ctrl+Alt+F10**), check that area and press **Save**. Its menu
items and keys come back at once. The Profile box then says Custom.

#### Recommended

**Who it is for:** most people. This is what a new copy of QUILL Lite starts
with. Choose it to get back to that after experimenting.

**What you keep:** 21 of the 27 areas. Rich text, headings, Markdown and
HTML, bookmarks, the line tools, the clipboard history, printing,
abbreviations, the Selection submenu, spell check, the dictionary and
thesaurus, Matches, Go Back and Go Forward, the Command Palette, Describe
Character, text size, tables, Inline Notes, the code tools, Share and dictation.

**What goes,** and why:

- **Autocorrect.** It can change the quotes in a settings file and break it.
- **Timestamped backups.** They slowly fill a folder on your computer.
- **Go To Anything.** The Command Palette, the headings list and the bookmark
  list already cover it.
- **AI help** (artificial intelligence). It sends the text you ask about over
  the internet, so you decide.
- **Scribe for Documents.** It sends a document you choose to Pneuma
  Solutions, so you decide that too.
- **Coding.** It belongs to the Developer profile.

**What the menus look like:** nearly full. The Tools menu has no **AI** submenu,
only **AI Privacy Agreement...**, and no **Dictionary** submenu, because those
words come from the AI. **Look Up Word** and **Thesaurus** are there. There is
no Scribe for Documents or Earlier Versions on the File menu.

**Ctrl+N** is unchanged.

#### Everything

**Who it is for:** people who would rather have every writing tool and switch
off what gets in the way.

**What you keep:** 26 of the 27 areas. That is everything in Recommended, plus
autocorrect, timestamped backups, Go To Anything, AI help and Scribe for
Documents.

**What goes:** only coding, which belongs to the Developer profile.

**What the menus look like:** the longest of the five. Compared with
Recommended you gain:

- **File > Scribe for Documents** and **File > Earlier Versions...**;
- **Navigate > Go To Anything...**;
- the full **Tools > AI** submenu, and **Tools > Dictionary**, which explains
  words with the AI;
- **Tools > AutoCorrect Entries...**;
- **Window > Conversions on This Computer**.

**Before you choose it,** know these things:

- AI help and Scribe for Documents can send your text or documents off your
  computer. Nothing goes until you accept the AI agreement, or press **Send and
  Convert**.
- Every save keeps a dated copy in your data folder.
- The autocorrect rules still start off. Check the ones you want in
  Preferences. Nothing ever capitalises your sentences.

**Ctrl+N** is unchanged.

#### Developer

**Who it is for:** people who write code and want an AI to help, with every
change shown to them first.

**What you keep:** 22 of the 27 areas. That is everything in
Recommended, plus Coding, which no other profile has.

**What goes:** the same as Recommended, apart from coding: autocorrect,
timestamped backups, Go To Anything, AI help and Scribe for Documents. Project
tasks need an AI connection, so turn on AI help as well when you want to use
them.

**What the menus look like:** Recommended's menus with a few more items:

- **File > Open Project Folder...** and **Close Project**;
- **Edit > Agent Work**, which reviews and undoes what the AI did;
- two items on the View menu, for reading an AI task and the output of its
  commands;
- **Tools > Commands Allowed in This Project...**.

[Coding: project tasks, in the Developer profile](lite-guide-10-ai-help.html#coding-project-tasks-in-the-developer-profile),
in Chapter 10, shows you how to use them.

**Ctrl+N** is unchanged.

**One difference from QUILL.** QUILL's Developer profile also turns on its
Local Git commands. QUILL Lite does not have them. If you need them, use QUILL
or the Git tool you already use.

#### WordPad

**Who it is for:** anyone who writes letters, notes and other documents that
should look nice, and does not want the extra tools.

**What you keep:** seven of the 27 areas. Rich text, heading navigation, spell
check, printing, tables, text size and the Command Palette. So you can use bold,
italic, underline, headings, alignment, bullets and line spacing, and print the
result. WordPad never had a spell checker. This profile keeps one.

**What goes:** the other twenty areas.

- The line tools (Edit > Lines) and Change Case.
- The clipboard history and the Copy Tray.
- Bookmarks, abbreviations and the Selection submenu.
- Matches, and with it Find in Open Documents, Search in Files and Replace
  Across Files.
- Back and Forward, and Go To Anything.
- Describe Character, dictation, and the dictionary and thesaurus.
- Autocorrect and backups.
- **Markdown and HTML.** **Ctrl+B** in a `.md` file goes back to meaning rich
  text bold, and QUILL Lite tells you so.
- Inline Notes and Highlighted Passages, code tools and folding, and Share.
- Snippets and Word Prediction.
- AI help, Scribe for Documents and coding.

**What the menus look like:** about half as long as Recommended's. The
**Format** menu is almost full. **Edit** is much shorter: it has no Lines, Selection, Clipboard or Matches submenu.
**Navigate** has headings and the Table submenu, but no Bookmarks or Code.
**Tools** has Spelling but no Dictation, Change Case, Thesaurus, Share or
Inline Notes. The items every profile keeps are still there.

**Ctrl+N makes a rich text document.** So choosing WordPad changes a setting as
well as the checkboxes.

#### Notepad

**Who it is for:** anyone replacing Notepad. Choose it for settings files, logs,
quick notes, and anything that must stay plain text.

**What you keep:** three of the 27 areas. Printing, text size and the Command
Palette. You also keep the things Notepad users rely on: Find, Replace, Go To
Line, Select All, the date and time, Word Wrap, the font and the status bar.
**File Encoding and Line Endings** stays too, so a file saves back exactly the
way it arrived.

**What goes:** the other 24 areas.

- Rich text, so nearly all of the Format menu, and headings.
- Markdown and HTML.
- Bookmarks, the line tools, Change Case and the clipboard history.
- Abbreviations and the Selection submenu.
- Spell check, and the dictionary and thesaurus.
- Matches, and with it Find in Open Documents, Search in Files and Replace
  Across Files.
- Back and Forward, and Go To Anything.
- Describe Character, dictation, autocorrect and backups.
- Insert > Table and the Table submenu. Any tables already in a file are not
  touched.
- Inline Notes and Highlighted Passages. Notes you made are kept, and come back
  with the area.
- The code tools, the Problems pane and folding.
- Share, Snippets, Word Prediction and Replace Jobs.
- AI help, Scribe for Documents and coding.

**What the menus look like:** the shortest of the five, about a third as long as
Recommended's, but still longer than Notepad's own. **Format** has
only the editor font and **Toggle Task Done**. **Edit** is short. **Navigate** has only the status bar. **Tools** has no
Spelling, Dictation, Share or Inline Notes. The items every profile keeps,
listed above, are still there.

**Ctrl+N makes a plain text document**, and the Save As dialog stops offering
you formats you have switched off.

#### Moving between them

You can always go back. Choose **Notepad** and later **Everything**, and the
menus and keys come back. The one thing a profile does not undo is a setting
you changed by hand afterwards.

If you cannot find a command after changing profile, its area is probably off.
Open **Customize Features**, type what you are looking for in the search box,
and check the area it finds.

### Searching the list

There are 27 checkboxes, which is a lot to Tab through. Type in the search box
below the Profile box and the list narrows as you type.

It searches what an area does as well as its name. Type "curly quotes" and you
find Autocorrect. Type "dictionary" and you find Spell check. The line under the
box tells you how many are left. Press **Down** from the box to go straight into
the list.

### The 27 areas

| Area | What goes | Starts |
|---|---|---|
| **Rich text and the Format menu** | Bold, headings, alignment, bullets, spacing | on |
| **Heading navigation** | Next and previous heading, the headings list | on |
| **Markdown and HTML** | The two tag pickers, Document Language, and markup Bold | on |
| **Bookmarks** | All nine, and the list | on |
| **Line tools and change case** | Edit > Lines, Tools > Change Case | on |
| **Copy Tray, clip library and snippets** | Edit > Clipboard, and Tools > Snippets (Cut, Copy, Paste and Copy All stay) | on |
| **Printing** | Print and Page Setup | on |
| **Abbreviations** | Short forms, and the list that manages them | on |
| **Spell check** | Tools > Spelling, and checking as you type | on |
| **Dictionary, thesaurus and word prediction** | Look Up, Thesaurus, Say Word Summary, Word Prediction, and the two submenus on any word | on |
| **The Selection submenu** | F8 selecting, whole-structure selecting, marks | on |
| **Matches** | The Matches submenu (All Matches, Count Occurrences), and Find in Open Documents, Search in Files, Replace Across Files and Replace Jobs on Edit (Find itself stays) | on |
| **Go Back and Go Forward** | The trail of places you jumped from | on |
| **The Command Palette** | Ctrl+Shift+P, the search box for commands. Every profile keeps it | on |
| **Describe Character** | What the character under the cursor actually is | on |
| **Text size** | Bigger, smaller, and reset | on |
| **Tables** | Insert > Table and Navigate > Table. Tables you already have are not changed | on |
| **Inline notes and highlighted passages** | Tools > Inline Notes and Navigate > Highlighted Passages. Notes you made are kept | on |
| **Code tools and folding** | Navigate > Code, View > Problems and the four folding items | on |
| **Sharing to Mastodon, blogs and Ghost** | Tools > Share. You stay signed in, so sign out first if you want to | on |
| **Dictation** | Tools > Dictation: speaking into the document, and choosing the microphone | on |
| **Autocorrect while typing** | Curly quotes and long dashes (it does not capitalise sentences) | **off** |
| **Timestamped backups** | A dated copy kept every time you save | **off** |
| **Go To Anything** | One box that searches everything at once | **off** |
| **AI help (sends your text to QUILL's servers)** | Tools > AI: summarize, rewrite, proofread, explain, and questions about a document | **off** |
| **Scribe for Documents (sends the documents you choose to Pneuma Solutions)** | File > Scribe for Documents and Window > Conversions on This Computer: accessible Word, HTML, tagged PDF, EPUB, DAISY, MP3 and braille from Pneuma Solutions' service | **off** |
| **Coding: project tasks with an AI** | Open Project Folder, project tasks, Review Changes and coach mode | **off** |

The last six start switched off. They are still in this list, so you can find
them and switch them on whenever you like.

#### Why autocorrect, backups and Go To Anything start off

Curly quotes look lovely in a letter but can break a settings file. Backups
slowly fill a folder. And Go To Anything does a job that the command search,
the headings list and the bookmark list already share between them.

#### Switching on AI help

**AI help is off for a different reason.** Using it sends the passage you ask
about over the internet, and that is your choice to make, nobody else's. Its row
in Customize Features tells you exactly what you are agreeing to before you
switch it on. While the area is off, the whole **Tools > AI** submenu and its keys
are gone. Only the agreement stays, as **Tools > AI Privacy Agreement...**. No
AI request is sent.

**Switching it on is only the first step.** Before anything is sent, QUILL Lite
shows you the whole agreement: what is sent, what QUILL keeps, what it does not
keep, what OpenAI does with it, and how to say no. Nothing happens until you
accept.

If you switch the area on and then decline the agreement, the AI menu stays but
nothing in it will send anything. QUILL Lite does not quietly switch the area
back off for you.

You can reach the same agreement in **three places**. Use whichever you find
first:

- **Ctrl+Alt+Shift+K**, which is **Privacy Agreement...** in **Tools > AI > Accounts and Usage**, or **Tools > AI Privacy Agreement...** while AI help is off. Read it, accept
  it, or take it back. Taking it back also signs this computer out.
- **Preferences**, where a check box says *Use QUILL's free AI help*. Checking it
  shows the agreement. Unchecking it takes your agreement back.
- **Customize Features**, where switching the area on asks you straight away.

All three share one answer, so they always agree. If the agreement ever changes
in a way that matters, such as what is sent or what is kept, you will be asked
again.

#### Switching on Scribe for Documents

**Scribe for Documents is off for the same reason as AI help.** It sends a
document you choose to Pneuma Solutions, and that is your choice to make.
While it is off, there is no File > Scribe for Documents, no Conversions on This
Computer row in Window, and no connection of any kind.

Check its box here, or choose **Turn on Scribe for Documents and convert**
when QUILL Lite asks about a scanned PDF. Even then, nothing is sent until
you press **Send and Convert** in the Convert dialog, which says first what
will be sent and where. See [Chapter 17: Scribe for
Documents](lite-guide-17-scribe-for-documents.html).

#### How autocorrect works

**Autocorrect has three rules, and switching the area on does not turn any of
them on.** The area decides whether autocorrect exists at all. Three check boxes
in **Tools > Preferences** decide which rules run:

- **Curl quotes as I type**
- **Turn two hyphens into an em dash**
- **Correct common misspellings as I type**

All three start off. So after you switch the area on, you also need to check the
rule you want. They are separate because plenty of people want the long dash but
not the curly quotes, or the spelling fixes and nothing else.

The two typography rules never run in a plain text, source code or settings
document, whatever the boxes say. A curly quote in a `.json` file would break
it. Misspelling correction runs in plain text, Markdown and rich text, and never
in source code or settings files.

QUILL Lite does **not** capitalise the start of a sentence.

#### Correcting misspellings as you type

With the rule on, QUILL Lite fixes the misspellings almost everybody makes the
moment you finish the word. Type `teh` and a space and it becomes `the `; type
`recieve` and press **Enter** and it becomes `receive` before the new line
starts. You hear the word-corrected sound and "Corrected to the", because your
screen reader only echoes the space and would never tell you the word changed.

The built-in list has about 350 common English misspellings, such as `teh`,
`seperate`, `definately`, `occured`, `untill` and `wierd`. Your capitals are kept: `Teh` becomes `The`,
and `febuary` becomes `February`. Brackets, quotes and punctuation round the
word stay where they were, so `(recieve,` becomes `(receive,`.

It never touches:

- a word typed all in capitals, such as `TEH`, which is far more often an
  acronym than a mistake;
- web addresses, email addresses and paths, or any word with a full stop,
  slash, colon, `@`, digit or underscore inside it, so `teh.example.com` and
  `adress@example.com` stay as typed;
- anything inside backticks or a fenced code block in Markdown;
- source code and settings files, by their name, the same list that keeps
  spell-check-as-you-type quiet in them.

**Taking one back.** **Ctrl+Z** straight after a correction puts back exactly
what you typed, as one undo step. QUILL Lite then leaves that word alone in this
document for the rest of the session: type the space again and the word stays,
and the status bar says "Kept teh as you typed it".

#### AutoCorrect Entries (Alt+Shift+9)

**Tools > AutoCorrect Entries...** (**Alt+Shift+9**) shows every correction, the
built-in ones and yours, one per row: "teh becomes the, built in".

- **Find** narrows the list as you type.
- **Corrections** is the list. **Enter** or **Space** on a row edits it.
- **Add...** makes a correction of your own: the word as you mistype it, what it
  should become, and whether case must match exactly. For example, `qill`
  becoming `QUILL`. The word must be letters only (an apostrophe inside is
  fine); what it becomes may be several words.
- **Edit...** changes the row you are on. Editing a built-in one keeps your
  version beside it, and the row says "built in, changed by you".
- **Turn Off** stops the correction you are on without deleting it, and the row
  ends in "stopped". The same button, now **Turn On**, starts it again. Use this
  when a correction keeps changing a word you meant.
- **Remove** deletes one of yours. On a built-in one you changed or turned off,
  it puts it back as it shipped. A built-in correction cannot be deleted, so
  Remove on one turns it off instead and tells you so.

Every button says what it did, and your changes are kept when you close the
window.

Your corrections are kept in your abbreviation list, under the category
**AutoCorrect**: QUILL Lite's own list, or QUILL's if Preferences says share
it, in which case QUILL and QUILL Lite share your corrections too. Turning
**Abbreviations** off in Customize Features does not turn your corrections off.
The window needs the **Autocorrect while typing** area switched on, like the
rule itself.

**Limits.** The built-in list is English only. A correction happens when a
space or **Enter** ends the word. AutoCorrect fixes known misspellings, not
every misspelling; **F7** and the spell check as you type still find the rest.

#### What can never be switched off

**Tools > Preferences** and **Customize Features** always stay, so you can
always get back to your settings. So do **File Encoding and Line Endings** and
the other items listed in [What a profile does to the
menus](#what-a-profile-does-to-the-menus).

## Changing what a key does

You can change the key for any command in QUILL Lite. Open **Tools > Keyboard
Manager...** (**Ctrl+Alt+Shift+Space**).

1. The list shows every command and its key. Type part of a command's name to
   find it.
2. Press **Enter** on the command you want.
3. Press the new key.
4. Press **Save** when you are done.

### Finding out what a key already does

Want to know whether a key is free? Press **Record a Key**, then press the key.
QUILL Lite tells you what it does now, for example "Ctrl+S is File > Save", or
tells you it is free.

While Record a Key is on, every key you press in the search box is looked up
instead of typed. To stop, press **Escape** or **Tab**, or press **Record a
Key** again. Escape keeps the Keyboard Manager open and says "Recording off.
No key was changed." Tab moves to the next control and says "Recording off."
Neither one changes any key.

### When a key is taken

If you choose a key another command already uses, QUILL Lite tells you which
command has it and asks if you want to take it. If you say yes, that other
command is left with no key until you give it one.

### When another program has the key

Some programs take a key for the whole of Windows. Google Drive takes
**Ctrl+Alt+G**, for example, and there are others. When that happens, the key
never reaches QUILL Lite, even while you are typing in it. The command is fine;
the key just goes to the other program.

QUILL Lite warns you about this. Record a Key says the key is "already claimed
by another application running on this computer", and the Keyboard Manager says
so if you pick one. It is only a warning, so you can keep the key if you want
it. It may work again when that other program is closed.

Windows does not tell QUILL Lite which program has the key, so it cannot tell
you either.

### What cannot be changed

- **The Insert key cannot be used.** Your screen reader needs it, and you would
  need it to get your key back.
- **A key on its own**, without Ctrl, Alt or Shift, cannot be used either. It
  would just type itself.

### Putting things back

- **Reset to Default** puts the command you are on back to its original key.
- **Reset Everything** does that for every command, after asking you first.
- Nothing is saved until you press **Save**. Press **Escape** to leave with your
  keys just as they were.

**Check for Problems** looks over all your keys at once. It tells you about a
key used twice, a key QUILL Lite cannot read, or a key Windows will accept but
never actually send to a menu, which would leave it doing nothing.

Only the keys you changed are saved. That way, if a later version of QUILL Lite
improves a key you never touched, you still get the improvement.

## Making QUILL Lite your text editor

When you open a text file from File Explorer or your desktop, Windows opens it
in Notepad. You can have it open in QUILL Lite instead. There are two ways, and
you can use either one or both. Both are in Preferences (**Ctrl+,**), under
**Windows and your files**, with a line that tells you which program opens in
place of Notepad right now.

### Choosing QUILL Lite in Default apps

Windows lets you choose which app opens each kind of file. QUILL Lite cannot
make that choice for you, but it can take you straight to the right place.

1. Open Preferences (**Ctrl+,**) and, under **Windows and your files**, press
   **Make QUILL Lite My Text Editor...**.
2. Read the short message, then press **OK**.
3. Windows Settings opens on the Default apps page for QUILL Lite. It lists
   file types such as .txt, .md and .rtf, each with the app that opens it now.
4. Choose **.txt**, pick **QUILL Lite** in the list that appears, and choose
   **Set default**.
5. Do the same for any other type you want QUILL Lite to open. Leave the rest
   as they are.
6. Close Settings with **Alt+F4**.

From now on, pressing Enter on a .txt file opens it in QUILL Lite. QUILL Lite
is also in the **Open with** list when you press the Applications key on a
file.

On Windows 10, Settings opens on the general Default apps page instead. Choose
**Choose default apps by file type**, find .txt, and pick QUILL Lite.

To change your mind, go back to the same page and pick Notepad, or any other
app, for that type.

### Opening QUILL Lite instead of Notepad

Some programs open Notepad by name, and so does typing "notepad" in the Run
box. Default apps does not change those. If you would like QUILL Lite to open
every time anything asks for Notepad, check **Open QUILL Lite instead of
Notepad** in Preferences, under **Windows and your files**. It is off until you
turn it on.

Three things to know first:

- It changes Notepad for everyone who uses this computer, not just for you.
- Windows asks for administrator approval. If your account is not an
  administrator, somebody with an administrator password will need to approve
  it.
- To undo it, clear the same checkbox and press OK. The checkbox always shows
  whether it is on right now.

To turn it on:

1. Open Preferences (**Ctrl+,**) and, under **Windows and your files**, check
   **Open QUILL Lite instead of Notepad**. Then press **OK**.
2. Read the message and choose **Yes**.
3. Approve the Windows prompt that follows.
4. QUILL Lite tells you when it is done.

On Windows 11 there is one more step. The newer Notepad has a shortcut of its
own, called an app execution alias, that can still open it. QUILL Lite offers
to open the page where you turn that off. Choose **Yes**, find **Notepad** in
the list, and turn it off. To get there yourself, open Settings, then Apps,
then Advanced app settings, then App execution aliases.

When QUILL Lite opens in place of Notepad, you get the file Notepad was asked
to open, or a new blank plain text document if there was none. If a program
asked Notepad to print a file, QUILL Lite opens it instead, and **Ctrl+P**
prints it.

If you uninstall QUILL Lite while this is on, the uninstaller puts Notepad back
for you. If you use a portable copy, turn it off before you delete the folder.

## What you learned, and where to go next

Preferences (**Ctrl+,**) holds your everyday settings. Customize Features
(**Ctrl+Alt+F10**) changes what is on the menus, one area at a time or all at
once with a profile. The Keyboard Manager (**Ctrl+Alt+Shift+Space**) changes any
key. All three can be put back the way they were.

If you are curious about AI help, the tutorial *Asking a question about a
document* walks you through switching it on.

Next, Chapter 12, Your files, updates and QUILL for All, explains where QUILL
Lite keeps things and how to get new versions.

---

- Previous: [Chapter 10: AI help](lite-guide-10-ai-help.html)
- Next: [Chapter 12: Your files, updates and QUILL for All](lite-guide-12-your-files-updates-and-quill-for-all.html)
- [Contents](../userguide.html)
