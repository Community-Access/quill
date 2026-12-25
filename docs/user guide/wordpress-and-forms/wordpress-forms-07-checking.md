# Chapter 7: Checking before you publish

## What this chapter covers

You want every visitor to be able to use your site, and the problems that
stop them are easy to miss by ear. QuillPress finds them for you, before visitors
do.

This chapter covers the quick check that runs every time you publish, what
the Workbench finds across all your sites, changing words on every page at
once and putting them back, and reading level.

None of these checks needs AI, and none of them ever stops you publishing. By
the end you will know what to fix, and you will have fixed it.

## Check Before Publishing

**WordPress > Check Before Publishing...** (Ctrl+Shift+K) checks the page in
front of you, on this computer, in a moment. It is the same check Publish or
Update runs for you before it asks, unless you have unchecked **WordPress >
Check Automatically Before Publishing**.

You hear a summary first: "Ready to publish: no problems found", or, for
example, "3 things to look at: 2 problems, 1 to check". A **problem** is
something that gets in a visitor's way. A thing **to check** may be fine, and
needs your judgement.

Then the list opens, one finding a line, each with its reason. Press Enter
or **Go to It** on a finding to put the caret on the line it is about.

### What it looks for

Pictures:

- a picture with no alternative text;
- a picture with empty alternative text that is not marked decorative;
- alternative text that is a file name, such as `IMG_2041.jpg`;
- alternative text that starts by saying it is an image (to check);
- a linked picture with no alternative text, so the link has no name;
- a GIF, which may move (to check);
- a video that plays by itself when the page opens.

Links:

- a link with no text;
- a link whose text is its web address, which a screen reader spells out;
- vague link text such as "click here" or "read more";
- a link that opens a new tab without saying so (to check);
- an emoji or symbol in a link, which a screen reader reads out by name (to
  check).

Headings and structure:

- a Heading 1 in the body, when the theme already shows the title as one;
- a heading that skips a level, such as Heading 2 to Heading 4;
- an emoji or symbol in a heading (to check);
- a table with no header row, so its cells cannot be read with their
  headings;
- a table with no caption (to check);
- words that rely on colour alone, such as "the items in red" (to check).

The page itself:

- a page with no title;
- a block fence QuillPress could not understand, named with its line;
- a page going to a site that is not your default (to check), so you never
  publish to the wrong one by accident.

### A walk-through: clearing a page's findings

1. Open the page and choose **WordPress > Check Before Publishing...**. You
   hear how many things there are to look at.
2. Arrow to the first finding and press Enter. The caret is on the line.
3. Fix it, such as by writing a picture's alternative text, or changing "click here" to the name of the page.
4. Run the check again. One fewer each time, until you hear "Ready to
   publish: no problems found".

## Checking in the Workbench

The Workbench looks across every site at once, so you can see the whole job
before you start.

- **Needs My Attention > Accessibility** lists every picture with no
  alternative text, on every site. Each row names its site. Alt+Enter opens
  the picture's alternative text and caption, to fill in there and then.
- **Needs My Attention > Broken Links** asks each site to check up to 40 links
  from its first published posts and pages. A row names the page and the
  address that did not answer. The list says when it checked only a sample.
- **Content Audit**, in each site's branch, finds content that is orphaned,
  stale or duplicated, and measures each page's reading level and headings.
  **Show Where It Is Used** says what links to an item before you tidy it
  away.
- **Media > Housekeeping** finds files that are unused, uploaded twice, very
  large, or missing captions or transcripts (Chapter 5).
- On a published post or page in any list, **Visual Review...** on the
  context menu tells you what a sighted visitor sees (Chapter 5).

## Site-wide Find and Replace

**WordPress > Site-wide Find and Replace...** (Ctrl+Shift+H) changes words
across every page and post, such as a phone number that changed or a person
who has left.

1. Type what to find and what to replace it with.
2. QuillPress says how many matches there are, and lists every match in its
   sentence. Check the ones to include.
3. One confirmation names the site and the number of pages.

Block settings are left alone unless you choose **Include Block Settings**.
QuillPress keeps a copy of each page as it was, on your computer, before it
changes anything.

### Undo Site Fix

**WordPress > Undo Site Fix...** (Ctrl+Alt+Shift+F) lists the site-wide
changes you have made, and puts the pages back. A page someone has changed
since is left alone, and QuillPress tells you which, so nobody's later work
is lost.

## Reading level

**WordPress > Properties...** shows the page's reading level, such as
"about 9th grade, 14 words per sentence". It is worked out on this computer,
and nothing is sent. Long sentences are the commonest reason a page reads
as harder than it needs to.

## Where to next

- Previous: [Chapter 6: Comments, categories, tags, people and menus](wordpress-forms-06-comments-people-and-menus.html)
- Next: [Chapter 8: Running your site](wordpress-forms-08-running-your-site.html)
- [Contents](wordpress-forms-guide.html)
