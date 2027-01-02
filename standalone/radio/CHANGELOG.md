# Changelog

All notable changes to Quill Radio are documented here. See `docs/release-notes-4.1.md` (Help > Release Notes, Shift+F1) for the fuller narrative version of the latest release.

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
- **Messages no longer hold a JAWS braille display.** A message shows for the
  flash time set in JAWS, then the line you were reading comes back by itself.
- **Post What's Playing to Mastodon.** Playback > Post What's Playing to
  Mastodon... (Alt+Shift+X) writes a post about the song and station and
  opens it for you to change. Nothing is sent until you press Post. The same
  command and key are in QUILL Player, QUILL Cast and Quill Radio, with the
  Mastodon accounts QUILL already uses.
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

### The audiobook list is downloaded when you ask (2026-12-26)

The Project Gutenberg audiobook list is no longer built into Quill Radio,
where it was only as new as the release. The first time you open Quill Radio
it asks once whether to download it; it takes up to a minute in the
background, and you can keep listening. **Station > Refresh Audiobook List**
(**Ctrl+Alt+F11**) downloads the newest list at any time. If a download fails,
Quill Radio says why and keeps the list you have. A book is now a folder of
all its recordings, in order.

### Add an Audiobook Collection (2026-12-26)

**Community > Add an Audiobook Collection...** (Ctrl+Alt+F9) adds a whole set of free LibriVox audiobooks in one step: Most Popular, Children's Classics, Mystery and Detective, Science Fiction, Adventure, or Poetry and Short Stories. Quill Radio says how many books it is about to add and how many you already have, and adds nothing until you say so. Each book becomes a podcast you follow, one episode per chapter, in Subscriptions > Audiobooks, shared with QUILL Cast. Nothing is fetched in Safe Mode.

### A fresh station catalogue, kept fresh (2026-12-26)

The catalogue of stations that comes with Quill Radio is built new for 4.0.0. **Station > Update Station Catalog** (Ctrl+Alt+Shift+G) refreshes it in the background and says one line when it is done. If one source fails part-way, its stations stay as they were while the others update, and when Quill Radio starts it refreshes only a catalogue that is out of date.

### Spotify player startup (2026-12-16)

If the Spotify player cannot open, QUILL now closes the local player
resources before you try again.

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
- **Help > Say Progress** (Ctrl+Shift+PageDown) speaks it in full words, the
  same key as in QUILL, QUILL Lite and QUILL Transcribe.

### Every letter in a menu chooses one row (2026-12-14)

- **Pressing a row's underlined letter now chooses it in the View, Audio and Community menus**, with every optional part of Radio switched on. Where two rows shared a letter, Windows only moved between them. The rows that moved: **Station Catalog Status** is now A in View; in Audio, **Play Described Audio** is P, **Forget Every Station's Own Volume** is F, **Background Station on Another Device** is G and **Mirror to Another Device** is R; and **Community Picks** is C in Community. Their shortcut keys are unchanged. The Station, Playback and Help menus have more rows than the alphabet has usable letters, so some of their letters are still shared.

### YouTube live streams no longer keep buffering (2026-12-08)

- **A YouTube live stream plays straight through.** It used to say "buffering" every few seconds and wait longer than it played, because a reconnect setting meant for ordinary internet radio treated the end of each five-second piece of a YouTube live stream as a dropped connection and waited up to half a minute before going on. YouTube streams no longer get that setting; radio stations, including HLS stations such as KFI, keep it. Checked against a live YouTube event: no stalls in 35 seconds, where it had stalled three times in 90.

### No more QuillVille menu (2026-12-01)

- **The QuillVille menu (Alt+Q) and the tray's Open Quill Weather row are gone**, with the menu's Ctrl+Alt+Shift+F7 to F11 keys. Open the other QuillVille apps from the Start menu. Features that hand a job to another app, such as Dictate Here, are unchanged.

### Radio now closes promptly (2026-11-28)

- **Exit no longer waits for a station-catalogue download.** After File > Exit the window went away but the program could stay running for 20 to 30 seconds while a catalogue refresh finished downloading. Closing now tells that refresh to stop at its next page and to leave your catalogue exactly as it was.
### Find Streams: your catalogue first, and a sound when a long scan is done (2026-11-28)

- **A station name is matched in your local station catalogue before anything is asked of the internet.** If the catalogue on this computer holds the station, Find Streams lists it at once and contacts nothing. Those rows say "Not checked" and that they came from the catalogue; Test checks one before you use it. If the catalogue holds nothing, or is switched off, the public directories are asked exactly as before.
- **A scan that took six seconds or longer and found streams now ends with a short rising sound**, so you can start a scan, look away, and know it is finished. A short scan makes no sound, because the list arriving is the answer. It is the fourth Find Streams cue (Sound Scheme: "Find Streams finished a long scan and found streams") and follows the same *Play sounds while Find Streams searches* switch, which never silences a sentence.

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

### Ideas from StreamSift

Several things arrive together, each an idea from StreamSift, a screen-reader-first
stream finder by Andre Louis (github.com/OnjLouis/StreamSift, MIT). Thank you.

- **Play Random Station and Play Random Favorite** (Ctrl+Shift+O and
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
  without a word. Ctrl+Shift+O in the list plays a random stream from the rows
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

### Fixes to the new features (2026-11-09)

- **Scrobbling counts only what you hear.** Time with the station stopped or
  paused no longer counts toward the minute, so a song played for ten seconds
  and stopped is never sent. Songs heard just before you close Quill Radio are
  kept and sent next time, one song a service refuses no longer throws away
  the rest sent with it, and a send that never came back no longer stops
  scrobbling until you restart.
- **Typing your own last.fm key after signing in** now asks you to sign in
  again, instead of keeping a sign-in that the new key makes every scrobble
  fail with.
- **Save Songs from the Buffer is safer.** Closing Quill Radio while it saves
  no longer risks a crash, and changing station partway through stops the
  save instead of writing songs from the new station's buffer.
- **IPRD folders and Find Stations no longer wait on each other.** While the
  catalogue is fetched, folders use the copy already held, and an outage makes
  each waiting folder give up at once rather than in turn. An odd or oversized
  catalogue is refused instead of failing.
- **A reply cut short** from IPRD or a station's playlist is a plain failure,
  and What the Station Played goes on to try the station's other Triton mounts.
- **What's Playing keeps talking** if dial tuning has a problem with a title.
- **The dial hiss plays on its own.** Stopping it no longer cuts off other
  sounds, and a sound played while it runs no longer stops it for good.

### First prepared as 3.2.0 (2026-10-03)

This work was prepared as 3.1.1, then as 3.2.0, and never published under either number. It is part of 4.0.0, grouped by subject; a date in brackets says when a change arrived.

**The two things that stopped an update from arriving.** Check for Updates now reads the version this computer actually installed instead of the version the shared runtime happens to carry, so it stops offering an update you already have; and Install and restart survives the launcher closing, so a one-click update installs instead of quietly doing nothing. **Five new things, and fourteen fixes.** Quill Radio checks your subscribed podcasts on its own and tells you what arrived, in the way each podcast asks for; there is a list of everything you have been told; you can leave yourself a note on any station or podcast; and Ask QUILL Radio answers questions about what is playing, on the ChatGPT plan you already pay for; and a Website button beside Play and Stop opens the station's own site. Then: the sound card switches, or says why it cannot and puts the setting back; Windows Media gets a route to a device of its own; Preferences names only the engines this copy has; a minimized window comes back when its menu item or key asks for it; a stale "start with Windows" entry is repaired by the installer rather than waiting for a launch; Preferences opens in a blink instead of two seconds; and four smaller things that came in the same week. **Also from that work:** Apple's podcast categories fill up and the Podcast Index says why when it cannot; browsing long lists stays smooth; Preferences has Find a setting; Undo History lists the last ten things you can take back; and a few choices can be shared with your other Quill apps.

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
- **This one update is by hand, once.** A copy of 3.0.4 or earlier still runs the old helper, and that helper is what this release replaces -- so Install and restart cannot install 4.0.0 *from* 3.0.4. Download `Quill-Radio-Setup-Shared-3.2.0.exe` and run it, or unpack the portable zip over your copy, this once. Every update after this one installs itself.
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
  runtime this build installs is Python 3.14. The installer then removes older
  runtimes (Python 3.13) that no installed QuillVille app uses any more; one that
  an app or a shortcut still points to is left alone. Portable copies carry their
  own Python and change nothing outside their folder.
- **Portable copies start from a folder whose name has a space in it.** A portable copy unpacked to a folder such as `C:\portable\Quill Radio` said it did not start, with "can't open file ...pythonw.exe". The QuillVille launcher passed its own path to Python unquoted, so Python read it as two words. The same mistake split a file opened from File Explorer out of a folder with a space in its name, which Play with Quill Radio depends on. Every 3.0 release had it (`quill/native/launcher/cmdline.c`, `quill/native/launcher/launcher.c`).
- **The portable copy has the Windows Media engine too.** A stick copy of an early 3.1 build offered only "Windows Media (classic)" in Preferences and could not change the sound card, though an installed copy could: the modern engine's Windows components (the pywinrt wheels) were frozen into the shared runtime the installer ships and were never listed for the portable build. The portable now carries them, so Audio > Output Device, the now-playing card and the modern engine behave the same way in both downloads (`standalone/studio/scripts/build_portable.py`).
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
- **Notify Me About New Videos, on a followed channel.** Quill's own bell, mirroring Notify Me About This Podcast: off for every channel until you turn it on, checked on the podcast schedule (the same timer, the same launch check, one channel at a time, a flat listing of the five newest uploads), the first look a baseline rather than news, and each new upload one Notifications entry, "New on \<channel\>: \<title\>", with one desktop notice and one sound per check under the same quiet hours. Enter on the notice plays the video. Stop Following turns the bell off too (`quill/core/radio/youtube_channel_alerts.py`).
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
  button (Alt+P): press the combination you want and it is written into the box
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

Westwood One's live sports channels, and five fixes from the first days of 3.0: keys that are easier to press, favorites that started slowly every time, Help documents that did not open, the Stop button, and updates -- which a portable copy can now install itself, now or when you close.

- **Westwood One Sports** in Browse Stations: the network's ten live event channels (StreamTheWorld mounts `WWODEN1` to `WWODEN10`, found from its own Triton player -- one to ten answer Triton's lookup, nothing else does), listed by StreamTheWorld's stable `livestream-redirect` address so a channel never goes stale; during the NCAA tournaments each carries a different game (`quill/core/radio/westwood_one.py`). The recovery ladder now reads the mount out of a redirect address too, so a channel that fails is re-resolved.
- **Keys that are easier to press** (BITS, BrailleNote Evolve): the QuillVille menu's rows carry access letters, so Alt+Q then one letter opens an app, and each row is now a command (`quillville.open_<app>`) registered with the app and bound through its keymap, so Keyboard Shortcuts lists it and it can be rebound; the Ctrl+Alt+Shift+F7-and-up chords are only defaults (`quill/ui/quillville_menu.py`, shared by every app and QUILL). The user guide gains "Keyboard access without chords".
- **A repaired favorite stays repaired.** When a favorite's saved address stopped working, Quill Radio found the current one and played it, then looked the favorite up by the *new* address to save it -- so a favorite keyed by its address (one from StreamTheWorld, a station's website, or added by hand) was never found, never healed, and every session waited out the dead address and repaired it again: the slow start and "reconnect" a listener heard on KSPN. It is looked up by the station that failed now (`quill/ui/radio/stream_recovery.py`, extracted from `main_frame_radio.py`).
- **Help > User Guide, Release Notes and Product Requirements open again**, in both editions. They looked for documents beside the running Python -- the shared engine when installed, and not at all in a portable copy, which is not a frozen build -- instead of beside `QuillRadio.exe`. The launcher's folder (`QUILL_LAUNCHER_DIR`) is searched first now (`quill/core/app_folders.py`); Cast, Weather, Audio Studio, the Converter and QUILL Lite's tutorial book used the same lookup and are fixed with it.
- **The Stop button is back** in the main window (Alt+T), first in the row before Mute and Volume; the same as Ctrl+Period and the Playback menu's Play item, which reads Stop while something plays (`quill/ui/radio/stop_button.py`).
- **Install when I close.** The Update downloaded window offers it beside Install and restart now: the update is applied when the app is next closed, however long that is, and the app is not reopened (`self_update`: `when="on_close"`). Shared with QUILL Lite and the other apps.
- **A portable copy updates itself.** In 3.0.0 to 3.0.2 the portable updater refused ("not a packaged build") because the running Python is the bundle's `pythonw.exe`; it now updates the launcher's folder in place, keeping `data`, waits for both the app and its launcher to exit, and restarts through `QuillRadio.exe`. A portable 3.0.0 to 3.0.2 has to be updated once by hand; the release notes say how.

## [3.0.2] - 2026-09-28

A fix release for one thing a listener met on the first day of 3.0.1: pressing a Quill Radio pinned to the taskbar opened a message instead of the radio.

- **A pinned Quill Radio starts Quill Radio.** Pin a running app to the taskbar and Windows pins the program it sees -- the shared QuillVille engine every app runs on -- with nothing to say which app. Pressed, that pin said "QuillVilleRuntime.exe is the shared engine the QuillVille apps run on; it is not an app of its own." Now the engine starts the app instead: Quill Radio, when it is the only QuillVille app on the computer.
- **With several QuillVille apps installed, it asks which.** A short list, Open a QuillVille app, names the installed apps with Quill Radio first; arrow to one and press Enter, or Escape to open nothing.
- **New pins are made right.** Quill Radio now tells Windows which app it is, and its Start Menu and desktop shortcuts carry the same identity, so pinning the running window pins the Quill Radio shortcut itself, which starts the app the proper way.
- **A pin made before 3.0.2 still works**, through the fix above. To have it join the running window on the taskbar again, right-click it, choose Unpin from taskbar, then pin Quill Radio again from the Start Menu or from its running window.

## [3.0.1] - 2026-09-27

A fix release, and the one to install. Quill Radio 3.0.0 is withdrawn and its downloads are gone; 3.0.1 carries every feature of 3.0 and makes the app start, every way you can start it, with its full playback engine and nothing left to download. Help > Release Notes (Shift+F1) tells the same story at more length.

### 3.0.1 in brief

- **It starts.** On some fresh installs 3.0.0 stopped at launch with "Unhandled exception in script". 3.0.1 opens, every time.
- **Start with Windows starts Quill Radio.** 3.0.0 started only the shared engine underneath it, which on its own is not an app.
- **Scheduled recordings wake the computer and record.** The wake-up task named a program that did not exist, so a recording that needed it never began.
- **Your computer is repaired for you.** A Start with Windows entry or a pending recording wake written by 3.0.0 is rewritten the next time Quill Radio opens. Nothing is ever created that you did not turn on.
- **The full player, however you open it.** A taskbar pin or an old desktop icon could leave Quill Radio on the classic Windows Media player, without Rewind, Volume Boost or output-device choice. The bundled mpv engine and ffmpeg are now found from every starting point, and the installer replaces an old desktop icon with a good one.
- **Everything is in the box.** ffmpeg, mpv, yt-dlp, the JavaScript engine YouTube needs (Deno) and the OptiLab Core adapter ship inside both downloads. Nothing downloads the first time you use a feature.
- **Repair means repair.** Help > Repair FFmpeg... (Ctrl+Alt+F), Help > Repair mpv Playback Engine... (Ctrl+Alt+M) and Station > Repair YouTube Support... (Ctrl+Alt+Y) are named for what they are: emergency tools you should never need. Repair YouTube Support now actually works in an installed or portable copy.
- **Tab moves on from your favorites.** In the main window, Tab on the favorite stations list stayed on the list; only Shift+Tab left it. Tab now moves on to Mute and Volume, and back round, the way Shift+Tab always did.
- **An installer a screen reader can read.** Create a desktop icon and Launch Quill Radio are real Windows checkboxes that say whether they are checked.

### Upgrading from 3.0.0

- Download `Quill-Radio-Setup-Shared-3.0.1.exe` (the installer) or `Quill-Radio-Portable-3.0.1.zip` (unpack anywhere) from <https://github.com/Community-Access/quill/releases/tag/quill-radio-v3.0.1>. Both are code-signed.
- Install 3.0.1 over 3.0.0. Your favorites, settings, history, recordings, schedule and keys all stay. If your 3.0.0 opens, Help > Check for Updates... (Ctrl+Alt+U) offers the matching download.
- For a portable copy, unpack the 3.0.1 zip and copy the `data` folder from beside your old `QuillRadio.exe` into the new folder before you first open it. That folder is everything the copy knows: favorites, settings, history, recordings and downloads.
- There is nothing to redo. Start with Windows, a pending recording wake and an old desktop icon are all repaired automatically: the first two when 3.0.1 first opens, the icon by the installer.

### Fixed

- **The app starts on a fresh install.** Quill Radio runs on the shared QuillVille Runtime, and a windowed Windows program has no console to write to. 3.0.0's runtime launcher wrote to one anyway, so on some machines the first write raised "'NoneType' object has no attribute 'write'" and Windows showed "Unhandled exception in script" where the app should have been. The launcher now gives those writes somewhere harmless to go before anything else runs.
- **Opening the runtime on its own explains itself.** Started without an app, `QuillVilleRuntime.exe` now says in a plain message box that it is the engine the QuillVille apps run on, not an app, and to start Quill Radio from its own Start Menu shortcut. It used to print a line to a console nobody could see, or crash.
- **A crash at start leaves something support can read.** If the runtime ever meets an error it cannot handle while starting an app, it saves the details to a text file under `%LOCALAPPDATA%\QuillVille\Runtime\crash-reports` instead of a traceback box. Send that file to support@community-access.org and a person can see exactly what happened.
- **Start with Windows starts Quill Radio.** Every build since the move to the shared runtime wrote the Windows Run entry as the bare `QuillVilleRuntime.exe`, with nothing to say which app to run, so each sign-in showed the runtime's message (or, before this release, its crash) and no radio. The entry now starts Quill Radio through its own `QuillRadio.exe`, which keeps working when a future runtime update moves the runtime to a new folder.
- **The recording wake starts Quill Radio.** When you schedule a recording and allow Quill Radio to wake the computer, it registers a Windows task that starts the app at the right moment. 3.0.0 put the whole command line where Task Scheduler expects the path of one program, so the task named a file that did not exist and the computer woke to nothing. The program and its arguments now go in their own places, and the wake starts Quill Radio in time to record.
- **Entries already on your computer are repaired.** Fixing the command alone would have left 3.0.0's entries broken until you happened to turn the setting off and on again. So each time Quill Radio opens it checks, in the background and without delaying the launch: a Start with Windows entry that exists and is stale is rewritten, and a recording wake that is enabled, still ahead and stale is registered again for the same moment. Nothing is created, nothing is touched in a portable copy or in Safe Mode, and a locked-down registry costs only the repair, never the launch.
- **The bundled mpv engine is found however Quill Radio is started.** Pin Quill Radio to the taskbar while it is running and Windows can pin the runtime itself rather than the app's launcher. Started that way, 3.0.0 never learned where its own folder was, reported "mpv engine not available" and fell back to Windows Media (classic), which cannot rewind live radio, boost volume or choose an output device. mpv is now looked for beside the runtime as well, so the full engine is there from every starting point.
- **ffmpeg is found the same way**, so recording and conversion work however the app was opened.
- **Opening another QuillVille app from the Apps menu starts it.** The apps share one runtime, so a sibling is the same runtime started with a different app. 3.0.0 looked for a separate program file beside the runtime, which does not exist.
- **Repair YouTube Support works in the copy you actually have.** It used to install the new yt-dlp with pip, and neither the shared runtime nor the portable copy carries pip, so the repair failed in exactly the places it was needed. It now reads the newest release from the Python Package Index, downloads it, checks it against the SHA-256 checksum the index publishes before using it, and unpacks only yt-dlp itself (plus a matching yt-dlp-ejs when the new yt-dlp needs one).
- **"Already up to date" is an answer, not an error.** When the built-in YouTube helper is already the newest, Repair YouTube Support says so in an information message rather than reporting a failure.
- **A repaired YouTube helper never outlives its welcome.** A copy fetched by Repair YouTube Support is used only while it is newer than the one built into Quill Radio, so installing a later Quill Radio never leaves you running an older helper.
- **A portable copy with missing files says so.** A portable launcher never offers to download the runtime. If `pythonw.exe` and the files beside it are missing, it says the copy is incomplete and suggests unpacking the whole zip again, keeping every file together, or checking whether antivirus quarantined part of it.
- **Tab leaves the favorite stations list.** In the main window, Tab on the favorites list stayed on the list while Shift+Tab left it, so the only way forward was the long way round. The list sits in the main window's swappable middle (the part that can also show Browse, Search, Recordings or the Player), and a Tab leaving that middle named the wrong window, so it came straight back in. Tab now goes on to Mute, then Volume, then the now-playing line and back to your favorites; Shift+Tab walks the same circle the other way, and whichever view the main window shows is entered at its first control going forward and its last going back.
- **The installer's checkboxes tell a screen reader their state.** Create a desktop icon and Launch Quill Radio were drawn as a custom list that screen readers announced as "not checked" whatever their state. They are now native Windows checkboxes, on a Select Additional Tasks page and on the Finished page. Both still start unchecked, and a silent install launches nothing.
- **An old desktop icon is replaced, not kept.** Installers before 3.0 pointed the desktop icon straight at the runtime, skipping the app's launcher and landing on the same Windows Media fallback. When the installer finds a Quill Radio desktop icon, it checks the Create a desktop icon box for you, removes the old icon and writes a new one that starts Quill Radio properly. Uncheck the box if you would rather have no desktop icon at all.

### Changed

- **Everything is bundled; nothing downloads on first use.** Both downloads now carry Deno 2.9.7, the JavaScript engine yt-dlp uses to answer YouTube's signature and "n" challenges, with its SHA-256 checksum pinned at build time, and yt-dlp-ejs 0.8.0, the scripts it runs. Without them some YouTube formats went missing or played throttled. The scripts come only from the bundled package: yt-dlp never fetches code from npm or GitHub, and Deno on your PATH is never used, only the copy Quill Radio shipped and verified.
- **The media tools install in every order.** If another QuillVille app put the shared runtime on your computer first, the Quill Radio installer still adds Deno and the OptiLab Core adapter, so Exact OptiLab processing and YouTube playback do not depend on which app you installed first.
- **Get became Repair.** Help > Get FFmpeg... is now **Help > Repair FFmpeg...** (Ctrl+Alt+F), Help > Get mpv Playback Engine... is now **Help > Repair mpv Playback Engine...** (Ctrl+Alt+M), and Station > Update YouTube Support... is now **Station > Repair YouTube Support...** (Ctrl+Alt+Y). In Audio Health (Ctrl+Alt+Shift+M) the buttons are **Repair FFmpeg...** (Alt+P) and **Repair mpv...** (Alt+M). The keys are unchanged. Every message that used to send you to a Get item now names the Repair item.
- **Version 3.0.1** everywhere: the app, the installer, the About box, the support and suggestion emails, the user guide, the tutorials, the website and these notes.

## [3.0.0] - 2026-09-26

### 3.0 in brief

- **Two downloads.** `Quill-Radio-Setup-Shared-3.0.0.exe` (the installer, recommended) and `Quill-Radio-Portable-3.0.0.zip` (unpack anywhere). A portable copy writes nothing to the computer it runs on. Both are at <https://github.com/Community-Access/quill/releases/tag/quill-radio-v3.0.0>.
- **Browse Stations (Ctrl+B) is a place, not a list.** One tree holds radio stations, radio reading services, podcasts, audiobook libraries, Television (iptv.org) and YouTube, and the Station Catalog keeps the whole station directory on your computer, so search still answers when a directory is down.
- **Live radio can be rewound, not paused.** Rewind 30 Seconds (Ctrl+Shift+Left) and Back to Live (Ctrl+Shift+L) work on a live station. Pause / Resume (Ctrl+Space) is for podcasts, recordings and files, and is dimmed with a reason on a live station.
- **Every big surface is its own window.** Browse, Search, the player, Recordings and the rest sit side by side; Ctrl+Tab moves between them, and Go To (Ctrl+G) opens a numbered list of every place in the app.
- **Help that answers where you are.** F1 explains any window and the control you are on; Help > Tutorials... (Ctrl+Alt+F1) teaches the app in 41 lessons; every menu item shows its key; the Command Palette (Ctrl+Shift+P) finds any command by name.
- **Podcasts with no account, and video you can use.** Keyless podcast search and subscriptions, transcripts with timings, chapters, captions, described audio and a Video window.
- **Recording you can trust.** Record Now (Ctrl+R), Schedule Recording (Ctrl+Shift+S) and Recordings (Ctrl+Shift+R), with interrupted recordings offered back at the next launch.
- **Your favorites, one key away.** Alt+1 through Alt+0 play your first ten favorites without opening anything, and like every key they can be changed in Help > Keyboard Shortcuts... (Ctrl+Alt+K).
- **Updates and support like QUILL Lite.** Help > Check for Updates... (Ctrl+Alt+U) shows what is new and offers the matching download; Help > Get Help from Support... (Ctrl+Alt+F2) writes to a person at Community Access.

### Final release changes (2026-09-26)

- **Two downloads, not four.** The installer, `Quill-Radio-Setup-Shared-3.0.0.exe`, is the one most people want: it installs the shared QuillVille Runtime if it is not already there, then the app, with a Start Menu entry and an uninstaller. The portable zip, `Quill-Radio-Portable-3.0.0.zip`, is self-contained and unpacks anywhere, a USB stick included. The thin "Lite" installer and the Companion zip are retired, for the reasons QUILL Lite retired them: the Companion zip installed nothing and ran on whatever runtime was already on the machine, which could be older than the app and could not repair itself; the thin installer saved download size by adding a first-launch runtime download and a network dependency. If you have either, you lose nothing -- the installer upgrades a thin install in place, and Check for Updates on a Companion copy offers you the installer.
- **A new portable copy offers an earlier copy's favorites.** Quill Radio 2.x kept its data in the computer's profile even when run from the portable zip. On first launch, a 3.0 portable copy with no favorites of its own asks once whether to copy the earlier copy's favorites, settings, recording schedule and reminders into itself. The earlier copy is only read.
- **A portable copy writes nothing to the computer it runs on.** Settings, favorites, history and everything else live in the `data` folder beside `QuillRadio.exe`, from the very first launch, with no setting to find first. Delete that folder and the copy becomes an ordinary one that uses this computer's profile.
- **Check for Updates works exactly as QUILL Lite's.** **Help > Check for Updates... (Ctrl+Alt+U)** asks only whether you are running a portable copy, and offers the matching one of the two downloads. The Update Available window shows the release's What's New notes in a read-only box that focus lands on, with **Update** (the default, Enter) and **Close** (Escape). A check you ask for that finds nothing says "You are up to date" in a dialog. The quiet once-a-day check at launch speaks only when an update exists, and can be turned off in **Preferences (Ctrl+,)**.

- **The last key and behaviour fixes**, each with a test:
  - **Stop is Ctrl+.** in every window, the main window included. It no longer shares Ctrl+Alt+P with Connect to Spotify.
  - **Alt+1 through Alt+0 quick play and Mute on Ctrl+Shift+O now work in the main window.** The first-run screen had always taught Alt+1; now it is true.
  - **Update Radio Reading Services is Ctrl+Alt+F10, and Ask the Audio Description Project is Ctrl+Alt+8.** Their old keys were swallowed by the system-wide show/hide hotkeys.
  - **Every "Browse Stations" opens the Browse tree.** The Command Palette, the tray menu, the status bar and the first-run screen had been opening Search Stations.
  - **Upcoming (Ctrl+Alt+Shift+F) lists your scheduled recordings**, and its Go There button works.
  - **Import Stations reads M3U, M3U8, PLS, XSPF and ASX**, not only M3U.
  - **Restore from Backup and Clear Song History default to the safe button**, so pressing Enter destroys nothing.
  - **The Resume Recording window and the close confirmation no longer crash as they open.** A new Preferences row, **Interrupted recordings at launch** (Ask each time, Always resume them, Never resume them), undoes "Don't ask me again".
  - **Station > Quick Actions... (Ctrl+Alt+Q) orders only the right-click menu** of a station row and a Browse folder row. It no longer promises Enter or Ctrl+1 to Ctrl+9 behaviour it never had, and the recording list, which nothing read, is gone.
  - **Keymap Diagnostics in Quill Radio no longer lists QUILL's commands as orphans**, so Heal no longer deletes your QUILL key changes.
  - **Escape in the embedded player no longer closes the whole app**, and the first-run tip no longer says live radio can be paused.
- **All feedback goes to support@community-access.org, and none of it to GitHub.** **Suggest a Station or Podcast (Ctrl+Alt+9)** now works exactly like **Get Help from Support (Ctrl+Alt+F2)**: fill in the form, press Send Suggestion, and your own mail program opens with the suggestion written to support@community-access.org -- press Send there. You hear "Your mail program has opened with your suggestion written. Press Send there." With no mail program, the whole suggestion goes on your clipboard with the address to write to. It used to become a public GitHub issue; now a person at Community Access reads it and can answer you. Duplicates and a missing address are still caught before anything is written. Quill Radio no longer carries a GitHub token of any kind, so a release build no longer needs one (`-TokenFile` and `-SkipToken` are gone from `scripts/build_release.ps1`).
- **One release-notes document instead of two.** Help > Release Notes (Shift+F1) opens `docs/release-notes-3.0.md`; the separate in-depth companion is retired.

### Tutorials that watch you use the app (2026-08-28)

- **Help > Tutorials... (Ctrl+Alt+F1)** -- more than thirty guided tutorials,
  in six tracks from "you have never opened this app" to "you have relied on it
  for a month". Every feature Quill Radio has is covered by one of them.

- **A step names a command, not a key.** The key is rendered when the step is
  drawn, from your own keymap -- so rebind something and the tutorial says your
  key. The same reason the Keyboard Shortcuts Sheet is built by walking the
  live menu bar: a second list of keys is a list that is wrong by the next
  release.

- **Try it runs the step for you**, exactly as its key would, so a lesson can
  open Browse Stations and then talk you through what you are standing in.

- **Follow me notices when you have done it.** The lesson watches the app once
  a second and watches *state*, never keystrokes -- so pressing the key, using
  the menu, the status bar or the palette all count. When it sees the change it
  says what it saw ("Done: something is playing now.") and reads the next step.
  Nothing is graded, nothing is blocked, and every step still has Next.

- **It is a peer window**, so you can leave it open, Ctrl+Tab into the app, do
  the step there, and hear the lesson move on behind you. Your place in each
  lesson is kept; finishing one is remembered separately from where you are in
  it, and Forget my progress clears the lot and touches nothing else.

- **Typing "here" in the filter** narrows the contents to the tutorials about
  the window you came from, and the window says how many those are as it opens.

- **The tutorial book is generated from the same lessons** the window teaches
  from (`docs/tutorials.md`, GATE-TUTDOC), so the document and the app cannot
  drift. The document states the shipped keys; only the window can know yours.

- **Product Requirements... moved from Ctrl+Alt+F1 to Alt+Shift+F1** to make
  room, on this menu's own rule: the F1 family is ordered by how often somebody
  reaches for a door, and a new listener reaches for a tutorial far more often
  than anybody reaches for the PRD. Ctrl+Alt+Shift+F1 was not available -- it
  is a QuillVille launcher key.

### The main window learns to pause (2026-08-25)

- **Playback > Pause / Resume, on Ctrl+Space.** The main window could not pause
  anything. Its Playback menu carried one transport row -- Play/Stop on Ctrl+P
  -- wired to the button handler, which *stops*: so pressing Ctrl+P there ended
  a recording, a downloaded file or a finished video, where the very same key
  in every other window of the app paused it. One key, two meanings, decided by
  which window happened to have focus.

- **Play/Stop keeps Ctrl+P and keeps doing exactly what it did.** Moving it
  would have changed what that key does for anybody who has been pressing it
  since 1.0, and a fix that rewrites muscle memory is not a fix. Pause is a
  second row directly beneath it -- they are the two halves of one question --
  and it is dimmed with a reason on a live station, which cannot be paused.

- Ctrl+Space because it is what a media player has meant by pause for as long
  as there have been media players, and because this menu bar had almost
  nothing left: every Ctrl+Shift letter is spoken for and Ctrl+Alt has one.

### The schedule's Play button, and whose clock its times are on (2026-08-25)

- **Play now becomes Stop on the ACB Media Schedule.** It did not, and there
  were three reasons at once: the window asked whether the stream was
  *running*, which excludes the second or two it spends connecting; the Play
  verb re-faced the window only in its stop branch, so nothing re-read the
  label after starting anything; and nothing re-read it when connecting turned
  into playing either, because that arrives on a background thread. Any one of
  those left alone would still have left the button reading Play for the whole
  broadcast. It now asks the same "on the air, or on its way to it" question
  every other Play button in the app asks, re-faces after every verb, and
  follows a stream that starts, stalls, reconnects or dies on its own.

- **The schedule says which clock its times are on.** ACB publishes in US
  Central and the window converts to yours, which is right and was invisible:
  a bare "7:00 AM" gives no way to tell a correct conversion from a missing
  one. The summary line now reads "Times are shown in US Mountain Standard
  Time. ACB publishes in US Central time." -- and says nothing at all to a
  reader whose clock already matches Central, because there it would be a
  sentence read out on every reload for nothing. It matters most where the gap
  *moves*: Arizona keeps MST all year, so it is two hours behind Central in
  summer and one in winter, and nobody should have to do that arithmetic to
  trust the window.

### A message box hands you back where you were (2026-08-25)

- **Show Notes on the ACB Media Schedule left focus somewhere you did not put
  it.** Pressing OK on the description put you back on the main window while
  the schedule was still open in front of you. Windows returns focus to a
  message box's *parent* when it closes, and Quill Radio was naming the main
  window as the parent of every box -- including the ones raised from inside a
  dialog. Nothing crashed and nothing was announced, which is exactly what made
  it hard to describe: the focus had simply gone somewhere nobody asked it to.

- **The fix is not one message box.** Every dialog in the app is opened through
  one place, so that place now remembers what is on screen and every message
  box asks it. That corrects the ones that were already wrong, and it means a
  dialog added later gets the right answer without anybody having to know the
  rule exists. Three other windows that open a picker or a prompt of their own
  -- the output-device chooser, the playlist export file dialog and the YouTube
  playlist prompt -- were naming the main window the same way; they are correct
  from wherever they are opened now, rather than only from the main menu.

### One button that starts and ends, one that pauses (2026-08-25)

- **Play becomes Stop, everywhere it appears.** The player, the tray menu and
  the status-bar menu each carried a Play/Pause control *and* a Stop control
  side by side -- and on a live station one of them was always wrong, because a
  live stream cannot be paused. There is now one control that starts what is
  selected and ends what is on: it says **Play** when nothing is playing and
  **Stop** when something is, live or recorded. Alt+P presses it in both
  states, so the key does not move when the label does. This is the same rule
  the ACB Media Schedule window has used since it grew a Play button.

- **Pause is its own control, for the content that has one.** A podcast, a
  recording, a downloaded or a local file can be held where it is and picked up
  there: **Pause**, then **Resume**, Alt+S in both states. On a live station it
  is present and dimmed and says why -- "live radio is going out now, so there
  is nothing to pause -- Stop ends it" -- rather than disappearing, because a
  control that comes and goes moves every control after it.

- **The tray menu had three transport rows for one player.** Play / Pause,
  Stop, and then a third Play-or-Stop row from the shared status-bar block. It
  now offers the same two the rest of the app does.

- No keys changed. Ctrl+P is still play/pause and Ctrl+. is still stop, in both
  Quill Radio and QUILL Cast; what changed is which of them a *control* offers.

### Edit sits where Windows keeps it, and Community stops claiming a key (2026-08-25)

- **The Edit menu moved to just after Station.** It was being inserted wherever
  the menu bar happened to have got to, which put it between Community and
  QuillVille -- somewhere no Windows application has ever kept Edit, and a menu
  found by counting Alt+Right presses is a menu whose position is the whole of
  how it is found. The front of the bar now reads Station, Edit, View. QUILL
  Cast's Edit menu moved to the same place for the same reason.

- **The Community menu no longer advertises Ctrl+Alt+A.** That chord is
  Bookmark This Moment; the menu had been carrying it in its title since it was
  the Audio Description Project menu. Alt+C opens Community, as it always did,
  and no other menu on the bar puts a chord in its title.

### The main window shows what you chose (2026-08-24)

- **View > Main Window Shows** (Ctrl+Shift+1 to Ctrl+Shift+5, or Preferences):
  the main window's middle is now your Favorites, Browse Stations, Search
  Stations, Radio Recordings or the Player -- and the menu bar, the now-playing
  line, Mute and Volume, and the status bar stay exactly where they are around
  it. The old "open this window at startup" opened your choice as a *second*
  window over the main one, so you got two windows before pressing anything and
  the menu bar was on the one you did not want. If you had it set to Browse,
  your main window now opens showing Browse, and nothing else opens by itself.

- Everything is still its own window on demand. Ctrl+B is still Browse; the
  difference is that pressing it while Browse *is* your main window takes you
  there instead of opening a second copy on top of it. The switch is immediate,
  it is remembered, and a view you have already visited keeps its state.

### The schedule is a list, and the palette shows its keys (2026-08-24)

- **The ACB Media Schedule is one list, not a week.** It was a Sunday-to-Saturday
  calendar, and arrowing to today showed nothing -- because **ACB publishes a
  fortnight of listings at a time and then stops**, so most weeks have nothing
  posted in them at all. Shown as a calendar that read as an app with no data.
  It is now every published programme in one list, oldest first, each row
  carrying its own date, time, programme and channel, opening on the next thing
  still to come. A **Date** picker offering only the dates that actually have
  programmes replaces Previous/Next Week, and the Search and Channel filters
  are unchanged.

- **The line above the list always says how far the published schedule runs**,
  and says plainly when that is already behind us: "Nothing is published for
  today or later -- ACB last posted a schedule through 15 August." The
  difference between "no data yet" and "broken" is not something a listener
  should have to work out.

- **An unpublished month falls back to the published one.** On the 1st of a
  month ACB has not posted yet, the window shows last month's listings rather
  than nothing -- with the same line above it saying what they are, so an older
  schedule is never presented as a current one.

- **Programme titles read as words again.** ACB's feed arrives double-encoded,
  so a curly apostrophe was reaching screen readers as "ampersand hash eight two
  one seven semicolon" in the middle of a title.

- **Play in the schedule is a toggle.** Pressing it on the channel you are
  already listening to now stops it, instead of tearing the stream down and
  restarting the same audio; the button and the context menu both read **Stop**
  when that is what they will do.

- **Rows no longer all say "finished".** With a fortnight published and then
  nothing, that marker was on every row in the window and told you nothing the
  date had not. "on now" stays.

- **Each row shows both times** -- "Tuesday 4 August, 8:00 AM to 9:30 AM, ..." --
  and the summary line above the list is now a read-only edit field, so you can
  tab to it and arrow through it rather than having one chance to hear it.

- **The schedule moved to the Community menu**, beside ACB Community Events,
  where somebody looking for either now finds both. Same three items, same keys:
  ACB Media Schedule (Ctrl+Shift+N), What Is On Now (Ctrl+Alt+H), Upcoming
  (Ctrl+Alt+Shift+F). Station had passed twenty items.

- **The Command Palette shows and speaks each command's keystroke.** It showed
  none at all in Quill Radio, Cast, Weather, Studio, Beacon and Inkwell: a
  command only carries a key if whoever registered it passed one, and the
  companion apps keep theirs in the keymap the menus are built from. The palette
  now reads the keymap, which also means a shortcut you rebind reaches it.

### Undo, Recent Problems, quiet hours, and a setup that travels (2026-08-24)

Eight things Quill Radio owed a listener and was quietly not paying. Most are
shared with QUILL Cast -- one store, one window, one wording -- so setting
them here sets them there.

- **Ctrl+Z takes back the last destructive thing you did.** Unsubscribe,
  Remove All Downloads, Delete Recording, Mark All as Played -- one step, and
  it says what came back before and after ("Undid Unsubscribe. Brought back
  The Daily, with 412 episodes and 3 downloaded files"). The alternative we
  deliberately did not take was a confirmation prompt on every verb: it costs
  a keystroke and a sentence on all nine hundred occasions you meant it, and
  it still cannot help the one time your cursor was on the wrong row.
  **Deleted files genuinely come back** -- a file Quill Radio removes on your
  behalf is moved aside rather than unlinked, so undoing a Delete Recording
  restores the recording and not merely its name. It is one step, not a stack;
  and where something cannot come back (a private feed's stored password is
  deleted deliberately) the offer says so in the same breath. Every undoable
  verb ends its announcement with "Ctrl+Z undoes this", because an undo you do
  not know about is not an undo.

- **Recent Problems (Help, Ctrl+Alt+Shift+P).** Feeds that failed, downloads
  that died, streams that dropped and could not be reconnected -- each with
  its reason, its time, and a Retry. Announcements are transient by design,
  which is right until the sentence you needed went past while you were in
  another window or asleep; that was the single place this app was not
  screen-reader-first, because a sighted listener still had a list to scroll
  back through. A feed failing on each of six checks reads as one row with a
  fresh time, but a *different* reason gets its own row. Copy All is for a bug
  report: it carries addresses and error messages, never passwords. Nothing
  leaves this computer.

- **Quiet hours (Help, Ctrl+Alt+Shift+Z).** A window -- 22:00 to 07:00 by
  default, crossing midnight -- in which Quill Radio stops speaking *on its
  own*: check ticks, new-episode notices. Feeds are still checked and
  recordings still record; only the announcements wait. **Anything you press a
  key for still answers**, which is the line the whole feature is built around
  and why each announcement had to opt in by name rather than everything being
  switched off at one point. Failures always speak. One override: reminders
  can be let through. Shared with the rest of the family, so you set it once.

- **Move your setup to another machine (Help, Ctrl+Alt+Shift+X / +N).** One
  file carrying your favorite stations and their folders, your saved places,
  your settings, your Go To order, your own servers, your scheduled recordings
  and recording settings, your YouTube rows and channels, your bookmarks and
  any keys you rebound. OPML moved your podcast subscriptions and nothing else
  -- the part that was easy to standardise. The file is an ordinary ZIP with a
  readable manifest over a **declared list** of files rather than a sweep of
  the data folder, **passwords are not in it** (said before it acts), and
  importing **replaces** rather than merges, which it also says first.

- **Your place follows you into QUILL Cast, and back.** Both apps can play the
  same subscribed episode; until now half an episode heard here reached Cast
  at Cast's next launch, and nothing came back the other way. They now share
  one place per episode on this machine, written **when you pause** as well as
  when you stop -- Quill Radio never wrote a position on pause at all, so its
  report was always from whenever you last pressed Stop. The **later** decision
  wins, not the furthest through the episode: somebody who skipped to the outro
  and went back to the middle has decided the middle is where they are. The
  cross-app jump is explained out loud; resuming inside this app stays silent,
  because that is ordinary and does not need narrating.

- **Skip Silence (Playback, Ctrl+Shift+9), and a speed that sticks.** Two
  things the engine could always do and Quill Radio never offered outside
  podcasts. Skip Silence shortens long pauses in a recording, a YouTube row or
  a podcast episode, applied to what is already playing with no interruption;
  on live radio it says plainly that it will do nothing rather than appearing
  to work. And Play Faster on a recording is now remembered for recordings, on
  a YouTube row for YouTube rows -- per kind, because "1.5x for recordings"
  means every recording.

- **A dimmed menu item says why it is dimmed.** This app dims a great deal on
  purpose -- Mark All as Played with nothing unheard is a *state* of a verb
  that row owns, and an item that vanished would read as the feature coming
  and going -- but a screen reader says "dimmed" and stops. Each now carries
  its reason ("Remove All Downloads: nothing is downloaded for this show"), on
  the item, on the Quick Action keys, and in the command palette instead of a
  bare "(unavailable)".

- **Add to Favorites stopped lying, and Download All learned to count.** The
  favorites store answered the same thing whether or not it had added
  anything, so adding a station you already had announced success over nothing
  happening; it now names what you have and moves the cursor to it. Download
  All queued the lot and said whatever the queue said next -- a folder of
  forty chapters with thirty-nine already on disk reported the same as forty
  new ones. It now says eligible / started / skipped, which required teaching
  it for the first time how to tell whether a row was already here.

### Find an episode inside one show (2026-08-24)

**Find in this folder** (Ctrl+F) now matches a row's **description** as well
as its name. On a podcast show's branch that is episode search: the episodes
are the rows, and their show notes are searched with them -- which is what a
show that numbers its episodes and puts the subject in the notes needs, and
which a title-only search could never help with. The search stays scoped to
the folder you are in and bounded, and it already said how many matched.

### The Station Catalog: the whole directory, on your computer

- **Browsing answers locally, instantly.** The full working-station directory -- 62,000+ stations plus SomaFM and the Project Gutenberg audio shelf -- ships inside the app as a compressed seed (~7.5 MB, built fresh each release with a hard 10 MB gate) and lives in an indexed local store (`quill/core/radio/catalog/`). By Country, By Language, By Genre, By Quality and the seeded shelf answer in under a millisecond, offline included, and every folder announces its station count -- an upgrade the live path could never afford. (LibriVox stays live in v1: its 194,501 chapter rows measured 60 MB against the whole 10 MB budget; seeding it behind a compact section format is the named follow-up.) Find Stations gains an instant local lane; live directories layer in behind it, and an outage costs live-only rows, never the search.
- **It stays fresh three ways, each switchable off**: a startup check (skipped when fresh), a staggered background refresh (default every 24 hours; 6 hours to 2 days or Manually only), and Station > Update Station Catalog with a spoken summary. Refresh rules with measurements behind them: an empty answer from a previously populated source is an outage, not truth (learned from Xiph's flapping backend); vanished stations are hidden at once but purged only after 14 days; an unchanged dump writes nothing; a hidden browse source is never refreshed (off means never contacted).
- **The cached-versus-live boundary is visible, not buried.** View > Station Catalog Status names every source, whether it is stored, how fresh it is, and *why* the live-only ones (TuneIn, iHeart, Apple, Internet Archive, the music charts) are live-only -- terms and scale, stated plainly. The browse details panel says per branch "Answers from your catalog, updated 2 hours ago" or "Asks the internet each time; nothing is stored." Offline browsing announces itself once per session, then gets out of the way.
- **Rankings stay honest**: Popular/Trending are live-first, and the catalog's vote-snapshot fallback labels every row "as of \<age\>".
- **Your stations are structurally safe**: favorites, custom stations, My Servers and YouTube channels live in their own files, no catalog code path touches them, and a byte-identity test proves a full catalog rebuild leaves them untouched. The catalog is derived data -- deletable and rebuildable from the shipped seed at any time (a Status-view button).
- **Engineering shape**: SQLite + FTS5 generations behind an atomically-replaced pointer file (`os.replace` over an open database fails on Windows -- measured, and designed around); per-page refresh parsing (whole-dump loading measured 217 MB; pages cap it in the tens); merge refuses URL-only matches (7,135 stream URLs are shared by distinct stations within Radio Browser alone). Full design, measurements and decision log: `docs/prd.md`, Section 11.

### Updating offers you the right download

Reported twice, and it took a third look to find why. **An update used to hand you the wrong download.** If you installed Quill Radio the normal way, Check for Updates offered you the *portable zip* -- not the installer you were running. That is what "what was downloaded was the portable version rather than the full installer" meant, and the earlier attempt at a fix missed the real cause.

Three separate faults, all of them now closed:

- **Everyone on the installer was being read as portable.** The app decided by looking for an uninstaller next to the running program -- but on the shared QuillVille Runtime the running program lives in your AppData folder, where no uninstaller ever sits. So every installed listener looked portable, and got offered the portable zip forever.
- **A release publishes four downloads, and the choice was made by file extension.** Full installer, thin "Lite" installer, portable zip, Companion zip -- all narrowed to "the first .exe" or "a .zip". So a full-edition user could be handed the 2.6 MB thin setup, and a Companion user an .exe that cannot install their copy at all. The final 3.0.0 release closes this for good by publishing only two downloads, so the only question left is "portable, or not" (see Final release changes above).
- **A copy installed over an existing one looked portable too**, because the check knew only the name `unins000` and Windows installers number them `unins001`, `unins002` as they accumulate.

Two more upgrade fixes ride along, and the first is the one that mattered most: **a fresh install could not start at all.** The program that launches Quill Radio looked for its Python engine in one folder while the installer put it in another, so a clean install answered "Quill Radio could not find a Python runtime" and closed. Both sides now agree, and a build check keeps them agreeing. The second: **an update actually replaces the program code** -- previously an update onto a machine that already had the same Python version skipped the copy entirely and reported success while leaving the old app in place.

### The surface got smaller, and the app got easier to move around

Four changes with one rationale: what belongs in front of you, and what belongs one key away. `player_panel.py` had already argued the point when the player was given no window of its own -- *"an always-open player is mostly furniture"* -- and the main window was still an always-open player.

- **The main window is a favorites list you play from.** It is now the now-playing line, the favorites tree, **Mute** and Volume: five stops instead of eight or nine, and the same shape as the Browse window. Play/Stop, Add to Favorites, Record, the chapter buttons and Browse Stations left the row -- each keeps its menu item and its key, and the first-run flow already offers Browse Stations on two of its three screens, so nobody new depended on that button.
- **Mute arrives on the main window**, matching Browse exactly: the same control, the same label, the same Ctrl+M. The main window was the one surface in the app without it, so the same listener met two different answers to "how do I mute this?" depending on which window they were standing in. It follows the state as well as setting it.
- **The now-playing line can be read.** A `StaticText` cannot take focus, so the one line carrying the station, the track and what the player is doing could not be arrowed through, reviewed word by word, or copied -- and it is exactly the text somebody wants to go over slowly. It is a read-only field now, carrying up to three lines rather than one sentence, and it is **never rewritten while you are reading it**: an update that arrives while it has focus waits until you leave. Elapsed position is deliberately absent, because it changes every second; **Ctrl+Shift+W** answers that on demand.
- **Saving the station that is playing has a key at last.** It existed only as a button, with no menu item and no shortcut, so removing the button would have removed the ability. It is now **Station > Add Playing Station to Favorites (Ctrl+Shift+F)** and a button in the summoned player. It could not simply move to the favorites tree's context menu: the station it acts on is usually one you found in Browse, which is exactly the station that is not in the tree.
- **One menu of 39 items became three.** Playback (17) is the transport, speed, chapters and timers; **Audio** (11) is volume, output device, enhancements and described audio; **Video** (8) is the picture. The count is worth stating because the reason for it was invisible: the video and chapter items were never a submenu -- they were appended flat into Playback. **No keyboard shortcut changed.** Chapters and Transcript stayed with Playback, because a recording and a podcast episode have chapters too; described audio is an **Audio** item, because for a blind listener that is the main track rather than an extra bolted onto video. Video is always present and greyed out when there is nothing to show, because a menu that comes and goes changes the shape of a menu bar you navigate by position. Listening Statistics moved to View, where the other reports are.
- **Go To (Ctrl+G): one key for every place in the app.** Almost every destination already had a shortcut -- that was eight chords to remember, which was the actual cost. Ctrl+G opens a numbered list of places, open or not, and **the numbering does not move**: Recordings is 4 today and 4 next year. (Ctrl+1..9 cannot do this: it lists windows that are *open*, in the order they opened, so it renumbers constantly and cannot reach anything closed.) Ten positions, 1 to 9 then 0. Each row shows its own key, so the list teaches you out of needing it. **The list is yours** -- Go To Settings chooses what is in it and in what order, in the same two-list window Choose Columns uses, and a place added in a later release waits in the pool rather than renumbering what you have learned.
- **Recordings moved to Ctrl+Shift+R**, because Go To took Ctrl+G. Restore from Backup moved to Ctrl+Alt+Shift+W to make room: frequency wins the shorter chord, and nobody restores a backup by muscle memory. Ctrl+R stays Record Now.
- **Open Browse Stations at startup** is a new checkbox in Preferences, off by default. It opens Browse *over* the main window, never instead of it, so closing Browse leaves you somewhere real rather than nowhere.

### The playback engine can be installed in any order, and fetched when it isn't

Quill Radio plays through **mpv**. Without it the app falls back to Windows Media and quietly loses live rewind, output-device choice, Volume Boost, Sound Enhancements without a relay, track titles from the stream, stall detection, and every Ogg Vorbis, Opus and HLS station. Two separate faults could leave a listener there, and neither announced itself.

- **Installing your apps in the wrong order used to cost you the engine.** ffmpeg and libmpv are 306 MB, so they are not built into the shared QuillVille Runtime -- four of the seven apps never call them, and Quill Weather's installer was once 191 MB to read out a forecast. Each media app contributes the tools it needs instead. But those tools were being installed by the *same* line as the runtime, which is skipped when a newer sibling app has already put a runtime there. So installing QUILL Cast (which needs ffmpeg only) and *then* Quill Radio skipped Radio's whole payload: libmpv never landed. The tools are now laid down unconditionally, so a machine ends up with the union of what its apps need, whoever installed first -- and an app that declares no media tools no longer risks packing 306 MB another app's build happened to leave behind.
- **Reinstalling could not fix it, though the app said it would.** The reinstall hit the same skip. It works now, which is what makes the advice true rather than merely reassuring.
- **Help > Get mpv Playback Engine... (Ctrl+Alt+M)** downloads it, for the case where reinstalling is not the answer at all. It is the same SHA-256-pinned pack the build itself uses -- it has been sitting on QUILL's own release the entire time with no route from the running app to it -- and it arrives with mpv's GPL texts and corresponding-source offer, because those are part of shipping it, not extras.
- **Audio Health gained a Get mpv button** beside Get FFmpeg, each enabled only when it would actually do something, and the mpv row now names the download instead of telling you to reinstall.

### Press F1 anywhere, and it answers

QUILL's editor has always answered F1 with context help; Quill Radio now gives the same answer everywhere (2026-08-23, requested directly: *"every control and every surface having great help when F1 is pressed"*).

- **F1 on any control, in any window, opens a help window with two parts read in one pass**: what the window you are standing in is for, then what the control under focus does and how to drive its kind of control. The text sits in a read-only, multi-line field -- arrow through it, copy from it -- and Escape puts you back exactly where you were. It is the same help window QUILL's editor shows, so the two apps read identically.
- **Every window has an authored purpose paragraph** -- all thirty-plus surfaces, from the main window to the first-run screens to Jump to Time -- and **every control answers**: with its authored help where one is written (seventy-plus controls got one in this pass), with its own teaching sentence otherwise, and always with a role line ("A tree: Up and Down move between rows, Right expands...") so even a bare control teaches its keyboard.
- **The coverage is gated, not aspirational.** A build check (GATE-RADIO-HELP) fails on any new window whose title has no purpose paragraph and on any new control with no help and no reviewed classification -- so a feature cannot ship without its help. The F1 wiring itself is inherited: the dialog contract binds it on every window it shows, which is every window.
- **A quiet bug this surfaced**: `SetHelpText` -- used across the whole family -- stores nothing until a wx help provider is installed, and none ever was. Every help text ever written was silently dead; Quill Radio now installs the provider at startup, which turned them all on.
- **The keys settle into QUILL's convention**: F1 is context help, **Ctrl+F1** is the User Guide (was F1), Shift+F1 stays Release Notes, and the Product Requirements document moves to **Ctrl+Alt+F1**.

### Two keys that meant one thing and did another

- **Alt+F4 now exits -- full stop.** This took two rounds. First: while a station played, closing was protected, so Alt+F4 raised the Exit / Minimize to Tray / Cancel question -- whose default button was **Minimize**, so Alt+F4 then Enter tucked the window into the tray. Exit was moved to lead the row. Second, and the real fix: **playback should never have been protected at all.** A live stream is not work you can lose, so a dialog between you and the door bought nothing -- and under a screen reader that deferred dialog could fail to surface, leaving Alt+F4 apparently dead. Closing while a station plays now simply exits, like any media app. The one thing that still asks first is an **active recording**, because exiting stops the capture.
- **Ctrl+Shift+G works on the main window.** Go to Player was carried into the browse tree, the managers, the recordings list and the player itself -- every window except the main one, which is the window most people try it in first. It is now on the Playback menu with its key in the label, running the same dispatcher every other window runs.

### Every big surface is a real window now -- the player included

One report, five consequences (2026-08-23: *"the player is not showing... Browse should be its own window and not an overlay... you can control tab between them"*).

- **The player is a window of its own.** The summoned-panel design was clever and wrong: a modal panel cannot be Ctrl+Tabbed to, cannot sit beside Browse while you compare, and -- the bug that surfaced it -- a modal summoned from an accelerator under a screen reader's keyboard hook could silently fail to appear at all. (There was also a plain crash underneath: a missed required argument meant every summon died before the window existed. Both are fixed, and a test now constructs the player so neither can return.) **Ctrl+Shift+G opens the Player window, and if it is already open, brings it to the front.** It stands in the Window menu and the Ctrl+Tab rotation, its readout follows changes made anywhere, and Escape still puts you back where you came from. Inside QUILL, where there is no window family, the summoned panel remains.
- **Browse, Search, Manage Favorites and Schedule Recording are peer windows, not overlays.** They used to be owned by the main window, which on Windows glues them floating above it -- so Browse read as an overlay and the main window could never stand on its own. Each now has its own place in the taskbar and the Alt+Tab order. Closing the app closes the whole family; Send to Tray tucks the whole family away.
- **Recordings, Downloads, Song History and the Now Playing viewer joined them the same day** ("I want this everywhere"): each is a peer window with the shared &Window menu, Ctrl+Tab citizenship, and raise-if-open. The Now Playing / Station Details viewer is a snapshot, so opening a fresh one *replaces* the one on screen rather than stacking stale text. Inside QUILL all of these remain ordinary dialogs.
- **Ctrl+Tab actually works from every window.** The transport keys and the window-traversal keys were fighting over one accelerator table, and whichever installed last won -- so on exactly the surfaces with the transport installed, Ctrl+Tab, Ctrl+Shift+Tab and Ctrl+1..9 were silently dead. One table now carries both. (Manage Favorites and Search Stations had the opposite hole -- traversal but no transport -- also closed.)
- **Ctrl+Tab lands you on a control, never on a bare frame.** Moving to a window puts focus on the control you last used there -- the same row of the same list -- or on the window's main control (the favorites tree, say) on a first visit. A frame holding focus reads as nothing under a screen reader, and that is what "the focus doesn't land" was.
- **The Close buttons are gone from these windows.** A real window closes the way windows close -- **Escape, Ctrl+W, Ctrl+F4, Alt+F4, the titlebar** -- and a Close button on a window full of readouts kept getting read as one more action. The modal dialog shapes (inside QUILL) keep their Close buttons, as dialogs should.
- **The status bar leads with actions now.** It is a row of buttons, and a button whose label is a bare readout promises an action it does not perform -- "a button that says stopped" and "Favorites 1" were the reports. The bar is now **Play/Stop, Mute/Unmute, Volume, Record Now/Stop Recording (with the time left), Sleep timer, and the clock**: every action cell's label *is* the thing pressing it will do, and flips with the state. The now-playing readout came off the bar (the main window's own Now playing line and Ctrl+T already answer it), and so did the favorites count. Each cell carries a rich right-click menu -- Play offers your favorites and recent stations; the volume pair offers boost, the output device and Sound Enhancements; Record offers scheduling, the Recordings window and settings; Sleep timer offers the wake-up timer. And **Tab no longer detours through the bar**: F6 is the door in, exactly once. (An experiment rendering the cells as read-only text was tried and reverted the same day: under a screen reader the edit-field cells read worse than buttons.)

### Three things the windows were doing on their own

- **"Exited Browse Stations." obeyed nobody.** Opening a window checks whether you asked for spoken transition cues (Preferences: *Announce dialog transitions*, off by default); closing one did not, because the exit half was left to each window to say for itself -- and all nine of them said it unconditionally. One helper owns it now, so the two halves of one preference cannot disagree again, and a build check fails if a tenth window announces its own exit instead.
- **Choose the window that opens at launch, if any.** "Open Browse Stations at startup" was a checkbox, and a checkbox can only answer for one of the six windows there now: to have Search open instead you had to open it by hand every time while the checkbox went on offering you Browse. It is now a **choice** -- None, Browse Stations, Search Stations, Manage Favorites, Radio Recordings, or Player -- and **everything not chosen stays closed**. None is still the default, because an app that opens a window you did not ask for is an app you have to close a window to start using. If you had the box checked, you still get Browse.
- **Ctrl+Tab lands on a control again.** Focus was being set the instant the window was raised -- and on Windows, raising a window that was not already in front hands it the focus a moment *later*, overwriting what we had just done. So you arrived on a bare frame, which reads as silence. The same landing is now made a second time once the activation has settled.

### The Podcast Index, and a show you can look at before you commit to it

A new **Podcast Index** branch in Browse Stations, and the change behind it: Quill Radio now carries its own credential for the open podcast index, so this works out of the box with nothing to sign up for.

- **Every show opens into its episodes -- without subscribing to it.** This is the one thing no podcast surface here could do. A show was a name, and the only way to find out what it published was to subscribe and then go and read the list: a commitment made in order to ask a question. Now you open the show, arrow through its episodes, and play, favourite, download or read the transcript of any of them, exactly as you would anywhere else in the tree -- because they are ordinary rows. Subscribe if you like it. Or do not.
- **A row tells you what it is before you open it.** A show speaks its author, how many episodes it has and its categories -- and says plainly when the index can no longer read the feed, which is a thing worth knowing *before* subscribing to a show that will never publish again. An episode speaks its length and its date, in words.
- **Three ways in**: **Trending Now** (what is being talked about today, which nothing else in the tree could answer for podcasts), **By Category** (the index's own hundred-and-twelve-category taxonomy), and **Search the Podcast Index...**, answered inside the tree like every other search here.
- **Both podcast directories are now asked together.** Search for a Podcast, and Find Stations, ask Apple *and* the index -- which is how you find the independent, self-hosted and de-listed shows a store does not carry. A directory that fails does not fail the search; it is named in the status line.
- **Subscribing from an index row costs no lookup.** Its rows carry the feed itself, where an Apple row carries a store id that has to be resolved first -- so Subscribe is instant, and the show lands in QUILL Cast with its artwork and site already filled in.
- **Nothing depends on it.** Switch the branch off in Choose Browse Sources and podcasts work exactly as they did; Apple is still the keyless default everywhere. See the credit in Help > About: the Podcast Index is an open, independent directory, and this app is a guest there.

### A saved YouTube video is a video, not an address

Reported 2026-08-23: *"when you add a video by URL it doesn't show the name of the video in the app."* It showed the address -- and a `watch?v=iG9CE55wbtY` under a screen reader is eleven characters of random id, read one at a time, for a row whose whole job is to be recognised at a glance.

- **Adding a video now asks YouTube what it is.** The title becomes the row's name, the channel and the length are spoken after it ("Do schools kill creativity?, TED, 20 minutes 3 seconds"), and the video's own description goes into the details panel, where an address used to be the only thing on offer. The same is true of a saved playlist: it arrives with its real name and how many videos are in it. The lookup is the same request playing the link makes, it happens off the UI thread, and it is not allowed to lose your link: the row is saved *first* and described second, so a video whose details cannot be read is still saved, still plays, and simply keeps its address.
- **A row saved before this shipped names itself the first time you play it**, from the answer the resolve already returned. Nothing to re-add.
- **The three ways in are on the branch's menu, not only in its list.** Right-click (or Shift+F10) the YouTube branch and **Add a Channel...**, **Add a Playlist...** and **Add a Video...** are there, and right-clicking any one of those three rows now offers the other two. A feature that exists only as a row you have to arrow down to is a feature half the people looking for it miss.

### Playing a YouTube link asks the once, and says why when it cannot

- **A video that will not play now offers the repair, and finishes the job.** When a resolved YouTube address is refused -- the signature of a yt-dlp that has fallen behind -- Quill Radio asks, once per run, whether to download the current helper. Say yes and it installs it, tells you the version, and plays the video you were trying to play. (Station > Update YouTube Support does the same thing at any time, and now it *answers in a dialog* instead of one spoken line that a screen reader mid-sentence could swallow.)
- **And the helper that ships with Quill Radio was updated** (yt-dlp 2026.8.19, from 2026.7.4) -- see the note above.

### Captions you can actually read

Reported 2026-08-23: *"toggling captions on and off is not showing the captions in a window."* It wasn't. Captions went into the *picture*, drawn by mpv as pixels -- unreadable by a screen reader, unreachable by a braille display, uncopyable, unsearchable, and invisible to anyone listening without the Video Window open, which is most people here.

- **Ctrl+Shift+K now opens a Captions window**: the captions as text, as they are spoken, keeping what has already been said so a line you missed is one Up arrow away. The line being spoken is marked with a `>` -- a character, because colour is not available to a screen reader and not reliable for a colour-blind reader either. **Follow Playback** is a checkbox: on, the view rides the current line; off, the window holds still while you read back. It never announces itself, like every other read-on-demand readout in this app.
- **It does not need mpv, and it does not need the picture.** The old implementation refused outright without the mpv engine -- so captions were unavailable to exactly the people most likely to want them. The window works on either engine, listening to audio only. The picture keeps its own captions when the picture is showing; they are the same track.
- **The size is the one Caption Settings already sets**, up to 300%, which is what WCAG 1.4.4 asks for and then some.

### The Video Window answers keys now

*"Ctrl+Shift+V shows the video window but pressing the key does not close it. I can Alt+F4 the video window."* A menu accelerator only fires for the frame that owns the menu bar, so standing in the Video Window **none** of the video commands existed -- including the transcript key the window's own description told you to press.

- **The Video Window carries its own keys**: Ctrl+Shift+V hides the picture, Escape and Ctrl+W and Ctrl+F4 close it, Ctrl+Shift+K is captions, Ctrl+Shift+T the transcript, Ctrl+Shift+I the video information, F11 full screen -- plus the whole transport, so you can pause, seek and step chapters from the picture.
- **Closing it by hand now detaches the player properly.** Alt+F4 on the window left mpv still drawing into a destroyed handle, because only the app's own Hide Video ever told it to let go.

### The keys work in every window, not just the main one

*"Many of the hotkeys are not working in each window that should be."*

- **Every timeline key was dead outside the main window.** Chapters, Go to Position, skip, speed and Where Am I all asked the window for the player by a name only the app frame has, and the failure landed inside an accelerator handler -- which wx swallows -- so the key did *nothing at all* rather than refusing out loud. That is what "Ctrl+Shift+C doesn't work in the browse window" was. All of them now find the player from any window.
- **The media keys travel too**: Show Video, Captions, Transcript, Audio and Described Audio, and Video Information now work from Browse Stations, Search, Manage Favorites, Recordings, Song History, the Downloads window and the player -- the same keys the menus print. (Deliberately Radio's own rather than added to the transport table QUILL Cast shares, because Cast binds Ctrl+Shift+K to its Audio Output Device, and a key that means two things in one family is worse than a key that is missing from one app.)

### A second video played the first one's sound

*"I added a second video and it always seems to play the one played before it... it is like it is caching whatever the last video was that worked."* It was, and here is the mechanism: YouTube serves picture and sound separately, so showing the picture hands mpv the video's audio stream as a separate file -- and that setting is **client-wide**, not a property of the file that happens to be loaded. Nothing ever cleared it, so every video loaded afterwards kept the previous one's audio attached, and mpv played it. (Hours later, when YouTube's addresses expire, the same leak would have played nothing at all.) Every load now starts clean, by the same rule that already cleared the per-station referrer.

### Delete deletes, and the list shows it

*"Pressing delete doesn't seem to delete an item from the list and the user should be asked and doing so should refresh the treeview to show that it is gone."*

- **Delete on a browse row removes what that row's own menu removes** -- a saved YouTube video or playlist, a followed channel, a server you added, a favorite -- after asking a question that names the thing ("Remove Do schools kill creativity? from YouTube?"), defaulting to No. A row with nothing to remove says so instead of swallowing the key. Delete inside the Find box is still an ordinary delete.
- **The branch reloads afterwards**, so the row is actually gone. The two YouTube removals used to end with "Refresh to update the list" -- an instruction to the listener to do the part the app skipped -- and they no longer do.
- **The question carries "Don't ask me again"**, unchecked, with No as the default button -- so one mis-press can never both delete a row and switch the question off. Turn it off and Delete removes straight away; the row is still named out loud afterwards, so the gesture is never silent.
- **Delete on one of Quill Radio's own branches explains itself in a dialog**, with the same checkbox, and points at Hide This Source -- which is the thing somebody pressing Delete on By Country actually wants. It is still said out loud too.
- **And the reload really reloads.** Deleting the last row in a branch left it on screen until you pressed Refresh, and so did adding one. The cause was ordering: the tree prefetches a branch when you land on it, and the reload's own expand was taking that prefetched answer -- computed *before* the edit -- on its way through. The cached answer is now dropped before the branch reopens.

### Adding a link puts you on the thing you added

- **The three "Add a ..." rows leave the list once the branch has something in it.** They are the empty branch's way in, exactly like the Subscriptions branch's three rows; three permanent rows to arrow past at the bottom of a growing list is a cost you pay on every visit for something you do rarely. They live on the **context menu** of the YouTube branch and of every row inside it, which is where a verb belongs once the list has content.
- **The tree refreshes and the cursor lands on the new row**, whichever way you added it. Adding something and then having to go and find it -- or having to press Refresh yourself -- was the other half of the same complaint. Adding from **Station > Add YouTube Link...** refreshes an open Browse window too; it used to add a row to a window it was not in and leave that window showing the old list.

### Switching audio tracks goes through the player, not around it

Switching to a described track loaded its address straight into the audio engine, which skipped everything the ordinary play path does: Sound Enhancements is built per stream, so the enhancement was either lost or still pointed at the rendition you had just left (a status line reading `enhanced.mp3` was the tell); the volume and speed the station is due were not re-applied; and the one cross-engine rescue, and the spoken reason a failed load owes you, were not there either. Switching now replays through the player, keeping your place in the video.

### Twenty-four dubs, and the one you speak first

*"It does show the 24 languages, and, oh, English should always be at the top."* The list was in whatever order YouTube happened to serve the formats in, which for a heavily dubbed video is effectively arbitrary. Audio tracks are now ordered: **the language you read the app in first**, then **the video's own original track** (a real performance, where the rest are dubs -- Quill Radio now recognises which one that is), then the rest alphabetically by the name that is read aloud.


- **The one-time YouTube consent is now asked wherever you press Play.** It was only ever asked by Add Custom Station, so a video saved from the browse tree -- or a followed channel's upload, or a favorite, or a search result -- refused at play time with "add it again from Add Custom Station to accept it": a dead end naming a dialog you were not in. Every route asks now, before anything is contacted, and adding a YouTube link from the browse tree asks before it stores anything.
- **A failed play is spoken.** Playback transitions are cued with earcons on purpose -- a radio that says "playing" every time it starts is a radio nobody can work beside -- but a *failure* was getting neither the words nor a nudge to go and read the status cell. So a play that could not happen looked exactly like a hung player ("it just freezes: Radio: connecting to ..."). A failure now says what went wrong, once, and repeats of the same failure stay quiet.
- **The YouTube helper that ships with Quill Radio was updated** (yt-dlp 2026.8.19, from 2026.7.4). This is the release that fixes it: on the older copy every video still resolved perfectly -- title, length, chapters, the audio-track list -- and the address it handed back answered **403 Forbidden** to everything, yt-dlp's own downloader included. A resolve that succeeds and returns a dead address is the worst shape this failure takes, because nothing above it can tell that anything went wrong. The live YouTube regression test now **fetches a kilobyte of the address it was given** instead of only checking that one came back, so the next time this happens it fails a test rather than a listener.
- **And when YouTube refuses a stream, the app names the repair.** YouTube issues stream addresses per player client and stops honouring them for everyone else; when the built-in yt-dlp component falls behind, the resolve still succeeds -- title, length and all -- and the address it hands back is dead on arrival. That failure now reads "YouTube refused the stream address. That usually means the YouTube support component is out of date: use Station, then Update YouTube Support, and try again," which is exactly the menu item that fixes it.

### Bring your YouTube subscriptions across, without a Google account

- **Station > Import YouTube Subscriptions...** (Ctrl+Alt+Shift+Y) reads the subscriptions file you export from Google and follows every channel in it, so forty channels cost one file rather than forty pasted addresses. They land in the YouTube Channels branch you already have, and Quill Radio says what happened: "Imported 24 channels; 3 you already followed."
- **Deliberately a file, not a "Sign in with Google" button.** This began as a listener asking whether Quill Radio could sign in with a YouTube account and sync their history. Signing in would attach a real Google account to an app that also extracts audio from YouTube pages -- putting the *account* at risk, not just the feature -- and would make you create your own Google Cloud project first, which is seven steps of developer console before you hear anything. Reading a file you exported yourself has none of that: nothing authenticates, no token is stored, no request reaches Google, and it works offline and in Safe Mode.
- **The honest answer to the rest of that question**, now written into the user guide: Premium's benefits do not carry into Quill Radio (YouTube's developer terms forbid a third-party app from separating audio from video, from background playback, and from offline storage -- with no Premium exception), and watch history cannot be synchronised by any third-party app, because YouTube removed it from outside reach years ago. Subscriptions are the part that *can* come across, which is what this imports.

### A directory that is down says so, instead of looking empty

- **"There is nothing here" and "this could not be reached" had quietly merged again.** LibriVox spent 2026-08-16 unreachable, and every one of its shelves reported *no data in the folder* -- so the honest response (try again later) looked like the wrong one (this branch is useless). Each source wraps its own network errors, and the check that tells the two apart only looked at the outermost one. It now looks all the way down.
- **The Internet Archive's outage was being cached.** Their search backend answers a failure with a *success* code and an error message inside it, which read as "zero results" -- so Radio Programs reported itself empty, and because an empty answer looked like a real one it was stored and kept reporting empty long after the Archive recovered. Empty answers are no longer cached, and an error inside a success is treated as the outage it is.
- **LibriVox gives up in eight seconds, not twenty.** A browse click was using the timeout meant for downloading a whole book.
- **A slow branch says it is still working.** It names what it is loading ("Loading Old Time Radio...") and, if it passes three seconds, says so out loud -- because slow and stuck are the same experience in silence.

### Every menu item now tells you its key, and Close closes

- **Every menu item shows a keyboard shortcut.** All 115 of them -- menus, submenus, even the Recently Played list -- and Browse Stations is **Ctrl+B**. Before this, 49 items offered no shortcut at all, so the only way to learn there was no faster route was to walk the menu and find out. Where an item is backed by a command, the label shows *what is actually bound*, so rebinding it in Keyboard Shortcuts changes what the menu says.
- **Two shortcuts that never worked, and seven that fought each other.** "Ctrl+Shift+Plus" and "Ctrl+Shift+Minus" were being thrown away by the toolkit as unparseable -- the menu advertised keys that could never fire -- and seven more keys were claimed by two items each, which means one of the pair silently did nothing. All fixed, and a build check now fails if a menu item ships without a working, unique key.
- **The Close button in Browse Stations works.** It never did in the standalone app: the window became a real window in 3.0 and a real window does not answer a Cancel button by itself, so only Escape closed it. The same fault was in **Find Stations**, **Manage Favorites**, and **Schedule Recording**; all four now close from the button, from Escape, and from the titlebar alike.

### Find got fast, the tree got fluid, and AudioPub arrived

- **Find in this folder is branch-smart -- every branch with a search engine now uses it.** Anchored on the Podcasts branch it asks the real iTunes Search API -- shows come back as folders that expand into their episodes -- instead of crawling chart pages and missing shows as findable as Double Tap. Anchored on a catalog-served branch (By Country, By Language, By Genre, By Quality) it answers from the local index, scoped to that branch, instantly and offline -- Find "jazz" on France gives France's jazz. And anchored on LibriVox, the Internet Archive, Project Gutenberg, SomaFM, TuneIn, iHeart, NOAA, Audius, Mixcloud or ccMixter, it asks that source's own search: books come back as folders of chapters, Archive items drill, TuneIn rows arrive stream-resolved. Only branches with no engine at all keep the bounded crawl. Every answer says where it came from -- "Searched the whole podcast directory." / "From your catalog." -- and a directory that cannot be reached says so instead of pretending "no matches."
- **The Find box moved above the tree** -- one Shift+Tab from the tree instead of a lap around the buttons -- and **Ctrl+F jumps to it** from anywhere in the Browse window.
- **The tree reads ahead.** Highlight a collapsed folder and its contents start fetching immediately, in the background; open a folder and its first few child folders fetch behind it. Expands you were about to make open instantly. Driven only by where your cursor is: hidden sources are never contacted and Safe Mode fetches nothing.
- **A show or book found in Find Stations now plays.** An Apple Podcasts or LibriVox result is a work, not a stream; Play used to hand the player an empty address and nothing happened. It now fetches the show's latest episode or the book's first section and plays it, announced by name.
- **ccMixter actually plays now.** Its content host answers 403 Forbidden to any player that does not send a Referer from ccmixter.org -- the rows were right, the URLs were right, and playback failed silently. Quill Radio now sends the header the host requires, for playback and for Record Now alike (`core/radio/stream_headers.py`, the one place that per-host knowledge lives).
- **Project Gutenberg topics show every book, not the first 32.** Gutendex serves 32 records per page and the topic and language branches fetched exactly one page, silently posing as the whole answer. Every topic and language now pages through with an honest "More audiobooks" row.
- **AudioPub (Community Audio), new source.** Audio people made and shared on audiopub.site, as a Discover shelf: a random fifty, different every time, each row carrying its creator and play count, playable with a full timeline. Live-only on purpose -- uploaders keep the rights to their audio, so nothing is stored, and Station Catalog Status says exactly that. Newest, popular, search and live broadcasts exist on AudioPub's side; they arrive when its developer blesses a public API for them (asked, not scraped).

### Browse is now a place, not a list

- **Browse by country, then by state or region.** The most-asked-for way to find a station, and Quill Radio has had the data all along -- Radio Browser knows the country and region of every station it lists, and that knowledge was being used to fill a single dropdown in the Search dialog. **By Country** is now a top-level branch: open a country to get its states or regions, open one of those to get its stations, most-listened first. A country with no regional breakdown drops straight to its stations rather than making you open an empty folder to discover that.
- **Browse by language.** The same data, the other axis, and the one that is genuinely hard to find anywhere else. If the radio you want is not in the language of the country you happen to be sitting in, this is the branch that finds it.
- **Trending Now, which is not Popular Stations.** Popular ranks by votes -- what people once thought was good. **Trending Now** ranks by what is actually being listened to today. They disagree far more than you would expect, and a browse tree offering only the first was missing the livelier half.
- **Recently Added or Changed.** New stations, and ones whose address was just repaired. Cheap to offer, and it is the branch that makes a directory feel alive rather than archival.

### Podcasts, with no account and no key at any step

- **Apple Podcasts is now browsable inside Quill Radio.** Open **Podcasts (Apple)**, choose a country, and you get that storefront's top shows plus Apple's whole genre tree -- Arts, and beneath it Books, Design, Fashion & Beauty, and so on down. Open a show to get its episodes; press Enter on an episode and it plays. There is no key, no account, no registration and no sign-in anywhere in that chain, and the top podcasts in Ireland or Japan are one folder away -- an axis almost no desktop client offers.
- **The chain ends at the publisher, not at Apple.** A show resolves to its own RSS feed, and everything after that -- the episode list, the audio, the transcripts -- comes from the people who made the show. Apple is a way to *find* the feed and nothing more, so switching this branch off costs you discovery and never costs you playback.
- **Podcast Index is not used, and that is now a decision rather than an omission.** Earlier plans carried it as an optional second directory for anyone willing to register a key. It is gone. Apple answers the same questions for free, transcripts never came from a directory in the first place, and a second path means a key to configure, to support, and eventually to explain to somebody at the worst possible moment.

### Six new libraries to wander

- **The Internet Archive, nested as deep as it goes.** Old Time Radio (8,710 recordings across 114 series), Audiobooks & Poetry, the Live Music Archive, Radio Programs, News & Public Affairs and more. The depth is not something we built: the Archive genuinely is a tree, every item declares its parents, and one query shape walks all of it. A folder holding more than a page offers **More...** and says how much it is hiding, because a tree that quietly shows the first hundred of eight thousand is lying; an item with no published rights information says exactly that rather than letting you assume.
- **LibriVox.** Recently Added, By Genre across 43 genres, and By Author grouped A-Z through some seven thousand of them. A book with chapters is a folder of chapters; a single-reading book is simply playable. There is deliberately **no By Title** -- the catalogue supports author, genre and date filters and no title filter in any form (four were tried; all answer 404 or 400 while author works from the same address), and an axis that quietly finds nothing is worse than one not offered.
- **Project Gutenberg**, by topic and by language: the 1,124 records that carry human-read audio, which complement LibriVox rather than duplicating it.
- **Audius** -- independent music, trending overall and within 27 genres, no key. Gated tracks are dropped rather than listed and then refused at play time.
- **Mixcloud** -- 28 music and 10 talk categories of DJ sets and radio shows. Metadata only: Quill Radio never extracts a Mixcloud stream, and activating a show opens it on Mixcloud in your own browser. **The row says so before you press Enter**, not after.
- **ccMixter** -- Creative Commons music by tag, every row carrying its licence in the row itself. For material offered under terms, showing the terms is the whole courtesy.
- **My Servers** -- point Quill Radio at a broadcaster's own Icecast or SHOUTcast server and browse what it is serving. The branch no directory can give you: the community station three towns over, the church, the school, the reading service that runs its own box and was never indexed anywhere. **Add a Server...** takes the address (filled in from your clipboard if it is there), checks it before saving it, and tells you what it found -- "Added http://stream.example.org:8000. It has 4 stations." An address that answers with nothing is deliberately not saved, because a branch that is empty the day you add it is nearly always a wrong address, usually a missing port number. Every stream then appears with what is playing on it right now. Small Icecast boxes are very often plain http on a high port, and those are accepted rather than refusing the whole audience this branch exists for: it is an address you typed yourself, nothing is sent but a request for the station list, and no password is ever attached.
- **YouTube Channels** -- follow a channel with no Google account and no sign-in. **Add a Channel...** takes a channel address and reads it once to check that it can before saving. Each channel opens into Uploads plus any playlists it publishes; a channel with four thousand videos pages rather than trying to be one enormous list. Videos play, record and can be favorited exactly like a station.
- **Explore (Wikidata)** -- the branch with axes no station directory publishes: **By City**, **By Format**, and **On the Dial** by FM band. Wikidata knows what city a station licenses from and what format it runs; Radio Browser knows how to play it, and still supplies every stream. Each row says "from Wikidata", because the join between the two is Quill Radio's own rather than something either source publishes. Two more axes were offered during development and removed before release -- **By Network** because Wikidata records a network for two US stations, and **By Owner** because Radio Browser has no ownership field to ask, so those folders opened to nothing about three times in four. An axis stays only if the directory can answer it.

### The tree answers before you play, and it is yours to prune

- **The YouTube branch takes anything YouTube, not just channels.** It was "YouTube Channels" and it is now simply **YouTube**: followed channels first, then playlists and single videos you saved, each with its own **Add a...** row -- because a pasted link had no easy way in without searching, and the QA pass said so. **Station > Add YouTube Link... (Ctrl+Alt+N)** is the one-command version: paste anything and it is filed by what the link is -- a video becomes a playable row, a playlist a folder of its videos, a channel page a followed channel. The reading is deliberate at the edges: `@name` follows the channel, while `@name/live` saves the broadcast, because that is what each of those links names. A saved playlist or video offers **Remove from YouTube** on the same menu that plays it.
- **Subscriptions says how many, and each show says how much is waiting.** The node under Podcasts read "Subscriptions (shows you follow, shared with Quill Cast)" -- a sentence glued to a name, paid on every visit. It now reads "Subscriptions (3)": the badge is your follow count. Each subscribed show wears "(2 unheard)" from the shared library's own episode state -- the same count Quill Cast shows -- so what is waiting is visible from the app you happen to be in.
- **Read the transcript without playing anything.** A podcast episode whose feed publishes a transcript, and any YouTube row, now offer **View Transcript...** on the context menu. The episode's transcript address rides on the row itself, so the fetch costs one request; a YouTube row costs the same resolve playing it would, minus the playback. Both open the shared transcript reader -- the window Playback > Transcript... and Quill Cast already use -- with an automatic caption track announced as automatic in its heading. No follow, no jump-to-line: nothing is playing, and seeking a live player to a row of something it is not playing would be worse than not offering it.
- **Hide a branch from the branch itself.** Choose Browse Sources could always hide any of the thirty branches; now the branch's own right-click offers **Hide This Source**, one keystroke from where the clutter actually is, under the same rule (a hidden branch is not in the tree and is never contacted). **Reset Sources to Default** rides on the same menu, so the way back lives where the hiding happened -- nobody should have to remember which dialog restores the standard set.
- **An emptied search field empties its results.** In the station browser (and every search surface across the family -- LibriVox, weather locations, Spotify, the GitHub browser, the book library), deleting your query used to leave the old results looking current. Clearing the fields now clears the list at once, exactly as a blank search would; the station browser waits until the name, tag *and* country are all empty, because a country facet alone is still a live query.

### You can see the picture now

- **Video > Show Video (Ctrl+Shift+V).** Quill Radio could play a YouTube link and could not show it. The design is one sentence: **video is a view onto what is playing, never a mode of playing**. The picture attaches to a stream that is already running, so showing it restarts nothing and **cannot cost you your place**, and hiding it again does not so much as make the audio stutter. Never opening it leaves the app behaving exactly as before.
- **The picture reports itself properly to a screen reader**, which is where video players usually fail: it carries a real name ("Video: the title") and a description saying what it is and where the controls are, it is in the tab order exactly once, Tab always leaves it, and it never takes focus by itself. There are **no on-screen buttons** -- every command is on the Playback menu, the Command Palette and a rebindable key, because an unlabelled strip of picture buttons is how these apps become unusable. The status line under the picture is read on demand and never announces itself.
- **Captions (Ctrl+Shift+K), and Caption Settings.** Size up to 300%, text and background colour, opacity, top or bottom. The default is solid white on solid black rather than the semi-transparent grey most players use, because caption text sits over arbitrary moving pictures and no colour can be guaranteed to contrast with them. **Automatic captions are announced as automatic**, once: a machine transcript presented as authoritative is worse than one presented honestly.
- **Video Information (Ctrl+Shift+I), Take a Snapshot, Full Screen (F11) and Video Size.** Full screen speaks both ways out on the way in. Snapshot writes the current frame without captions burned across it, for a slide you want to read with OCR or send to somebody.
- **The picture can be dimmed**, and hiding it is one keystroke from anywhere in the app. Nothing can tell whether a video contains flashing before it plays, so claiming it does not would be a lie; what can be offered is control, immediately, without having to find the right window first.
- **Deliberately not built:** no YouTube web player (it would bring a browser engine, its accessibility, its adverts and its tracking into an app that exists to avoid all four) and no video downloading. Recording still captures audio.
- **The YouTube notice changed** to say audio *or video*, with a firmer rights reminder. Anybody who already agreed is not asked again -- consenting to YouTube is consenting to YouTube -- which is precisely why the change is written down here.

### Song History can tell you more than the title

- **Song Details**, on any song in the Song History window: which release it came from, what year, and how long it runs. Quill Radio has always recorded what a station broadcast, which makes a list of titles; this is what makes it a history you can do something with. It uses MusicBrainz -- no key, no account -- and it is a button rather than something that happens by itself, because a window that quietly made a network request per row would be spending your connection on curiosity you never expressed. It never holds up playback, and when nothing is known it says so plainly instead of showing you an error about a server.

### Described audio, and a way to actually find it

- **Audio > Audio and Described Audio... (Ctrl+Shift+A)** and **Play Described Audio (Ctrl+Alt+D)**. A described audio track is a second narration mixed into a programme that says what a sighted viewer can see. Broadcasters have published them for years, YouTube carries them on a growing number of videos, and essentially no desktop player lets a blind listener *find* one: the better ones offer an audio-track menu reading "Track 1, Track 2, Track 3", and the only way to learn which narrates the picture is to play each and listen. Quill Radio names them instead -- "English (described) -- narrates what is on screen" -- lists the described one first with the cursor already on it, and says *"Described audio is available for this video"* above the list before you reach anything else. Ctrl+Alt+D skips the list and switches straight to it.
- **And it tells you, without being asked.** Playing a video that carries a described track announces it once: "Described audio is available for this video. Press Ctrl+Alt+D to hear the narration of what is on screen." Once per video, never repeated, never interrupting. That sentence is the feature -- a command you have to already know about only helps the people who least need it, and almost nobody expects a desktop radio player to have described audio at all.
- **Switching keeps your place.** A described track is a separate stream, not a channel inside one, so changing to it is a reconnect -- and you are put back where you were. Losing your position an hour into a film to turn description on would make the feature useless in exactly the case it matters most.
- **Nothing is promoted behind your back.** The described track is first and named; the ordinary track is still there and still labelled. Nobody who did not ask for description gets it by surprise.
- **When there is none, it says so and says what there is.** Never greyed out: "This video has one audio track, English. No described audio was published." On its own, "no described audio" leaves you wondering whether the video is missing it or the app cannot find it, and those are different things to know. Detection is generous on purpose, because publishers write "English (Audio Description)", "descriptive", "eng-desc" and "English AD", and all four mean the same thing to somebody who needs one.

### You can read what a video says

- **Playback > Transcript... (Ctrl+Shift+T)** opens a video's captions in a proper reader. Every YouTube link Quill Radio resolved had already downloaded that caption track and thrown it away; now it is kept. It is an ordinary read-only text box, so arrow keys, selection and your screen reader's review cursor work exactly as they do everywhere else -- and the timings add the rest: **Follow the audio** moves the cursor to the line being spoken (off by default, because while you are reading, playback must not move your cursor), **Enter on a line plays from there**, **Ctrl+F finds and says where** ("Found at 12 minutes 8 seconds"), and **Save As** writes plain text, WebVTT or SubRip so another player can follow it too. **An automatic caption track says so in the heading**, every time: machine transcripts are useful and they are not accurate, and presenting one as if a person wrote it would be a confident wrong answer. It is the same window Quill Cast opens on a podcast episode, deliberately -- two readers would drift apart immediately.

### And your place is kept, where a place makes sense

- **Every video listed two or three audio tracks when it had one.** Found while probing real videos to build the 3.0 test plan. yt-dlp returns one audio-only format per codec **and** per bitrate -- a TED talk returns four, all of them the same track -- and `tracks_from_info` identified a track by its `format_note`, which carries a quality tier (`low`, `medium`, `high`) rather than a track name. So **Audio and Described Audio...** showed duplicate rows reading "English", "English", with nothing to choose between them, and the absence message counted wrongly. That is exactly the "Track 1 / Track 2" puzzle the described-audio feature exists to remove, sitting inside the feature.
- **And then the first fix listed three tracks as one, which was worse.** Found by testing it against the videos that really do publish a descriptive track. yt-dlp does not fill in an `audio_track` id for YouTube at all -- it writes the track's own name into `format_note` next to the quality tier, comma-joined (`"English original (default), low"`, `"English descriptive, medium"`) -- so the fallback did all the work, and because YouTube gives a video's original and descriptive renditions the *same* language code, two tracks would have read as one: **silently discarding the described track in the feature whose only job is to find it.** The note is now parsed rather than used whole or thrown away: tiers and the `(default)` marker come off, the name stays, and identity is language *plus* name. A row never says its language twice, and a regional tag is kept only when it is the one thing telling two rows apart. Unit-tested against the real shapes, plus an opt-in live test over fourteen real videos.
- **Xiph / Icecast is hidden by default while its directory is down.** Diagnosed 2026-08-15: the beta backend at dir.xiph.org is serving empty data to every client on every path (`/genres`, `/search`, `yp.xml`), with identical responses for browser and app user agents -- and Wayback snapshots show the same emptiness in July, while this codebase measured ~500 genres from it on Aug 13-14. A flapping source, not a dead one, so the branch is hidden for new profiles (`default_on=False` in `browse_visibility`) rather than removed: anyone who enables it in Choose Browse Sources keeps it, the honest empty-state still explains an outage, and the flip reverses in one line when the backend holds. Outright removal only after sixty dead days.
- **YouTube's withheld renditions, reached anyway.** Most described content there -- Apple's and Microsoft's accessibility films included -- is a **separate upload** with the narration mixed into its only track, which plays perfectly and is correctly reported as one track. But videos that publish a real selectable descriptive rendition (*ART LAB*, several *Tested* builds, two Apple films) get it *named* in YouTube's web response and served URL-less (SABR), so extraction saw the original alone. The resolver now also asks as YouTube's **iOS player client**, which is handed every rendition with a playable address -- verified live on all eight known descriptive-track videos, at no added resolve time. That stamped a `MISSING POT` marker onto format notes, which briefly read as a phantom second track until stripped. And it opened the same door for **dubbed audio**: a multi-language video now lists every rendition by language name -- one popular video, twenty-four of them -- which surfaced a word-boundary bug ("Tamil" begins with "ta"; rows read "ta (mil)"), six languages missing from the name table (Tamil, Telugu, Malayalam, Punjabi, Marathi, Bangla), and an unmapped code now defers to the track's own label.
- **A scheduled recording now makes sure the computer is awake for it.** Reported by a listener, not by a test: a recording set for 11:00 announced itself at 11:03, with nothing failing and nothing said. A schedule is a thread inside a running app, so a sleeping machine is simply never asked -- and Quill Radio kept the machine awake only *while* playing or recording, never during the quiet stretch before a scheduled one, which is exactly when an idle computer decides to sleep. Three answers, meant to work together (`core/radio/schedule_wake.py`, `platform/windows/recording_wake_task.py`, `ui/radio/schedule_wake_ui.py`): the scheduling window **states the requirement** (Quill Radio must be running; the tray counts); standby is **held off for the few minutes before** a recording is due, re-evaluated on the existing one-minute tick since "a recording is now five minutes away" is not a playback state change; and Windows is asked to **wake the machine** a couple of minutes beforehand via a per-user Task Scheduler entry with `WakeToRun`, replaced whenever the schedule changes and removed when nothing is scheduled. The two automatic halves are separate Preferences checkboxes, both on by default -- inhibiting standby is local and permission-free, while waking the machine changes how the computer behaves, and one switch could not express wanting only the first. All of it is best effort: a machine whose policy blocks `schtasks` keeps the other two defences and never sees an error.
- **Choose Browse Sources (Station menu).** Every branch of Browse Stations can be hidden (`core/radio/browse_visibility.py`, `ui/radio/browse_sources_dialog.py`), under the same rule as Search Sources: a branch that is off is not in the tree at all and is never contacted. Rows say their own state ("On. LibriVox Audiobooks. ..."), one button flips the focused branch, and hiding everything leaves one honest row saying the way back. Stored as an explicit choice with "never set" kept distinct, so a source added in a later release appears on its own for anyone who never touched the setting.
- **Download Preferences (Station menu, and a button inside View > Downloads).** The queue's standing rules got their surface (`ui/radio/download_prefs_dialog.py`): the downloads folder, a folder per show and per book, author grouping once an author has more than one, keep-going-on-close, and ask-me-where -- asked once per batch, never per chapter, with a cancelled ask cancelling the enqueue out loud. A live sentence in the dialog answers "what will happen to the next thing I save?", and a saved change takes effect on the very next download.
- **A download queue, and downloaded books that play like books.** Downloads go through one queue (`core/radio/download_queue.py`, `ui/radio/download_runner.py`): one transfer at a time in the order asked, because every source behind this is a free library run on donations and four parallel fetches is a worse citizen for no audible benefit. **View > Downloads... (Ctrl+Shift+J)** shows it -- waiting, going, saved, failed -- with finished rows kept until cleared, since "did that actually download?" is the question asked most. Cancel one, remove one, clear the finished, clear the lot; every path keeps what is already on disk. Closing the window either keeps the queue running or stops it, per preference, and **says which either way**.
  **Where things land is arranged** (`core/radio/download_prefs.py`): a podcast under its show, a book in a folder of its own, and an author folder only once there is a second book by them -- an author folder holding one book is a folder you open and immediately leave. Reserved and trailing-dot names are made usable, because a folder Windows silently renames merges two books into one.
  **And a downloaded book plays as one** (`core/radio/downloaded_books.py`, `ui/radio/book_playback.py`): chapters in natural order (2 before 10), auto-advance when one ends, each announcing "4 of 40" position-first, and the end of a book said out loud rather than left as silence. The folder *is* the record -- no index, no scan, so moving or renaming a chapter by hand simply changes the book. `ui/radio/track_end.py` is the GATE-11 extraction that made room: an end-of-playback is three different events (a dropped live stream, a chapter finishing, a recording genuinely ending) and the order they are asked in is the logic.
- **Continue Listening includes files on this computer.** The position store keys on a file's *contents* so your place survives moving and renaming, which is why it deliberately stores no path -- and why such files could never be listed. A local-only sidecar (`core/media/local_paths.py`) records where each was last seen; it is never synced, because a path is a fact about one machine and two machines disagreeing about it is two correct answers rather than a conflict. A file that has moved is skipped rather than offered and then failing; its position is untouched and is found again next time it plays.
- **Download what is yours to keep -- a file, or a whole book.** Quill Radio played a great deal that is genuinely yours (public-domain audiobooks, old-time radio, Creative Commons music, podcast episodes) and could save none of it. **Download...** on a row saves it where you choose; **Download All Files...** on a book's folder saves every chapter, in order, off the UI thread so you keep listening throughout. In order matters: a part-finished book is the first twelve chapters, something you can start, rather than a scattering. A part-finished file resumes rather than restarting; one bad address costs one chapter and is named in the summary; Stop takes effect inside a chapter, not at the end of a 90 MB one, and keeps what arrived. Progress is counted in chapters ("12 of 40"), never a percentage of a total nobody has.
  **The rights rule is affirmative** (`core/radio/downloadable.py`): a source must be on the allowed list or it is refused, because never assuming a downloadable-looking file may be redistributed is the whole discipline. Four refusals, each with its own sentence rather than a missing menu item: a **live station** has no file and is pointed at Record Station; **Spotify** is copy-protected; **YouTube** is a deliberate decision, not a limitation; **Audius** depends on the artist's choice, which the listing does not state, so Quill Radio does not guess. A **Creative Commons licence is written beside the audio**, because saving the work and dropping the terms strips exactly what the licence exists to carry.
- **Audius, Mixcloud and ccMixter can be searched after all.** All three were carried as "browse only" -- the tree offers trending, categories and tags, and that had hardened into a recorded belief that the services published no keyword search. All three do, and always did; it was one URL away in each case, and the existing parsers needed no change, because a search result and a trending result are the same object from the same service. Type a title in Find Stations and their rows arrive with everything else. Audius tracks and ccMixter uploads play in Quill Radio (a ccMixter row carries its Creative Commons licence in the row); a Mixcloud row is still **metadata only** and opens the show's page in your browser, which the row says before you press Enter. The machinery for reporting a genuinely unsearchable source stays, because the next source added may be one -- and having nowhere honest to record that is what let three wrong claims sit unchallenged.
- **Everything you started, in one list.** **Playback > Continue Listening...** shows every recording begun and unfinished, newest first, with how far in you are -- "The Moonstone, chapter 4, recording, 10 minutes in, 8% through". Resume starts one where you left off through exactly the path Browse uses; **Forget This One** drops the saved place and removes the row, because a resume list you cannot clear fills with things you abandoned on purpose. A live station never appears, and neither does anything finished. Saved places from before this release still resume when reopened but cannot be *listed*: the store kept a position and no name to show, and it now keeps both.
- **Anything with an end now remembers where you stopped** -- a LibriVox chapter, an Old Time Radio episode, a podcast episode. A live station does not and should not: you tune in and you are where everybody else is, so offering to "resume" one would be offering nonsense. Two deliberate refusals inside it: four seconds in is not a position, so saving one clears the entry rather than leaving a prompt to dismiss for no gain; and finishing clears it too, so replaying starts at the start rather than at the closing credits. Every failure -- an unwritable profile, a corrupt file, a full disk -- degrades to "no saved position" and never reaches the player.

### Transcripts learned to keep time

- **A transcript now knows when each line is spoken.** Quill Cast could already fetch a podcast's transcript, read it, cache it, search it, and open it as a QUILL document. What it could not do was connect it to the audio, because the parser discarded the timings -- exactly right for "open this as a document", and useless for anything that follows along. Transcripts are now read into timed lines, which is what makes *follow the audio*, *jump playback to this line*, and "found at 12 minutes 8 seconds" possible at all.
- **YouTube captions stopped being thrown away.** Every time Quill Radio resolved a YouTube link it also received that video's caption track, and dropped it on the floor. That format is now understood alongside WebVTT, SubRip and Podcasting 2.0's own, so a YouTube video's transcript costs nothing extra -- it had already been downloaded.
- **Nothing you already relied on changed.** The plain-text form of a transcript is now defined as the timed form with the timings removed, so there is one reader rather than two that drift apart, and every transcript Cast could read before reads identically.

### The playlist formats the internet actually uses

- **PLS, XSPF and ASX files now open.** Quill Radio understood M3U, which covers a lot of the web and not the part you usually have in hand. A "Listen Live" link is at least as likely to be a `.pls` -- the standard SHOUTcast and Icecast listen link -- or an `.xspf`, which is what the Xiph directory itself serves, or an `.asx`, which is still what several radio reading services publish. ASX in the wild is frequently not valid XML at all, so it is read twice: once properly, and once forgivingly when the file will not parse.
- **A live stream can no longer be imported as a list of stations.** An `.m3u8` file is either a playlist of stations or a live stream's manifest, and the two share an extension *and* a first line. Handing the second to the playlist importer produced a list of two-second fragments presented to you as stations, which is a genuinely baffling thing to be shown. They are told apart before anything else happens, and what is inside the file wins over what the file is called -- a server naming a live stream `.m3u` is common.
- **Favorites export in four formats.** M3U, PLS, XSPF and ASX, every one of which reads back in. A station name containing an ampersand survives the round trip, which is not true of most playlist writers.
- **A playlist file can no longer attack you.** XSPF and ASX are XML from strangers, so they are now read with entity expansion switched off: a small crafted file that would expand to gigabytes of memory is refused out loud instead of opened.

### The real OptiLab engine, not an imitation of it

- **Exact OptiLab processing.** Quill Radio's three broadcast-polish modes have always been a faithful *adaptation* of **OptiLab Core by Lanes Audio / dgl1984** -- ffmpeg filter chains that reproduce the shape of its modes. The engine itself is now included (vendored unmodified at v1.4.0, Apache-2.0 with the Commons Clause, its LICENSE and NOTICE shipped beside it) and one new choice in Sound Enhancements says where it runs: **off** (the built-in chain everywhere, the default), **when saving** (recordings and converted files), or **when saving and while listening**.
- **Saved files are the recommended setting, and cost nothing.** A recording is processed after it finishes -- and after any dropped-and-resumed parts are joined -- writing a new file that replaces the original only once it exists, so nothing that goes wrong in the engine can cost you a recording. A raw stream capture is never post-processed, because re-encoding it is exactly what raw capture exists to avoid.
- **Listening through the engine is possible, and it is a trade.** The engine is a separate program, and live playback normally hands the audio to nothing: Quill Radio tells the player what to apply and the player does it, which is why every slider is audible the instant you move it. Running the real engine live means routing the stream through that program, so the station starts a little slower, uses more processor, and needs a brief reconnect each time you change a setting. That is stated in the option itself rather than discovered afterwards, and it is why the default is off.
- **Never both at once.** Whichever setting you choose, the built-in polish leaves the chain when the real engine is running, so audio is never processed twice. The equalizer, Even Out Volume, channel mode and night mode are unaffected either way.
- **Honest about the difference.** The one thing the built-in chain provably cannot do is OptiLab's limiter feedback loop -- easing the lift while the final limiter works hard -- because a filter chain cannot see how hard a later stage is working. There are smaller differences (no gated AGC, no six-band density, no adaptive bass, different output ceilings), and on gentle material the two may be indistinguishable.
- **Entirely optional.** Where the OptiLab component is not part of your build, the choice is disabled and says so, and everything else works exactly as before.

### Fixes to things that were quietly wrong

- **The Xiph genre list was losing 412 genres every time it loaded, and the number changed on every refresh.** That directory's index had grown past a size limit Quill Radio applies when reading any page, so it was being cut off mid-file. The reader is deliberately forgiving of a mangled page -- right for a website tweak, wrong for a size limit -- so it failed in perfect silence. The limit now fits the page, and a page that ever outgrows it again says so rather than dropping entries.
- **That same genre list was also sorted into uselessness.** Xiph publishes its genres in order of how many stations use them: various, Pop, Rock, Dance, 80s, House, Jazz. Quill Radio sorted that alphabetically, so the list opened on `00`, `00s`, `100.1` and `104.5`, and Jazz was three thousand rows further down. The directory's own order is now kept, obvious non-genres are dropped, and the branch offers the 120 most-used rather than every free-text string three thousand broadcasters have ever typed into a field.
- **A station that hiccuped once was dead, and said "Stopped".** Reported against KFI Los Angeles: plays for about twenty seconds, then stops; another station replayed its last five seconds. iHeart serves those stations as HLS -- three ten-second segments, a thirty-second window, behind a redirect to a per-listener address whose token expires in five seconds and is topped up every ten. Miss **one** refill and the buffered audio keeps playing for twenty to thirty seconds and then runs out; Quill Radio read that as the stream ending and stopped. Fixed in three places. **The connection heals itself**: the player was given no instruction to reconnect a dropped read at all, so one transient failure was final; it now reconnects at that level, silently, because nothing was lost. **A genuinely dropped station is reconnected out loud**: three attempts at two, five and fifteen seconds, each announced with its number ("Reconnecting to KFI AM 640. Attempt 1 of 3."), "Reconnected" when it works, and a plain statement that the station may be off the air when it does not -- a player that retries in silence is indistinguishable from one that has hung. A *recording* is excluded, because reaching the end of a LibriVox chapter is not a fault, and pressing Stop or playing something else cancels a waiting retry rather than letting it seize playback later. **And iHeart stations now use their steadier stream**: the progressive form rather than HLS, which is one long connection with no segment window, no five-second token and no per-listener session to lose -- removing the failure mode rather than recovering from it, with HLS kept as the fallback. The network timeout also moved from fifteen seconds to thirty, which was tight for a playlist that only advances every ten.
- **A recording that captured nothing said nothing at all.** Reported alongside the dropout above: Record on a station that would not stay connected gave no confirmation that a recording had started, none that it had stopped, and left an empty recordings folder. A recording file is created the moment recording begins -- before any audio arrives -- so its existence never meant anything had been recorded, and a capture that ended having recorded nothing was treated exactly like a finished one. Such a capture is now reported as a failure, in words, with the reason ("the connection failed", "the station refused the connection", "that stream address is no longer there", "the disk is full", "that folder could not be written to"), on the error sound rather than the saved sound so the two can never be confused, and the empty file is removed rather than left to be found. Where the reason genuinely is not knowable it says so rather than inventing one.
- **TuneIn stations could be handed the fragile stream format when a steadier one was on offer.** The same fault as the iHeart dropout above, arriving through a different directory: 96.5 The Fan in Kansas City is listed with both an HLS manifest and a plain MP3, and Quill Radio took the manifest -- the form that has to be topped up every few seconds and dies twenty to thirty seconds after one failed top-up. It now prefers the steadier form. Deliberately **only when both addresses come from the same host**, and that restriction is the interesting part: for that very station the two addresses are served by different companies, and the second one's own parameters name a different station id and a music genre where the station is sports. Preferring it blindly could play somebody an entirely different broadcaster, which is far worse than a dropout -- and where the hosts differ, the automatic reconnection above covers it anyway.
- **TuneIn could hand you an unencrypted stream when an encrypted one was on offer.** Where a station returned several addresses, Quill Radio took the first that was not TuneIn's own un-followable redirect -- which is not the same as taking the best. It now prefers HTTPS, while still preferring a working plain address over an encrypted one that nothing can play.
- **Browse levels are remembered between sessions.** Opening a source used to re-download its whole index every single time, and the Xiph genre index alone is a 5 MB page. Levels are now cached, a failed refresh keeps what you had rather than blanking the branch, and anything served from a cache can say how old it is instead of quietly implying it is current.

### The columns are yours

- **View > Choose Columns... (Ctrl+Alt+Shift+C).** A report list is read out one
  column at a time, so whoever chose the columns chose the sentence every row
  speaks -- and until now that choice was made once, in code, for everybody.
  Somebody who never leaves one country heard a country on all sixty thousand
  rows; somebody who browses by network heard the source last or not at all.
  Find Stations results and the Recordings list can now be reordered and pruned,
  and both offer more than they show: Language, Genres, Popularity and Bitrate on
  a station row, Length on a recording.
- **Continue Listening moved to Ctrl+Alt+Shift+L**, because Choose Columns took
  the C. It had `Ctrl+Shift+Alt+C`, which reads as a different key and is not
  one: wx ignores the order the modifiers are written in, so the two menu items
  claimed one chord and whichever wx bound second silently never fired. Choose
  Columns keeps the C -- QUILL Cast binds it there too, and a family key that
  differs per app is worse than an unfamiliar one. The gate that exists to catch
  exactly this missed it because it compared the accelerator *text*; it now
  compares the way the Keyboard Manager already did, so a re-ordered spelling
  can never hide a collision again.
- **Two lists, not checkboxes**, for the reason Quick Actions reorders by
  position: a checkbox inside a list is a state a screen reader has to be asked
  for, while a list position is a place you land on and the announcement after a
  move says where you are now. Hide moves a column out of the spoken row and into
  Hidden; Show puts it back *where its order says it belongs*, so a column hidden
  for a week does not come back at the end.
- **Hidden means absent, not last.** A screen reader speaks every column a report
  list is given, so the only way to stop hearing something is for the column not
  to exist. Order and visibility are two answers, not one list with the unwanted
  part pushed down.
- **The preview is the announcement.** Under the two lists, one line reads out
  exactly what a row will say, comma-separated, because that is how a screen
  reader runs a report row's cells together. Somebody deciding whether to hide
  Country can hear the answer before pressing OK.
- **One column per list cannot be hidden** -- the station's name, the recording's
  name -- because a row with nothing to identify it is a row nobody can act on,
  and a preference that can produce one is a preference that can break the app.
  The refusal says why rather than being a disabled button that says only no.
- **Length is blank where the number is a cap.** Every capture carries a
  `minutes` value, and for a Record Now capture that number is a disk-safety
  limit rather than a plan; showing it as a length would announce an intention
  nobody expressed, so `JobSnapshot`'s existing requested/cap answer decides
  whether the cell says anything at all.

### Questions the app could not answer about itself

A dozen gaps, each one a question the app could not answer about itself. They came out of a product review of Quill Radio that predated 3.0; going back through it against the shipped app found most of its recommendations already built, a few deliberately decided against, and these genuinely open.

- **A favorites folder is somewhere you listen from now.** Radio has had folders on favorites for a long time and never had a single action *on* one, so filing forty stations into "News" organised the list and did nothing at all for the listening. A folder's menu now offers **Play All in Folder**, **Shuffle Folder** and **Export This Folder...**. Playing a folder starts the first station and remembers the rest, so **Next Station in Folder** and **Previous Station in Folder** (the command palette) walk them -- a live station never ends, so there is nothing for a sequential playlist to advance *on*, and what somebody asking to "play the News folder" actually wants is one keystroke to the next station in the set they chose. Shuffle is a fixed permutation rather than a coin flip per step, so it can be walked backwards; and the ends of a folder say so rather than wrapping, because silently looping is how a listener hears the same station twice and cannot say why. A folder always means its whole subtree, and "News" does not swallow "Newsroom" -- the separator has to be there.
- **Quick Actions came to Radio.** QUILL Cast has let you put the actions you use at the top of every row menu, and choose what Enter does, since 1.1.0; Radio built a fixed menu and there was nothing to reorder, so the same idea worked in one of the two apps somebody uses for the same job. **Station > Quick Actions...** (Ctrl+Alt+Q) reorders the right-click menu of two kinds of row -- a station and a browse folder. (It first arrived promising a recording list and Ctrl+1 through Ctrl+9 as in Cast; neither did anything in Radio, and the final release removed both promises.) The preference only *orders* what a row already offers: a station already in your favorites still offers Remove and not Add, and a live stream still offers no Download, whatever order somebody puts them in. The ordering machinery itself is now shared between the two apps rather than written twice, and a test fails the build if Radio's catalogue ever offers an action no row menu builds -- an entry a listener could put first and then never reach is a preference that silently does nothing.
- **Listening statistics.** Radio kept a recently-played list and a song log, and neither of them was *time*, so the app could say what you had had on and never how much of it. **View > Listening Statistics...** (Ctrl+Shift+Q) reports how long you listened, by station and by network, over this week, this month, this year or all time -- with Copy, Save as CSV, and Delete My History. Time counts **only while audio is actually coming out**: not while a stream is connecting, not while it is buffering through dead air, not while it is paused, and not while the app sits stopped overnight, because a statistics window that counts any of those is worse than none. Anything under ten seconds is not counted either -- skipping past a station in a list is not listening, and a log full of three-second samples makes every per-station total a lie. Speed and silence-trimming are omitted entirely rather than reported as zero: you cannot listen to a broadcast at 1.4x, and there is no silence to remove from something that was never recorded.
- **An episode row can hand things to QUILL Cast.** From the browse tree you could play a subscribed show's episode and mark it played, and that was all -- so the same episode offered different things depending on which of the two apps you happened to be looking at it in. **Play Next in QUILL Cast**, **Add to QUILL Cast Queue** and **Send to the QUILL Cast Inbox** are on those rows now. They are a handoff rather than a write into Cast's library, because both apps load and save that library wholesale and a Radio write while Cast is open would be a last-writer-wins clobber waiting to happen; Cast carries them out at its next launch, which is why every confirmation is in the future tense. They travel in a file of their own, deliberately: an instruction written as a field on the *existing* handoff record would have been matched by an already-installed Cast, done nothing, and then been deleted -- losing somebody's queue intent silently, in what is the common case, because Radio ships first.
- **Chapters, and a way to check a mark without losing your place.** The chapter list is no longer only for a video's published chapters: for a recording or a downloaded episode it reads the file's own chapter frames, and for an episode QUILL Cast has already analysed it reads the result Cast left in the shared cache -- so the chapters somebody worked out in Cast this morning are there in Radio this evening, without doing it twice. Radio works none out itself and is not getting an engine for it: it is the lite app, and 91 MB to answer a question its sibling has already answered is not a trade worth making. Where there is a local file, the list also gains **Preview This Mark**, which plays ten seconds either side of a boundary through its own player -- your place does not move, because the question is *does the programme turn here* and playing forward from the mark answers a different one.
- **The status strip says how long a recording has left.** The Recording cell read `Idle` / `Recording` / `2 recording` while the sleep-timer cell immediately beside it said "12 min left", so the one question people arrow over to that cell to ask went unanswered. It now counts *down* to a length you chose and *up* when you did not -- because every capture carries a `minutes` value, and for a Record Now capture that number is a disk-safety cap rather than a plan. Counting down to a cap would announce an intention nobody expressed, so `JobSnapshot` now records which of the two it was, and a reconnect inherits that answer rather than re-deriving it from the remaining minutes it is handed. The cell's hint says which measurement is on screen.
- **Find Stations remembers the searches you ran.** The dialog remembered which sources it searched and which Source facet you filtered by, on the stated principle that a preference you re-set every time is not a preference -- and remembered nothing about the searches themselves. The name field is now a combo: press Down for the searches already run, newest first, and picking one restores **all three fields** and re-runs it. Whole queries rather than bare words, because *jazz in France* and *jazz in Brazil* are different searches. De-duplicated case- and space-insensitively, capped at 15, never storing an empty search, and riding `radio_history.json` so clearing that history clears this too.
- **What's Playing says where the track came from.** Quill Radio reaches for a title in three places -- the ICY block carried with the audio, the player's own metadata, and the station's status page -- and presented all three as one confident sentence. They are not equally direct: a status page can lag the audio by a song. The full details window now names the route, and where the shown text is a *reading* of what arrived (`text="..." song_spot="M"` and the rest), it shows the original and says so.
- **A row that will not play says so.** Radio Browser runs its own checker against every stream it lists and publishes the verdict as `lastcheckok`; Quill Radio downloaded it on every search and threw it away, so every row made the same silent promise. Rows the directory could not play now carry "may not be playable", and rows that resolve at play time (TuneIn, YouTube) say that instead. Everything else stays silent -- badging every row "unknown" would convey nothing -- and the details panel, which has room, says the good news and the no-check case too. Nothing here scores or estimates: the only negative verdict is the listing directory's own.
- **Audio Health (View > Audio Health..., Ctrl+Alt+Shift+M).** `media_preflight` speaks once at launch when something is missing and, correctly, says nothing when nothing is wrong -- which left no way to *ask*. One window now reports the engine actually in use (including "auto" having quietly fallen through to Windows Media because libmpv is absent), mpv and FFmpeg, the output device and whether the system still offers it, what Sound Enhancements are doing and to what scope, whether the OptiLab adapter shipped, and whether a recording started now could actually be written. It probes nothing -- no test tone, no device opened, no file written -- so it is safe to open mid-recording, and it counts problems rather than scoring health.
- **A keyboard shortcut sheet (Help > Keyboard Shortcuts Sheet..., Ctrl+Alt+Shift+K).** 3.0 made every menu item name its key, which fixed discovery *inside* a menu and left "open six menus and arrow to the end of each" as the only way to see them together. The sheet is built by walking the live menu bar, so it lists the keys you actually have -- rebindings included -- and cannot drift from the menus the way a list in a manual always eventually does. Filterable by key, by action or by menu; the keys that have no menu item (F6, the Winamp letters) are listed with the surface they work in.
- **The Recordings window says what happens next.** Its status line counted rows -- "14 recorded, 1 recording now, 3 scheduled" -- which answers "how many?" and never answers "when?". It now leads with what is recording and how long is left, then the next scheduled recording and when it starts ("KFI in 12 minutes", "KFI at 11:00 tomorrow", a weekday inside a week), then the shelf and the folder. Schedules that exist but cannot fire say so rather than reading as cover. Deliberately **not** a new window: `list_recordings` already returns active, recorded and scheduled in one list, so a third surface would have been the second copy that drifts.

### Underneath

- **Adding a station source no longer means editing the Browse window.** Every source now answers a single question -- what is inside this folder -- through one shared contract, and the Browse window knows only that a row is something to open or something to play. It used to know the shape of all thirteen sources: adding iHeart had cost three new internal categories and edits in six places, and the search-within-a-folder feature needed a *second* copy of that knowledge, kept in step by hand, so a source anybody forgot to add there was silently unsearchable. The Browse window is 199 lines smaller than it was while the tree it serves grew to thirty branches, and the rule is enforced by its size budget rather than by anyone remembering it.
- **An empty branch now tells you which kind of empty it is.** "There are no stations in this genre" and "that directory could not be reached" used to look identical, which is how a listener concludes that a working source is broken -- or, worse, the reverse.
- **A folder says how big it is before you open it.** Where a source can tell us cheaply, a folder announces its size along with its name, so you can decide whether to spend the wait before you have spent it.
- **Every external service is now checked by a runnable probe.** Thirty-seven of them, one per service, each asserting something specific -- not "the server answered" but "that station id came back with an address that plays". They caught an Apple genre filter that matched nothing, a station directory that answers "this country has no states" instead of an error when a request is malformed, and a documented bulk endpoint whose answer changed depending on which fields you asked it for. All three would have shipped.
- `quill/core/radio/`: new pure modules `recording_progress`, `search_history`, `now_playing_source`, `station_confidence`, `audio_health`, `cheat_sheet`, `recording_center`. All wx-free, strict-typed, and covered by table tests.
- GATE-11 extractions rather than budget raises, as the gate instructs: `ui/radio/search_recents.py` and `ui/radio/results_view.py` out of `station_browser_dialog.py`, and `ui/main_frame_radio_status.py` out of `main_frame_radio.py`. Each split follows a real seam -- remembered searches, row presentation, and read-only status windows -- not a line count.

- GATE-11 extractions rather than budget raises, again: `ui/radio/recordings_row_view.py` out of `recordings_manager_dialog.py`, and Choose Columns' menu wiring into `apps/radio_settings_menu.py`. Both follow the seam the column work exposed -- *getting* rows on one side, *presenting* them on the other -- rather than a line count. The machinery itself (`core/media/list_columns.py`, `ui/media/list_columns_dialog.py`, `ui/media/list_columns_view.py`) is shared with QUILL Cast, so the two apps cannot drift into answering the same question differently again.

### What is not finished, said out loud

- **Find Stations searches the libraries too.** LibriVox books, Internet Archive recordings, Project Gutenberg audiobooks and podcasts now appear in the results list beside the radio stations, each row labelled with where it came from and filterable through the existing Source dropdown -- no second search window to learn. The libraries answer separately and append as they arrive, so one slow source never holds up the others, you are told once when they have all reported rather than five times, and your place in the list is kept if you are already reading it. **Audius, Mixcloud and ccMixter are named as unsearchable** rather than quietly contributing nothing: they publish trending, categories and tags respectively, and "no Mixcloud results" and "Mixcloud cannot be searched" are different facts.
- **Transcripts keep time but have no reader yet.** The parsing is in; the surface that follows playback, jumps to a line and speaks positions is the next piece of work.

Landed since 2.2.0. Quill Radio learns two whole new kinds of station -- YouTube and Live365 -- stations on SecureNet's player finally resolve instead of coming back empty, your volume stays where you put it, and every message the app speaks now also reaches a braille display. All in the shared `quill` package, so QUILL gets these too.

- **Quill Radio's icon is now its own, and so is every sibling's.** Three other apps in the family -- Quill Inkwell, Quill Audio Studio and Quill Weather -- were shipping a **byte-identical copy** of Quill Radio's broadcast-wave icon, because each was scaffolded from the last one and an icon is easy not to notice. Four products wearing one face in the taskbar, in Alt+Tab and in the tray is a navigation problem, not a cosmetic one. All eight apps now have a purpose-drawn icon that shares the family's rounded tile and amber accent but has its own silhouette and its own colour. Radio keeps the design it always had -- a source with waves leaving it -- redrawn so it survives 16x16: three thin arcs used to merge into a single smear at tray size, so there are now two, thicker and further apart.
- **YouTube plays and records like any other station (#1268).** Paste a YouTube link into **Add Custom Station** -- an ordinary video link, a `youtu.be` short link, or a channel's live page (`youtube.com/@handle/live`) -- and it becomes a station: it plays through the same player, sits in Favorites, records with **Record Now**, and can be captured by a **scheduled recording** exactly like a radio stream. A link is saved as its tidy page address, never as a stream address, because YouTube's stream addresses expire after a few hours; Quill Radio re-finds the audio every time the station plays or records, which is what lets a recording you schedule today still work next week. The lookup uses **yt-dlp**, which is never bundled: it installs on demand (about 3 MB) after a one-time consent and rights notice, shown when you add your first YouTube station -- asked then, not at play time, so a scheduled recording firing while you are away is never the first time Quill Radio reaches YouTube. Unavailable in Safe Mode. Because finding the stream is a network round trip it happens off the UI thread: you hear "Connecting" immediately and the window never freezes, and a lookup that lands after you pressed Stop or switched stations is discarded rather than hijacking playback. A private, removed, region-blocked, or not-yet-live video says so in plain words instead of failing silently.
- **Paste a Live365 link and it just plays.** Live365 hosts thousands of stations, but the link you actually have is almost never the stream -- it is the station page (`live365.com/station/...`) or the web player (`player.live365.com/a25891`), and both of those are web pages, which no player can play. Quill Radio recognizes any Live365 station page, player link, or even a bare station id (`a25891`), rewrites it to that station's real stream address, and says so in the dialog. It is a pure text rewrite -- no network lookup, no scraping, nothing sent anywhere, nothing to gate in Safe Mode -- and a URL that isn't Live365 is passed through exactly as you typed it.
- **Stations on SecureNet's player now resolve — Find Streams stopped throwing away the one address that worked.** Point **Find Streams from a Website...** at a `securenetsystems.net/v5/…` player page and you used to get either a couple of useless results or nothing at all. The stream was never missing: it sits in the page as plain text. Quill Radio discarded it because it *looks* like an ordinary link — `https://ice66.securenetsystems.net/ROM` has no `.mp3` on the end and no `/stream` in the path, which is all the scan had to judge by when deciding which of a page's links might be audio. SecureNet hosts the player for a large number of American broadcasters, so this was never about one or two stations; it took two of them (Radio Once More and Radio Once More 2, reported 2026-08-07) to bring it to light. Quill Radio now recognizes the player itself — by address, or by the mount in the page when a station embeds the player on its own site — and offers the real stream **first**, ahead of the merely stream-shaped links. Per-visit tracking ids are stripped so a saved favorite stays good, the station is labelled with its true call letters whatever the casing of the link you pasted, and a page that genuinely carries no stream still says so rather than offering an address that will not play. **Self-healing picks it up too:** a station saved from one of these player pages now repairs itself on the first failed play, where before the page's own chatty links made the result look ambiguous and recovery declined to act. No extra network request — it reads the page the scan already fetched — so it works in Safe Mode, and it needs no new outbound connection to audit.
- **Quill Radio remembers your volume, and Ctrl+Up/Down works from anywhere (#1263).** The player started every session at 100% unless the station was a favorite with its own remembered level -- so a non-favorite station came back at full blast on the next launch, which one listener described as loud enough to hurt. The last level you set is now saved and restored (a favorite's own level still wins), and the save is disk-only, so setting the volume no longer reloads the favorites tree or re-announces the station. Separately, **Ctrl+Up** and **Ctrl+Down** only adjusted the volume while the favorites tree had focus, because everywhere else they relied on a bare Ctrl+arrow menu accelerator, which Windows does not deliver reliably; they are now handled in the frame's key hook, so they work from any focus -- except inside a text field, where Ctrl+arrow still edits text.
- **"Copy What's Playing" and "What's Playing - Review and Copy" now always answer you (#1282).** With a station playing, both commands could return to the main window having done nothing at all -- no window, no copy, no message -- while with nothing playing they spoke a sensible message, which made the bug look inverted. Three faults were behind it: a *missing* track title was treated as "nothing is playing" (normal for the first seconds of a station, for a stream whose metadata tap is refused, and for every station when track announcements are off); the fallback lookup's failure path was silently swallowed; and in the standalone app a successful copy reported failure. Now: if a station is on, both commands fetch the title first ("Checking what's playing..."), then copy it or open the review window; a stream with no titles says so and still opens a window naming the station; a failed fetch is reported instead of swallowed; and the copy confirmation names what it copied.
- **Announcements now reach your braille display (#1283).** A braille user reported that status and informational messages Quill Radio speaks -- What's Playing (Ctrl+T), a finished Radio Reading Services update -- never appeared in braille. The diagnosis was blunter than the report: nothing had ever been sent to a braille display at all. Braille is now routed at the same choke point as speech, so every message is fixed at once. Three rules govern it: braille never costs speech (an unplugged display, a reader that rejects the call, a bridge without the capability -- all degrade to "spoke but did not braille", never to silence); nothing is truncated, because clipping would drop the end of a track title; and an identical message inside two seconds does not steal the display twice, since a flash message replaces whatever is under your fingers. And a *burst* of different messages no longer flickers past faster than cell one can be read -- the first message of a quiet period still writes instantly, and anything landing within the next 150 ms settles to the newest instead of each shoving the last aside (errors are exempt and always write through at once). Turn it off with **Show announcements in braille** in Preferences > Accessibility.
- **Repeat Last Announcement, and an Announcement Self-Test.** Speech is gone the moment it finishes, so **Repeat Last Announcement** (Command Palette) brings the last thing Quill Radio said back. **Announcement Self-Test...** announces a phrase and then tells you which channels actually delivered it and which backend served each, so "braille is broken" and "no display is connected" stop looking the same. Quill Radio also gains its own sound cues, all disableable and overridable from a sound pack.
- **Export Favorites to Playlist (#1249).** New **Station > Export Favorites to Playlist...** writes your stations to an extended-M3U playlist you can hand to any media player, share with someone, or keep as a plain-text backup outside Quill Radio. It is the twin of Import Stations from Playlist, and the two round-trip. (M3U is a flat format, so folder structure is not carried -- exactly as import discards it.)
- **Output Device on a menu, with a shortcut (#1253).** **Audio > Output Device... (Ctrl+Shift+D)** picks the sound card the radio plays through without opening full Preferences. It applies immediately and is stored in the same place the Preferences setting uses, so the two always agree. (Needs the mpv playback engine, like the Preferences setting.)
- **Report Bad Station (#1218).** RadioBrowser hides stations its own checker believes are dead, so a station that plays for the directory but fails for you is one only you can flag. **Report Bad Station...** on a station's context menu (Browse Stations and Search Stations) opens the normal Report a Bug flow pre-filled with that station's details -- name, stream, source, country -- so the report is complete on the first message. The body carries station metadata only: never your name, email, or file paths.
- **The scheduled-recordings list is ordered by when each recording next occurs (#1220)** -- soonest first, rather than the order you entered them -- and each row shows the stream's host in brackets, so two similar entries (or a duplicate that still points at the original station) are easy to tell apart. After you add or save an entry, focus moves to it in the list and the form clears, so you are never left on the Add button wondering whether it worked.
- **An interrupted recording ends up as one file.** Reconnecting into a "(part 2)" file already worked; putting the pieces back together did not, because nothing ever did it. A stream that dropped twice during a show left the listener with three separate files -- three trips through a folder to hear one programme, in the right order, hoping the numbering was what it looked like. Quill Radio now stitches them when the recording finishes, under the name you expected. The join runs through FFmpeg's concat demuxer as a straight stream copy: no decoding, no re-encoding, so not a single bit of audio quality is lost and even a three-hour overnight capture is done in seconds. The order of operations is the whole point of the design -- the joined recording is written to a private working file, checked that it exists and is plausibly sized against the parts it came from, put in place in one atomic step, and only *then* are the continuation files removed. At no moment does the audio exist in fewer than one complete form, so an interruption anywhere, crash included, leaves you either the parts or the finished recording, never neither. Every failure path is the safe one: mismatched formats, a missing part, FFmpeg absent, a non-zero exit, a short output -- all leave every part exactly where it was. And you are told which happened rather than left to discover it in the folder later: "Joined 3 parts into one recording", or "Kept 3 separate parts" and the reason.
- **A recording that has stopped recording is noticed, even when nothing reports a problem.** The recorder had two liveness signals, and both depend on FFmpeg noticing something: its own read timeout, and watching for the process exiting. A stream can defeat both -- a server that holds the socket open and dribbles keep-alives, a proxy that answers reads with nothing useful -- leaving FFmpeg alive and apparently healthy while the output file stops growing. The recording sat in the list looking perfectly normal and captured silence. There is now a third check that deliberately does not ask FFmpeg anything: it watches the file's **size**. Audio being recorded makes a file grow, always, in every format Quill Radio writes. So a file that has not gained a byte across four consecutive checks -- roughly a minute -- is not recording, whatever the process table says, and it is handed to the existing drop path to reconnect and continue or stop and save what it captured. Nothing about the old signals was removed or weakened; this one sits alongside them. It takes a sustained run of flat checks, never one, so a slow network, a disk flush landing just after a sample, or a station's own rebuffering cannot trip it -- and it is never applied to a recording you have just asked to stop, which is *meant* to stop growing.
- **Recording filenames follow the computer's current time zone (#1223).** Filenames were stamped with the time zone in force when the app launched, which Windows caches for the life of a process. Change the computer's time zone (or ride a daylight-saving rollover) while Quill Radio is running and new recordings are named with the new local time straight away -- no restart.
- **Quillins in Quill Radio.** Quill Radio can now run **Quillins** -- QUILL's small, sandboxed, permission-gated add-ons -- from its own **Quillins** menu, not just inside the editor. A Quillin declares which apps it targets, so only add-ons written for the radio appear here. One thing a radio Quillin can do is contribute an extra **station directory**, which then appears alongside RadioBrowser and the others when you search; a directory provider returns rows from its own storage or a bundled list and makes no network call of its own. Quillins are off in Safe Mode, and third-party Quillins remain disabled in this release.
- **Winamp's classic keys work in the Recordings player (#1344).** If you came to Windows audio through Winamp, its classic-skin main-window keys are still in your fingers -- and until now the Recordings window answered to exactly two of them (Ctrl+Up and Ctrl+Down for volume). The whole transport set is now live on the keys you already know: **X** play, **C** pause and unpause, **V** stop, **Shift+V** stop (Winamp's fade-out; this player has no fade, so it stops cleanly rather than pretending), **B** next recording, **Z** previous, **Left/Right** back and forward 5 seconds, **Shift+Left/Shift+Right** 30 seconds, **T** to swap between elapsed and remaining time, **J** to jump to a recording by typing part of its name, **Ctrl+J** to jump to a time (`90`, `1:30`, or `1:02:03`), and **L** to open. Every one of them announces what it did, so you never have to guess whether the key landed. Two deliberate differences from Winamp, both documented: **Ctrl+T** stays What's Playing, which is worth more in a radio app, so the elapsed/remaining toggle sits on plain **T**; and **Up/Down** keep moving through the list, which is what Winamp itself does in its Playlist Editor -- and this list is a playlist editor by any other name. Seeking needs a timeline, so on a live stream (or the classic Windows Media engine) the seek keys say why they cannot move instead of doing nothing. A letter typed into a text field is never swallowed. Turn the letter keys off with **Winamp-style playback keys in the Recordings player** in Preferences if you would rather use them for list typeahead; volume is unaffected. Shuffle, repeat, and stop-after-current are not included: all three describe a play queue the recordings list does not have yet, and a key that only looks like it worked is worse than no key. The map itself is a shared, wx-free module, so the standalone Media Player and Cast can adopt exactly these keys rather than growing their own. (`quill/ui/radio/winamp_keys.py`, `quill/ui/radio/recordings_manager_dialog.py`)
- **The Command Palette says which way every toggle is currently set (#1383).** Two people asked for this about **Announce Track Titles**, which now reads "(currently On)" or "(currently Off)" -- but the palette has no checkmark column at all, so *every* on/off command had the same problem: the label read identically either way, which is the one thing you opened the palette to find out. All of them now carry their state, refreshed each time the palette opens. (`quill/ui/main_frame_palette_labels.py`)
- **Spotify (experimental, ships dark).** Quill Radio can play from Spotify through Spotify's own Web Playback engine. It is off by default and hidden until you deliberately turn it on: on a normal install there are no Spotify menu items, no settings, and nothing reaching Spotify's servers. Lighting it up takes four separate things -- a signed unlock code, a paid **Spotify Premium** account (Spotify only streams audio to Premium subscribers), your own Spotify Client ID, and the Edge WebView2 runtime that ships with Windows. Sign-in tokens are stored in the Windows credential vault, never in a plain file or a log. Spotify audio is copy-protected, so a Spotify selection can be played but never recorded, and the whole feature is off in Safe Mode.


### Also new to you: everything from 2.2.0 (landed 2026-07-24, never published)

2.2.0 was built and never released, so for anyone upgrading from 2.1.2 the whole
of it arrives here too -- a different delivery model, two entirely new kinds of
station, song history, a volume that stays put, and braille output for every
message the app speaks. It is kept under its own heading below rather than
merged line-by-line into the 3.0 list, because "what landed when" is worth being
able to see.

#### The 2.2.0 work, in full
Everything since 2.1.2, in one release. All in the shared `quill` package, so QUILL gets these too.

- **A real multi-window model -- the menu bar never disappears again.** The heavy surfaces -- **Browse Stations**, **Search Stations** (Internet Radio), **Manage Favorites**, **Schedule Recording**, and the **Weather Center** -- are now modeless windows that each carry the full menu bar, instead of dialogs that hid the menus and (for the modal ones) locked you out of the main window. Opening one no longer "loses" the menu bar (the root cause of a reported disappearing-menus bug), and you can keep several open at once. A new **&Window** menu lists every open window, numbered in the order you opened them. Move between them with **Ctrl+Tab** (next) and **Ctrl+Shift+Tab** (previous, cyclic), or jump straight to one with **Ctrl+1** through **Ctrl+9**. Each window opens only when you want it; closing one returns focus to the window you came from, with an "Entered ..."/"Exited ..." cue and focus placed on the surface's primary control. Built on a pure, unit-tested `WindowRegistry` (open order + numbering + cyclic navigation) with a thin wx `WindowManager` that installs the shared menu, the accelerators, and register/unregister on show/close -- the same classes fall back to the classic modal dialog when hosted inside QUILL, so one implementation serves both. (`quill/ui/window_manager.py`, `quill/ui/window_menu.py`, and the `windows=` path in each radio surface)
- **Back up and restore your stations and settings (#1193).** New **Station > Back Up Stations and Settings...** and **Restore from Backup...** save everything -- favorites, settings, wake timer, recording schedule, and optionally your recorded audio -- to one portable `.qrbackup` file, and bring it back on a new device or after a reinstall.
- **Ctrl+T opens the Now Playing window.** **What's Playing?** (Ctrl+T) now opens a reviewable, focusable Now Playing box -- arrow through the title and artist, copy them -- instead of only speaking the title once. It falls back to speaking the title when no track info has arrived yet.
- **Each favorite has a Station Details view.** Shift+F10 on a favorite, then **Station Details...**, opens the same reviewable, copyable window the search results use -- the station's source, stream, format, and country.
- **"Radio Browser" reads clearly, and you can browse it by genre (#1194).** The Search source filter reads **Radio Browser** (two words) instead of the run-together "RadioBrowser," which a screen reader could make sound like it had gone missing. Browse Stations also gains a **Radio Browser (by Genre)** branch, so you can walk the Radio Browser directory by genre, not only search it.
- **Favorites keep a rolling backup.** Every change that alters your favorites first snapshots the previous version into `backups/radio-favorites` (the last 20 are kept), so a bad edit can be rolled back. Radio favorites previously had no backup of any kind.
- **Rearranging favorites never scrambles a hand-arranged list (#1186).** Pressing Move up/down (Alt+Shift+Up/Down) from a sorted A-Z/Z-A view switches to manual order -- revealing your saved order, announced "Switched to manual order" -- and moves the station within it. It no longer overwrites your stored order with the alphabetized view first, which could silently destroy a hand-arranged list with no way to get it back. Only the sort setting changes; your order is preserved.
- **Mark and Move a favorite in one step (#1190).** A favorite's context menu (Applications key / Shift+F10) gains **Mark for Move**; then, on any destination, **Move Marked Above** or **Move Marked Below** drops the marked station straight there (adopting the destination's folder) -- no more nudging up/down many times. On the main favorites list and in the Favorites Manager, mirroring its Mark for Move.
- **Exit really exits (#1193).** Choosing Exit -- from the menu or the system tray -- now quits for real instead of bouncing back into the tray when your close setting was "minimize to tray."
- **The menu bar is reachable the instant the app opens (#1193).** Pressing Alt right after launch now opens the app menu instead of the window's system menu; keyboard focus lands inside the window as soon as it appears.
- **NOAA Weather states show the stations they promise.** A state under Weather / NOAA that read "9 items" could still expand to nothing, because the folder count and the station list came from two different data sources. Both now come from the same directory, so a state's count always matches what expanding it shows.
- **Weather is worldwide (#1187).** The Weather menu could only find and forecast US places; location search now resolves anywhere ("Brno, Czech Republic" and beyond), and non-US locations get a real current-conditions + up-to-16-day forecast (with air quality) from the keyless Open-Meteo service, while US locations still use the authoritative NWS report. Local watches/warnings remain US-only (NWS), noted on worldwide reports.
- **Browse no longer yanks your cursor into the station list (#1188).** Expanding a country or genre in Browse Stations used to jump the cursor straight into the station list; it now stays on the folder you expanded (the count is still announced) so you arrow down when you are ready.
- **"Install and restart" no longer hangs (#1191).** The self-update helper launched detached, so its wait-loop spawned a stray visible terminal that stole focus and stalled the update; it now runs in a single hidden console the children inherit, so Install-and-restart completes cleanly.
- **A View menu with a Station Details toggle.** New **View > Show Station Details** shows or hides the read-only details box in Browse Stations and Search Stations; the choice (default on) is persisted in `RadioHistory.show_station_details` and honored by both surfaces via a `show_details` parameter.
- **A focusable, arrow-navigable status bar.** New **View > Show Status Bar** (default on, `RadioHistory.show_status_bar`) adds a status strip along the bottom of the main window with live cells for Now Playing, Volume (with a Volume Boost indicator), Recording, Sleep timer, Favorites count, and the time. **F6** moves focus into it (a second F6, or Escape, returns to the favorites tree); Left/Right arrow across cells with Home/End jumping to the ends; Enter/Space activates a cell (Now Playing -> What's Playing window, Volume -> mute, Recording -> record toggle, Sleep timer -> timer dialog); each cell has a right-click context menu (play/pause, mute, volume up/down, Volume Boost, stop all recordings). Implemented as a self-contained `quill/ui/radio/status_bar.py` (`RadioStatusBar`) so the standalone and the embedded QUILL radio share one bar and `apps/radio.py` only wires it.
- **More on the View menu: Sort Favorites, Expand/Collapse, Text Size.** **Sort &Favorites** (Ascending / Descending / Unsorted) surfaces the sort order that was previously only in Preferences, one keystroke away and with its current value shown. **Expand All Folders** / **Collapse All Folders** open or close every favorites folder at once. **Text Size** (Normal / Large / Larger, `RadioHistory.ui_font_scale`) scales the favorites tree, buttons, now-playing line, and status bar for low-vision listeners.
- **The Manage Favorites dialog's Move buttons work from the A-Z view.** Move Up, Move Down, Move Above, and Move Below in the Favorites Manager were disabled unless the folder was already in manual order, so from the default Ascending sort they did nothing. They now switch to manual on the first move (revealing your saved order) and move the station within it -- exactly like the main list's Alt+Shift+Up/Down -- without overwriting your stored order with the alphabetical view, so a hand-arranged list is never lost.
- **Quill Radio keeps the computer awake while it plays or records.** Windows could drop into standby during a long listen or a scheduled recording, cutting the audio off. A new Preferences checkbox, **Keep the computer awake while playing or recording** (on by default, `RadioHistory.prevent_sleep`), asks Windows not to sleep while a station is playing or a recording is running, releasing that request the moment nothing is active. The screen may still turn off; only system standby is held back. Windows only (`SetThreadExecutionState`).
- **Audio no longer keeps playing after you exit (#1195).** On the real exit path the mpv playback engine only soft-stopped and left its final teardown to a window event, so audio could outlive the app. It is now hard-stopped deterministically on shutdown. (Note: Ctrl+W and the window X still *minimize to the tray* by design and keep playing -- use Exit to quit.)
- **Custom stations can be added to Favorites (#1205).** Adding a custom station saved it but the favorites list didn't visibly update, so it looked like nothing happened. The list now refreshes immediately after you add a custom station.
- **Add TuneIn stations to Favorites from Browse Stations (#1210).** TuneIn stations resolve their stream only when played, so **Add to Favorites** was missing for them in Browse Stations. It now resolves the stream on demand and adds the station, via the context menu or the Add to Favorites button, like every other source.
- **Delete all favorites in one step (#1201).** The Favorites Manager gains a **Remove All...** button that clears every favorite (folders are kept) after a confirmation that defaults to No. A backup is snapshotted first, so it can be undone.
- **Browse Stations picks up new listings after an in-place update (#1207).** After updating in place, the previous version's station-directory cache -- still inside its freshness window -- could keep showing the old listings instead of the newer bundled directory. The cache is now bypassed when the bundled directory is newer, so new categories and stations appear right away (a directory you refreshed yourself still wins).
- **Alt+S presses Stop, not the Stations menu (#1208).** The Stop/Play button advertised Alt+S / Alt+P, which collided with the Station and Playback menu mnemonics (the menu won, so the button never fired). The button no longer claims a colliding shortcut and announces the reliable transport key, **Ctrl+P**, which works from anywhere.
- **New Folder (Ctrl+Shift+E) works from the favorites tree (#1211).** The shortcut was advertised but a focused favorites tree swallowed it before it could fire; it is now handled app-wide, so Ctrl+Shift+E opens New Folder regardless of focus.
- **Schedule a recording in hours and minutes (#1213).** The Schedule Recording length was a single "minutes" box (up to 1440). It is now two fields -- **Hours** (0-24) and **Minutes** (0-59) -- so a three-hour show is "3 and 0" instead of "180". The stored value is unchanged (total minutes), so existing schedules are untouched; a length of zero is rejected.
- **Adjust the volume by arrowing a slider in the Tab order (#1214).** A **Volume** slider now sits among the main-window buttons, so you can Tab to it and use the arrow keys to change the volume while listening -- alongside the existing Ctrl+Up/Down and the status-bar Volume cell. It stays in step with those other paths (and with per-station volume memory).
- **Song information shows for more stations (#1215).** Some stations -- notably HLS streams, and a few ICY hosts other players still show a song for -- put the current track in mpv's parsed metadata (`icy-title` / `title`) while leaving `media-title` as the bare URL, so the now-playing title (and What's Playing / Ctrl+T) came up empty. The engine-native title read now consults that metadata map as well as `media-title`, so the song is spoken and shown where it was previously missed.
- **How Quill Radio is delivered changed: the QuillVille Runtime, installed once per user.** Quill Radio, QUILL, Quill Weather, and QUILL Audio Studio now share one Python engine -- the **QuillVille Runtime** -- installed once and reused by every app. Install any one app and every app you add afterwards starts instantly. The runtime is reference-counted and removed only when the last app that needs it is uninstalled. (Two light downloads that came with it during development -- a Companion zip and a thin "Lite" installer -- were retired before the final release; see Final release changes above.) The full portable zip (`Quill-Radio-Portable-<version>.zip`) is unchanged: still completely self-contained, with its own Python and bundled ffmpeg and mpv.
- **A native launcher, and a friendlier relationship with antivirus.** Earlier versions used a renamed and modified copy of Python's `pythonw.exe` as the launcher -- a pattern some antivirus tools flagged as a false positive. That pattern is completely gone: `QuillRadio.exe` is now a tiny, genuinely-compiled native program that starts the app on a real, unmodified Python, and the bundled Python is the official unmodified build. (Releases are code-signed from 3.0.0 on.)
- **The QuillVille menu (Alt+Q) -- one standard cross-app switcher.** Quill Radio, QUILL, and Quill Weather each carry the same top-level **QuillVille** menu, listing every family member so you can jump to any of them from the same place in every app -- each opening in its own window. Functional menus keep their descriptive names (the **Weather** menu stays "Weather", which a screen reader can find by its first letter); QuillVille is the family-navigation menu, which is what a brand name should label. Because each app is single-instance, opening one that is already running just brings it forward. Quill Radio's Weather menu also offers **Open the Quill Weather App**.
- **Show or hide Quill Radio from any program with Ctrl+Alt+Shift+R.** A system-wide keystroke tucks the window to the tray, or brings it back and focuses it, even while another program has focus -- so a radio that lives in the tray is always one key away without hunting for the tray icon. Hiding leaves the app fully running (playback and recording continue), and the toggle speaks "hidden to the tray" or "shown" so a press from another window still tells you what happened. Each app in the family gets its own chord so they never collide: **QUILL is Alt+Shift+R, Quill Radio is Ctrl+Alt+Shift+R, Quill Weather is Ctrl+Alt+Shift+W.** Windows only, and best-effort: if another program already owns the chord, that chord stays theirs and Quill Radio simply does not grab it -- nothing breaks.
- **Customize Features -- turn whole areas of Quill Radio on or off.** A new **View > Customize Features...** lists the app's switchable areas -- the **Recording** and **Weather** menus -- each with a description; unchecking one omits its whole menu (and every command under it) the next time the app opens, so you can trim Quill Radio to just what you use. Every area defaults to on, so a newly added area is enabled until you turn it off. The tray menu got richer too, gaining Play/Pause, Stop, and the sibling-app launchers.
- **Start Quill Radio with Windows.** A new **Station > Start Quill Radio with Windows** checkbox adds (or removes) a per-user autostart entry so Quill Radio launches at sign-in -- the same reliable, no-elevation mechanism QUILL itself uses.
- **Weather Guardian -- background alert monitoring, with spoken warnings and a sounder.** **Weather > Start/Stop Weather Monitoring** (Ctrl+Shift+M) watches one US location's active watches, warnings, and advisories on a timer and **speaks each newly-issued alert as it appears** -- with forced, interrupting speech for tornado and flash-flood-level (Urgent and above) events -- and announces when they all clear. It keeps running while the window is minimized to the tray, auto-resumes on launch, and shows a system-tray toast for each new alert. A **severe-weather mode** automatically tightens the poll (down to the National Weather Service's 30-second courtesy floor) while any alert is active, then relaxes back -- near-real-time alerts on the free NWS feed with no push service. **Pause/Resume Alert Checks** snoozes the watch without turning it off. New alerts play a distinctive bundled chime you control in **Weather > Settings**: turn the sound off entirely (alerts are still shown and spoken), choose your own `.wav` with a **Play** button to hear it before saving, and set how many times it plays per alert (1-10). **Weather > Test Alert** demonstrates the full experience in one command -- the spoken text, the sound honoring your settings, the tray toast, and the alert dialog -- all clearly marked as a **TEST**, touching neither the network nor the monitor's real state, so you can confirm what a warning will sound like before one ever arrives.
- **More weather to read: an hourly forecast, the moon, and the local time there.** The Weather Center gains an **Hourly forecast** pane -- temperature, conditions, and chance of precipitation for each upcoming hour -- which you arrow through like the daily outlook, with a configurable length (default 24 hours, 0 turns it off). Current conditions and every day of the extended outlook now include the **moon**: its named phase, percent illuminated, and that day's moonrise and moonset, computed on your machine with no extra network call. And Weather Now and Quick Weather lead with the location's **own local day and time** ("The local time there is Thursday, April 27, 9:51 AM."), so checking the weather in another city also tells you what time it is there. Each is a toggle in Weather > Settings.
- **Every destructive question now defaults to No.** Remove Favorite, Delete Folder, Remove Recording, Remove All Favorites, and Reset Sound Enhancements all opened with **Yes** as the default button, so pressing Enter reflexively destroyed the thing. They all default to **No** now: Enter is always the safe answer, and you choose Yes deliberately. An automated check in the build fails if a destructive Yes-default is ever added again, so this stays fixed. (Twenty-seven confirmations across the family were changed; these are Quill Radio's.)
- **Launching Quill Radio no longer crashes on a stray keystroke (#1203).** A key pressed at the wrong moment during startup could take the app down before its window ever appeared, because a global key hook could fire before (or after) the parts it inspected existed. All three of its checks are now guarded, with a regression test.

## 2.1.2 -- 2026-07-20

A fast-follow fixing three reported issues, two of them from 2.1.1. All in the shared `quill` package, so QUILL gets them too.

- **"Install and restart" works again (#1183).** One-click updating failed with "Could not install the update automatically: total uncompressed size exceeds 536870912 bytes (possible decompression bomb)" and left you to update by hand. The update installer shares a decompression-bomb guard sized for documents (512 MB), but a full Quill Radio bundle -- Python, ffmpeg, and the mpv engine -- unpacks to more than that, so the guard refused the genuine update. The self-update now allows a full app-sized download (it only ever runs on Quill's own verified release, and still rejects a truly abnormal archive), so **Install and restart** applies the update and relaunches as intended.
- **Your favorites keep the order you put them in (#1168, #1178).** After updating from an older version, a carefully hand-sorted favorites list could rearrange itself into A-Z on the first launch. The Favorites sort-order setting (added in 2.0.2) was defaulting an older, orderless save to Ascending. Quill Radio now treats a pre-2.0.2 favorites file as **Unsorted**, so your manual order is preserved across the upgrade. (If a previous update already re-sorted you, your original order is still intact underneath -- choose **Unsorted** in Preferences to bring it back.)
- **A Speech Hub crash is fixed and locked out.** Opening the Speech Hub's Dictation (Offline) tab on 0.9.0 beta 2 could crash with a "missing required arguments" error; it was fixed in beta 3, and a test now guards it so it cannot return. (Shared `quill` fix; affects the embedded QUILL app.)

## 2.1.1 -- 2026-07-19

NOAA Weather Radio becomes a real, authoritative directory instead of a name search, your local transmitter is one keypress away, and a new Radio Reading Services category brings the audio information services for blind and print-disabled listeners into Browse and Search. Both ship a bundled snapshot, so both work completely offline. All in the shared `quill` package, so QUILL gets them too.

- **NOAA Weather Radio is now an authoritative directory, not a name search.** The **Weather / NOAA** branch in Browse Stations used to be a fuzzy name search of the community RadioBrowser directory; it is now powered by the **WeatherIndex** directory (api.wxindex.org) of actual NWR transmitters. Browse **state by state** -- each state lists its real transmitters, named with call sign and frequency ("KHB36 162.550 MHz Manassas") -- and press Enter to play the best available internet re-stream. Favorites, recording, and scheduling all work on these stations unchanged.
- **Search understands weather-radio geography.** A search that looks like a **SAME code** (the 6-digit county code a weather-alert radio uses), a **call sign** (`KHB36`), or a **"County, ST"** or state name routes to the authoritative directory and returns exact transmitters, blended into the normal results list. Free text still searches the regular directories.
- **Your local NOAA Weather Radio, one keypress.** **Weather menu > Listen to your Local NOAA Weather Radio** resolves the transmitter covering your saved Weather location (matching your county first, then the nearest covering transmitter by coordinates) and plays it. If no Weather location is set, it says how to add one instead of failing silently.
- **The directory works offline and survives the API going away.** A three-tier resolver backs every NOAA feature: the live WeatherIndex API first, then an app-data cache of the last successful pull, then a **bundled snapshot of the complete directory -- 1,035 transmitters across every state and territory** -- shipped inside the app. A fully offline machine still browses, searches, and resolves the local transmitter. **Weather menu > Update NOAA Weather Radio Directory** pulls the newest directory on demand into the cache (announcing the result); the bundled snapshot is never overwritten, so there is always a floor to fall back to. Live pulls are blocked in Safe Mode, like every other network source.
- **New: Radio Reading Services -- the human newspaper, on the radio.** A new **Radio Reading Services** branch in Browse Stations lists the audio information services that read newspapers, magazines, and local information aloud for people who are blind or print-disabled -- WRBH 88.3 Reading Radio, Sun Sounds of Arizona, CRIS Radio, the Connecticut Radio Information System, KPBS and WKAR's reading services, ACB Media 1-5, the NFB Radio Network, Voice Corps, and more. **20 vetted services are bundled**, so the list is there even offline; they are also blended into station **Search** (matched by name, tag, or state), and **Station > Update Radio Reading Services** refreshes the list on demand from the community RadioBrowser directory (off in Safe Mode). Play, favorite, record, and schedule them like any other station.
- **iHeart joins Browse Stations.** iHeart used to be searchable but not browsable. A new **iHeart** branch in the Browse Stations tree now groups iHeart's live stations by **genre**, and within each genre by an **A-Z** sub-directory, every level loading only when you open it. Expand a genre, expand a letter, press Enter to play -- and favorite, record, or schedule it like any other station.
- **Find in this folder.** Browse Stations gains a search box that searches from the folder you are on **downward only** -- one genre, one state, one source -- so results stay small instead of searching everything. Type a name, press Enter, and matching stations appear as a flat list under that folder; **Clear** returns you to the folder you searched from. It loads that folder's stations to search them, bounded so a search from a very large branch stays quick.
- **Fix: the Source filter in Search Stations now shows a station under every directory it appears in.** A SomaFM channel that RadioBrowser also carries was being merged to a single result, so choosing **SomaFM** in the Source dropdown could hide it even though it was clearly a SomaFM station. Search now remembers every directory a merged station came from, so Groove Salad shows up whether you filter by SomaFM, RadioBrowser, or TuneIn.
- **Fix: NOAA Weather Radio Browse no longer shows empty states.** Online, opening a state in the Weather / NOAA branch could show nothing and skip to the next state -- every state -- because the live directory returns a feed count but not the feed itself. Browse now reads each state's playable transmitters from the full directory (bundled or refreshed), lists only states that actually have a re-streamed transmitter, and shows each state's playable count. It works online and offline.
- **Fix: Radio Reading Services shows all the bundled services.** The list could shrink to a handful because a live refresh replaced the curated, hand-vetted bundle with a narrower search. The full bundled list is now always shown, with any newly discovered services added on top.
- **Fix: iHeart genre A-Z order, and live favorites.** In the iHeart branch, numbers (0-9) now come before A, and stations within each letter are alphabetised. And a favorite you add while Browse Stations is open now appears in its Favorites branch right away.

## 2.1.0 -- 2026-07-19

Adds one-click updating and a round of feedback fixes: a re-launched Quill Radio comes to the front instead of opening a second copy, the Record button shows when you are recording, volume changes stop being chatty with a screen reader, the Country list in Browse Stations no longer loses focus, the raw-stream recording format hides its irrelevant bitrate control, and station search finds more stations by branding and call sign. All in the shared `quill` package, so QUILL gets them too.

- **A whole new way to browse -- one unified tree of every source.** "Browse Stations" is now its own dedicated, search-free window: a single tree whose top-level branches are the sources -- **Popular Stations**, **Weather / NOAA**, **ACB Media**, **NFB Radio**, **SomaFM**, **TuneIn** (its real folder tree: Music, Talk, Sports, Local, ...), **Community M3U (Music Genres)**, and the **Xiph / Icecast Directory**. Expand a branch and its stations load on the spot (genres and folders expand another level first); press **Enter** to play the highlighted station, and **Shift+F10** (or right-click) opens a rich menu -- Play/Stop, Add/Remove Favorite, Copy stream link, Open website -- with a **Refresh** button to re-pull a source. It reads like a media library, not a search form. Browsing is now a distinct experience from **Search Stations...**, which keeps the familiar name/tag/country search box. (Kelly)
- **A new top-level Weather menu -- official weather, read as text.** Quill Radio now has a **Weather** menu backed by the free, no-account **National Weather Service** (api.weather.gov). **Search** a location by ZIP code, city, county, or address and pick from a list of matches (so same-named towns are easy to tell apart), then open **Weather Now** to read -- as plain, arrow-navigable, copyable text -- any active **watches, warnings, and advisories** first (with the full official instructions), then current conditions, then the forecast, plus an **extended daily outlook** of **up to 16 days** (10 by default), further than the National Weather Service's own 7-day forecast. Current conditions are complete and warm: temperature, feels-like, sky, humidity, dew point, wind and gusts, cloud cover, barometric pressure, visibility, chance of precipitation, sunrise, sunset, the ultraviolet index, and air quality -- **each one can be turned on or off in Settings**, and every value is written out for speech ("the wind is blowing from the west-northwest at 5 miles per hour", not "WNW 5 mph"). Observation times are shown in the location's own time zone. Manage places with **Add Location** and **Remove Location** (or the Delete key). **Quick Weather** speaks a one-line summary without opening a window, and **Active Alerts** jumps straight to the alert list. A rich **Settings** dialog controls units, how many forecast periods and outlook days show, which current-conditions details appear, which alert severities appear (and events to hide), the refresh interval, and what the Quick Weather line includes. Everything comes from free, no-account sources (the National Weather Service, plus Open-Meteo for the extended outlook and air quality, and OpenStreetMap for location search). This release shows weather as text; spoken weather with per-alert voices is a later phase. A safety note, shown in the app: Quill Weather is an additional accessible tool, not a replacement for a NOAA Weather Radio, Wireless Emergency Alerts, or local emergency instructions.
- **Your Favorites are the first branch in Browse.** The Browse Stations tree now opens with a **Favorites** branch at the very top -- your saved folders and streams, built instantly from local data -- so you can jump straight to a folder or a station without wading through the directories. Right-click any source folder (a genre, a TuneIn folder) and choose **Add All Stations to Favorites** to file its whole loaded list at once. And the **Play button now reads "Stop"** while the highlighted station is the one playing, so it's a clear live toggle, matching the context menu.
- **Weather / NOAA stations.** A new Weather / NOAA branch lists **NOAA Weather Radio (NWR)** internet re-streams -- real NWR transmitters (with their call sign and frequency, e.g. "NOAA Weather Radio KHB36 Manassas 162.550 MHz"), found by name in the community RadioBrowser directory -- browse, play, and favorite them like any other station. (NOAA has no audio API of its own -- NWR is broadcast over-air on VHF -- so these are the online re-streams listeners share; searching by name reliably surfaces the genuine NWR ones.)
- The Music Genres catalog is fetched live on demand from the public **m3u-radio-music-playlists** collection by **junguler** (https://github.com/junguler/m3u-radio-music-playlists) -- with thanks; nothing is bundled or redistributed, the lists are read on demand the same way the other directories are.
- **NFB Radio on the Station menu.** The National Federation of the Blind Radio Network (NFBRN) is a single stream, so it sits on the **Station menu right next to ACB Media** -- one selection to play it -- rather than in the browse list.
- **Reorder favorites from the keyboard.** **Alt+Shift+Up** and **Alt+Shift+Down** move the selected favorite within its folder, the way you'd move an item in Microsoft Teams -- and it tells you where it landed ("Moved down, now above WABC"). If your favorites are sorted A to Z, pressing the reorder key now simply **switches them to manual order and moves** (keeping the order you were looking at), instead of refusing. The Manage Favorites dialog's Move Up/Down buttons still work too.
- **SomaFM search ignores spacing and punctuation.** Searching a SomaFM channel by a slightly different spelling -- "GrooveSalad", "groove-salad", or even "salad groove" -- now finds "Groove Salad", where before only an exact substring matched. (Kelly)
- **Update in one click -- Quill Radio installs it and restarts itself.** When an update is available, choose Download, then **Install and restart now**: Quill Radio applies the update (extracting the new portable files over your folder, or running the installer silently) and relaunches automatically, keeping all your favorites, recordings, and settings. No more closing the app, unzipping, and swapping folders by hand. Shared across every Quill app.
- **Quill Radio no longer opens a second copy of itself.** Launching Quill Radio while it is already running -- including when it is sitting in the system tray -- now brings the running window to the foreground instead of starting a second instance. (#1152)
- **The Record button shows when you are recording.** Once a recording starts, the main-window Record button reads "Stop Recording" (and switches back to "Record" when recording stops), so it is unmistakable that a capture is in progress. Recording has no pause, so it is a Record/Stop toggle. (feedback)
- **Volume changes are quiet again with a screen reader.** Pressing Ctrl+Up / Ctrl+Down while a favorite plays used to re-announce the station name (and a track title) on every step, because saving the station's remembered volume rebuilt the favorites list underneath you. The volume is now saved without touching the list, so you hear just "Radio volume 60". (#1154)
- **The Country list in Browse Stations keeps focus while you arrow through it.** Arrowing the Country dropdown fired a search that yanked focus into the results list on the very first Down arrow. A finished search now moves focus to the results only when you explicitly run it (the Search button, or Enter in a text field); picking from a dropdown leaves focus where it is so you can keep arrowing. (feedback)
- **The raw-stream recording format no longer shows a bitrate control.** A raw stream is copied bit-for-bit with no re-encoding, so a bitrate does nothing for it. Recording Settings now hides the Quality (bitrate) control for the Raw stream format (and the lossless FLAC/WAV formats) and shows it only for the lossy MP3/OGG formats that honour it. (#1155)
- **Station search finds more stations by branding and call sign.** iHeart search is now punctuation-insensitive across a station's name, page slug, and numeric id, so "103.1 Austin", "1031 Austin", and the station id "8403" all find the same station that "103.1 Austin's 80s Station" used to miss. (#1156)
- **"Can't exit after recording" confirmed fixed and regression-locked.** The report of Quill Radio becoming impossible to exit after a recording (#1153) was the Alt+F4/Exit freeze already fixed in 2.0.1; every shutdown step is non-blocking and a re-entrant close is guarded. It now has a regression test so it cannot come back.

## 2.0.2 -- 2026-07-18

Adds concurrent recording, live Sound Enhancements preview, OptiLab broadcast polish, fixes the 2.0.1 channel mode, and adds two requested favorites features.

- **Sound Enhancements now preview live, and every setting is per-station.** Moving any control in Playback > Sound Enhancements -- the EQ sliders, Even Out Volume, Channel mode, Night mode, and the new broadcast polish -- is heard on what's playing right away, without pressing OK (live on the default mpv engine, one reconnect on the Windows Media engine once the change settles). OK keeps and saves the change; Cancel/Escape reverts to how it was when the dialog opened. And every one of those settings is now remembered per station as well as shared: open the dialog while a favorite is playing to give that station its own sound (channel routing, night mode, broadcast polish, EQ), or with nothing playing to set the shared default -- previously only the EQ, compressor, and channel mode were per-station while night mode was shared-only.
- **Broadcast polish (OptiLab).** Sound Enhancements gained a one-touch "broadcast polish" section with three modes -- **Podcast Leveler** (speech), **Stream Polish** (music), and **Smooth Limiter** (clean peak control) -- plus an **Input** trim (0 dB by default) and an **Auto-Adapt** amount, and a checkbox to bypass the whole thing while keeping your chosen mode. It levels, adds density, and limits so quiet and loud stations sit at a steadier, fuller level. Adapted with thanks from **OptiLab Core by Lanes Audio / dgl1984** (https://github.com/dgl1984/optilab; Apache-2.0 with the Commons Clause from upstream v1.3.0). *Corrected 2026-08-13: this entry said OptiLab was "a GUI-only plugin with no library to call", which was never true -- see the "Exact OptiLab processing" entry in the latest release, which runs the real engine.* This reproduces the shape of its three modes as ffmpeg filter chains that ride the same pipeline as the rest of Sound Enhancements -- so it previews live on the default engine, applies to recordings, and works cross-platform. It is a faithful adaptation, not a bit-for-bit port of OptiLab's DSP.
- **Record as many stations at once as you like.** The recorder used to hold one recording at a time: if two scheduled shows overlapped, the first won and the others were silently dropped, and Record Station refused while anything was recording. Now every recording runs independently -- overlapping scheduled shows all record, and you can Record Station after Record Station while listening to something else entirely. Each recording is its own job with its own reconnect handling and crash-resume, so one dropping or finishing never disturbs the others. A new **Maximum simultaneous recordings** setting in Recording Settings caps it if you want to (0 = unlimited, the default; set a number on a slower machine or a metered connection). When a cap is reached, a scheduled fire is held pending and retried within its window rather than burned.
  - **Record Now** now targets the station you are *listening* to: it stops that recording if it is the one recording, otherwise it starts a new one -- so a background capture of another station is never stopped by accident.
  - **Stop All Recordings** (Record menu, the tray/status menu, and a button in the Recordings window that appears when two or more are running) stops every recording at once; the Recordings window's **Stop Recording** button stops just the selected one.
  - The Recordings window lists every recording in progress as its own row with its own live elapsed time, and the status bar / tray tooltip read "(2 recording)" when several run together.
  - **Crash-resume covers all of them.** Each recording persists its own resume marker, so after an unexpected close Quill Radio offers to resume every interrupted recording -- one prompt for one, a single batched "Resume all?" prompt for several (friendlier than a stack of dialogs).
- **Channel mode Left/Right now plays in one ear only.** In 2.0.1, "Left only" and "Right only" unintentionally played the audio in *both* ears. They now send the whole stereo mix (nothing lost) to just the chosen output channel and silence the other, so you truly hear the radio in one ear while your screen reader (or anything else) uses the other. Mono and Stereo are unchanged.
- **Sort your favorites: Ascending, Descending, or Unsorted.** A new "Favorites sort order" in Preferences (Ctrl+,) orders the folders and stations by name -- Ascending (A to Z) or Descending (Z to A) -- and re-sorts automatically whenever you add one; Unsorted keeps your hand-arranged Move Up/Down order (which is never lost, so you can switch back any time). Any folder can override the default for its own stations from its context menu (Ascending / Descending / Unsorted / follow the default). The Favorites Manager disables Move Up/Down for a folder that is sorted, since hand placement is moot there.
- **Import stations from an M3U/M3U8 playlist.** Station > Import Stations from Playlist... reads a playlist file, lets you choose an existing folder or type a brand-new folder path at any depth (e.g. `News/Local`), and -- if any of the stations are already in your favorites -- asks whether to skip the duplicates or import everything. Extended-M3U names (`#EXTINF`) are honored; a bare URL is named after its host.

## 2.0.1 -- 2026-07-18

A fast follow-up to 2.0.0 from the first round of live feedback: a recording no longer stops on a momentary hiccup, it is now obvious when recording has begun, and three requested features land -- reviewing/copying What's Playing, a channel mode that can send the radio to one ear, and volume control while a recording plays back. All in the shared `quill` package, so QUILL gets them too.

- **A recording no longer stops after a minute on a transient hiccup.** With auto-reconnect on, a brief `403 Forbidden` (an expiring/rotating CDN token) or other momentary 4xx used to be treated as fatal, so the recording ended instead of reconnecting -- and a transient error ffmpeg had already recovered from could poison a later, unrelated drop into "fatal" too. Only genuinely-terminal outcomes (disk full, HTTP 404/410/451) now stop a recording; everything else reconnects within the existing attempt budget, and the recent-stderr tail is cleared whenever ffmpeg shows it reconnected, so a recovered-from error can't strand a later drop.
- **It is now obvious when recording has begun.** Record Now and Record Station announce "Recording started: \<station\>" (not the label-like "Recording \<station\>"), so pressing the command gives an unmistakable spoken confirmation.
- **Review and copy What's Playing.** A new "What's Playing - Review and Copy..." command (Media menu / Command Palette) opens a small accessible dialog showing the current title and artist in a read-only, selectable field you can arrow through character by character to catch spellings -- with a Copy button to paste it into a lyrics or store search. A separate "Copy What's Playing" command copies it straight to the clipboard. (#1134)
- **Channel mode: Stereo, Mono, Left only, or Right only.** Sound Enhancements' "Combine channels into mono" checkbox is now a Channel mode choice. Left/Right send the whole stereo mix to just that one ear and silence the other, so you can play the radio in one ear while your screen reader (or anything else) uses the other. Settable as the shared default and, like the EQ, as a per-station override that is remembered for that station.
- **Turn a recording down while it plays back.** Ctrl+Up / Ctrl+Down now adjust playback volume from inside the Recordings dialog, the same way they do for live radio (the modal previously hid the Playback menu's volume shortcuts).

## 2.0.0 -- 2026-07-18

A major recordings-reliability overhaul: a recording in progress now survives a restart, scheduled recordings fire reliably throughout their window, the Recordings list stops flickering and losing your place, and the recording pipeline hardens against dropped connections, dead streams, and a crashed host. It also adds two big new station-directory sources -- iHeart and TuneIn -- to the search. These land in the shared `quill` package Quill Radio runs on, so QUILL gets them at the same time.

- **A recording in progress now survives a restart, and Quill Radio asks before resuming.** A recording used to be lost the moment Quill Radio quit or crashed -- the FFmpeg child it had spawned kept writing to a temp file nobody would ever find. Quill Radio now remembers an in-progress recording (a marker written at start, cleared on a clean stop, so a crash leaves a breadcrumb). On the next launch it first tidies the temp folder (any finished orphan file is moved to your recordings folder; a file still being written is left untouched), then, if a recording was in progress and is still within a 10-minute grace window, asks once in an accessible dialog: "A recording of WQXR was in progress until 9:00 AM. Resume it for the remaining 12 minute(s)?" -- with **Resume** (Enter), **Skip** (Escape), and a **Don't ask me again** checkbox that remembers your choice (always resume / never resume, changeable later in Preferences). Resume restarts the recording for the remaining minutes only. A corrupt marker is discarded rather than driving a bogus resume.
- **Scheduled recordings now fire reliably throughout their window, not just at the exact minute.** The scheduler used to match the exact start minute, so a recording set for 8:00 that Quill Radio reached at 8:01 (a slow launch, a brief stall) silently never fired, and a failed start still burned the occurrence for the day. The scheduler now treats an entry as due from its start through the end of its duration, so a late arrival starts with the remaining minutes and launch-time catch-up is free. Last-fired is stamped only on a successful start (a failure retries on the next poll within the window), one-time entries auto-disable after they fire, and a same-minute conflict (two schedules due while the recorder is busy) defers the second instead of burning it. The scheduler thread is lock-guarded and can no longer die silently.
- **The Recordings list stops flickering and keeps your place.** The list used to rebuild every refresh, snapping a screen reader back to the top and losing your selection. It now updates rows in place keyed by file path -- a no-op when nothing changed, your selection/focus/scroll preserved when it has, status flips updating the existing row. The active recording is counted from the recorder itself (so a recording writing to a temp folder is no longer invisible), a firing schedule is no longer double-counted, completed one-time entries drop out of the scheduled count, the active row shows a live elapsed time, scheduled entries show their zone-labeled times, and the tray tooltip carries "(recording)".
- **iHeart and TuneIn join Browse Stations.** Search now fans out to two of the largest internet-radio directories alongside RadioBrowser and SomaFM, blended into one results list with each result labeled by source. Both are keyless and account-free: iHeart is read from its public two-request station sitemap and each station's real stream is resolved on demand from its own page when you play it (never a bulk fetch of thousands of pages); TuneIn goes through RadioTime's open OPML directory (`opml.radiotime.com`, the same service TuneIn's own web player uses) with the stream address looked up only for stations about to play. To keep one search from becoming dozens of round trips, iHeart and TuneIn each resolve a small capped set of the most relevant matches per search (iHeart 5, TuneIn 10) while RadioBrowser keeps paging; a **Refresh** button re-fetches the iHeart directory index (cached once per Browse Stations session, TuneIn and RadioBrowser always live). TuneIn station pages also resolve in **Find Streams from a Website**. Off in Safe Mode, HTTPS-only, inventoried in the network-egress audit. Implemented upstream in the shared Quill code (`core/radio/iheart.py`, `core/radio/tunein.py`, `core/radio/directory_search.py`), so QUILL gets it too. (This reverses the earlier "TuneIn deliberately left out" non-goal, approved 2026-07-17.)
- **Unified Find Stations: a Source filter and real dropdowns in Browse Stations.** With four directories now in one blended, de-duped, ranked results list (`merge_and_rank`), Browse Stations gained a **Source** dropdown to narrow a search to one directory (All sources, RadioBrowser, iHeart, TuneIn, SomaFM, ACB Media, Website) and each non-RadioBrowser result is labeled "via iHeart" / "via TuneIn" so you can tell where it came from. The free-text tag and country boxes became a **Tag/genre** editable combo and a **Country** dropdown auto-filled from the directory, and picking one runs the search immediately -- no more guessing the exact spelling. (#1119, #1132)
- **Find Streams recognizes iHeart and TuneIn pages.** Pasting an iHeart or TuneIn station page into Find Streams from a Website now resolves its real playable stream (via the same directory lookup) instead of handing back a page address that will not play. (#1131, #1105, #1087)
- **What's Playing reads the station's own status page as a last resort.** When ICY metadata and the playback engine's own title channel both come up empty, Quill Radio reads the stream server's public now-playing status endpoint -- Icecast `/status-json.xsl`, SHOUTcast v2 `/stats?json=1`, or v1 `/7.html` -- for the current title. Same-host only, off in Safe Mode. (#1111, #1112)
- **Schedule Recording gained Edit, Duplicate, Enable/disable, 12-or-24-hour time, and per-entry time zones.** Edit an entry in place, duplicate it to another day/slot, or disable it without deleting it (it reads "(disabled)" and does not fire). Type the time as "7:30 PM" or "19:30", and pin each entry to its own time zone (defaulting to local), with zone-labeled times shown in the list. (#1106)
- **Verbose logging and a settable log folder.** Preferences (Ctrl+,) gained a **Verbose logging** (debug mode) checkbox, applied live without a restart, and a **Log folder** setting to place the log where you can find it. A failed recording now captures the recorder's own error output into the log too. (#1130, #1124, #1122)
- **And the detail worth logging.** The standalone app never configured file logging at all, so debug mode had nowhere to write; it now writes `quill.log` from launch. A recording's ffmpeg process used to send its diagnostics to the void, so a failed or odd-sounding recording left nothing to look at; its output is now drained to the log on its own reader thread (so it can never fill a pipe and stall the recording), with error-shaped lines logged even when debug mode is off. With debug mode on, the log also records **which playback engine was chosen for a station and why**, **how each recording ended and where its finished file landed**, and a full **stream-discovery trail** -- each page scanned, each candidate link kept and the reason it was kept, and which call sign resolved to how many playable streams -- so "why didn't this station's stream show up?" has an answer. Every logged address is scrubbed first, in case a stream link carries a token.
- **Quill Radio tells you about recordings it missed while it was closed.** The scheduler only records while the app is running, so a scheduled recording whose time passed while Quill Radio was shut used to disappear silently. On launch it now checks which enabled schedules came due while it was closed (one-time, daily, or weekly, honoring each entry's time zone) and announces a short summary -- "2 scheduled recordings were missed while Quill Radio was closed: WQXR at Tue Jul 14 8:00 AM; ..." -- naming up to three and collapsing the rest to a count. Nothing is announced when nothing was missed, and a long-dormant install is capped so it cannot recite months of daily occurrences.
- **Recordings go somewhere you can find them, and the list stays readable.** New recordings land in **~/Music/Quill Radio Recordings** (falling back to your home folder) instead of a buried AppData path you had to go hunting for. And the Recordings list stops auto-rebuilding while you are reading it: the live refresh pauses whenever the list has keyboard focus and resumes when you move off, so a screen reader is no longer yanked back to the top mid-read (the Refresh button still updates on demand).
- **An optional temporary folder while a recording is in progress.** Recording Settings gains **Temporary folder (while recording)**: set it and a recording is written there and moved to your destination folder the moment it finishes, so a half-written file never appears in your recordings folder and a fast scratch or SSD volume can absorb the write churn. The move is atomic on the same volume and falls back to copy-then-delete across volumes; if it ever fails the finished file is left safely in the temp folder rather than lost, and an unusable temp folder simply records straight to the destination. Blank keeps the previous behavior.
- **Quill Radio now identifies itself on the wire.** Playback (mpv) and the metadata/status requests send a "Quill Radio" User-Agent, so a station operator sees a named, honest client. (#1107)
- Favorites Manager: **Move Up / Move Down now announces the neighbor** the entry landed next to, and the favorites tree got a low-vision contrast fix. (#1108, #1120)
- **Recordings harden against dropped connections, dead streams, and a crashed host.** Four pipeline fixes: a reconnect now records only the *remaining* time to the original scheduled end, not a fresh full duration (a 60-minute show that drops at minute 50 records a ~10 minute continuation, not another 60); output filenames are uniquified (" (2)", " (3)" ...) instead of silently overwriting -- the unconditional `-y` is gone, so a pattern without a `{time}` token no longer destroys an earlier recording of the same name, and continuation parts keep the original start timestamp in their name so they group together; a drop is classified fatal (disk full, HTTP 4xx such as a 404/410 the server took down) vs transient (a network hiccup or 5xx), so a fatal drop stops spending reconnect attempts instead of spamming continuation files for a stream that is gone; and on Windows the FFmpeg child is tied to Quill Radio's lifetime through a job object, so a crashed or killed host can no longer strand a bare FFmpeg writing to your temp folder, and the stop-and-wait fallback moved off the UI thread so closing the window never hangs on a slow FFmpeg shutdown.

## 1.1.0 -- 2026-07-16

- A new playback engine: mpv. Quill Radio now ships the mpv audio engine alongside the classic Windows Media one and uses it automatically. It is what makes everything below possible, and if it ever misbehaves, Preferences (Ctrl+,) has a "Playback engine" setting with "Windows Media (classic)" -- exactly the pre-1.1 behavior. Either way, a station the current engine can't open is quietly retried once on the other engine before you ever see an error. The practical result is full format coverage: Quill Radio now plays effectively every stream format in real-world use -- MP3, AAC and HE-AAC (AAC+), Ogg Vorbis, Opus, FLAC streams, and HLS (m3u8). Ogg Vorbis, Opus, and HLS were simply undecodable before (Windows Media cannot play them), and they're common among community, independent, and international stations.
- Choose your sound card. Preferences (Ctrl+,) gained "Radio output device": route just the radio to a second sound card or USB headset while your screen reader and Quill Radio's own sounds stay on the system default -- the classic two-sound-card radio setup. A saved device that's unplugged today is kept, not silently reset, and everything falls back safely to the default device with a spoken notice if the device can't be used.
- Pause and rewind live radio. Quill Radio now keeps a rolling buffer of the live stream (roughly 45 minutes at typical bitrates): pause a show and resume where you left off, or use the new Playback items Rewind 30 Seconds (Ctrl+Shift+Left), Forward 30 Seconds (Ctrl+Shift+Right), and Back to Live (Ctrl+Shift+L). Each move announces how far behind live you are.
- Volume Boost (Ctrl+Shift+B). Some stations broadcast quiet; Volume Boost amplifies up to 50% past full volume. Your normal 0-100 volume scale, per-station volumes, and mute are untouched.
- Sound Enhancements got richer -- and instant. Two new options join the three-band EQ and compressor: "Combine channels into mono" (nothing is lost with single-sided hearing or one earbud when a station hard-pans content) and "Night mode" (evens loudness in real time -- lifts the quiet parts, the complement to the compressor taming the loud ones). Two new quick presets, Small Speakers and Late Night. And on the mpv engine, every Sound Enhancements change now applies live -- no reconnect, no interruption; recordings with "Apply Sound Enhancements" pick up the new options too. Per-station EQ memories work exactly as before.
- Alt+F4 can now minimize to the system tray instead of closing. A new Preferences (Ctrl+,) checkbox, "Alt+F4 minimizes to the system tray" (off by default), makes the reflexive keyboard close tuck Quill Radio into the tray with the music still playing. The titlebar X and Station > Exit keep following the "When closing the window" setting, so deliberate exits still exit. QUILL Cast gains the same preference.
- Dialog buttons finished the move to Windows convention: Sound Enhancements' Apply and Preferences' Save are now OK, completing what 1.0.2 started (Recording Settings, Wake-Up Timer, Add Station). QUILL Cast's matching dialogs follow suit.
- What's Playing works on more stations: when a station won't answer the usual title request (or streams over HLS, which has no title channel at all), Quill Radio now reads the title straight from the playback engine.
- A dropped connection now says "Buffering..." while the engine rides it out, instead of silent dead air.
- Recordings can now save the raw stream exactly as the station sends it -- no re-encoding, for the most lossless capture possible. Recording Settings' Format list gained **Raw stream -- exactly as sent, no re-encoding (lossless)** alongside MP3, OGG, FLAC, and WAV. The others decode the audio and re-encode it to your chosen format; the raw option copies the station's own audio packets straight to disk untouched, so the file is bit-for-bit what the server broadcast -- ideal if you want to do your own editing or convert it yourself as losslessly as possible. Quill Radio picks the right file type automatically from the stream's own format (an MP3 stream saves as `.mp3`, AAC as `.aac`, Ogg Vorbis as `.ogg`, and so on; anything unusual is saved into a Matroska `.mka` container, which holds any audio losslessly). Bitrate and Sound Enhancements don't apply to a raw copy -- there's nothing to re-encode -- so they're simply skipped in this mode. Auto-reconnect part files keep the same file type as the recording they continue.
- Stations that used to just fail now heal themselves. When a station's stream won't play, Quill Radio no longer gives up -- it goes looking for a working one, the same way you would by hand. First it re-resolves the address if the station uses a StreamTheWorld player (the moved-server case), then it refreshes the address from the directory, and finally -- if you leave it on -- it scans the station's own website, following a "Listen Live"/"Play"/"Tune In" link into the player page and recognizing Triton players there, exactly the digging that was needed to get Magic 104.1 / KMGL playing. If it finds one clear answer it just plays it (and remembers it for the favorite); if it finds several possibilities it tells you and points you at Find Streams to choose. The website step is a single checkbox in Preferences (Ctrl+,), on by default and off in Safe Mode; the quick address re-resolves always run. It only ever tries once per station per session, so a genuinely dead station never loops.
- What's Playing (Ctrl+T) now reads a clean title and artist. Some stations pack a wall of broadcast metadata into the track title -- you'd hear `title="YOUR SONG",artist="Elton John",url="song_spot="F" MediaBaseId="0" ...` read out in full. Quill Radio now pulls out just the title and artist, so you hear "Now playing: YOUR SONG by Elton John". And you can decide exactly how it's phrased: Preferences (Ctrl+,) gained a "What's Playing announcement" box where you write a small template with `{title}` and `{artist}` tokens -- put optional wording in `[square brackets]` to hide it when a field is empty (the default `{title}[ by {artist}]` drops the " by" when a stream gives no artist). `{raw}` is the stream's exact original text if you ever want all of it. Leave the box blank to restore the default.
- Browse Stations now shows up to 200 stations per search instead of 50, and pages beyond that. A broad search like "news" used to stop at 50 with no way to see the rest; now you get up to 200 most-listened-first, and when there are more, a "More Stations" button appears to load the next page (it lands your cursor on the first new station and tells you how many were added). The results summary tells you when there's more to load and suggests adding a tag or country to narrow things down.
- Fixed: Ctrl+Up / Ctrl+Down (Volume Up/Down) did nothing inside the Browse Stations window. After you searched for a station and pressed Enter to play it, the volume shortcut was swallowed -- the station results list claims the plain arrow keys for moving between rows, and because Browse Stations is its own window the menu's volume shortcut never reached it. The volume keys now work from anywhere in that window (the results list, the volume slider, or a button), adjust the same radio volume as everywhere else, move the window's own volume slider to match, and announce the new level. Moving between stations with the plain arrow keys is unchanged. (The 1.0.2 fix covered the same problem on the main window's Favorites list; this covers the Browse Stations window it did not reach.)
- Find Streams from a Website now works for stations whose "Listen Live" button is a modern JavaScript player -- Triton Digital / StreamTheWorld, including the whole `player.listenlive.co` network (for example `player.listenlive.co/34461`, "Magic 104.1"). Those players build their stream address in code, so it is written nowhere in the page for a scanner to read, and the old scan came back empty even though a Play button was right there on the screen. Quill Radio now recognizes the player, reads the station's call letters from the page, and looks the real stream up through the station provider's own public address service -- no embedded browser, no guessing. Both the MP3 and the AAC stream are offered when a station publishes both. Non-player pages are unaffected, and the lookup only happens as part of the same explicit Scan you already run (and is disabled in Safe Mode). Implemented upstream in the shared Quill code (`core/radio/triton.py`), so QUILL gets it too.

## 1.0.2

- Fixed: Ctrl+Up/Ctrl+Down (Volume Up/Down) did nothing from the Favorites tree, which has focus by default on launch -- the tree's own arrow-key handling was silently swallowing the shortcut before it ever reached the Playback menu.
- Fixed: starting a stream (or pausing and resuming one) could reset the volume to 100, discarding a level you'd just set and, for a favorite station, silently overwriting its own remembered volume. A favorite now reliably comes back at its own remembered volume; a level you set with nothing memorized yet stays put.
- Fixed: Sound Enhancements' EQ sliders now announce a real accessible name to screen readers.
- The Recording Settings, Wake-Up Timer, and Add Station dialogs' affirmative button is now labeled "OK" instead of "Save," matching standard Windows dialog convention.
- Sound Enhancements gained a "Reset to Default" button, clearing a station's own EQ/compressor override so it goes back to following the shared default. Preferences (Ctrl+,) gained "Reset All Stations' Sound Enhancements..." to clear every station's override at once.
- Sound Enhancements is now a real three-band equalizer: Bass, Mid, and Treble sliders (-12 to +12 dB), each freely adjustable. The old presets (Flat/Bass Boost/Voice Clarity/Podcast) still work as a "Quick preset" shortcut that sets all three sliders at once.
- Sound Enhancements can now be remembered **per station**: open it while a favorite station is playing to give that station its own EQ and compressor, distinct from the shared default. Adjust it with nothing playing (or a non-favorite station on) to change the shared default that every other station follows.
- Closing the window (the titlebar X, Alt+F4, or Station > Exit) now asks what to do when something is playing or recording: Exit, Minimize to Tray, or Cancel, with a "Don't ask me again" checkbox -- previously it always exited immediately, silently stopping an in-progress recording. Preferences (Ctrl+,) gained a matching "When closing the window" setting to change your answer later.
- Check for Updates (Help menu) now shows a real dialog when you're already up to date, instead of only a spoken announcement that was easy to miss.
- Preferences (Ctrl+,) gained "Announce dialog transitions" (off by default) to reduce alert noise -- previously every dialog always spoke "Entered/Exited" cues with no way to turn it off.
- Help menu gained User Guide, Release Notes, and Product Requirements items, opening the bundled documentation right in your browser.
- Sound Enhancements (Playback > Sound Enhancements...): an equalizer preset (Flat/Bass Boost/Voice Clarity/Podcast) plus a compressor ("Even Out Volume"), applied live via ffmpeg -- no new audio engine, no new install step. Off by default; needs FFmpeg (Help > Get FFmpeg...) the same way recording already does.
- Recording Settings gained "Apply Sound Enhancements to recordings" -- off by default (an unfiltered archival copy, unchanged behavior), turning it on records the filtered audio instead for every recording method (Record Now, Record Station, and scheduled recordings).
- Browse Stations search now also checks SomaFM (a free, curated internet-radio directory) alongside RadioBrowser, blended into the same results list.
- Automatic Check for Updates: a throttled, silent check once a day on launch -- quiet unless a real update is found.
- Preferences... (Ctrl+,): a small dialog for Resume Last Station on Launch and the new automatic update check.

## 1.0.1

- Fixed: Check for Updates, the in-app update download, and Help > Get FFmpeg failed with an internal error ("unexpected keyword argument cancellation_token").

## 1.0.0

- Initial public release: the next generation of the ACB Radio Tuner.
- Favorites tree on the main page with a full context menu (Play/Stop, Rename, Move to Folder, Remove, New Folder).
- Favorites-first appliance behavior: Play Last Station (Ctrl+L), Resume Last Station on Launch, Recently Played.
- Favorites Manager: nested folders, live search, Move Up/Down, Mark-and-Move.
- What's Playing (Ctrl+T) with optional live title announcements.
- Recording: record what's playing or a different station, scheduled recordings (once/daily/weekly), a Recordings list, and auto-reconnect on a dropped connection.
- Wake-Up Timer (the sleep timer's twin).
- Never-double-play across radio and podcasts.
- Per-station volume memory.
- Hardware media key support.
- Command Palette scoped to Quill Radio's own commands.
- Installer and portable flavors, everything bundled (ffmpeg included).
- Report a Bug and Check for Updates, both stamped with Quill Radio's own identity and version.
