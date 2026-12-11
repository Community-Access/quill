# QUILL Capture user guide

**Development preview.** QUILL Capture records audio, video, or both to your computer. You do not need to open Studio, create an account, or upload anything. There is no public release yet: test builds are unsigned and are given to testers directly.

## Make your first recording

Capture opens on **Recording mode**, set to **Video and audio**. Tab moves through the choices below it; each button has its own Alt key.

1. In **Recording mode**, use the arrow keys to choose **Audio only**, **Video only**, or **Video and audio**.
2. In **Screen source**, choose one display unless you deliberately want the whole desktop.
3. To record your voice, check **Include microphone**, then choose your microphone in **Microphone device**. Both are needed: Capture never falls back to the Windows default microphone.
4. To include a program's sound or screen-reader speech, choose it in **Application audio** or **Screen-reader audio**. If a running app is missing, have it play a sound, then choose **Refresh sources** (Alt+E).
5. Choose **Check** (Alt+C) and read **Recording details**. Confirm what is included. A display recording can include notifications and any window shown on that display. The microphone can pick up sounds from your speakers; wear headphones for private screen-reader speech.
6. Choose **Five-second rehearsal** (Alt+O), then **Play last file** (Alt+P), if you want to hear or see what will be recorded. **Discard last rehearsal** (Alt+L) removes it. You keep one rehearsal at a time, so discard it before you rehearse again. A rehearsal cannot be paused.
7. Choose **Record** (Alt+D). At the end, choose **Stop and save** (Alt+T). Wait for the saved-file message, then use **Play last file**. To check the file without watching it, see [Check what was recorded](#check-what-was-recorded).

While recording, **Mute microphone** (Alt+M), **Pause** (Alt+U) and **Hide screen** (Alt+N) are on the main window too.

### Where your files go

Recordings go to a `capture-recordings` folder and rehearsals to a separate `capture-rehearsals` folder, inside Capture's data folder. That is `%APPDATA%\QUILL Capture` for the installed edition and the `data` folder beside `QuillCapture.exe` for the portable one. **Change save folder** (Alt+G) chooses another folder for recordings. **File > Open save folder** opens the folder in File Explorer, and so does Enter on the **Saved** field of the status bar.

Beside each recording, Capture also saves its check, as `<file name>.verification.json` and `.md`. Keep them with the recording: Check last recording reads them.

## Check what was recorded

After you save a recording or a rehearsal, choose **Recording > Check last recording** or press **Ctrl+Shift+F5**. It checks the most recent file Capture saved. Capture looks at the file on this computer. Nothing is sent, and the recording is never changed. It is not available while you are recording.

The **Check Last Recording** window opens with focus in **Result**. While Capture reads the picture you hear "Reading moments of the picture", and then how many moments were read. In Tab order, the window holds:

- **Result** (Alt+R), read-only. Whether the file has the picture and sound you chose, how long it is, whether any sound was silent, then a line for each check that passed or has a problem, then a summary of the picture and of your words. Read it with the arrow keys.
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

## Record yourself with the demo

For a camera-only video, select **No screen (audio or camera only)**, then choose your camera. For a demo with a presenter inset, keep the screen source selected and also choose a camera. The camera is off until you opt in. Sound is selected separately.

Use **Check Camera Framing** (Alt+A) before the take. The local Face in View check can help you center yourself without relying on the picture. If your camera flips the picture, check **The camera gives a mirror image** (Alt+M) in that window so left and right directions come out right; changing it means you run **Check** again. If framing guidance is unavailable, you can still use the camera. Rehearse if you want to check the saved picture and sound together.

## Keep a moment private

Use **Hide screen** and wait for confirmation before showing something private. Hide replaces the picture with black. It does not hide an enabled camera inset or mute the microphone or other audio you chose. Listen for the microphone state, or use **Mute microphone** separately. When you're ready, use **Show screen**. If Capture cannot confirm the picture is hidden, stop and save before revealing private information.

## Reuse a setup

Choose **Save choices as preset** (Alt+S, or **File > Save choices as preset**) to keep the recording mode, whether to include the microphone, and the save folder. Capture loads them the next time it opens. It does not save which display, window, camera or microphone you chose, so choose those again and run **Check** before you start. A preset is not permission to use a newly connected device, to record a different display, or to start automatically.

## Single-window, app-window, and two-window recording

These modes are developer experiments and are off by default. They do not fall back to the desktop. In app mode, the recording follows an approved window from the selected app and shows black when an unrelated app takes focus. Adding windows opened mid-recording is optional and limited to already approved app processes. Don't use these modes for private material until real Windows visibility, window ownership and transitions have been tested.

To show two windows at once, choose **Experimental: Two windows side by side**. Tab to **Left window** and **Right window** and use the arrow keys to choose a different window in each. They can come from different apps. **Check** names both and makes sure each can provide a picture before you record. You choose audio separately.

Both windows stay in their own slot even when a different program has focus. When one window closes or is minimized, its slot goes black; the other does not move. **Hide screen** blacks out both slots, but not explicitly enabled camera or audio. Use a rehearsal and play back the file. This layout is still experimental and is not verified on Windows.

## Use the status bar and system tray

Press **F6** or **Shift+F6** to enter the status bar. Use Left and Right to move among **Recording**, **Sources**, **Privacy**, and **Saved**. Press **Enter** on a field for its main action: **Recording** moves to the Record or Stop and save button, **Sources** moves to your source choices, **Privacy** lists its actions, and **Saved** opens the save folder.

Open a field's context menu with **Shift+F10** or the Menu key. It lists only the actions available now:

- **Recording:** Record, Pause or Resume, Stop and save, Check sources.
- **Sources:** Refresh capture sources, Check camera framing.
- **Privacy:** Hide or Show screen, Mute or Unmute microphone.
- **Saved:** Open the folder, and Play last file once there is one.

Every menu ends with **Copy**, which copies what the field says, and **Help for This Cell**. Press **Escape** to return to your previous control.

Use **View > Minimize to system tray** if you need Capture out of the way. In **System tray preferences**, you can also choose whether ordinary Minimize goes to the tray. Minimizing does not stop recording. The tray menu holds **Open QUILL Capture**, **Recording status**, **Check sources**, **Record checked setup**, **Pause** or **Resume**, **Hide screen** or **Show screen**, **Mute microphone** or **Unmute microphone**, **Stop and save**, **Play last file**, **Tray preferences** and **Exit QUILL Capture**. Commands that do not apply right now are unavailable. Exit is refused while you are recording or saving.

## Stop a recording without returning to Capture

You can control a take while another app is in front: with global shortcuts, or from the tray menu.

### Record with another app in front

Open **Recording > Global Recording Shortcuts**. Arrow to a command, choose **Assign**, press the combination, then choose **Save**. Nothing is assigned by default. You can assign Start, Rehearsal, Pause or Resume, separate Hide and Show Picture commands, Microphone Mute or Unmute, Stop and Save, and Recording Status. Use **Clear** to give a shortcut back to Windows. If Windows cannot register a combination, Capture names the command and keeps your previous settings. Use the Recording menu or tray instead.

Before you use the Start or Rehearsal shortcut, choose sources and run **Check** in Capture. A successful check is good for that setup during this run of the app. Changing or refreshing the sources clears it. Start checks again without bringing Capture forward; it never switches to the active window or desktop as a fallback. Use **Recording Status** to find out what Capture is doing without moving focus. The Stop shortcut is reserved only once a take is starting or recording.

Use **Pause** to stop adding both picture and audio to the file, then **Resume** to continue the same recording. Your recording devices may stay reserved while paused. Wait for confirmation before showing private material. **Hide screen** is different: it covers the selected screen picture but leaves any selected camera and audio running. Press **Stop and Save** from either state. Wait for the final save result before assuming there is a playable file.

Use **Recording > Recording Sounds** to turn the cues on or off. Read **Recording details** for the actual result; hearing a cue is not a substitute for confirming that your file saved. If your microphone is on, headphones help keep alerts and other speaker sounds out of the recording.

## The menus

Press Alt to reach the menu bar. Several commands match a button on the main window, sometimes under a slightly different name; both are given here.

- **File:** **Choose save folder** (the **Change save folder** button), **Save choices as preset**, **Play last file**, **Open save folder**, **Preferences** (Ctrl+,) and **Exit**.
- **View:** **Interactive status bar** (the same as F6), **Recording details**, which moves focus to the read-only details of the current setup or recording, and the system tray commands.
- **Recording:** everything about a take, in the order you use it:
  - **Refresh capture sources** and **Focus capture sources**, which moves focus back to the first source choice.
  - **Check sources** (the **Check** button), **Check Camera Framing**, **Five-second rehearsal** and **Discard last rehearsal**.
  - **Record**, plus **Start recording a checked setup** and **Rehearse a checked setup**, which start the setup you last checked without bringing Capture forward.
  - **Pause or resume** and **Announce recording status**, which tells you what Capture is doing without moving focus.
  - **Toggle screen privacy** (the **Hide screen** button), with separate **Hide screen picture** and **Show screen picture** commands, and **Toggle microphone mute**.
  - **Stop and save**, then **Check last recording** (Ctrl+Shift+F5).
  - **Global Recording Shortcuts** and **Recording Sounds**.
- **AI** (Alt+I): **Ask** (Ctrl+6), **Ask About a Moment** (Ctrl+F5), **Which AI Am I Using** (Ctrl+8) and **Choose Your AI** (Ctrl+4), then the **Accounts and Usage** submenu: **Use My ChatGPT Subscription** (Alt+F5), **Use My Own AI Key** (Alt+F2), **AI Usage** (Ctrl+Alt+Shift+F2) and **Privacy Agreement** (Ctrl+Alt+Shift+K).
- **Help:** **Command Palette** (Ctrl+Shift+P), this **User Guide** (Ctrl+F1), the **Keyboard Reference**, the **Release Notes**, **Check for Updates** and **Repeat last announcement**.

## Keyboard and help

Press **F1** on any control to hear what it does. The command palette (Ctrl+Shift+P) finds any command by name without hunting through menus. **Help > Repeat last announcement** says Capture's last message again. The [keyboard reference](keyboard-reference.html) lists every key.

In Safe Mode (`--safe-mode`), global shortcuts, recording sounds and AI are off. Recording, checking and the menus still work.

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
