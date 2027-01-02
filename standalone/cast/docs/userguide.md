# QUILL Cast User Guide

## Introduction

Welcome, and thank you for giving QUILL Cast a try.

Cast is a podcast player for people who listen with a screen reader. I am
blind, I use one every day, and I built Cast because I wanted a podcast app
that felt as if it had been made for me. Everything in it is a list you can
arrow through. Every row reads as a whole sentence, so one press of an arrow
key tells you what an episode is, which podcast it is from and whether you
have heard it. You can use the menus from the keyboard, and Cast tells you
how each thing you do turned out.

If you love podcasts, or would like to, and you find your way around Windows
with JAWS, NVDA or Narrator, Cast is for you. There is no account to make and
nothing to sign up for. You install it, open it, and start listening.

### What Cast does

Cast finds and follows podcasts by name, brings your list across from another
podcast app, and plays any episode with one key. It skips, changes speed, moves
by chapter and has a sleep timer. New episodes can wait for you in the Inbox,
and the Play Queue lines up what comes next.

You do not need all of it on day one. Chapter 1 gets you listening in about ten
minutes. The rest is there for when you are curious.

### How this guide is laid out

The chapters follow the order you are likely to want things.

1. **Chapter 1: Your first ten minutes.** A hand-held first session. You open
   Cast, follow a podcast, play an episode, pause and skip, and learn where to
   go next.
2. **Chapter 2: Finding your way around.** A walk around the one window: the
   Places list, the episode lists, Find, Go To, the status bar and the menus.
3. **Chapter 3: Sit back and listen.** Everything for the episode that is
   playing: skipping, chapters, speed, volume, show notes, bookmarks and the
   sleep timer.
4. **Chapter 4: Finding podcasts you will love.** Following a podcast by name
   or by its address, private feeds, bringing your list from another app, your
   own recordings, and keeping it all tidy in folders.
5. **Chapter 5: Keeping up without keeping watch.** How new episodes reach you
   through the Inbox and New Episodes, the Play Queue, downloads, playlists and
   notifications.
6. **Chapter 6: Making Cast yours.** Preferences, settings for one podcast,
   Quick Actions, changing keys, switching off what you never use, and AI (artificial intelligence) help.
7. **Chapter 7: Your podcasts, wherever you are.** Listening statistics,
   backups, moving to a new computer, and what Cast shares with QUILL and
   Quill Radio.
8. **Chapter 8: When you need a hand.** F1 help, finding a forgotten command,
   undo, tutorials, updates, support and answers to common snags.
9. **Chapter 9: QUILL Lineups.** Lists of episodes, and anything else Quill
   Radio plays, that fill themselves by rules you write and keep the order you
   choose. Shared with Quill Radio, and played through the Play Queue.

After the chapters comes the **Keyboard reference**: every key Cast comes
with, in small tables grouped by where you use them. Keep it handy for the
first few weeks.

Cast also has guided tutorials, short lessons you do with Cast open in front
of you, on Help > Tutorials (Ctrl+Alt+F1). Whenever a lesson covers the same
ground as part of this guide, I give you its name, so you can choose between
reading about something and being walked through it.

Now and then a short note from QUILLBee, QUILLVille's guide, is set apart as a
quote: a faster key, a word explained, or something worth knowing before it
catches you out. QUILLBert, the curious porcupine, wanders in once or twice
when he has found something. The guide reads perfectly well if you skip every
one of them, and you can meet the pair properly on the [Meet QUILLBert and
QUILLBee](https://www.quillforall.org/meet-quillbert-and-quillbee.html) page.

### Reading this guide with a screen reader

The guide is built from headings so you can move through it quickly. Each
chapter is a level 2 heading, and the main topics in a chapter are level 3
headings. When a topic has parts of its own, those parts sit one level deeper,
at level 4, and once or twice at level 5. In JAWS or NVDA, press 2 to move
from chapter to chapter, 3 to move between the main topics, and 4 to step
through the parts of a topic. Shift with any of those numbers goes back. To
see every heading at once, press Insert+F6 in JAWS or Insert+F7 in NVDA and
choose headings.

The notes from QUILLBee and QUILLBert are block quotes. In a web browser, Q
moves to the next one in JAWS and NVDA, and Shift+Q goes back, so they are as
easy to skip as they are to find.

Every chapter ends with a short section called Where to go next. It names the
tutorials that cover the chapter and the chapter to read after it.

Keys are written the way Cast writes them in its menus. Ctrl+Shift+I means
hold down Ctrl and Shift together and press I. A menu path such as Podcasts >
Add Podcast means open the Podcasts menu and choose Add Podcast.

When a section walks you through something, the steps are numbered. Follow
them with Cast open beside the guide and you will learn faster than by
reading alone. Alt+Tab moves you between the two.

You do not always need this guide to answer a question. Every window in Cast
answers **F1** with a short note on what that window is for and what the
control you are on does. When you wonder what a checkbox will change, F1 is
often the quickest answer.

## Chapter 1: Your first ten minutes

This chapter is your first session with Cast, and I will stay with you the
whole way. You will open Cast, follow a podcast, play one of its episodes,
pause it, skip around in it and turn the volume up. Put the kettle on. Ten
minutes is plenty.

### A few words before you start

A **podcast** is a show that publishes episodes, a bit like a radio programme
you can hear whenever you like. When you **follow** a podcast, Cast keeps an
eye on it for you and collects each new episode as it comes out. Following is
free, and you can unfollow any time.

Behind every podcast is a **feed**, a web address where the podcast lists its
episodes. You rarely need to know it, because Cast can find a podcast by its
name. It is handy to know the word if someone sends you one.

An episode you have not listened to yet is **unplayed**. Cast uses that word
everywhere, so you always know what is new to you.

### Choosing an edition and opening Cast

These instructions describe **QUILL Cast 2.1.0**. **Help > About QUILL Cast**
shows the version you have. Cast comes as a Setup program, which installs
it, and as a Portable ZIP file you extract and run.

1. For **Setup-Shared**, run Setup from the Windows account that will use
   Cast. It installs Cast and the shared QuillVille runtime for that account.
2. Choose **Full installation** for offline reading. **Compact installation**
   leaves out the bundled documents. With **Custom installation**, keep
   **Documentation** selected if you want the guide and release notes.
3. Setup offers **Create a desktop icon**; it starts unchecked, and an update
   keeps whatever you chose last time.
4. The last page has **Launch QUILL Cast now**, already checked, so QUILL
   Cast opens when you choose **Finish**. Uncheck it to open QUILL Cast from
   the Start menu later.

For a **Portable** ZIP, extract the entire archive into a new writable
folder. Open the extracted folder and run `QUILLCast.exe`. Keep its `data`
folder with the program. Before changing versions, close Cast and back up
the whole folder. Keep the original until you have checked your podcasts
and listening positions in the new copy. If Setup appears when you expected
a portable update, cancel it and check the edition.

If a book is missing from an installed copy, check which installation type
you chose. Run the matching Setup again with **Documentation** selected.
**Help > User Guide** (Ctrl+Alt+D), **Help > News and Changes > Release Notes** (Ctrl+Alt+R)
and **Help > News and Changes > What's New** (Ctrl+Shift+F1) open the bundled reading material.

### Opening Cast for the first time

On a new install, Cast greets you with one short window called **Welcome to
QUILL Cast**. It asks one question and then gets out of your way.

1. The welcome words are in a text box at the top. Arrow through them at your
   own pace, and read any line again whenever you like.
2. Press Tab to reach **Where would you like to land each time?** (Alt+W).
   This is the place Cast puts you each time it opens. Leave it on **What is
   new** if you are not sure: Cast then opens on your Inbox when something is
   waiting, otherwise on an episode you are part way through, and otherwise
   on your podcasts. You can change it later in Preferences.
3. Press **Add Your First Podcast** (Alt+A) to go straight to finding one,
   which the next section walks through. Or press **Done** (Enter) to start
   with an empty library.

**Skip** (Escape) leaves the welcome without changing anything. Skipping
counts as done, so it will not come back next time. If you already have
podcasts, from a backup or another QUILL app, Cast does not show it at all.

When the welcome closes with Done or Skip, your cursor is on Podcasts, and
Cast says once what fills it: "No podcasts yet. Add Podcast (Ctrl+N), in the
Podcasts menu, finds one by name or by its address, over the internet." Cast
says the same each time it opens on an empty place, until you follow your
first podcast.

The welcome also has a checkbox, **Show me a tip now and then** (Alt+T).
Leave it checked. The first time you reach somewhere new, such as the Play
Queue, Cast says one helpful sentence about it. Each tip is said once, ever.
It goes to your braille display as well as to speech, and it never takes your
focus or makes you press anything.

Everything the welcome does not cover is in the **Tutorials** (Help >
Tutorials, Ctrl+Alt+F1), short guided lessons you can take whenever you like.
The very first one, **The first hour**, walks the same path as this chapter,
one step at a time. Chapter 8, When you need a hand, has more on the
tutorials.

### Following your first podcast

Think of a podcast you have heard about. Perhaps a friend mentioned it, or you
heard it on the radio this morning. Let's add it.

1. Press **Ctrl+N** (Podcasts > Add Podcast). The Add Podcast window opens
   with your cursor in the **Podcast name** box.
2. Type a few words of the podcast's name and press Enter.
3. Cast tells you how many podcasts it found.
4. Press **Alt+R** to move to the **Results** list, and arrow through it.
5. When you hear the one you want, press **Alt+O** for **Follow**.

Cast says "Now following", the podcast's name and how many episodes it has.
Its episodes are fetched in a few seconds. Press Escape to close the Add
Podcast window when you have added all you want.

Not sure you have the right one? Plenty of podcasts share a name. Press Enter
on a result instead and Cast shows you a preview of the podcast and its recent
episodes before you decide. Chapter 4, Finding podcasts you will love, covers
the preview window and every other way to add a podcast, including by its feed
address.

#### Two quick ways to fill your library

If you would like more than one podcast to start with, here are two shortcuts.

**Follow ACB Media's podcasts.** Choose Podcasts > Add From > Follow ACB Media Podcasts
(**Ctrl+Alt+B**). ACB Media is the American Council of the Blind's (ACB) media
service. Cast follows its whole live directory in one step,
which gives you plenty to explore straight away.

**Bring your list from another app.** Most podcast apps can save the podcasts
you follow as an OPML (Outline Processor Markup Language) file. Save one from your old app, then in Cast press
Ctrl+N and choose **Import OPML...** (Alt+I) in the Add Podcast window. Pick
the file and press Import. Your folders come across too, and you can keep
listening while it works. Chapter 4 has the details.

Until you follow something, the Podcasts place (Ctrl+Shift+S) holds three
rows to get you started, and each does exactly what it says:

- **Add a Podcast by URL...** opens Add Podcast with the cursor in the feed
  address field, ready for an address you have copied.
- **Import Podcasts from OPML...** opens the file picker, so you can choose
  the list you saved from your old app.
- **Find a Podcast...** opens Add Podcast with the cursor in the search box.

Press Enter on any of them, or the Applications key for a menu that starts
with that row's own action. The rows go away by themselves as soon as you
follow your first podcast.

### Hearing an episode

Now for the good part.

1. Press **Ctrl+Shift+S** to go to **Podcasts**. This is your library, laid
   out as a tree with one row for each podcast you follow.
2. Arrow to the podcast you followed a moment ago.
3. Press **Enter**. Cast plays its next unplayed episode and tells you what it
   is playing.

If you have heard every episode already, Enter plays the most recent one and
says so.

Want a particular episode instead? Press **Right Arrow** on the podcast to
open it, arrow down through its episodes, newest first, and press Enter on the
one you want. Left Arrow takes you back up to the podcast. On an expanded
folder, Left Arrow collapses it and keeps focus on that row in the Podcasts
tree; it does not jump to Places.

Lose track of what is on? Press **Ctrl+T** from anywhere in Cast and it tells
you.

#### Pausing, skipping and volume

Let the episode play for a moment, then try each of these. The transport
shortcuts work in the main window unless the focused control needs a key for
text entry or arrow navigation. Text fields keep their editing keys; trees and
lists keep their arrow navigation.

1. Press **Ctrl+P** to pause. Press it again and the episode carries on from
   the same spot.
2. Press **Ctrl+Right** to skip forward 30 seconds. Press **Ctrl+Left** to
   skip back 15 seconds. Plain Left and Right stay with the list you are in;
   in the Now Playing window, they move through the episode while its slider
   has focus.
3. Press **Ctrl+Up** to make it louder and **Ctrl+Down** to make it quieter.
4. Press **Ctrl+.** (Ctrl+Period) to stop.

When you stop, Cast remembers where you were. Play that episode again and it
picks up where you left it, today or next month.

The buttons in the main window do the same jobs, if you prefer them. **Play**
(Alt+Y) says in its label which episode it will play. While something is
playing it becomes **Pause** or **Resume** (Alt+S), and **Stop** is Ctrl+.
from anywhere.

Chapter 3, Sit back and listen, has everything else for the episode that is
playing: chapters, speed, a sleep timer and more.

### Queueing up what comes next

Here is one more habit worth learning on day one. The **Play Queue** is your
listening list for later. When one episode finishes, the next one in the queue
plays.

1. In Podcasts, press Right Arrow on a podcast to open its episodes.
2. Arrow to an episode you would like to hear later.
3. Press **Space**. Cast says it has been added to the Play Queue.

Press **Ctrl+Shift+Q** to go to the Play Queue and hear what is lined up.
Chapter 5, Keeping up without keeping watch, shows how the Play Queue and the
Inbox can keep you supplied without you lifting a finger.

### Where everything lives

Press **Alt+L**. This is the **Places list**, the map of Cast. Each row is a
place, with a count beside it: Inbox, New Episodes, Continue Listening,
Favorites, Playlists, Personal Audio, Play Queue, Downloads, Notifications and
Podcasts.

Arrow down the list and the area beside it changes to match as you go; focus
stays in Places. Enter or Right Arrow updates the place without moving focus
out of this list. Press Tab to move into the content and Shift+Tab to return
to Places. Backspace
returns from an opened show or playlist to its place. Two places worth knowing
about today: the **Inbox** is where new episodes wait until you decide about
them, and **Continue Listening** holds anything you have started and not
finished.

The menus are across the top: Podcasts (Alt+P), Edit (Alt+I), View (Alt+V),
Go (Alt+G), Folder (Alt+F), Episode (Alt+E), Playback (Alt+B), Transcript
(Alt+T), Tools (Alt+O), AI (Alt+A), Window (Alt+W) and Help (Alt+H). The
Simple profile leaves out Folder and AI, and Standard leaves out AI. Every
menu item shows its key, so opening a menu is a gentle way to learn keys as
you go.

Chapter 2, Finding your way around, walks you through each place and the rest
of the window.

### Keys for your first day

These will carry you a long way.

| Key | What it does |
| --- | --- |
| Ctrl+N | Add a podcast |
| Enter | Play the selected podcast or episode |
| Ctrl+P | Pause or carry on |
| Ctrl+. | Stop |
| Ctrl+Right, Ctrl+Left | Skip forward 30 seconds or back 15 seconds |
| Ctrl+Up, Ctrl+Down | Volume up or down |
| Ctrl+T | Say what is playing |
| Space | Add the selected episode to the Play Queue. In the Inbox, check or uncheck it |
| Alt+L | Go to the Places list |
| Ctrl+F | Find a podcast or episode |
| Ctrl+G | Go To any place in Cast |
| F9 | Repeat the last thing Cast said |
| Ctrl+Z | Undo the last thing you did |
| Ctrl+, | Preferences |
| Ctrl+Alt+Shift+K | A sheet of every key |
| Ctrl+Alt+F1 | Guided tutorials |

If you like learning by doing, the tutorials on **Ctrl+Alt+F1** walk you
through Cast one lesson at a time, with Cast open in front of you. The
Keyboard reference at the end of this guide has every other key, grouped by
where you use them.

> **QUILLBee's shortcut:** One key isn't in the table, and it's the one to
> reach for when the others slip your mind. Press Ctrl+Shift+P for the Command
> Palette and type a word, like "sleep" or "queue". Each command it finds
> comes with its key, when it has one, so you learn the key while you use it.

### How Cast talks to you

Cast tells you how everything you do turned out. It speaks through your screen
reader and writes to your braille display at the same time. It only tells you
things your screen reader would not already say, such as a download finishing
or the result of a command, and it never moves your focus to do it.

Missed something? Press **F9** and Cast says it again.

> **A note from QUILLBee:** F9 only goes back one. If two things were said
> while you were busy elsewhere, press Shift+F9 for Activity instead. It lists
> everything Cast has told you this session, newest first, one sentence to a
> row.

When you add an episode to the queue, remove one from a place, or mark one as
played, Cast plays a short sound as well as saying what happened. Once you
know the sounds, you may prefer just the sound, or just the words. Choose in
Preferences (Ctrl+,), in the **Telling you** section, under **When a one-key
action works**. If something does not work, Cast always says so in words.

Braille settings are shared by the whole QUILL family. If you also use QUILL,
set them once there under Preferences > Accessibility and Cast follows along.

### When you press the wrong thing

We all do it. Any question that would delete something starts on **No**, so
pressing Enter too soon loses nothing. To say Yes, arrow to it first.

If something goes anyway, press **Ctrl+Z** (Edit > Undo Last Action). It
brings back the last podcast you unfollowed, the last episode you removed or
the last thing you marked, and tells you what it restored. When an action can
be undone, Cast ends its message with "Ctrl+Z undoes this."

### Listening with the window out of the way

Cast keeps playing when you put it away, so you can get on with your email
while the episode carries on.

1. Press **Ctrl+W** (Podcasts > Send to Tray).
2. Cast says "QUILL Cast is still running in the system tray."
3. To bring it back, double-click the Cast icon in the notification area,
   or choose Show from its menu.

The tray icon also has a menu. Open it with the Applications key or Shift+F10
and you will find playback controls, Show and Exit.

To choose what closing the window does, open Preferences (**Ctrl+,**) and pick
**The window** in the Section list. Closing can exit Cast, send it to the
tray, or ask you each time.

If you choose to be asked, closing the window brings up a small question
called **Closing QUILL Cast**. Press **Exit** to close Cast, or **Minimize to
Tray** (Alt+M) to keep listening with the window out of the way. Check **Don't
ask me again** (Alt+D) and Cast remembers your answer. Cancel, or Escape,
leaves everything as it was.

One more choice sits beside it: **Alt+F4 minimizes to the system tray**. With
it checked, Alt+F4 tucks Cast into the tray, still playing, instead of closing
it.

If your keyboard has media keys, Play/Pause, Stop, Next Track and Previous
Track control Cast from any program, even while it is in the tray. Next and
Previous move by chapter.

There is one more key that works from anywhere: **Ctrl+Alt+Shift+F12** shows
or hides Cast, whatever window you are in. Press it while Cast is showing and
Cast tells you it is hidden in the tray. Press it again and Cast comes back
with focus and tells you it is shown. The episode keeps playing either way.
If another program already uses that key, Cast leaves it alone, and the tray
icon still works.

### Opening Cast next time

Cast opens where something is waiting for you. If new episodes have arrived,
it opens on the Inbox. Otherwise, if you are partway through an episode, it
opens on Continue Listening. Otherwise it opens on Podcasts. In the Simple
profile it tries the Play Queue before Continue Listening.

Would you like Cast to carry on playing the moment it opens? Choose Tools >
Resume Last Episode on Launch (**Ctrl+Alt+Shift+L**) once. From then on,
opening Cast picks up exactly where you left off.

### Cast, QUILL and Quill Radio share your podcasts

If you use QUILL or Quill Radio too, they share your podcasts with Cast.
Follow a podcast in Cast and QUILL has it as well. Your Play Queue, your place
in each episode, your notes and your downloads are one set across all three.
Start an episode in Cast and any station playing in Quill Radio stops, so you
never hear two things at once.

Uninstalling Cast never deletes your podcasts. They will be waiting if you
come back. Chapter 7, Your podcasts, wherever you are, has more on what the
apps share.

### Where to go next

The few keys in this chapter will carry you through most days.

To go over it again with Cast keeping you company, Help >
Tutorials has a lesson called **The first hour**. It follows the same steps
and moves you on as you do each one.

When you are ready, Chapter 2, Finding your way around, takes you for a walk
around the window. If you would rather get a few more podcasts in first, skip
ahead to Chapter 4, Finding podcasts you will love.

## Chapter 2: Finding your way around

You have a podcast playing, and now you want to know where everything else
lives. This chapter is a walk around QUILL Cast with me beside you. Everything
in Cast happens in one window, so once you know the shape of that window,
there is nothing hidden behind another door.

We will go through the window from top to bottom, step in and out of the
places where your episodes live, find an episode by typing a word or two, and
try the shortcuts that jump straight to where you want to be. Have Cast open
while you read, and try each thing as we meet it.

### A walk from top to bottom

Think of the main window as a short column of things, one under the other.
Tab moves you down the column and Shift+Tab moves you back up. Try it now:
press Tab a few times and listen to what you meet.

1. **Now playing**. A line naming the episode that is playing, its
   podcast, and how far in you are. Cast never reads it out on its own, so it
   stays out of your way. Come here when you want to hear a title again or
   spell a name letter by letter. **Ctrl+T** says the same thing from
   anywhere in Cast.
2. **Find** (Ctrl+F from anywhere). Type here to find anything in
   your library. There is a section on it below.
3. **Places** (Alt+L). The map of Cast: the Inbox, the Play Queue, your
   podcasts and the rest.
4. **The place you are in.** Whatever the selected place holds, usually a
   list of episodes.
5. **Show notes** (Alt+N). The notes for the episode under your cursor. They
   sit one Tab after the list, so you can check what an episode is about
   before you play it. Chapter 3, Sit back and listen, shows you how to read
   them.
6. **The buttons.** Each one says in its label what it will act on, so you
   always know what you are about to press.
   - **Play** and the name of the selected episode (Alt+Y). While something
     plays it becomes **Pause**, and while paused it becomes **Resume**
     (Alt+S).
   - **Stop**, which is also Ctrl+. from anywhere.
   - **Add to Favorites** (Alt+D), for the podcast that is playing. If it is
     already a favorite, the button says **Remove from Favorites** (Alt+M). The
     Simple profile leaves this button out.
   - **Unfollow** and the selected podcast's name (Alt+U). Cast asks first,
     and Ctrl+Z brings the podcast back if you change your mind.
   - **Add Podcast**, which is also Ctrl+N from anywhere.

Now playing, Stop and Add Podcast have no Alt letter of their own. Ctrl+T says
what is playing, and the other two have the keys above.

The **status bar** runs along the very bottom. Tab skips it on purpose, so it
never slows down your trip through the window. F6 takes you in and out, and
there is a section on it below.

When you open Cast and new episodes arrived while it was closed, it greets you
with one sentence, something like "Since yesterday: 4 new episodes from 3
podcasts. They are in the Inbox." It is a nice way to start the day.

### The Places list

Your episodes are sorted into **places**. A place is a list with a purpose:
the Inbox holds new episodes waiting for you, the Play Queue holds what you
want to hear next, Downloads holds what is saved on this computer, and so on.
The Places list is how you move between them. Each place has a count beside
it, so you can hear at a glance how much is waiting.

Here is every place, in the order Cast starts with, and the key that takes you
straight there from anywhere in the window.

| Place | What it holds | Key |
|---|---|---|
| Inbox | New episodes waiting for you to decide about them | Ctrl+Shift+I |
| New Episodes | Every unplayed episode | Ctrl+Shift+F |
| Continue Listening | Episodes you stopped partway through | Ctrl+Shift+L |
| Favorites | Your favorite podcasts | Alt+Shift+V |
| Playlists | Your playlists | Alt+Shift+Y |
| Personal Audio | Your own recordings and audiobooks | Ctrl+Shift+U |
| Play Queue | What plays next, in order | Ctrl+Shift+Q |
| Recently Expired | Episodes that waited in the queue too long (hidden until you show it) | Ctrl+Shift+X |
| Downloads | Episodes kept on this computer | Ctrl+D |
| Notifications | What Cast has told you, newest first | Ctrl+Shift+N |
| Podcasts | Your folders and podcasts, as a tree | Ctrl+Shift+S |

Every one of these is also on the **Go** menu (Alt+G), so you never have to
remember the keys. In the Simple profile, Places and the Go menu list six of
them: Podcasts, Inbox, New Episodes, Continue Listening, Play Queue and
Downloads.

To wander between places:

1. Press **Alt+L** to go to the Places list.
2. Arrow up and down. The list beside it changes as you go, so you can peek
   into a place without going in.
3. Press **Enter** or **Right Arrow** to update that place without leaving
   the Places list. Press **Tab** to move into its content.
4. Press **Shift+Tab** to return to Places. Up or Left at the first content
   row does not jump into another control. **Backspace** returns from an
   opened podcast or playlist to its containing place.

Walk into an empty place and Cast tells you, once, what fills it. In an empty
Play Queue you hear "The queue is empty. Space on an episode adds it. In the
Inbox, check episodes with Space, then choose Add Checked to Play Queue."

A large place may say **loading...** for a moment while Cast gathers its
rows. If you choose another place before it finishes, Cast stays where you
went, and it never takes your focus back when the rows arrive.

**Ctrl+F5** checks every podcast. While the feeds answer, an open podcast
keeps your selected episode as new rows arrive. When you move a podcast to
another folder, Cast leaves you on the next podcast where it came from, or on
the one before it if there is no next one.

#### Making the Places list your own

The list starts in the order most people find useful. You are not most people.
If you live in the Play Queue and rarely open the Inbox, put the Play Queue at
the top. Go to the Places list, arrow to a place, and then:

- **Alt+Up** and **Alt+Down** move it one place. **Alt+Shift+Up** and
  **Alt+Shift+Down** still work. Cast gives the new position once.
- **Delete** hides a place you never use. Its key still works, and Ctrl+Z
  brings it back straight away.
- **F2** gives it your own name. Call the Inbox "Morning pile" if you like.
  Cast remembers.
- **The Applications key** (or Shift+F10) opens a menu of what the whole place
  can do, such as Clear Entire Queue in the Play Queue or Clear Inbox in the
  Inbox. From the Standard profile up, the same menu has **Rename This
  Place...**, **Hide This Place** and **Places...** for the whole list at once.
  **More Actions** holds **Arrange**, for moving one place, and, in Advanced,
  **Choose Columns...**, which Chapter 6, Making Cast yours, explains.

To rearrange everything in one go, choose **Go > Places** (Ctrl+Shift+G).
You can move, hide, show and rename places there, and **Reset to Default**
puts it all back the way it came. This is also where you show Recently Expired
if you want it.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Places**. It also takes you into the status bar and Go To.

### Lists of episodes

Most places hold episodes: the Inbox, New Episodes, Continue Listening,
Personal Audio, the Play Queue, Recently Expired and Downloads. They all work
the same way, so learn one and you know them all. Each row reads as the title,
the podcast, the length and the status.

Arrow to an episode, then:

- **Enter** plays it.
- **Space** adds it to the end of the Play Queue. In the Inbox, Space checks or
  unchecks the episode instead, and nothing moves until you say so. "The Inbox",
  in Chapter 5, shows you how.
- **Delete** takes it out of this place only. It stays in your library.
- **F2** gives the episode a name of your own, handy when a podcast calls
  every episode "Episode". Your name sticks, even after Cast checks the
  podcast again. Clear it and the podcast's own title comes back. You can
  rename a podcast the same way.
- **Shift+F10** or the Applications key opens everything else you can do with
  it: play next, download, mark as played, read the show notes, look at its
  chapters, share it and more.
- **Ctrl+1** to **Ctrl+9** run your Quick Actions. Enter is really Quick
  Action 1, which is Play until you change it. Chapter 6, Making Cast yours,
  shows you how.

Delete always does the sensible thing for the place you are in, and Cast says
what it did. In the Play Queue it takes the episode out of the queue. In
Downloads it deletes the saved file, and you can still stream the episode. In
Continue Listening it forgets your place, so the episode starts from the top
next time. In the Inbox it clears the episode out of the Inbox, and it is
still unplayed in its podcast.

Two choices on the View menu change what every list shows:

- **View > Show** narrows every list at once: All Episodes, Unplayed Only,
  Started Only, Downloaded Only or Played Only. Choose Unplayed Only and every
  list hides what you have already heard.
- **View > Sort Episodes** puts them in the order you like: newest first,
  oldest first, by title, or by length with **Longest First** and **Shortest
  First**. Shortest First is a good way to find something that fits a short
  walk.

#### When new episodes arrive while you are in a list

Cast keeps working while you read a list. It checks your podcasts, finishes
downloads, and takes the next episode off the Play Queue when one ends. None
of that moves you. The episode you are on stays selected, and it stays on the
same line of the screen, even when new rows arrive above it or another row
goes. Your keyboard stays where it was too, so if you are in the search box or
the Places list, a refresh does not pull you back to the episodes.

New episodes wait for you to reach them. Cast says how many arrived once, for
example "3 new episodes in The Daily." If a check finds nothing new, Cast says
nothing.

This holds in every list of episodes, the Play Queue and Continue Listening
included, and in the Podcasts tree. When an episode ends and the next one
leaves the front of the queue, the episode you had selected in the Play Queue
is still the one selected, so Delete takes out the episode you chose.

#### Working with several episodes at once

Sorting a busy Inbox one episode at a time gets old fast. In any episode list,
the Play Queue included, you can select several and act on them together.

1. Go to the list, for example the Inbox (Ctrl+Shift+I).
2. Select the episodes you want:
   - **Shift+Up** or **Shift+Down** extends the selection.
   - **Ctrl+Space** adds or removes the episode under the cursor.
   - **Ctrl+A** selects the whole list, and Cast says how many that is.
   - **Alt+Shift+I** inverts the selection: what was selected is not, and
     what was not is.
   Cast counts as you go.
3. Press **Shift+F10**. The menu opens with actions for the whole selection:
   add them to the queue, download them, mark them played or unplayed, add
   them to a playlist, remove their downloaded copies, or file them to an
   Inbox folder. **Select All** and **Invert Selection** are on the same menu.
   Commands that work on only one episode leave it. In the Simple profile the
   playlist, copying and folder rows are left out.
4. Choose one. Cast tells you how many it did.

> **QUILLBee's tip:** Catching up on a podcast with 400 old episodes and only
> three worth keeping? Press Ctrl+A, then Ctrl+Space on the three to keep,
> then Alt+Shift+I. Now only the other 397 are selected, ready for **Mark
> 397 Episodes as Played**.

Removing downloaded copies deletes only the files. The episodes stay in your
library with your place in each, ready to download again whenever you like.

#### Hiding an episode

Some episodes you never want to see again: a trailer, a rerun, or one the
publisher has taken down, so it can no longer play or download. **Hide
Episode** takes it out of its podcast's list without deleting anything.

1. Go to the episode in any list, or in the library tree under its podcast.
2. Press **Ctrl+Delete**, or press Shift+F10, open More
   Actions and choose **Hide Episode**.
   With several episodes selected, Ctrl+Delete hides them all.
3. Cast says what it did, such as "Trailer is hidden. Show Hidden Episodes,
   on The Daily's menu, brings it back."

A hidden episode leaves every list and every count. It no longer counts as
unplayed, so the number beside its podcast goes down, and it never comes up
in New Episodes, the Inbox or a smart playlist. If it was in the Play Queue,
it leaves the queue, and a download waiting or running for it is cancelled;
Cast tells you both. Press **Ctrl+Z** straight away to put it back, in the
queue too. A cancelled download is not restarted. Ctrl+Delete never does
anything in a text box, where it still deletes a word.

To bring hidden episodes back later, press Shift+F10 on the podcast and
choose **Show Hidden Episodes...**. With one hidden, it comes straight back.
With several, a short list opens: the first row brings back all of them, and
each row after it brings back one. The command is dimmed while nothing of
that podcast is hidden, and the menu says so.

#### The menu on a row

Shift+F10, the Applications key or a right-click opens a menu for whatever
row you are on, and it offers the same commands wherever that row is: in a
list, in a place such as Continue Listening, or in the library tree. The
commands you use most come first. **More Actions** is last, and holds the rest
in short submenus. That is the same in every profile; a bigger profile puts
more inside.

- **On an episode**: Play, Play Next, Add to Queue, Download Episode, Mark as
  Played, View Show Notes, Chapter List, Transcribe Episode and Go to Podcast.
  Once an episode has a transcript, **Read Transcript** takes the place of
  Transcribe Episode, which moves to More Actions. More Actions also has Episode
  Notes, Rename, Hide Episode, Start from the Beginning, and submenus named
  Playback, Queue and Downloads, Add To, Transcript, Files and Links, Select
  and Filter.
- **On a podcast**: Open Its Episodes, Play Next Episode, Refresh Feed, Mark All
  as Played, Download All Episodes, Add to Favorites, Settings for This Podcast
  and Unfollow. More Actions has Playback Speed, Rename, and submenus named New
  Episodes, Episodes, Folders and Lineups, Files and Links, and Feed.
- **On a folder**: Play All Unplayed, Add All to Queue, Add Podcast, New Folder,
  Rename Folder and Delete Folder.
- **On a place**: the place's own commands first, then Copy All Files.

**Arrange** is in More Actions too, from the Standard profile up. If you have
put your Quick Actions in an order of your own, the everyday commands follow it,
and Ctrl+1 to Ctrl+9 run them in that order.

A command that cannot run yet is dimmed rather than missing, so the menu
keeps its shape; your screen reader calls it unavailable, and the status bar
says why. Its key still answers with the reason: Alt+Shift+F on an episode
that is not downloaded says "Trailer is not downloaded, so there is no file
to copy. Download it first." Every row in one menu has its own underlined
letter.

### Favorites, Playlists, Notifications and Podcasts

Four places hold something other than a plain list of episodes.

**Favorites** lists the podcasts you love most. Press Enter on one and its
episodes open right there in the same list, on the episode you last had
selected in that podcast (see "Where you were in each podcast" below).
Backspace takes you back to your favorites. Delete takes a podcast out of Favorites, and you still follow it.
To add a favorite, play one of its episodes and press Add to Favorites
(Alt+D), or press Alt+Shift+G on the podcast. Favorites start in the Standard
profile. In Simple nothing about favorites shows on any menu, and the ones you
have are kept for when you choose a bigger profile.

#### Where you were in each podcast

Cast remembers which episode you last had selected in each podcast, and when
you open that podcast again -- later today, or after closing Cast -- the cursor
is back on it. It knows the episode by who it is, not by its row, so new
episodes arriving at the top, a different sort, **View > Show** and a refresh
do not lose your place. If the episode has gone from the feed, you land on the
one published closest to it.

For example: you are working through a history podcast from the beginning and
stop on episode 41. Next week four new episodes have arrived. Open the
podcast from Favorites and the cursor is on episode 41, not on the newest.

Only a podcast's own list moves its place. New Episodes, the Inbox and the
Play Queue mix podcasts, and arrowing through them leaves each podcast's place
alone.

**Playlists** works the same way. Enter opens a playlist in place, Backspace
comes back. Chapter 5, Keeping up without keeping watch, shows how to make
your own.

**Notifications** keeps what Cast has told you, newest first, so a message you
missed is still there. Enter takes you to whatever the notice was about.
When some are unread, **Help > Messages and Progress > Notifications...** says how many, such as
"Notifications (3 new)...". Chapter 5 has more on it.

**Podcasts** is your whole library as a tree, with folders at the top and
podcasts inside them. Try it now: press **Ctrl+Shift+S** and arrow down
through the podcasts you follow. In the tree:

- **Enter** on a podcast plays its next unplayed episode. This is the one I
  use every morning.
- **Right Arrow** opens a podcast to show its episodes, newest first. Left
  Arrow closes it again.
- **Delete** on a podcast unfollows it. Cast asks first, and Ctrl+Z brings it
  back. On a folder, Delete removes the folder and moves its podcasts out of
  it, so you never lose a podcast by deleting a folder.
- **F2** renames a folder.
- **Alt+Up** and **Alt+Down** move a podcast or folder into your own order.
- **Shift+F10** opens the menu for the row you are on. It is the same menu you
  get for a podcast or an episode in any list, described in "The menu on a row"
  above.

When your library grows, **View > Hide Caught-Up Podcasts** (Ctrl+Shift+H)
takes the podcasts with nothing unplayed out of the tree, so what is left is
what has something new for you. Chapter 4, Finding podcasts you will love,
shows how to make folders and file podcasts into them.

### Finding a podcast or episode

You half remember an episode about a ferry in Bristol, but not which podcast
it was on. Find will turn it up.

1. Press **Ctrl+F** from anywhere.
2. Type part of a podcast's name, an episode title, or something you wrote in
   one of your own notes. Try "bristol".
3. The list beside Places fills with matches. When you pause typing, Cast
   says how many it found: "14 matches for bristol."
4. Press **Down Arrow** to move into them. Each row says what it is, such as
   "The Daily, a podcast". Podcasts come first, then episodes, newest first,
   then your notes.
5. Press Enter to play, or Shift+F10 for everything else you can do.
6. Press **Escape** when you are done. Your library comes back with the
   cursor right where you left it.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Find**.

### The status bar

The status bar is a row of small readouts along the bottom of the window:
what is playing, mute, volume, speed, how many episodes are in the Queue, the
Inbox and Downloads, long work running in the background, unread
notifications, the sleep timer and the clock. It is a good place to check
everything at once.

The **Progress** cell says what is running in the background on this computer,
in any QuillVille app: a recording being transcribed, or a speech model
downloading, such as "Transcribing meeting, 42%, 6 minutes left". It is blank
when nothing is running. Enter opens the family's **Progress** window, where you
can stop, retry or reorder the work, and the cell's menu (Shift+F10) has
**Progress...** and **Say Progress**, which speaks it in full words. Both are in
the Help menu too, beside Activity, on the family's keys: **Ctrl+Shift+PageUp**
opens the window and **Ctrl+Shift+PageDown** says the progress.

Select a running job and choose **Pause** (Alt+P). It says **Pausing** until
the next break. When it says **Paused**, **Resume** (Alt+E) keeps your place.
A download may offer fewer actions. Tab to **Details** to read a failure
and what to try. Escape returns you to Cast while the job continues.

1. Press **F6** to step into it.
2. **Left Arrow** and **Right Arrow** move from cell to cell. Home and End go
   to the first and last.
3. Press **Enter** to use a cell. On the Queue cell, for example, it takes you
   to the Play Queue, and on the Speed cell it tells you the speed and whether
   it belongs to this podcast or to every podcast. **Shift+F10** opens a
   cell's own menu.
4. Press F6, Escape or Tab to step back out.

Prefer it gone? **View > Show Status Bar** (Ctrl+Shift+B) hides and shows it.

### Go To

The place keys are quick, but there are a lot of them. Go To is the one key
that reaches everything: a short numbered list of places, and the numbers
never move, so your fingers can learn them.

1. Press **Ctrl+G**.
2. A numbered list opens: Podcasts, Continue Listening, the Play Queue,
   Downloads, Bookmarks, Listening Statistics, Lineups, Add a Podcast and so
   on.
3. Press a number to go there, or Escape to stay where you were.

Press **Settings** inside Go To to choose which ten places are on the list
and in what order. Put the one you use most at number 1. Besides every place
in the Places list, you can add Lineups, Sound Enhancements, **Skip Settings** (which
opens Preferences at the Playing section), Quick Actions, **Episode Extras**
(About This Episode), Keyboard Shortcuts, the Keyboard Shortcuts Sheet,
Media Tools and the Places window. Each row also shows
the place's own key, so after a few weeks of Go To you will find you have
learned those too.

### The menus

The menu bar reads **Podcasts** (Alt+P), **Edit** (Alt+I), **View** (Alt+V),
**Go** (Alt+G), **Folder** (Alt+F), **Episode** (Alt+E), **Playback** (Alt+B),
**Transcript** (Alt+T), **Tools** (Alt+O), **AI** (Alt+A), **Window** (Alt+W)
and **Help** (Alt+H). Folder starts in the Standard profile, and AI in Advanced.
Every row shows its key, so a stroll through the menus on a quiet afternoon is a
fine way to learn Cast. Rows that belong together are in short submenus.

- **Podcasts** is your library. Refresh All Now (Ctrl+F5), Add Podcast (Ctrl+N)
  and Browse Podcasts are near the top. **Unfollow This Podcast...** works on the
  podcast you are on. **Add From** brings in podcasts other ways, **Backup and
  Transfer** saves and moves your library, and **Feed Tools** checks feeds.
  Settings for This Podcast (Ctrl+Alt+,), Preferences (Ctrl+,), Send to Tray
  (Ctrl+W) and Exit (Ctrl+Q) are further down.
- **Edit** has Undo Last Action (Ctrl+Z), the commands that copy and export
  files, and Dictate Here.
- **View** is how things look: Show, Sort Episodes, Sort Podcasts, **Arrange**,
  the status bar and, in Advanced, **Layout**. It also decides how much of Cast
  you see: **Interface Profiles...** (Ctrl+Alt+Shift+G) and **Customize
  Features...** (Ctrl+Alt+C).
- **Go** takes you places: Find, every place with its key, **Places...**
  (Ctrl+Shift+G) and **Lineups...** (Ctrl+U), which Chapter 9 is about.
- **Folder** makes, renames, deletes, plays and queues folders, moves podcasts
  into them, and looks after Inbox folders.
- **Episode** is about the episode itself: its chapters, **Bookmarks**,
  **Clips**, your notes, About This Episode, Now Playing and Keep This Episode.
  **Share and Send** posts an episode or passes it to another app.
- **Playback** is everything you press while listening: play, stop, **Volume**,
  skip, **Speed**, chapters, the queue run, **Sleep**, **Sound** and **Say**,
  which tells you where you are. Chapter 3, Sit back and listen, goes through it.
- **Transcript** makes, reads, saves or opens an episode's transcript.
- **Tools** holds **Downloads**, which pauses and resumes them all, and what you
  set up now and then, such as Quiet Hours, Resume Last Episode on Launch,
  Listening Statistics and Carry My Place Between Machines. Advanced adds
  Watched Folders, Global Hotkeys, Quick Actions, your own commands and Quillins.
- **AI** has Ask, the AI help for **This Episode** and **My Podcasts**, Which AI
  Am I Using and Choose Your AI. Chapter 6 has a section on it.
- **Window** lists your open Cast windows. Ctrl+1 always takes you back to the
  main window, and Ctrl+2 selects Now Playing from the Window menu.
- **Help** has the Command Palette, the user guide and the tutorials, and
  submenus for keyboard help, news and changes, messages and progress, and
  support. Chapter 8, When you need a hand, covers it.

A folder command that needs a folder is dimmed until you are on one in the
Podcasts place, and its help says so.

#### Where did it go?

Cast 2.1.0 groups the menus so that no menu is a long walk. No command changed
its key. If you knew the menus in 2.0, here is where things went:

| It was in | It is now in |
| --- | --- |
| View: Find, every place, Places, Lineups | Go |
| View: Library and Inbox | Folder. Hide Caught-Up Podcasts is on View |
| View > Arrange: Place View Details, Place Columns, Place Row Speech, Speak in Column Order, saved layouts, What Have I Changed, context command pins | View > Layout |
| View > Arrange: Archive Podcast, Restore Archived Podcast | Podcasts |
| View: My Commands | Tools |
| Podcasts: New Folder, Move to Folder, Copy to Folder | Folder |
| Podcasts: Add Personal Audio, Follow ACB Media Podcasts, Add an Audiobook Collection, Follow Podcast Collection, Spotify | Podcasts > Add From |
| Podcasts: OPML, backups, family settings, exporting and clearing your data | Podcasts > Backup and Transfer |
| Podcasts: Feed Check, Review Feed Repairs, Podcast Index Credentials | Podcasts > Feed Tools |
| Podcasts: Choose Columns | View > Layout |
| Podcasts: Quick Actions | Tools |
| Episode: the bookmark rows | Episode > Bookmarks |
| Episode: Make Clip, Clips | Episode > Clips |
| Episode: posting, Auphonic, Scribe for Documents | Episode > Share and Send |
| Playback: Mute/Unmute, Volume Up, Volume Down | Playback > Volume |
| Playback: Stop After This Episode | Playback > Play Queue Run |
| Playback: Where Am I, Time Remaining, Say Current Episode | Playback > Say |
| The Downloads menu | Tools > Downloads |
| The Quillins menu | Tools |
| Tools: Export My Setup, Import My Setup | Podcasts > Backup and Transfer |
| Help: Keyboard Shortcuts, the Keyboard Shortcuts Sheet, Quick Key Card | Help > Keyboard Help |
| Help: What's New, Release Notes, Changelog, Family News | Help > News and Changes |
| Help: Notifications, Activity, Progress, Say Progress, Repeat Last Result | Help > Messages and Progress |
| Help: Get Help from Support, Recent Problems | Help > Support |
| Help: Media Tools, Get FFmpeg, Product Requirements, Redeem Unlock Code | Help > Advanced Help |
| A folder's own menu only: Rename Folder, Delete Folder, Play All Unplayed, Add All to Queue, Export This Folder as OPML | Folder, and still the folder's own menu |

Two letters in the main window changed, because Alt+G and Alt+F now open the Go
and Folder menus. Add to Favorites is Alt+D. Now playing has no letter; press
Ctrl+T to hear it.

The Command Palette (Ctrl+Shift+P) finds any command by name, wherever it
lives now.

A dimmed row is one that cannot run right now. Cast tells you why, so you know
what would make it work. Chapter 8 has more on that. A row that is not there at
all belongs to something you switched off, or to something your interface
profile hides.

### Interface Profiles

An interface profile decides how much of Cast you see: which menu rows, which
places and which buttons. Pick a small one while you are learning, and a bigger
one when you want more.

A profile is a view. Changing it never unfollows a podcast, deletes a download,
stops what is playing, or changes your sharing, privacy or AI settings.

There is one exception, and Cast tells you when it happens. The first time you
choose **Simple**, Cast sends new episodes of every podcast to the Inbox. It does
that only if you have never chosen an Inbox setting and have not marked any
podcast for the Inbox. Moving to another profile later does not change it back.
The setting is in Preferences, under **The Inbox**.

#### Change your profile

1. Choose **View > Interface Profiles...** (**Ctrl+Alt+Shift+G**).
2. Arrow through the list. Each row says what that profile is for.
3. Press Enter. The menus and places change at once, and Cast says the name of
   the profile.

Cast also offers this list once by itself. If you have used Cast before,
**Keep current experience** is the first row, and Escape chooses it. If you are
new, Escape chooses Simple.

#### Simple: just listen

**Who it is for:** you want to follow podcasts and listen. It is also a good
place to start with a screen reader, because there is much less to arrow past.

**What you get:**

- Six places: Podcasts, Inbox, New Episodes, Continue Listening, Play Queue and
  Downloads.
- Cast opens on the Inbox if anything is waiting there. If not, it opens on the
  Play Queue. If that is empty too, it opens on Continue Listening, or on
  Podcasts when nothing is part-heard.
- Everything on the Playback menu for listening: play, volume, skip, speed,
  chapters, the queue and the sleep timer.
- Chapter List, Play Checked Chapters, bookmarks, notes and Now Playing.
- Transcribe Episode, Read Transcript, and saving or opening a transcript.
- Add Podcast, Browse Podcasts, Unfollow This Podcast, Downloads, Preferences,
  the tutorials and the rest of Help.
- The chapter buttons and the Unfollow button in the main window.

**What is left out:** the Folder and AI menus, favorites, playlists, clips,
Lineups, arranging rows, copying files, backups and sharing. Any favorites and
folders you already have are kept, and come back in a bigger profile.

**A day in Simple**

1. Open Cast. New episodes are waiting in the Inbox, each with a check box.
2. Arrow through the list. Press Tab to read the show notes of the episode you
   are on, and Shift+Tab to come back.
3. Press Space to check each episode you want to hear. Nothing moves yet. Press
   Space again to uncheck one.
4. Press Shift+F10 and choose **Add Checked to Play Queue and Clear the
   Rest...**. Cast asks once, and says how many it will add and how many it will
   clear. Cleared episodes stay unplayed in their own podcasts.
5. Press **Ctrl+Shift+Q** for the Play Queue, and Enter to start listening.

To add the checked episodes and leave the others where they are, choose **Add
Checked to Play Queue** instead. The next time you open Cast with nothing new, it
goes straight to the Play Queue.

**Your podcasts and the Inbox.** To leave a podcast out of the Inbox, press
Shift+F10 on it, open More Actions, then New Episodes, and choose **Keep This
Podcast Out of the Inbox**. **Put Back in the Inbox** is in the same place. When
you follow a new podcast, only its newest episode goes to the Inbox. Later ones
arrive as they come out.

#### Standard: organize and discover

**Who it is for:** you follow enough podcasts to want folders, playlists and
Inbox folders.

**What it adds to Simple:**

- Every place: Favorites, Playlists, Personal Audio, Recently Expired and
  Notifications join the other six.
- The **Folder** menu, and folders on the menus you open with Shift+F10.
- The **Add to Favorites** button.
- **Arrange**, for moving, pinning and hiding rows.
- Backups, OPML, family settings, and exporting or importing your setup.
- Collections, audiobook collections and Personal Audio, under Podcasts > Add
  From.
- Clips, Keep This Episode, copying files, and posting what is playing to
  Mastodon.
- Episode Filters, podcast schedules, Lineups and Free Up Space.
- Sound Enhancements, and the audio output mode and device.
- Show Speakers and Rename Speakers on the Transcript menu.
- Listening Statistics and Carry My Place Between Machines.

**What is still left out:** the AI menu, Feed Tools, Choose Columns and saved
layouts, transcript timestamps, Quick Actions, your own commands, Quillins, Spotify, Follow ACB Media
Podcasts, Watched Folders, Global Hotkeys, Scribe for Documents, Auphonic,
posting to WordPress, exporting or clearing all your data, and Advanced Help.

#### Advanced: everything

**Who it is for:** you want every command on a menu, with its key.

Advanced shows every place and every row, including the ones this guide marks as
Advanced. It adds the **AI** menu, **View > Layout**, **Podcasts > Feed Tools**
and **Help > Advanced Help**.

Showing the AI menu does not turn AI help on. That is still a choice you make
in Preferences. While a profile hides the AI menu, signing out and the privacy
agreement are on the Tools menu, under **AI Accounts and Privacy**.

#### Keep current experience

This leaves the menus, places, columns and pinned commands you already had. It
is the one to choose if you have arranged Cast to suit you. You can come back
to it from the same list at any time. What you see is grouped under the 2.1.0
menus, because there is one set of menus.

If you chose Simple or Standard in an earlier version and did not change it, it
takes its new contents when you update. A profile you changed or made yourself
keeps every row it showed.

#### What happens to the keys

Most keys belong to a menu row. When a profile hides the row, its key does
nothing until the row is back. In Simple, for example, Ctrl+U does not open
Lineups.

The command itself is still there. Press **Ctrl+Shift+P** for the Command
Palette and type part of its name.

If you change a key in Keyboard Shortcuts while you are in Simple, Standard,
Advanced or a profile of your own, only a short list of Cast's own keys can be
changed, such as Browse Podcasts, Where Am I and Now Playing. The change
belongs to that profile. To change the keys every Quill app shares, switch to
**Keep current experience** first.

#### Get something back

If a command, place or button has gone:

- **For one use,** press Ctrl+Shift+P and type its name.
- **For everything,** press Ctrl+Alt+Shift+G and choose Advanced.
- **For one thing,** add it to your profile, as described next.
- **To undo your own changes** to Simple, Standard or Advanced, choose **Reset
  this level** in Customize Interface Profiles.

If it is still missing in Advanced, it is switched off in Customize Features.
"Turning features off" in Chapter 6 shows how to switch it back on.

#### Change a profile, or make your own

1. Choose **View > Customize Interface Profiles...** (**Ctrl+Shift+F6**).
2. Choose the profile.
3. Choose what to do:
   - **Switch to this profile.**
   - **Customize visible features.** A list of check boxes opens. Check what
     you want to see, clear what you do not, and press OK. **Standard menu
     items** and **Advanced menu items** are the rows that start in those
     profiles. **Transcript processing details** is the speaker and timestamp
     rows. **Full context menus** puts a Shift+F10 menu in one long list, without
     More Actions.
   - **Duplicate as a new profile.** Give the copy a name, then customize it.
   - **Copy settings from another profile.**
   - **Reset this level,** for Simple, Standard and Advanced. Cast asks first.
   - **Rename** or **Remove** a profile you made. Nothing else is deleted.

Both windows also open from Preferences (Ctrl+,), under **Interface**.

Cast remembers some things for each profile: the order of your places and which
are hidden, your columns, your pinned commands and the place Cast opens on.
Change them while you are in a profile, and they are there when you come back
to it. Layouts you save in View > Layout still work in every profile.

### Windows that stay open

Most of what Cast opens is a window of its own rather than a box you have to
finish with first: Add Podcast, Feed Check, Settings for This Podcast,
Episode Filters, Smart Playlist rules, Show Notes, the Transcript, Listening
Statistics, Year in Review, About This Episode, Sound Enhancements,
Notifications, Watched Folders and Lineups. They all work the same way:

- Each one has a menu bar, and is listed in the Window menu, so you can go
  back to your library and come back to it.
- Escape or Ctrl+W closes it, and you are back on the row or button you
  opened it from.
- Opening it again brings the same window to the front instead of a second
  copy. If you ask for it on a different podcast or episode, the same window
  shows that one instead.
- Most windows end in **OK**, which keeps your changes and closes, and
  **Cancel**. Where a window stays open so you can try something and adjust
  it, such as Podcast Settings, its buttons are **Save** (Ctrl+S) and
  **Close**. **Close** leaves without saving anything you have not
  saved.

The few that still ask a single question, such as Delete Folder or the Sleep
Timer, wait for your answer before you can go on, the way any dialog does.

> **QUILLBee's tip:** With three or four of these open, it's easy to lose
> track. The Window menu (Alt+W) lists every Cast window you have open, and
> from any of them, Ctrl+1 takes you back to the main window.

### Getting home

Wherever you are in the window, **Ctrl+Home** takes you back to the place
Cast opens on, with the cursor on its first row. It is the quickest way back
when you have wandered. In a text box, such as the show notes or Find,
Ctrl+Home keeps its usual job of moving to the top of the text.

### Where to go next

If you get lost in the window, Ctrl+Home takes you back to where Cast opens.

If you would like some practice, Help > Tutorials has two short lessons for
this chapter, **Places** and **Find**.

Next, Chapter 3, Sit back and listen, is all about the episode that is
playing. If you are more curious about sorting what arrives each morning,
Chapter 5, Keeping up without keeping watch, covers the Inbox and the Play
Queue.

## Chapter 3: Sit back and listen

This is the good part. You have an episode playing, and this chapter is about
everything you can do with it while it plays, without hunting for anything.

We will start with the everyday keys: pause, skip, change the volume and the
speed. Then we will move around an episode by its chapters, make a podcast
sound the way you like, and set a sleep timer. After that come the things
that make listening richer: the Now Playing window, the show notes and their
links, transcripts, bookmarks and your own notes. There is a lot here, so dip
in for whatever you need today and leave the rest for another evening.

Nearly everything here is on the **Playback** menu (Alt+B) or the
**Episode** menu (Alt+E), and nearly every row has its own key. Give it a few days and you will stop opening
the menu at all. Have something playing as you read, and try each key as you
meet it.

### Playing and pausing

Arrow to an episode in any list and press **Enter**. It plays, from where you
left off if you have heard some of it before.

Once it is playing, these keys work from anywhere in Cast:

1. **Ctrl+P** pauses. Press it again to carry on.
2. **Ctrl+Up** and **Ctrl+Down** turn the volume up and down. Cast says the
   new volume.
3. **Ctrl+Alt+M** (Playback > Volume > Mute/Unmute) mutes, and pressing it again brings
   the sound back.
4. **Ctrl+.** (Ctrl+Period) stops. Cast remembers your place, so next time the
   episode carries on where you left it.

If the episode is still loading, Play/Pause changes whether it will start
playing when it is ready. Pressing it again changes that choice back. Cast
reports a playback problem if the audio backend refuses a request; it does
not say that playback paused or resumed when it did not.

Lost track of what is on? Press **Ctrl+T** (Playback > Say > Say Current Episode)
from anywhere, and Cast tells you the episode, the chapter you are in and how
far in you are, for example "Podcasts: playing Thursday's episode, in Listener
mail, 16:44 of 58:00."

The buttons in the main window do the same jobs, if you prefer them: Play,
Pause or Resume (Alt+Y or Alt+S) and Stop. If you also use Quill Radio,
your hands already know these keys.

### Moving around in an episode

Someone is reading a long sponsor message, or you missed what the guest said a
moment ago. Skipping is the answer.

- **Ctrl+Right** skips forward 30 seconds.
- **Ctrl+Left** skips back 15 seconds.

Cast says where you landed. If you would like bigger or smaller jumps, open
Preferences (Ctrl+,), choose the **Playing** section, and change **Skip
forward by** and **Skip back by**. To change them for one podcast only, use
Settings for This Podcast (Ctrl+Alt+,) instead.

**Going to a time.** A friend says the good bit starts an hour and two minutes
in.

1. Press **Ctrl+Alt+J** (Playback > Go to Position).
2. Type 1:02:00. Typing 62:00 works too, and so does a number of seconds.
3. Press Enter. You are there.

**Going back.** Press **Alt+Left** (Playback > Back to Where I Was) to return to
where you were before the jump. Cast says the time, for example "Back to 25
minutes 10 seconds." Press it again to return to where you jumped to. Next
Chapter, Previous Chapter and choosing a chapter in the Now Playing window keep
the same place, and Alt+Left works in the Now Playing window too. Alt+Left is
the key QUILL and QUILL Lite use to go back after a jump. Starting another
episode forgets it.

**How much is left?** You are about to set off on a twenty-minute drive and
want to know whether this episode will fit. Press **Ctrl+Shift+T** (Playback > Say > Time Remaining). Cast says something like "12:04 of 31:50, 20 minutes left".
If you are listening faster than normal, it also tells you how long that
really takes, such as "13 minutes at 1.5 times", and if the sleep timer is
running it adds when it will stop. Nothing opens and nothing changes.

**Where am I?** Press **Ctrl+Shift+W** (Playback > Say > Where Am I?) to hear the
chapter first and then the whole episode, for example "Listener mail, 4
minutes 10 into the chapter, 2 minutes 20 left. 18 minutes 30 of 58 minutes,
39 minutes 30 left, 31 percent." The percentage is said only when Cast knows
the episode's length; it is rounded down, so it never says 100 percent before
the end. Press it twice quickly to copy that sentence instead. It
is the same key Quill Radio uses for Where Am I?, and it works in the Now
Playing window too, where the Now Playing menu also has Time Remaining.
If you used Cast 1: New Episodes moved from Ctrl+Shift+W to **Ctrl+Shift+F**.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Keys**. It covers these skips, going to a time, scanning forward and the
Winamp letters.

#### Skipping the intro and the outro

Some podcasts open with the same two minutes of music every week, or close
with a long list of credits. Cast can skip them for you, every time.

1. Select the podcast and press **Ctrl+Alt+,** for Settings for This Podcast.
2. Set **Skip the first** to how many seconds to skip at the start.
3. Set **Stop this far before the end** to how many seconds to leave off the
   end.
4. Press **Save** (Ctrl+S), then **Close**.

The intro skip only happens when an episode starts from the beginning, so
picking up halfway through never throws you past where you were. The outro skip
works the same gentle way: it only happens when you listen your way into the
last stretch. Pick up an episode you left during its credits, or move into
them yourself to catch a last sentence, and you hear the rest. An episode
shorter than the skip plays in full. When Cast stops early for the outro, it
treats the episode as finished and moves on to whatever comes next. The same two settings are in Preferences > Playing if you
want them for every podcast.

#### Scanning forward

Skipping in jumps is fine when you know how far to go. When you want to hear
where the ad break ends, scanning is better.

1. While an episode plays, open Now Playing (**Ctrl+Alt+2**) and hold down
   **Shift+Right**. Scanning works in the Now Playing window only.
2. Cast says "Scanning forward, 4 times speed", and the episode races along,
   still recognisable as speech.
3. Let go when you hear the part you want. Cast drops back to exactly the
   speed you were listening at and tells you what it is.

### Chapters

Many podcasts split their episodes into **chapters**: the news, the interview,
the listener questions. When an episode has them, you can hop straight from
one part to the next.

- **Ctrl+Alt+Right** goes to the next chapter.
- **Ctrl+Alt+Left** goes to the previous one. More than three seconds into a
  chapter, it goes back to the start of that chapter first, like a CD player;
  press it again to go to the one before. On the first chapter Cast says
  "This is the first chapter."

**On the last chapter, Ctrl+Alt+Right finishes the episode.** It is handy when
only the credits are left. Cast marks the episode played and carries on as it
does at the end of any episode. You should hear "Up next" and the next
episode's name, or "Finished" and the name of this one if nothing follows. If
the podcast is set to delete a download after you play it, that happens as
usual. While the episode is paused, nothing changes: Cast says "This is the
last chapter."

Cast says each chapter's name and its place as you arrive: "The interview,
chapter 3 of 7." A chapter Cast worked out for itself, from the transcript or
by listening for pauses, ends with "estimated", so you can tell it from one the
podcast published.

The main window has three chapter buttons of its own, in a row below the
playback buttons: **Previous Chapter**, **Next Chapter** and **Chapter
List...**. They work on the episode that is playing or paused, once its
chapters are ready. When there are none, the buttons are dimmed and Tab passes
them by, so they never slow you down.

The menu on an episode (Shift+F10 or the Applications key) has **Previous
Chapter** and **Next Chapter** too, and **Chapter List...** to look at that
episode's chapters. The two chapter moves act only on that same episode, while
it is playing or paused; on any other episode they are dimmed.

To see the whole list:

1. Start an episode, then choose **Episode > Chapter List...** (Ctrl+Alt+L) in
   the main window. To inspect another episode, select it and press
   **Shift+F10**, then choose **Chapter List...**. If you hear "This episode has no chapters",
   try another episode. If the commands are missing, check **Transcripts and
   chapters** in **View > Customize Features**.
2. The Chapter List opens as its own window and stays open while you listen.
   Each row says the chapter's name first, then where it starts, how long it
   is and its place: "Listener mail, 12:34, 6 minutes 30 seconds, 3 of 12".
   The chapter playing says "playing" and one you have listened past says
   "heard". The marks move as play goes on; your place in the list does not.
3. Arrow to one and press Enter to play from its start. Type a title to jump
   to it. Hold Shift or Ctrl to pick several chapters at once.
4. Press the Applications key (or Shift+F10) on a chapter for the things you
   can do with it: **Play** (from here, this chapter only, loop it, replay the
   last 30 seconds), **Skip** (skip it now, skip while playing, stop skipping,
   mark heard or not heard), **Share** (copy its title and time, copy the link
   at that time) and **Details**.

Cast finds chapters in several places: a list the podcast published (either
a chapters file or chapters written into the feed itself), marks inside the
episode's own file (MP3 or M4A, downloaded or still streaming), and timestamps
the podcast typed into its show notes. A chapter the publisher left without a
name is called "Untitled", so you never hear a made-up "Chapter 3". Some podcasts mark only a few highlights instead of a full list. Then
the list calls them **Moments this podcast marked**, so you know you are
looking at the best bits of the episode.

#### Play only the chapters you check

Choose the chapters you want, and Cast plays those and passes over the rest.

1. Play or pause an episode you have downloaded.
2. Choose **Episode > Play Checked Chapters...** (**Ctrl+Alt+Shift+F5**).
3. In the **Chapters** list, nothing is checked to start with. Arrow to each
   chapter you want and press Space. To leave out only a few, press **Check All**,
   then Space on those. **Invert Checks** swaps them all. The **Checked chapter
   count** says how many are checked.
4. Start it:
   - **Finish Current Chapter** plays the rest of the chapter you are in, even
     if it is not checked, and then the checked chapters after it. Checked
     chapters before this point are not played. It is there only while the
     episode is playing.
   - **Start Checked Chapters Now** goes straight to the first checked chapter.

If you start with nothing checked, Cast says "No chapters checked. Press Space on
each one you want to play." and goes back to the list.

Cast pauses at the end of the last checked chapter and says "Checked chapters
finished." It does not start the next episode, and it does not mark this one
played.

To stop early, open the window again and press **End Checked Playback**. Moving
to another position, pressing Stop or playing another episode ends it too.

If Cast says it cannot do this, check three things. The episode must be
downloaded to a drive on this computer, it must have chapter times, and Sound
Enhancements must be off.

To skip one chapter instead, or a chapter in every episode, see "Skipping a
chapter" below.

#### Keys for chapters and clips

| Shortcut | Command |
| --- | --- |
| Ctrl+Alt+L | Episode > Chapter List |
| Ctrl+Alt+Shift+F5 | Episode > Play Checked Chapters |
| Ctrl+Alt+Shift+M | Episode > Clips > Make Clip |
| Alt+Shift+C | Episode > Clips > Clips |

If you used Cast 1, two of these keys changed: Add Personal Audio is now
Alt+Shift+P, and Media Tools (an Advanced row) is Ctrl+Alt+Shift+F1.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Chapters, and skipping what you did not come for**.

#### Skipping a chapter

1. Start the episode and choose **Episode > Chapter List...**. Skipping
   works only for the episode that is playing.
2. Arrow to a chapter and press **Shift+F10** or the Applications key.
   Choose **Skip > Skip While Playing**. Cast says "Skipping" and the title.
   When playback reaches the chapter, Cast jumps past it.
3. Repeat the command to hear "No longer skipping" and the title. To clear
   all temporary marks, choose **Skip > Stop Skipping Any**. Cast says
   "No chapters are being skipped".

Changing episodes clears these marks. To leave the current chapter just
once, select the playing row and choose **Skip > Skip This Chapter Now**.

For a chapter that turns up in every episode, such as "Sponsor" or "Ad
break", tell the podcast once. In Settings for This Podcast (Ctrl+Alt+,),
under Playback, type the chapter names into **Skip chapters named**. From
then on Cast jumps over any chapter with that name in every episode of that
podcast. Nothing is removed from the episode.

#### Saving a chapter, and getting its words

The Chapter List can save the sound of a chapter and write down what is said in
it. Both are cut from the downloaded file, so download the episode first.

Press the Applications key on a chapter and open **Audio**.

- **Save as MP3** makes an MP3 file named for the podcast, the episode and the
  chapter, tagged the same way.
- **Save in the Original Format** copies the sound untouched, with no loss.
- **Join the Selected Chapters into One File** needs two or more chapters
  selected (Shift+Down Arrow). Cast asks where to put the file.

With several chapters selected, **Save as MP3** asks for a folder and writes one
file per chapter. Cast says each chapter as it is saved. Press Escape to stop.
If two chapters have the same name, or that name is already in the folder,
Cast adds a number such as (2). Files already in the folder stay intact.
A failed conversion leaves no partial audio file. Completed files stay saved.

Open **Transcript** to get a chapter's words. **Copy This Chapter's Transcript**
uses the chapter copy if present, then the corresponding part of the
episode transcript. **Make a Transcript of This Chapter** opens the recording
dialog for just that chapter. For model, privacy and output choices see
*Make a transcript of an episode or chapter* below.

#### Asking the AI about a chapter

When AI help is switched on (the AI menu), the Chapter List's menu gains
an **AI** submenu. It works only from what is said in a chapter, never from the
audio, and it sends nothing until you choose a verb.

- **Summarise the Selected Chapters** and **Summarise the Whole Episode** give
  a headed outline: the chapter's title and time, then a few sentences.
- **Ask About This Chapter** takes a question and answers from that chapter's
  words only. When the answer points at a time, Cast offers to play from it.
- **Suggest Titles for Untitled Chapters** proposes names. They are always
  marked as suggestions and nothing is renamed.

If a chapter has no transcript yet, Cast offers to make one, then asks you to
try again when it is ready. Answers are kept per episode and chapter, so asking
the same thing twice sends nothing the second time.

### Clips

A clip is a stretch of an episode you want to keep, share or quote. While an
episode plays in Now Playing:

- Press `[` to mark where the clip starts and `]` where it ends. Cast says
  "Clip start, 18:30", and for the end "Clip end, 19:15, clip 45 seconds". Press
  a key again to move that edge. These keys work on layouts where a bracket needs
  AltGr, and they are plain text in any text field.
- Press `\` to preview the clip: it plays exactly what saving will write, says
  "End of clip, 45 seconds" and puts you back where you were. Press `\` again
  to stop, or `Shift+\` to loop it.
- `Shift+[` and `Shift+]` play the first or last two seconds of the clip, to
  check an edge. `Alt+[` and `Alt+]` nudge an edge a tenth of a second
  earlier; add Shift for later.
- `Ctrl+[` and `Ctrl+]` open the Clip Editor on that edge. Return to the main window
  with Ctrl+1 and choose **Episode > Clips > Make Clip...** to use both marks.
  Without marks, Cast offers up to the last thirty seconds.

In the **Clip Editor**, Start and End take a typed time (`18:30`, `1:02:15`, or
`+45s` for "this long after the start"). With focus in one, Left and Right move
that edge a tenth of a second, Ctrl a second, Shift five seconds; Up and Down move
by a word when the episode has a transcript. Each move says what changed and plays
that edge, and warns when it cuts into a word. **S** snaps to the nearest pause and
**W** to the nearest word edge. Ctrl+Z and Ctrl+Y undo and redo, Enter saves, and
Escape asks before throwing changes away.

**Episode > Clips > Clips...** lists your clips, title first and then
the time and length. The Applications key offers: play, loop, edit, save as MP3 or
in the original format (with the podcast, episode and clip tagged in, and a short
fade at each end), copy the transcript, copy the quote with credit, copy the
link at that time, and delete. **All Clips** shows every clip from every episode.

When you save several clips to a folder, each clip uses its own episode's
file extension in the original format. Cast adds a number to repeated names
and keeps existing files. To replace a file, save a single clip and confirm
the replacement in the Save dialog.

#### Posting a clip to Mastodon

In the Clips window, choose **Post to Mastodon...** from the Applications key. The
episode must be downloaded: the clip is cut from the saved file, exactly as
Preview plays it, as an MP3.

Cast first checks the server's limits and, if the clip is too long, offers to
shorten it. It then opens the same post window the editors use, with the quote
and the link at that time already written, a **Content warning** field, and **Alt
text for the audio** filled with the clip's words (cut to the server's limit). Play the Clip
plays exactly the audio that will be attached. **Nothing is uploaded or posted
until you press Post**; Cast then says the post's address.

A Mastodon account you connected some time ago may need to sign in again
once before it can attach audio. Cast tells you so and offers two things:
open the account list to remove the account and add it back, or post the
words and a link to the episode with no audio.

#### When an episode has no chapters

Most episodes come without any chapters. Cast can work some out for you, in
the background, while you listen. It does this for downloaded episodes from
the start, and you will hear one short sentence when it has finished. You do
not need to wait for it or press anything.

Worked-out chapters say so in the list, and tell you how sure Cast is about
them, so you know they are Cast's best guess.

To choose how hard Cast tries:

1. Open Preferences (**Ctrl+,**).
2. In the **Section** list, choose **Chapters**.
3. Change **How long to spend looking**:
   - **Not long** uses only what Cast already has. Instant.
   - **A while**, the one Cast starts with, reads the episode's published
     transcript if there is one. A few seconds.
   - **As long as it takes** listens to the whole episode on your own
     computer, writes down what was said, and finds the sections from that.
     It takes minutes, works without the internet, and you can stop it any
     time.
4. Press **OK**.

When you ask Cast to listen for chapters, it first looks for words it
already has. If it needs to recognise speech, it tries Vosk, the small
local English model used only for chapters. If that model is unavailable,
Cast can use a shared recording model on this computer. It never uploads
audio to find chapters. Stopping a pass stops the search instead of
trying another engine.

Cast keeps the timing and speaker labels it receives so the transcript
can be searched and followed during playback. For dictating into a
search box, see "Dictating into a search box" in Chapter 4.

**Work out chapters**, in the same section, chooses whether Cast does this
never, only for downloaded episodes, or for every episode. The rest of the
Chapters section lets you choose where Cast looks:

- **Look for chapters in the show notes** reads the times the podcast typed
  into its notes. It costs nothing and is usually right.
- **Look for chapters in the transcript** uses a transcript when there is
  one.
- **Listen to the audio to find chapters** lets Cast write down what was said
  when nothing else worked. It is the slow one, so turn it off if you never
  want it.
- **Give worked-out chapters names** asks an AI to name the sections. It
  sends words only, never audio, and it stays off until you turn it on.
- **Say when a chapter scan finishes** gives you one sentence when Cast is
  done, and says nothing when it found nothing.
- **Chapter preview length** is how much Preview This Mark plays either side
  of a chapter.

Each of these can be set for one podcast in Settings for This Podcast, and
each has its own F1 help.

You can also ask for chapters on one episode, right now:

1. Arrow to a downloaded episode and press Shift+F10.
2. Choose **Analyse Chapters...**. Cast tells you how it is getting on while
   it works.
3. When it has finished, the **Review Chapters** window opens with the
   chapters it found.
4. Arrow to a chapter and press **Preview This Mark** (Alt+P) to hear a few
   seconds either side of it. **Stop Preview** (Alt+S) stops.
5. If a mark is in the wrong place, **Nudge Earlier** (Alt+E) and **Nudge
   Later** (Alt+L) move it a little, and **Set Time...** (Alt+T) moves it to a
   time you type. **Rename...** (Alt+N) gives it a better name, **Add Chapter
   Here...** (Alt+A) adds one, and **Delete Chapter** (Alt+D) removes one.
6. Press **Save Chapters** to keep them.

Both are in the Command Palette (Ctrl+Shift+P) for the episode that is
playing. **Analyse Chapters in This Episode** works them out and opens Review
Chapters, as above. **Find Chapters in This Episode** works them out and keeps
them straight away, for when you trust Cast's guess and just want to get on
with listening.

### Speeding up or slowing down

Some people talk slowly. Some podcasts are best at their natural pace. Cast
lets each podcast have its own speed.

1. Start an episode of the podcast you want to change.
2. Press **Ctrl+Shift+Up** to speed up or **Ctrl+Shift+Down** to slow down,
   anywhere from a quarter of normal speed up to five times.
3. Cast says the new speed and that it belongs to this podcast.
4. **Ctrl+Shift+0** (Playback > Speed > Reset Speed to Normal) puts it back to normal.

How far each press goes is your choice, and it is the same in every Quill app:
open Preferences (Ctrl+Comma) and press **Speed Steps...**. You can choose
quarter steps (0.25, the starting choice), **Fine speed steps (0.05)**, a step
of your own from 0.01 to 1, or a percentage of the current speed, so a press
feels the same at 1 times and at 8 times. If you used an earlier version of
Cast, it starts you on fine steps, the steps its keys have always moved by.

To type a speed, press **Ctrl+Alt+Shift+Up** (Playback > Speed > Set Speed...). Type a
number, such as 2.5, or a change to the speed you are at: **x2** or **double**,
**/2** or **half**, **+0.5** or **-0.25**, **+20%** or **-10%**. **150%** means
1.5 times. Cast says the speed it set, such as "Speed 3.6x for this podcast".
If it cannot read what you typed, it tells you why and leaves the speed alone.

The speed lists, such as the Speed choice in Now Playing, offer quarter steps
from 0.25 to 5. A speed you reached with the keys, such as 1.35, is listed last
as the current speed.

Five times is the fastest by default. To go faster, open Preferences and press
**Fastest Speed...**: any speed up to 100 times, and the voice keeps its pitch
all the way up. The speed lists then go on in whole numbers up to it.

Cast remembers the speed for that podcast. Your fast-talking news show can
stay at normal speed while the slow, rambling one runs at 1.8, and you never
have to change it again.

Press the same keys with nothing playing and you set the speed for every
podcast that does not have its own. Cast tells you which one you changed.

A speed set anywhere else, in Settings for This Podcast or the shared default
in Preferences, reaches the episode
playing as soon as you save it. When it cannot, because a scan is holding the
speed or an imported file has a speed of its own, Cast says so in the same
sentence: "The episode playing stays at 1x." It never says the speed is saved
while the old one goes on playing.

> **QUILLBee wants you to know:** If an episode plays at a speed you didn't
> expect, its podcast probably has a speed of its own. Press F6 to reach the
> status bar, arrow to the Speed cell and press Enter. Cast tells you the
> speed and what it belongs to. To have that podcast follow the shared speed
> again, open Settings for This Podcast (Ctrl+Alt+,) and press Use shared
> default for Playback speed.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Sleep and speed**. It does the sleep timer with you too.

#### Shortening the silences

Long pauses add up over an hour. Cast can shorten them, so an episode takes
less time without anyone sounding rushed.

The quickest way is **Ctrl+Shift+9** (Playback > Skip Silence) while an
episode plays. Cast says "Skip Silence on" and the pauses get shorter from
that moment. Press it again to turn it off.

You can also do it from Sound Enhancements:

1. While an episode plays, press **Ctrl+E** for Sound Enhancements.
2. Check **Smart Speed**.
3. Press **Apply** (Alt+Y). The episode carries on from the same spot.

Like speed, this belongs to the podcast that is playing, or to every podcast
when nothing is playing. You can also turn on **Shorten silences** in
Preferences > Playing for every podcast at once. Just below it, **How much
silence to shorten** chooses A little, A moderate amount, or As much as
possible. Even at its strongest, it never speeds anyone up. It only trims the
gaps.

### Making it sound right

Some podcasts need a little help before they sound good in your ears. Here is
how to shape the sound, lift a podcast that is always too quiet, and choose
where the sound goes.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Shape the sound**.

#### Sound Enhancements

Some podcasts are muddy, some are thin, and some swing from a whisper to a
roar. **Sound Enhancements** lets you shape the sound.

1. While an episode plays, press **Ctrl+E** (Playback > Sound > Sound Enhancements).
2. Choose a **Quick preset**: Flat, Bass Boost, Voice Clarity or Podcast.
   Voice Clarity is a good first try for a muddy recording.
3. If you want finer control, move the **Bass**, **Mid** and **Treble**
   sliders. Up is more, unless you chose the Windows keys in Slider Keys
   (see "Which way the arrow keys move a slider", below).
4. Check **Even Out Volume** to bring quiet and loud parts closer together.
   It is lovely for a laughing guest and a softly spoken host. How hard it
   works is **How much to even out the volume**, in Preferences > Playing or
   Settings for This Podcast: **Light** (the start), **Balanced**, or
   **Strong**, which brings a whisper nearly up to a shout for a car or a
   noisy kitchen. These are the same three levels as Earshot on the iPhone.
   You hear each change on the episode a moment after you make it, before
   you keep it: playback picks up at the same spot with the new sound.
5. Press **Apply** (Alt+Y) to keep it. The window stays open so you can try
   something else.
6. Press **Close**, Escape or Ctrl+W to go back where you were. A change you
   heard but did not apply is put back, and Cast says "Changes not applied
   were put back."

Sound Enhancements is a window of its own, so you can leave it open and go
back to your library while you listen. Press Ctrl+E again and it comes to
the front, showing the settings for whatever is playing now.

Like speed, these settings belong to the podcast that is playing, or to every
podcast when nothing is. The same three sliders are in Preferences > Playing
as **Bass, in decibels**, **Middle, in decibels** and **Treble, in
decibels**, with **Even out volume** beside them, if you want a starting
sound for every podcast. Sound Enhancements needs a free tool called FFmpeg.
If it is missing, the episode plays as normal and Cast tells you why. Chapter
8, When you need a hand, explains how to get it.

#### Making a quiet podcast louder

One podcast always seems to be recorded in a cupboard. Turning up the
computer's volume for it means turning it down again for everything else.
Give that podcast a boost instead.

1. Select the podcast and press **Ctrl+Alt+,** for Settings for This Podcast.
2. Set **Volume Boost** to Low, Medium or High.
3. Press **Save** (Ctrl+S), then **Close**.

Cast applies the boost every time that podcast plays, and leaves everything
else alone. Chapter 6, Making Cast yours, has more on what Settings for This
Podcast can do.

#### Which ear and which speakers

**Ctrl+Shift+M** (Playback > Sound > Audio Output Mode) changes where the sound goes.
Each press moves on to the next: stereo, mono, left ear only, right ear only.
Left ear only is handy when one ear is for the podcast and the other is for
your screen reader. To make a choice stick, set **Send the audio to** in
Preferences > Playing, or in Settings for This Podcast for one podcast.

**Ctrl+Shift+K** (Playback > Sound > Audio Output Device) chooses which speakers or
headphones Cast plays through. If Cast cannot switch devices itself, it says
so and offers to open the Windows sound settings, where you can send Cast to
any device. Windows remembers your choice.

#### Which way the arrow keys move a slider

The volume slider in Now Playing and the sliders in Sound Enhancements answer
the arrow keys the same way, and you choose which way that is. Press
**Ctrl+,** for Preferences, go to the **When Cast opens** section, and press
**Slider Keys...** (beside App Sounds Play On):

- **Up is more** is where it starts. Up, Page Up and Home raise a slider, Home
  being the top, which is 100 percent on a volume. Down, Page Down and End
  lower it, End being 0.
- **As Windows sliders** gives you the keys a standard Windows slider uses:
  Down, Page Down and End raise it, and Up, Page Up and Home lower it.

Right is more and Left is less either way. Ctrl+Up and Ctrl+Down, the volume
keys that work from anywhere, are not changed. Each key press tells your
screen reader the new value straight away, so you never hear the value from
before the key.

This is one choice for every Quill app. Change it here and Quill Radio,
Quill Media Player and QUILL Studio follow at your next key press.

### When an episode ends

When an episode finishes, Cast marks it played and plays the next episode in
your Play Queue. Chapter 5, Keeping up without keeping watch, tells you all
about the queue. While you listen, three keys work with it:

- **Ctrl+Alt+Down** plays the next episode in the queue now.
- **Ctrl+Alt+Up** goes back to the previous one.
- **Ctrl+Alt+Shift+Down** marks this episode played and moves on to the next.

Two switches in Preferences > Playing decide what happens at the end: **Play
the next episode in the Play Queue**, which is on, and **When the queue is
empty, keep going with the same podcast**, which is off until you turn it on.
With both off, Cast stops at the end of each episode.

Two more switches in the same section shape the queue itself:

- **Keep finished episodes in the Play Queue** leaves a finished episode where
  it was, its row ending ", played", instead of taking it out. Missed the last
  few minutes while you carried the shopping in? It is one Enter away. Playing
  on steps over finished episodes, and Delete in the queue still removes one.
- **At the end of the queue, start again from the first unplayed episode**
  carries on from the top of the queue when the last episode finishes,
  skipping anything you have finished. It never plays a finished episode
  again, so it cannot go round in circles.

Both start off, just as they do in Earshot.

If you notice a pause between one episode and the next, turn on **Start
loading the next episode before this one ends**, in the same section. Cast
fetches the start of the next queued episode a little early, so the next one
begins straight away. It starts off, because it uses some data in advance,
which matters on a capped connection.

About ten seconds before an episode ends, Cast tells you what comes next:
"Next: Episode 412 from Accidental Tech Podcast." It names the podcast only
when it changes, it says nothing when nothing will follow, and it stays quiet
during Quiet Hours. If you would rather not hear it, turn off **Say what is up
next before an episode ends** in Preferences, in the **Telling you** section.

**Stop After This Episode** (**Ctrl+Alt+Shift+A**) is for tonight only. Cast
stops at the end of this episode instead of moving on, and then the setting
turns itself off. Press the key again before then to cancel it.

### Playing one podcast in order

A serial or a course makes sense only in order. **Play in This Order** plays a
podcast from the top of its episode list to the bottom.

1. Put the episodes in the order you want. **View > Sort Episodes > Oldest
   First** suits a story told from the beginning.
2. In the **Podcasts** place, select the podcast and press **Shift+F10**.
3. Open **More Actions**, then **Episodes**, and choose **Play in This
   Order**. You should hear how many episodes will play
   and the name of the first, such as "Playing 12 episodes of Rome in order:
   The Founding".

As each episode ends, Cast says "Up next in order" and the next name. After the
last one it says so, and stops.

What it plays:

- **Your order.** It follows the podcast's sort, and any rows you moved or
  pinned by hand.
- **Your filters.** What you choose in **View > Show** and in Episode Filters
  decides what is in. Hidden episodes are left out.
- **Episodes you have played, too.** To leave them out, choose **View > Show >
  Unplayed Only** before you start.
- **From your saved place.** An episode you began carries on where you stopped.

The list is fixed when you start. A new episode that arrives later does not
join it.

Your Play Queue is not used and not changed. Playing anything else ends the
run, and so does moving to an episode in the queue. **Stop After This Episode**
(Ctrl+Alt+Shift+A) ends it after the current one. Cast does not remember the
run after you close it, but every episode still keeps its place.

If the row is dimmed, the podcast has no episodes yet. If you hear that there
are no episodes in the list with the filter you chose, set **View > Show** back
to **All Episodes**. To give the command a key of its own, move it into the
first nine in Quick Actions, which Chapter 6 explains.

### Falling asleep to a podcast

The sleep timer stops playback for you after a while, so you can drift off
with a podcast and wake up with your place still saved.

1. Press **Ctrl+Alt+T** (Playback > Sleep > Sleep Timer).
2. Choose how long: a number of minutes from the list, **End of this
   episode**, or **Custom...** to type your own number of minutes.
3. Press **Start** (Enter).

A minute before it stops, Cast warns you, and then the sound fades gently
away.

- **Ctrl+Alt+Shift+T** sets the timer straight to the end of this episode. It
  follows the episode, so skipping ahead moves it too.
- **Ctrl+Alt+X** (Playback > Sleep > Extend Sleep Timer 5 Minutes) gives you five more
  minutes, even once the sound has started to fade.
- To turn the timer off, open the Sleep Timer again and press **Cancel Sleep
  Timer**.

If you always fall asleep to the same podcast after about the same time, let
Cast remember it. **Sleep timer starts at** in Settings for This Podcast
(Ctrl+Alt+,) sets the number of minutes the Sleep Timer offers first while
that podcast plays. It never starts a timer by itself. The same row in
Preferences > Playing sets it for every podcast.

The status bar's Sleep timer cell tells you how long is left at any time.

> **QUILLBert and QUILLBee:**
>
> **QUILLBert:** The sound started fading, and I wasn't sleepy yet.
>
> **QUILLBee:** Ctrl+Alt+X. Five more minutes, and the volume comes
> straight back up.

### Now Playing

**Now Playing** is a window with every control for the episode that is
playing, in one Tab order. It is a lovely place to sit for an evening without
your library in the way.

1. Choose **Episode > Now Playing** or press **Ctrl+Alt+2**.
   In the episode list, Ctrl+2 runs the second Quick Action.
2. Tab through it. You meet, in order:
   - Lines naming the podcast, the episode and where it is playing from, such
     as the Inbox or the Play Queue.
   - **Now playing**, a read-only box with one fact on each line: the
     episode and podcast; the chapter, its time and its place, such as
     "Chapter: Listener mail, 12:34, 3 of 12"; the position, such as
     "Position: 18:30 of 58:00, 39:30 left, 31 percent"; speed, volume and the
     sleep timer; when it was published and whether it is streaming; and where
     the chapters came from. Read it with the arrow keys. It does not change
     while you are in it, so nothing is read twice; leave it and come back for
     the latest. The percentage is left out when Cast does not know the
     episode's length. With the mpv playback engine, a directly streamed episode that
     runs short of audio can refill a deeper buffer before continuing. The
     Now playing box reports buffering or stream recovery and its refill
     target. Intentional pauses and seeks do not count as interruptions;
     downloaded episodes and local Sound Enhancements relays do not use this adaptive refill. Changing episode
     resets the target.
   - A **Position** slider. Left Arrow and Right Arrow move 5 seconds, Page Up
     and Page Down move 30, Home and End go to the start and the end, and Cast
     says where you are. Your screen reader reads the slider as a time, such
     as "12 minutes 34 of 58 minutes", not as a percentage.
   - **Pause**, **Stop**, **Back 30 Seconds**, **Forward 30 Seconds**,
     **Previous Chapter** and **Next Chapter**.
   - **Speed**, a list of speeds plus **Custom...** for a speed you type.
   - **Volume**, a slider, and **Mute**. Up and Home make it louder, Home
     being 100 percent, unless you chose the Windows keys in Slider Keys.
   - The sleep timer, with **Set...**, **At End of Episode**, and **Extend by
     5 Minutes**.
   - **Chapters**. The playing one says "playing". Press Enter on any row to go
     there.
   - The show notes, which work as described in the next section.
   - **Your note**, a box for a thought about this episode. Type it and move
     on. When you leave the box, Cast saves in the background. Listen for
     "Note saved." Empty the box and move away to remove the note.
     If you hear "Your note could not be saved", return to the field.
     The label names the episode the draft belongs to. Check the text
     and move out of the field again to retry.
   - **Add to Favorites**, **Mark as Played**, **Share...**, and **About This
     Episode...**.
3. Press **Ctrl+1** to go back to the main window.

**Ctrl+W** or Alt+F4 hides Now Playing, and Ctrl+Alt+2 brings it back with your
place intact. If you would like it to come forward every time an episode
starts, turn on **Switch to Now Playing when playback starts** in Preferences >
Playing.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Now Playing**.

### Reading the show notes

**Show notes** are what the podcast wrote about an episode: who is on it, what
they talk about, and links to things they mention. In Cast they read like a
small document, headings and links included.

1. In any list, arrow to an episode.
2. Press **Tab**. You are in the show notes. **Alt+N** goes there too.
3. Read with your usual reading keys.

The same notes reader is in Now Playing and in the **Show Notes** window
(**View Show Notes...** on an episode's menu), and the same keys work in all
three:

- **H** and **Shift+H** move to the next and previous heading.
- The notes are ordinary text: links and times are not Tab stops, so one
  **Tab** leaves the notes. Arrow to a link and press **Enter** to open it in
  your browser; **Alt+L** in Now Playing lists every link.
- A **timestamp** such as 12:34 is a link too. Arrow to it and press Enter and
  the episode plays from there.
- Where an episode has chapters and its notes list them as rows of time and
  title, Now Playing shows each as a header line, title first, then the time
  ("Listener mail, 12:34"), and leaves out the publisher's own row so a chapter
  is not listed twice. In Preferences, search for **Chapter headers in the
  show notes** and clear it to keep the original rows. **Alt+C** in the notes moves to the
  chapter list.
- **Ctrl+F** finds text in the notes, and **F3** finds the next match.

Under the notes are three buttons. Their keys differ a little between the
main window and Now Playing:

| Button | Main window | Now Playing |
| --- | --- | --- |
| Copy Notes | Alt+C | Alt+N |
| Links | Alt+K | Alt+L |
| View in Browser | Alt+R | Alt+R |

**Copy Notes** copies the notes as plain text, ready to paste into an email,
and Cast tells you how many words it copied. Press the Applications key on
the button for other choices: **Plain text with links**, which keeps each
link's address beside it, **Markdown**, or **Formatted**, which keeps the
headings and bold when you paste into Word or Outlook. Cast remembers what you
chose. You can also pick it in Preferences > Playing, under **Copy show notes
as**.

**Links** opens a list of every link in the notes, each with its name and
where it goes. The button says how many there are.

1. Press the Links button.
2. Arrow to the link you want.
3. Press **Enter** to open it in your browser, or use **Copy Address**, **Copy
   Title and Address** or **Copy All Addresses**.
4. Press Escape to go back to the notes, on the link you were on.

**View in Browser** opens the notes as the podcast wrote them, pictures and
all, in your web browser.

The **Show Notes** window has two more buttons of its own:

- **Send to Editor** (Alt+S) opens the notes in QUILL. Cast first saves them
  in your Documents folder, in a folder called QUILL Cast, as
  "Show - Episode show notes.md". The document starts with the episode, the
  show and "Show notes, from QUILL Cast." Cast says where it saved them, then
  QUILL comes forward with the document's name in its title: "Saved in
  Documents, in the QUILL Cast folder. Opening it in QUILL." Without QUILL
  they open in QUILL Lite. With neither, they stay saved and Cast says the
  file's name and folder. **Send Show Notes to Editor** on an episode's menu
  does the same.
- **Save As...** (Alt+A) saves the notes to a file. Choose plain text, HTML or
  Markdown in the file type list. HTML and Markdown keep every link as a
  link.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Show notes, and what else the podcast sent**. It goes on to About This
Episode and transcripts as well.

### About This Episode

Many podcasts send more than a title and an audio file. They might say who is
on the episode, mark the best moments, recommend other podcasts, or offer a
way to support the show. **About This Episode** shows you whatever this one
has.

1. Arrow to an episode, or play one.
2. Press **Ctrl+Shift+A** (Episode > About This Episode), or choose it from
   the episode's menu.
3. Before the window opens, Cast gives you a one-line summary, such as "Extra
   details for this episode: 2 people, 1 marked moment, 1 recommended
   podcast." If that is all you wanted to know, press Escape.
4. Move between the tabs with Ctrl+Tab. There is a tab for each kind of
   detail the episode has, and empty ones are left out:
   - **People**: the hosts and guests. Enter opens a person's website if the
     podcast gave one.
   - **Highlights**: moments the podcast marked as worth hearing. Enter plays
     from one.
   - **Live**: a live stream the podcast is running. Enter tunes in.
   - **Other Audio**: another version of the episode, often a smaller file for
     a slow connection.
   - **Recommended**: podcasts this one recommends. You can follow one from
     here.
   - **Support**: where to support the podcast. It opens in your browser.
   - **Place**: where the episode is about.
   - **Artwork**: the picture the podcast or episode uses.
5. The button under each list says what it will do for the row you are on,
   such as Open in Browser, Play or Follow This Podcast. Enter or Space on
   the row does the same thing.

The window stays open after you use a button, so you can play a highlight and
then follow a recommended podcast without opening it twice. It is a window of
its own: you can go back to your library while it is open, and asking for
About This Episode on another episode shows that episode in the same window.
Press Escape or Ctrl+W to close it, and you are back on the episode you
started from.

If the podcast sent none of these, the window says so.

#### Artwork

1. In About This Episode, press Ctrl+Tab until you reach **Artwork**.
2. Choose **Show Artwork**. The picture opens in its own window, with the
   publisher's description to read. If the publisher wrote none, Cast says so.
3. Press Escape to go back. What is playing carries on.

If the episode has its own picture, you get that one; otherwise you get the
podcast's. Cast fetches it only when you ask. It never fetches one from a
private address, so those podcasts have no Artwork tab. It does not send the
picture to an AI. To have one described, use **Ask About an Image** in Chapter
6.

### Transcripts

Some podcasts publish a **transcript**, a written copy of what people said.
Select the episode and press **Alt+T** to open **Transcript**. If you have
no episode selected, Cast uses the one playing. If the selected episode
has no transcript, Cast tells you and leaves the playing episode alone.

- **Read Transcript...** (Alt+Shift+R) opens the reader. Your cursor
  stays where you put it. Press **Enter** on a timed line to hear it
  while this episode is playing.
- **Save Transcript As...** (Alt+Shift+S) lets you choose where to save it.
- **Open Transcript in Editor** (Alt+Shift+O) saves it in Documents\QUILL Cast
  and opens it in QUILL if you have it.

On an episode with a transcript you can also press **Shift+F10**
and choose the same commands. If you turned off the Transcript menu, press
**Ctrl+Alt+C** for **Customize Features...** and turn **Transcripts and
chapters** back on.

**Open in QUILL** (Alt+Q) in the Transcript window does the same, and
carries where you were. The QUILL document names the episode and the show,
says "Sent from QUILL Cast at" the moment of the line your cursor is on, and
lists your bookmarks in this episode with their notes, by time, under the
heading "Your bookmarks", before the heading "Transcript". QUILL opens it with the cursor on that same line. This is the way to
keep a passage you heard: add a bookmark with a note while it plays, then
open the transcript in QUILL. Sending the same transcript again reopens the
copy you already have; a copy you have edited is never written over, and a
new one gets "(2)" on its name. The Transcript window stays open where you
left it.

#### Make a transcript of an episode or chapter

Select an episode and choose **Transcript > Transcribe Episode...**
(**Alt+Shift+T**). It is on the episode's own menu (**Shift+F10**) too. Cast
works on the episode you selected, even while another one plays. In the Now
Playing window it works on the episode that is playing.

- **If the episode is not downloaded,** and its address is public, Cast offers
  to download it first. The answer starts on No. For a podcast you sign in to,
  or one from a Collection, download the episode yourself and then try again.
- **Nothing is transcribed yet.** The options open first, and the work starts
  only when you start it.
- **If this episode is already being transcribed,** Cast opens Progress.
- **If it has a transcript already,** its menu has **Read Transcript...** and
  **Transcribe Again...**.

You can also transcribe an episode from the Play Queue, from search results,
and from a podcast's preview without following it.

For a shorter job, press **Alt+Shift+H** for **Make a Transcript of This
Chapter...** and choose a chapter. In **Chapter List** you can also open
a chapter's menu and choose the command directly. Cast needs the downloaded
episode and FFmpeg to prepare that section. Check the start and end
before using a cloud service. Chapter times stay relative to the episode.
A chapter transcript leaves the full episode's transcript alone.

The installer and portable copy include Moonshine for English and Whisper
for English and Spanish. Once the episode is on your computer, you can
turn it into text offline. You do not need a service key. If you use
a portable copy, keep the **dictation-models** folder beside the program.

1. Check the episode or chapter. Press **Alt+L** for English or Spanish,
   then **Alt+M** for **Speech model**. Cast selects a compatible local
   model when one is available. **Try the First Minute** (**Alt+I**)
   previews the selection on this computer without sending audio.

   **Get More Models** (**Alt+D**) works even if you already have a model.
   The suggestion is your missing saved model or the smallest available
   download for this language. Use the arrow keys to browse. Check the
   size, source, licence and folder in **Details** (**Alt+T**).
   Downloading a model sends no recording.

   - **Download** (**Alt+D**) keeps the current choice. When you hear
     "Model ready. Your episode is still selected," choose a model with
     **Alt+M**. **Use for Recording** (**Alt+U** in Speech Models)
     selects an installed model without starting a job.
   - To start this one job as soon as the download is verified, set your
     options first. Choose **Download and Transcribe** (**Alt+B**) and
     confirm. Cast tells you whether the job is queued or transcribing.
   - **Cancel Download** (**Alt+L**) stops the transfer. After a failure,
     choose **Retry Download** or **Use Another Model**. The episode or
     chapter and options stay selected. If the voice detector or local
     runtime is missing, repair the installation or extract a fresh
     portable copy.

   **Cloud is optional.** Press **Alt+V** for **Add a Cloud Service**.
   Sign in with Google Gemini, OpenAI or Microsoft Azure to get your API
   key. Azure also needs a Speech region or endpoint. Save the key or
   press **Escape** to return. Setup never sends your recording. Select
   the cloud model yourself with **Alt+M**. Before each upload, check the
   provider, recording or chapter range and estimated cost in US dollars.
   This uses list prices. Actual charges may differ. If the rate or
   duration is unknown, the estimate is unavailable and charges may apply.
   **No** sends nothing. Safe Mode blocks downloads and cloud use.

2. For a local transcript, press **Alt+F** to change **Find speakers**.
   Cast remembers your choice. If the speaker model is missing, you can
   get it from Hugging Face (about 121 MB, plus about 17 MB of supporting
   software where Cast needs it). Choose **Yes** to open
   **Speech Models**. Choose **Download** (**Alt+D**) and wait there
   until it finishes. Close Speech Models. Or choose **No** and continue
   without labels. Safe Mode blocks new downloads. Speaker finding runs
   on this computer when you use a local model.

   If **How many speakers** is available, choose **Not sure** or the
   number of voices you hear, from 2 to 8. The feed may also list a
   producer who never speaks. Google and Microsoft count the voices for
   you when you ask them for speaker labels. Check the names as you read.
3. Press **Alt+U** for the format and sections. The initial format is
   Markdown. For a Word file, press **Alt+F** in Output and Sections
   and choose **Word document**. This selects the format for **Save As**.
   You can save a Word document without installing Word. Press **Enter**
   to go back, then **Enter** to queue the job.
4. In **Transcript**, choose **Progress...** (**Ctrl+Shift+PageUp**) to
   check, stop, retry or open a job. **Say Progress** (**Ctrl+Shift+PageDown**)
   reports progress without moving focus. You can also open the completed
   result from **Notifications**.
5. For a whole episode, press **Alt+Shift+R** to read the local result.
   Cast keeps text for search and a timed copy for following along and
   clips. If Cast could not save its library copy, use the private result
   in Progress. For a single chapter use **Copy This Chapter's Transcript**
   in Chapter List or open that job in Progress. The copy command prefers
   the chapter's own transcript.
6. With the transcript open, press **Alt+A** for **Save As**. Check the
   format, choose a folder and name, then save the copy.

#### Output and Sections for a recording

Press **Alt+U** in **Transcribe a Recording** to open **Output and
Sections**. Press **Tab** to move, use arrow keys in lists and **Space** on
a checkbox. Press **F1** for help. **Enter** keeps the choices for the
recordings in this job. **Escape** goes back without changing them.

- **Output format** (**Alt+F**) chooses what to offer first when you save.
  Word, Markdown, plain text and HTML are for reading. WebVTT, SubRip
  and JSON need a timed transcript. Captions keep their timing even if you
  hide the times in the reader. Each app remembers its last format.
- **Sections** (**Alt+S**) starts at **Use existing chapters**. If the
  recording has no chapters, this leaves the text together. For a long
  meeting, choose **Find chapters from the words and pauses** to use
  Cast's chapter finder on this computer. Check its guesses by reading a
  little on either side of each heading. Choose **No sections** to omit
  headings.
- **Show speakers** (**Alt+H**) changes the display. To tell voices
  apart in the first place, go back to the recording window and use
  **Find speakers** (**Alt+F**) and **How many speakers** (**Alt+H**).
- **Timestamps** (**Alt+T**) starts with section headings. Choose none,
  section headings, each turn, each paragraph, or every few minutes.
  For the last choice press **Alt+M** and enter 1 to 1,440 minutes.
  The reader remembers your display choices. **Add timestamps** on the
  first screen is a separate switch for the private text copy.

#### Preview names, sections and a summary

Select the episode, then choose **AI > This Episode > Preview Speakers, Sections and Summary...** (**Ctrl+Shift+F3**). **Ctrl+F3** still opens **Find and Follow**.

For a timed recording, this optional task works on the transcript.
When you start it, your chosen AI gets the words, numbered turns and
speaker labels. The task does not send the audio. Review the transcript
for private information before starting.

Read the proposed summary, section headings and speaker names before
accepting them. Each proposed name must come from an introduction in
that speaker's own turn. Check it against what you hear. You can
decline the whole suggestion. Approval saves the summary at the top
and preserves the words, timing and existing authored chapters. Reopen
the transcript to read the changes. If another window saved an edit,
reopen the latest copy before asking again.

#### Speaker and time controls in Cast

In the Transcript menu, **Show Speakers** (**Alt+Shift+K**) changes the
current display and the next transcript. **Rename Speakers...**
(**Alt+Shift+N**) opens the selected episode and lets you choose the
speaker to name. In **Timestamps**, press **Ctrl+Shift+1** for none,
**Ctrl+Shift+2** for headings, **Ctrl+Shift+3** for turns, **Ctrl+Shift+4**
for paragraphs, or **Ctrl+Shift+5** to enter an interval.

These rows are hidden in the Simple and Standard interface profiles. To see
them, choose Advanced in Interface Profiles (Ctrl+Alt+Shift+G), or check
**Transcript processing details** in your own profile.

Inside the reader, **Ctrl+.** moves your cursor to the part playing.
Playback never moves your cursor by itself. If the player has changed
episodes, reopen the transcript for the episode now playing.

In the read-only transcript, **Alt+N** opens **Navigate**. Press **D**
to explore the reader keys without running them. Try **S**, then press
**Escape** to stop describing keys. In a document or a text entry box,
these letters still type normally. Press **F1** for help on a control.

Try following one guest. Find a phrase with **Ctrl+F**, then press **W**
to hear the speaker, time, section and turn when available. Press **Alt+S**
to move to that person's next turn. Press **F** to read only that person's
turns. Press **F** again or **Escape** to show everyone. Your place stays
on the words you were reading. A section list needs chapter headings. A
plain text transcript has no audio times.

| Reader key | What happens |
|---|---|
| Down | Moves to the next line: the next turn, or the next paragraph of a long one. |
| Up | Moves to the line above. |
| S | Moves to the next time somebody else starts speaking, skipping the rest of this speaker's paragraphs. |
| Shift+S | Moves back to where the previous speaker started. |
| Alt+S | Moves to the next turn by the person speaking on this line. |
| Alt+Shift+S | Moves to the previous turn by the person speaking on this line. |
| H | Moves to the next section heading, which says when the section starts. |
| Shift+H | Moves to the heading of the section you are in, or the one before it. |
| Ctrl+Shift+H | Lists every section with its time. Enter goes to the one you choose. |
| Ctrl+Shift+F | Lists each speaker in the order first heard, with how long they talk, their share of the talking and their number of turns. Enter goes to their next turn. |
| Ctrl+G | Goes to a time you type: minutes ("10"), minutes and seconds ("10:00"), or hours, minutes and seconds ("1:02:30"). |
| Ctrl+. | Moves to the line being played now. Playback never moves your place by itself. |
| Enter | Plays from the line you are on, when this transcript's recording is playing. |
| W | Says who is speaking, the section, the time, which turn this is and how long the turn runs. |
| Ctrl+F | Finds words in the transcript and says when they were said and by whom. |
| F3 | Finds the same words again, further on. |
| Shift+F3 | Finds the same words again, further back. |
| Ctrl+Shift+L | Lists every web address in the transcript, to open or copy. |
| F2 | Names the speaker on this line everywhere in the transcript, and keeps the name for next time. A name another speaker has offers to merge the two. |
| V | Show or hide speaker names without moving off the current words. |
| T | Choose none, section headings, each turn, each paragraph or a regular interval. |
| Shift+T | Hide times or restore the last visible timestamp setting. |
| F | Shows only the turns of the speaker on this line. F again, or Escape, shows everyone. |
| D | Describe a reader key without running it. D or Escape exits. |
| Ctrl+Shift+N | Starts every paragraph with the speaker's name, not only the first one of each turn. Off unless you turn it on; kept for every transcript. |

**Who talked, and for how long.** Press **Ctrl+Shift+F** for the Speakers
List. Each row says a speaker's name, how long they talk, their share of the
talking, their number of turns and when they were first heard, in the order
people first speak. For example: "Mike, 41 minutes, 52 percent, 63 turns,
first heard at 24 seconds." Press **Enter** to go to that person's next turn
after where you are reading. After their last turn it goes back to their
first, and says so. If **F** is showing only someone else, the list shows
everyone again so you can see the turn. **W** also says how long the turn
you are on runs, such as "2 minutes 10 seconds long". A transcript without
times lists turns only.

**Names and times**

Press **V** to show or hide speakers. Press **T** to choose no timestamps,
section headings only, each speaker turn, each paragraph, or every 1 to
1,440 minutes. **Shift+T** hides times or restores the last visible choice.
Names and times are independent. Hiding either keeps the data. You can
still jump to a turn or a time and ask where you are. These choices carry
over to the next transcript in the family of apps.

On a speaker's line press **F2**. Enter the name once to change it throughout
this transcript. Clear the name to restore its number. A name already in
use offers to merge the two voices. **No** is selected. Check carefully
before choosing **Yes** because the merge has no Undo command. If there
are no speaker labels to begin with, a rename cannot add them.

**Save a copy**

Press **Alt+A** for **Save As**. Choose Word, Markdown, plain text or HTML.
For a timed source, WebVTT, SubRip and podcast JSON are available too.
You can choose names and times for just this file. Captions always keep
times. Export always includes all turns, even during a speaker filter.
The original recording and transcript stay as they were unless you
deliberately replace a file.

Local name edits go into a companion file ending in
.quill-transcript.json beside the original. For an online episode or video
the edited copy stays in the local transcript-edits folder. A changed
source can make previous edits inapplicable. Keep the companion file
private, just as you would the original transcript.

Transcripts are also how Cast works out chapters: when **How long to spend
looking** is **A while** or longer in Preferences > Chapters, Cast reads the
published transcript to find where the sections start.
Chapters found from a transcript favour natural pauses. When the
transcript shows a gap of two seconds or more, Cast is more likely to
start a new section there. A podcast's own chapters always come first.
Cast only works out chapters for an episode that has none.

### Keeping a moment

When something in an episode is worth coming back to, you have three ways to
keep it: a bookmark, a note in your own words, or a sentence you can send to a
friend.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Keep a moment**.

#### Bookmarks

A guest recommends a book, and you want to remember where. A bookmark marks
that spot in one keystroke.

1. While the episode plays, press **Ctrl+Alt+A** (Episode > Bookmarks > Bookmark This Moment).
2. Cast says the bookmark is saved. There is no window and nothing to type,
   and the episode keeps playing.

To find your bookmarks again:

1. Press **Ctrl+Alt+Shift+J** (Episode > Bookmarks > Bookmarks).
2. Arrow through the list. Each row says what it is in and where.
3. Press **Go There** (Enter) to play that episode from that moment.

The Bookmarks window also has **Edit Note...** to add a few words to a
bookmark, **Share** to copy it for someone else, **Delete**, and **Export...**
to save the whole list as a document. If you use Quill Radio, its bookmarks
are in the same list, and Radio sees yours.

**A bookmark with a note.** Sometimes you want to say why, right then. Press
**Ctrl+Shift+D** (Episode > Bookmarks > Bookmark with a Note) instead. Type a few words,
such as "the book the guest recommends", and press Enter. The note is
optional; pressing Enter on an empty box still makes the bookmark.

**Just this episode's bookmarks.** Press **Ctrl+Shift+J** (Episode > Bookmarks > Bookmarks in This Episode) to see only the bookmarks in the episode that is playing, or
the one you are on. The same list is one button away in Now Playing
(**Bookmarks**, Alt+O), and About This Episode has a **Bookmarks** tab whose
**Go There** plays the episode from that moment.

#### Your notes on an episode

When you want to say something about a moment, such as "the bit about the
recipe", use a note. A note keeps your words and the time together.

1. While the episode plays, press **Ctrl+Alt+N** (Episode > Add Episode Note).
2. Type your note and press OK. Cast saves it at the point you were listening.

To read your notes:

- **Episode Notes...** on any episode's menu shows that episode's notes,
  whether it is playing or not.
- **My Notes in This Episode**, in the Command Palette (Ctrl+Shift+P), lists
  the notes for what is playing.

Select a note and press **Jump To Note** (Alt+J), or Enter, and Cast takes
you to that moment, starting the episode if it has to. **Copy Note** (Alt+C)
copies the episode, the podcast, the time and your words together, ready to
send to someone. **Delete Note** (Alt+D) removes the note you are on, and
Cast says "Note deleted". The Your note box in Now Playing is a note too, so
it shows up here as well.

To save your notes from every episode in one document, choose **Edit > Export
Listening Notes...**, in the Advanced profile. Pick Markdown or HTML and a place to save it. Each note
has the podcast and the time beside it.

#### Sharing a moment

You hear something wonderful and want a friend to hear it too.

1. While it plays, press Shift+F10 on the episode, open More Actions, then Files
   and Links, and choose **Share This Moment**. In Now Playing, press **Share...**.
2. Cast copies a sentence such as "Blind Abilities, Episode 214, at 41
   minutes 12 seconds", along with a link.
3. Paste it into a message or an email.

The sentence works for anyone, even read out over the phone. A friend who has
Cast and follows the same podcast can open the link and hear that exact
second.

### Picking up where you left off

You never have to remember where you stopped. Every episode keeps your place,
and Cast saves it as you listen, so even a power cut costs you a sentence at
most. When you finish an episode, Cast marks it played, and it starts from the
beginning if you ever play it again.

**Continue Listening** gathers everything you started and did not finish.

1. Press **Ctrl+Shift+L**.
2. Arrow through the list, newest first. Each row tells you how far in you
   are, such as "Rome, The Rest Is History, podcast, 20 minutes in, 33%
   through."
3. Press **Enter** to carry on from that point.
4. Press **Delete** on an episode you are not going back to. Cast forgets your
   place and takes it off the list, and the episode stays unplayed.
   **Start from the Beginning** (Alt+Shift+B) does the same from any list.

An episode you stop in its last minute counts as finished, so it is marked
played and leaves this list rather than waiting here at 99 percent. That
covers stopping, switching to another episode, or closing Cast during the
closing credits. Pausing never does: a pause keeps your place. To change how
close to the end counts, set **Count as finished when stopped within the
last** in Preferences, or for one podcast in Settings for This Podcast. Zero
means only playing to the very end counts.

If your place in an episode came from another device, the row says so at the
end: "last played on Kitchen laptop", or "last played on Earshot" when it came
from the Earshot app on your phone. Once you listen to it here, that goes away,
because the place is yours again.

If you also use Quill Radio, an unfinished audiobook chapter or recording
from Radio shows up in the same list.

One more way back: **Resume Last Episode on Launch** (**Ctrl+Alt+Shift+L**
on the Tools menu) starts your last episode as soon as Cast opens. I have it
on. I open Cast with my coffee and the episode is already talking.

#### Partly played episodes

An episode you have started and not finished is **in progress**, and Cast
says so wherever it is listed. Its Status reads, for example, "Downloaded,
in progress, 23 min left" or "Streaming, in progress, 23 min left", so a
half-heard episode never sounds like one you have not touched. A podcast's
count says how many of its unplayed episodes you are part way through:
"The Daily (3 unplayed, 1 in progress)".

In progress means one thing everywhere: you have a saved place, the episode
is not played, and the place is not already inside the closing credits (the
**Count as finished when stopped within the last** setting above). The
**Started Only** filter on View > Show, Continue Listening, the Status column,
those counts and a smart playlist's "in progress" rule all use that one
rule, so they always agree.

To forget a place without marking the episode played, choose **Start from
the Beginning** (Alt+Shift+B) on the Episode menu or the episode's own menu.
Cast says which place it forgot, and Ctrl+Z brings it back. **Mark as
Unplayed** forgets the place too: unplayed means from the beginning.

### Clearing out a podcast

You have fallen behind on a podcast and want a fresh start, without forty
unplayed episodes staring at you.

1. Select the podcast, or play one of its episodes.
2. Press **Alt+Shift+E** (Episode > Mark All as Played). In the Command
   Palette it is called **Mark All Episodes as Played**.
3. Cast asks first, naming the podcast and how many episodes. Press **Mark Played**.

Every episode is marked played and leaves the Inbox. They stay in your
library, and your downloads stay too. If you do this often, check **Don't ask
me again** and Cast stops asking.

For one episode at a time, press Shift+F10 on it and choose **Mark as
Played**. On an episode you have already heard, the same row reads **Mark as
Unplayed**, which puts it back among the new ones, handy when you want to hear
it again or marked it by mistake.

### Everything about what is playing

When you want every detail about the playing episode in one place, press
**Ctrl+I** (Episode > Player Information). You get
a text box you can read at your own pace and copy from: the title, podcast,
position, length, time left, speed, whether it is streaming or saved on this
computer, and which chapter you are in.

### Winamp keys

If your fingers learned on Winamp, the classic playback keys work in the
**Now Playing** window. Choose **Episode > Now Playing** (Ctrl+Alt+2).
In the main window, letters belong
to the focused library or episode list and jump to matching rows.

| Key | What it does |
| --- | --- |
| X | Play |
| C | Pause |
| V | Stop |
| B | Next episode |
| Z | Previous episode |
| Left or Right on the position slider | Back or forward 5 seconds |
| Page Down or Page Up on the position slider | Back or forward 30 seconds |
| Hold Shift+Right | Scan forward at four times speed |
| T | Switch between elapsed and remaining time |
| J | Jump to an episode by name |
| Ctrl+J | Jump to a time |
| L | Play what is selected |
| Ctrl+Up or Ctrl+Down | Volume up or down |
| Alt+Shift+1 | Say the time so far, whatever T is showing |
| Alt+Shift+2 | Say the time left |
| Alt+Shift+3, or Shift+T | Say the total length |
| Alt+Shift+5 | Say the volume, changing nothing (in QUILL Player and Quill Radio this key also reads shuffle and repeat) |
| Alt+Shift+6 | Say the title of the episode playing |
| Shift+R | Play the last 10 seconds of this chapter, or of the episode when it has no chapters |
| Alt+Shift+J | Jump by an amount you type: `+5:00`, `-30` or `back 2:30` |
| Alt+J | The same jump again |
| Alt+Shift+7, 8 and 9 | Volume 33, 66 and 100 percent |
| Shift+N | Night mode on or off, for this listening session |
| Alt+Shift+0 | Effects off, to compare: every Sound Enhancement set aside, and back on |

The keys from Alt+Shift+1 down are the same in QUILL Player and Quill Radio.
**Shift+N** says "Night mode on" or "Night mode off": quiet passages come up
and loud ones down, so you can listen softly. **Alt+Shift+0** says "Effects
off" and plays the episode as it is, without the equalizer, compressor or
Smart Speed; pressed again it says "Effects on". Either one picks up from the
place you are at, and neither is kept for next time.
**Shift+R** is for checking that a chapter is complete: in an episode with
chapters it plays the end of the chapter you are in, and you hear "The last 10
seconds of chapter 3"; it never goes back into the chapter before, and the
episode plays on afterwards. Alt+Shift+T stays **Make a Transcript of This
Episode**, so the time keys are the numbers.

The letters never fire while you are typing in a text box. In a list or the
Podcasts tree, letters and arrows keep their usual navigation job. Turn off
**Winamp playback keys** in Preferences > Playing if you do not want the
optional keys in Now Playing.

### Where QUILL Cast's own sounds play

QUILL Cast makes short sounds of its own when downloads start and finish, when new episodes arrive, and when an episode ends. You choose where they play, and you can turn them off.

- **Alt+Shift+M** turns QUILL Cast's sounds off. Press it again and they come back, on the same sound card as before. You hear a short sound as they go off, and another where they now play when they come back on, and both are spoken too. **Playback > Sound > App Sounds** has a check mark that shows whether they are on. It works wherever you are in QUILL Cast, the lists included.
- **Preferences (Ctrl+,) > App Sounds Play On...** lets you pick where they play:
  - **Same as its audio**. This is where it starts. The sounds go wherever the episode plays, and follow it when you move it to another sound card. The choice names the device it means right now.
  - **System default**. The sounds go where Windows sends sound.
  - **None (no sounds)**. QUILL Cast makes no sounds at all. Everything it tells you is still spoken.
  - **Any sound card or headset in the list.** The sounds get a device of their own.

After you choose, one sound plays on the new device, so you know straight away where it went.

If the device you chose is unplugged or asleep, you still hear every sound, on the system default, and QUILL Cast tells you once. When the device comes back, the sounds go back to it by themselves.

This changes QUILL Cast only. Your other QUILL apps keep their own choice, unless you have checked "Share these choices with my other Quill apps", which copies a change here to the others that share. Your screen reader is never moved.

Which sounds you hear comes from the family's sound scheme, and two come with it: Ink, QUILL's own and the one every app starts with, and VS Code Signals, the accessibility signal sounds from Visual Studio Code, used under the MIT licence. Choose one in the Sound Scheme window of QUILL or QUILL Lite, and QUILL Cast plays it too, from the next time it starts. Anything VS Code Signals has no sound for stays quiet, or is spoken instead.

### Where to go next

Several lessons in Help > Tutorials go over this chapter with you: **Keys**,
**Sleep and speed**, **Chapters, and skipping what you did not come for**,
**Shape the sound**, **Now Playing**, **Keep a moment**, and **Show notes, and
what else the podcast sent**. Start with whichever one you want to feel at
home with first.

Next, Chapter 4, Finding podcasts you will love, helps you fill your library
with more to listen to.

## Chapter 4: Finding podcasts you will love

This chapter is about filling your library. Someone mentions a podcast on the
radio, a friend will not stop talking about one, or you have years of
favourites sitting in another app. You can bring a podcast into Cast by name,
by its address, from a members-only feed, from a list exported by another app,
from a publisher's own list, and from audio files already on your computer.
Then you can sort it all into folders that make sense to you.

A word you will meet often: a podcast's **feed** is the address where the
publisher lists its episodes. Cast reads the feed to learn what is new. Most
of the time you never see it, because finding a podcast by name finds the
feed for you.

Most of this starts on the **Podcasts** menu (Alt+P). Its first two rows are
the ones you will use most. **Refresh All Now** (Ctrl+F5) asks every podcast you
follow whether it has anything new, and **Add Podcast...** (Ctrl+N) opens the
window for finding new ones. The **Add Podcast** button in the main window
opens it too.

A few rows mentioned here start in the Standard or Advanced profile, and this
chapter says which. The Command Palette (Ctrl+Shift+P) reaches them in every
profile.

### Browse podcasts

When you do not have a name in mind, browse. Choose **Podcasts > Browse
Podcasts...** (Ctrl+Alt+Shift+F9), or press the **Browse Podcasts...** button
in Add Podcast. The Browse Podcasts window opens with focus in a tree, the
**Podcast directory** (Alt+P). Above it, **Apple chart country** (Alt+C)
chooses whose charts you hear; the United States comes first.

The tree has four branches. Right Arrow opens one, and Cast says how many
results arrived:

- **Apple Top Podcasts**: the most popular shows in the country you chose.
- **Apple Top Episodes**: that country's ranked episodes.
- **Categories**: Apple's categories. Open one for its own chart, such as
  **Top News Shows**, its subcategories, and **Combined Shows**, a sample from Apple and
  Podcast Index together, sorted by title, with a show both list shown once.
- **Podcast Index Trending**: what is rising on Podcast Index.

Every row says where it came from, and a show you already follow ends with
"Following". **Refresh** (Alt+R) starts the tree again.

On a show, press Enter to preview it, the same preview Add Podcast gives you:
what the podcast is about and its recent episodes. Shift+F10 or the
Applications key offers **Preview...**, **Follow** and **Recommended by This
Show**, which lists the shows the podcast's own creator recommends. Nothing is
followed until you choose Follow.

#### Listening without following

You can try an episode before you decide to follow anything. Cast plays it in
its normal player, and remembers it, but the show stays out of your library.

- **In a show's preview** opened from Browse Podcasts, arrow to a recent
  episode and press Enter, or **Play Episode** (Alt+P). The preview closes and
  the episode plays. **Add to Play Queue** (Alt+Q) keeps it for later instead,
  and it is still in the queue after you restart Cast.
- **On a ranked episode** under Apple Top Episodes, press Enter to play it in
  Cast. Shift+F10 offers **Play in Cast**, **Add to Play Queue**, **Copy QUILL
  Cast Link** and **Open Episode in Apple Podcasts**.

Before it plays anything, Cast checks the exact episode against the
publisher's own feed, so you hear "Checking the exact episode against the
publisher's feed". If it cannot be sure, it says "Cast could not verify this
exact episode" rather than playing a different one, and Open Episode in Apple
Podcasts is still there.

While one of these episodes plays, the main window's **Previous Chapter**,
**Next Chapter** and **Chapter List...** buttons work just as they do for a
show you follow.

### Open an episode someone sent you

A friend sends you a link to one episode. Cast can open exactly that episode,
without following the show.

1. Copy the link, then choose **Podcasts > Open Episode Link...**
   (Ctrl+Alt+Shift+F8). The Open Episode Link window opens with focus in
   **Podcast episode link**.
2. Paste it with Ctrl+V. Cast takes a QUILL Cast episode link or an Apple
   Podcasts link to one episode. A link to a whole show is not enough.
3. Press Enter, or **Open** (Alt+O). Cast checks the episode with Apple
   Podcasts and the publisher, then names it: the episode, the show, and
   "Choose Play or Add to Play Queue." Opening the link on its own never plays
   or queues anything.
4. Choose **Play** (Alt+P) or **Add to Play Queue** (Alt+Q). Neither follows
   the show.

If Cast cannot match the exact episode to the publisher's feed, it says so
instead of opening a different one. Escape closes the window and takes you
back where you started.

#### Sharing an episode with another Cast listener

**Copy QUILL Cast Link** puts a one-click link to the episode on the
clipboard, and Cast says "QUILL Cast episode link copied." It is on a ranked
episode's menu in Browse Podcasts, and it is a button in Open Episode Link
(Alt+Y) once an episode has been checked. Paste it into an email or a
message.

When someone with the installed QUILL Cast clicks the link, Cast opens Open
Episode Link with that episode already checked, and waits for them to choose
Play or Add to Play Queue. Nothing plays by itself. The portable edition does
not register these links with Windows, but the same link can be pasted into
Open Episode Link.

The link carries no web address and no audio, only the Apple country code and
the show's and episode's numbers, such as
`quillcast://episode/v1/apple/us/1234567890/1000123456789`.

### Adding a podcast by name

You know what it is called. That is enough. Try it now with a podcast you
already like.

1. Press **Ctrl+N**. Focus is in **Podcast name**.
2. Type part of the name and press Enter, or press **Find Podcasts**
   (Alt+S).
3. Cast tells you what it found, for example "12 results: 9 from iTunes, 3
   from Podcast Index."
4. Press **Alt+R** to go to the **Results** list and arrow through it.
5. Found it? Press **Follow** (Alt+O). Not sure? Press Enter on it for a
   closer look first, which the next section explains.

Cast says "Now following", the podcast's name and how many episodes it has.
The podcast is in your library straight away, and its newest episodes are
ready to play.

Cast looks in two directories at once, iTunes and Podcast Index, which
between them know nearly every podcast there is. Podcast Index is also where
many independent podcasts live, so asking both finds things a single store
misses. If you ever want only one, choose it in the **Directory** list
(Alt+D). Most people leave it on Both. To change where Add Podcast always
starts looking, set **Find podcasts in these directories** in Preferences >
Data.

A podcast you already follow says "Following" in the results, and on that row
the Follow button reads **Unfollow** instead. To look for something else,
clear the name box and type again.

When you follow a podcast, Cast brings in its newest episodes. If you would
like some of its older ones too, open Preferences > Fetching and set **When I
follow a podcast, also fetch** to the newest few, the last few months, or everything
the feed still offers. **How many, or how many months** says how far back.
This happens once, at the moment you follow. If you add a feed you already
follow, **If I add a podcast I already follow**, in the same section, decides
whether Cast asks you, skips it quietly, or adds a second copy.

#### Looking before you follow

Plenty of podcasts share a name. Three shows called "The Daily", a dozen
called "Book Club". A quick look saves you following the wrong one.

1. In the Results list, press Enter on a result, or press **Preview...**
   (Alt+P).
2. Read **About this podcast** (Alt+A): its own description, as text you can
   arrow through.
3. Press **Alt+R** for **Recent episodes**, the ten newest with their dates.
4. Press **Alt+D** for **Episode description**: what the episode you chose in
   Recent episodes is about. Arrow to another episode and its description
   takes its place.

Between them, these tell you whether it is the one you meant, whether it is
still running, and whether it is in your language. Press **Follow** if it is,
or Escape to go back to your results and keep looking.

Every result has a menu of its own, too. Press **Shift+F10** or the
Applications key on it for **Follow** (or **Stop Following**), **Preview...**,
**Copy Feed Address**, **Copy Website Address** and **Open Website in Your
Browser**. The two website items are dimmed when the podcast did not give a
website. Cast tells you when an address has been copied.

If you would rather be walked through it, Help > Tutorials has a lesson called
**The first hour**. Its first few steps find and follow a podcast with you.

### Dictating into a search box

Typing a podcast's name is not the only way. **Edit > Dictate Here**
(**Ctrl+F11**) lets you say it instead. Cast does not listen to the microphone
itself, and has no speech engine of its own. When you press Ctrl+F11, Cast
asks QUILL Transcribe, the QuillVille app that types what you say into any
program, to start dictating into the box you are in. QUILL Transcribe does
the listening and types the words; Cast only asks.

#### Step by step: say a podcast's name

1. Press **Ctrl+N**. The Add Podcast window opens, and focus is in **Podcast
   name**.
2. Press **Ctrl+F11**. If QUILL Transcribe is running, you hear it start,
   with its own "Dictation on" and start sound. Cast says nothing, so you
   hear it once.
3. Say the name, for example "the daily", and pause. The words are typed into
   the box, and they read back as text like anything you typed.
4. Stop dictating: press QUILL Transcribe's start and stop key
   (Alt+Shift+Backslash unless you changed it), or say "stop dictation".
5. Press Enter to search, and arrow through the results as usual.

Ctrl+F11 works in any text box in Cast: in the main window, and in the boxes
inside dialogs such as Add Podcast. Put the cursor in
the box first. Pressing the key does not move the focus, and QUILL Transcribe
types wherever the focus is.

#### What happens when you press Ctrl+F11

- **QUILL Transcribe is running.** Cast passes the request on, and QUILL
  Transcribe starts dictating within a second. If it is already dictating,
  nothing changes: it keeps going, and types into your box because that is
  where you are.
- **QUILL Transcribe is installed but not running.** Cast says "Starting
  QUILL Transcribe. Dictation starts here when it is ready." QUILL Transcribe
  starts in the system tray, so the box keeps the focus, and starts dictating
  once it is ready. The very first time, QUILL Transcribe opens its own window
  instead, to set itself up. Finish that, come back to Cast, and press
  Ctrl+F11 again.
- **You leave the box before QUILL Transcribe is ready.** Dictation does not
  start anywhere else. QUILL Transcribe says "Dictation did not start, because
  you moved away from the box you pressed Dictate Here in; go back to that box
  and press Dictate Here again."
- **QUILL Transcribe is not installed.** Cast says "Dictate Here needs QUILL
  Transcribe, which is not installed with this copy." Nothing else happens.
- **QUILL Transcribe is running but does not answer.** Cast says "QUILL
  Transcribe is running, and could not be reached." Quit it with Exit QUILL
  Transcribe on its tray menu, then press Ctrl+F11 again to start it fresh.

#### Which speech engine listens

Because it is QUILL Transcribe dictating, the engine is the one you chose in
QUILL Transcribe, and everything you set up there applies here too: My Words
and Phrases, the command word, the dictation commands, the words it must
never type, and the field lock. There is nothing to set up in Cast.

To see or change the engine, open QUILL Transcribe and choose Model > Choose
Model... (Ctrl+M in QUILL Transcribe). In brief:

- **Moonshine**, the one it starts with, is built in. It needs nothing
  downloaded, is the fastest, and puts in punctuation for you. English only.
- **Whisper** is built in too. It is a little slower, and is worth trying if
  Moonshine often mishears you. It also writes Spanish.
- **Larger models**, such as NVIDIA Parakeet or Nemotron and bigger Whisper
  models, make fewer mistakes for more work. They are free downloads, from
  Model > Model Library... (Ctrl+L in QUILL Transcribe), and Choose Model
  shows which one is **Recommended for this computer**.

QUILL Transcribe's own guide explains each engine, the tiers and the
downloads in full.

#### Your privacy

Cast never records, and never sends your voice anywhere. With the built-in
engines and the downloaded models, QUILL Transcribe keeps your speech on your
computer as well. Your voice leaves the computer only if you chose OpenAI or
a speech provider with your own account as the engine in QUILL Transcribe.
QUILL Transcribe asks before the first time it sends anything, and No is the
answer it starts on.

#### Limits

- Ctrl+F11 in Cast starts dictation but does not stop it. Stop with QUILL
  Transcribe's start and stop key, or say "stop dictation".
- Dictate Here is for typing into a box. Cast's own commands are still keys
  and menus: you cannot say "play" to play an episode.
- Dictate Here is always on the Edit menu, whether or not QUILL Transcribe
  is installed yet.

QUILL Transcribe is a separate, free app in the QuillVille family, beside
QUILL, Quill Radio, Quill Weather, Quill Converter and Quill Inkwell. It types
what you say into any program, not only into Cast. Install it once from its
download page, open it, and let it set itself up; from
then on Ctrl+F11 in Cast starts it for you when it is not running.

### Following a publisher's list of podcasts

Some publishers, libraries and radio networks keep a list of podcasts on the
web, as an OPML file. Follow the list, and Cast shows you every podcast in it
and keeps it up to date. Cast calls these lists **Collections**.

Following a list does not follow the podcasts in it. You choose those one at a
time, or several together.

Collections are in the Standard and Advanced interface profiles. In Simple,
press Ctrl+Alt+Shift+G and choose Standard. They are not the same as the
collections you make yourself with **Add to Collection** (Alt+Shift+U).

#### Follow a list

1. Choose **Podcasts > Add From > Follow Podcast Collection...**.
2. Enter the list's web address and press Enter. It must be a public address:
   Cast does not take one with a sign-in, or with a question mark and extra
   text at the end.
3. Cast adds it under the publisher's name. To call it something else, press
   **F2** on it later. Updates keep your name.

#### Look through it

1. In the **Podcasts** place, arrow to **Collections** and press Right Arrow.
2. Arrow to the publisher and press Right Arrow. Cast fetches the latest list.
   If it cannot, it keeps the last good one.
3. Open any folder the same way. Left Arrow closes it.
4. Press Enter on a podcast to preview it. Nothing plays and nothing is
   followed.

#### Follow podcasts from it

- **One podcast:** press Enter on it, then choose **Follow** in the preview.
- **Several:** press Shift+F10 on the publisher or a folder, and choose
  **Follow All Podcasts...** or **Follow All Podcasts in Folder...**. You
  review up to 20 at a time. Cast leaves out any you already follow.

They go in **My Collection Podcasts**, under Collections. That is separate from
your own library, so they do not appear in the Inbox, New Episodes or the Play
Queue. If a publisher takes a podcast off its list, you still follow it.

To put a podcast in your own library instead, press Shift+F10 on **Collections**
and choose **Manage Collections...**. Open the list, choose the podcast, then
choose **Copy podcast feed address**. Paste it into Add Podcast (Ctrl+N).

#### Play their episodes

Open **Collections**, then **My Collection Podcasts**, and choose a podcast.
Its episodes open in their own window.

| Button | Key |
| --- | --- |
| Download and Play | Enter in the list, or Alt+P |
| Download, without playing | Alt+D |
| Pause or Resume | Alt+R |
| Stop | Alt+S |
| Back or forward 30 seconds | Alt+B, Alt+W |
| Volume higher or lower | Alt+H, Alt+L |
| Mute or unmute | Alt+M |
| Add to Collection Queue | Alt+Q |
| Transcribe Episode | Alt+T |
| Refresh Feed | Alt+F |
| Unfollow Podcast | Alt+U |

Cast downloads an episode before it plays it. These podcasts do not stream, and
nothing downloads on its own. Only MP3 episodes work. **Closing the window
stops playback.** Your place is kept on this computer.

#### Line up several episodes

Download an episode, then press **Add to Collection Queue** (Alt+Q). Open the
queue from Collections, under **Local Collection Play Queue...**. Choose **Play
Selected** or **Play Next** when you are ready. **Move Up**, **Move Down** and
**Remove** change the order.

Nothing starts by itself. An episode leaves the queue when it finishes, and
stays if you stop it. This queue is separate from the Play Queue.

#### Look after your lists

Press **Shift+F10** on **Collections**:

- **What's New in Collections...** shows what publishers have added and removed.
- **Refresh All Collections** fetches every list again.
- **Search Collections...** looks through all the lists you follow.
- **Manage Collections...** shows them all in one window.

Press **Shift+F10** on a publisher to refresh that list, read its details,
rename it (F2), or save a copy with **Export OPML Snapshot...**. **Stop
Following Collection...** (Delete) asks first. It removes the list only, and
you still follow any podcast you followed from it.

Refreshing and previewing are off in Safe Mode.

### Following ACB Media's podcasts

If you would like a full shelf to explore on your first day, Podcasts > Add From > **Follow ACB Media Podcasts** (Ctrl+Alt+B, in the Advanced profile) follows every podcast in ACB
Media's directory at once. They are set to stream, so nothing starts a pile
of downloads. Run it again later to pick up any new ones. It never adds the
same podcast twice, so it is safe to press whenever you like.

### Adding an audiobook collection

An audiobook collection is a set of free audiobooks, such as Children's
Classics, Mystery and Detective, or Science Fiction. Each book becomes a
podcast, with one episode for each chapter.

The books come from LibriVox. LibriVox volunteers read books that are in the
public domain, so anyone can hear them for free. Each collection holds the
books LibriVox listeners download most.

1. Choose Podcasts > Add From > **Add an Audiobook Collection...** (Ctrl+Alt+F9). The Add
   an Audiobook Collection window opens.
2. Arrow through the **Collections** list. Each row says the collection's
   name, how many books it has, and what it is.
3. Press **Enter** on the one you want.
4. Cast tells you how many books it is about to add, and how many you already
   have. Press **Enter** to add them, or **Escape** to add nothing.
5. Cast says what it did, for example "Added 48 audiobooks from Children's
   Classics. 2 were already in your list."

The books go in the Audiobooks folder, in a folder named after the
collection. They play without downloading, so nothing starts a pile of
downloads. Books you already have are skipped, so it is safe to add a
collection again later. If Cast cannot reach the collections, it uses the copy
it saved the last time it could, and says so.

#### One book from LibriVox or Loyal Books

Every book on LibriVox and on Loyal Books has its own podcast feed. On the
book's page, copy its RSS or podcast feed address. Then add it like any other
podcast: press **Ctrl+N** and paste the address (see "Adding a podcast by its
address").

### Adding a podcast by its address

Sometimes a website, a newsletter or a friend gives you the feed address
itself. It usually ends in ".rss" or ".xml", or the page calls it the "RSS
feed" (RSS stands for Really Simple Syndication).

1. In Add Podcast, press **Alt+F** to go to **Feed address**.
2. Paste the address with Ctrl+V.
3. Press Enter or **Add** (Alt+A).

There is a shortcut. Copy the address first, wherever you found it, then
press **Ctrl+N** in Cast. Add Podcast opens with the address already filled in
and the cursor on it, and Cast tells you so. Press Enter to follow.

Cast says "Fetching" while it reads the feed, then tells you it is
following.

#### Private feeds with a username and password

Patreon supporter feeds, members-only podcasts and company feeds usually need
a sign-in. Cast handles them like any other podcast once it knows your
details.

1. Paste the feed address into Add Podcast and press **Add**.
2. A **Feed Credentials** window opens with focus in **Username** (Alt+U).
   Type the username and password (Alt+P) your provider gave you. Patreon
   shows them on the same page as the feed address.
3. Press OK, and the podcast is added as usual.

If the password is wrong, the window comes back with your username still
filled in, and says so. Once a podcast has a sign-in, Cast uses it for
everything that podcast needs: checking for episodes, downloading, playing,
chapters and transcripts.

To change or remove a sign-in later, press Shift+F10 on the podcast and
choose **Feed Credentials...**. Type a new password to replace the old one,
or leave the password blank to keep the one already saved. **Clear
Credentials** (Alt+L) removes the sign-in altogether.

Your password is kept safely by Windows, never in a plain file, and never in
a list you export, so an exported list is always safe to share. On a portable
copy, the password stays with the computer it was typed on. On a new
computer, Cast tells you the sign-in failed, and you type it once more in
Feed Credentials.

### Using your own Podcast Index key

Cast already uses Podcast Index for you, with nothing to set up. If you have
your own free key from podcastindex.org and would rather use it, choose
Podcasts > Feed Tools > **Podcast Index Credentials...** (Ctrl+Alt+Shift+I, Advanced).

1. Type your key in **Key** (Alt+K) and your secret in **Secret** (Alt+E).
2. Press **Review Secret Length** (Alt+R) to check the character count.
   The secret stays masked. The count can help catch a short paste but cannot
   tell you whether the characters match. The window only shows personal
   credentials. Leave both boxes empty to use the built-in key.
3. Press **OK**.

Your key is used from then on, and it is kept by Windows like a feed
password. **Forget These** (Alt+F) removes it, and Cast goes back to its own.

### Bringing your podcasts from another app

Every podcast app can export the podcasts you follow as an **OPML** file.
Think of it as a moving box: one file holding your whole list, folders and
all. Cast can read one, however long, even a list of a thousand podcasts
built up over years.

1. In your old app, export your podcasts as OPML and save the file somewhere
   you can find it.
2. In Cast, choose Podcasts > Backup and Transfer > **Import OPML...** (Ctrl+Alt+I, Standard and above), or
   press **Import OPML...** (Alt+I) in the Add Podcast window.
3. Pick the file. The Import OPML window opens with every podcast in the
   file listed and ready to come in. To bring the whole list, press Enter:
   that is all there is to it. To bring only some of it, see "Choosing which
   podcasts come in" below.
4. Decide on the two checkboxes.
   - **Check that each feed is still reachable after importing** (Alt+C)
     finds the podcasts that have stopped publishing, so you are not left
     wondering why one never has anything new.
   - **Add every show as streaming** (Alt+S) is checked to begin with, so a
     long list does not start a download for every podcast in it. Leave it
     checked unless you know you want downloads.
5. Press **Import**. The button says how many podcasts it will bring in,
   such as **Import 128 Podcasts**.

As soon as the import finishes, Cast refreshes every podcast it brought in,
in the background and two at a time, so their episodes are there without
pressing anything. It says one sentence when the last one answers. If you
would rather not, turn off **Refresh new podcasts right after an import** in
Preferences > Fetching.

#### Choosing which podcasts come in

A list exported after years of listening usually holds a few shows you
stopped caring about. You do not have to import them and then unfollow them
one at a time: leave them out before you import.

The window opens with focus in **Podcasts in this file** (Alt+P), a list with
one row per podcast. Each row starts with what will happen to it, then the
podcast's name and its folder in the file: "Included: Accessible Podcast, in
Tech", or "Left out: Front Burner, in News". There are no checkboxes to hunt
for; the row says it.

- **Space** includes or leaves out the podcast you are on. Cast says the
  outcome and the new count, such as "Left out. 127 of 128 included."
- **Ctrl+A** includes every podcast in the list, and **Ctrl+Shift+A** leaves
  them all out. The **Include All** (Alt+A), **Leave All Out** (Alt+L) and
  **Invert** (Alt+V) buttons do the same. Leaving everything out and then
  including the few you want is often the quickest way through a long list.
- Typing a letter jumps to the next podcast whose name starts with it.
- **Enter** imports what is included.

**Filter podcasts** (Alt+F) narrows the list as you type. It looks at names,
folders and addresses, and every word you type has to match somewhere, so
"cbc news" finds the CBC shows in your News folder. When you pause, Cast says
how many match. Down Arrow takes you into the list. While the list is filtered
the buttons read **Include All These**, **Leave All These Out** and **Invert
These**, and they act on exactly the podcasts shown. So to drop every CBC show
from a thousand-podcast list, type "cbc" and press Alt+L. Press Escape in the
filter to clear it and see everything again; Escape in an empty filter closes
the window.

If your file has folders, **Folder** (Alt+D) shows one of them at a time, with
the folders inside it, and says how many podcasts each holds. Choose a folder
and press Leave All These Out to leave that whole folder behind. A folder
whose podcasts are all left out is not created.

The line above the filter always counts the whole import, not just what the
filter shows, for example "Importing 128 of 140 podcasts into 6 folders." If
you press Import with nothing included, Cast tells you so rather than doing
nothing.

Podcasts you already follow are in the list too, at the end, marked "already
followed" and left out. Including one does not follow it twice; it files the
show into that folder of the file as well as where it is now. One the file
puts at the top level has nothing to bring, and its row starts "Already
followed".

Your choices are for this import only. The next file you import starts with
everything included again.

Your folders come across as folders, exactly as the file has them: folders
inside folders as deep as they go, in the same order, and empty folders too.
Podcasts that sit outside any folder stay at the top level. Folder names with
an ampersand, accents or quotation marks come across as written, and so do
names that another app saved with its punctuation spelled out twice.

A podcast listed twice is imported once, even if one copy has a slightly
different address. If the file puts one podcast in two folders, Cast follows
it once, in the first folder it appears in, and the report says where the
other copy was. Two different podcasts that happen to share a name are both
imported, whether the other one is already in your list or elsewhere in the
same file, and the report points them out so you can check. A line in the file
whose address is not a complete web address, like "http://feed/", is not
imported; the report lists it with the reason.

The first time Cast reads each new podcast, it takes that as a starting
point. You will not be told about hundreds of "new" episodes from shows you
have just brought across, and nothing is downloaded or added to a playlist
because of it. The only exception is what you asked for under "When I follow
a podcast, also fetch" in the podcast's settings.

Reading the OPML file and preparing the import plan also run in the
background, so a long list does not freeze Cast. Subscriptions are added
before the optional reachability check starts. If you asked for that check,
Cast tells you how far along it is as it goes. **Stop Checking** (Alt+T) ends
the check early and keeps the subscriptions already imported. A private feed
that asks you to sign in counts as working.
An address that now opens a web page, a feed with nothing in it, and a host
that turns podcast apps away do not.

When it is done, the **OPML Import Report** window lists anything worth your
attention. It names feeds that did not answer, each with the reason in
plain words, and duplicates it skipped. It lists anything it could not
import, and feeds whose host says they have moved for good. Cast moves each
of those to its new address, and the report lists them. If you have turned
**Follow permanent feed redirects** off (Preferences > Fetching), the report
says the address was left alone instead. Two buttons sit under it:

- **Export Report...** (Alt+E) saves the whole report as a text file.
- **Save Pruned OPML...** (Alt+P) writes your original file back out without
  the feeds that no longer answer, which is a nice way to tidy the list you
  keep elsewhere.

A feed the check finds gone for good (its host says it was removed, or the
address no longer leads to a feed) goes straight to **Needs Review**, where
Cast looks for the podcast's new address. The check's last sentence says how
many went there. A feed that was only slow or busy is not sent; the next
refreshes try it again. This follows **Look for a new address when a feed
stops working** in Preferences, and never happens in Safe Mode.

You can ask about dead feeds again any time with Podcasts > Feed Tools > **Feed Check...**
(Ctrl+Shift+C), in the Advanced profile. Chapter 5, Keeping up without keeping watch, shows you how to
read it.

To go the other way, choose Podcasts > Backup and Transfer > **Export OPML...** (Ctrl+Alt+E,
Standard and above) and save the file. Any other podcast app can read it. Your folders
go into the file as folders, empty ones included, so importing it again, in
Cast or anywhere else, gives you the same arrangement. Inside each folder the
folders are written first and then the podcasts. A file that mixed the two in
another order comes back with the same folders and podcasts in the same
places, just grouped that way.

If you checked the box for it when you installed Cast, pressing Enter on an
OPML file in File Explorer opens Cast straight into the import, and Cast
tells you which file it is opening. A list saved with an ".xml" ending
imports fine through Import OPML too.

### Podcasts that other podcasts recommend

Some of the best finds come from podcasts you already enjoy. Many publishers
list podcasts they recommend, and Cast shows them in **About This Episode**
on the Episode menu, under its Recommended tab. Following one there is a real
follow, with the podcast's proper name and its episodes. Chapter 3, Sit back
and listen, walks through About This Episode.

> **QUILLBert found something:** Most of the podcasts he follows now came from
> that Recommended tab in About This Episode (Ctrl+Shift+A). He follows one, it
> recommends three more, and he has given up counting. Not every podcast sends
> recommendations, so if there's no Recommended tab, this one didn't.

### Your own recordings and audiobooks

Cast can play audio you already have, such as audiobooks, lectures, sermons
or your own recordings. It treats each collection like a podcast, so you get
the same keys, the same bookmarks and the same "pick up where I left off".
They live in the **Personal Audio** place (Ctrl+Shift+U).

1. Choose **Podcasts > Add From > Add Personal Audio...** (Alt+Shift+P) from the main menu.
2. Pick one or more audio files. MP3, M4B, M4A, WAV, FLAC and OGG all work.
3. Type a name for the collection and press Enter.

Each file becomes an episode. Cast keeps its own copy, so moving or deleting
the originals does no harm.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Your own audio**. It covers watched folders too.

#### Folders Cast watches for you

This is one of my favourite parts of Cast. Maybe your voice recorder copies
its recordings to a folder on your computer. Maybe a friend drops lectures
into a shared Dropbox folder, or your audiobooks download into the same place
every time. Tell Cast about that folder once, and from then on anything that
lands there turns up in Personal Audio on its own. Cast tells you when it
arrives, it never brings the same file in twice, and your original stays
exactly where it was. You never have to go and fetch it.

To watch a folder:

1. Choose Tools > **Watched Folders...** (Ctrl+Alt+W), in the Advanced profile. The Watched Folders
   window opens.
2. Press **Add Folder** (Alt+A) and choose the folder, the same way you would
   choose one anywhere else in Windows.
3. The **Watched Folder Settings** window opens for that folder. The choices
   are explained just below, and the ones it starts with are good ones, so
   you can simply press **OK**.
4. Cast says it is watching the folder and has a first look straight away.
   Anything already there arrives now.

Try it with a folder you already have recordings in. Within a few seconds you
will hear something like "New in Voice Memos: Tuesday meeting, 42 minutes".
Press Ctrl+Shift+U to go to Personal Audio, and there it is, ready to play
with every key you already know.

##### What the folder settings mean

The settings page has one row for each choice:

- **Name** (Alt+N) is what Personal Audio calls the files from this folder.
  It starts as the folder's own name.
- **What to do with the original** (Alt+O). *Leave it where it is* is the
  safe choice: Cast keeps its own copy and never touches yours. *Move it into
  Cast's folder* copies each recording first. Cast checks the saved library
  and both files before removing the original. If a save or check fails,
  keep the original until you have reopened Cast and checked playback in
  Personal Audio. When importing a batch, check for earlier successes even
  if Cast reports a problem with a later folder. *Play it from where it
  is* makes no copy at all, which saves space. If that folder is on a drive
  you unplug, the episode says it is unavailable and keeps your place until
  the drive is back.
- **New arrivals** (Alt+A). A new file can simply join Personal Audio, or
  also go to the end of your Play Queue, or also start playing when nothing
  else is.
- **Tell me** (Alt+T). Cast can say each new file by name and length, say
  only how many arrived, or stay quiet. Every arrival goes into
  Notifications whichever you pick.
- **Ignore files shorter than** (Alt+I). Recorders sometimes make a file by
  accident when a button is bumped. Anything shorter than this, in seconds,
  is left out. It starts at 30.
- **Speed** (Alt+P). Lectures and audiobooks often want different speeds, so
  each folder can have its own.
- **Include subfolders** (Alt+S) also watches every folder inside this one.
- **Each subfolder is its own group** (Alt+G). With this on, a folder of
  audiobooks becomes one group per book in Personal Audio.
- **File types to bring in** (Alt+Y). Every kind of audio Cast plays starts
  checked. Uncheck one to leave those files alone, such as raw .wav
  recordings you are still editing.

If you add folders often, you can choose what a new one starts with. In
Preferences (Ctrl+,), the **Data** section has four rows for it: **A new
watched folder's original files**, **When files arrive in a new watched
folder, tell me**, **A new watched folder ignores files shorter than**, and
**A new watched folder includes its subfolders**. Folders you already watch
keep their own settings.

And if you like to decide about everything in one place, turn on **New files
in watched folders also wait in the Inbox**, in the **The Inbox** section of
Preferences. Your new recordings then wait in the Inbox beside new episodes,
as well as being in Personal Audio.

##### Living with your watched folders

The Watched Folders window lists each folder as a sentence: its name, whether
Cast is watching it, how many files it has brought in, when something last
arrived, and where it is. Press Enter on one to go to its files in Personal
Audio. The buttons do the rest, and the Applications key offers them again,
along with **Go to Its Files**, Open Folder in File Explorer and Copy Path.
On that menu, Pause or Resume says exactly which it will do: **Pause
Watching** on a folder Cast is watching, and **Resume Watching** on one you
paused.

- **Folder Settings** (Alt+S) opens that folder's settings page again.
- **Scan Now** (Alt+N) looks at the folder straight away.
- **Pause or Resume** (Alt+U) stops watching for a while, and starts again.
- **Remove** (Alt+M), or the Delete key, stops watching the folder. Cast asks
  first, and the answer starts on No. The files it already brought in stay
  in Personal Audio, and nothing in the folder is touched.

A few things happen without you having to think about them:

- A file that is still being written, such as a long recording copying
  across, is left alone until it has finished. Then it arrives once.
- The same recording renamed, or dropped into two watched folders, is still
  one episode.
- Deleting a file from the folder does not delete the episode. The folder is
  a way in, not a mirror.
- Cast also looks at every folder when it opens and when your computer wakes
  up, so nothing that arrived while it was closed is missed.
- A folder on a network drive is looked at every ten minutes, because
  Windows cannot always tell Cast about changes there. Scan Now is there for
  when you cannot wait. To look at every watched folder at once, open the
  Command Palette (Ctrl+Shift+P) and choose **Scan Watched Folders for New
  Episodes**.
- If a folder goes missing, for example because a drive is unplugged, Cast
  tells you once and keeps watching. Help > Support > Recent Problems keeps a note of
  it.

### Organising podcasts into folders

Once you follow more than a handful, folders help: News, Comedy, Tech, Long
Drives, whatever suits you. They live in the **Podcasts** place
(Ctrl+Shift+S), a tree of your folders with your podcasts inside them.

To make a folder and fill it:

1. Choose Folder > **New Folder...** (Ctrl+Shift+E), type a name and press
   Enter. The Folder menu starts in the Standard profile.
2. Go to a podcast and choose Folder > **Move to Folder...**. It is also on the
   podcast's Shift+F10 menu, under More Actions > Folders and Lineups.
3. Press Tab from **Find folders** to reach the **Folders** tree. Select
   the destination and press Enter or choose **Move Here**.

To narrow the list, type part of a name in **Find folders**
and press Enter to review matches. Your podcast stays put while you check
the tree. Use the arrow keys to choose the right folder, then press Enter
in the tree to move the podcast. If there are no matches, edit the search
or clear it. To move a podcast out of a folder, clear **Find folders**,
choose **Library (top level)** in the tree and press Enter.

After moving, focus stays in the podcast tree on the next podcast in the
folder it came from, or the previous one if you moved the last podcast. If
no podcasts remain there, focus goes to the folder itself.

In the tree:

- **Enter** on a podcast plays its next unplayed episode.
- **Right Arrow** opens a podcast to show its episodes.
- **F2** on a folder renames it.
- **Delete** on a folder removes the folder and moves its podcasts out of
  it. Your podcasts stay.
- **Alt+Up** and **Alt+Down** move a podcast or folder in your own order.

A folder is a good place to listen from, too. A folder always includes any
folders inside it. Press Shift+F10 on one for:

- **Play All Unplayed**, which queues the newest unplayed episode from each
  podcast in it and starts playing. One from each keeps the queue a sensible
  length.
- **Add All to Queue**, for every unplayed episode in it.
- **Arrange** moves the folder among its neighbours. Cast tells you the
  new position, such as "News, 2 of 5".
- **Export This Folder as OPML...**, to share one folder and what is inside
  it with another computer or another person.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Arrange a library that has grown**.

#### Arrange a place, podcast or folder

Start on the row in Places or in the Podcasts tree. Press **Shift+F10**,
open **More Actions**, then **Arrange**, or use **View > Arrange**. Every move keeps the
row selected. The next arrow takes you to its new neighbour. Cast saves
your order with your library.

- **Alt+Up** or **Alt+Down** moves one step. **Alt+Home** goes to the top
  and **Alt+End** to the bottom.
- For a long list, press **Alt+Shift+Home** for **Move to Position...**.
  Choose **Top**, **Bottom** or **Position number**. For a number, press
  Tab, replace the selected number and press Enter. Count visible rows
  from one, within the same parent. Escape keeps your place and order.
  Choosing the current number also leaves the order alone.
- To find the destination by listening, press **Ctrl+X** on a row.
  Nothing leaves the list or goes onto the clipboard. Arrow to another
  row and press **Ctrl+V** to drop after it or **Ctrl+Shift+V** to drop
  before it. **Escape** cancels a pickup. In the tree you can expand
  another folder and drop beside a row inside it. To move a podcast into
  an empty folder, use **Move to Folder...** without picking it up.

For example, pick up Downloads, arrow to Inbox and press Ctrl+V.
Cast tells you where Downloads landed. Hidden and disabled places do
not count. In a text field the usual Cut and Paste keys still edit text.

#### Personalize a place's view

Open a place, then choose **View > Layout > Place View Details...**. Each
place remembers its own settings with the library. Escape leaves everything as
it was. Settings in one place never change another place.

- **Announce counts** includes the number of items in that place's name and in
  Go To. Turn it off if you only want to hear the name.
- **Announce positions after moving** includes the new position in Arrange's
  outcome and the position number in Go To. The number shortcuts still work.
- **Sort episodes** chooses one order for this place rather than changing the
  library default. **Grouping** puts episodes into one list, by show, by the
  podcast's library folder or by publication day (newest days first).
- **Show finished episodes** includes played episodes when the place normally
  contains them. Turning it off does not delete, unplay or download anything.
  Play Queue keeps its queue order; sorting, grouping and the finished filter
  are unavailable there.
- **Published date** chooses the default wording, a short or relative date or
  a full day, month and year. **Length wording** chooses the default, a short
  timecode or time in words.

**Place Columns...** opens the column editor. Move a field up or down, hide
what you do not want, and listen to the sample. Your screen reader reads each
row in that column order.

**Place Row Speech...** sets a spoken order of its own, for when you want to
hear different fields, or the same fields in a different order, from the
columns on screen. The sample row changes as you arrange the fields, and the
episode title is always available. If your screen reader cannot be given a
separate spoken order, Cast says so, and Place Columns still works. **Speak
in Column Order** goes back to reading the columns as shown, without
changing them. Escape in either editor changes nothing, and F1 explains the
control you are on.

These four commands have no keys of their own, so typing in a text box or
using the Arrange keys never changes a view by accident. They are on
**View > Layout**, which is in the Advanced profile, and on a row's own menu
under More Actions > Arrange.

#### Save and switch named layouts

Under **View > Layout**, in the Advanced profile, choose **Save Layout...** and give the current
arrangement a name, such as Bedtime. **Switch Layout...** restores its saved
place order, custom names, pins, list views, launch place and which menu rows
show.
**Export Layout...** saves a named arrangement to JSON; **Import Layout...**
adds a named layout from that file without activating it. Neither transfers
media, credentials or subscriptions, and the imported layout does not run
commands.

**What Have I Changed?...** lists everything you have arranged: moved and
pinned rows, hidden rows, renamed places, saved layouts and other changes.
Select one row to reset just that change, or a list or place to reset all of
its settings, or choose **Reset all active arrangement customizations**.
Removing a saved layout is a separate row, and Cast asks before it removes
one. Cast asks before any reset; Escape or No leaves everything as it was.
Resetting never touches your saved layouts or your library.

#### Hide rows without deleting them

On a New Episodes row, press Shift+F10, open More Actions, then Arrange, and choose **Hide from This Place** to hide
that podcast's episodes in New Episodes. In the Inbox, choose the podcast, episode
or folder you want to hide. Other places retain their own visibility choices.
**Show or Hide Hidden Rows** temporarily reveals rows hidden in that place and
reports how many were hidden. **Restore Hidden Row...** removes that row's hiding
rule entirely. The subscription and files are not removed.

To put a followed podcast away, choose **Podcasts > Archive Podcast...** and
confirm.
Cast hides the podcast from Places and lists, but you still follow it, and
its audio and your place in it are kept. Find can still find it, and the
Play Queue is not changed. **Restore Archived Podcast...** brings it back.
Switching or resetting a layout never brings back an archived podcast.

#### My Commands and context pins

Choose **Tools > Edit My Commands...**, in the Advanced profile. Add a command from the
Command Palette, move it earlier or later, or remove it from your own menu.
The order is yours, and Cast's own menus and keys do not change. Escape
throws away your edits. Importing a layout never runs a command.

On a row, press Shift+F10, open More Actions, then Arrange, choose **Pin Context
Command...** and pick a command. It then comes first on the menu for that
kind of row. Pin another to put it first as well, or choose **Clear Context
Command Pins** to put that menu back the way it was. A pinned command is
dimmed when it cannot run, just as it is elsewhere. Save a layout to keep
your My Commands order and pins together with its view.

#### Pin to Top and undo an arrangement

Choose a single place, folder, podcast in a folder, episode under a podcast,
playlist, Personal Audio recording or Continue Listening item. Press
**Alt+Shift+End**, or press **Shift+F10**, open **More Actions**, then **Arrange**, and choose **Pin to Top**. The row says
**pinned**. It stays above the sorted rows when you change the sort. Use
the same key or choose **Unpin** to put it back among the ordinary rows.

Try pinning two podcasts. On the second, press **Alt+Up**. It becomes the
first pinned podcast. The move keys, numbered positions and drops work
within the pinned or ordinary group. To drop a pinned podcast in a
different folder, unpin it first. A podcast shown in two folders can be
pinned in just one. An episode under a podcast and its row in Continue
Listening can also be pinned separately.

With focus in that list, press **Ctrl+Z** or choose **Undo Arrange**.
You can take back a move, pin, unpin, hide or rename during this session.
After a removal, Ctrl+Z still brings back the removed item first. In an
edit box it undoes typing. Pressing Escape in a dialog leaves the list
as it was.

Pinning changes where a row appears. To keep files during automatic
cleanup, choose **Settings for This Podcast > Storage > Keep downloads**.
You can still remove a downloaded copy yourself.

#### Choosing the order of your podcasts

View > **Sort Podcasts** offers **Ascending (A to Z)**, **Descending (Z to
A)**, or **Custom Order**, and the menu always shows which one is in use.
The first move in the Podcasts tree starts Custom Order from the rows
you see, even in descending order. Picking up a row alone leaves sorting
unchanged. Only a drop in another branch changes the parent.

#### Choosing how the library looks

A long library is easier to move around when it is shaped the way you think
about it. Press **Ctrl+Shift+R** (Folder > Rearrange Library and Inbox). Each
choice in that window takes effect as soon as you make it, so you can try one,
press Escape, listen to the library, and come back. Close keeps everything.

- **Show the library as** decides the shape of the Podcasts place:
  - **Folders first, then podcasts**, the way it starts. Your folders come
    first, then any podcasts that are not in a folder.
  - **Folders only**. Just your folders, closed, so even a library of a
    hundred podcasts is a short list. Podcasts not in a folder get a folder of
    their own at the end, called "Podcasts in no folder". Right Arrow opens a
    folder.
  - **Podcasts only, without folders**. One list of every podcast, with no
    folders in the way.
  - **Folders and podcasts together, by name**. Folders and podcasts mixed in
    one alphabetical list.
- **Sort podcasts by**: title A to Z or Z to A, most unplayed first, recently
  updated first, or your own order.
- **Sort folders by**: your own order (the one Move Up and Move Down make),
  name A to Z or Z to A, most unplayed first, or most podcasts first.
- **Folders start** open, showing their podcasts, or closed until you open
  one.
- **Counts say** how many episodes are unplayed, how many podcasts a folder
  holds, both, or nothing at all, if you would rather hear just the names.
- **Leave out folders with nothing in them** keeps empty folders out of the
  way. They come back the moment you file a podcast in one.
- **Show the Inbox as** is explained in "Folders first in the Inbox" below.

None of these hides a podcast. Whatever you choose, every podcast is still
there, one Right Arrow away at most. The same choices are in Preferences
(Ctrl+,), in the section called **The library**, with the Inbox one in **The
Inbox**. There, Folders start is called **Folders in the library start**, and
Counts say is **Counts in the library say**.

The library section has one more choice, **Show lists that mix podcasts
as**. It
shapes the lists that mix podcasts, such as New Episodes: one flat list,
grouped by podcast, or a folder for each podcast. It only groups the rows; it
never leaves any out.

> **QUILLBee's tip:** A big library gets shorter still with View > Hide Caught-Up Podcasts (Ctrl+Shift+H), which leaves out every
> podcast with nothing unplayed. It's a check item on the View menu, so the same key brings them
> all back. And if the Podcasts place ever looks emptier than you remember,
> that check mark is the first thing to look at.

### Keeping your favourites close

For the podcast that is playing, use **Add to Favorites** in the main
window. To work with the **selected row**, choose a podcast or an episode
and press **Alt+Shift+G**. Press it again to remove that favorite. These
commands are also on the row's menu, under **More Actions > Arrange**.

Open **Favorites** with **Alt+Shift+V**. Press Enter on a podcast to open
its episodes, then Backspace to return. Enter on an episode plays it.
Use the same move and pin keys as in Places to put favorites in your
own order. Delete on a favorite takes it out of this list. You still
follow the podcast, and your saved position and files stay in place.

#### Make a collection for a trip

1. Choose a podcast or an episode. Personal Audio recordings work too.
   Press **Alt+Shift+U**. Choose **New Collection**, type **For the car**
   and press Enter. Escape at either prompt leaves the list unchanged.
2. On another item, press **Alt+Shift+U** and choose **For the car**.
3. In Favorites, press Enter on the collection. Use the Arrange keys
   to put the items in order. Delete removes a member from this collection
   only. Backspace returns to Favorites.

#### Put a shortcut in Places

Press **Alt+Shift+L** on a folder, podcast, playlist or collection.
A shortcut appears in Places. It always opens the current contents.
Use F2 to rename the shortcut, Delete to hide it, or **Go > Places**
to show it again. Hiding it leaves the original alone.

To save Find results, press **Ctrl+F**, type a name or phrase and press
**Alt+Shift+L** in Find. Name the shortcut and press Enter. Cast
looks for fresh matches in your library each time you open it. To save
a filter, choose **Inbox**, **New Episodes**, **Continue Listening**,
**Personal Audio** or **Downloads**. Choose a filter under **View > Show**.
With focus on that place in Places, press **Alt+Shift+L** and name it.

Move **For the car** to the first position with **Alt+Home**. If there
are pinned places, pin it first with **Alt+Shift+End**. Press **Alt+1**
to return there, then Tab to the content. **Alt+1** through **Alt+9**
follow the first nine places you can see, in order. Hidden places do
not use a number. **Ctrl+1** through **Ctrl+9** keep their usual
Window and Quick Actions commands.

### Settings for one podcast

Every podcast can have its own way of doing things: a slower speed for a
fast talker, a louder volume for a quiet one, its own skips. Select a podcast
and press **Ctrl+Alt+,** (Settings for This Podcast). Anything you change
there has a "Use shared default for..." button beside it to put it back. The
shared defaults are in Preferences (Ctrl+,). Chapter 6, Making Cast yours,
walks through both.

### Unfollowing a podcast

Had enough of one? Select it and press **Unfollow** (Alt+U), or press Delete
on it in the Podcasts place. Cast asks first, and if you downloaded episodes,
asks separately whether to delete those too. Changed your mind? Press
**Ctrl+Z** straight away and it comes back with its episodes and your place
in them.

### Spotify podcasts (experimental)

Cast can play podcasts hosted on Spotify. This is early, experimental work.
Its two rows are in Podcasts > Add From, in the Advanced profile. In Simple and
Standard, type "Spotify" in the Command Palette. No unlock code is needed. Before they can play anything,
you need three things:

- a Spotify Premium account, since Spotify only streams to Premium
  members;
- your own Spotify Client ID, from an app you register in the Spotify
  Developer Dashboard with its redirect address set to exactly
  `http://127.0.0.1:43217/callback`;
- the Microsoft Edge WebView2 runtime, which current Windows already has.

With those three in place, use the two Podcasts > Add From rows in this order.

1. **Connect to Spotify...** (Ctrl+Alt+S). Type your Client ID and start the
   sign-in. Your web browser opens on Spotify's own page. Approve it, and
   Cast takes over from there. Your sign-in is kept by Windows.
2. **Browse Spotify Podcasts...** (Ctrl+Alt+V). Type a podcast or episode
   name, arrow to a result, and press Enter to play.

All the usual playing keys work on a Spotify episode. Spotify episodes play
as streams and have no Download, and many Spotify podcasts exist only on
Spotify.
Spotify is switched off in Safe Mode, and the first sign-in asks your
permission before Cast reaches Spotify.

If the sign-in does not finish, the sign-in window says why in one sentence.
**Copy Address** copies the exact redirect address for the dashboard.
**Show Diagnostics** checks your whole setup and lists every step of the last
attempt, and **Copy Diagnostics** puts that report on the clipboard for an
email to support@community-access.org. The report never contains a password or token. The usual
causes:

- a redirect address that is not exactly the one above;
- approving in the browser with a different Spotify account from the one that
  created the app (add it under User Management in the dashboard);
- an account without Premium, which can sign in but not play.

### Where to go next

To practise, Help > Tutorials has **Your own audio**, for Personal Audio and
watched folders, and **Arrange a library that has grown**, for folders,
favorites and unfollowing.

Once you are following a few podcasts, Chapter 5, Keeping up without keeping
watch, shows how their new episodes find you.

## Chapter 5: Keeping up without keeping watch

Following a podcast is the easy part. The fun starts the next morning, when
there is something new waiting. This chapter is about that everyday rhythm:
how Cast finds new episodes, where it puts them, and how you decide what to
hear and in what order. You will meet the Inbox, the Play Queue, playlists,
downloads, schedules and Episode Filters, each explained before you use it.

The chapter starts with the ideas, then the morning routine that uses them,
then each part in turn. Read the first two sections and you can stop there
if you like. The rest is for when you want Cast to fit you a little better.

### How new episodes reach you

Here is the whole picture in a few sentences, the way I would explain it over
coffee.

**Checking.** Cast learns about a new episode by reading the podcast's feed,
the list its publisher keeps. You can ask Cast to check at any time with
Ctrl+F5.
You can also give a podcast a **schedule**, so it checks itself, every hour,
at six in the morning, or around the time the podcast usually comes out.

**New Episodes.** Everything that arrives shows up in the **New Episodes**
place, newest first, from every podcast you follow. It needs no setting up.
It is a good place to browse.

**The Inbox.** The Inbox is where new episodes wait until you decide about
them. You choose which podcasts send episodes there. Then you go through it,
like a pile of post: play this one, queue that one, file one away for the
weekend, and mark the rest played. An Inbox that you empty each morning means
nothing slips past you.

**The Play Queue.** The Play Queue is your "up next" list. When one episode
ends, the next one in the queue starts. You fill it from anywhere with a
single key, Space. In the Inbox you check episodes first, then add them together.

**Playlists.** A playlist is a list you keep and come back to. You can fill
one by hand, or write a few rules and let it fill itself, such as "everything
under twenty minutes that I have not heard".

**Episode Filters.** Some podcasts publish things you do not want, such as
trailers or a daily segment beside the main show. A filter is a rule for one
podcast that keeps those episodes out of your way. It never deletes them.

**Downloads.** Every episode can play straight from the internet. Downloading
keeps a copy on your computer, for listening offline or on a slow
connection, and Cast can do it for you.

### The everyday rhythm

Here is how most mornings go. Try it now with the podcasts you already
follow.

1. Press **Ctrl+F5** (Podcasts > Refresh All Now) to check every podcast you
   follow. Cast tells you how many it is checking, and the answers come in
   podcast by podcast over the next few seconds. If your podcasts have
   schedules, you can skip this step.
2. Press **Ctrl+Shift+F** for New Episodes, or **Ctrl+Shift+I** for the
   Inbox.
3. Arrow through what arrived. Press Enter to play an episode now. In New
   Episodes, Space adds it to the Play Queue. In the Inbox, Space checks it, and
   **Add Checked to Play Queue** on its Shift+F10 menu adds all the checked ones
   together.
4. Press **Ctrl+Shift+Q** whenever you want to see what is lined up in the
   Play Queue. When one episode ends, the next one starts.

That is the whole loop. Everything else in this chapter makes it fit you a
little better.

> **A note from QUILLBee:** An empty Inbox on your first morning doesn't mean
> nothing arrived. Unless you started in the Simple profile, nothing goes to the
> Inbox until you send a podcast there, which "Choosing what goes to the Inbox"
> explains a little further on. Until you do, New Episodes (Ctrl+Shift+F) has
> everything.

### New Episodes

**New Episodes** (Go > New Episodes, Ctrl+Shift+F) shows recent episodes
from all your podcasts, newest first. All the usual episode keys work here:
Enter plays, Space queues, Shift+F10 opens everything else. Delete takes an
episode off this list without touching it anywhere else.

On a morning when you want a clean slate, press the Applications key on the
New Episodes place and choose **Mark All as Played...**. Cast says how many
episodes and podcasts that covers, and asks first.

### The Inbox

The **Inbox** (Go > Inbox, Ctrl+Shift+I) holds the unplayed episodes of the
podcasts you send there. It is a place for sorting, so each episode has a check
box and nothing moves until you say so:

- Enter plays an episode now.
- Space checks or unchecks it. Your screen reader says the new state.
- Delete takes it out of the Inbox. It stays unplayed in its podcast's own
  list.
- **Ctrl+3**, or **Add to Queue** on its Shift+F10 menu, adds just that one to
  the Play Queue.
- Shift+F10, More Actions, Add To and **File to Inbox Folder...** puts it aside
  for later, which the Inbox folders section explains. This starts in the Standard
  profile.
- **Mark All as Played...**, on the Inbox place's Applications key menu,
  marks every episode the Inbox lists as played, after asking. To empty the
  Inbox and keep the episodes unplayed, use Clear Inbox.

Nothing you do in the Inbox removes an episode from your library. When Cast
opens and something is waiting in the Inbox, that is where it starts you.

#### Choosing what to hear

1. Arrow through the Inbox. Press Tab to read an episode's show notes, and
   Shift+Tab to come back.
2. Press **Space** on each episode you want to hear. It is checked, and it stays
   where it is. Press Space again to uncheck it.
3. Press **Shift+F10**. With anything checked, these three are at the top:
   - **Add Checked to Play Queue** adds them in the order of the list. Cast says
     how many it added, and how many were there already. They stay in the Inbox.
   - **Add Checked to Play Queue and Clear the Rest...** adds them and empties
     the Inbox. Cast asks first, and says how many it will
     add and how many it will clear.
   - **Uncheck All** starts you over.
4. Press **Ctrl+Shift+Q** for the Play Queue.

**Ctrl+Z** takes back either one in a single step.

The same commands are on the Inbox place's Applications key menu and in the
Command Palette. Checks stay while you sort, filter or visit another place. They
are gone when you close Cast. An episode that leaves the Inbox loses its check.

**Clear the Rest** leaves the Inbox empty: the episodes you checked go to the
queue, and the others go back to their podcasts. If a filter is hiding some of
what will be cleared, the question says how many.

#### Clearing the Inbox

Press the Applications key on the Inbox place and choose **Clear Inbox...**. It
clears the episodes you can see, so a filter or a folder narrows it. Cast asks
first, and warns you if any are checked but not queued. Cleared episodes stay
unplayed in their own podcasts, and downloads do not change. Ctrl+Z brings them
back.

#### Two settings for a quicker Inbox

Both are in **Preferences > The Inbox**, and both are off until you turn them on.

- **Take an episode out of the Inbox when I add it to the Play Queue.** Ctrl+Z
  undoes both steps together. This is only for episodes you add yourself. One
  that Auto-Queue or a watched folder adds stays in the Inbox, so you don't lose
  one you have never looked at.
- **Go to the Play Queue after clearing the Inbox.** If the queue is empty, Cast
  stays where it is and says so.

If you would rather be walked through it, Help > Tutorials has a lesson called
**The Inbox**. It finishes by catching a new episode from its notice.

#### Choosing what goes to the Inbox

There are two ways to run the Inbox. **Which podcasts go to the Inbox**, in
**Preferences > The Inbox**, chooses between them.

**Only the ones I mark.** This is how the Standard and Advanced profiles start.
Nothing goes to the Inbox until you say so, one podcast at a time:

1. Go to a podcast.
2. Press Shift+F10, open More Actions, then New Episodes.
3. Choose **Route New Episodes to Inbox**.

From then on its new episodes wait in the Inbox. The same row now reads **Stop
Routing to Inbox**, to turn it off.

**Every podcast except the ones I leave out.** This is how the Simple profile
starts. To leave a podcast out, choose **Keep This Podcast Out of the Inbox** in
the same place on its menu. To bring it back, choose **Put Back in the Inbox**.
When you follow a new podcast this way, only its newest episode goes to the
Inbox. Older ones stay in the podcast's own list.

Settings for This Podcast (Ctrl+Alt+,) has the same switch for one podcast. If
you already chose an Inbox setting or marked podcasts for the Inbox, choosing
Simple leaves your choice alone. Leaving Simple does not change it back.

#### Inbox folders

Sometimes you want to keep an episode without hearing it today: a long
interview for the weekend, a cooking episode for when you are in the
kitchen. Inbox folders hold those. They belong to the Inbox and are separate
from your library's folders.

1. In the Inbox, go to an episode, or select several.
2. Press Shift+F10, open **More Actions**, then **Add To**, and choose **File to
   Inbox Folder...**. This starts in the Standard profile.
3. Press Tab to reach the tree, choose a folder and press Enter. To make
   a folder, select its parent, choose **New Folder...**, give it a name
   and confirm. Check that the new folder is selected, then choose
   **Move Here**.

To narrow the tree, type in **Find folders**. Enter there takes you to the matches for
review. Press Enter in the tree to file the episodes. To return them to
**Inbox (top level)**, clear the search first and choose that row.

With several episodes selected, Cast asks once for all of them. Once you file
an episode from a podcast, Cast remembers the folder and files that podcast's
later episodes there too, and tells you it has done so.

To look in one folder, use **Folder > Inbox Folder...**
(Ctrl+Shift+O), or
**Inbox Folder...** on the Inbox place's Applications key menu. Deleting an
Inbox folder moves its episodes up a level. It never removes them.

**Let Cast copy your library's folders.** If your podcasts are already sorted
into folders, the Inbox can follow the same plan. Turn on **Copy podcast
folder structure to Inbox** in **Preferences > The Inbox**, and each new
episode that arrives in the Inbox is filed under a copy of its podcast's
folder, parent folders and all: an episode from a podcast in News, then
Local, lands in the Inbox's own News, then Local. It starts off. Episodes
already in the Inbox, and ones you filed yourself or that Cast remembered for
a podcast, stay where they are. Turning it off stops the copying; it never
moves or removes anything.

**See the Inbox as a tree.** Check **Folder > Inbox Folder Mode** to show the
Inbox as its own folder tree, with episodes inside their folders. Right Arrow
opens a folder and Left Arrow closes it. Uncheck it to go back to one list of
episodes. With no Inbox folders yet, Cast shows the list either way.

**Filter the Inbox.** While you are in the Inbox, a **Filter episodes** box
sits just above the list; press Shift+Tab from the list to reach it. It has
no Alt key of its own, because every letter of "Filter episodes" already opens a
menu or reaches a control. Type part of an
episode's title or a podcast's name and the Inbox narrows as you type. In the
tree, Cast keeps the matching episodes and the folders they are in, opened
for you; if nothing matches, the one row says "No matching Inbox episodes".
Clear the box to see the whole Inbox again. Filtering never moves or removes
anything.

#### Folders first in the Inbox

When a lot arrives at once, a long Inbox is easier to take in by folder. Press
**Ctrl+Shift+R** and choose **Show the Inbox as**:

- **Every episode in one list**, the way it starts.
- **Folders first, then episodes**. The Inbox begins with a row for each of
  your library's folders that has something new, such as "News, folder, 5 in
  the Inbox", and then lists the episodes from podcasts that are not in a
  folder. Press **Enter** on a folder row to see just its episodes, and
  **Backspace** to come back to the folder row.
- **Folders only**. Just the folder rows, with one more called "Podcasts in no
  folder" for everything else.

These are the folders your podcasts live in, the same ones as in the Podcasts
place. Inbox folders, the ones you file single episodes into, are separate and
still work as described above.

#### Keeping the Inbox tidy

An Inbox that keeps everything forever turns into a second library. To stop
that, open Preferences > The Inbox and set two limits:

- **Inbox: keep at most** a number of episodes. Leave it at 0 for no limit.
- **Inbox: drop episodes older than** a few hours up to two weeks.

Any podcast can have its own limits in Settings for This Podcast
(Ctrl+Alt+,), so a daily news show can keep three while a weekly one keeps
everything.

Trimming never deletes anything. A trimmed episode stays unplayed in its
podcast's own list, downloaded file and all. Episodes you have started,
queued, or filed into an Inbox folder are never trimmed and do not count
toward the limit.

Now and then a publisher re-issues an episode, with a corrected file or a
new cut. If that episode had been trimmed from your Inbox, Cast brings it
back and tells you: "Episode 42 was re-published by The Daily, so it is back
in your Inbox." Episodes you have played, started, queued or filed stay where
they are. A few podcasts re-issue their whole back catalogue every time they
tidy their feed. For one of those, turn off **Treat re-published episodes as
new** in its Settings for This Podcast, and old episodes stop coming back.

### The Play Queue

The **Play Queue** (Go > Play Queue, Ctrl+Shift+Q) is what plays next. Fill
it in the morning and Cast plays one episode after another until it runs out.

Ways to add to it:

- Press **Space** on an episode in any list except the Inbox.
- In the Inbox, check episodes with Space, then choose **Add Checked to Play
  Queue** on the Shift+F10 menu.
- Press **Shift+Space** on any episode to play it next, straight after the
  one that is playing. **Play Next** on an episode's menu (Shift+F10) does the
  same.
- On a folder in the Podcasts place, choose **Add All to Queue** for every
  unplayed episode in it.
- In the Notifications window, choose **Add to Queue** on a new-episode
  notice.

Several at once? Select them with Shift and the arrows, or Ctrl+Space, then
press Space or use the menu. Chapter 2, Finding your way around, has more on
working with several episodes at once.

To play one podcast straight through without filling the queue, use **Play in
This Order**, in Chapter 3.

While the queue is playing, you can move through it from anywhere. These
are on Playback > Play Queue Run:

- **Next in Queue** (Ctrl+Alt+Down) skips to the next episode.
- **Previous in Queue** (Ctrl+Alt+Up) goes back one.
- **Mark as Played and Next** (Ctrl+Alt+Shift+Down) finishes this one for good
  and moves on. I use this one for news I have heard enough of.

In the queue itself, Delete takes an episode out of the queue. It stays in
your library. An episode Cast put there for you, rather than one you added
yourself, says why at the end of its row: "queued by Auto-Queue", "queued by
your listening run" or "queued by a watched folder". So you always know where
an episode came from.

The Applications key on the Play Queue place offers:

- **Clear Entire Queue...**, which asks first.
- **Play Queue Shuffled**, for a change of pace.
- **Save Lineup...** and **Apply Lineup...**, which save the queue's order
  as a QUILL Lineup and put one back at the front. Lineups, below, explains
  them.
- **Arrange in the Play Queue Window...**, for marking, grouping and moving
  several episodes at once. Arranging a long queue, below, explains it.

When you just want something to listen to, open the Command Palette
(Ctrl+Shift+P) and type "unplayed". **Play an Unplayed Episode (newest)** plays
the next unstarted episode in your queue if there is one, then looks in the
Inbox, then everywhere else, and picks the newest you have not started.
**Play an Unplayed Episode (oldest)** looks in the same order but picks the
oldest, which suits a podcast you are working through from the start.

Press **Shift+F10** or the **Applications** key on an episode in the Play
Queue for its menu. **Move to Top** sends it to the front of the queue
without starting it, and Cast says "Moved ... to the top of the Play Queue."
**Move to Bottom** sends it to the end. Each is dimmed on the episode that is
already there.

**Remove from Play Queue** is on an episode's menu in any list, whenever that
episode is queued, so you can take it out from the Inbox or a podcast without
going to the queue first. It leaves the episode, its download and anything
playing alone.

#### Arranging a long queue

For more than one move at a time, choose **Arrange in the Play Queue
Window...** on an episode's menu in the Play Queue, or on the Play Queue's own
menu (the Applications key on Play Queue in Places). The Play Queue window
opens on the episode you were on, and Escape brings you back to the place
with your new order. In the window:

- The list reads the whole queue in play order. Shift and the arrows, or
  Ctrl+Space, select several episodes, and every action takes all of them.
  Enter plays the selected episode now.
- **Shift+F10** or the **Applications** key opens the row's menu: **Play
  Now**, **Move Up**, **Move Down**, **Move to Top**, **Move to Bottom**,
  **Mark for Move**, **Move Marked Above**, **Move Marked Below** and
  **Remove from Play Queue**. In this window's list, Ctrl+Home sends the
  selection to the top of the queue, Ctrl+End to the bottom, and Delete
  removes it.
- The same actions are buttons. **Mark for Move** (Alt+M) picks a selection
  up; select where it should go, then **Move Marked Above** (Alt+A) or **Move
  Marked Below** (Alt+B). **Move to Bottom** (Alt+V) sends a selection
  straight to the end.
- **Sort Oldest First** (Alt+O), **Sort Newest First** (Alt+N) and **Shuffle
  Selected** (Alt+H) rearrange just the episodes you selected, in the places
  they already hold.
- **Group by** (Alt+G) lists the queue by podcast or by library folder. It is
  the same choice as **Group the Play Queue by** in Preferences > The window.
  The play order does not change, and each group header says what it is:
  "News, group, 4 episodes". The Play Queue place itself always stays one
  list in play order unless you open its optional folder view.

A group header stands for its whole group. On a header, **Move to Top** and
**Move to Bottom** move every episode in the group together, in the order they
were in. **Mark for Move** on a header picks the whole group up; select another
header or an episode, then **Move Marked Above** or **Move Marked Below** puts
the group there. Cast tells you how many episodes moved.

#### Filtering the queue and browsing folders

Above the Play Queue list sit a **Filter episodes** box and a **Queue
View** button. Press Queue View, check **Copy Podcast Folder Structure**,
then press Queue View again and choose **Folder Tree**. A window opens with
the queue sorted into your podcast folders. While Folder Tree is chosen,
Ctrl+Shift+Q opens that window again. Its **View** button switches between
**Folder Tree** and **Flat List**; neither changes what plays next. Right
Arrow opens a folder and Left Arrow closes it, and episodes from podcasts
in no folder are at the top level. Folder Tree is dimmed when your library
has no folders.

Type part of an episode or podcast name in **Filter episodes**. Cast shows
only matching episodes and the folders that contain them. Clear the filter
to see the whole queue. Position numbers still refer to the whole Play
Queue. With a filter active, a folder action applies only to its matches.

If you would rather be walked through it, Help > Tutorials has a lesson called
**The Queue**. It covers lineups and expiry as well.

#### Sending a podcast straight to the queue

For a podcast you never skip, there is no need to queue each episode by
hand. Choose **Auto-Queue New Episodes** on the podcast's menu (Shift+F10).
Its new episodes go straight into the Play Queue when they arrive and skip
the Inbox. **Stop Auto-Queueing New Episodes** on the same menu turns it off.
You can also check it in the podcast's Settings for This Podcast.

Starting a series from the beginning? In the same window, set **Auto-Queue
takes the** to **Oldest unplayed episode**. Cast then queues the podcast one
episode at a time from the start, instead of the newest first.

#### Lineups

A lineup is the order you like to listen in on a particular day: news first,
then the comedy, then the long interview for the drive home. Arrange it once
and have it back whenever you want.

1. Arrange the Play Queue the way you like it.
2. Press the Applications key on the Play Queue place and choose **Save
   Lineup...**.
3. Type a name, such as "Tuesday", and press Enter. Cast says "Saved lineup
   Tuesday: 5 episodes, in this order."

Next Tuesday, choose **Apply Lineup...** and pick the name. The lineup's
episodes that are still unplayed move to the front in your order,
and the rest of your queue waits behind them. Nothing is thrown away. Cast
tells you how many it applied and how many it skipped because you had
already heard them. Saving under a name you already used replaces that lineup.

A lineup you save here is a **QUILL Lineup**, the same kind Chapter 9 is
about, so you can open it with Ctrl+U, rename it, rearrange it, give it rules,
and see it in Quill Radio too. Apply Lineup offers every Lineup that has
episodes, including ones built by rules. If you saved lineups in an earlier
version of Cast, they were playlists; Cast copies each one into Lineups once,
and leaves the playlist where it was in Playlists.

#### Saving the queue as a playlist file

In the Advanced profile, choose **Edit > Export Listening Queue...** to save the queue, in order, as an
XSPF playlist. Many other media players can open one. The file lists the
episodes; it does not hold their audio.

#### Letting old episodes expire

A daily news podcast goes stale fast. Yesterday's headlines sitting in your
queue take a turn they do not deserve. To have Cast take old episodes of a
podcast out of the queue:

1. Press Shift+F10 on the podcast, open More Actions, then Episodes, and choose
   **Queue Expiry...**.
2. Pick how long an episode may wait, from a day up to a month, or Never.
3. Press OK. Cast tells you what you chose.

Never is where every podcast starts. The shared choice for all podcasts is
**Expire from the queue** in Preferences > The Inbox.

An expired episode is not deleted. It moves to **Recently Expired** (Go > Recently Expired, Ctrl+Shift+X), where it waits a week with its position and
its downloaded file. This place is hidden from the Places list until you
show it with Go > Places... (Ctrl+Shift+G). On an episode there, choose **Restore to the Play
Queue** to bring it back with a fresh start, or **Forget This One** to let
it go. The place's own menu offers **Restore All to the Queue**.

> **QUILLBee's shortcut:** You don't have to show Recently Expired in the
> Places list to look in it. Ctrl+Shift+X (Go > Recently Expired) goes
> straight there, even while it's hidden.

### When Cast looks for new episodes

Until you tell it otherwise, Cast checks when you ask. There are three ways
to ask:

- **Ctrl+F5** (Podcasts > Refresh All Now) checks everything you follow.
- **F5** (Podcasts > Refresh Feed), or **Refresh Feed** on a podcast's menu,
  checks only the selected podcast. It is a Quick Action too.
- **Refresh All Now** on the Podcasts place's Applications key menu does the
  same as Ctrl+F5.

When you press Ctrl+F5, a progress window shows how many feeds have been checked.
The checks run in the background, so you can keep using Cast. Closing the
progress window hides it but does not stop the run. **Stop remaining checks** cancels feeds that have
not started; a check already in progress finishes.

A check you asked for always answers, even when nothing is new.

To have Cast check without being asked, open Preferences > **When Cast
opens**. **Check when Cast opens** looks once at start-up, and **Check when
the computer wakes** looks once after sleep. **Catch up on a missed check at
the next launch** is on to begin with, so a check that was due while Cast was
closed still happens.

The quickest way to keep everything up to date is one setting. Open
Preferences, choose **Fetching**, and set **Refresh all podcasts
automatically** to **When Cast opens**, or to every 1, 2, 4, 6, 12 or 24
hours. Cast refreshes two feeds at a time in the background and says one
sentence when it has read them all: how many new episodes arrived and how many
feeds could not be read. **Off** goes back to checking only when you ask.
The setting writes the schedule described next, so a podcast or folder with a
schedule of its own keeps it, and if you have built a schedule this setting
cannot name, it reads **Your own schedule** and leaves it alone.

For checking through the day, give your podcasts a schedule, which comes
next. A scheduled check only speaks when something new arrived. Checking
reads the list of episodes. It downloads nothing unless you have asked for
automatic downloads.

If you also run Quill Radio, the two apps share the record of when each feed
was checked, so neither asks the publisher twice.

If you would rather be walked through it, Help > Tutorials has a lesson called
**When Cast looks for new episodes**. It covers schedules, pausing a podcast,
Feed Check and quiet hours.

#### Giving a podcast a schedule

A schedule decides when Cast looks at a podcast on its own. There is one
shared schedule for all your podcasts, and any podcast can have its own.

To set the shared one:

1. Open Preferences (Ctrl+,) and choose **Fetching**. Make sure **Look for
   new episodes on a schedule** is checked. While it is off, Cast only
   checks when you ask or when Cast opens.
2. Press **Change Schedule...**. The button says what the schedule is now.
3. In **Kind of schedule** (Alt+K), choose one of five:
   - **Manually only**: Cast waits for you.
   - **Every so often**: such as every 45 minutes or once a day. Set the
     number in **Every** (Alt+E) and the **Unit** (Alt+N), or pick from
     **Quick pick** (Alt+Q).
   - **At set times**: such as 6:00 and 18:00. Type up to six times in
     **Times of day** (Alt+T), separated by commas, and check days under **On
     these days** (Alt+D). No days checked means every day.
   - **Around when it usually publishes**: Cast learns when the podcast
     tends to appear and looks closely then. This is the one I use for my
     daily shows. The window tells you what it has learned. **Pin This
     Pattern** (Alt+P) keeps that pattern fixed, and **Reset Learning**
     (Alt+R) starts again.
   - **Follow the publisher's hint**: uses what the feed says about how
     often it changes.
4. Press **OK**.

Set times and days follow your Windows clock. A 06:00
check stays due at six in the morning when the clocks change. If the clock
jumps from 02:00 to 03:00, a 02:30 check becomes due at 03:30 that day.
When an hour repeats, the check is due the first time only. Cast also
learns the local day and hour of publication, even if the feed lists times
in another time zone. In **Feed Check**, "today" and "tomorrow" refer to
your local dates. Quiet Hours can still delay a check.

To give one podcast its own schedule, press Shift+F10 on it, open More Actions,
then New Episodes, and choose
**Change Schedule...**, or use **Check for new episodes** in its Settings for
This Podcast. When you save, Cast reads the schedule back in one sentence:
"The Daily now checks: at 06:00 and 18:00, weekdays."

A new schedule starts working the moment you save it; you do not need to
restart Cast. If **Look for new episodes on a schedule** is off, Cast says so
in the same sentence, because every schedule waits on that check box. Saving a
schedule never turns it on for you.

Scheduled checks wait for the end of Quiet Hours unless you check **Check
during Quiet Hours** in Preferences > Fetching.

#### Pausing a podcast

A podcast between seasons, or one that has finished, does not need checking.
Press Shift+F10 on it, open More Actions, then New Episodes, and choose **Pause
Updates for This Podcast**. Cast
stops checking and downloading it on its own, and everything you already
have stays. Refresh All Now and Refresh Feed still check it when you ask. **Resume Updates
for This Podcast** on the same menu wakes it up again.

#### Feed Check

Sometimes a podcast moves house or stops publishing, and its feed stops
answering. When you wonder which of your sixty podcasts has gone quiet, open
**Podcasts > Feed Tools > Feed Check...** (Ctrl+Shift+C), in the Advanced
profile.

A podcast that has moved house properly usually leaves a forwarding address.
Cast follows it and saves the new address, so from then on it reads the new
one directly and the show is not lost if the old host later stops forwarding.
It says so once when it happens. A podcast with a saved username and password
is never moved to a different host this way. To keep an address exactly as
you typed it, turn off **Follow permanent feed redirects** in Preferences >
Fetching, for every podcast or just one.

1. Focus is in **Your feeds, worst first** (Alt+W). Failing feeds come first,
   then feeds that are empty, then quiet ones, then healthy ones.
2. Read from the top and stop when the rows turn healthy. A failing row says
   why, in plain words, and each row says when Cast will check it next. The
   "last new episode" column is the date of the podcast's newest episode, so
   a show that stopped years ago says so.
3. On a failing row, press **Retry** (Alt+R). To try every failing feed
   again, press **Retry All Failed** (Alt+F).

The reasons you may hear:

- **The host no longer has a feed at this address**, or **has removed it for
  good**. The podcast has probably moved or ended.
- **This podcast's web address no longer exists.** The website's name has
  lapsed.
- **The podcast's site is refusing every connection**, or **the site's
  secure connection is broken**. The site itself is broken.
- **The site's security certificate could not be verified.** Usually the
  site's fault, but not always. See "Feeds over http and https" below.
- **This address returns a web page, not a podcast feed.** The address now
  leads somewhere else entirely.
- **The feed is there, but it has no episodes.** The publisher has emptied
  it. These rows read "Empty".
- **The publisher has locked this feed.** It may now need a paid
  subscription.
- **The feed's host is refusing podcast apps.** This is usually a bot check
  that only the publisher can switch off.
- **This feed needs a sign-in.** Use Feed Credentials on the podcast's menu.
- **The host took too long to answer**, or **is having trouble right now**.
  This usually passes by itself.

- **Episodes gone: the feed loads, but its newest episodes no longer
  download.** The feed looks fine, but the publisher has taken its episodes
  down or moved them. Once a day at most, after a refresh, Cast opens the
  newest episode's first kilobyte to check, and the second only when the
  first does not start.
- **In review, not refreshed.** The podcast is waiting in Needs Review (see
  "When a podcast moves" below). These rows come first.

For a podcast that has moved, ended up somewhere unexpected, emptied its feed
or lost its episodes, press **Find New Address...** (Alt+N). It is the same
command as Find New Address on the podcast's own menu, described next.

#### When a podcast moves

Podcasts change hosts all the time, and the old address often stops working
without saying where the show went. Cast looks for it, and asks you before it
changes anything.

**Needs Review.** A podcast Cast has found a new address for waits in **Needs
Review**, at the top of your podcasts, with a count: "Needs Review (3)". Like
Favorites, it lists podcasts without moving them, so each one also stays in
its own folder. Each row under it reads like this: "Saints Podcast: moved to
feeds.libsyn.com. Suggested. 152 episodes, newest 8 December 2026." Enter on
Needs Review, or on a podcast under it, opens **Review Feed Repairs** on that
podcast, and the Applications key offers the same. Needs Review disappears
when nothing is left in it.

A podcast in Needs Review is not refreshed: Refresh All, the check at startup
and the background check all pass it by, because its feed has already failed
for good. Refresh on the podcast's own menu still reads it. When a refresh
you asked for finishes, its last sentence says how many wait, such as "7
feeds have moved; they are in Needs Review."

**Find New Address.** On any podcast's Applications key menu, **Find New
Address...** looks for where the show went, now: in the podcast directories'
own records of it, on the show's website, and by its name. A name alone is
never enough: "The Daily Podcast" is not the New York Times' "The Daily". Cast
reads every feed it finds to make sure it answers and its episodes download.
Then it says what it found in one sentence. If it found somewhere, the podcast
goes into Needs Review; if not, it says "No new address was found. The show
may have ended." A private feed's address is never sent to a podcast
directory, so for one of those Cast looks only on the show's own website, and
Add Podcast can search for the show by name.

**Cast also looks by itself**, in two cases:

- a feed has failed for good (removed, a web address that no longer exists, a
  web page where the feed was) three checks in a row over a week; or
- a feed still loads, but its newest two episodes no longer download, and
  they are still gone a day later.

When it finds something, it says once, "... In Needs Review." Turn this off
with Preferences > **Look for a new address when a feed stops working**.

#### Review Feed Repairs

In the Advanced profile,
**Podcasts > Feed Tools > Review Feed Repairs...** (Ctrl+Alt+Shift+O) lists every podcast
in Needs Review, with what Cast found for each: a new address and how sure
Cast is ("suggested" or "a possible match"), or that it found nothing and the
show may have ended.

- **The list** reads one podcast a row. Below it, **Findings** (Alt+F)
  explains why, under a heading for each question: what happened to the old
  feed, what Cast found, the evidence, old and new side by side, your
  listening history, and anything to know before you update.
- **Update to New Address** (Alt+U, or Enter on a row) switches the podcast
  to the new address. What you have heard, downloaded and stopped part way
  through carries over, and Cast says how many episodes matched. Episodes are
  matched by their own ID, then by the audio file's name, then by title and
  date, so the new feed does not arrive as a flood of "new" episodes.
  **Ctrl+Z** puts the old address back.
- **Keep Old Address** (Alt+K) leaves it alone and refreshes it again. Cast
  does not suggest a new address for it for a month, unless you ask with Find
  New Address.
- **Remind Me Later** (Alt+L) takes it off the list for a week.
- **More Actions...** (Alt+M, or the Applications key on a row) has the rest:
  Choose Another Address, Enter Address (when you know it), Open the Show's
  Website, Copy Findings, Look Again, Keep Old Address and Don't Suggest
  Again, Undo Last Update, and Stop Following This Podcast.

Nothing changes until you choose. A private feed's sign-in is never sent to a
new address, and the findings say so when the old feed was private.

Opening Feed Check checks nothing by itself. **Copy Feed Address** (Alt+C)
puts a row's address on the clipboard. On a row, the Applications key also
offers **Check Now**, **Find New Address...** and **Change
Schedule...**. A failing feed is not given up on: Cast keeps trying.

Checking is kind to your connection. After the first time, Cast asks each
host whether the feed has changed, and a feed that has not changed costs
almost nothing to check. A plain "http" address is tried over a secure
connection first. Feed checks also run on their own, so a big check never
holds up a download or anything else you are doing. If a feed is so large
that Cast cannot read all of it, Player Information says so; the newest
episodes are always there.

#### Feeds over http and https

Most podcast addresses start with "https". That means the feed travels to
you encrypted, and Cast can check it really came from the podcast's site.
Some long-running shows, often small and independent ones, still use a plain
"http" address. Cast plays those too.

- **https comes first.** When an address starts with "http", Cast asks for it
  over https anyway, and only uses plain http when the secure way does not
  work. Many sites quietly support both, so you get the secure one without
  doing anything.
- **You can tell which one a podcast uses.** Player Information says **Feed:
  not encrypted (plain http)** for a podcast that really is on plain http. It
  says nothing about the rest, so the line only turns up when it matters.
- **Your password is never sent over plain http.** If a podcast needs a sign-in
  and the secure connection says no, Cast stops there and tells you. It does
  not try again in a way that would send your username and password where
  anyone on the network could read them.
- **Certificates are checked the way Windows checks them.** Cast trusts the
  same certificates Windows does, so a site that opens in your web browser
  should open here too. The same check covers everything else Cast reaches:
  podcast searches, episode downloads and Check for Updates. Wherever a
  certificate cannot be verified, Cast says it in the same words.

When a feed will not load:

1. Open **Feed Check** and read the reason on the podcast's row.
2. If it says the security certificate could not be verified, check that
   this computer's date and time are right, then run Windows Update. An out
   of date clock is the most common cause.
3. At work, or with security software that inspects secure connections, ask
   whoever looks after the network. That software has to be trusted by
   Windows for Cast to trust it.
4. If the site really is broken, nothing on your side will fix it. **Find
   New Address...** may find the show somewhere else.

### Being told about new episodes

Cast keeps a list of what it has told you, so the episode that arrived while
you were in your email is still there when you come back. There are three
ways to look at it.

- **The Notifications place** (Go > Notifications, Ctrl+Shift+N). Newest
  first. Enter goes to what a notice is about, and Delete removes the
  notice. The place's Applications key menu offers **Mark All as Read**,
  **Clear List** and **Open in a Window...**.
- **The Notifications window** (Help > Messages and Progress > Notifications,
  Ctrl+Alt+Shift+F3). On a new-episode notice, the row's menu offers **Play
  Now**, **Add to Queue**, **Go to the Podcast** and **Mark Read**.
- **The status bar's Notifications cell**, which counts what is unread.
  Press F6 to reach the status bar, and Enter on the cell opens the window.

In either list, a new-episode notice answers two keys of its own, so you
never need to chase a pop-up before it disappears. **Ctrl+Enter** plays the
new episode straight away, and **Space** adds it to the Play Queue.

How loudly Cast tells you is up to you. In Preferences > **Telling you**,
**When new episodes arrive** offers three choices. **Quietly**, where Cast
starts, adds the episodes to Notifications and says nothing. **Notify me**
also shows a Windows desktop notification with a short sound. **Not at all**
keeps no record. Either way the episodes still arrive. The same section has a
switch for each kind of notice, if you want to hear about some things and
not others. Each one starts with **Tell me about:**, followed by a new
episode, a feed that keeps failing, a podcast that has gone quiet, a download
you started finished, the sleep timer's last minute, or a personal audio
import finished. Turning one off only stops the notice. The episodes still
arrive, download and queue as usual.

**Pop up a notification when a transcription finishes** (Alt+H), in the
same section, starts on. If you turn it off, the transcript is still listed
in Notifications.

Press Enter on a finished transcript in Notifications to open it in the
transcript reader, where you can find, copy, save or open it in QUILL. If a
notice says the transcript file cannot be read, keep the original file and
use a backup if you have one. Enter on a failed transcription or model
download opens **Progress** on that attempt: read **Details**, and choose
**Retry** if it is offered. **Ctrl+Shift+PageUp** opens Progress at any time.

**Activity** (Shift+F9) also lists recent speech model downloads, even after
you restart. To remove a download from the list, select it in Progress and
choose **Forget**; the model stays installed.

If a busy morning brings a flood of announcements, **At most this many
spoken announcements an hour** sets a ceiling. Anything over it is folded
into one summary instead of being said twenty times. Two more rows, which
any podcast can set for itself, tell you when something may be wrong:
**Tell me if this podcast goes quiet for** a number of weeks, and **Tell me
after this many failed checks**. Leave either at 0 and it never says
anything.

A podcast can even have a sound of its own. In Settings for This Podcast,
under Announcements, choose a sound in **Play this sound when it publishes**,
and that podcast's new episodes play it instead of the usual sound. The
sounds come from your sound pack.

For a podcast you really care about, choose **Announce New Episodes** on its
menu. When a scheduled check finds something new from it, Cast says the
episode names out loud and in braille. **Stop Announcing New Episodes** turns
it off.

#### Quiet hours

You do not want Cast talking to you at two in the morning about a new
episode. **Tools > Quiet Hours...** (Ctrl+Alt+Shift+Z) sets a time when Cast
stops speaking on its own. It starts at 22:00 to 07:00, and the time can
cross midnight.

During quiet hours, downloads still run and nothing is lost. Announcements
wait, and the notices are there in Notifications in the morning. Anything
you press a key for still answers, and failures always speak. Quiet hours
are shared with the other Quill listening apps, so you set them once.

### Downloading episodes

You can play any episode without downloading it. Cast streams it. Downloading
keeps a copy on your computer, for listening offline, on a slow connection,
or without a pause at the start.

On an episode's menu (Shift+F10):

- **Download Episode** downloads that one.
- **Pause Download** and **Resume Download** appear while it is downloading.
- **Remove Downloaded Copy** deletes the file and keeps the episode. You can
  download it again later.

The episode's Status says where its audio is: "Downloaded", "Downloading",
"Queued", "Paused" or "Streaming". A download that stopped says "Download
failed, will stream:" and why, such as a full disk. A downloaded file that was
deleted or moved outside Cast says "File missing, will stream"; Download
Episode gets it again. When the publisher has taken an episode down, the
download says the episode is no longer on the publisher's server, and Cast
does not keep trying.

On a podcast's menu, **Download All Episodes** downloads everything it has
not got yet, and **Remove All Downloads...** deletes its files and keeps its
episodes and your place in them.

Started streaming something you now want to keep? Press **Ctrl+Alt+K**
(Episode > Keep This Episode) and Cast keeps it as a download, often without
fetching it again.

Now and then a podcast moves its audio, or a download comes out cut short or
silent. You do not need to unfollow and follow again. Press Shift+F10 on the
episode and choose **Refresh Episode Audio...**. Cast reads the podcast's feed
again, tells you whether the address changed, asks once (because it will
download the episode again), and then fetches a fresh copy. Your place, your
played mark and your notes stay exactly as they were. It is also in the
Command Palette (Ctrl+Shift+P).

To watch what is downloading, go to **Downloads** (Go > Downloads,
Ctrl+D). Delete there removes the file, and you can still stream the episode.
**Tools > Downloads** has **Pause All Downloads**
(Ctrl+Alt+Shift+U) and **Resume All Downloads** (Ctrl+Alt+Shift+V) for
anywhere in the app.

To change what downloads next, open **Tools > Downloads > Download Queue Order...**.
It lists the downloads that are waiting, in the order they will start, such
as "2 of 5, The interview, Blind Abilities". Select one and press **Move
Up** (Alt+U), **Move Down** (Alt+D) or **Move to Front** (Alt+F). The same
commands are on the row's menu, opened with Shift+F10 or the Applications key.
Cast says the new place, such as "The interview, Blind Abilities, 1 of 5
waiting." Downloads already underway are not interrupted, and an episode you
paused on its own is not resumed. You can pause the whole queue first, arrange
it, and then resume. **Refresh** (Alt+R) updates the list, and Close (Escape)
keeps your new order. This does not change the Play Queue.

If your connection drops halfway, you hear "Download connection dropped;
reconnecting", and Cast picks up where it stopped. **Reconnect and keep
downloading automatically** in Preferences > Fetching turns this on or off,
and **Reconnect attempts** sets how many times it tries.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Downloads, and the disk they live on**.

#### Downloading on its own

If you like having the newest episodes ready on your disk, let Cast fetch
them. In Preferences > **Fetching**:

- **Automatically download** keeps the newest episodes of each podcast
  ready: none, the newest 1, 3, 5 or 10, or every episode. Any podcast can
  have its own choice in Settings for This Podcast.
- **Also download anything you add to the Play Queue** fetches whatever you
  queue.
- **Also download everything routed to the Inbox** does the same for Inbox
  episodes. It starts off, since the Inbox is for deciding.
- **Download automatically on a metered connection** decides whether this
  happens on a phone hotspot or a capped connection.
- **Only download automatically after (hour)** and **...and before (hour)**
  keep automatic downloads to the hours you choose, such as overnight. Leave
  both the same and there is no limit. A download you ask for always starts
  straight away.
- **Always sync the full catalog** downloads every episode a podcast has ever
  published, not just the new ones. It suits an archive you want complete.
  Turn it on for that one podcast in Settings for This Podcast, not for
  everything.

Cast tells you how many downloads it started. To hear when they have all
finished, check **Notify me when downloads finish** in Preferences > Telling
you. You get one notification for the whole batch.

#### Copying episodes to a player, a stick or a folder

Copy episodes to a Victor Reader Stream, a USB stick or a folder: **Copy
Files**, then **Paste** in File Explorer.

1. Select the episodes in any list. To copy a whole podcast, go to the
   podcast instead: its row in the library tree, or in the Podcasts place.
2. Press **Alt+Shift+F** (Edit > **Copy Files**). Cast puts the downloaded
   audio files on the clipboard and says how many, such as "3 episode files
   copied, 412.0 MB."
3. In File Explorer, open the player's drive or the folder and press
   **Ctrl+V**.

**Copy All Files** (Alt+Shift+A) copies every downloaded episode in the list
you are in, whatever is selected. In the library tree, that is your whole
library.

Only the files go on the clipboard, never text: Copy Files is a different
command from Copy, and Ctrl+C still copies words in every text box. An
episode that is not downloaded has no file to copy; Cast counts it in the
sentence ("1 episode is not downloaded") rather than leaving it out quietly,
and when nothing at all is downloaded it says so and copies nothing.

**Copy Files to a Drive or Folder...** (Alt+Shift+D) does the copying for
you. Choose the player's drive or a folder, and Cast copies the files in the
background and says once when it is done. A file already there with the same
size is left alone, so copying a podcast again next week copies only the new
episodes.

**On a Victor Reader Stream.** The Stream plays only what is inside its
bookshelf folders, the ones whose names begin with `$VR`, so open the right
one before you paste or choose it as the folder:

- **One book per episode:** make a folder for the podcast inside
  `$VRPodcasts` and put the episodes there. On a Stream 3, use the
  `podcasts` folder inside it, where the Stream keeps the podcasts it
  downloads itself: for example `$VRPodcasts\podcasts\The Daily`. Each
  episode keeps its own place, and playback stops at the end of each one.
- **One after another:** make a folder of your own inside `$VROtherBooks`,
  such as `$VROtherBooks\Podcasts\The Daily`. Everything in it plays in
  order as one book, with one place for the whole folder.

The Stream lists files alphabetically by name, and Cast keeps each
episode's file name as it was downloaded, so the order on the Stream can
differ from the order in Cast. Copy Files to a Drive or Folder needs a drive
letter: put the card in a card reader, or connect a Stream 2nd generation or
Trek by USB while it is switched off and then switch it on. A Stream 3 on
its USB-C cable shows in File Explorer as a device with an SD card folder
rather than a drive; open that folder and paste with Copy Files.

#### Keeping disk use in check

Downloads add up. Preferences > **Data** has two clean-up rules, both off
until you set them:

- **Delete downloads after** a number of days.
- **Total download storage cap**, in megabytes. When you go over, played
  downloads are removed, oldest first.

One more choice, in the same section: **Delete its downloaded file** when you
finish an episode. With that on, an episode you take out of the Inbox with
Delete is finished with too, so its download goes as well, and Cast says so.
An episode you marked Keep This Episode is never deleted this way.

None of these rules deletes your own audio, such as Personal Audio, or an
episode Cast could not download again. Those files are kept even when that
leaves you over your storage cap. Still, keep a separate copy of anything you
cannot replace.

Neither ever removes an episode that is in your queue or that you are partway
through. To protect one podcast completely, check **Keep downloads** under
Storage in its Settings for This Podcast.

A few more rows in Preferences > Data, for when you want them:

- **Default retention** chooses between keeping every download and **Keep
  the most recent**, which keeps only the number of newest downloads you set
  for each podcast. Older episodes stay in the list, ready to stream.
- **This podcast may use** gives one podcast a share of the disk, in
  megabytes. When it is full, Cast stops downloading that podcast on its own.
  It never deletes what you already have.
- **Download location** is the folder downloads are saved in. Leave it blank
  for the usual one. Files already saved stay where they are.
- **When I stop following a podcast, delete its downloaded files** sets the
  answer Cast starts on when you unfollow a podcast: Ask me, Always or Never.
- **Prefer the audio that is** picks which version to download when a
  podcast offers more than one: whatever it lists first, the smallest file,
  or the best quality.
- **Auto-trim silence from downloaded episodes** and **Normalize loudness of
  downloaded episodes** tidy each new download as it arrives: the first
  trims silence at the start and end, the second evens out how loud episodes
  are. Both change the saved file, so they apply to new downloads only.

Streaming has a small store of its own. **Keep streamed episodes ready while
they play** saves the audio of what you are streaming, so a dropped connection
does not stop the episode and Cast can find chapters in it. It is on to start
with, and the audio is cleared away by itself. **Space for streamed episodes**
sets how much room that may take.

On a slow connection, a streamed episode can run dry. Cast then waits for 3
seconds of audio before it carries on. If it happens again it waits for 9, and
then 15, so you hear longer stretches with fewer gaps. After a minute without a
gap it goes back to normal. If it keeps happening, download the episode first.

If a download is interrupted, Cast carries on from where it stopped when it can
tell that the file on the server is still the same one. If the publisher has
changed the episode, the download starts again.

Two rows on **Tools > Downloads** act on those rules straight away. Free Up
Space starts in the Standard profile and Run Housekeeping Now in Advanced; their
keys work once the rows are showing. **Free Up Space** (Ctrl+Alt+F) applies those rules now and
tells you how much space came back. **Run Housekeeping Now** (Ctrl+Alt+H)
does the whole tidy-up at once: expired queue episodes, Recently Expired,
Inbox limits and storage, and tells you what it did in one sentence. It
also runs after every check. In the Simple profile, Free Up Space is still on the
Downloads place's Applications key menu, and both are always in the
Command Palette (Ctrl+Shift+P).

### Mark Episodes

Mark Episodes is a checklist for acting on several episodes at once, even ones
that are far apart in the list.

1. In an episode list, press **Shift+F10**, open **More Actions**, then
   **Select**, and choose **Mark Episodes...**. It starts in the Standard
   profile.
2. Focus starts in the **Episodes** list. Any episodes you had selected are
   already checked. Arrow to an episode and press Space to check or clear it.
3. To shorten the list, type part of a title or a podcast's name in **Filter
   episodes** (Alt+F). Episodes you checked stay checked, even when the filter
   hides them. Alt+E goes back to the list.
4. To change many at once, use **Check All Shown** (Alt+A), **Clear All**
   (Alt+L) or **Invert Shown** (Alt+I).
5. Read **Checked episodes** to hear everything you have checked.
6. Choose an **Action**, then press **Apply**. Cancel changes nothing.

The actions are:

- **Select checked episodes**, so you can use any other command on them.
- **Add to Play Queue**, or **Add to Playlist...**, including a new playlist.
- **Download.**
- **Copy downloaded files**, or **Copy files to a drive or folder...**.
- **Mark as Played**, or **Mark as Unplayed**.

If the list changes while the window is open, Cast may say "The episode list
changed. No action taken; mark episodes again." Close the window and start
again.

Mark Episodes is not available for podcasts in My Collection Podcasts.

Two other windows use the same kind of checklist: moving several podcasts to a
folder, and choosing the podcasts for a smart playlist.

### Playlists

A playlist is a saved list of episodes you can come back to. There are two
kinds. One you build by hand holds exactly what you put in it, like a
mixtape. A **smart playlist** holds whatever matches its rules right now and
keeps itself up to date, like a standing order: "anything from my comedy
podcasts under half an hour that I have not heard".

Go to **Playlists** (Go > Playlists, Alt+Shift+Y). Enter opens a playlist
in place, and Backspace comes back. The place's Applications key menu
offers:

- **New Playlist...**, for one you fill by hand.
- **New Smart Playlist...**, to write rules.
- **Add Starter Playlists**, five ready-made smart playlists to try:
  Continue Listening, New This Week, Quick Listens, Downloaded and Unplayed,
  and Long Reads. Change or delete them as you like.

To put an episode in a hand-made playlist, choose **Add to Playlist...** on
its menu, and pick the playlist. Select several episodes first to add them
all at once.

On a playlist's own row, the menu offers **Open**, **Edit Rules...** for a
smart one, **Rename Playlist...** and **Delete Playlist...** (Delete).

If you would rather be walked through it, Help > Tutorials has a lesson called
**Playlists and smart playlists**.

#### Writing a smart playlist

If you are new to this, press Add Starter Playlists first and open one with
Edit Rules to see how it is made. Then try your own.

1. In Playlists, press the Applications key and choose **New Smart
   Playlist...**. Give it a name.
2. Under **Shows**, check the podcasts to include. None checked means every
   podcast.
3. Choose an **Episode status** (Alt+S), such as unplayed.
4. Fill in any of the rest, leaving 0 for "any":
   - **Published within days** (Alt+I), for recent episodes only.
   - **Minimum minutes** (Alt+U) and **Maximum minutes** (Alt+X), for
     length.
   - **Title or notes contain** (Alt+T), for a word or a name.
   - **Most episodes** (Alt+0), to keep the list short.
5. Choose a **Sort** (Alt+R).
6. Press **Save** (or Ctrl+S). The playlist is made, and the window stays
   open so you can keep adjusting it; each later Save updates the same
   playlist. Press Escape when you are done.

Press **Alt+M** for **Match** and **Alt+D** for **Downloads**. Pause after
editing a rule to hear how many episodes match. You can keep typing while
Cast counts. Press **F1** on a rule to read its help.

### Episode Filters: what they are for

Some podcasts publish more than one thing in the same feed: a daily
two-minute segment beside the weekly show, trailers for other podcasts, a
members-only strand mixed into the public feed, reruns. If you only want the
main show, the rest clutters your Inbox and your queue.

An **Episode Filter** is a set of rules for one podcast that decides what
happens to those episodes. It never deletes anything. A filtered episode keeps
its played mark, its position, its download, its notes and its bookmarks. A
filter only changes where an episode shows up.

A filter works in one of two ways, which you choose in **When a rule
matches**:

- **Keep everything except episodes a rule matches.** This is the usual one:
  "everything but the trailers".
- **Keep only episodes a rule matches.** The sharp one: "only the Daily
  Briefing, nothing else".

You open Episode Filters from a podcast's menu (**Episode Filters...**), or
with **Episode Filters...** (Alt+L) in its Settings for This Podcast. But the
easiest way in is from an episode you do not want, which comes next.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Stop the parts of a podcast you did not want**.

#### Filter Episodes Like This

You usually know the episode you do not want before you know what it has in
common with the others. So let Cast work that out.

1. Go to an episode you would rather not see, such as a trailer.
2. Press Shift+F10, open More Actions, then Filter, and choose **Filter Episodes
   Like This...**. Filters start in the Standard profile.
3. Episode Filters opens with a drafted rule already in it. The first line
   tells you why Cast chose it and how many recent episodes it catches.
4. Press **Preview** (Alt+V) and read **Preview results** (Alt+L) to see what
   would happen to each recent episode.
5. If it looks right, press **Save** (or Ctrl+S). The window stays open. If
   not, press **Edit Rule...** (Alt+E) and adjust it, or press Close to leave
   everything as it was.

Cast drafts the rule by looking, in this order, for:

- a publisher's mark: if the episode is marked as a trailer or a bonus, the
  rule catches every episode marked that way;
- a series name: if its title starts or ends like other recent titles, such
  as "Daily Briefing:", the rule catches titles that start or end the same
  way;
- length: if it is much shorter than this podcast usually is, the rule
  catches episodes about that short;
- and otherwise this exact title, which you can widen yourself.

Cast never offers a rule that would catch every recent episode. Nothing is
saved until you press Save.

#### Writing a filter rule yourself

Once you have tried Filter Episodes Like This, writing your own is not much
harder. Here is a rule that hides trailers, step by step.

1. Press Shift+F10 on the podcast, open More Actions, then Episodes, and choose
   **Episode Filters...**.
2. Check **Filter new episodes of this podcast** (Alt+F).
3. In **When a rule matches** (Alt+W), leave "Keep everything except
   episodes a rule matches".
4. Press **Add Rule...** (Alt+A). The **Episode Filter Rule** window opens.
5. In **Name for this rule** (Alt+N), type something you will recognise,
   such as "Trailers".
6. In **Title match** (Alt+T), choose how to read the title:
   - **No title rule**, to match on length or other tests only;
   - **Wildcard**, where a star stands for any text and a question mark for
     any one character, so `Trailer*` catches every title starting with
     "Trailer";
   - **Regular expression**, if you know them.
7. Type the pattern in **Pattern** (Alt+P).
8. If you like, set **Minimum length in minutes** (Alt+M). An episode
   shorter than this matches. Leave it at 0 for any length.
9. Press **Try It on Recent Episodes** (Alt+Y) to see what the rule catches.
   "Trying a rule before you keep it", below, tells you more.
10. Press **OK** to keep the rule and go back to Episode Filters.

**Capital letters have to match too** (Alt+C) makes the words match only
with the same capitals. **This rule is switched on** (Alt+O) lets you keep a
rule but rest it for a while.

Back in Episode Filters, the **Rules** list (Alt+R) shows each rule in a
sentence, such as "Short things, enabled. Any one of: Episode type is a
trailer. Length in minutes is at most 5." Beside it, **Edit Rule...**
(Alt+E), **Switch Rule On or Off** (Alt+O) and **Delete Rule** (Alt+D) do
what they say. A podcast can have as many rules as you like, and an episode
needs to match only one of them.

##### Adding more tests to a rule

The title and the length are often enough. When they are not, a rule can
look at more. In the rule window, go to **More tests** (Alt+S) and press
**Add Test...** (Alt+A). A small window called **Episode Filter Test** asks
three things.

1. **Look at** (Alt+L): the title, the show notes, the people on the episode
   as the publisher lists them, the episode type (full, trailer or bonus), its
   length in minutes, its age in days, its season number or its episode
   number.
2. **Test** (Alt+T), which changes with what you chose to look at. For words
   it offers contains, does not contain, starts with, ends with, is, is not,
   fits the wildcard, and matches or does not match a regular expression. For
   a number it offers at least, at most, is and is not. For the type it
   offers the whole test in one choice, such as "is a trailer".
3. **Value** (Alt+V): the words, the pattern, or the number.

Press **OK**. **Edit Test...** (Alt+E) and **Remove Test** (Alt+R) change or
remove one later. If Cast cannot read what you typed, such as a number with
letters in it, it tells you why and puts you back in Value.

**Match when** (Alt+W) in the rule window decides how its tests combine:
**Every test has to match**, or **Any one test is enough**. With "any one",
"a trailer, or anything under five minutes" is one rule with one name.

A few things to know. Words are found anywhere in the text, and capitals do
not matter unless you check the capitals box. When a feed leaves out a fact,
such as an episode's length, number tests never match that episode. An
episode with no type counts as a full episode.

Some rules worth writing:

- Sponsor-only episodes: Show notes contains "sponsored by".
- Reruns: two tests, Title contains "rerun" and Title contains "best of",
  with Match when set to Any one test is enough.
- One strand of a busy feed, with "Keep only episodes a rule matches": Title
  starts with "Daily Briefing:".
- Old episodes the publisher re-uploaded: Age in days is at least 365.
- A guest you would rather skip: People on the episode is their name, as
  the publisher writes it.
- Everything from old seasons: Season number is at most 3.

#### Trying a rule before you keep it

You do not have to guess whether a rule is right.

In the rule window, **Try It on Recent Episodes** (Alt+Y) runs the rule as
it stands against the podcast's 50 newest episodes. Cast says how many it
catches and reads the first few titles: "Matches 7 of the 50 newest
episodes. Daily Briefing: Monday; Daily Briefing: Tuesday; and 2 more." The
same sentence stays in **Try it result** (Alt+U) so you can read it again.

In Episode Filters, **Preview** (Alt+V) does the same for all the rules
together and lists every recent episode in **Preview results** (Alt+L), with
what would happen to it first and then its title and length. Preview works
even while the filter is switched off, so you can check a "keep only" filter
before it takes effect.

Nothing changes while you try, so adjust and try again as often as you like.

#### Where a filter applies, and saving it

Under **Where this applies** (Alt+H), check what the filter does to matching
episodes. There are eight checkboxes. The first four are checked on a new
filter, and they keep an episode from reaching you:

- Keep them out of the Inbox.
- Never add them to the Play Queue automatically.
- Never download them automatically.
- Don't announce them as new episodes.

The other four hide an episode, and start unchecked:

- Hide them from this podcast's episode list.
- Hide them from New Episodes and Continue Listening.
- Keep them out of smart playlists.
- Leave them out of Search Everywhere, so Find skips them.

When you press **Save**, the filter works straight away, on episodes you
already have as well as new ones. The Play Queue is the one list you built by
hand, so Cast asks about it separately: **Save and clear them from the
queue**, or **Save, leave the queue alone**. The episode playing now keeps its
place either way. Unchecking a box later brings those episodes straight back.

If a "keep only" filter turns away every new episode of a check, Cast tells
you, and leaves a note in Episode Filters for when you next open it, in case
the publisher changed their titles.

> **QUILLBee's tip:** Give a new filter a week or two before you check any of
> the four boxes that hide episodes. While the episodes it catches are still
> in the podcast's own list, one it caught by mistake is a Shift+F10 away from
> Always Keep This Episode (Ignore the Filter). Once a rule has proved itself,
> hide away.

#### Getting a filtered episode back

Two ways, always:

- On one episode, press Shift+F10, open More Actions, then Filter, and choose **Always Keep This Episode
  (Ignore the Filter)**. That episode is treated as if no filter existed, and
  editing the rules later does not change that. **Apply the Episode Filter to
  This Episode** undoes it.
- Uncheck a box under Where this applies, or switch a rule off, and its
  episodes come back at once.

If you checked **Hide them from this podcast's episode list**, a hidden
episode is not there to press Shift+F10 on. Uncheck that box for a moment,
keep the episode, and check it again.

### Saving an episode's audio

Sometimes you want the file itself: to send a clip to a friend, to keep an
interview, or to play it somewhere else. These are on an episode's menu, and
all of them are Quick Actions, so you can put one on Ctrl+1 to Ctrl+9.

- **Save Episode Audio As...** saves a copy wherever you choose. Cast
  suggests a name made from the podcast and the episode. If the episode is
  not downloaded yet, Cast says "Preparing audio file for export", fetches
  it, and opens the Save window when it arrives.
- **Show in File Explorer** opens the folder with the file selected.
- **Copy File Path** puts the file's location on the clipboard, ready for an
  upload box or a message. Cast reads back the file name and folder.
- **Copy Podcast Link** copies the feed address, to give to another podcast
  app. **Copy Episode Link** copies the episode's own link.

Show in File Explorer and Copy File Path need a downloaded episode, and say
so if there is no file yet.

### Where to go next

The tutorials spend more time on this chapter than on any other, because these
pieces work best together. Help > Tutorials has **The Inbox**, **The Queue**,
**When Cast looks for new episodes**, **Downloads, and the disk they live
on**, **Playlists and smart playlists**, and **Stop the parts of a podcast you
did not want**. Take them one at a time, on a day you have a few spare
minutes.

Next, Chapter 6, Making Cast yours, is where you shape all of this to suit the
way you listen.

## Chapter 6: Making Cast yours

Cast plays podcasts well the day you install it, so nothing in this chapter is
required. After a week or two, though, you start to notice small things. One
host talks too fast. A list row says more than you want to hear. Enter plays
an episode when you would rather it downloaded one. There is a whole menu you
never open. This chapter is about those moments.

We will go through the places you can change Cast, from the broadest to the
most particular: Preferences for the whole app, Settings for This Podcast for
one podcast, what each list row says, what Enter does, which features you see
at all, and which keys do what. At the end are Quillins and AI help, for when
you want Cast to do a little more.

One tip before we start. Every window in this chapter answers **F1**. If a
setting is not described here, put focus on it and press F1 to hear what it
does. You never have to guess.

### Preferences: how Cast behaves everywhere

Preferences holds the settings for Cast as a whole. It also holds the shared
defaults, the values every podcast follows until you give that podcast its
own. Change the skip distance here and every podcast skips that far.

1. Press **Ctrl+,** (or choose Podcasts > Preferences). The **QUILL Cast
   Preferences** window opens.
2. Focus starts in the **Section** list. Arrow to the section you want.
3. Tab into that section's settings and change what you like.
4. Press **OK**, or Escape to leave without changing anything.

You can move between sections before you save, and Cast keeps what you
changed in each one. When you press OK, it tells you what changed. If you
get lost in a long section, Alt+S takes you back to the Section list.
When you press Save you hear one sentence, such as "Preferences changed: 2
changes, in use now." Your choices work straight away. If Cast cannot save
them to disk, it tells you which part failed.

Two sections have a shortcut by name. In the Command Palette (Ctrl+Shift+P),
**Fetching Preferences** opens Preferences on Fetching, and **Playing
Preferences** opens it on Playing.

Here is what each of the ten sections is for, so you know where to look:

- **When Cast opens.** Where Cast puts you when it starts, whether it picks up
  the last episode straight away, whether it checks your podcasts on opening,
  whether it starts when you sign in to Windows, and whether it looks for a
  new version of Cast. Where Cast's own sounds play, and which way the arrow
  keys move a slider (Slider Keys), are here too.
- **Playing.** Skip distances, skipping intros, what happens when an episode
  ends, the Winamp keys, and how show notes are copied.
- **Fetching.** How often Cast looks for new episodes, how many it downloads
  for you, and what happens if a download's connection drops.
- **The Inbox.** Which podcasts send new episodes to the Inbox, how many wait
  there, and how long episodes wait in the Play Queue.
- **The library.** How the Podcasts place is laid out, and the order of your
  podcasts, folders and episodes.
- **Chapters.** Whether Cast looks for chapters in episodes that do not come
  with any.
- **Telling you.** What Cast says out loud, which notifications you get, and
  how each list row is spoken.
- **Interface.** Two buttons: **Switch Interface Profile...** and **Customize
  Interface Profiles...**. Chapter 2 explains the profiles.
- **The window.** What closing the window does, AI help, sharing your
  choices with other Quill apps, how the Play Queue is grouped, and how many
  episodes a podcast's list shows.
- **Data.** Where your podcasts and downloads are kept, when old downloads are
  tidied away, and how long your listening history is kept.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Preferences, and one podcast's own settings**. It opens Settings for This
Podcast with you as well.

#### The settings worth a look first

You could spend an afternoon in Preferences. You do not need to. These are
the ones people change most, and the reasons they do.

- **Where to land on launch** (When Cast opens). To start with, Cast opens on
  what is new. If you always reach for the same place first, pick it here. To
  sort the Inbox and then listen, pick **Inbox, then Play Queue (else Continue
  Listening, else Podcasts)**, which is how the Simple profile starts.
  Mine opens on the Play Queue.
- **Resume the last episode on launch** (When Cast opens). Turn this on and
  Cast starts playing where you stopped the moment it opens. Leave it off and
  Cast opens without a sound, with the Now playing line telling you where you
  stopped.
- **Start QUILL Cast with Windows** (When Cast opens). Start Cast when you
  sign in to this Windows account. It is a per-user setting and needs no
  administrator rights. It is available only for an installed copy on
  Windows; a portable copy cannot change the computer's startup settings.
- **Skip forward by** and **Skip back by** (Playing). Thirty seconds forward
  and fifteen back to start with. Set them to whatever suits your ears.
  **Skip the first** jumps over a long intro every time an episode starts.
- **Play the next episode in the Play Queue** (Playing). On to start with.
  Turn it off and playback stops at the end of each episode.
- **Winamp playback keys** (Playing). With these on, Z, X, C, V and B control
  playback in Now Playing. Letters in the main lists always jump to rows.
- **Automatically download** (Fetching). None, the newest few, or every
  episode. This is what makes new episodes arrive ready to play, even when
  your connection is not.
- **When closing the window** (The window). Exit, tuck Cast into the system
  tray and keep playing, or ask you each time.
- **Data Folder** (Data). Pick a folder that Dropbox or OneDrive keeps in
  sync, and your podcasts and settings follow you between computers. Nothing
  moves until you say so. Chapter 7, Your podcasts, wherever you are, has
  other ways to take your library with you.

A few more you may come to like: **Desktop toasts** for new episodes and
finished downloads, and **One sentence on launch about what arrived while
Cast was closed** (both in Telling you), and **Switch to Now Playing when
playback starts** (Playing), for people who like the Now Playing window up
front.

#### Every row, section by section

When you are hunting for one setting and cannot remember its section, this
list is for you. Each row is named exactly as it appears in Preferences, with
a few words about what it does. Most of them are explained more fully in the
chapter where you would use them, and F1 on any row tells you more.

**When Cast opens**

- **Where to land on launch**: the place Cast opens on.
- **Resume the last episode on launch**: start playing where you stopped.
- **Start QUILL Cast with Windows**: open the installed copy when you sign in
  to this Windows account; portable copies cannot change startup settings.
- **Check for updates on launch**: look for a new version once a day.
- **App Sounds Play On...**: where Cast's own sounds play, or none.
- **Slider Keys...**: which way the arrow keys move a slider, in every Quill
  app at once. Up is more (Home is 100 percent), or the Windows slider keys.
- **Check when Cast opens**, **Check when the computer wakes** and **Catch up
  on a missed check at the next launch**: when Cast looks for new episodes
  without being asked.

**Playing**

- **Winamp playback keys (Z X C V B, arrows to seek)**: optional playback
  keys in Now Playing; the main lists keep letter navigation.
- **Switch to Now Playing when playback starts**: bring Now Playing to the
  front each time.
- **Copy show notes as**: what Copy Notes puts on the clipboard.
- **Playback speed**: the speed every podcast starts at.
- **Default playback mode**: whether a podcast you newly follow downloads its
  episodes or streams them.
- **Send the audio to**: both ears, mono, or one ear only.
- **Volume Boost**: lift quiet podcasts.
- **Bass, in decibels**, **Middle, in decibels** and **Treble, in
  decibels**: the shape of the sound.
- **Even out volume**: bring quiet and loud parts closer together.
- **How much to even out the volume**: Light, Balanced or Strong.
- **Shorten silences** and **How much silence to shorten**: trim the pauses.
- **Skip forward by** and **Skip back by**: how far Ctrl+Right and Ctrl+Left
  jump.
- **Skip the first** and **Stop this far before the end**: skip intros and
  outros.
- **Count as finished when stopped within the last**: how close to the end
  stopping marks an episode played. One minute unless you change it.
- **Play the next episode in the Play Queue** and **When the queue is empty,
  keep going with the same podcast**: what happens when an episode ends.
- **Keep finished episodes in the Play Queue**: leave a finished episode in
  the queue, marked played.
- **At the end of the queue, start again from the first unplayed episode**:
  carry on from the top of the queue.
- **Start loading the next episode before this one ends**: no pause between
  episodes.
- **Sleep timer starts at (minutes, 0 = off)**: what the Sleep Timer offers
  first.

**Fetching**

- **Look for new episodes on a schedule**: the automatic check, on or off.
- **Check for new episodes**, with its **Change Schedule...** button: the
  shared schedule.
- **Look at the schedules every**: how often Cast wakes up to see which
  podcasts are due. It does not check a podcast before its own schedule says
  so. A new choice here takes effect as soon as you save Preferences, and Cast
  tells you how often it is now checking.
- **A short sound each time a check runs**: a little tick, so you know the
  checks are happening. It starts off.
- **Let what a check found interrupt speech**: let news of new episodes cut
  in on whatever is being said. It starts off.
- **Check during Quiet Hours**: let scheduled checks run at night.
- **Automatically download** and **Always sync the full catalog**: what is
  downloaded for you.
- **Also download anything you add to the Play Queue** and **Also download
  everything routed to the Inbox**.
- **Download automatically on a metered connection**.
- **Only download automatically after (hour)** and **...and before (hour)**:
  the hours automatic downloads may start.
- **Reconnect and keep downloading automatically**, **Reconnect attempts**
  and **Seconds between attempts**: what happens when a download's
  connection drops.
- **When I follow a podcast, also fetch** and **How many, or how many
  months**: how
  much of a podcast's past to bring in when you follow it.
- **Auto-Queue takes the**: the newest episode, or the oldest unplayed one.
- **Fetch transcripts**: never, when an episode arrives, when you download
  it, or also make one yourself when the podcast has none.
- **Follow permanent feed redirects**: let a podcast that has moved update
  its own address. On unless you turn it off.
- **Look for a new address when a feed stops working**: when a feed has
  failed for good three checks in a row over a week, Cast looks for where the
  show went and lists it in Review Feed Repairs (Ctrl+Alt+Shift+O). It never
  changes an address by itself. On unless you turn it off.
- **Most redirects an episode link may follow**: how many times an episode's
  link may pass Cast on before the download gives up; 15 unless you change
  it, from 5 to 50. Raise it if a download says "That episode redirected too
  many times".
- **Treat re-published episodes as new**: whether a re-issued episode comes
  back to your Inbox.
- **If I add a podcast I already follow**: whether Cast tells you, skips it
  quietly or adds it anyway.

**The Inbox**

- **Which podcasts go to the Inbox**: only the ones you mark, or every podcast
  except the ones you leave out.
- **Take an episode out of the Inbox when I add it to the Play Queue** and **Go
  to the Play Queue after clearing the Inbox**. Both start off.
- **Inbox: keep at most (0 = no limit)** and **Inbox: drop episodes older
  than**: keep the Inbox short.
- **Expire from the queue**: how long an episode may wait in the Play Queue.
- **Show the Inbox as**: one list, folders first, or folders only.
- **New files in watched folders also wait in the Inbox**.

**The library**

- **Show the library as**, **Sort podcasts by**, **Sort folders by**,
  **Folders in the library start**, **Counts in the library say** and
  **Leave out folders with nothing in them**: the shape of the Podcasts
  place.
- **Sort episodes by**: the order of a podcast's episodes.
- **Show lists that mix podcasts as**: how those lists are grouped.

**Chapters**

- **Work out chapters** and **How long to spend looking**: whether and how
  hard Cast looks for chapters an episode did not come with.
- **Look for chapters in the show notes**, **Look for chapters in the
  transcript** and **Listen to the audio to find chapters**: where it looks.
- **Give worked-out chapters names**, **Say when a chapter scan finishes**
  and **Chapter preview length**.
- **Chapter headers in the show notes** puts the chapter title before its
  time when Cast matches a row to a chapter. Clear it to keep the original
  notes.

**Telling you**

- **When new episodes arrive**: notify me, quietly, or not at all.
- One switch for each kind of notice:
  - **Tell me about: a new episode**
  - **Tell me about: a feed that keeps failing**
  - **Tell me about: a podcast that has gone quiet**
  - **Tell me about: a download you started finished**
  - **Tell me about: the sleep timer's last minute**
  - **Tell me about: a personal audio import finished**
- **Pop up a notification when a transcription finishes** (Alt+H). Turn this off to hear a result instead of seeing a Windows notification. Quiet Hours hold back successes in the background. Failures always get through.
- **Desktop toasts for new episodes and finished downloads** and **Notify me
  when downloads finish**: the pop-ups.
- **One sentence on launch about what arrived while Cast was closed**.
- **Say what is up next before an episode ends**.
- **When a one-key action works**: a sound, words, both, or neither.
- **Announce dialog transitions (more spoken detail)**: Cast says a window's
  name as it opens and closes. It starts off, because your screen reader
  already reads the title.
- **New episodes of this podcast are**: urgent, normal or quiet.
- **At most this many spoken announcements an hour (0 = no limit)**.
- **Tell me if this podcast goes quiet for (weeks, 0 = never)** and **Tell
  me after this many failed checks (0 = never)**.
- **Read each row starting with**, **Say the podcast's name**, **Say when it
  was published**, **Say how long it is**, **Say whether it is
  downloaded**, **Say when it has chapters or a transcript**, **Say the
  season and episode number** and **Read the episode's description**: how a
  row is spoken, which "How an episode row is spoken" below explains.

**The window**

- **When closing the window** and **Alt+F4 minimizes to the system tray**.
- **AI help (sends the show notes you ask about to QUILL's servers)**.
- **Share these choices with my other Quill apps**.
- **Group the Play Queue by**: nothing, podcast or folder.
- **Show at most this many episodes (0 = all of them)**: a shorter list for
  a podcast with thousands of episodes.

**Data**

- **Data Folder...**: where all your Quill apps keep their settings and
  podcasts.
- **Download location**: where downloads are saved.
- **Default retention**, **Keep the most recent**, **Delete downloads after
  (days, 0 = never)**, **Delete its downloaded file**, **Total download
  storage cap (MB, 0 = none)** and **This podcast may use (MB, 0 = no
  budget)**: when downloads are tidied away.
- **When I stop following a podcast, delete its downloaded files**: what
  Cast suggests when you unfollow.
- **Prefer the audio that is**: which version to download.
- **Auto-trim silence from downloaded episodes** and **Normalize loudness of
  downloaded episodes**.
- **Keep streamed episodes ready while they play** and **Space for streamed
  episodes (MB, 0 = no limit)**.
- **A new watched folder's original files**, **When files arrive in a new
  watched folder, tell me**, **A new watched folder ignores files shorter
  than** and **A new watched folder includes its subfolders**: what a newly
  watched folder starts with.
- **Find podcasts in these directories**: where Add Podcast looks.
- **Show listening streaks in Statistics** and **Keep my listening history
  for**.

### Settings for one podcast

Not every podcast wants the same treatment. A daily news show wants checking
every hour. A fast talker sounds better a little slower. An archive you love
should never have its downloads tidied away. Settings for This Podcast lets
one podcast be different from the rest.

1. Select the podcast in any list.
2. Press **Ctrl+Alt+,** (or press Shift+F10 and choose Settings for This
   Podcast).
3. Focus starts in the **Category** list. There are five: Arrival, Playback,
   Storage, Announcements and Curation. Arrow to one and Tab into it.
4. Change what you want and press **Save** (or Ctrl+S). The window stays
   open, so you can move on to another category. Press Escape when you are
   done.

Every control shows the value this podcast is using right now, whether it
came from Preferences or from the podcast itself. Anything you leave alone
keeps following Preferences, so if you change a shared default next month,
this podcast picks it up too.

When the podcast has its own value for something, a button sits beside it,
such as **Use shared default for Playback speed**. Press it and that one
setting goes back to following Preferences.

> **QUILLBee's tip:** Set what most of your podcasts want in Preferences
> first, and give a podcast its own value only where it really is different.
> Whatever a podcast leaves alone keeps following Preferences, so one change
> there next month still reaches every podcast that hasn't gone its own way.

What the five categories hold:

- **Arrival.** How often this podcast is checked, how much of its back
  catalogue to collect when you first follow it, and when downloads may run.
- **Playback.** Speed, sound, skip distances, intro and outro skips, and
  chapters.
- **Storage.** How many downloads to keep, how old is too old, and how much
  disk this one podcast may use.
- **Announcements.** How loudly new episodes are announced, how the name is
  spoken, and what each row says.
- **Curation.** How its episodes are sorted, how many the list shows, a
  playlist new episodes join, your own labels for it, and its own artwork.

At the top of the window are three checkboxes that are worth knowing about:
**A favorite podcast**, **Route new episodes to the Inbox**, and **New
episodes go straight to the Play Queue**. At the bottom are three buttons:

- **What Have I Changed?** (Alt+H) lists only the settings this podcast has
  changed. When one podcast behaves differently from the rest, this is the
  quickest way to find out why.
- **Use Shared Defaults** (Alt+D) drops all of this podcast's own settings at
  once, and says how many it dropped.
- **Episode Filters...** (Alt+L) sets rules for where this podcast's new
  episodes go. Chapter 5, Keeping up without keeping watch, explains them.

#### Podcast settings you will be glad you found

Most per-podcast settings are there for the day you need them. These few
solve problems people meet in their first month.

**Tidy episode titles** (Announcements). Plenty of podcasts start every title
with the same words: "Ep. 412 -", "[Bonus]", or the podcast's own name. You
hear that at the start of every row, and typing the first letter of an
episode stops working because they all start the same way. Add a pattern
here and Cast leaves those words out when it shows and speaks the title.
Press **Preview** to hear which titles would change before you keep it. The
podcast's real titles are untouched.

**Say this podcast's name as** (Announcements). For the podcast name your
speech engine always mangles. Type a spelling that sounds right, and Cast
uses it whenever the name is spoken. Written, the name stays as it is.

**What I care about in this podcast** (Curation). A sentence or two in your
own words, such as "the interviews, not the news round-up". **AI > This Episode > Is This Episode for Me?**, in the Advanced profile, needs it, and uses it to judge an episode the way you
would. It is sent only with an AI request you make.

**New episodes of this podcast are** (Announcements). Urgent tells you about
each new episode straight away, by name. Normal counts it in a summary.
Quiet says nothing, though the episodes still arrive, download and queue as
usual. Beside it, **May speak during quiet hours** lets one podcast through
when everything else is holding its tongue.

**Tell me if this podcast goes quiet** (Announcements). Podcasts end without
saying goodbye. Set a number of weeks, and if nothing new arrives in that
time, Cast tells you once. It never unfollows anything.

**Keep downloads** (Storage). Keeps one podcast's
downloads safe from every automatic cleanup, while the others carry on being
tidied as usual.

**Show at most this many episodes** (Curation). A podcast with thousands of
episodes makes for a long list. This shows only the newest ones you ask for.
Nothing is deleted, Find still finds everything, and raising the number
brings the rest back.

**Sort episodes by: Season and episode number** (Curation). For serial
fiction, audiobooks in a feed, and anything else meant to be heard in order.

**Labels** (Curation). Your own words for a podcast, as many as you like. A
podcast lives in one folder, but it can have any number of labels, and a
smart playlist can gather episodes by label.

**Also add new episodes to the playlist** (Curation). Pick one of your
playlists, and this podcast's new episodes join it as they arrive. They are
not queued or downloaded, and they still go to the Inbox as usual.

**Use this artwork instead** (Curation). A picture file of your own for the
podcast, shown in the tray and the window. It changes nothing your screen
reader says.

Most of the other rows in Settings for This Podcast have the same names as
the rows in Preferences, so the list in "Every row, section by section"
above is a good map of them too.

None of these deletes an episode or marks anything played.

Help > Tutorials has a lesson with the same name, **Podcast settings you will
be glad you found**, if you would like to try each one with a guide.

#### Changing a podcast setting in one keystroke

Three podcast settings get changed far more than the rest, so each has its
own row on a podcast's menu (Shift+F10), under More Actions:

- **Episodes to Keep...** for how many downloaded episodes to hold on to.
- **Queue Expiry...** for how long this podcast's episodes wait in the Play
  Queue.
- **Playback Speed...** for this podcast's own speed.

Each opens a small window with the cursor already in its one control. Cast
tells you in words what you chose: "Keeping the 5 newest downloaded
episodes." They are Quick Actions too, which the section after next explains,
so if you change speed all the time you can put Playback Speed on Ctrl+1.

### Keeping your choices the same in every Quill app

If you use Quill Radio as well, you may want a choice you make here to hold
there too. In Preferences, in **The window** section, turn on **Share these
choices with my other Quill apps**.

Two choices are shared: **Announce dialog transitions**, which decides whether
a window's name is said as it opens and closes, and **When a one-key action
works**, which decides whether an action answers with a sound, words or both.
Every
Quill app with this turned on keeps them the same. When Cast picks up a choice
you made in another app, it tells you which one.

Your keys, where focus goes and how your screen reader works are never shared,
and an app that has not turned this on is left alone.

### Choosing what a row says

Your screen reader reads each list row in full, from start to finish. You
decide what goes into that sentence, and in what order. There are two places
to do it: Choose Columns for the order and contents of each list, and the
Telling you section of Preferences for how an episode row is spoken.

Choose Columns:

1. Press **Ctrl+Alt+Shift+C** (View > Layout > Choose Columns, an Advanced row).
2. In **Columns for** (Alt+F), pick the list you want to change.
3. The **Shown** list holds the columns that are read, in order. Select one
   and use **Move Up** (Alt+U) or **Move Down** (Alt+D) to change where it
   comes. **Hide** (Alt+I) takes it out of the row entirely, and **Show**
   (Alt+W) puts a hidden one back.
4. **A row will read** (Alt+A) spells out what one row will sound like with
   your changes, so you can hear it before you press OK.

Two hidden columns are worth trying: **Time Left** on episodes you have
started, and **Podcast** in lists that mix podcasts. **Reset This List**
puts one list back the way it came.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Decide what a row says, and what Enter does**. It goes on to Quick Actions
and Customize Features.

#### How an episode row is spoken

Open Preferences (Ctrl+,), choose **Telling you**, and you will find a group
of settings that shape every episode row:

- **Read each row starting with** the episode title, the podcast's name, or
  the date. Whatever comes first is what you can jump to by typing its first
  letter, so choose the one you tend to look for.
- **Say the podcast's name**, in lists that mix podcasts.
- **Say when it was published**, as "Today", "Yesterday", "3 days ago", or
  the date.
- **Say how long it is**, either the whole length or how much is left. How
  much is left is handy when you are picking something to fit a car ride.
- **Say whether it is downloaded**, downloading, or streaming.
- **Say when it has chapters or a transcript**.
- **Say the season and episode number**, where the publisher gives one.
- **Read the episode's description**: off, a sentence of it, or all of it.
  Off is kinder to your ears in a long list.

One podcast can have its own choices, under Announcements in Settings for
This Podcast. That is handy for a podcast that already puts the date in every
title: turn the date off for that one alone.

> **QUILLBee's tip:** If a podcast starts every title with the same words,
> such as "Ep. 412 -", no choice here helps with that one. Tidy episode
> titles, under Announcements in its Settings for This Podcast, leaves those
> words out when the title is shown and spoken, so typing a first letter lands
> on the part that differs.

### Quick Actions: what Enter does

Quick Actions decides three things at once: what **Enter** does on a row,
what **Ctrl+1** to **Ctrl+9** do in an episode list, and the order of the
items on a context menu. To start with, Enter plays. If you always download
before you listen, you can make Enter download instead.

1. Press **Ctrl+Alt+Q** (Tools > Quick Actions, an Advanced row).
2. In **Actions for** (Alt+F), pick episodes, podcasts, or the Play Queue.
3. Tab to the **Order** list. The first action is what Enter does, and the
   first nine are Ctrl+1 to Ctrl+9.
4. Select an action and use **Move Up** (Alt+U) or **Move Down** (Alt+D).
   **Make Default** (Alt+T) puts it first in one step.
5. Press OK.

Try it with the action you use most after Play. Put it second, and Ctrl+2
does it from now on. **Reset This List** (Alt+R) puts a list back the way it
came.

### Turning features off

Cast does a lot. If there are parts you will never use, switch them off. They
leave the menu bar, the menus you open with Shift+F10, Quick Actions, the
places and Go To. A smaller Cast is easier to learn.

There are two ways to make Cast smaller, and you can use both:

- **Interface Profiles** (Ctrl+Alt+Shift+G) hides things from view. You can
  still run a hidden command from the Command Palette. Start with this one.
  Chapter 2 explains it.
- **Customize Features** (Ctrl+Alt+C) switches a feature off. Its rows leave the
  menus in every interface profile, and the Command Palette lists its commands
  as off.

To switch features off:

1. Press **Ctrl+Alt+C** (View > Customize Features).
2. Choose a ready-made set in **Profile** (Alt+P), or go through the check
   boxes yourself. They are grouped under eight headings: Places, Playing,
   Library, Getting podcasts, Keeping things, Telling you, Listening data and
   Around the app. To find one quickly, type in **Search features** (Alt+S).
3. Press **OK**. Until then nothing changes.

The menus and places change straight away. The status bar follows the next
time you open Cast.

#### Gone or dimmed: what the difference means

- **Gone** means you switched the feature off. There is no row to arrow past.
- **Dimmed** means the feature is on, but the row cannot run right now. Cast
  tells you why.

Nothing is lost when a row goes. Switch the feature back on and the same rows
return to the same places, with the same keys. Your Quick Actions order is kept
too.

#### How much shorter each set makes the menus

These are all the rows in the Advanced profile, with every submenu counted.
The last two columns are the menus you get with Shift+F10 in a list. Yours
differ a little with the episode you are on.

| Set | Menu bar | On an episode | On a podcast |
| --- | --- | --- | --- |
| Everything | 270 | 58 | 55 |
| Earshot-like | 201 | 48 | 45 |
| Just Listen | 160 | 39 | 41 |

#### Everything

**Who it is for:** anybody who wants all of Cast. It is how Cast comes.

All 49 boxes are checked and nothing is removed. Choose it, and press OK, to
get everything back after experimenting.

#### Just Listen

**Who it is for:** you want a quiet podcast player, and you never use chapters,
transcripts, playlists or AI.

**What stays:**

- The places Inbox, New Episodes, Continue Listening, Favorites, Play Queue,
  Recently Expired, Downloads and Podcasts.
- Play, stop, volume, skipping, Skip Silence, speed and the sleep timer.
- Now Playing, show notes, bookmarks and your own notes.
- Add Podcast, Browse Podcasts, Find, folders and the status bar.
- Play in This Order, downloading, and Settings for This Podcast.
- The Command Palette and Go To, so you can find what the set took away.

**What goes from the menu bar:**

- **Podcasts:** Backup and Transfer, Feed Tools, Send to Tray, and the rows for
  Personal Audio, ACB Media Podcasts and Spotify under Add From.
- **Edit:** the two rows that export your queue and your notes.
- **View:** Hide Caught-Up Podcasts and Layout.
- **Go:** Playlists, Personal Audio, Notifications and Lineups.
- **Episode:** Chapter List, Play Checked Chapters, Clips, Keep This Episode,
  and Share and Send.
- **Playback:** Next Chapter, Previous Chapter, and everything under Sound
  except App Sounds. The three chapter buttons go from the main window too.
- **Tools:** Free Up Space, Run Housekeeping Now, Listening Statistics, Carry My
  Place Between Machines, Quick Actions, Edit My Commands, Watched Folders,
  Global Hotkeys, Scribe for Documents and Manage Quillins.
- **Help:** Notifications and Tutorials.
- The whole **Transcript** menu and the whole **AI** menu.

**What goes from an episode's menu:** chapters, Transcribe Episode, Add to
Playlist, Add to Lineup, the filter rows, Refresh Episode Audio, and the rows
that copy a link, share a moment or save the audio.

**What goes from a podcast's menu:** Change Schedule, Find New Address, Add to
Lineup, Episode Filters, Episodes to Keep, Copy Podcast Link and Feed
Credentials.

**What else changes:** your listening is no longer counted in Statistics, and
Cast does not say at launch what arrived.

If you like chapters, choose the **Simple** interface profile instead. It is
just as small, and it keeps chapters and transcripts.

#### Earshot-like

**Who it is for:** you use the Earshot app on your phone, and you want Cast to
feel familiar without the extras a desktop program adds.

**What stays:** everything in Just Listen, and also Personal Audio, chapters,
clips, the Transcript menu, Lineups, Keep This Episode, the Sound rows, Episode
Filters, podcast schedules, backups and OPML, Free Up Space and Hide Caught-Up
Podcasts.

**What goes from the menu bar:**

- **Podcasts:** Feed Tools, Send to Tray, the rows that export or clear your
  data, and the rows for ACB Media Podcasts and Spotify under Add From.
- **Edit:** the two rows that export your queue and your notes.
- **View:** Layout.
- **Go:** Playlists and Notifications.
- **Episode:** Share and Send.
- **Tools:** Listening Statistics, Carry My Place Between Machines, Quick
  Actions, Edit My Commands, Watched Folders, Global Hotkeys, Scribe for
  Documents and Manage Quillins.
- **Help:** Notifications and Tutorials.
- The whole **AI** menu.

**What goes from the Shift+F10 menus:** on an episode, Add to Playlist and the
rows that copy a link, share a moment or save the audio. On a podcast, Find New
Address, Copy Podcast Link and Feed Credentials.

**What else changes:** your listening is no longer counted in Statistics, and
Cast does not say at launch what arrived.

#### What happens to the keys

A key goes with its menu row. In Just Listen, for example, Ctrl+Alt+Right does
not move to the next chapter in the main window, and Ctrl+E does not open Sound
Enhancements. Check the feature again and the key works again.

A few keys are not on a menu, and those tell you. Outside the Inbox, press Space
on an episode with the Play Queue off and you should hear "The Play Queue is off in Customize
Features." A key that arranges rows says "That is off in Customize Features, on
the View menu."

#### What always stays

Some rows stay whatever you switch off, so you are never stuck:

- Customize Features, Interface Profiles and Preferences.
- Play, stop, volume and App Sounds.
- Undo, Bookmarks and Quiet Hours.
- Rename Folder and Delete Folder, for folders you already have.
- Signing out of AI and its privacy agreement. With **AI features** off they
  are on the Tools menu, under **AI Accounts and Privacy**.

Other rows stay while you are using them, so that you can undo what you did:

| This row stays | While |
| --- | --- |
| Clips | You have made a clip |
| Hide Caught-Up Podcasts | It is hiding podcasts |
| Custom Order, under Sort Podcasts | Your podcasts are in that order |
| Episode Filters, on a podcast | That podcast has a filter |
| Feed Credentials, on a podcast | That podcast is signed in |
| Copy, find and remove, on an episode | That episode is downloaded |

#### What these boxes do not change

With a few features, the box takes away the rows and the work carries on as you
set it up. A shared folder in Carry My Place still syncs, watched folders are
still watched, Global Hotkeys still answer, and your clean-up rules still run.
Turn those off in their own windows before you hide them.

Six boxes have no menu rows at all. Each says so, and names the setting that
does the job:

| To stop this | Go here |
| --- | --- |
| Automatic downloads | Preferences > Fetching, **Automatically download** |
| Pop-up notifications | Preferences > Telling you, **Desktop toasts for new episodes and finished downloads** |
| Cast's own sounds | Playback > Sound > App Sounds |
| Winamp letter keys | Preferences > Playing, **Winamp playback keys** |
| Notices about failing or quiet feeds | Preferences > Telling you, the **Tell me about** switches |
| Window names being announced | Preferences > Telling you, **Announce dialog transitions** |

Automatic checks and deleting old downloads are in Preferences too: **Look for
new episodes on a schedule**, under Fetching, and the clean-up rows, under Data.

Three boxes do change what Cast does. **Statistics** stops the counting and
keeps the numbers you have. **New-episode digest** stops the sentence at launch
about what arrived. With **Send to Tray** off, Alt+F4 no longer sends Cast to the tray;
the tray icon itself stays.

#### Get a feature back

1. Press **Ctrl+Alt+C**.
2. Type part of its name in **Search features**, and check its box. To get
   everything back, choose **Everything** in **Profile**.
3. Press **OK**.

If you forget where a feature went, type its name in the Command Palette
(Ctrl+Shift+P). If it is off, the palette says "off in Customize Features". If
the box is checked and the row is still missing, your interface profile is
hiding it: press Ctrl+Alt+Shift+G and choose Advanced.

#### Every switch in Customize Features

Here is every checkbox, under its heading. F1 on any box says what it is for.

- **Places**: Inbox, Play Queue, Downloads, Personal Audio, Playlists and
  Notifications.
- **Playing**: Now Playing window, QUILL Lineups, Transcripts and chapters,
  Show notes and your notes, Sleep timer, Speed controls, Sound Enhancements, Skipping,
  Winamp playback keys and Global hotkeys.
- **Library**: Folders and custom order, Find, Feed Check, Episode filters
  and smart playlists, Quick Actions and Choose Columns, Hide caught-up
  podcasts, and Watched folders.
- **Getting podcasts**: Directory search and Add by address, Follow ACB
  Media, Backups and OPML, Private feeds and directory credentials, and
  Spotify podcasts.
- **Keeping things**: Automatic downloads, Retention and housekeeping, Keep
  This Episode and Refresh Episode Audio, and Export my data and Delete all
  data.
- **Telling you**: Toasts, Sounds, New-episode digest, Feed failure and
  gone-quiet notices, Automatic feed check, and Dialog transition
  announcements.
- **Listening data**: Statistics, Recently played and Continue Listening, and
  Listening Places sync.
- **Around the app**: Status bar, Send to Tray, Tutorials, Command Palette and Go To,
  Share and export audio, Scribe for Documents, Quillins, and AI features.

### Changing keys

Every key in Cast can be changed. If a key is awkward for your hands, or
clashes with something your screen reader uses, move it.

1. Press **Ctrl+Alt+Shift+W** (Help > Keyboard Help > Keyboard Shortcuts).
2. Type part of a command's name to filter the list.
3. Select the command and give it a new key. Cast warns you if the key is
   already taken.

Keys are shared with QUILL and Quill Radio, so a change here changes them
there too. Most changes work at once. A few, such as Preferences on Ctrl+,,
wait until you next open Cast.

To see every key Cast answers to right now, including the ones you changed,
press **Ctrl+Alt+Shift+K** (Help > Keyboard Help > Keyboard Shortcuts Sheet). Type
"download" in its filter and you hear only the keys about downloading.
**Copy All** puts the list on the clipboard.

#### Keys that work from any program

Global Hotkeys give a few Cast commands a key that works even when Cast is
not the window you are in. Pause a podcast from your word processor without
switching windows.

1. Press **Ctrl+Alt+Shift+H** (Tools > Global Hotkeys, in the Advanced profile).
2. Choose a command and give it a key. Cast offers Play/Pause, Stop,
   **Now Playing window**, which brings the player to the front from
   anywhere, **Time Remaining**, which says how much is left without leaving
   what you are doing, and Show or Hide QUILL Cast. Cast already shows and
   hides on Ctrl+Alt+Shift+F12, so you only need a key for that one if you
   would like a different one as well.

The first time, Cast warns you that a system-wide key can take over the same
key in other programs. If another program already owns a key, Cast leaves it
alone.

The Play/Pause hotkey does not bring Cast to the front. If an episode will
not play, press Stop and then Play to load it again.

The Keyboard reference at the end of this guide lists every key Cast comes
with.

The last steps of the **Keys** lesson, in Help > Tutorials, move a key and set
up a key that works from any program, if you would like company while you do
it.

### Quillins

Quillins are QUILL's small add-ons. Cast has its own on the **Tools** menu, in
the Advanced profile. **Manage Quillins...** lists them. It comes with one sample Quillin, which signs in to
a private, members-only podcast. In this release only the Quillins that come
with Cast can run, and none run in Safe Mode.

### AI help

Some show notes are long. Cast can ask an AI about the show notes of the
episode you are on: sum them up, explain them, or answer a question such as
"when is the guest's book out?". It is the same AI help QUILL and QUILL Lite
have, on the same keys.

AI help stays off until you turn it on, and nothing is sent until you press a
key that asks. To turn it on:

1. Press **Ctrl+,** to open Preferences, choose **The window**, and check
   **AI help**. Press OK.
2. Open the **AI** menu (Alt+A), which is in the Advanced profile, and choose any
   row. The first time, the
   privacy agreement explains where the notes go. Nothing is sent until you
   accept it.

Now select an episode and press **Ctrl+Alt+Z** to ask about its notes, or
**Ctrl+Alt+G** for the Free AI Assistant, which sums up, explains or shortens
them. Show notes cannot be edited, so press **Copy** to take an answer to the
clipboard.

Everything on the AI menu:

| Row | Key | What it does |
| --- | --- | --- |
| Ask | Ctrl+Shift+8 | A conversation about the episode you are on |
| Which AI Am I Using | Ctrl+F8 | Say which AI is in use; twice opens Choose Your AI |
| Choose Your AI | Ctrl+Shift+F8 | Choose where Cast's AI comes from |
| Find and Follow | Ctrl+F3 | Find podcasts, then follow, file or queue them |
| Free AI Assistant | Ctrl+Alt+G | Sum up, explain or shorten the show notes |
| Ask About These Show Notes | Ctrl+Alt+Z | Ask a question about the notes |
| Ask About an Image | Ctrl+Alt+F5 | Describe the podcast's artwork, a show-note picture or a file |
| AI Usage | Ctrl+Alt+Shift+F2 | How much each AI you set up has been used |
| Connect or Sign Out | Ctrl+Alt+Shift+F4 | Sign in to or out of the free service |
| Privacy Agreement | Alt+Shift+F2 | Read the agreement again, or withdraw it |
| Use My Own AI Key | Alt+F2 | Use your own key, such as OpenAI, Google Gemini or Anthropic Claude |
| Use My ChatGPT Subscription | Alt+F5 | Use the ChatGPT plan you already pay for |

If the AI menu is hidden, by your interface profile or in Customize Features,
Connect or Sign Out and Privacy Agreement move to the Tools menu, under **AI
Accounts and Privacy**. Their keys stay the same, so you can always sign out.

The free service works for show notes. Ask About an Image needs an AI that can
see pictures: your ChatGPT plan, GitHub Copilot, or your own OpenAI, Google
Gemini or Anthropic Claude key. With the free AI in use its row says "(needs a connection that sees)".

#### Choose Your AI

Cast uses the same Choose Your AI window as QUILL and QUILL Lite, and keeps its
own choice, so choosing an AI here changes nothing in the other apps. Press
**Ctrl+Shift+F8**, or **Alt+F5** to land on the ChatGPT row ready to sign in.
The list has four rows: QUILL's free AI, My ChatGPT plan, My GitHub Copilot
and My own key. Each says its state, such as "in use" or "not
set up". Enter uses a row or signs in to it, and Delete signs a signed-in one
out. If you were already signed in to ChatGPT in Cast, nothing changes: it
stays in use.

**Which AI Am I Using** (**Ctrl+F8**) says which AI is in use, its model and
how much is left where the service says; press it twice quickly to open Choose
Your AI. The last cell of the status bar says the same thing in short, for
example "AI: ChatGPT plan", and Enter on it opens Choose Your AI.

Why not QUILL's Ctrl+4, Ctrl+6 and Ctrl+8? In Cast, Ctrl+1 to Ctrl+9 move
between your open windows, and in an episode list they run its Quick Actions,
so those keys were taken. Quill Radio uses the same keys as Cast.

#### Ask about the episode you are on

**Ask** (**Ctrl+Shift+8**) is a conversation about the episode you are on, on
whichever AI you chose. The show, the episode, where you are in it, the chapter
you are in, the chapter list and the show notes go with every message, read
again each time. The audio never does. The first line of the window says which
AI you are asking, such as "Asking My ChatGPT plan about this episode."

Type a question and send it with Enter, or Control+Enter if you chose that; the reply is read aloud and added to the
conversation. The **Quick questions** list (Alt+Q) starts with **What did I
miss in this episode?** and **Is this episode worth my time?**, then **Explain
this simply**, **What can I do here?**, which Cast answers itself and sends
nothing for, and **Summarise what is in front of me**. Press Enter on one to put
it in the message box. Every conversation is saved on this computer, and
**Saved Conversations** opens Cast's own.

**What Did I Miss in This Episode?** is also its own row on the AI
menu (D). It sends the show notes, the chapters, where you are and, when Cast
has the transcript, the transcript up to that point, and asks only about what
came before. If you have not started the episode, it says so and sends nothing.

#### Ask about a picture

**Ask About an Image** (**Ctrl+Alt+F5**) offers the pictures Cast knows about
for the episode you are on: the podcast's artwork and any pictures in its show
notes, named by their own descriptions when the show wrote them, and last, a
picture file on your computer. Cast fetches the picture you choose then, once,
because you asked. It never downloads artwork in the background. The picture
is made smaller to suit the AI before it goes, and the answer starts by saying
what was looked at and which AI described it. Asking about the same picture
again answers straight away and sends nothing.

With an AI that cannot see in use, nothing is fetched or sent. Cast offers to
switch to one that can, and if the show notes described their pictures, it
reads those descriptions to you instead.

Each Quill app signs in to ChatGPT on its own, so signing in here does not
sign in QUILL or Quill Radio, and signing out of one leaves the others
signed in. If another Quill app is already signed in, your browser remembers
you and it takes one Allow. You stay signed in until you sign out or remove the app in ChatGPT's settings; a brief problem on OpenAI's side does not sign you out.

The last step of the **Show notes, and what else the podcast sent** lesson, in
Help > Tutorials, turns AI help on with you.

#### Find and Follow

**Find and Follow...** (**Ctrl+F3**, on the AI menu) lets you say what you
want in plain words and have the AI do it with Cast's own tools. For example:
"Find two podcasts about birds, follow the better one and put it in a Nature
folder", or "Queue the newest episode of each podcast in my News folder."

Like every row here, it needs AI help turned on in Preferences. It also needs
an AI that can carry out tasks: My ChatGPT plan, My GitHub Copilot, or
My own key with a provider that runs tasks. With any
other AI in use, the row says "(needs an AI that runs tasks)", and
pressing it sends nothing and offers to switch.

What it can do:

- **Find podcasts** in the same directories Add Podcast searches, and say which
  ones you already follow. It can also read the podcasts you follow, your
  folders, and a podcast's newest episodes. Reading never asks you anything.
- **Follow a podcast.** It asks first. Then Cast reads the feed and shows you
  what you would be following, as text: the title, who makes it, how many
  episodes, and the newest few. **Apply** follows it; **Don't Apply**, or
  Escape, leaves things as they were.
- **Make a folder** and **move a podcast into a folder**, or back to the top
  level. Each asks first and shows the change as text, such as "Move: Bird
  Notes, From: the top level, To: Nature", before anything moves.
- **Add an episode to the Play Queue.** It asks first.

Each question has three answers: **Allow once**, **Allow for this task**, and
**Don't allow**. Enter is Allow once and Escape is Don't allow. Nothing you
allow carries over to the next task. It never unfollows, deletes or downloads
anything; those stay yours to do.

The podcast and episode you are on go with your first message, so "follow
more like this one" works.

#### Letting AI help with your podcasts

Below the rows above, the AI menu has a few more that are about your
podcasts rather than one episode's notes. Each one asks a question only when
you choose it, and each one that would change something shows you its
suggestions first. Nothing changes until you say so.

**Organise My Podcasts** (AI menu, P). Following dozens of podcasts
and never got round to folders? Choose this, and AI help suggests folders for
them, using the folders you already have where they fit. A list opens with
one suggestion per row, such as "Move: Tech Talk -- from no folder to
Technology". Every row starts as Accept. Press **Space** on any row you do not
want and it changes to Skip. **Accept All** (Alt+A) and **Skip All** (Alt+K)
change every row. Press **Apply Selected** and Cast makes the folders and
moves the podcasts you accepted, and tells you how many. Cancel, or Escape,
changes nothing. If AI help names a podcast or folder you do not have, Cast
leaves it out and tells you how many it left out.

**What Is This Podcast About?** (W). On a podcast with a description that says
nothing useful, this gives you two or three plain sentences about what it is
and who it is for. Cast says the answer and shows it in a window you can read
at your own pace and copy from.

**Is This Episode for Me?** (F). First, tell Cast what you care about in a
podcast: in Settings for This Podcast (Ctrl+Alt+,), fill in **What I care about
in this podcast**, for example "the interviews, not the news round-up". Then,
on any episode of that podcast, choose this row. You get one sentence starting
with Yes, Probably, Probably not or No, and the reason. It never skips or
hides anything; it only tells you.

**Summarise This Episode** (S). A short summary of an episode, for deciding
whether to listen. If Cast has the episode's transcript, it summarises that,
and if not it summarises the show notes. The answer always starts by saying
which it used, because a summary of the show notes is not a summary of what
was said.

**Build Me a Listening Run** (B). "I have 40 minutes." Type how many minutes
you have, and AI help picks unplayed episodes from your Inbox and New Episodes
that fit, in an order worth hearing. Cast measures the time itself, so the run
really fits. Review the list, then Apply Selected adds them to the end of your
Play Queue.

**Smart Playlist from a Sentence** (T). Describe the playlist you want, such as
"unplayed news under 20 minutes from this week". Cast shows the rules it would
save, one per row, in plain words. Apply Selected saves the smart playlist;
you can change its rules later like any other smart playlist. A podcast or
folder you named that Cast cannot find is left out and said.

**Name These Chapters** (H). When Cast has worked out an episode's chapters
from its transcript (Analyse Chapters, in Chapter 3), their names can be
rough. This asks AI help for better names from what is said in each chapter,
and lets you accept or skip each name on its own, because one wrong name
should not cost you the other eleven.

#### Tidying the podcasts you follow

Over the years a library collects podcasts that stopped years ago, a podcast
followed twice under slightly different names, and a feed that no longer
works. **AI > My Podcasts > Tidy the Podcasts I Follow** (I), in the Advanced profile,
finds them for you.
It needs no AI and sends nothing anywhere, so it works even with AI help
switched off.

Each row says what it found and offers one action: **Pause updates** for a
podcast with nothing new in over a year or a feed that keeps failing, and
**Unfollow** for a second copy. Space switches a row between Accept and Skip,
as in the other lists. Apply Selected pauses the ones you accepted, and asks
before each unfollow, with No selected, so nothing goes by accident. A paused
podcast keeps every episode; resume it any time from its menu.

#### AI task notifications

When you start an AI task or ask the AI something and then go to another program, QUILL Cast can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open **Choose Your AI** in the AI menu and choose a level in **Notify me about AI tasks**. Your choice is saved at once.

What to expect:

- A notification appears only while QUILL Cast is in the background. When QUILL Cast is in front, it tells you the usual way instead.
- QUILL Cast never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

#### What AI help will never do

You can count on these, every time:

- It never asks anything unless you choose a row or press its key.
- It never runs in the background, during a check for new episodes, or while
  Cast tidies its downloads.
- It never deletes, unfollows or spends anything on its own. Anything it
  suggests waits for you in a list, and nothing changes until Apply.
- It is sent titles, descriptions, show notes and transcripts. It is never
  sent a feed address or your support ID, and it is sent a picture file from
  your computer only when you choose one in Ask About an Image.
- It is off in Safe Mode.

### Where to go next

When you cannot remember where a setting lives, "Every row, section by
section" lists every row in Preferences, and "Every switch in Customize
Features" lists every feature you can turn off.

Help > Tutorials has three lessons for this chapter: **Preferences, and one
podcast's own settings**, **Podcast settings you will be glad you found**, and
**Decide what a row says, and what Enter does**.

Next, Chapter 7, Your podcasts, wherever you are, shows how to keep all of
this safe and take it with you.

## Chapter 7: Your podcasts, wherever you are

After a few months, your Cast is full of things you would hate to lose: the
podcasts you follow, the folders you sorted them into, your place in a dozen
half-finished episodes, notes, bookmarks, and a record of all the hours you
have spent listening. This chapter is about looking after all of that.

We will start with the fun part, your listening statistics and Year in
Review. Then we will make a backup, see how to put it back, move everything
to a new computer, and keep your place in step when you listen on more than
one computer or in both Quill Radio and Cast.

Most of these commands start in the Standard profile, and a few in Advanced. If
one is missing from the Podcasts or Tools menu, choose a bigger profile in **View > Interface Profiles**
(**Ctrl+Alt+Shift+G**), or find it by name in the Command Palette (Ctrl+Shift+P).

### Listening statistics

Ever wondered how many hours went into podcasts this year? Cast keeps count,
on your computer and nowhere else.

1. Press **Ctrl+Alt+Shift+S** (Tools > Listening Statistics).
2. In **Period** (Alt+P), choose this week, this month, this year, or all
   time.
3. If you file podcasts in folders, **Folder** (Alt+F) narrows the report to
   one folder and every folder inside it, or to podcasts in no folder at all
   ("Unfiled"). A podcast filed in two places is counted once.
4. Tab to the **Listening report** (Alt+R) and arrow through it line by line.

The report tells you how long you listened, how much time faster playback
gave back to you, how many episodes you finished, and your podcasts with the
most-listened at the top. Times are said as words, "3 hours, 47 minutes", so
your screen reader never reads them as a time of day.

If you would rather Cast did not count, press Ctrl+Alt+C and uncheck
**Statistics**. Nothing you play from then on is counted, and the numbers you
already have are kept. Check it again and counting starts again. The Just
Listen and Earshot-like sets switch it off too.

The buttons under the report:

- **Copy** (Alt+C) puts the report on the clipboard, for bragging rights.
- **Year in Review...** (Alt+Y) tells the story of your year in a few
  friendly sentences: how long you listened, your top podcasts and what share
  of the year each took, your busiest month, and how many days you listened.
  Choose a different **Year** (Alt+Y) to look back further. **Copy** (Alt+C)
  puts the story on the clipboard, and **Save as Text...** (Alt+S) saves it
  as a file.
- **Export CSV...** (Alt+E) saves every listening session as a file you can
  open in a spreadsheet.
- **Clear Statistics...** (Alt+S) deletes the listening log and nothing
  else. Your podcasts, places and notes stay as they are.

Statistics and Year in Review are windows of their own. You can leave them
open, go back to your library, and come back from the Window menu. Press
Ctrl+Alt+Shift+S again and the same window comes to the front with the latest
numbers. Escape or Ctrl+W closes either one, and you are back where you
opened it.

If you enjoy a streak, open Preferences (Ctrl+,), choose **Data**, and check
**Show listening streaks in Statistics**. Your streak then shows in the report
and in Year in Review. A streak that ran through yesterday still counts, so
you have all of today to keep it going. The same section has **Keep my
listening history for**, from not at all to forever, if you would rather Cast
remembered less.

> **QUILLBert found something:** Year in Review doesn't wait for December.
> Press Alt+Y in Listening Statistics whenever you like, and its Year list
> switches between this year and last. He looked in March and found he'd
> already spent eleven hours on a podcast about bread. He isn't sorry.

If you would rather be walked through it, Help > Tutorials has a lesson called
**How much did I actually listen?**.

### Backing up your podcasts

A backup is one file holding your whole library: the podcasts you follow,
your folders and playlists, your Lineups, your place in each episode, your
notes, statistics, bookmarks and Go To order. Put it on a memory stick or in a cloud
folder, and you can always get back to where you are today.

Back Up My Podcasts and Restore from a Backup start in the Standard profile,
and their keys work only when those rows are showing. In the Simple profile,
type "back up" or "restore" in the Command Palette
(Ctrl+Shift+P) instead.

1. Press **Ctrl+Alt+Shift+B** (Podcasts > Backup and Transfer > Back Up My Podcasts).
2. Cast asks whether to include your downloaded episodes. The answer starts
   at No. Downloads can be huge, and Cast can fetch them again. Say Yes only
   if you want the audio files too.
3. Choose where to save the file and press Save.

Cast tells you when the backup is written, and where: "Backup saved to
podcasts.qcbackup in Documents." Do it now, while you think of it.
Then do it again whenever you have spent an evening sorting folders.

#### Restoring from a backup

When you need your library back, from a backup you made earlier:

1. Press **Ctrl+Alt+F12** (Podcasts > Backup and Transfer > Restore from a Backup).
2. Pick the backup file.
3. Check the backup date and the number of podcasts. Restoring replaces
   podcasts, playlists, positions and notes on this computer. The answer
   starts on **No**, so Enter cancels. Choose **Yes** to restore the backup.

The backup replaces the library on this computer. Anything playing stops
first, and your podcasts are back straight away, with no restart. Cast says
what came back. If the files were restored but the window could not show them,
it says that too, and asks you to restart Cast to see your library.

**If Restore fails**, keep your backup file. A restore needs free disk space
for the incoming files and for the files they replace, so check your space
before you try a large backup again. If Cast says the backup holds
unreadable settings or damaged episode data, try another backup.

If a restore fails partway, Cast puts your previous files back. If it cannot,
its message names a folder of recovery copies: keep that folder, and check
your library before you try again. Leave Cast open until it tells you the
result.

#### Exporting your data to read

Sometimes you want to look at your data, or use it in another program.
In the Advanced profile, **Podcasts > Backup and Transfer > Export My Data** (**Ctrl+Alt+Shift+E**)
writes everything Cast
knows about your listening to one readable file: the podcasts you follow,
folders, the Play Queue, playlists, notes, statistics and what you played
recently.

Cast cannot restore from that file. For a copy you can put back, use Back Up
My Podcasts. For a list of only the podcasts you follow, to take to another
podcast app, use Export OPML, which Chapter 4, Finding podcasts you will
love, covers.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Back it up, move it, and keep your place**. It makes a backup with you, then
covers the move to a new computer and keeping your place in step.

### Starting over

If you want a clean slate on this computer, choose Advanced in Interface
Profiles (Ctrl+Alt+Shift+G) and
choose **Podcasts > Backup and Transfer > Clear All Podcast Data from This Computer**
(**Ctrl+Alt+Shift+D**), an Advanced row. It unfollows every podcast and
clears your Play Queue, playlists, Inbox folders, statistics and history.
Cast asks twice, with No selected each time, then asks separately whether to
delete your downloaded files as well. Make a backup first if there is any
chance you will want it back.

It only ever clears this computer. Your phone, your other computers and the
shared folder you use to keep your place in step are left exactly as they
are, so tidying a laptop can never empty anything else.

### Moving your setup to a new computer

New computer? You can bring everything you have set up across in one file,
including the things a backup does not cover, such as your settings and the
keys you changed.

1. On the old computer, press **Ctrl+Alt+Shift+X** (Podcasts > Backup and Transfer > Export My Setup)
   and save the file.
2. Copy it to the new computer, by memory stick, email or a cloud folder.
3. In Cast on the new computer, press **Ctrl+Alt+Shift+N** (Podcasts > Backup and Transfer > Import My Setup) and pick the file.
4. Cast tells you what the file holds before anything changes. Confirm.
5. Close Cast and open it again, so it reads everything back in.

The file carries the podcasts you follow, folders, playlists, settings, your
Go To and Quick Action order, bookmarks, and any keys you changed. If you use
Quill Radio, your stations and saved places come too.

Passwords stay behind, for your safety. On the new computer you will enter
private feed sign-ins again, through **Feed Credentials** on the podcast's
context menu. Cast reminds you of this before it imports. Importing replaces
what is on the new computer, so do it before you start setting things up
there.

> **A note from QUILLBee:** Four commands in this chapter sound alike, and
> they do different jobs. Back Up My Podcasts makes a copy you can put back.
> Export My Setup is for a new computer, and carries your settings and keys as
> well. Export My Data is for reading, and can't be put back. Export OPML,
> from Chapter 4, is only the list of podcasts you follow, for another app.

#### One backup for every QUILL app

A fifth command goes further than all four. **Podcasts > Backup and Transfer > Back Up Family Settings...** (**Ctrl+Shift+F10**) saves the settings of every QUILL app on
this computer in one zip file: Cast's podcast subscriptions, folders and
playlists, podcast settings and Quick Actions order, with Quill Radio's
stations, your quiet hours, bookmarks and keys, and the settings of QUILL, QUILL
Lite, Quill Weather and the rest. QuillVille and the other QUILL apps make the
very same file, so a backup made in any of them restores in any of them, and
you never need QuillVille for it.

On the new computer, press **Ctrl+Shift+F11** (**Podcasts > Backup and Transfer > Restore Family Settings...**) and choose the file. Cast says which apps' settings it will
change. If another QUILL app is open, it asks you to close that app first and
stops. Then it asks Yes or No, and writes nothing until you choose Yes. Because
Cast itself is open, the restore is made ready rather than written straight
away: close Cast, and your settings are put back the next time a QUILL app
starts while no other QUILL app is open. A message then says which apps were
restored, and names each account to sign in to again, such as your
Audiobookshelf servers.

The difference from Back Up My Podcasts: that backup is Cast's own, while the
family backup carries every QUILL app's settings, your queue and which
episodes you have played, but never downloaded episodes or recordings; when you
make it, Cast names the folder your downloads are in and its size, so you can
copy it yourself. Private feed sign-ins stay behind either way. The whole story,
with where each app keeps its data, is on the website: [Moving to a new
computer](https://www.quillforall.org/moving-to-a-new-computer.html).

### Keeping your place on more than one computer

If you listen on a laptop in the kitchen and a desktop in the study, you want
to pick up on one where you stopped on the other. Cast can keep your place in
each episode in step between them, through a folder you already sync with
Dropbox, OneDrive, Google Drive, iCloud Drive or a network share. There is no
account to make, and nothing goes anywhere except that folder.

You set this up once on each computer. Your settings are kept only when you
press **Save**; **Close**, or Escape, leaves them as they were.

1. Press **Ctrl+Alt+F10**, or open the Tools menu (Alt+O) and choose
   **Carry My Place Between Machines...** (C).
2. Check **Carry my place between machines**.
3. In **Shared folder**, choose the synced folder. **Browse** helps you find
   it.
4. Choose how to share. **Encrypted, for my other QUILL machines** locks your
   places with a recovery phrase. **A plain file other apps can read** needs
   no phrase and works with other podcast apps that understand it. You can
   use either or both.
5. If you chose encrypted, press **Make a New Phrase** and write the phrase
   down. **Read My Phrase Aloud** says it to you. Your other computers
   need it to join.
6. Give this computer a name in **Name for this machine**, such as "Kitchen
   laptop".
7. Press **Sync Now**. The **What happened** box says what came back and what
   went out.
8. Press **Save** to keep these settings.

On your other computer, do the same, choosing the same folder and typing in
the same phrase.

Cast reads the folder when it opens and when you press Sync Now, so your
place never jumps while you are listening. Turn on **Sync when playback
stops, as well** to send your place every time you pause. When the two
computers disagree, the most recent place wins, so if you went back to hear
something again, that is where you will be.

If this computer's own file in the shared folder has been changed by something
else since Cast last wrote it, such as a restore from a backup or a copy from
another computer, Cast leaves it exactly as it is and tells you, rather than
writing over it. It then starts a fresh file of its own under a new name, so
your place keeps travelling, and the other file is never touched. If Cast
cannot write its file at all, it says that too, so your place never quietly
stops travelling.

Cast is careful about what it reads, too, and says in one sentence whenever it
skips or corrects something:

- A file that has not finished downloading from your cloud service is tried
  again next time.
- A device you have not used for six months no longer counts, so its old
  places cannot win.
- A device whose clock is wrong, and dates its places in the future, cannot
  win every time; its places count as written when it last synced.

With the plain file, **Include episode and file names** lets Cast name an
episode when it tells you about a disagreement. Turn it off if you would
rather the shared folder knew less about what you listen to.

**Also share the podcasts I follow** goes one step further. Follow a podcast
on one device and it appears on the others, in the same folder and at the same
speed. Stop following it on one, and it goes from the others too. Here is what
to know before you turn it on:

- Anybody who can see the shared folder can read the list of podcasts you
  follow. That is why it is off until you choose it.
- Private podcasts, ones you sign in to or whose address carries a key, never
  go in the folder. Cast tells you how many it kept back.
- When a podcast leaves because you stopped following it elsewhere, only the
  follow goes. Your downloaded episodes stay on this computer, and so does
  your listening history. Follow it again and everything comes back.
- Every podcast added or removed this way is named when you sync, such as
  "Stopped following Blind Abilities, removed on Studio PC", so nothing
  changes without you hearing about it.
- If your phone puts a podcast in two folders, Cast files it in the first
  one and leaves the phone's second folder alone.

Once podcasts are shared, you decide how much another device may change here.
These choices are in the same window, in the **What goes in that folder** group:

- **Podcasts followed on another device:** *Follow them here too*, or *Tell
  me, and let me choose*. With the second, Cast names a new podcast once after
  a sync and leaves it for you to follow.
- **Podcasts unfollowed on another device:** *Unfollow them here too*, or
  *Keep following them here*. With the second, Cast tells you once and changes
  nothing.
- **Share folders, and which folder each podcast is in.** Turn it off to keep
  your folders on this computer. Folders another device shares are left as
  they are, never removed.
- **Keep each podcast's playback speed the same.** A podcast's own speed
  follows you. Your general speed is never changed.
- **Sharing includes podcasts I follow from now on.** Turn it off and each
  podcast you follow on this computer from now on starts as kept on this
  computer only.

#### Sharing your Collections

Collections are the publisher lists that Chapter 4 describes. Two more check
boxes in the same group share them, and both start off:

- **Share the podcast lists I follow** shares the lists you follow, your own names for
  them, and their order.
- **Share my collection podcasts** shares which podcasts you follow in My
  Collection Podcasts.

To use them:

1. Check the ones you want, and press **Save**.
2. Press **Sync Now**. These two travel only when you press it, never when
   playback stops.
3. Do the same on your other computer, which needs QUILL Cast 2.1 or later.

On the other computer, a podcast arrives without its episodes. Open it in **My
Collection Podcasts** and choose **Refresh Feed** to fetch them. Audio, your
places and the collection queue are not shared this way. If a podcast is removed
on another device, its episodes and your places stay on this one.

If you changed the same list on both computers, Cast changes neither and tells
you. To keep this computer's version, check **Keep this computer's changes if
devices disagree** and press Sync Now again. It applies to that one sync.

Anybody who can see the shared folder can read these lists.

#### When another device unfollows many podcasts

Cast unfollows up to five podcasts by itself when you unfollowed them on
another device. If there are more, it keeps them all and tells you. Open
**Carry My Place Between Machines** and choose **Sync Now**. The **Podcasts
Unfollowed on Another Device** window lists each one with a check box, and none
is checked. Press Space to check the ones to stop following, then choose
**Unfollow Checked, Keep the Rest**. Cast syncs once more and says what it
removed. Choose **Decide Later** to be asked at the next Sync Now.

#### Podcasts whose address looks private

Paid podcasts often give each listener a personal address. Anyone who has it
can listen as you, so Cast does not write it in the plain sync file. Your places
in that podcast still sync. Cast cannot spot every private address, so if you
want to be certain about a podcast, see **Keeping one podcast on this computer** below.

Cast can also be wrong about a public podcast. If so, open **Settings for This
Podcast**, check **Share this podcast's address, which looks private**, and
save. This choice is for the computer you are on.

#### Folders on your other devices

When you share your podcasts' folders, renaming, moving or removing a folder on
one device does the same on the others. Removing a folder moves what was in it
up a level. It never unfollows a podcast.

#### Keeping one podcast on this computer

Some podcasts are nobody else's business. In **Settings for This Podcast**,
check **Keep this podcast on this device only**, and nothing about it goes to
the shared folder: not that you follow it, not its folder, not your place in
its episodes. Nothing about it is taken from the folder either. It is not an
unfollow, so your other devices keep it exactly as they have it. The choice is
for this computer only; set it on each device where you want it.

A podcast you sign in to, or whose address carries a key, is always kept on
this computer. Its box is checked and cannot be changed, and Cast says why.

### Cast and the other Quill apps

If you use Quill Radio or QUILL as well, Cast shares with them, so you never
have to keep two of anything.

#### Your place between Quill Radio and QUILL Cast

If you also use Quill Radio, you never need to remember which app you were
in. Both apps share one place per episode on the same computer. Pause an
episode in Radio, open it in Cast, and it carries on, and Cast tells you so:
"Picking up where you left off in Quill Radio, at 1 hour 2 minutes 3
seconds."

An episode finished in either app is finished in both.

#### Lineups in both apps

Your QUILL Lineups live in one file that Cast and Quill Radio share. A Lineup
you make in one app is there in the other, both can be open and editing at
once, and Cast sends Quill Radio anything in a Lineup that only Radio can
play, such as a station. Each app keeps its own Start Here. Chapter 9 has the
whole story.

#### Sharing with QUILL

QUILL Cast, QUILL and Quill Radio keep your podcasts in one shared store on
your computer. Follow a podcast here and QUILL's Podcasts follows it too,
with the same Play Queue, places, notes and downloads. Your Personal Audio
files stay where they are on your disk.

Uninstalling QUILL Cast never deletes any of it. If you come back, your
podcasts are waiting.

#### Sending an episode to Quill Converter for Auphonic

Auphonic is an online service that levels and cleans up a recording. Quill
Converter is the family app that sends files to it, from your own Auphonic
account. Cast can put a downloaded episode, or a recording you keep as an
episode, in Quill Converter's queue for you.

1. Download the episode and select it. To send several, select them all in
   an episode list.
2. Choose **Episode > Share and Send > Process with Auphonic in Quill Converter...**
   (**Alt+Shift+Q**).
3. Quill Converter opens with the file in its queue. Cast says "Sent" and
   the file name, and that nothing has been uploaded.
4. In Quill Converter, choose **Convert > Process with Auphonic** (Ctrl+Shift+A).

Cast never uploads anything. Quill Converter asks you to confirm before
every upload, and **Cancel** is the default answer. Several episodes arrive
in the order of the list, and the queue keeps that order. It is the track
order if you choose one multitrack production.

Cast sends nothing and tells you why in these cases:

- **Auphonic (beta)** is off in Quill Converter. To turn it on, open Quill
  Converter and check **Auphonic (beta)** in **File > Preferences**.
- Cast is running in Safe Mode.
- Quill Converter is not installed.
- An episode in the selection is not downloaded, its file is gone, or
  Auphonic does not take that kind of file.

#### Posting what you are listening to on Mastodon

Tell people on Mastodon what you are listening to, without leaving Cast.

1. While an episode is in the player, press **Alt+Shift+X**, or choose **Episode > Share and Send > Post What's Playing to Mastodon...**. The key is the same in QUILL Player, QUILL Cast
   and Quill Radio.
2. The Post to Mastodon window opens with the words already written and your
   cursor in them. They name the episode, the
   podcast and how far in you are, with the podcast's own web page on the next
   line when it has one. That page is left out for a podcast that needs a
   sign-in, or when its address could carry a private key. The feed's address
   is never added.
3. Change anything you like. **F7** checks the spelling. You can also choose
   the account, who can see the post, and its language.
4. Press **Post**. Nothing is sent before that; **Escape** closes the window
   without posting.

The first time, the Mastodon Accounts window opens so you can sign in to your
server. Accounts are the ones QUILL uses, so one you added there is already
here. Read the words before you post: the titles are the publisher's own, not
any new name you gave them. If nothing is playing, Cast says so. Posting is off
in Safe Mode.

The Simple interface profile hides this row, and its key with it. There, press **Ctrl+Shift+P**, type "Mastodon" and choose the command there.

To send one person a link that opens the episode at this moment, use **Share
This Moment** instead: it copies the words and a QUILL Cast link.

#### Posting an episode to WordPress

If you look after a WordPress website, Cast can post an episode there for
you. Download the episode first, select it, then choose
**Episode > Share and Send > Post This Episode to WordPress...** (**Ctrl+Alt+P**).

Cast uploads the audio to your site's Media Library. If the same file is
already there, it asks whether to use that one. If the episode has no
transcript, Cast offers to make one first. Choose your language, local model
and speaker options in **Transcribe a Recording**. This step runs locally.
Review the WordPress upload separately. Cast writes a
post with a player, the show notes, the chapters with their times, and the
transcript folded away under the player. A transcript made this way is also
kept for the episode in Cast, so you can read it, search it, make clips by
its words, and use it for chapters and the AI features, without making it
again.

Nothing is published. The post is a draft on this computer, and Cast opens
QUILL with it, so you can read it through and publish it from the WordPress
submenu of QUILL's File menu. If QUILL cannot start, the draft waits for
you, in QUILL and in QUILL Lite: choose Open Local Draft in the WordPress
submenu of their File menu.

You connect your site once, in QUILL or QUILL Lite, with Connect a Site in
the WordPress submenu of their File menu. Their user guides have a whole
chapter on WordPress.

#### Converting a linked document with Scribe for Documents

Show notes often link a transcript, slides or a paper as a PDF or a
document. Scribe for Documents, a service from Pneuma Solutions, can turn
that into an accessible document for you: Word, accessible HTML, tagged
PDF, EPUB, DAISY with audio, MP3 audio or braille, with the headings,
reading order and tables rebuilt and the pictures described. This part of
Cast is Powered by Scribe for Documents.

Nothing leaves your computer until you say so. Before each conversion Cast
shows you what will be fetched, and where it goes, and waits for you to
press **Send and Convert**.

| Menu | What is there |
|---|---|
| **Episode > Share and Send > Convert Linked Document with Scribe for Documents...** | The selected episode's linked documents |
| **Tools > Scribe for Documents** | Conversions on This Computer, Documents in My Scribe Account, Scribe Status, Repeat Last Scribe Message, Scribe for Documents Options |

On the Episode menu the row's letter is D; on the Tools menu, S opens the
Scribe for Documents submenu.

These rows are in the Advanced interface profile. In Simple and Standard,
press **Ctrl+Shift+P** and type "Scribe". If you never use Scribe, uncheck
**Scribe for Documents** in Customize Features and they all go.

The first time you use a Scribe command, your browser opens at Scribe's
own sign-in page, and you hear "Your browser is open at Scribe for
Documents. Sign in there, then come back to QUILL Cast." Sign in, come back, and
press **Continue**. One sign-in covers every QUILL app on this computer, and
QUILL Cast never sees your Scribe password. You use your own Scribe account and
pay Scribe for your own pages; a new account has 100 free pages.

Step by step:

1. Select the episode in the episode list.
2. Choose **Episode > Share and Send > Convert Linked Document with Scribe for Documents...**, or press Alt+Shift+F6.
3. Cast looks for links that point straight at a file Scribe takes: a PDF,
   a Word or other text document, a spreadsheet, a presentation, a picture,
   an EPUB or a MOBI.
   - **None:** you hear "This episode's show notes link no documents Scribe for Documents can convert." Nothing opens.
   - **One:** the Convert dialog opens straight away for that link.
   - **Several:** a list opens first, **Choose a Linked Document**. You hear,
     for example, "Choose a Linked Document dialog, Linked documents in
     this episode's show notes, 3, Transcript (example.org), 1 of 3". Each row starts with the
     link's own words, then where it goes; a link with no words of its own
     reads as the file and its site, such as "Notes.pdf on example.org".
     Arrow to the one you want and press Enter.
4. The Convert with Scribe for Documents dialog opens on **What will be
   sent**, which names the link: "The file at https://example.org/Notes.pdf
   will be fetched by Scribe for Documents...". Scribe fetches the file
   itself, so its size and pages are known only once Scribe reads it.
5. Press Tab, check the formats you want back (Word is the usual one), and
   press **Send and Convert**. You hear each stage once.
6. When it is done you hear one sentence, for example: "Scribe for
   Documents made Notes.docx in Documents\Scribe for Documents\Notes. Open
   it from Conversions on This Computer."
7. Open Conversions on This Computer (Alt+Shift+F7), choose the row and press Enter.
   Word, HTML and EPUB open in QUILL, or in QUILL Lite when QUILL is not
   installed; MP3 and DAISY open in Quill Media Player. **Next Steps...**
   lists the same choices by name, such as **Open in QUILL (Word)**.

Cast never opens the result by itself. Another app coming to the front
would cut the result sentence off, so you open it when you are ready.

Only direct links to files work. A link to a web page, or to a file behind a
sign-in, is not offered: Scribe for Documents does not take web pages.

Keys:

| Command | Menu | Key | What it does |
|---|---|---|---|
| Convert Linked Document with Scribe for Documents | Episode | **Alt+Shift+F6** | Converts a document the selected episode's show notes link |
| Conversions on This Computer | Tools > Scribe for Documents | **Alt+Shift+F7** | Every Scribe job on this computer, and what it is doing |
| Documents in My Scribe Account | Tools > Scribe for Documents | **Alt+Shift+F8** | Your documents on Scribe, and the Trash |
| Scribe Status | Tools > Scribe for Documents | **Alt+Shift+F9** | Says what the running job is doing, once |
| Repeat Last Scribe Message | Tools > Scribe for Documents | **Alt+Shift+F10** | Says the last Scribe message again |
| Scribe for Documents Options | Tools > Scribe for Documents | **Alt+Shift+F11** | Sign in or out, your account, the download folder, how much is spoken |

Inside the Scribe windows:

| Where | Key | What it does |
|---|---|---|
| Conversions on This Computer list | Enter | Open Result |
| Conversions on This Computer list | Delete | Remove from List |
| Conversions on This Computer and Documents in My Scribe Account lists | Applications key or Shift+F10 | Every command for the row |
| Conversions on This Computer | Escape | Closes it, back to where you were |
| Documents in My Scribe Account list | Enter | Download Formats |
| Convert dialog, What will be sent | Enter | Send and Convert |
| Convert dialog, while a voice sample plays | Escape | Stops the sample |
| Any Scribe window | F1 | The control you are on, then what the window is for |

These keys are the same in Quill Media Player, Quill Converter, QUILL
Studio, QUILL Cast, Quill Beacon and QUILL Social. QUILL and QUILL Lite are
different: there Alt+Shift with F6 to F11 are editing commands, and the
Scribe commands have no key until you give them one in the Keymap Editor.

When something goes wrong, you hear one sentence that names Scribe for
Documents and the file, and usually Scribe's own reason. QUILL Cast adds a code,
such as QUILL-SCRIBE-PAGES, which you never hear. It is in the Details box in
Conversions on This Computer and in **Copy Details**, for when you ask for help.

| Code | What you hear | What to do |
|---|---|---|
| QUILL-SCRIBE-SIGNIN | "Your Scribe for Documents sign-in has ended. Conversions are paused until you sign in again." | In Conversions on This Computer, press **Sign In...** on the job. It carries on when you are signed in. |
| QUILL-SCRIBE-SIGNIN-LOCAL | That no port could be opened to receive the sign-in, or that the browser could not be opened | Allow QUILL apps in your security software, then **Try Again**. Or press **Copy Sign-in Link** and paste it into any browser. |
| QUILL-SCRIBE-PAGES | "Scribe for Documents could not convert Notes.pdf:", Scribe's message, then "Use Buy Pages in the Conversions on This Computer window, then Retry." | Press **Buy Pages**, buy pages in your browser, then **Retry**. Without pages, Scribe still makes a free preview of the first two pages. |
| QUILL-SCRIBE-PASSWORD | "Notes.pdf needs its password. Open the Conversions on This Computer window to enter it." | Press **Enter Password...** on the job. After three wrong tries, press **Retry** for three more. |
| QUILL-SCRIBE-BUSY | "Scribe for Documents asked QUILL Cast to slow down; trying again in a minute." | Nothing. QUILL Cast waits a minute and carries on. |
| QUILL-SCRIBE-NOTDOC | "Scribe for Documents cannot convert Data.xml: it takes PDF, pictures, Office, OpenDocument, text, EPUB and MOBI files, not web pages." | Save the file as Word or PDF and send that. |
| QUILL-SCRIBE-TOOBIG | "Video.pdf is 612 MB. Scribe for Documents takes files up to 500 MB." | Split the document, or save a copy with smaller pictures. Nothing was sent. |
| QUILL-SCRIBE-GONE | Scribe's reason; the row says "No longer in your Scribe account" | Press **Remove from List**, and convert the file again if you need it. |
| QUILL-SCRIBE-OFFLINE | "Reconnecting to Scribe for Documents; your conversion is still running there." | Nothing, usually. QUILL Cast reconnects by itself without uploading again, and says nothing when it is back. |
| QUILL-SCRIBE-SAVE | That the download folder is not writable or could not be made | Free some space or choose another **Download folder** in Options, then **Retry**. No more pages are used. |
| QUILL-SCRIBE-OFF | "Scribe for Documents is disabled in Safe Mode." | Start QUILL Cast normally. Nothing was queued. |
| QUILL-SCRIBE-FAILED | "Scribe for Documents could not convert Notes.pdf:" and Scribe's reason | Press **Retry**. If it fails again, press **Copy Details** and send that to support. |

Questions people ask:

**Does QUILL Cast send anything without asking?** No. Every upload needs **Send
and Convert** in the Convert dialog, which first says exactly what will be
sent and where. There is no "don't ask again".

**Will a second format cost more pages?** No. Pages are charged once for each
document. Use **Download Formats...** in Documents in My Scribe Account for another
format of a document already in your account.

**Can I use QUILL Cast and QUILL at the same time?** Yes. Every QUILL app on this
computer shares one sign-in, one queue and one Options window. Only one
sends at a time, and only the app running the job speaks; the others show
the same rows quietly. If another QUILL app is running the job, the result
sentence ends "Open it from the Conversions on This Computer window."

**Can I stop a conversion?** Scribe cannot be stopped once it starts.
**Cancel Waiting** stops QUILL Cast waiting and downloading, and says so.

**What happens if I close QUILL Cast during a conversion?** Nothing is lost. The
next QUILL app to start downloads what was made and tells you once.

**Where is the privacy information?** In Scribe for Documents Options, under
**Powered by Scribe for Documents**, and in the QUILL user guide's Scribe for
Documents chapter: where documents go, how long they are kept, and how to
delete them.

**Why is a link missing from the list?** Only links that end in a file type
Scribe takes are listed. A link to a web page, or one with no file name, is
left out; open it in your browser and save the document first.

F1 in the Scribe windows:

| Window | What F1 tells you |
|---|---|
| Convert with Scribe for Documents | What is sent and where, the formats, the settings, and the pages it uses |
| Conversions on This Computer | The jobs, their stages, and every command on a job |
| Documents in My Scribe Account | Your documents and the Trash, and what each button does |
| Scribe for Documents Options | The family's one set of Scribe choices |
| Sign In to Scribe for Documents | Signing in on Scribe's own page, in your browser |
| Password for Notes.pdf | A PDF's password, used once and never saved |
| Choose a Linked Document | The links here that point straight at a file Scribe can take |


### Where to go next

Help > Tutorials has **Back it up, move it, and keep your place** for the
backup and the move, and **How much did I actually listen?** for your
statistics and Year in Review.

If anything ever puzzles you or goes wrong, Chapter 8, When you need a hand,
is there for you.

## Chapter 8: When you need a hand

Sooner or later it happens to all of us. You wonder what a checkbox does.
You forget where a command lives. You unfollow the wrong podcast. An
announcement goes past while you were in another window. A feed will not
behave. This chapter is for those moments.

We will go through the help Cast has built in, roughly in the order you are
likely to need it: asking about the control you are on, finding a command
you have forgotten, taking back a mistake, hearing a message again, and
learning Cast with the tutorials. Then come updates, getting in touch with a
person, and answers to the questions people ask most. The good news first:
very little in Cast can go wrong for good.

Most of what follows lives on the Help menu, **Alt+H**.

### Press F1 anywhere

Every window in Cast answers **F1**. You hear what the control you are on
does, then what the window is for. On a checkbox and not sure what checking it
changes? Press F1 before you check it. Try it now on anything in the main
window.

On the episode list, F1 also says which menu items are dimmed for the episode
or podcast you are on, and why: "Download Episode: this episode is already
downloaded." Your screen reader calls them unavailable.

### Finding a command you have forgotten

You know Cast can do something, and you cannot remember where it is. Three
things help.

The **Command Palette** lists every command in Cast, including the Advanced
ones and anything you have switched off.

1. Press **Ctrl+Shift+P** (Help > Command Palette).
2. Type a few letters of what you want, such as "sleep" or "backup".
3. Arrow to the command and press Enter.

If a command cannot be used right now, the palette tells you why.

If Ctrl+Shift+P does nothing, **Command Palette and Go To** is switched off.
Press **Ctrl+Alt+C** to check it again.

**Go To** (**Ctrl+G**) is a short numbered list of places. Press a number
and you are there. Chapter 2, Finding your way around, shows how to choose
your own ten.

The **Keyboard Shortcuts Sheet** (**Ctrl+Alt+Shift+K**) lists every key Cast
answers to, including any you changed, with what each one does. Type in its
filter to narrow it.

The **Quick Key Card** (**Alt+Shift+/**, on the Help menu) is a short page with
the 30 keys you will use most, grouped by task.

When a menu item is dimmed, Cast tells you why, in the status bar and to
screen readers that read menu help: "Download All Episodes: nothing to
download, all 40 are already here." The same reason comes up if you press a
Quick Action key on a row where that action cannot run.

### Taking back the last thing you did

Unfollowed the wrong podcast? Press **Ctrl+Z** (Edit > Undo Last Action, and
the Edit menu is **Alt+I**). Cast brings back what you removed, files and
all, and says what it did: "Undid Unfollow. Brought back The Daily, with 412
episodes and 3 downloaded files."

Undo covers unfollowing, Remove All Episodes, Remove All Downloads, Mark All
as Played, deleting a recording, and the changes you make in the Lineups
window. Ctrl+Z takes back the most recent one.
Press it again and it takes back the one before.

Sometimes the mistake was a few steps ago, and you want to keep what you did
since. Choose **Edit > Undo History** (**Ctrl+Shift+Z**). It lists the last ten
things you can take back, newest first, each saying what undoing it would
bring back. Choose one and press **Undo This One**. Only that step comes
back; the others stay as they are. Quill Radio has the same list.

You never have to wonder whether something can be undone. When it can, Cast
ends its message with "Ctrl+Z undoes this." If part of it cannot come back,
such as a private feed's saved password, Cast says so in the same sentence,
and you can enter it again in Feed Credentials.

And remember that every question that would delete something starts on
**No**. Pressing Enter too soon is always safe.

### Hearing it again

Announcements go by fast, and you may have been reading something else.

- **Repeat Last Result** (**F9**) says the last thing Cast told you again,
  and what you can do about it.
- **Activity** (**Shift+F9**) lists everything Cast reported this session,
  good news and bad, newest first, one sentence a row. Press Enter on a row
  to take its first action. **Retry** tries it again, **Open Folder** shows
  the file in File Explorer, and **Copy Details** copies the row for a
  message to support.
- **Help > Support > Recent Problems** keeps the failures from this
  session and earlier ones: feeds that would not load, downloads that failed,
  streams that dropped, each with its reason and time. **Retry** tries the
  selected one again. **Copy All** gives you the whole list as text for a
  message to support, without any passwords. **Clear List** empties it.
  On a download that failed, **Copy Details** copies just that one: what
  Cast said, the podcast and episode, the name of the server, the time and
  Cast's version, never a full address, a user name or a password. The same
  **Copy Details** is on a failed episode's own context menu (Applications
  key) in the main window. Cast says "Details copied".
  Anything Cast tried to do on its own and could not, such as reading a
  podcast's chapters, processing a download's audio or looking at a watched
  folder, is written here too, even when it was not worth interrupting you
  for.

A few things take a while, and Cast keeps you posted without chattering. When
you press Ctrl+F5 to check every podcast, it says how far it has got every quarter
of the way, then one sentence at the end: "Checked 40 feeds: 6 new episodes
from 4 podcasts." Download All Episodes does the same for a batch. Those
closing sentences go into Activity, along with your exports and each podcast
you follow, so F9 can say the last one again and Open Folder can find a file
you just saved.

Cast never leaves you wondering whether a button worked. Every button and
every key ends in a sentence: what happened, or why nothing could. When
something is busy, Cast says so as it starts, such as "Searching..." or
"Fetching The Daily...", and says how it turned out when it finishes.

If Cast could not save your library when it last closed, perhaps because the
disk was full, it tells you once the next time it opens. Retry on that row in
Recent Problems tries the save again.

Nothing in Activity or Recent Problems leaves your computer. F9 and Shift+F9
work the same way in QUILL, QUILL Lite and Quill Radio.

If you would rather be walked through it, Help > Tutorials has a lesson called
**When something breaks**. It practises F9, Activity, Recent Problems, undo
and F1 with you, before you ever need them.

### Learning with the tutorials

Reading about Cast is one thing. The tutorials teach it by having you use it,
one step at a time, with Cast right there beside you.

1. Press **Ctrl+Alt+F1** (Help > Tutorials). The **QUILL Cast Tutorials**
   window opens.
2. The contents list the tutorials in five tracks: Your first hour, Keeping
   up, Listening well, One podcast at a time, and Making it yours. Each row
   says how long it takes and whether you have finished it.
3. Press Enter on one to start.
4. Read the step, go to the main window and do it, then come back. The
   Tutorials window stays open beside Cast the whole time.
5. Press **Next** (Alt+N) for the next step, or **Back** (Alt+B) to go back.

There are 25 tutorials, nearly three hours in all. A few things make
them pleasant to use:

- **Try it** (Alt+T) does the step for you, such as opening a window, so the
  lesson can then talk you through what you are looking at.
- **Follow me** (Alt+M) watches what you do and reads you the next step when
  you get there, however you did it. Nothing is graded, and Next is always
  there if you want to move on.
- **Say it again** (Alt+G) repeats the step.
- Each step names the key you have for the command, even if you changed it.
- Close a lesson halfway and it opens at the same step next time.
- Type **here** in the contents filter to find the lessons about the window
  you came from.
- If you would rather read, **Read it all** shows a whole tutorial as one
  page.

**Forget my progress** clears what you have finished, if you want to start
the tutorials afresh.

### Keeping Cast up to date

Cast checks for a new version once a day when it opens, and says nothing
unless it finds one. To check now:

1. Press **Ctrl+Alt+U** (Help > Check for Updates).
2. If there is a newer version, Cast downloads it and reads out the progress.
3. Choose **Install and restart now** to update straight away and have Cast
   open again afterwards, or **Install when I close** (Alt+C) to keep
   listening and update the next time you close Cast.

**Help > About QUILL Cast** shows the version you have.

When you choose **Install and restart now**, QUILL Cast closes and a small window
opens in its place, titled "Updating QUILL Cast". It says what the update is doing,
for example "Waiting for QUILL Cast to close", "Installing the shared runtime: 40
percent" or "Finishing", with a progress bar beside it, and you hear each new
step, at most every thirty seconds. The installer runs quietly, with no pages
to answer.

- **Cancel** stops the update before anything is changed, and Cast opens
  again as it was. It is there only while stopping is safe. Once the update is
  replacing files it is turned off, and you hear why: stopping part-way could
  leave Cast broken.
- **Close**, or Escape, closes only that window. The update keeps going.

When it is done, Cast opens again by itself and says, for example,
"Updated to 2.1.0." If the new version cannot be installed or does not start,
Cast goes back to the version you had and tells you what happened; nothing
of yours is changed. An update that brings a new QuillVille Runtime makes
Windows close the small window part-way. The update carries on, and Cast
still opens again when it is done.

If you would rather answer the installer's own pages, turn on **Show Each
Installer's Full Setup Window** in QuillVille's Options menu. A portable copy
updates without this window: Cast closes, its folder is swapped for the new
one, and it opens again.

The daily check never interrupts an episode. When it finds a new version,
the offer waits until nothing is playing, the first minute after Cast opens
has passed, you have stopped typing and Cast is the window you are using.
While it waits, the status bar and Update History say once what is
waiting; nothing is spoken. Check for Updates opens it at once.

If you are already up to date, Cast tells you so. To turn the daily check
off, open Preferences (Ctrl+,), choose **When Cast opens**, and clear
**Check for updates on launch**.

The user guide, the release notes and the version you have are on the Help
menu too: **User Guide** (Ctrl+Alt+D), **Release Notes** (Ctrl+Alt+R) and
**About QUILL Cast** (Ctrl+Alt+O).

**Help > News and Changes > What's New** (Ctrl+Shift+F1) opens what is new in the version you
have, in your browser. If your copy has no page for its version, it asks whether to open the full
changelog instead: Yes, the default, opens it, and No closes the question.

**Help > News and Changes > Changelog** (Alt+Shift+F12) opens QUILL Cast's changelog: every
change in every version, newest first, grouped by subject so you can move
through it by heading. The release notes welcome you to a version; the
changelog is the full list of what changed.

### Release channels: Stable, Beta and Dev

Cast comes in three flavours, and you choose which one your copy follows.
They are called release channels.

- **Stable** is the version we recommend, and what most people use. Every
  copy starts here.
- **Beta** gets new features a few weeks early. It is mostly finished, but
  some things may not work right yet.
- **Dev** is the work in progress, and it changes often. Things will break.
  Choose it only if support asked you to.

1. Open the **Help** menu, then choose **Release Channel...** (press **Alt+H**,
   then **L**). You can also open it from Preferences (Ctrl+,): under **When
   Cast opens**, choose **Change release channel**.
2. Arrow through Stable, Beta and Dev. The box below tells you what each one
   means and what choosing it would do. Nothing changes yet.
3. Press **Switch** to move, or **Close** (Escape) to leave things as they
   are.
4. For Beta or Dev, a short warning comes first: what could go wrong, how your
   podcasts are protected, and how to come back. Read it, check the **I
   understand** box, and choose **Move to Beta** (or **Move to Dev**). **Stay
   on Stable**, or Escape, changes nothing.

Before it moves, Cast saves a copy of your subscriptions, playlists, listening
places and settings. If it cannot, it stays where it is and tells you why.
Downloaded episodes are not copied, and updates do not change them. Then it
checks for updates on the new channel straight away and offers you the newest
version there, if there is one. Nothing is installed unless you say so.

**When other QuillVille apps are installed too.** Each app has its own
channel, and moving Cast leaves the others where they are. To move several
at once, check them under "Also move my other QuillVille apps on this
computer" and choose **Switch**. An installed app on Beta or Dev uses about
335 MB of extra disk space, which is freed when your last app comes back to
Stable. A portable copy needs no extra space.

**Updates on Beta and Dev.** On Beta and Dev, Cast downloads a new version
quietly when its daily check finds one, so it is ready when you are. It never
installs anything without asking: when the download is done, it says so and
shows you what's new, and you choose when to install. It waits instead of
downloading on a metered connection, during Quiet Hours, and while Quill Radio is recording.
Update History tells you why it waited. On Stable nothing changes: Cast tells
you about a new version and downloads it only when you ask.

**If an update doesn't start.** If the new version fails to open, Cast puts
the earlier version back. When Cast opens again, read **Update History**, and
check **Help > About QUILL Cast**, your podcasts and your listening positions.

If Cast does not open again, or your podcasts are missing, do not try another
update. Keep your backup, and for a portable copy keep any folders ending in
`.previous`, `.failed` or `.new`; one of them may hold your library. Then
contact support and say which edition you use, the version you were updating
from and what happened. You do not need to send your private feeds or your
library.

**Coming back to Stable.** Open Release Channel again and choose **Stable**.

- If the version you have is already a Stable one, you are back straight away
  and nothing is installed.
- If you have a newer Beta or Dev version, Cast checks whether Stable can
  read everything you have saved. If it can, choose **Go back to** (the Stable
  version) **now**. Cast downloads Stable and offers to install it, and your
  subscriptions and settings come with you.
- If Stable can't read something yet, Cast says so and gives you two safe
  choices. **Wait for Stable** keeps the version you have, stops Beta and Dev updates,
  and moves you to Stable by itself when Stable catches up. **Use the copy
  from** (the day you joined) puts back the copy of your subscriptions and settings saved
  when you joined, then installs Stable. Anything you added since then won't be
  in it, but a copy of how things are right now is saved first, so nothing is
  thrown away.
- If there is no saved copy, waiting is the only choice, and the window says
  so.

The **Update History** button in the same window shows what the updater has
done for Cast. Switching sends nothing about you: the only thing Cast ever
sends when it checks for updates is a request for the list of versions.

### When a media tool is missing

Cast uses a tool called FFmpeg to trim silence, even out volume, find
chapters in episodes that have none, and for Sound Enhancements and Smart
Speed. It comes with Cast, so you will probably never think about it. If it
ever goes missing, Cast tells you once when it opens.

**Help > Advanced Help > Media Tools** (**Ctrl+Alt+Shift+F1**), an Advanced row, checks for it
whenever you ask, and **Help > Advanced Help > Get FFmpeg** (**Ctrl+Alt+Shift+F**), another
Advanced row, puts it back. Choose Advanced in **View > Interface Profiles**
(Ctrl+Alt+Shift+G) to see both and use their keys, or find either by name in
the Command Palette (Ctrl+Shift+P). Following, downloading and playing all
work without it.

### Getting help from support

Support is run by Community Access, and a person reads every message. If
something is wrong, or you have an idea, write to us.

1. Press **Ctrl+Alt+F2** (Help > Support > Get Help from Support).
2. Choose what kind of message it is, add a subject, and say what happened.
   Add your email address if you would like a reply.
3. If you can, say what you expected and how to make it happen again. Those
   two help more than anything.
4. Press **Send**.

Your own mail program opens with the message ready to go, with Cast's version
and your version of Windows at the bottom. Nothing goes until you send it
from there, so you can read it over first. If you have no mail program, Cast
puts the message on the clipboard so you can paste it into webmail.

The address is **support@community-access.org**, and you can always write to
it directly. Say that you were using QUILL Cast and what happened. If you
have something from Recent Problems or Activity, paste it in.

### Troubleshooting

Here are the snags people run into most, each with what to do about it.

> **QUILLBee's tip:** Most of these start the same way. Press F9 to hear what
> Cast said, then choose Help > Support > Recent Problems, which keeps the reason
> and the time for anything that failed, earlier sessions included. Between
> the two, you often know what went wrong before you read any further.

#### A podcast will not add

Check that the address is the feed itself, and not the podcast's web page.
Typing its name in Add Podcast usually finds it.

#### Cast asks for a username and password

The feed is private. Enter the ones your podcast provider gave you. For
Patreon-style feeds they are next to the feed address on the provider's site.
If the question keeps coming back, copy both again.

#### A private feed says "feed sign-in failed"

The publisher may have changed your sign-in, or you are on a different
computer. Open the podcast's menu, then More Actions > Feed, choose **Feed Credentials**, enter
the password again, and refresh with F5.

#### A download keeps failing

Press **Ctrl+Alt+Shift+V** (Tools > Downloads > Resume All Downloads). If it still
fails, check that **Reconnect and keep downloading automatically** is on in
Preferences, under Fetching. Recent Problems will have the reason.

#### Episodes vanished from the Play Queue

They waited longer than the podcast's queue limit. Go to Recently Expired
(**Ctrl+Shift+X**) and press Restore. To change the limit, use **Queue
Expiry...** on the podcast's menu, under More Actions > Episodes. Chapter 5, Keeping up without
keeping watch, explains queue expiry and Inbox limits.

#### The Inbox is missing episodes

A podcast's Inbox limits can move older episodes out of the Inbox. They are
still unplayed in the podcast's own episode list, and nothing is deleted.

#### A download disappeared

Check Preferences > **Data** for automatic cleanup rules. If the episode
still has a download address, try downloading it again. The publisher may
have removed the audio. For a local file, check the original folder or
your backup before removing the episode from Cast.

#### Cast did not pick up my episode when it opened

Resume Last Episode on Launch (Ctrl+Alt+Shift+L) only works when the episode
is still in your library. If you unfollowed the podcast or removed the
episode, press Enter on something new.

#### A letter key does something unexpected in a list

Letters in the main library and episode lists jump to matching rows. Winamp
playback letters are available only in Now Playing; if a main list does not
respond, check which control has focus and return to the list with Tab.

#### A command or a whole menu is missing

It may be an Advanced row, or a feature switched off in Customize Features
(Ctrl+Alt+C). The Command Palette (Ctrl+Shift+P) finds it either way and tells
you which. If the palette itself is missing, press Ctrl+Alt+C and choose
**Everything** in **Profile**, then press **OK**.

#### Text looks blurry, or a window is the wrong size

QUILL Cast scales itself for each monitor. Text stays sharp at 125, 150 or 200
percent, and when you move a window to a monitor with different scaling;
windows and list columns keep their proportions. If a window still looks
wrong, tell support which window it was and the scaling you use (in Windows
Settings, under System > Display > Scale).

### Where to go next

When you are stuck, start with these. F1 explains whatever you are on, the Command Palette finds a command you have forgotten, Ctrl+Z takes back
a mistake, and F9 says the last thing again. When none of that is enough, a
person at support will help.

If you would like to practise this before you need it, Help > Tutorials has a
lesson called **When something breaks**.

Chapter 9 is about QUILL Lineups, lists that fill themselves in an order you
chose. After it, the Keyboard reference lists every key Cast comes with.

## Chapter 9: QUILL Lineups

A Lineup is a list of things to listen to, in an order you chose, that keeps
itself up to date. Most of mine are episodes, but one Lineup can hold any mix
of podcasts you follow and their episodes, radio stations and saved places
from Quill Radio, YouTube videos, playlists and channels, and Quill Radio's
Local Media files and recordings.

Things come into a Lineup two ways. You can add them yourself, from any
episode or podcast in Cast. And you can give a Lineup **rules**: "every
unplayed episode from my News folder published since yesterday", or "the
newest unplayed episode of every podcast I follow". Each rule also says **when
its items go**: once you have heard them, after some days, when they stop
matching, or never. And whatever the rules say, **your hands win**. What you
add stays, what you keep stays, and what you remove never comes back.

A weekday might look like this: open Lineups, arrow to Commute, press Enter on
the first episode, and Cast plays its short unplayed episodes one after another
through the Play Queue, with yesterday's already gone because you heard them.

Your Lineups are shared with Quill Radio. Make one in Cast and it is there when
Radio opens, and you can edit it in either app, even with both open.

If you would rather be walked through it, Help > Tutorials has a lesson called
**Build a lineup that fills itself**, in the **Keeping up** track. It takes
about nine minutes.

### Open Lineups

Press **Ctrl+U** (**Go > Lineups...**). The Lineups window opens. It is a
window of its own, like Now Playing, so it is on the Window menu and in the
Ctrl+Tab order, it has its own menu bar, and **Ctrl+1** takes you back to the
main window.

You can also reach it from:

- **Go To** (Ctrl+G). Lineups waits in the pool, so nobody's numbering moves:
  add it to your list with Settings inside Go To.
- The **Command Palette** (Ctrl+Shift+P): **Podcasts: Lineups...** opens the
  window, and **Podcasts: Add to Lineup...** adds the episode or podcast you
  are on to a Lineup.

If the window is already open, Ctrl+U brings it to the front rather than
opening a second one. Close it with **Escape** or **Ctrl+W** (**Lineup >
Close**). Whatever is playing carries on.

Lineups is one of the switches in Customize Features (Ctrl+Alt+C), called
**QUILL Lineups**, under Playing. Switch it off and the Go menu row and
the Go To entry go away, and the Command Palette says the Lineups commands are
switched off. The Play Queue and your playlists keep doing everything they did,
and your Lineups are kept for when you switch it on again.

### Finding your way around the window

#### When you have no Lineups yet

The first time, the window says "You have no lineups yet", and your cursor is
on the **New Lineup...** button. Beside it is **Start from an Example...**,
which gives you a ready-made Lineup with rules.

#### The two lists

Once you have a Lineup, the window has two lists. Tab moves from the Lineups
list to the Show filter and then to the Items list.

- **Lineups** (Alt+L): your Lineups, in your own order. Each row says how many
  items it holds and how long they play, such as "Commute, 6 items, 44
  minutes". A Lineup whose rules brought in new things while you were looking
  at another one says how many, such as "2 new", until you choose it. The
  Lineup that opens when Cast starts says "start lineup".
- **Items** (Alt+T): what is in the Lineup you are on, in the order it plays.
  Moving through the Lineups list fills it straight away.

Each item reads as one sentence, always in the same order: the **name**, the
**kind** of thing, the **length**, where it **comes from**, and, only when
there is something to say, its **state**. For example, "Tuesday's Episode,
episode, 32 minutes, The Daily". The name comes first, so typing the first
letter of a name jumps to it. The states you may hear are:

| State | What it means |
| --- | --- |
| kept | You chose Keep This Item, so it stays whatever the rules say. |
| played | You have heard it to the end. |
| live | It never ends by itself, like a radio station. |
| missing | It no longer exists, for example an episode of a podcast you stopped following. |
| unavailable | Cast could not check it just now. It stays as it was, and is checked again later. |

Above the Items list, **Show** (Alt+O) narrows the list to one kind: All kinds,
Episodes and podcasts, Stations and places, YouTube, or Local media and
recordings. If you only ever add episodes, you will never need it.

The status bar sums up the Lineup you are on: how many items, how long they
play, and when the rules last ran. **Lineup Summary** (Ctrl+T, **Play > Lineup
Summary**) says the same thing and then reads you each rule.

#### The menus in the window

Every item on the menu bar shows its key:

- **Lineup** (Alt+U): New Lineup, New from an Example, Duplicate Lineup,
  Rename Lineup, Delete Lineup, Edit Rules, Start Here, Removed Items,
  Recently Left, Import Rules, Export Rules and Close.
- **Edit** (Alt+E): Undo, Cut, Paste Before, Paste After, Keep This Item,
  Remove from Lineup, Remove Missing Items, Select All, Why Is This Here and
  Refresh Now.
- **Arrange** (Alt+A): Move Up, Move Down, Move to Top, Move to Bottom and Move
  to Position, then the view commands: Pin or Unpin in View, Hide or Restore
  Item, Show or Hide Hidden Items, Item Display Name, Save View, Switch View
  and Reset View. The view commands change only how this window shows the
  Lineup, never what plays or in what order.
- **Play** (Alt+P): Play, Pause or Resume, Next Item, Previous Item, Play This
  Lineup, Play Next, Add to Up Next, Stop After This Item, Skip Live Items and
  Lineup Summary.
- **Window** (Alt+W): your open Cast windows, as everywhere in Cast.

Press **Shift+F10**, or the Applications key, on an item or a Lineup, and
everything you can do with it is right there.

> **QUILLBee's tip:** The Lineups window has the same menus and keys in Quill
> Radio, so learning it once is enough. That also means its keys are its own:
> in the main window Ctrl+Right skips forward in an episode, and in Lineups it
> is Next Item. The full list is in Keys in the Lineups window, near the end of
> this chapter.

### Make your first Lineup

#### Start from an example, step by step

The quickest way to see a Lineup working is to start from one of the examples.
Each one shows a different way of choosing how long things stay.

1. In the Lineups window, press **Ctrl+Alt+N** (**Lineup > New from an
   Example...**), or choose the **Start from an Example...** button.
2. Arrow through the examples. Each one says what it does.
3. Choose **New This Week** and press **Enter**.
4. You hear "Made New This Week. Its rules are running now." A moment later,
   its episodes arrive.

The examples are:

| Example | What it brings in, and how long it stays |
| --- | --- |
| Morning | The stations in your Quill Radio Favorites folder called Morning, always; then unplayed episodes from your News podcast folder published in the last day, newest first, each one gone once finished or after 2 days. |
| New This Week | Unplayed episodes from the last 7 days, newest first, at most 20, each gone once finished or after 7 days. |
| Latest From Each | The newest unplayed episode of each podcast you follow, gone as soon as it stops matching. |
| Commute | Unplayed episodes of 40 minutes or less, oldest first, up to 45 minutes in all, each gone once finished. |
| Saved YouTube | The YouTube videos you saved in Quill Radio, each kept for 14 days. |
| Live News | Stations with a news tag, and saved YouTube streams that are live, while they match. |
| Finish These | Episodes you started and have not finished, gone once finished. |

The four that are only episodes, New This Week, Latest From Each, Commute and
Finish These, work with nothing but Cast.

The example becomes yours, a copy you can change however you like. If an
example names a folder you do not have, such as News, its rule finds nothing
and its sentence says so: 'in folder "News", which does not exist'. Change the
folder in the rule to one of yours (see "Write a rule" below).

#### Make an empty Lineup, step by step

1. Press **Ctrl+N** (**Lineup > New Lineup...**), or choose the **New
   Lineup...** button. In the Lineups window Ctrl+N is New Lineup, not Add
   Podcast.
2. Type a name, such as Sunday, and press **Enter**.
3. You hear "Made Sunday. Add to Lineup in any list fills it; Edit Rules,
   Ctrl+Alt+R, gives it rules."

Two Lineups never share a name, whatever the capitals: a second Sunday is
called "Sunday (2)".

#### Rename, duplicate, delete and arrange Lineups

These work on the Lineup selected in the Lineups list:

- **Rename Lineup...** (F2).
- **Duplicate Lineup** (Ctrl+D) makes a copy with the same rules, settings and
  order.
- **Delete Lineup...** (Shift+Delete, or Delete in the Lineups list) asks first
  and names what goes: "Delete Sunday, its 2 rules and 14 items? The items
  themselves are not deleted." No episode, download or podcast is ever deleted
  by this. **Ctrl+Z** brings the Lineup back.
- **Alt+Shift+Up** and **Alt+Shift+Down**, in the Lineups list, move the
  Lineup you are on, and **Alt+Shift+Home** and **Alt+Shift+End** move it to
  the top or the bottom.

### Add episodes and podcasts by hand

Anything you add yourself stays in the Lineup until you remove it, whatever
the rules say.

#### Add to Lineup, step by step

1. Go to an episode or a podcast anywhere in Cast: the Podcasts place, the
   Inbox, New Episodes, the Play Queue or any other list of episodes.
2. Press **Shift+F10**, or the Applications key, and open **More Actions**. On
   an episode open **Add To**; on a podcast open **Folders and Lineups**. Choose
   **Add to Lineup...**.
3. A short list of your Lineups opens, with **New Lineup...** at the end.
   Choose a Lineup and press **Enter**, or choose New Lineup... and type a
   name.
4. You hear "Added to Sunday. Ctrl+Z undoes this."

The Command Palette's **Podcasts: Add to Lineup...** does the same for the
episode you are on, or the podcast if you are on a podcast. Add to Lineup is
also one of the Quick Actions for episodes and for podcasts, so you can give it
a Ctrl+number in Quick Actions (Ctrl+Alt+Q); see "Quick Actions: what Enter
does" in Chapter 6.

If the Lineups window is open, the new item appears in it straight away.
Adding something the Lineup already holds makes it stay until you remove it,
and adding something you removed earlier takes it off Removed Items.

A **podcast** in a Lineup stands for its next episode: playing it plays the
podcast's next unplayed episode, so a Lineup of five podcasts you follow is
always five things worth hearing.

### Arrange the items

Moving an item changes the order, never how long it stays. And the rules never
move anything: when they run, items they bring in arrive, items they let go
leave, and everything else stays exactly where you put it.

- **Alt+Shift+Up** and **Alt+Shift+Down** move the selected items one place.
  Cast says where they landed, such as "Moved to 3 of 14". At the edge you hear
  "Already at the top".
- **Alt+Shift+Home** and **Alt+Shift+End** move them to the top or the bottom.
- **Move to Position...** (Ctrl+J) asks for a number.
- For a long move, press **Ctrl+X** (**Edit > Cut**), go to where they belong,
  and press **Ctrl+V** (**Paste Before**) or **Ctrl+Alt+V** (**Paste After**).
- **Ctrl+A** selects every item, **Shift** with the arrows selects a run, and
  **Ctrl+Space** selects or deselects one item at a time, as in any Windows
  list.

### Write a rule

A rule says what to look for, where to look, which ones, in what order, how
many, and how long they stay. A Lineup can have as many rules as you like:
anything any rule finds is in the Lineup.

#### The Rules window, step by step

1. In the Lineups list, arrow to a Lineup and press **Alt+Enter**, or press
   **Ctrl+Alt+R** (**Lineup > Edit Rules...**) from anywhere in the window.
2. The Rules window opens on the list **Rules for** and the Lineup's name. Each
   rule is one sentence, including how long its items stay and how many it
   finds now, for example: 'Podcast episodes in folder "News", where Played is
   no and Age is at most 1 day, newest first. They go once finished, or after
   2 days. Finds 3 now.'
3. Use the buttons beside the list: **Add Rule...**, **Edit Rule...**,
   **Remove Rule**, **Move Up** and **Move Down**. Moving a rule changes where
   its new items go, not what it finds.
4. Below the list, in **This lineup**, are three settings for the whole
   Lineup:
   - **New items go**: with the other items from the same rule (the usual
     choice, so each rule's items stay together), at the top, or at the
     bottom.
   - **Play-through budget in minutes**: playing the Lineup through stops
     adding rule items once this many minutes are used. 0 means no budget.
   - **Skip live items when playing through**, the same as **Play > Skip Live
     Items** (Ctrl+Alt+K).
5. Press **Enter** for OK, or **Escape** to change nothing.

Nothing changes until you choose OK. Two questions may come first, so that a
rule change never takes something away silently:

- If the change would let items go, you hear how many: "This change lets 4
  items go. They will be in Recently Left. Make the change?"
- If you removed a rule that had brought items in, you are asked what to do
  with them: keep them as items you keep, or let them go to Recently Left.

#### Edit Rule, step by step

Edit Rule is laid out in the order the rule's sentence reads, in labelled
groups.

1. **What it looks for.** **Look for** (Alt+L) chooses one kind: Radio
   stations, Saved places, Podcasts I follow, Podcast episodes, YouTube
   videos, YouTube playlists, YouTube channels, Local media, or Recordings.
   The change takes effect when you leave the box. If the rule already has
   tests or places to look in, Cast asks first, because those belong to the
   old kind.
2. **Where to look.** **Narrow by** (Alt+N) chooses what to look in, such as
   Folder, Podcast or Label. It starts on "Choose what to narrow by", which
   means everywhere. Then **Values** (Alt+V) lists every one you have: press
   **Space** on each one to look in, and any selected one counts. **Filter
   values** (Alt+F) shortens a long list as you type.
3. **Tests.** The **Tests** list (Alt+E) holds what an item must be. **Add
   Test...** (Alt+A) asks for a field, a test and a value, such as "Length",
   "is at most", "40". **Match** (Alt+M) chooses whether an item must pass
   **All of the tests** or **Any of the tests**. With no tests, everything in
   the places you chose is found.
4. **Order and amount.** **Order** (Alt+O): as the source orders them, newest
   first, oldest first, shortest first, longest first, by name, or most
   listened first. Then three limits, each 0 for none: **Count limit**, **Per
   group limit** (at most this many from each podcast) and **Up to minutes in
   all**.
5. **When they go.** **Keep** (Alt+K), and the boxes it needs; see "Choose how
   long things stay" below. **Rule switched on** (Alt+S) turns the rule off
   without deleting it: off, it finds nothing new and lets nothing go.
6. **Try it.** Press **Try It** (Alt+T). Your cursor moves to the matches
   list, whose label carries the count, such as "Matches, 7 items". Nothing is
   saved by trying.
7. Press **Enter** for OK.

#### What a test can ask

A text test can be: contains, does not contain, starts with, ends with, is, is
not, fits the wildcard, matches the regular expression, or does not match the
regular expression. **Capitals must match** makes it exact. A number test can
be: is at least, is at most, is, or is not, and the box says the unit, such as
"In minutes." A yes-or-no test is yes or no.

**A number test never matches something that does not say.** A podcast that
publishes no length is never "at most 10 minutes", so a short-episodes rule
never fills up with episodes of unknown length. This is the same rule Episode
Filters and smart playlists follow.

What episodes and podcasts can be tested on:

| Kind | Fields |
| --- | --- |
| Podcast episodes | Title, Podcast, Folder, Label, Age (days), Length (minutes), Played, Started but not finished, Percent heard, Downloaded, Season, Episode number, Episode type, Days since last played |
| Podcasts I follow | Title, Folder, Label, Favorite, Paused, Language, Category, Unplayed episodes, Newest episode age (days) |

Rules over Quill Radio's kinds, such as stations and Local Media, have fields of
their own. Quill Radio's user guide lists them.

### Choose how long things stay

Tests decide what comes **in**. The rule's **Keep** choice decides when it
**goes**. The same episode can come in because it is new and leave because you
have heard it, and the rule's sentence always says both.

| Keep | An item goes when | Good for |
| --- | --- | --- |
| While it matches | It stops passing the rule's tests. | Lists that mirror a fact exactly, such as the newest episode of each podcast. |
| Until finished | You have heard it to the end, or past the percentage you set (95 percent unless you change it). | Episodes you mean to hear. |
| For a number of days | It has been in the Lineup that many days, 1 to 365, whether it still matches or not. | Lists that should roll forward by themselves. |
| Until finished, or a number of days | Whichever comes first. | The usual podcast case: hear it this week or let it go. |
| Always | Never, unless you remove it. | The episodes you come back to. |

A few things worth knowing:

- **What counts as finished.** An episode you mark as played always counts.
  Otherwise it counts once you have heard past **Percent heard that counts as
  finished** (Alt+P).
- **A podcast is never finished**, and neither is a station or a channel.
  Rules over those offer only While it matches, For a number of days, and
  Always.
- **Max kept** (Alt+X) caps a rule: it keeps at most that many, and the oldest
  arrivals go first. A busy podcast cannot fill the Lineup.
- **Days are real days.** "For 3 days" means 72 hours from when the rule
  brought the item in, however often the rules run.
- **The usual choice follows the kind.** A new rule over episodes starts on
  Until finished, or 7 days. A rule over podcasts starts on While it matches.
- **Two rules can find the same item.** It appears once, and stays while any
  of its rules still wants it.

### Your hands outrank the rules

- **Keep This Item** (Ctrl+K, **Edit > Keep This Item**) holds an item
  whatever its rule says. You hear "Kept. It stays whatever the rules say."
  The row says "kept", and the menu item is checked. Press it again to give it
  back to its rule: "No longer kept: its rules decide again."
- **An item you added by hand** stays until you remove it.
- **Remove from Lineup** (Delete) takes an item out now, and **no rule ever
  brings it back**, however well it matches later. You hear "Removed. Removed
  Items can bring it back." With several selected, you hear how many. Nothing
  is deleted from your library: the episode is still in its podcast, and its
  download is still on disk.
- **Remove Missing Items** (Ctrl+Shift+Delete) removes every item that no
  longer exists.
- **Undo** (Ctrl+Z, **Edit > Undo**) takes back the last change: a move, a
  remove, Keep, a rename, a deleted Lineup, a rule change or an add. Press it
  again for the one before. It is the same Undo as the main window's, so
  **Undo History** (Ctrl+Shift+Z in the main window) lists these too.

> **QUILLBee's tip:** Delete never asks, because it never loses anything.
> Removed Items keeps the list, and Ctrl+Z puts the item back in the very same
> place.

### Why Is This Here

Press **Alt+Enter** on an item (**Edit > Why Is This Here...**). A short window
says why the item is in the Lineup and how long it will stay. Read it with the
arrow keys, and press **Escape** to close it. You might hear:

- 'In Commute because rule 1 found it: Podcast episodes, where Played is no and
  Length is at most 40 minutes, oldest first. They go once finished.' and, for
  an episode you have started, how much of it you have heard.
- "In Commute because you kept it. It stays whatever the rules say, until you
  remove it."
- "In Commute because you added it. It stays until you remove it."
- When two rules found it, it names both and says which one keeps it longest.

Alt+Enter means "tell me about this" everywhere in Windows, which is why it is
the reason on an item and the rules on a Lineup.

### Removed Items and Recently Left

Nothing leaves a Lineup without trace. Two lists, both on the Lineup menu,
remember what went:

- **Removed Items...** (Ctrl+Alt+Z): what you removed yourself.
- **Recently Left...** (Ctrl+Alt+L): what the rules let go, newest first, each
  with its reason and when, such as "finished", "2 days passed" or "it no
  longer matches rule 1". It remembers the last 100.

In either one, select one or more items and choose **Bring Back** (Alt+B).
They come back at the end of the Lineup as items you keep, so the rules do not
let them straight go again, and you hear how many came back. **Clear the
List** (Alt+L) empties the list after asking first. Clearing Removed Items
means a rule could bring those items in again.

### When the rules run

The rules run:

- when you open the Lineups window;
- when something they read changes, in Cast or in Quill Radio, such as a new
  episode arriving, an episode being played, or a favorite being added in
  Radio;
- every ten minutes while the window is open, so days pass on time;
- whenever you press **F5** (**Edit > Refresh Now**).

**The rules run while the Lineups window is open, and each time it opens.**
They do not run in the background with the window closed. Opening the window
always brings every Lineup up to date first.

What you hear:

- With the window in front, a change is said once, without moving your
  cursor: "2 added, 1 left." If the item you were on is the one that left, you
  hear that first, such as "Your item left: finished.", and your cursor moves
  to the item that took its place.
- When nothing changed, the rules say nothing, unless you pressed F5, which
  always answers: "No changes."
- Changes to Lineups you are not looking at show on their rows as "2 new".

Some promises the rules keep, whatever happens:

- **Nothing leaves because something could not be checked.** If your library
  cannot be read for a moment, the items it would have checked stay exactly as
  they were and say "unavailable".
- **Nothing leaves without trace.** Everything the rules let go is in Recently
  Left, with the reason.
- **Your order is never changed by the rules.**
- **A big loss is never silent.** If one refresh would take away more than half
  of a Lineup, and more than 10 items, for example after a long time away, it
  says so plainly and tells you Recently Left can bring them back.

### Play a Lineup in Cast

Cast plays podcasts, and it plays a Lineup through its own **Play Queue**, the
same queue Chapter 5 describes. That way a Lineup carries on by itself, even
with the Lineups window closed, and Next in Queue works as it always does.

#### Play from an episode, step by step

1. In the Items list, arrow to an episode and press **Enter**, or
   **Ctrl+Enter** (**Play > Play**).
2. Cast puts that episode, and the Lineup's episodes after it, at the front of
   the Play Queue, in the Lineup's order, and plays it. Episodes you have
   already heard, and ones no longer in your library, are left out. The rest
   of your queue waits behind them, in its own order.
3. When the episode ends, the queue carries on with the next one from the
   Lineup.

To play from the top, press **Enter** on the Lineup in the Lineups list, or
**Ctrl+Alt+P** (**Play > Play This Lineup**) from anywhere in the window.

While it plays:

- **Ctrl+Right** and **Ctrl+Left** (**Next Item**, **Previous Item**) move
  through the Play Queue, the same as Next in Queue and Previous in Queue in
  the main window.
- **Pause or Resume** (**Play > Pause or Resume**) holds and continues what is
  playing. Its key, **Ctrl+Space**, works everywhere in the window except the
  Items list, where Ctrl+Space selects or deselects the item under the cursor.
- **Play Next** (Ctrl+Shift+Enter) puts the selected episodes right after the
  one playing, and **Add to Up Next** (Ctrl+Alt+Enter) puts them at the end of
  the Play Queue. These two work on episodes.
- **Stop After This Item** (Ctrl+Alt+S) answers that in Cast the sleep timer
  does this: choose End of Episode in the Sleep Timer (Ctrl+Alt+T), or press
  **Ctrl+Alt+Shift+T** in the main window.
- A **podcast** in a Lineup plays its next unplayed episode.

#### What Cast sends to Quill Radio

Stations, saved places, YouTube items, Local Media files and recordings are
Quill Radio's to play. When you press Enter on one in Cast, Cast sends it, and
the Lineup's items after it, to Quill Radio, opening Radio if it is not
running, and says "Sent to Quill Radio to play." Radio then plays them through.
If Quill Radio is not installed with this copy, Cast says so and sends
nothing.

When you play from an episode and the Lineup also holds things only Radio can
play, Cast plays the episodes through the Play Queue and tells you how many
other items there are: "The lineup's episodes are at the front of the queue.
Its other 3 items play in Quill Radio: Enter on one of them sends it there."

### Save Lineup and Apply Lineup on the Play Queue

The Play Queue place has **Save Lineup...** and **Apply Lineup...** on its
Applications key. They make and use QUILL Lineups, so there is only one kind
of lineup in Cast and Quill Radio.

#### Save the queue's order, step by step

1. Arrange the Play Queue the way you like it.
2. Press the Applications key on the Play Queue place and choose **Save
   Lineup...**.
3. Type a name, such as Tuesday, and press **Enter**.
4. You hear "Saved lineup Tuesday: 5 episodes, in this order."

The new Lineup holds the queue's episodes as items you added by hand, so they
stay until you remove them. Saving under a name you already used replaces that
Lineup's items, and you hear "Replaced lineup Tuesday" instead. If that Lineup
has rules, they are kept.

#### Apply a Lineup to the queue, step by step

1. Press the Applications key on the Play Queue place and choose **Apply
   Lineup...**.
2. Choose a Lineup. Only Lineups with episodes in them are offered.
3. The Lineup's episodes that are still unplayed move to the front of the
   queue in its order, and the rest of your queue waits behind them. Nothing
   is thrown away.
4. Cast tells you how many it applied and how many it skipped because you had
   already heard them or they are no longer in your library.

Any Lineup with episodes can be applied, not only the ones you saved from the
queue, so a Lineup built by rules can fill the front of your queue too.

#### Lineups you saved before

In earlier versions of Cast, Save Lineup kept lineups as playlists. The
first time Cast 2.0 starts, it copies each one into Lineups, once,
under the same name. The playlists stay in Playlists exactly as they were, so
you can delete them there when you no longer want them.

### Start Here: open Cast in a Lineup

You can choose one Lineup to open every time Cast starts.

1. In the Lineups list, arrow to the Lineup, such as Commute.
2. Press **Ctrl+Alt+H** (**Lineup > Start Here**).
3. You hear "Commute opens when Quill Cast starts." The menu item is checked,
   and the Lineup's row says "start lineup".

Next time Cast starts, the Lineups window opens in front of the main window,
on that Lineup, and its rules run as it opens. The main window is still there
behind it. Close the Lineups window, or press Ctrl+1, and you are back in it.

- To stop, choose **Start Here** again on the same Lineup. You hear "Quill
  Cast opens as usual." Choosing it on another Lineup moves it there, because
  Cast can start in only one place.
- The very first time Cast runs, its welcome comes first. Start Here applies
  from the next time.
- If the Lineup was deleted, Cast says once "Your start lineup no longer
  exists. Quill Cast opened as usual." and forgets the choice.

Quill Radio has its own Start Here, so each app can start in a different
Lineup, or neither.

### Sharing Lineups with Quill Radio

Cast and Quill Radio keep their Lineups in one file, `lineups.json` in the
shared data folder. The same Lineups, rules and order appear in both apps, and
the Lineups window has the same menus and keys in each, Ctrl+U included.

- **Both apps can be open at once.** An edit in one appears in the other within
  a couple of seconds, and neither app ever undoes the other's change. If you
  move an item the other app removed a moment ago, nothing is guessed: you are
  told so.
- **Each app plays what it can, and hands over the rest.** Cast plays episodes
  and podcasts and sends everything else to Radio. Radio plays every kind.
- **Backups.** A Cast backup (see "Backing up your podcasts" in Chapter 7)
  includes your Lineups.

#### Share a Lineup's rules

**Export Rules...** (Ctrl+Shift+X) saves a Lineup's rules and settings, not its
items, to a small file you can send to a friend or take to another computer.
**Import Rules...** (Ctrl+I) makes a new Lineup from such a file, whose rules
then find the same kinds of thing in your own podcasts.

### What Lineups do not do

- **Rules never use the internet.** They read what is already on your
  computer, so they are instant and work offline. An episode rule sees the
  episodes Cast already knows about; it does not check feeds itself.
- **YouTube rules see what you saved and follow.** They see the videos and
  playlists you saved in Quill Radio and the channels you follow. The newest
  uploads in a channel are fetched from YouTube as you browse and are not kept
  on your computer, so a rule cannot see every new upload.
- **The rules run while the Lineups window is open**, and each time it opens,
  not in the background.
- **Cast does not play stations, YouTube or Local Media itself.** It sends them
  to Quill Radio, so those items need Quill Radio installed.

### Keys in the Lineups window

These keys belong to the Lineups window, in Cast and in Quill Radio alike.

| Key | What it does |
| --- | --- |
| Enter | On an item, play from here and carry on; on a Lineup, play the Lineup |
| Ctrl+Enter | Play the selected item, then carry on |
| Ctrl+Space | Pause or resume, except in the Items list, where it selects or deselects one item |
| Ctrl+Right, Ctrl+Left | Next item, previous item |
| Ctrl+Alt+P | Play This Lineup, from the top |
| Ctrl+Shift+Enter, Ctrl+Alt+Enter | Play Next, Add to Up Next |
| Ctrl+Alt+S | Stop After This Item |
| Ctrl+Alt+K | Skip Live Items, on or off |
| Ctrl+T | Lineup Summary |
| Ctrl+N | New Lineup |
| Ctrl+Alt+N | New from an Example |
| Ctrl+D | Duplicate Lineup |
| F2 | Rename Lineup |
| Shift+Delete | Delete Lineup (asks first); Delete does the same in the Lineups list |
| Ctrl+Alt+R | Edit Rules; Alt+Enter does the same in the Lineups list |
| Ctrl+Alt+H | Start Here, on or off |
| Ctrl+Alt+Z | Removed Items |
| Ctrl+Alt+L | Recently Left |
| Ctrl+I, Ctrl+Shift+X | Import Rules, Export Rules |
| Ctrl+K | Keep This Item, on or off |
| Delete | Remove from Lineup |
| Ctrl+Shift+Delete | Remove Missing Items |
| Alt+Enter | Why Is This Here, on an item |
| F5 | Refresh Now |
| Alt+Shift+Up, Alt+Shift+Down | Move up or down one place |
| Alt+Shift+Home, Alt+Shift+End | Move to the top or the bottom |
| Ctrl+J | Move to Position |
| Ctrl+X | Cut |
| Ctrl+V, Ctrl+Alt+V | Paste Before, Paste After |
| Ctrl+A | Select All |
| Ctrl+Z | Undo |
| Ctrl+Alt+Home | Pin or Unpin in View |
| Ctrl+H, Ctrl+Shift+H | Hide or Restore Item, Show or Hide Hidden Items |
| Ctrl+Shift+F2 | Item Display Name |
| Ctrl+Alt+Shift+S, Ctrl+Alt+Shift+V | Save View, Switch View |
| Ctrl+Alt+Shift+N | Reset View |
| Escape, Ctrl+W | Close the window; playing carries on |
| Ctrl+1 | Back to the main window |

From the main window, **Ctrl+U** opens Lineups.

### Where to go next

The Keyboard reference that follows lists every key Cast comes with, for the
days you want them all in one place. Happy listening.

## Licences and notices

QUILL Cast is free and released under the MIT License. It also includes software,
data and sounds from other projects, each under its own licence.

To read them, open the Help menu, choose About QUILL Cast, and then choose the
Licences and Notices button. The list opens as a plain text file, with one
heading for each component: what it is, its licence, who holds the copyright
and what the licence asks of us. The full licence texts are at the end.

The same file, THIRD-PARTY-NOTICES.txt, and QUILL Cast's own licence, LICENSE.txt,
are also in the folder where QUILL Cast is installed or unpacked, so you can open
them without starting the app.

If QuillVille is not on this computer, About tells you about it in one line,
with a Get QuillVille button. The button opens the QuillVille download page in
your browser. QuillVille is free, and you do not need it: QUILL Cast works the
same without it. Once QuillVille is installed, the line and the button go away.

## Keyboard reference

These are the keys Cast comes with. If you change one, the Keyboard
Shortcuts Sheet (Ctrl+Alt+Shift+K) shows the key you have now. Rows marked
Advanced appear in the Advanced profile, and rows marked Standard in Standard
and Advanced, or in a profile of your own that shows them. Some keys belong to their menu row and are unavailable
when that row is hidden. In the Simple profile, reach those actions by name from
the Command Palette (Ctrl+Shift+P) or Go To (Ctrl+G), or choose Advanced in
Interface Profiles with Ctrl+Alt+Shift+G. For example, in the Simple profile
Ctrl+Alt+Shift+B does nothing; type "back up" in the Command Palette instead and press Enter.

### The main window and menus

| Action | Key |
| --- | --- |
| Podcasts menu | Alt+P |
| Edit menu | Alt+I |
| View menu | Alt+V |
| Go menu | Alt+G |
| Folder menu (Standard) | Alt+F |
| Episode menu | Alt+E |
| Playback menu | Alt+B |
| Transcript menu | Alt+T |
| Tools menu | Alt+O |
| AI menu (Advanced) | Alt+A |
| Window menu | Alt+W |
| Help menu | Alt+H |
| Find | Ctrl+F |
| Places list | Alt+L |
| Show notes | Alt+N |
| Play, Pause or Resume button | Alt+Y or Alt+S |
| Stop | Ctrl+. |
| Add to Favorites button (Standard) | Alt+D |
| Remove from Favorites button (Standard) | Alt+M |
| Unfollow button | Alt+U |
| Add Podcast | Ctrl+N |
| Into and out of the status bar | F6 |
| Show Status Bar | Ctrl+Shift+B |
| Help for the window and control you are on | F1 |
| Command Palette | Ctrl+Shift+P |
| Go To | Ctrl+G |
| Back to the place Cast opens on | Ctrl+Home |
| Send to the tray | Ctrl+W |
| Show or hide Cast from any program | Ctrl+Alt+Shift+F12 |
| Exit | Ctrl+Q |

### Places

| Action | Key |
| --- | --- |
| Inbox | Ctrl+Shift+I |
| New Episodes | Ctrl+Shift+F |
| Continue Listening | Ctrl+Shift+L |
| Favorites | Alt+Shift+V |
| Playlists | Alt+Shift+Y |
| Personal Audio | Ctrl+Shift+U |
| Play Queue | Ctrl+Shift+Q |
| Recently Expired | Ctrl+Shift+X |
| Downloads | Ctrl+D |
| Notifications | Ctrl+Shift+N |
| Podcasts | Ctrl+Shift+S |
| Arrange your places (Go > Places) | Ctrl+Shift+G |
| Hide caught-up podcasts | Ctrl+Shift+H |
| Inbox folder | Ctrl+Shift+O |

### In the Places list

| Action | Key |
| --- | --- |
| Show a place beside the list (focus stays) | Enter or Right Arrow |
| Move into the place, and back to Places | Tab, Shift+Tab |
| Back from an opened podcast or playlist | Backspace |
| Go to place 1 to 9 | Alt+1 to Alt+9 |
| Move a place up or down | Alt+Up, Alt+Down or Alt+Shift+Up, Alt+Shift+Down |
| Move to top, bottom or position | Alt+Home, Alt+End or Alt+Shift+Home |
| Pick up, drop after, drop before, cancel | Ctrl+X, Ctrl+V, Ctrl+Shift+V, Escape |
| Pin to Top or Unpin | Alt+Shift+End |
| Undo Arrange in the focused list | Ctrl+Z |
| Hide a place | Delete |
| Rename a place | F2 |
| Put a shortcut to a folder, podcast, playlist or collection in Places | Alt+Shift+L |
| What the whole place can do | Applications key |

### In the Podcasts place

| Action | Key |
| --- | --- |
| Play the podcast's next unplayed episode | Enter |
| Open a podcast to show its episodes | Right Arrow |
| Unfollow a podcast (Cast asks first) | Delete |
| Remove a folder, moving its podcasts out | Delete |
| Rename a folder | F2 |
| Move a podcast or folder in your own order | Alt+Up, Alt+Down |
| Move to top, bottom or position | Alt+Home, Alt+End or Alt+Shift+Home |
| Pick up, drop after, drop before, cancel | Ctrl+X, Ctrl+V, Ctrl+Shift+V, Escape |
| Pin to Top or Unpin | Alt+Shift+End |
| Undo Arrange in the focused list | Ctrl+Z |
| Add to or remove from Favorites | Alt+Shift+G |
| Add to a collection | Alt+Shift+U |
| Bring back an unfollowed podcast | Ctrl+Z |

In Favorites, Enter opens a podcast's episodes and Backspace goes back. In
Playlists, Enter opens a playlist.

### In an episode list

| Action | Key |
| --- | --- |
| Play (Quick Action 1) | Enter |
| Add to the Play Queue, in every list except the Inbox | Space |
| Check or uncheck an episode in the Inbox | Space |
| Play next, straight after this one | Shift+Space |
| Remove from this place (stays in your library) | Delete |
| Rename | F2 |
| Hide the episode, or every selected episode | Ctrl+Delete |
| Quick Actions 1 to 9 | Ctrl+1 to Ctrl+9 |
| Select every episode in the list | Ctrl+A |
| Invert the selection | Alt+Shift+I |
| The episode's menu | Shift+F10 or the Applications key |

### In Notifications

| Action | Key |
| --- | --- |
| Go to what a notice is about | Enter |
| Play a new episode now | Ctrl+Enter |
| Add a new episode to the Play Queue | Space |
| Remove a notice | Delete |

### Playing

| Action | Key |
| --- | --- |
| Play or pause | Ctrl+P |
| Stop | Ctrl+. |
| Say what is playing | Ctrl+T |
| Time remaining | Ctrl+Shift+T |
| Where am I? | Ctrl+Shift+W |
| Player Information | Ctrl+I |
| Now Playing window | Ctrl+Alt+2 |
| Skip forward, skip back | Ctrl+Right, Ctrl+Left |
| Next chapter, previous chapter | Ctrl+Alt+Right, Ctrl+Alt+Left |
| Go to Position | Ctrl+Alt+J |
| Back to where you were before a jump | Alt+Left |
| Speed up, speed down | Ctrl+Shift+Up, Ctrl+Shift+Down |
| Normal speed | Ctrl+Shift+0 |
| Set Speed (type a speed) | Ctrl+Alt+Shift+Up |
| Volume up, volume down | Ctrl+Up, Ctrl+Down |
| Mute or unmute | Ctrl+Alt+M |
| Next in the Play Queue, previous | Ctrl+Alt+Down, Ctrl+Alt+Up |
| Mark as Played and Next | Ctrl+Alt+Shift+Down |
| Stop After This Episode | Ctrl+Alt+Shift+A |
| Bookmark this moment | Ctrl+Alt+A |
| Bookmark with a note | Ctrl+Shift+D |
| Bookmarks in this episode | Ctrl+Shift+J |
| Sleep Timer | Ctrl+Alt+T |
| Sleep at end of this episode | Ctrl+Alt+Shift+T |
| Add 5 minutes to the sleep timer | Ctrl+Alt+X |
| Skip Silence, on or off | Ctrl+Shift+9 |
| Sound Enhancements | Ctrl+E |
| Audio Output Mode | Ctrl+Shift+M |
| Audio Output Device | Ctrl+Shift+K |
| Resume Last Episode on Launch, on or off | Ctrl+Alt+Shift+L |

### Winamp keys in Now Playing

These work in the Now Playing window while Winamp playback keys are on, which
they are to start with. In the main window, letters jump through the focused
list, and arrows navigate its rows or tree.

| Action | Key |
| --- | --- |
| Previous, play, pause, stop, next | Z, X, C, V, B |
| Back or forward 5 seconds on the position slider | Left, Right |
| Back or forward 30 seconds on the position slider | Page Down, Page Up |
| Scan forward at four times speed | Hold Shift+Right |
| Jump to an episode, to a time | J, Ctrl+J |
| Elapsed or remaining time | T |
| Time so far, time left, total length | Alt+Shift+1, 2, 3 (Shift+T too) |
| Say the volume | Alt+Shift+5 |
| Say the title | Alt+Shift+6 |
| The end of this chapter, again | Shift+R |
| Jump by an amount, the same jump again | Alt+Shift+J, Alt+J |
| Volume 33, 66 or 100 percent | Alt+Shift+7, 8, 9 |
| Night mode on or off | Shift+N |
| Effects off, to compare, and back on | Alt+Shift+0 |

### Episodes

| Action | Key |
| --- | --- |
| About This Episode | Ctrl+Shift+A |
| Add Episode Note | Ctrl+Alt+N |
| Keep This Episode | Ctrl+Alt+K |
| Play Checked Chapters | Ctrl+Alt+Shift+F5 |
| Post What's Playing to Mastodon | Alt+Shift+X |
| Post This Episode to WordPress | Ctrl+Alt+P |
| Lineups | Ctrl+U |
| Mark All as Played | Alt+Shift+E |
| Start from the Beginning | Alt+Shift+B |
| Process with Auphonic in Quill Converter | Alt+Shift+Q |
| Copy Files | Alt+Shift+F |
| Copy All Files | Alt+Shift+A |
| Copy Files to a Drive or Folder | Alt+Shift+D |
| Convert Linked Document with Scribe for Documents | Alt+Shift+F6 |
| Bookmarks | Ctrl+Alt+Shift+J |
| Listening Statistics | Ctrl+Alt+Shift+S |
| Transcribe Episode | Alt+Shift+T |
| Make a Transcript of This Chapter | Alt+Shift+H |
| Preview Speakers, Sections and Summary | Ctrl+Shift+F3 |
| Read Transcript | Alt+Shift+R |
| Save Transcript As | Alt+Shift+S |
| Show Speakers | Alt+Shift+K |
| Rename Speakers | Alt+Shift+N |
| No timestamps | Ctrl+Shift+1 |
| Section heading times | Ctrl+Shift+2 |
| Times on each speaker turn | Ctrl+Shift+3 |
| Times on each paragraph | Ctrl+Shift+4 |
| Time interval | Ctrl+Shift+5 |
| Open Transcript in Editor | Alt+Shift+O |

### In the Lineups window

The Lineups window has keys of its own, the same in Cast and in Quill Radio.
They are listed in full under "Keys in the Lineups window" in Chapter 9.

### Podcasts and your library

| Action | Key |
| --- | --- |
| Refresh Feed, for the selected podcast | F5 |
| Refresh All Now | Ctrl+F5 |
| Add Podcast | Ctrl+N |
| Follow, in Add Podcast | Alt+O |
| Browse Podcasts | Ctrl+Alt+Shift+F9 |
| Open Episode Link | Ctrl+Alt+Shift+F8 |
| New Folder | Ctrl+Shift+E |
| Move to Folder, Copy to Folder | Ctrl+Shift+V, Ctrl+Shift+Y |
| Add Personal Audio | Alt+Shift+P |
| Chapter List | Ctrl+Alt+L |
| Make Clip | Ctrl+Alt+Shift+M |
| Clips | Alt+Shift+C |
| Watched Folders | Ctrl+Alt+W |
| Follow ACB Media Podcasts | Ctrl+Alt+B |
| Add an Audiobook Collection | Ctrl+Alt+F9 |
| Feed Check | Ctrl+Shift+C |
| Review Feed Repairs | Ctrl+Alt+Shift+O |
| Rearrange Library and Inbox | Ctrl+Shift+R |
| Settings for This Podcast | Ctrl+Alt+, |
| Preferences | Ctrl+, |
| Conversions on This Computer | Alt+Shift+F7 |
| Documents in My Scribe Account | Alt+Shift+F8 |
| Scribe Status | Alt+Shift+F9 |
| Repeat Last Scribe Message | Alt+Shift+F10 |
| Scribe for Documents Options | Alt+Shift+F11 |
| Import OPML (Standard) | Ctrl+Alt+I |
| Export OPML (Standard) | Ctrl+Alt+E |
| Podcast Index Credentials (Advanced) | Ctrl+Alt+Shift+I |
| Quick Actions (Advanced) | Ctrl+Alt+Q |
| Choose Columns (Advanced) | Ctrl+Alt+Shift+C |

### Downloads and your data

| Action | Key |
| --- | --- |
| Pause all downloads | Ctrl+Alt+Shift+U |
| Resume all downloads | Ctrl+Alt+Shift+V |
| Free Up Space (Standard) | Ctrl+Alt+F |
| Run Housekeeping Now (Advanced) | Ctrl+Alt+H |
| Back Up My Podcasts (Standard) | Ctrl+Alt+Shift+B |
| Restore from a Backup (Standard) | Ctrl+Alt+F12 |
| Export My Data (Advanced) | Ctrl+Alt+Shift+E |
| Clear All Podcast Data from This Computer (Advanced) | Ctrl+Alt+Shift+D |
| Export My Setup | Ctrl+Alt+Shift+X |
| Import My Setup | Ctrl+Alt+Shift+N |
| Carry My Place Between Machines | Ctrl+Alt+F10 |
| Back Up Family Settings | Ctrl+Shift+F10 |
| Restore Family Settings | Ctrl+Shift+F11 |

### Making Cast yours

| Action | Key |
| --- | --- |
| Customize Features | Ctrl+Alt+C |
| Interface Profiles | Ctrl+Alt+Shift+G |
| Customize Interface Profiles | Ctrl+Shift+F6 |
| Keyboard Shortcuts (change a key) | Ctrl+Alt+Shift+W |
| Keyboard Shortcuts Sheet | Ctrl+Alt+Shift+K |
| Global Hotkeys | Ctrl+Alt+Shift+H |

### Help

| Action | Key |
| --- | --- |
| Undo Last Action | Ctrl+Z |
| Undo History | Ctrl+Shift+Z |
| Dictate Here (Edit menu, with QUILL Transcribe) | Ctrl+F11 |
| Repeat Last Result | F9 |
| Activity | Shift+F9 |
| Recent Problems | Ctrl+Alt+Shift+P |
| Progress window, Say Progress | Ctrl+Shift+PageUp, Ctrl+Shift+PageDown |
| Notifications window | Ctrl+Alt+Shift+F3 |
| Quiet Hours | Ctrl+Alt+Shift+Z |
| Tutorials | Ctrl+Alt+F1 |
| Get Help from Support | Ctrl+Alt+F2 |
| User Guide | Ctrl+Alt+D |
| Quick Key Card | Alt+Shift+/ |
| Release Notes | Ctrl+Alt+R |
| What's New (this version) | Ctrl+Shift+F1 |
| Changelog (every version) | Alt+Shift+F12 |
| Product Requirements (Advanced) | Ctrl+Alt+Y |
| Check for Updates | Ctrl+Alt+U |
| About QUILL Cast | Ctrl+Alt+O |
| Media Tools (Advanced) | Ctrl+Alt+Shift+F1 |
| Get FFmpeg (Advanced) | Ctrl+Alt+Shift+F |
| Redeem Unlock Code (Advanced) | Ctrl+Alt+Shift+Y |
| Connect to Spotify (experimental) | Ctrl+Alt+S |
| Browse Spotify Podcasts (experimental) | Ctrl+Alt+V |

### AI

| Action | Key |
| --- | --- |
| Ask | Ctrl+Shift+8 |
| Which AI Am I Using (twice: Choose Your AI) | Ctrl+F8 |
| Choose Your AI | Ctrl+Shift+F8 |
| Find and Follow | Ctrl+F3 |
| Free AI Assistant | Ctrl+Alt+G |
| Ask About These Show Notes | Ctrl+Alt+Z |
| Ask About an Image | Ctrl+Alt+F5 |
| AI Usage | Ctrl+Alt+Shift+F2 |
| Connect or Sign Out | Ctrl+Alt+Shift+F4 |
| Privacy Agreement | Alt+Shift+F2 |
| Use My Own AI Key | Alt+F2 |
| Use My ChatGPT Subscription | Alt+F5 |
