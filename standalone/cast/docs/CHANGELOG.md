# Changelog

Every version of QUILL Cast, newest first. In Help > News and
Changes, **Changelog** (Alt+Shift+F12) opens this list. **What's New**
(Ctrl+Shift+F1) opens the short page for the version you have, and **Release
Notes** (Ctrl+Alt+R) the longer one. **Help > About QUILL Cast** shows your version.

## 2.1.0

### OK and Cancel (2027-01-01)

- **OK instead of Save.** A window that keeps your changes and closes now ends in
  **OK** and **Cancel**, in every QUILL app. Save is for windows that stay open.
- **The installer asks first.** It shows the license, and lets you choose the
  documentation and a desktop icon.

### Help, menus and AI (2027-01-01)

- **Help always opens the guide.** If you installed without the documentation, the
  same page opens on the website.
- **Just Listen keeps the Command Palette.** In Customize Features, every ready-made
  set now has it, so you can find what the set took away.
- **The Tray switch is called Send to Tray.** It never removed the tray icon.
- **Two more things in the tutorials:** playing a podcast in order, and what Next
  Chapter does on the last chapter.
- **Codex is no longer in Choose Your AI.** It is a coding tool, so only QUILL,
  QUILL Lite and Quill GitHub offer it now, and the download is smaller. If you
  had chosen it, choose another: your ChatGPT plan still works.

### Choose how much of Cast you see

- **Interface Profiles.** View > Interface Profiles... (Ctrl+Alt+Shift+G)
  switches between Simple, Standard, Advanced and profiles of your own. Simple
  keeps six places, short menus and everything for listening, chapters
  included. Standard adds every place, folders, favorites, Collections, Lineups,
  clips, filters, backups and OPML. Advanced shows everything. Cast offers the choice once; Escape keeps your
  current rows, or chooses Simple if you are new. A profile changes what you
  see, never your podcasts, downloads, sharing or privacy settings. The one
  setting it can change is which podcasts go to the Inbox, when you first choose
  Simple.
- **Shorter menus.** New Go (Alt+G) and Folder (Alt+F) menus. Downloads and
  Quillins are inside Tools. Podcasts, View, Episode, Playback, AI and Help use
  short submenus. Every command is still there with the same key.
- **Shorter Shift+F10 menus.** The commands you use most come first, and the rest
  are in submenus under More Actions. Full context menus, in Customize Interface
  Profiles, puts them in one long list.
- **Unfollow This Podcast** is on the Podcasts menu.
- **New Alt letters in the main window.** Add to Favorites is Alt+D and Remove
  from Favorites is Alt+M. Now playing has none; Ctrl+T says it.
- **Customize Interface Profiles.** View > Customize Interface Profiles...
  (Ctrl+Shift+F6) shows or hides parts of a profile, duplicates it, copies
  another into it, resets a built-in one, and renames or removes your own. Both
  commands are also in Preferences, under Interface.
- **Customize Features shortens every menu.** A feature you switch off in View >
  Customize Features... (Ctrl+Alt+C) now leaves the menu bar, the Shift+F10
  menus, Quick Actions, the places and Go To. In the Advanced profile,
  Just Listen takes the menu bar from 270 rows to 158, an episode's menu from 58
  to 39 and a podcast's from 55 to 41. Earshot-like takes them to 201, 48 and
  45. Gone means off; dimmed means it cannot run right now, and Cast says why.
  Switching a feature back on brings back the same rows, and your Quick Actions
  order is kept. Rows you are still using stay, such as Clips once you have
  made one.
- **Statistics off means not counted.** Unchecking Statistics stops the count
  and keeps the numbers you have. Just Listen and Earshot-like both switch it
  off.
- **Scribe for Documents has its own check box** in Customize Features, under
  Around the app.
- **AI sign-out never disappears.** When the AI menu is hidden, signing out and
  the privacy agreement are on the Tools menu, under AI Accounts and Privacy.
- **Pinned Listening has gone from the menus.** It was never finished. Bookmark
  This Moment marks a place to come back to.

### The Inbox

- **Check boxes.** Space in the Inbox checks or unchecks an episode, and nothing
  moves. It no longer adds the episode to the Play Queue. In every other list,
  Space still does. Ctrl+3 still queues the one you are on.
- **Add Checked to Play Queue**, **Add Checked to Play Queue and Clear the
  Rest...** and **Uncheck All** are on an Inbox episode's menu, the Inbox place's
  menu and the Command Palette. Ctrl+Z takes back either of the first two in one
  step.
- **Clear Inbox...** is on the Inbox place's menu. It asks first, and warns about
  checked episodes you have not queued.
- **Every podcast except the ones I leave out** is a choice for Which podcasts go
  to the Inbox, and how Simple starts. Only the newest episode of a podcast you
  follow goes in. Keep This Podcast Out of the Inbox and Put Back in the Inbox
  are on a podcast's menu.
- **Two settings, both off at first:** Take an episode out of the Inbox when I add
  it to the Play Queue, and Go to the Play Queue after clearing the Inbox.
- **A new place to open on:** the Inbox when something is waiting, else the Play
  Queue. Simple starts this way.
- **Fixed: a podcast you leave out stays out of the Inbox.**
- **Fixed: Mark All as Played on the Inbox and New Episodes places** marks what the
  place holds. It used to mark the podcast that was playing. It always asks first.

### Listening

- **Play in This Order.** On a podcast's menu (Shift+F10), under More Actions >
  Episodes, it plays the episodes
  from the top of the list down. It follows the sort, the filters and any order
  you made by hand, includes played episodes unless a filter leaves them out,
  and starts each at its saved place. The Play Queue is not used or changed. It
  stops after the last episode, ends if you play something else, and is not
  remembered after you close Cast.
- **Next Chapter on the last chapter finishes the episode.** While it is
  playing, Ctrl+Alt+Right marks it played and carries on with what comes next. A
  podcast set to delete a download after playing does so. Paused, nothing
  changes.
- **Play Checked Chapters.** Episode > Play Checked Chapters...
  (Ctrl+Alt+Shift+F5) plays only the chapters you check. None start checked. Finish the
  current chapter first, or start at once. Cast pauses at the end of the last
  checked chapter, and does not start the next episode or mark this one played.
  It needs a downloaded episode with chapter times, and Sound Enhancements off.
- **Streaming on a slow connection has fewer gaps.** When a streamed episode
  runs dry, Cast waits for 3 seconds of audio before it carries on, then 9,
  then 15 if it keeps happening. A minute without a gap puts it back to normal.
- **Artwork.** About This Episode (Ctrl+Shift+A) has an Artwork tab when a
  podcast publishes a picture. Show Artwork opens it with the publisher's own
  description. Cast fetches it only when you ask.

### Working with episodes

- **Mark Episodes.** Mark Episodes... on an episode list's menu (Shift+F10)
  opens a checklist. Check episodes anywhere in the list, filter without losing
  your checks, then select, queue, download, copy or mark them, or add them to
  a playlist. It is under More Actions > Select, in Standard and Advanced.
- **Checklists for podcasts.** Moving several podcasts to a folder, and
  choosing the podcasts for a smart playlist, now use a list where Space
  checks a row.
- **Transcribe Episode.** Alt+Shift+T, or Transcribe Episode... on an
  episode's own menu, works on that episode even while another one plays. If a
  public episode is not downloaded, Cast offers to download it first. Nothing
  is transcribed until you review the options. It is also in the Play Queue,
  search results and a podcast's preview.
- **Post What's Playing to Mastodon.** Episode > Share and Send > Post What's Playing to Mastodon... (Alt+Shift+X) writes a post about the episode and your place and
  opens it for you to change. Nothing is sent until you press Post. The same
  command and key are in QUILL Player, QUILL Cast and Quill Radio, with the
  Mastodon accounts QUILL already uses. The Simple profile hides
  it; there, find it in the Command Palette (Ctrl+Shift+P).

### Podcast Collections

- **Follow a publisher's whole list.** Podcasts > Add From > Follow Podcast Collection...
  follows a public OPML list on the web. Browse it under Collections in the
  Podcasts place, search it, hear what is new and export it. Following a list
  does not follow the podcasts in it. The last good copy stays if a refresh
  fails.
- **My Collection Podcasts.** Podcasts you follow from a list are kept apart
  from your own library. Download and Play downloads an MP3 episode and then
  plays it; these podcasts do not stream, and nothing downloads on its own. A
  separate queue lines up episodes you start yourself.

### Carry My Place

- **Carry My Place Between Machines opens again.** Tools > Carry My Place
  Between Machines (Ctrl+Alt+F10) failed before its window opened, and could
  close Cast, in 2.0.0 and 2.0.1. It opens now, and its choices about podcasts
  followed on another device are in the "What goes in that folder" group with
  the rest. Places and settings already saved are not changed.
- **Share your Collections.** Two new check boxes there carry the lists you
  follow and your collection podcasts to another computer when you press Sync
  Now. Audio, places and the collection queue are not shared this way. They are
  called Share the podcast lists I follow and Share my collection podcasts.

- **Private-looking addresses are not shared.** An address that looks private, as
  paid feeds have, is no longer written in the plain sync file. Your places in
  that podcast still sync.
- **No bulk unfollows.** If another device says to unfollow more than five
  podcasts at once, none is removed until you go through them after Sync Now.
- **A damaged entry or a wrong date** can no longer unfollow a podcast, or keep
  overruling your other devices.
- **A new sync folder** no longer brings old unfollows with it.
- **Folders match.** Ones you rename, move or remove now match on your other
  devices, at any depth. Removing a folder never unfollows its podcasts.
- **Following a podcast again** is no longer undone by another device.
- **Earshot can read your file** when you have many saved places, or a podcast
  set faster than 4 times.

### Downloads and updates

- **An interrupted download carries on where it stopped, on more podcasts.**
  Some podcast servers send nothing that proves an episode is still the same
  file, and those downloads started again from zero after every dropped
  connection. Cast now asks for the last part it already has again, and
  carries on only when the size and those bytes match. An episode that changed
  still starts over.
- **Install and restart now says what it is doing.** QUILL Cast closes and a small
  window titled "Updating QUILL Cast" follows the update in words and with a
  progress bar: waiting for QUILL Cast to close, preparing, closing programs,
  installing the shared runtime or QUILL Cast with its percentage, finishing.
  Each new step is spoken at most every thirty seconds. Cancel stops the
  update before anything is changed and is offered only while that is safe;
  when it goes, one sentence says why. Close, or Escape, closes only the
  window and never stops the update. When it is done, Cast opens again and
  says "Updated to 2.1.0."; a failed update goes back to the version you
  had, as before, and says so. The installer runs quietly unless
  QuillVille's Options, Show Each Installer's Full Setup Window, is on.
- **The installer reports its progress, and a quiet first install from
  QuillVille gives you a desktop icon and leaves out the documentation.**

### Fixes

- **AI menu commands keep working.** They could stop answering after you
  switched interface profiles or the menus were rebuilt.
- **Closing QUILL Cast while one of its windows is waiting for an answer now
  closes all of it.** Before, closing it from the taskbar, or when an update or
  Windows asked it to close, could leave it running with no window.
- **Messages no longer hold a JAWS braille display.** A message shows for the
  flash time set in JAWS, then the line you were reading comes back by itself.
- **Built on wxPython 4.4.0 (wxWidgets 3.4.0).** QUILL Cast moves up from
  wxPython 4.3.2, the toolkit that draws its windows, menus and lists. Your
  settings carry over.

## 2.0.1

- **Installs and updates are much faster.** QUILL Cast now lays down about 2,400
  files instead of about 9,200 when you install it, and about 2,600 instead of
  about 7,700 as a portable copy. Installing it, or unzipping a new portable
  copy, over an older one now also removes the files the older version left
  behind. Your subscriptions, downloads and settings are not touched.

- **The family backup now carries everything you set up.** Back Up Family Settings now also carries QUILL Cast's queue and played episodes, episode notes and clips, Audiobookshelf servers and listening-sync places, and every other app's settings and content too: QUILL's macros, snippets, abbreviations and personal dictionary, QUILL Lite's and QUILL Scan's own folders, sound schemes and voices. When the backup is saved, the app names each account you will sign in to again on the new computer, and anything large it left out, with its folder and size, so you can copy it by hand; the zip file keeps the same list in What is in this backup.txt. After the restore, the message names each account to sign in to again, by service and name, such as Mastodon or WordPress. Passwords and keys still never travel. A backup made before this change still restores. Your downloaded episodes are named with their folder, so you can copy them yourself. The Data Folder now carries QUILL Lite's and QUILL Scan's own settings as well. The guide: https://www.quillforall.org/moving-to-a-new-computer.html

- **Help > News and Changes > What's New opens this version's notes; Help > News and Changes > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help > News and Changes > Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

- **Moving to a new computer.** Podcasts > Backup and Transfer > Back Up Family Settings... (Ctrl+Shift+F10) saves the settings of every QUILL app on this computer in one zip file: the podcasts you follow, their folders and history, your quick actions, and the other apps' settings too. On the new computer, Podcasts > Backup and Transfer > Restore Family Settings... (Ctrl+Shift+F11) says which apps' settings the backup changes, asks you to close any other QUILL app that is open, and writes nothing until you choose Yes; then close QUILL Cast, and the settings are put back when it next starts. Both rows are shown in Simple mode too. It is the same file QuillVille's Tools menu makes, and QuillVille is not needed. Downloaded episodes, caches and logs stay behind, and so do passwords and sign-ins, which Windows keeps for one computer only. The guide: https://www.quillforall.org/moving-to-a-new-computer.html

## 2.0.0

- **Add an Audiobook Collection.** Podcasts > Add From > Add an Audiobook Collection... (Ctrl+Alt+F9) adds a set of free audiobooks from LibriVox, such as Children's Classics, Mystery and Detective, or Science Fiction. Each book becomes a podcast, with one episode for each chapter, in a folder named after the collection under Audiobooks. Cast says how many books it is about to add before it adds them, skips any you already follow, and then says what it did, such as "Added 48 audiobooks from Children's Classics. 2 were already in your list." The books stream, so nothing starts a pile of downloads. The same command is in Quill Radio.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and QUILL Cast never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while QUILL Cast is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart QUILL Cast. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and QUILL Cast cannot reach it, Notifications says so once, and QUILL Cast still never starts a second voice over your screen reader.

QUILL Cast 2.0 brings one window, every list from the keyboard, and a plain
sentence whenever something happens. For a friendly tour, open **Help > News and Changes > Release Notes** (Ctrl+Alt+R). This page is the full record. The newest work
comes first, and the rest is grouped by subject, so you can move through it by
heading.

Install 2.0 over the version you have. Your podcasts, folders, places in
episodes, notes, bookmarks and settings all carry over.

### F1 answers for every control (2026-12-23)

Every control in QUILL Cast's windows now has F1 help of its own, including
the check boxes in Chapter Settings and Playlist Rules, "Don't ask me again"
in Mark All as Played, and the content pane's page tabs. F1 reads the help for
the control you are on first, then what the window is for.

### Night mode and Effects off on the family's keys (2026-12-24)

In Now Playing, **Shift+N** turns Night mode on or off and says which, and
**Alt+Shift+0** sets every Sound Enhancement aside to compare, saying "Effects
off", then "Effects on". Both pick up from where you are, and both are the
same keys in QUILL Player and Quill Radio.

### The time, the end of a chapter and volume presets in Now Playing (2026-12-23)

The keys QUILL Player and Quill Radio answer, the same in all three:
**Alt+Shift+1**, **2** and **3** say the time so far, the time left and the
length, whatever T shows (Shift+T says the length too); **Alt+Shift+5** says
the volume, changing nothing; **Alt+Shift+6** the title; **Shift+R** plays the last 10 seconds of the
chapter you are in, or of the episode when it has no chapters, and says
which; **Alt+Shift+J** jumps by an amount you type, such as +5:00 or back
2:30, and **Alt+J** repeats it; **Alt+Shift+7**, **8** and **9** set the volume
to 33, 66 and 100 percent. Home and End on the Volume slider are 0 and 100
percent. Alt+Shift+T is still Make a Transcript of This Episode.

### Save and switch named layouts (2026-12-22)

View > Arrange now saves, switches, imports and exports named arrangements.
Layout files carry presentation preferences, not subscriptions or media.
What Have I Changed allows selective reset of individual rows, visibility, names, or one saved layout. Archive and restore a podcast or hide
rows in a place without deleting content. My Commands and context pins use the
Command Palette registry and are saved in named layouts.

### Personalize a place's view (2026-12-22)

View > Layout > Place View Details saves count and move-position preferences
with the library. Episode-list views choose their own sort, folder/show/day
(or flat) grouping, finished-episode filter, and short or long date and duration
wording. Place Columns remembers the visible reading order; Place Row Speech can
choose a separate spoken order with a sample preview where native accessible row
names are supported. Speak in Column Order restores the default. Go To honors the
place's count and position preferences.

### Send an episode to Quill Converter for Auphonic (2026-12-21)

**Episode > Share and Send > Process with Auphonic in Quill Converter...** (**Alt+Shift+Q**)
puts the selected downloaded episodes in Quill Converter's queue, in list
order. Cast uploads nothing. Quill Converter asks before every upload. Cast
sends nothing while **Auphonic (beta)** is off in Quill Converter or in Safe
Mode, and says how to turn it on.

### Favorites, collections and shortcuts in Places (2026-12-19)

Press **Alt+Shift+G** on a podcast or episode to add or remove a favorite.
Use **Alt+Shift+U** to put it in a named collection. Favorites and each
collection keep their own order. **Alt+Shift+L** adds a folder, podcast,
playlist, collection, Find results or episode filter to Places. **Alt+1** through
**Alt+9** jump to the first nine places you have showing.

### Pin a row and undo an arrangement (2026-12-19)

Use **Alt+Shift+End** to pin a row above the sort or unpin it. Arrange
pinned rows in their own order. Press **Ctrl+Z** in the list to undo a
move, pin, hide or rename. **Keep downloads** is the new name for the
storage option that protects a podcast from automatic cleanup. Cast
keeps your existing choice.

### Arrange a place, podcast or folder (2026-12-19)

Open **Arrange** from a row or from **View**. Move to the top, bottom
or a numbered position. To move by listening, press **Ctrl+X**, find the
destination and press **Ctrl+V** to drop after it or **Ctrl+Shift+V** to
drop before it. Escape cancels. Cast keeps the moved row selected and
tells you its new position. Existing move keys still work.

### Find speakers: a more accurate model, and who talked how long (2026-12-16)

- **A new speaker model.** Find speakers now uses NVIDIA's Nemotron-3
  speaker model, an optional download of about 121 MB in **Speech Models**.
  Where QUILL Cast does not already have onnxruntime, the library that runs it,
  about 17 MB more comes with it; the confirmation names both sources and
  licences before anything downloads. In QUILL's tests it gave 94 percent of
  turns to the right speaker with two voices and 93 percent with three or
  four, up from 88, 70 and 73. On an 80-minute podcast with two hosts it
  found two speakers; the earlier speaker models found six.
- **A change of speaker lands where it was said.** The model works out who
  is talking every 10 milliseconds, before the words are written, so a new
  speaker starts a new paragraph at the right word, even in the middle of a
  sentence. A quick "yes" from the other person is kept as theirs.
- **Faster.** About 3 minutes for an hour of recording on a typical computer,
  down from about 7. Progress says **Finding speakers**, then
  **Transcribing**. Stop works in both.
- **Your count is kept.** Choose 2 to 8 in **How many speakers** and it
  never finds more voices than that.
- **Earlier speaker models can be removed.** Find speakers no longer uses
  the earlier speaker models. If they were downloaded on this computer,
  **Speech Models** lists them as **Earlier speaker finding models**; choose
  **Remove** to free about 42 MB.
- **Speakers List (Ctrl+Shift+F)** in the transcript reader (**Alt+Shift+R** opens an episode's transcript): every
  speaker with how long they talk, their share of the talking, their number
  of turns and when they were first heard. **Enter** goes to their next turn.
- **Where Am I (W)** now also says how long the turn you are on runs.
- **Cancel Download** stops the whole download, onnxruntime included. A
  download that is missing a part says which part, and is never called ready.

### Clip times and player startup (2026-12-16)

If you enter an out-of-range start or end time in the Clip Editor, you can
correct the field without losing the rest of your edits.

If the Spotify player cannot open, QUILL now closes the local player
resources before you try again.

### Switch menus during a long session (2026-12-16)

When you switch between Simple and Advanced or customize features, Cast
releases the old menu commands, so a long session can no longer run out of
window IDs or send a choice to an old command. Temporary tray and status bar commands
stay available until their menu closes.

### Listen for chapters with local models (2026-12-16)

When you ask Cast to listen for chapters, it can use a shared local
recording model if the chapter model is unavailable. It keeps timed words
for playback and search. Stopping the pass prevents another attempt.

### Make a transcript of an episode or chapter (2026-12-16)

Select a downloaded episode. Press **Alt+Shift+T** to transcribe it
or **Alt+Shift+H** to choose one chapter. Pick the model and **Alt+U**
for output and sections. Check **Progress** (**Ctrl+Shift+PageUp**).
Use **Alt+Shift+R** to read the episode. **Ctrl+Shift+F3** offers an
optional AI preview of speaker names, sections and a summary.

Both editions include Moonshine and Whisper for local transcripts. The
speaker model for speaker labels is optional. Check **Find speakers**
(**Alt+F**) to get it. In **Output and Sections**, **Alt+F** lets you
choose Word even on a computer without Microsoft Office.

Press **Alt+D** in **Transcribe a Recording** to get more models for
your language. **Download** keeps your episode or chapter selected.
Only **Download and Transcribe** starts it after verification. You can
cancel, retry or choose another model. **Alt+V** opens cloud setup.
Sending audio needs separate approval. Check the provider and estimated
US dollar cost before you agree. Charges may apply even when no estimate
is available. Safe Mode blocks downloads and cloud use.

To try the first minute of a recording, choose a local model and press
**Alt+I**. No preview audio is sent. In cloud setup, Test and Remove keep
focus on a control you can use.

### Read by speaker or section (2026-12-16)

Moving between speakers and sections is faster in long transcripts.
If a saved transcript is unreadable, opening its notification gives you
one explanation. Your original stays untouched.

Cast's Transcript menu adds **Show Speakers** (Alt+Shift+K),
**Rename Speakers** (Alt+Shift+N) and **Timestamps** (Ctrl+Shift+1 through
Ctrl+Shift+5). In the reader, use **Ctrl+.** to go to the part playing.
Your cursor stays put while you listen.

Press **Alt+N** in a read-only transcript to explore the commands.
Use **S** to skip to a change of speaker or **Alt+S** to stay with one
person. Press **W** to ask where you are. **F2** renames a speaker.
**V** controls names and **T** chooses timestamps. **Alt+A** saves
every turn in your chosen format. Timed captions keep their times.

### Chapters from a transcript (2026-12-15)

- **Chapters found from a transcript now favour natural pauses.** A gap of
  two seconds or more in the transcript can mark a change of topic. When
  two possible breaks are close together, Cast keeps the clearer one.
  Cast still uses the podcast's own chapters first.

### SubRip transcripts (2026-12-15)

- A SubRip transcript with one named speaker keeps that name when saved and reopened.

### More in 2.0

#### Progress in the status bar

- **Pause** (Alt+P) holds a job at its next safe break. **Resume** (Alt+E)
  continues from that point. Details and F1 explain what you can do.

- **A Progress cell** says what is running in the background on this computer
  in any QuillVille app, such as a recording being transcribed or a speech
  model downloading. Enter opens the family's Progress window, and the cell's
  menu (Shift+F10) has **Say Progress**.
- **Help > Messages and Progress > Progress...** (Ctrl+Shift+PageUp) and **Help > Messages and Progress > Say Progress**
  (Ctrl+Shift+PageDown), beside Activity: the family's keys, as in QUILL, QUILL
  Lite, QUILL Transcribe and Quill Radio.

#### The menus, rearranged so none is a long walk

Your menu shortcuts still work. Episode had grown to 49 rows and
Help to 46, so they were split up, and four menus are new.

- **Playback** (Alt+B) holds everything you press while listening, which used
  to be on Episode: play, stop, mute, volume, skip, Go to Position, Back to
  Where I Was, Skip Silence, the chapters, Play Queue Run and Stop After This
  Episode, with **Speed**, **Sleep** and **Sound** submenus.
- **Transcript** (Alt+T) has Read Transcript... (Alt+Shift+R), Save Transcript
  As... (Alt+Shift+S) and Open Transcript in Editor (Alt+Shift+O). They act on
  the selected episode, or the one playing, and say so plainly when it has no
  transcript. They are still on the episode's own menu too.
- **Tools** (Alt+O) gathers what you set up now and then: Scribe for
  Documents, Watched Folders, Carry My Place Between Machines and Resume Last
  Episode on Launch (from Podcasts), Listening Statistics (from Episode), and
  Global Hotkeys, Quiet Hours, Export My Setup and Import My Setup (from Help).
- **AI** (Alt+A) is what AI Features on the Help menu was, now a menu of its own.
- **Episode** keeps what is about the episode itself, and gains Bookmarks...
  from Help.
- **View** gains Sort Podcasts (from Podcasts), Lineups (from Episode) and a
  **Library and Inbox** submenu for Hide Caught-Up Podcasts, Inbox Folder
  Mode, Inbox Folder and Rearrange Library and Inbox.
- **Podcasts** gains a **Spotify** submenu for the two Spotify rows that were
  on Help.
- In the main window, Stop and Add Podcast gave up Alt+T and Alt+A to the
  new menus; Ctrl+. stops and Ctrl+N adds a podcast from anywhere. Show
  notes moved from Alt+O to Alt+N, which Find gave up because Ctrl+F
  reaches it from anywhere.
- Press Alt+V, then F for Find or N for Library and Inbox. Restore from a Backup, Follow ACB Media Podcasts, Preferences, Get
  FFmpeg and Product Requirements have access letters, and the Advanced
  rows of the Podcasts menu sit in groups, with Clear All Podcast Data last.
- The user guide's chapter 2 has a "Where did it go?" table.

#### Transcripts keep their speakers

- **Speaker names in a transcript are kept.** A WebVTT transcript that names
  its speakers, as most published ones do, used to lose every name on the way
  in. Now each line in the Transcript window starts with its speaker, such as
  "Dana Lee: Welcome back." A SubRip transcript's "Dana Lee:" at the start of
  a line counts too, but only when it looks like a name and appears on the first line or on
  more than one line, so "Note: recorded in March" is never taken for a person.
- **Saved transcripts keep the speakers.** Save As in the Transcript window
  writes WebVTT speakers as voice tags rather than as words in the line, and
  SubRip names the speaker where the speaker changes.
- **Podcast transcript JSON**, the podcast world's own transcript format, is
  a new choice in Save As, with the times and the speakers.
- **A transcript made for Post This Episode to WordPress is kept.** It used to
  go into the post and nowhere else. Now Cast keeps it for the episode too, so
  reading, search, clips, chapters and the AI features can use it without
  making it again.

#### Open a transcription notice

In **Preferences > Telling you**, press **Alt+H** for **Pop up a notification
when a transcription finishes**. This seventh switch starts on. The desktop
notification switch applies too. If you turn off pop-ups, the entry remains in
Notifications.

Press **Enter** on a shared notification to open the transcript reader or
select the exact failed job or download in **Progress**. **Shift+F9** opens
Activity, which lists what Cast has said.

#### One speed scale for every Quill app

- **Speeds above 4 times really play now.** Cast has always let you choose up
  to 5 times, but the player quietly stayed at 4 times above that while Cast
  announced the faster speed. Now 4.5 plays at 4.5, and 5 at 5.
- **Speed goes from 0.25 to 5 times**, the same in Cast, Quill Radio, Quill
  Media Player, QUILL Studio and QUILL. The speed lists, such as the Speed
  choice in Now Playing and in the Podcast Manager, offer twenty speeds a
  quarter step apart: 0.25, 0.5, 0.75 and so on up to 5. A speed you reached
  with the keys, such as 1.35, is still shown, announced and kept exactly.
- **You choose how far Speed Up and Speed Down move.** Preferences >
  **Speed Steps...** offers quarter steps (0.25), **Fine speed steps (0.05)**,
  a step of your own from 0.01 to 1, or a percentage of the current speed. If
  you used Cast before this change you start on fine steps, so the keys move
  exactly as they always have; new listeners start on quarter steps. The
  choice is shared: change it in any Quill app and every other app follows.
- **Set Speed...** (Ctrl+Alt+Shift+Up, in Playback > Speed and in the Command
  Palette) takes a speed or a formula. Type 2.5, or x2, /2, +0.5, +20% or
  150%, and Cast says what it set, such as "Speed 3.6x for this podcast". The
  Custom... row of the Now Playing speed choice takes the same formulas.
- **Faster than 5 times, if you want it.** Preferences > **Fastest Speed...**
  raises the top to any speed up to 100 times, with the pitch kept all the way
  up; the speed lists then go on in whole numbers to it.
- Every speed you saved before loads as it was: a podcast at 1.35 stays at
  1.35.

#### Browse the charts, and open the exact episode someone sent you

- **Podcasts > Browse Podcasts...** (Ctrl+Alt+Shift+F9), also a button in Add
  Podcast, opens a tree of podcast directories and charts: Apple Top
  Podcasts, Apple Top Episodes, Categories and Podcast Index Trending. **Apple
  chart country** (Alt+C) chooses whose charts you hear. A category holds its
  own chart, its subcategories and **Combined Shows**, a sample from both
  directories with each show listed once. Every row says where it came from,
  and a show you already follow says "Following".
- On a show, Enter previews it; Shift+F10 offers **Preview...**, **Follow**
  and **Recommended by This Show**, the shows its creator recommends. Nothing
  is followed until you choose Follow.
- **Play or queue an episode without following its show.** In a preview
  opened from Browse Podcasts, Enter or **Play Episode** (Alt+P) plays the
  selected recent episode in Cast's own player, and **Add to Play Queue**
  (Alt+Q) keeps it for later, still queued after a restart. On a ranked
  episode under Apple Top Episodes, Enter plays it, and Shift+F10 offers Play
  in Cast, Add to Play Queue, Copy QUILL Cast Link and Open Episode in Apple
  Podcasts. Cast checks the exact episode against the publisher's feed first,
  and says so plainly rather than play a different one.
- **Podcasts > Open Episode Link...** (Ctrl+Alt+Shift+F8) opens one episode
  from a link someone sent you: an Apple Podcasts episode link or a QUILL
  Cast link. Paste it and press Enter; Cast names the episode and its show,
  then waits for **Play** (Alt+P) or **Add to Play Queue** (Alt+Q). Opening a
  link never plays, queues or follows anything by itself.
- **Copy QUILL Cast Link**, on a ranked episode's menu and in Open Episode
  Link (Alt+Y), copies a one-click link to that exact episode. With the
  installed Cast, clicking one opens Open Episode Link with the episode
  already checked; the portable edition can paste it instead. The link holds
  only the Apple country and the show's and episode's numbers, never an
  address or any audio.

#### Chapters at hand, a tidier queue, and an Inbox in folders

- **Chapter buttons in the main window.** **Previous Chapter**, **Next
  Chapter** and **Chapter List...** sit below the playback buttons. They work
  on the playing or paused episode once its chapters are ready, and are
  dimmed, and skipped by Tab, when it has none.
- **Chapters on an episode's menu.** Shift+F10 on the episode that is playing
  offers Previous Chapter and Next Chapter, and every episode's menu has
  **Chapter List...** (it was called Chapters...).
- **Remove from Play Queue** is on an episode's menu in every list whenever
  that episode is queued. It leaves the episode, its download and playback
  alone. In the Play Queue, the menu also has **Move to Top** and **Move to
  Bottom**, which send the episode to either end without starting it.
- **Arrange in the Play Queue Window...**, on an episode's menu in the Play
  Queue and on the Play Queue's own menu in Places, opens the Play Queue
  window on that episode. There the row menu (Shift+F10) and the buttons
  offer Play Now, Move Up and Down, Move to Top, Move to Bottom, Mark for Move
  (Alt+M), Move Marked Above and Below, sorting, shuffling and grouping, for
  one episode, a selection or a whole group; Ctrl+Home and Ctrl+End in its
  list send a selection to either end. Until
  now that window, and the row menu it gained this release, could not be
  reached from Cast at all.
- **Queue View** in the Play Queue can copy podcast folder paths as an
  expandable tree. Switch back to **Flat List** at any time. **Filter
  episodes** narrows the view by episode or podcast name. Neither the view
  nor the filter changes what plays next.
- **Tools > Downloads > Download Queue Order...** lists the downloads still waiting,
  in the order they will start. **Move Up** (Alt+U), **Move Down** (Alt+D) and
  **Move to Front** (Alt+F), also on the row's menu, change what downloads
  next, and Cast says the new place. **Refresh** is Alt+R; it had shared Alt+F
  with Move to Front, so Alt+F only cycled between the two. A download already
  running carries on, and one you paused stays paused. The Play Queue is not
  changed.
- **Copy podcast folder structure to Inbox**, in Preferences > The Inbox,
  files each newly arriving Inbox episode under a copy of its podcast's
  folders. It starts off, and turning it on or off never moves what is
  already there.
- **Folder > Inbox Folder Mode** shows the Inbox as its own folder tree; Right
  and Left Arrow open and close folders. Uncheck it for one list.
- **Filter episodes**, just above the Inbox list, narrows the Inbox by episode
  title or podcast name as you type. In the tree it keeps the matches and the
  folders they are in. Clear it to see everything again. Shift+Tab from the
  list reaches it; it has no Alt key, because Alt+F stays with **Add to
  Favorites** and every other letter in its name is taken.
- **Open Episode Link**'s Close button has no Alt key. Escape closes the
  window, as before, and Alt+C is free.

#### Copy episodes to a player, hide the ones you never want, and see what is half-heard

- **Copy Files** (Alt+Shift+F) and **Copy All Files** (Alt+Shift+A), on the Edit
  menu, put downloaded episodes on the clipboard as files, so Ctrl+V in File
  Explorer copies them to a Victor Reader Stream, a USB stick or a folder. On a
  podcast they copy all of its downloads; Copy All Files copies every download
  in the list you are in. Only files go on the clipboard, never text, and Ctrl+C
  is still Copy in every text box. Cast says how many it copied and how big they
  are, counts any that are not downloaded, and says so plainly when nothing is.
- **Copy Files to a Drive or Folder...** (Alt+Shift+D) does the copying in the
  background and says once when it is done. Files already there are skipped,
  so copying a podcast again copies only what is new.
- **Hide Episode**, on an episode's menu, now does what hiding should: the
  episode stops counting as unplayed, leaves the Play Queue, and any download
  waiting for it is cancelled. In a list or the library tree, Ctrl+Delete hides
  the episode, or every selected one. Ctrl+Z puts it back, in the
  queue too. **Show Hidden Episodes...** on the podcast's menu brings back one
  hidden episode or all of them.
- **Partly played episodes say so.** The Status reads "Downloaded, in progress,
  23 min left" or "Streaming, in progress, 23 min left", and a podcast reads
  "3 unplayed, 1 in progress". The In progress filter, Continue Listening, the
  Status, the counts and smart playlists now share one rule, so a place in the
  closing credits counts as finished everywhere.
- **Start from the Beginning** (Alt+Shift+B, Episode menu) forgets a saved
  place without marking the episode played; Ctrl+Z brings the place back.
  **Mark as Unplayed** now forgets the place as well.
- **Refresh all podcasts automatically**, in Preferences > Fetching: Off, When
  Cast opens, or every 1, 2, 4, 6, 12 or 24 hours. It sets the same schedule
  the rest of Fetching shows, two feeds at a time, with one sentence at the end.
- **After an OPML import, the imported podcasts refresh on their own**, in the
  background, with one summary sentence, whether or not automatic checking is
  on. **Refresh new podcasts right after an import** turns it off. The check
  when Cast opens is now one quiet run with one sentence too, rather than a
  sentence per podcast.
- The menu on a row, opened with Shift+F10 or the Applications key, offers the
  same commands for an episode or a podcast wherever its row is, the library tree
  included, each with its key. New rows: Cancel Download, Copy Files, Copy Files
  to a Drive or Folder, Go to Podcast, Refresh All Podcasts, Show Download
  Folder in File Explorer and Remove All Downloads. A command that cannot run
  is dimmed, and every row has its own underlined letter.
- Fixed: the Podcasts place's own menu named a command that did not exist, so
  the menu did not open. It opens, and its **Refresh All Now** works.

#### When a podcast moves, Cast finds it

Podcasts change hosts all the time, and the old address often stops working
without saying where the show went. Cast now goes looking for it.

- **Podcasts > Feed Tools > Review Feed Repairs...** (Ctrl+Alt+Shift+O) lists every podcast
  whose feed has stopped working, with what Cast found for each: a new address
  and how sure Cast is, or that it found nothing and the show may have ended.
- **Cast looks on its own.** When a feed has failed for good three checks in a
  row over a week, Cast searches the podcast directories' records of the old
  address, the show's own website, and its name. A name alone is never
  enough. Cast reads every address it finds and makes sure its episodes really
  download, then says once that the podcast is waiting for you to review.
- **Findings** (Alt+F) explains why, under a heading for each question: what
  happened to the old feed, what Cast found, the evidence, old and new side by
  side, your listening history, and anything to know before you update.
- **Enter, or Update to New Address** (Alt+U), switches the podcast to its new
  address. What you have heard, downloaded and started carries over, and
  **Ctrl+Z** puts the old address back.
- **Keep Old Address** (Alt+K) leaves it alone, and Cast does not suggest a
  new address for a month. **Remind Me Later** (Alt+L) takes it off the list
  for a week. **More Actions...** (Alt+M, or the Applications key) has the
  rest: another address Cast found, one you know, the show's website, Copy
  Findings, Look Again and Stop Following This Podcast.
- Nothing changes until you choose. Podcasts waiting for review are not
  refreshed, so they do not repeat the same failure in your notifications, and
  a private feed's sign-in is never sent to a new address.
- **Needs Review**, at the top of your podcasts, lists every podcast waiting
  for you, with a count: "Needs Review (3)". Each podcast also stays in its
  own folder. Enter on it, or on a podcast under it, opens Review Feed
  Repairs on that podcast, and it disappears when nothing is left in it.
- **Find New Address...** is on every podcast's Applications key menu, and in
  Feed Check (Alt+N). It looks for that one podcast now and says what it
  found in one sentence. If it found somewhere, the podcast goes into Needs
  Review; if not, Cast says the show may have ended. A private feed's address
  is never sent to a podcast directory. It is the same command as Feed
  Check's, under one name, so there is one way to do this, not two.
- **When a refresh you asked for finishes**, its last sentence says how many
  podcasts wait, such as "7 feeds have moved; they are in Needs Review."
- **A feed whose episodes are all gone no longer looks healthy.** Once a day
  at most, after a refresh, Cast opens the newest episode's first kilobyte,
  and the second only when the first does not start. When both are gone,
  Feed Check says "Episodes gone", Cast says so once, and if they are still
  gone a day later it looks for the show's new address.
- **Feed Check lists podcasts in Needs Review first**, as "In review, not
  refreshed", so you can see which feeds Cast is not reading and why.
- **Update to New Address leaves a saved sign-in behind** when the new address
  is on another host, and Ctrl+Z gives it back.
- **An episode that is no longer on the publisher's server** now suggests
  Mark as Played to set it aside until the publisher puts it back.
- To stop Cast looking by itself, clear **Look for a new address when a feed
  stops working** in Preferences > Fetching.

#### Choose which podcasts an OPML import brings in

- **Importing everything is still one key.** The Import OPML window opens
  with every podcast in the file listed and included, and Enter imports the
  lot.
- **Each row says what will happen to it**: "Included: Accessible Podcast, in
  Tech" or "Left out: Front Burner, in News". There are no checkboxes to hunt
  for.
- **Space** includes or leaves out the podcast you are on. **Ctrl+A** includes
  every podcast shown and **Ctrl+Shift+A** leaves them all out. The **Include
  All**, **Leave All Out** and **Invert** buttons do the same. Typing a letter
  jumps to the next podcast whose name starts with it.
- **Filter podcasts** (Alt+F) narrows the list by name, folder or address as
  you type, and says how many match when you pause. The buttons then act on
  exactly the podcasts shown, so to leave out every CBC show, type "cbc" and
  press **Leave All These Out**. Escape clears the filter.
- **Folder** (Alt+D) shows one of the file's folders at a time, so a whole
  folder can be left behind. A folder whose podcasts are all left out is not
  created.
- **Podcasts you already follow** start left out, and their rows say so.
  Including one files it into the file's folder without following it twice.
- **The Import button names the count**, such as Import 128 Podcasts, and
  tells you if nothing is included. Every change is spoken and brailled with
  the count for the whole import.

#### Smaller changes

- **Import OPML opens the file picker.** Import OPML... (Ctrl+Alt+I, an
  Advanced row on the Podcasts menu) and the empty library's Import Podcasts
  from OPML row used to open the Add Podcast window. They now go straight to choosing your file.
- **An empty library's three rows each do their own thing.** Enter on **Add a
  Podcast by URL...** puts you in the address field, **Find a Podcast...** puts
  you in the search box, and **Import Podcasts from OPML...** opens the file
  picker. Each row's context menu now starts with that row's own action.
- **You choose how many redirects an episode link may follow.** Preferences >
  Fetching > **Most redirects an episode link may follow**: 15 unless you
  change it, anywhere from 5 to 50. Raise it if a download says "That episode
  redirected too many times". Every step is still checked.
- **An episode the publisher removed says so.** A download the server answers
  with "not found" or "gone" now says the episode is no longer on the
  publisher's server, rather than that the server refused it, and Cast does
  not keep retrying it.
- **A podcast that has moved for good is followed by default.** Cast saves the
  new address, so the show is not lost when the old host stops forwarding, and
  tells you once. A podcast with a saved sign-in is never moved to another host
  this way. Turn it off with **Follow permanent feed redirects** in
  Preferences > Fetching.
- **A feed an OPML import finds gone for good goes to Needs Review at once.**
  When the import's check finds a feed removed, or an address that no longer
  leads to a feed, Cast starts looking for the podcast's new address right
  away, instead of after a week of failed refreshes, and says how many went to
  Needs Review. A feed that was only slow or busy is left to the refreshes.
- **Copy Details on a failed download.** When an episode's download has
  failed, its row's context menu (Applications key or Shift+F10) in the
  main window and in the Podcast Manager has **Copy Details**, and so does a Download
  row in Help > Support > Recent Problems, as a button and on the row's own menu. It
  copies a short note to paste into a message to support: what Cast said, the
  podcast and episode, the name of the server, the time and Cast's version.
  Never a full address, a user name or a password. Cast says "Details copied".

#### More of your podcasts just work

Before release, Cast was run against a real library of 1,307 podcasts, and
everything that failed in Cast while a web browser could play it was fixed.

- **Episode links that pass through several listener-measurement services**,
  as many Megaphone and Art19 shows do, now download. Cast used to give up
  after five steps.
- **Shows on CloudFront** (Buzzsprout, Spreaker, Audioboom, Anchor and
  Simplecast) no longer fail now and then with "connection forcibly closed".
  When one of a site's addresses does not answer, Cast tries the next, the way
  a browser does, and gives up on a silent one after 8 seconds rather than 30.
- **Every Eyes on Success episode downloads again.** A site address written
  with capital letters now connects, for feeds as well as episodes.
- **WordPress.com podcasts**, such as iAccessibility's, are no longer turned
  away by a "checking your browser" page, and an OPML import no longer calls
  them unreachable.
- **A public episode that moves from a secure address to a plain one** now
  downloads. A private feed's episode still never does, so a password is never
  sent unprotected.
- **An episode on a server whose security certificate has expired says
  so**, in the same plain sentence a feed gets, instead of calling it a
  dropped connection and quoting Windows' own message.
- **Episodes behind a long chain of measurement services now play when
  streamed**, not only when downloaded. The player stops after 8 steps, so
  when one will not open, Cast follows the chain itself, the way its downloads
  do, and plays the episode from where it ends, at the same place. This never
  happens for a podcast with a saved sign-in.

#### Keys and windows

- **Enter on a "more" row does what it says.** In the library, Enter on "N
  more" under a view opens that view's episode list, and Enter on "N more" at
  the end of a Find goes back to the Find box so you can type more of the name.
- **The library's row menu starts with what Enter does.** On a view, a "more"
  row or a "Loading" row, the Applications key now offers Open, Open the
  Episode List, Type More of the Name or Load Episodes first, with Add Podcast
  after it.
- **Enter previews a chapter in Review Chapters**, instead of saving and
  closing the window.
- **Enter on a test edits it** in an Episode Filter rule and in a Lineup's
  Edit Rule window, instead of saving the whole rule.
- **Smart Playlist Rules**: **Alt+I** sets Published within days and **Alt+U**
  Minimum minutes. Cast counts the matching episodes when you pause typing, so
  you can keep editing.
- **Play Queue**: **Alt+M** marks an episode to move, and **Alt+V** moves the
  selection straight to the bottom.
- **Now Playing** keeps responding while it saves your note. If the note cannot
  be saved, the field keeps what you wrote so you can try again.
- **Restore from a Backup** starts on No, checks the incoming files before it
  replaces your library, and puts things back if a write fails. If it leaves a
  recovery folder, it names it.
- **Choosing a folder** in Move to Folder: type part of a name in **Find
  folders** and press Enter to review the matches, then choose the destination
  in the tree and press Enter there. To take a podcast out of a folder, clear
  the search and choose **Library (top level)**. File to Inbox Folder works the
  same way, with **Inbox (top level)**.
- **Chapter List** (Episode menu) reads each chapter's title before its time,
  and Enter plays from there. On a chapter, Shift+F10 offers **Skip > Skip
  While Playing** to pass over it, and **Skip > Stop Skipping Any** to clear
  those marks. Changing episodes clears them too.
- **Clips**: in Now Playing, press `[` for the start and `]` for the end
  (outside a text field). Back in the main window, **Episode > Clips > Make Clip...**
  lets you adjust the times, and **Episode > Clips > Clips...** lists what you saved.
  If they are missing, turn on **Transcripts and chapters** in View > Customize
  Features.
- **Every key does one thing, even with every feature on.** Three keys were
  each shown beside two commands, so one of the pair never worked. Chapter
  List keeps **Ctrl+Alt+L** and **Add Personal Audio...** moves to
  **Alt+Shift+P**. Recent Problems keeps **Ctrl+Alt+Shift+P** and **Clips...**
  moves to **Alt+Shift+C**. Make Clip keeps **Ctrl+Alt+Shift+M** and **Media
  Tools** (an Advanced row) moves to **Ctrl+Alt+Shift+F1**. On the Help menu,
  no two rows share a letter: **Command Palette** is now Alt+H, then E, and
  **User Guide** is Alt+H, then D.
- **Offline books**: choose Full setup, or keep Documentation selected in
  Custom, to keep the user guide, release notes and this page on your
  computer. Compact leaves them out. In Setup, Create a desktop icon starts
  unchecked and an update keeps your last choice; Launch QUILL Cast now, on
  the last page, starts checked.

### An episode says when its download failed or its file has gone (2026-11-28)

In the episode list, a download that failed used to read "Streaming", the same
as an episode nobody asked to download, so you never learned it had stopped.
It now reads "Download failed, will stream:" and the first sentence of the
reason, such as "The disk is full (2 GB free)." A downloaded episode whose file
was deleted or moved outside Cast used to read "Downloaded", a promise that it
plays without a connection; it now reads "File missing, will stream. Download
to get it back", and the Downloaded column says "File missing, streams".
Nothing is spoken; the row says it when you reach it.
### A Now playing box in Now Playing (2026-11-28)

- **Now playing** (Alt+G in the Now Playing window) is a read-only box with
  the episode, the chapter, the position with how far through you are, speed,
  volume, the sleep timer, the episode's date and number, and where its
  chapters came from, one fact a line. It does not change while you are
  reading it. Quill Radio's player box shows the same lines.

### Real chapter names from more places (2026-11-27)

- **Chapters written into the feed** (Podlove Simple Chapters) are read, even
  in Safe Mode, since they cost no download.
- **M4A and MP4 episodes** have their chapters read too, not only MP3s.
- **A streamed MP3's own chapters** are found once its first seconds have
  arrived; before, a streamed episode never had its file's chapters read.
- **The real name wins** when an MP3 writes "Chapter 3" in one place and the
  real title in another, and only the chapters its table of contents lists
  are shown.
- A chapter with no name is "Untitled" rather than a made-up "Chapter 3", and
  a list of unnamed marks gives way to named ones in the show notes.

### Where you are, and chapters by name (2026-11-27)

- **Chapters are named, title first.** Player Information says "Chapter:
  Listener mail, 3 of 12, from the publisher" instead of "Chapter: 3 of 12".
  A chapter with no title says "Untitled", never a made-up "Chapter 3".
- **Where Am I?** (Playback menu and the Now Playing menu, Ctrl+Shift+W) says
  the chapter, how far into it you are and how much of it is left, then the
  same for the whole episode, ending with the percentage through it when the
  length is known. Press it twice quickly to copy the sentence. It
  is Quill Radio's key for the same command. **New Episodes moved to
  Ctrl+Shift+F** to make room.
- **Say Current Episode** (Ctrl+T) adds the chapter and the time.
- **The Position slider reads as a time** ("12 minutes 34 of 58 minutes"),
  not as a percentage.
- The Now Playing window's menu has **Time Remaining** (Ctrl+Shift+T) too.

### Syncing with your phone: faster, safer, and yours to control (2026-11-26)

#### Faster and more careful

- **A sync with a large library is now quick.** With a phone sharing a
  thousand places and tens of thousands of episodes here, a sync could take
  twenty seconds; it now takes a moment.
- **Finishing an episode on your phone finishes it here too,** properly: a
  download you asked to remove after playing is removed, and Quill Radio no
  longer offers to resume it.
- **Cast says what it skipped, and why**: a file still downloading from your
  cloud service, a device unused for six months, or a device whose clock is
  wrong. None of them can win over your real, recent place.
- **Two devices with the same name in the folder** (after restoring a backup,
  say) no longer fight over one file: Cast leaves the other one alone and
  starts its own.

#### Your choices

- **Podcasts followed or unfollowed on another device:** follow or unfollow
  here too, or have Cast tell you and leave it to you.
- **Folders and per-podcast speed** can each be shared or kept here.
- **New podcasts** can start as shared, or as kept on this computer.
- **Keep one podcast on this computer only,** in Settings for This Podcast.
  Podcasts you sign in to always stay here.


### A download's status lands in its own column (2026-11-26)

- **Status and Downloaded follow your column layout.** When you had moved or
  hidden episode columns with Choose Columns, a download finishing wrote its
  status into whatever column happened to be fourth (Time Left, say), or into
  a column that was not there. Rows now update by column, wherever you put it.
- **The Inbox, folders and the other all-podcast views use your columns too.**
  They had always laid out Title, Published, Duration and Status in that fixed
  order, whatever you chose.
- **Only the cells that changed are rewritten**, so a download making progress no
  longer makes your screen reader read the whole row again.

### Show notes and transcripts open in QUILL, saying where they came from (2026-11-24)

Send to Editor, Send Show Notes to Editor, Open Transcript in Editor and the
Transcript window's Open in QUILL put the text on the clipboard and said "Show
notes copied to clipboard", even for a transcript, and Send to Editor then
also said "Sent show notes to a new document", which was not true. Now each
saves the text as a Markdown document in Documents, in a folder called QUILL
Cast, and opens it in QUILL (or QUILL Lite), with one sentence first that
says where it was saved. The document names the episode, the show and QUILL
Cast. A transcript sent from the Transcript window also names the moment
your cursor is on, lists your bookmarks in that episode with their notes, and
opens in QUILL with the cursor on that line. Sending the same thing again
reopens the copy you have; a copy you edited is never written over. Without
QUILL or QUILL Lite, the document stays saved and Cast says so.

### Back to where you were before a jump (2026-11-24)

**Playback > Back to Where I Was** (Alt+Left) returns to where you were before
Go to Position, Next or Previous Chapter, or a chapter chosen in the Now
Playing window, and says the time. Press it again to return. Before, a jump
was one-way, and the place you jumped from was saved over within fifteen
seconds.

### Lineups: one true sentence when handing to Quill Radio (2026-11-24)

Pressing Enter on a station or video in a Lineup said "Opening Quill Radio."
and then "Sent to Quill Radio to play.", and when Quill Radio was not
installed it offered to install it and still said it was sent. Now it says one
sentence; without Quill Radio it says "Quill Radio is not installed with this
copy, so nothing was sent."


### An empty library says how to fill it, after the welcome (2026-11-24)

The sentence an empty Podcasts place says was spoken while the window was
still being built, before it was on screen and before the welcome opened
over it, so nobody new ever heard it, and closing the welcome left you on a
silent, empty tree. Now Cast waits: once the welcome is answered (or at once,
if you have had it), your cursor is on the place Cast opened on, and an empty
place says once what fills it. Choosing Add Your First Podcast opens that
window with nothing said over it. Podcasts now names the key and the
internet: "No podcasts yet. Add Podcast (Ctrl+N), in the Podcasts menu, finds
one by name or by its address, over the internet." It no longer names Import
OPML, which the default Simple menus do not show.

### Sound Enhancements: hear a change before you keep it (2026-11-24)

In the Sound Enhancements window (Ctrl+E), each change to a preset, a slider,
Even Out Volume or Smart Speed is now heard on the playing episode a moment
after you make it, the way Quill Radio's Sound Enhancements works. Nothing is
saved until Apply. Close, Escape or Ctrl+W puts back a change you heard but
did not apply, and says so. Before, a change was heard only after Apply, which
also saved it. Stepping a slider a press at a time while the episode reloads
waits for the reload, so the episode keeps playing from where it was.

### F1 says what is unavailable for the row you are on (2026-11-23)

F1 on the episode list now also says which menu items are unavailable for the
selected episode or podcast, and why, from the same reasons the row's menu
has. Pause Download was dimmed with no reason; it now says nothing is
downloading.
### Chapter moves say where you are (2026-11-23)

- **Next and Previous Chapter** (Ctrl+Alt+Right, Ctrl+Alt+Left) say the
  chapter's name and place, "The interview, chapter 3 of 7.", and
  "estimated" for a chapter Cast worked out rather than one the podcast
  published.
- **Previous Chapter restarts the chapter you are in** when you are more than
  three seconds into it, as Radio and the Media Player do. Twenty minutes into
  the first chapter it used to say "Already at the first chapter."
- At either end the chapter keys say "This is the first chapter." or "This
  is the last chapter.", the words Radio and the Media Player use.
### The update offer waits until you stop listening (2026-11-24)

The daily update check used to open its window as soon as it came back,
which at launch was right on top of the episode QUILL Cast had just
resumed, and it could open while Cast sat in the tray. Now the offer
waits: never in the first minute, never while an episode plays, never
while you are typing, and never while QUILL Cast is not the window you are
using. It waits about 20 seconds more after you stop. While it waits, the
status bar and Update History say once what is waiting, and nothing is
spoken over the episode. **Help > Check for Updates** opens the waiting
update at once. On Beta and Dev, "Update downloaded" is written on the
status bar instead of spoken.

### A linked document, made accessible (2026-11-21)

Episode > Share and Send > Convert Linked Document with Scribe for Documents... (Alt+Shift+F6)
finds the links in the selected episode's show notes that point straight at
a PDF or another document, and sends the one you choose to Scribe for
Documents, which rebuilds it as accessible Word, HTML, EPUB, DAISY, MP3 or
braille. With one link the Convert dialog opens at once; with several, a
list asks which. The result opens in QUILL, or QUILL Lite, from Conversions on This
Computer. The Tools menu's Scribe for Documents submenu holds Conversions on This
Computer, Documents in My Scribe Account, Scribe Status, Repeat Last Scribe Message
and Scribe for Documents Options, on Alt+Shift+F7 to F11.

### The newest choice is the one saved (2026-11-20)

A listening record still waiting to be saved could be written after a choice
Cast saves straight away, such as Resume on Launch, and put the old choice
back after a restart. Cast's settings are now written in the order you made
the changes, and Retry in Activity never brings back an older save.

### Quill Cast says what really happened, once (2026-11-19)

A speed change is reported after it is
saved, and when the episode playing kept its own rate (a scan, or a file with a
speed of its own) Cast says so, as "The episode playing stays at 1x." Chris's
report of "saved" while the old speed played is the reason. Preferences says
one sentence for one OK ("Preferences changed: 2 changes, in use now.") instead
of three. Backups, exported audio, OPML exports, import reports and saved
transcripts say the folder as well as the file. A restored backup that could
not refresh the view says so aloud instead of ending in silence.

### Downloading an episode no longer stalls Cast (2026-11-18)

Chris Nova reported (2026-11-18) that while an episode downloaded, the
computer seemed to pause until the "downloaded" sound. The download itself ran
in the background, but it reported its progress after every 64 KB it read,
about a thousand times for an hour-long episode, and each report made Cast
refresh its status bar and the Podcast Manager. On a fast connection those
reports came faster than the window could answer them, so keys and the screen
reader waited behind them. Progress is now reported at most twice a second,
and always at the last byte, so the readout still moves and the window stays
free. QUILL's own podcast downloads use the same code and get the same fix.

### When the next queued episode cannot start, Cast says so (2026-11-18)

Chris Nova reported (2026-11-17) that with two episodes in the Play Queue, the
first played to its end and the second did not start until he started it.
Cast now checks that the next episode really started. If it has nothing to
play yet (not downloaded, not in the playback cache, no working address),
Cast says "Could not start the next episode", with its title, instead of
announcing "Up next" over silence.

### A streaming show downloads what you queue (2026-11-18)

**Download Queued Episodes** (on by default) promises that an episode you
queue is fetched, because you mean to play it. For a show set to stream it
did nothing: Cast stopped looking before it got to the queue, so a queued
episode streamed, and so did one you had marked Download by hand. Chris Nova
found it: he streams by default and wanted only what he queues, including
episodes Auto-Queue adds, on his disk. Now a streaming show still downloads
nothing on its own, but it fetches what is in the queue (with the setting
on) and any episode marked Download.

- **At once, not at the next refresh.** An episode is fetched the moment it
  joins the queue, however it got there: Add to Queue, Play Next, Auto-Queue,
  a lineup, a watched folder or the AI. Before, it waited for the show's next
  feed check, so the queue could reach an episode before it had arrived.
- **One episode with nothing to play no longer stops the queue.** If the next
  queued episode cannot start, Cast says which, and plays the one after it:
  "Could not start Two: nothing to play yet. Playing Three instead." The one
  passed over stays in the queue.

### Downloads say why they stopped (2026-11-18)

"Download connection dropped; reconnecting" was said for every download
that stopped, whatever the reason, and Cast tried five more times. Jessica
Dail heard it again and again on a BrailleNote Evolve, where a nearly full
drive was the likely cause. Now:

- **A full disk is said aloud:** "The disk is full (120 MB free). Free some
  space, or delete episodes you have played, then download again." It is not
  retried, because trying again fills the same disk.
- **A server that refuses** (an episode not found, or forbidden) is recorded
  in Recent Problems as that, and not retried. A busy server is still tried
  again, and so is a dropped connection, which is what the message now
  means.
- **The diagnostic log says what happened:** the server's name (never the
  rest of the address, which can carry a private feed's password), the kind
  of error, how much had arrived, whether the server let the download carry
  on from where it stopped, how many downloads were running, and the free
  space.

### Earlier in 2.0

The release notes (Help > News and Changes > Release Notes, Ctrl+Alt+R) describe 2.0 for
listeners. The changes below are grouped by subject, so you can move through them by heading:
the main window, listening, sound and volume, your library, feeds, dictation
and AI, help and notifications, Preferences and keys, updates and installing,
and speed and reliability.

### Finishing an episode means finishing it, and Earshot's latest ideas (2026-11-15)

You get to the closing credits, press Stop, and go and make tea. Until now
QUILL Cast thought you were 99 percent through and kept the episode waiting in
Continue Listening for ever. Not any more: **stopping in an episode's last
minute counts as finishing it**. It is marked played, it leaves Continue
Listening, and episodes left there before today tidy themselves away too. A
pause still keeps your place, because a pause means you are coming back. How
close to the end counts is yours to choose: **Count as finished when stopped
within the last**, in Preferences > Playing or Settings for This Podcast.

The rest of this release keeps Cast in step with Earshot, the iPhone podcast
app made for the same listeners:

- **The Play Queue can keep what you finished.** Turn on **Keep finished
  episodes in the Play Queue** and a finished episode stays where it was, its
  row ending ", played", so the bit you missed while carrying the shopping in
  is one Enter away. **At the end of the queue, start again from the first
  unplayed episode** carries on from the top when the last one finishes, and
  never plays a finished episode twice.
- **Clear a backlog in four keys.** Ctrl+A selects every episode in a list and
  says how many; Ctrl+Space on the three you want to keep; Alt+Shift+I inverts
  the selection; then mark the rest played. **Mark Episodes as Unplayed** joins
  Mark as Played on the menu, for when you change your mind.
- **Even out the volume, as much as you like.** Light, Balanced or Strong,
  with Earshot's own settings, so a whispering guest and a laughing host meet
  in the middle, or nearly shout in a noisy car.
- **Groups move as groups.** In a grouped Play Queue, Move to Top on a group
  heading moves the whole podcast or folder, and Mark for Move on a heading
  picks the group up to put it wherever you like.
- **Look before you follow.** Preview now shows each recent episode's
  description, not just its title.
- **Statistics by folder.** Listening Statistics narrows to one folder and
  everything inside it, or to podcasts in no folder.
- **Played and unplayed.** Cast now says what Earshot says: an episode is
  played or unplayed, everywhere from the library counts to the Command
  Palette's **Play an Unplayed Episode**.

And some fixes you will be glad you never meet:

- **The outro skip lets you hear the end** when you go back into it yourself,
  or pick up an episode you left there, and it no longer ends a short episode
  the moment it starts.
- **One bad chapter time no longer loses all the chapters**, and a feed with an
  impossible soundbite time no longer stops refreshing.
- **Listening Places will not write over a file it did not write,** and says
  when it could not write at all, so your place never quietly stops
  travelling between computers.
- **Mark as Played and Next** now does everything finishing does: it travels
  to your other computers and to Quill Radio, counts in your statistics, and
  tidies the download if you asked for that.

### Checking on a schedule actually checks (2026-11-13)

- **Turning on the automatic check now starts it.** Cast saved Look for new
  episodes on a schedule and Look at the schedules every in its own settings
  file, but the check read QUILL's settings instead, where the switch is off.
  So whatever you chose, Cast kept saying "Podcast feeds are only checked when
  you ask", and nothing was checked until you pressed F5. Reported on the
  QUILLVille list.
- **Changing only how often Cast looks now takes effect** when you save
  Preferences, instead of after the next launch.
- **Saving a schedule starts it straight away.** If the automatic check is
  off, Change Schedule now says so in the same sentence, rather than leaving
  you to wonder why nothing happens.
- **Each podcast's own schedule is now what decides** whether it is due: set
  times, learned and publisher's-hint schedules were saved but the check still
  went by the older every-so-many-minutes setting.

### Connecting to Spotify works, and says why when it cannot (2026-11-04)

- **Connect now opens your browser.** The sign-in was being handed to the
  background worker the wrong way, so after "opening your browser" nothing
  happened, and no Spotify sign-in could ever finish. Fixed in QUILL Cast and
  Quill Radio.
- **The sign-in window shows the exact redirect address**, with Copy Address,
  says what went wrong in one sentence, and has Show Diagnostics and Copy
  Diagnostics for a report to send to support. The report never shows a
  password or token.

### Pictures stay on the internet (2026-11-09)

- **Ask About an Image never fetches a picture from your own network.** A
  feed chooses its picture addresses, so one pointing at your router, a
  printer or this computer, or redirecting there, is now refused and nothing
  is sent.

### AI menu (2026-11-03)

- **One AI menu, the same in every app** (2026-11-03). The AI menu now reads in four groups, in the same order in every QuillVille app: the ways to ask; what this app's AI does; Which AI Am I Using and Choose Your AI; and **Accounts and Usage**, a submenu holding Use My Own AI Key, Use My ChatGPT Subscription, Usage and the Privacy Agreement (and, where the app has them, Connect or Sign Out and Web Searches Left). Every command keeps its key wherever it now sits.
- **Your own key is not only OpenAI** (2026-11-03). Before you have saved a key, Choose Your AI's own-key row now names every service it can use: OpenAI, Google Gemini, Anthropic Claude, OpenRouter, Ollama Cloud, a service of your own, or Ollama on this computer, which is free and sends nothing. It used to say only OpenAI.

### Late October and early November

- **A second sound scheme: VS Code Signals** [2026-11-02]. QUILL Cast plays
  the QUILL family's sound scheme, and there are now two: Ink, still the
  default, and VS Code Signals, the accessibility signal sounds from Visual
  Studio Code, used under the MIT licence. Choose in the Sound Scheme window
  of QUILL or QUILL Lite, or in QUILL's setup wizard, and QUILL Cast plays it
  from the next time it starts. Anything it has no sound for stays quiet, or
  is spoken instead.
- **Find and Follow** [2026-11-01]. AI > My Podcasts > Find and Follow
  (Ctrl+F3) takes a request in plain words, such as "find a podcast about
  birds, follow it and put it in a Nature folder", and carries it out with
  Cast's own directory search, follow, folder and Play Queue code. Reading
  what you follow never asks; following, making a folder, moving a podcast
  and queueing an episode each ask first, and the first three show the change
  as text before anything happens. It never unfollows, deletes or downloads.
  It needs My GitHub Copilot or Codex; with another AI the row says "(needs
  Copilot or Codex)" and nothing is sent. Build Me a Listening Run's access
  key is now B, to make room.

- **Choose Your AI and Ask** [2026-11-01]. Cast keeps its own AI choice, with
  the five rows the editors have; **Choose Your AI** is Ctrl+Shift+F8, **Which
  AI Am I Using** Ctrl+F8 and **Ask** Ctrl+Shift+8, and the status bar ends with
  an AI cell. Ask is about the episode you are on, its notes, chapters and your
  place, never the audio. **What Did I Miss in This Episode?** is a new row
  on the AI menu. **Ask About an Image** (Ctrl+Alt+F5) offers the podcast's
  artwork and the show notes' pictures, fetched once when you choose one. The
  first time on each AI, it says where pictures go and asks Yes or No first,
  with No the default, before anything is fetched (2026-11-01). Free
  AI Usage is now **AI Usage**, one list for every AI you set up.

- **ChatGPT plan sign-in holds through a brief problem** (2026-10-31).
  A temporary failure on OpenAI's side while renewing the sign-in no longer
  signs you out, a renewed sign-in that cannot be saved is reported, the
  plan's model list keeps OpenAI's order, and Open ChatGPT Usage goes to
  chatgpt.com/settings/usage.
- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Cast does not itself expose GLOW. Its exact source, and that of
  every other GPL, LGPL or AGPL part, is published with each release. Portable
  editions leave GLOW, and with it PyMuPDF, out. See Licences and Notices.
- **Windows Media closes cleanly after an audio device change** (2026-10-27).
  The shared player no longer keeps Windows audio-device objects in a cache and
  removes its event handlers when it stops. This fixes a crash on exit after the
  output device was listed or switched; choosing a device and playing work as
  before.
- **Controls that had no label now have a spoken name** (2026-10-30).
  JAWS, NVDA and Narrator used to announce them as a bare role, such as
  "edit" or "list". The sleep timer's custom minutes box now says what it is.
- **Show notes links follow your colours** (2026-10-30). Links in show
  notes use the system link colour, which a Windows high contrast theme sets,
  instead of a fixed blue that was 2.2:1 on a dark theme. They stay
  underlined, so a link never depends on colour alone.
- **Sharp text at any display scaling** (2026-10-31). QUILL Cast now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  If something still looks wrong, see "Text looks blurry, or a window is
  the wrong size" in the user guide.
- **Pygments in the notices** (2026-10-31). The shared runtime now bundles
  Pygments, which QUILL and QUILL Lite use to read code and web pages for
  spell check, so QUILL Cast's third-party notices list it.

### The main window and getting around

- **One window of places.** The Places list (Inbox, New Episodes, Continue
  Listening, Favorites, Playlists, Personal Audio, Play Queue, Downloads,
  Notifications and Podcasts) beside the place you are in, and the show notes
  of the episode you are on one Tab away. The Podcast Manager, the Play Queue,
  Downloads and Continue Listening windows are places now. Reorder, hide and
  rename places, or choose them in Go > Places (Ctrl+Shift+G).
- **Now Playing (Ctrl+2)**, with a position slider, chapters, the sleep
  timer, the show notes and a note of your own. **Episode > Player
  Information... (Ctrl+I)** has a menu row of its own.
- **Customize Features** switches off any of 48 areas, with three profiles,
  and what is off leaves the menus and lists.
- **Find in library** above the list (Ctrl+F): part of a podcast name, an
  episode title or one of your notes. Escape puts the list back.
- **Windows that stay open beside the library.** Listening Statistics, Year
  in Review, About This Episode, Sound Enhancements, Feed Check, Episode
  Filters, Settings for This Podcast, Add Podcast, Show Notes, the Transcript,
  Notifications and Watched Folders are windows of their own on the Window
  menu. Escape or Ctrl+W takes you back to where you opened them.
- **Cast remembers where you were in each podcast** (2026-10-16). Press Enter
  on a podcast in Favorites and its list now opens on the episode you last had
  selected there, after a restart too, instead of on the first row. The
  episode is found by who it is, so new episodes, a sort change, View > Show
  and a refresh do not move it; if it has gone, you land on the episode
  published closest to it. Mixed lists (New Episodes, the Inbox, the Play
  Queue) never move a podcast's place. See "Where you were in each podcast" in
  the guide.
- **Arrow keys stay in the control being used.** Left Arrow collapses an
  expanded folder before leaving the Podcasts tree. Selecting Podcasts in
  Places does not automatically move focus into the tree, and Up Arrow at the
  first list row stays in that list. Podcast context menus expose Refresh Feed.
  Opening an empty podcast starts a check before treating it as genuinely empty.
- Winamp playback letters work in Now Playing. Main library, Places, and
  episode lists keep their letter typeahead; holding Shift+Right to scan
  works in the Now Playing window, with the other player keys. This fixes C announcing "Nothing is playing" when
  trying to jump to a podcast.
- **Help > Keyboard Help > Keyboard Shortcuts... and Tools > Global Hotkeys...** The same Keyboard Manager and Global Hotkeys manager QUILL uses, scoped to QUILL Cast's own commands. A new **Show/Hide QUILL Cast to the Tray** command can be given a system-wide key (Ctrl+Alt+Shift+F12 by default) so the window tucks away or comes back even when another program has focus.

#### A first-time listener is welcomed

Three screens on a genuinely first launch -- welcome, add your first podcast,
you're set -- with **Skip** as a first-class button rather than a small link,
because somebody who already knows what a podcast player is should be able to
leave in one keystroke.

Cast shows them at launch, and remembers that it has. It stays
away entirely from anybody who already has podcasts, however they got there --
an imported OPML, a restored setup, an upgrade -- because explaining how to
add a first podcast to somebody with two hundred is a way of saying nobody
checked. Skipping counts as done: somebody who skipped chose to, and asking
again next launch would be overriding that with a guess.

#### Tutorials that watch you use the app

- **Help > Tutorials... (Ctrl+Alt+F1)** -- 25 guided tutorials, 186 steps, in
  five tracks: your first hour, keeping up, listening well, one podcast at a
  time, and making it yours. The middle track is five lessons on its own, because the Inbox, the
  Play Queue, automatic downloads and their caps are one system and only make
  sense together.

- **A step names a command, not a key**, so the key you read is the key you
  actually have. **Try it** runs the step exactly as its key would. And
  **Follow me** watches the app once a second -- *state*, never keystrokes, so
  the menu, the key and the palette all count -- and when it sees the change it
  says what it saw ("Done: you have a new subscription.") and reads the next
  step. Nothing is graded and every step still has Next.

- **It is a real window, not a wizard**, so you can leave it open, work in the
  app, and hear the lesson move on behind you. Your place is kept per lesson,
  and typing "here" in the filter narrows the contents to the tutorials about
  the window you came from.

- **The tutorials book is made from the lessons themselves**, so the book
  and the app always agree.

#### The menus are yours

- **Quick Actions...** (Podcasts menu, an Advanced row) puts the actions you actually use where you expect them. Three lists -- episode, podcast, and Play Queue -- each reorderable with Move Up, Move Down, and Make Default. **The first action in each list is what Enter does.** The first nine also answer to **Ctrl+1** through **Ctrl+9** in the episode list, so the ones you use constantly need no menu at all. And the whole list is the order of the right-click menu, so muscle memory holds. Nothing changes until you change it: the shipped order puts Play first for an episode and Play Next Episode first for a show, exactly as before.
- **Read the podcast name first**, an accessibility preference for cross-show lists. In a list of two hundred rows from forty shows, whichever name comes first is what you can skim by first letter -- and which one that should be depends entirely on how you look for things.
- **Start on this view**: choose which part of the library QUILL Cast opens on -- New Episodes, Continue Listening, the Inbox, Favorites, Recently Expired, or the top of the tree.

### Listening and playback

- **Your place is kept even if QUILL Cast never gets to shut down properly.** The resume position was only written when *you* did something -- pause, stop, change episode, or quit cleanly. Every other ending took it with you: a crash, a power cut, Task Manager, a forced restart. You came back to your last pause, which after an uninterrupted hour is an hour ago. It now saves every fifteen seconds while an episode plays, so the worst an unclean exit can cost is a sentence.
- **Playback > Play Queue Run > Mark as Played and Next is Ctrl+Alt+Shift+Down**,
  Next in Queue's key with Shift added. Its old key, Ctrl+Alt+Shift+Q, is
  QUILL's show-and-hide key for the whole of Windows, so while QUILL ran the
  key went to QUILL and the row never fired. The menu now shows whatever key
  it is bound to, and Alt+Shift+Up and Down in the places list no longer
  catch it with Ctrl held.
- **Play/Pause tells you when the player refused.** If the audio engine does
  not accept a play or pause, Cast says so instead of claiming it is playing
  or paused. Pressing Play/Pause while an episode loads decides whether it
  starts paused, and pausing takes effect at once.
- **Cast's player leaves your own mpv setup alone.** Scripts you installed
  for the mpv player no longer load inside Cast, so they cannot slow it down.

#### Deciding what happens next

- **Stop After This Episode** (Playback menu): a one-off that stops instead of auto-advancing, clears itself when it fires, and never survives a restart. QUILL Cast says "Will stop after this episode" when you turn it on.
- **Two switches for what follows an episode.** Podcast Settings now has "Play the next episode in the Play Queue" (on -- what QUILL Cast has always done) and "When the queue is empty, keep going with the same podcast" (off, new). With both off, playback stops at the end of the episode you started, which is the entire point of having the pair.
- **Finishing a mid-queue episode no longer throws you back to the top.** Play the ninth thing in your queue, and when it ends the tenth follows -- not the first. It always jumped to the queue head before.
- **Playback speed is a real range**, replacing six fixed choices that stopped at 2.0x. **Speed Up** (Ctrl+Shift+Up), **Speed Down** (Ctrl+Shift+Down), and **Reset Speed to Normal** (Ctrl+Shift+0) change it from the keyboard while you listen, and say which speed and whose -- the playing podcast's own, or the shared default when nothing is playing.
- **Mark All as Played...**, per podcast, always confirmed by name and count. The episodes stay in your library and downloaded files are not deleted; they simply leave the Inbox, because the Inbox is unplayed episodes and these are no longer that.
- **Sleep timer: "End of this episode"** is now a choice in the timer, and it follows the episode rather than a clock -- seek forward and it moves with you instead of cutting you off early. **Extend 5 Minutes** appears on the timer while it counts down and on Playback > Sleep, and it also undoes any fade already in progress, because the point of extending is that you are still listening.

#### Bookmarks and your notes

**Bookmark This Moment** on the Episode menu marks where you are in one
keystroke, and **Bookmarks...** on the same menu is the list -- Enter goes there, with
Share, Edit Note, Delete and Export beside it.

**No note is required.** Episode notes used to insist on text, so "I was here"
-- the commonest kind of bookmark there is -- was not a thing you could record.
It is now, and the note can be added later from the list if it turns out there
was something to say. Sharing a bookmark with no note says the place rather
than a sentence with a dangling colon.

**The list is shared with Quill Radio.** A bookmark dropped in Radio is here,
and one dropped here is there. No sync, no account, no merge: both apps spell
the same episode the same way and read one file in your shared data folder,
exactly the way your place in an episode already travels between them. Rows
this app cannot open -- a bookmark Radio made on a live station -- still
appear, with Go There dimmed and a reason, because hiding them would leave you
wondering where your bookmark went.

Export writes the lot as Markdown, grouped by what each bookmark is in, for
anybody keeping a listening log.

- **Your episode notes are reachable from the player.** A note is something you make *while listening*, so needing to leave the player, find the episode in the library tree and open its context menu to read your notes back was the wrong shape. **My Notes in This Episode...** now acts on whatever is playing, and selecting a note jumps to it.
- **Copy Note** shares one bookmark as text somebody else can act on: the episode, the podcast, the timestamp, your note, and the audio link together. The note's own words pasted alone are a fragment with no way back to the moment they mark. A note whose podcast you have since unsubscribed from still copies -- the parts that are gone are simply left out.
- **Fixed: Player Information said "0 notes" for every episode.** A mistake in how the notes were counted meant an episode with fifty notes read as having none. A confident wrong number is worse than an absent one.

### Sound and volume

- **Slider Keys: which way the arrows move a slider, for every Quill app**
  (2026-09-28, 2026-10-26). Bass, mid, treble and Auto-Adapt in Sound
  Enhancements answered Up with less, because a Windows slider on its own
  treats Up as "towards the start", the left end, and a Quill Radio listener
  reported the volume slider as backwards. The fix is family-wide: Up and Page
  Up raise every slider in every QuillVille app and Down and Page Down lower it.
  Home and End now go with Up and Down too, where
  until then they kept the Windows meaning: Home is the top of a volume slider,
  100 percent, and End the bottom, 0. And Preferences > When Cast opens has a
  **Slider Keys...** button: **Up is more** (the default) or **As Windows
  sliders**, where Down, Page Down and End raise a slider and Up, Page Up and
  Home lower it. Right is more and Left is less in both. It is one choice for
  the whole family, so
  changing it in Quill Radio changes it in Cast at the next key press.
  Ctrl+Up and Ctrl+Down, the volume keys
  that work from anywhere, are not changed. Each key press also tells the
  screen reader the new value, so it is never read from before the key.
- **Where QUILL Cast's own sounds play, and Alt+Shift+M to turn them off.** **Preferences > App Sounds Play On...** offers System default, None (no sounds), or any sound card or headset by name, and **Same as its audio**, where it starts: the sounds go wherever the episode plays, and follow it when you move it. After a change one sound plays on the new card, so you hear where it went. If that card is unplugged the sounds play on the system default until it is back, and QUILL Cast says so once. **Alt+Shift+M** turns QUILL Cast's sounds off and back on where they were, and **Playback > Sound > App Sounds** shows a check mark while they are on. Each QUILL app keeps its own choice; "Share these choices with my other Quill apps" keeps them in step. Your screen reader is never moved. Asked for on QUILLVille by Rick Lewis.

#### Volume Boost per podcast, the right transcript, and F1 in settings

**Volume Boost is per podcast now, and it is remembered.** One badly-mastered
show among forty is exactly what a single global control cannot fix -- turn it
up for that one and everything else is too loud. Choose Off, Low, Medium or
High with a podcast selected in the Podcast Manager, or in that podcast's own
settings, and it applies whenever that show plays.

Two things about the old control were quietly wrong. It was **session-only**,
so the show you fixed last week was quiet again today. And its ceiling was 100%
of the system volume, so a podcast already playing at full volume could not be
boosted **at all** -- precisely the case a boost exists for. The ceiling is now
150%, which is what Quill Radio's boost has always allowed and about where a
spoken-word recording stops getting louder and starts distorting.

Four levels rather than a number, deliberately: "louder" is a judgement, and
choosing between Low and Medium is a question you can hold, where choosing
between 118% and 126% is being asked to do the app's job.

**A feed offering several transcripts now gets read properly.** Some podcasts
publish the same episode's transcript as JSON, WebVTT, SRT *and* HTML. QUILL
Cast took whichever the publisher happened to list first -- and only the
structured formats carry cue times, so a show that listed HTML first silently
lost the timed transcript reader, chapter detection from transcripts, and
timestamps in exported Markdown, on every episode. Cast now picks by what a
format can do rather than by feed order, and still falls back to HTML when that
is genuinely all there is.

**Every settings control answers F1.** Podcast Settings and per-podcast
settings named themselves properly but had nothing to say when asked -- 42
controls now answer with the same sentence they announce.

### Your library

- **Folder > Rearrange Library and Inbox... (Ctrl+Shift+R).** Folders first,
  folders only, podcasts only, or all together by name; five ways to sort
  podcasts and folders each; folders open or closed; what the counts say; and
  whether empty folders are listed. Each choice takes effect as you make it.
  The Inbox can list your folders first, or only your folders. The same
  choices are in a new Preferences section, **The library**.
- **Copy a podcast to another folder without following it twice.** Folder
  copies share one subscription, episode list, listening history and downloads.
  Move changes the selected placement. OPML export and import preserve multiple
  placements of the same feed. Unfollowing removes every placement; destructive
  folder removal warns that copies outside that folder disappear too.
- **Podcast and folder shortcuts are consistent.** F5 checks the selected
  podcast; Ctrl+F5 checks all podcasts. Ctrl+Shift+V moves a podcast,
  Ctrl+Shift+Y copies it, and Ctrl+Shift+E creates a folder. Favorites moves to
  Alt+Shift+V and Playlists to Alt+Shift+Y; Notifications remains
  Ctrl+Shift+N. Ask About an Image moves to Ctrl+Alt+F5 so it
  does not conflict with Refresh All. Mark All as Played moves to
  Alt+Shift+E, keeping Ctrl+Shift+E exclusively for New Folder. The New
  Folder menu uses the same selected-parent action and configurable binding
  as the command palette.
- **Carry My Place Between Machines: Also share the podcasts I follow, and
  their folders.** Off until you turn it on. A podcast followed on one device
  is followed on the others, in the same folder; unfollowing elsewhere
  removes only the follow, never your downloads or history. Private feeds are
  never shared, and every podcast added or removed is named.
- **Tools > Carry My Place Between Machines...** has a menu row of its
  own, and **Bookmark This Moment** (Ctrl+Alt+A, Episode menu) and **Skip
  Silence** (Ctrl+Shift+9, Playback menu) gained menu rows so their keys work.
- **Tools > Watched Folders... (Ctrl+Alt+W).** Point Cast at a folder and
  what lands there turns up in Personal Audio, announced once, with your
  original left where it was.
- **Settings for This Podcast...** collects everything that only makes sense one show at a time -- auto-download, auto-queue, announcements, queue expiry, speed, Inbox caps, download age limit -- with **Follow the Shared Defaults** to drop every override at once. Leaving a field on the shared default stores no override, so changing the global later still reaches that show.
- **Group the Play Queue by podcast**, with move-group-to-top/up/down/bottom. Forty items from four shows is a list nobody can hold in their head; four groups is.
- **Export My Data...** writes your subscriptions, folders, queue, playlists, episode notes, listening statistics, and recently-played list to one readable JSON file. OPML covers subscriptions and nothing else.
- **Delete All Podcast Data...** starts you over, confirmed twice, with downloaded files as a separate question -- "start over" and "reclaim the disk" are not the same wish.

#### A podcast can answer for itself

Almost every complaint a podcast listener has is about **one podcast behaving
differently from the rest**. "Keep the newest three ready" is right for a daily
news show and wrong for a weekly three-hour interview. "Check hourly" is right
for the news show and wasteful for a dormant archive. A single shared value for
either is a value nobody wants.

- **Settings now inherit through folders.** Shared defaults, then any folder the
  podcast is in (outermost first), then the podcast. Nearest wins, and each
  level stores only the settings it has an opinion about. Set "check hourly" on
  your News folder and everything in it and beneath it checks hourly, including
  podcasts you file there next year; move one out and it stops.

  This fixes something that had been quietly wrong. A per-podcast override used
  to be a **complete copy** of the settings record, so Cast could not tell "I
  have no opinion" from "I want exactly this" -- and once those are the same
  thing, changing a shared default stops reaching the podcasts most likely to
  need it. Your existing settings are converted on first launch by comparing
  each copy against your shared defaults and keeping only what genuinely
  differs.

- **Settings for This Podcast now covers about seventy settings**, one category
  at a time -- Arrival, Playback, Storage, Announcements, Curation -- because
  seventy controls in one scroll is not a window anybody can work through by
  ear. Every control shows the value actually in force, inherited or not, and
  **F1 says where it came from**: *"Every 60 minutes, from the folder News."*
  Saving writes only what you changed, and where a podcast has an answer of its
  own a **Follow** button beside the control drops it.

- **What Have I Changed?** lists only the settings a podcast answers for itself,
  out of all of them -- the question a window full of controls cannot answer.

- **Tidy episode titles.** Patterns removed when a title is shown and spoken:
  the `Ep. 412 -` that starts every row. Read by eye that is noise you skip;
  read by ear it is the first thing said two hundred times, and it destroys
  first-letter navigation. The feed's own titles are never changed, a preview
  shows which of the 50 newest would differ, and a rule can never empty a title.

- **Say this podcast's name as** -- one spelling used only when the name is
  *spoken*, for a title your speech engine mangles.

- **Urgent, normal or quiet** new-episode announcements, replacing a switch over
  a three-answer question -- plus a per-podcast quiet-hours exemption for a live
  feed, and a sound of its own when it publishes.

- **What each row says is yours now.** A named order -- title, podcast or date
  first -- and independent switches for the podcast's name, the date, the length
  or the time remaining, the download state, the numbering, whether the episode
  has chapters or a transcript, and the description at off, brief or full. Per
  podcast as well as globally, because a daily show with the date in every title
  should not have the date read again. The podcast's name is never repeated
  inside its own episode list.

- **Per-podcast check cadence**, so a daily briefing checks hourly while a
  weekly show checks daily and an archive never.

- **Sort by season and episode number.** Serial fiction is meant to be heard in
  order and its published dates are the least reliable thing about it. Where a
  publisher numbered their episodes, that numbering is now read from the feed,
  sorted on, and spoken. An episode the feed did not number is not episode zero:
  it sorts to the end and says nothing.

- **Keep downloads**, so protecting the one podcast you
  archive no longer means switching the automatic sweeps off for everything.

- **Show at most N episodes** -- a view over a four-thousand-episode archive
  feed, never a trim: nothing is deleted and raising it brings it all back.

- **Labels**, as many per podcast as you like, usable as a Smart Playlist rule.
  A folder is one home; a label is not a home at all, so labelling never moves
  anything.

- **Tell me if this podcast goes quiet**, and after a run of failed checks --
  both saying plainly that Cast has not unsubscribed you and has not given up.

- Also: backfill on subscribe (separate from the forward-looking download
  count), off-peak download windows, Auto-Queue from the oldest unplayed
  episode so a series can be started at the beginning, transcript policy,
  chapter-title skip rules, preferred audio variant, a per-podcast disk budget,
  silence-trim strength, a default playlist, a sleep-timer default, redirect and
  re-publish policy, and an artwork override.

Nothing added here deletes anything, and everything fails open: a value Cast
cannot read means "carry on as before", never "do less".

#### QUILL Lineups

- **QUILL Lineups.** Named lists of anything Quill Radio and QUILL Cast can play: podcasts you follow and their episodes, plus radio stations, saved places, YouTube videos, playlists and channels, and Radio's Local Media files and recordings. Rules you write bring items in and say when they go (While it matches, Until finished, For a number of days, Until finished or a number of days, Always, and Max kept), and your own hands outrank them: Keep This Item, Remove from Lineup into Removed Items, Recently Left with reasons, Bring Back, Why Is This Here and Undo. Lineups are shared, so the same ones appear in both apps and both can edit them at once. Open it with Go > Lineups... (Ctrl+U, the same key as in Quill Radio), Go To or the Command Palette; Add to Lineup... is on every episode and podcast menu and is a Quick Action. Playing an episode puts it and the Lineup's later episodes at the front of the Play Queue and plays it, so the queue carries on by itself; stations, YouTube and Local Media are sent to Quill Radio. Start Here (Ctrl+Alt+H) opens a Lineup when Cast starts. A Customize Features area, QUILL Lineups, under Playing; Lineups are in Cast's backup. User guide Chapter 9 and a new tutorial, **Build a lineup that fills itself**.
- **Save Lineup and Apply Lineup on the Play Queue are QUILL Lineups now.** Save Lineup... saves the queue's order as a Lineup of hand-added episodes (saving over a name replaces it, keeping any rules), and says "Saved lineup Tuesday: 5 episodes, in this order." Apply Lineup... offers every Lineup with episodes and puts them at the front of the queue by the same rule as before, counting what it applied and skipped. Lineups saved the old way, as playlists, are copied into Lineups once at launch; the playlists stay where they were. One meaning of "lineup" across the family.

#### Episode Filters

Some podcasts publish more than one thing. A show you follow also runs a daily
two-minute segment, or trailers, or a members-only strand mixed into the public
feed -- and every one of those arrived, was dismissed by hand, and counted
against an Inbox limit you set for a different reason.

- **Per-podcast rules** (a podcast's right-click menu, or the button in Settings
  for This Podcast) that decide which of its episodes you actually want. Each
  rule has your own name for it, its own on and off, a title pattern
  (wildcards, where `*` is any text and `?` is one character -- every other
  punctuation mark means itself, so `Q+A*` finds the segment actually called
  "Q+A" -- or a full regular expression), and an optional minimum length. Both
  tests in one rule must match; several rules need match only one. An episode
  whose feed does not publish a length never matches a length rule.

- **Two modes.** *Keep everything except episodes a rule matches* is the
  everyday one; *keep only episodes a rule matches* is how you follow one strand
  of a feed that carries several.

- **Eight places to mean it.** The Inbox, Auto-Queue, auto-download, the
  new-episode announcement, the podcast's own episode list, New Episodes and
  Continue Listening, smart playlists, and Search Everywhere -- checked
  independently, so "keep it out of my Inbox but still tell me about it" and
  "just do not spend my bandwidth on it" are both things you can have. A new
  filter starts with the four routing places on and the four hiding ones off.

- **Nothing is deleted.** A filtered episode keeps its place in the podcast's
  episode list, its played mark, its position, its downloaded file, its notes
  and its bookmarks.

- **Preview** tries the rules against the 50 newest episodes you already have
  and says what each would be -- decision first, then title and length. It
  changes nothing, and it runs even while the filter is switched off, which is
  how you check a keep-only rule before it is in force.

- **Cast checks a filter before saving it.** It refuses a filter that is on with no rule on, one
  whose regular expression cannot be read (it quotes the reason), one with
  nowhere to apply, or a minimum-length rule against a feed that publishes no
  lengths. Partial length coverage asks, with the exact count.

- **Two ways back, always.** **Filtered out** is a new entry in the episode
  list's own filter and shows exactly what the rules are catching; and any
  episode's menu offers **Always Keep This Episode**, which exempts that one
  episode everywhere at once.

- **Needs review.** A keep-only filter that rejects every single new episode of
  one refresh says so and remembers it, so a background check that ran while you
  were away still has something waiting when you get back.

- **Episode Filters ask far more, and write a rule for you.** A rule can hold
  any number of tests -- the title, the show notes or the people on an
  episode (contains, starts or ends with, is, a wildcard, a regular
  expression, or their negations); the publisher's episode type; length
  (finally a maximum), age in days, season and episode number -- and can say
  that any one test is enough. Try It on Recent Episodes says what a rule
  catches before it is saved, and Filter Episodes Like This... on any
  episode's menu drafts the rule from that episode: its trailer or bonus
  type, a series name it shares, or an unusual length, each checked against
  the 50 newest. Missing facts never match a number test, an unreadable test
  makes its rule match nothing, and a filter that uses none of this is still
  stored exactly as older versions read it.

#### Getting episodes without asking

- **QUILL Cast can now fetch episodes for you.** Until now it knew what to throw away and nothing about what to fetch: an episode landed on your disk because you asked for it, or -- with Always Sync -- because *everything* did. There was no "keep the newest three ready". Podcast Settings now has **Automatically download**, with None, the newest 1, 3, 5, 10, or every episode, and any podcast can set its own from **Settings for This Podcast...**. New episodes arrive downloaded, on subscribe and on every refresh. Two more switches: anything you add to the Play Queue downloads too (on -- something you queued is something you meant to play), and anything routed to the Inbox does not (off -- the Inbox is where episodes wait to be sorted, not a commitment).
- **Auto-Queue a podcast.** Turn on **Auto-Queue New Episodes** for a show and its new episodes go straight into the Play Queue on refresh, skipping the Inbox entirely. For the two or three shows you always listen to, that is the whole workflow.
- **Have one podcast announce itself.** **Announce New Episodes**, per show, names the new episodes out loud and in braille when the background check finds them, and shows a tray notification. Deliberately per podcast, and off until asked: being told about every feed is being told about nothing.

#### The Inbox, the Play Queue and your disk

- **Queue Expiration.** A queued episode you never got to is worse than clutter -- the queue decides what plays next, so a stale item does not merely sit there, it takes a turn. Any podcast can now set **Expire from the queue** (1 day up to a month; never, by default). Daily news show? Two days. Weekly long-form? Two weeks. Or leave it off entirely. There is deliberately no global setting: the right number differs per show, and one number for everything is a number nobody wants.
- **Recently Expired**, a new pinned view in the Podcast Manager beside New Episodes and the Inbox, holds what expired for seven days. **Restore** puts an episode back at the end of the queue with a fresh clock; **Restore All** takes the lot. Nothing is deleted when an episode expires -- it keeps its downloaded file, its position, and its place in its show. Only the seven-day sweep removes a downloaded copy, and only for something you chose not to restore. Every expiry is announced; a queue that quietly shortened itself is exactly the kind of silent change QUILL Cast does not do.
- **Upgrading is safe.** A queue saved before this release has no timestamps to age against. QUILL Cast reads an unstamped episode as "added just now", not "added long ago", so the first launch after updating cannot empty your queue.
- **Inbox caps, per podcast.** Keep at most N episodes, and drop episodes older than 6 hours up to 2 weeks. **Trimming never deletes anything**: a trimmed episode leaves the Inbox and stays unplayed in its show's own list. And three kinds of episode are never trimmed at all -- anything you have started, anything in the Play Queue, and anything you filed into an Inbox folder by hand. That distinction is the difference between a helpful cap and losing your place.
- **Downloads** (Go > Downloads, Ctrl+D) is a place listing every downloaded episode. Delete there removes the downloaded copy, and the episode still streams.
- **Two automatic storage rules**, both off by default: delete downloads older than N days, and a total storage cap in MB. When the cap is exceeded, already-played downloads go oldest first. **A queued or part-played episode is never removed** -- disk pressure is not a reason to throw away the thing you are halfway through. **Free Up Space** applies both on demand and reports the bytes reclaimed.
- **Run Housekeeping Now** does the whole pass -- expire, sweep, trim, enforce -- and tells you everything it did in one sentence. It also runs automatically after each refresh.
- **Delete in the Inbox can free the space too.** With **Delete its
  downloaded file** on (Preferences, Data), deleting an episode from the
  Inbox deletes its download as well. Never for an episode you chose to keep.
- **The Play Queue says why Cast queued an episode**: "queued by Auto-Queue",
  by a lineup, by a listening run or by a watched folder.
- **A re-published episode comes back to your Inbox.** Publishers do re-issue episodes -- a corrected file, a re-cut, one pulled and put back -- and QUILL Cast used to refresh the details in place and leave it where it was. If the Inbox had already trimmed it, the corrected version sat in the show's own list where you were never going to look. It now returns, announced in words that do not call it new: "Episode 42 was re-published by The Daily, so it is back in your Inbox." Three kinds of episode are left alone, and they are the same three the Inbox caps already exempt -- one you **played**, one you **started**, and one you **queued** -- plus anything you filed into an Inbox folder yourself. A refresh should not argue with decisions you have already made.

#### Getting an episode out

- **Save Episode Audio As...** keeps your own copy of the audio wherever you choose. This is the useful half of "sharing" on a desktop: what you actually want is a file you can put somewhere. It **copies** rather than moves -- QUILL Cast keeps managing its own downloaded copy, so retention, the storage cap, resume and Remove Downloaded Copy all still apply to it, and your saved copy sits outside all of that. An episode you have not downloaded offers to fetch it first rather than freezing behind a progress bar you cannot escape. The suggested filename is "Show - Episode", with anything Windows rejects replaced and the length bounded, so the Save dialog never opens pre-filled with a name the system will refuse.
- **Copy Podcast Link**, beside the existing Copy Episode Link. The feed address rather than the homepage, because a feed address is the thing another podcast app can actually be given. A local podcast says it has no link instead of silently copying nothing.
- **Show in File Explorer** opens the folder holding a downloaded episode with the file selected. (It genuinely selects it now -- see Fixed below.)
- All three are **Quick Actions** entries, not hard-coded menu items, so they can be reordered, made the Enter default, or reached on Ctrl+1 through Ctrl+9 like everything else.
- **Fixed: Show in File Explorer opened the wrong folder.** It opened Documents instead, and because a window appeared, nothing told a screen reader user it had gone wrong. It now opens the right folder with the file selected, in QUILL and Quill Radio too.
- **Refresh Episode Audio...** on an episode's menu, and in the Command
  Palette. Cast reads the podcast's feed again, says whether the audio has
  moved, asks once, and downloads a fresh copy. Your place, played mark and
  notes are kept. For a podcast that moved its files, or a download that came
  out cut short or silent.

**Save Episode Audio As waits for the download now.** It used to ask "download
it now? then run this command again", which is honest about not blocking the
window on a download of unknown length and makes you the scheduler: press the
key, listen for a completion you have to be watching for, remember what you
were doing, press the key again. It now says **"Preparing audio file for
export"** and opens the save dialog when the bytes land. One keystroke, one
wait, one outcome.

A wait has four endings, and it says which one it got: the file arrives, the
download fails and names the reason, you cancel it from the Downloads window,
or it takes long enough that continuing to wait silently would be
indistinguishable from a hang -- in which case it says the download is carrying
on without it, because that is true. And the copy is still a copy: QUILL Cast
goes on managing its own downloaded file, and yours is outside all of that.

**Copy File Path**, on every downloaded episode. The half of handing a file off
that needs no file manager -- an upload box, a terminal, a message to somebody.
It reads back the file name and the folder rather than the whole path, because
a path spoken aloud is a line of separators.

**Lineups: the Play Queue order, saved.** *Save Lineup...* keeps the order you
have arranged under a name; *Apply Lineup...* puts it back. Applying **moves,
it never replaces**: the lineup's available unplayed episodes go to the front
in the lineup's order, everything else stays behind them in the order it
already had, and anything played or gone is skipped -- and counted, because
"applied 3, skipped 2" is the difference between a lineup that worked and one
that quietly half-worked. Episodes keep the age they had, so Queue Expiration
still measures how long they have really been waiting.

A lineup is a saved playlist, deliberately: it renames, deletes, appears in the
tree and travels in an export because it *is* one of those, not a second thing
that looks like one.

**The Play Queue takes more than one selection.** Every other episode list in
Cast already did. Shift and arrow extend, Ctrl and Space adds one, and Remove
takes everything selected and says how many it took.

**Tell me when downloads finish.** Off by default, in Podcast Settings. One
desktop notification when the download queue goes *quiet* -- not one per
episode, because forty toasts is a fault with a friendly icon. Nothing leaves
this computer. And it goes through quiet hours as a download, which is the
whole reason that category exists: an overnight batch of forty episodes was
otherwise the first thing in the family that could wake somebody at 3 a.m.

#### Knowing what you listened to

- **Listening Statistics** (Tools menu). Time listened this week, month, year, or all time; how much extra content faster playback bought you; how many episodes you finished; and a breakdown by podcast, most-listened first. It is a read-only text field you arrow through line by line and can copy, the same shape as Player Information -- not a chart with a caption. Durations are read as language ("3 hours, 47 minutes"), never as a clock face, because a screen reader reads `3:47:00` as a time of day. **Export CSV...** saves every session; **Clear Statistics...** deletes the log and nothing else. Ninety days are kept by default.
- **One number is missing on purpose.** Time saved by Smart Speed is not reported, because the silence-trimming path cannot say how much silence it actually dropped. An invented figure would flatter the feature and mislead you, so the line is simply absent rather than showing a confident zero.
- **Continue Listening says where a place came from**: "last played on
  Kitchen laptop", or "last played on Earshot".

### Feeds, importing and Feed Check

- **A podcast host having a bad minute no longer looks like a dead feed.** Refreshing a feed, searching the directory, and the OPML reachability sweep retry twice on a passing failure -- a server error, a dropped connection, a timeout -- a second and then two seconds later. "Not found", an address that does not resolve, and a sign-in failure still fail immediately, because asking again cannot change those answers. It matters most in the reachability sweep, whose verdict is what the import report offers to prune from your OPML file: one busy moment must never be the reason a live subscription gets deleted.
- Podcast Index messages name the window that takes a key, the Podcast Index
  Credentials window, and a key the service rejects is reported as not
  accepted rather than as a connection failure.

#### Importing a real subscription list

A real library of 1,307 podcasts, exported from Downcast, was imported into a
test copy of Cast, and every problem it found is fixed here.

- **CBC podcasts play again.** Cast now introduces itself to podcast hosts
  as QUILL Cast, a podcast app, with its version, and every Quill app
  introduces itself by its own name. CBC stalls anything that introduces
  itself the way a web crawler does, which is how Cast used to, so all 18
  CBC podcasts in the test timed out on every check. Now they answer in
  half a second.
- **A show's first read is a starting point.** An imported show has no
  episodes, so its first check used to report the whole back catalogue as new
  (360,316 episodes in the test), feeding Episode Filters, routing and the
  new-episode notice. It now applies only the show's own "also fetch" setting.
  **"Last new episode" is the newest episode's own date**, not the time of the
  check, so gone-quiet works for imported shows and an older library heals on
  its next check. Quill
  Radio's podcast check follows the same rule.
- **A web page or an empty feed is no longer "OK".** A web page where the feed
  was is a failure; a feed with no episodes has its own Feed Check status,
  "Empty", ranked under failing feeds. The import check looks at what it reads
  too.
- **Only a permanent move changes an address.** Cast updates a podcast's
  address only when the server says every step of the move is permanent, and
  only while Follow permanent feed redirects is on. Libsyn's and FeedBurner's
  temporary forwarding no longer rewrites the podcasts you follow.
- **The import report tells the truth.** "Corrected feed URLs (found working
  replacements via iTunes)" is gone: no lookup ever ran. The report now lists
  feeds that moved for good, says whether each was updated, and reads "now at"
  rather than an arrow.
- **Every failure is a plain sentence**:
  removed, no longer exists, refusing connections, broken certificate, web
  page, empty, locked behind a subscription, refusing podcast apps, too slow.
  A sign-in problem is reported only when the podcast has saved credentials
  or the server asked for them. The technical text goes to the log.
- **Feed Check says why, and can find a show's new feed.** Find New Address
  looks for where the show went, verifies each candidate, and Update to New
  Address keeps the show's history. Episodes it shares with the old feed are
  matched, so they are not listed twice.
- **Checking is light on your connection.** Cast asks each host whether a
  feed has changed since the last check, and an unchanged feed costs almost
  nothing to check.
- **Feed checks run on their own**, so Refresh All Now never holds up
  downloads or anything else you are doing.
- **Import planning**: different feeds sharing a name inside one file are
  flagged; an address with no real host ("http://feed/") is not imported;
  description, language and category reach the new subscription; empty
  folders are imported, in file order; a podcast filed in two folders is
  followed once and the report says where the other copy was.
- **Feeds over 20 MB**: the cap is now 48 MB, and a feed still cut off is
  noted in Player Information. A plain-http address is tried over https first.
- Spoken counts say "1 entry" and "2 entries", never "entr(ies)". A refresh
  undoes a double-escaped title such as "We&apos;re Alive".
- **Import OPML rebuilt for lists in the thousands.** Tested against a 1,307-feed export. Reading and adding happen in the background, so the window never freezes. Duplicates are matched by address, so the `http://` and `https://` forms of one feed are correctly one feed -- and a file listing the same show twice imports it once. Two shows that merely share a *title* are both imported and flagged for review, because two shows genuinely can be called "The Daily".
- **QUILL Cast can now tell you which of your feeds are dead.** Check "Check that each feed is still reachable" and it checks them concurrently after importing, with live progress you can hear (announced every ten per cent) and a **Stop Checking** button that keeps everything already imported. A feed asking for a sign-in counts as alive, so a private feed is never reported dead.
- **And then prune the file.** The import report has **Save Pruned OPML...**, which writes your original file back without the feeds that no longer answer -- folders, attributes, and all. Knowing that three hundred feeds are dead is only useful if you can do something about it.

#### Checking feeds

**A verb for the question the per-show Refresh could not answer.** Refresh Feed
on a show has always answered "anything new in *this* one?". **Check All Feeds
Now**, on the folder and library rows of the Podcast Manager's tree, answers the
other one. It says how many feeds it is checking before it starts, because that
result arrives show by show over the next few seconds and a bare "checking"
never tells you when it is finished.

It checks paused shows too. A pause means "leave this show alone" -- no
automatic feed check, no automatic download, for a finished show or a seasonal
one between seasons -- and it must never come to mean "you cannot reach this
show". That it costs nothing you cannot undo with one keystroke on the row in
front of you is the whole reason a pause is safe to offer.

And it runs whether or not the background check is switched on. That switch
answers a different question -- whether to check *without being asked* -- and
it is off by default, so reading one as the other would have shipped a menu item
that did nothing at all for most people.

**Cast and Quill Radio stop asking the same publisher twice.** Both apps read
one podcast library, and each keeps its own cadence on purpose: a single shared
switch would mean enabling the check here enabled it in Radio too, with no way
to say "let Radio do it". The cost of that is two timers over one set of feeds,
so they now share the record of *when* a check happened. Whichever app checks
first writes it down, and the other, arriving inside the same interval, finds
the work already done and stays quiet. Nobody configures this.

**One list of intervals, meaning the same thing in both apps.** Cast used to
clamp its interval to its own range and offer its own choices, so "every 12
hours" was a choice in one app and not the other, and a value one app accepted
the other quietly rewrote. Both now ask one shared policy, including for what
zero means: **manually only**, an answer rather than the absence of one.

- **Refresh All Now tidies up once, at the end**, instead of after every
  podcast, so a big refresh finishes sooner and the library does not keep
  redrawing while it runs.
- **Refresh All and OPML import stay responsive.** Refresh All has a progress
  window you can leave open beside the library. Closing it does not stop the
  run. Stop ends it straight away, and updates already finished are kept. An
  OPML file is read and planned in the background, and a big import adds
  podcasts a batch at a time so the window keeps answering. Stopping the
  optional reachability check keeps the podcasts already imported.
- **A late feed check never undoes what you did meanwhile.** Your place in
  an episode and the names you gave episodes are kept, and a podcast you
  unfollowed, or episodes you removed, while it ran do not come back. Refresh
  All no longer crowds out other background work.

#### Secure connections and readable text

- **Show notes read as words.** A feed that encodes its text twice (`&amp;#8217;`, common with WordPress podcast plugins) left `&#8217;` in show notes, titles and the feed preview, and a screen reader spelled it out. Notes published as escaped HTML (`&lt;p&gt;`) showed their tags. Both are read properly now, everywhere Cast shows publisher text.
- **Feeds over http and https, explained.** The user guide has a new section,
  "Feeds over http and https" under Feed Check: https is tried first, Player
  Information marks a feed that really is plain http, a password is never sent
  over plain http, and what to do when a certificate cannot be verified. Feed
  Check's list of reasons now quotes the certificate sentence Cast actually says.
- **One certificate check for everything.** Podcast searches, downloads and
  Check for Updates now check certificates the same way feeds do, so Feed
  Check, Check for Updates and every other app
  say it in the same words.
- **HTTPS uses the Windows certificate store.** Feed checks, downloads,
  chapters, transcripts, podcast directories and OPML reachability checks
  trust the same certificates Windows does, including ones your organization
  installs. A certificate that is really invalid still fails, and a
  diagnostic report includes the details without any feed password.

### Dictation and AI

- **Edit > Dictate Here (Ctrl+F11).** Put the cursor in a search box, such as Add Podcast's name box, press Ctrl+F11, and QUILL Transcribe dictates into it, starting in the tray if it is not running. Cast has no speech engine of its own; your words and dictation commands are QUILL Transcribe's. The key works in dialogs as well as the main window.
- **Dictate Here is in every copy.** QUILL Transcribe was released on 1 November 2026, so **Edit > Dictate Here** (Ctrl+F11) is always on Cast's Edit menu. For example, press Ctrl+N, then Ctrl+F11 in Podcast name, say "the daily", pause, and press Enter. If QUILL Transcribe is not installed, Ctrl+F11 says "Dictate Here needs QUILL Transcribe, which is not installed with this copy."; install it from its download page. User guide: "Dictating into a search box".
- **The user guide explains Dictate Here in full** (2026-10-17). "Dictating into a search box" now says what happens in each case when you press Ctrl+F11 (QUILL Transcribe running, not running, Quill Inkwell dictating, not installed, or not answering), that the speech engine is the one chosen in QUILL Transcribe (Model > Choose Model, Ctrl+M there), that your voice stays on your computer unless you chose OpenAI or a speech provider in QUILL Transcribe, and its limits: Ctrl+F11 starts dictation but does not stop it. The chapters section now says which engine listens for **As long as it takes**: the small Vosk English engine that comes with Cast, used for chapters only.
- **The AI menu**, the AI QUILL and QUILL Lite share, on the show
  notes of the episode you are on: Free AI Assistant (Ctrl+Alt+G), Ask About
  These Show Notes (Ctrl+Alt+Z), Ask About an Image (Ctrl+Alt+F5), Use My Own AI
  Key (Alt+F2) and Use My ChatGPT Subscription (Alt+F5), among others. Off
  until **AI help** is checked in Preferences. Your own key can be an OpenAI or
  a Google Gemini key, chosen in a Provider list; with a Gemini key or a
  ChatGPT plan, Ask About an Image works too.
- **Each app keeps its own ChatGPT sign-in.** Cast signs in as "QUILL Cast",
  signing out of another Quill app leaves Cast signed in, and the window says
  when another app on this computer is already signed in.
- **Tidy the Podcasts I Follow** (renamed from Tidy My Subscriptions) finds
  podcasts that stopped, ones you follow twice, and feeds that keep failing,
  without sending anything anywhere. It sits on the AI menu beside
  Cast's own AI verbs: Organise My Podcasts, What Is This Podcast About, Is
  This Episode for Me, Summarise This Episode, Build Me a Listening Run, Smart
  Playlist from a Sentence and Name These Chapters. Every suggestion is
  reviewed before anything changes.

### Help, notifications and undo

- **Help > News and Changes > What's New (Ctrl+Shift+F1)** opens this changelog in your browser,
  as a web page. Every standalone Quill app has the same row on the same
  key; the release notes stay on Help > News and Changes > Release Notes
  (Ctrl+Alt+R).
- **Help > Messages and Progress > Notifications... says how many are unread**, such as "Notifications (3 new)...", read again each time the Help menu opens. Shared with Quill Radio.
- **Notifications** as a place, a status-bar cell and a window, with Play Now
  and Add to Queue on a new-episode notice, and one sentence at launch about
  what came in overnight.
- **Activity (Help, Shift+F9) and Repeat Last Result (F9).** Everything Cast
  told you this session, newest first, with Retry, Open Folder and Copy
  Details. The same two keys in QUILL, QUILL Lite and Quill Radio.
- **A settings or library save that fails is said once**, with the reason, and
  Activity offers Retry and Open Folder; a later save that works is said too.
- **If Cast could not save your library while closing**, it says so once at
  the next launch, and Recent Problems offers Retry.
- **A window closed while it loads really closes**: its background work stops
  with it, and you no longer hear about it afterwards.
- **Progress you can hear, and results you can find again.** Refresh All Now
  and Download All say how far they have got every quarter of the way, and
  finish in one sentence kept in Activity with Retry and Open Folder. Follows
  and exports are kept there too. After Delete, the cursor lands on the next
  row.
- **Nothing silent.** Every status line is spoken, and every background
  failure is spoken or written to Recent Problems.
- **Edit > Undo History... (Ctrl+Shift+Z).** The last ten things you can take
  back, newest first, each with Undo This One. Ctrl+Z still takes back the
  newest, and the one before when pressed again. Quill Radio has the same
  list.
- **The user guide now matches the menus a new install shows.** Three things it taught were wrong, and are fixed. **New Folder** is **Ctrl+Shift+E** (Folder > New Folder...); the guide said Ctrl+Shift+F, which does nothing in Cast. The two **Spotify** rows, Connect to Spotify... (Ctrl+Alt+S) and Browse Spotify Podcasts... (Ctrl+Alt+V), are on the menus from the start (now Podcasts > Add From, in the Advanced profile); the guide said they stayed hidden until you redeemed an unlock code, and no code is needed. And every **Advanced row** the guide teaches, such as Back Up My Podcasts, Restore from a Backup, Export My Data, Clear All Podcast Data, Free Up Space, Run Housekeeping Now, Media Tools, Get FFmpeg and Redeem Unlock Code, now says it is one. The guide also says plainly what was always true: an Advanced row's key belongs to its menu row, so it works only while **View > Interface Profiles** (Ctrl+Alt+Shift+G) is set to Advanced. For example, in Simple mode Ctrl+Alt+Shift+B does nothing; press Ctrl+Shift+P for the Command Palette, type "back up" and press Enter instead, or choose Advanced in Interface Profiles and press it again. The guide now matches Cast's real menus, in both modes.
- **Every Advanced command is in the Command Palette, as the guide always said.** Simple menus leave the Advanced rows off, and the guide promised the Command Palette (Ctrl+Shift+P) still reaches each one. Seven could not be reached at all in Simple mode, and now can: **Back Up My Podcasts...**, **Restore from a Backup...**, **Choose Columns...**, **Podcast Index Credentials...**, **Media Tools**, **Get FFmpeg...** and **Product Requirements...**. For example, with Simple menus, press Ctrl+Shift+P, type `back up` and press Enter to start a backup. The palette lists these seven without a key, because an Advanced row's key works only while View > Interface Profiles is set to Advanced. Clear All Podcast Data from This Computer is in the palette under the name Delete All Podcast Data.
- **Fixed: QUILL Cast would not start at all.** On some computers the app closed before its window ever appeared, so there was nothing to report and nothing to work around. A request Cast made to Windows while building the library list was the cause; it was never needed, and it is gone.
- **Announcements now reach a braille display.** Everything QUILL Cast says through your screen reader is also written to your braille display, which the standalone apps never did before -- previously braille users only saw whatever the display happened to be tracking. A burst of different messages no longer flickers past faster than cell one can be read: the first message of a quiet moment is written instantly, and anything arriving in the next fraction of a second settles to the newest instead of each shoving the last aside. Errors are exempt and always write through at once, and can be held on the display instead of flashing by. Braille can send either the same wording as speech or a compact position-first form, and the "identical message repeated" window is adjustable. These are shared accessibility settings, so they are set once in QUILL and apply here.
- **Every destructive confirmation now defaults to No.** **Delete Folder**, **Delete Playlist**, **Remove All Episodes**, and **Delete Downloaded Files** all used to open with Yes as the default button, so pressing Enter reflexively destroyed the thing. Enter is now always the safe answer, and Yes is a deliberate choice, and it will stay that way.

#### Undo, Recent Problems, quiet hours, and a setup that travels

Nine things QUILL Cast owed a listener and was quietly not paying. Most are
shared with Quill Radio -- one store, one window, one wording -- so setting
them here sets them there.

- **Ctrl+Z takes back the last destructive thing you did.** Unsubscribe,
  Remove All Episodes, Mark All as Played, Remove All Downloads -- one step,
  and it says what came back ("Undid Unsubscribe. Brought back The Daily, with
  412 episodes and 3 downloaded files"). The alternative we deliberately did
  not take was a confirmation prompt on every verb: it costs a keystroke and a
  sentence on all nine hundred occasions you meant it, and it still cannot
  help the one time your cursor was on the wrong show. **Deleted files
  genuinely come back** -- an episode Cast removes on your behalf is moved
  aside rather than unlinked, and that includes the ones removed *for* you: if
  marking a show played fired your delete-after-play rule, the undo brings
  those files back too. It is one step, not a stack, and where something
  cannot come back (a private feed's stored password is deleted deliberately)
  the offer says so in the same breath.

- **Help > Support > Recent Problems.** Feeds that failed and
  downloads that died, each with its reason, its time, and a Retry.
  Announcements are transient by design, which is right until the sentence you
  needed went past while you were in another window or asleep; that was the
  single place this app was not screen-reader-first. A feed failing on each of
  six checks reads as one row with a fresh time, but a *different* reason gets
  its own row. Copy All is for a bug report: addresses and error messages,
  never passwords. Nothing leaves this computer.

- **Quiet hours (Tools, Ctrl+Alt+Shift+Z).** A window -- 22:00 to 07:00 by
  default, crossing midnight -- in which Cast stops speaking *on its own*:
  check ticks, "three new episodes of The Daily", a download landing. Feeds
  are still checked and new episodes still arrive, queue and download; only
  the sentences wait. **Anything you press a key for still answers**, which is
  the line the whole feature is built around and why each announcement had to
  opt in by name rather than everything being switched off at one point.
  Failures always speak. Shared with the rest of the family.

- **Move your setup to another machine (Tools, Ctrl+Alt+Shift+X / +N).** One
  file carrying your subscriptions, folders and playlists, your settings, your
  Quick Action order, the confirmations you asked not to see again, your
  bookmarks and any keys you rebound. OPML moved subscriptions and nothing
  else -- the part that was easy to standardise. An ordinary ZIP with a
  readable manifest over a **declared list** of files rather than a sweep of
  the data folder; **passwords are not in it** (said before it acts); and
  importing **replaces** rather than merges, which it also says first.

- **Your place follows you into Quill Radio, and back.** Until now half an
  episode heard in Radio reached Cast at Cast's next launch -- the moment you
  are least likely to be mid-episode -- and nothing went the other way at all.
  One shared place per episode now, written on **pause** as well as on stop,
  switch and shutdown. The **later** decision wins, not the furthest through
  the episode: somebody who skipped to the outro and went back to the middle
  has decided the middle is where they are. The cross-app jump is explained
  out loud.

- **Find an episode inside one show.** The episode list has a **Find** box
  beside its filter. There was a filter by state and there was Search
  Everywhere across the whole library, and nothing in between -- so *which
  episode of this show was the one about the harbour* had no answer except
  arrowing two hundred rows. It matches **titles and show notes**, because a
  podcast that numbers its episodes and describes them in the notes is exactly
  the one a title-only search cannot help with, and it **narrows what the
  filter and sort already chose** rather than replacing them. Typing narrows
  quietly; **Enter** says how many matched out of how many were searched, and
  a search with no matches says the filter above may be the reason rather than
  announcing a zero.

- **Skip Silence while you are listening (Ctrl+Shift+9).** Cast has had this
  as **Smart Speed**, a per-show setting in Podcast Settings, and no way to
  reach it while an episode was playing -- which is the only moment anybody
  forms an opinion about it. It applies to the playing show (or, with nothing
  playing, to every podcast), takes effect on the episode in progress, and
  keeps your place. Quill Radio gained the same key for the same thing.

- **Go to Position (Ctrl+Alt+J, Playback menu).** Cast could already jump to a
  typed time from a Winamp letter key -- which means it existed for whoever
  had those keys on and knew about them, and for nobody else. It is a menu
  item and a palette command now, over the same labelled Hours / Minutes /
  Seconds window Quill Radio opens, and `1:02:03`, `62:03` and `3723` finally
  mean the same moment in both apps.

- **F1 answers with Cast's own words, and a dimmed item says why.** Every Cast
  window had been opening its help with a generic sentence -- true, and
  useless -- while Quill Radio's said what the window was for. Now every Cast
  window has its own. And a dimmed menu item
  carries its reason ("Analyse Chapters: this episode is not downloaded yet,
  so there is nothing to analyse"), on the item, on the Quick Action number
  keys, and in the command palette. Adding a podcast you already follow now
  names it, *announces* it -- the refusal used to be a line of text a screen
  reader does not read when it changes -- and moves the Manager's cursor to
  the row you already have. Pause All Downloads says how many are waiting.

#### Every setting says what it does *not* do

A settings description that answers "what does this do?" and stops leaves the
harder question open, and the harder question is the one people get wrong:
whether a change applies to what you already have or only to what comes next;
whether "keep" means the episode or just the downloaded file; whether off means
never or only not-by-itself.

So every podcast, download and per-show setting was rewritten to the same rule
-- **what it does, then the misreading it prevents, in that order, in one added
sentence**. A few examples of what was missing:

- **Retention** never removes an episode from a show's list, unsubscribes you,
  or forgets where you had got to. What goes is the file.
- **Automatic downloads** go newest-first and never backwards -- collecting a
  show's back catalogue is what Always Sync is for.
- **Auto-trim silence** and **normalise volume** rewrite the downloaded file as
  it lands, so they apply to new downloads and never to what is already there.
- **The storage cap** would rather be exceeded than remove something you have
  queued or half-played.
- **The Inbox limit** trims the Inbox, not the library: episodes stay unplayed
  in their show's own list.

Every new setting follows the same rule.

### Preferences and keys

- **Preferences in eight sections**, with refresh schedules for every
  podcast or one at a time.
- **Find a setting reaches every section of Preferences**, not only the one
  that is open; choosing a match shows its section first. The same box is in
  Quill Radio's and QUILL Lite's Preferences.
- **Share these choices with my other Quill apps** (Preferences, The window;
  off). Announce dialog transitions and what a one-key action answers with
  stay the same in every Quill app that also shares, and Cast says when it
  picks up a shared choice. Nothing about keys, focus or the screen reader is
  shared.
- **Start QUILL Cast with Windows.** An opt-in setting under Preferences >
  When Cast opens starts the installed copy when you sign in to this Windows
  account. It applies to this computer and your Windows account only, is not
  offered in portable copies, and needs no administrator rights.
- **Saving Preferences is quicker.** Cast redraws the library only when a
  changed setting affects what it shows, such as Hide caught-up podcasts, and
  tells you if a change took effect but could not be saved.
- **Record Key in Show and Hide Key.** The key box has a **Record Key...**
  button (Alt+R): press the combination you want and it is written into the box
  for you. Typing it still works, and is the way for a key another program has
  already taken, which never reaches the window.
- **Cast's own show and hide key** is Ctrl+Alt+Shift+F12, so it no longer
  takes Ctrl+Alt+Shift+Q, QUILL's show and hide key, while Cast runs.
- **Podcasts > Backup and Transfer > Restore from a Backup (an Advanced row) moves from
  Ctrl+Alt+Shift+R to Ctrl+Alt+F12**, the key QUILL and QUILL Lite give Restore Settings. Ctrl+Alt+Shift+R is Quill Radio's system-wide show and hide key, so
  with Radio running, Restore never fired.
- Quill Cast's QuillVille row in the other apps is now Ctrl+Alt+Shift+F12,
  Cast's own show and hide key, so the launcher and the hotkey are one key.

#### Preferences that group what belongs together

Preferences had grown into one flat run of controls, which reads as a list of
unrelated facts -- especially arrowing through it with a screen reader, where
there is no visual proximity to infer grouping from. Related settings now sit
in named groups that are announced when you enter them, rather than in a run
you have to hold in your head.

Every control in them says what it does *and* what it does not, under the same
rule as every other setting.

### Updates, release channels and installing

- **Help > Release Channel...** (no key; Alt+H, L), and Change release channel... under
  When Cast opens in Preferences, open the window every Quill app shares. The
  choices only explain as you arrow, Beta and Dev ask first and need "I
  understand" checked, and a backup of your library and settings (not your
  episodes) is saved before anything moves.
- **Check for Updates knows which version you installed**, so it offers the
  right update for your release channel, and always the newest one.
- **Coming back to Stable can now go straight back** when Stable can read
  everything Cast has saved. When it can't, the window says so and offers to
  wait for Stable or to put back the copy saved when you joined Beta (a copy of
  how things are now is saved first).
- **Beta and Dev download updates in the background** and never install
  without asking; they wait on a metered connection, during Quiet Hours and
  while Quill Radio records.
- **Beta and Dev get their own copy of the shared engine** (about 335 MB, gone
  when the last app returns to Stable), so moving one app never touches the
  others.
- **Upgrade and recovery.** The updater attempts to restore the earlier
  version if the new one fails to start. Check Update History and verify
  your library after restarting. For a portable copy, keep your backup and
  any recovery folders until you have checked your data.
- **Runs on Python 3.14, and older runtimes are cleaned up.** The shared QuillVille
  runtime this release installs is Python 3.14. The installer then removes older
  runtimes (Python 3.13) that no installed QuillVille app uses any more; one that
  an app or a shortcut still points to is left alone. Portable copies carry their
  own Python and change nothing outside their folder.
- **The installers are current-user only.** The Cast installers no longer
  offer an all-users installation that requires administrator approval. Cast
  and its shared runtime install for the current Windows account.
- **FFmpeg's licence comes with it.** The QUILL Cast installer that carries its own copy of FFmpeg, and the folder it installs from, now have FFmpeg's licence (the GNU General Public License, version 3) and the note on where to get FFmpeg's source, in `tools\ffmpeg` beside the program. They were missing before.
- **A portable copy in a folder with a space in its name now starts.**
  Before, it did not start at all, and a file opened from such a folder
  arrived in two pieces.

### Speed and reliability

- **A big library no longer stalls the app.** With more than a thousand
  podcasts, saving the library used to hold up the window every time you
  paused, stopped or changed episode. Saves now happen in the background, an
  older save can never overwrite a newer one, and closing Cast always writes
  everything out first.
- **A podcast's episodes are listed when you open it**, rather than every
  podcast's list being built up front, which was close to 200,000 rows in a
  large library.
- **Long lists say what they are not showing.** New Episodes and the Inbox
  list the newest thousand episodes, and the status line says so and what to
  do to see more, instead of trying to list two hundred thousand.
- **Arrowing stays quick.** Moving through a list updates the buttons once you
  settle rather than on every press, and Windows keeps answering while Cast
  closes and finishes saving.
- **The library cursor stays put while feeds change.** New episodes and
  changed titles no longer move your place, and an arrow key you press while
  the list redraws wins. After you move a podcast, the cursor lands on the next
  one, or the previous one or its folder when there is no next.
- **Moving a podcast between folders no longer redraws the whole library.**
- **Unfollow and its Undo no longer wait for files.** Unfollowing removes the
  podcast at once and moves its files in the background. Undo puts the podcast
  back in your queue, playlists, Inbox and folders without disturbing anything
  else you changed, and tells you how it went once its files are back.
- **System-wide keys stay reliable.** A show-and-hide key can no longer stop
  working because another part of Cast reused its slot.
- **Big places open quickly.** With 1,300 podcasts and 195,000 episodes,
  Downloads now opens in about four to five seconds instead of 24, and the
  window keeps answering your keys while it fills. If you move somewhere else
  while a place is still opening, Cast does not pull you back. Checking disk
  space no longer holds up the window either.

### Also

- **Quillins in QUILL Cast.** A **Quillins** menu runs QUILL's small, sandboxed, permission-gated add-ons inside QUILL Cast. A Quillin declares which apps it targets, so only add-ons written for QUILL Cast appear. A sample Quillin that comes with Cast signs in to a private, subscriber-only feed. Off in Safe Mode; third-party Quillins stay disabled in this release.
- **Spotify podcasts (experimental).** Play Spotify-hosted podcasts from Podcasts > Add From. It needs a Spotify Premium account and your own Spotify Client ID, and it is off in Safe Mode. Spotify audio is copy-protected, so an episode plays but cannot be downloaded. See the User Guide.

## 1.0.7

- **Install and restart now** closes Cast and starts the update. Save a backup before updating and check the installed version afterward.

## 1.0.6

- **Private feeds (username and password)**: subscribe to Patreon supporter feeds, premium shows, and other HTTP Basic-auth-protected feeds. Add by Feed URL detects a protected feed and opens a **Feed Credentials** prompt; a new **Feed Credentials...** item on every show's context menu (main library tree and Podcast Manager alike) changes or clears them later. Credentials cover everything for that show -- refresh, downloads, streaming, transcripts, chapters -- but are only ever sent to the feed's own host, never to third-party content hosts. Passwords are stored in Windows Credential Manager (installed) or DPAPI-encrypted inside the portable `data` folder (portable), never in `podcasts.json` or logs; Export OPML never includes them. A failed sign-in during background refresh announces a clear "update credentials" message instead of a generic network error.
- **Podcast search returns you to the results list after subscribing (#1181 follow-up).** In **Add Podcast...**, subscribing to a search result left focus stranded on the Subscribe button, so adding a second show meant hunting back to the list. Focus now returns to the results list and re-selects the row you just subscribed from, ready to arrow on. Applies whether the subscribe succeeded, was already in your library, or failed. The Add-by-Feed-URL path is unchanged -- focus stays by the URL box.
- **Expand a show in the library tree to see its episodes in place (#1192).** Episodes now hang under each show on the main page. Shows start collapsed so the tree is not a wall of episodes; expand one to reveal them, and Enter on an episode plays that episode. Enter on a show still plays its next unplayed episode.
- **Playback keyboard shortcuts (#1189).** Episode menu: **Stop** (Ctrl+.), **Skip Back** / **Skip Forward** (Ctrl+Left / Ctrl+Right), and new **Volume Up** / **Volume Down** (Ctrl+Up / Ctrl+Down, matching Quill Radio). Play/Pause keeps Ctrl+P.
- **Alt+F4 minimizes to the system tray** -- a new Preferences checkbox, off by default. When on, the reflexive keyboard close tucks the window away with playback still running; the titlebar X and Exit keep the behavior you chose for closing the window, so a deliberate exit still exits.
- Fixed: the Podcast Manager could show no episodes at all for a selected show (#1189).
- Fixed: an in-app update could hang behind a stray console window that stole focus (#1191).
- Dialog buttons standardized: Apply/Save affirmative buttons are now labeled OK, so the confirming button is in the same place with the same name everywhere.

## 1.0.5

- Skip Forward and Skip Back (Episode menu), a fixed number of seconds each -- 30 forward, 15 back by default -- different from Next/Previous Chapter, which jumps to the nearest chapter marker instead. New **Skip Settings...** dialog (Episode menu) sets how far each jumps: open it while an episode is playing to set that show's own distance, or with nothing playing to set the shared default.
- Auto-skip intro and auto-skip outro, per podcast (in the same Skip Settings... dialog, only when a show is loaded): intro-skip jumps forward automatically on a fresh start (never when resuming your saved position); outro-skip ends the episode early, exactly as if it had finished naturally -- auto-advance and delete-after-play still fire.
- **Playlists**, below the Play Queue in the Podcast Manager's tree: saved, named episode lists. **New Playlist...** builds a manually curated list (add episodes from any episode's right-click menu with **Add to Playlist...**). **New Smart Playlist...** builds a rule-based list that re-resolves live every time you open it -- which shows, episode status, how recent, how long, and how to sort. Edit Rules..., Rename, and Delete round out each playlist's context menu.

## 1.0.4

- Sound Enhancements is now a real three-band equalizer: Bass, Mid, and Treble sliders (-12 to +12 dB each), freely adjustable. The old presets (Flat/Bass Boost/Voice Clarity/Podcast) still work as a "Quick preset" shortcut. Every enhancement setting -- the three bands, Even Out Volume, and Smart Speed -- is now **per-podcast**: a shared default plus a per-show override, the same way playback speed already worked. Open Sound Enhancements while an episode is playing to adjust that show specifically; open it with nothing playing to adjust the shared default.
- Check for Updates (Help menu) now shows a real dialog when you're already up to date, instead of only a spoken announcement that was easy to miss.
- Preferences (Ctrl+,) gained "Announce dialog transitions" (off by default) to reduce alert noise -- previously every dialog always spoke "Entered/Exited" cues with no way to turn it off.
- Help menu gained User Guide, Release Notes, and Product Requirements items, opening the bundled documentation right in your browser.

## 1.0.3

- Inbox (and every cross-show list -- New Episodes, Continue Listening, Favorites) can now be shown three ways, via a new **"View cross-show lists as"** combo box: **Flat list** (one chronological stream across every show), **Grouped in list** (the pre-existing look -- each show's episodes clustered together in the flat list), or **Folders per podcast** (real expandable tree nodes, one per show, under each pinned view). Grouped is the default, so nothing changes until you touch the combo box.
- The pre-existing "Sort episodes" control now actually applies to these cross-show views too (it previously only affected a single show's own episode list) -- and each podcast can have its **own** sort order: select a show (directly, or its Folders node) and change Sort Episodes to override just that podcast, leaving the shared default for everything else. Fixed a related bug where setting a podcast's own playback speed silently reset any other override that podcast already had.

## 1.0.2

- Sound Enhancements (Playback > Sound > Sound Enhancements...): an equalizer preset (Flat/Bass Boost/Voice Clarity/Podcast), a compressor ("Even Out Volume"), and Smart Speed (trims silence between words/sentences during playback) -- applied live via ffmpeg, no new audio engine, no new install step. Off by default; needs FFmpeg (Help > Advanced Help > Get FFmpeg..., now an Advanced row). Full seek/scrub-bar support while enhanced, not a degraded mode. Distinct from the existing download-time silence trim (which permanently shortens the saved file's leading/trailing silence once); Smart Speed is a live, reversible, mid-episode filter you can toggle on any episode at any time.
- Download All Episodes and Remove All Episodes, on every show's context menu (Podcast Manager and the main library tree alike): Download All queues everything not already downloaded or in progress; Remove All Episodes asks to confirm, then -- only if any episode has a downloaded file -- asks separately whether to delete those files too. The show stays subscribed either way.

## 1.0.1

- Starts instantly instead of unpacking itself to a temporary folder on every launch. A portable zip (with its own `data\` folder) and an installer are both available.
- Main page: the flat subscribed-shows list is now a real library tree -- pinned views (Favorites, New Episodes, Continue Listening, Inbox) above nested folders, with a full context menu.
- One state-aware Play/Pause/Stop transport button, a favorite-toggle button, Mute/Unmute.
- Resume Last Episode on Launch and a Recently Played submenu (distinct from Continue Listening).
- Play Queue promoted to a top-level menu item and Command Palette entry.
- Downloads now auto-reconnect on a dropped connection, configurable in Podcast Settings.
- Help > Advanced Help > Get FFmpeg... safety net (now an Advanced row).
- Automatic Check for Updates: a throttled, silent check once a day on launch -- quiet unless a real update is found.
- Preferences... (Ctrl+,): a small dialog for Resume Last Episode on Launch and the new automatic update check.

## 1.0.0

- Initial release: podcasts as their own standalone app, sharing QUILL's own podcast feature code.
- Full Podcast Manager: pinned views, Inbox with per-show filing memory, Play Queue with keyboard reordering, Search Everywhere, filters.
- Feed-provided transcripts (Podcasting 2.0), episode notes with timestamp jump, chapters, sleep-timer-safe volume boost.
- Local podcasts with optional watched folders.
- Subscribe to ACB Media Podcasts in one command.
- Downloads with pause/resume all, Always Sync, auto-trim silence, normalize loudness.
- System tray presence with podcast controls.
- One data store shared with QUILL and Quill Radio.
- Check for Updates, Report a Bug, Redeem Unlock Code, Command Palette.
