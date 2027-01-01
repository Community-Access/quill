# QUILL Social 0.3 Release Notes

Version 0.3.0 (build 2), the first public release.

It is Saturday morning. A friend has posted on Mastodon, your cousin is on
Bluesky, the community you follow lives on a Lemmy server, and three news
sites you like publish feeds. On a typical day that means four websites, four
layouts and four different ideas of what the arrow keys should do, before you
have read a single word.

QUILL Social puts all of that in one window, with one set of keys. It is a
social reader and writer built for people who use a screen reader and a
keyboard, and it brings your Mastodon and Bluesky accounts, Lemmy servers and
news feeds together so you can simply read.

## Start here

This is QUILL Social's first public release. The number is 0.3, not 1.0, on
purpose. Reading is the part we built first. Writing works for plain text posts,
and some of what you will find in the menus is still early.
These notes say plainly which is which.

The short version: add an account, press **F5**, and read. Up and Down move
between posts. Left and Right read one part of a post at a time: who wrote
it, the text, the time, and the rest. Tab moves to the whole post in Details, and
Ctrl+N writes a new one. Every command is on a menu, and every menu row says its
key.

## Getting QUILL Social

There are two downloads, and you only need one. Both run on 64-bit Windows 10
and Windows 11.

- **QUILL-Social-Setup-Shared-0.3.0.exe** is the installer. It installs for
  your Windows account by default, so it does not need administrator rights.
  It installs the shared QuillVille runtime if this computer does not already
  have it, then QUILL Social, with a Start menu entry and an uninstaller.
  Uninstalling never deletes your data.
- **QUILL-Social-Portable-0.3.0.zip** is the portable copy. Unpack it
  anywhere. It keeps your accounts list, posts, drafts and settings in its
  own data folder next to the app.

QUILL Social handles each monitor's display scaling itself, so text stays
sharp at 125, 150 and 200 percent and on a desk with monitors scaled
differently, and windows and list columns keep their proportions.

## Connect your accounts

The first time QUILL Social opens, it adds a demo account called "Demo
timeline", so the window is never empty while you find your feet. Its posts
are samples, not real ones.

When you are ready for the real thing, choose **File > Add Account...**
(Ctrl+Shift+A). The Network list offers:

- **Mastodon.** Pick or type your server, choose **Sign in with browser**,
  approve access in your browser, paste the code it shows, and choose
  **Finish sign-in**. There is nothing to set up on the server first.
- **Pixelfed, GoToSocial and Firefish.** These servers speak Mastodon's
  language, so they sign in the same way.
- **Bluesky.** Choose **Open app password page**, make an app password on
  Bluesky, and paste it with your full handle, such as name.bsky.social.
  Always use an app password, never your main password.
- **Lemmy.** Type the server, such as lemmy.world. QUILL Social reads that
  server's newest posts. No sign-in is needed, and none is used.
- **mock.** A practice network on your own computer, for trying the app
  without any account at all.

Before you add an account, **Verify connection** in the same window tests your
sign-in, and if it fails, it tells you what went wrong.

## Read your news feeds

QUILL Social is a feed reader too, and it reads RSS, Atom and JSON Feed. Start
with **Feeds > Add Feed...** (Ctrl+Shift+N) and give it a feed address. If you
only know the website, paste the site's address instead, and QUILL Social
finds its feeds and lets you pick one.

As the list grows, put feeds in folders with **Feeds > New Folder...**
(Ctrl+Alt+F). Each folder says its unread count in its own name, such as
"News (12 unread)", so you hear what is waiting before you open it. **Feeds >
Feed settings...** (Ctrl+Shift+C) sets how often a feed is checked, how long
its articles are kept, and keyword rules that hide an article, mark it read,
or star it. A feed that sends only a summary can fetch the full article
instead.

Articles are always read as plain text, never as a web page. Links read as
their text and address, and pictures read as their description.

Two more kinds of folder help with a busy morning. Smart folders gather
articles by a rule, such as one keyword or unread only: **Feeds > New smart
folder...** (Ctrl+Shift+M) makes one, and **Edit smart folder...**
(Ctrl+Alt+M) and **Delete smart folder** (Ctrl+Shift+Delete) look after it.
And when you have read enough, **Feeds > Mark all read** (Ctrl+Shift+K) says
how many it marked, while **Feeds > Undo mark all read** (Ctrl+Z) puts back
exactly those.

Moving from another reader is easy in both directions. **Feeds > Import
OPML...** (Ctrl+I) and **Feeds > Export OPML...** (Ctrl+E) bring your feeds in
or take them out, folders included, and **Feeds > Unsubscribe from feed**
(Ctrl+Alt+Shift+U) removes one you no longer want, after asking first.

Feeds are checked in the background while QUILL Social is open. New articles
are announced, and focus stays exactly where it is.

## Listen to your reading list

Sometimes you would rather hear the news than read it. **Listen > Listen to
this view** (Ctrl+Shift+L) reads the unread articles in the current view
aloud, one after another, with a Windows voice. Before each one you hear its
title and where it is from.

| Key | Command |
|---|---|
| Ctrl+Shift+L | Listen > Listen to this view |
| Ctrl+Shift+Space | Listen > Play / Pause |
| Ctrl+Shift+Period | Listen > Next article |
| Ctrl+Shift+Comma | Listen > Previous article |
| Ctrl+Shift+S | Listen > Stop listening |

Words like "Paused" and "Stopped" come from your screen reader, not from the
reading voice, so the two never talk at once.

## Find your way around

These keys work in the main window. The composer and the other windows have
their own buttons and access keys.

**Knowing where you are.** **Ctrl+Shift+I** is Where Am I: your account, your
network, and which post of how many you are on. **Tab** and **Shift+Tab** move
between the navigation tree, the search box, the list and the details.

**Getting somewhere.** **Ctrl+Shift+P** opens the Command Center: type part of
a command's name, then press Enter. **Ctrl+L** searches, and the results
appear under Discover. **Ctrl+Shift+F** is Find Text, which finds words in the
list you are in; **F3** finds the next one and **Shift+F3** the previous one.

**Keeping up.** **F5** refreshes, and **Ctrl+Shift+H** is Catch Up.
**Alt+Period** and **Alt+Comma** move to the next and previous unread post.

**Acting on the post you are on.**

| Key | Command |
|---|---|
| Ctrl+R | Reply |
| Ctrl+Q | Quote |
| Ctrl+F | Favourite (press again to undo) |
| Ctrl+Shift+R | Boost / Repost (press again to undo) |
| Alt+B | Bookmark (press again to undo) |
| Ctrl+G | Open conversation |
| Ctrl+O | Open links |
| Ctrl+K | Mark read |
| Ctrl+Shift+G | Flag for follow-up |
| F7 | Accessibility check |
| Ctrl+Shift+Q | Send to QUILL |

The accessibility check looks for missing picture descriptions and similar
problems, and runs on your computer. Send to QUILL saves the post and its
conversation as a document you can open in QUILL, and tells you where it put
it.

You can also reach every command without a chord. Press Alt, then the menu's
letter, then the command's letter. For example, Alt+S and then D opens
**Studio > Drafts...**.

## Write a post

Press **Ctrl+N** for a new post. In the composer, **Alt+P** publishes now,
**Alt+S** schedules, **Alt+D** saves a draft, **Alt+A** adds media,
**Alt+T** edits the selected attachment's description and **Alt+G** asks your AI
to suggest one. Publishing and scheduling both show a review first, and nothing is
sent until you choose Yes. Escape closes the
composer. Later, **Studio > Drafts...** (Ctrl+Shift+D) opens a saved draft
again.

Writing is the younger half of QUILL Social, so please read the "Writing" part
of "Known limitations" before you rely on it. In short: plain text posts with
a content warning and visibility go out well today, and media, polls and some
kinds of reply are not sent yet.

## AI, only if you want it

The AI menu is there for when you want it and stays out of the way when you
do not. It uses the AI you pick with **Choose Your AI...** (Ctrl+Shift+F8),
and **Which AI Am I Using** (Ctrl+F8) tells you which one that is.

- **Ask...** (Ctrl+Shift+8) answers a question about the selected post or its
  conversation. Only that post or conversation is sent.
- **Describe a Picture...** (Ctrl+F5) asks before it downloads each picture
  in the selected post, then asks your AI to describe it.

**AI task notifications** can tell you when an answer is ready while you are in
another program. They are off until you choose a level in Choose Your AI.

Nothing on this menu runs on its own. Separately, **Tools > Summarize this
feed (AI)** (Ctrl+Alt+R) works entirely on your computer: it lists who posted
and the first sentence of each post, and sends nothing anywhere.

## Documents linked in a post

**Item > Convert Linked Document with Scribe for Documents...** (Alt+Shift+F6)
turns a PDF, document or picture linked in the focused post into an accessible
Word file, web page, EPUB, DAISY book, MP3 or braille file. Scribe for Documents
is a service from Pneuma Solutions. You sign in to your own Scribe account, and
nothing is sent until you choose **Send and Convert**.

## Privacy and accounts

**What it signs in to.** Only the accounts you add. Mastodon and servers like
it are reached with the browser sign-in you approve, and QUILL Social asks for
permission to read, to post, and to follow. Bluesky is reached with the app
password you make. Lemmy and news feeds need no sign-in.

**Where your sign-in is kept.** Your access token or app password goes to
Windows Credential Manager, under your Windows account. It is never written to
QUILL Social's own files. The portable copy does the same, so on another
computer you sign in again.

**What is stored on your computer.** Posts and articles you have loaded, your
read places, bookmarks, flags, folders, drafts, schedules, settings and keys.
An installed copy keeps them in `%APPDATA%\QuillSocial`. The portable copy
keeps them in its own data folder.

**What is sent where.**

- To your Mastodon-type server or Bluesky: requests for your timeline and
  notifications, the posts you publish, and your favourites, boosts and
  bookmarks.
- To a Lemmy server: a request for its newest posts.
- To a feed's website: a request for the feed, and for the full article if
  you turned that on. Feeds must use a secure (https) address.
- To the AI you chose: only what you ask about, and only when you use a
  command on the AI menu.
- To Scribe for Documents: the address of a linked document, only after you choose
  Send and Convert.
- To the signed update feed: a request for the newest version, when you choose
  Check for Updates.
- Open links opens your web browser.

## Known limitations

QUILL Social is 0.3. These are the gaps we know about.

**Writing**

- Posts are sent as text, with a content warning and visibility. Media,
  picture descriptions, polls and quotes can be set in the composer, but they
  are not sent yet.
- A reply sent with **Publish now** goes out as a new post, not as a reply.
  A scheduled reply to a Mastodon post does go out as a reply.
- On Bluesky, replies and split threads go out as separate posts.
- Scheduled posts go out only while QUILL Social is open, and the schedule
  time is typed in UTC.
- Lemmy is read only: no posting, voting or notifications.

**Accounts**

- Bluesky works with accounts on bsky.social. An account on its own server
  cannot sign in yet.
- There is no way to remove an account from inside the app yet, and the demo
  account cannot be removed either.
- Bluesky bookmarks are kept in QUILL Social only.

**Early or sample parts**

- The GitHub section of the navigation tree shows sample items. You cannot
  connect a GitHub account yet.
- **Item > Play media** opens the player, but this version cannot play sound.
- **Tools > Insights / Analytics** is early and counts mostly the demo
  account's posts.
- **The Safety Center does not hide or block anything yet.** It saves filters,
  mutes and blocks, but your timeline does not use them. Use your network's own
  site to mute or block someone. Keyword rules in Feed settings do work.
- Notification policies, Queue schedule and Approvals save your choices, but
  nothing acts on them yet. Plugins and the Outbox are empty.
- Mentions and Notifications do not show everything sent to you yet. Check your
  network's own site for replies you cannot afford to miss.
- Open conversation shows only the posts already loaded on your computer.

**Keys and help**

- The F1 list also names F6, Shift+F6, Ctrl+1 to Ctrl+9 and Enter. They do nothing
  yet.
- Changing a key means editing a file while QUILL Social is closed. There is
  no window for it yet, and **Help > Keyboard Reference** explains how.
- The Command Center does not list the Feeds, Listen and Find commands yet.
  Use their menus or keys.
- Moving between panes with one key, and jumping to a timeline by number,
  are planned. Use Tab and Shift+Tab today.

## Getting help

Press **F1** for the keys in effect now, including any you changed. **Help >
User Guide** (Ctrl+F1) and **Help > Keyboard Reference** (Ctrl+Shift+F1) open
in your browser and need no internet connection; the Keyboard Reference lists
every key, grouped by task, and explains how to change one. **Help > What's New**
(Ctrl+Alt+F1) is the short version of these notes, and **Help > Changelog**
(Alt+Shift+F12) lists every change. **Help > Check for
Updates...** (Ctrl+Alt+U) looks for a newer version, and **Help > About**
(Alt+F1) says which version you have.

Questions and problems: choose **Help > Get Help from Support...**
(Ctrl+Alt+F2), or write to **support@community-access.org**. Community Access
reads every message. If something in this list matters to you, tell us,
because that is how we choose what comes next.
