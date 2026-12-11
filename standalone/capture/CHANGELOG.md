# QUILL Capture changelog

## Unreleased

- Added Broadcast live (Broadcast menu; Ctrl+Alt+Shift+G, Z and E, Studio's keys): Icecast and SHOUTcast, plain or secure, to several servers at once, each with its own connection, password and optional quality. A saved copy as FLAC, WAV or MP3, optionally split every 15 to 120 minutes; titles typed or read from a now-playing file, sent to every server and listed with their times beside the copy. Shared with QUILL Studio (`quill/ui/broadcast_live.py`). Recording and broadcasting are one at a time; closing while live asks first.
- The Screen source help no longer mentions window choices that are not offered.

- Added Check last recording (Ctrl+Shift+F5): the saved file's check, a few moments of the picture marked blank or read with local Windows OCR, and words to look for. Nothing is sent. Where Windows text recognition is not available, it says so and each word reads "Not checked" rather than "Not found". The installer and portable builds now include Windows text recognition.
- Added the family AI menu: Ask about the last check (text only, never the recording, a path, a window title or screen text) and Ask About a Moment (Ctrl+F5), one approved frame on the reviewed-picture route QUILL Scan uses. Copilot and Codex are not offered.
- Moved Change save folder to Alt+G and Five-second rehearsal to Alt+O, so Alt+I opens the AI menu as in the other QuillVille apps.
- Added optional global recording shortcuts with exact-source checks, real Pause and Resume, and separate Hide and Show Picture controls.
- Added a standalone source launcher backed by Studio's shared recording engine.
- Added audio, video and combined capture, source checks, a five-second rehearsal with local playback and discard, and a reusable local preset.
- Added a separate Hide screen action and microphone control, plus command palette and contextual help.
- Added named application audio and screen-reader audio choices. Include microphone needs a named microphone and never falls back to the Windows default.
- Added Announce recording status, Focus capture sources, Open save folder, Repeat last announcement, and Copy Report in Check last recording.
- Added the camera mirror-image setting to Check Camera Framing.
- Added full-frame camera recording, optional presenter inset, and local spoken camera framing.
- Added developer-only isolated window experiments, including two explicitly chosen windows side by side. No desktop fallback is used for these choices.
- Added opt-in system tray controls, interactive F6 status fields and context menus, and a Capture-only signed update check. The source preview does not offer installation.
- Added configurable recording start and stop cues.
- Added user guide, keyboard reference, release notes, announcement draft and Windows verification checklist. A public installer and Windows screen-reader verification are not included.

- Added a source-test batch launcher and Windows x64 installer and portable ZIP build definitions. Portable startup does not fall back to AppData.
- Added searchable native Preferences and Capture-only microphone and camera visibility.
