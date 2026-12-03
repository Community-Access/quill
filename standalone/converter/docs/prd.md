# Quill Converter -- Product Requirements

Version 1.0.0 -- status, 2026-11-09: going out as a public beta; not yet a full release (the first public release)

**Development update:** The named presets, expanded PCM settings, local
Pandoc document conversion, single-image conversion, picture-and-sound video
and AI Picture Maker described below are unreleased working-tree changes, not
claims about existing downloads. Live AI and Auphonic testing, manual
screen-reader verification of the new document/image/video workflows, the
Converter code audit and release acceptance remain open. The comprehensive
input/output/settings matrix is deferred until Auphonic work is complete.

**Proposed Studio integration:** The consolidated Studio planning PRD calls
for a capability-probed, accessible project-to-Converter round trip and
reviewable transcription. These are future requirements, not claims about the
released Converter. Conversion depends on available decoders, encoders,
containers and valid, unprotected inputs; no converter can promise every file.
Transcription is not a feature of the standalone Converter.

**Distribution licensing:** Installed Converter editions use the QuillVille
Runtime, which includes PyMuPDF 1.28.2 under AGPL-3.0 through GLOW, although
Converter does not expose GLOW. The exact source of PyMuPDF, and of every
other GPL, LGPL or AGPL part, is published with each release
(`scripts/collect_copyleft_sources.py` writes the manifest), and portable
builds leave GLOW out. See the PyMuPDF licensing record and Licences and
Notices.

## 1. Product statement

Quill Converter is the Universal Converter shipped as its own small Windows app,
for people who need to change a local document, picture, audio or video file's
format and do not want to hand it to a website. It converts sound to sound,
video to sound and video to video, can improve the sound on the way through,
and lets the listener hear the result before committing. Local document
conversion and single-image conversion are separate from the audio/video queue.
It is screen-reader-first and keyboard-complete. Local conversion is offline;
optional services use the network for actions the user chooses.

## 2. Architecture requirement: not a fork

- R-1. All feature code lives in the upstream `quill` package: the wx-free
  engine (`quill.core.audio.convert`, `.formats`, `.presets`, `.dsp`,
  `.effect_recipes`, `.assemble`, `.media_probe`, `.cover_art`,
  `.ffmpeg_errors`, `.url_import`, `.chapter_plan`,
  `quill.core.converter_documents`, `quill.core.image_convert`) and settings
  (`quill.core.converter_settings`); the shared choice tables and URL
  orchestration (`quill.ui.audio_studio.convert_audio_dialog`); the Audio
  Studio's Chapter Workbench (`quill.ui.audio_studio.chapter_workbench`),
  reused rather than rebuilt; the app's own windows
  (`quill.ui.converter_dialogs`); and the app itself in feature modules,
  including
  `quill.apps.converter` (the window), `quill.apps.converter_menu` (the menu
  bar and Help menu), `quill.apps.converter_actions` (what the commands do),
  `quill.apps.converter_chapters` (Join, Split by Chapters and the Chapter
  Workbench), `quill.apps.converter_advanced` (the Advanced section),
  `quill.apps.converter_local_documents` (local Pandoc conversion), and
  `quill.apps.converter_image` (single-image conversion using the shared image
  engine). The standalone folder is the product wrapper only -- launcher, tile
  icon, build
  and installer plumbing, and documents.
- R-2. **One converter, surfaced several ways.** The standalone app, QUILL's
  Audio Studio menu item, the Explorer verbs, and the headless `quill convert`
  command are all doors onto the same engine. A behaviour fixed once is fixed
  everywhere; no surface reimplements a feature.
- R-3. Data is shared where it should be: settings, keymap and logs live in the
  family's data folder. The Converter's own remembered choices are one file,
  `converter.json`. Its editable queue is a separate versioned
  `converter-queue.json`: source and root paths are ordered, preserved under a
  process lock, and atomically written. Both files tolerate damaged values;
  queue writes report failure through Activity with Retry and Open Folder and
  never replace the live in-memory list.
- R-4. The app frame is hosted on the shared `AppShellFrame`, which supplies
  announcements, the status bar, the accessible modal-dialog path, the tray,
  F1 help, and the per-app update check.
- R-5. Every long job -- a batch, a Join, a preview render, File Properties'
  probe -- runs off the UI thread and reports back through `wx.CallAfter`.

## 3. Users

- A screen reader user with a file in the wrong format and a player that will
  not take it -- the primary case.
- A podcaster or audiobook producer batching a folder into a delivery format at
  a loudness target, joining chapter files into an M4B, splitting one, or
  giving a long recording chapters it never had.
- Someone taking the sound out of a video, or making a video smaller or playable
  on another device, without losing a described-audio track.
- Someone converting a local document or a single picture without uploading it
  to a service.
- A listener who wants a recording clearer, louder or quieter at night, and
  knows the problem but not the name of the effect that fixes it.
- A power user or script author who wants the same conversion without a window
  (`quill convert`).

## 4. Functional surface

In scope for 1.0.0:

- **Queue.** A mixed file and folder queue, restored in the same order on the
  next launch but never started automatically. Folders are scanned for known
  audio and video extensions, sub-folders included, and the persisted root
  reproduces the source tree in the output. Duplicates are ignored. Add,
  reorder, remove and clear each atomically update `converter-queue.json`;
  unknown top-level and row fields and a newer integer version survive. A
  missing path remains as a visible, removable row. A failed write leaves the
  current list usable and reaches Activity with a current-state Retry and Open
  Folder. Delete, Remove, Remove from Queue and Clear Queue take rows out;
  Alt+Up and Alt+Down reorder; File Properties describes the highlighted file
  in plain words (length, size, container, bit rate, tags, each track, cover
  art, chapters), then the drive the file is on (identity, kind, file system,
  capacity, used, free; `quill/core/volume_info.py`, todo item 46), where a
  drive that cannot be read is one sentence, never an error.
- **Getting files in.** Add Files, Add Folder, Paste Files (files copied in
  File Explorer; a text box keeps its own paste), drag and drop, positional
  command-line paths, the installer's **Convert with Quill Converter** Explorer
  verb, QUILL's own **Convert with Quill** verb, and Convert from URL. A second
  launch hands its files to the running window, so a multi-file Explorer
  selection lands in one queue.
- **Inputs.** 82 extensions: 52 sound (everyday, lossless and archival, film and
  broadcast, telephony, older and specialist, tracker music) and 30 video.
  `.ts` is read but not registered for the Explorer verb (TypeScript clash).
- **Outputs.** 34 formats -- 25 sound and 9 video (MP4 H.264, MP4 H.265, MKV,
  WebM VP9, MOV, AVI Xvid, WMV, MPEG-2, Ogg Theora) -- each with a
  plain-language label, and filtered at startup to what the resolved FFmpeg can
  genuinely encode.
- **Format constraints.** A requested sample rate a format cannot take is moved
  to the nearest it accepts (AC-3, E-AC-3, MP2, Opus, WebM audio, Speex, AMR);
  AMR is forced to mono; lossless formats ignore a bit rate; AIFF and AU are
  written big-endian; 32-bit WAV, Wave64 and CAF are real float.
- **Video.** Video to a sound format keeps the sound; video to a video format
  keeps the picture. Five video presets named for the result (Same quality;
  up to 1080p; up to 720p; up to 480p; Change the container only). MP4, MKV,
  MOV and WebM keep every audio track; MKV keeps subtitles. A sound file queued
  for a video format is skipped with a spoken reason. Video encodes run one at
  a time.
- **Local documents.** File > Convert documents Locally accepts multiple
  documents, offers curated and runtime-discovered Pandoc output writers
  except PDF, and converts sequentially on a worker thread. Each file has an
  explicit success, failure, cancellation or not-started result in the report;
  Pandoc diagnostics are retained. The core runs Pandoc with `--sandbox`, uses
  a staging directory and publishes only to a new name. Existing outputs and
  sources are never replaced. Missing Pandoc is reported without an automatic
  download. Writer availability does not guarantee every input/output pair.
  The mode does not read PDF input, create PDF output, or perform OCR, and it
  cannot guarantee linked images and resources survive sandboxed conversion;
  the UI and docs warn about these limits. Scribe for Documents remains a
  separate, optional online workflow with its own consent step. Pandoc cannot
  be interrupted mid-file, so Stop cooperatively waits for the current process;
  normal Converter close waits asynchronously for Pandoc and staging cleanup.
- **Single-image conversion.** Convert > Convert an image handles one image
  per run, chooses from installed Pillow formats and a new destination, and
  runs inspection/conversion off the UI thread. It preserves the original and
  refuses to replace an existing output. Animated-frame loss and transparency
  flattening require explicit approval; output metadata and pixel precision
  can differ. HEIC/HEIF depend on the optional `pillow-heif` plugin and an
  available encoder; missing/broken support is reported. The verified 1.8.1
  lossless path preserves HEIF alpha byte-for-byte and verifies the output;
  multi-picture HEIF requires first-frame consent. A listed format can still
  fail for a particular image.
  Multi-image batches are not provided by this workflow.
- **Presets.** Ten sound presets and five video presets, each announced with a
  description of what it is good for. The chosen output format always overrides
  the preset's own. The last sound and video preset are remembered separately.
  Named local conversion presets save and restore format, effects, chapters,
  trim and advanced choices, but not the queue, output folder or accounts.
- **Picture-and-sound video.** Convert > Make a video from a picture and sound
  (Ctrl+Alt+Shift+Y) combines selected sound and a chosen still image as H.264
  MP4 with stereo AAC. The default shape is YouTube video, 1920 by 1080;
  other shapes, slow zoom, waveform and eligible marker chapters are optional.
  Progress, Stop, output verification and no-overwrite publication apply.
- **Optional AI Picture Maker.** From the picture-and-sound dialog, the user
  can generate a picture, review a description comparing it with the requested
  outcome, ask questions, generate new versions and choose one to return to
  the video dialog. A review is fallible; a revision is a fresh generation
  from the selected version's instructions, not a pixel edit. Generation
  currently requires an OpenAI or Google Gemini API key; a signed-in ChatGPT
  subscription does not enable it. Per-action consent names the provider,
  models and endpoints; the sound is not sent. A failed review does not
  discard the picture.
- **Effects.** Named recipes on the main window, each named for the problem it
  solves, plus Custom. The Custom Effects dialog exposes every switch (rumble,
  hum, noise, long silences, de-ess, voice clarity, bass, treble, dialogue
  boost, compressor, speech leveling, night mode leveler, peak limiter), a
  loudness target (-16, -20, -14, -23 LUFS), gain, speed, fades, and keep from /
  keep until. Effects apply to the sound of video conversions; Change the
  container only skips them and says so.
- **Preview.** Fifteen seconds of the highlighted or first file, rendered
  through the chosen format and effects and decoded back, starting a quarter of
  the way in (at most 30 seconds); Preview Original plays the same window
  without the chosen conversion effects. Exact OptiLab broadcast polish is not
  applied in preview. Pressing again stops.
- **Chapters.** A headline feature: chapter marks are content, not metadata
  that may or may not survive. A Chapter marks choice on the main window
  (`quill.core.audio.chapter_plan.CHAPTER_SOURCES`) says where each file's
  chapters come from: keep its own (default); a chapter list beside it
  (`name.chapters.txt` of `0:00 Title` lines, `name.cue`,
  `name.chapters.json` Podcasting 2.0, `name.labels.txt` Audacity labels, or
  `name.txt` when it parses as a chapter list); found at pauses (two seconds
  of quiet, chapters at least 20 seconds); every 5, 10, 15, 30 or 60 minutes
  (Part 1, Part 2...; a last piece under a minute joins the one before); or
  removed. A missing list or a failed scan falls back to the file's own
  chapters.
- **Where chapters land.** FFmpeg writes them natively into MP3 (ID3 CHAP and
  CTOC), the MP4 family (M4A, M4B, ALAC, M4R, MP4, MOV), Matroska and WebM,
  Opus, and WMA/WMV. Ogg Vorbis, FLAC, Speex and Ogg video get `CHAPTERnnn`
  comments written with mutagen. Every other format gets a `.cue` sheet of
  the same name beside the output. Nothing is silently lost. Keep from / keep until clips the chapters to the kept
  window and shifts them to zero.
- **Chapter Workbench.** Queue > Chapter Workbench (and a main-window button)
  opens the highlighted MP3, M4B or M4A in the Audio Studio's Chapter
  Workbench: libmpv playback with exact seeking, rename, split at the
  playhead, set start to the playhead, merge, find at silences, import and
  export chapter lists (Audacity labels, CUE, timestamps, Podcasting 2.0 JSON,
  CSV), the five Book details fields and All tags... (the Tag Editor), Save
  (MP3 in place, tags only; M4B or M4A in place when only tags changed, Save
  As, lossless, when chapters changed) and
  split into files. Other formats are pointed at the chapter-list route or a
  conversion to M4B or MP3 first. Preview ignores chapters.
- **Edit Tags** (Queue > Edit Tags..., Ctrl+T). Audio Studio's Tag Editor,
  shared: every modelled tag (26 fields over four pages) plus a cover-art
  page, for
  MP3, M4A, M4B and MP4, written in place without re-encoding and without
  touching chapter frames. Other formats are refused in words: an ID3 block
  written onto FLAC or WAV would damage it.
- **Join into One File.** The queue, in order, into one sound file, with a
  chapter per source in every format that holds chapters (MP3 included), and
  as comments or a `.cue` sheet for the rest; sources of different shapes are
  normalized first so they join cleanly.
- **Split by Chapters.** One file per chapter, into a folder named after the
  source, numbered, titled and tagged. It follows the Chapter marks choice, so it
  can cut every N minutes, at pauses, or exactly where a chapter list says.
- **Destination and conflicts.** Default destination is a `Converted` folder
  beside the first queued item. The default never overwrites (auto-numbering);
  Advanced Options offers number / skip / replace.
- **Advanced Options.** View > Advanced Options, a check item, shows or hides
  an Advanced section in the main window (the Windows way to show more of a
  window, rather than a second window with its own Convert button): bit rate
  (size and quality), sample rate, channels, bit depth, the conflict policy, Exact
  OptiLab broadcast polish where the adapter is present, and "Look in
  subfolders too". Each starts on its neutral choice, shapes the same Convert
  as the rest of the page, and is remembered, as is whether the section is
  shown. WAV, Wave64, CAF, AIFF and AU offer explicit 32-bit integer, 32-bit
  float and 64-bit float PCM. Matching source PCM resolves the first audio
  track separately per file, rejects unsupported inputs and output formats,
  and reports a verified result or a verification warning. Join requires an
  explicit depth; matching the representation does not guarantee unchanged
  samples. Dithering and additional video controls are deferred to 1.1.
  Other format-aware controls remain work to be designed and verified.
- **Convert from URL.** Prompt, then read the link off the UI thread without
  downloading (`url_collections.read_link`: video, playlist with count, or
  channel with the sections that exist). A video: background download through
  the bundled yt-dlp and deno (the shared URL orchestration). A playlist or
  channel: the Download a Playlist or Channel window (scope, how many, section,
  published within, skip already downloaded), then one Converter job with
  progress, Stop and a report; files numbered in order, tagged album + track,
  a per-link download archive, pauses on long runs. Everything joins the main
  window's queue, converted by the same Convert as everything else. Refused in
  Safe Mode.
- **Process with Auphonic** (Auphonic menu, Ctrl+Shift+A; unreleased, added
  2026-10-15). Specified in full by
  `docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md` and built in
  `quill/apps/converter_auphonic.py`, `quill/ui/converter_auphonic_dialog.py`
  and the wx-free `quill/core/publish/auphonic_plan.py` and `auphonic_run.py`
  over the shared client `quill/core/publish/auphonic.py`. The queue's files
  are checked locally (sound formats Auphonic takes; no video, folders, empty
  or unreadable files, or files with a moving picture); one window takes the
  mode (separate productions, sequential, or one multitrack production with
  queue-order tracks and an editable title), the API token (the family's one
  credential-store entry, shared with the Audio Studio), an explicit account
  check that loads presets and uploads nothing, the preset, Use preset
  settings or Quick cleanup (filtering, leveling, loudness normalization;
  noise reduction off unless chosen) and one output format or the preset's
  outputs. One read-only confirmation names the service, every file sent and
  skipped with its reason, the mode, the preset, the processing and the
  destination; Cancel uploads nothing. The run is a Converter job (progress,
  quarter announcements, Stop, the report); a failed file does not stop the
  rest; results are sound files only, from https://auphonic.com, saved in a
  folder per source (or per multitrack title) under the output folder and
  never overwriting. A production Auphonic has started is recorded locally
  (`converter\auphonic_pending.json`: id, mode, names, preset label, output
  folder -- never the token or media) before waiting, so Stop, a lost
  connection, a four-hour timeout or closing the app leaves it resumable from
  **Auphonic Work Waiting** (Ctrl+Alt+A), which reads the file without the
  network and contacts Auphonic only on Resume. No blind retry of a start
  whose outcome is unknown. Refused in Safe Mode.
- **The Auphonic backlog** (unreleased, added 2026-10-17; the integration
  PRD's section 14). **Auphonic Production History** (Auphonic menu,
  Ctrl+Alt+H; `quill/apps/converter_auphonic_history.py`,
  `quill/ui/converter_auphonic_history_dialog.py`, wx-free
  `quill/core/publish/auphonic_history.py`): every production the Converter
  started, recorded in `converter\auphonic_history.json` (schema 1, at most
  200, newest first; id, title, mode, input names, preset label, results
  folder, status, outcome words, saved file paths -- never the token or
  media); Refresh from Auphonic (`GET productions.json?limit=50`, merged:
  statuses updated, foreign productions added), Download Again (a Converter
  job over the same wait-and-download as Resume, numbered never overwritten),
  Open Folder, Remove from List (local only). **Auphonic Account** (Convert
  menu, Ctrl+Alt+Shift+A; `quill/core/publish/auphonic_account.py`): sign-in
  state from the credential store without the network; Check Account
  (`GET user.json`: account, email, credits, one-time and recurring hours,
  plan from the recurring recharge); Sign In stores a token only after
  Auphonic accepts it; Sign Out deletes the family credential after a
  confirmation. In Process with Auphonic, **Tags, Cover and Chapter Marks**
  (typed title, artist, album, subtitle, summary, episode number and website
  are supplied for each production; a
  JPEG/PNG cover up to 10 MB uploaded as field `image`; edited chapter marks
  for one production) and **More Options** (Custom processing -- loudness
  target, true-peak limit, leveler, filtering, noise amount and method --
  a second output format, and Auphonic speech recognition with SRT captions
  and a TXT transcript), all wx-free in
  `quill/core/publish/auphonic_options.py` and named in the confirmation.
  Results now include captions and transcripts besides sound. Refused in
  Safe Mode. A failed credential write or delete is never reported as
  success: `save_token` returns `False` on any exception from
  `save_generic_credential`, and `forget_token` checks what is still stored
  when `delete_generic_credential` returns `False`. Every account request
  carries a generation number, so an answer to an older request (or one that
  arrives after Sign Out) is dropped, and Refresh from Auphonic merges into
  the history file on the UI thread only if it is still the newest refresh.
- **Running a batch.** Off the UI thread, multi-worker for sound and one at a
  time for video. Convert becomes Stop; Stop kills the encode in progress
  (its temp file is removed), starts nothing after it, and the report lists
  every stopped file as skipped. A Join stops mid-file too and saves nothing
  (it writes to a temp folder first). H.264 and H.265 run on the graphics
  chip's encoder when one works (`quill/core/audio/video_accel.py`: probed once
  per session, a failed real encode falls back to the processor and disables
  the card for the session). Progress is measured
  inside each file from FFmpeg's `-progress` output
  (`quill/core/audio/ffmpeg_live.py`), combined across the batch by
  `batch_progress.py`, spoken every 25 percent and mirrored, with an estimate
  of the time left, in the status bar and tray tooltip at most once a second
  ("Converting Book.m4b: 42 percent, about 3 minutes left"; "Converted 3 of
  10, 47 percent overall"). A progress bar ("Progress:", a `wx.Gauge` named
  "Conversion progress") under the action buttons shows the same fraction; it
  is not in the Tab order, because the status bar carries the same words.
- **Results.** A summary that names failures; a Conversion Report with the
  settings, destination, time taken and a plain-language reason per failure
  (then FFmpeg's own last line), with Copy All; Open Output Folder and Open
  Output Folder When Done. Cover art is carried into MP3, M4A/M4B/M4R, FLAC and
  Ogg/Opus/Speex copies where FFmpeg drops it.
- **Remembered choices.** Format, presets, effect, custom effects, keep from /
  keep until, the Chapter marks choice, the Advanced Options (and whether they are
  shown) and output folder persist between runs.
- **Menus.** File, Edit, View, Queue, Convert, Auphonic, AI, Window and Help.
- **Documents and publishing.** Local document conversion uses Pandoc and
  stays distinct from the online Scribe for Documents workflow. Both remain
  separate from the audio queue. Convert an image handles one picture at a
  time. A WordPress upload action sends selected files to the connected site.
- **AI usage.** The shared AI Usage window reports available usage information
  and opens known provider billing pages. It must not present request limits
  as a monetary balance or claim to know an unavailable balance.
- **Tray.** Minimize to tray (Ctrl+W), the shared tray menu, and a system-wide
  show/hide key the listener chooses in File > Show and Hide Key...
  (Ctrl+Alt+Shift+H), claimed best-effort. None by default since 2026-10-05:
  Ctrl+Alt+Shift+C, the key until then, is a menu key in other QuillVille apps
  (`quill/core/family_chords.py`).
- **Family.** No menu opens the other apps, and none of them has a row that
  opens Quill Converter: the QuillVille menu (Alt+U here) and its
  Ctrl+Alt+Shift+F7 to F11 keys were removed across the family on 2026-12-01.
- **Help.** The family Help menu, on Quill Radio's and QUILL Lite's keys: F1
  help for the window and control, User Guide, Release Notes, What's New (the
  changelog),
  Product Requirements, Keyboard Shortcuts (a read-only list of every key), Get
  Help from Support, Get FFmpeg (repair), Check for Updates, Release Channel,
  and About. Find a
  Setting or Command (Ctrl+Alt+Shift+S) searches every menu row and runs the
  one chosen (`quill/ui/menu_palette.py`).
- **Version and build.** About shows `1.0.0 (build 1)` (`_VERSION` and `_BUILD`
  in `quill/apps/converter.py`). The installer stamps file version 1.0.0.1 and
  writes `quill-app-version.ini` (`version`, `version_build`) beside the
  launcher, and the portable build writes the same file, so About and Check for
  Updates read the installed Converter rather than the shared runtime's code.
  Converter follows its own signed feed through Help > Release Channel. Stable,
  Beta and Dev are distinct, and the update check never offers another app's
  assets (`quill/core/updater/check.py`).
- **Support.** Email only, to support@community-access.org, through Get Help
  from Support (Ctrl+Alt+F2), which composes the message in the user's own mail
  program. No GitHub path and no token.

Out of scope, by decision:

- Recording. That is Audio Studio and QUILL Cast territory. (Chapter, tag and
  cover-art editing are in scope only through reused Audio Studio surfaces --
  the Chapter Workbench and the Tag Editor; the Converter builds no editor of
  its own. The rest of Audio Studio -- the audiobook-from-a-folder journey, the
  ACX check, captions, documents to speech, publishing -- is for later.)
- Video effects (picture filters, cropping, rotation) and subtitle burn-in.
- Joining video files.
- Converting copy-protected (DRM) files.
- Transcription, translation and text-to-speech. Different products.
- Automatic upload of media as part of local conversion. Optional Auphonic,
  Scribe, WordPress and AI actions are separate user-initiated workflows.

Dithering and additional video controls are deferred to 1.1. Existing 1.0
video conversion and picture-and-sound video remain in scope, with release
and screen-reader verification still required.

## 5. Accessibility contract

- A-1. Focus lands on the **Files to convert** list at launch. A bare-frame
  focus dead zone is a defect.
- A-2. Every interactive control carries an accessible name, set explicitly
  where the visible label is a separate static text, and an access key unique
  within its window (GATE-14). OK, Cancel and Close carry none.
- A-3. Every action announces its outcome through the shared announcement
  service, and the status bar carries the same text as the visual floor. A
  silent state change is a defect; announcing what the screen reader already
  says (GATE-13) is too.
- A-4. Nothing is conveyed by colour alone; queue rows, progress and failures
  are words, and failures are explained in plain language.
- A-5. Full keyboard operation. Every enabled menu item shows its key, no key is
  claimed twice, and Keyboard Shortcuts lists them all in one read-only window.
- A-6. All modal dialogs go through the shared accessible modal path with a real
  affirmative/cancel pair and Escape that works.
- A-7. A progressive reveal (the Advanced section, shown from View > Advanced
  Options) moves focus to the first revealed control.
- A-8. Long work never owns the window, and stays reviewable from the tray
  tooltip while minimized.
- A-9. Every window answers F1 with an authored purpose and the focused
  control's own help (GATE-CONVERTER-HELP): the main window (the Chapters
  choice, the Advanced section and the progress bar included), Chapter
  Workbench, Tag Editor, Convert from URL, Custom Effects, File Properties,
  Conversion Report, Keyboard Shortcuts, Process with Auphonic, Send to
  Auphonic?, Auphonic Work Waiting, Tags, Cover and Chapter Marks, More
  Auphonic Options, Auphonic Production History and Auphonic Account.
- A-10. Reports and descriptions are shown in a read-only multi-line text box,
  the one surface every screen reader reviews line by line without a special
  mode.

## 6. Privacy and network requirements

- N-1. Local conversion does not upload media. Auphonic, Scribe and WordPress
  are separate workflows that send selected files after the appropriate user
  action and consent. Picture Maker sends picture instructions and the
  generated picture for review, not the sound.
- N-2. Networked features include update checks, URL downloads, FFmpeg repair,
  Auphonic, Scribe, WordPress and AI. Provider and content consent gates and
  the network egress audit apply. Nothing contacts Auphonic at launch, on
  adding files, or on opening its windows.
- N-3. yt-dlp is bundled; Convert from URL downloads only the address the user
  pasted, sends no account or credential to the site, and reminds the user to
  download only what they have the right to use.
- N-4. Convert from URL, Process with Auphonic, Auphonic Work Waiting,
  Auphonic Production History and Auphonic Account are refused in Safe Mode.
- N-6. The Auphonic API token lives only in the system credential store
  (`quill:publish:auphonic`, shared with the Audio Studio), and is never
  written to `converter.json`, the pending-work file, the production history,
  logs or reports.
- N-5. Support messages leave only through the user's own mail program, and
  only when the user sends them.

## 7. Packaging requirements

- P-1. Two artifacts: `Quill-Converter-Setup-Shared-1.0.0.exe` (Inno Setup 7;
  installs the shared QuillVille runtime if absent, then the native launcher,
  docs and uninstaller) and `Quill-Converter-Portable-1.0.0.zip`. Both are
  built by `standalone/converter/scripts/build_release.ps1`.
- P-2. Nothing downloads at install time or on first use: FFmpeg and ffprobe
  (pinned, SHA-256-verified), libmpv (the Chapter Workbench's player), yt-dlp,
  mutagen and, when a C++ toolchain is
  available at build time, the OptiLab Core adapter ship inside both artifacts.
- P-3. Portable mode: the `data` folder beside the program holds settings, logs
  and `converter.json`, so nothing touches the host machine.
- P-4. The installer's "Convert with Quill Converter" Explorer checkbox (a
  native checkbox, not an Inno `[Tasks]` entry) is checked by default, registers per user (HKCU) for every extension in
  `quill.core.shell_verbs.MEDIA_EXTENSIONS`, and is removed on uninstall. The
  registry block is generated by `scripts/build_converter_verb_iss.py`.
- P-5. Uninstalling never deletes the shared data folder -- another family app
  may still be using it.
- P-6. Single instance, via the shared IPC slot. A second launch hands its paths
  to the running window and exits.
- P-7. The update check resolves this app's own release asset and offers the
  matching download, installer or portable.
- P-8. No GitHub token is generated or embedded in any artifact.
- P-9. `QuillConverter.exe` never fails silently. The native launcher writes
  the engine's stdout and stderr to a launch log (`data\logs\launch.log`
  beside a portable copy, `%APPDATA%\Quill\logs\QuillConverter-launch.log`
  for an installed one) and, on a non-zero exit, shows one `MessageBox`:
  "Quill Converter did not start", the reason in words (Windows' own silent
  endings translated, a Python traceback's last line quoted with a hint), the
  log's path and the support address. Opening the exe from inside the zip is
  recognised and explained. Shared launcher code (2026-09-28, first shipped in
  Quill Radio 3.0.4); the user guide's Troubleshooting opens with it.

## 8. Non-goals

macOS and Linux standalone builds (the tray pattern this app leans on does not
exist there in the same form), watched folders, telemetry of any kind, and
automatic media uploads during local conversion.

See `docs/CHANGELOG.md` for the versioned history and `docs/userguide.md` for
the user-facing documentation.
