# QuillBeacon User Guide: Keep Your Bookmarks, and Your Place

Version 0.1.0

## About this guide

QuillBeacon keeps your bookmarks. It also keeps your place inside them: a
heading on a web page, a passage you selected, a moment in a podcast, a radio
station, a file or a folder. It keeps the reason you saved each one, in your
own words, and gets you back there in seconds.

This guide starts with the jobs people do most, then covers every menu and
every key. You do not have to read it in order.

### Reading this guide with a screen reader

Every chapter is a level 2 heading and every topic inside it is a level 3
heading, so your screen reader's heading keys move through the guide one topic
at a time.

Keys are written the way you press them, such as **Ctrl+Shift+C**. A menu path
such as **Tools > Delete Collection...** means: open the Tools menu, then
choose Delete Collection. Three dots after a command mean it opens a window or
asks you something before it acts.

Every command in the menus shows its key in the menu, so you can always check
a key by opening the menu. Inside QuillBeacon, **F1** tells you what the window
you are in is for and what the control you are on does.

### Where to find this guide

- In QuillBeacon: **Help > User Guide** (**Shift+F1**) opens it in your
  browser.
- In the folder where QuillBeacon is installed, in the `docs` folder, as
  `userguide.html`, with an EPUB copy beside it for a book reader or braille
  display.

Syncing between your own computers has a guide of its own,
[QuillSync and QuillBeacon](USER-GUIDE-QuillSync.html), in the same folder.

## What QuillBeacon is

A normal bookmark remembers an address. A QuillBeacon bookmark remembers the
address and the place you were, the reason you saved it, its tags and the
collections it is in. Everything is on your computer. There is no account, and
nothing is sent anywhere unless you ask.

You can keep:

- web pages, and places inside them: a heading or a passage;
- files and folders on your computer;
- podcast shows and episodes, with chapters and exact moments;
- radio stations and radio programs;
- places in documents that Scribe for Documents made for you.

Then you can:

- search everything you saved, with plain words or filters;
- group bookmarks into **collections**, keep searches as **smart
  collections**, and build **trails**, which are ordered paths through
  bookmarks with a note at each step;
- file new bookmarks into collections automatically with **routing rules**;
- check whether saved links still work, and repair the ones that moved;
- bring bookmarks in from your browser or other apps, and take them out again
  in open formats;
- sync your library between your own computers, encrypted with a passphrase
  only you know.

QuillBeacon was built for screen readers and the keyboard. Nothing needs a
mouse or drag and drop. What it does is spoken through your screen reader and
written to your braille display.

## Getting started

### Installing

Setup offers **Create a desktop icon**; it starts unchecked, and an update
keeps whatever you chose last time. The last page has **Launch Quill Beacon
now**, already checked, so QuillBeacon opens when you choose **Finish**.

### The main window

The main window has three panes:

1. **Destinations**, the sidebar on the left. It chooses where you are
   looking: built-in places such as Inbox, All Bookmarks, Favorites and Trash,
   then your collections, your smart collections and your trails.
2. **The bookmark list**, with the search box above it. Each row is one
   bookmark, with columns for its title, type, location, collection, tags,
   date and link health.
3. **Details**, below the list. It shows everything saved about the selected
   bookmark as text you can read and copy: its address, health, tags,
   collections, dates, note, saved places and related bookmarks.

**View > Next Pane** (**F6**) moves from the sidebar to the search box, the
list, the details, and back to the sidebar. **Tab** moves between controls as
usual.

**View > Where Am I?** (**Ctrl+F1**) tells you where you are: the destination,
the search, the sort, the bookmark you are on and its position in the list.

### Your first bookmark

While your library is empty, QuillBeacon opens on a line called **Getting
started**. It says: "No bookmarks yet." and names the two commands that fill
the library.

1. Press **Ctrl+N** for **File > New Bookmark**.
2. In **Resource (URL or path)**, type or paste a web address, or the path to
   a file or folder. This is the only field you must fill in.
3. Add a **Title**, a **Note** saying why you saved it, a **Collection** and
   **Tags** (separated by commas) if you like, and check **Favorite** if it is
   one.
4. Press **Save**, or **Save and Open** to open it straight away.

You hear "Bookmark added to Inbox". New bookmarks go to the **Inbox** so you
can review them later.

To bring in the bookmarks you already have, press **Ctrl+I** for
**File > Import...** (see [Import and export](#import-and-export)).

### Finding it again

1. Press **Ctrl+F** to go to the search box.
2. Type a word from the title, the note, the tags or the saved text. The list
   updates as you type.
3. Press **Down** or **Enter** to move to the first result.
4. Press **Enter** to open the bookmark you are on.

**Escape** in the search box clears the search.

## Saving bookmarks

### New Bookmark

**File > New Bookmark** (**Ctrl+N**) opens **Add Bookmark to
QuillBeacon**, with these fields:

- **Title**: the name you want to see in the list. Leave it empty and
  QuillBeacon uses the address.
- **Resource (URL or path)**: a web address, or a file or folder path.
- **Note**: why you saved it, in your own words. Search reads it.
- **Collection**: a collection to file it in. A new name makes a new
  collection.
- **Tags (comma separated)**: words to find it by, such as
  `research, recipes`.
- **Favorite**: puts it in Favorites as well.

**Save** keeps it. **Save and Open** keeps it and opens it.

The **New Collection** button below the sidebar makes an empty collection; see
[Collections](#collections).

### From your browser

QuillBeacon has browser extensions for Chrome, Edge and Firefox. They can save
the whole page, the text you selected, a link, the nearest heading, or the
moment in a video or audio you are playing.

The extensions talk to QuillBeacon through the **capture bridge**, which
starts with the app and listens only on your own computer. To connect an
extension:

1. Choose **Tools > Capture Bridge...** (**Ctrl+Shift+B**). It shows the
   bridge address and a token.
2. Copy the token into the extension's Options.

When something arrives from the browser you hear "Captured:" and its title.
If QuillBeacon is not running, the extension says so and saves nothing.

In this version the extensions are not in any browser's store. They are
loaded by hand in the browser's developer mode.

### Podcasts and radio

- **Media > Subscribe to Podcast...** (**Ctrl+Shift+S**) subscribes to a
  podcast feed by its address.
- **Media > Refresh Feeds** (**Ctrl+Shift+R**) fetches new episodes.
- **Media > Add Radio Station...** (**Ctrl+Alt+R**) asks for a stream address
  and a station name, and saves the station with backup addresses.
- **Media > Add Radio Program...** (**Ctrl+Alt+G**) saves one program: the
  station, the program's name, and if you know them, the host, the start and
  end times (as HH:MM) and the stream address.

Playing them is covered in [Listening](#listening).

### The Inbox

Everything you save, from any route, lands in the **Inbox** in the sidebar.
It is your list of things to look at later.

A bookmark stays in the Inbox until you archive it with **Edit > Archive**
(**Ctrl+Shift+A**). Archiving takes it out of the Inbox and keeps it in your
library.

## Finding things

### Searching

The search box searches titles, notes, tags and the text you saved. Results
update as you type, and the number of results is said when you change the
search.

You can add filters to the words you type. Use as many as you like, in any
order.

| Type this | To find |
|---|---|
| plain words | bookmarks containing all of those words |
| `"an exact phrase"` | bookmarks containing that phrase |
| `tag:research` | bookmarks with the tag research |
| `collection:"Title II"` or `col:News` | bookmarks in that collection (quote names with spaces) |
| `domain:example.com` or `site:example.com` | web bookmarks whose address contains that text |
| `type:episode` | bookmarks of one type (see below) |
| `show:"Living Blindfully"` | a podcast show and its episodes (part of the show's name is enough) |
| `heading:refunds` | bookmarks saved under a heading containing that word |
| `added:today` | bookmarks saved in that time (see below) |
| `modified:thisweek` | bookmarks changed in that time |
| `opened:last30days` | bookmarks opened in that time |
| `opened:never` | bookmarks you have not opened yet |
| `health:broken` | bookmarks whose link is broken (see below) |
| `has:note` | bookmarks with a note |
| `has:transcript` | bookmarks with a transcript: a saved quote from one, or an episode whose feed offers one |
| `archived` | archived bookmarks only |
| `not:archived` | bookmarks that are not archived |
| `favorite` | favorites only |
| `inbox` | the Inbox only |
| `trash` | the Trash only |

The types are: `web`, `webHeading`, `webPassage`, `file`, `folder`,
`document`, `documentLocation`, `podcastShow`, `podcastEpisode`,
`podcastChapter`, `timePoint`, `timeRange`, `transcriptQuote`,
`radioStation`, `radioStream`, `radioProgram`, `uri` and `video`. They are
written as one word, and capitals do not matter. Some have a short name as
well: `page` (web), `heading`, `passage`, `show` or `podcast` (podcastShow),
`episode`, `chapter`, `station`, `stream` and `program`.

The times you can give `added:`, `modified:` and `opened:` are:

- `today` or `yesterday`;
- `thisweek` or `lastweek` (a week starts on Monday), `thismonth` or
  `lastmonth`;
- `last7days`, `last30days` or any other number of days, counting today;
- a day such as `2026-03-14`, a month such as `2026-03`, or a year such as
  `2026`;
- any of those after `before:` or `after:`, such as `added:before:2026` for
  everything saved before 2026 began, or `opened:after:lastweek` for what you
  opened since last week ended;
- for `opened:` only, `never`.

A time QuillBeacon does not recognise is searched for as an ordinary word.

The health states you can search for are: `available`, `availableOffline`,
`onlineOnly`, `moved`, `changed`, `partiallyMatched`, `authRequired`,
`temporarilyUnavailable`, `broken`, `unsupported` and `providerRemoved`. The
Health column and Details say them in words, such as "Broken link".

For example, `tag:research type:episode accessibility` finds podcast
episodes tagged research that mention accessibility, and `type:episode
opened:never added:thisweek` finds the episodes you saved this week and have
not played.

### Build Search

**View > Build Search...** (**Ctrl+Shift+F**) writes a search for you from
fields: **Contains all words**, **Contains exact phrase**, **Excludes words**,
**Resource type**, **Collection**, **Tag**, **Health**, **Domain** and **Has
note**. **Search** puts the finished search in the search box and runs it.
**Save as Smart Collection** keeps it in the sidebar.

### Sorting

The **Sort order** box beside the search box sorts the list by: added (newest
first, the default), title, opened (most recently opened first), mostOpened,
type, health, or relevance (best match first, for a search).

### Destinations in the sidebar

Arrowing through the sidebar changes what the bookmark list shows, and you
hear how many bookmarks are there. **Enter** moves you into those bookmarks.
On a trail, **Enter** opens the trail instead.

- **Home**: your week, the bookmarks you saved or opened in the last 7 days.
- **Inbox**: what you have saved and not yet archived.
- **All Bookmarks**: everything except the Trash.
- **Collections**: bookmarks in at least one collection.
- **Smart Collections**: bookmarks that at least one smart collection finds.
- **Listen Later**: bookmarks in the collection called Listen Later. To put
  an episode there, choose **Edit > Add to Collection...** (**Ctrl+L**) and
  type Listen Later.
- **Podcasts**: podcast shows, episodes and chapters.
- **Radio**: radio stations, streams and programs.
- **Recent**: bookmarks you opened in the last 30 days.
- **Favorites**: bookmarks marked as favorites.
- **Needs Attention**: bookmarks whose link is broken.
- **Scribe Documents**: places in documents made by Scribe for Documents.
- **Archive**: bookmarks you have archived.
- **Trash**: what you have trashed, waiting to be restored or deleted.
- Your **collections**, by name.
- Your **smart collections**, each starting with `[smart]`.
- Your **trails**, each starting with `>` and ending with its progress, such
  as `(2/5)` for two of five steps done.

Only the Trash shows trashed bookmarks. Whatever is in the search box narrows
the destination further: with **Podcasts** selected, `opened:never` lists the
podcasts you have not opened.

### Find Duplicates

**Edit > Find Duplicates** (**Ctrl+Alt+D**) looks for bookmarks that point at
the same place. It says how many groups it found and shows them in a window,
one group per line.

## Working with bookmarks

Select a bookmark in the list, then use the Edit menu, or the keys below. The
**Applications** key (or **Shift+F10**) on a bookmark opens a short menu of the
same commands, Open first, each with its key.

### Open, rename, favorite and archive

- **Edit > Open** (**Enter**) opens the bookmark with its own program or in
  your browser. Double-clicking does the same.
- **F2** in the list renames the bookmark.
- **Edit > Toggle Favorite** (**Ctrl+D**) marks or unmarks it as a favorite.
- **Edit > Archive** (**Ctrl+Shift+A**) archives it and takes it out of the
  Inbox.
- **Edit > Add to Collection...** (**Ctrl+L**) files it in a collection. A new
  name makes a new collection.

Enter opens a bookmark only when the bookmark list has focus. In the search box
Enter moves you to the results instead, so a search never opens something by
accident.

### Trash and restore

- **Edit > Trash** (**Delete**) moves the selected bookmark to the Trash. It is
  not deleted: it waits in the Trash destination.
- To bring one back, go to **Trash** in the sidebar, select it, and choose
  **Edit > Restore** (**Shift+Delete**).
- **Edit > Bulk Delete Selected** (**Ctrl+Shift+Delete**) deletes the selected
  bookmarks for good, after asking. Even this can be undone with **Ctrl+Z**
  while QuillBeacon is open.

In the search box and other text fields, **Delete**, **Shift+Delete** and
**Ctrl+Z** do what they do in any text field: delete a letter, cut, and undo
your typing. They never touch a bookmark there.

### Several bookmarks at once

Select several bookmarks in the list with **Shift+Up** and **Shift+Down**, or
move with **Ctrl+Up** and **Ctrl+Down** and press **Ctrl+Space** on each one
you want. Then use the Bulk commands on the Edit menu:

- **Edit > Bulk Trash Selected** (**Ctrl+Shift+Y**)
- **Edit > Bulk Archive Selected** (**Ctrl+Shift+H**)
- **Edit > Bulk Restore Selected** (**Ctrl+Shift+U**)
- **Edit > Bulk Toggle Favorite** (**Ctrl+Shift+D**)
- **Edit > Bulk Add Tag...** (**Ctrl+Shift+J**)
- **Edit > Bulk Remove Tag...** (**Ctrl+Shift+V**)
- **Edit > Bulk Add to Collection...** (**Ctrl+Shift+O**)
- **Edit > Bulk Delete Selected** (**Ctrl+Shift+Delete**)

Each one says how many bookmarks it changed.

### Undo

**Edit > Undo** (**Ctrl+Z**) takes back the last change to your library, and
says what it undid. A bulk command comes back as one step. So do deleting a
collection, deleting or renaming a trail, and a permanent delete. Undo lasts
until you close QuillBeacon.

### Attachments

**Edit > Attachments...** (**Ctrl+Shift+E**) pins extra material to the
selected bookmark: a file on your computer, a web address, or a note. In the
Attachments window, **Add...** adds one, **View** (or **Enter**) opens the
selected one, and **Remove** (or **Delete**) removes it after asking.

Attachments stay on this computer. They are not synced.

### Keeping links healthy

Saved places can move or disappear. The **Health** column says how each
bookmark is doing, in words such as "Available", "Moved" or "Broken link".

- **Tools > Revalidate Health...** (**Ctrl+Alt+H**) checks your saved places.
  Files are checked on your own disk. Web links are checked over the internet,
  and only after you say Yes. It then says how many it checked, how many are
  available and how many are broken. Broken ones appear under **Needs
  Attention**.
- **Tools > Review Location Repair...** (**Ctrl+Alt+Shift+H**) shows the old
  place beside a proposed fix for the selected bookmark. Choose **Accept
  Repair**, **Keep Old Location** or **Mark Broken for Later**. QuillBeacon
  never quietly swaps a saved place for a guess.

## Collections

A collection is a group of bookmarks that you name, such as Recipes or Work.
A bookmark can be in several collections at once. Collections are listed in
the sidebar after the built-in destinations.

### Making a collection

Any of these makes one:

- the **New Collection** button below the sidebar, which asks for a name;
- **Tools > Collection Editor...** (**Ctrl+Shift+C**) while no collection is
  selected;
- typing a new name in the Collection field of New Bookmark, or in **Edit >
  Add to Collection...** (**Ctrl+L**);
- a [routing rule](#routing-rules).

### Editing and renaming a collection

Select the collection in the sidebar and press **F2**, or choose **Tools >
Collection Editor...** (**Ctrl+Shift+C**). The Collection Editor has its
**Name**, **Description**, an optional **Parent collection**, a **Sharing**
mark and an optional **Color**. Change the name to rename it; every bookmark in
it moves with it, and the sidebar stays on it.

### Deleting a collection

Deleting a collection removes only the group. Every bookmark it held stays in
your library and in any other collection it is in, and no file or web page is
touched.

1. Select the collection in the sidebar.
2. Press **Delete**, or choose **Tools > Delete Collection...**
   (**Alt+Delete**), or choose **Delete Collection...** from the sidebar's
   row menu (the **Applications** key).
3. QuillBeacon asks, naming the collection and saying how many bookmarks are
   kept. It also warns you if a routing rule would make the collection again,
   or a smart collection is limited to it. **Cancel** is the default, so
   **Enter** or **Escape** keeps the collection. Press **Alt+D**, or Tab to
   **Delete** and press Space, to delete it.

You hear, for example, "Deleted the collection Recipes; its 14 bookmarks are
kept. Ctrl+Z undoes it." The sidebar moves to the next collection.

**Ctrl+Z** puts the collection back, with every bookmark that was in it.

Built-in destinations such as Inbox cannot be deleted, and QuillBeacon says
so. A smart collection is deleted in the Smart Collections Manager, and a trail
with Delete Trail; pressing Delete Collection on one of those tells you which
command to use.

### Publishing a collection as a web page

Select a collection, then choose **Tools > Publish Collection...**
(**Ctrl+Shift+W**). QuillBeacon makes a read-only, accessible web page from
it: an HTML file you can copy or put on any web host, plus a preview address on
this computer. In the window, **Publish** makes or refreshes the page, **Copy
URL** copies the preview address, and **Unpublish** removes it. Nothing on the
page can change your library.

## Smart collections

A smart collection is a saved search. It always shows your library as it is
now, not as it was when you saved it.

- **View > Save Search as Smart Collection...** (**Ctrl+Shift+G**) saves the
  search in the search box, with the current sort, as a smart collection. If a
  collection is selected in the sidebar, the smart collection searches only
  that collection.
- Build Search's **Save as Smart Collection** button does the same from its
  fields.
- **Tools > Smart Collections Manager...** (**Ctrl+Alt+Shift+G**) lists them.
  **Edit...** (or **Enter**) changes one's **Name**, **Query**, **Sort** and
  **Scope collection**. **Delete** (or the **Delete** key) removes one after
  asking. Deleting a smart collection never deletes the bookmarks it found.

Smart collections appear in the sidebar starting with `[smart]`.

## Routing rules

A routing rule files new web bookmarks into a collection by their address. For
example, a rule with the keyword `bbc.co.uk` and the collection News puts every
new BBC bookmark in News.

Routing rules are in **View > Preferences...** (**Ctrl+,**), in the
**Routing Rules** section.

- **Add Rule...** asks for a **URL keyword (domain or text)** and the
  **Folder**, which is the collection to file into.
- **Edit Rule...** changes the selected rule; **Remove Rule** deletes it.
- **Move Up** and **Move Down** change the order. Rules are tried from the
  top, and the first matching keyword wins. Each keyword can be used only once.

Rules apply to web bookmarks from New Bookmark, Import and the browser
extension, when you did not choose a collection yourself. A filed bookmark
still lands in the Inbox too, and you hear "Bookmark added to Inbox and filed
in News". Files, podcasts and radio keep the collection you gave them.

Removing a rule does not move bookmarks it already filed.

## Trails

A trail is an ordered path through bookmarks, with a note at each step: a
reading list, a course, the steps of a job. The trail only points at the
bookmarks. They stay in your library and their collections as before.

Trails are listed last in the sidebar, each starting with `>` and ending with
its progress, such as `> Python basics (2/5)`.

### Making a trail

1. Choose **Tools > Trail Editor...** (**Ctrl+Alt+T**) while something other
   than a trail is selected in the sidebar.
2. Type the trail's **Title** and, if you like, a **Description**.
3. In **Bookmark to add**, arrow to a bookmark, or type part of its title.
   It starts on the bookmark selected in the main window.
4. If you like, type a note for the step in **Step note**.
5. Press **Add Step**, or **Enter**. The bookmark becomes the last step, and
   the note field clears for the next one.
6. Repeat for each step. In **Steps**, use **Up**, **Down** and **Remove**
   (or **Delete**) to arrange them.
7. Press **OK**.

You hear, for example, "Trail Python basics saved with 4 steps", and the new
trail is selected in the sidebar.

### Editing a trail

Select the trail in the sidebar, then choose **Tools > Trail Editor...**
(**Ctrl+Alt+T**), or **Trail Editor...** from the sidebar's row menu. The
editor opens on that trail, with its title, description and steps, so you can
add, reorder or remove steps. Steps you have already completed keep their
done mark. **OK** changes that trail; it does not make a new one.

### Stepping through a trail

Select the trail in the sidebar and press **Enter**. The trail window lists
its steps with their notes, and shows the note for the current step.

- **Previous** and **Next** move between steps. Your place is saved.
- **Open Current** (or **Enter** on a step) opens that step's bookmark.
- **Mark Complete** marks the step done, or not done.
- **Close** returns to the main window.

### Renaming a trail

1. Select the trail in the sidebar.
2. Press **F2**, or choose **Tools > Rename Trail...** (**Alt+Shift+F2**), or
   choose **Rename Trail...** from the sidebar's row menu.
3. Type the new name and press **Enter**.

You hear, for example, "Renamed the trail Basics to Python basics. Ctrl+Z
undoes it." A trail needs a name, and two trails cannot share one; if you try,
QuillBeacon says so and keeps the old name.

### Deleting a trail

Deleting a trail removes the path and the progress you made along it. Every
bookmark on it stays in your library and its collections, and no file or web
page is touched.

1. Select the trail in the sidebar.
2. Press **Delete**, or choose **Tools > Delete Trail...**
   (**Alt+Shift+Delete**), or choose **Delete Trail...** from the sidebar's
   row menu.
3. QuillBeacon asks, naming the trail, how many steps it has and how many
   bookmarks are kept. **Cancel** is the default, so **Enter** or **Escape**
   keeps the trail.

You hear, for example, "Deleted the trail Basics; the 2 bookmarks on it are
kept. Ctrl+Z undoes it." The sidebar moves to the next trail.

**Ctrl+Z** puts the trail back with all its steps, notes and progress.

## Listening

- **Media > Play in Player** (**Ctrl+Shift+L**) plays the selected episode or
  stream in QuillBeacon's own player. It has **Play**, back 15 seconds,
  forward 30 seconds, and **Add Time Point**, which saves a bookmark at the
  exact second you are hearing. The **Chapters** list jumps to a chapter, and
  **Ctrl+Shift+.** and **Ctrl+Shift+,** go to the next and previous chapter
  from anywhere in the player. The **Transcript** shows the episode's
  transcript when it has one.
- **Media > Play in External Player** (**Ctrl+Alt+P**) hands the item to VLC,
  mpv or your system player, with the time to resume from.
- **Tools > External Player...** (**Ctrl+Alt+Shift+X**) chooses that player,
  with a different one per kind of media if you like.

If the built-in player says "Media backend unavailable", your computer has no
media engine it can use. Play in External Player still works.

## Import and export

### Import

**File > Import...** (**Ctrl+I**) reads:

- browser bookmark files (HTML), from Chrome, Edge, Firefox and others;
- OPML, such as a podcast app's subscription list;
- M3U and PLS playlists, such as radio stations;
- CSV, JSON and plain text, one address per line.

Bookmarks you already have are skipped. When it finishes you hear how many it
imported and how many duplicates it skipped. Routing rules apply to what it
brings in.

### Export

**File > Export...** (**Ctrl+E**) asks for a format, then where to save:
**JSON archive**, **HTML bookmarks** (which browsers can import), **Markdown**,
**CSV**, **OPML**, **M3U** or **Plain text**. You hear the format, the file
name and its folder when it is written. Your library is never locked in.

## Sync

Sync keeps your library the same on your own computers. It is off until you
turn it on, and your library is encrypted with a passphrase only you know
before it leaves your computer.

- **Sync > Sync Settings...** (**Ctrl+F9**) chooses how to sync (a folder you
  already trust, such as OneDrive or Dropbox, or a QuillSync server), unlocks
  the vault, and pairs another device. You unlock it with your passphrase each
  time you start QuillBeacon.
- **Sync > Sync Now** (**F9**) sends and fetches changes.
- **Sync > Sync History...** (**Shift+F9**) shows what synced, lets you choose
  between two versions of something changed on two computers, and rolls back
  to an earlier snapshot.
- **Sync > Auto Sync...** (**Ctrl+Shift+F9**) syncs on a timer: every 5, 15
  or 30 minutes, or every hour. It is off by default.

Something you trash on one computer goes to the Trash on the others, where you
can restore it.

Everything about sync, step by step, is in
[QuillSync and QuillBeacon](USER-GUIDE-QuillSync.html).

## Assist and AI

The **Assist** menu starts with three helpers that run on your computer and
call no AI service:

- **Assist > Suggest Tags** (**Ctrl+Shift+T**) suggests tags for the selected
  bookmark from its text.
- **Assist > Suggest Relationships** (**Ctrl+Shift+K**) suggests related
  bookmarks that share tags, collections or a website.
- **Assist > Summarize Note** (**Ctrl+Shift+M**) gives a short summary of a
  long note.

They only run when you ask, and never change your library on their own.

Below them are the AI commands every QuillVille app shares. None of them sends
anything until you choose it.

- **Assist > Ask...** (**Ctrl+6**) asks the AI about what is in front of you.
- **Assist > Describe a Saved Picture (needs a connection that sees)...**
  (**Ctrl+F5**) describes the selected bookmark's picture.
- **Assist > Describe from Camera (needs a connection that sees)...**
  (**Ctrl+Alt+C**) describes what you hold up to the camera, after asking
  every time.
- **Assist > Organize What I Saved (needs an AI that runs tasks)...**
  (**Ctrl+3**) asks the AI to suggest how to organize your library.
- **Assist > Which AI Am I Using** (**Ctrl+8**) says which AI is in use.
- **Assist > Choose Your AI...** (**Ctrl+4**) chooses it.
- **Assist > Accounts and Usage** has **Use My Own AI Key...** (**Alt+F2**),
  **Use My ChatGPT Subscription...** (**Alt+F5**), **AI Usage...**
  (**Ctrl+Alt+Shift+F2**) and **Privacy Agreement...**
  (**Ctrl+Alt+Shift+K**).

What each AI command sends, and when it asks first, is described in
[QuillSync and QuillBeacon, "AI, if you want it"](USER-GUIDE-QuillSync.html#ai-if-you-want-it).

### AI task notifications

When you start an AI task or ask the AI something and then go to another program, QuillBeacon can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open **Choose Your AI** in the AI menu and choose a level in **Notify me about AI tasks**. Your choice is saved at once.

What to expect:

- A notification appears only while QuillBeacon is in the background. When QuillBeacon is in front, it tells you the usual way instead.
- QuillBeacon never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

## Scribe for Documents

Scribe for Documents, a service from Pneuma Solutions, turns scanned and badly
made documents into accessible ones. QuillBeacon keeps places in what Scribe
made, under **Scribe Documents** in the sidebar. The commands are in
**Tools > Scribe for Documents**:

- **Add Documents in My Scribe Account as Places** (**Alt+Shift+F6**)
- **Conversions on This Computer...** (**Alt+Shift+F7**)
- **Documents in My Scribe Account...** (**Alt+Shift+F8**)
- **Scribe Status** (**Alt+Shift+F9**)
- **Repeat Last Scribe Message** (**Alt+Shift+F10**)
- **Scribe for Documents Options...** (**Alt+Shift+F11**)

The details are in
[QuillSync and QuillBeacon, "Places in Scribe for Documents results"](USER-GUIDE-QuillSync.html#places-in-scribe-for-documents-results).

## Settings

### Preferences

**View > Preferences...** (**Ctrl+,**) gathers QuillBeacon's settings in one
window. The list on the left chooses a section, and its settings appear beside
it. Type in **Find a setting** at the top to go straight to one.

- **Accessibility**: announcement verbosity, high contrast, text scale and
  reduced motion.
- **Sync**: a summary of how sync is set up, the auto-sync interval, and
  buttons for **Sync Settings...** and **Sync Now**.
- **Capture Bridge**: whether the bridge is running, its address and its
  token, with **Copy Token**.
- **Published Pages**: the collections you have published, with **Unpublish
  Selected**.
- **Routing Rules**: see [Routing rules](#routing-rules).

**Apply** saves the settings you changed and closes the window. **Cancel**
closes it without saving them. Routing rules, and the buttons that act at once
(such as Sync Now), take effect immediately.

### Accessibility Settings

**View > Accessibility Settings...** (**Ctrl+Shift+,**) opens the same four
accessibility settings on their own:

- **Announcement verbosity**: minimal, normal or verbose. Minimal says the
  least; verbose adds detail such as the capture bridge starting. A failure
  is announced at every level. Braille, sounds and which messages interrupt
  speech follow the announcement settings shared by the QuillVille apps.
- **High contrast**
- **Text scale**
- **Reduced motion**

### Sounds

- **Tools > App Sounds** (**Alt+Shift+M**) turns QuillBeacon's sounds off and
  on.
- **Tools > App Sounds Play On...** (**Ctrl+Alt+S**) chooses the device they
  play on.

### The system tray and the Status Center

Minimizing QuillBeacon sends it to the system tray. The tray icon's menu can
show or hide the window, open Quick Capture, sync now, open the Status Center,
and exit.

**Tools > Status Center...** (**Ctrl+Alt+I**) shows the capture bridge, sync,
the vault, and your library's size, Trash and Needs Attention counts at a
glance. **Refresh** updates it.

### Where your library is kept

Your library and settings are in the `QuillBeacon` folder in your Windows
application data folder (`%APPDATA%\QuillBeacon`). The portable copy keeps them
in its own `data` folder instead.

## Moving to a new computer

On the old computer, choose **File > Back Up Family Settings...**
(Ctrl+Shift+F10). Choose a folder and a name, and save. The file is one
ordinary zip with the settings of every QUILL app on the computer, QuillBeacon's preferences
among them. Copy it to the new computer by memory stick, email or a cloud folder.

On the new computer, install QuillBeacon, choose **File > Restore Family
Settings...** (Ctrl+Shift+F11) and pick the file. If another QUILL app is
open, QuillBeacon names it and asks you to close it first, and nothing is
changed. Otherwise it says which apps' settings the backup has and asks whether
to restore them; No is the default. Even after Yes nothing is written yet: close
QuillBeacon, and the settings are put back the next time a QUILL app
starts while no other QUILL app is open. That app tells you what it restored.

The same two commands, and the same file, are in every other QUILL app and in
QuillVille's Tools menu, so a backup made in any of them restores here.

Your library is not in the file. Use **File > Export...** (Ctrl+E), turn on sync on
both computers, or copy the whole `QuillBeacon` folder by hand; the backup names it.
The snapshots in **Sync > Sync History...** are something else: copies of your
library, kept on this computer, for rolling back a sync.

Caches, logs, recordings and downloads stay behind. So do passwords, keys and
sign-ins: Windows protects them for the old computer only, so you sign in again
on the new one. The whole story, with where each app keeps its data, is on the
website: [Moving to a new computer](https://www.quillforall.org/moving-to-a-new-computer.html).

## Getting help

- **F1** anywhere tells you what the window is for and what the control you
  are on does.
- **Help > Family News...** (**Ctrl+Alt+PageDown**) lists the QUILL family's
  news and notices for QuillBeacon. Every QUILL app has it on the same key.
- **Help > User Guide** (**Shift+F1**) opens this guide.
- **Help > What's New** (**Ctrl+Shift+F1**) opens what is new in the version
  you have, in your browser. When there is no page for your version, it asks
  whether to open the full changelog instead.
- **Help > Changelog** (**Alt+Shift+F12**) opens the full list of changes,
  every version, newest first.
- **Help > Get Help from Support...** (**Ctrl+Alt+F2**) writes to the people
  who make QuillBeacon about a problem, a question or an idea. You can also
  write to support@community-access.org.
- **Help > Check for Updates...** (**Ctrl+Alt+U**) checks for a newer version.
- **Help > Release Channel...** chooses whether you get test versions. It has
  no key of its own: press **Alt+H**, then **N**.
- **Help > About** (**Alt+F1**) shows the version.

### The Command Palette

**View > Command Palette** (**Ctrl+Shift+P**) lists QuillBeacon's commands by
name, each with its key. Type part of a name, such as "export" or "trail",
press **Down** to move through what matches, and **Enter** to run one.
**Escape** closes it.

## Keyboard reference

Every command on QuillBeacon's menus, with its key. The keys work in the main
window. Keys cannot be changed in this version.

### File

| Command | Key |
|---|---|
| File > New Bookmark | Ctrl+N |
| File > Import... | Ctrl+I |
| File > Export... | Ctrl+E |
| File > Back Up Family Settings... | Ctrl+Shift+F10 |
| File > Restore Family Settings... | Ctrl+Shift+F11 |
| File > Exit | Ctrl+Q |

### Edit

| Command | Key |
|---|---|
| Edit > Open | Enter |
| Edit > Trash | Delete |
| Edit > Restore | Shift+Delete |
| Edit > Archive | Ctrl+Shift+A |
| Edit > Toggle Favorite | Ctrl+D |
| Edit > Add to Collection... | Ctrl+L |
| Edit > Attachments... | Ctrl+Shift+E |
| Edit > Undo | Ctrl+Z |
| Edit > Bulk Trash Selected | Ctrl+Shift+Y |
| Edit > Bulk Archive Selected | Ctrl+Shift+H |
| Edit > Bulk Restore Selected | Ctrl+Shift+U |
| Edit > Bulk Toggle Favorite | Ctrl+Shift+D |
| Edit > Bulk Add Tag... | Ctrl+Shift+J |
| Edit > Bulk Remove Tag... | Ctrl+Shift+V |
| Edit > Bulk Add to Collection... | Ctrl+Shift+O |
| Edit > Bulk Delete Selected | Ctrl+Shift+Delete |
| Edit > Find Duplicates | Ctrl+Alt+D |

### View

| Command | Key |
|---|---|
| View > Search | Ctrl+F |
| View > Build Search... | Ctrl+Shift+F |
| View > Save Search as Smart Collection... | Ctrl+Shift+G |
| View > Command Palette | Ctrl+Shift+P |
| View > Accessibility Settings... | Ctrl+Shift+, |
| View > Preferences... | Ctrl+, |
| View > Where Am I? | Ctrl+F1 |
| View > Next Pane | F6 |

### Media

| Command | Key |
|---|---|
| Media > Subscribe to Podcast... | Ctrl+Shift+S |
| Media > Refresh Feeds | Ctrl+Shift+R |
| Media > Play in Player | Ctrl+Shift+L |
| Media > Play in External Player | Ctrl+Alt+P |
| Media > Add Radio Station... | Ctrl+Alt+R |
| Media > Add Radio Program... | Ctrl+Alt+G |

### Tools

| Command | Key |
|---|---|
| Tools > Capture Bridge... | Ctrl+Shift+B |
| Tools > Collection Editor... | Ctrl+Shift+C |
| Tools > Delete Collection... | Alt+Delete |
| Tools > Trail Editor... | Ctrl+Alt+T |
| Tools > Rename Trail... | Alt+Shift+F2 |
| Tools > Delete Trail... | Alt+Shift+Delete |
| Tools > Smart Collections Manager... | Ctrl+Alt+Shift+G |
| Tools > Review Location Repair... | Ctrl+Alt+Shift+H |
| Tools > Revalidate Health... | Ctrl+Alt+H |
| Tools > Publish Collection... | Ctrl+Shift+W |
| Tools > External Player... | Ctrl+Alt+Shift+X |
| Tools > Status Center... | Ctrl+Alt+I |
| Tools > Scribe for Documents > Add Documents in My Scribe Account as Places | Alt+Shift+F6 |
| Tools > Scribe for Documents > Conversions on This Computer... | Alt+Shift+F7 |
| Tools > Scribe for Documents > Documents in My Scribe Account... | Alt+Shift+F8 |
| Tools > Scribe for Documents > Scribe Status | Alt+Shift+F9 |
| Tools > Scribe for Documents > Repeat Last Scribe Message | Alt+Shift+F10 |
| Tools > Scribe for Documents > Scribe for Documents Options... | Alt+Shift+F11 |
| Tools > App Sounds | Alt+Shift+M |
| Tools > App Sounds Play On... | Ctrl+Alt+S |

### Sync

| Command | Key |
|---|---|
| Sync > Sync Settings... | Ctrl+F9 |
| Sync > Sync Now | F9 |
| Sync > Sync History... | Shift+F9 |
| Sync > Auto Sync... | Ctrl+Shift+F9 |

### Assist

| Command | Key |
|---|---|
| Assist > Suggest Tags | Ctrl+Shift+T |
| Assist > Suggest Relationships | Ctrl+Shift+K |
| Assist > Summarize Note | Ctrl+Shift+M |
| Assist > Ask... | Ctrl+6 |
| Assist > Describe a Saved Picture (needs a connection that sees)... | Ctrl+F5 |
| Assist > Describe from Camera (needs a connection that sees)... | Ctrl+Alt+C |
| Assist > Organize What I Saved (needs an AI that runs tasks)... | Ctrl+3 |
| Assist > Which AI Am I Using | Ctrl+8 |
| Assist > Choose Your AI... | Ctrl+4 |
| Assist > Accounts and Usage > Use My Own AI Key... | Alt+F2 |
| Assist > Accounts and Usage > Use My ChatGPT Subscription... | Alt+F5 |
| Assist > Accounts and Usage > AI Usage... | Ctrl+Alt+Shift+F2 |
| Assist > Accounts and Usage > Privacy Agreement... | Ctrl+Alt+Shift+K |

### Help

| Command | Key |
|---|---|
| Help > Family News... | Ctrl+Alt+PageDown |
| Help > User Guide | Shift+F1 |
| Help > Get Help from Support... | Ctrl+Alt+F2 |
| Help > What's New | Ctrl+Shift+F1 |
| Help > Changelog | Alt+Shift+F12 |
| Help > Check for Updates... | Ctrl+Alt+U |
| Help > About | Alt+F1 |

### Keys in the sidebar

| Key | What it does |
|---|---|
| Up and Down | Choose a destination; the bookmark list follows |
| Enter | Move into its bookmarks, or open a trail |
| F2 | Edit a collection, or rename a trail |
| Delete | Delete a collection or a trail, after asking |
| Applications, or Shift+F10 | The row's menu |

### Keys in the bookmark list

| Key | What it does |
|---|---|
| Enter | Open the bookmark |
| Delete | Move it to the Trash |
| F2 | Rename it |
| Ctrl+Space, or Shift with the arrows | Select several bookmarks |
| Applications, or Shift+F10 | The bookmark's menu |

### Keys in the search box

| Key | What it does |
|---|---|
| Down, or Enter | Move to the first result |
| Escape | Clear the search |

## Troubleshooting

**I pressed Delete in the sidebar and was asked about a collection or a
trail.** That is right: Delete on the sidebar deletes the collection or trail
you are on, after asking. To trash a bookmark, go to the bookmark list first
(**F6**). Cancel is the default, so pressing Enter or Escape keeps everything.

**I deleted something by mistake.** Press **Ctrl+Z** straight away. Undo
brings back a deleted collection, trail or bookmark, and takes back a bulk
command, as long as QuillBeacon has not been closed since.

**A bookmark I expect is missing from Home or Recent.** Home shows only the
last 7 days and Recent the last 30 days of opening. Look in **All Bookmarks**,
or search with a time such as `opened:last90days`.

**A search finds nothing.** Check the filters: a type is written as one word,
such as `type:episode`, a time is written as one word, such as
`added:thisweek`, and a collection name with spaces needs quotes,
such as `collection:"Title II"`. **Escape** clears the search. If a
destination other than All Bookmarks is selected, the search looks only
there.

**The built-in player says "Media backend unavailable".** Use **Media > Play
in External Player** (**Ctrl+Alt+P**), and choose the player with **Tools >
External Player...**.

**The browser extension cannot reach QuillBeacon.** QuillBeacon must be
running. Check **Tools > Status Center...** (**Ctrl+Alt+I**) to see whether
the capture bridge is running, and copy the token again from **Tools >
Capture Bridge...** (**Ctrl+Shift+B**).

**A Ctrl+Alt key types a letter, or runs a command, in the search box.** On
keyboard layouts where the right Alt key types accented letters, a Ctrl+Alt
key may run its command instead of typing the letter. The menus always work.

**The User Guide is not found.** The Documentation
component was not installed. Run the installer again and include it.

**Something else is wrong.** Press **F1** on the control you are stuck on, then
**Help > Get Help from Support...** (**Ctrl+Alt+F2**) if you still need a
hand.

## Privacy

Your library lives on your computer. QuillBeacon has no account and sends
nothing anywhere unless you ask.

- **Sync** is off until you turn it on, and encrypts your library with your
  passphrase before it leaves your computer.
- **The capture bridge** listens only on this computer and needs a token.
- **Published pages** are previewed on this computer only. The HTML file goes
  wherever you choose to put it.
- **The internet is used only when you ask**: subscribing to or refreshing a
  podcast, playing something online, checking web links after you confirm,
  syncing to a server, or an AI or Scribe command.
- **Attachments** stay on your computer.
- The **Assist** helpers above the separator run on your computer and call no
  AI service.
