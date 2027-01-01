# What's new in Quill Radio 4.1.0

Your stations, favorites, recordings and settings stay as they are.

## Follow an online playlist

Station > Follow Online Playlist (Alt+Shift+Y) keeps a whole public station list as one favorite. Press Enter on it to refresh the list, hear what was added, removed or renamed, and pick a station. If the source does not answer, you keep the last good list. Stations played this way are guarded: they play as MP3, AAC or audio-only HLS, but cannot be recorded, identified or scheduled.

## Sync your public library

Station > Sync Public Radio Library (Ctrl+Alt+F12) shares one kind of thing at a time through a folder you choose: favorite stations, followed playlists, saved playlist stations, receivers or receiver presets. You review every change first. Nothing syncs in the background, and private addresses stay on this computer. Anyone who can open that folder can read the list.

## More radio receivers

Station > Radio Receivers (Ctrl+Alt+Shift+F7) now also finds UberSDR and PhantomSDR receivers and reads their owners' notes. Use Open Receiver Website to listen and tune. Radio cannot confirm the frequency on these two types.

## Smaller additions

- **Repair Stream**, in a favorite's context menu, finds a new address for a station that moved and keeps its name, order and pin.
- **Show Artwork**, in a podcast episode's context menu, shows the publisher's picture and its description.
- **Audio Health** (Ctrl+Alt+Shift+M) says the buffer target in use.

## Fixes

- **Identify This Song** (Ctrl+K) checks the sample it takes and says when taking it failed, instead of asking you to keep listening.
- **Community Picks** (Ctrl+Alt+0) can now use the online list, so new picks appear without an update. Earlier versions could never check it. If it cannot be checked, Radio uses the built-in list and says why in Recent Problems.
- **Ask** (Ctrl+Shift+8), **Which AI Am I Using** (Ctrl+F8) and **Choose Your AI** (Ctrl+Shift+F8) keep working after a settings or keyboard change.
- **Say or Type a Command** and **What Can I Say Here** (Help menu) open their windows, and Station > **Mark Live Moment** marks the moment. All three failed before.

## Post what's playing to Mastodon

Playback > Post What's Playing to Mastodon... (Alt+Shift+X) writes a post about
the song and station and opens it for you to change. Nothing is sent until you press Post. The
command and its key are the same in QUILL Player, QUILL Cast and Quill Radio.

## A newer toolkit, and two fixes

- Quill Radio is now built on wxPython 4.4.0, the toolkit that draws its windows, menus and lists. Nothing you use has moved, and your settings carry over.
- If you close Quill Radio from the taskbar while one of its windows is waiting for an answer, or an update or Windows closes it, all of it closes now. Before, it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in JAWS, then the line you were reading comes back.

## A window that follows the update

After Help > Check for Updates (Ctrl+Alt+U) and **Install and restart now**, a window titled "Updating Quill Radio" says what is happening, with a progress bar. You hear each new step, at most every thirty seconds.

- **Cancel** stops the update before anything is changed. When it is no longer safe, it goes, and you hear why.
- **Close**, or Escape, closes only the window. The update keeps going.

Quill Radio then opens again and says "Updated to 4.1.0." If the new version does not start, you go back to the one you had and hear what happened. Windows may close the window part-way; the update carries on.

Prefer the installer's own pages? Turn on Show Each Installer's Full Setup Window in QuillVille's Options menu. A first install from QuillVille is quiet too: it adds a desktop icon and leaves out the documentation, which is always in Help.
