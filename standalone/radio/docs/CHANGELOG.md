# Changelog

All notable changes to Quill Radio are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Quill Radio runs the same radio code as QUILL from the shared `quill` package, so features and fixes land in both at once; this repository carries only the wrapper, installer, icon, and docs.

## [4.1.0]

There was no public 4.0.2; its fixes are part of this version.

- **A leading The, A or An no longer hides a station.** If a search finds nothing,
  Quill Radio tries again without it, shows what it found and tells you.
- **Help always opens the guide.** If you installed without the documentation, the
  same page opens on the website.
- **Codex is no longer in Choose Your AI.** It is a coding tool, so only QUILL,
  QUILL Lite and Quill GitHub offer it now, and the download is smaller. If you
  had chosen it, choose another: your ChatGPT plan still works.
- **OK instead of Save.** A window that keeps your changes and closes now ends in
  **OK** and **Cancel**, in every QUILL app. Save is for windows that stay open.
- **Built on wxPython 4.4.0 (wxWidgets 3.4.0).** Quill Radio moves up from wxPython
  4.3.2, the toolkit that draws its windows, menus and lists. Nothing you use
  has moved and your settings carry over.
- **Closing Quill Radio while one of its windows is waiting for an answer now
  closes all of it.** Before, closing it from the taskbar, or when an update or
  Windows asked it to close, could leave it running with no window.
- **Post What's Playing to Mastodon.** Playback > Post What's Playing to
  Mastodon... (Alt+Shift+X) writes a post about the song and station and
  opens it for you to change. Nothing is sent until you press Post. The same
  command and key are in QUILL Player, QUILL Cast and Quill Radio, with the
  Mastodon accounts QUILL already uses.
- **Messages no longer hold a JAWS braille display.** A message shows for the
  flash time set in JAWS, then the line you were reading comes back by itself.
- **Follow Online Playlist** (Station menu, Alt+Shift+Y) keeps a whole public
  station list as one favorite. Opening it refreshes the list and says what
  was added, removed or renamed; when the source does not answer, the last
  good list stays. Its stations play guarded: MP3, AAC or audio-only HLS from
  public addresses, with no recording, song recognition, scheduling or
  automatic reconnection.
- **Sync Public Radio Library** (Station menu, Ctrl+Alt+F12) shares favorite
  stations, followed playlists, saved playlist stations, receivers or receiver
  presets between computers, one category at a time, through a folder you
  choose. You review every change; nothing syncs in the background, and
  private addresses stay on this computer.
- **Radio Receivers** (Ctrl+Alt+Shift+F7) also finds UberSDR and PhantomSDR
  receivers and reads their owners' notes. Listening and tuning is on the
  receiver's website; where an operator permits it, one confirmed listening
  session can be opened by hand. Radio does not confirm the frequency.
- **Repair Stream**, in a favorite's context menu, finds a new address for a
  station that moved, and keeps its name, order and pin.
- **Show Artwork**, in a podcast episode's context menu, shows the publisher's
  picture and text when you ask for it.
- **Audio Health** (Ctrl+Alt+Shift+M) shows the stream refill target: how much
  sound Quill Radio waits for after a gap. It rises when a station keeps running
  short.
- **Identify This Song** (Ctrl+K) says when it could not take a sample of the
  station, and points to Audio Health, instead of asking you again and again to
  keep listening. It asks you to wait only when you have just tuned in.
- **Community Picks** (Ctrl+Alt+0) always has the list that came with the app. It
  can use a newer list from the web, but only after checking that it came from
  Community Access; earlier versions could never check one. When it cannot use
  an online list, the window says so and Recent Problems gives the reason.
- **The AI commands on the Community menu keep working.** Ask (Ctrl+Shift+8),
  Which AI Am I Using (Ctrl+F8) and Choose Your AI (Ctrl+Shift+F8) could stop
  answering after you changed a setting or a key.
- **Install and restart now says what it is doing.** Quill Radio closes and a small
  window titled "Updating Quill Radio" follows the update in words and with a
  progress bar: waiting for Quill Radio to close, preparing, closing programs,
  installing the shared runtime or Quill Radio with its percentage, finishing.
  Each new step is spoken at most every thirty seconds. Cancel stops the
  update before anything is changed and is offered only while that is safe;
  when it goes, one sentence says why. Close, or Escape, closes only the
  window and never stops the update. When it is done, Quill Radio opens again and
  says "Updated to 4.1.0."; a failed update goes back to the version you
  had, as before, and says so. The installer runs quietly unless
  QuillVille's Options, Show Each Installer's Full Setup Window, is on.
- **A quieter first install from QuillVille.** It adds a desktop icon and leaves
  out the documentation. Running the installer yourself still shows every
  choice.
- **Two commands that failed now work.** Say or Type a Command and What Can I
  Say Here, in the Help menu, open their windows.
- **Pinned Listening and Mark Live Moment are off the Station menu.** The first
  kept a list that nothing could play, and the second saved times that no window
  showed. Their keys, Ctrl+Alt+Shift+F8 and Ctrl+Alt+Shift+F9, are free. Anything
  you saved is kept.

## [4.0.1]

- **Installs and updates are much faster.** Quill Radio now lays down about
  2,400 files instead of about 9,200 when you install it, and about 2,400
  instead of about 12,100 as a portable copy. Installing it, or unzipping a new
  portable copy, over an older one now also removes the files the older version
  left behind. Your stations, recordings and settings are not touched.

- **The family backup now carries everything you set up.** Back Up Family Settings now also carries Quill Radio's wake timer and reminders, station notes, channel alerts, receiver presets, favorite hotkeys, list columns, show speeds and listening statistics, and every other app's settings and content too: QUILL's macros, snippets, abbreviations and personal dictionary, QUILL Lite's and QUILL Scan's own folders, sound schemes, voices and Weather places. When the backup is saved, the app names each account you will sign in to again on the new computer, and anything large it left out, with its folder and size, so you can copy it by hand; the zip file keeps the same list in What is in this backup.txt. After the restore, the message names each account to sign in to again, by service and name, such as Mastodon or WordPress. Passwords and keys still never travel. A backup made before this change still restores. The Data Folder (a folder OneDrive or Dropbox keeps in step) now carries QUILL Lite's and QUILL Scan's own settings as well. The guide: https://www.quillforall.org/moving-to-a-new-computer.html

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

- **Moving to a new computer.** Station > Back Up Family Settings... (Ctrl+Shift+F10) saves the settings of every QUILL app on this computer in one zip file: your favorites, history, recording schedule and recording settings, Go To list, station tags, servers, YouTube saved items and quick actions, and the other apps' settings too. On the new computer, Station > Restore Family Settings... (Ctrl+Shift+F11) says which apps' settings the backup changes, asks you to close any other QUILL app that is open, and writes nothing until you choose Yes; then close Quill Radio, and the settings are put back when it next starts. It is the same file QuillVille's Tools menu makes, and QuillVille is not needed. Recordings, caches and logs stay behind, and so do passwords and sign-ins, which Windows keeps for one computer only. Back Up Stations and Settings (Ctrl+Shift+U) still makes Quill Radio's own backup, with recordings if you want them. The guide: https://www.quillforall.org/moving-to-a-new-computer.html

- **What's New always opens.** Help > What's New (Ctrl+Shift+F1) could say "What's New in Quill Radio was not found in this build." The installer put the changelog in the optional Documentation part, so a Compact install, or a Custom install with Documentation unchecked, had none, and an upgrade kept that choice; and Quill Radio opened from another QuillVille app, such as QUILL Cast, looked for it in that app's folder. Now the installer always installs the changelog, Quill Radio opened from another app finds its own files and reports its own version, and a copy with no changelog opens the Quill Radio changelog on quillforall.org and says so.

## [4.0.0]

Quill Radio 4.0.0 follows 3.0.4. There was never a public 3.1 or 3.2: the work first prepared under those numbers is part of 4.0.0, and is listed below with the rest, newest first.

- **The Project Gutenberg audiobook list is downloaded when you ask, so it is always current.** It is no longer built into Quill Radio, where it was only as new as the release. The first time you open Quill Radio it asks once whether to download it, which takes up to a minute in the background while you keep listening; Not now is remembered. Station > Refresh Audiobook List (Ctrl+Alt+F11) downloads the newest list at any time, and until it is downloaded the Project Gutenberg branch of Browse Stations has one row, Download the Audiobook List. You hear how many books arrived. If a download fails or looks incomplete, Quill Radio says why and keeps the list you have. A book is now a folder of all its recordings, in order, instead of only the first one. Nothing is downloaded in Safe Mode.

- **Add an Audiobook Collection (Community menu, Ctrl+Alt+F9).** Adds a whole set of free LibriVox audiobooks in one step: Most Popular, Children's Classics, Mystery and Detective, Science Fiction, Adventure, or Poetry and Short Stories, each holding the books LibriVox listeners download most. Quill Radio says how many books it is about to add and how many you already have, and adds nothing until you say so; then it says one line, such as "Added 48 audiobooks from Children's Classics. 2 were already in your list." Each book becomes a podcast you follow, one episode per chapter, in Subscriptions > Audiobooks, shared with QUILL Cast. If the collections cannot be reached, the last copy Quill Radio saved is used, and nothing is fetched in Safe Mode. User guide: "Add an Audiobook Collection, step by step".

- **A fresh station catalogue, kept fresh.** The catalogue of stations that comes with Quill Radio is built new for 4.0.0, so browsing and searching work offline from the first minute. Station > Update Station Catalog (Ctrl+Alt+Shift+G) refreshes it in the background while you listen, and says one line when it is done. If one source fails part-way, its stations stay as they were while the others update, and an interrupted update never loses the catalogue. When Quill Radio starts, it refreshes only a catalogue that is out of date.

- **Audiobookshelf: your own audiobook server.** Connect your own Audiobookshelf server and its audiobooks and podcasts appear in Browse Stations under Audiobookshelf: Continue Listening, Titles, Authors, Recently Added and Search This Library, with each book's chapters. Play resumes where you left off on any device, and your place goes back to the server every 30 seconds, on pause and on stop, so the phone app keeps up; a finished book is marked finished. When the server cannot be reached, playback carries on and your place is sent later, never over a newer one. Sign in with a username and password or an API token, kept in Windows' Credential Manager. HTTPS by default, including an address under a path such as /audiobookshelf; plain http only on your own network or Tailscale, after a warning, and refused for a public address; a certificate Windows does not recognize can be trusted by its fingerprint, and a changed one is refused. Station > Audiobookshelf Servers... (Alt+Shift+K). One connection serves Quill Radio and QUILL Player. Safe Mode turns it off. See Chapter 18 of the user guide.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and Quill Radio never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while Quill Radio is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Preferences, or in Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart Quill Radio. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and Quill Radio cannot reach it, Notifications says so once, and Quill Radio still never starts a second voice over your screen reader.

### F1 answers for every control (2026-12-23)

Every control in every Quill Radio window, the Tutorials window included,
now has F1 help of its own: check boxes, page tabs and each button of the
player panel too. F1 reads the help for the control you are on first, then
what the window is for. In Recording Settings and Download Preferences, F1
says the same thing as the settings' own descriptions.

### Menus give their window IDs back (2026-12-24)

Rebuilt menus, popup menus and the windows Quill Radio opens as you work, such
as the AI and YouTube comment windows, now give their window IDs back when they
close. Earlier builds could run out of window IDs during a long session and show "Out of window IDs".

### Night mode and Effects off in Recordings (2026-12-24)

The Recordings player answers two more of the family's keys: **Shift+N** turns
the Sound Enhancements Night mode on or off and says which, and
**Alt+Shift+0** sets every Sound Enhancement aside to compare, saying "Effects
off", then "Effects on". The same keys work in QUILL Player and QUILL Cast.

### The time, the end and volume presets in Recordings (2026-12-23)

The Recordings player answers the keys QUILL Player and QUILL Cast answer,
the same in all three: **Alt+Shift+1**, **2** and **3** say the time so far,
the time left and the length, whatever T shows (Shift+T says the length too);
**Alt+Shift+5** says the play order and the volume, changing nothing;
**Alt+Shift+6** the title of the recording playing;
**Shift+R** plays the last 10 seconds, to check the end; **Alt+Shift+J** jumps
by an amount you type, such as +5:00 or back 2:30, and **Alt+J** repeats it;
**Alt+Shift+7**, **8** and **9** set the volume to 33, 66 and 100 percent.
Home and End on a Volume slider are now 0 and 100 percent.

### R is Repeat and S is Shuffle, as in Winamp (2026-12-23)

In the Recordings list, **R** now steps through repeat and **S** turns
shuffle on and off. They were the other way round from Winamp's own keys.

### Move to Position (2026-12-22)

The Favorites tree offers Move to Position: top, bottom or a number. Cancel leaves it in place.

### Radio Receivers: Scan Band, compressed audio and the receiver's website (2026-12-22)

- **Station > Receiver Dial > Scan Band** (Alt+Shift+4) moves upward from the
  current frequency by the current mode's tuning step, two seconds on each, and
  stops on the first strong signal. It tries at most 32 positions, never wraps
  at a band edge and opens no new connection. If it finds nothing, choose it
  again to carry on. Stop Scan (Ctrl+Alt+Shift+5) or a manual tune ends it.
- OpenWebRX receivers that send synchronized IMA ADPCM compressed audio now
  play. Other compressed audio still gets one plain sentence and nothing plays.
- Radio never changes a public receiver's profile, because that can interrupt
  other listeners. To change band on an OpenWebRX receiver whose operator
  allows it, select it in **Radio Receivers** and choose **Open Receiver
  Website**, change the profile there, then stop and Listen again. Radio opens
  the site only when you choose that button.

### Favorites presentation and shared Lineups safety (2026-12-22)

- Favorite pins stay within their folder; hidden stations can be revealed and restored without deleting them. Exports retain all stations.
- Lineups rejects stale numbered movement choices and shares the single-row move calculation.
- Favorites and Lineups support named presentation views, per-view display names, reversible hiding, pins and reset, without rewriting media metadata or playback.
- Search Stations results and loaded station-only Browse tree folders share private stable-identity arrangement settings; mixed or unresolved folders retain directory order.

### Send a recording to Quill Converter for Auphonic (2026-12-21)

- Added **Process with Auphonic in Quill Converter...** (Alt+Shift+Q) to the
  Recordings menu and the recording context menu. It puts the selected
  recording, or every marked one in list order, in Quill Converter's queue.
  Quill Radio uploads nothing. Quill Converter asks before every upload.
  Quill Radio sends nothing while **Auphonic (beta)** is off in Quill
  Converter or in Safe Mode, and says how to turn it on.

### Public receivers and Victor round trips

- Added **Station > Radio Receivers** (Ctrl+Alt+Shift+F7) for public FM-DX
  and KiwiSDR discovery, operator notes, access states, manual entries,
  cache/failure reporting and browser handoff.
- Added FM-DX Preview and Apply tuning with guest-control rechecks,
  confirmation, RDS/signal reporting and named receiver presets.
- Added Victor Reader Stream XSPF review and export, ooTunes exclusions,
  duplicate collapsing, atomic writes and return-import review.
- Added named pinned listening slots, audition-state controls, live-moment
  persistence, listening-note Markdown/HTML export and listening-queue XSPF
  export. Added shared device-routing policy for output, monitor and capture
  transitions.

### Spotify player startup (2026-12-16)

If the Spotify player cannot open, QUILL now closes the local player
resources before you try again.

### Transcribe Recording (2026-12-16)

- Select one finished local recording and press **Shift+F10**, then **T**.
  Radio opens the file in QUILL Transcribe when available. The dialog
  waits for your choices and asks before sending audio to a cloud service.

### Menus in long listening sessions (2026-12-16)

- You can open **Recently Played**, your favorites and the tray menu
  repeatedly. Radio releases the old rows and keeps the station list in
  the Station menu separate from the tray.
- Changing a shortcut rebuilds the menus. The new choices replace the old
  ones. Old shortcuts no longer build up as you make changes.

### Progress in the status bar (2026-12-15)

- **Pause** (Alt+P) holds a job at its next safe break. **Resume** (Alt+E)
  continues from that point. Details and F1 explain what you can do.

- **A Progress cell** in the status bar says what is running in the background
  on this computer in any QuillVille app, such as a recording being transcribed
  or a speech model downloading. Enter opens the family's Progress window.
- **Help > Say Progress** (Ctrl+Shift+PageDown) speaks it in full words, and
  **Help > Progress...** (Ctrl+Shift+PageUp) opens the window: the same keys as
  in QUILL, QUILL Lite and QUILL Transcribe.

### Read by speaker or section (2026-12-16)

Moving between speakers and sections is faster in long transcripts.
If a saved transcript is unreadable, opening its notification gives you
one explanation. Your original stays untouched.

Press **Alt+N** in a read-only transcript to explore the commands.
Use **S** to skip to a change of speaker or **Alt+S** to stay with one
person. Press **W** to ask where you are. **F2** renames a speaker.
**V** controls names and **T** chooses timestamps. **Alt+A** saves
every turn in your chosen format. Timed captions keep their times.

### Open a transcription notice

Open **Help > Notifications...** with **Ctrl+Alt+Shift+F3**. Press Enter on a
notice from QUILL or QUILL Transcribe.

Press **Enter** on a shared notification to open the transcript reader or
select the exact failed job or download in **Progress**. **Shift+F9** shows
recent downloads across sessions.

### One speed scale for every Quill app (2026-12-15)

- **Speed now goes up to 5 times, a quarter step at a time.** Play Faster,
  Play Slower and Normal Speed work on recordings, videos and podcast episodes
  from 0.25 to 5 times; it stopped at 4 before.
- **Set Speed...** (Ctrl+Alt+Shift+Up, on the Playback menu, the player window
  and in the Command Palette) takes a speed, such as 2.5, or a change: x2, /2,
  +0.5, +20%, or 150% for 1.5 times. If it cannot read what you typed it says
  why and nothing changes.
- **Speed Steps...** and **Fastest Speed...** in Preferences are shared by
  every Quill app: choose fine steps of 0.05, a step of your own or a
  percentage, and a fastest speed of up to 100 times with the pitch kept.
- A speed Quill Radio remembered before loads exactly as it was.

### Every letter in a menu chooses one row (2026-12-14)

- **Pressing a row's underlined letter now chooses it in the View, Audio and Community menus**, with every optional part of Radio switched on. Where two rows shared a letter, Windows only moved between them. The rows that moved: **Station Catalog Status** is now A in View; in Audio, **Play Described Audio** is P, **Forget Every Station's Own Volume** is F, **Background Station on Another Device** is G and **Mirror to Another Device** is R; and **Community Picks** is C in Community. Their shortcut keys are unchanged. The Station, Playback and Help menus have more rows than the alphabet has usable letters, so some of their letters are still shared.

### Enter works on lists in two windows (2026-12-14)

- **Enter turns a source on or off in Search Sources**, and **Enter on a test edits it in a Lineup's Edit Rule window**; before, Enter closed the window instead.

### No more QuillVille menu (2026-12-01)

- **The QuillVille menu (Alt+Q) and the tray's Open Quill Weather row are gone**, with the menu's Ctrl+Alt+Shift+F7 to F11 keys. Open the other QuillVille apps from the Start menu. Features that hand a job to another app, such as Dictate Here, are unchanged.

### Radio now closes promptly (2026-11-28)

- **Exit no longer waits for a station-catalogue download.** After File > Exit the window went away but the program could stay running for 20 to 30 seconds while a catalogue refresh finished downloading. Closing now tells that refresh to stop at its next page and to leave your catalogue exactly as it was.
### Find Streams: your catalogue first, and a sound when a long scan is done (2026-11-28)

- **A station name is matched in your local station catalogue before anything is asked of the internet.** If the catalogue on this computer holds the station, Find Streams lists it at once and contacts nothing. Those rows say "Not checked" and that they came from the catalogue; Test checks one before you use it. If the catalogue holds nothing, or is switched off, the public directories are asked exactly as before.
- **A scan that took six seconds or longer and found streams now ends with a short rising sound**, so you can start a scan, look away, and know it is finished. A short scan makes no sound, because the list arriving is the answer. It is the fourth Find Streams cue (Sound Scheme: "Find Streams finished a long scan and found streams") and follows the same *Play sounds while Find Streams searches* switch, which never silences a sentence.

### Where Is the Sound? (2026-11-24)

- **Audio > Where Is the Sound?** (Alt+Shift+A) says once, when you ask, what
  is playing and the device it is on by its Windows name, with "System default"
  followed by the device that is the default today. A chosen device Windows
  does not list as connected is said to be so. It also names a background
  station or mirror and its device, says that recordings take the stream
  itself, and names another QUILL program listening on the microphone (FUX-03).
- **A device that could not be opened is remembered for the session.** Where
  Is the Sound? says which one it was and, once it is connected again, that
  Output Device (Ctrl+Shift+D) sends the radio back to it. Nothing moves by
  itself.

### An interrupted recording is named, and resuming never overwrites (2026-11-28)

- **Resume Recording** now says which recording stopped, when it started and was
  due to end, how much it recorded and where that part is kept, instead of asking
  about "minute(s)". Resume records the remaining time as a separate file (never
  a duplicate " (2)" of the first); Skip records nothing more; neither deletes
  what was recorded. With several, **Resume Recordings** lists each station, its
  start, how much it recorded and how much is left (FUX-05).

### Browse Stations says when a station may not play (2026-11-28)

- **A station in the Browse Stations tree** whose directory could not play it
  the last time it checked now ends "may not be playable", as the same station
  already did in Find Stations' results. Healthy stations say nothing extra
  (FUX-13).

### Browse by Place (2026-11-28)

- **By Place** is a new branch of Browse Stations: a country, then a city, then
  the stations around it. Each country opens with **Everywhere in** that country
  (all its stations, then by region), then its larger cities; each city opens
  with **Random station from** that city, then its stations, most-listened first.
  A small city widens its search from 40 to 120 kilometres, and the random row
  says how far it looked.
- There is no location lookup. You choose the place, so "near me" means the city
  you pick, and nothing about where you are is read or sent. The list of cities is
  built into the program; the only network request is one Radio Browser search by
  distance from the chosen city's centre. Radio Garden is not used.
- Like every branch, it can be switched off in Choose Browse Sources, and it is
  empty in Safe Mode.

### The Now playing box says more (2026-11-28)

- **The player's Now playing box** shows the same lines as QUILL Cast's: what
  is playing, the chapter you are in, the position with how far through you
  are ("18:30 of 58:00, 39:30 left, 31 percent"), and speed and volume.

### Ideas from StreamSift

Several things arrive together, each an idea from StreamSift, a screen-reader-first
stream finder by Andre Louis (github.com/OnjLouis/StreamSift, MIT). Thank you.

- **Play Random Station and Play Random Favorite** (Alt+Shift+O and
  Alt+Shift+R, 2026-11-27). Put something on without choosing. Play Random
  Station picks from the list you last searched or scanned, or from your
  favorites when none is open; Play Random Favorite always uses favorites. It
  never plays the same station twice in a row when there is a choice, and says
  what it picked in one sentence.
- **Reopen Last Results in Find Streams** (2026-11-27). Close Find Streams to
  listen to a stream and the list is gone; now the last results are kept, with
  the sort order, the filter and the row you were on. When Find Streams opens
  with results waiting it says so, and Reopen Last Results (Alt+P) puts them back
  without scanning or playing anything. A new scan replaces them, a search that
  finds nothing clears them, and a damaged or missing saved file is ignored
  without a word. Alt+Shift+O in the list plays a random stream from the rows
  shown.
- **Sounds and names while Find Streams works** (2026-11-27). A soft sound every
  two seconds during a long scan, a different sound when a search finds nothing,
  and another when it could not finish. While links are checked, each stream that
  reports a name shows it ("Checking KEXP."), and the name is spoken at most once
  every two seconds. One new switch in Preferences, Play sounds while Find
  Streams searches, turns the three sounds off; the sentences are still said.
- **Find Streams takes a station name, and can try other ways** (2026-11-27).
  Type `kexp`, `bbcradio4` without spaces, or `kexp.mp3` with an ending, and the
  public directories (Radio Browser, IPRD and Radio Garden) are searched by name, ignoring
  spaces and punctuation, instead of the name being sent to the website scanner.
  A name that matches one of your recent websites first asks whether to check
  that site again. A new setting, Try other ways when a website has no stream
  (off by default), lets a website with no stream fall back to the directories.
  The result always says which way found it. Quill Radio has no browser-assisted
  way, so that step is not part of it.
- **Radio Garden stations in Find Streams** (2026-11-27). Paste a Radio Garden
  station page, such as https://radio.garden/listen/kexp/Zk1UxX-Y, and Scan finds
  the station's real stream, checks it is live audio and lists it, saying "Found
  by Radio Garden." A typed station name is searched there too, with the other
  directories. Radio Garden has no official public interface, so only the three
  addresses its own page uses are read, only for what you type or paste; a
  station with no stream, or a refusal, is one plain sentence. Safe Mode
  contacts nothing.
- **More places to find audio in Find Streams** (2026-11-27). The address box
  also takes a podcast feed (the audio of each episode), a public Internet
  Archive item (its audio files), a page that embeds audio, and a public open
  directory (an "Index of /" page), and lists the audio files as tracks. Sort and
  Filter adds Format, Size and Date, and names sort with case ignored and numbers
  by value, so "Track 2" comes before "Track 10". Each row says its name, format,
  size and date as you reach it. Select several files and press Enter to play
  them in the order shown, one after another. Only public web addresses are
  read, after the site's robots.txt, with at most 500 files and one megabyte of
  page; torrents, web seeds and video are not offered.

### Chapters for streamed podcast episodes (2026-11-27)

- **A podcast episode you stream** gets its file's chapters when QUILL Cast
  has it in its playback cache, with the real names, M4A as well as MP3.

### Chapters read title first (2026-11-27)

- **Each row in Chapters reads title first**, then its time, its length and
  its place: "Introducing layers, 5:31, 4 minutes 10, 3 of 9". A chapter with
  no title reads "Untitled", and the one playing ends with "playing".
- **A podcast episode's chapters no longer say "video" or "uploader".** The
  list is "Chapters in this episode", published by the podcast.
- **Where Am I?** (Ctrl+Shift+W) ends with the percentage through, rounded
  down, when the length is known. Pressed twice quickly, it copies what it
  said, as it does in QUILL Cast.

### Open in QUILL works in the transcript window (2026-11-24)

The transcript window's Open in QUILL button was always dimmed, because
nothing in Quill Radio answered it. Now it saves the transcript as a Markdown
document in Documents, in a folder called Quill Radio, naming the video and
the moment your cursor is on, and opens it in QUILL with the cursor on that
line (in QUILL Lite when QUILL is not installed). Radio says where it saved it
first; with neither editor, it stays saved and Radio says so (FUX-02).

### An empty Favorites list says how to fill it (2026-11-24)

- **A line before an empty Favorite stations list** names the two ways to a
  first station, with your keys: "No favorite stations yet. Browse Stations
  (Ctrl+B) finds one online, or Add Custom Station (Ctrl+N) takes its
  address." While the list is empty, the window
  opens with your cursor on that line instead of on a silent, empty tree. It
  is never spoken by Radio, only read when you reach it, and it goes away
  when you keep your first station (FUX-09).

### F1 on Favorites says what Enter does on this row (2026-11-23)

F1 on the Favorites tree now also says what Enter does on the row you are on:
on the playing station it pauses, on a paused one it resumes, and on a folder
it plays nothing. It also names a station marked for move and reads your note.
### The chapter keys land where they say (2026-11-23)

- **Next Chapter in the last chapter** says "This is the last chapter." and
  stays put. It used to jump back to the start of the chapter you were in and
  announce it as if it had moved.
- **The chapter keys find the chapters the Chapters list finds.** When nothing
  was published, Ctrl+Shift+. and Ctrl+Shift+, now move through the file's own
  chapter marks, or the chapters QUILL Cast worked out, instead of saying there
  are none. Worked-out chapters are said with "estimated".
- "This has no chapters." replaces "This video has no chapters.", which was
  said for podcast episodes, recordings and files too.
### Saves and exports say where, once (2026-11-23)

- Exports name the file and its folder: "Exported 42 stations to
  quill-radio-favorites.m3u in Music." The same goes for a favorites folder, a
  Local Media playlist, podcasts to OPML, Find Streams' Save as Playlist, the
  calendar, listening statistics, a backup and a snapshot. Each is kept in
  Activity (Shift+F9) with Open Folder.
- A single download says "Saved Chapter 1 as chapter-01.mp3 in Middlemarch."
  rather than reading out the whole folder path, and the queue no longer adds
  "1 saved." after it. A batch says how many saved and failed, and the folder
  when they all went into one, and is kept in Activity.
- Songs saved from the time-shift buffer are kept in Activity with Open Folder.
### The update offer waits until you stop listening (2026-11-24)

The daily update check used to open its window as soon as it came back,
which at launch was right on top of the station Quill Radio had just
resumed, and it could open during a recording or while Radio sat in the
tray. Now the offer waits: never in the first minute, never while a
station plays or a recording runs, never while you are typing, and never
while Quill Radio is not the window you are using. It waits about 20
seconds more after you stop. While it waits, the status bar and Update
History say once what is waiting, and nothing is spoken over the station.
**Help > Check for Updates** opens the waiting update at once. On Beta and
Dev, "Update downloaded" is written on the status bar instead of spoken.

### Infinity or NaN in the settings file no longer stops Radio (2026-11-20)

A hand-edited or damaged settings file with `Infinity` or `NaN` in a number
(the volume, OptiLab, a source list's version) stopped Quill Radio opening.
Radio now keeps every choice it can use, uses defaults for the rest, copies
the file beside itself before anything can save over it, and says once
where the copy is.

### Shared choices, and settings that stick after closing (2026-11-20)

With *Share these choices with my other Quill apps* on, changing *Announce
dialog transitions* in Preferences now reaches your other Quill apps; before,
only turning sharing on or off did. Radio also picks up a newer shared choice
when it starts, saves it and says so, as QUILL Cast does. A setting saved
just as Radio's window closed can no longer be undone by an older save still
being written.

### Recordings are kept safe through crashes, reconnects and Stop (2026-11-20)

- **Crash recovery never replaces a recording.** When Quill Radio starts after a
  crash, it moves recordings left in the temporary folder to your recordings
  folder. If a recording with the same name is already there, both are kept and
  the recovered one is named with " (2)". Before, the recovered file replaced
  the one you had. This also holds when the folders are on different drives: a
  copy that fails leaves both files as they were.
- **Raw recordings are recovered too.** Recovery now finds every kind of file
  the recorder writes, including raw captures such as .aac and .mka. A
  recording made for a schedule with its own folder goes back to that folder.
- **Stop All stops a recording that is reconnecting.** A recording whose
  stream dropped stays stoppable at every step of getting back on air. Before,
  Stop All could miss it while the new connection was starting, and it went on
  recording.
- **The recording limit holds while a recording reconnects.** A recording that
  is reconnecting keeps its place. If you have set a limit, a new recording
  waits instead of taking that place, and a scheduled one is held and tried
  again in its time window, as it is when the limit is reached.
- **A change of time zone or daylight saving no longer changes how long a
  recording runs.** Recording lengths are measured as elapsed time. File names
  and schedules still use your local time.
- **The Recordings window opens with a daily schedule.** Its summary line
  failed when any daily or weekly schedule was turned on, so the window did not
  refresh. It now says when the next recording starts.
- **Time left is right after a reconnect.** A 60-minute recording that
  reconnected after 50 minutes said "less than a minute left". The status bar
  and the Recordings window now count down to the real end.
- **A deleted schedule does not start.** If you delete or change a schedule
  while its recording is starting, that recording does not start.

### Add a Folder: type or paste the path, and choose about subfolders (2026-11-09)

Chris Nova asked to type the path to a folder, such as `d:\other files\downloads`,
and have Local Media find all the music in it. **Add a Folder...** (Ctrl+Alt+O,
in the Local Media window and on the Local Media branch of Browse Stations) now
opens a small box instead of going straight to the Windows folder picker:

- **Folder:** type or paste the path. File Explorer's Copy as Path quotes are
  taken off, and `%USERPROFILE%` and `~` are understood. **Browse...** still
  opens the Windows folder picker.
- **Include subfolders**, checked by default as before: unchecked, only the
  files right in the folder are added, and the playlist keeps that choice
  every time it looks at the folder again (Follow the Folder and Check the
  Folder Now).
- **Keep up with the folder**, shown when the folder makes a new playlist and
  checked by default as before.
- A path that is not a folder is said next to the box and the box stays open.
- The result says what the folder held: "Made a playlist called downloads,
  with 42 audio files and 3 videos."
- The box offers the last folder added this session.

(`quill/ui/radio/local_media_folder_dialog.py`, `quill/core/radio/local_media_files.py`
`clean_folder_text`, `folder_problem` and `describe_found`, and `Playlist.subfolders`
in `quill/core/radio/local_media.py`.)

### Change how requests are understood (2026-11-09)

- **What Can I Say Here?** (**Ctrl+Alt+Shift+F1**) has **Change How Requests
  Are Understood...** (**Alt+H**): it asks the Jev question again, says your
  current answer first, keeps it on Escape, and tells you where requests go
  now. The question used to say you could change your answer at any time,
  though nothing let you (#1819).
- **No more "Use My Own AI Instead" in Quill Radio.** Asking your own AI is in
  QUILL and QUILL Lite; in Quill Radio that choice sent nothing, silently. The
  question now offers Use Jev or Match on This Computer Only.

### Say or Type a Command can ask Jev (2026-11-09)

- When the matcher on your computer is not sure what you meant, Say or Type a
  Command (**Alt+F11**) can ask Jev, TypeSafe's decision model, to pick one of
  Quill Radio's commands. You are asked once first, and "Match on This
  Computer Only" is an equal answer. Jev is offered when this computer is
  signed in to QUILL's free AI (in QUILL or QUILL Lite), through Community
  Access's service, or when you stored your own TypeSafe key.
- Only the words you typed, the app's name and the ids of the commands Quill
  Radio can do right now are sent; never stations, places or accounts. The
  service keeps counts, never what you typed.
- Clearer descriptions for the commands Jev mixed up most often: Volume
  Boost, What's Playing and On Now, Record a Station and Record, the Sleep
  Timer and Favourite.
- Known: "turn the radio off in half an hour" still stops the radio, and "save
  this station to my list" opens Browse, because the matcher is sure of itself
  and never asks Jev. Use the Sleep Timer and Favourite This Station by name or
  key instead.

### Say or Type a Command (2026-11-08)

- **Say or Type a Command (Alt+F11)**, in the Help menu: type what you want
  ("a lot louder", "play favourite 3", "what song is this") and press Enter.
  It only does what Quill Radio can do right now, and recording asks first.
  It is Alt+F11 here rather than F11 because F11 is Video > Full Screen.
- **What Can I Say Here? (Ctrl+Alt+Shift+F1)**, in the Help menu: everything
  you can ask for right now, by menu, with an example and a key each.

### Ideas from BlindRadio

Seven things arrive together, each an idea from BlindRadio, a screen-reader-first
radio player by serrebidev (github.com/serrebidev/blindradio, MIT). Thank you.

- **More networks, straight to the broadcaster's stream** (2026-11-07). Networks
  now lists every channel of the BBC, the ABC by region, Minnesota Public Radio
  and YourClassical, WFMU, WFUV, Radio Swiss, Global's UK brands (Capital, Heart,
  Smooth, Classic FM, LBC, Radio X, Gold), Triple M, ARN, NZME, K-LOVE, Air1, Big
  R Radio, NTS and its Infinite Mixtapes, Nightride FM, Power Hitz, Radio Record,
  PulsRadio, Sunshine Live and Planet Radio: 516 channels, each checked to play.
  Their folders say how many channels they hold and open at once, because the
  list comes with Quill Radio. Two new groups, Commercial radio and Christian
  radio. The list is BlindRadio's, used under its MIT notice.
- **IPRD, the open Public Radio Directory** (2026-11-07). A new Browse Stations
  branch: about 24,000 stations by country and by genre, a hundred at a time.
  Find Stations searches it, and the network channels too. TuneIn no longer
  lists a station twice when it is both local and in a category.
- **What the Station Played** (Alt+Shift+H, 2026-11-07). The station's own list
  of what it played, with start times, beside your Song History, for KEXP, the
  BBC, Radio Paradise, Live365, laut.fm, Triton (StreamTheWorld) and AzuraCast
  stations. Only fetched when you ask.
- **Song marks in the time-shift buffer** (2026-11-07). Each song is marked as
  it starts. Previous Song and Next Song (Alt+Shift+Left and Right) jump between
  them, Which Song Is This? (Alt+Shift+W) says where you are, and Save Songs
  from the Buffer (Ctrl+Alt+F5 to F8) writes this, the previous, the next or
  every song to its own file, untouched.
- **Steadier stations, and a buffer length per station** (2026-11-07). A
  station that keeps running dry now waits longer before it plays again (3,
  then 9, then 15 seconds) instead of stuttering, and goes back to normal after
  a clean minute. A favorite can keep its own time-shift length (Alt+Shift+T).
- **Tune as you move through stations** (Alt+Shift+U, 2026-11-08). Off until
  you turn it on. The station you stop on in Favorites, Browse, Networks or
  Search plays after a moment, with a soft hiss while it connects, and the
  stations either side stay connected so the next step is quick. Enter keeps
  the station; stations you only pass are not added to Recently Played or Song
  History. Go to Playing Station (Alt+Shift+P) finds its row again. Every part
  is a setting in Preferences.
- **Scrobbling, and AudD for Identify This Song** (2026-11-07). Send the songs
  you hear to ListenBrainz, last.fm or Libre.fm; each is off until you turn it
  on and sign in, and a song counts after a minute heard. Identify This Song
  can ask AudD instead of AcoustID, with your own AudD token.

### First prepared as 3.2.0 (2026-10-03)

This work was prepared as 3.1.1, then as 3.2.0, and never published under either number. It is part of 4.0.0, grouped by subject; a date in brackets says when a change arrived.

**The two things that stopped an update from arriving.** Check for Updates now reads the version this computer actually installed instead of the version the shared runtime happens to carry, so it stops offering an update you already have; and Install and restart survives the launcher closing, so a one-click update installs instead of quietly doing nothing. **Five new things, and fourteen fixes.** Quill Radio checks your subscribed podcasts on its own and tells you what arrived, in the way each podcast asks for; there is a list of everything you have been told; you can leave yourself a note on any station or podcast; and Ask QUILL Radio answers questions about what is playing, on the ChatGPT plan you already pay for; and a Website button beside Play and Stop opens the station's own site. Then: the sound card switches, or says why it cannot and puts the setting back; Windows Media gets a route to a device of its own; Preferences names only the engines this copy has; a minimized window comes back when its menu item or key asks for it; a stale "start with Windows" entry is repaired by the installer rather than waiting for a launch; Preferences opens in a blink instead of two seconds; and four smaller things that came in the same week. **Also from that work:** Apple's podcast categories fill up and the Podcast Index says why when it cannot; browsing long lists stays smooth; Preferences has Find a setting; Undo History lists the last ten things you can take back; and a few choices can be shared with your other Quill apps.

### Connecting to Spotify works, and says why when it cannot (2026-11-04)

- **Connect now opens your browser.** After you typed a Client ID and chose
  Connect, Quill Radio said it was opening your browser and then did nothing.
  The sign-in was being handed to the background worker the wrong way, and
  stopped before the browser could open. So no sign-in ever finished, and
  nothing Spotify could play. Fixed in Quill Radio and QUILL Cast.
- **The sign-in window shows the exact redirect address** your Spotify app must
  list, with a Copy Address button, and every failure is one plain sentence
  saying what to do.
- **Show Diagnostics** reports your Spotify setup and every step of the last
  sign-in attempt, with Copy Diagnostics for an email to support. It never
  shows a password or token.

### AI menu and the station catalogue (2026-11-03)

- **One AI menu, the same in every app** (2026-11-03). The AI menu now reads in four groups, in the same order in every QuillVille app: the ways to ask; what this app's AI does; Which AI Am I Using and Choose Your AI; and **Accounts and Usage**, a submenu holding Use My Own AI Key, Use My ChatGPT Subscription, Usage and the Privacy Agreement (and, where the app has them, Connect or Sign Out and Web Searches Left). Every command keeps its key wherever it now sits.
- **Your own key is not only OpenAI** (2026-11-03). Before you have saved a key, Choose Your AI's own-key row now names every service it can use: OpenAI, Google Gemini, Anthropic Claude, OpenRouter, Ollama Cloud, a service of your own, or Ollama on this computer, which is free and sends nothing. It used to say only OpenAI.
- **The station catalogue builds again** (2026-11-03). A book the Gutenberg list returned twice stopped the catalogue that ships with Quill Radio from being built; a repeated book now keeps its first listing.

### Late October (2026-10-27 to 2026-10-31)

- **A second sound scheme: VS Code Signals** [2026-11-02]. Quill Radio plays
  the QUILL family's sound scheme, and there are now two: Ink, still the
  default, and VS Code Signals, the accessibility signal sounds from Visual
  Studio Code, used under the MIT licence. Choose in the Sound Scheme window
  of QUILL or QUILL Lite, or in QUILL's setup wizard, and Quill Radio plays it
  from the next time it starts. Anything it has no sound for stays quiet, or
  is spoken instead.
- **Enable or disable many schedules at once** [2026-11-02]. In Schedule
  Recording, with schedules marked, the Enable or Disable button (Alt+L)
  reads "Disable 3 Marked" or "Enable 3 Marked" and switches every marked
  schedule the same way, with one sentence saying how many changed. The
  Shift+F10 menu offers Enable N Marked and Disable N Marked.
- **Add many stations to Favorites from Browse Stations** [2026-11-02].
  Any station row can now be marked with period, not only rows Delete can
  remove. While stations are marked, the Add to Favorites button reads "Add
  3 Marked to Favorites" and Alt+O adds them all from anywhere in the window,
  with one sentence saying how many were added and how many were favorites
  already. The button's access key is now O in every state; it used to
  change to F, which Refresh also uses.
- **The Remove button counts your marks in Radio Recordings** [2026-11-02].
  While recordings are marked it reads "Remove 3 Marked..." and can be pressed
  from any row, so the button and the Delete key always do the same thing.
- **Split a recording you already have into songs** [2026-11-02]. Radio
  Recordings has Split into Songs (Alt+Shift+T), on the Recordings menu and on
  a new Shift+F10 menu for the list. Quill Radio now notes the song changes
  while it records even with automatic splitting off, and keeps them beside
  the recording; Split into Songs cuts the recording at them into a folder of
  "Artist - Title" files with a straight copy, and keeps the recording. With
  recordings marked it splits every marked one, and says one sentence with
  the count at the end. A recording with no song changes noted says so.
- **A folder for each scheduled recording** [2026-11-02]. Schedule Recording
  has a Save in folder field (Alt+V) and a Browse button (Alt+B), so the
  Saturday jazz show can go in one folder and the news in another. Leave it
  empty to use the folder from Recording Settings; schedules you already have
  keep recording where they did. A folder that cannot be written to is turned
  down when you add the schedule, not when the show starts. Duplicate copies
  the folder, and Radio Recordings lists what lands there.
- **Search All Sources leaves hidden sources alone** [2026-11-01]. A source
  you turned off in Choose Browse Sources is no longer asked when you search,
  just as it is not opened when you browse.
- **Watching the video for changes** [2026-11-01]. Video > Start Watching
  for Changes (Ctrl+F9) and Stop Watching for Changes (Ctrl+Shift+F9). While a
  video is showing, Quill Radio compares a picture of it on this computer every
  4 seconds and says one sentence when it changes. Changed words on screen are
  read with OCR on this computer and nothing is sent; the AI in use is asked
  only when the words don't explain the change, with before and after as one
  picture, at most once a minute and 30 times a watch, and then the watch
  stops and says so. Start and Stop are spoken. Hiding the video or closing
  Quill Radio ends it, and it is off in Safe Mode. The first picture asks the
  usual picture question, and each question counts in AI Usage.

- **Find and Record** [2026-11-01]. Community > AI > Find and Record
  (Ctrl+F3) takes a request in plain words, such as "find a jazz station from
  New Orleans and record it tonight from 8 for an hour", and carries it out with
  Quill Radio's own search, player, recorder and schedule. It searches your
  favorites, the station list on this computer and Radio Browser, and reads
  your favorites, recent songs and scheduled recordings without asking.
  Playing, recording and scheduling each ask first, and the scheduling
  question names the station, day, time and length. Scheduled recordings are
  made by Quill Radio itself, never by the AI. It needs My GitHub Copilot or
  Codex; with another AI the menu item says "(needs Copilot or Codex)" and
  nothing is sent.

- **Ask QUILL Radio is now Ask, on any AI** [2026-11-01]. Ask (Ctrl+Shift+8)
  is the family's one conversation window, and it answers on whichever AI you
  chose in **Choose Your AI** (Ctrl+Shift+F8): QUILL's free AI, your ChatGPT
  plan, GitHub Copilot or your own key. If you were signed in to ChatGPT here,
  nothing changes. The station and what is playing are read fresh for every
  message, and the window says when the song changed. Conversations are saved
  on this computer. **Which AI Am I Using** (Ctrl+F8, twice for the window),
  **AI Usage** (Ctrl+Alt+Shift+F2), Use My Own AI Key (Alt+F2) and Privacy
  Agreement (Alt+Shift+F2) are in Community > AI, and the status bar ends with
  an AI cell. **Describe the Video** (Ctrl+F5) asks the AI what is on screen,
  from one picture taken on this computer. The first time on each AI, it says
  where the picture goes and asks Yes or No first, with No the default
  (2026-11-01).

- **Victor Stream playlists import, and fifteen more reading services**
  (2026-10-29).
  Import Stations from Playlist (Ctrl+I) reads XSPF lists exported from a
  HumanWare Victor Stream or Victor Trek, including one whose file name ends in
  `.xspf.txt` and one with a damaged line, which used to import nothing at
  all. Each station's website comes along with it. Browse Stations > Radio
  Reading Services gains fifteen services from the same list: Los Angeles
  Radio Reading Service, Sun Sounds of Arizona in Tucson and Flagstaff, CGR
  Radio 1, Radio Talking Book Service, AudioReader, the Illinois Radio Reader,
  MindsEye Radio, the Georgia Radio Reading Service, Sight Into Sound, the
  Triangle Radio Reading Service, Audio Journal, BTC/UCP Reading Service, The
  WHRO Voice and the WQCS Radio Reading Service. The service listed as WUFT
  was always Minnesota Radio Talking Book, and is now called that. Exporting
  favorites as XSPF now includes each station's website and logo. (#1691)
- **ChatGPT plan sign-in holds through a brief problem** (2026-10-31).
  A temporary failure on OpenAI's side while renewing the sign-in, such as a
  server error or an empty answer, no longer signs you out; only an answer
  that says the sign-in is really over does. A renewed sign-in that cannot be
  saved is tried once more and then reported, instead of being lost until the
  next renewal signed you out. The plan's model list keeps OpenAI's own order,
  and Open ChatGPT Usage goes to chatgpt.com/settings/usage (#1715).
- **SomaFM source retired** (2026-10-31). Its published terms no longer approve new
  third-party clients. The shared Radio code removes the built-in source and
  filters known catalogue entries and direct play/record paths. A SomaFM
  favorite you saved stays in your list, but it does not play.
- **Shared-runtime licensing** (2026-10-31). Installed editions use the
  QuillVille Runtime, which includes PyMuPDF 1.28.2 under AGPL-3.0 through the
  shared GLOW dependency; Radio does not itself expose GLOW. Its exact source,
  and that of every other GPL, LGPL or AGPL part, is published with each
  release. Portable editions leave GLOW, and with it PyMuPDF, out. See
  Licences and Notices.
- **PyWinRT 4 migration** (2026-10-27). The shared Windows Media runtime uses PyWinRT
  4.0.3 and Windows SDK 10.0.28000.2705 projections; this does not change the
  choice of player or the selected output device.
- **Windows Media closes cleanly after device enumeration** (2026-10-27).
  Device selection still uses the Windows render endpoints and keeps the
  selected route. QUILL no longer retains COM-backed device objects in a
  module cache, which fixes a process-exit access violation after opening
  audio preferences or switching the output device. The player unregisters
  its WinRT events before shutdown.
- **Controls that had no label now have a spoken name** (2026-10-30).
  JAWS, NVDA and Narrator used to announce them as a bare role, such as
  "edit" or "list". Now they say what they are: Now playing (in the main window, the player
  and the Now Playing window), the details of the highlighted station in
  Browse, the schedule summary and programme schedule in the calendar,
  station results and TuneIn categories in the station browser, the
  listening report in Stats, the video window's status, the sleep timer's
  custom minutes, and Spotify results.
- **Sharp text at any display scaling** (2026-10-31). Quill Radio now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off,
  for diagnosing a display problem (#1702). User guide: "Text looks blurry, or a window is the wrong size".
- **Pygments in the notices** (2026-10-31). The shared runtime now bundles
  Pygments, which QUILL and QUILL Lite use to read code and web pages for
  spell check, so Quill Radio's third-party notices list it.

### Updating and installing

- **Straight from 3.0.4 to 4.0.0.** There was never a public 3.1 or 3.2, so there is nothing in between to install. 4.0.0 is also above the 3.1.0 that the shared runtime installed with QUILL Lite 1.1 can report for Quill Radio, so every copy is offered it (`scripts/check_sibling_versions.py` fails a release build that would repeat this).
- **This one update is by hand, once.** A copy of 3.0.4 or earlier still runs the old helper, and that helper is what this release replaces -- so Install and restart cannot install 4.0.0 *from* 3.0.4. Download `Quill-Radio-Setup-Shared-4.0.0.exe` and run it this once. For a portable copy, back up its folder first, unzip the 4.0.0 zip into a new folder, and move the `data` folder from the old copy into the new one, replacing the empty `data` folder the zip brought. Every update after this one installs itself.
- **Check for Updates knows which version you installed.** A listener reported that Check for Updates kept offering an update after that update was installed. Every QuillVille installer ships the shared QuillVille Runtime, and the runtime carries one frozen copy of every app's code and every app's version number -- so the version Quill Radio reported was whichever runtime was newest on the computer rather than the Quill Radio the installer put there, and the comparison against the published release was against the wrong number. It can be wrong in both directions: an update offered again and again when you already have it, or "you are up to date" when you are not. Now the installer writes the version it installed into the app's own folder (`quill-app-version.ini`, beside `QuillRadio.exe`), Quill Radio looks for it there rather than in the shared runtime's folder, and Check for Updates and Help > About read it; About names the runtime's code version beside it only when the two differ, which is exactly what support needs to see. A portable copy carries its own code, so there its own number is the truth (`quill/core/app_version.py`, `standalone/radio/installer/quill-radio.iss`).
- **Install and restart installs.** Choosing Install and restart closed Quill Radio and then nothing happened at all -- no installer, no error, and no log to look in. The QuillVille launcher runs the app inside a Windows Job Object that kills everything left in it when the launcher exits, and the small update helper the app starts was inside that job: the helper waits for the app *and* the launcher to close before it runs the installer, and Windows killed it mid-wait. The helper is now started outside the job (`CREATE_BREAKAWAY_FROM_JOB`, and through Windows' own process service when a launcher already installed forbids breakaway), the new launcher permits breakaway, and the folder the helper logs to is created before it writes there. A refusal is reported instead of swallowed, so the app stays open and Open folder still works (`quill/core/self_update.py`, `quill/native/launcher/launcher.c`).
- **Choose Stable, Beta or Dev (Help > Release Channel..., no key, and a Preferences button).** One shared window for every channel app: the choices only explain as you arrow, Beta and Dev ask first in plain words and need "I understand" checked, and a copy of your favorites, history and settings (a `.qrbackup`, no recordings) is saved before anything moves. Quill Radio shares the QuillVille engine with QUILL Lite and QUILL Cast, so they join Beta together. Coming back never installs an older version: Quill Radio waits for Stable to catch up and says so. Check for Updates honours the channel, picks the newest by version rather than by GitHub's list order, and reads 100 releases a page. Update History is one button away (`quill/core/updater/`, `quill/ui/updates/`).
- **Release channels, safe ways back (2026-10-03).** Coming back to Stable goes straight back when Stable can read everything you have saved; otherwise wait for Stable or put back the copy saved when you joined. Beta and Dev download updates in the background (never installing without asking; held on metered connections, in Quiet Hours and while recording), get their own copy of the shared engine (about 335 MB), and an update that does not start undoes itself and says so. Updates come from a signed list, with downloads checked against it and resumed.
- **The Beta engine's 335 MB come back.** When the last app on Beta returns
  to Stable, its separate copy of the shared engine is removed, as the
  Release Channel window promised.
- **Updating keeps your favorites where Quill Radio looks for them.** A
  portable copy now updates by putting the new version in the old folder's
  place and moving your `data` folder across. Before this was fixed, the new way
  would have put your data one folder too deep, and the
  old in-place copy would have deleted it, because every portable zip carries
  its own small `data` folder. Both are fixed.
- **A failed update undoes itself properly.** If the new version is stuck, it
  is closed before the old one is put back; an undo that can't finish leaves
  things as they were instead of saying it went back; and the first update
  after you install says so too when it has to go back.
- **No administrator prompt for an update.** The installer runs quietly as
  you, since Quill Radio is installed for you alone. If it doesn't finish,
  Quill Radio opens again as the version you had and tells you the update
  could not be installed.
- **The installer is current-user only.** It no longer offers an all-users
  install that requires administrator approval; the app and shared runtime go
  in your Windows profile.
- **Runs on Python 3.14, and older runtimes are cleaned up.** The shared QuillVille
  runtime this release installs is Python 3.14. The installer then removes older
  runtimes (Python 3.13) that no installed QuillVille app uses any more; one that
  an app or a shortcut still points to is left alone. Portable copies carry their
  own Python and change nothing outside their folder.
- **Portable copies start from a folder whose name has a space in it.** A portable copy unpacked to a folder such as `C:\portable\Quill Radio` said it did not start, with "can't open file ...pythonw.exe". The QuillVille launcher passed its own path to Python unquoted, so Python read it as two words. The same mistake split a file opened from File Explorer out of a folder with a space in its name, which Play with Quill Radio depends on. With Quill Radio as the default media player, pressing Enter on a song whose name has spaces said it could not find several files, one per word (reported on QUILLVille by Chris Nova, 2026-11-09, on 3.0.4). Every 3.0 release had it (`quill/native/launcher/cmdline.c`, `quill/native/launcher/launcher.c`).
- **The portable copy has the Windows Media engine too.** A portable copy of an early build offered only "Windows Media (classic)" in Preferences and could not change the sound card, though an installed copy could: the modern engine's Windows components (the pywinrt wheels) were frozen into the shared runtime the installer ships and were never listed for the portable build. The portable now carries them, so Audio > Output Device, the now-playing card and the modern engine behave the same way in both downloads (`standalone/studio/scripts/build_portable.py`).
- **A portable copy's Yes to "copy my favorites" now copies them.** A 3.0.0 portable that had been opened once had a favorites file with nothing in it, and the import skipped every file the bundle already had -- so the question was asked, answered Yes, remembered as done, and nothing arrived. A favorites file with no favorites is replaced; everything else the bundle has is still left alone (`quill/core/radio/portable_migration.py`).
- **A "start with Windows" entry an older build wrote is repaired by the installer.** A listener who had set Quill Radio to start with Windows met PyInstaller's "Unhandled exception in script" box at every login instead of the radio -- "Failed to execute script 'runtime_launcher'... 'NoneType' object has no attribute 'write'" (reported 2026-09-29). Builds between the shared-runtime move and 3.0.1 wrote the entry as the bare `QuillVilleRuntime.exe`, which is the engine rather than an app; run with no module it printed an explanation, and a windowed process has no console to print to, so writing it was the crash. 3.0.2 fixed both halves -- the runtime's streams, and a bare launch starting the installed app -- and Quill Radio has repaired the entry at every launch since. That repair needed a launch, which is the one thing the broken entry prevented: nothing told the listener that opening the radio by hand would cure their login. The installer now repairs the entry as it stages the new build, before the next login, and names this copy's own `QuillRadio.exe` so the entry survives the next runtime upgrade. An app you never asked to start with Windows stays absent, a portable copy is left alone, and a locked-down registry costs the repair and not the install (`quill/core/runtime_cli.py`, `installer/shared-runtime.iss`).
- **Start Quill Radio with Windows is also in Preferences.** The Preferences
  checkbox and Station-menu item use the same per-user startup entry and stay
  in sync. Preferences reports if Windows prevents a requested change.
  Portable copies leave Windows startup settings alone.
- **Startup checks avoid an unnecessary settings write.** Starting the
  existing background update check no longer synchronously writes the
  bookkeeping timestamp while the main window opens.
- **FFmpeg's licence, checked on every build.** FFmpeg's licence (the GNU
  General Public License, version 3) and the note on where to get its source
  were already in the `tools\ffmpeg` folder beside FFmpeg. The build and the
  installer now stop if either is ever missing, so a release cannot ship FFmpeg
  without them.

### Stations, networks and browsing

- **Four networks, whole** (2026-10-25). Asked for by a listener in Hawaii.
  **181.FM** is a Browse Stations branch of its own: every channel the network
  lists, about eighty, by its own genres with **All stations** first, explicit
  channels named as such and the seasonal Christmas genre marked. It reads the
  station list 181.FM's own site plays from, keeps the last good copy for a day,
  and falls back to a list shipped with the app, so it never browses empty.
  **laut.fm** is another branch: thousands of listener-run stations by the
  platform's most-listened genres, through laut.fm's public API. Both are
  searched by Search Stations (Search Sources now lists fourteen directories,
  all on), by Search All Sources, and by Find in either branch. **Networks >
  Music** gains 181.FM, Big R Radio and 1.FM, each showing only that network's
  own stations (Big R and 1.FM publish no list a player may use, so their
  directory entries are the route). New branches and search sources are
  switched on for people who chose their sources before they existed. Every new
  stream carries now-playing.
- **Double Tap Live, in Browse Stations.** Double Tap -- the daily show where blind people talk tech, from Steven Scott and Shaun Preece at Accessible Media Inc. -- launched a 24-hour radio channel on 30 September 2026: talk, tech, music and the best of the podcast, around the clock. It is its own branch directly under ACB Media, one station, listed with no network call and playing from the station's own Radio.co stream; What's Playing reads what the stream announces, and it can be favorited, recorded and scheduled like any station (`quill/core/radio/double_tap.py`).
- **Escape walks back out of a category in Browse Stations** (2026-10-16). In
  the tree, Escape inside a branch now goes back to the row you opened it from
  and folds it -- from a station in "Ireland" to "Ireland", then to "By
  Country" -- one level per press. Only on a top-level branch does Escape close
  the window. The Find box keeps its text and playback carries on. The Apple
  country rows now say they are that country's chart in any language, and
  Podcast Index's By Category says it is worldwide, so a country is never
  mistaken for a language.
- **Smoother browsing in long lists.** Arrowing through a long list such as Top Podcasts no longer loads every show you pass. Quill Radio waits until you stop on one, so the list stays responsive with a screen reader, and a big folder fills in one go (`quill/ui/radio/browse_prefetch.py`).
- **Delete on a source branch hides the source.** On a top-level branch such as Podcasts, Delete used to explain that there was nothing to delete and point at Hide This Source on the context menu, although in earlier versions the key itself hid the source. It does again, through the same function the menu uses, so the two cannot disagree; Reset Sources to Default is the way back and the announcement names it (`quill/ui/radio/browse_delete.py`).
- **Internet Archive searches put the best matches first.** A listener looked for the Yours Truly, Johnny Dollar half-hour series that Old Time Radio Researchers uploaded on 1 October 2026 and found only older releases: Find on an Internet Archive folder, and the libraries part of Search, took the first 40 results in alphabetical order of the Archive's item names, and the new uploads start with "YTJD". They now ask the Archive for its own relevance order; browsing a folder keeps its stable order so paging still works (`quill/core/radio/internet_archive.py`).
- **Station Details: find a station by its call sign, frequency or slogan.**
  **View > Station Details...** (Alt+Shift+I) searches stations by name, call
  sign (KUOW), frequency (94.9 or 98.5 FM), slogan, format or city, and each
  result says why it matched. The details box reads what is known about the
  highlighted station, one labelled line per fact, and where each fact came
  from. The facts come from a station pack that the project signs; Quill
  Radio refuses any pack it cannot verify. When no pack is installed, the
  window says so.
- **Find a station by what is known about it: the team it carries, and your own tags.** Listeners asked to store what they know about a station -- which team it carries -- and find it that way. **Edit Station Tags...** on every live station's row menu (Browse and Search rows, Search Stations results, the main window's favorites and the Favorites Manager) and, for the station on air, **Edit Tags for the Playing Station** in the Command Palette: one labelled box for your tags, comma separated, with the directory's tags shown read-only below it. A favorite keeps its tags in the favorites file, so they ride along in backups and Export My Setup; any other station's tags go in `radio-station-tags.json`, which both carry too. Your tags appear in Station Details and the details box beside the directory's. Quill Radio also ships a hand-checked list of English-language radio flagships for MLB, NFL, NBA, WNBA, NHL and MLS teams (`quill/data/sports_flagships.json`, a public source recorded for every team; teams that only stream or could not be confirmed are left out). Search Stations, Search All Sources and the Favorites filter now match station names, directory tags, your tags, and the flagship list's team names, aliases, leagues and sports, so `Tigers`, `Detroit baseball` and `MLB` all find WXYT, and a row found that way says why ("carries the Detroit Tigers", "has your tag Red Wings"). The list holds call signs, never stream addresses: a match is turned into a playable row from the local station catalog first, and from Radio Browser's ordinary name search only when the catalog has nothing, a few times per search at most (`quill/core/radio/station_tags.py`, `sports_flagships.py`, `station_lookup.py`, `quill/ui/radio/station_tags_dialog.py`, `station_lookup_lane.py`).
- **Add Custom Station accepts a station's web page.** Pasting a home
  page or a "Listen Live" player link (such as
  `player.listenlive.co/20551`) into **Stream URL** used to save a web
  page that then failed with "source not supported". Test and OK now
  look behind the page for the real stream and put it in the field; a
  page with several stations names them, and a page with none says so.
  Altitude Sports Radio in Denver (92.5 FM and 950 AM, home of the
  Nuggets) now adds and plays: its 92.5 FM player has no station logo,
  which is where Quill Radio used to read a Triton player's call letters,
  so it found nothing; it now reads them from the player's own settings
  too. Find Streams from a Website no longer lists the Triton player's
  help article as a stream, and a stream that stops working is repaired
  from the station's website more often, because a station's MP3 and
  AAC streams now count as one station, not two choices. Reported by John
  Gassman. User guide: "Add Custom Station, step by step" in Chapter 6.
- **Add or correct a station website locally.** The Website button asks before
  adding a missing address; choosing **Add Website** with **Don't ask me
  again** checked also disables the question in QUILL. **Edit Website...** is
  available on station rows in Browse Stations and Manage Favorite Stations.
  HTTP(S) addresses are checked for valid format without contacting the site;
  an empty edit removes the local correction and falls back to the station's
  directory address.
- **Saved places in Favorites survive a restart.** A genre, country or other
  browse place saved to Favorites disappeared the next time Quill Radio
  started, because a place has no stream address and the favorites file
  refused anything without one. Saved places now come back, and remember which
  source they came from.
- **Corrected: the guide now says Spotify is on the Station menu from the
  start.** It said **Connect to Spotify...** (Ctrl+Alt+P) and **Browse
  Spotify...** (Ctrl+Alt+O) appear only once an experimental feature is turned
  on, but that feature is on in a new install, so both rows are there the first
  time you open the Station menu (Alt+S). Spotify is still experimental: newer
  and less tested than the rest of Quill Radio. Seeing the rows sends nothing;
  Quill Radio talks to Spotify only after you connect an account with Connect
  to Spotify. To remove both rows, turn the Spotify feature off in the feature
  settings Quill Radio shares with QUILL. See "Spotify (experimental)" in the
  user guide.

### Marking several rows at once

- **Mark rows with . (period), then delete them with one question.** It began
  in the favorites tree and Manage Favorites: press **.** on each station you
  want to remove; it says how many are marked, and the row reads "(marked)".
  Then **Delete** asks once, for example "Delete 5 stations?", and says how many
  went. **Ctrl+Shift+Delete** clears the marks. The same three are on the
  station's **Shift+F10** menu.
- **The same keys in Recordings, Browse and Schedule Recording**
  (2026-10-17). You hear "Marked" and how many are marked; Delete asks, for
  example, "Delete 3 recordings?", "Delete 4 items?" or "Delete 2 schedules?".
  In Radio Recordings only finished recordings can be marked, and one Ctrl+Z
  brings them all back. In Browse Stations you can mark what Delete can remove:
  saved YouTube videos and playlists, followed channels, your own servers and
  favorites. If you use Play, Edit or Open in Folder while rows are marked, it
  works on the row under your cursor and says once that your marks are still
  there.

### Listening and playback

- **A Website button beside Play and Stop.** A listener asked for a way to reach Double Tap Live's schedule. The main window now has **Website** (`We&bsite`, Alt+B) right after the Play/Stop button in Tab order. It opens the website of the station that is playing, or of the selected favorite when nothing is playing, in your browser, and says which site it opened; a station that gave no website is said so ("Mystery FM did not give a website.") rather than opening anything (`quill/ui/radio/station_website_button.py`, `tests/unit/ui/radio/test_station_website_button.py`).
- **Corrected: where Stop is in the main window.** The notes for 3.0.3 said
  the main window's Stop button does the same as Ctrl+Period and "Station,
  Stop". There has never been a Stop item on the Station menu, so anyone who
  went looking for it found nothing. In the main window you stop in any of
  three ways:
  - Press **Ctrl+Period**, from anywhere in the window.
  - Press **Alt+T** for the **Stop** button, first in the row before Mute and
    Volume.
  - Open the **Playback** menu (Alt+P). Its **Play** item (Ctrl+P), just
    under the dimmed line that says what is playing, reads **Stop** while
    something plays, and choosing it stops.

  For example, with a station playing, press Alt+P, arrow down to Stop and
  press Enter, and the station stops; Ctrl+Period does the same in one key.
  One limit: while something is paused, that Playback item reads **Resume**
  instead, so to end a paused recording or file use Ctrl+Period or the Stop
  button. The 3.0.3 entry below and the 3.0 release notes now say this too.
- **Ctrl+T says the title every time.** What's Playing said station, title and artist the first time and only the station after that, though Copy still copied all three (reported by John). Each press was closing the Now Playing window and opening a fresh one, and a screen reader reads a brand-new window once; a replacement with the same title and the same focused field got the title bar and nothing else. A second press now refreshes the window that is open, brings it forward and speaks the text (`quill/ui/radio/now_playing_dialog.py`, `now_playing_commands.py`).
- **Rewind live radio by an hour, or five.** The time-shift buffer that lets
  you pause and rewind a live station now lives on disk instead of in memory,
  so it holds an hour by default rather than about 45 minutes, and up to five
  hours if you want. Choose its length with **Preferences > Time-shift
  buffer**; "In memory only" keeps the old buffer. It is kept in this
  computer's cache folder (never a synced data folder), never takes more than
  half the free space on the drive, and is deleted when Quill Radio closes or,
  after a crash, the next time it starts. Needs the mpv engine, as before.
  User guide: "Rewinding live radio, and going back to live" in Chapter 4.
- **Rewind and Forward go further the more you tap.** Ctrl+Shift+Left and
  Ctrl+Shift+Right now move 12 seconds for one tap, a minute for two quick
  taps and five minutes for three, and 5 seconds a repeat while you hold the
  key. Taps do not add up: Quill Radio waits for you to stop, moves once, and
  says where you landed ("1 minute behind live", or "3 minutes 10 seconds of
  18 minutes"), not how far it moved. The same keys, on live radio and on
  recordings, episodes and videos, in every window. The menu items are now
  called **Rewind** and **Forward**. An idea borrowed from FreeRadio.
- **Lyrics (Playback > Lyrics..., Ctrl+Alt+B).** The words of the song on
  the air open in a window of their own, as text to arrow through and
  copy, looked up on LRCLIB (lrclib.net), a free community catalogue. Song
  History has a **Lyrics** button (Alt+Y) for a song heard earlier. When
  there are no words you hear why in one sentence: no lyrics found, the
  song is an instrumental, or the station's title names no artist to look
  up. The words do not follow along, because a stream does not say where
  in the song it is. Lyrics are looked up only when you ask, never in the
  background, never in Safe Mode, and kept in memory only: nothing about
  what you listened to is written to your computer. Ctrl+Alt+L is
  Resume Last Station on Launch, so Lyrics is on Ctrl+Alt+B. User guide:
  "Lyrics, step by step" in Chapter 5.
- **Identify This Song (Playback menu, Ctrl+K).** On a station that never says
  what it is playing, Quill Radio can listen to the last minute and ask
  AcoustID, a free music-recognition service, what the song is. You hear a
  best guess and how sure it is, or plainly that there was no match. It needs
  two things set up once: a free AcoustID key, pasted into **Preferences >
  AcoustID key for song recognition** (kept in the Windows credential store),
  and Chromaprint's fpcalc program, which does not come with Quill Radio.
  Until both are there, the command says what is missing and where it goes.
  It listens to what you are already hearing, so it never hears a station's
  pre-roll advert; it sends a fingerprint, never audio, and only when you
  press the key. User guide: "Identify This Song" in Chapter 5.
- **Windows can say what Quill Radio is playing.** The now-playing card on the volume flyout and the lock screen -- one per app, and Quill Radio's was blank -- now carries the station with the song underneath. The screen reader reads that flyout when it opens, so the machine can answer "what is playing?" rather than only the app knowing. It claims none of the media keys: those are already the app's through `RegisterHotKey`, which works from the tray and without focus, so every SMTC button flag is switched off deliberately and a test asserts they stay off. It also says nothing out loud -- the reader reads the card, and saying it again is the over-announcing GATE-13 exists to stop. Live radio additionally asks Media Foundation for latency over smoothness (`real_time_playback`), and a transport control the engine says cannot work is now disabled rather than enabled-and-silent (`quill/ui/audio/now_playing.py`).
- **A key that plays a favorite from anywhere.** **System-Wide Key...** on a
  favorite's **Shift+F10** menu gives that station its own key, such as
  Ctrl+Alt+PageUp, that works even with another program in front. No favorite
  has one until you choose it. A key another QUILL app, another favorite or
  another program already uses is refused, with the reason.

### Sound and volume

- **Slider Keys, for every Quill app** (2026-10-26). Preferences (Ctrl+,) has
  a **Slider Keys...** button with two choices. **Up is more**, the default:
  Up, Page Up and Home raise a slider, Home being the top (100 percent on a
  volume), and Down, Page Down and End lower it, End being 0. Until now Home on
  the volume slider went to the bottom, the Windows slider's own Home, so a
  listener's full volume read as the bottom of the scale. **As Windows
  sliders**: Down, Page Down and End raise it, and Up, Page Up and Home lower
  it. Right is more and Left is less in both. It is one choice for the whole
  family, so changing it in Quill Radio changes QUILL Cast, the Media Player and
  QUILL Studio at your next key press. Ctrl+Up and Ctrl+Down, the volume keys
  that work from anywhere, are not changed. Each key press also tells the
  screen reader the new value, so it is never read from before the key.
- **Quill Radio's own sounds play on the radio's sound card.** The sounds for
  connecting, playing, stopped, stream errors, recording started and stopped,
  and reminders now go to the same device as the radio, so if you send the
  station to a broadcast card you can hear on that card that you are on air.
  They follow every change: Preferences, Audio > Output Device (Ctrl+Shift+D),
  and Quill Radio putting the radio back on a device that works.
  **Preferences > App Sounds Play On...** offers Same as its audio (the
  default, which names that device), System default (the old behavior),
  None (no sounds), or any sound card or headset. After a change you hear
  one sound on the new device. An unplugged device never silences
  anything: the sounds play on the system default, Quill Radio says so
  once, and they go back by themselves when it returns. **Alt+Shift+M**
  (**Audio > App Sounds**) turns them off and back on, the same key in
  every QUILL app. Your screen reader is never moved. Reported on QUILLVille by
  Rick Lewis. User guide: "Where Quill Radio's own sounds play" in Chapter 5.
- **A sound for resuming.** Resuming after a pause now plays a short
  tape-spooling sound of its own, so you can tell carrying on from starting a
  new station. **Alt+Shift+M** turns it off with Quill Radio's other sounds.
- **A background station on another device.** **Audio > Background Station on
  Another Device...** (Alt+Shift+B) plays one of your favorites quietly on a
  second sound card or headset, underneath whatever else is playing. It pauses
  when you pause and follows your volume; Stop and changing station leave it
  playing. Press Alt+Shift+B again to turn it off.
- **Mirror to another device.** **Audio > Mirror to Another Device...**
  (Alt+Shift+D) plays the same station on a second device as well, following
  the main player in everything. Both need the mpv playback engine.
- **The sound card switches, live, or says why it cannot and gives the setting back.** A listener reported that choosing a device in Audio > Output Device did not move the sound. libmpv switches devices at runtime and on reload (probed on a real machine with two cards, watching mpv's own audio-output log), and Quill Radio handed it the device before every load -- so the sound stayed put in exactly one case: the mpv engine could not *open* the chosen device (a Bluetooth or USB headset asleep, a device another program holds, an id Windows changed), the load failed, and the station was quietly rescued on Windows Media, which plays on the device Windows gives the app. Nothing was said, nothing was logged, and the setting kept naming a device that was not in use. Now: a playing mpv station switches device live, with no reconnect and no gap; a load that fails with a device chosen is retried once, still on mpv, on the device in use before the choice, the listener hears which device could not be opened and what the setting is now, and the setting itself goes back ("... could not be opened, so the output device is back to System default"); a saved device that will not open at start-up is given back the same way; and a rescue that lands on Windows Media with a device chosen is said out loud instead of hidden. Every decision is logged (`quill/ui/radio/output_device_guard.py`; the mpv client now reports a refused property instead of swallowing it).
- **Windows Media plays to the sound card you choose.** Quill Radio's Windows Media engine is Windows' modern media player (`Windows.Media.Playback.MediaPlayer`, `quill/ui/audio/winrt_engine.py`), and it takes a device, so Audio > Output Device moves the sound whichever engine you are on -- live, with no reconnect. A device that will not open is named and the setting goes back rather than pointing at something you cannot hear. The engine choice itself is left alone: an earlier draft of this release switched the engine to Automatic to get around the old limitation, and it does not -- the engine is yours. On a machine without the modern player Quill Radio falls back to the classic `wx.media` control, which has no device API at all; there, and only there, choosing a device says so in one sentence and opens Windows' own Sound settings, where under Volume mixer every app has its own output device and the choice sticks across restarts -- no question first. This is the answer QUILL Cast already gives (`quill/ui/media/output_device.py`), now shared with the radio.
- **Preferences offers only the playback engines this copy has.** With mpv present the rows are Automatic (recommended, uses mpv), Windows Media and mpv; without it there is no mpv row and Automatic reads "Automatic (uses Windows Media; mpv is not installed)", and a saved mpv preference lands on Automatic, which is what it resolves to. The Windows Media row reads "Windows Media (classic)" only on a machine without the modern player, so the name says which one this copy has. A row for an engine that is not installed was a choice that did nothing (`quill/core/radio/playback_engine_choices.py`).
- **No more "mpv is missing" on every start when Playback engine is Automatic**
  (2026-10-17). Automatic means "use the mpv engine when this copy has it, and
  Windows Media when it does not", so playing through Windows Media without mpv
  is Automatic doing its job, not an error. Quill Radio used to say "The mpv
  playback engine is missing, so Quill Radio is playing through Windows
  Media..." at start-up anyway, and if the note that it had already told you was
  not saved, you heard it on every start. Now that sentence is only spoken when
  you chose **mpv** yourself in Preferences (Ctrl+Comma, **Playback engine**)
  and mpv cannot be loaded. On Automatic or Windows Media it is written to the
  log instead. Nothing else changed: **View > Audio Health...**
  (Ctrl+Alt+Shift+M) still lists which engine is playing and what you lose
  without mpv, a station that needs mpv (Ogg, Opus or HLS) still tells you why
  it will not play, and a missing FFmpeg is still mentioned once, because no
  engine choice stands in for recording. Example: on a copy without mpv and
  with Playback engine on Automatic, start Quill Radio and you hear nothing
  about engines; press Ctrl+Alt+Shift+M to see "Windows Media" as the engine in
  use. User guide: "Preferences" (Playback engine).
- **Running from a source checkout finds the mpv it already has.** Reported: "why is mpv not working when running the run-quill-radio script from the d:\quill folder? I only see automatic and windows media." The engine list was right -- this release offers no row for an engine this copy does not have -- but the search for libmpv looked at every shipped location (the `QUILL_LIBMPV` override, an Offline Edition's `tools\mpv`, the runtime folder, the downloaded engine pack) and never at the repository's own `build\deps\mpv`, which is exactly where the installer scripts stage it. A source run now looks there too, and a frozen build never does -- a shipped app must load only what was shipped with it (`quill/ui/audio/mpv_engine.py`).

### Recording

- **Every recording ends by telling you how it went** (2026-10-19). Reported
  on QUILLVille by Rick Lewis, whose 190-minute scheduled recording could not
  be found afterwards. When a recording is over you now hear one message, once,
  with the station, when it started, how long it is and the folder it is in:
  "Recording saved: WNYC, started Friday 4:58 PM, 3 hours 4 minutes, in Quill
  Radio Recordings." You no longer hear "Recording saved" each time a
  dropped recording reconnects. If the station goes away for good before the
  end, you hear the error sound and how much was kept, then why: "WNYC
  recording ended early. Saved 44 of 190 minutes, in Quill Radio Recordings.
  Reason: the station stopped responding and did not come back after 5
  reconnect attempts." Each message is kept in Activity (Shift+F9) with the
  file name and Open Folder, and an early end is listed as partial. Stopping a
  recording early always keeps everything recorded so far. User guide: "When a
  recording ends" and "Cannot find a recording?" in Chapter 8.
- **Radio Recordings lists every recording** (2026-10-19). Raw stream
  recordings (`.aac`, `.opus`, `.mka` and the rest) were saved but never
  appeared in the list, and a file that could not be moved out of the
  temporary recording folder was invisible too. Both are listed now; the
  second says "still in the temporary recording folder".
- **Stop All Recordings reaches a recording that is waiting to reconnect**
  (2026-10-19). It used to say "Nothing is recording right now" and the
  recording carried on after its wait. Now it is stopped, and you hear
  "including 1 waiting to reconnect".
- **A reconnect that records nothing no longer hides what you have**
  (2026-10-19). It used to say "saved nothing, no file was kept" while the
  earlier part of the show sat on disk. Now the parts you have are kept and
  it counts as one more reconnect try.
- **A scheduled recording that cannot start is kept in Activity** (2026-10-19),
  with its reason, so a failure at 4:58 is still there to find at 8:00. A
  successful join of a reconnected recording's parts is now silent, because
  the end-of-recording message already says where it is; a join that could
  not be done is still said.
- **Recordings and exports are kept in Activity.** A recording that finished or failed, and a file you exported, is a row in Activity with Open Folder, so F9 can say it again and the file is one key away.
- **One file per song** (2026-10-17). Turn on **Split the recording at each
  song change** in **Record > Recording Settings...** (Ctrl+Alt+Shift+I, then
  Alt+N). On a station that sends song names, a recording is then cut into one
  file per song when it finishes, each named after the song and numbered in
  play order, for example "KXYZ - 2026-10-17 20-00-00 - 02 Queen - Somebody to
  Love.mp3". You hear "Split ... into 12 songs". Nothing is lost between
  songs, but a cut can land a few seconds early or late, because stations do
  not change their song names exactly when the music changes. If the station
  sends no song names, the stream dropped during the recording, or anything
  goes wrong, the recording is kept whole and you hear why. Off to begin with.
  Saving Recording Settings also no longer switches exact OptiLab processing
  off.
- **Recordings no longer start with the station's advert.** Many stations
  play an advert, or a "you are listening to" message, to every new
  listener. A recording is a new listener, so it could begin with that advert
  instead of the programme you were hearing, and a recording that lost its
  connection could pick up a second advert in the middle of the show. Quill
  Radio now listens to the station once more, briefly, when a recording
  starts, and when the recording ends it cuts whatever the two connections
  (and any reconnected parts) began with in common, before joining the parts.
  You hear how much was removed. When the advert differs each time, or there
  is none, nothing is cut. There is nothing to set. A dropped connection now
  always continues in a new part, rather than quietly reconnecting inside the
  same file where an advert could not be found again. User guide: "Station
  adverts at the start of a recording" in Chapter 8.
- **A minimized window comes back when its menu item or key asks for it.** A listener reported that the recordings list was out of reach: Record > Recordings... and Ctrl+Shift+R did nothing, though the folder itself was fine. Since 3.0 every big surface -- Recordings, Browse Stations, Search Stations, Favorites, the player -- is a window of its own, and every opener asks the WindowManager to raise one that is already open rather than build a second copy. `activate()` called `Show()` then `Raise()`, and on Windows neither restores an iconized frame: a window minimized from the taskbar, Windows+M or Windows+D counted as open and stayed minimized, the opener returned None, and the command went silent with nothing said. `activate()` now restores an iconized frame first, for every peer window, then brings it forward with focus on the control it was left on (`WindowManager.activate` in `quill/ui/window_menu.py`). Native Windows regression tests now exercise the shared opener with empty and populated recordings folders, including restoration without creating a second window.

### Your own files: Local Media and File Explorer

- **Local Media: your own music, audiobooks and video, in playlists (Station > Local Media..., Ctrl+O).** A peer window (Window menu, Ctrl+Tab) with your playlists and their items, and a second Browse Stations branch right under Favorites. Add Media Files (Ctrl+O), Add a Folder (Ctrl+Alt+O, recursive, in natural order, and the playlist follows the folder for new files), New Playlist, and Import or Export M3U/M3U8/PLS. With nothing added yet the window opens on a sentence and the Add Media Files button. Enter plays from an item and carries on; the playing row says playing or paused, and a file that moved says missing, with Locate and Remove Missing Items. Shuffle (Ctrl+H) is one stable order until Shuffle Again (Ctrl+Shift+H), repeat (Ctrl+R) is off, all or one, and Play Next, Add to Up Next, Stop After This Item and Continue Where I Left Off come with it. Next and previous are Ctrl+Right and Ctrl+Left in the window, and the chapter keys (Ctrl+Shift+. and Ctrl+Shift+,) in every window; Where Am I adds the place in the playlist. Alt+Shift+Up, Down, Home and End move items and say where they landed; Ctrl+X then Ctrl+V (or Ctrl+Alt+V) moves them further; Insert and Shift+Insert add files before or after an item; Delete removes from the playlist, never from the disk; Ctrl+Z undoes; Sort Playlist sorts once. Every verb is on the Applications key. Playlists are kept as paths and tags in a versioned `radio-local-media.json`, and nothing is sent anywhere (`quill/core/radio/local_media*.py`, `quill/core/radio/browse_local_media.py`, `quill/ui/radio/local_media_*.py`).
- **Play files from File Explorer, and make Quill Radio your media player.** Julie asked whether she could pick a song on her external drive and choose Quill Radio to play it, as you would choose VLC. The installer now registers Quill Radio in Open with for music, audiobooks, video and playlists (MP3, M4A, M4B, AAC, Ogg, Opus, FLAC, WAV, WMA, AIFF, MKA, MP4, MKV, WebM, MOV, M3U, M3U8, PLS), and in Settings > Apps > Default apps, without ever taking a type over; uninstalling removes every key. Preferences > Windows and your files > **Make Quill Radio My Media Player...** (also in the Command Palette) registers a portable copy for your account and opens Windows' Default apps page for Quill Radio, where you choose -- the same shared command, words and registration as the editors' Make QUILL My Text Editor. `quill-radio <file> ...` plays the files; when Quill Radio is already running they go to that copy through its single-instance queue and play without pulling the window in front. Several files at once (Explorer starts the app once per file) become one **Opened files** list in Local Media that plays from the first, so Next and Previous work; the next files opened replace it unless **Save as Playlist...** (Ctrl+S in the Local Media window, or on its Browse menu) keeps it. What is playing is said once; a missing or unplayable file is one plain sentence. A folder plays like Add a Folder, and an M3U or PLS is imported into Local Media once and played. Two right-click verbs on every supported type: **Play with Quill Radio** and **Add to Quill Radio Playlist**. (`quill/core/windows_media.py`, `quill/core/windows_installer_lines.py`, `quill/core/radio/opened_files.py`, `quill/ui/radio/opened_files_ui.py`, `quill/ui/radio/media_player_registration.py`, `standalone/radio/installer/quill-radio.iss`.)
- **Properties now tells you about the drive a file is on** (2026-10-17). In
  Local Media, **Properties...** (Alt+Enter) ends with the drive the file lives
  on: its letter or network share, its label, what kind of drive it is (local
  disk, removable drive, network drive, CD or DVD drive) and its file system,
  then its capacity, how much is used (with the percentage) and how much is
  free. Sizes are in the units File Explorer uses, with the exact number of
  bytes beside them, for example "Drive free: 12.9 GB (13,857,980,416 bytes)".
  If the drive has been removed, a network share cannot be reached, or Windows
  will not let it be read, that is one plain line and everything else in the
  box still shows. Nothing on the drive is changed. User guide: "Properties and
  File Explorer".

### QUILL Lineups

- **QUILL Lineups (Playback > Lineups..., Ctrl+U).** A Lineup is a named list
  of anything Quill Radio and QUILL Cast can play: stations, saved places,
  podcasts and episodes, YouTube videos, playlists and channels, Local Media
  files and recordings, in an order you choose. Add things by hand with **Add
  to Lineup...** from Browse Stations, your favorites, Search Stations and
  Local Media (Ctrl+Shift+U), or give a Lineup rules: what to look for, where,
  which ones, in what order and how many, and, for every rule, how long its
  items stay (while they match, until finished, for some days, until finished
  or some days, or always). Your hands outrank the rules: Keep This Item
  (Ctrl+K) holds an item, Delete puts it in Removed Items and no rule brings it
  back, and moving changes the order but never how long it stays. Why Is This
  Here (Alt+Enter) names the rule or your hand and the time left; Recently Left
  records what the rules let go and why, and Bring Back returns anything. Play
  This Lineup (Ctrl+Alt+P) plays mixed kinds straight through, says what it
  skips and when it ends, and tells you how to move on from a live station.
  Seven ready-made examples, Import and Export Rules, and **Start Here**
  (Ctrl+Alt+H) to open Quill Radio in a Lineup. Lineups are shared with QUILL
  Cast through one file both apps can edit at once, and Cast hands Radio
  anything it cannot play itself. Rules read only what is on your computer and
  run while the Lineups window is open. New user guide chapter (Chapter 17,
  QUILL Lineups), PRD section 23, and the tutorial **Build a lineup that fills
  itself**.

### Podcasts

- **Quill Radio checks your subscribed podcasts and tells you what arrived.** Set how often in Preferences, or on one podcast in its own settings -- *Manually only* through *Once a day*, and both Quill Radio and QUILL Cast read the one setting now, so turning it on in either turns it on. (They used to read two, which meant setting it in one app did nothing in the other; a cadence you had already chosen in Radio is carried over once.) Per podcast, *Check this feed for new episodes* can say **Manually only** while the rest keep their cadence, and Refresh on a row always asks whatever it says. Nothing subscribed, or everything set to never, and no check happens at all -- no thread, no request (`quill/core/podcasts/episode_alerts.py`).
- **What happens when something arrives is yours to set, globally or per podcast.** *Notify me* shows a desktop notification and plays a short new sound. *Quietly* adds it to Notifications and says nothing at all -- which is what makes a daily show bearable, because nine new episodes is something you want to be able to find rather than something you want announced nine times. *Not at all* records nothing. **Quiet is the default**: an app that starts putting notifications over what you are reading has made a decision that was yours. Quiet hours hold back the notification and the sound and deliberately not the list entry -- being quiet about something is not the same as never having been told.
- **Podcasts you have just imported do not arrive as hundreds of new episodes.** The first time Quill Radio's podcast check reads a show it has no episodes for, it takes that as a starting point and says nothing is new; the episodes are still saved. Podcast failures are written in plain words, a web page or an empty feed is no longer read as a podcast, and an OPML file's empty folders are kept on import (shared podcast code; see QUILL Cast's changelog for the full list).
- **Apple's podcast categories fill up, and the Podcast Index says why when it cannot (2026-10-03).** A category or subcategory under Podcasts (Apple) now lists Apple's own top shows for that category, up to 200. It used to filter the storefront's overall chart by category, which left History with four shows and most subcategories with none; History and Comedy Fiction are full lists now (`quill/core/podcasts/apple_genre_charts.py`). A Podcast Index folder that cannot load now says why instead of "Nothing in here". With no Podcast Index key, the branch shows one row, **Add a Podcast Index Key...**, which opens the Podcast Index Credentials window; a free key comes from api.podcastindex.org/signup, and a key entered in Quill Radio or QUILL Cast works in both. A key the service rejects is reported as not accepted, not as "could not be reached" (`quill/core/radio/browse_failure.py`, `browse_podcast_index.py`, `quill/core/podcasts/podcast_index.py`).
- **CBC podcasts work again, and every request says who is asking honestly.** Quill Radio, QUILL Cast and QUILL now send one shared User-Agent, `<app>/<version> (+https://www.quillforall.org)` -- for this app, `Quill Radio/<version>` -- and podcast requests add that they come from a podcast app: `Quill Radio/<version> (podcast app; +https://www.quillforall.org)`. CBC's servers stall the bare crawler shape the old one had, so every CBC podcast timed out (`quill/core/http_client.py`).
- **Show notes read as words, and their links work.** Chris Nova reported that every apostrophe in a podcast's show notes read as `&#8217;`. Two faults did it: notes that were plain text were never decoded at all, and feeds that encode twice (`&amp;#8217;`, common with WordPress podcast plugins) kept one layer after the other was taken off. Every piece of publisher text now goes through one shared cleaner that takes off every layer, up to three, and tidies non-breaking and zero-width spaces: show notes, episode and show titles, station names and descriptions from every source, YouTube descriptions, the ACB calendar and OPML titles (`quill/core/display_text.py`).
- **View Show Notes on an episode row.** Station Details shows notes as plain text, which turns a link into an address to retype. An episode with notes now has **View Show Notes...** on its context menu, which opens QUILL Cast's Show Notes window: links are links, Tab moves between them, Links in These Notes lists them, and Save As keeps them as links in HTML and Markdown (`quill/ui/radio/browse_show_notes.py`).
- **Podcasts over http and https, explained.** The user guide has a new section,
  "Podcasts with http and https addresses": https is tried first, a password is
  never sent over plain http, certificates are checked the way Windows checks
  them, and what to try when a certificate cannot be verified.

### YouTube

- **Search YouTube for videos, playlists and channels (Station > Search YouTube..., Ctrl+Shift+6).** Asked for by a listener. Search Stations only ever found YouTube *videos* (yt-dlp's `ytsearch`); this asks YouTube's own results page once per type with the type filter its Filters menu applies (`sp=EgIQAQ%3D%3D` videos, `EgIQAw%3D%3D` playlists, `EgIQAg%3D%3D` channels), flatly and at the same time, and answers in Browse Stations' Search Results branch. Every row says what it is first -- "video, 12 minutes, Rick Steves", "playlist, Rick Steves", "channel, 1.2 million subscribers" -- and the count is said once. A video plays, a playlist opens into its videos, and a channel opens into Uploads, Live (live now first, then past broadcasts) and its playlists. Also the first row under YouTube in Browse Stations, and on the Command Palette. YouTube's results page carries no video count for most playlists, so a playlist row names one only when YouTube does (`quill/core/radio/youtube_search.py`, `quill/ui/radio/youtube_search_ui.py`).
- **Read Comments for a YouTube video (Video > Read Comments..., Ctrl+Shift+7, and on every YouTube video row).** A peer window: one row per comment, "author: first line ... (likes, when)", replies right after the comment they answer and saying whose it was, the selected comment in full in a read-only box, Search comments filtering as you type with the count said once after a pause, Top comments or Newest first, Load More a hundred at a time up to a thousand (yt-dlp walks a thread from the start, so each page asks again with a higher `max_comments`), and Copy Comment. Escape closes it and focus goes back where it was; a failure is one sentence and a Recent Problems entry (`quill/core/radio/youtube_comments.py`, `quill/ui/radio/youtube_comments_window.py`).
- **Follow a channel in Quill Radio, or subscribe on YouTube.** Every channel row -- search results, My YouTube, the ones you follow -- offers **Follow This Channel in Quill Radio** (the existing local list, no account) or **Stop Following This Channel**, and **Subscribe on YouTube...**, which says what will happen and opens the channel's own `?sub_confirmation=1` page in the browser, where YouTube asks you to confirm. Quill never calls YouTube's subscribe endpoints itself; that page is also where YouTube's own bell lives.
- **Notify Me About New Videos, on a followed channel.** Quill's own bell, mirroring Notify Me About This Podcast: off for every channel until you turn it on, checked on the podcast schedule (the same timer, the same launch check, one channel at a time, a flat listing of the five newest uploads), the first look a baseline rather than news, and each new upload one Notifications entry, "New on `<channel>: <title>`", with one desktop notice and one sound per check under the same quiet hours. Enter on the notice plays the video. Stop Following turns the bell off too (`quill/core/radio/youtube_channel_alerts.py`).
- **My YouTube, with your own sign-in (Preferences, off by default).** **Use my YouTube sign-in from my web browser**, with **Read the YouTube sign-in from** Edge, Chrome, Firefox, Brave, Opera or Vivaldi, or a cookies.txt file chosen with the standard file picker. When on, a **My YouTube** branch appears under YouTube: Home (`:ytrec`), Subscriptions (`:ytsubs` and `feed/channels`), Watch Later (`:ytwatchlater`), Liked Videos (`:ytfav`) and Your Playlists (`feed/playlists`), and every YouTube request carries the sign-in. yt-dlp is handed only the browser's name (`cookiesfrombrowser`) or the file's path (`cookiefile`); Quill never copies, stores or logs a cookie value, the setting is its own file that Export My Setup leaves behind, and `redaction.py` now drops Google session-cookie and cookies.txt-shaped lines from logs and crash bundles. A Chromium browser that keeps its cookies locked or app-bound is said in one sentence with what to try -- close it, choose Firefox, or use a cookies.txt file (`quill/core/radio/youtube_signin.py`).
- **Live Chat, the YouTube Video window, sponsor skipping and filtered search.** Video > YouTube > Live Chat... (Ctrl+Alt+Shift+7, and Live Chat... on a video's row) reads a live stream's chat, or a finished stream's replay, as a list where new messages never move you, take focus or make the list re-read itself; Follow new messages, Pause (Space) with a count on resume, and Speak new messages (off by default; every message, only paid/moderators/owner, or a word you choose; at most once every few seconds, bursts said as a count, Quiet Hours honoured, Ctrl+S) are all there, with Ctrl+Up/Down by author, Ctrl+J, Ctrl+L, Ctrl+T and F6. Emoji read as words and links as links. Read through chat-downloader 0.2.8, now bundled. YouTube Video... (Ctrl+Alt+Shift+8) shows the description, its timestamped moments (Enter jumps there), a premiere countdown with a reminder, Save Audio and Live Chat. Skip Sponsor Segments... (Ctrl+Alt+Shift+9) skips SponsorBlock-marked parts, off by default, sending only a four-character hash prefix. Search YouTube with Filters... (Ctrl+Alt+Shift+0) adds type, upload date, length and sort, and YouTube Music songs. Channels gain Shorts and About This Channel...; My YouTube gains History.
- **YouTube has its own chapter in the user guide (now Chapter 11, YouTube).** Everything that was spread across other chapters -- playing and keeping a link, saved channels and playlists, the Takeout import, moving around a finished video, captions and the transcript, YouTube in Search Stations, Repair YouTube Support -- is gathered there with the new features, each old place leaving a one-line pointer; the chapters after it are renumbered. Local Media then got a chapter of its own too, Chapter 10, so YouTube is Chapter 11 and the chapters after it run 12 to 16.
- **Every newer YouTube request goes through one door.** Search, a channel's live tab, My YouTube, comments and the new-video check share `quill/core/radio/youtube_requests.py` -- one reviewed network-egress entry, Safe Mode refused before yt-dlp is imported, and failures said as one plain sentence. The existing YouTube resolvers and channel listings carry the sign-in too when it is on.

### Ask QUILL Radio

- **Ask QUILL Radio (Community menu, Ctrl+Shift+8): a conversation that knows what is playing, on your own ChatGPT plan.** The radio's own assistant, and the first AI in Quill Radio. It runs on the ChatGPT subscription you already pay for -- **Use My ChatGPT Subscription** (Alt+F5) opens your browser on OpenAI's own sign-in page, you allow "QUILL Radio" to use your plan, and you come back signed in; no key, no per-question bill, and nothing through QUILL's servers -- and it knows one thing ChatGPT on the web does not: the station and the title the stream is announcing go with every message (it works from that text alone: it never listens to the stream, records or transcribes). "What is this song, and who made it?", "tell me about this station", "what was the news story they just mentioned" need no names typed, and **Ask About What's Playing** asks for you. A **Quick questions** list offers nine prepared questions: six about what is playing, and three that attach something you keep -- your favorites, the songs logged on this station, or the stations you have played recently -- each saying exactly what and how many before you press Enter, so nothing about you leaves the computer unless you choose it. It is a peer window on the Window menu with the transport keys live, replies are read aloud as they arrive, and the model is your plan's own list. **Allow web search** is off until you check it. Only a refresh token is kept, in the credential store under Quill Radio's own name; **Sign Out** (two presses) revokes it at OpenAI and forgets it here, **Forget on This Computer** forgets it here only, and neither button exists until you are signed in. Deliberately absent: QUILL's free AI service and an API-key route -- it is your plan, or nothing, and the window says so. Off in Safe Mode (`quill/core/ai/chatgpt_account.py`, `quill/ui/radio/ask_radio_window.py`, `quill/ui/radio/ask_radio_wiring.py`).
- **Each app keeps its own ChatGPT sign-in.** Signing in to QUILL Cast, QUILL Lite or QUILL no longer overwrites Quill Radio's sign-in, and signing out of one leaves the others signed in. Use My ChatGPT Subscription (Alt+F5) says when another app on this computer is already signed in, so signing in here is one Allow in the browser (`quill/core/ai/chatgpt_state.py`).

### Notifications, reminders, notes and Activity

- **Notifications... (Ctrl+Alt+Shift+F3, Help menu): everything the apps have told you.** A desktop notification is a good way to be told something and a terrible way to remember it -- it appears over what you were reading, leaves on its own schedule, and if your screen reader was mid-sentence it may never have been read at all. So the notification is not the record; this list is. One line per item, newest first, unread marked with the word "New" rather than a colour or a bullet so it survives being read aloud. Enter opens what it was about. It is a shared list, so a notification Quill Radio raised is one QUILL Cast can show you (`quill/core/notifications.py`, `quill/ui/notification_center.py`).
- **How many notifications are unread, without opening the list.** The status
  bar has a **Notifications** cell ("3 new", or "None new"); Enter on it opens
  the list. **Help > Notifications...** says the count too, such as
  "Notifications (3 new)...", whenever some are unread.
- **Reminders now wait in Notifications.** When a tune-in reminder goes off it
  is spoken and shown as before, and now it also stays in **Help >
  Notifications...** (Ctrl+Alt+Shift+F3), so you can find it if you were away.
  For a station reminder, Enter on the row plays the station. The guide always
  said reminders were kept there; until now they were not.
- **Community > What's New, in one key** (Alt+Shift+N) tells you in one
  sentence what arrived since you last looked: new episodes, new videos from
  channels you follow, and reminders that went off. Press it again and it says
  "Nothing new". The details stay in Notifications. (Not to be confused with
  **Help > What's New**, Ctrl+Shift+F1, which opens this changelog; see "Help
  and settings" below.)
- **A note to yourself on any station or podcast.** **Note to Self...** on any row, beside Set a Reminder. Whatever you write is read back in the details pane the next time you arrow onto that row -- which is the point: a note you have to open a window to see is a note you have to remember you wrote. "The morning show is the good one." "Only worth it on Sundays." Emptying the box removes the note, and it is kept against the station's address rather than its name, so it survives a rename or a catalogue refresh (`quill/core/radio/item_notes.py`).
- **Reminders read your note on the station.** When a reminder for a station
  goes off, it now also reads the note you keep on that station (**Note to
  Self...**), such as "Your note: Only the first hour is worth it."
- **Activity (Help, Shift+F9) and Repeat Last Result (F9).** Everything the radio told you this session, newest first, each with its next actions -- Retry, Open Folder, Copy Details -- and one key that says the newest result that mattered again. A settings file that could not be saved is said once, with the reason, and offers Retry and Open Folder in Activity; a later save that works is said too (`quill/core/activity.py`, `quill/ui/activity_window.py`, `quill/core/persistence_outcome.py`).

### Help and settings

- **Help > What's New** (Ctrl+Shift+F1, What's &New on the Help menu, after
  Release Notes) opens this changelog in your browser (2026-10-25). Every
  standalone QuillVille app has it on the same key.
- **Find a setting in Preferences.** A box at the top of Preferences: type a word, press Down to reach the matching settings, and Enter goes to one. Ctrl+F returns to the box, and searching never changes or saves a setting. It is the same box QUILL Cast and QUILL Lite have (`quill/ui/preferences_search.py`).
- **Preferences opens at once instead of after two seconds.** Reported: "why is it taking two seconds or longer to bring up preferences?" The output-device list behind that window asked Windows for every device on the computer and then picked the sound cards out in Python -- on the reporter's machine, 4,048 devices in 2.4 seconds, to find 2. pywinrt will not take `DeviceInformation.find_all_async`'s overloads positionally (both spellings raise "Invalid parameter count"), which is why the first version swept everything; it names its overloads instead, and `find_all_async_device_class` returns the real sound cards in 8 milliseconds. The family list ran that sweep twice and hit its own five-second timeout, so the device list could also come back empty. The machine-wide sweep is kept as the fallback for a runtime without the named overload -- slow, never broken (`quill/ui/audio/winrt_engine.py`).
- **Enter in Preferences presses OK.** After changing a dropdown, such as the playback engine, Enter did nothing: the dropdown kept the key instead of handing it to the default button. Enter now presses OK from anywhere in the dialog except a button, which is its own answer, and a multi-line box, where it is a new line (`quill/ui/app_preferences_dialog.py`, shared by every app's Preferences).
- **Share these choices with my other Quill apps.** A Preferences checkbox, off until you turn it on. With it on here and in another Quill app, Announce dialog transitions stays the same in both, and Quill Radio says when it picks up a choice from another app. Nothing about keys, focus or the screen reader is shared (`quill/core/family_preferences.py`, `quill/ui/family_sharing.py`).
- **Undo History (Edit menu, Ctrl+Alt+Shift+A).** The last ten things you can take back, newest first, each with Undo This One, so a mistake from three steps ago can be undone without losing what came after. Ctrl+Z still takes back the newest, and the one before when pressed again. QUILL Cast has the same list (`quill/core/undo_last.py`, `quill/ui/undo_history_dialog.py`).
- **Record Key in Show and Hide Key.** The key box has a **Record Key...**
  button (Alt+R): press the combination you want and it is written into the box
  for you. Typing it still works, and is the way for a key another program has
  already taken, which never reaches the window.
- **Ctrl+Alt+Shift+R is Quill Radio's alone, and four Radio keys work beside the other apps.** QUILL's Keymap Editor, QUILL Lite's Keyboard Manager, QUILL Cast's Restore from a Backup and QUILL Studio's Resume Last Book on Launch sat on Radio's system-wide show and hide key and have moved. Quill Weather, Inkwell, the Media Player and Converter no longer take a show and hide key by default, so Restore from Backup (Ctrl+Alt+Shift+W), Recording Settings (Ctrl+Alt+Shift+I), Recent Problems (Ctrl+Alt+Shift+P) and Choose Columns (Ctrl+Alt+Shift+C) fire while those apps run (`quill/core/family_chords.py`).
- **Suggest a Station or Podcast no longer guesses what it is.** **What is it**
  starts on **Choose one**, and nothing is sent until you choose a radio station
  or a podcast. Before, it started on A radio station, so a podcast sent without
  touching that list was filed as a station. The Address help now says what the
  window really accepts: `https://` or `http://`.
- **QUILL Transcribe behind Dictate Here.** Quill Radio hands dictation to QUILL Transcribe, and if QUILL Transcribe is not on your computer, nothing is downloaded until you say yes. (For a while QUILL Transcribe was on the QuillVille menu too; that menu has since left Quill Radio, as "No more QuillVille menu" above says.) User guide: "Dictating a search".
- **Edit > Dictate Here (Ctrl+F11).** In Search Stations or any other text box, press Ctrl+F11 and QUILL Transcribe dictates into it, starting in the tray if it is not running. Quill Radio has no speech engine of its own; your words and dictation commands are QUILL Transcribe's. It now shows in every copy of Quill Radio, not only developer builds: whenever QUILL Transcribe is part of your copy of the family, which is every public build from QUILL Transcribe's release on 1 November 2026 (dict.md D-16).
- **The user guide explains Dictate Here in full** (2026-10-17). "Dictating a
  search" now says what happens in each case when you press Ctrl+F11 (QUILL
  Transcribe running, not running, Quill Inkwell dictating, not installed, or
  not answering), that the speech engine is the one chosen in QUILL Transcribe
  (Model > Choose Model, Ctrl+M there), that your voice stays on your computer
  unless you chose OpenAI or a speech provider in QUILL Transcribe, and its
  limits: Ctrl+F11 starts dictation but does not stop it.

### Your data: saves, backups and connections

- **Backups say what they hold, and name anything they leave out.** A listener about to reset two computers, with recordings and backups in a OneDrive folder, heard that some items were skipped and nothing about which. That was Export My Setup, which is shared with QUILL Cast and counted the Cast stores a Radio-only computer has never made as "skipped"; nothing was lost, but nothing said so. Now every backup, restore, Export My Setup and Import My Setup that leaves anything out says how many and offers **Show what was left out, and why?** -- one row per item with its reason (stored only in OneDrive, in use by another program, a path too long for Windows, could not be read) and what to do -- and a backup also writes the list to Recent Problems. Back Up Stations and Settings (Ctrl+Shift+U) now carries everything a Radio listener builds: the podcasts you follow and where you are in each episode, notes, tags, bookmarks, Go To, reminders, recording settings and more, where it used to carry only favorites, settings, the wake-up timer, the recording schedule and tags. If your favorites, settings or podcasts cannot be read the backup fails and says why, rather than saving one without them, and the finished file is read back before success is announced. Recordings come from the folder Recording Settings names -- the backup used to look in the default Music folder whatever you had chosen -- and a recording stored only in OneDrive is downloaded as it is copied, with progress, unless there is not room for it. Backups in the recordings folder are not copied into the next one, and a restore leaves a recording that is already there alone (`quill/core/radio/backup.py`, `quill/core/radio/backup_recordings.py`, `quill/core/skipped_files.py`, `quill/ui/radio/skipped_items_dialog.py`).
- **Radio settings saves are steadier when Quill Radio closes** (2026-10-17). A
  change saved in the last moment before the window closed (a volume change, a
  timer, a setting) is now written straight away instead of being refused, and
  a save that fails after the window has closed is written to the log rather
  than spoken as "Radio settings could not be saved" over whatever you had
  moved on to. If Quill Radio's data folder disappears while a save is on its
  way (a clean-up tool, a synced folder that went offline for a moment), the
  folder is made again and the save goes through. While Quill Radio is open, a
  save that genuinely fails is still announced, as before.
- **Routine history saves run in the background.** Preferences, station
  website corrections, favorites and related settings use detached snapshots
  on one ordered writer. Pending changes are coalesced, storage failures are
  reported, and shutdown records whether the final save was confirmed within
  its bounded wait instead of silently claiming success.
- **HTTPS uses the Windows certificate store.** Shared podcast requests and
  other Python HTTPS clients recognize trusted Windows and
  organization-managed roots while keeping hostname and certificate
  verification enabled. Invalid certificates still fail; podcast diagnostic
  reports include verification details without exposing feed credentials.
  Portable packaging also checks that the declared certificate-store backend
  and required Windows dependencies are included.
- **One certificate check for everything.** Station lists, ICY song titles,
  station status checks, YouTube and every other secure connection now check
  certificates the same way Windows does, through the one shared check, and a
  test fails the build if a new one does not (`quill/core/net.py`,
  `tests/unit/core/test_tls_one_check.py`). When a certificate cannot be
  verified, Browse Stations says so in one sentence with what to check, instead
  of "could not be reached". The Troubleshooting chapter has a new section on
  it.

## [3.0.4] - 2026-09-28

One fix, for the worst thing an app can do: nothing. A listener's portable copy did not open, did not say why, and left no trace. From 3.0.4 the launcher says what happened.

- **When Quill Radio cannot start, it says so.** `QuillRadio.exe` starts the app's Python engine and, until now, waited for it and discarded the result: the engine has no console, so an error at start-up went nowhere, and a file Windows refused to load ended it before any Python ran. Now the launcher keeps a launch log of everything the engine reports (`data\logs\launch.log` beside a portable copy; `%APPDATA%\Quill\logs\QuillRadio-launch.log` for an installed one, next to `quill.log`), and when the engine exits with an error it opens one plain message a screen reader reads on its own: "Quill Radio did not start", the reason in words, where the log is, and the support address to send it to. Windows' own silent endings get their words too: a missing DLL says which two things to check, a 32-bit or damaged file says so, and "access denied" names antivirus and folder permissions. An ordinary close, and a second launch that hands over to the copy already running, stay silent as before (`quill/native/launcher/launch_report.c`, shared by every QuillVille app's launcher).
- **Opening `QuillRadio.exe` from inside the zip is recognised.** File Explorer, 7-Zip and WinRAR all let you press Enter on a file inside a zip; they copy that one file to a scratch folder and run it alone, and nothing else in the program is there. That used to read as "this portable copy is incomplete", which was true and no help. Now it says the zip was never extracted and walks through Extract All.
- **Up is louder on the volume slider.** A listener wrote that the slider was backwards: Up made it quieter and Down louder. It was, because a Windows slider on its own treats Up as "towards the start", the left end. Now Up and Page Up raise it and Down and Page Down lower it, on the main window's slider and the ones in Browse Stations and Search Stations, and on every other slider in Quill Radio (Sound Enhancements' bass, mid, treble and Auto-Adapt, caption opacity). Left, Right, Home and End are unchanged, and Ctrl+Up and Ctrl+Down still reach Volume Up and Volume Down from the slider. The rule is family-wide: the same helper (`quill/ui/slider_keys.py`) is on every slider in every QuillVille app, and a gate fails the build for a new slider without it.
- **Export Podcasts to OPML.** Quill Radio could import an OPML file and not write one; the way out was in Quill Cast alone, which a Radio-only listener or a portable copy with its own data folder does not have. **Export Podcasts to OPML...** now sits beside Import on the Subscriptions folder's menu and the Podcasts branch's menu, and in the command palette. It writes the whole shared library, folders included, through the same core exporter Cast uses, suggests `quill-radio-podcasts.opml`, speaks the count ("Exported 12 podcasts to ..."), says so rather than writing an empty file when there is nothing to export, and reports a file that could not be written. The library verbs moved to `quill/core/radio/row_actions_podcasts.py` to keep `row_actions.py` under its ceiling.
- **Version 3.0.4** in the app, the installer, the portable zip and the documents. The user guide gains "If Quill Radio does not start" in Troubleshooting.

## [3.0.3] - 2026-09-28

Westwood One's live sports channels, and five fixes from the first days of 3.0: keys that are easier to press, favorites that started slowly every
time, Help documents that did not open, the Stop button, and updates -- which a
portable copy can now install itself, now or when you close.

- **Westwood One Sports** in Browse Stations: the network's ten live event
  channels (StreamTheWorld mounts `WWODEN1` to `WWODEN10`, found from its own
  Triton player -- one to ten answer Triton's lookup, nothing else does),
  listed by StreamTheWorld's stable `livestream-redirect` address so a channel
  never goes stale; during the NCAA tournaments each carries a different game
  (`quill/core/radio/westwood_one.py`). The recovery ladder now reads the mount
  out of a redirect address too, so a channel that fails is re-resolved.
- **Keys that are easier to press** (BITS, BrailleNote Evolve): the QuillVille
  menu's rows carry access letters, so Alt+Q then one letter opens an app, and
  each row is now a command (`quillville.open_<app>`) registered with the app
  and bound through its keymap, so Keyboard Shortcuts lists it and it can be
  rebound; the Ctrl+Alt+Shift+F7-and-up chords are only defaults
  (`quill/ui/quillville_menu.py`, shared by every app and QUILL). The user
  guide gains "Keyboard access without chords".
- **A repaired favorite stays repaired.** When a favorite's saved address
  stopped working, Quill Radio found the current one and played it, then looked
  the favorite up by the *new* address to save it -- so a favorite keyed by its
  address (one from StreamTheWorld, a station's website, or added by hand) was
  never found, never healed, and every session waited out the dead address and
  repaired it again: the slow start and "reconnect" a listener heard on KSPN.
  It is looked up by the station that failed now
  (`quill/ui/radio/stream_recovery.py`, extracted from `main_frame_radio.py`).
- **Help > User Guide, Release Notes and Product Requirements open again**, in
  both editions. They looked for documents beside the running Python -- the
  shared engine when installed, and not at all in a portable copy, which is not
  a frozen build -- instead of beside `QuillRadio.exe`. The launcher's folder
  (`QUILL_LAUNCHER_DIR`) is searched first now (`quill/core/app_folders.py`);
  Cast, Weather, Audio Studio, the Converter and QUILL Lite's tutorial book
  used the same lookup and are fixed with it.
- **The Stop button is back** in the main window (Alt+T), first in the row
  before Mute and Volume; the same as Ctrl+Period and the Playback menu's
  Play item, which reads Stop while something plays
  (`quill/ui/radio/stop_button.py`).
- **Install when I close.** The Update downloaded window offers it beside
  Install and restart now: the update is applied when the app is next closed,
  however long that is, and the app is not reopened (`self_update`:
  `when="on_close"`). Shared with QUILL Lite and the other apps.
- **A portable copy updates itself.** In 3.0.0 to 3.0.2 the portable updater
  refused ("not a packaged build") because the running Python is the bundle's
  `pythonw.exe`; it now updates the launcher's folder in place, keeping `data`,
  waits for both the app and its launcher to exit, and restarts through
  `QuillRadio.exe`. A portable 3.0.0 to 3.0.2 has to be updated once by hand;
  the release notes say how.

## [3.0.2] - 2026-09-28

A fix release for one thing a listener met on the first day of 3.0.1: pressing
a Quill Radio pinned to the taskbar opened a message instead of the radio.

- **A pinned Quill Radio starts Quill Radio.** Pin a running app to the taskbar
  and Windows pins the program it sees -- the shared QuillVille engine every
  app runs on -- with nothing to say which app. Pressed, that pin said
  "QuillVilleRuntime.exe is the shared engine the QuillVille apps run on; it is
  not an app of its own." Now the engine starts the app instead: Quill Radio,
  when it is the only QuillVille app on the computer.
- **With several QuillVille apps installed, it asks which.** A short list, Open
  a QuillVille app, names the installed apps with Quill Radio first; arrow to
  one and press Enter, or Escape to open nothing.
- **New pins are made right.** Quill Radio now tells Windows which app it is,
  and its Start Menu and desktop shortcuts carry the same identity, so pinning
  the running window pins the Quill Radio shortcut itself, which starts the app
  the proper way.
- **A pin made before 3.0.2 still works**, through the fix above. To have it
  join the running window on the taskbar again, right-click it, choose Unpin
  from taskbar, then pin Quill Radio again from the Start Menu or from its
  running window.

## [3.0.1] - 2026-09-27

A fix release, and the one to install. Quill Radio 3.0.0 is withdrawn and its
downloads are gone; 3.0.1 carries every feature of 3.0 and makes the app start,
every way you can start it, with its full playback engine and nothing left to
download. Help > Release Notes (Shift+F1) tells the same story at more length.

### 3.0.1 in brief

- **It starts.** On some fresh installs 3.0.0 stopped at launch with "Unhandled
  exception in script". 3.0.1 opens, every time.
- **Start with Windows starts Quill Radio.** 3.0.0 started only the shared
  engine underneath it, which on its own is not an app.
- **Scheduled recordings wake the computer and record.** The wake-up task named
  a program that did not exist, so a recording that needed it never began.
- **Your computer is repaired for you.** A Start with Windows entry or a
  pending recording wake written by 3.0.0 is rewritten the next time Quill
  Radio opens. Nothing is ever created that you did not turn on.
- **The full player, however you open it.** A taskbar pin or an old desktop
  icon could leave Quill Radio on the classic Windows Media player, without
  Rewind, Volume Boost or output-device choice. The bundled mpv engine and
  ffmpeg are now found from every starting point, and the installer replaces an
  old desktop icon with a good one.
- **Everything is in the box.** ffmpeg, mpv, yt-dlp, the JavaScript engine
  YouTube needs (Deno) and the OptiLab Core adapter ship inside both downloads.
  Nothing downloads the first time you use a feature.
- **Repair means repair.** Help > Repair FFmpeg... (Ctrl+Alt+F), Help > Repair
  mpv Playback Engine... (Ctrl+Alt+M) and Station > Repair YouTube Support...
  (Ctrl+Alt+Y) are named for what they are: emergency tools you should never
  need. Repair YouTube Support now actually works in an installed or portable
  copy.
- **Tab moves on from your favorites.** In the main window, Tab on the favorite
  stations list stayed on the list; only Shift+Tab left it. Tab now moves on to
  Mute and Volume, and back round, the way Shift+Tab always did.
- **An installer a screen reader can read.** Create a desktop icon and Launch
  Quill Radio are real Windows checkboxes that say whether they are checked.

### Upgrading from 3.0.0

- Download `Quill-Radio-Setup-Shared-3.0.1.exe` (the installer) or
  `Quill-Radio-Portable-3.0.1.zip` (unpack anywhere) from
  <https://github.com/Community-Access/quill/releases/tag/quill-radio-v3.0.1>.
  Both are code-signed.
- Install 3.0.1 over 3.0.0. Your favorites, settings, history, recordings,
  schedule and keys all stay. If your 3.0.0 opens, Help > Check for Updates...
  (Ctrl+Alt+U) offers the matching download.
- For a portable copy, unpack the 3.0.1 zip and copy the `data` folder from
  beside your old `QuillRadio.exe` into the new folder before you first open
  it. That folder is everything the copy knows: favorites, settings, history,
  recordings and downloads.
- There is nothing to redo. Start with Windows, a pending recording wake and an
  old desktop icon are all repaired automatically: the first two when 3.0.1
  first opens, the icon by the installer.

### Fixed

- **The app starts on a fresh install.** Quill Radio runs on the shared
  QuillVille Runtime, and a windowed Windows program has no console to write
  to. 3.0.0's runtime launcher wrote to one anyway, so on some machines the
  first write raised "'NoneType' object has no attribute 'write'" and Windows
  showed "Unhandled exception in script" where the app should have been. The
  launcher now gives those writes somewhere harmless to go before anything else
  runs.
- **Opening the runtime on its own explains itself.** Started without an app,
  `QuillVilleRuntime.exe` now says in a plain message box that it is the engine
  the QuillVille apps run on, not an app, and to start Quill Radio from its own
  Start Menu shortcut. It used to print a line to a console nobody could see,
  or crash.
- **A crash at start leaves something support can read.** If the runtime ever
  meets an error it cannot handle while starting an app, it saves the details
  to a text file under `%LOCALAPPDATA%\QuillVille\Runtime\crash-reports`
  instead of a traceback box. Send that file to support@community-access.org
  and a person can see exactly what happened.
- **Start with Windows starts Quill Radio.** Every build since the move to the
  shared runtime wrote the Windows Run entry as the bare
  `QuillVilleRuntime.exe`, with nothing to say which app to run, so each
  sign-in showed the runtime's message (or, before this release, its crash) and
  no radio. The entry now starts Quill Radio through its own `QuillRadio.exe`,
  which keeps working when a future runtime update moves the runtime to a new
  folder.
- **The recording wake starts Quill Radio.** When you schedule a recording and
  allow Quill Radio to wake the computer, it registers a Windows task that
  starts the app at the right moment. 3.0.0 put the whole command line where
  Task Scheduler expects the path of one program, so the task named a file that
  did not exist and the computer woke to nothing. The program and its arguments
  now go in their own places, and the wake starts Quill Radio in time to
  record.
- **Entries already on your computer are repaired.** Fixing the command alone
  would have left 3.0.0's entries broken until you happened to turn the setting
  off and on again. So each time Quill Radio opens it checks, in the background
  and without delaying the launch: a Start with Windows entry that exists and
  is stale is rewritten, and a recording wake that is enabled, still ahead and
  stale is registered again for the same moment. Nothing is created, nothing is
  touched in a portable copy or in Safe Mode, and a locked-down registry costs
  only the repair, never the launch.
- **The bundled mpv engine is found however Quill Radio is started.** Pin Quill
  Radio to the taskbar while it is running and Windows can pin the runtime
  itself rather than the app's launcher. Started that way, 3.0.0 never learned
  where its own folder was, reported "mpv engine not available" and fell back
  to Windows Media (classic), which cannot rewind live radio, boost volume or
  choose an output device. mpv is now looked for beside the runtime as well, so
  the full engine is there from every starting point.
- **ffmpeg is found the same way**, so recording and conversion work however
  the app was opened.
- **Opening another QuillVille app from the Apps menu starts it.** The apps
  share one runtime, so a sibling is the same runtime started with a different
  app. 3.0.0 looked for a separate program file beside the runtime, which does
  not exist.
- **Repair YouTube Support works in the copy you actually have.** It used to
  install the new yt-dlp with pip, and neither the shared runtime nor the
  portable copy carries pip, so the repair failed in exactly the places it was
  needed. It now reads the newest release from the Python Package Index,
  downloads it, checks it against the SHA-256 checksum the index publishes
  before using it, and unpacks only yt-dlp itself (plus a matching yt-dlp-ejs
  when the new yt-dlp needs one).
- **"Already up to date" is an answer, not an error.** When the built-in
  YouTube helper is already the newest, Repair YouTube Support says so in an
  information message rather than reporting a failure.
- **A repaired YouTube helper never outlives its welcome.** A copy fetched by
  Repair YouTube Support is used only while it is newer than the one built into
  Quill Radio, so installing a later Quill Radio never leaves you running an
  older helper.
- **A portable copy with missing files says so.** A portable launcher never
  offers to download the runtime. If `pythonw.exe` and the files beside it are
  missing, it says the copy is incomplete and suggests unpacking the whole zip
  again, keeping every file together, or checking whether antivirus quarantined
  part of it.
- **Tab leaves the favorite stations list.** In the main window, Tab on the
  favorites list stayed on the list while Shift+Tab left it, so the only way
  forward was the long way round. The list sits in the main window's swappable
  middle (the part that can also show Browse, Search, Recordings or the
  Player), and a Tab leaving that middle named the wrong window, so it came
  straight back in. Tab now goes on to Mute, then Volume, then the now-playing
  line and back to your favorites; Shift+Tab walks the same circle the other
  way, and whichever view the main window shows is entered at its first control
  going forward and its last going back.
- **The installer's checkboxes tell a screen reader their state.** Create a
  desktop icon and Launch Quill Radio were drawn as a custom list that screen
  readers announced as "not checked" whatever their state. They are now native
  Windows checkboxes, on a Select Additional Tasks page and on the Finished
  page. Both still start unchecked, and a silent install launches nothing.
- **An old desktop icon is replaced, not kept.** Installers before 3.0 pointed
  the desktop icon straight at the runtime, skipping the app's launcher and
  landing on the same Windows Media fallback. When the installer finds a Quill
  Radio desktop icon, it checks the Create a desktop icon box for you, removes
  the old icon and writes a new one that starts Quill Radio properly. Uncheck
  the box if you would rather have no desktop icon at all.

### Changed

- **Everything is bundled; nothing downloads on first use.** Both downloads now
  carry Deno 2.9.7, the JavaScript engine yt-dlp uses to answer YouTube's
  signature and "n" challenges, with its SHA-256 checksum pinned at build time,
  and yt-dlp-ejs 0.8.0, the scripts it runs. Without them some YouTube formats
  went missing or played throttled. The scripts come only from the bundled
  package: yt-dlp never fetches code from npm or GitHub, and Deno on your PATH
  is never used, only the copy Quill Radio shipped and verified.
- **The media tools install in every order.** If another QuillVille app put the
  shared runtime on your computer first, the Quill Radio installer still adds
  Deno and the OptiLab Core adapter, so Exact OptiLab processing and YouTube
  playback do not depend on which app you installed first.
- **Get became Repair.** Help > Get FFmpeg... is now **Help > Repair
  FFmpeg...** (Ctrl+Alt+F), Help > Get mpv Playback Engine... is now **Help >
  Repair mpv Playback Engine...** (Ctrl+Alt+M), and Station > Update YouTube
  Support... is now **Station > Repair YouTube Support...** (Ctrl+Alt+Y). In
  Audio Health (Ctrl+Alt+Shift+M) the buttons are **Repair FFmpeg...** (Alt+R)
  and **Repair mpv...** (Alt+M). The keys are unchanged. Every message that
  used to send you to a Get item now names the Repair item.
- **Version 3.0.1** everywhere: the app, the installer, the About box, the
  support and suggestion emails, the user guide, the tutorials, the website and
  these notes.

## [3.0.0] - 2026-09-26

### 3.0 in brief

- **Two downloads.** `Quill-Radio-Setup-Shared-3.0.0.exe` (the installer,
  recommended) and `Quill-Radio-Portable-3.0.0.zip` (unpack anywhere), from
  <https://github.com/Community-Access/quill/releases/tag/quill-radio-v3.0.0>.
  A portable copy writes nothing to the computer it runs on.
- **Browse Stations (Ctrl+B) is a place, not a list.** One tree holds radio
  stations, radio reading services, podcasts, audiobook libraries, Television
  (iptv.org) and YouTube, and the Station Catalog keeps the whole station
  directory on your computer, so search still answers when a directory is down.
- **Live radio can be rewound, not paused.** Rewind 30 Seconds
  (Ctrl+Shift+Left) and Back to Live (Ctrl+Shift+L) work on a live station.
  Pause / Resume (Ctrl+Space) is for podcasts, recordings and files, and is
  dimmed with a reason on a live station.
- **Every big surface is its own window.** Browse, Search, the player,
  Recordings and the rest sit side by side; Ctrl+Tab moves between them, and
  Go To (Ctrl+G) opens a numbered list of every place in the app.
- **Help that answers where you are.** F1 explains any window and the control
  you are on; Help > Tutorials... (Ctrl+Alt+F1) teaches the app in 41 lessons;
  every menu item shows its key; the Command Palette (Ctrl+Shift+P) finds any
  command by name.
- **Podcasts with no account, and video you can use.** Keyless podcast search
  and subscriptions, transcripts with timings, chapters, captions, described
  audio and a Video window.
- **Recording you can trust.** Record Now (Ctrl+R), Schedule Recording
  (Ctrl+Shift+S) and Recordings (Ctrl+Shift+R), with interrupted recordings
  offered back at the next launch.
- **Your favorites, one key away.** Alt+1 through Alt+0 play your first ten
  favorites without opening anything, and like every key they can be changed in
  Help > Keyboard Shortcuts... (Ctrl+Alt+K).
- **Updates and support like QUILL Lite.** Help > Check for Updates...
  (Ctrl+Alt+U) shows what is new and offers the matching download; Help > Get
  Help from Support... (Ctrl+Alt+F2) writes to a person at Community Access.

### Final release changes (2026-09-26)

- **Two downloads, not four.** 3.0.0 publishes the installer
  (`Quill-Radio-Setup-Shared-3.0.0.exe`: installs the shared QuillVille Runtime
  if it is absent, then the app, with a Start Menu entry and an uninstaller --
  recommended for most people) and the portable zip
  (`Quill-Radio-Portable-3.0.0.zip`: self-contained, unpack anywhere, a USB
  stick included). The thin "Lite" installer and the Companion zip are retired,
  as QUILL Lite retired the same two (`scripts/build_release.ps1` header). The
  Companion zip installs nothing, so it binds to whatever shared runtime is on
  the machine -- which can be older than the app, and cannot self-heal. The thin
  installer traded a smaller download for a first-launch runtime download and a
  network dependency. Nobody already on one is stranded: both installers share
  an AppId, so the full installer upgrades a thin install in place, and a
  Companion copy's Check for Updates falls through to the installer.
- **A new portable copy offers an earlier copy's favorites.** Quill Radio 2.x
  kept its data in the computer's profile even when run from the portable zip,
  so a 3.0 portable copy would have opened empty. On first launch, when the
  bundle has no favorites and the profile has some, it asks once whether to
  copy them (with settings, recording schedule, reminders and download
  preferences) into the bundle. The profile is only read; nothing in the
  bundle is overwritten (`core/radio/portable_migration.py`).
- **A portable copy writes nothing to the host computer.** Settings, favorites,
  history and everything else live in the `data` folder beside
  `QuillRadio.exe`, from the very first launch, with no setting to find first.
  Deleting that folder turns it into an ordinary copy that uses this computer's
  profile. The same rule as QUILL Lite.
- **Check for Updates works exactly as QUILL Lite's.** Help > Check for
  Updates... (Ctrl+Alt+U) asks only "portable, or not" and offers the matching
  one of the two downloads (`match_edition=False`), replacing the four-way
  edition matching described under "Updates offer the edition you installed"
  below. The Update Available dialog shows the release's What's New notes in a
  read-only box that focus lands on, with **Update** (the default, Enter) and
  **Close** (Escape). A check you ask for that finds nothing says "You are up to
  date" in a dialog. The silent once-a-day check at launch speaks only when an
  update exists, and can be turned off in Preferences (Ctrl+,).
- **The last key and behaviour fixes**, each with a test:
  - **Stop is Ctrl+.** in every window, the main window included
    (`quill/apps/radio_main_keys.py`). It no longer shares Ctrl+Alt+P with
    Connect to Spotify.
  - **Alt+1 through Alt+0 quick play and Mute on Ctrl+Shift+O now work in the
    main window.** The first-run screen had always taught Alt+1; now it is true.
  - **Update Radio Reading Services is Ctrl+Alt+F10, and Ask the Audio
    Description Project is Ctrl+Alt+8.** Their old keys were swallowed by the
    system-wide show/hide hotkeys, and the generic Ctrl+Alt+Shift+Q show/hide
    default is no longer registered in an app that has its own.
  - **Every "Browse Stations" opens the Browse tree**
    (`quill/ui/radio/browse_door.py`). The Command Palette, the tray menu, the
    status bar and the first-run screen had been opening Search Stations.
  - **Upcoming (Ctrl+Alt+Shift+F) lists your scheduled recordings**, and its Go
    There button works.
  - **Import Stations reads M3U, M3U8, PLS, XSPF and ASX**
    (`core/radio/playlist_import.py`), not only M3U.
  - **Restore from Backup and Clear Song History default to the safe button**,
    so pressing Enter destroys nothing.
  - **The Resume Recording window and the close confirmation (Radio and Cast)
    no longer crash as they open** -- a freed `wx.NewIdRef`. A new Preferences
    row, **Interrupted recordings at launch** (Ask each time, Always resume
    them, Never resume them), undoes "Don't ask me again".
  - **Station > Quick Actions... (Ctrl+Alt+Q) orders only the right-click
    menu** of a station row and a Browse folder row. It no longer promises Enter
    or Ctrl+1 to Ctrl+9 behaviour it never had, and the recording list, which
    nothing read, is gone.
  - **Keymap Diagnostics in Quill Radio no longer lists QUILL's commands as
    orphans** (`core/keymap_query.py`), so Heal no longer deletes your QUILL
    key changes.
  - **Escape and Ctrl+F4 in the embedded player no longer close the whole
    app**, and the first-run tip no longer says live radio can be paused.
- **All feedback goes to support@community-access.org, and none of it to
  GitHub.** Suggest a Station or Podcast (Ctrl+Alt+9) now uses Get Help from
  Support's own mail handoff (`support_dialog.send_by_mail`): the form and its
  checks are unchanged, then the listener's mail program opens with the
  suggestion written -- subject "[Quill Radio 3.0.0] Suggestion: <name>" -- and
  the app says "Your mail program has opened with your suggestion written.
  Press Send there." No mail program: the whole suggestion goes on the
  clipboard, with the address named. Removed: the GitHub issues POST
  (`_post_issue`, and its network-egress entry), the bundled-token lookup, and
  the pre-filled GitHub issue page it fell back to (`pick_suggestion.browser_url`).
  Get Help from Support no longer goes through the feedback-hub dialog at
  all: email is its only route, so the hub and its token are not used. `scripts/build_release.ps1` no longer generates or requires
  the bundled feedback token, and `-TokenFile`/`-SkipToken` are gone.
- **One release-notes document instead of two.** Help > Release Notes
  (Shift+F1) opens `docs/release-notes-3.0.md`; the separate in-depth
  companion is retired.

### Added

- **A person you can write to.** Every app's Help > About window and the
  documentation now carry the support address:
  **support@community-access.org**, run by Community Access.
- **Television.** Quill Radio already played HLS video with captions and audio
  tracks; what it lacked was a way to *find* any. The new **Television
  (iptv.org)** branch -- just above YouTube -- carries about 9,300 playable
  channels from the iptv.org community catalog, the open, keyless index that is
  to TV what Radio Browser is to radio. Browse **By Country** or **By
  Category**; a country with local broadcasting (the US: ~1,700 channels)
  opens into **Nationwide** plus its **states**, each state carrying its own
  and its **cities'** channels, with the city named on the row. Search knows TV
  too, everywhere search exists -- and a **five-digit ZIP code** is understood
  as a place: type 66044 and you get Kansas television, not channels with
  66044 in the name. What was cut, deliberately and on the record: channels
  flagged adult (this is a family of applications), closed channels, channels
  with no stream, and streams that only answer a disguised browser identity --
  a row that fails when you press Enter is worse than no row. The catalog is
  the heaviest in the app (~28 MB), so it refreshes itself **weekly** and the
  branch carries **"Update the channel list now"** for whoever wants today's
  copy today. Two honest edges: **"Which channels can my antenna receive?"**
  opens antennaweb.org in your browser, because that tool has no public
  interface and scraping it is what this project refuses to do; and a
  **TV guide** appears on every channel a guide covers ("Now: ... Next: ...")
  the moment you drop an XMLTV file named ``tv_guide.xml`` into your data
  folder -- guides are a choose-your-own ecosystem, so the file is yours to
  choose, it works offline, and nothing is fetched for it.
- **Quillins can now contribute whole station sources, not just search
  results.** A Quillin that declares the new browse trio -- categories,
  stations, and an optional play-time resolve step -- appears as a full source
  under a **Quillin Sources** branch (only present while one is installed).
  Its rows browse, play, favourite and search like every built-in source; a
  row may carry an opaque key instead of an address and be resolved only when
  played, so a stream a provider must not cache never lands in a favourites
  file or an export; and any network a provider uses goes through the Quillin
  host's hardened fetch, bounded by the host allowlist its own manifest
  declares. The bundled **Radio Community Directory** sample now demonstrates
  the whole shape.
- **iHeart search got the service's own search engine.** Searching iHeart used
  to download a 3,700-station index and filter it by substring, then fetch a
  page per match. It now asks iHeart's own relevance search -- "kiss" answers
  Kiss 108 and KIIS FM, ranked -- in exactly two requests, streams included.
  Faster, better answers, and more respectful of the terms that bar copying
  the directory.

- **Sources can declare their own options, and two now do.** Right-click (or
  Shift+F10) on a source's row in Browse Stations and choose **Source
  Options...**: **Radio Paradise** asks which quality Enter should land on
  (320k AAC by default, down to 32k for a phone tether or up to lossless FLAC
  -- every other quality stays one arrow key away), and **SHOUTcast** asks
  whether to list everything the directory holds or only stations with
  listeners right now. The machinery is the point: a source declares its
  options as data and the app renders them with the platform's own dialogs, so
  the next source that wants a setting writes a tuple, not a dialog. Choices
  are remembered, cleaned on the way in (a hand-edited profile cannot poison
  them), and dropped if a later release removes the option.

- **Three new station directories, and one of them is the biggest one Quill
  Radio never had.** All keyless, all in the Browse Stations tree, all
  switchable off in **Browse Sources...** like every other branch.
  - **SHOUTcast Directory** and **SHOUTcast Top 500 (live)**. Quill Radio has
    always understood a SHOUTcast *server* -- it reads their status pages for
    What's Playing -- and has never had SHOUTcast's *directory*, which is the
    largest index of small independent broadcasters anywhere. It is now two
    branches: **by genre** (313 of them), and **Top 500**, which is the 500
    stations with the most listeners on SHOUTcast at this moment. Both arrive
    **sorted by live listeners, most first**, and that sort is the feature: a
    genre page carries 500 stations of which typically fewer than one in ten
    has anybody listening, so without it the first screen is parked mounts. Each
    station also brings what it was playing when the list was fetched, which is
    the fact you actually want when choosing. SHOUTcast caps a genre at 500
    stations; the branch says so rather than implying it is the whole genre.
  - **Live365** -- about 5,500 independent stations, browsable A to Z. Quill
    Radio could already play a Live365 link somebody handed it; it could not
    *find* one, because Live365's station API needs an account we will not ask
    you for. Its public sitemap needs nothing at all, so that is what this
    reads: one request a day, every station in it, and the stream address was
    already something Quill Radio knew how to work out for itself.
  - **Radio Paradise**, properly this time. It used to be a name search against
    another directory, which returned whatever a stranger happened to have
    registered. It is now the station's own channel list -- The Main Mix, Mellow
    Mix, RockIt!, The Globe, Beyond, Serenity, KFAT and Radio 2050 -- **each at
    every quality it offers**, from 32 kbps AAC+ for a phone tether up to
    **lossless FLAC**, which nothing else in the tree offers. Every one of those
    addresses was played before it was written down. Enter on the first row of a
    channel gets you 320 kbps AAC; the cheap ones and the lossless one are one
    arrow key away.
- **Live listener counts, where a directory actually measures them.** A new
  fact on a station, kept deliberately separate from community votes: votes are
  historical popularity, this is how many people are hearing it *right now*. It
  reads in the details panel as "Live listeners: 8,281", and it is what the new
  SHOUTcast branches sort by. A station that reports nothing says nothing --
  "0 listeners" would be a claim about the station rather than about what the
  directory said.
- **An empty branch now knows whether this has been happening all afternoon.**
  "Could not be reached" three times in identical words reads as three
  unrelated hiccups. A source that has failed more than once in a row now says
  so -- "It has failed 3 times in a row -- the directory itself may be down. You
  can hide it in Browse Sources." -- so you can tell a blip from an outage.
  Nothing is ever switched off for you: a source that vanished from the tree
  would be a worse failure than the one it was hiding, and a directory that
  recovers must not stay dead until you find the checkbox. The record is kept
  for this session only, so restarting gives every source a clean slate.
- **Four more playlist shapes are understood** when one is handed to Quill
  Radio: ASF redirectors (`[Reference]` / `Ref1=`, still how some older US
  public-radio "listen live" links arrive, `mmsh://` and all), saved URL
  shortcuts from Windows and from Linux desktops, Winamp `.b4s` playlists, and
  Windows Media `.wpl`. Also new: when a link's three claims about itself
  disagree -- what the server says it is, what the address ends in, and what the
  file actually contains -- that disagreement can now be reported instead of
  quietly resolved, which is the one diagnosis a listener cannot make for
  themselves.
- **Alt+S now opens the Station menu in every window, not only the main one.**
  Quill Radio's windows are peers and each carried a menu bar of exactly two
  menus -- its own and &Window -- so the letter that works everywhere in the
  main window opened nothing anywhere else. Every radio surface (Browse
  Stations, Find Stations, the Player, Favorites Manager, Recordings,
  Downloads, Schedule, Song History, Now Playing) now carries a **&Station**
  menu with the commands that make sense from anywhere -- Browse Stations,
  Search Stations, Manage Favorites, Recordings, Preferences -- each showing
  the key you actually have bound, and each calling the exact same code the
  main window's item calls. A window never lists itself (Browse Stations does
  not offer Browse Stations) and never shadows its own keys (its Ctrl+F stays
  with its Find box). A source-level test keeps any future window from
  shipping without it.
- **Search got its fourth speed pass: remembered answers, and a warm start.**
  Searching the same thing twice now renders the finished answer *instantly*
  from this session's memory while a refresh runs behind it -- checking whether
  a station came back up no longer costs the full fan-out. And the three
  directories whose whole catalog is cached locally (Live365, Radio Paradise,
  SHOUTcast's genre index) are now **pre-fetched in the background, once, when
  Browse Stations opens** -- so the first search of the day answers from a warm
  cache instead of paying for a 900 KB sitemap mid-search. A source switched
  off is never warmed, Safe Mode never even spawns the task, and the network
  audit entries name the warm-up explicitly.
- **The Find box now means what you mean.** Standing on **Search All
  Sources...** (or inside the results it produced) and typing into the Find box
  -- reached with **Ctrl+F** or one Shift+Tab -- then pressing Enter runs the
  cross-source search for what you typed, instead of answering "type something
  to find in this folder" about a row that is not a folder. (The first fix
  missed the row itself: Search All Sources is an *action*, not a folder, so
  the folder-finding walk stepped straight past it and complained about the one
  row that needs no folder at all. The selected row is now read first.) Everywhere else the
  Find box is unchanged: it still filters the branch you are standing in.
- **Every menu on the bar is now on the Keyboard Shortcuts Sheet**
  (**Ctrl+Alt+Shift+K**), at the top, with the Alt key that opens it -- read off
  the bar in front of you, so it is right in every window and cannot drift.
  Quill Radio's windows are peers and each carries its own single menu, which is
  why this matters: the letter that opens a window's own menu depends on the
  window -- **Browse** in Browse Stations is Alt+B, **Player** in the Player is
  Alt+P -- while Alt+S opens the Station menu that every window carries.
- **Search Results can be closed.** The branch a cross-source search leaves at
  the top of the tree now goes away on **Delete**, or from **Close Search
  Results** on its context menu. It is the one row where Delete does not ask
  first, deliberately: the branch owns nothing, the query is still in the Find
  box, and running the search again rebuilds it.
- **The three new directories are searchable everywhere, not just browsable.**
  They are sources in **Find Stations** (each with its own on/off switch, so a
  source you turn off is never contacted) *and* in the tree's **Search All
  Sources**, with their own fast route rather than a crawl.

- **Two more ways to re-read the schedule**, because the only one was a button
  eleventh in the tab order, inside a window you had to already be in.
  **Shift+F10** on the list now offers **Refresh the Schedule** -- and offers it
  *even with nothing selected*, since an empty list is exactly when you want to
  re-read it and exactly when there is no row to right-click. And
  **Community > Refresh the Schedule** (**F5**) works from anywhere in Quill
  Radio: with the window open it reloads the window, with it shut it fetches
  quietly and speaks the result, and in Safe Mode it says that it will not
  reach out rather than doing nothing silently.


- **Help > Tutorials... (Ctrl+Alt+F1): more than thirty guided tutorials.** Six
  tracks, from "you have never opened this app" to "you have relied on it for a
  month", covering every feature Quill Radio has. They are not a second copy of
  the user guide:
  - **A step names a command, not a key**, so the key you read is the key you
    actually have -- rebind something and the tutorial says your binding. Same
    reason the Keyboard Shortcuts Sheet is built by walking the live menu bar.
  - **Try it runs the step**, exactly as its key would, so a lesson can open
    Browse Stations for you and then talk you through what you are standing in.
  - **Follow me notices when you have done it.** The lesson watches the app once
    a second, and watches *state* rather than keystrokes -- the key, the menu,
    the status bar and the palette all count. When it sees the change it says
    what it saw ("Done: something is playing now.") and reads the next step.
    Nothing is graded, nothing is blocked, and every step still has Next.
  - **It is a peer window**, so you can leave it open, Ctrl+Tab into the app, do
    the step there, and hear the lesson move on behind you.
  - **Your place is kept** per lesson, and finishing one is remembered
    separately from where you are in it. Forget my progress clears the lot and
    changes nothing else.
  - **Typing "here" in the filter** narrows the contents to the tutorials about
    the window you came from; the window says how many those are as it opens.
  - **Read it all** shows a whole tutorial as one page for reading rather than
    doing, and the whole set ships as `docs/tutorials.md`, generated from the
    same lessons the window teaches from so the two cannot drift.
  - The plain-language summary of all of this is in `docs/release-notes-3.0.md`.


- **A feed offering several transcripts now gets read properly.** Some podcasts
  publish the same episode's transcript as JSON, WebVTT, SRT *and* HTML. Quill
  Radio took whichever the publisher happened to list first -- and only the
  structured formats carry the timings the transcript reader follows along
  with, so a show that listed HTML first silently lost them on every episode.
  The choice is now made by what a format can do rather than by feed order.
- **Skip Silence never moves your place, and that is now written down.**
  Compressing the silences changes what you hear, not where you are: a saved
  position stays in the original recording's timeline, so resuming an episode
  you part-listened to with it on lands exactly where you left. (It is the same
  filter QUILL Cast calls Smart Speed -- one behaviour, and the two apps are
  now tested to agree about it.)
- **A reminder on anything, not just a programme.** Every station, recording
  and saved row now offers **Set a Reminder...** on its context menu, and the
  same row offers **Remove Reminder** once it has one -- a menu that cannot tell
  you what you already did is a menu you have to remember for, which is the job
  a reminder exists to take off you. A row has no start time of its own, so the
  question changes from "how long before?" to "when?", which is the same
  control reading differently rather than a second dialog to learn.
- **Reminders carry a note and a priority.** The note is free text -- a number
  to call in on, a reason, a message to yourself -- and is spoken with the
  reminder. **High priority** is the one thing that comes through quiet hours on
  its own, without your having to turn on "let reminders through" for
  everything. It changes nothing else: a high-priority reminder is not louder,
  sooner or repeated.
- **Reminders have their own sound.** Three rising bell tones, unlike anything
  else in the app, played just before the words -- so a listener who recognises
  it has already turned their attention by the time the sentence starts. It has
  its own switch in Preferences, separate from the general per-event sound list,
  because somebody who has turned most earcons off has probably not meant to
  silence the one thing they asked to be interrupted by.
- **A reminder now arrives as a desktop notice too, with a Go There button.**
  Spoken *and* shown: the speech is the reminder, and the notice is what is
  still there thirty seconds later for somebody who was mid-sentence with a
  screen reader when it came. Its button opens whatever the reminder was about,
  where before the only route was to open Upcoming and find the row.
- **Preferences: a default lead time, and the reminder sound.** Every reminder
  still asks how much warning you want; this decides what that control opens
  on, so the usual answer is one keystroke shorter.
- **Preferences groups.** Both apps' Preferences had grown into one flat run of
  twenty-odd controls, which reads as twenty unrelated facts -- especially to
  somebody arrowing through with a screen reader, who has no visual proximity to
  infer from. Related settings now sit in named, announced groups.


### Changed

- **Find Stations asks several narrower questions instead of one wide one.**
  Two ACB members between them named five stations; three of the five could not
  be found by any spelling. A query is now taken apart -- brand, frequency,
  callsign, place -- and each directory is asked for the spellings it might
  actually hold. `14.90 AM` finds 1490 and `1009` finds 100.9; `105-9` and
  `105,7` are understood; `Sunny105.7` and `1490AM` come apart; a leading
  "play" or "listen to" is ignored; and a trailing **FM** no longer loses the
  station (`rock 105 fm` and `rock 105` now find the same one). Naming the
  **state** does real work: Radio Browser knows Sunny 105.7 only as "WCSN 105.7
  FM Orange Beach", so no spelling of "Sunny" could reach it -- but `105.7`
  narrowed to Alabama has exactly one answer, and it now arrives first, even
  with the city misspelled. What you typed is always asked first, so nothing
  that worked before stops working.
- **Results are ordered by what you most likely want.** Each directory ranked
  its own rows against the query *it* was sent, and a search now sends several,
  so the merged list is ranked against what you actually typed: name *and*
  frequency above frequency alone, a station in the place you named above one
  that merely shares a word, and -- between two equally good matches -- the one
  whose stream is known to play, then the one more people listen to.


- **Product Requirements... moved from Ctrl+Alt+F1 to Alt+Shift+F1**, to make
  room for Tutorials. The F1 family is ordered by how often somebody reaches for
  a door, and a new listener reaches for a tutorial far more often than anybody
  reaches for the PRD. (Ctrl+Alt+Shift+F1 was not available: it is a QuillVille
  launcher key.)

Major: Browse Stations becomes a browsable directory rather than a list of
sources, the whole station directory now ships inside the app and answers
locally (the Station Catalog), podcasts arrive keylessly, transcripts gain
timings, Quill Radio gains a first run and learns to say when a media tool has
gone missing, and several long-standing silent faults are fixed. See
`docs/release-notes-3.0.md`.


- **Buffering is now a state, not just a word.** A stalled stream said
  "Buffering..." while the status bar and the tray tooltip both went on saying
  "playing" through the silence. The status line now reads "Radio: buffering
  WQXR..." for as long as the stall lasts, and returns to playing when the audio
  does -- without a second earcon each time, so a stuttering stream does not
  chime ten times.
- **A reconnect says it is reconnecting, not connecting.** "Connecting" is what
  a station you just chose does. A stream that dropped on its own now reads and
  speaks as "Reconnecting to KFI AM 640. Attempt 2 of 3." -- a different word for
  a different event, and one you did not cause.
- **Continue Listening moved to Ctrl+Alt+Shift+L.** It had Ctrl+Shift+Alt+C,
  which looks like a different key from Choose Columns' Ctrl+Alt+Shift+C and is
  not one -- the order the modifiers are written in makes no difference, so two
  menu items claimed one chord and one of them silently never fired. Choose
  Columns keeps the C, because QUILL Cast uses it for the same command and a
  family key that changes per app is worse than an unfamiliar one.
- **Speed and chapters moved off Ctrl+Alt+arrow.** That block is JAWS's and
  NVDA's table navigation, so those verbs worked everywhere except while
  somebody was reading a table. Play Faster / Slower / Normal Speed are now
  **Ctrl+Shift+Up / Ctrl+Shift+Down / Ctrl+Shift+0**, Next / Previous Chapter
  are **Ctrl+Shift+period / Ctrl+Shift+comma**, and Where Am I is
  **Ctrl+Shift+W**. A build check fails if a transport verb lands back on
  that block.
- **One volume: one distance, one sentence.** Volume moved 10 through the
  menus and 5 through the shared keyboard, and reported itself three
  different ways -- "Radio volume 45", "Volume 45" (no unit at all, in the
  Recordings list) and "Volume 45 percent." It is now the player's own step
  everywhere, and one sentence: "Volume 60 percent.", "Volume off.",
  "Muted."
- **Every announcement ends as a sentence.** Seventy-one of them did not,
  which costs the sentence-final prosody a screen reader applies on a full
  stop -- so "Playing WNYC" ran into the next announcement as one run-on.
  A build check now reads every Radio module so it cannot drift back.

- **Subscriptions counts itself, and its shows say what is waiting.** The
  node under Podcasts read "Subscriptions (shows you follow, shared with
  Quill Cast)" — a sentence glued to the name, paid on every visit. It now
  reads **"Subscriptions (3)"**: the badge is your follow count. Each show
  beneath it wears **"(2 unheard)"**, read from the shared library's own
  episode state — the same count Quill Cast shows.
- **An emptied search field empties its results.** In the station browser —
  and on every search surface across the family: the book library, weather
  locations, Spotify, the GitHub browser — deleting your query used to leave
  the old results sitting there looking current. Clearing the fields now
  clears the list at once, exactly as a blank search would; the station
  browser waits until the name, tag *and* country are all empty, because a
  country facet alone is still a live query.
- **The Weather menu is gone.** Weather stands alone in the **Quill Weather**
  app (one keystroke away on the QuillVille menu); Quill Radio no longer
  carries the forecast menu or resumes background alert monitoring at launch.
  The radio part stays: the **Weather / NOAA** transmitter branch of Browse
  Stations is untouched.
- **Folder context menus tell the truth.** An expanded folder's first item
  now reads **Close** rather than a second, do-nothing "Open"; and "Add All
  … to Favorites" appears only when episodes are actually loaded under the
  row, instead of offering to add nothing.
- **Browse sources moved behind one contract**
  (`quill/core/radio/browse_sources.py`). The Browse window no longer knows the
  shape of any source; it renders folders and leaves. Adding a source is one
  registry entry and one handler, not a node kind plus edits in six places.
  `browse_tree_dialog.py` is 199 lines smaller while the tree it serves grew
  from thirteen root branches to thirty, and its GATE-11 budget was
  **ratcheted down** to match.
- **An empty branch distinguishes "nothing here" from "could not be reached"**,
  and Safe Mode says so per branch rather than showing an empty folder.
- **A folder announces its child count before it is opened** where the source
  supplies one cheaply.
- **Xiph genres are offered in the directory's own use order** (most-used first),
  filtered to plausible genres, and bounded to the top 120 rather than ~3,400
  free-text strings.
- **`browse_tree_helpers` moved from `quill/ui/radio/` to `quill/core/radio/`**
  as `browse_helpers`, since the (core) browse registry needs it and core must
  not import from the UI layer.
- **The NOAA Weather Radio user agent is derived from the package version**
  instead of a hard-coded `2.1.1` that had been stale for two releases.
- **The status strip's Recording cell counts time, not rows.** It counts down
  to a length you chose and up when you did not; the job snapshot records which
  of the two it was, so a reconnect inherits that answer rather than
  re-deriving it from the minutes it is handed.
- **The Recordings window's status line leads with what happens next** -- what
  is recording and how long is left, then the next scheduled recording and when
  it starts, then the shelf and the folder. Schedules that exist but cannot
  fire say so rather than reading as cover.
- **What's Playing names where a track title came from** -- the ICY block
  carried with the audio, the player's own metadata, or the station's status
  page -- and shows the original text where what is displayed is a reading of
  what arrived.
- **Rows the listing directory could not play carry "may not be playable"**,
  from Radio Browser's own published verdict; rows that resolve at play time
  (TuneIn, YouTube) say that instead. Nothing here scores or estimates.


### Fixed

- **The Station details and Now Playing boxes are wide enough to read.** Both
  sat in windows sized by their buttons, so in a small window they wrapped a
  single word onto a line of its own. Both now ask for a readable width
  measured in characters rather than pixels -- so it grows with the system font
  instead of shrinking against it -- and the window that holds them cannot be
  narrower than they are.
- **A podcast episode is no longer mistaken for a station.** TuneIn answers a
  search with episodes and programmes as well as stations, and Quill Radio
  treated anything marked "audio" as a station -- so a search for **WDAN**
  returned two episodes of a talk show that mentions a man called Dan above the
  Danville station itself. Only a real station id counts now.
- **Alt+S finally opens the Station menu -- the real cause, found and fenced.**
  It was never the menu: a control label beside the tree ("&Stations ...")
  claimed the same letter, and on Windows a control mnemonic silently beats a
  menu mnemonic, so Alt+S moved focus to the tree instead. Seventeen labels
  across the browse tree, Find Stations, Recordings, Schedule, Song History,
  Downloads and the Favorites Manager were quietly disarming the very menus
  their windows carry (Recordings' own list label ate its &Recordings menu).
  Every one has moved to a free letter -- the browse tree is now **Alt+T**, a
  fair trade: Alt+T jumps to the tree, Alt+S opens Station -- and a new gate
  keeps any label from ever claiming a letter its window's menu bar owns.
- **Every menu item in every QuillVille app now shows its keyboard route.**
  The rule Quill Radio has enforced since 3.0 turned out to be radio-only in
  practice: a family-wide sweep found **116 menu-bar items with no accelerator
  at all** -- 46 in QUILL Cast, 30 in Audio Studio, 18 in Media Player, ten
  each in Inkwell and Weather, six in Converter. All 116 now carry a unique
  key, and a family-wide gate (source-level, popup and tray menus exempt where
  accelerators do nothing) holds the line for every future app.

- **The ACB Media schedule would not re-read itself, and could not tell you it
  had.** Three faults with one symptom. The stored copy stayed fresh for an
  hour and the window honoured that on open -- and the store outlives the
  process, so somebody who saw ACB move a programme, closed Quill Radio and
  opened it again got the same old listings back. Opening the window now goes
  and asks ACB, every time; it is still off the main thread, so nothing waits,
  and with no connection it still opens from the stored copy and says how old
  that is. **What Is On Now** still prefers the stored copy, because a key that
  spends four seconds on a feed before speaking is a key nobody presses twice.
- **A Refresh that worked looked exactly like one that did nothing.** The line
  above the list only mentioned age when the listings came from the store, so a
  *successful* fetch rewrote the sentence to a sentence identical to the one
  already there -- same words, same length, the same thing spoken back. It now
  always ends "Pulled from ACB just now, at 9:47 AM", clock time included, so a
  second press is answerable. When a refresh fails, the line says what the rows
  below are still a copy of instead of only "could not be read".
- **A refresh you asked for now says so to whatever is between you and ACB.**
  Bypassing this computer's store never stopped a CDN or a company proxy
  answering from an hour-old copy of its own. A listener-asked fetch sends
  `Cache-Control: no-cache` and `Pragma: no-cache`; an unattended read does not,
  where a cached hop is a saving rather than a lie.


- **Two menus on the same bar claimed the same Alt key, so one never opened.**
  In Quill Radio, **Quillins** and **QuillVille** both asked for Alt+Q; in QUILL
  Audio Studio, **Voices** and **View** both asked for Alt+V. Quillins is now
  **Alt+N** and Voices is **Alt+I**. A new gate checks every menu bar in the
  family for both faults -- a title with no Alt key at all, and two titles
  claiming one -- so this cannot come back. It is the same rule the menu *items*
  have been held to since 3.0, finally applied to the menus themselves.
- **Search All Sources was still slow after the first pass, and this is why.**
  TuneIn and iHeart each need a network round trip *per result* to turn a
  directory entry into a playable address, and both did them one after another
  -- ten trips end to end for a TuneIn search. They now go out at the same time,
  so the wait is the slowest one rather than the sum of ten. The SHOUTcast
  search inside the tree resolves nothing at all now (its rows resolve when you
  play them), which makes it a single request. With the slow shapes gone the
  overall ceiling came down from twelve seconds to eight.
- **Most SHOUTcast stations would not play.** A SHOUTcast station's published
  address is a *playlist* -- a one-line `.pls` holding the real stream address --
  and a player is given a stream, not a playlist of one. Reported on a station
  with 293 listeners that was plainly on the air. Stations from that directory
  are now resolved the moment you press Enter, which is one request on the
  station you actually chose rather than five hundred for a genre page you are
  only reading; search results, which are handed straight to the player and
  cannot be resolved later, are resolved as they are found. A station that will
  not resolve is left out rather than offered and then failing.
- **A source you switched on did not appear until you restarted.** Choose
  Browse Sources wrote your choice, saved it, and left the open Browse Stations
  window showing the list it had been built with -- two surfaces, one setting,
  and no way for the second to hear about the first. The tree now rebuilds the
  moment the chooser closes, and says so: "Browse Stations has been updated."
- **A source added in a new version never reached anybody who had ever opened
  the chooser.** A stored "these are my sources" list can only name sources
  that existed when it was saved, and anything it does not name is dropped -- so
  the three new directories were switched on in the settings list and still
  absent from the tree. The browse list already had the machinery to hand
  newcomers to an existing profile once and remember that it had; it now names
  the new branches, and **the search list, which had the identical hole, has the
  same machinery for the first time**. Either way: a source you switched *off*
  stays off, and turning everything off stays a choice that is respected.
- **Lists sorted 1, 10, 2 instead of 1, 2, 10.** "ACB Media 1, ACB Media 10,
  then 2 through 9" -- what sorting text does, and wrong for every list of names
  a person wrote. Numbers inside a name are now compared as numbers, in the
  browse tree, the A-Z groups, the Live365 directory and the favorites list.
  **No name was changed to make this work**: renaming the stations "ACB Media
  01" would have been wrong in the details panel, wrong read aloud, wrong in an
  export and wrong when you searched for the name you actually know.
- **Search All Sources was very slow, and silent while it ran.** Two causes,
  both fixed. It asked sixteen directories through six workers, so a search took
  three waves of the slowest service back to back; every source is now asked at
  the same moment. And it had no deadline, so one service having a bad afternoon
  set the pace for the whole search; there is now a twelve-second ceiling, after
  which the stragglers are **named** ("Internet Archive did not answer within 12
  seconds") rather than quietly left out. While it runs it now says so, after
  four seconds and then periodically -- a cross-source search is as slow as the
  slowest service in it, and nothing on screen changes while it happens.


- **The ACB Media schedule showed every programme at the wrong time.** Every
  event in ACB's feed is written in US Central time and says so; Quill Radio
  read those times as UTC and then converted them to your clock, so the whole
  schedule sat five hours early on any machine not running on UTC. Nobody
  reported it, because a schedule that is consistently wrong still looks like
  a schedule. Times are now read in the zone they were written in, so ACB
  Presents the Daily Schedule is a 9 am Central programme wherever you are.
  Found by reading the live feed on 2026-08-24 rather than by a test, which is
  the point: it is the first day that feed contained anything unusual enough
  to send somebody looking.
- **A repeating programme whose repeat rule had already expired vanished
  entirely.** ACB published their first genuine recurring entry on 2026-08-24,
  and its rule ends nineteen minutes *before* the event it is attached to --
  so a strict reading produces no occurrences at all and the programme
  disappears from the schedule. A published programme that quietly does not
  appear is the worst thing this window can do, so the first occurrence is now
  always shown, which is what every other calendar does with the same entry.
  Cancelled dates still cancel it, and a series that genuinely ended months ago
  still stays gone.
- **The Command Palette key did nothing, in every window of both apps.**
  Ctrl+Shift+P is installed on every window as part of the shared transport
  keyboard, and it resolved to nothing anywhere: the palette belongs to the
  app frame rather than to the player, and the key was only ever looking at
  the player. It was silent about it too, which is why it went unreported --
  a key that does nothing is indistinguishable from a key nobody bound. The
  key now finds the window's palette, and a test walks every verb in the
  shared table asking whether *both* apps can actually perform it, which is
  how this one was found.
- **A repeating programme would have appeared once instead of every week.**
  ACB's schedule currently writes out every occurrence separately, so this was
  invisible -- but the moment their calendar defines a series *as* a series,
  a weekly show would have shown up on one day and vanished from the other
  seven. That reads as a thin schedule rather than as a bug, so nobody would
  have reported it. Repeat rules are now expanded: daily, weekly (including
  several days a week), fortnightly, monthly and yearly, with cancelled dates
  honoured and each occurrence keeping its own identity, so a reminder set on
  next Tuesday stays on next Tuesday.
- **The ACB Media schedule, in Quill Radio.** Community > ACB Media Schedule
  (Ctrl+Shift+N) opens a week -- Sunday to Saturday, a heading before each day,
  every day shown including the empty ones, because a week that quietly omits
  Wednesday reads as a week with no Wednesday. Search narrows it in place and a
  channel box narrows it to one of the ten. Previous Week, Next Week and Today
  move around it, and Export writes what you are looking at -- filtered and all
  -- to a Markdown file.
- **Six things you can do to a programme, three ways each.** Play, Schedule a
  Recording, Set a Reminder, Add to the Play Queue, Copy Details and Show
  Notes, reachable from the context menu (Shift+F10 or the Applications key),
  from tabbable buttons in the same order, and by Enter for the obvious one. A
  verb that cannot run is dimmed and says why -- a programme on no named channel
  has nothing to play, and one that finished on Tuesday cannot be recorded.
- **Play means the channel, and says so.** Live radio has one thing on it at a
  time, so playing a Thursday programme on Tuesday is not something the medium
  can do. Quill Radio tunes in to the channel and tells you whether the
  programme is on now or when it starts, rather than letting you believe you
  started a show. Add to Queue says the same thing for the same reason.
- **Schedule a Recording knows everything already.** The calendar has the
  channel, the date, the start time and the length -- every field that window
  would have asked for -- so it confirms those four facts and schedules it. A
  form you only have to press OK on is still a form.
- **What Is On Now** (Ctrl+Alt+H): one key, one sentence, across all ten
  channels, without opening anything. It answers from the stored schedule, so
  it answers immediately.
- **Reminders, and Upcoming.** Set a reminder on any programme -- when it
  starts, or 5 minutes to a day before -- and Quill Radio says so when the time
  comes, including for one that came due while the app was closed. Quiet hours
  can hold a reminder back, and holding it back does not end it: it stays due
  and reappears when the quiet window does. **Upcoming** (Ctrl+Alt+Shift+F)
  is everything planned, reminders and scheduled recordings together, soonest
  first, with the kind on every row -- because Dismiss on a reminder and
  Dismiss on a recording would mean two very different mornings.
- **The schedule works offline.** It is kept on this computer and refreshed
  when you open the window (if it has aged past an hour) or when you press
  Refresh -- never on a background timer. With no connection it opens from what
  it has and says how old that is, rather than presenting three-day-old
  listings as current. A schedule that will not load is an empty week with a
  sentence, and the reason is written into Recent Problems.
- **A programme ACB lists twice appears once.** Their feed genuinely publishes
  some entries in duplicate -- the same title, start, end and channel, under two
  different internal ids -- so a listing that trusted those ids showed twenty of
  August's sixty-nine entries twice over. Quill Radio treats a programme as the
  same programme when it is on at the same time, on the same channel, under the
  same name.
- **Bookmarks, on anything Quill Radio plays.** Radio had no way to keep a
  moment at all. **Bookmark This Moment** (Playback menu) marks where you are
  in one keystroke -- a station, a recording, a saved YouTube row or a
  subscribed episode -- and **Bookmarks...** (Help menu) is the list: Enter
  goes there, and Share, Edit Note, Delete and Export are beside it. No note is
  required. "I was here" is the commonest kind of bookmark, and demanding a
  sentence for it was demanding a sentence; the note can be added later, from
  the list, if there turns out to be something to say.
- **A live station's bookmark is honest about what it is.** Live radio has no
  timeline anybody shares -- ten minutes in meant ten minutes into *your*
  listening, and tomorrow it means something else. So a station bookmark
  records the station and the elapsed time it was made at, and Go There tunes
  in now rather than pretending to seek to a moment that no longer exists. A
  recording, a video and an episode all do seek, because they have a timeline
  to seek in.
- **The same list in both apps.** A bookmark dropped in Quill Radio is in QUILL
  Cast's Bookmarks window, and the other way round. There is no sync and no
  account: both apps spell the same episode the same way and read one file in
  your shared data folder, the way your place in an episode already travels. A
  row this app cannot open -- a Cast bookmark on a station, say -- still
  appears, with Go There dimmed and a reason, because hiding it would leave you
  wondering where your bookmark went.
- **Every recording and download setting now says what it does *not* do.** A
  description that answers "what does this do?" and stops leaves the harder
  question open, and the harder question is the one people get wrong. So: the
  recording format and bitrate apply from the next recording on and re-encode
  nothing already made; the destination folder and the filename pattern move
  and rename nothing already saved; the length cap and the reconnect limit
  *stop* a recording but never discard what it captured, which is the
  difference between a safety net and a trapdoor; and recording the sound
  enhancements is the one place where what you hear and what gets written are
  deliberately different. Download Preferences had **no** help text at all on
  its five filing checkboxes -- their labels said what each did, and nothing
  said whether turning one on would rearrange what you had already saved. (It
  does not.)
- **Quill Radio checks your subscribed podcasts on its own, if you ask it to.**
  Until now a show's episode list was only as fresh as the last time you opened
  that show, so "what is new?" could only be answered by walking the
  Subscriptions branch and opening everything. Preferences gains a cadence --
  from every 15 minutes to once a day, plus **Manually only**, which is an
  answer rather than the absence of one -- and a separate "check at launch"
  switch. It is **off by default**: an app that starts reaching the network on a
  schedule nobody chose is an app spending somebody else's data allowance. A
  check reads episode lists and nothing else: no download starts, nothing is
  queued, nothing you are playing changes, and a show you have paused is left
  alone. It says what it found once, at the end, counted and named -- and says
  nothing at all when it found nothing, because a check that reports silence
  four times an hour has stopped being information. A check that fails is
  written into Recent Problems whether or not it was spoken, so a feed that
  broke at 3 a.m. is still there at breakfast.
- **Check All Feeds Now, on the Subscriptions branch and on every podcast
  folder.** Refresh on a show answers "anything new in *this* one?". This is the
  other question. It checks paused shows too -- a pause means "leave this show
  alone", never "you cannot reach this show", which is the whole reason a pause
  is safe to offer -- and it never defers to the automatic schedule, because a
  key you pressed is not a timer firing.
- **Quill Radio and QUILL Cast stop asking the same publisher twice.** Each app
  keeps its own cadence, deliberately: one shared switch would mean turning the
  check on in Cast turned it on here too, with no way to say "let the other one
  do it". They share the record of *when* instead, so whichever app checks
  first, the other finds the work already done and stays quiet. Nobody
  configures this and nobody has to know it happens.
- **A welcome, the first time you open Quill Radio.** Three screens -- welcome,
  find something to listen to, keep the ones you like -- and then never again.
  It tells you the one key that carries most of the app, the three ways into the
  station directory, and how favorites work, and it offers to open Browse
  Stations from inside the flow. **Skip** leaves in one keystroke, and skipping
  counts as done. It does not run at all for anybody who already has favorites,
  however they got there: an imported station list, a restored backup, or an
  upgrade from a version before this existed. Every keystroke it teaches is the
  one you actually have bound, so a key you changed in the Keyboard Manager is
  the key it names.
- **Tips: one sentence, once each.** Six things worth knowing that no button
  label can say -- that live radio can be rewound, though not paused, that Radio
  remembers a volume per station, that a recording can be scheduled for a
  programme that has not started and will wake the computer to catch it. Each
  appears once, ever, never takes the keyboard, and the whole feature has one
  switch on the welcome screen.
- **Quill Radio says when it is missing a media tool.** An installation that has
  lost `libmpv-2.dll` or FFmpeg now says so once, in one plain sentence naming
  what is gone, what it costs, and what to do about it. A healthy installation
  says nothing at all.
- **Go to Player (Ctrl+Shift+G): the player, summoned where you are.** A
  compact panel opens over whatever window you are in, holding the whole
  transport as buttons plus a readout of what is playing, where you are in
  it, the speed and the volume. Escape closes it and returns focus to the
  exact control you came from. It is modal to the window that summoned it,
  so it never joins the Alt+Tab rotation; pressing Ctrl+Shift+G while it is
  open says "You are already in the player." rather than stacking a second
  one. The keys work inside it, and every one of them re-reads the readout.
- **The transport keyboard reaches every window.** Browse Stations, Find
  Stations, Manage Favorites, the Recordings list, Song History, the chapter
  list, Now Playing, the download queue, Find Streams from a Website and the
  player panel all answer to Play/Stop, volume, mute, skip, speed, chapters,
  Where Am I, Go to Player and the Command Palette. Previously only the
  browse tree did, and only the main window had the menu accelerators.
- **The Command Palette opens from every window (Ctrl+Shift+P), and the whole
  transport is in it.** It could change a setting and could not pause what
  was playing; both halves are fixed, with no verb listed twice.

- **Subscriptions grew folders, and they are Quill Cast's folders.** The
  Subscriptions branch now shows the shared library's folder tree -- a
  folder made in Cast (or arriving inside an imported OPML file) is a
  folder here, with an unheard badge counting its whole subtree. On the
  rows themselves: **New Folder...** on Subscriptions, **New Folder
  Inside... / Rename Folder... / Delete Folder...** on a folder (delete
  promotes its contents -- it can never unsubscribe anything), and **Move
  to Folder...** on a show, using the same picker Cast's manager opens.
  Every change is written to the one shared store, so the two apps can
  never disagree.
- **Import Podcasts from OPML, on the Podcasts branch itself.** Right-click
  the Podcasts branch, pick a file, and every feed in it becomes a
  subscription -- folders in the file become library folders, duplicates
  (including the http/https twins old exports are full of) are counted
  rather than doubled, and the whole import runs off the UI thread. A
  1,307-entry Downcast export was the acceptance test.
- **The unheard badges are finally real from Radio's side.** Browsing a
  subscribed show's episodes now folds that fetch into the shared library
  (new episodes only; your played state is never touched), so
  "(3 unheard)" appears on shows and folders without ever opening Cast --
  which is where those counts used to come from, and why a Radio-followed
  show never showed one.
- **Mark All as Played, on the show's own row.** The same verb and the
  same shared state as Cast's Episode menu, always on a subscribed show's
  context menu and dimmed when nothing is unheard -- in both apps.
- **An episode continues where Quill Cast left it.** Twenty minutes into
  an episode over there, Enter on the same row here, and the familiar
  "Resuming at..." announcement carries Cast's position. The furthest
  point always wins between the two apps, and the read is one-way on
  purpose -- Radio's own positions still travel to Cast through the
  existing handoff, so neither app can ever clobber the other's library.
- **Private feeds work here too.** A show with saved feed credentials in
  Cast now lists its episodes in Radio -- the fetch attaches the same
  same-host credentials Cast uses, where before it went out bare and a
  private feed read as broken.
- **The show's speed follows the show.** A show set to 1.5x in Cast plays
  at 1.5x here, with no new settings surface -- and Play Faster/Slower
  always wins over it, exactly like the player's own speed re-apply.
- **Radio remembers the speed you choose, per show.** Press Play Faster
  while a podcast episode plays and the announcement adds *"Remembered
  for this show."* -- that show's episodes start at your speed from then
  on, outranking the Cast setting without ever writing to it. Normal
  Speed forgets the memory out loud (*"This show will play at normal
  speed."*); ordinary stations and videos speak exactly as before. A
  saved speed auto-applies to downloaded episodes always, and to streamed
  ones on the mpv engine; on the Windows Media Player fallback -- which
  handles rate changes unreliably on network streams -- it stays saved
  rather than stuttering, and Play Faster is still one keypress away.
- **Podcast chapters on the player.** An episode whose feed publishes
  Podcasting 2.0 chapters gets them on the same chapter commands videos
  and audiobooks already have -- fetched in the background, publisher's
  own titles, no new UI.
- **Search All Sources, from the top of the tree.** The first row of
  Browse Stations now opens one search across every provider's own
  engine -- podcasts by podcast search, iHeart by iHeart, TuneIn by
  TuneIn, YouTube by YouTube -- results interleaved and labelled. And
  each searchable source's own row offers **Search This Source...**,
  opening the same window pre-narrowed: standing on Podcasts searches
  podcasts. Sources with no search engine honestly offer nothing.
- **Download finally lives on every episode row.** A rights-allowlist
  knew podcast episodes by one name while the browse tree used two
  others, so Download... appeared on search results and silently
  vanished from browsed and subscribed episodes -- and when it did work,
  a single episode filed bare under Recordings. Both fixed: every
  episode row offers Download..., and the file lands under
  `Podcasts\<Show>\` like Download All's do.
- **Download All Episodes and Remove All Downloads, on the show.** A
  subscribed show's menu offers the whole list (counted from the shared
  library, no expanding needed) and the way back -- Remove All Downloads
  deletes the files and only the files: subscription, played state, and
  positions untouched. Quill Cast's show menu gains the same Remove All
  Downloads, honoring Keep This Episode.
- **The tree keeps up with you.** Move to Folder now reloads the branch
  and lands the cursor on the show inside its new folder (and Enter in
  the folder picker confirms the move -- it used to do nothing). Rename
  and Delete Folder refresh in place. Mark All as Played clears the
  badges on screen the moment it speaks -- no more "Refresh Podcasts to
  update" homework.
- **Badges that believe your ears.** Finish an episode in Radio and the
  show's unheard count drops immediately -- Radio now counts its own
  finished listening instead of waiting for Quill Cast's next launch to
  learn what you just heard. And a new **Mark Episode as
  Played/Unplayed** on subscribed episode rows edits one episode at a
  time, both apps agreeing.
- **Mark All as Played can stop asking.** The confirmation gains a
  "Don't ask me again" checkbox -- shared with Quill Cast, so one answer
  quiets the question in both apps.
- **The row's own verbs.** Live station rows offer **Record This
  Station...** and **Schedule Recording...** pre-filled with that row's
  station; favorited rows offer **Rename Favorite...** in place.
- **Add a Podcast by URL.** Paste any show's RSS address on the Podcasts
  or Subscriptions branch and it becomes a subscription, episodes listed
  immediately and shared with Quill Cast. Every mistake gets its own
  fix-naming sentence -- a web page instead of a feed, a news feed with
  no audio, a typo, a feed behind a sign-in -- never a bare "invalid".
  And an **empty** Subscriptions branch now offers the three ways in as
  rows that act on Enter (add by URL, import OPML, search for a
  podcast), disappearing the moment you subscribe to anything. Quill
  Cast's library tree gains the same: Add Podcast on its branches and
  the same three fillers when the library is empty.
- **The YouTube branch takes any link, and one command files it.** Saved
  playlists and single videos now live beside followed channels — the branch
  is simply **YouTube** — each shape with its own **Add a...** row, and each
  saved row offering **Remove from YouTube** on the same menu that plays it.
  **Station > Add YouTube Link... (Ctrl+Alt+N)** is the one-command version:
  paste anything and it is filed by what the link is — a video becomes a
  playable row, a playlist a folder of its videos, a channel page a followed
  channel. `@name` follows the channel; `@name/live` saves the broadcast,
  because that is what each of those links names.
- **View Transcript, without playing anything.** A podcast episode whose feed
  publishes a transcript, and any YouTube row, offer **View Transcript...**
  on the context menu — one fetch (for YouTube, the same resolve playing
  would make) straight into the shared transcript reader, an automatic
  caption track announced as automatic in its heading.
- **Hide a branch from the branch itself.** Right-click any top-level browse
  source for **Hide This Source** — the same rule as Choose Browse Sources
  (a hidden branch is not in the tree and is never contacted), one keystroke
  from where the clutter is — with **Reset Sources to Default** on the same
  menu, so the way back lives where the hiding happened.
- **The Data Folder, from Preferences.** Preferences (Ctrl+,) gains a
  **Data Folder...** button: point the family-wide data location at a folder
  Dropbox, OneDrive, Google Drive, or iCloud already keeps in sync, and your
  settings, favorites, subscriptions, and playback positions travel between
  computers — no account, no API; the sync client does the moving. Your
  existing data is moved for you on the next launch (a restart is offered),
  every Quill app applies a queued move at its own next start, the
  machine-heavy caches (like the Station Catalog) deliberately stay per
  computer, and a launch that finds the folder freshly in use on another
  machine says so instead of silently splitting the profile.
- **Subscriptions, findable at last.** Subscribing to a podcast used to file
  it in the shared library and then have nowhere to show it — "It is waiting
  in Quill Cast" was the whole answer. The Podcasts branch now leads with a
  **Subscriptions** folder: one folder per show you follow, each expanding to
  its newest episodes, played and downloaded like anything else in the tree.
  One preference governs how many episodes each show lists (**Ctrl+,**,
  25 newest by default; the full archive and the rich machinery — automatic
  downloads, retention, the queue — stay Quill Cast's job, on purpose).
- **Unsubscribe, from the same slot that subscribed.** A show you already
  follow used to offer "Already Subscribed" — a menu item whose only power
  was to repeat itself. It now reads **Unsubscribe from This Podcast** and
  does exactly that, in the directory rows and the Subscriptions folder alike.
- **Subscribing now hands Quill Cast the show's artwork and site link.** A
  show followed from Radio used to arrive in Cast as a bare title; the same
  lookup that resolves the feed now carries the tile and homepage along.
- **What Radio heard, Cast now learns.** Playing a subscribed show's episode
  in Radio quietly records how far you got (and whether you finished); Quill
  Cast folds those records in at its next launch, so an episode heard over
  lunch in Radio stops presenting as brand new in Cast's Inbox and shows its
  real place in Continue Listening. A handoff file, deliberately -- Radio
  never writes Cast's own stores, so nothing can be clobbered whichever app
  is open.
- **Move Up / Move Down joined the favorites context menu.** The
  **Alt+Shift+Up/Down** reordering chords already worked, but a shortcut only
  a document mentions is a shortcut most listeners never hear about; the menu
  now carries both, and says the keys.
- **The Station Catalog** (`quill/core/radio/catalog/`): the full station
  directory shipped in the app (~7.5 MB seed, hard 10 MB build gate) and
  served locally -- 62k+ stations, SomaFM, and the Project Gutenberg audio
  shelf, browsable offline in under a millisecond with per-folder counts.
  (LibriVox stays live in v1: its 194,501 chapter rows alone measured 60 MB
  against the 10 MB seed budget; seeding it behind a compact section format
  is the named follow-up.) Refresh on startup / every 24 hours (configurable, off-able) /
  Station > Update Station Catalog with a spoken summary. View > Station
  Catalog Status shows the whole cached-versus-live boundary, including why
  the live-only sources are live-only. Rankings stay live-first with an
  "as of <age>"-labeled catalog fallback. Favorites and custom stations are
  structurally outside the catalog (byte-identity tested across rebuilds).
  Design and measurements: `docs/prd.md`, Section 11.

- **Quill Radio no longer resumes the weather-alert watch at launch.** The
  monitor config is shared across the family, so with monitoring enabled in
  Quill Weather, Quill Radio also resumed the same watch and opened by
  speaking a weather summary. The host that offers "Open the Quill Weather
  App" now leaves the watch to it; Radio's Weather menu still works on
  demand.
- **YouTube subscriptions import** (`core/radio/youtube_takeout.py`,
  `ui/radio/youtube_takeout_ui.py`, 11 parser tests): Station > Import YouTube
  Subscriptions... reads Google Takeout's `subscriptions.csv` into the existing
  `ChannelStore`. No OAuth, no API key, no Cloud project, no stored credential,
  no network call -- chosen over the OAuth route because signing a real Google
  account into an app that also runs yt-dlp extraction risks the account, not
  just the feature. Parser is tolerant of a missing/reordered/localized header,
  a BOM, quoted commas, a lost URL column (falls back to the channel id), and
  junk rows. Premium benefits and watch-history sync are documented as
  impossible (YouTube developer policy; `watchHistoryNotAccessible`).
- **Updates offer the edition you installed** (`core/install_edition.py`,
  15 tests; the final release replaced edition matching with "portable, or
  not" -- see Final release changes): `_pick_asset` chose among four published assets by file
  extension, and `_running_portable_build` looked for `unins000.exe` beside
  `sys.executable` -- which on the shared runtime is QuillVilleRuntime.exe in
  %LOCALAPPDATA%, with no uninstaller beside it. Every installed listener was
  therefore read as portable and offered the portable zip (#1100, reported
  again 2026-08-16); those who got past that were handed the first `.exe`
  regardless of edition. Each installer now writes a `quill-edition.txt`
  marker; detection falls back to folder shape for existing installs, and the
  uninstaller is matched by pattern (Inno writes unins001, unins002...).
- **The runtime was being installed where the launcher never looks**
  (`installer/shared-runtime.iss`, `tests/unit/structure/test_shared_runtime_installer.py`):
  `runtime_resolve.c` probes `Runtime\<major>\quillville-runtime.json` --
  versioned, per the side-by-side-by-major design -- while the fragment
  installed to the unversioned `Runtime\`. A fresh install therefore laid the
  runtime somewhere the launcher never looks and the app exited with "could
  not find a Python runtime". `RuntimeDir()` now derives the major from
  `RuntimeVersion`, the thin installers keep probing that same versioned path,
  and a gate pins launcher and installers together so either side moving alone
  fails the build. Found by running the installed copy, not by reading either
  file: each looked reasonable alone.
- **Every menu item carries a unique, working accelerator** (`keymap.APP_KEYMAPS`,
  `app_shell._apply_app_keymap`, `tests/unit/ui/test_menu_accelerators.py`).
  115 items, 49 of which had no key; seven keys were claimed twice (one of each
  pair silently never fired) and two (`Ctrl+Shift+Plus`/`Minus`) were being
  rejected outright by wx. Command-backed items render through `_menu_label`
  so the label follows a rebinding. Browse Stations is Ctrl+B. App keys live
  apart from the editor's (Ctrl+B is Bold in QUILL). Gate built from the real
  menu bar; disabled status readouts are the only exemption.
- **A Close button closes** (`dialog_contract.bind_close_button`): `wx.Frame`
  gets no free `ID_CANCEL` handling, so the window model's conversion left
  Browse Stations, Find Stations, Manage Favorites and Schedule Recording with
  Close buttons that did nothing (Escape worked). Source gate added.
- **Branch-smart Find + predictive prefetch** (`core/radio/branch_find.py`,
  `ui/radio/browse_prefetch.py`): Find routes to the anchored branch's own
  search engine -- iTunes for Podcasts (show folders that expand to episodes;
  the Double Tap report), scoped local FTS for catalog axes (offline
  included), and the native searches of LibriVox (book folders), Internet
  Archive (drillable), Gutenberg, SomaFM, TuneIn (resolved), iHeart, NOAA,
  Audius, Mixcloud, ccMixter. Crawl only where no engine exists; every
  answer states its origin, and an unreachable directory says so. The Find
  box sits above the tree (Shift+Tab; Ctrl+F from anywhere).
  Highlight-ahead and read-ahead prefetch make expands the listener was about
  to make open instantly; cursor-driven only, hidden sources never contacted.
  Find Stations rows that are works (Apple show, LibriVox book) now resolve
  and play their latest episode / first section instead of silently failing.
- **ccMixter plays; Gutenberg topics complete** (`core/radio/stream_headers.py`,
  gutenberg pagination in `browse_libraries.py`): ccMixter's host 403s
  without a ccmixter.org Referer -- mpv and the ffmpeg recorder now send it
  per-host; Gutendex topics/languages page through all records with a "More
  audiobooks" row instead of silently showing the first 32.
- **AudioPub (Community Audio)** (`core/radio/audiopub.py`): Discover shelf
  over its one client JSON endpoint (50 randomized per page + More). Live-only
  by rights (uploaders keep theirs; excluded from the catalog, Status says
  so); further branches await a developer-blessed public API, not scraping.
- **The standalone apps escape the editor's release gate.** The `core.radio`
  gate (public QUILL builds, upstream #1347) also fired inside Quill Radio,
  which would have silently disabled the recording scheduler,
  missed-recording reports, the pre-recording wake task, and every radio
  palette command. Caught before release: the app now grants its own product
  feature at startup (`FeatureManager.grant_product_features`, in-memory
  only, safety locks still apply); the same fix covers Quill Cast's
  episode-check monitor.
- **Xiph hidden by default while its backend is down** -- dir.xiph.org is
  serving empty data on every path to every client (verified against browser
  user agents and Wayback history; it last served ~500 genres on Aug 13-14).
  `default_on=False` in `browse_visibility`; existing profiles that enabled
  it keep it; reversal is one line when the source recovers.

- **Scheduled recordings keep the computer awake, and can wake it**
  (`core/radio/schedule_wake.py`, `platform/windows/recording_wake_task.py`,
  `ui/radio/schedule_wake_ui.py`). A schedule is a thread inside a running app,
  so a sleeping machine is never asked and the recording starts whenever it
  next wakes -- reported from the field as an 11:00 recording announcing itself
  at 11:03. The scheduling window now states the requirement, standby is held
  off for `IMMINENT_MINUTES` (5) before a recording is due, and a per-user Task
  Scheduler entry with `WakeToRun` wakes the machine `WAKE_LEAD_MINUTES` (2)
  beforehand. Two Preferences checkboxes, both default on and deliberately
  separate. Best effort throughout: a blocked `schtasks` costs the wake, not
  the app.

- **Choose Browse Sources... (Station menu)** -- hide any branch of Browse
  Stations. A branch that is off is not in the tree at all and is never
  contacted (the Search Sources rule); rows speak their own state; hiding
  everything leaves one row saying the way back; and "never set" is kept
  distinct from "chosen", so branches added later appear on their own.
- **Download Preferences... (Station menu; also a button in View > Downloads)**
  -- the downloads folder, per-show and per-book folders, author grouping once
  an author has more than one work, keep-downloads-going on close, and an
  ask-me-where mode that asks once per book and cancels the enqueue out loud
  if declined. A live sentence answers "what will happen to the next thing I
  save?".

- **Browse by Country, then State or region** -- a top-level branch over data
  Radio Browser always exposed and Quill Radio only used to fill a dropdown. A
  country with no regional breakdown lists its stations directly.
- **Browse by Language** -- the same data on the axis that is hardest to find
  elsewhere.
- **Trending Now** -- ranked by what is being listened to today, as distinct from
  Popular Stations, which ranks by votes cast once.
- **Recently Added or Changed** -- new and just-repaired stations.
- **Podcasts (Apple)** -- storefront, then Apple's full genre tree, then charts,
  then a show's episodes. No key, no account, no registration at any step. A show
  resolves to its own RSS feed and Apple is not involved after that.
- **Internet Archive** -- the collection tree walked to any depth, with a
  **More...** node that names how many rows it is hiding, `Retry-After` honoured
  on HTTP 429, and rights metadata shown only when the item publishes it.
- **LibriVox** -- Recently Added, By Genre (43), By Author (A-Z over ~7,000).
  No By Title: the API supports no title filter in any form.
- **Project Gutenberg** audiobooks by topic and language.
- **Audius** trending, overall and within 27 genres; gated tracks dropped.
- **Mixcloud** (Mode A, metadata only) -- 28 music and 10 talk categories; rows
  state that they open in the browser before activation.
- **ccMixter** by tag, with each row's licence shown on the row.
- **My Servers** -- add a broadcaster's own Icecast or SHOUTcast address and
  browse its mounts, each carrying what is playing on it right now.
  `browse_actions.py` probes the address before storing it (`my_servers.probe`)
  and reports the mount count; an address that answers with nothing is **not**
  stored. Plain `http` on a high port is accepted here deliberately -- a great
  many small Icecast boxes are exactly that, the address is one the listener
  typed, only a GET is sent, and no credential is ever attached.
- **YouTube Channels** -- follow a channel with no Google account. Adding one
  makes the same shallow request opening the branch would, so a channel that
  cannot be read is caught before it is stored; channels open into Uploads plus
  published playlists, paged with a **More...** node.
- **Action rows in the browse tree now act.** `BrowseNode.is_action` existed and
  `browse_tree_dialog` did not handle it, so "Add a Server..." and "Add a
  Channel..." were rows that did nothing on Enter -- the exact failure the house
  rule in `bounded_playback_ui` exists to prevent. Dispatch lives in
  `ui/radio/browse_actions.py`, one registry entry per action, so the window
  still learns nothing source-specific. Both actions run their network check on
  the task manager, never the UI thread, and refuse out loud in Safe Mode.
- **Explore (Wikidata)** -- By City, By Format and On the Dial (FM band).
  Wikidata supplies the organisation, Radio Browser still supplies every
  stream, and each row is labelled "from Wikidata" because the join between the
  two is ours rather than either source's. A place folder is answered by Radio
  Browser directly, so it opens to what can actually play rather than to the
  handful of call signs Wikidata's capped query happened to return. **By Owner
  and By Network are not offered**, for the same reason at two different depths:
  the axes that survive are the ones Radio Browser can answer itself. See
  Removed.
- **Your place is kept in anything with an end** (`core/radio/resume.py`,
  `ui/radio/resume_playback.py`) -- a LibriVox chapter, an Archive episode, a
  podcast. Keyed on the normalised stream URL, since nothing here is a file. A
  position under the floor is not a position and saving one clears the entry;
  finishing clears it too; every failure degrades to "no saved position" rather
  than reaching the player. Live stations are excluded by
  `RadioStation.is_recording`, because tuning in *is* your position.
- **PLS, XSPF and ASX playlists open**, and favorites export to all four formats
  (M3U, PLS, XSPF, ASX), each round-tripping through its own reader.
- **Federated search over the libraries** (`core/radio/federated_search.py`,
  `ui/radio/library_search.py`). Find Stations now also queries LibriVox,
  Internet Archive, Project Gutenberg and Apple Podcasts, each on its own task,
  appending into the existing results list with its own `source` so the Source
  column and filter work unchanged -- no second surface. `internet_archive.search`
  and a `query` parameter on `gutendex.audiobooks` reuse the endpoints and
  reviewed egress sites the browse tree already had; no new host. Deliberately no
  cross-provider ranking: each source's own order is preserved within its group.
  Sources that cannot answer free text (Audius, Mixcloud, ccMixter) are declared
  `search=None` with a reason and reported by name. One announcement when the
  last source reports, never per arrival.
- **Song Details** (`ui/radio/song_facts.py`) wires `core/radio/musicbrainz.py`,
  which had been written and called by nothing, into the Song History window:
  release, year and length for the selected song. Opt-in (a button, never
  automatic -- a per-row network request would spend somebody's connection on
  curiosity they did not express), on the task manager, self-rate-limited to
  MusicBrainz's one request per second, and degrading to "nothing more is known"
  rather than to an HTTP message.
- **Video** (`core/radio/video_formats.py`, `core/radio/caption_style.py`,
  `ui/radio/video_window.py`, `ui/radio/video_commands.py`,
  `ui/radio/video_output.py`, `ui/radio/mpv_video_mixin.py`,
  `ui/radio/caption_settings_dialog.py`). **Show Video (Ctrl+Shift+V)** attaches
  mpv to a `wx.Panel`'s handle *while playing* -- `wid` plus `vid=auto`, and back
  to `vid=no` on hide -- so showing and hiding the picture never restarts the
  stream and never loses the position. YouTube serves adaptive video and audio
  separately, so `pick_video_stream` chooses a **video-only** format (capped at
  1080p) and the audio rides alongside through mpv's `audio-files`, which is what
  avoids downloading and merging the whole file first; a combined format is
  skipped, and a live HLS stream already carries its own picture. The surface
  carries an accessible name and description, is in the tab order once, and never
  self-focuses; the status line is not a live region. Captions load via `sub-add`
  with `CaptionStyle` -> mpv properties, defaulting to **opaque** white-on-black
  (contrast against arbitrary video cannot be guaranteed otherwise) and scaling to
  300%. `Ctrl+Shift+I` reports size, rate, codec and whether captions and
  described audio exist; snapshots write `screenshot-to-file ... video`, without
  subtitles. Brightness control is the honest answer to a photosensitivity
  requirement no player can satisfy by inspection. `YOUTUBE_CONSENT` rewritten to
  cover video; the consent **flag** deliberately does not reset.
- **Described audio** (`core/radio/audio_tracks.py`,
  `ui/radio/audio_track_dialog.py`, `ui/radio/track_selection.py`). Every
  YouTube resolve reports each audio rendition with a language code and a label;
  `tracks_from_info` reads them, `is_described` decides which is descriptive
  (generously about form -- "English (Audio Description)", "descriptive",
  "eng-desc", "English AD", `en-x-description` -- and strictly about meaning),
  and `describe_track` names each one instead of numbering it.
  **Audio > Audio and Described Audio... (Ctrl+Shift+A)** lists them with the
  described track first, the cursor on it, and the availability stated above the
  list; **Play Described Audio (Ctrl+Alt+D)** switches straight to it. A
  rendition is a separate URL, so selection is a reload -- and the position is
  carried across, since losing your place an hour into a film to enable
  description would defeat the feature. Absence is reported with what the video
  *does* have, never as a greyed-out command. Detection is pure and unit-tested,
  so the heuristic can improve without touching the UI.
- **Timed transcript cues, and the reader that uses them.** WebVTT, SubRip,
  Podcasting 2.0 JSON and YouTube `json3` parse into timed lines
  (`TranscriptCue`, `parse_transcript_cues`, `cue_at`, `cues_to_vtt`,
  `cues_to_srt`, `fetch_transcript_cues`), and `quill/ui/transcript_reader.py`
  is the window: follow playback, Enter to play from a line, Find with the
  position spoken, Copy, Save As in text/VTT/SRT, Open in QUILL. Shared with
  Quill Cast rather than owned by either app. Radio reaches it from **Playback >
  Transcript... (Ctrl+Shift+T)** via `PlayerController.caption_track()`, which
  picks up the caption track every YouTube resolve was already fetching and
  discarding. Follow is off by default and silent while on; positions go through
  `spoken_duration`; the writers are asserted to round-trip through the parser;
  an automatic track is labelled automatic.
- **Browse levels are cached between sessions**, with the age of a cached answer
  available so it can be spoken rather than implied.
- **A probe suite for every external service** (37 probes, `S:\radio-probes`),
  each asserting a specific capability rather than a status code.
- **Folder actions on favorites** -- Play All in Folder, Shuffle Folder and
  Export This Folder..., with Next/Previous Station in Folder in the command
  palette. A folder always means its whole subtree, and the ends of a folder
  are announced rather than silently wrapping.
- **Quick Actions (Station > Quick Actions..., Ctrl+Alt+Q)** -- reorder the
  right-click menu of a station row and a browse folder row. The ordering
  machinery is shared with Cast rather than written twice. (It first arrived
  also promising a recording list, a choice of what Enter does and Ctrl+1
  through Ctrl+9 as in Cast; none of those did anything in Radio, and the final
  release removed the promises.)
- **Listening Statistics (View > Listening Statistics..., Ctrl+Shift+Q)**
  -- time listened by station and by network over this week, month, year or all
  time, with Copy, Save as CSV and Delete My History. Time counts only while
  audio is actually coming out, and anything under ten seconds is not counted.
- **Handoff to QUILL Cast from an episode row** -- Play Next in QUILL Cast, Add
  to QUILL Cast Queue, and Send to the QUILL Cast Inbox. Cast carries them out
  at its next launch, which is why every confirmation is in the future tense.
- **Chapters for a local file or a Cast-analysed episode**, read from the
  file's own chapter frames or from the shared cache Cast leaves behind. Quill
  Radio computes none itself, on purpose. Where there is a local file, the list
  also offers **Preview This Mark** -- ten seconds either side of a boundary
  through its own player, so your place does not move.
- **Search history in Find Stations** -- the name field is a combo; Down lists
  the searches already run, newest first, and picking one restores all three
  fields and re-runs it. De-duplicated, capped at 15, riding the existing radio
  history file.
- **Audio Health (View > Audio Health..., Ctrl+Alt+Shift+M)** -- the engine
  actually in use, mpv and FFmpeg, the output device and whether the system
  still offers it, Sound Enhancements and their scope, the OptiLab adapter, and
  whether a recording started now could be written. It probes nothing, so it is
  safe to open mid-recording.
- **Keyboard Shortcuts Sheet (Help > Keyboard Shortcuts Sheet...,
  Ctrl+Alt+Shift+K)** -- built by walking the live menu bar, so it lists the
  keys you actually have, rebindings included. Filterable by key, by action or
  by menu; the keys with no menu item are listed with the surface they work in.
- **Choose Columns (View > Choose Columns..., Ctrl+Alt+Shift+C)** -- what each
  row of Find Stations and of Recordings says, and in what order. A report list
  is read out one column at a time, so the column set is the sentence every row
  speaks. Two lists rather than checkboxes (position is a place you land on; a
  checkbox is a state a screen reader has to be asked for); hidden means absent
  rather than last, because a screen reader speaks every column it is given; a
  hidden column keeps its place in the order; one column per list is pinned so a
  row can always say what it is; and a live preview reads out the sentence a row
  will speak before you press OK. Find Stations also offers Language, Genres,
  Popularity and Bitrate; Recordings also offers Length.


- **Reconnect attempts were never actually announced.** The sentence naming the
  station and counting the attempt was composed correctly and written to a field
  nothing read, so what you got was one earcon and up to twenty-two seconds of
  silence -- indistinguishable from the app having hung. Each attempt is now
  spoken once, with its number.
- **A station that needs the mpv engine now says so.** An Ogg, Opus or HLS
  station on an installation without libmpv reported "that stream could not be
  opened", which is true and useless: the station was fine. It now names the
  format, the missing engine and the fix. An ordinary MP3 station that is merely
  off the air is never blamed on a missing component.
- **The stall detector only reported the start of a stall**, never its end, so
  nothing downstream could tell when audio came back.
- **Play/Pause, Stop and Mute were silent.** Outside the main window all
  three did their job and said nothing -- in the one part of the app whose
  stated rule is that a silent key is indistinguishable from an unbound one.
  Mute was the worst: silence is the intended effect, so there was no way to
  tell muting apart from the stream dropping. All three speak now.
- **Volume Up while muted announced a level you could not hear.** The level
  changed, mute did not lift, and no sound came out. A deliberate volume
  change now lifts mute, as the player's own volume control always did.
- **Deleting a recording left the list with no cursor**, and **deleting a
  favorite jumped to the first item in the tree.** Both now land on the row
  that took the deleted one's place (or the new last row), and an emptied
  list says "No recordings left." / "No favorites left." rather than going
  quiet. Deleting a folder lands on the first station that stepped out of it.
- **Quill Cast refused transport verbs it could perform.** Its playback state
  carries an episode where Radio's carries a station, and the shared
  dispatcher only knew how to ask Radio's question -- so mid-episode, Stop,
  skip, speed, chapters and Where Am I all answered "Nothing is playing."
  and Cast's own handlers were never reached. Cast volume also stepped from
  a default of 100 rather than the level you had set.

- **Shift+F10 on the favorites tree showed the window list.** The shared
  Window menu rebuilt itself into any menu whose title was empty — and popup
  context menus have empty titles, so the favorites context menu opened and
  was instantly overwritten with "1 Quill Radio…". The Window menu is now
  matched by identity, and context menus keep their own items.
- **The About window stopped claiming radio plays inside QUILL.** It no
  longer does; About says what Quill Radio is now.

- **Quick-play keys 1–6 actually fire now.** The QuillVille menu's "Open
  <app>" rows claimed **Ctrl+Alt+Shift+1–3** and **Sort Favorites** claimed
  **4–6** — on top of the quick-play favorites those chords belong to, so one
  of each pair silently never fired. The launchers moved to
  **Ctrl+Alt+Shift+F1–F3** and Sort Favorites to **F4–F6**; quick-play keeps
  **Ctrl+Alt+Shift+1–0** exactly as documented. (Later in 3.0 the launchers
  moved again, to **Ctrl+Alt+Shift+F7–F12**, and quick-play to **Alt+1**
  through **Alt+0**.) The conflict became visible
  the moment the Favorites submenu started advertising its real bindings, and
  the menu gate now tests a profile *with* favorites so this class cannot
  return.
- **The Favorite Stations submenu shows its keys.** Its rows offered no
  keyboard route at all — the cost the menu rule exists to prevent, missed
  because the gate walked an empty profile. The first ten favorites (the
  quick-play slots, same order) now advertise their chords and follow your
  rebinding; past ten, a disabled readout names how many more live in Manage
  Favorites, one keystroke away. The nested-folder mirror this replaces
  looked richer and could not be *reached* — the full folder view remains in
  Manage Favorites and the main tree.
- **Shift+F10 and the Applications key opened no context menu at all.** The
  browse tree took its row from `EVT_TREE_ITEM_MENU`, which names its item by
  hit-testing the *mouse*; a keyboard request has no mouse over a row, so wx
  handed back an invalid item and the handler returned before building
  anything. Right-click worked, the keyboard did not, on every row in the tree.
  The menu now resolves its row from the event, then a hit-test, then the
  selection, and `EVT_CONTEXT_MENU` is bound alongside so the Applications key
  arrives even when no item event is generated. (`browse_tree_menu.target_node`,
  six route tests.)
- **Two context menus each claimed one access key twice.** "Station &Details"
  collided with "&Download", and on a podcast show -- the menu the rich-menu
  work existed to build -- "Copy &Feed Address" collided with "to &Favorites".
  One item of each pair silently never fired. A sweep of every menu the tree
  can build now runs as a test, so a third collision cannot ship.
- **Thirty-nine of forty-one branches offered "Add All Stations to
  Favorites"** -- on a LibriVox book, whose children are chapters; on a podcast
  show, whose children are episodes; on a YouTube channel, whose children are
  videos. Folders now name what they actually hold.
- **A place folder in Explore could open to nothing while dozens of its
  stations were playable.** Arizona announced twelve and opened to one, then to
  none. The axis worked backwards: it took Wikidata's list of stations for a
  place -- an arbitrary, unordered slice capped at 400 rows out of tens of
  thousands -- and looked each one up in Radio Browser, which carried none of
  that particular twelve. A place is now asked of Radio Browser directly, which
  answers from the set that can actually play (Arizona: 48), and Wikidata's
  call-sign matches top it up. **By Format** was rebuilt the same way against
  Radio Browser's tags, which are lower case and matched exactly.
- **"By Format" and "By Network" were empty folders that could never have
  filled.** By Format grouped on P2360, "intended public", which no US radio
  station carries; By Network on P449, carried by two. Both shipped because
  nobody had opened every axis in one pass. By Format now uses P415 (28 real
  formats, none of them empty) and **By Network has been removed** -- an axis
  that opens to nothing costs the same keystrokes as one that works. The
  grouping property is now *required* by the query rather than optional (that
  is what let an axis return 400 stations and zero groups) and forms part of
  the cache key, so correcting a property can never leave an install serving
  the old empty answer.
- **LibriVox went dead whenever librivox.org did.** Its API sat behind a
  Cloudflare 522 for hours on 2026-08-16 and the whole branch was unusable --
  while every one of those recordings sat reachable in the Internet Archive's
  `librivoxaudio` collection, which is where LibriVox publishes them. LibriVox
  and the Archive were never duplicate sources: one is the catalogue, the other
  the warehouse. Recently Added, By Genre and a named author now fall back to
  the Archive when the catalogue cannot answer, labelled "from the Internet
  Archive" because the reader credits and section list do not come with it.
  LibriVox is still preferred whenever it answers.
- **The described-audio picker listed one track as three, and then three as
  one.** `audio_tracks.tracks_from_info` first identified a track by
  `format_note`, which carries a quality tier (`low`, `medium`, `high`), so an
  ordinary video's several bitrates became several unchoosable rows all reading
  "English". Keying instead on yt-dlp's `audio_track` id with a language
  fallback was worse: yt-dlp does not populate `audio_track` for YouTube at all,
  and a video's original and descriptive renditions share a language code, so
  two tracks would have collapsed into one and the described track would have
  been discarded silently. `format_note` is now parsed (`track_name_from_note`)
  -- tiers and the `(default)` marker stripped, the track's own name kept -- and
  identity is language plus name. A row never repeats its language, and a
  regional tag survives only when it is the one thing distinguishing two rows.
  Unit-tested against the shapes YouTube really returns, plus an opt-in live
  test over fourteen real videos
  (`QUILL_YT_LIVE=1 pytest tests/integration/test_youtube_audio_tracks_live.py`).

- **Descriptive and dubbed renditions YouTube withholds from desktop players
  are now reached.** The web player response names a video's alternate audio
  renditions -- "English descriptive", twenty-four dubbed languages -- but
  serves them URL-less (SABR streaming), so yt-dlp discards them and every
  video claimed one track. The resolver now also asks as YouTube's iOS player
  client (`player_client: ["default", "ios"]`, `formats: ["missing_pot"]`),
  which gets the same renditions with direct, playable URLs; verified live on
  all eight known descriptive-track videos at no added resolve time. Fallout
  fixed along the way: the iOS client's `MISSING POT` stamp read as a phantom
  second track until stripped; the repeat-strip mangled unmapped language
  labels at a mid-word boundary ("Tamil" -> "ta (mil)"); and Tamil, Telugu,
  Malayalam, Punjabi, Marathi, and Bangla joined the language-name table, with
  unmapped codes now deferring to the track's own label.

- **`http.client.HTTPException` was not caught** by the new fetchers. It is not
  an `OSError` subclass, so ccMixter's oversized HTTP header (it emits one at
  page sizes of 20 or more) escaped as an unhandled type and the branch went
  silently empty instead of reporting that it could not load. ccMixter's page
  size is now capped at the 15 that works.

- **The Xiph genre index was silently truncated**, losing 412 genres and
  reporting a different count on every refresh: the page had outgrown the read
  limit and the forgiving parser hid it. The limit now fits, and an oversized
  page raises rather than dropping entries.
- **Xiph genres were sorted alphabetically**, discarding the directory's
  popularity order and opening the list on `00`, `00s`, `100.1` and `104.5`.
- **A single failed read ended a live stream** (reported against KFI Los
  Angeles). iHeart's HLS form is a three-segment, thirty-second window behind a
  per-listener redirect whose token lives five seconds and is refreshed every
  ten, so one missed refresh drained the buffer and the audio ran out twenty to
  thirty seconds later -- and `mpv_radio_engine` set **no ffmpeg reconnect
  options at all**, while `player_controller._on_finished` treated EOF on a live
  station as "the stream ended" and stopped. The only retry path that existed
  (`_attempt_engine_fallback`) is reachable only while `CONNECTING`. Three
  changes: `stream-lavf-o` now carries
  `reconnect=1,reconnect_streamed=1,reconnect_on_network_error=1,reconnect_delay_max=30`
  (`reconnect_streamed` is the one that matters -- without it ffmpeg refuses to
  reconnect a non-seekable stream, which is every live station); a new
  `ui/radio/live_reconnect.py` retries a dropped **live** station three times at
  2 s / 5 s / 15 s, announcing each attempt and the outcome, excluding bounded
  sources and dropping any retry whose play token has moved on; and
  `_NETWORK_TIMEOUT_SECONDS` rose from 15 to 30, which was tight for a playlist
  that only advances every ten seconds.
- **iHeart stations now prefer the progressive stream over HLS.**
  `iheart._STREAM_KEYS` puts `secure_shoutcast_stream` first: one long HTTP body,
  no segment window, no per-refresh token, no per-listener session to lose. It
  removes the failure mode above rather than recovering from it, and it captured
  60 seconds clean under probe (59/59 unique one-second PCM hashes) where the
  HLS form is the one that fails intermittently in the field. HLS remains the
  fallback for stations that publish nothing else.
- **A capture that recorded nothing was reported as a completed recording.**
  ffmpeg creates the output container before the first audio frame, so file
  existence was never evidence of a capture, and `_monitor` announced
  "Recording saved" (or, when the file was never created, nothing legible at
  all) for a job that produced zero bytes. New `core/radio/recording_outcome.py`
  owns the verdict -- `captured_nothing`, `empty_capture_reason`,
  `discard_empty_capture`, plus the fatal/recovery classifiers that moved with
  them -- and `RadioRecorder` gained an `on_capture_failed(station, reason)`
  callback, deliberately separate from `on_state_changed` because the two say
  opposite things: one reports a file that exists and the other reports that
  there is none. The empty file is removed and the failure is spoken on the
  error cue.
- **TuneIn preferred an HLS manifest over a progressive stream from the same
  host**, which is the iHeart dropout arriving through a different directory
  (96.5 The Fan Kansas City, guide id `s28141`). `best_stream` now demotes HLS
  -- but **host-scoped**, and the scoping is the point: for that station TuneIn
  returns the manifest on `live.amperwave.net` and an MP3 on
  `ais-sa40.cdnstream1.com`, whose own query string carries a *different*
  station id and `class=music` where the station is sports. A blind preference
  could hand somebody another broadcaster entirely; where the hosts differ, the
  engine's reconnect options and `live_reconnect` handle it instead. `_is_hls`
  matches on the path only, since TuneIn URLs carry heavy tracking query
  strings.
- **TuneIn could select an unencrypted stream when an encrypted one was
  offered.** Stream choice is now ranked -- not-a-redirect first, then HTTPS --
  instead of taking whichever survived a filter first.
- **`/json/states/<country>` needs its trailing slash**; without it the directory
  answers with an empty list rather than an error, which reads as "this country
  has no states".
- **Apple chart rows are tagged with their leaf genre**, so filtering a chart by
  a top-level genre matched nothing until the filter was widened to the genre's
  whole subtree.


### Removed

- **Explore's By Owner axis is gone** (2026-08-17). It was the only remaining
  axis Radio Browser cannot answer for itself -- ownership is not a field it
  carries -- so an owner folder could be filled only by matching Wikidata's call
  signs one at a time against the directory, and about three folders in four
  opened to nothing, or to a fraction of the company they named. The listener
  spends the same keystrokes whether the folder pays off or not, so an axis that
  pays off a quarter of the time is worse than one not offered. Same conclusion
  as **By Network** one level lower down: that one could be counted as empty
  before opening (P449: two US stations), this one counted fine and failed at
  the leaf. By City, By Format and On the Dial are unaffected, and no favorite,
  custom station or recording is touched -- every stream always came from Radio
  Browser.


### Security

- **XSPF and ASX playlists are parsed with entity expansion disabled**, so a
  crafted playlist cannot be used for a billion-laughs expansion.
- **Quill Radio's icon is its own again.** Quill Inkwell, Quill Audio Studio and Quill Weather were all shipping byte-identical copies of Quill Radio's broadcast-wave icon, so four products shared one face in the taskbar, in Alt+Tab and in the tray. Every app in the family now has a purpose-drawn icon: one shared tile shape and one shared amber accent, but a distinct silhouette and a distinct colour each. Radio keeps its waves, redrawn to survive tray size -- at 16x16 the old three thin arcs merged into a smear, so there are now two, thicker and further apart.
- **Exact OptiLab processing.** Quill Radio's broadcast-polish modes have always been a faithful *adaptation* of **OptiLab Core by Lanes Audio / dgl1984** (https://github.com/dgl1984/optilab), rebuilt as ffmpeg filter chains so they work everywhere -- live, relayed and recorded -- and preview the moment you move a control. That adaptation has one honest limit: OptiLab eases its lift and pulls back bass help *while* its final limiter is working hard, and a filter chain cannot do that, because no stage in it can see how hard a later stage is working. Quill Radio can now run the real OptiLab engine instead, when the optional component is included in your build. One setting, three states, both off by default: **off** (the built-in chain everywhere), **when saving** (recordings and converted files -- the recommended one, and it costs nothing, because a recording is processed after it finishes and the original is replaced only once a good copy exists), or **when saving and while listening** (which relays the stream through the engine, so the station starts slower, uses more CPU, and needs a brief reconnect on every settings change -- stated in the option rather than discovered afterwards). The built-in filters always leave the graph when the real engine runs, so nothing is processed twice; if the component is absent the option says so and nothing else changes. With thanks to dgl1984; licensed Apache-2.0 with the Commons Clause.


### Known incomplete

Written down rather than left to be found, because "not mentioned" and "not
built" look identical from the outside.

- **RadioDNS is a non-goal, and its module has been removed** rather than left
  as dead code. It resolves a broadcaster's own service document from the
  *broadcast* parameters -- frequency plus PI code plus ECC -- and Quill Radio
  has no source of PI codes. Wiring it would have meant a form asking a listener
  for a value nobody has, which is the same failure as an axis that quietly
  finds nothing. `dnspython` went with it, since nothing else needed it.


### Also in 3.0.0: everything from 2.2.0 (landed 2026-07-24, never published)

2.2.0 was built and never published, so its entries ship for the first time in
3.0.0. They are kept under their own sub-headings below rather than merged into
the lists above, so the record of what landed when survives the version skip.

#### The 2.2.0 work, in full
2.2.0 was never published, so everything that had accumulated under "Unreleased" is part of it rather than a release after it. It is a large one: the app is delivered differently (a shared runtime and two light downloads), it learns two whole new kinds of station -- YouTube and Live365 -- it remembers the songs each station played, your volume finally stays where you put it, and every message the app speaks now also reaches a braille display.

#### Added

- **A play queue for the Recordings list, which unlocks the last three Winamp keys.** **R** (shuffle), **S** (repeat) and **Ctrl+V** (stop after current) were deliberately left unbound when the rest of the Winamp map landed, because all three describe a play queue the recordings list did not have -- and a key that only looks like it worked is worse than a key that is not offered. It has one now. Shuffle is a **fixed order** rather than a fresh roll each time, so every recording plays once before any repeats and **Z** reliably goes back to the one you just heard; "pick at random each time" can do neither. Repeat cycles off, all recordings, this recording, and repeat-one applies when a recording *ends on its own* -- pressing **B** still moves on, because a Next that refused to move would look broken. Stop-after-current outranks repeat, clears itself the moment it fires, and is deliberately not remembered between sessions: a stop that survived a restart would halt playback for a reason nobody could remember asking for. A recording that reaches its end is now followed by whatever the queue says is next. Shuffle and repeat are remembered.
- **Go to Position... (Ctrl+Alt+J) for a finished video.** Skipping thirty seconds at a time gets you near; this gets you exact. It reuses the same accessible Hours / Minutes / Seconds dialog the Quill Media Player uses -- three labelled spin controls as the primary input, plus a timecode field for `1:23:45` -- rather than growing a second, lesser prompt, and it clamps to the video's length and says so if you asked for a point past the end.

- **One volume for every station (Audio > Use One Volume for All Stations, Ctrl+Alt+V).** Quill Radio remembers a volume per favorite, and that per-station level won outright -- so with twenty favorites there was no way to turn them all down; you had to play each station and adjust it. Switch this on and a single level answers for every station, so Volume Up/Down turn *everything* up or down. Turning it on adopts whatever you are hearing right now, so nothing lurches. Per-station levels are kept rather than erased, so turning it back off restores every station's own level exactly as it was; **Forget Every Station's Own Volume...** clears them deliberately, after confirming and never as a side effect. Off by default, so nothing changes until you ask for it. The menu checkmark follows the setting however you change it -- menu, Command Palette, or a rebound chord.
- **Song History: what each station played earlier (Playback > Song History, Ctrl+Shift+H).** What's Playing speaks the current track and forgets it; this is the memory behind it. A per-station list of every title change the existing thirty-second poll observed, newest first, each entry reading as a whole sentence ("Your Song by Elton John, heard 10:04, played twice"). From a selected song: **Copy**, **Send to Clip Library**, and **Background** -- a short note on the song from whichever AI provider is configured, always introduced as written by an AI model rather than by the station, and never available in Safe Mode. Up to 200 songs per station, and one station's listening never evicts another's. A repeat of the song already at the front folds into that entry with a play count instead of filling the list, and stations that broadcast their own name, "Live", or an advert marker are left out. **Clear...** empties one station or all of them, and **Keep a song history for each station** in Preferences turns the whole thing off.
- **Browse by network: the BBC, NPR, and broadcasters worldwide.** Browse Stations gains a **Networks** branch that gathers well-known broadcasters into one-click lists, grouped by type: public broadcasters (BBC, CBC, ABC Australia, RTÉ, RNZ, NHK, Deutsche Welle, Deutschlandfunk, Radio France, and more), US news and talk (NPR, Fox News Radio, CNN, Bloomberg), US public radio, sports, and music. Each list is drawn live from the Radio Browser directory, so there is nothing new to keep up to date and no new place your searches go. Syndication services that have no single stream of their own -- Westwood One, NBC News Radio, ABC News Radio -- open a search across their local affiliate stations instead, and the label says so. (#1384)
- **Quick-play your favorites.** Ten commands -- *Play Favorite 1* through *Play Favorite 10* -- play the first ten stations in your favorites list directly, without opening anything. In Quill Radio they are **Alt+1** through **Alt+0** (they were Ctrl+Alt+Shift+1 through 0 until 2026-09-16, when QUILL's editor needed that row), and like every command they are rebindable in **Keyboard Shortcuts** and appear on the Command Palette.
- **Browse Stations remembers where you were.** Play a station and reopen the browse tree, and it lands on the source you were last in -- Networks, TuneIn, iHeart, wherever -- instead of collapsed at the top with everything closed.
- **YouTube plays and records like any other station.** Paste a YouTube link into **Add Custom Station** -- an ordinary video link, a `youtu.be` short link, or a channel's live page -- and it becomes a station: it plays through the same player, sits in Favorites, records with Record Now, and can be captured by a scheduled recording. Quill Radio saves the *page* address, never a stream address, and re-finds the audio each time you play or record, so a recording you schedule today still works next week. Off in Safe Mode. A private, removed, region-blocked, or not-yet-live video says so in plain words. (#1268)
- **YouTube works out of the box: the `yt-dlp` helper is built in.** Finding the audio behind a YouTube link needs `yt-dlp`, and it ships inside the app -- your first YouTube link simply plays, with no download and no consent prompt standing between you and the thing you asked for. It costs about 3 MB in the installer, and it is bundled only in the apps that can use it -- Quill Radio, Audio Studio, and Audio Converter -- so Weather, Cast, Social, Beacon, and Inkwell do not carry it. **Station > Update YouTube Support...** fetches a newer build when YouTube changes how it serves audio, so nobody is stuck waiting for the next Quill Radio release; an update installed that way takes precedence over the built-in copy from then on. (Making that precedence real took a small import-priority shim: inside a frozen build a bundled module would otherwise always win over an updated one, because PyInstaller's importer is consulted before the search path is.)
- **Paste a Live365 link and it just plays.** The Live365 link you actually have is almost never the stream -- it is the station page or the web player, both of them web pages that used to save as a station that could never play. Add Custom Station now recognizes any Live365 station page, player link, or bare station id and rewrites it to that station's real stream address, telling you it did. It is a pure text rewrite: no network lookup, nothing sent anywhere, and a link that isn't Live365 is passed through exactly as you typed it.
- **Export Favorites to Playlist (Station menu).** Save your stations to an M3U playlist you can hand to any media player, share, or keep as a plain-text backup outside Quill Radio. It is the twin of Import Stations from Playlist, and the two round-trip. Together with **Remove All...** in the Favorites Manager (confirmation plus rolling-backup recovery, #1201), this completes the requested "export, re-order the list elsewhere, clear it, and import it back" journey. (#1249, #1382)
- **A YouTube station knows what it is playing.** Finding the audio behind a link is one request, and that request answers with far more than an audio address. Quill Radio keeps all of it: the video's **length**, its **uploader**, its **description**, the **chapters the uploader published**, and whether a **caption track** exists -- none of it costing an extra moment or an extra connection. A live broadcast honestly reports no length, because it has no timeline.
- **A finished video has a timeline, so you can move around it.** This is what a live broadcast can never offer, and it is where a YouTube station stops being radio that happens to come from YouTube and starts being a player. On the **Playback** menu, working on any finished video: **Chapters...** (Ctrl+Shift+C) opens the uploader's own chapter list, each entry read as a whole sentence with the one playing now marked, and Enter jumps to it; **Next Chapter** (Ctrl+Shift+period) and **Previous Chapter** (Ctrl+Shift+comma, which restarts the current chapter first); **Forward / Back 30 Seconds** (Ctrl+Shift+Right / Ctrl+Shift+Left); **Play Faster / Slower / Normal Speed** (Ctrl+Shift+Up / Ctrl+Shift+Down / Ctrl+Shift+0), stepping through round, speakable values from 0.25x to 4x and remembered for the next video; and **Where Am I?** (Ctrl+Shift+W), which speaks position, length, and the chapter you are in. Every one of them **says why when it declines** -- point any at a live stream and you hear "This is a live stream, so there is no timeline to move along", because a control that silently does nothing is worse than one that is not offered: you cannot tell it from a broken app. Times are spoken in words ("5 minutes 31 seconds") rather than as "5:31", which read aloud is an ambiguous pair of numbers.
- **Add from YouTube Playlist (Station menu).** Paste a `youtube.com/playlist?list=...` link -- prefilled from your clipboard if it is already there -- and Quill Radio lists the videos in the uploader's own running order, never re-sorted. Each row reads as a whole sentence ("3. Introducing layers, 5 minutes 31 seconds, 3Blue1Brown"), so a screen reader tells you everything about a video without arrowing across columns. Select what you want (Shift or Ctrl for several) and choose **Add Selected**, or take the lot with **Add All**; each becomes an ordinary station you can play, favorite, and record. It reports how many it added and how many were already in your favorites, so "Add All" on fifty videos never looks like a button that did nothing. Listing is deliberately shallow -- one request for the whole playlist rather than one per video -- and no video's audio is fetched until you play it. A *watch* link that happens to carry a `list=` is still just that one video: you asked for the video, and turning it into fifty stations without being asked would be a nasty surprise. The window is headed with the playlist's own name, read from the same request that fetched the list. Adding a playlist is an import, not a subscription or a play queue: the videos become ordinary favorites in your list (not a folder of their own), nothing plays through them in order, and nothing re-checks the playlist later -- run the command again on the same link to pick up videos added since, and duplicates are skipped.
- **Broadcast polish follows OptiLab Core 1.4.0.** Stream Polish's Auto-Adapt is restaged to match the upstream release: each stage now fades in over its own part of the slider using OptiLab's own smoothstep curve, instead of everything rising together on one straight line. The practical change is that turning Auto-Adapt up no longer drives every stage harder -- the leveler *eases off* as you raise it, and a separate slow lift supplies the loudness, which is what removes the edge-case volume jumps at the top of the range. That lift only responds to real program material now: silence, low-level noise and rumble no longer build gain. High frequencies get firmer control as the slider rises rather than the old flat presence boost, the limiter's lookahead lengthens toward the top, and the chain delivers to OptiLab's -0.1 dBFS target. Podcast Leveler and Smooth Limiter are unchanged -- 1.4.0's work is specific to Stream Polish. Adapted with thanks from OptiLab Core by dgl1984 (Apache-2.0).
- **Sound Enhancements answers Ctrl+E.** The three-band equalizer, compressor, channel mode, night mode, and broadcast polish have all been here since 1.0.2, but the dialog had no keyboard shortcut -- you went through the Playback menu or the Command Palette every time. It now opens with **Ctrl+E** in Quill Radio. (Inside full QUILL it stays on the Command Palette and is rebindable, since that chord family is spoken for there.)
- **Output Device on the Playback menu (Ctrl+Shift+D).** Switch the radio to another sound card or USB headset in one keystroke instead of opening Preferences. It changes the device immediately and remembers the choice, exactly like the Preferences setting it shortcuts. (#1253)
- **Report Bad Station.** A station that plays for the directory but not for you is something only you can flag. **Report Bad Station...** on any station's context menu (in Browse Stations and Search Stations) opens the normal Report a Bug flow pre-filled with that station's details -- name, stream, source, country -- so the report is complete on the first try. It carries station information only; never your name, email, or file paths. (#1218)
- **Repeat Last Announcement, and an Announcement Self-Test.** Speech is gone the moment it finishes; **Repeat Last Announcement** (Command Palette) brings the last thing Quill Radio said back. **Announcement Self-Test...** announces a phrase and then tells you which channels actually delivered it and through which backend, so "braille is broken" and "no display is connected" stop looking the same. Quill Radio also gains its own sound cues, all of which can be turned off or replaced from a sound pack.
- **Quillins in Quill Radio.** Quill Radio can run Quillins -- QUILL's small, sandboxed, permission-gated add-ons -- from its own Quillins menu. A Quillin declares which apps it is for, so only add-ons written for the radio appear. One thing a radio Quillin can do is contribute an extra station directory, which then shows up alongside RadioBrowser and the others when you search. Off in Safe Mode; third-party Quillins stay disabled in this release.
- **An interrupted recording ends up as one file.** When a stream drops mid-recording, Quill Radio reconnects and continues into a "(part 2)" file -- and now, when the recording finishes, it stitches the pieces back into a single recording under the name you expected. A show that dropped twice no longer leaves you three files to find and play in order. The join is a straight copy, so nothing is re-encoded and even a long capture takes seconds, and it is done in an order that cannot lose your audio: the joined file is written, verified, and only then put in place, and the parts are removed only once that has demonstrably worked. Anything that goes wrong -- a missing part, parts in different formats, an FFmpeg error -- leaves every part exactly where it is. You are told either way: "Joined 3 parts into one recording", or "Kept 3 separate parts" and the reason.
- **Spotify says up front what a free account can do.** Signing in now tells you which kind of account you have, instead of leaving you to discover it when a track refuses to start. The distinction is about *where* audio plays, not whether you may listen: **a free account can search Spotify and browse your library and playlists here**, and plays what it finds in the Spotify app, where the advertising that funds the free tier lives. Spotify does not license other applications to stream free-tier audio -- both routes another app could use are Premium-only in Spotify's own words ("The Web Playback SDK requires a Spotify Premium subscription"; "This API only works for users who have Spotify Premium") -- so a track started inside Quill Radio will not sound on a free account. Signing in free is still worthwhile for the finding, which is the part that is genuinely awkward with a screen reader. The user guide and release notes now carry the full setup step by step: how to get a Client ID from the Spotify Developer Dashboard, the exact redirect address to register, that the Client secret is **not** needed, and where in Quill Radio to paste the Client ID.
- **Spotify moved from the Help menu to the Station menu.** **Connect to Spotify...** and **Browse Spotify...** now sit on **Station**, below Find Streams from a Website. Spotify is somewhere you get stations *from* -- the same kind of thing as Browse Stations and Search Stations -- so Help was never where anyone would look for it.
- **Search YouTube from Find Stations.** Type a search and YouTube videos appear beside the radio directories, each an ordinary station you can play, favorite and record. No API key, no account, no setup: it uses the yt-dlp already bundled for YouTube links, via its keyless `ytsearch` extraction -- the same route FreeTube, NewPipe and Invidious take. The alternative, YouTube's official Data API, would put a Google Cloud project and a pasted API key in front of a search box, which is a wall, not a feature. The trade-off is honest and documented: extraction breaks when YouTube changes its site, which is precisely what **Station > Update YouTube Support...** exists to fix without waiting for a release. Flat, like the playlist listing it reuses -- one request for the result set, and no video's audio is fetched until you play it. Rows read "title, uploader" and carry the durable page URL, never a stream URL. Off in Safe Mode, and a failed search never blanks the other sources.
- **Choose what Find Stations searches (Station > Search Sources...).** Eight sources is wonderful when hunting and noise when you already know what you want, so any of them -- Radio Browser, TuneIn, iHeart, SomaFM, NOAA Weather Radio, Radio Reading Service, Spotify, YouTube -- can be switched off. A source that is off is **never contacted**: this gates the search fan-out itself rather than filtering results that were fetched anyway, so switching sources off genuinely makes searching faster and stops that source's network traffic. Deliberately not a checkbox list -- checkbox state in a wx list is announced inconsistently across NVDA, JAWS and Narrator -- so every row states its own condition ("On. YouTube. Videos, added as stations you can play and record.") and a button flips the focused row, announcing the outcome. Both the source selection and the Source filter in the results list are remembered across sessions; Reset to Default turns everything back on. Turning everything off is preserved as a real choice rather than being quietly re-enabled.
- **Spotify results in Find Stations.** Searching Spotify works on every account tier -- only playback is Premium-gated -- so Spotify results now blend into **Find Stations** alongside the radio directories once you have connected an account. One search returns stations, shows, and tracks together instead of asking you to remember which of two search boxes holds which kind of thing. Songs read as "title, artist" and shows as "show, publisher", because a list of bare titles is unusable when several share a name; results are interleaved by type so one prolific category cannot crowd out the others. Every row is labelled **Spotify** in the Source column and under a new **Spotify** entry in the Source filter. On a Spotify row, Shift+F10 offers **Open in Spotify** -- named that rather than "Open Website" because on a free account it is not a footnote about a home page, it is how you play the thing; Premium subscribers can just press Enter. If you have never connected Spotify, no Spotify rows appear and Find Stations behaves exactly as before. Off in Safe Mode, and a slow or unreachable Spotify never delays or blanks the other sources.
- **Spotify (experimental).** Quill Radio can play from Spotify through Spotify's own playback engine. It is marked experimental and ships in the app: no unlock code is involved any more. It still asks a great deal before it will do anything -- a paid Spotify Premium account, your own Spotify Client ID, and the Edge WebView2 runtime -- and nothing reaches Spotify until you deliberately connect an account, behind a one-time network-access consent and refused in Safe Mode. Spotify audio is copy-protected, so a Spotify selection cannot be recorded. Turn **Spotify** off in Manage Individual Features to hide it entirely.

- **Winamp's classic keys work in the Recordings player.** If you came to Windows audio through Winamp, its classic-skin main-window keys are still in your fingers -- and the Recordings window answered to exactly two of them (Ctrl+Up and Ctrl+Down for volume). The whole transport set is now live on the keys you already know: **X** play, **C** pause and unpause, **V** stop, **Shift+V** stop (Winamp's fade-out; this player has no fade, so it stops cleanly rather than pretending), **B** next recording, **Z** previous, **Left/Right** back and forward 5 seconds, **Shift+Left/Shift+Right** 30 seconds, **T** to swap between elapsed and remaining time, **J** to jump to a recording by typing part of its name, **Ctrl+J** to jump to a time (`90`, `1:30`, or `1:02:03`), and **L** to open. Every one of them announces what it did, so a key that did not land is never mistaken for one that did. Two deliberate differences from Winamp, both documented: **Ctrl+T** stays What's Playing, which is worth more in a radio app, so the elapsed/remaining toggle sits on plain **T**; and **Up/Down** keep moving through the list, which is what Winamp itself does in its Playlist Editor -- and this list is a playlist editor by any other name. Seeking needs a timeline, so on a live stream (or the classic Windows Media engine) the seek keys say why they cannot move instead of doing nothing, and a letter typed into a text field is never swallowed. Turn the letter keys off with **Winamp-style playback keys in the Recordings player** in Preferences if you would rather use them for list typeahead; volume is unaffected either way. Shuffle, repeat, and stop-after-current are deliberately absent: all three describe a play queue the recordings list does not have yet, and a key that only looks like it worked is worse than no key. (#1344)

#### Changed

- **Announcements now reach your braille display.** Everything Quill Radio speaks -- What's Playing, a finished refresh, a recording starting -- is now also written to a connected braille display, not only spoken. Nothing is truncated, an identical message inside two seconds does not steal the display twice, and braille never costs speech: an unplugged display or a reader that refuses the call degrades to "spoke but did not braille", never to silence. Turn it off with **Show announcements in braille** in Preferences > Accessibility. A *burst* of different messages no longer flickers across the display either -- the first message of a quiet period writes instantly and anything landing within the next 150 ms settles to the newest, with errors always writing through at once. (#1283)
- **The scheduled-recordings list is ordered by when each recording next occurs**, soonest first, rather than the order you entered them, and each row shows the stream's host in brackets so two similar entries -- or a duplicate still pointing at the original station -- are easy to tell apart. (#1220)

#### Fixed

- **Seeking a finished YouTube video no longer reports a live edge that does not exist.** **Rewind / Forward 30 Seconds** always ran the *live-stream* seek, which moves within mpv's rolling buffer and announces how far behind live you now are. On a finished video there is no live edge to be behind, so the number it spoke was invented. The keys now pick the operation the source actually deserves: a video moves along its own timeline and says "3 minutes 10 seconds of 18 minutes 40 seconds"; a live stream is completely unchanged. (This is also what finally reaches the video skip commands, which had been written for exactly this and had no caller at all.)
- **Show this file in Explorer really does select the file.** The Recordings list's **Open in Folder** passed Windows Explorer its `/select,` switch and the path as two separate arguments; Explorer wants them as one, and given two it quietly drops the switch and opens Documents instead. A window appeared, so it looked like it had worked -- and nothing told a screen-reader user that the wrong folder had opened. There is one tested implementation of this now, shared with QUILL and QUILL Cast.

- **The Command Palette now says which way every toggle is currently set.** Two people asked for this about **Announce Track Titles**: the palette lists a command's name and offers no checkmark, so the entry read the same whichever way the switch actually was -- which is the one thing you opened the palette to find out. It now reads **"Announce Track Titles (currently On)"** or **"(currently Off)"** and re-titles itself the moment you toggle it. That was never one entry's problem, though, so the fix was generalised: every on/off command in the palette now carries its own state, refreshed each time the palette opens. (#1383)
- **Quill Radio remembers your volume, and Ctrl+Up/Down works from anywhere.** The player started every session at 100% unless the station was a favorite with its own remembered level, so a non-favorite station came back at full blast on the next launch. The last level you set is now saved and restored (a favorite's own level still wins), and saving it no longer reloads the favorites list or re-announces the station. Separately, **Ctrl+Up** and **Ctrl+Down** only worked while the favorites tree had focus; they now work from any focus in the window -- except inside a text field, where Ctrl+arrow still edits text. (#1263)
- **"Copy What's Playing" and "What's Playing - Review and Copy" always answer you.** With a station playing, both commands could come back having done nothing at all -- no window, no copy, no message -- while with nothing playing they spoke a sensible message, which made the bug look inverted. Now, if a station is on, both fetch the title first ("Checking what's playing..."), then copy it or open the review window; a stream that sends no titles says so and still opens a window naming the station; a failed lookup is reported instead of silently swallowed; and the copy confirmation names what it copied. (#1282)
- **A recording that stops recording is now noticed, even when nothing reports a problem.** A stalled stream can leave FFmpeg alive and apparently healthy while the file stops growing, so the recording looked fine and captured nothing. Quill Radio now watches the recording file's size as a second, independent check: if it has not gained a byte across four checks in a row -- about a minute -- the recording is treated exactly like a dropped connection, so it reconnects and continues or stops and saves what it captured. The existing checks (FFmpeg's own read timeout, and watching for FFmpeg exiting) are unchanged; this one sits alongside them. It is patient enough that a slow network or a station's own rebuffering is never mistaken for a dead one, and it is never applied to a recording you have just asked to stop.
- **Recording filenames follow the computer's current time zone.** Change the computer's time zone (or ride a daylight-saving shift) while Quill Radio is running and new recordings are named with the new local time straight away -- no restart. Filenames used to keep stamping the zone that was in force when the app launched. (#1223)

#### Earlier work in 2.2.0 (landed 2026-07-24)

These entries were written when this material was expected to ship as its own
release. It never was, so they belong to 2.2.0 alongside everything above.

The headline of this release is how Quill Radio is delivered: a shared runtime installed once per user, two brand-new light downloads, an accessible runtime download, and a native launcher that no longer looks like repackaged Python to antivirus tools. It also gains a family switcher, a way to trim the app to just what you use, and a weather watch that speaks warnings as they are issued.

#### Added

- **The QuillVille Runtime -- shared, install-once-per-user.** Quill Radio, QUILL, Quill Weather, and QUILL Audio Studio now share one Python engine, the QuillVille Runtime, installed once and reused by every app. Install any one app and every app you add afterward starts instantly. The runtime is reference-counted and removed only when the last app that needs it is uninstalled.
- **Companion edition (new download), about 3 MB.** *(Retired in the final 3.0.0 release -- see Final release changes.)* `Quill-Radio-Companion-<version>.zip` contains only the app and its docs and runs on the shared runtime. On first launch, if the runtime is not already installed, Quill Radio offers to download and install it once (about 230 MB) with a fully accessible progress bar; after that, this and every other QuillVille app start instantly.
- **Thin ("Lite") installer (new download).** *(Retired in the final 3.0.0 release -- see Final release changes.)* A small installer that installs the app and downloads the shared runtime only if it is not already present.
- **Accessible runtime download everywhere.** Whenever the shared runtime is downloaded -- by an installer or by the app's own first launch -- the progress bar reads correctly under NVDA, JAWS, and Narrator and announces progress as a percentage.
- **Backup and restore.** Station > Back Up Stations and Settings and Restore from Backup save favorites, settings, wake timer, recording schedule, and optionally recorded audio into a single `.qrbackup` file and bring it all back on a new machine.
- **View menu with a focusable status bar.** Show Station Details, Show Status Bar, Sort Favorites, Expand/Collapse All Folders, and Text Size (Normal/Large/Larger). The status bar is arrow-navigable (F6), acts on Enter, and offers a per-cell context menu.
- **Global show/hide-to-tray hotkey (Ctrl+Alt+Shift+R).** A system-wide chord toggles the main window to and from the tray from any app; playback and recording continue while hidden. Skipped silently if another app already owns the chord.
- **The QuillVille menu (Alt+Q) -- one cross-app switcher in every app.** Quill Radio, QUILL, and Quill Weather each carry the same top-level QuillVille menu listing every family member, so you can jump to any of them from the same place everywhere. Opening an app that is already running just brings it forward.
- **Customize Features (View menu) -- turn whole areas of Quill Radio on or off.** **View > Customize Features...** lists the app's switchable areas -- the **Recording** and **Weather** menus -- each with a description. Uncheck one and its whole menu (and every command under it) is left out the next time the app opens, so you can trim Quill Radio to just what you use. Everything is on until you turn it off.
- **Start Quill Radio with Windows.** A new **Station > Start Quill Radio with Windows** checkbox adds (or removes) a per-user autostart entry so the radio is running at sign-in. No administrator rights needed.
- **Weather Guardian -- background alert monitoring that speaks warnings as they arrive.** **Weather > Start/Stop Weather Monitoring** (Ctrl+Shift+M) watches one US location's active watches, warnings, and advisories on a timer and speaks each newly-issued alert as it appears -- with forced, interrupting speech for tornado and flash-flood-level events -- then announces when they all clear. It keeps running while the window is minimized to the tray, resumes on launch, and shows a tray toast for each new alert. A severe-weather mode automatically tightens the poll while any alert is active and relaxes back afterwards. **Pause/Resume Alert Checks** snoozes the watch without turning it off.
- **An alert sounder you control.** New alerts play a distinctive bundled chime. In Weather > Settings you can turn the sound off entirely (alerts are still shown and spoken), choose your own `.wav` with a **Play** button to hear it before saving, and set how many times it plays per alert (1-10). **Weather > Test Alert** demonstrates the whole experience -- spoken text, sound, tray toast, and dialog -- clearly marked as a TEST, touching neither the network nor the real monitor state.
- **More weather to read:** an **hourly forecast** pane (temperature, conditions, and chance of precipitation for each upcoming hour, length configurable), a **moon almanac** (named phase, percent illuminated, moonrise and moonset, computed locally with no extra network call), and the **current local time at the searched location** leading Weather Now and Quick Weather, so checking another city's weather also tells you what time it is there. Each is a toggle in Weather > Settings.
- **Now Playing window on Ctrl+T** with a character-reviewable, copyable title and artist, plus per-favorite Station Details. Radio Browser genre browsing and clearer source labels. Keep-the-computer-awake while playing or recording. Schedule Recording duration as hours plus minutes. A Volume slider in the main-window Tab order.

#### Changed

- **Native launcher replaces the stamped `pythonw.exe`.** `QuillRadio.exe` is now a tiny, genuinely-compiled native program that starts the app on a real, unmodified Python. The full portable zip (`Quill-Radio-Portable-<version>.zip`, about 311 MB) remains fully self-contained with its own genuine Python and bundled ffmpeg and mpv. The full installer is now `Quill-Radio-Setup-Shared-<version>.exe` and installs the shared runtime (if absent) plus the app.
- The heavy surfaces (Browse Stations, Search Stations, Manage Favorites, Schedule Recording, Weather Center) are now modeless windows that each carry the full menu bar, fixing the reported "menu bar disappears" behavior and the modal lock-out of the main window. A Window menu and Ctrl+Tab / Ctrl+Shift+Tab / Ctrl+1-9 move between them.
- **Every destructive question now defaults to No.** Remove Favorite, Delete Folder, Remove Recording, Remove All Favorites, and Reset Sound Enhancements all used to open with Yes as the default button, so pressing Enter reflexively destroyed the thing. Enter is now always the safe answer and you choose Yes deliberately. A build check keeps it that way.

#### Fixed

- **Launching Quill Radio no longer crashes on a stray keystroke.** A key pressed at the wrong moment during launch could take the app down before its window appeared. (#1203)
- **Custom stations show up in Favorites the moment you add one (#1205).** Adding a custom station saved it, but the favorites list did not visibly update, so it looked as though nothing had happened.
- **Browse Stations picks up new listings after an in-place update (#1207).** The previous version's station-directory cache, still inside its freshness window, could keep showing the old listings; the newer bundled directory now wins (a directory you refreshed yourself still wins over both).
- **New Folder (Ctrl+Shift+E) works from the favorites tree (#1211).** The shortcut was advertised, but a focused favorites tree swallowed it before it could fire.
- **Audio no longer keeps playing after you exit (#1195).** On the real exit path the mpv playback engine only soft-stopped and left its final teardown to a window event, so audio could outlive the app. (Ctrl+W and the window X still minimize to the tray by design and keep playing -- use Exit to quit.)
- **Song information shows for more stations (#1215).** Some stations -- notably HLS streams -- put the current track where Quill Radio was not looking, so the now-playing title came up empty. It now reads both places.
- Favorites keep the hand-arranged order you gave them when you move an item from a sorted view. Explicit Exit quits for real. Keyboard focus lands inside the window on launch so Alt reaches the menu bar. The transport button no longer claims Alt+S/Alt+P, so Ctrl+P is the reliable Stop/Play key (#1208). Add to Favorites resolves a TuneIn stream on demand (#1210). Remove All favorites with confirmation and rolling-backup recovery (#1201).

#### Security

- **Friendlier to antivirus.** Earlier versions used a renamed and modified copy of Python's `pythonw.exe` as the launcher, a pattern some antivirus tools flagged as a false positive. That pattern is completely gone: the launcher is a genuine native program and the bundled Python is the official unmodified build. (Releases are code-signed from 3.0.0 on.)

## [2.1.2]

### Fixed

- One-click updating works again (the update installer no longer rejects a legitimately app-sized download as a "decompression bomb").
- Favorites keep their order across the upgrade: a pre-2.0.2 favorites file is read as Unsorted rather than snapped to A-Z.
- A shared Speech Hub crash on an older build is fixed and regression-locked.

## [2.1.1]

### Added

- NOAA Weather Radio from the authoritative WeatherIndex directory: a State-to-Station browse tree, SAME code / call sign / "County, ST" search routing, and Listen to your Local NOAA Weather Radio from your saved location. Works offline via a bundled snapshot of 1,035 transmitters.
- Radio Reading Services: a Browse category and search blend for the audio information services that read print aloud for blind and print-disabled listeners; 20 vetted services bundled, refreshable on demand.
- iHeart browsing by genre and A-Z sub-directory in Browse Stations.
- **Find in this folder** -- a search box in Browse Stations that searches from the folder you are on downward only (one genre, one state, one source), so results stay short instead of searching every directory. Type a name, press Enter, and matches appear as a flat list under that folder; **Clear** puts you back where you started.

### Fixed

- The Source filter no longer hides a station carried by more than one directory.

## [2.1.0]

### Added

- A top-level Weather menu (National Weather Service, Open-Meteo, OpenStreetMap) reading current conditions, forecast, alerts, and an extended outlook as arrow-navigable, copyable text.
- Browse Stations as its own search-free window: one tree of every source (Favorites, Popular, Weather/NOAA, ACB Media, NFB Radio, SomaFM, TuneIn, Community M3U, Xiph/Icecast) with lazy loading.
- One-click updating: Download, then Install and restart now, keeping favorites, recordings, and settings.
- Reorder favorites from the keyboard (Alt+Shift+Up / Alt+Shift+Down) in manual order.

### Fixed

- Quill Radio no longer opens a second copy of itself. The Record button reads Stop Recording while recording. Volume changes are quiet with a screen reader. The Country and Tag lists stay put while arrowing.

## [2.0.2]

### Added

- Record as many stations at once as you want, with an optional Maximum simultaneous recordings cap; overlapping scheduled shows all record. Stop Recording and Stop All Recordings.
- Live Sound Enhancements preview, with every setting remembered per station as well as shared.
- OptiLab broadcast polish (Podcast Leveler, Stream Polish, Smooth Limiter), adapted with credit from OptiLab Core by dgl1984 (Apache-2.0).
- Favorites sort order (Ascending, Descending, Unsorted) with per-folder overrides. M3U/M3U8 playlist import.

### Fixed

- Channel mode Left/Right now plays in one ear only.

## [2.0.1]

### Fixed

- A recording no longer stops after a minute on a transient hiccup; only a genuinely terminal failure (full disk, HTTP 404/410/451) stops a recording.

### Added

- A clear "Recording started" announcement. Review-and-copy What's Playing. Channel mode (Stereo, Mono, Left only, Right only). Adjust a recording's playback volume with Ctrl+Up / Ctrl+Down.

## [2.0.0]

### Added

- Recordings you can trust: a recording in progress survives a restart and Quill Radio asks before resuming; scheduled recordings fire reliably throughout their window; the Recordings list stops flickering and keeps your place; the recording pipeline hardens against dropped connections, dead streams, and a crashed host.
- iHeart and TuneIn join station search, blended into one results list with a Source facet and genre/country dropdowns.
- Schedule management: Edit, Duplicate, Enable/disable, 12-or-24-hour time entry, and per-entry time zones.
- What's Playing reads a stream server's own Icecast/SHOUTcast status page as a same-host last resort.
- **Quill Radio tells you about recordings it missed while it was closed.** The scheduler only records while the app is running, so a scheduled recording whose time passed while Quill Radio was shut used to vanish silently. On launch it now says what it missed -- naming up to three and collapsing the rest to a count -- and stays quiet when nothing was missed.
- **Recordings go somewhere you can find them.** New recordings land in **~/Music/Quill Radio Recordings** (falling back to your home folder) instead of a buried AppData path. The Recordings list also stops rebuilding under you: the live refresh pauses while the list has keyboard focus and resumes when you move off it.
- **An optional temporary folder while a recording is in progress.** Recording Settings gains **Temporary folder (while recording)**: set it and a recording is written there and moved to your destination the moment it finishes, so a half-written file never appears in your recordings folder and a fast scratch disk can absorb the write churn. Leave it blank to record straight to the destination, as before. If the move ever fails the finished file is left safely in the temp folder rather than lost.
- **Find Streams recognizes iHeart and TuneIn station pages.** Pasting one into Find Streams from a Website now resolves the real playable stream instead of handing back a page address that will not play. (#1087)
- Verbose logging and a settable log folder -- plus the detail worth logging: the recorder's own error output, which playback engine was chosen for a station and why, how each recording ended and where its file landed, and a full trail from stream discovery (each page scanned, each candidate link kept and why, and which call sign resolved to how many playable streams). Every logged address is scrubbed first in case a stream link carries a token.
- Quill Radio identifies itself on the wire, so a station operator sees a named, honest client rather than an anonymous one.
- Move Up / Move Down in the Favorites Manager announces the station the entry now sits next to, so you always know where it landed, and the favorites tree follows your desktop's own window and text colours (and Windows High Contrast) instead of a default that could render near-invisibly.

## [1.1.0]

### Added

- The mpv playback engine, used automatically, with the classic Windows Media engine one Preferences setting away.
- Every stream format in real-world use: MP3, AAC and HE-AAC (AAC+), Ogg Vorbis, Opus, FLAC streams, and HLS (m3u8).
- A second sound card for the radio, live pause and rewind of the stream, and Volume Boost.
- Sound Enhancements as a full listening toolkit: three-band EQ, compressor, mono downmix, night mode, per-station memories.
- Alt+F4-to-tray, self-healing stream recovery from a station's website, JavaScript-player (Triton/StreamTheWorld) resolution, and paged station search (up to 200 results).

## [1.0.2]

### Added

- A real three-band equalizer and per-station Sound Enhancements. A second station directory (SomaFM). Automatic Check for Updates. A Preferences dialog. In-app documentation in the Help menu.

### Fixed

- Volume keys work from the Favorites tree, and volume stays put across play/pause.

## [1.0.0]

First release: QUILL's internet radio as its own small, screen-reader-first Windows app -- a favorites tree with focus at launch, spoken feedback for every action, a system tray, recording with scheduling, sleep and wake-up timers, and a shared data store with QUILL (`%APPDATA%\Quill`).
