# QUILL Player — Product Requirements Document (PRD)

Version 1.0.0. Use Help > About QUILL Player to identify the build. This
document describes QUILL Player 1.0.0 as built. Where the original design
below differs from what was built, the "as built" sections (9.0, 9.0a, 9.0b,
10.1 and 19) are the authority; anything not in this version is labelled
**Not in 1.0** where it appears (sections 9.10 and 18 are future work).

**Renamed in 1.0.0.** QUILL Media Player is **QUILL Player** from version
1.0.0. The ids underneath keep the old name on purpose: the installer's
AppId, the data folder and settings keys, the IPC slot `player`, the keymap app
id and the update-feed app id. Section 9.0 is the 1.0 window, keys and menus,
and supersedes 9.1 to 9.3 where they differ.

**Distribution licensing:** QUILL Player has its own installer and portable
zip. The installer installs the shared QuillVille Runtime, which
includes PyMuPDF 1.28.2 under AGPL-3.0 through GLOW; the player does not expose
GLOW, and the portable zip does not carry it. libmpv, which both downloads
bundle, is GPL. The exact source of every GPL, LGPL or AGPL part is published
with each release.

**Product:** QUILL Player (in-QUILL feature **and** the standalone
`QUILL Player` app — see Section 9.11)
**Status:** Current authority for QUILL Player 1.0.0. Phases 1 to 5 of
section 16 are built and are in 1.0; the changelog (`CHANGELOG.md`, beside
this document) lists every feature. Phase 6 is in part: the Book Library
(LibriVox), Audiobookshelf (File > Audiobookshelf Library..., Alt+Shift+K) and
folders opened as books are built; the cross-source shelves are **Not in
1.0**. Phase 7 (protected BARD playback) waits on the BARD 2.0 contract and is
**Not in 1.0**; protected BARD content is refused. Section 9.0a records the
Winamp screen reader keys, the 18 sound effects and the fixes that came with
them; section 9.0b records the VST3 plugins.
**Owners:** Community Access
**Related:** `bard.md` (BARD 2.0 integration + Secrets/Token Manager); the user
guide alongside this PRD (`userguide.md`)
**Scope:** One rich, accessible media and audiobook player inside the QUILL
ecosystem — for local files, the QUILL library sources, podcasts, and BARD Digital
Talking Books (see `bard.md` Part A, Service 3).

> **Design stance:** This is not a new player built from scratch. QUILL already has
> a mature, shared audio stack (engine layer, transport panel, chapter engine,
> resume store, audiobook library). This spec **unifies and elevates** that stack
> into one first-class Media Player, reuses every existing module by name, and adds
> only what is genuinely missing: a multi-band equalizer and DSP chain, silence
> trimming, DAISY audio navigation, unified cross-source library, and richer
> bookmarks. Inspiration for the feature bar is drawn from BookPlayer (iOS), adapted
> to a keyboard-and-screen-reader-first desktop experience.

---

## 1. Principles

1. **Accessibility is the product, not a layer.** Every control is keyboard-operable
   and screen-reader- and braille-announced. Nothing is mouse-only. This audience
   lives in NVDA/JAWS and a braille display; a beautiful player they cannot drive is
   worthless. Accessibility is specified first (Section 8), not bolted on.
2. **Reuse the existing stack.** Playback goes through the shared engine in
   `quill/ui/audio/`; transport and chapters reuse the Audio Studio `PlayerPanel`;
   chapters/M4B/ID3 reuse `quill/core/speech/`; resume and per-book state reuse
   `quill/core/speech/listening_positions.py` and `quill/core/audio_studio/`.
3. **One player, many sources.** Local files, QUILL library downloads, podcasts, and
   BARD titles all play in the same player with the same controls and the same
   library shelves.
4. **QUILL UX flavor.** Lives as a `main_frame_*` mixin, opens through
   `_show_modal_dialog` (GATE-16), obeys the keymap/command registry, announces
   through `quill.core.announce`, and persists via atomic JSON in `app_data_dir()`.
5. **Cross-platform, honest about it.** Windows and macOS. Rich DSP depends on the
   libmpv backend; the built-in `wx.media` backend degrades gracefully with an
   announced reason (Section 12).
6. **Robust.** Large audiobooks, flaky files, and long listening sessions
   are the normal case — resume, integrity, and stability are first-order concerns.
   Zero-gap joins between tracks are a goal, met in 1.0 only with plugins on
   (Section 7.15).

---

## 2. What already exists (the reuse map)

The player is assembled from these existing modules. New work is called out in
Section 3.

| Concern | Reuse |
| --- | --- |
| Playback engine | `quill/ui/audio/audio_engine.py` — `AudioEngine` protocol, `WxMediaEngine` (default, `wx.media`), `create_engine()` / `preferred_backend()` |
| Rich backend | `quill/ui/audio/mpv_engine.py` — `MpvAudioEngine` (libmpv, exact seek, `scaletempo`; it loads each track fresh, so joins are gapless only through the plugin helper, Section 7.15) |
| Transport UI | `quill/ui/audio_studio/player_panel.py` — `PlayerPanel` (play/pause/stop, prev/next chapter, rewind/forward, position slider, volume/mute, speed, "Where am I?") |
| Player host | `quill/ui/audio_studio/chapter_workbench.py` — ties panel + library + resume; `open_book_in_workbench(frame, path)` |
| Chapters (ID3/M4B) | `quill/core/speech/chapters.py` (CHAP/CTOC via `mutagen`), `quill/core/speech/audiobook.py` (`read_m4b_chapters`, ffprobe), `quill/core/speech/chapter_io.py` (Audacity/CUE/CSV/Podcasting-2.0 import/export) |
| Resume position | `quill/core/speech/listening_positions.py` (keyed by `path\|size`, capped) |
| Per-book prefs | `quill/core/audio_studio/book_prefs.py` (volume/mute, extend for speed/EQ) |
| Audiobook library | `quill/core/audio_studio/library.py` — `BookEntry`, Favorites / In Progress / Recently Played / Inbox views |
| Play queue | `quill/core/audio_studio/play_queue.py` |
| Sleep timer | `quill/core/audio_studio/sleep_timer.py` (`SleepTimerWatcher`) |
| Playlists (M3U/PLS) | `quill/core/radio/playlist_import.py` / `playlist_export.py` / `m3u_catalog.py`, `quill/core/podcasts/playlists.py` |
| Bookmarks / time-points | `quill/core/bookmarks.py`; Beacon `Location.media_start_ms`, `MediaChapter` (`quill/apps/beacon/model.py`) |
| Background work | `quill/stability/task_manager.py` (`TaskManager`) + `quill/stability/wx_dispatch.py` (`call_ui_safely`) |
| Announcements | `quill/core/announce/` (`AnnouncementService`, sinks) + `quill/platform/windows/prism_bridge.py` (`AnnouncementEngine`) |
| Earcons | `quill/ui/companion_cues.py` (`post_cue`), `quill/core/sound_events.py`, `quill/core/speech/earcon.py` |
| Library sources | `quill/core/library/` (Book model, providers) for downloadable audio; BARD via `bard.md` |

---

## 3. What is genuinely new

Only these are net-new; everything else is composition of Section 2.

1. **DSP chain** — multi-band **equalizer**, **volume boost / normalization**, and
   **skip-silence** (libmpv audio filters; Section 7.4–7.6).
2. **DAISY audio navigation** — navigate DAISY Digital Talking Books by level,
   heading, and page (no DAISY *audio* player exists today). Required for BARD audio.
3. **Unified Media Library** — one library surface spanning local files, QUILL
   library downloads, podcasts, and BARD, layered over `audio_studio/library.py`.
4. **Rich bookmarks** — named, note-bearing time-point bookmarks with a navigable
   list and export, generalizing `bookmarks.py` + Beacon time-points.
5. **The Media Player shell** — a `MediaPlayerMixin` + a full player window and a
   persistent **mini-player**, plus global media-key handling.
6. **OS Now Playing integration** — Windows SMTC and macOS Now Playing / remote
   command center (Section 7.13).

---

## 4. Architecture

```
                 +-------------------------------------------+
   UI layer      |  MediaPlayerMixin (main_frame_media.py)   |
                 |  MediaPlayerWindow / MiniPlayer (wx)      |
                 |  PlayerPanel (reused) + DSP panel (new)   |
                 +---------------------+---------------------+
                                       | UI thread only
                 +---------------------v---------------------+
   Controller    |  MediaController (quill/core/media/)      |
                 |  transport, queue, chapters, position,    |
                 |  bookmarks, sleep, DSP settings           |
                 +----+-------------------+------------------+
                      |                   |
        +-------------v-----+   +---------v-------------------+
   Engine| AudioEngine proto|   | Domain services (core)      |
         | WxMediaEngine    |   | chapters / audiobook / DAISY|
         | MpvAudioEngine   |   | listening_positions /       |
         | (DSP-capable)    |   | library / play_queue /      |
         +------------------+   | bookmarks / sleep_timer     |
                                +-----------------------------+
        Background: TaskManager + wx_dispatch (probe, scan, download)
        Announce:   quill.core.announce -> prism_bridge (speech+braille)
```

- **`quill/core/media/` (new, wx-free, strict-typed):** the `MediaController` and
  the DSP/DAISY/bookmark domain logic — pure, unit-testable, in `mypy` scope.
- **`quill/ui/media/` (new):** the wx shell — player window, mini-player, DSP panel —
  built on the reused `PlayerPanel`.
- The engine stays behind the existing `AudioEngine` protocol; the controller never
  imports wx and never touches the OS directly.

---

## 5. Sources and formats

**Sources:** local files/folders; QUILL library downloads (`quill/core/library/`);
podcasts (Cast); BARD Digital Talking Books (`bard.md`); imported playlists.

**Container/codec support** (via the engine; probe with ffprobe/`mutagen`):

- **Audiobook:** M4B, M4A (chaptered), MP3 (ID3 CHAP/CTOC).
- **Audio:** AAC, Ogg/Opus, FLAC, WAV, and other libmpv-supported codecs.
- **Packaged books:** DAISY 2.02/3 talking books (`.zip`), including BARD titles.
- **Playlists:** M3U / M3U8 / PLS import and export.
- **Archives:** `.zip` of audio auto-expanded into an ordered playlist (BookPlayer
  parity).

Every result/track carries an explicit **format** and **source** so the player can
announce "M4B audiobook, 11 hours, 14 chapters" before playback.

---

## 6. The `MediaController` (core API)

```python
class MediaController:
    # lifecycle
    def load(self, item: MediaItem, *, resume: bool = True) -> None: ...
    def play(self) -> None: ...
    def pause(self) -> None: ...
    def toggle(self) -> None: ...
    def stop(self) -> None: ...

    # transport
    def seek_to(self, ms: int) -> None: ...
    def skip(self, delta_ms: int) -> None: ...              # +/- interval
    def smart_rewind(self) -> None: ...                     # elapsed-aware rewind
    def next_chapter(self) -> None: ...
    def prev_chapter(self) -> None: ...
    def go_to_chapter(self, index: int) -> None: ...

    # rate / audio
    def set_speed(self, rate: float) -> None: ...           # 0.25 to the Fastest speed, pitch-preserving
    def set_volume(self, pct: int) -> None: ...
    def set_boost(self, db: float) -> None: ...             # gain / normalization
    def set_equalizer(self, eq: Equalizer) -> None: ...
    def set_skip_silence(self, on: bool) -> None: ...

    # bookmarks / position
    def add_bookmark(self, note: str = "") -> Bookmark: ...
    def bookmarks(self) -> list[Bookmark]: ...
    def resume_ms(self) -> int: ...

    # queue
    def queue(self) -> PlayQueue: ...
    def play_next(self) -> None: ...

    # state / events
    def state(self) -> PlayerState: ...
    def subscribe(self, listener) -> Unsubscribe: ...       # UI updates via events
```

`MediaItem` is source-agnostic (`local` / `library` / `podcast` / `bard` / `daisy`)
and carries title, source, path-or-url, format, chapters, duration, and a resume key.
All state changes emit events the UI marshals to the main thread with `call_ui_safely`.

---

## 7. Feature specification

### 7.1 Transport
Play/pause (single toggle), stop, and configurable **skip intervals** (default −15 s /
+30 s; per-book override). Prev/next **chapter**, jump to chapter start, jump to book
start. Position slider that **speaks human time** ("2 hours 14 minutes of 11 hours").
Media-key and headset-button support (Section 7.13).

### 7.2 Smart rewind
On resume after a pause, automatically rewind a small amount that grows with how long
you were away (BookPlayer parity) — so you re-enter with context. Amount is
configurable and can be disabled.

### 7.3 Speed control
Global and **per-book** playback speed on the family's one scale
(`quill/core/media/speed_scale.py`): 0.25× to 5× by default, listed in quarter
steps (twenty speeds), and up to the family's **Fastest speed** (any value up to
100×, libmpv's own limit) in whole numbers above 5×. **Pitch preserving** via
libmpv `scaletempo2`; when the Fastest speed passes libmpv's own 8× ceiling the
engine names the filter with `max-speed` set to the Fastest speed, so a high speed
is never silent. The keys move by the family's Speed Steps (quarter, fine 0.05, a
step of one's own, or a percentage of the current speed;
`quill/core/media/speed_prefs.py`), and Set Speed takes a number or a formula
read by the Calculator's safe evaluator. On the `wx.media` and Media Foundation
fallbacks speed stops at 4×, and the player says so. Speed is remembered per book
in `book_prefs`.

### 7.4 Volume, boost, and normalization
Master volume, mute, and **per-book volume** (reuse `book_prefs`). **Volume boost**
and loudness **normalization** for quiet recordings via libmpv `dynaudnorm` /
`loudnorm`. Boost is expressed in dB with a safe ceiling and clipping guard.
**Since built (9.0a):** a default volume (Set Default Volume, Ctrl+Alt+Shift+Home;
Return to Default Volume, Ctrl+0), volume presets, balance and mono, and Restore
Sound Defaults (Ctrl+Alt+Shift+0).

### 7.5 Equalizer (new)
A multi-band **graphic EQ** (10 bands, ±12 dB) implemented via the libmpv
`anequalizer`/`equalizer` audio filter. Ships **presets** (Flat, Speech/Voice,
Bass Boost, Treble Boost, Night, Podcast) plus user presets. EQ is applied live,
stored globally and optionally **per-book**. Fully keyboard-operable: each band is a
labeled slider with value announced in dB; presets are a combobox. When the active
backend cannot do EQ (`wx.media`), the EQ controls are disabled with an announced,
explained reason and a one-key offer to enable the mpv backend.
**Since built (9.0a):** 39 presets in groups, bands named and spoken in words, the
equalizer keys of the Audio page, and the equalizer as one stage of the
sound-effects chain.

### 7.6 Skip silence (new)
Optional **silence trimming** (BookPlayer "Smart Speed" analog) via libmpv
`silenceremove`, shortening long gaps. Announced when toggled; off by default.

### 7.7 Chapters and markers
Read chapters from ID3 **CHAP/CTOC**, **M4B** atoms, **Podcasting 2.0** JSON, and
**DAISY** navigation (Section 7.8) — all via `quill/core/speech/chapters.py`,
`audiobook.py`, and `chapter_io.py`. A navigable **chapter list** (arrow to move,
Enter to jump) announces title + time; entering a new chapter during playback is
announced (and optionally earconed). Import/export chapters (Audacity labels, CUE,
CSV, chapters.json).

### 7.8 DAISY audio navigation (new)
For DAISY talking books (including BARD audio), navigate by **level/heading**,
**page**, and **phrase**, driven by the DAISY navigation control file. Exposes the
DAISY structure as the player's chapter/heading tree so the same list-and-jump UI
works. This is the one net-new engine-adjacent component and is required for `bard.md`
Service 3.

### 7.9 Bookmarks and notes (new/generalized)
Named, note-bearing **time-point bookmarks**: add at the current position (one key),
optional spoken/typed note, a navigable **bookmark list** (jump on Enter), rename,
delete, and **export**. Built over `quill/core/bookmarks.py` and the Beacon
time-point model. Auto-bookmark on sleep-timer stop so you never lose your place.

### 7.9a Note cues: hearing a note when you reach it (in 1.0)
A note anchored to 14:32 is only half a feature if the only way to meet it again
is to open a list. When playback crosses a bookmark that **has a note**, the note
is spoken. On by default under **Bookmarks > Read My Notes Aloud as I Reach Them**;
writing the note is the opt-in.

The rule lives in `quill/core/media/note_cues.py` (wx-free) and the wiring in
`quill/ui/media/note_cue_actions.py` (`NoteCuesMixin`, riding the Player's
existing one-second status tick rather than adding a timer of its own).

What makes it a feature rather than an irritation is everything it refuses to
say. A naive "any mark between the last position and this one" is correct during
playback and wrong everywhere else, so three rules are explicit and tested:

- **A seek is not listening.** A jump larger than 2 seconds between position
  reports is a scrubber drag, not playback; dragging across an hour must not read
  out every note it passed. (The player reports about once a second, so 2 seconds
  absorbs a dropped tick without ever mistaking a seek for listening.)
- **Backwards and stationary announce nothing**, which covers skipping back over
  a note you just heard, and pausing -- where position reports keep arriving and
  a range check would announce the same note forever.
- **The interval is half-open at the start and closed at the end**
  (`previous < position <= current`), so each note fires exactly once and one
  landing on the tick is not missed.

Bookmarks with no note are skipped: a plain bookmark is a place to jump to.
Labels are spoken first when present; otherwise the note is prefixed "Note:", so
a sentence spoken over an audiobook is never heard as part of the book. No
timestamp is spoken -- the listener is at that moment, and a spoken `14:32` is
ambiguous where the written form is not (rule A-8).

The anchor -- where playback was a tick ago -- is *reset* rather than updated
whenever it would otherwise mislead: when a book opens, when there is no book,
and when the toggle is switched back on mid-book. Every failure mode of this
feature is a stale anchor, and they all sound identical from the listener's
side: a note read out for audio they never listened through.

### 7.10 Resume / listening position
Every book remembers its exact position via `listening_positions.py` (keyed by
`path|size`), restored on load. "Mark as finished" and progress percentage per book
(reuse library `record_play`). **Not in 1.0:** optional server-side position sync
for BARD titles when the API supports it (`bard.md` A.6). An Audiobookshelf book
resumes from the server's place and reports its place back (Section 19).

### 7.10a Position identity and sync-readiness (in 1.0)
A listening position is keyed by the media's **contents** -- size plus a digest of
its first and last 64 KB -- never by its absolute path. A path key is only
meaningful on the machine that wrote it, so it cannot survive a move, a rename, or
a second computer; the content key survives all three and is identical across
operating systems. Cost is two seeks, not a full scan.

The record carries `position_ms`, `updated_at` (UTC), `duration_ms` and a
human-readable `label`. **Merging is last-write-wins on `updated_at`, never
"keep the furthest position"**: a listener who deliberately jumped back to
re-hear something must not have that undone by a sync from a device that stopped
later in the file. A disagreement beyond five minutes is surfaced as a
reviewable conflict rather than silently resolved.

`PositionStore` satisfies the QuillSync `RecordStore` protocol and
`merge_positions` its `MergeFn`, and both act on the same file the players read --
so a position arriving from another device is immediately the one that resumes.
In 1.0 the transport is a file the listener carries: File > Bookmarks & Sync >
Export Sync Bundle... (Ctrl+Alt+S) and Import Sync Bundle... (Ctrl+Alt+I)
(`quill/core/sync/places_interchange.py`). **Not in 1.0:** automatic sync of
positions and bookmarks between computers.
Positions are classified **content**, not cache: they are the least reproducible
data in the media stack (`quill/core/media/positions.py`).

### 7.11 Sleep timer
Duration-based or **end-of-chapter** sleep, with a **fade-out** and an auto-bookmark
at stop. Reuse `SleepTimerWatcher`; host marshals the fire callback via `wx.CallAfter`.
Announced countdown at intervals; extendable with one key ("still awake?").

### 7.12 Managed library (unified, new surface over existing store)
One **Media Library** over `audio_studio/library.py` with pinned views —
**Favorites**, **In Progress**, **Recently Played**, **Inbox** (recent files not yet
added) — plus **user folders** with automatic sequential playback (BookPlayer parity),
favorites, mark-finished, and search. Sources beyond local files (library downloads,
podcasts, BARD) appear as first-class entries with their source badge. All list
navigation is arrow-key + type-ahead; no drag-only operations (reorder is
combobox-add + Up/Down/Remove per the QUILL list-UI convention).

### 7.13 OS integration and Now Playing
Windows **System Media Transport Controls** (lock screen, hardware/media keys,
headset buttons) and macOS **Now Playing** / remote command center: title, chapter,
artwork, elapsed/remaining, and play/pause/skip/next-chapter commands. Global media
hotkeys work even when the player window isn't focused.

### 7.14 Playlists and queue
**In 1.0.0 (section 9.0):** the Playlist, with add, remove, move, sort,
randomise and multi-step undo; open M3U/M3U8/PLS/XSPF and save M3U8; Repeat (R),
Shuffle (S) and Stop After Current on Quill Radio's `PlayQueue` order rules; a folder
is a sequential playlist. Every key on Winamp's documented classic-skin list is
held to `quill/ui/media/winamp_classic_table.py` (`CLASSIC_KEYS`: same, alias,
different with its reason, or no Player equivalent), which the user guide prints
and `tests/unit/apps/test_player_winamp_classic.py` pins against the window.
Shift+V fades out and then stops (`fade_out_and_stop` in
`quill/ui/audio_studio/player_volume.py`: the engine's volume only, 30 steps on
a curve over `media_stop_fade_seconds`, 0.5 to 5 s, default 2; the slider, the
saved per-book level, never moves, and any engine transport or volume call ends
the fade and restores it). `media_fade_on_stop` makes plain V fade too (off).
Preferences > Winamp Keys (`quill/apps/player_winamp_switches.py`) gives
Winamp's way to the seven switchable differing keys, with one switch for all;
Undo moves to Alt+Backspace and Add Bookmark to Ctrl+Alt+B when their keys go
to Winamp, and their menu rows are relabelled. Every other differing row says
in the table why it cannot be switched. **Not in 1.0:** Up Next (a queue that plays before the
Playlist carries on), a Playlist kept across restarts, and `.zip` expanded to a
playlist.

### 7.14a Winamp classic-skin transport keys (in 1.0)
The classic main-window letters — `Z X C V B` for previous/play/pause/stop/next,
arrows to seek, `T` elapsed-or-remaining, `J` jump-to-track, `Ctrl+J` go-to-position,
`L` open — resolved through the **one shared map**
(`quill/ui/radio/winamp_keys.py`, wx-free) that Quill Radio's Recordings player and
QUILL Cast already use. The Media Player was the last holdout, and the surface a
Winamp user is most likely to reach for: an audiobook with a track list is a playlist
editor with a transport, which is exactly what the classic skin's main window was.
Adopting the shared map rather than writing a second one is the requirement — the
value of muscle memory is that it is not relearned per app, so the letters, the seek
steps, and the words spoken back must be identical across every surface.
`B`/`Z` step the track list, or by chapter for a single-file book; `Ctrl+J` reuses the
existing accessible Go to Position dialog rather than a second prompt. Letters are
never claimed while a text field has focus (`quill/ui/media/winamp_mixin.py`).

**1.0.0** completes the map for the Player alone, in a layer beside the shared one
(`resolve_player_action`), so Quill Radio and QUILL Cast hear no new keys: the
Deck's own keys, the numpad, Shift+L (open folder), Shift+T (total length),
Ctrl+L Open Location, Alt+L Book Library, Alt+3 File Info, Alt+E the Playlist and
Alt+G the effects. X restarts a playing item only when it is not a book; a book is
anything with chapters, an M4B, a DAISY book, a folder opened as a book, or longer
than a threshold the listener sets (10 minutes by default).

### 7.15 Gapless and crossfade
**Gapless, as built.** Zero-gap joins between tracks work only with plugins on
(Sound > Plugins > Use Plugins, Ctrl+Alt+Shift+U): the plugin helper is then the
audio engine and fills the end of one file with the start of the next in the same
10 ms block (Section 9.0b; `quill/apps/player_plugins_following.py`). Without
plugins, the libmpv engine starts each track fresh, so a short pause can be heard
between tracks; the `wx.media` and Windows Media fallbacks load tracks one after
another in the same way. The `media_gapless` default in `quill/core/media/config.py`
and the `gapless` flag in `quill/core/media/capabilities.py` change neither.
**Not in 1.0:** gapless joins on the libmpv engine without plugins.
**Crossfade (in 1.0).** Preferences, box **Crossfade**: Crossfade
between tracks (off by default), Crossfade length (4 seconds) and Crossfade when
I skip with B or Z too (off). On libmpv the next track starts on a second player
while the last seconds of the current one play, and both fade together on an
equal-power curve, with the sound effects on both (`quill/apps/player_crossfade.py`).
It never blends between the chapters of one file, at a sleep timer or at a stop
marker. Crossfade needs no plugins. On the Windows Media engine, which plays one
track at a time, it is a fade out and then a fade in. With plugins on, the helper
mixes the two tracks itself, ahead of the plugin chain, and Player's own crossfade
stands aside (Section 9.0b).

### 7.16 BARD protected playback
**Not in 1.0:** it waits on the BARD 2.0 contract, and protected BARD content is
refused until then. BARD Digital Talking Books play in this same player. Content protection is handled per
the **sanctioned** mechanism agreed with NLS (`bard.md` A.4/E): any per-title key is
obtained through the Token Manager / broker, held only in memory for playback, and
**no decrypted or unprotected copy is ever written to disk**. If the sanctioned path
is unavailable on a platform, the player says so rather than working around it.

---

## 8. Accessibility specification (first-class)

This section is normative, not aspirational.

- **Keyboard model.** Every function has a key; no chord is required for core
  transport. As built, the keys are the Winamp map and the menus of Section 9.0
  (Space play/pause and Enter Where am I? on the Deck, X C V Z B the transport,
  period and comma speed, Ctrl+B Add Bookmark, Alt+Shift+Z the sleep timer); the
  letters first proposed here (B bookmark, L chapters, K bookmarks, S sleep, `[`
  and `]` chapters) went to Winamp's meanings. A discoverable, remappable shortcut sheet via the keymap registry
  (`quill/core/feature_command_map.py`). **Not in 1.0:** a Keyboard Shortcuts
  editor for the Player; Help > Winamp Keys... (Ctrl+F1) and Help > Key Card
  (Alt+Shift+/) list the keys.
- **Screen-reader + braille announcements.** All state changes route through
  `quill.core.announce` → `prism_bridge.AnnouncementEngine` (NVDA/JAWS/Narrator/SAPI
  speech **and** braille). Announced events: load ("M4B, 11 h, 14 chapters"),
  play/pause/stop, chapter entry, speed/volume/EQ changes (with value), bookmark
  add/jump, sleep countdown, end of book.
- **Verbosity levels.** Minimal / Normal / Verbose, built in 1.0 under Preferences >
  Speech and Feedback. Every Player announcement is classified in one table
  (`quill/core/media/player_verbosity.py`); the three words come from the shared
  `quill/core/announce/levels.py`, which Beacon's announcer reads too. Minimal
  shortens and never silences, Verbose adds only facts the app knows, and failures
  and readouts asked for are the same at every level.
- **Earcons.** Distinct non-speech cues (`post_cue` / `sound_events`) for
  play/pause/bookmark/chapter/end, independently toggleable from speech.
- **"Where am I?"** One key speaks title, chapter, position, remaining, and speed.
- **Focus management.** Player window/mini-player open through `_show_modal_dialog`
  (GATE-16): focus lands on the primary control, is tracked, and returns to the editor
  on close. Lists expose correct accessible name/role/value (`set_accessible_name`).
- **No mouse-only affordances.** Sliders are keyboard-adjustable and announce values;
  the position bar is arrow-seekable; reordering never requires drag.
- **Self-voicing option.** Built in 1.0: Player's own voice
  (`quill/platform/windows/self_voice.py`, the family's SAPI fallback) speaks Only
  when no screen reader is running (the default), Always, or Never, with a chosen
  voice and rate, under Preferences > Speech and Feedback.
- **Visual accessibility.** Honors QUILL/OS high-contrast and dark mode; respects
  reduced-motion; large hit targets and scalable text for low-vision mouse users.

---

## 9. UX and where it lives

- **Entry points.** `Tools > Media Player`, the command palette, and a global hotkey.
  A `MediaPlayerMixin` in `quill/ui/main_frame_media.py` adds the commands. As built,
  QUILL's Tools > Media > Media Player... launches the standalone app
  (`quill/ui/main_frame_media_player.py`, Section 19), and in the Player File > Show
  and Hide Key... (Ctrl+Alt+Shift+H) sets the system-wide key that brings it back.
- **Two surfaces.** A full **Player Window** (Section 9.1) with a real menu bar, and a
  compact configurable **Mini-Player** (Section 9.4). Modal child dialogs launched from
  either (Open URL, EQ editor, bookmark note, preferences) go through `_show_modal_dialog`
  (GATE-16).
- **Status bar.** Reuses the audio-studio status-bar pattern for at-a-glance state.
- **Continuity.** Closing the window keeps audio playing via the controller; reopening
  reattaches. One playback session app-wide (no double audio), consistent with the
  radio single-controller lesson.

### 9.0 QUILL Player 1.0: the Deck, the Playlist and the menus (in 1.0)

**The Deck** (`quill/ui/media/player_deck.py`) is one focusable window that is the
player. It exposes a slider role through `wx.Accessible`: its name is the item (and
the chapter), its value the spoken place and state, its description its F1 help. It
redraws silently: no accessibility event is raised as the clock moves, so the reader
never chatters. A native `wx.Slider` was rejected because its value-change events
would be spoken every second. Focus opens on the Deck once something is open. Its
keys: Up/Down volume (the one place they are), Space play/pause, Enter Where am I?,
Home/End start and the last 10 seconds, Page Up/Page Down track, the top-row digits
0 to 90 percent, Ctrl+Alt+Left/Right chapter.

**The Playlist** (`quill/ui/media/playlist_view.py`, rules in
`quill/core/media/player_playlist.py`) follows the Deck in the Tab order (Up Next,
which would follow it, is **Not in 1.0**). Columns: number, title, length, status. Every edit says one short
thing and leaves an undo step; a move says only the new place and the neighbour
above, because the reader already reads the focused row (GATE-13).

**The menu bar** is File, View, Play, Bookmarks, Playlist, Sound, AI, Help and
Window, by how often a listener reaches for each (an earlier design had File, Play,
Sound, Playlist, Navigation, View). Navigation's rows moved without changing a
key: chapters, Go to Position and Back to Where I Was to Play, the bookmark
rows to Bookmarks, Go to the Deck and the status bar to View. Every row shows
its key. The bare Winamp letters are menu accelerators, which is safe only
because the main window has no editable text field; a test holds that. The
read-only lines (Now Playing) pass the letters on too.

**The window opens minimal**: the Deck, the transport row and Now
Playing. The Playlist (View > Playlist, Alt+E) and the tabs (View > Tabs
(Chapters, Bookmarks and Audio), Ctrl+Alt+T) are off until shown, and the choice
is remembered (`quill/apps/player_layout.py`). A held seek key is coalesced into
a few seeks and one announcement (`quill/ui/media/seek_coalescer.py`), and the
position slider is a timeline: Home is the start and End the end under either
slider layout. Arrows, Home, End, digits, Space, Enter and the numpad cannot be menu
accelerators without taking keys from lists and trees, so they stay in the key hook
and **Help > Winamp Keys...** (Ctrl+F1) lists them, built from the map itself.

**Speed** uses the family's scale and Speed Steps through the shared code: Ctrl+Shift+Up/Down
and period/comma anywhere, Shift+Up/Down and Backspace on the Deck, and Set Speed...
(Ctrl+Alt+Shift+Up) through `quill.ui.speed_prefs.ask_speed`. A speed between the quarter
steps is kept exactly and added to the Speed choice (`PlayerSpeedMixin.play_at`).

**Not in 1.0:** Up Next and Q/Shift+Q; the clip keys and skip-amount keys;
Ctrl+Shift+T as Winamp uses it (it is Always on Top); per-item speed; a Recent
submenu; the resume half of the book threshold; keeping the Playlist across
restarts; tag editing. Built in 1.0 after all, and described elsewhere: the
Shift+V fade and per-item effects (9.0a), plugins on Sound > Plugins (9.0b), and the
keyboard's media keys, which drive the Player from anywhere, the tray included
(Preferences > Keyboard; `quill/apps/player_media_keys.py`).

**Also in 1.0.**

- **The tray.** The tray menu starts with what is playing, state first (also the
  tooltip), then Play or Pause, Stop, Next Track, Previous Track, Faster, Slower
  and Mute or Unmute, each showing its window key. A row runs just after the menu
  closes, or brings an open Player dialog forward.
- **Verbosity, Player's own voice and the braille status line** (Section 8 and
  9.7): Preferences > Speech and Feedback; View > Braille Status Line (Ctrl+F6)
  shows the line on demand.
- **Fastest Speed**: the speed keys, Set Speed... and the Speed choice reach the
  family's Fastest Speed (Section 7.3).
- **Audiobookshelf** (File > Audiobookshelf Library..., Alt+Shift+K, the key Quill
  Radio gives its own Audiobookshelf row): books from the listener's own server,
  with chapters, speed, the sleep timer, local bookmarks and resume, through the
  one connection Quill Radio shares (`quill/core/audiobookshelf`,
  `quill/ui/audiobookshelf_*.py`, `quill/apps/player_audiobookshelf.py`). The place
  is reported to the server as it plays. Podcasts on the server are **Not in 1.0**.
- **The installer** offers "Create a desktop icon" (unchecked on a first install;
  on an upgrade checked when the icon is already there) and "Launch QUILL Player
  now" when setup finishes, as native check boxes a screen reader reads correctly
  (`installer/desktop-and-launch.isi`, shared by every family installer).

### 9.0a The Winamp screen reader keys, the sound effects and the playback fixes (in 1.0)

Listed in the changelog under 1.0.0. The keys come from the screen reader scripts written for Winamp: Freedom
Scientific's JAWS scripts, NVDA's Winamp support and the NVDA Extended Winamp
add-on. Only their key maps, descriptions and spoken messages were read; no
script code was copied. JAWS loads those scripts only for Winamp itself, so the
Player provides the features on its own.

**Rules for everything in this section.**

- **Family where it applies.** A key goes in the shared map when the command
  makes sense in Quill Radio's Recordings player and QUILL Cast's Now Playing
  too: the time readouts, the play-order readout, the title, the volume
  presets, Jump By, end review, Night mode and Effects off. It stays
  Player-only when the command exists only here: the stop marker, the
  equalizer keys, Remember Sound and Sound Presets.
- **The command that has a key keeps it (family rule 2).** In Cast, Alt+Shift+T,
  R and S are transcript keys and Ctrl+Alt+Comma is Settings for This Podcast;
  in Radio, Alt+Shift+S is Show Hidden and Alt+Shift+4 is Scan Band. So the
  family readouts are on Alt+Shift and a digit, and the JAWS Winamp keys are
  aliases in the Player alone.
- **Chapters keep their keys.** Ctrl+Alt+Left and Right stay the chapter keys,
  and Alt+C and Alt+X stay reserved for the chapter buttons; a test holds that
  no new key takes them. Anything that acts on "the end" (end review, the stop
  marker, the sleep timer) says whether it means the chapter or the track, and
  behaves correctly on a chaptered audiobook.
- **Every new key** has a row in `quill/ui/media/winamp_classic_table.py` where
  it applies, a line in the user guide and the generated keyboard reference, F1
  help, and passes the menu-accelerator and access-key gates.
- **What is spoken.** A key pressed away from the control answers briefly; the
  control itself says nothing the screen reader already says (GATE-13). Each
  kind of answer can be turned off under Preferences > **What the keys say**,
  and braille follows the same choices.

**The Winamp screen reader keys.**

| Key | What it does |
| --- | --- |
| Alt+Shift+1, 2, 3 (Player aliases Alt+Shift+T and R; Shift+T) | The time elapsed, the time left and the length, whatever T shows |
| Alt+Shift+5 (Player alias Alt+Shift+S) | Shuffle, repeat, stop after this track, the stop marker, the sleep timer and the volume; changes nothing. Only the Player mentions the sleep timer, because Radio's and Cast's own timers cannot be read by the shared readout |
| Alt+Shift+6 | The title, and which track of the Playlist it is |
| B, Z, the next track starting by itself, Where am I | "Bravo, track 2 of 12"; Where am I adds the volume |
| Ctrl+Alt+Down | Go to the playing track in the Playlist |
| Shift+R | Play the last 10 seconds of the chapter you are in, or of the track without chapters, and say which; never crosses into the chapter before. Preferences sets the length, 5 seconds to a minute |
| Alt+Shift+J, Alt+J | Jump By an amount typed as +5:00, -30 or back 2:30, and make the same jump again. Go to Position (Ctrl+G or Ctrl+J) takes amounts too, and says the length and the place as it opens |
| Ctrl+V on another Playlist row | A stop marker: playback stops when that track ends; Ctrl+V again clears it. After any stop, F12 or X continues with the next track |
| Alt+Shift+7, 8, 9 (Player aliases Ctrl+Alt+Comma, Period and Slash) | Volume 33, 66 and 100 percent. Home and End on a Volume slider are 0 and 100 percent |
| Sound > Balance | Ctrl+Alt+Shift+Left and Right move 10 percent, Ctrl+Alt+Shift+Page Up and Page Down 1 percent, Ctrl+Alt+Shift+Down centres; Ctrl+Alt+Shift+M is Mono. The Audio page has a Balance slider read in words ("20 percent left") and a Mono check box. A recording that is already mono is reported. Both are kept |
| N, Backquote, Shift+Backquote (Audio page) | Equalizer off and on, keeping the bands; Volume boost up and down, Winamp's preamp |
| Ctrl+Shift+E | Say Equalizer and Effects: the preset, every band, the balance, Mono and every effect that is on, in chain order, from anywhere |
| Alt+3 | File Info, with the bit rate, sample rate and channels |
| Alt+Shift+Z | The sleep timer: 15, 30, 45, 60 or 90 minutes, Custom Minutes, End of this chapter (refused in words without chapters) and End of this track. It fades out and then pauses, so the place is kept; the status bar shows the minutes left |
| Ctrl+H | Play History: the last fifty items, newest first. Enter resumes one where it was left; Delete and Clear History remove rows |
| Ctrl+Alt+Shift+I, Alt+Shift+Delete | Import Bookmarks from a File; Remove All Bookmarks for This Item, which asks first with No as the default |

Shift+V fades out and stops (2 seconds by default, half a second to 5 in
Preferences), and **Plain V fades out too** makes V fade as well.

**Not adopted from the scripts:** window show and hide readouts and "which
windows are open" (the Player has one window, which the screen reader
announces); playlist to HTML (M3U8 is enough); the alarm and the Window-Eyes
command layer, which would duplicate the sleep timer and the menus. **Optional,
Not in 1.0:** Shift+R cycling through review lengths, and a key that opens the
Playlist on the playing row (Ctrl+Alt+Down already goes there).

**The sound effects.** Eighteen effects, defined in
`quill/core/media/sound_effects.py` and sent to libmpv as one `lavfi` graph.
Every effect is a named control whose steps are words (Off, Light, Medium,
Strong) on an **Effects** page after the Audio page; the numbers behind each
word, and the chain playing now, are on an **Advanced** page. On an engine that
cannot run filters, each effect says it needs the libmpv engine rather than
silently doing nothing.

1. **Even loudness between tracks:** Off, ReplayGain track, ReplayGain album or
   Measure; a track with no ReplayGain tags is measured.
2. **Compressor:** Off, Light, Medium or Strong.
3. **Night mode:** strong compression and a limiter, on Shift+N, which says
   "Night mode on" or "Night mode off".
4. **Automatic limiter:** on by itself whenever Volume boost, an equalizer
   band, the Bass enhancer or Voice clarity raises the sound by 3 dB or more.
5. **Voice clarity:** a low cut, a presence lift and gentle compression, as one
   switch, separate from the Dialogue boost preset.
6. **Hiss and noise reduction:** Off, Light or Strong.
7. **De-esser:** Off, Light or Strong.
8. **Low-cut** for hum and rumble: Off, Light or Strong.
9. **Crossfeed for headphones:** Off, Light or Strong.
10. **Stereo width:** from mono to wide, beside Mono.
11. **Swap left and right.**
12. **Vocal reduction:** works on many studio songs, not all, and its help
    says so.
13. **Pitch:** 6 semitones up or down, keeping the speed.
14. **Bass enhancer:** Off, Light or Strong, separate from the equalizer's
    bass bands.
15. **Remember Sound for This Item** (Ctrl+Alt+Shift+E): for a book, a podcast
    show or a folder, like Winamp's auto-load. "Your sound settings for this
    book loaded." is spoken only when a remembered setting actually loads.
16. **Effects off, to compare** (Alt+Shift+0): every effect set aside, saying
    "Effects off", and brought back unchanged with "Effects on".
17. **Say Equalizer and Effects** (Ctrl+Shift+E, renamed from Say Equalizer
    Settings): names every effect that is on, in the order applied.
18. **Sound Presets** (Ctrl+Alt+Shift+P): the whole sound setup saved under a
    name of the listener's own, not just the equalizer.

The chain order is fixed: loudness gain, low-cut, noise reduction, the
equalizer, bass enhancer, voice clarity, de-esser, compressor or Night mode,
pitch, stereo (width, crossfeed, swap, vocal reduction, balance and mono),
Volume boost, and the limiter, always last. All four keys are on **Sound >
Sound Effects**. Shift+N and Alt+Shift+0 are family keys
(`quill/ui/media/family_sound.py`): in Radio and Cast, Shift+N turns their
Sound Enhancements Night mode on or off and Alt+Shift+0 sets their Sound
Enhancements aside. Inside a player, Alt+Shift+0 is Effects off; in the editor
it stays Recent Documents. Ctrl+Alt+Shift+E and P are the Player's alone. Three
new switches were added under What the keys say. The Effects and Advanced pages
carry no access keys, because no letters were free (GATE-14). Fixed with them:
libmpv refused a bare `pan`, so turning on Balance or Mono silently
switched off the equalizer and every effect; the chain now reaches the engine
as one piece.

**The playback fixes.**

- **A seek keeps playing.** A seek while playing (the arrows, Home, End, the
  digits and X) keeps playing, and a seek while paused stays paused.
- **X restarts in one press.** X on something playing goes back to the start
  and keeps playing.
- **A true crossfade**, described in 7.15.
- **Restore Sound Defaults** (Sound > Sound Effects, Ctrl+Alt+Shift+0), and a
  **Restore Defaults** button on the Audio page: the equalizer flat, and Volume
  boost, Normalize, Skip silence, Stereo width and every effect back to their
  defaults in one step, saying "Sound settings restored to defaults." The
  volume, Balance and Mono, remembered settings and presets are left alone.
- **A default volume.** Sound > Set Default Volume (Ctrl+Alt+Shift+Home) keeps
  the current volume and says "Default volume set to 60 percent." Sound >
  Return to Default Volume (Ctrl+0) goes back to it from anywhere in the
  window; with no default set, Ctrl+0 goes to 100 percent and says so. The
  default is saved. Preferences has a **Volume** box with **Default volume**
  (Not set, then 5 to 100 percent) and **Start at my default volume** (off by
  default). The code is in `quill/core/media/default_volume.py` and
  `quill/apps/player_default_volume.py`.
- **Window IDs are given back.** A rebuilt menu bar destroys the old one, and
  popup menus, the tray menu and windows opened per use release their window
  IDs when they close, so a long session never runs out of window IDs.
  GATE-WXID (`quill.tools.menu_id_lifetime_audit`, in `platform_report`) fails
  the build if a menu holds on to its IDs again.

### 9.0b Plugins: VST3 effects in a helper process (design of record)

Player can run VST3 effect plugins. They are off by default. While they are off, Player plays through libmpv exactly as before and never starts the helper, so plugins cost nothing to someone who does not use them. How to use them is in the user guide, section 8a; this section records why it is built this way.

**Owner decisions.**

1. Pedalboard (GPLv3) may be used, but only inside a separate helper process, with its source obligations met the way ffmpeg's are (`scripts/collect_copyleft_sources.py`).
2. Free plugins whose authors ask for an account may be listed, and the directory says so plainly.
3. Plugins run in their own process. A full sandbox is not possible on Windows for an audio plugin. Isolation in a separate process, a hash checked before every load, plugins only from folders the listener chose, and a plain warning are the mitigations.
4. The helper is started as the runtime's own Python with `-m quill.core.media.plugin_host.helper`. No new program file is shipped, and the external-engine allowlist is not widened, because the helper never goes through it.
5. The shared runtime carries pedalboard 0.9.26 and PyAV 19.0.1. That adds about 76 MB to every app, measured at 75.1 MB in `_internal`, so plugins work with no extra download.
6. In the first version, Player switched back to libmpv, at the heard position, and said so once, for a speed other than normal, a stream or private feed, and a crossfade overlap. Speed and crossfade are inside the helper in 1.0 (see "Speed, gapless playback and crossfade" below); only a stream or private feed still switches back.
7. The consent wording is: "This plugin is native code from <author>; it runs with your permissions."
8. The first version had a short pause between tracks while plugins were on. Gapless playback with plugins on is built (below).
9. Plugins on streams and private feeds are **Not in 1.0**; they wait until someone asks for them.
10. The plugin directory is signed with the project's feed key, in CI, and once signed Player requires the signature to verify.
11. The licence wording is confirmed: the helper process is a GPL-3.0 combined work, Player's process and QUILL's files stay MIT, and PyAV's FFmpeg is GPL-2.0-or-later as shipped.
12. Airwindows stays link-only.
13. The portable Player zip does not carry the plugin packages; a copy without them offers a consented, SHA-256-pinned download of the plugin support package when plugins are turned on.

**Architecture: while plugins are on, the helper is the audio engine.**

- The helper decodes with PyAV and runs Player's own equalizer and effects through `av.filter.Graph`, using the same filter list as `sound_effects.py`, with the speed as the last filter. It joins one file to the next there too. It then runs the plugin chain (pedalboard), the volume and a safety limiter, and plays through sounddevice on WASAPI.
- The plugins run inside the WASAPI callback, one 10 ms block at a time. Every control (pause, play, a parameter, bypass, volume) is queued for the start of the next block, so no second buffer ever has to be flushed.
- The decoder reads up to 200 ms ahead, and a seek flushes only that. The audio thread never writes to the pipe; a sender thread does. A chain is loaded on its own thread and swapped in at a block boundary.
- Every switch between libmpv and the helper carries on from the heard position. A crash (the helper exits) or a hang (the callback count stops for 2 s) hands playback back to libmpv. Player then says "<name> stopped working; playing without it.", and that plugin is not reloaded in a loop.
- The sound card: the helper names the device it is playing on. Choosing another output device, or Windows changing the default, reopens the helper's output on the new device, at the heard position and with the plugins kept. Only when reopening fails does Player fall back to libmpv and say so.
- pedalboard is imported only by `quill/core/media/plugin_host/helper.py`, which runs only in its own process. A test enforces that boundary.

**Speed, gapless playback and crossfade (as built).** All three stay inside the helper, so the plugins stay in the sound.

- **Speed.** The helper stretches the time and keeps the pitch with FFmpeg's `atempo`, on the end of the same filter graph as Player's effects. PyAV 19.0.1's FFmpeg has `atempo` and no `rubberband` or `scaletempo`, so nothing new is shipped. One `atempo` blends well only between half and double speed, so a bigger change is a chain of steps: 5 times is 2, 2 and 1.25 (`filters.tempo_filters`). It covers 0.25 times up to the Fastest Speed.
  - A speed change rebuilds the graph and decodes again from the place being heard, as an effects change does. The track is not reopened and no place is lost.
  - Every block's position is counted in media time: one frame out is `speed` frames of the file. So the position, the time left, bookmarks and the saved place are right at any speed. Between two reports Player moves the position on by the clock times the speed.
  - The Pitch effect is still `asetrate` and `atempo` earlier in the same graph, so it moves the pitch and leaves the speed alone.
- **Gapless.** Player decides what follows, because the order, shuffle, repeat, Stop After This Track, the sleep timer and the stop marker are all Player's. In a file's last 20 seconds, as heard, each position report asks Player what follows, and a `cue` tells the helper when that is new or has changed. The helper opens the file ahead. When the playing file runs out, the next file's first frames fill the same 10 ms block, so no silence is ever queued. Each file is resampled to the device rate, so two formats join like one.
- **Crossfade.** A cue carries Player's Crossfade length. The next file starts that long before the end, as heard, and the two are mixed on the equal-power curve in the decode thread, ahead of the plugin chain, so the plugins hear one stream. Player's own crossfade stands aside: it does not dip the ending track or fade the new one in on top.
- **Reporting the change.** Each block names its file. When the first block of the new file is heard, the audio callback sends `track`. Only then does Player run its end-of-track steps: the title, the Playlist row, Play History, "Next: ...", and the saved place for the file that ended, which is its end. When those steps load the file the helper is already playing, the route hands it over and does not open it again. "End of file" is not said, because nothing ended to the ear.
- **When the two disagree.** The file being left stays open until the next one is heard. A seek or an effects change before then goes back to it, and the next file stays ready. If Player loads a different file, it is opened the plain way. If Player loads nothing, the helper goes back to the end of the file Player still shows.
- A stream or a missing file that follows is not cued, so it starts the plain way and is said the usual way.
- The code is in `quill/core/media/plugin_host/`: `sources.py` (`Track`, `Feeder`), `engine.py` (the callback), `following.py` (the route's half) and `helper_engine.py`. Player's half is `quill/apps/player_plugins_following.py`.
- The tests need no sound card and no plugin. `test_speed_and_joins.py` runs the real decode thread on tones written to disk and turns the audio callback by hand. `test_session_router.py` and `tests/unit/apps/test_player_plugins_following.py` cover the route and the Player window.

**Where it lives (as built).**

- Sound > Plugins has Use Plugins (Ctrl+Alt+Shift+U), Plugin Chain (Ctrl+Alt+G) and Get Plugins (Ctrl+Alt+Shift+G).
- Preferences > Plugins reaches the same things. It is built through the `add_category` hook in `quill/apps/player_preference_pages.py` and shares one implementation with the Plugin Chain window (`ChainControls`). Its contents:
  - Use plugins;
  - the chain, with Add, Remove, Move Up, Move Down, Bypass and Settings;
  - Get Plugins;
  - Add a Plugin I Downloaded;
  - Add a Plugin Folder;
  - "Where plugins are heard", which names the card.
- The Preferences page works on a staged copy, so OK keeps the changes and Cancel changes nothing. Two things cannot wait for OK and say so in their help: installing a plugin, and a plugin's own Settings window, which has its own OK and Cancel.
- Following the sound card is in `quill/core/media/plugin_host/device.py`. The helper polls the Windows default through Core Audio once a second and reopens on a card that was lost. A plugin stuck inside a callback is left to the watchdog. On real hardware, moving between a headset, the built-in card and the default took about 0.4 s, with the plugin kept.
- The directory is signed by the sign job of `release-feeds.yml`, in the `release-feed-signing` environment. Once it is signed, Player requires the signature to verify.
- The portable support download is built in `quill/core/media/plugin_host/support.py`, with its manifest in `quill/data/player_plugins/support.json`. It installs per user, into a folder only the helper adds to its path, which keeps the GPL boundary. The download is pinned by SHA-256, comes from github.com only, is blocked in Safe Mode and has a row in the egress audit. While the package is not published, a copy without it says the download is not available.
- Running from source needs pedalboard, av and sounddevice in the system Python. The `player-plugins` dependency group brings them in: `pip install -e ".[ui,dev,player-plugins]"`.

**Why not the alternatives (measured in the Phase 0 spike).**

- libmpv `--ao=pcm` into a pipe was rejected:
  - a pause kept about 2.3 s of audio coming, because `ao_pcm` cannot pause;
  - a seek took 3.4 s median (8.8 s worst) before mpv reported playing;
  - `audio-buffer=0.02` changed neither.
- Restarting `ffmpeg.exe` for each seek takes 141 ms median, against about 10 ms for a PyAV seek inside the process.
- pedalboard's own file reader cannot open m4b, m4a or opus, so it is unusable for audiobooks.

**Measured latency.** "Heard after" runs from the helper receiving a command to the first block carrying the change, plus the device's 10 ms. Each row is 10 runs.

| Action | Heard after, median | Worst |
|---|---|---|
| Pause or play | 14 to 19 ms | 21 ms |
| Volume, a parameter, bypass | 16 to 20 ms | 21 ms |
| Seek | 19 to 21 ms | 29 ms |
| Open, then the first audio (warm) | 18 to 37 ms | |

- The pipe's round trip is 5 to 11 ms.
- Four minutes with three plugins gave 0 underflows; the callback used 0.28 ms of its 10 ms budget on average, 1.18 ms at worst, and about 6 percent of one core.
- The helper's cold start is 1.4 to 2.3 s. libmpv keeps playing meanwhile.
- Loading a chain takes 150 to 480 ms.

**Licensing.**

- QUILL is MIT. The VST3 SDK has been MIT since VST 3.8.0 (October 2025). The "VST" name and logo follow Steinberg's trademark guidelines, so Player says "VST3 plugins" and uses no logo. CLAP is MIT.
- pedalboard is GPLv3, because of JUCE 6 and the VST3 SDK as JUCE bundles it. The helper process is therefore a GPLv3 combined work, while Player's process and QUILL's own files stay MIT.
- PyAV is BSD-3. Its bundled FFmpeg is GPL-2.0-or-later as shipped, because it links x264 and x265.
- Both have rows in `quill/data/third_party/components.json` and the notice catalogue, and `collect_copyleft_sources.py` collects their sources.
- Not used: VST2 in any form, and JUCE 8, which is AGPLv3 or commercial.

**The plugin directory.**

- A JSON list ships inside Player, so browsing needs no network. Each entry has:
  - the name, the author and one plain sentence about what it does;
  - the licence and whether it may be passed on;
  - the author's page;
  - for plugins whose licence allows it, a pinned download URL, size and SHA-256.
- Download and Install is offered only for redistributable plugins: Dragonfly Reverb, RNNoise noise suppression, Surge XT Effects and Xfeed. The download is checked against its pinned size and SHA-256 before it is unpacked, the unpacking is guarded against zip-slip, and only the named bundles are unpacked. Each download needs the listener's confirmation and has a row in the network egress audit.
- The others (Airwindows Consolidated, TDR Nova, MeldaProduction's free bundle, Voxengo, Kilohearts Essentials) get Open Download Page. Kilohearts is marked as needing an account. Airwindows stays link-only, because its release file changes in place and cannot be pinned.
- Add a Plugin I Downloaded takes a .vst3 file, a bundle or a zip, and keeps only 64-bit binaries.
- Plugins install into a per-user folder, with no administrator rights needed.
- Left out of the directory: ReaPlugs (VST2 only), LSP (its Windows builds are not free), and x42, Calf and Chow (no Windows VST3).

**What the suggested plugins do, in plain terms.**

- **Airwindows Consolidated:** hundreds of small, simple effects that warm, smooth or widen the sound.
- **TDR Nova:** an equalizer that can also cut a sound only when it jumps out, such as harsh S sounds or booming bass.
- **Dragonfly Reverb:** the sound of a room, a hall or a church.
- **RNNoise noise suppression:** removes steady background noise from speech.
- **Surge XT Effects:** an all-in-one toolbox of equalizers, compressors, reverbs, delays and wideners.
- **MeldaProduction's free bundle:** about 30 well-made effects, many with lots of settings.
- **Voxengo's free plugins:** small measuring and stereo tools.
- **Xfeed:** blends a little of each headphone side into the other, so long listening is easier on the ears.
- **Kilohearts Essentials:** simple one-job effects, but the author asks for a free account first.

**Settings are accessible without the plugin's own window.** Player builds a slider, check box or choice for each parameter, in the plugin's own words and value text. The settings window has:

- a filter;
- hidden settings;
- presets;
- Ctrl+Tab between settings;
- OK, which keeps changes, and Cancel, which reverts them.

A plugin's own graphical window is never opened.

**Not in 1.0** (tracked in the open issues):

- Plugins on streams and private feeds (decision 9). With crossfade on, such an item still fades out and the next fades in.
- ReplayGain in the helper.
- A plugin's factory programs.
- Refreshing the directory from the network.
- CLAP plugins.
- A Job Object for the helper's process tree.
- Effects Off (Alt+Shift+0) bypassing the chain.
- The published plugin support package for the portable zip (`support.json` has no download address, so the portable copy says the download is not ready).

### 9.1 The full Player Window

Sections 9.1 to 9.3 are the original design. Section 9.0 is the window, keys and
menus as built in 1.0 and wins wherever they differ: the window opens on the Deck,
the tabs are Chapters, Bookmarks and Audio (with Effects and Advanced), and there is
no Library or Queue tab (the Book Library and Audiobookshelf are windows on the File
menu, and the Playlist is its own list).

The Player Window is a top-level **`wx.Frame`** (not a modal dialog) following the
standalone `AppShellFrame` conventions the audio apps already use — so it can carry a
menu bar, keep playing when unfocused, and host child panels. It implements the
MainFrame host protocol (`_show_modal_dialog`, `_run_background_task`, `_announce`,
`settings`) so every sub-dialog it opens still obeys the modal/keyboard contract.

**Layout (top to bottom), each a labeled region a screen reader lands on in order:**

1. **Menu bar** (Section 9.2) — the complete command surface.
2. **Now Playing header** — title, author/narrator, source badge (Local / Library /
   Podcast / BARD), and format ("M4B · 11 h 14 m · 14 chapters"). A single read-only
   line a screen reader can review; updated live and announced on change.
3. **Transport row** — the reused `PlayerPanel`: Play/Pause, Stop, Skip back/forward,
   Prev/Next chapter, position slider (arrow-seekable, speaks human time), volume,
   mute, speed. Every control keyboard-operable and value-announced.
4. **Content notebook** (Tab-navigable pages, each a proper accessible tab):
   - **Chapters** — the chapter/heading list (Enter jumps; announces title + time).
   - **Bookmarks** — named, note-bearing time-points (Enter jumps; add/rename/delete).
   - **Library** — the unified shelves (Favorites / In Progress / Recently Played /
     Inbox / folders) with type-ahead search.
   - **Queue** — the play queue with keyboard reorder (Up/Down/Remove).
   - **Audio** — the DSP panel: equalizer, boost/normalize, skip-silence, output device.
5. **Status bar** — state, remaining time, backend in use, sleep-timer countdown.

Tab order is header → transport → notebook → status. Focus opens on **Play/Pause**.
The window honors QUILL/OS high-contrast, dark mode, reduced-motion, and text scaling.

### 9.2 Menu bar (complete)

Native `wx.MenuBar` — inherently screen-reader-navigable, with mnemonics (`Alt`) and
accelerators. **Every accelerator is remappable** through the keymap editor
(`quill/core/feature_command_map.py`); the defaults below avoid `Ctrl+Alt` chords
(which fight screen readers). Items disable with a spoken reason when unavailable
(e.g. DAISY navigation on a non-DAISY book; EQ on the `wx.media` fallback).

**As built in 1.0** the menu bar is File, View, Play, Bookmarks, Playlist, Sound, AI,
Help and Window (Section 9.0), and every row shows its key:

- **File:** Open File... (Ctrl+O), Open Folder as Book... (Shift+L), Open Location...
  (Ctrl+L), Open DAISY Book... (Ctrl+Alt+D), Book Library... (Alt+L), Audiobookshelf
  Library... (Alt+Shift+K), Open Playlist... (Ctrl+Alt+O), Save Playlist... (Ctrl+S),
  File Info... (Alt+3), Listen to a Document with Scribe for Documents...
  (Alt+Shift+F6), the Scribe for Documents submenu, Bookmarks & Sync (Export
  Bookmarks..., Export Sync Bundle..., Import Sync Bundle..., Import Bookmarks from a
  File...), Preferences... (Ctrl+,), Minimize to Tray (Ctrl+W), Show and Hide Key...
  (Ctrl+Alt+Shift+H) and Exit (Ctrl+Q).
- **View:** Playlist (Alt+E), Tabs (Chapters, Bookmarks and Audio) (Ctrl+Alt+T),
  Elapsed or Remaining Time (T), Mini Player (Ctrl+Shift+M), Compact Mode
  (Ctrl+Alt+K), Magical Mode (Ctrl+Shift+G), Always on Top (Ctrl+Shift+T), Go to the
  Deck (Ctrl+Alt+P), Review Status Field (F6), Read Status Bar (Shift+F6) and Braille
  Status Line (Ctrl+F6).
- **Play:** Play (X), Pause (C), Stop (V), Stop After Current (Ctrl+V), Previous
  Track (Z), Next Track (B), Previous and Next Chapter (Ctrl+Alt+Left and Right), Go to
  Position... (Ctrl+G), Back to Where I Was (Alt+Left), Jump to File... (J), Repeat
  (R), Shuffle (S), the Sleep Timer and Time and Play Order submenus, Play History...
  (Ctrl+H), and Voice Commands and More (Listen for a Command, Ctrl+Shift+L; Type a
  Voice Command..., Ctrl+Shift+V; Lyrics..., Ctrl+Alt+L; Summarize This Chapter (AI),
  Ctrl+Alt+C; AI Recap of Where I Am, Ctrl+Alt+R).
- **Bookmarks:** Add Bookmark (Ctrl+B), Add Bookmark with Note... (Ctrl+Shift+B),
  Next and Previous Bookmark (F2, Shift+F2), Go to Bookmarks List (Ctrl+Alt+M), Edit
  Bookmark Note... (Ctrl+Alt+N), Copy Bookmark to Clipboard (Ctrl+Shift+C), Read My
  Notes Aloud as I Reach Them, and Remove All Bookmarks for This Item...
  (Alt+Shift+Delete).
- **Playlist:** Add Files... (Shift+Insert), Add Folder... (Insert), Remove from
  Playlist (Delete), Move Up and Down (Alt+Up, Alt+Down), Move to Position...
  (Ctrl+Alt+Shift+J), Undo (Ctrl+Z), Clear Playlist (Ctrl+Shift+Delete), Sort,
  Randomise Order (Ctrl+Shift+R) and Views.
- **Sound:** Volume Up and Down (Ctrl+Up, Ctrl+Down), Mute or Unmute (Ctrl+M), Set
  Default Volume (Ctrl+Alt+Shift+Home), Return to Default Volume (Ctrl+0), Faster and
  Slower (Ctrl+Shift+Up and Down), Set Speed... (Ctrl+Alt+Shift+Up), Equalizer and
  Effects (Alt+G), Audio Output Device... (Ctrl+Shift+K), App Sounds (Alt+Shift+M),
  Volume Presets, Balance, Sound Effects, Say Equalizer and Effects (Ctrl+Shift+E) and
  Plugins (Use Plugins, Ctrl+Alt+Shift+U; Plugin Chain..., Ctrl+Alt+G; Get Plugins...,
  Ctrl+Alt+Shift+G).
- **AI:** Ask... (Ctrl+Shift+8), Find the Part Where... (Ctrl+F3), Which AI Am I
  Using (Ctrl+F8), Choose Your AI... (Ctrl+Shift+F8) and Accounts and Usage.
- **Help:** Find a Setting or Command... (Ctrl+Shift+P), Check for Updates...
  (Ctrl+Alt+U), Winamp Keys... (Ctrl+F1), Key Card (Alt+Shift+/), Family News...
  (Ctrl+Alt+PageDown), Get Help from Support... (Ctrl+Alt+F2), What's New
  (Ctrl+Shift+F1), Activity... (Shift+F9), Repeat Last Result (F9), Release Channel...
  (Stable, Beta or Dev) and About QUILL Player (Ctrl+Alt+A).

The design list that follows is kept for its reasoning. Its Playback, Audio,
Navigation, Library, Magical, Tools and Settings menus do not exist in 1.0; rows of
it that are not in the list above are **Not in 1.0**.

- **File** — Open File… (Ctrl+O) · Open Folder as Book… (Ctrl+Shift+O) · Open URL or
  Stream… · Open from QUILL Library… · Open BARD Catalog… · Import Playlist (M3U/PLS)… ·
  Export Playlist… · Recent Books ▸ · Add Current to Library · Close Window (Ctrl+W,
  keeps playing) · Exit Player.
- **Playback** — Play/Pause (Space) · Stop · Skip Back (Left) · Skip Forward (Right) ·
  Previous Chapter (`[`) · Next Chapter (`]`) · Go to Position… (Ctrl+G) · Go to
  Percentage… · Restart Book · Speed ▸ (Slower `,` / Faster `.` / Reset / 1×, 1.25×, 1.5×, 1.75×, 2×, 2.5×, 3×, 4×, 5× / Speed... with all of them) ·
  Smart Rewind (toggle) · A–B Repeat ▸ (Set A / Set B / Clear) · Voice Control (toggle) ·
  Sleep Timer ▸ (Off / 5 / 15 / 30 / 60 min / End of Chapter / Custom…).
- **Audio** — Volume Up (Up) · Volume Down (Down) · Mute (M) · Volume Boost ▸ (Off /
  +3 dB / +6 dB / Normalize) · Equalizer… (E) · EQ Preset ▸ (Flat / Voice / Bass /
  Treble / Night / Podcast / your presets) · Skip Silence (toggle) · Gapless (toggle) ·
  Crossfade… · Output Device ▸.
- **Navigation** — Chapters (L) · Bookmarks (K) · Add Bookmark (B) · Add Bookmark with
  Note… (Shift+B) · Send Bookmark to Document (Ctrl+Shift+B) · Search in Audio… ·
  Where Am I? (W) · Read Status Bar · Previous Book · Next Book · DAISY Navigation ▸
  (By Heading / By Page / By Phrase — enabled only for DAISY titles).
- **Library** — Show Library (Ctrl+L) · Favorites · In Progress · Recently Played ·
  Inbox · New Folder… · Rename… · Move to Folder… · Mark as Finished · Search Library…
  (Ctrl+F) · Play Queue….
- **View** — Now Playing (focus view) · Mini-Player · Full Player · Theme ▸ (System /
  Light / Dark / High Contrast / From Cover) · Show Album Art · Show Waveform ·
  Verbosity ▸ (Minimal / Normal / Verbose) · Always on Top.
- **Magical** — Magical Mode (master toggle) and its sub-options (Section 9.5).
- **Tools** — Chapter Editor… · Edit Metadata / Look up Book Details… · Convert or
  Export Audio… · Download for Offline.
- **Settings** — Preferences… · Keyboard Shortcuts… · Audio Backend ▸ (Auto / libmpv /
  wx.media, with current status) · Sound Events & Earcons….
- **Help** — Player Help & Keyboard Reference · What's New · About.

### 9.3 Default keyboard map (all remappable)

| Key | Action | Key | Action |
| --- | --- | --- | --- |
| Space | Play/Pause | `[` / `]` | Prev / Next chapter |
| Left / Right | Skip back / forward | `,` / `.` | Slower / Faster |
| Up / Down | Volume up / down | M | Mute |
| B / Shift+B | Bookmark / with note | K | Bookmarks list |
| L | Chapters list | W | Where am I? |
| E | Equalizer | S | Sleep timer |
| Ctrl+L | Library | Ctrl+F | Search library |
| Ctrl+O | Open file | Ctrl+W | Close window (keeps playing) |
| Ctrl+G | Go to Position (H:M:S) | Ctrl+Shift+B | Send bookmark to document |

Core transport needs **no chord**. This table is the original design; the keys as
built are the Winamp map of Section 9.0, listed under **Help > Winamp Keys...**
(Ctrl+F1) and on **Help > Key Card** (Alt+Shift+/). A keymap editor for the Player is
**Not in 1.0**.

### 9.4 Mini-Player (configurable home — resolves Open Question 4)

A compact always-available transport so playback continues while you read or write.
**Where it lives is a user setting** (`media_mini_player_home`): a **docked panel**, a
**status-bar strip**, or a **floating always-on-top frame** — default docked. It shows
title, chapter, position/remaining, and Play/Pause/Skip/Chapter controls, announces the
same events as the full window, and has a one-key **Expand to Full Player**.

**As built in 1.0:** one floating Mini Player window (View > Mini Player,
Ctrl+Shift+M; `quill/ui/media/mini_player.py`). The choice of home (docked panel or
status-bar strip) is **Not in 1.0**.

### 9.5 Magical Mode (opt-in delight, never at accessibility's expense)

Off by default. **As built in 1.0:** one switch, View > Magical Mode (Ctrl+Shift+G),
which speaks the welcome-back recap (chapter and place) when a book resumes; the two
AI recaps are on Play > Voice Commands and More and work with or without it. The
**Magical** menu, the sub-toggles and the other items below are **Not in 1.0**.
The rule for everything here: **dual-channel** (anything shown is also spoken/earconed),
**opt-in**, **Safe-Mode-aware** (AI features vanish in Safe Mode), and it never blocks or
slows a core control. Magic for the ears first, then the eyes.

- **Cinematic Now Playing.** A calm, full-window focus view. For sighted users: ambient
  album-art background, a live waveform, and a color theme derived from the cover
  (reduced-motion honored). For everyone: a beautifully spoken context line and a quiet
  "listening" ambience that never competes with narration.
- **Spoken chapter intros.** Entering a chapter, a warm one-line flourish —
  "Chapter 12, *The Return*. Two hours ten remaining." — with a soft **chapter chime**
  from a selectable earcon personality (Classic / Warm / Minimal).
- **Welcome-back recap.** On resume: Position-only ("Back at 6 h 42 m, Chapter 12"), or —
  AI, opt-in, Safe-Mode-off — a one-sentence recap of the last few minutes so you slide
  back in. Uses the QUILL AI stack; you always approve enabling it.
- **Chapter summary on demand.** "Summarize this chapter" (AI, opt-in) speaks a short
  synopsis — useful for study or for re-finding a passage.
- **Ambient soundscape.** Optional low, tasteful background beds (Off by default) with
  selectable packs; auto-ducks under speech and narration.
- **Gentle sleep.** Sleep timer ends with a soft fade and a "goodnight" chime, and drops
  an auto-bookmark so morning-you never loses the place.
- **Listening stats & streaks.** Optional, announced (not just shown): hours listened,
  books finished, current streak — celebrated with a small earcon, never nagging.
- **Time-of-day greeting.** Optional warm greeting on open ("Good evening — ready for
  *The Return*?"), spoken and shown.

Every magical feature degrades cleanly: with the `wx.media` fallback or in Safe Mode the
AI/soundscape pieces simply aren't offered, and the core player is untouched.

### 9.6 System tray

The Player reuses the existing tray plumbing in `quill/ui/app_shell.py`
(`AppShellFrame._ensure_tray_icon` / `handle_app_close` / `_restore_from_tray` /
`_exit_application`) that Quill Radio, Cast, and Audio Studio already share — no new
tray engine. It is a **Windows notification-area** feature.

- **Icon and tooltip.** A `wx.adv.TaskBarIcon` whose tooltip is the live Now Playing
  line ("*The Return* — Ch 12 — 2 h 10 m left"), updated as state changes so a hover (or
  a screen reader querying the icon) reads current status.
- **Left double-click** restores/raises the Player Window (`_restore_from_tray`).
- **Right-click popup menu**, built fresh each open. As built in 1.0 it starts with what
  is playing, state first (the same line as the tooltip), then Play or Pause, Stop, Next
  Track, Previous Track, Faster, Slower and Mute or Unmute, each showing its window key,
  between the app shell's Show and Exit rows (`quill/apps/player_tray.py`). A row runs just after the menu closes, or
  brings an open Player dialog forward.
- **Close-to-tray behavior** is a user setting (Preferences > General; `media_close_action`: *ask* / *minimize
  to tray* / *exit*), routed through `AppShellFrame.handle_app_close` so the Player shares
  the companion apps' one close path. A deliberate **Exit** sets the exit-requested flag
  (`_exit_application`) so it never bounces back into the tray (#1193).
- **The EVT_CLOSE modal rule.** The confirm dialog is **never** shown from inside the
  `EVT_CLOSE` handler — on wxMSW, with a screen reader's low-level keyboard hook active,
  `ShowModal` from that context can hang (the "Alt+F4 does nothing while playing" class of
  bug). The confirm is scheduled *after* the close flow, exactly as the shared handler
  already does.
- **macOS honesty.** `wx.adv.TaskBarIcon` yields a **Dock tile**, not a menu-bar extra, so
  there is no notification-area tray on macOS; the Player skips it quietly there rather
  than misrepresent it (same choice `AppShellFrame` documents). Close-to-tray degrades to
  ordinary minimize/close on macOS.

**Accessibility posture (important).** The OS notification-area icon and its mouse-style
popup are a historically weak spot for screen-reader users, so the tray is a
**convenience, never the only route**:

- **Global media keys** (Section 7.13; Preferences > Keyboard) drive Play/Pause, Stop,
  Next and Previous even when the Player is minimized to the tray — you never need to open the tray menu to
  control playback.
- A **system-wide show and hide key** (File > Show and Hide Key..., Ctrl+Alt+Shift+H)
  brings the window back without touching the tray.
- **State changes are announced** through `quill.core.announce` (speech + braille) while
  minimized, at the chosen verbosity — the spoken cue, not a visual toast, is the primary
  feedback. Optional balloon/toast notifications are off by default and never replace the
  spoken announcement.
- Every tray command exists in the menu bar and the keymap, so nothing is reachable
  *only* by the tray.

### 9.7 Signature features (the QUILL-only greatness)

These are the features that make this more than "a competent player" — each is
accessibility-first and reuses infrastructure QUILL already has. All are additive: every
one also exists as a plain key/menu item, so a feature being off never removes a route.

- **Hands-free voice control.** Drive the player by voice — "play", "next chapter",
  "skip back thirty", "bookmark this", "how much is left", "sleep in twenty", "go to one
  twenty-three". Reuses QUILL's dictation/speech-recognition stack (Whisper / Nemotron;
  Vosk until 2026-10-13, now QUILL's podcast chapter engine only), so it runs **offline**
  with no cloud. Off by default; opt-in with a
  push-to-talk key (an always-on wake word is **Not in 1.0**). A confirmation earcon marks a recognized
  command; unrecognized input is announced, never guessed. Menu: **Play > Voice
  Commands and More > Listen for a Command** (Ctrl+Shift+L) and **Type a Voice
  Command...** (Ctrl+Shift+V). Voice is purely additive — every command has a key too.
- **Bookmark → your document or Sticky Note (Not in 1.0).** Send a time-stamped bookmark straight
  into the open QUILL document or a Sticky Note as `[1:23:45] your note — Title`. This is
  the player-meets-writing bridge no standalone app has; it reuses the Beacon capture
  model. For protected BARD content, only the timestamp and your own note travel — never
  audio. In 1.0, Bookmarks > Copy Bookmark to Clipboard (Ctrl+Shift+C) is the way to
  carry a bookmark into a document; Ctrl+Shift+B is Add Bookmark with Note....
- **Braille status line.** A dedicated Now-Playing / chapter / position rendering on the
  refreshable braille display (position in cells, not just speech), via QUILL's braille
  infrastructure — so deaf-blind users are first-class, not an afterthought. Built in
  1.0 (`quill/core/media/braille_status_line.py`, `quill/apps/player_speech.py`): a
  key's braille is the line, led by the field it changed, while speech stays short;
  View > Braille Status Line (Ctrl+F6) shows it on demand, and Preferences > Speech
  and Feedback chooses whether it shows and which fields.
- **Quillin source & command extensibility (Not in 1.0).** A sandboxed contract lets a Quillin
  register new player **Sources** (a library/source provider) and **Commands** (menu /
  palette entries), gated by its manifest capabilities. The community can add a source or
  an action without any core change.
- **A–B repeat (Not in 1.0).** Set point A, set point B, and loop the segment — ideal for language
  learning, memorizing a passage, or transcription. Announces "Looping 3 minutes 20."
  Proposed menu: Play > A–B Repeat (Set A / Set B / Clear).
- **Command-palette integration.** Every player command is searchable from Help > Find
  a Setting or Command... (Ctrl+Shift+P), the family's shared palette.
- **Resume last on launch** (opt-in; **Not in 1.0**). Reopen straight into the last book at its exact
  position — a one-setting "pick up where I left off".
- **Search within audio.** In 1.0, AI > Find the Part Where... (Ctrl+F3) finds a place by
  chapters, bookmarks and times and moves there after asking. Searching **spoken
  phrases** in a per-book Whisper transcript is **Not in 1.0**.

### 9.8 Go to Position — precise H:M:S seek

Menu: **Play > Go to Position…** (Ctrl+G, or Ctrl+J). An accessible seek dialog:

- **Three labeled spin fields — Hours / Minutes / Seconds** — each announced and
  arrow-adjustable, seconds/minutes wrapping into the next unit; **or** a single
  **Timecode** field that accepts `1:23:45`, `83:45` (mm:ss), `5025` (seconds), or
  `1h23m45s`. Both routes are keyboard-complete.
- **Bounds-clamped** to the media duration; an out-of-range value is announced and
  clamped ("beyond the end — clamped to 11:14:00").
- On Enter it seeks and announces the landing point in context: "Jumped to 1 hour 23
  minutes 45 seconds — Chapter 12, *The Return*."
- A **Go to Percentage…** variant (0–100%) sharing the dialog is **Not in 1.0**; the
  top-row digits on the Deck jump to 0 to 90 percent.
- Core: drives `MediaController.seek_to(ms)`; the parse/format helpers (`"1:23:45"` ↔ ms,
  and the spoken form) are **pure, unit-tested** functions, reusing the timestamp
  conventions in `quill/core/speech/chapter_io.py` (`format_timestamp`).

### 9.9 Rich status bar (QUILL-style, multi-field)

The Player's status bar mirrors QUILL's own multi-field status bar
(`quill/ui/main_frame_statusbar.py` — `SetFieldsCount` / `SetStatusText` with a per-field
announce, plus `quill/ui/audio_studio/status_bar.py`), so the review muscle memory is
**identical** to the editor. Fields, left to right:

1. **State** — Playing / Paused / Stopped / Buffering.
2. **Position** — "1:23:45 / 11:14:00 (12%)".
3. **Chapter** — "Ch 12 of 14 — The Return".
4. **Speed** — "1.25×".
5. **Sleep** — "Sleep 18:04" or "—".
6. **Source & format** — "BARD · DAISY audio" / "Local · M4B".
7. **Backend** — "libmpv" / "wx.media".

- **Keyboard review, exactly like QUILL's status bar** (View > Review Status Field, F6,
  and Read Status Bar, Shift+F6): a command to **move across the
  fields** (each announced with its label as you land on it — "Chapter: 12 of 14, The
  Return") and a one-key **read the whole bar**. Nothing here needs the mouse.
- Fields update live; changes announce at the chosen **verbosity** (Minimal suppresses
  routine position ticks; the fields are still there to review on demand).
- A **braille** rendering of the same fields is available on the display (Section 9.7).

### 9.10 Future / optional (captured, not v1)

All **Not in 1.0**, recorded so the spec is complete: reading **goals & pace**
("finish by Friday"), **series auto-advance**, **per-narrator preferences** (auto-apply
your usual speed/EQ for a narrator), **Jellyfin / OPDS server** sources
(reusing the OPDS client; Audiobookshelf books are in 1.0, Section 9.0), **rate & annotate** finished books, a **Do-Not-Disturb focus
session** (mute other QUILL notifications while listening), and **QuilleBeacon /
QuilleSync** cross-device position & bookmark sync (ties to `bard.md` A.6).

### 9.11 Standalone app (QUILL Player)

The player also ships as its **own standalone app**, exactly like Quill Radio, QUILL
Cast, and Audio Studio: `standalone/player/` wrapping `quill/apps/player.py`, built on
`quill/ui/app_shell.py::AppShellFrame` — so it gets the menu bar (Section 9.2), the system
tray (Section 9.6), and the shared close-to-tray / single-instance / update-check
behavior for free. Crucially it runs **the very same** `MediaController` and player UI
that QUILL hosts, so every feature and fix is shared, never forked.

- **One library, one place in every book.** The standalone reads and writes the same
  stores under `app_data_dir()` (library, bookmarks, `listening_positions.py`, `media_*`
  settings), so a book you start in QUILL continues in the standalone app and vice versa —
  same position, same bookmarks, same preferences.
- **Install & launch.** Start-Menu entry; the installer offers "Create a desktop icon"
  and, when setup finishes, "Launch QUILL Player now", as native check boxes a screen
  reader reads correctly (`installer/desktop-and-launch.isi`). QUILL's Tools > Media >
  Media Player... launches it (or offers to download-install it if absent, via
  `core/companion_install.py`); the family-wide QuillVille menu that also did so was
  removed on 2026-12-01. It has **independent per-app updates** off the
  shared `Community-Access/quill` releases (`updates.fetch_app_releases`).
- **Handoff.** "Open in Media Player" from QUILL hands a file/book to the standalone —
  one playback session, never double audio.
- **Build.** Packaged like the other shared-runtime apps
  (`standalone/player/scripts/build_release.ps1`): a shared-runtime installer and a
  self-contained portable zip, both with **libmpv bundled** so DSP/EQ work out of the box;
  macOS gets the app without the notification-area tray (Dock only), per Section 9.6.

So: yes — one codebase, two front doors (inside QUILL and as **QUILL Player**),
identical behavior and shared data.

---

## 10. Settings, configuration, and persistence

Everything the player does is configurable, and every option is discoverable the QUILL
way: each setting is a spec in `quill/core/settings_specs.py` with a label, help text, and
search keywords, so the whole catalog is **type-to-find**. Nothing here is mouse-only.

### 10.1 The Preferences dialog

**File > Preferences…** (Ctrl+,) opens a categorized dialog that mirrors QUILL's own settings
UX:

- A **category list** (left) and a **settings panel** (right); both fully keyboard- and
  screen-reader-navigable, each control with a real label and help text.
- A **search field** at the top filters across *all* categories (QUILL's searchable
  settings pattern) — type "sleep" or "skip" and only matching settings show, with the
  category announced.
- **Apply / OK / Cancel / Restore Defaults** buttons; Restore Defaults acts on the current
  category or all, with confirmation.
- A **scope switch** on each setting that supports it: **All books** (the default) vs
  **This book** (a per-book override — Section 10.3).
- Changing a setting announces the new value; anything that needs the libmpv backend or an
  AI connection shows a spoken reason when unavailable, never a silent no-op.

**As built (1.0.0).** Preferences (Ctrl+, or Ctrl+P) uses the shared `PreferencesDialog`, with categories (`quill/ui/app_preferences_categories.py`). The pages are chosen in `quill/apps/player_preference_pages.py`, by each setting's index key:

- **General**
- **Playback**
- **Volume**
- **Sound and Effects**
- **Speech and Feedback** (what each kind of key says, the Verbosity, Player's own voice and the braille status line)
- **Keyboard** (the keyboard's media keys, Slider Keys and Winamp Keys)
- **Plugins**

The category list is a `wx.Listbook` named "Preferences categories". Ctrl+Tab and Ctrl+Page Down move between categories from anywhere, and so do their Shift and Page Up partners; they wrap around and say nothing (GATE-13). The last category opened is remembered. Find a setting brings the right category forward before it focuses the control. A category with nothing on it is never drawn. **Not in 1.0:** Apply, Restore Defaults per category, and the per-book scope switch described above.

### 10.2 Settings catalog (by category)

Defaults in **bold**. Setting keys are `media_*` in `settings_specs.py`. This catalogue
is the design; 1.0 has the rows on the pages listed in 10.1, and a row not there is
**Not in 1.0**.

**Playback**
- Skip-back interval — 5 / 10 / **15** / 30 s / custom.
- Skip-forward interval — 15 / **30** / 60 s / custom.
- Default playback speed — 0.25× to the Fastest speed (**1.0×**); **Remember speed per book** (on).
- Speed Steps and Fastest Speed — family-wide (shared with every Quill app): quarter steps and 5× by default.
- Smart rewind — **On**; curve/amount (how much to rewind vs time away).
- On resume — **Restore exact position**; Resume last book on launch (**off**).
- Stop at end of chapter — **off**; Bookmark on pause — **off**.
- Gapless playback — with plugins on only (Section 7.15; no setting in 1.0); Crossfade — **Off** / length **4 s** (libmpv or Windows Media, no plugins needed).

**Audio & DSP**
- Audio backend — **Auto** / libmpv / wx.media (shows current + capability).
- Default EQ preset — **Flat** / Voice / Bass / Treble / Night / Podcast / user preset.
- EQ scope — **Global** vs per-book; 10 bands ±12 dB with named user presets.
- Volume boost — **Off** / +3 / +6 dB; Loudness normalization — **Off**.
- Skip silence — **Off**; Output device — **System default** / pick.
- Startup volume — **Last used** vs fixed.

**Chapters & navigation**
- Announce chapter on entry — **On**; Chapter chime — **On** (pack chosen under
  Announcements & sound).
- DAISY default navigation level — **Heading** / Page / Phrase.
- "Where am I?" detail — Brief / **Full** (title, chapter, position, remaining, speed).

**Bookmarks**
- Auto-bookmark on sleep-timer stop — **On**; on pause — **off**.
- Default target for *Send to Document* — **Open document** / Sticky Note.
- Timestamp format — **H:MM:SS**; Bookmark export format — Markdown / CSV / text.

**Library**
- Default view — **In Progress** / Favorites / Recently Played / Inbox / All.
- Auto-add opened files to Inbox — **On**; Mark-finished threshold — **95%** / custom.
- Default sort — **Recently played** / Title / Author / Added; Series auto-advance — **off**.

**Announcements & sound**
- Verbosity — Minimal / **Normal** / Verbose.
- Self-voicing (built-in speech even without a screen reader) — **off**.
- Announce speed / volume / EQ changes — **On**; Position ticks — **off**.
- Earcon pack — **Classic** / Warm / Minimal; per-event earcon toggles
  (play, pause, bookmark, chapter, end).
- Braille status line — **On** where a display is present; choose which fields appear.

**Voice control**
- Enable — **off**; Push-to-talk key; Wake word — **off** / phrase.
- Recognition engine — **Auto** (offline: Whisper / Nemotron); Confirmation earcon — **On**;
  Command language.

**Sleep timer**
- Default duration — 5 / 15 / **30** / 60 min / End of chapter.
- Fade-out length — **5 s**; "Still awake?" prompt before stop — **On**.

**Now Playing & OS integration**
- System Media Transport Controls / media keys — **On**; Global media hotkeys — **On**.
- Global "Restore Player" hotkey — configurable.
- Mini-player home — **Docked** / Status-bar strip / Floating (configurable, per 9.4).
- Always on top — **off**; Show album art — **On**; Show waveform — **On**.

**Magical Mode** (all opt-in; AI items vanish in Safe Mode — Section 9.5)
- Magical Mode master — **off**; Cinematic Now Playing; Spoken chapter intros;
  Welcome-back recap — **Off** / Position only / AI recap; Ambient soundscape — **Off** /
  pack; Chapter chime personality; AI chapter summary; Listening stats & streaks;
  Time-of-day greeting.

**Downloads & storage**
- Download location; Keep offline (Library / BARD titles) — **On**;
  Resumable downloads + integrity check — **On**; Cache size cap; Clear cache.

**Appearance**
- Theme — **System** / Light / Dark / High Contrast / From Cover.
- Text scaling; Reduced motion — **Follow OS**; Waveform animation — **On**.

**Privacy & network**
- Safe Mode disables all network sources (local playback still works).
- Telemetry — **Off** (fixed, not a toggle); Clear listening history;
  Cross-device position sync (QuilleSync) — **off**; BARD sign-in / sign-out.

**Keyboard**
- Open **Keyboard Shortcuts…** (the keymap editor) to remap every command; Import /
  Export keymap; defaults avoid `Ctrl+Alt` chords.

**Advanced**
- Backend override + libmpv path; Log verbosity; Per-book overrides manager (10.3);
  Reset all player settings to defaults.

### 10.3 Per-book overrides and scope

Speed, volume/mute, EQ, and skip-silence can be **remembered per book** (extending
`quill/core/audio_studio/book_prefs.py`) so a fast talker always opens at your preferred
speed while everything else keeps the global default. Every override-capable setting shows
an **All books / This book** scope switch; an **Advanced > Per-book overrides** manager
lists what each book has customized, with a one-key **reset to default**.

### 10.4 Persistence

- **Per-book:** position (`quill/core/speech/listening_positions.py`, keyed by
  `path|size`); volume/mute/speed/EQ (`book_prefs.py`, extended); bookmarks
  (`media_bookmarks.json`).
- **Global:** every `media_*` setting above, declared in `settings_specs.py` (searchable)
  and saved via `quill/core/settings.py`.
- **Library / queue:** existing `audio_studio_library.json`, `audio_studio_play_queue.json`.
- All writes are **atomic** via `quill/core/storage.py::write_json_atomic`, schema-validated
  where applicable. **No secret is ever written here** — BARD credentials live only in the
  Secrets Manager (`quill/core/secrets.py`).

### 10.5 Import / export and reset

- **Export / Import settings** — round-trip the player configuration (and, optionally, the
  keymap and EQ presets) as a portable JSON file, so a setup moves between machines.
- **Restore Defaults** — per category or all; a per-book **reset** clears just that book's
  overrides. Nothing destructive happens without a confirmation.

---

## 11. Threading

Playback, timers, and UI live on the **UI thread**. Probing (ffprobe/`mutagen`),
library scans, DAISY parsing, downloads, and chapter assembly run on `TaskManager`;
results marshal back with `call_ui_safely` / `wx.CallAfter`. The controller is
UI-thread-affine; the core domain services it calls are pure and thread-safe.

---

## 12. Backend capability and graceful degradation

| Capability | libmpv (`MpvAudioEngine`) | `wx.media` (`WxMediaEngine`, default) |
| --- | --- | --- |
| Core transport, seek, chapters | Yes | Yes |
| Pitch-preserving speed | Yes (`scaletempo2`) | Coarse, no pitch preserve |
| Equalizer / boost / normalize | Yes | No (controls disabled + announced) |
| Skip silence | Yes | No |
| Gapless | Only with plugins on (the helper joins the tracks); without plugins each track starts fresh | No (one track at a time) |
| Crossfade | Yes (a second engine overlaps the tracks) | A fade out, then a fade in |

**libmpv is bundled with the default install** (resolves Open Question 1), so the rich
DSP path — EQ, boost/normalize, skip-silence, crossfade, pitch-preserving speed — is
available out of the box and EQ can be on by default. The `wx.media` column is the
**fallback** only when libmpv genuinely cannot load (e.g. a stripped or blocked
environment). The player **detects backend capability at load** and, on the fallback,
hides or disables unsupported controls with a spoken, explained reason. No feature
silently no-ops.

---

## 13. Security and privacy

- BARD protected content per Section 7.16 and `bard.md` — sanctioned decryption only,
  keys in memory only, never an unprotected copy on disk.
- No telemetry; no network egress except the sources the user chose. Any new host
  (e.g. BARD/broker) is a reviewed egress entry (GATE-9).
- Safe Mode disables network sources; local playback still works.

---

## 14. Testing

- **Core (unit, `smoke`-tagged where central):** `MediaController` transport/state
  machine with a fake engine and fake clock; chapter parsing (ID3/M4B/DAISY/JSON);
  DAISY navigation tree; bookmark add/jump/export; resume round-trip; queue ordering;
  playlist import/export; per-book prefs; EQ/DSP settings serialization; skip-silence
  and boost parameter mapping.
- **Backend contract:** the same `AudioEngine`-protocol suite run against a fake
  engine; capability matrix asserted so degradation paths are covered.
- **UI (existing patterns):** `PlayerPanel`/workbench tests under
  `tests/unit/ui/audio_studio/` extended for the new panels; accessible-name/role
  assertions.

---

## 15. Gates and budgets

- New core modules under `quill/core/media/` are strict-typed and in `mypy` scope.
- Any new exception inherits `CodedError` with a unique `QUILL-MEDIA-*` code (GATE-EC).
- Dialogs go through `_show_modal_dialog` (dialog inventory / button-contract gates).
- New hosts pass the egress audit (GATE-9); module size budgets updated as UI grows.

---

## 16. Phased build plan

1. **Controller + engine capability** — `MediaController`, `MediaItem`, capability
   detection, events; fake-engine tests. Reuse `create_engine()`.
2. **Player shell** — `MediaPlayerMixin`, player window (reusing `PlayerPanel`),
   mini-player, media keys / Now Playing. Wire resume + library.
3. **DSP** — EQ, boost/normalize, skip-silence on the libmpv backend; capability
   degradation on `wx.media`.
4. **Chapters + bookmarks** — unified chapter list from all sources; rich bookmarks
   with notes and export.
5. **DAISY navigation** — DAISY audio parser + navigation tree (unblocks BARD audio).
6. **Unified library** — cross-source shelves, folders, sequential playback, search.
   In 1.0 in part: the Book Library, Audiobookshelf and folders opened as books; the
   cross-source shelves are **Not in 1.0**.
7. **BARD integration** — protected playback via the sanctioned mechanism once the
   BARD 2.0 contract and Token Manager land (`bard.md`). **Not in 1.0.**

Each phase ends green on `ruff`, scoped `mypy`, and its targeted tests before the next.

---

## 17. Open questions

1. **libmpv distribution** — bundle `libmpv-2.dll` (and macOS equivalent) with the
   default install so DSP/EQ is available out of the box, or keep it an on-demand
   engine pack? (Affects whether EQ is default-on.)

   Answer: Bundle.

2. **DAISY scope** — full DAISY 3 (audio+text sync, e.g. read-along highlighting) or
   audio-navigation-only for v1?

   Answer: Audio only for now; full DAISY 3 read-along is **Not in 1.0**.

3. **BARD content protection** — pending the sanctioned mechanism (`bard.md` E.9);
   determines the exact playback path on Windows vs macOS. **Not in 1.0.**
4. **Mini-player home** — dockable panel, status-bar strip, or floating frame as the
   default?

   Answer: Can we make this configurable please? (In 1.0 the Mini Player is one
   floating window; the configurable home is **Not in 1.0**, Section 9.4.)

## 18. Future expansion (deferred beyond the first release)

Each item below is marked: built in 1.0, or **Not in 1.0**. The player is fully usable
without the ones that are not.

- **Voice control — built in 1.0, including push-to-talk.** Drive the player by voice ("play",
  "next chapter", "skip back thirty", "bookmark this", "how much is left", "go to one
  twenty-three", "sleep in twenty"). Two entry points:
  - **Listen for a Command (Ctrl+Shift+L)** — hands-free push-to-talk. A `wx.ITEM_CHECK`
    toggle: first press starts the microphone, second press stops and transcribes. Capture
    and transcription reuse QUILL's shipping **offline** stack (#617) — `MicRecorder` +
    `VoiceServices` on a **small Whisper model** (Base/Tiny/Small; short commands favour
    latency over accuracy, `service.preferred_command_model`). The recognized text is fed
    to the same `parse_voice_command` → `apply_voice_intent` used by the typed path.
    Accessibility is first-class (Desktop A11y spec): a distinct earcon and announcement at
    every state (Listening / Working / result / not-recognized / no-speech / mic-unavailable /
    error), success queued and failures interrupting; the audiobook is **ducked** (not paused)
    while listening; actual capture starts a beat after the "Listening" cue so the screen
    reader's own speech isn't recorded; a hard time cap closes a forgotten-open mic; and the
    menu item's check state mirrors the live listening state.
  - **Type a Voice Command (Ctrl+Shift+V)** — the say-or-type command bar (keyboard- or
    OS-dictation-friendly), for when speaking aloud isn't wanted.
  - The command grammar and dispatch are pure, engine-free, unit-tested modules
    (`quill/core/media/voice.py`, `quill/ui/media/voice_control.py`); the capture glue and
    event styling are `quill/ui/media/voice_capture.py` + `quill/ui/media/listen_mixin.py`.
    Every voice command also has a key, so voice is purely additive.
  - **Not in 1.0:** an always-on hotword ("hey player") so no key press is needed to start
    listening. QUILL has the wake-word groundwork (#663); the Player does not use it.
- **Full DAISY 3 read-along — Not in 1.0** (audio + text sync / highlighting); 1.0 is
  audio-navigation only (Open Question 2). Multi-file DAISY *navigation and playback* ships.
- **AI recaps — built in 1.0.** Play > Voice Commands and More > AI Recap of Where I Am
  (Ctrl+Alt+R) and Summarize This Chapter (AI) (Ctrl+Alt+C) run on the AI in use
  (`quill/apps/player_ai.py`), from the book's own text or a transcript of at most five
  minutes made on this computer; audio never leaves, and protected BARD content is
  refused. The welcome-back recap of chapter and place is Magical Mode's (Section 9.5).
- **Embedded in-QUILL player window — Not in 1.0.** QUILL opens the player via **Tools >
  Media > Media Player...**, which launches the standalone **QUILL Player** (one codebase, shared
  library / bookmarks / positions / settings). A future option is an *embedded* player panel
  inside the QUILL frame; the launch integration ships first because it is low-risk and gives
  the same reach without touching QUILL's core frame.
- **Global media settings in QUILL's Preferences — Not in 1.0.** Because the in-QUILL entry launches the
  standalone app, the player carries its own settings (`media_*`, `quill/core/media/config.py`);
  registering them into QUILL's global Preferences dialog is only needed once an embedded
  window lands.

## 19. Implementation notes — deltas from this design

Decisions made during the build that refine the design above (this section is the
source of truth where it differs from earlier prose):

- **Chapters render as a tree, not a flat list.** Where this document says "chapter
  list", the built UI is a `wx.TreeCtrl`: a multi-level table of contents (DAISY
  headings, nested sections) keeps its hierarchy, and a flat book shows a single level.
  Enter jumps; for a book split across files, the node loads that file and moves there.
- **LibriVox is the initial audio-library source.** The unified library (Sections 3 / 7.12)
  ships against the free, public-domain **LibriVox** catalog (`quill/core/media/librivox.py`,
  File > Book Library..., Alt+L), with per-section multi-track playback. Audiobookshelf
  (File > Audiobookshelf Library..., Alt+Shift+K) is the second source in 1.0, through
  the connection Quill Radio shares (Section 9.0): it plays books with chapters, speed,
  the sleep timer, local bookmarks and resume, and reports the place to the server.
  OPDS and other sources are **Not in 1.0**.
- **DAISY is single- and multi-file.** A single-audio DAISY book seeks within one file;
  a multi-file book loads the right audio and parks at the SMIL offset (audio-navigation
  only; text+audio read-along is **Not in 1.0**, Section 18).
- **In-QUILL entry is launch-based.** QUILL opens the player via **Tools > Media > Media
  Player...**, which launches the standalone app (shared library / bookmarks / positions).
  The embedded-window design in this PRD is **Not in 1.0** (Section 18).
- **Preferences is the searchable, categorised dialog.** **File > Preferences...**
  (Ctrl+,) has the seven categories of Section 10.1 and a **Find a setting** box that
  also reaches the Audio page's controls. The rest of the controls live on the Audio,
  Effects and Advanced pages and the menus, with the full `media_*` catalogue
  defaulted in `quill/core/media/config.py`; catalogue rows of Section 10.2 that are
  on neither are **Not in 1.0**.
- **Timed lyrics.** **Play > Voice Commands and More > Lyrics...** (Ctrl+Alt+L) looks
  the playing file up on LRCLIB through the shared client
  (`quill/core/lyrics/lrclib.py`, the same one Quill Radio uses): the exact
  lookup by the file's artist, title, album and length first, then the
  ranked search, preferring timed words. The Lyrics window
  (`quill/ui/media/lyrics_window.py`) shows the words in one read-only text
  control; with timed words, **Current line** shows the line `line_at()`
  reports for the playhead and **Follow playback** puts the caret on it,
  Captions-window style. Nothing is announced per line; **Say Current Line**
  speaks it on request. Lookups happen only on request, are refused in Safe
  Mode, and are cached in memory only (`lrclib.CACHE_ON_DISK`, a default
  awaiting a decision).
- **Access keys and arrows.** The transport row is the shared `PlayerPanel`,
  whose Chapter Workbench letters (&Play, Pre&vious chapter, Re&wind, &Forward)
  would take letters the Player's top-level menus own; on Windows a letter a
  control and a top-level menu share goes to the control. `PlayerPanel(labels=...)`
  takes the host's wording by button name, and the player passes
  `quill/ui/media/player_access_keys.py` (Play A, Pause A, Previous chapter C,
  Rewind R, Forward O, Mute and Unmute U). The Chapter Workbench keeps its own
  letters. `tests/unit/ui/test_menu_bar_versus_controls.py` builds the real window
  and fails on any control letter a menu owns, or two controls on one letter. The
  frame's Winamp key hook lets a tree, a report list, a slider and the notebook
  tabs keep bare and Shift arrows (`_winamp_focus_takes_arrows`), so the Chapters
  tree opens and closes a level and the volume slider changes the volume. Built in
  1.0 since this note was first written: global media keys, close behaviour, Where
  am I? (Enter on the Deck), the Verbosity, Player's own voice and the braille
  status line. **Not in 1.0:** a Keyboard Shortcuts editor, per-event earcon
  settings beyond App Sounds (Alt+Shift+M), and per-book overrides with settings
  import and export.
- **Slider Keys and What's New.** Preferences > Keyboard has the
  family's **Slider Keys...** button (`quill/ui/slider_keys.py`,
  `quill/core/slider_key_layout.py`): **Up is more**, the default (Up, Page Up and
  Home raise the position and volume sliders, Home being 100 percent on the volume),
  or **As Windows sliders** (Down, Page Down and End raise them). The choice is one
  file shared by every Quill app, read at each key press, and each move raises a
  value-change event so the screen reader speaks the new value. Right is more and
  Left less in both; Ctrl+Up and Ctrl+Down are not changed. **Help > What's New**
  (Ctrl+Shift+F1, `quill/ui/whats_new.py`) opens `docs/CHANGELOG.html` in the
  browser.
