# Chapter 6: Formatting, headings and the Insert menu

The formatting keys are the ones you know from WordPad. **Ctrl+B** is bold,
**Ctrl+I** is italic, and **Ctrl+Alt+1** to **Ctrl+Alt+6** are headings. To
hear how the text under your cursor looks, press **Ctrl+Shift+D**.

## Formatting

### One key, the right answer for your document

In a Markdown document, bold is two asterisks. In HTML it is a tag. In rich
text it is real bold. So when you press **Ctrl+B**, QUILL Lite writes whatever
bold means in the document in front of you. Headings work the same way.

| In a | **Ctrl+B** writes | **Ctrl+Alt+2** writes |
|---|---|---|
| Markdown document | `**bold**` | `## Heading` |
| HTML document | `<strong>bold</strong>` | `<h2>Heading</h2>` |
| Rich text document | real bold | a 16-point bold paragraph |
| Plain text document | nothing, and says why | nothing, and says why |

Select a word and press **Ctrl+B** to make it bold. Or press **Ctrl+B** with
nothing selected and type the bold words: your cursor is already in the right
place. In Markdown and HTML you should hear what was written, for example
"Bold in Markdown".

In HTML, bold is written as `<strong>` and italic as `<em>`. Screen readers
can treat those as important text, which plain `<b>` and `<i>` do not give
them.

Applying a heading replaces the old one. Press **Ctrl+Alt+2** on a line that
says `### Notes` and you get `## Notes`. If an HTML heading has an `id=`, it
is kept, so links pointing at that heading still work.

### Lists

**Ctrl+Shift+L** works in rich text and in Markdown. It goes round in a
circle, like WordPad's list button: bulleted list, numbered list, no list,
then back to the start. Each stop says its name, so keep pressing until you
hear the one you want.

In rich text, the bullets and numbers are drawn for you and renumber
themselves. In Markdown, QUILL Lite writes `- ` or `1. ` at the start of the
lines you selected, and only those lines.

#### Pressing Enter in a list

In a Markdown document, **Enter** keeps a list going, and QUILL Lite says what
it did:

- **Enter** at the end of an item starts the next one with the next marker: a
  hyphen after a hyphen, `3. ` after `2. `, `3) ` after `2) `, and an unchecked
  `- [ ] ` after a task item. A nested item keeps its indentation. You hear
  "Continued list item".
- **Enter** in the middle of an item splits it. In `1. bread milk`, with the
  cursor before `milk`, you get `1. bread` and `2. milk`.
- A new numbered item renumbers the items under it, so adding an item after the
  first of `1. 2. 3.` gives `1. 2. 3. 4.`, and you hear "Continued list item,
  renumbered 2 items below". If your list jumps (from `2.` to `7.`), your own
  numbering from the jump on is left alone.
- **Enter** on an item with nothing after its marker ends the list. The marker
  goes, the empty line stays, and you hear "Exited list".
- **Ctrl+Z** straight afterwards takes the whole thing back in one step: the new
  line, its marker and any renumbering.

This needs the **Markdown and HTML** area switched on in Customize Features,
like everything else that writes Markdown for you.

**In plain text, only if you ask.** Check **Continue lists in plain text** in
**Tools > Preferences** and the same happens in a `.txt` file or a new untitled
document. It starts off. It never happens in a source code or settings file.
In rich text, **Ctrl+Shift+L** makes real lists and **Enter** continues them.

### Keys that only work in rich text

Underline, alignment and line spacing need a rich text document. In a
Markdown, HTML or plain document, QUILL Lite changes nothing and tells you
once per key:

> Underline has no meaning in a plain text document.

### The formatting keys at a glance

| Key | What it does |
|---|---|
| **Ctrl+B**, **Ctrl+I**, **Ctrl+U** | Bold, italic, underline |
| **Ctrl+Shift+.** / **Ctrl+Shift+,** | Bigger / smaller text |
| **Ctrl+L**, **Ctrl+E**, **Ctrl+R**, **Ctrl+J** | Left, centre, right, justify |
| **Ctrl+Shift+L** | Lists: bulleted, numbered, none, round again |
| **Ctrl+1**, **Ctrl+5**, **Ctrl+2** | Single, one-and-a-half, double spacing |
| **Ctrl+Alt+1** to **Ctrl+Alt+6** | Heading 1 to 6 |
| **Ctrl+Alt+0** | Back to ordinary text (removes the heading) |
| **Ctrl+Shift+N** | Normal Text: take *all* formatting off |
| **Ctrl+Shift+D** | Describe the formatting where the cursor is |

The heading keys are also in **Format > Headings**. The number in the menu is
the number you press.

#### How big each heading is

In rich text, a heading is bold text at its own size: 20, 16, 14, 12, 11.5
and 10.5 point for levels 1 to 6. Ordinary text is 11 point.

#### Taking it all off: Normal Text

**Ctrl+Shift+N** is Normal Text, the quick way back to ordinary text. One
press:

- takes off bold, italic, underline and strikethrough,
- puts the size back to ordinary body text,
- clears the colour and the highlight,
- sets the paragraph back to left aligned and single spaced,
- and takes it out of any list.

One **Ctrl+Z** puts it all back if you change your mind. The typeface stays
as it is. To change that, use **Format > Font for Selection...**
(**Ctrl+Shift+F**).

In a Markdown or HTML document, **Ctrl+Shift+N** takes the heading marks off
the line instead.

#### Asking what is here

**Ctrl+Shift+D** tells you how the text at your cursor looks, for example
"Arial, 16 point, heading 2, bold".

### Moving between headings

| Key | What it does |
|---|---|
| **Ctrl+Alt+H** / **Ctrl+Alt+Shift+H** | Next / previous heading |
| **Ctrl+Alt+L** | The list of every heading |

These work in every kind of document. In rich text they find the heading
sizes listed above. In Markdown they find lines that start with `#`. In HTML
they find `<h1>` to `<h6>`. A `#` inside a fenced code block is not treated
as a heading.

### Skimming a long document with folding

These keys move you through a long Markdown document a section at a time.

| Key | What it does |
|---|---|
| **Ctrl+Shift+F9** | **Fold or Unfold Section** (the one you are in) |
| **Ctrl+Alt+Shift+Down** | **Next Section** |
| **Ctrl+Alt+Shift+Up** | **Previous Section** |
| **Ctrl+Shift+F10** | **Unfold Everything** |

Try it like this:

1. Open a long Markdown document.
2. Press **Ctrl+Alt+Shift+Down** to move from section to section.
3. Each time, you hear the heading, whether it is folded, and how many lines
   are under it, for example "Installing, expanded, 34 lines".

Folding never hides your text. A folded section reads exactly the same when
you arrow through it, and Find still finds things inside it. Use it to mark
the parts you have dealt with.

### Hearing that you are on a heading

When you arrow onto a heading, QUILL Lite says the level, for example
**"Heading 2"**.

You hear just the level, once, when you arrive. Your screen reader reads the
words. It works in rich text, Markdown and HTML.

#### Turning heading announcements off

Press **Ctrl+Alt+F3** (**View > Announce Headings**) to turn the heading cue
off, and again to turn it back on. You should hear "Headings will not be
announced", or "Headings announced on arrival".

#### When a # is not a heading

In a `.md` or `.txt` file, or a new document you have not named yet, a line
starting with `#` is a heading. In a `.py`, `.sh`, `.ini`, `.yml` or `.conf`
file, a `#` starts a comment, so QUILL Lite says nothing and lists nothing.
In an HTML document, headings are `<h1>` to `<h6>`, and those are the ones
QUILL Lite reads and writes.

### Hearing that you are in a list

When you arrow into a list, QUILL Lite says something like **"Bulleted list,
5 items"**. Go a level deeper and you hear **"Level 2, 3 items"**. Arrow out
and you hear **"Out of list"**.

It works in Markdown and in HTML, for all three kinds of list:

| | Markdown | HTML |
|---|---|---|
| **Bulleted list** | `-`, `*`, `+` | `<ul>` |
| **Numbered list** | `1.`, `1)` | `<ol>` |
| **Definition list** | a line, then `: the definition` under it | `<dl>` |

In a definition list you also hear **"Term"** and **"Definition"** as you move
between them, so you always know which part you are in.

Items are counted at your own level, inside your own list. Say a list has
three items and the second one has four sub-items. You hear "3 items" at
level one and "4 items" at level two, never "7". Two sub-lists under two
different bullets count as two separate lists.

#### What it never says

- **Nothing as you move down a list.** Your screen reader is already reading
  each item.
- **Nothing about `- - -` or `***`.** Those are dividing lines, not lists.
- **Nothing inside a fenced code block.** A `- ` in a code sample is part of
  the sample.
- **Nothing in a plain text document.**

#### Turning list announcements off

Press **Ctrl+Alt+F5** (**View > Announce Lists**). You should hear "Lists will
not be announced", or "Lists announced as you enter them".

#### Which item you are on

The List cell on the status bar (**F6**) tells you, for example "Bulleted
list, 4 of 9, level 2". Press **Enter** on that cell to turn the spoken list
cue off and on.

### All of them at once: the Heading Organizer

**Alt+Shift+O** opens **Heading Organizer...**: every heading in your
document in one list. It is the easiest way to hear and change the shape of a
document.

1. Arrow through the list. Each row says its level and its text, for example
   "Heading 2: Installing".
2. Press **Alt+D** (**Demote**) to make the heading one level deeper, or
   **Alt+P** (**Promote**) to make it one level shallower.
3. Press **Alt+U** (**Move Up**) or **Alt+W** (**Move Down**) to move a
   heading, together with everything under it, past its neighbour.
4. Press **Alt+R** (**Rename...**) to change a heading's words.
5. Press **Alt+V** (**Validate**) to check that no heading level is skipped.
6. Choose **Apply** when you are happy.

Beside the list there is a preview of the section under the heading you are
on, which helps when two headings have similar names.

Nothing changes in your document until you press **Apply**. Everything you
did counts as one change, so one **Ctrl+Z** puts it all back.

The Heading Organizer works in Markdown, HTML and rich text documents. In rich
text it moves each heading with its formatting, so bold and sizes come along.

### Rearranging headings one at a time (Format > Structure)

| Key | What it does |
|---|---|
| **Alt+Shift+Left** | Promote heading: one level shallower |
| **Alt+Shift+Right** | Demote heading: one level deeper |
| **Alt+Shift+Up** | Move this whole section up, past whatever is above it |
| **Alt+Shift+Down** | Move this whole section down, past whatever is below it |
| **Alt+Shift+F5** | Select this section, subsections and all |
| **Ctrl+Alt+Shift+F5** | Move Section To...: pick a destination instead of a direction |

A "section" is the heading you are in plus everything under it, down to the
next heading at the same level or higher. So moving a Heading 2 brings its
Heading 3s along with it.

#### Where a moved section lands

If there is no heading at the same level next to yours, the section trades
places with whatever is next to it. The first section inside a parent moves up
above the parent's own heading.

A moved section keeps its level. Press the other key and you are back exactly
where you started. To change a level, use **Alt+Shift+Left** and
**Alt+Shift+Right**. You can move a section and then promote it.

You hear where the section ended up, for example *"Section moved below Soup.
Now 2 of 3 at this level."*

Sometimes a section has nowhere to go. In a document where every heading sits
inside the one before it, everything below you is inside your own section.
QUILL Lite tells you so and suggests what to do: *"Bottom of Heading 1.
Everything below is inside this section. Alt+Shift+Left promotes Heading 3 to
make it a sibling."*

#### Select Section (Alt+Shift+F5)

**Alt+Shift+F5** selects the section you are in, with every subsection,
stopping just before the blank line that separates it from the next one.
Then press **Ctrl+X** and **Ctrl+V** to put it anywhere you like: elsewhere
in this document, in another document, or in another program.

You hear how much you selected, for example *"Selected Bread and 1 section
under it, 7 lines"*, or *"Selected Bread, 4 lines"* when nothing is nested
inside.

#### Move Section To... (Ctrl+Alt+Shift+F5)

To move a section a long way, press **Ctrl+Alt+Shift+F5** and say where it
should go. It asks two questions, each answered from a list.

1. **Which heading?** Every heading in the document, in order, one per row,
   for example `3 of 7, level 2 - Bread`. The position comes first, so two
   sections both called "Notes" are easy to tell apart. Type to narrow the
   list; the order stays the same as you type. You start in the search box,
   and **Enter** there takes you into the results.
2. **Before it, after it, or inside it?** Pick one of three rows. Note that
   **After it** puts your section below that heading *and everything under
   it*.

The whole move is one change, so one **Ctrl+Z** undoes it. You hear where the
section landed: *"Moved Salad before Bread. Now 1 of 3 at this level."*

**Inside it** is the only choice that changes levels. Your section becomes
the last one under the heading you picked, and it and everything under it go
one level deeper. You hear the new level: *"Moved Bread inside Soup, now
Heading 3. Now 1 of 2 at this level."*

There are two things it will not do, and it tells you why:

- **A section cannot move inside itself.** If you pick a heading that sits
  under the one you are moving, you hear *"Sourdough is inside Bread, so Bread
  cannot move into it. Promote Sourdough first if you want them side by
  side."*
- **Nothing goes deeper than Heading 6**, because Markdown has no deeper
  level. It tells you so and offers **After it** instead.

Press **Escape** at either question to change nothing.

#### Good to know about all six keys

- **Promoting a Heading 1 leaves it a Heading 1.** It never turns into
  ordinary text.
- **Moving and selecting sections need a Markdown or HTML document**, where
  the heading is written in the text. In rich text a heading is a font size,
  so there is nothing to move, and QUILL Lite tells you so. Promoting and
  demoting work in both.

### Checking off tasks

A task list is a list whose items start with a box: `- [ ]` for something to do
and `- [x]` for something done. **Ctrl+Alt+I** (**Markdown Tag...**) can
insert one.

Put the cursor on a task and press **Ctrl+Alt+Enter** (**Format > Toggle Task
Done**) to check it. Press it again to uncheck it. You hear what changed and how
many tasks in that list are done, for example "Checked: Write the tests. 3 of 7
tasks complete." Select several tasks first to check them all at once.
**Ctrl+Z** takes it back. On a line that is not a task, QUILL Lite says so and
changes nothing.

## Links

To add a link, press **Ctrl+K**. A box opens asking for the address and the
words to show.

- If you select some words first, they are already filled in for you.
- If you leave the words empty, the address itself is shown as the link.

QUILL Lite writes the link the right way for your document: `[text](address)`
in Markdown, and `<a href="address">text</a>` in HTML. In a rich text document,
the link becomes a real link in the text, with no brackets to see.

## The Insert menu

The Insert menu is for anything you put into your document other than typing.

| Key | What it does |
|---|---|
| **F5** | Today's date and the time |
| **Ctrl+Shift+F2** | Special Character: 357 of them, in 15 groups, searchable by name or code point |
| **Alt+.** | Emoji: search or browse, with a description of each one |
| **Shift+Enter** | A line break that does not start a new paragraph |
| **Ctrl+Enter** | Page Break: the rest starts on a new page (Word, Rich Text and Markdown documents) |
| **Ctrl+Alt+T** | Table: the columns and rows you ask for, a real table in rich text (see "Making a table") |
| **Ctrl+Alt+I** | Markdown Tag: everything Markdown can write (Markdown documents only) |
| **Ctrl+Alt+O** | HTML Tag: 111 tags and 20 whole form fields, searchable by what they do |

### Emoji (Alt+.)

Press **Alt+.** to open the emoji picker. You can search by name, by keyword,
by what it looks like, or by a typed smiley: `:)` finds the smiling face and
`<3` finds the heart. Or you can browse by category, starting with
**Favourites** and **Recent**.

Each emoji has a written description, in a pane beside the list, so you know
exactly what you are about to send. When you insert one, you should hear its
name.

Emoji work in every kind of document, rich text included.

### The two tag pickers

There are two tag pickers, one for Markdown and one for HTML.

Markdown Tag appears only in Markdown documents. In a plain or rich text
document it is not on the Insert menu at all, and if you press **Ctrl+Alt+I**
there, QUILL Lite just says "Markdown tags are for Markdown documents."

HTML Tag stays on the menu in every document, but it is greyed out unless the
document is HTML, and your screen reader tells you so when you arrive on it. If
you press **Ctrl+Alt+O** anyway, QUILL Lite tells you what kind of document you
are in and that **Ctrl+Alt+F6** is how to change it.

In both pickers, if you have text selected, the tags go around it. If you do
not, the cursor lands between the opening and closing tags, ready for you to
type.

#### Markdown Tag (Ctrl+Alt+I)

This offers bold, italic, inline code, a fenced code block, the six heading
levels, bullet, numbered and task lists, blockquote, link, image, table and
footnote. Type a few letters to narrow the list. If you choose Link or Image,
it asks you for the address next. An image then asks for its alt text: a short
sentence saying what the picture shows and why it is there. Anything you had
selected is already in the box. Leave it empty only for a decorative image; QUILL
Lite then tells you that **Tools > AI > Propose Alt Text** can draft it.

#### HTML Tag (Ctrl+Alt+O)

This offers 111 tags and 20 whole form fields. You can search by what a tag
does as well as by its name. Type "dropdown" and you find both a finished,
labelled dropdown and the bare `select` tag. Type "glossary" and you find
`<dl>`. Type "acronym" and you find `<abbr>`. Type "subtitles" and you find
`<track>`.

When you choose a bare tag, QUILL Lite asks if you want to add attributes, for
example `class=note; id=summary; aria-label=Summary`. If you do not need any,
just press **Enter** on the empty box to skip it.

#### Whole form fields, wired up

The first rows in the HTML picker are not single tags. They are finished form
controls. Choose **Form field: dropdown** and you get the label, a `for` that
matches the field's `id`, the `<select>`, and three `<option>`s, all at once.

| Choose | You get |
|---|---|
| **text**, **email**, **password**, **telephone**, **web address**, **number**, **date**, **search**, **file upload** | a labelled input of that type, with `autocomplete` where the browser can help |
| **long answer (textarea)** | a labelled, five-row text area |
| **dropdown (select)** | label, select, and an empty first option, so nobody can send an answer they did not choose |
| **dropdown with groups** | the same, with two `<optgroup>`s |
| **checkbox** | the box first, then its label, so the label can be pressed too |
| **checkbox group** | a `<fieldset>`, a `<legend>`, and boxes sharing one `name` |
| **radio group** | the same, with three radio buttons, one shared `name`, and exactly one chosen to start with |
| **autocomplete (input + datalist)** | an input joined to its own list of suggestions |
| **required, with hint and error** | a hint and an empty error, both named by `aria-describedby`, plus `aria-invalid` and `role="alert"` |
| **submit button** | a `<button type="submit">` with real text, not an `<input value="">` |
| **whole form** | a contact form: fieldset, legend, three labelled fields, and a submit button |
| **grouped fields (fieldset)** | an empty fieldset with a legend, for grouping fields you already have |

Two things make this even easier:

- **Select a word first and it becomes the label.** The `id` is made from the
  same word, so the two match. Select "Postcode", choose **Form field: text**,
  and you get a Postcode field with `id="postcode"` and `for="postcode"`.
- **It never repeats an `id`.** QUILL Lite checks your document first. If you
  insert a second email field, its `id` is `email-2`, so the two fields never
  get mixed up.

### Typing things there is no key for

**Insert > Special Character...** (**Ctrl+Shift+F2**) opens a picker with 357
characters that your keyboard has no key for. There are two ways to find one.

Pause after typing to hear how many characters match or that nothing
matched. Clear the search to hear the size of the selected group. Press Enter
to move to the results when there is a match.

#### Search for it

The window opens in the search box. Type part of a name, such as `dash`,
`euro`, `acute`, `arrow` or `apostrophe`. Everyday words work too, even when
they are not the official name: `gbp`, `sterling`, `copyright`, `eszett`,
`micro`. Press **Enter** to move into the results.

You can also type a code point. `2014`, `U+2014` or `d8212` all bring up the
em dash first. This works for any character at all, even one that is not in
the 357.

#### Browse a group

Clear the search box and you can browse fifteen groups: Whitespace, Dashes and
hyphens, Quotes, Invisible and control, Typography, Legal and reference marks,
Currency, Maths and units, Fractions, Superscripts and ordinals, Arrows,
Accented letters (small and capital, listed separately), Greek letters, and
Punctuation from other languages.

#### Choosing and inserting

The results list has three columns: the character, its name and its code
point. As you arrow, the **Description** pane below shows the same detail
**Character Details...** gives for a character already in your document. The
code point is handy when two names sound alike: "Thin space" is U+2009 and
"Hair space" is U+200A.

Press **Enter** to insert the character you are on. You should hear what went
in, for example "Inserted, U+2014 Em dash".

### Starting a new page

**Insert > Page Break** (**Ctrl+Enter**, the same key as in Word) starts a
new page at the cursor. In a Word or Rich Text document it is a real page
break, the same one Word makes, and it is still there when you save the
file and open it again. In a Markdown document QUILL Lite puts the line
`::: pagebreak` on its own line, and the break takes effect when you export
to a format that has pages, such as Word or PDF. A plain text document has
no pages, and QUILL Lite tells you so.

### Ending a line without starting a paragraph

**Insert > Line Break** (**Shift+Enter**, the same key as in Word) ends the
line you are on and starts a new one, without starting a new paragraph.

Use it for an address, a poem, or a few short lines that belong together.

In Markdown, QUILL Lite puts a backslash at the end of the line, which is how
Markdown marks a line break, and tells you so.

## What you learned, and where to go next

The formatting keys write the right thing for each kind of document.
**Ctrl+Shift+D** tells you what formatting you are in, **Ctrl+Shift+N** takes
it all off, and **Alt+Shift+O** shows every heading in one list. **Ctrl+K**
adds a link, and **Alt+I** opens the Insert menu for everything else.

For practice, Help > Tutorials (**Ctrl+Alt+F1**) has *Skimming something long*
and *Four kinds of document, and how to say which*.

Next, Chapter 7, Checking your writing.

---

- Previous: [Chapter 5: Selecting, copying and changing text](lite-guide-05-selecting-copying-and-changing-text.html)
- Next: [Chapter 7: Checking your writing](lite-guide-07-checking-your-writing.html)
- [Contents](../userguide.html)
