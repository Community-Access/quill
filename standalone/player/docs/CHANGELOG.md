# Changelog

All notable changes to QUILL Player (Quill Media Player before 2.0) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

QUILL Player runs the same player code as QUILL from the shared `quill` package, so a fix lands in both at once; `standalone/player` carries only the wrapper, launcher and docs.

## 2.0.0

Not yet released. Everything since 1.0.0 is here, newest first.

### Find Player commands by name or shortcut (2026-12-16)

- Ctrl+Shift+P now includes keys on the Deck, chapters and list rows.
  Find **Say What's Playing** to check the title and position.

### Choose an audio track (2026-12-16)

- Sound > Audio Track puts described tracks first, remembers a choice
  for each local file and uses that track when you make a clip.

### Mark and save clips (2026-12-16)

- On the Deck, mark a passage with the brackets, adjust it with Alt
  and a bracket and preview with P. Ctrl+Alt+Shift+M makes a new file.
  Use Alt+Shift+C to play, rename or remove ranges in Clips.
- Use Ctrl+Alt+Shift+U to forget a saved volume.

### Edit chapters (2026-12-16)

- Press Ctrl+Alt+H for Chapters. Insert, F2 and Delete add, rename and
  remove markers. Alt+arrows retime them. Enter previews the result.
  Ctrl+Alt+C remains Summarize This Chapter.
- Find breaks in local audio or a timed transcript. Review and undo
  changes before saving. Ctrl+S on Chapters writes a checked copy with
  a first-save backup, or a CUE sheet for other formats.

### Edit tags (2026-12-16)

- Use Alt+3 to edit the current file or Ctrl+Shift+E for selected tracks.
  Choose which fields to apply. A checked blank asks before clearing.
- Player checks an edited copy and retries a locked playing file when
  you pause, stop or change tracks. Other tags, lyrics and pictures stay.

### Share Now Playing (2026-12-16)

- Open an editable Mastodon draft from Plugins. A matching Cast episode
  can include a link to your place. Check the text and account first.
  Only Send posts your words.

### Source plugins (2026-12-16)

- A source plugin can offer web tracks with chapters or point to a
  row in your playlist. Check the destination before you choose Yes.
  No source plugin is required for normal playback.

### Track Facts (2026-12-16)

- Press Ctrl+Shift+I to hear local tags, bit rate and ReplayGain on
  request. Find Track Facts in Plugins. Command plugins can also ask
  for playback changes and queue a playlist row.

### Listening plugins (2026-12-16)

- Try Night Mode or Voice Clarity in Player Effects. Use Plugins
  (Alt+J) to change settings and manage Quillins. Safe Mode skips them.
- Player checks each effect before use. A saved playlist keeps just the
  plugin's name and place in the chain.

### Back-to-back songs (2026-12-16)

- Turn Gapless Audio on or off. Crossfade mixes local songs for 1 to 10
  seconds on libmpv. It starts off and skips books and chaptered tracks.
- Stop After Current and sleep take priority. Up Next still plays first.

### Gentle stops and music levels (2026-12-16)

- Shift+V now fades for two seconds and stops. V still stops immediately.
- The sleep timer fades at the end of a countdown or chapter. Your
  volume and mute choices remain in place.
- Use ReplayGain under Sound to read track or album levels with libmpv.

### Live audio effects (2026-12-16)

- Press Alt+G to order effects, adjust settings, save named presets and
  preview changes. Escape restores the previous sound.
- Keep different effects for a track, a folder, a playlist or everything.
  M3U and M3U8 can carry playlist and folder effects.
- The Audio page still gives you direct access to all ten equalizer bands.

### Pitch and listening choices (2026-12-16)

- Pick a quick speed or shift pitch up or down without changing the pace.
- Remember a speed for one item, a playlist, a folder or everything.
  Remember volume for one item. See saved values in both lists and File Info.
- Speed choices respect the active engine's limit. Time Left also works
  above five times speed.

### Resume books and restart songs (2026-12-16)

- The book length in Preferences now controls resume and the X key.
  Chapters, M4B files, DAISY and folder books still count as books.
- Up Next waits for the audio to load before removing a song or saving a
  book's position. A failed load stays queued and out of listening history.
- Safe Mode blocks web playback through the queue, the online Book Library
  and links passed to Player.

### Move and check time by ear (2026-12-16)

- Set a separate skip for music and books with Shift and either bracket.
  Ctrl+Left, Ctrl+Right, Rewind and Forward use it. Left and Right alone
  keep their five-second step.
- Ctrl+Shift+T reports time left at the current speed and the sleep timer.
  Always on Top moved to Ctrl+Alt+Shift+T.
- F1 opens help. Press F1 again there for the keys. Ctrl+P also opens
  Preferences. Jump to Chapters with Ctrl+Alt+H or Bookmarks with Ctrl+Alt+M.

### Protect a saved queue (2026-12-16)

- Up Next keeps a recovery copy before replacing a damaged list. A locked
  file or a failed backup stays untouched. Player explains how to keep
  your new queue and offers a retry in Activity.

### Playlists and listening history (2026-12-16)

- Save and rename playlists in **File > Playlists**. Each keeps its own
  play order. Moving, dropping a row or undoing a change updates that list.
- **File > Recent** brings back recent items, unfinished books, favourites
  and folders. Queue one with Q or play it next with Shift+Q.
- Choose whether to open a feed in Cast or a station list in Radio.
  Player asks before copying an address to the clipboard.

### Opening files, folders and CUE sheets (2026-12-16)

- **Open File**, **Open Folder as Book** and **Add Folder** share the audio
  and video soundtrack list. **Shift+Insert** asks once about subfolders
  and reports the skipped files.
- **Shift+Enter** in Open File or Open Folder queues the choice. The Player
  installer adds **Queue in QUILL Player** for supported files and folders in
  Explorer. It keeps your existing file associations.
- Open a CUE sheet to navigate the tracks in one recording as chapters.
  PLS import keeps local files alongside https entries. Save the Playlist or
  Up Next in M3U8, XSPF, M3U or PLS format.

### Choosing and arranging tracks (2026-12-16)

- Press **J** to filter the Playlist as you type. Row numbers distinguish
  tracks with the same title. Down reviews matches and Enter plays a match.
- **Space** selects a row in either list. Press **/** to hear the selection.
  Paste files from Explorer beside the focused row with **Ctrl+V** (after)
  or **Ctrl+Shift+V** (before).
- Drag rows within either list or between lists. A line marks the drop.
  **Ctrl+Z** restores the previous order in both lists.

### Up Next, and moving things in both lists (2026-12-15)

- **Up Next**, the queue, is a second list straight after the Playlist. Its
  name says how many it holds ("Up Next, 3 items"), and when empty it says
  what to do. **Ctrl+Shift+Q** goes there from anywhere in the window.
- **Q** queues the selected Playlist rows ("Queued, 3rd"), or takes a queued
  one off again; **Shift+Q** plays them next. The Playlist's Status column
  says each row's place: "Up next, 2nd".
- **Up Next plays first** when a track ends, then the Playlist carries on
  from where it was. Shuffle and Repeat stay the Playlist's. **B** plays the
  next queued item, **Z** goes back through what you heard, and **X** with
  nothing open starts Up Next. A book in Up Next resumes from its place and
  stays, "In progress", until it is finished. If a file cannot open, it stays
  queued so you can retry it. Player tries the next available item.
- **Moving, in both lists:** Alt+Up and Alt+Down (release a held key to hear
  the final place), **Alt+Page Up** and **Alt+Page Down** ten
  places, **Alt+Home** and **Alt+End** to the ends, **M** for **Move To...**
  (a place or part of a title), **Shift+M** to pick an item up and walk it
  through the list by ear, and **Ctrl+X**, **Ctrl+V** and **Ctrl+Shift+V** to
  cut and paste after or before a row. **Ctrl+Shift+Right** and
  **Ctrl+Shift+Left** move rows between the Playlist and Up Next. Every move
  says the new place and neighbour, never the title your screen reader
  already read, and you stay on the item you moved.
- **Ctrl+Z** and now **Ctrl+Y** undo and redo every change to either list,
  moves between them included.
- **Up Next is kept** as you change it. **Clear Up Next**
  (**Alt+Shift+Delete**) can be undone; **File > Save Up Next as
  Playlist...** (**Ctrl+Alt+Shift+S**) and **Load Playlist into Up Next...**
  (**Ctrl+Alt+Shift+O**) save and load it. Playlists save as M3U8 or XSPF.
- **Queue from outside:** `--queue` and `--play-next` on the command line,
  queued by a running Player without taking the focus; files dropped on Up
  Next; **Q** and **Shift+Q** in the Book Library; and the voice commands
  "queue this", "play this next" and "what's next".
- **Where Am I?** (Enter on the Deck) ends with what comes next, and the tray
  menu has an **Up Next** submenu of the next ten items.

### QUILL Player 2.0: the Deck, the Playlist and the Winamp keys (2026-12-15)

Version 2.0.0, build 1. Quill Media Player is now **QUILL Player**. Your
books, bookmarks, places and settings carry over; only the name changed.

- **The Deck.** Focus starts on one control that is the player: its name is
  what is playing, its value is where you are and whether it is playing. It
  never chatters while it plays. On the Deck, **Up** and **Down** are the
  volume, **Space** plays or pauses, **Enter** says where you are, **Home**
  and **End** go to the start and the last ten seconds, **Page Up** and **Page
  Down** change track, the top-row digits jump to 0 to 90 percent, and
  **Ctrl+Alt+Left** and **Ctrl+Alt+Right** change chapter.
- **The Playlist**, after the Deck in the Tab order: one row per track, with
  its length and whether it is playing, paused or played. Enter plays a row;
  **Insert** and **Shift+Insert** add files or a folder after the selection;
  **Delete** removes rows (never the files); **Alt+Up** and **Alt+Down** move
  them and say only the new place; **Ctrl+Shift+1** to **3** sort;
  **Ctrl+Shift+R** randomises the list; **Ctrl+Z** undoes, again and again;
  **Ctrl+S** saves it as M3U8 and **File > Open Playlist...** (Ctrl+Alt+O)
  reads M3U, M3U8, PLS and XSPF. **Alt+E** goes there, or hides it from
  inside it; **Escape** goes back to the Deck.
- **Shuffle, Repeat and Stop After Current** (R, S, Ctrl+V), on the same play
  order rules as Quill Radio. When a track ends the next one plays and you
  hear its title; shuffle and repeat are kept for next time.
- **The Winamp keys, completed.** **Ctrl+L** is **Open Location**: play an
  https address, already filled in when one is on the clipboard. The **Book
  Library** moved from Ctrl+L to **Alt+L**. **Shift+L** opens a folder as a
  book (Ctrl+Shift+O still does), **Alt+3** is **File Info**, **Alt+G** goes to
  the equalizer and effects, **Shift+T** says the total length, and the numpad
  works on the Deck and in the Playlist.
- **X starts a playing song again, as in Winamp, and leaves a book alone**
  ("Already playing"). Anything with chapters, an M4B, a DAISY book, a folder
  opened as a book, or anything longer than ten minutes is a book. Change the
  ten minutes in Preferences: **Treat items longer than this as books**.
- **New menus.** File, **Play**, **Sound**, **Playlist**, Navigation, View, AI,
  Help and Window, every row showing its key. Playback became Play; Go to
  Position and Back to Where I Was moved to Navigation; **Navigation > Go to
  the Deck** keeps Ctrl+Alt+P; **Sound > Mute or Unmute** is Ctrl+M; **Help >
  Winamp Keys...** (Ctrl+F1) lists every key.
- **The speed keys**, as in QUILL Cast and Quill Radio: **Ctrl+Shift+Up** and
  **Ctrl+Shift+Down** (period and comma too, and Shift+Up, Shift+Down and
  Backspace on the Deck), moving by your Speed Steps, and **Sound > Set
  Speed...** (Ctrl+Alt+Shift+Up) for a typed speed or a change such as x2 or
  +20%. A speed between the quarter steps is kept exactly and shown.
- **Delete, Insert and Alt+Up/Down only edit the Playlist from inside it.**
  Pressed anywhere else they say so, and Alt+Down still opens a drop-down.
- **Alt letters on the Audio page moved** so the Winamp keys can have theirs:
  Equalizer preset is Alt+Q, Normalize loudness Alt+Z, and Skip silence has
  none (Tab to it).

### Speed goes from 0.25 to 5 times (2026-12-15)

- **The Speed choice now offers twenty speeds**, a quarter step apart from
  0.25 to 5 times, with the pitch kept. It went from 0.5 to 3 before.
- **Faster than 5 times, if you want it**: Preferences > **Fastest Speed...**
  sets any top speed up to 100 times, and the Speed choice goes on in whole
  numbers up to it. **Speed Steps...** beside it chooses how far the speed
  keys move in the Quill apps that have them. Both are shared by every Quill
  app.
- **Say a speed**: with voice commands on, "speed 2.5" or "play at four and a
  half times" sets it, and "faster" and "slower" move one row.
- Without the mpv playback engine, Windows plays up to 4 times; asking for
  more says so instead of quietly playing slower.

### Its own installer (2026-12-15)

- **QUILL Player installs on its own.** It has a Windows installer
  (`Quill-Player-Setup-Shared-2.0.0.exe`) and a portable zip
  (`Quill-Player-Portable-2.0.0.zip`), like the other QuillVille apps. The
  program is `QuillPlayer.exe` and the Start menu entry is QUILL Player. Both
  carry libmpv, so audio effects, gapless playback and every format the engine
  plays work without downloading anything. The installer offers a desktop
  icon and to start the player when it finishes, as checkboxes a screen
  reader announces.

### The Command Palette key (2026-12-14)

- **Help > Find a Setting or Command** opens on Ctrl+Shift+P, the key that
  opens the Command Palette in every QUILL app. It was Ctrl+Alt+Shift+S.

### No more QuillVille menu (2026-12-01)

- The QuillVille menu (Alt+Q) and its Ctrl+Alt+Shift+F7 to F11 keys are
  gone. Open the other QuillVille apps from the Start menu.

### A missing file says so, never "Playing" (2026-11-28)

- In a book of several files, a track whose file was moved or deleted after
  the book was opened used to show "Playing" on the status bar, and moving
  to it on its own said "Next", while nothing played. It now says, on the
  status bar and aloud, "Chapter 2: audio file missing. If you moved the book,
  open it again from its new folder." A file the player refuses says "Could
  not play" rather than "Playing".
- **LibriVox results** with no recording yet now end "no audio to play", so
  you know before you press Play (FUX-13).
### Back to where you were, and the right place to resume (2026-11-24)

- **File > Back to Where I Was** (Alt+Left) returns to where you were before
  Go to Position or a chapter chosen in the Chapters tree, even one in another
  file of the book, and says the time. Press it again to return. Before, a
  jump was one-way.
- **Go to Position says where you landed once.** It said the time twice.
- **A book of several files saved its place under the wrong file.** The time
  in track four was saved as the place in track one, so reopening the book put
  you in track one at track four's time. Each file now keeps its own place.
- **A DAISY book now picks up where you left off.** It always started at the
  beginning. One made of several files opens in its first file, at your place
  in that file.
- **A finished book starts again from the beginning.** The place kept saving
  after the end, so the next open landed on the closing credits. Within twenty
  seconds of the end now counts as finished.

### With nothing open, the player opens on what begins (2026-11-24)

- With nothing open, every playback button is greyed, so focus fell to the
  Volume slider. Now the player opens with focus on a **Getting started**
  line before Now Playing, which says "Nothing is open yet. Open File (Ctrl+O)
  plays a file, or Open Folder as Book (Ctrl+Shift+O) plays a folder in
  order." It goes away when something opens, and from then on focus goes to
  the playback controls as before (FUX-09).

### Move by bookmark, and hear where you landed once (2026-11-23)

- **Navigation > Next Bookmark** (F2) and **Previous Bookmark** (Shift+F2) move
  from bookmark to bookmark without opening the list, the keys QUILL uses. Each
  says the note, "bookmark 2 of 5" and the time. Choosing a bookmark in the list
  now says its note too, not only the time.
- **Chapter moves say their place**: "The Return, chapter 12 of 30, 14 minutes 5 seconds long.".
  Previous that restarts the chapter you are in used to say nothing; it says
  the chapter now.
- **The arrow keys say the new position once.** They said the time twice, once
  as a timestamp and once as elapsed or remaining.
### Exports say where (2026-11-23)

- Export Bookmarks and Export Sync Bundle say the file and its folder once
  the file is written: "Exported 4 bookmarks to marks.md in Documents." Both
  are kept in Help > Activity... (Shift+F9, new on the Help menu with Repeat
  Last Result, F9) with Open Folder.

### Listen to a document with Scribe for Documents (2026-11-21)

- **File > Listen to a Document with Scribe for Documents...** (Alt+Shift+F6)
  sends a document you choose to Scribe for Documents, with MP3 audio and
  DAISY (text and audio) checked, and opens the DAISY book with its headings
  as chapters when it is ready: "The DAISY book is open in Media Player, 24
  headings, at the start. Press Alt+A to play." It opens by itself only when
  the Player is the window you are in, with no dialog open and nothing
  playing; otherwise the sentence says to open it from Conversions on This Computer.
- **File > Scribe for Documents** holds Conversions on This Computer, Documents in My Scribe
  Account, Scribe Status, Repeat Last Scribe Message and Scribe for
  Documents Options, on Alt+Shift+F7 to F11.
- **A DAISY zip or `.ncx` on the command line opens as a book.** QUILL's Send
  to Media Player used to hand the Player a `.ncx` it tried to play as audio.
  A zip that is not a DAISY book is left alone and named; a DAISY 2 book is
  named as one.
- F1 in every Scribe window says what the window is for.

### A setting that cannot be saved is said (2026-11-20)

- If the output device you choose cannot be saved (a full disk or a
  locked file), Activity now says so once, with Retry and Open Folder,
  instead of forgetting it silently at the next start. The device stays
  in use for this session, and Retry keeps the player's other settings.

### Opening

- **Play a web address.** Give Quill Media Player an https address, on the
  command line or from QUILL's WordPress player (Open in Quill Media Player),
  and it streams it straight away; nothing is downloaded. Plain http
  addresses are refused with the reason.
- **A second launch hands over its file.** Opening a file or address while
  the Player is already running now plays it in the running window. Before,
  the second launch did nothing.
- **A single file says "file", not "book".** "End of file" and "in the file"
  for a file with no chapters; audiobooks keep their book wording. Go to
  Position also works on a stream now.

### Sound

- **A second sound scheme: VS Code Signals** (2026-11-02). Quill Media Player
  plays the QUILL family's sound scheme, and there are now two: Ink, still the
  default, and VS Code Signals, the accessibility signal sounds from Visual
  Studio Code, used under the MIT licence. Choose in the Sound Scheme window
  of QUILL or QUILL Lite, or in QUILL's setup wizard, and Quill Media Player
  plays it from the next time it starts. Anything it has no sound for stays
  quiet, or is spoken instead.

### AI

- **Choose Your AI.** The player now has an AI menu (Alt+I) and uses the AI you
  pick for it: QUILL's free AI, your ChatGPT plan, GitHub Copilot, Codex or your
  own key. It signs in on its own, as QUILL Media Player. Which AI Am I Using is
  Ctrl+F8 and Choose Your AI is Ctrl+Shift+F8, because Ctrl+1 to Ctrl+9 belong
  to the Window menu here. A new AI line in the main window says which AI is in
  use; Enter on it opens Choose Your AI.
- **Summarize This Chapter (AI) and AI Recap of Where I Am work on any AI.**
  Same place in the Playback menu, same keys (Ctrl+Alt+C and Ctrl+Alt+R), but
  they no longer need a key set up in QUILL's AI Hub. The answer is read aloud
  and shown in a window you can copy from, instead of a message box. The text
  still comes from the book or a transcript made on your computer, audio never
  leaves, and protected BARD content is still refused.
- **Ask** (Ctrl+Shift+8) about the book you're listening to: the title, the
  chapter, your place and the chapter list go with each question.
- **Find the Part Where...** (Ctrl+F3, AI menu): tell it the place you want
  ("the chapter where the storm starts", "my bookmark about the map") and the
  AI works it out from the chapter list, your bookmarks and their notes, then
  asks "Go to 1:02:30 in The Voyage." before it jumps there the way Go to Position
  does. There is no transcript to search, so it finds places by chapters,
  bookmarks and times. Needs GitHub Copilot or Codex; with another AI the item
  says "(needs Copilot or Codex)" and sends nothing.
- **Where am I? lost its Alt letter.** Alt+I now opens the AI menu. Tab to the
  button, or press Shift+F6 to hear the status bar.

## 1.0.0

Testing build: **1.0.0 (build 2)**. Quill Media Player has not been published yet: the other QuillVille apps do not list it in their QuillVille menus, and QUILL's **Tools > Media > Media Player** row appears once it is released. Everything below is in the build.

### Since build 2 (2026-10-30 and 2026-10-31)

- **Host-runtime licensing.** The QuillVille Runtime includes PyMuPDF 1.28.2
  under AGPL-3.0 through the shared GLOW dependency; the player does not itself
  expose GLOW. Its exact source, and that of every other GPL, LGPL or AGPL
  part, is published with each release. (This said Media Player had no
  separate installer; it has had one since 2026-12-15.)
- **Controls that had no label now have a spoken name** (2026-10-30).
  JAWS, NVDA and Narrator used to announce them as a bare role, such as
  "edit" or "list". Now playing, the Chapters tree and the Bookmarks list now say what they are.
- **Sharp text at any display scaling** (2026-10-31). QUILL Media Player now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off,
  for diagnosing a display problem (#1702). User guide: "Text looks blurry, or a window is the wrong size".

### Opening and listening to books

- **Open what you have.** **Open File** (Ctrl+O) plays an audio file or audiobook (MP3, M4B, M4A, AAC, OGG/Opus, FLAC, WAV and more); **Open Folder as Book** plays a folder of audio as one book; **File > Open DAISY Book...** reads a DAISY book's heading structure from its `.ncx`, single-file and multi-file alike.
- **The Book Library.** **File > Book Library...** (Ctrl+L) searches the free LibriVox catalog; pick a book and press Play, and its sections appear in the Chapters tree.
- **Chapters as a tree.** A multi-level table of contents keeps its parts with their chapters nested beneath; a flat book shows one level. Z and B (or the Previous chapter and Next chapter buttons) move by chapter and announce it, Enter in the tree jumps, and a book split across several files loads the right file. When one track finishes, the player rolls into the next.
- **Go to Position** (Ctrl+G): Hours, Minutes and Seconds fields, or a timecode typed as `1:23:45`, `83:45`, `5025` or `1h23m45s`. A time past the end says so and moves you to the end.
- **Picking up where you left off.** A book you have heard before resumes where you stopped, announced as a welcome back. Your place is saved every fifteen seconds and again when you close the player, and it is tied to the audio itself, so a moved or renamed copy of the same recording resumes while a different recording of the same title keeps its own place. A position in the first few seconds is not kept.
- **Sleep timer.** **Playback > Sleep Timer** stops after 15, 30 or 60 minutes, or at the end of the chapter, then pauses, saves your place and says goodnight.
- **Lyrics** (2026-10-15). **Playback > Lyrics...** (Ctrl+Alt+L) shows the words of the playing song from LRCLIB, found from the file's tags or an "Artist - Title" file name. With timed words, **Current line** shows the line being sung and **Follow playback** keeps the cursor on it; nothing is read out as lines change, and **Say Current Line** speaks the line once. Lyrics are looked up only when you ask, never in Safe Mode, and kept in memory only.

### Bookmarks and notes

- **Bookmarks** with Ctrl+B, or with a note on Ctrl+Shift+B; **Navigation > Edit Bookmark Note...** (Ctrl+Alt+N); **Navigation > Go to Bookmarks List** (Ctrl+Alt+M) and back to the player controls with Ctrl+Alt+P. Ctrl+Shift+C copies a paste-ready `[1:23:45] note — Title` line for a QUILL document.
- **Export and sync.** **File > Bookmarks & Sync** exports a book's bookmarks to Markdown (Ctrl+Alt+E) and exports (Ctrl+Alt+S) or imports (Ctrl+Alt+I) a sync bundle that moves bookmarks between machines, merged on import and never overwriting.
- **Hearing your notes as you reach them.** A bookmark with a note is read aloud when playback reaches it, on by default under **Playback > Read My Notes Aloud as I Reach Them**. Only bookmarks with a note speak, a label is read first (or "Note:" without one), and seeking, skipping back or pausing never triggers or repeats one.

### Sound, volume and the sliders

- **Volume, speed and the Audio page.** Ctrl+Up and Ctrl+Down change the volume from anywhere in the window, the Mute button mutes and unmuting restores your level, and volume is remembered per book. Speed runs from 0.5x to 3x, pitch preserved. The Audio page has volume boost and loudness normalization, a 10-band equalizer whose bands speak their gain in decibels (presets Flat, Voice, Bass, Treble, Night and Podcast), and skip silence. These run on the bundled libmpv engine; where it cannot load they are disabled and the player says why.
- **Up is more on every slider, and Slider Keys to choose** (2026-09-28, 2026-10-26). Up and Page Up raise the position and volume sliders and Down and Page Down lower them, and Home and End go with them: Home is full volume, 100 percent, and End is 0. **File > Preferences...** (Ctrl+,) has a **Slider Keys...** button that chooses between **Up is more** (the default) and **As Windows sliders** (Down, Page Down and End raise a slider; Up, Page Up and Home lower it). It is one choice for every Quill app at once. Right is always more and Left less, each key press tells the screen reader the new value, and Ctrl+Up and Ctrl+Down are not changed.
- **Where the player's own sounds play.** **App Sounds Play On...** in Preferences sends the earcons to the book's own device (the default), the system default, any sound card or headset by name, or nowhere. **Alt+Shift+M** (**Playback > App Sounds**) turns them off and back on. If the chosen device is unplugged the sounds play on the system default and the player says so once. **Playback > Audio Output Device...** (Ctrl+Shift+K) chooses where the book plays.

### The window and the keyboard

- **Winamp's classic keys.** X plays, C pauses, V stops (Shift+V too), B and Z step track or chapter, Left and Right seek five seconds (thirty with Shift) and T says the time elapsed or remaining, on the same letters as Quill Radio's Recordings player and QUILL Cast.
- **Alt letters that do not fight the menus** (2026-10-17). Alt+P pressed Play instead of opening the Playback menu, and Alt+V, Alt+W, Alt+F and Alt+N did the same to View, Window, File and Navigation. The menus keep their letters and the buttons moved: Play or Pause is Alt+A, Stop Alt+T, Previous chapter Alt+C, Next chapter Alt+X, Rewind Alt+R, Forward Alt+O, Where am I? Alt+I, Mute Alt+U, Speed Alt+D, Add Bookmark Alt+M, Remove Bookmark Alt+K, Equalizer preset Alt+E, Volume boost Alt+B, Normalize loudness Alt+L and Skip silence Alt+S.
- **Arrows that belong to the focused control** (2026-10-17). In the Chapters tree Left closes a part and Right opens it, the sliders keep their arrows (so Left on the volume slider is quieter rather than a seek), and Left and Right change page on the Chapters, Bookmarks and Audio tabs.
- **The status bar.** State, Position, Chapter, Sleep and Backend fields: F6 (**Navigation > Review Status Field**) moves across them and Shift+F6 (**Navigation > Read Status Bar**) speaks them all.
- **Tray and show-and-hide key.** The player lives in the notification area; **File > Minimize to Tray** (Ctrl+W) keeps it playing and Exit (Ctrl+Q) quits. **File > Show and Hide Key...** (Ctrl+Alt+Shift+H) chooses a key that shows and hides the player from any program; there is none until you choose one. Ctrl+Alt+Shift+P, which earlier builds used, belongs to other QuillVille apps and is off, and the player says so once after the update.
- **Mini Player and views.** **View > Mini Player** (Ctrl+Shift+M), **Compact Mode** (Ctrl+Alt+K), **Magical Mode** (Ctrl+Shift+G, a spoken welcome-back recap) and **Always on Top** (Ctrl+Shift+T).
- **Preferences** (Ctrl+,) gathers the Audio Output Device..., App Sounds Play On... and Slider Keys... buttons, a "This session only" box, and a **Find a setting** box that also reaches the Audio page.

### AI and voice

- **Summarize This Chapter (AI)** and **AI Recap of Where I Am** in the Playback menu, using the AI set up in QUILL's AI Hub; for pure audio they transcribe the passage first. Off in Safe Mode, and never run on protected BARD content.
- **Voice commands.** **Listen for a Command** (Ctrl+Shift+L) transcribes a spoken command offline with a small speech model while the book is ducked, never paused; **Type a Voice Command** (Ctrl+Shift+V) takes it typed. Commands such as "next chapter", "go to 1:20:00", "bookmark this" or "sleep in twenty" all also have a key or menu row.

### Help

- **Help > What's New** (Ctrl+Shift+F1) opens this changelog in your browser, on the same key as every other Quill app. Until this file was written, the player had no changelog and the command said it was not found in the build.
- **Help > Find a Setting or Command** (Ctrl+Alt+Shift+S) searches every menu; **Help > Get Help from Support...** (Ctrl+Alt+F2) writes a message to Community Access in your own mail program; **Help > Check for Updates...** (Ctrl+Alt+U) and **About** (Ctrl+Alt+A).

### Privacy and safety

- No network calls except to the sources you choose, and no telemetry. Safe Mode turns off every network source; local playback still works. BARD sign-ins and keys live only in the operating system's secure vault.
