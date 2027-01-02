# QUILL Player 1.1.0 release notes

QUILL Player 1.1.0 remembers what you were listening to and has it waiting when
you come back. It also adds a stripped-down keyboard mode for Winamp fans, a
way to pick out just the tracks or chapters you want, repairs for playlists
whose files have moved, Play commands in File Explorer, and a calmer answer
when your headphones disappear.

Your books, places, bookmarks, playlists and settings carry over. Every key you
use today still does what it did.

## Before you update

### Player opens with your last session

Player now opens with the last thing you had playing, paused where you left it.
If you would rather start with an empty window, open Preferences (Ctrl+,),
choose **Startup**, and choose **Start fresh**.

### Player pauses when the sound device changes

If you choose another sound card in Player, or Windows changes its default one,
Player pauses. Press X to carry on. See "When your sound device disappears",
below.

### The update window

Updates from 1.1.0 onward show a small window that tells you how they are going.
The update that brings you to 1.1.0 is run by the version you have now, so you
may not meet that window until the update after this one.

## Coming back to what you were playing

### Your last session, restored

Player saves the track, the place in it and the whole Playlist, in order, every
fifteen seconds and when you exit. Next time, they are there.

To choose what happens when Player opens:

1. Press Ctrl+, for Preferences.
2. Choose **Startup** in the categories list.
3. In **When Player starts**, choose one:
   - **Restore last session (paused)**, the setting you start with. Press X to
     play.
   - **Restore and resume playback** starts playing by itself.
   - **Start fresh** opens an empty window.
4. Choose OK.

Opening a file yourself always wins over the saved session. Safe Mode never
restores one.

### Continue Listening

**File > Continue Listening** (Ctrl+Shift+L) plays what is open, or brings back
the last session and plays it. If there is nothing to bring back, you hear
"Open a file or playlist to continue listening."

### Forget Last Session

**File > Forget Last Session** (Ctrl+Alt+Shift+L) throws the saved session away.
Your place in each file, and your bookmarks, stay.

### What is not restored

Only files on this computer and its removable drives come back. Web addresses
and files on a network do not. If a file has gone, or the last track has
changed, Player says "Last listening session unavailable. Open its file or
playlist again, or forget it." rather than play the wrong thing.

## Classic Keyboard Mode

If Winamp is in your fingers, this mode gives you the Deck and nothing else: no
menu bar, no status bar, no buttons to Tab past. The Playlist, the Equalizer and
the Book Library open as separate windows when you ask for them. It is off until
you turn it on.

### Turn it on and off

Press Ctrl+Alt+Shift+F6, or choose **View > Classic Keyboard Mode**. You should
hear "Classic Keyboard Mode. F1 for keys. Ctrl+Alt+Shift+F6 restores normal
view." The same key takes you back, and what is playing carries on.

To start in it every time, check **Start in Classic Keyboard Mode** in
Preferences, on the Startup page.

### Find a key

- F1 opens a searchable list of the keys for the window you are in.
- Ctrl+F1 searches the keys of every Classic window.
- Alt+F or F10 opens the menus for one command, then they go away again.

### Move between the windows

- Alt+E opens the Playlist, Alt+G the Equalizer and Alt+L the Book Library.
  Press the same key inside that window to close it.
- Ctrl+Tab and Ctrl+Shift+Tab move between the windows that are open.
- Escape or Ctrl+F4 closes the window you are in and returns you to the Deck.
  Alt+W goes to the Deck and leaves the window open.

### Chapters in Classic

Chapters work in Classic. What is missing is the Chapters tree, which comes back
when you leave.

- Ctrl+Alt+Left and Ctrl+Alt+Right go to the previous and next chapter, from the
  Deck, the Playlist or the Equalizer.
- Enter on the Deck says which chapter you are in, with everything else about
  where you are.
- Ctrl+Alt+Shift+F5 opens Play Checked Chapters, a list of the chapters with
  check boxes. Ctrl+Alt+T, which shows the tabs in the normal window, opens it
  too. It needs a book that is one file on this computer.

### Bookmarks in Classic

- Ctrl+Alt+B adds a bookmark. On the Deck, Ctrl+B does too.
- F2 and Shift+F2 go to the next and previous bookmark.
- Ctrl+Alt+M opens a list of this item's bookmarks. Choose one and press Enter
  to go there.

The full Bookmarks page comes back when you leave Classic.

### The Classic Playlist

Here the keys follow Winamp's playlist editor. Ctrl+Z plays the first track and
Ctrl+B the last; Alt+Backspace is Undo. L adds files, Shift+L adds a folder and
Ctrl+L adds a web address without playing it. Ctrl+R reverses the order,
Ctrl+Delete keeps only the rows you selected, and Alt+Delete takes out tracks
whose files have gone, after asking. None of these ever deletes a file.

### The Classic Equalizer

- 1 to 0 raise the ten bands and Q to P lower them.
- The grave key raises the volume boost; Tab lowers it.
- N turns the equalizer on and off, and S opens the presets.
- A turns automatic remembered sound on or off. It starts off, so in Classic
  the sound you saved for a book, show or folder does not load by itself until
  you press A. The normal window still loads it as before.

### What needs the normal window

Mini Player, Compact Mode, Magical Mode and the Audio page's sound effects are in
the normal window. Press Ctrl+Alt+Shift+F6 to go back to it.

## Choosing tracks and chapters

### Mark Tracks

Mark Tracks lets you pick any tracks in the Playlist, next to each other or not,
without holding a key down.

1. With a playlist open, press Ctrl+Alt+Shift+T, or choose **Playlist > Mark
   Tracks...**.
2. Move through the list with the arrow keys and press Space to check each track
   you want.
3. Tab to **Action** and choose what to do: save the checked tracks as a new
   playlist, play only those, queue them next, move them together, or remove
   them from the Playlist.
4. Choose **Apply**. You hear what was done.

**Filter tracks** (Alt+F) shortens the list as you type, and checked tracks stay
checked while they are out of sight. **Checked summary** tells you how many are
checked and how long they run. Ctrl+Z undoes a change to the Playlist.

### Play Checked Chapters

Hear only the chapters you choose, then pause.

1. Open a book that is one file with chapters.
2. Press Ctrl+Alt+Shift+F5, or choose **Play > Play Checked Chapters...**.
3. Press Space on each chapter you want. Nothing is checked to start with, and
   Alt+A checks them all.
4. Choose **Finish Current Chapter** to hear this one out first, or **Start
   Checked Chapters Now**.

At the end you hear "Checked chapters finished." and Player pauses. Jumping
somewhere else, stopping, or opening another file ends the plan. Plugins must be
off, and it does not work with a book made of several files.

## Playlists whose files have moved

### Missing tracks stay in the list

When you open a playlist and some of its files are not there, those tracks now
stay in the list, marked as missing, instead of vanishing. Player tells you how
many.

### Relocate Missing Tracks

**Playlist > Relocate Missing Tracks...** (Ctrl+Alt+Shift+O) finds them again.
Choose **Locate one track** to point at one file, or **Map a moved folder** to
name the old folder and the new one. Player shows every match before it changes
anything. Choose **Apply reviewed matches** to accept them; Ctrl+Z undoes it.
Your playlist file stays as it was until you save.

### Relocate Remembered Files

If you moved audio you have already listened to, **Playlist > Relocate
Remembered Files...** (Ctrl+Alt+Shift+F) tells Player where it is now. Your
place and bookmarks stay with it. Player accepts a file only when its contents
are the same.

### PLS and XSPF playlists open fully

Playlists in the PLS and XSPF formats now bring in the files on your computer.
Before, only their web addresses came in.

### Opening a playlist from File Explorer

Opening a playlist file with QUILL Player from File Explorer now loads it as a
playlist.

## QUILL Player in Windows

These need the installed Player. A portable copy changes nothing in Windows.

### Play from File Explorer

Select one audio file, playlist or folder in File Explorer, press the
Applications key (or Shift+F10), and choose one. On Windows 11, choose **Show
more options** first.

- **Play with QUILL Player** replaces the Playlist and starts it, from your
  place in the file if Player remembers one.
- **Play Next in QUILL Player** puts it after the track that is playing.
- **Add to QUILL Player Queue** puts it at the end. Nothing is interrupted.

Three more are off until you want them: one adds to a new playlist file, and two
play or queue a folder with everything in its subfolders. Turn any of the six on
or off in Preferences, on the **Windows Integration** page.

### Make Player your default

Player is now in Windows' **Open with** list and its Default apps settings, for
MP3, M4A, M4B, AAC, OGG, OGA, OPUS, FLAC, WAV, WMA, AIFF and AIF audio and for
M3U, M3U8, PLS and XSPF playlists. It takes nothing over. To choose it, open
Preferences, go to **Windows Integration**, and choose **Set as Default Media
Player...**. Windows Settings opens, and you pick the kinds of file there.

## Sound

### When your sound device disappears

If you chose a sound card or headset for Player and it is unplugged, Player
pauses and keeps your place. Nothing starts playing out loud on other speakers
unless you press Play.

To choose what happens next, open Preferences, go to **Sound and Effects**, and
choose **Audio Output Recovery...**:

- **Pause and let me choose or retry the output**, the setting you start with.
- **Wait for the selected device, then let me press Play.**
- **Use the system default if available, then let me press Play.**

F6 reads the recovery state along with the rest of the status bar.

### Plugins in the portable Player

The plugin support download that a portable Player offers when you turn plugins
on is now available. It is 32 MB.

### Safer plugin playback

The part that reads audio for plugins is updated. The earlier version could
damage memory with some unusual audio files.

## Sharing

### Post what's playing to Mastodon

**Play > Post What's Playing to Mastodon...** (Alt+Shift+X) writes a post about
the song, book or stream and opens it for you to change. Nothing is sent until
you press **Post**. It uses the Mastodon accounts you already set up in QUILL,
and the key is the same in QUILL Cast and Quill Radio.

## Updates and installing

### Updates tell you what they are doing

After you choose **Install and restart now**, a window titled "Updating QUILL
Player" says each step, with a progress bar. **Cancel** is there while stopping
is still safe. **Close**, or Escape, closes only the window. Player opens again
by itself and says which version you have. If the update fails, you go back to
the version you had. A portable copy updates without this window.

### Quieter installs from QuillVille

Installing Player from QuillVille no longer shows setup pages. A first install
adds a desktop icon and leaves out the local copy of the documentation, which is
always on the QUILL website. To see the pages instead, turn on **Show Each
Installer's Full Setup Window** in QuillVille's Options menu.

## Player opens faster

Player is now ready for your keys in about two thirds of the time it used to
take. We timed eight openings of each on one Windows 11 computer, from starting
Player to its window being ready. These are the middle times:

- Player 1.0.0: 4.5 seconds.
- Player 1.1.0 in the normal window: 2.9 seconds.
- Player 1.1.0 in Classic Keyboard Mode: 2.8 seconds.

Most of the gain comes from Player's own sounds. They now load in the
background, where the window used to stop and wait for them. If Player has
something to play a sound about in that first moment, it stays quiet.

Your times will differ, and the first opening after you start Windows takes
longer. Classic opens about as quickly as the normal window, so choose it for
its keys and smaller window, not for speed.

## Fixes

### Closing Player closes all of it

If you close Player from the taskbar while one of its windows is waiting for an
answer, or an update or Windows closes it, all of it closes. Before, it could
keep running with no window.

### Braille messages in JAWS

With JAWS and a braille display, a message shows for the flash time you set in
JAWS, then the line you were reading comes back. Before, it could stay.

### wxPython 4.4.0

Player is now built on wxPython 4.4.0, the toolkit that draws its windows, menus
and lists. Nothing you use has moved.

## Get 1.1.0 and get help

In Player, choose **Help > Check for Updates...** (Ctrl+Alt+U). To install it for
the first time, go to the [QUILL Player download
page](https://www.quillforall.org/player/).

The [user guide](https://www.quillforall.org/docs/player-userguide.html) covers
everything here in full, and **Help > Changelog** (Alt+Shift+F12) lists every
change. If something goes wrong, **Help > Get Help from Support...**
(Ctrl+Alt+F2) reaches a person, or write to support@community-access.org.
