# QUILL Cast 2.1.0 release notes

These notes cover everything new since QUILL Cast 2.0.1. Your podcasts,
downloads, places, notes, settings and keys carry over when you update.

If you have five minutes, try these first:

- Press **Ctrl+Alt+Shift+G** to choose how much of Cast you want to see.
- Press **Ctrl+Alt+C** to switch off what you never use, and get shorter menus.
- Open the **Inbox** (**Ctrl+Shift+I**), press Space on what you want to hear,
  then press **Shift+F10** and choose **Add Checked to Play Queue**.
- Press **Shift+F10** on a podcast, then open **More Actions > Episodes** and
  choose **Play in This Order**.
- Press **Alt+Shift+T** on an episode to turn it into text.
- Press **Ctrl+Alt+Shift+F5** to hear only the chapters you want.
- Press **Alt+Shift+X** to post what is playing to Mastodon.

## Choose how much of Cast you see

### Interface Profiles: Simple, Standard and Advanced

An interface profile sets which menu rows, places and buttons Cast shows. It
is a view, not a limit: nothing is deleted, and nothing stops playing.

- **Simple** is for listening. It has six places: Podcasts, Inbox, New Episodes,
  Continue Listening, Play Queue and Downloads. Chapters, speed, skipping, the
  sleep timer, bookmarks, notes and transcripts all stay. Nothing about
  favorites, folders, clips, backups or AI is on a menu.
- **Standard** is for organizing as well. It adds every place, the Folder menu,
  favorites, Collections, Lineups, clips, episode filters, backups, OPML,
  statistics, sound controls and posting to Mastodon.
- **Advanced** shows everything, including AI, saved layouts, Choose Columns,
  Quick Actions, feed tools, Spotify, Quillins and media tools.
- **Keep current experience** keeps every row, place and button you had.

To switch:

1. Choose **View > Interface Profiles...** (**Ctrl+Alt+Shift+G**).
2. Arrow through the list. Each row says what the profile is for.
3. Press Enter. The menus change at once, and Cast says the profile's name.

Cast offers this choice once, the first time you open 2.1.0. If you already
use Cast, **Keep current experience** is first in the list and Escape chooses
it too. If you are new to Cast, Escape chooses Simple.

A key that belongs to a hidden menu row does nothing until the row is back.
The command still has a name in the Command Palette (Ctrl+Shift+P).

The user guide has a full section on each profile: who it is for, what stays,
what goes and how to get something back.

A profile does not change your settings, with one exception. The first time you
choose Simple, Cast sends new episodes of every podcast to the Inbox. It does
that only if you have never chosen an Inbox setting or marked a podcast for the
Inbox, and it tells you. Moving to another profile does not change it back. The
setting is in Preferences, under **The Inbox**.

### Shorter menus, with two new ones

Every menu is now grouped, so there is less to arrow past. Every command is still
there, with the same key.

- **Go** (Alt+G) has Find, every place and Lineups.
- **Folder** (Alt+F) has everything for folders, in Standard and Advanced.
- **Downloads** and **Quillins** are inside Tools.
- Podcasts, View, Episode, Playback, AI and Help use short submenus. For example,
  backups and OPML are under **Podcasts > Backup and Transfer**.
- **Unfollow This Podcast...** is on the Podcasts menu.

The menus you open with **Shift+F10** put the commands you use most first. The
rest are under **More Actions**, in short submenus. Ctrl+1 to Ctrl+9 and your
Quick Actions order work as before. To have one long list instead, turn on **Full
context menus** in Customize Interface Profiles.

Alt+G and Alt+F used to reach two things in the main window. **Add to Favorites**
is now Alt+D, and **Remove from Favorites** is Alt+M. Now playing has no letter;
press Ctrl+T to hear it.

The user guide has a table, "Where did it go?", for every row that moved.

### Your own profiles

**View > Customize Interface Profiles...** (**Ctrl+Shift+F6**) changes a
profile or makes a new one. Choose a profile, then an action:

- Show or hide parts of the menus and the main buttons.
- Duplicate it under a new name.
- Copy the settings of another profile into it.
- Reset Simple, Standard or Advanced to how it came.
- Rename or remove a profile you made.

The order of your places, your columns, your pinned commands and the place
Cast opens on belong to the profile you are in. The same two windows also open
from Preferences (Ctrl+,), under **Interface**.

### Customize Features now shortens every menu

**View > Customize Features...** (**Ctrl+Alt+C**) switches off what you never
use. In earlier versions many rows stayed behind, above all on the menus you
open with Shift+F10. Now a feature you switch off leaves the menu bar, the
Shift+F10 menus, Quick Actions, the places and Go To together.

Two ready-made sets do it in one step. Choose one in **Profile** (Alt+P), then
press **OK**:

- **Just Listen** keeps the Inbox, Play Queue, Downloads, Continue Listening,
  Now Playing, the sleep timer, speed, skipping, notes and bookmarks, Find,
  folders, Add Podcast and the status bar. It takes away the rest, including
  chapters, transcripts, playlists, sharing, backups, tutorials, the Command
  Palette and AI.
- **Earshot-like** keeps all of that, and also Personal Audio, chapters,
  transcripts, Lineups, filters, schedules, sound settings, backups and the
  Command Palette. It takes away playlists, sharing, Scribe for Documents,
  statistics, Global Hotkeys, tutorials and AI, among others.
- **Everything** brings every row back.

Here is how many rows each set has in the Advanced profile, with every submenu
counted:

| Set | Menu bar | On an episode | On a podcast |
| --- | --- | --- | --- |
| Everything | 270 | 58 | 55 |
| Earshot-like | 201 | 48 | 45 |
| Just Listen | 158 | 39 | 41 |

What to expect:

- **Gone means off. Dimmed means not right now,** and Cast tells you why.
- **Nothing is lost.** Switch a feature back on and the same rows return to the
  same places, with the same keys.
- **You are never stuck.** Customize Features, Preferences, Bookmarks, undo,
  Quiet Hours and App Sounds always stay. So does anything you are still using,
  such as Clips once you have made one, or Feed Credentials on a podcast that
  is signed in.
- **Statistics really stops.** With it off, your listening is not counted. The
  numbers you already have are kept. Both ready-made sets switch it off.
- **Scribe for Documents** has a check box of its own, under Around the app.
- **You can still sign out of AI.** When the AI menu is hidden, signing out and
  the privacy agreement are on the Tools menu, under **AI Accounts and
  Privacy**.
- **Cast tells you when it can.** Outside the Inbox, press Space on an episode
  with the Play Queue off and you should hear "The Play Queue is off in Customize Features."

For some features the box removes the rows and the work carries on. Folders you
watch, Global Hotkeys and a folder you share in Carry My Place are three. Turn
those off in their own windows first. The user guide lists them all.

## The Inbox

### Check what you want, then queue it

Each episode in the Inbox now has a check box, in every profile. **Space checks or
unchecks it.** It no longer adds the episode to the Play Queue, so you can review
everything before anything moves.

1. Press **Ctrl+Shift+I** for the Inbox.
2. Arrow through it. Press Tab to read an episode's show notes.
3. Press **Space** on each one you want to hear.
4. Press **Shift+F10** and choose one of these:
   - **Add Checked to Play Queue** adds them and leaves the Inbox as it is.
   - **Add Checked to Play Queue and Clear the Rest...** also clears the other
     episodes. Cast asks first, with both numbers.
   - **Uncheck All** starts you over.
5. Press **Ctrl+Shift+Q** for the Play Queue.

Ctrl+Z takes back either one in a single step. Checks stay while you sort, filter
or visit another place, and are gone when you close Cast. To queue just one
episode, press **Ctrl+3** or choose **Add to Queue** on its menu. In every other
list, Space still adds to the Play Queue.

### Clear the Inbox

Press the Applications key on the Inbox place and choose **Clear Inbox...**. Cast
asks first, and warns you if something is checked but not queued. Cleared
episodes stay unplayed in their podcasts.

### Send every podcast to the Inbox

In **Preferences > The Inbox**, set **Which podcasts go to the Inbox** to **Every
podcast except the ones I leave out**. The Simple profile starts this way. To
leave one out, press Shift+F10 on it, open **More Actions > New Episodes**, and
choose **Keep This Podcast Out of the Inbox**. **Put Back in the Inbox** is in the
same place. When you follow a podcast, only its newest episode goes to the Inbox.

Leaving a podcast out now keeps its episodes out. In earlier versions some could
still show up.

### Settings for a quicker Inbox

These are in **Preferences > The Inbox**, and both start off:

- **Take an episode out of the Inbox when I add it to the Play Queue.** Episodes
  that Auto-Queue or a watched folder adds stay in the Inbox, so you don't lose
  one you have never looked at.
- **Go to the Play Queue after clearing the Inbox.**

### Open where you will use it

**Where to land on launch**, in Preferences, has a new choice: **Inbox, then Play
Queue (else Continue Listening, else Podcasts)**. Cast opens on the Inbox when
something is waiting, and on the Play Queue when nothing is. The Simple profile
starts this way.

## Listening

### Play one podcast in order

For a serial or a course, **Play in This Order** plays a podcast from the top
of its episode list to the bottom.

1. Put the episodes in the order you want, for example with **View > Sort
   Episodes > Oldest First**.
2. In the **Podcasts** place, select the podcast and press **Shift+F10**.
3. Open **More Actions**, then **Episodes**, and choose **Play in This
   Order**. You should hear how many episodes will play,
   and the name of the first.

It follows the sort, the filters and any order you made by hand. Episodes you
have played are included unless a filter leaves them out, so choose **View >
Show > Unplayed Only** first if you want only new ones. Each episode starts
from the place you left it.

Your Play Queue is not used and not changed. Cast stops after the last episode.
Playing something else ends the run, and Cast does not remember it after you
close it.

### Next Chapter finishes the last chapter

On the last chapter of an episode that is playing, **Next Chapter**
(**Ctrl+Alt+Right**) now finishes the episode. Cast marks it played and carries
on with whatever comes next. A podcast set to delete a download after you play
it does so as usual. While the episode is paused, nothing changes, and Cast
says "This is the last chapter."

### Play only the chapters you check

Want the news and the last interview, and nothing between? Check those two
chapters and Cast plays them.

1. Play or pause an episode you have downloaded.
2. Choose **Episode > Play Checked Chapters...** (**Ctrl+Alt+Shift+F5**).
3. Press Space on each chapter you want. Nothing is checked to start with. To
   leave out only a few, press **Check All** first, then Space on those.
4. Press **Finish Current Chapter** to hear the rest of this chapter and then
   the later checked ones. Press **Start Checked Chapters Now** to go straight
   to the first checked chapter.

Cast pauses at the end of the last checked chapter. It does not start the next
episode, and it does not mark this one played.

To go back to normal playback, open the window again and press **End Checked
Playback**. Moving to another position, pressing Stop or playing another
episode ends it too.

It needs a downloaded episode, stored on this computer, with chapter times.
Turn off Sound Enhancements first.

### Streaming on a slow connection

When an episode you are streaming runs dry, Cast now waits for more audio
before it carries on: 3 seconds, then 9, then 15 if it keeps happening. You
should hear longer stretches with fewer gaps. After a minute without a gap it
goes back to normal. There is nothing to turn on.

### Artwork for the episode

**About This Episode** (**Ctrl+Shift+A**) has a new **Artwork** tab when a
podcast publishes a picture. Choose **Show Artwork** to open it. The window
also shows the publisher's own description, or says there is none.

Cast fetches the picture only when you ask. It never fetches one from a
private address, and it does not send it to an AI.

## Working with several episodes

### Mark Episodes

Mark Episodes is a checklist. Use it to act on episodes that are not next to
each other.

1. In an episode list, press **Shift+F10**, open **More Actions**, then
   **Select**, and choose **Mark Episodes...**. It is in the Standard and
   Advanced profiles.
2. Arrow through the list and press Space to check an episode.
3. Type in **Filter episodes** (Alt+F) to shorten the list. Anything you
   checked stays checked, even when the filter hides it.
4. Choose an **Action**: select the episodes, add them to the Play Queue or a
   playlist, download them, copy their files, or mark them played or unplayed.
5. Press **Apply**. Cancel changes nothing.

**Check All Shown**, **Clear All** and **Invert Shown** change many rows at
once. **Checked episodes** lists what you have checked so far.

### Checklists for podcasts

Two other windows now use the same kind of list, where Space checks a row:
moving several podcasts to a folder, and choosing the podcasts for a smart
playlist.

## Transcripts

### Transcribe Episode

The command is now called **Transcribe Episode...** and it works on the
episode you are on, even while another one plays. It is on the Transcript
menu, on the episode's own menu and in the Now Playing window. The key is
still **Alt+Shift+T**.

- If the episode is not downloaded and its address is public, Cast offers to
  download it first. The answer starts on No.
- Nothing is transcribed until you have reviewed the options and started it.
- If this episode is already being transcribed, Cast opens Progress.
- If you already have a transcript, the row says **Transcribe Again...** and
  **Read Transcript...** (Alt+Shift+R) is beside it.

You can also transcribe an episode from the Play Queue, from search results
and from a podcast's preview, without following the podcast.

## Podcast Collections

### Follow a list of podcasts

Some publishers, libraries and radio networks share a list of podcasts as an
OPML file on the web. You can now follow the whole list in one step, and Cast
keeps it up to date. Following a list does not follow the podcasts in it.

1. Make sure you are in the Standard or Advanced profile.
2. Choose **Podcasts > Add From > Follow Podcast Collection...** and enter the list's
   public web address.
3. In the Podcasts place, arrow to **Collections** and press Right Arrow. Open
   the publisher, then any folder inside it.
4. Press Enter on a podcast to preview it. Nothing plays and nothing is
   followed until you say so.

### Search, refresh and see what is new

Press **Shift+F10** on **Collections** to refresh every list, search all of
them, or hear what a publisher has added or removed. On one publisher you can
rename it (F2), read its details, export its list, or stop following it
(Delete). If a list cannot be reached, Cast keeps the last good copy.

### Follow and play podcasts from a list

Podcasts you follow from a list go in **My Collection Podcasts**, separate
from your own library. **Follow All Podcasts...** lets you review up to 20 at
a time.

Open one and press **Download and Play** (Alt+P). Cast downloads the episode,
then plays it. These podcasts play from downloaded MP3 files only: they do not
stream, and Cast never downloads their episodes on its own. Closing the window
stops playback.

**Add to Collection Queue** (Alt+Q) lines up episodes you have downloaded. You
start each one yourself.

## Sharing

### Post what is playing to Mastodon

1. While an episode is in the player, press **Alt+Shift+X**, or choose
   **Episode > Share and Send > Post What's Playing to Mastodon...**.
2. A post opens, already written: the episode, the podcast and how far in you
   are. If the podcast has a public web page, its address is on the next line.
3. Change anything you like, then press **Post**.

Nothing is sent until you press Post, and Escape closes the window without
posting. Cast never adds the feed's own address, and it leaves out the web
page of a podcast you sign in to. The key is the same in QUILL Player and
Quill Radio, and all three use the Mastodon accounts you set up in QUILL.

The Simple profile hides this row and its key. There, press
**Ctrl+Shift+P** and type "Mastodon".

## Your place on more than one computer

### Carry My Place opens again

**Tools > Carry My Place Between Machines...** (**Ctrl+Alt+F10**) did not open
in 2.0.0 and 2.0.1, and could close Cast. It opens now. The places and
settings you had saved are not changed.

### Share your Collections too

The same window has two new check boxes. **Share the podcast lists I follow**
carries those lists, with your names for them. **Share my collection podcasts**
carries which podcasts you follow in My Collection Podcasts.
Both are off until you check them, and both work only when you press **Sync
Now**. Audio, listening places and the collection queue are never shared this
way.

If both computers changed the same list, Cast changes neither and tells you.
Check **Keep this computer's changes if devices disagree** to settle it at the
next Sync Now.

### Sync takes more care with your list

If you share the podcasts you follow, several things are safer.

- **Private feeds stay private.** Some paid podcasts hide your own key inside
  their address. Cast leaves an address that looks private out of the file your
  other devices read, and tells you once which podcast it left out. Your places
  in it still sync. If the podcast is really public, open Settings for This
  Podcast and check **Share this podcast's address, which looks private**.
- **Nothing disappears in bulk.** When another device says to unfollow more than
  five podcasts at once, Cast keeps them all. Choose **Sync Now** and a list
  opens. Check the ones to stop following, then choose **Unfollow Checked, Keep
  the Rest**. **Decide Later** changes nothing.
- **Folders match.** Rename, move or remove a folder on one device and the
  others follow. Removing a folder moves its podcasts up a level and never
  unfollows them.
- **A wrong clock or a damaged entry does less harm.** Cast does not trust dates
  in the future, and keeps a podcast when it cannot be sure it was unfollowed.
- **A new sync folder starts clean.** Old unfollows do not come with you.
- **Following again sticks.** Another device can no longer undo it by repeating
  your own earlier unfollow.
- **Earshot reads more of what Cast writes.** A long list of places, or a
  podcast set faster than 4 times, no longer gets in its way.

## Downloads and updates

### Interrupted downloads carry on

With some podcasts, a dropped connection used to start the download again from
the beginning. Cast now checks that the part it has still matches the file on
the server, and carries on from there. If the publisher has changed the
episode, it starts again.

### See and hear an update happen

When you choose **Install and restart now** after **Help > Check for
Updates...** (**Ctrl+Alt+U**), a small window named "Updating QUILL Cast" stays
open. It has a progress bar and says each step, at most every 30 seconds.

- **Cancel** is available only while it is safe to stop.
- **Close**, or Escape, hides the window. The update carries on.
- When it finishes, Cast opens and says "Updated to 2.1.0."
- If an update fails, Cast goes back to the version you had and tells you.

### A quieter first install from QuillVille

Installing Cast from QuillVille now runs without extra pages, adds a desktop
icon and leaves out the offline documents. To see every page of the installer,
turn on **Show Each Installer's Full Setup Window** in QuillVille's Options.

## Fixes

### Pinned Listening has gone

**Pinned Listening** is off the menus, because it was never finished. To come
back to a moment, use **Episode > Bookmarks > Bookmark This Moment**.

### AI menu commands keep working

Commands on the AI menu could stop answering after the menus were rebuilt, for
example after you changed a setting that shows or hides rows. They keep
working now.

### Closing Cast closes all of it

If you closed Cast from the taskbar while one of its windows was waiting for
an answer, it could keep running with no window. It now closes completely. The
same is true when an update or Windows closes it.

### JAWS and braille displays

A short message from Cast used to stay on a braille display until you pressed
a key. It now shows for the time you set for flash messages in JAWS, and then
the line you were reading comes back.

### A newer foundation

Cast is built on a newer version of the toolkit that draws its windows, menus
and lists (wxPython 4.4.0). You should notice no difference.

## Get QUILL Cast

Update from inside Cast with **Help > Check for Updates...** (Ctrl+Alt+U), or
download it from the [QUILL Cast page](https://www.quillforall.org/cast/). It
is free, and runs on 64-bit Windows 10 and Windows 11.

## Learn more

- **Help > User Guide** (Ctrl+Alt+D) explains every feature here in full.
- **Help > Tutorials** (Ctrl+Alt+F1) walks you through Cast step by step.
- **Help > News and Changes > What's New** (Ctrl+Shift+F1) is the short version of these notes.
- **Help > News and Changes > Changelog** (Alt+Shift+F12) lists the changes in every version.

Stuck, or found a problem? Choose **Help > Support > Get Help from Support...**
(Ctrl+Alt+F2), or write to support@community-access.org.
