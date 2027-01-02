# QUILL Player 1.1.0 tutorials

Each tutorial stands alone, so start with whichever you need. Where a step has
something to hear, it says what, and what to do if you hear something else. Your
screen reader may add its own words.

To stop sound at any time, press Escape to get to the Deck, then V.

## Listen, close, and carry on tomorrow

1. Press Ctrl+O, choose an audio file on this computer, and press Enter. You
   should hear "Loaded" and its length.
2. Press X to play it.
3. After a minute, press Ctrl+Q to exit.
4. Open QUILL Player again. You should hear "Resuming where you left off, at" and
   the time. The file itself is silent: it is paused.
5. Press X. You should hear "Playing", and the audio from where you left it.

If Player opens empty instead, check two things. Open Preferences (Ctrl+,),
choose Startup, and make sure **When Player starts** is not set to Start fresh.
Then make sure the file is on this computer and not on a network: network files
and web addresses are not restored.

To have it play by itself next time, choose **Restore and resume playback** on
the same page, then OK.

## Try Classic Keyboard Mode

Open a book or an album first, so there is something to control.

### Go in, look around and come back

1. Press Ctrl+Alt+Shift+F6. You should hear "Classic Keyboard Mode. F1 for keys.
   Ctrl+Alt+Shift+F6 restores normal view."
2. Press Up and Down. You should hear the volume change.
3. Press F1. A search box opens. Type "playlist", press Tab twice to
   reach the results, and read them with the arrow keys. Press Escape to close it.
4. Press Alt+E. You are in a window titled Classic Playlist. Move with the arrow
   keys and press Enter on a track to play it.
5. Press Alt+G. You are in the Classic Equalizer, on one line that reads your
   settings.
6. Press 1 to raise the lowest band, then Q to lower it again. You should hear
   its new level each time.
7. Press Ctrl+Tab until you are back on the Deck.
8. Press Ctrl+Alt+Shift+F6. You should hear "Classic Keyboard Mode off. Normal
   layout restored."

If you lose your way, press Alt+W. It always goes to the Deck.

### Move through a book's chapters

1. With a book that has chapters open, press Ctrl+Alt+Shift+F6 to enter Classic.
2. Press Ctrl+Alt+Right. You should hear the next chapter's title.
3. Press Ctrl+Alt+Left to go back.
4. Press Enter on the Deck. You should hear where you are, with "Chapter 2 of
   12" or similar.
5. Press Ctrl+Alt+Shift+F5 for the list of chapters, if the book is one file.
   Press Escape to leave it without changing anything.

If you hear "This item has no chapters.", the file has no chapter marks. Try
another book.

## Make a playlist from a few favorites

1. Press Shift+L and choose a folder of music.
2. Press Ctrl+Alt+Shift+T. Mark Tracks opens with focus in the list of tracks.
3. Press Space on a track you like. You should hear "checked".
4. Arrow to others and press Space on each one. They need not be next to each
   other.
5. Press Tab until you reach **Checked summary**. You should hear how many are
   checked and how long they run.
6. Press Tab to **Action**. It starts on **Save checked as new playlist**, so
   leave it.
7. Tab to **Apply** and press Enter. Type a name and save. You should hear
   "Saved 3 checked tracks as Favorites.m3u8.", with your own number and name.

If Player says that file already exists, choose a new name. Mark Tracks never
replaces a playlist.

## Hear three chapters and stop

1. Open an audiobook that is one file with chapters, such as an M4B.
2. Press Ctrl+Alt+Shift+F5. A list of chapters opens, with none checked.
3. Press Space on three chapters. **Checked chapter count** should say "3 of"
   and the number in your book.
4. Press Alt+S to start. You should hear "Playing checked chapters.", then the
   first one.
5. When the third ends, you should hear "Checked chapters finished.", and Player
   pauses.

If you hear "Turn off Plugins before playing checked chapters.", press
Ctrl+Alt+Shift+U to turn them off and start again at step 2. If you hear that
checked playback supports one audio file, your book is made of several files and
cannot be used here; use Mark Tracks to choose its files.

## Repair a playlist after moving your music

1. Press Ctrl+Alt+O and open the playlist. If some files have moved, you should
   hear how many are missing.
2. Press Ctrl+Alt+Shift+O for Relocate Missing Tracks.
3. Choose **Map a moved folder**.
4. Give the old folder, the one the playlist expects, then choose the new one.
5. A window called Review Track Relocation opens. Read the old and new places
   with the arrow keys.
6. If they are right, choose **Apply reviewed matches**. You should hear
   "Relocated", the number of tracks, and that Ctrl+Z undoes it.
7. Press Ctrl+S and save under a new name, to keep both versions.

If tracks are unmatched, their names or subfolders changed in the move. Run it
again and choose **Locate one track** for each.

## Play something from File Explorer

You need the installed Player for this; a portable copy does not add these
commands.

1. In File Explorer, move to an audio file.
2. Press Shift+F10. On Windows 11, choose **Show more options**.
3. Choose **Play with QUILL Player**. It should start from the
   beginning, or from your place if you have played it before.
4. Go back to File Explorer, move to another file, and choose **Play Next in
   QUILL Player** the same way. The first file should keep playing, and the new
   one follow it.

If the commands are not there, open Preferences in Player, choose Windows
Integration, and make sure they are checked in **Explorer actions**.

## Make QUILL Player your default

1. In the installed Player, press Ctrl+, and choose **Windows Integration**.
2. Choose **Set as Default Media Player...**. Windows Settings should open, and
   you should hear what to do there.
3. In Settings, open Apps, then Default apps, and search for QUILL Player.
4. Choose QUILL Player for each kind of file you want, such as .mp3.
5. Press Enter on a file of that kind in File Explorer. Player should open and
   play it.

Only you can change this. Installing Player never changes your defaults.

## Get your sound back after unplugging a headset

1. In Player, press Ctrl+Shift+K and choose your headset. Press X to play.
2. Unplug it. Player should pause and say that the selected device became
   unavailable.
3. Plug it in again. You should hear "Selected output is available again. Choose
   Audio Output Device to retry."
4. Press Ctrl+Shift+K, choose the headset again, and press X. Playback should
   carry on from the same place.

To skip step 4, open Preferences, go to Sound and Effects, choose **Audio Output
Recovery...**, and choose the setting that waits for the selected device. Then
only X is needed.
