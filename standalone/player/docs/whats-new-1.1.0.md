# What's new in QUILL Player 1.1.0

Development notes for the 1.1.0 review candidate, not an announcement that it
has shipped.

## Come back to the same place

Your local last listening session can now come back when Player starts.
Preferences has a Startup page: restore paused (the default), restore and
resume playback, or start fresh. The remembered track, playlist and time are
kept across exit and periodic checkpoints. Use File > Continue Listening to
play it, or File > Forget Last Session to clear only this checkpoint. Your
individual listening positions and bookmarks stay.

Opening a file explicitly takes priority. Player does not reconnect to remote
streams or network paths automatically, and refuses an unavailable or changed
track rather than opening the wrong file.

## Queue files or make a new playlist from Explorer

The installed Player offers Play, Play Next and Add to Queue from Explorer's
context menu for local audio, playlists and folders. Preferences > Windows
Integration lets you choose the commands. Native multi-selection remains
a developer review feature, not a normal installer option.

A stopped Explorer queue is now remembered even when no track has been
loaded. Opening QUILL Player restores that queue stopped, regardless of the
autoplay setting. Choose a row to play it.

The optional Add to Playlist command creates a new M3U8 from selected local
audio. You can use an existing safe local playlist as a template, then
choose a new destination. No existing file is overwritten and the active
queue is not touched. Enable it under Preferences > Windows Integration.

## Choose your Windows player

The installed app registers supported audio and playlist extensions in Windows
Default apps and Open with. In Preferences, Set as Default Media Player opens
the Windows settings page. Choose QUILL Player for the types you want; no
default changes until you select one. Portable copies do not register.

## A window that follows the update

When you choose Help > Check for Updates (Ctrl+Alt+U), then **Install and restart now**, QUILL Player closes and a window titled "Updating QUILL Player" opens in its place. It says what is happening, such as "Waiting for QUILL Player to close", "Installing the shared runtime: 40 percent" or "Finishing", with a progress bar, and you hear each new step, at most every thirty seconds. The installer runs quietly, with no pages to answer.

- **Cancel** stops the update before anything is changed, and the Player opens again as it was. It is offered only while stopping is safe; when it goes, you hear why.
- **Close**, or Escape, closes only the window. The update keeps going.

## It says how it went

When the update is done, the Player opens again by itself and says "Updated to 1.1.0." If the new version cannot be installed or does not start, the Player goes back to the version you had and tells you what happened. An update that brings a new QuillVille Runtime makes Windows close the window part-way; the update carries on, and the Player still opens again.

## Also in this update

- **A quiet first install.** When QuillVille installs QUILL Player for the first time, it puts an icon on your desktop and leaves out the documentation, which is always in Help and on the QUILL website. Running the installer yourself still shows every choice.
- **Prefer the installer's pages?** Turn on Show Each Installer's Full Setup Window in QuillVille's Options menu. The Player then shows the installer's own pages when it updates.

**Help > What's New** (Ctrl+Shift+F1) lists every change, and the [QUILL Player user guide](https://www.quillforall.org/docs/player-userguide.html) teaches every feature. If you get stuck, Help > Get Help from Support (Ctrl+Alt+F2) reaches a person, or write to support@community-access.org.
