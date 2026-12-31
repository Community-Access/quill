# QUILL Player 1.1.0 keyboard walkthrough

This walkthrough describes the development candidate, pending native Windows
acceptance.

## Try Classic Keyboard Mode

Press Ctrl+Alt+Shift+F6 to enter or leave Classic. F1 opens a searchable guide.
Alt+E opens Playlist; Alt+G opens Equalizer; Alt+L opens Library. Ctrl+Tab cycles between visible
classic windows. Escape or Ctrl+F4 closes an auxiliary. Ctrl+P and Ctrl+Comma
open Preferences. The ordinary layout, current track and queue remain intact.

## Build a playlist from marked tracks

Open Mark Tracks from the Playlist menu. Arrow through the list and press Space
to mark tracks, including non-adjacent ones. Filter by title if needed; marks
survive filtering. Review the summary, choose Save checked as new playlist,
and press Apply. The current playlist is undisturbed.

## Listen, close, and return

1. Open a local file with Ctrl+O. Play with X, pause with C. Add tracks using
   Shift+Insert on the visible playlist.
2. Exit with Ctrl+Q, then launch Player again. By default, the last local
   track opens paused with its saved time. Press X to continue.
3. Press Ctrl+Comma for Preferences, choose Startup, and choose one of the
   three startup behaviors. Press F1 on the choice for help, and select OK
   to save. Cancel keeps the existing setting.
4. To discard the session, use the File menu's Forget Last Session command.
   Existing per-file positions are not removed. If media is moved or changed,
   open it again explicitly rather than restoring the wrong track.

## Open a file with Player

Install Player, open Preferences, and choose Set as Default Media Player. In
Windows Settings > Apps > Default apps, search for QUILL Player and choose the
file extensions you want. Alternatively use Open with on an audio file in
File Explorer. If the app is already running, it receives that explicit file.
The portable edition is not registered and existing defaults stay unchanged
unless you select a new one in Windows.
