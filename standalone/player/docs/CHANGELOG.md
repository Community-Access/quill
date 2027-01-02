# Changelog

All notable changes to QUILL Player (Quill Media Player before 1.0) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

QUILL Player runs the same player code as QUILL from the shared `quill` package, so a fix lands in both at once; `standalone/player` carries only the wrapper, launcher and docs.

## 1.1.0

- **Help always opens the guide.** If you installed without the documentation, the
  same page opens on the website.
- **Codex is no longer in Choose Your AI.** It is a coding tool, so only QUILL,
  QUILL Lite and Quill GitHub offer it now, and the download is smaller. If you
  had chosen it, choose another: your ChatGPT plan still works.
- **Built on wxPython 4.4.0 (wxWidgets 3.4.0).** QUILL Player moves up from wxPython
  4.3.2, the toolkit that draws its windows, menus and lists. Nothing you use
  has moved and your settings carry over.
- **Closing QUILL Player while one of its windows is waiting for an answer now
  closes all of it.** Before, closing it from the taskbar, or when an update or
  Windows asked it to close, could leave it running with no window.
- **Post What's Playing to Mastodon.** Play > Post What's Playing to
  Mastodon... (Alt+Shift+X) writes a post about the song, book or stream and
  opens it for you to change. Nothing is sent until you press Post. The same
  command and key are in QUILL Player, QUILL Cast and Quill Radio, with the
  Mastodon accounts QUILL already uses.
- **Player opens faster.** In our timing it went from 4.5 seconds to 2.9, and to
  2.8 in Classic Keyboard Mode. Its own sounds load in the background, and it
  no longer repeats the same checks of its folder while it starts.
- **Your last session comes back.** Player opens with the last track, your place
  in it and the whole Playlist, paused. Preferences > Startup can start it
  playing, or open an empty window. **File > Continue Listening**
  (Ctrl+Shift+L) plays it, and **File > Forget Last Session**
  (Ctrl+Alt+Shift+L) clears it; your place in each file and your bookmarks stay.
  Web addresses and network files do not come back.

### Classic Keyboard Mode

- **Only the Deck, for Winamp fingers.** **View > Classic Keyboard Mode**
  (Ctrl+Alt+Shift+F6) hides the menus, status bar and buttons, and the same key
  brings them back. It is off to start with. Preferences > Startup can open
  Player in it.
- **The rest opens when you ask.** Alt+E opens the Playlist, Alt+G the Equalizer
  and Alt+L the Book Library, each in its own window. Ctrl+Tab moves between
  them, Escape closes one, and F1 searches the keys.
- **Chapters work in Classic.** Ctrl+Alt+Left and Ctrl+Alt+Right go to the
  previous and next chapter from the Deck, the Playlist and the Equalizer. Enter
  on the Deck says which chapter you are in. Ctrl+Alt+Shift+F5, or Ctrl+Alt+T,
  opens Play Checked Chapters for a book in one file. The Chapters tree comes
  back when you leave Classic.
- **So do bookmarks.** Ctrl+Alt+B adds one, F2 and Shift+F2 move between them,
  and Ctrl+Alt+M lists them so you can choose one. The Bookmarks page comes back
  when you leave Classic.
- **Winamp's playlist editor and equalizer keys.** In the Classic Playlist,
  Ctrl+Z and Ctrl+B play the first and last track and Alt+Backspace is Undo. In
  the Classic Equalizer, S opens the presets and N turns the equalizer on or off.
- **Sound you saved loads in Classic too.** Sound saved with Remember Sound for
  This Item comes back when you open the book, show or folder. A in the Classic
  Equalizer stops that, and starts it again.
- **F1 in Classic is easier to read.** Each key has a plain description, and
  Ctrl+Alt+T is listed as another way to open Play Checked Chapters.

### Choosing tracks and chapters

- **Mark Tracks.** **Playlist > Mark Tracks...** (Ctrl+Alt+Shift+T) lists the
  Playlist with check boxes. Save the checked tracks as a new playlist, play only
  those, queue them next, move them together or remove them from the list.
- **Play Checked Chapters.** **Play > Play Checked Chapters...**
  (Ctrl+Alt+Shift+F5) plays only the chapters you check, then pauses. None
  start checked. It needs a book in one file, with Plugins off.

### Playlists whose files have moved

- **Missing tracks stay in the list.** Player says how many there are, instead of
  dropping them.
- **Relocate Missing Tracks.** **Playlist > Relocate Missing Tracks...**
  (Ctrl+Alt+Shift+O) finds one track, or maps a moved folder, and shows every
  match before it changes anything. Ctrl+Z undoes it.
- **Relocate Remembered Files.** **Playlist > Relocate Remembered Files...**
  (Ctrl+Alt+Shift+F) keeps your place and bookmarks with audio you have moved.
- **PLS and XSPF playlists bring in files on this computer.** Before, only their
  web addresses came in. Opening a playlist from File Explorer now loads it as a
  playlist.

### QUILL Player in Windows

- **Play from File Explorer.** The installed Player adds Play, Play Next and Add
  to Queue for one audio file, playlist or folder. Three more, for new playlists
  and for folders with their subfolders, are off to start with. Choose them in
  Preferences > Windows Integration. Play carries on from your place in the file,
  as Ctrl+O does.
- **Player can be your default.** It is in Windows' Open with list and Default
  apps settings for audio and playlists, and takes nothing over. A portable copy
  changes nothing in Windows.

### Sound

- **Player pauses when its sound device disappears.** It keeps your place and
  never starts again by itself. Preferences > Sound and Effects > Audio Output
  Recovery... chooses whether to wait for the device or use Windows' default.
  Player also pauses when you choose another device, or Windows changes its
  default one; press X to carry on.
- **Plugins work in the portable Player.** The plugin support download it offers
  when you turn plugins on is now published: 32 MB from QUILL's own releases.

### Updates and fixes

- **Messages no longer hold a JAWS braille display.** A message shows for the
  flash time set in JAWS, then the line you were reading comes back by itself.
- **Safer decoding for plugins.** The PyAV library that reads files for VST3
  plugins moves from 19.0.1 to 19.0.2. Its makers withdrew 19.0.1 because some
  audio with an unusual channel layout could corrupt memory.
- **Install and restart now says what it is doing.** QUILL Player closes and a small
  window titled "Updating QUILL Player" follows the update in words and with a
  progress bar: waiting for QUILL Player to close, preparing, closing programs,
  installing the shared runtime or QUILL Player with its percentage, finishing.
  Each new step is spoken at most every thirty seconds. Cancel stops the
  update before anything is changed and is offered only while that is safe;
  when it goes, one sentence says why. Close, or Escape, closes only the
  window and never stops the update. When it is done, the Player opens again and
  says "Updated to 1.1.0."; a failed update goes back to the version you
  had, as before, and says so. The installer runs quietly unless
  QuillVille's Options, Show Each Installer's Full Setup Window, is on.
- **The installer reports its progress, and a quiet first install from
  QuillVille gives you a desktop icon and leaves out the documentation.**

## 1.0.0

- **Installs and updates are much faster.** QUILL Player now lays down about
  2,400 files instead of about 9,200 when you install it, and about 2,300
  instead of about 11,500 as a portable copy. Installing it, or unzipping a new
  portable copy, over an older one now also removes the files the older version
  left behind. Your books, bookmarks and settings are not touched.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

The first release of QUILL Player. Everything in it is here, newest first; the
work first prepared under the name Quill Media Player, which was never
published, is at the end ("First prepared as Quill Media Player"). Where a
later entry changed a key or a menu, the later entry is what 1.0.0 does.

- **Moving to a new computer.** **File > Back Up Family Settings...**
  (Ctrl+Shift+F10) saves the settings of every QUILL app on this computer in
  one zip file: QUILL Player's sound, speed, where you left off and plug-in
  choices, and the other apps' settings too. On the new computer, **File >
  Restore Family Settings...** (Ctrl+Shift+F11) says which apps' settings the
  backup changes, asks you to close any other QUILL app that is open, and
  writes nothing until you choose Yes; then close QUILL Player, and the
  settings are put back when it next starts. It is the same file QuillVille's
  Tools menu makes, and QuillVille is not needed. Caches and logs stay behind,
  and so do passwords and sign-ins, which Windows keeps for one computer only.
  The guide: https://www.quillforall.org/moving-to-a-new-computer.html
- **The family backup carries everything you set up.** Back Up Family Settings carries QUILL Player's pinned items and plug-in presets as well as its sound, speed, places and plug-in chain, and every other app's settings and content too. When the backup is saved, the app names each account you will sign in to again on the new computer, and anything large it left out, with its folder and size, so you can copy it by hand; the zip file keeps the same list in What is in this backup.txt. After the restore, the message names each account to sign in to again, by service and name, such as Mastodon or WordPress. Passwords and keys still never travel. A backup made before this change still restores. Plug-ins you installed yourself are not in it; install them again.
- **The AI recaps are on the AI menu.** Summarize This Chapter (AI)
  (Ctrl+Alt+C) and AI Recap of Where I Am (Ctrl+Alt+R) are on the AI menu,
  after Find the Part Where, on the same keys. **Lyrics...** (Ctrl+Alt+L) is
  on the Play menu, after Play History. The Play menu's last submenu is gone.
- **The installer asks two things, in plain check boxes.** **Create a desktop
  icon**, on the page after the Start menu folder, is off on a first install;
  on an update it starts as you left it, and turning it off removes the icon.
  **Launch QUILL Player now**, on the last page, is on to start with. A screen
  reader says whether each one is checked. An automatic update asks neither:
  it never adds or removes the icon, and starts the player again itself. The
  same two boxes, in the same words, are in every installer in the family.

- **Audiobookshelf: your own audiobook server.** File > Audiobookshelf Library... (Alt+Shift+K) opens the books on your own Audiobookshelf server. A book resumes where you left off on any device, plays with its chapters, speed, sleep timer and bookmarks (which stay on this computer), and your place goes back to the server as you listen, so the phone app keeps up; a finished book is marked finished there. One connection is shared with Quill Radio. Podcast libraries are left to Quill Radio.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and QUILL Player never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

### Verbosity, a braille status line, its own voice and the tray (2026-12-26)

- **Verbosity: Minimal, Normal or Verbose** (Preferences > Speech and
  Feedback). Normal says exactly what it said before. Minimal says only what
  changed: "Bravo" rather than "Bravo, track 2 of 3", and a position without
  the length. Verbose adds what only the player knows: the time left on a
  pause, the format on a new track, the chapter after a seek, and how long the
  rest takes at a new speed. Errors, and readouts you ask for, are the same at
  every level. The same three words as QUILL's own verbosity and Quill
  Beacon's.
- **A braille status line.** After each playback key your braille display
  shows the play state, position and length, speed, and track or chapter,
  starting with whatever the key changed, while speech says only the short
  answer. A new chapter or track starting by itself brings the line up only
  while QUILL Player is the active window, never just after a key press, and
  never more than once every couple of seconds. **View > Braille Status Line**
  (Ctrl+F6) shows it whenever you like. Choose what it shows in Preferences.
  NVDA and JAWS show it; Narrator, which cannot braille without speaking,
  shows the spoken words instead.
- **Speech without a screen reader.** **Speak with the Windows voice**: Only
  when no screen reader is running (the default, and never over a screen
  reader, including ones Windows reports that QUILL does not know by name),
  Always (instead of the screen reader's voice; any key stops it), or Never.
  Choose the Windows voice and its rate, and Play a Sample to hear them.
- **Playback on the tray menu.** The tray menu opens with what is playing,
  state first ("Paused: Bravo, track 2 of 9"), then Show QUILL Player, Play or
  Pause, Stop, Next Track, Previous Track, Faster, Slower, Mute or Unmute,
  and Exit. Each row shows its key and runs a moment after the menu closes, so
  its answer is heard. The tray icon's tooltip says what is playing too.

### Plugins (2026-12-24)

- **VST3 plugins, off until you turn them on** (Sound > Plugins). Use Plugins
  (Ctrl+Alt+Shift+U) turns them on, after a plain warning that a plugin is
  native code from its author and runs with your permissions. Plugin Chain
  (Ctrl+Alt+G) adds, removes, reorders and bypasses them. Get Plugins
  (Ctrl+Alt+Shift+G) lists free plugins, each with what it does: Download and
  Install where the licence allows it, checked against the expected file before
  installing, Open Download Page for the rest, and Add a Plugin I Downloaded.
- **A plugin's settings in an ordinary window**, built from the plugin's own
  list of settings and spoken in its own words and units, with a filter,
  hidden settings and presets.
- **A plugin that crashes or hangs does not take Player down.** Player goes on
  playing from the same place without it, and says which one stopped.
- **Preferences > Plugins** holds the same controls, kept on OK and dropped on
  Cancel.
- **Plugins follow the sound card.** Choosing another output device, Windows
  changing its default, or unplugging the card moves plugins to the new one at
  the same place, quietly; Plugin Chain and Preferences > Plugins say which card
  they are playing on.
- **The portable Player** offers a one-time plugin support download (checked
  against its checksum) the first time plugins are turned on.
- **Speed, gapless playback and crossfade keep your plugins.** Any speed plays
  through the plugins, with the pitch and your place kept and the track not
  started again. With plugins on, tracks follow each other with no pause at
  all: the plugin helper joins one to the next itself. Crossfade blends the
  end of one track with the start of the next, and the plugins hear the blend.
  Only streams and online items still play without plugins, said once.

### Fixes (2026-12-24)

- **After Download and Install, your answer to "Add it to the plugin chain?"
  is kept.** The question, and the plugin warnings after it, belonged to the
  main window behind Get Plugins, so focus went astray and the answer could be
  lost. They now belong to the window you are in, focus comes back to the same
  plugin in the list, its row says "Installed." and Download and Install is
  dimmed for it.
- **Plugin buttons with nothing to act on are dimmed**, in Plugin Chain,
  Preferences > Plugins and Get Plugins: Remove, Bypass and Settings with no
  plugin chosen, Move Up on the first plugin and Move Down on the last. When
  the button you are on dims, the focus goes to the list rather than nowhere.
- **Preferences opens in Find a setting**, so you can type a setting's name at
  once; Tab reaches the categories. It still opens on the category you used last.
- **Alt+F4 can minimize to the tray.** Preferences > General has **When
  closing the window**: Exit (as before), Minimize to Tray, or Ask every time,
  the same three answers as Quill Radio and QUILL Cast. File > Exit always quits.
- **Preferences is in categories.** It had grown to some forty settings in
  one window. Now a **Preferences categories** list has **General**, **Playback**, **Volume**, **Sound and Effects**, **Speech
  and Feedback** and **Keyboard** (and **Plugins**, which came with the VST3
  plugins above), and the chosen one's settings appear beside
  it. **Ctrl+Tab** and **Ctrl+Shift+Tab** (or **Ctrl+Page Down** and
  **Ctrl+Page Up**) move between categories from anywhere in the window, and
  Preferences opens on the category you used last. Every setting is the one it
  was and works as before; **Find a setting** brings the right category
  forward. **Sound and Effects** also has **Equalizer on the Audio Page...**,
  **Sound Effects on the Effects Page...** and **Restore Sound Defaults**, and
  Find a setting now finds **Sound effects** too.
- **Left and Right no longer stop the track.** Every seek on the Deck paused
  playback, so each arrow left the track silent; now a seek keeps playing,
  and a seek while paused stays paused.
- **X while playing restarts and keeps playing**, in one press. It used to say
  "Playing from the start" and then wait for a second X.
- **Crossfade really blends the tracks.** On the libmpv engine the next track
  now starts while the last seconds of the one ending are still playing, the
  first fading out as the second fades in on an equal-power curve, with your
  sound effects on both. It used to fade one out and then the next in, so the
  two were never heard together. On the Windows Media engine, which plays one
  track at a time, it is still a fade out and a fade in.
- **Restore Sound Defaults** (Sound > Sound Effects, Ctrl+Alt+Shift+0), and a
  **Restore Defaults** button on the Audio page: the equalizer flat and every
  effect off in one step, saying "Sound settings restored to defaults." Your
  volume, Balance and Mono, remembered settings and presets are left alone.
- **A default volume, and one key back to it.** Sound > Set Default Volume
  (Ctrl+Alt+Shift+Home) keeps the volume you have now and says "Default
  volume set to 60 percent." Sound > Return to Default Volume (Ctrl+0) puts
  the volume back to it and says "Volume 60 percent, your default." With no
  default set, Ctrl+0 goes to the starting volume, 100 percent, and says so.
  The default is saved for next time. Preferences (Ctrl+,) has a **Default
  volume** choice and a **Start at my default volume** check box, off to start
  with, in a new Volume box.
- **Menus give their window IDs back.** Rebuilt menus, popup menus and the
  windows the Player opens as you work now release their window IDs when they
  close. Before, a long session could run out of window IDs and show "Out of window IDs".

### Sound effects (2026-12-24)

- **An Effects page**, after the Audio page, with every effect as a named
  control whose steps are words (Off, Light, Medium, Strong), and an
  **Advanced** page with the numbers behind each word and the chain playing
  now.
- **Even loudness between tracks**: ReplayGain by track or by album, or
  Measure each track; a track with no ReplayGain tags is measured.
- **Compressor** (Light, Medium, Strong) and **Night mode**, strong
  compression with a limiter, on **Shift+N**, which says "Night mode on" or
  "Night mode off".
- **An automatic limiter** whenever Volume boost, an equalizer band, the Bass
  enhancer or Voice clarity raises the sound by 3 decibels or more.
- **Voice clarity**, **Hiss and noise reduction**, a **De-esser** and a
  **Low-cut** for hum and rumble.
- **Crossfeed for headphones**, **Stereo width** beside Mono, **Swap left and
  right**, and **Vocal reduction** for singing along (it works on many studio
  songs, not all).
- **Pitch** up or down 6 semitones, keeping the speed, and a **Bass
  enhancer**.
- **Effects off, to compare**: **Alt+Shift+0** sets every effect aside and
  says "Effects off", and brings them back, unchanged, with "Effects on".
- **Remember Sound for This Item** (Ctrl+Alt+Shift+E) for a book, a show or a
  folder, said only when a remembered setting loads; and **Sound Presets**
  (Ctrl+Alt+Shift+P), the whole sound under your own name.
- **Say Equalizer and Effects** (Ctrl+Shift+E, renamed from Say Equalizer
  Settings) names every effect that is on, in the order applied.
- Three new switches under **What the keys say** in Preferences.
- Shift+N and Alt+Shift+0 also work in Quill Radio's recordings player and
  in QUILL Cast's Now Playing.
- **Fixed:** turning on Balance or Mono silently switched off the equalizer
  and every other effect, because the playback engine refused the whole
  chain. The chain now reaches the engine as one piece.

### Time, chapters and the end: the Winamp screen reader keys (2026-12-23)

- **The time, whatever T shows.** Alt+Shift+1 says the time elapsed,
  Alt+Shift+2 the time left and Alt+Shift+3 (or Shift+T) the length. The same
  keys work in Quill Radio's Recordings player and in QUILL Cast.
- **The play order, changing nothing.** Alt+Shift+5 says shuffle, repeat,
  stop after this track, the stop marker, the sleep timer and the volume.
- **The JAWS keys for Winamp** work in QUILL Player too: Alt+Shift+T, R and S
  for the time elapsed, the time left and the play order, and Ctrl+Alt+Comma,
  Period and Slash for the volume presets. QUILL Cast keeps those keys for its
  transcripts and its podcast settings.
- **Track N of M.** B, Z and the next track starting on its own say where the
  track sits in the Playlist ("Bravo, track 2 of 12"), and Where am I says it
  too, with the volume.
- **Go to the playing track**: Ctrl+Alt+Down, from anywhere in the window.
- **The title on its own key**: Alt+Shift+6 says what is playing and which
  track of the Playlist it is, here and in Quill Radio and QUILL Cast.
- **Review the end**: Shift+R plays the last 10 seconds of the chapter you
  are in, or of the track when there are no chapters, and says which. It
  never goes back into the chapter before. Choose the length in Preferences,
  **Shift+R reviews the last**, from 5 seconds to a minute.
- **Jump By**: Alt+Shift+J takes an amount such as +5:00, -30 or back 2:30,
  and Alt+J makes the same jump again. Go to Position (Ctrl+G) takes an amount
  too.
- **A stop marker**: Ctrl+V on any other track in the Playlist stops playback
  when that track ends. After any stop, F12 (or X) continues with the next
  track, and the stop tells you so.
- **Balance and mono**: Sound > Balance, with Ctrl+Alt+Shift+Left, Right and
  Down for left, right and centre, and Ctrl+Alt+Shift+M for mono, which puts
  both channels in each ear. The Audio page has a Balance slider that reads
  as words ("20 percent left") and a Mono check box. If a recording is mono
  already, you are told. Both are kept for next time. Balance moves 1 percent
  at a time on Ctrl+Alt+Shift+PgUp and PgDn and on the slider's arrows, and 10
  on the slider's Page Up and Page Down.
- **Bookmarks in and out**: File > Bookmarks & Sync > Import Bookmarks from a
  File (Ctrl+Alt+Shift+I) brings back an exported list, or lines someone
  copied, into what is open. Bookmarks > Remove All Bookmarks for This Item
  (Alt+Shift+Delete) asks first.
- **Go to Position says the length** and where you are as it opens.
- **Volume presets**: Alt+Shift+7, 8 and 9 set 33, 66 and 100 percent, here
  and in Quill Radio and QUILL Cast.
- **The equalizer from the keyboard**: on the Audio page, N turns the
  equalizer off and keeps your bands (N again puts them back), and Backquote
  and Shift+Backquote move Volume boost, Winamp's preamp. Ctrl+Shift+E says the
  preset, every band, the balance and mono from anywhere. A band key now says
  its level in words: "31 hertz band plus 2 decibels".
- **File Info** gives the bit rate, the sample rate and the channels.
- **The sleep timer** fades out and then pauses, so your place is kept. It
  has 45 and 90 minutes, Custom Minutes, and End of this track beside End of
  this chapter; on something without chapters, End of this chapter is refused
  in words rather than quietly meaning the track. Its own key is Alt+Shift+Z,
  and the status bar shows the minutes left.
- **Play History** (Play > Play History, Ctrl+H, Winamp's "Recently played"
  key): the last fifty things you played, newest first. Enter plays one again
  from where you left it; Delete and Clear History take rows off.

### The Deck is home, and a better screen reader experience (2026-12-23)

- **X restarts what is playing**, as in Winamp: "Playing from the start".
  This includes a book; C pauses when you only want to stop for a moment.
  The "Treat items longer than this as books" setting is gone with the rule
  it served, and so are the two Winamp Keys switches for X and for Up and
  Down, which are Winamp's way everywhere now.
- **B and Z change the title.** The window title and the title in the status
  bar follow every track change, from B, Z, the Playlist, or the next track
  starting by itself.
- **The Deck is only controls.** It no longer draws text that the arrow keys
  could read, and it has no value for the screen reader to read again after
  a key, so Up and Down say only the new volume. What is playing and where you
  are moved to the status bar, which now starts with a **Title** field; F6
  reads it first. The Now Playing text field is gone: the title is the window
  title, the status bar's first field and the Deck's name.
- **The Deck is home.** The player opens on it, even with nothing open (its
  name then says how to begin). **Escape** goes back to it from anywhere in
  the window, the equalizer included; Ctrl+Alt+P still does too.
- **The transport keys work all over the window.** Left and Right, Shift and
  Ctrl with them, Up and Down, Home and End work on buttons, check boxes and
  the Deck alike; only a list, a tree, a slider, a drop-down, the page tabs
  and text keep those keys for themselves.
- **Home and End** are the start and the end of the track, on the Deck and
  everywhere the transport keys work, as on the Position slider. End used to
  go to the last ten seconds.
- **Home and End on the Volume slider** are 0 and 100 percent, in either
  Slider Keys layout, the way Home and End on the Position slider are the
  start and the end. You hear only the new level.
- **New settings** in Preferences, box **Deck keys**: how far Left and Right
  seek (5 seconds to start with), how far the new long jump goes (5 minutes),
  and how much Up and Down change the volume (5 percent). The long jump is on
  **Ctrl+Left** and **Ctrl+Right**.
- **Crossfade between tracks**, box **Crossfade**: off to start with, 4
  seconds long, and optionally on skips too. On libmpv the two tracks
  overlap and blend (see "Fixes" above); on Windows Media the ending track
  fades out and the next fades in.
- **What the keys say**, one box in Preferences: the track name, Playing,
  Paused, Stopped, seek landings, jump landings, the volume and the speed can
  each be turned off. All start on; braille follows the same choices.
- **The chapter buttons are hidden** when the item has no chapters, rather
  than greyed out, and come back with a track that has chapters.
- **The equalizer is quiet and properly named.** Moving a band no longer says
  "Audio effects applied" over the screen reader's own value. Every band is
  named for its frequency in words ("31 hertz band"), and every control in
  the Player now has a name of its own rather than one Windows guessed (the
  Position and Volume sliders were both read as "Speed"). There are 39 presets
  now, in groups: bass, mids and voice, treble, speech, hearing, where you
  listen, music by kind, and late night.
- **Your volume stays put** from track to track. Each new track used to start
  at full volume.
- **F1 answers on every control**, check boxes and page tabs included.

### Shift+V fades out, and Winamp's way for every key that differs (2026-12-23)

- **Shift+V fades out, then stops**, as in Winamp. It takes 2 seconds unless
  you choose otherwise in Preferences (half a second to 5), you hear "Stopped"
  once at the end, and the volume comes back afterwards, so the next play
  starts at your level. Any other play, pause, stop, seek or volume key ends
  the fade at once. **Plain V fades out too** in Preferences makes V fade as
  well; it is off to start with.
- **Preferences > Winamp Keys.** Each key the Player answers differently from
  Winamp, where Winamp's way makes sense, can be switched: X starts a playing
  book again, Up and Down change the volume on buttons and check boxes, Ctrl+Z
  goes to the start of the playlist and Ctrl+B to the end, Ctrl+O opens a
  playlist in the Playlist, Ctrl+S goes to the equalizer preset on the Audio
  page, and Ctrl+A is Always on Top outside the Playlist. **Use Winamp's keys
  wherever they differ** sets them all. Undo then moves to Alt+Backspace and
  Add Bookmark to Ctrl+Alt+B, and their menu rows say so. The user guide's
  table of classic keys says which keys can be switched, and why the rest
  cannot.
- **Ctrl+P opens Preferences**, as well as Ctrl+,.

### Every Winamp classic key, checked one by one (2026-12-23)

- **R is Repeat and S is Shuffle**, as in Winamp. They were the other way
  round. Quill Radio's Recordings list and QUILL Cast change with it.
- **The rest of Winamp's classic list, where the Player has the feature.**
  **Ctrl+T** flips the time as T does, **Ctrl+P** opens Preferences, and
  **Ctrl+N** clears the Playlist (Ctrl+Z brings it back). **Insert** opens a
  folder as a book. In the Playlist, **L** and **Shift+L** add files and a
  folder, **Insert** now adds a folder and **Shift+Insert** files, **Ctrl+I**
  inverts the selection, and **Ctrl+F4** hides it. **Numpad decimal** is Jump
  to File and **Ctrl+Numpad 0** Open Location.
- **The equalizer keys.** On the Audio page, the top-row **1** to **0** raise
  bands 1 to 10, **Q** to **P** lower them, and **S** goes to the preset.
- **The user guide lists every classic key**, with what the Player does and
  why where it differs, and a test keeps the Player to that table.

### Keyboard polish (2026-12-23)

- **Every announcement spoke again.** Rewind, Forward, the arrows and most
  other keys stopped with an error instead of saying where you were: an
  unfinished stand-in for the announcement had taken the real one's place.
  Every key now speaks, and is brailled.
- **The Winamp letters work from read-only lines.** On Now Playing and the
  other lines you can read but not type in, **L** opens a file and the other
  letters do what they do on the Deck. The arrows still move through the
  text there.
- **Holding an arrow no longer hangs the window.** Hold **Right** to go a long
  way: the player moves as you hold and says where you are once, when you let
  go. At the end of an item it stops at the end instead of piling up seeks.
- **Home is the start and End is the end** on the position slider, as on the
  Deck. Before, the position slider followed the volume rule and Home went to
  the end.
- **Every seek says where it landed**, once: Rewind, Forward, the arrows, Home
  and End, and Go to Position.
- **Playing no longer gets in the way of the keyboard.** The play button is
  relabelled only when it changes, the position slider does not move under
  you while you are on it, and the Playlist is not rewritten twice a second.
- **The window opens small.** Only the Deck and the playback controls are
  shown (the Now Playing line has since gone; see "The Deck is only
  controls" above). **View > Playlist** (Alt+E) and the new **View > Tabs
  (Chapters, Bookmarks and Audio)** (Ctrl+Alt+T) bring the rest, and the player
  remembers what you left showing. Alt+G and Ctrl+Alt+M show the tabs when
  they need them.
- **The menus are in the order you need them.** File, View, Play, Bookmarks,
  Playlist, Sound, AI, Help and Window. The Navigation menu is gone: its
  chapter and position rows are in Play, its bookmark rows in the new
  Bookmarks menu, and Go to the Deck and the status bar keys in View. No
  key changed; **Ctrl+J** now opens Go to Position, the same
  window Jump to Time opened.
- **The keyboard's media keys work.** Play/Pause, Stop, Next and Previous
  control QUILL Player from any program. **Use the keyboard's media keys**, in
  Preferences, leaves them to other programs. **Show what is playing in
  Windows** decides whether the title appears in the Windows media panel and
  on the lock screen.
- **Help > Release Channel...** chooses Stable, Beta or Dev updates.
- **"QUILL Player", everywhere you hear it.** Find the Part Where said
  "Media Player".
- **Volume boost has no Alt letter.** Alt+B now opens the Bookmarks menu; Tab
  to Volume boost on the Audio page.

### Check for Updates reads QUILL Player's own releases (2026-12-22)

- **Help > Check for Updates** (Ctrl+Alt+U) read the QUILL editor's releases,
  so an installed QUILL Player could be offered QUILL's installer. It now
  reads only QUILL Player's own downloads.
- **A portable copy is told when only the installer is new.** When a newer version had no portable download yet, **Help > Check for
  Updates** told a portable copy of QUILL Player it was up to date. It now
  says the new version has only the installer, that the installer would set
  up a separate installed copy, and that nothing was changed. An installed
  copy is still offered the installer. An automatic check
  stays silent about it, as it does when there is nothing new.

### Move to Position (2026-12-22)

The Playlist offers Move to Position: top, bottom or a number. Cancel leaves it in place.

### Playlist presentation (2026-12-22)

- Pin and hide rows in the playlist view without changing playback or export order. Reveal hidden items from the Playlist menu.
- Named presentation views and display names survive reopening exact local playlists or books with distinct tracks; streams and ambiguous duplicates remain session-only.
- Standalone Book Library results support pin/hide/reveal, personal labels, named views and explicit Apply View Changes.

### QUILL Player 1.0: the Deck, the Playlist and the Winamp keys (2026-12-15)

Quill Media Player is now **QUILL Player**. Your books, bookmarks, places and
settings carry over; only the name changed. Some of what this section
describes changed again on 2026-12-23, in the sections above; each place says
so.

- **The Deck.** Focus starts on one control that is the player: its name is
  what is playing, its value is where you are and whether it is playing. It
  never chatters while it plays. On the Deck, **Up** and **Down** are the
  volume, **Space** plays or pauses, **Enter** says where you are, **Home**
  and **End** go to the start and the end (End went to the last ten seconds
  until 2026-12-23), **Page Up** and **Page
  Down** change track, the top-row digits jump to 0 to 90 percent, and
  **Ctrl+Alt+Left** and **Ctrl+Alt+Right** change chapter.
- **The Playlist**, after the Deck in the Tab order: one row per track, with
  its length and whether it is playing, paused or played. Enter plays a row;
  **Insert** and **Shift+Insert** add files or a folder after the selection;
  **Delete** removes rows (never the files); **Alt+Up** and **Alt+Down** move
  them and say only the new place; **Ctrl+Shift+1** to **3** sort;
  **Ctrl+Shift+R** randomises the list; **Ctrl+Z** undoes, again and again;
  **Ctrl+S** saves it as M3U8 and **File > Open Playlist...** (Ctrl+Alt+O)
  reads M3U, M3U8, PLS and XSPF. **Alt+E** goes there, or hides it from
  inside it; **Escape** goes back to the Deck.
- **Repeat, Shuffle and Stop After Current** (R, S, Ctrl+V, as in Winamp), on the same play
  order rules as Quill Radio. When a track ends the next one plays and you
  hear its title; shuffle and repeat are kept for next time.
- **The Winamp keys, completed.** **Ctrl+L** is **Open Location**: play an
  https address, already filled in when one is on the clipboard. The **Book
  Library** moved from Ctrl+L to **Alt+L**. **Shift+L** opens a folder as a
  book (Ctrl+Shift+O still does), **Alt+3** is **File Info**, **Alt+G** goes to
  the equalizer and effects, **Shift+T** says the total length, and the numpad
  works on the Deck and in the Playlist.
- **X starts a playing song again, as in Winamp.** At first it left a book
  alone; since 2026-12-23 X restarts whatever is playing, a book included, and
  the "Treat items longer than this as books" setting is gone (see "The Deck
  is home" above).
- **New menus, every row showing its key.** Playback became Play, and a Sound
  and a Playlist menu arrived. The bar was put in its 1.0.0 order on
  2026-12-23 (see "The menus are in the order you need them" above): Go to
  Position and Back to Where I Was are on the Play menu, **View > Go to the
  Deck** keeps Ctrl+Alt+P, **Sound > Mute or Unmute** is Ctrl+M, and **Help >
  Winamp Keys...** (Ctrl+F1) lists every key.
- **The speed keys**, as in QUILL Cast and Quill Radio: **Ctrl+Shift+Up** and
  **Ctrl+Shift+Down** (period and comma too, and Shift+Up, Shift+Down and
  Backspace on the Deck), moving by your Speed Steps, and **Sound > Set
  Speed...** (Ctrl+Alt+Shift+Up) for a typed speed or a change such as x2 or
  +20%. A speed between the quarter steps is kept exactly and shown.
- **Delete, Insert and Alt+Up/Down only edit the Playlist from inside it.**
  Pressed anywhere else they say so, and Alt+Down still opens a drop-down.
- **Alt letters on the Audio page moved** so the Winamp keys can have theirs:
  Equalizer preset is Alt+Q, Normalize loudness Alt+Z, and Skip silence has
  none (Tab to it).

### Speed goes from 0.25 to 5 times (2026-12-15)

- **The Speed choice now offers twenty speeds**, a quarter step apart from
  0.25 to 5 times, with the pitch kept. It went from 0.5 to 3 before.
- **Faster than 5 times, if you want it**: **Fastest Speed**, in Preferences
  (the Playback category), sets any top speed up to 100 times, and the Speed choice goes on in whole
  numbers up to it. **Speed Steps...** beside it chooses how far the speed
  keys move in the Quill apps that have them. Both are shared by every Quill
  app.
- Without the mpv playback engine, Windows plays up to 4 times; asking for
  more says so instead of quietly playing slower.

### Its own installer (2026-12-15)

- **QUILL Player installs on its own.** It has a Windows installer
  (`Quill-Player-Setup-Shared-1.0.0.exe`) and a portable zip
  (`Quill-Player-Portable-1.0.0.zip`), like the other QuillVille apps. The
  program is `QuillPlayer.exe` and the Start menu entry is QUILL Player. Both
  carry libmpv, so audio effects and every format the engine plays work
  without downloading anything. On libmpv each track starts afresh, so a short
  pause can be heard between tracks; with plugins on (**Sound > Plugins > Use
  Plugins**) tracks join with no gap. The installer offers a desktop icon and
  to start the player when it finishes, as check boxes a screen reader
  announces (see the first entry of 1.0.0 for how they behave now).

### The Command Palette key (2026-12-14)

- **Help > Find a Setting or Command** opens on Ctrl+Shift+P, the key that
  opens the Command Palette in every QUILL app. It was Ctrl+Alt+Shift+S.

### No more QuillVille menu (2026-12-01)

- The QuillVille menu (Alt+Q) and its Ctrl+Alt+Shift+F7 to F11 keys are
  gone. Open the other QuillVille apps from the Start menu.

### A missing file says so, never "Playing" (2026-11-28)

- In a book of several files, a track whose file was moved or deleted after
  the book was opened used to show "Playing" on the status bar, and moving
  to it on its own said "Next", while nothing played. It now says, on the
  status bar and aloud, "Chapter 2: audio file missing. If you moved the book,
  open it again from its new folder." A file the player refuses says "Could
  not play" rather than "Playing".
- **LibriVox results** with no recording yet now end "no audio to play", so
  you know before you press Play (FUX-13).

### Back to where you were, and the right place to resume (2026-11-24)

- **Play > Back to Where I Was** (Alt+Left) returns to where you were before
  Go to Position or a chapter chosen in the Chapters tree, even one in another
  file of the book, and says the time. Press it again to return. Before, a
  jump was one-way.
- **Go to Position says where you landed once.** It said the time twice.
- **A book of several files saved its place under the wrong file.** The time
  in track four was saved as the place in track one, so reopening the book put
  you in track one at track four's time. Each file now keeps its own place.
- **A DAISY book now picks up where you left off.** It always started at the
  beginning. One made of several files opens in its first file, at your place
  in that file.
- **A finished book starts again from the beginning.** The place kept saving
  after the end, so the next open landed on the closing credits. Within twenty
  seconds of the end now counts as finished.

### With nothing open, the player opens on what begins (2026-11-24)

- With nothing open, every playback button is greyed, so focus fell to the
  Volume slider. Now the player opens with focus on a **Getting started**
  line before Now Playing, which says "Nothing is open yet. Open File (Ctrl+O)
  plays a file, or Open Folder as Book (Ctrl+Shift+O) plays a folder in
  order." It goes away when something opens, and from then on focus goes to
  the playback controls as before (FUX-09).

### Move by bookmark, and hear where you landed once (2026-11-23)

- **Bookmarks > Next Bookmark** (F2) and **Previous Bookmark** (Shift+F2) move
  from bookmark to bookmark without opening the list, the keys QUILL uses. Each
  says the note, "bookmark 2 of 5" and the time. Choosing a bookmark in the list
  now says its note too, not only the time.
- **Chapter moves say their place**: "The Return, chapter 12 of 30, 14 minutes 5 seconds long.".
  Previous that restarts the chapter you are in used to say nothing; it says
  the chapter now.
- **The arrow keys say the new position once.** They said the time twice, once
  as a timestamp and once as elapsed or remaining.

### Exports say where (2026-11-23)

- Export Bookmarks and Export Sync Bundle say the file and its folder once
  the file is written: "Exported 4 bookmarks to marks.md in Documents." Both
  are kept in Help > Activity... (Shift+F9, new on the Help menu with Repeat
  Last Result, F9) with Open Folder.

### A DAISY book handed to the Player opens as a book (2026-11-21)

- **A DAISY zip or `.ncx` on the command line opens as a book.** QUILL's Send
  to Media Player used to hand the Player a `.ncx` it tried to play as audio.
  A zip that is not a DAISY book is left alone and named; a DAISY 2 book is
  named as one.

### A setting that cannot be saved is said (2026-11-20)

- If the output device you choose cannot be saved (a full disk or a
  locked file), Activity now says so once, with Retry and Open Folder,
  instead of forgetting it silently at the next start. The device stays
  in use for this session, and Retry keeps the player's other settings.

### Opening

- **Play a web address.** Give Quill Media Player an https address, on the
  command line or from QUILL's WordPress player (Open in Quill Media Player),
  and it streams it straight away; nothing is downloaded. Plain http
  addresses are refused with the reason.
- **A second launch hands over its file.** Opening a file or address while
  the Player is already running now plays it in the running window. Before,
  the second launch did nothing.
- **A single file says "file", not "book".** "End of file" and "in the file"
  for a file with no chapters; audiobooks keep their book wording. Go to
  Position also works on a stream now.

### Sound

- **A second sound scheme: VS Code Signals** (2026-11-02). Quill Media Player
  plays the QUILL family's sound scheme, and there are now two: Ink, still the
  default, and VS Code Signals, the accessibility signal sounds from Visual
  Studio Code, used under the MIT licence. Choose in the Sound Scheme window
  of QUILL or QUILL Lite, or in QUILL's setup wizard, and Quill Media Player
  plays it from the next time it starts. Anything it has no sound for stays
  quiet, or is spoken instead.

### AI

- **Choose Your AI.** The player now has an AI menu (Alt+I) and uses the AI you
  pick for it: QUILL's free AI, your ChatGPT plan, GitHub Copilot, Codex or your
  own key. It signs in on its own. Which AI Am I Using is
  Ctrl+F8 and Choose Your AI is Ctrl+Shift+F8, because Ctrl+1 to Ctrl+9 belong
  to the Window menu here. A new AI line in the main window says which AI is in
  use; Enter on it opens Choose Your AI.
- **Summarize This Chapter (AI) and AI Recap of Where I Am work on any AI.**
  Same keys (Ctrl+Alt+C and Ctrl+Alt+R), now on the **AI** menu, but
  they no longer need a key set up in QUILL's AI Hub. The answer is read aloud
  and shown in a window you can copy from, instead of a message box. The text
  still comes from the book or a transcript made on your computer, audio never
  leaves, and protected BARD content is still refused.
- **Ask** (Ctrl+Shift+8) about the book you're listening to: the title, the
  chapter, your place and the chapter list go with each question.
- **Find the Part Where...** (Ctrl+F3, AI menu): tell it the place you want
  ("the chapter where the storm starts", "my bookmark about the map") and the
  AI works it out from the chapter list, your bookmarks and their notes, then
  asks "Go to 1:02:30 in <book>." before it jumps there the way Go to Position
  does. There is no transcript to search, so it finds places by chapters,
  bookmarks and times. It needs an AI that runs tasks; with another AI the
  item says "(needs an AI that runs tasks)" and sends nothing.
- **Where am I? lost its Alt letter.** Alt+I now opens the AI menu. Tab to the
  button, or press Shift+F6 to hear the status bar.

### First prepared as Quill Media Player

This work was prepared under the name Quill Media Player, before the player
became QUILL Player, and was never published under that name. It is part of
1.0.0, grouped by subject. Where something here changed later, the entries
above say how it works now, and this section says so beside it.

### Late October (2026-10-30 and 2026-10-31)

- **Host-runtime licensing.** The QuillVille Runtime includes PyMuPDF 1.28.2
  under AGPL-3.0 through the shared GLOW dependency; the player does not itself
  expose GLOW. Its exact source, and that of every other GPL, LGPL or AGPL
  part, is published with each release. (This said Media Player had no
  separate installer; it has had one since 2026-12-15.)
- **Controls that had no label now have a spoken name** (2026-10-30).
  JAWS, NVDA and Narrator used to announce them as a bare role, such as
  "edit" or "list". Now playing, the Chapters tree and the Bookmarks list now say what they are.
- **Sharp text at any display scaling** (2026-10-31). QUILL Media Player now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  User guide: "Text looks blurry, or a window is the wrong size".

### Opening and listening to books

- **Open what you have.** **Open File** (Ctrl+O) plays an audio file or audiobook (MP3, M4B, M4A, AAC, OGG/Opus, FLAC, WAV and more); **Open Folder as Book** plays a folder of audio as one book; **File > Open DAISY Book...** reads a DAISY book's heading structure from its `.ncx`, single-file and multi-file alike.
- **The Book Library.** **File > Book Library...** (Alt+L; it was Ctrl+L, which is Open Location now) searches the free LibriVox catalog; pick a book and press Play, and its sections appear in the Chapters tree.
- **Chapters as a tree.** A multi-level table of contents keeps its parts with their chapters nested beneath; a flat book shows one level. Z and B (or the Previous chapter and Next chapter buttons) move by chapter and announce it, Enter in the tree jumps, and a book split across several files loads the right file. When one track finishes, the player rolls into the next.
- **Go to Position** (Ctrl+G): Hours, Minutes and Seconds fields, or a timecode typed as `1:23:45`, `83:45`, `5025` or `1h23m45s`. A time past the end says so and moves you to the end.
- **Picking up where you left off.** A book you have heard before resumes where you stopped, announced as a welcome back. Your place is saved every fifteen seconds and again when you close the player, and it is tied to the audio itself, so a moved or renamed copy of the same recording resumes while a different recording of the same title keeps its own place. A position in the first few seconds is not kept.
- **Sleep timer.** **Play > Sleep Timer** stops after 15, 30 or 60 minutes, or at the end of the chapter, then pauses, saves your place and says goodnight. (It now also has 45 and 90 minutes, Custom Minutes and End of This Track, and fades out first; see "Time, chapters and the end" above.)
- **Lyrics** (2026-10-15). **Play > Lyrics...** (Ctrl+Alt+L) shows the words of the playing song from LRCLIB, found from the file's tags or an "Artist - Title" file name. With timed words, **Current line** shows the line being sung and **Follow playback** keeps the cursor on it; nothing is read out as lines change, and **Say Current Line** speaks the line once. Lyrics are looked up only when you ask, never in Safe Mode, and kept in memory only.

### Bookmarks and notes

- **Bookmarks** with Ctrl+B, or with a note on Ctrl+Shift+B; **Bookmarks > Edit Bookmark Note...** (Ctrl+Alt+N); **Bookmarks > Go to Bookmarks List** (Ctrl+Alt+M) and back to the Deck with Ctrl+Alt+P. Ctrl+Shift+C copies a paste-ready `[1:23:45] note — Title` line for a QUILL document.
- **Export and sync.** **File > Bookmarks & Sync** exports a book's bookmarks to Markdown (Ctrl+Alt+E) and exports (Ctrl+Alt+S) or imports (Ctrl+Alt+I) a sync bundle that moves bookmarks between machines, merged on import and never overwriting.
- **Hearing your notes as you reach them.** A bookmark with a note is read aloud when playback reaches it, on by default under **Bookmarks > Read My Notes Aloud as I Reach Them**. Only bookmarks with a note speak, a label is read first (or "Note:" without one), and seeking, skipping back or pausing never triggers or repeats one.

### Sound, volume and the sliders

- **Volume, speed and the Audio page.** Ctrl+Up and Ctrl+Down change the volume from anywhere in the window, the Mute button mutes and unmuting restores your level, and volume is remembered per book. Speed ran from 0.5x to 3x, pitch preserved (it is 0.25 to 5 times now, and up to your Fastest Speed; see above). The Audio page has volume boost and loudness normalization, a 10-band equalizer whose bands speak their gain in decibels (it started with six presets and has 39 now), and skip silence. These run on the bundled libmpv engine; where it cannot load they are disabled and the player says why.
- **Up is more on every slider, and Slider Keys to choose** (2026-09-28, 2026-10-26). Up and Page Up raise the position and volume sliders and Down and Page Down lower them. (Home and End went with them at first; since 2026-12-23 Home is the start and End the end on the Position slider, and 0 and 100 percent on the Volume slider, in either layout.) **File > Preferences...** (Ctrl+,) has **Slider Keys**, in the Keyboard category, that chooses between **Up is more** (the default) and **As Windows sliders** (Down, Page Down and End raise a slider; Up, Page Up and Home lower it). It is one choice for every Quill app at once. Right is always more and Left less, each key press tells the screen reader the new value, and Ctrl+Up and Ctrl+Down are not changed.
- **Where the player's own sounds play.** **App Sounds Play On...** in Preferences sends the earcons to the book's own device (the default), the system default, any sound card or headset by name, or nowhere. **Alt+Shift+M** (**Sound > App Sounds**) turns them off and back on. If the chosen device is unplugged the sounds play on the system default and the player says so once. **Sound > Audio Output Device...** (Ctrl+Shift+K) chooses where the book plays.

### The window and the keyboard

- **Winamp's classic keys.** X plays, C pauses, V stops (Shift+V fades out and then stops), B and Z step track or chapter, Left and Right seek five seconds (thirty with Shift) and T says the time elapsed or remaining, on the same letters as Quill Radio's Recordings player and QUILL Cast.
- **Alt letters that do not fight the menus** (2026-10-17). Alt+P pressed Play instead of opening the Playback menu, and Alt+V, Alt+W, Alt+F and Alt+N did the same to View, Window, File and Navigation. The menus keep their letters and the buttons moved: Play or Pause is Alt+A, Stop Alt+T, Previous chapter Alt+C, Next chapter Alt+X, Rewind Alt+R, Forward Alt+O, Where am I? Alt+I, Mute Alt+U, Speed Alt+D, Add Bookmark Alt+M, Remove Bookmark Alt+K, Equalizer preset Alt+E, Volume boost Alt+B, Normalize loudness Alt+L and Skip silence Alt+S. Some of these moved again for the Winamp keys and the new menus (see above): Equalizer preset is Alt+Q, Normalize loudness Alt+Z, and Where am I?, Volume boost and Skip silence have no Alt letter.
- **Arrows that belong to the focused control** (2026-10-17). In the Chapters tree Left closes a part and Right opens it, the sliders keep their arrows (so Left on the volume slider is quieter rather than a seek), and Left and Right change page on the Chapters, Bookmarks and Audio tabs.
- **The status bar.** State, Position, Chapter, Sleep and Backend fields (with a Title field first since 2026-12-23): F6 (**View > Review Status Field**) moves across them and Shift+F6 (**View > Read Status Bar**) speaks them all.
- **Tray and show-and-hide key.** The player lives in the notification area; **File > Minimize to Tray** (Ctrl+W) keeps it playing and Exit (Ctrl+Q) quits. **File > Show and Hide Key...** (Ctrl+Alt+Shift+H) chooses a key that shows and hides the player from any program; there is none until you choose one. Ctrl+Alt+Shift+P, the key it once had, belongs to other QuillVille apps; in QUILL Player it is Sound Presets now.
- **Mini Player and views.** **View > Mini Player** (Ctrl+Shift+M), **Compact Mode** (Ctrl+Alt+K), **Magical Mode** (Ctrl+Shift+G, a spoken welcome-back recap) and **Always on Top** (Ctrl+Shift+T).
- **Preferences** (Ctrl+,) gathers the sound card, App Sounds Play On..., Slider Keys, a "This session only" box, and a **Find a setting** box that also reaches the Audio page. (Since 2026-12-24 they are in categories; see "Preferences is in categories" above.)

### AI

- **Summarize This Chapter (AI)** and **AI Recap of Where I Am**, now on the **AI** menu and on the AI you choose (see "Choose Your AI" above); for pure audio they transcribe the passage first. Off in Safe Mode, and never run on protected BARD content.

### Help

- **Help > What's New** (Ctrl+Shift+F1) opens this changelog in your browser, on the same key as every other Quill app. Until this file was written, the player had no changelog and the command said it was not found.
- **Help > Find a Setting or Command...** (Ctrl+Shift+P, the Command Palette key; it was Ctrl+Alt+Shift+S until 2026-12-14) searches every menu; **Help > Get Help from Support...** (Ctrl+Alt+F2) writes a message to Community Access in your own mail program; **Help > Check for Updates...** (Ctrl+Alt+U) and **About** (Ctrl+Alt+A).

### Privacy and safety

- No network calls except to the sources you choose, and no telemetry. Safe Mode turns off every network source; local playback still works. BARD sign-ins and keys live only in the operating system's secure vault.
