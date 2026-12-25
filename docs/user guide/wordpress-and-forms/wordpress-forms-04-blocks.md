# Chapter 4: Blocks made plain

## What this chapter covers

WordPress keeps most page layout in blocks, and the block editor in a
browser is one of the hardest parts of WordPress to use with a screen reader.
This chapter is the way round it.

You will see how QuillPress shows blocks as plain text you read line by
line, how to write the common ones yourself, and how to check the result on
the site before you publish.

By the end you can read any page's blocks, and add a button, columns or a
fold-away section without opening the block editor.

## What a block is

In the WordPress block editor, a page is a stack of blocks: a paragraph, a
heading, a picture, a button, two columns side by side, an embedded video, a
pattern your designer made. In a browser it is a canvas full of floating
toolbars, and it is one of the hardest parts of WordPress to use with a
screen reader.

In QuillPress a block is just a piece of your document with a name, written
as text. Nothing floats and nothing is dragged.

## How blocks look in a Markdown document

**Ordinary writing stays ordinary.** A paragraph, heading, list, quote,
picture, table, separator or code block is plain Markdown. QuillPress adds and
removes WordPress's hidden block markers itself, when it opens and when it
sends. You never see or type one.

**Other blocks are fences.** A fence is a line starting with three colons.
A button is one line:

```
::: button "Book a session" https://example.org/book
```

Blocks that hold other blocks open and close:

```
::: columns
::: column
Morning sessions run from nine.
::: column
Evening sessions run from six.
::: end columns

::: details "What does it cost?"
The first session is free.
::: end details
```

QuillPress writes fences for buttons, columns, groups, details (the fold-away
kind), embeds, spacers and preformatted text.

**Anything else is an island.** A block QuillPress has no Markdown for, such as a
plugin's contact form or a complicated gallery, shows as one protected line,
for example:

```
::: block jetpack/contact-form island-3
```

The block's real content waits in the background and goes back to your
site exactly as it came. Leave the line where it is, or move it with the
rest of the text, and the block stays whole.

**Nothing is converted on trust.** When QuillPress opens a page, it turns each
block into Markdown and straight back again, and compares the result with
the original. If one byte differs, such as an extra colour or a setting
Markdown cannot say, that block becomes an island instead. So opening a
page and sending it back never changes a block you did not edit.

## How blocks look in an HTML document

An HTML document shows the page exactly as the site keeps it, with
WordPress's block markers as HTML comments, such as
`<!-- wp:paragraph -->`. Leave them where they are, and keep each opening
marker with its closing one when you move text.

## Writing a block yourself

In a Markdown document you add a block by typing its fence line. Put it on a
line of its own, with an empty line before and after it.

- **A button** is one line: three colons, the word `button`, the button's
  text in quotation marks, and its link.
- **Columns** start with `::: columns` and end with `::: end columns`. Each
  column starts with `::: column`.
- **A fold-away section** starts with `::: details` and its summary line in
  quotation marks, and ends with `::: end details`.

The examples earlier in this chapter show each one in full. Copy the shape,
and change the words.

Do not type an island line yourself. It stands for a block that is already
on the site, and a new one would stand for nothing.

## Checking what the site will show

Send the page with **File > Save Draft to Site**. Then choose **WordPress >
Open on Site** (Ctrl+Shift+I) to hear the draft in your browser, the way a
visitor will. A draft opens only for someone signed in to WordPress.

**WordPress > Check Before Publishing...** (Ctrl+Shift+K) reads the page for
the things that make it hard to use. Chapter 7 covers it.

## Patterns, colours and block settings

QuillPress has no window for a block's colours, width or other settings, and
none for inserting a pattern. A block that carries such settings opens as a
protected island line and goes back exactly as it came, so nothing your
designer set is lost. To change those settings, use the block editor on the
site.

The Workbench lists the site's patterns and templates under **Appearance**.
You can read each one there, and copy a synced pattern to another of your
sites. Chapter 8 covers Appearance.

## A walk-through: adding a booking button under a paragraph

1. Open the page in Markdown and move to the end of the paragraph the button
   should follow.
2. Press Enter twice, so there is an empty line.
3. Type `::: button "Book a session" https://example.org/book` and press
   Enter twice.
4. Choose **File > Save Draft to Site**.
5. Choose **WordPress > Open on Site** to hear the button on the page.

## Where to next

- Previous: [Chapter 3: Writing and publishing posts and pages](wordpress-forms-03-writing-and-publishing.html)
- Next: [Chapter 5: Pictures and the Media Library](wordpress-forms-05-pictures-and-media.html)
- [Contents](wordpress-forms-guide.html)
