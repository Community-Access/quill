# QUILL Social User Guide

QUILL Social reads your Mastodon and Bluesky timelines, Lemmy servers and news
feeds in one window, with one set of keys. You can write posts with it too. It is
made for people who use a screen reader and a keyboard.

This is version 0.3. Reading works well. Some of the writing and planning
features are early, and this guide says which. See
[What does not work yet](#what-does-not-work-yet).

## Your first ten minutes

1. Open QUILL Social. A new copy starts with a **Demo timeline**, so there is
   something to read. Its posts are samples, and the window title ends with
   "(demo)".
2. Press **Tab** until you reach the **Timeline** list.
3. Press **Down** and **Up** to move between posts.
4. Press **Right** and **Left** to hear one part of a post at a time: who wrote
   it, the text, the time and the rest.
5. Press **Tab** to read the whole post in **Details**.
6. Press **Ctrl+Shift+A** to add an account of your own, or **Ctrl+Shift+N** to
   add a news feed.

Press **F1** in the main window for the list of keys. In any other window, move
to a control and press **F1** for help with it.

### Installing

Setup offers **Create a desktop icon**. It starts unchecked, and an update keeps
whatever you chose last time. The last page has **Launch QUILL Social now**,
already checked, so QUILL Social opens when you choose **Finish**.

There is also a portable ZIP. Unpack it anywhere; it keeps its settings in its
own data folder.

## Add an account

Choose **File > Add Account...** (Ctrl+Shift+A) and pick a **Network**.

### Mastodon, Pixelfed, GoToSocial and Firefish

1. In **Server / instance**, pick or type your server, such as mastodon.social.
2. Type your **Handle**.
3. Choose **Sign in with browser**. Your server's page should open in your
   browser.
4. Approve access there, and copy the code it shows.
5. Come back and paste it in **Authorization code**.
6. Choose **Finish sign-in**.
7. Choose **Verify connection**. You should hear that it connected. If not, the
   **Status** line says why.
8. Choose **OK**, then press **F5** to fetch your posts.

### Bluesky

1. Choose **bluesky** in the Network list.
2. Type your full **Handle**, such as name.bsky.social.
3. Choose **Open app password page**, and make an app password there. Do not use
   your main password.
4. Paste it in **access token / app password**.
5. Choose **Verify connection**, then **OK**, then press **F5**.

Only accounts on bsky.social can sign in for now.

### Lemmy, and the practice network

- **lemmy** needs only the server, such as lemmy.world. QUILL Social reads that
  server's newest posts. There is no sign-in, and you cannot post or vote.
- **mock** is a practice network on your own computer.

Your token or app password is kept in Windows Credential Manager, never in QUILL
Social's own files. There is no command to remove an account yet.

## Read your timeline

The main window has four parts: the **Navigation** tree, the **Search** box, the
**Timeline** list and **Details**. **Tab** and **Shift+Tab** move between them.

Choose a place in the Navigation tree:

- **Home**: **Unified Home** is every account and feed together. **Unread** is
  what you have not read.
- **Attention**: **Flagged** is the posts you flagged. **Mentions** and
  **Notifications** are early; see [What does not work yet](#what-does-not-work-yet).
- **Library**: **Bookmarks** and **Favourites**.
- **Publishing**: **Drafts**, **Queue**, **Scheduled**, **Failed** and **Sent**.
- **Discover**: **Search Results** and **Catch Up**.
- **GitHub**: sample items only, for now.
- **Feeds** and **Smart Folders** appear once you have some.

QUILL Social remembers your place in each one.

### New posts never move you

News feeds are checked in the background. Press **F5** (**Tools > Refresh**) to
fetch new posts from Mastodon, Bluesky and Lemmy.

When posts arrive behind you, you stay on the same post. You hear, for example,
"3 new posts. Press F5 to show them." Press F5, and they join the list. If the
post you were on has gone, you hear that it is no longer in the list, and you are
on the one that took its place. A post you have just read stays in the Unread
view until you leave it.

### Act on a post

| Key | What it does |
|---|---|
| Ctrl+G | Opens the conversation, from the posts already on your computer |
| Ctrl+O | Opens every link in the post in your browser |
| Ctrl+K | Marks it read |
| Alt+. and Alt+, | Moves to the next and the previous unread post |
| Ctrl+F | Favourite. Press again to undo |
| Alt+B | Bookmark. Press again to undo |
| Ctrl+Shift+R | Boost or repost. Press again to undo |
| Ctrl+Shift+G | Flags it for follow-up. Press again to undo |
| F7 | Checks it for missing picture descriptions and similar problems |
| Ctrl+Shift+Q | Send to QUILL |

**Send to QUILL** saves the post and its conversation as a Markdown file in the
exports folder of QUILL Social's data folder. You hear "Saved the thread for
QUILL in exports.", and a window shows the full path.

### Catch up, search and find

- **Tools > Catch Up** (Ctrl+Shift+H) lists recent posts with repeated boosts,
  and the same post on two networks, joined into one.
- **Tools > Search** (Ctrl+L) moves to the search box. Type some words and press
  **Enter**. The results are under Discover.
- **Tools > Find Text...** (Ctrl+Shift+F) finds words in the list you are in, in
  any kind of view. Choose **Forward** or **Backward**. You hear where you landed,
  such as "3 of 20". **F3** finds the next one and **Shift+F3** the previous one.

**Tools > Where Am I** (Ctrl+Shift+I) says your account, your network, the view
you are in and which post of how many you are on.

## Read news feeds

QUILL Social reads RSS, Atom and JSON Feed. Feeds must use a secure (https)
address.

1. Choose **Feeds > Add Feed...** (Ctrl+Shift+N).
2. Paste the feed's address, or the website's address.
3. For a website, choose **Find feeds**, then pick one in **Feeds found**.
4. Choose a folder in **Add to folder** if you want one, then **OK**.

- **Feeds > New Folder...** (Ctrl+Alt+F) makes a folder. Each folder's name says
  how many articles are unread, such as "News (12 unread)".
- **Feeds > Mark all read** (Ctrl+Shift+K) marks the view you are in. **Feeds >
  Undo mark all read** (Ctrl+Z) puts exactly those back.
- **Feeds > Import OPML...** (Ctrl+I) brings in feeds from another reader.
  **Feeds > Export OPML...** (Ctrl+E) saves yours, folders included.
- **Feeds > Unsubscribe from feed** (Ctrl+Alt+Shift+U) removes the selected feed
  and its articles, after asking.

### Feed settings

Select a feed in the tree and press **Ctrl+Shift+C** (**Feeds > Feed
settings...**). You can change:

- **Feed title**.
- **Refresh**: every 5, 15 or 30 minutes, every hour, every 6 hours, or **Manual
  only**.
- **Keep articles for**, in days. 0 keeps them forever.
- **Fetch the full article for truncated feeds**.
- **Announce new articles from this feed**.
- **Keyword rules**. Type a word or phrase, choose hide, mark read or star, and
  choose **Add rule**. Rules apply to new articles, from top to bottom.

### Smart folders

A smart folder gathers posts and articles that match a rule. Press
**Ctrl+Shift+M** (**Feeds > New smart folder...**), name it, and choose at least
one condition: a word or phrase, an author, **Unread only**, **Only items with
media**, **Bookmarked only**, or the least number of replies, boosts and likes.
**Ctrl+Alt+M** edits the selected one. **Ctrl+Shift+Delete** deletes it after
asking, and leaves the articles alone.

## Listen to your reading list

**Listen > Listen to this view** (Ctrl+Shift+L) reads the unread articles in the
current view aloud with a Windows voice, one after another. If nothing is unread,
it reads them all.

| Key | Command |
|---|---|
| Ctrl+Shift+Space | Play / Pause |
| Ctrl+Shift+Period | Next article |
| Ctrl+Shift+Comma | Previous article |
| Ctrl+Shift+S | Stop listening |

"Paused" and "Stopped" come from your screen reader, not from the reading voice.

## Write a post

1. Press **Ctrl+N**. You start in **Post text**.
2. Write your post. **Status** says how many characters you have used, and any
   problems.
3. Press **Shift+Tab** to check the accounts it goes to, and to add a **Content
   warning** if you want one.
4. Choose who can see it in **Visibility**: public, unlisted, followers or direct.
5. For a long post, check **Split into a thread**. It is split between paragraphs
   and sentences, never inside a link or a mention.
6. Press **Alt+P** for **Publish now**.
7. A review lists the accounts, the audience and the text. Choose **Yes** to send
   it. **No** is the default and leaves it open.

**Alt+D** saves it as a draft instead. **Studio > Drafts...** (Ctrl+Shift+D)
opens a saved draft again. Nothing is saved for you while you write, so save a
draft before you press Escape. A reopened draft brings back its text, content
warning and thread choice; choose the accounts and visibility again.

**Ctrl+R** replies to a post and **Ctrl+Q** quotes one, but both are limited in
this version. **Pictures and polls can be added but are not sent.** Read [What
does not work yet](#what-does-not-work-yet) before you rely on them.

### Schedule a post

1. In the composer, type the **Schedule date** and the **Time UTC**. The time is
   UTC, not your local time.
2. Press **Alt+S** for **Schedule**, and choose **Yes** in the review.

Keep QUILL Social open. It sends scheduled posts only while it is running.
**Studio > Agenda / Calendar...** (Ctrl+Shift+Y) lists what is scheduled, by day,
week or month, and names posts that are too close together.

## AI, only if you want it

The AI menu does nothing until you use it. Choose **AI > Choose Your AI...**
(Ctrl+Shift+F8) to pick one. **AI > Which AI Am I Using** (Ctrl+F8) says which
one it is.

- **AI > Ask...** (Ctrl+Shift+8) answers a question about the selected post. To
  ask about a conversation, open it with **Ctrl+G** first. Ask sends up to 6,000
  characters of that post or conversation. Close it before you move to another
  post.
- **AI > Describe a Picture...** (Ctrl+F5) asks before it downloads each picture
  in the post: **Yes** describes it, **No** moves to the next, and **Cancel**
  stops.
- **Suggest alt text** (Alt+G), in the composer, suggests a description of the
  attached picture you selected. **Yes** in the review puts it in the draft.

AI makes mistakes, so check details that matter.

**Tools > Summarize this feed (AI)** (Ctrl+Alt+R) does not use the AI you chose.
It works on your computer, lists who posted with the first sentence of each post,
and sends nothing.

### AI task notifications

When you start an AI task or ask the AI something and then go to another program, QUILL Social can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open **Choose Your AI** in the AI menu and choose a level in **Notify me about AI tasks**. Your choice is saved at once.

What to expect:

- A notification appears only while QUILL Social is in the background. When QUILL Social is in front, it tells you the usual way instead.
- QUILL Social never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

## Scribe for Documents: a linked document, made accessible
Posts often link a PDF, a document or a picture of text. Scribe for Documents, a service from Pneuma Solutions, can turn it into an accessible document: Word, accessible HTML, tagged PDF, EPUB, DAISY with audio, MP3 audio or braille, with the headings, reading order and tables rebuilt and the pictures described. This part of QUILL Social is Powered by Scribe for Documents. Nothing leaves your computer until you press **Send and Convert** in the Convert dialog, which first says exactly what will be fetched and where it goes.

- **Item > Convert Linked Document with Scribe for Documents...** (Alt+Shift+F6): the focused post's linked documents, from its text, its own link and its pictures and other media.
- **Tools > Conversions on This Computer** (Alt+Shift+F7): every Scribe job on this computer, from every QUILL app.
- **Tools > Documents in My Scribe Account** (Alt+Shift+F8): your documents on Scribe, and the Trash.
- **Tools > Scribe Status** (Alt+Shift+F9) and **Tools > Repeat Last Scribe Message** (Alt+Shift+F10).
- **Tools > Scribe for Documents Options...** (Alt+Shift+F11): sign in or out, your account, the download folder and how much is spoken.

The first time you use a Scribe command, your browser opens at Scribe's
own sign-in page, and you hear "Your browser is open at Scribe for
Documents. Sign in there, then come back to QUILL Social." Sign in, come back, and
press **Continue**. One sign-in covers every QUILL app on this computer, and
QUILL Social never sees your Scribe password. You use your own Scribe account and
pay Scribe for your own pages; a new account has 100 free pages.

Step by step:

1. Focus the post in the post list.
2. Choose **Item > Convert Linked Document with Scribe for Documents...**, or press Alt+Shift+F6.
3. QUILL Social looks for links that point straight at a file Scribe takes: a PDF,
   a Word or other text document, a spreadsheet, a presentation, a picture,
   an EPUB or a MOBI.
   - **None:** you hear "This post links no documents Scribe for Documents can convert." Nothing opens.
   - **One:** the Convert dialog opens straight away for that link.
   - **Several:** a list opens first, **Choose a Linked Document**. You hear,
     for example, "Choose a Linked Document dialog, Linked documents in
     this post, 3, Transcript (example.org), 1 of 3". Each row starts with the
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

QUILL Social never opens the result by itself. Another app coming to the front
would cut the result sentence off, so you open it when you are ready.

Only direct links to files work. A link to a web page, or to a file behind a
sign-in, is not offered: Scribe for Documents does not take web pages.

Scribe's sentences and new-post announcements go through the same announcer, so one waits for the other rather than cutting it off.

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
Documents and the file, and usually Scribe's own reason. QUILL Social adds a code,
such as QUILL-SCRIBE-PAGES, which you never hear. It is in the Details box in
Conversions on This Computer and in **Copy Details**, for when you ask for help.

| Code | What you hear | What to do |
|---|---|---|
| QUILL-SCRIBE-SIGNIN | "Your Scribe for Documents sign-in has ended. Conversions are paused until you sign in again." | In Conversions on This Computer, press **Sign In...** on the job. It carries on when you are signed in. |
| QUILL-SCRIBE-SIGNIN-LOCAL | That no port could be opened to receive the sign-in, or that the browser could not be opened | Allow QUILL apps in your security software, then **Try Again**. Or press **Copy Sign-in Link** and paste it into any browser. |
| QUILL-SCRIBE-PAGES | "Scribe for Documents could not convert Notes.pdf:", Scribe's message, then "Use Buy Pages in the Conversions on This Computer window, then Retry." | Press **Buy Pages**, buy pages in your browser, then **Retry**. Without pages, Scribe still makes a free preview of the first two pages. |
| QUILL-SCRIBE-PASSWORD | "Notes.pdf needs its password. Open the Conversions on This Computer window to enter it." | Press **Enter Password...** on the job. After three wrong tries, press **Retry** for three more. |
| QUILL-SCRIBE-BUSY | "Scribe for Documents asked QUILL Social to slow down; trying again in a minute." | Nothing. QUILL Social waits a minute and carries on. |
| QUILL-SCRIBE-NOTDOC | "Scribe for Documents cannot convert Data.xml: it takes PDF, pictures, Office, OpenDocument, text, EPUB and MOBI files, not web pages." | Save the file as Word or PDF and send that. |
| QUILL-SCRIBE-TOOBIG | "Video.pdf is 612 MB. Scribe for Documents takes files up to 500 MB." | Split the document, or save a copy with smaller pictures. Nothing was sent. |
| QUILL-SCRIBE-GONE | Scribe's reason; the row says "No longer in your Scribe account" | Press **Remove from List**, and convert the file again if you need it. |
| QUILL-SCRIBE-OFFLINE | "Reconnecting to Scribe for Documents; your conversion is still running there." | Nothing, usually. QUILL Social reconnects by itself without uploading again, and says nothing when it is back. |
| QUILL-SCRIBE-SAVE | That the download folder is not writable or could not be made | Free some space or choose another **Download folder** in Options, then **Retry**. No more pages are used. |
| QUILL-SCRIBE-OFF | "Scribe for Documents is disabled in Safe Mode." | Start QUILL Social normally. Nothing was queued. |
| QUILL-SCRIBE-FAILED | "Scribe for Documents could not convert Notes.pdf:" and Scribe's reason | Press **Retry**. If it fails again, press **Copy Details** and send that to support. |

Questions people ask:

**Does QUILL Social send anything without asking?** No. Every upload needs **Send
and Convert** in the Convert dialog, which first says exactly what will be
sent and where. There is no "don't ask again".

**Will a second format cost more pages?** No. Pages are charged once for each
document. Use **Download Formats...** in Documents in My Scribe Account for another
format of a document already in your account.

**Can I use QUILL Social and QUILL at the same time?** Yes. Every QUILL app on this
computer shares one sign-in, one queue and one Options window. Only one
sends at a time, and only the app running the job speaks; the others show
the same rows quietly. If another QUILL app is running the job, the result
sentence ends "Open it from the Conversions on This Computer window."

**Can I stop a conversion?** Scribe cannot be stopped once it starts.
**Cancel Waiting** stops QUILL Social waiting and downloading, and says so.

**What happens if I close QUILL Social during a conversion?** Nothing is lost. The
next QUILL app to start downloads what was made and tells you once.

**Where is the privacy information?** In Scribe for Documents Options, under
**Powered by Scribe for Documents**, and in the QUILL user guide's Scribe for
Documents chapter: where documents go, how long they are kept, and how to
delete them.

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

## Preferences and keys

**File > Preferences...** (Ctrl+Comma) has:

- **Announcement verbosity**: minimal, normal or verbose.
- **High contrast**.
- **Speak network on each row**: starts each row with Mastodon, Bluesky and so on.
- **Speak engagement counts on each row**: adds replies, boosts and likes.

### Change a key

There is no window for this yet.

1. Close QUILL Social. It writes its key file again when it closes.
2. Open `keymap.json` in `%APPDATA%\QuillSocial`, or in the data folder of a
   portable copy.
3. Change the key beside the command's name, and save.

**Help > Keyboard Reference** (Ctrl+Shift+F1) has an example. The menus and the
F1 list show your new key.

### The Command Center

Press **Ctrl+Shift+P**, type part of a command's name, such as `reply`, and press
**Enter**. It does not list the Feeds, Listen and Find commands yet.

### Where every command lives

Press **Alt**, then the menu's letter, then the command's letter. For example,
Alt+S and then D opens Studio > Drafts.... Every row says its key.

- **File** (Alt+F): **File > Add Account...** (Ctrl+Shift+A), **File > Back Up Family Settings...** (Ctrl+Shift+F10), **File > Restore Family Settings...** (Ctrl+Shift+F11), **File > Preferences...** (Ctrl+Comma) for announcement verbosity, high contrast and what each row speaks, and **File > Exit** (Alt+F4).
- **Compose** (Alt+C): **Compose > New Post** (Ctrl+N), **Compose > Reply** (Ctrl+R) and **Compose > Quote** (Ctrl+Q). Reply and Quote work on the focused post.
- **Item** (Alt+I), for the focused post: **Item > Boost / Repost** (Ctrl+Shift+R), **Item > Favourite** (Ctrl+F), **Item > Bookmark** (Alt+B), **Item > Flag for follow-up** (Ctrl+Shift+G), **Item > Open conversation** (Ctrl+G), **Item > Open links** (Ctrl+O), **Item > Mark read** (Ctrl+K), **Item > Next unread** (Alt+.), **Item > Previous unread** (Alt+,), **Item > Accessibility check** (F7), **Item > Send to QUILL** (Ctrl+Shift+Q), **Item > Play media** (Ctrl+Enter) and **Item > Convert Linked Document with Scribe for Documents...** (Alt+Shift+F6).
- **Feeds** (Alt+D): **Feeds > Add Feed...** (Ctrl+Shift+N), **Feeds > New Folder...** (Ctrl+Alt+F), **Feeds > Feed settings...** (Ctrl+Shift+C), **Feeds > Mark all read** (Ctrl+Shift+K) and **Feeds > Undo mark all read** (Ctrl+Z), then **Feeds > New smart folder...** (Ctrl+Shift+M), **Feeds > Edit smart folder...** (Ctrl+Alt+M), **Feeds > Delete smart folder** (Ctrl+Shift+Delete), **Feeds > Import OPML...** (Ctrl+I), **Feeds > Export OPML...** (Ctrl+E) and **Feeds > Unsubscribe from feed** (Ctrl+Alt+Shift+U). Delete smart folder and Unsubscribe ask before they remove anything. Export OPML says how many feeds went to which file in which folder once the file is written, for example "Exported 12 feeds to quill-social-feeds.opml in Downloads."
- **Listen** (Alt+L): **Listen > Listen to this view** (Ctrl+Shift+L) reads the unread articles in the current view aloud, one after another; **Listen > Play / Pause** (Ctrl+Shift+Space), **Listen > Next article** (Ctrl+Shift+Period), **Listen > Previous article** (Ctrl+Shift+Comma) and **Listen > Stop listening** (Ctrl+Shift+S) control it.
- **Studio** (Alt+S): **Studio > Drafts...** (Ctrl+Shift+D), **Studio > Agenda / Calendar...** (Ctrl+Shift+Y), **Studio > Queue schedule...** (Ctrl+Shift+U) and **Studio > Approvals...** (Ctrl+Shift+W).
- **Tools** (Alt+T): **Tools > Command Center** (Ctrl+Shift+P), **Tools > Where Am I** (Ctrl+Shift+I), **Tools > Search** (Ctrl+L), **Tools > Find Text...** (Ctrl+Shift+F), **Tools > Find Next** (F3), **Tools > Find Previous** (Shift+F3), **Tools > Refresh** (F5), **Tools > Catch Up** (Ctrl+Shift+H), **Tools > Insights / Analytics** (Ctrl+Alt+I), **Tools > Safety Center** (Ctrl+Alt+T), **Tools > Notification policies** (Ctrl+Alt+P), **Tools > Plugins** (Ctrl+Alt+G), **Tools > Outbox** (Ctrl+Shift+B), **Tools > Summarize this feed (AI)** (Ctrl+Alt+R), then the Scribe for Documents rows: **Tools > Conversions on This Computer** (Alt+Shift+F7), **Tools > Documents in My Scribe Account** (Alt+Shift+F8), **Tools > Scribe Status** (Alt+Shift+F9), **Tools > Repeat Last Scribe Message** (Alt+Shift+F10) and **Tools > Scribe for Documents Options...** (Alt+Shift+F11).
- **AI** (Alt+A): **AI > Ask...** (Ctrl+Shift+8), **AI > Describe a Picture...** (Ctrl+F5), **AI > Which AI Am I Using** (Ctrl+F8) and **AI > Choose Your AI...** (Ctrl+Shift+F8).
- **Help** (Alt+H): the documents described below, and **Help > About** (Alt+F1).

The keys work in the main window. The composer and other windows have their own
buttons and access keys.

### Help, updates and support

- **Help > User Guide** (Ctrl+F1): this document.
- **Help > Keyboard Reference** (Ctrl+Shift+F1): every key QUILL Social ships with, grouped by task, with the menu each command lives on and how to change a key.
- **Help > Product Requirements** (Alt+Shift+F1): what QUILL Social is meant to be, for the curious.
- **Help > What's New** (Ctrl+Alt+F1): the notes for the version you have. If
  your copy has no page for it, QUILL Social asks whether to open the full
  changelog instead.
- **Help > Changelog** (Alt+Shift+F12): every version's changes, newest first.
- **Help > Check for Updates...** (Ctrl+Alt+U): checks QUILL Social's signed
  update feed, verifies the download hash, and offers a matching installer or
  portable update. It cannot offer another QuillVille app by mistake.
- **Help > Release Channel...**: chooses Stable, Beta or Dev. Opening the
  window changes nothing. Beta and Dev explain the risk and save a copy of the
  small settings files before moving. Different QuillVille products can use
  different channels on one computer; one product has one active channel.
- **Help > Keyboard Guide (shortcuts)** (`F1`): the quick in-app list of the shortcuts currently in effect, including any you have remapped. This is the one that reflects *your* keymap rather than the shipped defaults.
- **Help > Get Help from Support...** (Ctrl+Alt+F2): writes a message to
  Community Access in your own mail program. Nothing is sent until you send it.
  You can also write to **support@community-access.org**.

## Moving to a new computer

On the old computer, choose **File > Back Up Family Settings...**
(Ctrl+Shift+F10). Choose a folder and a name, and save. The file is one
ordinary zip with the settings of every QUILL app on the computer, QUILL Social's preferences and keys
among them. Copy it to the new computer by memory stick, email or a cloud folder.

On the new computer, install QUILL Social, choose **File > Restore Family
Settings...** (Ctrl+Shift+F11) and pick the file. If another QUILL app is
open, QUILL Social names it and asks you to close it first, and nothing is
changed. Otherwise it says which apps' settings the backup has and asks whether
to restore them; No is the default. Even after Yes nothing is written yet: close
QUILL Social, and the settings are put back the next time a QUILL app
starts while no other QUILL app is open. That app tells you what it restored.

The same two commands, and the same file, are in every other QUILL app and in
QuillVille's Tools menu, so a backup made in any of them restores here.

Your accounts, feeds, drafts and saved posts are not in the file. Add your
accounts again on the new computer. **Feeds > Export OPML...** (Ctrl+E) saves your
feeds, or copy the whole `QuillSocial` folder by hand; the
backup names it.

Caches, logs, recordings and downloads stay behind. So do passwords, keys and
sign-ins: Windows protects them for the old computer only, so you sign in again
on the new one. The whole story, with where each app keeps its data, is on the
website: [Moving to a new computer](https://www.quillforall.org/moving-to-a-new-computer.html).

## What does not work yet

**Writing**

- Pictures, their descriptions, polls and quotes are not sent. Only the text, the
  content warning and the visibility go out.
- **Publish now** sends a reply as a new post, not as a reply. A scheduled reply to
  a Mastodon post does go out as a reply.
- On Bluesky, replies and split threads go out as separate posts.
- **Insert template** in the composer is unavailable, because there is no way to
  make a template yet.

**Reading**

- **Mentions** and **Notifications** do not show everything sent to you. Check your
  network's own site or app for replies and mentions you cannot afford to miss.
- **Saved Searches** is always empty.
- A conversation shows only the posts already on your computer.
- **GitHub** shows sample items, and you cannot connect a GitHub account.
- **Item > Play media** (Ctrl+Enter) opens a player, but it cannot play sound yet.

**Safety and planning windows that save choices but do not act on them**

- **Tools > Safety Center** (Ctrl+Alt+T) keeps filters, mutes and blocks, and tells
  you how many posts a filter would hide. It does **not** hide anything from your
  timeline, and it does not mute or block anyone on your network. Use your
  network's own site for that. The keyword rules in Feed settings do work.
- **Tools > Notification policies** (Ctrl+Alt+P) saves quiet hours and choices, but
  they do not change what you hear.
- **Studio > Queue schedule...** (Ctrl+Shift+U) saves posting times, but no post
  uses them. Give each post its own date and time.
- **Studio > Approvals...** (Ctrl+Shift+W) keeps a record of approvals. It does not
  hold a post back.
- **Tools > Plugins** (Ctrl+Alt+G) lists plugins, but none come with this version.
- **Tools > Outbox** (Ctrl+Shift+B) lists posts waiting to be sent, but nothing is
  put there yet. Look in **Publishing > Failed** for scheduled posts that failed.
- **Tools > Insights / Analytics** (Ctrl+Alt+I) mostly counts the demo account's
  posts.
