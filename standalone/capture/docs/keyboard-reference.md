# QUILL Capture keyboard reference

This is a development preview. Use the menu or command palette to discover any advertised shortcut; these also work when access keys or assigned shortcuts differ. A mouse, a tray icon and a global shortcut must not be required to read the setup or save a recording.

## Moving around

- **Tab and Shift+Tab:** move between controls. Use the arrow keys to change a selected mode or source when its choice control has focus.
- **Enter or Space:** activate the focused button, as appropriate for the control.
- **Alt:** enter the menu bar. Use arrows to move among visible menus.
- **F6 or Shift+F6:** enter the status bar. Left and Right move between Recording, Time (while recording), Sources, Privacy and Saved. **Enter** runs the field’s default action; **Shift+F10** or the **Menu** key opens its actions. **Escape** returns to the previous control. Each field's menu ends with **Copy** and **Help for This Cell**.
- **F1:** read contextual help for the focused control.
- **Ctrl+F1:** open the user guide.
- **Ctrl+Shift+P:** open the command palette.

## Main window buttons

Each button has its own Alt key. A button that does not apply right now is unavailable.

- **Refresh sources:** Alt+E.
- **Change save folder:** Alt+G.
- **Save choices as preset:** Alt+S.
- **Check Camera Framing:** Alt+A.
- **Check:** Alt+C.
- **Five-second rehearsal:** Alt+O.
- **Record:** Alt+D.
- **Mute microphone / Unmute microphone:** Alt+M.
- **Pause / Resume:** Alt+U.
- **Hide screen / Show screen:** Alt+N.
- **Stop and save:** Alt+T.
- **Discard last rehearsal:** Alt+L.
- **Play last file:** Alt+P.
- **Microphone sound...:** no Alt key, because Alt+I opens the AI menu; Tab to it after **Microphone channels**. In its window: Gain (Alt+A), Take out rumble below 80 hertz (Alt+T), Gate (Alt+G), Compressor (Alt+C), Limiter (Alt+L), Reset to the defaults (Alt+R). **Shift+Up** or **Shift+Down** moves a number in bigger steps. **Enter** keeps the changes; **Escape** puts back what you had.

## Actions to look for

- **Check:** verify the current recording setup before starting.
- **Left window** and **Right window:** for the optional two-window experiment, Tab to each list and select a different named window using the arrow keys.
- **Check Camera Framing:** check whether the selected camera has your face in view.
- **Five-second rehearsal**, **Play last file**, **Discard last rehearsal:** test, review and remove just the test recording.
- **Record**, **Stop and save:** start and finalize the take.
- **Hide screen / Show screen**, **Mute microphone / Unmute microphone:** picture and mic controls are separate. Wait for confirmation before treating contents as private.
- **Global Recording Shortcuts:** assign optional Windows-wide keys for Start, Rehearsal, Pause or Resume, Hide Picture, Show Picture, microphone mute or unmute, Mark this moment, Stop and Save, and Recording Status. Nothing is assigned by default.
- **Start or Rehearse checked setup:** first run Check in Capture. Changed or disconnected sources are never replaced with different sources to make a shortcut work.
- **Pause or Resume:** pause both picture and sound, then resume the same take. Hide Picture only hides the screen. Use Recording Status to get spoken confirmation without moving focus.
- **Recording Sounds:** turn start and end-of-recording cues on or off.
- **Mark this moment (Ctrl+Alt+Shift+B):** while recording, mark a point to find again. The marks are saved in a CUE sheet beside the recording. Also in the tray menu, and you can give it a global shortcut.
- **Mute every app (Alt+Shift+M):** while recording, mute every program in the recording and keep the microphone; again to bring them back. Space on a program in Application audio mutes just that one. You can also give it a global shortcut.
- **What's Being Recorded? (Alt+Shift+A):** says the microphone and each included app: contributing (its sound is reaching the recording now), quiet, muted, disconnected or not running. Before a take, it says what would be recorded and which apps are playing now. The same key as Where Is the Sound? in the other media apps.
- **Check last recording (Ctrl+Shift+F5):** read the saved file's check, see a few moments of the picture, and look for words you expect on screen. Nothing is sent.
- **Ask About a Moment (Ctrl+F5):** ask an AI one question about one chosen moment, after you approve exactly what is sent.
- **AI menu (Alt+I):** Ask (Ctrl+6) about the last check, Which AI Am I Using (Ctrl+8) and Choose Your AI (Ctrl+4). Its Accounts and Usage submenu holds Use My ChatGPT Subscription (Alt+F5), Use My Own AI Key (Alt+F2; Ask About a Moment needs this or a signed-in ChatGPT plan with a model that accepts pictures), AI Usage (Ctrl+Alt+Shift+F2) and Privacy Agreement (Ctrl+Alt+Shift+K).
- **In the Check Last Recording window:** Result (Alt+R), Words to look for (Alt+F; Enter looks), Look (Alt+L), Moments (Alt+M), Question about the selected moment (Alt+Q), Ask About This Moment (Alt+A), Answer (Alt+N), Copy Report (Alt+C), and Escape to close.
- **Change save folder** is Alt+G and **Five-second rehearsal** is Alt+O, so that Alt+I opens the AI menu as in the other QuillVille apps.
- **Check for updates:** check the Capture channel without silently installing anything.
- **Menu commands without a key:** File has **Open save folder** and **Exit**. View has **Recording details**, **Minimize to system tray** and **System tray preferences**. Recording has **Focus capture sources**, **Announce recording status**, and separate **Hide screen picture** and **Show screen picture**. Help has **Repeat last announcement**. All of them are also in the command palette.
- **In Global Recording Shortcuts:** **Assign** (Alt+A), **Clear** (Alt+L), **Save** (Alt+S).
- **In Check Camera Framing:** **The camera gives a mirror image** (Alt+M), and Escape to close.
- **In Capture Device Visibility** (Preferences > Devices > **Manage hidden devices**): arrow to a device, then **Space**, **Shift+F10** or the **Menu** key hides or shows it in Capture.

The **Recording details** area keeps important messages available for review. Global shortcut registration and practical operation with JAWS, NVDA and Narrator are not signed off for this preview.

## Broadcast live

- **Ctrl+Alt+Shift+G:** Go live: open the Broadcast live window. While live, it brings back the live window.
- **Ctrl+Alt+Shift+Z:** Mute everything public. Listeners hear silence; press again for sound.
- **Ctrl+Alt+Shift+E:** Stop the live broadcast.
- **Ctrl+Alt+Shift+A:** Who is listening: the number of listeners, in total and on each server.
- **Alt+Shift+H:** Hear the broadcast: start or stop hearing what listeners hear, on the headphones chosen in the Broadcast live window.
- **Alt+B:** the Broadcast menu, which also holds **Show the live window**.
- These are QUILL Studio's keys for the same commands. They work while Capture has focus.

In the **Broadcast live** window:

- **Tab** moves from the main server to the show, the sound quality, Other servers, what goes into the stream, the saved copy, the now-playing file, then **Check** (Alt+K), **Test the connection** (Alt+O) and **Check result**. **Enter** goes live once a check finds no Stop; **Escape** closes without going live.
- In **Other servers, sent the same show at the same time:** **Insert** adds a server, **Enter** edits the selected one, **Delete** removes it, **Space** turns it on or off. The Add, Edit and Remove buttons do the same and have no Alt keys.
- In **What goes into the stream:** **Space** puts the selected sound in or leaves it out. **Microphone for the stream** and **Hear the broadcast on** follow it, with no Alt keys because the window has used them all.
- In **Add a server** or **Edit a server:** Name said aloud (Alt+N), Server type (Alt+Y), Server address (Alt+A), Port (Alt+P), Mount (Alt+M), Stream number (Alt+T), User name (Alt+U), Password (Alt+W), Use a secure connection (Alt+S), Sound quality (Alt+Q), Format (Alt+F), Bit rate (Alt+B), Channels (Alt+C), Sample rate (Alt+R), Send the show to this server (Alt+O). **Enter** keeps the server; **Escape** cancels.

In the **Live broadcast** window: **Now playing** (Alt+N; Enter sends the title), **Update the title** (Alt+U), **Mute everything public** (Alt+M), **Hear the broadcast** (Alt+H), **Who is listening** (Alt+W), **Stop broadcasting** (Alt+S), **Close** or Escape hides the window and the broadcast continues.

## Preferences

- **Ctrl+,**: Open Capture Preferences, with focus in **Find a setting**.
- **Ctrl+F** in Preferences: Return to Find a setting. **Down** moves into results; **Enter** focuses a match without changing it.
- **Tab** to **Preferences categories**, then **Up or Down** to choose a page. Tab goes into the selected page. **Space** toggles the focused checkbox.
- **Escape** in a nonempty search clears it. **Cancel** closes Preferences without applying unsaved changes. **F1** explains the focused control.
