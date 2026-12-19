# QuillSync and QuillBeacon -- What You Can Do

A plain-language guide for the people who will use this, not the engineers
who build it. If you use a screen reader, jump by heading: each section
below is a heading.

## The short version

The next maintenance update adds **Find a setting** to native Preferences and
Settings windows. Type a term from a label or its help, press Down for matches,
then Enter to focus a setting. A result in another section opens that section
without applying changes. Control+F returns to search, and Escape clears a
nonempty search before closing. Field values are not searched; Apply and Cancel
keep their existing behavior.

QuillBeacon is the hub of the QUILL family's sync: a way to save your place in
*anything* -- a web page, a
heading inside a document, a moment in a podcast, a radio station, a file,
a folder -- and find your way back to it later, with the reason you saved it
still attached.

QuillSync is how your saved places, your settings, and your notes follow you
from one computer (or device) to another -- without you babysitting it, and
without handing your data to a company you have to trust.

You do not need a password. You do not need to visit a website to sign in.
And nothing leaves your machine until you decide it should.

## What QuillBeacon lets you do

- **Save the exact place, not just the address.** A normal bookmark remembers
  a URL. QuillBeacon remembers the heading, the selected passage, the time
  point in a podcast, or the line in a document -- so "where was I?" has a
  real answer.
- **Capture from anywhere.** Save a page from your browser with one click
  (the QuillBeacon browser extension), or from inside QuillBeacon itself.
  Capture the whole page, just the text you selected, a link, the nearest
  heading, or the exact moment in a video or audio you were listening to.
- **Find it again in seconds.** Search the full text of everything you saved
  -- titles, notes, tags, the words inside a page -- with filters like
  "only podcasts," "only this collection," or "only things I haven't read."
- **Keep the reason.** Every saved item can carry a note in your own words:
  why it mattered, what you were going to do with it, who you meant to send
  it to.
- **Listen and watch.** Subscribe to podcasts, refresh for new episodes, and
  play an episode in the built-in player -- with chapters, a transcript view,
  and the ability to drop a time-point bookmark at the exact second you want
  to come back to.
- **Let the app help, never decide for you.** It can suggest tags, suggest
  related items, and summarize a long note -- but only when you ask. It never
  changes your library in the background without your action.

## What QuillSync lets you do

QuillSync is the part that makes your stuff portable across your own devices.

- **Sit down at any of your machines and it is yours.** Your saved places,
  your tags, your collections, and your notes appear on every computer you
  turn on -- not a copy, the same library.
- **Your settings travel too.** If you use more than one QUILL app (the
  editor, the radio, the podcast manager), the things you set up once --
  voices, keyboard shortcuts, your subscriptions -- can follow you between
  machines.
- **Nothing is lost to a bad change.** Every change is saved as a step in a
  history you can look at and speak aloud. If an experiment goes wrong, you
  can go back to how things were.
- **When two devices disagree, you decide.** If you edited the same note on
  two machines, QuillSync does not silently pick one. It shows you both
  versions and asks you to choose. You never have to read ugly merge markers
  -- it presents the choice in plain language.
- **Deleting is never instant and never final everywhere.** If you trash
  something on one machine, it goes to recoverable Trash on the others -- not
  a permanent destroy. You can bring it back.

## How you sign in (no password, no website)

You sign in with a magic link sent to your email. There is no password to
remember, lose, or have stolen, and no captcha to fight with a screen reader.

1. In the app, you open **Sync > Sync Settings...** and type your email
   address. That is the only field.
2. You press "Send sign-in link." The app emails you a single, one-time link.
3. You open the email and activate the link. It opens the app directly -- not
   a web page -- and finishes signing you in on that device.
4. You name the device ("Jeff's laptop") so you can tell your devices apart
   later and remove one if you lose it.

The link works once and expires in 15 minutes. The email is plain text with
the link on its own line, so a screen reader hears it clearly.

## Across the QUILL family of apps

QuillSync is shared across the QUILL apps, so you sign in once per machine and
your world follows you. **QuillBeacon is the hub**: it is the first app to ship
sync, the home the other apps plug into, and the place where the browser
capture bridge runs. If you are wondering where to start, start in QuillBeacon.

- **QuillBeacon** -- your saved places, notes, tags, and collections. This is
  where sync lives first, and where captures from the browser extension land.
  When Beacon is set up to sync, your whole library -- every saved place, note,
  tag, and collection -- is the same on every machine you sign in on.
- **Quill** (the editor) -- your settings, keyboard shortcuts, abbreviations,
  and your Vault of notes and ideas.
- **Quill Radio** -- your favorite stations and your recording schedules, so
  the same radio is ready on every machine. Radio is the first companion app
  to follow Beacon into sync.
- **Quill Cast** (podcast publishing) -- your episode notes and what has
  already been published where, so two machines never double-publish the same
  episode.
- **Quill Pocket** (the phone app, planned) -- capture an idea by voice or
  camera on your phone and have it land in your library on the desktop, ready
  and tagged.

Each app sees only its own part of your synced data. Signing in to Quill
Radio does not let it read your Quill editor notes, and vice versa. One
account, separate spaces -- but QuillBeacon is the common front door.

## You own your data, and it stays private

- **End-to-end encrypted.** Before anything leaves your machine, it is
  encrypted with a key that comes from a passphrase only you know. A server
  breach would reveal nothing readable.
- **You choose where it lives.** You can sync through a folder you already
  trust (iCloud, OneDrive, Dropbox, a shared drive) with no account at all,
  or use the hosted QuillSync service later if you do not want to think about
  it. The folder option costs nothing and owns everything.
- **You can leave with everything.** You can export your whole library in
  open, standard formats at any time. No feature depends on a cloud copy you
  cannot take with you.
- **Sync is off until you turn it on.** Nothing is sent anywhere by default.

## What happens when a piece is not ready yet

Most of QuillBeacon and QuillSync is built and working today. The few pieces
that are still ahead are designed to fail safely -- they never break the parts
that work, and they never harm your data:

- **If the optional smarter search is not turned on**, search simply works
  the normal way. Nothing is missing; the optional piece just is not there
  until you choose to add it.
- **If the browser extension cannot reach the app** (the app is closed, or
  the bridge is off), the extension tells you plainly and saves nothing. It
  does not silently drop your captures.
- **If sync is not set up**, QuillBeacon is a fully useful single-machine app.
  Sync is an addition, never a requirement.
- **If a sync transfer is interrupted**, your library is not left half-written.
  Each change is saved as a complete step or not at all, so a crash or a lost
  connection rolls back cleanly. Before every sync the app also snapshots your
  library, so you can roll back to exactly how it was before a sync. Sync
  History lists each snapshot by when it was taken and how big it is, for
  example "Today at 2:05 PM, before a sync, 1.2 MB". Rolling back keeps the
  library as it was a moment before as one more snapshot, "before a
  rollback", so a rollback to the wrong point can itself be rolled back. If
  the rollback cannot be done, nothing in the library is changed, and Beacon
  says so.
- **If email sending is not configured**, sign-in still works for testing --
  the link is shown to you directly -- and it never sends mail by accident.
- **If an external media player is not installed**, handing off playback falls
  back to your system's default player. You are never left with nothing.

In short: the things that are finished work; the things that are not finished
stay out of the way until they are.

## What you can do in QuillBeacon today

These are all working in the app right now:

- **Smart Collections.** Save any search as a live collection -- "all my
  podcast episodes tagged research" -- and it always reflects your current
  library, never a frozen snapshot. Find it in the sidebar under Smart
  Collections, or save one with **View > Save Search as Smart Collection...**
  (Ctrl+Shift+G).
- **Undo and bulk actions.** Select many items at once (Ctrl with arrows) and
  trash, archive, restore, favorite, tag, or delete them together. Every
  bulk action is one Undo step (Ctrl+Z), so a whole batch comes back at once,
  even a permanent delete.
- **Attachments.** Pin a file, a link, or a note to any saved item so the
  supporting material travels with the place you saved.
- **Collections and Trails.** Create and edit collections (with a parent,
  description, and sharing hint) and learning Trails -- ordered paths through
  your saved items, each step with its own note.
- **Broken-location repair.** When a saved place has shifted or gone dark,
  select it and open **Tools > Review Location Repair...** to see the old location and a proposed fix side
  by side, and choose: accept the fix, keep the old location, or mark it for
  later. It never silently rewrites an exact bookmark.
- **Radio.** Save a station with fallback stream addresses
  (**Media > Add Radio Station...**), or capture a specific program (show,
  host, and air time) as its own saved item (**Media > Add Radio Program...**).
- **Sync, fully.** Open **Sync > Sync Settings...** to choose a folder or the
  hosted service, sign in with a magic link, and unlock your vault.
  **Sync > Sync Now** pushes and pulls. **Sync > Sync History...** shows what
  synced and lets you roll back.
- **Accessibility settings.** Set announcement verbosity, high contrast, text
  scale, and reduced motion -- all from one dialog,
  **View > Accessibility Settings...**, saved between sessions.
- **One Preferences window.** Press Ctrl+Comma (or **View > Preferences...**) to
  open one hub for Accessibility, Sync, the Capture Bridge, and your Published
  Pages. Change announcement verbosity or the auto-sync interval and Apply, or
  use the buttons to open Sync Settings, run Sync Now, copy the bridge token, or
  unpublish a page.
- **Status center and tray.** **Tools > Status Center...** shows capture,
  sync, and library health at a glance. The system-tray icon lets you capture, sync, and
  show or hide the window without the full window open.
- **External player.** Hand off a podcast or radio item to VLC or mpv (with
  resume time) or your system player when the built-in player is unavailable:
  **Media > Play in External Player**, with the player chosen under
  **Tools > External Player...**.
- **Attachments, in the UI.** Select a saved item and choose
  **Edit > Attachments...** (Ctrl+Shift+E) to add a file, a URL, or a note, view it, or
  remove it. Attachments stay on your machine; they are not synced as blobs.
- **Trails you can step through.** Trails now appear in the sidebar with their
  progress (3 of 5, for example). Pick one to open a step-through view: read
  the note for the current step, open the item, mark it complete, and move
  Previous or Next. Your place is saved, so you can leave and come back.
- **Smart Collections you can edit.** **Tools > Smart Collections Manager...**
  lets you rename or re-query a saved search, or delete one. Deleting a Smart
  Collection never deletes the bookmarks it matched.
- **More bulk actions.** Select many items and use
  **Edit > Bulk Add to Collection...** (Ctrl+Shift+O) or
  **Edit > Bulk Remove Tag...** (Ctrl+Shift+V). Each is one Undo step.
- **Health rechecks.** **Tools > Revalidate Health...** re-checks whether your
  saved links are still reachable. Local files are checked against your disk;
  web links are checked over the network only if you allow it, and only after
  you confirm. Broken links are marked so you can review or repair them.
- **Sync, smarter.** Sync only sends what changed (and any deletions), not the
  whole library every time. A note changed on one device simply takes that
  change, and changes to different lines of a note on two devices combine. If
  two devices change the same lines, the note keeps this device's version
  until you choose, and the conflict
  shows up in Sync History with Use Local / Use Remote / Use Merged buttons.
  Below the list, **Selected conflict, both versions** (`Alt+V`) shows this
  device's version, the other device's, each line that differs marked as
  removed or added, and what Use Merged keeps, so you can read both before
  you choose.
  To share your encrypted library with a second device, open
  **Sync > Sync Settings...** and press its Pair Device button: it exports a
  short code you enter on the other device, then unlock there with the same
  passphrase. **Sync > Auto Sync...** lets you set an automatic interval (off by default), and the Status Center shows how
  many new changes are waiting on the server. An automatic sync that changed
  nothing says nothing.
- **The results list stays still.** A capture from your browser, a sync, or
  an action refills the list without moving you: your cursor stays on the same
  beacon, with anything else you selected, and the details pane follows it.
  The number of results is said when you change the search, the sort or the
  destination, not every time the list refills. If a sync removes the beacon
  you were on, you hear "... is no longer in the list." once, and you are on
  the beacon that took its place.
- **Publish a collection to a web page.** Select a collection in the sidebar,
  then **Tools > Publish Collection...** (Ctrl+Shift+W) to render it as a
  self-contained, read-only, accessible web page. You get a portable HTML file
  you can open, copy, or host anywhere, plus a localhost preview link behind a
  publish token. Nothing on the page can modify your library, and Unpublish
  removes the files. It is read-only by design -- there is no sign-in, no
  capture, and no write path back into QuillBeacon.

## Places in Scribe for Documents results

Scribe for Documents, a service from Pneuma Solutions, turns scanned and
badly made documents into accessible Word, HTML, EPUB, DAISY and more.
QuillBeacon keeps places in what Scribe made: a heading in a Word or HTML
result, or its start. A Scribe place remembers the Scribe document, so if
the file is ever gone, Beacon can download it again from your Scribe
account. This part of QuillBeacon is Powered by Scribe for Documents.

### Where it is

| Where | What is there |
|---|---|
| **Scribe Documents**, in the Destinations list | Every place in a Scribe result |
| **Tools > Scribe for Documents** | Add Documents in My Scribe Account as Places, then Conversions on This Computer, Documents in My Scribe Account, Scribe Status, Repeat Last Scribe Message and Scribe for Documents Options |
| QUILL's Conversions on This Computer, **Next Steps...** | **Save a Beacon Place...**, for a Word or HTML result |

### Saving a place from QUILL

1. In QUILL, open Window, Conversions on This Computer, and choose a job that made
   Word or accessible HTML.
2. Press **Next Steps...** and choose **Save a Beacon Place...** (when the job
   made both, it says which: **Save a Beacon Place (Word)...**).
3. A list opens, **Save a Beacon Place**, with "The start of the document"
   first and then each heading, its words first and its level after, such
   as "Methods, heading level 2". A heading that appears twice says which it
   is: "Results, heading level 2, second".
4. Arrow to the place and press Enter. QUILL says once, for example, "Saved
   a Beacon place: Notes, at Methods."
5. In QuillBeacon, choose **Scribe Documents** in the Destinations list. The
   place is there, named "Notes, Methods". If QuillBeacon was already open,
   it appears the next time the list is read, without a word.

### Your whole Scribe library as places

**Tools > Scribe for Documents > Add Documents in My Scribe Account as Places**
(Alt+Shift+F6) reads the list of documents in your Scribe account and makes
a place for each one that is not a place yet. It uses the network, only when
you choose it. If it takes more than a second you hear "Reading your Scribe
documents...", and then one sentence: "Added 5 Scribe documents as places;
2 were already there." If the Scribe Documents list is showing, it updates
without a word, and you stay on the same place.

A document you have downloaded before points at its file. One you never
downloaded is a place with no file yet.

### Opening a place whose file is gone

Press Enter on a Scribe place as on any other.

- If the file was downloaded again since, the place follows it and opens.
- Otherwise QuillBeacon checks your Scribe account first. If that takes
  more than a second you hear "Checking your Scribe account...".
- **Still in your account:** a question, **Download Again from Scribe for
  Documents**: "Notes is no longer on this computer. Download it again from
  Documents in My Scribe Account? Nothing is uploaded and no pages are used." **Yes**
  is the default. It opens the Convert dialog for the document already in
  your account, which says "No file is sent" and has a **Convert** button.
  When the download is done, open the place again.
- **No longer in your account:** you hear "Notes is no longer on this
  computer or in your Scribe account. Delete removes the place."
- **Not signed in:** you hear how to sign in, and nothing is asked.
- If you have moved on by the time the answer comes, you hear "Notes can be
  downloaded again. Press Enter on it to choose." instead of a question.

The first time you use a Scribe command, your browser opens at Scribe's
own sign-in page, and you hear "Your browser is open at Scribe for
Documents. Sign in there, then come back to QuillBeacon." Sign in, come back, and
press **Continue**. One sign-in covers every QUILL app on this computer, and
QuillBeacon never sees your Scribe password. You use your own Scribe account and
pay Scribe for your own pages; a new account has 100 free pages.

### Keys

| Command | Menu | Key |
|---|---|---|
| Add Documents in My Scribe Account as Places | Tools > Scribe for Documents | **Alt+Shift+F6** |
| Conversions on This Computer | Tools > Scribe for Documents | **Alt+Shift+F7** |
| Documents in My Scribe Account | Tools > Scribe for Documents | **Alt+Shift+F8** |
| Scribe Status | Tools > Scribe for Documents | **Alt+Shift+F9** |
| Repeat Last Scribe Message | Tools > Scribe for Documents | **Alt+Shift+F10** |
| Scribe for Documents Options | Tools > Scribe for Documents | **Alt+Shift+F11** |

The same rows are in the Command Palette.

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
| Any Scribe window | F1 | What the window is for, then the control you are on |

These keys are the same in Quill Media Player, Quill Converter, QUILL
Studio, QUILL Cast, Quill Beacon and QUILL Social. QUILL and QUILL Lite are
different: there Alt+Shift with F6 to F11 are editing commands, and the
Scribe commands have no key until you give them one in the Keymap Editor.

### When something goes wrong

When something goes wrong, you hear one sentence that names Scribe for
Documents and the file, and usually Scribe's own reason. QuillBeacon adds a code,
such as QUILL-SCRIBE-PAGES, which you never hear. It is in the Details box in
Conversions on This Computer and in **Copy Details**, for when you ask for help.

| Code | What you hear | What to do |
|---|---|---|
| QUILL-SCRIBE-SIGNIN | "Your Scribe for Documents sign-in has ended. Conversions are paused until you sign in again." | In Conversions on This Computer, press **Sign In...** on the job. It carries on when you are signed in. |
| QUILL-SCRIBE-SIGNIN-LOCAL | That no port could be opened to receive the sign-in, or that the browser could not be opened | Allow QUILL apps in your security software, then **Try Again**. Or press **Copy Sign-in Link** and paste it into any browser. |
| QUILL-SCRIBE-PAGES | "Scribe for Documents could not convert Notes.pdf:", Scribe's message, then "Use Buy Pages in the Conversions on This Computer window, then Retry." | Press **Buy Pages**, buy pages in your browser, then **Retry**. Without pages, Scribe still makes a free preview of the first two pages. |
| QUILL-SCRIBE-PASSWORD | "Notes.pdf needs its password. Open the Conversions on This Computer window to enter it." | Press **Enter Password...** on the job. After three wrong tries, press **Retry** for three more. |
| QUILL-SCRIBE-BUSY | "Scribe for Documents asked QuillBeacon to slow down; trying again in a minute." | Nothing. QuillBeacon waits a minute and carries on. |
| QUILL-SCRIBE-NOTDOC | "Scribe for Documents cannot convert Data.xml: it takes PDF, pictures, Office, OpenDocument, text, EPUB and MOBI files, not web pages." | Save the file as Word or PDF and send that. |
| QUILL-SCRIBE-TOOBIG | "Video.pdf is 612 MB. Scribe for Documents takes files up to 500 MB." | Split the document, or save a copy with smaller pictures. Nothing was sent. |
| QUILL-SCRIBE-GONE | Scribe's reason; the row says "No longer in your Scribe account" | Press **Remove from List**, and convert the file again if you need it. |
| QUILL-SCRIBE-OFFLINE | "Reconnecting to Scribe for Documents; your conversion is still running there." | Nothing, usually. QuillBeacon reconnects by itself without uploading again, and says nothing when it is back. |
| QUILL-SCRIBE-SAVE | That the download folder is not writable or could not be made | Free some space or choose another **Download folder** in Options, then **Retry**. No more pages are used. |
| QUILL-SCRIBE-OFF | "Scribe for Documents is disabled in Safe Mode." | Start QuillBeacon normally. Nothing was queued. |
| QUILL-SCRIBE-FAILED | "Scribe for Documents could not convert Notes.pdf:" and Scribe's reason | Press **Retry**. If it fails again, press **Copy Details** and send that to support. |

### Questions people ask

**Does QuillBeacon send anything without asking?** No. Every upload needs **Send
and Convert** in the Convert dialog, which first says exactly what will be
sent and where. There is no "don't ask again".

**Will a second format cost more pages?** No. Pages are charged once for each
document. Use **Download Formats...** in Documents in My Scribe Account for another
format of a document already in your account.

**Can I use QuillBeacon and QUILL at the same time?** Yes. Every QUILL app on this
computer shares one sign-in, one queue and one Options window. Only one
sends at a time, and only the app running the job speaks; the others show
the same rows quietly. If another QUILL app is running the job, the result
sentence ends "Open it from the Conversions on This Computer window."

**Can I stop a conversion?** Scribe cannot be stopped once it starts.
**Cancel Waiting** stops QuillBeacon waiting and downloading, and says so.

**What happens if I close QuillBeacon during a conversion?** Nothing is lost. The
next QUILL app to start downloads what was made and tells you once.

**Where is the privacy information?** In Scribe for Documents Options, under
**Powered by Scribe for Documents**, and in the QUILL user guide's Scribe for
Documents chapter: where documents go, how long they are kept, and how to
delete them.

**Does a Scribe place go to the web?** No more than any other place: it
lives in QuillBeacon's own library on this computer. Only Add Documents in My Scribe
Account as Places and Download Again reach Scribe, and only when you
choose them.

### F1 in the Scribe windows

| Window | What F1 tells you |
|---|---|
| Convert with Scribe for Documents | What is sent and where, the formats, the settings, and the pages it uses |
| Conversions on This Computer | The jobs, their stages, and every command on a job |
| Documents in My Scribe Account | Your documents and the Trash, and what each button does |
| Scribe for Documents Options | The family's one set of Scribe choices |
| Sign In to Scribe for Documents | Signing in on Scribe's own page, in your browser |
| Password for Notes.pdf | A PDF's password, used once and never saved |
| Download Again from Scribe for Documents | Getting a place's file again from your Scribe account; nothing is uploaded |


## Keys and menus you will use most

Every command in QuillBeacon is on a menu, so you can always find it by
walking the menu bar with Alt and the arrow keys. Those that have a key show
it beside their name. The ones most people use:

- **Finding things.** **View > Search** (Ctrl+F) puts you in the search box;
  type words or the search grammar, such as `tag:research type:episode`, and
  press Down to move into the results. **View > Build Search...**
  (Ctrl+Shift+F) builds the same kind of query from fields instead.
- **Saving and opening.** **File > New Bookmark** (Ctrl+N) saves a new place;
  **Edit > Open** (Enter) opens the selected one; **Edit > Trash** (Delete)
  moves it to the Trash and **Edit > Restore** (Shift+Delete) brings it back.
  **Edit > Undo** (Ctrl+Z) reverses the last change, a whole bulk action at a
  time.
- **Getting your bearings.** **View > Where Am I?** (Ctrl+F1) says where you
  are; **View > Next Pane** (F6) moves between the sidebar, the results and
  the details; F1 on its own explains the window and the control you are on.
- **Everything else.** **View > Command Palette** (Ctrl+Shift+P) lists most
  commands by name, with their keys: type part of one, such as `export`, and press Enter.

Example: to find the podcast episodes you tagged for research and keep that
search, press Ctrl+F, type `type:episode tag:research`, press Enter, then
Ctrl+Shift+G and give the Smart Collection a name. It appears in the sidebar
and stays current as your library changes.

## Every menu command has a key

Since 2026-10-17 every command on QuillBeacon's menus has a key of its own,
shown beside its name, so a screen reader reads it as you arrow through the
menu. Before that, sixteen commands -- among them Find Duplicates, the Trail
Editor and the whole Sync menu -- could only be reached by walking the menus.
Every command also has its own letter in its menu, so you can reach it one key
at a time with nothing held down: press Alt, the menu's letter, then the
command's letter. No two commands in one menu share a letter.

The keys that were added, by menu:

- **Edit > Find Duplicates** (Ctrl+Alt+D) lists saved items that point at the
  same place.
- **View > Accessibility Settings...** (Ctrl+Shift+Comma) sits beside
  **View > Preferences...** (Ctrl+Comma).
- **Media > Play in External Player** (Ctrl+Alt+P) hands the selected episode
  or station to VLC, mpv or your system player.
- **Media > Add Radio Station...** (Ctrl+Alt+R) and
  **Media > Add Radio Program...** (Ctrl+Alt+G).
- **Tools > Trail Editor...** (Ctrl+Alt+T).
- **Tools > Smart Collections Manager...** (Ctrl+Alt+Shift+G): the same
  letter as saving a search as a Smart Collection (Ctrl+Shift+G), with Alt
  added.
- **Tools > Revalidate Health...** (Ctrl+Alt+H), and
  **Tools > Review Location Repair...** (Ctrl+Alt+Shift+H) for what the
  recheck found broken.
- **Tools > External Player...** (Ctrl+Alt+Shift+X) chooses the player.
- **Tools > Status Center...** (Ctrl+Alt+I).
- **Tools > Scribe for Documents** (2026-11-21), on Alt+Shift with F6 to F11:
  Add Documents in My Scribe Account as Places, Conversions on This Computer, Documents in My Scribe
  Account, Scribe Status, Repeat Last Scribe Message and Scribe for
  Documents Options. See [Places in Scribe for Documents
  results](#places-in-scribe-for-documents-results).
- **The Sync menu is F9.** **Sync > Sync Now** (F9), **Sync > Sync Settings...**
  (Ctrl+F9), **Sync > Sync History...** (Shift+F9) and **Sync > Auto Sync...**
  (Ctrl+Shift+F9).
- **Help > What's New** (Ctrl+Shift+F1) opens QuillBeacon's changelog in your
  browser, on the same key as every other QuillVille app.
- **Help > About** (Alt+F1).

Some access letters moved so that no two commands in one menu share one.
In the Edit menu: **Archive** is now H, **Bulk Trash Selected** S,
**Bulk Archive Selected** V, **Bulk Restore Selected** E,
**Bulk Toggle Favorite** L, **Bulk Remove Tag...** M,
**Bulk Add to Collection...** I and **Find Duplicates** P. In the View menu:
**Save Search as Smart Collection...** is M and **Command Palette** is L. In the
Media menu: **Play in External Player** is X, **Add Radio Station...** T and
**Add Radio Program...** G. In the Tools menu: **Smart Collections Manager...**
is M and **Publish Collection...** L.

Example: to sync now without a chord, press Alt+S, then N. To do it with one
key, press F9. When it finishes you hear "Synced. Pushed 3, pulled 1." (with
your own numbers), and a count of any conflicts waiting in Sync History. To
find duplicates, press Alt+E, then P, or Ctrl+Alt+D: you hear how many groups
of duplicates there are, and a window lists them.

Limits: the keys cannot be changed yet. Several new keys hold Ctrl and Alt
together; on keyboard layouts where the right Alt key types accented letters,
such a key may run its command instead of typing the letter while the search
box has focus, and the menus always work. The keys work in the main window,
not inside a dialog.

## AI, if you want it

The Assist menu has always had three helpers that run on your computer:
Suggest Tags, Suggest Relationships and Summarize Note. They still come first,
and they still call no AI service. Below them, after a separator, are the AI
commands every QuillVille app now shares. None of them sends anything until you
press it.

- **Assist > Choose Your AI...** (Ctrl+4) picks where the AI comes from:
  QUILL's free AI, your ChatGPT plan, GitHub Copilot, Codex or your own key.
  QuillBeacon signs in on its own, as QUILL Beacon, so signing in here does not
  sign in any other app, and the other way round.
- **Assist > Which AI Am I Using** (Ctrl+8) tells you which one is in use.
  Press it twice quickly to open Choose Your AI.
- **Assist > Ask...** (Ctrl+6) opens a conversation about what is in front of
  you. If you have typed a search, the search and the titles and notes of its
  results go with each message. If not, the selected beacon's title, note and
  tags go. Where your library lives, and the path of any file you saved, never
  go.
- **Assist > Describe a Saved Picture...** (Ctrl+F5) describes the selected
  beacon's picture: its newest picture attachment, or the screenshot or picture
  file the beacon itself points at. First Windows reads any words in the
  picture, on your computer. Then the picture and those words go to the AI in
  use, once. The first time you send a picture on a connection, QuillBeacon
  tells you which company it goes to and asks first, with No as the default.
  The description is read to you and shown in a window you can copy from, and
  then you are asked whether to add it to the beacon's note. No is the default
  there too. If you say Yes and change your mind, Ctrl+Z takes it back out.
- **Assist > Describe from Camera...** (Ctrl+Alt+C) reads what you hold up
  to the camera: a letter, a parcel label, a tin or a packet. Every time, before
  the camera turns on, QuillBeacon says which camera it will use and which
  company the picture goes to, and asks first, with No as the default. If your
  computer has more than one camera, you choose one the first time, and that
  one is used until you close QuillBeacon. When the camera comes on you hear
  "Camera on. Hold the page or package steady in front of the camera. Taking
  the picture in 3 seconds." Then you hear "Picture taken. The camera is off."
  with the camera shutter sound, if your sound scheme has one. The AI reads any
  words first, says what the thing is, and tells you if the picture was blurred,
  dark or cut off. The description is read to you and shown in a window with
  Copy and **Save the Picture...**. The picture is kept nowhere on your computer
  unless you press Save the Picture and choose where. A camera that does not
  start within 15 seconds, or starts but sends no picture within a few seconds
  more, is turned off again and you are told what happened; nothing is sent. In
  Safe Mode the camera never turns on.
- **Assist > Organize What I Saved...** (Ctrl+3) hands tidying up to the AI.
  Say what you want, such as "tag everything about knitting as crafts and put
  it in a Crafts collection". It searches your library the way the search box
  does, reads the items it finds, and can use Suggest Tags, which still runs on
  your computer. Every change it wants to make, adding or removing tags or
  moving a beacon into a collection, is shown to you as text first: the beacon,
  what it has now and what it will have after. Nothing changes until you press
  Apply, and Ctrl+Z takes each change back. It never deletes, trashes, archives,
  opens or publishes anything, and a file you saved is named as "a file on this
  computer", never by its path. This needs an AI that can run tasks, which
  today means GitHub Copilot or Codex; with any other AI the item says "(needs
  Copilot or Codex)" and offers to switch instead of sending anything.
- **Assist > Accounts and Usage > Use My ChatGPT Subscription...** (Alt+F5),
  **Assist > Accounts and Usage > Use My Own AI Key...** (Alt+F2), **Assist > Accounts and Usage > AI Usage...**
  (Ctrl+Alt+Shift+F2) and **Assist > Accounts and Usage > Privacy Agreement...**
  (Ctrl+Alt+Shift+K) work the same way they do in the other apps.

At the bottom of the results pane, after Details, there is a line that says
which AI is in use, such as "AI: ChatGPT plan". Tab to it whenever you want to
check, and press Enter there to open Choose Your AI.

Example: you saved a screenshot of a concert flyer and attached it to a
beacon. Select the beacon and press Ctrl+F5. You hear "Reading the picture on
this computer," then the description, with the band, the date and the price.
Then QuillBeacon asks "Add this to the beacon's note?" Press Y and the
description is in the note, so a search for the band's name finds it later.

Limits: not every AI can see pictures. If yours cannot, Describe a Saved
Picture says which ones can and offers to switch with one key. If you say no,
nothing is sent, and you get the words Windows read in the picture instead. If
Windows OCR is not on your computer, the picture still goes, just without them.
Nothing in QuillBeacon's AI runs on a timer, and Safe Mode turns all of it off.

## Getting started

1. Open QuillBeacon. Your library lives on this machine by default.
2. To capture from your browser, install the QuillBeacon extension, then in
   the app choose **Tools > Capture Bridge...** (Ctrl+Shift+B), and copy the
   token into the extension's Options.
3. To sync across machines, open **Sync > Sync Settings...**, enter your
   email, and follow
   the magic-link sign-in. Point sync at a shared folder, or use the hosted
   service when it is available.

For the technical design and the order in which apps will gain sync, see
`Docs/PLAN-quillsync-integration.md`. This document is the user's view; that
one is the builder's view.