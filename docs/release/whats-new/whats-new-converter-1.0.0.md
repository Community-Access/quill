# What's new in Quill Converter 1.0

Quill Converter changes a sound or video file's format on your own computer
and was built for screen readers from the first line. Optional online services
are separate from local conversion.

## Unreleased updates in development

These changes are not a claim about existing public downloads. Live AI and
Auphonic testing and manual screen-reader verification remain outstanding.
Manual keyboard and NVDA/JAWS/Narrator verification of the new local document
and single-image workflows has not yet been completed.

- **Local document conversion** (File > Convert documents Locally,
  Alt+Shift+F5) uses the installed Pandoc to convert one or more documents
  without uploading them. Each file's outcome and resource warnings appear in
  Conversion Report; existing files are never replaced. PDF input and output
  are not supported; Pandoc does not read PDFs or perform OCR. Scribe for
  Documents is a separate online alternative that sends files only after
  approval. Stop waits for an in-progress Pandoc file to finish before stopping.
- **Single-image conversion** (Convert > Convert an image,
  Ctrl+Alt+Shift+I) converts one image per run with installed Pillow formats.
  It asks before losing animation frames or transparency and never replaces
  the original or an existing output. HEIC/HEIF require optional pillow-heif
  support and an encoder; the verified 1.8.1 lossless path preserves and
  verifies alpha. Manual screen-reader and keyboard verification remains
  pending.
- **Picture-and-sound video** (Ctrl+Alt+Shift+Y) creates an H.264 MP4, with a
  YouTube-sized 1920 by 1080 default and optional zoom and waveform.
- **Optional AI Picture Maker** lets you describe a picture, review it, ask
  questions, generate revisions and choose one. Its review is fallible and a
  revision is a fresh generation. Picture generation requires an OpenAI or
  Gemini API key, not just a signed-in ChatGPT subscription; requests require
  approval, may cost money and do not send audio.
- **Advanced Options** adds PCM representations and source-PCM matching for
  supported inputs and outputs. Join requires an explicit depth. Named
  conversion presets let you reuse your choices.
- **Auphonic** adds credit warnings, output quality choices, expanded programme
  tags, production reports, more sound controls and a short paid audition of
  a selected file.
  These changes still need live-service and screen-reader verification.
- **AI Usage**, under **AI > Accounts and Usage**, offers **Open Billing** for
  known provider billing pages without claiming an unknown balance.

## Converting

- **Add files with Alt+A**, or copy them in File Explorer and press Ctrl+V. Choose a format in Convert to (Alt+T) and press Ctrl+Enter. Your original is never changed.
- **34 formats out, 82 in**, each spoken with what it is for, such as "M4B audiobook". The list only offers what this computer can really write.
- **Video stays video**: MP4, MKV, WebM, MOV and more, with presets named for the result. A film's described-audio track comes through.
- **Convert with Quill Converter** on the File Explorer right-click menu puts every file you selected into one queue.
- **Convert from URL (Ctrl+U)** takes a video, a playlist or a channel.

## Documents

- **File > Convert Documents with Scribe for Documents (Alt+Shift+F6)** converts scanned and badly made documents through Pneuma Solutions' service, with your say each time. Results go to Converter's output folder; the jobs are in Scribe Conversions (Alt+Shift+F7).

## Hear it first

- **Effects** are named for the problem they solve: Clean up speech, Podcast ready, Audiobook ACX ready, Night listening and more. Custom Effects (Ctrl+E) changes one thing at a time.
- **Preview (Ctrl+P)** plays fifteen seconds through the chosen format and
  built-in effects; Hear Original (Ctrl+Shift+P) plays the same section.
  Preview does not apply Exact OptiLab broadcast polish.

## Chapters

- **Chapter marks (Alt+K)** keeps each file's chapters, reads a chapter list you wrote beside the file, finds them at the pauses, or adds one every so many minutes.
- **Join into One File (Ctrl+J)** makes a folder of chapters one audiobook, and Split by Chapters (Ctrl+Shift+S) goes the other way.
- **The Chapter Workbench (Ctrl+H)** renames, splits and merges chapters with a player.

## AI, if you want it

- A new AI menu (Alt+I) does nothing until you use it. Choose Your AI (Ctrl+Shift+F8) picks the free AI, your ChatGPT subscription or your own key.
- **Will This Play on My Device? (Ctrl+Shift+D)** asks which device and says what to convert to if the files will not play.
- **Make This Right for My Player... (Ctrl+F3)** starts one conversion from a sentence, after telling you exactly what it will do. It needs GitHub Copilot or Codex.
- File-advice AI gets file details, not folders or the sound. Picture Maker
  sends picture instructions and the generated picture for review after
  approval; it does not send audio. Safe Mode turns AI off.

## Also in 1.0

- **Reasons, not error codes.** The Conversion Report (Ctrl+R) says why a file failed in words you can act on.
- **File Properties (Alt+Enter)** says what is inside a file, and the drive it is on.
- **Process with Auphonic (Ctrl+Shift+A)** if you have an account. Nothing is sent until you confirm.
- Its windows stay sharp at 150 and 200 percent display scaling.
- Help > What's New (Ctrl+Shift+F1) opens the full changelog in your browser.

The full release notes: Help > Release Notes. Stuck? Help > Get Help from Support (Ctrl+Alt+F2), or support@community-access.org.
