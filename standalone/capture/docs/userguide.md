# QUILL Capture user guide

**Development preview.** QUILL Capture records audio, video, or both to your computer. You do not need to open Studio, create an account, or upload anything. This preview runs from the QUILL source checkout; there is no Capture installer or public release yet.

## Make your first recording

1. Open QUILL Capture and choose **Audio only**, **Video only**, or **Video and audio**.
2. Pick the sources you want. Choose one display unless you deliberately want the whole desktop. To record voice, turn on the microphone. To include a program's sound or screen-reader speech, pick its audio source separately. If a running app is missing, have it play a sound, then refresh the list.
3. Use **Check** and read **Recording details**. Confirm what is included. A display recording can include notifications and any window shown on that display. The microphone can pick up sounds from your speakers; wear headphones for private screen-reader speech.
4. Use **Five-second rehearsal** and **Play last file** if you want to hear or see what will be recorded. Discard the last rehearsal if you don't want to keep it.
5. Select **Record**. At the end, choose **Stop and save**. Wait for the saved-file message, then use **Play last file**. Your recordings and rehearsals are stored in separate local folders; choose a different recording folder before starting if you prefer.

## Check what was recorded

After you save a recording or a rehearsal, choose **Recording > Check last recording** or press **Ctrl+Shift+F5**. Capture looks at the saved file on this computer. Nothing is sent.

- **Result** says whether the file has the picture and sound you chose, how long it is, and whether any sound was silent.
- **Moments** lists a few evenly spaced moments of the picture. Each one says whether the picture was blank or how many words Capture could read. Blank is expected while Hide screen was on.
- **Words to look for** checks the picture for you. Type words you expect on screen, such as a window name or a button, separated by commas. Then choose **Look**. Capture says when each word was found, or that it was not found. A word that is never found is a sign the picture is not what you meant.

Capture reads the words with Windows OCR, the same local reader QUILL Scan uses. The moments are deleted when you close the window. Your recording is never changed.

### Ask AI about a moment

You can also ask an AI about one moment. Choose the moment, type a question in **Question about the selected moment**, and choose **Ask About This Moment**. You can also press **Ctrl+F5** or choose **AI > Ask About a Moment**.

Before anything is sent, Capture shows you exactly what will go: the company, the model, the picture's fingerprint and your question. Nothing is sent unless you choose Yes. This needs your own AI key with a model that can see pictures. Use **AI > Choose Your AI** to set one up. The answer can be wrong, so treat the moment itself as the better witness.

**AI > Ask** (Ctrl+6) answers questions about the last check. It is told the check's results and which of your words were found. It is never told the recording, a picture, a file path, a window title or the words on your screen.

In Safe Mode, or with AI turned off, nothing is sent.

## Record yourself with the demo

For a camera-only video, select **No screen (audio or camera only)**, then choose your camera. For a demo with a presenter inset, keep the screen source selected and also choose a camera. The camera is off until you opt in. Sound is selected separately.

Use **Check Camera Framing** before the take. The local Face in View check can help you center yourself without relying on the picture. If framing guidance is unavailable, you can still use the camera. Rehearse if you want to check the saved picture and sound together.

## Keep a moment private

Use **Hide screen** and wait for confirmation before showing something private. Hide replaces the picture with black. It does not hide an enabled camera inset or mute the microphone or other audio you chose. Listen for the microphone state, or use **Mute microphone** separately. When you're ready, use **Show screen**. If Capture cannot confirm the picture is hidden, stop and save before revealing private information.

## Reuse a setup

Use the saved setup to recall your choices. Review the current inputs and recording folder before you start. A preset is not permission to use a newly connected device, to record a different display, or to start automatically.

## Single-window, app-window, and two-window recording

These modes are developer experiments and are off by default. They do not fall back to the desktop. In app mode, the recording follows an approved window from the selected app and shows black when an unrelated app takes focus. Adding windows opened mid-recording is optional and limited to already approved app processes. Don't use these modes for private material until real Windows visibility, window ownership and transitions have been tested.

To show two windows at once, choose **Experimental: Two windows side by side**. Tab to **Left window** and **Right window** and use the arrow keys to choose a different window in each. They can come from different apps. **Check** names both and makes sure each can provide a picture before you record. You choose audio separately.

Both windows stay in their own slot even when a different program has focus. When one window closes or is minimized, its slot goes black; the other does not move. **Hide screen** blacks out both slots, but not explicitly enabled camera or audio. Use a rehearsal and play back the file. This layout is still experimental and is not verified on Windows.

## Use the status bar and system tray

Press **F6** or **Shift+F6** to enter the status bar. Use Left and Right to move among **Recording**, **Sources**, **Privacy**, and **Saved**. Open a field's context menu with **Shift+F10** or the Menu key. The menu offers actions for that field, such as reviewing sources or finding the last recording. Press **Escape** to return to your previous control.

Use **View > Minimize to system tray** if you need Capture out of the way. In **System tray preferences**, you can also choose whether ordinary Minimize goes to the tray. Minimizing does not stop recording. The tray menu can bring Capture back, report status, or **Stop and save** an active recording. Never close Capture to discard a take by accident.

## Stop a recording without returning to Capture

### Record with another app in front

Open **Recording > Global Recording Shortcuts**. Arrow to a command, choose **Assign**, press the combination, then choose **Save**. Nothing is assigned by default. You can assign Start, Rehearsal, Pause or Resume, separate Hide and Show Picture commands, Microphone Mute or Unmute, Stop and Save, and Recording Status. Use **Clear** to give a shortcut back to Windows. If Windows cannot register a combination, Capture names the command and keeps your previous settings. Use the Recording menu or tray instead.

Before you use the Start or Rehearsal shortcut, choose sources and run **Check** in Capture. A successful check is good for that setup during this run of the app. Changing or refreshing the sources clears it. Start checks again without bringing Capture forward; it never switches to the active window or desktop as a fallback. Use **Recording Status** to find out what Capture is doing without moving focus. The Stop shortcut is reserved only once a take is starting or recording.

Use **Pause** to stop adding both picture and audio to the file, then **Resume** to continue the same recording. Your recording devices may stay reserved while paused. Wait for confirmation before showing private material. **Hide screen** is different: it covers the selected screen picture but leaves any selected camera and audio running. Press **Stop and Save** from either state. Wait for the final save result before assuming there is a playable file.

Use **Recording > Recording Sounds** to turn the cues on or off. Read **Recording details** for the actual result; hearing a cue is not a substitute for confirming that your file saved. If your microphone is on, headphones help keep alerts and other speaker sounds out of the recording.

## Keyboard and help

Press **F1** on a control for help. The command palette provides named actions you can find without hunting through menus. Read the keyboard reference for the available actions and access paths. Actual JAWS, NVDA and Narrator behavior still needs manual verification.

## When something goes wrong

- **The check cannot approve a source:** choose that source again. Capture never widens the recording by switching to the desktop or all system sound.
- **Your recording is quiet:** try rehearsal with headphones. Check hardware mute, the selected source, and whether the app is playing audio.
- **Switching the picture failed:** stop and save what you have. Do not assume your screen is hidden or that the microphone stopped.
- **Your save needs attention:** read the status and keep any recovery file named there. Select a folder you can write to before trying again.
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

The **Global shortcuts** and **Devices** categories open their own focused tools when available. The Open action saves any pending changes in Preferences before leaving this window. The new tool has its own Save or Cancel. If you are recording, Stop and Save before changing shortcuts or device visibility.

## Show only the devices you use

Newly discovered cameras and microphones with a verifiable Windows identity appear in Capture's source choices. Include Microphone now also needs a named microphone. A new or returning device does not automatically replace the one you chose. If a selected device is unavailable, choose another one and check the setup before starting.

From Preferences, choose Devices and then Manage device visibility. You can also open that command from the Camera or Microphone device context menu. In the list, arrow to a device. Press Space, use the visible Hide in Capture or Show in Capture button, or open its context menu with Shift+F10. Choose OK to keep your changes; Cancel leaves them untouched. You can show an ignored device even while it is disconnected.

These choices apply only to Capture. They do not disable anything in Windows or another QUILL app. A hidden device stays hidden when Windows presents it with the same identity. Capture refreshes its list while idle; changes do not switch sources in an active take. The list shows devices Capture can identify safely. A device missing from the list has not been disabled in Windows.
