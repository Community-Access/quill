# QUILL Capture user guide

QUILL Capture records audio, video, or both to your computer, and can broadcast your sound live to Icecast and SHOUTcast servers. You do not need to open Studio, create an account, or upload anything. Nothing leaves your computer unless you go live or ask an AI.

This guide covers version 1.0.0, which is not released yet. If you have a test copy, Windows may warn you that it is from an unknown publisher.

## Make your first recording

The first time Capture opens, it offers **Guided Setup**: four short steps that choose what to record, your sources, your microphone, then make a five-second test recording. Choose **Yes** to be walked through it, or **No** to set things up yourself. It is always on the **Help** menu as **Guided Setup…**. Every choice in it applies to the main window as you make it, so **Close** keeps what you chose.

Capture's window has four tabs. **Ctrl+Tab** and **Ctrl+Shift+Tab** move between them, and so do **Ctrl+Page Down** and **Ctrl+Page Up**; focus lands on the first control of the new tab. Press Ctrl+Shift+P to find any command by name.

- **What to Record** is where Capture opens: the summary line, **Filter apps**, the **Sources** list, **Screen source**, **Include microphone**, **Microphone device** and **Microphone level**, **Camera**, then **Check** and **Record**.
- **Mix and Rehearse**: **Sources being recorded**, with the selected source's **Level**, **Stereo position**, **Track** and **Effects**, then **Five-second rehearsal**, **Hear my microphone**, and the rehearsal tools. See [Mix each source](#mix-each-source).
- **Recordings**: **Recording details** (the last result), **Play last file**, **Save recording as…**, **Open save folder**, **Check last recording**, **Ask about a moment**, **Edit in Studio**, **Record again** and **Discard last rehearsal**.
- **Options** (**View > Options**, Alt+O): what you set once, such as **Recording mode**, **All system audio**, **Microphone channels** and **Microphone sound**, the save folder, the saved setup and **Refresh sources**.

A button that does not apply right now is not shown at all, so it is never a Tab stop: **Stop and save**, **Pause**, **Mute microphone** and **Hide screen** appear only while recording; **Stop rehearsal** only while a rehearsal plays; **Play last file**, **Save recording as…**, **Edit in Studio** and **Record again** only once there is something to play. Every command stays on the menus.

1. On **What to Record**, the first line, **What will be recorded**, says in one sentence what the next recording holds, for example "Display 1, Zoom and NVDA, with microphone". It changes as you choose.
2. In **Screen source**, choose one display unless you deliberately want the whole desktop. To record sound only, choose **Audio only** in **Recording mode** on **Options**; the screen and camera choices then disappear.
3. In **Sources**, arrow to each program or screen reader you want and press **Space**. The row then says **Recorded** and its place in the order, such as "Zoom, Recorded, 2 of 3". See [Choose what you record](#choose-what-you-record).
4. To record your voice, check **Include microphone**, then choose a device in **Microphone device**, which appears once the box is checked, and set **Microphone level, percent** (Alt+L) just after it if your voice needs to be louder or quieter in the recording. Choose a named microphone if you need that specific input. **Windows default microphone** shows the current default, for example "Windows default microphone (now: Logi USB Headset)". Capture resolves this choice when checking and again when starting. Once the take starts, the chosen device stays fixed. See [Your microphone](#your-microphone).
5. Choose **Check** (Alt+C). The result is spoken, and **Recording details** on **Recordings** keeps it. A display recording can include notifications and any window shown on that display. The microphone can pick up sounds from your speakers; headphones help with that acoustic pickup. They cannot keep speech out of a digital system recording.
6. To hear your mix without making a file, [try it on headphones](#try-the-mix-on-headphones). To check a file, including the picture, choose **Five-second rehearsal** on **Mix and Rehearse** (or **Recording > Five-second rehearsal**, Alt+R then V), then **Play last file** on **Recordings**. **Discard last rehearsal** (Alt+L) removes it. You keep one rehearsal at a time.
7. Choose **Record** (Alt+D). At the end, choose **Stop and save** (Alt+T), which takes Record's place while recording. Record and Stop and save are also on the **Recording** menu, so they work from every tab. Wait for the saved-file message; focus then moves to **Play last file** on **Recordings**, so Enter plays it. Beside it, **Edit in Studio** (Alt+S) opens the recording in QUILL Studio's Chapter Workbench, if Studio is installed, and **Record again** (Alt+G) records another take with the same choices, checking them again first. If nothing could be saved, focus moves to **Recording details** instead, which says why.
8. To keep the take as a file of your own, with your name, folder and format, choose **File > Save recording as…** (Ctrl+Shift+S or F12). See [Save the recording as your own file](#save-the-recording-as-your-own-file).

### Choose what you record

**Sources** is one list of every program that has made sound and every screen reader that is running: NVDA, JAWS and Narrator are listed whether or not they have spoken yet, each as, for example, "JAWS, screen reader". Leave them all out for microphone-only sound. One screen reader can be recorded at a time. Check where private speech could come from before recording any shared desktop, call or browser.

Each row says everything about itself, so arrowing is enough: the name, then **Recorded** with its place ("Recorded, 2 of 3", and ", muted at start" if you chose that) or **Not recorded**, then its level, its track when you record separate tracks, and whether it is **Playing** or **Quiet** at the last refresh. A program can be playing while left out, or quiet while recorded. Press **Space** to switch a row between recorded and not recorded. A quiet source can join later.

**Filter apps**, just before the list, narrows it as you type: "zoom" finds Zoom. When you pause, Capture says how many match. Type **recorded** to see only what will be recorded, or **playing** for what is making sound. **Down Arrow** goes into the list; **Escape** clears the filter. **Show sources** on **Options** offers the same three views as a choice.

If a program is missing, let it play and choose **Refresh sources** on **Options** (Alt+E). Two running copies can have the same name; the process number tells them apart. A program's built-in web page may appear under that program, for example Microsoft Teams (web content). An app recording may include other windows, tabs and child processes belonging to the same program.

If Capture cannot verify or isolate an app, review it or leave it out. Capture never turns on **All system audio** to compensate.

#### Put your sources in order

The recorded sources have an order: the order they are listed in the recording, in **Recording details** and in **Stereo position**. On a recorded row:

- **Alt+Up** and **Alt+Down** move it one place; **Alt+Home** and **Alt+End** move it to the top or the bottom. Capture says where it landed and what is around it, for example "Zoom, 2 of 4, after Chrome, before NVDA". The row keeps saying "2 of 4" when you arrow back to it.
- **Ctrl+I** says the whole order, for example "Recording order: 1 Chrome, 2 Zoom, 3 NVDA. Also recorded: microphone."

A row that is not recorded has no place yet: press Space first.

#### The row's menu

Press the **Applications** key or **Shift+F10** on a row (or right-click it) for its menu: **Include (record)**, **Exclude (do not record)**, **Move up**, **Move down**, **Move to top**, **Move to bottom**, **Say the recording order**, **Start this app muted**, **Level** (25 to 200 percent, or **Other level…**), **Track** (1 to 8, or **Other track…**; a numbered track with one mixed track turns on track files beside it), **Stereo position…** and **Effects…**. During a take it offers **Mute in this recording** instead of Include and Exclude.

#### Set the level and starting mute

Each source's level is on **Mix and Rehearse**, in [Sources being recorded](#mix-each-source); the row's **Level** menu here sets the common values directly, and **Other level…** goes to that source's Level box. **Microphone level, percent**, on What to Record after **Microphone device**, is your voice's level, and the same value as the microphone row's Level. Type a number from 0 to 200, use the arrows in steps of 5, or use Page Up and Page Down in steps of 10. At 100 percent the input level is unchanged. A setting of 30 percent can put music behind narration. These settings affect the recording and the headphone rehearsal. They leave Windows volume and the player's own sound unchanged.

**Zero percent still passes a signal at −60 dB.** Leave the source out to keep it private. For a recorded app that should start silently, choose **Start this app muted** in its row's menu; the row then says "muted at start". It is per app: each app you want silent at the start gets its own. During a take, **Space** on that row toggles mute. The source keeps its place on the timeline.

#### Set stereo position

Open **Stereo position** (the row's menu, or **Advanced stereo position** on **Mix and Rehearse**) with sound sources recorded. In **Position by**, choose **Source** to move one input or **Track** to move the sources sharing a track together. Choose the **Source or track**, then type a whole number or use the keys. The range runs from −100 at the left through 0 at the center to 100 at the right. **Up** and **Down** move by 1 and **Page Up** and **Page Down** by 10; Up and Page Up move toward the right. **Home** goes to full left and **End** to full right. **Left**, **Center** and **Right** set those positions directly. After a key or one of those buttons moves the position, Capture says where it is in words, such as "30% left" or "Center". Typed numbers are not repeated, because your screen reader already reads them. Closing the window says nothing: your screen reader already tells you where focus lands.

For one source at a time, **Stereo position** under [Sources being recorded](#mix-each-source) does the same with the keys above, the microphone included.

For a tutorial, leave the microphone centered and set music to 20 on the right. Choose **OK** to hear the change in the active rehearsal. **Cancel** leaves the original settings intact. Use **Check rehearsal in mono** to hear how the balance holds up in both ears.

### Record all system audio

**All system audio**, on **Options**, starts off. Leave every app and screen reader out of **Sources** first. Press Space on **All system audio** and listen to the warning. **No** is the default. Choosing **Yes** can record speech from a screen reader, notifications and sound outside a selected window. If you need private speech, leave this box unchecked and select individual programs.

The microphone stays independent. Use **Check** and **What's Being Recorded?** (Alt+Shift+A) before you start. **Mute every app** (Alt+Shift+M) silences the system track without muting the microphone. Press it again to restore playback to the recording. Selecting Video only or loading a setup turns off system recording.

### Hear my microphone

**Hear my microphone**, on **Mix and Rehearse** and in the **Mix** menu, plays your microphone live to your playback device, so you can hear how it sounds while you test or rehearse. It is off until you turn it on, and the first time each session Capture asks whether your headphones are on: **No** is the default. **Use headphones.** Through speakers the microphone picks itself up and howls. It uses the microphone chosen in **Microphone device** on **What to Record**. It turns itself off when a full recording starts (a five-second rehearsal keeps it), when **Rehearse the mix** needs the sound devices, and when Capture closes.

### Try the mix on headphones

Connect headphones and make them the default Windows playback device. Begin at a comfortable listening volume. An open microphone can pick up speakers and cause feedback. When Capture asks whether your headphones are connected and selected, **No** is the default.

Choose **Audio only** or **Video and audio**. The rehearsal tools are on **Mix and Rehearse**, and the **Mix** menu and the command palette (Ctrl+Shift+P) offer the same commands.

- **Test this source** plays a short two-note chime at the selected row's level and stereo position. The chime cannot tell you whether the program itself is connected or playing. **Back to sources** returns to the Sources list on What to Record.
- For live sound, set **Rehearsal audio** to **Live sources**, then choose **Rehearse the mix** (Ctrl+F8). Speak into the chosen microphone or play a selected app. Adjust recording levels, mute or stereo position to hear the result. Changing the approved sources can stop the rehearsal.
- To practice without taking sound from a program or microphone, select **Music sample**, **Speech sample** or **Music and speech samples** and choose **Rehearse the mix**. The samples work offline. Leave **Loop samples until stopped** unchecked to play once, or check it before starting to repeat the samples.
- **Rehearsal volume, percent** controls playback within a digital peak limit. **Check rehearsal in mono** lets you hear the combined sound. Neither changes the recording.

**Stop rehearsal** appears while a rehearsal plays; it, **Ctrl+Shift+F8** and Escape stop it. Monitoring ends after five minutes without an adjustment or restart. Wait for rehearsal to stop before recording or broadcasting.

#### Compare the same five seconds

1. Select the real sources you want to check, then choose **Capture a rehearsal**. After you confirm the headphones, Capture holds five seconds of the selected audio in memory and plays it back. The excerpt can contain private speech. No picture is taken.
2. Change one recording level or stereo position. **Play from beginning**, which appears once there is something to replay, plays the same passage at the new settings. It cannot rewind a live app.
3. **Compare with previous settings** and **Undo last adjustment** appear once you have adjusted something during the rehearsal. Compare switches between the previous and current settings; Undo restores the preceding level or position.
4. **Stop rehearsal** stops playback. **Discard captured audio** clears the excerpt. Capture never adds this excerpt to **Play last file** or saves it as a recording.

To inspect a file with video or check your final file format, use **Five-second rehearsal** instead. Play the saved trial with **Play last file** and remove that file with **Discard last rehearsal**.

### During a take

While recording, **Stop and save** (Alt+T), **Pause** (Alt+U), **Mute microphone** (Alt+M, when the microphone is included) and **Hide screen** (Alt+N, when a screen is recorded) take the place of Check and Record on **What to Record**. **Pause** is not offered during a five-second rehearsal.

**Recording > Mute every app** (Alt+Shift+M) silences the app or system sound while the microphone continues. A mute made during the take ends with that take. **Start this app muted** applies to future takes until changed.

Use **Recording > What's Being Recorded?** (Alt+Shift+A) before and during a take. A source that is included can be waiting, quiet, muted or disconnected. Hiding the picture leaves audio recording.

### Where your files go

Recordings go to a `capture-recordings` folder and file-based **Five-second rehearsal** trials to a separate `capture-rehearsals` folder, inside Capture's data folder. That is `%APPDATA%\QUILL Capture` for the installed edition and the `data` folder beside `QuillCapture.exe` for the portable one. **Change save folder** on **Options** (or **File > Choose save folder**) chooses another folder for recordings. **File > Open save folder** opens the folder in File Explorer, and so does Enter on the **Saved** field of the status bar.

Beside each recording, Capture also saves its check, as `<file name>.verification.json` and `.md`. Keep them with the recording: Check last recording reads them. If you marked moments, a `<file name>.cue` is saved beside it too; see [Mark a moment](#mark-a-moment).

A recording with a picture is always MP4. For a recording without one, choose the file type in **Preferences > File format**, **Sound-only file format**: M4A (the default), MP3, WAV, FLAC or Opus. The next recording uses the new choice; run **Check** again before using the global Start shortcut.

### Save the recording as your own file

Every take is first written to the recordings folder under a name Capture makes up, such as "Sound - 2026-12-14 101500.m4a". **File > Save recording as…** (Ctrl+Shift+S, or F12 as in Word; also the **Save recording as…** button on **Recordings**) makes it yours: the standard Save As window opens on the folder you last saved to, with the take's name filled in.

- **File name** and the folder are chosen as in any Windows program.
- **Save as type** is the format and its quality together: **WAV**, 16-bit or 24-bit, for editing; **FLAC**, lossless and smaller than WAV; **MP3** at 32, 48 or 64 kbps for speech (an hour at 32 kbps is about 14 MB), or 96, 128, 192 or 320 kbps; **M4A (AAC)** at 64, 128 or 256 kbps; **Opus** at 24 or 32 kbps for speech, or 64 or 128 kbps; and **Ogg Vorbis** at 96 or 160 kbps. A take with a picture also offers **MP4 video, as recorded**, which copies picture and sound without changing them; any sound format saves just its sound.
- If you type an extension that does not match the type, the type wins: "talk.mp3" saved as WAV is "talk.wav".
- If the take has separate tracks (see [One track, separate tracks, or both](#one-track-separate-tracks-or-both)), one more question follows: **One mixed file**, **One file per track, lined up for a multitrack editor**, or **Both**. Track files are named after your file, such as "interview - Track 2 - Zoom.mp3", and in the format you chose. A take recorded as separate tracks only has no mixed file, so all its tracks are saved without asking.

The file gets a title (its name), the date it was recorded and the note "Recorded with QUILL Capture", wherever the format keeps them. Saving runs in the background: the status bar shows how far it has got, in steps of ten percent, and when it is done Capture says one sentence, such as "Saved interview.mp3, MP3 64 kbps, 12 minutes." **Recording details** adds the folder. Capture uses the same converter as Quill Converter, so a file it cannot write fails with the converter's reason, and nothing half-written is left behind.

Capture remembers the folder, the type and your tracks answer for the next Save As.

**Stop a save.** **File > Cancel save**, or **Escape** in the main window while a save runs, stops it. Capture removes only the unfinished file it was writing; your take, any file you were replacing, and any track file already finished are left as they were. It says "Save cancelled." once, and the take stays unsaved. While a rehearsal plays, Escape stops the rehearsal instead; use File > Cancel save. If you close Capture while it is saving, it asks "Capture is still saving interview.mp3. Stop the save and close, or keep saving?" **Keep saving** is the default, for Enter and Escape alike; **Stop the save and close** stops it as Cancel save does and then closes.

- **File > Save recording** (Ctrl+S) saves the take again where you last saved it, in the same format; when that file is already there, it just says so. The first time, it is Save As.
- **File > Save a copy…** writes another file, in any format, without changing where Save puts the take.

**A take you have not saved.** Until you save it, closing Capture, or pressing **Record** or **Record again**, first asks "Save this recording before closing QUILL Capture?" (or "before recording another?"), with **Save**, **Don't Save** and **Cancel**. Enter and Escape are Cancel. **Don't Save** deletes nothing: the take stays in the folder Capture recorded it to, and the question names that folder. **Save** opens Save As; after saving before a new take, press Record again when you are ready, so a recording never starts on its own. Rehearsals are never asked about, and neither is a take started by a global shortcut, because a question would appear over whatever program you are in.

### One track, separate tracks, or both

For editing in a multitrack editor, choose **Preferences > File format**, **Sound tracks**: **One mixed track** (the default: one file to play or share), **Separate tracks**, or **Both: one mixed track and separate tracks**. With separate tracks or both, each source has a track number. Your microphone is on track 1 to begin with. Each program you include goes on the next free track, and the **Track** column in Sources says which; to change any source's track, the microphone's included, use **Track** under [Sources being recorded](#mix-each-source) on **Mix and Rehearse**, or a program's row **Track** menu. Sources with the same number share a track, so you can put the microphone on track 1 and music and a browser together on track 2. Recording details names every track before you start. Separate tracks are WAV files beside the recording, named by track number and source, such as "Talk - Track 2 - Music and Browser.wav". Every track starts at the same moment as the recording and lasts exactly as long, silent where its sources were, so they line up in any multitrack editor, including QUILL Studio. With **Separate tracks**, a recording with no picture keeps only the tracks, and Play and Edit in Studio use the first track; a video always keeps its mixed sound too, so it still plays anywhere. If a track cannot be made, the mixed recording is kept and Capture says so.

## Mix each source

**Sources being recorded** (Alt+S), at the top of **Mix and Rehearse**, lists everything the next recording holds: your microphone when **Include microphone** is checked, then each recorded program and screen reader in the recording order. Each row says all of it, for example "JAWS, screen reader, level 80 percent, center, Track 2, Voice compression", so arrowing is enough; arrowing never changes anything.

Below the list, four controls adjust the selected source. Their names follow the row, so your screen reader says whose they are:

- **Level for JAWS, percent** (Alt+L): 0 to 200; arrows by 5, Page Up and Page Down by 10, or type it. 100 is as it plays.
- **Stereo position for JAWS, -100 left to 100 right** (Alt+P): Up and Down by 1, Page Up and Page Down by 10, Home full left, End full right; once the keys rest, Capture says the position in words.
- **Track for JAWS** (Alt+T): with one mixed track, the row says **Mixed track** and everything is in the mix. Choosing a numbered track also saves a WAV file per track beside the recording, and keeps the mixed track: Capture turns on **Both: one mixed track and separate tracks** and says so. Each track says who else is on it ("Track 2, shared with Zoom"); sources on the same number share a file. A track is applied when you settle on it (Enter, closing the list, or Tab away), so arrowing through the tracks changes nothing on the way. To go back to one file, choose **Mixed track only, no track files** here, or **One mixed track** in **Preferences > File format**.
- **Effects for JAWS…** (Alt+E): see below.

**Enter** on a row goes to its Level. The **Applications** key (or Shift+F10) opens the row's menu: **Level**, **Stereo Position**, **Track**, **Effects…** and **Remove from Recording** (also the Delete key on a row), which leaves the source out (for the microphone, it unchecks Include microphone). Every change is used by **Rehearse the mix** at once and by the next recording; the row is rewritten in place.

### Effects for each source

**Effects…** opens a window for the selected source alone. Every effect is one QUILL already uses elsewhere, and each runs on that source before it is mixed and before its own track file.

The window has two groups, and your screen reader says the group's name as Tab moves into it.

**Heard while you rehearse, and recorded as they sound** (the group **Heard while rehearsing and recording**):

- **Compression**: **Off**, **Gentle**, **Voice** or **Strong**, then **Compression threshold, decibels** and **Compression ratio, to 1**, which show what the preset does; changing either makes a **Custom** setting.
- **Gate: turn the sound down between phrases**, **Bass cut: take out rumble below 80 hertz** and **Limiter: keep peaks below -1 decibel**.

**Applied when the recording is saved, not heard while rehearsing** (the group of that name):

- **Equalization**: **Off**, **Voice clarity**, **Podcast voice**, **Warmth** or **Brightness**.
- **De-esser**, **Noise reduction** and **Remove hum**.
- **Loudness**: evens the source out to **Podcast, -16 LUFS**, **Streaming, -14 LUFS**, **Audiobook, -20 LUFS** or **Broadcast, -23 LUFS**. Its Level still sets its balance against the others. Loudness is measured over the whole take, which is why it cannot be heard in a rehearsal.

The row then names the effects that are on, such as "Voice compression, Voice clarity EQ". Capture remembers each source's effects by what it is: the microphone, a screen reader by name, a program by its program file. For the microphone, the live effects are the same settings as **Microphone sound…** on Options, so the two always agree.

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
- **A program or device that stops.** Capture names the source, and the rest keeps recording.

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

Before anything is sent, Capture shows you exactly what will go: the company (or, on your ChatGPT plan, your account), the model, the address it is sent to, the picture's fingerprint and your question. Nothing is sent unless you choose Yes, and only that one moment goes, as a new picture with no hidden details. The picture holds whatever was on your screen at that moment, so ask only about a moment you are happy to share. The answer appears in **Answer** and focus moves there. If you close the window before it arrives, the answer is discarded.

This needs an AI that can see pictures. There are two ways:

- **Your ChatGPT plan.** Use **AI > Use My ChatGPT Subscription** (Alt+F5) to sign in with your ChatGPT account in your browser, and choose a model that accepts pictures. The question counts toward your plan's allowance; no API key is used.
- **Your own AI key.** Use **AI > Use My Own AI Key** (Alt+F2) to add one, with billing turned on at the provider, and choose a model that accepts pictures.

Then use **AI > Choose Your AI** (Ctrl+4) to choose it. **AI > Which AI Am I Using** (Ctrl+8) tells you what is chosen now. The answer can be wrong, so treat the moment itself as the better witness.

**AI > Ask** (Ctrl+6) answers questions about your last check, such as "Is this recording ready to share?". It knows the check once you have closed the Check Last Recording window. It is told the check's results and which of your words were found. It is never told the recording, a picture, a folder path, a window title or the words read from your screen; the recording's file name can appear in a result.

In Safe Mode, or with AI turned off, nothing is sent.

### AI task notifications

When you start an AI task or ask the AI something and then go to another program, QUILL Capture can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open **Choose Your AI** in the AI menu and choose a level in **Notify me about AI tasks**. Your choice is saved at once.

What to expect:

- A notification appears only while QUILL Capture is in the background. When QUILL Capture is in front, it tells you the usual way instead.
- QUILL Capture never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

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

**To record a Zoom, Teams or other call,** check **Include microphone** for your own voice and include the meeting program in **Sources** (Space) for everyone else. Capture takes that program's sound directly; nothing extra needs installing. Tell the people in the call that you are recording.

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

Choose **File > Save choices as preset** while idle. Capture stores one setup locally and loads it for review on the next launch. Saving again replaces that setup. If you included a running app, Capture asks whether the same verified executable may be included after restarts. Choose **No** to leave the existing preset unchanged.

The setup can remember the recording mode and folder, microphone selection, channels, level and track, sound track mode, stereo positions and selected app files. It stores the file path and identity, inclusion, level, starting mute and track for each saved app. Excluded file choices can remain in the setup for later use. To forget one, exclude the row, press **Delete** on it and save again. Protect the data folder if those paths are sensitive.

At the next launch, review **Sources** and **Microphone device**. A saved **Windows default microphone** choice follows the current Windows setting. Missing, changed or ambiguous app choices may be omitted. Select them again only after checking the file. If the saved microphone is unavailable, choose the intended device yourself. Choose the screen, windows or camera again. A screen reader in **Sources** and **All system audio** require fresh choices. The setup cannot start a recording or carry over temporary **Mute every app** state. Run **Check** and listen to **What's Being Recorded?** before starting.

## Single-window, app-window, and two-window recording

Recording one window, all the windows of one app, or two windows side by side is experimental. It is meant to keep everything else on your screen private, but we have not yet tried it on many computers or with every screen reader. To try it, open **File > Preferences** (Ctrl+,), go to **Experimental**, check **Offer recording one window or an app's windows** (Alt+O), and Save. The screen choices then include each window, marked "Experimental:", and **All windows from** an app; turn it off the same way. Rehearse first and listen to the result. One display and the full desktop are ordinary choices either way. These modes never fall back to the desktop.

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
- Resizing the window during a take ends that part of the recording. In app mode, the recording follows an approved window from the selected app and shows black when an unrelated app takes focus. Adding windows opened mid-recording is optional and limited to already approved app processes. We have not tested these modes on enough computers to promise that they keep everything else private, so do not use them near private material yet.

To record only some of an app's windows, choose **All windows from** that app, then **Choose windows…** (Alt+W). **Recorded windows** lists the windows that are recorded: select one and press **Leave out** (Alt+L). **Left out** (Alt+T) lists the others, with **Include** (Alt+I) to bring one back. At least one window always stays recorded. Choose OK, and Recording details lists the recorded windows and says how many are left out. A window left out is black in the recording while it is in front. Choosing another screen, or refreshing the sources, records every window again.

To show two windows at once, choose **Experimental: Two windows side by side**. Tab to **Left window** and **Right window** and use the arrow keys to choose a different window in each. They can come from different apps. **Check** names both and makes sure each can provide a picture before you record. You choose audio separately.

Both windows stay in their own slot even when a different program has focus. When one window closes or is minimized, its slot goes black; the other does not move. **Hide screen** blacks out both slots, but not explicitly enabled camera or audio. Use a rehearsal and play back the file.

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

Open **Recording > Global Recording Shortcuts**. Arrow to a command, choose **Assign**, press the combination, then choose **OK**. Nothing is assigned by default. You can assign Start, Rehearsal, Pause or Resume, separate Hide and Show Picture commands, Microphone Mute or Unmute, Stop and Save, and Recording Status. Use **Clear** to give a shortcut back to Windows. If Windows cannot register a combination, Capture names the command and keeps your previous settings. Use the Recording menu or tray instead.

Before you use the Start or Rehearsal shortcut, choose sources and run **Check** in Capture. A successful check is good for that setup during this run of the app. Changing or refreshing the sources clears it. Start checks again without bringing Capture forward; it never switches to the active window or desktop as a fallback. Use **Recording Status** to find out what Capture is doing without moving focus. The Stop shortcut is reserved only once a take is starting or recording.

Use **Pause** to stop adding both picture and audio to the file, then **Resume** to continue the same recording. Your recording devices may stay reserved while paused. Wait for confirmation before showing private material. **Hide screen** is different: it covers the selected screen picture but leaves any selected camera and audio running. Press **Stop and Save** from either state. Wait for the final save result before assuming there is a playable file.

Use **Recording > Recording Sounds** to turn the cues on or off. Read **Recording details** for the actual result; hearing a cue is not a substitute for confirming that your file saved. If your microphone is on, headphones help keep alerts and other speaker sounds out of the recording.

## The menus

Press Alt to reach the menu bar. Several commands match a button on the main window, sometimes under a slightly different name; both are given here.

- **File:** **Save recording** (Ctrl+S), **Save recording as** (Ctrl+Shift+S or F12; the **Save recording as…** button), **Save a copy**, **Cancel save** (Escape while saving), **Choose save folder** (the **Change save folder** button), **Save choices as preset**, **Play last file**, **Edit last file in Studio**, **Record again**, **Open save folder**, **Back Up Family Settings** (Ctrl+Shift+F10), **Restore Family Settings** (Ctrl+Shift+F11), **Preferences** (Ctrl+,) and **Exit**.
- **View:** **Interactive status bar** (the same as F6), **Recording details**, which turns to **Recordings** and moves focus to the read-only details of the current setup or recording, **Options** (Alt+O), which turns to the **Options** tab, and the system tray commands.
- **Recording:** everything about a take, in the order you use it:
  - **Refresh capture sources** and **Focus capture sources**, which turns to **What to Record** and moves focus to the Sources list.
  - **Check sources** (the **Check** button), **Check Camera Framing**, **Five-second rehearsal** and **Discard last rehearsal**.
  - **Record**, plus **Start recording a checked setup** and **Rehearse a checked setup**, which start the setup you last checked without bringing Capture forward.
  - **Pause or resume** and **Announce recording status**, which tells you what Capture is doing without moving focus.
  - **Toggle screen privacy** (the **Hide screen** button), with separate **Hide screen picture** and **Show screen picture** commands, and **Toggle microphone mute**.
  - **Mute every app** (Alt+Shift+M) and **Mark this moment** (Ctrl+Alt+Shift+B).
  - **Stop and save**, **Check last recording** (Ctrl+Shift+F5) and **What's Being Recorded?** (Alt+Shift+A).
  - **Global Recording Shortcuts** and **Recording Sounds**.
- **Mix** (Alt+X): **Advanced stereo position**, **Test this source**, **Back to sources**, **Play from beginning**, **Stop rehearsal** (Ctrl+Shift+F8), **Rehearse the mix** (Ctrl+F8), **Capture a rehearsal**, **Compare with previous settings**, **Undo last adjustment**, **Discard captured audio** and **Hear my microphone**.
- **Broadcast** (Alt+B): **Go live** (Ctrl+Alt+Shift+G), **Show the live window**, **Mute everything public** (Ctrl+Alt+Shift+Z), **Who is listening** (Ctrl+Alt+Shift+A), **Hear the broadcast** (Alt+Shift+H) and **Stop the live broadcast** (Ctrl+Alt+Shift+E). See [Broadcast live](#broadcast-live-to-icecast-or-shoutcast).
- **AI** (Alt+I): **Ask** (Ctrl+6), **Ask About a Moment** (Ctrl+F5), **Which AI Am I Using** (Ctrl+8) and **Choose Your AI** (Ctrl+4), then the **Accounts and Usage** submenu: **Use My ChatGPT Subscription** (Alt+F5), **Use My Own AI Key** (Alt+F2), **AI Usage** (Ctrl+Alt+Shift+F2) and **Privacy Agreement** (Ctrl+Alt+Shift+K).
- **Help:** **Command Palette** (Ctrl+Shift+P), **Guided Setup**, this **User Guide** (Ctrl+F1), the **Keyboard Reference**, the **Release Notes**, **What's New** (Ctrl+Shift+F1), **Changelog** (Alt+Shift+F12), **Check for Updates**, **Family News** (Ctrl+Alt+Page Down) and **Repeat last announcement**.

## Keyboard and help

Press **F1** on any control to hear what it does. The command palette (Ctrl+Shift+P) finds any command by name without hunting through menus. **Help > Repeat last announcement** says Capture's last message again. The [keyboard reference](keyboard-reference.html) lists every key.

In Safe Mode (`--safe-mode`), global shortcuts, recording sounds and AI are off. Recording, checking, broadcasting and the menus still work.

## Report a problem

When something does not work, tell us:

1. What you did, step by step, and what you expected to happen.
2. What happened instead, including anything Capture said. **Help > Repeat last announcement** repeats its last message.
3. Your screen reader and its version, your Windows version, and whether you use the installed or the portable edition.
4. If it is about a recording, the **Copy Report** text from **Check last recording**. It describes the file without including the recording itself.

Send it to support@community-access.org. Do not attach a recording that shows anything private.

## When something goes wrong

- **The check cannot approve a source:** choose that source again. Capture never widens the recording by switching to the desktop or all system sound.
- **Your recording is quiet:** try rehearsal with headphones. Check hardware mute, the selected source, and whether the app is playing audio.
- **Switching the picture failed:** stop and save what you have. Do not assume your screen is hidden or that the microphone stopped.
- **Capture will not close:** it stays open while it is recording or saving, so a take is never lost by accident. Choose **Stop and save**, wait for the saved-file message, then close.
- **A second file trial will not start.** Choose **Discard last rehearsal** (Alt+L) first. For temporary audio, use **Discard captured audio** instead.
- **Your save needs attention:** read the status and keep any recovery file named there. Select a folder you can write to before trying again.
- **Check last recording says "Not checked" for every word, or that text recognition is not available:** Windows' own text recognition, or the language it reads, is missing. In Windows Settings, open **Time and language > Language and region**, choose your language and add its optional features. Capture still checks the picture and sound without it.
- **Ask About This Moment says "Sign in to My ChatGPT plan ... or choose a picture-capable model under My own key":** sign in with **AI > Use My ChatGPT Subscription** (Alt+F5), or add your own key with **AI > Use My Own AI Key** (Alt+F2) with billing turned on at the provider; either way, choose a model that accepts pictures in **Choose Your AI** (Ctrl+4). The free AI answers **Ask** about a check but does not look at pictures. Nothing was sent.
- **Capture says "This recording has no picture, so there is no moment to ask about":** the last file is **Audio only**. Check last recording still reports its sound.
- **Capture says "Questions about a moment are unavailable in Safe Mode or when AI is off":** start Capture normally, or turn AI on with **AI > Choose Your AI**.
- **Go live says Capture is recording:** stop and save the recording first. Turn on the broadcast's saved copy if you want to keep the show.
- **Test the connection fails:** check the address (no http), port, mount or stream number, and password with your host. A secure connection needs the server's secure port.
- **Listeners hear silence:** check that something is in the stream and that Mute everything public is off.
- **One of several servers keeps dropping:** only its listeners are affected. Test it, give it a lower quality of its own, or turn it off for this show.
- **"... is the same server and mount as ...":** two servers point at one mount. Change one, or turn one off.
- **Titles do not change:** that server streams Ogg; Icecast takes titles for MP3 and AAC only.
- **You are looking for an update:** choose **Help > Check for Updates**. Until 1.0.0 is released, it says there is nothing to download.

## Installed and portable editions

The installer adds **QUILL Capture** to Start for the current Windows user.
Setup offers **Create a desktop icon**; it starts unchecked, and an update
keeps whatever you chose last time. The last page has **Launch QUILL Capture
now**, already checked, so QUILL Capture opens when you choose **Finish**.
The installed edition keeps its profile in `%APPDATA%\QUILL Capture`.

For portable use, extract the whole ZIP to a writable folder or USB drive.
Open the extracted `QuillCapture` folder and run `QuillCapture.exe`. Keep
`capture-portable.flag` beside it. Capture keeps its settings, private temporary
files and default recordings under the neighboring `data` folder. If the
folder cannot be written, Capture says so rather than using the computer's
AppData. Choose another folder explicitly if you want to keep a recording
elsewhere. Close Capture before moving the portable folder.

## Moving to a new computer

On the old computer, choose **File > Back Up Family Settings...**
(Ctrl+Shift+F10). Choose a folder and a name, and save. The file is one
ordinary zip with the settings of every QUILL app on the computer, QUILL Capture's settings, preset, sources and effects
among them. Copy it to the new computer by memory stick, email or a cloud folder.

On the new computer, install QUILL Capture, choose **File > Restore Family
Settings...** (Ctrl+Shift+F11) and pick the file. If another QUILL app is
open, QUILL Capture names it and asks you to close it first, and nothing is
changed. Otherwise it says which apps' settings the backup has and asks whether
to restore them; No is the default. Even after Yes nothing is written yet: close
QUILL Capture, and the settings are put back the next time a QUILL app
starts while no other QUILL app is open. That app tells you what it restored.

The same two commands, and the same file, are in every other QUILL app and in
QuillVille's Tools menu, so a backup made in any of them restores here.

Your recordings are files in the folder you chose, so copy those yourself. Your
broadcast servers come along without their passwords. In a portable copy, Back Up
saves the settings in that copy's own `data` folder.

Caches, logs, recordings and downloads stay behind. So do passwords, keys and
sign-ins: Windows protects them for the old computer only, so you sign in again
on the new one. The whole story, with where each app keeps its data, is on the
website: [Moving to a new computer](https://www.quillforall.org/moving-to-a-new-computer.html).

## Find a preference

Open **File > Preferences** or press **Ctrl+,**. Focus starts in **Find a setting**. Type, for example, `stop tone`, `taskbar`, or `hotkeys`. Press Down to enter the matching settings and Enter to move to the control without changing anything. **Ctrl+F** returns to search; Escape clears an active query while focus is in search or its results. To browse without searching, Tab to **Preferences categories**, move with Up and Down, then Tab into the selected page. F1 explains the focused control. Save applies the changed recording sounds and tray setting; Cancel leaves unsaved changes alone.

The **Global shortcuts** and **Devices** categories each have one button, **Configure global recording shortcuts** and **Manage hidden devices**. Each saves any pending changes in Preferences, closes Preferences, and opens its own window with its own Save or Cancel. If you are recording, Stop and Save before changing shortcuts or device visibility.

## Show only the devices you use

Newly discovered cameras and microphones with a verifiable Windows identity appear in Capture's source choices. If you check **Include microphone**, choose a named input or explicitly select **Windows default microphone**. A new or returning device does not automatically replace the one you chose. If a selected device is unavailable, choose another one and check the setup before starting.

From Preferences, choose **Devices** and then **Manage hidden devices**. You can also choose **Manage device visibility** from the context menu of **Camera** or **Microphone device**. Either way, the **Capture Device Visibility** window opens. In the list, arrow to a device. Press Space, use the visible Hide in Capture or Show in Capture button, or open its context menu with Shift+F10. Choose OK to keep your changes; Cancel leaves them untouched. You can show an ignored device even while it is disconnected.

These choices apply only to Capture. They do not disable anything in Windows or another QUILL app. A hidden device stays hidden when Windows presents it with the same identity. Capture refreshes its list while idle; changes do not switch sources in an active take. The list shows devices Capture can identify safely. A device missing from the list has not been disabled in Windows.
