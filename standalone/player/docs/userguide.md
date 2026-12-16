# QUILL Player — User Guide

QUILL Player is an accessible player for music, audiobooks and any other audio,
built for people who read with a screen reader and a braille display. If you
grew up on Winamp, it answers to the keys already in your fingers. Everything
works from the keyboard, everything important is spoken, and nothing hides
behind a mouse-only control. This guide explains every feature and every
shortcut, names every safeguard, and says honestly what is here today and what
is still to come.

Until version 2.0 it was called Quill Media Player. Your books, bookmarks,
places and settings carried over as they were; only the name changed.

You can use the player two ways — both run the same code and share the same
library, bookmarks, resume positions, and settings:

- **Inside QUILL** — from the Tools menu / command palette.
- **As its own app** — **QUILL Player**, a tray-resident window you can open
  on its own from the Start Menu.

A book you start in one continues in the other, at the same place.

> **What's available now.** Nearly everything in this guide is built: the **Deck**
> and the **Playlist**, the Winamp keys, playback and **chapter navigation as a tree**,
> resume, bookmarks, **Go to Position (H:M:S)**, **Open Location** for a web address,
> the **10-band equalizer and DSP**, **DAISY navigation** (single- and multi-file), the
> **Book Library** (LibriVox), the **sleep timer**, the **mini-player**, the
> **multi-field status bar** (F6 review), the Magical **welcome-back** recap, the **AI
> chapter summary/recap**, and **voice commands** — both hands-free (offline, with QUILL's speech
> engines) and say-or-type. **Up Next** plays your queue before the Playlist
> carries on. You can name a Playlist and keep its play order. The always-on
> hotword and BARD sources are still future features.

---

## 1. Getting started

### Install and launch

- **From source (developers):** from the repository root,
  `pip install -e ".[ui]"`, then run `python -m quill.apps.player` (or, inside the
  standalone folder, `python -m quill_media_player`).
- **Installed build:** open **QUILL Player** from the Start Menu. The other
  QuillVille apps have no menu that opens it.
- If you type `! python -m quill.apps.player` in QUILL's prompt, it launches in
  this session so its output lands right here.

### First run

Until you open something, the player opens with focus on a line called
**Getting started**, just before the Deck, which reads "Nothing is open
yet. Open File (Ctrl+O) plays a file, or Open Folder as Book (Shift+L)
plays a folder in order." Press **Ctrl+O** to choose a file, or **L**, Winamp's
key for the same thing. The Getting started line goes away as soon as something
opens, and from then on the player opens with focus on the **Deck**.

---

## 2. The window, by ear

Moving through the window with Tab, you meet these in order:

1. **The Deck** — the player itself. Your screen reader calls it a slider: its
   name is what is playing (and the chapter, in a book with chapters), and its
   value is where you are and whether it is playing or paused, for example
   "12 minutes 5 seconds of 58 minutes, playing". It does not chatter while it
   plays; it tells you the place each time you land on it or ask. Section 4
   lists its keys.
2. **The Playlist** — a list of what will play, one row per track, with its
   number, title, length and whether it is playing, paused or played. Section
   3a is all about it.
3. **Playback controls** — Play/Pause, Stop, Previous/Next chapter, Rewind,
   Forward, "Where am I?", Mute, the position slider, the Speed choice and the
   volume slider. Everything they do, the Deck does from the keyboard too; they
   are here for anyone who prefers buttons.
4. **Now Playing** — a review-only line with the title, and (as they arrive)
   author/narrator, source, and format. Arrow through it to read it.
5. **Content area** — three pages: Chapters, Bookmarks and Audio. Press
   Ctrl+Tab to move between them. The Book Library is a window of its own
   (**File > Book Library...**, Alt+L).
6. **AI** — a read-only line saying which AI the player uses, if any. Press
   Enter on it to open Choose Your AI (Section 13b).
7. **Status bar** — live state you can review field by field (Section 11).

Wherever you are, **Ctrl+Alt+P** (**Navigation > Go to the Deck**) brings you
back to the Deck, and **Alt+E** (**View > Playlist**) takes you to the Playlist.

### The menus

Press Alt (or F10) to reach the menu bar, Left and Right to move between the
menus, and Down to open one. Every row shows its key, so a walk through the
menus is also a way to learn them.

- **File** (Alt+F) — Open File (Ctrl+O), Open Folder as Book (Shift+L), Open
  Location (Ctrl+L), Open DAISY Book (Ctrl+Alt+D), Book Library (Alt+L), Open
  Playlist (Ctrl+Alt+O), Save Playlist (Ctrl+S), File Info (Alt+3), Edit Selected Tags (Ctrl+Shift+E), Scribe for
  Documents, Bookmarks & Sync, Playlists, Recent, Preferences (Ctrl+, or
  Ctrl+P), the Show and Hide Key,
  Minimize to Tray (Ctrl+W) and Exit (Ctrl+Q).
- **Play** (Alt+P) — Play (X), Pause (C), Stop (V), Stop with Fade (Shift+V),
  Stop After Current (Ctrl+V), Previous Track (Z), Next Track (B), Jump to File (J), Jump to Time
  (Ctrl+J), Shuffle (R), Repeat (S), the Sleep Timer, Read My Notes Aloud, the
  two AI recaps, voice commands and Lyrics.
- **Sound** (Alt+S) — Volume Up (Ctrl+Up), Volume Down (Ctrl+Down), Mute or
  Unmute (Ctrl+M), Faster (Ctrl+Shift+Up), Slower (Ctrl+Shift+Down), Set Speed
  (Ctrl+Alt+Shift+Up), Speed, Pitch, Remember, ReplayGain, Gapless Audio, Crossfade, Effect Presets,
  Effects for This Item,
  Equalizer and Effects (Alt+G), Audio Output Device
  (Ctrl+Shift+K) and App Sounds (Alt+Shift+M).
- **Playlist** (Alt+Y) — Add Files (Insert), Add Folder (Shift+Insert), Remove
  from Playlist (Delete), Move Up (Alt+Up), Move Down (Alt+Down), Sort, Randomise
  Order (Ctrl+Shift+R), Undo (Ctrl+Z) and Clear Playlist (Ctrl+Shift+Delete).
- **Navigation** (Alt+N) — Go to Position (Ctrl+G), Back to Where I Was
  (Alt+Left), Previous Chapter (Ctrl+Alt+Left), Next Chapter (Ctrl+Alt+Right),
  Chapters (Ctrl+Alt+H), Chapter Edits, the bookmark commands, Skip Amount, Skip Back,
  Skip Forward, Time Left at This Speed, Where Am I? (Ctrl+Alt+W),
  Go to the Deck (Ctrl+Alt+P), and the status bar keys
  F6 and Shift+F6.
- **View** (Alt+V) — Playlist (Alt+E), Elapsed or Remaining Time (T), Mini
  Player, Compact Mode, Magical Mode and Always on Top (Ctrl+Alt+Shift+T).
- **Plugins** (Alt+J) has Track Facts, sharing and settings for audio effects.
- **AI** (Alt+I), **Help** (Alt+H) and **Window** (Alt+W). Help has **Winamp
  Keys...** (Ctrl+F1), the whole key map in a window you can read line by line
  and copy.

For example, to set the sleep timer: press Alt+P for the Play menu, then T for
Sleep Timer.

---

## 3. Opening things to play

- **Open File** — **Ctrl+O**, or **L**. Choose an audio file or audiobook (MP3,
  M4B, M4A, AAC, OGG/Opus, FLAC, WAV, and more). It becomes the Playlist.
- **Open Folder as Book** — **Shift+L** (Ctrl+Shift+O still works too). Point
  it at a folder of audio and it plays the files in order as one book. To queue
  the folder instead, hold **Shift** as you press **Enter** to confirm the
  folder. You can do the same in Open File.
- **Open Location** — **Ctrl+L**, as in Winamp. Type or paste the address of a
  file or stream on the web; it must start with https. If you have just copied
  an https link, it is already in the box, so Ctrl+L then Enter plays it.
- **Open DAISY Book** — **File > Open DAISY Book…** (Ctrl+Alt+D). Choose the
  book's `.ncx`; the player reads its heading structure into the Chapters tree
  (single- and multi-file DAISY audio books).
- **Book Library** — **File > Book Library…** (Alt+L). Search the free
  **LibriVox** catalog, pick a book, and press **Play**; its sections appear in
  the Chapters tree and the Playlist. A result with no recording yet ends "no
  audio to play". If you used an earlier version, the Book Library was on
  Ctrl+L; that key is Open Location now, as it is in Winamp.
- **Open Playlist** — **File > Open Playlist...** (Ctrl+Alt+O) reads an M3U,
  M3U8, PLS or XSPF playlist, or a CUE sheet. Player keeps local files and
  https addresses and tells you how many entries it skipped. Keep the CUE
  sheet with its audio files. Use the Chapters page to find a track in a
  single recording.
- **From inside QUILL** — open the player from **Tools > Media > Media Player**; it
  launches this same app and shares your library, bookmarks, and positions.
- **BARD** — arriving once the NLS BARD contract lands.

When you open a book you've heard before, it **resumes exactly where you left
off** — you don't have to find your place again. Your place is saved every
fifteen seconds while you listen and again the moment you close the Player, so
closing never loses the last few seconds.

---

### Which files can I open?

- **Audio** includes MP3, MP2, AAC, M4A and M4B (including Apple Lossless),
  Ogg, Opus, FLAC, WAV, WMA, AIFF, APE, WavPack, MKA, AC-3, E-AC-3,
  DTS, AMR, AU, CAF, Musepack, TTA and Speex.
- **Video soundtracks** include MP4, M4V, MKV, WebM, AVI, MOV, WMV, FLV,
  MPEG, TS and 3GP. Player plays the sound.
- A file must contain readable audio. If the fallback Windows player
  (wx.media) cannot open a format, the message identifies the file and
  suggests the libmpv engine. MIDI needs a sound font. This build also
  leaves out audio CDs.

### Find something you played before

Choose **File > Recent**. In each list, use Up and Down to choose a row.
**Enter** plays it. **Q** adds it to Up Next, or takes it out again.
**Shift+Q** puts it first. Escape returns to Player.

- **Recently Played** (**Ctrl+Alt+Shift+R**) lists up to 50 items, newest
  first. **Ctrl+Alt+Shift+L** opens the last one again.
- **In Progress** (**Ctrl+Alt+Shift+I**) shows local items that have a
  saved place and can still be found. Enter resumes at that place.
- **Favourites** (**Ctrl+Alt+Shift+F**) holds your own choices. Use
  **Ctrl+Alt+Shift+B** on a row in either main list to add or remove it.
  In Favourites, Delete removes a favourite even if the file has moved.
- **Folders** (**Ctrl+Alt+Shift+D**) lists folders from your recent items
  and favourites. Enter opens a folder as a book. Q queues its files.
- **Clear Recently Played** (**Ctrl+Alt+Shift+Delete**) asks first. It
  leaves your files, listening positions, playlists and favourites alone.

These lists stay on this computer. Web links with a query or a fragment
can contain a private key. Player skips them in this library, including
when it saves your current Playlist.

### Keep more than one Playlist

Build a Playlist, choose **File > Playlists** (**Ctrl+Shift+N**) and
press **Ctrl+N**. Type a name, then press Enter. Escape returns to Player.
The named list is now active. It saves as you edit it. Each list keeps its
own order, including Shuffle (**R**) and Repeat (**S**).

Open Playlists again to hear which list is active. Use **Enter** to
play the chosen list, **F2** to rename it or **Delete** to remove its
name after a check. The files stay on disk. Opening a new file starts a
separate list. The next time Player starts it shows your last Playlist
and waits for you to play it.

### Send a feed or station to another app

Open an OPML file to pass a list of shows to **QUILL Cast**. Open an M3U,
M3U8 or PLS list of web stations to send it to **Quill Radio**. Player
asks first. For a station list, No keeps the list in Player.

For a feed or station link it recognises, Player asks before replacing
your clipboard with the address and opening the other app. In Cast press
**Ctrl+N** to add the feed. In Radio paste it in **Add Custom Station**.
You can decline. Player does not subscribe you.

## 3a. The Playlist

The Playlist is the list of what plays, in order. Opening a file makes a
Playlist of one; opening a folder or a book with several files makes one row
per file. When a track ends, the next one starts and you hear "Next:" and its
title. After the last one you hear "End of playlist" (or "End of book").

Press **Alt+E** to go to it, or Tab from the Deck. Up and Down move through it,
your screen reader reads each row, and **Enter** plays the row you are on from
its start. **Escape** takes you back to the Deck. Press Alt+E while you are in
the Playlist and it hides, and you are back on the Deck; press Alt+E again to
bring it back.

Changing it:

- **Insert** adds files after the row you are on; **Shift+Insert** adds a whole
  folder. Choose Yes to include subfolders or No for just this folder. You
  hear how many were added, where, and the names Player skipped. Cancel
  leaves both lists unchanged.
- **Delete** takes the selected rows off the Playlist. It only works in the
  Playlist: pressed anywhere else, it does nothing but tell you so, so it can
  never remove a track you were not looking at. The files themselves are
  never touched. You hear "Removed Arrival. Ctrl+Z puts it back."
- **Alt+Up** and **Alt+Down** move the selected rows one place. You hear only
  the new place, because your screen reader already reads the title: "2 of 9,
  after Departure". At the top or bottom you hear "Already at the top".
- **Ctrl+Shift+1**, **Ctrl+Shift+2** and **Ctrl+Shift+3** sort by title, by file
  name, and by folder and file name. Numbers sort the way people count, so
  Track 2 comes before Track 10.
- **Ctrl+Shift+R** puts the list itself in a new random order. (Shuffle, R,
  is different: it changes the order things play in and leaves the list as it
  is.)
- **Ctrl+A** selects every row, and you hear how many.
- **Ctrl+Z** undoes the last change, again and again, and says what it undid.
  **Ctrl+Y** does it again.
- **Ctrl+Shift+Delete** clears the whole Playlist. Ctrl+Z brings it back.
- **Ctrl+S** saves the Playlist as an M3U8, M3U, PLS or XSPF file, which other players
  read too.

Moving rows further, cutting and pasting, and queueing them in Up Next are in
the next chapter, because the same keys work in both lists.

The Applications key (or Shift+F10) on a row opens its menu: Play, Queue,
Play Next, File Info, Show in Folder, Remove, Move to Up Next, Cut, the two
Pastes, Move To and Pick Up to Move.

### The play order: Shuffle, Repeat and Stop After Current

- **R** turns **Shuffle** on and off. Shuffle plays every row once, in a random
  order, and **Z** goes back through that same order, so you can return to the
  song you just heard.
- **S** steps **Repeat** through off, the whole Playlist, and this track. The
  Play menu row says which: "Repeat: all".
- **Ctrl+V** is **Stop After Current**: the player stops when this track ends,
  once, and then the setting turns itself off.

Shuffle and Repeat are kept for next time; Stop After Current is not.

---

## 3b. Up Next

Up Next is the queue: the things you want to hear **next**, before the
Playlist carries on. It is Winamp's queue under a plainer name. Press **Q** on
a Playlist row and that track jumps the line; when the one playing now ends, it
plays, and then the Playlist picks up where it was.

### Where it is

Up Next is the list straight after the Playlist. Tab from the Playlist reaches
it, and **Ctrl+Shift+Q** goes straight there from anywhere in the window (the
same key QUILL Cast and Quill Studio use for their queues). **Escape** takes
you back to the Deck, as it does from the Playlist.

Its name tells you how much is queued, so arriving on it answers that before
you press a key: "Up Next, 3 items", or "Up Next, empty". When it is empty it
holds one row that says what to do: "Nothing queued. Press Q on a playlist item, or Shift+Q to
play it next."

Up Next is always there, even when it is empty, so the order you Tab through
never changes under you.

### If Up Next cannot open its saved list

Player tells you if it has to start with an empty queue. At the next save
it keeps a damaged file in your Player data folder and tells you the name,
such as player_up_next.json.bad-1. That copy can help with recovery.

If the file is locked or Player cannot keep the copy, it leaves the
original alone. Use **File > Save Up Next as Playlist**
(**Ctrl+Alt+Shift+S**) to keep your new choices before closing. Retry the
save in Activity. If the original list becomes readable again, restart
Player to open it. You can load the playlist you saved into Up Next.

### Putting things in it

- **Q** on a Playlist row adds it to the end of Up Next: "Queued, 3rd". Press
  Q again on a row that is already queued and it comes off: "Taken off Up
  Next". Select several rows first and Q queues them all, in order: "4 queued,
  3rd to 6th".
- **Shift+Q** puts it at the top instead, to play next: "Plays next".
- **Ctrl+Shift+Right** moves the selected Playlist rows out of the Playlist
  and onto the end of Up Next. **Ctrl+Shift+Left** in Up Next does the
  opposite: the item goes back into the Playlist, just after what is playing.
- **Insert** and **Shift+Insert**, pressed in Up Next, queue files or a whole
  folder rather than adding them to the Playlist.
- In an installed copy, select a file or folder in File Explorer, press
  **Shift+F10**, and choose **Queue in QUILL Player**. On Windows 11 check
  **Show more options**. The command leaves your default player alone. A
  portable copy can use the command line or paste instead.
- **Drop files** from File Explorer onto the Up Next list to queue them.
- **Ctrl+V** in Up Next queues files you copied in File Explorer.
- In the **Book Library** (Alt+L), **Q** on a result queues that book and
  **Shift+Q** plays it next. The dialog stays open, so you can queue several.
- **File > Load Playlist into Up Next...** (**Ctrl+Alt+Shift+O**) queues
  everything in a playlist file and leaves your Playlist alone.
- By voice: "queue this", "play this next", and "what's next".
- From a command prompt or a shortcut: `--queue` followed by files, folders
  or https addresses queues them, and `--play-next` puts them at the top. If
  QUILL Player is already running, it queues them without jumping in front of
  what you are doing, and tells you once what it queued.

On the Playlist, the Status column says where a queued row is waiting: "Up
next, 2nd".

### What plays when

- When a track ends, **Up Next plays first**, top to bottom. Each item leaves
  Up Next as it starts. When Up Next is empty, the Playlist carries on from
  the row after the one it was on, and you hear "Next:" and the title.
- **Shuffle and Repeat are the Playlist's only.** What you queued by hand
  plays in your order, every time.
- **Stop After Current** (Ctrl+V on the Deck) stops before Up Next too.
- **B** plays the next thing in Up Next first. **Z** goes back through what
  you actually heard, Up Next's items included.
- **X** with nothing open starts Up Next.
- **A book** in Up Next starts from the place you left it, and stays in Up
  Next, marked "In progress", until it is finished or you take it off. Its
  place is kept as it plays.
- **Enter** on an Up Next row plays it now; the rest stay queued.
- **Enter on the Deck** (Where Am I?) ends with what comes next: "Then: The
  Storm, and 3 more queued".
- The tray icon's menu has an **Up Next** submenu with the next ten items.
  Choosing one plays it now.

### Moving things, in either list

These keys work the same in the Playlist and in Up Next. Every move says one
line, the new place and the row it now follows, such as "2 of 9, after
Arrival". It does not say the title, because your screen reader already reads
the row you are on, and you stay on the item you moved, so pressing Alt+Down
five times moves the same song five places.

| Key | What it does |
|---|---|
| Alt+Up / Alt+Down | Move one place. Hold the keys to keep moving. You hear the final place when you let go |
| Alt+Page Up / Alt+Page Down | Move ten places |
| Alt+Home / Alt+End | Move to the top or the bottom |
| M | **Move To...**: type where it should go |
| Shift+M | **Pick up** the item and walk it through the list by ear |
| Ctrl+X, then Ctrl+V | Cut, then paste **after** the row you are on. **Ctrl+Shift+V** pastes **before** it |
| Ctrl+Shift+Right / Ctrl+Shift+Left | Move to Up Next / move to the Playlist |
| Delete | Take it off the list. The file itself is never touched; in Up Next, the Playlist keeps it |
| Ctrl+Z / Ctrl+Y | Undo / redo any change to either list, and hear what it was: "Undid move of The Storm" |

Several selected rows move together as one block, in their own order: "3
items, now 4 to 6 of 9". The track that is playing can be moved and keeps
playing. At the top or bottom you hear "Already at the top" or "Already at the
bottom", and nothing wraps round.

**Move To...** (**M**) opens a small window with one field. Type a place,
such as 1 for the top, last for the bottom, or any number, or type part of a
title: "after storm" or "before storm" (just "storm" means after it). When you
stop typing you hear how many places match and the first one, such as "3
places. 5 of 9, after The Storm". **Enter** moves the item to that first
place. To choose another, press **Down** to go into the list of matching
places, arrow to the one you want, and press **Enter**; typing there carries on
in the field. It is the quickest way across a long list.

**Picking up** (**Shift+M**) is for when you would rather hear the list go by.
You hear "Picked up The Storm. Up and Down to move it, Enter to drop, Escape
to put it back." Then **Up** and **Down** move the item itself one place at a
time, saying the row it now follows; **Page Up**, **Page Down**, **Home** and
**End** jump. **Enter** drops it ("Dropped, 7 of 12"), **Escape** puts it back
where it was ("Put back, 2 of 12"). Leaving the list any other way, with Tab,
a click or a key that goes somewhere else, also puts it back, and you hear
"Put back". While you hold an item, letters and the other move keys do
nothing, so nothing plays, stops or moves by accident; the first one you press
reminds you what you are holding. F1 and the Applications key still work.

**Select by ear.** In either list, press **Space** to select or unselect the
focused row. Use **Shift+Up** or **Shift+Down** for a range and **Ctrl+A** for
all rows. Press **/** (slash) to hear the count and up to five names. Space on
the Deck plays or pauses. **C** pauses or resumes from either list.

**Drag with a mouse.** Drag your selection to the line between two rows and
release. You can also drag from one list to the other. The same place is
announced as for a keyboard move. **Ctrl+Z** reverses the whole move.

**Cut and paste.** **Ctrl+X** marks the selected rows "Cut" in the Status
column. They stay where they are until you paste, so nothing disappears if
you change your mind; **Escape** cancels the cut. Move to any row, in either
list, and press **Ctrl+V** to paste after it or **Ctrl+Shift+V** to paste
before it. In the two lists, Ctrl+V always means Paste; on the Deck it is
still Stop After Current, as in Winamp. If nothing is cut, copy audio files in
Explorer. In either list, **Ctrl+V** puts them after the focused row and
**Ctrl+Shift+V** puts them before it. Without anything to paste, the list says
"Nothing to paste" and the stop setting stays as it was.

The letter keys and the move keys only act while you are in one of the two
lists. Pressed anywhere else they tell you where they work, and do nothing.

The Applications key (or Shift+F10) on a row opens its menu, with Cut, Paste
After, Paste Before, Move To and Pick Up to Move, and the row's own commands.
The **Playlist** menu has Queue, Play Next, a **Move** submenu, Undo, Redo
and **Clear Up Next** (**Alt+Shift+Delete**); each acts on the list you were
last in.

### Keeping it

Up Next is saved as you change it, so it is exactly as you left it after you
close the player, after an update, or if the computer stops unexpectedly. If
the saved queue cannot be read, Up Next starts empty and says so once.

If a queued track cannot open, Player keeps it in Up Next and tries the next
available track. Reconnect the drive or restore the file, then press Enter on
its row to retry. Undoing a move keeps your latest listening position.

- **Clear Up Next** (**Alt+Shift+Delete**) asks nothing, because **Ctrl+Z**
  brings it back: "Up Next cleared. Ctrl+Z brings it back."
- **File > Save Up Next as Playlist...** (**Ctrl+Alt+Shift+S**) saves it as
  M3U8, XSPF, M3U or PLS. **Ctrl+S** saves the Playlist in the same formats.

---

## 4. Playback and the keyboard

The Winamp letters work from anywhere in the window: the Deck, the Playlist,
the buttons and the pages. They never type into a text field, because the
main window has none. A few keys belong to the Deck alone, because everywhere
else the control you are on needs them itself (Up and Down in the Playlist
move between rows, for example).

### Winamp's classic keys

These are the same letters Quill Radio's Recordings player and QUILL Cast
answer to — one shared map, so nothing has to be relearned per app.

| Key | Action |
| --- | --- |
| X | Play, or resume what is paused. While a song is playing, start it again from the top |
| C | Pause / unpause |
| V | Stop |
| Shift+V | Fade out over two seconds, then stop |
| Ctrl+V | Stop after the current track |
| B | Next track |
| Z | Previous track |
| Left / Right | Back / forward 5 seconds |
| Shift+Left / Shift+Right | Back / forward 30 seconds |
| R | Shuffle on or off |
| S | Repeat: off, all, or this track |
| T | Elapsed time, or time remaining — press again to swap |
| Shift+T | Total length |
| Ctrl+Shift+T | How much time is left at this speed and when sleep starts |
| Ctrl+Alt+Shift+T | Turn Always on Top on or off |
| Ctrl+Left / Ctrl+Right | Skip back / forward by your chosen amount |
| Shift+[ / Shift+] | Shorten / lengthen the skip |
| Ctrl+Alt+W | Where Am I? from anywhere in the window |
| Ctrl+Alt+H / Ctrl+Alt+M | Go to Chapters / Bookmarks |
| Ctrl+Alt+C | Summarize This Chapter with AI |
| Ctrl+P or Ctrl+, | Preferences |
| F1, then F1 again | Help for the current control, then the keyboard reference |
| J | Jump to File. Type words from a title or a row number. Enter plays the first match, Down lets you choose, and Escape leaves playback alone |
| Ctrl+J | Go to Position |
| L | Open File... |
| Shift+L | Open Folder as Book... |
| Ctrl+L | Open Location... |
| Alt+L | Book Library... |
| Alt+3 | File Info and Edit Tags for the current file |
| Ctrl+Shift+E | Edit tags for selected playlist files |
| Ctrl+Alt+Shift+M | Make Clip in a new file |
| Alt+Shift+C | Clips for this file |
| Ctrl+Alt+Shift+U | Forget the volume saved for this item |
| Alt+E | Go to the Playlist, or hide it |
| Alt+G | Edit effects and change their order |
| Ctrl+Alt+Shift+G | Effects for this item |
| Ctrl+Up / Ctrl+Down | Volume up / down |

**X and books.** In Winamp, X on a playing song starts it again. That is what
you want for a song and the last thing you want two hours into a book, so here
X restarts only something short. A book keeps playing and you hear "Already
playing". Anything with chapters, an M4B, a DAISY book or a folder opened as a
book always counts as a book, and so does anything longer than ten minutes.
Change the ten minutes in **File > Preferences...** (Ctrl+,), under **Treat
items longer than this as books**.

**B and Z** step through the Playlist. A book that is a *single* file with
chapter marks has no tracks to step through, so they step by chapter instead.

### On the Deck

| Key | Action |
| --- | --- |
| Up / Down | Volume up / down |
| [ / ] | Mark the start / end of a clip |
| Alt+[ / Alt+] | Move the start earlier / the end later by a quarter second |
| P | Preview the clip. Press again to stop and return to your place |
| Shift+Up / Shift+Down | Faster / slower |
| Backspace | Normal speed |
| Space | Play or pause |
| Enter | Where am I? The title, the chapter, where you are, how long it is, how much is left, whether it is playing, and the speed |
| Home | The start of the item |
| End | The last 10 seconds |
| Page Up / Page Down | Previous / next track |
| 0 to 9 (top row) | Jump to 0, 10, 20 ... 90 percent of the way through |
| Ctrl+Alt+Left / Ctrl+Alt+Right | Previous / next chapter |

Up and Down are volume only on the Deck. Everywhere else they belong to the
control you are on.

### The numpad

With Num Lock on, the numpad works on the Deck and in the Playlist, laid out
as it is in Winamp:

| Key | Action |
| --- | --- |
| Numpad 5 | Play |
| Numpad 4 / Numpad 6 | Previous / next track |
| Numpad 7 / Numpad 9 | Back / forward 5 seconds |
| Numpad 8 / Numpad 2 | Volume up / down |
| Numpad 1 / Numpad 3 | Back / forward 10 tracks |
| Numpad 0 | Open File... |

### Speed

The speed keys are the same as in QUILL Cast and Quill Radio, and they move by
your **Speed Steps** (a quarter, unless you chose otherwise in Preferences).
Each one says the new speed, for example "Speed 1.25".

| Key | Action |
| --- | --- |
| Ctrl+Shift+Up / Ctrl+Shift+Down | Faster / slower |
| Period / Comma | Faster / slower |
| Shift+Up / Shift+Down (on the Deck) | Faster / slower |
| Backspace (on the Deck) | Normal speed |
| Ctrl+Alt+Shift+Up | Set Speed: type a speed such as 2.5, or a change such as x2, /2, +0.5, +20% or 150% |

A speed the keys reach between the quarter steps, such as 1.35 with fine
steps, is kept exactly, and the Speed choice shows it.

| Key | What it does |
| --- | --- |
| Ctrl+Alt+Shift+1 through 9 | Choose 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4 or 5 times, in order |
| Ctrl+Alt+Shift+0 | Focus the Speed list. Use the arrows to pick a speed. |
| Ctrl+Alt+Shift+Right or Left | Raise or lower pitch by one semitone |
| Ctrl+Alt+Shift+Down | Return to the original pitch |
| Ctrl+Alt+Shift+V or M | Remember or forget the volume for the open item |
| Ctrl+Alt+Shift+E or K | Remember or forget its speed |

Open **Sound > Speed** for the nine quick choices. Start a track first.
The list offers 20 speeds by default. In Preferences, change **Fastest speed**
to set a different limit, up to 100 times. When the Windows engine plays
instead of libmpv, its limit is 4 times. Higher choices are unavailable.

**Sound > Pitch** changes how high or low voices and music sound, up to
one octave each way. The pace stays the same. This lasts for the session.
If you see a message about Rubber Band in place of Pitch, the audio engine
lacks the filter. Speed still works.

#### Keep a speed or a volume

For a quiet talk, set the volume and choose **Sound > Remember > Remember
Volume for This Item**. The next time you open the talk it starts at that
level. Use **Forget Its Volume** (Ctrl+Alt+Shift+U) to clear it. Mute stays in effect when
you change tracks. Player reads your old book volumes. Changes you make in
Player stay in Player.

Use **Remember Speed for This Item** and **Forget Its Speed** the same way.
Or focus either list, press the Applications key or Shift+F10 and choose
**Speed for This Item**. Type a speed or formula and press Enter. This
works before you play it. Escape leaves it as it was.

You can also keep or forget a speed for a local folder, the current
playlist or everything from **Sound > Remember**. The most specific
choice wins. Player checks the item first, then the playlist, then the
folder, then everything. For example, a talk saved at 1.5 times keeps
that speed in a playlist set to 2 times. Forget the talk's speed and
it uses the playlist's speed. Both lists show saved choices in Status.
Use Alt+3 for File Info. You can also search for the commands in the
Command Palette.

### Other keys

| Key | Action | Key | Action |
| --- | --- | --- | --- |
| Ctrl+B | Add bookmark | Ctrl+Shift+B | Add bookmark with a note |
| Ctrl+G | Go to Position (H:M:S) | Ctrl+O | Open file |
| Alt+Left | Back to where you were before a jump | Ctrl+M | Mute or unmute |
| F6 | Review the status bar | Ctrl+W | Minimize to tray |
| Ctrl+Alt+P | Go to the Deck | Ctrl+F1 | Winamp Keys: this whole list |

Every key says what it did, and positions are spoken as words ("1 minute 40
seconds of 58 minutes"), never as a clock face — read aloud, `1:40` is a time of
day, not a duration.

**Ctrl+J opens the Go to Position dialog** you already have on Ctrl+G, rather
than a second, lesser prompt. It is the accessible one: labelled Hours,
Minutes and Seconds spin controls, plus a timecode field for `1:23:45`.

**File Info** (Alt+3) shows what is playing as text you can read line by line
and copy: the title, the place and length, the file's name, folder, kind and
size, its title, artist and album tags, its chapters, and which effects are on.

### Edit tags in a recording

For the current recording, press **Alt+3** and choose **Edit Tags**.
To change several files, select their rows in the Playlist and press
**Ctrl+Shift+E**. You can also choose **File > Edit Selected Tags**.
Choose local MP3, M4A, M4B, MP4, FLAC, Ogg or Opus files. A web
address is read only.

Use Tab to move or jump straight to a field. **Alt+T** goes to Title,
**Alt+A** to Artist, **Alt+B** to Album and **Alt+R** to Album artist.
**Alt+K** goes to Track number. Tab once for the total. **Alt+Y** goes
to Year, **Alt+G** to Genre and **Alt+M** to Comment. Press **F1**
for help in a field.

For example, to give five songs the same album name, enter the name
in Album and check **Apply to all selected** beside it. Leave the other
boxes unchecked. You keep each title, artist and track number. A field
that differs across the group starts blank. A checked blank field
clears that tag. Player asks before clearing it.

Choose **Save** to write the changes, or **Escape** to cancel. Player
checks an edited copy of each file first and tells you how many changed.
If a file is in use, pause or stop the track, or play the next track.
Player tries again at that point. If the file changed elsewhere, Player
leaves the original alone and tells you where to find the edited copy.

### Alt letters in the window

Every button and labelled control in the window has its own Alt letter, and
none of them is a letter the menu bar or a Winamp key uses. That matters
because Windows sends Alt plus a letter to a button before a menu when both
claim it.

| Alt+ | Opens or presses | Alt+ | Opens or presses |
| --- | --- | --- | --- |
| F | File menu | A | Play or Pause button |
| P | Play menu | T | Stop |
| S | Sound menu | C | Previous chapter |
| Y | Playlist menu | X | Next chapter |
| N | Navigation menu | R | Rewind |
| V | View menu | O | Forward |
| I | AI menu | U | Mute or Unmute |
| H | Help menu | D | Speed |
| W | Window menu | J | Plugins menu |
| E | Go to the Playlist | G | Equalizer and effects |
| L | Book Library | 3 | File Info |
| M | Add Bookmark (Bookmarks page) | K | Remove Bookmark (Bookmarks page) |
| Q | Equalizer preset (Audio page) | B | Volume boost (Audio page) |
| Z | Normalize loudness (Audio page) | | |

Skip silence, on the Audio page, has no Alt letter: every letter in its name
is taken. Tab to it on the Audio page, or use Find a setting. Where am I? has no Alt letter
either; on the Deck, Enter does the same. The Bookmarks and Audio letters work
while that page is the one showing (Ctrl+Tab moves between pages).

### Arrows in the Chapters tree, sliders and page tabs

**Choose a skip distance.** Ctrl+Left and Ctrl+Right use your choice.
The Rewind and Forward buttons use it too. Start at 10 seconds for music
and 30 seconds for books. Press the left or right bracket with Shift
(**{** or **}**) to change the skip. You can also choose **Navigation >
Skip Amount**. The choices are 5, 10, 15 or 30 seconds, 1, 2, 5, 10, 15
or 30 minutes, and 1 hour. Player remembers separate choices for music
and books.

**Check your time.** T swaps elapsed and remaining time. Shift+T gives the
total. Ctrl+Shift+T tells you how much listening time you have left. For
example, with 30 minutes left at 1.5 times speed, you will hear it takes
20 minutes. It also tells you when the sleep timer will pause the item.
For a live stream you hear the time so far and that the length is unknown.
Always on Top moved to Ctrl+Alt+Shift+T.

Left and Right seek five seconds back and forward (Shift with them, thirty
seconds) from anywhere in the window except where the focused control needs
them itself. In the **Chapters** tree, Left closes a part and Right opens it,
as in any tree, so a DAISY book's parts and chapters can be opened and closed
from the keyboard. On the **position** and **volume** sliders the arrows move
the slider, so Left on the volume slider makes it quieter rather than going
back in the book. On the page tabs (Chapters, Bookmarks, Audio) Left and Right
change the page. For example: Tab to the Chapters tree, press Right on "Part
One" to open it, Down to a chapter and Enter to play it. The limit: the Winamp
letters (X, C, V, Z, B, J, R, S and T) are the player's everywhere in the
window, so typing one of them as a first letter does not jump to it in the
Chapters tree, the Bookmarks list or a drop-down such as Speed. Use the arrow
keys there. Alt+Down still opens a drop-down.

**Slider Keys: which way the arrows move a slider.** On the position and
volume sliders Right is always more and Left less. Up and Down, Page Up and
Page Down, and Home and End follow one choice made for every Quill app at
once: open **File > Preferences...** (**Ctrl+,**) and choose the
**Slider Keys...** button.

- **Up is more**, the default: Up, Page Up and Home raise a slider, Home being
  the top (100 percent on a volume), and Down, Page Down and End lower it, End
  being 0.
- **As Windows sliders**: the keys a standard Windows slider uses. Down, Page
  Down and End raise it (End is 100 percent), and Up, Page Up and Home lower it
  (Home is 0).

Change it in any Quill app and every other app follows at your next key press.
Each key press tells your screen reader the new value, so it is never read from
before the key. Ctrl+Up and Ctrl+Down, the volume keys that work from anywhere
in the window, are not changed, and neither are the Deck's keys.

The **position slider** speaks human time as you move it ("2 hours 14 minutes of
11 hours"), not a meaningless tick number.

Playback speed, the **Speed** choice in the player controls, goes from 0.25×
to 5× in quarter steps (twenty speeds) and preserves pitch so voices don't turn
squeaky. To go faster than 5×, open Preferences (Ctrl+Comma) and press
**Fastest Speed...**: any speed up to 100 times. The Speed choice then goes on
in whole numbers up to it. You can also say a speed with voice commands, such
as "speed 2.5" or "play at four and a half times". **Speed Steps...**, beside
it, sets how far the speed keys move (Section 4, "Speed"); it is one choice
for every Quill app.

---

## 5. Chapters

Chapters come from audio and video files, CUE sheets, Podcasting 2.0 lists and
**DAISY** navigation. They appear as a **tree**, so a multi-level table of contents
(common in DAISY) keeps its hierarchy — parts with their chapters nested beneath —
while a flat book shows a single level.

- Move by chapter with **Ctrl+Alt+Left** and **Ctrl+Alt+Right**, or the Previous
  chapter and Next chapter buttons; entering a new chapter is announced with its
  place in the book ("The Return, chapter 12 of 30, 14 minutes 5 seconds long."). Previous restarts
  the chapter you are in, and says so, unless you are in its first three
  seconds; then it goes to the one before, or says "This is the first
  chapter." In a book of one file per chapter, Z and B step by file, which is the
  same thing.
- Open the **Chapters** tree, arrow through it (in and out of levels), and press
  **Enter** to jump. Each row reads as a full sentence with its title and time.
- For a book split across several files (LibriVox sections, multi-file DAISY),
  activating a node loads that file and moves you there. If that file has
  been moved or deleted since you opened the book, the player says its audio
  file is missing, rather than "Playing".
- **Continuous play** — when one track (a LibriVox section, or a file of a
  multi-file book) finishes, the player automatically rolls into the next.

**DAISY talking books** add navigation by heading — open one via **File > Open DAISY
Book…** (single- and multi-file books). Full DAISY 3 read-along (text + audio sync)
is a future item.

---

## 5a. Edit chapters in a recording

You can turn a long recording into a book. For example, play a lecture,
pause at the start of the second talk and press **Ctrl+Alt+H** to go to
the Chapters tree. Press **Insert**. If the file has no chapters, Player
adds one for the opening and one at your position. Press **F2**, type
a name for the new chapter and press Enter. Press **Enter** in the tree
to play from that point. **Alt+Left** takes you back to where you were.

These keys apply while the Chapters tree has focus. You can also use
**Navigation > Chapter Edits**. Press **F1** on the tree for a reminder.

| Key on Chapters | Action |
|---|---|
| Insert | Add a chapter at the playhead. The new row is selected. |
| Enter | Say the name and starting time and play from there. |
| F2 | Rename the selected chapter. Escape keeps the old name. |
| Delete | Remove a chapter marker. The audio stays intact. |
| Alt+Up or Alt+Down | Move the start earlier or later by a quarter second. |
| Alt+Page Up or Alt+Page Down | Move the start earlier or later by five seconds. |
| Ctrl+Z or Ctrl+Y | Undo or redo an edit. |
| Ctrl+S | Save chapters for this recording. Elsewhere Ctrl+S saves a playlist. |

The page says **Chapters (changed)** until you save or undo your edits.
You can switch tracks and come back. On exit, Player asks once about all
your unsaved chapters. Yes saves them, No discards them and Cancel keeps
Player open. Save chapter changes before you edit the same file's tags.

### Find chapter breaks

Choose **Suggest from Audio** in Chapter Edits to look for pauses.
Or choose **Suggest from Transcript** and select a local VTT, SRT or JSON
transcript with times. Player looks for changes of topic. Both searches
run on your computer. Neither sends a recording or transcript anywhere.

Choose Yes to try the list. Listen to each break with Enter and use F2
to give it a clear name. Ctrl+Z restores your previous list if you change
your mind. If the search finds no breaks, add them with Insert.
Press Ctrl+S on the tree when you are ready to write them.

### Save a chapter list

Player writes MP3, M4B, M4A, MP4, MKA, Ogg, Opus and FLAC chapters into
the file. It checks a working copy and keeps the first original in
**Backups** in your QUILL data folder. Player tells you where to find it.
Keep enough free space for the original, the backup and the working
files. Player releases the track to save it and returns to the same
position, even when the save fails.

For other local formats, such as WAV, Player creates a **CUE sheet** with
the same base name beside the recording. Keep both together. Player
recognizes its own sheets when you reopen the audio. CUE times use
75 frames per second, so a time may round by a few milliseconds.

Open an individual recording to edit its chapters. DAISY books, books
opened as folders, web tracks and imported CUE sheets keep their own
tables of contents. Player leaves an existing third-party CUE sheet
alone. If another program changed the recording or the backup is
damaged, Player stops the save and keeps your edits in memory. Check
the reported files before you try again.

---

## 5b. Save a clip

A clip is a passage from a local file. You can listen to it before
saving. Press **Ctrl+Alt+P** to focus the Deck. These commands are also
in **File > Clips**.

1. Play or pause at the first word you want to keep. Press the left
   bracket **[**. Player tells you the start time.
2. At the last word, press the right bracket **]**. If you start with
   the right bracket, the clip starts at the beginning of the file.
   Keep at least half a second between the marks.
3. Press **P** to hear the passage. When it ends, Player pauses and
   returns to your earlier position. Press P again to return sooner.
4. To include a little more audio, use **Alt+[** for an earlier start
   or **Alt+]** for a later end. Each press moves a quarter second.
   Set a mark again to shorten the passage. Shift with a bracket
   still changes your skip distance.
5. Press **Ctrl+Alt+Shift+M** for **Make Clip**. Type a new file name
   with the same extension. Press Enter. Player says the file name
   and folder when it finishes. Escape cancels the save dialog.

Player exports the audio in its original format. A start on an audio
packet boundary lets Player copy the compressed sound. Otherwise it
uses the source codec and bit rate, or keeps a lossless format lossless.
A final audio packet may extend just past your end mark. Saving needs
FFmpeg and FFprobe. Some uncommon codecs have no matching encoder.
If Player cannot check the new file, it stops and reports the problem.
It never appends to a recording or overwrites one.

### Return to saved clips

With the source file open, press **Alt+Shift+C** for **Clips**. Arrow
through the names, start times and lengths. Enter plays a range from
the source and returns you to your place. F2 changes the name in the
list. Delete asks before removing the range. Your exported audio
stays on disk in both cases. Use Open File to play that copy on its own.

The list is tied to the source location. If you move a source, open
the exported file directly. When Player saves a clip but cannot update
the list, it gives the saved file's location so you can still open it.
Player and QUILL Cast have separate clip lists.

---

## 6. Go to Position (H:M:S)

Press **Ctrl+G** to jump to an exact time.

- Enter **Hours**, **Minutes**, and **Seconds** in three labeled fields — each is
  a spin control you can adjust with the arrow keys, and each announces its value.
- Or type a **timecode** into the single field: `1:23:45`, `83:45` (minutes and
  seconds), `5025` (whole seconds), or `1h23m45s` all work.
- Press **Enter** to jump. The player announces where you landed
  ("Jumped to 1 hour 23 minutes 45 seconds").
- If you ask for a time past the end, it says so and moves you to the end instead
  ("Beyond the end — moved to 11:14:00").

**Going back.** Press **Alt+Left** (Navigation > Back to Where I Was) to return to
where you were before the jump. It says the time it went back to, for example
"Back to 12 minutes 30 seconds." Press it again to return to where you jumped
to, so you can check something and come straight back. Choosing a chapter in
the Chapters tree keeps the same place, even when that chapter is in another
file of the book. Alt+Left is the key QUILL and QUILL Lite use to go back after
a jump. Opening another book forgets the place.

---

## 6a. Picking up where you left off

Open a local book again and Player resumes where you stopped. Magical
Mode adds a welcome-back message. Player keeps your place every fifteen
seconds, when you change items and when you close Player.

**Songs and short clips start at the beginning.** The same setting
controls both resume and the **X** key. In **File > Preferences**,
choose **Treat items longer than this as books**. The default is ten
minutes. A track exactly ten minutes long starts at the beginning with
that setting. A longer one resumes. Items with chapters, M4B files,
DAISY books and folders opened as books always count as books.

This also works in a Playlist and Up Next. Player waits for the audio to
load before deciding what to do with a queued item. A song then leaves
the queue. An unfinished book keeps its place. A track that fails to
load stays in the queue so you can try it again. Choosing a heading in
the Chapters tree takes you to that heading, even if you left the book
somewhere else.

Your place is tied to the **audio itself**, not to where the file happens to
sit. Move the book to another drive, rename it, or reorganise your whole
library, and your position follows it. That also means the same recording on
two different computers is recognised as the same book — the groundwork for
carrying your place between machines. Two *different* recordings of the same
title stay separate, which is what you want: your place in one narrator's
reading says nothing about another's.

A position right at the start is not remembered. "Three seconds in" is the
beginning, and being asked whether to resume there is a question with no useful
answer. A position in the last twenty seconds is not remembered either: you
finished the book, so the next time it starts at the beginning, not on the
closing credits.

A book made of several files, such as a folder of tracks or a DAISY book,
keeps a place in each file, so going back to a part you were in picks up where
you were in that part. A DAISY book now picks up where you left off too. One
made of several files opens in its first file, at your place in that file.

## 7. Bookmarks

Bookmarks mark a moment you want to return to, with an optional label and note.

- **Add a bookmark** at the current spot — **Ctrl+B** (or the Add Bookmark
  button). The player confirms the time it saved.
- **Add a bookmark with a note** — **Ctrl+Shift+B**. Type a note; it shows in the
  Bookmarks list next to the time.
- **Edit a bookmark's note** — select it and choose **Navigation > Edit Bookmark
  Note...** (Ctrl+Alt+N).
- **Move from bookmark to bookmark** — **F2** (**Navigation > Next Bookmark**)
  and **Shift+F2** (**Navigation > Previous Bookmark**), from anywhere in the
  window, the same keys as in QUILL. Each says the note, its place and its time
  once: "The storm starts, bookmark 1 of 4, 12 minutes 5 seconds." Past the last
  one you hear "This is the last bookmark."
- **Jump to a bookmark** — press **Ctrl+Alt+M** (**Navigation > Go to Bookmarks
  List**) to land in the Bookmarks list, arrow to one, press **Enter**. The note
  is said with the time.
  **Ctrl+Alt+P** (**Navigation > Go to the Deck**) takes you back.
- **Remove** — select it and press the **Remove Bookmark** button below the list.
  Your cursor moves to the next bookmark. Adding or editing a bookmark leaves
  your cursor where it was.
- **Send a bookmark into your document** — **Ctrl+Shift+C** copies a paste-ready line
  (`[1:23:45] your note — Title`) to the clipboard; paste it into your QUILL document
  or a Sticky Note. (A direct insert into a running QUILL is a future refinement.)
- **Export bookmarks** — **File > Bookmarks & Sync > Export Bookmarks…** writes the
  book's bookmarks to a Markdown file.
- **Sync across devices** — **Export / Import Sync Bundle** moves your bookmarks between
  machines as a portable file (merged on import, never overwriting). Automatic
  server-side sync (QuilleSync) is a future item.

Both exports say the file and the folder it went to, once the file is written:
"Exported 4 bookmarks to marks.md in Documents." If you missed it, **Help >
Repeat Last Result** (F9) says it again, and **Help > Activity...** (Shift+F9)
keeps it with **Open Folder**.

Bookmarks are saved per book and survive between sessions.

### Hearing your notes as you reach them

A note you left at 14:32 is read to you when playback gets there, so a note is
something you can make *while listening* and be reminded of while listening --
rather than something you have to stop and open a list to find.

- It is **on by default**, under **Play > Read My Notes Aloud as I Reach
  Them**. Writing the note is the opt-in: if you took the trouble to leave one,
  you meant to hear it.
- Only bookmarks that **have a note** speak. A plain bookmark is a place to jump
  to, so announcing it with nothing to say would be noise.
- A bookmark with a label speaks the label first -- "Chapter 4: the argument
  starts here" -- and one without says "Note:" so a sentence spoken over an
  audiobook is never mistaken for part of the book.
- **Seeking never triggers it.** Dragging the scrubber across an hour does not
  read out every note it passed, skipping back does not repeat one you just
  heard, and pausing does not announce the same note over and over. You only
  hear a note when you genuinely listen through it.
- Switching it back on part-way through a book does not replay the notes you
  passed while it was off.

No timestamp is spoken with the note: you are at that moment already, and a
spoken "14:32" is ambiguous in a way the written form is not.

---

## 8. Sound, speed, and the equalizer

### Choose a language or described audio

With a local file open, choose **Sound > Audio Track...**. On the
built-in mpv engine, the list gives the language and title when the
file has them. Described tracks come first. A track may be marked as
described by the file or by a label such as "Audio Description".
Some files lack those labels. The number distinguishes similar tracks.

The current track says **selected**. Arrow to a track and press Enter.
Player switches audio and remembers the choice for that file. Clips you
make use the chosen track. Press Escape to leave things as they are.
To clear a choice, choose **Automatic** at the end of the list. A file
with just one track normally gives a short report instead of a list.

If the saved track no longer matches, Player tells you. Check the list
again if you replaced the file. Press F1 in Audio Track for help.

### Volume, speed and pitch

- **Volume** — **Ctrl+Up** and **Ctrl+Down** from anywhere in the window, or Up
  and Down on the Volume slider (Home is full volume and End silence, unless
  you chose the Windows slider keys under **Slider Keys...**); the **Mute** button mutes, and unmuting
  restores your level. Use **Sound > Remember** to save a level for a track.
- **Speed** — the Speed choice in the player controls, from 0.25× to 5× (or
  your Fastest Speed), pitch-preserving, and the speed keys in Section 4.
- **Volume boost / normalization** lifts quiet recordings (Audio page).
- **Equalizer** — a 10-band graphic EQ with presets (Flat, Voice, Bass, Treble,
  Night, Podcast); each band is a labeled slider whose value **is** the gain in
  decibels, so your screen reader speaks a real number.
- **Skip silence** shortens long gaps.

### Try an effect

For a talk with sharp S sounds, start the talk and press **Alt+G**.
Choose **Speech clarity** and press **Alt+A** to add it. In the list,
press Enter, choose **soften S sounds** and press Enter again. After a
short pause you can hear the result. **Escape** cancels your edits and
restores the sound. Your audio files never change.

1. Open **Sound > Equalizer and Effects** with **Alt+G**. Or press
   **Ctrl+Alt+Shift+G** to start with **This item**. On either list,
   the Applications key also offers **Effects for This Item**. You can
   set up a track before you play it. Preview works on the current track.
2. Choose an effect and press Add. Up and Down read the list in the
   order it runs. Enter opens Settings. Each effect can appear once.
   **Alt+U** moves the selected effect up. **Alt+D** moves it down.
   **Delete** removes it. The number of effects is announced after a
   pause. F1 explains the current control.
3. Under **On for**, use the arrows to choose this item, its folder,
   this playlist or everything. Choose **Save**. A folder needs a
   local file. A playlist setting applies only to its own tracks.
4. Use Alt+3 to check the live effects and their source. Status in each
   list shows saved choices. An item takes priority over its playlist.
   Then Player checks the folder, then everything. Choose **Use Wider
   Setting** to remove the selected override and save. To keep one song
   free of effects, save an empty list for that item.

### Plugins for listening

Start a track, then press **Alt+G**. Choose **Night Mode (plugin)**
and press **Alt+A**. It brings quiet speech and loud music closer
together. For a talk, try **Voice Clarity (plugin)** instead. It brings
out the voice and can soften sharp S sounds.

Press Enter on the new row to change its settings. You can also press
**Alt+J** for **Plugins** and choose the plugin's Settings row.
A setting you save there applies in every chain that uses this plugin.
In Player Effects, Escape cancels the chain preview. It leaves any
plugin settings you saved in place.

Choose **Plugins > Manage Plugins** to hear what each plugin can do.
The dialog calls these add-ons Quillins. Choose one and press Disable
to turn it off. Enable turns it back on. Safe Mode bypasses all of them.
If a plugin is off, missing or still loading, Player skips its effect.
A saved list keeps its place. Open Effects again after loading to check it.

To hear details without opening a box, press **Ctrl+Shift+I** or choose
**Plugins > Track Facts**. You hear the title, then any artist, album,
year, genre, track number, bit rate and ReplayGain Player finds. Web
tracks may have only a title. Track Facts speaks once when you ask.
If the song changes while you wait, ask again.

A command plugin can read the current title, tags, length and position.
When you run one it can ask Player to play, pause, go to a time, or
queue a numbered row from the current playlist. You can undo that
queue change with **Ctrl+Z**. Track Facts only reads information.

If you have a source plugin, choose it from **Plugins**. Enter a name
or leave the search blank to browse. Your search goes to the plugin.
Keep passwords and private links out. Use the arrows to hear a title
and site or playlist row. Press Enter to check the full address or file.
Choose **Yes** to start playing or **No** to go back. **Escape** cancels.
A web track can include chapters. Press **Ctrl+Alt+H** to go to them.

Player uses its own plugins. It cannot load Winamp DLLs. The two
audio plugins that come with Player work offline. A playlist can name
a plugin. It cannot install one or supply its own audio filters.

### Share Now Playing

1. Set up an account in QUILL's Mastodon Accounts. Start a track and
   choose **Plugins > Share Now Playing**. This opens a draft. A song
   can show its artist and title. A stream can also show the station.
2. If Cast knows this exact episode, the draft includes the show, the
   episode and your place. You may be asked to add a Cast link. It
   includes your place to the second, the feed address and the episode
   ID. Choose **Yes** only if both are public. **No** keeps just the
   words. **Cancel** closes the draft.
3. Review the draft. Edit the text and check the whole link. Tab or
   Shift+Tab to choose an account, who can read the post, and a language.
   The character count uses the usual Mastodon limit. Your server may
   have a different limit.
4. Choose **Send** to post. **Escape** discards the draft. Player sends
   no audio. Opening a draft and changing accounts both work offline.

You can disable Share Now Playing in **Plugins > Manage Plugins**.
Safe Mode turns sharing off.

### What to try

| If you want to… | Try |
| --- | --- |
| Shape the tone | Equalizer. Use a preset or set the ten bands on the Audio tab before opening Effects. |
| Raise a quiet voice | Volume boost, 3 or 6 dB. Start with your volume low. |
| Even out changes in level | Normalize loudness, or try Compressor for sudden peaks. |
| Hear words more clearly | Speech clarity. Skip silence shortens long pauses. |
| Hear more low notes | Bass boost |
| Change how far apart the speakers sound | Stereo width |
| Hear both channels in one ear | Mono. You can also listen to just the left or right channel. |
| Soften the split in headphones | Headphone crossfeed |
| Sing along | Vocal reduction. It reduces sounds in the centre and may also remove instruments. |
| Add a sense of space | Reverb |
| Favour one ear | Balance |

### Keep a mix

Pick a preset or create your own list. Choose **Save Preset As**, give
it a new name, then choose **Save**. Presets stay on this computer.
**Sound > Effect Presets** applies a mix to the current item. Start
with Clear speech, Late night, One ear or Headphones, or choose
**Saved Preset** to find a name you saved.

The Audio tab still gives you the ten bands, volume boost, normalization
and skip silence. Tab edits are temporary. To keep them, open Alt+G and
save. Player needs the libmpv engine for live effects. If it is missing,
you hear an explanation and can still play the track.

Save as **M3U** or **M3U8** to take playlist and folder effects along.
Other players can ignore the extra comment line. Imported folder effects
stay with that playlist. Your own local folder choices win. PLS and
XSPF keep the tracks only.

### Music levels and a gentle stop

**Sound > ReplayGain** uses level information already saved in the music.
Choose **Track** for a mix of songs or **Album** to keep the differences
between songs on an album. **Off** is the default. Player keeps your
choice for next time. It leaves your files alone. If a song has no level
information, this choice may make no difference. ReplayGain needs libmpv.

**V** stops right away. **Play > Stop with Fade** (Shift+V) lowers the sound over two seconds,
then stops. The next time you play, the volume is back at your chosen
level. If you mute the sound while it fades, it stays muted.

### Play songs back to back

**Sound > Gapless Audio** is on by default. It asks libmpv to keep the
audio output open between tracks. A change of format or output device
may still cause a short pause.

**Sound > Crossfade** starts **Off**. To blend one song into the next,
choose a time from 1 to 10 seconds. Try 3 seconds with a local playlist.
The next song rises as the current song fades. Up Next still goes first.
A new song counts as played only when Player has loaded it. V stops
both songs. Pausing or seeking ends the overlap.

Player uses crossfade only for local music on libmpv. It skips books,
chapters, streams and tracks too short to overlap. Stop After Current
and sleep take priority. If the next track cannot be prepared, Player
uses normal playback. Turn Crossfade off for a clean break. Both choices
are saved on this computer.

---

## 9. Sleep timer

Choose **Play > Sleep Timer**. Pick 15, 30 or 60 minutes, or choose
**End of Chapter**. The sound fades in the last two seconds. Player
pauses, keeps your place in a book and says goodnight. The chapter fade
follows your speed and where you seek. With no next chapter, it uses
the end of the file. Choosing **Off** while the sound is fading brings
the volume back. **Ctrl+Shift+T** reports how long you have left.

---

## 10. Announcements, earcons, and braille

- **Earcons** — short non-speech cues for what the player does. Turn them all
  off and on with **Alt+Shift+M** (**Sound > App Sounds**), and choose where
  they play in Preferences (see the next section).
- **Braille** — everything the player announces also goes to your braille
  display, through your screen reader.

Not built yet in the standalone player, though the PRD plans them: a
verbosity choice (Minimal, Normal, Verbose), separate switches and a choice
of personality for each earcon, a dedicated braille status line, and
self-voicing without a screen reader. Nothing in its menus or Preferences
sets these today.

---

## 10a. Where the player's own sounds play

QUILL Player makes short sounds of its own, the earcons described above. You choose where they play, and you can turn them off.

- **Alt+Shift+M** turns QUILL Player's sounds off. Press it again and they come back, on the same sound card as before. You hear a short sound as they go off, and another where they now play when they come back on, and both are spoken too. **Sound > App Sounds** has a check mark that shows whether they are on.
- **App Sounds Play On...**, a button in the Preferences window, lets you pick where they play. Open **File > Preferences...** (Ctrl+,) and Tab to the button, or type "sounds" in its Find a setting box. The choices are:
  - **Same as its audio**. This is where it starts. The sounds go wherever the book plays, and follow it when you move it to another sound card. The choice names the device it means right now.
  - **System default**. The sounds go where Windows sends sound.
  - **None (no sounds)**. QUILL Player makes no sounds at all. Everything it tells you is still spoken.
  - **Any sound card or headset in the list.** The sounds get a device of their own.

After you choose, one sound plays on the new device, so you know straight away where it went.

If the device you chose is unplugged or asleep, you still hear every sound, on the system default, and QUILL Player tells you once. When the device comes back, the sounds go back to it by themselves.

This changes QUILL Player only. Your other QUILL apps keep their own choice, unless you have checked "Share these choices with my other Quill apps", which copies a change here to the others that share. Your screen reader is never moved.

Which sounds you hear comes from the family's sound scheme, and two come with it: Ink, QUILL's own and the one every app starts with, and VS Code Signals, the accessibility signal sounds from Visual Studio Code, used under the MIT licence. Choose one in the Sound Scheme window of QUILL or QUILL Lite, and QUILL Player plays it too, from the next time it starts. Anything VS Code Signals has no sound for stays quiet, or is spoken instead.

## 11. The status bar

The status bar mirrors QUILL's own multi-field status bar, so it reviews the same
way you already know. Its fields: **State**, **Position**, **Chapter**,
**Sleep**, and **Backend**.

- **F6** (**Navigation > Review Status Field**) moves across the fields; each is
  announced with its label ("Chapter: 12 of 14, The Return").
- **Shift+F6** (**Navigation > Read Status Bar**) speaks all fields at once.

---

## 12. System tray and media keys

On Windows, the player lives in the **notification-area tray**:

- Its tooltip shows what's playing.
- Double-click the tray icon to bring the window back. You can also choose a
  key that shows and hides the player from any program: **File > Show and Hide
  Key...** (Ctrl+Alt+Shift+H). There is no key until you choose one. Type the
  key you want, or leave the box empty for none. If another QuillVille app
  already uses it, the player tells you whose it is and lets you try another.
  If you used an earlier version, Ctrl+Alt+Shift+P did this; other QuillVille
  apps use that key, so it is off now, and the player tells you once after you
  update.
- Right-click it, or press the Applications key on it, for its menu: **Show
  QUILL Player** and **Exit QUILL Player**. Playback commands are
  not on the tray menu yet; use the window.
- **File > Minimize to Tray** (Ctrl+W) tucks the window into the tray and
  playback carries on. Closing the window saves your place; there is no
  setting yet to choose between asking, going to the tray and exiting when you
  close it, so use Minimize to Tray when you want to keep listening. A
  deliberate **Exit** (Ctrl+Q) always quits.

Because the tray icon and its menu are historically hard for screen readers, the
tray is a convenience, never the only way: everything is in the window and its
menus. The standalone player does not yet take the keyboard's media keys
(Play/Pause, Next, Previous) when another program is in front. On macOS there
is no notification-area tray (the app uses the Dock instead).

---

## 13. Mini-player, Magical Mode, and voice control

- **Mini-player** — **View > Mini Player** opens a compact, always-on-top window
  (Play/Pause, Previous/Next chapter) so playback stays reachable while you work
  elsewhere. **View > Compact Mode** shrinks the main window to just the transport.
  *(Available now.)*
- **Summarize This Chapter (AI)** and **AI Recap of Where I Am** are in the
  Play menu. They use whichever AI you chose; see Section 13b.
- **Magical Mode** — **View > Magical Mode** turns on opt-in flourishes. Today it
  gives a warm spoken **welcome-back recap** when you reopen a book ("Welcome back.
  The Return, resuming at 6 hours 42 minutes"). Richer touches — spoken chapter intros
  with chimes, an ambient soundscape, listening streaks — are future items, and
  everything turns off in Safe Mode. *(Welcome-back is built; the rest arrive.)*
- **Voice control** — two ways to command the player by voice, both built:
  - **Hands-free: Listen for a Command (Ctrl+Shift+L).** Press once and the player starts
    listening (you'll hear a "Listening" cue and the book quietens); say your command; press
    Ctrl+Shift+L again to stop. The player transcribes what you said **on your own computer**
    (offline, with a small, fast speech model) and carries it out — announcing the result.
    The book is *ducked, never paused*, so you don't lose your place, and it restores the
    moment the command finishes. If nothing is recognized the player tells you what it heard so
    you can try again. A safety timer closes the microphone automatically if you forget to stop.
    It uses the speech engine you chose in QUILL (Tools ▸ Speech ▸ Speech and Dictation...) and
    that engine's smallest fast model, because a command is only a few words. If that engine has no
    model, it tries Whisper.cpp, then the QUILL speech models (where it prefers the built-in
    Moonshine tiny), then Faster Whisper. If none has a model, you hear "Voice listening needs a
    microphone and an installed speech model. Open QUILL and download a small Whisper model
    first." Open QUILL, press Alt+T, H, S, and download Whisper.cpp's Tiny or Base model once.
    Vosk is not used for voice commands.
  - **Type it: Type a Voice Command (Ctrl+Shift+V).** Opens a box; type the command — or speak
    it in with your operating system's dictation — for when you'd rather not talk aloud.
  - Either way the commands are the same: *"next chapter"*, *"skip back thirty"*,
    *"go to 1:20:00"*, *"bookmark this"*, *"how much is left"*, *"sleep in twenty"*,
    *"summarize"*, *"recap"*. Unrecognized input is announced, never guessed, and every voice
    command also has a key or a menu row (the sleep timer, for one, is **Play > Sleep
    Timer**), so voice is purely additive. *(An always-on hotword — no key
    press to start listening — is a future addition.)*

---

## 13a. Lyrics

**Play > Lyrics...** (Ctrl+Alt+L) shows the words of the song you are
playing, from LRCLIB (lrclib.net), a free community catalogue of song
lyrics. The song is found from the file's own tags (artist, title, album
and length), or from a file name shaped like "Artist - Title".

1. While a song is open, press **Ctrl+Alt+L**. You hear "Looking up lyrics
   for" and the song.
2. The Lyrics window opens, titled "Lyrics:" and the song, with your
   cursor in the words (**Lyrics**, Alt+L). Arrow through them; **Ctrl+C**
   copies what you select.
3. When the words are timed, **Current line** (Alt+U) shows the line being
   sung now, and **Follow playback** (Alt+F, on to start with) keeps the
   cursor in the words on that line. Turn Follow playback off to read back
   without being moved; turn it on again and it catches up.
4. Nothing is read out as the lines change. **Say Current Line** (Alt+S)
   speaks the line being sung, once, when you want to hear it.
5. Press **Escape**, **Ctrl+W** or **Ctrl+F4** to close.

When a song has words but no timings, the words still appear, Follow
playback is unavailable, and Current line says so. When there are no
words you hear why instead of a window: no lyrics found, the song is an
instrumental, or the file does not say its artist and title.

Lyrics are looked up only when you ask, never in the background and never
in Safe Mode, and they are kept in memory only: nothing is written to your
computer.

---

## 13b. AI: summaries, recaps and Ask

The player can use an AI to tell you about the book you're listening to. It
uses the AI you pick for it, and nothing is sent until you ask. The audio
itself never leaves your computer.

### Picking an AI

Open **AI > Choose Your AI...** (**Ctrl+Shift+F8**). You can use QUILL's free
AI, your ChatGPT plan, GitHub Copilot, Codex, or your own key. The player signs
in on its own, as QUILL Media Player, so signing in here doesn't sign in any
other QuillVille app. To hear which one is in use, press **Ctrl+F8**
(**AI > Which AI Am I Using**). The AI line in the main window says the same
thing; press Enter on it to open Choose Your AI.

The rest of the AI menu: **Use My ChatGPT Subscription...** (**Alt+F5**),
**Use My Own AI Key...** (**Alt+F2**), **AI Usage...** (**Ctrl+Alt+Shift+F2**)
and **Privacy Agreement...** (**Ctrl+Alt+Shift+K**).

### Summarize This Chapter and AI Recap of Where I Am

- **Summarize This Chapter (AI)** (**Ctrl+Alt+C**) gives you the chapter
  you're in, in a sentence or two.
- **AI Recap of Where I Am** (**Ctrl+Alt+R**) reminds you what was going on up
  to your place in the book, without giving away anything further on. It's
  handy after a few days away from a book.

Both are in the Play menu (called Playback before 2.0). The answer is read
aloud and also shown in a window you can read again and copy. Ask for the same
chapter again and you get the same answer straight away, without sending
anything.

The AI can only read text, so the player finds some first. For pure audio it
makes a short transcript of the passage, at most five minutes, right here on
your computer; that needs QUILL's offline speech engine installed. Only that
text goes to the AI. You can also say "summarize" or "recap" to the voice
command bar.

Neither one works in Safe Mode, and neither ever runs on protected BARD
content.

### Ask

**AI > Ask...** (**Ctrl+Shift+8**) opens a conversation about the book. Each
message takes along the book's title, the chapter you're in, your place in it
and the list of chapters, so you can ask things like "how many chapters are
left?" or pick **Remind me who this character is** from Quick questions. No
file names or folders go with it, and no audio.

### Find the Part Where

**AI > Find the Part Where...** (**Ctrl+F3**) takes you to a place you describe:
"the chapter where the storm starts", "the bookmark I left about the map", "an
hour and two minutes in". The AI looks at what's open, the chapter list with
each chapter's start time, and your bookmarks with their times and notes, and
works out where you mean. Before it moves you, it asks, naming the time and the
book: "Go to 1:02:30 in Treasure Island." Say yes and it jumps there the same
way Go to Position does, so a time past the end lands at the end.

It finds places by chapters, bookmarks and times only. There's no transcript of
the audio for it to search, so "the part where the captain gets angry" works
only if a chapter title or one of your bookmark notes says so, or if the AI
already knows the book. Good bookmark notes make it much better at this.

This needs an AI that can run tasks, which today means GitHub Copilot or Codex.
With any other AI the menu item says "(needs Copilot or Codex)" and offers to
switch instead of sending anything. Nothing is sent but the book's title, the
chapter titles, your bookmark notes and times; never the audio.

---

## 13c. Listening to a document with Scribe for Documents

QUILL Player can turn a document into a book you listen to. Scribe for
Documents, a service from Pneuma Solutions, reads the document aloud with a
natural voice and sends back MP3 audio and a DAISY book, which is the audio
with the document's headings as chapters. The Player then opens the book
with those chapters, ready to play. This part of the Player is Powered by
Scribe for Documents.

Nothing leaves your computer until you say so. Before each upload the Player
shows you what will be sent, and where, and waits for you to press **Send
and Convert**.

### Where it is

| Menu | What is there |
|---|---|
| **File > Listen to a Document with Scribe for Documents...** | Choose a document; it comes back as a DAISY book and MP3 audio |
| **File > Scribe for Documents** | Conversions on This Computer, Documents in My Scribe Account, Scribe Status, Repeat Last Scribe Message, Scribe for Documents Options |

### Signing in

The first time you use a Scribe command, your browser opens at Scribe's
own sign-in page, and you hear "Your browser is open at Scribe for
Documents. Sign in there, then come back to QUILL Player." Sign in, come back, and
press **Continue**. One sign-in covers every QUILL app on this computer, and
QUILL Player never sees your Scribe password. You use your own Scribe account and
pay Scribe for your own pages; a new account has 100 free pages.

### Listening to a document, step by step

1. Choose **File > Listen to a Document with Scribe for Documents...**, or
   press Alt+Shift+F6.
2. A file picker opens. It shows only the files Scribe takes: PDF, pictures,
   Word and other text documents, spreadsheets, presentations, EPUB and
   MOBI, up to 500 MB. Choose one, here "Biology.pdf", and press Open.
3. The Convert with Scribe for Documents dialog opens on **What will be
   sent**. Read it with the arrow keys: it says the file goes to Scribe for
   Documents in the United States and stays in your Scribe account under your
   retention setting.
4. Press Tab. **MP3 audio** and **DAISY (text and audio)** are already
   checked. Uncheck one if you only want the other.
5. Tab to **Voice**, choose a voice, and press **Play Sample** to hear it.
   Escape stops the sample without closing the dialog. Choose a **Speed**.
6. Tab to **Pages** to see how many of your pages it uses, then press
   **Send and Convert**. You hear "Scribe for Documents: sending Biology.pdf,
   for MP3 audio and DAISY (text and audio)."
7. You hear each stage once, such as "Biology.pdf, converting to MP3 audio.",
   and a quarter, half and three quarters of the way. A long book takes a
   while; use Scribe Status (Alt+Shift+F9) at any time.
8. When it is done you hear one sentence, for example: "Scribe for Documents
   made Biology.mp3 and Biology.zip in Documents\Scribe for
   Documents\Biology. The DAISY 3 book is open in Media Player, 24 headings,
   at the start. Press Alt+A to play."
9. Press Alt+A to play. The chapters are in the Chapters page, and resume
   and bookmarks work as for any book.

### When the book does not open by itself

The Player opens a finished book by itself only when it is safe to:

- the Player is the window you are in, with no dialog open over it;
- nothing is playing (a result never stops what you are listening to);
- **Open each result when it is ready** in Options is **Open it**; and
- this Player started the job. If another QUILL app is running Scribe's
  queue, that app says the result.

Otherwise the result sentence ends "Open it from the Conversions on This Computer window." Open
**File > Scribe for Documents > Conversions on This Computer**, choose the row and
press Enter, or press **Next Steps...** and choose **Play in Media Player
(DAISY (text and audio))**. Next Steps also offers **Play in Media Player
(MP3 audio)**, and **Open in QUILL** for any Word, HTML or EPUB made with it.

### DAISY books from QUILL

When QUILL's Next Steps send a DAISY book to the Media Player, or you open a
DAISY zip or its `.ncx` file with the Player from Explorer, the Player
unpacks the zip into a folder beside it and opens the book with its
chapters. A zip that is not a DAISY book is left alone and you are told so.
The Player reads DAISY 3, which is what Scribe makes; a DAISY 2 book is
named as one, and not opened.

### Keys and commands

| Command | Menu | Key | What it does |
|---|---|---|---|
| Listen to a Document with Scribe for Documents | File | **Alt+Shift+F6** | Chooses a document and makes it a book to listen to |
| Conversions on This Computer | File > Scribe for Documents | **Alt+Shift+F7** | Every Scribe job on this computer, and what it is doing |
| Documents in My Scribe Account | File > Scribe for Documents | **Alt+Shift+F8** | Your documents on Scribe, and the Trash |
| Scribe Status | File > Scribe for Documents | **Alt+Shift+F9** | Says what the running job is doing, once |
| Repeat Last Scribe Message | File > Scribe for Documents | **Alt+Shift+F10** | Says the last Scribe message again |
| Scribe for Documents Options | File > Scribe for Documents | **Alt+Shift+F11** | Sign in or out, your account, the download folder, how much is spoken |

Inside the Scribe windows:

| Where | Key | What it does |
|---|---|---|
| Conversions on This Computer list | Enter | Open Result |
| Conversions on This Computer list | Delete | Remove from List |
| Conversions on This Computer and Documents in My Scribe Account lists | Applications key or Shift+F10 | Every command for the row |
| Conversions on This Computer | Escape | Closes it, back to where you were |
| Documents in My Scribe Account list | Enter | Download Formats |
| Convert dialog, What will be sent | Enter | Send and Convert |
| Convert dialog, while a voice sample plays | Escape | Stops the sample |
| Any Scribe window | F1 | What the window is for, then the control you are on |

These keys are the same in QUILL Player, Quill Converter, QUILL
Studio, QUILL Cast, Quill Beacon and QUILL Social. QUILL and QUILL Lite are
different: there Alt+Shift with F6 to F11 are editing commands, and the
Scribe commands have no key until you give them one in the Keymap Editor.

### Troubleshooting

When something goes wrong, you hear one sentence that names Scribe for
Documents and the file, and usually Scribe's own reason. QUILL Player adds a code,
such as QUILL-SCRIBE-PAGES, which you never hear. It is in the Details box in
Conversions on This Computer and in **Copy Details**, for when you ask for help.

| Code | What you hear | What to do |
|---|---|---|
| QUILL-SCRIBE-SIGNIN | "Your Scribe for Documents sign-in has ended. Conversions are paused until you sign in again." | In Conversions on This Computer, press **Sign In...** on the job. It carries on when you are signed in. |
| QUILL-SCRIBE-SIGNIN-LOCAL | That no port could be opened to receive the sign-in, or that the browser could not be opened | Allow QUILL apps in your security software, then **Try Again**. Or press **Copy Sign-in Link** and paste it into any browser. |
| QUILL-SCRIBE-PAGES | "Scribe for Documents could not convert Notes.pdf:", Scribe's message, then "Use Buy Pages in the Conversions on This Computer window, then Retry." | Press **Buy Pages**, buy pages in your browser, then **Retry**. Without pages, Scribe still makes a free preview of the first two pages. |
| QUILL-SCRIBE-PASSWORD | "Notes.pdf needs its password. Open the Conversions on This Computer window to enter it." | Press **Enter Password...** on the job. After three wrong tries, press **Retry** for three more. |
| QUILL-SCRIBE-BUSY | "Scribe for Documents asked QUILL Player to slow down; trying again in a minute." | Nothing. QUILL Player waits a minute and carries on. |
| QUILL-SCRIBE-NOTDOC | "Scribe for Documents cannot convert Data.xml: it takes PDF, pictures, Office, OpenDocument, text, EPUB and MOBI files, not web pages." | Save the file as Word or PDF and send that. |
| QUILL-SCRIBE-TOOBIG | "Video.pdf is 612 MB. Scribe for Documents takes files up to 500 MB." | Split the document, or save a copy with smaller pictures. Nothing was sent. |
| QUILL-SCRIBE-GONE | Scribe's reason; the row says "No longer in your Scribe account" | Press **Remove from List**, and convert the file again if you need it. |
| QUILL-SCRIBE-OFFLINE | "Reconnecting to Scribe for Documents; your conversion is still running there." | Nothing, usually. QUILL Player reconnects by itself without uploading again, and says nothing when it is back. |
| QUILL-SCRIBE-SAVE | That the download folder is not writable or could not be made | Free some space or choose another **Download folder** in Options, then **Retry**. No more pages are used. |
| QUILL-SCRIBE-OFF | "Scribe for Documents is disabled in Safe Mode." | Start QUILL Player normally. Nothing was queued. |
| QUILL-SCRIBE-FAILED | "Scribe for Documents could not convert Notes.pdf:" and Scribe's reason | Press **Retry**. If it fails again, press **Copy Details** and send that to support. |

**The book did not open.** See [When the book does not open by
itself](#when-the-book-does-not-open-by-itself). If the DAISY book's
navigation cannot be read, use the MP3 instead: Next Steps, **Play in Media
Player (MP3 audio)**.

### Questions people ask

**Does QUILL Player send anything without asking?** No. Every upload needs **Send
and Convert** in the Convert dialog, which first says exactly what will be
sent and where. There is no "don't ask again".

**Will a second format cost more pages?** No. Pages are charged once for each
document. Use **Download Formats...** in Documents in My Scribe Account for another
format of a document already in your account.

**Can I use QUILL Player and QUILL at the same time?** Yes. Every QUILL app on this
computer shares one sign-in, one queue and one Options window. Only one
sends at a time, and only the app running the job speaks; the others show
the same rows quietly. If another QUILL app is running the job, the result
sentence ends "Open it from the Conversions on This Computer window."

**Can I stop a conversion?** Scribe cannot be stopped once it starts.
**Cancel Waiting** stops QUILL Player waiting and downloading, and says so.

**What happens if I close QUILL Player during a conversion?** Nothing is lost. The
next QUILL app to start downloads what was made and tells you once.

**Where is the privacy information?** In Scribe for Documents Options, under
**Powered by Scribe for Documents**, and in the QUILL user guide's Scribe for
Documents chapter: where documents go, how long they are kept, and how to
delete them.

**Why are there two files?** The MP3 is one long recording for any player
or phone. The DAISY book is the same speech with the document's headings
as chapters, which is what the Player opens. A second format of the same
document uses no pages.

### F1 in the Scribe windows

Press F1 in any Scribe window for what it is for, then the control you are
on:

| Window | What F1 tells you |
|---|---|
| Convert with Scribe for Documents | What is sent and where, the formats, the settings, and the pages it uses |
| Conversions on This Computer | The jobs, their stages, and every command on a job |
| Documents in My Scribe Account | Your documents and the Trash, and what each button does |
| Scribe for Documents Options | The family's one set of Scribe choices |
| Sign In to Scribe for Documents | Signing in on Scribe's own page, in your browser |
| Password for Notes.pdf | A PDF's password, used once and never saved |


## 14. Settings

**File > Preferences...** (Ctrl+,) gathers the player's settings in one window:
**Audio Output Device...**, **App Sounds Play On...** and **Slider Keys...**
(buttons that open their own windows; Slider Keys is described under "Arrows in
the Chapters tree, sliders and page tabs"), and, in a box labelled **This session only**, Compact mode, Magical
mode, Always on top and the Sleep timer, which reset when the player closes. Each
does exactly what its menu row does. **Treat items longer than this as books**
(ten minutes unless you change it) controls the X key and which files
resume. See sections 4 and 6a. **Find a setting** searches these and
the settings that stay in the main window: type "skip silence", press Down to
the match and press Enter, and Preferences closes, the Audio page comes forward and the focus lands on Skip
silence.

Use **Alt+G** for the effects list or the **Audio** page to adjust the
ten bands. The menus also offer Sleep Timer under Play and Audio Output
Device (Ctrl+Shift+K) under Sound. View holds Mini Player (Ctrl+Shift+M),
Compact Mode (Ctrl+Alt+K), Magical Mode (Ctrl+Shift+G) and Always on Top
(Ctrl+Alt+Shift+T). Player saves listening positions for books and keeps
bookmarks. Use **Sound > Remember** for item speed and volume. Section 8
explains how to keep effects.

---

## 15. Privacy and safety

- The player makes **no network calls** except to the sources you choose; there is
  no telemetry.
- **Lyrics** are fetched from LRCLIB only when you open the Lyrics window,
  sending the song's artist, title, album and length, and are kept in memory
  only.
- **AI** is used only when you ask, through the AI you chose (Section 13b).
  What goes is text: the book's title, chapter names and your place, and for a
  summary or recap a short transcript made on your computer. Audio never goes.
- **Safe Mode** disables all network sources and every AI command — local
  playback still works.
- Protected BARD content is handled only through the sanctioned mechanism; a
  decrypted copy is never written to disk.
- Your BARD sign-in and any keys live only in your operating system's secure vault,
  never in a settings file or the app itself.

---

## 16. Accessibility notes

- Every control is keyboard-operable and screen-reader- and braille-announced.
- Sliders are arrow-adjustable and speak their values: Up and Right mean more
  (louder, further on), Down and Left less, Page Up and Page Down in bigger steps,
  and Home and End go to the top and the bottom. **Slider Keys...** in
  Preferences turns Up, Down, Page Up, Page Down, Home and End round to match
  a standard Windows slider instead, in every Quill app at once.
  Lists read a full sentence per row and support first-letter search; reordering
  never needs a drag.
- The player honors your system High Contrast, dark mode, reduced-motion, and text
  scaling.
- Nothing important is conveyed by color alone.

---

## 17. Troubleshooting

- **"Could not open …"** — the file may be a format the current engine can't play;
  try another file, or ensure the bundled engines are present next to the app.
- **EQ / boost / skip-silence are greyed out** — libmpv isn't loaded on this
  system; core playback still works.
- **No tray icon** — you're on macOS (which has no notification-area tray), or
  Windows has hidden it in the overflow area (press Windows+B, then the arrow
  keys); otherwise use the window itself.
- **It didn't resume where I expected** — your place is tied to the audio itself,
  so a moved or renamed copy of the same recording resumes; a *different*
  recording of the same title (another narrator, another edition) is a separate
  book with its own place, and a position in the first few seconds is not kept
  (see "Picking up where you left off").

---
- **Text looks blurry, or a window is the wrong size.** QUILL Player scales itself for each monitor. Text stays sharp at 125, 150 or 200
  percent, and when you move a window to a monitor with different scaling;
  windows and list columns keep their proportions. If a window looks wrong at
  your scaling, you can turn this off to see whether it is the cause. Search
  Windows for "Edit environment variables for your account", add a variable
  named `QUILL_DPI_UNAWARE` with the value `1`, and start QUILL Player again.
  Windows then stretches it the old way, so text is blurrier. Delete the
  variable to put scaling back, and tell support what you saw.

## 18. Feature availability at a glance

| Available now | Still to come |
| --- | --- |
| The Deck, the Playlist and the Winamp keys | Up Next (a queue before the Playlist) |
| Open file / folder / location / DAISY, resume | Always-on hotword (say a wake word to start) |
| **Hands-free voice (offline, QUILL's speech engines)** | Spoken chapter intros / soundscape |
| Chapter **tree** (multi-level, DAISY) | Spoken chapter intros / soundscape |
| **Summarize Chapter + AI Recap, Ask, Find the Part Where (AI)** | Automatic (server) cross-device sync |
| **Copy/Export bookmarks + Sync bundle** | Embedded in-QUILL window; zero-gap gapless |
| Book Library (LibriVox) + multi-track | BARD sources (NLS contract) |
| 10-band EQ, boost, normalize, skip-silence | Embedded in-QUILL player window |
| Go to Position (H:M:S), bookmarks | Full DAISY 3 read-along |
| Sleep timer, mini-player, status bar (F6) | |
| Magical welcome-back, compact / on-top | |
| System tray, in-QUILL launch, updates | |

For the complete design and the phased build plan, see the PRD next to this guide
(`prd.md`).

## Finding a setting or a command

QUILL Player keeps most of its options in its menus, and
**Help > Find a Setting or Command** (**Ctrl+Shift+P**) searches menus,
the Deck and the lists. Try **Say What's Playing** for the title, chapter,
time and playback state, or **Resume the Last Item** to pick up where you
left off. Choose the row you want in a list before opening the search. **Ctrl+Alt+Shift+S** now saves Up Next as a playlist. To search the
settings in Preferences, press **Ctrl+,** and use **Find a setting**.

1. Press **Ctrl+Shift+P**.
2. Type part of what you are looking for, such as "bookmarks". The list
   below narrows as you type. Each row names its menu or control and gives
   its shortcut if it has one. You can also type a key such as Ctrl+O.
   An option also says whether it is on or off.
3. Press **Down** to move into the list, and **Enter** on the one you want.

Enter does exactly what choosing that row from its menu would do. For an
option, it switches it and tells you whether it is now on or off. Escape
closes the window without doing anything.

## What's New

**Help > What's New** (**Ctrl+Shift+F1**) opens the player's changelog in your
browser: what changed in the version you have, grouped by subject. Every Quill
app has the same door on the same key.

## Licences and notices

QUILL Player is free and released under the MIT License. It also includes software,
data and sounds from other projects, each under its own licence.

To read them, open the Help menu, choose About QUILL Player, and then choose the
Licences and Notices button. The list opens as a plain text file, with one
heading for each component: what it is, its licence, who holds the copyright
and what the licence asks of us. The full licence texts are at the end.

The same file, THIRD-PARTY-NOTICES.txt, and QUILL Player's own licence, LICENSE.txt,
are also in the folder where QUILL Player is installed or unpacked, so you can open
them without starting the app.

## Getting help

Support is run by **Community Access**, and the address is
**support@community-access.org**. A person reads it, and replies come back by
email.

The quickest way there is **Help > Get Help from Support...** (Ctrl+Alt+F2),
which every app in the family answers with the same form: what kind of message
this is, a subject, what happened, and -- if you want an answer -- an email
address to reply to. What you expected and how to reproduce it are optional,
and worth more than anything else when you can give them.

Press Send and your **own mail program opens with the whole message already
written**, addressed to support, with QUILL Player's name and version and your Windows
version filled in at the bottom. Nothing is sent until you send it there, so you
can read it over, add anything, or change your mind.

If this machine has no mail program set up -- webmail only, say -- the app puts
the whole message on your clipboard and tells you the address, so nothing you
typed is lost. And writing to **support@community-access.org** yourself always
works just as well: there is no form you have to use. Say which app you were
using and what happened.
