# What's new in QUILL Player 1.1.0

## Return to your listening session

Preferences has a Startup page: restore the last local session paused (default),
resume playing, or start fresh. File > Continue Listening and File > Forget Last
Session control the saved track, queue and time. Explicit file opening wins;
remote or changed files do not reopen automatically. Bookmarks remain unchanged.

## Classic Keyboard Mode

View > Classic Keyboard Mode (Ctrl+Alt+Shift+F6) offers the keyboard Deck and
independent Playlist, Equalizer and Book Library (Alt+E, Alt+G, Alt+L). F1 opens
searchable context-aware keys. Press the same shortcut to restore the normal
layout. Classic and its startup preference are off by default. A in Classic
Equalizer opts in to explicitly remembered sound settings. Windows timing
verification is still pending.

## Explorer and Windows defaults

The installed edition offers Play, Play Next and Add to Queue for local audio,
playlists and folders. Preferences has a Windows Integration page to choose
commands. A queue with no loaded track returns stopped, regardless of autoplay.
Optional Add to Playlist creates a new M3U8 or uses a safe local template,
without changing originals or the active queue. Native batch selection remains
developer-review-only. Set as Default Media Player opens Windows settings;
only you choose associations. Portable copies do not register.

## Mark and relocate tracks

Playlist > Mark Tracks (Ctrl+Alt+Shift+T) checks nonadjacent tracks, retains marks
while filtering, and reviews count and duration. Save, play, queue copies, move,
or remove playlist references, never files. Relocate Missing Tracks
(Ctrl+Alt+Shift+O) reviews exact replacement paths, preserves order and
duplicates and supports Undo. Remembered paths require matching audio identity.

## Play checked chapters

Ctrl+Alt+Shift+F5 chooses nonadjacent chapters in a local file. Finish the current
chapter or start the checked set now. Playback pauses at the final boundary.
Crossfade is held; Plugins must be off.

## Audio output recovery

In Preferences, the Sound and Effects page has Audio Output Recovery. Pause,
wait for a chosen device or explicitly permit system default fallback; press
Play yourself after recovery. Real-device verification remains pending.

## Post what's playing to Mastodon

Play > Post What's Playing to Mastodon... (Alt+Shift+X) writes a post about
the song, book or stream and opens it for you to change. Nothing is sent until you press Post. The
command and its key are the same in QUILL Player, QUILL Cast and Quill Radio.

## A newer toolkit, and two fixes

- QUILL Player is now built on wxPython 4.4.0, the toolkit that draws its windows, menus and lists. Nothing you use has moved, and your settings carry over.
- If you close QUILL Player from the taskbar while one of its windows is waiting for an answer, or an update or Windows closes it, all of it closes now. Before, it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in JAWS, then the line you were reading comes back.

## Easier updates

Help > Check for Updates (Ctrl+Alt+U) offers Install and restart now, with a
progress window and spoken steps. Cancel stops only while safe. Close hides
the window without stopping setup. A failed update rolls back. An optional
QuillVille preference shows full installer pages; a quiet first install adds
a desktop icon and leaves out local documentation.

Help > Changelog lists all changes. The [user guide](https://www.quillforall.org/docs/player-userguide.html)
explains the listening and setup workflows in detail.
