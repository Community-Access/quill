# Quill Inkwell changelog

## 1.0.0

- **Help always opens the guide.** If you installed without the documentation, the
  same page opens on the website.
- **The Inkwell key**, optional and none until you choose it on the Keys page:
  any key or combination, such as F12 or the grave accent. Press it, then a
  letter, to run a command in any program; F1 lists the letters, pressing it
  twice types the key, and the letters can be changed.
- **Tools for the text in any program.** Spell Check the Selection (F7),
  Spell and Define the Word (Shift+F7) with synonyms to put in its place,
  Change Case (Shift+F3), Count (Ctrl+Alt+Shift+C), Copy a Table (Ctrl+Alt+T), and
  selecting between two marks with the Inkwell key, B and N. What changes is
  put back only where it came from; a password field is never read.
- **Symbols and Emoji** (Ctrl+Shift+F2), every emoji and symbol found by name,
  and **Insert by Alt Code** (Ctrl+Shift+F3), with favourites and your own codes.
- **AI on the selection** (Ctrl+Shift+W): twenty presets, saved prompts or your
  own words; Replace, Review Each Change word by word, or Copy.
- **Quick Note** (Ctrl+Alt+N and the tray) saves to Quill Notes in Documents,
  and **Notes for Programs** keeps a note of your own for each program.
- **Ask Inkwell How To** (Ctrl+F1) answers from this guide, on your computer.
  **Copy Last Announcement** (Ctrl+F9) copies what Inkwell said last.
- **User Guide** (Shift+F1) is in the Help menu. Without the guide on your
  computer, it opens on the website.
- **Find a Setting or Command** says each command's key after its name.
- **Open Link and Open Folder in Clipboard History.** Ctrl+K opens an entry that is a web address in your browser, and Ctrl+E shows an entry that is a file or folder in File Explorer. Each is available only on the right kind of entry.
- **Pictures in the clipboard history.** A copied picture is kept, encrypted, and described by its size and shape, such as "Image, 1024 by 768, 3.1 MB, from Edge". Pasting one pastes the picture. The 50 most recent are kept, and one over 40 MB is skipped.
- **Clipman's entries beside Inkwell's.** When Clipman is on your computer, Clipboard History lists Clipman's entries after Inkwell's, read fresh from Clipman as the window opens and again on F5. Inkwell only reads them; a password Clipman asks for is forgotten when the window closes.
- **Test Expansion Here.** Ctrl+T, or a Test Expansion key of your own from anywhere, types a test sentence in the field you are in, reads it back and says passed, failed, cannot tell or not tested; a passed test takes the sentence out again.
- **Copy Unconfirmed Text.** When an expansion may not have arrived as typed, Inkwell keeps it and says the real keys to get it: open Inkwell, then Edit > Copy Unconfirmed Text (Ctrl+Shift+C).
- **Is Inkwell running?** A Running key of your own says from anywhere whether Inkwell is running and whether expansion is on, paused, starting or off in Safe Mode.
- **File holds three rows.** Import Abbreviations (Ctrl+O) and Undo Last Import (Ctrl+Shift+Z) are in the Abbreviations menu now; File has Back Up, Restore and Exit.
- **Hear and View in Quick Insert.** Hear (Alt+H) says and brailles the whole entry with every question and date in words, typing nothing; View (Alt+W) opens it in a read-only window that stays open while you work and reopens at the line you left.
- **Statistics.** Ctrl+Shift+T: this week's expansions and the minutes they saved, your most used abbreviations and those not used in 90 days. Counts only, never what was typed.
- **Your own order.** In Manage Abbreviations, Alt+Up and Alt+Down move an entry and say its new neighbour, Ctrl+Shift+M moves it to another category, and Ctrl+Shift+S sorts A to Z; a new entry goes in at its alphabetical place.
- **Expands from a braille keyboard.** An abbreviation typed from a braille display's keyboard through NVDA, or by an on-screen keyboard or AAC program that sends characters rather than keys, now expands; before, those characters cleared what Inkwell had seen typed.
- **Typing chosen per screen reader.** Inkwell finds out whether NVDA, JAWS or Narrator is running and types with the method set for that reader and program; at first every reader uses real keys, the method with a field result.
- **Formatted expansions are checked too.** After a formatted paste Inkwell reads the field back; if it cannot see the text, it says so and keeps it for Copy Unconfirmed Text.
- **Typing echo and punctuation.** The guide says where NVDA, JAWS and Narrator keep these; Inkwell leaves them to your screen reader.
- **Libraries.** Abbreviations > Libraries... (Ctrl+L) subscribes to a library
  file, a folder on a share, or an https web address (asked first, then checked
  at most once a day), and to the community page's reviewed libraries. Your own
  abbreviations come first, then libraries in the order you set; a clash is
  said when you subscribe, when a library updates and when you save. Updates
  are said with their counts, or wait while a library is pinned. Library
  entries are read only (Copy to My Abbreviations makes yours), and one that
  presses keys or waits is off until you allow it. Export Group as Library...
  (Ctrl+Shift+L) publishes a group; a folder everybody can write to is a team
  library that warns rather than lose an edit. Built-in Markdown, HTML and
  Folders libraries, and `${folder:Downloads}` for a folder's path.
- **Copy where you are.** Copy Path and Copy Web Address keys, chosen on the
  Keys page: the focused File Explorer item's full path, or the browser's
  address, to the clipboard.
- **Choices for one abbreviation.** Entries that share an abbreviation open a short
  list titled, for example, "sig: 2 choices". Enter types the one you pick, and
  Escape types nothing.
- **Whole word, anywhere in a word, or the moment it is typed.** Each
  abbreviation can expand at the end of a longer word (Expand anywhere in a
  word), or as soon as its last letter is typed with no space (Expand the
  moment its last letter is typed). Both are off at first.
- **Never in these programs.** The Programs window can list the programs an
  abbreviation, or a whole group, never expands in, as well as the only
  programs it expands in.
- **Typing or pasting per group and per abbreviation.** How It Arrives in
  Groups, and How it arrives in the edit window. The abbreviation's choice wins,
  then its group's, then the program's.
- **Learn mode** (Abbreviations > Learn Mode, Ctrl+Shift+R). Typing an
  abbreviation says what it would type, and types nothing.
- **Near misses**, opt-in. A word one letter from an abbreviation plays a tone,
  and can say "Did you mean sig?". The Expand Word key then expands it.
- **AutoCorrect everywhere**, opt-in. Common typos are fixed in every program,
  in the right case. Backspace takes a fix back for good, and links, email
  addresses and paths are left alone.
- **Live spelling alert**, opt-in. A tone when you finish a misspelled word.
- **A sound for each outcome**: expanded, taken back, refused, waiting, library
  updated, clip pasted, corrected and near miss. When an action works chooses
  sound, speech, both or nothing. A failure is always spoken.
- **Pause Clipman** now also covers a formatted abbreviation, which goes
  through the clipboard.
- **Suggestions from your typing**, off until you say Yes. Inkwell notices a
  phrase of 3 to 12 words you type 5 times in 14 days, plays one sound, and
  offers it in Abbreviations > Suggestions from Your Typing (Ctrl+Shift+G):
  Make Abbreviation with a short form you can change, Not This One, or Not in
  This Program. Until then a phrase is only a scrambled number; everything is
  encrypted for your Windows account, forgotten after 14 days unseen, never sent
  anywhere and never in a family backup. Learn only in the programs you choose,
  Pause Learning for an Hour (Ctrl+Alt+P), Show What Inkwell Has Learned
  (Ctrl+Alt+W) and Forget Everything Learned (Ctrl+Alt+Shift+F). Turning it off
  deletes everything it learned. Never in password boxes, password managers,
  sign-in windows, excluded programs, QUILL's editor or dictation.

- **Both clocks.** `${time:12-hour}` types 2:30 PM and `${time:24-hour}` types 14:30, both in Insert Variable with an example. A time style (setting `plain_time_style`: as before, 12-hour, 24-hour or the Windows short time) sets what a bare `${time}` and `${datetime}` type in abbreviations and snippets; as before, the default, changes nothing anyone wrote.
- **Templates in the edit window.** Insert Variable... (Alt+V) in the
  abbreviation edit window opens a menu of every piece of template syntax,
  grouped as questions, sections, dates and times, calculations, other entries,
  keys, formatting and text from elsewhere; a row that needs a name asks for it
  in plain words, and the result goes in at the caret, a section with its end
  already after it. The edit window also has Other triggers (Alt+O), Works in
  with Programs... (Alt+G), and The abbreviation is a pattern (Alt+R). OK checks
  the entry first and says each problem in words -- an unclosed section, an
  unknown keyword, a bad calculation or date, a missing or looping nested
  abbreviation, an invalid pattern, and every trigger conflict -- with Go Back
  and Fix the default and Save Anyway beside it. Deleting an abbreviation other
  entries bring in says how many use it first. The same window in QUILL and
  QUILL Lite.

- **Groups and program rules.** Groups... (Alt+G) in Manage Abbreviations
  lists every category as a group, such as "Work, on, 12 abbreviations, every
  program". Space turns a whole group off or on without deleting anything, and
  each abbreviation keeps its own Enabled setting; Programs... sets the programs
  every abbreviation in the group expands in. Conflicts below the list says
  every shared trigger and every trigger that starts another, with its group.
  An abbreviation's own Programs window lists the programs it works in, added by
  name or from the programs running now.

- **Quick Insert says what an entry is.** Each row has an About column, read
  with the row: "3 lines, 2 fields: Name, Date". Review... (Alt+R) shows the
  finished text exactly as it will be typed, and the questions it will ask,
  before anything is typed; Group narrows the list to one group.

- **Import from other expanders.** Import... in Manage Abbreviations now
  reads Espanso, AutoHotkey, Beeftext, Raycast and Clipman exports, a Quill
  Inkwell or QUILL backup, and Microsoft Word's AutoCorrect list, which it asks
  Word for. A preview says how many entries come in, how many triggers you
  already have and what was left out and why, before anything changes; the
  entries go into a group you name, and a trigger you already have keeps yours
  unless you choose to replace it or keep both. Extra triggers now count as
  conflicts on both sides. Programs whose export format is not documented are
  listed as needing a sample file, with the reason. Undo Last Import (Alt+M)
  takes the most recent import back in one step, even after a restart, and
  names any imported entry you changed since.

- **A snippet's date is the long date.** The date variable in a snippet now
  types the long date, as it always has in an abbreviation, so the same text
  gives the same date wherever it is used.

- **Build a template step by step.** The Template Builder (Build with
  Wizard... in New Abbreviation and Edit Abbreviation; section 6d of the user
  guide) makes a template without any template code. Type the words that stay
  the same and add what changes each time from a list, answering only that
  kind's questions: a question to answer, today's date or the time in a format
  you pick (12-hour and 24-hour time among them, and days such as a week from
  today or next Monday), an optional section, a section that depends on an
  answer, a calculation, repeated rows, another abbreviation or snippet, keys to
  press, formatting, or the cursor, clipboard or your user name. Each piece
  shows in words, in the text and in a Pieces list where it can be changed,
  moved or removed. A preview shows what the template will type with sample
  answers and today's date, problems are said in words with the piece they
  belong to, and Try with my own answers shows the real result before you use it.

- **A clipboard history, off until you turn it on.** On the new Clipboard page
  of Preferences, Keep a history of what I copy keeps what you copy in any
  program, encrypted for your Windows account; copies from password managers,
  sign-in windows and password fields are never kept, and turning it off asks
  first and deletes everything it kept. While it is on, Alt+Shift+1 to
  Alt+Shift+8 paste the eight most recent copies in any program. QUILL uses
  Alt+Shift+9 and Alt+Shift+0, so the ninth and tenth have no key until you choose one.
  The new Clipboard menu has Clipboard History (Ctrl+H) -- search, pin, name,
  delete, copy back, mark with Space, unmark with full stop, clear marks with
  slash, Paste in Order one entry per Ctrl+V, and Combine -- Append Mode
  (Ctrl+Shift+J), Speak Clipboard (Ctrl+Shift+S), Clear Clipboard
  (Ctrl+Shift+Delete), Stop Paste in Order (Ctrl+Shift+O), and twelve clip
  slots shared with QUILL's Copy Tray. Every clipboard key can be changed on the
  Keys page. A command that cannot act is dimmed and its key says why.

- **Expansion in other programs.** A mouse click now ends the Backspace undo,
  and a Backspace that cannot undo is no longer lost. Expand Word works for
  abbreviations that start with punctuation, such as :sig. Formatted
  abbreviations keep their formatting in Word, Outlook and web editors that
  accept it, and are typed as plain text everywhere else. Entries that press
  keys stop safely if the window changes. When Inkwell borrows the clipboard
  and puts it back, the restored text is no longer recorded again by Windows
  clipboard history, Clipman or Inkwell's own history.

- **Works with Clipman.** If Clipman is running when you turn the history on,
  Inkwell asks whether to keep using Clipman (the default) or keep a history
  too. Clipboard > Clipman opens Clipman's history, sends the clipboard or
  marked entries to it, imports its history (asking for its password once, and
  not keeping it), turns entries you copied inside Clipman into abbreviations,
  and can pause Clipman while Inkwell pastes. Inkwell never changes Clipman's
  own history.

- **Back Up and Restore Family Settings in the File menu.** File > Back Up
  Family Settings... (Ctrl+Shift+F10) saves one zip with the settings of every
  QUILL app on this computer, Quill Inkwell's settings and your abbreviations
  among them, so you can move to a new computer without QuillVille or another
  app. File > Restore Family Settings... (Ctrl+Shift+F11) reads one back: it
  says which apps it changes, stops if another QUILL app is open and names it,
  and asks first, with No the default. Nothing is written until a QUILL app next
  starts with no other open. The same rows and keys as Quill Radio, QUILL Cast,
  QUILL Player, QUILL Scan and Quill Weather.

- **Fields and choices work in other programs.** An abbreviation with a
  fill-in field or a choice (section 6a of the user guide) now asks before it
  types in any program, as it always did in QUILL's editor; it used to type the
  field's own text instead. A snippet's choice now offers every option,
  including the first, which used to become the question and could never be
  chosen. The Expand Word key now follows the same rules as typing the
  abbreviation: an entry kept to certain programs expands only there, the case
  you typed carries over, and fields ask first.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and Quill Inkwell never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while Quill Inkwell is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Preferences, or in Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart Quill Inkwell. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and Quill Inkwell cannot reach it, Notifications says so once, and Quill Inkwell still never starts a second voice over your screen reader.

Quill Inkwell 1.0.0 is its first public release, and it has not been published
yet. The testing build is **1.0.0 (build 2)**. First, the work since the first
build, grouped by subject; then the first build itself.

### Preferences in pages, and Backspace that always undoes (2026-12-28)

- **Preferences has pages.** **Tools > Preferences...** (Ctrl+,) now has five
  pages: General, Expansion, Excluded Applications, Sound and Speech, and Keys.
  It opens on the page you used last, and Find a setting searches all of them.
  The settings that were check items on the Options menu are there now, and the
  Options menu is gone: its keys Ctrl+Alt+W, Ctrl+Alt+M, Ctrl+Alt+C,
  Ctrl+Alt+P, Ctrl+Alt+A and Ctrl+Alt+X are free again.
- **Choose your system-wide keys in Preferences.** The show and hide key, the
  Quick Insert key and the Expand Word key moved from the File menu to the Keys
  page. Each shows the key it has now, or None, with a Change button and a
  Clear button. A key another program or QuillVille app already uses is still
  refused, in one sentence.
- **Excluded Applications is a page of Preferences.** Type a program's file
  name, or pick one that is running, and press Add; select one and press Remove
  or Delete. It used to be a window of its own with one name per line.
- **A View menu, an Edit menu and a Tools menu.** View has Minimize to Tray
  (Ctrl+W). Edit has Copy Expansion (Ctrl+C), which copies the selected
  abbreviation's expansion. Tools has Preferences and App Sounds. The
  Abbreviations menu adds Edit Abbreviation (Ctrl+E), and its Expand in Other
  Applications (Ctrl+Shift+E) is a check item. File keeps Back Up and Restore
  Family Settings and Exit (Ctrl+Q).
- **Menus say what can act now.** A command that cannot act is dimmed when its
  menu opens, such as Copy Expansion with no abbreviation selected, or New from
  Clipboard with nothing on the clipboard. Pressing its key anyway says why, for
  example "No abbreviation selected."
- **Context menus in every list.** The Applications key or Shift+F10 opens a
  menu for the selected row in the main window, Manage Abbreviations, Quick
  Insert and the Excluded Applications list. The first row is what Enter does,
  and every row shows its key. Enter in the main window's list edits the
  abbreviation. Manage Abbreviations also has Duplicate (Ctrl+D), and Ctrl+C
  and Delete work on its list.
- **Backspace undoes an expansion with no time limit.** It used to work for only
  a few seconds. Now Backspace takes back the last expansion until you type
  something else, move the caret or move to another field, and Inkwell says
  "Undone." Screen-reader reading keys, such as Insert+Up Arrow, do not count
  as typing, so you can check the line first and then undo. A Backspace pressed
  while the undo is still being typed is applied after it, and the same
  expansion is never undone twice.
- **One key press is one key press with JAWS.** JAWS catches some keys and
  sends its own copy a moment later; Inkwell used to count both, so a
  Backspace could undo and then delete a character too. The copy is now counted
  as the same key.
- **Reading keys leave expansion alone.** While Insert or CapsLock is held as
  your screen-reader key, arrows and other keys are reading commands, so they
  no longer cancel an abbreviation you are part way through typing, or the
  chance to undo one.
- **The first expansion is as quick as the rest.** Inkwell now gets Windows'
  accessibility connection ready in the background when it starts, so the
  first expansion no longer pauses.
- **Play a sound when text expands.** A new setting on the Sound and Speech page,
  on at first. Turn it off to expand silently; an abbreviation whose own Sound
  is set to always or never play keeps its choice. The expand sound itself is
  now a short, soft cue.
- **No dictation in Inkwell.** Quill Inkwell is an abbreviation expander only.
  Dictating into other programs is QUILL Transcribe's work, and QUILL and QUILL
  Lite's Dictate in Other Programs now starts QUILL Transcribe. If you chose a
  Dictate Anywhere key or dictation settings in an earlier test build, QUILL
  Transcribe takes them over the first time it starts.

### F1 answers in every window (2026-12-23)

Every Quill Inkwell window now says what it is for when you press F1, and
every control has help of its own. F1 reads the help for the control you are
on first, then what the window is for.

### A portable copy is told when only the installer is new (2026-12-22)

When a newer version had no portable download yet, **Help > Check for
Updates** told a portable copy of Quill Inkwell it was up to date. It now
says the new version has only the installer, that the installer would set
up a separate installed copy, and that nothing was changed. An installed
copy is still offered the installer. An automatic check
stays silent about it, as it does when there is nothing new.

### Use the tray menu throughout the day (2026-12-16)

You can open the tray menu as often as you like. Closing it releases its
temporary menu items. Earlier builds kept them until exit and
could run out of window IDs.

### The Command Palette key (2026-12-14)

**Help > Find a Setting or Command** opens on Ctrl+Shift+P, the key that
opens the Command Palette in every QUILL app. It was Ctrl+Alt+Shift+S.

### A library that cannot be read is kept, not replaced (FUX-05, 2026-11-24)

When `abbreviations.json` could not be read, Inkwell started with its built-in
abbreviations, and the next save wrote them over your file, with nothing said.
It now copies the damaged file aside first, as
`abbreviations.damaged-<date>-<time>.json` beside it, and says once where it
is: "Your abbreviation library could not be read, so Quill Inkwell started
with its built-in abbreviations. Your library was kept as ...".

### An empty list says how to make a first entry (2026-11-24)

With every abbreviation deleted, the list said nothing. A **Getting started**
line before it now says "No abbreviations yet. Manage Abbreviations (Ctrl+M)
makes one, or New from Clipboard (Ctrl+Shift+N) saves the copied text as
one.", and the window opens with focus on it until there is an entry
(FUX-09).

### F1 says why an abbreviation will not expand (2026-11-24)

F1 on an entry marked "(disabled)" in the main window's list says that typing
it does not expand it, and that Enable/Disable (Alt+B) in Manage Abbreviations
(Ctrl+M), or Enabled in the entry's Edit dialog, turns it back on.

### The actual result, said once (2026-11-23)

- **Import and Export in Manage Abbreviations say where, and no box.** Export
  says "Exported 42 abbreviations to abbreviations.json in Documents."
  instead of a box with only a count. Import says how many it added from
  which file, how many were already in your list, and how many entries it
  could not use because they had no abbreviation or no text; it used to call
  all of those "duplicate IDs". A file that cannot be read or written still
  gets a box.
- **Help > Activity... (Shift+F9) and Help > Repeat Last Result (F9).** A
  result you missed can be heard again, and Activity keeps it with an Open
  Folder button.

### Settings that stick, and a damaged settings file (2026-11-20)

A preference you changed could be saved after a newer
change that Inkwell saved straight away, and the older choice came back after
a restart. Exit could also rewrite a save that had failed over a newer one
that worked. Settings are now written in the order you made the changes. A
settings file with a value Inkwell cannot use, such as an unreadable version
number, no longer stops Inkwell starting. It is copied beside itself, and
Inkwell says once where the copy is.

### Sound scheme (2026-11-02)

- **A second sound scheme: VS Code Signals** (2026-11-02). Quill Inkwell plays
  the QUILL family's sound scheme, and there are now two: Ink, still the
  default, and VS Code Signals, the accessibility signal sounds from Visual
  Studio Code, used under the MIT licence. Choose in the Sound Scheme window
  of QUILL or QUILL Lite, or in QUILL's setup wizard, and Quill Inkwell plays
  it from the next time it starts. Anything it has no sound for stays quiet,
  or is spoken instead.

### AI (2026-11-01)

- **An AI menu** (Alt+I). Quill Inkwell can now use the same AI as the rest
  of QuillVille, and signs in on its own, as QUILL Inkwell. **Choose Your AI**
  (Ctrl+Shift+F8) picks QUILL's free AI, your ChatGPT plan, GitHub Copilot,
  Codex or your own key; **Which AI Am I Using** (Ctrl+F8) says which is in
  use, and so does the new **AI** line in the window, where Enter opens Choose
  Your AI. **Use My ChatGPT Subscription** (Alt+F5), **Use My Own AI Key**
  (Alt+F2), **AI Usage** (Ctrl+Alt+Shift+F2) and **Privacy Agreement**
  (Alt+Shift+F2, because Ctrl+Alt+Shift+K chooses the Quick Insert Key) are
  there too. Safe Mode turns all of it off. User guide: section 20.
- **Ask** (Ctrl+Shift+8) about your abbreviations. Your list goes with each
  message, by abbreviation and expansion, most used first. Nothing you type in
  other programs is ever read or sent.
- **Suggest Abbreviations from a Document** (Ctrl+Shift+A). Pick a plain
  text, Markdown, Word or rich text document, say yes to sending its text
  (No is the default, and the question says how much goes and to which AI),
  and check the suggestions you want in a list where every box starts
  unchecked. Only the checked ones are added, and one you already have is
  never suggested.
- **Add Abbreviations from a Document** (Ctrl+F3), an AI task. Say what you
  want, pick the document, say yes to sending its text, and talk the set over
  with the AI, which can read the abbreviations you already have. Before
  anything is added you see every entry as "abbreviation -> expansion", with
  any that clashes with one of yours left out and shown beside it. Apply adds
  them; Don't Apply adds none. Needs GitHub Copilot or Codex; with another AI the
  item says "(needs Copilot or Codex)" and sends nothing.
- **The Quick Insert button is now Alt+N.** Alt+I is the AI menu, and when a
  button and a menu share a letter Windows presses the button. Ctrl+K still
  opens Quick Insert.

### Display scaling and licensing (2026-10-31)

- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Inkwell does not itself expose GLOW. Its exact source, and that
  of every other GPL, LGPL or AGPL part, is published with each release.
  Portable editions leave GLOW, and with it PyMuPDF, out. See Licences and
  Notices.
- **Sharp text at any display scaling** (2026-10-31). Quill Inkwell now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off,
  for diagnosing a display problem (#1702). User guide: "Text looks blurry, or a window is the wrong size".
- **Pygments in the notices** (2026-10-31). The shared runtime now bundles
  Pygments, which QUILL and QUILL Lite use to read code and web pages for
  spell check, so Quill Inkwell's third-party notices list it.

### Abbreviations and your own phrases

- **A big abbreviation list opens and searches at once** (2026-10-16). **Manage Abbreviations** (Ctrl+M) reads its rows only as you reach them, so ten thousand abbreviations fill instantly (it took over three seconds, and again after every key typed in the search box). The search finds words in any order, and the selection stays on the abbreviation you were on when the search changes.
### Keys, menus and the QuillVille menu

- **A first run takes no system-wide keys** (2026-10-17). Started for the
  first time on a computer, Inkwell still claimed Ctrl+Alt+Shift+K (Quick
  Insert) and Ctrl+Alt+Shift+X (Expand Word) everywhere in Windows, although
  both have been off by default since 5 October and other programs use those
  keys. Now a first run registers neither. For example, a new Inkwell user
  pressing Ctrl+Alt+Shift+X in Quill Radio gets Radio's own command, not
  Inkwell's. To use either key, choose it on the Keys page of Preferences
  (Ctrl+,). A key you chose yourself is never changed.
- **No Quick Insert or Expand Word key until you choose one** (2026-10-05).
  Ctrl+Alt+Shift+K (Quick Insert) and Ctrl+Alt+Shift+X (expand the word just
  typed) were registered system-wide too, and both are commands elsewhere in
  the family -- X is Quill Radio's Export My Setup -- so they went the same way.
  Choosing a Quick Insert key or an Expand Word key (on the Keys page of
  Preferences since 2026-12-28) uses the same picker and the same refusals,
  and also refuses a key Inkwell already uses for one of its other two. Somebody
  still on the old keys is moved to none and told once in one sentence; a key
  somebody chose is kept (`quill/apps/inkwell_keys.py`,
  `InkwellSettings.take_system_keys`).
- **No show and hide key until you choose one** (2026-10-05). The app
  registered Ctrl+Alt+Shift+I system-wide, and other QuillVille apps use that key for
  menu commands, so while this app ran theirs never fired. It now has no key by
  default; the show and hide key on the Keys page of Preferences lets you
  type one, or leave it empty for none, and refuses a key any QuillVille app uses as
  a command or as its own show and hide key, in one sentence naming the app.
  Somebody who had the old key is moved to none and told once, at the next
  launch; a key somebody chose is kept (`quill/core/family_chords.py`,
  `quill/core/show_hide_keys.py`, `quill/ui/show_hide_key_picker.py`).
- **Alt+Q opens the QuillVille menu again** (2026-10-17). The **Quick Insert...** button in Inkwell's window also claimed Alt+Q, and Windows gives a letter that a button and a menu share to the button, so Alt+Q opened Quick Insert and the guide's "Alt+Q, then Q to open QUILL" typed a Q into Quick Insert's filter instead. The button is now Alt+I (Quick &Insert), and Alt+Q opens QuillVille, so Alt+Q then Q, R, W, V or T opens QUILL, Quill Radio, Quill Weather, Quill Converter or QUILL Transcribe as section 3 of the guide says. Ctrl+K still opens Quick Insert from the window. Section 9 of the user guide explains the button's letter with an example.
- **QUILL Transcribe on the QuillVille menu and the tray** (2026-10-16). QUILL Transcribe, which types what you say into any program, is released on 1 November 2026. Inkwell's **QuillVille** menu lists it last (Alt+Q, then T, or Ctrl+Alt+Shift+F11); QUILL, Quill Radio, Quill Weather and Quill Converter keep F7 to F10. The tray icon's menu adds **Open QUILL Transcribe** after QUILL, Quill Radio and Quill Weather. If it is not installed, Inkwell offers to download it once it is published, and nothing is downloaded until you say yes. The user guide has a new part, "Opening the other QuillVille apps", in section 3.

### Sound

- **Where Quill Inkwell's own sounds play, and Alt+Shift+M to turn them off.** The **App Sounds Play On...** button in **Tools > Preferences...** (Ctrl+,), on the Sound and Speech page, offers System default, None (no sounds), or any sound card or headset by name. After a change one sound plays on the new card, so you hear where it went. If that card is unplugged the sounds play on the system default until it is back, and Quill Inkwell says so once. **Alt+Shift+M** turns Quill Inkwell's sounds off and back on where they were, and **Tools > App Sounds** shows a check mark while they are on. Each QUILL app keeps its own choice; "Share these choices with my other Quill apps" keeps them in step. Your screen reader is never moved. Asked for on QUILLVille by Rick Lewis.

### Help

- **Help > What's New** (Ctrl+Shift+F1) opens this changelog in your browser,
  on the same key as every other QuillVille app.

### Downloads and updating

- **Two downloads, nothing else** (2026-10-11). Quill Inkwell now comes as the
  installer and the portable zip. The small Lite installer and the Companion
  zip are gone. If you used the Lite installer, take the installer; if you
  used the Companion zip, take the portable zip. Check for Updates already
  offers the right one.
- **Every release build checks its version against what is published** (2026-10-15). The shared QuillVille runtime carries every app's version number, so a build of one app could make another report a version nobody can download yet, and Check for Updates would then never offer the real one. Quill Inkwell's release builds now run the same check Quill Radio, QUILL Lite, QUILL Cast and Quill Weather already did, and a build of every app at once checks them all again instead of stopping at an app it did not know.

### The first build, 2026-08-11 (never published)

The first build. Abbreviation expansion in every Windows application, sharing one
library with QUILL.

#### Added

- **An application icon of its own.** This was the single hard blocker on
  cutting the 1.0.0 build, which is why it is recorded here rather than as a
  fix after the fact. The icon the app was scaffolded with was a byte-identical
  copy of Quill Weather's -- which was itself a copy of Quill Radio's -- so a
  listener with more than one QuillVille app installed would have seen the same
  face for several different products in the taskbar, in Alt+Tab and in the
  tray. For a tray-resident app like Inkwell, the tray is where it lives its
  whole life.

  Inkwell's icon is a gold nib dipped into a white inkwell, on a terracotta
  tile: the app is named for the well, and the pot is a silhouette nothing else
  in the family has. It shares the family's rounded tile shape and gold accent,
  and differs from every sibling in picture and in colour. Two alternatives were
  drawn and rejected for failing at 16x16, which is the size that actually
  matters -- expanding text lines blurred to a grey block, and a bare fountain
  nib read as a flame.

- **System-wide expansion.** A low-level keyboard hook recognises an
  abbreviation as you finish typing it and replaces it in whatever application
  has focus. Expansions are typed as synthesised keystrokes and never touch the
  clipboard.
- **One shared library.** Inkwell and QUILL read and write the same
  `abbreviations.json`. An abbreviation added in either app works in both, with
  no import or sync; the file is re-read whenever it changes on disk.
- **Per-abbreviation settings.** Each entry carries its own category, trigger
  mode (a space or punctuation, a space only, punctuation only, or never), speech
  mode, sound override, trailing-space behaviour, and case sensitivity. Schema
  version 2, backward and forward compatible.
- **Quick Insert.** A type-to-filter picker over every enabled abbreviation,
  ordered by how often each is used, reachable from the window (Ctrl+K) or from
  anywhere (Ctrl+Alt+Shift+K). The only way to reach an entry whose trigger mode
  is Never.
- **New from Clipboard.** Ctrl+Shift+N turns whatever is on the clipboard into a
  new abbreviation, pre-filled.
- **Fill-in fields.** `${field:Label}` and `${field:Label=default}` make an
  expansion ask before it finishes; a label used twice is asked once and filled
  everywhere. The form is the same one QUILL's editor uses, so a template
  behaves identically in both.
- **Categories** with a filter in the manager, and a category column in both
  lists.
- **Variables** in expansions: `${date}`, `${time}`, `${datetime}`, `${day}`,
  `${month}`, `${year}`, `${username}`, `${clipboard}`, `${cursor}`.
- **Case preservation.** `Btw` capitalises and `BTW` shouts, for entries that
  are not case sensitive.
- **Exclusions.** Password managers, the Windows sign-in and lock surfaces, the
  credential prompt, and the UAC dialog are permanently excluded, plus any
  applications the user adds.
- **Paste fallback** for the few applications that drop synthetic keystrokes;
  the previous clipboard contents are always restored.
- **Tray residence**, start-with-Windows, start-minimized, and a close button
  that keeps expansion running.
- **Safe Mode support.** `QUILL_SAFE_MODE=1` prevents the keyboard hook from
  being installed at all.

#### Working everywhere you can type

- **Expands only where text is accepted.** Before replacing anything, Inkwell
  checks that the focused element takes text, so backspaces never land in a list
  doing type-ahead or a page where Backspace means "go back". Where it cannot
  tell, it goes ahead -- a missed expansion is the more annoying failure.
- **AltGr characters no longer break expansion.** Windows reports AltGr as
  Ctrl+Alt, and treating that as a command wiped the buffer mid-word on every
  layout that uses it -- German, Polish, Spanish, Portuguese, the Nordic
  layouts. AltGr is now recognised as typing.
- **Backspace immediately after an expansion takes it back**, restoring the
  abbreviation. The offer lasts a few seconds and only in the window where the
  expansion happened.
- **Expand on demand** with Ctrl+Alt+Shift+X (or the Abbreviations menu): expands
  the word before the cursor without waiting for a space or punctuation, so it
  works mid-word, at the end of a line, and for entries set never to expand on
  their own.
- **Quick Insert from anywhere** with Ctrl+Alt+Shift+K.
- **Per-application delivery.** The clipboard-paste route can be turned on for
  one stubborn program (`paste_processes` in `inkwell.json`) instead of globally,
  so no other application has its clipboard borrowed.
- **The hook repairs itself.** Windows silently removes a keyboard hook that
  responds too slowly; Inkwell re-installs its own every few minutes so expansion
  cannot quietly die for the rest of a session.
- **One expander per window.** QUILL's editor expands from the document itself,
  so Inkwell stays out of it rather than expanding the same word a second time.
  QUILL marks its own window; the marker identifies the actual window, so a
  development run and a renamed build are covered alike.
- **Elevated windows are explained, not silently broken.** A normal-privilege
  program cannot see keys typed into an administrator window, so Inkwell says so
  the first time focus lands in one.

#### Notes

- Inkwell keeps no clipboard history, by design.
- The keystroke buffer is bounded at 64 characters, held in memory only, cleared
  constantly, and never written anywhere. See the user guide's Privacy section
  and the PRD's security contract.
