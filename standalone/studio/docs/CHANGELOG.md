# Changelog

All notable changes to QUILL Studio are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - built, not yet released

- **Back Up and Restore Family Settings in the Studio menu.** Studio > Back Up
  Family Settings... (Ctrl+Shift+F10) saves one zip with the settings of every
  QUILL app on this computer, for moving to a new one. Studio > Restore Family
  Settings... (Ctrl+Shift+F11) reads one back: it says which apps it changes,
  asks you to close any other QUILL app, and writes nothing until you say Yes
  and a QUILL app next starts. Passwords and keys are never in the file.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

- **Post an Episode to WordPress** (WordPress menu, Ctrl+Shift+W). Choose a finished recording. Studio uploads it to your own site's Media Library and writes a draft post with a player, the chapters and the transcript, then opens the draft in QUILL. Nothing is published until you publish it there.

- **Find a setting.** Preferences has a search box. Type part of a setting's name, press Down for the matches and Enter to go to one. Control+F returns to the box.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and QUILL Studio never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while QUILL Studio is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Preferences, or in Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart QUILL Studio. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and QUILL Studio cannot reach it, Notifications says so once, and QUILL Studio still never starts a second voice over your screen reader.

### F1 help, an access key and window IDs (2026-12-23 and 2026-12-24)

- **F1 answers for every control.** All 417 controls in QUILL Studio's windows
  have F1 help of their own, including the check boxes in Convert Audio, Sleep
  Timer and the Audio, Documents and Shared settings pages, and every field of
  the Screenshot Editor. F1 reads the help for the control you are on first,
  then what the window is for.
- **Picture Maker: Describe Image is now Alt+G.** It shared its letter with
  another control, so pressing it only moved between the two.
- **The tray and its menus give their window IDs back** when they close.
  Earlier builds could run out of window IDs during a long session and show "Out of window IDs".

### Send a finished file to Quill Converter for Auphonic (2026-12-21)

**Book Tools > Process with Auphonic in Quill Converter...** (**Alt+Shift+Q**) puts the finished files you choose in Quill Converter's queue. Studio uploads nothing. Quill Converter asks before every upload. Studio sends nothing while **Auphonic (beta)** is off in Quill Converter or in Safe Mode, and says how to turn it on.

### Fixes in recording, status and updates (2026-12-22)

- **A recording that cannot start lets go of the microphone.** When **Record
  a demonstration** could not start, Studio said why but kept the microphone
  held, so the next try could find it busy. It now cleans up the failed start,
  releases the microphone and then says why the recording did not start.
- **Status text stays still while you read it.** The status box in **Record a
  demonstration** and in **Broadcast live** was rewritten every second, which
  moved your place while you read it. While the box has focus, its text no
  longer changes. Move focus away and the next update shows the latest status.
  Studio still announces nothing on its own.
- **A portable copy is told when only the installer is new.** When a newer
  version had no portable download yet, **Help > Check for Updates** told a
  portable copy it was up to date. It now says the new version has only the
  installer, that the installer would set up a separate installed copy, and
  that nothing was changed. An installed copy is still offered the installer.

### One result for each voice download

When a voice download finishes in Studio, you hear one result. If you are
using another program, Windows can show it instead. Choose the notification to
go to that download in **Progress**. Quiet Hours can hold a successful result.
A failure still reaches you. Studio uses the notification switches in QUILL's
Transcription settings.

### Caption a recording with local speech models (2026-12-16)

**Generate Captions (Offline)** (**Ctrl+Shift+C**) uses the same local
recording models as QUILL. It respects an installed model you chose.
Review models with **Ctrl+Shift+M**. WebVTT keeps supplied times and
speaker names. When you save beside a recording, existing files stay in
place and Studio reports each new name.

### Phonon English voices when you choose them

**Studio** keeps the local speech engine and offers a one-time download
of about 75 MB for the default voice and 37 English voices. If an older
copy is already on the computer, you can use it as before. Open **Voices > Speech Hub (Ctrl+Shift+H)**.
On **Speech (Offline)** choose **Phonon**, then press **Enter** in Voices.
**No** keeps your current voice. **Yes** gets the files from Gradium on
huggingface.co. Your text and audio stay on the computer.

Press **Ctrl+Shift+PageUp** to stop or retry the download in Progress.
**Ctrl+Shift+PageDown** reads the status. You can keep using the system
voice while you wait. Once downloaded, the voices work offline.

- **Copy Sections** (Voices > Copy Sections..., Ctrl+Shift+S). Play a file, **Mark Start** where a piece begins and **Mark End** where it stops, **Preview Marked** to hear exactly what you selected, and **Add to List**; then find the next piece and add that too. **Save as New File...** writes everything collected, in the order the list shows, and **Add to an Existing File...** puts it on the end of a file you already have. The original is never modified, and a save that fails part way leaves the destination as it was.

- **Auphonic never overwrites a file, and handles long recordings.** Results that arrive when a file of the same name is already in the folder are saved beside it as "name (2).mp3" instead of replacing it, a cancelled download leaves no half-written file, and a name Auphonic sends can never place a file outside the folder. Uploads and downloads now stream a piece at a time instead of holding the whole recording in memory. The Auphonic token you store here is also the one Quill Converter's Process with Auphonic uses, so it is entered once for both.

- **The player's Speed goes from 0.25 to 5 times** (2026-12-15), a quarter step at a time, with the pitch kept; it went from 0.5 to 3. Preferences has **Speed Steps...** and **Fastest Speed...**, shared by every Quill app: a fastest speed of up to 100 times adds whole numbers above 5 to the Speed choice.

- **Who is listening keeps Ctrl+Alt+Shift+A to itself** (2026-12-14). AI > Accounts and Usage > Set Up AI... also showed Ctrl+Alt+Shift+A, so one of the two never answered the key. Set Up AI is now Alt+Shift+U; Who is listening, the key QUILL Capture shares, stays on Ctrl+Alt+Shift+A.

- **Library folders can be renamed and deleted** (2026-12-14). On a folder in Your Books, Rename Folder (F2) and Delete Folder (Delete) join New Folder on the context menu; deleting a folder moves its books up a level and removes none.

- **Enter opens and closes a group in Your Books** (2026-12-14). Enter on a view or folder expands or collapses it, instead of only saying to arrow down to a book.

- **One context menu in Your Books, whichever key asks** (2026-12-14). The Applications key, Shift+F10 and right-click all open the row's menu, once.

- **Opens a recording from QUILL Capture** (2026-12-11). Capture's **Edit in Studio** opens its last saved recording in the Chapter Workbench. If Studio is already running, that copy opens it as soon as no dialog is open in it, rather than refusing a second Studio. (Behind it: `--open <file>` on Studio's command line.)

- **Status bar arrows stay in the bar** (2026-12-11). In the interactive status bar (F6), Right on the last cell, or Left on the first, used to move focus out of the bar into the window; it now stays.

- **Broadcasting and markers, from the QUILL Capture review** (2026-12-11). Mute everything public no longer silences the saved copy, and with Loudness on the copy gets the same loudness as the stream. The Broadcast live window has a microphone choice for the stream, remembered by name and never swapped for another, and Hear the broadcast on, to hear exactly what listeners hear (Alt+Shift+H). Who is listening (Ctrl+Alt+Shift+A) reads each server's public listener count without sending a password. A second screen reader, or one started during the show, silences system sound for listeners until it closes, and the check says which reader is kept out. Demonstration markers are also saved as a CUE sheet, which the Chapter Workbench offers as chapters. **Microphone sound...** in Record a demonstration (gain, rumble filter, gate, compressor, limiter) is the same window as QUILL Capture's, for recordings and broadcasts alike; the rumble filter and limiter are on to begin with. The screen-reader guard now looks ten times a second, so a reader that starts is held back before its sound leaves the mixer.

- **Broadcast live to several servers at once** (2026-12-10). Other servers in the Broadcast live window sends the same show to more servers or mounts, each with its own name said aloud, password, secure connection, optional sound quality and its own connection, so one failing costs only its listeners. The saved copy can be FLAC, WAV or MP3 and can start a new file every 15 to 120 minutes; titles can come from a now-playing file and are listed with their times beside the copy. Opus is always sent at 48 kHz, and a title a server refuses is said once. The same Broadcast live is now in QUILL Capture.

- **Describe from Camera** (Ctrl+Alt+C, in the AI menu, 2026-12-09). Hold a letter, a label or a packet up to the camera and hear what it says. You are asked every time before the camera turns on, with No as the default; you hear when the camera is on and when the picture is taken; a camera that does not start or sends no picture in time is turned off and nothing is sent; and the picture is kept nowhere unless you choose Save the Picture. Off in Safe Mode. QuillBeacon has the same command on the same key.
- **Check AI Description** (Alt+Shift+F3, AI menu; #2284, 2026-12-09). Sends one small sample picture that comes with Studio -- three coloured shapes, nothing of yours -- to the AI in use, after asking, and checks that the description names each shape and colour, by meaning rather than exact words. The result is said once (passed, partly, failed, or why it could not finish) and kept in the diagnostic bundle with the AI, the model and the answer, so a bug report says where a problem lies. The same command is in QUILL Scan and Quill Converter.
- **Describe a Folder says what it may cost on your own key** (#2283, 2026-12-09). The question before a run adds one line: "no charge" for Ollama on this computer, "your plan" for Ollama Cloud, "no price known" for your own service or a model the price list does not have, or a dated estimate such as "Estimated cost: about $0.42 for 50 pictures on your OpenAI account with gpt-4.1-mini, from QUILL's price list of 2026-12-09." Nothing is said for QUILL's free AI, a ChatGPT plan or Copilot, and the line never stops a run.
- **Described pictures carry real alternative text, say who wrote it, and keep
  your corrections** (2026-12-09). Save Described Copies now writes the IPTC
  Alt Text and Extended Description (Accessibility) fields that websites and
  publishing tools read, beside the description it wrote before; a description
  over 250 characters becomes whole sentences of alt text with the full text
  as the extended description. TIFF and WebP pictures get descriptions too,
  without their pixels changing; HEIC is left out and named, with what to do
  instead. Each copy says which AI, model and prompt style wrote the words and
  when. Correct a description in the document that opens in QUILL and save it:
  Studio keeps your words as **Edited by you**, saves them into copies, and
  Describe Again asks before a new description takes their place. When a
  picture already carries a description from another app, Studio asks before
  replacing it. A picture the AI declines is now counted on its own, never
  toward the run's limit, listed with the AI's reason, and can be asked again
  in the Technical and then the Artistic style. These follow Kelly Ford's
  Image Description Toolkit and MyPhotoLibraryDescribed.
- **Copy Picture with Description** (2026-12-09). AI > Copy Picture with Description (Ctrl+Shift+F6) copies a described picture, the one described last or one from the folder described last, so its description arrives as alt text in Word, Outlook or a web editor. One list chooses the format: the picture with its description as alt text, a bitmap, PNG, the description as text, the picture as a file, or all of them at once. You hear once which was copied. Nothing is sent, and the picture is never changed. The same command is in every Alternative text window. The idea is from Kelly Ford's QuickDescribe.
- **Stream a call: Zoom and ClubDeck without cables, and every sound heard once**
  (2026-11-28). In Broadcast live, **Stream a call...** names each program as a
  call, your soundboard (such as TG Drop Deck) or left out, takes each program's
  sound from the program itself so no virtual cable is needed on Windows 10
  version 2004 or later, and turns all system sound off so nothing reaches
  listeners twice. It reads out where every sound goes, gives step-by-step
  instructions for your layout, plays a test tone only you hear, and says why a
  sound would be heard twice (system sound plus a program, or Windows' Listen to
  this device on for a cable). **Check** now warns about system sound together
  with a program. Callers hearing your soundboard still needs one cable; the
  guide explains it. Asked for by a streamer using TG Drop Deck, Zoom and
  ClubDeck.

- **Where Is the Sound?** (FUX-03, 2026-11-24). Capture > Where Is the Sound?
  (Alt+Shift+A) says once where Studio's players play (the device Windows gives
  Studio), the recording or broadcast, the microphone a recording takes and
  whether Windows lists it as connected, and another QUILL program listening on
  the microphone. **Recording status** now names the microphone and sound card
  behind each sound, and says when one has been disconnected and silence is
  going in until it is back.

- **An unfinished recording is named, and never saved twice** (FUX-05,
  2026-11-28). At launch Studio says once which recording was interrupted, when
  it started and how much was captured, not "1 unfinished recording found". In
  Recover unfinished recordings, Finish, Discard (which asks first) and Skip are
  about that recording by name. A recording already saved that failed its check
  is not saved again as a " (2)" copy.
- **Leaving the Chapter Workbench with Close or Escape keeps your place**
  (FUX-01, 2026-11-24). Only closing the window itself saved where you were;
  the Close button and Escape kept no place, did not update In Progress and
  Resume Last Book, and could leave the book playing after the window had
  gone.
- **Review the AI's chapter titles one by one** (FUX-12, 2026-11-24). In the
  Chapter Workbench, Propose AI titles no longer replaces every title at once.
  The proposals open in Review Proposed Titles, one check box for each chapter
  whose title would change, with its title now and the proposed one. Only the
  checked titles go into the list; nothing is saved until Save, and Restore
  original still undoes them.
- **The Library Window opens, and keeps your place** (FUX-06, 2026-11-23).
  Opening it failed, because the window handed its tree to a method that took
  none. A reload now keeps you on the same copy of a book that shows under both
  a view and its folder, lands you on the next book when yours was removed, and
  leaves the tree alone when a job finishes and nothing changed.

### Before the first book, the home window says how to make one (2026-11-24)

The home window put focus on a static text that cannot take focus, so focus
fell to the status bar and nothing said what to do first. Until you have a
book, a **Getting started** line at the top says "No books yet. Narrate
Documents (Ctrl+Shift+N) reads documents into a book, or Build From
Recordings (Ctrl+Shift+B) makes one from your recordings.", and the window opens with
focus on it. Once you have a book it goes (FUX-09).

### Voice previews stop when you ask (2026-11-24)

- **Preview voice** in the Audio Studio wizard stops on Escape, when you leave
  the wizard and when it closes, instead of playing on.
- **Speech Hub, Preview Selected Voice:** Escape stops a playing preview and
  leaves the window open, closing stops it, and the rate, speed and volume it
  used are put back when the window closes, so Cancel keeps your saved ones.

### The update offer never interrupts a broadcast or a recording (2026-11-24)

The daily update check used to open its window as soon as it came back, even
over a live broadcast, a demonstration recording, a capture or a book that
was playing, and even while QUILL Studio was in the tray. Now it waits until
none of those is running, the first minute after launch has passed, you have
stopped typing and QUILL Studio is the window you are using, and then about
20 seconds more. While it waits, the status bar says once what is waiting;
nothing is spoken. **Help > Check for Updates** opens the waiting update at
once.

QUILL Studio 2.0.0 is the next Studio release after Audio Studio 1.0.0. The previously unpublished 2.2.0 build is renumbered to 2.0.0 for the QUILL Studio rename. Shared-runtime compatibility does not require matching the other apps' version numbers.

This version is built but not yet published: Audio Studio is not offered in the QuillVille menu, and there is no 2.0.0 download page. Everything below is in the build.

### The player says where a chapter move landed (2026-11-23)

- **Previous chapter and Next chapter** say the chapter with its place, "The Long Road, chapter 4 of 24, 12 minutes 40 seconds long." Previous that restarted the chapter you were in used to say nothing, and Previous in the first seconds of the first chapter replayed it; it now says "This is the first chapter."

Testing build: **2.0.0 (build 2)**. Builds since the first have not been published.

### The Library Window opens, with your books in it (2026-11-23)

- **View > Library Window...** (Ctrl+Alt+Y) did not open, because of two
  mistakes in how it was started. It now opens with your books in it.
- F1 on a group or folder there says that Enter opens nothing and that the
  context menu offers New Folder, and Enter there now says it is a group
  rather than "No book selected". F1 on a book whose file has moved says so
  and how to remove it from the library.
- F1 on the Chapter Workbench's chapter list says again that Enter plays the
  chapter. A second help text had replaced the first.
### The actual result, said once (2026-11-23)

- **A run ends with a sentence.** Audio Studio runs used to end on a status line nobody heard. Now you hear what was made and where ("Made audio for 10 documents in Reports."), with skipped and failed documents counted. A book's check is its own sentence after the build, and a cancelled run says how many are kept, how many have no audio yet, and how to make the rest. The translated speech export ends the same way. Both stay in Activity (Shift+F9) with Open Folder; F9 says them again.
- **Saves say the file and its folder**, after the write: the Chapter Workbench, the Tag Editor, Copy Sections, Generate Captions, Save Diagnostics and screenshot reports. Each is kept in Activity with Open Folder. Captions made beside a recording name each file.
- **Help > Activity...** (Shift+F9) and **Help > Repeat Last Result** (F9) are on the Help menu. Before, no menu carried them.
- **A screenshot, a broadcast's saved copy and a checked demonstration** stay in Activity after their sentence or window is gone. A screenshot is still shown, not spoken.

### Narration from Scribe for Documents (2026-11-21)

- **Studio > Narration from Scribe for Documents...** (Alt+Shift+F6) has
  Scribe for Documents read a document aloud, as MP3 audio and a DAISY book.
  Studio writes the book's headings into the MP3 as chapter markers and says
  so in the one result sentence ("with 12 chapter markers"), or says why it
  could not. Open it in the Chapter Workbench from Conversions on This Computer, where
  you edit it, check its loudness and export M4B. It never opens by itself.
- **Studio > Scribe for Documents** holds Conversions on This Computer, Documents in My Scribe
  Account, Scribe Status, Repeat Last Scribe Message and Scribe for
  Documents Options, on Alt+Shift+F7 to F11.

### A setting that cannot be saved is said (2026-11-20)

- A full disk or a locked file no longer passes silently. Book volume and
  mute, the sleep timer, the play queue, the library, listening history,
  Preferences, streaming and demonstration settings, screenshot AI and the
  capture keys now report a failed save once in Activity, with Retry and
  Open Folder. Retry saves what is current, and Studio no longer says
  "Preferences saved" or "Capture hotkeys saved" when the save failed.
- The chapter workbench's nudge step takes effect at once and is no
  longer put back by Studio's next settings save.

### AI menu (2026-11-03)

- **One AI menu, the same in every app** (2026-11-03). The AI menu now reads in four groups, in the same order in every QuillVille app: the ways to ask; what this app's AI does; Which AI Am I Using and Choose Your AI; and **Accounts and Usage**, a submenu holding Use My Own AI Key, Use My ChatGPT Subscription, Usage and the Privacy Agreement (and, where the app has them, Connect or Sign Out and Web Searches Left). Every command keeps its key wherever it now sits.
- **Your own key is not only OpenAI** (2026-11-03). Before you have saved a key, Choose Your AI's own-key row now names every service it can use: OpenAI, Google Gemini, Anthropic Claude, OpenRouter, Ollama Cloud, a service of your own, or Ollama on this computer, which is free and sends nothing. It used to say only OpenAI.

### Phonon voices (2026-11-02)

- **Phonon, a new offline voice for narration** (2026-11-02). This build bundled Gradium's Phonon 31m, its default voice and 37 English voices. New installs now offer the English pack as an optional download. Pick **Phonon (neural, offline)** in the Speech Hub or the narration wizard. It handles numbers, dates and email addresses and supports 0.85 to 1.3 times normal speed. It requires AVX2; on older processors, choose Piper or the system voice. Phonon is free under Apache 2.0 and builds on Pocket TTS and the Mimi codec by Kyutai.

### VS Code Signals sound scheme (2026-11-02)

- **A second sound scheme: VS Code Signals** (2026-11-02). QUILL Studio plays the QUILL family's sound scheme, and there are now two: Ink, still the default, and VS Code Signals, the accessibility signal sounds from Visual Studio Code, used under the MIT licence. Choose in the Sound Scheme window of QUILL or QUILL Lite, or in QUILL's setup wizard, and QUILL Studio plays it from the next time it starts. Anything it has no sound for stays quiet, or is spoken instead.

### Describe a Folder, Describe Again and Save Described Copies (2026-11-01)

These follow the approach of Kelly Ford's Image Description Toolkit, and the prompt styles are his.

- **Describe a Folder** (Ctrl+Shift+F5, AI menu) describes every picture in a folder, one at a time, in the prompt style you choose, and opens all the descriptions in QUILL as one document with a heading per picture. Before anything is sent, one question says how many pictures will go and to whom. Each run stops at a limit you set, 25 to begin with on a plan. Progress is spoken now and then as counts. **Stop Describing the Folder** (Alt+Shift+F5) stops after the picture in hand.
- **It picks up where it stopped.** Each description is kept in its own small file under Studio's data, never in your picture folder, so running the same folder again sends only what isn't described yet.
- **Photo details go along, if you like.** The date, camera and lens are read from the picture on this computer and sent with it, so a description can say when it was taken. The GPS location goes only if you check a box that starts unchecked every time. No place name is ever looked up.
- **Describe Again** (Ctrl+Alt+F5) adds a description in another style, or from another AI chosen first, to the last picture, a folder or one picture of it, and keeps the earlier ones beside it to compare.
- **Save Described Copies** (Ctrl+Alt+F6) writes each description into a copy of its picture, in a folder you choose, so the words travel with the photo. JPEG and PNG get the description; your pictures are never changed.
- **Your own OpenAI or Anthropic Claude key now sees pictures**, as a Gemini key already did, so Describe a Picture and the rest work with it.
- **A described copy keeps the photo's other details.** When a picture already carries XMP details from a photo library, such as a rating, keywords or people's names, Save Described Copies now adds the description to them instead of replacing them. Only a description already there gives way to the new one. This works for JPEG and PNG.
- **Describe a Picture sends the photo details too.** Ctrl+F5 now sends the picture's date, camera and lens, read on this computer, the same as Describe a Folder and Describe Again, and you hear which of them went. The GPS location never goes with Describe a Picture; it goes only from Describe a Folder or Describe Again, and only when you check that box.
- **Recover unfinished recordings moved to Ctrl+Alt+Shift+N.** It shared Ctrl+Alt+Shift+L with Narrate a Document in Another Language, so one of the two never worked from the keyboard. Narrate keeps Ctrl+Alt+Shift+L.

### Recording Pre-flight Check and Narrate a Recording (2026-11-01)

- **Recording Pre-flight Check** (Ctrl+3, AI menu). Press it and Enter, and GitHub Copilot or Codex goes over your set-up and answers with a short checklist in plain words. It reads Record a Demonstration's own check, made fresh, and the Studio Mixer's devices and levels. It may look at one picture of what would be recorded, only with an AI that can see and only after you say yes, and it may open the Studio Mixer for you, also after a yes. Sound and video never leave.
- **Narrate a Recording** (Ctrl+Shift+3, AI menu) writes an accessible narrative of the last recording, or one you choose: what is seen and said, with times, from the captions beside it and from contact sheets of up to 16 frames, each asked about first. You read it in full, then it is saved as Markdown beside the video, never over an existing file, and opened in QUILL.

### Watching for changes (2026-11-01)

- **Start Watching for Changes** (Ctrl+F9) and **Stop Watching for Changes** (Ctrl+Shift+F9), on the AI menu. Studio watches the target you last chose in Capture screen, or the whole screen without Studio in it, and says one sentence when it changes. A small picture is compared on this computer every 4 seconds; changed words are read with OCR on this computer and nothing is sent. The AI in use is asked only when the words don't explain the change, with before and after as one picture, at most once a minute and 30 times a watch, and then the watch stops and says so. Start and Stop are spoken. Closing Studio ends it, and it is off in Safe Mode. The first picture asks the usual picture question, and each question counts in AI Usage.

### Choose Your AI, Ask and Describe a Picture (2026-11-01)

- **One AI choice, the family's.** The AI menu has Choose Your AI (Ctrl+4), Which AI Am I Using (Ctrl+8; twice opens Choose Your AI), Ask (Ctrl+6), AI Usage, Use My Own AI Key and Privacy Agreement, the same rows as the editors. Studio's old question about which AI should read a picture is gone: every picture goes to the AI chosen there. Studio still signs in as QUILL Studio, and an existing sign-in stays in use.
- **Ask about your setup.** Ask sends the last pre-flight check, what it measured, the last recording check, the recording running now and the name of the open book. Never a picture or sound.
- **Describe a Picture** (Ctrl+F5) describes one picture, or one frame of a video at the time you give, fitted to the AI in use. The same picture asked about again sends nothing.
- **Pictures are asked about once per connection.** The first picture on a connection says where pictures go and asks Yes or No, No the default, and asks again when the company changes. Screenshots are still confirmed every time. A connection that cannot see sends nothing and offers the switch.
- **Use My ChatGPT Subscription** moved from the Capture menu to the AI menu and now has a key, Alt+F5.
- **An AI cell** ends the status bar: press Enter on it to open Choose Your AI.

### Live broadcast: a slow link, short gaps and proof of air (2026-10-31)

These lessons come from Tony Gebhard's TG Drop Deck, an MIT-licensed broadcast cart program. Studio's code is its own; the lessons are his.

- **A slow connection no longer stalls the saved copy.** The stream and the saved copy each have their own queue and their own writer, so a slow upload can hold up only the stream. The mix and the saved copy keep going. Up to about 30 seconds of stream is held while listeners fall behind, and Studio says once when they are 5 seconds behind. After that the oldest stream sound is dropped, counted, and said once. Only the stream ever loses sound this way. (BCAST-026)
- **No more tiny gaps from bursty sources.** Each source in the stream fills to 100 ms before it is played, and again after it runs dry, so sound that arrives in small bursts is no longer cut into gaps you hear as a change in pitch. A source that runs ahead is trimmed back to that 100 ms, instead of drifting to 2 seconds late. The status shows short gaps and trims when there are any. (MX-186)
- **The stream keeps time with the microphone.** The mix still runs on a timer, because loopback sound stops arriving when nothing is playing. The timer is now corrected against the sound the microphone actually delivers, so the two clocks no longer drift apart over a long show.
- **"On air" means sound is reaching the server.** Studio says "On air" and "The stream is back on air" only after the server has taken 2 seconds of encoded sound, not as soon as the connection opens. If the server stops taking sound, Studio says so once, and the status shows that you are off air. (BCAST-027)
- **A refused password stops the retries.** If the server refuses the user name or password on any attempt, not only the first, Studio stops trying and gives the reason.

### Sound capture that notices what Windows does not say, with thanks to Tony Gebhard (2026-10-31)

These fixes come from lessons Tony Gebhard published in [TG Drop Deck](https://github.com/tonygeb23/tg-drop-deck), his free, MIT-licensed live-show deck. Two small pieces of its code are adapted here, with his copyright and licence kept in the files and in the third-party notices.

- **A restarted screen reader stays out of "system sound without the screen reader".** Studio checks every second that the left-out screen reader is still running. When it restarts, system sound is muted at once, you hear that it is muted, the moment is marked, and it comes back once the new screen reader is left out too. Before, a restarted NVDA or JAWS was recorded, or heard on a live stream, and nothing said so.
- **A program that quits is noticed.** Windows keeps recording silence from a program that has gone. Studio now checks every two seconds, says that the program quit, marks it, and records it again when it starts. The user guide already promised this; now it is true.
- **A lost sound card comes back.** A whole-sound-card source that is unplugged or changes format is reopened by its Windows identity when it returns, and the message names the card.
- **Microphone channels.** A new Microphone channels choice records input 1, input 2, or both inputs mixed (the default), so a microphone on one input of a two-input interface is no longer only in the left ear. The check says when a source is in one ear only.
- **Timing from the sound, not the wall clock.** Each source is placed by the sound card's own clock against a clock that never jumps. Silence is added only where sound really stopped arriving, not every few minutes because a device's clock runs a little slow. Each source's sample count and drift are written to the check report.
- **Lost audio is said while you record.** Gaps Windows reports, microphone overflows, and stretches of more than half a second with no sound arriving are counted, the first of each is said at once, and every count is in the report.
- **More microphones open.** A microphone that will not open at 48 kHz is opened at 44.1 kHz or its own rate and converted, and one that is busy under WASAPI is tried as the same device under DirectSound, then MME. You are told which was used. A microphone is saved with its Windows identity as well as its name; if only the name matches, Studio says so.
- **One bad device name no longer empties the microphone list,** and every thread that opens a sound stream sets up Windows COM first, which a background check needs while the setup window is open.

### Display scaling, named controls, licensing and packaging (2026-10-27 to 2026-10-31)

- **Shared-runtime licensing.** Installed editions use the QuillVille Runtime,
  which includes PyMuPDF 1.28.2 under AGPL-3.0 through the shared GLOW
  dependency; Studio does not itself expose GLOW. Its exact source, and that
  of every other GPL, LGPL or AGPL part, is published with each release.
  Portable editions leave GLOW, and with it PyMuPDF, out. See Licences and
  Notices.
- **Chapter sound provenance.** The default page-turn-like cue is now generated
  from scratch by QUILL rather than using a recording with unconfirmed origin.
  Custom chapter sounds remain available.
- **Speech packaging.** Studio portable builds now copy only supported speech
  engine folders, rather than all speech data. QUILL no longer distributes
  the legacy DECtalk voice engine, and its files left the repository on
  2026-11-01. A copy you install yourself still works.
- **Shared Windows runtime.** Windows OCR and Media projections move to
  PyWinRT 4.0.3 and the Windows SDK 10.0.28000.2705 line. The Windows Media
  engine releases device references and event handlers on shutdown.
- **Production planning.** The consolidated Studio plan proposes a shared
  Converter round trip and reviewable local or explicitly consented cloud
  transcription. These proposals are not delivered features.
- **Controls that had no label now have a spoken name** (2026-10-30).
  JAWS, NVDA and Narrator used to announce them as a bare role, such as
  "edit" or "list". Now they say what they are: the choices and number boxes in Convert
  Audio, the summary of your choices at the end of the wizard, and the
  translation voice and languages to export in the translated speech export.
- **Sharp text at any display scaling** (2026-10-31). QUILL Studio now handles
  each monitor's scaling itself instead of letting Windows stretch it, so
  text stays sharp at 125, 150 and 200 percent and on monitors with
  different scaling, and windows and list columns keep their proportions.
  Setting the environment variable `QUILL_DPI_UNAWARE` to `1` turns this off,
  for diagnosing a display problem (#1702). User guide: "Text looks blurry, or a window is the wrong size".
- **Pygments in the notices** (2026-10-31). The shared runtime now bundles
  Pygments, which QUILL and QUILL Lite use to read code and web pages for
  spell check, so QUILL Studio's third-party notices list it.

### The new name: QUILL Studio

- Rename the application to **QUILL Studio**, preserving installer and launcher identities, shared data and existing audiobook workflows. Legacy context-help titles and command-line aliases remain supported.

### Screenshots, global hotkeys and AI inspection (2026-10-26)

- **Choose exactly what to capture.** Select a named visible window (listed by title), an individual display, the full desktop across all displays, the active window after a delay, or a rectangle entered as Left, Top, Width and Height in physical pixels. The window list stays short by default by showing top-level task windows (similar to Alt+Tab); enable the advanced "show all windows" option when you need tool windows or helper dialogs, and use the window properties view for process IDs and identifiers. If you only see desktop/display targets, update to a build with this release note: a preview build had a regression that hid named windows. Negative coordinates support displays left of or above the primary display. Refresh the target list without silently substituting a desktop capture for a missing target. Restore minimized windows before selecting them.
- **Delayed, immediate and repeat capture.** Set a 2-to-60-second delay and an absolute output folder, start, and cancel while capture is pending. Immediate commands capture the active window or full desktop. Repeat the last selected target with its chosen folder and delay. Completion is announced without moving focus away from the application being captured.
- **Guided capture without pixel calculations.** Recommend the whole named window; guided regions derive Whole source, Top/Bottom/Left/Right half or Middle quarter from a named source. Read a selectable, announced capture plan explaining exclusions, overlap and review steps. Keep exact coordinates optional under advanced settings, initialize them from the selected portion, reject moved/resized/replaced source windows and keep actions available beside scrolling content. Richer user-guide examples, troubleshooting and a PRD coverage audit distinguish this from still-pending UIA selection, annotations and full screenshot acceptance.
- **Configurable global screenshot hotkeys.** Capture > Capture global hotkeys offers active-window, full-desktop, repeat-last-target and cancellation actions while Studio is in the tray or another application is active. Assign or clear keys in the shared native manager. No global capture key is registered by default. Windows registration conflicts are reported, only successful registrations dispatch, unrelated apps' saved bindings are preserved, keys are released on exit, and Safe Mode leaves global registration inactive.
- **Keyboard discovery.** Every capture action is in the Capture menu and command palette, with app-scoped in-app shortcuts. Capture keeps the established library focus, audiobook journeys, F6 status, preferences and existing menus. New native controls have accessible names and F1 help.
- **Capture the selected window rather than an unrelated desktop.** Named windows use direct window-handle capture. Recheck process identity, display availability/layout and rectangle bounds. A closed, hidden or minimized window, changed identity, disconnected display, invalid rectangle, capture failure or dimension mismatch reports a failure instead of broadening the source. Shared legacy screen capture also rejects invalid target names and handles negative-monitor window rectangles.
- **PNG files and objective evidence.** Save each screenshot with a unique PNG name. Reopen and fully decode the saved bytes; record dimensions, image format, byte count, SHA-256, timestamp, requested target and OS-reported source/bounds/backend metadata. Report uniform pixels as a possible capture problem. Save JSON and readable Markdown verification reports; keep privacy, completeness and visual correctness explicitly unverified. Successful file decoding does not prove that protected or GPU content was captured correctly.
- **Persistent native Screenshot Inspector.** Review the source, hash, objective checks and selectable conversation in one keyboard-operable window. Open the latest screenshot or reopen a saved PNG; recover prior saved observations only when the sidecar's image hash matches. Copy the image to the clipboard, save an updated evidence report or export a text description and conversation.
- **Offline OCR.** Read screenshot text through QUILL's existing local OCR service. Show recognition confidence only when the backend supplies it, and state when it is unavailable. OCR errors are visible and announced; uncertain recognition does not become a verified claim. This slice does not derive keyboard semantics or UIA element positions from pixels.
- **Seven rich screenshot prompt presets.** Orientation and overview; controls and navigation; exact text/errors/tables; framing and capture problems; possible sensitive information; alt text and extended description; and chart/diagram explanation. Also use the existing shared image styles and your saved custom prompts. Edit or extend prompt instructions, ask your own separate question, and add/edit/delete reusable prompts through Manage prompts.
- **Chat about the intended screenshot.** Ask follow-up questions in the same conversation. Each request uses the reviewed image's exact bytes and prior observations, not a fresh capture of whichever application is now active. Hash-check a private temporary snapshot before sending and remove it afterward. Changed files are rejected. Replies arrive asynchronously without closing the chat, questions remain editable while waiting, duplicate sends are guarded, and failures preserve the screenshot and conversation.
- **Configured AI providers.** Screenshot AI uses QUILL's shared AI connection settings, model selection, provider-specific credentials and vision transport: OpenAI, Google Gemini, Anthropic Claude, OpenRouter, Ollama (local or cloud), and compatible custom endpoints. Select the provider and an image-capable model through the shared AI setup. Studio does not require Ollama or maintain a separate provider configuration. Provider/model image support still applies; a text-only model cannot inspect screenshots. Changing the connection pauses previously approved automatic uploads.
- **Explicit AI sharing and Safe Mode.** Manual AI requests identify the effective provider, model and endpoint and ask before transmitting the complete image. There is no automatic redaction. A sensitive-information prompt reviews an image already sent to that provider and cannot certify safe sharing. AI Off and Safe Mode block AI requests while local capture, OCR and file checks remain available. Closing chat cancels unsent work; already sent requests may finish.
- **Optional automatic AI.** Off by default. A separate approval covers future user-triggered Studio screenshots, including full-desktop capture and globally triggered screenshots. Save the chosen automatic prompt and any edited instructions. Bind approval to the effective provider/model/endpoint; pause on connection changes. Recheck permission, cancellation and AI availability before queued uploads. Disable future/unsent automatic work without claiming to recall images already sent. Background results remain associated with their screenshot and are available in its inspector and evidence report.
- **Shared architecture and documented acceptance.** Reuse QUILL's existing OCR, provider transport, credential storage, prompt library, announcements, task manager, hotkey manager and atomic storage. Add target/privacy/grounding tests and an opt-in real Windows test that captures only its own named fixture window and checks expected pixels. This is an implementation milestone, not a published release or a claim of live-model or screen-reader certification.
- **Still pending.** JAWS/NVDA/Narrator/braille acceptance; live-provider, mixed-DPI, installer/portable and resource testing; UIA-element and scrolling/sequence capture; annotation/redaction editing and screenshot comparison; and the later video demonstration with optional sound. None is represented as already delivered by this milestone.

### Lessons from TG Drop Deck, with thanks to Tony Gebhard (2026-10-31)

Tony Gebhard's [TG Drop Deck](https://github.com/tonygeb23/tg-drop-deck), an accessible, open-source (MIT) live audio playout app, writes down the interface bugs it found the hard way. Studio checked itself against those notes and fixed these, with thanks to Tony. No TG Drop Deck code was copied; these are its lessons, written again for Studio.

- **Start and stop are heard whole.** A sentence raised from a menu or the tray icon's menu now waits until the menu has closed and the screen reader has said where focus went, so it is no longer cut off. The status bar shows it at once. Sentences put the state first, such as "Recording started" and "Recording stopped", and none reads out a file path: when a broadcast ends you hear "Broadcast ended. A copy was saved.", and the saved copy's path is in the status bar (UX-013).
- **Moving through a list changes nothing.** The Studio Mixer, the broadcast window's sound list and Record a demonstration's sound sources show the selected row's volume, sound card, level and mute in their controls. Those controls are now written under a guard, so showing a row can never run the handler for a change you make, and arrowing through a list can never mute, move or re-level what it passes. Showing a row in the broadcast window no longer makes a passed check stale either (UX-014).
- **A failing timer is no longer silent.** Every timer in Studio (the status windows' once-a-second refresh, the camera check, the end-of-chapter sleep timer, the voice preview cue and the spoken note) now logs a failure, and the main window shows it in the status bar, instead of stopping without a word. A timer that fails every time it runs is reported once.
- **Every preference has a test that watches it work.** Each of Studio's preferences is now changed by a test that observes the behaviour it controls, and a new preference without one fails the build. All seven were found to be read (UX-015).
- **A camera that is starting is not a fault.** A webcam takes about half a second to send its first picture, and its first pictures are often dark. "Your face left the camera view", and "No face in view" in Check camera framing, now wait until the camera has been sending pictures for a second and a half, counted from the frames actually read, so the start of every recording no longer gives a false alarm (VIDEO-003).

### Lessons from Quick Describe, with thanks to Kelly Ford (2026-10-30)

Kelly Ford's [Quick Describe](https://github.com/TheIdeaPlace/QuickDescribe), a free, open-source app that describes the screen with Windows' own AI, shares what it learned the hard way. Studio adopted these lessons, with thanks to Kelly for the ideas and for giving so much to the community.

- **The Recording status window and magnifiers.** Keeping a window out of a recording can also hide it from a magnifier and from screen sharing. Record a demonstration has a new check box, Let magnifiers and screen sharing see the Recording status window, off by default; the check says when it is on, because the window is then recorded too if it is inside what you record.
- **Ask AI about a video reads more clearly, and guesses less.** Fewer frames are now drawn bigger (4 frames at 960 pixels wide each, 16 at 512), so no sheet is wider than about 2048 pixels and a provider has little reason to shrink it. Frame times are drawn in a larger font, so answers can cite them. The AI is told to quote text only where it can read it clearly, to say when text is too small, and not to describe what happened between frames. Quick Describe found that a picture shrunk until a model accepts it comes back with invented text.
- **A face detector that stops answering is replaced.** Check camera framing starts a fresh detector after a failure, and after three failures in a row says once that framing advice has stopped, instead of going quiet. Quick Describe found that Windows' AI can report itself ready while it has stopped answering.
- **"Automatic screenshot AI is paused" is said once,** not with every screenshot, until automatic AI can run again. A limitation repeated with each result is noise.
- **Your user name leaves diagnostic bundles.** Paths were already cut at the user folder; now the name on its own is replaced too, as a whole word only, so a user called Al does not turn Alt into a placeholder.
- **No garbled text.** A new test fails if any of the app's text, or any app's user guide, has text garbled by a wrong encoding, such as a dash turned into three characters a screen reader reads out one by one.

### Video colour, sync and one stream at a time: lessons from TG Drop Deck, with thanks to Tony Gebhard (2026-10-31)

Tony Gebhard (TG Studios) wrote [TG Drop Deck](https://github.com/tonygeb23/tg-drop-deck), an MIT-licensed recorder, and published what he measured and fixed along the way. These changes follow his lessons; no code was copied.

- **Colours look right in every player (VIDEO-004).** Every H.264 video Studio writes, from Record a demonstration and from Make a YouTube video from a picture and sound, now converts its picture with the BT.709 colour matrix to limited range and says so in the file. Before, the conversion used the older standard and wrote no colour tags, so players guessed, and the picture could look washed out: pure red came out at a brightness of 81 where it should be 63. The camera's picture is converted the same way. The after-check now reads the tags back from the finished file, and a test decodes white, red and blue and checks them against 235, 63 and 32.
- **One stream's failure no longer ends the others (REC-024).** If the screen capture, the camera, or one sound source stops while you record, you hear which one, it is marked, and everything else keeps recording. The result is Needs review and names that stream, for example "Camera stopped early". Before, a screen capture or a full-picture camera that stopped ended the whole recording. A camera that cannot start no longer stops the screen recording either, and when a picture stream wrote nothing at all, the sound from that stretch is kept over a black picture rather than thrown away. Studio stops and saves only when nothing is left recording.
- **A sound source whose clock drifts is stretched to fit (REC-022, the mix half).** When the recording measured that a source's sound card ran fast or slow by more than 20 milliseconds over a stretch, the mix stretches that source to fit the picture, keeping its pitch, and the report has a new Timing section saying which source, by how much and the correction applied. Where no measurement was recorded, nothing changes.
- **Sync is measured from the decoded picture and sound (VERIFY-009).** Studio has a new measurement that finds a white flash and a tone in the decoded file, not in its headers, and reports the offset between them at the start, middle and end, and the drift per minute. A clip whose tone is 40 milliseconds late is read back within a millisecond. The test recording does not show a flash and tone yet, so this is not yet part of the after-check.

### Ask AI about pictures on your ChatGPT plan (2026-10-31)

- **Studio can read pictures on your ChatGPT plan, with no API key.** The Screenshot Inspector's Ask AI, automatic screenshot analysis and Ask AI questions about a video all use the plan once Studio is signed in.
- **Signing in is one step from where you are.** With no AI set up, asking about a picture offers Sign in with your ChatGPT plan instead of stopping with a refusal. Saying yes opens Use My ChatGPT Subscription, the same window QUILL uses. Studio signs in on its own, as QUILL Studio, and never uses the sign-in QUILL or QUILL Lite made; if one of them is signed in, the offer says so, because the browser is then usually one Allow away. The window is also on the Capture menu, for choosing the model or signing out.
- **With a plan and an AI provider, Studio asks which to use** each time, starting on the one you chose last. With only one, it doesn't ask.
- **The approval question names your plan and account,** says the picture goes straight to OpenAI on your account, and says it counts toward your plan's usage with no separate charge.
- **Pictures the plan can't take are converted first.** A picture over 20 MB, wider or taller than 4096 pixels, or not PNG, JPEG, WebP or GIF is scaled and converted before it is sent. Ordinary screenshots and video frame sheets go as they are. A video is still one sheet of 4 to 16 frames, never a stream.
- **When the plan says no, Studio says so and stops.** A used-up plan offers to open ChatGPT's Usage settings; Studio never moves to your API key by itself, so to use another AI you ask again and choose it. A request the plan doesn't take for other apps is explained and not retried. A sign-in OpenAI no longer accepts tells you where to sign in again.
- Making a picture with AI still needs an OpenAI or Gemini API key; ChatGPT plans don't make pictures for other apps. Safe Mode and AI Off block all of this, as before.

### Record a demonstration (2026-10-29)

- **Screen, sound and camera as one checked video.** Capture > Record a demonstration (Ctrl+Alt+Shift+V) records a named window, one display or the full desktop to an MP4 (H.264 and AAC) through the bundled FFmpeg, using desktop duplication where it can reach the display and the GDI grabber otherwise. Frame rate 15 to 60, an optional 1080p or 720p ceiling, the mouse pointer on or off, a spoken countdown, and Studio's own windows kept out of the picture.
- **You choose every sound, and your screen reader stays private.** Sound sources are a list with a state column: the target program's own sound (Windows process loopback), system sound with the screen reader left out by default, the microphone of your choice, screen reader speech (with confirmation), and any other program playing sound. Each has its own level. The microphone and screen reader always start left out, the microphone's on state is never saved, and Studio's own process is never recorded.
- **Screen, camera and sound in any combination.** Two check boxes, Include the screen picture and Include the camera picture, with the Sound sources list: screen only, screen with a camera corner, camera filling the picture, or sound only (M4A, MP3, WAV, FLAC or Opus). A video with no sound source gets a silent soundtrack unless you turn that off. The after-check expects exactly the streams you chose.
- **Keep awake and Do Not Disturb.** On by default while recording; put back exactly as they were when you stop, and after a crash on the next launch.
- **A picture and sound as a YouTube video.** Capture > Make a YouTube video from a picture and sound (Ctrl+Alt+Shift+Y), also offered after a sound-only recording: shape (YouTube, square, vertical or the picture's own size), an optional slow zoom and sound wave, chapters from the recording's markers, and a title and description saved beside the video ready for YouTube's upload page. The sound is used exactly as it is.
- **ASIO sound cards.** Use ASIO sound cards, in Studio > Preferences (after restarting Studio), lists an interface's ASIO inputs as microphones, first and marked "(ASIO)". Off by default.
- **Record a whole sound card.** Add a program's sound also offers "Everything playing on" each sound card, recorded by Windows loopback; the check warns when the screen reader may be on it.
- **Ready for a long recording.** The check also records three seconds at your settings and warns if the computer drops frames, warns on battery (with the charge and time left) and when Windows Update is waiting to restart. The quick test can last from 5 seconds to 10 minutes, as a rehearsal.
- **Captions and a transcript for a recording.** The result window's Make captions and a transcript saves SRT, VTT and a plain transcript beside the file, transcribed on this computer.
- **Ask AI about a video.** Capture > Ask AI questions about a video (Ctrl+Alt+Shift+K): the whole video or a stretch, as labelled frames with the transcript of that stretch, in the Screenshot Inspector's conversation, with its approval and Safe Mode rules.
- **Make a picture with AI.** Capture > New picture with AI (Ctrl+Alt+Shift+J), with OpenAI or Google Gemini: describe it, ask for changes in words, keep every version, and hear an independent description of each from your vision model. Every request is approved first; AI off and Safe Mode refuse it.
- **Broadcast live to Icecast or SHOUTcast.** Capture > Broadcast live (Ctrl+Alt+Shift+G): server and show details, plain-word quality presets with Custom (format, bit rate, stereo or mono, sample rate), loudness, a stream-only list of sounds with their own levels (the screen reader asks first), an optional saved copy, a spoken check and a private connection test. While live: now-playing title, Mute everything public (Ctrl+Alt+Shift+Z), Stop (Ctrl+Alt+Shift+E), automatic reconnect. Passwords stay in Windows Credential Manager.
- **Studio Mixer.** One window (Ctrl+Alt+Shift+M) with a Programs tab (each program's volume, mute and sound card, so a program can move to another card as in Windows Settings) and a Devices tab (default and communications devices, recording level and mute).
- **Camera and face framing.** Add your camera in any corner, or record the camera alone. Check camera framing (Ctrl+Alt+Shift+C) says whether your face is in view and which way to move, and during a recording Studio can say when your face leaves the view and returns. Face detection is Windows' own, on this computer; no frame is saved by the check.
- **One spoken check before you start.** Check takes a trial picture, opens each source, looks for digital silence (a blocked microphone), the microphone lock, the camera, FFmpeg's real capabilities, the folder and its free space, and system-wide keys. Stops block the start; Warns are named. Any change afterwards asks for a new check. A 5-second test records and checks the exact setup.
- **Control from anywhere.** Pause and resume as separate segments, markers, microphone mute, a status line, emergency stop and discard, from the Capture menu, the tray (without restoring Studio) and a focus-safe Recording status window. All join the opt-in system-wide hotkey list; none is assigned by default.
- **Independent check and recovery.** After Stop the finished file is reopened and checked (streams, length, frame count, decoding at start, middle and end, black stretches, each source's level, SHA-256) and reported as Verified, Needs review or Failed in one sentence and in JSON and Markdown reports beside it. Failures during a recording are spoken once and marked. Recordings are written as crash-safe segments in a hidden folder, and Capture > Recover unfinished recordings finishes any that a crash left behind.
- **Still pending.** Window targets record the window's screen area (Windows.Graphics.Capture is not yet used, so a covering window is recorded and movement is not followed); JAWS, NVDA, Narrator and braille acceptance; long-recording audio and video alignment on reference hardware; and a live check of face detection with a person in front of the camera.

### The window, the tray and Preferences

- **Minimize to tray on demand.** **Studio > Minimize to Tray** (Ctrl+Alt+T) sends the window to the tray without closing it.
- **Library window instead of a book-centric home.** The home window stays intentionally quiet; open **View > Library Window...** (Ctrl+Alt+Y) to browse and manage books.
- **Capture is a wizard option.** The Studio Wizard includes a Capture journey so you can start a screenshot run from one place.
- **Preferences close is silent.** Leaving Preferences updates the status line but does not speak "Preferences saved".

### Sound, volume and the sliders

- **Slider Keys: choose which way the arrow keys move a slider** (2026-10-26). **Studio > Preferences...** (Ctrl+,) has a **Slider Keys...** button with two choices. **Up is more**, the default: Up, Page Up and Home raise the volume, Home being the top (100 percent), and Down, Page Down and End lower it, End being 0. Until now Home went to the bottom of the slider, so a full volume read as the bottom of the scale. Or **As Windows sliders**: the trackbar's own keys, where Down, Page Down and End raise it. Right is always more and Left less. It is one choice for every Quill app with a volume slider (QUILL Studio, Quill Radio, QUILL Cast and Quill Media Player), so changing it in one changes it in the others at the next key press. Each key press also tells the screen reader the new value, so it is never read from before the key. Ctrl+Up and Ctrl+Down, the volume keys that work from anywhere in the apps that have them, are not changed.

- **Where Audio Studio's own sounds play, and Alt+Shift+M to turn them off.** The **App Sounds Play On...** button in **Studio > Preferences...** (Ctrl+,) offers System default, None (no sounds), or any sound card or headset by name. After a change one sound plays on the new card, so you hear where it went. If that card is unplugged the sounds play on the system default until it is back, and Audio Studio says so once. **Alt+Shift+M** turns Audio Studio's sounds off and back on where they were, and **Studio > App Sounds** shows a check mark while they are on. Each QUILL app keeps its own choice; "Share these choices with my other Quill apps" keeps them in step. Your screen reader is never moved. Asked for on QUILLVille by Rick Lewis.

### Chapters and books

- **Chapters for any recording** (2026-10-16). **Studio > Find Chapters in a Recording...** (**Ctrl+Shift+R**) picks any MP3, M4A or M4B -- a lecture or a meeting as much as a book -- and opens the Chapter Workbench on it with **Propose chapters from silences** already started. Proposals are titled "Proposed chapter 1, 2...", so a guess is never mistaken for a real title. If the recording has chapters of its own you are asked whether to keep them and add only new boundaries (the default) or replace them, and nothing is replaced silently. Press the button again (it reads **Stop proposing chapters**) to stop a scan; the list stays as it was. A long recording is given time to finish. The guide's "Chapters for a lecture, a meeting or any recording" walks through it.

- **Edit a Book opens again** (2026-10-16). Studio asked the Chapter Workbench to carry its Sleep Timer and Play Queue keys, and the Workbench did not know how, so **Edit a Book...** stopped with an error before the window appeared. It opens, and **Ctrl+Shift+T** and **Ctrl+Shift+Q** now work inside it.

- **Resume Last Book on Launch is Ctrl+Alt+F10** (2026-10-05). It was
  Ctrl+Alt+Shift+R, Quill Radio's system-wide show and hide key, so with
  Radio running the menu key never fired. A set-once preference belongs on
  an F-key past F9 (family rule 9).

### Help and the user guide

- **Help > What's New** (Ctrl+Shift+F1, 2026-10-25) opens this changelog in your browser, the same command every app in the QuillVille family now has.

- **The user guide explains the speech-recognition engines** (2026-10-17). A new section, "Speech recognition: the engines that listen", says which features listen (Generate Captions (Offline), Ctrl+Shift+C, and Propose AI titles), the three engines and why you would choose each (Whisper.cpp, the default, which downloads the first time; the QUILL speech models such as Parakeet and Nemotron, shared with QUILL Transcribe and QUILL Lite; Faster Whisper, which can use a graphics card), how to download a model with Manage Speech Models (Ctrl+Shift+M) or Download Optional Components (Ctrl+Alt+Shift+D), and a worked captions example. Vosk is no longer offered for speech recognition.

- **The user guide now teaches the menus as they are** (2026-10-16). Its keyboard reference said Alt+V opens the Voices menu. Alt+V opens the **View** menu (Show Status Bar); the Voices menu is **Alt+I**, the underlined letter in "Voices". For example, to open the Speech Hub from the keyboard, press Alt+I and then H. The reference now lists both. The guide and this changelog also wrote **App Sounds Play On...** as if it were a submenu of Preferences; it is a button inside the Preferences window, so open **Studio > Preferences...** (Ctrl+,) and Tab to it. No menu changed.

### Downloads, installing and updating

- **Two downloads, nothing else** (2026-10-11). QUILL Audio Studio now comes as the
  installer and the portable zip. The small Lite installer and the Companion
  zip are gone. If you used the Lite installer, take the installer; if you
  used the Companion zip, take the portable zip. Check for Updates already
  offers the right one.

- **Every release build checks its version against what is published** (2026-10-15). The shared QuillVille runtime carries every app's version number, so a build of one app could make another report a version nobody can download yet, and Check for Updates would then never offer the real one. QUILL Audio Studio's release builds now run the same check Quill Radio, QUILL Lite, QUILL Cast and Quill Weather already did, and a build of every app at once checks them all again instead of stopping at an app it did not know.

- **FFmpeg's licence, checked on every build.** FFmpeg's licence (the GNU General Public License, version 3) and the note on where to get its source were already in the `tools\ffmpeg` folder beside FFmpeg. The build and the installer now stop if either is ever missing, so a release cannot ship FFmpeg without them.

### Also added in 2.0.0

- **Parakeet 3 in the transcription engine chooser.** The shared speech stack
  gained NVIDIA's Parakeet 3 (25 languages, automatic language detection,
  CPU-only, ~650 MB, downloaded SHA-verified from QUILL's own mirror), and
  Audio Studio's offline transcription sees it wherever engines are offered.
  Unlike Whisper-family engines it cannot invent text from silence — a
  transducer only emits words it actually heard — which matters for exactly
  the long, pause-heavy recordings a studio transcribes. Every model row in
  the manager now states its capabilities in plain language ("detects the
  spoken language; never invents text from silence") *before* you download,
  and a silence pre-pass trims quiet lead-ins and tails from captured audio in
  the shared dictation flow. Full story: QUILL's changelog, "Dictation stops
  making things up".

- **QUILL Audio Studio has its own icon.** It used to ship a byte-identical copy of Quill Radio's broadcast-wave icon, carried over when the standalone shell was scaffolded, so two products wore one face in the taskbar, in Alt+Tab and in the tray. Audio Studio's icon is now a three-bar waveform on a slate tile -- the same rounded shape and amber accent as the rest of the QuillVille family, with its own silhouette and its own colour. The waveform was re-cut once before shipping: at 16x16 five bars merged into a solid slab, so there are three, with real gaps between them, which is what makes a waveform read as bars rather than as a block.

- **The QuillVille Runtime -- install Python once, and every Quill app starts instantly.** Every QuillVille app (QUILL, Quill Radio, Quill Weather, and QUILL Audio Studio) now shares one Python runtime, the QuillVille Runtime, installed once per user and reused by all of them. Install it a single time and every app you add afterward launches immediately. The runtime is reference-counted: it is removed only when the last app that needs it is uninstalled. Alongside the existing full portable and full installer builds, two new lightweight editions arrive that ride the shared runtime:
  - **Companion edition** (`QUILL-Audio-Studio-Companion-<version>.zip`, about 2 to 3 MB) -- just the app and its docs. The first time you launch it, if the QuillVille Runtime is not already installed, it offers to download and install it (about 230 MB, once) with a fully accessible progress bar; after that, this app and every other QuillVille app start instantly.
  - **Thin installer** (the `-Lite` setup) -- a tiny installer that downloads the shared runtime only if it is not already present, then installs the app.
  - The **full portable** edition is named `QUILL-Audio-Studio-Portable-Lean-<version>.zip`: it runs from a USB stick and bundles Python and offline speech engines. Earlier builds included DECtalk; new staging excludes it as noted above. The **full installer** (`QUILL-Audio-Studio-Setup-Shared-<version>.exe`) installs the shared runtime, if it is not already present, plus the app.
- **Accessible runtime downloads.** Whenever the QuillVille Runtime is downloaded -- by an installer or by an app's own first launch -- it shows a fully accessible progress bar that works with NVDA, JAWS, and Narrator, announcing progress as a percentage.
- **Update in one click -- Audio Studio installs it and restarts itself.** When an update is available, choose Download, then **Install and restart now**: Audio Studio applies the update (extracting the new portable files over your folder, or running the installer silently) and relaunches automatically, keeping all your settings and data. No more closing the app, unzipping, and swapping folders by hand. Shared across every Quill app.
- **A status bar you can read, and a running job you can follow from the tray.** The status bar is now arrow-navigable: press **F6** to move focus into it, Left and Right to move between cells, Enter to act on one, Escape or a second F6 to leave. Its cells are Activity, Progress, Sleep timer, Your books, and Time, so "what is going on right now" is always one key away instead of something you have to guess at. The Progress cell carries a live narration or build run -- percentage, files, and the current step -- and the same text is written to the system-tray tooltip, so a long run stays reviewable with the window minimized. **View > Show Status Bar** turns it on or off, and the choice is remembered.
- **Convert Audio, right in the Studio.** **Voices > Convert Audio...** builds a queue of files and folders and converts them between formats -- MP3, M4A/M4B, Opus, Ogg, FLAC, WAV, AAC and more -- pulling the audio track out of video files (MP4, MKV, MOV, WebM and the rest) along the way. It uses the ffmpeg the Studio already bundles, so nothing new to install, nothing leaves your machine, and it works in Safe Mode. Ten presets cover the usual jobs (Just convert, MP3 at three bitrates, Podcast, Audiobook M4B, Voice memo, Web voice Opus, Archival FLAC, and Hearing-aid mono); the queue only ever offers formats your ffmpeg can actually encode, so a batch cannot die half way for a missing encoder; conversion runs off the UI thread with several workers, a real Cancel, and a spoken summary that **names the files that failed** instead of quietly claiming success.
- **Advanced processing for a conversion.** The converter's Advanced panel adds loudness normalization (Audiobook/ACX at -20 LUFS or Podcast/streaming at -16 LUFS), gain, a high-pass filter, silence trimming, pitch-preserving tempo, a compressor, a night-mode leveler, fade in and fade out, and a safety limiter. Everything is off or neutral by default, so a plain conversion stays a plain conversion.
- **Convert from a link.** **Voices > Convert from URL...** takes a YouTube link (and the many other sites yt-dlp supports), downloads the audio, and drops it straight into the converter. The downloader is never bundled: it installs on demand after a one-time consent and rights notice. Unavailable in Safe Mode.
- **Announcements now reach your braille display.** Reported by a braille user: messages the Studio speaks never appeared in braille. The diagnosis was blunter than the report -- nothing had ever been sent to a braille display at all. Braille is now routed at the same point as speech, so every message is covered at once. Three rules govern it: braille never costs speech (an unplugged display, a reader that rejects the call, a bridge without the capability all degrade to "spoke but did not braille", never to silence); nothing is truncated, because clipping would drop the end of the very thing you asked for; and an identical message inside two seconds does not steal the display twice, since a flash message replaces whatever is under your fingers. A burst of different messages no longer flickers past faster than cell one can be read -- the first message of a quiet period writes instantly, and anything landing within the next 150 milliseconds settles to the newest rather than each shoving the last aside, with errors exempt and always written through at once.
- **Every announcement channel in one place.** Speech, braille, sound, and the status line are now delivered by one shared announcement service, the same one QUILL uses, so a message the Studio makes reaches every channel you rely on instead of only the ones that happened to be wired. Announcements are also recorded, so a message that passed while you were reading something else is not simply gone. New shared accessibility settings control the braille style (the full spoken string, or the compact position-first form), how long an identical braille message is held back, whether an error sticks on the display instead of flashing past, whether the companion apps play sound cues, whether a cue stands in for speech while Quiet Mode is on, and which severities interrupt speech. They live in the store the Studio shares with QUILL, so setting them in QUILL's Preferences applies here too.

### Also changed in 2.0.0

- **Fewer antivirus false positives.** The app's launcher is now a genuine, tiny native program, and the bundled Python is the official unmodified build. Earlier versions used a renamed and modified copy of Python's `pythonw.exe` as the launcher, which some antivirus tools flagged as a false positive. That pattern is completely gone, so the Quill apps are far less likely to be flagged.
- **Audio Studio is now built straight from QUILL's own source.** The app used to be assembled from a copy of QUILL's audio code kept in a separate repository and re-synced by hand. It is now built directly from the QUILL package, so the Studio and QUILL's built-in Audio Studio can never drift apart and a fix upstream is in the next Studio build with nothing to copy across. Nothing changes for you except that the two stay in step.
- **Updates come from one place, per app.** **Help > Check for Updates...** now looks at the shared QUILL project releases and picks out Audio Studio's own download for the flavor you run, so each Quill app updates on its own schedule without needing a repository of its own. An update to Quill Radio is never mistaken for an update to the Studio.
- **Piper voices download from the project's own mirror.** All 39 Piper voices are now served from the project's signed component mirror rather than a third-party model host, so voice downloads no longer depend on an outside service being up or reachable from your network.
- **Shared components are counted, not guessed.** Audio Studio declares the components it needs (ffmpeg) when it starts, and the shared store keeps a count per component, so uninstalling one Quill app can never take away something another app still needs.
- **A smaller download.** The build now leaves out the large libraries the Studio never loads, so the installer and the portable zip are meaningfully lighter without giving anything up.
- **A choice at install time.** The installer offers Full, Compact (program only, no bundled documentation), and Custom setups; the shared runtime and the app itself are always installed, and only the packaged documentation is optional.

### Fixed in 2.0.0

- **Alt+B opens the Book Tools menu again** (2026-10-17). The main window's **Build From Recordings...** button also claimed Alt+B, and when a button and a top-level menu share a letter Windows presses the button, so Alt+B started a new book instead of opening Book Tools. The button is now **Build From &Recordings...**, Alt+R, and Alt+B opens Book Tools. For example, from the books list press Alt+B, then Down, to walk the Book Tools menu, or Alt+R to start the Build From Recordings journey; Studio > Build From Recordings... (Ctrl+Shift+B) is unchanged. A new test builds the real main window and fails if any control takes a menu's letter.
- **Up is more on every slider.** The player's Position and Volume sliders
  answered Up with less, because a Windows slider on its own treats Up as
  "towards the start", the left end. A Quill Radio listener reported the
  volume slider as backwards, and the fix is family-wide: Up and Page Up now
  raise every slider in every QuillVille app and Down and Page Down lower it;
  Left, Right, Home and End are unchanged (`quill/ui/slider_keys.py`, 2026-09-28,
  with a gate that fails the build for a new slider without it). Since 2026-10-26 Home and End follow Up and Down as well, and the direction is the family's Slider Keys choice (see Sound, volume and the sliders above).
- **Kokoro narration no longer stops mid-run on a portable copy.** A long, dense passage could overrun the neural model's input window; the Studio then fell back to a heavyweight code path that a portable copy does not carry, and reported "Kokoro voices need one more component" for a component you had already installed -- 29 chapters into a run. The Studio now re-splits that one passage at safe boundaries and carries on, so a portable narration completes; the per-passage size limit is capped below the model's window everywhere it is used, including translated editions; and when a passage genuinely cannot be synthesized the message names the real cause and where to find the report instead of pointing at a download you do not need.
- **A conversion's progress reaches the tray.** Converter progress is reported through the same channel as a narration run, so it appears in the status bar's Progress cell and the tray tooltip rather than only inside the dialog.

## [1.0.0] - 2026-07-18

First release: the QUILL editor's Audio Studio as a self-contained standalone app for Windows and macOS, screen-reader-first throughout.

### Added

- Standalone app frame (`quillas.apps.studio`): home window with the three journey buttons and a "Your books" library, menu bar, status bar with spoken 25/50/75 percent run milestones, system tray (Open Studio Wizard, Resume last book), Ctrl+Shift+P command palette, and in-app update checks against this repo's GitHub releases.
- The Audio Studio wizard with three journeys: Narrate Documents (source/filters, engine + voice with previews, round-robin rotation, voice casting rules, translated editions, chapter shaping with title preview, output and diagnostics, book details with Open Library / MusicBrainz lookup, plain-sentence summary), Build From Recordings (folder of audio to one chaptered master, library mode, silence trimming, pre-build chapter review), and Edit a Book.
- The Chapter Workbench: chapter-aware player (mpv engine with wx.media fallback, resume positions, pitch-preserved speed, "Where am I?"), split at playhead, set start to playhead, merge, rename, restore, silence-based chapter proposals, AI-proposed chapter titles (local transcription, text-only to the configured AI, reviewable), ACX check, chapter list import/export in five formats, split into per-chapter files, in-place MP3 saves and lossless M4B Save As.
- The listening layer: the home-window "Your books" library is a tree (Favorites, In Progress, Recently Played, Inbox, plus your own folders) that populates as you open books, with a keyboard-complete context menu (Open, Reveal in Folder, Favorite, Move to Folder, New Folder, Remove) built on `quillas/ui/audio_studio/library_tree.py` over `quillas/core/audio_studio/library.py`; Resume on launch (Studio menu, opt-in) that reopens the most recently played book at its saved position, silently skipping if the file is gone; a Recently Played submenu (Studio menu); media keys while a Workbench is open (Play/Pause, Stop, Next chapter, Previous chapter route to the active player, unregistered on exit); per-book volume and mute (each book remembers its own level and mute state, Ctrl+M toggles mute); a Sleep Timer (Book Tools menu) that stops playback after N minutes or at the end of the current chapter, with a cancellable watcher; and a Play Queue (Book Tools menu) that auto-advances to the next book when the current one finishes and the Workbench is closed. `open_book_in_workbench` threads optional host callbacks (`on_player_ready`, `on_finished`, `on_volume`, `on_mute`, `on_closed`) to the player so the shell drives media keys, per-book prefs, history, and queue auto-advance.
- Voice engines: Windows SAPI 5, Piper, Kokoro, eSpeak-NG and macOS say; ElevenLabs (installs on demand) and OpenAI/Gemini/ElevenLabs cloud voices with user-supplied keys. DECtalk was formerly offered as a download; it now requires a separate installation as noted above. Speech Hub, Manage Speech Models, Pronunciation Dictionaries, Download Optional Components (with Test/Remove), and Get FFmpeg in the Voices menu. A "Generating preview, please wait" spoken cue for slow live previews (on by default).
- AI menu with the Set Up AI wizard (cloud provider with your own key, or local via Ollama) powering AI chapter titles, translated editions, and cloud narration voices.
- Book Tools menu: Publish a Finished Book (local RSS feed, folder show feed with accessible show notes, SFTP upload with Credential Manager storage, Auphonic mastering), Make a Podcast Feed From a Folder, ACX Compliance Check with plain-language recommendations, plus Sleep Timer, Play Queue, and Mute Playback.
- `.quilljob` job files: save an exact run from the summary page; re-run it from Studio > Open Job File or the wizard's first page.
- Preferences (Ctrl+Comma): automatic update checks, Alt+F4-to-tray (opt-in), spoken run milestones, and the close-window policy (Ask when work is running / Exit / Minimize to Tray), stored app-locally so shared QUILL settings stay untouched.
- Save-a-diagnostics-bundle offer after a component-install failure: a redacted zip support can read.
- Safe Mode (`QUILL_SAFE_MODE=1` or `--safe-mode`): disables AI, publishing, and component downloads.
- Shared data store with QUILL, Quill Radio, and QUILL Cast (`%APPDATA%\Quill`), with full portable mode via a `data` folder next to the exe containing a `storage-mode.json` marker (`{"mode": "portable"}`).
- Packaging: PyInstaller onedir build (`quill-audio-studio.spec`, `launcher.py`), Inno Setup installer (`installer/quill-audio-studio.iss`), portable zip, bundled ffmpeg and mpv; vendoring tooling (`scripts/vendor_from_quill.py`, `scripts/vendor_tests.py`) to re-sync from the QUILL monorepo; vendored unit test suite.

## In development

Studio opens supplied stills, selected Picture Maker versions and chosen video frames in Screenshot Inspector. Reviewed alt text is kept per picture in the session. Temporary desktop captures can be kept, retaken or discarded.

In the development build, **Revise this copy** opens a separate approval for an image-guided edit. Choose a source in Versions, type instructions and Tab to Revise this copy. The response becomes a new version. Windows screen-reader verification remains pending.
