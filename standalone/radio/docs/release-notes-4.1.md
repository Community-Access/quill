# Quill Radio 4.1 release notes

These notes cover Quill Radio 4.1.0, 4.0.1 and 4.0.0. The newest version comes
first. To see which version you have, press **Alt+F1** for **Help > About**.

## New in 4.1.0: at a glance

- **Post What's Playing to Mastodon** (Alt+Shift+X) shares the song and station.
- **Follow Online Playlist** (Alt+Shift+Y) keeps a whole public station list as
  one favorite.
- **Sync Public Radio Library** (Ctrl+Alt+F12) shares stations between your
  computers.
- **Radio Receivers** (Ctrl+Alt+Shift+F7) finds two more kinds of receiver.
- **Repair Stream** gives a favorite a new address when its station moves.
- **A window that follows each update**, so you know what is happening.
- **Repairs** to Identify This Song, Community Picks, the AI commands, Say or
  Type a Command, and braille with JAWS.

Your stations, favorites, recordings and settings stay as they are.

## New in 4.1.0: updating

### Updating from 4.0.1 or 4.0.0

1. Finish any recording.
2. Press **Ctrl+Alt+U** (**Help > Check for Updates...**).
3. When an update is offered, choose **Update**, then **Install and restart
   now** when it is ready.
4. When Quill Radio opens again, press **Alt+F1**. **Help > About** should show
   4.1.0.

If you have 3.0.4 or earlier, follow "Before you update", further down. There
was no public 4.0.2: its fixes are in 4.1.0.

### A window that follows the update

After **Install and restart now**, Quill Radio closes and a small window titled
"Updating Quill Radio" says what is happening, with a progress bar. New steps
are spoken, at most every thirty seconds.

- **Cancel** stops the update before anything is changed. When stopping is no
  longer safe, the button goes and you hear why.
- **Close**, or Escape, closes only the window. The update keeps going.

Quill Radio then opens again and says "Updated to 4.1.0." If the new version
does not start, you go back to the one you had and hear what happened. Windows
may close the window part-way; the update carries on.

The older version runs the update to 4.1.0, so this first time you get a plainer
window, also titled "Updating Quill Radio". It has a progress bar and no buttons,
and it does not speak each step. The full window comes with your next update.

### Quieter installs

Updates run without the installer's own pages. To see those pages, turn on
**Show Each Installer's Full Setup Window** in QuillVille's Options menu.

A first install from QuillVille is quiet too. It adds a desktop icon and leaves
out the documentation, which you can read at quillforall.org. Running the
installer yourself still shows every choice.

## New in 4.1.0: sharing and finding stations

### Post what's playing to Mastodon

Tell people what you are listening to, without leaving the radio.

1. While something plays, press **Alt+Shift+X** (**Playback > Post What's
   Playing to Mastodon...**).
2. The first time, Quill Radio asks you to add a Mastodon account. If QUILL
   already has one, it uses that.
3. Read the post. It says "Listening to", the song when the station sends one,
   and the station. The station's web page is added when it has a public one.
4. Change anything you like, including who can see it and the content warning.
   **F7** checks the spelling.
5. Choose **Post**. You should hear "Posted to Mastodon."

Nothing is sent until you choose Post. The same key works in QUILL Player and
QUILL Cast. It is off in Safe Mode.

### Follow an online playlist

Some people publish a list of stations and keep it up to date. Follow it, and
the whole list is one favorite.

1. Press **Alt+Shift+Y** (**Station > Follow Online Playlist...**).
2. Paste the address of an M3U, PLS, XSPF or ASX list and press **Enter**.
3. Give it a name and press **Enter**.
4. Later, press **Enter** on that favorite. Quill Radio refreshes the list, says
   what was added, removed or renamed, and lets you pick a station.

If the list does not answer, you keep the last good one.

These stations are guarded, because anyone can change an online list. They play
as MP3, AAC or sound-only HLS from public addresses. They cannot be recorded,
scheduled or identified, and they do not reconnect by themselves.

### Sync your public library between computers

Share part of your radio through a folder both computers can reach, such as one
in OneDrive or Dropbox.

1. Close your other QUILL apps.
2. Press **Ctrl+Alt+F12** (**Station > Sync Public Radio Library...**).
3. Choose one thing to share: favorite stations, followed playlists, saved
   playlist stations, receivers, or receiver presets.
4. Choose the folder.
5. Read **Review the sync**, then choose **Apply and Sync**. Escape changes
   nothing.
6. Do the same on the other computer, with the same folder.

Nothing syncs in the background, and private addresses stay on this computer.
Anyone who can open the folder can read the list.

### Repair a station that moved

On a favorite in the main window, press **Shift+F10** and choose **Repair
Stream...**. Quill Radio looks for a new address and asks before saving it. The
favorite keeps its name, its place and its pin. Play it afterwards to check:
Quill Radio does not test the new address for you.

### More radio receivers

**Station > Radio Receivers...** (**Ctrl+Alt+Shift+F7**) now also finds UberSDR
and PhantomSDR receivers, mostly for shortwave, and shows their owners' notes.
Choose **Refresh** to fetch the lists. For these two kinds, choose **Open
Receiver Website** and listen there.

If an owner publishes a Kiwi-compatible address and allows guests, **Add Manual
Receiver** can open one listening session inside Quill Radio. Quill Radio cannot
confirm the frequency on these receivers.

### Podcast artwork

In Browse Stations, press **Shift+F10** on a podcast episode and choose **Show
Artwork...** for the publisher's picture, with the publisher's own words about
it when there are any. It is fetched only when you ask.

## New in 4.1.0: repairs

### Identify This Song says what went wrong

**Identify This Song** (**Ctrl+K**) could keep asking you to listen longer when
the real trouble was taking the sample. Now it asks you to wait only when you
have just tuned in. When it cannot take a sample, it says so and points you to
Audio Health.

### Community Picks explains itself

**Community Picks** (**Ctrl+Alt+0**) always opens with a list, because one comes
with the app. Quill Radio can now also use a newer list from the web, once it
has checked that the list really came from Community Access. When it cannot, the
heading says you have the list that came with the app, and **Recent Problems**
(**Ctrl+Alt+Shift+P**) says why.

### Steadier sound on stations that stutter

When a station keeps running short, Quill Radio waits for more sound before it
carries on. **Audio Health** (**Ctrl+Alt+Shift+M**) now shows how long, on the
row **Stream refill target**.

### Commands that stopped or failed

- **Ask** (**Ctrl+Shift+8**), **Which AI Am I Using** (**Ctrl+F8**) and **Choose
  Your AI** (**Ctrl+Shift+F8**) keep working after you change a setting or a key.
- **Say or Type a Command** (**Alt+F11**) and **What Can I Say Here?**
  (**Ctrl+Alt+Shift+F1**) open their windows.

### Two commands taken off the Station menu

**Pinned Listening** and **Mark Live Moment** are not in 4.1.0. Pinned Listening
kept a list that Quill Radio could not play, and Mark Live Moment saved times
that no window showed. They can come back when they do the whole job. Anything
you saved with them is still on your computer.

- To start a station with one key, use **Alt+1** to **Alt+0**.
- To come back to a moment, use **Bookmark This Moment** (**Ctrl+Alt+A**).

### Closing, and braille with JAWS

- If you close Quill Radio from the taskbar while one of its windows is waiting
  for an answer, or an update or Windows closes it, all of it closes. Before, it
  could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in
  JAWS, then the line you were reading comes back.
- Quill Radio is now built on wxPython 4.4.0, the toolkit that draws its windows,
  menus and lists. Nothing you use has moved.

## What 4.0.1 changed

- **Installs and updates are faster**, with about 2,400 files instead of about
  9,200.
- **One backup for every QUILL app.** **Station > Back Up Family Settings...**
  (**Ctrl+Shift+F10**) saves them all in one file, ready for a new computer.
- **Help > What's New** (**Ctrl+Shift+F1**) opens the notes for your version.
  **Help > Changelog** (**Alt+Shift+F12**) has every version's.

## The story of 4.0

It is late on a Saturday, and a station from Lisbon is playing something
lovely. The singer's voice is warm, the guitar is busy, and the station sends
no title at all. In Quill Radio 3.0 that was the end of the story: you enjoyed
it, and it was gone. In 4.0 you can press **Ctrl+K** and hear the song's name.
You can press **Ctrl+Shift+8** and ask who she is and where to hear more. And if
the moment has already passed, you can rewind the live station, jump back to
the start of that song, and save it to its own file.

That is what 4.0 is about. Version 3.0 answered the first question
people have when they open a radio app: what can I hear? Version 4.0 answers
the questions that come next. Who is this? What was that song? Did anything
happen while I was busy? Can I play my own music here too? These notes tell
the whole story, one task at a time.

## Start here

If you only read one part, read this one. Each idea below has its own chapter
further down.

- **Ask about what is playing.** Press **Ctrl+Shift+8** and ask about the
  station or the song, on the AI you choose. See "Asking about what you hear".
- **Your own music and audiobooks.** **Local Media** (**Ctrl+O**) plays the
  files on your computer, in playlists you arrange yourself. See "Playing your
  own music and audiobooks".
- **YouTube, done properly.** Search for videos, playlists and channels, read
  the comments, follow channels and join a live chat. See "YouTube".
- **More radio.** Twenty broadcasters' own networks, an open directory of
  public radio, a map-style **By Place** branch, and a station made for this
  community. See "Finding stations".
- **Free audiobooks, always current.** The Project Gutenberg audiobook list is
  downloaded when you ask, with **Station > Refresh Audiobook List**
  (**Ctrl+Alt+F11**). See "Finding stations".
- **Live radio you can rewind further.** An hour of time-shift, or up to five,
  with every song marked so you can jump between them and save one. See
  "Listening".
- **Podcasts that keep up on their own.** Quill Radio checks for new episodes
  by itself, as often as you choose. See "Keeping up with podcasts".
- **Nothing slips past.** **Notifications** (**Ctrl+Alt+Shift+F3**) keeps
  everything Quill Radio has told you. See "Knowing what happened".
- **Just say what you want.** Press **Alt+F11** and type it in your own
  words. See "Say or Type a Command".

### Try these first

1. Play a station, then press **Ctrl+Shift+8** to open **Ask**. Type "What is
   this song?" and press Enter.
2. Press **Ctrl+Alt+Shift+F3** to open **Notifications**, the list of everything
   Quill Radio has told you.
3. On one of your favorites, press **Shift+F10** and choose **Note to Self**.
   Write a few words. The next time you arrow onto that station, you hear them.
4. Press **Ctrl+,** for Preferences and type "podcast" in **Find a setting**.
   Press Down, then Enter, and you are on that setting.
5. Press **Ctrl+Shift+6** for **Search YouTube**, type something you like, and
   arrow through what it finds.
6. Press **Ctrl+O** for **Local Media**, then **Ctrl+Alt+O** and choose a folder
   of music or an audiobook. Press **Enter** on the first item and listen.

## Before you update

There was never a public 3.1 or 3.2. That work became part of 4.0, so there
is nothing in between to install.

On 3.0.4, choosing Install and restart can close Quill Radio without
installing the update. Please update by hand this one time. After that,
updates install themselves again.

1. Download the installer or the portable zip from the
   [Quill Radio download page](https://www.quillforall.org/radio.html).
2. Finish any recording, then close Quill Radio, including its icon in the
   notification area.
3. If you want a safety net, choose **Station > Back Up Stations and
   Settings...** (**Ctrl+Shift+U**) first. Your favorites, settings, podcasts
   and recordings come with you either way.
4. **For an installed copy,** run `Quill-Radio-Setup-Shared-<version>.exe`, then
   start Quill Radio from its Start menu shortcut.
5. **For a portable copy,** back up its folder first. Unzip
   `Quill-Radio-Portable-<version>.zip` into a new folder, then move the `data`
   folder from your old copy into the new one, replacing the empty `data`
   folder the zip brought. Open `QuillRadio.exe` from the new folder.
6. Press **Alt+F1** to check that **Help > About** shows the new version, and look over
   your stations, favorites and podcasts.

If the version has not changed, please do not run the same installer again or
switch release channels to force it. Write to support with the edition you
use and what happened when Quill Radio restarted, and leave out passwords and
private feed addresses.

## Asking about what you hear

Every radio listener has asked the air a question. Who is this? Where is this
station? What are they talking about? Now Quill Radio can answer. It knows the
name of the station you are on and the title the station is sending, and it
uses them to answer you.

### Asking a question

Press **Ctrl+Shift+8**, or choose **Community > Ask...**. A conversation window
opens. It is on the Window menu like Quill Radio's other windows, and the
player keys keep working while you are in it. Its first line tells you which
AI is answering and that you are asking about this station.

Type your question in **Your message** and press Enter. The answer is read
aloud as it arrives, and it stays in the conversation above the box, so you
can read it again word by word. It is a real conversation, so "and where can I
hear more of them?" follows on from the answer before. If what is playing
changes between two questions, the window tells you once.

Some things to try with a station on:

- "What is this song, and who made it?"
- "Tell me about this station: who runs it, where, and what it plays."
- "This is in Spanish. What are they talking about?"
- "Explain the rules of the sport they are commentating on."

### Quick questions

Above the message box is a **Quick questions** list. Arrow through it as much
as you like: pressing Enter or **Use This Question** only puts the question in
the box, and you still choose whether to send it.

The first nine are Quill Radio's own. Six are about what is playing, such as
"What is this song?" and "Tell me about this station". Three are about you:

- **Recommend stations like my favorites** sends the names of your favorites.
- **What have I been hearing on this station lately?** sends the songs Quill
  Radio has noted on this station.
- **Suggest something new from everything I have played** sends the stations
  you have played lately, with a few songs from each.

Before one of those three goes, Quill Radio tells you exactly what goes with
it, for example "This question also sends the names of your 32 favorite
stations." Your favorites and history travel only with the question that
needs them.

After those come **What is on next?** and **Record this whenever it is on**,
then the three questions every QuillVille app shares. One of those, **What can
I do here?**, is answered on your own computer from Quill Radio's help, and
sends nothing at all.

### Choosing which AI answers

Ask answers on whichever AI you pick in **Choose Your AI...**
(**Ctrl+Shift+F8**, on the **Community > AI** menu). There are four choices:
QUILL's free AI, which Community Access runs for the whole family at no cost
to you; your own ChatGPT plan; your GitHub Copilot; and your
own OpenAI or Google Gemini key. If your copy cannot offer GitHub Copilot,
that row says Not available yet, and you can choose another.
With QUILL's free AI, your question and what
goes with it travel through Community Access's service on the way to the AI
that answers. Quill Radio keeps its own choice, so choosing here changes
nothing in your other apps, and **Which AI Am I Using** (**Ctrl+F8**) tells you
at any moment.

### Using your ChatGPT plan

If you already pay for ChatGPT, you can use that plan, with no key to paste
and no bill per question. Press **Alt+F5**, or choose **Community > AI >
Accounts and Usage > Use My ChatGPT Subscription...**, and Choose Your AI opens
on your ChatGPT plan, ready to sign in. Your browser opens on OpenAI's own
sign-in page; sign in, allow "QUILL Radio" to use your plan, and come back.

What you ask counts toward your plan's usage, which OpenAI sets. Quill Radio
never sees your password. Quill Radio, QUILL Cast, QUILL Lite and QUILL each
sign in on their own, so signing out of one leaves the others signed in, and a
brief problem on OpenAI's side no longer signs you out. Among the plan's
options in that window is **Allow web search**: with it on, the AI can look
things up for you, such as a station's schedule or a story the presenter
mentioned. It is off until you turn it on.

### It reads words, it does not listen

Ask never listens to the station and never records anything. It only knows
what Quill Radio already knows in words: the station's name, and the title the
station sends, when it sends one. If a station sends no titles, Ask knows the
station but not the song, and says so. Every AI command is turned off in Safe
Mode.

### Two more things the AI can do

**Describe the Video** (**Ctrl+F5**, on the Video menu) takes one picture of
the video that is playing and asks what is on screen. It needs an AI that can
see pictures, and the menu says so when the one you chose cannot. No sound and
no video file is ever sent.

**Find and Record** (**Ctrl+F3**, on the **Community > AI** menu) lets the AI
find stations and then play, record or schedule one for you, asking you before
each change. It needs an AI that can run tasks.

## Playing your own music and audiobooks

The album you ripped years ago, the audiobook you bought, a folder of old
radio shows, even videos: Quill Radio now plays the files on your computer
too. Put them in playlists, arrange them exactly the way you like, and they
play one after another with the keys you already know. Nothing is ever copied
or moved, and nothing in Local Media touches the internet, so it works in Safe
Mode and when you are offline.

### A short walk through Local Media

1. **Open it with Ctrl+O** (**Station > Local Media...**). The first time it is
   empty, and your cursor is already on **Add Media Files...**, so pressing
   Ctrl+O twice takes you straight to picking files.
2. **Bring in a folder** with **Ctrl+Alt+O**. Type or paste where it is, like
   `d:\other files\downloads`, or choose Browse. Every file in it, and in the
   folders inside it, comes in the order you would read the names, so track 2
   comes before track 10. Uncheck **Include subfolders** if you only want the
   files right in that folder. The playlist is named after the folder, and you
   hear what was found, such as "42 audio files and 3 videos".
3. **Let it follow the folder.** **Follow the Folder** (**Ctrl+Alt+F**) is on
   for a playlist made from a folder, so music you copy there later joins the
   playlist the next time you open it. **Check the Folder Now** (**F5**) looks
   straight away.
4. **Make your own playlists** with **New Playlist...** (**Ctrl+N**), and fill
   them with **Add Media Files...** (**Ctrl+O**). **Insert** puts new files
   before the item you are on and **Shift+Insert** after it, so you can slip a
   song in between two others.
5. **Press Enter** on any item. It plays, and the rest of the playlist follows.
   **Ctrl+Space** pauses, and **Ctrl+Right** and **Ctrl+Left** move to the next
   and previous item.
6. **Arrange it.** **Alt+Shift+Up** and **Alt+Shift+Down** move items one place
   and tell you where they landed. **Ctrl+J** moves them to a place you type.
   **Ctrl+X** then **Ctrl+V**, or **Ctrl+Alt+V** to paste after, moves them a
   long way. **Ctrl+Shift+S** sorts once, by title, artist, album, length and
   more. **Ctrl+Z** takes back any change.
7. **Shuffle and repeat.** **Ctrl+H** shuffles in one order that stays put, so
   going back always takes you to what you just heard, and **Ctrl+Shift+H**
   deals a fresh one. **Ctrl+R** goes from repeat off, to the whole playlist,
   to this item.
8. **Line things up.** **Play Next** (**Ctrl+Shift+Enter**) plays the selected
   items straight after this one, and **Add to Up Next** (**Ctrl+Alt+Enter**)
   puts them after anything already waiting. **Stop After This Item**
   (**Ctrl+Alt+S**) stops when this one ends: perfect for one more chapter at
   bedtime.
9. **Pick up where you stopped.** **Continue Where I Left Off** (**Ctrl+Alt+C**)
   goes back to the item you were last listening to, at the place you stopped.
   It is the one to use for an audiobook.
10. **Move through it from any window.** The chapter keys, **Ctrl+Shift+.** and
    **Ctrl+Shift+,**, move to the next and previous item in the playlist that
    is playing, and **Where Am I?** (**Ctrl+Shift+W**) adds where you are in it.

> **QUILLBee's tip:** The keys worth learning first are Enter to play,
> Alt+Shift+Up and Down to move, Ctrl+Z to undo, and Shift+F10 for
> everything else. The Local Media window's menus show every other key.

### Playlists from other players, and files that moved

Your old playlists come with you. **Import a Playlist...** (**Ctrl+I**) reads
an M3U, M3U8 or PLS file from Winamp, foobar2000, VLC or anything else, and
**Export as M3U...** (**Ctrl+Shift+X**) goes the other way. Keep the suggested
.m3u8 ending and titles in any language are kept; if the older .m3u format
cannot store a name, Quill Radio leaves the old file alone and tells you. Save
the playlist in your music folder and it keeps working when you copy the
folder to another computer.

Files move, and Local Media copes. A file that moved says missing and keeps
its place. **Locate Missing File...** (**Ctrl+Shift+L**) asks where it is now,
and if the whole folder moved, the rest of it is found too. **Remove Missing
Items** (**Ctrl+Shift+Delete**) tidies up the ones that are gone for good.

You can also be bold with Delete, because it takes an item out of the
playlist, never off your computer, and Ctrl+Z puts it back. Deleting a whole
playlist asks first, with No already chosen, and only the list goes.
**Properties...** (**Alt+Enter**) shows a file's tags, length, size, the drive
it is on and where it is, and **Show in File Explorer** (**Ctrl+Shift+E**) opens
its folder with the file selected.

Local Media is also the second branch of Browse Stations, right under
Favorites. Open a playlist there and press Enter on an item to play it and the
rest after it, or press **Shift+F10** for **Copy Path**, **Open in Local Media
Window** and more.

### Playing a song straight from File Explorer

Julie asked whether she could be looking at the music on her external drive,
pick a song, and choose Quill Radio to play it, the way you might choose VLC.
Now you can.

Press **Shift+F10** on a song in File Explorer and choose **Open with**:
Quill Radio is on the list for music, audiobooks, video and M3U or PLS
playlists as soon as it is installed. **Play with Quill Radio** and **Add to
Quill Radio Playlist** are on the right-click menu of every song too. If
Quill Radio is already open, the song goes to the copy that is running, and
you stay in File Explorer while it plays. Song names with spaces in them,
like "My Favourite Song.mp3", now arrive whole, thanks to a report on
QUILLVille from Chris Nova.

Select a few songs and press Enter, and they become a list called **Opened
files** in Local Media, so Next and Previous work. The next songs you open
replace it, unless you keep it with **Save as Playlist...** (**Ctrl+S** in the
Local Media window).

To make Quill Radio your media player, open **Preferences** (**Ctrl+,**) and,
under **Windows and your files**, press **Make Quill Radio My Media
Player...**. Windows does not let any app make itself the default, so Quill
Radio opens the Windows page where you choose, already on Quill Radio. Chapter
10 of the user guide walks you through that page, and the new tutorial **Play
your own files in playlists** gets you started.

### Lineups: everything in one list

**Lineups** (**Ctrl+U**, on the Playback menu) keeps named lists of anything
Quill Radio and QUILL Cast can play: stations, podcasts and episodes, YouTube
videos, Local Media files and recordings. Fill one by hand with **Add to
Lineup...**, or give it rules that fill it for you, then play it straight
through. Lineups are shared with QUILL Cast. Chapter 17 of the user guide and
the tutorial **Build a lineup that fills itself** show you how.

## Listening

### Rewinding live radio, and saving the song you missed

Quill Radio now keeps an hour of a live station, and up to five hours if you
choose it with **Time-shift buffer** in Preferences. **Rewind**
(**Ctrl+Shift+Left**) and **Forward** (**Ctrl+Shift+Right**) go further the more
quickly you tap, and say where you landed. **Back to Live** (**Ctrl+Shift+L**)
brings you home. A favorite can even keep a buffer length of its own, with
**Time-Shift Length for This Station...** (**Alt+Shift+T**).

Every song is marked in the buffer as it starts. **Previous Song**
(**Alt+Shift+Left**) and **Next Song** (**Alt+Shift+Right**) jump between them,
saying the title and how far behind live you are, and **Which Song Is This?**
(**Alt+Shift+W**) tells you where you are. When you find the one you loved,
**Playback > Save Songs from the Buffer** writes this song (**Ctrl+Alt+F8**), the
previous one (**Ctrl+Alt+F6**), the next one (**Ctrl+Alt+F7**) or every song
(**Ctrl+Alt+F5**) to its own file in your recordings folder. If saving every
song stops early, you hear how many were saved and which one failed.

### Finding out what that song was

Three tools work together here. **What the Station Played...**
(**Alt+Shift+H**) shows the list many stations publish of what they aired and
when, for KEXP, the BBC, Radio Paradise, Live365, laut.fm, StreamTheWorld
stations and stations run on AzuraCast. It says where the list came from, and
Copy, Song Details and Lyrics work as they do in Song History.

On a station that never says what it is playing, **Identify This Song**
(**Ctrl+K**) asks the free AcoustID service and tells you its best guess and
how sure it is. It needs a free AcoustID key in Preferences and Chromaprint's
fpcalc program, and until both are there it tells you what is missing. If you
prefer, it can ask AudD instead, with your own AudD token; AudD is sent about
twenty seconds of audio, and only when you press Ctrl+K.

And **Lyrics...** (**Ctrl+Alt+B**) opens the words of the song on the air as
text to arrow through and copy. The **Lyrics** button (**Alt+Y**) in Song
History does the same for a song heard earlier. Lyrics are looked up only when
you ask.

### Tuning as you move, like turning a dial

Quill Radio can now play the station you stop on as you arrow through a list.
Turn it on with **Tune as I Move Through Stations** (**Alt+Shift+U**). Stop on a
station in your favorites, a Browse folder, Networks or your search results,
and after about a third of a second it plays, with a soft hiss while it
connects. The stations either side stay connected with the sound off, so the
next step is almost instant. Press Enter on the one you want to keep; stations
you only passed are not added to your history. **Go to Playing Station**
(**Alt+Shift+P**) takes you back to the playing station's row. How long it
waits, the hiss and its level are all settings in Preferences.

### Putting something on without choosing

**Play Random Station** (**Alt+Shift+O**) plays a station from the list you
last searched, or from your favorites, and **Play Random Favorites**
(**Alt+Shift+R**) always picks one of your favorites. These ideas, along with
the improvements to Find Streams in "Finding stations", come from StreamSift,
by Andre Louis.

### The main window's buttons say what they will do

A listener asked why the Stop button never turned back into Play. It should
have, and now it does. The button changes with what is happening, and names
what it will act on: **Play** and the favorite you are on, with access key
**Alt+L**; **Stop** and what is playing, with **Alt+T**; or **Resume** and its
name, with **Alt+U**, while a podcast, recording or file is paused. On a
folder it says **Play, nothing selected**, and pressing it tells you to choose
a station first. **Ctrl+P** presses the same button from anywhere.

Right after it is a new **Website** button (**Alt+B**), because a listener
wanted to reach Double Tap Live's schedule without hunting for it. It opens
the website of the station that is playing, or of the favorite you are on, and
tells you which site it opened. If the station never gave a website, it says
so. To make room, the Volume slider moved to **Alt+O**; **Ctrl+Up** and
**Ctrl+Down** still change the volume from anywhere.

### Speed, exactly the way you want it

Speed now goes up to five times, on recordings, videos and podcast episodes.
**Set Speed...** (**Ctrl+Alt+Shift+Up**) takes a speed you type, such as 2.5,
or a change, such as x2 or +20%. In Preferences, **Speed Steps** chooses how
far each press goes, as fine as 0.05, and **Fastest Speed** lets you go as fast
as a hundred times, with the voice at its own pitch. Both are shared with every
Quill app.

### Where the sound goes

**Output Device...** (**Ctrl+Shift+D**) now really moves the sound. A station
that is playing moves to the new device straight away, without a break. If a
device cannot be opened, perhaps a Bluetooth headset that is asleep, you hear
which one, the sound keeps playing where it was, and you can wake the device
and choose it again. A tip: Windows calls both a laptop's built-in sound and a
USB headset "Speakers", and the part in brackets is what tells them apart. Not
sure where things are? **Where Is the Sound?** (**Alt+Shift+A**) tells you what
is playing and on which device.

Two devices can now play at once. **Background Station on Another Device...**
(**Alt+Shift+B**) plays one of your favorites quietly on a second sound card or
headset, underneath whatever else is playing; press the key again to turn it
off. **Mirror to Another Device...** (**Alt+Shift+D**) plays the same station on
a second device too. Both need the mpv playback engine, and Chapter 5 of the
user guide has the details.

Quill Radio's own sounds now play on the same sound card as the radio, so if
you send a station to a broadcast card, you can tell by ear that you are on
air. **App Sounds Play On** in Preferences can keep them on the system default
or give them a card of their own, and **App Sounds** (**Alt+Shift+M**) turns
them off and on, the same key in every QUILL app. There is a new short sound
for resuming after a pause, so you can tell carrying on from starting a new
station. Your screen reader is never moved.

### Small things that make listening nicer

- **What's Playing?** (**Ctrl+T**) now says the station, title and artist every
  time, not only the first time.
- **Slider Keys** in Preferences lets you choose how the volume slider
  behaves, for every Quill app at once: Up is more, which stays the default,
  or as Windows sliders do it. Ctrl+Up and Ctrl+Down are not changed.
- **Windows knows what you are listening to.** The small "now playing" panel
  Windows shows when you press a volume key, and the lock screen, now show the
  station, with the song underneath when the station sends one. It never
  speaks on its own when a song changes.
- **Chapters read their title first**, then their time, and a streamed
  podcast episode gets its file's chapters. **Where Am I?** (**Ctrl+Shift+W**)
  says where you are, how long it is and how far through you are.
- **Steadier stations.** A station that keeps running dry now waits longer
  before it plays again, instead of stuttering every few seconds, and after a
  hiccup a live station catches up rather than drifting further behind.
- **No more "mpv is missing" at every start.** With the playback engine on
  Automatic, Quill Radio plays through Windows Media without a warning. The
  **Playback engine** list in Preferences only offers the engines your
  computer actually has.
- **Stopping, three ways.** **Ctrl+Period** from anywhere, the **Stop** button
  (**Alt+T**), or **Play** (**Ctrl+P**), which reads Stop while something plays.

## Finding stations

### Twenty networks, straight from the broadcaster

Browse Stations > Networks used to find a broadcaster's stations by searching
the directory for its name, so a network was only as good as the directory.
Twenty networks now carry the broadcaster's own channels, 516 in all, each
going straight to the stream the broadcaster publishes, and each checked to
play before it was added. You will find the BBC's national, local and digital
services, the ABC by region, Minnesota Public Radio and YourClassical, WFMU,
WFUV, Radio Swiss, Global's Capital, Heart, Smooth, Classic FM, LBC, Radio X
and Gold, Triple M, ARN, NZME, K-LOVE and Air1, Big R Radio, NTS, Nightride FM,
Power Hitz, Radio Record, PulsRadio, Sunshine Live and Planet Radio, with two
new groups, Commercial radio and Christian radio.

Beside them is a new branch, **IPRD (Public Radio Directory)**: an open
directory of about 24,000 public radio stations, by country and by genre, a
hundred at a time. Find Stations searches it, and the network channels too.

The networks list and IPRD are ideas from BlindRadio, a screen-reader-first
radio player by serrebidev, and the network list is BlindRadio's, used under
its MIT licence. So are the song marks in the time-shift buffer, What the
Station Played, AudD for Identify This Song, the steadier reconnects, Tune as
I Move Through Stations and the scrobbling in "Your settings and your setup".
Thank you to its author.

### Browse by place

**By Place** in Browse Stations walks the world the way a map does: a country,
then a city, then the stations around it, with **Random station from** that
city as the first row. There is no "near me" that reads your location. You
choose the city, so nothing about where you are leaves your computer.

### A station for this community, and more new branches

Double Tap is the daily show where blind people talk tech, with Steven Scott
and Shaun Preece, and it is now a radio station too, on the air around the
clock. Press **Ctrl+B** for Browse Stations: **Double Tap Live** has its own
branch, right under ACB Media. Open it, press Enter, and you are listening.
What's Playing reads the segment or song, and you can favorite, record and
schedule it like any other station.

A listener in Hawaii asked for 181.FM by name, and it is now a branch of its
own, with every channel the network lists, about eighty of them, by 181.FM's
own genres. **laut.fm** is another new branch: thousands of stations that people
run themselves. Search Stations finds both. If you chose your sources before
these existed, they are switched on for you once.

### Finding a station by the team it carries

Type `Tigers` into Search Stations and you get 97.1 The Ticket in Detroit,
with "carries the Detroit Tigers" right in the row. Quill Radio now comes with
a checked list of the stations that carry MLB, NFL, NBA, WNBA, NHL and MLS
teams, so a team name, a city and a sport (`Detroit baseball`), or a league
(`MLB`) all find the right station. A team that only streams its games, or
whose station could not be confirmed, is not on the list.

### Find Streams goes further

**Find Streams from a Website...** (**Ctrl+Alt+S**) now keeps its last results,
so **Reopen Last Results** (**Alt+P**) brings the list back after you close it to
listen. Paste a Radio Garden station page and it finds the station's real
stream, and the address box also reads podcast feeds, Internet Archive items
and open directories of audio files. **Add Custom Station...** (**Ctrl+N**)
accepts a station's web page too: paste a home page or a "Listen Live" link
into **Stream URL**, and Test and OK find the real stream behind it.

### Podcasts in Browse Stations

In **Podcasts (Apple)**, every category and subcategory now lists Apple's own
top shows for it, up to 200, where it used to hold only the few that made the
overall chart. The **Podcast Index** branch says why when a folder cannot load,
and if your copy has no Podcast Index key, it shows one row, **Add a Podcast
Index Key...**, that opens the **Podcast Index Credentials** window. Keys are
free at api.podcastindex.org/signup, and a key you enter in Quill Radio or
QUILL Cast works in both.

Long lists are smoother too. When you arrow through one, such as Top Podcasts,
Quill Radio waits until you stop on a show before loading it, so the list
stays quick to move through. And a source you never use can be hidden by
pressing Delete on its top-level branch, the same as **Hide This Source** on
its menu; **Reset Sources to Default** brings it back.

### Free audiobooks from Project Gutenberg, always current

The list of Project Gutenberg audiobooks is no longer built into Quill Radio,
where it was only as new as the release. It is downloaded when you ask, so it
is always current. The first time you open Quill Radio, it asks once whether
to download it: choose **Download**, and it arrives in the background within a
minute while you keep listening, or choose **Not now**, and you are not asked
again. **Station > Refresh Audiobook List** (**Ctrl+Alt+F11**) downloads the
newest list at any time. Until you have it, the Project Gutenberg branch of
Browse Stations has one row, **Download the Audiobook List**.

You hear how many books arrived. If a download fails or looks incomplete,
Quill Radio says why and keeps the list you already have. Each book is now a
folder of all its recordings, in order, instead of only the first one.
Nothing is downloaded in Safe Mode.

### A shelf of LibriVox audiobooks in one step

**Community > Add an Audiobook Collection...** (**Ctrl+Alt+F9**) adds a whole
set of free LibriVox audiobooks at once: Most Popular, Children's Classics,
Mystery and Detective, Science Fiction, Adventure, or Poetry and Short
Stories. LibriVox volunteers read books in the public domain, and each
collection holds the ones its listeners download most.

Choose a collection and press **Enter**. Quill Radio tells you how many books
it is about to add and how many you already have, and adds nothing until you
press **Enter** again. Then it says what it did, such as "Added 48 audiobooks
from Children's Classics. 2 were already in your list." Each book becomes a
podcast you follow, one episode for each chapter, in its collection's folder
inside **Audiobooks** under **Subscriptions**, and QUILL Cast has it too.

### Your own audiobook server: Audiobookshelf

If you run Audiobookshelf, the free audiobook server you keep at home or
online, Quill Radio plays straight from it. Browse Stations has an
**Audiobookshelf** branch. Its first row, **Connect an Audiobookshelf
Server...**, asks for the address and your username and password, or an API
token. **Station > Audiobookshelf Servers...** (**Alt+Shift+K**) adds, signs
in again or removes a server.

Each library has **Continue Listening**, **Titles**, **Authors**, **Recently
Added** and a search. Open a book and its first row resumes where you
stopped, on any device. Quill Radio tells the server your place every 30
seconds and when you pause, so the phone app picks up where Quill Radio left
off. If the server is not answering, your place is kept and sent later. The
book's chapters work with the chapter keys you already know.

Your sign-in is kept in Windows Credential Manager, never in a file. Over the
internet Quill Radio connects only with HTTPS; plain http is allowed only at
home, and it asks first. QUILL Player shares the same connection, so a server
you add in one is there in the other. Nothing is sent in Safe Mode. Chapter 18
of the user guide walks through setting up a server and connecting.

### A station catalogue that keeps itself fresh

The stations you browse and search are kept on your computer, so they answer
at once, even offline. Quill Radio refreshes them by itself when they are out
of date, and **Station > Update Station Catalog** (**Ctrl+Alt+Shift+G**)
refreshes them whenever you like. It runs in the background and tells you in
one sentence how it went. If one source fails part of the way through, its
stations stay as they were while the others are brought up to date. **View >
Station Catalog Status...** (**Ctrl+Alt+Shift+S**) shows each source and how
fresh it is.

## Your stations

### Notes and tags of your own

Every row in Browse Stations and Favorites now has **Note to Self** on its
**Shift+F10** menu. Write whatever helps: "the morning show is the good one",
"only worth it on Sundays". The next time you arrow onto that row, your note is
read in the details box, and a tune-in reminder reads it too. To remove a
note, empty the box. The note stays with the station even if you rename it or
sort your favorites.

Some things about a station only you know, so you can now tag it. Choose
**Edit Station Tags...** on the same menu and type a few words with commas
between them, such as `Red Wings, hockey, Saturday folk`. A search for any of
those words then finds the station, and the row says which tag matched. Your
tags travel with a favorite into backups and Export My Setup, and **Edit Tags
for the Playing Station** in the Command Palette tags whatever you are
listening to.

If the directory has a station's website wrong, **Edit Website...** corrects it
in your own copy only. Clear the address to go back to the directory's
version.

### Taking back more than one step

**Undo Last Action** (**Ctrl+Z**) takes back what you just removed, such as a
favorite, a recording or a podcast you stopped following. Press it again and
it takes back the one before, up to ten steps. When the mistake was a few
steps ago and you want to keep what you did since, choose **Undo History...**
(**Ctrl+Alt+Shift+A**). It lists the last ten things you can take back, newest
first. Choose one and press **Undo This One**, and only that one comes back.
QUILL Cast has the same list.

### More for keeping stations

- **Mark several rows, then delete them with one question.** In your
  favorites, Manage Favorites, Radio Recordings, Browse Stations and Schedule
  Recording, press **.** (period) on each row you want; you hear how many are
  marked. **Delete** then asks once, for example "Delete 5 stations?".
- **A key that plays a favorite from anywhere.** Choose **System-Wide Key...**
  on a favorite's **Shift+F10** menu to give that station its own key, which
  works even with another program in front. A key that is already taken is
  refused, with the reason.
- **Escape walks back out of Browse Stations one level at a time.** Only on a
  top-level branch does it close the window, and playback carries on.
- **Saved places come back.** A genre, country or other place you saved to
  Favorites is still there after Quill Radio restarts.
- **Bring your Victor Stream stations across.** **Import Stations from
  Playlist...** (**Ctrl+I**) reads the list a HumanWare Victor Stream or Victor
  Trek exports, even one whose name ends in `.xspf.txt`. **Export for Victor
  Reader Stream...** (**Ctrl+Alt+Shift+F10**) goes the other way, to a folder or
  an SD card. Radio Reading Services also has fifteen more services from that
  list.
- **Exporting favorites says how it went.** **Export Favorites to
  Playlist...** (**Ctrl+Shift+X**) counts the stations written and names any it
  had to skip. If none can be saved, your previous file is left alone.

## YouTube

A listener asked for two things: searching YouTube properly, and reading a
video's comments. Both are here, along with a few more that grew out of them.
Everything YouTube in Quill Radio now has its own chapter in the user guide,
Chapter 11.

### Searching YouTube

Press **Ctrl+Shift+6** (**Station > Search YouTube...**), type what you are
looking for, and press Enter. The results appear in Browse Stations, and every
row says what it is: "Bristol walking tour (video, 12 minutes, Rick Steves)",
or "Rick Steves' Europe (channel, 1.2 million subscribers)". You hear how many
were found once, not row by row. Enter plays a video, and opens a playlist or
a channel. A channel opens into its **Uploads**, **Live**, **Shorts** and
playlists, and its menu has **About This Channel...**.

For YouTube's own filters, press **Ctrl+Alt+Shift+0** (**Video > YouTube >
Search YouTube with Filters...**): live now, upload date, length and sort
order. Or choose **YouTube Music songs** to find songs rather than music
videos.

### Reading the comments

Press **Ctrl+Shift+7** (**Video > Read Comments...**) while a YouTube video is
playing. A window lists the comments, one per row, with replies right after
the comment they answer, and the whole comment one Tab away. Type in **Search
comments** to narrow the list, choose **Top comments** or newest first, and
press **Load More** for the next hundred. Escape takes you back.

### Following channels

Every channel row offers **Follow This Channel in Quill Radio**, which keeps it
under YouTube in Browse Stations, in A to Z order, with no account needed.
**Subscribe on YouTube...** opens the channel's own subscribe page in your
browser, where YouTube asks you to confirm; Quill Radio never subscribes for
you. On a channel you follow, **Notify Me About New Videos** brings each new
video into Notifications, such as "New on Rick Steves' Europe: Bristol walking
tour", whenever Quill Radio checks your podcasts. It is off until you turn it
on for a channel.

### My YouTube, with your own sign-in

If you would like your Home page, subscriptions, Watch Later, Liked videos,
playlists and History, turn on **Use my YouTube sign-in from my web browser**
in Preferences and choose your browser, or a cookies.txt file. A **My YouTube**
branch appears under YouTube. Quill Radio reads your browser's YouTube sign-in
each time it asks YouTube for something, and never copies, saves or logs it.
When Edge or Chrome keep their sign-in locked, Quill Radio says so in one
sentence and suggests what to try, and the user guide's "When the YouTube
sign-in does not work" goes through each message. It is off until you turn it
on.

### Live chat, at your own pace

Press **Ctrl+Alt+Shift+7** (**Video > YouTube > Live Chat...**) while a live
stream plays. The chat is a plain list, oldest at the top. New messages are
added at the bottom without moving you or taking focus, so you can read at
your own pace however busy it gets. Each row says who wrote it, what they said,
and whether it was paid or from a member, a moderator or the owner, and emoji
are read as words.

Press **Space** to pause the list; you hear how many came in when you resume.
**Follow new messages** steps onto each new one while you are on the last row,
if you turn it on. **Speak new messages** is off until you choose what to hear:
every message, only paid messages and moderators, or only messages with your
word in them. It says a burst as "12 new messages", and Quiet Hours silence it.
**Filter messages** narrows the list when you pause typing. A finished
stream's replay keeps in step with playback.

### The video's own details, and skipping the sponsor

**YouTube Video...** (**Ctrl+Alt+Shift+8**) says what a video is right now:
live, finished, or a premiere with how long until it starts. It shows the
description and lists the moments the description gives a time for, so Enter
on "The interview, 12:40" jumps there. For a premiere, **Remind Me When It
Goes Live...** sets a reminder.

**Skip Sponsor Segments...** (**Ctrl+Alt+Shift+9**) jumps over sponsor reads,
self-promotion and reminders to subscribe, using SponsorBlock's volunteer list,
and says "Skipped a sponsor segment." once. To look a video up, it sends only
four characters of a scrambled form of the video's id, never its address and
nothing about you. It is off until you turn it on.

### Captions and transcripts

**Transcript...** (**Ctrl+Shift+T**) opens the transcript of what is playing,
such as a YouTube video's captions, in a reader built for long listening. It
is read-only, so single letters move you: **S** goes to the next change of
speaker, **Alt+S** stays with one person, **H** moves by section and **W** tells
you where you are. **F2** renames a speaker, **V** shows the speakers and **T**
chooses timestamps. Press **Alt+N** to explore the rest from its menu. If a
saved transcript cannot be read, its notification explains why, and your
original stays untouched.

## Keeping up with podcasts

Quill Radio has always checked a podcast for new episodes when you opened it.
Now it can check on its own. In Preferences (**Ctrl+,**), under Podcasts, set
**Check subscribed podcast feeds** to anything from Manually only to Once a
day. Quill Radio and QUILL Cast share this setting, so turning it on in one
turns it on in both, and whichever checks first, the other skips that round.
Refresh on a podcast's row always checks that podcast straight away.

New episodes are noted quietly in Notifications. Nothing pops up over what you
are reading, and nothing plays, because a daily show can bring nine episodes
in a week and you want to find them, not hear about them nine times. If you
do want to hear about one podcast, press **Shift+F10** on its row and choose
**Notify Me About This Podcast**, and you get a desktop notification and a short
sound when a new episode arrives. Quiet hours hold back the notice and the
sound, but the episode still goes in the list.

Podcasts are friendlier in smaller ways too:

- **CBC podcasts play again**, and podcasts you have just imported no longer
  arrive as hundreds of new episodes.
- **A podcast that fails says why** in plain words.
- **Show notes read as words.** Apostrophes and other punctuation read as
  themselves, not as a string of symbols. An episode with notes has **View
  Show Notes...** on its menu, with working links you can Tab between.
- **Find on an Internet Archive folder** puts the best matches first, so a
  series uploaded last week turns up.
- **Podcasts over http and https.** A new user guide section explains that
  https is tried first, that a password is never sent over plain http, and
  what to try when a certificate cannot be verified.

## Recording

Every recording now ends with one clear message, once: the station, when it
started, how long it is and which folder it is in. If the station goes away
for good before the end, you hear the error sound, how much was kept and why,
and Activity (**Shift+F9**) keeps the message with **Open Folder**.

Recordings no longer start with the station's advert. Many stations play an
advert to every new listener, and a recording is a new listener. When a
recording ends, Quill Radio cuts the advert it began with, and any repeat of it
after a reconnect, and tells you how much was removed. There is nothing to
set.

You can also have one file per song. Turn on **Split the recording at each
song change** in **Recording Settings...** (**Ctrl+Alt+Shift+I**, then **Alt+N**),
and a recording from a station that sends song names is cut into one file per
song, named after the song and numbered in play order. A cut can land a few
seconds early or late, and if the split cannot be done, the recording is kept
whole and you hear why. **Split into Songs** (**Alt+Shift+T**) in Radio
Recordings does the same for a recording you already have.

And a few things that used to go wrong now go right:

- **Radio Recordings lists every recording**, including raw stream files such
  as AAC or Opus, and a file that could not leave the temporary folder says
  so.
- **Recordings...** (**Ctrl+Shift+R**) brings its window back even when it was
  minimized.
- **Stop All Recordings** (**Ctrl+Alt+X**) now also stops a recording that is
  waiting to reconnect.
- **A reconnect that records nothing keeps what you have**, and counts as one
  more try.
- **A scheduled recording that cannot start stays in Activity**, with the
  reason, so you can find it when you come back hours later.
- **Booking the same show twice is caught.** In the **ACB Media Schedule...**
  (**Ctrl+Shift+N**), if you already booked that channel at that time, Quill
  Radio tells you and keeps the existing booking. Press **Ctrl+Shift+S** to
  review it.
- **Crash recovery never replaces a recording.** Both files are kept.

With QUILL Transcribe installed, you can turn a recording into text: in
**Recordings...** (**Ctrl+Shift+R**), select a finished recording, press
**Shift+F10** and choose **Transcribe Recording...**. You decide when it starts,
and any cloud upload is confirmed separately.

## Listening to remote receivers

This one is for the radio hobbyists. **Radio Receivers...**
(**Ctrl+Alt+Shift+F7**, on the Station menu) opens public listings of FM-DX
and KiwiSDR receivers: real radios, run by their owners around the world,
that you can listen to over the internet. Search by place or name, filter by
type, read the operator's notes, and open a receiver's website.

Press **Listen** and the receiver plays through Quill Radio's normal player,
with pause, volume and recording working as they do for a station. Quill Radio
asks before the first connection to any receiver, with No already chosen. Then
you tune from the keyboard: the arrow keys step by the band's own increment,
Page Up and Page Down take a bigger step, and you hear one result after you
stop pressing. With the window closed, **Station > Receiver Dial** does the
same, from **Tune Up** (**Ctrl+Alt+Shift+Right**) to **Next Band**
(**Ctrl+Alt+Shift+Insert**) and **Next Mode** (**Ctrl+Alt+Shift+PageUp**).

FM-DX, KiwiSDR and OpenWebRX receivers all play inside Quill Radio, as a
guest, with no account. A KiwiSDR shortwave receiver tunes in kilohertz with a mode: AM, USB, LSB, CW
and narrow FM, each with its own step. If every listener slot is taken, or the
receiver wants a password, Quill Radio says why in one sentence. Receivers
that do not let guests tune still play, and you can save named frequency
presets for the ones that do.

Two more tools make it a hunt. **Scan Presets** (**Ctrl+Alt+Shift+4**) steps
through your saved presets and stops on the first strong signal, and **Stop
Scan** (**Ctrl+Alt+Shift+5**) ends it. **Find This Station Elsewhere...**
(**Ctrl+Alt+Shift+6**) takes a station name or a frequency and tells you which
of the receivers you have already allowed hear it best. It never connects to
stay, and it is off in Safe Mode.

## Knowing what happened

### Notifications

Press **Ctrl+Alt+Shift+F3**, or choose **Help > Notifications...**. A desktop
notice pops up, says its piece and goes away, and if your screen reader was in
the middle of a sentence you may never have heard it. This list keeps them
all, newest first, and anything you have not read yet starts with the word
"New". Press **Enter** on a row to go to what it is about, such as the podcast,
the station or the transcript it names. **Mark All as Read** takes the word
"New" off every row, and **Clear List** empties the list without touching any
episode or station.

The status bar shows how many are unread, such as "3 new", and QUILL Cast
shares the list, so whichever app you have open can show you what the other
found. Tune-in reminders wait here too, so you can find one if you were away,
and Enter on a station reminder plays the station.

**Community > What's New** (**Alt+Shift+N**) sums it up in one sentence: new
episodes, new videos from channels you follow, and reminders that went off.
It is not the same as **Help > What's New** (**Ctrl+Shift+F1**), which opens the
changelog.

### Activity, and Repeat Last Result

**Activity...** (**Shift+F9**) lists everything Quill Radio told you since you
opened it, newest first, and a row can offer Retry, Open Folder or Copy
Details, so you can act on it on the spot. If Quill Radio could not save your
settings, for example, you hear it once with the reason, and the row offers
Retry. **Repeat Last Result** (**F9**) says the last important thing Quill Radio
told you again: its own last message, not the last thing your screen reader
read. These two keys do the same in QUILL, QUILL Lite and QUILL Cast.

### Checking on a background job

Press **Say Progress** (**Ctrl+Shift+PageDown**) to hear how a background job is
going while you keep working, or **Progress...** (**Ctrl+Shift+PageUp**) to open
the list. Select a job and Tab to its details. When Pause is offered,
**Alt+P** holds the job at its next safe break and **Alt+E** resumes it. Escape
takes you back to what you were doing, and you can reopen Progress later to
find a result or read how to recover from a failure.

## Say or Type a Command

Press **Alt+F11**, type what you want, such as "a lot louder", "play favourite
3" or "what song is this", and press Enter. It only does what Quill Radio can
do right now, and anything that would start a recording asks first. It is
Alt+F11 here rather than F11 because F11 is Full Screen on the Video menu.
**What Can I Say Here?** (**Ctrl+Alt+Shift+F1**) lists everything you can ask
for right now, by menu, with an example and a key for each.

The part that understands you is free and runs on your own computer. When it
is not sure, it can ask Jev, TypeSafe's decision model, to pick one of Quill
Radio's commands, but only if you say yes the first time. Jev is offered when
this computer is signed in to QUILL's free AI, through Community Access's
service, or when you stored your own TypeSafe key. Only the words you typed,
the app's name and the commands Quill Radio can do right now are sent, never
stations, places or accounts. If Jev cannot answer, you hear one line, once,
and the command carries on without it.

## Your settings and your setup

### Finding a setting

Preferences (**Ctrl+,**) has a **Find a setting** box at the top. Type a word,
such as "podcast" or "record", press **Down** to reach the matches, and press
**Enter** on one to go straight to it. **Ctrl+F** takes you back to the box.
Searching never changes a setting. QUILL Cast and QUILL Lite have the same box.
Preferences also opens straight away now, and Enter presses OK even after you
change a list.

### Sharing choices with your other Quill apps

If you use QUILL Cast too, you may want the two to behave the same way. In
Preferences, turn on **Share these choices with my other Quill apps**, and
**Announce dialog transitions** then stays the same in every Quill app where
you have turned this on. Quill Radio tells you when it picks up a choice from
another app. Nothing about your keys, your cursor or your screen reader is
ever shared, and it stays off until you turn it on.

### Scrobbling

Quill Radio can send the songs you hear to ListenBrainz, last.fm or Libre.fm.
Each is off until you turn it on in Preferences and sign in. A song counts
once you have heard a minute of it, and time-shifted listening counts when you
hear it.

### Backups that tell you what they hold

A backup now carries the podcasts you follow and where you are in each
episode, your notes, tags, bookmarks and recording settings, as well as your
favorites and settings, and takes recordings from the folder you chose, even a
OneDrive one. If anything is left out of a backup or of Export My Setup, you
are told how many and can choose **Show what was left out, and why?** to hear
each one. When you restore with **Restore from Backup...**
(**Ctrl+Alt+Shift+W**), a damaged file is caught before anything is replaced,
and the confirmation starts on No.

### Starting, hiding and dictating

- **Start Quill Radio with Windows** is in Preferences as well as on the
  Station menu (**Ctrl+Alt+W**), for an installed copy, with no administrator
  rights needed. If you saw an "Unhandled exception in script" box at login
  instead of the radio, installing 4.0 repairs it.
- **Ctrl+Alt+Shift+R** shows and hides Quill Radio, and it stays Quill Radio's
  own even while other QUILL apps run. To choose a different key, **Record
  Key...** (**Alt+R**) in the Show and Hide Key window writes out the
  combination you press.
- **Dictate Here** (**Ctrl+F11**, on the Edit menu) dictates into Search
  Stations or any text box when QUILL Transcribe is installed.
- **A pin on the taskbar opens Quill Radio's own window, every time.**
- **Certificate problems are said plainly.** When a secure connection cannot
  be verified, Browse Stations says so in one sentence, with what to check,
  instead of "could not be reached".

## Steadier in everyday use

These are the fixes you may never notice, which is the point.

- **Windows you minimized come back** when you ask for them, with focus where
  you left it.
- **Closing a window while it loads really closes it.** You no longer hear
  about a search or a schedule after you have left its window.
- **A failed save while closing is no longer silent.** You hear about it the
  next time Quill Radio starts, and Recent Problems offers Retry.
- **A change made just before closing is saved**, and routine saves run in the
  background.
- **Bringing favorites into a portable copy works.**
- **Portable copies start from a folder with a space in its name.**
- **Four keys work even with the other QuillVille apps open.** Restore from
  Backup (**Ctrl+Alt+Shift+W**), Recording Settings (**Ctrl+Alt+Shift+I**),
  Recent Problems (**Ctrl+Alt+Shift+P**) and Choose Columns (**Ctrl+Alt+Shift+C**)
  are Quill Radio's again.
- **Quill Radio closes cleanly after a sound device changes.**
- **Spotify is on the Station menu from the start.** **Connect to Spotify...**
  (**Ctrl+Alt+P**) and **Browse Spotify...** (**Ctrl+Alt+O**) are there in a new
  install. Spotify needs a Spotify Premium account and your own Spotify
  Client ID, and nothing is sent until you connect an account.

## Made for screen reader users

Quill Radio is built by and for people who use screen readers, and 4.0 holds
to that everywhere. Text stays sharp at 125, 150 and 200 percent display
scaling, and on monitors with different scaling. Controls that had no label,
such as Now playing, the station details in Browse and the sleep timer's
custom minutes, now have a spoken name, so you hear what they are instead of
just "edit" or "list". Quill Radio says only what your screen reader does not
already know, and **What Is This?** (**F1**) answers in every window: first
what the window is for, then what the control you are on does.

## What has gone

**SomaFM is no longer built in.** SomaFM's terms no longer allow new apps to
play its streams, so its stations are gone from Browse Stations and search.
If you saved a SomaFM station as a favorite, it stays in your list, but it will
not play or record; Quill Radio tells you why, and you can remove it or choose
another station.

**The QuillVille menu is gone from Quill Radio.** Open the other apps from the
Start menu.

## Choosing Stable, Beta or Dev

**Help > Release Channel...** explains Stable, Beta and Dev. Use the arrow
keys to read about each, and press Escape to leave the channel unchanged. If
you rely on Quill Radio every day, stay on Stable. Before you move to Beta or
Dev, make your own backup, including recordings, and check that the version
you plan to go back to can read your data.

If an update ever fails, press **Alt+F1** to see which version actually
opened. If Quill Radio does not start at all, keep your backup and the
previous installer or portable folder, write down the exact message, and ask
support for the recovery steps for your edition. Please do not delete shared
runtime files or overwrite a working setup.

## Licences

Installed copies use the shared QuillVille Runtime, which includes PyMuPDF
1.28.2 under the AGPL-3.0 licence. Quill Radio does not use it itself. The
exact source of PyMuPDF, and of every other GPL part, is published with each
release, and the portable package leaves it out.

## Where to learn more

The user guide, **User Guide** (**Ctrl+F1**), covers everything here:

- Chapter 3, Finding your way around, for the main window and its Play and
  Website buttons.
- Chapter 4 for rewinding live radio and the song marks.
- Chapter 5, What's playing, and how it sounds, for What the Station Played,
  Lyrics, Identify This Song, Output Device and Slider Keys.
- Chapter 6, Finding something to listen to, for the networks, IPRD, Double
  Tap Live, 181.FM, laut.fm, podcasts in Browse and notes to yourself.
- Chapter 8 for recording.
- Chapter 9, Podcasts, books, video and more, for checking your podcasts.
- Chapter 10, Local Media, your own music and audiobooks.
- Chapter 11, YouTube.
- Chapter 12, The ACB Media schedule and reminders, for Notifications.
- Chapter 13, The Community menu, for Ask and Choose Your AI.
- Chapter 14, Making Quill Radio yours, for Find a setting and sharing
  choices.
- Chapter 15, Safety nets, for Activity, Repeat Last Result and Undo History.
- Chapter 16, When you need a hand, for updates and getting help.
- Chapter 17, QUILL Lineups.

**Tutorials...** (**Ctrl+Alt+F1**) teaches the radio one short lesson at a
time. Good places to start are Play your first station, Wander the browse
tree, Follow a podcast and What was that song?

**Release Notes** (**Shift+F1**) opens these notes, and **About Quill Radio**
(**Alt+F1**) shows the version you are running.

If you get stuck, choose **Get Help from Support...** (**Ctrl+Alt+F2**) on the
Help menu, or write to support@community-access.org. A person at Community
Access reads every message.
