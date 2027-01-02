# Changelog

All notable changes to Quill Converter are documented here in summary. The
itemized list is `docs/CHANGELOG.md`, which is the one the app's Help menu
opens (Help > What's New, Ctrl+Shift+F1); `docs/release-notes-2.0.md` is the narrative version.

Quill Converter is the product wrapper; the application code lives in the
`quill` package, so the entries below are drawn from the history of
`quill/apps/converter.py`, `converter_menu.py`, `converter_actions.py`,
`converter_chapters.py` and `converter_advanced.py`,
`quill/ui/converter_dialogs.py`, the shared conversion engine under
`quill/core/audio/`, the shared Convert Audio dialog, and this folder.

## 2.0.0

- **Back Up and Restore Family Settings in the File menu.** File > Back Up
  Family Settings... (Ctrl+Shift+F10) saves one zip with the settings of every
  QUILL app on this computer, for moving to a new one. File > Restore Family
  Settings... (Ctrl+Shift+F11) reads one back: it says which apps it changes,
  asks you to close any other QUILL app, and writes nothing until you say Yes
  and a QUILL app next starts. Passwords and keys are never in the file.

- **Help > What's New opens this version's notes; Help > Changelog has every
  version's.** What's New (Ctrl+Shift+F1) opens the What's New page for the version you
  have instead of the full changelog. If your copy has no page for its version,
  it asks whether to open the full changelog instead; Yes is the default, and No
  closes the question. The full changelog has its own row beside it, Help >
  Changelog (Alt+Shift+F12), which opens the one on quillforall.org when your copy has
  none. The installer now puts both in the part of the install that is always
  installed, so a Compact or Custom install has them too.

The first public release. The app was first built in July 2026 as an audio
converter (an entry here once dated it 2026-07-31); that build was never
published, and everything in it is part of 2.0.0.

- **Auphonic (beta).** Auphonic is off unless you check **Auphonic (beta)** in
  File > Preferences (Ctrl+,); off, its four Convert menu rows and their keys
  are hidden, and your token, history and waiting work are kept. Anyone who
  had already used Auphonic here starts with it on. The same Preferences box
  sets where Auphonic results are saved (the Converter's own folders, beside
  each original, or a folder you choose) and the largest file uploaded (8 GB
  unless changed, 1 to 64).

- **Smaller files for speech.** Bit rate in the Advanced section now goes
  down to 32 kbps: 32, 48, 64 and 80 kbps sit below 96, so a voice recording
  or a podcast can be made at 64 kbps (or smaller) in MP3, AAC or Opus. Ogg
  Vorbis cannot go below 48 kbps, so it is given 48 rather than failing.

- **Find a Setting or Command is on Ctrl+Shift+P**, the key that opens the Command Palette in every QUILL app; it was Ctrl+Alt+Shift+S (2026-12-14). **Preview Original** moved from Ctrl+Shift+P to
  Ctrl+Alt+O, O for original.

- **Inspect Compared Frames in Studio** (Ctrl+Alt+Shift+O, or Alt+I in
  Compare pictures) hands the source and converted frames to QUILL Studio's
  picture inspector, only when you ask. Without Studio it offers to save the
  selected picture as a PNG instead. (#4154)

- **Two downloads**, both with everything bundled and nothing downloaded on
  first use: `Quill-Converter-Setup-Shared-2.0.0.exe` (Inno Setup 7; installs
  the shared QuillVille runtime if it is absent) and
  `Quill-Converter-Portable-2.0.0.zip`, which unpacks into one
  `QuillConverter` folder under any unzipping program (made with Windows' own
  tar) and keeps its settings in its own `data` folder. FFmpeg and ffprobe,
  libmpv, yt-dlp and deno, mutagen and, when built, the OptiLab Core adapter
  are inside both.
- **Formats.** 25 sound and 9 video output formats, each labeled with what it
  is for; 82 input types. Format constraints (sample rates, mono-only AMR,
  bit rates on lossless formats) are handled rather than failing.
- **Video.** Video to sound keeps the sound; video to video keeps the picture,
  with five video presets including Change the container only, and H.264 and
  H.265 on the graphics chip when it can. Every audio track is kept in MP4,
  MKV, MOV and WebM; MKV keeps subtitles.
- **Compare Converted Picture** (Ctrl+Alt+P), in every build: one converted
  frame beside its source, in the family's picture panel (it fits the window
  and is never a Tab stop), with a seconds box that refuses "nan", "inf" and
  negative times. A frame can be saved as a safe copy with black rectangles
  and reviewed alternative text, which now starts with **Purpose of the
  picture** (Informative, Decorative, Functional, Image of text or Complex).
  **Copy picture with description** copies the safe copy so its alternative
  text arrives as alt text in Word, Outlook or a web editor.
- **Effects.** Named effect recipes on the main window, a Custom Effects dialog
  (Ctrl+E) with every switch, loudness targets, gain, speed, fades and keep
  from / keep until. Effects apply to the sound of video conversions too.
- **Preview** (Ctrl+P) and **Preview Original** (Ctrl+Alt+O): fifteen seconds
  exactly as the result will sound, and the same fifteen seconds untouched.
- **Chapters through every conversion.** A Chapter marks choice (keep, a
  chapter list beside the file, at pauses, every N minutes, or none); chapters
  land inside every format that holds them and in a `.cue` beside the rest; a
  Chapter Workbench (Ctrl+H) edits them at the playhead.
- **Join into One File** (Ctrl+J), with a chapter per source in every format
  that holds chapters, MP3 included; **Split by Chapters** (Ctrl+Shift+S),
  following the Chapter marks choice.
- **Queue and results.** An empty queue says how to fill it; the queue is kept
  between runs; paste and drag and drop, reorder, clear; File Properties
  (Alt+Enter) with the drive's free space; **Edit Tags** (Ctrl+T); Convert
  that becomes an immediate Stop; progress inside each file; a result that
  says where the files went; Activity (Shift+F9) with a Retry that converts
  only the rest; and a Conversion Report (Ctrl+R) with plain-language failure
  reasons.
- **Advanced Options in the main window**, shown or hidden with View >
  Advanced Options (Ctrl+Alt+V), and File > Preferences (Ctrl+,).
- **Convert from URL** (Ctrl+U): one video, a playlist or a YouTube channel,
  fetching only what is new the next time.
- **Documents with Scribe for Documents** (Alt+Shift+F6), with the jobs in
  Conversions on This Computer (Alt+Shift+F7).
- **Auphonic**, a work in progress in this version, optional and only when you ask: Process with Auphonic
  (Ctrl+Shift+A), Auphonic Work Waiting (Ctrl+Alt+A), Production History
  (Ctrl+Alt+H) and Auphonic Account (Ctrl+Alt+Shift+A), with tags, cover art,
  chapter marks, custom processing, a second format, captions, transcripts,
  chapters and show notes.
- **AI, if you want it.** An AI menu (Alt+I): Ask (Ctrl+Shift+8), Will This
  Play on My Device? (Ctrl+Shift+D), and Make This Right for My Player
  (Ctrl+F3), which starts one conversion job after asking first. **Check AI
  Description** (Alt+Shift+F3) sends one sample picture that comes with Quill
  Converter, after asking, and says whether the AI can describe pictures.
  AI picture text arrives as plain words, with Markdown and invisible
  characters removed. About your files, the AI gets their details, never
  folders or the sound, and Safe Mode turns the menu off.
  A key that cannot be saved says "Your key was not saved" and why, and never
  costs your other saved keys.
- **Upload to WordPress** (Ctrl+Alt+W) puts finished files into your site's
  Media Library.
- **Out of the way.** Minimize to Tray (Ctrl+W); no show and hide key until
  you choose one in File > Show and Hide Key... (Ctrl+Alt+Shift+H); Find a
  Setting or Command (Ctrl+Shift+P); App Sounds (Alt+Shift+M) and where
  they play; two sound schemes; sharp text at any display scaling.
- **An installer a screen reader can read.** Every choice in it -- the desktop
  icon, the File Explorer entry, launching when done -- is a real Windows
  checkbox that says whether it is checked.
- **File Explorer right-click.** An installer checkbox, checked by default, adds
  "Convert with Quill Converter" for every audio and video type the app reads,
  per user, removed on uninstall. Many files selected at once arrive in one
  queue.
- **When Quill Converter cannot start, it says so**, in one plain message with
  the reason, where the launch log is, and the support address.
- **Help menu** matching Quill Radio and QUILL Lite, a Keyboard Shortcuts list
  (Ctrl+Alt+K), a keyboard reference document with every window's access
  keys, and support by email only: Help > Get Help from Support (Ctrl+Alt+F2)
  writes to support@community-access.org.
- **The tile icon is drawn by the family generator**,
  `scripts/build_app_icons.py`, which replaced Converter's own
  `assets/make_quill_converter_icon.py`: two arrows passing in opposite
  directions, on a violet tile.
- **Fixes found before release**, among them: mono stays at its expected
  level, long fade-outs no longer hold the whole file in memory, damaged
  settings fall back safely, AIFF output works, 32-bit WAV is real float,
  Overwrite never replaces the file being converted, and closing the window
  really exits.

See `docs/CHANGELOG.md` for the full itemized list.
