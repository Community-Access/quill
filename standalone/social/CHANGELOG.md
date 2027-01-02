# Changelog

All notable changes to QUILL Social are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and the project aims to follow
semantic versioning once it reaches a stable release.

## Unreleased

- **Back Up and Restore Family Settings in the File menu.** File > Back Up
  Family Settings... (Ctrl+Shift+F10) saves one zip with the settings of every
  QUILL app on this computer, for moving to a new one. File > Restore Family
  Settings... (Ctrl+Shift+F11) reads one back: it says which apps it changes,
  asks you to close any other QUILL app, and writes nothing until you say Yes
  and a QUILL app next starts. Passwords and keys are never in the file.
  Your accounts, feeds, drafts and saved posts are not in it either.

- **The AI menu works.** Ask, Describe a Picture, Which AI Am I Using and Choose Your AI failed because Social had nowhere to keep its AI choice. It now keeps its own.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Alt+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none.

- Use the AI menu to choose a connection, check which AI is active, ask about a selected post or conversation, or describe a picture on request.
- In the composer, choose Suggest alt text to review a proposal. Publishing and scheduling ask you to review the post and its audience before confirming.

- Press F1 in a Social dialog to hear what it does and how to use the focused control. F1 in the main window still opens the keyboard guide.
- Social now uses the shared speech and braille service. The feed and account dialogs have distinct access keys. Destructive feed confirmations default to No.

## [0.3.0] - 2026-07-19

Version 0.3.0 (build 2) is QUILL Social's first public release, so the work
since the first 0.3.0 build belongs to 0.3.0. In it QUILL Social became a feed
reader as well as a social client, and grew an installer of its own. That work
comes first, grouped by subject; the 0.3.0 build of 2026-07-19 follows it.

### The Command Palette key (2026-12-14)

- **Tools > Command Center** opens on **Ctrl+Shift+P**, the key that opens
  the Command Palette in every QUILL app. It was Ctrl+Shift+C.
- **Feeds > Feed settings...**, which had Ctrl+Shift+P, is now
  **Ctrl+Shift+C**, C for configure.

### The timeline and lists say their names (2026-12-14)

- The timeline, the Command Center's list of commands, the lists in
  Manage, and the read-only boxes in Help, the text reports and Add Feed's
  status now give their names to your screen reader. Each had a name written
  that Windows never spoke, so you heard only "list" or "edit".

### Next and previous unread (2026-11-23)

- **Item > Next unread** (Alt+.) and **Item > Previous unread** (Alt+,)
  move to the next or previous unread post in the view you are in, so you no
  longer arrow past everything you have read. The screen reader reads the
  post; past the last one you hear "No more unread."
### A timeline that stays still (FUX-06, 2026-11-23)

- **Refreshes no longer move you.** When posts arrive in the background or
  the scheduler publishes, the list changes row by row around the post you
  are on. You stay on it, on the same line; it is not read out again and not
  marked read again. Before, every refresh rebuilt the list, said "Home. 120
  items, 14 unread." again, and put you back on the saved post.
- **New posts wait for you.** They are counted once ("3 new posts. Press F5
  to show them.") and join the list when you press F5, which says how many
  arrived ("Refreshed. 3 new posts.") instead of the total pulled.
- **A post that has gone** is said once, and you land on the post that took
  its place, not the first unread one. A post you just read stays put in
  the Unread view until you leave it.
- **Conversations stay open.** A refresh behind an open conversation no
  longer takes you back to the timeline, or saves a thread post as the
  timeline's place.

### Scribe for Documents (2026-11-21)

- **Item > Convert Linked Document with Scribe for Documents...**
  (Alt+Shift+F6) sends a document the focused post links, in its text, its
  own link or its media, to Scribe for Documents, which rebuilds it as
  accessible Word, HTML, EPUB, DAISY, MP3 or braille. With several links a
  list asks which.
- **Tools** gains Conversions on This Computer, Documents in My Scribe Account, Scribe Status,
  Repeat Last Scribe Message and Scribe for Documents Options, on
  Alt+Shift+F7 to F11, and F1 in those windows says what each is for.

### Display scaling and licensing (2026-10-31)

- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Social does not itself expose GLOW. Its exact source, and that
  of every other GPL, LGPL or AGPL part, is published with each release.
  Portable editions leave GLOW, and with it PyMuPDF, out. See Licences and
  Notices.
- **Sharp text at any display scaling** (2026-10-31). QUILL Social now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off,
  for diagnosing a display problem (#1702).
- **Pygments in the notices** (2026-10-31). The shared runtime now bundles
  Pygments, which QUILL and QUILL Lite use to read code and web pages for
  spell check, so QUILL Social's third-party notices list it.

### Keys and menus

- **Every menu command has a key you can change** (2026-10-17). Thirty-one
  commands could only be reached by walking the menus. Each now has a key,
  shown beside its name: in the Item menu **Item > Flag for follow-up**
  (Ctrl+Shift+G), **Item > Accessibility check** (F7) and
  **Item > Send to QUILL** (Ctrl+Shift+Q); in the Feeds menu
  **Feeds > New Folder...** (Ctrl+Alt+F), **Feeds > New smart folder...**
  (Ctrl+Shift+M), **Feeds > Edit smart folder...** (Ctrl+Alt+M),
  **Feeds > Delete smart folder** (Ctrl+Shift+Delete), **Feeds > Import OPML...**
  (Ctrl+I), **Feeds > Export OPML...** (Ctrl+E) and
  **Feeds > Unsubscribe from feed** (Ctrl+Alt+Shift+U; moved on 2026-11-24 to
  reserve Ctrl+Alt+U for the family Check for Updates command), the last two asking first as
  before; in the Listen menu **Listen > Play / Pause** (Ctrl+Shift+Space),
  **Listen > Next article** (Ctrl+Shift+Period), **Listen > Previous article**
  (Ctrl+Shift+Comma) and **Listen > Stop listening** (Ctrl+Shift+S); in the
  Studio menu **Studio > Drafts...** (Ctrl+Shift+D),
  **Studio > Agenda / Calendar...** (Ctrl+Shift+Y),
  **Studio > Queue schedule...** (Ctrl+Shift+U) and **Studio > Approvals...**
  (Ctrl+Shift+W); in the Tools menu **Tools > Catch Up** (Ctrl+Shift+H),
  **Tools > Insights / Analytics** (Ctrl+Alt+I), **Tools > Safety Center**
  (Ctrl+Alt+T), **Tools > Notification policies** (Ctrl+Alt+P),
  **Tools > Plugins** (Ctrl+Alt+G), **Tools > Outbox** (Ctrl+Shift+B) and
  **Tools > Summarize this feed (AI)** (Ctrl+Alt+R); **File > Preferences...**
  (Ctrl+Comma); and in the Help menu **Help > User Guide** (Ctrl+F1),
  **Help > Keyboard Reference** (Ctrl+Shift+F1), **Help > Product Requirements**
  (Alt+Shift+F1) and **Help > About** (Alt+F1).

  The menus now read their keys from your keymap, so a key you change in
  `keymap.json` moves in the menu too, and every command can be changed, not
  only the ones F1 used to list. Before, the menus kept showing the shipped
  key after a change. If a `keymap.json` saved by an earlier version already
  gives one of the new keys to another command, your choice stands and the new
  command waits for a key of its own. The Command Center shows every
  command's key as well.

  Every command also has its own letter in its menu now: **Item > Bookmark**
  is K, **Feeds > New smart folder...** is T, **Feeds > Unsubscribe from
  feed** is B, **Tools > Notification policies** is L and **Tools > Plugins**
  is G, because each shared its letter with another command. For example,
  Alt+L, then N skips to the next article, and Alt+I, then K bookmarks the
  focused post. The keys work in the main window, not inside dialogs. A check
  that runs during testing now walks QUILL Social's real menu bar and fails on
  any command without a key, any key shown twice, any key Windows cannot bind
  and any letter two commands in one menu share. **Help > Keyboard Reference**
  has every key in tables by task, with a listening example.

- **Find Text moved to Ctrl+Shift+F, and the Keyboard Reference teaches only
  keys that work** (2026-10-17). Ctrl+F was shown on two menu rows, Item >
  Favourite and Tools > Find Text, and only Favourite ever answered it, so
  Find Text could not be reached from the keyboard at all. **Tools > Find
  Text...** is now **Ctrl+Shift+F**: it asks for a word or phrase and a
  direction, moves to the first row of the current list that contains it, and
  says where it is ("3 of 20"); F3 and Shift+F3 go to the next and previous
  match. For example, in Unified Home press Ctrl+Shift+F, type `release` and
  press Enter, then F3 for the next post about a release. Find looks only at
  the list you are in; **Tools > Search** (Ctrl+L) searches more widely.
  Favourite keeps Ctrl+F.

  **Help > Keyboard Reference** was the keyboard's design specification, and
  it promised keys that were never bound: F6 and Shift+F6 between panes,
  Ctrl with a number to jump to a destination, F7 to spell check and Ctrl+S
  to save a draft in the composer, among others. Pressing them did nothing.
  It is now a reference to the keys this version really has, grouped by task,
  with the menu each command lives on, how to change a key by editing
  `keymap.json` (with QUILL Social closed), and the limits of doing so. The
  planned keys are listed at the end as plans, without keys. The User Guide
  gained **Where every command lives**, a walk through every menu with its
  keys, and a section on finding text. A check now builds QUILL Social's real
  menus during testing and fails if either document names a menu path or a
  key the menus do not have, or if two menu rows show the same key.

### Added — QUILL Social has an application icon

- **An icon of its own, for the app and the installer.** QUILL Social shipped
  with none at all, so the build wore PyInstaller's generic default -- the same
  generic default as any other unbranded Python app, which in a taskbar or an
  Alt+Tab list is indistinguishable from software the listener never installed.
  Its icon is now two overlapping speech bubbles on a plum tile, sharing the
  QuillVille family's rounded tile shape and amber accent. The overlap is the
  point: QUILL Social is feeds and conversations from several places at once,
  and a single bubble would have said "messaging". `Setup.exe` carries it too.

### Added — the documentation is reachable from inside the app

- **Help > User Guide**, **Help > Keyboard Reference**, and **Help >
  Product Requirements** open the documents QUILL Social already installs
  beside itself. Until now the Help menu offered only the in-app shortcut list
  and About, so the user guide the installer places in `docs\` -- and puts a
  Start-menu shortcut to -- could not be opened from the app at all. They open
  in your browser, where a screen reader already has heading, link and
  find-in-page navigation, and they need no internet connection.
- The in-app shortcut list is now named **Keyboard Guide (shortcuts)** rather
  than just "Help", because it and the User Guide are different things: it
  lists the shortcuts *currently in effect*, including any you have remapped,
  while the Keyboard Reference documents the shipped defaults. `F1` still opens
  it.
- The Start-menu **User Guide** shortcut now opens the HTML copy rather than
  the Markdown one. A stock Windows install has no default handler for `.md`,
  so that shortcut could open nothing at all; both formats are installed.

### Added — RSS, Atom and JSON Feed reading

- A full **feed reader**, built on the same store, list, and announcer the
  social timeline already used. New `adapters/rss.py` parses RSS 2.0, Atom,
  RSS 1.0, and JSON Feed 1.0/1.1 with the standard library alone -- no new
  dependency. Entries map to the same item model, so everything the app
  already does (read state, bookmarks, search, folders, field-by-field
  reading) works on articles unchanged.
- **Subscriptions** with per-feed settings: title, refresh cadence, retention
  in days (0 = keep forever), announce-new-articles, fetch-full-article, and
  keyword rules. Subscribing is idempotent by URL; unsubscribing removes the
  feed's cached items with it.
- **Feed discovery**: paste a site address rather than a feed address and the
  app reads the page's `<link rel="alternate">` tags, then probes the ten
  usual feed paths, and offers what it found.
- **Nested folders** for feeds, to any depth, with live unread counts spoken
  in each tree node's own label (`News (12 unread)`) rather than shown only
  in colour. Counts update in place, so marking a folder read never moves
  your focus.
- **Smart folders** are now reachable: a `Smart Folders` group in the
  navigation tree plus New / Edit / Delete dialogs. Rules cover keyword,
  author, unread-only, has-media, bookmarked-only, and a minimum engagement
  threshold; an all-blank rule is refused rather than silently matching
  everything.
- **OPML import and export**, nested folders included, so a library moves in
  and out of other readers intact.
- **Per-feed keyword rules**, applied to new articles in list order,
  first match wins: **hide** (never stored), **mark read** (stored already
  read, and not counted as new), or **star** (stored flagged, and protected
  from retention pruning).
- **Full-article fetch** for feeds that only publish a summary: the article
  page is fetched, narrowed to its `<article>` or `<main>` content, stripped
  of navigation chrome, and used in place of the truncated body -- but only
  when the result is genuinely longer. Capped at 20 articles per refresh so
  a large backlog cannot stall a tick.
- **Background auto-refresh** on the existing 30-second timer, running on its
  own thread with its own database connection so the window never freezes.
  Feeds are refreshed only when their own interval has elapsed, a feed set to
  "Manual only" is never refreshed automatically, and a failure backs off that
  one feed instead of aborting the batch. New articles are announced politely
  ("N new article(s).") without stealing focus. Manual F5 now runs feeds
  through the same path, so rules, full-text, and retention apply either way.
- **Conditional polling**: feeds are fetched with `If-None-Match` and
  `If-Modified-Since` and a 304 skips parsing entirely, with transparent
  gzip/deflate handling. Feed fetches are HTTPS-only, TLS-verified, size-
  capped, and reject DOCTYPE and ENTITY declarations.
- **Articles render as accessible plain text**, never HTML and never a web
  view: scripts, styles, and embedded frames are discarded outright, block
  elements become line breaks, list items become "- ", links read as
  `text (url)`, and images read as `[Image: alt]`.
- **Reading-position memory**: reopening a feed or folder puts focus back on
  the article you were last on, or on the first unread one.
- **Mark all read**, scoped to the current view, with a real **undo**
  (Ctrl+Z) that restores exactly the items that changed, and an announcement
  that says how many.
- Unread rows are shown in bold as a secondary low-vision cue; read state is
  still spoken, never colour-only.
- **Feeds check certificates the way Windows does** (2026-10-15). Feed
  downloads now use the same certificate check as every other QUILL app, so a
  feed served behind a school's or company's own certificate loads, and a
  certificate that really is bad gets the same plain sentence everywhere.

### Added — Lemmy, and adapter groundwork for more

- **Lemmy** joins the Add Account network list. Reading a community works
  from the public instance with no credential at all; the Add Account dialog
  says so, and says that posting and voting arrive later.
- Mastodon-compatible servers -- Pixelfed, GoToSocial, Firefish, Sharkey,
  Iceshrimp -- are now recognised and reuse the Mastodon adapter and its
  browser sign-in flow. Pixelfed, GoToSocial, and Firefish appear in the Add
  Account network list.
- Per-network **guidance text** in the Add Account dialog explains, in plain
  language, what each network is and what you need to connect to it.
- Read-only adapters for **Hacker News**, **OPDS book catalogues**, and
  **Telegram** channels are implemented and tested but not yet reachable:
  there is no way to add an account for them, and Telegram's api-id/api-hash
  sign-in is still to come. Groundwork only.

### Added — Listen to your queue

- **Listen**: continuous, hands-free read-aloud of the unread articles in the
  current view, auto-advancing from one to the next -- your reading list as a
  podcast. Between articles it speaks a short handoff ("Title, from Feed.").
- Transport controls for listening: play/pause, next article, previous
  article, and stop. Transport confirmations ("Paused", "Playing", "Stopped",
  "End of the listen queue.") go through the screen-reader announcement
  channel rather than the reading voice, so nothing is ever said twice at
  once.
- Narration uses Windows SAPI 5 and runs off the UI thread. If no speech
  engine is available the app says so instead of failing.

### Added — Find

- **Find Text**, **Find Next** (F3), and **Find Previous** (Shift+F3) on the
  Tools menu, with a Find dialog that has a real Direction radio group
  (Forward / Backward).

### Added — menus and dialogs

- New **Feeds** menu: Add Feed... (Ctrl+Shift+N), New Folder..., Feed
  settings... (Ctrl+Shift+P), Mark all read (Ctrl+Shift+K), Undo mark all
  read (Ctrl+Z), New smart folder..., Edit smart folder..., Delete smart
  folder, Import OPML..., Export OPML..., Unsubscribe from feed.
- New **Listen** menu: Listen to this view (Ctrl+Shift+L), Play / Pause,
  Next article, Previous article, Stop listening.
- New dialogs -- Add Feed, New Folder, Feed settings, New/Edit Smart Folder,
  Find Text -- each with every control labelled and named, keyboard-complete,
  and no checkboxes inside a list. The Add Feed dialog's status line is
  spoken as well as displayed, and focus moves to the results list when
  feeds are found.

### Added — packaging

- A QUILL Social installer: per-user by default, x64, with **Full /
  Compact / Custom** setup types, a fixed program component, and an optional
  **Documentation** component that also gates the Start-menu User Guide
  shortcut. An optional desktop icon, off by default. Upgrades wipe the
  app's own internal tree first so a renamed module cannot leave a stale
  copy behind, and uninstalling never deletes your data.
- A release build script producing the staged app folder, a portable zip
  with its own `data` folder, and the installer in one pass.
- Rendered HTML documentation now uses a shared accessible template: a
  language attribute, a descriptive page title taken from the document's own
  heading, a skip link, and a `main` landmark.
- **Two downloads, nothing else** (2026-10-11). QUILL Social now comes as the
  installer and the portable zip. The small Lite installer and the Companion
  zip are gone. If you used the Lite installer, take the installer; if you
  used the Companion zip, take the portable zip. Check for Updates already
  offers the right one.
- **Every release build checks its version against what is published** (2026-10-15). The shared QuillVille runtime carries every app's version number, so a build of one app could make another report a version nobody can download yet, and Check for Updates would then never offer the real one. QUILL Social's release builds now run the same check Quill Radio, QUILL Lite, QUILL Cast and Quill Weather already did, and a build of every app at once checks them all again instead of stopping at an app it did not know.

### Changed

- One server was removed from the Add Account instance-preset list.
- The item store gained scoped bulk read-state changes, so marking a view
  read reports an accurate count and can be undone exactly; per-feed
  retention pruning never touches bookmarked or flagged items.

### Known issues

- The keys work in the main window, not inside dialogs, and are changed by
  editing `keymap.json` with QUILL Social closed; there is no key editor yet.
- Until 2026-10-17 the Feeds, Listen and Find commands were menu-only, not in
  the command center, and their keys could not be changed, so the F1 Keyboard
  Guide did not show them. Every command now has a key you can change and the
  Command Center shows it (see "Keys and menus" above); **Help > Keyboard
  Reference** and the User Guide list every key.
- QUILL Social has no What's New command yet: Ctrl+Shift+F1, the key the
  other QuillVille apps give it, is Keyboard Reference here.

### The 0.3.0 build of 2026-07-19

Made the full roadmap reachable from the app and wired live network sign-in.
409 tests passing, ruff-clean.

#### Added — every service now reachable in the shell

- New **Studio** menu: Drafts (open a draft back into the composer), Agenda /
  Calendar, Queue schedule, Approvals.
- **Tools** menu now opens the real Safety Center, Notification policies, Plugin
  manager, and Outbox dialogs (plus Insights and AI summary).
- **Item** menu gains Play media (accessible player with transcript sync) and
  keeps Accessibility check / Send to QUILL.
- All of the above are also searchable in the command center.
- Accessible dialogs for each area (`ui/studio.py`, `ui/manage.py`,
  `ui/media_player.py`): every control labelled and named, report-mode lists,
  keyboard-complete, no mouse-only paths.

#### Added — deeper composer (PRD 15)

- Media attachments with per-attachment alt-text editing, a poll builder
  (options, single/multiple, duration), a schedule date/time, and a template
  picker sourced from the saved-reply library. The composition report reflects
  media, alt-text gaps, and poll options live.

#### Added — live network sign-in (PRD 22, 23, 24, 31)

- Mastodon, Bluesky, and GitHub adapters now have real dual-mode
  implementations: with a client (built by the registry from a stored
  credential, or injected in tests) they call the network and map responses into
  the domain model; with no client/credential they keep the clear "not enabled"
  boundary. Response→model mapping is pure and unit-tested with fixtures, without
  importing the optional SDKs.
- `registry.adapter_for(account, credentials=None)` resolves the account's secret
  at the boundary and builds a connected client (lazy SDK import). Secrets are
  stored in the OS credential vault (Windows Credential Manager via `keyring`);
  the database only ever holds a reference.
- Add Account collects an access token / app password and stores it securely.

#### Added — live local scheduler

- A `wx.Timer` drives the local scheduler every 30 seconds while the app is
  open, so due plans actually publish (with the same backoff and
  transient-vs-review policy), and the timeline refreshes with an announcement.

## [0.2.0] - 2026-07-18

Full roadmap build: every PRD phase and priority (P0–P2, phases 0–8) now has a
tested implementation. See [docs/PHASES.md](docs/PHASES.md) for the phase→module
map. 363 tests passing, ruff-clean, 57 package modules.

### Added — Phase 3 organization, safety, analytics

- **Moderation / Safety Center** (`services/moderation.py`, PRD 27): local
  filters (text/regex/author/domain/network/type/media/language/label/time) with
  hide/warn/collapse/mute-speech/replace-slurs/require-reveal actions, mutes,
  blocks, domain blocks, reports that exclude private notes by default, and a
  slur-to-placeholder helper.
- **Notifications** (`services/notifications.py`, PRD 25): categories, per
  account/category policies, duplicate grouping, quiet hours (midnight-crossing),
  focus modes, and plain-language digests; critical categories bypass quiet hours.
- **Templates / saved replies** (`services/templates.py`, PRD 13.5): variables,
  network variants, signatures, and a persisted library.
- **Analytics** (`services/analytics.py`, PRD 33): measured metrics as accessible
  data tables, CSV/Markdown export, and period comparison kept separate from
  measurement.

### Added — Phase 4 publishing studio

- Queue schedules with DST-correct slot math (`services/queue_schedule.py`),
  accessible agenda/day/week/month calendar with conflict detection
  (`services/calendar.py`), optimal-time suggestions that avoid false certainty
  (`services/optimal_time.py`), an approval workflow with a role matrix and audit
  trail (`services/approvals.py`), recurring content with safeguards
  (`services/recurring.py`), and CSV/TSV/JSON/Markdown bulk import with dry-run
  and duplicate detection (`services/bulk_import.py`).

### Added — Phase 5 media and ecosystem

- Media engine interface with a deterministic null backend and an mpv boundary,
  player state machine with position memory / A-B loop / queue
  (`services/media.py`); transcripts with SRT/VTT/TXT/Markdown import-export,
  search, and time-point quotes (`services/transcripts.py`); the QUILL ecosystem
  bridge as inspectable intents for QUILL / Radio / Cast / Audio Studio / Beacon
  (`services/ecosystem.py`); and QUILL Longform with a safe Markdown→semantic-HTML
  renderer and teaser-thread generation (`services/longform.py`).

### Added — Phase 6 AI assistance

- `services/ai/`: a provider gateway with disclosure and a deterministic mock
  provider; prompt-injection defense that fences untrusted social text as data,
  detects injection, and redacts secrets; writing tools that always return draft
  proposals; understanding tools whose summaries always list their sources; and a
  heuristic accessibility assistant. AI never publishes and is fully optional.

### Added — Phase 7–8 GitHub, plugins, resilience, security

- GitHub adapter + deterministic MockGitHub (`adapters/github.py`) and social↔
  GitHub bridge that excludes private notes and turns releases/PRs into campaigns
  and threads (`services/github_bridge.py`); a plugin system with manifest
  validation, permission enforcement, safe mode, and crash isolation
  (`services/plugins.py`, `plugins/`); an offline outbox that never silently
  publishes expired posts, plus a circuit breaker (`services/outbox.py`); a
  credential store that persists references not tokens, and redacted diagnostic
  bundles (`security/`).

### Added — UI integration

- New navigation feeds for GitHub (notifications, issues, PRs, discussions,
  releases); Tools menu entries and command-center commands for Insights,
  Safety Center, and AI summary; Item menu entries for Accessibility check and
  Send to QUILL; and a reusable accessible text-report dialog.

## [0.1.0] - 2026-07-18

The P0 foundational slice: a self-contained engine plus an accessible wxPython
shell that runs against local storage and a deterministic mock network, so the
whole experience works before any credential is entered.

### Added

- **Layered architecture** (PRD 29): wx-free `model`, `capabilities`, `db`,
  `keymap`, `fields`, `whereami`, `a11y`, `adapters/`, and `services/`, with the
  wxPython shell as a thin presentation layer on top.
- **Accessible shell** (`ui/app.py`): navigation tree, configurable item list
  with field-by-field Left/Right reading, details pane, status-bar announcer,
  and full keyboard/menu/command-center dispatch. Focus is preserved across
  refreshes.
- **Capability registry** (PRD 6.3, 11.4): per-account capabilities seeded per
  network (Mastodon, Bluesky, GitHub, mock) with a live-probe refine path. The
  UI adapts to what each account supports.
- **Network adapters** (PRD 22, 23): a common `NetworkAdapter` contract; a
  deterministic in-memory `MockNetwork` that drives the P0 experience; Mastodon
  and Bluesky descriptors that declare capabilities and mark the boundary where
  a live client is required.
- **Intelligent thread splitter** (PRD 16.1): paragraph/sentence/word boundary
  preference, never breaks links/mentions/hashtags/Markdown links/inline code,
  `1/n` numbering reserved out of the limit, pluggable counter with a Mastodon
  URL/mention weighting.
- **Thread publisher** (PRD 16.2): ordered reply-chain publishing that pauses on
  the first failure without republishing successes, with repair/resume and
  per-segment idempotency keys.
- **Scheduler** (PRD 18.8, 18.12): a state machine with a validated transition
  table, exponential backoff for transient errors, and a stop-and-review policy
  for validation/permission/privacy failures. One plan per account so a failure
  on one destination never blocks or duplicates the others.
- **Composer model** (PRD 15.3, 15.6): live per-network character counts, thread
  segment counts, and capability/accessibility checks.
- **Local-first store** (PRD 30): SQLite with WAL and FTS5, re-fetch that
  preserves local read/flag/folder state, and cache pruning that never removes
  drafts, notes, schedules, folders, or bookmarked posts.
- **Catch-up** (PRD 12.6) and **smart folders** (PRD 13.2): repost and
  cross-network collapse, people/conversation grouping, and inspectable rules.
- **Command center, Where Am I, context help, remappable keymap** (PRD 10).
- **Accessibility settings** (PRD 28): verbosity, high contrast, text scale, and
  social-specific speech toggles, persisted next to the database.
- **Headless CLI** (`quill-social-cli`): `accounts`, `refresh`, `search`,
  `split`.
- **Test suite**: 119 tests across the domain, services, adapters, persistence,
  and a guarded wx smoke test; ruff-clean.

### Known limitations

- Live Mastodon/Bluesky sign-in, QUILL Cloud scheduling, AI, GitHub, media
  playback, and QuilleSync are architected for but not enabled in this slice.
