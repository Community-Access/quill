# QUILL Player - User Guide

QUILL Player is an accessible player for music, audiobooks and any other audio,
built for people who read with a screen reader and a braille display. If you
grew up on Winamp, it answers to the keys already in your fingers. Everything
works from the keyboard, everything important is spoken, and nothing hides
behind a mouse-only control. This guide explains every feature and every
shortcut, and names every safeguard.

Until version 1.0 it was called Quill Media Player. Your books, bookmarks,
places and settings carry over as they were; only the name changed.

QUILL Player is an app of its own, with a window and an icon in the
notification area. You open it from the Start Menu, or from QUILL with
**Tools > Media > Media Player...**, which opens the same QUILL Player (and
offers to install it if it is not on this computer). Either way it is the
same library, bookmarks, places and settings.

In brief, QUILL Player has: the **Deck** and the **Playlist**, the Winamp
keys, playback and **chapter navigation as a tree**, resume, bookmarks, **Go
to Position (H:M:S)**, **Open Location** for a web address, your own
**Audiobookshelf** server, the **10-band equalizer and sound effects**,
**VST3 plugins**, **DAISY navigation** (single- and multi-file), the **Book
Library** (LibriVox), the **sleep timer**, the **mini-player**, the
**multi-field status bar** (F6 review) and a **braille status line**, a
**Verbosity** choice, its own **speech without a screen reader**, the Magical
**welcome-back** recap, and the **AI chapter summary and recap**.

---

## 1. Getting started

### Install and launch

Install QUILL Player from QuillVille, the family's app store, or from its own
installer. Setup asks two things, each with a check box your screen reader
reads as checked or not checked:

- **Create a desktop icon**, on the page of additional tasks. It is not
  checked on a first install, so you get a desktop icon only if you ask for
  one. When you install a newer version over the old one, it is checked if
  you already have the icon; clear it then and the icon is removed.
  Uninstalling removes the icon too.
- **Launch QUILL Player now**, on the last page. It is checked, so QUILL
  Player opens when you choose **Finish**; clear it if you would rather start
  it later. When QUILL Player updates itself, Setup runs without these pages
  and the Player starts again by itself.

After that, open **QUILL Player** from the Start Menu, or from the desktop
icon if you chose one.

### When QUILL Player updates itself

When you choose **Install and restart now**, QUILL Player closes and a small window
opens in its place, titled "Updating QUILL Player". It says what the update is doing,
for example "Waiting for QUILL Player to close", "Installing the shared runtime: 40
percent" or "Finishing", with a progress bar beside it, and you hear each new
step, at most every thirty seconds. The installer runs quietly, with no pages
to answer.

- **Cancel** stops the update before anything is changed, and the Player opens
  again as it was. It is there only while stopping is safe. Once the update is
  replacing files it is turned off, and you hear why: stopping part-way could
  leave the Player broken.
- **Close**, or Escape, closes only that window. The update keeps going.

When it is done, the Player opens again by itself and says, for example,
"Updated to 1.1.0." If the new version cannot be installed or does not start,
the Player goes back to the version you had and tells you what happened; nothing
of yours is changed. An update that brings a new QuillVille Runtime makes
Windows close the small window part-way. The update carries on, and the Player
still opens again when it is done.

If you would rather answer the installer's own pages, turn on **Show Each
Installer's Full Setup Window** in QuillVille's Options menu. A portable copy
updates without this window: the Player closes, its folder is swapped for the new
one, and it opens again.

### First run

Until you open something, the player opens with focus on a line called
**Getting started**, just before the Deck, which reads "Nothing is open
yet. Open File (Ctrl+O) plays a file, or Open Folder as Book (Shift+L)
plays a folder in order." Press **Ctrl+O** to choose a file, or **L**, Winamp's
key for the same thing. The Getting started line goes away as soon as something
opens, and from then on the player opens with focus on the **Deck**.

---

## 2. The window, by ear

The window starts small, with only what you need to listen: the Deck, the
playback controls and the title. Moving through it with Tab, you meet these in
order:

1. **The Deck** - the player's controls, and where the player opens. Your
   screen reader calls it a slider, named for what is playing (and the
   chapter, in a book with chapters). It holds no text to read, so the arrow
   keys never read a line of it: Up and Down change the volume and you hear
   only the new volume. Press **Enter** to hear where you are. While nothing
   is open, its name tells you how to begin. Section 4 lists its keys.
2. **Playback controls** - Play/Pause, Stop, Rewind, Forward, "Where am I?",
   Mute, the position slider, the Speed choice and the volume slider, and
   Previous/Next chapter when the item has chapters (they are not there at all
   when it has none). Everything they do, the Deck does from the keyboard
   too; they are here for anyone who prefers buttons.
3. **AI** - a read-only line saying which AI the player uses, if any. Press
   Enter on it to open Choose Your AI (Section 13b).
4. **Status bar** - the title, the state and where you are, field by field
   (Section 11). Press **F6** to hear the next field.

The title of what is playing is also the window's title, so it changes the
moment B or Z moves to another track.

Before anything is open, one Shift+Tab from the Deck is a line naming the two
ways to begin.

Two more parts are there when you want them, and the player remembers which
you left showing:

- **The Playlist** (**View > Playlist**, **Alt+E**) - a list of what will
  play, one row per track, with its number, title, length and whether it is
  playing, paused or played. It sits just after the Deck. Section 3a is all
  about it.
- **The tabs** (**View > Tabs (Chapters, Bookmarks and Audio)**,
  **Ctrl+Alt+T**) - three pages: Chapters, Bookmarks and Audio. Press
  Ctrl+Tab to move between them. A command that needs one of them shows it
  for you: **Alt+G** opens the Audio page, and **Ctrl+Alt+M** the Bookmarks
  list.

The Book Library is a window of its own (**File > Book Library...**, Alt+L).

**The Deck is home.** The player opens on it, and wherever you are in the
window, **Escape** brings you back to it. **Ctrl+Alt+P** (**View > Go to the
Deck**) does the same, even from a box you can type in. An open drop-down
list keeps its own Escape, which closes the list; press Escape again to go
back to the Deck.

### Menus at a glance

Press Alt (or F10) to reach the menu bar, Left and Right to move between the
menus, and Down to open one. Every row says its key, so a walk through the
menus is also a way to learn them. The menus run in the order you are likely
to need them, and the things you do most come first in each.

- **File** (Alt+F) - opening things: Open File (Ctrl+O), Open Folder as Book
  (Shift+L), Open Location (Ctrl+L), Open DAISY Book (Ctrl+Alt+D), Book
  Library (Alt+L), Audiobookshelf Library (Alt+Shift+K), Open Playlist
  (Ctrl+Alt+O), Save Playlist (Ctrl+S), File Info (Alt+3), Continue
  Listening (Ctrl+Shift+L) and Forget Last Session (Ctrl+Alt+Shift+L). Then
  Bookmarks & Sync (export and import), Back Up Family Settings
  (Ctrl+Shift+F10), Restore Family Settings (Ctrl+Shift+F11), Preferences
  (Ctrl+,), Minimize to Tray (Ctrl+W), the Show and Hide Key
  (Ctrl+Alt+Shift+H) and Exit (Ctrl+Q).
- **View** (Alt+V) - what the window shows: the Playlist (Alt+E), the Tabs
  (Ctrl+Alt+T), Elapsed or Remaining Time (T) and the Mini Player
  (Ctrl+Shift+M); Classic Keyboard Mode (Ctrl+Alt+Shift+F6), Compact Mode (Ctrl+Alt+K), Magical Mode (Ctrl+Shift+G) and
  Always on Top (Ctrl+Shift+T); and where focus goes: Go to the Deck
  (Ctrl+Alt+P), Review Status Field (F6), Read Status Bar (Shift+F6) and
  Braille Status Line (Ctrl+F6).
- **Play** (Alt+P) - the menu you will use most: Play (X), Pause (C), Stop
  (V), Stop After Current (Ctrl+V); Previous Track (Z), Next Track (B),
  Previous Chapter (Ctrl+Alt+Left), Next Chapter (Ctrl+Alt+Right); Go to
  Position (Ctrl+G, or Ctrl+J), Back to Where I Was (Alt+Left), Jump to File
  (J); Repeat (R), Shuffle (S), Play Checked Chapters (Ctrl+Alt+Shift+F5) and the Sleep Timer (Alt+Shift+Z). Its **Time
  and Play Order** submenu has the time and play-order readouts
  (Alt+Shift+1, 2, 3 and 5), Say Title (Alt+Shift+6), Review the End (Shift+R), Jump By (Alt+Shift+J),
  Repeat Last Jump (Alt+J), Go to the Playing Track (Ctrl+Alt+Down) and
  Continue After a Stop (F12); then Play History (Ctrl+H), Lyrics
  (Ctrl+Alt+L) and Post What's Playing to Mastodon (Alt+Shift+X).
- **Bookmarks** (Alt+B) - Add Bookmark (Ctrl+B), Add Bookmark with Note
  (Ctrl+Shift+B), Next Bookmark (F2), Previous Bookmark (Shift+F2), Go to
  Bookmarks List (Ctrl+Alt+M), Edit Bookmark Note (Ctrl+Alt+N), Copy Bookmark
  to Clipboard (Ctrl+Shift+C), Read My Notes Aloud as I Reach Them, and Remove
  All Bookmarks for This Item (Alt+Shift+Delete).
- **Playlist** (Alt+Y) - Add Files (Shift+Insert), Add Folder (Insert), Mark
  Tracks (Ctrl+Alt+Shift+T),
  Remove from Playlist (Delete), Move Up (Alt+Up), Move Down (Alt+Down), Move
  to Position (Ctrl+Alt+Shift+J), Undo (Ctrl+Z) and Clear Playlist
  (Ctrl+Shift+Delete); Relocate Missing Tracks (Ctrl+Alt+Shift+O) and Relocate
  Remembered Files (Ctrl+Alt+Shift+F); then Sort, Randomise Order
  (Ctrl+Shift+R), and a **Views** submenu for how the list is shown.
- **Sound** (Alt+S) - Volume Up (Ctrl+Up), Volume Down (Ctrl+Down), Mute or
  Unmute (Ctrl+M), Set Default Volume (Ctrl+Alt+Shift+Home), Return to Default
  Volume (Ctrl+0); Faster (Ctrl+Shift+Up), Slower (Ctrl+Shift+Down), Set Speed
  (Ctrl+Alt+Shift+Up); Equalizer and Effects (Alt+G), Audio Output Device
  (Ctrl+Shift+K) and App Sounds (Alt+Shift+M); then Volume Presets
  (Alt+Shift+7, 8 and 9), Balance (Ctrl+Alt+Shift with Left, Right and Down,
  and Mono on Ctrl+Alt+Shift+M), Sound Effects (Night Mode On or Off on
  Shift+N, Effects Off, to Compare on Alt+Shift+0, Remember Sound for This
  Item on Ctrl+Alt+Shift+E, Sound Presets on Ctrl+Alt+Shift+P and Restore
  Sound Defaults on Ctrl+Alt+Shift+0), Say Equalizer and Effects
  (Ctrl+Shift+E), and the **Plugins** submenu: Use Plugins
  (Ctrl+Alt+Shift+U), Plugin Chain (Ctrl+Alt+G) and Get Plugins
  (Ctrl+Alt+Shift+G).
- **AI** (Alt+I) - Ask (Ctrl+Shift+8), Find the Part Where (Ctrl+F3),
  Summarize This Chapter (Ctrl+Alt+C), AI Recap of Where I Am (Ctrl+Alt+R), Which
  AI Am I Using (Ctrl+F8) and Choose Your AI (Ctrl+Shift+F8), then an
  **Accounts and Usage** submenu (Section 13b).
- **Help** (Alt+H) - Find a Setting or Command (Ctrl+Shift+P), Check for
  Updates (Ctrl+Alt+U), **Winamp Keys...** (Ctrl+F1), the whole key map in a
  window you can read line by line and copy, Key Card (Alt+Shift+/), Family
  News (Ctrl+Alt+PageDown), Get Help from Support (Ctrl+Alt+F2), What's New
  (Ctrl+Shift+F1), Changelog (Alt+Shift+F12), Activity (Shift+F9), Repeat Last Result (F9), **Release
  Channel...**, where you choose which updates you get: Stable, Beta or Dev,
  and About QUILL Player (Ctrl+Alt+A).
- **Window** (Alt+W) - the Player's open windows, so you can move to one.

For example, to set the sleep timer: press Alt+P for the Play menu, then T for
Sleep Timer.

---

## 3. Opening things to play

- **Open File** - **Ctrl+O**, or **L**. Choose an audio file or audiobook (MP3,
  M4B, M4A, AAC, OGG/Opus, FLAC, WAV, and more). It becomes the Playlist.
- **Open Folder as Book** - **Shift+L** (Ctrl+Shift+O still works too). Point
  it at a folder of audio and it plays the files in order as one book.
- **Open Location** - **Ctrl+L**, as in Winamp. Type or paste the address of a
  file or stream on the web; it must start with https. If you have just copied
  an https link, it is already in the box, so Ctrl+L then Enter plays it.
- **Open DAISY Book** - **File > Open DAISY Book...** (Ctrl+Alt+D). Choose the
  book's `.ncx`; the player reads its heading structure into the Chapters tree
  (single- and multi-file DAISY audio books).
- **Book Library** - **File > Book Library...** (Alt+L). Search the free
  **LibriVox** catalog, pick a book, and press **Play**; its sections appear in
  the Chapters tree and the Playlist. A result with no recording yet ends "no
  audio to play". If you used an earlier version, the Book Library was on
  Ctrl+L; that key is Open Location now, as it is in Winamp.
- **Open Playlist** - **File > Open Playlist...** (Ctrl+Alt+O) reads an M3U,
  M3U8, PLS or XSPF playlist. Supported local audio references and HTTPS
  addresses come in, including moved or currently unavailable local tracks.
  Unsupported references are left out and counted.
- **Audiobookshelf** - **File > Audiobookshelf Library...** (Alt+Shift+K)
  plays the books on your own Audiobookshelf server (Section 3b).
- **From inside QUILL** - open the player from **Tools > Media > Media
  Player...**; it opens this same app, with your library, bookmarks and
  places.

Opening a file loads it; press **X** to play. When you open a book you've heard before, it **resumes exactly where you left
off** - you don't have to find your place again. Your place is saved every
fifteen seconds while you listen and again the moment you close the Player, so
closing never loses the last few seconds.

---

### Personalize Book Library results

In the standalone Book Library window, Search for a title, then choose **Arrange** or use the Results context menu. Pin a book, hide or restore it, give it a personal display name, show hidden results, and save and switch named views. **Apply View Changes** remembers the arrangement for later searches. Cancel without applying leaves saved preferences unchanged. Book titles, authors, availability, and actual playback remain intact; results with ambiguous identities retain their directory order.

### Open files from Windows

The installed QUILL Player appears in File Explorer's **Open with** and in
Windows **Settings > Apps > Default apps** for audio files, audiobooks and
supported playlists. The installer does not change your existing choices.

Press **Ctrl+,** for Preferences, select Windows Integration, then choose **Set as
Default Media Player...** (or search for that name in Find a setting). Windows opens Default apps, where you can find QUILL
Player and choose it for each format. If Player isn't listed, install it:
a portable copy does not add itself to Windows. Player plays sound
rather than displaying video, so it does not register video file types.

Opening a file or supported playlist from Explorer passes it to the running
Player if it is already open. Windows passes one file per Open with command.

### Classic Keyboard Mode (optional)

Classic Keyboard Mode leaves only the Deck, for people who want Player to feel
like Winamp. The menu bar, status bar, tabs and buttons go away, and the
Playlist, the Equalizer and the Book Library open as separate windows when you
ask. It is off until you turn it on, and playback carries on as you switch.

#### Turn Classic on and off

Press **Ctrl+Alt+Shift+F6**, or choose **View > Classic Keyboard Mode**. You
should hear "Classic Keyboard Mode. F1 for keys. Ctrl+Alt+Shift+F6 restores
normal view." Press the same key in any Classic window to go back. You hear
"Classic Keyboard Mode off. Normal layout restored."

To start in it every time, open Preferences, choose **Startup** and check
**Start in Classic Keyboard Mode**. Safe Mode always starts in the normal
window.

#### Find a key, a command or a setting

- **F1** opens the Classic Keyboard Guide, a searchable list of the keys for the
  window you are in. Type a key or a word, then Tab to the results.
- **Ctrl+F1** opens the same list with the keys of every Classic window.
- **Alt+F** or **F10** opens the menus for one command.
- **Ctrl+P** or **Ctrl+,** opens Preferences.

#### Move between the Classic windows

- **Alt+E** opens the Playlist, **Alt+G** the Equalizer and **Alt+L** the Book
  Library. If the window is already open, the key goes to it; pressed inside it,
  the key closes it.
- **Ctrl+Tab** and **Ctrl+Shift+Tab** move between the Deck and the windows that
  are open.
- **Escape** or **Ctrl+F4** closes the window you are in and goes to the Deck.
- **Alt+W** or **Ctrl+Alt+P** goes to the Deck and leaves the others open.
- **Alt+M** minimizes Player, and **Ctrl+A** on the Deck turns Always on Top on
  or off.

The playback, time and volume keys on the Deck are the ones in Section 4.

#### Chapters in Classic

Chapters work in Classic. Only the Chapters tree is missing; it comes back when
you leave.

- **Ctrl+Alt+Left** and **Ctrl+Alt+Right** go to the previous and next chapter.
  They work on the Deck, in the Playlist and in the Equalizer, but not in the
  Book Library.
- **Enter** on the Deck says where you are, including "Chapter 3 of 12" and the
  chapter's title.
- **Ctrl+Alt+Shift+F5** opens Play Checked Chapters, a list of the chapters with
  check boxes (see Section 5). It works from every Classic window. **Ctrl+Alt+T**,
  which shows the tabs in the normal window, opens the same list here. Both
  need a book that is one file on this computer.

#### Bookmarks in Classic

- **Ctrl+Alt+B** adds a bookmark from any Classic window. On the Deck, Ctrl+B
  does too; in the Playlist, Alt+I does.
- **F2** and **Shift+F2** go to the next and previous bookmark.
- **Ctrl+Alt+M** opens **Classic Bookmarks**, a list of this item's bookmarks.
  Choose one and press Enter to go there. If there are none, you hear "No
  bookmarks are available."

The Bookmarks page comes back when you leave Classic.

#### Keys in the Classic Playlist

The arrows, Page Up, Page Down, Home and End move through the list, and Enter
plays the row you are on. None of these keys deletes a file.

| Key | What it does |
| --- | --- |
| Ctrl+O | Opens a playlist |
| Ctrl+S | Saves the playlist |
| L or Shift+Insert | Adds files |
| Shift+L or Insert | Adds a folder |
| Ctrl+L | Adds an https address without playing it |
| Ctrl+Z | Plays the first track |
| Ctrl+B | Plays the last track |
| Alt+Backspace | Undoes the last change |
| Ctrl+A | Selects every row |
| Ctrl+I | Turns the selection inside out |
| Delete | Removes the selected rows |
| Ctrl+Delete | Keeps only the selected rows |
| Alt+Delete | Removes tracks whose files have gone, after asking |
| Ctrl+N or Ctrl+Shift+Delete | Clears the playlist |
| Ctrl+R | Reverses the order |
| Ctrl+Alt+A | Goes to the first row without playing it |
| Alt+Up and Alt+Down | Move the selected rows |
| Alt+3 | Reads the file's details |

Two keys change here. Ctrl+Z plays the first track, as in Winamp, so Undo is
Alt+Backspace; and Ctrl+B plays the last. Shift+F10 still opens the row's menu,
with Mark Tracks and Relocate Missing Tracks.

#### Keys in the Classic Equalizer

The window has one line, which reads your settings.

| Key | What it does |
| --- | --- |
| 1 to 0 | Raise the ten bands, lowest first |
| Q to P | Lower the same ten bands |
| Grave | Raises the volume boost |
| Tab or Shift+Grave | Lowers the volume boost |
| N | Turns the equalizer on or off |
| S, Ctrl+S or Ctrl+Alt+S | Opens the presets |
| A | Turns automatic remembered sound on or off |

Sound you saved with Remember Sound for This Item (Ctrl+Alt+Shift+E) loads by
itself, as it does in the normal window. Press **A** if you want Classic to leave
the sound alone. You hear "Automatic remembered sound off", and Player remembers
your choice. The normal window is not affected.

#### What needs the normal window

Mini Player, Compact Mode, Magical Mode, the Audio page's sound effects, the
Chapters tree and the Bookmarks page are in the normal window only. If a command
needs one of them, Player says so. **Ctrl+W** still hides Player in the tray, and
Alt+F4 still does what you chose in Preferences.

### Explorer playback commands (Windows installed edition)

You can play, queue or collect audio from File Explorer without opening Player
first. A portable copy does not add these commands.

The commands are added only for the person who installs Player, even on a
computer that several people use. Anyone else who wants them runs Player's
installer from their own Windows account.

#### Play or queue something

1. In File Explorer, select one audio file, playlist or folder.
2. Press the Applications key or **Shift+F10**. On Windows 11, choose **Show more
   options**.
3. Choose a command.

- **Play with QUILL Player** replaces the Playlist and starts it. If
  Player remembers your place in the first file, it carries on from there, as
  Ctrl+O does.
- **Play Next in QUILL Player** puts it straight after the track that is playing.
- **Add to QUILL Player Queue** puts it at the end of the Playlist.
- **Add to QUILL Player Playlist...** makes a new playlist file, either empty or
  copied from one you have, and adds your audio to it. It never replaces a file,
  and what is playing is not touched.
- **Play Folder Including Subfolders with QUILL Player** and **Queue Folder
  Including Subfolders with QUILL Player** take in everything below the folder.

The last three are off until you turn them on. The commands work on one item at
a time.

#### What you should hear

Player says what it did, for example "Queued 12 items. 2 left out." Items are
left out when they are not audio Player supports, are missing, or are on the
internet or a network. Hidden files and links are skipped. One command takes up
to 2,000 items and looks up to 12 folders deep.

Queuing never starts playback. If Player was closed, it opens with your last
session paused, unless Startup is set to **Start fresh**. If nothing was open,
the new tracks wait, stopped: press Alt+E, choose one, and press Enter.

#### Choose which commands appear

Open Preferences (**Ctrl+,**) and choose **Windows Integration**.

- **Explorer actions** lists the six commands. Press Space to check or uncheck
  one.
- **Default mixed folder action** decides what happens with a folder that holds
  both audio and a playlist: **Ask each time** (the setting you start with),
  **Prefer folder audio** or **Prefer one playlist**.
- **Reset Explorer defaults** and **Disable all Explorer actions** change all six
  at once.

Choose OK to keep your changes.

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

### Mark Tracks

Mark Tracks lets you check any tracks, next to each other or not, and then do one
thing with all of them.

1. Choose **Playlist > Mark Tracks...** (Ctrl+Alt+Shift+T), or Mark Tracks from a
   row's context menu. Focus starts in the list of tracks.
2. Move with the arrow keys and press **Space** to check or uncheck a track.
3. Tab to **Action** and choose what to do.
4. Choose **Apply**. **Cancel** changes nothing.

Helpers in the window:

- **Filter tracks** (Alt+F) shortens the list as you type. Checked tracks stay
  checked while they are hidden.
- **Check All** (Alt+K), **Clear All** (Alt+L) and **Invert Checks** (Alt+I) act
  on the whole list, not just what the filter shows.
- **Checked summary** reads how many are checked, how long they run, how many
  have no known length, and their titles.

The actions:

- **Save checked as new playlist** writes a new M3U8 file. It will not replace a
  file that exists. A track that starts at a chapter inside a file cannot be
  saved this way.
- **Play only checked** replaces the Playlist with the checked tracks and plays
  them.
- **Queue checked next** adds copies straight after the track that is playing.
- **Move checked as a group** asks for a position and keeps them in order. Clear
  pins and restore hidden items first.
- **Remove checked from playlist** takes them off the list. The files stay.

Ctrl+Z undoes every one of these except saving. If the Playlist changes while
the window is open, close it and open it again.

### Changing the Playlist


- **L** or **Shift+Insert** adds files after the row you are on; **Shift+L**
  or **Insert** adds a whole folder, as in Winamp's playlist editor. You hear
  how many were added and where: "Added 3 items, now 4 to 6 of 9." (Outside
  the Playlist, L opens a file and Insert opens a folder, as in Winamp's main
  window.)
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
- **Ctrl+Shift+R** puts the list itself in a new random order. (Shuffle, S,
  is different: it changes the order things play in and leaves the list as it
  is.)
- **Ctrl+A** selects every row, and **Ctrl+I** turns the selection inside
  out; you hear how many are selected.
- **Ctrl+Z** undoes the last change, again and again, and says what it undid.
- **Ctrl+Shift+Delete**, or **Ctrl+N** as in Winamp, clears the whole
  Playlist. Ctrl+Z brings it back.
- **Ctrl+F4**, in the Playlist, hides it and takes you back to the Deck, as
  Alt+E does.
- **Ctrl+S** saves the Playlist as an M3U8 file, which other players read too.

The Applications key (or Shift+F10) on a row opens a short menu, including
Play, Relocate Missing Tracks, File Info, Show in Folder and Remove.

### Relocate missing tracks

When you open a playlist and some of its files are not there, they stay in the
list, marked **Missing local file** or **Unavailable drive or path**, and Player
tells you how many. To point them at the right place:

1. Choose **Playlist > Relocate Missing Tracks...** (Ctrl+Alt+Shift+O).
2. Choose **Locate one track** to find one file yourself, or **Map a moved
   folder** to give the old folder and then the new one. Player looks for the
   same subfolders and names under the new folder; it never guesses at a similar
   name.
3. In the **Review Track Relocation** window, read the old and new places with
   the arrow keys.
4. Choose **Apply reviewed matches**, or Cancel to change nothing.

You hear how many were relocated. Order and repeats are kept, what is playing is
not touched, and Ctrl+Z undoes it. Your playlist file is unchanged until you
choose **File > Save Playlist** (Ctrl+S); save under another name to keep both.

If a new file is not the same recording, it starts at the beginning and does not
take on the old file's bookmarks.

#### Files you have listened to before

**Playlist > Relocate Remembered Files...** (Ctrl+Alt+Shift+F) tells Player where
audio you have already listened to is now, so your place and bookmarks go with
it. Player accepts a file only when its contents are the same. If you moved a
book made of several files, open it from its new folder instead.

### Customize the Playlist view

Choose **Pin or Unpin in View** or **Hide or Restore in View** from a selected row's context menu. Pins and hiding affect the view only: they do not change the playing order or remove tracks from the saved playlist. Enter still plays the exact selected track. Use **Playlist > Views > Show or Hide Hidden Items** (Ctrl+Shift+H) to restore even an entirely hidden list.

Clear pins and restore hidden items before moving rows within the actual playback order, then use **Playlist > Move to Position**. Choose **Item Display Name** in the row menu to change the spoken label in the current view. Use **Playlist > Views > Save View** (Ctrl+Alt+Shift+S), **Switch View** (Ctrl+Alt+Shift+V), and **Reset View** (Ctrl+Alt+Shift+N) to name, restore, or clear the active presentation. Reset retains saved views. When opening the exact saved local playlist or local book with distinct track identities, names and views are remembered; streams, repeated tracks, and changed or unsaved playlists remain session-only. Saving an M3U8 includes the normal playlist, not its view preferences.

### The play order: Shuffle, Repeat and Stop After Current

- **R** steps **Repeat** through off, the whole Playlist, and this track. The
  Play menu row says which: "Repeat: all".
- **S** turns **Shuffle** on and off. Shuffle plays every row once, in a random
  order, and **Z** goes back through that same order, so you can return to the
  song you just heard.
- **Ctrl+V** is **Stop After Current**: the player stops when this track ends,
  once, and then the setting turns itself off.

Shuffle and Repeat are kept for next time; Stop After Current is not.

---

## 3b. Your Audiobookshelf server

Audiobookshelf is a free server you run yourself for your own audiobooks, with
an app for your phone. QUILL Player plays its books and keeps your place in
step with the phone app. Stop in the car, open the book here, and it starts
where you stopped.

### Connect a server

1. Press Alt+Shift+K, or choose **File > Audiobookshelf Library...**. The
   Audiobookshelf Library window opens, with focus in the **Library** tree.
2. With no server connected yet, the first row is **Connect an Audiobookshelf
   Server...**. Press Enter on it.
3. Type the server's address. In **Sign in with**, choose a username and
   password or an API token, and fill those in. Then press the **Connect**
   button. The server's libraries appear in the tree.

You connect once. QUILL Player and Quill Radio share one connection, so a
server connected in either app is there in both.

### Find a book

The tree works like any other: Up Arrow and Down Arrow move, and Right Arrow
opens a folder (the first time, you hear it load). Inside a library you find:

- **Continue Listening**: the books you have started, on any device.
- **Titles**, **Authors** and **Recently Added**: the whole library, fifty
  books a page.
- **Search This Library...**: press Enter, then type a title, an author or a
  narrator.

Podcast libraries are left out here: QUILL Player is the family's book player,
and Quill Radio plays Audiobookshelf podcasts.

### Play, resume and keep your place

Open a book with Right Arrow. Its first row resumes where you left off, on
whichever device you last listened. Each row after it starts at a chapter.
Press Enter, or the **Play** button (Alt+P), to play the book. The window
closes when it starts. Escape, or the Close button, closes the window without
playing anything.

- A book in one file plays with its chapters in the **Chapters** tab, so
  Previous and Next Chapter (Ctrl+Alt+Left Arrow and Ctrl+Alt+Right Arrow),
  speed, the sleep timer and bookmarks work as for a book on this
  computer. A book in several files becomes a Playlist of its parts.
- Bookmarks stay on this computer.
- Your place goes back to the server every 15 seconds while you listen, and
  when you play something else, so the phone app keeps up. At the end of the
  book it is marked finished there too.
- If the server cannot be reached, playback carries on and your place is sent
  later.

### Manage servers

The **Audiobookshelf Servers...** row in the tree opens the list of
servers, with **Add Server...** (Alt+A), **Sign In Again...** (Alt+I) and
**Remove** (Alt+R; Delete on the list does the same). When a server stops
accepting your sign-in, its row in the tree says so. Sign In Again fixes it.
Remove asks before it removes anything, and warns you that the server is
removed from Quill Radio too. Nothing on the server itself changes.

### Setting up the server itself

Installing Audiobookshelf, reaching it from away from home, what each message
means and the certificate step are covered once, for both apps, in
[Audiobookshelf, your own audiobook server, in the Quill Radio user guide](https://www.quillforall.org/docs/radio-userguide.html#chapter-18-audiobookshelf-your-own-audiobook-server).

## 4. Playback and the keyboard

The Winamp letters work from anywhere in the window: the Deck, the Playlist,
the buttons, the pages, and the read-only lines, where nothing can be typed.

**The transport keys work all over the window too.** Left and Right seek,
Ctrl+Left and Ctrl+Right make the long jump, Up and Down change the volume,
and Home and End go to the start and the end of the track - on the Deck, on a
button, on a check box, anywhere. The one exception is a control that needs
the key itself: a list (the Playlist, Bookmarks), the Chapters tree, a slider,
a drop-down, the page tabs, or text. There the key does what it always does,
and **Escape** takes you back to the Deck, where it works again. A few keys
belong to the Deck alone, because a button needs them too: Space, Enter, the
digits, Page Up and Page Down.

**Holding an arrow.** Hold Right to go a long way forward: the player moves
as you hold, and says where you are once, when you let go. At the end of the
item it stops at the end rather than running on into the next track.

### Winamp's classic keys

These are the same letters Quill Radio's Recordings player and QUILL Cast
answer to - one shared map, so nothing has to be relearned per app.

| Key | Action |
| --- | --- |
| X | Play, or resume what is paused. While anything is playing, start it again from the top |
| C | Pause / unpause |
| V | Stop |
| Shift+V | Fade out, then stop, as in Winamp; the volume comes back for the next play |
| Ctrl+V | Stop after the current track |
| B | Next track |
| Z | Previous track |
| Left / Right | Back / forward 5 seconds (your seek step, in Preferences) |
| Shift+Left / Shift+Right | Back / forward 30 seconds |
| Ctrl+Left / Ctrl+Right | The long jump back / forward, 5 minutes (in Preferences) |
| R | Repeat: off, all, or this track |
| S | Shuffle on or off |
| T or Ctrl+T | Elapsed time, or time remaining - press again to swap |
| Shift+T | Total length |
| J | Jump to a track: type any part of its title |
| Ctrl+J | Go to Position (the same window as Ctrl+G) |
| L | Open File... |
| Shift+L | Open Folder as Book... |
| Ctrl+L | Open Location... |
| Alt+L | Book Library... |
| Alt+3 | File Info |
| Alt+E | Go to the Playlist, or hide it |
| Alt+G | Equalizer and effects, or back to the Deck |
| Up / Down | Volume up / down, 5 at a time (your volume step, in Preferences) |
| Home / End | The start / the end of the track |
| Ctrl+Up / Ctrl+Down | Volume up / down, even in a list or text |
| Escape | Back to the Deck |

**X restarts.** As in Winamp, X on something playing starts it again from the
top, and you hear "Playing from the start". That includes a book, so press C
(pause) rather than X when you only want to stop for a moment.

**A seek keeps playing.** Left and Right, Home and End, and the digits move
you through the track without stopping it: if it was playing, it keeps
playing, and if it was paused, it stays paused. X starts the track again and
plays it in one press.

**B and Z** step through the Playlist, and you hear the title and where it
sits, for example "Bravo, track 2 of 12". A book that is a *single* file with
chapter marks has no tracks to step through, so they step by chapter instead.

### On the Deck

| Key | Action |
| --- | --- |
| Up / Down | Volume up / down; you hear only the new volume |
| Shift+Up / Shift+Down | Faster / slower |
| Backspace | Normal speed |
| Space | Play or pause |
| Enter | Where am I? The title, the chapter, where you are, how long it is, how much is left, whether it is playing, the speed, which track of the Playlist it is ("Track 2 of 12") and the volume |
| Home | The start of the track |
| End | The end of the track |
| Page Up / Page Down | Previous / next track |
| 0 to 9 (top row) | Jump to 0, 10, 20 ... 90 percent of the way through |
| Ctrl+Alt+Left / Ctrl+Alt+Right | Previous / next chapter |

Up and Down, Left and Right, Home and End work the same way all over the
window, except in a list, a tree, a slider, a drop-down, the page tabs or
text, which need them.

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
| Numpad 0 | Open File... (in the Playlist, Add Files) |
| Ctrl+Numpad 0 | Open Location... |
| Numpad decimal | Jump to File |

### Speed

The speed keys are the same as in QUILL Cast and Quill Radio, and they move by
your **Speed Steps** (a quarter, unless you chose otherwise in Preferences).
Each one says the new speed, for example "Speed 1.25".

**How fast it goes.** QUILL Player plays from a quarter speed up to 5 times
by default, and faster if you raise **Fastest Speed** (up to 100 times): open
**File > Preferences...** (Ctrl+,), choose **Playback** and press **Fastest
Speed...**. The speed keys, Set Speed and the Speed choice all
go as far as your Fastest Speed. The pitch stays the same at every speed. If
the mpv playback engine is not installed, the Windows playback engine stops at
4 times, and the player tells you so when you ask for more.

| Key | Action |
| --- | --- |
| Ctrl+Shift+Up / Ctrl+Shift+Down | Faster / slower |
| Period / Comma | Faster / slower |
| Shift+Up / Shift+Down (on the Deck) | Faster / slower |
| Backspace (on the Deck) | Normal speed |
| Ctrl+Alt+Shift+Up | Set Speed: type a speed such as 2.5, or a change such as x2, /2, +0.5, +20% or 150% |

A speed the keys reach between the quarter steps, such as 1.35 with fine
steps, is kept exactly, and the Speed choice shows it.

### Time, the play order and the end

These keys are the same in Quill Radio's Recordings player and in QUILL Cast.
The time keys say the time without changing what T shows.

| Key | Action |
| --- | --- |
| Alt+Shift+1 | The time elapsed |
| Alt+Shift+2 | The time left |
| Alt+Shift+3 | The total length (Shift+T says it too) |
| Alt+Shift+5 | The play order: shuffle, repeat, stop after this track, the stop marker, the sleep timer and the volume. Nothing changes |
| Alt+Shift+6 | The title of what is playing, and which track of the Playlist it is |
| Shift+R | Review the end: play the last 10 seconds of this chapter, or of the track when it has no chapters |
| Alt+Shift+J | Jump By: type an amount such as +5:00, -30 or back 2:30 |
| Alt+J | The last jump again |
| Alt+Shift+7, 8 and 9 | Volume 33, 66 and 100 percent |
| Ctrl+Alt+Down | Go to the playing track in the Playlist |
| F12 | Continue after a stop |

**The JAWS keys.** If you used the JAWS scripts for Winamp, their keys work
in QUILL Player too: **Alt+Shift+T** says the time elapsed, **Alt+Shift+R**
the time left and **Alt+Shift+S** the play order, and **Ctrl+Alt+Comma**,
**Ctrl+Alt+Period** and **Ctrl+Alt+Slash** set the volume to 33, 66 and 100
percent. QUILL Cast already uses those keys for its transcripts and its
podcast settings, so there only the number keys work.

**Review the end.** Shift+R is for checking that a chapter or a track is
complete. In a book with chapters it plays the last seconds of the chapter you
are in, and you hear "The last 10 seconds of chapter 4". In something without
chapters you hear "The last 10 seconds of the track". It never goes back into
the chapter before, and playback carries on afterwards, so the next chapter
follows as it would have. It plays from a pause too. Choose the length under
**Shift+R reviews the last** in Preferences, from 5 seconds to a minute.

**Jump By.** Alt+Shift+J asks how far to jump. Type + or forward to go ahead,
or - or back to go back, and then a time: `+5:00`, `-30`, `back 2:30`,
`forward 1:00:00`. You hear the jump and where you landed. **Alt+J** makes the
same jump again, so you can move through a book five minutes at a time. A jump
stops at the start or the end. Alt+Left still goes back to where you were
before a jump.

**Go to the playing track.** In a long Playlist, Ctrl+Alt+Down moves to the
track that is playing and selects it, from anywhere in the window.
Ctrl+Alt+Left and Ctrl+Alt+Right stay the chapter keys.

**The stop marker.** In the Playlist, press Ctrl+V on any track other than the
one playing to put a stop marker after it: playback stops when that track
ends. You hear, for example, "Stop marker after track 5, Charlie". Ctrl+V on
the same row again clears it. On the playing track Ctrl+V is still Stop after
the current track. There is one marker at a time, and Alt+Shift+5 tells you
where it is.

**Continue after a stop.** When playback stops at the marker, or after the
current track, you hear that F12 continues. F12 plays the next track, and so
does X.

### Other keys

| Key | Action | Key | Action |
| --- | --- | --- | --- |
| Ctrl+B | Add bookmark | Ctrl+Shift+B | Add bookmark with a note |
| Ctrl+G | Go to Position (H:M:S) | Ctrl+O | Open file |
| Alt+Left | Back to where you were before a jump | Ctrl+M | Mute or unmute |
| F6 | Review the status bar | Ctrl+W | Minimize to tray |
| Ctrl+Alt+P | Go to the Deck | Ctrl+F1 | Winamp Keys: this whole list |
| Ctrl+P | Preferences, as Ctrl+, | Insert | Open Folder as Book |
| Ctrl+0 | Return to your default volume | Ctrl+Alt+Shift+Home | Set Default Volume: keep the volume you have |

### Every classic key, one by one

This is Winamp's own list of keys for its classic skin, window by window, and
what QUILL Player does with each. **Same** means the key does what it does in
Winamp. **Different** means the Player chose otherwise, and says why. **No
Player equivalent** means Winamp has a feature the Player does not.

On the **Audio** page (Alt+G), the equalizer keys work as in Winamp's
equalizer window: the top-row **1** to **0** raise bands 1 to 10 by one
decibel, **Q** to **P** lower them, and **S** goes to the equalizer preset.
You hear the band and its new level in words, for example "31 hertz band plus
2 decibels". **N** turns the equalizer off and keeps your bands, and N again
puts them back. **Backquote** (the key left of 1) raises Volume boost a step,
Winamp's preamp, and **Shift+Backquote** lowers it. From anywhere in the
window, **Ctrl+Shift+E** says the preset, every band, the balance and mono,
and then every sound effect that is on, in the order they are applied.

**Shift+V fades out**, then stops, as in Winamp: over 2 seconds unless you
choose otherwise under **Fade out when stopping with Shift+V** in
Preferences (half a second to 5). You hear "Stopped" once, when it has
stopped, and the volume comes back afterwards, so the next play starts at your
level. Any other play, pause, stop, seek or volume key during the fade ends it
at once. Check **Plain V fades out too** in Preferences and V fades as well.

**Winamp's way, where the Player differs.** The last column says which keys
can be switched. Open **File > Preferences...** (Ctrl+, or Ctrl+P), choose
the **Keyboard** category and find the **Winamp Keys** box: each of those keys has a choice between QUILL
Player's way and Winamp's, and **Use Winamp's keys wherever they differ**
sets every one at once (clear it to put them all back). When a switch takes a
key from a Player command, the command moves rather than disappearing:
**Undo** goes to **Alt+Backspace** and **Add Bookmark** to **Ctrl+Alt+B**, and
their menu rows show the new key. The other switches change one place only:
Ctrl+O opens a playlist in the Playlist, Ctrl+S goes to the equalizer preset
on the Audio page, and Ctrl+A is Always on Top outside the Playlist. X and
Up and Down need no switch: they are Winamp's everywhere.

On the Deck and the position slider, **Home** and **End** are the start and
the end of the track; on the Volume slider they are 0 and 100 percent. In the Playlist they are its first and last rows, as in
Winamp.

| Window | Key | Winamp | QUILL Player | Match | Why | Winamp's way |
| --- | --- | --- | --- | --- | --- | --- |
| Main window | Z | Previous track | Previous track | Same |  |  |
| Main window | X | Play, restart, or unpause | Play or unpause; while playing, restart the track | Same | Since 1.0.0 X starts whatever is playing again from the top, books included, as Winamp does. |  |
| Main window | C | Pause or unpause | Pause or unpause | Same |  |  |
| Main window | V | Stop | Stop | Same |  |  |
| Main window | Shift+V | Stop with fade-out | Fade out, then stop | Same | Over 2 seconds unless Preferences says otherwise (half a second to 5), and the volume comes back afterwards, so the next play starts at your level. Any other play, pause, stop, seek or volume key ends the fade at once. Preferences can make plain V fade too. |  |
| Main window | Ctrl+V | Stop after the current track | Stop after the current track | Same |  |  |
| Main window | B | Next track | Next track | Same |  |  |
| Main window | Left | Back 5 seconds | Back 5 seconds | Same |  |  |
| Main window | Right | Forward 5 seconds | Forward 5 seconds | Same |  |  |
| Main window | Up | Volume up | Volume up, wherever the focused control does not use Up itself | Same | Up is the volume on the Deck, on the buttons and on the check boxes. In a list, a tree, a slider or text Up stays that control's own; Ctrl+Up is the volume everywhere. |  |
| Main window | Down | Volume down | Volume down, wherever the focused control does not use Down itself | Same | As Up: Ctrl+Down is the volume everywhere. |  |
| Main window | R | Repeat | Repeat | Same |  |  |
| Main window | S | Shuffle | Shuffle | Same |  |  |
| Main window | L | Open or play a file | Open a file | Same |  |  |
| Main window | Ctrl+L | Open or play a location | Open Location | Same |  |  |
| Main window | Shift+L | Open or play a directory | Open Folder as Book | Same |  |  |
| Main window | Insert | Open or play a directory | Open Folder as Book (in the Playlist, Add Folder) | Same |  |  |
| Main window | Alt+3 | File info | File Info | Same |  |  |
| Main window | J | Jump to file | Jump to File | Same |  |  |
| Main window | Ctrl+J | Jump to time | Go to Position | Same | Go to Position is the Player's jump to time; Ctrl+G opens it too. |  |
| Main window | Ctrl+T | Elapsed or remaining time | Elapsed or remaining time | Same, and a second key | T does it too (the family's key for it, as in Quill Radio). |  |
| Main window | Ctrl+Z | Start of the playlist | Undo (in the Playlist) | Different | Ctrl+Z is Microsoft's Undo (rule 1), and the Playlist's edits undo. Home in the Playlist goes to its first row. | Can be switched in Preferences > Winamp Keys |
| Main window | Ctrl+B | End of the playlist | Add Bookmark | Different | Add Bookmark is what a listener in a book does most (rule 3). End in the Playlist goes to its last row. | Can be switched in Preferences > Winamp Keys |
| Main window | Numpad 0 | Open or play a file | Open a file | Same |  |  |
| Main window | Ctrl+Numpad 0 | Open or play a location | Open Location | Same |  |  |
| Main window | Numpad 1 | Back 10 tracks | Back 10 tracks | Same |  |  |
| Main window | Numpad 2 | Volume down | Volume down | Same |  |  |
| Main window | Numpad 3 | Forward 10 tracks | Forward 10 tracks | Same |  |  |
| Main window | Numpad 4 | Previous track | Previous track | Same |  |  |
| Main window | Numpad 5 | Play, restart, or unpause | Play (as X) | Same |  |  |
| Main window | Numpad 6 | Next track | Next track | Same |  |  |
| Main window | Numpad 7 | Back 5 seconds | Back 5 seconds | Same |  |  |
| Main window | Numpad 8 | Volume up | Volume up | Same |  |  |
| Main window | Numpad 9 | Forward 5 seconds | Forward 5 seconds | Same |  |  |
| Main window | Numpad decimal | Jump to file | Jump to File | Same |  |  |
| Playlist editor | R | Repeat | Repeat | Same |  |  |
| Playlist editor | S | Shuffle | Shuffle | Same |  |  |
| Playlist editor | L | Add a file | Add Files | Same |  |  |
| Playlist editor | Numpad 0 | Add a file | Add Files | Same |  |  |
| Playlist editor | Ctrl+L | Add a location | Open Location (it plays; it is not added) | Different | The Playlist holds files and folders only, so a location is opened and played instead of being added. | Cannot be switched: the Playlist holds files and folders, so there is no location row to add. |
| Playlist editor | Shift+L | Add a directory | Add Folder | Same |  |  |
| Playlist editor | Insert | Add a directory | Add Folder | Same |  |  |
| Playlist editor | Ctrl+N | New (clear) playlist | Clear Playlist | Same, and a second key | Ctrl+Shift+Delete does it too, and Ctrl+Z brings the list back. |  |
| Playlist editor | Ctrl+O | Open (load) a playlist | Open File | Different | Ctrl+O is Microsoft's Open (rule 1) in every window of the Player; Open Playlist is Ctrl+Alt+O. | Can be switched in Preferences > Winamp Keys |
| Playlist editor | Ctrl+S | Save the playlist | Save Playlist | Same |  |  |
| Playlist editor | Alt+3 | Track info | File Info | Same |  |  |
| Playlist editor | Ctrl+E | Edit the selected file's name | Nothing | No Player equivalent | The Player never renames your files. Item Display Name (Ctrl+Shift+F2) changes only what the Playlist calls a row. |  |
| Playlist editor | Ctrl+A | Select all | Select all | Same |  |  |
| Playlist editor | Ctrl+I | Invert the selection | Invert the selection | Same |  |  |
| Playlist editor | Delete | Remove the selected tracks | Remove from Playlist | Same |  |  |
| Playlist editor | Ctrl+Delete | Crop (remove others) | Nothing | No Player equivalent | Classic has it. |  |
| Playlist editor | Ctrl+Shift+Delete | Clear the playlist | Clear Playlist | Same |  |  |
| Playlist editor | Alt+Delete | Remove missing files | Nothing | No Player equivalent | Classic has it. |  |
| Playlist editor | Alt+Up | Move the selection up | Move Up | Same |  |  |
| Playlist editor | Alt+Down | Move the selection down | Move Down | Same |  |  |
| Playlist editor | Up and Down | Move the cursor | Move between rows | Same |  |  |
| Playlist editor | Page Up and Page Down | Move the cursor a page | Move a page of rows | Same |  |  |
| Playlist editor | Home | First track | First row | Same |  |  |
| Playlist editor | End | Last track | Last row | Same |  |  |
| Playlist editor | Enter | Play the selected track | Play the selected track | Same |  |  |
| Playlist editor | Ctrl+Shift+1 | Sort by title | Sort by title | Same |  |  |
| Playlist editor | Ctrl+Shift+2 | Sort by file name | Sort by file name | Same |  |  |
| Playlist editor | Ctrl+Shift+3 | Sort by path and file name | Sort by folder and file name | Same |  |  |
| Playlist editor | Ctrl+R | Reverse the playlist | Nothing | No Player equivalent | Classic has it. |  |
| Playlist editor | Ctrl+Shift+R | Randomize the playlist | Randomise Order | Same |  |  |
| Playlist editor | Ctrl+F4 | Close (hide) the playlist editor | Hide the Playlist, from inside it | Same | Alt+E does it too. |  |
| Equalizer | 1 to 0 | Raise bands 1 to 10 | On the Audio page: raise bands 1 to 10 by 1 dB | Same |  |  |
| Equalizer | Q to P | Lower bands 1 to 10 | On the Audio page: lower bands 1 to 10 by 1 dB | Same |  |  |
| Equalizer | ` (backquote) | Raise the preamp | On the Audio page: Volume boost up a step (Shift+backquote, down) | Same | The Player's preamp is Volume boost. |  |
| Equalizer | Tab | Lower the preamp | Move to the next control | Different | Tab moves focus in every Windows window (rule 1). | Cannot be switched: Tab must move focus for anyone on the keyboard. |
| Equalizer | N | Turn the equalizer on or off | On the Audio page: the equalizer off, keeping the bands; N again puts them back | Same |  |  |
| Equalizer | A | Equalizer auto-load | Nothing | No Player equivalent | Classic has it. |  |
| Equalizer | S | Open the presets menu | Go to the equalizer preset | Same |  |  |
| Equalizer | Ctrl+S | Load a preset | Save Playlist | Different | Ctrl+S is Microsoft's Save (rule 1). | Can be switched in Preferences > Winamp Keys |
| Equalizer | Ctrl+F4 | Close (hide) the equalizer | Hide the tabs, from inside them | Same |  |  |
| Any window | F1 | Help and the About box | Help for the control you are on | Different | F1 answers with the focused control's own help in every family app (rule 1, and the family's F1 gate). | Cannot be switched: F1 is the family's help key in every app. |
| Any window | Ctrl+F1 | About box | Winamp Keys | Different | Winamp's About box is where its shortcut list lived; Ctrl+F1 opens that list directly. About QUILL Player is Ctrl+Alt+A. | Cannot be switched: the shortcut list is what this key is for here; About keeps Ctrl+Alt+A. |
| Any window | Ctrl+A | Always on top | Select all (in the Playlist) | Different | Ctrl+A is Microsoft's Select All (rule 1). Always on Top is Ctrl+Shift+T. | Can be switched in Preferences > Winamp Keys |
| Any window | Ctrl+Alt+A | Always on top for the playlist editor | About QUILL Player | Different | One window, so one Always on Top (Ctrl+Shift+T). | Cannot be switched: the Player has one window, so one Always on Top. |
| Any window | Ctrl+W | Windowshade mode | Minimize to Tray | Different | Ctrl+W closes a window in Microsoft's apps (rule 1); here it tucks the Player into the tray and keeps playing. Compact Mode (Ctrl+Alt+K) is the nearest to windowshade. | Cannot be switched: windowshade has nothing to show a screen reader, and Ctrl+W hides a window in every Microsoft app. |
| Any window | Ctrl+D | Double size | Nothing | No Player equivalent | Windows' own scaling and the screen magnifier do this. |  |
| Any window | Ctrl+E | Easy move | Nothing | No Player equivalent |  |  |
| Any window | Alt+W | Show or hide the main window | Nothing | No Player equivalent | The Player is one window and never hides it from itself; Ctrl+Alt+P (and Alt+W in Classic) goes to the Deck; the tray icon brings the window back. |  |
| Any window | Alt+E | Show or hide the playlist editor | Show or hide the Playlist | Same |  |  |
| Any window | Alt+G | Show or hide the equalizer | Equalizer and Effects | Same |  |  |
| Any window | Alt+L | Media library | Book Library | Same |  |  |
| Any window | Alt+V | Video window | View menu | Different | The Player plays sound only; Alt+V is the View menu. | Cannot be switched: a menu bar letter. |
| Any window | Alt+T | Minibrowser (Winamp 2) | Nothing | No Player equivalent |  |  |
| Any window | Ctrl+Tab | Cycle through Winamp's windows | Move between the tabs | Same |  |  |
| Any window | Alt+S | Skin selection | Sound menu | Different | The Player has no skins; Alt+S is the Sound menu. | Cannot be switched: a menu bar letter. |
| Any window | Ctrl+P | Preferences | Preferences | Same, and a second key | Ctrl+, is Preferences in every family app and does it too (rule 5). |  |
| Any window | Alt+F | Main menu | File menu | Same |  |  |
| Any window | Alt+M | Minimize | Add Bookmark, on the Bookmarks page | Different | Taken by a control on the Bookmarks page (GATE-14); Ctrl+W tucks the Player away. | Cannot be switched: a control's access key on the Bookmarks page. |
| Any window | Ctrl+H | Recently played | Play History | Same |  |  |
| Any window | Ctrl+Alt+N | New Winamp window | Edit Bookmark Note | Different | The Player is one window; a second launch hands its file to the first. | Cannot be switched: the Player is one window. |
| Any window | Ctrl+O, Alt+K, Ctrl+K, Ctrl+Shift+K | Visualization | Not visualization | No Player equivalent | The Player has no visualizations; Ctrl+O is Open File and Ctrl+Shift+K the output device. |  |
| Global hotkeys | Ctrl+Alt+Insert, Home, End, Page Up, Page Down, arrows; Ctrl+Alt+J, Ctrl+Alt+L | Play, pause, stop, track, volume and seek from any program | The keyboard's media keys, from any program | Different | Winamp ships these off. The Player takes the media keys instead, and keeps Ctrl+Alt+Left and Right for chapters and Ctrl+Alt+L for Lyrics in its own window. | Cannot be switched: a key held machine-wide is taken from every other program. |

Every key says what it did, and positions are spoken as words ("1 minute 40
seconds of 58 minutes"), never as a clock face — read aloud, `1:40` is a time of
day, not a duration.

**Ctrl+J opens the Go to Position dialog** you already have on Ctrl+G, rather
than a second, lesser prompt. It is the accessible one: labelled Hours,
Minutes and Seconds spin controls, plus a timecode field for `1:23:45`.

**File Info** (Alt+3) shows what is playing as text you can read line by line
and copy: the title, the place and length, the file's name, folder, kind and
size, its bit rate, sample rate and channels (for example "Bit rate: 128
kilobits per second", "Channels: Mono"), its title, artist and album tags, its
chapters, and which effects are on, the balance and mono among them.

### Alt letters in the window

Every button and labelled control in the window has its own Alt letter, and
none of them is a letter the menu bar or a Winamp key uses. That matters
because Windows sends Alt plus a letter to a button before a menu when both
claim it.

| Alt+ | Opens or presses | Alt+ | Opens or presses |
| --- | --- | --- | --- |
| F | File menu | A | Play or Pause button |
| V | View menu | T | Stop |
| P | Play menu | C | Previous chapter |
| B | Bookmarks menu | X | Next chapter |
| Y | Playlist menu | R | Rewind |
| S | Sound menu | O | Forward |
| I | AI menu | U | Mute or Unmute |
| H | Help menu | D | Speed |
| W | Window menu | | |
| E | Go to the Playlist | G | Equalizer and effects |
| L | Book Library | 3 | File Info |
| M | Add Bookmark (Bookmarks page) | K | Remove Bookmark (Bookmarks page) |
| Q | Equalizer preset (Audio page) | Z | Normalize loudness (Audio page) |

Volume boost and Skip silence, on the Audio page, have no Alt letter: every
letter in their names is taken, and neither have Balance, Mono and Stereo width. Tab to them, or press Alt+G and then Tab. The Effects and Advanced
pages have no Alt letters at all, for the same reason: Ctrl+Tab to the page,
then Tab through it. Where am I? has no Alt letter
either; on the Deck, Enter does the same. The Bookmarks and Audio letters work
while that page is the one showing (Ctrl+Tab moves between pages).

### Arrows in the Chapters tree, sliders and page tabs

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

The **position** slider is a timeline, so whichever you choose, Home goes to
the beginning of the item and End to its end. The **Volume** slider works the
same way: whichever you choose, Home is 0 and End is 100 percent. The other
four keys follow your choice; the equalizer bands follow it entirely.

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
in whole numbers up to it. **Speed Steps...**, beside
it, sets how far the speed keys move (Section 4, "Speed"); it is one choice
for every Quill app.

---

## 5. Chapters

### Play Checked Chapters

Hear only the chapters you choose, then pause. You need a book that is one file
on this computer, with chapters, and Plugins turned off (Ctrl+Alt+Shift+U).

1. Press **Ctrl+Alt+Shift+F5**, or choose **Play > Play Checked Chapters...**.
2. Nothing is checked to start with. Press Space on each chapter you want.
   **Checked chapter count** reads how many are checked. To leave out only a few,
   press **Check All** (Alt+A), then Space on those. **Clear All** (Alt+L) and
   **Invert Checks** (Alt+I) help too.
3. Choose how to begin:
   - **Finish Current Chapter** (Alt+F) lets this chapter end, then plays the
     checked ones after it. Checked chapters before it are skipped.
   - **Start Checked Chapters Now** (Alt+S) goes straight to the first checked
     chapter.

If you start with nothing checked, Player says "No chapters checked. Press Space
on each one you want to play." and goes back to the list.

After the last one you hear "Checked chapters finished." and Player pauses. Press
X to go on from there.

To stop early, open the window again and choose **End Checked Playback** (Alt+E).
Jumping to another place, stopping, or opening another file ends it too. Nothing
is crossfaded while it runs, and your audio file is never changed.

### The Chapters tree and the chapter keys

Chapters come from M4B chapter atoms, MP3 chapter tags, Podcasting 2.0 lists, and
**DAISY** navigation. They appear as a **tree**, so a multi-level table of contents
(common in DAISY) keeps its hierarchy - parts with their chapters nested beneath -
while a flat book shows a single level.

- Move by chapter with **Ctrl+Alt+Left** and **Ctrl+Alt+Right** (**Play >
  Previous Chapter** and **Play > Next Chapter**), or the Previous chapter and
  Next chapter buttons; in a book that is one file with chapter marks, **Z**
  and **B** step by chapter too. Entering a new chapter is announced with its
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
- **Continuous play** - when one track (a LibriVox section, or a file of a
  multi-file book) finishes, the player automatically rolls into the next.

**DAISY talking books** add navigation by heading - open one via **File > Open DAISY
Book...** (single- and multi-file books). The Player plays a DAISY book's audio;
it does not show the book's text alongside it.

---

## 6. Go to Position (H:M:S)

Press **Ctrl+G** to jump to an exact time.

- The window first says how long the file is and where you are now, for
  example "Length 1 hour 2 minutes. You are at 12 minutes 5 seconds."
- Enter **Hours**, **Minutes**, and **Seconds** in three labeled fields - each is
  a spin control you can adjust with the arrow keys, and each announces its value.
- Or type a **timecode** into the single field: `1:23:45`, `83:45` (minutes and
  seconds), `5025` (whole seconds), or `1h23m45s` all work.
- Or type an **amount** to move by, from where you are: `+5:00` goes five
  minutes ahead, `-30` goes back thirty seconds, and `back 2:30` and
  `forward 1:00` work too. Alt+Shift+J does the same from anywhere (Section 4).
- Press **Enter** to jump. The player announces where you landed
  ("Jumped to 1 hour 23 minutes 45 seconds").
- If you ask for a time past the end, it says so and moves you to the end instead
  ("Beyond the end - moved to 11:14:00").

**Going back.** Press **Alt+Left** (Play > Back to Where I Was) to return to
where you were before the jump. It says the time it went back to, for example
"Back to 12 minutes 30 seconds." Press it again to return to where you jumped
to, so you can check something and come straight back. Choosing a chapter in
the Chapters tree keeps the same place, even when that chapter is in another
file of the book. Alt+Left is the key QUILL and QUILL Lite use to go back after
a jump. Opening another book forgets the place.

---

## 6a. Picking up where you left off

Open a book you have listened to before and QUILL Player takes you back
to where you stopped, announcing it as a "welcome back" rather than silently
jumping. Your position is saved every fifteen seconds while you listen, and
again when you close the player, so an unexpected shutdown costs you seconds
rather than the session.

Your place is tied to the **audio itself**, not to where the file happens to
sit. Move the book to another drive, rename it, or reorganise your whole
library, and your position follows it. That also means the same recording on
two different computers is recognised as the same book. Two *different* recordings of the same
title stay separate, which is what you want: your place in one narrator's
reading says nothing about another's.

A position right at the start is not remembered. "Three seconds in" is the
beginning, and being asked whether to resume there is a question with no useful
answer. A position in the last twenty seconds is not remembered either: you
finished the book, so the next time it starts at the beginning, not on the
closing credits.

A book made of several files, such as a folder of tracks or a DAISY book,
keeps a place in each file, so going back to a part you were in picks up where
you were in that part. A DAISY book picks up where you left off too; one
made of several files opens in its first file, at your place in that file.

### Continue the last listening session

Player also remembers what was open: the track, your place in it, and the whole
Playlist in order. Next time you start it, they come back, paused. Press X to
carry on.

To change that, open Preferences (Ctrl+,), choose **Startup**, and set **When
Player starts**:

- **Restore last session (paused)** is the setting you start with.
- **Restore and resume playback** starts playing by itself.
- **Start fresh** opens an empty window.

Two commands on the File menu:

- **File > Continue Listening** (Ctrl+Shift+L) plays what is open, or brings back
  the last session and plays it.
- **File > Forget Last Session** (Ctrl+Alt+Shift+L) throws the session away. Your
  place in each file and your bookmarks stay, and nothing stops playing.

The session is saved every fifteen seconds, when the track changes and when you
exit. Opening a file yourself always comes first.

Some things do not come back: web addresses, files on a network, and anything
while Player is in Safe Mode. Playing a list with a web stream in it clears the
saved session. If a file has gone, or the last track has changed, you hear "Last
listening session unavailable. Open its file or playlist again, or forget it."

## 7. Bookmarks

Bookmarks mark a moment you want to return to, with an optional label and note.

- **Add a bookmark** at the current spot - **Ctrl+B** (or the Add Bookmark
  button). The player confirms the time it saved.
- **Add a bookmark with a note** - **Ctrl+Shift+B**. Type a note; it shows in the
  Bookmarks list next to the time.
- **Edit a bookmark's note** - select it and choose **Bookmarks > Edit Bookmark
  Note...** (Ctrl+Alt+N).
- **Move from bookmark to bookmark** - **F2** (**Bookmarks > Next Bookmark**)
  and **Shift+F2** (**Bookmarks > Previous Bookmark**), from anywhere in the
  window, the same keys as in QUILL. Each says the note, its place and its time
  once: "The storm starts, bookmark 1 of 4, 12 minutes 5 seconds." Past the last
  one you hear "This is the last bookmark."
- **Jump to a bookmark** - press **Ctrl+Alt+M** (**Bookmarks > Go to Bookmarks
  List**) to land in the Bookmarks list, arrow to one, press **Enter**. The note
  is said with the time. If the tabs are hidden, Ctrl+Alt+M shows them first.
  **Ctrl+Alt+P** (**View > Go to the Deck**) takes you back.
- **Remove** - select it and press the **Remove Bookmark** button below the list.
  Your cursor moves to the next bookmark. Adding or editing a bookmark leaves
  your cursor where it was.
- **Send a bookmark into your document** - **Ctrl+Shift+C** copies a paste-ready line
  (`[1:23:45] your note - Title`) to the clipboard; paste it into your QUILL document
  or a Sticky Note.
- **Export bookmarks** - **File > Bookmarks & Sync > Export Bookmarks...**
  (Ctrl+Alt+E) writes the book's bookmarks to a Markdown file.
- **Import bookmarks** - **File > Bookmarks & Sync > Import Bookmarks from a
  File...** (Ctrl+Alt+Shift+I) adds the bookmarks in such a file to what is open,
  so someone can share their marks with you. It also reads lines copied with
  Ctrl+Shift+C. A bookmark already at the same time is left as it is, and you
  hear how many were added.
- **Remove all bookmarks** - **Bookmarks > Remove All Bookmarks for This
  Item...** (Alt+Shift+Delete) asks first, with No as the default, and then
  says how many it removed. Other items' bookmarks are untouched.
- **Sync across devices** - **File > Bookmarks & Sync > Export Sync
  Bundle...** (Ctrl+Alt+S) and **File > Bookmarks & Sync > Import Sync
  Bundle...** (Ctrl+Alt+I) move your bookmarks between computers as a file
  you carry yourself (merged on import, never overwriting). A book played from
  your Audiobookshelf server keeps its place in step on its own (Section 3b).

Both exports say the file and the folder it went to, once the file is written:
"Exported 4 bookmarks to marks.md in Documents." If you missed it, **Help >
Repeat Last Result** (F9) says it again, and **Help > Activity...** (Shift+F9)
keeps it with **Open Folder**.

Bookmarks are saved per book and survive between sessions.

### Hearing your notes as you reach them

A note you left at 14:32 is read to you when playback gets there, so a note is
something you can make *while listening* and be reminded of while listening --
rather than something you have to stop and open a list to find.

- It is **on by default**, under **Bookmarks > Read My Notes Aloud as I Reach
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

- **Volume** - **Ctrl+Up** and **Ctrl+Down** from anywhere in the window, or Up
  and Down on the Volume slider. On the Volume slider **Home** is 0 and **End**
  is 100 percent, whichever way you set **Slider Keys...**, just as on the
  Position slider Home is the start and End the end; your screen reader says
  the new level and nothing else. On the Deck, Home and End stay the start and
  the end of the track. The **Mute** button mutes, and unmuting restores your
  level. Volume is remembered per book.
- **Volume presets** - **Alt+Shift+7**, **8** and **9** set the volume to 33,
  66 and 100 percent at once, from anywhere in the window (and in Quill Radio
  and QUILL Cast). **Sound > Volume Presets** has them as menu rows.
- **Your default volume** - set the volume where you like it and press
  **Ctrl+Alt+Shift+Home** (**Sound > Set Default Volume**); you hear "Default
  volume set to 60 percent." From then on **Ctrl+0** (**Sound > Return to
  Default Volume**) puts the volume back there from anywhere in the window,
  and you hear "Volume 60 percent, your default." Until you set one, Ctrl+0
  goes to the starting volume, 100 percent, and says that no default is set
  yet. Your default is kept for next time. In Preferences, **Default volume**
  chooses it without the keys, and **Start at my default volume** (off to
  start with) opens the Player at it rather than at 100 percent.
- **Balance** - **Sound > Balance**: **Balance Left** (Ctrl+Alt+Shift+Left)
  and **Balance Right** (Ctrl+Alt+Shift+Right) move it 10 percent at a time,
  and **Centre** (Ctrl+Alt+Shift+Down) puts it back. **One Percent Left**
  (Ctrl+Alt+Shift+PgUp) and **One Percent Right** (Ctrl+Alt+Shift+PgDn) move
  it 1 percent. You hear where it is, for example "Balance 20 percent left".
  The far side is turned down; the near side is never made louder. The Audio
  page has a **Balance** slider that reads the same words: the arrows move it
  1 percent, Page Up and Page Down 10, Home is full left and End full right.
  On a mono recording you are told that balance moves it only with Mono on.
- **Mono** - **Sound > Balance > Mono On or Off** (Ctrl+Alt+Shift+M), or the
  **Mono** check box on the Audio page, puts both channels in each ear, so
  nothing is lost when you listen with one earbud or one ear. If the recording
  is mono already you hear that, because it will sound the same. Balance and
  mono are kept for next time.
- **Speed** - the Speed choice in the player controls, from 0.25× to 5× (or
  your Fastest Speed), pitch-preserving, and the speed keys in Section 4.
- **Volume boost / normalization** lifts quiet recordings (Audio page).
- **Equalizer** - a 10-band graphic EQ. Each band is a slider your screen
  reader names by its frequency ("31 hertz band", "1 kilohertz band"), and
  its value **is** the gain in decibels, so you hear a real number. Moving a
  band is otherwise silent: your screen reader says the new value, and the
  player says nothing over it.
- **Equalizer presets**, in this order:
  - **Flat** changes nothing.
  - **Bass**: Bass, subtle; Bass boost; Bass, deep; Sub-bass; Bass cut.
  - **Mids and voice**: More mids; Vocal presence; Voice.
  - **Treble**: Treble, subtle; Treble boost; De-ess, softer S sounds; Smooth
    highs.
  - **Speech**: Spoken word; Audiobook; Podcast; Voice clarity; Dialogue
    boost; Loudness at low volume.
  - **Hearing**: Hearing, high-frequency lift; Hearing, strong high-frequency
    lift. These raise the high frequencies, where speech sounds such as S, F
    and T live and where hearing often fades first.
  - **Where you listen**: Small speakers; Laptop speakers; Earbuds;
    Headphones; Car; Large room.
  - **Music**: Acoustic; Classical; Country; Electronic; Hip-hop; Jazz; Live;
    Metal; Orchestral; R and B; Rock.
  - **Late night** keeps the sound gentle for listening quietly.

  Choosing a preset sets the sliders; move any of them afterwards to make it
  your own.
- **Skip silence** shortens long gaps.
- **The equalizer from the keyboard** - on the Audio page the top-row numbers
  raise the bands and Q to P lower them, N turns the equalizer off and on, and
  Backquote and Shift+Backquote move Volume boost (Section 4). Each band says
  its new level in words, such as "1 kilohertz band minus 2 decibels".
  **Sound > Say Equalizer and Effects** (Ctrl+Shift+E) reads the preset, every
  band and every sound effect that is on, from anywhere.
- **Stereo width** - a slider on the Audio page, just after Mono, from mono
  through "as recorded" to twice as wide. It reads as words. Mono, above it,
  wins whatever the slider says.

Find these on the **Audio** page of the notebook: **Alt+G** goes there, and
**Escape** (or Alt+G again) comes back to the Deck.

### Sound effects

The **Effects** page, after the Audio page (Ctrl+Tab from the Audio page),
holds every sound effect. Each one is a named control with its steps in words:
Off, Light, Strong, and for the Compressor also Medium. Moving one says nothing
of its own; your screen reader reads the new choice. Press F1 on any of them
to hear what it does. Everything you choose is kept for next time.

**Level and loudness**

- **Even loudness between tracks** - Off; **ReplayGain, track**, which uses
  the loudness tag each track carries; **ReplayGain, album**, which keeps an
  album's own louder and softer songs as they were mastered; and **Measure
  each track**, which listens and brings every track to the same level. A
  track with no ReplayGain tags is measured instead.
- **Compressor** - Off, Light, Medium or Strong. It brings loud and quiet
  passages closer together, so a reader who drops their voice stays audible.
- **Night mode** - strong compression with a limiter after it, for listening
  softly without missing words or being startled. **Shift+N** turns it on or
  off from anywhere in the window and says "Night mode on" or "Night mode
  off". While it is on it takes the Compressor's place.
- **The limiter turns itself on** whenever Volume boost, an equalizer band,
  the Bass enhancer or Voice clarity raises the sound by 3 decibels or more,
  so a boost never crackles. You do not need to set it.

**Speech clarity**

- **Voice clarity** - one switch: it cuts the rumble under a voice, lifts the
  range where consonants are, and evens the voice out gently. It is separate
  from the equalizer's Dialogue boost preset, and you can use both.
- **Hiss and noise reduction** - Off, Light or Strong, for tape hiss or a fan
  under the voice. Strong takes away more and can make a voice sound watery.
- **De-esser** - Off, Light or Strong: softer S and SH sounds.
- **Low-cut, for hum and rumble** - Off, Light or Strong: takes away mains
  hum, traffic rumble and microphone bumps.

**Headphones and stereo**

- **Crossfeed for headphones** - Off, Light or Strong: lets a little of each
  side reach the other ear, as speakers in a room do, so an old recording
  with an instrument hard in one ear is easier to listen to.
- **Stereo width** - on the Audio page, beside Mono (above).
- **Swap left and right** - for headphones worn the wrong way round.
- **Vocal reduction, for singing along** - turns down the middle of the
  stereo picture, where most studio songs put the singer. It works on many
  studio songs but not all: a live recording, a mono one, or a singer mixed
  off to one side keeps the voice, and the bass and drums in the middle get
  quieter too.

**Pitch and tone**

- **Pitch** - a slider from 6 semitones down to 6 up, and the speed you chose
  is kept. It reads as words, such as "up 2 semitones" or "normal". Home is 6
  down and End 6 up.
- **Bass enhancer** - Off, Light or Strong: a fuller low end for small
  speakers and earbuds, separate from the equalizer's bass bands.

**Comparing, remembering and presets**

- **Effects off, to compare** - **Alt+Shift+0** sets every effect, the
  equalizer and Volume boost aside so you hear the recording as it is, and
  says "Effects off". Press it again for "Effects on". Nothing you chose is
  lost. Balance and Mono stay as they are, and Effects off is never kept for
  next time. The Effects page has the same switch as a check box.
- **Remember for this book, show or folder** - **Sound > Sound Effects >
  Remember Sound for This Item...** (Ctrl+Alt+Shift+E), or the **Remember for
  This Item...** button. Choose **Remember for this book**, **Remember for
  this show** (a podcast address) or **Remember for this folder** (every
  item in it). Next time it opens you hear "Your sound settings for this
  book loaded." (or show, or folder); an item with nothing remembered plays
  with your usual sound and says nothing. The same window can forget what is
  remembered.
- **Sound presets** - **Sound > Sound Effects > Sound Presets...**
  (Ctrl+Alt+Shift+P), or the **Sound Presets...** button. Save the whole
  sound setup (the equalizer, Volume boost and every effect) under a name
  you choose, then load or delete it later. Balance and Mono stay as you have
  them.
- **Back to the defaults** - **Sound > Sound Effects > Restore Sound
  Defaults** (Ctrl+Alt+Shift+0), or the **Restore Defaults** button on the
  Audio page, after Volume boost. Every equalizer band goes back to 0
  decibels and the preset to Flat; Volume boost, Normalize loudness, Skip
  silence, Stereo width and every effect on the Effects page go back to off
  or as recorded, Effects off included, and you hear "Sound settings
  restored to defaults." It asks nothing first, because nothing is lost:
  your volume, Balance and Mono stay as they are, and what you remembered
  for a book and your saved presets are not changed. If the sound playing
  was one remembered for this book, it says so, and that setting loads
  again the next time the book opens.
- **What is on** - **Ctrl+Shift+E** names every effect that is on, in the
  order they are applied.

**The Advanced page**, after Effects, shows the numbers behind each word and
the whole chain playing now, step by step. It is read-only text you can read
line by line and copy.

In **Preferences**, under **Speech and Feedback**, **What the keys say**, three new switches let you
silence "Night mode on or off", "Effects off or on" and "Your sound settings
for this book loaded" separately.

The same **Shift+N** and **Alt+Shift+0** work in Quill Radio's recordings
player and in QUILL Cast's Now Playing, where they turn on those apps' own
Night mode and set their Sound Enhancements aside.

The rich audio effects (EQ, boost, skip-silence and every sound effect) run on
the bundled **libmpv** engine.

**Between tracks.** Joining one track to the next with no gap at all happens
only while plugins are on (**Sound > Plugins > Use Plugins**,
Ctrl+Alt+Shift+U; Section 8a), because the plugin helper opens the next file
ahead of time. Without plugins, each track starts fresh when the one before
it ends, so you can hear a short pause between them. Crossfade works either
way: with **Crossfade between tracks** on, the two tracks blend (Section 14,
"Crossfading").

On the rare system where libmpv
can't load, the player tells you, naming each effect that is not heard, and
Shift+N and Alt+Shift+0 say that they need the libmpv playback engine - core
playback still works.

---

## 8a. Plugins

QUILL Player can play your audio through **VST3 plugins**: the same kind of
effect that music and podcast software uses, such as a reverb, a noise
reducer, a headphone crossfeed or a detailed equalizer. Plugins are **off**
until you turn them on, and while they are off Player plays exactly as it
always has.

Everything is on **Sound > Plugins**:

| Command | Key | What it does |
|---|---|---|
| Use Plugins | Ctrl+Alt+Shift+U | Turns plugins on or off. |
| Plugin Chain... | Ctrl+Alt+G | The plugins you play through, in order, and each one's settings. |
| Get Plugins... | Ctrl+Alt+Shift+G | Free plugins you can install. |

All of it is also on **Preferences > Plugins** (Ctrl+, then the Plugins page):
Use plugins, the chain and its buttons, a plugin's Settings, Get Plugins, Add a
Plugin I Downloaded and Add a Plugin Folder. There, changes are kept when you
press OK, and Cancel leaves everything as it was; on Sound > Plugins they take
effect at once. Installing a plugin is done when it is done either way, and a
plugin's own Settings have their own OK and Cancel. Find a setting finds them.

### Plugin support in the portable Player

The installed Player has everything plugins need. The portable zip does not,
to keep it small: the first time you turn plugins on there, Player offers the
**plugin support download**, naming its size and the site it comes from (QUILL's
own releases on github.com). It is checked against the expected file and kept
in your own folder. Until it is installed, Player says that plugins need the
plugin support download. If that download is not available for your copy,
Player says so, and plays on without plugins.

### Before you use a plugin

A plugin is a program written by someone else. **This plugin is native code
from its author; it runs with your permissions**: it can do anything a program
you install can do, including reading your files. The first time you turn
plugins on, Player says so and asks whether to go on.

Player runs your plugins in a separate helper. If a plugin crashes or stops
responding, Player goes on playing without it, from the same place, and tells
you which plugin stopped working. That keeps a faulty plugin from taking
Player down. It **cannot** stop a harmful plugin from doing harm, so only use
plugins from authors you trust.

Player also:

- loads plugins only from its own plugin folder, or from a folder you added in
  Plugin Chain;
- remembers each plugin you add, and asks again if its file changes, since an
  update can do that and so can something you did not install;
- turns plugins off in Safe Mode.

### Getting plugins

**Get Plugins** (Ctrl+Alt+Shift+G) lists free plugins, each with one sentence
on what it does. Arrow through the list; the Details box says who makes it,
its licence, and how it works with a screen reader.

- **Download and Install** is there for plugins whose licence lets anyone pass
  them on. Player asks first, naming the plugin, its size and the site it comes
  from, then downloads it from its author's own release, checks that the
  download is exactly the expected file, and installs it. Then it asks whether
  to add it to your chain; after you answer, you are back on the same plugin in
  the list. Its row now ends with "Installed.", the Details box says so, and
  Download and Install is dimmed for it. Download and Install is also dimmed
  for a plugin Player may not fetch for you.
- **Open Download Page** opens the author's page in your browser. For plugins
  Player may not fetch for you, download them there.
- **Add a Plugin I Downloaded** installs a plugin you downloaded yourself:
  choose its .vst3 file, or the zip it came in. Player keeps the 64-bit
  plugin and leaves out anything else in the zip.

Nothing is downloaded until you choose Download and Install and answer Yes.

### The plugin chain

**Plugin Chain** (Ctrl+Alt+G) shows the plugins you play through, top to
bottom in the order the sound goes through them.

- **Use plugins** turns them on or off, like Ctrl+Alt+Shift+U.
- **Add** chooses an installed plugin; **Remove** (or Delete) takes it out.
- **Move Up** and **Move Down** (or Alt+Up and Alt+Down) change the order.
- **Bypass** lets the sound pass a plugin without removing it; the list says
  "bypassed" beside it.
- **Settings** opens the plugin's own settings.
- **Add a Plugin Folder** lets Player load plugins from another folder, such
  as one where you already keep VST3 plugins.

A button with nothing to act on is dimmed, and your screen reader says it is
unavailable: Remove, Bypass and Settings when the chain is empty, Move Up on
the first plugin and Move Down on the last. If the button you are on dims
(Move Up taking a plugin to the top, say), the focus goes to the list, which
reads the plugin in its new place.

Your own equalizer and sound effects still work with plugins on. They come
first, then your plugins, then Player's safety limiter, which keeps a loud
plugin from hurting your ears.

### A plugin's settings

Most plugins draw their own window, which a screen reader often cannot read.
Player does not use that window. **Settings** builds an ordinary window from
the plugin's own list of settings: a slider for each level, a check box for
each switch, and a list for each choice, each named in the plugin's own words
and spoken with its own value and unit, such as "-6.0 dB".

- **Filter** narrows a long list to the settings whose names you type.
- **Show hidden settings** shows the ones a plugin names only with a number.
- Ctrl+Tab and Ctrl+Shift+Tab move from one setting to the next.
- **Presets** saves the plugin's settings under a name, loads them again, or
  deletes them.
- **OK** keeps your changes. **Cancel** or Escape puts back what was there.

You hear a change as you make it, because the plugin is playing.

### What works differently with plugins on

Plugins play files from your computer through the plugin helper. Nearly
everything else is as it is without them:

- **Any speed keeps your plugins.** The speed keys, Set Speed and the Speed
  choice work as usual, from a quarter speed up to your Fastest Speed. The
  pitch is kept, the track does not start again, and the position and the time
  left stay right. The Pitch effect still moves the pitch without changing the
  speed.
- **Tracks follow each other with no pause.** The next track starts the
  instant the last one ends, even when the two files are of different kinds.
- **Crossfade blends the two tracks**, as it does without plugins. With
  **Crossfade between tracks** on, the end of one track and the start of the
  next sound together for the Crossfade length you chose, and your plugins
  hear the blend. The title, the Playlist and Play History move to the new
  track as it starts.

One thing still goes back to normal playback, without your plugins, and
Player says so once when it happens:

- **Streams and podcast episodes played from the internet.** With crossfade
  on, such an item fades away and then the next rises, rather than the two
  blending.

**Changing the sound card keeps your plugins.** When you choose another Audio
Output Device, or Windows changes its default one, Player pauses; press X and
your plugins play on the new card from the place you were. A card that runs at a
different rate is opened at its own rate. If the new card cannot be opened,
Player plays on without plugins and says so once. **Where plugins are heard**, at the bottom of Plugin Chain and of
Preferences > Plugins, names the card plugins are playing on.

Player never loses your place: whenever it switches between the plugin helper
and normal playback, it carries on from where you were.

---

## 9. Sleep timer

Press **Alt+Shift+Z** from anywhere in the window, or open **Play > Sleep
Timer**, and choose when to stop:

- **15, 30, 45, 60 or 90 minutes**, or **Custom Minutes...**, any number from
  1 to 720.
- **End of this chapter**: when the chapter you are in ends. On something
  without chapters you are told so, and asked to choose End of this track
  instead, rather than it quietly meaning the track.
- **End of this track**: when the track that is playing ends, so the next one
  never starts.
- **Off**.

When the time comes, the sound **fades out** over the same time as Shift+V and
the player **pauses**, so your place is kept and saved, and you hear
"goodnight". The status bar's **Sleep** field shows the minutes left, or "End
of chapter" or "End of track", and **Alt+Shift+5** includes it in the play
order. The sleep timer resets when the player closes.

---

## 9a. Play History

**Play > Play History...** (**Ctrl+H**, Winamp's "Recently played" key) lists
what you have played, newest first, with when it started: the last fifty
items, each once. Press **Enter** on a row to play it again, from where you
left it. **Delete**, or the **Remove** button, takes a row off the list, and
**Clear History** empties it; neither touches the file. If a file has moved
since, you are told where it was. The history is kept for next time.

---

## 10. Announcements, earcons, and braille

- **Earcons** - short non-speech cues for what the player does. Turn them all
  off and on with **Alt+Shift+M** (**Sound > App Sounds**), and choose where
  they play in Preferences (see the next section).
- **Braille** - everything the player announces also goes to your braille
  display, through your screen reader.
- **What the keys say.** Preferences (Ctrl+,) has, in its **Speech and
  Feedback** category, a box called **What the keys say**, with one check box for each kind of answer a key gives: the
  track name when B, Z or the next track moves on, Playing, Paused, Stopped,
  where a seek lands, where Home, End and the digits land, the volume, and the
  speed. Every one starts on; clear any you would rather not hear. Your braille
  display follows the same choices. Messages that something went wrong are
  always spoken.

### How much it says: Verbosity

In Preferences, in **Speech and Feedback**, **Verbosity** has three choices.
It changes only what QUILL Player itself says after a key. It never repeats
what your screen reader already says.

- **Normal**, the choice it starts with, says what changed and where you are:
  "Bravo, track 2 of 3", or "12 minutes of 1 hour" after a seek.
- **Minimal** says only what changed: "Bravo", or "12 minutes".
- **Verbose** adds more that only the player knows: "Paused, 48 minutes
  left", "Bravo, track 2 of 3, MP3", the chapter after a seek, and, after a
  speed change, how long the rest of the item takes at that speed.

Messages that something went wrong, and anything you ask for (F6, Shift+F6,
Enter on the Deck, Alt+Shift+1, 2 and 3), are the same at every level. To stop
a kind of answer altogether, clear its box under **What the keys say**.

### The braille status line

If you read braille, QUILL Player can show its status on your display after
each playback key: the play state, the position and length, the speed, and
the track or chapter. For example, after you pause:
`Paused 0:12:00/1:02:00 1.5x Ch 3/14 The Return`. Whatever the key changed
comes first, so on a short display you see it without panning. Speech still
says only the short answer, "Paused", so you never hear the line read aloud.

- It is on to start with. In Preferences, in **Speech and Feedback**, the box
  **Braille status line** has **Show playback status on the braille display
  after each key**, and a check box for each part: **Play state**, **Position
  and length**, **Speed**, and **Track or chapter**. What a key changed is
  always shown, even when its box is clear. Volume, bookmarks and messages
  that something went wrong show their own words, as before.
- When a new chapter or track starts, or playback stops or pauses by itself
  (at the end of a book, say), the line comes up on its own,
  but only while QUILL Player is the active window, never while you have just
  pressed a key, and never more than once every couple of seconds. The clock
  moving on never brings it up.
- **View > Braille Status Line** (Ctrl+F6) shows the line whenever you want
  it, with every part you chose. It is not spoken; Shift+F6 reads the status
  bar aloud instead. With Narrator, or with no screen reader, Ctrl+F6 says
  "The braille status line needs NVDA or JAWS. Shift+F6 reads the status
  bar." When nothing is playing it says "Nothing is playing."
- The line is a message from your screen reader, not a part of the display
  QUILL Player owns. It stays until your screen reader's message time runs
  out, and then your display goes back to where you were. If NVDA's braille
  setting **Show messages** is set to Disabled, or JAWS's message time is 0,
  the line never appears.
- NVDA and JAWS show it. Narrator cannot write braille without speaking it
  too, so with Narrator your display shows the spoken words instead.

### Speech without a screen reader

QUILL Player can speak its own messages with the Windows voice, offline, so
it is usable without a screen reader running. In Preferences, in **Speech and
Feedback**, the box **Speech without a screen reader** has:

- **Speak with the Windows voice**:
  - **Only when no screen reader is running**, the choice it starts with.
    With NVDA, JAWS, Narrator or another screen reader running, your screen
    reader speaks the messages and the Windows voice stays silent. It never
    talks over your screen reader.
  - **Always, instead of the screen reader's voice**: the messages are spoken
    in the Windows voice even with a screen reader running, and your screen
    reader does not say them as well. The two voices can speak at the same
    time, and these messages are not in your screen reader's speech history.
    Any key you press in QUILL Player stops the Windows voice. Your braille
    display still shows the messages, except with Narrator.
  - **Never**: the Windows voice never speaks. With no screen reader running,
    the messages are only in the status bar. Under Never, **Windows voice**,
    **Speaking rate** and **Play a Sample** are unavailable.
- **Windows voice**: the voice to use, from the Windows voices installed for
  speech programs. Narrator's natural voices are not in this list.
- **Speaking rate**: from minus 6 to 10, where 0 is the voice's normal rate.
- **Play a Sample** says a sentence in the voice and rate you chose, so you
  can hear them before you press OK.

---

## 10a. Where the player's own sounds play

QUILL Player makes short sounds of its own, the earcons described above. You choose where they play, and you can turn them off.

- **Alt+Shift+M** turns QUILL Player's sounds off. Press it again and they come back, on the same sound card as before. You hear a short sound as they go off, and another where they now play when they come back on, and both are spoken too. **Sound > App Sounds** has a check mark that shows whether they are on.
- **App Sounds Play On...**, a button in the Preferences window, lets you pick where they play. Open **File > Preferences...** (Ctrl+,), choose the **Sound and Effects** category and Tab to the button, or type "sounds" in its Find a setting box. The choices are:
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
way you already know. Its fields: **Title** (what is playing), **State**,
**Position**, **Chapter**, **Sleep**, and **Backend**. This is where the words
are: the Deck itself holds no text.

- **F6** (**View > Review Status Field**) moves across the fields, starting
  with the title; each is announced with its label ("Chapter: 12 of 14, The
  Return").
- **Shift+F6** (**View > Read Status Bar**) speaks all fields at once.
- **Ctrl+F6** (**View > Braille Status Line**) shows a short form of the
  status on your braille display (see Section 10).

---

## 12. System tray and media keys

On Windows, the player lives in the **notification-area tray**:

- Its tooltip says what is playing, state first: "QUILL Player. Paused:
  Bravo, track 2 of 9". Your screen reader reads it as you arrow through the
  notification area.
- Double-click the tray icon to bring the window back. You can also choose a
  key that shows and hides the player from any program: **File > Show and Hide
  Key...** (Ctrl+Alt+Shift+H). There is no key until you choose one. Type the
  key you want, or leave the box empty for none. If another QuillVille app
  already uses it, the player tells you whose it is and lets you try another.
  If you used an earlier version, Ctrl+Alt+Shift+P did this; other QuillVille
  apps use that key, so it is off now, and the player tells you once after you
  update.
- Right-click it, or press the Applications key on it, for its menu. The
  first line says what is playing, such as "Paused: Bravo, track 2 of 9", or
  "Nothing is loaded"; it is a readout, so your screen reader says it is
  unavailable. Then come **Show QUILL Player**, the playback commands, and
  **Exit QUILL Player**:

  | Tray menu row | Its key in the window |
  | --- | --- |
  | Play or Pause | C |
  | Stop | V |
  | Next Track | B |
  | Previous Track | Z |
  | Faster | Ctrl+Shift+Up |
  | Slower | Ctrl+Shift+Down |
  | Mute or Unmute | Ctrl+M |

  Each row does what its key does and says what it did, a moment after the
  menu closes, so your screen reader has finished saying where focus went.
  The keys shown work in the QUILL Player window, not in the tray menu or in
  other programs; from other programs, use the media keys below. If a QUILL
  Player window such as Preferences is open, a row brings it forward instead.
- **File > Minimize to Tray** (Ctrl+W) tucks the window into the tray and
  playback carries on. What closing the window (Alt+F4) does is up to you:
  **When closing the window**, in Preferences > General, is Exit to start
  with, or Minimize to Tray, or Ask every time (see Section 14). Exiting saves
  your place. A deliberate **Exit** (Ctrl+Q) always quits.

Because the tray icon and its menu are historically hard for screen readers, the
tray is a convenience, never the only way: everything is in the window and its
menus.

**Media keys.** The keyboard's media keys control QUILL Player from any
program, and from the tray:

| Media key | What it does |
| --- | --- |
| Play/Pause | Pause, or play again (the same as C) |
| Stop | Stop (the same as V) |
| Next track | The next track, or the next chapter of a one-file book (B) |
| Previous track | The previous track, or chapter (Z) |

Each says what it did, as the letter does. If another program already holds a
media key, it stays with that program. To leave the media keys to other
programs, open **File > Preferences...** (Ctrl+,), choose the **Keyboard**
category and uncheck **Use the keyboard's media keys**.

**What Windows shows.** While something plays, Windows shows its title in
the panel that appears when you press a volume key, and on the lock screen;
your screen reader reads it when that panel opens. To keep the title off the
lock screen, uncheck **Show what is playing in Windows** in Preferences, in
the **General** category.

---

## 13. Mini-player and Magical Mode

- **Mini-player** - **View > Mini Player** opens a compact, always-on-top window
  (Play/Pause, Previous/Next chapter) so playback stays reachable while you work
  elsewhere. **View > Compact Mode** shrinks the main window to just the transport.
- **Summarize This Chapter (AI)** and **AI Recap of Where I Am** are in
  the **AI** menu. They use whichever AI you chose; see
  Section 13b.
- **Magical Mode** - **View > Magical Mode** gives a warm spoken
  **welcome-back recap** when you reopen a book ("Welcome back. The Return,
  resuming at 6 hours 42 minutes"). It lasts until the player closes.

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

### Post what's playing to Mastodon

Tell people on Mastodon what you are listening to, without leaving QUILL Player.

1. While something is open, press **Alt+Shift+X**, or choose **Play > Post What's
   Playing to Mastodon...**. The key is the same in QUILL Player, QUILL Cast
   and Quill Radio.
2. The Post to Mastodon window opens with the words already written and your
   cursor in them. It names the title, artist and album
   from the file's own tags, such as "Listening to Clair de Lune by Claude
   Debussy, from Suite bergamasque". A file with no title tag is named as the
   Deck names it. For a web stream it is the song and station, when the stream
   gives them. No address or folder is ever added.
3. Change anything you like. **F7** checks the spelling. You can also choose
   the account, who can see the post, and its language.
4. Press **Post**. Nothing is sent before that; **Escape** closes the window
   without posting.

The first time, the Mastodon Accounts window opens so you can sign in to your
server. Accounts are the ones QUILL uses, so one you added there is already
here. Read the words before you post: they come from the file, the podcast or
the station. Not available in Safe Mode.

---

## 13b. AI: summaries, recaps and Ask

The player can use an AI to tell you about the book you're listening to. It
uses the AI you pick for it, and nothing is sent until you ask. The audio
itself never leaves your computer.

### Picking an AI

Open **AI > Choose Your AI...** (**Ctrl+Shift+F8**). You can use QUILL's free
AI, your ChatGPT plan, GitHub Copilot or your own key. The player signs
in on its own, as QUILL Media Player (its name before 1.0, kept so you stay
signed in), so signing in here doesn't sign in any other QuillVille app. To hear which one is in use, press **Ctrl+F8**
(**AI > Which AI Am I Using**). The AI line in the main window says the same
thing; press Enter on it to open Choose Your AI.

The rest of the AI menu is its **Accounts and Usage** submenu: **Use My
ChatGPT Subscription...** (**Alt+F5**),
**Use My Own AI Key...** (**Alt+F2**), **AI Usage...** (**Ctrl+Alt+Shift+F2**)
and **Privacy Agreement...** (**Ctrl+Alt+Shift+K**).

### Summarize This Chapter and AI Recap of Where I Am

- **Summarize This Chapter (AI)** (**Ctrl+Alt+C**) gives you the chapter
  you're in, in a sentence or two.
- **AI Recap of Where I Am** (**Ctrl+Alt+R**) reminds you what was going on up
  to your place in the book, without giving away anything further on. It's
  handy after a few days away from a book.

Both are in the **AI** menu. The answer is read
aloud and also shown in a window you can read again and copy. Ask for the same
chapter again and you get the same answer straight away, without sending
anything.

The AI can only read text, so the player finds some first. For pure audio it
makes a short transcript of the passage, at most five minutes, right here on
your computer; that needs QUILL's offline speech engine installed. Only that
text goes to the AI.

Neither one works in Safe Mode.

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

This needs an AI that can run tasks, such as My ChatGPT plan or GitHub Copilot.
With any other AI the menu item says "(needs an AI that runs tasks)" and offers to
switch instead of sending anything. Nothing is sent but the book's title, the
chapter titles, your bookmark notes and times; never the audio.

---

## 14. Settings

**File > Preferences...** (Ctrl+, or Ctrl+P, as in Winamp) gathers the
player's settings in one window, sorted into categories. The window opens with
focus in the **Find a setting** box at the top, so you can type the name of a
setting straight away (see below). Tab moves on to the **Preferences
categories** list: arrow up or down to choose a category, and its settings
appear beside the list; Tab moves into them.
**Ctrl+Tab** and **Ctrl+Shift+Tab** (or **Ctrl+Page Down** and **Ctrl+Page
Up**) move to the next or previous category from anywhere in the window, and
the focus lands on that page's first setting. Next time, Preferences opens on
the category you were in last. OK keeps your changes on every page; Cancel
leaves them all. Every setting is kept for next time except the ones in the
**This session only** box.

The categories, and what is in each:

- **General.** **When closing the window** (Exit to start with): what Alt+F4
  and the title bar's X do. **Exit** quits, saving your place. **Minimize to
  Tray** hides the window in the system tray and keeps playing; the tray icon
  brings it back. **Ask every time** asks, while something is playing, whether
  to exit or minimize, with **Don't ask me again** to remember the answer; when
  nothing is playing it just exits. The same three answers as Quill Radio and
  QUILL Cast. **File > Exit** and the tray's Exit always quit.
  **Show what is playing in Windows** (on to start with; see
  Section 12), and a box labelled **This session only** with Compact mode,
  Magical mode, Always on top and the Sleep timer, which reset when the player
  closes. Each does exactly what its menu row does.
- **Playback.** A box labelled **Deck keys**: **Left and Right seek** (5
  seconds to start with, from 1 second to a minute), **Ctrl+Left and
  Ctrl+Right jump** (5 minutes, from 1 to 30) and **Shift+R reviews the last**
  (10 seconds, from 5 to 60). A box labelled **Speed** with the **Speed
  Steps...** and **Fastest Speed...** buttons (see "Speed" in Section 4). A box labelled
  **Crossfade** with **Crossfade between tracks** (off to start with),
  **Crossfade length** (4 seconds) and **Crossfade when I skip with B or Z
  too** (off); see "Crossfading" below. A box labelled **Stopping** with
  **Fade out when stopping with Shift+V** (2 seconds to start with) and
  **Plain V fades out too** (off).
- **Volume.** A box labelled **Volume** with **Up and Down change the volume
  by** (5 percent, from 1 to 10), **Default volume** (Not set to start with,
  then 5 to 100 percent), the level Ctrl+0 goes back to, and **Start at my
  default volume** (off); see "Your default volume" in Section 8.
- **Sound and Effects.** **Audio Output Device...**, **Audio Output Recovery...**
  and **App Sounds Play On...** (buttons that open their own windows; see Section 10a), and a box
  labelled **Equalizer and effects**. The equalizer and the sound effects stay
  in the main window, so you hear each change as you make it: **Equalizer on
  the Audio Page...** closes Preferences, keeping what you changed, and puts
  you on the equalizer preset; **Sound Effects on the Effects Page...** does
  the same for the Effects page; and **Restore Sound Defaults** sets the
  equalizer flat and every effect off at once, as Ctrl+Alt+Shift+0 does.
  See "When your sound device disappears", below, for **Audio Output
  Recovery...**.
- **Speech and Feedback.** A box labelled **What the keys say**, one check box
  for each kind of key; **Verbosity** (Normal to start with); a box labelled
  **Braille status line**; and a box labelled **Speech without a screen
  reader**, with **Speak with the Windows voice**, **Windows voice**,
  **Speaking rate** and **Play a Sample**. See Section 10.
- **Keyboard.** **Use the keyboard's media keys** (on to start with; see
  Section 12), **Slider Keys...** (see "Arrows in the Chapters tree, sliders
  and page tabs"), and a box labelled **Winamp Keys** with **Use Winamp's keys
  wherever they differ** and a choice for each key the Player answers
  differently from Winamp; see Section 4, under "Every classic key, one by
  one".
- **Startup.** **When Player starts** and **Start in Classic Keyboard Mode**; see
  "Continue the last listening session" in Section 6a and "Classic Keyboard
  Mode" in Section 3.
- **Windows Integration.** Which commands File Explorer shows, and **Set as
  Default Media Player...**; see Section 3.
- **Plugins.** Everything on **Sound > Plugins**, kept when you press OK: Use
  plugins, the plugin chain and its buttons, a plugin's Settings, Get Plugins,
  Add a Plugin I Downloaded and Add a Plugin Folder (see Section 8a).

Preferences' **Find a setting** box, at the top of the window, searches every
category and the settings that stay in the main window. Choose a setting in
another category and that category comes forward with the focus on the
setting. Type "skip silence", press Down to the match and press Enter, and
Preferences closes, the Audio page comes forward and the focus lands on Skip
silence.

The same settings are also in the menus: the **Audio** page for the equalizer,
boost, normalize, and skip-silence (**Sound > Equalizer and Effects**, Alt+G, takes
you there); **Play > Sleep Timer**; **Sound > Audio
Output Device...** (Ctrl+Shift+K); and the **View** menu for the Playlist
(Alt+E) and the Tabs (Ctrl+Alt+T), which stay as you leave them, Mini Player
(Ctrl+Shift+M), Compact Mode (Ctrl+Alt+K), Magical Mode (Ctrl+Shift+G), and
Always on Top (Ctrl+Shift+T). Your listening position, per-book volume, and
bookmarks are remembered automatically.

### When your sound device disappears

If you chose a sound card or headset for Player and it is unplugged, Player
pauses and keeps your place. Player never starts again by itself. To choose what
it does next, open Preferences, go to **Sound and Effects**, and choose **Audio
Output Recovery...**:

- **Pause and let me choose or retry the output** is the setting you start with.
  When the device is back, press Ctrl+Shift+K, choose it, and press X.
- **Wait for the selected device, then let me press Play.** When it is back, you
  hear "Output is ready. Press Play to continue." Press X.
- **Use the system default if available, then let me press Play.** Press X to
  carry on through the speakers Windows uses.

Player also pauses when you choose another Audio Output Device, and when Windows
changes its default one. Press X to carry on. F6 reads what it is waiting for,
in the State field.

### Crossfading

With **Crossfade between tracks** on, the next track starts while the one
ending is still playing, and the two blend: over the last seconds of a track
it fades out as the next one fades in, both heard together, as in a DJ mix.
The blend keeps an even loudness all the way through, and your sound effects
are on both tracks. **Crossfade length** sets how long the two overlap. The
Deck and the window title move to the next track as it starts. There is no
crossfade between the chapters of one file, or when the sleep timer or a stop
marker is to stop at the end of the track.

The blend needs the libmpv engine. On the Windows Media engine, which plays
one track at a time, the end of the track fades away and then the next one
rises, a smooth dip rather than a blend.

A track you skip to with B, Z or Enter in the Playlist starts at full volume,
unless you also check **Crossfade when I skip with B or Z too**; then it fades
in, and the one you leave stops at once, because you asked to move now. Your
volume setting never moves: only the sound fades.

---

## 14a. Moving to a new computer

QUILL Player can take your settings, and those of every other QUILL app on this
computer, to a new computer in one file.

1. On the old computer, choose **File > Back Up Family Settings...**
   (Ctrl+Shift+F10) and save the zip file. Copy it to the new computer by
   memory stick, email or a cloud folder.
2. On the new computer, install QUILL Player and choose **File > Restore Family
   Settings...** (Ctrl+Shift+F11). Pick the file. QUILL Player says which apps'
   settings it will change. If another QUILL app is open, it asks you to close
   that app first and stops. Then it asks Yes or No, and writes nothing until
   you choose Yes.
3. Close QUILL Player. Because it was open, the restore is made ready rather than
   written straight away: your settings are put back the next time a QUILL app
   starts while no other QUILL app is open, and a message says which apps were
   restored.

It is the same file QuillVille's **Tools > Back Up Family Settings...** makes,
and the same file the other QUILL apps make, so a backup made in any of them
restores in any of them, and you never need QuillVille for it. For QUILL Player it
carries your sound and speed choices, your places in what you were listening to, your bookmarks, what you pinned, and your plugin chain and presets. Plugins you installed yourself are not in it, so install them again. The music and book folders the player watches belong to the old computer, so you choose them again. Caches, logs, recordings and downloads stay behind, and so
do passwords, keys and sign-ins: Windows protects them for the old computer
only, so you sign in again on the new one.

QUILL Player keeps its data in the family's shared data folder, so it follows
the **Data Folder...** choice made in the Preferences of Quill Radio or QUILL
Cast, or QUILL's Data location setting. Point that at a folder OneDrive or
Dropbox keeps in sync, and two computers share one set of settings. Do not use
QUILL apps on two computers with the same folder at the same time.

The whole story, with where each app keeps its data, is on the website:
[Moving to a new computer](https://www.quillforall.org/moving-to-a-new-computer.html).

## 15. Privacy and safety

- The player makes **no network calls** except to the sources you choose; there is
  no telemetry.
- **Lyrics** are fetched from LRCLIB only when you open the Lyrics window,
  sending the song's artist, title, album and length, and are kept in memory
  only.
- **Post What's Playing to Mastodon** sends your words to your own Mastodon
  server only when you press Post. Opening the window asks that server how long
  a post may be.
- **AI** is used only when you ask, through the AI you chose (Section 13b).
  What goes is text: the book's title, chapter names and your place, and for a
  summary or recap a short transcript made on your computer. Audio never goes.
- **Safe Mode** disables all network sources and every AI command - local
  playback still works.
- Your AI keys and sign-ins live only in Windows' own secure store, never in a
  settings file.

---

## 16. Accessibility notes

- Every control is keyboard-operable and screen-reader- and braille-announced.
- Sliders are arrow-adjustable and speak their values: Up and Right mean more
  (louder, further on), Down and Left less, Page Up and Page Down in bigger steps,
  and Home and End go to the top and the bottom. **Slider Keys...** in
  Preferences turns Up, Down, Page Up, Page Down, Home and End round to match
  a standard Windows slider instead, in every Quill app at once. On the
  position slider Home is always the beginning and End the end, and on the
  Volume slider Home is always 0 and End 100 percent.
  Lists read a full sentence per row and support first-letter search; reordering
  never needs a drag.
- The player honors your system High Contrast, dark mode, reduced-motion, and text
  scaling.
- Nothing important is conveyed by color alone.

---

## 17. Troubleshooting

- **"Could not open ..."** - the file may be a format the current engine can't play;
  try another file. If no file plays at all, install QUILL Player again.
- **EQ / boost / skip-silence are greyed out** - libmpv isn't loaded on this
  system; core playback still works.
- **The braille status line never appears** - check that NVDA's braille
  setting **Show messages** is not Disabled, or that JAWS's braille message
  time is not 0, and that **Show playback status on the braille display after
  each key** is checked (Section 10). With Narrator there is no status line.
- **I hear two voices** - **Speak with the Windows voice** is set to Always;
  choose **Only when no screen reader is running** (Section 10). If it
  happens with **Only when no screen reader is running**, your screen reader
  is one QUILL Player cannot detect; choose **Never**.
- **No tray icon** - Windows may have hidden it in the overflow area (press
  Windows+B, then the arrow keys); otherwise use the window itself.
- **It didn't resume where I expected** - your place is tied to the audio itself,
  so a moved or renamed copy of the same recording resumes; a *different*
  recording of the same title (another narrator, another edition) is a separate
  book with its own place, and a position in the first few seconds is not kept
  (see "Picking up where you left off").
- **Text looks blurry, or a window is the wrong size.** QUILL Player scales itself for each monitor. Text stays sharp at 125, 150 or 200
  percent, and when you move a window to a monitor with different scaling;
  windows and list columns keep their proportions. If a window still looks
  wrong at your scaling, tell support (Help > Get Help from Support...) which
  window, and your scaling.

---

## 18. Feature availability at a glance

| What QUILL Player does | Where this guide covers it |
| --- | --- |
| The Deck, the Playlist and the Winamp keys | Sections 2, 3a and 4 |
| Open a file, a folder, a web address or a DAISY book, and resume | Sections 3, 5 and 6a |
| Audiobookshelf, with your place kept in step | Section 3b |
| The Chapters tree (several levels, DAISY) | Section 5 |
| Go to Position (H:M:S), Jump By and bookmarks | Sections 4, 6 and 7 |
| Copy and export bookmarks, and the sync bundle | Section 7 |
| The 10-band equalizer, Volume boost, normalize, Skip silence and sound effects | Section 8 |
| VST3 plugins, and gapless playback with them on | Section 8a |
| Sleep timer and Play History | Sections 9 and 9a |
| Verbosity, the braille status line and speech without a screen reader | Section 10 |
| The status bar (F6) | Section 11 |
| Media keys and the tray | Section 12 |
| Mini-player, compact mode and Magical welcome-back | Section 13 |
| Lyrics | Section 13a |
| Summarize This Chapter, AI Recap, Ask and Find the Part Where (AI) | Section 13b |
| Book Library (LibriVox) | Section 3 |
| Classic Keyboard Mode | Section 3 |
| Play and queue from File Explorer, and default apps | Section 3 |
| Mark Tracks and Relocate Missing Tracks | Section 3a |
| Play Checked Chapters | Section 5 |
| Your last session restored, Continue Listening | Section 6a |
| Audio Output Recovery | Section 14 |
| Post what's playing to Mastodon | Section 13a |

## Finding a setting or a command

QUILL Player keeps most of its options in its menus, and
**Help > Find a Setting or Command** (**Ctrl+Shift+P**) searches every menu at
once. (Preferences has its own **Find a setting** box for what is in that window;
see Settings.)

1. Press **Ctrl+Shift+P**.
2. Type part of what you are looking for, such as "bookmarks". The list
   below narrows as you type, and each row says which menu the command is in.
   An option also says whether it is on or off.
3. Press **Down** to move into the list, and **Enter** on the one you want.

Enter does exactly what choosing that row from its menu would do. For an
option, it switches it and tells you whether it is now on or off. Escape
closes the window without doing anything.

## What's New

**Help > What's New** (**Ctrl+Shift+F1**) opens what is new in the version
you have, in your browser. If your copy has no page for its version, it asks whether to open the full
changelog instead: Yes, the default, opens it, and No closes the question.

**Help > Changelog** (**Alt+Shift+F12**) opens the player's changelog: every
change in every version, grouped by subject. Every Quill app has the same two
doors on the same keys.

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

If QuillVille is not on this computer, About tells you about it in one line,
with a Get QuillVille button. The button opens the QuillVille download page in
your browser. QuillVille is free, and you do not need it: QUILL Player works the
same without it. Once QuillVille is installed, the line and the button go away.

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
