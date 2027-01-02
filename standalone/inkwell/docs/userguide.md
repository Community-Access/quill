# Quill Inkwell User Guide

Quill Inkwell expands abbreviations in every Windows application. Type a short
word, press space, and Inkwell replaces it with whatever you saved: a phrase, an
email address, a signature, a paragraph of boilerplate, a template with the
caret already in the right place.

It is part of the QUILL family and free, and its abbreviations are the same
abbreviations QUILL's editor expands. There is one library, shared.

## Table of contents

1. [How expansion works](#1-how-expansion-works)
2. [First launch](#2-first-launch)
3. [The tray, and why the window closes to it](#3-the-tray-and-why-the-window-closes-to-it)
4. [Creating abbreviations](#4-creating-abbreviations)
5. [Per-abbreviation settings](#5-per-abbreviation-settings)
6. [Variables](#6-variables)
6a. [Fields: expansions that ask you something](#6a-fields-expansions-that-ask-you-something)
6b. [Templates, and Insert Variable](#6b-templates-and-insert-variable)
6c. [Checking an entry when you save it](#6c-checking-an-entry-when-you-save-it)
6d. [Building a template step by step](#6d-building-a-template-step-by-step)
7. [Case follows your typing](#7-case-follows-your-typing)
8. [Categories and groups](#8-categories-and-groups)
8a. [Libraries: abbreviations you subscribe to](#8a-libraries-abbreviations-you-subscribe-to)
9. [Quick Insert, and expanding on demand](#9-quick-insert-and-expanding-on-demand)
9a. [Taking an expansion back with Backspace](#9a-taking-an-expansion-back-with-backspace)
9b. [Is it working? Test Expansion Here, and Statistics](#9b-is-it-working-test-expansion-here-and-statistics)
9c. [Suggestions from your typing](#9c-suggestions-from-your-typing)
10. [Sharing one library with QUILL](#10-sharing-one-library-with-quill)
10a. [Where it works](#10a-where-it-works)
10b. [Inside QUILL itself](#10b-inside-quill-itself)
11. [Where expansion refuses to run](#11-where-expansion-refuses-to-run)
12. [Typing versus pasting](#12-typing-versus-pasting)
13. [Import and export](#13-import-and-export)
14. [Preferences](#14-preferences)
14a. [Where Inkwell's own sounds play](#14a-where-inkwells-own-sounds-play)
14b. [Clipboard history](#14b-clipboard-history)
15. [Keyboard reference](#15-keyboard-reference)
16. [Portable mode](#16-portable-mode)
17. [Safe Mode](#17-safe-mode)
18. [Privacy](#18-privacy)
18a. [Typing echo and punctuation](#18a-typing-echo-and-punctuation)
19. [Troubleshooting](#19-troubleshooting)
20. [AI: Ask, and suggested abbreviations](#20-ai-ask-and-suggested-abbreviations)
21. [Tools for the text in any program](#21-tools-for-the-text-in-any-program)
22. [The Inkwell key](#22-the-inkwell-key)

## 1. How expansion works

While Inkwell is running it watches for typing so that it can recognise the end
of a word. It keeps a short rolling window of recent characters -- at most 64 --
and nothing else.

When you type a character that ends a word (a space, Enter, Tab, or one of
`. , ; : ! ? ) ] } " '`), Inkwell checks the word you just finished against your
abbreviations. If one matches, and that entry accepts the character you typed,
Inkwell:

1. Sends backspaces to erase the abbreviation.
2. Types the expansion.
3. Moves the caret, if the expansion contains a `${cursor}` marker.
4. Plays a short, soft sound (unless you turned that off in Preferences), and
   speaks, if that entry or your Preferences ask for it.

The character you typed stays where it is. `btw ` keeps the space; `btw.` keeps
the full stop.

Nothing goes near the clipboard during an ordinary expansion.

## 2. First launch

If you install Inkwell with its installer, Setup offers **Create a desktop
icon**; it starts unchecked, and an update keeps whatever you chose last time.
The last page has **Launch Quill Inkwell now**, already checked, so Quill
Inkwell opens when you choose **Finish**.

Inkwell opens its window, shows the abbreviations you already have -- including
everything QUILL knows about -- and starts watching for typing. A handful of
common shorthand entries (`btw`, `imo`, `asap`, and so on) come built in so
there is something to try immediately.

If you delete every entry, a line called **Getting started** appears just
before the empty list, and the window opens with focus on it: "No
abbreviations yet. Manage Abbreviations (Ctrl+M) makes one, or New from
Clipboard (Ctrl+Shift+N) saves the copied text as one." It goes away with the
first entry.

If Windows refuses the keyboard hook, Inkwell says so in a dialog rather than
sitting there looking like it works. See [Troubleshooting](#19-troubleshooting).

## 3. The tray, and why the window closes to it

Expansion is a background service. Closing the window keeps it running and tucks
Inkwell into the notification area; the tray icon's menu reopens it, offers Quick
Insert, and can turn expansion off.

**What to look for.** Quill Inkwell's icon is a gold nib dipped into a white
inkwell, on a terracotta-orange tile.

**View > Minimize to Tray** (Ctrl+W) tucks the window away at any time, and the
tray icon brings it back. In **Tools > Preferences** (Ctrl+,), on the
**General** page, turn off **Close button keeps Quill Inkwell running** if you
would rather the close button really exit, and turn on **Start Quill Inkwell
with Windows** to have it ready when you sign in, which is how most people run
it.

**Keys that work from any program.** Some of Inkwell's keys can work wherever you
are: one that shows and hides its window, one that opens Quick Insert, one that
expands the word you just typed (section 9), and the others on the Keys page. None
exists until you choose it, so Inkwell never takes a key another program needs. Choose
them on the **Keys** page of Preferences:

1. Press **Ctrl+,** for Preferences, press Tab to reach the list of pages, and
   arrow down to **Keys**.
2. Tab to the key you want. Each one has a box that says the key it has now,
   or None, then a **Change** button and a **Clear** button.
3. Press **Change**, type the key you want, for example Ctrl+Alt+PageUp, or
   press **Record Key** and press it, and press Enter. Inkwell says the key
   back. If it is already a shortcut in a QuillVille app, or another program
   already holds it, Inkwell says so and the old key stays.
4. **Clear** takes a key away again.

A key changes the moment you choose it, so Cancel in Preferences does not undo
it. A key has to include Ctrl or Alt, and it cannot be one Inkwell already uses
for something else.

## 4. Creating abbreviations

**Abbreviations > Manage Abbreviations...** (Ctrl+M) is the full list: search it,
filter it by category, and add, edit, enable, disable, or delete entries.

**Searching the list.** Type in the search box and the list keeps only the
abbreviations whose short form, expansion or description holds what you typed.
The words can come in any order: `address home` finds an expansion that says
"my home address". The category filter beside it narrows the list further.
When the search changes, the selection stays on the abbreviation you were on
if it is still in the list, rather than jumping to whichever one now sits in
its row.

**Large lists.** The list reads its rows only as you reach them, so a library
of ten thousand abbreviations opens and filters as quickly as one of ten
(before October 2026, ten thousand took over three seconds to fill, and again
after every key typed in the search box). Typing the start of an abbreviation
while you are in the list moves to it, as in any Windows list; the screen
reader reads the row and its position, such as "abbr42, 43 of 10000", as
before.

**Abbreviations > New from Clipboard...** (Ctrl+Shift+N) is the fast path. Copy
a block of text anywhere, press Ctrl+Shift+N, and Inkwell opens a new entry with
that text already filled in as the expansion -- you only supply the trigger.

An abbreviation can be anything you can type without a space: `addr`, `sig`,
`@@`, `;;date`. Longer abbreviations always win over shorter ones, so `addr`
cannot be swallowed by `ad`.

## 5. Per-abbreviation settings

Every entry decides these for itself, in the edit dialog:

| Setting | What it does |
| --- | --- |
| Enabled | Off keeps the entry without expanding it. The main window's list marks it "(disabled)", and F1 there says it will not expand and where to turn it back on. You can also turn it on or off without opening the entry: Enable/Disable (Alt+B) in Manage Abbreviations. |
| Case sensitive | On means only the exact spelling matches. |
| Category | Free text; groups the list and Quick Insert. |
| Expand after | A space or punctuation, a space only, punctuation only, or never. |
| Speak | Nothing, the abbreviation, or the expanded text. |
| Sound | Follow **Play a sound when text expands** in Preferences, always play, or never play. |
| Add a trailing space after punctuation | Adds one space after the punctuation that fired it. |
| Other triggers | More words that expand to the same text, separated by commas: `addr` with other triggers `myaddr, homeaddr`. |
| Works in, and Programs (Alt+G) | The programs the entry expands in, or never expands in. Every program at first; see section 10a. |
| How it arrives (Alt+H) | Follow its group and the program, always type it, or always offer a copy to paste (section 12). |
| Expand anywhere in a word (Alt+I) | Off means the abbreviation expands only as a whole word, which is how every entry starts. On, it also expands at the end of a longer word: `ign` set to anywhere turns `walkign` into `walking`. |
| Expand the moment its last letter is typed (Alt+M) | Off at first. On, the abbreviation expands as soon as you type its last letter, with no space or punctuation after it. Best for triggers you would never type by accident, such as `;sig`. |
| The abbreviation is a pattern (Alt+R) | For advanced use: the abbreviation is read as a pattern. See section 6b. |

Two of these are worth explaining properly.

**Expand after = Never** means the entry never fires on its own; it is reachable
only from Quick Insert. That is the right home for a long expansion, or for one
you would not want appearing by accident.

**One abbreviation, several entries.** Two or more entries can share an
abbreviation: `sig` for a work signature and a home one, say. When you type
it, Inkwell opens a short list titled "sig: 2 choices". Arrow to the one you
want and press Enter, and that entry is typed where you were. Escape types
nothing and leaves what you typed as it was. Give each entry a description,
because the list names each one by its description, or by its first line
when it has none.

**Add a trailing space after punctuation** only applies to punctuation triggers,
because a space trigger already leaves a space and doubling it reads badly. With
it on, `co.` becomes `Company, ` rather than `Company ,`.

## 6. Variables

Anywhere in an expansion:

| Variable | Becomes |
| --- | --- |
| `${date}` | The date, long form (June 15, 2026), in abbreviations and in snippets alike |
| `${time}` | The time (02:45 PM in an abbreviation, 14:45 in a snippet, unless you choose a time style) |
| `${time:12-hour}` | The time on the 12-hour clock (2:45 PM) |
| `${time:24-hour}` | The time on the 24-hour clock (14:45) |
| `${datetime}` | Both |
| `${day}` | Day of the month |
| `${month}` | Month name |
| `${year}` | Four-digit year |
| `${username}` | Your Windows user name |
| `${clipboard}` | Whatever text is on the clipboard right now |
| `${cursor}` | Nothing -- but the caret lands here afterwards |
| `${folder:Downloads}` | The full path of a folder: Downloads, Documents, Desktop, Pictures, Music, Videos, Home, AppData, LocalAppData or Temp |

`${clipboard}` is read at the moment the expansion fires and is never stored.

## 6a. Fields: expansions that ask you something

A signature is the same every time. A letter opening, a bug report, a booking
confirmation is not -- it is the same except for a name, a date, a reference. Put
a field in the expansion and Inkwell asks for it before typing:

```
Dear ${field:Name},

Thank you for your message about ${field:Subject}. I will reply by
${field:Reply by=the end of the week}.

Kind regards to ${field:Name}.
```

- `${field:Label}` asks for a value with that label.
- `${field:Label=something}` offers a starting value you can accept or replace.
- The **same label used twice is asked once** and filled everywhere, so the name
  in the greeting also lands in the sign-off.

A small form appears with one labelled box per field, in the order the template
asks for them. Tab moves between them, Enter moves to the next one, Enter on the
last accepts, and Escape cancels -- and cancelling leaves whatever you typed
exactly as it was, because nothing is erased until you accept. If the focus does
not come back to the field you typed the abbreviation in, your answers are kept,
not typed elsewhere (see "Text goes only where you started" in section 9).

`${cursor}` still works alongside fields: the caret lands where the template put
it, after the answers are in.

## 6b. Templates, and Insert Variable

An expansion can do much more than type the same words every time. It can ask
questions, leave a paragraph out, work out a date, bring in another
abbreviation, and press keys. Everything is written in words, so it reads
sensibly aloud: `${optional:Include refund paragraph}` says what it does.

**You never have to type any of it.** In the edit window, Insert Variable...
(Alt+V) opens a menu of everything an expansion can hold, in groups:
Questions, Sections, Dates and times, Calculations, Other entries, Keys,
Formatting, and Text from elsewhere. Arrow to one and press Enter. If it needs
a name -- what a box is called, how far from today a date starts -- a small
Insert Variable window asks in plain words, with a suggestion already in each
box. Insert puts it in the expansion where the caret was. A section goes in
with its `${end}` already after it and the caret between, ready for its text.

**Questions.** `${field:Name}` asks for a line of text, and
`${field:Name=Ana}` starts it with Ana. `${field:Name; remember}` starts with
whatever you typed there last time. `${area:Notes}` is a box for several lines:
Enter makes a new line and Tab moves on. `${number:Quantity=1}` asks for a
number, `${datefield:Due=+7d}` asks for a date with a date picker starting a
week from today, `${choice:Tone|Formal|Friendly}` offers a list to choose one
from, and `${choices:Toppings|Cheese|Ham|Olives; join=, }` a list to pick
several from, typed as "Cheese, Olives".

**Sections.** A section is typed only sometimes, and ends with `${end}`:

```
${optional:Include refund paragraph}
We have refunded ${field:Amount} to your card.
${end}
${if:Tone=Formal}Dear ${field:Name},${else}Hi ${field:Name},${end}
```

The first adds a check box to the form, and the paragraph is typed only when it
is checked. The second uses the answer to a choice called Tone: Formal types
"Dear Ana," and anything else types "Hi Ana,". Sections can sit inside each
other, and a question inside an unchecked section is skipped.

**Dates and times.** `${date}` is the long date and `${time}` the time.
`${date:yyyy-MM-dd}` and `${date:dddd d MMMM}` use the same letters as Windows'
own date formats; `${date:short}` and `${date:long}` follow your Windows region.
`${date+7d}` is a week from today, `${date-1m}` a month ago,
`${date+2 workdays}` two working days ahead, and `${date:next monday}` next
Monday.

Both clocks have a name, so you never need the pattern letters for them:
`${time:12-hour}` types 2:30 PM and `${time:24-hour}` types 14:30, whatever
else is set. `${time:short}` follows the short time in your Windows region, and
`${datetime:12-hour}` or `${datetime:24-hour}` puts the long date first. Insert
Variable lists all three, each with an example.

A bare `${time}` types what it always has: 02:30 PM in an abbreviation, and
14:30 in a snippet. To have every bare `${time}` and `${datetime}` use one clock,
in abbreviations and snippets alike, choose a time style in Preferences:
12-hour, 24-hour, or the Windows short time. An entry that names its clock keeps
it.

**Calculations.** `${calc:Quantity*Price}` works out a sum from number
questions: Quantity 3 and Price 2.50 type 7.50.

**Other entries.** `${abbr:sig}` puts your sig abbreviation's text here, with
its own questions; a question used in both is asked once. Entries can include
each other five deep, and one that would include itself is refused with the
reason said.

**Keys.** `${key:Tab}`, `${key:Enter}` and `${key:Shift+Tab}` press a key,
and `${wait:500}` waits half a second, so one entry can fill several boxes of
a form. An entry with keys never fires from its trigger, because Enter can send
a form: reach it from Quick Insert. Backspace does not take one back.

**Formatting.** `${bold}`, `${italic}`, `${underline}` and
`${link:https://example.org}` each end with `${end}`. Where formatting can be
pasted the text arrives formatted; where it is typed it arrives as plain text,
and a link's address follows its words.

**Pattern triggers.** For advanced use, check The abbreviation is a pattern
(Alt+R) and the abbreviation becomes a pattern: `;(\d+)tsp` matches ";3tsp",
and `${capture:1} teaspoons` in the expansion types "3 teaspoons". Insert
Variable has Part of a pattern trigger under Text from elsewhere.

**Other triggers.** The Other triggers box (Alt+O) gives one entry more words
that expand it, separated by commas, so `addr` and `myaddr` can both type your
address.

## 6c. Checking an entry when you save it

OK in the edit window checks the entry before it is saved, and says in words
anything that will not work as you expect: a section with no `${end}`, a word
after `${` that Inkwell does not know, a calculation or date it cannot work out,
an abbreviation brought in with `${abbr:...}` that does not exist or that leads
back to itself, an invalid pattern, and every trigger conflict -- "sig is also
the start of sig2 in the Work group", or "addr is also the trigger of another
abbreviation". Go Back and Fix is the default and returns you to the expansion
with everything you typed still there; Save Anyway keeps it as it is.

Deleting an abbreviation that other entries bring in says so first: "sig is
used by 4 other abbreviations. Delete abbreviation 'sig'?" No is the default.

## 6d. Building a template step by step

The Template Builder makes a template like the ones in section 6a for you, one
step at a time, so you never type `${` or remember how a field is written. It
also shows you what the template will type before you use it.

Open it with **Build with Wizard...** in New Abbreviation or Edit Abbreviation.
It starts with whatever expansion you have so far, and when you finish, the
template goes back into the Expansion box for you to save.

### The window, top to bottom

- **Text to type.** Type the words that stay the same, exactly as you want them,
  on as many lines as you like. Each piece that changes is shown in square
  brackets, such as "Dear [Question: Customer name],". Arrow through it as you
  would any text; to take a piece out, delete its words.
- **Add something that changes each time.** Put the cursor where the piece
  should go and choose this button. Pick a kind of piece from the list, answer
  its questions, and it goes in at the cursor. If you select some text first and
  add a section, the section goes around that text.
- **Pieces.** Every piece in the template, in order, in plain words, such as
  "Question: Customer name, one line, remembered". A piece inside a section says
  which section it is inside.
- **Preview, with sample answers.** What the template would type, worked out
  again every time you change it. A question with a starting answer uses it; one
  without shows its name in brackets, such as "(Customer name)"; dates are
  today's real date; repeated rows show two rows; keys are said in words, such
  as "(press Tab)".
- **Summary.** One line, the same one Quick Insert says: how many lines it types
  and what it asks.
- **Problems.** Anything wrong, one line each, starting with the piece it is
  about, or "No problems."
- **Try with my own answers.** Opens the real fill-in form for this template.
  Answer it as you would when using the abbreviation, choose Insert, and you are
  shown exactly what your answers would type. Nothing is typed anywhere, and no
  answer is remembered.

### The kinds of piece

Each kind asks only what it needs.

- **A question to answer.** Name the question, such as Customer name, and choose
  the kind of answer: one line, several lines, a number, a date, one choice from
  a list, or several choices. You can give a starting answer, or check Remember
  the last answer so the form starts with what you typed last time. For a list,
  type each choice on its own line; the first is chosen at first. For a date,
  choose the day it starts on and how it is written.
- **Today's date or the time.** The date, the time, both, or just the day, month
  or year, worked out when the abbreviation is used. Choose which day: today,
  tomorrow, some days, weeks, months or workdays after or before today, or a
  weekday such as next Monday. Write it as lists each way of writing it, with
  today's date or the time shown that way, including 12-hour and 24-hour time.
- **An optional section.** Text typed only when its box is checked in the form.
  Name the box and say whether it starts checked.
- **A section that depends on an answer.** Text typed only when a question has
  a particular answer, such as Dear Sir only when the tone is Formal. Check Add
  other text for when it is not to give it a second part, such as Hi there.
- **A calculation.** One answer times, plus, minus or divided by another, the
  total of an answer over every row, or a formula you write.
- **Repeated rows.** A block the form can add again and again with its Add
  another button, such as the lines of an invoice. Questions you put inside are
  asked for each row.
- **Another abbreviation or snippet.** Puts in another entry's text, with its
  questions, so something like your signature lives in one place.
- **Keys to press.** Tab, Shift+Tab, Enter and other safe keys, or a short wait,
  to fill several boxes of a form at once. An abbreviation that presses keys is
  used from Quick Insert only: typing it does nothing, so Enter can never send a
  form by surprise, and Backspace does not take it back.
- **Formatting.** Bold, italic, underline, a link or a list. It is pasted where a
  program can take formatting, such as mail and Word; elsewhere the words are
  typed plainly.
- **Something from elsewhere.** Where the cursor is left after typing, the text
  on the clipboard, or your Windows user name.

### Changing, moving and removing pieces

In the Pieces list, Enter or Edit asks a piece's questions again; Delete or
Remove takes it out; Alt+Up and Alt+Down, or Move Up and Move Down, move it past
the piece beside it. The Applications key, or Shift+F10, lists all of these.
Removing a section keeps the words inside it; only the section goes.

### Finishing

Finish shows the summary, what the template types with sample answers, the
template read in words, any problems, and the template code for anyone who wants
to see it. Use This Template puts it in the Expansion box; Back returns to the
builder. Escape or Cancel leaves without using it, and asks first if you have
changed anything.

## 7. Case follows your typing

For an entry that is not case sensitive, the case you type carries over:

- `btw` gives the expansion exactly as you wrote it.
- `Btw` capitalises each word.
- `BTW` shouts the whole thing.

## 8. Categories and groups

A category is free text -- Work, Personal, Spanish, Medical terms, whatever
suits. The manager's category filter narrows the list to one at a time, and
entries with no category are listed under Uncategorised. Each category is also
a **group** you can switch on and off as a whole.

**Groups...** (Alt+G) in Manage Abbreviations lists every group as one line:
"Work, on, 12 abbreviations, every program". In the list:

- **Space**, or Turn Off (Alt+O), switches the whole group off: none of its
  abbreviations expands or appears in Quick Insert, and nothing is deleted.
  Space again, or Turn On, puts back exactly what was there, because each
  abbreviation keeps its own Enabled setting.
- **Programs...** (Alt+P) chooses the programs every abbreviation in the group
  expands in, the same window as an entry's own Programs (section 10a). What
  you choose replaces each one's own list.
- **How It Arrives...** (Alt+A) chooses how the group's abbreviations go into
  other programs: follow each program's choice, always type them, or always
  offer a copy to paste (section 12). The group's line says "always typed" or
  "always offered to paste" when it has a choice of its own.
- The Applications key, or Shift+F10, opens a menu with all three.

Below the list, **Conflicts** says in words every trigger two abbreviations
share and every trigger that is the start of another, with the group each is
in. Edit either one in Manage Abbreviations to fix it. Every change in Groups
is saved at once, and QUILL's editor follows it too.

## 8a. Libraries: abbreviations you subscribe to

A **library** is a set of abbreviations somebody else keeps: a colleague's help
desk replies, a classroom's comments, the Markdown snippets Inkwell comes with.
You subscribe to it and its abbreviations expand like your own, but you do not
edit them, so the next version reaches you without undoing anything of yours.

**Abbreviations > Libraries...** (Ctrl+L) lists your subscriptions, one line
each: "1. Help desk replies 1.4.0, a folder, updates automatically". The number
is its place in the order (see "Which one expands", below). The buttons:

- **Subscribe to File...** (Alt+F) -- a library file somebody sent you, for
  example in a shared OneDrive or Dropbox folder. Windows keeps the file up to
  date; Inkwell notices when it changes.
- **Subscribe to Folder...** (Alt+O) -- a library folder, for example on the
  office network.
- **Subscribe to Web Address...** (Alt+W) -- a library published on a web page
  starting with https. Inkwell first asks whether it may check that address
  once a day. Say No and nothing is fetched.
- **Built-in Libraries...** (Alt+B) -- the three that come with Inkwell (below).
- **Community Libraries...** (Alt+M) -- reviewed libraries from the Quill
  community page. Inkwell asks before it fetches the list.
- **Check Now** (Alt+N) -- look for a new version of the selected library now.
- **Move Up** (Alt+U) and **Move Down** (Alt+D) -- change the order.
- **Pin Version** (Alt+P), or **Update Automatically** (Alt+A) when it is
  pinned. A pinned library keeps its version; when a new one is waiting,
  **Update Now** (Alt+T) takes it.
- **Allow Keys** (Alt+K), or **Turn Off Keys** -- see "Keys and waits", below.
- **Entries...** (Alt+E) -- the library's abbreviations, read only, with **Copy
  to My Abbreviations**.
- **Remove** (Alt+R) -- removes the library and its entries. Your own
  abbreviations are never touched.

**What changed, and conflicts** below the list says what the last update brought
and any trigger that clashes.

**Updates.** Inkwell looks at your libraries about once a minute: a file or
folder that changed is read again, and a web address is checked at most once a
day. A new version is said with its counts: "Help desk replies updated to 1.4: 4
new, 1 changed, 1 removed." If a library cannot be reached, Inkwell keeps the
copy it has and tries again later.

**Which one expands.** Your own abbreviations always come first, then your
libraries in the order of the list. When two share a trigger, the first one
expands and the other waits behind it. Inkwell says so when you subscribe, when
a library updates, and when you save one of your own with the same trigger: "sig
is also the trigger of another abbreviation in the Help desk replies library,
and yours is the one that expands."

**Changing a library entry.** Select it in Entries and choose **Copy to My
Abbreviations**. The copy is yours, you can edit it, and it wins over the
original.

**Keys and waits.** A library can never run anything: it is text, fields and
dates. An entry that presses keys or waits is off until you allow it for that
library. Inkwell asks straight after you subscribe to such a library, and you
can change your mind with Allow Keys. A library that needs a newer Inkwell, or a
feature Inkwell does not have, is refused, and Inkwell says why.

**The built-in libraries.** Off until you add them from Built-in Libraries:

- **Markdown** -- `;link` asks for the link text and the address and types
  `[text](address)`. Also `;img`, `;h1` to `;h4`, `;bold`, `;ital`, `;code`,
  `;block`, `;quote`, `;ul`, `;ol`, `;table` (asks for three column names) and
  `;hr`.
- **HTML** -- the same ideas as HTML tags: `;alink`, `;aimg`, `;ah1` to `;ah3`,
  `;ap`, `;astrong`, `;aem`, `;aul`, `;aol`, `;atable` and `;abr`.
- **Folders** -- `;dl` types the full path of your Downloads folder, ready for a
  Save As box. Also `;docs`, `;desk`, `;pics`, `;music`, `;vids`, `;home` and
  `;temp`.

**Sharing your own.** **Abbreviations > Export Group as Library...**
(Ctrl+Shift+L) asks for a group, a library name, a folder and a version, and
writes a library folder there. Put it somewhere your colleagues can reach, and
they subscribe to it with Subscribe to Folder. When you change the group, export
it again with a higher version, and everybody subscribed gets the update.

**A team library everybody edits.** When a library folder is one you can write
to, Entries also has **Edit Shared Entry**. If somebody else changed the same
entry since you opened it, Inkwell tells you and saves nothing, so no edit is
ever lost; open Entries again to see theirs.

### Community libraries

QUILL keeps 36 community libraries, 1689 abbreviations in all, for subscribing from **Community Libraries...** (Alt+M) in the Libraries window. Each is separate, so subscribe only to the ones you want. Every abbreviation starts with a semicolon, so none can fire in the middle of an ordinary word.

- The symbol and letter libraries use the character's name: `;mdash` gives —, `;eacute` gives é, `;eur` gives €. They expand the moment the last letter is typed, and work inside a word: `caf;eacute` gives café.
- The other libraries start with a two-letter code, then a short word: `;hdthanks` in Help desk replies, `;emregards` in Email, `;wc1403` for WCAG 1.4.3. Type the code in Quick Insert to see that library.

[Inkwell community libraries](inkwell-community-libraries.html) lists every library and every abbreviation in it, with what it types.

| Library | For | Abbreviations |
| --- | --- | --- |
| Typography and punctuation | Anyone who writes for print or the web, editors, and people writing in other languages. | 28 |
| Accented letters | Anyone who writes names or words from other languages on a US keyboard. | 35 |
| Math and logic symbols | Students, teachers, scientists, and anyone writing math in plain text. | 76 |
| Greek letters | Students, teachers, scientists and engineers. | 24 |
| Arrows, checks and shapes | Anyone making lists, instructions, status reports or plain-text layouts. | 38 |
| Currency symbols | Anyone writing prices, invoices or travel notes, and business writers. | 24 |
| Units and measurements | Students, scientists, engineers, weather writers, cooks and anyone writing measurements. | 25 |
| Emoji by name | Anyone who writes messages, social posts or chat, and finds the emoji panel slow. | 212 |
| Help desk and support replies | Help desks, customer support staff, assistive technology trainers and anyone answering questions by email or chat. | 34 |
| Email openings, closings and signatures | Everyone who writes a lot of email, at work or at home. | 32 |
| Keyboard instructions for Windows | Assistive technology trainers, help desks, teachers and anyone writing keyboard instructions. | 38 |
| Accessibility and assistive technology terms | Accessibility professionals, assistive technology users and trainers, teachers, and anyone writing about disability. | 61 |
| WCAG 2.2 success criteria | Accessibility auditors, developers, testers, product owners and anyone writing accessibility reports. | 91 |
| Accessibility test findings | Accessibility auditors, testers and consultants writing reports, tickets or bug entries. | 37 |
| Alt text and image descriptions | Content writers, social media managers, teachers, and anyone describing images for blind and low-vision readers. | 26 |
| Braille terms | Braille readers, teachers of students with visual impairments, transcribers, and parents. | 31 |
| Vision rehabilitation and orientation and mobility | Orientation and mobility specialists, vision rehabilitation therapists, teachers, students, and families. | 26 |
| Markdown extras | People writing on GitHub, in documentation, or in any Markdown editor. | 22 |
| Accessible HTML snippets | Web developers, content authors and accessibility trainers. | 32 |
| Code review and GitHub comments | Developers, reviewers, maintainers and accessibility testers who file issues. | 33 |
| Dates and times | Everyone: email, logs, forms, journals and file names. | 26 |
| Meeting notes and agendas | Anyone who chairs, minutes or organizes meetings, in person or online. | 19 |
| Job search and cover letters | Job seekers, students, career and employment counselors, and vocational rehabilitation staff. | 17 |
| Teacher comments | Teachers, teachers of students with visual impairments, tutors and teaching assistants. | 40 |
| Medical terms and abbreviations, written out | Patients and caregivers reading or writing about care, medical transcriptionists, and anyone keeping health notes. | 89 |
| Legal and formal phrases | Legal writers, paralegals, advocates, HR staff, students, and business writers. | 38 |
| Latin and borrowed words, correctly accented | Everyone who writes in English, and especially anyone whose keyboard or spelling checker drops the accents. | 81 |
| Spanish phrases and words | Spanish speakers on an English keyboard, learners, teachers, and anyone writing to Spanish-speaking contacts. | 57 |
| French phrases and words | French speakers on an English keyboard, learners, teachers, and anyone writing to French-speaking contacts. | 48 |
| German phrases and words | German speakers on an English keyboard, learners, teachers, and anyone writing to German-speaking contacts. | 53 |
| Portuguese phrases and words | Portuguese speakers on an English keyboard, learners, teachers, and anyone writing to Portuguese-speaking contacts. | 50 |
| Italian phrases and words | Italian speakers on an English keyboard, learners, teachers, and anyone writing to Italian-speaking contacts. | 48 |
| Podcast and internet radio | Podcast hosts and producers, internet radio presenters, and people who write transcripts. | 29 |
| Ham radio | Amateur radio operators, newcomers studying for a license, club newsletter writers and Elmers. | 50 |
| Weather terms | Weather writers and hobbyists, storm spotters, emergency communicators, teachers and listeners. | 61 |
| Music terms | Musicians, music students and teachers, braille music readers, and anyone writing program notes. | 58 |

## 9. Quick Insert, and expanding on demand

**Ctrl+K** in the window, or from anywhere the Quick Insert key you chose in
Preferences (section 3), opens a type-to-filter picker over every enabled abbreviation, ordered with the ones you
use most at the top. Type a few letters, arrow down, press Enter, and the
expansion is typed into whatever window you were working in.

Quick Insert is the only way to reach an entry whose trigger mode is Never, and
the easiest way to use an abbreviation you have not memorised yet.

Inkwell's window also has a **Quick Insert...** button, beside **Manage
Abbreviations...** (Alt+M). Its letter is N: press Alt+N to open Quick Insert
from the window. When a button and a menu share a letter, Windows presses the
button, so the button has moved twice to keep out of a menu's way: until
2026-10-17 it was Alt+Q, which was then the **QuillVille** menu, and until
2026-11-01 it was Alt+I, which is now the **AI** menu. For example, in
Inkwell's window press Alt+N, type "sig", and press Enter to type your
signature into the program you were in.

**Expand the word I just typed** -- the Expand Word key you chose in
Preferences (section 3) from anywhere, or **Ctrl+Alt+E** in the Abbreviations menu -- expands the word before the cursor without waiting for a
space or punctuation. Use it mid-word, at the end of a line where you do not want
a trailing space, or for an abbreviation you have set never to expand on its own.
It also works for an abbreviation that starts with punctuation, such as `:sig`.

**Entries that press keys.** An entry that presses keys, such as Tab between
two parts of a form, is typed only from Quick Insert. If another window comes
to the front, or the cursor moves somewhere the entry did not send it, typing
stops and Inkwell says why. Backspace does not undo these entries.

**Formatted entries.** Bold, italic, underline, links and lists are pasted with
their formatting in Word, Outlook and web editors that accept formatting.
Everywhere else the plain text is typed.

In Quick Insert, the Applications key (or Shift+F10) on an abbreviation opens a
small menu: **Insert** (Enter), **Review...** (Alt+R), **Hear** (Alt+H), **View**
(Alt+W) and **Copy Expansion** (Ctrl+C).

**Hear** (Alt+H) says the whole entry, and shows it on your braille display,
without typing anything: every question, date and cursor position is said in
words, such as "Dear (ask: Name), (today's date)". **View** (Alt+W) closes
Quick Insert and opens the entry in a window of its own that stays open while
you work in other programs. The text is read-only, so you can read it line by
line, select part of it, or press Copy All. Escape or Close puts it away, and
viewing the same entry again opens it at the line you left.

**Hear it before it is typed.** Each row in Quick Insert says what the entry
is, read with the row: "letter, 3 lines, 2 fields: Name, Date", or "presses
keys, Quick Insert only". Review... (Alt+R) shows the finished text exactly as
it will be typed, with dates worked out and keys, waits and the cursor said in
brackets, and which questions it will ask first. Insert there types it; Back
returns to the list with nothing typed. Group (Alt+G) narrows the list to one
group.

**Copy where you are.** Two more keys, chosen on the Keys page of Preferences
(none at first). **Copy Path**, in File Explorer, copies the full path of the
focused file or folder, or of the folder itself when nothing is focused.
**Copy Web Address**, in a web browser, copies the address of the page. Each
says what it copied; in any other window it says where it works instead.

**Insert by voice.** Inkwell does not dictate, but QUILL Transcribe can put
your abbreviations and clip slots in by voice while you dictate: say "QUILL
insert abbreviation sig" or "QUILL insert clip 3". It uses this library, your
own entries first and then your subscribed libraries in the order you set
here, and it works whether or not Inkwell is running. An entry that presses
keys, asks for a date, or uses the selected text is left to Quick Insert.
What Transcribe types is never expanded again by Inkwell. The QUILL Transcribe
User Guide has the details, under "Inserting your abbreviations and clips".

## 9a. Taking an expansion back with Backspace

If an abbreviation expands when you did not want it, press **Backspace** right
away, before you type anything else. Inkwell takes the expansion out and puts
back exactly what you typed, including the space or punctuation after it, and
says "Undone." It works in every program Inkwell expands in, not only in
QUILL.

There is no time limit. You can stop and check first: screen-reader reading
keys, such as Insert+Up Arrow to read the current line in JAWS or NVDA, or
CapsLock with an arrow if you use CapsLock as your screen-reader key, do not
count as typing, so Backspace still undoes afterwards. The undo is offered only
until you do something else: type any other key, move the caret with an arrow,
Home, End or Page key, click with the mouse, switch to another field or
program, or expand another abbreviation. After that, Backspace is just
Backspace again. If the undo cannot be done, your Backspace still goes through
as an ordinary Backspace.

For example, in an email you type `addr` and a space, and your whole address
appears. You only wanted the word "addr", so you press Insert+Up Arrow to hear
the line, then Backspace: the address goes, and `addr ` is back.

If you press Backspace again while the undo is still being typed, that
Backspace is not lost: Inkwell waits until the undo is finished and then
deletes one character, as you asked. It never undoes the same expansion twice.

### Text goes only where you started

Quick Insert and an expansion with fields open a small Inkwell window before
anything is typed. So Inkwell remembers the field you were in first -- the
program, its window and the field itself -- gives the focus back when you are
done, and checks again just before typing. If the focus came back somewhere
else -- another field, another program, or the same program after it was closed
and opened again -- nothing is typed. A small window called **Text Not Typed**
says why in one sentence, without reading your text aloud, and offers:

- **Insert** (Alt+I) -- go back to that field and type it there, after the same
  check. Offered only when trying again can work.
- **Copy** (Alt+C) -- put the text on the clipboard, to paste where you choose.
- **Cancel** or Escape -- let it go.

After Copy or Cancel, the focus goes back to the program you were in, so a
paste is one key away. To hear or read the reason again while the window is
open, press NVDA+B (JAWS: Insert+B), or reach it with object navigation.

A field Windows reports as a password field is refused, and Text Not Typed
offers Copy only. Inkwell also never types into the password managers and
sign-in windows it recognises (section 11). It cannot tell a password field
that does not say so to Windows, and does not claim to.

An ordinary expansion, and taking one back with Backspace (section 9a), follow
the same rule: they are typed only in the window you typed the abbreviation in. If the
focus has already moved on, Inkwell says "Not expanded" or "Not undone" with
the reason, and your abbreviation stays exactly as you typed it.

## 9b. Is it working? Test Expansion Here, and Statistics

**Test Expansion Here** (Ctrl+T in the Abbreviations menu, or a Test Expansion
key of your own from anywhere, chosen on the Keys page of Preferences) answers
"will typing work in this field?" before you rely on it. Put the cursor in the
field and press the key. Inkwell types a short test sentence, reads the field
back, and says one of four things:

- **Test passed.** The sentence arrived exactly, and Inkwell has taken it out
  again, so the field is as you left it.
- **Test failed.** Something else arrived. The text is left where it is, so you
  can see what went wrong, and Inkwell suggests turning on Offer a copy to
  paste instead of typing, on the Expansion page of Preferences.
- **Cannot tell.** The field does not let Inkwell read it back. The sentence
  stays, so you can check it yourself and delete it.
- **Not tested**, with the reason: no text field has the cursor, the field is
  read-only, or Inkwell is set to paste rather than type.

From the menu, Inkwell's window steps aside first so the test goes to the
program you were in.

**When an expansion may not have arrived.** After every expansion Inkwell reads
the field back where it can. If what it finds is not what it typed, it says
"The text may not have arrived as typed; check it", and keeps a copy. To get
that copy, open Inkwell (with your show and hide key, or from the tray) and
choose **Edit > Copy Unconfirmed Text** (Ctrl+Shift+C), then paste it where it
belongs. Inkwell says the real keys in that message.

**Is Inkwell running?** A Running key of your own, chosen on the Keys page,
says from anywhere whether Inkwell is running and whether expansion is on,
paused, starting or off in Safe Mode.

**Statistics** (Ctrl+Shift+T in the Abbreviations menu) opens a plain-text
report in a window that stays open: how many times you expanded this week and
about how many minutes of typing that saved (at 50 words a minute), the same
since Inkwell began counting, your ten most used abbreviations, and those not
used in 90 days, to help tidy a long library. Inkwell counts only how many
expansions and how many characters each day; it never keeps what was typed.

## 9c. Suggestions from your typing

Inkwell can notice phrases you type often, such as a sign-off you type every
day, and suggest making each one an abbreviation. This is off until you turn it
on, and Inkwell asks you first.

**Turning it on.** Choose **Abbreviations > Suggestions from Your Typing >
Learn from My Typing** (Ctrl+Alt+L), the same row in the tray menu, or check
**Suggest abbreviations from my typing** on the Suggestions page of Preferences
and press OK. Inkwell explains what it keeps and asks "Turn on suggestions from
your typing?". No is the default, so pressing Enter leaves it off. Choose Yes to
turn it on.

**When it has a suggestion.** Once you have typed the same phrase of 3 to 12
words 5 times in 14 days, Inkwell plays one short sound. Nothing opens and your
focus stays where it is. About once an hour, if the number has changed, Inkwell
also says how many suggestions are waiting, for example "Inkwell has 3
suggestions from your typing."

**Looking at the suggestions.** Choose **Abbreviations > Suggestions from Your
Typing > Suggestions from Your Typing...** (Ctrl+Shift+G), or the same row in
the tray. The list has the phrases, the one you type most often first, with how
many times and the program you last typed each one in. Below it, the
**Abbreviation** box has a short form for the selected phrase, the first letter
of each word, which you can change. Then press one of:

- **Make Abbreviation** (Alt+M, or Enter in the Abbreviation box): adds the
  abbreviation to your library, the one QUILL shares. If you already have that
  abbreviation, Inkwell says so and you can choose another.
- **Not This One** (Alt+N): the phrase is never suggested again.
- **Not in This Program** (Alt+P): Inkwell stops learning from your typing in
  the program the phrase was typed in, and forgets the phrase.

Close (or Escape) leaves anything you did not answer for next time.

**Choosing where it learns.** On the Suggestions page of Preferences, **Learn
in** is either **Every program except those listed** or **Only the programs
listed**, for example only Outlook and Word. Add a program by its file name,
such as `outlook.exe`, or pick one that is running, then press Add.

**Pausing, looking, forgetting.** The same submenu has:

- **Pause Learning for an Hour** (Ctrl+Alt+P), also in the tray. Nothing you
  type is learned for an hour. Choose it again to start learning sooner.
- **Show What Inkwell Has Learned...** (Ctrl+Alt+W): a plain-text window with
  every phrase Inkwell keeps in words, how often and where you typed it, how many
  phrases it is only counting as scrambled numbers, and where its file is.
- **Forget Everything Learned...** (Ctrl+Alt+Shift+F): after a question whose
  default is No, Inkwell forgets every phrase and every answer you gave, and
  starts again from nothing.

Turning **Learn from My Typing** off deletes everything Inkwell learned, at
once. The privacy section (section 18) says exactly what it keeps.

## 10. Sharing one library with QUILL

Inkwell and QUILL use the same `abbreviations.json` in the same data folder. Add
an abbreviation in QUILL's own Abbreviation Manager and it expands system-wide
within moments; add one here and QUILL's editor knows it. Inkwell re-reads the
file whenever it changes on disk, so neither app needs restarting.

This is also why an installed Inkwell keeps its data in `%APPDATA%\Quill` rather
than a folder of its own.

## 10a. Where it works

Expansion runs wherever you can type or edit: browsers, mail, chat, forms,
office applications, code editors, terminals, and dialog boxes. Two limits are
worth knowing about, because both look like faults and neither is one.

**Somewhere you cannot type.** Before replacing anything, Inkwell checks that
the thing with focus actually accepts text. Typing into a list that is doing
type-ahead, or a page where Backspace means "go back", would be worse than not
expanding at all. Where it cannot tell, it goes ahead -- a missed expansion is
the more annoying failure.

**An application running as administrator.** Windows does not let a normal
program see keys typed into an elevated one, so nothing expands there. Inkwell
says so the first time focus lands in such a window. If you need expansion in
it, start Inkwell as administrator too.

**Only in some programs.** An abbreviation can be kept to the programs you
choose: "only in Outlook and Thunderbird". In the edit window, Works in says
where it expands -- Every program, at first -- and Programs... (Alt+G) changes
it. Type a program's name, such as outlook, or pick one that is running now
from the list, and press Add; Delete, or Remove, takes one off. An empty list
means every program. To do the same for a whole group at once, use Groups
(section 8). It is the opposite of Excluded Applications, which lists the
programs Inkwell never types into at all.

**However you type.** Inkwell expands an abbreviation however its letters
arrive: from the keyboard, from a braille display's keyboard through NVDA or
JAWS, from the Windows On-Screen Keyboard or the touch keyboard, and from a
switch or AAC program that types for you. Dictation is different: most of it
puts a whole phrase in at once rather than typing letter by letter, so a
dictated abbreviation does not expand by itself. Say the abbreviation, then
press your Expand Word key (section 9), and it expands.

**How Inkwell types.** Inkwell finds out which screen reader is running and
types the way that works best with it. At first that is the same for every
screen reader: each character as the key that types it on your keyboard,
which your screen reader treats as ordinary typing. If a program garbles
expansions, use Test Expansion Here there (section 9b) and tell us the result,
with the program and the screen reader, so that program can be given a method
that works.

## 10b. Inside QUILL itself

QUILL expands your abbreviations in its own editor, from the document, without
synthesising a single keystroke -- which is faster and safer than anything a
system-wide expander can do. So Inkwell deliberately keeps out of QUILL's editor
window and lets it do the work. Same abbreviations, same settings, same results;
only the mechanism differs, and you should never be able to tell.

## 11. Where expansion refuses to run

Typing into the wrong window is worse than not expanding at all, so Inkwell
refuses outright in:

- Password managers (1Password, Bitwarden, KeePass and KeePassXC, LastPass,
  Dashlane, Keeper, NordPass, RoboForm, Enpass).
- The Windows sign-in and lock screens, the credential prompt, and the UAC
  dialog.
- Any window whose title suggests a credential prompt -- sign in, log on,
  password, passcode, authenticate, unlock, Windows Security.

To add your own, open **Tools > Preferences** (Ctrl+,) and choose the
**Excluded Applications** page. Type a program's file name, such as
`notepad.exe`, in **Add a program**, or pick one that is running now from its
list, and press **Add**. To take one off, select it and press **Remove** or
Delete, or use the Applications key for a menu with Remove. OK saves the list.
The decision is made from the foreground window alone --
its program, its class, and its title. Nothing is ever decided from what you
typed.

## 12. Typing versus pasting

By default an expansion is typed, as synthesised keystrokes. That is the right
default: it never touches your clipboard.

A few applications -- some rich editors, some terminals -- drop fast synthetic
keystrokes. For those, turn on **Offer a copy to paste instead of typing**, on
the **Expansion** page of Preferences (Ctrl+,). Inkwell
leaves the text you typed and the clipboard alone and offers two choices.
**Copy Replacement** copies the expansion for you to paste over the abbreviation
yourself. Select just the abbreviation so you do not replace the space or
punctuation you already typed. **Cancel** (the default, also Escape) changes
neither the text nor the clipboard.

This can also be set **per application**. List the program's file name under
`paste_processes` in `inkwell.json` beside the abbreviation library; only that
program offers to copy the expansion.

It can also be set **per group** (How It Arrives in Groups, section 8) and
**per abbreviation** (How it arrives in the edit window, section 5). When they
disagree, the most specific choice wins:

1. The abbreviation's own choice, if it has one.
2. Otherwise its group's choice, if the group has one. A group set to paste
   is offered as a copy even in a program set to type, and the other way
   round.
3. Otherwise the program's choice, from `paste_processes`.
4. Otherwise **Offer a copy to paste instead of typing** in Preferences.

## 13. Import and export

The manager's **Export...** button writes the shared library as a file. It is
the honest backup of everything, including every per-entry setting.

**Import...** (Alt+I) brings abbreviations in; so does **Abbreviations > Import
Abbreviations...** (Ctrl+O) in Inkwell's window. The Import Abbreviations window
lists where they can come from:

- **Any supported file** -- choose a file, and Inkwell works out which program
  made it.
- **A Quill Inkwell or QUILL backup (.json)**, made with Export.
- **Espanso** match files (.yml), **AutoHotkey** scripts with hotstrings
  (.ahk), **Beeftext** backups (.json), **Raycast** snippet exports (.json) and
  **Clipman** exports.
- **Microsoft Word AutoCorrect** -- Inkwell asks Word itself for its
  AutoCorrect list, so Word must be installed. A formatted entry is left out
  and named.
- Programs marked **needs a sample file**, such as PhraseExpress and aText,
  whose export format is not publicly documented. Inkwell does not guess at it:
  the window says so, and a sample export with a few entries of each kind would
  let it learn the format.

Arrow to one and its description is below. Next (Enter) goes on to choose the
file. Nothing has changed yet: the **Import Preview** window says first what
will happen -- "142 entries, 3 conflicts, 5 skipped because they run code" --
then lists every entry left out with its reason and where it is in the file,
every trigger you already have, and anything that will behave a little
differently. Choose the group they go into (Imported from Espanso, at first),
and what to do when an imported trigger is one you already use: keep yours, the
default, so an import never quietly changes something you wrote; replace yours;
or keep both. Extra triggers count, so an imported `addr` is a conflict with an
entry of yours whose other trigger is addr. Import does it.

Inkwell never runs anything from the file: an entry that would run a script or
a command is left out, and the preview says so.

**Undo Last Import** (Alt+M, or **Abbreviations > Undo Last Import**, Ctrl+Shift+Z, in
Inkwell's window) takes the most recent import back in one step:
what it added is removed and what it replaced is put back, even after Inkwell
has been closed. If you have changed some of the imported entries since, it
names them first, because their changes would go too. No is the default.

Each says what it did, and where, instead of showing a box: "Exported 42
abbreviations to abbreviations.json in Documents." An import says how many it
added from which file, how many were already in your list, and how many entries
it could not use because they had no abbreviation or no text. If you missed it,
**Help > Repeat Last Result** (`F9`) says it again, and **Help > Activity...**
(`Shift+F9`) keeps it with an **Open Folder** button. A file that cannot be read or written still
gets a box, because nothing changed and it needs your attention.

If the library itself cannot be read when Inkwell starts, Inkwell starts with
its built-in abbreviations and copies the damaged file aside first, as
`abbreviations.damaged-<date>-<time>.json` in the same folder, so saving does
not destroy it. It says so once: "Your abbreviation library could not be read,
so Quill Inkwell started with its built-in abbreviations. Your library was kept
as ...".

## 14. Preferences

**Tools > Preferences** (Ctrl+,) holds every Inkwell setting, in seven pages.
It opens in **Find a setting**, where you can type part of a setting's name to
search every page at once. Tab moves to the list of pages: arrow up and down to
choose one, and Tab again to move into it. Ctrl+Tab and Ctrl+Shift+Tab move
between pages from anywhere in the window. Preferences opens on the page you
used last. F1 on any setting says what it does.

| Page | Setting | Default | Meaning |
| --- | --- | --- | --- |
| General | Start Quill Inkwell with Windows | Off | Starts it when you sign in. |
| General | Start minimized to the tray when Windows starts | Off | When you sign in, starts with only the tray icon. Not offered in a portable copy. |
| General | Start minimized to the tray | Off | Whenever it starts, opens with no window. |
| General | Close button keeps Quill Inkwell running | On | Close hides to the tray instead of exiting. |
| General | AI Task Notifications... | Off | A Windows notification about AI tasks (section 20). |
| Expansion | Expand abbreviations in other applications | On | The master switch. Also Abbreviations > Expand in Other Applications (Ctrl+Shift+E). |
| Expansion | Offer a copy to paste instead of typing | Off | Offer Copy Replacement or Cancel (section 12). |
| Expansion | Learn mode: describe triggers instead of expanding | Off | Also Abbreviations > Learn Mode (Ctrl+Shift+R). See "Learning a library" below. |
| Expansion | Correct common typos in every program | Off | AutoCorrect everywhere. See "Typos and spelling" below. |
| Expansion | Plain time code types | As before | What a time code with no style of its own types: as before (abbreviations 12-hour, snippets 24-hour), 12-hour, 24-hour, or the Windows time format. |
| Excluded Applications | The list | Empty | Your additions to the permanent list (section 11). |
| Sound and Speech | Announce every expansion | Off | A short spoken confirmation, on top of what each entry says. |
| Sound and Speech | Play a sound when text expands | On | A short, soft sound after each expansion. |
| Sound and Speech | When an action works | Play a sound and speak | Sound only, speech only, both, or nothing, for an outcome that worked. A failure is always spoken. |
| Sound and Speech | Play a tone for a near miss | Off | A word one letter away from an abbreviation plays a tone. |
| Sound and Speech | Also say Did you mean for a near miss | Off | Says "Did you mean sig?" as well as the tone. |
| Sound and Speech | Play a tone for a misspelled word | Off | The live spelling alert. |
| Sound and Speech | App Sounds Play On... | System default | Where Inkwell's sounds play (section 14a). |
| Clipboard | Keep a history of what I copy | Off | The clipboard history (section 14b). Turning it off deletes everything it kept. |
| Clipboard | Entries to keep | 1000 | When the history is full, the oldest entry that is not pinned makes room. |
| Clipboard | Delete unpinned entries after this many days | 0 | 0 keeps entries until the history is full. |
| Clipboard | Never keep copies from these programs | Empty | Programs whose copies are never kept, on top of password managers and sign-in windows. |
| Clipboard | Skip card numbers, one-time codes, long keys and tokens | Off | A copy that looks like one is not kept. |
| Clipboard | Append mode joins copies with | New line | What goes between copies in append mode. |
| Clipboard | Combine joins entries with | New line | What Combine puts between marked entries. |
| Clipboard | Clear the clipboard after Inkwell pastes | Off | So what you pasted does not stay on the clipboard. |
| Clipboard | Clipman program | Empty | Only if Inkwell cannot find Clipman by itself. |
| Suggestions | Suggest abbreviations from my typing | Off | Suggestions from your typing (section 9c). Asks first; turning it off deletes everything it learned. |
| Suggestions | Learn in | Every program except those listed | Or only the programs listed. |
| Suggestions | Programs for that choice | Empty | The programs Learn in names, by file name. |
| Keys | Show and hide key | None | Shows or hides the window from anywhere (section 3). |
| Keys | Quick Insert key | None | Opens Quick Insert from anywhere. |
| Keys | Expand Word key | None | Expands the word just typed, from anywhere. |
| Keys | Copy path key | None | In File Explorer, copies the full path of the focused file or folder. |
| Keys | Copy web address key | None | In a web browser, copies the address of the page you are on. |
| Keys | Clipboard keys | Alt+Shift+1 to Alt+Shift+8 | Paste a recent entry, and the other clipboard keys (section 14b). Only while the history is on. |

**Announcing and the sound are separate.** Turn off **Play a sound when text
expands** to keep a quiet desk and still hear "Expanded to" when announcing is
on, or keep the sound and leave announcing off, which is how Inkwell starts. An
abbreviation whose own Sound is set to always or never play keeps its choice
(section 5).

**Learning a library.** In learn mode, typing an abbreviation says what it
would do instead of doing it: "sig types Regards, Jeff. 2 lines." Nothing is
typed or erased, and the space or punctuation you typed stays. It is a safe way
to explore a big library, or one somebody shared with you. Turn it off the
same way, with Ctrl+Shift+R.

**Near misses.** With **Play a tone for a near miss** on, a word one letter
away from one of your abbreviations -- one letter wrong, missing, extra, or two
swapped, such as `sgi` for `sig` -- plays a short tone. Press your Expand Word
key (Keys page) straight away and Inkwell types `sig`'s expansion in place of
the word. Typing anything else forgets it.

**Typos and spelling.** With **Correct common typos in every program** on,
Inkwell fixes common typos in any program as you finish the word: `teh `
becomes `the `, and `Teh ` becomes `The `. It uses the same Common typos list
as QUILL and QUILL Lite, with any corrections of your own. Web addresses, email
addresses, file paths and words in capitals are left alone. If a correction is
wrong, press Backspace straight away: the word you typed comes back, and
Inkwell will not correct that word again until it restarts. With **Play a tone
for a misspelled word** on, finishing a word QUILL's spelling dictionary does
not know plays a tone, once per word.

**A sound for each outcome.** Inkwell has a different sound for each outcome:
expanded, taken back, refused, waiting for you to fill in a form or choose an
entry, the library changed in another app, a clip pasted, a typo corrected, and
a near miss. **When an action works** chooses whether a success is a sound,
spoken, both, or nothing. A failure, such as "Not expanded, because the focus
moved", is always spoken whatever you choose.

OK keeps your changes and Cancel leaves them as they were, except a key chosen
on the Keys page, which changes at once. Inkwell's preferences are kept in
`inkwell.json` beside the library.

Abbreviations themselves are not listed here: they are shared, and they live in
QUILL's `abbreviations.json`.

## 14a. Where Inkwell's own sounds play

Quill Inkwell makes short sounds of its own, such as the one that confirms an expansion. You choose where they play, and you can turn them off.

- **Alt+Shift+M** turns Quill Inkwell's sounds off. Press it again and they come back, on the same sound card as before. You hear a short sound as they go off, and another where they now play when they come back on, and both are spoken too. **Tools > App Sounds** has a check mark that shows whether they are on.
- The **App Sounds Play On...** button on the **Sound and Speech** page of **Tools > Preferences...** (Ctrl+,) lets you pick where they play:
  - **System default**. This is where it starts. The sounds go where Windows sends sound.
  - **None (no sounds)**. Quill Inkwell makes no sounds at all. Everything it tells you is still spoken.
  - **Any sound card or headset in the list.** The sounds get a device of their own.

After you choose, one sound plays on the new device, so you know straight away where it went.

If the device you chose is unplugged or asleep, you still hear every sound, on the system default, and Quill Inkwell tells you once. When the device comes back, the sounds go back to it by themselves.

This changes Quill Inkwell only. Your other QUILL apps keep their own choice, unless you have checked "Share these choices with my other Quill apps", which copies a change here to the others that share. Your screen reader is never moved.

Which sounds you hear comes from the family's sound scheme, and two come with it: Ink, QUILL's own and the one every app starts with, and VS Code Signals, the accessibility signal sounds from Visual Studio Code, used under the MIT licence. Choose one in the Sound Scheme window of QUILL or QUILL Lite, and Quill Inkwell plays it too, from the next time it starts. Anything VS Code Signals has no sound for stays quiet, or is spoken instead.

## 14b. Clipboard history

Quill Inkwell can keep a history of what you copy in any program, so you can
paste something you copied an hour ago, not only the last thing. It is **off
until you turn it on**: nothing is kept, and no key is taken, until you do.

**Turning it on.** Open **Tools > Preferences** (Ctrl+,), go to the
**Clipboard** page and check **Keep a history of what I copy**, then press OK.
If Clipman is running on your computer, Inkwell first asks whether to keep
using Clipman or let Inkwell keep a history too. **Keep Using Clipman** is the
default, so you never end up with two histories by accident.

**Turning it off** deletes everything the history kept, pinned entries too.
Inkwell asks first, and No is the default.

**What is never kept.** Copies from password managers, sign-in windows and
password fields are never kept. You can add programs of your own on the
Clipboard page, and choose to skip anything that looks like a card number, a
one-time code or a long key. The history is kept on your computer only,
encrypted so that only your Windows account can read it.

### Pasting a recent copy from anywhere

While the history is on, these keys work in every program:

- **Alt+Shift+1** pastes the most recent entry, **Alt+Shift+2** the one before,
  and so on up to **Alt+Shift+8** for the eighth.
- The ninth and tenth have no key until you choose one, because QUILL uses
  Alt+Shift+9 and Alt+Shift+0 for its own commands.
- When a key cannot be set, Inkwell says so once, for example
  "2 keys were not set, because another program is already using that key".
  Choose other keys on the **Keys** page of Preferences, where each clipboard
  command is listed with its key, or None, and why a key was not set.

The entry is pasted where you were working, and Inkwell says what it pasted.

### Pictures

A picture you copy, such as a screenshot or an image copied in your browser,
is kept too, and described by its size and shape: "Image, 1024 by 768, 3.1 MB,
from Edge". When a program copies text and a picture together, as a
spreadsheet does, the text is what is kept. Pasting a picture puts it back on
the clipboard and pastes it where you were; if that place is not in front any
more, Inkwell says the picture is on the clipboard so you can press Ctrl+V
yourself. Pictures are encrypted like the rest of the history. Inkwell keeps
the 50 most recent, removing the oldest unpinned one first, and skips a
picture larger than 40 MB. A picture cannot be marked, combined or made an
abbreviation, because those work on text.

### The Clipboard menu

| Command | Key | What it does |
| --- | --- | --- |
| Clipboard History... | Ctrl+H | The list of everything you copied (below). |
| Append Mode | Ctrl+Shift+J | Each copy is added to the end of the clipboard instead of replacing it. Press again to stop. |
| Speak Clipboard | Ctrl+Shift+S | Says what is on the clipboard now. |
| Clear Clipboard | Ctrl+Shift+Delete | Empties the clipboard. |
| Stop Paste in Order | Ctrl+Shift+O | Ends a Paste in Order run early. |
| Clip Slots, Store the Clipboard in a Slot... | Ctrl+Shift+F5 | Keeps the clipboard in one of twelve slots, the same slots as QUILL's Copy Tray. |
| Clip Slots, Paste from a Slot... | Ctrl+Shift+F6 | Pastes a slot. |
| Clip Slots, Speak a Slot... | Ctrl+Shift+F7 | Says what a slot holds. |

A command that cannot act right now is dimmed when you open the menu, and if
you press its key anyway Inkwell says why, such as "Clipboard history is off."

### The Clipboard History window

The window lists what you copied, newest first. Each row says where it is in
the marked order, what it is and its first words, the program it came from,
and whether it is pinned. Type in **Search** to show only the entries with
those words.

On an entry:

- **Enter** pastes it where you were working when you opened the window.
- **Space** marks it, **full stop** unmarks it, and **slash** clears every
  mark. The marks are numbered in the order you make them.
- **Delete** deletes it, **F2** names it, and **Ctrl+C** copies it back to the
  clipboard.
- **Ctrl+K** (Open Link) opens an entry that is a web address in your
  browser, and **Ctrl+E** (Open Folder) shows an entry that is a file or
  folder in File Explorer: a folder opens, and a file is shown selected in its
  folder. Each button is available only when the entry is the right kind; if
  you press the key on another entry, Inkwell says why.
- **Ctrl+P** pins it, so it is never removed to make room, and **Ctrl+N** makes
  it an abbreviation.
- The Applications key, or Shift+F10, opens a menu of everything you can do,
  with each key shown.

**Paste in Order** pastes the marked entries one at a time. Close the
window or go back to your program, and each **Ctrl+V** pastes the next marked
entry, in order. Inkwell says which one it pasted, and Ctrl+V goes back to
normal after the last one, or when you choose **Stop Paste in Order**.

**Combine** joins the marked entries into one, with the separator you
choose, and copies it.

**Clear All** deletes every entry except pinned ones, after asking.

### Clipman

If you use Clipman, the **Clipman** submenu works with it. Inkwell never
changes Clipman's own history.

| Command | Key | What it does |
| --- | --- | --- |
| Open Clipman History | Ctrl+Shift+H | Opens Clipman's own window. Clipman must be running. |
| Send the Clipboard to Clipman | Ctrl+Shift+F12 | Adds what is on the clipboard to Clipman. |
| Import from Clipman... | Ctrl+Shift+I | Copies Clipman's history into Inkwell's. If Clipman has a password, Inkwell asks for it and does not keep it. |
| Use Copied Clipman Entries... | Ctrl+Shift+U | After you copy entries inside Clipman, makes them abbreviations or adds them to Inkwell's history. Names and groups are kept. |
| Pause Clipman While Inkwell Expands or Pastes | Ctrl+Shift+F9 | Clipman does not record what Inkwell pastes. |

In the Clipboard History window, the **Send to Clipman** button sends the
selected entry, or the marked ones.

**Clipman's entries in Clipboard History.** When Clipman is on your computer,
the Clipboard History window also lists Clipman's entries, after Inkwell's
own, and the From column says Clipman. Inkwell asks Clipman for a fresh copy
of its history each time the window opens; press **F5** to ask again. An entry
both apps kept is listed once. Clipman's entries keep their names and pins,
and you can paste them, copy them, make them abbreviations, store them in a
clip slot and open their links. Inkwell only reads them: pinning, naming,
deleting and marking are not available on Clipman's entries, so change those
in Clipman. If Clipman keeps its history behind a password, Inkwell asks for
it once and forgets it when the window closes. The window opens for
Clipman's entries even when Inkwell's own history is off. Without Clipman,
nothing about the window changes.

## 15. Keyboard reference

| Action | Keys |
| --- | --- |
| Show or hide Inkwell, from anywhere | The key you chose on the Keys page of Preferences (none at first) |
| Quick Insert from anywhere | The key you chose (none at first) |
| Expand the word I just typed, from anywhere | The key you chose (none at first) |
| Copy the path of the file or folder focused in File Explorer | The Copy Path key you chose (none at first) |
| Copy the web address of the browser in front | The Copy Web Address key you chose (none at first) |
| Take back the expansion that just fired | Backspace, before you type anything else |
| Back Up Family Settings | Ctrl+Shift+F10 |
| Restore Family Settings | Ctrl+Shift+F11 |
| Exit | Ctrl+Q |
| Copy the selected abbreviation's expansion | Ctrl+C |
| Minimize to the tray | Ctrl+W |
| Manage abbreviations | Ctrl+M |
| Libraries | Ctrl+L |
| Export Group as Library | Ctrl+Shift+L |
| Edit the selected abbreviation | Ctrl+E, or Enter in the list |
| Insert Variable, in the edit window | Alt+V |
| Groups, in Manage Abbreviations | Alt+G |
| Import, and Undo Last Import, in Manage Abbreviations | Alt+I, and Alt+M |
| Import Abbreviations, from Inkwell's Abbreviations menu | Ctrl+O |
| Undo Last Import, from Inkwell's Abbreviations menu | Ctrl+Shift+Z |
| Test Expansion Here | Ctrl+T |
| Statistics | Ctrl+Shift+T |
| Copy Unconfirmed Text | Ctrl+Shift+C |
| Test Expansion Here, from anywhere | The key you chose on the Keys page (none at first) |
| Is Inkwell running, from anywhere | The key you chose on the Keys page (none at first) |
| Hear an entry, in Quick Insert | Alt+H |
| View an entry, in Quick Insert | Alt+W |
| Move Up and Move Down, in Manage Abbreviations | Alt+Up, Alt+Down |
| Move to Category, in Manage Abbreviations | Ctrl+Shift+M |
| Sort A to Z, in Manage Abbreviations | Ctrl+Shift+S |
| Review before typing, in Quick Insert | Alt+R |
| New abbreviation from the clipboard | Ctrl+Shift+N |
| Quick Insert | Ctrl+K |
| Expand the word I just typed, in Inkwell's menu | Ctrl+Alt+E |
| Turn expansion in other applications on or off | Ctrl+Shift+E |
| Learn mode on or off | Ctrl+Shift+R |
| Suggestions from Your Typing | Ctrl+Shift+G |
| Learn from My Typing, on or off | Ctrl+Alt+L |
| Pause Learning for an Hour, or start learning again | Ctrl+Alt+P |
| Show What Inkwell Has Learned | Ctrl+Alt+W |
| Forget Everything Learned | Ctrl+Alt+Shift+F |
| Make Abbreviation, Not This One and Not in This Program, in Suggestions from Your Typing | Alt+M, Alt+N, Alt+P |
| How it arrives, in the edit window | Alt+H |
| How It Arrives, in Groups | Alt+A |
| Preferences | Ctrl+, |
| App Sounds on or off | Alt+Shift+M |
| Paste the 1st to 8th most recent clipboard entry, from anywhere | Alt+Shift+1 to Alt+Shift+8, while the history is on |
| Clipboard History | Ctrl+H |
| Append Mode on or off | Ctrl+Shift+J |
| Speak Clipboard | Ctrl+Shift+S |
| Clear Clipboard | Ctrl+Shift+Delete |
| Stop Paste in Order | Ctrl+Shift+O |
| Store, paste or speak a clip slot | Ctrl+Shift+F5, Ctrl+Shift+F6, Ctrl+Shift+F7 |
| Open Clipman History | Ctrl+Shift+H |
| Send the Clipboard to Clipman | Ctrl+Shift+F12 |
| Import from Clipman | Ctrl+Shift+I |
| Use Copied Clipman Entries | Ctrl+Shift+U |
| Pause Clipman While Inkwell Expands or Pastes | Ctrl+Shift+F9 |
| The context menu of a list | Applications key, or Shift+F10 |
| Ask about your abbreviations | Ctrl+Shift+8 |
| Which AI Am I Using | Ctrl+F8 |
| Choose Your AI | Ctrl+Shift+F8 |
| Suggest Abbreviations from a Document | Ctrl+Shift+A |
| Add Abbreviations from a Document | Ctrl+F3 |
| Use My ChatGPT Subscription | Alt+F5 |
| Use My Own AI Key | Alt+F2 |
| AI Usage | Ctrl+Alt+Shift+F2 |
| AI Privacy Agreement | Alt+Shift+F2 |
| Repeat Last Result: hear the last result again | F9 |
| Activity: this session's results, with Open Folder | Shift+F9 |
| Copy Last Announcement: what Inkwell said last, to the clipboard | Ctrl+F9 |
| User Guide | Shift+F1 |
| Ask Inkwell How To | Ctrl+F1 |
| Help for the window or control you are on | F1 |
| Key Card | Alt+Shift+/ |
| Find a Setting or Command | Ctrl+Shift+P |
| What's New | Ctrl+Shift+F1 |
| Changelog | Alt+Shift+F12 |
| Get Help from Support | Ctrl+Alt+F2 |
| Check for Updates | Ctrl+Alt+U |
| About Quill Inkwell | Ctrl+Alt+I |
| Spell Check the Selection | F7 |
| Spell and Define the Word before the cursor | Shift+F7 |
| Change Case of the Selection | Shift+F3 |
| Count the Selection | Ctrl+Alt+Shift+C |
| Copy a Table | Ctrl+Alt+T |
| Symbols and Emoji | Ctrl+Shift+F2 |
| Insert by Alt Code | Ctrl+Shift+F3 |
| Quick Note | Ctrl+Alt+N |
| Notes for Programs | Ctrl+Alt+Shift+N |
| Rewrite the Selection with AI | Ctrl+Shift+W |
| Run a Saved Prompt | Ctrl+Shift+Y |
| Manage Saved Prompts | Ctrl+Alt+Shift+Y |
| The Inkwell key, then a letter, from anywhere | The key you chose on the Keys page (none at first); the letters are in section 22 |

Every dialog follows QUILL's dialog conventions: Escape cancels, Enter activates
the default button, every control has a name your screen reader announces, and
focus starts where the work does.

**Menus that say what they can do.** When you open a menu, a command that
cannot act right now is dimmed: Copy Expansion and Edit Abbreviation without a
selected abbreviation, New from Clipboard with no text on the clipboard, and
Expand the Word I Just Typed while expansion is off. Your screen reader says
"unavailable". If you press the key anyway, Inkwell says why in a few words,
such as "No abbreviation selected."

**Context menus.** In the main window's list, in Manage Abbreviations, in Quick
Insert and in the Excluded Applications list, the Applications key or
Shift+F10 opens a menu for the selected row. The first row is what Enter does,
every row shows its key, and a row that cannot act is dimmed. In the main
window's list the menu has Edit Abbreviation (Enter), Copy Expansion (Ctrl+C),
New from Clipboard (Ctrl+Shift+N) and Manage Abbreviations (Ctrl+M). In Manage
Abbreviations it has Edit (Enter), Copy Expansion (Ctrl+C), Duplicate
(Ctrl+D), Enable or Disable (Alt+B), Delete (Delete), Move Up (Alt+Up), Move
Down (Alt+Down), Move to Category (Ctrl+Shift+M), Sort A to Z (Ctrl+Shift+S)
and New (Alt+N); those keys work in the list without the menu too. When the menu closes, you are back
on the same row.

**Your own order.** Manage Abbreviations lists the library in its own order,
which QUILL uses too. Alt+Up and Alt+Down move the selected entry one place
among those shown, and Inkwell says where it went: "Moved sig below addr."
Ctrl+Shift+M moves it to another category, and Ctrl+Shift+S sorts the whole
library A to Z again. A new entry goes in at its alphabetical place, without
undoing an order you made.

## 16. Portable mode

The portable zip carries a `data` folder next to `QuillInkwell.exe`. When that
folder is present, the abbreviation library and settings live on the stick, and a
portable QUILL sitting beside it shares them. Remove the stick and nothing is
left behind on the machine.

## 17. Safe Mode

With `QUILL_SAFE_MODE=1` set, Inkwell starts without installing the keyboard
hook at all and says so. The manager still works, so you can edit abbreviations;
nothing is watched and nothing is typed. The clipboard history is not read,
nothing on the clipboard is kept, and the Clipboard menu says "Safe Mode is on,
so the clipboard tools are off."
Every command on the AI menu says "AI is off in Safe Mode." and sends nothing.

## 18. Privacy

Inkwell has to notice typing to recognise an abbreviation. Here is exactly what
that means:

- **Bounded.** At most 64 characters are held at once, in memory only.
- **Never stored.** Nothing is written to disk, added to a log, or sent
  anywhere. There is no network code in the expansion path. The one exception
  is Suggestions from your typing, below, which is off until you turn it on.
- **Cleared constantly.** The buffer empties after every expansion, on Escape,
  on any arrow key, Home, End, Page Up or Down, Delete, or function key, on any
  Ctrl or Alt combination, whenever focus moves to another window, and whenever
  expansion is paused. While your screen reader's key (Insert, or CapsLock if
  you use it that way) is held, keys are reading commands, not typing, so they
  leave it alone.
- **Content-blind.** No rule anywhere looks at what you typed to decide whether
  to keep it. The check that suppresses expansion looks only at which window has
  focus, which is why it cannot be fooled by an unusual password field.
- **Its own output is ignored.** Inkwell marks the keystrokes it synthesises and
  skips them, so an expansion can never feed itself. Keystrokes from dictation
  software and on-screen keyboards are *not* skipped -- those users get
  expansion like everyone else. Some screen readers, JAWS among them, catch
  Backspace, Tab and Escape and send their own copy a moment later; Inkwell
  counts that copy as the same key, so one Backspace is always one Backspace.
- **Switchable.** Ctrl+Shift+E stops it, the tray menu stops it, and Safe Mode
  never starts it.
- **Never sent to an AI.** The AI menu (section 20) never sees what you type
  in other programs, and it has no part in expansion. Ask sends your
  abbreviation list; Suggest Abbreviations and Add Abbreviations from a
  Document send the text of a document you pick, and only after you say yes.
  Rewrite the Selection (section 21) sends the text you selected and your
  instruction, and only when you press its key; Define with AI sends one word.
- **Suggestions from your typing are off until you say Yes.** When they are
  on, this is exactly what happens:
  - Inkwell never learns from a password box (it checks on every word), a
    password manager, a Windows sign-in window, a program you excluded,
    QUILL's own editor, or text QUILL Transcribe types while you dictate.
  - It counts only phrases of 3 to 12 words, never single words.
  - Until a phrase has been typed 5 times in 14 days it is kept only as a
    scrambled number that cannot be turned back into words. Only then are the
    words kept, so it can suggest them.
  - A phrase you do not type again within 14 days is forgotten.
  - Everything is in one file in Inkwell's data folder, encrypted for your
    Windows account, so nobody else signed in to the computer can read it.
  - Nothing is sent anywhere. No AI is used, and there is no network code.
  - It is never put in a family backup. On a new computer it starts off, and
    knows nothing, until you turn it on there.
  - It learns only in the programs you choose (section 9c), and Pause Learning
    for an Hour stops it for an hour.
  - Show What Inkwell Has Learned lists everything it keeps. Forget Everything
    Learned empties it, and turning it off deletes it.
  - The learning happens separately from the keyboard watching, so it cannot
    slow your typing down.
- **The tools read only when you ask.** Spell check, change case, count and
  the other tools in section 21 read the selection or the word before the
  cursor at the moment you press their key, and never a password field.
- **The clipboard history is separate, and off until you turn it on.** It
  keeps what you copy, not what you type, encrypted for your Windows account,
  and never copies from password managers, sign-in windows or password fields.
  Turning it off deletes it (section 14b).
- **Libraries are checked only where you said.** A library at a web address
  is checked at most once a day, and only after you said yes to it; nothing is
  sent but the request for the library. Safe Mode checks no web address.
- **Self-repairing, not self-extending.** Windows silently removes a keyboard
  hook that responds too slowly, so Inkwell quietly re-installs its own every few
  minutes. That refresh changes nothing about what is watched or kept.

## 18a. Typing echo and punctuation

Inkwell does not change how your screen reader echoes typing or how much
punctuation it reads, and has no setting for either: those stay with your
screen reader, so they behave the same everywhere. When an expansion is typed,
your screen reader may echo each character or word as it arrives. To change
that:

- **NVDA:** NVDA menu (NVDA+N), Preferences, Settings, Keyboard: Speak typed
  characters and Speak typed words. NVDA+2 and NVDA+3 turn them on and off.
  Punctuation level is on the Speech page, or NVDA+P.
- **JAWS:** Settings Center (Insert+F2, then Settings Center), Keyboard, Typing
  Echo: characters, words, both or none. Insert+2 cycles it. Punctuation is under
  Speech, Punctuation, or Insert+Shift+2.
- **Narrator:** Narrator settings (Windows+Ctrl+N), Change how much content
  you hear: Hear characters as you type and Hear words as you type.

If you would rather hear only what Inkwell confirms, set each entry's
confirmation in its Speak setting (section 5) and turn typing echo down in your
screen reader.

## 19. Troubleshooting

**Nothing expands anywhere.** Check Ctrl+Shift+E is on, and that the window in
front is not one of the excluded ones (section 11). If Inkwell warned at startup
that Windows refused the keyboard hook, see the next item.

**Nothing expands in one particular application.** If Inkwell announced that the
application runs as administrator, that is the reason (section 10a). Otherwise the
application may not report itself as editable, or may be dropping the typed
keystrokes -- press your Expand Word key there to expand on demand (choose one
on the Keys page of Preferences if you have not), and if that works
but ordinary typing does not, add the program to the per-application paste list
(section 12).

**"Expansion unavailable" at startup.** Windows refused the low-level keyboard
hook. Almost always this means the application you are typing into runs at a
higher privilege level than Inkwell -- Windows does not let a normal program see
keys sent to an elevated one. Start Inkwell the same way you start that
application.

**It expands in QUILL but not elsewhere, or the reverse.** They share a library
but not a switch: QUILL's editor expansion has its own setting, and Inkwell's
Ctrl+Shift+E governs everywhere else.

**A new abbreviation is not recognised.** Both apps re-read the file when it
changes; if one was mid-edit when the other saved, close the manager and try
again.

**Some text arrives scrambled or truncated in one particular app.** Turn on
Offer a copy to paste instead of typing, in Preferences (section 12).

**An abbreviation fires when I do not want it.** Press Backspace straight away to
take it back (section 9a). If it keeps happening, set that entry's *Expand
after* to Never; Quick Insert can still reach it.

**I want to hear the expansion but not the sound, or the reverse.** They are
two settings on the Sound and Speech page of Preferences (section 14).

**Text looks blurry, or a window is the wrong size.** Quill Inkwell scales itself for each monitor. Text stays sharp at 125, 150 or 200
percent, and when you move a window to a monitor with different scaling;
windows and list columns keep their proportions. If a window looks wrong at
your scaling, you can turn this off to see whether it is the cause. Search
Windows for "Edit environment variables for your account", add a variable
named `QUILL_DPI_UNAWARE` with the value `1`, and start Quill Inkwell again.
Windows then stretches it the old way, so text is blurrier. Delete the
variable to put scaling back, and tell support what you saw.

## 20. AI: Ask, and suggested abbreviations

Quill Inkwell can use the same AI as the rest of QuillVille. It is all on the
**AI** menu (Alt+I), and nothing happens until you choose an AI and agree to
the privacy agreement. Inkwell signs in on its own, as QUILL Inkwell, so its
choice does not change QUILL's.

- **Choose Your AI** (Ctrl+Shift+F8) picks where the AI comes from: QUILL's
  free AI, your ChatGPT plan, GitHub Copilot or your own key.
- **Which AI Am I Using** (Ctrl+F8) says which one is in use. The **AI** line
  in Inkwell's window says the same thing; Tab to it and press Enter to open
  Choose Your AI.
- **Ask** (Ctrl+Shift+8) opens a conversation about your abbreviations. Your
  list goes with each message, by abbreviation and expansion, most used first,
  so you can ask "What do I type most?" or "Which of these could be shorter?".
  Nothing you type in other programs ever goes with it.
- **Use My ChatGPT Subscription** (Alt+F5), **Use My Own AI Key** (Alt+F2),
  **AI Usage** (Ctrl+Alt+Shift+F2) and **Privacy Agreement** (Alt+Shift+F2)
  are the same as in the other apps.

### AI task notifications

When you start an AI task or ask the AI something and then go to another program, Quill Inkwell can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, press **AI Task Notifications...** in Preferences and choose a level. You can also choose it in **Notify me about AI tasks** in **Choose Your AI**, in the AI menu.

What to expect:

- A notification appears only while Quill Inkwell is in the background. When Quill Inkwell is in front, it tells you the usual way instead.
- Quill Inkwell never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

### Suggest Abbreviations from a Document

**AI > Suggest Abbreviations from a Document...** (Ctrl+Shift+A) reads a
document of yours and suggests abbreviations for the long words and phrases it
repeats.

1. Press Ctrl+Shift+A and pick a document: plain text, Markdown, Word (.docx)
   or rich text (.rtf). Cancel stops here and nothing is read.
2. Inkwell asks before anything leaves your computer, for example "The first
   2,400 words of notes.docx go to My ChatGPT plan to suggest abbreviations.
   Send them?". No is the default. Only the text goes; the file's name and
   folder stay on your computer.
3. The **Suggest Abbreviations** window lists each suggestion as a check box,
   such as "mtg, expands to the Tuesday planning meeting". Every box starts
   unchecked. Check the ones you want and press OK; Cancel adds none.

Inkwell says how many it added, and they show up in the list straight away,
in QUILL too. An abbreviation you already have is never suggested, so nothing
here can replace one of yours. You can change or delete any of them later in
Manage Abbreviations.

### Add Abbreviations from a Document

**AI > Add Abbreviations from a Document...** (Ctrl+F3) does the same job as a
conversation instead of one request. Type what you want, such as "add
abbreviations for the long names and phrases in my report", and the AI asks you
to pick the document with the same Open window. Inkwell then asks the same
question Suggest does before any of its text goes, with No as the default. The
AI can look at the abbreviations you already have, so it does not suggest a
second one for something you have covered, and you can tell it what to change:
"make them shorter", "leave out the people's names".

When it is ready it shows you every abbreviation it wants to add, one a line,
like "tpm -> the Tuesday planning meeting". Any that clashes with one you
already have is listed separately as left out, with yours beside it, so
nothing here can replace one of yours. Press Apply to add them all, or Don't
Apply to add none; they go into the same library QUILL uses.

This needs an AI that can run tasks, such as My ChatGPT plan or GitHub Copilot.
With any other AI the menu item says "(needs an AI that runs tasks)" and offers to
switch instead of sending anything.

The AI never types for you. Expansion in other programs works exactly as it
did, and the AI has no part in it.

## 21. Tools for the text in any program

These work on the text in whatever program you are using: Notepad, Word,
Outlook, a web page's edit box. Each has a key in Inkwell's **Tools** menu,
and a letter after the Inkwell key (section 22), which is quicker because you
never leave your program. From the Tools menu, Inkwell steps aside first and
works on the program behind it.

Anything Inkwell puts back goes only where the text came from, and only if
the same text is still selected, as with every expansion (section 9a). If
the focus has moved, nothing is written; Inkwell says so and offers to copy
the new text instead. A password field is never read.

### Spell check the selection

Select some text and press **F7** (Tools, Spell Check the Selection). QUILL's
spelling review opens on it: each misspelled word, its first suggestion and
how many there are. When you finish, the corrected text replaces your
selection. Words in your QUILL personal dictionary count as spelled right.

### Spell and define the word before the cursor

Press **Shift+F7** just after typing a word, even after its space or full
stop. A small window lists its letters, the phonetic alphabet (Charlie Alfa
Tango), its syllables, whether it is spelled right with suggestions if not,
and its meanings from the thesaurus on this computer. The second list holds
its synonyms, then its opposites: press **Enter** on one and it replaces your
word, keeping the space or full stop after it. **Escape** changes nothing.
**Define with AI** asks the AI you chose for a short definition; only the word
is sent, and only when you press it.

### Change case and count

**Shift+F3** offers UPPERCASE, lowercase, Title Case and Sentence case for the
selection, and changes it in place. **Ctrl+Alt+Shift+C** says how many words,
characters, lines and paragraphs the selection has, counted as QUILL counts.

### Symbols, emoji and Alt codes

**Ctrl+Shift+F2** opens Symbols and Emoji. Type part of a name, such as check,
arrow, euro or e acute; the list narrows as you type and Down moves into it.
Each row is the symbol and its name. Some emoji are made of several
characters, and the row says so, because your screen reader may read those in
pieces. Enter inserts the symbol where you were typing. With the search box
empty, the list shows your favourites, then the symbols you used last; **Add
or Remove Favourite** keeps one at the top.

**Ctrl+Shift+F3** opens Insert by Alt Code, for a laptop without a number pad.
Type the code and press Enter: 0233 gives é, as holding Alt and typing 0233
would. A leading zero is the Windows code page, no zero the older one (130 is
also é), and a number above 255 is the character's Unicode number (8364 is the
euro sign). **Save as My Own Code** gives any character a code of your own,
and **Add to Favourites** keeps a code first in the list.

### Copy a table

In a table on a web page, in Word or in a program's grid, press **Ctrl+Alt+T**
and choose what to copy: the whole table, the row or column you are in, your
cell, or the column headers. It is copied as plain text with a tab between
values, so it pastes into a spreadsheet as cells.

### Select between two places

Some text is hard to select with the keyboard, such as a long run of a web
page. Put the cursor at the start and press the Inkwell key, then **B**. Move
to the end, by any means, and press the Inkwell key, then **N**: Inkwell says
how many words lie between the marks and selects them where it can. Then the
Inkwell key and **Y** copies them, **P** adds them to the end of what is
already on the clipboard, and **Delete** deletes them.

### Quick Note and notes for programs

**Quick Note** (Ctrl+Alt+N, or the tray menu) opens a small window titled
with the date and time. Type your note and choose OK: it is kept as a text
file in **Quill Notes** in your Documents folder, which QUILL opens like any
other file.

**Notes for Programs** (Ctrl+Alt+Shift+N) keeps a note of your own for each
program: its keys, how you set it up, what a trainee should know. Pick the
program, write the note, choose OK. In that program, the Inkwell key and **F**
shows its note in a window you can read line by line.

### AI on the selection, and saved prompts

Select text and press **Ctrl+Shift+W** (AI, Rewrite the Selection), or the
Inkwell key and **I**. Choose what the AI should do: fix the grammar, make it
formal, friendly, simpler, shorter, longer, clearer, more polite or more
confident, summarise it, list its key points, turn it into a list, draft a
reply, explain it, suggest a title, translate it, continue it, run one of your
saved prompts, or type your own instruction. The answer opens in a window,
and nothing in your program changes until you choose:

- **Replace the Selection** puts the answer in place of your text.
- **Review Each Change** lists every change word by word, each marked Accepted
  or Rejected. Space switches the highlighted one; **Apply** puts back your text
  with only the accepted changes.
- **Copy** copies the answer.

**Manage Saved Prompts** (Ctrl+Alt+Shift+Y) keeps your own instructions by
name; **Run a Saved Prompt** (Ctrl+Shift+Y, or the Inkwell key and **R**) runs
one on the selection. The AI is the one you chose in Choose Your AI, and none
of this runs in Safe Mode.

### Open this guide

**Help > User Guide** (Shift+F1) opens this guide in your browser. If you
installed Inkwell without its documentation, the same page opens from the
website, and Inkwell says so.

### Ask Inkwell how to

**Help, Ask Inkwell How To** (Ctrl+F1, or the Inkwell key and **A**) answers a
question in your own words, such as "how do I turn off a group", from this
user guide on your computer: the answer is the guide's own words, under the
name of its section. **Ask the AI from the Guide** sends your question and the
guide's best sections to the AI you chose, which answers from those only.

### Copy what Inkwell said

**Help, Copy Last Announcement** (Ctrl+F9, or the Inkwell key and **V**) copies
the last thing Inkwell said, such as an expansion or a count, to the
clipboard. Inkwell cannot hear what your screen reader says for other
programs; for that, NVDA's Speech History add-on and the speech history in
JAWS keep the reader's own recent speech.

## 22. The Inkwell key

The Inkwell key is one key of your choosing, after which a single letter runs
an Inkwell command in whatever program you are in. It saves you remembering a
chord for each command, and it never takes a chord from another program.

There is none until you choose one. Open **Preferences** (Ctrl+,), go to the
**Keys** page, and choose **Change Inkwell Key**. Type the key, or press
Record Key and press it. It can be any key or combination except a plain
letter, digit or typing key: F12, the grave accent (the key left of 1), or
Ctrl+Alt+Shift+K. If you choose the grave accent while a screen reader is
running that an add-on suite using that same key may be part of, Inkwell
warns you first, because whichever program takes the key first wins it.

Press the Inkwell key and Inkwell says "Inkwell". Then press a letter within
three seconds. If you press nothing, a short falling tone says it gave up (or
Inkwell says "Inkwell key cancelled" when its sounds are off). **Escape**
cancels. **F1** or **H** lists the letters. Pressing the Inkwell key twice
types the key itself, so the grave accent still types a grave accent.

The letters, until you change them:

| After the Inkwell key | Does |
| --- | --- |
| H or F1 | Say these letters |
| L | Clipboard History |
| T | Make the clipboard plain text |
| X | Speak the clipboard |
| Z | Clear the clipboard |
| S | Spell check the selection |
| D | Spell and define the word |
| E | Symbols and emoji |
| C | Insert by Alt code |
| U | Change case of the selection |
| W | Count the selection |
| B | Mark the start of a selection |
| N | Mark the end of a selection |
| Y | Copy the marked text |
| P | Append the marked text to the clipboard |
| Delete | Delete the marked text |
| G | Copy a table |
| I | AI on the selection |
| R | Run a saved prompt |
| Q | Quick Note |
| F | The note for this program |
| A | Ask Inkwell how to |
| V | Copy the last announcement |
| 1 | Paste clip slot 1 |
| F2 to F12 | Paste clip slots 2 to 12 |

To give a command another key, choose **Change the Letters After the Inkwell
Key** on the Keys page, pick the command, and type a letter, a digit, F2 to
F12 or Delete. A key another command already has is refused with whose it is.
The letters are held only for the moment after you press the Inkwell key, so
they never stop you typing those letters anywhere.

## Finding a setting or a command

Quill Inkwell's settings are in Preferences (Ctrl+,), which has its own **Find a
setting** box. To find a command, **Help > Find a Setting or Command**
(**Ctrl+Shift+P**) searches every menu at once.

1. Press **Ctrl+Shift+P**.
2. Type part of what you are looking for, such as "announce". The list
   below narrows as you type, and each row says which menu the command is in.
   An option also says whether it is on or off.
3. Press **Down** to move into the list, and **Enter** on the one you want.
   Each row says its key after its name, such as "Count the Selection,
   Ctrl+Alt+Shift+C", so finding a command once teaches you its key.

Enter does exactly what choosing that row from its menu would do. For an
option, it switches it and tells you whether it is now on or off. Escape
closes the window without doing anything.

## Updates and release channels

**Help > Check for Updates...** (**Ctrl+Alt+U**) checks only Quill Inkwell's
signed feed, verifies the selected download, and offers the installed or
portable flavor this copy uses.

**Help > Release Channel...** chooses Stable, Beta or Dev. Opening it changes
nothing. Moving to Beta or Dev explains the risk and saves a copy of the small
Inkwell settings file first. Different QuillVille products may use different
channels on one computer; Inkwell itself has one active channel at a time.

## What's New

**Help > What's New** (**Ctrl+Shift+F1**) opens what is new in the version
you have, in your browser. If your copy has no page for its version, it asks whether to open the full
changelog instead: Yes, the default, opens it, and No closes the question.

**Help > Changelog** (**Alt+Shift+F12**) opens Inkwell's changelog: every
change in every version, grouped by subject. Every QuillVille app has the
same two doors on the same keys.

## Licences and notices

Quill Inkwell is free and released under the MIT License. It also includes software,
data and sounds from other projects, each under its own licence.

To read them, open the Help menu, choose About Quill Inkwell, and then choose the
Licences and Notices button. The list opens as a plain text file, with one
heading for each component: what it is, its licence, who holds the copyright
and what the licence asks of us. The full licence texts are at the end.

The same file, THIRD-PARTY-NOTICES.txt, and Quill Inkwell's own licence, LICENSE.txt,
are also in the folder where Quill Inkwell is installed or unpacked, so you can open
them without starting the app.

If QuillVille is not on this computer, About tells you about it in one line,
with a Get QuillVille button. The button opens the QuillVille download page in
your browser. QuillVille is free, and you do not need it: Quill Inkwell works
the same without it. Once QuillVille is installed, the line and the button go
away.

## Moving to a new computer

On the old computer, choose **File > Back Up Family Settings...**
(Ctrl+Shift+F10). Choose a folder and a name, and save. The file is one
ordinary zip with the settings of every QUILL app on the computer: Quill
Inkwell's settings, your abbreviations library, which Inkwell shares with QUILL,
and the settings of the other QUILL apps you use. Copy it to the new computer by
memory stick, email or a cloud folder.

On the new computer, install Quill Inkwell, choose **File > Restore Family
Settings...** (Ctrl+Shift+F11) and pick the file. If another QUILL app is
open, Inkwell names it and asks you to close it first, and nothing is changed.
Otherwise it says which apps' settings the backup has and asks whether to
restore them; No is the default. Even after Yes nothing is written yet: close
Quill Inkwell, and the settings are put back the next time a QUILL app starts
while no other QUILL app is open. That app tells you what it restored.

The same two commands, and the same file, are in every other QUILL app and in
QuillVille's Tools menu, so a backup made in any of them restores in Inkwell,
and one made in Inkwell restores in any of them. Import and export (section 13)
is still the way to move only your abbreviations, or to share them with
somebody else.

Caches, logs, recordings and downloads stay behind. So do passwords, keys and
sign-ins: Windows protects them for the old computer only, so you sign in again
on the new one. The whole story, with where each app keeps its data, is on the
website: [Moving to a new computer](https://www.quillforall.org/moving-to-a-new-computer.html).

## Getting help

Support is run by **Community Access**, and the address is
**support@community-access.org**. A person reads it, and replies come back by
email.

The quickest way there is **Help > Get Help from Support...** (Ctrl+Alt+F2),
which every app in the family answers with the same form: what kind of message
this is, a subject, what happened, and -- if you want an answer -- an email
address to reply to. What you expected and how to reproduce it are optional,
and worth more than anything else when you can give them.

Press Send and your **own mail program opens with the whole message already
written**, addressed to support, with Quill Inkwell's name and version and your Windows
version filled in at the bottom. Nothing is sent until you send it there, so you
can read it over, add anything, or change your mind.

If this machine has no mail program set up -- webmail only, say -- the app puts
the whole message on your clipboard and tells you the address, so nothing you
typed is lost. And writing to **support@community-access.org** yourself always
works just as well: there is no form you have to use. Say which app you were
using and what happened.
