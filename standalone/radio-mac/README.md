# Quill Radio for Mac

The macOS port of Quill Radio. **This is not a working app yet.** What is
here is the wx-free core library and its tests; the window, the mpv player
and the dialogs were never captured into this tree.

## What exists

- `quill_radio_mac/core`: stations and favorites, history, the Radio Browser,
  Triton and ICY lookups, recording and its schedule, wake timer, update
  check, paths (`~/Library/Application Support/Quill`), storage. No wx.
- `quill_radio_mac/platform/macos`: VoiceOver announcements, speech and
  screen-reader detection, behind lazy pyobjc imports.
- `quill_radio_mac/app.py`: the entry point. It starts the window when
  `quill_radio_mac/ui/frame.py` exists; today it says so and exits with status
  2. `python -m quill_radio_mac --version` works.

## What is missing

The UI (`quill_radio_mac/ui`: frame, mpv engine and client, player
controller, dialogs), media keys and Dock menu, the `.app` packaging, and user
documentation. The plan for them is in
`docs/superpowers/plans/2026-07-16-quill-radio-mac.md` (tasks 7 to 13). They
need a Mac and VoiceOver to build and verify.

## Tests

From this folder, on macOS or Windows (Python 3.13 or later):

```
python -m pip install pytest
python -m pytest
```

CI runs them on macOS with Python 3.14 (`.github/workflows/radio-mac-ci.yml`).
