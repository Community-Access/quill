# QUILL Capture development preview release notes

QUILL Capture is a small local recorder for short tutorials, demos and voice recordings. Record audio, video or both without opening QUILL Studio. Both applications reuse the same recording engine.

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

- Check what was recorded: Recording > Check last recording (Ctrl+Shift+F5) reads the saved file's check, looks at a few moments of the picture, and finds the words you expect on screen, all on this computer. Ask About a Moment (Ctrl+F5) can ask an AI about one moment, only after you approve the exact picture and question. Safe Mode and AI turned off send nothing.
- The family AI menu: Ask (Ctrl+6) about the last check, Which AI Am I Using (Ctrl+8), Choose Your AI (Ctrl+4), and an Accounts and Usage submenu. Copy Report in Check last recording copies the result for a bug report.

## Experimental

One-window, all-windows-of-an-app, and two-window side-by-side capture are developer-only. The side-by-side test encoded both mock sources together, hid both screen slots, and blanked a lost slot without substituting another window. A synthetic FFmpeg test confirmed the expected approved-window, black slate, and second approved-window output. This does not prove Windows Graphics Capture or screen-reader privacy. There is no desktop fallback.

## Before a public release

Installed Windows x64 recording, JAWS, NVDA and Narrator behavior, per-app audio boundaries, live Hide transitions, runtime setup, installer and signed Capture update assets still need verification. No release date, installer, automatic upgrade or public announcement is asserted. The source preview runs from a development checkout.

## Try it from a Windows checkout

Run `run-quill-capture.bat` from the repository root. Its `--check` option verifies that Capture can find FFmpeg and ffprobe without opening a window. The Inno Setup installer and portable ZIP build instructions are in the source README. The portable edition keeps settings, temporary files, and default recordings beside the executable in `data`.

Open **File > Preferences** to search by setting or browse by category. In **Devices**, use **Manage hidden devices** to hide a microphone or camera just in Capture. You can show it again even while unplugged. Newly detected devices never replace the source of a take.
