# Verify QUILL Capture on Windows

This is a test checklist, not a record of completed testing. Use a spare or disposable Windows x64 profile and synthetic material. For each run record the app commit/build, Windows build, active screen reader and version, selected sources, output file and pass/fail. Run once without Studio installed, then repeat the optional handoff with Studio installed.

## Make the test sources easy to identify

Open two VS Code windows named “Capture Alpha” and “Capture Beta”, each holding a different synthetic text file. Open Notepad with a large, distinct redacted-test phrase that must never appear in a VS Code recording. Move Notepad partly on top of Alpha. Say “microphone one” into the mic. Play a short clip saying “app two” in the selected application and a clip saying “unrelated three” in a different app. Have the active screen reader speak “reader four.” To test digital routing, use headphones so the microphone does not pick up speaker output.

## Run with JAWS, NVDA and Narrator separately

1. Launch Capture from Start and use only the keyboard. Verify initial focus, source control names, Help > Keyboard Reference, contextual F1 where provided, and a status you can reread. Check braille as well as speech if available.
2. Choose Audio only and select only the microphone. Run rehearsal if available; confirm that its Play and Discard actions have clear focus. Start, say the mic phrase, stop, and open the saved file. Confirm it contains no video track and no other enabled audio.
3. Choose Video only and one display. Confirm the monitor name, expected privacy warning, recorded video without an audio track, and a reliable Stop action even if focus has moved elsewhere.
4. Choose Both, a supported target, microphone and selected app audio. Check the recording and the spoken inclusion/exclusion summary against all four marker phrases. Repeat with intentional screen-reader speech. If separation is unavailable, verify a clear refusal or narrower option, not an inaccurate privacy claim.
5. Choose a single window when available. Put the unrelated Notepad window on top, minimize the target, and close it. Verify no frame shows Notepad or the rest of the desktop. Confirm the app announces loss and preserves existing content.
6. Choose an app group when available. Move between Alpha, Beta, Notepad, and a newly opened VS Code window. With new windows off only Alpha/Beta are eligible. With it on, verify the new verified VS Code window can join, while Notepad never appears on playback. Test a VS Code modal dialog and a second VS Code process. Confirm the app clearly states exclusions or restrictions.
7. Exercise Hide Picture when available. While hidden, change the selected window to a synthetic private phrase. Validate recorded playback frame by frame around the transition; no private pixels may appear while hidden, and audio should match the announced microphone state. Restore and confirm the next approved picture is present.
8. Load a saved preset when available. Close or change one target before starting. Verify the old handle is not reused, consent is not cached, and Start is blocked or fresh selection is requested.
9. Cancel at each prompt; focus returns to its origin. Create a second take with the same title; the first output must remain untouched. Try an unwritable folder and an unavailable microphone; verify focused errors and recovery. Stop twice; confirm there is one finalized file. If you simulate a crash, use only synthetic recordings and verify recovery is offered without overwriting.
10. Turn sounds off and repeat the Start, Stop, and privacy-state checks. All information needed to proceed must still be readable. Compare keyboard and pointer paths. If Studio is absent, Capture still saves and locates its media; if present, the handoff opens only the selected completed recording.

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
4. Test Windows camera permission off, a camera held by another app and unplugging the camera mid-take. Verify no silent device substitution. The result must clearly say whether the camera was lost and preserve authorized recorded material. Repeat essential controls with JAWS, NVDA and Narrator.

## System tray

1. Leave minimize to tray off. Minimize Capture and confirm the regular taskbar behavior. Then enable it and repeat. Always be able to restore Capture without a mouse.
2. With a synthetic recording running, minimize to the tray, open the menu, and confirm that status, Hide/Show and Stop and Save reflect the current state. Confirm opening Capture or inspecting status does not alter the recording.
3. Use Stop and Save from the tray and wait for the saved-file message. Try Exit while busy and confirm the take is retained and finalization is not cut off. Check that loss of the tray icon leaves an accessible window or taskbar path.
4. Test keyboard context-menu navigation and focus after restore with JAWS, NVDA and Narrator. Check both single and double activation where Windows exposes those gestures.

## Menus, command palette and rich status

1. Without a pointer, open File, Recording, View and Help. Enumerate the available commands and compare with the command palette. For any action on the main screen, document the native keyboard route and the disabled/unavailable state when appropriate. Confirm no action silently changes its recording scope.
2. Press F6 and Shift+F6 from a main-window control. Arrow across each status field; read the same field with a screen reader and braille display where available. Press the Menu key or Shift+F10 on each field and use an appropriate action by keyboard. Escape must restore focus without starting or stopping a take.
3. While recording, change picture privacy and mute the mic. Verify the status contents and context-menu labels follow actual state, with no automatic elapsed-time chatter. Recheck focus after a save error and after opening or canceling a document or update dialog.
4. Check that Ctrl+F1 opens the user guide, the palette shortcut still works, and F1 describes the focused control rather than unexpectedly opening a browser or starting capture. Repeat under JAWS, NVDA and Narrator.

## Global recording shortcuts and sounds

1. Start from a clean profile: there are no global shortcuts by default. In Recording > Global Recording Shortcuts, assign unused combinations. Try another app’s active shortcut, a QUILL family collision, and cancelling changes. Verify prior working assignments and other apps’ shortcuts are preserved.
2. From VS Code, press Start before confirming the setup. Confirm Capture refuses without moving focus. Run Check, then start again from VS Code. Repeat after changing a source or connecting another display. No changed or unrelated source may appear. Repeat with Capture minimized to tray.
3. While recording, hold Hide Picture and verify it cannot reveal the image; use the separate Show Picture command to restore it. Ask for status without giving Capture focus. Pause; say a test phrase and show a unique image while paused. Resume and save. Confirm that neither the phrase nor the paused picture is in the result and that privacy remains in the prior state. Repeat Stop and Save from paused.
4. Rehearse from another app and stop that rehearsal early; immediately start another take. The rehearsal’s five-second timer must not stop the new take.
5. Record a synthetic demo, move focus to VS Code, and stop from there without using the mouse. Press Stop twice and verify there is one file. Test from the tray and confirm the shortcut never starts a recording.
6. Listen for distinct start and end cues, then repeat with each muted. A rejected start must not sound like a successful one. Simulate a save problem and verify spoken and persistent status never say it saved. Check recorded audio with headphones; document what the selected audio route actually includes.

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

1. With two microphones and two cameras where possible, open Preferences, Devices, Manage device visibility. Read each row by keyboard and use Space or Shift+F10 to hide one. Cancel and verify that nothing changed. Repeat with OK and verify only that device disappears from Capture.
2. Unplug and reconnect the hidden device. It should stay hidden when Windows reports the same endpoint identity. A different newly attached device should appear without taking focus or automatically becoming a source. Show the old device again in Preferences, including while it is disconnected.
3. Select a visible mic and pull its cable before starting. Check and Record must refuse to use the Windows default or another device with the same label. Test two identical camera labels similarly. While recording, verify attaching/removing unrelated devices does not interrupt the take or broaden the sources. Review device loss with JAWS, NVDA and Narrator.
