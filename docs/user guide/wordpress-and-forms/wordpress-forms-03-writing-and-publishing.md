# Chapter 3: Writing and publishing posts and pages

## What this chapter covers

This is the everyday work, and the reason most people connect a site at
all. You will start a post or a page, open one that is already on your site,
save it on your computer, send it as a draft, publish it, and schedule it for
later.

You will also see what QuillPress does when someone else changed the page while
you were working, what happens when the connection drops, and how to get an
earlier version back. Then you will look after your posts and pages as a
list, in the Workbench. The chapter ends with Send and Copy, which move
writing between documents and sites.

By the end you can take a page from an empty document to published, and find
it again later.

## Posts and pages

WordPress has two kinds of writing, and QuillPress keeps them apart the way
WordPress does:

- **A post** is dated. It goes in your blog or news list, newest first, and
  can have categories and tags. A weekly news item is a post.
- **A page** stays put. It is not dated and has no categories. About,
  Contact and Opening Hours are pages. Pages can sit under other pages, which
  is how a site builds its structure.

Many sites have their own kinds as well, such as events or recipes, added by
a plugin or the theme. QuillPress's Open window lists those beside Posts and
Pages.

## Writing something new

1. Choose **File > New Post...** (Ctrl+N) or **File > New Page...**. The
   window opens on **Site**, with your default site chosen.
2. Tab to **Title** and type it. The title is what visitors see at the top
   of the page and in lists.
3. Tab to **Slug**. It has filled itself in from the title as you typed: the
   slug is the last part of the page's web address, so "Spring Workshop"
   becomes `spring-workshop`. Leave it alone to keep it, or type your own.
4. Choose **Markdown** or **HTML** under **Write in**.
5. For a post, check the **Categories** and **Tags** it belongs to. Space
   checks or unchecks each one.
6. Press **Create**.

You hear "New post for" your site's name, and that nothing is sent until you
choose Save Draft to Site or Publish. The new document opens, empty, ready
for your first paragraph.

**Markdown or HTML?** Markdown is the easier one to write by ear. Two number
signs and a space start a heading, a dash and a space start a bullet, and
QuillPress turns it into what WordPress needs when you send it. HTML gives you
exact control, and is right if you already think in tags. You cannot switch
a document between the two later. A document that started as Markdown is
always read as Markdown, so nothing on your page is ever reinterpreted.
QuillPress remembers your last choice for next time.

**Do not repeat the title as a heading.** Your theme already shows the title
at the top of the page as its main heading. Start straight in with your
first paragraph, and use Heading 2 for the sections inside. Check Before
Publishing points it out if you forget.

**Everything else is in Properties.** The excerpt, the featured image,
whether comments are open and the rest are not asked up front. They are in
**WordPress > Properties...**, described later in this chapter.

## Opening what is already there

**File > Open Page or Post...** (Ctrl+O) asks which site if you have more
than one. Choose a **Type**: Posts, Pages, or any kind your site adds, such
as Events. Choose a **Status** if you want only drafts, say, or only the
Trash. Each row says the title, its status and when it last changed, for
example "Opening Hours, published, yesterday".

- **Find** searches the site's titles and content. Type a few words and
  press Enter.
- **Previous** and **Next** move through a long set of results.
- **Enter** opens the row you are on.
- **Delete** moves the row you are on to the Trash, after asking.

When you open a page, QuillPress asks how you want to see it:

- **HTML** shows it exactly as the site has it, block markers and all.
- **Markdown** is easier to read and edit. Ordinary paragraphs, headings,
  lists and pictures become plain Markdown, other blocks become short `:::`
  lines, and anything Markdown cannot show, such as a plugin's contact form,
  sits on one short protected line. Chapter 4 explains these.

Either way, nothing on the site changes by being opened. A block you did not
touch goes back exactly as it came, byte for byte.

You hear "Opened Opening Hours from Community Radio." If you already had a
working copy of that page on this computer, QuillPress opens your copy rather
than a second one.

**An unsaved version.** If the page has an autosave newer than the copy on
the site, from a browser or from QuillPress, QuillPress asks first: "There is an
unsaved version from yesterday, 4:12 PM. Open that instead?" Choose which
one you want.

### Opening a page from its web address

**WordPress > Open by Web Address...** (Ctrl+Shift+O) is the quickest route when
someone sends you a link to the page that needs fixing.

1. Copy the page's address, from an email or from your browser's address
   bar.
2. Choose Open by Web Address. QuillPress has already picked the address up from
   the clipboard.
3. Press Enter.

QuillPress works out which of your sites the address belongs to, even if it is
not your default. It understands an ordinary address such as
`https://example.org/opening-hours/`, and the short forms WordPress uses,
such as `?p=42` and `?page_id=7`. If the page is already open, QuillPress takes
you to it instead of opening a second copy.

### Your local drafts

**WordPress > Open Local Draft...** (Ctrl+Shift+D) lists everything you have written
for any of your sites that is saved on this computer, with the site each one
belongs to. It is where a new post you started yesterday is waiting, and
where QUILL Cast, QUILL Studio and Quill Converter leave the drafts they make
for you (Chapter 5).

**Waiting sends.** A draft or a publication that could not reach its site
waits in the **Waiting sends** list under the editor, and the status bar
counts them. Each row names the draft, the site and whether it is a draft or
a publish. The list is hidden when nothing is waiting.

## The three ways to save

There are three kinds of save, and each does one thing:

| Command | What happens |
|---|---|
| Save Local As... (Ctrl+S) | Saves on this computer. Nothing is sent. |
| Save Draft to Site | Sends an unpublished draft. Visitors cannot see it. |
| Publish or Update... | Publishes it, or updates the published page, after you confirm. |

All three are in the **File** menu. Closing a WordPress document never
publishes it, and never sends anything.

### Save Draft to Site

Save Draft to Site puts your writing on the site where only you and the
site's editors can see it. It is the safe way to try it in the site's own
preview before anybody else reads it. You hear "Draft saved to Community
Radio. It is not public."

If you put pictures in from your computer, they are uploaded now, and their
addresses are swapped into your page.

**On a page that is already published,** QuillPress asks first: "This post is
published. Save as a draft and take it off the site, or update the published
post?" **Update the published post** is first, and keeps it on the site with
your changes. **Save as a draft and take it off the site** unpublishes it, so
only people who can edit the site see it.

### Publish or Update

1. Choose **File > Publish or Update...**.
2. QuillPress runs Check Before Publishing on the page, then asks. The
   question names the title and the site, such as "Publish on Community
   Radio: Spring Workshop", and says what the check found: "Ready to publish:
   no problems found", or, for example, "2 things to look at: 1 problem, 1 to
   check".
3. Read the findings if there are any. None of them stop you. Choose
   **Publish**, or, when there are findings, **Fix** to go to the first one
   or **Publish Anyway** to carry on. Escape or Cancel sends nothing.

You hear "Published on Community Radio. The address is on the clipboard."
The page's web address is ready to paste into an email. **WordPress > Copy
Link After Publishing** (Ctrl+Alt+Shift+Y) turns that copying off or on, and
**WordPress > Check Automatically Before Publishing** (Ctrl+Alt+Shift+K) does
the same for the check. Both go back to on when you close QuillPress.

**WordPress > Open on Site** (Ctrl+Shift+I) opens the page in your browser,
so you can hear it the way a visitor will. **WordPress > Copy Address**
(Ctrl+Shift+Y) puts its address on the clipboard again later. A draft's
address only opens for someone signed in to WordPress, and QuillPress says
so when it copies one: "Draft address copied. It needs a WordPress sign-in to
open."

**Undo Publish.** For five minutes after you publish, in the same window and
document, **Edit > Undo Publish...** (Ctrl+Z) offers to take it back. It
names the site and the title and asks first. A first publication goes back
to a draft. An update puts the previous title and content back on the site.
Your own writing stays in the editor. **Edit > Undo Publish Time...**
(Ctrl+Alt+Shift+U) changes the five minutes or turns it off. When no recent
publish applies, Ctrl+Z undoes typing.

A page that is already published says Update instead of Publish. A private
or scheduled page keeps that status when you update it.

**A new page is not in your menus yet.** WordPress does not add a new page
to the site's navigation by itself. The first time a page is published,
QuillPress asks "Add it to a menu?" with three answers: **Yes, open Menus**, which
opens the Menus window with the page added at the end; **Not this time**;
and **No, and stop asking** for that site.

**If you are a Contributor,** the command is called Submit for Review, and
your post goes to the site as pending review for an Editor to publish.

## When someone else changed it first

Before every update, QuillPress asks the site when the page last changed. If
someone changed it after you opened it, perhaps a colleague in the block
editor, QuillPress will not overwrite their work. Nothing is sent. Instead you
hear who changed it and when, and get three choices:

- **Compare the two** shows the lines that differ, each starting "Site:" for
  the site's copy or "Yours:" for yours.
- **Open the site's copy** opens their version, so you can copy your change
  into it.
- **Send mine anyway** replaces their version with yours. It asks once more
  before it does, and the site's copy is kept in Previous Versions first, so
  even then nothing is lost.

## Scheduling a post

To publish later, open the page or post and choose **File > Schedule
Publish...**.

1. In **Date or phrase**, type a date, such as `2026-11-20`, or say it in
   words: `tomorrow 3pm`, `next Tuesday 9am`, `in 2 hours` or `Dec 24 noon`.
   A month and day with no year mean this year.
2. If you typed only a date, type the time in **Time**, such as `16:15` or
   `4:15 PM`. A time in the phrase wins over the Time field.
3. Pick the time zone. Your site's own time zone is at the top of the list.
4. Press OK.

QuillPress reads the date, the time and the time zone back to you with the
site's name before anything is sent. If the time is in the past, or is not
one QuillPress can read, the window opens again with the problem at the top.

The page then shows as scheduled in Open. To move it, or publish it straight
away, open it and choose Schedule Publish again. You get two choices:
**Change the schedule** or **Publish now**.

In the Workbench, **Needs My Attention > Scheduled** lists everything
scheduled on all your sites, and the Calendar shows it a day at a time.

## Autosaves, and when the connection drops

**Autosaves.** While a WordPress document is open, QuillPress keeps an autosave
every two minutes whenever the text has changed: on this computer, and, once
the page is on the site, as your account's autosave there too. It is the
same autosave the WordPress editor keeps, so if your computer dies, the
words are safe on the site. You hear nothing when it works. If it stops
working, QuillPress tells you once.

**When a send gets no answer.** Your copy stays on this computer, and QuillPress
asks the site what happened before doing anything else, so nothing is ever
created twice. If the page did arrive, you hear the usual result. If it did
not, QuillPress offers **Try Again**.

**When the site cannot be reached at all,** the send waits in a queue. You
hear, for example, "Community Radio cannot be reached, so 'Hours' is
queued." QuillPress tries again every two minutes and tells you when it goes
through: "Back online: 2 drafts sent to Community Radio." A queued publish
is never sent over somebody else's newer change: QuillPress checks first, and if
the site's copy changed, it tells you and sends nothing.

A schedule is never queued. It is a time you chose, and sending it late
could be worse than not sending it, so QuillPress tells you it failed instead.

## Properties

**WordPress > Properties...** holds everything about the page apart
from its words:

- **About:** the site, the address, the author and when it last changed, to
  read;
- **Title**, **Slug** and **Status**;
- **Excerpt:** the short summary some themes show in lists;
- **Categories** and **Tags**, for a post, as separate check boxes;
- **Allow comments**;
- **Keep at the top of the blog**, for a post;
- **Password to read it**, optional: visitors must type it to read the page;
- the reading level, such as "about 9th grade, 14 words per sentence",
  worked out on this computer;
- any custom fields your site keeps for the page, and the fields of the
  plugins QuillPress recognises (Chapter 10).

Changes are kept with your copy and go to the site the next time you send
it.

**Custom fields and plugin fields** are in the Workbench. Select the page or
post there and choose **Item > Properties...** (`Alt+Enter`). Its Custom
Fields and Meta pages hold the extra fields your site's plugins and theme
keep, such as an SEO title or an event date. Chapter 2 describes them.

## Previous versions, and comparing

**WordPress > Previous Versions...** lists earlier versions, newest
first. Each row says when it was kept and why, such as "Opened from site",
"Saved", "Site copy before update" or "Before restore". The site's own
history is in the same list, marked "On the site", so the list is the
page's whole history.

- **View...** shows a whole version, title first, in a window you can read
  and copy from, so you can take back one paragraph without the rest.
- **Restore** puts that version in the editor. It never publishes by
  itself. You hear "Version put in the editor. Nothing was sent; your text
  before is in Previous Versions."

## The Trash

**WordPress > Move to Trash...** (Ctrl+Shift+Delete) moves the page to WordPress's Trash,
after naming it and the site. It is not deleted, and a copy stays on your
computer.

**To bring one back,** choose **File > Open Page or Post...**, choose
**Trash** under Status, select the row and press R. It comes back as a draft.
Open it to publish it again.

In the Workbench, each site's Posts and Pages have a **Trash** place of their
own. Select what you want back and press Ctrl+Shift+R, as the next section
shows.

## Your posts and pages in the Workbench

The editor is for one page at a time. When you want to see them all, or
change many at once, use the Workbench (Chapter 2).

**From the Workbench.** Each site has **Posts** and **Pages**, and under each
a place for every status: Published, Drafts, Pending, Scheduled, Private and
Trash. Pages show as a tree, each under its parent. A site's own kinds, such
as Events, are under **More Content Types**, each with the same status lists,
including any extra statuses the site adds.

On a post or page:

- **Enter** opens it in the editor, as Open Page or Post would.
- **Item > Publish...** (`Ctrl+Shift+P` in the Workbench) publishes the
  selection after a preview; a row already published is left as it is. In the editor the same keys open the Command
  Palette.
- **File > New Here...** (`Ctrl+N`) makes a new post, page or item of the kind
  you are looking at, as a draft.
- **Duplicate as Draft**, on the context menu, makes a draft copy. Ctrl+Z
  moves the copy to the Trash.
- **Show Its Comments** (`Ctrl+Alt+Shift+M`) lists the comments on it, with
  how many there are.
- **Counts by Status** says how many posts are published, drafts, pending,
  scheduled, private and in the Trash.
- **Open in wp-admin** opens its edit screen in your browser, for the few
  things only wp-admin does, such as taking over a post somebody else is
  editing.

**Many at once.** Select several posts and press Alt+Enter. One sheet changes
their status, author, comments, template, parent page, or categories and
tags, added or taken away. The preview lists every post, and the report says
how each one went, so one refusal never stops the rest. Ctrl+Z puts back the
ones that changed.

**The Trash.** Delete moves the selection to the Trash. In a Trash place,
**Item > Restore from Trash** (`Ctrl+Shift+R`) brings them back, and **Empty
Trash...** on the context menu deletes everything there for good, after
naming what it will delete.

### Reviewing other people's posts

A Contributor's posts wait in **Needs My Attention > Pending Review**, from
every site. The Queue column says where each one stands, such as "2 of 5
waiting". On a post:

- **Item > Approve and Schedule...** (`Ctrl+Shift+D`) publishes it now, or at a
  time you give, on the site's clock. If any of the posts is already
  published, the preview warns that it will be off the site until the new
  time;
- **Item > Send Back with a Note...** (`Ctrl+Shift+B`) returns it to draft,
  with a note for its writer. A preview lists the posts first, and warns if
  any is published, because sending it back takes it off the site. Ctrl+Z
  puts each post back as it was; the note stays;
- **Item > Assign a Reviewer...** (`Ctrl+Shift+J`) names one of the site's
  editors, with a note.

WordPress sends no email for any of these, and each one says so. Tell the
writer yourself.

### The Calendar

**Go > Calendar** (`Ctrl+3`) lists every site's scheduled and published
content a day at a time, with a place for each day, your sites' own content
types included. On a scheduled post, **Item > Move to Another Day...**
(`Ctrl+Alt+Shift+D`) asks for the new date and time and reads it back in the
site's time and yours. A time that does not exist, because the clocks went
forward, is refused. A time that happens twice, when they go back, asks you
which one you mean.

## Send and Copy

These move writing between your documents and your sites.

**A Word document as a page.** **File > Open Document as Page...**
(Ctrl+Alt+Shift+D) turns a DOCX or RTF file into a new page draft. Save your
current edits first. Choose the site and the file. QuillPress tells you the
title and how many headings, lists and pictures it found, and names the
site. Cancel sends nothing. **Make Draft** uploads the pictures and saves a
new draft. The file on your computer is not changed. Straight afterwards,
Ctrl+Z offers to move that draft to the Trash.

The rest are in the Workbench:

- **Item > Copy to Site...** (`Ctrl+Shift+Y`) copies the selected pages or
  posts to another of your sites, as drafts there. Chapter 9 has the details.
- **Duplicate as Draft**, on a post's context menu, makes a draft copy on the
  same site.
- **Edit > Import a Folder of Documents...** (`Ctrl+Alt+Shift+I`) turns a
  folder of Markdown, text or Word files into drafts in one go. Each file is
  previewed first.
- **Site > Read Site as Document** (`Ctrl+Alt+D`) puts the site's pages in
  the editor as one document, which you can save on this computer.

## A walk-through: fixing one sentence someone sent you

A volunteer emails you a link: the opening hours on your site are wrong.

1. Copy the link from the email.
2. Choose **WordPress > Open by Web Address...** and press Enter.
3. QuillPress asks Open as. Choose Markdown. You hear "Opened Opening Hours from
   Community Radio."
4. Arrow to the wrong sentence, and fix it.
5. Choose **File > Publish or Update...**. You hear "Update on
   Community Radio" and what the check found.
6. Choose Publish. You hear "Published on Community Radio. The address is on
   the clipboard."
7. Paste the address into your reply to the volunteer.

## Where to next

- Previous: [Chapter 2: A tour of the WordPress Workbench](wordpress-forms-02-the-workbench.html)
- Next: [Chapter 4: Blocks made plain](wordpress-forms-04-blocks.html)
- [Contents](wordpress-forms-guide.html)
