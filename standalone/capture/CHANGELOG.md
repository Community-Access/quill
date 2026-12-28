# QUILL Capture changelog

## 1.0.0 (not yet released)

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while QUILL Capture is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart QUILL Capture. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and QUILL Capture cannot reach it, Notifications says so once, and QUILL Capture still never starts a second voice over your screen reader.

- **F1 answers in every window.** Each window says what it is for, and all 72 controls have help of their own, including Guided Setup's pages, the device Hide button, the window chooser's lists and the level control. F1 reads the help for the control you are on first, then what the window is for. Before, F1 gave the same general paragraph everywhere.
- **Preferences: Sound tracks is now Alt+R.** It shared its letter with another control, so pressing it only moved between the two.
- **The tray menu and the menu bar give their window IDs back** when they close or are rebuilt. Earlier builds could run out of window IDs during a long session and show "Out of window IDs".

- **Save the recording as your own file.** **File > Save recording as…** (Ctrl+Shift+S, or F12 as in Word; also a button on Recordings) opens the standard Save As window, where **Save as type** is the format and quality together: WAV 16 or 24-bit, FLAC, MP3 from 32 kbps for speech to 320, M4A (AAC), Opus from 24 kbps, Ogg Vorbis, and MP4 as recorded for a take with a picture. A take with separate tracks then asks for one mixed file, one file per track (lined up for a multitrack editor) or both. Files carry their title and recording date. Saving runs in the background with its progress in the status bar, and ends with one sentence: "Saved interview.mp3, MP3 64 kbps, 12 minutes." It uses Quill Converter's own conversion engine. The folder, type and tracks answer are remembered.
- **A save can be stopped**: File > Cancel save, or Escape in the main window while saving. Only the unfinished file is removed, never the take or a finished file; "Save cancelled." is said once and the take stays unsaved. Closing during a save asks whether to stop the save and close, or keep saving (the default), instead of refusing to close.
- **File > Save recording** (Ctrl+S) saves the take again where you last saved it, or is Save As the first time; **File > Save a copy…** writes another file without changing that.
- **A take you have not saved is asked about** before Capture closes and before Record or Record again: Save, Don't Save or Cancel. Don't Save deletes nothing; the take stays in the recordings folder, and the question names it. Rehearsals and takes started by a global shortcut are never asked about.
- **Effects… names its two groups.** "Heard while rehearsing and recording" and "Applied when the recording is saved" are now group boxes, so JAWS and NVDA say which group you are in as Tab moves into it; before, they were text a screen reader never read on Tab.
- File > Record again's access key is now G, as on its button; A belongs to Save recording as.

- **Sources being recorded**, at the top of Mix and Rehearse: one row for the microphone and each recorded program and screen reader, reading its level, stereo position, track and effects ("JAWS, screen reader, level 80 percent, center, Track 2"). Below it, **Level**, **Stereo position**, **Track** and **Effects…** adjust the selected source, and their names say whose they are ("Level for JAWS, percent"). Enter goes to Level and Delete removes the source; the row's menu offers Level, Stereo Position, Track, Effects and Remove from Recording. Arrowing through Track changes nothing until you settle on one.
- **The microphone can be positioned and put on a track** like every other source, and **Microphone level** is now on What to Record, right after Microphone device, as well as on the microphone's row.
- **Choosing a track works with one mixed track too**: a numbered track turns on track files beside the mixed recording, and says so. Each track says who shares it.
- **Effects for each source**: compression (Gentle, Voice, Strong or your own threshold and ratio), gate, bass cut and limiter, heard while rehearsing and recorded as heard; equalization (Voice clarity, Podcast voice, Warmth, Brightness), de-esser, noise reduction, hum removal and loudness (-16, -14, -20 or -23 LUFS), applied to that source when the recording is saved. They are QUILL's existing microphone chain and the Converter's filters. Remembered per source; the microphone's live effects are its Microphone sound.
- Fixed: Capture's number boxes (levels, rehearsal volume) were read by JAWS and NVDA with the name of the control before them. Each caption is now created before its box, which is what names it.

- **Your screen reader is listed.** NVDA, JAWS and Narrator now appear whenever they are running. They were missing because Capture looked for them among programs with sound, and JAWS speaks through its own speech engine while a reader that has not spoken yet has no sound at all. They are rows in the Sources list, such as "JAWS, screen reader".
- **A calmer window, in four tabs:** What to Record, Mix and Rehearse, Recordings and Options (Alt+O). Ctrl+Tab moves between them. The window you open to has 9 stops instead of 38.
- **Buttons appear only when they apply.** Stop and save, Pause, Mute microphone and Hide screen show while recording; Stop rehearsal while a rehearsal plays; Play last file once there is a file. Before, they were Tab stops that did nothing.
- **One list for apps and screen readers, with a filter.** Filter apps narrows Sources as you type and says how many match; type *recorded* to see only what will be recorded. Each row says its state and place: "Zoom, Recorded, 2 of 3".
- **Put your sources in order.** Alt+Up and Alt+Down move a recorded source and say what it sits between ("Zoom, 2 of 4, after Chrome, before NVDA"); Ctrl+I says the whole order.
- **The row's menu** (Applications key or Shift+F10): include, exclude, move, Start this app muted, level, track and stereo position.
- **Hear my microphone** (Mix and Rehearse, and the Mix menu): your microphone live in your headphones while you test or rehearse. Off to begin with.
- **Guided Setup** (Help menu, and offered on first run): four short steps to a first recording and a five-second test.
- **Removed Choose app file.** **Start selected app muted** is now **Start this app muted** in each app's row menu, since it always applied to one app.
- Rehearse the mix is Ctrl+F8. Five-second rehearsal no longer has Alt+O, which now goes to Options; use Recording > Five-second rehearsal.
- Closing the stereo position window no longer announces "Exited", which your screen reader already makes clear.

- **Ask About a Moment works with your ChatGPT plan.** Sign in with AI > Use My ChatGPT Subscription (Alt+F5) and choose a model that accepts pictures, and Ask About This Moment (Ctrl+F5) sends the chosen frame to OpenAI on your plan, after the same approval, which now names your account, the model, the endpoint and the picture's fingerprint. It counts toward your plan's allowance and needs no API key. Your own AI key still works as before. The frame and question follow the family's alternative text and image rules: one metadata-free picture, one typed question, nothing sent in Safe Mode or with AI off.
- **More secure sites connect.** A site address with capital letters in its name now connects, and a site whose first address drops the connection is tried at its next address, the way a web browser does.
- **One mixed track, separate tracks, or both**, for multitrack editing (Preferences > File format, **Sound tracks**). Each source has a track number (Microphone track; Selected app's track and a Track column for programs); sources with the same number share a track. Tracks are WAV files beside the recording, named by number and source, all starting together and the same length, so they line up in any editor.
- **Mute a program in the recording**: while recording, Space on it in Application audio, or **Mute every app** (Alt+Shift+M, and an optional global shortcut) for every program at once. The microphone keeps recording, and a muted program's place is kept as silence.
- **A recording level for each source**, in percent: a Level column and **Selected app's level** for apps, and **Microphone level** for your voice. 0 to 200, arrows by 5, Page Up and Page Down by 10, or type it. It changes the recording only, never what you hear.
- **What's Being Recorded?** (Recording menu, Alt+Shift+A) says the microphone and each included app: contributing, quiet, muted, disconnected or not running, judged from the sound actually reaching the file. Before a take it says what would be recorded.
- **Several apps at once.** Application audio is now a list: Space includes or leaves out a program, a Now column says which are playing, and **Show apps** filters to All apps, Playing now or Included. Rows keep their place across refreshes.
- After a save, **Edit in Studio** opens the recording in QUILL Studio's Chapter Workbench (a Studio already running opens it too), and **Record again** records another take with the same choices.
- **Choose windows…** beside an app's windows lets you leave some of them out of the recording, in two lists (Recorded windows and Left out); at least one stays recorded.
- Window recording (one window, an app's windows, two windows side by side) is now an experimental setting, Preferences > Experimental, off to begin with, instead of the `QUILL_CAPTURE_TEST_WINDOW` environment variable.
- The tray tooltip, Recording status and the status bar say **Saving**, **Starting** and **Error** (until your next action), not just Busy; the tray menu has **Rehearse checked setup**.
- The last camera framing result stays in the status bar's Sources cell while that camera is chosen, and the cell's menu can say it again.
- After a recording is saved, focus moves to **Play last file**; when nothing could be saved, to Recording details, which says why.
- Added a **Time** cell to the status bar while recording: elapsed time, pauses left out, never announced, and held still while it has focus so the screen reader is not interrupted each second.
- Added **Windows default microphone** as a choice in Microphone device, naming the device it stands for now; Check resolves it and the take keeps that device even if Windows changes its default. A microphone chosen by name is still never replaced by the default.
- Application audio lists programs by their own names ("Visual Studio Code", "Microsoft Teams (web content)") rather than "Code.exe (process 57824)"; process numbers appear only for two copies of one program. Fixed: JAWS's speech process (fsSynth32.exe) was offered as an ordinary program, which would record JAWS's speech without the screen-reader warning; and another running Capture was offered.
- Fixed: the arrow keys in the interactive status bar (F6) now stay in the bar: Right on the last cell, or Left on the first, used to move focus out of the bar into the window. The numeric keypad's arrows, Home and End work there too.
- Added Microphone channels (both inputs mixed, Input 1 only, Input 2 only) and Microphone sound (gain, 80 Hz rumble filter, gate, compressor, limiter; rumble filter and limiter on by default), applied live in recordings and broadcasts (`quill/core/mic_processing.py`, `quill/ui/mic_sound_dialog.py`). A microphone that sends nothing for 3 seconds is said once, and its return once. Capture's microphone list asks about each device on its own, so one bad device no longer empties it.
- Added Mark this moment (Ctrl+Alt+Shift+B, tray, optional global shortcut), saved in a CUE sheet beside the recording; live black and frozen picture warnings; a one-ear check in the saved recording's verification; and a sound-only file format choice (M4A, MP3, WAV, FLAC, Opus).
- Broadcast: a microphone choice for the stream, remembered by name and never swapped for another; a guard that keeps every screen reader off the air; Hear the broadcast (Alt+Shift+H); Who is listening (Ctrl+Alt+Shift+A); the check says which screen reader is kept out. Shared with QUILL Studio.
- Fixed: Mute everything public silenced the saved copy too; the saved copy was not loudness-processed when the stream was; closing while live asked from inside the close event, which can fail silently with a screen reader running.
- The screen-reader guard looks ten times a second rather than twice, so a reader that starts during a show is held back before any of its sound leaves the mixer; QUILL Studio gains the same Microphone sound window.
- Announcements raised from a menu wait until the menu has closed (UX-013); a missing save folder is no longer read out as a full path.

- Added Broadcast live (Broadcast menu; Ctrl+Alt+Shift+G, Z and E, Studio's keys): Icecast and SHOUTcast, plain or secure, to several servers at once, each with its own connection, password and optional quality. A saved copy as FLAC, WAV or MP3, optionally split every 15 to 120 minutes; titles typed or read from a now-playing file, sent to every server and listed with their times beside the copy. Shared with QUILL Studio (`quill/ui/broadcast_live.py`). Recording and broadcasting are one at a time; closing while live asks first.
- The Screen source help no longer mentions window choices that are not offered.

- Added Check last recording (Ctrl+Shift+F5): the saved file's check, a few moments of the picture marked blank or read with local Windows OCR, and words to look for. Nothing is sent. Where Windows text recognition is not available, it says so and each word reads "Not checked" rather than "Not found". The installer and portable builds now include Windows text recognition.
- Added the family AI menu: Ask about the last check (text only, never the recording, a path, a window title or screen text) and Ask About a Moment (Ctrl+F5), one approved frame on the reviewed-picture route QUILL Scan uses. Copilot and Codex are not offered.
- Moved Change save folder to Alt+G and Five-second rehearsal to Alt+O, so Alt+I opens the AI menu as in the other QuillVille apps.
- Added optional global recording shortcuts with exact-source checks, real Pause and Resume, and separate Hide and Show Picture controls.
- Added a standalone source launcher backed by Studio's shared recording engine.
- Added audio, video and combined capture, source checks, a five-second rehearsal with local playback and discard, and a reusable local preset.
- Added a separate Hide screen action and microphone control, plus command palette and contextual help.
- Added named application audio and screen-reader audio choices. Include microphone needs a named microphone and never falls back to the Windows default.
- Added Announce recording status, Focus capture sources, Open save folder, Repeat last announcement, and Copy Report in Check last recording.
- Added the camera mirror-image setting to Check Camera Framing.
- Added full-frame camera recording, optional presenter inset, and local spoken camera framing.
- Added developer-only isolated window experiments, including two explicitly chosen windows side by side. No desktop fallback is used for these choices.
- Added opt-in system tray controls, interactive F6 status fields and context menus, and a Capture-only signed update check. The source preview does not offer installation.
- Added configurable recording start and stop cues.
- Added user guide, keyboard reference, release notes, announcement draft and Windows verification checklist. A public installer and Windows screen-reader verification are not included.

- Added a source-test batch launcher and Windows x64 installer and portable ZIP build definitions. Portable startup does not fall back to AppData.
- Added searchable native Preferences and Capture-only microphone and camera visibility.
