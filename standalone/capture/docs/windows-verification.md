# Verify QUILL Capture on Windows

This is a test checklist, not a record of completed testing. Use a spare or disposable Windows x64 profile and synthetic material. For each run record the app commit/build, Windows build, active screen reader and version, selected sources, output file and pass/fail. Capture has no Studio handoff: it saves a file, and Studio, if installed, opens it like any other file.

## Make the test sources easy to identify

Open two VS Code windows named “Capture Alpha” and “Capture Beta”, each holding a different synthetic text file. Open Notepad with a large, distinct redacted-test phrase that must never appear in a VS Code recording. Move Notepad partly on top of Alpha. Say “microphone one” into the mic. Play a short clip saying “app two” in the selected application and a clip saying “unrelated three” in a different app. Have the active screen reader speak “reader four.” To test digital routing, use headphones so the microphone does not pick up speaker output.

## Run with JAWS, NVDA and Narrator separately

1. Launch Capture from Start and use only the keyboard. Verify initial focus, source control names, Help > Keyboard Reference, contextual F1 where provided, and a status you can reread. Check braille as well as speech if available.
2. Choose Audio only and select only the microphone. Run the five-second rehearsal (Alt+O); confirm that its Play and Discard actions have clear focus. Confirm Pause is unavailable during the rehearsal, and that a second rehearsal is refused until the first is discarded. Start, say the mic phrase, stop, and open the saved file. Confirm it contains no video track and no other enabled audio.
3. Choose Video only and one display. Confirm the monitor name, expected privacy warning, recorded video without an audio track, and a reliable Stop action even if focus has moved elsewhere.
4. Choose Both, a supported target, microphone and selected app audio. Check the recording and the spoken inclusion/exclusion summary against all four marker phrases. Repeat with intentional screen-reader speech. If separation is unavailable, verify a clear refusal or narrower option, not an inaccurate privacy claim.
5. Choose a single window when available. Put the unrelated Notepad window on top, minimize the target, and close it. Verify no frame shows Notepad or the rest of the desktop. Confirm the app announces loss and preserves existing content.
6. Choose an app group when available. Move between Alpha, Beta, Notepad, and a newly opened VS Code window. With new windows off only Alpha/Beta are eligible. With it on, verify the new verified VS Code window can join, while Notepad never appears on playback. Test a VS Code modal dialog and a second VS Code process. Confirm the app clearly states exclusions or restrictions.
7. Exercise Hide Picture when available. While hidden, change the selected window to a synthetic private phrase. Validate recorded playback frame by frame around the transition; no private pixels may appear while hidden, and audio should match the announced microphone state. Restore and confirm the next approved picture is present.
8. Choose Save choices as preset (Alt+S), close Capture and open it again. Verify only the mode, the include-microphone choice and the save folder come back, that no display, window, camera or microphone device is pre-selected, and that Record still needs a fresh Check.
9. Cancel at each prompt; focus returns to its origin. Record two takes in a row; the first file must remain untouched and the second must get its own name. Try an unwritable folder and an unavailable microphone; verify focused errors and recovery. Stop twice; confirm there is one finalized file. Confirm `<file name>.verification.json` and `.md` are saved beside each recording. If you simulate a crash, use only synthetic recordings and verify recovery is offered without overwriting.
10. Turn sounds off and repeat the Start, Stop, and privacy-state checks. All information needed to proceed must still be readable. Compare keyboard and pointer paths. Use the main-window Pause button (Alt+U) as well as the menu: confirm the take resumes as one file and that nothing said or shown while paused is in it.
11. Choose Help > Check for Updates. In a test build, Capture must say no signed release has been published and download nothing.

## Two windows side by side

1. In the Windows developer preview, open two synthetic windows from different apps and an unrelated third window with obvious marker text or color. Pick **Two windows side by side** in **Screen source** using the keyboard. Verify the left and right selectors are named, focused in order, provide F1 help, and refuse two copies of the same window. Check reads the exact window in each slot before Record is allowed to start.
2. Start and move focus over all three windows. Move the unrelated window on top and resize one selected window. In the saved recording, left and right stay in fixed slots with legible, letterboxed approved pictures and never show the unrelated window.
3. Minimize one selected window. Listen for which slot went black. Restore it and verify that fresh frames return. Close one window, open a different window, and verify the closed slot stays black. The other window must not shift or stop because the first closed.
4. Use **Hide screen** on the pair and verify both slots are black while hidden. With camera off, no video other than the slate remains. With the opt-in presenter inset, the inset stays visible and the private state must say so. Close one selected window during Hide and verify **Show screen** keeps its slot black and resumes only the surviving approved source. Pause and resume after losing a slot and confirm it is not re-admitted. Check the transitions frame by frame around saved boundaries.
5. Before starting a new take, make one selected window unavailable. Verify Check or Record refuses the take and does not fall back to either desktop or one-window mode. Test a blank/no-frame provider and the feature disabled in a standard preview. Record operating system, two app names, and which screen reader was used.

## Camera and presenter inset

1. Open Capture with a webcam connected. Confirm it stays off until a named device is chosen. Choose camera only, test rehearsal, then record with microphone off and on separately. Verify the saved file contains video from only the named camera.
2. Choose a synthetic screen demo and opt in to the presenter inset. The full demo should remain readable, and the inset should stay in its stated corner. No inset should appear without the explicit choice.
3. While the inset is on, activate Hide screen and listen for the exact screen, camera and microphone state. In the saved file, confirm the screen goes black and only the streams announced as active remain visible or audible. If the app provides a camera-specific pause, check that separately; otherwise document that Stop is how to end camera capture.
4. Choose a camera and run Check Camera Framing (Alt+A) by keyboard. Confirm the guidance is spoken, nothing is recorded, and Escape closes the window with focus back on the button. Check **The camera gives a mirror image** (Alt+M), close, and confirm Start recording a checked setup is refused until you Check again.
5. Test Windows camera permission off, a camera held by another app and unplugging the camera mid-take. Verify no silent device substitution. The result must clearly say whether the camera was lost and preserve authorized recorded material. Repeat essential controls with JAWS, NVDA and Narrator.

## System tray

1. Leave minimize to tray off. Minimize Capture and confirm the regular taskbar behavior. Then enable it and repeat. Always be able to restore Capture without a mouse.
2. With a synthetic recording running, minimize to the tray, open the menu, and confirm that Recording status, Pause/Resume, Hide/Show, Mute/Unmute and Stop and Save reflect the current state, and that Check sources, Record checked setup, Play last file and Exit are unavailable while recording. Confirm opening Capture or inspecting status does not alter the recording.
3. Use Stop and Save from the tray and wait for the saved-file message. Try Exit while busy and confirm the take is retained and finalization is not cut off. Check that loss of the tray icon leaves an accessible window or taskbar path.
4. Test keyboard context-menu navigation and focus after restore with JAWS, NVDA and Narrator. Check both single and double activation where Windows exposes those gestures.

## Menus, command palette and rich status

1. Without a pointer, open File, View, Recording, AI and Help. Enumerate the available commands and compare with the command palette. For any action on the main screen, document the native keyboard route and the disabled/unavailable state when appropriate. Confirm no action silently changes its recording scope.
2. Press F6 and Shift+F6 from a main-window control. Arrow across each status field; read the same field with a screen reader and braille display where available. Press Enter on each field and confirm its default action. Press the Menu key or Shift+F10 on each field and use an appropriate action by keyboard, including Copy and Help for This Cell. Escape must restore focus without starting or stopping a take.
3. Use Recording > Focus capture sources, Recording > Announce recording status, Recording > Refresh capture sources, File > Open save folder and Help > Repeat last announcement by keyboard. Each must speak or move focus as named. Refresh resets the source choices, so the next Start of a checked setup must be refused until you Check again; no other command may change the setup. While recording, press Alt+F4: Capture must refuse to close and say why.
4. While recording, change picture privacy and mute the mic. Verify the status contents and context-menu labels follow actual state, with no automatic elapsed-time chatter. Recheck focus after a save error and after opening or canceling a document or update dialog.
5. Check that Ctrl+F1 opens the user guide, the palette shortcut still works, and F1 describes the focused control rather than unexpectedly opening a browser or starting capture. Repeat under JAWS, NVDA and Narrator.

## Global recording shortcuts and sounds

1. Start from a clean profile: there are no global shortcuts by default. In Recording > Global Recording Shortcuts, assign unused combinations. Try another app’s active shortcut, a QUILL family collision, and cancelling changes. Verify prior working assignments and other apps’ shortcuts are preserved.
2. From VS Code, press Start before confirming the setup. Confirm Capture refuses without moving focus. Run Check, then start again from VS Code. Repeat after changing a source or connecting another display. No changed or unrelated source may appear. Repeat with Capture minimized to tray.
3. While recording, hold Hide Picture and verify it cannot reveal the image; use the separate Show Picture command to restore it. Ask for status without giving Capture focus. Pause; say a test phrase and show a unique image while paused. Resume and save. Confirm that neither the phrase nor the paused picture is in the result and that privacy remains in the prior state. Repeat Stop and Save from paused.
4. Rehearse from another app and stop that rehearsal early; immediately start another take. The rehearsal’s five-second timer must not stop the new take.
5. Record a synthetic demo, move focus to VS Code, and stop from there without using the mouse. Press Stop twice and verify there is one file. Test from the tray and confirm the shortcut never starts a recording.
6. Listen for distinct start and end cues, then repeat with each muted. A rejected start must not sound like a successful one. Simulate a save problem and verify spoken and persistent status never say it saved. Check recorded audio with headphones; document what the selected audio route actually includes.

## Check last recording and AI

Use synthetic material only. Before starting, open a window with three distinct words in large type, such as "Alpha Lantern Seven".

1. On a fresh start, press Ctrl+Shift+F5 before recording anything: Capture says there is nothing to check yet. Start a take and press it again: Capture says to finish and save first. Neither opens a window.
2. Rehearse (Alt+O) with the word window on screen, then press Ctrl+Shift+F5. Focus starts in Result; "Reading moments of the picture" is spoken, then how many were read, without moving focus. Read Result with the arrow keys while it updates: the reading position must not jump back to the start.
3. In Words to look for, type `Lantern, Nowhere` and press Enter. Capture says "Not found: Nowhere". Result gives a time for Lantern. Tab through the window and confirm the order and access keys: Result, Words to look for, Look, Moments, Question, Ask About This Moment, Answer, Copy Report, Close.
4. Record a take that uses Hide screen for part of it. The moments while hidden read "blank picture", and Result's check lines match the recording.
5. Record Audio only and check it: Result reports the sound, Moments is empty, and Ask About This Moment says there is no picture to ask about.
6. On a computer without Windows text recognition for the display language, or with it removed, check a take: Result says text recognition is not available and each word reads "Not checked", never "Not found".
7. Choose Copy Report (Alt+C) and paste into Notepad: the whole Result is there. Note the folder named in the log or under Capture's data folder `capture-review`; close the window and confirm that folder is gone.
8. With no AI chosen, press Ctrl+F5: the window opens with focus in Question. Choose Ask About This Moment: Capture explains what is needed and sends nothing. Repeat in Safe Mode (`--safe-mode`): it refuses.
9. With your own key and a model that accepts pictures, select a moment, ask "What words are on screen?", and read the approval: company, model, picture fingerprint and question. Choose No: nothing is sent, and the AI Usage count does not change. Ask again and choose Yes: focus moves to Answer when it arrives.
9a. Sign in with AI > Use My ChatGPT Subscription (Alt+F5), choose the ChatGPT plan and a model that accepts pictures in Choose Your AI, and ask about a moment again. The approval names OpenAI on your ChatGPT plan, your account, the model, the endpoint and the picture fingerprint, and says no API key is used. Choose No: nothing is sent. Choose Yes: the answer arrives in Answer.
10. Ask again and close the window before the answer arrives: Capture says the answer is discarded, and nothing appears later.
11. With the network turned off, ask about a moment: a clear failure is spoken and focus returns to Question.
12. Close the window and press Ctrl+6. Ask "Did the check pass?": the answer reflects that check. If you can inspect the request (for example with a local proxy on a test machine), confirm it holds the results and your words, never a picture, a folder path, a window title or the text read from the screen.
13. Repeat steps 2, 3 and 9 with JAWS, NVDA and Narrator, and with a braille display where available.

## Result labels

Use “Passed”, “Failed”, “Unavailable” or “Not tested”. An unavailable feature is not a pass. An isolated backend validated with mocks is not evidence of actual window isolation. A successful app/audio capture run with one screen reader does not establish the other two. Use automation for file format/output rules; reserve the human checks for behavior, intelligible feedback, focus, and real capture privacy.

## Installed and portable package verification

1. Build the two packages according to the source README. Save SHA-256 hashes
   of the exact files under test. Confirm the package is Windows x64 and test
   unsigned development artifacts only on a disposable test system.
2. Extract the ZIP to a writable location. Launch twice and save a preset.
   Confirm the preset, temporary files and default recording stay in the
   adjacent `data` folder. Confirm the installed profile and registry are
   not changed by Capture. Repeat from a writable USB drive.
3. Without any valued recordings, close the app, remove the adjacent `data`
   folder, and relaunch; the portable marker keeps the run portable. Try a
   read-only portable folder. The app should explain why it cannot start and
   must not fall back to AppData.
4. Run Setup, launch from Start, and confirm the installed profile lives in
   `%APPDATA%\QUILL Capture` and is separate from portable settings. Uninstall
   and verify the executable and Start entry are gone without removing your
   manually saved media. Test Authenticode and signed in-app updates separately
   when signed artifacts and a Capture feed exist.

## Searchable Preferences

1. Open File > Preferences with the keyboard. Confirm the first focus is Find a setting. Type “stop tone,” press Down and Enter, and verify focus reaches the stop cue checkbox without toggling it. Search for a nonsense word and confirm there is a zero-match status.
2. Press Ctrl+F and Escape from the query. Tab to Preferences categories, arrow to System tray and Tab into its checkbox. F1 should describe tray behavior. Change one setting in each of two categories and Cancel; reopen and check both original values. Repeat with Save and verify both settings after reopening and restarting.
3. Open Global shortcuts or Devices from its category. Confirm Preferences closes before the secondary dialog opens, focus is appropriate and externally initiated recording does not begin while a settings dialog is open. While actively recording, confirm sensitive controls are disabled or clearly refused.
4. Run with JAWS, NVDA and Narrator separately, and record what the category list, result and focused setting actually announce. Include Windows text scaling and a keyboard-only pass.

## App-only device visibility

1. With two microphones and two cameras where possible, open Preferences, Devices, Manage hidden devices. Repeat once from the Camera context menu's Manage device visibility. Read each row by keyboard and use Space or Shift+F10 to hide one. Cancel and verify that nothing changed. Repeat with OK and verify only that device disappears from Capture.
2. Unplug and reconnect the hidden device. It should stay hidden when Windows reports the same endpoint identity. A different newly attached device should appear without taking focus or automatically becoming a source. Show the old device again in Preferences, including while it is disconnected.
3. Select a visible mic and pull its cable before starting. Check and Record must refuse to use the Windows default or another device with the same label. Then choose **Windows default microphone**: the row and the selection summary name the current default; change the default in Windows settings and press Check again: the new one is named. Start recording, change the default again: the take keeps the device it started with. Test two identical camera labels similarly; each must read with its own "(device N)" suffix. While recording, verify attaching/removing unrelated devices does not interrupt the take or broaden the sources. Review device loss with JAWS, NVDA and Narrator.

## Broadcast live

Use a test server you control (an Icecast server with two mounts, and a SHOUTcast v1 server if you can) and synthetic sound.

1. With only the keyboard, open **Broadcast > Go live** (Ctrl+Alt+Shift+G). Tab through the window top to bottom; every control has a name, F1 help, and no access key is used twice. Escape closes without going live.
2. In **Other servers**, press Insert, fill in a second mount with a name said aloud, and choose Add. The row reads its name, where, state and quality. Space turns it off and on; Enter edits; Delete removes. Give it Speech quality.
3. Press **Check** with no microphone in the stream: a Stop is said and focus moves to Check result. Put the microphone in, check again; make two rows the same mount and confirm the Stop names both.
4. **Test the connection**: each server is named with its own result, and a wrong password names the server it belongs to.
5. Turn on the saved copy as FLAC, a new file every 15 minutes, the title list, and a now-playing file. Go live. Confirm "On air" is said per server only once sound arrives, and the live window opens without taking focus.
6. Change the now-playing file; listeners' players show the new title, the status bar updates, and nothing is spoken. Type a title in the live window and press Enter.
7. Stop one server at the server end. Only that server is said to drop, with "The other servers continue", and it reconnects by itself when the server returns.
8. Mute everything public (Ctrl+Alt+Shift+Z) and check that listeners hear silence and the connection stays. Try **Record** while live: it is unavailable. Try to close Capture: it asks first, and No keeps the show going.
9. Stop (Ctrl+Alt+Shift+E). Hear "Broadcast ended" and how many parts were saved; Activity (Shift+F9) holds the copy with Open Folder; the title list sits beside it with show times.
10. Repeat steps 1 to 5 with JAWS, NVDA and Narrator, and with braille, and with sounds off.
11. Mute everything public, speak, unmute, stop. The saved copy has your speech from the muted stretch; listeners heard silence.
12. Choose a **Microphone for the stream**, then unplug it and press Check: the check stops and names it. Plug it back, check again, and go live.
13. With NVDA running, go live with system sound in. Start Narrator: you hear that system sound is silent for listeners, and a listener hears no Narrator speech and no system sound. Close Narrator: system sound comes back. Repeat starting from no reader at Go Live, then starting NVDA.
14. Choose headphones under **Hear the broadcast on** and go live: you hear the stream a moment behind. Alt+Shift+H stops and starts it. Mute everything public silences it too.
15. With two listeners connected, press **Who is listening** (Ctrl+Alt+Shift+A): the total and each server are said. Confirm on the server's log that no source password was sent.

## Microphone, marks and warnings

1. With a two-input interface and the microphone on input 1, choose **Microphone channels**, Input 1 only. Record ten seconds: the voice is in both ears at full level. Check says which input to choose when it is set wrong.
2. Open **Microphone sound...** while recording. Turn the gain up and down and hear it change at once; turn on the gate and hear the room drop between phrases but not go silent; shout near the microphone with the limiter on and confirm the file does not clip. Cancel puts back the old settings, OK keeps them, Reset restores the defaults. Repeat while live.
3. Switch the microphone's hardware mute on while recording: about 3 seconds later you hear that it is silent, once; switch it off: you hear that sound is back, once.
4. Record a screen demo and press **Mark this moment** (Ctrl+Alt+Shift+B) three times, once while paused. Each is said with its number and time, such as "Marker 2 at 1 minute 3 seconds". The saved `.cue` has four tracks; open the recording in QUILL Studio's Chapter Workbench and it offers the marks as chapters.
5. Cover the camera, or play a black video full screen, for 5 seconds: you hear that the picture is black, once, then that it is back. Leave the desktop still for a minute: nothing is said.
6. Record a program that plays in one ear only. The verification says it is only in that ear and the result is Needs review.
7. In Preferences > File format, choose each sound-only format in turn and record audio only: the file has the right extension and plays.
8. Do steps 2 to 4 with JAWS, NVDA and Narrator: a sentence raised from a menu is heard whole after the menu closes.