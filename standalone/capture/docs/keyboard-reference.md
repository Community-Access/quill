# QUILL Capture keyboard reference

Everything in QUILL Capture works from the keyboard. Every command is in a menu, and **Ctrl+Shift+P** finds any of them by name.

## Moving around

- **Tab and Shift+Tab:** move between controls. Use the arrow keys to change a selected mode or source when its choice control has focus.
- **Enter or Space:** activate the focused button, or choose the focused item.
- **Alt:** enter the menu bar. Use arrows to move among visible menus.
- **F6 or Shift+F6:** enter the status bar. Left and Right move between Recording, Time (while recording), Sources, Privacy and Saved. **Enter** runs the field’s default action; **Shift+F10** or the **Menu** key opens its actions. **Escape** returns to the previous control. Each field's menu ends with **Copy** and **Help for This Cell**.
- **F1:** read contextual help for the focused control.
- **Ctrl+F1:** open the user guide.
- **Ctrl+Shift+F1:** What's New in this version.
- **Alt+Shift+F12:** Changelog, with every version's changes.
- **Ctrl+Alt+Page Down:** Family News.
- **Ctrl+Shift+P:** open the command palette.
- **F9:** repeat the last result.
- **Shift+F9:** Activity: recent results, with the files they made.

## The tabs

- **Ctrl+Tab** and **Ctrl+Shift+Tab**, or **Ctrl+Page Down** and **Ctrl+Page Up:** move between **What to Record**, **Mix and Rehearse**, **Recordings** and **Options**. Focus lands on the tab's first control.
- **Alt+O:** go to **Options** (View > Options).
- **Record** and **Stop and save** are also **Recording > Record** and **Recording > Stop and save**, so they work from every tab.

## The Sources list (What to Record)

- **Filter apps:** type to narrow the list; the number that match is spoken when you pause. Type **recorded** or **playing** for those views. **Down Arrow** goes to the list; **Escape** clears the filter.
- **Space:** record the selected app or screen reader, or leave it out. During a take, mute or unmute it in the recording.
- **Alt+Up, Alt+Down, Alt+Home, Alt+End:** move a recorded source up, down, to the top or to the bottom of the order; Capture says where it landed and its neighbours.
- **Ctrl+I:** say the whole recording order.
- **Applications key, Shift+F10:** the row's menu: Include (record), Exclude (do not record), the four moves, Say the recording order, Start this app muted, Level, Track and Stereo position.
- **Delete:** forget a saved app file that is left out.

## Buttons

Each button has its own Alt key, on its own tab. A button that does not apply right now is not shown.

- **What to Record:** Check (Alt+C), Record (Alt+D); while recording, Stop and save (Alt+T), Pause or Resume (Alt+U), Mute or Unmute microphone (Alt+M), Hide or Show screen (Alt+N).
- **Mix and Rehearse:** Five-second rehearsal has no Alt key on the tab (Alt+O is Options); use **Recording > Five-second rehearsal** (Alt+R, V). **Rehearse the mix:** Ctrl+F8. **Stop rehearsal:** Ctrl+Shift+F8 or Escape. **Hear my microphone:** Mix > Hear my microphone (Alt+X, E).
- **Recordings:** Play last file (Alt+P), Save recording as… (no Alt key; Ctrl+Shift+S or F12 anywhere), Edit in Studio (Alt+S), Record again (Alt+G), Check last recording (Alt+K; Ctrl+Shift+F5 anywhere), Ask about a moment (Ctrl+F5 anywhere), Discard last rehearsal (Alt+L), Open save folder.
- **Options:** Check Camera Framing (Alt+A), Choose windows (Alt+W), Change save folder and Save choices as preset (no Alt key: Alt+G and Alt+S are Record again and Edit in Studio; use the File menu), Refresh sources (Alt+E).
- **Effects… window** (Mix and Rehearse): two groups, **Heard while rehearsing and recording** and **Applied when the recording is saved, not heard while rehearsing**; the group's name is spoken as Tab moves into it.
- **Microphone sound...:** no Alt key, because Alt+I opens the AI menu; Tab to it after **Microphone channels**. In its window: Gain (Alt+A), Take out rumble below 80 hertz (Alt+T), Gate (Alt+G), Compressor (Alt+C), Limiter (Alt+L), Reset to the defaults (Alt+R). **Shift+Up** or **Shift+Down** moves a number in bigger steps. **Enter** keeps the changes; **Escape** puts back what you had.

## Saving a recording

- **Ctrl+S:** File > Save recording: save the take again where you last saved it; the first time, it is Save As.
- **Ctrl+Shift+S or F12:** File > Save recording as…: the standard Save As window. **Save as type** is the format and its quality (WAV 16 or 24-bit, FLAC, MP3 32 to 320 kbps, M4A, Opus, Ogg Vorbis, and MP4 as recorded for a take with a picture). A take with separate tracks then asks: one mixed file, one file per track, or both.
- **File > Save a copy…** (Alt+F, then C): another file, without changing where Save puts the take.
- **Escape while saving**, or **File > Cancel save** (Alt+F, then V): stop the save. Only the unfinished file is removed; "Save cancelled." While a rehearsal plays, Escape stops the rehearsal instead.
- **Closing while saving** asks: **Stop the save and close** (Alt+S) or **Keep saving** (Alt+K), the default for Enter and Escape.
- **Unsaved recording** question, when closing or pressing Record or Record again with a take you have not saved: **Save**, **Don't Save** and **Cancel**; Tab moves between them, and Enter and Escape are Cancel. Don't Save deletes nothing.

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
- **Mute every app (Alt+Shift+M):** while recording, mute every program in the recording and keep the microphone; again to bring them back. Space on a program in Sources mutes just that one. You can also give it a global shortcut.
- **What's Being Recorded? (Alt+Shift+A):** says the microphone and each included app: contributing (its sound is reaching the recording now), quiet, muted, disconnected or not running. Before a take, it says what would be recorded and which apps are playing now. The same key as Where Is the Sound? in the other media apps.
- **Check last recording (Ctrl+Shift+F5):** read the saved file's check, see a few moments of the picture, and look for words you expect on screen. Nothing is sent.
- **Ask About a Moment (Ctrl+F5):** ask an AI one question about one chosen moment, after you approve exactly what is sent.
- **AI menu (Alt+I):** Ask (Ctrl+6) about the last check, Which AI Am I Using (Ctrl+8) and Choose Your AI (Ctrl+4). Its Accounts and Usage submenu holds Use My ChatGPT Subscription (Alt+F5), Use My Own AI Key (Alt+F2; Ask About a Moment needs this or a signed-in ChatGPT plan with a model that accepts pictures), AI Usage (Ctrl+Alt+Shift+F2) and Privacy Agreement (Ctrl+Alt+Shift+K).
- **In the Check Last Recording window:** Result (Alt+R), Words to look for (Alt+F; Enter looks), Look (Alt+L), Moments (Alt+M), Question about the selected moment (Alt+Q), Ask About This Moment (Alt+A), Answer (Alt+N), Copy Report (Alt+C), and Escape to close.
- **Help > Guided Setup:** four short steps to a first recording; offered once on first run.
- **File > Back Up Family Settings (Ctrl+Shift+F10):** save the settings of every QUILL app in one zip file.
- **File > Restore Family Settings (Ctrl+Shift+F11):** read such a file back, after asking.
- **Help > What's New (Ctrl+Shift+F1):** the notes for the version you have. If your copy has no page for it, Capture asks whether to open the full changelog instead.
- **Help > Changelog (Alt+Shift+F12):** every version's changes, from your copy or from quillforall.org.
- **Check for updates:** check the Capture channel without silently installing anything.
- **Menu commands without a key:** File has **Save a copy**, **Cancel save** (Escape while saving), **Open save folder** and **Exit**. View has **Recording details**, **Options** (Alt+O), **Minimize to system tray** and **System tray preferences**. Recording has **Focus capture sources**, **Announce recording status**, and separate **Hide screen picture** and **Show screen picture**. Help has **Repeat last announcement**. All of them are also in the command palette.
- **In Global Recording Shortcuts:** **Assign** (Alt+A), **Clear** (Alt+L), **OK**.
- **In Check Camera Framing:** **The camera gives a mirror image** (Alt+M), and Escape to close.
- **In Capture Device Visibility** (Preferences > Devices > **Manage hidden devices**): arrow to a device, then **Space**, **Shift+F10** or the **Menu** key hides or shows it in Capture.

The **Recording details** area keeps important messages available for review.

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
