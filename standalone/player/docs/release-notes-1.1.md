# QUILL Player 1.1.0 release notes (development candidate)

The next Player update is prepared as 1.1.0 build 1, subject to native Windows,
installer and accessibility verification. The published stable release remains
1.0.0. These are source-review notes, not a download announcement.

- Classic Keyboard Mode keeps the main Deck keyboard-only, with independently
  opened Playlist/Equalizer/Library, temporary menu, focus cycling, and searchable F1
  help. Startup opt-in defers nonessential widgets but preserves sound/session
  initialization; A opts in to automatic remembered sound, using explicit associations,
  and navigation widgets are created only as needed. Windows benchmarks and native
  screen-reader checks remain.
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

Testing: local checkpoint and registration-contract tests cover restoration,
missing and changed media, explicit autoplay, forgotten state, and associations.
Actual Windows install/upgrade/uninstall, speech, keyboard, playback and
default-choice verification remain release gates.
