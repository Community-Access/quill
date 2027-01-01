# Quill Beacon 0.1 Release Notes

Version 0.1.0 (build 2), the first public release.

You were halfway down a long article last Tuesday, at the heading about
winter tyres, when the kettle boiled. You saved the page. Today the bookmark
takes you to the top of the article, and the heading you wanted is somewhere
in a wall of text you now have to search through all over again.

Quill Beacon exists for that moment. A normal bookmark remembers an address.
Quill Beacon also remembers where you were inside it: a heading on a web
page, a passage you selected, a moment in a podcast, a radio station, a file
or a folder. It keeps the reason you saved it, in your own words, and gets you
back there in seconds.

It is for anyone who saves more than they can find again, and it was built
for screen readers and the keyboard from the start. Nothing needs a mouse, and
nothing needs drag and drop.

## Start here

Quill Beacon 0.1 is early. What is missing is listed under "Known limitations"
near the end.

If you read nothing else, these five steps will get you going.

1. Open Quill Beacon. The window has three panes: Destinations, the bookmarks
   list, and Details. **F6** moves between them. While your library is
   empty, it opens on a line called **Getting started**, which reads: "No
   bookmarks yet. New Bookmark (Ctrl+N) saves one, or Import (Ctrl+I) brings
   bookmarks or subscriptions in."
2. Press **Ctrl+N** for **New Bookmark**, and save a page or a file.
3. Press **Ctrl+F** to search. Type a word, then press Down to reach the
   results. **Enter** opens the one you are on.
4. Press **Ctrl+F1** for **Where Am I?** whenever you want to know where
   you are.
5. Press **F1** on anything you are unsure of. It tells you what the window is
   for and what that control does.

## Getting Quill Beacon

There are two downloads, and you only need one. Both run on Windows 10 and
Windows 11.

- **Quill-Beacon-Setup-Shared-0.1.0.exe** is the installer, and the one we
  recommend. It installs the shared QuillVille runtime if the computer does
  not already have it, then Quill Beacon, with a Start menu entry and an
  uninstaller. Its Documentation component adds the user guide and these
  notes.
- **Quill-Beacon-Portable-0.1.0.zip** can be unpacked anywhere. It keeps your
  library, captures and settings in its own `data` folder next to the app.

Quill Beacon handles each monitor's display scaling itself, so text stays
sharp at 125, 150 and 200 percent and on a desk with monitors scaled
differently, and windows and list columns keep their proportions.

## Save the exact place

Save a web page, a file, a folder, a podcast episode or a radio station, and
add a note, tags and collections as you go. The note is where the "why" lives,
and it is searchable later, so a line like "the bit about winter tyres" is
often all you need to find your way back.

Places move and break over time. When one does, Quill Beacon never quietly
swaps it for a guess. **Tools > Review Location Repair...** (Ctrl+Alt+Shift+H)
shows the old place beside a proposed fix, and you decide whether to accept
it, keep the old one, or mark it broken for later.

### Save from your browser

Most places start in a browser, so Quill Beacon has browser extensions for
Chrome, Edge and Firefox. They can save the whole page, the text you selected,
a link, the nearest heading, or the moment in a video or audio you are
playing. To connect one, choose **Tools > Capture Bridge...** (Ctrl+Shift+B)
and copy the token it shows into the extension's Options. If Quill Beacon is
not running, the extension says so and saves nothing, so a capture is never
silently lost.

## Find it again

Saving is only half the job, and search is where Quill Beacon earns its keep.
Search covers titles, notes, tags and the text you saved. Type plain words, or
narrow things down with filters such as `tag:research`, `type:episode`,
`collection:`, `domain:`, `has:note` or `not:archived`. If you would rather
not remember the filter words, **View > Build Search...** (Ctrl+Shift+F)
builds the same kind of search from fields instead.

You can search by time, too, which is often how memory works: "something I
saved this week". Try `added:thisweek`, `opened:yesterday`,
`added:before:2026`, or `opened:never` for everything you saved and have not
opened yet. `heading:` looks only at the heading a place was saved under,
`show:` finds a podcast and its episodes, and `has:transcript` finds what has
a transcript.

A search you run often can become a place of its own. **View > Save Search as
Smart Collection...** (Ctrl+Shift+G) keeps it as a live collection in the
sidebar that always shows your library as it is now. **Tools > Smart
Collections Manager...** (Ctrl+Alt+Shift+G) renames or deletes them, and
deleting one never deletes the bookmarks it found.

When the same place has been saved twice, **Edit > Find Duplicates**
(Ctrl+Alt+D) lists the saved items that point at it.

## Organize your library

The sidebar already holds Inbox, Recent, Favorites, Listen Later, Podcasts,
Radio, Needs Attention, Archive and Trash. On top of those, you can build your
own structure in two ways.

**Collections** are groups of bookmarks, such as "Recipes" or "Tax year".
**Routing rules**, in Preferences, file new bookmarks into them for you. Edit
one with **Tools > Collection Editor...** (Ctrl+Shift+C). **Tools > Delete
Collection...** (Alt+Delete) removes only the grouping: every bookmark in it
stays in your library, and Ctrl+Z brings the collection back.

**Trails** are ordered paths through saved items, each step with its own note,
for when the order matters: a course, a research path, or the five pages you
want a friend to read in sequence. Create one with **Tools > Trail Editor...**
(Ctrl+Alt+T). In the sidebar a trail shows its progress, and you can step
through it and mark steps done. A trail holds as many steps as you like, from
anywhere in your library. **Tools > Rename Trail...** (Alt+Shift+F2) and
**Tools > Delete Trail...** (Alt+Shift+Delete) look after it later, and
deleting a trail keeps every bookmark on it.

A few more tools round this out. **Edit > Attachments...** (Ctrl+Shift+E)
pins a file, a link or a note to a saved item. When you select several
bookmarks, with Shift and the arrow keys or with Ctrl+Space, the bulk commands
on the Edit menu act on all of them at once: trash, archive, restore,
favorite, add or remove a tag, add to a collection, or delete. And **Edit >
Undo** (Ctrl+Z) reverses the last change. A bulk command comes back as one
step, even a permanent delete.

## Podcasts and radio

Some of the places worth saving are things you listen to. **Media > Subscribe
to Podcast...** (Ctrl+Shift+S) follows a show, and **Media > Refresh Feeds**
(Ctrl+Shift+R) brings in its newest episodes.

To listen, **Media > Play in Player** (Ctrl+Shift+L) plays an episode in the
built-in player, where you can save the exact second you want to come back
to. If you prefer your own player, **Media > Play in External Player**
(Ctrl+Alt+P) hands the item to VLC, mpv or your system player, together with
the time to resume from. **Tools > External Player...** (Ctrl+Alt+Shift+X)
chooses which one.

For radio, **Media > Add Radio Station...** (Ctrl+Alt+R) saves a station
along with backup stream addresses, and **Media > Add Radio Program...**
(Ctrl+Alt+G) saves a single show, with its host and air time.

## Keep links healthy

The web changes underneath your bookmarks. **Tools > Revalidate Health...**
(Ctrl+Alt+H) checks whether saved places are still there. Files are checked
on your own disk. Web links are checked over the internet, and only after you
confirm. Anything broken goes to Needs Attention, where Review Location Repair
can help you put it right.

## Bring your bookmarks in, and take them out

Your library is never locked in. **File > Import...** (Ctrl+I) reads browser
bookmark files (HTML), OPML, M3U and PLS playlists, CSV, JSON and plain text.
**File > Export...** (Ctrl+E) writes JSON, HTML, Markdown, CSV, OPML, M3U or
plain text.

## Share a collection as a web page

Sometimes a collection is worth showing to someone else. Select it in the
sidebar, then choose **Tools > Publish Collection...** (Ctrl+Shift+W). Quill
Beacon makes a read-only, accessible web page from it: an HTML file you can
copy or host anywhere, plus a preview on this computer. Nothing on the page
can change your library.

## Help when you ask for it

The Assist menu starts with three small helpers that work entirely on your
computer, with no AI service and no internet. **Suggest Tags** (Ctrl+Shift+T)
proposes tags from a bookmark's text, **Suggest Relationships**
(Ctrl+Shift+K) points out other saved items that share its tags, collections
or website, and **Summarize Note** (Ctrl+Shift+M) gives you the gist of a long
note. They only run when you ask, and they never change your library on their
own.

### AI, only if you want it

Below those helpers, the Assist menu has AI commands you can use or ignore.
They use the AI you pick with **Choose Your AI...** (Ctrl+4), and **Which AI
Am I Using** (Ctrl+8) tells you which one that is.

- **Ask...** (Ctrl+6) answers a question about the selected bookmark or about
  your current search.
- **Describe a Saved Picture...** (Ctrl+F5) first reads the words in a saved
  picture on your computer, then asks your AI to describe it.
- **Describe from Camera...** (Ctrl+Alt+C) reads a letter, a label or a
  packet you hold up to the camera. It asks you every time before the camera
  turns on, and keeps nothing unless you save it.
- **Organize What I Saved...** (Ctrl+3) takes a request in your own words,
  such as "tag everything about knitting and put it in a Crafts collection",
  and shows each change it proposes. Nothing changes until you press Apply,
  and each change can be undone with Ctrl+Z.

None of these runs on its own, and Safe Mode turns all of them off. If you would
like a Windows notification when an AI task needs you or has finished, choose a
level in Choose Your AI. It is off at first.

### Places in Scribe for Documents files

If you use Scribe for Documents, a paid service from Pneuma Solutions, Quill Beacon
can keep places in the documents it makes for you. **Tools > Scribe for Documents >
Add Documents in My Scribe Account as Places** (Alt+Shift+F6) adds your whole Scribe
library. If a file is gone, Quill Beacon can offer to download it again.

## Sync between your own computers

Sync is off until you turn it on. Open **Sync > Sync Settings...** (Ctrl+F9)
and choose a folder you already trust, such as OneDrive, Dropbox or a shared
drive. Before anything is written there, your library is encrypted with a
passphrase only you know.

From then on, **Sync > Sync Now** (F9) sends and fetches changes, and **Sync >
Auto Sync...** (Ctrl+Shift+F9) can do it on a timer, which is off by default.
**Sync > Sync History...** (Shift+F9) shows what synced and lets you roll
back, and if the same note changed on two computers, you choose which version
to keep. To add a second computer, use **Pair Device** in Sync Settings, then
unlock it there with the same passphrase. You unlock sync with your passphrase each
time you start Quill Beacon. Something you trash on one computer
goes to the Trash on the others, where you can still restore it.

## Make it yours

**View > Preferences...** (Ctrl+Comma) brings accessibility, sync, the capture
bridge and published pages together in one window. **View > Accessibility
Settings...** (Ctrl+Shift+Comma) sets how much Quill Beacon says, high
contrast, text size and reduced motion. Quill Beacon speaks through your
screen reader and writes the same words to a braille display.

For sounds, **Tools > App Sounds Play On...** (Ctrl+Alt+S) chooses where Quill
Beacon's sounds play, and **Alt+Shift+M** turns them off and back on.

Minimizing the window sends Quill Beacon to the system tray, where its icon
can show the window, start a quick capture, sync, open the Status Center, and
exit. **Tools > Status Center...** (Ctrl+Alt+I) shows the capture bridge, sync
and library health at a glance.

**Help > User Guide** (Shift+F1) opens Quill Beacon's own guide, from your
first bookmark to every menu command and its key. **Help > What's New**
(Ctrl+Shift+F1) opens the short version of these notes, and **Help > Changelog**
(Alt+Shift+F12) lists every change. **Help > Check for Updates...** (Ctrl+Alt+U) looks for
a newer version.

## Essential keys

Every command is on a menu, and every menu command shows its key. These keys
work in the main window.

| Key | Command |
|---|---|
| Ctrl+N | File > New Bookmark |
| Enter | Edit > Open |
| Delete | Edit > Trash |
| Shift+Delete | Edit > Restore |
| F2 | Rename the selected bookmark (in the list) |
| Ctrl+D | Edit > Toggle Favorite |
| Ctrl+L | Edit > Add to Collection... |
| Ctrl+Shift+A | Edit > Archive |
| Ctrl+Z | Edit > Undo |
| Ctrl+Space or Shift+arrows | Select several bookmarks (in the list) |
| Ctrl+F | View > Search |
| Ctrl+Shift+F | View > Build Search... |
| Ctrl+Shift+P | View > Command Palette |
| Ctrl+F1 | View > Where Am I? |
| F6 | View > Next Pane |
| F1 | Help for this window and the control you are on |
| F9 | Sync > Sync Now |
| Ctrl+F9 | Sync > Sync Settings... |
| Ctrl+Alt+F2 | Help > Get Help from Support... |
| Ctrl+Q | File > Exit |

The Command Palette lists commands by name with their keys. Type part of a
name, such as "export", and press Enter.

## Privacy

Your library lives on your computer. Quill Beacon has no account and sends
nothing anywhere by default.

- **Sync** is off until you turn it on. When it is on, your library is
  encrypted with your passphrase before it leaves your computer.
- **The capture bridge** starts with the app so your browser extension can
  reach it. It listens only on this computer and needs the token.
- **Published pages** are previewed on this computer only. The HTML file goes
  wherever you choose to put it.
- **The internet is used only when you ask**: subscribing to or refreshing a
  podcast, playing something online, checking web links in Revalidate Health
  after you confirm, or syncing to a server.
- **Attachments** stay on your computer. They are not synced.
- **Assist's** Suggest Tags, Suggest Relationships and Summarize Note run on
  your computer and call no AI service. Its AI commands run only when you
  choose one, and send only what you asked about to the AI you picked in
  Choose Your AI.

## Known limitations

This is a 0.1 release, so please be patient with the edges. Here is what we
know about.

- **The browser extensions are not in these downloads**, and they are not in
  any browser's store yet. For now they are loaded by hand in the browser's
  developer mode.
- **There is no hosted sync service yet.** Sync through a folder works today.
  Sync Settings can also sign in to a QuillSync server by email link, but no
  public server is offered in this release.
- **Quill Beacon does not yet connect to QUILL, Quill Radio or Quill Cast.**
  Saving a place from inside those apps, and opening a saved place back in
  them, are planned.
- **There is no phone app.**
- **Keys cannot be changed yet.** They work in the main window, not inside
  dialogs.
- **Ctrl+Alt keys and the right Alt key.** On keyboard layouts where the right
  Alt key types accented letters, a Ctrl+Alt key may run its command instead
  of typing the letter while the search box has focus. The menus always work.
- **The built-in player needs a media engine.** If none is available, it says
  "media backend unavailable", and Play in External Player still works.
- **Search matches words, not meaning.** Smarter search is not included.

## Getting help

Press F1 on any window or control. For anything else, choose **Help > Get
Help from Support...** (Ctrl+Alt+F2), or write to
support@community-access.org.
