# QUILL Player 1.1.0 release notes

- Classic Keyboard Mode keeps the main Deck keyboard-only, with independently
  opened Playlist/Equalizer/Library, temporary menu, focus cycling, and searchable F1
  help. Startup opt-in defers nonessential widgets but preserves sound/session
  initialization; A opts in to automatic remembered sound, using explicit associations,
  and navigation widgets are created only as needed. Windows benchmarks and native
  screen-reader checks remain.

- Mark Tracks: explicit non-contiguous batch selection, count and known duration,
  save a new playlist, play or queue marked tracks, group moves, and removal of
  playlist references only. Existing Winamp keys and files remain unchanged.
- Play Checked Chapters (Ctrl+Alt+Shift+F5): finish the current chapter or start
  a checked set now, and pause at the final boundary. Crossfade is held; turn off
  Plugins first.
- Relocate Missing Tracks (Ctrl+Alt+Shift+O): review exact replacement paths and
  keep original playlists and media intact.
- Audio Output Recovery: pause, wait or explicitly permit the system default.
  Press Play yourself once the output is ready. Hardware verification remains pending.
- Restore the last local listening session paused by default; optionally resume
  playback at startup or choose a fresh window. Checkpoint the current track,
  position and ordered playlist.
- Continue Listening and Forget Last Session are in the File menu.
  Explicit media-file opening wins over startup restoration.
- Windows installer registration makes QUILL Player selectable for supported
  local audio files and playlist formats. Preferences opens Windows' Default
  apps page; only the listener chooses an association. Portable copies do not
  register.
- Existing per-file positions, bookmarks, media libraries and other audio
  players' registrations are retained.

### Explorer playback commands (Windows installed edition)

Select one supported audio file, playlist or folder in File Explorer and press
the Applications key (or Shift+F10). On Windows 11 choose Show more options.
Play with QUILL Player replaces the playable list and starts it. Play Next
inserts after the current track, and Add to QUILL Player Queue appends without
interrupting or starting playback. With no listening session, queued tracks
remain stopped. A cold queue request restores your last local session paused
unless Startup is set to Start fresh. A queue without a loaded track is saved
separately and returns stopped even when Startup is set to resume playback.
Choose a playlist row and press Enter to start it yourself. These commands
do not change Default apps.

Preferences (Ctrl+,) > Windows Integration lets you check the three default
commands, enable Play or Queue Folder Including Subfolders or Add to Playlist,
disable all, and reset. F1 describes each control. Native checkable lists require the verified
wxPython 4.4 Windows toolkit; older builds retain accessible individual
checkboxes. Choose Ask each time (default), Prefer folder audio, or Prefer one
playlist for mixed folders. Multiple playlists always need an explicit choice.
Folder audio is sorted naturally; a selected M3U, M3U8, PLS or XSPF preserves
its declared local tracks and repeats. Remote, missing, nested-playlist and
unsupported entries are omitted and counted. Hidden/system files and reparse
points are not followed. Scans have size/depth limits and can be cancelled.
Add to Playlist (optional, off by default) asks whether to create a blank
M3U8 or copy an existing local playlist before adding the selected audio.
Choose a new file name. An existing destination is always refused, and an
unsafe or unavailable template is not silently shortened. Its original
playlist, audio files and your current queue are unchanged.
No original file or playlist is edited by these commands.

This version uses the classic, single-item Explorer menu.
Windows multi-selection requires a separate, verified COM batch handler; it is
not claimed here. Portable, machine-wide installation, modern Windows 11
menu placement and actual screen-reader/installer acceptance remain review gates.

Testing: local checkpoint and registration-contract tests cover restoration,
missing and changed media, explicit autoplay, forgotten state, and associations.
Actual Windows install/upgrade/uninstall, speech, keyboard, playback and
default-choice verification remain release gates.

## A newer toolkit, and two fixes

- QUILL Player is now built on wxPython 4.4.0, the toolkit that draws its windows, menus and lists. Nothing you use has moved, and your settings carry over.
- If you close QUILL Player from the taskbar while one of its windows is waiting for an answer, or an update or Windows closes it, all of it closes now. Before, it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in JAWS, then the line you were reading comes back.
