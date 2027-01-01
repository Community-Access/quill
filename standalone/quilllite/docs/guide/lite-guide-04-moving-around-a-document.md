# Chapter 4: Moving around a document

Press **Ctrl+F** to find a word, **Ctrl+G** to go to a line, a bookmark or a
heading, and **Alt+Left** to come back from any jump. The rest of this chapter
is there for when you want more than that.

## Finding things

These are the keys you will use most when you are looking for something:

| Key | What it does |
|---|---|
| **Ctrl+F** | Find |
| **F3** / **Shift+F3** | Find next / previous |
| **Ctrl+H** | Replace |
| **Ctrl+G** | Go To: a line, a page, a bookmark, a heading or a PDF's outline |
| **Ctrl+Alt+Shift+F8** | Find in Open Documents: every open window at once |
| **Ctrl+Alt+Shift+F** | Search in Files: a whole folder |
| **Ctrl+Shift+R** | Replace Across Files |

All of them are on the **Edit** menu, so if you forget a key, press **Alt+E**
and arrow down. **All Matches...** and **Count Occurrences** are one step
further in, on **Edit > Matches**.

When a search reaches the end of the document, it goes back to the top and
keeps looking, and you should hear "Wrapped to the start". If you hear that
every time you press **F3**, there is only one match.

### What is in the Find and Replace windows

The **Find** window (**Ctrl+F**) opens with your cursor in the box where you
type what to look for. If you had something selected, it is already there;
if not, your last search is. Tab past the box and you meet two checkboxes:

- **Match case**: when it is checked, *Cat* and *cat* count as different
  words.
- **Whole word only**: when it is checked, *cat* finds the word on its own
  and not the start of *catalogue*.

After those come the **Search mode** (more about that below) and the buttons.
**Enter** is **Find next**, and **Shift+Enter** in the box is **Find
previous**. Both select the match and put you back in the document. **Escape**
or **Close** puts the window away, and **F3** still remembers what you were
looking for.

The **Replace** window (**Ctrl+H**) has the same box and checkboxes, plus a
**Replace with** box for what each match should become. Leave it empty to
delete the matches. Its buttons are:

- **Find next**, which moves to the next match without changing anything.
- **Replace**, which changes the match you are on and moves on to the next
  one, so you can decide one at a time.
- **Replace all**, which changes every match in the document at once and
  tells you how many it changed, for example "Replaced 12 occurrences". In a
  rich text document you are asked first, because the replaced words lose
  their formatting.
- **Close**. Anything you have already replaced stays replaced, and
  **Ctrl+Z** takes it back if you change your mind.

Both windows stay open while you work in your document.

**What you type in Replace with is what goes in.** A backslash is just a
backslash, so `C:\new\reports` goes in exactly like that.

The one exception is the **Regular expression** search mode. There, `\1` means
the first part of the match you wrapped in brackets, and `\2` the second.
Searching for `(\w+), (\w+)` and replacing with `\2 \1` turns "Smith, Anna"
into "Anna Smith". If you ask for a part the search does not have, nothing is
changed and you hear "Nothing replaced", with the reason.

### Saved replace jobs

A replace job is a list of replacements saved under a name, for a clean-up you
do often, such as straightening the quotes in text you paste in.

1. To change only part of the document, select it. Otherwise the job runs on
   all of it.
2. Choose **Edit > Replace Jobs > Run Replace Job...** (**Alt+E**, **J**,
   **R**).
3. Arrow to a job and press **Enter**.

You should hear the job's name and how many replacements it made, such as
"Tidy spaces: 14 replacements". One **Ctrl+Z** takes the whole job back. If a
step has a pattern that cannot work, nothing changes and you hear which step
and why.

**Edit > Replace Jobs > Manage Replace Jobs...** (**Alt+E**, **J**, **M**) is
where you make them. It lists your jobs, with **New**, **Edit**, **Rename**
and **Delete** buttons (Delete asks first). Editing a job shows its name and its
steps in order, with **Add Step**, **Edit Step**, **Remove Step**, **Move Up**
and **Move Down**. A step is the same four things the Replace window has:
**Find what**, **Replace with**, **Regular expression** and **Match case**.
With Regular expression checked, `\1` in Replace with puts back the first part
in brackets; without it, what you type is what goes in.

Three jobs are there to start with, and you can keep, change or delete them:
**Tidy spaces**, **Straighten quote marks** and **Close up blank lines**. The
Keyboard Manager (**Ctrl+Alt+Shift+Space**) can give either command a key.

### How many are there?

The Find window counts as you type, and your screen reader should read the new
count after each letter.

**Ctrl+Down** and **Ctrl+Up** step through the matches while you stay in the
search box, so you can still change what you typed. When you have the one you
want, press **Escape**. You are back in your document, with that match
selected. Do not press **Enter**: that goes on to the next one.

You do not have to open the window to count. **Count Occurrences**
(**Ctrl+Alt+Shift+F3**) counts your current search from anywhere in the
document.

**All Matches** (**Ctrl+Shift+F3**) shows every match in one list, in order,
each with its line, its column and the words around it. Open it before a
Replace All to check what you are about to change.

### Find and replace in all your open documents

**Find in Open Documents...** (**Ctrl+Alt+Shift+F8**) searches every document
QUILL Lite has open, not just the one in front of you.

It searches the text exactly as it is in each window, so it finds:

- changes you have not saved yet,
- new documents you have never saved,
- formatted documents, such as Word and RTF files, searched as you see them.

Anything that is not open is left alone, and it never writes to a file on disk.
If you want to search files that are saved in a folder instead, that is
**Search in Files**, described next.

The window has the same choices as Find and Replace:

- **Find what** and **Replace with**.
- **Search mode**: Normal, Extended or Regular expression, just as in Find.
- **Match case**, **Whole word only**, and **Wrap around**, which is checked
  when it opens. With it checked, the search goes on from the first document
  after the last one, and comes back to where you started.

Its buttons:

- **Find Next** (**Enter**) and **Find Previous** go to the next or previous
  match. When one document has no more, they move on to the next document and
  bring it to the front, and you hear its name and the line: "Chapter 3.txt,
  line 12: She opened the door." While you stay in one document you only hear
  the line, the way Find works. If the search goes past the last document and
  starts again from the first, you hear "Back to the start" first.
- **Find All** lists every match in every open document, in order, each with
  the document's name, the line number and the line. Arrow through it and press
  **Enter** to go straight to that match. It is the quickest way to check what
  Replace All is about to change.
- **Replace All** does nothing until you have heard what it found, for example:
  "312 matches in 87 of 104 open documents. Replace them all?" Press **Yes** to
  go ahead.
  - Each document is changed on its own, so **Ctrl+Z** in any one window takes
    back just that document's replacements. In a formatted document each
    replacement is its own undo step, which keeps the formatting around it
    exactly as it was.
  - Nothing is saved for you. Every changed document is marked as changed, and
    you save them when you are ready, one at a time or with **Save All**.
  - Documents that cannot be changed, such as a read-only file or a report
    QUILL wrote for you, are still searched, but Replace All leaves them alone
    and tells you how many it skipped.
- **Close** (**Escape**) puts the window away.

After you close it, **F3** and **Shift+F3** keep searching across all your open
documents, so you can work through them one match at a time without opening the
window again. As soon as you start an ordinary Find (**Ctrl+F**) or Replace
(**Ctrl+H**), F3 goes back to searching just the document you are in.

If you also use QUILL, it has the same window, on **Ctrl+Shift+F10**.

### Searching a whole folder of files

When the files you want are saved in a folder, you do not have to open them:

- **Search in Files...** (**Ctrl+Alt+Shift+F**) looks through every file in a
  folder, and every folder inside it.
- **Replace Across Files...** (**Ctrl+Shift+R**) changes every match in those
  files, on disk.

If the Edit menu does not have them, check **Matches and wider searches** in
**Tools > Customize Features...** (**Ctrl+Alt+F10**). The Notepad and WordPad
profiles switch that area off.

For example, to find which of forty letters mentions Priya:

1. Open any letter from that folder.
2. Press **Ctrl+Alt+Shift+F**. **Starting folder** is already that folder.
3. Type `*.txt` in **File pattern**.
4. Type `Priya` in **Search text** and press **Enter**.

When the search finishes you should hear a result such as "3 matches in 2 of
40 files", and a new window lists each file with the matching lines. Press
**Ctrl+O** and type the file name to open the one you want.

Both open the same window, which asks for:

- **Starting folder**: where to look. It starts at the folder of the document
  you are in.
- **File pattern**: which files, such as `*.txt` or `*.md`. A star on its own
  means every file. To name more than one kind, put `|` between patterns to
  take either, `&` to need both, and `!` before one to leave it out:
  `*.md | *.txt` searches Markdown and text files together, and `* !*.bak`
  searches everything except backups. Double quotes around a name mean that one
  exact file, and a pattern with a slash, such as `!drafts/*`, is matched
  against the path inside the starting folder.
- **Search text**, and for Replace Across Files, **Replacement**.
- **Match mode**: Plain text, Wildcard (`*` and `?`) or Regular expression.
- **Output format**: how the results are written out, from just the file names
  to every matching line.
- **Case sensitive** and **Whole word**.

You can carry on working while it searches. The results open in a new untitled
window. Save it if you want to keep it.

Replace Across Files changes the files on disk, so it is careful:

- **Preview before replacing** is checked when the window opens. With it
  checked, every change it would make opens in a new window first, and you are
  asked "Replace 312 matches in 87 files?" before anything is written. Answer
  **No** and nothing changes.
- When it has finished, a report of what it changed opens in a new window.
- Files you have open in QUILL Lite are changed on disk, not in the window. If
  one of them is open, QUILL Lite notices the file changed and offers to reload
  it.

The first time you use Replace Across Files, try it on a copy of the folder.

### Searching for things you cannot type

The Find and Replace windows have a **Search mode** with three choices:
**Normal text**, **Special characters** and **Regular expression**.

#### Normal text

This is the everyday one. What you type is what it looks for, punctuation and
all.

#### Special characters

This lets you search for characters that have no key. `\t` is a tab, `\n` is a
line break, `\u2014` is an em dash, and `\N{NO-BREAK SPACE}` is a no-break
space.

If you are not sure which character you are on, **Ctrl+Shift+C** (**Describe
Character**) names it.

#### Regular expression

This treats what you type as a search pattern. A `.` matches any character,
`*` repeats the thing before it, `[abc]` matches any one of those letters, and
`^` and `$` are the start and end of a line.

If your pattern has a mistake in it, QUILL Lite tells you which character is
wrong.

#### Whole word, in every mode

**Whole word only** works with all three modes. In regular expression mode it
applies to the whole pattern, so `cat|dog` finds the word cat or the word dog,
and does not find "dog" in the middle of "hotdogs".

## Going somewhere

1. Press **Ctrl+G**.
2. At the top, arrow to **Line**, **Bookmark** or **Heading**. A PDF adds
   **Page**, and **Outline** too if the PDF has one.
3. Press **Tab**. For a line you get a number box. For everything else you get
   a list: bookmarks start with their number and headings with their level, so
   you can pick one out by its first word.
4. Press **Enter** to go there.

If you already know which kind you want, there are quicker keys.
**Alt+Shift+G** goes straight to the bookmark list, and **Ctrl+Alt+L** goes
straight to the heading list.

## Making a table

Press **Ctrl+Alt+T** (**Insert > Table...**). It asks how many columns (1 to
12), how many rows (1 to 50), and whether the first row is a header row. Then
you are in the first cell, ready to type. **Tab** moves to the next one.

What you get depends on the kind of document:

- In a **rich text** document (**Alt+Shift+F** switches to it), the table is a
  **real table**: a grid on screen, with no `|` characters anywhere, which
  your screen reader, Word and WordPad all see as a table. Its first row is
  the header row when you asked for one. Save the document as `.rtf` or as a
  Word document and it stays a real table, the header row marked so a screen
  reader in Word announces the column headers.
- In a **Markdown** or **plain text** document, the table is rows of cells
  divided by `|`, the shape described below.
- In an **HTML** document, the table is a real `<table>`, with its header
  cells marked so a screen reader in a browser announces each cell's column.

Either way the table keys work on it at once.

## Moving through a table

Inside a table, the arrow keys read it cell by cell. That is all most people
need. These keys, on **Navigate > Table**, go further. They work in a real
table in rich text, and in rows divided by `|` in Markdown and plain text.

| Key | Command | What it does |
|---|---|---|
| **Ctrl+Alt+Right** | Next Cell | The next cell in the row |
| **Ctrl+Alt+Left** | Previous Cell | The previous cell in the row |
| **Ctrl+Alt+Down** | Cell Below | The cell below, in the same column |
| **Ctrl+Alt+Up** | Cell Above | The cell above, in the same column |
| **Alt+Home** | First Cell in Row | The first cell of this row |
| **Alt+End** | Last Cell in Row | The last cell of this row |
| **Ctrl+Alt+Home** | First Cell | The first cell of the table |
| **Ctrl+Alt+End** | Last Cell | The last cell of the table |

Each move puts the cursor at the start of the cell's text and says the cell's
place, then its text, but only the part that changed. Moving along a row
says the column, "Column 3: Lead". Moving down a column says the row, "Row
4: Lead". A jump to another row and column says both. The table's size is
said once, when you arrive in it. An empty cell is "blank". The row of dashes
under the header row is skipped.

At an edge the cursor stays where it is and you hear why: "No more cells" at
the end of a row, "No more rows" at the bottom of a column, and "No more
cells, end of table" on the very last cell. Outside a table, every one of
these keys says "Not in a table" and does nothing else. **Alt+Left** (Go Back)
returns from a cell move like any other jump.

For example, in this table:

```
| Name | Role |
| --- | --- |
| Ann | Lead |
| Bo | Tester |
```

1. Put the cursor on "Name" and press **Ctrl+Alt+Down**. You should hear "Row
   2: Ann".
2. Press **Alt+End**: "Column 2, Role: Lead". A new column says its header.
3. Press **Ctrl+Alt+End**: "Row 3: Tester". It is the same column, so its
   header is not repeated.
4. Press **Ctrl+Alt+Right**: "No more cells, end of table".

**The arrow keys read a table cell by cell.** Inside a table, **Up** and
**Down** go to the cell above and below in the same column and say it, "Row
3: Ann", instead of the screen reader reading the whole row as one line.
**Right** at the end of a cell's text goes to the next cell, and **Left** at
its start to the end of the cell before, "Column 2, Role: Lead"; inside a
cell's text they move letter by letter as always. **Down** from the line above
a table lands in its first cell and says its shape once, "Table, 3 rows, 2
columns. Name"; **Up** past the first row or **Down** past the last leaves
the table, and you hear "Out of table". Shift with the arrows still selects.
JAWS keeps **Ctrl+Alt** with the arrows for
its own table commands, so with JAWS use the arrows, **Tab** and the
**Navigate > Table** menu.

The shape and "Out of table" go with **Announce Headings** in the View menu.

A cell whose own text contains a `|` is written `\|` and read as the `|` it
stands for, so it never makes an extra column.

## Editing a table

- **Tab** and **Shift+Tab** move to the next and previous cell, on to the next
  row at the end of one, as in Word. **Tab** in the very last cell adds a row
  and puts you in its first cell. Outside a table, Tab works as it always has.
- **Navigate > Table** also has **Insert Row Below**, **Insert Column Right**,
  **Delete Row**, **Delete Column** and **Tidy Table**.
  Each is one Undo and says what it did, such as "Added row 3" or "Deleted
  column 2, Role. 1 columns left". Tidy Table pads every cell to its column's
  widest, so the columns of a `|` table line up on screen; a real table
  already lines up, and says so.
- In a real table, adding or deleting a row or a column rebuilds the table
  with its text in place. Bold, italic or a font *inside* its cells does not
  survive that rebuild; type the formatting after the table has its shape.

A real table in rich text is saved as a real table: in an `.rtf` file with its
first row marked as the header row, and in a Word document the same way. A
`|` table in a Markdown document you switch to rich text becomes a real table,
and switching back to Markdown or plain text turns a real table into `|` rows.

## Blocks, indentation and problems

The **Code** submenu of the Navigate menu (**Alt+N**, then **C**) holds a few
commands that help most in HTML, Markdown and anything indented.

### Moving by block

**Next Block** and **Previous Block** move a paragraph at a time in Markdown
and plain text. In an HTML document they move between headings and landmarks:
`header`, `nav`, `main`, `aside`, `section`, `article`, `footer` and `form`
elements, and anything with a landmark `role`. Your screen reader reads the
line you land on. Press **Alt+N**, **C**, then **N** or **P**, or give them a
key in the Keyboard Manager. At either end you hear "No next block" or "No previous block".

### Moving by indentation

**Next Indent Change** (**Alt+Shift+PageDown**) moves down to the next line
whose indentation is different from the line you are on, skipping blank lines.
**Previous Indent Change** (**Alt+Shift+PageUp**) goes up. The caret lands on
the first character that is not a space, your screen reader reads the line,
and QUILL Lite adds how far in it is, such as "4 spaces" or "No indent". This
is the quick way out of a long nested list or a block of indented notes.

### Checking a Markdown or HTML document

**Check This File...** (**Ctrl+Alt+/**) looks through the whole document for
problems:

- in **Markdown**: heading levels that skip (a level 3 heading straight after
  a level 1), pictures without alt text, links with no text or no address, and
  links to files next to the document that are not there;
- in **HTML**: tags closed in the wrong order or never closed, closing tags
  with nothing open, the same `id` used twice, and pictures without alt text.

If nothing is wrong you hear "No problems found." Otherwise the **Problems**
list opens. It starts by saying how many problems there are, then lists them
one to a row, place first: "Line 4, column 1, error: Markdown image is missing
alternative text." Press **Enter** on one to go to it, or **Escape** to stay
where you are.

**Next Problem** (**Ctrl+Alt+.**) and **Previous Problem** (**Ctrl+Alt+,**)
take you to the next or previous problem without the list, and say it: "Problem
2 of 3, line 9, column 1, warning: Heading levels jump by more than one level."
They go round from the last to the first, and check the document again first
if you have changed it.

If you'd rather keep the problems in front of you while you fix them, turn on
**View > Problems > Show Pane** (Alt+V, P, S). It sits under the document, above
the status bar, in every window you have open, and QUILL Lite remembers
whether it's on. Turning it on checks the document and says what it found.
While it's on, Check This File fills the pane instead of opening the list.

- **F6** goes from the document to the pane, and F6 again goes on to the
  status bar.
- Each row starts with how serious the problem is: "Warning, line 2, column 1:
  Heading levels jump by more than one level (Markdown)". **Enter** goes to it.
- **Escape** takes you back to the document and leaves the pane open.
- If you've changed the document since the check, Enter checks it again and
  goes to the same problem where it is now, or tells you it's gone.
- **F** in the pane's list switches between this document and all open
  files. **View > Problems > This File Only** (Alt+V, P, T) or
  **All Open Files** (Alt+V, P, A), and the pane's **Files** chooser, do the
  same. These
  switch for now; which one each window starts with is **Problems pane
  lists all open files at first**, in Preferences. With all open files,
  each row starts with the document's name, and Enter on one brings that
  window to the front with the caret on the problem.
- **Shift+Tab** from the list reaches **Show** (all problems, errors and
  warnings, or errors only) and **Source** (one checker). Changing either says
  the new count.
- The context key on a row has **Go To**, **Copy Message** and **Quick
  Fix...**, which offers the language server's fixes for that problem.

QUILL Lite carries the same language servers as QUILL: VS Code's HTML, CSS,
JSON and Markdown servers, TypeScript's for JavaScript and TypeScript, and
Pyright for Python. In those files, Check This File and the Problems pane
include their problems too, so a `.py`, `.js` or `.json` file can be checked
here as well as Markdown and HTML. **Navigate > Code > Parameter Hints** says
which argument you're on inside a call, and
**Navigate > Code > Language Servers...** switches any of it on or off. None of them uses the internet.
- While the pane is on, saving checks the document again, and so does a
  moment's pause in typing if you check **Check after a pause** beside the
  choosers (it starts off). You hear only the new count, and only when it
  changes.
- A check like that never moves you. If you are in the list, you stay on the
  same problem, even when problems above it were fixed or new ones arrived,
  and it stays on the same line of the screen. If your problem was fixed, you
  are on the one that took its place. Focus stays wherever it was.

The pane has no shortcut key. You can give it one in the Keyboard Manager.

In a plain text document there is nothing to check, and you hear so.

## Reading without changing anything: the Read-Only Guard

The **Read-Only Guard** locks a document so a stray key cannot change it while
you read.

Press **Ctrl+Alt+Backspace** (**Tools > Read-Only Guard**) to turn it on or
off. You should hear:

- "Document is read-only" when you turn it on;
- "Document is editable" when you turn it off.

While it is on:

- Typing, **Backspace**, **Delete**, **Enter** and pasting do nothing.
- Commands that would change the text say "Document is read-only" and change
  nothing. That covers cutting, pasting, undo and redo, everything in
  **Edit > Lines**, the **Insert** menu (Insert Table too), the row and column
  commands on **Navigate > Table**, the formatting commands, changing case and
  indenting, Snippets, and a word tool's **Replace**. The table keys and the
  arrows still move through a table.
- Everything you use to read still works: the arrow keys and every way of
  moving, **Find** (**Ctrl+F**), **Go To** (**Ctrl+G**), the headings list,
  selecting and copying, Say Selection, the dictionary and the thesaurus
  (looking up, not replacing).
- **Bookmarks** work as usual. Set one with **Ctrl+Shift+B** and come back to
  it with **F2**; a bookmark is kept beside the file, not inside it.
- **Inline notes** work too. A note you add while the guard is on is kept
  beside the file rather than written into it, so the document stays exactly
  as it was.

QUILL Lite **remembers** the guard for that file. Close QUILL Lite, open the
same file tomorrow from File Explorer, from Recent Documents or from Ctrl+O,
and it opens locked again. It is the same file however it was reached, even if
File Explorer spells the folder with different capitals.

If QUILL Lite cannot write down that you locked the file, for example because
its settings folder is on a full disk, the document is still locked for now
and you hear so, with the reason:

> Document is read-only for now, but it could not be remembered for next time
> (There is not enough space on the disk).

A document that has never been saved cannot be remembered either, because it
has no file name yet; save it first if you want the guard to stay.

A file that Windows itself marks read-only, or one on a share you cannot write
to, opens locked as well, and QUILL Lite says so as it opens. Turn the guard
off if you want to type anyway; you can then save under a new name.

## Bookmarks

A bookmark is a place you want to come back to.

| Key | What it does |
|---|---|
| **Ctrl+Shift+B** | Drop a bookmark in the next free slot |
| **Ctrl+Shift+1** to **Ctrl+Shift+9** | Set that numbered bookmark |
| **F2** / **Shift+F2** | Next / previous bookmark |
| **Alt+Shift+G** | The bookmark list: go to one, or remove one |
| **Ctrl+Alt+B** | Clear them all |

Bookmarks move with your text as you edit around them, so they stay on the
right words.

### They are still there tomorrow

Close a document, open it again, and your bookmarks are right where you left
them. So is the cursor. You do not have to do anything to keep them.

A few things worth knowing:

- **A document you have never saved is not remembered.** It has no file name
  yet. Save it once and its bookmarks are kept from then on.
- **Nothing extra is saved next to your file.** No extra files appear in your
  folder. QUILL Lite keeps the list in its own settings folder.
- **If the file got shorter while it was closed,** for example because another
  program edited it, any bookmark past the new end is moved to the end.
- **The cursor follows its sentence.** If another program added or removed
  text above where you stopped, the cursor still comes back to the same
  sentence. If that sentence itself was rewritten or deleted, the cursor goes
  to the start of the line it was on, and QUILL Lite tells you once, when you
  arrive in the document: "The text where you left off has changed. The cursor
  is at the start of line 42."
- **The place is the last one the file can confirm.** While a document has
  changes you have not saved, the place it remembers stays where it was when
  the file last matched; it moves on again once you save.
- **The place is kept even if QUILL Lite stops suddenly.** Where the cursor is
  is written each time QUILL Lite keeps its recovery copy (every 30 seconds
  unless you changed that), if the cursor moved, and again when you close QUILL
  Lite itself or Windows signs you out.

If you switch bookmarks off in **Tools > Customize Features**, none of this is
saved at all.

### The one with no number

| Key | What it does |
|---|---|
| **Ctrl+Alt+J** | Set Temporary Bookmark: drop a pin where the cursor is |
| **Ctrl+Shift+J** | Go to Temporary Bookmark: go back to it |

Use this one when you are about to look something up and want to come straight
back:

1. Press **Ctrl+Alt+J** where you are.
2. Go and look at whatever you need.
3. Press **Ctrl+Shift+J** to come back.

It is not in the bookmark list. Setting it again just moves it, and it is
forgotten when you close the document.

### Going back where you came from

| Key | What it does |
|---|---|
| **Alt+Left** | Go back to where you were before the last jump |
| **Alt+Right** | Go forward again |

These are **Go Back** and **Go Forward**, at the top of the **Navigate** menu.
They are the same keys a web browser uses.

QUILL Lite remembers every jump you make: going to a line, following a heading,
choosing something from the heading list or the bookmark list, and landing on a
search result. **Alt+Left** takes you back to where you were before the jump.
Press **F3** to check a word somewhere else, then **Alt+Left** to come home.

Unlike bookmarks, this history is only kept while the window is open.

## What you learned, and where to go next

**Ctrl+F** finds, **Ctrl+H** replaces and **Ctrl+G** goes to a line, a
bookmark or a heading. **Ctrl+Shift+B** drops a bookmark, **F2** goes to the
next one, and **Alt+Left** takes you back after any jump. In a table, use the
arrow keys.

The tutorial *Finding your way back* (**Ctrl+Alt+F1**) lets you practise
bookmarks and Go Back.

Next, Chapter 5, Selecting, copying and changing text.

---

- Previous: [Chapter 3: Opening, saving and printing](lite-guide-03-opening-saving-and-printing.html)
- Next: [Chapter 5: Selecting, copying and changing text](lite-guide-05-selecting-copying-and-changing-text.html)
- [Contents](../userguide.html)
