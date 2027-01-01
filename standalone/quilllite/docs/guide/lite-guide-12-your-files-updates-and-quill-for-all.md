# Chapter 12: Your files, updates and QUILL for All

To update QUILL Lite, press **Ctrl+Alt+U**. To move to a new computer, choose
**File > Back Up Family Settings...**. The rest of this chapter covers where
your files are kept, posting your writing online, and sharing your words and
abbreviations with QUILL.

## Where your files are kept

QUILL Lite keeps your settings, your recent files, your copy tray and any
recovered work in a QUILL Lite folder inside your own Windows user folder. To
find out exactly where, open **Help > About QUILL Lite**. It tells you.

QUILL keeps its own folder, so you can install or remove one without touching
the other. When you uninstall QUILL Lite, its folder stays, in case there is a
recovered document you still need.

### The portable copy keeps everything on the stick

The portable QUILL Lite is the `.zip` you unpack instead of installing. Its
settings and recovered work go into the `data\QuillLite` folder next to
`QuillLite.exe`, not onto the computer you are plugged into. There is nothing
to switch on.

#### If you used a portable copy before version 1.0

Those copies kept their files in `%LOCALAPPDATA%\QuillLite` on whichever
computer you were using. If something seems to be missing, look in that folder
on that computer. When you have what you need, delete the folder, especially
if the computer is not yours.

#### Turning a portable copy back into an ordinary one

The `data` folder is what makes a copy portable. Delete the `data` folder from
the bundle, and QUILL Lite goes back to keeping its files in your Windows user
folder on this computer.

## Moving to a new computer

QUILL Lite can take your settings, and those of every other QUILL app on this
computer, to a new computer in one file.

1. On the old computer, choose **File > Back Up Family Settings...**,
   or press **Ctrl+Shift+P** and search for Back Up Family Settings. Save
   the zip file. Copy it to the new computer by
   memory stick, email or a cloud folder.
2. On the new computer, install QUILL Lite and choose
   **File > Restore Family Settings...**, or press **Ctrl+Shift+P** and
   search for Restore Family Settings. Pick the file. QUILL Lite says which apps'
   settings it will change. If another QUILL app is open, it asks you to close
   that app first and stops. Then it asks Yes or No, and writes nothing until
   you choose Yes.
3. Close QUILL Lite. Because it was open, the restore is made ready rather than
   written straight away: your settings are put back the next time a QUILL app
   starts while no other QUILL app is open, and a message says which apps were
   restored.

It is the same file QuillVille and the other QUILL apps make, so a backup made
in any of them restores in any of them. For QUILL Lite it carries your
preferences and the keys you changed, the parts you turned on or off, your
abbreviations, personal dictionary and dictation word list, saved clips, where
you were in each document, the files you protected from changes, and your
tutorial progress. Caches, logs, recovered documents and document backups stay
behind, and so do passwords, keys and sign-ins: Windows protects them for the
old computer only, so you sign in again on the new one. When the restore
finishes, its message names each account to sign in to again. If you only want QUILL
Lite's own preferences, *Taking your settings with you*, in Chapter 11, covers
Back Up Settings.

**Data folder...**, in Preferences, points the family's shared data folder at a
folder that OneDrive or Dropbox keeps in sync, so two computers share it. For
QUILL Lite, its own settings come along too: while the family uses a folder
you chose, they live in a QuillLite folder inside it. Your recovered documents,
logs, updates and document backups stay on each computer. Where each app keeps
its data is on the website: [Moving to a new
computer](https://community-access.github.io/quill/moving-to-a-new-computer.html).

## Keeping QUILL Lite up to date

Press **Ctrl+Alt+U** (**Help > Check for Updates...**). If you already have
the newest version, a small window tells you so.

Help > About shows your version with a build number, such as 2.0.0 (build 1). The
build number tells you which build of a version you have: when a fix comes out
without a new version number, it is a newer build, and Check for Updates offers it.

### What changed: Help > What's New and Help > Changelog

**Help > What's New** (press **Alt+H**, then **W**) opens what is new in the
version of QUILL Lite you have, in your web browser. If your copy has no page
for its version, it asks whether to open the full changelog instead: Yes, the
default, opens it, and No closes the question.

**Help > Changelog** (press **Alt+H**, then **E**) opens QUILL Lite's
changelog: every change in every version, newest first.

### The guide: Help > Open User Guide

**Help > Open User Guide** (**Ctrl+Shift+F1**) opens
this guide in your web browser, starting at its contents page.

The guide comes with every QUILL Lite download, the portable copy and both
kinds of installation, and the Start menu has a shortcut to it.

### With every document closed

If you close the last document, QUILL Lite's window stays open with the
commands that work without one: **File** (New, New Rich Text Document, New
Plain Text Document, Open, Recent Documents, Reopen Last Session, Back Up
Family Settings, Restore Family Settings and Exit), **Tools** (Preferences, the
Keyboard Manager, the Sound Scheme, and backing up or restoring your settings)
and **Help** (Help for This Window, Tutorials, Keyboard Shortcuts, Open User
Guide, Family News, Get Help from Support, Check for Updates, Release Channel,
What's New, Changelog and About). The
keys are the same ones the document windows use, including any you have
changed, and a feature you switched off in Customize Features is off here too.
Activity and Repeat Last Result need a document window.

### Opening QUILL Studio

QUILL Studio is only in developer builds for now. If yours has it, **Tools >
Open QUILL Studio** (**Alt+T**, then **Q**) opens it in its own window. Your
document is not sent to it.

### When there is a new version

If there is something newer, the window opens on the release notes for that
version, so you can read what changed. They are in a read-only box you can
arrow through like a document. Press **Tab** to reach two buttons:

- **Update** downloads the new version and then offers to install it. Your
  settings, recent files and recovered work are kept whichever you choose:
  - **Install and restart now** (Enter) closes QUILL Lite, installs the update
    and opens QUILL Lite again.
  - **Install when I close** (Alt+C) lets you keep writing. The update goes in
    the next time you close QUILL Lite, and the next time you open it, you have
    the new version.

  A portable copy updates itself where it is. The new version takes the old
  folder's place and your `data` folder moves across untouched; the old
  version is kept beside it, in a folder ending in `.previous`, until the new
  one has started three times or for a week. The installer updates quietly and
  doesn't ask for administrator permission, because QUILL Lite is installed
  for you alone.
- **Close** leaves everything as it is. Nothing is downloaded until you press
  Update.

While it downloads, you hear when it is a quarter done, half done and three
quarters done, and then when it has finished.

### The daily check

QUILL Lite also looks for a new version once a day, when it starts. You only
hear from it when there is one, and nothing changes until you say so.

It waits for a good moment to offer. It does not open its window in the first
minute after QUILL Lite starts, or while you are dictating or typing. If you
want the update straight away, press **Ctrl+Alt+U**.

If you would rather it did not look at all, turn off **Look for updates when
QUILL Lite starts** in **Preferences**. **Ctrl+Alt+U** still works whenever
you want to check yourself.

## Release channels

A release channel decides which versions QUILL Lite offers you. Most people
should stay on Stable.

| Channel | What you receive |
| --- | --- |
| **Stable** | The recommended version for everyday use. Every copy starts here. |
| **Beta** | The next version, a little early. It should be nearly finished, but it can still have a problem. |
| **Dev** | Work in progress, for people who like to test. Things can break. |

### Choosing a channel

Open the **Help** menu, then choose **Release Channel...** (press **Alt+H**,
then **C**). You can also get there from **Preferences**, with the **Change
release channel...** button.

Arrow through Stable, Beta and Dev. As you move, the box below tells you what
each one means and what choosing it would do. Nothing changes yet. Press
**Switch** to move, or **Close** (Escape) to leave everything as it was.

If you choose Beta or Dev, a short warning comes first: what could go wrong,
how your settings are protected, and how to come back. Read it, check the **I
understand** box, then choose **Move to Beta** (or **Move to Dev**). **Stay on
Stable**, or Escape, changes nothing.

Dev builds are not signed, so Windows SmartScreen can warn about them. If
QUILL Lite did not offer you the file, do not go past that warning.

Before it moves, QUILL Lite saves a copy of your settings, keys and recent
files list. If it cannot, it stays where it is and tells you why. Your
documents are not copied, and updates do not change them. Then it checks for
updates on the new channel straight away, and offers you the newest version
there if there is one. Nothing is installed unless you say so.

### Different apps can use different channels on one computer

Each QUILL app follows its own channel. You can have QUILL Lite on Beta and
Quill Radio on Stable, and they do not affect each other. Each extra channel
you use takes about 335 MB of disk space, which comes back when the last app
leaves that channel. One app is on one channel at a time.

To move several apps at once, check them under **Also move my other QuillVille
apps on this computer** before you choose **Switch**. Every box starts
unchecked.

### Updates on Beta and Dev

On Beta and Dev, QUILL Lite downloads a new version quietly when its daily
check finds one, so it is ready when you are. It never installs anything
without asking: when the download is done, it says so and shows you what's new,
and you choose when to install.

It waits instead of downloading on a metered connection, during Quiet Hours,
and while Quill Radio is recording. Update History tells you why it waited.

### If an update doesn't start

After an update, QUILL Lite checks that the new version really opens. If it doesn't
open within two minutes, the update undoes itself and puts back the version you
had. If the new version is still running but stuck, it is closed first. The next
time QUILL Lite starts, it tells you so. Nothing of yours is changed, and Update
History has the details.

If the installer itself doesn't finish, nothing is changed at all: QUILL Lite
opens again straight away as the version you had, and tells you the update could
not be installed.

To make this possible, QUILL Lite keeps a copy of the installer for the version you
have: on Beta and Dev for as long as you have that version, and on Stable for a
week or three starts after each update. That copy takes about 200 MB of disk
space, which Stable gives back once the week or the three starts are up. After
an update, the previous installer is kept until the new version has started
three times, or for a week, and then it is deleted.

### Coming back to Stable

Open **Release Channel** again and choose **Stable**.

- If the version you have is already a Stable one, you're back straight away,
  and nothing is installed.
- If you have a newer Beta or Dev version, QUILL Lite checks whether Stable can read
  everything you have saved. If it can, choose **Go back to** (the Stable
  version) **now**, and QUILL Lite downloads Stable and offers to install it. Your
  settings come with you. If a few settings were only in Beta, they go back to their usual values,
  and the window tells you which.
- If Stable can't read something yet, QUILL Lite says so and gives you two safe
  choices. **Wait for Stable** keeps the version you have, stops test versions,
  and moves you to Stable by itself as soon as Stable catches up. It tells you
  when that happens. **Use the copy from** (the day you joined) puts back the
  copy of your settings saved when you joined, then installs Stable.
  Anything you changed since then won't be in it, but a copy of how things are
  right now is saved first, so nothing is thrown away.
- If there's no saved copy, waiting is the only choice, and the window says so.

The **Update History** button in the same window shows what the updater has
done for QUILL Lite. Checking for updates asks for the list of versions and
sends nothing about you.

## Mastodon

You can post what you are writing to Mastodon from **Tools > Share (V)**
(**Alt+T**, then **V**). An account you add here is there in QUILL too.

### Post to Mastodon...

1. Choose **Tools > Share > Post to Mastodon...**. QUILL Lite takes your
   selection, or the whole document if nothing is selected, and opens a compose
   window. Nothing is sent until you press **Post**.
2. Edit the text if you like, pick the account to post from, and choose the
   visibility: Public, Unlisted, Followers only, or Direct. A character count
   keeps track as you type, using your own server's limit.
3. Press **Post**. QUILL Lite says "Posting", then "Posted to Mastodon" and the
   address of the post. If it fails, it says why and leaves the window open.

### Mastodon Accounts...

The first time you post, QUILL Lite offers to add an account. You can also
open **Tools > Share > Mastodon Accounts...** at any time.

1. Choose **Add Account...**, then enter your server (for example
   `mastodon.social`) and a nickname for the account.
2. Your browser opens. Sign in if needed, approve QUILL, and copy the
   authorization code your server shows.
3. Paste that code back. Your account is saved.

You can add several accounts, set a default, or remove one, which deletes its
saved sign-in from this computer. Your sign-in is kept in the Windows
Credential Manager, never in a plain file. QUILL Lite talks to your Mastodon
server only when you use one of these commands.

### View Mastodon Profile...

Choose **Tools > Share > View Mastodon Profile...** and type a handle such
as `@name@server`. You get the account's name, whether each of you follows the
other, a Follow or Unfollow button, the bio and the recent posts, all as plain
text that reads well.

### Add a User to a Mastodon List...

Choose **Tools > Share > Add a User to a Mastodon List...**, type the
handle, and choose one of your lists. QUILL Lite says "Added", the person and
the list. Mastodon only lets you add someone you already follow.

## WriteFreely

WriteFreely is blogging software you can run yourself; Write.as is the best
known place that runs it. QUILL Lite can send the document you are writing to your
WriteFreely blog, or save it to your Drafts there, in a few keystrokes.

1. Choose **Tools > Share > Publish to WriteFreely...** (`Alt+T`, `V`, `W`).
2. The first time, QUILL Lite asks you to sign in. Type your **instance address**
   (`write.as` for Write.as itself, or your own instance's address, such as
   `blog.example.org`), your **username** and your **password**, then press
   **Sign In**. If the instance turns the sign-in down, the window stays open,
   QUILL Lite says why, and the cursor goes back to the box to fix.
3. QUILL Lite says "Getting your blogs" and opens **Publish to WriteFreely**. The
   **Title** box holds the document's title, ready to change: a first line
   such as `# My Post` becomes the title (and is not repeated in the post),
   and otherwise it is the file's name. Leave it empty and WriteFreely uses
   the post's first heading, if it has one.
4. In **Where it goes**, choose one of your blogs, or **Drafts (only you can
   see it)**. A blog publishes the post for readers straight away. Drafts
   keeps it unpublished, where only you can see it, until you publish it on
   WriteFreely. The button says **Publish** or **Save Draft** to match.
5. Press Enter. QUILL Lite says where the post is going, then opens a window that
   says where it went and gives its address. **Copy Link** puts the address
   on the clipboard, **Open in Browser** shows the post, and Escape closes the
   window.

The first time, Drafts is chosen, so nothing goes public by accident. After
that, QUILL Lite starts on whichever blog your last post went to.

The post goes as Markdown, which is what WriteFreely uses. A Markdown or
plain text document goes as it is; an HTML document and a rich text
document are turned into Markdown first, so headings, bold, italic, lists and
links come through.

**Your password is never saved.** It is sent once, to sign in. What QUILL
Lite keeps is the sign-in that WriteFreely gives back, in the Windows Credential
Manager, so you do not have to sign in every time. QUILL uses the same sign-in,
so signing in from either editor signs in both.

**Signing out.** Choose **Tools > Share > Sign Out of WriteFreely**
(`Alt+T`, `V`, `O`), or press **Sign Out** in the Publish to WriteFreely
window. QUILL Lite ends the sign-in on your instance and forgets it on this
computer. It keeps your instance address and username, so next time you only
type the password. If your instance cannot be reached, QUILL Lite still forgets the
sign-in here and says so.

If your sign-in has ended on the instance (it was signed out somewhere else,
or it expired), QUILL Lite says so and asks you to sign in again; nothing is lost.
QUILL Lite talks to your instance only when you sign in, publish or sign out, and
never in Safe Mode.

## Micro.blog and Micropub

Micro.blog is a home for short and long blog posts, and Micropub is the open
standard it uses to take posts from apps. Many other IndieWeb sites speak
Micropub too. QUILL Lite can send the document you are writing to your site, or save
it there as a draft, in a few keystrokes.

1. Choose **Tools > Share > Publish to Micro.blog or Micropub...**
   (`Alt+T`, `V`, `M`).
2. The first time, QUILL Lite asks you to sign in. The **Site address** box already
   says `micro.blog`; for another site, type its address, such as
   `example.com`. Then sign in one of two ways:
   - **Paste an app token** into the **App token** box and press **Sign In**.
     On Micro.blog, make a token on the website under **Account**, then **App
     tokens**. Other sites put theirs in their settings, often under app
     tokens or Micropub.
   - Or press **Sign In with Browser**. Your site's own sign-in page opens in
     your web browser, where you approve QUILL Lite. Come back to QUILL Lite afterwards:
     it tells you whether the sign-in worked. Press Escape to stop waiting.
   If the site turns the sign-in down, the window stays open, QUILL Lite says why,
   and the cursor goes back to the box to fix.
3. QUILL Lite says "Getting your blogs" and opens **Publish to Micro.blog or
   Micropub**. The **Title** box holds the document's title, ready to change:
   a first line such as `# My Post` becomes the title (and is not repeated in
   the post), and otherwise it is the file's name. Clear it for a short post
   with no title, which is how most Micro.blog posts look.
4. In **Where it goes**, each of your blogs is listed twice: once to publish
   now, and once as its drafts, where only you can see the post until you
   publish it on the site. A site without several blogs is listed the same
   way, under its own name. The button says **Publish** or **Save Draft** to
   match.
5. Press Enter. QUILL Lite says where the post is going, then opens a window that
   says where it went and gives its address. **Copy Link** puts the address on
   the clipboard, **Open in Browser** shows the post, and Escape closes the
   window.

The first time, a drafts row is chosen, so nothing goes public by accident.
After that, QUILL Lite starts where your last post went.

**Drafts.** QUILL Lite asks the site to keep a draft as a draft, then checks. If the
site published it anyway, the window says so plainly, because readers can then
see it. If the site does not say, the window asks you to check the post before
you share its link.

**How the post is written.** Micro.blog takes Markdown, so a post to Micro.blog
goes as Markdown. Every other site gets HTML, the form every Micropub site
understands. Either way, headings, bold, italic, lists and links come through,
and a rich text or HTML document is converted first.

**No password is ever saved.** QUILL Lite keeps only the token, in the Windows
Credential Manager, so you do not have to sign in every time. With Sign In with
Browser you type your password into your site's own page, never into QUILL Lite.
QUILL uses the same sign-in, so signing in from either editor signs in both.

**Signing out.** Choose **Tools > Share > Sign Out of Micro.blog or Micropub**
(`Alt+T`, `V`, `U`), or press **Sign Out** in the Publish window. QUILL Lite
forgets the token on this computer and keeps your site's address for next
time. The token itself still works until you delete it on the site; on
Micro.blog that is under **Account**, then **App tokens**. QUILL Lite says this when
you sign out.

If the site stops accepting the token, QUILL Lite says your sign-in has ended and
asks you to sign in again; nothing is lost. QUILL Lite talks to your site only when
you sign in or publish, and never in Safe Mode.

## Ghost

Ghost is a publishing platform for blogs and newsletters, on Ghost(Pro) or a
server of your own. QUILL Lite can send the document you are writing to your Ghost
site, published or as a draft.

**Before you start, make a key.** In Ghost Admin, go to **Settings**, then
**Integrations**, then **Add custom integration**. Give it a name such as
QUILL Lite, and Ghost shows an **Admin API key**: two codes with a colon between
them. Copy it. (The Content API key beside it can only read, so it will not
work.)

1. Choose **Tools > Share > Publish to Ghost...** (`Alt+T`, `V`, `G`).
2. The first time, QUILL Lite asks you to sign in. Type your site's address in the
   **Site address** box, such as `example.com`, paste the key into the
   **Admin API key** box, and press **Sign In**. If the address or the key is
   wrong, the window stays open, QUILL Lite says what is wrong, and the cursor goes
   to the box to fix.
3. **Publish to Ghost** opens. The **Title** box holds the document's title,
   ready to change: a first line such as `# My Post` becomes the title (and is
   not repeated in the post), and otherwise it is the file's name.
4. In **Where it goes**, choose your site to publish now, or its drafts to keep
   the post where only you can see it. The button says **Publish** or **Save
   Draft** to match.
5. Press Enter. QUILL Lite says where the post is going, then opens a window that
   says where it went and gives its address. For a published post that is the
   post itself; for a draft it is the draft's place in Ghost's editor, where
   you can finish and publish it. **Copy Link** puts the address on the
   clipboard, **Open in Browser** opens it, and Escape closes the window.

The first time, the drafts row is chosen, so nothing goes public by accident.
After that, QUILL Lite starts where your last post went.

**How the post is written.** QUILL Lite sends Ghost HTML, so headings, bold, italic,
lists and links come through. A Markdown, rich text or HTML document is
converted first.

**No password is ever saved.** QUILL Lite keeps only the key, in the Windows
Credential Manager, so you do not have to sign in every time. The key itself
never leaves your computer: each request carries a short-lived pass made from
it, which runs out in five minutes. QUILL uses the same sign-in, so signing
in from either editor signs in both.

**Signing out.** Choose **Tools > Share > Sign Out of Ghost** (`Alt+T`, `V`,
`H`), or press **Sign Out** in the Publish window. QUILL Lite forgets the key on
this computer and keeps your site's address for next time. The key still works
until you delete the integration in Ghost Admin, under **Settings**, then
**Integrations**; QUILL Lite says this when you sign out.

If Ghost stops accepting the key, QUILL Lite says so and asks you to sign in again;
nothing is lost. QUILL Lite talks to your site only when you sign in or publish, and
never in Safe Mode.

## What QUILL Lite is not

QUILL Lite is a small companion to **QUILL for All**. If you want to compare
two documents or use braille tools, those are in QUILL. Both are free, and you
can install them side by side.

### Dictation

QUILL Lite has
[dictation](lite-guide-09-writing-by-voice.html#chapter-9-writing-by-voice):
built-in speech recognition that writes each phrase when you pause. QUILL has
the very same feature on the same keys, under Tools > Speech > Live Dictation.
QUILL's offline Locked Dictation, which records a passage and then transcribes
it with a model you download, is only in QUILL.

### AI

QUILL Lite has AI (artificial intelligence) help, described in
[Chapter 10, AI help](lite-guide-10-ai-help.html#chapter-10-ai-help). It can summarize,
rewrite, proofread and explain, answer a question about your document, and
describe a picture. It is off until you turn it on.

### Sharing what you have built up between them

QUILL Lite keeps its own settings, separate from QUILL's. You can share the
things you collect over time:

- In Preferences, **Share QUILL's abbreviation library** and **Share QUILL's
  dictionary of taught words** make QUILL Lite use QUILL's copies. A short form you add, or a
  word you teach, in either editor is then there in both.
- In QUILL, **Tools > Customize and Support > Bring My QUILL Lite Settings...**
  does it all in one step. It adds your QUILL Lite abbreviations, dictionary,
  copy tray, clip library and bookmarks into QUILL, turns those sharing
  switches on for you, and copies your preferences and any keys you changed
  across once. Nothing already in QUILL is replaced, and nothing is removed
  from QUILL Lite.

### A QUILL that feels like QUILL Lite

QUILL also has a **QUILL Lite profile** (in QUILL, Preferences > Profiles and
Features). It makes QUILL show just these nine menus, and makes Ctrl+N create a
plain text document, the way QUILL Lite does. It is there for the day you want
one of QUILL's extra tools but would like everything to still feel familiar.

## What you learned, and where to go next

**Help > About QUILL Lite** tells you where your files are. **Ctrl+Alt+U**
checks for a new version. **File > Back Up Family Settings...** takes
everything to a new computer, and **Tools > Share** posts your writing online.

Next, Chapter 13, When you need a hand.

---

- Previous: [Chapter 11: Making QUILL Lite yours](lite-guide-11-making-quill-lite-yours.html)
- Next: [Chapter 13: When you need a hand](lite-guide-13-when-you-need-a-hand.html)
- [Contents](../userguide.html)
