# Speaker finding with Nemotron-3: implementation tracker

The plan of record is [speaker-finding-nemotron-prd.md](speaker-finding-nemotron-prd.md), written on 2026-12-16 from a day of measurements. Its section numbers are cited below as "PRD 5.2" and so on.

This file is the **progress log**. Every item is checked off in the same commit that lands it, so anyone, person or AI, can pick the work up from the last item checked. Started 2026-12-16 by Claude Code for Jeff.

## How to pick this up

1. Run `git log --oneline -- docs/design/speaker-finding-nemotron.md` to see the commits of this program. Each commit message names the tracker item it lands, for example "T3".
2. Read the first unchecked item below. Each item names its files, its tests and its definition of done.
3. Before each commit, run the item's tests and the fast checks:
   - `ruff check <files>`
   - `ruff format --check <files>`
   - `mypy quill\core quill\io`, scoped, never unscoped
4. Before pushing a milestone, also run `pytest -q` (authoritative) and `python -m quill.tools.platform_report`.
5. Markdown under `docs/` must be committed with its `.html` and `.epub` renderings. CI's `check_docs_artifacts.py` enforces this. Render one file exactly as `scripts/release_readiness.py` does:
   - HTML: `pandoc X.md -f gfm+smart -t html5 -s --template docs/pandoc/quill-accessible.html5 --metadata pagetitle=... -o X.html`
   - EPUB: `pandoc X.md -f gfm+smart -t epub3 --metadata identifier=... -o X.epub`, with `SOURCE_DATE_EPOCH` set
6. House rules that bite here:
   - no torch, ever
   - system Python only, no virtual environments
   - `quill/core` stays wx-free and mypy-strict
   - new exceptions inherit `CodedError`
   - each file keeps its existing line-ending style

## Reference material outside the repository (Jeff's machine)

- `C:\demo\speaker-test-kit\`: the working scripts (`nemotron3_reference.py` is the proven port; `corpus_bench.py` is the benchmark).
- `C:\demo\paul.txt`: the 80-minute episode with speakers found by Nemotron-3 and words by Whisper large-v3-turbo.
- The model files used in testing, pinned as in PRD 5.3, were downloaded to a scratch folder. Phase 2 downloads them through Speech Models like any model.

## Decisions taken while implementing (newest last)

- **2026-12-16, onnxruntime arrives as a pinned wheel, not through pip.**
  - **Why:** the shared QuillVille runtime and the portable bundle carry no pip (`quill/core/speech/yt_dlp_update.py` explains this), and they exclude onnxruntime (`standalone/runtime/quillville-runtime.spec`). The full QUILL installer bundles onnxruntime already, through the `ocr` group.
  - **What:** where `import onnxruntime` fails, the Nemotron speaker model's download also fetches the onnxruntime 1.32.0 wheel for this Python (cp311 to cp314, win_amd64) from files.pythonhosted.org. It is pinned by size and SHA-256 and verified by `download_verified`. Only the `onnxruntime/` package and its `.dist-info` are unzipped into `engine-packs/onnxruntime`, which `activate_engine_packs` adds to `sys.path`.
  - **Checked:** on 2026-12-16 the extracted cp314 wheel imported and loaded the model with only numpy present (flatbuffers, packaging, protobuf and sympy blocked), so the wheel's other declared dependencies are not needed at run time.
- **2026-12-16, the old speaker models stay, as the fallback** (PRD 5.8). New downloads are offered the Nemotron model.

## Items

### Phase 2a: the port (PRD 5.2, Appendix A)

- [x] **T1** `quill/core/transcription/sortformer.py`:
  - `log_mel` (computed per chunk)
  - `SpeakerCache`
  - `diarize`
  - `dominant`
  - `voice_spans`
  - `open_session`, with a `config.json` constants check
  - `SortformerUnavailable` and `SortformerFailed`, both `CodedError`s
  
  Tests in `tests/unit/core/transcription/test_sortformer.py`, with pinned `.npy` fixtures generated once from the proven reference. Also an AST check that it imports no torch, transformers or nemo.

### Phase 1: cleanup for the old pipeline (PRD 5.6, Appendix C)

- [x] **T2** Add `fold_small_voices` and `smooth_short_flips` to `quill/core/transcription/speakers.py`. Wire them into `file_speakers.find_speakers`, using TitaNet voice prints when it can and folding by talk time when it cannot. They must never fold below a user-given count. Tests included.

### Phase 2b: download, runtime, notices (PRD 5.3, 5.4, 4.5, 4.6)

- [x] **T3** `quill/core/speech/onnxruntime_pack.py`:
  - pinned wheels
  - `onnxruntime_available()`
  - `install_onnxruntime()`, blocked in Safe Mode
  - the pack folder added to `engine_install._known_pack_dirs`
  
  Tests, plus the network egress row text.
- [x] **T4** Catalogue entry `SPEAKER_FINDING_NEMOTRON` in `model_catalog_speakers.py`, plus:
  - `quill/assets/licences/OpenMDW-1.1.txt`
  - NVIDIA's pinned model card
  - `model_store.download` fetching onnxruntime when needed
  - `model_store.remove` and `speaker_model()` knowing the new id
  - `speakers_ready()` true with either model
  
  Tests included.
- [x] **T5** Third-party notices: the two entries of PRD 4.5 in `docs/legal/THIRD_PARTY_NOTICES.md` and its renderings, `THIRD-PARTY-NOTICES-QUILL.txt`, and the per-app notices that ship Find speakers.

### Phase 2c: speakers first (PRD 5.1, 5.5)

- [x] **T6** `file_speakers.plan_speakers` and `FileTranscriber._run` (built as `speakers_first.py`):
  - run Nemotron first
  - cut phrases at speaker changes (`pieces`)
  - carry the speaker into each `Phrase`
  - number speakers in order first heard
  - follow the fallback order and its sentences
  - merge down to a user-given speaker count
  - keep cloud units to one speaker
  - progress share and stage order
  - Stop during the speaker pass
  
  Tests included.

### UI (needs the accessibility lead's review first)

- [x] **T7** Find speakers offer and Speech Models:
  - offer the Nemotron model
  - a new row in Speech Models
  - help text, the estimate and the old row's wording
  
  The accessibility lead reviews first. Regenerate the F1 help reference if any help text changes.

### Proof

- [x] **T8** A real-model test, skipped unless the model is installed: the corpus benchmark from PRD 7.2. Run it here with the model and record the numbers in this file.
- [x] **T9** All gates green, then push:
  - `pytest -q`
  - ruff
  - scoped mypy
  - `platform_report`
  - check_docs_artifacts
  - the house pre-push checks

### Phase 3: rename and merge speakers (PRD 5.7)

- [x] **T10** Design reviewed by the accessibility lead, then built as shared UI in the transcript views of QUILL, QUILL Lite, Cast and Transcribe.

### Later (not in this program)

- [x] **T11** Retire the old pipeline (PRD 5.8). Done early, on 2026-12-17, before any release; see the log below.
- [ ] **T12** Words: hint the engine with the feed's title and hosts, and recognise whole speaker turns (PRD 9 and 9a).
  - 2026-12-17, branch `speaker-t12-whisper-hints`, **code done, docs and review open**. Built:
    - Whisper with names in four optional tiers: a CTranslate2 engine plus a pinned ctranslate2 wheel;
    - Cast's hint (show, episode, people) and My Words in every app;
    - grouping of one voice up to 28 s.
  - Measured in PRD 9b. Not measured: the distil and turbo full runs were stopped at the usage limit.
  - 2026-12-17, issue #4614, branch `t14-whisper-turns`: **whole speaker turns.** With speakers found, Whisper with names hears one speaker's whole turn at a time, in pieces of at most 28 s cut at the widest pause (`quill/core/windows_dictation/whole_turns.py`). Phrase times still come from the voice detector. A piece that ends early is heard again in halves. Without speakers it keeps the 28 s one-voice units. Other engines are unchanged.
    - The name test, Whisper small with the hint, through QUILL's own engine: Nahum 26, Habakkuk 38, "profit" for prophet 0. It took 12.5 minutes for the 80.6-minute episode, against 22.3 with 28 s units. Details are in PRD 9b.
    - 38 or 39 for Habakkuk: 38 is small with the hint phrase by phrase (and whole turns), and 39 is with one voice up to 28 s.
    - Not measured: whole turns with Distil-Whisper large-v3 and large-v3-turbo. Those runs were stopped at the deadline.
  - Still open:
    - the user guides, changelogs, release notes and what's new;
    - the accessibility lead's review;
    - mirroring the models to assets-v1, which needs Jeff's go.
- [ ] **T13** Port fidelity against NVIDIA's torch code (PRD 7.2), on a machine outside QUILL.

## Progress log

- 2026-12-16: tracker and PRD added (T0).
- 2026-12-16, **T1 done.** `sortformer.py` and 38 tests. On real audio (10-minute podcast clip A) the module matched the proven reference:
  - features identical
  - probabilities within 0.0003, the rounding of the stored copy
  - the main speaker the same in all but 1 of 60,001 frames
  - 14 s to run on 4 threads
  
  Fixtures `tests/unit/core/transcription/fixtures/sortformer_reference.json` were generated by the reference script. Two changes from the reference: features are computed one chunk at a time, and a voice print is kept per speaker for `merge_to_count`.
- 2026-12-16, **T2 done.**
  - `fold_small_voices` and `smooth_short_flips` added to `speakers.py`.
  - `label_transcript(..., keep_at_least=, voice_print=)` runs them before numbering.
  - `find_speakers` gives it the person's count and, on the real path, `real_voice_printer`: TitaNet small through sherpa-onnx, worked out only for phrases the fold looks at. Stretches shorter than 0.5 s get no print.
  - Checked by hand with TitaNet small on clip A: the same host scored 0.74, the two hosts -0.03.
  - 12 new tests; the 75 existing speaker and transcription tests are unchanged and passing.
- 2026-12-16, **T3 done.**
  - `onnxruntime_pack.py` pins the four win_amd64 wheels, cp311 to cp314; the hashes come from PyPI's JSON, and cp314 was downloaded and matched.
  - It unzips only `onnxruntime/` and its `.dist-info`, reusing `yt_dlp_update._install_wheel`, which has the path-traversal guard and swaps the package in atomically.
  - The pack folder is registered in `engine_install._known_pack_dirs`.
  - The egress row `core/release_assets.py::_download_resumable` is extended.
  - 9 tests.
  - **Environment note for whoever runs gates here:** under the Bash and PowerShell tools on this machine, tests that start a subprocess, such as `test_gate_entry_points.py` and `test_check_docs_artifacts.py`, sometimes fail with WinError 6 or 50, "handle is invalid". That is the tool's null stdin, not the code. `python -m quill.tools.network_egress_audit` passes when run directly, and CI runs these tests normally.
- 2026-12-16, **T4 done, with one part moved.**
  - **The catalogue entry:** `SPEAKER_FINDING_NEMOTRON`, folder `speaker-finding-nemotron`, holds four pinned files:
    - `onnx/model_quantized.onnx` and its `_data` file, kept in an `onnx/` subfolder as in the repository
    - `config.json`
    - NVIDIA's `README.md` at commit `52a43267…`, as the notice of origin
    
    It keeps `kind=SPEAKER_KIND`, so Speech Models treats it like the older pair: no Use button, never offered as a speech engine. `SPEAKER_MODELS` lists both, newest first, and `speaker_model()` knows both ids.
  - **After the download:** `speakers_nemotron.finish_download`, called at the end of `model_store.download`, writes the OpenMDW-1.1 agreement beside the files and fetches onnxruntime where it is missing.
  - **The agreement:** stored as `quill/data/notices/nemotron-diarization/OpenMDW-1.1.txt`, which the pyproject `quill/data/notices` mapping ships. Its page names the publisher, "Copyright The Linux Foundation", which settles PRD 4.4's open question.
  - **Moved to T6:** `speakers_ready()` becoming true with either model waits for T6, so this commit never sends the old path a model it cannot run.
  - 13 tests; all 142 speaker-related tests in the tree pass.
- 2026-12-16, **T5 done.** The notices are generated from `quill/data/third_party/components.json`, the single source of truth, by `python -m quill.tools.build_third_party_notices --write`; `--check` is the gate.
  - **Three entries added:**
    - `recording-speakers-nemotron`: OpenMDW-1.1, on request from upstream
    - `sortformer-port`: Apache-2.0, bundled, with the Hugging Face copyright lines
    - `onnxruntime-python`: MIT, on request from upstream
  - **The licence:** `OpenMDW-1.1` added to the catalogue's licences, with its text in `quill/data/third_party/licenses/OpenMDW-1.1.txt`.
  - **Regenerated:** the family notices (`.md`, `.txt`, and the `.html` and `.epub` rendered with the house pandoc settings), `THIRD-PARTY-NOTICES-QUILL.txt`, and the Cast, QUILL Lite and Transcribe notices.
  - **Tests:** 56 legal, notices and site-link tests pass.
- 2026-12-16, **T6 done.** Speakers first lives in `quill/core/windows_dictation/speakers_first.py`, not in a `plan_speakers` in `file_speakers.py`. `begin_speakers_first` is the plan.
  - **When it runs:** Find speakers is on, no test diarizer is given, and `nemotron_ready()` (files plus onnxruntime). Otherwise it returns `None` and the older pair runs after the words, unchanged.
  - **What it does:**
    - decodes once into one array
    - runs `sortformer.diarize` with Stop between chunks
    - takes `dominant`, then `merge_to_count` to the person's count
    - hands the same array to the words in 30 s pieces
    - wraps the segmenter in `_Cut`, which uses `speaker_pieces`, so every `Segment` carries its slot. `Segment.speaker` is new, default -1.
  - **Labelling:** at the end, `label_transcript(..., cleanup=False)` labels from the cut pieces' exact spans. The 4 percent fold and flicker smoothing are for the older model only; they would undo a quick reply the newer model hears.
  - **Cloud:** an OpenAI unit is flushed when the speaker changes, so no request holds two people.
  - **Progress and stages:** the speakers take the first 20 percent (`FIRST_SHARE`) and the words the rest. The stages are "Finding speakers", then "Transcribing".
  - **When the model fails:** the words still run and the notice is `NEWER_MODEL_FAILED`. The error's text never reaches the notice; only its type goes to the log. Stop is still a stop.
  - **`speakers_ready()`:** now true with either model (the T4 deferral), so the shared speech provider also gets speakers first through `FileJob`.
  - **The voice detector:** moved from `file_transcribe.py` to `file_segments.py`, so the transcriber shrank from 599 to 546 lines instead of crossing the 600-line cap.
  - **Tests:** 9 in `tests/unit/core/test_speakers_first.py`; the 1,660 dictation, transcription and speech tests pass.
  - **End to end on the real model:** clip A (10 minutes, two hosts), with the real decoder, Silero and Moonshine, took 29 s in all and found 2 speakers. "Welcome to the talking scripture, I'm Mike" / "And I'm Bryce" split exactly at the handover. The script is `e2e_first.py` in the scratchpad; T8 makes it a test.
- 2026-12-16, **T8 done.** `tests/unit/core/test_speaker_nemotron_real.py` builds the same conversations as `test_speaker_models_real.py`, labels them the way the product does (`dominant`, then `merge_to_count`, then `speaker_pieces`, then `label_transcript(cleanup=False)`), and skips unless `nemotron_ready()`.
  - **Recorded here**, with the model staged under `QUILL_DICTATION_DOWNLOADS`, over every set of the six English readers:

    | Voices | Sets | Mean | Worst |
    |---|---|---|---|
    | 2 | 15 | 91.7% | 75.0% |
    | 3 | 20 | 91.7% | 83.3% |
    | 4 | 15 | 91.7% | 87.5% |

  - **Thresholds:** 85 percent for pairs and 80 percent for the three- and four-voice sample.
  - **The count:** a known count of 2 never yields more than two labels.
  - **Time:** 3 tests in 11 s.
- 2026-12-16, **T7 done**, after the accessibility lead's review. That review was of the proposal, before any code; every point was taken.
  - **Speech Models:**
    - Rows come from `dictation_model_text.speaker_rows()`. The Nemotron row is always there; the older pair's row appears only where it is whole or partly downloaded, so it can still be removed.
    - The list's help names the rows rather than counting them.
    - The finished sentence comes from `speaker_downloaded()`, so the verb agrees with the name: "is" for Nemotron, "are" for the older pair (`PLURAL_SPEAKER_MODELS`).
    - The dialog is 598 of its 600 lines; the logic lives in `dictation_model_text.py`.
  - **Consent:** where onnxruntime must come too, `confirmation()` names it with its size, source (PyPI, pypi.org) and MIT licence, and the size line includes it.
  - **Partial downloads:**
    - Files without onnxruntime are not `complete()`. The row says "Partly downloaded; Download adds onnxruntime", Download stays enabled and Remove works.
    - A failed onnxruntime step is a `ModelDownloadError` sentence that names the missing part ("... downloaded, but onnxruntime, which it needs, did not."), so the UI never says "Find speakers can now be used".
    - `speakers_ready()` needs both the files and onnxruntime.
  - **The offer** gets the Nemotron model. It mentions the 17 MB only when onnxruntime is actually missing.
  - **Other wording:**
    - `NOT_DOWNLOADED`, `SPEAKERS_UNAVAILABLE` and `speakers_missing_sentence` are now singular.
    - The check box help gives no figures that could go stale; it says "the estimate below says how many".
    - The estimate follows the model that will run: the newer one when ready or when neither is, else the older one.
  - **Docs:**
    - F1 reference regenerated.
    - The QUILL guide (chapter 9) and Cast's guide are updated and re-rendered.
    - The release notes are history and stay as they are.
    - Cast's `userguide.epub` had pandoc-version churn in the working tree before this; re-rendering it is part of this commit.
  - **Tests:** new ones cover the older row's visibility, consent naming onnxruntime only when needed, "complete" meaning files plus onnxruntime, verb agreement, and the per-model estimate. 205 docs, menu and help gate tests pass.
  - **Known gap (small):** Cancel Download is not seen during the onnxruntime part (about 17 MB, seconds on most connections), because `install_onnxruntime` takes no `should_cancel`. Logged as **T7b** below.
- [x] **T7b** Pass `should_cancel` from `model_store.download` through `finish_download` to `install_onnxruntime` and `download_verified`, so Cancel Download stops the onnxruntime part too.
- 2026-12-16, **T7b done.** `model_store.download` passes `should_cancel` to `finish_download`, which passes it to `install_onnxruntime`, which passes it to `download_verified`. A cancel comes back as `DownloadCancelled`, never as a failure, so Speech Models says "stopped; Download carries on". 3 new tests.
- [x] **T12a** (added 2026-12-16, asked for by Jeff) Speaker navigation that uses the exact timings, plus release notes, changelogs and what's new for all four products.
- 2026-12-16, **T12a done**, after the accessibility lead's review of the proposal; every point was taken.
  - **Speakers List (Ctrl+Shift+F)** in the transcript reader, beside Sections List (F is this speaker, Ctrl+Shift+F every speaker).
    - One row per speaker, in the order first heard: name, talk time, share of the talking, turns, and when first heard.
    - Enter goes to that speaker's **next** turn after the caret. It wraps to their first and says "Back to Mike's first turn."; it says nothing else, because the line read gives the name.
    - A filter hiding the chosen speaker is cleared ("Showing all speakers.").
    - One speaker: "Mike is the only speaker." None: "This transcript has no speaker labels."
    - The arithmetic lives in `quill/core/transcription/speaker_list.py`:
      - talk time is a speaker's own paragraphs and asides, so overlapping speech counts for both;
      - shares are whole percent, with "under 1 percent" and "over 99 percent" at the edges, never adjusted to add to 100.
  - **Where Am I (W)** ends with the turn's length ("..., 2 minutes 10 seconds long") when timed.
  - **Docs:**
    - The keyboard reference is regenerated.
    - The reader tables and a "Who talked, and for how long" paragraph are in the QUILL, QUILL Lite, Cast and Transcribe guides.
    - The changelogs (QUILL, QUILL Lite, Cast, Transcribe) gained a dated section; the release notes and the what's-new pages were corrected from the 42 MB pair to the new model. Everything is re-rendered, the combined guide books are rebuilt, and the site is synced.
  - **Tests:** 11 in `test_speaker_list.py`, 2 in `test_transcript_reader.py`; 421 reader tests pass.
  - **T9 gates:**
    - ruff: clean on the tracked tree.
    - mypy (scoped): clean.
    - `platform_report`: 62 of 62.
    - Full suite (parallel): 53,397 passed. Every one of its 54 failures and errors passed when rerun serially, except `test_repo_layout`'s root-Markdown check, which fails only because of Jeff's untracked notes files at the repository root.
- 2026-12-16, **T10 found already met** by the shared transcript reader (`quill/ui/transcript_reader_commands.py`, used by QUILL, QUILL Lite, Cast, Transcribe and Radio):
  - **F2 Rename Speaker** names the speaker on this line everywhere in the transcript and keeps the name for next time.
  - **Merge:** typing a name another speaker already has offers to merge the two, behind a No-default confirmation (`edit.merge_speakers`, which joins adjacent turns that now share a speaker).
  - **Tests:** `test_reader_choices_and_merge_require_confirmation`.
  - **Not built:** PRD 5.7's optional name suggestions, now **T10b**.
- [x] **T10b** (optional) In Cast, offer the feed's `podcast:person` hosts as suggestions in the Rename Speaker box, never applied silently.
  - **Where to start:** `rename_speaker` in `transcript_reader_commands.py` uses `prompt_for_text`, and the episode's people would come from Cast's feed parser.
  - **Before building:** the accessibility lead reviews it first, since it changes the box from a text field into a combo box. QUILL must get the same ability (the Lite-never-ahead rule).
- 2026-12-17, closing out what can be done now:
  - **T10b was already built.** `quill/ui/podcasts/recording.py` `people()` passes an episode's `podcast:person` names to the transcript reader. Rename Speaker offers them as "Use an episode credit", never applied silently (`transcript_reader_commands.rename_speaker`).
  - **T11 waits on purpose.** It retires the old pipeline one release *after* this ships; nothing has shipped yet. (Superseded the same day: Jeff asked for it now, so it was done early; see below.)
  - **T12 is issue #4595.** File transcription runs the sherpa recognizers, which take no prompt (`PROMPT_UNSUPPORTED`). An engine decision has to come first, and PRD section 9 marks it out of scope.
  - **T13 cannot be done on this machine.** It needs NVIDIA's torch code, and torch is banned here. Run it on a machine outside QUILL.
- 2026-12-17, **T11 done early**, on branch `t11-retire-old-speakers`. Jeff asked for it before the Cast build ("we don't need them any longer"). It was safe because the old pair arrived on 2026-12-16 (#4471, f85dcd7ee) and no published release contains it, so nobody outside a test build can have it.
  - **Removed (about 510 lines of product code, net):**
    - `post_passes.py`: `build_diarizer`, `speaker_model_paths`, `speaker_turns`, `Turn`, `label_spans`, `SPEAKERS_ADOPTED` and `SPEAKERS_FOLDER`. `speakers_ready()` is `nemotron_ready()`.
    - `file_speakers.py`: the post-hoc path (`real_diarizer`, `real_voice_printer`, `find_speakers`, `speaker_step`, `SpeakerFindingError`, `SPEAKERS_FROM`) and `label_transcript`'s cleanup. It went from 365 lines to about 160.
    - `transcription/speakers.py`: `fold_small_voices`, `smooth_short_flips` and `as_voice_spans`. Nothing else used them.
    - `file_transcribe.py`: the `speaker_step` call and the `diarizer` field. Find speakers always runs speakers first. Without Nemotron the words are kept, and the notice says how to get it.
    - `model_catalog_speakers.py`: `SPEAKER_FINDING` as a download, its measured constants, `PLURAL_SPEAKER_MODELS` and the older branch of `speaker_minutes`.
    - `scripts/bench_post_passes.py`: the `speakers` subcommand.
    - The notices: the `recording-speakers` component. MIT and Apache-2.0 are still used elsewhere, so no licence went.
  - **Kept, and why:**
    - `label_transcript`, `_filled` and `_with_notice`. Speakers-first labels with them, and `_filled` gives an uncovered phrase its neighbour's voice.
    - A minimal retired record, `EARLIER_SPEAKER_FINDING`, so Speech Models can find a copy a test build downloaded and remove it. `speaker_model()` does not return it. `model_store.download` refuses it. Retry ignores it.
  - **Ported:** the Gemini overlap matcher (`gemini_speaker_match.py`) now uses `file_speakers.nemotron_diarizer()` rather than the old pair.
  - **Speech Models:** the old row appears only where its files are. It reads "Earlier speaker finding models: Replaced by Speaker finding (Nemotron). 42 MB. Downloaded, not used." Download and Use are disabled, and the dialog never starts on it.
    - Remove asks "Remove the earlier speaker finding models? Find speakers no longer uses them. QUILL and QUILL Lite share these files, so this frees 42 MB for both." No is the default.
    - Then the progress field changes silently and focus returns to the list before Remove is disabled. The selection is restored, because wxMSW's `SetString` re-inserts the row. One announcement follows, after the focus move: "Earlier speaker finding models removed. 42 MB freed."
    - The accessibility lead reviewed every string before it was written. All seven points were taken.
    - The removal lives in `quill/ui/dictation_retired_speakers.py`, so the dialog stays under the default cap (598 to 597 lines).
  - **Tests:**
    - The real-voice helpers moved to `tests/unit/core/speaker_conversations.py` before `test_speaker_models_real.py`, `test_speaker_models_catalog.py` and `test_speaker_cleanup.py` were deleted.
    - New regression tests: Find speakers without Nemotron offers Nemotron and never uses the old pair, even when its files are whole on disk (`test_file_speakers.py`, `test_speaker_download_path.py`, `test_transcribe_find_speakers.py`); the row is remove-only, and the default selection is never the old row (`test_speech_models_retired_row.py`); and the retired record is never downloaded or retried (`test_speaker_models_retired.py`).
  - **Docs:** the "older models still work" and "you need only one" text is gone from the QUILL guide (chapter 9), and from the QUILL, QUILL Lite, Cast and Transcribe changelogs. The release notes and the what's-new pages were already clean.
    - The QUILL Lite guide (chapter 9) and the Transcribe user guide still described the old pair throughout, so their Find speakers steps now match the QUILL guide's.
    - The Cast user guide never mentioned the old pair. The Cast README's "two models, 42 MB" now says one model, 121 MB.
    - Each says once that a copy from a test build can be removed in Speech Models.
