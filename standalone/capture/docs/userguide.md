# QUILL Capture user guide

**Development preview.** QUILL Capture records audio, video, or both to your computer, and can broadcast your sound live to Icecast and SHOUTcast servers. You do not need to open Studio, create an account, or upload anything. Nothing leaves your computer unless you go live or ask an AI. There is no public release yet: test builds are unsigned and are given to testers directly.

## Make your first recording

Capture opens on **Recording mode**, set to **Video and audio**. Tab moves through the choices below it; each button has its own Alt key.

1. In **Recording mode**, use the arrow keys to choose **Audio only**, **Video only**, or **Video and audio**.
2. In **Screen source**, choose one display unless you deliberately want the whole desktop.
3. To record your voice, check **Include microphone**, then choose your microphone in **Microphone device**. Both are needed. The first choice in the list, **Windows default microphone**, says which device that is now, for example "Windows default microphone (now: Logi USB Headset)", and records whichever microphone Windows has as its default when you press **Check**; the selection summary says "Windows default, now Logi USB Headset". Either way, the device Check found is the one recorded for the whole take, even if Windows changes its default meanwhile, and a microphone you chose by name is never swapped for the default. **Microphone channels** and **Microphone sound** follow it; see [Your microphone](#your-microphone).
4. To include programs' sound, go to the **Application audio** list, move to a program and press **Space**: its **Recording** column changes from "Not recorded" to "Recorded". Include as many programs as you like; Space again leaves one out. The **Level** column shows how loud each program will be in the recording. To change it, select the program, then Tab to **Selected app's level, percent**: 100 is as it plays, the arrows change it by 5, Page Up and Page Down by 10, or type any number from 0 to 200. **Microphone level, percent**, after Microphone channels, does the same for your voice. A level changes the recording only, never what you hear, and Recording details names any level that is not 100 percent, such as "Music at 30 percent". At 0 percent a signal remains at minus 60 decibels. To keep a source private, leave it out. For silence during a take, use mute. The **Now** column says whether the program was playing at the last refresh. While recording, the list stays available: **Space** on a program in the recording mutes it in the recording, and its Recording column says **Muted**; Space again brings it back. Its place in the recording is kept as silence. **Recording > Mute every app** (Alt+Shift+M) mutes every program at once and leaves your microphone recording; you can also give it a global shortcut. Mutes last until the take ends. At any time, **Recording > What's Being Recorded?** (Alt+Shift+A) says each source in a sentence: while recording, which are contributing (their sound is reaching the file now) and which are quiet, muted, disconnected or not running; before a take, which included apps are playing now. **Show apps**, just before the list, chooses **All apps**, **Playing now** or **Included**; the rows stay in place while you work, and change only when you choose a filter or refresh. For screen-reader speech, choose it in **Screen-reader audio**. Programs are listed by the names they give themselves, such as "Visual Studio Code" or "Microsoft Outlook"; sound from a program's built-in web page is listed under that program, such as "Microsoft Teams (web content)". Two copies of one program are told apart by their process numbers. A screen reader is only ever offered under **Screen-reader audio**, with its warning, never as an ordinary program, and neither is another copy of Capture. If a running app is missing, have it play a sound, then choose **Refresh sources** (Alt+E).
5. Choose **Check** (Alt+C) and read **Recording details**. Confirm what is included. A display recording can include notifications and any window shown on that display. The microphone can pick up sounds from your speakers; headphones help with that acoustic pickup. They cannot keep speech out of a digital system recording.
6. Choose **Five-second rehearsal** (Alt+O), then **Play last file** (Alt+P), if you want to hear or see what will be recorded. **Discard last rehearsal** (Alt+L) removes it. You keep one rehearsal at a time, so discard it before you rehearse again. A rehearsal cannot be paused.
7. Choose **Record** (Alt+D). At the end, choose **Stop and save** (Alt+T). Wait for the saved-file message; focus then moves to **Play last file**, so Enter plays it. Beside it, **Edit in Studio** (Alt+S) opens the recording in QUILL Studio's Chapter Workbench, if Studio is installed, and **Record again** (Alt+G) records another take with the same choices, checking them again first. Both are in the File menu too. A rehearsal can be played but is not sent to Studio. If nothing could be saved, focus moves to **Recording details** instead, which says why. To check the file without watching it, see [Check what was recorded](#check-what-was-recorded).

### Record all system audio

Leave individual apps out and set **Screen-reader audio** to **Do not include screen-reader audio**. Tab to **All system audio**, press Space and listen to the warning. **No** is the default. Choosing **Yes** can record speech from a screen reader, notifications and sound outside a selected window. The setting for a separate reader track cannot remove speech from system audio. If you need private speech, leave this box unchecked and select individual programs.

The microphone stays independent. Use **Check** and **What's Being Recorded?** (Alt+Shift+A) before you start. **Mute every app** (Alt+Shift+M) silences the system track without muting the microphone. Press it again to restore playback to the recording. Selecting Video only or loading a setup turns off system recording. Rehearsals have the same privacy limits as recordings. Live broadcasting has its own controls.

### During a take

While recording, **Mute microphone** (Alt+M), **Pause** (Alt+U) and **Hide screen** (Alt+N) are on the main window too.

### Where your files go

Recordings go to a `capture-recordings` folder and rehearsals to a separate `capture-rehearsals` folder, inside Capture's data folder. That is `%APPDATA%\QUILL Capture` for the installed edition and the `data` folder beside `QuillCapture.exe` for the portable one. **Change save folder** (Alt+G) chooses another folder for recordings. **File > Open save folder** opens the folder in File Explorer, and so does Enter on the **Saved** field of the status bar.

Beside each recording, Capture also saves its check, as `<file name>.verification.json` and `.md`. Keep them with the recording: Check last recording reads them. If you marked moments, a `<file name>.cue` is saved beside it too; see [Mark a moment](#mark-a-moment).

A recording with a picture is always MP4. For a recording without one, choose the file type in **Preferences > File format**, **Sound-only file format**: M4A (the default), MP3, WAV, FLAC or Opus. The next recording uses the new choice; run **Check** again before using the global Start shortcut.

### One track, separate tracks, or both

For editing in a multitrack editor, choose **Preferences > File format**, **Sound tracks**: **One mixed track** (the default: one file to play or share), **Separate tracks**, or **Both: one mixed track and separate tracks**. With separate tracks or both, each source has a track number. Your microphone is on track 1 to begin with; change it in **Microphone track**, after Microphone level. Each program you include goes on the next free track, and the **Track** column in Application audio says which; to change it, select the program and Tab to **Selected app's track**. Sources with the same number share a track, so you can put the microphone on track 1 and music and a browser together on track 2. Recording details names every track before you start. Separate tracks are WAV files beside the recording, named by track number and source, such as "Talk - Track 2 - Music and Browser.wav". Every track starts at the same moment as the recording and lasts exactly as long, silent where its sources were, so they line up in any multitrack editor, including QUILL Studio. With **Separate tracks**, a recording with no picture keeps only the tracks, and Play and Edit in Studio use the first track; a video always keeps its mixed sound too, so it still plays anywhere. If a track cannot be made, the mixed recording is kept and Capture says so.

## Your microphone

**Microphone channels** says which input of the microphone device is recorded. **Both inputs mixed** suits most microphones and is the default. On a two-input interface with your microphone plugged into one input, choose **Input 1 only** or **Input 2 only**, so it is recorded at full level in both ears. **Check** tells you when it hears sound on one input only, and which to choose.

**Microphone sound...**, the button after **Microphone channels**, opens a window for how your voice sounds, in recordings and when you broadcast alike:

- **Gain:** turns the microphone up or down, in decibels, before anything else.
- **Take out rumble below 80 hertz:** removes desk thumps, traffic rumble and hum. Your voice is not touched. On to begin with.
- **Gate: turn the sound down between phrases:** quieter than its threshold counts as not speaking, and the sound is turned down by the amount you choose, never off, so a breath never cuts off the start of a word. Off to begin with.
- **Compressor:** evens out loud and quiet speech, with a threshold, a ratio (3 to 1 is gentle), attack, release and make-up gain. Off to begin with.
- **Limiter:** a ceiling the microphone never crosses, so a shout or a cough cannot distort, with no delay. On to begin with, at 1 decibel below full scale.

Each part's numbers follow its check box and are always reachable with Tab; F1 on one says which part it belongs to, and it does nothing while that part is off. **Compressor ratio** is the first number of a ratio: 3 means 3 to 1. Shift with Up or Down moves a number in bigger steps. Changes are heard at once, even while you record or are live, so you can try them. **OK** keeps them; **Cancel** or Escape puts back what you had when the window opened; **Reset to the defaults** starts again, and says so.

**If the microphone goes silent.** When an open microphone sends no sound at all for 3 seconds, Capture says so once, for example because a mute switch is on or Windows has stopped apps using the microphone. When sound returns, it says so once. This works while recording and while broadcasting. A quiet room is not silence; this is for a microphone that has stopped sending anything.

## Mark a moment

While recording, **Recording > Mark this moment** (Ctrl+Alt+Shift+B) marks a point you want to find again. You hear, for example, "Marker 1 at 12 minutes 4 seconds.", the same words QUILL Studio uses. It is also in the system tray menu, and you can give it a global shortcut in **Global Recording Shortcuts**. While paused, the mark goes where recording resumes. It does nothing in a rehearsal, or when nothing is recording.

When you save, the marks go in a CUE sheet with the same name as the recording, such as `Lesson 3.cue`, timed to the recording itself, pauses left out. QUILL Studio's Chapter Workbench offers them as chapters when you open the recording, and players that read CUE sheets list them as tracks. Capture's own notes, such as where the microphone was muted, stay in `.markers.txt`.

## Warnings while you record

Capture tells you about a problem when it starts, once, and again once when it is over, without repeating itself in between:

- **A black or frozen picture.** If the screen or camera picture goes black, or freezes, for about 3 seconds, you hear it, and again when the picture is back. A camera is expected to move all the time. A still screen is never called frozen: it counts as frozen only when the pointer moves on the recorded screen and the picture does not follow. A hidden screen is not watched.
- **A silent microphone.** See [Your microphone](#your-microphone).
- **A program or device that stops.** As before: the source is named, and the rest keeps recording.

## Check what was recorded

After you save a recording or a rehearsal, choose **Recording > Check last recording** or press **Ctrl+Shift+F5**. It checks the most recent file Capture saved. Capture looks at the file on this computer. Nothing is sent, and the recording is never changed. It is not available while you are recording.

The **Check Last Recording** window opens with focus in **Result**. While Capture reads the picture you hear "Reading moments of the picture", and then how many moments were read. In Tab order, the window holds:

- **Result** (Alt+R), read-only. Whether the file has the picture and sound you chose, how long it is, whether any sound was silent or in one ear only (for example "Zoom is only in the left ear", which marks the recording Needs review), then a line for each check that passed or has a problem, then a summary of the picture and of your words. Read it with the arrow keys.
- **Words to look for, separated by commas** (Alt+F). Type words you expect on screen, such as a window name or a button label, for example `Save As, Settings`. Press Enter, or choose **Look** (Alt+L). Capture says each word it did not find. Result then says when each word was found, such as `Found "Settings" at 0:12.`, or `Not found: "Save As".` A word that is never found is a sign the picture is not what you meant.
- **Moments** (Alt+M). Eight evenly spaced moments of the picture, such as "0:12, 34 words read" or "0:20, blank picture". Blank is expected while Hide screen was on, and a blank picture you did not hide is worth a look.
- **Question about the selected moment** (Alt+Q) and **Ask About This Moment** (Alt+A). See below.
- **Answer** (Alt+N), read-only. The AI's answer, where focus moves when it arrives.
- **Copy Report** (Alt+C) copies the whole Result to the clipboard, for a bug report or your own notes. If there is an AI answer, it is added after the Result and marked as coming from AI.
- **Close**, or Escape.

Capture reads the words with Windows' own text recognition, the same local reader QUILL Scan can use. If that is not available on this computer, Result says so and each word reads `Not checked` rather than `Not found`, because Capture could not look. An **Audio only** recording has no picture, so it has no moments; Result still reports the sound.

The moments are kept in a private folder while the window is open and deleted when you close it.

### Ask AI about a moment

You can ask an AI what one moment shows. Choose the moment in **Moments**, type your question in **Question about the selected moment**, and choose **Ask About This Moment**. **Ctrl+F5** (or **AI > Ask About a Moment**) opens the same window with focus already in **Question**, so you can type straight away.

Before anything is sent, Capture shows you exactly what will go: the company, the model, the address it is sent to, the picture's fingerprint and your question. Nothing is sent unless you choose Yes, and only that one moment goes, as a new picture with no hidden details. The picture holds whatever was on your screen at that moment, so ask only about a moment you are happy to share. The answer appears in **Answer** and focus moves there. If you close the window before it arrives, the answer is discarded.

This needs an AI that can see pictures, which means your own AI key: use **AI > Use My Own AI Key** (Alt+F2) to add one, then **AI > Choose Your AI** (Ctrl+4) to choose it. **AI > Which AI Am I Using** (Ctrl+8) tells you what is chosen now. The answer can be wrong, so treat the moment itself as the better witness.

**AI > Ask** (Ctrl+6) answers questions about your last check, such as "Is this recording ready to share?". It knows the check once you have closed the Check Last Recording window. It is told the check's results and which of your words were found. It is never told the recording, a picture, a folder path, a window title or the words read from your screen; the recording's file name can appear in a result.

In Safe Mode, or with AI turned off, nothing is sent.

## Broadcast live to Icecast or SHOUTcast

**Broadcast > Go live...** (Ctrl+Alt+Shift+G) sends your sound live to your own Icecast or SHOUTcast server, the kind internet radio stations use, or to several servers at once. You choose exactly what listeners hear. Capture can keep a copy of the show on this computer while it is live, and send the title of what is playing.

Broadcasting is QUILL Studio's own broadcasting, shared: the same window, the same check and the same words. If you know it from Studio, you know it here. Capture remembers its own show settings, apart from Studio's, but a server's password is shared, so a server set up in one app is ready in the other.

**Recording and broadcasting are one at a time.** Both use your microphone and the same sounds. Capture will not go live while it is recording ("Capture is recording. Stop and save first"), and while you are live the Record, Check and Rehearsal controls rest until the broadcast ends. To keep the show, use the broadcast's own saved copy, below.

You need a server: one you run, or one from a streaming host. Your host gives you the address, port, mount or stream number, and the source password.

### Set up the show

**Go live** opens the **Broadcast live** window. Tab moves through it from top to bottom:

1. **The main server:** **Server type** (Icecast or SHOUTcast), **Server address** (such as stream.example.org, without http), **Port** (often 8000; a secure server often has its own, such as 8443), **Mount (Icecast)** such as /live or **Stream number (SHOUTcast)**, usually 1, **User name (Icecast)**, usually source, and **Password**. Check **Use a secure connection** only if the server offers it on that port.
2. **About the show:** **Show title**, **Description**, **Genre** and **Website** are what listeners' players and directories show. **List this stream in public directories** asks the server to list it; leave it off for a private stream.
3. **Sound quality:** **Speech** (MP3, 64 kilobits a second, mono), **Talk and music** (128, stereo), **Music** (192, stereo), or **Custom**, which unlocks **Format** (MP3, AAC, Ogg Vorbis, Ogg Opus or FLAC; SHOUTcast takes MP3 and AAC), **Bit rate**, **Channels** and **Sample rate**. Opus is always sent at 48,000 hertz, the rate it needs. **Loudness** can keep the stream even, with a limiter against distortion.
4. **Other servers, sent the same show at the same time:** see the next section. Leave it empty to send to the main server only.
5. **What goes into the stream:** your microphone, system sound without the screen reader, the screen reader's speech, and every program playing sound. Space puts the selected sound in or leaves it out, and **Level in the stream, decibels** sets its level. Everything starts left out. The screen reader asks first: listeners would hear everything it says. Capture's own sounds never reach listeners.
   - **Microphone for the stream:** which microphone listeners hear. The first time, it is the one chosen in Capture's main window. It is remembered by name; if it is not connected when you press Check, the check stops and names it, rather than using a different microphone. Your **Microphone channels** and **Microphone sound** choices apply to it.
   - **Hear the broadcast on:** headphones on which to hear exactly what listeners hear, a moment behind, while you are live. **Off** to begin with. Do not choose speakers: your microphone would pick them up and listeners would hear an echo.
6. **The saved copy:** **Save a copy of the show on this computer**, its folder (your save folder unless you change it), **Saved copy format** (FLAC, WAV or MP3 at 320 kilobits a second), **Start a new file** (never, or every 15, 30, 60 or 120 minutes, for long shows), and **List every title, with its time in the show, beside the saved copy**.
7. **Now-playing text file, optional:** a file another program keeps up to date. See [Titles](#titles-what-listeners-see-playing).
8. **Check** (Alt+K), **Test the connection** (Alt+O) and **Check result**.

Press **Check**. Focus moves to **Check result**, which says where the show goes, then whether your screen reader is kept out (for example "Screen reader: kept out; system sound leaves out NVDA."), what is in the stream and which microphone, and every problem. A **Stop** blocks going live, such as no password, nothing in the stream, or the same server and mount twice. A **Warn** does not, such as the microphone being left out, the screen reader being in, or more upload than your connection can carry. **Test the connection** sends two seconds of silence to each server privately, to check its address and password; nobody hears it. When nothing says Stop, press Enter or **Go live**. Any change after a check asks for a new one.

### Several servers at once

Send one show to your own server and a station's, keep a backup server going, or give listeners on phones a smaller stream beside the main one.

In **Other servers, sent the same show at the same time**:

- **Insert**, or **Add a server...**, opens **Add a server**. It starts from the main server's address on the next mount. Give it a **Name said aloud** (such as Backup), its address, port, mount or stream number, user name and **its own password**, and **Use a secure connection** if it offers one.
- Its **Sound quality** is **Same as the show** unless you choose a preset or Custom for it.
- **Send the show to this server (on)**, or **Space** in the list, turns a server on or off without forgetting it.
- **Enter**, or **Edit the server...**, changes it. **Delete**, or **Remove the server**, takes it off the list.

Every server has its own connection. One that drops, refuses its password or is too slow costs only its own listeners; the others and the saved copy carry on, and you hear, for example, "Backup: The server refused the user name or password. The stream has stopped. The other servers continue." With one server you hear no names at all.

Passwords are kept in Windows Credential Manager, one per server and mount, never in Capture's settings or logs.

### Your screen reader stays off the air

System sound leaves out the screen reader running when you go live, and keeps leaving it out if it restarts. If a second screen reader is running, or one starts during the show, system sound goes silent for listeners at once and Capture says why, for example "System sound is silent for listeners: Narrator is running and only NVDA can be left out of it. It comes back when Narrator closes." If no screen reader was running when you went live and one starts, system sound is reopened leaving it out. The sound of programs you put in by name, and your microphone, carry on throughout.

### While you are live

The **Live broadcast** window opens without taking focus. **Broadcast > Show the live window** brings it back if you close it; closing it does not stop the show. It holds:

- **Status:** "On air", "Connecting", "Reconnecting" or "Off air", how long you have been live, the sources, reconnects, any sound lost to a slow connection, the title now playing, and whether a copy is being saved. With several servers it starts "On air on 2 of 3 servers" and then gives each server's state by name.
- **Now playing** and **Update the title:** the title listeners see.
- **Mute everything public** (Ctrl+Alt+Shift+Z from Capture): listeners hear silence at once; the connections keep going, and the saved copy keeps recording everything, so a private moment is still in your own copy. Press it again for sound.
- **Hear the broadcast** (Alt+Shift+H): starts or stops hearing exactly what listeners hear on the headphones chosen under **Hear the broadcast on**. It is silent while public sound is muted, as listeners' is.
- **Who is listening** (Ctrl+Alt+Shift+A): asks each server how many people are listening and says the total, then each server by name when there are several. It reads the server's public statistics page and never sends your password.
- **Stop broadcasting** (Ctrl+Alt+Shift+E from Capture).

Capture says "On air" only once a server has taken 2 seconds of your sound, because a connection that carries nothing is not a broadcast. If a connection drops, Capture says so once and tries again after 2 seconds, then waits twice as long each time, up to 30 seconds, for up to 10 tries; "The stream is back on air" is said when sound is reaching it again. A refused password stops that server at once. If the connection is too slow, Capture says once when listeners are 5 seconds behind, and again if the stream starts losing sound.

While live, the computer is kept awake and Windows Do Not Disturb is on; both are put back afterwards.

When you stop, you hear "Broadcast ended", and "A copy was saved", or "The copy was saved in 3 parts". The copy's place is in the status bar and in **Activity** (Shift+F9), with Open Folder, rather than read aloud. **Closing Capture while live asks first** ("End the broadcast and close?"); No keeps Capture open and live.

### Titles: what listeners see playing

Type a title in **Now playing** in the live window and press Enter, or let a program do it: in **Now-playing text file**, choose the file your music player or automation writes. Capture reads it every 2 seconds and, whenever its first line changes, sends that line to every server. Each title is listed with its time in the show in a text file beside the saved copy, such as `00:14:32  Artist - Song`.

When **Loudness** is on, the saved copy gets the same loudness as the stream, so it sounds like what listeners heard.

Icecast takes new titles for MP3 and AAC streams only. A server sending Ogg Vorbis, Opus or FLAC keeps the show's name, and Capture says so rather than claiming it worked.

### A worked example

A weekly show to your own Icecast server, with a smaller backup stream:

1. **Go live** (Ctrl+Alt+Shift+G). Main server: Icecast, your address, port 8443, mount /show, user source, your password, **Use a secure connection** on. Sound quality: Talk and music.
2. Insert in **Other servers**: Name said aloud "Phones", the same address and port, mount /show-small, its password, Sound quality Speech. Choose **Add**.
3. In **What goes into the stream**, put your microphone in, and your media player at minus 8 for music beds. Leave the screen reader out.
4. Turn on **Save a copy of the show on this computer**, format FLAC, a new file every 60 minutes.
5. **Check**, read the result, **Test the connection**, then **Go live**.
6. Mute everything public (Ctrl+Alt+Shift+Z) for a cough; Stop broadcasting (Ctrl+Alt+Shift+E) at the end.

## Record a meeting, or share sound into one

**To record a Zoom, Teams or other call,** check **Include microphone** for your own voice and include the meeting program in **Application audio** (Space) for everyone else. Capture takes that program's sound directly; nothing extra needs installing. Tell the people in the call that you are recording.

**To share sound into a meeting,** let the meeting program send it. Capture does not pose as a microphone, and you do not need a virtual audio cable:

- **Zoom:** when you share your screen, check **Share sound**, or choose **Computer audio** under **Advanced** to share sound only.
- **Microsoft Teams:** when you share, turn on **Include computer sound**.
- **Google Meet:** share a browser tab and keep **Also share tab audio** checked.

The names of these options change from version to version; the meeting program's own help has the current ones.

**Keep your screen reader out of what you share.** A meeting program that shares computer sound can share your screen reader's speech as well. Most screen readers can speak through a different sound device from the one the meeting shares: in NVDA, the output device setting in the **Audio** category of Settings; for JAWS and others, look up choosing the speech output device in the reader's own help. Wear headphones on that device. Try it in a test meeting before you rely on it, because meeting programs differ in which devices they share.

**To let people listen who are not in the meeting,** broadcast instead: see [Broadcast live to Icecast or SHOUTcast](#broadcast-live-to-icecast-or-shoutcast).

## Record yourself with the demo

For a camera-only video, select **No screen (audio or camera only)**, then choose your camera. For a demo with a presenter inset, keep the screen source selected and also choose a camera. The camera is off until you opt in. Sound is selected separately.

Use **Check Camera Framing** (Alt+A) before the take. The local Face in View check can help you center yourself without relying on the picture. If your camera flips the picture, check **The camera gives a mirror image** (Alt+M) in that window so left and right directions come out right; changing it means you run **Check** again. When you close that window, its last result stays in the status bar's **Sources** cell, for example "framing: Your face is centred", for as long as that camera is chosen; **Say the framing result again** in the Sources cell's menu repeats it. If framing guidance is unavailable, you can still use the camera. Rehearse if you want to check the saved picture and sound together.

## Keep a moment private

Use **Hide screen** and wait for confirmation before showing something private. Hide replaces the picture with black. It does not hide an enabled camera inset or mute the microphone or other audio you chose. Listen for the microphone state, or use **Mute microphone** separately. When you're ready, use **Show screen**. If Capture cannot confirm the picture is hidden, stop and save before revealing private information.

## Reuse a setup

Choose **Save choices as preset** (Alt+S, or **File > Save choices as preset**) to keep the recording mode, whether to include the microphone, and the save folder. Capture loads them the next time it opens. It does not save which display, window, camera or microphone you chose, so choose those again and run **Check** before you start. A preset is not permission to use a newly connected device, to record a different display, or to start automatically.

## Single-window, app-window, and two-window recording

Recording one window, all the windows of one app, or two windows side by side is experimental: it has not yet been checked on many Windows machines or with every screen reader, and it exists to keep everything else on your screen private. To try it, open **File > Preferences** (Ctrl+,), go to **Experimental**, check **Offer recording one window or an app's windows** (Alt+O), and Save. The screen choices then include each window, marked "Experimental:", and **All windows from** an app; turn it off the same way. Rehearse first and listen to the result. One display and the full desktop are ordinary choices either way. These modes never fall back to the desktop.

What these modes promise, by how they are built:

- **No screen crop, ever.** If a window cannot give its own picture, the check or the recording stops. Capture never records "the part of the screen where the window was", so a window on top of it cannot leak in.
- **The exact window.** A window is known by its handle, its program, and when that program started, never by its title. If the program restarts, recording of that window stops.
- **A covered window stays private.** Capture reads the window's own picture, so a notification or another window on top of it is not in the recording.
- **Lost means black.** A minimized or closed window's place goes black. Nothing else takes its place.
- **Nothing is remembered.** A preset never keeps which windows you chose; every take needs a fresh choice and Check.

What Windows itself limits:

- Menus, drop-down lists and tooltips are separate windows, so a one-window recording does not show them. This is the limit a tutorial meets most often.
- A dialog is a different window too: not recorded in one-window mode, and recorded in app mode only when Windows reports it as the same program.
- Protected content, such as some video services and password managers, records as black.
- A window from a program running as administrator cannot be recorded.
- A minimized window gives no picture, so it records as black.
- Windows 10 draws a yellow border around a window being recorded and does not let it be turned off; Windows 11 does, and Capture asks it to.
- A screen reader's or magnifier's own windows, such as a speech viewer, are not in the recording.
- Resizing the window during a take ends that part of the recording. In app mode, the recording follows an approved window from the selected app and shows black when an unrelated app takes focus. Adding windows opened mid-recording is optional and limited to already approved app processes. Don't use these modes for private material until real Windows visibility, window ownership and transitions have been tested.

To record only some of an app's windows, choose **All windows from** that app, then **Choose windows…** (Alt+W). **Recorded windows** lists the windows that are recorded: select one and press **Leave out** (Alt+L). **Left out** (Alt+T) lists the others, with **Include** (Alt+I) to bring one back. At least one window always stays recorded. Choose OK, and Recording details lists the recorded windows and says how many are left out. A window left out is black in the recording while it is in front. Choosing another screen, or refreshing the sources, records every window again.

To show two windows at once, choose **Experimental: Two windows side by side**. Tab to **Left window** and **Right window** and use the arrow keys to choose a different window in each. They can come from different apps. **Check** names both and makes sure each can provide a picture before you record. You choose audio separately.

Both windows stay in their own slot even when a different program has focus. When one window closes or is minimized, its slot goes black; the other does not move. **Hide screen** blacks out both slots, but not explicitly enabled camera or audio. Use a rehearsal and play back the file. This layout is still experimental and is not verified on Windows.

## Use the status bar and system tray

Press **F6** or **Shift+F6** to enter the status bar. Use Left and Right to move among **Recording**, **Time**, **Sources**, **Privacy**, and **Saved**. **Time** is there only while you record: how long the recording has run, pauses left out, such as "3:12". It is never read out by itself; move to it when you want to know. While you are on it, it does not change under you, so your screen reader is not interrupted every second; move off and back for the current time. Press **Enter** on a field for its main action: **Recording** moves to the Record or Stop and save button, **Sources** moves to your source choices, **Privacy** lists its actions, and **Saved** opens the save folder.

Open a field's context menu with **Shift+F10** or the Menu key. It lists only the actions available now:

- **Recording:** Record, Pause or Resume, Stop and save, Check sources.
- **Sources:** Refresh capture sources, Check camera framing, and Say the framing result again once you have checked.
- **Privacy:** Hide or Show screen, Mute or Unmute microphone.
- **Saved:** Open the folder, and Play last file once there is one.

Every menu ends with **Copy**, which copies what the field says, and **Help for This Cell**. Press **Escape** to return to your previous control.

Use **View > Minimize to system tray** if you need Capture out of the way. In **System tray preferences**, you can also choose whether ordinary Minimize goes to the tray. Minimizing does not stop recording. The tray menu holds **Open QUILL Capture**, **Recording status**, **Check sources**, **Record checked setup**, **Rehearse checked setup**, **Pause** or **Resume**, **Hide screen** or **Show screen**, **Mute microphone** or **Unmute microphone**, **Mark this moment** (while recording, not in a rehearsal), **Stop and save**, **Play last file**, **Tray preferences** and **Exit QUILL Capture**. Commands that do not apply right now are unavailable. Exit is refused while you are recording or saving. The tray icon's tooltip, its **Recording status**, and the status bar's **Recording** cell say **Ready**, **Starting**, **Recording** (Active in the status bar), **Paused**, **Saving** or **Error**; Error stays until your next action, and Recording status says what did not work.

## Stop a recording without returning to Capture

You can control a take while another app is in front: with global shortcuts, or from the tray menu.

### Record with another app in front

Open **Recording > Global Recording Shortcuts**. Arrow to a command, choose **Assign**, press the combination, then choose **Save**. Nothing is assigned by default. You can assign Start, Rehearsal, Pause or Resume, separate Hide and Show Picture commands, Microphone Mute or Unmute, Stop and Save, and Recording Status. Use **Clear** to give a shortcut back to Windows. If Windows cannot register a combination, Capture names the command and keeps your previous settings. Use the Recording menu or tray instead.

Before you use the Start or Rehearsal shortcut, choose sources and run **Check** in Capture. A successful check is good for that setup during this run of the app. Changing or refreshing the sources clears it. Start checks again without bringing Capture forward; it never switches to the active window or desktop as a fallback. Use **Recording Status** to find out what Capture is doing without moving focus. The Stop shortcut is reserved only once a take is starting or recording.

Use **Pause** to stop adding both picture and audio to the file, then **Resume** to continue the same recording. Your recording devices may stay reserved while paused. Wait for confirmation before showing private material. **Hide screen** is different: it covers the selected screen picture but leaves any selected camera and audio running. Press **Stop and Save** from either state. Wait for the final save result before assuming there is a playable file.

Use **Recording > Recording Sounds** to turn the cues on or off. Read **Recording details** for the actual result; hearing a cue is not a substitute for confirming that your file saved. If your microphone is on, headphones help keep alerts and other speaker sounds out of the recording.

## The menus

Press Alt to reach the menu bar. Several commands match a button on the main window, sometimes under a slightly different name; both are given here.

- **File:** **Choose save folder** (the **Change save folder** button), **Save choices as preset**, **Play last file**, **Edit last file in Studio**, **Record again**, **Open save folder**, **Preferences** (Ctrl+,) and **Exit**.
- **View:** **Interactive status bar** (the same as F6), **Recording details**, which moves focus to the read-only details of the current setup or recording, and the system tray commands.
- **Recording:** everything about a take, in the order you use it:
  - **Refresh capture sources** and **Focus capture sources**, which moves focus back to the first source choice.
  - **Check sources** (the **Check** button), **Check Camera Framing**, **Five-second rehearsal** and **Discard last rehearsal**.
  - **Record**, plus **Start recording a checked setup** and **Rehearse a checked setup**, which start the setup you last checked without bringing Capture forward.
  - **Pause or resume** and **Announce recording status**, which tells you what Capture is doing without moving focus.
  - **Toggle screen privacy** (the **Hide screen** button), with separate **Hide screen picture** and **Show screen picture** commands, and **Toggle microphone mute**.
  - **Mark this moment** (Ctrl+Alt+Shift+B).
  - **Stop and save**, then **Check last recording** (Ctrl+Shift+F5).
  - **Global Recording Shortcuts** and **Recording Sounds**.
- **Broadcast** (Alt+B): **Go live** (Ctrl+Alt+Shift+G), **Show the live window**, **Mute everything public** (Ctrl+Alt+Shift+Z), **Who is listening** (Ctrl+Alt+Shift+A), **Hear the broadcast** (Alt+Shift+H) and **Stop the live broadcast** (Ctrl+Alt+Shift+E). See [Broadcast live](#broadcast-live-to-icecast-or-shoutcast).
- **AI** (Alt+I): **Ask** (Ctrl+6), **Ask About a Moment** (Ctrl+F5), **Which AI Am I Using** (Ctrl+8) and **Choose Your AI** (Ctrl+4), then the **Accounts and Usage** submenu: **Use My ChatGPT Subscription** (Alt+F5), **Use My Own AI Key** (Alt+F2), **AI Usage** (Ctrl+Alt+Shift+F2) and **Privacy Agreement** (Ctrl+Alt+Shift+K).
- **Help:** **Command Palette** (Ctrl+Shift+P), this **User Guide** (Ctrl+F1), the **Keyboard Reference**, the **Release Notes**, **Check for Updates** and **Repeat last announcement**.

## Keyboard and help

Press **F1** on any control to hear what it does. The command palette (Ctrl+Shift+P) finds any command by name without hunting through menus. **Help > Repeat last announcement** says Capture's last message again. The [keyboard reference](keyboard-reference.html) lists every key.

In Safe Mode (`--safe-mode`), global shortcuts, recording sounds and AI are off. Recording, checking, broadcasting and the menus still work.

## Report a problem

When something does not work, tell us:

1. What you did, step by step, and what you expected to happen.
2. What happened instead, including anything Capture said. **Help > Repeat last announcement** repeats its last message.
3. Your screen reader and its version, your Windows version, and whether you use the installed or the portable edition.
4. If it is about a recording, the **Copy Report** text from **Check last recording**. It describes the file without including the recording itself.

Send it to support@community-access.org, or open an issue on the QUILL project on GitHub. Do not attach a recording that shows anything private.

## When something goes wrong

- **The check cannot approve a source:** choose that source again. Capture never widens the recording by switching to the desktop or all system sound.
- **Your recording is quiet:** try rehearsal with headphones. Check hardware mute, the selected source, and whether the app is playing audio.
- **Switching the picture failed:** stop and save what you have. Do not assume your screen is hidden or that the microphone stopped.
- **Capture will not close:** it stays open while it is recording or saving, so a take is never lost by accident. Choose **Stop and save**, wait for the saved-file message, then close.
- **A second rehearsal will not start:** choose **Discard last rehearsal** (Alt+L) first.
- **Your save needs attention:** read the status and keep any recovery file named there. Select a folder you can write to before trying again.
- **Check last recording says "Not checked" for every word, or that text recognition is not available:** Windows' own text recognition, or the language it reads, is missing. In Windows Settings, open **Time and language > Language and region**, choose your language and add its optional features. Capture still checks the picture and sound without it.
- **Ask About This Moment says "Choose a picture-capable model under My own key":** add your own key with **AI > Use My Own AI Key** (Alt+F2), with billing turned on at the provider, and choose a model that accepts pictures. The free AI answers **Ask** about a check but does not look at pictures. Nothing was sent.
- **Capture says "This recording has no picture, so there is no moment to ask about":** the last file is **Audio only**. Check last recording still reports its sound.
- **Capture says "Questions about a moment are unavailable in Safe Mode or when AI is off":** start Capture normally, or turn AI on with **AI > Choose Your AI**.
- **Go live says Capture is recording:** stop and save the recording first. Turn on the broadcast's saved copy if you want to keep the show.
- **Test the connection fails:** check the address (no http), port, mount or stream number, and password with your host. A secure connection needs the server's secure port.
- **Listeners hear silence:** check that something is in the stream and that Mute everything public is off.
- **One of several servers keeps dropping:** only its listeners are affected. Test it, give it a lower quality of its own, or turn it off for this show.
- **"... is the same server and mount as ...":** two servers point at one mount. Change one, or turn one off.
- **Titles do not change:** that server streams Ogg; Icecast takes titles for MP3 and AAC only.
- **You are looking for an update:** check Help or search the palette for **Check for updates**. Only the Capture release channel applies to Capture. A source checkout does not update itself.

## Installed and portable editions

The installer adds **QUILL Capture** to Start for the current Windows user.
The installed edition keeps its profile in `%APPDATA%\QUILL Capture`.

For portable use, extract the whole ZIP to a writable folder or USB drive.
Open the extracted `QuillCapture` folder and run `QuillCapture.exe`. Keep
`capture-portable.flag` beside it. Capture keeps its settings, private temporary
files and default recordings under the neighboring `data` folder. If the
folder cannot be written, Capture says so rather than using the computer's
AppData. Choose another folder explicitly if you want to keep a recording
elsewhere. Close Capture before moving the portable folder.

## Find a preference

Open **File > Preferences** or press **Ctrl+,**. Focus starts in **Find a setting**. Type, for example, `stop tone`, `taskbar`, or `hotkeys`. Press Down to enter the matching settings and Enter to move to the control without changing anything. **Ctrl+F** returns to search; Escape clears an active query while focus is in search or its results. To browse without searching, Tab to **Preferences categories**, move with Up and Down, then Tab into the selected page. F1 explains the focused control. Save applies the changed recording sounds and tray setting; Cancel leaves unsaved changes alone.

The **Global shortcuts** and **Devices** categories each have one button, **Configure global recording shortcuts** and **Manage hidden devices**. Each saves any pending changes in Preferences, closes Preferences, and opens its own window with its own Save or Cancel. If you are recording, Stop and Save before changing shortcuts or device visibility.

## Show only the devices you use

Newly discovered cameras and microphones with a verifiable Windows identity appear in Capture's source choices. Include Microphone now also needs a named microphone. A new or returning device does not automatically replace the one you chose. If a selected device is unavailable, choose another one and check the setup before starting.

From Preferences, choose **Devices** and then **Manage hidden devices**. You can also choose **Manage device visibility** from the context menu of **Camera** or **Microphone device**. Either way, the **Capture Device Visibility** window opens. In the list, arrow to a device. Press Space, use the visible Hide in Capture or Show in Capture button, or open its context menu with Shift+F10. Choose OK to keep your changes; Cancel leaves them untouched. You can show an ignored device even while it is disconnected.

These choices apply only to Capture. They do not disable anything in Windows or another QUILL app. A hidden device stays hidden when Windows presents it with the same identity. Capture refreshes its list while idle; changes do not switch sources in an active take. The list shows devices Capture can identify safely. A device missing from the list has not been disabled in Windows.
