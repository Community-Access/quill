# Quill Converter Changelog

All notable changes to Quill Converter are recorded here, newest first. The
release notes (`release-notes-2.0.md`) tell the same story as a narrative; this
file is the itemized list.

Quill Converter runs the same conversion code as QUILL from the shared `quill`
package -- the app in `quill/apps/converter.py`, `converter_menu.py`,
`converter_actions.py`, `converter_chapters.py` and `converter_advanced.py`,
its windows in `quill/ui/converter_dialogs.py`, and the
engine under `quill/core/audio/` -- so a fix to the engine lands in QUILL's
Audio Studio at the same time. The `standalone/converter` folder carries only
the launcher, installer, icon and these documents.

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

- **Auphonic multitrack: a ducking track needs a track to duck under.** A mix with a ducking track and no foreground or automatic track is now refused before anything is uploaded, and Review and OK say why, instead of it being sent for Auphonic to ignore.

- **About recommends QuillVille.** When QuillVille is not on this computer, Help > About says that QuillVille installs and updates the whole QUILL family in one place, and a Get QuillVille button opens its download page in your browser. QuillVille is free and never required, and Quill Converter never asks for it anywhere else; once it is installed, the line and the button are gone. The same in every app in the family.

- **AI task notifications.** Choose whether a Windows notification tells you when an AI task needs your answer, stops or finishes while Quill Converter is in the background: Off (the default), Only when a task needs me, or Every finished turn. Choosing it brings the task back, nothing is spoken while you are in another program, and each one is also kept in the Notification Center. In Preferences, or in Choose Your AI.

- **Updates wait for unfinished AI work.** If an AI reply is still arriving, or you have typed a message to the AI and not sent it, Install and restart now does not restart Quill Converter. A box says what is unfinished, and the update is installed when you close the app.

- **Get Help from Support says how speech reached you.** The report has a new Speech route line: whether the last announcement went through your screen reader, through a Windows voice because no screen reader was running, or was not spoken and why. It never includes what was said. If a screen reader is running and Quill Converter cannot reach it, Notifications says so once, and Quill Converter still never starts a second voice over your screen reader.

The first public release of Quill Converter, for Windows x64: sound to sound,
video to sound and video to video, on your own computer. The app was first
built in July 2026 as an audio converter; that build was never published, and
everything it had is part of 2.0.0, along with everything below.

### F1 help and window IDs (2026-12-23 and 2026-12-24)

- **F1 answers for every control.** All 140 controls in Quill Converter's
  windows, check boxes and radio buttons included, have F1 help of their own.
  F1 reads the help for the control you are on first, then what the window is
  for.
- **The queue's context menu gives its window IDs back** when it closes, and
  so does a rebuilt menu bar. Earlier builds could run out of window IDs during a long session and show "Out of window IDs".

### Added in the latest testing build (2026-12-22)

- Advanced per-track Auphonic beta controls expose supported filtering, noise,
  breath and hum settings, loop/trim and keep-offset. Multi-edit keeps untouched
  settings. Account and production displays distinguish unreported credits and
  status; short or untrusted result downloads are refused. The selected-track
  preview plays a short local sample, including approximate gain and pan,
  without touching source files or using credits. Split Channels extracts a
  single multichannel stream into individual mono tracks in a separate folder.

- **A portable copy is told when only the installer is new.** When a newer version had no portable download yet, **Help > Check for
  Updates** told a portable copy of Quill Converter it was up to date. It now
  says the new version has only the installer, that the installer would set
  up a separate installed copy, and that nothing was changed. An installed
  copy is still offered the installer. An automatic check
  stays silent about it, as it does when there is nothing new.

### Added in the latest testing build (2026-12-21)

- **You choose where Auphonic (beta) results are saved, and how large an upload
  may be.** File > Preferences (Ctrl+,) gains an **Auphonic** box. **Auphonic
  results are saved** (Alt+R) offers a folder named after each file inside the
  output folder (as before, and still the default), beside each original file,
  or a folder you pick with **Choose the Auphonic Results Folder...** (Alt+C).
  It applies to sound and video results, to work fetched later from Auphonic
  Work Waiting and Production History, and it is the folder checked before
  anything is uploaded. Nothing is ever replaced: a taken name is numbered,
  such as "film (2).mp4". **Auphonic upload limit, in gigabytes** (Alt+U) sets
  the largest file sent, from 1 to 64; it stays 8 unless you change it, and it
  is Quill Converter's own guard, not a limit of Auphonic's.

- **Finished files from Studio, Radio and Cast.** QUILL Studio, Quill Radio
  and QUILL Cast each have **Process with Auphonic in Quill Converter...**
  (Alt+Shift+Q), which puts a finished file in this queue. Nothing is
  uploaded by the other app: you still choose **Process with Auphonic** here,
  and the confirmation still asks before every upload.

- **Programme information for Auphonic (beta).** **Tags, Cover and Chapter
  Marks** now holds the author, series or album, a short and a long description,
  an episode number and a website, sent with the production and listed in the
  confirmation and in Production History. They are for that production only,
  never remembered or saved in a preset. **Show only my presets** (Alt+Y) leaves
  Auphonic's own presets out of the list. In **Presets and Audition**, leveler
  strength, loudness measurement (program, dialogue or RMS) and hum reduction
  join the settings you can take over from a preset, and the audition player
  gains **Pause**, **Back 10 Seconds** and **Forward 10 Seconds**. Auphonic's
  names for the new fields have not yet been checked against a real account.
- **Compression, voice filtering method, more formats and a bitrate for
  Auphonic (beta).** In **Presets and Audition**, a single file or a batch can
  now take over the **Compression method** (Auto, Soft, Medium, Hard or off) and
  the **Voice filtering method** (High-pass filter, Voice AutoEQ, Voice AutoEQ
  with bandwidth extension or Studio Voice), as a multitrack track already
  could. Choosing **Studio Voice (beta)** asks first, in a window whose default
  is Cancel; it says the production uses your Auphonic credit and that Quill
  could not confirm what Auphonic charges for it. **Output format** gains
  **WAV, 24-bit** and **AAC, in an MP4 file**, and WAV now says it is 16-bit.
  A new **Output bitrate** list (Alt+B) offers rates for MP3, AAC and Opus,
  with **Use the format's default** first, which sends no bitrate. None of
  these has been checked against a real Auphonic account yet, so each is sent
  only when you chose it.

- **Auphonic checks the finished-files folder before sending anything.** If the
  folder cannot be created or written to, Process with Auphonic says so in one
  sentence and sends nothing, so no credit is spent on a result that could not
  be saved. If a production's waiting or history record cannot be saved, you
  are told once that the production continues but will not be listed in Work
  Waiting or History if the app closes.
- **Production reports and a longer history for Auphonic (beta).** Production
  History now keeps a plain-words report for each production that ended (how it
  ended, warnings, loudness measured before and after, processing time used),
  read once from Auphonic as it ends; **Production Report** (Alt+T) reads one on
  request. **Load Older** (Alt+D) adds the next 100 older productions from your
  account, **Download File...** (Alt+F) saves just one of a production's files
  with Save As and never over another file, and the list now keeps up to 1000
  productions. Auphonic's report fields have not yet been checked against a real
  account.

- **Video through Auphonic (beta).** Process with Auphonic now sends a video
  file whole, picture and sound, as a separate production, instead of refusing
  it. The **Send to Auphonic?** window says that the video itself is uploaded,
  how large each one is and at least how much credit it uses, and that
  Auphonic's terms decide how long it is kept; Cancel is still its default.
  **Output format** gains **Video, with the processed sound** when a video is
  queued. The upload is streamed and can be stopped, a file over 8 GB is
  refused before anything is sent, and Work Waiting and Production History say
  which productions were videos. A multitrack production still takes sound
  files only. Video has not yet been checked against a real Auphonic account.
- **Multitrack Tracks for Auphonic (beta).** In Process with Auphonic, a
  multitrack production now has a **Multitrack Tracks...** button (Alt+L): put
  the tracks in order (Alt+Up and Alt+Down), rename, remove or add them, set
  each track's role in the mix, gain, compression, leveler strength,
  denoising, pan, speech or music and start offset, and set the final mix's
  loudness and timing. Selecting several tracks changes only the settings you
  touch. A plain-words summary says what will be sent before anything is.
  The **Send to Auphonic?** window now defaults to Cancel.
- **Track timing and track files for Auphonic multitrack (beta).** When you ask
  Auphonic to line the tracks up, a track under about 70 seconds is named in
  the confirmation, because Auphonic needs about a minute of shared sound.
  After the production, the report says which tracks Auphonic shifted and by
  how much and which it could not line up, and whether it suggests Sync Tracks.
  **More Options** has **Save each track as** (Alt+K): every processed track as
  FLAC or WAV, unpacked safely into a new folder beside the final mix. Auphonic's
  timing report and track zip have not yet been checked against a real
  production.
- **Mix Locally for multitrack.** **Mix Locally...** (Alt+L) in Multitrack Tracks
  mixes the tracks on your own computer with FFmpeg and the same settings you set
  for Auphonic: roles, gain, ducking, compression, leveler, denoising, pan,
  offsets and a two-pass loudness target. No account, no upload, no credit, and
  it works offline. It is not Auphonic's result, and the window says what it
  leaves out. It can also save each processed track on its own.
- **Presets and Audition for Auphonic (beta).** **Presets and Audition...**
  (Alt+D) in Process with Auphonic changes a preset one setting at a time
  (use the preset's value, set your own, or turn it off) instead of replacing
  all of its processing, reads what a preset says, applies a saved multitrack
  preset by track name after showing which tracks match, and saves your choices
  as a new or updated preset after a consent screen. **Audition...** hears the
  first three minutes of every track as a separate, billed production with its
  own consent. Quill never deletes a preset or production from your account.
  None of this has been checked against a real account.

### Added in the last testing builds (2026-12-14 and 2026-12-15)

- **Auphonic is now a beta you switch on.** File > Preferences (Ctrl+,) has a
  new **Auphonic (beta)** checkbox (Alt+A), off unless you check it. While it
  is off, Process with Auphonic, Auphonic Work Waiting, Auphonic Production
  History and Auphonic Account are not in the Convert menu, their keys
  (Ctrl+Shift+A, Ctrl+Alt+A, Ctrl+Alt+H and Ctrl+Alt+Shift+A) do nothing, and
  Find a Setting or Command does not list them. Check it and they all come
  back at once, with no restart. Turning it off only hides Auphonic: your
  stored token, Production History and any waiting work are kept. If you had
  already used Auphonic here -- a token stored on this computer, a production
  in your history, or work waiting -- it starts on for you, so nothing you
  rely on disappears (2026-12-15).

- **Find a Setting or Command is on Ctrl+Shift+P**, the key that opens the Command Palette in every QUILL app; it was Ctrl+Alt+Shift+S (2026-12-14). **Convert > Preview Original**, which had Ctrl+Shift+P,
  is now Ctrl+Alt+O, O for original.

- **The queue has a row menu.** The Applications key, Shift+F10 or a
  right-click on a file in the queue offers File Properties, Remove from
  Queue, Move Up and Move Down, each showing its key (2026-12-14).
- **Suggest alt text works on your ChatGPT plan.** In **Review or suggest alt
  text...**, Suggest alt text now uses a signed-in ChatGPT subscription (AI > Accounts
  and Usage > Use My ChatGPT Subscription, Alt+F5) with a model that accepts pictures,
  after the same approval, which names your account, the model, the endpoint
  and the picture's fingerprint. No API key is needed; your own key still
  works. This is the family's one shared route, the one QUILL Scan and QUILL
  Capture use (2026-12-14).
- **More secure sites connect.** A site address with capital letters in its
  name now connects, and a site whose first address drops the connection is
  tried at its next address, the way a web browser does (2026-12-14).
- **Inspect the compared frames in QUILL Studio.** In **Compare pictures**,
  **Inspect in QUILL Studio...** (Alt+I) opens the selected frame in QUILL
  Studio's picture inspector, then the other frame when you close it.
  **Convert > Inspect Compared Frames in Studio...** (Ctrl+Alt+Shift+O) does
  the same for the last comparison, starting with the converted frame. A
  Studio already running is handed the frames. Nothing is described, captioned
  or sent by Quill Converter; everything after the handover is Studio's. If
  Studio is not installed, you are told so and offered a PNG copy of the
  selected frame instead. (#4154)

### In brief

- **Two downloads.** `Quill-Converter-Setup-Shared-2.0.0.exe` (the installer,
  Inno Setup 7, installs the shared QuillVille runtime if it is absent) and
  `Quill-Converter-Portable-2.0.0.zip` (unpack anywhere; settings stay in its
  own `data` folder).
- **Nothing downloads on first use.** FFmpeg and ffprobe, libmpv, yt-dlp and
  deno, mutagen and, when built, the OptiLab Core adapter are inside both
  downloads.
- **Sound and video.** 25 sound formats and 9 video formats out, 82 file types
  in.
- **Effects you can hear first.** Named effect recipes, Custom Effects, and a
  fifteen-second Preview beside Hear Original.
- **Chapters through every conversion.** Keep them, write your own beside the
  file, find them at pauses or every few minutes, or remove them; they land
  inside every format that holds them, and in a `.cue` sheet beside the rest.
  The Chapter Workbench edits them at the playhead.
- **Join and split.** Join into One File with a chapter per source; Split by
  Chapters, cutting wherever the Chapter marks choice says.
- **Check a video's picture first.** Compare one converted frame with its
  source, and save a safe, described copy of it.
- **Optional online help, each only when you ask:** Auphonic post-production (a work in progress),
  Scribe for Documents, an AI of your choosing, and uploads to your own
  WordPress site.
- **Right-click to convert** from File Explorer, many files at once.

The menus are File, Queue, View, Convert, AI, Help and Window, and every item
shows its key. The Quill Converter Keyboard Reference
(`keyboard-reference.md`) lists every key and every window's access keys.

### Formats

- 34 output formats: 25 sound (MP3, M4A, M4B, Opus, Ogg Vorbis, FLAC, WAV, AAC,
  AIFF, Apple Lossless, WMA, CAF, AC-3, E-AC-3, MP2, WavPack, TTA, MKA, WebM
  audio, M4R, Speex, AMR narrowband, AMR wideband, AU, Wave64) and 9 video (MP4
  H.264, MP4 H.265/HEVC, MKV, WebM VP9, MOV, AVI Xvid, WMV, MPEG-2, Ogg
  Theora).
- Every format is labeled with what it is for, for example "M4B audiobook --
  remembers your place in book players".
- Reads 82 file types: 52 sound (everyday, lossless and archival, film and
  broadcast, phone and telephony, older and specialist, and tracker music) and
  30 video.
- The format list is filtered to what the bundled FFmpeg can actually write,
  so a batch never fails for a missing encoder.
- Format constraints are handled instead of failing: a format that only
  accepts certain sample rates (AC-3, E-AC-3, MP2, Opus, WebM audio, Speex,
  AMR) gets the nearest one it accepts; AMR is forced to mono; lossless formats
  ignore a bit rate.
- The format catalogue lives in `quill/core/audio/formats.py`, one table per
  question.

### Video

- Converting a video to a sound format keeps its sound; to a video format keeps
  it a video.
- Video presets named for the result: Same quality (recommended), Phones and
  the web up to 1080p, Smaller file up to 720p, Smallest file up to 480p, and
  Change the container only (fastest, copies the streams; effects cannot
  apply, and you are told so).
- MP4, MKV, MOV and WebM keep every audio track, such as a described-audio
  track or a second language. MKV keeps subtitle tracks.
- A sound file queued for a video format is skipped, and the summary says why.
- Video files are encoded one at a time, since each encoder already uses every
  core.
- H.264 and H.265 video are encoded on the graphics chip when it has a video
  encoder (NVIDIA NVENC, Intel Quick Sync, AMD AMF), which is usually faster
  than the processor alone. Each encoder is tried once per session on a test
  picture; a real encode that fails is retried on the processor, and the card
  is not used again that session. No setting.
- The sound format and the video format each remember their own last preset.

### Compare the converted picture

- **Convert > Compare Converted Picture...** (Ctrl+Alt+P), in every build:
  type a moment in seconds, and Quill Converter encodes up to two seconds
  from there with your settings, on your own computer, and opens **Compare
  pictures** on the converted frame. The arrow keys switch to the source
  frame and back; Tab reads each one's measured dimensions, frame rate,
  duration and tracks. Ctrl+Enter stops the sample while it is made.
- The frames are shown in the family's picture panel, the same one QUILL Scan
  and its Picture Maker use: it fits the window as the window is resized, and
  it is never a Tab stop. It is there for anyone looking with you; the
  measured properties beside it already say what it shows.
- The seconds box refuses "nan", "inf" and negative times, which it used to
  pass on, with "Enter a time in seconds, 0 or more."
- **Save selected picture as PNG...** keeps a frame for another app, at most
  960 pixels wide. File Properties (Alt+Enter) reports expected track losses
  before converting and the measured properties of the finished file after.
- **Save safe copy of selected frame...** makes a new PNG with black
  rectangles over anything private, fresh pixels and none of the original's
  metadata. Your own short text and extended description can be embedded in
  it, off by default.
- **A safe frame copy's words go where other apps look** (2026-12-09). Embed
  this reviewed text writes the IPTC Alt Text and Extended Description
  (Accessibility) fields, the description photo apps show, and a note that
  you approved it in Quill Converter, through the same code QUILL Studio and
  QUILL Scan use. The saved copy is opened again and every field checked
  before it is published.
- **Copy picture with description...** (Alt+C in the safe copy review, Alt+W
  in the Alternative text window) copies the safe copy so its alternative
  text arrives as alt text in Word, Outlook or a web editor. One list chooses
  the format: the picture with its description as alt text, a bitmap, PNG,
  the description as text, the picture as a file, or all of them at once.
  You hear once which was copied; a decorative picture copies with empty alt
  text. Nothing is sent (2026-12-09).
- **Review or suggest alt text...**, from the safe copy, starts with
  **Purpose of the picture** (Alt+P): Informative, Decorative, Functional,
  Image of text or Complex, in the W3C images tutorial's order. Decorative
  means its alternative text is empty on purpose, so screen readers skip it;
  nothing is sent to AI, and the words already written are kept, read only,
  until another purpose is chosen. Each purpose steers what the AI writes:
  Functional says what the picture does, Image of text gives its exact words
  and only the ones it can read, and Complex gives the point in the shorter
  lengths and the detail in the long description (choosing it moves the
  length to Long). Then come four editable lengths (Concise, Short, Medium,
  Long), text-file export, and one optional paid suggestion request, which
  needs your consent to the selected PNG, the named provider and separate API
  billing.
- **Revise this copy with AI...** asks for a change to a non-sensitive still
  and shows the result as a separate candidate to compare, save as a new PNG
  or discard. Its description needs a fresh review.

### Effects and preview

- An Effects choice on the main window with named recipes: No effects, Clean
  up speech, Podcast ready, Audiobook ACX ready, Clearer voice for listening,
  Louder dialogue for films and TV, Night listening, Music streaming loudness,
  Broadcast standard EBU R128, Remove electrical hum, Reduce background noise,
  Remove long silences, Bass boost, and Custom.
- Custom Effects (Ctrl+E): every switch on one page -- rumble, hum, noise,
  remove long silences, de-ess, voice clarity, bass, treble, dialogue boost,
  compress, speech leveling, night mode leveler, peak limiter -- plus a
  loudness target (-16 podcast, -20 ACX, -14 music, -23 EBU R128), gain,
  playback speed, fade in and out, and keep from / keep until. It opens seeded
  with the current recipe.
- New processing in the shared catalogue: hum removal, noise reduction,
  de-essing, voice clarity, bass and treble boost, dialogue boost, speech
  leveling, and music and broadcast loudness targets.
- Effects apply to the sound of video conversions too.
- Preview (Ctrl+P) plays fifteen seconds of the highlighted or first file
  exactly as it will sound after conversion -- encoded in the chosen format with
  the chosen effects, then decoded. Preview Original (Ctrl+Alt+O, the Hear
  Original button) plays the same fifteen seconds untouched. Both start a
  quarter of the way in, at most 30 seconds, and pressing again stops. Each
  preview's sound file is removed when it is done, and starting a second
  preview never lets the first one play on.
- Play Preview also estimates, in the status bar, how long the whole queue
  should take and how large it should be.

### Chapters

- A Chapter marks choice on the main window (Alt+K) says where the converted
  files' chapters come from: Keep each file's own chapters (the default); Use
  the chapter list beside each file; Find chapters at the pauses (a pause of
  two seconds or more, chapters at least 20 seconds long); A chapter every 5,
  10, 15, 30 or 60 minutes (Part 1, Part 2...; a last piece under a minute
  joins the one before); or Remove all chapters. It is remembered.
- Chapter lists you write yourself, for any format: beside the source, with
  the same name, `name.chapters.txt` (lines such as `0:00 Welcome`,
  `1:30 Questions`, `1:02:05 Summary`), `name.cue`, `name.chapters.json`
  (Podcasting 2.0), `name.labels.txt` (Audacity labels), or `name.txt` when it
  parses as a chapter list (a transcript is ignored). A file with no list keeps
  its own chapters.
- Where chapters land: FFmpeg writes them inside MP3 (ID3 CHAP and CTOC), M4B,
  M4A, Apple Lossless, M4R, MP4, MOV, MKV, MKA, WebM, WebM audio, Opus and
  WMA/WMV. Ogg Vorbis, FLAC, Speex and Ogg video get CHAPTER001 /
  CHAPTER001NAME comments, written with mutagen. Every other format (WAV,
  AIFF, WavPack, AC-3, the AAC stream, MP2 and the rest) gets a `.cue` sheet
  with the same name beside the converted file.
- Keep from / Keep until trim the chapters to the kept part and shift them to
  start at zero.
- Chapter Workbench (Queue > Chapter Workbench..., Ctrl+H, or the Chapter
  Workbench button) opens the highlighted MP3, M4B or M4A in the Audio
  Studio's Chapter Workbench: a player, rename, split at the playhead, set a
  start to the playhead, merge, find chapters at silences, import and export
  chapter lists (Audacity labels, CUE, timestamps, Podcasting 2.0 JSON, CSV),
  the five Book details fields plus All tags... (the Tag Editor), Save (MP3 in
  place, tags only; an M4B or M4A in place when only tags changed, as a new
  file, lossless, when chapters did) and split into files. Other formats are
  told the chapter-list route, or to convert to M4B or MP3 first.
- libmpv, the mpv playback engine, is bundled in the installer and the
  portable zip as the Workbench's player, for exact seeking.
- Preview and Preview Original ignore chapters.

### Join and split

- Join into One File (Ctrl+J): the whole queue, in order, into one sound file,
  with one chapter per source, named from its title tag or a tidied file name
  ("01 - Intro" becomes "Intro"). The chapters go inside every format that
  holds them, MP3 included, and into Ogg/FLAC comments or a `.cue` sheet for
  the rest. Files of different sample rates and channel counts join cleanly.
  A finished Join names the file and its folder.
- Split by Chapters (Ctrl+Shift+S): one file per chapter, into a folder named
  after the source inside the output folder, named "01 - Chapter title" and
  tagged with the title and track number. It follows the Chapter marks choice:
  "A chapter every 30 minutes" cuts a long recording into 30-minute files,
  "Find chapters at the pauses" cuts at the pauses, and a chapter list beside
  the file cuts exactly where it says. With Remove all chapters chosen, Split
  uses each file's own chapters and says so.

### The queue

- **An empty queue says how to fill it.** While nothing is queued, a **Getting
  started** line before the list says "Nothing to convert yet. Add Files
  (Ctrl+O) chooses audio or video files, or Add Folder (Ctrl+Shift+O) brings a
  whole folder.", and the window opens with focus on it. It goes as soon as
  something is queued (FUX-09).
- **The queue is kept.** The files and folders you leave in the list are
  there at the next start, in the same order, and opening the app never starts
  a conversion. A moved file or a disconnected drive stays in the list as
  "(missing)" and can still be removed.
- Paste files copied in File Explorer with Ctrl+V (a text box still pastes
  text), and drag and drop onto the queue.
- Reorder with Alt+Up and Alt+Down; Remove from Queue (Ctrl+Delete); Clear
  Queue (Ctrl+Shift+Delete).
- **File Properties** (Alt+Enter): length, size, container, bit rate, tags,
  each video, audio and subtitle track, cover art, and chapters, read by
  ffprobe in the background, so a large file or a slow drive never locks the
  window. It ends with the drive the file is on: its letter or network share,
  label, kind and file system, then its capacity, used space with the
  percentage, and free space, in File Explorer's units with the exact bytes
  beside them. A drive that cannot be read is one plain line, and the rest
  still shows.
- **Edit Tags (Queue > Edit Tags..., Ctrl+T).** The Audio Studio's Tag
  Editor, shared into Quill Converter: every tag of an MP3, M4A, M4B or MP4
  over five pages, and the cover art, written into the file without touching
  the sound or the chapters. Other formats are refused in words rather than
  risk damage.
- **F1 on a row of the queue** says, after a conversion, what that file
  converted to, why it failed, or that it was skipped when you stopped. On a
  folder it counts its files, and after Split by Chapters it says how many
  parts.
- Documents added to the audio queue are left out, in the same sentence that
  says what was added, with where documents go instead.

### Converting, stopping and the result

- Convert (Ctrl+Enter or the Convert button) becomes Stop while running. Stop
  is immediate: the file being encoded is stopped too and its unfinished
  output removed (FFmpeg writes to a temp file that only a finished encode
  moves into place). A Join stops part way through a file too, and saves
  nothing.
- **Only one job at a time.** While a link is being read or files are being
  checked for Auphonic, Convert waits, instead of starting a second job that
  Stop could not reach.
- Progress is counted inside each file from FFmpeg's own progress report, so a
  one-file batch of a long audiobook or film is not silent until it ends. It is
  announced at 25, 50 and 75 percent; the status bar and tray tooltip update
  about once a second with the percentage and, once it can be estimated, the
  time left ("Converting Book.m4b: 42 percent, about 3 minutes left";
  "Converted 3 of 10, 47 percent overall").
- A progress bar ("Progress:", named "Conversion progress") sits under the
  action buttons and fills with the same count. It is not in the Tab order; the
  status bar says the same in words.
- **The end of a run says where.** "Converted all 12 files into the folder
  Converted in Music." One file names the file it made. Failed files are
  named, with their folders when two have the same name.
- **Stop says what is left.** "Stopped. Converted 2 of 4 files into the folder
  Converted in Music; they are kept. 2 files were not converted, and nothing
  half-finished was left behind."
- **Help > Activity...** (Shift+F9) keeps each result, with Open Folder, and
  **Help > Repeat Last Result** (F9) says it again. Activity's Retry converts
  only the files that failed or were not reached, to the names they would have
  had. Joins and Auphonic results are kept there too.
- Conversion Report (Ctrl+R) lists every file with the settings used, whole
  paths, a plain-language reason for each failure, and any note on a converted
  file (where its chapters went, captions left out), with a Copy All button.
- Failures are explained in plain words -- no track of the needed kind, file
  not found, damaged file, access refused, drive full, tracks that cannot be
  copied into the container, settings the encoder refused, copy protection, an
  unreadable codec, no sound track -- followed by FFmpeg's own last line.
- Open Output Folder (Ctrl+Shift+F) and Open Output Folder When Done
  (Ctrl+Shift+W, a check item).
- Cover art is carried into the converted copy where FFmpeg drops it: MP3,
  M4A, M4B, M4R, FLAC, Ogg, Opus and Speex.
- **Overwrite never replaces the file you are converting.** With "If a file
  already exists" set to replace, converting into the same folder in the same
  format gives the new copy a numbered name instead of replacing the original.
- **Exit says how far a conversion got.** Exiting while a batch converts asks
  "Converting 5 files: 3 finished, 2 left. Stop and exit?", and says that the
  finished files are kept, the one being converted is removed, the rest are
  not converted, and your original files are not changed. Closing the window
  really exits, and a conversion you leave is stopped properly.

### Advanced Options and Preferences

- View > Advanced Options (Ctrl+Alt+V), a check item, shows or hides an
  Advanced section in the main window and moves focus to its first control;
  whether it is shown is remembered. It holds Bit rate (size and quality),
  Sample rate, Channels, Bit depth, If a file already exists (number the new
  one, skip or replace), Broadcast polish (OptiLab Core: Podcast Leveler,
  Stream Polish, Smooth Limiter; disabled when the build lacks it) and "Look in
  subfolders too" (on by default). Each starts on its neutral choice.
- **File > Preferences...** (Ctrl+,) holds Open the output folder when a
  conversion finishes, Show Advanced Options in the main window, and the
  **File > Preferences > App Sounds Play On...** button, with a Find a setting
  box at the top.
- Format, presets, effects, custom effects, keep from and keep until, the
  Chapter marks choice, the Advanced Options and the output folder are
  remembered between runs, in `converter.json` in the data folder.
- **Choices that could not be saved are reported.** If Quill Converter cannot
  write its settings file (it is locked, or the folder is read-only), Activity
  says so with Retry and Open Folder, and Converter never says your choices
  were saved. The queue is reported the same way.
- **Damaged settings cannot break startup.** Infinite, non-numeric and
  overflowing values fall back field by field to the safe default.

### Converting from a link

- Convert from URL (Ctrl+U, or From URL... on the main window) takes single
  videos, playlists and YouTube channels (`quill/core/audio/url_collections.py`,
  `quill/apps/converter_url.py`). The link is read first without downloading
  anything; a playlist or channel opens Download a Playlist or Channel: only
  this video or the whole playlist, how many (a channel is newest first and
  defaults to 25), which channel section (Videos, Shorts, Live streams -- only
  those that exist), published within a week, month or year, and Skip videos
  already downloaded from here.
- Files are numbered in order (a channel's by date), tagged with the playlist
  or channel as album and a track number, and join the queue, ready for
  Ctrl+Enter with the choices already on the window. Failures are listed in
  the report, long runs pause between videos, and Stop is immediate.
- With no Output folder set, converted downloads go to Downloads\Converted (a
  playlist or channel into its own folder there) rather than the temporary
  folder the download sits in, and the temporary files are removed when Quill
  Converter closes.
- yt-dlp, and deno, its JavaScript runtime for YouTube, are bundled in both
  downloads. Unavailable in Safe Mode.

### Documents, with Scribe for Documents

- **File > Convert Documents with Scribe for Documents...** (Alt+Shift+F6)
  converts PDFs, pictures of text, Office files and ebooks through Scribe for
  Documents into Word, accessible HTML, tagged PDF, EPUB, DAISY, MP3 or
  braille. Several files go one after another with one consent. The results
  go to the Output folder, or a Converted folder beside the first document.
- **The document jobs are in Conversions on This Computer** (File > Scribe for
  Documents, Alt+Shift+F7), not the audio queue, which never moves while a
  document converts.
- **Next Steps' Add to the Converter Queue** puts Scribe's MP3, or a DAISY
  book's audio, in the audio queue, as a second step you choose. DAISY audio
  keeps natural reading order, so track 2 follows track 1 rather than track
  10.
- File > Scribe for Documents also holds Documents in My Scribe Account,
  Scribe Status, Repeat Last Scribe Message and Scribe for Documents Options.

### Auphonic, when you want it online

- **A work in progress in this version.** Auphonic has not yet had its full
  test with a real Auphonic account, so the menu row reads Process with
  Auphonic (Work in Progress) and the confirmation says so before anything is
  sent.
- **Process with Auphonic** (Convert menu, Ctrl+Shift+A). If you have an
  Auphonic account, it sends the queue's sound files for post-production and
  saves the results back under your output folder, without Auphonic's
  website: as separate productions, or one multitrack production with a track
  per file in queue order. Check your account and load your presets without
  uploading anything, keep the preset's processing or choose Quick cleanup or
  Custom processing, and keep the preset's outputs or choose MP3, AAC, Opus,
  FLAC or WAV.
- One confirmation lists every file that will be sent and every one that will
  not, and why, and every choice, before anything is uploaded; Cancel sends
  nothing. Progress, Stop (Ctrl+Enter) and the report (Ctrl+R) work as they do
  for a conversion, a failed file does not stop the rest, and nothing is ever
  overwritten.
- **Convert > Auphonic Work Waiting...** (Ctrl+Alt+A) fetches a production
  Auphonic started after Stop, a lost connection or closing the app. **Resume
  All** resumes every production in the list, not only the highlighted one
  (FUX-05).
- **Convert > Auphonic Production History...** (Ctrl+Alt+H) lists every
  production you have sent, newest first, with its status, files and results
  folder. **Refresh from Auphonic** (Alt+R) brings the statuses up to date and
  adds ones you made elsewhere; **Download Again** (Enter) fetches a
  production's results once more, numbering the new copy; **Open Folder**
  (Alt+O); and **Remove from List** (Alt+M, or Delete) forgets it here only.
  The list keeps up to 200 productions.
- **Convert > Auphonic Account...** (Ctrl+Alt+Shift+A) says whether you are
  signed in, shows the credits left and the plan, and signs in (storing a
  token only if Auphonic accepts it) or out. If Windows will not store or
  remove the token, the window says so, and never says "Signed in" or "Signed
  out" when that did not happen. A late answer never overwrites a newer one,
  and an answer after Sign Out cannot sign you back in.
- **Tags, Cover and Chapter Marks...** (Alt+M in Process with Auphonic): an
  artist and album that replace the files' own tags, a JPEG or PNG cover image
  (up to 10 MB), and, for one production, chapter marks typed one a line.
- **More Options...** (Alt+O in Process with Auphonic): Custom processing with
  your own loudness target, peak limit, leveling, filtering, noise reduction
  strength and method (including keeping only the speech), **Reverb
  reduction** and **Breath reduction**; **Also save as**, a second output
  format; **Make captions and a transcript**, an SRT caption file and a
  plain-text transcript in one of seven languages; and **Generate chapters and
  show notes**, chapter marks and show notes (a subtitle, a brief and a long
  summary, and tags) written by Auphonic, for paying Auphonic accounts.
- A remembered preset that is no longer in your account is named, and the
  account default is selected instead.
- The API token is the one the Audio Studio uses, kept in Windows Credential
  Manager. Nothing contacts Auphonic until you ask, and Safe Mode turns all of
  this off. Converting itself is still entirely on your computer.
- Not yet checked against a live Auphonic account: the field names for the
  account's plan and credits, the production list, the cover upload, the
  custom-processing and speech-recognition settings, and the caption and
  transcript formats. They were built from Auphonic's published API and tested
  with recorded answers.

### AI, if you want it

- **An AI menu (Alt+I)**, laid out as in every QuillVille app: the ways to
  ask; what this app's AI does; Which AI Am I Using and Choose Your AI; and an
  **Accounts and Usage** submenu with Use My Own AI Key, Use My ChatGPT
  Subscription, AI Usage and the Privacy Agreement. Quill Converter signs in
  on its own, as QUILL Converter, and keeps its choice in `converter-ai.json`.
  An AI line in the main window says which AI is in use; Enter on it opens
  Choose Your AI.
- **Ask** (Ctrl+Shift+8) carries the queue's file details, the Convert to
  choice and the last conversion's report. The AI gets the text File
  Properties shows -- file names, never folders -- and never the sound.
- **Will This Play on My Device?** (Ctrl+Shift+D) asks which device, reads the
  queued files and asks the AI whether they will play, and what to convert
  them to if not. An empty queue sends nothing.
- **Make This Right for My Player...** (Ctrl+F3) is an agent task: say what
  you want and the AI reads the queue's details, checks the formats this
  computer can write, and starts one Convert, Join into One File or Split by
  Chapters job, after asking first. It needs an AI that runs tasks; with
  another AI the item says "(needs an AI that runs tasks)" and sends nothing.
- **Check AI Description...** (Alt+Shift+F3) sends one small sample picture that
  comes with Quill Converter, nothing of yours, to the AI in use after asking, and
  checks the description names its three shapes and colours. The result is said
  once and kept for the diagnostic bundle. The same command is in QUILL Studio and
  QUILL Scan.
- **AI picture text arrives as plain words.** Alternative text drafts and
  every other AI description of a picture have any Markdown (stars for bold,
  hashes for headings) and invisible characters removed before they are
  shown, spoken, copied or saved, so a screen reader reads the words and not
  the markup.
- **Your own key is not only OpenAI.** Choose Your AI's own-key row names
  every service it can use: OpenAI, Google Gemini, Anthropic Claude,
  OpenRouter, Ollama Cloud, a service of your own, or Ollama on this computer,
  which is free and sends nothing.
- **A key that cannot be saved says so.** When the file holding your saved
  keys is locked or damaged, Use My Own AI Key says "Your key was not saved"
  and why, instead of reporting success, and a failed save never costs your
  other saved keys. A damaged key file is kept aside rather than overwritten
  (#2427, #2353).
- Safe Mode refuses everything in the AI menu.
- Broadcast polish in Advanced Options has no access key: Alt+I is the AI
  menu, and every other letter in its name was already taken.

### WordPress

- **File > Upload to WordPress...** (Ctrl+Alt+W) puts files Quill Converter
  made into your site's Media Library, through the same code QUILL uses. A file
  already on the site is offered rather than uploaded twice, progress is
  spoken, and the finished web addresses are on the clipboard. You connect your
  site once, in QUILL or QUILL Lite. Unavailable in Safe Mode.

### Out of the way, and easy to find

- A tray-resident, single-instance window with focus on the queue at launch.
  **Minimize to Tray** (Ctrl+W) hides it and brings it back.
- **No show and hide key until you choose one.** **File > Show and Hide
  Key...** (Ctrl+Alt+Shift+H) lets you type one, or leave it empty for none,
  and refuses a key any QuillVille app uses as a command or as its own show and
  hide key, in one sentence naming the app. Somebody who had Ctrl+Alt+Shift+C
  from a test copy is moved to none and told once.
- **Find a Setting or Command** (Help menu, Ctrl+Shift+P) searches every
  menu at once and runs the row you choose.
- **Your own sounds, where you want them.** The **App Sounds Play On...**
  button in **File > Preferences...** offers System default, None (no sounds), or any sound card or
  headset by name. After a change one sound plays on the new card. If that card
  is unplugged the sounds play on the system default until it is back, and
  Quill Converter says so once. **Alt+Shift+M** turns Quill Converter's sounds
  off and back on, and **File > App Sounds** shows a check mark while they are
  on. "Share these choices with my other Quill apps" keeps them in step. Your
  screen reader is never moved. Asked for on QUILLVille by Rick Lewis.
- **Two sound schemes.** Ink, the default, and VS Code Signals, the
  accessibility signal sounds from Visual Studio Code, used under the MIT
  licence. Choose in the Sound Scheme window of QUILL or QUILL Lite.
- **Sharp text at any display scaling.** Quill Converter handles each
  monitor's scaling itself, so text stays sharp at 125, 150 and 200 percent and
  on monitors with different scaling. Setting the environment variable
  `QUILL_DPI_UNAWARE` to `1` turns this off, for diagnosing a display problem
  (#1702).
- The Window menu: Ctrl+Tab, Ctrl+Shift+Tab and Ctrl+1 to Ctrl+9 move between
  Quill Converter's open windows.

### Help and support

- The Help menu matches Quill Radio's and QUILL Lite's: Help for This Window
  (F1), User Guide (Ctrl+F1), Release Notes (Shift+F1), What's New
  (Ctrl+Shift+F1, opens this changelog), Product Requirements (Alt+Shift+F1),
  Keyboard Shortcuts (Ctrl+Alt+K), Activity (Shift+F9), Repeat Last Result
  (F9), Get Help from Support (Ctrl+Alt+F2), Get FFmpeg (Ctrl+Alt+F), Check
  for Updates (Ctrl+Alt+U), Release Channel and About (Alt+F1).
- Keyboard Shortcuts is a read-only list of every menu key. The Quill
  Converter Keyboard Reference, a document beside the user guide, adds every
  window's access keys.
- Get Help from Support writes to support@community-access.org through your
  own mail program. There is no GitHub token and no GitHub path.
- F1 help for every window: what the window is for, then the focused
  control.
- The user guide is in chapters, each opening with what it covers and closing
  with what you learned and where to go next. Quill Converter has no speech
  engine and does not transcribe; the guide points to QUILL Transcribe and
  QUILL for that.

### Installer, portable and updates

- The installer (Inno Setup 7) installs the shared QuillVille runtime if it is
  absent, then the app, with Start Menu entries and the documents. Its choices
  -- a desktop icon (off by default), the File Explorer entry (on) and
  launching when done (off) -- are real Windows checkboxes that announce
  checked and not checked.
- The File Explorer checkbox, checked by default, adds "Convert with Quill
  Converter" to the right-click menu for every audio and video type the app
  reads, per user, removed on uninstall. `.ts` is left off because it is
  commonly a TypeScript file. Selecting many files and choosing the entry
  queues them all in one window: a second launch hands its files to the
  running one and brings it forward.
- **The portable ZIP unpacks into one `QuillConverter` folder** with
  forward-slash paths, under any unzipping program. It is made with Windows'
  own tar rather than PowerShell's Compress-Archive, whose backslash paths some
  unzippers turned into flat files. It keeps settings in its own `data`
  folder next to the app, and starts from a folder with a space in its name.
- **When Quill Converter cannot start, it says so.** `QuillConverter.exe`
  keeps a launch log (`data\logs\launch.log` beside a portable copy;
  `%APPDATA%\Quill\logs\QuillConverter-launch.log` for an installed one) and,
  when the engine exits with an error, opens one plain message a screen reader
  reads on its own: "Quill Converter did not start", the reason in words,
  where the log is, and the support address. Opening `QuillConverter.exe`
  from inside the zip is recognised and explained.
- **About and Check for Updates name the Converter you installed.** The
  installer and the portable copy write `quill-app-version.ini`, so an
  installed Converter never reports the version of the shared runtime's code.
  About shows the version and build; a fix shipped without a new version
  number is the next build, which Check for Updates offers.
- Check for Updates offers Quill Converter's own downloads, the same kind you
  have, installer or portable. **Help > Release Channel...** chooses Stable,
  Beta or Dev.
- Every release build checks its version against what is published.
- Web requests made through the shared HTTP client name Quill Converter.
- QUILL's own "Convert with Quill" Explorer entry opens Quill Converter.
- The tile icon is drawn by the family generator, `scripts/build_app_icons.py`.
- The headless `quill convert` command runs the same engine.

### Fixes found before release

- **Mono no longer goes quiet by accident.** Mono conversion keeps a
  one-channel source at its expected level.
- **Fade-out no longer buffers the whole converted file** when its output
  length is known; long recordings no longer take their full decoded size in
  memory.
- AIFF and AU output are written big-endian, as those formats require; AIFF
  output failed before.
- WAV, Wave64 and CAF at 32-bit are real 32-bit floating point.
- A preset or Advanced setting a format cannot accept no longer fails the file
  half way through a batch.
- Loudness effects no longer hand FFmpeg's internal 192 kHz on to the output:
  WMA refused it, and FLAC stored it. A loudness target now writes 48 kHz
  unless you choose a rate.
- A video with no sound track, converted to a sound format, fails with the
  reason in words; before, FFmpeg quietly put the video itself inside the
  .m4a.
- MP2 (on its own, or inside an MPEG-2 video) is written at an MPEG-1 rate, so
  a 22 kHz source no longer fails at the default 192 kbps.
- A film whose captions cannot go into MKV (DivX bitmaps, broadcast
  teletext) converts without them and says so, instead of failing. A Flash
  video whose sound declares an unnamed channel layout converts.
- File Properties shows the title and artist of Ogg, Opus and Speex files,
  which keep their tags on the sound track rather than the file.
- Closing stops the background check for files sent from another window, so
  it can never fire into a window that is gone.

### Licences

- FFmpeg's licence (GPLv3) and source offer ship beside `ffmpeg.exe` in both
  downloads, and the build and the installer stop if either is missing.
  mutagen's licence is in the shared runtime.
- Installed editions use the QuillVille Runtime, which includes PyMuPDF 1.28.2
  under AGPL-3.0 through the shared GLOW dependency; Converter does not itself
  expose GLOW. Its exact source, and that of every other GPL, LGPL or AGPL
  part, is published with each release. Portable editions leave GLOW, and with
  it PyMuPDF, out. The shared runtime also bundles Pygments, which the notices
  list. See Licences and Notices.

## Planned, not released

- Studio's consolidated plan proposes an accessible project-to-Converter
  round trip with capability checks, batch outcomes and optional transcription
  through the shared speech stack. The plan does not add transcription to the
  standalone Converter or promise support for every file.
