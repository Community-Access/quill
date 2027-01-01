# QuillSync and QuillBeacon

QuillSync keeps your QuillBeacon library the same on your own computers. This guide
sets it up, step by step. It also covers places in Scribe for Documents files, and
what each AI command sends.

For everything else, see the [QuillBeacon User Guide](userguide.html).

## What syncs, and what does not

Your bookmarks sync, with their notes, tags and the collections they are in. These
stay on the computer where you made them: trails, smart collections, routing rules,
attachments, and a collection with nothing in it. Other QUILL apps are not part of
this sync.

Sync is off until you turn it on. Before anything leaves your computer, it is
encrypted with a passphrase only you know. **If you forget the passphrase, nobody can
recover it**, so keep it somewhere safe.

## Set up the first computer

Use a folder that another service already copies between your computers, such as
OneDrive, Dropbox or iCloud Drive.

1. Choose **Sync > Sync Settings...** (Ctrl+F9).
2. Under **Transport**, choose **Folder**.
3. In **Folder path**, type the folder, or choose **Browse...**.
4. Type a **Passphrase**.
5. Choose **Set Up / Re-key**, and type the passphrase again when you are asked.
6. Choose **Sync Now**. When it finishes, you should hear how many changes were sent
   and fetched.

## Add another computer

On the first computer:

1. Open **Sync Settings** and choose **Pair Device...**.
2. Choose **Yes** to export the pairing code.
3. Copy the code, and take it to the other computer. It is not your passphrase.

On the other computer:

1. Open **Sync Settings**, and choose **Folder** and the same folder.
2. Choose **Pair Device...**, then **No** to import a code.
3. Paste the code. Importing replaces any vault already on that computer, so you are
   asked first.
4. Type the same passphrase as on the first computer, and choose **Unlock**.
5. Choose **Sync Now**.

## Sync day to day

- **Sync > Sync Now** (F9) sends and fetches changes. You hear, for example,
  "Synced. Pushed 3, pulled 1."
- **Sync > Auto Sync...** (Ctrl+Shift+F9) syncs every 5, 15 or 30 minutes, or every
  hour. It is off at first. An automatic sync that changes nothing says nothing.
- **Unlock the vault each time you start QuillBeacon.** The passphrase is kept only
  until you close it. Type it in Sync Settings and choose **Unlock**.

Only what changed is sent. If you trash a bookmark on one computer, it goes to the
Trash on the others, where you can restore it. Your place in the bookmark list does
not move when a sync brings something new.

Example: to sync without a shortcut, press Alt+S, then N.

## When two computers changed the same note

If the changes are on different lines, they are combined. If they are on the same
lines, this computer's version stays until you choose.

1. Choose **Sync > Sync History...** (Shift+F9).
2. Select the conflict in the list.
3. Press **Alt+V** for **Selected conflict, both versions**. It shows each version,
   each line that differs, and what a merge would keep.
4. Choose **Use Local**, **Use Remote** or **Use Merged**.

## Go back to an earlier library

QuillBeacon keeps a copy of your library before every sync. **Sync > Sync
History...** lists them, such as "Today at 2:05 PM, before a sync, 1.2 MB". Choose
one and roll back. Your library as it was a moment before is kept too, so you can
undo a rollback. If a rollback cannot be done, nothing changes and you are told.

## Syncing through a server

**Hosted server**, in Sync Settings, is for a QuillSync server you run or have been
given the address of. No public server is offered yet, so most people should use a
folder.

1. Choose **Hosted server**, and type the **Server URL** and a **Device name**.
2. Type your **Email** and choose **Send sign-in link**. There is no password.
3. Open the email, and copy the link.
4. Paste it in **Sign-in link or token** and choose **Verify**.
5. Set up or unlock the vault, as for a folder, and choose **Sync Now**.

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
| Any Scribe window | F1 | The control you are on, then what the window is for |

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

## AI, if you want it

The Assist menu starts with three helpers that run on your computer and call no
AI service: Suggest Tags, Suggest Relationships and Summarize Note. The AI
commands are below them. None of them sends anything until you choose it.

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
  computer", never by its path. This needs an AI that can run tasks, such as
  My ChatGPT plan, GitHub Copilot or Codex; with any other AI the item says
  "(needs an AI that runs tasks)" and offers to switch instead of sending anything.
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
