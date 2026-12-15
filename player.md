# QUILL Player, the Winamp Classic plan

Written 15 December 2026. Target: a release before 31 December 2026.

This is the plan for turning Quill Media Player into **QUILL Player 2.0.0**,
a player that feels like
Winamp Classic under the fingers. It should be small, quick to start, driven
from the keyboard, extensible with plugins, and able to change speed and add
effects to whatever is playing. It has to stay as accessible as everything else
in the QUILL family. The plan starts from what Player already has: most of the
hard parts exist, and the work is to bring them into one fast, fluid main
window.

---

## 0. The plan on one page

**Ship **QUILL Player 2.0.0** by 31 December, in Python, on what exists.** It
needs five things that Player does not have today:

1. **The Deck.** One main window shaped like Winamp's main window. Left and
   Right seek, Up and Down change the volume, and the Winamp letters run the
   transport from anywhere. The playlist sits beside it (Alt+E toggles it, as
   in Winamp), and there Up and Down move through the list, as they do in
   Winamp's own playlist editor.
2. **The full Winamp key set**, where it makes sense and does not break a
   family rule (Section 4): numpad transport, Ctrl+L for Open Location, Alt+3
   for File Info, shuffle, repeat, stop after current, a real fade on Shift+V,
   and optional global hotkeys.
3. **Speed and pitch you can feel.** Speed from 0.25 to 5 times, in quarter steps, with the pitch
   kept, Winamp-style quick keys, an optional pitch shift, and speed remembered
   per item.
4. **An effects chain**, per item or for everything. The existing 10-band EQ,
   boost, normalize and skip silence, plus fade, crossfade, compressor, speech
   clarity, bass, reverb, stereo width, mono, headphone crossfeed and vocal
   reduction. They are listed in an ordered, accessible chain using the
   family's "choose, Add, Up, Down, Remove" pattern.
5. **Plugins**, as Quillins, with a new `player` target and Winamp-style kinds:
   effect (DSP), source (input), command (general purpose), and announcer
   (QUILL's answer to visualisation: plugins that describe what is playing).
6. **Up Next, and moving things easily** (Section 10). Winamp's Q queue,
   persisted, and a set of moves that are as quick by ear as by mouse:
   - one key for every move, and every move says where the item landed;
   - Cut and Paste, Move To... by place or title, and a grab mode;
   - undo for every change.

Plus a much better **system tray**: a live tooltip, a full transport menu,
optional Winamp-style transport icons, and optional global keys. The window
should also **open fast**: the target is under 0.6 seconds to a usable window,
down from about 1.3 seconds of imports today (Section 11).

**What waits for 2027:** media-library smart views, and real-time "describe
what's playing" announcer plugins.

### The name and the version

Jeff decided on 15 December 2026:
- **The name is QUILL Player.** It matches QUILL Cast and QUILL Scan.
- **The version is 2.0.0.** The main window changes shape, and the keys
  change meaning (Up and Down on the Deck), so this is a major version, not
  a point release.

**What the rename touches.** It is done in one change, so no surface says the
old name:
- `_TITLE` and `_VERSION` in `quill/apps/player.py`; `_BUILD` goes back to 1.
- The installer's AppName, its shortcuts and its uninstall entry.
- The tray tooltip, the window title, the About box and the F1 purpose text.
- The user guide, PRD, CHANGELOG and site pages. The site pages are
  re-rendered and synced. The family keyboard reference and the F1
  reference are regenerated.
- The app tile and launcher names, and every mention in the other apps'
  docs, for example "Open in Quill Media Player".

**What the rename must not touch,** so that 1.0 users upgrade in place and
keep everything:
- **The Inno `AppId`.** A new one installs a second copy beside the old one.
- **The data folder and settings keys.** Positions, bookmarks, Up Next and
  preferences carry over.
- **The IPC slot (`player`) and the keymap app id.**
- **The update-feed app id.**

The CHANGELOG says once, at the top of 2.0.0: "Quill Media Player is now
QUILL Player."

---

## 1. Where Player is today

Facts from the code on main, 15 December 2026:

- **Size.** Quill Media Player 1.0.0, build 2 (`quill/apps/player.py`,
  `_VERSION`). 2,845 lines across 12 modules (`quill/apps/player*.py`). It
  reuses the shared media core (`quill/core/media/`: engine, controller, DSP,
  bookmarks, positions, DAISY, folder books, LibriVox, recap, note cues) and
  the shared media UI (`quill/ui/media/`: DSP panel, mini player, output
  device, voice control, lyrics window, Winamp mixin).
- **Engine.** libmpv when present (`OPTIONAL_COMPONENTS = ("mpv",)`), with a
  fall-back to `wx.media`. Effects, wider format reach and gapless playback
  need libmpv. The engine protocol (`quill/core/media/engine.py`) is small:
  load, play, pause, stop, seek, position, length, volume and rate.
- **Winamp keys already exist.** They come from one shared, wx-free map
  (`quill/ui/radio/winamp_keys.py`), used by Radio's recordings, Cast and
  Player:
  - Z, X, C, V and B for previous, play, pause, stop and next;
  - Left and Right seek 5 seconds, Shift with them 30 seconds;
  - T switches between elapsed and remaining time;
  - J jumps to a file, Ctrl+J to a time, L opens a file;
  - R, S and Ctrl+V are shuffle, repeat and stop after current. They are
    mapped, but Player has no handler, because Player has no play queue yet.

  Two deliberate deviations from Winamp are documented there. Up and Down
  navigate lists (volume is Ctrl+Up and Ctrl+Down), and Shift+V stops with no
  fade because the engine has none.
- **Sound.** A 10-band EQ with presets, a boost, loudness normalization and
  skip silence (`quill/core/media/dsp.py`, `DspSettings`,
  `build_audio_filters`, which produces mpv/ffmpeg filter strings). Speed runs
  from 0.5 to 3 times with the pitch kept.
- **Window.** A Now Playing line, transport buttons, position and volume
  sliders, and a notebook with Chapters, Bookmarks and Audio pages. There is a
  status bar with five fields (F6 reviews them), a mini player, a compact
  mode, and an always-on-top option.
- **Tray and keys.** It lives in the tray (`AppShellFrame`), with a Show and
  Hide key you choose yourself. The tray menu has only Show and Exit. Hardware
  media keys can be registered (`AppShellFrame._register_media_keys`), but the
  user guide says the standalone player does not take them yet when another
  program is in front.
- **What makes it more than a music player:** audiobooks with resume,
  bookmarks with notes and note cues, DAISY navigation, Go to Position, a
  sleep timer, offline voice commands, lyrics from LRCLIB, AI summaries,
  recaps and Ask, Scribe for Documents, and the Book Library (LibriVox).
- **Installer.** Its first installer is being built today (15 December), on
  the shared QuillVille runtime.
- **Startup, measured today:** importing `quill.apps.player` takes about
  1.03 seconds of import time. A fresh Python that imports wx and Player takes
  1.33 seconds wall time. That is before the window is built or the runtime
  starts. The biggest parts:

  | Module | Cumulative import time |
  |---|---|
  | `quill.ui.app_shell` | 491 ms |
  | `quill.core.settings` | 158 ms |
  | `quill.apps.player_bookmarks` | 149 ms |
  | `quill.core.keymap` | 119 ms |
  | `quill.stability.task_manager` | 113 ms |
  | `quill.apps.player_ai`, mostly `hosted_ai_*` | 106 ms |
  | `wx` itself | 89 ms |

  Most of this is work the first window does not need (AI, word tools,
  dictation settings). Section 11 deals with it.
- **Two documentation points found while writing this:**
  - Player's user guide teaches Find a Setting or Command on
    Ctrl+Alt+Shift+S. The family-keys commit of 14 December (7c6a2b3ff) put
    the Command Palette on Ctrl+Shift+P across the family. Check that
    Player's guide names both, and says which one Ctrl+Shift+P opens.
  - The guide says "a play queue is not built yet". That is true, and this
    plan builds it (Section 10).

---

## 2. What "Winamp Classic" means for someone who listens to the screen

Winamp's classic skin was loved by blind users for reasons that have nothing
to do with its look:

- **One small window that does everything.** There are no pages to find and
  nothing to hunt for.
- **Single keys, no chords.** Z X C V B along the bottom row, and the arrows
  for seeking and volume. The hands never leave the home row and the playlist
  is one key away.
- **It starts instantly and stays out of the way** in the tray, and global
  keys reach it from anywhere.
- **Plugins made it whatever you needed it to be.**

QUILL's rules come on top of that:
- Announce only what the screen reader does not already say (GATE-13).
- Braille everything that is spoken (GATE-BRAILLE).
- F1 works everywhere.
- Every menu row shows its key, and no access key is used twice.
- Nothing is reachable only by a tray icon or only by voice.

**The design principle:** *the main window is an instrument, not a form.*
Focus lands on the Deck, and the Deck responds to every key the way Winamp's
main window did. Other things are only a Tab or one key away. Forms such as
Preferences, the effects chain and plugin settings are ordinary dialogs, made
the accessible way the family already makes dialogs.

---

## 3. The main window: the Deck and the Playlist

### 3.1 Layout, by ear

When Player opens, focus is on the **Deck**. Tab order:

1. **The Deck.** One focusable control that *is* the player. It is a custom
   `wx.Window` with a real accessible name, role and value (Section 3.3).
   - Its name is the item: "The Return, Chapter 12".
   - Its value is the position, spoken as words: "6 hours 42 minutes of
     11 hours, paused".
2. **The Playlist.** A `wx.ListCtrl` in report view, with columns #, Title,
   Length and Status ("Playing", "Queued next", "Played", "Effects: Speech
   clarity, 1.5x"). It is shown by default, and Alt+E hides or shows it, as in
   Winamp.
3. **The transport buttons**, as today, for anyone who prefers to Tab and
   press Space. Each one shows its key in its tooltip and F1 help.
4. **The status bar**, as today: F6 moves through its fields, Shift+F6 reads
   them all.

The notebook pages (Chapters, Bookmarks and Audio) remain, behind the Deck. A
listener of books can open them with Ctrl+Tab or the View menu. A listener of
music never needs to.

### 3.2 The Deck's keys

These are Winamp's main-window keys, plus the family's richer moves. They work
whenever the Deck has focus. The letters also work from the Playlist, and from
any control that is not a text field. That is the existing rule in
`_winamp_focus_is_text_entry`, so typing is never eaten.

| Key | On the Deck | Notes |
|---|---|---|
| Left / Right | Back / forward 5 seconds | Winamp main window |
| Shift+Left / Shift+Right | Back / forward 30 seconds | already shared |
| Ctrl+Left / Ctrl+Right | Back / forward by your skip amount | QUILL Cast's skip keys (Section 16.1) |
| { / } | Smaller / larger skip amount, said aloud | Section 16.1 |
| Ctrl+Alt+Left / Ctrl+Alt+Right | Previous / next chapter | QUILL Cast's chapter keys |
| [ / ] | Mark a clip's start / end; P plays the clip | Section 16.7 |
| Alt+Left | Back to where you were before a jump | already in Player |
| **Up / Down** | **Volume up / down, 5 percent each, the new level spoken** | Winamp main window; see Section 3.4 |
| Ctrl+Shift+Up / Ctrl+Shift+Down | Speed up / down by 0.25 (Section 7) | QUILL Cast's and Quill Radio's speed keys, so one habit works in all three. Shift+Up and Shift+Down are an alias on the Deck only (rule 5); in a list they extend the selection |
| Home / End | Start of the item / its last 10 seconds | new |
| Page Up / Page Down | Previous / next track | alongside Z and B |
| 0 to 9 (top row) | Jump to 0, 10, ... 90 percent of the item | new, like a video player |
| Space | Play / pause | on the Deck only; in a list Space selects (Section 16.11) |
| Shift+T / Ctrl+Shift+T | Total length / what is left at this speed and when the sleep timer ends | Section 16.2; Ctrl+Shift+T is Cast's |
| Enter | Where Am I? (title, chapter, position, remaining, speed) | the Deck's one "say everything" key |

The playlist's own keys are in Section 4.3.

### 3.3 Making the Deck accessible, honestly

A custom control that takes arrows is exactly the kind of thing that goes
wrong for screen readers, so the Deck has a contract:

- **It is a real accessible object.** It has a `wx.Accessible` (or, at the
  least, `SetName` and a value) with the role of a slider. NVDA and JAWS then
  read it as "The Return, Chapter 12, slider, 6 hours 42 minutes of 11 hours",
  and Up and Down are what a listener already expects a slider to do.
  **Before building it, test whether a plain `wx.Slider` subclass gives this
  for free**, since the volume and position sliders already speak human time.
  If it does, the Deck is a slider with a custom key handler, which is far
  less risky.
- **Speaking.** Every key says one short result: "Volume 65", "Forward 5
  seconds, 6 hours 43 minutes", "Chapter 13, The Storm". It is never doubled:
  the value changes and the announcement come from one place, following the
  single-speaker rule already used by Reveal Codes.
- **It does not repeat what the screen reader says.** Focus arriving on the
  Deck is read by the screen reader, so Player says nothing (GATE-13).
- **F1** explains the Deck's keys, and F1 twice opens the keyboard reference.
- **Braille:** the value shows on the braille line, and every announcement
  goes through the announcement service, so it is brailled too.
- **Escape on the Deck does nothing.** On the playlist it returns to the Deck.

### 3.4 Up and Down: settling the deviation (decided 15 December)

`winamp_keys.py` records a deliberate deviation: "Up/Down are list navigation,
not volume", because the recordings list *is* a playlist editor. This plan
keeps that rule **and** gives Winamp's behaviour where Winamp had it:

- **On the Deck, Up and Down are volume**, as in Winamp's main window.
- **In the Playlist, Up and Down move through the list**, as in Winamp's
  playlist editor.
- **Ctrl+Up and Ctrl+Down stay volume everywhere**, as today.

The deviation note in `winamp_keys.py` gains one line saying so. The shared
map stays wx-free and the Deck resolves its own arrows.

---

## 4. The full keyboard map

Three sources were checked: Winamp's main-window and playlist keys as
documented in published Winamp keyboard references, Player's keys today, and the family rules
(`quill/core/family_rules.py`). The references disagree on a few numpad keys,
so the column "Verify" marks keys to confirm against the Winamp 5.9 help file
before shipping. Every new key also has to pass the chord gates (Section 12).

### 4.1 Transport and time (main window and Deck)

| Key | Action | Winamp | Player today | Verify |
|---|---|---|---|---|
| X | Play; while playing, **restart the track**, as Winamp does | yes | play / resume ("Already playing") | **Decided 15 Dec.** A setting, "X restarts what is playing", is on for music and off for audiobooks, where X while playing says "Already playing" as today. An item counts as a book when Resume treats it as one: it has chapters, is an M4B, a DAISY book or a folder book, or is longer than the "Treat items longer than N minutes as books" setting, 10 minutes by default (Section 16.4) |
| C | Pause / unpause | yes | yes | |
| V | Stop | yes | yes | |
| Shift+V | **Stop with fade out** (2 seconds) | yes | stops without fading | real fade in 2.0 (Section 8.4) |
| Ctrl+V | Stop after the current track | yes | mapped, no handler | needs the play queue |
| Z / B | Previous / next track | yes | yes | |
| Left / Right | Back / forward 5 seconds | yes | yes | |
| Up / Down | Volume (on the Deck) | yes | list navigation | Section 3.4 |
| R | Shuffle on / off | yes | mapped, no handler | needs the queue |
| S | Repeat: off, all, one | yes | mapped, no handler | needs the queue |
| T | Elapsed / remaining | Ctrl+T in Winamp | T (Ctrl+T is What's Playing in Radio) | keep T |
| J | Jump to file (type part of a title) | yes | yes | |
| Ctrl+J | Jump to time | yes | opens Go to Position | |
| L | Open file | yes | yes | |
| Shift+L | Open folder | Winamp: add directory | new | verify |
| Ctrl+L | **Open Location (URL or stream)** | yes | Book Library | **Decided 15 Dec: as Winamp.** The Book Library moves to Alt+L |
| Alt+L | **Book Library** | Alt+L opens Winamp 5's Media Library | Normalize's access letter | verify Winamp's Alt+L; Normalize loudness gets another letter |
| Alt+3 | **File Info** (tags, format, bit rate, effects) | yes | new | |
| Ctrl+P | Preferences | yes | Ctrl+Comma, the family key | Ctrl+P becomes an alias (rule 5) only if it is free in Player |
| Alt+E | Show or hide the playlist | yes | new | Alt+E is today the Audio page's Equalizer letter; that letter moves |
| Alt+G | Show or hide the equalizer and effects | Alt+G in Winamp 5 | new | verify |
| Alt+W | Main window | yes | Window menu letter | Player keeps Alt+W for the Window menu (family) |

### 4.2 Numpad (Winamp)

These work with Num Lock on, from the Deck and the Playlist:

| Numpad | Action | Verify |
|---|---|---|
| 0 | Open file | verify |
| 1 / 3 | Back / forward 10 tracks | references agree |
| 4 / 6 | Previous / next track | references agree |
| 5 | Play | |
| 7 / 9 | Back / forward 5 seconds | references agree |
| 8 / 2 | Volume up / down | references agree |

### 4.3 The Playlist (Winamp's playlist editor)

| Key | Action |
|---|---|
| Up / Down, Home / End, Page Up / Page Down | Move through the list (standard) |
| Enter | Play the selected item |
| Delete | Remove from the playlist (never deletes the file). Ctrl+Z undoes it |
| Alt+Up / Alt+Down | Move the selected items up or down |
| Ctrl+A | Select all (Microsoft's key wins, rule 1) |
| Insert | Add files |
| Shift+Insert | Add folder |
| Ctrl+Shift+1 / 2 / 3 | Sort by title / file name / path. Verify against Winamp |
| Ctrl+Shift+R | Randomise the list order (the list itself, not shuffle) |
| Q / Shift+Q | Add to Up Next (Winamp's Q) / play next. All the queue and move keys are in Section 10 |
| Applications key, Shift+F10 | Row menu: Play, Queue Next, Effects for This Item..., Speed for This Item..., File Info, Show in Folder, Remove |
| Escape | Back to the Deck |
| Ctrl+S / Ctrl+O | Save / open a playlist (M3U, M3U8, PLS, XSPF) |

### 4.4 Global keys (optional, off by default)

These are Winamp's global hotkeys, as its `gen_hotkeys` plugin set them up by
default (verify against Winamp 5.9). They are registered through
`AppShellFrame`'s hotkey path, which already reports a key another app holds.

| Key | Action |
|---|---|
| Ctrl+Alt+Home | Play |
| Ctrl+Alt+Insert | Pause |
| Ctrl+Alt+End | Stop |
| Ctrl+Alt+Page Up / Page Down | Previous / next |
| Ctrl+Alt+Up / Down | Volume |
| Ctrl+Alt+Left / Right | Back / forward 5 seconds |

Screen readers own many Ctrl+Alt and Insert chords, so the hotkeys are **off
until the listener turns them on** (decided 15 December). Preferences lists each key with a "Test"
button that says whether another program holds it. The hardware media keys
(Play/Pause, Next, Previous, Stop) are **on** by default. When Cast or Radio
is also running, whichever app last started playing owns them (Section 15,
R6).
The keys in this table are a starting set: any Player command can be made
global (Section 16.12).

### 4.5 Family keys, unchanged

- Ctrl+Shift+P opens the Command Palette, where every command is listed with
  its key.
- Ctrl+Comma opens Preferences.
- F1 is help; Shift+F6 reads the status bar.
- Ctrl+B adds a bookmark; Ctrl+G is Go to Position; Ctrl+O opens a file.
- Ctrl+W minimises to the tray; Ctrl+Q exits.
- The Show and Hide key is one you choose. Media keys work in the tray.

---

## 5. Menu bar

Every row shows its key, and the Winamp keys appear in the rows, so the menu
*teaches* the keys:

- **File:** Open File (Ctrl+O, L) · Open Folder (Shift+L) · Open Location
  (Ctrl+L) · Book Library (Alt+L) · Open Playlist · Save Playlist (Ctrl+S) · Recent ▸
  · Book Library · File Info (Alt+3) · Show and Hide Key · Minimize to Tray
  (Ctrl+W) · Exit (Ctrl+Q).
- **Play:** Play (X) · Pause (C) · Stop (V) · Stop with Fade (Shift+V) ·
  Stop After Current (Ctrl+V) · Previous (Z) · Next (B) · Back 5 Seconds
  (Left) · Forward 5 Seconds (Right) · Back 10 Tracks (Numpad 1) · Forward 10
  Tracks (Numpad 3) · Jump to File (J) · Jump to Time (Ctrl+J) · Shuffle (R,
  shows on or off) · Repeat (S, shows off, all or one) · Sleep Timer ▸.
- **Sound:** Volume Up (Up on the Deck, Ctrl+Up) · Volume Down · Mute ·
  Speed ▸ (Slower, Faster, Normal, 0.75x to 3x, Pitch ▸) · Effects... (Alt+G)
  · Effect Preset ▸ · Effects for This Item... · Output Device ▸ · Crossfade ▸
  · Gapless.
- **Playlist:** Show Playlist (Alt+E) · Add Files (Insert) · Add Folder
  (Shift+Insert) · Queue Next (Q) · Remove (Delete) · Move Up (Alt+Up) · Move
  Down (Alt+Down) · Sort ▸ · Randomise Order · Clear Playlist.
- **Navigation:** Chapters · Bookmarks · Add Bookmark (Ctrl+B) · Go to
  Position (Ctrl+G) · Back to Before the Jump (Alt+Left) · Where Am I? (Enter
  on the Deck) · Review Status Field (F6) · Read Status Bar (Shift+F6).
- **View:** Playlist (Alt+E) · Effects (Alt+G) · Mini Player · Compact · Always
  on Top · Time Elapsed or Remaining (T).
- **Plugins:** each installed Player plugin's commands · Manage Plugins... ·
  Get Plugins (the Quillin gallery).
- **AI:** as today (ai_menu_layout).
- **Window, Help:** as today. Help gains a "Winamp Keys" page, generated from
  the map, so it cannot drift.

The menu letters must stay unique (the all-areas menu-keys test enforces it
with every feature on). Alt+E for the playlist and Alt+G for effects take
those letters from the window's controls, so the Audio page's letters move,
as they did on 17 October.

---

## 6. System tray, notifications and Windows integration

### 6.1 The tray icon

- **Tooltip:** a live Now Playing line, for example "The Return, Chapter 12,
  2 hours 10 minutes left, 1.5x". It is updated on track change, pause and
  speed change, not every second. Windows caps tooltips at 127 characters, so
  the line is cut at a word.
- **Double-click, or Enter on it after Win+B:** shows Player.
- **Menu** (Applications key, Shift+F10, right-click), built fresh each time:
  - Play or Pause, Stop, Previous, Next, Back 5 Seconds, Forward 5 Seconds;
  - Shuffle and Repeat, each stating its current state;
  - Speed ▸ and Effect Preset ▸;
  - Recently Played ▸, the last 10 items;
  - Sleep Timer ▸;
  - Show Player, Show Mini Player, Exit Player.

  Each row says its key, and each row that cannot run is dimmed with its
  reason, the same row-menu rules as Cast.

### 6.2 Winamp's transport icons (optional)

Winamp could put five small icons in the tray (previous, play, pause, stop,
next). Player can do the same as an option, off by default:
- each is a separate `wx.adv.TaskBarIcon`, whose tooltip is its action
  ("QUILL Player: Next track");
- a screen-reader user reaches them with Win+B and the arrows, and Enter
  presses one, so each is spoken by name;
- they are drawn from the family icon set (`scripts/build_app_icons.py`
  style), with high-contrast versions.

### 6.3 Track-change notice (optional)

When a track changes while Player is not in front, Player can announce it,
show a Windows notification ("Now playing: The Storm, Chapter 13"), or both.
The options are Off, Spoken, Notification, or Both; the default is Off for
audiobooks and Spoken for music (decided 15 December). It is never given
while Player is in front. This is allowed under GATE-13 because it is a
background result the screen reader cannot know.

### 6.4 Windows media controls

Player should publish what is playing to Windows' System Media Transport
Controls (SMTC). Windows' volume flyout and lock screen then show the title,
and media keys reach Player through Windows' own route. That is more reliable
than registering the keys ourselves, which fails when another app took them
first. `quill/ui/audio/now_playing.py` already describes SMTC and the WinRT
media engine. Player would publish through WinRT's `SystemMediaTransportControls`
for a window, with the `winrt-*` packages already in the runtime for OCR.
**This is a stretch goal for 2.0.** Registering the media keys, which already
exists, is the 2.0 baseline.

### 6.5 Mini player

The existing mini player gains the Deck's keys: arrows, the letters and the
numpad. It then becomes Winamp's "windowshade" mode: a tiny always-on-top
window that is fully playable.

---

## 7. Speed and pitch

- **Range: 0.25 to 5 times by default, with the pitch kept, and as fast as
  the listener wants.** A family-wide setting, **Fastest speed**, raises the
  top from 5 to any value up to 100 (libmpv's own limit). Someone who wants
  10 times sets 10, and every app follows. The pitch-keeping filter's
  maximum (`scaletempo2` `max-speed`) is always set to the listener's
  Fastest speed, so a high speed is never silent. Player says nothing about
  very high speeds sounding choppy unless asked: it is the listener's choice.
- **Set Speed... takes a number or a formula,** evaluated by the QUILL
  Calculator's safe evaluator (`quill/core/calc/evaluator.py`: no `eval`, an
  allowlist of operators only), with the current speed available to it:

  | Typed | Means |
  |---|---|
  | `10` | 10 times |
  | `x2` or `double` | twice the current speed |
  | `/2` or `half` | half the current speed |
  | `+0.5` or `-0.25` | faster or slower by that much |
  | `+20%` or `-10%` | faster or slower by a percentage of the current speed |
  | `150%` | 1.5 times normal |
  | `1.5 * 1.2` | any arithmetic the Calculator accepts |

  The result is clamped between 0.25 and the Fastest speed, and Player says
  what it set: "Speed 3.6". A formula it cannot read is spoken back with the
  reason, and nothing changes.
- **How far each key press goes is also the listener's choice** (family-wide,
  shared like Slider Keys):
  - **Quarter steps (0.25)**, the default;
  - **Fine steps (0.05)**, "Fine speed steps";
  - **A step of your own**, any value from 0.01 to 1;
  - **A percentage of the current speed**, for example 10 percent. Each
    press then feels the same at 1 times and at 8 times: 1 becomes 1.1, and
    8 becomes 8.8.
- **The keys move in quarter steps (0.25) by default.** One family-wide
  setting, **"Fine speed steps (0.05)"**, makes them move by 0.05, fine
  enough to find the speed that suits one narrator. It is shared the way
  Slider Keys is: change it in any Quill app and every other app follows.
  It starts **on** for people who already use QUILL Cast, so Cast keeps
  exactly today's 0.05 steps for them; for everyone else it starts off.
- **The lists move in quarter steps:** the speed choice offers 20 speeds,
  0.25, 0.5, 0.75 and so on up to 5. A speed reached with the keys, such as
  1.35, shows in the choice as the current speed, as Cast does today.
- **The same scale across the family (decided 15 December).** QUILL Player,
  QUILL Cast, Quill Radio, QUILL Studio and the player inside QUILL use one
  scale from one shared module. Today each app has its own:

  | Where | Today | Becomes |
  |---|---|---|
  | QUILL Cast (`quill/core/podcasts/speed_scale.py`) | 0.5 to 5, steps of 0.05 | 0.25 to 5; keys move by 0.25, or by 0.05 with Fine speed steps (on for current Cast users) |
  | Quill Radio (`quill/core/radio/bounded_prefs.py`) | 0.25 to 4 | 0.25 to 5 |
  | Player's engine (`quill/core/media/controller.py`) | 0.5 to 4 | 0.25 to 5 |
  | Player's and Studio's speed list (`quill/ui/audio_studio/player_panel.py`, `PLAYBACK_RATES`) | 0.5 to 3, 9 choices | 0.25 to 5, 20 choices |

  Cast's `speed_scale.py` already holds a range, a step, one clamp and the
  spoken label, and is written to avoid rounding drift. It moves to
  `quill/core/media/speed_scale.py` as the family's one scale. Cast keeps
  importing it under the old name, so no caller has to change. Each app's
  saved speed is clamped onto the new scale when it loads, so nobody's
  setting is lost: a saved 1.3 becomes 1.25, and a saved 4.5 stays 4.5.
- **Engine check, before release.** libmpv keeps the pitch with its
  `scaletempo2` filter, whose maximum speed is 4 by default; above that it
  plays silence. The shared engine must set that maximum to 5
  (`af=scaletempo2=max-speed=5`). QUILL Cast already allows 5 times, so the
  first step is to check whether Cast is silent above 4 today. If it is,
  that is an existing bug, fixed by the same change. With the `wx.media`
  fallback, speeds the system cannot play are disabled, with the reason
  given.
- **Keys:**
  - Ctrl+Shift+Up and Ctrl+Shift+Down change speed by one step (0.25, or
    0.05 with Fine speed steps), as in Cast and Radio, with Shift+Up and Shift+Down as an alias on the Deck;
  - comma and period are slower and faster, as in the PRD;
  - Backspace on the Deck resets to normal speed.

  Each is spoken: "Speed 1.35".
- **The Speed menu** lists 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4 and 5 as quick
  choices; Speed... lists all 20.
- **Per item, per folder, or for everything:** speed is remembered per book
  today. It becomes "per item" with an option to apply it to the whole folder
  or playlist. The Playlist's Status column shows it ("1.5x").
- **Pitch (new, optional):** shift the pitch by semitones, without changing
  speed. It uses the `rubberband` audio filter when the libmpv build has it,
  and is otherwise hidden with the reason given. This is useful for musicians
  practising and for voices that are hard to hear.
- **Smart speed (later):** skip silence already exists; "smart speed" (shorten
  pauses but keep a natural rhythm) uses the same filter with a gentler
  setting.

---

## 8. Effects, for everything or one item

### 8.1 What exists

`DspSettings` already builds mpv filter strings for the 10-band EQ, boost,
loudness normalization and skip silence. The family has more recipes in
`quill/core/audio/effect_recipes.py` and `quill/core/audio/dsp.py` (Converter
and Studio), which are ffmpeg filters too. They are offline today, applied to
files. Because libmpv runs ffmpeg filters live (`af=lavfi=[...]`), the same
recipes can run on whatever is playing, with no new audio engine.

### 8.2 The effects chain

An ordered list of effects, applied top to bottom:

| Effect | Filter (libmpv lavfi) | Why a listener wants it |
|---|---|---|
| Equalizer (10 bands, presets) | `equalizer`, already built | tone |
| Volume boost | `volume`, already built | quiet recordings |
| Loudness normalization | `loudnorm` / `dynaudnorm`, already built | even volume across items |
| Skip silence | `silenceremove`, already built | faster audiobooks |
| Compressor | `acompressor` | hear quiet speech in a noisy room |
| Speech clarity | a Converter or Studio recipe (high-pass, presence, de-ess) | hard-to-hear narrators |
| Bass boost | `bass` | small speakers |
| Stereo width / mono | `stereotools` / `pan=mono` | one-ear listening, hearing aids |
| Headphone crossfeed | `bs2b` when built in, else `crossfeed` | less fatiguing stereo on headphones |
| Vocal reduction (karaoke) | `pan` centre cancel | singing along, practice |
| Reverb / room | `aecho` | taste |
| Balance | `pan` | one weaker ear |

**The chain window** (Sound > Effects..., Alt+G) follows the family's list
pattern, with no checkboxes in the list:
- **Add effect:** a combo box and an Add button.
- **The chain:** a list box, where each row reads like "2. Compressor,
  medium".
- **Buttons:** Up, Down, Remove and Settings... for the selected row.
- **Preset:** a combo box with Save Preset.
- **On for:** radio buttons for this item, this folder or playlist, or
  everything.

Changes apply live, after a short delay so the audio does not stutter. The
window says "Effects: 3 on" once, never on every change. F1 on each control,
as everywhere.

### 8.3 Effects per item

"Add effects to items being played" means the chain can be attached to:
- **one item** (stored with the item's position and bookmarks, in the
  existing per-book overrides of PRD section 10.3);
- **a folder or playlist** (stored in the playlist file as an
  `#EXTQUILL:effects=` line that other players ignore);
- **everything** (the default chain).

The most specific one wins, and the Status column and File Info (Alt+3) say
which chain is playing and where it came from.

### 8.4 Fades and crossfade

- **Stop with fade (Shift+V):** a real 2-second fade (`afade`, or a volume
  ramp on the engine), then stop. This removes the "no fade, so it stops
  cleanly" note in the shared map.
- **The sleep timer** fades out too (the user guide calls this "a future
  refinement"; it becomes real).
- **Crossfade** between tracks: off, or 1 to 10 seconds. It is music only, and
  never for audiobooks or chapters of one book.
- **Gapless:** libmpv's `gapless-audio` is on for music.
- **ReplayGain:** libmpv reads ReplayGain tags (`replaygain=track|album`).
  It is a Sound menu choice.

---

## 9. Plugins: Winamp's kinds, as Quillins

Winamp had five plugin kinds: input, output, DSP/effect, visualisation and
general purpose. Player's plugins are **Quillins**: the family's sandboxed
extension system, with a manifest validated against
`quill/core/schemas/extension.json`, linted by `quillin_lint`, and turned off
in Safe Mode. A plugin gallery and installer already exist.

### 9.1 What to add to the Quillin schema

- **A target:** add `"player"` to the `targets` enum, which today is quill,
  radio, cast, weather, studio and beacon.
- **Capabilities, one per kind:**

| Winamp kind | Quillin capability | What a plugin gives Player | Precedent |
|---|---|---|---|
| DSP / effect | `player.effect` | One or more effects for the chain: a name, its settings (using the existing settings field types) and a handler that returns an **ffmpeg filter fragment** | `studio.pipeline`: Studio Normalizer returns a `loudnorm` fragment today |
| Input | `player.source` | A way to open something: a URL scheme, a catalogue or a service. It returns playable URLs or files with titles and chapters | Radio's directory Quillin, Beacon's transit resolver |
| General purpose | `player.command` | Menu rows and palette commands under Plugins, with access to the now-playing state (read-only) and the transport (play, pause, seek, queue) | editor Quillin commands |
| Visualisation | `player.announcer` | A *describer*: when the track changes or on a key, it returns a sentence or a short earcon, for example "Key of D, 120 beats a minute", lyrics lines, or a chapter summary | QUILL's take on visualisation, made for listening |
| Output | none | Not offered. Output devices are already the family's Output Device choice, and an output plugin can silence everything if it breaks | |

### 9.2 Safety rules

- **Effect plugins return a filter string; they never process audio in Python
  in the audio path.** The string is validated against an allow-list of
  ffmpeg filter names, with no `amovie`, `movie` or file and network I/O
  filters. That keeps playback native and fast, and a plugin cannot read
  files through a filter.
- **Network:** a plugin's network use goes through the network egress audit,
  as today.
- **Safe Mode** turns every plugin off. **Manage Plugins** lists each with its
  capabilities in plain words.
- **Real Winamp plugins (`.dll`) are not supported.** They are 32-bit and
  mostly unmaintained, would run vendor code in our process, and Player is
  64-bit. Some LV2 or LADSPA effects can run as ffmpeg filters if the libmpv
  build includes them, so they could appear through `player.effect` later,
  through the same allow-list.

### 9.3 Plugins to ship with 2.0, as samples

1. **Night Mode** (`player.effect`): compressor plus a gentle EQ, for
   listening quietly.
2. **Voice Clarity** (`player.effect`): the speech-clarity recipe, as a
   plugin, to show how one is written.
3. **Track Facts** (`player.announcer`): reads the tags, bit rate and
   ReplayGain and says them on a key.
4. **Share Now Playing** (`player.command`): composes a post about what is
   playing for the listener to review and send (Section 16.8).

---

## 10. The queue, and moving things in it

Winamp had two lists that people mix up:
- **the playlist**, the order things play in;
- **the queue**: press Q on a playlist item and it jumps the line, playing
  after the current track, in the order you queued it, before the playlist
  carries on.

Player keeps both, under plain names:
- **the Playlist**, the list in the main window;
- **Up Next**, the queue.

The aim is that **arranging what plays is as quick by ear as it is with a
mouse**: every move is one key, every move says where the item landed, and
every change can be undone.

### 10.1 Start from the queues the family already has

There are already three queue modules. Read all three before writing a
fourth, and do not fork any of them:

| Module | What it already does | What Player takes |
|---|---|---|
| `quill/core/radio/play_queue.py` (`PlayQueue`) | Shuffle as a permutation (every item once, and Z is the exact inverse of B); repeat off, all or one, with repeat-one only on a natural end; stop after current outranks repeat and clears itself | The **order rules** for the Playlist: R, S and Ctrl+V |
| `quill/core/audio_studio/play_queue.py` | A **persisted** list of books (`QueueEntry`, `load_queue`, `save_queue`), with add, remove and de-duplication by path | **Persistence**: Up Next survives a restart |
| `quill/core/podcasts/queue*.py` (Cast) | Cast's own Up Next: steps, selection, lineups and events | **Read first.** Where Cast already solves a move, a multi-selection or an announcement, Player uses the same wording and, if it can, the same code. That code then moves to a shared module (`quill/core/media/up_next.py`) in the same change, never copied |

The result is one pure, wx-free model, `UpNext`. It holds an ordered list
of entries, each with a path or URL, a title, a saved position and any
per-item speed and effects. Its operations are:
- `add`, `play_next`, `move`, `move_to`, `move_block`, `remove`, `clear`
  and `undo`/`redo`;
- `pop_next()`, which the player calls when a track ends.

Each operation returns a small result object holding the words to announce,
so the spoken text is decided in one tested place, never in the UI.

### 10.2 How the two lists play together

- When a track ends, **Up Next plays first**, top to bottom; each item leaves
  Up Next as it starts. When Up Next is empty, the Playlist carries on from
  where it was.
- **Shuffle and repeat apply to the Playlist only.** Something you queued by
  hand always plays next and in your order. Shuffle never reorders a choice
  you made.
- **Stop after current** stops before Up Next too, and clears itself, as the
  shared rule says.
- **Z (previous)** goes back through what actually played, including items
  that came from Up Next. That is the history the permutation rule already
  keeps honest.
- **Audiobooks:** a queued book starts from its saved position, not the
  beginning. A book does not leave Up Next until it is finished or removed;
  it is marked "In progress".

### 10.3 Where Up Next lives

- **In the main window**, Up Next is a second list straight after the
  Playlist in the Tab order. It is always present, so the Tab order never
  changes under the listener.
  - Its name says how many items it holds: "Up Next, 3 items".
  - When it is empty, it holds one row: "Nothing queued. Press Q on a
    playlist item, or Shift+Q to play it next."
- **Ctrl+Shift+Q** goes straight to Up Next from anywhere in the window.
  It is the key QUILL Cast and QUILL Studio already use for their Play Queue,
  so the family keeps one chord for "the queue" (rule 2). The Deck, the
  Playlist and Up Next then form a ring of three places, each one key away:
  Escape back to the Deck, Alt+E to the Playlist, Ctrl+Shift+Q to Up Next.
  (Alt+U was considered and rejected: it is the Mute button's letter.)
- **Playlist rows** show their queue place in the Status column: "Up next,
  2nd".
- **The tray menu** gains **Up Next ▸**, the next 10 items. Choosing one
  plays it now; the rest stay queued.
- **The Command Palette** lists every queue command with its key.
- **Where Am I? (Enter on the Deck)** ends with "Then: The Storm, and 3 more
  queued", so the listener always knows what comes next without moving.

### 10.4 Adding to the queue

| Key, in the Playlist or a file list | Action | Says |
|---|---|---|
| Q | Add to the end of Up Next (Winamp's Q). On an item already queued, Q takes it off again, as Winamp's Q does | "Queued, 3rd" / "Taken off Up Next" |
| Shift+Q | **Play next**: put it at the top of Up Next | "Plays next" |
| Q on a multi-selection | Queue the whole selection, keeping its order | "4 queued, 3rd to 6th" |
| Enter on a folder in Open Folder | Play the folder; with Shift, queue it instead | |

Everything that can add can also queue:
- **Explorer:** a **"Queue in QUILL Player"** command on audio files and
  folders. It is Winamp's Enqueue, sent through the existing single-instance
  hand-over (`player_address.hand_over`), so a running Player queues the
  files without coming to the front, and says so once.
- **The command line:** `--queue <files>` and `--play-next <files>`.
- **Drag and drop** onto the Up Next list.
- **The Book Library and Recently Played:** Q and Shift+Q work there too.
- **Voice:** "queue this", "play this next" and "what's next" join the voice
  commands, and each also has a key, as every voice command does.

### 10.5 Moving items, by keyboard (keys decided 15 December)

This is the heart of it. The same keys work in **the Playlist and Up Next**.
Each move applies at once and says one line: the item's new place and its
new neighbour, as in "The Storm, 2 of 9, after Arrival". The listener never
has to arrow around to check where it went.

| Key | Moves the selected item or items |
|---|---|
| Alt+Up / Alt+Down | One place up or down. Holding the key repeats; only the last place is spoken, so a held key does not talk over itself |
| Alt+Page Up / Alt+Page Down | Ten places |
| Alt+Home / Alt+End | To the top or the bottom |
| Ctrl+X, then Ctrl+V | Cut, move the cursor anywhere, paste **after** the focused row. Ctrl+Shift+V pastes **before** it. Cut rows stay where they are, marked "Cut", until the paste, so nothing vanishes if the listener changes their mind. Escape cancels the cut |
| M | **Move To...**: a small dialog with one field. Type a place ("1", "last") or part of a title ("after storm"). Up and Down in the field go through the matching places, and Enter moves the item there. This is the fastest way across a 500-item list |
| Delete | Remove from the list. The file is never touched |
| Ctrl+Z / Ctrl+Y | Undo or redo the last change: a move, a remove, a clear, a sort. They say what was undone: "Undid move of The Storm" |

**These are already the family's move keys.** Alt+Up and Alt+Down move rows
in QUILL Cast's custom order and in Quill Converter. QUILL Capture adds
Alt+Home and Alt+End for top and bottom. So a listener who reorders in any of
those already knows how to reorder here.

**Between the lists** there is no extra chord:
- Q sends a Playlist item to Up Next.
- Delete in Up Next takes it off the queue. Up Next refers to items rather
  than owning them, so the item stays in the Playlist.

**M and Shift+M are bare letters on purpose.** They work only while a list
has focus, just like the Winamp letters, so they can never collide with a
host's Ctrl chords (Section 15, R2).

**Rules that make this feel right:**
- **Ctrl+V in a list always means Paste**, because Microsoft's key wins in a
  list (rule 1). It pastes what was cut; with nothing cut, it adds files
  copied in Explorer (Section 16.10); with neither, it says "Nothing to
  paste" and does nothing else. Winamp's Ctrl+V (stop after current) works
  on the Deck and from the Play menu. A key whose meaning depends on an invisible state is
  the kind of trap this plan avoids.
- **A multi-selection moves as one block** and keeps its own order. The
  announcement names the block: "3 items, now 4th to 6th".
- **Focus and selection follow the moved item.** The listener can press
  Alt+Down five times and stay on the same song, which is what moving means.
  Ordinary list behaviour would leave the cursor behind.
- **The playing item can be moved.** It keeps playing; only its place
  changes.
- **Edges say so and do not wrap:** "Already at the top". Nothing moves.
- **Sorting is an undoable move** (Ctrl+Z restores the order you had), so
  trying a sort is never a risk.
- **The screen reader's own reading is not repeated** (GATE-13). When the
  moved row keeps focus, the reader announces the row's text, so Player says
  only the place and neighbour, not the title twice. A check with NVDA and
  JAWS settles whether the title is said once (Section 12).

**With a mouse:** drag and drop within a list and between the two lists, with
a visible insertion line. The same announcement is spoken on the drop, so a
partly-sighted listener using both gets the same confirmation.

### 10.6 Grab mode, for long moves by ear

For a listener who would rather *hear* the list go by than type a place:
- **Shift+M** on a row picks it up: "Picked up The Storm. Up and Down to
  move it, Enter to drop, Escape to put it back."
- **Up and Down** then move the item itself, one place at a time. Each press
  says the row it would land after, as in "after Arrival". Page Up, Page Down,
  Home and End jump.
- **Enter** drops it: "Dropped, 7 of 12". **Escape** puts it back where it
  was: "Put back, 2 of 12".
- While an item is held, letters do nothing, so nothing plays or stops by
  accident. The Deck's keys come back when it is dropped.

Grab mode is the keyboard version of dragging. It is shared with the family
list pattern (`feedback_wx_list_ui`: reorderable list, no checkboxes) so
other apps can use it later.

### 10.7 Keeping and sharing the queue

- **Up Next is saved continuously**, with `write_json_atomic` and each item's
  position. After a restart, a crash or an update, it is exactly as it was.
- **Clear Up Next** (Playlist menu) asks nothing and can be undone. It says
  "Up Next cleared. Ctrl+Z brings it back."
- **Save Up Next as Playlist...** writes M3U8 or XSPF.
- **Load a playlist into Up Next**, instead of replacing the Playlist.
- **Cast and Radio:** "Send to QUILL Player's Up Next" can come later, along
  the existing hand-over route, so a podcast episode or a recording can be
  queued between songs. The model in 10.1 is built so this does not need a
  second queue.

### 10.8 Tests for the queue

- **The model (`UpNext`), with no wx:**
  - every operation, including block moves, edges, moving the playing item,
    and undo and redo for every kind of change;
  - its announcement text, for one item and for a block.
- **Play order:** Up Next before the Playlist; shuffle and repeat never
  touch Up Next; stop after current; Z through history across both lists;
  an audiobook resuming from its saved place.
- **Persistence:**
  - a save and load round trip;
  - a damaged file falls back to an empty queue and says so;
  - the write is atomic.
- **The UI**, using the `wx_session_app` fixture:
  - focus follows a moved item;
  - grab mode's Escape restores the original place;
  - Ctrl+X marks rows and Escape clears the marks;
  - a held Alt+Down speaks once.
- **Hand-over:** `--queue` reaches a running Player and does not bring it to
  the front.
- **A 500-item list:** every move under 50 ms; Move To finds by title.

### 10.9 Formats and library

- **Formats (decided 15 December): everything libmpv plays, except MIDI.**
  One shared, wx-free list (`quill/core/media/playable_formats.py`) is used
  by Open File, folder books, the playlist library and the Explorer
  commands:
  - **Audio:** MP3, MP2, AAC, M4A and M4B (including Apple Lossless), Ogg,
    Opus, FLAC, WAV, WMA, AIFF, APE, WavPack, MKA, AC-3, E-AC-3, DTS, AMR,
    AU, CAF, Musepack, TTA and Speex. Each one is checked against our libmpv
    build before it is listed;
  - **Video soundtracks:** MP4, M4V, MKV, WebM, AVI, MOV, WMV, FLV, MPEG, TS
    and 3GP;
  - **Playlists and sheets:** M3U, M3U8, PLS, XSPF and CUE, read with Quill
    Radio's existing playlist parsers rather than new ones;
  - **Streams and URLs** through Open Location.

  MIDI is left out because it needs a sound font that libmpv does not bring.
  With the `wx.media` fallback, Player says which formats are unavailable.
  Other apps' lists, such as Cast's local import, do not change until each
  app decides.
- **Jump to File (J)** already exists. It becomes a live filter over the
  Playlist: type and the list narrows, Enter plays.
- **The Library stays simple:** Recently Played, In Progress (with resume),
  Favourites and Folders. The Book Library (LibriVox) stays.
  - A Winamp-style media library with smart views waits for 2027.
  - Podcasts belong to Cast and stations to Radio. Player offers "Open in
    Cast" and "Open in Radio" when it is given a feed or a station, rather
    than becoming a third podcast app.

---

## 11. Fast and light

### 11.1 Budgets for 2.0, measured on the release test machine

| What | Today | 2.0 target |
|---|---|---|
| Imports before the window (`python -X importtime`) | 1.03 s | under 0.40 s |
| Cold start to a usable, focused Deck | to measure (the runtime adds its own start) | under 1.0 s |
| Second launch (single instance hands over) | already handed over by `core.ipc` | under 0.15 s to focus |
| Idle CPU while playing | to measure | under 1 percent (libmpv does the audio) |
| Memory while playing | to measure | under 150 MB |
| Key to spoken result (seek, volume) | to measure | under 100 ms |

### 11.2 How to get there, in order of payoff

1. **Import AI, Scribe, lyrics, voice control and word tools only when
   used.**
   - `player_ai` pulls in `hosted_ai_*` and `word_tools_commands` (more than
     100 ms) just to build menu rows. The rows can be built from names and the
     modules imported on first use. `quill.ui.app_shell` (491 ms) is shared,
     so fixing what it imports eagerly speeds up every QuillVille app.
   - Guard it: a test that imports `quill.apps.player` and fails if
     `quill.core.ai`, `hosted_ai_*` or `windows_dictation` were imported.
     This works like the existing reachability gates, so a later change
     cannot quietly undo the work.
2. **Show the window first, then do the rest:** restore the last item and its
   position, build the notebook pages and check for updates once the Deck has
   focus (`wx.CallAfter` / the task manager).
3. **Settings and keymap:** both take more than 100 ms. Cache the parsed
   keymap, and load settings sections on demand.
4. **Stay resident:** closing goes to the tray (a choice, as PRD section 9.6
   plans), so the "start" a listener feels is usually a show, not a launch.
5. **The audio path is already native:** libmpv decodes, filters and plays in
   C. Python only sends commands, so the effects and speed cost nothing in
   Python.

---

## 12. The accessibility contract (every item, every gate)

- **Menu accelerators:** every row shows its key. The all-areas test turns
  every feature on and allows no shared key or letter.
- **GATE-14 access keys:** the Deck, the playlist, the effects window and
  plugin settings each have unique letters. OK, Cancel and Close have none.
- **GATE-13:** the Deck's announcements are results ("Volume 65"), never focus
  or names. Track-change notices only when Player is not in front.
- **GATE-BRAILLE:** all speech goes through the announcement service.
- **F1** on every control (inline `SetHelpText`). The Player help audit gains
  the Deck, the playlist, the effects chain and Manage Plugins.
- **GATE-REACH:** every new window is reachable from `quill/apps/player.py`.
- **Dialog contract:** `_show_modal_dialog`, with Close bound.
- **Slider Keys:** the Deck obeys the family's Slider Keys choice for Page Up,
  Page Down, Home and End, or documents why it differs (Home and End there mean
  the start and end of the item).
- **The key map is data:** the Help "Winamp Keys" page and the user guide's
  table are generated from it, so they cannot drift.
- **Screen-reader checks** before release: NVDA and JAWS on the Deck, the
  playlist, the tray and its transport icons, the effects chain, and the
  plugin manager.

---

## 13. Plan to 31 December

Today is Monday 15 December; there are 16 days. Work goes to main as it
finishes, with signed local builds into `C:\demo\Player`. Nothing is published
until Jeff says so.

| Days | Work | Done when |
|---|---|---|
| 15 to 17 Dec | **Fast start** (Section 11.2, items 1 to 3) and its import gate. **The Deck** (Section 3), after the slider-subclass test in 3.3 | under 0.4 s of imports, a test holding it; the Deck reads well with NVDA |
| 17 to 19 Dec | **Keys:** Up and Down on the Deck, numpad, Shift+L, Alt+3 File Info, Alt+E playlist, Alt+G effects, Home, End, 0 to 9, Ctrl+Shift+Up and Ctrl+Shift+Down speed. Playlist order rules (R, S, Ctrl+V) on the shared `PlayQueue` | the keys work and pass the chord and menu tests |
| 19 to 22 Dec | **The Playlist and Up Next** (Sections 4.3 and 10): the `UpNext` model, after reading Cast's queue; Q and Shift+Q; every move (Alt+arrows, Cut and Paste, Move To..., grab mode); undo; persistence; Explorer "Queue in QUILL Player"; save and load M3U, M3U8, PLS and XSPF; Jump to File as a live filter | every move speaks its new place; a 500-item list moves in under 50 ms |
| 22 to 24 Dec | **Speed** 0.25 to 5 in steps of 0.25, per item, with the family's one speed scale (Section 7) in Cast, Radio, Studio and QUILL. **The effects chain** with the existing four plus compressor, speech clarity, bass, width and mono, crossfeed, vocal reduction and balance; per-item chains; a real fade on Shift+V and the sleep timer | each effect audible and spoken; per-item saved |
| 26 to 28 Dec | **Tray:** live tooltip, full menu, optional transport icons, optional global keys, media keys on. **Plugins:** the `player` target and `player.effect`, plus the two sample effect plugins | a plugin's effect appears in the chain; Safe Mode turns it off |
| 26 to 28 Dec | **Everyday tools for 2.0** (Section 16): skip amount, time reports, remember volume and speed, the long-items setting, tags through File Info and batch, chapters into the file, clips, Share Now Playing, audio tracks and audio CDs (if the build supports them), the playlist library, selection keys, global keys for any command | each speaks its result; tags reuse Converter's writer |
| 28 to 30 Dec | **Docs:** the user guide (the Deck, the Winamp keys page, effects, plugins, the tray), the CHANGELOG, the Help keys page, the site sync. **Gates:** full suite and `platform_report`. **NVDA and JAWS checks** | everything green; screen-reader checks recorded |
| 30 to 31 Dec | Signed build into `C:\demo\Player`, then publish on Jeff's go | |

**If time runs short, cut in this order:** the `player.announcer` and
`player.source` capabilities (they move to 2.1), the tray transport icons,
pitch shift, SMTC, crossfade, grab mode, the Explorer "Queue" command, then
Share Now Playing, audio CDs and the playlist library (all to 2.1, in that order). Spoken
notes were dropped on 15 December.
**Never cut:** the Deck's accessibility, the keys, speed, the core effects
chain, fast start, Up Next with its one-key moves and undo.

---

## 14. Tests

- **The key map:**
  - every key in Section 4 resolves to one action;
  - the letters are ignored in text fields;
  - the arrows are left to trees, lists and sliders where they belong;
  - Up and Down mean volume on the Deck and movement in the Playlist.
- **The Deck:** its accessible name and value change with the state, and
  every key gives exactly one announcement.
- **The queue:** everything in Section 10.8, plus the existing `play_queue` tests, plus Player's B, Z and Q
  through them.
- **Effects:**
  - every effect's filter string is valid; the chain is built by the same
    code the user hears (no second implementation);
  - the per-item, folder and global order of precedence;
  - the plugin filter allow-list refuses `movie`, `amovie` and file and
    network filters.
- **Speed:** limits, steps and per-item memory.
- **Plugins:** a manifest with the `player` target validates and lints; Safe
  Mode loads none.
- **Startup:** the import gate (Section 11.2, item 1), and a timing check
  marked `perf`, like GATE-PERF.
- **Tray:** the menu is built from the same command table as the menu bar,
  and the tooltip is never longer than 127 characters.
- **Everyday tools (Section 16):** skip-amount steps and memory per kind;
  every time report's words at several speeds; the long-items threshold
  for resume and X; tag edits on each format, the deferred write on an open
  file, and batch "apply to all"; Ctrl+V's paste order; Space and slash in
  lists.
- **Live:** a short real-libmpv test of fade, speed and one effect, marked to
  skip when libmpv is absent.

---

## 15. If the player becomes a shared component

Today QUILL does not embed the player. It launches the standalone app
(`quill/ui/main_frame_media_player.py`, `try_open_or_offer(self, "player")`),
on purpose: one codebase, no second player inside the editor. Cast and Radio
have their own players and share the core underneath (`quill/core/media`, the
Winamp key map and the bookmarks).

This plan adds pieces that are tempting to share:
- the Deck;
- the Playlist and Up Next lists with their moves;
- the effects chain;
- `UpNext`.

The moment one of them is hosted by QUILL, Cast, Radio or Studio, the host's
own behaviour applies. The rules below are what would keep that safe. They shape how 2.0 is built,
even though 2.0 itself stays standalone.

**R1. Keep 2.0 standalone, and build the pieces to be hostable.** QUILL keeps
launching QUILL Player for 2.0. The Deck, the lists and the effects chain are
built as self-contained panels:
- each takes a host interface (announce, show a modal, the settings scope,
  F1 registration) instead of reaching into `MainFrame` or `AppShellFrame`;
- Player is their first host.

Embedding them in QUILL is then a later, deliberate change. It is not a
side effect of refactoring.

**R2. The component's keys live in the component, never in the host's
accelerator table.** The host owns its chords (rule 7: editor chords are for
the editor). The chords this plan uses in Player already mean something else
in QUILL's editor. All of these are checked against `DEFAULT_KEYMAP` today:

| Chord | In QUILL Player | In QUILL (the editor) |
|---|---|---|
| Ctrl+L | Open Location | Align Left |
| Ctrl+J | Jump to time | Justify |
| Ctrl+M | (not used) | Pop Mark |
| Ctrl+Space | (not used) | Select Sentence |
| Alt+Up / Alt+Down | Move the item | Previous / next structure |
| Alt+3 | File Info | Go to Document 3 |
| Ctrl+Shift+Q | Up Next | Quote Lines |

So, in a hosted panel:
- **bare letters and plain arrows are handled only while the panel has
  focus**, exactly as `_winamp_focus_is_text_entry` and
  `_winamp_focus_takes_arrows` already scope them;
- **every Ctrl or Alt chord** is either dropped in that host, or reached
  through the host's own menu with whatever key the host gives it
  (`_menu_label`).

One thing must be proven on wxMSW before relying on it: **whether a frame's
menu accelerator fires before a focused child's key handler.** If it does, a
panel can never win a chord its host's menu also binds. The only safe design
is then never to share a chord with the host. A small test with the
`wx_session_app` fixture settles it.

This is also why Section 10 puts Move To... and grab mode on **M** and
**Shift+M**, not Ctrl+M and Ctrl+Space. Bare letters in a focused list
collide with no host, while Ctrl+M is Pop Mark in QUILL, Mute in Studio and
Choose Model in Transcribe. Ctrl+Space is Select Sentence in QUILL and Pause
or Resume in Radio's local media and Lineups.

**R3. One family meaning per key, across apps, wherever one exists.** The
chord scan of 15 December found that the family already agrees on several
meanings. The plan now uses them:
- **Ctrl+Shift+Q is the play queue** in Cast and Studio, so it is Up Next
  here too;
- **Ctrl+Shift+Up and Ctrl+Shift+Down are speed** in Cast and Radio, so they
  are speed here, with Shift+Up and Shift+Down as an alias on the Deck;
- **Alt+Up, Alt+Down, Alt+Home and Alt+End move rows** in Cast, Converter and
  Capture.

The family menu-chords snapshot is regenerated
(`python -m quill.tools.family_chords_snapshot --write`) with every label
change.

**R4. One voice.** A hosted panel announces through the host's announcement
service, never a speech call of its own (GATE-BRAILLE). The host and the
panel must not both announce the same event: a track change inside Cast
would otherwise be spoken by Cast's now-playing line and by the panel. The
rule is that **the component announces results of its own keys, and the host
announces everything else.**

**R5. F1 and the gates follow the component.** Each panel's controls carry
inline `SetHelpText`, and each host's help catalogue includes the panel's
purpose text. Every host's help audit, `GATE-REACH`, the access-key check
(GATE-14) and the dialog inventory then see it. A panel reached only by a
registry is classified `dynamic` in the reachability snapshot, with its
reason.

**R6. One owner for the machine's media keys and Windows media controls.**
Player, Cast and Radio can all run at once, and only one can hold the
hardware media keys or appear in Windows' media flyout. The rule:
- **The app that last started playing owns them.** It releases them when it
  stops or pauses for more than a few minutes.
- With SMTC (Section 6.4) Windows already arbitrates this. With the existing
  key registration the apps must hand over, and a second app that is refused
  the keys says nothing until the listener presses one. Then it says which
  app has them.

**R7. Shared stores, one writer each.** Positions, bookmarks and note cues
are already shared stores that every app reads. Two processes playing the
same book could both write its position.
- The rule: **the app playing an item is the only one that writes its
  position**, with `write_json_atomic` as today; the others reload on focus.
- **Up Next is per app**: Player's queue is Player's. Cast and Radio send to
  it through the hand-over ("Send to QUILL Player's Up Next"). They do not
  write its file.

**R8. Effects and plugins are per host and off in Safe Mode everywhere.** An
effects chain set in Player does not change Cast's sound unless the listener
copies it (Effect Preset ▸ Save, then load it in Cast). `player.effect`
plugins load only in hosts that declare the `player` target. Safe Mode turns
them all off in any host.

**R9. QUILL Lite is never ahead of QUILL.** If QUILL Lite ever gains a player
surface, it uses these same shared panels, and QUILL reaches the same
commands in the same change (the QUILL Lite rule in CLAUDE.md).

**R10. Sound routing comes from the host.** The panel's earcons follow the
host's "App Sounds Play On" choice and sound scheme. Its audio follows the
host's output device, so a hosted player never surprises the listener with a
second device setting.

---

## 16. More for the listener: everyday tools a complete player gives

These are the everyday tools a listener expects from a complete player,
and Player 2.0 gives them. Most already exist somewhere in the family:
Cast, Studio and Converter have them for their own content. The work is to
reach them from Player through the shared code, not to build them a second
time.

Every item here was agreed on 15 December and ships in 2.0. Section 13
schedules them.

### 16.1 A skip amount you choose (2.0)

- **Ctrl+Left and Ctrl+Right skip by your skip amount.** These are QUILL
  Cast's skip keys, so one habit works in both players. The Winamp arrows
  stay fixed: Left and Right 5 seconds, Shift with them 30 seconds.
- **{ and } (Shift+[ and Shift+]) change the amount while listening**, through
  5, 10, 15 and 30 seconds; 1, 2, 5, 10, 15 and 30 minutes; and 1 hour. Each
  change says the new amount, for example "Skip 2 minutes".
- **The Rewind and Forward buttons** use the same amount.
- **The amount is remembered separately for books and for music.** A book
  wants minutes; a song wants seconds.
- **Chapters move to Ctrl+Alt+Left and Ctrl+Alt+Right**, Cast's chapter keys
  (Section 3.2). Page Up and Page Down stay previous and next track.

### 16.2 Time, said every way (2.0)

| Key | Says |
|---|---|
| T | Elapsed time, or remaining time; press again to swap (Winamp, already shipped) |
| Shift+T | The item's total length |
| Ctrl+Shift+T | How much is left **at the current speed**, and when the sleep timer ends. These are Cast's key and Cast's words |
| Enter on the Deck | Where Am I? Everything at once (Section 3.2) |

Every time is spoken as words ("1 hour 12 minutes at 1.5 times"), never read
as a clock face.

### 16.3 Volume and speed remembered for one item (2.0)

Player already remembers the volume for each book. This makes the choice
explicit and covers speed too. The Sound menu gains four commands, all in the
Command Palette:
- **Remember Volume for This Item** and **Forget Its Volume**;
- **Remember Speed for This Item** and **Forget Its Speed**.

Each says what it did. A remembered value shows in the Playlist's Status
column ("1.5x, volume 80") and in File Info. These are rarely used, so
following rule 9 they get keys after the chord gates, not short ones.

### 16.4 Resume only what is long (2.0)

- **One setting, "Treat items longer than [10] minutes as books"**, decides
  two things:
  - **Whether Player picks up where you left off.** Songs and short clips
    always start at the beginning; books, podcasts and lectures resume.
  - **What X does while playing** (Section 4.1). A short item restarts; a long
    one says "Already playing".
- An item with chapters, an M4B, or a DAISY or folder book always counts as a
  book, whatever its length.
- **The minimum is 10 minutes by default** and the listener can change it.
  Section 4.1's rule uses this same setting rather than a fixed length.

### 16.5 Editing tags (2.0)

- **Alt+3 (File Info) edits the tags**, as Winamp's File Info did:
  - Title, Artist, Album, Album artist, Track number, Year, Genre and Comment;
  - for MP3, M4A, FLAC, Ogg and Opus.

  Each field is a labelled text box with its own access letter and inline F1
  help.
- **Batch editing:** select several items in the Playlist, then press
  **Ctrl+Shift+E**, QUILL Studio's Edit Tags key. One dialog opens; each field
  has an "Apply to all selected" choice, and a field left alone is not
  changed.
- **The file being played can be edited.** If Windows will not let Player
  replace the open file, the change is written to a copy and swapped in at
  the next pause or track change. Player says so: "Tags saved. They will be
  written when this track stops."
- **The code is shared:** it reuses Converter's Edit Tags (`converter_actions`)
  and Studio's tag writer, moved into a shared core module in the same change
  if needed. It does not become a third tag editor.

### 16.6 Chapters written into the file (2.0)

Player reads chapters today. In 2.0 it writes them too, so every other player
sees them. **Almost all of this already exists in the family**; the new part
is a Winamp-style way to work it from the keyboard.

**What it reuses:**
- **Studio's Chapter Workbench** (`quill/ui/audio_studio/chapter_workbench*.py`)
  already edits, saves and finds chapters. Its edit and save logic moves into
  a shared core module so that Player and Studio call the same code. Studio
  keeps its Workbench window unchanged.
- **The in-place save pattern** of `chapter_workbench_save.py`. Writing to the
  file playing means letting go of it first, so Player:
  1. releases the file;
  2. writes it;
  3. comes back at the same place, whether the write worked or not.
- **The writers that already exist:**
  - ffmpeg with a chapter-metadata file, remuxed without re-encoding (used
    today by `quill/core/audio/assemble.py` and `convert.py`), for M4B, M4A,
    MP4, MKA, and MP3 (ID3 chapter frames);
  - Vorbis chapter comments for Ogg, Opus and FLAC, and a CUE sheet for
    formats with no chapters of their own (`chapter_plan.place_chapters`).
- **The chapter finders:** Studio's Find Chapters in a Recording and Cast's
  transcript chapters, for "Write Suggested Chapters into the File".

**How it feels: the Chapters page works like Winamp's playlist editor**,
with chapters in place of songs:

| Key, on the Chapters page | Does | Says |
|---|---|---|
| Enter | Play from this chapter (the preview) | the chapter's name and time |
| Insert | Add a chapter at the current position, named "Chapter N", ready to rename | "Chapter 4 added at 12 minutes 3 seconds" |
| F2 | Rename it | the screen reader reads the edit box |
| Delete | Remove it | "Removed Chapter 4" |
| Alt+Up / Alt+Down | Move its start earlier or later by a quarter of a second. These are the family's "move" keys; here they move it in time | "12 minutes 2.75 seconds" |
| Alt+Page Up / Alt+Page Down | Move it by 5 seconds | the new time |
| Ctrl+Z / Ctrl+Y | Undo or redo the last chapter change | what was undone |
| Ctrl+S | Save the chapters into the file | "Saved 12 chapters into The Return.m4b. The original is in Backups." |

**Rules that keep the listener's files safe:**
- **Nothing is written until Ctrl+S.** Until then the changes are
  remembered, and the page says "Chapters (changed)". On closing, Player asks
  once whether to save.
- **A backup copy is made before the first write to a file,** in the
  Backups folder beside Player's data. Player says where it went.
- **Chapters from a CUE sheet or a DAISY book** stay in their own files; a
  DAISY book is never rewritten.
- **A format that cannot hold chapters gets a CUE sheet beside it,** and
  Player says so, as Studio does today.

### 16.7 Clips: keep a piece of what is playing (2.0)

**Built on Cast's clips** (`quill/core/podcasts/clips.py`: `ClipMarks`,
`nudge`, `ClipRender`, `ClipStore`) and Studio's sections
(`quill/core/audio/sections.py`). The pure parts move to a shared core module
so Cast and Player use one implementation. Cast's behaviour does not change.

- **[ marks the start and ] marks the end**, on the Deck, as Winamp-style
  single keys. Each mark says its time, for example "Start, 4 minutes
  10 seconds".
- **Alt+[ and Alt+]** nudge the start or the end by a quarter of a second,
  saying the new time (Cast's nudge).
- **P plays the clip** from mark to mark without saving it. P is free in the
  Winamp map.
- **Save the clip as a new file** with Cast's **Make Clip...
  (Ctrl+Alt+Shift+M)**. It is saved in the source's own format, copying the
  audio without re-encoding when the clip starts on a frame boundary, and
  otherwise re-encoding at the source's bit rate. Player says the file's name
  and where it went.
- **Clips... (Alt+Shift+C)**, Cast's key, lists the clips made from this file,
  to play, rename or delete them.
- **Adding a clip to the end of an existing file is not in 2.0.** Saving as a
  new file covers the need, and adding to a file changes one the listener
  already has. It can come in a later update if listeners ask for it.

### 16.8 Share what you are listening to (2.0)

**Share Now Playing...** writes a post for the listener to check and send:
- **The text:** a station and song, a podcast and episode, or an artist and
  title.
- **The link:** when the item is a podcast episode, a link to the exact
  position, using Cast's `share_links`.
- **The box can be edited**, and the account can be chosen. The post goes
  through QUILL Social or QUILL's Post to Mastodon.
- **Nothing is sent without the listener pressing Send.**
- **It ships as the fourth sample plugin** (`player.command`, Section 9.3), so
  it shows how a command plugin reaches the network. It gets its own row in
  the network egress audit.

### 16.9 More things to play (2.0)

- **Audio CDs, only if our libmpv build supports them as it stands:** Open
  Disc... lists each track with its number and length, and with CD-Text
  titles where the disc has them. If CD playback would need anything added
  to the build, CDs are left out; few computers have a CD drive now. The
  first build step checks this and records the answer here.
- **Files with several audio tracks**, such as a film with two languages or
  described audio: **Sound ▸ Audio Track** lists them by language and title,
  and Player remembers the choice for that file.
- **A URL on the clipboard:** Open Location (Ctrl+L) puts it in the box
  already, so Ctrl+L then Enter plays a link someone just sent.

### 16.10 A library of playlists (2.0)

- **File ▸ Playlists...** lists the listener's named playlists:
  - New (Ctrl+N), Rename (F2) and Delete;
  - Enter plays a playlist;
  - each one keeps its own play order: Sequential, Shuffle or Repeat.

  Playlists **save themselves** after every change.
- **Add Folder** asks once whether to include subfolders. Player says how many
  files it added, and names the skipped ones that it cannot play.
- **Paste files from Explorer:** copy files in Explorer, then press Ctrl+V in
  the Playlist or Up Next, and they are added after the focused row. Ctrl+V
  in a list therefore pastes, in this order:
  1. what you cut (Section 10.5);
  2. otherwise, files on the clipboard;
  3. otherwise it says "Nothing to paste".

### 16.11 Selecting several items by keyboard (2.0)

In the Playlist and Up Next:
- **Space** selects or unselects the focused row. Space plays and pauses only
  on the Deck. Anywhere, C pauses, as in Winamp.
- **Shift+arrows** select a range, and **Ctrl+A** selects all.
- **/ (slash)** says what is selected, for example "3 selected: The Storm,
  Arrival, Home".

Ctrl+Up and Ctrl+Down stay volume everywhere, as decided, so Space is the
selection key rather than Windows' Ctrl+arrow and Ctrl+Space pattern.

### 16.12 Global keys for any command (2.0)

Section 4.4's global keys are a starting set, not the whole list:
- **Preferences ▸ Global Keys** lists every Player command, and the listener
  can make any of them global. Two are written into the guide as good
  choices: **Say What's Playing** and **Resume the Last Item**.
- They are off until chosen, each has a Test button, and a key another
  program holds is named before it is saved.
- They use the family's `GlobalHotkeysMixin`, which Cast and Radio already
  use.
- The family's 11-command global-key allowlist grows to include Player's
  commands, each listed with its reason, as the allowlist requires.

### Not in Player, on purpose (decided 15 December)

The same suites often put these next to their player. In QUILL they belong
elsewhere:
- **recording the microphone or the computer's own sound** (QUILL Capture);
- **a mixer for Windows sound devices and other apps' volumes**;
- **a one-key clip board**;
- **radio presets** (Quill Radio).

---

## 17. Sources

- Winamp's keys: checked against published Winamp keyboard references. The
  keys marked "Verify" in Section 4 are confirmed against the Winamp 5.9 help
  file before the user guide is written.
- The code: `quill/apps/player*.py`, `quill/ui/media/winamp_mixin.py`,
  `quill/ui/radio/winamp_keys.py`, `quill/core/media/dsp.py`,
  `quill/core/media/engine.py`, `quill/core/radio/play_queue.py`,
  `quill/ui/app_shell.py` (tray and media keys),
  `quill/core/schemas/extension.json` (Quillins),
  `quill/quillins_bundled/studio-normalizer` (the effect-plugin precedent).
- Player's PRD and user guide: `standalone/player/docs/prd.md`, `standalone/player/docs/userguide.md`.
- Startup numbers: `python -X importtime -c "import quill.apps.player"`, on
  15 December 2026, on this machine.
