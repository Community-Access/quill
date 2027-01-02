# What's new in Quill Radio 4.1.0

Your stations, favorites, recordings and settings stay as they are.

## Post what's playing to Mastodon

Playback > Post What's Playing to Mastodon (Alt+Shift+X) writes a post about the song and station and opens it for you to change. Nothing is sent until you press Post. The same key works in QUILL Player and QUILL Cast.

## Follow an online playlist

Station > Follow Online Playlist (Alt+Shift+Y) keeps a whole public station list as one favorite. Press Enter on it to refresh the list, hear what changed, and pick a station. If the list does not answer, you keep the last good one. These stations cannot be recorded, identified or scheduled.

## Sync your public library

Station > Sync Public Radio Library (Ctrl+Alt+F12) shares stations, playlists or receivers between computers, through a folder you choose. You review every change first. Nothing syncs in the background, and private addresses stay on this computer. Anyone who can open that folder can read the list.

## More radio receivers

Station > Radio Receivers (Ctrl+Alt+Shift+F7) now also finds UberSDR and PhantomSDR receivers, mostly for shortwave. Choose Refresh to fetch the lists, then Open Receiver Website to listen to these two kinds.

## Smaller additions

- **Repair Stream**, on a favorite's Shift+F10 menu, finds a new address for a station that moved. The name, order and pin stay.
- **Show Artwork**, on a podcast episode's Shift+F10 menu, shows the publisher's picture.
- **Audio Health** (Ctrl+Alt+Shift+M) shows the stream refill target: how much sound Quill Radio waits for after a gap.

## A window that follows each update

After Install and restart now, a window titled "Updating Quill Radio" says what is happening. Cancel stops the update while that is safe. Close, or Escape, closes only the window. If the new version does not start, you go back to the one you had. Your older version runs the update to 4.1.0, so this first time you get a plainer window with the same title, a progress bar and no buttons.

For the installer's own pages, turn on Show Each Installer's Full Setup Window in QuillVille's Options menu. A first install from QuillVille adds a desktop icon and leaves out the documentation, which is at quillforall.org.

## Fixes

- **Identify This Song** (Ctrl+K) says when it could not take a sample, instead of asking you to keep listening.
- **Community Picks** (Ctrl+Alt+0) can use a newer list from the web once it has checked where it came from. Otherwise you get the list that came with the app, and Recent Problems says why.
- **Ask** (Ctrl+Shift+8), **Which AI Am I Using** (Ctrl+F8) and **Choose Your AI** (Ctrl+Shift+F8) keep working after you change a setting or a key.
- **Say or Type a Command** (Alt+F11) and **What Can I Say Here?** (Ctrl+Alt+Shift+F1) work. Both failed before.
- **Pinned Listening** and **Mark Live Moment** are off the Station menu, because neither was finished. Anything you saved with them is kept.
- Closing Quill Radio from the taskbar while a window is waiting for an answer closes all of it.
- With JAWS and a braille display, a message shows for your flash time, then your line comes back.
- Quill Radio is now built on wxPython 4.4.0. Nothing you use has moved.

Step-by-step help for all of this is in Help > Release Notes (Shift+F1).
