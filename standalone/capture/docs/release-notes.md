# QUILL Capture development preview release notes

QUILL Capture is a small local recorder for short tutorials, demos and voice recordings, and now a live broadcaster too. Record audio, video or both without opening QUILL Studio, or go live to Icecast and SHOUTcast servers. Both applications reuse the same recording engine and the same broadcasting.

## Send saved audio to Victor Reader Stream

Use File > Send to Victor Reader Stream (Alt+Shift+V) to prepare a copy of
the saved mixed audio file and review it before sending to a V3 SD card.

## New: save the recording as your own file

- **File > Save recording as…** (Ctrl+Shift+S or F12) opens the standard Save As window. **Save as type** chooses the format and quality together: WAV 16 or 24-bit, FLAC, MP3 from 32 kbps for speech to 320, M4A, Opus, Ogg Vorbis, or MP4 as recorded for a take with a picture. A take with separate tracks can be saved as one mixed file, a file per track, or both.
- **Stop a save** with Escape or File > Cancel save; only the unfinished file is removed. Closing during a save asks whether to stop it or keep saving.
- **File > Save recording** (Ctrl+S) saves again where you last saved; **Save a copy…** writes another file.
- Saving runs in the background and ends with one sentence, such as "Saved interview.mp3, MP3 64 kbps, 12 minutes." Capture remembers your folder and format.
- **A take you have not saved is asked about** before closing and before recording another: Save, Don't Save or Cancel. Don't Save never deletes the take.
- **Effects…** now has two named groups, which your screen reader says as you Tab into them.

## New: a calmer window, and your screen reader in the list

- **NVDA, JAWS and Narrator are listed** whenever they run, as rows in the Sources list. Before, Capture missed a screen reader that had not spoken, and always missed JAWS, which speaks through its own speech engine.
- **Four tabs:** What to Record, Mix and Rehearse, Recordings and Options (Alt+O). Ctrl+Tab moves between them. The first tab has the summary, the sources and Record, and nothing else.
- **Only what applies is shown:** Stop and save and the other recording buttons appear while you record, Stop rehearsal while a rehearsal plays.
- **Filter apps** before the list, and rows that say their state and place: "Zoom, Recorded, 2 of 3".
- **Put sources in order** with Alt+Up and Alt+Down, and hear what each sits between; Ctrl+I says the whole order.
- **Each row has a menu** (Applications key): include, exclude, move, start muted, level, track, stereo position.
- **Hear my microphone** while you test, on headphones.
- **Guided Setup** walks you to a first recording; it is on the Help menu.
- Choose app file is gone.

## New: your microphone, marks, and warnings while you record

- **Microphone channels:** record both inputs of a two-input interface mixed (the default), or only the input your microphone is on.
- **Microphone sound:** gain, a rumble filter, a gate that turns down between phrases but never off, a compressor, and a limiter so a shout cannot distort. The rumble filter and limiter are on to begin with. Changes are heard at once, even while recording or live, and apply to recordings and broadcasts alike.
- **A silent microphone is said once** when an open microphone sends nothing for 3 seconds, and once when sound returns.
- **Mark this moment** (Ctrl+Alt+Shift+B): marks saved in a CUE sheet beside the recording, which QUILL Studio's Chapter Workbench offers as chapters.
- **A black or frozen picture is said once** while recording, and once when it recovers. A still desktop is never called frozen.
- **One-ear check:** the saved recording's check says when a source was in one ear only.
- **Elapsed time:** a Time cell in the status bar (F6) while you record, never read out by itself.
- **Windows default microphone:** a choice in Microphone device that says which microphone it is now. The take keeps the device Check found, even if Windows changes its default.
- **Several programs at once:** Application audio is a list where Space includes or leaves out each program, with filters for All apps, Playing now and Included.
- **Programs by name:** Application audio says "Visual Studio Code", not "Code.exe (process 57824)". A screen reader's own speech process is never offered as an ordinary program.
- **Sound-only file format:** M4A, MP3, WAV, FLAC or Opus, in Preferences > File format.
- Announcements from a menu now wait until the menu has closed, so the screen reader no longer cuts them off.

## New for broadcasting

- **Microphone for the stream:** choose it in the Broadcast live window. It is remembered by name, and the check stops rather than using a different microphone when it is not connected. Your microphone channels and sound settings apply.
- **Your screen reader stays off the air:** a second screen reader, or one started during the show, silences system sound for listeners at once, with a sentence saying why, until it closes. The check says which reader is kept out.
- **Hear the broadcast** (Alt+Shift+H) on your headphones, exactly as listeners hear it.
- **Who is listening** (Ctrl+Alt+Shift+A): listener counts from each server's public statistics page; your password is never sent.
- **Mute everything public no longer silences the saved copy**, as the help always said. With Loudness on, the saved copy now gets the same loudness as the stream.

## New: broadcast live, to one server or several

- **Broadcast > Go live** (Ctrl+Alt+Shift+G) sends your microphone, programs, system sound or screen reader, each at its own level, to your Icecast or SHOUTcast server. It is QUILL Studio's broadcasting, shared, so the window, the check and every spoken sentence are the same in both apps, and a server's password set up in one works in the other.
- **Several servers at once.** Add servers or mounts under **Other servers**, each with its own name, password, secure connection and, if you like, its own sound quality, such as a small stream for phones beside the main one. Each server has its own connection: one that drops or refuses its password costs only its own listeners, and is named when Capture speaks about it.
- **A saved copy while live**, as FLAC, WAV or MP3, in one file or a new file every 15 to 120 minutes, written separately so a slow connection never touches it.
- **Titles for listeners**, typed in the live window or taken from a now-playing file that your music player or automation writes, sent to every server, and listed with their times beside the saved copy.
- **Secure connections (TLS)**, a check that blocks going live with a Stop and names each Warn, a private test of every server, on-air only once sound reaches a server, reconnection with backoff, Mute everything public (Ctrl+Alt+Shift+Z) and Stop (Ctrl+Alt+Shift+E).
- **Recording and broadcasting are one at a time**, and closing Capture while live asks first.
- Tested live against Icecast 2.4.4 (plain and secure) and SHOUTcast v1 at once, with titles reaching all three.

## In the preview

- Choose a display or desktop for video and pick microphone, individual app audio or screen-reader audio separately where supported.
- Hear a source check, try a five-second rehearsal, play the result and discard the test.
- Hide the picture without assuming your microphone is muted. The app reports the microphone state separately.
- Save and revisit a recording setup without starting automatically.
- Record the camera full frame or add a small presenter inset to a screen demo. Check camera framing for local spoken guidance.
- Find actions through native menus and the command palette, hear F1 help, and use F6 to reach the interactive status bar. The opt-in tray menu exposes recording status, Check, Record checked setup, Pause, Hide, Mute, Stop and Save and Play last file.
- Keep results within reach: Recording details shows the setup and the last message, File > Open save folder opens your recordings, and Help > Repeat last announcement says Capture's last message again.

- Assign optional global recording shortcuts: start or rehearse a checked setup, pause or resume, hide or show the screen, mute or unmute the microphone, ask for status, and stop and save. Nothing is assigned by default.
- Use Pause to leave both picture and sound out of the saved recording until you resume. Hide Picture still leaves the enabled camera and sound running. Configure the separate start and stop sounds. Native Windows hotkey delivery, focus retention, capture continuity, and cue routing still need hands-on verification.

- Check what was recorded: Recording > Check last recording (Ctrl+Shift+F5) reads the saved file's check, looks at a few moments of the picture, and finds the words you expect on screen, all on this computer. Ask About a Moment (Ctrl+F5) can ask an AI about one moment, only after you approve the exact picture and question, on your signed-in ChatGPT plan (no API key) or your own AI key. Safe Mode and AI turned off send nothing.
- More secure sites connect: a site address with capital letters in its name now connects, and a site whose first address drops the connection is tried at its next address, the way a web browser does.
- The family AI menu: Ask (Ctrl+6) about the last check, Which AI Am I Using (Ctrl+8), Choose Your AI (Ctrl+4), and an Accounts and Usage submenu. Copy Report in Check last recording copies the result for a bug report.

## Experimental: recording one window

Recording one window, all the windows of an app, or two windows side by side is built and tested with synthetic pictures. Its whole purpose is keeping the rest of your screen private, and that has not yet been checked on many real Windows machines and with every screen reader, so it is off to begin with: turn it on in **Preferences > Experimental**, **Offer recording one window or an app's windows**. It never falls back to recording the screen. The user guide lists what it promises and what Windows itself limits, such as menus being separate windows.

## Before a public release

Installed Windows x64 recording, JAWS, NVDA and Narrator behavior, per-app audio boundaries, live Hide transitions, runtime setup, installer and signed Capture update assets still need verification. No release date, installer, automatic upgrade or public announcement is asserted. The source preview runs from a development checkout.

## Try it from a Windows checkout

Run `run-quill-capture.bat` from the repository root. Its `--check` option verifies that Capture can find FFmpeg and ffprobe without opening a window. The Inno Setup installer and portable ZIP build instructions are in the source README. The portable edition keeps settings, temporary files, and default recordings beside the executable in `data`.

Open **File > Preferences** to search by setting or browse by category. In **Devices**, use **Manage hidden devices** to hide a microphone or camera just in Capture. You can show it again even while unplugged. Newly detected devices never replace the source of a take.
