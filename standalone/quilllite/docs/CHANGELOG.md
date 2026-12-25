# QUILL Lite changelog

## 1.1.2 — current published release (temporary Weather release hold)

- **Agent Activity, and Answer Waiting Request.** Agent Activity (Alt+Shift+7, or the Activity button in a task window) shows the current AI task as an outline, one sentence a row, and a second list of every approval and question the task asked. Enter opens one that is waiting, an answered one stays in its place, and the list never reorders. Open as Document turns the outline into a document with a heading for each turn. Answer Waiting Request (Alt+Shift+3) goes from any window to the oldest request a task is waiting on, and pressed again returns you to the exact place you were. It never answers for you.

- **Allowed for This Task.** In Do a Document Task and Do a Project Task, Allowed for This Task... (Alt+K) lists what you allowed with Allow for this task, one row to each kind of step with the time you allowed it. Remove, or Delete in the list, takes one back and Remove All takes them all. A removal counts from the next step, and the window says so. In a project task it also lists the project's permission rules that apply, for reading only.

- **Permission rules as one document.** In Commands Allowed in This Project, Edit as Text... (Alt+T) opens every rule for the project as lines of text: an action, what it applies to, and an effect, such as `run pytest allow` or `run docker * deny`. The effect is allow, ask or deny, and the last line that matches wins. Save checks every line and names any that is not a rule by its line number. A deny line refuses a command or a tool without asking you. Always allow this command here now says which rule it added, and the allowed commands you already had carried over as rules that mean the same.

- **What Shapes the AI.** A new read-only window (Alt+Shift+4, in Tools > AI) lists everything that changes what the AI does: the AI in use, your saved prompts, and for an open project its agent instruction files, engine tools and commands that run without asking. A second list, kept apart, says what the current task's latest turn was actually sent, so a file that exists and was not sent is easy to spot. Edit in Your Editor opens a row's file as a document and Show in Folder finds it. The window changes nothing. Every task window has a Loaded button (Alt+D) that opens it on that task.

- **Queue a message, or steer a running task.** In Do a Document Task and Do a Project Task, Enter during a running turn now queues your message and says "Queued."; it is sent when the turn ends. Queued messages (Alt+Q) lists what is waiting: Enter sends one now, F2 edits it, Delete removes it. Ctrl+Shift+Enter, or Steer (Alt+E), adds what you typed to the running turn without stopping it: the step in hand finishes, the AI reads your note, and you hear "Steering taken in." A note the turn ended before reading comes back to the instruction field, and a steered note never answers an approval question. An AI that cannot be steered queues the message and says so once.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while QUILL Lite is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Preferences, or in Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart QUILL Lite. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and QUILL Lite cannot reach it, Notifications says so once, and QUILL Lite still never starts a second voice over your screen reader.

QUILL Lite remains at its published version while Quill Weather 3.0.0 is built.
The 2.0.0 changes below are in development and are not part of this release.

## 2.0.0

### AI conversations: long answers, links, asides, search and second opinions (2026-12-25)

- **A long AI reply is no longer read out in full when it arrives.** In the AI Conversation window, a reply of more than about 60 words is announced by its first sentence and its length, for example "The migration ran cleanly. And 412 more words." The whole reply stays in the conversation, **Alt+1** still reads all of it, and a short reply is read aloud as before. An answer put at the cursor or on the clipboard follows the same rule. There is no setting.
- **Read in QUILL Lite.** A new button in the AI Conversation window (**Alt+R**) opens the whole conversation as a read-only document with a heading for each message, the cursor on the newest one. Heading navigation, Find, bookmarks, braille and Read Aloud work there. **Escape** in that document goes back to the conversation.
- **Code blocks say what they are.** Wherever an AI answer is spoken, a block of code is said as, for example, "Code block, Python, 14 lines" instead of "code block".
- **The Messages list reads whole messages.** Each row is now the whole message as words, so arrowing through the list reads each one; **Hear First Sentence** (**Alt+F**) says only how a message begins and how much more there is.
- **Links and Files in a reply.** **Links and Files...** (**Alt+K**) in the AI Conversation window lists every file path and web link the AI's replies named, with **Open**, **Open Folder** and **Copy**. Open always asks first and never runs anything: a document opens in QUILL Lite to read, a folder in File Explorer, a web link in your browser. Programs, scripts and shortcuts are never opened, and you hear why. Each item is checked again at the moment you press the button, a network path is not contacted until you ask, and a link to this computer or a private network is refused.
- **Ask Aside: a question that is not recorded.** **Ask Aside...** (**Alt+A**) in the AI Conversation window asks a side question about the conversation, such as "what was the second option again?". It is sent with the conversation so far, and the answer is shown in its own window. Neither the question nor the answer is added to the conversation, its transcript or the saved conversation, and an aside cannot change anything. **Escape** stops a question that is still being answered. Asides are listed in that window until the conversation window closes. (#2534)
- **Find in saved conversations.** **Find in Saved Conversations...** (**Alt+F**) in the AI Conversation window searches the text of every saved conversation, on every branch, for the words you remember. Each result is a sentence, for example "Build, yesterday 10:42, AI: ...the database migration ran...", and **Enter** opens that conversation on that message. The search runs in the background, says how far it has got every ten seconds, and stops on **Escape**. Results are kept for ten minutes. Nothing is sent anywhere. (#2535)

### Your text stays where you put it (2026-12-24)

- **Replace uses the match you are on.** In a regular-expression search,
  **Replace** now fills in groups such as `\1` from the match it replaces, the
  way **Replace All** already did. It also checks the match where it stands in
  the document, so a search that depends on the text before or after it, or on
  whole words, replaces exactly what Find Next found. A replacement that names
  a group the search does not have changes nothing and says so.
- **Emoji no longer shift what a command acts on.** After an emoji, Find,
  Replace, Delete, Select Word, Line and Paragraph, Expand Selection, Describe
  Character, bookmarks, the line commands, comment and list markers, heading
  levels, Enter in a list, case changes, the Snippets list, table moves and
  table edits all land where the cursor is. Before, each emoji earlier in the
  document moved them one character to the left, and Delete could remove half
  of an emoji.
- **Folded sections stay folded.** A fold now follows its section when you add
  or remove text above it or edit inside it. If you delete a folded section,
  the section that takes its place is not folded by mistake. Renaming the
  heading unfolds the section.
- **Line commands change only the lines they name.** Move Line Up and Down,
  Duplicate, Join, the Delete Line commands, Comment and the Markdown list
  marker used to rewrite the whole document to change one line. They now write
  only what changed, so Undo puts the cursor back on the line, and Uncomment
  counts the lines it changed correctly.
- **Reloading a file an AI task changed keeps its encoding.** The file keeps
  its encoding, its byte order mark and its line endings. Before, a UTF-8 file
  with a byte order mark gained a stray character at the top, and a
  Windows-1252 or UTF-16 file was not reloaded at all.
- **The clipboard collector puts each copy at the end.** In a document that
  holds emoji, a new copy could land inside the previous one. The collector
  also skips a copy that a password manager marked private, collects the first
  copy after you turn it on again even if it matches the last one, and tells
  you if a copy could not be added.

### AI answers, conversations and RTF files (2026-12-25)

- **An answer goes back to the document you asked from.** With **Put the
  answer in** set to **My document, at the cursor**, an answer that arrived
  after you opened another file in the window used to be put into whatever was in front. It now opens in
  the AI Result window instead and QUILL Lite says why. **Replace My Selection** and
  **Review Changes** check the document again when you press them.
- **A reply stays with its conversation.** Pressing **New Conversation**, or
  opening a saved conversation, while a reply was on its way used to add that
  reply to the new conversation. It is now saved with the conversation it
  answers, and QUILL Lite says so in one sentence. A reply that arrives after you
  close the window is read aloud once, as before, and is now saved as well.
- **Arrowing through the Model list changes nothing.** In Choose Your AI and
  in the ChatGPT account window, each arrow used to save the model and
  rebuild the AI menus. Your choice is now saved when you leave the list or
  close the window.
- **Signing in survives a dropped connection.** While you type the sign-in
  code on another device, one failed check used to end the sign-in. QUILL Lite now
  tries again, and gives up only after several failures in a row.
- **The AI menu opens faster.** It reads your sign-ins once each time it is
  built, not once for every row.
- **Opening a damaged RTF file no longer freezes.** A file with many
  unfinished links could keep QUILL Lite busy for a long time. It now opens
  promptly, and the unfinished links stay as ordinary text.
- **The formatting at the cursor is the right one.** In a Markdown document
  with more than one line, the formatting QUILL Lite reported could belong to a
  character further along the line. It is now the character before the
  cursor, and at the start of a heading it says heading.
- **Indent, Outdent and Toggle Comment keep to the document's lines.** A line
  that held a page break character or a Unicode line separator was treated as
  two lines, so the indent or comment mark was written into the middle of it.
- **The dictation commands list shows the vertical bar.** The rows for
  "vertical bar" and "pipe symbol" showed a stray mark in place of the bar.

### WordPress, Forms and GitHub are not in QUILL Lite (2026-12-25)

- **QUILL Lite 2.0.0 has no WordPress, Forms or GitHub features.** Test
  builds of 2.0.0 had a WordPress menu and Workbench, forms and form
  payments, and a GitHub Workbench. All of them were taken out on 2026-12-03,
  before release, so QUILL Lite stays a small editor. They are in QUILL.
- **Entries below that describe them are history.** This list keeps what
  each test build changed, so entries dated before 2026-12-03 still name
  WordPress, Forms and GitHub menus, keys and windows. None of those is in
  QUILL Lite now. The counts of feature areas in those entries are also from
  their day: QUILL Lite has 23 areas now.
- **The WordPress and Forms manual is no longer included,** as the GitHub
  Guide already was not. Installing over an earlier version removes its
  pages. Both guides are part of QUILL, and ship with it.
- **What's New no longer mentions WordPress or forms.**
- **Unchanged:** GitHub Copilot is still one of the choices in **Choose Your
  AI** (**Ctrl+4**). That is a sign-in for AI only.

### Printing, the Keyboard Manager and files changed by another program (2026-12-25)

- **Page Setup's margins are the margins on paper.** A plain text or Markdown
  document printed about 13 mm from every edge, whatever Page Setup said. It
  now prints inside the margins you set, which are the ones Print Preview
  reads out. The page number is in the same place on every page.
- **Plain text prints at the size of your font.** On a high-resolution
  printer it could come out far smaller than the size you chose.
- **A word wider than the page stays on the page.** A long web address, for
  example, now carries on to the next line instead of running off the edge.
- **Print Preview counts a rich text document's real pages.** It said one
  page for every rich text document. It also said "No printer is available"
  on computers that have one; it now says that only when there is none.
- **Keyboard Manager: Escape and Tab leave Record a Key.** While Record a Key
  was on, Escape closed the whole Keyboard Manager and threw away every key
  you had changed, and Tab moved on with recording still on. Now Escape turns
  recording off, keeps the window and your changes, and says "Recording off.
  No key was changed." Tab turns recording off, moves to the next control and
  says "Recording off." Press Escape again to close the window.
- **The default document folder's Choose button starts in Documents** when
  the box is empty, not in whatever folder QUILL Lite was started from.
- **A file changed by another program: large files no longer freeze the
  window.** Checking and reloading a large file, a Word document or a file on
  a network share now happens in the background. If you type while it is
  being read, your text is kept and QUILL Lite asks you about the change.
  After a reload, QUILL Lite no longer asks again about a change it has
  already loaded.
- **Check for Updates answers even if you closed the document you asked
  from.** The answer appears over the document you are in now.
- **Opening files from Explorer while QUILL Lite is busy:** one file that
  cannot be opened no longer stops the files sent after it.
- **Select and Mark commands are quicker in long documents**, and so are
  Next and Previous Misspelling.

### F1 help and window IDs (2026-12-23 and 2026-12-24)

- **F1 help is checked on check boxes, radio buttons and page tabs too.** Every
  one of them already had help of its own, so what you hear does not change;
  a new control without help can no longer slip through. F1 reads the help for
  the control you are on first, then what the window is for.
- **Rebuilt menus give their window IDs back.** Earlier builds could run out of window IDs during a long session and show "Out of window IDs".

### The GitHub Guide is no longer included (2026-12-23)

- QUILL Lite has no GitHub features, so it no longer ships the GitHub Guide.
  The guide's pages, its one-book copy and the **QUILL Lite GitHub Guide**
  shortcut in the Start menu are gone, and the user guide's contents page no
  longer lists its chapters. Installing over an earlier version removes the
  old shortcut and pages. The GitHub Guide is part of QUILL, and ships with it.

### Find speakers: a more accurate model, and who talked how long (2026-12-16)

- **A new speaker model.** Find speakers now uses NVIDIA's Nemotron-3
  speaker model, an optional download of about 121 MB in **Speech Models**.
  Where QUILL Lite does not already have onnxruntime, the library that runs it,
  about 17 MB more comes with it; the confirmation names both sources and
  licences before anything downloads. In QUILL's tests it gave 94 percent of
  turns to the right speaker with two voices and 93 percent with three or
  four, up from 88, 70 and 73. On an 80-minute podcast with two hosts it
  found two speakers; the earlier test-build models found six.
- **A change of speaker lands where it was said.** The model works out who
  is talking every 10 milliseconds, before the words are written, so a new
  speaker starts a new paragraph at the right word, even in the middle of a
  sentence. A quick "yes" from the other person is kept as theirs.
- **Faster.** About 3 minutes for an hour of recording on the test computer,
  down from about 7. Progress says **Finding speakers**, then
  **Transcribing**. Stop works in both.
- **Your count is kept.** Choose 2 to 8 in **How many speakers** and it
  never finds more voices than that.
- **A copy from a test build can be removed.** The earlier speaker models,
  which only test builds used, are no longer used. If a test build
  downloaded them, **Speech Models** lists them as **Earlier speaker finding
  models**; choose **Remove** to free about 42 MB.
- **Speakers List (Ctrl+Shift+F)** in the transcript reader: every
  speaker with how long they talk, their share of the talking, their number
  of turns and when they were first heard. **Enter** goes to their next turn.
- **Where Am I (W)** now also says how long the turn you are on runs.
- **Cancel Download** stops the whole download, onnxruntime included. A
  download that is missing a part says which part, and is never called ready.

### Retry a note and navigate by keyboard (2026-12-16)

If a private inline note cannot be saved, your previous notes stay in place.
The Add or Edit dialog reopens with your draft so you can try again.
In Go To, use the arrow keys to choose a kind of destination, then press Tab
for the number or list. In Insert Special Character, pause in the search box
to hear the number of matches or that nothing matched.

### Progress: one window for long work in the background (2026-12-15)

- **Pause** (Alt+P) holds a job at its next safe break. **Resume** (Alt+E)
  continues from that point. Details and F1 explain what you can do.

- **Tools > Dictation > Progress...** (Ctrl+Shift+PageUp) replaces
  Transcriptions on This Computer: transcriptions and speech model downloads
  together, running first, then waiting in turn, then the last fifty finished,
  with Stop, Retry, Move Up, Move Down, Open Result, Open Folder, Copy Details
  and Forget. It opens by itself when work starts (a check box at its foot turns
  that off); **Minimize to Status Bar** (Alt+M) or Escape hides it while the work
  carries on.
- **A Progress cell** in the status bar says the work in one line while it runs;
  Enter on it brings the window back.
- **After an accessibility review**, focus stays on the job's row after Stop,
  Retry, Forget or Move; F1 answers in the window, titled "Progress - QUILL
  Lite"; an idle list says "Nothing is running in the background."; a moved
  job says where it now waits; hiding returns you to where you were; and the
  Progress cell hands focus to its neighbour before it leaves the status bar.
  Times are in whole words ("6 minutes left").
- **Help > Say Progress** (Ctrl+Shift+PageDown) speaks it in full words. QUILL,
  QUILL Transcribe and Quill Radio have it on the same key.

### Find speakers in a recording

Use **Shift+F5**, then **Alt+F** to label a conversation by who spoke
first. **Alt+H** lets you choose **Not sure** or 2 to 8 speakers. Find speakers starts off. This editor remembers your choice.

The speaker model is an optional download of about 121 MB in **Speech
Models**. The Progress window reports the speaker step before transcription. Labels
follow the phrases into timed cues. The words survive a failed speaker step.
Review the labels, especially with three or more voices.

### Choose the sections and format for a recording (2026-12-16)

Press **Shift+F5**, then **Alt+U** for **Output and Sections**.
Open your transcript in a new document or insert it at the cursor when
you open the result. A selection stays intact. Pick a format, use existing
chapters or find them on this computer, then choose the speaker labels
and times you want to read.

### Read by speaker or section (2026-12-16)

Moving between speakers and sections is faster in long transcripts.
If a saved transcript is unreadable, opening its notification gives you
one explanation. Your original stays untouched. **Open Result** opens a
copy of older jobs that have no saved destination.

Press **Alt+N** in a read-only transcript to explore the commands.
Use **S** to skip to a change of speaker or **Alt+S** to stay with one
person. Press **W** to ask where you are. **F2** renames a speaker.
**V** controls names and **T** chooses timestamps. **Alt+A** saves
every turn in your chosen format. Timed captions keep their times.

### Choose a service for each recording (2026-12-16)

- **Shift+F5**, then **Alt+V**, opens **Set Up Cloud Transcription**.
  You can also reach it from AI > Accounts and Usage or Progress > Settings.
- Connect Google Gemini Transcribe 1, OpenAI gpt-transcribe or Microsoft
  Azure Fast Transcription and MAI-Transcribe-2 with your own key. Test
  asks before sending three seconds of generated silence. Safe Mode blocks
  cloud setup and transcription.
- **Try the First Minute** uses a local model only. Cloud setup keeps
  focus on an available control during Test and after Remove.
- A local model remains the default. Review the cost estimate, company and
  privacy details before sending each recording. No is selected by default.
  Retry asks again. Keys stay in the system's secure store.
- Google and Microsoft can supply speaker labels. With OpenAI, Find
  speakers runs locally. Which AI Am I Using names the current or last
  recording engine.

### OpenAI on your own key uses gpt-6-luna (2026-12-15)

OpenAI shuts down gpt-4o, gpt-4o-mini, gpt-4.1 and gpt-4.1-mini on 14 January
2027 and names **gpt-6-luna** as the replacement for all four. With your own
OpenAI key and no model chosen, QUILL Lite now asks for gpt-6-luna rather than
gpt-4o-mini; if you had chosen one of the four, it asks for gpt-6-luna in its
place, and the retiring models are no longer listed. Describing a picture with
OpenAI now names its length limit the way GPT-6 requires. QUILL has the same
change.

### Language in new Word files (2026-12-15)

When you save rich text as a new Word file, QUILL Lite carries over the
source Word document's language. Otherwise it uses the spell checker's
language, so a screen reader can choose the right voice.

### Spelling and document language in Preferences (2026-12-16)

Press **Ctrl+,** and then **Alt+L** to choose the language for spelling and
new Word files. Word files that already have a language keep it. You can
decline a dictionary download and still set the Word language. Safe Mode
blocks downloads. Use **Alt+A**, then **Tab** for **Reload automatically when
you have no unsaved edits**, which previously used **Alt+L**.

### Speech models: Parakeet Ultra, and three no longer offered (2026-12-15)

**Parakeet Ultra 0.6B** joins the speech models you can download (671 MB). It
is NVIDIA's Parakeet TDT 0.6B v3 trained further by Moondream, with fewer
mistakes than v3 in each of its 25 European languages (9.55 percent on average
on FLEURS against 11.62, Moondream's model card). It is now the suggestion for
Spanish, and for English on a computer with 8 GB and two cores.

**No longer offered for download:** Parakeet TDT 0.6B v3, Whisper medium and
Whisper large-v3. If you already have one, nothing breaks: it stays in your
list and works as before, and nothing is deleted (Remove in Speech Models gives
the space back: 670 MB, 946 MB and 1.8 GB). Why: Whisper large-v3-turbo is the
same model as large-v3 with a much smaller decoder and takes about half as
long; for English, Parakeet Unified makes fewer mistakes than any Whisper and
is about twenty times quicker than turbo; Parakeet Ultra covers Spanish and 23
other European languages; and turbo stays for every other language. Everything
still runs on your computer, with no account and no internet after the
download. The user guide's "Models no longer offered for download" has the
numbers and what to choose instead.

**Transcribe a Recording suggests by language.** For English, Parakeet Unified
comes first (an Open ASR average of 5.91 percent of words wrong against 6.34
for v3, and the fewest mistakes in our own test); for Spanish, Parakeet Ultra.
Nemotron's description now names the 28 languages NVIDIA rates ready to use,
and Whisper large-v3 names both its licences (MIT from OpenAI, Apache-2.0 on
its Hugging Face card).

### When your transcript or download is ready

While you work in the app, you hear the result once and can read it on a
braille display. In another program, you get a Windows notification. If
Windows cannot show it, the app speaks instead. Quiet Hours can hold a
background success for later. Failures always get through.

Open **Help > Notifications...** (**Alt+H, N**). A completed transcript opens
in a new document. A failed transcription or model download opens the exact
Progress row. Press **Shift+F9** for recent downloads, including earlier
sessions.

Press **Ctrl+,** for Preferences. Tab past **When a search misses** to reach
the two check boxes. QUILL uses the same names. Lite keeps a separate profile
and download history.

### Describe the screen, a window, the focused item or the clipboard picture (2026-12-09)

**Tools > AI > Describe** has your AI describe the whole screen, the window in
front, the item that has focus, or the picture on the clipboard: a one-sentence
summary spoken at once and the whole description in a window to read. Text on
the picture is read on this computer first, so a screen full of text is shown as
that text and the AI is asked only about the rest. It uses your own AI with the
usual picture question (No by default), and the captured picture is deleted once
the answer is back unless you press **Save the Picture**. **Say Clipboard** now says
when the clipboard holds a picture and points you here. QUILL has the same four
commands, and there they can also be keys that work from any program. The idea
comes from Kelly Ford's QuickDescribe.

### "No" to Save changes means no, even with Alt+F4 (2026-12-07)

Closing QUILL Lite with Alt+F4 and answering **No** to "Save changes?" kept a
hidden recovery copy of the text. The next start opened **Unsaved Work from
Last Time** and offered back the very text you had just chosen not to keep,
before the editor appeared, so the first keys you typed went to that window.
Closing a single document with Ctrl+W, and File > Exit, already discarded the
copy; closing the main window did not. Now it does. One case still keeps the
copy on purpose: when Windows closes QUILL Lite without asking, at sign-out or
shutdown, nobody answered for that work, so it is offered back next time.

In that same window, the read-only box after **What this would do** now has
that as its name. Its accessible name used to be its whole text, so a screen
reader read the description as the name and never said what the box was.

Reported by Kelly Ford.

### The editor has QUILL's two braille settings (2026-12-07)

QUILL's editor is built with no border and with system-edit emulation, the two
settings that put text in the first braille cell and show the selection with
dots 7 and 8. QUILL Lite built the same control without either. It now has
both. This has not yet been checked on a braille display in QUILL Lite, and it
does not fix the separate JAWS fault on Windows on ARM, which is being reported
to Freedom Scientific.

### A failed open or save says why, and offers the next step (2026-11-24)

A file that does not open and a save that does not work no longer show an
OK-only box with the error's raw text. The message says what did not happen,
why in plain words, and what was kept: "Nothing was opened", or "your text is
still open and unsaved", which a failed save never said before. Its first
button is the next step: **Retry**, **Choose Another File...** or **Save
As...**. A failed save now uses QUILL's words for a full disk, a read-only
folder and a character the encoding cannot hold. The technical text is behind
**Show Details**, which you can edit, and **Copy Details**, which copies it
and sends nothing.

### Find a person or organization in the GitHub Workbench (2026-11-27)

**Find a Person or Organization...** (`Ctrl+Alt+E`) in the GitHub Workbench
searches GitHub as you type and says, for each match, whether it is a person
or an organization, with the username, name, public repositories and
description. From a match you can list its repositories, keep it in **People >
Tracked Accounts**, mark a local favorite, follow a person, star a repository
or add it to a GitHub List. A favorite is a shortcut on this computer; a star
and a follow are public, and QUILL says what GitHub reports afterward.
Organizations open on GitHub to follow.

### The recovery window says how each copy differs from its file (2026-11-24)

Each row of the recovery window now says how the copy stands against the
file it came from: "1,200 words more than the saved file", "the same as the
saved file", or "the saved file is no longer there". **What this would do**
says that each document opens under its own name, unsaved, and that the file
on disk changes only when you save it. A copy that cannot be read says so in
words, without the error text (FUX-05).

### Recording transcriptions survive a restart (2026-11-25)

- **Ctrl+Shift+PageUp** opens **Transcriptions on This Computer**, a modeless
  list of queued, running, stopped, failed and finished recordings.
- Files chosen together retain one named set. QUILL Lite's local queue stays in
  its own data folder and resumes after restart; closing the app requeues the
  current job.
- Open a finished transcript, stop selected work, retry a failed or stopped job,
  or forget a finished row without deleting the saved transcript. The queue
  contains paths and non-secret choices, never transcript text or an API key.

### QUILL Lite starts sooner and reports native failures honestly (2026-11-24)

- **The first editor is ready sooner.** Audio output, optional stores,
  update checking, the screen-reader watchdog, prompt migration and resuming
  Scribe jobs now start after the first document window can answer. In five
  alternating clean-profile Windows runs, median startup from app import to
  the ready editor improved from 6.86 seconds to 5.11 seconds: 1.75 seconds
  sooner, or 25.5 percent.
- **The version is QUILL Lite's version.** Native launch and Windows file
  details now say 2.0.0 build 1, not QUILL 1.0.0.
- **A hard failure leaves useful evidence.** Python fault tracing starts with
  the process, so a native/Python stack reaches the launch log even if a
  top-level import fails. When a crash leaves no diagnostic message, the
  failure box says so instead of pretending an empty log has details.
- **Startup is timed without document content.** `quill.log` records only
  phase names and elapsed milliseconds, which helps a future start hang be
  matched to its log.

### Scribe for Documents: accurate time left (2026-11-24)

Scribe's time-remaining value is now read in the correct unit. Conversions on
This Computer and Scribe Status show a useful duration, refresh from Scribe's
stage and percent when the live channel is quiet, and clear the estimate once a
job stops converting. The latest progress line is written in plain words.

### Back to the sentence you left (2026-11-24)

- **The cursor follows its sentence.** Reopening a document puts the cursor
  back in the sentence you left, even if another program added or removed
  text above it. If that sentence was rewritten or deleted, the cursor goes to
  the start of the line it was on and QUILL Lite says so once, with the line
  number, when you arrive in the document, instead of landing somewhere else
  in silence. While a document has unsaved changes, its place stays the last
  one the file can confirm.
- **Closing with Alt+F4 kept nothing.** Closing QUILL Lite itself, rather than
  each document, and Windows signing you out, forgot where the cursor was in
  every open document. Both now keep it.
- **A sudden stop costs half a minute, not the session.** Where the cursor is
  is also written each time the recovery copy is kept, if it moved.
- **You land in the document you were in.** Reopening last session's
  documents used to leave the last one in front; now it is the one you were
  working in.

### F8 moves from one change to the next in every read-only diff (2026-11-24)

The differences of a file in a pull request, Compare Branches' Changed Files,
Compare Configuration and **File > WordPress > Compare with Site** now answer
`F8` and `Shift+F8`. The caret moves to where the next or previous change
starts, and QUILL Lite says which one of how many it is, such as "Change 2 of
4. Lines 10 to 15:". Compare Configuration now marks each line in words
("Added:", "Removed:") instead of a raw "+" and "-".

### An empty window says how to begin (2026-11-24)

With every document closed, or when nothing opened at startup, the window has
no control in it, so nothing has focus and a screen reader read only the
title. QUILL Lite now says once, as the window becomes empty, "No documents
open. New (Ctrl+N) starts one, or Open (Ctrl+O) opens a file.", with your
keys if you have changed them. It says nothing while QUILL Lite is closing
(FUX-09).

### Dictation Settings: hear the feedback choices before keeping them (2026-11-24)

Dictation Settings has a new button, **Hear Start, Phrase and Stop**, after
"After each phrase is written, give me", the start and stop sounds, and "Say
Dictation on and Dictation off". It plays what dictation will do with those
three choices as they are in the window now, before you press OK: dictation
starting, a phrase being written, and dictation stopping, a moment apart.
Nothing is saved until OK, so Cancel keeps what you had. Press the button
again, or Escape, to stop it; Escape then leaves the window open. If the app's
sounds are off, or every choice is silent, it says so in one sentence. The
same window is Dictation Settings in QUILL, QUILL Lite, QUILL Transcribe and
Quill Inkwell.

### Export as HTML says where the page went (2026-11-23)

File > Export as HTML says the file and its folder, for example "Exported to
minutes.html in Documents.", and keeps the result: F9 says it again, and
Activity (Shift+F9) has it with an Open Folder button. Import and Export in
Manage Abbreviations say where too, and no longer show a box when they work.
### Updates wait for a quiet moment (2026-11-23)

The daily update check no longer opens its window a few seconds after QUILL
Lite starts. It waits until the first minute has passed, until you stop
dictating, and until QUILL Lite is the window you are using. While it waits,
the status bar's message cell says once what is waiting, and Update History
keeps the line. **Ctrl+Alt+U** opens the waiting update at once.
### Scribe Status opens a dialog, and the two Scribe windows have clearer names (2026-11-23)

**Scribe Status** (File > Scribe for Documents, and the same command in QUILL) now opens a dialog instead of saying one sentence. Everything is in
one text field you can arrow through or pan in braille. The first line is who
you are signed in as and the pages left, for example "Signed in as Pat
Reader, using credits from Acme. 412 pages left." Then come Account (name,
email, phone, organization, subscription and when it renews, and whether your
sign-in renews by itself), Usage (pages left, when a subscription renews, a note when Scribe
says pages are running low, and the pace against Scribe's limit of 10
actions a minute), Now converting, Waiting and Recent. Refresh
reads it again; Sign In appears when you are not signed in; Open My Scribe
Account in Browser and Conversions on This Computer are buttons. Your account
is read in the background, so the dialog opens at once, and if it cannot be
read you hear why once. Repeat Last Scribe Message is unchanged.

The two Scribe windows are renamed so it is clear which is which:

- **My Scribe Documents** is now **Documents in My Scribe Account**: what is
  kept on Scribe's servers.
- **Scribe Conversions** (and the Conversions menu item) is now
  **Conversions on This Computer**: the jobs this computer is running. The
  Window menu row has the same name.

The access keys are the ones you had (Alt+M and Alt+C in the submenu, Alt+U in
QUILL's File menu, Alt+W, V in QUILL Lite's Window menu), and the Command
Palette still finds both windows by their old names.

### Scribe for Documents: a safer sign-in (2026-11-24)

- **Sign-in accepts only the sign-in QUILL Lite started.** QUILL Lite now
  checks that the sign-in coming back to it is the one it started, so
  nobody can make QUILL Lite sign in to their account instead of yours. If
  the check fails, the browser tab says "Sign-in did not complete", you hear
  "Scribe for Documents did not sign you in. Try again.", and nothing is
  saved. If you are still in the browser, you hear it when you come back to
  the sign-in window.
- **Rename says when a name is too long.** Scribe takes names of up to 255
  characters. A longer one is not sent: Rename asks again, with what you
  typed still there.

### Scribe for Documents, off until you turn it on (2026-11-21)

QUILL Lite can now send a document you choose to Pneuma Solutions' Scribe
for Documents, which rebuilds scans and badly made files into accessible
Word, HTML, tagged PDF, EPUB, Kindle, DAISY with audio, MP3 audio and
braille. Powered by Scribe for Documents. Chapter 17 of the guide has the
whole story.

- **A new area, off when you install.** Tools > Customize Features
  (Ctrl+Alt+F10) has **Scribe for Documents (sends the documents you choose
  to Pneuma Solutions)**. Only the Everything profile turns it on. The
  profiles now count 26 areas: Recommended 19, Everything 25, Developer 20,
  WordPad 6 and Notepad 3.
- **File > Scribe for Documents** (Alt+F, then B) has Convert a File,
  Convert This Document, Export with Scribe for Documents, Convert from a
  Link, Documents in My Scribe Account, Conversions on This Computer, Scribe Status, Repeat Last Scribe
  Message, Sign In, Sign Out, Open My Scribe Account in Browser, Options and
  About. **Window > Conversions on This Computer** (Alt+W, then V) lists every job.
  None has a key; give one in the Keyboard Manager if you like.
- **Offered when it is needed.** When File > Import / Convert Document (OCR)
  finds a PDF with little or no text, the question offers Scribe after the
  free OCR, or **Turn on Scribe for Documents and convert** while the area is
  off.
- **Nothing is sent without your say.** The Convert dialog says what will
  be sent, where it is processed and how long it is kept, and nothing goes
  until you press Send and Convert. Safe Mode turns it all off.
- **Your own Scribe account.** You sign in on Scribe's page in your browser
  and pay Scribe for your own pages; QUILL Lite never takes payment. A
  second format of a document already in your account uses no pages.
- **Shared with QUILL.** One sign-in, one list of conversions and one
  Options window for both editors. Results open where they are used: Word,
  HTML and braille in a new QUILL Lite window, MP3 and DAISY in Quill Media
  Player. Next Steps offers Send to Media Player and Open in QUILL Lite.

### GitHub Guide: every chapter is about the Workbench, with walk-throughs, a QUILL Lite chapter and an appendix (2026-11-20)

The GitHub Guide now reads like the WordPress and Forms guide, and matches
what shipped.

- **Every chapter is about the GitHub Workbench.** Chapters 1 to 11 still
  taught GitHub Items and Explore GitHub, which the Workbench replaced: their
  buttons, their keys and their views. They now give the place in the tree,
  the row on the menu or context menu, and its key.
- **Chapter 2 is a tour of the Workbench:** the tree and the Go keys, lists,
  the filter, Properties, the context menu, how QUILL asks before it changes
  GitHub, Ctrl+Z and Change History, the status bar and the help keys.
- **Every chapter says why you are there, what you will do and what you will
  have at the end,** and most end with a walk-through on your practice
  repository and the guided lesson that goes with it.
- **Chapter 10** has the sentences QUILL says when something fails, in their
  real words, including Workbench levels, Dry Run, Act As, Enterprise Server
  and the permission GitHub names when it refuses.
- **Chapter 14, GitHub in QUILL Lite,** lists what differs between the two
  editors. **Appendix A** says what GitHub needs for each part of the
  Workbench: your role, your sign-in's permissions and the features a
  repository or organization must have.
- **Tutorials 8 and 11** teach the Workbench too.
- **One book in both editors.** QUILL Lite's copy of the guide is now written
  from QUILL's by `scripts/sync_lite_github_guide.py`, and a test fails when
  it falls behind. The two had drifted apart.
- The contents page links every section of every chapter, and Ctrl+F1 in the
  Workbench lists all fourteen chapters.

### GitHub help, the GitHub PRD and the release notes describe the Workbench (2026-11-20)

- **F1 on the editor's GitHub commands** describes the GitHub Workbench. 44
  help topics still taught the GitHub Items and Explore GitHub windows, their
  buttons and their Alt keys. Each now says which Workbench place or window
  the command opens, its keys there, what it asks and what it says.
- **The Workbench's own help** no longer names GitHub Items, and says what
  three commands really do: Open GitHub Address (Ctrl+L) opens a repository
  or a compare link, not an issue by number; a snoozed notification is a note
  on this computer and stays in the list; and a change others will see is
  saved at once, with no option to ask first.
- **The GitHub PRD** starts with where it stands on 2026-11-20: what shipped,
  by area, what was taken out (features only GitHub Enterprise Cloud has),
  and what is left. Its features list and phases now match what was built.
- **The release notes, the announcements and What's New** in both editors
  describe the Workbench rather than GitHub Items, with corrected routes:
  QUILL Lite's is File > GitHub Workbench..., batches are Alt+Enter on several
  rows or Plain-Language Batch, and Ask Copilot to Review is on the pull
  request's row.

### Back Up and Restore Settings keep this computer's settings (2026-11-20)

The startup folder is no longer put in a backup; like recent files, it
belongs to this computer. Restoring a backup keeps this computer's recent
files, session, window size and startup folder. A backup made by QUILL or
another app in the family is refused, with a plain explanation, and nothing
is changed. Retry in Activity no longer writes an older settings save over a
newer one.

### The setting you chose last is the one that is saved (2026-11-20)

Turning a View setting on and straight back off, such as Word Wrap, could save
the first choice and lose the second, and a View change made just before OK in
Preferences could be written after it. Either way the setting changed back
after a restart, and nothing was said. Every settings save now goes through one
queue, in the order you made the changes, so the last choice wins. A second
QUILL Lite window's changes are still kept. A failed save is still reported and
never called saved, and Retry in Activity (Shift+F9) saves your current
settings rather than the older ones that failed.

### The actual result, once, and lists that stay still (2026-11-19)

Part of the family UX pilot (FUX-04 and FUX-06), shared with QUILL. Saves name
the file and its folder ("Saved notes.txt in Documents."). A background Word save
you typed through says that what you typed is not in it yet. Recovering a draft
says which, from when and that it is not saved yet, and counts only the drafts
that really came back. An open Recent Documents window, the Problems list and
the recovery window keep your row, its place on the screen and focus when they
refresh, and say nothing extra.
### WordPress: Properties keeps your edits when a save fails (2026-11-18)

The WordPress Workbench's Properties sheet closed on OK the moment it sent
the change, so a refusal from the site, or Cancel on "Changed on the Site",
lost every edit on it (review item 32). Now OK and Apply grey out while the
save is on its way, and the sheet closes only once the site has taken it; a
failure, or declining to replace someone else's change, leaves the sheet open
with your edits.
### Forms: a Form Payments switch, as QUILL has (2026-11-18)

Tools > Customize Features (Ctrl+Alt+F10) has a new area, **Form Payments**,
off until you turn it on, as QUILL's is. While it is off, Tools > Forms has no
payment commands. Every profile but Everything leaves it off, and it needs
Forms on. The profiles now count 25 areas.
### Forms: Square, and more than one account per provider (2026-11-18)

- Square is a third payment provider beside Stripe and PayPal. Check This
  Form knows Square's six currencies and its 20-character statement
  descriptor, Test on Site gives Square's sandbox card, and payments say
  "Square".
- A form can name the site's payment **connections**, such as
  `stripe:events` or `square:downtown`, so different forms (or different
  answers) pay into different accounts. In Form Payments Setup, **Pay with**
  lists them for the person paying to choose from, and **Choose by rule**
  picks one from the answers: by amount, by a choice, by currency or by a
  date window, with an `otherwise` that is always required.
- Check This Form finds rules that can never take a payment and says why,
  and finds rules with no otherwise. Verify Payment Setup lists each
  connection, says whether it works, and says where this form sends the
  money. The WordPress Workbench's site Properties have a new Payments page.
- Publishing refuses a form whose connection is missing on the site, not
  finished, or in the other of test and live mode.
- A response's payment says which connection took it, and CSV exports gain
  two columns when any response has one.
- The plugin contract is now version 2
  (`docs/design/forms-payments-plugin-contract.md`). The QAF plugin's side
  is in QAF itself.
### WordPress: it asks before anything leaves for an AI or the Media Library (2026-11-18)

In Short now asks before it sends the page's text to your AI, naming the AI
and the number of words, as Visual Review always did. Ask the Site says,
before an ability runs, that what it returns goes to your AI too. Make a
Listening Version asks before it records and uploads the first time, and
Publish a Document as a Page asks before it uploads the original: an
uploaded file can be reached on the site before the page is published
(review item 33).

### WordPress: the WordPress key says when it times out (2026-11-18)

- The WordPress key's four-second wait now ends out loud: "WordPress keys
  timed out", so you know the next key types into the document.
- Ctrl, Alt and Shift still held from the WordPress key no longer spoil the
  letter: Ctrl+Alt+Shift+O runs O's command.
- With the WordPress area switched off, Tools > Forms > Responses no longer
  shows the WordPress key, which cannot work then.
- The Connect window offers WordPress.com only once QUILL can sign in to it.

### WordPress: five ways the Workbench could lose your work, closed (2026-11-18)

The WordPress review of 14 November listed eleven ways the Workbench could
change or lose something without warning. Checked again against today's
code, five were already fixed and one is half fixed. These are fixed now:

- **Send Back with a Note** shows a preview first, and warns when a post is
  already published, because sending it back takes it off the site. Ctrl+Z
  now puts each post back as it was (your note stays).
- **Approve and Schedule** warns when a post is already published, as Move to
  Another Day does: it is off the site until the new time.
- **A plugin's Status on its Properties sheet** gets the same checks as
  Deactivate: the plugin QUILL signs in through is refused, and any other
  asks first, with the "QUILL relies on this plugin" warning when there is
  one. Before, saving the sheet switched it off with no question.
- **Gravity Forms Spam and Not Spam** read the entry fresh before changing
  it. Before, they sent the entry as it was when the list loaded, overwriting
  any answer changed since.
- **Replace File** asks about the old file before the preview, so the preview
  can say whether Ctrl+Z will work. If the old file is deleted, Ctrl+Z says
  it cannot be undone, instead of pointing every page at a file that no
  longer exists.
- **Put Back from a Snapshot** restores a post's or page's status, address,
  categories and tags, featured image, parent and order, not only its words,
  and a category's address and parent. A deleted item still comes back as a
  draft, now with the rest as it was.

Still open: some Workbench changes (Reply, Merge Into, the Empty commands,
shop and event edits, among others) are not yet written to Change History,
so Ctrl+Z straight after one undoes an older change instead.

### GitHub Copilot SDK 2.0.1 and optional agent features (2026-11-18)

- QUILL Lite now uses the Microsoft Copilot SDK 2.0.1 in-process runtime.
  GitHub still controls Copilot eligibility, models, limits and billing;
  QUILL Lite does not provide or subsidize Copilot access.
- OpenAI-compatible and Gemini connections chosen in My own key can use the
  SDK harness for multi-step tasks without GitHub sign-in. The selected
  provider's terms and billing apply.
- AI Hub > Sessions lets you opt into keeping local sessions, listing and
  resuming one for a task, or deleting it. Skill sharing and long-task context
  summaries are also explicit opt-ins. All are off by default.
- Copilot's own file, shell and web tools are off until enabled per project.
  Each use still asks first; vendor edits bypass Review Changes, and shell
  commands run with your account permissions.
- Choose Your AI now has an optional Auto provider choice. It selects a ready
  provider with the capability each action needs and announces the destination
  before sending. A connectivity retry requires confirmation; agent tasks
  are never automatically retried. Explicitly selected providers do not switch.

### Compare with Site marks each changed line, from Kelly Ford (2026-11-18)

**File > WordPress > Compare with Site** now starts with a summary ("Comparing
your copy with the copy on Community Radio: 1 line added, 3 removed, in 2
places"), then gives each change with where it is ("Lines 10 to 15:"), each
line marked first: "Removed" is on the site, "Added" is yours, "Unchanged" is in
both. A blank line reads "blank line". The marks are one of Kelly Ford's four
styles from GHManage and The Chat Place (words, short words, diff symbols, or
diff symbols with changed lines), the same saved choice QUILL uses everywhere it
shows a difference; it is chosen in QUILL's Compare Files or the GitHub
Workbench. Before, the lines read "Site:" and "Yours:".

### What is left for GitHub, settled a second time (2026-11-18)

Every one of the 422 GitHub endpoints still planned was read again, by
Jeff's request, to ask whether it needs building at all.

- **6 were built and never counted:** the pull request behind a line in the
  editor, the deployments list, clearing a repository's interaction limit, an
  issue's comments in Read as Document, your Following list and a person's
  Followers.
- **26 need nothing:** they read what QUILL already reads another way (a
  release's assets come with the release), or replace a whole list QUILL
  changes one item at a time, so somebody else's change is kept.
- **81 are out of scope, each with its reason:** lists of everything on
  GitHub, routes only a GitHub App or a build tool can call, company
  administration and paid features, and Copilot Spaces, a preview Jeff chose
  to leave for now.

Jeff then chose to build the Copilot coding agent and Sponsors as the one
sponsored, and to leave GitHub Classroom and 32 preview features (issue
artifacts and suggestions, stacked pull requests, pull request creation caps,
code quality, planning statuses, concurrency groups) out of scope. That
leaves 272, every one to build: Projects, issue relations and fields,
organization roles, rulesets, teams and runners, the coding agent, Sponsors,
Discussions, gists, commit comments, environment rules and more.

### GitHub Pages: turn it on or off, rebuild, check (2026-11-18)

In a repository's **GitHub Pages** in the GitHub Workbench:

- **Ctrl+N** turns Pages on, publishing from a branch you name (from the top of
  it or its /docs folder) or by a GitHub Actions workflow, and says the site's
  address.
- On the site's row: **Check Site** says how the latest build went and
  whether the custom domain points at GitHub Pages and resolves; **Rebuild**
  asks for a fresh build; **Turn Off Pages...** stops publishing, after asking,
  and leaves the repository as it is.

Pages deployments themselves are made by the actions/deploy-pages workflow
step, which has its own identity token, so QUILL leaves them to it. Planned
GitHub endpoints fall from 430 to 422.

### Reviews already on a pull request (2026-11-18)

**Reviews...** on a pull request in the GitHub Workbench lists its reviews
("sam approved on 2026-11-17: Looks good"). Choose one, then:

- **Read its comments...**: each line comment, to read in a window, change or
  delete (your own).
- **Change its summary...** of your review.
- **Dismiss it...** for an approval or a request for changes, with the reason
  GitHub asks for.
- **Submit it...** for your pending review: as a comment, an approval or a
  request for changes, with an optional summary; or **Delete it...**.

A pull request's commits, which File Differences already reads, are counted
now. Merging with GitHub's background merge route is left to Merge..., which
does the same. Planned GitHub endpoints fall from 441 to 430.

### Environments, their secrets and variables, and some routes counted (2026-11-18)

- **Settings > Environments** in each repository lists where its workflows
  deploy, each with its protection rules ("production: needs a reviewer,
  waits 5 minutes."). On each one, **Secrets...** and **Variables...** list
  that environment's own, with "Add a secret..." first; choosing one offers
  Change (for a variable) or Delete. A secret is typed into a password box
  and sealed with the environment's own key. **Delete...** asks first, and
  says that its secrets, variables and rules go with it. Properties opens the
  Environment sheet.
- **Settings > Organization Secrets Here** and **Organization Variables
  Here** list what the organization shares with this repository.
- Several routes QUILL already used were never counted, and now are: your
  starred repositories, your activity feed, a repository's stargazers, and,
  in the review window, the review comments, replying to one, and updating a
  pull request's branch.

Planned GitHub endpoints fall from 456 to 441.

### More on a workflow run (2026-11-18)

A workflow run's row in the GitHub Workbench has six more commands:

- **Re-run One Job...** picks one job, then re-runs it as it was or with
  debug logging.
- **Force Cancel...**, after asking, for a run that Cancel did not stop. Its
  cleanup steps are skipped, which the question says.
- **Download Logs...** saves every log of the run as a zip file.
- **Delete Logs...**, after asking; the run itself is kept.
- **Approvals** says who approved or rejected each of its deployments, and
  what they wrote.
- **Earlier Attempts...**, on a run that was re-run, says how an earlier
  attempt went or downloads its logs.

Planned GitHub endpoints fall from 467 to 456.

### Reacting to a release (2026-11-18)

**React...** on a release in the GitHub Workbench adds or removes your
reaction, from the same list of reactions as an issue's, and says which. The
reactions already offered in the GitHub Items window and the review window
(on issues, pull requests and their comments) are now counted as built, which
they were. Planned GitHub endpoints fall from 476 to 467.

### Codespaces: make one, start, stop, export and publish (2026-11-18)

A codespace is a computer GitHub runs in the cloud for one repository and
branch. The GitHub Workbench now has **Repositories > My Codespaces** for
all of yours, and **Code > Codespaces** in each repository for that
repository's.

- **Ctrl+N** in a repository's Codespaces makes one on the branch you name,
  with the machine and dev container you choose; GitHub's own default dev
  container is picked for you when there is one. If the dev container asks for
  permissions you have not accepted, QUILL says to accept them on GitHub first.
- On each codespace: **Start**, **Stop** (its files are kept), **Change
  Machine...**, **Export to a Branch** (your unpushed changes, then whether it
  worked), **Publish to a New Repository...** for one made from a template,
  and **Delete...**, which asks first. Properties shows and renames it.
- **Open in a Codespace** on an open pull request makes one on its branch.

Codespaces can cost money; a used-up spending limit is said plainly. Planned
GitHub endpoints fall from 492 to 476.

### Package versions: see them, restore one, and other people's packages (2026-11-18)

- **Show Versions** on any package lists every version, newest first, with
  its tags, in a window you can read through.
- **Restore Package Version...** on your own or your organization's package
  lists the versions deleted in the last 30 days and brings back the one you
  choose.
- **People >** a person **> Packages** lists that person's public packages.
  Show Versions works on them; deleting and restoring do not, since only a
  package's owner may change it.

Planned GitHub endpoints fall from 503 to 492.

### Copilot Autofix, every place an alert was found, and SARIF uploads (2026-11-18)

Three more things to do with code scanning in the GitHub Workbench, beyond
dismissing an alert:

- **Copilot Autofix...** on a code scanning alert asks Copilot for a fix, says
  when one is still being made, and, once it is ready, commits it to the
  branch you name, with your message if you give one.
- **Show Every Place** on a code scanning alert opens a window listing each
  place it was found: the file, the line, the branch, whether it is still
  open, and GitHub's message.
- **Ctrl+N in Code Scanning Analyses** uploads a SARIF file, the results file
  another scanning tool writes. QUILL compresses it as GitHub asks, sends it
  against the newest commit on the branch you name, and then says whether
  GitHub has processed it.

Each repository also has **Code Scanning Analyses** (every upload of results,
with Delete) and **CodeQL Databases** (one per language, with Delete), and
each organization has **Code Scanning Alerts** across all its repositories.
Planned GitHub endpoints fall from 517 to 503. Running CodeQL's variant
analysis across many repositories is left to VS Code and the CodeQL
command-line tool, which build the query packs it needs.

### Actions rules, immutable releases and code scanning on Properties (2026-11-18)

**Properties** on a repository has two new pages:

- **Actions Rules:** how many days Actions keeps artifacts and logs; which
  outside contributors need approval before their workflows run; when
  Allowed actions is set to selected, whether actions made by GitHub and by
  verified creators may run, and a list of other allowed actions; and, for a
  private repository, which other repositories may use its workflows.
- **Releases and Scanning:** immutable releases, whose tag and files can no
  longer be changed once published, and code scanning's default setup and
  which set of queries it runs.

An organization's Properties has the organization-wide Actions Rules (the
same choices, plus the workflow token's default permission, whether Actions
may create and approve pull requests, and which repositories may use
self-hosted runners) and a **Safety** page: a week-long interaction limit for
every public repository, and which repositories must keep releases immutable.
Choosing "none" lifts the limit. Each is saved, checked and undone like
every other field on a sheet. Planned GitHub endpoints fall from 545 to 517.

### Choosing which repositories may use a secret, variable or runner group (2026-11-18)

An organization's secrets and variables, its Copilot agent secrets and
variables, its Codespaces and Dependabot secrets, its runner groups, and your
own Codespaces secrets can each be limited to chosen repositories. In the
GitHub Workbench, **Repositories Allowed...** on one of those rows opens a
list of the organization's repositories (or yours) with the ones allowed now
already checked. Check or uncheck, press `Enter`, and QUILL says what changed:
"Added 1 repository and removed 1 repository for TOKEN." It adds and removes
one repository at a time rather than replacing the list, so a change somebody
else makes at the same moment is kept. A secret that is open to all
repositories says to change its visibility to Selected repositories first.
Planned GitHub endpoints fall from 577 to 545.

### What is left to build for GitHub, and what is not (2026-11-18)

The GitHub Workbench keeps a table of every GitHub endpoint and what QUILL does
with each. A review of the 904 still marked as planned settled 327 of them:

- **120 need nothing:** 90 only read one item that its list already shows in
  full, and 30 change one piece of branch protection, which the Workbench
  already reads and sets as a whole.
- **207 are out of scope, each with its reason written down:** 51 need GitHub
  Enterprise Cloud, and 156 are company administration such as billing,
  Copilot seat management, private networking for runners, migrations and
  paid Advanced Security features. What a small organization uses stays in:
  members, teams, roles, webhooks, rulesets, custom properties, secrets and
  variables, runner groups and interaction limits.

That leaves 577 to build, about two dozen batches of everyday features.

### Thirty-four lists of settings, in one place each (2026-11-18)

Much of what GitHub keeps for a repository, an organization or your own
account is a plain list: variables, secrets, members, invitations, blocked
people, email addresses. The GitHub Workbench now has a node for each of 34
such lists, and every one works the same way. Rows read as sentences
("CHANNEL is beta, changed 2026-11-17."), `Ctrl+N` adds one by asking a
question at a time, **Change...** edits a row where GitHub allows it, and
**Delete...** asks first. A secret is typed into a password box and sealed
with GitHub's key before it leaves your computer; it is never said, shown or
kept.

- **A repository:** Actions variables and secrets, Dependabot, Codespaces and
  agent secrets, agent variables, artifacts, invitations and issue types.
- **An organization:** the same variables and secrets, runner groups, runners
  and GitHub-hosted runners, members, invitations, blocked people, outside
  collaborators, security managers, custom properties, issue types and roles.
- **Your account:** Codespaces secrets, email addresses, social accounts,
  blocked people, followers, issue types and organization memberships.

Behind this, the Workbench's count of planned GitHub endpoints fell from 1,064
to 904. Eighty-five came from these lists. The other 75 were GraphQL twins of
routes the Workbench already uses or has already ruled out, so they need no
second route. F1 on each new node explains its list.

### Adding, labelling and removing a self-hosted runner (2026-11-18)

`Ctrl+N` in **Repository > Actions > Runners** puts the commands that set up a
new runner on the clipboard, for the machine's system, with a one-hour token
that is never said. **Runner Labels...** adds or removes a label, and **Remove
Runner...** forgets a runner after asking. Chapter 6 of the GitHub Guide has
the details.

### An organization's packages, and restoring a package (2026-11-18)

**Organizations >** an organization **> Packages** in the GitHub Workbench lists
an organization's packages with Delete Package Version and Delete Package, and
`Ctrl+N` in either packages list brings back a package deleted in the last 30
days. Chapter 7 of the GitHub Guide has the details.

### The wiki (2026-11-18)

**Repository > Wiki** in the GitHub Workbench says whether a repository's wiki
is on and opens it on GitHub, and **Clone Wiki...** (`Ctrl+Alt+W`) copies its
pages to a folder as Markdown files to edit in the editor and push back with
git. GitHub has no API for wiki pages, so this is the way in. Chapter 7 of the
GitHub Guide has the details.

### GitHub Sponsors (2026-11-18)

**People > Sponsorships** in the GitHub Workbench lists who you sponsor and
who sponsors you, and **Sponsor** under any person lists their tiers with
prices. **Sponsor at This Tier...** says the price and has you type their
login before GitHub charges anything; **Cancel Sponsorship...** asks first.
Chapter 12 of the GitHub Guide has the details.

### An organization's webhooks (2026-11-18)

**Organizations >** an organization **> Webhooks** in the GitHub Workbench
lists, adds, pings and deletes an organization's webhooks, with Recent
Deliveries and redelivery, exactly as a repository's do. Sign In with GitHub
asks for the `admin:org_hook` permission for it. Chapter 7 of the GitHub Guide
has the details.

### Webhooks, deploy keys and autolinks (2026-11-18)

**Repository > Settings** in the GitHub Workbench now has **Webhooks**,
**Deploy Keys** and **Autolinks**, each a list of sentences with `Ctrl+N` to
add one and Delete to remove one. A webhook also has Ping, Recent Deliveries
with redelivery, and Change Address or Secret; its secret is typed in a
password box and never shown, said or kept. Chapter 7 of the GitHub Guide has
the details.

### Your SSH, GPG and signing keys (2026-11-18)

**People > My Keys** in the GitHub Workbench lists your SSH keys, GPG keys and
SSH signing keys, each with the fingerprint `ssh-keygen -lf` prints, so you
can tell which key is which. `Ctrl+N` adds one, read from a file or pasted,
and refuses a private key before anything is sent; **Delete Key...** says what
stops working first. Sign In with GitHub now asks for the three key
permissions. Chapter 12 of the GitHub Guide has the details.

### Security policy, advisories, and reporting a vulnerability privately (2026-11-18)

**Repository > Security > Policy** in the GitHub Workbench says where a
repository's security policy is and whether vulnerabilities can be reported
privately. **Advisories** lists its security advisories as sentences, and New
Here there reports a vulnerability privately or drafts an advisory;
**Publish or Close Advisory...** and **Request CVE...** are on each. **Search >
Security Advisories** searches GitHub's Advisory Database by package, CVE or
GHSA id. Chapter 8 of the GitHub Guide has the details.

### Unlinking a branch, and taking back "duplicate of" (2026-11-18)

**Unlink Branch...** on an issue takes a linked branch off its Development,
leaving the branch, and **Not a Duplicate...** takes back "duplicate of #n"
when an issue was closed against the wrong one. Chapter 4 of the GitHub Guide
has the details.

### Profiles as sentences (2026-11-18)

**People > My Profile** in the GitHub Workbench, and **Profile** under any
person, read a GitHub profile as rows: who they are, their bio and status,
the year's contributions by kind, the contribution calendar as numbers (the
busiest day, the longest and current streak, and each month), and what they
pinned. Chapter 12 of the GitHub Guide has the details.

### Star lists (2026-11-18)

**Repositories > Star Lists** in the GitHub Workbench lists every repository
on each of your GitHub star lists, the list's name first. `Ctrl+N` there makes
a list, **Star Lists...** on any repository chooses which lists it is on, and
**Rename or Delete Star List...** changes or deletes a list. Chapter 7 of the
GitHub Guide has the details.

### My Packages, and Set Your Status that works (2026-11-18)

**Repositories > My Packages** in the GitHub Workbench lists your container
images and npm, Maven, RubyGems and NuGet packages, each as one sentence, with
**Delete Package Version...** and **Delete Package...** on each, both asking
first. Sign In with GitHub now asks for the `user` permission instead of
`user:follow`, because GitHub lets **Set Your Status...** change your status
only with `user`, and for `read:packages` and `delete:packages`. If an account
is missing a permission a command needs, QUILL now says to sign in again
rather than repeating GitHub's message alone. Chapters 1 and 7 of the GitHub
Guide have the details.

### Commit activity as tables (2026-11-18)

**Repository > Insights > Commit Activity** in the GitHub Workbench reads
GitHub's Insights charts as rows: commits and lines added and removed each
week, the ten busiest hours of the week, the last four weeks, and each
contributor's commits and lines, every row a whole sentence. Chapter 7 of the
GitHub Guide has the details.

### Annotated tags, and transferring a repository (2026-11-18)

**New Tag...** in the GitHub Workbench's Tags view now asks for a message
too: give one and the tag is annotated, carrying the message, who made it and
when, the way most projects tag a release. **Read Tag Message** on a tag says
it. **Transfer Repository...** (`Ctrl+Alt+T`, on the Workbench's Repository
menu and on Repository Actions) moves a repository to another person or
organization after you type its full name. Chapter 7 of the GitHub Guide has
the details.

### Self-hosted runners, and a software bill of materials (2026-11-18)

**Repository > Actions > Runners** in the GitHub Workbench lists the machines
a repository brings to run its own jobs: online and idle, online and busy, or
offline, with each one's system and labels, so a job waiting forever has an
answer. **Export Software Bill of Materials...** (`Ctrl+Alt+B`, on the
Workbench's Repository menu and on Repository Actions) saves every package the
repository depends on as an SPDX (Software Package Data Exchange) file for a
security review. Chapters 6 and 8 of the GitHub Guide have the details.

### Hiding a comment, and a commit's status (2026-11-18)

An issue's timeline has **Hide or Show Comment...**, which folds a comment away
for everyone for a reason, spam or off topic, without deleting it, and shows
it again. A commit's context menu has **Set Status...**, which reports a check
you ran yourself on that commit. Chapters 4 and 7 of the GitHub Guide have the
details.

### Your GitHub status (2026-11-18)

**Set Your Status...** on the GitHub Workbench's Account menu reads the
status beside your name and sets a new one, with an emoji by name, busy or
not, and when it clears, or clears it. Chapter 13 of the GitHub Guide has the
details.

### Tags without a release (2026-11-18)

The GitHub Workbench's Tags view can make a tag on its own, on any branch, tag
or commit, and delete one, saying first when a release is built on it.
Chapter 7 of the GitHub Guide has the details.

### Invitations, and turning a workflow on or off (2026-11-18)

**Needs My Attention > Invitations** in the GitHub Workbench lists the
repositories you have been invited to, who invited you and with what access,
and accepts or declines each after asking. **Turn Workflow On or Off...** on a
workflow says whether it is on, or turned off and by whom, including GitHub's
own switch-off after sixty quiet days, and asks before changing it. Chapters 3
and 6 of the GitHub Guide have the details.

### Re-run Failed Jobs, pressed twice (2026-11-18)

Pressing **Re-run Failed Jobs** again before GitHub had answered the first
press sent a second re-run. It now says the first is already on its way and
sends nothing.

### One commit at a time, and whitespace hidden (2026-11-18)

The pull request diff window has **Hide Whitespace Changes**, which leaves out
lines that changed only their spaces, tabs or blank lines, and **Choose
Commit...**, which shows one commit of the pull request at a time, against the
commit before it, with the whole pull request one choice away. Chapter 5 of the
GitHub Guide has the details.

### One comment window everywhere (2026-11-18)

A reply to a discussion, and Reply to Thread in a pull request review, now
open the same comment window as a comment in the GitHub Workbench, with mentions, references, emoji, saved replies, a preview
and the check before posting. A line comment and the review message each have
**Comment Window...** (`Alt+W`), which opens it with what you have written so
far and brings the text back. Chapters 5 and 8 of the GitHub Guide have the
details.

### Load More, on every list (2026-11-18)

**Load More**, on the GitHub Workbench's View menu, now reads one more page of
any list, and **Load All** reaches every list too: Notifications, My Work,
discussions, labels, the merge queue and the rest, which used to stop at their
first 50 rows whatever you asked. When a list holds only part of what GitHub
has, the status bar says so and says how to read the rest. Chapter 13 of the
GitHub Guide has the details.

### Dry Run and a practice repository (2026-11-18)

**Dry Run**, on the GitHub Workbench's Tools menu, lets every command
ask and preview as usual and then stop before sending anything to GitHub,
saying exactly what it would have sent. **Practice on GitHub...**, on its
Help menu, makes `quill-practice`, a private repository in your account
with issues, labels, a pull request and a failing run to learn on, and
deletes it or starts it over when you finish. Failures in the Workbench are
now said without the support code in brackets. Chapter 12 of the GitHub Guide
has the details.

### Emoji by name (2026-11-18)

In the GitHub Workbench's details pane and in Read as Document, emoji
shortcodes such as `:tada:` and `:+1:` are read by name, "party popper" and
"thumbs up", rather than spelled out; shortcodes in code are left alone.
Chapter 12 of the GitHub Guide has the details.

### Inbox rules (2026-11-18)

**Item > Inbox Rules...** (`Ctrl+Alt+N`) in the GitHub Workbench makes rules
for notifications: mark done, mark read or move to the top whatever comes
from a repository (with `*` for any part), for a reason, about a kind of thing,
or with words in its title. Each new rule is read back and tried on the
notifications loaded today before it is saved, and the rules run every time
Notifications loads, saying what they did. Chapter 3 of the GitHub Guide has
the details.

### Following a running job (2026-11-18)

The workflow jobs window has **Follow This Job** (`Alt+W`). Check it on a
running job and you hear each step as it starts and as it finishes, and the
job's end, without watching the screen; following stops when the job does.
`Alt+8` says how far along the selected job is at any time: the step it is
on, how many are done, and any that have failed. Chapter 6 of the GitHub
Guide has the details.

### Hearing a diff (2026-11-18)

The pull request diff window has **Changed Lines Only** (`Alt+H`), which
leaves the unchanged lines around each change out of the patch list so the
arrows go from change to change, keeping each hunk's heading. And arriving on
an added or a removed line now plays a short sound of its own, two new
moments in the Sound Scheme window that can be previewed, changed or switched
off. The Ink scheme has new sounds for them, and the VS Code Signals scheme
uses Visual Studio Code's own diff sounds. Chapter 5 of the GitHub Guide has
the details.

### Why a pull request cannot merge, and merging the commit you checked (2026-11-17)

**Why Can't I Merge?** on a pull request in the GitHub Workbench says whether
it can merge, or each reason it cannot (draft, conflicts, behind its base, a
review needed, required checks failed or running, a branch rule) with what
to do, always naming the commit it is about. **Merge...** asks the same
first, and merges only that commit: if somebody pushes in between, nothing is
merged and you hear why. **Auto-Merge...** and **Add to or Remove from Merge
Queue...** are on the pull request's row, and a repository's **Merge Queue**
lists its queue in order. Chapter 5 of the GitHub Guide has the details.

### A pull request's patch, revert and conflicts (2026-11-17)

Three new rows on a pull request in the GitHub Workbench. **Open Patch in
Editor** opens its whole change as one unified diff, every file in turn, with
any file GitHub sends no text for (an image, a very large file) named on a
line of its own. **Revert Pull Request...** opens a new pull request that
undoes a merged one, asking its title and whether it is a draft.
Resolving conflicts on your own computer needs local Git, so that one is in
QUILL. Chapter 5 of the GitHub Guide has the details.

### Files you have viewed, in a pull request review (2026-11-17)

The pull request review window now shows, for each changed file, whether you
have viewed it, as GitHub keeps it for you: viewed, not viewed, or changed
since you viewed it. A file's context menu has **Mark as Viewed** (or **Mark
as Not Viewed**), the same mark GitHub's Files tab shows, and **Show Only
Files Not Viewed**, so the outline holds only what is left to review. **Comment
on This File...** comments on a whole file rather than a line, in the comment
window with its mentions, preview and check. Chapter 5 of the GitHub Guide has
the details.

### Writing a comment, with help (2026-11-17)

**Comment...** in the GitHub Workbench now opens a comment window that does
what GitHub's own comment box does, by ear. **Insert Mention...** (`Alt+M`)
lists the conversation's people first; **Insert Reference...** (`Alt+R`) finds
an issue or pull request by words in its title; **Insert Emoji...** (`Alt+E`)
finds one by name; **Insert Saved Reply...** (`Alt+S`) uses the saved replies
you keep on GitHub. **Preview** (`Alt+P`) reads the comment as GitHub will show
it, saying what each line is and who will be notified. **Check before posting**
(`Alt+H`), on to begin with, asks before sending a comment with an image that
has no description, a "click here" link, a skipped heading level, a long run of
capitals or only an emoji. Ctrl+Enter posts. **Attach Files...** says plainly
that GitHub lets no other program attach a file, and what to do instead.

### An issue's reason, its branch and its task list (2026-11-17)

In the GitHub Workbench, closing an issue now asks why, as GitHub does:
**Completed**, **Not planned**, or **Duplicate of another issue...**, which
asks for the other issue's number and records it on GitHub. Until now Close or
Reopen... promised a reason and never asked. **Create Branch for This
Issue...** makes a branch from the default branch, named as GitHub suggests
(`7-fix-the-parser`), and links it to the issue, so it is the issue's
Development on GitHub; the issue's properties list its **Linked branches**.
**Check or Uncheck a Task...** turns over one item of the issue's task list,
and **Convert Tasks to Sub-issues...** makes each plain task an issue of its
own and links its line to it. Both read the description again just before
saving, and save nothing if somebody changed it meanwhile. Chapter 4 of the
GitHub Guide has the details.

### Many issues at once, from a spreadsheet or from lines (2026-11-17)

The GitHub Workbench's File menu gains two ways to make issues in bulk, each
with a preview before anything is sent and a sentence for each issue after.
**Import Issues from a Spreadsheet...** (`Ctrl+Alt+I`) reads a CSV file or
an Excel workbook, matches its columns to title, body, labels, assignees,
milestone and type by name, and skips, with the reason, any row that GitHub
would refuse, numbering rows as your spreadsheet does. **New Issues from
Lines...** (`Ctrl+Alt+L`) turns each line of your editor selection into an
issue, list markers and check boxes taken off, and can make them sub-issues of
an issue you name. The spreadsheet reader is the WordPress Workbench's, now
shared.

### Fixes from today's reports (2026-11-17)

Two fixes in code QUILL Lite shares with QUILL:

- **Crash reports keep your Windows user name out.** A report already replaced
  `C:\Users\<your name>` with `[PATH]`, but missed the same path written with
  doubled backslashes or forward slashes, which is how a report's settings and
  some error messages write it. All three are replaced now.
- **Saving a GitHub secret no longer fails one time in 64.** In the GitHub
  Workbench, saving a repository secret could stop with "characters a GitHub
  path cannot hold". The key GitHub gives QUILL Lite to seal the secret
  sometimes starts with a slash, and it was checked as if it were part of the
  address.

### GitHub from the line you are on (2026-11-17)

Most GitHub questions start in a file. Put your cursor on a line, or select a
few, and eight new rows in the GitHub menu answer without leaving the editor.
They sit between separators while workbench mode is on, and are in the Command
Palette always. QUILL has the same eight, as GitHub > From This Line.

- **Copy GitHub Link to This Line** copies a link to these lines in the
  commit you have checked out, so it keeps showing the same text after the
  file changes. **Open This Line on GitHub** opens it in your browser. Both say
  when the commit is not on GitHub yet, or the file has uncommitted changes.
- **Who Changed This Line?** says who last changed the line, when and why;
  press it again within ten seconds to open the pull request that brought it,
  or use **Open the Pull Request for This Line**. It is in every profile,
  as Local Git's rows are in QUILL Lite.
- **New Issue from Selection...** opens the Workbench's New Issue window with
  the selection quoted as code under a link to it, and a preview before
  anything is sent.
- **Issues Mentioning This File** opens the Workbench's search on the file's
  path.
- **Comment on This Line in the Open Pull Request...** posts a review comment
  on these lines of the pull request for the branch you have checked out. It
  stops first, saying why, if your copy and the pull request are at different
  commits or the file has changes you have not committed.
- **Open the GitHub Reference at the Cursor** opens the `#42`, `GH-42`,
  `owner/name#42` or commit hash you are on in the Workbench, narrowed to it,
  or an `@person`'s profile in your browser.

All eight are refused in Safe Mode, need git, have no key out of the box, and
can be reached from Say or Type a Command. The GitHub Guide's Chapter 7 has
the details.

### Export any GitHub Workbench list (2026-11-17)

**Export List...** (`Ctrl+Shift+X`), on the GitHub Workbench's own File menu,
saves the list in front of you as it is shown, its columns, filter and rows, as an Excel
workbook, a CSV file or a Markdown table. A Markdown table opens in the editor
as a table if you like, where the table keys move cell by cell. It works on
issues, pull requests, runs, alerts, people, Change History or any other list,
and says how many rows it wrote and which hidden columns it left out. It is
the WordPress Workbench's Export List, now one command shared by both.

### GitHub issue forms, written as plain text (2026-11-16)

A GitHub issue form is the form people fill in when they open an issue. In
both QUILL and QUILL Lite, Tools > Forms now has **Save As GitHub Issue
Form...**, which saves the form you are writing as one, and **Open GitHub
Issue Form...**, which reads one back so you can edit it as plain text in the
form language. Before saving, a window lists what GitHub's forms cannot hold,
one line each, such as a signature question or a condition, and says if
GitHub would refuse the result. Going the other way, what only GitHub has
(labels, the issue title prefix, ids, an answer shown as code) is kept with
the form and given back on the next save, so QUILL's own five issue forms go
to the form language and back unchanged. Nothing is sent anywhere, and both
work in Safe Mode.

### Properties for everything in the GitHub Workbench (2026-11-10)

- **Alt+Enter shows everything about what is selected, and changes it.** On an
  issue, a pull request, a repository, a label, a milestone, and every other
  kind of row the Workbench lists (branches, tags, commits, releases and their
  files, workflows, runs and jobs, environments, secrets and variables,
  people, organizations, teams, gists, Codespaces, security alerts,
  notifications, discussions, rulesets, projects and more), Alt+Enter opens a
  Properties sheet: pages you move through with Ctrl+Tab, every fact a box
  you can Tab to and read. Item, Properties... and the last row of every
  context menu open the same sheet. On a repository in the tree, Alt+Enter
  opens the repository's own sheet.
- **Change it right there.** A field you are allowed to change is a normal
  control; one you are not is read-only, and the line under it and F1 say
  why and who can change that ("changing labels needs triage access; you
  have read"). OK saves and closes, Apply (Ctrl+S) saves and stays, F5 loads
  it again. Labels, assignees, milestones, reviewers and your reactions are
  check boxes, and New Label... and New Milestone... make one and use it at
  once.
- **Nothing is claimed that did not happen.** Before saving, the sheet checks
  whether somebody changed the same field on GitHub since you opened it, and
  asks you Keep Theirs or Use Mine. After saving, it reads the object again
  and says one sentence about what actually changed, such as "Issue #42:
  added bug, removed docs." A change GitHub quietly ignored is named.
- **Several at once.** Select several issues and press Alt+Enter: one sheet
  for all of them. A field that differs says Mixed and is left alone, a label
  on some of them is a check box in its third state ("bug, on 3 of 5"), and
  only what you touch is changed. You hear a preview first, then a result for
  every item, with Retry Failed. Batches pause a second between items so
  GitHub's limits are not tripped. Removing is as easy as adding now.
- **Undo GitHub Change.** Ctrl+Z in the list (not in a text box) undoes your
  last change on GitHub, where GitHub allows it, and Ctrl+Y does it again.
- **Rulesets and branch protection in plain words.** A ruleset's sheet has
  every rule as a check box with its settings, and a Summary page that reads
  the whole thing as sentences: "On the default branch: changes need a pull
  request with 2 approvals including a code owner; force pushes are blocked."
- **Teams, end to end.** A team's sheet has its members and maintainers, its
  repositories and its role on each, its child teams and its code review
  assignment (round robin or load balance, how many reviewers).
- **The menus still name every change.** Item, Labels..., Assignees... and
  Milestone... open the sheet at the right page. There are no separate keys
  for single properties; the sheet remembers the page you used last for each
  kind of thing.

### Filtering on every attribute (2026-11-10)

- **View, Quick Filters:** Assigned to Me, Assigned To..., Opened by Me,
  Mentions Me, Review Requested from Me, No Milestone, No Label, Drafts,
  Checks Failing, Updated This Week and more. Each is a checked row, they
  combine, and the window title says which are on. Clear These Filters turns
  them all off.
- **Show Only and Hide** on the context menu of any row: "Show only label
  bug", "Hide author dependabot".
- **The Filter Builder** (Ctrl+Alt+F): choose an attribute, an operator and a
  value picked from the repository's own labels, milestones, people, teams
  and branches. The query appears in GitHub's own syntax as you go, so you
  learn it by watching. Save as Search keeps it.
- **View, Show; Open or Closed; Sort By; Group By and Columns.** Group By puts
  the groups in the tree as nodes: Issues, then one node per label with its
  count. Columns... chooses the list's columns.
- **Honest about what it cannot ask GitHub.** Has Conflicts is checked over
  the rows already loaded, and the Items cell of the status bar says so, with
  Load All (Ctrl+Shift+Page Down) to be sure.
- **Go, Next Unread** (Ctrl+Period) and Previous Unread (Ctrl+Shift+Period),
  and Go has submenus for your pinned repositories, favorites and saved
  searches.

### Permissions you can see, and control (2026-11-10)

- **Account, GitHub Permissions** (Ctrl+Shift+P) lists every permission the
  Workbench can use, what each unlocks, and whether you have it. Add
  Permissions asks for all the missing ones in one sign-in; Copy Command
  gives the gh command, and there are steps for classic and fine-grained
  tokens. Check Again says what changed.
- **Account, Change History** (Ctrl+Shift+H) lists every change the Workbench
  made on GitHub: what, when, before and after, and whether GitHub confirmed
  it, with Undo on any row GitHub allows. It stays on this computer for 90
  days and never holds a secret's value.
- **Previews in words.** Changes to access and settings are read back to you
  before they happen; anything hard to reverse also asks you to type the
  name. Removing your own admin access, or the last owner, is refused, and
  the Workbench says who else could do it.
- **Read Only, Organize or Full, per account.** Account, Roles and Access,
  Workbench Level sets what the Workbench may change with an account,
  whatever GitHub would allow; Safe Mode makes every account Read Only.
- **Access pages.** A repository's sheet lists its people, teams and pending
  invitations, and Add..., Change... and Remove act on them, previewed and
  recorded. Roles and Access also has My Access Here, View As Role, Compare
  Roles, Why Can't They?, Access Review (every person and repository in an
  organization, copied as CSV) and Bulk Access Changes.
- A new chapter of the GitHub Guide, Chapter 13, covers Properties, editing,
  filtering and permissions.

### The WordPress Workbench is where Tools > WordPress leads (2026-11-10)

- **The Workbench is the way in now.** Every row of Tools > WordPress that
  had its own window (Comments, Media Library, Categories and Tags, Menus,
  Site Check, Site Settings, Site Map, and Manage's Users, Application
  Passwords, Plugins, Themes, Fonts, Synced Patterns, Widgets and AI
  Abilities) opens the Workbench at its place, and the new first row, Open
  WordPress Workbench, opens it from anywhere (the WordPress key, then H).
  For this release the old windows are still there: Workbench Options > Use
  the classic WordPress windows brings them back.
- **Long lists, your way.** Load More, on the Workbench's View menu, reads three hundred more rows
  and Load All reads every one; the status bar says when a list stopped
  short. Columns chooses what a list shows, and Group By puts a node for
  each value (each status, each author) under the list's Group branch.
- **New Here makes what the place holds:** a draft post or page, an item of
  the site's own content types, a category, tag or term, a menu, a person or
  an application password.
- **Terms and people.** Merge Into folds one category or tag into another;
  Convert makes a tag a category or a category a tag, posts and all; both
  preview how many items move. Send Password Reset opens the person's
  wp-admin screen, because WordPress keeps that out of its API, and Roles
  and What They May Do lists each role in plain words.
- **Spam.** Empty Spam deletes every comment held as spam after you
  confirm; Not Spam, and Allow This Sender approves a comment and explains
  how the site treats that person from now on.
- **File > WordPress > Properties is the Workbench's sheet,** so the
  editor and the Workbench show the same fields for a post, and the format,
  parent, template and featured image now go with your copy too.
- **F1 on any place or row** says what it is and what Enter does there.
- **Everything the site offers, accounted for.** More from This Site lists
  each REST namespace with how many of its routes the Workbench reaches, and
  each namespace's routes with their methods. The Content Model lists the
  site's post types and taxonomies and who registered each. The site's AI
  Abilities run as commands: their input is a sheet, and a preview comes
  before anything runs.
- **Site to site.** Copy to Site sends posts, pages, terms, patterns, menus
  and forms to another of your sites, with pictures uploaded and links
  pointed at the new site, after a preview of every create and replace.
  Compare Sites lists what differs, and Take a Snapshot saves every post,
  page, term, menu, pattern and setting to this computer.
- **The calendar and the queue.** Calendar lists each day's scheduled and
  published posts across your sites. Waiting for review has Approve and
  Schedule, Send Back with a Note and Assign a Reviewer.
- **Read Site as Document** opens the site's pages as one document, a
  heading per page, ready for the editor's exports to Word, EPUB or DAISY.
- **Lists in and out.** Export List saves any list as Excel or CSV; Import
  Posts from a Spreadsheet makes drafts from rows, previewed one by one.
- **The REST Console** sends any request to the site, with the routes it
  offers to choose from, the capability it needs, a preview before a write,
  and the answer as a tree.
- **Watches,** turned on in Workbench Options, tell you about new comments,
  form responses, plugin updates and scheduled posts going live while QUILL Lite
  is open, checked at most every fifteen minutes.
- **By Name and Across Sites.** Each site's By Name branch lists every
  term, custom field value, author, file, pattern, link, block and form with
  where it is used. Across Sites shows tags and categories, plugins, themes,
  people and settings by name on all your sites, or on a Site Set you name,
  with how the copies differ and which sites lack them; Make Them the Same
  previews every site's change first. Fleet reads every site in one list.
- **Looking after a site.** Content Audit finds pages nobody links to,
  pages not changed in a year, duplicate titles, very long or short pages
  and headings that skip a level; Media > Housekeeping finds files used
  nowhere, very large files, video without captions and audio without a
  transcript; Privacy Requests says where they are kept. A changed address
  offers a redirect on sites with the Redirection plugin.
- **A practice site, coming.** The Workbench can start a WordPress site on
  your own computer with WordPress Playground, in builds that include its
  tool; this one does not yet.
### The GitHub Workbench is the GitHub window now (2026-11-10)

- **One window for GitHub.** Every door into GitHub, in the GitHub menu and in
  File and Tools, now opens the GitHub Workbench: one window with a tree of
  places, its own menus and keys, and help everywhere. Chapter 12 of the GitHub
  Guide walks through it.
- **The classic windows are still there, for one release.** If you would
  rather keep GitHub Items and Explore GitHub for now, open the Workbench, then
  **Workbench Options...** on the GitHub Workbench window's own Tools menu, and on the Privacy page
  check **Use the classic GitHub windows**. They will be retired in the release
  after this one.
- Inside the Workbench, an action it does not do itself yet still opens GitHub
  Items on that one item, so nothing you could do before is out of reach.
- QUILL has the same, and the same choice.

### Help everywhere in the GitHub Workbench (2026-11-10)

- **F1 knows where you are.** In the Workbench, F1 says what the window is
  for and what the place you are on holds, then what the focused control
  does. On the list it adds what Enter does to a row.
- **Shift+F1, What Can I Do Here?** Every action for the selected row, in the
  order of its context menu, each with its key. A greyed one says why, and
  Enter runs any of the others.
- **Alt+F1, What Is This?** The GitHub word for the selected row (issue, run,
  release, fork and fifty others), explained in plain words with where you
  meet it.
- **Ctrl+F1** opens the GitHub Guide at the chapter for where you are, and
  **Ctrl+Shift+F1, Search Help**, finds places, commands with their keys,
  GitHub words and tasks. Enter goes there, runs it or reads it.
- **Help and Learning** is a branch of the tree: Do Something (tasks in plain
  words, with Take Me There), The Guide, Words, Keys, What Changed and Ask a
  Person.
- **Start Here** teaches the five keys to learn first, and an empty list now
  says why it is empty and what would fill it.
- **A new chapter of the GitHub Guide,** Chapter 12, walks through the
  Workbench place by place.
- QUILL has the same, from the same shared window and guide.

### The GitHub menu becomes a short list of doors (2026-11-10)

With GitHub Workbench Mode on, the GitHub menu now holds only the ways into the
GitHub Workbench and the few things that belong to the editor.

- **The doors:** Open GitHub Workbench, Inbox, This Repository's Issues, This
  Repository's Pull Requests and Actions Runs. Each opens the Workbench at that
  place.
- **Then the rest:** Clone Repository, and in QUILL Open GitHub Address,
  Commit to GitHub, Sync Folder with GitHub and Local Git; then Manage GitHub
  Accounts and Open GitHub Guide.
- **Nothing is lost.** My Work, Notifications, Releases, Repository Items and
  Explore GitHub left the menu but keep their commands, in the Command Palette
  and on any key you gave them, and each opens the Workbench at the matching
  place. Repository administration and Codespaces are on the Workbench's own
  Repository menu, under Repository Actions.
- **This Repository's Pull Requests** is new: the Workbench's Pull Requests
  node for the repository you are in.
- QUILL has the same menu with its own rows added, from the same table.

### The GitHub Workbench gets its menus, its keys and its own options (2026-11-10)

This step gives the GitHub Workbench window everything a window needs to
be lived in.

- **A full menu bar.** File, Edit, View, Go, Item, Repository, Account, Tools,
  Window and Help, each row showing its key. A row that does not apply here is
  greyed, and its help line says why.
- **Keys you can guess.** **Ctrl+1** to **Ctrl+9** go to the big places (Inbox,
  your repository, Search, People, Gists, Projects, Watches, Saved Searches,
  Start Here), and **Ctrl+Shift+1** to **Ctrl+Shift+0** to the parts of the
  repository you are in: Issues, Pull Requests, Discussions, Actions, Files,
  Releases, Projects, Security, Settings and Insights. **Alt+1** to **Alt+9**
  say something without moving you: where you are, what is selected, the
  item's state, the counts, your access, the rate limit, the filter, what is
  loading and your account. **Alt+Enter** is Properties, **Ctrl+L** opens a
  GitHub address, **Ctrl+G** goes to a number, **Ctrl+E** moves to the filter,
  **F5** refreshes, and **F9** says the last result again while **Shift+F9**
  explains it. Plain letters always jump to a name as you type.
- **Delete and Ctrl+N do the obvious thing here.** Delete marks a notification
  done, removes a saved search, or closes an issue after asking; Ctrl+N makes
  something new where you are, such as an issue in Issues.
- **Every node loads.** Files (folder by folder), Milestones, a repository's
  Projects, Pinned, Favorites, Saved Searches, Organizations and the settings
  pages now fill their lists. Watches and Across Repositories say what they
  will hold.
- **Actions on the selection.** Comment, close or reopen, re-run, mark read or
  done, star, favorites and pins work in the window itself. Repository Actions
  (**Ctrl+Shift+G**) lists everything else for the repository. What is not
  rebuilt yet, such as merging, opens GitHub Items on that one item.
- **It remembers where you were**: the last node, the open branches and the
  repositories you visited, for each account.
- **Workbench Options** (**Tools**, **Ctrl+,**) is where GitHub preferences
  live now: where the window opens, the default list, sort and state, how
  often notifications are checked, whether a check plays a sound or interrupts
  speech, pinned repositories and favorites, and privacy. The three GitHub
  check settings moved out of the main Options, and the choices you had made
  come with them.
- QUILL has the same, from the same shared window.

### The WordPress Workbench, for trying out (2026-11-09)

- **One window for your WordPress sites.** The WordPress Workbench is the same
  kind of window as the GitHub Workbench: a tree that says where you are, a
  list of what is there, the details of the selected one, and a status bar
  you reach with F6. It is still being built, so it is off unless you start
  QUILL with the developer setting `QUILL_WORDPRESS_WORKBENCH_WINDOW=1`.
  Then the Tools > WordPress windows for Comments, Media Library, Categories
  and Tags, Menus, Site Check, Site Settings, Site Map, and under Manage,
  Users, Application Passwords, Plugins, Themes, Fonts, Synced Patterns,
  Widgets and AI Abilities open the Workbench at the right place instead.
  Without the setting nothing changes.
- **Needs My Attention, from every site at once:** comments waiting, posts
  pending review, scheduled posts, your drafts, Site Health problems, form
  responses, and everything held as spam. A site that does not answer is one
  row saying so, and the rest still show.
- **Every part of a site has a place:** Overview, Posts and Pages by status
  (pages as a tree under their parents), each of the site's own content types
  and taxonomies (Events, Products, Genres), Media by kind and Without Alt
  Text, Comments by status, Categories, Tags, Menus, Appearance, Forms,
  People, Plugins, Settings, Site Health, Abilities, and every REST
  namespace the site offers.
- **Enter on a post or page opens it in the editor,** where writing happens.
  Ctrl+Enter previews it on the site and Shift+Enter opens it there.
- **Alt+Enter is Properties on anything:** a post's General, Organize,
  Featured Image, Excerpt, Discussion and Meta pages; a picture's alt text and
  caption; a comment, a category, a person, a plugin, a setting, the site
  itself; and, for anything a plugin adds, a sheet built from what the site
  says about it. Before a change is sent, QUILL checks nobody changed it on
  the site since you opened it, and afterwards it says if the site did not
  keep something. Select several and Alt+Enter changes them together, with
  a preview and a result for each.
- **Delete moves to the Trash,** and Ctrl+Z puts the last change back.
  Shift+Delete deletes permanently, after you confirm by name.
- **Comments and spam:** Ctrl+Shift+A approves, or on held spam says Not
  Spam; Ctrl+Shift+U unapproves; Ctrl+Shift+S marks as spam; Ctrl+Shift+M
  replies. Spam and Not Spam work on QUILL Accessible Forms entries too, and
  on Gravity Forms entries where the site has it.
- **Filters reach the whole site:** type words, or `status:draft`,
  `category:news`, `-tag:old`, `after:2026-01-01`; Ctrl+Shift+F opens the
  Filter Builder, and Edit has Show Only Like This, Hide Like This and Only
  Mine.
- **Only what you may do is offered,** with the reason: "Publishing pages
  needs the Editor role or higher. You are an Author on Community Radio."
  Shift+F1 says what you can do here. Change a person's role, remove someone
  with their posts given to another person, and make or revoke application
  passwords; QUILL never lets you remove your own Administrator role or the
  last Administrator. Site > Workbench Access sets Read Only, Organize or Full
  for each site, and View As Role shows a site as another role would see it.
- QUILL has the same window, from the same shared code.

### WordPress custom fields that hold lists and groups (2026-11-09)

- **Lists and groups in Custom Fields.** A site's custom fields that hold a
  list (speakers, a schedule's rows, picture numbers) or a group of fields
  (an address) used to be counted and left alone. Now **Lists and Groups**
  comes after the plain fields in File > WordPress > Custom Fields, and after
  Properties. Each row says what the field holds. Enter on a group opens one
  form; Enter on a list opens it with Add, Edit, Remove, Move Up, Move Down
  and Keep Changes. Changes go to the site with your next Save Draft to Site
  or Publish, and anything in a group QUILL does not show is kept as it was.
- **Categories of any kind, at their real address.** QUILL now asks the site
  where each kind of category lives, such as product categories or event
  categories, instead of guessing from its name, so a plugin's categories
  that live somewhere unexpected work.
- QUILL has the same, from the same shared code.
### GitHub context menus put first things first (2026-11-09)

- **The first row is what Enter does.** In GitHub Items and Explore GitHub, the
  context menu (the Applications key or Shift+F10) now starts with the action
  Enter takes on that row: Open on GitHub for an issue, Commits for a branch,
  Assets for a release, Use Repository for a repository.
- **Shorter menus, with More.** A menu keeps about eight rows; the rest sit
  under **More**, in the same order as before.
- **Only rows about the row.** Open in GitHub Codespaces is offered on a pull
  request or a branch, not on issues, releases, tags or runs. Browse Repository
  Files, Milestones and the GitHub API rate limit left the item menus: they
  keep their buttons, and **Ctrl+Shift+L** still says the rate limit. In
  Explore GitHub, rows about the whole view, such as Refresh and Create Label,
  are under **This View** at the end when a result is selected.
- **F1 on every control.** Every box, list and button in GitHub Items and
  Explore GitHub now has its own help line.
- QUILL has the same, from the same shared windows.

### Change how requests are understood (2026-11-09)

- **Change how requests are understood.** The first time Say or Type a Command
  could ask for help, you choose Use Jev, Use My Own AI Instead or Match on This
  Computer Only, and the window said you could change that at any time, though
  nothing let you. Now **What Can I Say Here?** (**Ctrl+Alt+Shift+F1**) has
  **Change How Requests Are Understood...** (**Alt+H**): it asks again, says your
  current answer first, keeps it on Escape, and tells you where requests go now
  (#1819).
- **Use My Own AI Instead only where it can work.** It is offered only when your
  own AI can be asked, not while QUILL's free AI is the one in use.
- QUILL has the same, from the same shared code.

### The GitHub Guide has its own folder (2026-11-09)

- The GitHub Guide's pages moved from `docs\guide\`, where they sat among the
  user guide's chapters, to their own folder, `docs\github-guide\`, as QUILL's
  do. **Help > Open GitHub Guide** and the Start menu's GitHub Guide shortcut
  open it from there, and so does the website, at
  `docs/github-guide/lite-github-guide.html`.

### Say or Type a Command: Jev and your own AI (2026-11-09)

- **Jev without a key of your own.** When this computer is signed in to
  QUILL's free AI, a request the matcher cannot settle goes to Community
  Access's service, which holds the TypeSafe key and asks Jev for you. Your
  own TypeSafe key, if you stored one, is still used first. Only the words you
  typed, the app's name and the ids of the commands this window can do right
  now are sent, and the service keeps counts, never what you typed.
- **Your own AI.** Answer "Use My Own AI Instead" when first asked, and a
  request the matcher cannot settle goes to the AI you chose in Choose Your AI
  (your ChatGPT plan, GitHub Copilot, Codex or your own key) as one question:
  pick one of this window's commands, or none. With "Use Jev", your AI is the
  next step when Jev cannot answer, and the line you hear says so. You hear
  "Asking your AI." while it thinks; an answer after eight seconds is dropped.
  Its pick runs only when it agrees with the matcher and the command is safe.
  QUILL's free AI is never asked this question.
- **Clearer descriptions** for the commands Jev mixed up in the live test:
  Save As, Bigger and Smaller Text against Zoom In and Out, Word Count against
  Word Summary, and Quiet Mode against Stop Reading Aloud.
- QUILL has the same, from the same shared code.

### Built on wxPython 4.3.2 (2026-11-09)

- QUILL Lite now runs on wxPython 4.3.2 (wxWidgets 3.3.4), like QUILL. The
  change is underneath: a control whose spoken name used to be set by a
  workaround now carries it the way Windows expects, so your screen reader
  reads it straight from the control.

### GitHub tokens are the advanced road, and a Workbench cell (2026-11-08)

- The GitHub Guide teaches Sign In with GitHub; making and adding a token is
  in one place now, chapter 10's "Advanced: using a token".
- Accounts remember whether they were added by signing in or with a token.
  Manage GitHub Accounts suggests Sign In with GitHub once for a broad classic
  token, and No means no: the token keeps working and it never asks again.
- A token that expires within seven days, or already has, is mentioned once a
  day the first time the Workbench talks to GitHub, with a Notifications entry
  that opens Manage GitHub Accounts.
- With GitHub Workbench Mode on, the status bar has a Workbench cell,
  "Workbench: owner/name" or "Workbench". F6 reaches it, it's never read out
  on its own, and it leaves with the mode. QUILL has the same cell.

### Problems, Word Prediction and Indent: fixes (2026-11-09)

- Indent and Outdent, from the Tools menu or the Tab key, change only the
  start of each line now. In a rich or Word document they used to rewrite the
  whole document as plain text and drop your headings and bold.
- "Nothing to indent" is said for Indent, once, instead of "Nothing to
  outdent" followed by the depth.
- An emoji early in a file no longer throws Next Block, Next Indent Change,
  the problem keys, Word Prediction or Indent off by one.
- Word Prediction inserts for the word at the caret now, even after a menu key
  moved it, and the list closes when you switch windows or move focus away.
- Closing a window stops its Problems pane, and a check or a suggestion that
  finishes after the window closed is dropped.
- Only the window in front says a Problems pane count; the others update
  quietly.
- The Problems pane no longer copies the document twice a second or looks for
  the language servers on disk each time, and All Open Files checks the other
  windows in the background.
- Word Prediction only reads a folder full of code when it is a project (it
  has a .git folder, pyproject.toml, package.json and so on). A file on your
  Desktop no longer makes it read the whole Desktop.
- The Quick Fix list is called Quick Fix and names the problem it fixes, and
  Escape in an open Show or Source list on the Problems pane only closes it.


### Language servers (2026-11-08)

- QUILL's language servers, in QUILL Lite: HTML, CSS, JSON, Markdown,
  JavaScript, TypeScript and Python. Word Prediction asks them first, Check
  This File and the Problems pane include their problems (so code files can
  be checked too), Quick Fix applies their fixes, and Navigate > Code >
  Parameter Hints says which argument you're on. Navigate > Code > Language
  Servers... switches each one and each use. Nothing uses the internet.

### Say or Type a Command (2026-11-08)

- **Say or Type a Command (F11).** Press F11, type what you want in your own
  words ("turn it down a bit", "go to line 120", "make this bold") and press
  Enter. It only does what this window can do right now; anything switched off
  here is refused with the reason, never swapped for the next nearest thing.
  Commands that close, clear or stop something ask first. Exiting, signing in,
  sending, deleting and settings are never done from a sentence, and you are
  told where they are. When it is not sure, a Did You Mean list shows each
  choice with its key. "Undo that" and "do that again" work on the box's own
  last actions. It is free, works offline, and nothing typed leaves the
  computer.
- **What Can I Say Here? (Ctrl+Alt+Shift+F1)**, in the Help menu: everything
  this window can do right now, by menu, with one way of saying each and its
  key. Enter does the one you choose. Typing "what can I say" in the box opens
  it too, and "what can I say about bookmarks" narrows it.
- **F11 is commands only and never starts or stops dictation.** Speak a
  Command, which was on F11, is now **Next Phrase Is a Dictation Command** on
  the Dictation menu, with no key. Dictation keeps Ctrl+F11.
- QUILL Lite runs QUILL's Command Key, from the same shared code, on the same
  keys.

### GitHub Workbench Mode and Clone Repository (2026-11-08)

- View > GitHub Workbench Mode (Alt+V, then K) is a check item, per window.
  With it on, a GitHub menu (Alt+G) sits after Tools, File's three GitHub rows
  move into it, and turning it off puts them back. It's QUILL's menu less
  QUILL's own rows, built from the same table, so the letters match.
- The GitHub menu opens Inbox, My Work, Notifications, Issues and Pull
  Requests, Actions Runs, Releases and Explore GitHub in one step, and starts
  with Leave Workbench Mode. It works in the empty window too.
- File > Clone Repository... (Alt+F, then Y) copies a repository to your
  computer with Git for Windows, using your signed-in account for a private
  one without writing the token anywhere. Afterwards it offers to open a file.
- Turning the mode on or off says one sentence, and nothing else in it speaks.
- The Copilot and free AI sign-in codes now say "dash" as a word.

### The Problems pane lists every open document (2026-11-08)

- View > Problems > This File Only or All Open Files, F in the pane's list,
  or the pane's Files chooser switches between this document and every open
  window's problems; Problems pane lists all open files at first, in
  Preferences, is the default. Each row names its document and Enter brings
  it forward.


### The Problems pane checks on save (2026-11-08)

- While the pane is on, saving checks the document again, and a Check after a
  pause box (off by default) checks it when you stop typing. Only a changed
  count is said. QUILL's pane, shared.


### Word Prediction knows your project (2026-11-08)

- After the file's own names, Word Prediction adds names from the other code
  files in the project, read in the background. QUILL's code, shared.

### Word Prediction knows your code (2026-11-08)

- In a code file, Word Prediction offers the file's own names, nearest first,
  each said with its kind: "8 suggestions. count_words, function". QUILL's
  code, shared.


### Word Prediction (2026-11-08)

- Edit > Word Prediction... (Ctrl+., Alt+E, then W) suggests the word you're
  typing from the spelling dictionary and your document, plus Markdown and
  HTML tags. Up and Down say each one, Enter or Tab inserts it, and Escape
  closes the list without changing your text. It's QUILL's list, from the
  same shared code, on QUILL's key.


### The Problems pane (2026-11-08)

- View > Problems > Show Pane (Alt+V, P, S) docks the problems Check This File finds
  under the document, in every open window, and QUILL Lite remembers whether
  it's on. While it's on, Check This File fills it instead of opening the list.
- F6 goes from the document to the pane, then to the status bar. Enter on a
  row goes to the problem, Escape goes back and leaves the pane open, and the
  Show and Source choosers narrow the list.
- It's QUILL's pane, from the same shared code, on the same menu.

### Sign In with GitHub (2026-11-08)

- Manage GitHub Accounts (Alt+F, then H) has Sign In with GitHub... as its
  first button, and the default while no account is saved: a short code goes
  on the clipboard, github.com/login/device opens, you paste the code and
  approve QUILL Lite. No personal access token to make.
- A code that expires, a request declined on GitHub's page, Cancel and a lost
  connection each end in one plain sentence, and nothing is saved.
- Add Account is now Add Token (Advanced)..., for fine-grained or limited
  tokens. It's QUILL's window and QUILL's code, so both editors changed
  together.

### The guides, from every download (2026-11-08)

- Help > Open User Guide (Ctrl+Shift+F1, the same key as in QUILL) opens this
  guide in your browser, and Help > Open GitHub Guide (Alt+H, then I) opens the
  GitHub Guide. Both work with no document open too. Before this, no Help
  command opened either guide.
- Pressing F1 in GitHub Items, Explore GitHub or the review window offers an
  Open GitHub Guide button.
- The Compact installation now includes the documentation, as the portable copy
  always has, and the Start menu has a QUILL Lite GitHub Guide shortcut.
- The download page lists the GitHub Guide beside the user guide.


### GitHub Workbench: review threads, Explore and job logs (2026-11-07)

QUILL Lite's shared GitHub Items window now includes Explore, saved global
searches, My Work, repository discovery, PR thread resolution and exact diff
line targeting, and workflow job logs. The same keyboard and context-menu
patterns are described in the QUILL [workbench reference](https://www.quillforall.org/docs/workbench-reference.html).

### GitHub: Copilot, commit comments, gists and queue summaries (2026-11-07)

- The review window's pull request context menu has Request Copilot Review, and
  an issue's context menu in GitHub Items has Assign to Copilot, which checks
  first and says plainly when Copilot's coding agent is not available.
- A commit's context menu has Commit Comments: read them as author, date and
  text, and post one on the whole commit or on a file line.
- Explore's My gists view has New Gist, starting from the document or its
  selection, Edit Gist, Star Gist, Unstar Gist and Delete Gist.
- The attention queue says where each pull request stands in one sentence,
  read for the whole queue in one request.

### Sign in to GitHub from QUILL Lite (2026-11-07)

- File > Manage GitHub Accounts... (Alt+F, then H) adds, switches and removes
  GitHub accounts. It's QUILL's own window and QUILL's own code, and the two
  editors share the accounts. Before this you could only sign in from QUILL.
- When no account is saved, the GitHub Workbench says so and offers Manage
  GitHub Accounts first. Continue as Guest still opens it for public
  repositories.
- Export as HTML has no access letter in the File menu any more; its key,
  Ctrl+Alt+Shift+End, is unchanged.

### A complete GitHub guide (2026-11-07)

- The GitHub Guide for QUILL and QUILL Lite ships as chapters of the user
  guide (`guide/lite-github-guide*.md`): getting around the GitHub windows,
  issues, pull request review, what failed in a run, files, releases,
  discussions, security alerts, troubleshooting, and a keyboard reference
  for every window, with notes where QUILL Lite differs from QUILL.
- Chapter 3's GitHub section is now a short summary that links to it.

### GitHub search, releases, housekeeping and rate limits (2026-11-07)

- Explore searches code, commits and repositories, reads a repository's
  Insights and community profile as sentences, and lists Actions caches and
  secret and variable names (never values).
- A Repository Actions submenu syncs a fork, sets topics, changes the watch
  level, archives, makes a repository from a template and deletes one once you
  type its name. People rows have Follow and Unfollow.
- Releases can be edited and published, and files uploaded (with progress at
  25, 50 and 75 percent) or deleted.
- An issue's Housekeeping submenu locks, transfers, pins, sets the issue type
  and reorders sub-issues (Alt+U, Alt+D).
- Ctrl+Shift+L says GitHub's remaining allowance. Unchanged refreshes say so and
  cost nothing, and a request to slow down is said once.

### Paste Copied Files, saved replace jobs and fields in abbreviations (2026-11-07)

- **Paste Copied Files...** (Edit > Clipboard, Alt+E, B, D) pastes the text, or the full
  paths, of files copied in File Explorer. Word documents and PDFs come in as
  their words. Files over 5 MB, folders and pictures are left out and named.
- **Edit > Replace Jobs** (Alt+E, J): **Run Replace Job...** and **Manage
  Replace Jobs...** keep named lists of find-and-replace steps and run one on
  the selection or the whole document as one undo step. Three starter jobs.
- **Fields in abbreviations.** `${field:Name}`, `${input:Name}` and
  `${choice:Label|a|b}` ask before the text goes in, in the same form QUILL
  uses, from Snippets and when you type the short form.
- **Translate** in the AI window says so when the answer comes back the same
  as your text, instead of showing it as a translation.
- QUILL has all of these from the same code; QUILL also gains keys for What's
  New and its keyboard reference.

### GitHub repository files, milestones, discussions and security triage (2026-11-07)

- Files... (Alt+F) in the GitHub Items viewer browses a repository at any
  branch, tag or commit, shows files and READMEs, and opens a file as a new
  untitled document. History and Blame (runs, with Alt+N and Alt+P) come with it.
- Milestones are listed in words and can be created, edited, closed and
  reopened; Batch... sets a milestone or adds assignees.
- Explore opens a discussion as a thread, with replies, answers and polls, and
  starts new discussions. Security alerts can be dismissed with GitHub's own
  reasons and reopened.

### GitHub pull request review, line by line (2026-11-07)

- Review opens with the pull request in one sentence, said once, and never
  calls it ready on partial data.
- Diff lists Patch lines (Alt+P), marked with words or symbols (Alt+M).
  Comment on This Line (Alt+L) and Comment on Lines (Alt+S) add a comment to
  your review or post it now; Suggest a Change writes a suggestion block.
  Copy Diff (Alt+C) and Open Diff in Default App (Alt+O).
- Changed since my last review (Alt+L), Timeline (Alt+T) and reactions by name
  come from the same shared windows as QUILL.

### GitHub notifications, failed runs and merge automation (2026-11-07)

- The shared GitHub windows triage notifications: Explore's notifications view
  says the unread count, says why each one arrived, and has Mark Done (Alt+D,
  or Delete), Unsubscribe (Alt+U), Mark All Read (Alt+A) and Include read
  notifications (Alt+I). Enter opens a pull request in Review or an issue in
  Items and marks it read.
- What Failed (Ctrl+Shift+W on a workflow run, Alt+F in Jobs and Logs) is one
  plain text of failed jobs, steps, annotations and last log lines.
- Workflow runs can re-run only failed jobs, be cancelled, deleted, approved
  from a fork, and have pending deployments approved or rejected. Jobs and
  Logs re-requests a check (Alt+C).
- Review's Auto-Merge and Queue button (Alt+A) turns auto-merge on or off and
  adds a pull request to the merge queue or takes it out.

### GitHub workbench (2026-11-05)

- File > GitHub Workbench... (Alt+F, then G) opens the same GitHub Items
  viewer as QUILL, with the same consent, token store, and review actions.
- Pull requests have an expandable file, conversation, and checks outline.
  Ctrl+R replies to a selected thread; Shift+F10 opens node-specific actions.
- The Items list and details field have context menus for review, diff,
  comparison, copy, favorites, and relevant write actions.
- The complete interaction model is in the [GitHub tutorial](https://www.quillforall.org/docs/08-github-inside-quill.html).

### Hear the clipboard, the time and what is open (2026-11-06)

- **Say Clipboard** (**Alt+Shift+Home**, Edit > Clipboard) reads what is on
  the Windows clipboard without pasting it: the text (the first 2,000
  characters of a long piece, then how many more), or, for files copied in File
  Explorer, how many and their names. A quick second press spells the text
  letter by letter, or gives each file's full path; a quick third press opens a
  read-only Clipboard window to read it line by line.
- **Append Selection to Clipboard** (**Alt+Shift+End**) adds the selection to
  the end of the clipboard's text on a new line, and says how much it holds.
- **Save Clipboard to File...** (Alt+E, B, F) and **Clear Clipboard** (Alt+E,
  B, B) have no key. One saves the clipboard's text as a UTF-8 file under a
  dated name; the other empties it, which is worth doing after copying a
  password.
- **Say Time and Date** (**Alt+Shift+Space**, Tools menu): the time, and on
  a quick second press the date in full.
- **Say Windows Open** (**Ctrl+Shift+Space**, Window menu, Alt+W, S): how many
  documents are open, and on a quick second press their names, with the one
  in front marked "(current)".
- **Help > Copy Log** (Alt+H, L) puts this session's `quill.log` on the
  clipboard as a file and as its path, so it attaches to an email or pastes
  into a support form as its location.
- Every press answers at once; a quick press is one within half a second. The
  four clipboard commands sit at the top of Edit > Clipboard (Alt+E, B), above
  the copy tray. QUILL has all seven, from the same code, on the same keys.

### Nemotron keeps its last word (2026-11-06)

- Shared with QUILL: Nemotron gets twice as much quiet after you stop
  speaking, so a short phrase no longer loses its last word ("choose one"
  came back "Choose." on 60 of 335 short commands; most now come back whole).
### Navigate > Code: blocks, indentation and Check This File (2026-11-06)

QUILL's new Navigate > Code submenu, with the same rows, letters and keys, from
the same code.

- **Next Block** and **Previous Block** move a paragraph at a time, and in an
  HTML document between headings and landmarks (`header`, `nav`, `main`,
  `aside`, `section`, `article`, `footer`, `form`, and anything with a landmark
  role). No key, as in QUILL.
- **Next Indent Change** (Alt+Shift+PageDown) and **Previous Indent Change**
  (Alt+Shift+PageUp) jump to the next line, skipping blank ones, indented
  differently from yours, and say how far in it is.
- **Check This File...** (Ctrl+Alt+/) checks a Markdown or HTML document and
  lists every problem with its line and column: heading levels that skip,
  pictures without alt text, empty links and links to missing files in
  Markdown; unclosed and mismatched tags and duplicate ids in HTML. **Next
  Problem** (Ctrl+Alt+.) and **Previous Problem** (Ctrl+Alt+,) step through
  them and say each one. QUILL checks code and data files as well.
### The WordPress key on every keyboard layout (2026-11-06)

- `Ctrl+Alt+Shift+Grave` now finds the grave key by where it sits, the key
  above Tab, not by the character it types. On a German, French or Nordic
  layout that key types `^`, `²` or `§`, and the WordPress key used to need a
  US layout there. It is the same shared check QUILL uses for its QUILL key
  (#1753).
### Document Statistics, pressed twice (2026-11-06)

- View > Document Statistics (Ctrl+Shift+G) still says words, lines and
  characters at once. Press it twice quickly to add paragraphs, sentences,
  sentences over 30 words, the reading time and the reading grade. Both
  presses count the selection when there is one. Shared with QUILL, which says
  the same words on the same key. The first press now gives lines before
  characters, as QUILL always has.
### Searches that say more (2026-11-06)

- Shared with QUILL: Go To Anything (Ctrl+Alt+Shift+A), including its `#`
  heading search, Insert > Markdown Tag, Insert > HTML Tag and both lists of
  Move Section To now understand a small query. `&` needs both words (two words
  side by side mean the same), `|` takes either, `!` leaves a word out, `*` and
  `?` stand for letters inside a word, and double quotes match exact text. `!`
  is read first, then `&`, then `|`.
- The File pattern of Search in Files and Replace Across Files combines
  patterns: `*.md | *.txt`, `* !*.bak`. The search text is unchanged.
- A search without any of `* ? & | ! "` works exactly as before. F1 in each
  search box gives a short reminder.
### Math as MathML in exported pages (2026-11-06)

- **File > Export as HTML...** (Ctrl+Alt+Shift+End) now writes equations in a
  Markdown document as MathML, from the same code QUILL uses. The page needs
  no script and nothing from the internet to show its math, and NVDA and JAWS
  read and navigate the equations with their own math support. Underscores
  inside an equation stay part of the equation instead of turning into
  emphasis. A formula that cannot be converted is left as its source text.
### Describe Formatting names the text colour (2026-11-06)

- In a rich text document, **Ctrl+Shift+D** (Format > Describe Formatting at
  Cursor) now names coloured text: "Calibri, 11 point, red, yellow
  highlight". Common colours are named exactly and other shades by the
  nearest common name. Uncoloured text, black text and the dark theme's page
  colour say nothing. The description is shared with QUILL.
### Replace All takes what you typed, and a missed backup is said (2026-11-06)

- **Replace all puts in exactly what you typed.** In Normal and Extended
  search, a backslash in **Replace with** is just a backslash. Replacing with
  `C:\new\reports` used to put a line break where `\n` was, and `\1` stopped
  Replace all with an error. With the **Regular expression** search mode,
  `\1` and `\2` still bring back the parts of the match, and a replacement
  naming a part the search does not have changes nothing and says "Nothing
  replaced" with the reason.
- **A backup that could not be written is said.** With timestamped backups on,
  a save whose backup failed now says "Saved notes.txt, but could not write a
  backup", on your braille display too, instead of the usual "Saved
  notes.txt". The file is saved either way, and the reason is in the log. This
  covers Word documents as well.

### First-page and even-page Word headers are named before a rich edit (2026-11-06)

- Shared with QUILL: a `.docx` whose header or footer appears only on the
  first page or only on even pages is now listed as "headers" or "footers" in
  the question QUILL Lite asks when it opens, and the first save writes the
  backup. Before, the file opened without a word and the header was gone after
  saving (#1756).

### Taking payments with your forms (2026-11-07)

- Chapter 16 of the guide, "Taking payments with your forms", goes through
  the whole process, from what you need to going live, including what the
  person paying hears with a screen reader. QUILL's guide has the same
  chapter.
- Shared with QUILL: Insert Payment Field's Amount help lists the form's
  amount fields; amounts finer than their currency and statement descriptors
  the plugin would refuse are refused before publishing; Test on Site says
  the test card or sandbox account to use; Responses say payments in words.

### Form payment integration (2026-11-06)

- Shared with QUILL: Insert Payment Field, Form Payments Setup and Verify
  Payment Setup, with Stripe default, optional PayPal, and test mode initially on.
- Publishing checks the site's payment capability, provider/webhook readiness
  and matching mode. Test on Site refuses live-payment checkout. Responses
  display payment metadata, refresh site status on confirmation and export to
  CSV/Word. Credentials and charging remain in WordPress.
- Requires the separate QAF plugin to implement payment contract version 1;
  plugin deployment and live checkout acceptance are not part of this update.

Testing build: **2.0.0 (build 1)**. It has not been published yet; the last
published version is 1.1.2.

QUILL Lite 2.0.0 is the first release since 1.1.2, and it is a big one.
Everything below is new or changed since 1.1.2, grouped by subject with the
biggest first: WordPress, Forms, the Developer profile and project tasks, the
Command Palette in every profile, page breaks on Ctrl+Enter, Choose Your AI
with GitHub Copilot and Codex, AI help, tables in every kind of document, a
thesaurus and two dictionaries, spell check that reads only what you wrote,
Word documents and PDFs, Find in Open Documents and folder search, dictation
and transcription, Activity and Repeat Last Result, and release channels.

### WordPress

If you look after a WordPress website, QUILL Lite now writes, opens, checks
and publishes its pages and posts, and looks after the site itself. It is the
**WordPress** area in Customize Features: on in Recommended, Everything and
Developer, and off in WordPad and Notepad, which never had a way to publish to
a website. QUILL has the same commands in the same places, from the same
shared code. The WordPress and Forms guide covers every command step by step:
https://www.quillforall.org/docs/wordpress-forms-guide.html

#### Connecting your sites

- **As many sites as you look after**, self-hosted or on WordPress.com.
  **File > WordPress > Connect a Site...** adds one, **Sites...** lists them
  and sets the default, and **Switch Site...** chooses the one you are
  working on.
- **Sign in through your browser.** **Get Password with My Browser** opens
  your site's own Authorize Application page. You approve QUILL there, and on
  a current WordPress the application password comes straight back to QUILL
  Lite. On an older site, WordPress shows the password with a Copy button,
  and QUILL Lite waits on one Paste field, offering the password when it is
  already on the clipboard. If the site has application passwords turned
  off, you are told so.
- **Or paste one yourself.** Type the address, your username and an
  application password you made in WordPress. Either way, QUILL Lite checks
  the password with the site before saving it, so a wrong one is caught
  straight away, in words, and not at your first Publish.
- **Passwords are kept in Windows Credential Manager**, never in a settings
  file. Sites says which password QUILL Lite uses for each site, and **Sign
  Out This Site** takes exactly that one away on the site itself.
- **WordPress.com.** A WordPress.com plan that allows plugins connects with
  an application password at the site's own address. The direct WordPress.com
  sign-in waits on QUILL's registration with WordPress.com; until then,
  choosing it says so plainly.
- **Works with WordPress 7.1**, which no longer gives its version in the REST
  index: QUILL Lite reads it from the site's feed instead, so the password
  can still come back by itself when you connect.
- **Only sites you add, only over HTTPS.** Every refusal from a site comes
  back as one sentence naming the site.

#### Writing and publishing

- **New Page, New Post, Open Page or Post, Open by Web Address and Open Local
  Draft**, in File > WordPress. Open lists your site's own kinds too (events,
  recipes, or whatever your theme or plugins add) beside Posts and Pages, and
  Enter opens the selected one. Restore from Trash is in the Open list. Open
  by Web Address opens a page from its address, so you can fix a sentence you
  just read on the site.
- **Three saves, kept apart.** **Ctrl+S** only ever saves on this computer.
  **Save Draft to Site** sends a draft nobody else can see. **Publish or
  Update...** runs **Check Before Publishing** first, for missing
  alternative text, vague links and skipped heading levels, and then asks,
  naming the site.
- **Nobody's work is overwritten.** If someone else changed the page while
  you worked, nothing is sent until you choose; **Compare with Site** shows
  the two side by side.
- **Scheduling.** **Schedule Publish...** asks for a date, a time and a time
  zone, the site's own first, and on a scheduled item offers Change the
  Schedule or Publish Now.
- **Autosaves and working offline.** While a WordPress document is open it is
  autosaved every two minutes, on this computer and as your account's
  autosave on the site, and Open offers an autosave newer than the site's
  copy. A send that gets no answer re-reads the site before offering Try
  Again, so nothing is created twice. A site that cannot be reached gets your
  sends queued, retried every two minutes and announced when they go through.
- **Revisions.** **Previous Versions...** lists the versions kept on this
  computer, the site's own revisions and its autosaves, newest first; read
  one, copy from it, or restore it. **Move to Trash...** asks first, naming
  the page and the site.
- **Properties...** holds the page's details, such as its excerpt,
  categories and tags, a reading-level line, and the custom fields your
  site's plugins register; **Custom Fields...** and **Plugin Fields...** open
  those on their own.
- **Send and Copy.** File > WordPress > Send and Copy sends any document to
  WordPress, publishes to another of your sites, duplicates a page, sends a
  folder of documents as drafts, and downloads your writing.
- **After a new page is published**, QUILL Lite offers once to add it to a
  menu.
- **Insert > Link to a Page on This Site...** Pick one of the site's
  published pages or posts, and the link goes in, named by what you selected
  or by the page's title.
- **Fixed before release: a new page lost track of itself when first sent.**
  The first Save Draft to Site or Publish moved the page's file out from
  under the window. It now stays where it is.

#### Blocks, made plain

- **A page reads as plain writing.** Paragraphs, headings, lists, quotes,
  pictures, tables and code are ordinary Markdown. Buttons, columns, groups,
  details and embeds are short `:::` fence lines you can read and type, such
  as `::: button "Book a session"` followed by its address.
- **Anything else is an island.** A plugin's block, or anything QUILL Lite
  cannot turn into Markdown and back exactly, is one protected line that goes
  back to the site byte for byte. Opening a page and sending it back never
  changes a block you did not edit.
- **Insert > WordPress Block...** with your site's patterns and synced
  patterns, WordPress.org's free patterns, and a short form for each block.
- **Edit > WordPress:** Next Block, Previous Block and Where Am I say each
  block's kind, place and first words; Hear Where a Link Goes and Fix Link
  Text work on the link at the caret.
- **View > WordPress Blocks...** moves, duplicates, removes, changes and
  groups blocks, one Undo step each, without touching the rest of the page.
  **Preview Blocks** reads what your site makes of its blocks without saving
  anything.
- **Format > WordPress > Block Settings...** shows the theme's own colours
  and sizes by name, with the contrast of each colour. Image Size and Mark
  Language are beside it.
- **Block notes.** View > Block Notes and Insert > Note on This Block join in
  the block editor's notes.

#### Pictures and the Media Library

- **Tools > WordPress > Media Library...** lists everything on the site, with
  Used In, Attach to This Page or Post, Set as Featured Image, Suggest Alt
  Text and Describe Image. Enter plays a sound or video file and inserts
  anything else. A suggestion only fills the field; you decide what is saved.
- **Insert > Picture from the Media Library...** and **Picture from This
  Computer...**, with the library's own sizes offered.
- **Tools > WordPress > More Media:** Upload Files (many at once, with
  duplicates caught first and progress spoken), Upload from Web Address,
  Paste Image (a picture on the clipboard is uploaded and inserted), Upload a
  Large File in pieces, Regenerate Sizes, Make a Smaller Copy (the original is
  never replaced), Edit a Picture on the Site (turn or crop it into a new
  one), Site Logo with a named confirmation and Restore Earlier, and Preview
  and Review, which tries a picture or logo width on a copy of the page.
- **Alt Text Review** checks every picture in the page, and **Alt Text for
  the Whole Library** works through the whole site.
- **The Picture Maker**, shared with QUILL Studio, makes a picture from a
  description, can suggest one from the page, and inserts it with an upload.
- **Media for listening.** More Media has Captions for Video, Transcript for
  Audio, Make a Listening Version, Name Embeds, and Publish a Document as a
  Page for a PDF or Word file. Captions, transcripts and listening versions
  are made on this computer.
- **Listen and watch.** Play a sound or video file straight from the Media
  Library, streamed from the site, with the same player keys as Quill Media
  Player and captions read on request. View > Play Media Here plays the one
  at the caret, and Open in Quill Media Player hands it to the Player.

#### Checking a page the visitor's way

- **Check This Page** runs the published page through axe-core 4.14.0, which
  ships with QUILL Lite, in a hidden Edge or Chrome you already have. Each
  problem gets a plain explanation and Go to It, and dead links are found
  too. Nothing is downloaded.
- **Check the Whole Site...** checks every page and post, groups the problems
  with counts, and offers Fix in Bulk for the safe fixes, with a preview, one
  confirmation and **Undo Site Fix**.
- **Contrast and readability.** Palette Report checks every colour in the
  theme against every background, Style Variations gives each look's colour
  check, Block Settings gives the contrast of each colour, and Properties has
  a reading-level line. **In Short...** writes a plain summary.
- **Visual Review...** describes what a sighted visitor sees on the published
  page, on a desktop and a phone, and says what it will send to the AI before
  it sends it.
- Also in Tools > WordPress: Site-wide Find and Replace, Write an
  Accessibility Statement, and Mark Language.

#### Running the site

- **Comments...** with every status, replies under the comment they answer,
  Edit, Approve All and many comments at once. The number waiting is spoken
  the first time you use a site in a session.
- **Categories and Tags...**, which you can convert, tidy when unused, and
  make the default. The category and tag lists are separate check boxes, so
  your screen reader says whether each one is checked.
- **Menus...** and Navigation as a readable tree, with **Menu History**.
- **Site Check** runs every Site Health test; **Site Settings...** includes
  the site icon.
- **Tools > WordPress > Design:** Style Variations and Site Styles.
- **Tools > WordPress > Manage:** Users and Application Passwords; Plugins,
  Themes, Fonts and Synced Patterns; Widgets, Site Map and Template Outline;
  Bulk Edit with Undo, and Page Order; Previous Looks, Space Used and a copy of
  the site's design; AI Abilities, off until you turn each one on; and Sign
  Out This Site.
- **Plugin Extras** for The Events Calendar, WooCommerce and SEO plugins.
- **Your Sites:** Coming Up and What Changed on My Sites, across every site.
- **Every window knows your role first.** It says what it cannot do, instead
  of offering a button the site would refuse. Anything that changes many
  items is one confirmation naming the count and the site, and can be undone.

#### Where the commands are, and their keys

- **Where Word keeps them.** File > WordPress holds what is about the whole
  page or the site. Inside a page, Insert, Format > WordPress, View and Edit >
  WordPress hold the page commands, which are dimmed unless a WordPress page
  or post is in front of you; reached another way, they say why. The checks
  and the site's upkeep are in Tools > WordPress.
- **The WordPress keys.** Press **Ctrl+Alt+Shift+Grave** (Grave is the key
  below Escape), then one letter: **O** Open, **P** Publish or Update, **D**
  Save Draft to Site, **M** Media Library, **S** Switch Site, **W** Open by
  Web Address, **K** Check Before Publishing, **U** Upload Files, and the
  File > WordPress letters for the rest. The menus show each key.
- **Alt+F, W opens File > WordPress.** Print Preview gave up its W and has no
  access letter now (every letter of its name is taken in File); its key,
  Ctrl+Alt+Shift+P, is unchanged.
- **Every WordPress field is read by its own label.** The label used to come
  after its field, so a screen reader could read a field with the label meant
  for the next one.
- **Seven guided WordPress lessons** in Help > Tutorials: connecting your
  site, writing and publishing a post, opening a page by its web address to
  fix a sentence, pictures with alternative text, Check Before Publishing,
  previous versions, and comments.
- **QUILL Cast, QUILL Studio and Quill Converter** can send episodes and
  files to your site through the same code.

### Forms

Write accessible forms (contact forms, sign-ups, surveys, registrations) as
plain text, check them, try them yourself, and put them on your website or on
paper. It is the **Forms** area in Customize Features: on in Recommended,
Everything and Developer, off in WordPad and Notepad. QUILL has the same
commands in the same places. The WordPress and Forms guide has the whole
story: https://www.quillforall.org/docs/wordpress-forms-guide.html

- **One form definition, shared with your site.** A form is a JSON form
  model, the same one the **QUILL Accessible Forms** plugin for WordPress
  (formerly BITS Accessible Forms) keeps. In QUILL Lite you read and write it
  in its readable face, the **QAF form language**: one line per question,
  with its type, label and options in words. Forms are saved as `.qaf` files,
  and older `.bfl` files still open.
- **File > New Form...** starts from a template: Blank, Contact form, Event
  registration, Membership renewal, Survey, Accessibility feedback or
  Volunteer sign-up. Each question about a person already carries its
  autofill hint.
- **Insert > Form Field...** adds a question: you choose its type from a
  list, then give it a label and, where it has them, its choices.
- **View > Form Outline...** lists the form's pages and questions, and moves
  or changes a question, one Undo step each.
- **Format > Form Rules...** reads every rule as a sentence, such as "Show
  Phone number when Contact me by is Phone", and lets you add and change
  them. A rule's answer matches however you type it: "Phone", "phone" or
  "PHONE" all name the Phone choice.
- **Tools > Forms > Check This Form...** says what to fix, one sentence each,
  with Go to It: what the form language could not read, what the form model
  does not allow, missing labels and autofill hints, long choice lists, and
  anything the plugin would read differently.
- **Fill It In Yourself...** walks you through the form as a visitor would,
  in each of its languages, one page at a time, with the rules showing,
  hiding and working things out as you answer. Submit sends nothing; it says
  what would have been sent.
- **Form Properties...** holds everything that is not a question: the title
  and description, the language, the submit button's words, the message
  visitors read after sending (or an address to send them to instead), and
  whether visitors can save a long form and come back to it.
- **Forms on your site.** With QUILL Accessible Forms on your WordPress site:
  **Publish Form...**, **Insert Form Into Page...**, **Test on Site** and
  **Responses...**, which reads what people sent, newest first, with Read,
  View, Find, Mark, Delete, and exports to CSV or Word. Responses are read
  only while the window is open and are never written to a log. A site
  without the plugin can still use a form saved as a web page.
- **Forms on paper and elsewhere.** Save As Web Page (a standalone accessible
  page), Save As Word Document, Save As Large Print, and Save As
  Braille-Ready Text.
- **AI, if you want it.** Draft a Form, Plain Language and Suggest Autofill
  Hints help with the wording, and Summarise Responses asks before it sends
  anything. Each uses the AI you chose in Choose Your AI.
- **Forms read back exactly as written.** Very large and very small numbers
  in rules and calculations are written in plain digits, rounding matches the
  site to the last digit, and priced choices use the short form.
- **Nothing you add is lost.** A question added at the top of a page is kept
  when the form is saved, and choice lists from a library show in Fill It In
  Yourself.
- **No keys yet**, each command with its reason: writing a form is
  occasional, and no key is free in both editors. Every command has a menu
  letter, and every one is in the Command Palette (Ctrl+Shift+P).
- **Seven guided Forms lessons** in Help > Tutorials, from starting a form
  from a template to reading its responses on your site.

### The Command Palette in every profile, with everything in it

- **Every profile keeps the Command Palette (Ctrl+Shift+P).** The WordPad and
  Notepad profiles used to switch it off. But the palette is how you find a
  command when you do not know its key, so it stays. WordPad now keeps 6 of
  the 24 areas, and Notepad keeps 3.
- **It reaches every command and every menu item.** It already listed every
  command in QUILL Lite's table, each with its key beside it. Now it also
  lists the rows the menus build as you work: each open window from the
  Window menu, and each file in Open Recent, named by the menus they sit in.
  The WordPress, Forms and project commands are all there, so a command with
  no key of its own is never more than a few letters away.
- **It only offers what will work.** The list is built for the document in
  front of you, and every command runs through the same Read-Only Guard as
  its menu row and key.
- **It moved from View to Tools**, first in the menu, where QUILL keeps it,
  so the same command is in the same place in both editors. Ctrl+Shift+P is
  unchanged.
- **Its row in Tools has no access letter any more.** Its L was also Look Up
  Word's, so one of the two never answered. Ctrl+Shift+P still opens it.

### Agentic coding: project tasks in the Developer profile (2026-11-04)

Project tasks with an AI, in the new Developer profile. QUILL gets every one
of these in the same change, from the same code.

- **A Developer profile, the fifth.** Recommended plus a new **Coding** area:
  20 of the 24 areas. Coding is off in every other profile, Everything
  included, and an upgraded install starts with it off.
- **Do a Project Task, in the Developer profile.** **File > Open Project
  Folder...**, then **Ctrl+3** works on the whole folder rather than one
  document. The AI plans and reads, then proposes changes to several files;
  **Review Changes** shows each one with line numbers, and nothing is written
  until you accept it.
- **Commands ask first.** **Run This Command?** shows the exact command, with
  a warning when QUILL Lite sees a risk. Test results come back as one
  sentence. **Commands Allowed in This Project...** (Tools) is your own list,
  kept in QUILL Lite and never in the project, with an off-by-default bypass.
- **Undo Last Agent Turn** and **Stop Agent** are in **Edit > Agent Work**.
  Undo puts every file back. When it refuses because you edited a file since,
  it opens that file as it was before the turn, so you can look before you
  lose anything. Stop ends a running command whole.
- **Coach mode** has the agent teach while you type the change yourself.
  **Explain Last Turn** (Tools > AI) says what it changed and why.
- **Engines:** GitHub Copilot and Codex, and on your own key Claude, or
  Ollama on this computer, which is practice mode and sends nothing. Engine
  Tools for This Project is opt-in. The Claude engine really runs with no
  tools of its own: it passes `disallowed_tools=["*"]` rather than
  `allowed_tools=[]`, which hid nothing.
- **The project boundary and your secrets.** The agent works only inside the
  project folder, and files that hold secrets are hidden from it. Agent notes
  (`AGENTS.md`, and Copilot's, Claude's, Gemini's and Cursor's files) are
  asked about once per project.
- **Each project command is where you would look for it:** File, Edit >
  Agent Work, View (Agent Task Transcript, Agent Command Output), Tools and
  Tools > AI, as in QUILL, and only in the Developer profile.
- **A Project cell in the status bar,** shown only while a project is open.
- **F1 in every project window,** as in QUILL.
- **A tutorial, Your first project task,** in the Developer profile only.
- **Practice mode's call to Ollama goes through QUILL's one network check,**
  like every other address QUILL Lite opens.
- **The shared project-task core is checked and tested,** the same code QUILL
  uses: the project boundary and hidden secrets, reviewed edits, Undo Last
  Turn, commands that Stop ends whole, and test results in one sentence.
- **Documented** in a new user guide section, "Coding: project tasks, in the
  Developer profile", the profiles chapter (now five), the PRD, the release
  notes and the announcement.

### Page breaks with Ctrl+Enter (2026-11-03)

- **Ctrl+Enter inserts a page break, as in Word.** In a Word or Rich Text
  document it is a real page break that is kept when you save; in Markdown
  it is the `::: pagebreak` line, which becomes a page break when you export.
  It is on the Insert menu in QUILL Lite and the Format menu in QUILL.
- **Word page breaks are kept.** Opening a Word document used to turn each
  page break into an empty line, so saving it removed them all. They now
  open as page breaks and are saved as page breaks.

### AI menu, own key and silent commands (2026-11-03)

- **One AI menu, the same in every app** (2026-11-03). The AI menu now reads in four groups, in the same order in every QuillVille app: the ways to ask; what this app's AI does; Which AI Am I Using and Choose Your AI; and **Accounts and Usage**, a submenu holding Use My Own AI Key, Use My ChatGPT Subscription, Usage and the Privacy Agreement (and, where the app has them, Connect or Sign Out and Web Searches Left). Every command keeps its key wherever it now sits.
- **Your own key is not only OpenAI** (2026-11-03). Before you have saved a key, Choose Your AI's own-key row now names every service it can use: OpenAI, Google Gemini, Anthropic Claude, OpenRouter, Ollama Cloud, a service of your own, or Ollama on this computer, which is free and sends nothing. It used to say only OpenAI.
- **A command is never silent** (2026-11-03). In a new or plain document, keys for commands that need formatting or Markdown, such as Ctrl+B for Bold or a heading key, used to do nothing and say nothing, because their menu rows are dimmed there. Now each one says why it cannot run, such as that the document has no formatting or that the command needs a Markdown or HTML document. Select All in an empty document says the document is empty.

### Choose Your AI: your plan, GitHub Copilot, Codex or your own key
- **Choose Your AI** (**Ctrl+4**, Tools > AI) is one window for where your AI
  comes from: QUILL's free AI, your ChatGPT plan, your GitHub Copilot, Codex,
  or your own key. Each row says "in use", "signed in" or "not set up", one
  line says what it can do, who gets your text and what it costs, and one
  button follows the row: **Use This**, **Sign In...** or **Sign Out**. It
  speaks only what happened, such as "Now using My ChatGPT plan." Use My Own
  AI Key (Alt+F2), Use My ChatGPT Subscription (Alt+F5) and Connect or Sign
  Out (Ctrl+Alt+Shift+F10) keep their keys and open this window on their row.
- **GitHub Copilot** signs in with a short code from GitHub, spaced so your
  screen reader reads it one character at a time and already on the
  clipboard. Copilot Free works too. The Copilot engine ships inside QUILL's
  shared runtime, so there is nothing else to install.
- **Codex** runs on your ChatGPT plan with the same sign-in, so once you are
  signed in it is one key away.
- **Which AI Am I Using** (**Ctrl+8**) says in one line which AI is in use, the
  model and one thing about usage; pressed twice quickly it opens Choose Your
  AI. The status bar's **AI** cell says the same thing shorter.
- **Usage** (**Ctrl+Alt+Shift+F9**) is one list, all text, with a sentence for
  each AI you have set up and whose count it is.
- **Do a Document Task** (**Ctrl+3**) hands a job with several steps to GitHub
  Copilot or Codex: "Fix the heading levels, then build a table of contents."
  Before any step that changes something, **Allow This Step?** asks, and every
  edit goes through **Review AI Changes**, each one undone with Ctrl+Z.
- **Propose Alt Text** (**Tools > AI**) opens that window with the request
  typed in: alt text for every picture in the document that has none, one
  picture at a time, each through Review AI Changes. On an AI that can see, it
  asks before sending a picture, and only pictures on this computer are sent.
- **Commands say what they need.** When the AI in use cannot do something, the
  command keeps its place and key, its name says what it needs, such as "(needs
  Copilot or Codex)", and pressing it offers to switch rather than failing.
- **Nothing switches by itself.** Sign out of the AI in use and no AI is in
  use until you choose one; the next AI command says "No AI is in use. Choose
  one." A missing key, an ended sign-in or a reached limit is said once, and
  nothing is sent, retried or sent somewhere else.
- **Plan Options...**, beside the ChatGPT plan's row, holds Allow web search
  and Forget on This Computer. The Copilot row says "not available yet" until
  a build carries QUILL Lite's own GitHub registration. Codex's single
  requests go straight to the plan; the Codex program starts only for a task.
- Ask About an Image, Tidy Dictated Text and the AI dictionary work on any AI
  that can do them, Copilot included. Disconnecting this computer from the
  free AI is Delete (or Sign Out) on its row in Choose Your AI; the Usage
  window no longer has Sign Out This Computer. Every answer is text.
- QUILL has all of this on the same keys, from the same shared code.

#### Your own key, and your prompts, shared with QUILL
- **More providers in Use My Own AI Key** (Alt+F2): Anthropic Claude,
  OpenRouter, Ollama Cloud and a custom OpenAI-compatible service, beside
  OpenAI and Google Gemini, and **Ollama on this computer**, which needs no key
  and says "Runs on this computer. Nothing is sent." QUILL got exactly the same
  list in the same change, from its AI Hub, so a key saved in either editor
  works in both.
- **Your saved prompts are the family's.** The Prompt Library reads QUILL's
  `prompts.json`. The prompts QUILL Lite kept in its own folder are brought
  into it once, in the background, the first time this version starts; the old
  file is kept as it was for one release. Nothing is written to QUILL's folder
  on a computer without QUILL until there is a prompt to keep.

### AI help

- **Keep some words of an AI change and drop others**. In **Review
  AI Changes** (the AI Result window's Review Changes), when one change holds
  two or more word edits -- usual in prose, where a change is a paragraph -- a
  second list, **Words in this change** (**Alt+W**), shows each edit with the
  sentence it is in. Press **Space** to drop one and keep your original words
  there while the rest of the change still goes in. Example: of "quick" to
  "rapid", "jumps" to "leaps" and "very" to "rather", uncheck the first and
  choose Apply Checked; you get "The quick brown fox leaps..." and hear
  "Applied 1 change, 1 of them in part, as one undo step". Dropping every edit
  drops the change. **Alt+C** goes back to Changes and **Alt+D** to Change
  details. Accept All and Reject All work as before, and Ctrl+Z takes back the
  whole apply. User guide: "Keeping some words of a change and not others".
- **The AI tries again when the service is busy**. On the free AI,
  your own OpenAI or Gemini key and a ChatGPT plan alike, a busy, overloaded or
  timed-out answer is tried up to three times, one second apart and then two,
  or after the wait the service asks for (up to 20 seconds). You hear nothing
  while it tries, and only the last failure if every try fails. A request the
  service says must not be repeated, a used-up allowance or plan, and an answer
  that had already started to arrive are never sent again. User guide: "When
  the AI service is busy".
- **Go back over an AI conversation, and save it as a file**. In
  the AI Conversation window, **Alt+1** reads the newest message aloud,
  **Alt+2** the one before it, and so on to **Alt+0** for the tenth newest,
  each with its place and who said it ("Message 4 of 9, AI: ..."). Focus stays
  in your message and nothing you had typed is lost; with fewer messages than
  the key asks for, you hear how many there are. **Messages...** (Alt+G) lists
  every message: Enter opens one with its headings and tables intact (H and T
  in browse mode), **Read as Text** shows it exactly as it arrived, and closing
  it puts you back on the same row. **Export Conversation...** (Alt+X) saves the
  whole conversation as a Word document or a text file, every message in order
  with its speaker; it asks before replacing a file and never changes your
  document. A reply that arrives while you are reading the Conversation box no
  longer moves your place in it. All of this works the same on the free AI,
  your own key and a ChatGPT plan. User guide: "Going back over a
  conversation".
- **AI answers are read as words, not symbols.** When an answer goes to the
  cursor or the clipboard, or arrives in an AI conversation, QUILL Lite reads it
  without the Markdown: no "star star", no "hash hash", and a link by its words
  rather than its web address. A block of code is read as "code block". What
  goes into your document, onto the clipboard or into the conversation is the
  answer exactly as it came. See *How answers are read aloud*.
- **QUILL Lite asks before sending your text to a different AI.** If your own
  key or your ChatGPT sign-in stops working while QUILL Lite is running, the
  next request no longer goes quietly to QUILL's free AI instead. A **Send to a
  Different AI?** box asks first, and **No**, the default, sends nothing.
  Changing it yourself in **Use My Own AI Key** (**Alt+F2**) or **Use My ChatGPT
  Subscription** (**Alt+F5**) is never questioned. See *If the AI you use is
  not available*.
- **Saved conversations, your prompt library and word-by-word review, from QUILL.** Every AI conversation is now saved on this computer as it goes; **Saved Conversations** (**Alt+V** in the conversation window) opens one again to carry on, or deletes one. **Prompt Library** (**Ctrl+7**, Tools > AI) is QUILL's library of prompts, built-in and your own: choose one and its answer comes from the free AI with your selection filled in; prompt packs import and export the same as in QUILL. **Review Changes** in the answer window compares an answer with your selection change by change, with the words that differ and their sentence, and applies only the changes you keep, as one Ctrl+Z.
- **Where the answer goes, and the Chat Key.** The AI Assistant has a new list, **Put the answer in**: the answer window (as before), your document at the cursor, or the clipboard. QUILL Lite remembers it. **Ask AI a Question** (**Ctrl+6**, the Chat Key) opens the pad on **Ask a general question** with the caret in the question box: type and press Enter.
- **Web search on the free AI, and Web Searches Left.** When QUILL's free service switches web search on, the pad offers **Search the web**, ten searches a month, with the sites each answer used. **Web Searches Left** (**Ctrl+9**, Tools > AI) says how many are left this month, or that the service is not offering search right now. The same three keys in QUILL.
- **New AI tools without a new version.** QUILL's free AI service can now add a tool to the AI Assistant pad without an update to QUILL Lite. A tool it offers that your copy does not have built in appears at the end of the **What do you want done?** list; F1 on it says what it does, and Send runs it like any other choice. Only on QUILL's free service, not with your own API key or ChatGPT plan.

#### Each app keeps its own ChatGPT sign-in
- The family's apps share one data folder, and until now one ChatGPT record:
  signing in to a second app overwrote the first app's registration while
  each kept its own token, so the first believed it was signed in and could
  not refresh. Each app now keeps its own record under its own name
  (`ai/chatgpt-quill-lite.json`; the old shared file is read until QUILL
  Lite writes its own), signing out of one leaves the others signed in, and
  Use My ChatGPT Subscription says when another app is already signed in on
  this computer -- the browser then is too, and Continue is one Allow.

#### Your own API key can be a Google Gemini key, and you choose which
- **Use My Own API Key** (`Alt+F2`, was Use My Own OpenAI Key) now starts with a
  **Provider** choice: OpenAI or Google Gemini. The explanation, the key box, the
  model list and the cost estimates all follow it. The choice is saved as
  `ai_own_key_provider`; empty means OpenAI, so a key saved in 1.1 keeps working
  exactly as before.
- **Chosen, never guessed.** Nothing is inferred from a key or a model name, and
  nothing falls back from one provider to the other: with Gemini chosen and only
  an OpenAI key saved, AI help stays on the free service and OK says the OpenAI
  key is not being used. A key typed for one provider is cleared, and you are
  told, when you change the provider.
- **One key per provider**, each in Windows' credential store (or the portable
  copy's encrypted file), shared with QUILL. Remove the Saved Key forgets only
  the chosen provider's.
- **Gemini answers stream**, from Google's `streamGenerateContent`, over HTTPS,
  with the key in a request header rather than the address. Gemini models are
  listed in a fixed order -- released before preview, newest first, Flash,
  Flash-Lite, Pro -- with their own estimated costs, and the window says what
  Google's free tier means for your text.
- **Stop.** While a request is on its way the pad's Send button is **Stop**
  (`Alt+S`): "Stopped. The answer will not be shown." On Gemini the connection
  closes part way; on every other route the answer is dropped when it arrives.
- **Plain, spoken errors that never contain your key**: a key Gemini refuses
  (it answers HTTP 400, not 401) is `QUILL-AI-OWN-KEY-REJECTED`; a missing
  model, a used-up quota and a busy service each have their own sentence
  (`quill/core/ai/own_key.py`, `own_key_gemini.py`, `own_key_models.py`,
  `quill/ui/hosted_ai_own_key.py`, `hosted_ai_service.py`,
  `hosted_ai_route_words.py`, `hosted_ai_pad.py`;
  `tests/unit/core/ai/test_own_key_gemini_route.py`,
  `tests/unit/ui/test_own_key_dialog.py`,
  `tests/unit/ui/test_hosted_ai_pad_stop.py`).
- Setting: `ai_own_key_provider` (`"openai"` or `"gemini"`; empty means OpenAI).

- **Use My Own AI Key (Alt+F2)** -- the row was Use My Own OpenAI Key -- opens
  on a **Provider** list: OpenAI, or Google Gemini. Everything under it
  follows the choice: where the text goes, which key, that account's own
  models with that company's prices, Test the Key against that company. The
  choice is explicit and saved (`ai_own_key_provider`, the same field as
  QUILL's); nothing is inferred from a saved key or a model name, and a key
  for the other provider is reported, never used. Both keys may be saved.
  With a Gemini key, Ask About an Image works too, because Gemini reads
  pictures. Every AI help command, the dictionary and Tidy Dictated Text run
  on the chosen key (`quill/core/ai/own_key.py`, `own_key_models.py`,
  `quill/ui/hosted_ai_own_key.py`, `hosted_ai_own_key_route.py`;
  `tests/unit/core/ai/test_own_key_gemini.py` drives a Gemini-shaped
  loopback server with a synthetic key).
- **ChatGPT plan sign-in holds through a brief problem**.
  A temporary failure on OpenAI's side while renewing the sign-in, such as a
  server error or an empty answer, no longer signs you out; only an answer
  that says the sign-in is really over does. A renewed sign-in that cannot be
  saved is tried once more and then reported, instead of being lost until the
  next renewal signed you out. The plan's model list keeps OpenAI's own order,
  and Open ChatGPT Usage goes to chatgpt.com/settings/usage (#1715).

### Tables

QUILL Lite can now make a table, read it cell by cell and change its shape, in
every kind of document, on the same keys as QUILL. User guide: "Making a
table", "Moving through a table" and "Editing a table".

- **Insert > Table...** (**Ctrl+Alt+T**, QUILL's key) asks how many
  columns and rows and whether the first row is a header, then leaves the
  cursor in the first cell. The table goes on lines of its own. What it makes
  follows the document:
  - in **rich text**, a real table (below);
  - in **Markdown and plain text**, rows of cells divided by `|`, which the
    table keys read cell by cell;
  - in **HTML**, a `<table>` whose header cells are marked for screen readers.
- **Trim Trailing Spaces moves to Ctrl+Alt+R**, as in QUILL, so that Insert
  Table has QUILL's Ctrl+Alt+T.
- **Real tables in rich text**. In a rich text document a table is
  a real table -- a grid on screen, a table to your screen reader, Word and
  WordPad -- with no `|` characters. Insert Table makes one, a Word or RTF
  document's tables open as them, and the table keys, Tab and the row and
  column commands work on them. Saved as `.rtf` or Word, the first row is
  marked as the header row. Switching to Markdown or plain text turns them
  into `|` rows, and back. Limit: adding or deleting a row or column, or Tidy
  Table, keeps the text in a real table's cells but not character formatting
  inside them, such as bold.
- **The arrows read a table cell by cell**. In a table, Up and
  Down move to the cell above and below and say it ("Row 3: Ann"), instead of
  the screen reader reading the whole row; past the first or last row they
  leave the table as usual. Right at a cell's end and Left at its start step to
  the next or previous cell; inside a cell's text they move letter by letter as
  always. Down onto a table (or Up onto it from below) lands in the first cell
  of that row and says the table's shape once ("Table, 3 rows, 2 columns.
  Name"). The same with JAWS, NVDA and Narrator, with nothing to install.
- **Tab and Shift+Tab move cell to cell**, as in Word, whatever
  the Tab setting is. Tab in the last cell adds a row and goes to its first
  cell; Shift+Tab stops at the first cell ("No more cells, start of table").
- **The eight table keys**. **Navigate > Table** has QUILL's
  eight table keys: **Ctrl+Alt+Right** and **Ctrl+Alt+Left** for the next and
  previous cell, **Ctrl+Alt+Down** and **Ctrl+Alt+Up** for the cell below and
  above, **Alt+Home** and **Alt+End** for the first and last cell in the row,
  and **Ctrl+Alt+Home** and **Ctrl+Alt+End** for the first and last cell of the
  table. At an edge you hear "No more cells" or "No more rows", and outside a
  table "Not in a table". They work on Markdown tables, on real tables in rich
  text and on the tables in a Word document you open.
- **Changing a table**. **Navigate > Table** gains **Insert Row
  Below**, **Insert Column Right**, **Delete Row**, **Delete Column** and
  **Tidy Table**. Each is one undo step and, as in Word, has no key: press
  **Alt+N**, then **T**, to reach them. Under Read-Only Guard they, and
  Insert Table, say "Document is read-only" and change nothing.
- **What you hear**. A move says only what changed: along a row,
  the column ("Column 3, Role: Lead", with the column's header when the table
  has a header row, the way a screen reader does in Word); down a column, the
  row ("Row 4: Tester"); both on a wrap or a jump ("Row 3, column 1, Name:
  Bo"). Until then every move said the whole position, such as "Row 2 of 4,
  column 3 of 5: Lead". Arrowing into a table by ordinary line movement says
  its shape ("Table, 4 rows, 3 columns") and leaving says "Out of table", with
  **Announce Headings** on, as in QUILL.
- **Fixed: a blank row is no longer skipped by the table keys**. A
  row of empty cells was taken for the `| --- |` line under a header, so every
  blank row of a new table, or of a Word table with an empty row, was missing.

### Writing and editing

- **An inserted image asks for its alt text.** Choosing Image in **Insert > Markdown Tag** asks for the address and then for the alt text, starting from anything you had selected, so a picture never goes in with a placeholder a screen reader would read as "text". Left empty, it goes in as a decorative image and QUILL Lite says that **Tools > AI > Propose Alt Text** can draft it.
- **AutoCorrect fixes common misspellings as you type.** Check **Correct common misspellings as I type** in **Tools > Preferences** (with **Autocorrect while typing** on in Customize Features) and a space or **Enter** after a misspelling such as `teh`, `recieve` or `seperate` puts the right word in, keeping your capital letter. You hear a sound and "Corrected to the". **Ctrl+Z** straight afterwards puts back what you typed, and that word is then left alone. About 350 common misspellings are built in, each checked against American and British dictionaries so a correctly spelled word is never changed. Nothing is ever corrected in source code or settings files, web or email addresses, code in Markdown, or a word in capitals. Off until you turn it on. QUILL has the same setting.
- **AutoCorrect Entries** (**Alt+Shift+9**, **Tools > AutoCorrect Entries...**) lists every correction, built in and your own. **Add** your own (for example `qill` becoming `QUILL`), **Edit** one, **Turn Off** one that keeps changing a word you meant, or **Remove** one of yours (on a built-in one, Remove puts it back as it shipped). Your corrections are kept in your abbreviation list under the category AutoCorrect, so they are backed up with it, and shared with QUILL if you share abbreviations. The same window on the same key in QUILL. See "Correcting misspellings as you type" in the user guide.
- **Enter keeps a Markdown list going.** In a Markdown document, **Enter** at the end of `- item` or `2. item` starts the next item, in the middle of an item splits it, and on an empty item ends the list; a new numbered item renumbers the ones below it. You hear what happened, and one **Ctrl+Z** takes it all back. In plain text this happens only if you check **Continue lists in plain text** in Preferences, and never in source code, settings files or rich text. QUILL does the same. See "Pressing Enter in a list" in the user guide.
- **Read-Only Guard**. **Tools > Read-Only Guard** (**Ctrl+Alt+Backspace**, the same key as QUILL) locks a document you are only reading: typing does nothing, and commands that would change the text say "Document is read-only" instead. Find, Go To, bookmarks and inline notes keep working; a note added while it is on is kept beside the file. QUILL Lite remembers the lock for that file, however you open it next time, and tells you if it could not write that down. A file Windows marks read-only opens locked too.
- **Bold italic Markdown stays bold italic in rich text**. In a
  Markdown document, a word written `***like this***` is bold and italic. When
  the document became rich text, or was copied as formatted text, it came out
  bold with a stray asterisk ("*like this" in bold, then "*"). It now comes out
  bold and italic. For example: in a Markdown document type `***urgent***`,
  then press **Format > Switch Document Mode** (Alt+Shift+F) until you hear
  rich text; "urgent" is bold italic. Limits: an italic word directly followed
  by a bold italic one (`*a****b***`) can still merge; put a space or a plain
  word between them.
- **Emoji no longer get cut in half by the Tools menu, Find and the
  spelling fixes**. The editor counts an emoji as two positions
  and QUILL Lite counted it as one, so after an emoji the commands that work
  on a selection were one place off for every emoji in front of it. For
  example, with "😀 hi there" and "hi there" selected, **Tools > Change Case > UPPERCASE** (Ctrl+Shift+U)
  changed the wrong letters and left the selection ending one character short;
  now it changes "hi there" to "HI THERE" and selects exactly that. The same
  fix covers the selected text Copy works from, the Find box opening with
  your selection, Replace checking that the selection is a match, the Review
  Buffer of a selection, choosing a spelling suggestion from the context menu
  (Shift+F10) and dictation's line commands. Limits: nothing changes for text
  without emoji or other characters beyond the first 65,536 in Unicode.
- **A sound when you arrow onto a line with an inline note**. A
  soft two-tap tone plays as the cursor arrives on a noted line, once, and not
  while you move along it. **Preferences > When the caret reaches a line with
  an inline note** chooses Play a sound (the default), Say "note", or Nothing.
  With the sound, a braille display also shows "note"; a sound pack without
  this sound says "note" instead. Next and Previous Inline Note, which read the
  note, play no tap on top. Same setting and same sound as QUILL. User guide:
  "Hearing which lines have notes".
- **Clipboard Collector** (**Alt+Shift+S**, **Edit > Clipboard**): QUILL's system-wide collector. Turn it on in a window and everything you copy, in any program, is added to the end of that window, each distinct copy once. A window that already has a file name is saved after each piece, and you hear "Collected and saved"; an untitled window is never saved and no Save As window opens. If a save cannot happen you are told why and collecting carries on. **Save after every clip the clipboard collector adds** (**Alt+Y** in Preferences, on by default, the same setting as QUILL's) turns the saving off. It collects into one window at a time and stops when that window closes. **Collect Selection**, which gathers text selected inside QUILL Lite, moves to **Alt+Shift+C** so the two editors agree on Alt+Shift+S. Asked for on QUILLVille by Dean Martineau.
- **Typing a name in a list, spaces and all**. In Snippets and the other pick-one lists, typing "meeting notes" moves to that row; Space while you type a name is part of the name instead of opening the row the first word reached. After a pause Space opens the row as before; Enter and Escape are unchanged.
- **A big abbreviation list opens and searches at once**. Manage Abbreviations fills ten thousand rows instantly (it took over three seconds, again after every key), keeps your place when you search, and finds words in any order.

#### Inline notes, task lists and a page to share
The ideas here come from **PlanCake**, a small Windows app by **Andre of Oire
Software** for reviewing the plans AI assistants write. Thank you, Andre. All
of it is QUILL's own code, shared, on QUILL's keys.

- **Inline notes**, on **Tools > Inline Notes**: **Add Inline Note...**
  (**Alt+Shift+I**), **Next Inline Note** (**Alt+Shift+J**), **Previous Inline
  Note** (**Alt+Shift+K**), **Speak Inline Note** (**Alt+Shift+H**; twice to edit),
  **Delete Inline Note...** (**Alt+Shift+Delete**) and **List Inline Notes...**
  (**Alt+Shift+Enter**), which shows every note and can go to, edit, delete,
  remove all, copy all and export them as Markdown or JSON.
- **Notes in the file:** in Markdown and HTML, a note can be written into the
  document as a hidden comment that anyone reading the file can see, instead of
  staying private. Turn it on per note, or for every new note with
  **Write new inline notes into the file** in Preferences.
- **Notes from the command line:** `QuillLite.exe --notes list|check|clear
  FILE`.
- **Snippets moved** from **Alt+Shift+I** to **Ctrl+Alt+Shift+Home**, so the
  note keys are the same as QUILL's. QUILL answers the new key too.
- **Toggle Task Done** (**Ctrl+Alt+Enter**, **Format** menu) checks `- [ ]`
  tasks and says how many in the list are done.
- **File > Export as HTML...** (**Ctrl+Alt+Shift+End**) saves a copy as one web
  page you can share, with task lists as check boxes.

#### Remove Quote Marks has a key that works
- **Remove Quote Marks** is now **Alt+Shift+.** (Alt, Shift and the period).
  Its old key, Ctrl+Alt+Shift+Q, is the key that shows and hides QUILL from
  anywhere in Windows, so whenever QUILL was running it got the keystroke and
  QUILL Lite never did. QUILL moved its Unquote Lines to the same new key.

#### A thesaurus that finds the word you are on, Look Up, and an AI dictionary
- **Tools > Thesaurus... (Shift+F7)**, QUILL's two-pane picker and QUILL's
  data, which ships inside QUILL Lite. It looks up the word you are *on*:
  "running" reaches "run", "happier" reaches "happy", irregular verbs are
  known, and every replacement comes back in the form the sentence needs,
  with the original's capitals ("sprinting" for "running", "More glad" for
  "Happier"). QUILL's own Thesaurus now does the same, from the same code
  (`quill/core/word_lookup.py`, `quill/ui/word_tools_commands.py`).
- **Two submenus on any word in the context menu.** *Thesaurus for "word"*:
  the best replacements one keystroke away, each further sense as a submenu,
  Opposites, Say Word Summary and More in Thesaurus. *Dictionary for
  "word"*: Look Up, then the AI dictionary's twelve questions when AI help is
  on, or one row that says what it needs. The same two submenus in QUILL
  (`quill/apps/lite_window_context_menu.py`, `quill/ui/main_frame.py`).
- **Say Word Summary (Ctrl+Alt+Shift+[)** speaks what the thesaurus knows --
  the headword, the meanings per part of speech, the first replacements and
  the opposites -- without opening anything.
- **Tools > Look Up Word... (Alt+F10)**: QUILL's Look Up window, the
  dictionary without AI, shared by both editors. Offline it is the thesaurus;
  with **Use online sources** checked -- off until you check it, remembered as
  `dictionary_online_lookups` -- the word alone goes to the Free Dictionary,
  Datamuse and Wikipedia for definitions, more words and a summary, arriving
  in the background. Words you can use replace the word on Enter; Add to
  Dictionary teaches it (`quill/ui/lookup_window.py`, `quill/core/lexical.py`).
  In QUILL this window had been reachable only when the thesaurus data was
  missing, and went online whenever the dictionary feature was on; now it is
  on the Tools > Writing menu and asks first.
- **Tools > Dictionary**, the AI dictionary: Define in Context, Synonyms That
  Fit, Simpler, More Formal and More Vivid Word, Opposites, Is This the Right
  Word?, Use It in a Sentence, Where It Comes From, How to Say It, Rhymes, the
  Word Explorer (everything at once) and Find the Word For (the reverse
  dictionary). Each sends the word and its sentence, never the document, and
  answers in prose for listening plus choices that each say why; Use This
  Word replaces the word (or inserts, for Find the Word For) as one undo
  step, and only while the word is still where it was. On your own key
  (OpenAI or Google Gemini) or ChatGPT subscription only -- never the free
  allowance -- and the same
  rows, keys and window in QUILL's AI menu (`quill/core/ai/word_tools.py`,
  `quill/ui/word_tools_window.py`, `quill/ui/main_frame_hosted_ai.py`).
- **Tools > Spelling > Dictionary Status... (Alt+Shift+;)**, QUILL's row: the
  word counts and file paths of your dictionaries, and whether the thesaurus
  data is present (`quill/apps/lite_window_words.py`).
- A new Customize Features area, **Dictionary and thesaurus**, on by default
  and off in the WordPad and Notepad profiles; the AI rows switch with AI
  help. The profiles' counts are 17, 21, 5 and 2 of 21.

### Spell check, recovery and sharp text

- **Spell check reads only what you wrote**. It no longer stops
  on the parts of a web address. In every document it skips web addresses,
  email addresses, file paths and file names such as `notes.txt`. This covers
  checking as you type, F7, next and previous misspelling, the misspelling
  list and the context menu. Suggested by Chris Nova of Mystic Access.
- **The file's extension picks the rule**, and the rule follows the
  document's current name: an unsaved document is read as writing, and after
  Save As to a new extension the next check uses the new rule.
  - Writing: plain text, an unsaved document, any extension not listed
    below, and `.log`, `.csv`, `.tsv`, `.diff` and `.patch`.
  - Markdown (`.md`, `.markdown`, `.mdown`, `.mkd`, `.mdx`): also skips
    inline code, fenced code blocks, link and image addresses and HTML tags.
    Link text and alt text are still checked.
  - Web pages and XML (`.html`, `.htm`, `.xhtml`, `.xml`, `.xsl`, `.xslt`,
    `.svg`, `.opml`, `.rss`, `.atom`): the text between tags, comments, and
    the `alt`, `title`, `aria-label`, `aria-description` and `placeholder`
    attributes. `<script>` and `<style>` are read as code.
  - Code: only strings and comments, in C, C++, C#, Java, Go, Rust, Swift,
    Objective-C, Kotlin, Scala, D, Pascal, Fortran, assembly, Python, Ruby,
    Perl, PHP, Lua, Tcl, R, Julia, Dart, Groovy, Visual Basic, VBScript,
    JavaScript, TypeScript, Vue, Svelte, CSS and its relatives, the shells,
    PowerShell, batch files, makefiles, CMake, Gradle, Inno Setup, JSON,
    YAML, TOML, INI and other settings files, SQL, GraphQL and Protocol
    Buffers. Inside them it skips placeholders such as `{0}`, `%s` and
    `${x}`, escapes such as `\n`, and names such as `snake_case` and
    `camelCase`.
- **Pygments reads the code**, bundled in the shared runtime and
  listed in the third-party notices. A built-in reader takes over when
  Pygments or a reader for the extension is missing, or the file is over
  100,000 characters. User guide: **What spell check reads** has the full
  list.
- **The recovery window quotes how each document begins**, so
  two untitled windows from the same afternoon are easy to tell apart. Also
  suggested by Chris Nova.
- **Controls that had no label now have a spoken name**.
  JAWS, NVDA and Narrator used to announce them as a bare role, such as
  "edit" or "list". In Preferences, the description of the chosen profile is now read as "What this profile does".
- **Sharp text at any display scaling**. QUILL Lite now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off,
  for diagnosing a display problem (#1702). User guide: "Text looks blurry, or a window is the wrong size".

### Word, PDF and other documents

- **Word, Excel, PowerPoint and OpenDocument files: what QUILL Lite does with
  each**. The table
  "Office files at a glance" in the user guide sets it out in full.
  - **Word documents (`.docx`) open to edit and save as Word**, in the
    installed copy and the portable copy alike. A `.docx` opens as rich text,
    using QUILL's own Word code, so QUILL and QUILL Lite open, ask, back up and
    save a Word document the same way. Headings 1 to 6, lists, bold, italic,
    underline, fonts, colours, highlights, links, alignment and tables come in
    and go back out, and Word's navigation pane still finds your headings.
    **Ctrl+S** saves a real Word document. When a document has things a save
    would drop (pictures, comments, tracked changes, headers, footers,
    footnotes, extra sections or table formatting), QUILL Lite names them
    first and asks. You can **open for reading and plain editing** (the
    default, and what Escape does, so the file cannot change), **edit as rich
    text** (the original is copied to `name.backup-date-time.docx` before your
    first save), or **edit a copy**. A long save runs in the background: press
    **Ctrl+S** again before you hear "Saved" and you hear "Still saving
    report.docx" instead of a second save starting. **Save As** has a "Word
    document (*.docx)" row, and any rich text document can be saved as Word.
    Dark mode never reaches the file. If this copy of QUILL Lite has no Word
    component, a `.docx` opens as text, as before. Earlier test builds of the *installed*
    copy were missing a part Word editing needs and opened every `.docx` as
    text; that is fixed, and the build now refuses to finish without it.
  - **Everything else opens as readable text, never edited in its own
    format.** That covers a Word file with macros (`.docm`), OpenDocument text
    (`.odt`), Excel (`.xlsx`) and PowerPoint (`.pptx`), and with LibreOffice
    installed the older `.doc`, `.xls` and `.ppt`. Headings stay headings,
    lists stay lists, tables become text tables, each sheet starts with
    "Sheet:" and its name, and each slide starts with "Slide" and its number,
    followed by its speaker notes. Before this, QUILL Lite showed the file's raw
    contents, which no one could read. **Ctrl+S** never writes over these
    files: it explains why and opens Save As with a `.txt` name. Without
    LibreOffice, an older file gets a message telling you how to save it as the
    newer type. `.xlsm`, `.ods` and `.odp` are read by File > Import / Convert
    Document, not Ctrl+O.
  - **To edit one of those in full, make it a `.docx`.** Save it as Word
    Document (.docx) from Word or LibreOffice Writer. Or open it here, switch
    to rich text with **Switch Document Mode** (**Alt+Shift+F**), and save it
    with **Ctrl+Shift+S** under a new `.docx` name. A plain text window never
    writes under a Word name: typing `minutes.docx` there used to write plain
    text that Word refused to open, and now QUILL Lite says how to switch to
    rich text and writes nothing. `.docm`, `.dotx` and `.dotm` are never
    written.
  - Example: open `agenda.docx`, press **Ctrl+End**, type a line, press
    **Ctrl+S**, and open it in Word. Then open `budget.xlsx`: it reads from
    "Sheet: Budget", and Ctrl+S offers `budget.txt`. User guide: "Office files
    at a glance", "Word documents" and "Opening Word, Excel and PowerPoint
    files".
- **Headings stay headings in Word, save after save.** A Word document saved
  again and again keeps every heading level, down to Heading 5 and below, and
  gains no blank paragraphs at the end. QUILL has the same fix.
- **Numbered lists and equations in Word files**. Numbered items now read 1, 2, 3 instead of 1, 1, 1, and an equation in a Word file comes through as text, for example `\(a^{2}+b^{2}=c^{2}\)`, where it used to be left out without a word. QUILL Lite reads Word, Excel, PowerPoint and OpenDocument files with QUILL's own readers first, in the same order as QUILL, so a Word file opened as text appears in about a second; a second reader (MarkItDown, which QUILL Lite's installer does not include) is tried only if QUILL's own cannot read a file. See "Opening Word, Excel and PowerPoint files" in the user guide.
- **Find the highlighted passages in a Word document.** In a Word file opened
  as text (a `.docm`, or a `.docx` opened for reading only), the highlighter
  marks used to be simply gone. QUILL Lite now
  reads them from the file and takes you to them, from **Navigate > Highlighted
  Passages**: **Alt+PageDown** goes to the next one and says its colour, its
  place in the count and its words ("Yellow highlight, 2 of 5: sign and date
  here"); **Alt+PageUp** goes back; **Ctrl+F2** lists them all with the
  paragraph each one is in, and Enter goes there while Escape leaves you where
  you were. The same keys work in a rich text document. They are QUILL's
  commands and QUILL's keys. The guide's "Finding the highlighted passages in a
  Word document" has an example and the limits.
- **File > Import / Convert Document (OCR)...: turn a document or a picture of
  a page into new text.** QUILL's command, with QUILL's readers and QUILL's
  words, now on QUILL Lite's File menu, below Open from URL. It has no key, as
  in QUILL: press **Alt+F**, then **I**. Choose a Word, Excel, PowerPoint or
  OpenDocument file, a web page, an e-book, a CSV file, a PDF, or a picture
  such as a photo of a letter, and it opens as a **new, untitled document**
  named after the file, for example "report (converted)", marked unsaved. It
  opens in the window you are in when that window is empty, and in a new
  window otherwise, so nothing you were writing is replaced. You hear who read
  it and what was found, for example "Opened report.docx as editable text,
  read by QUILL's own Word reader. Nothing was uploaded." A scanned PDF asks
  first whether to read it with OCR on this computer (Yes, No or Cancel); a
  picture goes straight to OCR. The OCR is Windows' own, or Tesseract when it
  is installed. Nothing is downloaded and nothing is uploaded; QUILL Lite has
  no cloud OCR. Unlike **Ctrl+O**, the new document does not point back at the
  file, so it is the way to get text you want to work with, or to read a file
  Ctrl+O cannot open at all, such as a picture or an e-book. Limits: a
  password-protected PDF must be opened with Ctrl+O instead; only the first
  200 pages of a long PDF are read, and you are told when it stopped early;
  closing the window while it runs stops it. See *Importing and converting a
  document* in the user guide.
- **A picture of a page no longer needs Tesseract.** In QUILL too, a `.png`,
  `.jpg` or other picture given to Import / Convert Document is read with
  Windows OCR when Tesseract is not installed; before, it stopped with a
  message about installing it.
- **QUILL Lite opens PDFs.** Press **Ctrl+O** and choose one. It opens as its text, page by page, and says how many pages it has. **Go To** (**Ctrl+G**) can take you to a page, or to an entry in the PDF's own outline, and the status bar says which page you are on. A locked PDF asks for its password, which is used once and never saved. A scanned PDF asks whether to read it with OCR on this computer; nothing is uploaded. QUILL Lite never writes to a PDF: **Ctrl+S** opens **Save As** with a text file of the same name.
- **PDF pages read more reliably, and you hear which may not.** Each page of a PDF is now read the way that reads best, not just the first way that gives any text: a widely spaced paragraph comes through as words instead of single letters, and a page in two clear columns reads down the first column and then the second. A heading under a long line keeps its own line, two rows of a table stay two rows, and a blank first page no longer shifts every page number by one. When the PDF opens, QUILL Lite names any page that may still read poorly, such as "Pages 3 and 7 may read poorly": a page that read badly every way, has characters that could not be read, or is only a picture. A character the PDF gave no meaning to is kept rather than deleted. In **Go To** (**Ctrl+G**), an outline entry takes you to its title on the page, not just the top of the page, and a nested entry says its level, such as "Summary, level 3, page 15". Nothing is uploaded and the PDF is never changed. The same in QUILL.
- **A PDF's page breaks are never read out as "form feed" by QUILL Lite.** A
  PDF keeps one page-break character between its pages, which is what the
  Page part of the status bar and Go To's Page list count. When something QUILL
  Lite says quotes text across a page break, such as the first words of a
  selection, the page break is now a pause, and the status bar shows it the
  same way; no other control character reaches your screen reader either.
  **Ctrl+Shift+C** on a page break says "Page break" (it said "Unnamed
  character"), and **Ctrl+Alt+C** explains it. What your screen reader says
  when you arrow onto the character itself is up to the screen reader. See
  *Page breaks, and what you hear*.
- **The portable copy will read PDFs too.** The installed QUILL Lite has always
  carried a PDF reader and Windows OCR; the portable zip did not, so a PDF there
  said "This copy of QUILL Lite has no PDF reader". The next portable build
  includes the reader (pdfplumber, pypdf, pypdfium2) and Windows OCR, and the
  build now refuses to finish if any of them fails to load. The portable zip
  grows by roughly 25 MB unpacked.

#### Open from the clipboard, a link or a drop, honest encodings, and a careful Save
More ideas from **PlanCake**, by **Andre of Oire Software**. Thank you, Andre.
All of it is shared with QUILL, on QUILL's keys.

- **Open from Clipboard** (**Ctrl+Alt+Shift+Enter**, **File** menu): files
  copied in File Explorer, a file path copied as text, or a web link.
- **Open from URL...** (**Alt+F, F**), new in QUILL Lite: asks before
  downloading, naming the website and the size, shows progress with a Cancel
  button, and opens the download as a new unsaved document.
- **Drag and drop to open:** drop files on the window or the editor. Dropped
  text is still inserted.
- **A remembered Reload never throws away unsaved edits.** "Do not ask me
  again" with Reload was an answer about an untouched document; with unsaved
  edits QUILL Lite now asks the normal question instead. Shared with QUILL.
- **No more lost bytes in older files.** A file that was not UTF-8 used to be
  read as Windows-1252 with replacement characters, which the next save wrote
  over five byte values. Now every byte is read and saved back, and QUILL Lite
  says once as it opens when a file is not UTF-8.
- **Reopen with Encoding...** in the File Encoding and Line Endings window
  reads the file again as a code page you choose.
- **Save checks first:** if another program changed the file since you opened
  or last saved it, Save asks: Save As, Reload from Disk, Overwrite or Cancel.
- **Watching for outside changes as you work,** the way QUILL does and from
  QUILL's code. Each open document notices when another program changes or
  deletes its file. An unchanged document can reload by itself, keeping the
  cursor's line, and says once "Reloaded plan.md: changed by another program."
  Otherwise QUILL Lite asks once per change: Keep Mine (Enter and Escape),
  Reload from Disk or Save As..., with a "Do not ask me again" box per kind of
  file. A deleted file is said once and the document is marked not saved.
- Four new settings in Preferences, under **When another program changes the
  file**, with QUILL's names: **Watch the open file for external changes**,
  **Reload automatically when you have no unsaved edits**, **Ask before
  discarding unsaved edits on a conflict** and **External-change debounce
  (milliseconds)**, plus **Forget remembered file-change answers**.
- The user guide no longer says the Heading Organizer cannot work in rich text.
  It has since 2.0.0.

#### Large and networked files open without freezing the window
- **Opening read the whole file on the UI thread.** A large file, a slow
  network share or a damaged RTF made the window stop responding with nothing
  said. Opening is now prepare (read, decode or safety-scan, on a worker) then
  commit (into the editor, on the UI thread, only if the window still wants
  it). Files of 1 MiB or more and UNC paths take that route; others open as
  before. Busy is said once, the empty document is read-only until the text
  arrives, closing the window cancels, and a failed read offers Try Again
  (`quill/core/lite/open_prepare.py`, `quill/apps/lite_window_open.py`,
  `tests/unit/apps/test_lite_background_open.py`).
- **A background open is listed in Activity.** While it runs it is an
  in-progress row; afterwards it is kept as Opened, or Could not open with the
  reason, so a slow file that finished while you were elsewhere can be checked
  (`quill/apps/lite_window_open.py`, qc.md F-10).

### Finding, searching and recent documents

- **Find in Open Documents, Search in Files and Replace Across Files are on the
  Edit menu itself, where you would look for them.** They had been one level
  down, inside **Edit > Matches**, and nothing in the word "Matches" says a
  folder search is behind it: arrowing down the Edit menu, you never heard them.
  Now press **Alt+E** and arrow down past **Replace...**: the next three rows are
  **Find in Open Documents...** (**Ctrl+Alt+Shift+F8**), **Search in Files...**
  (**Ctrl+Alt+Shift+F**, or **Alt+E** then **S**) and **Replace Across
  Files...** (**Ctrl+Shift+R**). Their keys have not changed. **Edit > Matches**
  keeps the two that are about the document in front of you, **All Matches...**
  (**Ctrl+Shift+F3**) and **Count Occurrences** (**Ctrl+Alt+Shift+F3**).
  QUILL now has the same three rows in the same place, so what you learn in one
  editor works in the other. For example, to find which of the letters in a
  folder mention Priya: open any one of them, press **Ctrl+Alt+Shift+F**, type
  `*.txt` in File pattern and `Priya` in Search text, and press Enter; you hear
  how many matches were found in how many files, and they are listed in a new
  window. The three still belong to the **Matches and wider searches** area (the
  new name of "The Matches submenu") in **Tools > Customize Features...**
  (**Ctrl+Alt+F10**), which is on in a new install and off in the Notepad and
  WordPad profiles. **Character Details...** (**Ctrl+Alt+C**) gave its Alt
  letter S to Search in Files and is reached with its key or by arrowing.
- **Find in Open Documents** (**Ctrl+Alt+Shift+F8**, on the **Edit** menu). Find and replace across every document you have open, not just the one in front of you, the same window as QUILL, where it is Ctrl+Shift+F10 because QUILL's Ctrl+Alt+Shift+F8 opens Quill Weather. It searches the text as it is in each window, so unsaved changes and never-saved documents are found too, and nothing on disk is touched. Find Next and Find Previous move from document to document and say each one's name; Find All lists every match, and Enter goes there; Replace All tells you how many in how many documents and asks, gives each document its own undo, and saves nothing. Read-only documents are searched but left alone. After the window closes, F3 and Shift+F3 keep searching across documents until you start an ordinary Find. Asked for on QUILLVille by Chris Nova.
- **Search in Files** (**Ctrl+Alt+Shift+F**) and **Replace Across Files** (**Ctrl+Shift+R**), on the **Edit** menu: QUILL's folder search, its window and its keys. Search every file in a folder, and the folders inside it, by file pattern, with plain text, wildcards or a regular expression; the results open in a new window. Replace Across Files shows every change first and asks before any file is written. Both run in the background, so a big folder never freezes the window. Asked for on QUILLVille by Chris Nova.
- **Open Recent numbers its first eight files**. Alt+Shift+9 was
  both the ninth recent file and **AutoCorrect Entries**, so one of the two did
  nothing. Now **Alt+Shift+1** to **Alt+Shift+8** reopen your recent files,
  **Alt+Shift+9** is always AutoCorrect Entries, and the ninth file is in
  **File > Recent Documents** (**Alt+Shift+0**), as before. QUILL is the same.

#### Recent Documents: the whole list on Alt+Shift+0
- **File > Recent Documents...** (**Alt+Shift+0**) lists every document you
  opened recently. Enter opens one; you can also pin a document so it stays at
  the top, remove one from the list, open its folder, clear everything that is
  not pinned (it asks first, and No is the default), and choose how many to
  remember (1 to 50) and whether deleted files drop off at startup.
- **File > Open Recent** puts pinned documents first. A file on a USB drive or a
  network share stays on it while the drive is unplugged; only a file deleted
  from this computer's own drives is left out.
- QUILL has the same window on the same key. The two keep separate lists.

### Dictation

- **"Quill dictate" is heard the way the engines write it.** Reported on
  QUILLVille: QUILL Lite loaded the chosen speech engine but never answered
  the wake phrase. The built-in engines often write it as "Quilt it take",
  "Quiltic tape" or "Quilldictate", and QUILL Lite only accepted the two
  words exactly. It now accepts a phrase that sounds like the wake phrase at
  the start of what you say, while ordinary openings such as "Will it take
  long" or "Kill it today" still do nothing; the command word and the stop
  phrase forgive in the same way. If another QuillVille program is already
  using the microphone, QUILL Lite now says once that the wake phrase is not
  being listened for, and which program has the microphone, instead of
  waiting in silence. If the wake phrase is still missed, start QUILL Lite
  with the environment variable `QUILL_DICTATION_TRACE=1`: `quill.log` then
  records what the engine heard each time, to send to support.
#### Speech models: which to use, and how well each hears you

- **Switch to Recommended Model, and free the old one**. Speech
  Models (**Alt+B** in Dictation Settings) has a new button, **Switch to
  Recommended Model** (**Alt+H**), beside Show Recommended Model. It chooses
  the recommended model and changes nothing else; press **OK** in Dictation
  Settings to keep it, which now says "Speech engine:" and the model's name,
  then "Press OK to keep it." A model not on this computer yet is never
  downloaded: you are told ("... is not on this computer yet. Download it,
  then switch.") and taken to its row. While a download is running, it asks
  you to wait or cancel first. After you switch away from a downloaded model
  and press a plain **OK**, a question titled **Delete Old Speech Model**
  offers to delete it, with No as the default: "Now using ... Delete ... to
  free ...?" It says that QUILL, QUILL Lite and QUILL Transcribe share the
  files. Yes deletes them and says how much space was freed. It is not asked
  while dictation is running or waiting for the wake phrase, for a built-in
  engine, or when you left Dictation Settings with a button that opens
  another window. **Remove** now puts the space freed in the Progress box,
  and focus goes back to the list. QUILL and QUILL Transcribe are the same.
- **Speech model advice from real speech**. Every dictation
  model was tested on recordings of real people, including public-domain
  audiobooks catalogued after every model was trained, and the
  recommendation in Speech Models and Dictation Settings now uses those
  results instead of ten recordings of a computer voice. It says so: "Measured on one computer with real recordings; yours may differ." In English, NVIDIA Parakeet Unified 0.6B got
  3.2 percent of words wrong on the held-out audiobooks (the built-in
  Moonshine 6.5); in Spanish, NVIDIA Parakeet TDT 0.6B v3 got 4.4 percent on
  FLEURS Spanish (the built-in Whisper 30.5). Recommended now: Parakeet
  Unified for English on 8 GB with four cores; Parakeet TDT v3 for English on
  8 GB with two cores and for Spanish on 8 GB; the built-in Moonshine
  (English) and Whisper (Spanish) on 4 GB or when little memory is free. "The
  quickest response" still names Moonshine. QUILL and QUILL Transcribe are the
  same.
- **A better Spanish model, said once**. The built-in Whisper,
  the only Spanish model that comes with QUILL Lite, got 30.5 percent of words
  wrong on FLEURS Spanish and 27.0 on Spanish audiobooks; NVIDIA Parakeet TDT
  0.6B v3 got 4.4 and 7.3. The first time you dictate in Spanish on a computer
  that can run Parakeet TDT v3 (in practice 8 GB of memory and four cores),
  while your Spanish would go to the built-in Whisper, dictation says one
  sentence: "For Spanish, NVIDIA Parakeet TDT 0.6B v3 gets about 6 percent of
  words wrong, against 29 for the built-in model. It is a 670 MB download in
  the model list." (or "It is already downloaded; choose it in the model
  list."). Nothing is downloaded or switched, a 4 GB computer hears nothing,
  and it is said once across every QuillVille program. At most one start
  sentence is said each time: a downloaded model that gave way to the built-in
  one, then a removed model, then this. QUILL and QUILL Transcribe are the
  same.
- **An 8 GB baseline, and free memory counts**. On a computer
  with 8 GB, dictation may now take 1.6 GB beside the screen reader (it was
  1 GB), and never more than is free when you ask, less half a gigabyte.
- **Tiers follow real speed**. Parakeet TDT v3, Parakeet Unified
  and Whisper base.en are now Lightweight; Nemotron is Balanced.
- **Five speech models are removed**. Distil-Whisper small.en,
  Whisper small.en, Distil-Whisper medium.en, Whisper medium.en and
  Distil-Whisper large-v3. On the held-out audiobooks NVIDIA Parakeet Unified
  0.6B got 3.2 percent of words wrong, against 3.6 to 6.3 for these five, and
  was faster on one thread, in the same or a smaller memory tier. Whisper base.en and
  every many-language Whisper size stay. If you used one, dictation switches
  to Parakeet Unified if it is already downloaded, or to the built-in model if
  not; nothing is downloaded. The next time dictation starts it says so in one
  sentence, once across every QuillVille program. Downloaded files are not
  deleted: they stay in `%LOCALAPPDATA%\QuillVille\Dictation\models` (in a
  portable copy, `data\dictation\models`), in folders named
  whisper-small.en-int8, whisper-distil-small.en-int8, whisper-medium.en-int8,
  whisper-distil-medium.en-int8 and whisper-distil-large-v3-int8. Delete the
  folder to free the space.
- **Moonshine base no longer loses a word where long phrases are cut**
 . The pieces a long phrase is heard in now overlap by half a
  second, and the repeated word is dropped, so a word that fell on a cut is no
  longer lost (one was, in the 12-second check).
- **Moonshine base no longer loses long sentences**. With the
  Moonshine base speech model, a phrase longer than about eight and a half
  seconds was written as nothing at all. Long phrases are now heard in pieces
  of eight seconds or less, cut at the quietest moment, and joined, so the
  whole sentence is written. On the real-speech audiobooks it now gets 5.9
  percent of words wrong.
- **Which speech model suits this computer, and why.** Speech Models (**Alt+B** in Dictation Settings) now recommends one model in a read-only **Recommendation** box (**Alt+C**): whether it keeps up on this computer, about how soon your words appear after you pause, and how big the download is. **What matters most** (**Alt+W**) asks for the quickest response or the fewest mistakes instead, and **Show Recommended Model** (**Alt+S**) moves to it in the list. Dictation Settings shows the same advice in one line. It is only advice, labelled an estimate: QUILL Lite never changes your engine by itself. Every model is also labelled **Lightweight**, **Balanced** or **High accuracy** wherever you choose one.
- **Speech providers: dictation with your own account.** Dictation Settings has **Speech Providers...** (**Alt+V**): Azure, Google, Amazon, Deepgram, AssemblyAI, Speechmatics, ElevenLabs, Gladia, Rev.ai, Groq, Mistral and IBM Watson. Fill in what the company needs, **Test Connection** (Alt+T) without sending any speech, save it with the Save button (Alt+S); keys go to Windows Credential Manager, never into settings. Then choose it as the speech engine; you are asked before anything is sent, and No is the default. The built-in engines stay the default. The same in QUILL and QUILL Transcribe.

#### Better accuracy: optional speech models
- **Dictation Settings > Better Accuracy: Speech Models...** (**Alt+B**): the
  same local models VS Code offers -- NVIDIA Nemotron 3.5 ASR Streaming 0.6B
  (the suggested download), Parakeet Unified 0.6B, Parakeet TDT 0.6B v3,
  Whisper small and base (tiny is built in) -- then Whisper base.en to
  large-v3, Distil-Whisper, and Moonshine base. Downloaded only on request,
  after a question naming source, size, licence and folder; metered
  connections asked first; free space checked; Cancel Download keeps what
  arrived and Download resumes; every file checked against a pinned SHA-256;
  Remove frees the space. CPU only.
- One folder for QUILL and QUILL Lite (`%LOCALAPPDATA%\QuillVille\Dictation\models`),
  or inside the portable folder in a portable copy.
- A downloaded model joins the Speech engine list; Moonshine stays the
  default. A missing or broken download gives way to the built-in engine
  with one sentence. A two-second speed check says whether this computer
  should keep up.
- Shared with QUILL, through the same code
  (`quill/core/windows_dictation/model_catalog.py`, `model_store.py`,
  `model_loader.py`, `speed_check.py`, `quill/ui/dictation_models_dialog.py`).

#### Dictating in Spanish
- **Dictation language** in Dictation Settings (**Alt+Shift+F6**): English or
  Spanish. In Spanish your words come out in Spanish, accents and all, using
  Whisper's multilingual model, which comes with QUILL Lite; Windows speech
  recognition uses a Spanish recogniser when Windows has one.
- Commands stay in English for now. Spanish punctuation words ("coma",
  "punto", "punto y aparte" and the rest) work when automatic punctuation
  is off. The wake and stop phrases become "Quill dicta" and "deja de
  dictar".
- Shared with QUILL, through the same code.

#### Commands, corrections and spelling by voice

- **The command word: "QUILL scratch that".** Say QUILL before a command and it is always taken as a command and never written: "QUILL scratch that", "QUILL select the cat". If what follows is not a command, nothing is written, and "QUILL type that" writes it. "QUILL command mode" takes commands without the word until you say "dictation mode", or for eight seconds with none. **Speak a Command** (**F11**, Tools > Dictation) does the same from the keyboard: press it, then say the command; press it twice for command mode. More Dictation Settings has the command word (**Alt+C**), strict mode (**Alt+E**, off here: commands said on their own still work) and how long command mode waits (**Alt+D**). Two new sounds, "Live dictation heard the command word" and "Live dictation left command mode", are in the Sound Scheme window. The same in QUILL and QUILL Transcribe.
- **Replace, change that, and delete a paragraph by voice.** While dictating, say "replace Tuesday with Wednesday" and the nearest Tuesday before the cursor becomes Wednesday, with its capital and full stop kept. Say "change that to" and new words to replace the phrase you dictated last, or "delete previous paragraph" to delete the paragraph before the cursor. See "Replace and change that" in the user guide.
- **"Correct that" with Moonshine or Whisper.** These engines give one answer, so "correct that" now asks the other built-in engine to listen to your last phrase again, and offers what it heard as choice two: say "choose two" to take it. The sound stays in memory until your next phrase; nothing is saved or sent.
- **Nothing a correction changes is lost.** The words a correction replaced go into Recent Phrases (Shift+F11), marked "(before correction)", so Insert Again can put them back.
- **Learning from your corrections.** Correct the same word the same way twice ("correct that" then "choose two", or "correct Ann" then the new words) and a window asks "Add a correction: Ann becomes Anne?", No the default. Yes adds it to the Corrections list in My Words and Phrases. Nothing is saved without a yes, and each pair is asked about once each time QUILL Lite runs.
- **Fix it when I correct myself** (**Alt+X** in Dictation Settings, off until you turn it on). Say "meet on Thursday, no, Friday" and only Friday is written. A "no", "I mean", "no I mean", "sorry" or "scratch that word" between two days, months, numbers or names from My Words keeps the second; anything else, such as "no, I don't think so", is written as you said it. It works on this computer, with no AI, and never in a live transcript.
- **Dictation style** (**Alt+Y** in Dictation Settings): **Verbatim** (every word as you say it), **Clean** (no filler words, and your corrections fixed) or, only when AI help is on, **Polished** (Clean, plus Send dictation to review first and polishing allowed). It sets the check boxes; change one yourself and it shows Your own mix.
- **Polish my dictation, when you ask.** Check **Allow polishing my dictation with AI when I ask** (**Alt+G** in More Dictation Settings, off by default). Then "QUILL polish that", or **Polish** (**Ctrl+P**) in Review Dictation, asks the AI once to fix punctuation, capitals and small slips while keeping your words. It uses Review Dictation's AI and its first-time question, so nothing is sent until you say yes; you hear what changed, Undo Change takes it back, and nothing is inserted until you insert it. It never runs by itself.
- **Dictation profiles, and bold and italic by voice.** More Dictation Settings has **Dictation profile, for the kind of writing** (**Alt+A**): Standard (your settings as they are, the default), Email, Document, Markdown, Chat, Coding or Verbatim. Each changes the pause, filler words and punctuation, and how headings, bold and italic are written; in a rich text document, Document and Email use QUILL Lite's own Heading, Bold and Italic. Say "QUILL email mode" to switch while dictating, or check **Lock the profile** (**Alt+B**) so a spoken name cannot. "QUILL bold that" and "QUILL italic that" format the selection or the phrase you just dictated. The same in QUILL and QUILL Transcribe.
- **Review Dictation** (**Shift+F4**, **Tools > Dictation**). Say "QUILL review that" and the last phrase is taken back out of the document and held in a window, where you can read it with the arrow keys, type or keep dictating to change it, and insert it once with Ctrl+Enter, as one undo step. With AI help on and your ChatGPT subscription or your own AI key, ask the AI to change it ("QUILL make it shorter", or type the instruction) and hear what changed in two sentences at most; "QUILL what changed" says it again and "QUILL back to what I said" puts your words back exactly. QUILL Lite asks before anything is sent, and only the words and your instruction go. Words in an unfinished review are kept for next time. **Send dictation to review first** (**Alt+V** in More Dictation Settings) sends everything you dictate there.
- **Reading back more.** "read that" now reads all of what last went in, a whole clip or snippet included. New: "read last sentence", "read last paragraph" and "read selection". The same in QUILL and QUILL Transcribe.
- **Reading back in a read-only document.** "read last sentence", "read last paragraph" and "read selection" now work in a document you can only read, since they change nothing, and Spanish takes "leer" as well as "lee".
- **Spell an address with pauses**. While spelling, each phrase now
  joins the letters you spelled just before it, with no space. Before, every
  pause put a space in: "juliet", a pause, then "oscar" wrote *j o*. Now
  "start spelling", "juliet oscar", "at sign echo x-ray", "dot charlie oscar",
  "stop spelling" writes *jo@ex.co*. Say "space" when you want a space. Limits:
  a whole word such as "smith" is not a letter and is left out (the old
  example in this guide, "jay dot smith at sign example dot com", was wrong
  about that and is corrected); if you move the cursor between phrases, the
  next letters start fresh with a space in front.
- **A Markdown link by voice**. "open bracket the guide close
  bracket open paren page close paren" now writes `[the guide](page)`. Before,
  a space came between the bracket and the parenthesis, which stops it being a
  link. It works across two phrases too.
- **A backslash in your own dictation phrases is kept**. A phrase
  in My Words and Phrases that writes a folder, such as `C:\new\temp`, used to
  read back as `C:`, a new line, `ew` and a tab. It is now saved with each
  backslash doubled and reads back exactly as typed. To fix a phrase that
  already broke, edit it in My Words and Phrases and type it again.

#### What you hear while you dictate, and nothing lost

- **A calmer spoken preview.** With **Show it, and say new words quietly** chosen for the words heard so far, each word is now said once, when the engine has settled on it, never a word it is still changing its mind about and never the same word twice.
- **Dictation does not hear the screen reader.** With a headset, JAWS, NVDA or
  Narrator reading back what you dictated was heard by the microphone and
  written as a new phrase. The built-in speech models now hear silence while the
  screen reader (or QUILL Lite's own sounds) are playing; words spoken over the
  reader are not heard, so wait for it or press Ctrl.
- **The same phrase said twice is written twice.** It was taken for the screen
  reader's echo and dropped.
- **The phrase-written sound is a soft tone.** The old one started so sharply
  that it was heard as a spoken "c".
- **Tick while a phrase is being worked on** (More Dictation Settings, Alt+R,
  off unless you check it): a soft tick once a second while a phrase takes more
  than a second to turn into text, and "Still working on that phrase." the
  first time in a session one takes four seconds. With "After each phrase is
  written, give me" set to words only there is no tick, just the sentence; set
  to nothing, there is neither. QUILL has it too.
- The **After each phrase is written, give me** list moved to the right-hand column of Dictation Settings, beside the other sounds, so the window still fits a small screen. Its key (**Alt+P**) is the same.
- **Nothing you said is lost.** A phrase dictation could not write is kept on this computer, sealed for your Windows account, until you write it or discard it, even through a crash. **Recent Phrases** (**Shift+F11**) lists it after this session's phrases, with a review you did not finish, and has a new **Discard** button (**Alt+D**). QUILL Lite says once at start when words are waiting.
- **Dictation history, off unless you want it.** **Keep a dictation history** (**Alt+Y** in More Dictation Settings) keeps the text of what you dictate, never the sound, for one, seven or thirty days, and Recent Phrases lists the earlier phrases. **Clear History** (**Alt+H**) deletes it after asking; turning it off deletes it too.
- **One microphone at a time.** Ctrl+F11 while QUILL Transcribe is listening no
  longer opens a second microphone, so nothing is written twice; you hear the
  program and its key, for example "QUILL Transcribe is listening. Press
  Alt+Shift+Backslash to stop it, then try again." QUILL Transcribe and QUILL
  say the same about QUILL Lite while it dictates, naming your Ctrl+F11.
- **QUILL Transcribe and Quill Inkwell keep out of QUILL Lite's window**, as
  they always did of QUILL's: their key there says "This is a QUILL window:
  press Ctrl+F11 to dictate here." Inkwell's abbreviations keep out too, since
  QUILL Lite expands its own.
- **Programs Dictation Never Types Into...** (**Alt+N** in More Dictation Settings). The programs dictation from Quill Inkwell or QUILL Transcribe never types into, starting with the common password managers and the Windows sign-in prompts. Add the program you were just in, or type a file name.
- **Your braille display no longer flickers while you dictate.** Messages that
  arrive in a quick burst, such as dictation's live preview or a run of status
  changes, now settle on the display: the first shows at once, and a moment
  later the newest replaces the rest. Before, each one replaced the last as fast
  as it came, faster than a finger could read the first cell. Speech is exactly
  as before: every message is spoken the moment it happens. QUILL has worked
  this way for some time, and QUILL Lite now uses the same code. For example,
  dictate a sentence and pause: the display shows the first words, then the
  whole phrase, with no blur in between. See *On a braille display* in the user
  guide.

#### Settings and word lists shared with the family

- **Your dictation settings, shared with the family.** More Dictation Settings has **Share dictation settings with every QuillVille program** (**Alt+Q**). When it is checked, what you save in Dictation Settings is used by QUILL, QUILL Transcribe and Quill Inkwell too, and what you save in any of them reaches QUILL Lite when you come back to it. Keys, the working tick, strict mode, what you hear after each phrase and every permission to send your speech stay QUILL Lite's own. Checked for a new install; unchecked if you had already changed your settings, so nothing is replaced behind your back. Your own settings are kept in a backup file the first time, and a save that cannot reach the others is said aloud.
- **The shared word list has a new home.** It is now in `%LOCALAPPDATA%\QuillVille\Dictation`, copied there from QUILL's data folder the first time it is needed. The old file is left as it was, as a backup; nothing is deleted. QUILL Lite's own word list is not affected.
- **Import and Export in My Words and Phrases** (**Alt+Shift+F10**, then **Alt+I** or **Alt+X**). Export saves your words, phrases and corrections to a Markdown file or a CSV file with say, write and kind columns. Import adds what is new from either kind of file: you see how many will be added first, nothing you have is replaced, your list as it was is kept as dictation-before-import.md, and you hear the counts, such as "Imported 12 words, 3 already there."
- **Use the shared word list** (**Alt+U** in My Words and Phrases). Off by default. Check it and QUILL Lite uses the same word list as QUILL, QUILL Transcribe and Quill Inkwell, after showing which of your words will be added to it; a word you add in QUILL Lite is then used by all of them from their next phrase. Uncheck it to go back to QUILL Lite's own list, unchanged. A portable copy keeps its own list.

#### Read-back marks, voice editing, live transcripts and Dictate Anywhere
Everything below is shared code, in both editors on the same keys and the same
words (QUILL: Tools > Speech > Live Dictation; QUILL Lite: Tools > Dictation).

- **Punctuation in the read-back** (`readback.py`): marks are said by their
  dictation names ("Hello comma world period", "open quote", "new paragraph")
  whatever the screen reader's punctuation level; Spanish names in Spanish.
  Apostrophes and hyphens inside words and the separators inside numbers stay
  silent; "example.com" is "example dot com". The status bar and braille keep
  the real characters. Setting **Say punctuation marks in the read-back**
  (`windows_dictation_readback_marks`, on), in More Dictation Settings.
- **Clips, snippets, abbreviations and copying by voice**
  (`voice_commands.py`): "copy all", "copy that", "show clips", "show
  snippets", "paste clip N" (1 to 12), "insert snippet <name>" (exact, then a
  unique start, then contained words; several open the list, none says "No
  snippet called X."), "insert abbreviation" / "expand abbreviation". One
  phrase, one undo step; the read-back names it ("Snippet sign off", "Pasted
  slot 3"). Bare "expand <word>" was rejected as a command: it is ordinary
  English.
- **Characters and Markdown** (`vocabulary.py`): spelling mode writes
  punctuation with no spaces; "spell <letters>" spells one word; "spell that"
  respells the last phrase; "caps on/off", "all caps on/off", "no space on/off"
  last until turned off or dictation stops and show in the status bar. New
  "Markdown and code" marks (backtick by count on the line, code fence, tilde,
  vertical bar, caret, greater/less than sign) and phrase-start line marks
  (bullet, numbered item, block quote, heading one to six).
- **Moving and selecting by words** (`editing.py`): "select <words>",
  "select <words> through <words>", "go to / go before / go after <words>",
  "correct <words>", "select again / next / previous", "select sentence /
  line / paragraph", "go to start / end of paragraph". Matching ignores case,
  punctuation and accents, and numbers match both ways; outcome said once
  ("Selected: the cat", with ", line 40" when three or more lines away). Not
  found: the phrase is written and "Not found, written as text." is said.
- **Live transcripts** (`transcript.py`, `windows_dictation_extras.py`):
  Start or Stop Live Transcript (Ctrl+Alt+Shift+PageDown) writes into a new
  untitled document, always at its end, with no commands but the stop phrase,
  no per-phrase cue, no silence stop, fillers removed; a paragraph per pause of
  four seconds, optionally time-stamped (`windows_dictation_transcript_timestamps`,
  off). "Live transcript stopped, N words." on stop; the consent sentence is
  said once (`windows_dictation_transcript_told`). Microphone only.
- **Switch Dictation Language** (Ctrl+Shift+F11), also "switch to Spanish" /
  "cambiar a inglés": saved as the setting, "Español." / "English.", loaded
  models kept for the session. No automatic language detection, on purpose.
- **Pauses**: Longer (2 s) and Longest (3 s) choices; a phrase ending on a
  word a sentence does not end on ("a", "the", "of", "and", "very" and so on)
  is joined to the next, and a spoken full stop is never taken back.
- **Dictation Context for This Document...** (Ctrl+Alt+Shift+PageUp,
  `contexts.py`): per-document description and saved contexts with five
  starters, kept in `dictation-contexts.json` beside `dictation.md`; the
  OpenAI engine's prompt and part of Tidy Dictated Text's instructions; voice
  "dictation context <name>". Local engines cannot use it and the window says
  so. The OpenAI consent text now mentions it.
- **Dictation Status** (Alt+F9): QUILL Lite gains the row; in QUILL, Alt+F9
  answers for Live Dictation whenever Locked Dictation is idle.
- **Dictate in Other Programs...** (More Dictation Settings, Alt+O) hands the
  editor's dictation settings to Quill Inkwell and starts it
  (`anywhere.py`, `dictate-anywhere.json`).
- **Keys**: QUILL's **Forget Remembered File-Change Answers** moved from
  Ctrl+Shift+F11 to Ctrl+Shift+0 (rule 9) to free Ctrl+Shift+F11 for Switch
  Dictation Language in both editors.
- **Tutorials**: five new lessons in both editors (punctuation and symbols,
  fixing a word, snippets and clips, Spanish and back, a live transcript).
- **Docs**: `docs/site/dictation.html` gains a section per feature and a
  "Dictating well" section; `scripts/build_dictation_page.py` names the new
  marks and introduces the new groups.

#### Dictation: hold-to-talk, live words, talking to the AI, and OpenAI with your own key
- **Hold Ctrl+F11 to talk**, after VS Code's hold mode, as an option: held for
  half a second, letting go stops; a quick press still toggles; key repeats are
  ignored. Off by default, so one press starts and the next stops; **More
  Dictation Settings** turns it on (`hold.py`, `windows_dictation_hold.py`). Stopping while a phrase is being heard now waits
  for it and writes it (`live.py`, `recognizer_worker.py`).
- **Live preview with Nemotron**: run as a streaming model on one stream per
  session, its words while you speak go to the status bar and braille as
  "Hearing: ...", never into the document or the undo history; spoken only on
  request, new words only (`streaming.py`, `preview.py`). Nemotron's questions
  now end in question marks: the mark it writes on hearing the next phrase
  corrects the last one, and a phrase that opens like a question closes with one.
- **Words go where you started speaking**, even if the caret moved or the focus
  left while the phrase was recognised ("Written where you started"); the
  caret is put back (`windows_dictation_ports.py`).
- **"Correct that"** and "choose one" to "choose three", with Windows speech
  recognition's alternates; other engines say they have none.
- **Talk to the AI**: Ctrl+F11 in the AI Conversation window's message box,
  with its own **Talking to AI** profile (long pause, fillers removed); sent at
  the pause or on Enter; the microphone is muted while the reply is read, and
  Escape listens at once (`hosted_ai_chat.py`).
- **OpenAI dictation, own key only**: a new speech engine listed only where an
  OpenAI key is saved, off until chosen, with a plain consent; models read live
  from OpenAI's `/v1/models` without the ones OpenAI is retiring, the newest
  pre-selected, never switched silently; Realtime transcription for
  `gpt-live-transcribe`, streamed file transcription otherwise; My Words sent as
  `keywords`; refused in Safe Mode; three reviewed egress entries; a Dictation
  section in `docs/legal/PRIVACY.md` (`openai_models.py`, `openai_transcribe.py`,
  `openai_recognizer.py`).
- **My Dictation Instructions** for Tidy Dictated Text (Ctrl+F3), sent as a
  marked part, with the dictated text treated as data (`instructions.py`).
- **Kind to a modest computer**: the keep-up watchdog gives way to Moonshine
  when a downloaded model falls behind, and models are unloaded five minutes
  after the last session (`keep_up.py`).
- **More Dictation Settings...** (Alt+A in Dictation Settings), a new shared
  window (`dictation_more_dialog.py`); eight new settings; all 24
  `windows_dictation_*` settings now declared once and inherited by both
  editors' settings (`settings_fields.DictationSettings`).
- **Parity**: QUILL's Live Dictation row is now the checkable **Dictation On**,
  as in QUILL Lite, and QUILL shows dictation's state in the status bar; F1
  topics for the live dictation commands; `test_dictation_parity.py` fails on any
  difference in dictation commands, keys or settings.
- A new lesson, **Write by talking**, in both editors' tutorials.
- The dictation plan (`dict.md`) is retired into
  `docs/design/2026-10-05-dictation-plan-and-status.md`, with what is still to
  do (the Spanish recordings and review, baseline-machine measurements, word
  biasing for the local models).

### Transcribing recordings

- **Transcribe a Recording translates into English.** For a recording in Spanish, check **Translate into English** (**Alt+E**) and the transcript comes out in English. It works with the built-in Whisper or a multilingual Whisper you downloaded; with any other model the box is unavailable. The same in QUILL and QUILL Transcribe, on the same models.
- **Transcription results can be reopened from Notifications.** QUILL Lite
  saves each completed transcript privately and adds a completion notice that
  opens it on activation. The transcript stays separate from the document you
  were editing.
- **Transcription model availability is prepared in the background.** The
  recording dialog no longer performs its potentially slow model inspection
  while constructing the window. Cloud choices still require a usable key,
  remain unavailable in Safe Mode, and are never selected automatically.
- **Local transcription returns its transcript.** Local Whisper, Parakeet and
  the other supported engines finish and hand back the text, and Windows Media
  Foundation reads a recording's length when the other readers cannot, so the
  length and estimated time are shown for any file Windows can play.

#### Transcribe a Recording: a recording into text with dictation's engines
- **Transcribe a Recording...** (Shift+F5; QUILL Lite: Tools > Dictation;
  QUILL: Tools > Speech > Live Dictation), one shared command
  (`cmd_transcribe_audio_file`, `tools.windows_dictation_transcribe_file`) in
  `quill/ui/windows_dictation_transcribe.py`, inherited by both editors through
  `WindowsDictationMixin`; QUILL's adapter answers two hooks (its task manager,
  a new tab) and has no command of its own. Shift+F5 under rule 9: free in both
  editors and nothing either does in Word, Notepad or WordPad. The visible name
  is not "Transcribe Audio File" because QUILL's AI menu already has a command
  of that name (cloud Whisper, Transcript Actions).
- **The window** (`dictation_transcribe_dialog.py`): the recording (typed,
  Browse with several at once, or dropped), the language, the speech model --
  every engine this computer has, most accurate first, the most accurate local
  one chosen (`file_models.py`: Parakeet TDT, Parakeet Unified, Nemotron, the
  Whisper family large to small, then the built-in two), OpenAI's file models
  added live for a saved key outside Safe Mode and never preselected -- an
  estimate from the measured speeds, Add timestamps (off unless checked), and
  Obey spoken punctuation and commands (off: "new paragraph" in a recording
  is words).
  There is no destination picker; the completed transcript opens in a new
  document.
- **The pipeline** (`file_transcribe.py`), on the task manager: decode to 16 kHz
  mono a second at a time (`audio_file.py`: libsndfile for WAV, FLAC, Ogg, Opus
  and MP3, Windows Media Foundation through `ctypes` for M4A, AAC, MP4 sound,
  WMA and as a fallback, `media_foundation.py`; ffmpeg only as a last resort
  where the program has one, so QUILL Lite needs none), Silero phrases,
  dictation's engines and model cache (`local_recognizer.transcribe`), OpenAI
  through dictation's own `/v1/audio/transcriptions` path about a minute at a
  time, the composer's spacing and capitals, filler removal and My Words
  corrections as dictation has them, breath full stops taken back, paragraphs
  at two-second pauses. Never the whole recording in memory.
- **Heard and kept**: one sentence at the start, the percentage quietly at each
  quarter and in the status bar as it moves, one sentence at the end
  ("Transcribed meeting.mp3: 12 minutes, 1,804 words, in 6 minutes."), the
  error tone and the reason on failure; every result in Activity. Shift+F5 while
  one runs shows its progress and Stop Transcribing; several files queue.
- **OpenAI** asks before each recording is sent (`FILE_CONSENT_TEXT`, No by
  default); no new endpoint, so no new egress entry.
- Four error codes (`QUILL-DICTATION-FILE-FAILED`, `-CANCELLED`, `-UNREADABLE`,
  `-MEDIAFOUNDATION`); Lite's dictation rows moved to
  `quill/core/lite/commands_dictation.py` (GATE-11); tests in
  `tests/unit/core/test_windows_dictation_file_transcribe.py`,
  `tests/unit/apps/test_lite_transcribe_audio_file.py`,
  `tests/unit/ui/test_dictation_transcribe_dialog.py` and the parity test.

### Sounds, screen readers and staying safe

- **A second sound scheme: VS Code Signals** (2026-11-02). The **Scheme** list in **Tools > Sound Scheme...** (**Ctrl+Alt+Shift+O**) now offers VS Code Signals beside QUILL's own Ink: the accessibility signal sounds from Visual Studio Code, used under the MIT licence. In QUILL Lite they play for errors, saving, printing, corrected words, dictation starting and stopping, and undo and redo; anything they have no sound for stays quiet, or is spoken instead. The choice is the family's: QUILL and the other QuillVille apps play it too, each from the next time it starts. Ink stays the default.
- **Where QUILL Lite's own sounds play, and Alt+Shift+M to turn them off.** The **App Sounds Play On...** button in **Tools > Sound Scheme...** (**Ctrl+Alt+Shift+O**) offers System default, None (no sounds), or any sound card or headset by name. After a change one sound plays on the new card, so you hear where it went. If that card is unplugged the sounds play on the system default until it is back, and QUILL Lite says so once. **Alt+Shift+M** turns QUILL Lite's sounds off and back on where they were, and **Tools > App Sounds (formerly Quiet Mode)** shows a check mark while they are on. Each QUILL app keeps its own choice; "Share these choices with my other Quill apps" keeps them in step. Your screen reader is never moved. Asked for on QUILLVille by Rick Lewis.
  Until now Alt+Shift+M silenced QUILL and QUILL Lite together; it now silences the app you are in. **Sound notifications** in QUILL's Settings still silences every QUILL app at once.
- **If your screen reader stops, your work is saved first.** QUILL Lite now
  checks every thirty seconds that NVDA or JAWS is still running. When it has
  missed it twice in a row, every document with unsaved changes writes its
  spare copy at once, and the status bar says what happened, for example "NVDA
  appears to have stopped. Your work is safe: 2 documents snapshotted to
  autosave. QUILL Lite keeps running; restart your screen reader when ready."
  When the reader is back you hear "NVDA is running again." QUILL Lite never
  closes because of it, and there is nothing to turn on. QUILL has the same
  protection, and the two now share the code. See *If your screen reader
  stops*.
- **Routine settings saves run in the background.** Preferences, recent
  files, window/view settings, spelling, page setup, recovery-related settings
  and update choices queue detached settings snapshots on one ordered writer.
  Pending requests keep the latest settings; failures remain visible in
  Activity with Retry and Open Folder. Shutdown waits for queued settings
  writes; this is not a promise that every shutdown path is nonblocking.

#### Activity, Repeat Last Result, and saves that tell the truth
- **Help > Activity... (Shift+F9)** lists every result this session, newest
  first, each with what you can do about it: Retry, Open Folder, Copy
  Details, Clear List. **Help > Repeat Last Result (F9)** says the newest
  result that mattered again. The same two keys and the same window in QUILL,
  Quill Radio and QUILL Cast; every document window shares one list, and
  work still running is listed beside what finished
  (`quill/core/activity.py`, `quill/ui/activity_window.py`,
  `quill/apps/lite_window_activity.py`).
- **A settings save that fails is said once, with a way back.** Every settings
  and history writer in the family -- QUILL Lite's and QUILL's settings, Quill
  Radio's and QUILL Cast's history, the podcast library -- goes through one
  guard that reports how the write went. A failure reaches Activity with the
  reason (disk full, denied, read only, missing folder), a Retry that writes
  the same thing again and an Open Folder; the same file's failure is not
  repeated for a minute, and the save that later works is said too
  (`quill/core/persistence_outcome.py`, `quill/ui/persistence_reporting.py`).
- **Background work that finishes after its window closed is not lost.** It
  used to be dropped without trace. It is now a review row in Activity, never
  spoken (`quill/ui/surface_lifetime.py`).

#### Find a setting, a focus repair with limits, and a tidier close
- **Preferences has a Find a setting box.** It searches each setting's name,
  what the screen reader calls it and its help text; Down reaches Matching
  settings and Enter moves focus to the control. Ctrl+F returns to the box,
  Escape clears it first, and searching never changes or saves a setting
  (`quill/ui/preferences_search.py`, shared with every app's Preferences:
  Quill Radio and QUILL Cast have the same box).
- **Alt+Tab back into QUILL Lite puts focus in the document.** The activation
  repair runs once with one bounded follow-up check; menus, real fields such
  as Find, hidden windows, deactivation and shutdown are left alone, and a
  stale callback from an earlier activation does nothing.
- **A settings save that fails is reported, not discarded.** Your choices stay
  active for the session, the warning stays reviewable in the status bar's
  Message cell, reopening Preferences retries the save, and Preferences no
  longer says "saved" when it was not. Diagnostics carry no raw file-system
  errors or paths.
- **Closing is tidier.** The inbox that receives documents from a second
  launch stops before the documents are destroyed; a cancelled close keeps it
  running; documents sent while QUILL Lite closes are opened next time; and a
  deferred update check never starts once closing has begun.

#### A focus repair that does not take leaves a trace
- When the Alt+Tab focus repair is overruled, QUILL Lite now counts it and
  writes one line to its log: `QUILL-LITE-FOCUS-MISS`, the kind of control that
  holds focus, and how many times this session -- no titles, labels or text.
  It says nothing aloud. This is what a support bundle needs to tell an
  intermittent focus report from a one-off (`quill/apps/lite_shell.py`).

#### Two instances stop undoing each other's preferences
- **Last closed used to win the whole file.** With `--new-instance`, both
  processes wrote their whole copy of the settings, so whichever saved last
  reverted every preference the other had changed. A save is now a three-way
  merge per field against the file as it is at that moment: fields this
  instance changed are written; the rest keep what is on disk. The running
  instance is never changed under the listener; the other's choices apply at
  its next launch (`quill/core/lite/settings_merge.py`,
  `quill/apps/lite_settings_persistence.py`,
  `tests/unit/core/lite/test_lite_settings_merge.py`).

#### Exit without a traceback

- **A crash on the way out.** Closing QUILL Lite could end with
  `RuntimeError: wrapped C/C++ object of type Panel has been deleted` from
  the status bar's refresh. The close path stopped the bar's coalescing
  timer and then destroyed the window, and the teardown in between -- the
  editor's own last text and focus events, the settings flush -- marked the
  bar stale again, which re-armed the timer on a window about to be gone.
  The stop is now one-way: once the window is closing, marking the bar
  stale arms nothing, and a refresh that somehow reaches a destroyed panel
  returns instead of raising (`quill/apps/lite_window_status.py`,
  `tests/unit/apps/test_lite_status_lifetime.py`).

### Menus, help and the user guide

- **Help > What's New** opens this changelog in your browser. It
  has no key in QUILL Lite, as in QUILL, where Ctrl+Shift+F1 is the User Guide:
  press **Alt+H**, then **W**. Every QUILL family app now has the same item; in
  the standalone apps it is **Ctrl+Shift+F1**.
- **A full menu bar with every document closed**. Closing the last
  document used to leave File with three items: New, Open and Exit. Now the
  window offers **File** (New, New Rich Text Document, New Plain Text Document,
  Open, Recent Documents, Reopen Last Session, Exit), **Tools** (Preferences,
  the Keyboard Manager, the Sound Scheme, backing up and restoring settings)
  and **Help** (Help for This Window, Tutorials, Keyboard Shortcuts, Get Help
  from Support, Check for Updates, Release Channel, What's New and About), with
  the same names, order and keys as in a document window, including any keys
  you have changed. A feature switched off in Customize Features is off there
  too. Activity and Repeat Last Result need a document window.
- **Every Alt key in Preferences works.** Four letters were each claimed by two controls, so pressing one moved between the pair instead of choosing. **Look for updates when QUILL Lite starts**, **Turn two hyphens into an em dash**, **Feature profile** and **Change Font...** have no Alt letter, because none was free, and Tab still reaches them.
- **The user guide's menu paths are checked against the real menus.** Every
  menu path and every command named beside its key in this changelog and the
  user guide is now compared, before each release, with the menus a new install
  shows. A command that is only there once you switch something on, such as AI
  help or timestamped backups, has to say in the same chapter how to switch it
  on. The first run found the Sound Scheme path written as if App Sounds Play On
  were a menu (it is a button in the Sound Scheme window), now corrected.
- **The user guide helps you choose a speech engine.** Chapter 9 has a new
  section, "Which engine should I choose?": privacy, speed, accuracy, memory
  and Spanish in plain words, what the Lightweight, Balanced and High accuracy
  tiers mean, the **Recommended for this computer** line and Speech Models'
  **What matters most** (**Alt+W**), **Recommendation** (**Alt+C**) and **Show
  Recommended Model** (**Alt+S**), with examples and a worked example from
  advice to download. The engine table now lists every choice, including
  downloaded models and the speech providers, and says Whisper dictates
  Spanish too (it said English only). "Speech providers: dictation with your
  own account" now explains what is sent, the question with No as the default,
  Windows Credential Manager, Test Connection, which providers show words
  while you speak, and the limits. The guide also says the models folder is
  shared with QUILL Transcribe and Quill Inkwell, and that **Dictate in Other
  Programs...** (**Alt+O**) hands your settings to QUILL Transcribe when it is
  installed, and to Quill Inkwell otherwise.
- **The user guide's speech model sections are rewritten**.
  "Better accuracy: optional speech models" has a new "How we chose: tested on
  real speech" with the English and Spanish results; "Nemotron or Parakeet:
  which should I try?" now says Parakeet makes fewer mistakes and Nemotron is
  the one that shows your words while you speak; "Which model for which
  recording" and the tiers follow the same results. The synthetic-voice table
  of 5 October is gone.
- **Worked examples in the Dictation commands guide**. The
  *Dictation commands* file, and the list "what can I say" opens, now end with
  worked examples (what you have, what you say, what you get) and the limits,
  including what cannot work in another program. Every example is checked by
  automated tests in QUILL Lite and QUILL. How accurately and how quickly each
  engine hears you was not measured then; it has been since (see "Speech model
  advice from real speech", under Dictation).
- **QUILL Transcribe is released on 1 November 2026.** The user guide's list of QuillVille apps that open full screen and remember their window ("The window") now names QUILL Transcribe, the family app that types what you say into other programs. Nothing changes in QUILL Lite itself: Ctrl+F11 still dictates into your document, and Dictate in Other Programs still hands your settings to QUILL Transcribe when it is running.

#### Keyboard Manager on Ctrl+Alt+Shift+Space
- **Tools > Keyboard Manager moves from Ctrl+Alt+Shift+R to
  Ctrl+Alt+Shift+Space**, with QUILL's Keymap Editor (family rule 2). The old
  key is Quill Radio's system-wide show and hide key, so while Radio ran the
  Keyboard Manager never opened (`quill/core/lite/commands.py`,
  `quill/core/keymap.py`).

### Updates, installing and release channels

- **Pinned to the taskbar, QUILL Lite opens as itself.** Reported on
  QUILLVille: QUILL Lite pinned to the taskbar from its running window asked
  "Several QuillVille apps are installed. Which one do you want to open?",
  and the copy it then opened ignored your settings and said its speech
  engines were not included. Windows had pinned the shared QuillVille runtime
  instead of QUILL Lite. QUILL Lite's shortcuts now carry its own taskbar
  identity, so a new pin opens QUILL Lite through its own launcher, like the
  desktop icon. An older pin still asks once which app you want, then opens
  it the same proper way. To replace an old pin, unpin it and pin QUILL Lite
  again after you update. Every QuillVille app has the same fix.
- **Portable 1.1.2: update by hand**. The release notes now tell
  anyone with the portable QUILL Lite 1.1.2 not to use Install and restart now,
  because the updater inside 1.1.2 can delete the copy's `data` folder, and
  give the steps to update by hand: back up `data`, unzip the new copy next to
  the old one, copy `data` back. Installed copies are not affected.
- **Updating keeps your settings where QUILL Lite looks for them.** A portable copy now updates by putting the new version in the old folder's place and moving your `data` folder across. Run for the first time before release, the new way would have put your data one folder too deep, and the old in-place copy would have deleted it, because every portable zip carries its own small `data` folder. Both are fixed.
- **A failed update undoes itself properly.** If the new version is stuck, it is closed before the old one is put back; an undo that can't finish leaves things as they were instead of saying it went back; and the first update after you install says so too when it has to go back.
- **No administrator prompt for an update.** The installer runs quietly as you, since QUILL Lite is installed for you alone. If it doesn't finish, QUILL Lite opens again as the version you had and tells you the update could not be installed.
- **The Beta engine's 335 MB come back.** When the last app on Beta returns to Stable, its separate copy of the shared engine is removed, as the Release Channel window promised.
- **Runs on Python 3.14, and older runtimes are cleaned up.** The shared QuillVille
  runtime QUILL Lite 2.0.0 installs is Python 3.14. The installer then removes older
  runtimes (Python 3.13) that no installed QuillVille app uses any more; one that
  an app or a shortcut still points to is left alone. Portable copies carry their
  own Python and change nothing outside their folder.
- **HTTPS uses the Windows certificate store.** Python HTTPS requests use
  trusted Windows and organization-managed roots without turning off hostname
  or certificate verification. Genuinely invalid certificates still fail.
  Portable packaging checks that the declared certificate-store backend is
  included.
- **The installer is current-user only.** It no longer offers an all-users
  install that requires administrator approval; QUILL Lite and the shared
  runtime go in your Windows profile.

#### Release channels: safe ways back, background downloads, and updates that undo themselves
- **Coming back to Stable can now go straight back** when Stable can read
  everything QUILL Lite has saved. When it can't, the window says so and offers to
  wait for Stable or to put back the copy saved when you joined Beta (a copy of
  how things are now is saved first).
- **Beta and Dev download updates in the background** and never install
  without asking; they wait on a metered connection, during Quiet Hours and
  while Quill Radio records.
- **Beta and Dev get their own copy of the shared engine** (about 335 MB, gone
  when the last app returns to Stable), so moving one app never touches the
  others. The "move together" rule is lifted for installs that have it.
- **A failed update undoes itself** and says so the next time QUILL Lite starts;
  Update History records it.
- Updates come from a signed list of versions, with downloads checked against
  it and resumed when interrupted.

#### Release channels: Stable, Beta and Dev
- **Help > Release Channel...** (no key), and a Change release channel...
  button in Settings, open the family's shared window (`quill/ui/updates/`). The
  choices only explain as you arrow; Beta and Dev ask first in plain words and
  need "I understand" checked; a zip of QUILL Lite's settings, keys and recent
  files is saved to `channel-snapshots` before anything moves. QUILL Lite shares
  the QuillVille engine with Quill Radio and QUILL Cast, so for now they join
  Beta together. Coming back never installs an older version; QUILL Lite waits
  for Stable to catch up and says so.
- Check for Updates honours the channel and picks the newest release by version,
  not by GitHub's list order (it used to take the first stable one listed), and
  asks for 100 releases a page. Each launch records the data formats QUILL Lite
  writes in `data-format-ledger.json` (recording only).
- No chord, the same as QUILL, Quill Radio and QUILL Cast: Alt+Shift+F4 was
  tried and dropped, because in a dialog Windows reads it as Alt+F4 and closes
  the window (family rules 4 and 9; `KEYLESS_WITH_REASON` in
  `tests/unit/core/lite/test_lite_commands.py`, `cmd_release_channel` ->
  `help.release_channel` in the parity table).

#### Portable copies start from a folder with a space in its name
- A portable copy unpacked to a folder whose name has a space in it said it did
  not start. The QuillVille launcher passed its own path to Python unquoted,
  so Python read it as two words; the same mistake split a document opened
  from File Explorer out of such a folder. Every release before 2.0 had it
  (`quill/native/launcher/cmdline.c`).

#### QUILL Lite as your Windows text editor
- **The installer always registers QUILL Lite as a capable text editor and
  takes nothing over.** A `QuillLite.Document` ProgID (DefaultIcon,
  `shell\open\command` = `"{app}\QuillLite.exe" "%1"`), a `QuillLite.Document`
  value in `OpenWithProgids` for .txt .text .log .md .markdown .rtf .html .htm
  .csv, `Applications\QuillLite.exe` (FriendlyAppName, SupportedTypes), and
  `Software\QuillLite\Capabilities` + `RegisteredApplications`, so QUILL Lite
  is listed in Settings > Apps > Default apps. HKA: HKCU for a per-user
  install, HKLM for an administrator one; every key and value goes on
  uninstall, and a type's own key never does. `ChangesAssociations=yes`. The
  optional "assoc" component, Custom installs only and drawn as a check list
  a screen reader reads as unchecked, is gone. No `UserChoice` key is ever
  written.
- **Make QUILL Lite My Text Editor...**, a button in Preferences under Windows
  and your files (no menu row and no key, in either editor), explains
  what Windows lets an app do and what the user chooses, writes the same keys
  for the current user pointing at the running `QuillLite.exe` (so a portable
  copy works), and opens Default apps on QUILL Lite's own page
  (`ms-settings:defaultapps?registeredAppUser=QUILL%20Lite` on Windows 11,
  the general page on Windows 10). When an administrator install already
  registered this copy for everyone, it writes nothing and opens the
  `registeredAppMachine` page instead, so no uninstaller-orphaned copy is
  left in the profile.
- **Open QUILL Lite instead of Notepad**, a checkbox beside it, off by
  default. It sets `Debugger` = `"<launcher>" --notepad`
  under `Image File Execution Options\notepad.exe` (HKLM, every user), on the
  parent key and on each Windows 11 `UseFilter` subkey whose `FilterFullPath`
  is a Notepad, through one `cmd.exe /c reg.exe ...` run with the `runas`
  verb after a confirmation that names the scope, the administrator prompt,
  and the undo. Turning it off removes only QUILL Lite's own values; another
  program's replacement is named before it is replaced and never removed. The
  checkbox is read back from HKLM each time Preferences opens. On Windows
  11 it then explains the Notepad app execution alias and offers
  `ms-settings:advanced-apps`. The uninstaller removes any value naming its
  own `QuillLite.exe`, asking for approval when it is not elevated.
- **`--notepad` on the command line**: Windows' own Notepad path is dropped,
  Notepad's switches (/A /W /P /PT) are dropped, an unquoted path with spaces
  is joined back into one file, and no file means a new plain text document.
  /P opens the file rather than printing it. The handover to a running copy
  is unchanged.
- Code, shared with QUILL, which has the same two settings: `quill/core/windows_editor.py`
  (what to write, wx- and registry-free, one profile per app),
  `quill/platform/windows/editor_registration.py` (winreg, `ShellExecuteEx`
  runas, Settings), `quill/ui/text_editor_commands.py` (the flows) and
  `quill/ui/text_editor_prefs.py` (the Preferences group, the only door).
  QUILL Lite binds its profile in `quill/core/lite/windows_editor.py` and
  `quill/apps/lite_window_text_editor.py`. Tests:
  `tests/unit/core/lite/test_lite_windows_editor.py`,
  `tests/unit/apps/test_lite_text_editor_commands.py`,
  `tests/unit/scripts/test_quilllite_text_editor_installer.py`.

### Shared runtime and licensing
- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Lite does not itself expose GLOW. Its exact source, and that of
  every other GPL, LGPL or AGPL part, is published with each release. Portable
  editions leave GLOW, and with it PyMuPDF, out. See Licences and Notices.
- **Windows OCR runtime.** The shared Windows OCR projections move to PyWinRT
  4.0.3 and the Windows SDK 10.0.28000.2705 line. This is a dependency
  migration, not a new OCR feature or a claim that new packages are published.

## 1.1.2 -- 2026-09-30

### Install and restart now installs, and restarts

- **The one-click update ran nothing.** Choosing *Install and restart now*
  closed QUILL Lite and then nothing happened: no installer, no restart, and no
  log to say why. The app's launcher runs it inside a Windows job that ends
  every process the app started when the app closes -- a safety net so a
  crashed launcher never leaves a hidden process behind -- and the small
  helper that waits for the app to close and then runs setup was one of those
  processes. It was ended while it waited. The helper now leaves that job
  before it starts: launchers from this release allow exactly that, and under
  a launcher already installed it is started by Windows' own management
  service instead, outside any job. Tested against real Windows job objects of
  both kinds, and against the old code, which loses its helper every time
  (`quill/core/self_update.py`, `quill/native/launcher/launcher.c`).
- **A failed update leaves a log.** The helper writes to an `updates` folder
  that did not always exist, so a failure left no trace; the folder is now made
  first.
- **Updating from 1.1.1 or earlier:** those versions still carry the old
  helper, so this one update is by hand once. Choose *Open folder* in the
  update window and run `QuillLite-Setup-Shared-1.1.2.exe`, or download it from
  quillforall.org. From 1.1.2 on, *Install and restart now* works.

## 1.1.1 -- 2026-09-30

### The version number that ran ahead of the release

- **Why 1.1.1 exists.** It is 1.1.0 with one thing changed: the number. QUILL
  Lite's version was set to 1.1.0 in the source on September 25, four days
  before 1.1.0 shipped, and Quill Radio 3.0.3 and 3.0.4 were built from that
  source in between. The shared QuillVille Runtime those Radio installers put
  on a computer carries every app's code, QUILL Lite's included -- so on any
  computer with Radio 3.0.3 or 3.0.4, Help > About QUILL Lite already said
  1.1.0, and Check for Updates, comparing 1.1.0 with 1.1.0, said "you are up to
  date" and never offered the real release with the ChatGPT subscription,
  pictures and dictation. 1.1.1 is newer than any number a runtime could have
  claimed, so every copy is offered it.
- **The version no longer comes from the shared runtime.** The installer now
  writes the version it installed into QUILL Lite's own folder
  (`quill-app-version.ini`), and Check for Updates and Help > About read that,
  not the constant inside whatever runtime happens to be on the computer. A
  sibling app's newer runtime can no longer make QUILL Lite look up to date.
  When the runtime's code is from a different release, About says both, for
  example "1.0.0 (running shared runtime code 1.1.0)", so support can see it
  (`quill/core/app_version.py`; Quill Radio reads its version the same way).
- **And the builds refuse to create the mismatch: GATE-SIBVER.** Every release
  build checks each app's source version against its newest published release
  before the runtime is built, and fails when an app is ahead of its release
  without being the app that build is releasing (`scripts/check_sibling_versions.py`,
  wired into every `build_release.ps1`). A version number changes in the
  release commit, and never before. Its first run caught the next one waiting:
  Quill Radio's source already said 3.1.0, unreleased, so it is held at 3.0.4
  until Radio's own release.
- If you are on 1.1.0 already, nothing else is different; 1.1.1 is the same
  QUILL Lite.

## 1.1.0 -- 2026-09-29

### Your ChatGPT subscription, pictures described, and web search (2026-09-29)

- **Use My ChatGPT Subscription** (Tools > AI, **Alt+F5**). If you already pay
  for ChatGPT, QUILL Lite runs every AI command on that plan: **Continue with
  ChatGPT** opens your browser on OpenAI's own sign-in page, you allow "QUILL
  Lite" to use your plan, and you come back signed in -- no key, no monthly
  allowance, no size limit, no per-request bill, nothing through QUILL's
  servers. QUILL Lite registers itself with OpenAI at sign-in (there is no
  secret in the build), signs in with PKCE, checks the ID token's issuer,
  audience, nonce and expiry, and keeps only the refresh token in Windows'
  credential store under its own name; the access token lives in memory and is
  renewed as needed. A sign-in is used ahead of a saved OpenAI key. **Sign Out**
  (two presses) asks OpenAI to revoke it and forgets it here; **Forget on This
  Computer** forgets it here only; neither button exists until you are signed
  in (`quill/core/ai/chatgpt_account.py`, `quill/ui/hosted_ai_chatgpt.py`).
- **The model is your plan's list.** Read from your account the moment you
  sign in, Luna 6 and GPT-6 first, the first one chosen for you, and saved as
  you arrow to another. **Refresh Models** reads it again.
- **Ask About an Image** (Tools > AI, **Ctrl+F5**). The first AI command that
  takes a file: choose a JPEG, PNG, WebP or GIF, type a question or none, and
  hear what the model sees -- a description written for a blind reader, with
  any text in the picture transcribed exactly. The file is checked and
  re-encoded before it is sent, so a mislabelled or damaged file is a sentence
  rather than a failed request. The answer opens in an **Image Description**
  window with Insert Below, Copy, and Ctrl+Z to take an insert back. With no
  sign-in it says so and opens the account window
  (`quill/ui/hosted_ai_image.py`, `quill/core/ai/chatgpt_client.py`).
- **Allow web search.** A checkbox in the account window, off by default. On,
  the model may search the web through OpenAI to answer a general question, a
  question about the document, or a conversation turn.
- **Tidy Dictated Text** (Tools > AI, **Ctrl+F3**). Dictation's AI: the
  selection, else the paragraph at the cursor, goes to the model with an
  instruction to correct misheard words, punctuation, capitalisation, fillers
  and false starts and change nothing else; the Tidied Dictation window offers
  Replace My Selection, and Ctrl+Z takes it back as one step. Runs on a ChatGPT
  plan or an own key only (the free service has no such template); with
  neither it opens the account window and says why
  (`quill/ui/hosted_ai_chatgpt_commands.py`, `INSTRUCTIONS["tidy_dictation"]`).
- **The same seventeen tools, the same words.** On the plan, requests carry the
  gateway's own instructions through OpenAI's Responses API (`store=false`,
  `stream=true`, as the plan requires), so a summary is the same summary
  whichever way it travels. Conversations go as real turns.
- **Usage and About follow the route.** Usage (Ctrl+Alt+Shift+F9) opens the
  account window on a plan, with **Open ChatGPT Usage** for the plan's own
  page; About names the account and the model.
- **Five error codes** with a next step each: `QUILL-AI-CHATGPT-SIGNIN`,
  `-SIGNED-OUT` (OpenAI no longer accepts the sign-in; it is forgotten locally
  and Continue with ChatGPT starts clean), `-LIMIT` (the plan's usage for now),
  `-UNAVAILABLE` and `-FAILED`.
- **QUILL has the same two rows on the same two keys**, in its AI menu, from the
  same shared module; and **Quill Radio** gains Ask QUILL Radio on the same
  sign-in, as its own agent. Each app appears as itself under Apps in ChatGPT's
  settings, and signing one out leaves the others connected.

### Coming back to QUILL Lite puts you back in your document (2026-09-29)

- **Alt+Tab back into QUILL Lite lands in the edit box.** A reader wrote that after Alt+Tabbing to another program and back, focus did not always return to the document, and that it was hard to reproduce -- pressing Ctrl+Tab once seemed to cure it. Both halves have the same cause. QUILL Lite keeps its documents inside one window, and Alt+Tab can only see that outer window; Windows then puts focus back wherever it was last inside it, which after an Alt+Tab can be the window frame itself rather than the edit box, and nothing moved it on. Ctrl+Tab and Ctrl+F6 set focus on the document explicitly, so switching documents once corrected what Windows remembered and the problem stopped for the rest of the session. Coming back to QUILL Lite now puts focus in the document. A box you had moved to on purpose keeps it -- Find, a field you tabbed to, a window that opened as QUILL Lite came forward -- because taking focus away from those would be the worse bug (`quill/apps/lite_shell.py`).

### Dictation, made reliable, and taught your words in a window (2026-09-28)

Nine items from the dictation plan, all shared with QUILL's Live Dictation.

- **Escape cancels the phrase being heard.** While the status cell says
  "hearing you", Escape throws the phrase away, nothing is written, and you
  hear "Cancelled". Ctrl+F11 still stops and keeps what you said; when nothing
  is being heard, Escape is untouched. The engine's half-finished audio is
  discarded too, so a phrase it finalises afterwards is not written late.
- **The microphone watchdog.** A device that stops delivering sound, or delivers
  digital silence for three seconds, pauses dictation: "The microphone stopped.
  Dictation is paused and will resume when it comes back." Dictation stays on,
  the status cell says "paused, microphone lost", and the device is tried every
  two seconds; "Microphone back. Listening." resumes it. A quiet room never
  counts as silence.
- **One Ctrl+Z per phrase.** A phrase that replaced a selection was two undo
  steps (remove, then write). Every phrase now goes in through the same
  single-undo path the AI inserts and paste use, so "scratch that" and Ctrl+Z
  always agree.
- **Read-only documents refuse before the microphone opens**, in the plan's
  words: "This document is read-only, so dictation cannot write here."
- **The engine heals itself.** The first time the speech engine stops
  answering, it is restarted silently; a decode that raises is retried once on
  a freshly loaded engine. The second failure is reported by name with a next
  step: "Moonshine stopped working. Try Whisper in Dictation Settings."
- **One dictation session at a time.** Ctrl+F11 in a second document while
  dictation runs in the first moves it there -- "Dictation moved to Letter.txt"
  -- instead of two sessions fighting for one microphone.
- **Dictate into any text box.** Ctrl+F11 in Find, either Replace box, or the
  AI pad's question dictates there; a paragraph break is a space in a one-line
  box, and nothing there gets a closing full stop.
- **Recent Phrases...** (Shift+F11): the last twenty phrases this session,
  newest first, with Insert Again (one undo step) and Copy. Memory only.
- **My Words and Phrases...** (Alt+Shift+F10, and the button in Dictation
  Settings that used to open the file): a window with Add Word, Add Phrase,
  Add Correction, Edit and Remove. **Corrections** are new: what the engine
  keeps hearing wrong and what to write instead, applied after recognition on
  every engine. Each change is saved at once and said back. Open the File is
  still there for anyone who prefers `dictation.md`, which is unchanged in
  shape apart from its new Corrections heading.
- Also fixed on the way: the explanatory sentences in the starter
  `dictation.md` were being read as vocabulary words.

### Launcher (2026-09-28)

- **When QUILL Lite cannot start, it says so.** `QuillLite.exe` starts the
  app's Python engine and used to discard the result: the engine has no
  console, so an error at start-up went nowhere, and a file Windows refused to
  load ended it before any Python ran. Now the launcher keeps a launch log of
  everything the engine reports (`data\logs\launch.log` beside a portable
  copy; `%APPDATA%\Quill\logs\QuillLite-launch.log` for an installed one) and,
  when the engine exits with an error, opens one plain message a screen reader
  reads on its own: "QUILL Lite did not start", the reason in words, where the
  log is, and the support address. A missing DLL, a damaged or 32-bit file and
  "access denied" each get their own words. Opening `QuillLite.exe` from inside
  the zip, before extracting it, is recognised and explained. Shared with every
  QuillVille app (`quill/native/launcher/launch_report.c`); first shipped in
  Quill Radio 3.0.4 and Quill Converter 1.0.0.

### Updates (2026-09-28)

- **Install when I close.** When an update has downloaded, the window offers
  it beside **Install and restart now**: keep working, and the update is
  installed the next time you close QUILL Lite; the next time you open it, it
  is the new version.
- **A portable copy updates itself.** The portable updater refused ("not a
  packaged build") because the running Python is the bundle's `pythonw.exe`;
  it now updates the folder `QuillLite.exe` is in, keeping `data`, and restarts
  through `QuillLite.exe`.
- **The Tutorials book opens** from a packaged copy again: it looked for its
  documents beside the shared engine rather than beside `QuillLite.exe`.

### Installer (2026-09-26)

- **The installer's checkboxes are real Windows checkboxes.** Create a desktop
  icon and Launch QUILL Lite now tell a screen reader whether they are checked;
  the old list announced every box as not checked. Both still start unchecked.

### Support (2026-09-26)

- **No GitHub token, in the app or the build.** Every message from QUILL Lite
  already went to support@community-access.org through your own mail program;
  now the build stops generating and embedding the bundled GitHub "feedback
  token" it never needed, and a release no longer fails without one
  (`-TokenFile` and `-SkipToken` are gone from `scripts/build_release.ps1`).
- **Get Help from Support is email, and only email.** The feedback-hub
  dialog it used to try first is gone, and with it any way for a support
  message to end up as a public issue.
- **The email field says what is true.** Its F1 help used to warn that leaving
  it empty meant nobody could answer you. The message goes from your own mail
  account, so support can answer that; the field is for an answer somewhere
  else.
- The user guide's **Getting help** section is now a full step-by-step
  walkthrough: every field and its key, what happens after Send, what to do
  with no mail program, and what is and is not included.

### AI help

- **Ten writing tools** in the AI pad (**Ctrl+Alt+G**), which goes from seven
  choices to seventeen: **Shorten**, **Simplify**, **Make more formal**, **Make
  friendlier**, **Turn into a list**, **Find action items**, **Suggest
  headings**, **Continue writing**, **Write an email reply** and **Translate**
  (a **Translate into** list of twenty languages appears when it is chosen).
  Each works on the same passage Summarize does and is one request of the same
  size; each has a monthly share of 60 and can be switched off on the service.
  The table lives in `quill/core/ai/writing_tools.py`, shared with QUILL.
- **Have a conversation.** A seventh choice in the AI pad (**Ctrl+Alt+G**)
  opens the **AI Conversation** window: talk back and forth, and each reply
  remembers what was said before. **Follow Up** in every answer window carries
  on from that answer (a follow-up to a question about the document keeps
  sending the same passages). Focus stays in the message box; each reply is
  read aloud as it arrives. On the free service every message is one request,
  conversations have a monthly share of 40, and the conversation so far is sent
  only as far as the ordinary size limit allows -- so a turn never costs more
  than any other request, and the window says when a long conversation starts
  forgetting its beginning. With your own OpenAI key the whole conversation
  goes, with no limit.
- **Ask a general question.** A sixth choice in the AI pad (**Ctrl+Alt+G**):
  type any question and get an answer, with nothing from your document sent.
  One question, one answer -- not a conversation -- so it fits the free
  allowance. Its answer may run to about 750 words.
- **No limits with your own OpenAI key, and warnings instead.** Nothing is
  refused for size, the answer is not capped, and a question about the document
  sends the whole document rather than three passages. Before you send, the pad
  says how many words are going, roughly what they cost with your chosen model,
  and when the text is more than the free service or the model would take.

### Dictation

- **Dictation** (**Tools > Dictation**, **Ctrl+F11**). Press it, talk, and
  pause: each phrase is written at the cursor, a soft tone confirms it went in,
  and the words are read back so you can hear whether they are what you said.
  It keeps listening until you press Ctrl+F11 again or say "stop dictation".
  Nothing to download, nothing leaves the computer, and no recording is kept.
- **Punctuation by itself.** The built-in engines add full stops, commas,
  question marks and capitals as you speak. Saying a mark yourself always
  wins, and a full stop that a mid-sentence pause put in is taken back out when
  the next phrase carries on ("and", "which", "to"...). "New paragraph" ends
  the sentence before it.
- **Four speech engines.** Moonshine (the default) and Whisper ship inside
  QUILL Lite and recognise English on the computer; Windows speech recognition
  can use any speech language installed in Windows; Windows voice typing hands
  over to Windows+H. Chosen after measuring eight candidates for accuracy,
  punctuation, speed on one processor core and size -- Moonshine was the most
  accurate and by far the fastest.
- **Spoken punctuation, layout and symbols** anywhere in a phrase: punctuation,
  quotes, brackets and braces, hyphen, dash, slash, backslash, underscore, at
  sign, hash sign, dollar and percent signs, ampersand, asterisk, plus, minus
  and equals signs, new line, new paragraph and tab. "Literal" in front writes
  the word instead.
- **Voice commands**, each as a whole phrase: scratch that, undo that, select
  that, capitalize that, all caps that, no caps that, delete word, delete
  sentence, read that, go to beginning or end of line, go to top, go to end of
  document, what can I say, stop dictation. The ones that change the last
  phrase refuse, and say so, if you have typed into it since.
- **Spelling mode**: "start spelling", then letters -- by name or with the
  phonetic alphabet -- with "capital" and "space", then "stop spelling".
- **The wake phrase**: say "Quill dictate", or a phrase of your own, to start
  dictation without the keyboard; anything said after it in the same breath is
  written. Off until you switch it on. It listens only while QUILL Lite is the
  window in front, drops everything that does not begin with the wake phrase,
  and closes the microphone when another program comes forward.
- **Your own words and phrases**: a vocabulary that corrects near misses to your
  spelling, and replacements (`say => write`) that are your own spoken phrases,
  in a file opened from Dictation Settings. The same format QUILL uses.
- **What can I say**: every phrase dictation acts on, in a window you can read
  with the arrow keys (say "what can I say", or press Dictation Commands in
  Dictation Settings), and as a published page, **Dictation commands** --
  both generated from the table dictation itself reads.
- **Dictation Settings** (**Alt+Shift+F6**): engine, Windows speech language,
  microphone by name, what you hear after each phrase (a sound, the words read
  back, both, or neither), what "dash" writes, the tones and words for on and
  off, and the wake phrase.
- **A Dictation cell in the status bar**: off, listening, hearing you, writing,
  spelling, or waiting for the wake phrase. Enter on it starts or stops
  dictation. Fourteen cells now, where there were thirteen.
- **Dictation is a feature area** in Customize Features, on by default and off
  in the WordPad and Notepad profiles. Switching it off closes the microphone.
  Twenty areas now, where there were nineteen.
- **QUILL has the same feature on the same keys** (Tools > Speech > Live
  Dictation), from the same shared code, and reads the same `dictation.md` its
  Locked Dictation uses.

### Five finer dictation choices, and Just write what I say

- **Just write what I say** (`windows_dictation_continuous`, off): a pause does
  nothing -- the engine's end-of-phrase full stop is removed and the next
  phrase continues the sentence (a capital earned only by the pause goes; "I"
  stays), no phrase tone, no read-back, and whole-phrase commands are written as
  words. Spoken marks and the stop phrase still work.
- **Automatic punctuation** on or off for Moonshine and Whisper
  (`windows_dictation_auto_punctuation`): off strips the engine's marks and the
  capitals they alone earned.
- **Pause before a phrase is written** (`windows_dictation_pause`: short 0.5 s,
  normal 0.8 s, long 1.4 s), handed to the voice detector, and to Windows
  speech as `ComplexResponseSpeed`.
- **Remove filler words** (`windows_dictation_remove_fillers`), word by word
  with QUILL's own filler lists, so punctuation stays with real words.
- **Stop after silence** (`windows_dictation_silence_minutes`: never, 1, 5, 10),
  checked every 15 seconds only while writing; spoken as "Dictation off after N
  minutes of silence."
- **Test Microphone**: four seconds on the chosen microphone; the peak level in
  words, and what Moonshine or Whisper heard; spoken and kept in a field.
- Dictation Settings is now **two columns**, so it fits a 768-pixel screen.
- `DictationPreferences` moved to `quill/core/windows_dictation/preferences.py`
  (re-exported from the controller); the choices live in `options.py`.

### Stop phrase

- **Choose your own stop phrase** in Dictation Settings (`windows_dictation_stop_phrase`,
  "stop dictation" by default). It stops dictation only when said on its own,
  forgives a near miss like the wake phrase, needs two words, and returns to
  standby when the wake phrase is on. "Stop dictation" always works as well. The
  commands list names the user's own.

### AI help on your own OpenAI key

- **Use My Own OpenAI Key** (Tools > AI, Alt+F2): a saved OpenAI key lifts every
  limit on AI help -- no allowance, no size ceiling -- and sends the passage
  straight to OpenAI on the user's account, with no QUILL server in between.
  There is no separate switch: the key's presence is the state, and **Remove the
  Saved Key** returns to the free service immediately. The window also has
  **Test the Key** (one tiny request, on a worker thread, result spoken) and a
  model box. Code `QUILL-AI-OWN-KEY-FAILED` when a request fails.
- **The same instructions** as the free service: the gateway's prompt templates
  are sent as the system message, and a test fails if the two drift.
- **One key store with QUILL**: Windows Credential Manager (an encrypted file in
  a portable copy), shared with QUILL's AI Hub.
- **QUILL has the same window on the same key**, in its AI menu, from the same
  shared module (`quill/ui/hosted_ai_own_key.py`).
- **Usage and About change with the key.** Usage opens its own window
  (`OwnKeyUsageFrame`): the model, no allowance, and Open My OpenAI Usage; no
  Sign Out, no support ID, and nothing fetched. About shows the model and the
  OpenAI usage address in place of the free allowance.
- **A model list, not a text box.** Filled from the account's `/v1/models`
  once the key is checked -- Test the Key, or opening the window with a key
  saved, so the model can be changed at any time. Luna 6 (`gpt-6-luna`) first,
  then the other GPT-6 models, then the rest by name; models that cannot answer
  text (speech, transcription, images, embeddings, moderation, `instruct`) are
  left out (`quill/core/ai/own_key_models.py`).
- **Estimated costs** on every row and in a Cost estimate box, labelled as
  estimates everywhere, with OpenAI's real pricing address. Rough tiers from the
  model's name; a typical request is 1,100 tokens in and 300 out.
- **Fixed: GPT-6 refused every request.** OpenAI's newer models answer HTTP 400
  to `max_tokens`; requests to OpenAI now send `max_completion_tokens`, which
  every OpenAI chat model accepts. Shared with QUILL's AI Hub, which had the
  same fault.
- Setting: `ai_own_key_model` (empty means the default model).

## 1.0.1 -- 2026-09-25

A fix for AI help on some Windows 10 computers.

- **Connecting AI help no longer fails with "could not reach the internet" on a
  computer whose internet is fine.** On some Windows 10 machines, Connect stopped
  at the step that gets your code, with error QUILL-AI-GATEWAY-OFFLINE. The
  connection had been made; QUILL Lite could not verify the AI service's security
  certificate, because it trusted only the certificates Windows had already
  downloaded, and Windows fetches most of them only when its own networking first
  needs one. QUILL Lite now also trusts the certificate authorities it ships with,
  so the check succeeds. Nothing about the check is weaker: every certificate is
  still verified.
- **When a connection does fail, it says which way.** A certificate that cannot
  be verified, an address that cannot be looked up, a connection refused, and a
  service that did not answer in time are now four different sentences, each
  naming the service and ending with the reason Windows gave -- where before all
  four were "could not reach the internet". New error codes
  QUILL-AI-GATEWAY-CERTIFICATE and QUILL-AI-GATEWAY-UNREACHABLE name the first
  and the last two.

## 1.0.0 -- 2026-09-25

First release. QUILL with everything removed except the editor: numbered
documents in one window, four kinds of document, and nothing else.

Contributed as [PR #1490](https://github.com/Community-Access/quill/pull/1490)
by Steven Scott (`doubletaponair`) under this repository's MIT licence, and
adopted into the QuillVille family here. Everything below is in 1.0.0,
assembled between 2026-09-08 and 2026-09-25.

Three lists, each grouped by subject: **Added** is what was not there before,
**Changed** is what worked differently, **Fixed** is what was wrong. The two
lists at the end are the QUILL side of the same work, because the rule that
governs this product is that QUILL Lite may never be ahead of QUILL -- so anything
the small editor needed that the big one could not do went into the shared code
in the same release.

### Added

#### Files, encoding and saving

- **Save an HTML page as Markdown.** The Save As box offers **Markdown
  (*.md)** again, and this time it converts: an HTML document saved as `.md`
  has its tags turned into Markdown as it saves -- `#` headings, `**bold**`,
  `-` lists, links that keep their text and address -- and QUILL Lite says
  "Converted HTML to Markdown". The document on screen changes with the file,
  so the window and the file never disagree. Tags Markdown cannot write are
  dropped and their text kept; a page that would convert to nothing is left
  exactly as it was and says so. Plain text and Markdown documents saved as
  `.md` are untouched. Rich text is not offered the row -- flatten to plain
  text first, which the dialog already asks about.

- **Earlier Versions** (**Ctrl+Alt+Shift+E**, File menu). QUILL Lite has written
  a dated copy of every save since backups shipped and gave you no way to read
  one: the files were correct, correctly named, and reachable only by knowing
  where the app keeps them. A safety net nobody can reach is a folder that fills
  up. The list reads "Today at 4:12 PM -- 2,341 words"; **Restore** puts a
  version into the window without saving, so Ctrl+Z takes it back and the file
  on disk is untouched until you decide, and **Open a Copy** puts it in a new
  window and leaves your document alone.

- **Byte-honest files.** Open, change nothing, save, and the bytes are the bytes
  you started with: the encoding is kept including a byte order mark, the line
  endings are kept, and a file that did not end in a newline does not grow one.
  UTF-8 is tried before Windows-1252 precisely because cp1252 cannot fail to
  decode, so trying it first would mean never detecting anything else.

- **Encoding and line endings on purpose** (Ctrl+Alt+E). The round trip is the
  default and this is the deliberate exception, for the person who needs a UTF-8
  copy of an old file or Unix line endings for a build server. It takes effect
  at the next save, which is the moment it means anything.

#### The four kinds of document

- **A plain document now has a language**, and it decides what the keys write.
  **Ctrl+B in a `.md` writes `**bold**`; in a `.html` it writes `<strong>`**,
  where both used to refuse and send you to rich text. Same for italic,
  underline and the six heading levels. `.html`, `.htm` and `.xhtml` are
  recognised; `.md`, `.markdown`, `.mdx` and `.txt` are Markdown; a `.py` or a
  `.conf` is plain and says so.

- **Format > Document Language (Ctrl+Alt+F6)**, and the status bar's Format
  cell, for saying the language is not what the file name implies.

#### Headings and structure

- **The Heading Organizer — Alt+Shift+O.** Every heading in the document
  in one list. Arrow through them, Tab to demote and Shift+Tab to promote, move
  a whole section up or down, rename one, and check the result against the
  accessibility rules for heading order. QUILL Lite could already list headings
  and already move sections; this is both at once, so you can hear the shape of
  the document change as you change it.

- **Folding over Markdown sections.** **Ctrl+Shift+F9** folds the section you
  are in and says how many lines went with it; **Ctrl+Alt+Shift+Down** and
  **Ctrl+Alt+Shift+Up** walk between sections, each one saying its heading,
  whether it is folded, and how long it is; **Ctrl+Shift+F10** opens
  everything again. Nothing is hidden from the cursor and a folded section reads
  exactly as it reads unfolded — this is a way of skimming, not a change to your
  document.

- **Lists announce themselves.** Arrow into a list and QUILL Lite says "Bulleted
  list, 5 items"; a level deeper, "Level 2, 3 items"; on the way out, "Out of
  list". This is the one cue a screen reader gives you everywhere else -- a
  browser hands it a list with a count, and an editor hands it characters.
  Markdown and HTML, over bullets, numbers and definition lists alike, with
  "Term" and "Definition" as you move between the two halves of a `<dl>`.
  Items are counted at your own level inside your own list, never totalled.
  **View > Announce Lists (Ctrl+Alt+F5)** turns it off and on where you stand.

- **Headings announce themselves.** Arrow onto a heading and QUILL Lite says
  "Heading 2". It has to say it, because no Windows edit control exposes a
  paragraph style to a screen reader -- JAWS and NVDA could see the font size
  and the weight and nothing else, so a heading read out exactly like body text.
  The level only, once on arrival, and in both rich text and Markdown.

- **Heading navigation works in plain text.** Next Heading, Previous Heading and
  the headings list refused outright in a plain document -- "Headings are only
  available in rich text" -- in documents whose Markdown headings Alt+Shift+Right
  would happily re-level. They now walk the hashes, and a `#` inside a fenced
  code block is correctly not a heading. The status bar's **Heading** cell read
  "Not in rich text" in those same documents -- wrong twice over, since pressing
  Enter on it has always opened a working list of them -- and now reads the
  level.

- **View > Announce Headings (Ctrl+Alt+F3)** turns the cue off and back on where
  you stand, saying which way it went rather than "on" and "off". Reading a
  document as text is a different job from writing one.

- **A `#` is only a heading where `#` means heading.** A `.md`, a `.txt` or an
  untitled buffer has Markdown headings; a `.py`, `.sh`, `.ini`, `.yml` or
  `.conf` does not, because there a leading `#` is a comment -- and QUILL Lite is
  the editor people open build scripts in.

- **Format ▸ Headings**, with **Heading 1 to 6** on Ctrl+Alt+1 to Ctrl+Alt+6 and
  Body Text on Ctrl+Alt+0. Line spacing moved into **Format ▸ Line Spacing** in
  the same tidy-up.

- **Format ▸ Structure**: **Promote Heading** and **Demote Heading**
  (**Alt+Shift+Left** / **Right**), **Move Section Up** and **Down**
  (**Alt+Shift+Up** / **Down**). QUILL Lite could make headings and walk between
  them but never move them, which left cut-and-paste as the only way to
  reorganise -- the operation it is worst at, since moving a section by hand
  means selecting to a boundary you cannot see and usually costs you your place.
  QUILL's own four keys. Section moves work in plain text, where headings are
  Markdown; promoting and demoting work in both modes.

#### Selection and marks

- **Extend Selection Mode — Alt+Shift+F9.** A Shift that stays down: press
  it, move by any means you like, and the selection follows without you holding
  a modifier — and without your screen reader saying "selected" on every single
  arrow press, which is what makes Shift+Down unusable for taking four
  paragraphs. QUILL Lite tried this once before and it did not work; this is
  QUILL's version, which does. **Ctrl+Alt+F8** is now the F8 *marker* toggle,
  which is a different thing and used to share the key.

- **Review Buffer (Alt+Shift+U)** opens a copy of what you have selected, in a
  window of its own, that cannot be edited. The point is what you cannot do in
  it: reading a long selection back means arrowing through it, and arrowing
  through your own document with a selection live means the next character you
  type replaces all of it. QUILL has had this and no key for it; it has one now
  too, the same one.

- **Structural selection.** Select the word, the line or the paragraph, or press
  Ctrl+Shift+X to expand outwards -- word, line, sentence, paragraph, block,
  document -- with the scope announced each time. Shift+arrow selects by
  character, which is the right tool for two letters and the wrong one for a
  paragraph.

- **A Selection submenu under Edit**, and it is three features rather than one. *Mark and
  extend* (F8 anchors, any navigation key extends, Shift+F8 completes,
  Ctrl+Shift+F8 reselects, Alt+Shift+F8 goes to the start) is the only way to
  take an arbitrary run without holding a modifier down the whole way.
  *Structural* selection takes the word, line, paragraph, sentence or block in one
  keystroke, and Expand/Shrink walk the ladder in both directions. *Marks* are
  throwaway positions -- deliberately not bookmarks, which are the ones you mean
  to keep -- with set, pop, list and exchange-with-cursor.

  Every one of them announces **how much** it took. A selection that says
  nothing is one the user has to test by pressing something destructive, and
  the count is the whole difference between "I have it" and "I think I have it".

  Select All keeps its place in the Edit menu on Ctrl+A, so switching this whole
  area off never removes it.

#### Navigating, bookmarks and going back

- **A temporary bookmark** -- **Ctrl+Alt+J** drops a pin where the cursor is and
  **Ctrl+Shift+J** goes back to it. Use it when you are about to go and look
  something up and want to come straight back. It has no number, no label and no
  row in the bookmark list, setting it again simply moves it, and it is gone when
  the document closes. QUILL has had these two keys for years; they now mean the
  same thing here.

- **Ctrl+G is Go To, not just Go to Line.** One window with a target kind --
  Line, Bookmark or Heading -- the way Word has always done it. A number field
  for a line, a list of places for the other two, and arrow keys move between
  the kinds. Alt+Shift+G and Ctrl+Alt+L still go straight to the bookmark and
  heading lists, which is faster when you already know which you want; this is
  the key to press when you do not. Bookmark rows are led by their digit and
  heading rows by their level, so you can pick one out by its first word.

- **Bookmarks and your place in the file survive closing the document.** The
  reason to have numbered bookmarks at all is that there is no scrollbar thumb
  to glance at in a long file -- and that does not stop being true when the
  window closes. Marking nine places and losing them on the way out is the same
  loss, deferred. Reopen a file and the bookmarks and the cursor are where you
  left them; a document you have never saved is not remembered, because there is
  nothing stable to key it by, and nothing is ever written next to your own
  files. Switching bookmarks off in Customize Features stops it being written at
  all.

- **Go Back and Go Forward** -- **Alt+Left** and **Alt+Right**, in the Edit
  menu. The undo for moving about. Every jump is remembered: going to a line,
  following a heading, picking from the heading or bookmark list, landing on a
  search hit. Without it, pressing F3 to check a word elsewhere is a one-way
  trip, and finding your way back means knowing a line number you were never
  told.

- **Nine numbered bookmarks** that move with the text as you edit around them --
  a bookmark that is wrong is worse than one that does not exist, because it is
  trusted. Ctrl+Shift+B drops one, Ctrl+Shift+1 to 9 set a numbered one, F2 and
  Shift+F2 walk them, Alt+Shift+G lists them.

#### Spelling

- **List Misspellings (Alt+Shift+L)** shows every one at once with the line it
  is on, and Enter goes there. Ctrl+F7 answers "where is the next one"; this
  answers "how many are there, and which do I want". Words you have ignored are
  left out.

- **A spelling context menu.** With the caret in a misspelled word, the
  Applications key opens with the corrections at the top -- then Ignore Once,
  Ignore in This Document, Add to My Dictionary, Add to This Document Only, and
  the way on to More Suggestions, Check Document and Next/Previous Misspelling
  with their keys. Every row names the word. A correctly spelled word gets the
  ordinary edit menu, and that menu keeps everything Windows put in it.

- **Tools ▸ Spelling ▸ Announcements (Ctrl+Alt+Shift+F7)**: twelve settings for
  how a misspelling is said. Whether the sound plays, whether the word is spoken
  too, how long before the same word is reported again, whether words are
  spelled out and after how long, and whether the letters come plainly, in the
  phonetic alphabet, or both. An example box says what your choices sound like.

- **Ctrl+F7 now spells the misspelling it lands on**, after a pause. "receive"
  and "recieve" are the same sound, so hearing the word tells you nothing; the
  letters are the answer. Press the next key and the spelling is cancelled
  unheard.

- **Spell check**, which neither Notepad nor WordPad had when this editor's
  keyboard was designed -- WordPad never gained one at all, and Notepad only in
  2024. QUILL's dictionary, QUILL's suggestions and QUILL's guided review: F7
  reviews the document, Shift+F7 suggests for the word at the cursor, Ctrl+F7
  and Ctrl+Shift+F7 move between misspellings and *select* them so the word is
  what the reader reads on arrival, and Alt+F7 teaches it.

  The load-bearing part is where it does **not** speak. Spell check while typing
  is off by extension in source and configuration files
  (`quill.core.spellcheck_filetypes`), because every identifier in one is a word
  no dictionary has and each false alert costs a status line to read past --
  the cost a sighted user pays for a red underline and a screen-reader user pays
  in full. Markdown is prose and is checked; its fenced blocks and code spans
  are suppressed by region instead. The state is per document, so a letter and
  a config file open together can honestly disagree, and Ctrl+Alt+F7 changes
  only the one you are in. Opening a skipped file says so once: a checker that
  is silently off is indistinguishable from one that is broken.

  Taught words live in QUILL Lite's own folder unless Preferences says to share
  QUILL's, for the same reason the abbreviation switch exists and defaults the
  same way. A document may also carry its own `.quill-dict.json` sidecar.

#### The clipboard, the tray and the collector

- **Copy All (Ctrl+F8)** puts the whole document on the clipboard without
  selecting it. Select All then Copy is two keys and leaves everything selected
  afterwards, so the next character typed replaces the document.

- **Copy to Tray Slot... (Alt+Shift+Y)** lets you choose which of the twelve
  slots to copy into, with each row saying what is in that slot now. Ctrl+Alt+Y
  still takes the next free one.

- **The clip library can fill itself.** Preferences has a new switch, **Keep
  everything I copy in the clip library**, and with it on every copy and every
  cut made inside a QUILL Lite document is remembered, up to the last two
  hundred. It is off until you ask for it: a history of everything you copy is a
  file on your disk holding whatever you last took out of a document. The help
  text in Preferences says so. Until now the app promised this history in three
  places and never kept any of it -- only Keep Clip ever put anything in the
  library.

- **Three answers to a clipboard that holds one thing.** A twelve-slot copy tray
  that survives a restart; a collector that gathers several copies into one
  buffer; and a rolling clip library that remembers what was copied whether or
  not you decided at the time that it mattered. Plus Ctrl+Shift+V, which pastes
  text with none of its formatting.

#### Lines and text tools

- **Quote Lines (Ctrl+Shift+Q)** and **Remove Quote Marks (Alt+Shift+.)**,
  for replying to email and quoting a log excerpt. (Remove Quote Marks was
  on Ctrl+Alt+Shift+Q until 2.0.0.)

- **Hard Wrap Lines (Alt+Shift+W)** asks for a width and re-flows to it, keeping
  paragraphs apart and never breaking a word. This changes the document, unlike
  View, Word Wrap.

- **Delete Lines Containing (Alt+Shift+X)** removes every line with what you
  typed in it -- taken literally, not as a pattern -- and says how many went.
  One Ctrl+Z takes them all back.

- **Convert to Spaces (Alt+F11)** and **Convert to Tabs (Alt+F12)** in Tools,
  Indenting: the single most common change anybody makes to somebody else's
  file.

- **Line Statistics (Ctrl+Alt+W)** says the longest line, which line it is, and
  the average, which is what you want when formatting for a braille display or
  a narrow window. Document Statistics answers how big; this answers how wide.

- **Numbered lists, at last.** **Ctrl+Shift+L** rings rather than toggles:
  bulleted list, numbered list, no list, round again, which is what WordPad's
  own button on that key does. It works in rich text -- where the control draws
  the markers and renumbers them as you add items -- and in Markdown, where it
  writes `- ` and `1. ` on the lines you selected and nowhere else.

- **Toggle Line Comment (Ctrl+/).** QUILL Lite is where people edit a `.py`, a
  `.conf` or a bit of JSON -- it already keeps the spell checker quiet in them --
  and commenting a few lines out is the other half of that. The prefix follows
  the file name: `# `, `-- `, `<!-- -->` or `// `, the same rule QUILL uses.

- **Describe Indent Depth** (**Ctrl+Alt+Shift+V**, Tools ▸ Indenting). How far
  the current line is indented: "4 spaces", "1 tab", "1 tab, 3 spaces". A screen
  reader reads a line's words and not the whitespace in front of them, so in a
  YAML or Python file the structure of the document is not there when you listen
  to it -- and it also tells you the thing nothing else will, that this line is
  indented with a tab while its neighbours use spaces. Added to QUILL first, on
  the same key, because QUILL Lite may never be ahead of the editor.

- **Tools.** Sort lines, remove blank lines, remove duplicates, trim trailing
  spaces, and UPPERCASE / lowercase / Title Case -- each on the selection if
  there is one and the document if not, and each a single undo step, so Ctrl+Z
  takes back the whole sort rather than forty separate line moves.

#### The Insert menu

- **An Insert menu**, before Format, holding what used to be Edit > Insert plus
  three new rows. Every existing key is unchanged.

- **Insert > Emoji (Alt+.)** -- QUILL's picker, key for key: search by name,
  keyword, description or a typed smiley, browse by category, and read a
  written description of every glyph. In every document, rich text included.

- **Insert > Markdown Tag (Ctrl+Alt+I)** and **Insert > HTML Tag
  (Ctrl+Alt+O)**. Exactly one is ever live -- whichever the document is -- and
  the other is dimmed rather than hidden, so a reader is told it is unavailable
  rather than left hunting for it. The HTML picker searches by what a tag
  *does*: "dropdown" finds `select`, "checkbox" finds `input`.

- **Whole form fields in the HTML picker** -- twenty of them, each arriving
  labelled and wired: a `for` that matches the field's `id`, a `name` that
  submits, options inside a select, a legend inside a fieldset, one shared
  `name` across a radio group, and `aria-describedby` joining a field to its
  hint and its error. The `id` is checked against your document first, so a
  second email field is `email-2` rather than a silent duplicate. Select a word
  and it becomes the label, with the `id` derived from it so the two agree.

- **The HTML picker now offers 111 tags**, up from 46. The forty-six left out
  `<dl>`, `<dt>` and `<dd>` -- which this editor *announces* as you arrow
  through them -- along with `<figure>`, `<figcaption>`, `<caption>`, `<thead>`,
  `<tbody>`, `<abbr>`, and `<br>` and `<hr>`, which were handled as void
  elements and simply could not be chosen. A searchable list should be
  complete: searching 111 is no harder than searching 46, and a missing tag is a
  dead end.

- **The Markdown picker gained Underline, Horizontal Rule, Strikethrough and
  Definition List.** The first two had builders and no menu row for months.

- **Insert Link (Ctrl+K).** Word's key, and everybody's. Select the words, press
  it, type the address: `[text](address)` in a Markdown document,
  `<a href="address">text</a>` in an HTML one. QUILL Lite had both kinds, a tag
  picker for each, and no way at all to make the one tag everybody inserts.

- **Insert > Line Break (Shift+Enter).** Ends the line without starting
  a new paragraph -- the distinction a blank line cannot make, and the chord
  Word uses for the same thing. QUILL Lite says which spelling it wrote, because
  the older one (two trailing spaces) is invisible on screen and silent to a
  screen reader. **Markdown line break style** in Settings chooses; the default
  is a backslash.

- **Insert > Special Character... (Ctrl+Shift+F2).** A searchable picker
  for the 357 characters a keyboard has no key for. Type part of a name
  (`dash`, `euro`, `acute`, `arrow`) or a word Unicode does not use but people
  do (`gbp`, `copyright`, `eszett`), or clear the box and browse one of fifteen
  groups: whitespace, dashes and hyphens, quotes, invisible and control,
  typography, legal and reference marks, currency, maths and units, fractions,
  superscripts and ordinals, arrows, accented letters small and capital, Greek
  letters, and punctuation from other languages. Each row shows the character,
  its name and its code point, with a description pane that updates as you
  arrow. Enter inserts, and QUILL Lite reads back what it put in -- "Inserted --
  U+2014 Em dash" -- because most of the list is invisible on the page and the
  reader says nothing when an app writes text on its own behalf. The search box
  is also a code-point box: `2014`, `U+2014` and `d8212` all find the em dash,
  and a code point in no group still resolves, so the picker reaches every
  character Unicode has. QUILL has the same picker on the same key,
  **Ctrl+Shift+F2**.

  **Insert Date and Time moved with it**, from Edit to **Insert > Date and
  Time**. Its key is still **F5**.

#### Typing, characters and the control's own keys

- **Overwrite mode**, with a **Typing Mode** cell in the status bar
  (**Ctrl+Alt+Shift+W**). A mode you cannot ask about is one you discover by
  typing over your own work. The **Insert** key still works, because the editing
  control answers it whether QUILL Lite asks or not -- QUILL Lite watches for it
  rather than claiming it, since Insert is NVDA's and JAWS's own modifier, so
  the cell stays right either way.

- **Tab Key Inserts a Tab Character** (**Ctrl+Alt+Shift+I**), with a **Tab
  Mode** status cell. QUILL Lite starts where Notepad does -- Tab types a tab --
  and clearing the check mark makes Tab indent the line instead, announcing the new
  depth. **Shift+Tab** outdents in either mode, so a tab typed by accident is
  always one keystroke away from being undone.

- **Describe Character** (Ctrl+Shift+C). Exactly which character the cursor is
  on: its name, its code point, and the plain-language note for the invisibles
  that bite writers. A screen reader says "space" for four different characters,
  and this is the only way to tell which one broke the search.

#### Abbreviations and snippets

- **Snippets — Ctrl+Alt+Shift+Home.** (It was Alt+Shift+I until 2.0.) A list
  of every abbreviation, most used first, with a preview of what each one writes. Abbreviations expand when you
  type the trigger, which is perfect for the six you use daily and no help at
  all for the fortieth one, whose trigger you cannot remember.

- **Tools ▸ Expand Abbreviations (Alt+Shift+A)** turns expansion off and on
  from the keyboard, with a check mark showing which way it is set. Expansion is the
  one feature that acts *while you type*, so the moment you want it off is
  usually the moment it has just expanded something you meant to keep -- and a
  dialog three keystrokes away is three too many. It is the same switch as the
  Abbreviations box in Customize Features.

- **Abbreviations.** QUILL's own engine and manager dialog, over QUILL Lite's own
  library. A switch in Preferences -- off by default -- points it at the library
  QUILL and Quill Inkwell share instead. Off by default because a machine that
  has never had QUILL installed must not grow a Quill data folder because
  somebody opened a text file.

#### The status bar

- **A List cell on the status bar**, which says which item you are on as well
  as which list you are in -- the one thing the speech deliberately does not.

- **View ▸ Status Bar (Alt+Shift+B)** hides and shows the status bar, the way
  Notepad's has since Windows 95. Nothing is lost while it is away: Ctrl+Alt+W
  speaks the counts and Ctrl+G asks for a line. Pressing **F6** with the bar
  hidden says so rather than doing nothing -- and F6 itself is now listed in
  **Navigate ▸ Status Bar**, because going there is a move, not a setting.

- **A status bar that can be read.** Ten focusable cells on QUILL's own model:
  F6 lands in it, the arrow keys and Home/End move between them, Enter acts on
  the cell, and Escape returns to the document. The last message, the position,
  words, characters, the selection, the mode, the heading you are in, the
  encoding, the line endings, and whether anything is unsaved.

  Two of those are facts no editor most people have used shows at all --
  encoding and line endings -- and they are exactly what decides whether a file
  survives a round trip. Refreshes are coalesced through a 90 ms timer (QUILL's
  own window), because counting words is O(document) and doing it per keystroke
  is felt while typing.

#### Speech, sounds, and how much it says

- **A pause between spoken messages.** Preferences has **Shortest gap between
  spoken messages**, in milliseconds, and setting it stops QUILL Lite saying
  things faster than you can hear them -- which is what a held-down key used to
  do. Zero, the default, is what it has always done. Nothing is lost by turning
  it up: the status bar is written either way, and F6 reads it back.

- **Sound works at all.** Two bugs meant no earcon in either editor had ever
  played: the sound pack was never loaded (the manager reloads only when the
  pack path *changes*, and the default path equals its own initial value), and
  the audio backend freed each sound before it could be heard. Both fixed.

- **Earcons for the ordinary moments**: app start and exit, document new, open,
  save and close, printing, cut, copy, paste, delete, undo, redo, nothing left
  to undo, abbreviation expanded, autocorrect, search found, not found and
  wrapped, and errors. These are the moments a screen reader says nothing about,
  which is what makes a sound the only feedback they can have.

- **The Sound Scheme window lists twenty-two events, not a hundred and forty-one
  -- and every one of them fires.** It used to list the whole catalogue, most of
  which QUILL Lite never posts.

- **Tools ▸ Sound Scheme (Ctrl+Alt+Shift+O)**: every sound QUILL Lite can make,
  in a list that plays each one as you arrow onto it. Per event: Play, switch it
  off, Browse for a WAV of your own, No Sound, or Use Default. Save the set as a
  scheme of your own -- an ordinary folder you can copy or send -- and Restore
  All Defaults always works, because the shipped sounds are never overwritten.
  The same window QUILL opens, over the same schemes.

- **A sound when you type a misspelling.** QUILL Lite had none at all: the alert
  was a line in the status bar, which on a bar nobody is watching is not an
  alert.

- **Speech to NVDA and JAWS only.** No self-voicing fallback: a second voice
  talking over a screen reader is worse than silence. Only outcomes are
  announced -- a save, a wrapped search, a formatting change -- because titles,
  focus moves, control names and selections are the reader's to say. Everything
  spoken also lands in the status bar, so a missed message can be read again.

#### Printing

- **Print Preview — Ctrl+Alt+Shift+P.** Not a picture of a page. How many pages,
  on what paper, with what margins, and what is at the top of each one — the
  questions a picture of a page was never going to answer for you.

- **Rich text prints as rich text.** A rich document is now printed by the text
  control itself, so headings are headings and bold is bold on paper. It used to
  print as flat text.

- **Printing** (Ctrl+P) and Page Setup. Long lines wrap to the page whatever the
  Word Wrap setting says, because a printed line that runs off the paper is gone
  rather than scrolled to.

#### Windows, sessions and recovering unsaved work

- **A say in what reopens — File ▸ Reopen Last Session... (Alt+Shift+F12).**
  QUILL Lite reopened last session's documents without asking and skipped one whose
  file had gone without saying so. Right for one document, wrong for four: four
  windows appearing unbidden is four things to identify before you can start, and
  a file that has *moved* is the case where silence is worst — nothing opened,
  nothing said, and no way to tell that from "it opened and I have not found it".

  It asks **when it matters** now: one or two documents that are all still there
  open as before; three or more, or anything missing, gets a window listing what
  was open with a checkbox on each row. **Open Checked**, **Open All**, **Not
  Now** (Escape, and it changes nothing), **Forget Checked**, **Clear the List**,
  **Never Ask Again**. Forgetting only removes a row from the list — no file is
  ever touched, and the window says so under the buttons rather than in a warning,
  because a warning on a harmless action teaches people to click through the ones
  that matter. Afterwards you hear the count: "Reopened all 3 documents",
  "Reopened 1 of 2", "Forgot 2 documents. 1 still remembered."

  The same window, the same key and the same setting in QUILL, from one shared
  core (`quill/core/session_restore.py`). Three answers live in preferences:
  always ask, ask when it matters, or never ask.

- **Ctrl+F4 closes the document**, the key Windows has used for a window inside
  a window since 3.1. Ctrl+W always did; Ctrl+F4 did nothing.

- **Numbered documents in one window.** Documents open as numbered children of
  one QUILL Lite window, and a number never changes while that document is open
  -- so "document 3" stays a name a person can hold rather than "the other
  Untitled". Alt+1 to Alt+9 jump straight to one, Ctrl+Tab and Ctrl+F6 walk
  them, and the Window menu lists them all with a mark on the one you are in.
  The title carries the number, because that is the one string a screen reader
  reads on arrival.

  The cost is recorded rather than hidden: documents inside one window do not
  appear in Alt+Tab, so those four routes carry the whole job of moving between
  them, and all four are bound rather than one.

- **Unsaved-work recovery.** A copy of every modified document written aside on
  a timer, beside your file and never over it, offered back on the next launch
  and deleted the moment you save or close cleanly.

- **Session restore.** Reopen the documents that were open last time, in the same
  numbered order. Distinct from recovery, which is only ever about work that was
  never saved.

#### Menus, keys and the palette

- **Notepad's and WordPad's keys, unchanged.** Ctrl+N, Ctrl+O, Ctrl+S,
  Ctrl+Shift+S and Ctrl+P; Ctrl+F, F3, Shift+F3, Ctrl+H and Ctrl+G; F5 for the
  date and time; Ctrl+B, Ctrl+I and Ctrl+U; Ctrl+L, Ctrl+E, Ctrl+R and Ctrl+J
  for the four alignments; Ctrl+1, Ctrl+5 and Ctrl+2 for single, one-and-a-half
  and double spacing; Ctrl+Shift+L for bullets; Ctrl+Shift+> and Ctrl+Shift+< to
  grow and shrink; Ctrl+=, Ctrl+- and Ctrl+0 for zoom. Somebody moving from
  either should not have to learn anything.

- **The Command Palette** (Ctrl+Shift+P), which answers "how do I sort lines?"
  rather than "what is under Format?", and shows each command's key beside its
  name -- which is how a key gets learned.

#### Features, profiles and preferences

- **Customize Features gained a Markdown and HTML area** (18, not 17).

- **The feature profile is in Preferences too**, at the top: the same four whole
  answers (Recommended, Everything, WordPad, Notepad) with a read-only box that
  says exactly what each would change. Customize Features is named after a
  mechanism; "make this Notepad" is a preference.

- **Customize Features** (View menu). Whole areas can be switched off -- rich
  text and the Format menu, headings, bookmarks, the Tools menu, the clipboard,
  printing, abbreviations, spell check, the Selection submenu -- and switching
  one off removes its menu *and* its
  keys, because a key that still fires for a feature you turned off is the
  feature not being off. This is how QUILL Lite stays a small editor without
  being a poor one.

  Four areas ship switched off and are found in the same list rather than
  hidden: autocorrect (welcome in prose, actively wrong in a config file),
  timestamped backups (reassuring, and they fill a folder), Go To Anything, and
  AI help, which is off because it sends what you ask about over the internet.

- **The theme follows Windows,** view-only and stripped back to automatic colour
  before every save, so a theme can never land in a document you send somebody.
  QUILL Lite shipped defaulting to dark on the grounds that its users are
  disproportionately light-sensitive. True, and it does not follow that they
  want *dark*: high-contrast black on white is a real requirement that a dark
  default breaks in exactly the same way. `system` does not guess, and it also
  settles the original complaint, which was never about which colour but about
  QUILL and QUILL Lite looking like two different editors on day one. Anybody
  who actually chose dark keeps it -- the settings file stores only what you
  changed, so a changed default reaches the people who never chose and nobody
  else.

#### Help, F1 and tutorials

- **Tutorials — Ctrl+Alt+F1.** Nine guided lessons in two tracks: opening a
  file and getting it back unchanged, the four kinds of document, numbered
  documents, what to press when you are lost — then selecting more than a few
  words, finding your way back, skimming something long, spelling without a red
  squiggle, and asking a question about the document in front of you. About
  forty-two minutes in all.

  Each lesson is a list of steps, and each step says what to press, **why**, and
  what you should hear when it worked. A step shows *your* key rather than the
  one QUILL Lite ships with, can run itself for you, and the window remembers
  where you stopped.

  Eight, and not more. QUILL has twenty-one in six tracks because QUILL is an
  environment you move into; a Notepad replacement with a twenty-one-lesson
  course attached is advertising that it is not one.

  The same lessons are also a document, beside the user guide, generated from
  the same source — so the book and the window cannot disagree.

- **Get Help from Support (Ctrl+Alt+F2).** QUILL Lite shipped with no way to
  report anything: only an address printed in the About box to copy out by
  hand. Help > Get Help from Support... now opens a short form -- what kind of
  message this is, a subject, what happened, and optionally what you expected
  and how to reproduce it -- and hands the finished message to **your own mail
  program**, addressed to support@community-access.org, with QUILL Lite's
  version, your Windows version and your screen reader already filled in.

  Your email address is optional: you can report a problem without giving one,
  you simply cannot be replied to. Nothing leaves the machine until you send it
  yourself, and QUILL Lite says so out loud rather than claiming to have sent
  something it has not. On a machine with no mail program set up -- webmail
  only -- the whole message and the address go to the clipboard instead, so
  nothing typed is lost. Writing to support@community-access.org directly works
  exactly as well; there is no form anybody has to use.

  The family's old reporting item filed a **public GitHub issue** through a
  token baked into every installer, which published whatever the reporter
  mentioned -- their configuration, their employer, the document they were
  working on -- permanently and searchably, and left them no way to be answered
  without a GitHub account. That transport is gone everywhere, not just here.

- **F1 everywhere.** What this window is for, then what the control you are on
  does, through the family's shared engine. Gated by GATE-LITE-HELP, plus a
  stricter QuillLite-only check that covers the two things the shared scanner
  cannot see: checkboxes, and the document control itself.

#### Settings, data and where it lives

- **Tools > Back Up Settings... (Ctrl+Alt+F11)** and **Tools > Restore
  Settings... (Ctrl+Alt+F12).** Write your configuration to a `.qsf` file
  and put it back on another machine. What describes *this* computer -- the
  recent-files list, the restored session, the window size, the update
  timestamp -- is deliberately left out, so a restore cannot point QUILL Lite at
  files that are not there. Restoring says what came across, what has been added
  since the file was written, and what was left alone.

- **Its own data folder** (`%LOCALAPPDATA%\QuillLite`), deliberately not
  `%APPDATA%\Quill`. Uninstalling does not remove it: recovered work is the one
  thing somebody may not have finished with, and an uninstaller is the worst
  moment to discover that.

- **A settings file that only records what you changed.** A fresh profile's
  `settings.json` is `{"schema": 1}` and nothing else. That is not tidiness: a
  file that spells out every field freezes today's defaults into every user's
  profile forever, so a later version that changes the default theme would leave
  behind exactly the people who never expressed a preference. Writing deltas is
  what QUILL's versioned-store contract buys, taken directly.

#### Downloads, updates and packaging

- **Check for Updates (Ctrl+Alt+U).** QUILL Lite shipped with no way at all to
  learn that a newer version existed -- the app most likely to be somebody's
  only Quill product, and the one whose users are least likely to go looking on
  GitHub. Help ▸ Check for Updates... now opens on **what changed** in the newer
  version, with **Update** and **Close** beside it, and offers to install and
  restart for you when the download finishes. Nothing downloads until you press
  Update. It is the same key and the same window every other app in the family
  uses.

- **A quiet daily look, off by one check box.** QUILL Lite also checks once a day when
  it starts and says nothing unless there is something -- not while it checks,
  not when there is nothing, and not when the network is down. Settings ▸ "Look
  for updates when QUILL Lite starts" turns it off; Ctrl+Alt+U still works.

- **An application icon of its own.** A white page with a folded corner and two
  amber lines of writing, on a forest-green tile. Every other glyph in the
  family is round, pointed, or built from bars, so this is the only one that
  blurs to a rectangle with a bite out of it -- which is the test that matters,
  because the other one is 16x16 in a taskbar. Generated by
  `scripts/build_app_icons.py` like every sibling, and gated so it cannot
  silently become a copy of another app's face.

- **Four release artifacts** on the family contract -- full installer, thin
  installer, portable zip and companion zip -- sharing the QuillVille Runtime,
  with neither ffmpeg nor libmpv staged because QUILL Lite has no media pipeline.

- **An optional file association.** The full installer offers *Open with
  QUILL Lite* for `.txt` and `.rtf` as a component, never as the default handler.
  An editor that quietly takes over every `.txt` on a machine is an editor
  people uninstall.

#### Documentation and QA

- **A sign-off checklist** ([`docs/qa/quilllite-signoff.md`](https://github.com/Community-Access/quill/blob/main/docs/qa/quilllite-signoff.md)):
  89 numbered steps for a person at a keyboard with a screen reader, each saying
  what to press and what decides pass or fail, with a fifteen-minute subset named
  at the top. It exists because everything a machine can check here is already
  checked -- and what somebody actually *hears* is not one of those things.

#### AI help (2026-09-23)

QUILL Lite gained five AI commands -- **summarize**, **rewrite**, **proofread**,
**explain**, and **ask a question about the document in front of you** -- running
on QUILL's own free service. They are in **Tools > AI**, behind **Ctrl+Alt+G**
(the assistant pad) and **Ctrl+Alt+Z** (the question box), with **Usage**,
**Connect or Sign Out** and **Privacy Agreement** beside them.

**Neither the feature switch nor the sign-in is enough to send anything.** Both
the area and the agreement have to be true. They are deliberately separate
questions: the area answers "does this feature exist in my copy", and the
agreement answers "have I agreed to what it does". Conflating them gets one of
them wrong -- an area switched on by a profile, by a settings import, or by
somebody else using the machine is not consent.

So the agreement is asked for on its own, stored as a **version** rather than a
yes, so that a material change to what is sent or kept can ask again instead of
the old answer being taken to cover the new thing. It is reachable by three
doors -- **Tools > AI > Accounts and Usage > Privacy Agreement**, a check box in **Preferences**, and
switching the area on in **Customize Features** -- because the place somebody
looks depends on which part of the app they already know. All three read and
write the same answer, so none of them can disagree with the others.

**How much you can ask about doubled.** The input ceiling went from about
1,125 words to about **2,250** (1,500 tokens to 3,000). Input is the cheap half
of a request -- the answer costs more to generate than the question costs to
send -- so the wider ceiling makes most short documents fit whole for a modest
increase per request. The service's own headroom was raised to match, because
running out of it turns hosted AI off for everyone rather than merely slowing it
down.

**Privacy Agreement is never dimmed**, whether or not the area is on and whether
or not you have accepted. A door you can only reach by first agreeing to
something is not a door.

**One pad behind one key, not five commands.** The chords free in *both* editors
are few, and family rule 2 says a command both products have keeps its chord --
so five separate keyed commands were never on offer. One pad is the better shape
anyway: one place showing what will be sent, one showing what is left, and one
consent surface rather than five.

**QUILL's existing AI is untouched.** No provider list changed, no default
cascade changed, and no bring-your-own-key, agent or local-model path changed.
The capability is shared, so the two editors run the same five commands on the
same five chords from the same module -- QUILL Lite is not ahead of QUILL here,
and QUILL has more AI than QUILL Lite rather than less.

#### Release day (2026-09-25)

- **The name is QUILL Lite**, everywhere you see or hear it: window titles,
  dialogs, About, help, the installer and its shortcuts. The program file, the
  settings folder and the downloads keep their old names, so an upgrade keeps
  everything you have set, and the installer removes the old shortcuts.
- **Connecting takes one keystroke.** The Connect window opens on your code,
  with **Open the Connect Page** filling it in for you in the browser; accepting
  the agreement goes straight there. Connecting no longer fails at once with
  "server_error", and Connect or Sign Out and Usage no longer fail to open.
- **Every AI window closes with Escape**, every sentence in them is reachable
  with Tab, and an error takes focus so it can be read again. Usage opens on
  your allowance.
- **Your allowance explains itself.** A new connection's smaller allowance for
  its first 48 hours says what it is and when it ends, today's number never
  reads higher than the month's, and Help > About shows your usage and support
  ID. Get Help from Support includes the support ID automatically.
- **Reading the agreement again is safe.** Privacy Agreement, once you have
  agreed, opens with **Keep Using AI** as the default; withdrawing is its own
  button. It used to withdraw the moment you pressed the key.
- **An untouched document closes without asking to save.** Rich Edit reports a
  change for things that change nothing, such as Ctrl+Z with nothing to undo.
- **A new AI guide** explains every command, exactly what is sent, and how the
  allowance works.

#### The last pass before 1.0 (2026-09-24)

- **Ask Me Next Time**, beside Never Ask Again in the Reopen Last Session
  window. Never Ask Again was the one answer in that window that could not be
  taken back: it set the preference to *never*, nothing else in either editor
  wrote that preference back, and the button's own help text sent you looking
  for a setting called "Reopen last session", which is a different setting doing
  a different job. So the window stopped appearing and there was no supported
  way to bring it back -- from a button people press in a hurry, which is
  exactly the population that then wants it back. Exactly one of the pair is
  enabled at a time and the other is greyed rather than hidden, so arriving on
  it tells you which way the setting is. Shared, so QUILL gained it in the same
  change.

- **Follow me is greyed in QUILL Lite**, rather than sitting there doing nothing.
  The tutorial window's Follow me watches the app's live state and moves you on
  when it can see you did the step; none of QUILL Lite's nine lessons carries a
  check, because every step here ends in a sentence the editor already says out
  loud. A check box that can never do anything is one somebody checks, waits on,
  and concludes is broken. Disabled rather than removed, so somebody who used it
  in Quill Radio is told it is unavailable instead of hunting for it.

#### Normal Text (2026-09-22)

- **Normal Text** (`Ctrl+Shift+N`), Word's command for taking formatting back
  off -- the only thing in the Format menu with no way to reach it.

### Changed

#### Files, encoding and saving

- **A UTF-16 big-endian file stays big-endian.** Both byte orders decoded to the
  one `utf-16` codec, and that codec always writes little-endian, so a
  big-endian file was quietly rewritten on a save that changed nothing else. The
  File Format window also shows the format a file actually has: a classic-Mac CR
  file used to open it reading "CRLF", so OK converted the document.

#### The four kinds of document

- **Alt+Shift+F rings through all four kinds of document** -- plain text,
  Markdown, HTML, rich text, and round again -- where it used to toggle between
  two of them. Each stop says its own name. Enter on the Format cell does the
  same. The ring was on Ctrl+Shift+M until the family keymap pass gave that
  chord to **Set Mark**, which is pressed mid-sentence and had been sitting on
  Ctrl+Alt+Shift+K; Switch Document Mode is pressed once per document and could
  afford the longer reach.

#### Headings and structure

- **A heading now says its level first**: "Heading 2, Installing" rather than
  the line followed by "Heading 2". Not a matter of taste -- a cue queued behind
  the reader is cancelled outright on a big caret jump, which is why Ctrl+Home
  onto a heading announced nothing while arrowing onto it announced it.
  **Preferences > "Say a heading's level" > After the text** restores the old
  order for anyone who prefers it.

- **Applying a heading rewrites the line** instead of stacking on it:
  Ctrl+Alt+2 on `### Notes` gives `## Notes`, never `## ### Notes`.

- **Alt+Shift+Left and Right walk HTML headings** in an HTML document, instead
  of looking for hashes it will never contain.

#### Selection and marks

- **Selections are announced the same way in QUILL Lite and QUILL.** Both now
  say the scope and the number of words --- "Selected paragraph, 41 words".
  QUILL Lite used to add a character count in front of the words and QUILL did
  not, so the same key reported the same thing two ways depending on which
  editor you were in. Words rather than characters because a word count is a
  size you can picture, where 412 characters is a number you then have to
  divide. The one selection that still says more is the **F8** span, which adds
  the lines it reached --- it is the only selection whose reach you cannot work
  out from its name.

#### Spelling

- **Suggestions spell themselves as you arrow**, and the keys that could differ
  from QUILL's no longer do. Choosing between "receive" and "recieve" by ear is
  as impossible in a list of corrections as it is in the document.

- **The spelling context menu puts the corrections first again.** Press the
  Applications key on a misspelled word and the first Down arrow lands on a
  suggestion, not on a submenu. Everything else about the word — ignore, teach,
  next and previous — is one row below them, in the same place every time. The
  submenu was the right answer to a real complaint (a menu whose length changes
  is a menu nobody can learn) and this keeps that, because the part that changes
  length is now at the top rather than in the middle.

- **F7 starts where your cursor is**, the way it does in Word, and offers to
  carry on from the beginning when it reaches the end. It used to start at the
  top of the document every time, which walked you back through everything you
  had already checked.

- **"Spell words out" now governs the F7 review too.** The switch existed and
  quietly did nothing to the one place a spelled word is most useful.

- **The spelling context menu is one submenu.** The Applications key on a
  misspelled word used to add a dozen rows to the top of the popup, which put
  Undo and Cut a different distance down the menu depending on whether the word
  under the cursor happened to be misspelled. Everything about the word is now
  under one row named after it -- *Spelling: "wrold"* -- and the first thing
  inside it is still the first suggestion. One extra press: Down, then Right.

#### The clipboard, the tray and the collector

- **A full copy tray refuses instead of overwriting slot 1.** It wrapped round,
  overwrote whatever was there and reported success -- and slot 1 holds the
  oldest thing you kept, which is the one most likely to be what you were
  saving. The refusal says both ways out.

- **Clearing the copy tray asks first, and says how many.** It counted after the
  fact; QUILL asked without a count. Each half was the one the other needed.

- **Restore Deleted Text offers the last three.** The ring has held three all
  along and the command offered one, so two were unreachable -- and the one you
  want is rarely the last thing you deleted, because the last thing you deleted
  you probably meant to.

#### Lines and text tools

- **Change Case with nothing selected changes the word you are on**, not the
  whole document -- which is what Word's Shift+F3 has always done. It matters
  more here than elsewhere: a document that has changed case reads exactly the
  same out loud, so a chord half-pressed used to be a change you could not hear.
  With a selection nothing has changed.

#### Typing, characters and the control's own keys

- **The control's own formatting chords are swallowed** in a document that
  cannot hold formatting — `Ctrl+Shift+=` and the rest applied a run to a plain
  or Markdown buffer that was never saved, and never announced. Said once per
  document, so a dead key explains itself without becoming noise.

- **An HTML document is "an HTML document".** The sentence above about a
  swallowed formatting key is built from the kind of document you are in, and
  QUILL Lite lower-cased its own Format label first --- which turned "HTML" into
  "html" and so into "a html document", while QUILL said "an HTML document" for
  the same key in the same file. The article is chosen by the *sound* of the
  label, because this sentence is spoken and an initialism is read letter by
  letter. Both editors now take the name from one shared table.

- **Curly quotes and em dashes are two switches, not one.** Preferences now has
  **Curl quotes as I type** and **Turn two hyphens into an em dash** separately,
  which is what QUILL has always had — they are different opinions and you may
  well want one without the other. Autocorrect in Customize Features is still
  the master switch, and both still start switched off.

- **Autocorrect never runs in a source or configuration file.** A curly quote in
  a `.json` and an em dash in a `.py` are syntax errors that arrive silently.
  Both editors now decide this from the kind of document rather than from a
  setting, because no setting can say "except in code".

- **A formatting refusal names the document it is refusing in**, and offers both
  ways out: rich text, or giving the document a markup language.

#### The status bar

- **The status bar stops answering for a rich document.** Encoding and Line
  Endings read "UTF-8" and "CRLF" for every `.rtf`, which has neither. They now
  say so.

- **The status bar's Format cell names all four kinds.** It said "Plain text" or
  "Rich text" and nothing else, so two thirds of the states its own Enter key
  produced were invisible in the one place somebody would check.

#### Speech, sounds, and how much it says

- **A spelling alert that asks for a tone and finds none now speaks.** On a
  machine with no sound pack it went silent, so a listener who had asked for a
  tone could not tell the alert from a clean document. A setting chooses between
  two kinds of feedback; it may never choose down to none.

#### Menus, keys and the palette

- **Three keys moved**, and each moved to the one QUILL and Word already use.
  **Set Mark is Ctrl+Shift+M** (it was Ctrl+Alt+Shift+K) -- it is a key you press
  in the middle of editing, and it was on a four-key chord while Switch Document
  Mode, which you press a few times a year, held the three-key one.
  **Switch Document Mode is Alt+Shift+F.** **Document Statistics is
  Ctrl+Shift+G**, which is Word's Word Count key.

- **A refusal that names a key reads it from your keymap.** If you rebind
  something, the sentence that tells you which key to press changes with it.

- **Page Setup moved to Ctrl+Alt+P.** It had Ctrl+Alt+U, which is Check
  for Updates in every other app in the family -- a chord that means one thing
  in eight apps and something else in the ninth is the kind of difference nobody
  finds until it does the wrong thing.

- **The menu bar is Notepad's and WordPad's again: File, Edit, View, Format,
  Navigate, Tools, Window, Help.** Eight menus where there were ten. Clipboard
  and Spelling were top-level menus of their own -- two more things to walk past
  on every Alt press, for two features neither Notepad nor WordPad puts on the
  bar at all. They are now **Edit ▸ Clipboard** and **Tools ▸ Spelling**.

- **Line work moved from Tools to Edit ▸ Lines**, which is where editing
  belongs: moving, duplicating, joining and deleting lines, sorting, reversing
  and numbering them, and removing blanks, duplicates, trailing spaces and
  stray whitespace -- all in one submenu, grouped by what they do, instead of
  spread down a Tools menu with a *More Line Work* submenu hanging off it.
  Change Case became **Tools ▸ Change Case**. **No shortcut changed**: every
  key is exactly where your fingers left it.

- **Navigate ▸ Bookmarks.** Set Bookmark 1 to 9 was nine of the fourteen rows in
  Navigate and almost none of its use, so a listener arrowing down the menu
  walked past all nine to reach anything else. They are a submenu now. Go Back
  and Go Forward moved here from Edit, to the top, where the moving-about
  commands are.

- **Format ▸ Editor Font**, moved from View, because Notepad has kept Font under
  Format since 1985 and because the editor font is not a rich-text feature. It
  is the one row the Format menu keeps if you switch rich text off -- which
  leaves you with Notepad's Format menu, exactly.

- **Preferences and Customize Features moved to Tools**, where Windows
  applications have kept their settings since Word 6.

#### Sharing with QUILL

- **One shared set of abbreviations, a dictionary and more (2026-09-18).**
  QUILL Lite already pointed at QUILL's abbreviations and personal dictionary
  when you asked it to. QUILL now has the other half: **Tools ▸ Customize and
  Support ▸ Bring My QUILL Lite Settings...** merges your QUILL Lite
  abbreviations, dictionary, copy tray, clip library and bookmarks into QUILL,
  turns those switches on for you, and copies your preferences and rebound keys
  across once. Nothing already in QUILL is replaced and nothing here is removed.

- **A shared dictionary is actually shared.** With **Use QUILL's dictionary**
  on, a word taught in QUILL is known here immediately — it used to take a
  restart. And two apps teaching a word at the same moment no longer lose one of
  them.

#### Speed

- **Large documents stopped costing what they did.** QUILL Lite read its whole
  buffer out of the text control five separate times -- the status bar's counts,
  the heading cue, the list cue, the live spell check on every arrow press, and
  the autocorrect rule on every single keystroke. In a big file that is what made
  arrowing feel heavy. It reads once per edit now and answers everything else
  from what it already has, and the autocorrect rule asks for one character
  instead of the document. Nothing looks different; a long file simply behaves
  like a short one.

#### Downloads, updates and packaging

- **Two downloads, not four.** QUILL Lite publishes an installer and a portable
  zip. The thin `QuillLite-Lite-Setup` and the launcher-only
  `QuillLite-Companion` zip are retired, and neither was right for this
  product: the Companion zip installs nothing, so it ran against whatever
  shared runtime happened to be on the machine -- including one built before
  QUILL Lite existed, which failed at launch with "No module named
  quill.apps.lite" and could not repair itself. The thin installer swapped a
  117 MB download for a 110 MB first-launch download and a network dependency,
  on the one app people install *because* they have nothing else. If you
  already installed the thin edition, the installer upgrades it in place --
  same AppId, nothing to uninstall -- and Check for Updates offers it to you.
  The other QuillVille apps are unchanged.

#### Documentation and QA

- **The guide covers all of it**: the File Encoding and Line Endings window
  including its **keep as is** rows, what the Encoding and Line Endings parts of
  the status bar say in a rich text document, and the formatting keys the editing
  control brings with it. The sign-off checklist gained **Block R** (L-223 to
  L-236) for this release's additions, and L-226 --- the rich-document status
  cells --- joined the fifteen-minute pass.

### Fixed

#### Files, encoding and saving

- **Save As converts the file, not the window.** Saving a rich text document as
  plain text, or an HTML one as Markdown, used to change the document in front
  of you *first* and then try to write it. If the write failed — a locked file,
  a full disk — you were left holding flattened text under the old name, with
  the next Ctrl+S ready to write it over the original, and the formatting gone
  from the window as well because that change could not be undone. The file is
  written first now, and the window follows only when the write succeeded.

- **A character the file cannot hold is a question, not a silent loss.** Typing
  an em dash or an emoji into a file stored in an older encoding used to turn it
  into a question mark, with "Saved" announced as though nothing had happened.
  QUILL Lite now asks before it writes: save as UTF-8 and keep everything, save
  as asked and lose them knowingly, or cancel.

- **Earlier Versions says what a rich restore costs.** A backup is a copy of the
  text, not the formatting, so putting one back into a rich text document keeps
  the words and loses the styling. The dialog offered the rows and said nothing.

- **File Encoding and Line Endings is no longer offered in rich text.** It let
  you choose, dirtied the document and announced a change that never happened: a
  rich text file has its own format and neither setting is read when it is
  written.

- **Markdown is gone from the Save As type list.** A type in a Save As box is a
  promise about what will be written, and there is no Markdown writer: picking
  it saved the same plain text under a different extension. Opening a `.md` is
  unchanged.

#### The four kinds of document

- **Switching out of rich text keeps your work.** It used to take the letters
  and leave everything else: an afternoon of headings and bold became a wall of
  unmarked text, announced as "Plain text mode", with no undo. Both directions
  convert now. Out of rich text, a Heading 2 becomes `## `, a bold word becomes
  `**bold**` and a bullet list becomes `- ` lines — and the document is then a
  Markdown document, so heading navigation and the headings list still find
  everything. Into rich text, a Markdown document's `## Title` becomes a real
  heading instead of sitting there as two hash marks. Anything the target cannot
  carry — a table, a picture, a footnote — is named before you are asked.

- **A document that changes mode keeps its name.** It used to forget it, so
  Ctrl+S asked you to find your own file again with nothing filled in. The name
  is kept, and Save offers the right suffix for what the document now holds —
  `notes.rtf` for a `notes.txt` you made rich. Nothing is ever written under a
  name that does not match what is in it.

#### Headings and structure

- **Moving a section works in an HTML document.** Alt+Shift+Up and Down were
  looking for Markdown hashes whatever the document was, so in a `.html` they
  said there was no section where there plainly was one.

- **Announce Headings is remembered between launches in QUILL too.** It never
  was: QUILL wrote the setting and never read it back. QUILL Lite was never
  affected -- its loader walks the dataclass fields rather than naming each one
  -- but the two products share the switch, so it is fixed here as well.

- **Ctrl+Home onto a heading announces it.** See the heading-order change above.

- **Heading 5 and Heading 6 could be applied and never found again.** Both sat
  at the 11-point body size, so the ladder could not tell either from an
  ordinary paragraph: heading navigation and the headings list walked straight
  past them. They have sizes of their own now (11.5 and 10.5), which is what
  made it honest to offer all six in **Format ▸ Headings**, each on its own
  digit — Alt+O, H, 3 and Ctrl+Alt+3 are the same three.

#### Selection and marks

- **Go to the Start of the Selection now goes there.** `Alt+Shift+F8`
  announced that it had arrived and left the cursor at the far end, because the
  call that selected the text put the cursor back where it started from. It
  lands at the beginning now, with the selection intact.

- **Marks survive editing.** A mark used to be a bare position, so inserting a
  paragraph above one left it pointing at whatever had since moved into that
  spot. Each mark now remembers the text around it and finds that text again ---
  the same way numbered bookmarks have worked since the last release.

- **Reselect knows about every way of selecting.** `Ctrl+Shift+F8` only
  remembered selections made with **F8**, Select Sentence and Select Block ---
  so Select Word, Select Line, Select Paragraph, Expand and Shrink, the ones
  people actually reach for, were the ones it could not put back.

- **The mark ring holds twenty and never holds the same place twice.**
  QUILL Lite kept its own list of ten beside the shared ring; there is one ring
  now, and it is the shared one.

#### Navigating, bookmarks and going back

- **Alt+Left comes back from a mark.** Pop Mark, the mark list and Exchange
  Point and Mark moved the cursor without telling the Back key, so those were
  the three jumps `Alt+Left` could not undo. A Back key that skips some of the
  places you have been is worse than no Back key.

- **A bookmark now finds its own text again after an edit.** Bookmarks were
  moved by a guess -- the document's length changed by so much and the cursor is
  here, so everything after it moves -- which is right for one insertion and
  wrong for a Replace All, an undo, a paste over a selection, or a reload. A
  bookmark now remembers the words around it and is re-found from them, which is
  how QUILL's named bookmarks have always worked. Bookmarks you already have
  keep working; they gain the new behaviour the next time you set them.

#### Finding and replacing

- **All Matches selects the match you chose.** It selected however many
  characters the *first* match had, which for a search that finds runs of
  different lengths meant the selection ended somewhere you did not ask for.

- **Ampersands showed in the Find and Replace search-mode boxes.** The three
  rows read "&Normal", "&Escapes" and "Re&gular expression" on screen and out
  loud. An ampersand is an access key in a button or a menu item and a literal
  character in a list row, and these were list rows. They are also better named
  now: "Normal text", "Special characters (	, 
)" and "Regular expression",
  because "Escapes" names the mechanism rather than the job.

- **All Matches and Count Occurrences refused instead of asking.** With nothing
  searched for yet they said "Search for something first", which is true and a
  dead end. They open Find now.

#### Spelling

- **F7 skips the words you have told it to ignore.** Every other route honoured
  them -- the check as you type, Ctrl+F7, the right-click menu -- and the full
  review did not, so a word you had deliberately skipped was the first thing it
  stopped on.

- **"No further misspellings" now says how many are the other way.** On its own
  it reads as "your document is clean", which is a lie when seven are sitting
  behind the cursor -- and it did not say that pressing the other key would find
  them. QUILL has counted the other direction for years.

- **F7 on an empty document says so** instead of doing nothing at all, which is
  indistinguishable from a key that is not bound.

- **Spelling for This Word (Shift+F7) and Add Word to Dictionary (Alt+F7) work
  from anywhere in the word.** They used to answer only when the caret was on
  its first character, and said "No misspelling at the cursor" everywhere else.

- **Spell check as you type had never once fired.** It asked for a word
  beginning exactly at the cursor, which typing left to right never produces --
  the cursor is always at or past the end of the word you just finished. The
  status line, the file-type exemptions and the setting all existed and none of
  them had ever run.

- **Ordinals are no longer misspellings.** "the 13th of May" reported "th" as a
  misspelling, at a position inside a number, for a word you never typed. The
  same fix covers 3D, 1080p, 500ml and 12pt.

#### The clipboard, the tray and the collector

- **The empty copy tray named the wrong key.** "Control Shift 0 copies into it"
  was a chord that had not been Copy to Tray since before 1.0, and could not be
  right anyway once the key was rebindable. It now reads whatever Copy to Tray
  actually answers to.

- **The collector's count no longer counts dashes.** Collecting a piece with a
  line of `----` in it -- which is most log files -- inflated "Collected N
  pieces". The pieces are counted now rather than inferred from the text.

- **Clearing an empty collector says so**, instead of reporting "Collector
  cleared" whether it discarded five gathered quotes or nothing at all. When it
  did discard something it now says how much.

#### Typing, characters and the control's own keys

- **Describe Formatting (Ctrl+Shift+D) reads Markdown.** With the cursor inside
  `**bold**` or on a `## heading` it said "Plain text", which is not a
  description of the formatting but a denial that there is any. It now reads the
  markup the way QUILL does.

#### The status bar

- **F6 now leaves the status bar as well as entering it.** Escape still works;
  so does the key that got you there. Shift+F6 too.

#### Speech, sounds, and how much it says

- **A screen reader read the line above the cursor on every empty line.** Type a
  line, press Enter, and ask JAWS to read the current line: it said the line you
  had just finished instead of "blank". Not a speech bug and not a JAWS bug --
  the control was answering the question wrongly. QUILL Lite put the Rich Edit
  into its own plain-text mode (`EM_SETTEXTMODE` / `TM_PLAINTEXT`), and in that
  mode RICHEDIT50W does not count the position after a trailing line break as a
  line of its own: asked which line the caret was on, it named the previous one,
  and a screen reader read out what it was told. The control now stays in
  rich-text mode whatever the document is, and the plain/rich distinction lives
  where it belongs -- in the document, deciding what the Format menu allows and
  what a save writes. One consequence, deliberately: **pasting into a plain text
  document is always a plain paste**, because a plain document must not pick up
  formatting it would silently drop at the next save.

- **"Entered Preferences dialog" / "Exited Preferences dialog".** QUILL Lite no
  longer speaks either, for any dialog. A screen reader announces a dialog by
  its title when it opens and says where focus lands when it closes; saying it
  again is the app talking over the reader.

#### Printing

- **Page Setup is remembered.** Paper size, orientation and all four margins
  went back to the defaults at every launch, so anybody not printing A4 with
  15 mm margins set them again every session.

#### Windows, sessions and recovering unsaved work

- **Crash recovery puts your file back the way it was.** The copy kept aside is
  always written in one format, because it has to hold whatever you typed — and
  the recovered document used to adopt *that* format, so a file in an older
  encoding, or one with Unix line endings, came back changed and was saved that
  way. What the copy records now is what your document was, and the restore puts
  it back.

- **A recovery that fails claims nothing.** If the copy could not be read,
  QUILL Lite still took your file's name, marked the empty window as changed and
  set the copy as its own — so closing that window and answering "No" deleted
  the only copy of the work. It now says the recovery failed, takes nothing, and
  leaves the copy for next time.

#### Menus, keys and the palette

- **The Keyboard Manager refuses a key Windows will not send.** Some chords look
  fine, save fine, and then never fire -- the menu advertises a key that does
  nothing. The check existed and ran only from the Audit button, after the
  damage; it now runs when you assign.

- **The menu bar had a "Document" item before File, and two menus called
  Window.** Both came from the MDI machinery rather than from QUILL Lite.
  Windows adds a maximised child's system menu to the menu bar as an untitled
  icon, which a screen reader announces as "Document", so pressing Alt landed
  on "Document" instead of File; and wxWidgets builds a *Window* menu of its own
  (Cascade, Tile, Arrange Icons) and inserted it beside the one QUILL Lite
  builds, so the bar said "Window" twice with no way to tell which was which.
  The system menu is gone -- along with the three unnamed minimise, restore and
  close icons at the other end -- and wx's Window menu with it. QUILL Lite's own
  Window menu, the one that lists your documents by number, is the one that
  stayed.

#### Features, profiles and preferences

- **Customize Features no longer promises sentence capitals.** Autocorrect does
  curly quotes and em dashes; it has never capitalised a sentence, and saying
  otherwise sent people looking for a switch that was not broken.

- **Choosing a profile in Customize Features now applies it.** It used to need a
  second press of a **Use Profile** button that nothing mentioned, so choosing
  Notepad and pressing Save kept every feature you had -- and the Format menu the
  description had just promised would be gone. Choosing applies; Custom puts the
  boxes back to how you found them; nothing is saved until Save.

- **Each profile now shows what it would do**, computed from the feature list so
  it cannot go stale, in a read-only box a screen reader can arrow through
  rather than a caption it can only read all at once.

- **Page Setup and Customize Features did nothing.** Two menu items that opened
  no window and said nothing: Page Setup used `with` on the one wx dialog that
  is not a context manager, and Customize Features called a method by a name it
  does not have. Both failed inside the menu handler, where wx swallows the
  error, so there was nothing to see.

- **The Preferences font button said only "Choose".** A button is announced on
  its own, so "Choose button" named no noun and the only way to find out what it
  chose was to press it. It is "Change Font..." now. Two access keys in that
  window were also claimed twice, so one of each pair could not be pressed.

- **Format ▸ Structure survived rich text being switched off**, offering to
  promote and demote headings in a plain text document that cannot have any.

#### Downloads, updates and packaging

- **The portable copy stopped leaving itself on the host machine.** A portable
  QUILL Lite wrote its settings, recent files and -- worse -- its *recovery
  copies of unsaved documents* into `%LOCALAPPDATA%\QuillLite` on whatever
  computer it was plugged into, instead of into the `data` folder on the stick.
  Nothing said so, and the bundle even shipped a file asking for portable mode
  that was never read, because a bundle has to be recognised as portable before
  that file can be found -- and `QuillLite.exe` was missing from the list of
  names that counts as recognition. Inkwell, Beacon, Social and Cast were
  missing from it too. If you have been carrying a portable QUILL Lite, that
  folder is where anything you seem to have lost will be, and it is worth
  deleting once you have what you want out of it.

#### Documentation and QA

- **The guide's Title Case key was out of date.** It is Ctrl+Shift+T;
  Ctrl+Shift+G is Document Statistics, which is Word's Word Count key.

- **The spelling keys in this guide were two versions out of date.** Suggestions
  for a word is Alt+Shift+F7 and Add to Dictionary is Ctrl+Alt+F9; the guide
  still said Shift+F7 and Alt+F7.

#### Reliability

- **Two timers could fire on a window that had been closed.** The live spell
  check and the pending "and here is how it is spelled" were left running when a
  document window went away, and the failure that followed was swallowed. Both
  are stopped now, with everything else on a clock.

#### Formatting that did not survive being converted (2026-09-24)

- **Underline reached rich text as four literal characters.** Markdown has no
  underline syntax, so the tag picker writes `<u>text</u>` -- and the rich-text
  writer only understood QUILL's own span spelling, so switching a Markdown
  document to rich text put `<u>` on the page beside the words it was supposed
  to be formatting. The two spellings are one now, and `~~strikethrough~~` came
  with it.

- **Page breaks vanished.** A `::: pagebreak` written to rich text was not read
  back, so a document that paginated correctly stopped doing so after a save and
  reopen, silently.

- **Tables came back as one word.** Converting through HTML turned `| a | b |`
  into `ab` -- the header, the columns and the alignment row all gone. A table is
  the one construct where losing the markup also loses the meaning, because
  nothing else says which value sits under which heading.

- **Fonts, colours, sizes and super/subscripts** were dropped by the same route,
  arriving as bare words. So were alignment, line spacing, indents and named
  styles.

- **Converting to plain text left the markup in.** `<u>` and `~~` came through
  intact into a file whose whole promise is that it contains no markup.

Twenty-eight constructs now survive both round trips exactly, asserted one by one
in `tests/unit/io/test_format_fidelity.py`.

- **Alt+Shift+F still converts nothing.** The ring walks plain, Markdown, HTML
  and rich, and the first three stops change what the *keys* write rather than
  what the buffer holds. That is deliberate: converting at each stop would
  rewrite the document three times on the way to the one you wanted, and wrap a
  plain note in a full HTML page for the crime of passing through. Rich text is
  the stop that costs something, and it is the one that asks first.

#### Headings (2026-09-24)

- **The cursor landed outside the heading.** Applying a heading in an HTML
  document put the cursor *inside* `</h1>` -- QUILL Lite's own arithmetic added
  the whole length change to the caret, counting the closing tag as though it
  were in front of it. On an empty line it landed after the tag entirely. Both
  editors now take the answer from one place.

- **A heading on an empty Markdown line was not a heading.** `Ctrl+Alt+1` wrote
  `#` without its trailing space, so what you typed became `#Heading`, which no
  Markdown parser reads as a heading. The reader says nothing, the outline stays
  empty, and it only shows up in the published document.

#### Rich text that other programs read (2026-09-24)

- **Quote, Title, Subtitle and Caption were written as nothing at all.** The
  rich-text writer handled alignment, spacing and indent and dropped the named
  style on the floor. They are real styles now, declared under the names Word
  knows them by, so a file you send opens in Word as Quote rather than as text
  that happens to be indented and italic.

#### The documents, and what they were teaching (2026-09-24)

- **The key list stopped printing "Tools" twice.** The generated table in the
  user guide started a new heading every time the menu path changed, and the
  Tools menu's rows are interrupted by the Spelling submenu and then resume --
  so five rows, Quiet Mode and Sound Scheme among them, were stranded under a
  second table with the same name. Somebody hunting Quiet Mode found the first
  table, did not find it, and had no reason to suppose there was another.

- **The six second keys are in the guide now.** `Ctrl+;`, `Ctrl+'`, `Alt+F7`,
  `F12`, `Ctrl+F12` and `Ctrl+Shift+F12` are real bindings that appear in no
  menu label, so a table built from the menu rows told you your whole keyboard
  and left six working keys out of it.

- **Autocorrect never capitalised a sentence.** Three places said it did -- the
  Everything profile's description, the typing module's own docstring, and the
  user guide -- and the code has only ever had two rules, curly quotes and em
  dashes. Somebody switches the area on to get the capitals and concludes the
  app is broken. The guide also now says the part that actually bites: the area
  is a master switch, and **both rules start switched off** in Preferences, so
  turning the area on alone changes nothing.

- **Six stale chords in the documents.** Back Up Settings and Restore Settings
  were written as `Ctrl+Alt+Shift+Q` and `Ctrl+Alt+Shift+D` (they are
  `Ctrl+Alt+F11` and `Ctrl+Alt+F12`), Customize Features as `Ctrl+Alt+Shift+F`
  (`Ctrl+Alt+F10`), the Heading Organizer as `Ctrl+Alt+Shift+O` (`Alt+Shift+O`,
  and that spelling is Sound Scheme), Snippets as `Ctrl+Shift+Insert`
  (`Alt+Shift+I`), and Spelling for This Word as `Shift+F7` (`Alt+Shift+F7`).
  Every one of those chords is bound to *something*, which is why the gate that
  catches keys nothing binds did not catch these: following the guide did the
  wrong thing rather than nothing.

  **A gate for it now** (`tests/unit/docs/test_documented_chord_ownership.py`).
  A document states a checkable claim every time it writes a command's name
  beside a chord, and the command table is the authority for what that chord
  should be. Six documents are read, the PRD among them -- the older gate
  leaves PRDs out because they quote rejected proposals, and that is the right
  call for "does anything bind this" and the wrong one for "does *this
  command* bind it".

- **The Insert menu is not inside Edit.** Two passages still routed people
  through `Edit ▸ Insert ▸ ...` for Special Character and Line Break, from
  before Insert became a menu of its own.

- **Nine lessons, not eight**, said in four places -- and the test that guards
  the tutorial window was still asserting eight, so the ninth lesson (asking a
  question about a document) shipped uncounted.

- **A duplicated section in the user guide.** "Links" appeared twice, in full,
  one after the other; and "Making QUILL Lite smaller (or larger)" was a heading
  with nothing under it, because the section that belonged to it sat inside
  "Sounds" four screens below. A listener arrowing by heading reached the title,
  heard the next heading immediately, and concluded the section was empty.

- **A status bar cell that does not exist.** The guide's table carried a
  **Language** row as well as **Format**: the one cell had been split in two in
  an earlier draft and never rejoined, so the table described fourteen cells
  where the bar has thirteen. Somebody arrowing along the bar counted wrong and
  then went hunting for a cell that has never existed, which is the same dead
  end as a key that does nothing. `test_lite_docs.py` checked that every real
  cell is named and nothing checked the other direction; it does now, row count
  included. The README's "ten focusable cells" was wrong by three as well.

- **Numbers that had drifted.** The special-character picker was advertised at
  "1,400" and holds 357 in 15 groups; the HTML picker at "forty tags" and offers
  111 plus 20 whole form fields; the autosave interval's default was written as
  60 seconds and is 30; the QA sign-off was cited as 80 steps and has 254; and
  the feature areas were counted as seventeen in four places after AI help made
  them nineteen.

- **The theme default, in four documents.** They all said dark; it has been
  `system` since the reasoning above was written down.

- **"If you want artificial intelligence, that is QUILL."** True until
  2026-09-23 and printed in the guide that ships with the release that added
  it.

- **Two profiles under-reported what they take away.** WordPad and Notepad each
  switch off **AI help** and **Markdown and HTML**, and neither section listed
  either: Notepad's paragraph named fifteen of its seventeen removals. What a
  profile keeps is visible the moment you use it; what it removes is a menu that
  is not there, which is exactly what somebody does not notice and cannot look
  up. Somebody choosing Notepad for a small editor and then finding Ctrl+B in a
  `.md` no longer writes asterisks had no way to connect the two. `test_lite_docs`
  now asserts every removal is named in its own section, and that a **new area**
  cannot be added without giving the check a phrase to look for.

- **Go To Anything had no section**, only a row in the feature table, so the one
  box that searches commands, headings and bookmarks together was a thing you
  could switch on and then not know what to press. It has its key
  (**Ctrl+Alt+Shift+A**), its section, and the reason it ships off.

- **A contents list at the top of the user guide.** Thirty-seven sections and no
  way to see the shape of it except by walking the headings. Generated from the
  guide's own H2s, so it cannot drift.

#### Reported while testing (2026-09-21 to 2026-09-22)

- **The status bar answers Insert+Page Down.** JAWS's read-the-status-bar
  command returned "CRLF (Windows) Modified" and nothing else. That command does
  not look for a role; it looks for a window of a particular class and reads its
  parts, and finding none it scrapes the bottom line -- which, on a wrapping
  panel, was the last two cells of twelve. There is a real status bar window
  behind the accessible one now, carrying the same cells as parts.

- **Document numbers never came back.** The counter only counted up. That number
  is the handle -- Alt+1 to Alt+9 reach the first nine and the Window menu is
  written in them -- so after opening and closing ten documents in a morning the
  eleventh had no Alt+digit at all, while ten working numbers belonged to
  nothing. It takes the lowest free number now, open documents are never
  renumbered, and the Window menu lists in number order.

- **The status bar read back as halves and doubles** -- "Line 1, colu Line 1, c
  ... No selectio" -- because the cells were *moving*. "No selection" to "1
  words, 8 characters selected" is ninety pixels, and it shoved the nine cells
  after it sideways on every selection change. The cells hold their width now.

- **Enter in Find did nothing.** You typed a word, pressed Enter, and had to Tab
  to the Next button. The code set an affirmative id, which says which button
  means yes *when a modal dialog closes* -- and Find is modeless, so it never did
  anything. Enter and Shift+Enter are handled outright now, and Find Next is a
  real default button. Replace answers Enter with **Find Next**, never Replace,
  which is what the Windows Replace dialog does and the safe answer either way.

- **QUILL stopped crashing.** An access violation inside the subclass that gives
  a screen reader the corrected caret line took the whole process down. It is
  unwound safely now: a fault there costs a line number, not your document.

### Fixed in QUILL, for every QUILL user

Both were isolated in PR #1490 and left unapplied so that adding an app and
changing the editor stayed separate decisions. Both decisions were taken.

- **`_TOM_TRUE` was `tomUndefined`, so every rich-mode heading lost its bold.**
  `tom.h` defines `tomTrue` as `-1`; QUILL used `-9999999`, which the same
  header defines as `tomUndefined` -- "leave this property alone". Assigning it
  to `ITextFont.Bold` asked the control to change nothing and *succeeded*, so
  `set_heading` applied the point size, silently never applied the bold, and
  raised nothing. Because `heading_level_for_font` requires bold before it will
  call a paragraph a heading, QUILL could not then find the headings QUILL had
  just made: heading navigation and Describe Formatting both went blind.
  Measured on RICHEDIT50W / Riched20 10.0.26100 -- `Bold = -9999999` gives
  `Weight=400`, `Bold = -1` gives `Weight=700`. Reproduced standalone in
  `tests/repro_tom_true.py`, which imports neither QUILL nor QUILL Lite.

- **A collapsed cursor described the paragraph above it.** A collapsed range in
  the Text Object Model reports the formatting of the character *before* it, so
  standing at the head of a heading and asking "what is this?" answered with the
  body text above. `caret_format_description` now probes the character after the
  cursor, which is what a screen reader describes.

### Added in QUILL, so the editor is never behind its own small sibling

- **Justify**, completing the four alignments -- the Rich Edit surface has
  always supported it and nothing was bound to it. It landed on Ctrl+Alt+J and
  is **Ctrl+J** now, WordPad's key and QUILL Lite's; see the note at the end.

- **Line spacing** -- single, one-and-a-half and double (Ctrl+1, Ctrl+5, Ctrl+2).

- **Grow and Shrink Font** (Ctrl+Shift+> and Ctrl+Shift+<), stepping a ladder of
  real point sizes that includes the heading sizes, so growing a heading stays
  on the heading ladder rather than falling off it.

- **Paste Text Only**, which neither product had. It landed on Ctrl+Alt+V and is
  **Ctrl+Shift+V** now, in both editors; see the note at the end.

- **Bullets in rich mode**, driving the real list type instead of inserting a
  Markdown dash into a Rich Text document.

- **`edit.select_word` (Ctrl+Alt+W)**, which did not exist. QUILL could select a
  line, a paragraph and a block, and the innermost rung of its own expansion
  ladder was the one thing it could not be asked for directly.

- **A key for `edit.select_line` (Ctrl+Alt+E)**, which was registered, was in the
  Edit menu, and was in no keymap at all -- so its label advertised no shortcut.

- **Keys for three commands that had none**: `edit.select_paragraph`
  (Ctrl+Alt+Shift+P, unbound since Ctrl+Alt+P was dropped under §10.8, which the
  authored Ctrl+Alt set reverses), `edit.duplicate_selection` (Ctrl+Alt+Shift+Q;
  §4.17 avoided Ctrl+D, not the command) and
  `edit.toggle_extend_selection_mode` (Ctrl+Alt+F8, previously reachable only by
  opening the keymap editor to assign one).

- **`quill.core.selection.shrink_selection`**, a computed inverse of
  `expand_selection`, and `MainFrame.shrink_selection` now falls back to it when
  there is no expansion history. The stack only knew about selections reached
  *by expanding*: selecting a paragraph outright and asking to shrink said "no
  selection to shrink", which a listener cannot tell apart from a broken
  command.

- **A live spell check that stays quiet in code** (`spellcheck_skip_code_files`,
  on by default). `spellcheck_live` already suppressed URLs, code spans and
  fenced blocks, which is the right granularity *inside* prose and no help
  whatever in `main.py`, where the whole file is the exception. QUILL now
  consults the shared file-type rule before every live alert. The F7 review is
  deliberately not gated: a default decides what happens when nobody has said
  anything, and running the review is saying something.

- **`load_combined_dictionary` and friends take a `personal_dir`**, so a sibling
  app can keep its own taught words in its own folder instead of growing a
  `%APPDATA%\Quill` on a machine that has never had QUILL installed. QUILL
  passes nothing and gets exactly what it got before.

- Every QUILL editor tab is now built on the extended surface, so all of the
  above is available by construction rather than through a second code path.

### A note on the two keys that used to differ

QUILL Lite shipped using WordPad's `Ctrl+J` for Justify and `Ctrl+Shift+V` for
Paste Text Only, where QUILL had spent both keys long before -- `Ctrl+J` on Set
Temporary Bookmark and `Ctrl+Shift+V` on Preview -- so the two products disagreed
about two keys and the reason was recorded in the keymap.

The family parity pass closed it the other way round: **QUILL moved its own
commands** and both keys now mean the same thing in both editors. An existing
binding somebody's hands already know does outrank a new command's convention,
which is why this took a deliberate decision rather than a patch -- but two
editors in one family disagreeing about Justify outranks both. `Ctrl+Alt+J` and
`Ctrl+Alt+V` are Set Temporary Bookmark and the copy tray in QUILL now; the eight
keys that still differ on purpose are listed in `quill/core/lite/parity.py`, each
with its reason.
