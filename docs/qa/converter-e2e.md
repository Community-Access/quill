# Quill Converter end-to-end harness

The existing `scripts\converter_e2e.py` exercises the Converter's real local
engine, not its wx window. It generates speech, noisy and uneven speech, music,
chaptered audio, cover art, video, captions and corrupt input. Its local
checks cover formats, effects, presets, channels, clips, chapters, join, split,
previews and errors. Reports and outputs are kept for inspection and listening.

## Prepare the recordings

Ready-to-use synthetic files are in `standalone\converter\samples\inputs`.
The adjacent README identifies the intended test cases. The preparation
command below regenerates the same kind of corpus in a separate folder.

On Windows, with Python, Windows speech synthesis and the release FFmpeg and
ffprobe available:

```powershell
python scripts\converter_e2e.py --out build\converter-e2e --ffmpeg-dir <ffmpeg-folder> --prepare-only
```

The FFmpeg folder must contain `ffmpeg.exe` and `ffprobe.exe`; this harness uses
the supplied binaries rather than silently selecting a different FFmpeg on PATH.
Prepare generates all the local corpus, including video. It makes no network
requests. Use a dedicated output folder: existing generated inputs and reports
in that folder can be overwritten. If a folder already has different staged
FFmpeg binaries, choose a fresh output folder.

The `inputs` folder includes these MP3s:

- `auphonic-clean.mp3`: 40 seconds of repeated synthetic speech, mono; suitable
  for preset and transcript tests and the mono-channel regression.
- `auphonic-noisy.mp3`: the same kind of speech with hum, hiss and a level
  change; suitable for evaluating leveling and noise reduction.
- `auphonic-tagged.mp3`: speech with test artist and album tags, cover art and
  two chapters. `cover.png`, `auphonic-chapters.ffmeta` and `spoken-text.txt`
  provide the expected image, chapter titles and speech.

These are synthetic test recordings, not a substitute for real voices,
challenging recordings or human listening. An Auphonic production can incur
minimum-duration charges even for a short clip. Check the current plan and
transcription pricing before testing.

## Local regression checks

```powershell
python scripts\converter_e2e.py --out build\converter-e2e --ffmpeg-dir <ffmpeg-folder> --only 18
```

Area 18 compares the mean level of a mono speech recording before and after
Mono and Right channel conversions. A difference over 1.5 dB is a failure, so
the 6 dB level loss and silent Right channel in #2950 are visible. It does not
fix the product. Omit `--only` to run the full local suite; the existing areas
are 01, 02, 03, 06, 07, 10, 11, 13 and 16, plus 18. Some areas depend on
outputs of earlier areas, so use the full suite for a release assessment.

Review `report.md`, `report.html` or `report.json` in the output folder.
Listen to the saved before and after recordings; automated codec and loudness
checks cannot judge speech quality. Exact OptiLab's trimming and metadata
regressions (#2983) and long-recording fade-out memory (#3017) are not yet
covered by area 18.

## Live Auphonic checks

Each command below explicitly selects **one** production. It prints the
synthetic file and service, asks for `SEND`, then prompts privately for the API
token. The token is not accepted as a command argument or saved by the
harness. Cancel at the confirmation or leave the token empty to send nothing.
Processing and captions may use credits or cost money. There is no automatic
retry: after an uncertain start, inspect the account before trying again.
Live checks are unavailable when `QUILL_SAFE_MODE=1`.

To find a preset ID, this separate, confirmed read-only request lists the
account's saved presets; it does not upload or start a production:

```powershell
python scripts\converter_e2e.py --list-auphonic-presets
```

Use the same `--out` and `--ffmpeg-dir` options as above with each command:

```powershell
python scripts\converter_e2e.py --out build\converter-e2e --ffmpeg-dir <ffmpeg-folder> --only 17 --auphonic preset --preset-id <preset-id>
python scripts\converter_e2e.py --out build\converter-e2e --ffmpeg-dir <ffmpeg-folder> --only 17 --auphonic custom
python scripts\converter_e2e.py --out build\converter-e2e --ffmpeg-dir <ffmpeg-folder> --only 17 --auphonic transcript
python scripts\converter_e2e.py --out build\converter-e2e --ffmpeg-dir <ffmpeg-folder> --only 17 --auphonic metadata
```

The harness uses the same production runner as Converter. It checks the
returned audio and duration, the transcript and captions when requested, and
the artist, album, chapter titles and cover art in the metadata case. A pass
does not prove the sound is improved or the transcript is accurate: listen and
compare the text with `spoken-text.txt`. Separate runs preserve their outputs,
history and any pending-work record in `auphonic-runs`. If a run times out or
is interrupted, the production may still be running and consuming credits.
Check the isolated history or pending record and the Auphonic account before
restarting. Converter's Production History can refresh from the account; the
harness's isolated pending file is not Converter's own pending-work file.

The automated runner does **not** operate the Converter UI. Complete #2259 and
the Auphonic checks in `screen-reader-checks-2026-10.md` with the actual app
and NVDA, JAWS and Narrator as applicable. Include account and preset selection,
confirmation, cancel, progress, history, refresh and Download Again. Record
the build, screen reader and results without saving tokens or private audio.
