# Changelog

## 0.1.0 (not yet released; first built 2026-07-15)

- **Back Up and Restore Family Settings in the File menu.** File > Back Up
  Family Settings... (Ctrl+Shift+F10) saves one zip with the settings of every
  QUILL app on this computer, for moving to a new one. File > Restore Family
  Settings... (Ctrl+Shift+F11) reads one back: it says which apps it changes,
  asks you to close any other QUILL app, and writes nothing until you say Yes
  and a QUILL app next starts. Passwords and keys are never in the file.
  Your library is not in it either; the snapshots in Sync History work as before.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

The current build is **0.1.0 (build 2)**, and it has not been published yet.
Build 2 keeps the first slice of 2026-07-15 (below, under "The first slice")
and adds everything in the next sections.

### Added after build 2 (2026-11-01 to 2026-12-14)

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
- **Places in Scribe for Documents results** (2026-11-21). A Scribe
  Documents destination lists places in what Scribe for Documents made.
  Tools > Scribe for Documents > Add Documents in My Scribe Account as Places
  (Alt+Shift+F6) makes a place for each document in your Scribe account, and
  QUILL's Next Steps can save one at a heading. A place whose file is gone
  checks your Scribe account and offers to download it again, with no pages
  used. The submenu also holds Conversions on This Computer, Documents in My Scribe Account, Scribe
  Status, Repeat Last Scribe Message and Scribe for Documents Options, on
  Alt+Shift+F7 to F11.
- **A second sound scheme: VS Code Signals** (2026-11-02). QuillBeacon plays
  the QUILL family's sound scheme, and there are now two: Ink, still the
  default, and VS Code Signals, the accessibility signal sounds from Visual
  Studio Code, used under the MIT licence. Choose in the Sound Scheme window
  of QUILL or QUILL Lite, or in QUILL's setup wizard, and QuillBeacon plays it
  from the next time it starts. Anything it has no sound for stays quiet, or
  is spoken instead.
- **AI in the Assist menu, when you want it** (2026-11-01). Suggest Tags,
  Suggest Relationships and Summarize Note stay first and still run on your
  computer. After them, behind a separator, are the AI commands every
  QuillVille app now shares: **Assist > Ask...** (Ctrl+6) about the selected
  beacon, or about your search and its results when one is typed;
  **Assist > Which AI Am I Using** (Ctrl+8, twice opens Choose Your AI);
  **Assist > Choose Your AI...** (Ctrl+4); **Assist > Accounts and Usage > Use My ChatGPT
  Subscription...** (Alt+F5); **Assist > Accounts and Usage > Use My Own AI Key...** (Alt+F2);
  **Assist > Accounts and Usage > AI Usage...** (Ctrl+Alt+Shift+F2); and
  **Assist > Accounts and Usage > Privacy Agreement...** (Ctrl+Alt+Shift+K). QuillBeacon signs in on
  its own, as QUILL Beacon, and never sends where your library lives or the path
  of any file.
- **Describe a Saved Picture** (Ctrl+F5, in the Assist menu). Select a beacon
  with a picture attached, or one that points at a saved screenshot, and press
  it. Windows reads the words in the picture on your computer first; then the
  picture goes once to the AI in use, after a one-time question about which
  company it goes to. The description is read to you, and you are asked whether
  to add it to the beacon's note (No is the default; Ctrl+Z takes it back out).
  If the AI in use cannot see pictures and you do not switch, nothing is sent
  and you get the words read on your computer instead.
- **Organize What I Saved** (Ctrl+3, in the Assist menu). Tell the AI how you
  want your saved things organised and it searches, reads and suggests tags
  (Suggest Tags still runs on your computer), then tags beacons and moves them
  into collections. Each change is shown as text first and made only when you
  press Apply, one Ctrl+Z each. It never deletes, opens or publishes anything.
  Needs GitHub Copilot or Codex; with another AI the item says "(needs Copilot
  or Codex)" and sends nothing.
- **An AI line at the bottom of the results pane** says which AI is in use.
  Tab to it; Enter opens Choose Your AI. Nothing in QuillBeacon's AI runs on a
  timer, and Safe Mode turns all of it off.

### Since build 2 (2026-10-27 to 2026-10-31)

- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Beacon does not itself expose GLOW. Its exact source, and that
  of every other GPL, LGPL or AGPL part, is published with each release.
  Portable editions leave GLOW, and with it PyMuPDF, out. See Licences and
  Notices.
- **Windows Media closes cleanly after an audio device change** (2026-10-27).
  The shared player no longer keeps Windows audio-device objects in a cache and
  removes its event handlers when it stops. This fixes a crash on exit after the
  output device was listed or switched; choosing a device and playing work as
  before.
- **Controls that had no label now have a spoken name** (2026-10-30).
  JAWS, NVDA and Narrator used to announce them as a bare role, such as
  "edit" or "list". Now they say what they are: the bookmark search box, sort order and
  results, the command filter and list, a trail's steps and the note for a
  step, the status report, Preferences sections, Smart Collections,
  Attachments, the folder path, and the sign-in link or token box.
- **Sharp text at any display scaling** (2026-10-31). QuillBeacon now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off,
  for diagnosing a display problem (#1702).
- **Pygments in the notices** (2026-10-31). The shared runtime now bundles
  Pygments, which QUILL and QUILL Lite use to read code and web pages for
  spell check, so QuillBeacon's third-party notices list it.

### Keys, menus and the guide

- **Every menu command has a key, and every command has its own letter**
  (2026-10-17). Sixteen commands on QuillBeacon's menus could only be reached
  by walking the menus. Each now shows a key beside its name:
  **Edit > Find Duplicates** (Ctrl+Alt+D),
  **View > Accessibility Settings...** (Ctrl+Shift+Comma),
  **Media > Play in External Player** (Ctrl+Alt+P),
  **Media > Add Radio Station...** (Ctrl+Alt+R),
  **Media > Add Radio Program...** (Ctrl+Alt+G),
  **Tools > Trail Editor...** (Ctrl+Alt+T),
  **Tools > Smart Collections Manager...** (Ctrl+Alt+Shift+G),
  **Tools > Revalidate Health...** (Ctrl+Alt+H),
  **Tools > Review Location Repair...** (Ctrl+Alt+Shift+H),
  **Tools > External Player...** (Ctrl+Alt+Shift+X),
  **Tools > Status Center...** (Ctrl+Alt+I) and **Help > About** (Alt+F1).
  The Sync menu lives on F9: **Sync > Sync Now** (F9),
  **Sync > Sync Settings...** (Ctrl+F9), **Sync > Sync History...** (Shift+F9)
  and **Sync > Auto Sync...** (Ctrl+Shift+F9). The Command Palette shows the
  same keys.

  Two commands had no access letter at all (**Edit > Archive** and
  **Tools > Publish Collection...**), and nine letters were shared by two to
  four commands in one menu, so pressing the letter only moved between them.
  Every command now has a letter of its own in its menu; Archive is H,
  Publish Collection is L, Find Duplicates is P, and the guide lists every
  letter that moved. For example, Alt+S, then N syncs now, and Alt+E, then P
  finds duplicates. The keys cannot be changed yet, and they work in the main
  window rather than inside dialogs. The menu check that runs during testing
  now walks QuillBeacon's real menu bar too, and fails on any command without
  a key, any key shown twice, any key Windows cannot bind, and any letter two
  commands share. See **Every menu command has a key** in the guide.
- **The guide names real menus, and a check keeps it that way** (2026-10-17).
  The QuillSync and QuillBeacon guide described where commands live in prose
  ("Tools, then Publish Collection") that nothing could check. Every such
  place now gives the menu path and key exactly as the menu bar shows it, for
  example **Tools > Publish Collection...** (Ctrl+Shift+W) or
  **Sync > Sync Settings...**, and a new section, **Keys and menus you will
  use most**, covers searching (**View > Search**, Ctrl+F), saving, opening,
  trashing and undoing, Where Am I (Ctrl+F1), Next Pane (F6) and the Command
  Palette (Ctrl+Shift+P), with a worked example that saves a search as a Smart
  Collection. At first it listed the commands that had no key, such as
  **Edit > Find Duplicates** and the Sync menu; those keys arrived the same
  day (above), and the guide now teaches them.
  The 0.1.0 entry below that gave Where Am I as F1 now says it moved to
  Ctrl+F1. A check now builds QuillBeacon's real menus during testing and
  fails if this changelog or the guide names a menu path or key the menus do
  not have, or if two menu rows show the same key. Its first run found
  nothing the menus lacked; the prose paths it could not read were the gap.

### Speech, sound and safe keyboard use

- QuillBeacon now speaks (#1283, #1300). Every announcement went to the
  status bar (or, failing that, the window title) and nowhere else, and
  screen readers announce neither on their own -- so "QuillBeacon ready",
  result counts, filter changes and undo confirmations were silent.
  Announcements now also go through the shared announcement service, which
  speaks them through your screen reader and writes them to a connected
  braille display. The status bar still updates as the visual floor, and
  every existing announcement call site gained speech without changing.
- **Where Quill Beacon's own sounds play, and Alt+Shift+M to turn them off.** **Tools > App Sounds Play On...** (Ctrl+Alt+S) offers System default, None (no sounds), or any sound card or headset by name. After a change one sound plays on the new card, so you hear where it went. If that card is unplugged the sounds play on the system default until it is back, and Quill Beacon says so once. **Alt+Shift+M** turns Quill Beacon's sounds off and back on where they were, and **Tools > App Sounds** shows a check mark while they are on. Each QUILL app keeps its own choice; "Share these choices with my other Quill apps" keeps them in step. Your screen reader is never moved. Asked for on QUILLVille by Rick Lewis.
- Destructive confirmations default to No: permanently deleting selected
  items, deleting a smart collection, and removing an attachment all open
  their Yes/No prompt with No preselected, so a stray Enter or Space
  cannot destroy anything.
- Every dialog answers Escape and Enter (WCAG 2.1.2). Twenty dialogs plus
  the command palette were built without the shared modal-id contract, so
  Escape and Enter were not mapped to their own Cancel/OK/Close buttons --
  a keyboard trap. All of them now wire the contract, using only ids that
  a real button backs.

### Help

- **Help > What's New** (Ctrl+Shift+F1) opens this changelog in your browser,
  on the same key as every other QuillVille app.

### Saving and finding places

- Capture routing rules (PRD 14.5, 44.11): an ordered keyword -> folder list
  files new web bookmarks automatically. First matching rule wins; each
  keyword can be used by only one rule. Applied at every web capture surface
  (extension bridge, native messaging, quick capture, CLI, imports) unless
  the user explicitly chose a folder; routed bookmarks still land in the
  Inbox. Edited under Preferences > Routing Rules with keyboard-only
  reordering.
- Location resolution gained a final fallback layer (PRD 10.2): after the
  built-in native / structural / text-quote / fuzzy / positional locators
  all fail, an extension-contributed `beacon.resolver` may place the
  location, always at a needs-review confidence so it can never silently
  replace an exact bookmark. A sample resolver extension ships with QUILL.
  This is groundwork: QuillBeacon does not host extensions yet, so the
  layer has nothing to consult on a stock install.

### Media

- The built-in media player runs on the family's shared audio layer, so it
  inherits the default wx.media backend plus the opt-in libmpv backend
  (gapless playback, exact seeking, output-device routing). With no
  backend available at all it announces "media backend unavailable"
  instead of failing.

### Safety

- Outbound-URL safety for anything the user (or an imported OPML file)
  supplies: feed fetches and link-health checks now refuse non-http(s)
  schemes and hosts that resolve to private, loopback, or link-local
  addresses, and cap the response body, so a pasted URL cannot be used to
  reach the local network or stream unbounded data into memory.

### Downloads, packaging and updating

- **Two downloads, nothing else** (2026-10-11). QuillBeacon now comes as the
  installer and the portable zip. The small Lite installer and the Companion
  zip are gone. If you used the Lite installer, take the installer; if you
  used the Companion zip, take the portable zip. Check for Updates already
  offers the right one.
- Packaging: a QuillBeacon build shell (onedir spec, release script,
  portable bundle, Inno Setup installer) and, in the installer, Full /
  Compact / Custom setup types with a fixed program component and an
  optional Documentation (User Guide) component. Upgrades wipe the app's
  own internal tree before re-laying files so a renamed module can never
  leave a stale copy behind. The bundle was slimmed alongside the sibling
  apps.
- QuillBeacon has an application icon. It had none: the spec carried a
  "drop a real assets/quill-beacon.ico in once it exists" comment, and until
  then the build wore PyInstaller's generic default -- the same generic default
  as any other unbranded Python app on the machine, which in a taskbar or an
  Alt+Tab list is indistinguishable from software the listener never installed.
  QuillBeacon's icon is now a place-marker pin on a crimson tile, sharing the
  QuillVille family's rounded tile shape and amber accent. The pin is the one
  shape in the family with a point, so it cannot be confused with any sibling
  even as a blur -- fitting for an app whose whole subject is saving *places
  within things*. The installer uses it too.
- **Every release build checks its version against what is published** (2026-10-15). The shared QuillVille runtime carries every app's version number, so a build of one app could make another report a version nobody can download yet, and Check for Updates would then never offer the real one. Quill Beacon's release builds now run the same check Quill Radio, QUILL Lite, QUILL Cast and Quill Weather already did, and a build of every app at once checks them all again instead of stopping at an app it did not know.

### The first slice (2026-07-15)

First slice: Phase-1 local-first desktop MVP.

#### Engine
- SQLite + FTS5 local store with transactional migrations, WAL mode, and
  tombstoned deletes (PRD 22.1).
- Universal Location Descriptor with six locator layers and fallback
  resolution that never silently replaces an exact bookmark (PRD 10).
- Section-15 search grammar: free text, `type:`, `tag:`, `collection:`,
  `domain:`, `health:`, `has:note`, `not:archived`, phrases, and sort modes.
- Duplicate detection across canonical URLs with tracking params stripped
  (PRD 17.5).
- Capture from URL, clipboard, file, folder, podcast, and radio inputs with
  URL canonicalization (PRD 14).
- Podcast chapter normalization from Podcasting 2.0 JSON and ID3 CHAP/CTOC,
  with publisher-wins merge and personal chapters preserved (PRD 11.2).
- Import: HTML bookmarks, OPML, M3U/PLS, CSV, JSON, plain text (PRD 25).
- Export: JSON archive, HTML, Markdown, CSV, OPML, M3U, plain text (PRD 26).

#### UI
- Three-pane accessible shell: sidebar destinations/collections, virtual
  results list, details pane (PRD 13.3).
- Quick capture form and Build Search dialog (PRD 14.3, 15.4).
- Command palette (PRD 18.3, Appendix B).
- Status-bar announcements with configurable verbosity and Where Am I
  (PRD 17.6, 18.4).
- Keyboard model: no drag-and-drop required; F1 Where Am I, F6 next pane,
  F2 rename, Delete trash, Enter open (PRD 18.3). (Where Am I has since
  moved to Ctrl+F1; F1 now explains the window and the focused control.)

#### Documentation
- PRD and codebase renamed to QuillBeacon / QuillVille / QuillSync throughout.
- Section 44: grounded implementation plan mapped to the QUILL stack.
- Section 45: QuillSync server implementation plan aligned with QUILL Sync
  (git-like, E2E encrypted, BYO remote), including magic-link auth via
  Postmark (45.9).

#### Tests
- 40 engine/IO unit tests (stdlib unittest, no pytest dependency).