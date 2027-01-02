# QuillBeacon changelog

## 0.1.0 (not yet released)

- **Back Up and Restore Family Settings in the File menu.** File > Back Up
  Family Settings... (Ctrl+Shift+F10) saves one zip with the settings of every
  QUILL app on this computer, for moving to a new one. File > Restore Family
  Settings... (Ctrl+Shift+F11) reads one back: it says which apps it changes,
  asks you to close any other QUILL app, and writes nothing until you say Yes
  and a QUILL app next starts. Passwords and keys are never in the file.
  Your library is not in it either; the snapshots in Sync History work as before.

- **OK instead of Save.** A window that keeps your changes and closes now ends in
  **OK** and **Cancel**, in every QUILL app. Save is for windows that stay open.
- **The installer asks first.** It shows the license, and lets you choose the
  documentation and a desktop icon.
- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and QuillBeacon never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

- **Announcements follow your QuillVille settings** (2026-12-25). QuillBeacon now uses the announcement settings the rest of the family shares: whether messages go to your braille display, the braille style, sounds, and which messages may interrupt speech. A change made in another app applies without restarting QuillBeacon. The same message sent twice within a second is spoken once, a quick run of messages settles on the braille display instead of flashing past, and a sound is heard before the words it confirms. A failure, such as a search or sync that did not work, is always announced, whatever the verbosity, and stays on the braille display.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while QuillBeacon is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart QuillBeacon. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and QuillBeacon cannot reach it, Notifications says so once, and QuillBeacon still never starts a second voice over your screen reader.

- **F1 answers for every control** (2026-12-23). All 142 controls in QuillBeacon's windows have F1 help of their own, including Favorite, Has note, High contrast, Reduced motion, the attachment kinds and the sync transports. F1 reads the help for the control you are on first, then what the window is for.

- **Every control has its own access key** (2026-12-23). Where two controls shared a letter, pressing it only moved between them. Quick Capture: Tags is Alt+G. Build Search: Tag is Alt+G and Excludes words is Alt+X. Collection Editor: Sharing is Alt+H. Radio Program: Station is Alt+A and Start time is Alt+T. Preferences: Auto-sync interval is Alt+Y, Token is Alt+K and Copy Token is Alt+O. Sync Settings: Unlock is Alt+L and Pair Device is Alt+A.

- **Menus give their window IDs back** (2026-12-24). Earlier builds could run out of window IDs during a long session and show "Out of window IDs".

- **Every sidebar destination shows what its name says** (2026-12-14). Home lists the bookmarks you saved or opened in the last 7 days; Collections, those in any collection; Smart Collections, those any smart collection finds; Listen Later, the Listen Later collection; Podcasts, podcast shows, episodes and chapters; Radio, stations, streams and programs; and Recent, what you opened in the last 30 days. Archive now lists the bookmarks you archived; before, it listed everything else, and the other seven showed the whole library. Choosing a destination says how many bookmarks it holds, once.

- **The Trail Editor adds any bookmark, and edits the trail you chose** (2026-12-14). A Bookmark to add box lists your whole library (type part of a title to jump to one) beside Add Step, Up, Down and Remove, so a trail can have as many steps as you like; before, it could only add the bookmark that was selected when it opened. Trail Editor on a trail in the sidebar, or with one selected, opens that trail to change it, keeping completed steps; before, it always made a new trail.

- **Searching by date, heading, show and transcript** (2026-12-14). `added:`, `modified:` and `opened:` take today, yesterday, thisweek, lastweek, thismonth, lastmonth, last30days, a day such as 2026-03-14, a month or a year, or `before:` or `after:` one of those, as in `added:before:2026`; `opened:never` finds what you have not opened. `heading:` searches only the heading a place was saved under, `show:` finds a podcast show and its episodes, `has:transcript` finds bookmarks with a transcript, and `archived` finds archived bookmarks. Types take short names such as `type:episode`, the search box's own example, which used to find nothing. Before, all of these were searched as ordinary words.

- **A user guide, and Help > User Guide** (Shift+F1, 2026-12-14). QuillBeacon has a guide of its own at last: getting started, saving and finding bookmarks, collections, smart collections, routing rules, trails, listening, import and export, sync, settings, troubleshooting, and every menu command with its key. Help > User Guide opens it in your browser; it is also in the docs folder as HTML and EPUB.

- **Rename Trail and Delete Trail** (Tools > Rename Trail, Alt+Shift+F2, and Tools > Delete Trail, Alt+Shift+Delete; F2 or Delete on a trail in the sidebar; or its row menu, 2026-12-14). Rename asks for the new name, starting on the old one, and refuses an empty name or one another trail already has. Delete asks first, with Cancel as the default, and says what happens: the trail's steps and progress go, but every bookmark on it stays in your library and its collections, and no file or web page is touched. Afterwards the sidebar moves to the next trail and you hear, for example, "Deleted the trail Basics; the 2 bookmarks on it are kept." Ctrl+Z puts the trail back with its steps, notes and progress, or takes a rename back. Before this, a trail could only be created.

- **Enter in the search box goes to the results** (2026-12-14). Pressed in the search box, Enter moves to the first result, or says there are none; before, it opened whichever bookmark was selected in the list. Enter on the AI line opens Choose Your AI and Enter on the New Collection button presses it, as they promise. Choosing Edit > Open from the menu or the Command Palette still opens the selected bookmark.

- **Delete, Shift+Delete and Ctrl+Z edit the search box** (2026-12-14). Pressed in the search box or any other text field, Delete removes the selection or the next letter, Shift+Delete cuts and Ctrl+Z undoes your typing, as in any text field. Before, those keys went to the Edit menu, so Delete trashed the selected bookmark, Shift+Delete restored one and Ctrl+Z undid a library change. Choosing Trash, Restore or Undo from the Edit menu or the Command Palette still acts on the bookmark.

- **Delete Collection** (Tools > Delete Collection, Alt+Delete; Delete on a collection in the sidebar; or its row menu, 2026-12-14). You are asked first, with Cancel as the default, and told what happens: deleting a collection removes only the grouping, so every bookmark it held stays in your library and in any other collection it is in, and no file or web page is touched. The question also warns when a routing rule would make the collection again or a smart collection is limited to it. Afterwards the sidebar moves to the next collection and you hear, for example, "Deleted the collection Recipes; its 14 bookmarks are kept." Ctrl+Z puts the collection and every membership back. Built-in destinations, smart collections and trails are refused with the reason. Before this, Delete in the sidebar trashed whichever bookmark was selected in the list. Renaming a collection in the Collection Editor (F2 on it) now keeps the sidebar on it.

- **Command Palette arrows and Enter work** (2026-12-14). Down inside the list moves down instead of jumping back to the first command, and Enter in the filter runs the highlighted command.

- **Arrowing through the sidebar no longer opens trails** (2026-12-14). Arrowing onto a trail only selects it; Enter or double-click opens it, and Enter on any other destination moves to its bookmarks. F2 on a collection opens the Collection Editor.

- **Enter and Delete work in three lists** (2026-12-14). Enter edits a smart collection, opens a trail step or opens an attachment, and Delete removes a smart collection or an attachment after asking; before, only double-click did anything.

- **Context menus on the bookmark list and the sidebar** (2026-12-14). The Applications key, Shift+F10 or right-click lists the row's commands, Open first, each with its key.

- **Describe from Camera** (Ctrl+Alt+C, in the Assist menu, 2026-12-09). Hold
  a letter, a label or a packet up to the camera and hear what it says. You are
  asked every time before the camera turns on, with No as the default; you hear
  when the camera is on and when the picture is taken; a camera that does not
  start or sends no picture in time is turned off and nothing is sent; and the
  picture is kept nowhere unless you choose Save the Picture. Off in Safe Mode.

- **Health and sync say what they mean** (FUX-13, 2026-11-28). The Health column and
  Details no longer show stored codes such as "availableOffline"; they read
  "Available offline", "Online only", "Broken link" and so on, and Details says
  what the state means and what to do. When sync is on, Details also says whether
  a bookmark's latest change is synced or only on this computer. Saved libraries
  and the `health:` search are unchanged.

- **Sync History says when each snapshot was taken, and a rollback can be
  undone** (FUX-05, 2026-11-24). Snapshots were listed by file name
  ("sync_1732456789012.db"); each row now reads "Today at 2:05 PM, before a
  sync, 1.2 MB", in the list now called Past snapshots. Rolling back first
  keeps the library as it was as one more snapshot ("before a rollback"), and
  says so in the question and the result. A rollback that could not be done
  says "The library was not rolled back, and nothing in it was changed." rather
  than "Rollback failed; library reopened from current DB".

- **Read both versions of a sync conflict before choosing** (FUX-12,
  2026-11-24). Sync History shows the selected conflict below the list
  (Alt+V): this device's version, the other device's, each line that differs
  marked as removed or added, and what Use Merged keeps.

- **An empty library says how to fill it** (FUX-09, 2026-11-24). A new
  library opened on the search box over an empty list and said only "0
  results". While there is no bookmark, a **Getting started** line above the
  search box says "No bookmarks yet. New Bookmark (Ctrl+N) saves one, or
  Import (Ctrl+I) brings bookmarks or subscriptions in.", and the window
  opens with focus on it.
- **Export says where the file went** (2026-11-23). File > Export now ends
  with the format, the file and its folder, for example "Exported your library
  as HTML bookmarks to quillbeacon-export.html in Downloads.", instead of
  reading the whole path aloud. An export that could not be written says so,
  where it used to say nothing.
- **The results list stays still** (FUX-06, 2026-11-23). The list is virtual,
  so after a capture from the browser or a sync the selection used to stay on
  the old row number, which was now another beacon, while the details showed
  the first row; Delete or Rename could act on a beacon you never chose. Now
  you stay on your own beacon, with the rest of your selection, on the same
  line, and the details follow it. The result count is said when you change
  the search, the sort or the destination, not on every refill or auto-sync.
  An auto-sync that pushed and pulled nothing says nothing. A beacon a sync
  removed is said once ("... is no longer in the list."), and you land on its
  neighbour.
- **Auto-sync stays out of your way** (2026-11-24). Automatic sync used to say
  "Auto-synced. Pushed 0, pulled 0." at every interval, refresh the list you
  were reading even when nothing had changed, and run while a dialog was open.
  Now a sync that brought nothing new is written on the status bar and not
  spoken, the list is refreshed only when something arrived, and a sync
  waits for the next interval while one of Beacon's dialogs is open. A
  failure, new arrivals and conflicts are still said.
- **Places in Scribe for Documents results** (2026-11-21). A Scribe
  Documents destination lists places in what Scribe for Documents made.
  Tools > Scribe for Documents > Add Documents in My Scribe Account as Places
  (Alt+Shift+F6) makes a place for each document in your Scribe account, and
  QUILL's Next Steps can save one at a heading. A place whose file is gone
  checks your Scribe account and offers to download it again, with no pages
  used. The submenu also holds Conversions on This Computer, Documents in My Scribe Account, Scribe
  Status, Repeat Last Scribe Message and Scribe for Documents Options, on
  Alt+Shift+F7 to F11.
- **Settings survive a full disk or a crash while saving** (2026-11-20).
  Accessibility, external player, routing and sync settings, and the sync
  conflicts waiting for review, are now written to a temporary file first
  and then put in place, so a save that fails part-way leaves your previous
  settings instead of an empty file.
- **A second sound scheme: VS Code Signals** (2026-11-02). QuillBeacon plays
  the QUILL family's sound scheme, and there are now two: Ink, still the
  default, and VS Code Signals, the accessibility signal sounds from Visual
  Studio Code, used under the MIT licence. Choose in the Sound Scheme window
  of QUILL or QUILL Lite, or in QUILL's setup wizard, and QuillBeacon plays it
  from the next time it starts. Anything it has no sound for stays quiet, or
  is spoken instead.
- **AI in the Assist menu, when you want it.** The three local helpers stay
  first and still call no AI service. After them: Ask (Ctrl+6) about the
  selected beacon or your search results, Which AI Am I Using (Ctrl+8),
  Choose Your AI (Ctrl+4), and Describe a Saved Picture (Ctrl+F5), which reads
  the words in a beacon's picture on your computer first, sends the picture
  once, and offers the description as a note. QuillBeacon signs in on its own,
  as QUILL Beacon. A line at the bottom of the results pane says which AI is in
  use. Nothing runs on a timer, and Safe Mode turns it all off.
- **Organize What I Saved** (Ctrl+3, Assist menu): an AI task that searches
  your library, reads beacons, uses the local Suggest Tags, and tags beacons or
  moves them into collections. Every change is shown as text and waits for
  Apply, and Ctrl+Z undoes it. Needs GitHub Copilot or Codex.
- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Beacon does not itself expose GLOW. Its exact source, and that
  of every other GPL, LGPL or AGPL part, is published with each release.
  Portable editions leave GLOW, and with it PyMuPDF, out. See Licences and
  Notices.
