# QUILL Studio User Guide

Version 2.0.0

## Upcoming Preferences Search

Preferences gains **Find a setting** in the next maintenance update. Type a
term from a setting's label or help, press Down for matching settings, then Enter
to focus one. Control+F returns to search; Escape clears a search before closing.
Search navigates only: OK still saves, Cancel still cancels, and values are not
indexed. Disabled settings stay disabled.

(QUILL Studio 2.0.0 follows Audio Studio 1.0.0. The previously unpublished 2.2.0 build is renumbered for this release.)

QUILL Studio is audiobook and audio production the way a screen reader user would design it: a small home window with a menu bar, a wizard that asks one question at a time and announces every step, a chapter editor you drive entirely by ear, and spoken progress for every long run. It runs the exact same Audio Studio code that ships inside the QUILL editor and shares QUILL's data store, so a voice you configure here reads aloud in QUILL too, and nothing you set up is ever stranded.

Three journeys cover the whole workshop:

- **Narrate Documents** - point at a folder of Word, Markdown, HTML, or text files and get speech audio, or one chaptered audiobook.
- **Build From Recordings** - point at a folder of audio you already recorded and get one chaptered master, each file a chapter.
- **Edit a Book** - open any finished MP3 or M4B in the Chapter Workbench: listen, fix chapters by ear, edit tags, run the ACX check, publish.

## Installing and running

### The QuillVille Runtime: install Python once, use it everywhere

Every QuillVille app - QUILL, Quill Radio, Quill Weather, and QUILL Studio - now shares one Python runtime, called the **QuillVille Runtime**. It is installed once per user and reused by all of them. Install it a single time (with any Quill app), and every app you add afterward launches instantly, because the shared runtime is already there.

The runtime is reference-counted: it is removed only when the last app that needs it is uninstalled, so removing one app never leaves the others unable to start.

The Studio comes as two downloads. Pick the one that fits how you work:

- **Installer** (`QUILL-Audio-Studio-Setup-Shared-<version>.exe`) - installs the shared runtime, if it is not already present, plus the app. See "The installer" below.
- **Portable** (`QUILL-Audio-Studio-Portable-Lean-<version>.zip`, about 675 MB) - fully self-contained. It runs from a USB stick with no installation and no internet, carrying a genuine, unmodified copy of Python plus bundled offline speech and text-to-speech engines (whisper.cpp, eSpeak-NG, Piper, and neural Kokoro). DECtalk is not distributed with QUILL.

Earlier test builds also came as a small "Lite" installer and a "Companion" zip. Those are gone. If you have one, take the installer in place of the Lite installer, or the portable zip in place of the Companion zip. Help > Check for Updates offers the right one for you.

### The installer

Run the installer (`QUILL-Audio-Studio-Setup-Shared-<version>.exe`). It makes sure the shared QuillVille Runtime is present (installing it only if it is not) and then installs the Studio to its own folder with a Start Menu group (including a User Guide shortcut) and an uninstaller. Your data lives in the shared Quill store in your Windows profile (`%APPDATA%\Quill`), the same store QUILL, Quill Radio, and QUILL Cast use. Uninstalling never deletes that shared data, and never removes the shared runtime while another Quill app still needs it.

Setup offers **Create a desktop icon**; it starts unchecked, and an update keeps whatever you chose last time. The last page has **Launch QUILL Studio now**, already checked, so QUILL Studio opens when you choose **Finish**.

Windows SmartScreen may warn on first run because this release is not code-signed; choose "More info" then "Run anyway".

### The portable zip

Extract the full portable zip (`QUILL-Audio-Studio-Portable-Lean-<version>.zip`) anywhere - even a USB stick - and run `QuillAudioStudio\QuillAudioStudio.exe`. This edition needs no runtime download: it bundles its own genuine, unmodified copy of Python and the offline speech engines, so it runs with no installation and no internet. The portable switch is a `data` folder next to the exe that contains a `storage-mode.json` marker file holding `{"mode": "portable"}`. When that folder and marker are present, all settings, voices, downloaded engines, and your book list live inside the app folder, so the whole studio travels with you. The portable zip ships this marker already in place; the installed copy ships no `data` folder and uses the shared `%APPDATA%\Quill` store instead.

Both packaged flavors bundle ffmpeg and the mpv player engine in a `tools` folder next to the exe, so audiobook building and high-fidelity playback work out of the box.

### Downloading the QuillVille Runtime

The installer and the portable zip both carry everything the Studio needs, so you should never see this. If the shared runtime has gone missing from an installed copy - removed by hand, say - the Studio offers to download it again, about 230 MB, one time. This download always shows a **fully accessible progress bar** that works with NVDA, JAWS, and Narrator, whether the download was triggered by the installer or by the app's own first launch. Progress is announced as a percentage, so you always know how far along it is and never face a silent wait. Once the runtime is installed, this app and every other QuillVille app start instantly, and you are never asked to download it again unless every Quill app has been removed.

### A note on antivirus

The Studio's launcher is now a genuine, tiny native program, and the bundled Python is the official unmodified build. Earlier versions used a renamed and modified copy of Python's `pythonw.exe` as the launcher, which some antivirus tools flagged as a false positive. That pattern is completely gone, so the Quill apps are far less likely to be flagged. If an antivirus tool ever does flag a Quill app, it is a false positive; the downloads come from the project's official releases.

## The home window

The Studio opens as a plain window with a menu bar. Most work happens in modal
surfaces (the Studio Wizard, the Chapter Workbench, and focused dialogs),
which you launch from the menus. The home window stays intentionally quiet
so your books are not front-and-center unless you choose to open one.

From top to bottom:

- **Getting started** (read-only text, only until you have a book): "No books yet. Narrate Documents (Ctrl+Shift+N) reads documents into a book, or Build From Recordings (Ctrl+Shift+B) makes one from your recordings." While it is there, the window opens with focus on it. Both run on this computer with the voices Windows already has.
- **Studio activity** (read-only text): what the Studio is doing right now — "Ready", or live progress during a run.
- **Status bar** (optional): an arrow-navigable summary you can reach with **F6**.

Start points:

- **Studio > Open Studio Wizard...** (Ctrl+N) to narrate documents, build from recordings, edit a book, or start a screenshot capture.
- **Capture** menu for screenshots, inspector, and global hotkeys (AI is not required).

### The status bar

The status bar reads "Ready - use the menu bar to begin" when idle. During a long run it carries per-file progress, and by default the Studio also speaks the 25, 50, and 75 percent milestones so you can follow an overnight narration from another window (turn this off in Preferences).

You can read the bar rather than wait for it to speak. Press **F6** to move focus into it, then **Left** and **Right** to move between its cells:

- **Activity** - what the Studio is doing right now.
- **Progress** shows a narration or build and any background download. Enter opens the shared Progress window during a download. At other times it reads the details of your Studio run.
- **Sleep timer** - the timer's state, when one is set.
- **Your books** - how many books are in your library (informational; the home window does not show a book list by default).
- **Time** - the current time.
- **AI** - which AI Studio uses, for example "AI: ChatGPT plan". Press Enter to open Choose Your AI.

Press **Enter** to act on the cell you are on, use the context menu (Application key, or Shift+F10) for what that cell offers, and press **Escape** or F6 again to leave the bar and return to the window. **View > Show Status Bar** hides or shows it, and the Studio remembers your choice.

The Progress text is also written into the system-tray tooltip, so a long run is still reviewable when the window is minimized to the tray.

### The library window

The home window does not show your books by default. Open **View > Library Window...** (Ctrl+Alt+Y) to browse your library in a dedicated window.

The library fills in as you work: every book you open in the Chapter Workbench joins it, and you can shape it yourself with Favorites and folders. Books are grouped into four built-in collections and any folders you create:

- **Favorites** - books you have marked as a favorite.
- **In Progress** - books with a saved listening position you have not finished.
- **Recently Played** - the books you have opened most recently.
- **Inbox** - everything else.

In the Library Window, expand and collapse the groups with Left and Right. Press **Enter** on a book to open it in the Chapter Workbench. On a book, the context menu (Application key, or Shift+F10) has **Open in Chapter Workbench**, **Edit Tags Only**, **Reveal in Folder**, **Add to Favorites** (or **Remove from Favorites**), **Move to Folder**, **New Folder**, and **Remove from Library**. On a group or a folder it has **New Folder**. F1 on a group or folder says that Enter opens nothing there, and F1 on a book whose file has moved says so and how to remove it. **Reveal in Folder** opens your operating system's file manager (Windows File Explorer, or the macOS Finder) with the book file selected, so you can find it on disk. **Remove from Library** (or Delete) asks first, then takes the book out of your library but never touches the file on disk, and says so. The tree remembers which book you had selected when the library reloads.
In the Library Window, expand and collapse the groups with Left and Right. Press **Enter** on a book to open it in the Chapter Workbench. The context menu (Application key, or Shift+F10) is keyboard-complete on both books and folders: **Open**, **Reveal in Folder**, **Favorite** (toggle), **Move to Folder**, **New Folder**, and **Remove**. **Reveal in Folder** opens your operating system's file manager (Windows File Explorer, or the macOS Finder) with the book file selected, so you can find it on disk. **Remove** takes the book out of your library but never touches the file on disk, and says so. The tree remembers which book you had selected when the library reloads: the same copy of it, when a book shows both under a view such as Favorites and under its folder. If that book has gone, you land on the one after it, not the top of the tree. When a narration or another job finishes and nothing in the library changed, the tree is left alone, so your screen reader does not read your row again.

## The Studio wizard

**Studio > Open Studio Wizard...** (Ctrl+N) opens the wizard. Its first page asks the one question that matters - what would you like to make? - and the following steps adapt to your answer. The wizard remembers which journey you used last and pre-selects it.

Wizard mechanics, the same on every page:

- Every page change is announced: "Step 2 of 7: What should I read?".
- **Back** and **Next** move between steps. Each page validates before you leave it, with a plain-language message if something is missing.
- **Skip to summary** fast-forwards past pages that are already complete - a repeat run with saved settings is a few keystrokes. If a page objects, the wizard stops there and tells you why.
- **Start** on the summary page begins the run. In the Edit journey the button reads **Open in Workbench** instead.
- **Load a job file...** on the first page re-opens the wizard pre-filled from a saved `.quilljob` (see "Job files").

The menu items **Narrate Documents...**, **Build From Recordings...**, and **Edit a Book...** are shortcuts into the same wizard (Edit a Book goes straight to a file picker and then the Workbench).

## Journey 1: Narrate Documents

Seven steps: Start, What should I read?, Who should read it?, How should chapters work?, Output and diagnostics, Tell me about the book, Review and start.

### What should I read?

- **Source folder** - a combo box seeded with your recent source folders, plus a **Browse...** button. **Include subfolders** widens discovery.
- **File types to include** - Word (`.docx`), Markdown (`.md`), HTML (`.html`, `.htm`), plain text (`.txt`). Check any combination.
- **Include / Exclude files matching** - optional glob filters, semicolon- or comma-separated.
- **Skip files larger than (MB)** - a size cap so one accidental 400 MB export cannot hijack a run (0 = no limit).
- **Count documents** - counts the matching files and their words off-thread and announces the settled number: "12 document(s) found, about 84,000 words." The count also refreshes automatically when you browse to a folder or arrive on the page.

### Who should read it?

- **Engine** - Windows (SAPI 5), DECtalk, Piper (neural, offline), Kokoro (neural, offline), Phonon (neural, offline), eSpeak-NG (many languages); on a Mac, the macOS system voice as well. An engine that is not installed yet is labeled "(not installed)" - see "Voices" below. DECtalk must be installed separately.
- **Voice** and **Preview voice** - hear the chosen voice before committing. Previews play a bundled sample when one ships, or synthesize live with the real engine when it is installed. Escape, leaving the wizard or closing it stops a preview, so it never plays on over what comes next.
- **Rate (WPM)** and **Kokoro speed** - pace controls. Phonon uses the speed control too, from 0.85 to 1.3.
- **Round-robin voices** (optional) - build an ordered rotation; article 1 gets voice 1, article 2 voice 2, wrapping around. **Add voice**, **Move Up**, **Move Down**, **Remove**. The rotation uses voices of the selected engine; switching engines clears it.
- **Voice casting** (optional) - explicit assignment layered over the rotation. Add a rule: a pattern plus the voice that should read every matching chapter. Patterns match the heading title as a glob (`Chapter *`, `*interview*`) or a section number (`#1` for the opener). The first matching rule wins; unmatched chapters fall through to the rotation or the single voice. This is how dialogue-heavy fiction gets cast deliberately.
- **Also export in other languages (translated)** - add language + voice pairs to produce translated editions alongside the original. Voices are offered local-first (eSpeak, installed system voices), then the premium multilingual cloud voices (OpenAI, Gemini, ElevenLabs), which need the matching provider API key at run time. Choose **Translate with**: your configured AI provider (cloud) or LibreTranslate (local).

### How should chapters work?

- **Chapter mode** - one single chaptered file, or a separate file per article.
- **Chapters start at heading level** - every heading, level 1 only, levels 1-2, or levels 1-3; deeper headings fold into the chapter above. **Preview chapter titles** lists the first twenty titles this choice would carve from your actual documents, so you can tune the level before synthesizing anything.
- **Speak each heading aloud**, **Combine empty headings into the next article** (a "Part One" heading with no body joins the next chapter's title instead of becoming an empty chapter).
- **Play a transition sounder between headings** with its own volume, plus configurable pauses between articles and sentences and an anti-clipping trailing pad per section.

### Output and diagnostics

- **Output format** - MP3 (with chapter markers), M4B audiobook (native chapters), or WAV. MP3 lands next to the document it came from; WAV, which produces much larger files, goes into an **Audio Output** subfolder beside the document instead, and a recursive run through nested folders gives each subfolder its own.
- **If an audio file already exists** - Skip (a cheap resume), Overwrite, or Rename (keep both).
- **Normalize loudness to audiobook (ACX) level** - re-level every file to audiobook loudness.
- **Reuse unchanged audio from the last run** (on by default) - the incremental rebuild. The Studio fingerprints each document's text plus every audio-shaping setting; on a re-run, only what changed is re-synthesized. Draft with a fast voice, then swap in your best voice for the final pass and everything rebuilds automatically.
- **Dry run** - write a preview text file of exactly what would be spoken, without synthesizing. Proofread before paying for slow synthesis.
- **Save the text sent to speech** - one sidecar per document.
- **Audition** - convert only the first document, so you can judge voice, pace, and mastering in minutes before an overnight run.
- **Temporary files folder** - blank uses the system temp.

### Tell me about the book

- **Assemble the results into one audiobook** - optional in this journey (leave it off for plain speech-audio files).
- **Book title, Author, Narrator, Genre, Year** - the tags that travel with the book in every player.
- **Look up book details...** - type the title and the Studio searches Open Library and MusicBrainz (free public catalogs; it asks before the first contact, and only the title and author you typed are sent). The match you pick fills author, genre, and year, and if it has a cover image you are offered a `cover.jpg` download next to your audio.
- **Cover image** - auto-detected from the folder, or browse to one.
- **Book format** - M4B (native chapters) or MP3 (chapter markers).
- **Normalize the book to ACX (Audible) loudness**, **fade in / fade out** per chapter, and **book tempo** (pitch-preserving).
- **Add spoken opening and closing credits** - the book introduces itself ("Title. Written by... Narrated by...") in the run's own voice.
- **Review chapters before building** - pause after synthesis to rename, reorder, or merge chapters before the master is assembled.
- **Save the book as** - blank saves next to the sources.

### Review and start

The summary reads every choice back in plain sentences; press **Back** to change any of it. **Save a job file...** pins this exact run to a portable `.quilljob` (see "Job files"). Press **Start** and the run begins in the background: per-file progress in the status bar, spoken milestones at 25, 50, and 75 percent, and the finished book lands in Your books. **Cancel** (or Escape) stops a run cleanly - the file being synthesized right now finishes first, so you are never left with a half-written audio file, and nothing new is started after it. The diagnostics log records the same chunk-by-chunk detail the progress dialog shows, so reading the log after a run tells you as much as watching it did.

When the run ends, the Studio says once what it made and where, for example "Made audio for 10 documents in Reports." Anything skipped or failed is counted, and a failure points you to the run's log. A book's own check is said as its own sentence after the build, for example "Built the audiobook Reports.m4b in Reports. Its check found all 12 chapters.", so a book that was built but did not check out never sounds finished. If you cancelled, you hear how many documents' audio is kept, how many have none yet, and how to make the rest. The same sentence stays in **Activity** (Shift+F9), where **Open Folder** opens that folder, and **Repeat Last Result** (F9) says it again. No window opens, so whatever you were doing keeps the focus.

## Journey 2: Build From Recordings

Four steps: Start, Where are the recordings?, Tell me about the book, Review and start.

- **Folder of audio files** - MP3, M4A/M4B, WAV, FLAC, Opus, and OGG files are accepted. Each file becomes one chapter, in natural filename order, with the title taken from the file name. Files that look like previous builds are set aside automatically.
- **Include subfolders** widens discovery.
- **Library mode** - every subfolder becomes its own audiobook, titled after the folder, built unattended in one run. Point it at a folder of book folders and come back to a shelf of masters.
- **Trim leading and trailing silence from each recording** - per-file polish before the merge.
- The book page is the same as in the documents journey (tags, cover, lookup, M4B or MP3, ACX loudness, fades, tempo), except assembly is always on and spoken credits are not offered (there is no narration voice to speak them).
- Outside library mode you always **review the chapter list before the book is built**: rename, reorder, merge, remove, or import titles, then confirm the merge.

## Journey 3: The Chapter Workbench

Open a book three ways: **Edit a Book...** (a file picker), **Studio > Open Book File...** (Ctrl+O), or press **Enter** on a book in Your books. A chaptered MP3, M4B, or M4A opens with its chapters; a file with no chapter markers opens as one big chapter, ready to carve.

### Chapters for a lecture, a meeting or any recording

The Workbench is not only for audiobooks. **Studio > Find Chapters in a Recording...** (**Ctrl+Shift+R**) asks for any MP3, M4A or M4B -- a two-hour lecture, a recorded meeting, a talk somebody sent you -- opens the Workbench on it, and starts **Propose chapters from silences** straight away.

1. Pick the recording and press Open.
2. Choose how quiet counts as silence (-30 decibels suits most speech; -40 a noisy room) and how long a pause must last (0.8 seconds catches a speaker drawing breath between topics; 2 or 3 seconds only the real breaks), and press OK.
3. The scan runs in the background; you can keep listening. Each new chapter starts in the middle of a silence and is titled **Proposed chapter 1**, **Proposed chapter 2** and so on, so a guess never passes for a name somebody chose.
4. Review them: Enter plays one, **Hear boundary** plays the moments around its start, **Set start to playhead**, **Split at playhead** and the nudge buttons move a boundary, **Merge into previous** removes one, and **Rename** names it.
5. **Save** writes the chapters (an MP3 in place, touching only its tags; an M4B as a new file), or **Export chapters...** writes a chapter file. Open the recording again and the chapters are there.

If the recording already has chapters of its own, you are asked first: **Keep mine, add proposals** (the default) keeps every chapter you had and adds a proposed one only where a silence is at least ten seconds from yours; **Replace with the proposal** swaps the list; Cancel changes nothing. While the scan runs the button reads **Stop proposing chapters**; press it, or close the Workbench, and the list stays exactly as it was. **Restore original** takes back a whole proposal. A long recording is given time in proportion to its length, so an all-day recording is scanned to the end. FFmpeg is needed; without it you are told so.

**Sleep Timer** (Ctrl+Shift+T) and **Play Queue** (Ctrl+Shift+Q) now work inside the Workbench too, so you can set one while a book plays there.

### The chapter list

Each row reads in full: "3. The Long Road - starts 1:02:03, runs 12:40". Press **Enter** on a chapter to hear it. Selecting a chapter loads its title into the **Chapter title** field - type a new one and press Enter (or the **Rename** button).

### The player

The built-in player anchors everything. All controls are buttons with access keys, fully reachable with Tab and screen-reader-friendly:

- **Play / Pause** (one button whose label follows the state) and **Stop**.
- **Previous chapter** and **Next chapter** - within the first three seconds of a chapter, Previous means the one before.
- **Rewind** and **Forward** - ten-second skips, position spoken after each.
- **Where am I?** - the full audible glance: "Chapter 4 of 24: The Long Road. 3:12 into the chapter, 9:28 left in it. 1:02:03 of 7:41:00 in the book, 6:38:57 remaining."
- **Speed** - 0.25x to 5x in quarter steps, pitch preserved. To go faster, set **Fastest Speed...** in Preferences (any speed up to 100 times, shared by every Quill app), and the Speed choice goes on in whole numbers up to it.
- A **Position** slider that speaks human time, and a **Volume** slider.
- A **Mute** button (and **Ctrl+M** from the shell) - caches your current volume, drops to zero while muted, and restores it when you unmute. The button label follows the state and the change is announced.
- The current chapter is announced as playback crosses into it, and the player **remembers where you stopped** in each book and resumes there next time, however you leave the Workbench: the Close button, Escape or closing the window.

The player also **remembers your volume and mute choice per book** - turn one book down to 40% and mute another, close them, and each reopens at the level you left it.

Playback uses the bundled mpv engine when it is available (gapless audio, exact seeking, instant chapter jumps even on eight-hour books) and quietly falls back to the Windows media engine when it is not - a broken engine can never take playback away.

While a Workbench is open, your **media keys** drive the active player: Play/Pause, Stop, Next chapter, and Previous chapter work from any window. With no Workbench open they are silent. (Media keys are a Windows feature.)

#### Which way the slider keys go (Slider Keys)

On the **Volume** slider, the arrow keys follow the family's **Slider Keys** choice, made in **Preferences** (Ctrl+Comma) with the **Slider Keys...** button:

- **Up is more** (the default): Up, Page Up and Home raise the volume, and Home is the top, 100 percent. Down, Page Down and End lower it, and End is 0.
- **As Windows sliders**: the keys of a standard Windows slider. Down, Page Down and End raise it (End is 100 percent); Up, Page Up and Home lower it (Home is 0).

Right is always more and Left always less. It is one choice for every Quill app with a volume slider -- QUILL Studio, Quill Radio, QUILL Cast and Quill Media Player -- so changing it here changes it there at the next key press. Each key press also tells your screen reader the new value. Ctrl+Up and Ctrl+Down, the volume keys that work from anywhere in the apps that have them, are not changed.

### Chapter surgery

All by ear:

1. Play until you hear where a boundary belongs, and pause there.
2. **Split at playhead** - the chapter is cut in two exactly at the playhead. This is the fix for a book whose chapters landed in the wrong places.
3. **Set start to playhead** - retime an existing boundary: select the chapter, park the playhead where it should start, press. The timeline always stays contiguous.
4. **Merge into previous** and **Restore original** (one press undoes every edit) round it out.

### Analysis helpers

Both propose, never impose - proposals land in the list for review, and **Restore original** undoes them.

- **Propose chapters from silences...** - scans the recording with ffmpeg for silences and proposes boundaries at the silence midpoints. A small dialog asks for the noise threshold (dB, default -30) and minimum silence length (seconds, default 0.8). The one-long-recording story is complete: open a single 80-minute file, press one button, review, save.
- **Propose AI titles...** - names a folder of "track07"-style chapters by listening to them. The opening minute of each chapter is transcribed on your machine by the local speech model (the audio never leaves your computer); only that text goes to your configured AI, which proposes a short title per chapter. Needs a configured AI (AI > Accounts and Usage > Set Up AI...) and is unavailable in Safe Mode. The Studio asks before starting and tells you exactly what will be sent. The proposals then open in **Review Proposed Titles**: one check box for each chapter whose title would change, read as "Chapter 3: "Track 03" becomes "The Storm"". Uncheck any you want to keep, then choose **Apply Checked** (or **Accept** when there is only one). Only the checked titles go into the list; nothing is saved until Save, and **Restore original** undoes them.
- **Check against ACX** - measures the book against Audible's ACX submission window (integrated loudness, true peak, noise floor) and shows a verdict dialog with a plain-language recommendation for each failing criterion. The verdict is also announced, so you hear it even if you dismiss the dialog with Escape.

### Import, export, and split

- **Import chapters...** replaces the whole list from Audacity labels, a CUE sheet, timestamp lines, Podcasting 2.0 JSON, or CSV.
- **Export chapters...** writes the list in any of the same five formats.
- **Split into files...** goes the other way: one audio file per chapter into a folder you pick - instant podcast episodes, or tracks for players without chapter support.

### Book details and saving

Title (album), author, narrator, genre, and year are edited right in the dialog.

Saving is honest about physics:

- An **MP3** saves **in place** with **Save** - only the tags are rewritten; the audio is untouched. **Save As...** writes an edited copy instead.
- An **M4B** cannot be rewritten in place; the Save button is disabled and **Save As...** performs a lossless re-mux (no re-encode, no quality loss) into a new file.

Long saves run in the background so the window stays responsive. When the write has finished, you hear the file and its folder, for example "Saved Long Walk.mp3 in Books." Export chapters, Split into files, the Tag Editor and Copy Sections say the same about what they wrote. Each stays in **Activity** (Shift+F9), with **Open Folder**.

### Publish...

Opens the Publish dialog for this book - save your chapter edits first. See "Publishing" below.

## Voices

### Engines

- **Windows (SAPI 5)** - every voice installed on your PC, in any language; zero downloads.
- **DECtalk** - the classic formant synthesizer, usable if you have installed it separately. QUILL does not distribute it or its preview samples.
- **Piper** - neural voices that run entirely offline; download individual voices from a catalog.
- **Kokoro** - modern neural voices, entirely on your machine, in several languages; a one-time model download.
- **Phonon** - 37 English neural voices that come with Studio, so there is nothing to download. Quick to start, good with numbers and email addresses, and its speed runs from 0.85 to 1.3 times normal. It needs a processor from about 2015 or later; on an older one the voices are marked "needs a newer computer" and Studio suggests Piper instead. Phonon 31m is by Gradium, free under Apache 2.0, and builds on Pocket TTS and the Mimi codec by Kyutai. In Speech Hub, select Phonon on Speech (Offline) to find Brooklyn, Reuben, Sterling or Tilly. Select a voice marked “not downloaded” and choose Download Phonon Voice. QUILL downloads only the selected voice from [Gradium’s public catalogue](https://huggingface.co/gradium/phonon-voices/tree/48cc4f312168a83651a71485b58640f09ad4bc36), under the [Apache 2.0 license](https://www.apache.org/licenses/LICENSE-2.0). It works offline afterward; downloading does not change your default voice.
- **eSpeak-NG** - compact and fast, speaks a very large number of languages.
- **macOS (system voice)** - on a Mac, the system `say` voices.
- **Cloud voices** - ElevenLabs on the Speech Hub's online tab, and Gemini / ElevenLabs multilingual voices as translation-target voices. All require your own API key and are never used without it.

### Get the Phonon English voices

1. Press **Ctrl+Shift+H** for the Speech Hub. On **Speech (Offline)**,
   choose **Phonon (neural, offline)**. A copy that came with an older
   version of Studio or QUILL still works. Both apps use the same voices.
2. If the list says **not downloaded**, press **Enter** on the voice or
   choose **Download Phonon English** (Alt+D). Check the folder and licence.
   Choose **No** to keep the current voice. **Yes** gets all the voices
   in one download of about 75 MB from Gradium on huggingface.co. No account
   is needed. Studio sends no text or audio.
3. Press **Ctrl+Shift+PageDown** to hear the download status.
   **Ctrl+Shift+PageUp** opens **Progress**. Use **Pause**, **Resume** or
   **Stop** there. If a file fails its check, Studio deletes it. Check the
   connection and allow 100 MB of free space, then choose **Retry** to get a fresh copy.
4. When the voices are ready, reopen the Speech Hub. Press **Enter** to try
   a voice. Choose the voice you want for narration. It works offline.

When a voice download finishes in Studio, you hear one result. If you are
using another program, Windows can show it instead. Choose the notification to
go to that download in **Progress**. Quiet Hours can hold a successful result.
A failure still reaches you. Studio uses the notification switches in QUILL's
Transcription settings.

Press **Shift+F9** for **Activity**. Recent speech model downloads are still
there after you restart. **Clear List** clears the session. To remove a saved
download record, select it in **Progress** and choose **Forget**. This keeps
the installed files.

Safe Mode blocks new downloads. If the list says **engine missing**, reinstall
Studio to restore the speech engine. If it says **needs AVX2**, this processor
cannot run Phonon. You can use Piper or the Windows system voice instead.

### The Speech Hub

**Voices > Speech Hub (Voices and Engines)...** (Ctrl+Shift+H) is the one place to see and set everything: offline voices on one tab, cloud voices on another, and the speech-recognition (dictation/transcription) engines and models alongside. Pick an engine and voice, adjust rate, volume, or speed, preview, and **Set as Default**. Voices you configure here are shared with QUILL - and the hub's "export to audio" action opens the Studio Wizard, because in this app that is what export means.

### Pronunciation dictionaries

**Voices > Pronunciation Dictionaries...** opens the same manager QUILL uses to teach the speech engines how to say tricky words - names, acronyms, invented terms. Each entry maps what is written to how it should be spoken, and dictionaries apply as a silent text transform to both narration runs and live Read Aloud. Because this is shared QUILL data, a correction you make here is honoured everywhere the shared store is used.

### Voice previews

Every preview speaks the same standard phrase, so voices are directly comparable. When a bundled sample ships for a voice, the preview plays instantly - even before the engine is downloaded. When no sample ships but the engine is installed, the Studio synthesizes the phrase live with the real voice; if that synthesis is taking a moment, you hear "Generating preview, please wait" so silence never leaves you guessing. If neither a sample nor an installed engine is available, the status line says "Download this voice to hear a preview." Starting a new preview always stops the previous one; previews never overlap.

### Generate captions from audio or video

**Voices > Generate Captions (Offline)...** transcribes an audio or video file into a `.srt` or `.vtt` caption file entirely on your own machine - nothing is uploaded. Point it at a recording, a finished chapter, or a video, and it writes captions alongside. Press **Ctrl+Shift+C** to start it. It uses the same speech-recognition engine and models as the Studio's other transcription work, so if no model is installed yet it offers to open Manage Speech Models first. The next section explains the engines and walks through an example.

### Speech recognition: the engines that listen

Narration is the Studio speaking. A few features need the opposite: the Studio listening to a recording and writing down what was said. Two features do that, both on your own computer: **Generate Captions (Offline)** (Ctrl+Shift+C), and the Workbench's **Propose AI titles...**, which writes down the first minute of each chapter. The Studio has no dictation and no voice commands; for typing by voice, use QUILL Transcribe.

The listening is done by a speech-recognition engine and a model, which is the file of speech knowledge the engine uses. There are three engines to choose from:

- **Whisper.cpp** remains available for older models. The engine is a small download (about 8 MB) from QUILL's own verified release, fetched the first time you need it if your copy does not have it yet. Its models then download in Manage Speech Models: Tiny (75 MB), Base (145 MB), Small (465 MB, a good place to start), a Small English model that can tell speakers apart, and larger ones. Bigger models make fewer mistakes and take longer.
- **QUILL speech models (Parakeet, Nemotron and more)** - the same models QUILL Transcribe, QUILL Lite and QUILL's live dictation use. A model you downloaded for any of them is already here, and is never downloaded twice. NVIDIA Parakeet understands 25 European languages and never invents text from silence, which matters on a long recording with pauses.
- **Faster Whisper** - the most accurate, a larger download that uses more memory, and the only engine that can use a graphics card. It installs on demand, and is offered only where this copy of the Studio can install it.

Every engine keeps the audio on your computer. Nothing is uploaded, and the Studio does not use online speech services for captions. Vosk, an engine older guides mentioned, is no longer offered for speech recognition.

#### Choosing an engine and downloading a model

1. Press **Ctrl+Shift+M** (Voices > Manage Speech Models...). It opens the Speech Hub on its offline speech-recognition tab.
2. Choose an engine, then a model. Each model row says its size and what it can do, such as "detects the spoken language; never invents text from silence", before you download anything.
3. Download it. Progress is announced, and Cancel works.

If you would rather be walked through it, **Voices > Download Optional Components...** (Ctrl+Alt+Shift+D) has a row called **Dictation (offline speech)**. Choose it and you are offered the three engines in the order above, recommended first, then a model. **Test** on that row proves the engine works once it is installed.

QUILL and Studio use the same local caption command. An installed
whisper.cpp or Faster Whisper model you chose stays available. With no
saved preference, Studio looks first for a shared local model for your
speech language. It checks for models in the background. The command never
asks a cloud service to listen. If the selected engine needs a model, press
**Ctrl+Shift+M** to review the local choices.

A caption keeps the start and end of the original phrase. WebVTT carries
speaker names when available, even if a name includes **&**. When you
make captions beside a recording, Studio keeps any existing files and
reports the names of the new ones. If there was no speech, it tells you
and writes no captions.

#### Example: captions for a finished chapter

1. Press **Ctrl+Shift+C** (Voices > Generate Captions (Offline)...).
2. If Studio offers to open Manage Speech Models, choose **Yes**, pick
   a local model, then press **Ctrl+Shift+C** again.
3. Choose the audio or video file, such as chapter 3 of your book.
4. Wait while it works. The Studio tells you how it is getting on, and says when it has finished. Captions made beside a recording are named one by one, with their folder, for example "Saved Chapter 3.srt, Chapter 3.vtt and Chapter 3.transcript.txt in Book."
5. Choose the caption format, **SubRip captions (.srt)** or **WebVTT captions (.vtt)**, then choose where to save. The file is named after the recording to begin with.

#### Limits

- Generate Captions and model downloads are off in Safe Mode.
- The audio never leaves your computer. For Propose AI titles, the written-down text of each chapter's opening is sent to the AI you set up, and the Studio asks first.
- Speech recognition makes mistakes, more of them with music, noise or several people talking at once. Read the captions through before you publish them.

### Convert audio between formats

**Voices > Convert Audio...** changes audio files between formats and pulls the audio track out of video files. It uses the ffmpeg the Studio already bundles, so there is nothing extra to install, nothing leaves your machine, and it works in Safe Mode.

- **Build a queue.** Add individual files, whole folders, or both. Delete removes the row you are on, and each row says in words what will happen to it.
- **Pick a format and a preset.** Output formats include MP3, M4A/M4B, Opus, Ogg, FLAC, WAV, and AAC; sources can be MP3, WAV, FLAC, Ogg, Opus, M4A/M4B, AAC, WMA, AIFF, and more, plus MP4, MKV, MOV, WebM, AVI and other video containers. The list only ever offers formats your ffmpeg can genuinely encode, so a long batch cannot fail half way for a missing encoder. Ten presets cover the usual jobs: Just convert (no processing), MP3 at 320, 192 or 128 kbps, Podcast, Audiobook (M4B), Voice memo, Web voice (Opus), Archival (FLAC, lossless), and Hearing-aid mono.
- **Choose what happens to existing files** - Rename (auto-number, never overwrites), Skip, or Overwrite.
- **Advanced processing**, all off or neutral unless you ask for it: loudness normalization to audiobook (ACX, -20 LUFS) or podcast and streaming level (-16 LUFS), gain, a high-pass filter, silence trimming, pitch-preserving tempo, a compressor, a night-mode leveler, fade in and fade out, and a safety limiter.

The run happens in the background with several files at once, so the window stays responsive, and **Cancel** works. Progress appears in the status bar's Progress cell and the tray tooltip, and the spoken summary at the end **names any files that failed** rather than reporting success for all of them.

**Voices > Convert from URL...** takes a link - YouTube and the many other sites the downloader supports - fetches its audio, and hands it to the converter. The downloader is not bundled: the first time you use this, the Studio explains what it is about to install and asks, and it reminds you that you are responsible for having the right to the audio you download. Unavailable in Safe Mode.

### Downloading voices, engines, and components

Everything heavy downloads on demand, with progress and a working Cancel:

- The Speech Hub offers individual Piper voices, the Kokoro pack and **Download Phonon English** where you choose a voice. It also offers engine downloads for Piper and eSpeak-NG. DECtalk must be installed separately.
- **Voices > Manage Speech Models...** (Ctrl+Shift+M) manages the speech-recognition engines and models used by Generate Captions and AI chapter titles: Whisper.cpp, the QUILL speech models and Faster Whisper. See "Speech recognition: the engines that listen" above.
- **Voices > Download Optional Components...** (Ctrl+Alt+Shift+D) is the hub for everything else: see what is installed versus available, download, **Test** it in place, or **Remove** it. The audio pack here bundles the mpv player engine and ffmpeg in one download.
- **Voices > Get FFmpeg...** is the safety net for ffmpeg alone - the tool behind compressed formats, audiobook assembly, loudness measurement, and silence detection. Both packaged flavors already bundle it.

If a component install fails, the Studio offers to **save a diagnostics bundle** - a small, redacted zip you can send to support so the failure can be read without exposing anything private.

All downloads are disabled in Safe Mode.

## AI features

### Choose Your AI, and the AI menu

Studio uses the same AI choice as the rest of the family. **AI > Choose Your AI...** (Ctrl+4) picks where Studio's AI comes from: QUILL's free AI, your ChatGPT plan, GitHub Copilot, Codex or your own key. Arrow through the list; each row says whether it is in use, signed in or not set up, and Enter uses the one you are on or signs in to it. Studio signs in on its own, as QUILL Studio, and choosing here changes nothing in QUILL or the other apps. If you had already signed Studio in to your ChatGPT plan, it stays in use.

Picture commands use the selected connection when it supports the task. **Describe a Picture**, **Describe a Folder** and **Describe Again** can use a supported picture connection. Manual questions and alternative text suggestions in **Screenshot Inspector**, including questions about a sheet of video frames, require **My own key** with a billing-enabled API key. Automatic screenshot analysis has a separate approval setting.

The rest of the AI menu:

- **Ask...** (Ctrl+6) opens a conversation about your recording setup. With each message go the last pre-flight check and what it measured, the last recording check, the recording running now, and the name of the book open in the Chapter Workbench. No picture and no sound ever goes with it. Quick questions starts with **Is my setup ready?** and **Does this recording look right?**. **What can I do here?** is answered on this computer and sends nothing.
- **Which AI Am I Using** (Ctrl+8) says the AI in use and its model in one line. Press it twice quickly to open Choose Your AI.
- **Recording Pre-flight Check...** (Ctrl+3) and **Narrate a Recording...** (Ctrl+Shift+3) are tasks an AI works through in steps. See Recording pre-flight check and Narrate a recording, below.
- **Describe a Picture...** (Ctrl+F5) asks you for a picture, or a video and then the moment in it, like 2:10. Studio takes that one picture on this computer, fits it to the AI in use and reads the description aloud; the description of a video frame starts with its time. The photo's date, camera and lens go with it, read from the picture on this computer, the same as Describe a Folder sends, so the description can say when it was taken; you hear which of them went. Its GPS location never goes with Describe a Picture. To send that, use Describe a Folder or Describe Again and check the location box. Asking about the same picture again in the same session sends nothing. When the AI in use cannot see, the menu row says "(needs a connection that sees)", and pressing it sends nothing and offers to switch to one that can.
- **Describe from Camera...** (Ctrl+Alt+C) reads what you hold up to the camera: a letter, a parcel label, a tin or a packet. Every time, before the camera turns on, Studio says which camera it will use and which company the picture goes to, and asks first, with No as the default; the first picture on a connection also asks where pictures go, as Describe a Picture does. If your computer has more than one camera, you choose one the first time, and that one is used until you close Studio. When the camera comes on you hear "Camera on. Hold the page or package steady in front of the camera. Taking the picture in 3 seconds." Then you hear "Picture taken. The camera is off." with the camera shutter sound, if your sound scheme has one. The AI reads any words first, says what the thing is, and tells you if the picture was blurred, dark or cut off. The description is read to you and shown in a window with Copy and **Save the Picture...**. The picture is kept nowhere on your computer unless you press Save the Picture and choose where; until you close Studio, Describe Again can ask about it in another style. A camera that does not start within 15 seconds, or starts but sends no picture within a few seconds more, is turned off again and you are told what happened; nothing is sent. In Safe Mode the camera never turns on.
- **Describe a Folder...** (Ctrl+Shift+F5), **Stop Describing the Folder** (Alt+Shift+F5), **Describe Again...** (Ctrl+Alt+F5) and **Save Described Copies...** (Ctrl+Alt+F6) work on a whole folder of pictures, and **Copy Picture with Description...** (Ctrl+Shift+F6) copies one described picture with its description as alt text. See Describing a folder of pictures, below.
- **Start Watching for Changes** (Ctrl+F9) and **Stop Watching for Changes** (Ctrl+Shift+F9) tell you when something on screen changes. See Watching for changes, below.
- **Use My ChatGPT Subscription...** (Alt+F5) opens Choose Your AI on the ChatGPT row, ready to sign in. It used to be on the Capture menu.
- **Use My Own AI Key...** (Alt+F2), **AI Usage...** (Ctrl+Alt+Shift+F2) and **Privacy Agreement...** (Alt+Shift+F2).

**Pictures: asked once, and every screenshot confirmed.** The first time you ask about a picture on a connection, Studio says where pictures go, for example "Pictures you ask about in QUILL Studio go to OpenAI on your ChatGPT plan. Nothing is sent until you ask.", and asks Yes or No; No is the default. Studio asks again if you change to an AI from a different company. A screenshot is still confirmed every time before it goes.

**Make a picture with AI** keeps its own key (Ctrl+Alt+Shift+J) and still needs an OpenAI or Gemini key, because ChatGPT plans don't make pictures for other apps.

### Describing a folder of pictures

A phone full of photos, or a box of family pictures you scanned, can be a lot of Ctrl+F5. **AI > Describe a Folder...** (Ctrl+Shift+F5) describes every picture in a folder, one at a time, and gives you all the descriptions as one document in QUILL, with a heading for each picture so you can move between them with heading navigation.

The window asks for:

- **Folder of pictures**, with a Browse button. JPEG, PNG, WebP, GIF, BMP, TIFF and HEIC pictures are described. Videos are left out. Check **Include the pictures in subfolders** to go into folders inside it as well.
- **Prompt style**: how the pictures are described. Accessibility suits most people. Concise is short, Detailed is long, and AI Alt Text writes alt text at three lengths. These are the same twelve styles QUILL's Ask About an Image offers.
- **Send the photo details with each picture: date, camera and lens.** Checked to begin with. Studio reads these from the picture on this computer and sends one line with it, so a description can say "taken on Christmas morning". A picture with no details just goes without that line.
- **Also send where it was taken (GPS location).** Not checked, and it starts that way every time. Check it only if you want the picture's coordinates to go to the AI too. They go to the same AI as the picture and to nobody else, and Studio never looks up a place name. Without this box, the location never leaves your computer, not even inside the picture: every picture is shrunk and saved fresh before it is sent, which leaves the camera's hidden details behind.
- **Try a declined picture again in the Technical, then the Artistic style.** Not checked to begin with. Sometimes an AI declines to describe a picture, often a harmless one, because of how the request was worded. Asking the same way again never helps; asking differently often does. When this is checked and the AI declines, Studio asks again in the Technical style and, if that is declined too, in the Artistic style. Each try is one more request, and the question before sending says so. It is not offered for a prompt style you wrote yourself, because those words are yours.
- **At most this many pictures in one run.** The run stops after that many are described. A picture the AI declines does not count; the next picture takes its place. It starts at 25 on a ChatGPT plan, Copilot or Codex, because a plan is shared with everything else you do on it; 200 on your own key; and 1000 on a model running on this computer.

Press **Continue** and Studio counts the pictures. Nothing has been sent yet. Then one question names the count and who receives them, for example: "50 pictures will go to OpenAI on your ChatGPT plan, with each picture's date, camera and lens, one at a time. 12 are described already and not sent again. This run stops after 50; 150 are left for the next run. Send them?" No is the default. The first time pictures go to a connection, Studio also asks where pictures go, as Describe a Picture does.

**What it may cost, on your own key.** When the pictures go to your own key, the question also says what the run is likely to cost, because nothing on screen shows the bill going up. Ollama on this computer says "no charge"; Ollama Cloud says "your plan"; a service of your own, or a model Studio's price list does not know, says "no price known" rather than guessing; and a model it knows gets an estimate, for example "Estimated cost: about $0.14 for 50 pictures on your OpenAI account with gpt-6.1-terra, from QUILL's price list of 2026-12-09. It is an estimate, not a bill." The estimate counts each picture, the prompt and a paragraph back at the company's list price on that date; the company's own usage page has the real figure. Nothing about cost is said on QUILL's free AI, a ChatGPT plan or Copilot, which do not charge you by the picture, and the line never stops a run.

While it works, you hear how far it has got now and then, like "20 of 200 described", never once per picture. When it is done you hear the count of pictures described, the ones described after a retry and in which style, the ones the AI declined with its reason, any pictures it couldn't read by name, and how many are left, and the descriptions open in QUILL. **Stop Describing the Folder** (Alt+Shift+F5) stops after the picture being described; what was described is kept, and the document is written but not opened.

**When the AI declines a picture.** A declined picture is not a failure and is never silently missing. It is kept as declined, listed in the document under its own heading with what the AI said, and left out of described copies. Studio notices a decline carefully: only a short answer that opens by refusing counts, so a description that begins "I can't tell who this is, but" is still a description. A provider that refuses on a content or safety policy is counted as declined too, and the run carries on. Describe Again in another style is always there to try once more. **Stop Describing the Folder** (Alt+Shift+F5) stops after the picture being described; what was described is kept, and the document is written but not opened.

**Picking up where it stopped.** Studio keeps each description in a small file of its own, under Studio's own data folder, never in your picture folder. Run Describe a Folder on the same folder again and only the pictures without a description, or pictures that changed since, are sent. A run cut short by Stop, a lost connection or a plan limit carries on where it ended, and nothing is paid for twice.

**Correcting a description: Edited by you.** The document that opens in QUILL is yours to change. Correct a name, add who is in the picture, then save the document. The next time Studio uses that folder (Describe Again, Save Described Copies, or the end of another run), it reads your words back and keeps them as **Edited by you**, with the date, beside what the AI first wrote. Your edit is then the description saved into copies. Change only the words under a picture's heading; the heading and the "Described with" line tell Studio which picture and which description you changed.

**Describe Again** (Ctrl+Alt+F5) adds another description and keeps the earlier ones, so you can compare them. When pictures you are describing again have a description you edited, Studio asks once whether the new descriptions should take the place of your edits in described copies. No is the default and keeps your edits; the new descriptions are kept beside them either way, marked so in the document. Choose what to describe again: the picture you last described with Describe a Picture, every picture in the folder you last described, one picture from that folder, or a folder you described another time. Then choose a prompt style. It uses the AI in use; to compare two AIs, choose the other one in Choose Your AI first. For one picture, you hear the new description and both are kept in the result window, newest first. For a folder, the same count-and-receiver question comes first, and the document lists every description of each picture, labelled with its style and AI, like "Description 2: Concise style, My own key (Anthropic Claude)".

**Save Described Copies** (Ctrl+Alt+F6) puts each description into a copy of its picture, so the words travel with the photo into Windows Explorer's details, photo libraries and anything that reads picture metadata. Choose the folder you described, then a different folder for the copies. Your pictures are never changed: the copies can't go in the same folder, and an existing file is never replaced. JPEG, PNG, TIFF and WebP pictures get the description, without their pixels being changed; every page of a TIFF and every frame of an animated picture is kept. HEIC pictures are left out and named, because no writer can add a description to one without changing the picture itself; save a JPEG copy of it and describe that. GIF and BMP have no place for a description and are left out too.

Each copy carries the description where other apps look for it: the IPTC **Alt Text (Accessibility)** field that websites and publishing tools read, with the full text in **Extended Description (Accessibility)** when the description is longer than 250 characters (the alt text is then the whole sentences that fit, never a word cut in half); XMP dc:description; and, in JPEG and TIFF, the Comments Windows Explorer shows. It also says who wrote the words: which AI and model, which prompt style, when, and when you edited them, so anyone reading the file can tell the text is AI-written.

When a picture has more than one description, the copy gets the newest, unless you edited an earlier one and chose to keep your edit. A declined answer is never written. If the picture already carries details from a photo library, like a rating, keywords or people's names, the copy keeps every one of them. If a picture already carries a description that QUILL did not write, perhaps from a camera app or a photo library, Studio asks once before replacing it; No leaves those pictures out, named. The descriptions document also lists what each picture's file already said. Nothing is sent.

**Copy Picture with Description** (Ctrl+Shift+F6) copies a described picture so its description arrives as alt text when you paste it into Word, an Outlook email or a web editor, instead of pasting the picture and the words separately and setting the alt text by hand. Choose the picture: the one you described last with Describe a Picture, or one from the folder you described last; when there is only one, Studio does not ask. It copies the newest description. Choose how to copy it: **Picture with its description as alt text** (for Word, Outlook and web editors, the first choice), **Picture only, as a bitmap**, **Picture only, as PNG**, **Description only, as text**, **Picture as a file** (for File Explorer or an email attachment), or **All of these at once**, where each program takes what it understands. The list opens on the choice you made last. You hear once what was copied, such as "Copied the picture with its description as alt text." Picture as a file copies your picture itself, which File Explorer pastes as a new copy. A picture marked Decorative copies with empty alt text, so screen readers skip it, and has no description to copy as text. A picture with no description yet copies with empty alt text too, and you hear that it has no description. Nothing is sent; the picture itself is never changed. The idea is from Kelly Ford's QuickDescribe.

Describe a Folder follows the approach of Kelly Ford's Image Description Toolkit, and the twelve prompt styles are his. Thank you, Kelly.

### Checking that your AI can describe pictures

**Check AI Description...** (Alt+Shift+F3) tells you whether the AI you chose can describe pictures at all, so when descriptions come back empty or wrong you know whether the picture, the account or the model is at fault. It sends one small sample picture that comes with QUILL -- a red circle, a blue square and a green triangle on white, nothing of yours -- to the AI in use, and checks that the answer names each shape and each colour. Words that mean the same count: a crimson disc is a red circle. Before anything is sent it asks, No being the default; the first time pictures go to an AI it also asks where pictures go. You hear the result once: passed, partly passed (and what it missed), failed, or why it could not finish. The last result is kept for bug reports: the diagnostic bundle (Help > Save Diagnostics in QUILL and Studio) includes which AI and model answered, what it named and the answer itself. When the AI in use cannot see, the menu row says "(needs a connection that sees)" and pressing it offers to switch instead of sending. Check AI Description follows Kelly Ford's MyPhotoLibraryDescribed, which has the same check. Thank you, Kelly.

### Recording pre-flight check

Before a recording that matters, press **Ctrl+3** (**AI > Recording Pre-flight Check...**) and send the words already there: Enter, or Control+Enter if you chose that. An AI goes over your set-up and gives you a short checklist in plain words, most important first. For example: "The microphone is the webcam mic, not the USB headset. The captured window is Settings, not the browser you named." If you say what you are about to record before you send it, like "a demo of Firefox with my headset mic", it checks against that.

It reads the same check Record a Demonstration runs when you press Check, made fresh: what will be recorded, every Stop and Warn, what was measured, and the Studio Mixer's devices, levels and the programs playing sound. It uses the set-up you last checked in Record a Demonstration. If you haven't checked one yet this session, it uses your saved settings on your main display and tells the AI so. All of that is text.

Two things it can do along the way, and each asks you first (Allow once, Allow for this task, or Don't allow):

- **Look at one picture of what would be recorded.** Only when the AI in use can see. The question names what is captured, like "Take one picture of Notepad and send it to My ChatGPT plan." The first picture on a connection also asks where pictures go, as Describe a Picture does. For a whole display, Studio's own windows are kept out of the picture.
- **Open the Studio Mixer**, so you can change a device or a level yourself. The AI never changes one.

Sound and video never leave this computer. This needs an AI that runs tasks, such as My ChatGPT plan, GitHub Copilot or Codex; with another AI in use the menu row says "(needs an AI that runs tasks)" and pressing it offers to switch.

### Narrate a recording

**AI > Narrate a Recording...** (Ctrl+Shift+3) writes an accessible narrative of a recording: what is seen and what is said, in order, with the time of each part. It works on the recording Studio last made. If there isn't one, Studio's file chooser asks for a video the first time it is needed. Send the words already there to start (Enter, or Control+Enter if you chose that), or say what the narrative is for first, like "for a blind colleague who missed the meeting".

What is said comes from the captions beside the video, an .srt or .vtt file with the same name. What is seen comes from contact sheets: up to 16 frames from a stretch of the video as one picture, each labelled with its time, the same sheets Ask AI questions about a video makes. Each sheet asks you first, naming the file and the stretch, and only goes to an AI that can see. With an AI that cannot see, the narrative is written from the captions alone, and says so.

When it is done, you read the whole narrative before anything is saved. Enter applies it: Studio saves it as a Markdown file beside the video, named after it, like "Demo narrative.md", and opens it in QUILL. An existing file is never replaced; the new one gets a number. Escape saves nothing. Sound and video never leave this computer. Like the pre-flight check, this needs an AI that runs tasks, such as My ChatGPT plan, GitHub Copilot or Codex.

### Watching for changes

Sometimes you are waiting for something on screen: an installer to finish, a progress dialog to go away, a slide to change in a meeting. **AI > Start Watching for Changes** (Ctrl+F9) watches it for you and tells you when it changes. **Stop Watching for Changes** (Ctrl+Shift+F9) ends it.

Studio watches the target you last chose in **Capture screen**, the same one **Repeat last selected target** uses. If you haven't chosen one, it watches the whole screen and keeps Studio's own windows out of the picture until you stop.

Every 4 seconds Studio takes a small picture on this computer and compares it with the last one. Nothing happens until enough of it changes. When it does, Studio reads the words on screen with OCR on this computer, and if the words changed it tells you the new words and sends nothing. Only when the words don't explain the change does it ask the AI in use, sending the before and after as one picture, labelled Before and After. It asks at most once a minute, and at most 30 times in one watch. After the 30th question it stops and tells you so; start it again to keep watching.

You hear "Watching" and the name of what is watched when it starts, one sentence each time something changes, and nothing in between. If the AI answers that nothing meaningful changed, you hear nothing. The watch also ends when you close Studio, when the AI in use changes (pictures were agreed for the one before), or when the AI can't answer, and you hear why. It is off in Safe Mode.

It needs an AI that can see. The first time, Studio asks the same picture question as Describe a Picture, and No starts nothing. Each question to the AI counts in AI Usage like any other request.

### Set Up AI

**AI > Accounts and Usage > Set Up AI...** runs a short, jargon-free wizard: choose how AI should run - a cloud provider with your own key (paste it, test it) or a local model via Ollama (nothing leaves your machine) - and you land ready to go. Nothing is applied until you confirm, and you can cancel at any point with nothing lost.

Set Up AI is separate from Choose Your AI. The provider it sets up powers three things in this app:

- **AI chapter titles** - the Workbench's "Propose AI titles..." (local transcription first; only text goes to the AI).
- **Translated editions** - "Translate with: AI provider" on the voices page. LibreTranslate remains the local, no-AI alternative.
- **Cloud narration voices** - the Gemini / ElevenLabs voices offered as translation targets, each using its provider's key.

All AI features are unavailable in Safe Mode.

### AI task notifications

When you start an AI task or ask the AI something and then go to another program, QUILL Studio can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, press **AI Task Notifications...** in Preferences and choose a level. You can also choose it in **Notify me about AI tasks** in **Choose Your AI**, in the AI menu.

What to expect:

- A notification appears only while QUILL Studio is in the background. When QUILL Studio is in front, it tells you the usual way instead.
- QUILL Studio never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

## Publishing

### Publish a Finished Book

**Book Tools > Publish a Finished Book...** asks for the book file (pre-selecting the book highlighted in Your books) and opens the Publish dialog. The Workbench's **Publish...** button opens the same dialog for the book you are editing. Three explicit, consent-first paths:

- **Podcast feed** - writes a complete `.rss` file next to the book from its tags and the public URL you give; generation itself never touches the network. Upload the feed and the audio anywhere, then subscribe to the feed's public URL in any podcast app. Chapter navigation rides the `chapters.json` sidecar for Podcasting 2.0 apps.
- **SFTP upload** - save a destination (name, host, port, username, remote folder, and the public URL base that mirrors it) and upload the book plus its companion files through the app's own SSH machinery, with strict host-key policy. The password is kept in the Windows Credential Manager, never in settings. Progress speaks whole-percent steps ("Uploading book.m4b: 42%") and Cancel is real: files already completed stay on the server.
- **Auphonic** - professional post-production in your own Auphonic account. Paste your API token (kept in the credential manager), press **Check account and load presets** to hear whose account it is, your credit balance, and your saved presets; then **Send to Auphonic...** uploads, waits, and downloads the results into a folder next to the book. Cancelling before the upload finishes means no production starts; cancelling later leaves the production running in your account and skips the download - the app announces which happened.

### Make a Podcast Feed From a Folder

**Book Tools > Make a Podcast Feed From a Folder...** runs a whole show from one folder. Every MP3, M4B, or M4A master becomes an episode (oldest file = episode 1), with its title from its tags or your per-episode override and your per-episode description, edited in an accessible list. The show settings (title, author, description, media URL base, feed URL, cover URL) persist in the folder itself, so after each new build one press of **Write feed.rss now** regenerates the complete feed. **Write show notes page** produces an accessible `show-notes.html` beside it. Everything here is local file IO; uploading is the SFTP destination's job.

All publishing is unavailable in Safe Mode.

### ACX Compliance Check

**Book Tools > ACX Compliance Check...** measures any audio file - not just books built here - against the ACX submission window: integrated loudness (target -20 LUFS plus or minus 3), true peak (max -3 dBFS), and noise floor (max -60 dBFS). A passing file is told so plainly; a failing one gets a concrete recommendation per criterion ("make the recording 5.8 dB quieter"). The measurement runs in the background and needs ffmpeg; if ffmpeg is missing the app points you at **Voices > Get FFmpeg...** first.

### Process with Auphonic in Quill Converter

Auphonic is an online service that levels and cleans up a recording. Quill Converter is the family app that sends files to it, from your own Auphonic account. **Book Tools > Process with Auphonic in Quill Converter...** (**Alt+Shift+Q**) puts a finished recording or mix in Quill Converter's queue for you.

1. Choose the command. Studio opens a file picker in the folder of the book highlighted in Your books.
2. Choose the finished file. To send several, select them all.
3. Quill Converter opens with the files in its queue. Studio says "Sent" and the file name, and that nothing has been uploaded.
4. In Quill Converter, choose **Convert > Process with Auphonic** (Ctrl+Shift+A).

Studio never uploads anything from this command. Quill Converter asks you to confirm before every upload, and **Cancel** is the default answer. Several files keep their order in the queue. It is the track order if you choose one multitrack production.

Studio sends nothing and tells you why in these cases:

- **Auphonic (beta)** is off in Quill Converter. To turn it on, open Quill Converter and check **Auphonic (beta)** in **File > Preferences**. Studio says this before the file picker opens.
- Studio is running in Safe Mode.
- Quill Converter is not installed.
- A file is gone, or Auphonic does not take that kind of file.

### Post an Episode to WordPress

If you look after a WordPress website, **WordPress > Post an Episode to WordPress...** (**Ctrl+Shift+W**) posts a finished recording there. Choose the finished audio file. Studio uploads it to your site's Media Library, or uses the copy already there if you say so, reads its chapters, and offers to make a transcript on this computer when there is none. It then writes a post with a player, the chapters with their times, and the transcript folded away under the player.

Nothing is published. The post is a draft on this computer, and Studio opens QUILL with it, so you can read it through and publish it from the WordPress submenu of QUILL's File menu. If QUILL cannot start, the draft waits for you, in QUILL and in QUILL Lite: choose Open Local Draft in the WordPress submenu of their File menu. You connect your site once, in QUILL or QUILL Lite, with Connect a Site in that same submenu.

## Job files

A `.quilljob` file pins an entire run - folder, voices, rotation and casting, chapters, output, mastering, and book details - in a small, portable, hand-editable text file.

- **Save**: on the wizard's summary page, press **Save a job file...**
- **Load**: **Studio > Open Job File...**, or **Load a job file...** on the wizard's first page. The wizard reopens with every page pre-filled from the job; review and press Start.

Keep one job file per project, or edit one in any text editor between runs. Loading a job from the Studio menu behaves exactly like loading it in the wizard - just one dialog sooner.

## Book Tools

Two listening aids live on the **Book Tools** menu:

- **Sleep Timer...** - stop playback after a number of minutes you choose, or at the end of the current chapter. The Studio announces when playback stops, and you can cancel the timer before it fires. Your last setting is remembered.
- **Play Queue...** - line up an ordered list of books. Add, remove, clear, and set which one is next. When the book you are listening to finishes and you close the Workbench, the Studio opens the next entry in the queue and announces the change; an empty queue, or a next file that has gone missing, ends playback quietly.

**Mute** (Ctrl+M) is also on the Book Tools menu - same as the Mute button in the player.

## The Studio menu

Two items on the **Studio** menu track your listening across launches:

- **Resume Last Book on Launch** (Ctrl+Alt+F10, a check item, off by default) - when set, launching the Studio reopens the most recently played book at its saved position. If that file no longer exists, it stays closed silently.
- **Recently Played** (a submenu, rebuilt each time you open it) - the books you have played most recently. Pick one to open it in the Workbench.

## Preferences

**Studio > Preferences...** (Ctrl+Comma):

- **Check for updates automatically on launch** - a quiet daily check; see "Checking for updates".
- **Alt+F4 minimizes to the system tray** (off by default) - when on, Alt+F4 tucks the Studio into the tray with any narration run still going, instead of closing the window. The titlebar X and Studio > Exit keep the "When closing the window" behavior.
- **Speak progress milestones during long runs** (on by default) - announce 25, 50, and 75 percent during a narration or build run.
- **When closing the window** - Ask when work is running / Exit / Minimize to Tray. "Ask" only prompts while an export is still going; an idle window just closes. The prompt names the work that would be lost and defaults to keeping the Studio open.

These preferences are stored in a small app-local file, so the shared settings QUILL wrote stay exactly as QUILL wrote them. Speech settings (engine, voices, rates) deliberately stay in the shared store - configure a voice here and QUILL reads aloud with it too.

## Where the Studio's own sounds play

The Studio makes short sounds of its own, such as the ones that mark a narration run starting and finishing. You choose where they play, and you can turn them off.

- **Alt+Shift+M** turns the Studio's sounds off. Press it again and they come back, on the same sound card as before. You hear a short sound as they go off, and another where they now play when they come back on, and both are spoken too. **Studio > App Sounds** has a check mark that shows whether they are on.
- **App Sounds Play On...**, a button in the Preferences window, lets you pick where they play. Open **Studio > Preferences...** (Ctrl+,), press Tab until you reach the button, and press Space. It is a button rather than a menu row, so it has no key of its own. The choices are:
  - **System default**. This is where it starts. The sounds go where Windows sends sound.
  - **None (no sounds)**. The Studio makes no sounds at all. Everything it tells you is still spoken.
  - **Any sound card or headset in the list.** The sounds get a device of their own.

After you choose, one sound plays on the new device, so you know straight away where it went.

If the device you chose is unplugged or asleep, you still hear every sound, on the system default, and the Studio tells you once. When the device comes back, the sounds go back to it by themselves.

This changes the Studio only. Your other QUILL apps keep their own choice, unless you have checked "Share these choices with my other Quill apps", which copies a change here to the others that share. Your screen reader is never moved.

Which sounds you hear comes from the family's sound scheme, and two come with it: Ink, QUILL's own and the one every app starts with, and VS Code Signals, the accessibility signal sounds from Visual Studio Code, used under the MIT licence. Choose one in the Sound Scheme window of QUILL or QUILL Lite, and the Studio plays it too, from the next time it starts. Anything VS Code Signals has no sound for stays quiet, or is spoken instead.

## The system tray

QUILL Studio's icon is three white-and-gold waveform bars on a dark slate tile. If you have used an earlier build, this is new: the Studio used to share Quill Radio's blue broadcast-wave icon, so on a desktop with more than one QuillVille app installed several of them looked identical. Every app in the family now has its own - the same rounded tile shape and the same gold accent throughout, but its own colour and its own picture each.

While minimized to the tray the Studio keeps running - a long narration continues with the window tucked away. Use **Studio > Minimize to Tray** (Ctrl+Alt+T) to send the window there without closing it. Right-click (or keyboard-invoke) the tray icon for:

- **Open Studio Wizard...** - restore the window and open the wizard.
- **Resume: <your latest book>** - restore the window and open your most recent book in the Chapter Workbench.

Double-click the tray icon to bring the window back.

## Announcements: how the Studio tells you things

Everything the Studio announces - "Ready", a run milestone, a finished conversion, a warning - goes out on four channels at once, so you hear or feel it in whichever way you actually work:

- **Speech**, through your screen reader.
- **Braille**, on your display. This works with JAWS and NVDA and is on by default. Three rules keep it useful: braille never costs you speech (an unplugged display or a reader that refuses the message means the Studio still speaks and simply does not braille - never silence); nothing is truncated, so the end of a message is never clipped off; and the display is not stolen twice by the same message, since a flash message replaces whatever is under your fingers. An identical message inside two seconds is skipped, and a burst of different messages settles to the newest rather than each shoving the last aside - except errors, which always come through immediately.
- **Sound**, for the short cues that confirm an action.
- **The status line**, which you can read at your own pace with F6 (see "The status bar").

Announcements are also recorded as they happen, so a message that went past while you were reading something else is not simply gone.

These settings are shared with QUILL rather than repeated in the Studio's own Preferences, so set them once in QUILL's Preferences (Accessibility) and they apply here too: whether to show announcements in braille, the braille style (the full spoken wording, or a compact position-first form), how long an identical braille message is held back, whether an error stays on the display instead of flashing past, whether the companion apps play sound cues, whether a cue stands in for speech while Quiet Mode is on, and which severities interrupt speech.

## Checking for updates

**Help > Check for Updates...** compares your version with the newest Quill release, works out which download matches the flavor you run (the installer for an installed copy, the portable zip for a portable one), and fetches it with spoken progress. Then choose **Install and restart now** and the Studio does the rest itself: it applies the update - unpacking the new portable files over your folder, or running the installer quietly - and relaunches, keeping every setting, voice, and saved listening position. There is nothing to unzip and no folder to swap by hand.

Help > About shows your version with a build number, such as 2.0.0 (build 2). The build number tells you which build of a version you have: when a fix comes out without a new version number, it is a newer build, and Check for Updates offers it.

All the Quill apps are published from one place, and each one recognizes its own download, so an update to Quill Radio is never offered to the Studio and each app updates on its own schedule. The automatic startup check (on by default, throttled to once a day) is silent unless it actually finds something.

**Help > Release Channel...** chooses Stable, Beta or Dev for Studio. Opening the
window changes nothing. Beta and Dev explain the risk and save a copy of
Studio's small settings and library metadata before a move. Other QuillVille
products can use other channels on the same computer; Studio has one active
channel at a time.

## The Command Palette

**Help > Command Palette...** (Ctrl+Shift+P) lists every Studio command in one searchable list: the three journeys, Open Job File, Publish, the podcast feed, the ACX check, Sleep Timer, Mute Playback, Play Queue, the Speech Hub, Pronunciation Dictionaries, Generate Captions, Convert Audio, Convert from URL, model and component downloads, AI setup, Preferences, and Check for Updates. Type a few letters, arrow to the command, press Enter.

## Quillins

**Quillins** are QUILL's small, sandboxed, permission-gated add-ons. They run in QUILL, Quill Radio, and QUILL Cast today; **The Studio does not offer a Quillins menu yet.** The groundwork is in place - an add-on can declare that it contributes an extra step to the Studio's audio processing, such as a loudness pass at the mastering stage, and a sample add-on demonstrates exactly that - but the Studio does not load add-ons in this version. When it does, they will be off in Safe Mode like everywhere else.

## Keyboard reference

| Action | Key |
| --- | --- |
| Open Studio Wizard... | Ctrl+N |
| Minimize to Tray | Ctrl+Alt+T |
| Open Library Window | Ctrl+Alt+Y |
| Open Book File | Ctrl+O |
| Preferences | Ctrl+Comma |
| Command Palette | Ctrl+Shift+P |
| Move focus to the status bar (and back out) | F6 |
| Open selected book (Library Window) | Enter |
| Remove selected book from library (Library Window) | Delete |
| Play selected chapter (Workbench list) | Enter |
| Rename chapter (Workbench title field) | Enter |
| Mute (player / shell) | Ctrl+M |
| Media Play/Pause (when a Workbench is open) | Media key |
| Media Stop (when a Workbench is open) | Media key |
| Media Next chapter (when a Workbench is open) | Media key |
| Media Previous chapter (when a Workbench is open) | Media key |
| Studio menu | Alt+S |
| Book Tools menu | Alt+B |
| Voices menu | Alt+I |
| AI menu | Alt+A |
| View menu | Alt+V |
| Help menu | Alt+H |
| What's New (this version, in your browser) | Ctrl+Shift+F1 |
| Changelog (every version, in your browser) | Alt+Shift+F12 |
| Open Progress for background work (Help menu) | Ctrl+Shift+PageUp |
| Say Progress (Help menu) | Ctrl+Shift+PageDown |
| Activity: this session's results, with Open Folder (Help menu) | Shift+F9 |
| Repeat Last Result (Help menu) | F9 |
| Build From Recordings button (main window) | Alt+R |
| Your books list (main window) | Alt+Y |
| Capture menu (screenshots, recording, mixer, broadcasting) | Alt+C |
| Record a demonstration, or stop and save | Ctrl+Alt+Shift+V |
| Studio Mixer | Ctrl+Alt+Shift+M |
| Broadcast live | Ctrl+Alt+Shift+G |
| Mute everything public (while live) | Ctrl+Alt+Shift+Z |
| Who is listening (while live) | Ctrl+Alt+Shift+A |
| Hear the broadcast (while live) | Alt+Shift+H |
| Ask (AI) | Ctrl+6 |
| Which AI Am I Using | Ctrl+8 |
| Choose Your AI | Ctrl+4 |
| Recording Pre-flight Check | Ctrl+3 |
| Narrate a Recording | Ctrl+Shift+3 |
| Describe a Picture | Ctrl+F5 |
| Describe from Camera | Ctrl+Alt+C |
| Describe a Folder | Ctrl+Shift+F5 |
| Stop Describing the Folder | Alt+Shift+F5 |
| Describe Again | Ctrl+Alt+F5 |
| Save Described Copies | Ctrl+Alt+F6 |
| Check AI Description | Alt+Shift+F3 |
| Copy Picture with Description | Ctrl+Shift+F6 |
| Start Watching for Changes | Ctrl+F9 |
| Stop Watching for Changes | Ctrl+Shift+F9 |
| Use My ChatGPT Subscription | Alt+F5 |
| Use My Own AI Key | Alt+F2 |
| AI Usage | Ctrl+Alt+Shift+F2 |
| AI Privacy Agreement | Alt+Shift+F2 |

Every button and field in the wizard, the Workbench, and the dialogs also has an access key (underlined letter), reachable with Alt plus that letter while the surface has focus.

## Safe Mode

To start in Safe Mode, add `--safe-mode` to the end of the command that starts the Studio (for example, in the shortcut's Target box), or set the environment variable `QUILL_SAFE_MODE=1` before you start it. Safe Mode disables AI features, publishing, and component downloads; everything local - narration with installed engines, the Workbench, saving - keeps working. Use it to isolate a problem or to run on a machine where network features are unwelcome.

## Sharing data with QUILL

The Studio reads and writes the same data store as QUILL, Quill Radio, and QUILL Cast: `%APPDATA%\Quill` for an installed copy, or the `data` folder next to the exe (marked by a `storage-mode.json` file holding `{"mode": "portable"}`) for a portable one. Shared between the apps:

- Speech settings: engine, voices, rates, chapter sound.
- Installed engines and models: a separately installed DECtalk, Piper voices, Kokoro, eSpeak-NG, speech-recognition models, and the mpv engine.
- Your books list, recent source folders, and per-book listening positions.
- AI provider configuration and service keys (keys live in the Windows Credential Manager).

Only the handful of window-behavior preferences above are app-local. Uninstalling the Studio never deletes the shared data.

## Moving to a new computer

QUILL Studio has no backup command of its own, because
the family backup already carries its settings, library, history and play queue. Make the backup from any QUILL
app: **Tools > Back Up Family Settings...** in QuillVille (Ctrl+Shift+B), or
**Back Up Family Settings...** in the File menu of QUILL,
QUILL Lite, QUILL Player or QUILL Scan, the Station menu of Quill Radio or the
Podcasts menu of QUILL Cast. They all make the same file: one ordinary zip with
the settings of every QUILL app on the computer.

On the new computer, install QUILL Studio and restore the file with **Tools > Restore
Family Settings...** in QuillVille (Ctrl+Shift+R), or **Restore Family
Settings...** in any of those apps. Close QUILL Studio first. The restore says which
apps it will change and writes nothing until you choose Yes.

Your recordings and finished audio are files in folders you chose, so copy those yourself.

Caches, logs, recordings and downloads stay behind. So do passwords, keys and
sign-ins: Windows protects them for the old computer only, so you sign in again
on the new one. The whole story, with where each app keeps its data, is on the
website: [Moving to a new computer](https://community-access.github.io/quill/moving-to-a-new-computer.html).

## Getting help

Support is run by **Community Access**, and the address is
**support@community-access.org**. A person reads it, and replies come back by
email.

The quickest way there is **Help > Get Help from Support...** (Ctrl+Alt+F2),
which every app in the family answers with the same form: what kind of message
this is, a subject, what happened, and -- if you want an answer -- an email
address to reply to. What you expected and how to reproduce it are optional,
and worth more than anything else when you can give them.

Press Send and your **own mail program opens with the whole message already
written**, addressed to support, with QUILL Studio's name and version and your Windows
version filled in at the bottom. Nothing is sent until you send it there, so you
can read it over, add anything, or change your mind.

If this machine has no mail program set up -- webmail only, say -- the app puts
the whole message on your clipboard and tells you the address, so nothing you
typed is lost. And writing to **support@community-access.org** yourself always
works just as well: there is no form you have to use. Say which app you were
using and what happened.

## What's New

**Help > What's New** (Ctrl+Shift+F1) opens what is new in the version you have, in your browser. If your copy has no page for its version, it asks whether to open the full changelog instead: Yes, the default, opens it, and No closes the question.

**Help > Changelog** (Alt+Shift+F12) opens QUILL Studio's changelog: everything that has changed, newest first, grouped by subject so you can move through it by heading. Every app in the QuillVille family has the same two commands.

## Licences and notices

QUILL Studio is free and released under the MIT License. It also includes software,
data and sounds from other projects, each under its own licence.

To read them, open the Help menu, choose About QUILL Studio, and then choose the
Licences and Notices button. The list opens as a plain text file, with one
heading for each component: what it is, its licence, who holds the copyright
and what the licence asks of us. The full licence texts are at the end.

The same file, THIRD-PARTY-NOTICES.txt, and QUILL Studio's own licence, LICENSE.txt,
are also in the folder where QUILL Studio is installed or unpacked, so you can open
them without starting the app.

If QuillVille is not on this computer, About tells you about it in one line,
with a Get QuillVille button. The button opens the QuillVille download page in
your browser. QuillVille is free, and you do not need it: QUILL Studio works the
same without it. Once QuillVille is installed, the line and the button go away.

## Thanks

Several things in Studio's recording and screenshot features come from lessons Kelly Ford shared in [Quick Describe](https://github.com/TheIdeaPlace/QuickDescribe), a free, open-source app that describes the screen with Windows' own AI. Among them: keeping the Recording status window visible to magnifiers, drawing fewer video frames bigger so the AI guesses less, replacing a face detector that stops answering, saying a lasting limitation once rather than with every result, and keeping your user name out of diagnostic bundles. Thank you, Kelly, for the ideas and for all you give to the community.

## Troubleshooting

Two Help items are worth knowing before anything else goes wrong. **Help > View Log...** opens the Studio's own log, so you can read what happened during a run instead of guessing. **Help > Save Diagnostics...** writes a small, redacted zip - the log plus what the Studio can tell about your machine and settings, with anything private scrubbed - which is exactly what to attach to a bug report. **Help > Get Help from Support...** (Ctrl+Alt+F2) writes to a person for you, already tagged with this app's name and version.

- **"The ACX check measures loudness with FFmpeg, which looks missing."** Choose **Voices > Get FFmpeg...** The same applies if compressed output formats fall back to WAV, audiobook assembly fails, or silence detection cannot run - all of those are ffmpeg's jobs. The installer and the portable zip bundle ffmpeg, so this is rare.
- **An engine shows "(not installed)" in the wizard.** Open **Voices > Speech Hub** and use the download button for Piper, eSpeak-NG, or Kokoro, or use **Voices > Download Optional Components...**. DECtalk is not distributed by QUILL and must be installed separately.
- **The Preview voice button says "Download this voice to hear a preview."** No bundled sample ships for that voice and its engine is not installed yet; download the engine or voice first.
- **A Piper voice is selected but will not speak.** The voice model has not been downloaded; the Speech Hub's Download Voice button fetches it.
- **A book in Your books is marked "(missing)".** The file was moved or renamed. Open it from its new location with Ctrl+O (the list updates), or press Delete to drop the stale entry.
- **The Save button is disabled in the Workbench.** The book is an M4B; use **Save As...** - M4B chapter data cannot be rewritten in place, so the Workbench re-muxes losslessly to a new file.
- **"Propose AI titles" says it needs a configured AI provider.** Run **AI > Accounts and Usage > Set Up AI...** first - or you are in Safe Mode, where every AI surface is disabled.
- **A translated edition was skipped.** The cloud voice you chose for that language has no API key configured; the run notes the skip and continues rather than stopping.
- **Closing the window warns about work in progress.** A narration or build run is still going. Choose No to keep the Studio open, or minimize to the tray and let it finish; the "When closing the window" preference sets a fixed answer.
- **Windows SmartScreen blocks the installer.** The release is not code-signed; choose "More info" then "Run anyway".
- **Text looks blurry, or a window is the wrong size.** QUILL Studio scales itself for each monitor. Text stays sharp at 125, 150 or 200
  percent, and when you move a window to a monitor with different scaling;
  windows and list columns keep their proportions. If a window looks wrong at
  your scaling, you can turn this off to see whether it is the cause. Search
  Windows for "Edit environment variables for your account", add a variable
  named `QUILL_DPI_UNAWARE` with the value `1`, and start QUILL Studio again.
  Windows then stretches it the old way, so text is blurrier. Delete the
  variable to put scaling back, and tell support what you saw.


## Screenshots and the Screenshot Inspector (unreleased)

The new Capture menu keeps screenshot work separate from your book library. It does not record sound or change your audio devices.

Choose **Capture screen** to select a named visible window, one display, the full desktop, an active window after a delay, or a guided region. For the easiest first capture, choose the whole named window: no size settings are needed. Guided regions use familiar portions of a window or display; exact coordinates are optional advanced settings. Displays left of or above your primary display can have negative coordinates. Minimized windows must be restored first.

By default, the window list aims to stay short by listing top-level task windows (similar to what Alt+Tab shows). Use **Show all windows (advanced)** when you need tool windows or helper dialogs that are not normally listed. If you need more than a window title to decide, use **Window properties...** for the selected window. If the window list shows only Desktop/Display targets, update: a preview build had a regression that hid named windows.

Refresh windows and displays when the list is stale; a missing target remains unavailable rather than silently becoming a desktop screenshot.

Choose an absolute save folder and a delay, then activate **Start capture**. For the active-window option, switch to the intended application during that delay. A selected named window is captured directly. **Cancel pending capture** cancels a capture that has not started. A capture already in progress may finish.

**Screenshot active window now** and **Screenshot full desktop now** are immediate actions. **Repeat last selected target** uses the target, folder and delay you chose in Capture screen. It asks you to choose a target first when none has been selected this session.

Screenshots are saved as uniquely named PNG files, with a JSON verification report and readable Markdown report. File decoding, dimensions and the file hash are objective checks. They do not prove that the intended content is visible or private. Protected content can still be blank. **Screenshot Inspector** opens the latest screenshot; **Open picture in Inspector** opens a supported still picture.

### Guided regions: no pixel calculations required

Choose **Guided region** from Target. In **Region source**, choose the window or display containing the material. In **Capture portion**, start with **Whole source (recommended; keeps all visible context)**. Studio calculates the screen position and size.

For a smaller area, choose **Top half**, **Bottom half**, **Left half**, **Right half**, or **Middle quarter**. These describe portions of the source rectangle, not recognized controls. For example, the top half may include a dialog heading while excluding its buttons. If you do not know which part contains your content, keep Whole source or capture the whole named window instead.

Read **Capture plan and guidance** before Start capture. It explains the source, exclusions, possible clipping, and next review steps. Guidance is selectable text, and changed selections are announced. The content area scrolls while Start capture and Cancel remain outside it. Use Tab to visit labeled controls; native choice controls use arrow keys.

A guided region captures an area of the desktop. Overlapping windows and notifications can appear in it. Direct named-window capture is the better choice when you need the whole application window. Keep a guided region's source still during the delay. If it moves, resizes, disappears or changes process, refresh and choose again; Studio will not silently switch sources.

**Enter exact coordinates (advanced)** is optional. Enabling it starts with the current guided portion's values. Left and Top locate its upper-left corner; Width and Height measure its size in physical screen dots. A screen left of or above your primary display can have negative Left or Top. Studio rejects values beyond the desktop, but valid numbers alone cannot prove that text is readable or the intended dialog is complete.

After capture, use local OCR to check expected text. If you approve AI sharing, choose the framing preset and ask “Is the whole dialog visible, including its buttons?”, “Is any text cut off?”, or “What should I change before sharing?” AI gives uncertain advice; no setting guarantees semantic correctness.

### Screenshot commands and default in-app shortcuts

These shortcuts operate inside Studio. System-wide screenshot keys are separate, opt-in assignments; the Capture menu displays the current in-app bindings.

| Action | Default in-app shortcut |
|---|---|
| Capture screen: choose source and delay | Ctrl+Alt+Shift+S |
| Open picture in Inspector | Ctrl+Alt+Shift+O |
| Screenshot Inspector | Ctrl+Alt+Shift+I |
| Cancel pending capture | Ctrl+Alt+Shift+X |
| Screenshot active window now | Ctrl+Alt+Shift+F5 |
| Screenshot full desktop now | Ctrl+Alt+Shift+F6 |
| Repeat last selected target | Ctrl+Alt+Shift+F4 |
| Capture global hotkeys configuration | Ctrl+Alt+Shift+H |

Immediate full-desktop capture includes every display. Repeat uses the last source/folder/delay selected in this session; there is no repeat recipe after a fresh launch until you select one. A previously approved automatic-AI setting also applies to screenshots triggered by global keys.

### Global screenshot hotkeys

Open **Capture > Capture global hotkeys**. Select active-window capture, full-desktop capture, repeat-last-target or cancellation, choose Assign and press your preferred combination, then Save. Clear removes a binding. These keys work while Studio is in the tray or another application has focus, provided Windows grants the registration. No global screenshot key is taken by default. An unavailable combination is reported so you can choose another. Safe Mode leaves them inactive. Test your chosen keys with your screen reader and other applications.

### Local OCR and image-grounded AI chat

The Inspector shows the exact image source, hash, file checks and a selectable conversation. **Read text locally** runs the existing offline OCR service. Confidence is reported only when the engine supplies it; OCR availability and recognition accuracy vary.

Choose a **Prompt style**. Screenshot-specific presets cover orientation, controls, text/errors/tables, capture problems, possible sensitive information, alt text and charts. The shared image styles and your custom prompts are available too. **Editable prompt instructions** lets you add detail or replace the preset, and **Your question or additional instructions** accepts a separate question. **Manage prompts** adds, edits or removes reusable prompts in the shared library.

**Before you send a picture.** In Screenshot Inspector, **Ask AI** and **Suggest alt text** require a picture-capable provider under **My own key** with a billing-enabled API key. API charges are separate from a chat subscription. For an offline option, choose **Read text locally**. AI Off and Safe Mode block sending.

Review the picture first. Studio does not automatically hide private details. Asking AI to look for sensitive information sends the picture to that service. If you need to cover something, choose **Edit a copy**, cover the private area with a solid redaction, choose **Save image** and reopen the saved copy with **Capture > Open picture in Inspector**. Check the new picture and filename before asking a question.

The reply appears in the same conversation. Ask follow-ups about that image without capturing again. The image bytes are checked against the original hash before each request. Editing the saved image causes inspection to fail rather than silently answering about a different artifact. You can keep typing while a reply is pending, but a second request waits until the first finishes.

**Save report** exports objective evidence and clearly labeled unverified observations. **Export description** saves a text description and conversation, and **Copy image** copies the PNG to the clipboard. Closing the Inspector cancels unsent chat work; a request already sent may still finish. AI and OCR observations need review even when the file checks pass.

### Optional automatic AI

**Automatically inspect future captures with AI** is off by default. Enabling it asks for separate approval to send every future user-triggered Studio screenshot, including full-desktop captures, to the selected connection. **Use for automatic AI** saves the current prompt instructions for those requests.

Changing the AI in use, or its model, pauses automatic analysis until you approve the new connection. AI Off and Safe Mode override this setting. Clearing the checkbox stops future and queued unsent automatic requests; it cannot recall a request already sent. Capturing remains an explicit user action. The result is available in Screenshot Inspector and the report.

Screenshots do not yet offer scrolling capture or UIA-element selection. Video recording with sound is in "Record a demonstration" below. Release acceptance still requires JAWS, NVDA, Narrator, braille, mixed-DPI and installed/portable testing.

### Worked example: an error dialog for a support request

1. Open the application and error dialog you want to document. Avoid showing passwords, private messages or unrelated personal material.
2. Open Capture screen and choose that named window. If a dialog has its own window entry, choose its title. Use Refresh windows and displays if it is missing; restore minimized windows first.
3. Keep the whole window for the first attempt. Choose an absolute save folder and enough delay to return to the application, then Start capture.
4. Open Screenshot Inspector. Review the source name and file evidence. Read text locally and check that the expected error code and message appear. Missing OCR text might mean recognition failed; it does not by itself prove that the capture is wrong.
5. If you want AI help, choose the text/errors preset, add “Preserve the exact error code; mark uncertain characters,” and enter your question. Ask AI presents the configured destination before sending. Declining leaves the screenshot saved locally.
6. Ask a follow-up such as “Are any buttons or message lines clipped?” The same image is used again. Capture a new image when the application changes; a follow-up does not inspect the live desktop.
7. Save report and Export description. Copy image only when ready to paste it into the intended destination. Review the exported text and image before sharing. The evidence report labels AI/OCR observations as unverified.

### Worked example: review a screenshot before asking AI

1. Press Ctrl+4 for **Choose Your AI**. Select **My own key** with a picture-capable provider. If you prefer to work offline, skip this step and use **Read text locally** in Inspector.
2. Open the picture in Screenshot Inspector. Check that it is the version you intend to send. Choose a prompt, review the instructions, enter your question and activate **Ask AI**.
3. In **Send screenshot to AI**, check the filename, fingerprint, receiving service, model when shown, and endpoint. Read the instructions and conversation that will accompany the image. **No** is the default. Choose it to cancel this request.
4. Choose **Yes** only if you are comfortable sending those details and paying any API charges. Each follow-up asks for approval again and may incur another charge. Closing Inspector cannot recall a request already sent.

Approval for one question does not turn on automatic inspection. If you previously enabled **Automatically inspect future captures with AI**, clear it before capturing private material.

### Customize a reusable prompt and keep the conversation grounded

Choose a built-in style for a starting point. Add your purpose in Editable prompt instructions, for example: “I am writing a bug report. Separate the exact visible error text from your explanation. Describe positions as top/bottom/left/right; do not invent keyboard shortcuts.” Add a separate question such as “What information should I include in my report?”

Edits in the prompt field apply to that request. Use Manage prompts to add or edit a reusable custom prompt in the shared image-prompt library. Choosing another style fills the editor with that style, so save reusable wording through Manage prompts before changing styles. Use for automatic AI explicitly saves the current instructions for future automatic requests; editing a manual question does not grant automatic-sharing consent.

Follow-ups include earlier observations about the current image. A provider may misunderstand the text or layout. Ask it to identify uncertainties and verify important strings locally. Replacing or editing the PNG changes its hash; reopen it as a new review artifact instead of continuing under the old verification.

### What the evidence proves

The PNG is the saved screenshot. The same-named verification JSON is machine-readable; the verification Markdown is readable text. A description export contains file evidence and recorded observations. Full decode, dimensions and SHA-256 establish that the saved image is decodable and identify its bytes. They do not establish privacy, completeness, visual quality, accessibility or that the intended dialog is visible. “Uniform pixels” can indicate an empty-looking result; it cannot identify every protected or failed capture.

AI and OCR findings are separate from objective checks. AI does not automatically fix, redact, annotate or publish an image. This milestone exports PNG; JPEG conversion, editable annotation layers and comprehensive evidence bundles are still pending.

### Screenshot troubleshooting

- **The window is not listed.** Restore it, then Refresh windows and displays. If it still cannot be captured, read the failure rather than choosing a broader source accidentally. Protected or GPU-rendered content can remain blank.
- **The guided region moved or changed.** Keep the source still, refresh and choose it again. Repeat last selected target retains the prior recipe; it does not authorize capturing a newly positioned region silently.
- **The plan says a region cannot be captured.** Choose Whole source or the whole named window. Advanced users can correct the bounds. A window partly beyond the desktop may be unsuitable as a desktop region.
- **The image is clipped or contains an overlay.** Capture the whole named window, dismiss the unrelated overlay, or deliberately select a different source and capture again. A half-region is not a content-aware crop.
- **OCR is unavailable or inaccurate.** Check the shared offline OCR support and try clearer/larger source text. Confidence is not supplied by every engine. Optional image-capable AI can help, but requires sharing approval and is not proof.
- **AI fails.** Check AI Off, Safe Mode, the shared endpoint/key/model and whether the model accepts images. The PNG remains available even when AI fails. No provider is silently substituted.
- **Automatic AI has paused.** The approved provider, model or endpoint may have changed. Review the new destination and explicitly approve it. Turning automatic mode off stops future/unsent work; it cannot recall a sent request.
- **A global hotkey does nothing.** Confirm it was assigned and Windows reported registration success. Safe Mode leaves global keys inactive. Another application or screen reader may own the combination; choose and test another.

### Completion status and next steps

The full screenshot PRD is not complete. UIA control selection, content-aware regions, scrolling/sequence capture, comparison, named workspaces, keyboard crop/zoom, annotation/redaction and Capture and Dictate remain. Actual JAWS/NVDA/Narrator/braille usability, mixed-DPI hardware, live-provider privacy and installer/portable acceptance also remain. Video demonstrations with sound, the Studio Mixer, picture making, YouTube videos, asking AI about a video and live broadcasting each have their own section below.

## Record a demonstration (unreleased)

This records what you are showing and what you choose to let people hear, as one MP4 video you can post or send, or as a sound file when there is no picture. It is built for a presenter who cannot see the screen: everything is set up from lists and check boxes, you hear one summary before you start, and afterwards you are told what is actually in the file, not what Studio meant to put there.

Open **Capture > Record a demonstration...** (Ctrl+Alt+Shift+V). The window goes from top to bottom in the order you decide things: what to record, which sounds go in, the camera, the picture and the file, and then Check.

### The short version

1. Open the program you want to demonstrate.
2. Press Ctrl+Alt+Shift+V. Choose that program under **Target**.
3. In **Sound sources**, put in what people should hear: usually the program's own sound and your microphone. Your screen reader is left out unless you put it in.
4. Press **Check** and listen to the summary. Fix anything it calls Stop.
5. Press **Start recording**. Studio counts down, hides itself, and records.
6. Press Ctrl+Alt+Shift+V (or a system-wide key you assigned) to stop. You hear what was saved and whether it checked out.

### What to record

Two check boxes decide the picture, and the Sound sources list decides the sound. Any mix works:

| You want | Include the screen picture | Include the camera picture | Sound sources |
|---|---|---|---|
| A software demonstration | On | Off | Program sound, microphone |
| A demonstration with your face in a corner | On | On | Program sound, microphone |
| A talking-head video | Off | On (Camera only) | Microphone |
| A podcast or voice-over | Off | Off | Microphone, any programs |
| A silent screen video | On | Off | Nothing |

- Both pictures off gives a sound-only file. Choose the kind under **Sound-only file format**: M4A for most uses, MP3 to play anywhere, WAV or FLAC to keep every detail, or Opus for the smallest speech files.
- A picture with no sound source: **Give a video with no sound a silent soundtrack** is on by default, because some websites refuse a video without one. Turn it off for no soundtrack at all.
- If nothing at all is chosen, the check says so and recording cannot start.

**Target** is a named window, one display or the full desktop, from the same list Capture screen uses. It applies only when the screen picture is on. A named window is selected first when there is one. A window recording records that window's area of the screen, so anything that covers it, such as a notification, is recorded too, and if you move the window the recording does not follow it. If that matters, record the display instead. **Refresh windows and displays** brings the list up to date after you open or close a program.

### Which sounds go in

**Sound sources** is a list. Each row says either "In the recording" or "Left out", and Space switches the row you are on. Nothing on this list changes what you hear; it only decides what is recorded.

- **The program's own sound** (for example "msedge sound") is in by default when you chose a window. It is that program's sound and nothing else, so your screen reader is not in it. Windows records it directly from the program, so it does not matter which sound card the program plays on, or whether you have muted it for yourself.
- **System sound** is everything your computer plays. It starts left out. With **Leave the screen reader out of system sound** checked, which is the default, Studio records everything except your screen reader. Studio's own sounds are switched off while it records the system and come back when you stop.
- **Microphone** starts left out, every time. Studio never remembers that it was on, so you never record your voice by accident. Choose which microphone under **Microphone device**, and under **Microphone channels** whether to record input 1, input 2 or both inputs mixed; use one input when your interface has the microphone plugged into only that one. **Microphone sound...**, the button after it, sets how your voice sounds in recordings and when you broadcast: gain, a rumble filter below 80 hertz, a gate that turns the sound down between phrases (never off), a compressor, and a limiter so a shout cannot distort. The rumble filter and limiter are on to begin with; the rest are off. Each number follows its part's check box and is always reachable with Tab; F1 says which part it belongs to. Changes are heard at once by a microphone already recording or live. **OK** saves them for every recording and broadcast after; **Cancel** or Escape puts back what was there. It is the same window as QUILL Capture's. If another QUILL app is dictating, the check tells you which one.
- **Screen reader speech** (for example "JAWS speech") starts left out. Putting it in asks you to confirm, because everything your screen reader says while you record ends up in the file. While it is in, Studio stops talking to you through it except to report a failure; confirmations become sounds instead.
- **Add a program's sound...** adds any other program that is playing sound, such as a media player, as a row of its own. The same list ends with **Everything playing on** each sound card, to record all a card plays, such as your headphones. If your screen reader speaks on that card, its speech is recorded too, and the check says so. **Remove program** takes a row off again.

**Level of the selected source** sets how loud that row is in the recording, from minus 60 to plus 12 decibels. A level of 0 leaves it as it is. Lower a loud program by 6 to 10 decibels so your voice stays on top.

**Professional audio interfaces (ASIO).** See "ASIO sound cards" below. Once it is on, your interface's inputs appear under **Microphone device** with "(ASIO)" after the name.

### The camera

Check **Include the camera picture** to record your camera as well. Choose the camera, which corner it goes in (or **Camera only**, which records the camera instead of the screen picture), and how big it is.

**Check camera framing...** (Ctrl+Alt+Shift+C, or the button in this window) opens the camera and tells you, as you move, whether your face is in view: "No face in view", "Face in view, centred", or which way to go, such as "move a little to your left", "move back from the camera" or "tilt the camera down or sit up taller". Directions are from your side of the camera. If they send you the wrong way, your camera gives a mirror image: check **The camera gives a mirror image**. Face detection is the one built into Windows and runs on this computer. Nothing is recorded, saved or sent anywhere while you check.

With **Tell me when my face leaves the camera view** checked, Studio says so during the recording, and again when you are back. A camera takes a moment to send its first picture, and its first pictures can be dark, so Studio says nothing about your face until the camera has been sending pictures for about a second and a half. If your screen reader's speech is being recorded, Studio adds a marker instead of speaking, so the announcement does not end up in the video.

If the face detector stops answering, Studio starts a fresh one. After three failures in a row it says "Face detection stopped answering, so framing advice has stopped": close the camera check and open it again, or restart the computer if it keeps happening.

Tips for good framing: sit an arm's length from the camera, put a light in front of you rather than behind you, and run the framing check with the same lighting you will record in.

### The picture and the file

- **Frame rate** is 30 frames a second unless you choose 15, 24 or 60. 30 suits software demonstrations; 60 makes fast movement smoother but makes bigger files and works the computer harder.
- **Maximum picture size** can scale a large screen down to 1080p or 720p. Smaller pictures make smaller files and help a slower computer keep up.
- **Include the mouse pointer** is on by default.
- **Countdown** is how many seconds Studio counts aloud before it starts, so you have time to move to the program you are demonstrating.
- **Save in** is your Videos folder, in a QUILL Studio folder, unless you choose another one. The name is "Demo -", the target, and the date and time. An existing file is never replaced.
- **Sound tracks** is **One mixed track** (the default), **Separate tracks**, or **Both: one mixed track and separate tracks**. With either of the last two, each sound source is also saved as its own WAV file beside the video, such as "Demo - Track 2 - Microphone.wav". Every track starts at the same moment as the recording and lasts exactly as long, silent where its sources were, so they line up in any multitrack editor, including QUILL Studio. The video always keeps its mixed sound. (This was **Also keep each sound source as its own WAV file**; that setting becomes Both.)

### Keeping the computer awake and notifications quiet

**Keep the computer awake while recording** and **Turn on Do Not Disturb while recording** are both on unless you turn them off. The first stops sleep, the screen turning off and the screen saver. The second silences Windows notifications so none slides into the picture or the sound. When you stop, both go back to exactly how they were: if Do Not Disturb was already on, it stays on. If Studio or the computer stops in the middle, Do Not Disturb is put back the next time Studio starts. If Windows does not let Studio change Do Not Disturb, the check tells you, so you can turn it on yourself from the Windows notification centre.

Studio keeps its own windows out of the recording. Windows does that by hiding them from capture, which can also hide them from a magnifier and from screen sharing. If you use a magnifier, or share your screen during a recording, check **Let magnifiers and screen sharing see the Recording status window**. The window is then recorded too if it is inside what you record, so put it on another display or outside the window you record. The check reminds you when this is on.

### Check, then start

Press **Check**. It takes a few seconds: Studio takes a trial picture, records three seconds of the screen at your settings to see whether the computer keeps up, opens each sound source briefly, looks for the camera, and checks FFmpeg, the folder and its free space, whether the computer is on battery, and whether Windows Update is waiting to restart it.

The result lands in the **Check result** field and your screen reader reads it once. It says what will be recorded, which sounds are in and which are left out (always naming your screen reader), where the file goes, and then every problem:

- **Stop** means it cannot record until you fix it, for example no folder, no FFmpeg, or nothing chosen to record.
- **Warn** means it can, but something might spoil it. Examples: a microphone that is delivering pure digital silence because Windows privacy settings are blocking it; the trial recording dropped frames; the computer is on battery; a Windows Update restart is waiting; free space runs out in a stated number of minutes; your screen reader may be on a sound card you chose to record.

When nothing says Stop, press Enter in the result field, or **Start recording**. If you change anything after the check, Studio asks you to check again.

**Record a quick test** records with exactly these settings to a temporary file, for as long as **Test length, seconds** says (5 seconds to 10 minutes, so a longer test is a full rehearsal), checks it the same way as a real recording, and lets you play it. The test file is deleted when you close its window.

### Before a long recording

An hour-long demonstration is a big investment. Before you start one:

1. Plug the computer in. The check warns on battery and says how many minutes it thinks are left.
2. Restart first if the check says Windows Update is waiting. An update restart in the middle ends the recording.
3. Make sure the check's free-space estimate is well over your planned length. Studio warns two minutes before space runs out and stops and saves before it does, but it cannot make more room.
4. Record a quick test of two or three minutes with the real programs, microphone and camera, and play it back. Listen for your voice level against the program's sound.
5. If the trial dropped frames, lower **Frame rate** or **Maximum picture size**, close other heavy programs, and check again.
6. Assign system-wide keys (see "While you record") so you can pause, mark and stop without coming back to Studio.
7. Add a marker (Ctrl+Alt+Shift+B) at each new topic. Markers become YouTube chapters later and make the recording easy to navigate.

### While you record

Studio hides itself, keeps its own windows out of the picture, puts "Recording" at the front of its title, and shows a small **Recording status** window that does not take focus. Focus stays in the program you are demonstrating. You hear "Recording started"; stopping says "Recording stopped" before Studio saves and checks the file.

When you start, pause, mark, mute or stop from a menu or the tray icon's menu, Studio waits until the menu has closed and your screen reader has said where focus went, then speaks. The sentence is not cut off, and the status bar shows it at once.

| Action | In Studio | Notes |
|---|---|---|
| Record a demonstration, or stop and save | Ctrl+Alt+Shift+V | |
| Pause or resume | Ctrl+Alt+Shift+P | A pause is a gap in the file, not a frozen picture |
| Add a marker | Ctrl+Alt+Shift+B | Saved beside the video as a markers file and a CUE sheet |
| Mute or unmute the microphone in the recording | Ctrl+Alt+Shift+U | The microphone stays open; the muted stretch is marked |
| Recording status | Ctrl+Alt+Shift+T | Elapsed time, sounds in and the device behind each, screen reader in or out, dropped frames, space left |
| Where Is the Sound? | Alt+Shift+A | Where Studio plays, the recording, the microphone and whether it is connected |
| Show the Recording status window | Ctrl+Alt+Shift+W | |
| Emergency stop and save | Ctrl+Alt+Shift+End | A second stop key, in case one is swallowed |
| Discard this recording | Ctrl+Alt+Shift+Delete | Asks before deleting anything |
| Recover unfinished recordings | Ctrl+Alt+Shift+N | |

Recording status names the microphone and sound card behind each sound, for example "sound: Microphone (USB Audio) and System sound". When one of them is disconnected, that comes first: "Microphone (USB Audio) disconnected, recording silence". Silence goes into the recording until the device is back.

**Capture > Where Is the Sound?** (Alt+Shift+A) answers the wider question, once: a recording first, with where its sound comes from; a live broadcast; the microphone a recording takes and whether Windows lists it as connected; where Studio's players and previews play (the device Windows gives Studio; Studio Mixer's Programs tab can move it); and another QUILL program that is listening on the microphone. A chosen microphone is not proof of what was recorded: **Record a quick test** in Record a demonstration plays back what actually went in.

Those keys work while Studio has focus. While you are demonstrating, focus is somewhere else, so assign system-wide keys: **Assign keys** in the Record a demonstration window, or **Capture > Capture global hotkeys...**. None is assigned for you, because a system-wide key takes that key away from every other program. Until you assign some, use the tray icon's menu, which has Stop and save, Pause, Add a marker, Recording status and the status window, and acts without bringing Studio back into the picture.

If something goes wrong while you record, you hear it once and it is marked at that moment:

- The window you are recording closes: the recording stops and saves what it has.
- A program or your screen reader quits: Studio notices within two seconds, and that sound is silent until the same program starts again, when you hear that it is back.
- Your screen reader restarts while it is left out of system sound: system sound is muted at once, so the new screen reader is never recorded, and comes back once the new one is left out too.
- A sound card you are recording is unplugged or changes format: silent until the same card comes back, and then reopened.
- A microphone is unplugged: silent until the same microphone comes back. A different microphone is never swapped in.
- Sound stops arriving, or a microphone overflows: you hear it the first time, and the check report counts every time.
- The display changes: the recording pauses.
- The screen capture, the camera or one sound source stops: you hear which one, and everything else keeps recording. The result is Needs review and names it. Studio stops and saves only if nothing is left recording.
- The disk runs low: a warning at two minutes left, then a stop and save before it runs out.

**When a program, your screen reader or a sound card goes away.** Thanks to Tony Gebhard (TG Studios), who wrote TG Drop Deck (MIT licence, [github.com/tonygeb23/tg-drop-deck](https://github.com/tonygeb23/tg-drop-deck)) and published the measurements that showed us how Windows behaves here:

- If a program you are recording quits, Studio says so within a couple of seconds, marks the gap, and picks the program up again when it starts again.
- If your screen reader is left out of the recording and it restarts, its sound is muted at once and that is said, and the recording goes on leaving the new copy out. Your reader never gets into the recording in the meantime.
- If the sound card you record system sound from disconnects or changes its settings, Studio says which device, keeps silence in its place, and reopens it when it comes back.

### When you stop

Studio joins the pieces, mixes the sounds at your levels, adds the camera picture, and then checks the finished file on its own, without trusting anything it measured while recording: one picture stream and one sound stream, the right length and frame count, clean decoding at the start, middle and end, no long black stretches, colour tagged as BT.709 so every player shows it the same way, and each sound source actually present. You hear one sentence, for example "Demonstration saved, 2 minutes 41 seconds, 1920 by 1080 at 30 frames a second. Picture and sound checked. msedge sound and Microphone present; screen reader left out."

The result is **Verified** when every check passed, **Needs review** when it plays but something may be spoiled, or **Failed** when a stream is missing or it does not decode, in which case the recorded pieces are kept so nothing is lost.

The result window lists every check, and has buttons to (after you close it, the sentence and **Open Folder** are still in **Activity**, Shift+F9):

- play the file, open its folder, or copy its path;
- **Inspect a frame...** in the Screenshot Inspector;
- **Ask AI about this video...** (see "Ask AI about a video");
- **Make captions and a transcript**: Studio transcribes the speech on this computer with the speech recognition you already use for captions, and saves SRT and VTT captions and a plain transcript beside the file. Nothing is sent anywhere;
- **Make a video with a picture...**, for a sound-only recording (see "Make a YouTube video from a picture and sound").

### What is saved

Beside each recording:

- the video (MP4) or sound file;
- a readable report and a JSON report of the checks;
- a markers file and a CUE sheet with the same name (such as `Lesson 3.cue`), when you added markers. Opening the recording in the Chapter Workbench offers the CUE sheet's marks as chapters;
- one WAV file per sound source, when you asked for them;
- captions (SRT and VTT) and a transcript, when you made them.

### Recovering an unfinished recording

If Studio or the computer stops in the middle of a recording, nothing is lost
up to that point: Studio records in short pieces as it goes. The next time
Studio starts, its status line names the recording, when it started and how
much was captured. The same set is spoken once, rather than announced again at
every launch.

Choose **Capture > Recover unfinished recordings** (Ctrl+Alt+Shift+N). Each
offer is named by the recording you chose: **Finish** joins, checks and saves
it; **Discard** asks before permanently deleting its recorded pieces; **Skip**
leaves it for later. A recording that was already saved but failed its check is
not saved as a duplicate. If finishing fails, the pieces stay and the command
can try again.

### Worked example: a screen reader demonstration for a blog post

You want to show how to fill in a web form with your screen reader, with your voice explaining and the screen reader audible.

1. Open the form in your browser.
2. In Record a demonstration, choose the browser window under **Target**.
3. In **Sound sources**: leave the browser sound in, put **Microphone** in, and put your screen reader's speech in, confirming when asked. Set the browser to minus 6 decibels.
4. Turn the camera off. Leave **Keep the computer awake** and **Do Not Disturb** on.
5. **Assign keys** for stop and marker, for example Ctrl+Alt+Shift+F11 and Ctrl+Alt+Shift+F12, so they work from the browser.
6. **Check**, then **Record a quick test** of 20 seconds and play it. Your voice and the screen reader should both be clear.
7. Start recording, demonstrate, add a marker at each step of the form, and stop.
8. In the result window, choose **Make captions and a transcript**, then post the video with its captions file.

### Worked example: a podcast episode with no picture

1. Turn off both **Include the screen picture** and **Include the camera picture**.
2. Choose **Sound-only file format**: MP3 for a podcast feed.
3. Put **Microphone** in. If a guest calls in on Zoom or Teams, add that program's sound with **Add a program's sound...**, so you record the guest without your screen reader or other programs.
4. Check, record, and stop. The result is an MP3 beside its report.
5. To put it on YouTube, choose **Make a video with a picture...** in the result window.

### Recording troubleshooting

- **The check says the microphone is silent.** Windows privacy settings may be blocking microphone access for desktop apps. Open Windows Settings, Privacy and security, Microphone, and allow desktop apps. Or another program has the microphone in exclusive mode; close it.
- **The check says frames were dropped.** Lower the frame rate or picture size, close heavy programs, and plug in the computer.
- **My screen reader is in the recording and I did not want it.** Check which rows are in. "Everything playing on" a sound card includes your screen reader if it speaks on that card; use the program's own sound or System sound with "Leave the screen reader out" instead.
- **A covering window is in the video.** A window recording records the window's area of the screen. Bring the window to the front, turn on Do Not Disturb, or record the whole display.
- **My stop key does nothing.** Studio's own keys work only while Studio has focus. Assign system-wide keys, or use the tray icon's menu.
- **The result says Needs review.** Open the result window's list of checks: it says which check did not pass, such as a long black stretch, a sound source that was silent throughout, or a stream that stopped early, such as the camera.
- **Do Not Disturb did not turn on.** Some Windows editions and policies do not allow it. Turn it on yourself before you start.

### What this does not do yet

A window recording follows the window's area of the screen rather than the window itself, so a covering window is recorded and moving the window is not followed. There is no trimming or editing, no click highlighting, and no virtual camera. Real screen-reader, braille and hardware acceptance runs are still to be done.

## Narration from Scribe for Documents

QUILL Studio can start a book from a document. Scribe for Documents, a
service from Pneuma Solutions, reads the document aloud with a natural voice
and sends back MP3 audio and a DAISY book. Studio then writes the
document's headings into the MP3 as chapter markers, and the narration is
ready to open in the Chapter Workbench, where you edit it, run the loudness
check and export M4B like any book. This part of Studio is Powered by Scribe
for Documents.

Nothing leaves your computer until you say so. Before each upload Studio
shows you what will be sent, and where, and waits for you to press **Send
and Convert**.

### Where it is

Studio has no File menu, so the command is in the Studio menu.

| Menu | What is there |
|---|---|
| **Studio > Narration from Scribe for Documents...** | Choose a document to be read aloud |
| **Studio > Scribe for Documents** | Conversions on This Computer, Documents in My Scribe Account, Scribe Status, Repeat Last Scribe Message, Scribe for Documents Options |

### Signing in

The first time you use a Scribe command, your browser opens at Scribe's
own sign-in page, and you hear "Your browser is open at Scribe for
Documents. Sign in there, then come back to QUILL Studio." Sign in, come back, and
press **Continue**. One sign-in covers every QUILL app on this computer, and
QUILL Studio never sees your Scribe password. You use your own Scribe account and
pay Scribe for your own pages; a new account has 100 free pages.

### Making a narration, step by step

1. Choose **Studio > Narration from Scribe for Documents...**, or press
   Alt+Shift+F6.
2. Choose the document, here "Lecture Notes.docx".
3. The Convert dialog opens on **What will be sent**. Read it, then press
   Tab. **MP3 audio** and **DAISY (text and audio)** are checked: the MP3 is
   the narration, and the DAISY book is where the chapter times come from.
4. Choose a **Voice** (Play Sample plays it) and a **Speed**.
5. Press **Send and Convert**. You hear each stage once.
6. When it is done you hear one sentence, for example: "Scribe for
   Documents made Lecture Notes.mp3 and Lecture Notes.zip in
   Documents\Scribe for Documents\Lecture Notes, with 12 chapter markers.
   Open it from the Conversions on This Computer window."
7. Open **Studio > Scribe for Documents > Conversions on This Computer**
   (Alt+Shift+F7), choose the row and press Enter, or press **Next
   Steps...** and choose **Open in the Chapter Workbench**.
8. The Chapter Workbench opens with a chapter for each heading. Edit the
   chapters, run the loudness check, and export M4B as you would any book.
   When you close the Workbench you are back where you were.

### Why it does not open by itself

The Chapter Workbench is a window you work in until you close it, and a job
finishing in the background never opens a window over what you are doing.
So the result is always one sentence, and you open it when you are ready.

### When there are no chapter markers

Scribe's DAISY book keeps a separate audio file for each part of the
document, and the MP3 is those parts one after another. Studio adds up the
parts' lengths to find where each heading starts in the MP3, and puts a
chapter marker there.

Studio writes markers only when it can trust them: the DAISY audio, added
up, is as long as the MP3. Otherwise the sentence says why, inside the same
result sentence, for example "with no chapter markers, because the DAISY
timings do not match the MP3". The MP3 still opens as one chapter, and the
Workbench can propose chapters from its silences.

When you open the narration from Conversions on This Computer, you hear "Opening the
Chapter Workbench." and the Workbench opens straight away, with focus in it.

### Keys and commands

| Command | Menu | Key | What it does |
|---|---|---|---|
| Narration from Scribe for Documents | Studio | **Alt+Shift+F6** | Chooses a document to be read aloud as a narration |
| Conversions on This Computer | Studio > Scribe for Documents | **Alt+Shift+F7** | Every Scribe job on this computer, and what it is doing |
| Documents in My Scribe Account | Studio > Scribe for Documents | **Alt+Shift+F8** | Your documents on Scribe, and the Trash |
| Scribe Status | Studio > Scribe for Documents | **Alt+Shift+F9** | Says what the running job is doing, once |
| Repeat Last Scribe Message | Studio > Scribe for Documents | **Alt+Shift+F10** | Says the last Scribe message again |
| Scribe for Documents Options | Studio > Scribe for Documents | **Alt+Shift+F11** | Sign in or out, your account, the download folder, how much is spoken |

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

### Troubleshooting

When something goes wrong, you hear one sentence that names Scribe for
Documents and the file, and usually Scribe's own reason. QUILL Studio adds a code,
such as QUILL-SCRIBE-PAGES, which you never hear. It is in the Details box in
Conversions on This Computer and in **Copy Details**, for when you ask for help.

| Code | What you hear | What to do |
|---|---|---|
| QUILL-SCRIBE-SIGNIN | "Your Scribe for Documents sign-in has ended. Conversions are paused until you sign in again." | In Conversions on This Computer, press **Sign In...** on the job. It carries on when you are signed in. |
| QUILL-SCRIBE-SIGNIN-LOCAL | That no port could be opened to receive the sign-in, or that the browser could not be opened | Allow QUILL apps in your security software, then **Try Again**. Or press **Copy Sign-in Link** and paste it into any browser. |
| QUILL-SCRIBE-PAGES | "Scribe for Documents could not convert Notes.pdf:", Scribe's message, then "Use Buy Pages in the Conversions on This Computer window, then Retry." | Press **Buy Pages**, buy pages in your browser, then **Retry**. Without pages, Scribe still makes a free preview of the first two pages. |
| QUILL-SCRIBE-PASSWORD | "Notes.pdf needs its password. Open the Conversions on This Computer window to enter it." | Press **Enter Password...** on the job. After three wrong tries, press **Retry** for three more. |
| QUILL-SCRIBE-BUSY | "Scribe for Documents asked QUILL Studio to slow down; trying again in a minute." | Nothing. QUILL Studio waits a minute and carries on. |
| QUILL-SCRIBE-NOTDOC | "Scribe for Documents cannot convert Data.xml: it takes PDF, pictures, Office, OpenDocument, text, EPUB and MOBI files, not web pages." | Save the file as Word or PDF and send that. |
| QUILL-SCRIBE-TOOBIG | "Video.pdf is 612 MB. Scribe for Documents takes files up to 500 MB." | Split the document, or save a copy with smaller pictures. Nothing was sent. |
| QUILL-SCRIBE-GONE | Scribe's reason; the row says "No longer in your Scribe account" | Press **Remove from List**, and convert the file again if you need it. |
| QUILL-SCRIBE-OFFLINE | "Reconnecting to Scribe for Documents; your conversion is still running there." | Nothing, usually. QUILL Studio reconnects by itself without uploading again, and says nothing when it is back. |
| QUILL-SCRIBE-SAVE | That the download folder is not writable or could not be made | Free some space or choose another **Download folder** in Options, then **Retry**. No more pages are used. |
| QUILL-SCRIBE-OFF | "Scribe for Documents is disabled in Safe Mode." | Start QUILL Studio normally. Nothing was queued. |
| QUILL-SCRIBE-FAILED | "Scribe for Documents could not convert Notes.pdf:" and Scribe's reason | Press **Retry**. If it fails again, press **Copy Details** and send that to support. |

### Questions people ask

**Does QUILL Studio send anything without asking?** No. Every upload needs **Send
and Convert** in the Convert dialog, which first says exactly what will be
sent and where. There is no "don't ask again".

**Will a second format cost more pages?** No. Pages are charged once for each
document. Use **Download Formats...** in Documents in My Scribe Account for another
format of a document already in your account.

**Can I use QUILL Studio and QUILL at the same time?** Yes. Every QUILL app on this
computer shares one sign-in, one queue and one Options window. Only one
sends at a time, and only the app running the job speaks; the others show
the same rows quietly. If another QUILL app is running the job, the result
sentence ends "Open it from the Conversions on This Computer window."

**Can I stop a conversion?** Scribe cannot be stopped once it starts.
**Cancel Waiting** stops QUILL Studio waiting and downloading, and says so.

**What happens if I close QUILL Studio during a conversion?** Nothing is lost. The
next QUILL app to start downloads what was made and tells you once.

**Where is the privacy information?** In Scribe for Documents Options, under
**Powered by Scribe for Documents**, and in the QUILL user guide's Scribe for
Documents chapter: where documents go, how long they are kept, and how to
delete them.

**Is Scribe's voice the same as Studio's own voices?** No. Scribe reads the
document on Pneuma's computers with its own voices; Studio's Narrate
Documents uses the voices on your computer and sends nothing anywhere.

### F1 in the Scribe windows

| Window | What F1 tells you |
|---|---|
| Convert with Scribe for Documents | What is sent and where, the formats, the settings, and the pages it uses |
| Conversions on This Computer | The jobs, their stages, and every command on a job |
| Documents in My Scribe Account | Your documents and the Trash, and what each button does |
| Scribe for Documents Options | The family's one set of Scribe choices |
| Sign In to Scribe for Documents | Signing in on Scribe's own page, in your browser |
| Password for Notes.pdf | A PDF's password, used once and never saved |


## The Studio Mixer (unreleased)

**Capture > Studio Mixer...** (Ctrl+Alt+Shift+M, or **Mixer: sounds you hear** in the Record a demonstration window) changes what *you* hear, not just what is recorded. It does what the Windows volume mixer and sound settings do, in one window you can use entirely from the keyboard. It has two tabs; Ctrl+Tab moves between them.

### Programs

The list has every program playing sound, with whether you hear it, how loud it is, whether it is playing now, and which sound card it plays on.

- **Space** mutes or unmutes the program you are on.
- **Volume** sets it from 0 to 100 percent: Up and Down move by 1, Page Up and Page Down by 10.
- **Sound card** moves the program to another card, exactly as Windows Settings does. Choose **Windows default** to send it back. Windows remembers these choices for the next time the program runs.

A program has to be playing, or have played, to appear and to be moved: Windows only knows about a program's sound once it has made some.

### Devices

The list has your playback and recording devices.

- **Make default** makes the selected device the one Windows uses for most sound.
- **Make communications device** makes it the one calls use, such as Zoom and Teams.
- For a microphone, **Recording level** and **Mute this input** set how it records for every program.

### Worked example: your screen reader in the headset, everything else on the speakers

1. Set your headset as the Windows default so your screen reader uses it.
2. Open the Studio Mixer and, on Programs, select your browser.
3. Under **Sound card**, choose your speakers. The browser now plays on the speakers while your screen reader stays in your headset.
4. Lower the browser's **Volume** if it is too loud.

A program muted in the mixer is silent for you and in any recording of the system sound. A recording of that program's own sound still has it, because that is taken directly from the program.

## ASIO sound cards (unreleased)

If you have a professional audio interface with an ASIO driver, Studio can record from its inputs with the lowest delay.

1. Open **Studio > Preferences...** (Ctrl+,).
2. Turn on **Use ASIO sound cards**.
3. Restart Studio.

The interface's inputs then appear under **Microphone device** in Record a demonstration, listed first, with "(ASIO)" after the name. Most ASIO drivers let only one program use the interface at a time, so close other audio programs first. The setting is off by default because a faulty ASIO driver can stall the program that loads it. If Studio misbehaves after you turn it on, turn it off again and restart Studio.

## Make a picture with AI (unreleased)

**Capture > New picture with AI...** (Ctrl+Alt+Shift+J) makes a picture from your description, such as a cover for a podcast or the picture for a YouTube video. You describe it in words and change it in words; you never have to see it.

Choose a supported image provider under **My own key** and configure a billing-enabled API key. Local picture review is available without an account.

### Making the first picture

1. In **Describe the picture, or the change you want**, describe the whole picture: the subject, the style, the colours, and any words on it exactly as they should be written.
2. Choose **Shape**: wide for a YouTube video (16 by 9), square for a cover or social post, or tall for Shorts or a phone (9 by 16).
3. Press **Make the picture**. Studio asks first, naming the provider, model and address the description goes to, and that charges may apply.

Studio saves the picture in **QUILL Studio Pictures** beside your recordings folder. Choose **Inspect selected version** to read text locally or approve a separate question about the result.

### Making another version

Add instructions such as “make the background darker” and press **Make another from text**. The generator receives the accumulated text. Choose **Compare with first version** to measure pixel changes locally, or **Inspect selected version > Edit a copy** to edit the selected pixels. **Make a video with this picture** uses that specific version.

### Privacy and cost

Your description is sent to the provider you approved; nothing is sent until you press the button and approve. Picture making is charged by most providers per picture. AI off and Safe Mode both stop picture making.

### Worked example: a podcast cover

1. Describe: "A square podcast cover. A vintage microphone in warm gold light on a deep blue background. The words QUILL Talk in large white letters across the top."
2. Shape: Square. Make the picture.
3. Choose Inspect selected version and review the result. If it says the words read "QUIL Talk", type "the title must read QUILL Talk, spelled Q U I L L" and make the change.
4. When the description matches what you want, choose **Make a video with this picture...** to pair it with your episode.

## Make a YouTube video from a picture and sound (unreleased)

**Capture > Make a YouTube video from a picture and sound...** (Ctrl+Alt+Shift+Y) turns a recording or any audio file into a video YouTube accepts, showing a picture for the whole length. The sound goes in exactly as it is.

To record new sound first, use Record a demonstration with the screen and the camera turned off. When that finishes, its result window has **Make a video with a picture...**, which opens this window with the sound already filled in.

- **Picture** and **Sound**: type a path or use the Browse buttons. The picture can be PNG, JPEG, WebP or BMP, and defaults to your last screenshot. It is fitted to the video, never stretched; any space left over is black.
- **Shape**: YouTube video (1920 by 1080), square (1080 by 1080) for social posts, vertical (1080 by 1920) for Shorts, or the picture's own size.
- **A slow zoom on the picture** makes the picture move gently closer through the video, so it does not look frozen.
- **Show a sound wave along the bottom** adds a white wave that moves with the sound, so viewers can see that sound is playing.
- **Use the recording's markers as chapters** is available when the sound came from a recording with markers. YouTube shows chapters only when there are at least three, ten seconds or more apart, starting at 0:00, so Studio keeps the ones that qualify and adds a "Start" chapter at 0:00 when needed.
- **Title** and **Description** are what viewers see.

Press **Make the video**. The video is saved beside the sound as "name - video.mp4" and checked the same way as a recording. A text file beside it ("name - video.youtube.txt") holds the title and the description with chapter timestamps, ready to paste into YouTube's upload page.

### Uploading to YouTube

1. On YouTube, choose Create, then Upload videos, and choose the "name - video.mp4" file.
2. Open "name - video.youtube.txt". Paste its title into the title field and the rest into the description. The chapter times in the description become YouTube chapters.
3. If you made captions for the recording, upload the SRT file under Subtitles.

Studio never uploads anything itself.

## Ask AI about a video (unreleased)

**Capture > Ask AI questions about a video...** (Ctrl+Alt+Shift+K), or **Ask AI about this video...** in a recording's result window, lets you ask what is on screen in a video: whether a dialog appeared, whether the text was readable, what a viewer sees at a given moment.

1. **Video**: the file to ask about; **Browse...** to choose one.
2. Choose **The whole video**, or **A stretch of it** and set **From** and **To** in minutes and seconds, written like 1:05.
3. **Number of frames**: how many pictures to take across that stretch: 4, 6, 9, 12 or 16. Fewer frames are drawn bigger, so the AI can read small text better: 4 frames are each 960 pixels wide, 16 are 512. More frames see more moments, but each is smaller.
4. **Include the transcript of that stretch**, when captions exist beside the video, adds what was said in the same stretch.
5. Press **Prepare the question**.

Studio takes the frames at even times across the stretch, lays them out as one picture with each frame's time written on it, and opens the same conversation window as the Screenshot Inspector, with a question already describing the picture. Ask your own question, and follow-ups after it. Nothing is sent until you approve it, to the AI chosen in Choose Your AI, and Safe Mode blocks it as it blocks screenshot AI. Answers cite the times of the frames they rely on, so you can go to that point in the video.

The AI sees only the frames, not the moving video, so something that appears and disappears between two frames can be missed. Ask about a shorter stretch to look more closely. The AI is told to quote text only where it can read it clearly and to say when it is too small, rather than guess; check anything important against the transcript or a frame in the Screenshot Inspector.

### Worked example: did the error message show?

1. After recording, choose **Ask AI about this video...** in the result window.
2. Choose **A stretch of it**, from 2:10 to 2:40, with 12 frames.
3. Ask: "Is an error dialog visible in any frame? If so, quote its text and give the frame time."
4. Follow up: "Is any text cut off or too small to read?"

## Broadcast live to Icecast or SHOUTcast (unreleased)

**Capture > Broadcast live...** (Ctrl+Alt+Shift+G) streams a show to your own Icecast or SHOUTcast server, the kind internet radio stations use. You decide exactly what listeners hear, separately from what you hear and from any recording.

You need a server: one you run, or one from a streaming host. Your host gives you the address, port, mount or stream number, and the source password.

### Server

- **Server type**: Icecast or SHOUTcast.
- **Server address**: such as stream.example.org, without http.
- **Port**: as your host gave it, often 8000.
- **Mount (Icecast)**: such as /live. **Stream number (SHOUTcast)**: usually 1.
- **User name (Icecast)**: usually source.
- **Password**: the source password. Studio keeps it in Windows Credential Manager, never in its settings or logs, and fills it in next time.
- **Use a secure connection** only if your server offers it.

### Send the show to several servers at once

One show can go to more than one server or mount at the same time: your own Icecast server and a station's, a backup server, or a smaller stream for listeners on phones. The server above is the main one. **Other servers, sent the same show at the same time** lists the rest, with columns **Server**, **Where**, **State** and **Quality**.

- **Add a server...**, or Insert in the list, opens **Add a server**. It starts from the main server's address on the next mount, so a second mount on the same server is quick. Fill in **Name said aloud** (such as Backup or Phone stream), **Server type**, **Server address**, **Port**, **Mount** or **Stream number**, **User name** and this server's own **Password**, and **Use a secure connection** if this server offers it.
- **Sound quality** in that window is **Same as the show** unless you choose otherwise. Choose a preset, or Custom for every setting, to give this server its own stream, such as Speech for phones beside Music for the main stream.
- **Send the show to this server (on)** keeps a server in the list without sending to it, for the shows that do not need it. Space in the list turns the selected server on or off.
- **Edit the server...**, or Enter, changes the selected server; **Remove the server**, or Delete, takes it off the list.

Each server's password is kept in Windows Credential Manager under its own address and mount, never in a settings file. QUILL Capture uses the same passwords, so a server you set up in Studio is ready there too.

Each server gets its own connection. A server that drops, refuses the password or is too slow costs only its own listeners: the others, and the saved copy, carry on. Every sentence about one server starts with its name, such as "Backup: On air." With one server, nothing changes: Studio says exactly what it always has.

**Check** stops you going live when a server has no password, or when two rows are the same server and mount (the server would refuse the second, in the middle of the show). It warns when all the servers together need more upload than your connection measured, or about 1,000 kilobits a second or more. **Test the connection** tests every server that is on and says each result by name.

### About the show

**Show title**, **Description**, **Genre** and **Website** are what listeners' players and directories show. **List this stream in public directories** asks the server to list it; leave it off for a private stream.

### Sound quality

**Sound quality** offers plain-word presets:

| Preset | Sound | Upload needed |
|---|---|---|
| Speech: smallest, clear voices | MP3, 64 kilobits a second, mono | About 64 kilobits a second |
| Talk and music: a good balance | MP3, 128 kilobits a second, stereo | About 128 kilobits a second |
| Music: best sound | MP3, 192 kilobits a second, stereo | About 192 kilobits a second |
| Custom: choose everything | Your choice | Depends on your choice |

**Custom** unlocks **Format** (MP3, AAC, Ogg Vorbis, Ogg Opus or FLAC; SHOUTcast takes MP3 and AAC), **Bit rate** (16 to 320 kilobits a second), **Channels** (stereo or mono) and **Sample rate** (22,050 to 48,000 hertz).

**Loudness** can keep the stream sounding even, with a limiter against distortion:

- Off: send the mix exactly as it is.
- Even, for talk (minus 16 LUFS), the usual podcast level.
- Even, for music (minus 14 LUFS), the usual music-service level.
- Broadcast standard (minus 23 LUFS), the European broadcast level.

The saved copy gets the same loudness as the stream, so it sounds like what listeners heard.

### What goes into the stream

**What goes into the stream** is a list like the recording one: your microphone, system sound without the screen reader, the screen reader's speech, and every program playing sound. Space puts a sound in or leaves it out. **Level in the stream, decibels** sets each one's level, separately from any recording. Everything starts left out, and the screen reader asks first. Studio's own sounds can never reach listeners.

**Microphone for the stream** chooses the microphone listeners hear. The first time it is the one Windows is using, named in the window and in the check. It is remembered by name; if it is not connected when you press Check, the check stops and names it, rather than using a different microphone.

**Hear the broadcast on** chooses headphones on which to hear exactly what listeners hear, a moment behind, while you are live. It is **Off** to begin with. Do not choose speakers: the microphone would pick them up and listeners would hear an echo.

**Your screen reader stays off the air.** System sound leaves out the screen reader running when you go live, and keeps leaving it out if it restarts. If a second screen reader is running, or one starts during the show, system sound goes silent for listeners at once and Studio says why; it comes back when that reader closes. If none was running when you went live and one starts, system sound is reopened leaving it out.

### Stream a call: Zoom, ClubDeck and a soundboard, without cables

Many shows stream a call (Zoom, ClubDeck, Teams, Discord) and play their own sounds, such as disclaimers and instructions, from a soundboard like TG Drop Deck. People often set this up with two virtual cables, and then hear every sound twice. Studio does not need the cables to *capture* a program, and it plays nothing of the stream back to you, so each sound is heard once.

**Why a sound is heard twice.** A sound reaches your ears, or listeners, by two roads at once. The usual two are all system sound plus a program that is part of it, and Windows' **Listen to this device** switched on for a cable, which plays the cable into your headphones as well as wherever it was already going. Studio's own sounds, including its test tone, are never in the stream.

**How Studio captures a call without a cable.** Windows 10 version 2004 and later lets Studio take one program's own sound, so Zoom and ClubDeck can each be a source without sending them to a virtual cable. Each program keeps playing on the sound card it already uses, so you hear your callers exactly as you do now. On an older Windows, Studio says so in the guide, and you can take all system sound instead or use a cable per program.

#### Setting it up

In **Broadcast live**, press **Stream a call...** under the list of what goes into the stream.

1. Start Zoom, ClubDeck and your soundboard, and make each play a sound once. Windows lists a program only after it has made sound. Zoom and ClubDeck are always named in the guide, and say "not running" until they appear. Choose **Refresh programs** to look again.
2. In your soundboard, play on the sound card you listen on, your headphones. Do not point it at a cable so that Studio can hear it: Studio takes its sound from the program.
3. In the **Programs** list, select each program and choose **This program is**: **A call program**, **My soundboard or player**, or **Left out of the stream**. Studio guesses from the name (Zoom, ClubDeck, Teams and Discord are calls; TG Drop Deck is a soundboard) and remembers your choices.
4. Leave **My microphone is in the stream** on, so listeners hear you as well as the call. Your screen reader is not touched; it starts left out, and Broadcast live asks first if you put it in.
5. Read **What will happen**. It says, in sentences, which programs are in the stream, that you hear each sound once, that nothing is sent back into the call, and what to fix. Read **Step-by-step** for the steps for your layout.
6. Choose **Play a test sound**. You hear one short tone, once, and nobody on the stream hears it.
7. Choose **Use these settings**. Studio puts the call programs and soundboard into the stream, leaves every other program out, and turns all system sound off so nothing is taken twice. Then **Check** and **Go live** as usual. **Level in the stream, decibels** sets each program's level.

#### Callers hearing your sounds

Capturing the stream does not put your soundboard into Zoom or ClubDeck, because those programs listen to one microphone. If participants must hear your disclaimers too, turn on **Callers hear my sounds too (needs one cable)**. The steps then add one cable only, and a second cable is not needed for the stream:

1. Install a cable such as VB-CABLE yourself. Studio never installs a driver.
2. In your soundboard, play to two places, once each: your headphones, and CABLE Input.
3. In Zoom or ClubDeck, choose CABLE Output as the microphone.
4. Leave **Listen to this device** off for CABLE Output in Windows Sound settings. If you have it on, tell Studio with **Windows' Listen to this device is on for a cable**, and it says that is why a sound is heard twice.

Studio does not yet send the stream's mix back into a call itself; that takes a virtual device for the call to listen to.

#### Worked example: Zoom and ClubDeck out to Icecast, with TG Drop Deck

1. Start Zoom, ClubDeck and TG Drop Deck. In TG Drop Deck, output to your headphones.
2. Open **Broadcast live**, fill in the server, and press **Stream a call...**.
3. Zoom and ClubDeck are call programs and TG Drop Deck is your soundboard. Press **Play a test sound**, then **Use these settings**.
4. **Check**, then **Go live**. Play a disclaimer in TG Drop Deck: you hear it once in your headphones, and listeners hear it once in the stream.

### A saved copy

**Save a copy of the show on this computer** keeps a copy in **Folder for the saved copy**, even through a dropped connection or a slow one. The copy has its own writer, so a slow upload can hold up only the stream, never the copy. It is off by default: you decide each time, and the check reminds you when no copy is being saved.

- **Saved copy format**: FLAC keeps the full sound at about half the size of WAV and is the usual choice. **WAV** is the full sound in the largest files, for editors that want it. **MP3, 320 kilobits a second** is the smallest and plays everywhere.
- **Start a new file**: **Never: one file for the whole show**, or every 15, 30, 60 or 120 minutes. Each part is a complete file, numbered in order (`part 000`, `part 001` and so on), and nothing is lost between parts. When the show ends you hear "The copy was saved in 3 parts", and Activity keeps the first part with **Open Folder**.
- **List every title, with its time in the show, beside the saved copy** writes a text file next to the copy, named like it and ending in `titles.txt`. Each line is a time in the show and the title sent then, such as `00:14:32  Artist - Song`, for show notes and music reporting. It is on by default and needs the saved copy.

### Titles from a now-playing file

**Now-playing text file, optional** takes titles from a file another program keeps up to date, such as the now-playing file a music player, DJ program or automation system writes. **Choose the file...** finds it. Studio reads it every 2 seconds and, whenever its first line changes, sends that line as the title to every server that takes titles. A title typed in the live window is sent the same way. The status bar shows each new title without reading it aloud. A title that cannot be sent is said once.

Icecast takes a new title for MP3 and AAC streams only, so a server sending Ogg Vorbis, Opus or FLAC keeps the show's name; the check warns about it, and Studio says so instead of claiming it worked. SHOUTcast takes titles for its MP3 and AAC streams.

### Check, test and go live

Press **Check**: you hear where the stream goes, whether your screen reader is kept out, what is in it and which microphone, and every problem. A **Stop** blocks going live, for example no password stored or nothing in the stream. A **Warn** does not, for example the microphone not being in the stream, the screen reader being in it, or a quality needing more upload speed than your connection measured.

**Test the connection** sends two seconds of silence privately to check the address and password, without going live.

When nothing says Stop, press Enter or **Go live**. While live, the computer is kept awake and Do Not Disturb is on, and both are put back afterwards.

### While you are live

The **Live broadcast** window, which does not take focus, shows the **Status**: how long you have been live, whether you are on air, and how many times the stream has reconnected. When there are any, it also shows short gaps in a source, delay trims, and seconds the stream lost to a slow connection.

Studio says "On air" only once the server has taken 2 seconds of your sound, not when the connection opens, because a connection that carries nothing is not a broadcast. Until then the status says Connecting. If the server stops taking sound later, Studio says so once and the status says Off air.

With several servers, the status starts "On air on 2 of 3 servers", then gives each server's own state and reconnects by name, and the title now playing. Each server says "On air" by name when it really is, and a server that stops for good says so with "The other servers continue."

- **Now playing** and **Update the title** change the title listeners see, such as the name of the current segment.
- **Mute everything public** (Ctrl+Alt+Shift+Z) gives listeners silence at once without disconnecting. Press it again to bring the sound back. Use it for a cough, a phone call, or anything you do not want broadcast. The saved copy keeps recording everything, so the moment is still in your own copy.
- **Hear the broadcast** (Alt+Shift+H) starts or stops hearing what listeners hear, on the headphones chosen under **Hear the broadcast on**. It is silent while public sound is muted.
- **Who is listening** (Ctrl+Alt+Shift+A) asks each server how many people are listening and says the total, then each server by name. It reads the server's public statistics page and never sends your password.
- **Stop broadcasting** (Ctrl+Alt+Shift+E) ends the show. You hear "Broadcast ended", and "A copy was saved" when one was; the saved copy's full path is in the status bar rather than read aloud, and **Activity** (Shift+F9) keeps its name and folder with **Open Folder**.

Both keys work while Studio has focus. Give them system-wide keys in **Capture > Capture global hotkeys...** so they work from any program; Mute everything public is the one to have under your fingers.

If the connection drops, Studio says so once and keeps trying: after 2 seconds, then waiting twice as long each time up to 30 seconds, for up to 10 tries. "The stream is back on air" is said only once sound is reaching the server again. If the server refuses your user name or password, on any try, Studio stops trying and says why. The saved copy keeps recording throughout.

If the connection is too slow for the quality, listeners fall behind first. Studio says once when they are 5 seconds behind. After about 30 seconds behind, the stream starts losing sound, and Studio says that once too. The saved copy is not affected. Choose a lower quality. If it cannot reconnect, it says so and stops the stream; the saved copy continues until you stop.

### Worked example: a weekly talk show

1. Server: Icecast, your host's address, port 8000, mount /live, user name source, and the password. Press **Test the connection**.
2. Show title "Tech Talk Tuesday", genre "Talk". Sound quality: Talk and music. Loudness: Even, for talk.
3. In the stream: your microphone at 0, and your media player at minus 8 for music beds. Leave your screen reader out.
4. Turn on **Save a copy of the show on this computer** so you can post it as a podcast later.
5. Assign a system-wide key for Mute everything public.
6. **Check**, then **Go live**. Update **Now playing** at each segment, and stop at the end.
7. Use the saved FLAC copy with **Make a YouTube video from a picture and sound** to post the show afterwards.

### Broadcasting troubleshooting

- **Test the connection fails.** Check the address (no http), port, mount or stream number, and password with your host. Some hosts give a separate source port for SHOUTcast.
- **Listeners hear silence.** Check that something is in the stream, and that Mute everything public is off.
- **A sound is heard twice.** Open **Stream a call...** and read **What will happen**. It names the cause: all system sound in the stream together with a program, or Windows' Listen to this device on for a cable. Turn **Listen to this device** off for the cable, and leave system sound out when programs are in.
- **Zoom or ClubDeck is not in the list.** Windows lists a program only after it has made sound. Play something in it, then choose **Refresh programs**.
- **Listeners hear your screen reader.** Take it out of the stream list. System sound without the screen reader leaves it out automatically.
- **The stream keeps dropping.** Choose a lower quality. The check warns when a quality needs more than about 70 percent of your measured upload speed.
- **The password is not remembered.** Windows Credential Manager may be unavailable; enter it each time.
- **"Backup is the same server and mount as..."** Two rows point at one mount. Give one a different mount, or turn one off.
- **One server keeps saying it dropped.** Only that server's listeners are affected. Check its address and password with **Test the connection**, give it a lower **Sound quality** of its own, or turn it off for this show.
- **The title does not change for listeners.** That server streams Ogg, which takes no new titles on Icecast; choose MP3 or AAC for it. If titles come from a file, check that the program writes the title on the file's first line.

## Inspect and describe a still picture (development build)

Open **Capture > Open picture in Inspector** from the keyboard or command palette. Choose a single-frame PNG, JPEG, BMP, WebP or TIFF. Under **Advanced**, review the filename, origin, dimensions and fingerprint. **Read text locally** uses local OCR. Treat OCR and AI answers as observations. To inspect a crop or flattened redaction, use **Edit a copy**, export the result and open that file in Inspector.

In Picture Maker, arrow through **Versions**, then Tab to **Inspect selected version** or **Compare with first version**. The comparison measures pixel changes locally. **Make another from text** uses the accumulated instructions. For a source-guided edit, select the original or a version, type the edit instructions, and activate **Revise this copy**. From Inspector, **Revise this copy** opens Picture Maker with the current still selected. Review the provider, model, endpoint, image fingerprints, exact instructions and separate API billing before approving. Cancellation keeps the source local. A supported connection returns a new version, with its source identified in the version description. An unsupported connection explains the limitation.

Choose **Suggest alt text**. Short is selected initially. Choose a purpose: Informative, Decorative, Functional (a link or button, described by what it does), Image of text (its exact words) or Complex (a chart or diagram, with the detail in the long description). Decorative needs nothing more: its alternative text is empty on purpose so screen readers skip it, nothing is sent, and any words you wrote are kept in case you change your mind. Otherwise enter optional nearby context, then choose Concise, Short, Medium or Long / extended description. Write in the **Alternative text** box (Alt+T), or approve one image request and the suggestions for all four lengths arrive in that same box, ready to read and change; if it already held words of your own, Studio asks before replacing them. Switch the length to read each one. The words stay with this picture during the session. A decorative picture may use empty text. Use **Save alternative text as** to create a local text file.

Local work needs no key. Optional image questions and suggestions require a supported image-capable provider under **My own key** and a billing-enabled API key. API charges are separate from a chat subscription. Review the named provider, endpoint, picture and instructions before approving. Cancel to keep everything local.

**Capture > Review temporary desktop screenshot** opens Inspector before you decide whether to keep, retake or discard. **Capture > Inspect a video frame** asks for a video and time in seconds and opens the resulting still. In a contact sheet prepared this session, **Open cited frame** lists numbered times and opens the chosen frame at full resolution. F1 provides contextual help.
