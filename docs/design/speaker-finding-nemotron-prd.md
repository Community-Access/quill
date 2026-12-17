# PRD: Speakers first. Nemotron-3 speaker finding for every QUILL transcript

| | |
|---|---|
| For | Codex, implementing in the QUILL repository (`C:\QUILL`, branch `main`) |
| Owner | Jeff Bishop |
| Written | 2026-12-16, from a full day of measurements on this PC |
| Status | Ready to build. The decision is made, the code is proven, and the licence has been read. |
| Self-contained | **Yes.** Everything Codex needs is in this file: evidence, design, pinned files and checksums, licence obligations, drafted notices text, acceptance tests, and the complete working reference code in the appendices. No other file needs to be shared. |

---

## 0. One-paragraph summary

QUILL's Find speakers invents people and merges people. On an 80-minute two-host podcast it reported **6** speakers. On recordings with three or four voices it got only about **70 percent** of turns right. It also gives a whole transcript line to one person even when two people speak in it. NVIDIA's **Nemotron-3-Diarization** (released 2026-09-23, licence OpenMDW-1.1, no login needed) runs on the CPU through **onnxruntime plus about 200 lines of numpy**: no torch, no GPU, no account and no upload. With it, the same podcast gives **2** speakers with no tuning, the known-answer tests reach about **93 percent** of turns right with two to four voices, and the speaker pass finishes an 80-minute episode in **87 to 125 seconds** (more than 35 times faster than real time). The design also flips the order: **find the speakers first, then write the words**, cutting phrases wherever the speaker changes, so no line can hold two people. This PRD specifies that change for the shared transcription code used by QUILL, QUILL Lite, QUILL Cast and QUILL Transcribe, in three shippable phases.

---

## 1. Background: how Find speakers works today

The shared local file transcriber (`quill/core/windows_dictation/file_transcribe.py`, `FileTranscriber._run`) does this:

1. It decodes the recording to 16 kHz mono blocks. It splits speech into phrases with Silero voice activity detection (`_SileroSegmenter`) and recognises each phrase with the chosen engine (Whisper, Moonshine, Parakeet, Nemotron speech and others). The words go through `_Writer` into `Paragraph` and `Phrase` objects (`file_transcript.py`). When Find speakers is on, it keeps every decoded block in `kept`.
2. After all the words are written, `speaker_step` (in `file_speakers.py`) announces `FINDING_SPEAKERS` and calls `find_speakers`. That function concatenates the blocks and runs `real_diarizer`, which is built in `post_passes.build_diarizer` as sherpa-onnx's `OfflineSpeakerDiarization`, configured as:
   - pyannote segmentation 3.0 (int8 ONNX, 1.5 MB, MIT)
   - NVIDIA TitaNet small voice prints (40 MB, NeMo terms)
   - `FastClustering` at threshold 0.8
3. `label_transcript` gives **each whole phrase** the voice that overlaps it most (`speakers.speaker_numbers`). It fills gaps from the neighbouring phrase and splits paragraphs where the label changes. Speakers are numbered in the order first heard.
4. Progress gives the words the first `SPEAKERS_FROM` share and speaker finding the rest. A missing model, an error or a single voice keeps the words and adds one sentence to the notice (`speakers_missing_sentence`, `STOPPED_WITH_ERROR`, `ONE_VOICE`).
5. The models are a `DownloadableModel` named `SPEAKER_FINDING` in `model_catalog_speakers.py`, pinned to a repository, commit, size and SHA-256. They are downloaded on request from Speech Models through `model_store` and `download_verified`, a path covered by the `core/release_assets.py::_download_resumable` row of the network egress audit.
6. `speaker_count` (2 to 8, or 0 for automatic) reaches the clusterer as `num_clusters`.

Cloud transcription (Azure, Gemini, OpenAI) has its own speaker labels and is **not** touched by this PRD. Published caption speaker names (`quill/core/podcasts/transcript_speakers.py`) are a different feature and are also not touched.

---

## 2. Evidence (all measured on 2026-12-16 on this PC: a 16-thread Intel CPU, no GPU)

### 2.1 Known-answer conversations (115 conversations, about 42 minutes of audio)

These were built from QUILL's own test corpus, `tests/corpus/dictation`: 10 LibriVox readers, 6 English and 4 Spanish. Each reader's clip is cut in two at its quietest point, and the halves are laid end to end with half a second of silence: A B A B for two voices, A B C A B C for three, and so on. All 45 pairs were used, every third triple (40) and every seventh four (30). Every turn's true speaker is known. The score is the share of turns right under the best one-to-one mapping, which is QUILL's own measure in `test_speaker_models_real.py`. Appendix D has the code.

| Method | 2 voices | 3 voices | 4 voices | Right count (2 / 3 / 4) | Typical error |
|---|---|---|---|---|---|
| **Cast today** (pyannote + TitaNet small, 0.8) | 88.3% | 70.0% | 72.5% | 38/45, 17/40, 21/30 | merges people (under-counts 37 times) |
| Today + cleanup (fold small voices) | 88.3% | 70.0% | 72.5% | same | the cleanup cannot un-merge |
| Today with WeSpeaker ResNet34 voice prints | 87.8% | 70.4% | 71.7% | 37, 17, 22 | merges |
| Today with 3D-Speaker CAM++ voice prints | 90.0% | 71.2% | 73.8% | 39, 19, 18 | merges |
| **Nemotron-3-Diarization** (8-bit) | **94.4%** | **92.9%** | **93.3%** | 36, 25, 16 | splits one reader into two (over-counts 33 times) |

What this shows:

- Changing the voice-print model moves results by 2 points at most. The weakness is the segment-then-cluster design, not the voice prints.
- Nemotron-3 errs in the opposite, cheaper direction. When it is wrong, it has usually split one person into two, and "Merge speakers" (phase 3) fixes that in one action. A merge by today's pipeline cannot be fixed by the user without retyping labels.
- Speed over the whole benchmark: Nemotron-3 113 s for 2,519 s of audio; today's pipeline 161 s.
- The Spanish readers scored as well as the English ones. The speaker finder does not depend on the language.

### 2.2 A real podcast: Talking Scripture, episode 400 (two hosts, Mike Day and Bryce Dunford, 80.6 minutes, produced intro)

| | Cast today | Today + cleanup | Nemotron-3 |
|---|---|---|---|
| Speakers found, full episode | **6** (the 4 extras together hold under 2% of talk time) | 2 | **2** |
| Speakers found, 10-minute clip at 0:00 | 3 | 2 | 2 |
| Speakers found, 10-minute clip at 30:00 | 4 | 2 | 2 |
| Speaker pass time, full episode | 290 s | 290 + 18 s | **125 s** (8-bit), **87 s** (full precision) |
| Talk-time split | 55.7 / 42.4 / 4 slivers | 57.0 / 43.0 | 57.1 / 42.9 |

The 20 minutes of clips held **4 phrases containing a hand-over between hosts**: at 0:24 in clip A, and at 6:48, 6:55 and 9:31 in clip B. Labelling whole phrases puts two people on one line every time. Cutting at Nemotron-3's speaker changes fixed all 4. Over the full episode, 17 phrases were cut at a hand-over.

With speakers first, the share of talk time given to the right person was 100.0% on clip A and 99.2% on clip B, with every phrase scored, hand-overs included.

Lesson learned the hard way: an earlier score skipped "uncertain" phrases and so hid the two-people-on-one-line problem. Score **every** phrase, and read the output, not only the numbers.

### 2.3 Precision and torch

- **Precision:** the full-precision file (398 MB) and the 8-bit file (121 MB) gave identical accuracy on all 115 conversations and both clips. The full-precision file ran about twice as fast on this CPU (29.5 s against 57.2 s for the 42-minute benchmark).
- **Torch:** torch would run the same network at full precision, so it would add nothing to accuracy. Torch stays banned for local speech, as it always has been.

### 2.4 What was tried and rejected

- **Other voice-print models with today's pipeline:** TitaNet large, WeSpeaker ResNet34 and CAM++, 3D-Speaker CAM++ and ERes2Net. None gained more than 2 points.
- **Re-clustering phrases with spectral clustering (NME-SC), or agglomerative clustering with a silhouette score:** it fixed the count on some clips and broke others.
- **The cleanup alone:** it fixes podcast over-counting (6 voices became 2) but cannot fix merging, which is the larger problem.
- **sherpa-onnx 2.0.4:** it has no Sortformer support. Pull requests #4032 and #4119 were open and unmerged on 2026-12-16.
- **NVIDIA Sortformer v1 and v2.1:** v1 is non-commercial (CC-BY-NC), and v2.1 runs only through NeMo and torch.

---

## 3. What Nemotron-3-Diarization is

- **What it is:** NVIDIA's Streaming Sortformer diarizer, "Nemotron 3 Diarization (General Access)", released 2026-09-23. It is a 31-layer Fast-Conformer encoder (hidden size 512) with a speaker head (hidden size 192) for **up to 8 speakers**.
- **What it outputs:** for every **10 ms frame**, eight probabilities, one per speaker slot, meaning "this speaker is talking now". **It produces no words.** It is a separate model from the speech engine and works alongside any of them.
- **Streaming design:** it reads audio in chunks (offline settings: 340 encoder frames, which is 27.2 s, plus 40 frames, 3.2 s, of look-ahead). It carries a **speaker cache** of 264 remembered embeddings plus a 40-frame FIFO. The cache is how it keeps "slot 2 is still Bryce" across a long recording, and it is what replaces clustering. Overlapping speech is allowed, since several slots can be active at once. Slots are filled in arrival order.
- **The ONNX graph** (from onnx-community, converted from NVIDIA's checkpoint) holds the network only. The audio front end (log-mel) and the speaker-cache logic live outside the graph. Those are the roughly 200 lines of numpy ported in Appendix A from Hugging Face transformers 5.27.1, which is Apache-2.0.
- **ONNX inputs:**
  - `input_features` [1, mel frames, 128] float32
  - `cached_embeds` [1, n, 512] float32 (cache plus FIFO, n may be 0)
  - `attention_mask` [1, n + chunk encoder frames] int64, all ones
- **ONNX outputs:**
  - `logits` [(n + chunk encoder frames) × 8, 8], at the 10 ms rate
  - `chunk_embeds` [1, chunk encoder frames, 512]
  - `silence_embeds` [512]
- **Memory:** modest. One session (about 125 MB of weights for 8-bit) plus a cache of at most 304 × 512 floats. Features for an 80-minute file are 483,600 × 128 float32 (about 250 MB), computed in blocks. Phase 2 should compute them per chunk to keep peak memory flat (see 5.2).
- **Limits:**
  - Above 8 simultaneous-in-the-recording speakers, quality falls; there are no ninth slots.
  - It occasionally splits one person into two.
  - NVIDIA's card lists Linux and NVIDIA GPUs as "preferred"; this study is the evidence that the CPU onnxruntime path on Windows works.

---

## 4. Licensing (researched 2026-12-16 from the primary texts)

This is a reading of the texts, not legal advice.

### 4.1 The model: OpenMDW License 1.1 (https://openmdw.ai/license/1-1/, last updated 2026-05-27)

- **Scope:** it covers "Model Materials": the model (architecture and parameters) **and all related artifacts**, including data, documentation and software. Both the weights and the ONNX conversion are under it. The onnx-community README states the same licence (`license: openmdw-1.1`) and adds no terms of its own.
- **Grant:** permission "free of charge, to deal in the Model Materials without restriction". It covers copyright, patent, database and trade-secret rights embodied in them. There is no field-of-use restriction, no acceptable-use policy, no commercial or non-commercial split, and no login or gate. The Hugging Face repositories are not gated, and the downloads worked without a token.
- **Our obligations when we distribute any portion,** which includes mirroring the files on GitHub Releases or bundling them in an offline build:
  - retain **a copy of the agreement**
  - retain **all copyright notices and other notices of origin** included in the Model Materials
  
  There is no requirement to mark changes, and no separate attribution clause.
- **Outputs:** the licence "does not impose any restrictions or obligations" on outputs. Transcripts and speaker labels are free of it.
- **Termination:** filing or voluntarily joining a lawsuit claiming the Model Materials infringe a patent **or copyright** ends all rights, unless it answers a suit brought against you first. QUILL has no such plans.
- **Warranty:** provided "AS IS". The recipient is "solely responsible" for clearing third-party rights and for due diligence.
- **NVIDIA's model card:** it states "Use of this model is governed by the OpenMDW License Agreement, version 1.1" and "ready for commercial or non-commercial use". Its ethics, bias, safety, privacy and explainability subcards are advisory ("should …"). The only binding-sounding line, "Abide by OpenMDW License Agreement, version 1.1", restates the licence. No export-control section was found.
- **Downloaded on request:** QUILL downloads the files on the user's request straight from Hugging Face, so QUILL does not itself distribute them in that path. **We still ship the licence and notices with the download**, because the same files may later be mirrored to QUILL's GitHub release assets (the house pattern for `release_assets`) or staged in the Offline Edition. The cost is nil, and it keeps all paths compliant.

### 4.2 The ported code: Hugging Face transformers, Apache-2.0

The source files of the port are:

- `models/nemotron3_diarization/modeling_nemotron3_diarization.py`: "Copyright 2026 The HuggingFace Inc. team".
- `models/nemotron_asr_streaming/feature_extraction_nemotron_asr_streaming.py`: same copyright.
- `audio_utils.py` (`mel_filter_bank`): "Copyright 2023 The HuggingFace Inc. team and the librosa & torchaudio authors".

The transformers repository has a `LICENSE` and **no `NOTICE` file**, checked through the GitHub API on 2026-12-16, so Apache-2.0 §4(d) does not apply. Our obligations under §4:

- **(a)** Include the Apache-2.0 licence text. QUILL's notices already carry it.
- **(b)** Mark the files as changed. The port header states it is a numpy port of the named classes, with what changed: torch replaced by numpy, offline path only.
- **(c)** Keep the copyright and attribution notices. The port header carries the copyright lines above.

The Slaney mel filter bank in Appendix A is an independent implementation of the published Slaney formula, but it is checked against transformers' output (largest difference 3.7e-9). Attribute it anyway; doing so costs nothing.

### 4.3 The runtime: onnxruntime 1.32.0 (MIT, Microsoft)

It is already listed in QUILL's notices (in the "sherpa-onnx (with ONNX Runtime)" entry and the Kokoro entries). The Python wheel is a new route for it: confirm that the existing MIT entry names the `onnxruntime` Python package. If it does not, add it.

### 4.4 Open risks a lawyer might flag (recorded, none blocking)

- **The publisher of OpenMDW is not named on the licence page.** It is understood to be an LF AI & Data project, but that was not verified from the page.
- **Training data:** the card lists the training sets (Fisher, AMI, ICSI, VoxConverse, AISHELL-4, DIHARD III, CALLHOME, AliMeeting, DiPCo, NOTSOFAR1, DISPLACE, YODAS-v2, LibriSpeech, MUSAN, and "licensed under agreement" David AI data) without per-dataset terms. NVIDIA states that "dataset license constraints [were] adhered to". QUILL ships weights, not data, and OpenMDW places third-party clearance on the recipient. The industry treats this the same way for every open speech model.
- **Personal data:** the privacy card says personal data was used, with consent, and that removal "is not possible" for externally sourced data. This matters to NVIDIA, not to QUILL's use.
- **Liability:** the disclaimer protects "the providers". QUILL's own licence and about box already disclaim warranties.

### 4.5 Drafted entry for `docs/legal/THIRD_PARTY_NOTICES.md`

Add this next to the existing "Find speakers for local recording transcripts" entry, then re-render the `.txt`, `.html` and `.epub` copies. Also add it to `THIRD-PARTY-NOTICES-QUILL.txt` and to each app's notices that ships Find speakers: QUILL, QUILL Lite, Cast and Transcribe.

```markdown
### Find speakers: NVIDIA Nemotron-3-Diarization (optional download)

- **What it is:** a speaker-finding model that marks, every 10 milliseconds, which of up to eight people is talking. Downloaded only when the person chooses it in Speech Models. Runs on this computer; no audio leaves it.
- **Version:** Nemotron 3 Diarization (General Access), released 2026-09-23, ONNX conversion by onnx-community at commit 353b6f8ad2cac3580e982d7fbdf0a010786b0406
- **Licence:** OpenMDW License Agreement, version 1.1 (https://openmdw.ai/license/1-1/)
- **Copyright:** NVIDIA Corporation. ONNX conversion by the onnx-community project.
- **What the licence asks of us:** keep a copy of the OpenMDW-1.1 agreement and NVIDIA's notices of origin with any copy of the model we distribute. The agreement and NVIDIA's model card are saved beside the model files. Source: https://huggingface.co/nvidia/Nemotron-3-Diarization and https://huggingface.co/onnx-community/Nemotron-3-Diarization-ONNX. Files, revisions and checksums are listed in model_catalog_speakers.py.

### Find speakers: speaker cache and audio front end (adapted code)

- **What it is:** about 200 lines in quill/core/transcription/sortformer.py, a numpy port of the offline speaker cache (Nemotron3DiarizationSpeakerCache) and the log-mel feature extractor (NemotronAsrStreamingFeatureExtractor, mel_filter_bank) from Hugging Face Transformers 5.27.1.
- **Licence:** Apache License 2.0
- **Copyright:** Copyright 2026 The HuggingFace Inc. team. Copyright 2023 The HuggingFace Inc. team and the librosa & torchaudio authors.
- **What the licence asks of us:** keep the copyright lines and the licence text, and say the files were changed (the module header does: torch replaced by numpy, offline path only).
```

Both entries also need a line in each "Used by:" list, under MIT for onnxruntime and under Apache-2.0 for the port.

### 4.6 The licence file that ships with the download

There is no OpenMDW text file in either Hugging Face repository; their READMEs only name the licence. Phase 2 therefore:

- stores the agreement in the repository as `quill/assets/licences/OpenMDW-1.1.txt`, copied verbatim from https://openmdw.ai/license/1-1/ with the retrieval date
- writes it beside the model files after a download
- downloads NVIDIA's `README.md` model card from the **nvidia/Nemotron-3-Diarization** repository at a pinned commit, as the notice of origin; Codex pins the commit and hash at implementation time with the method in 5.3

---

## 5. Design

### 5.1 Flow: speakers first

```
decode the recording -> 16 kHz mono blocks          (as today)
   |
   +-- [Find speakers on, Nemotron installed]
   |      1. Nemotron-3 pass over the whole recording   (stage: "Finding speakers")
   |         -> probs[frames, 8] at 10 ms -> dominant speaker per frame (or silence)
   |      2. Silero VAD phrases, as today
   |      3. cut each phrase where the dominant speaker changes
   |         (silence frames take the speaker before; pieces < 0.4 s join a neighbour)
   |      4. recognise each piece with the chosen engine; each Phrase carries its speaker
   |      5. paragraphs split at speaker changes; numbering in order first heard
   |
   +-- [Find speakers on, only the old models installed]  -> today's path + cleanup (phase 1)
   +-- [Find speakers on, no speaker models]              -> words only + one sentence (as today)
   +-- [Find speakers off]                                -> unchanged
```

**Why the order matters:** labelling after the words can only give a whole phrase to one person. Cutting before recognition means each recognised piece already belongs to one person. Section 2.2 measured the difference.

**Order of passes:**

- **Phase 2 (simple):** decode the whole recording, which `kept` already does, run Nemotron-3, then run the existing VAD and recognition loop over `kept`. Progress: speakers take the **first** share (`SPEAKERS_UNTIL`, about 0.15, since the speaker pass is roughly 5 to 15 percent of the recognition time) and the words the rest.
- **Later, optional:** Nemotron-3 is a streaming model, so its chunks could feed the recogniser as they finish (a lag of about 30 s), and words would appear sooner. Not in this PRD.

**Stop:** the speaker pass checks `cancelled()` between chunks, which are about every 27 s of audio, a fraction of a second of work each. Stop during the speaker pass returns nothing and raises the existing `TranscriptionCancelled`, as Stop does today during recognition.

### 5.2 New module: `quill/core/transcription/sortformer.py`

Requirements:

- wx-free and mypy strict.
- `numpy` and `onnxruntime` are imported **inside** functions, so `quill.core` still imports on a machine without them.
- No torch, ever.
- A module docstring carries the Apache-2.0 attribution lines from 4.2 and the "changed: numpy port, offline path only" notice.

Public surface:

```python
class SortformerUnavailable(CodedError):      # code = "QUILL-SPEECH-SPEAKERS-SORTFORMER-UNAVAILABLE"
class SortformerFailed(CodedError):           # code = "QUILL-SPEECH-SPEAKERS-SORTFORMER-FAILED"

def log_mel(samples: NDArray[np.float32]) -> NDArray[np.float32]: ...          # (frames, 128)
class SpeakerCache: ...                                                          # exact port, Appendix A
def diarize(samples, session, *, should_stop: Callable[[], bool] = ...,
            report: Callable[[float], None] = ...) -> NDArray[np.float32]: ...   # (frames, 8) probabilities
def dominant(probs, threshold: float = 0.5) -> NDArray[np.int8]: ...             # speaker per 10 ms frame, -1 silence
def voice_spans(probs, threshold: float = 0.5) -> list[VoiceSpan]: ...           # for label_transcript/tests
def open_session(model_dir: Path, *, threads: int) -> Any: ...                   # onnxruntime.InferenceSession, CPU
```

Port rules (Appendix A is the proven reference; keep its numbers exactly):

- **`log_mel`:**
  - preemphasis 0.97, applied with the first sample kept
  - frames = 1 + len // 160
  - zero-pad 256 samples each side (centre)
  - a 400-sample symmetric Hann window (periodic False), centred in 512
  - `rfft(512)`, then the power spectrum, then the 128 Slaney mel filters
  - `log(x + 2**-24)`
  - frames at index ≥ len // 160 set to 0
- **Per-chunk features (an improvement on the reference):** compute features per chunk, from samples `[start*8*160 - 256, (stop*8)*160 + 256)` with the same framing, rather than for the whole file at once. A test must show the chunked and whole-file features are identical, which they are when framing is aligned. This keeps peak memory flat on a 3-hour file.
- **`SpeakerCache` constants (offline):**
  - chunk 340, look-ahead 40, FIFO 40, update period 300
  - cache 264, silence frames per speaker 1
  - threshold 0.25, latest-frames boost 0.05
  - minimum-positive rate 0.5 (giving 16), strong boost rate 0.75 (giving 24), weak boost rate 1.5 (giving 48)
  
  Integer budgets come from `264 // 8 - 1 = 32`.
- **Threads:** use `quill/core/onnx_threads.py`, the existing house helper for ONNX thread counts, and never hard-code a number. The benchmark used 4 threads.
- **Errors:**
  - a failed session load becomes `SortformerUnavailable`, which falls back
  - a run-time failure becomes `SortformerFailed`, which keeps the words and adds `STOPPED_WITH_ERROR`
  - log only the exception type, never paths or text, as `find_speakers` does now

### 5.3 Model catalogue: `quill/core/windows_dictation/model_catalog_speakers.py`

Add one `DownloadableModel`, `SPEAKER_FINDING_NEMOTRON`:

- **Kind:** `nemotron_diarization`, so it is never offered as a speech engine.
- **Folder:** its own, `speakers-nemotron`, in the shared model store. The existing `SPEAKER_FINDING` entry and the people who have it are untouched.
- **Name for people:** "Speaker finding (Nemotron)"
- **Description:** "Finds who is speaking, up to eight people, more accurately than the older speaker models. About 121 MB."
- **Licence label:** "OpenMDW-1.1 (NVIDIA Nemotron-3-Diarization; ONNX by onnx-community)"

The files below were pinned and verified on 2026-12-16. Each hash is the Hugging Face API `lfs.oid` at the commit, confirmed by downloading the whole file and hashing it:

| File (repository `onnx-community/Nemotron-3-Diarization-ONNX`, commit `353b6f8ad2cac3580e982d7fbdf0a010786b0406`) | Bytes | SHA-256 |
|---|---|---|
| `onnx/model_quantized.onnx` | 364,375 | `fff7d18c7439c9fdc1c6c4dfec924cb42d3344264ca879780dfaf7ee886e6c1e` |
| `onnx/model_quantized.onnx_data` | 120,479,872 | `002d7483e1c865c35c82220fdb378f185ff213c6d35922b38ae421c8ec72c338` |
| `config.json` (not LFS; downloaded and hashed) | 1,623 | `a758bf59867e27a7d92cf7a9149cae6dfc212b408b2ba74bfb87994708a803c5` |
| *Second option, not offered in phase 2:* `onnx/model.onnx` | 303,466 | `12a7c98fc1ee6ec98ea728c7ffd9fcf6b245f3c9c1ea9f7c2a7cc47c023e3f9d` |
| *Second option:* `onnx/model.onnx_data` | 398,184,448 | `c293d9b5930eb9f6172f095ced052c0d1bbdbeb2594a115497583ca209b1dbd6` |

Two file-handling rules:

- **The two parts load together.** `model_quantized.onnx` references `model_quantized.onnx_data` by **that exact file name** in the same folder, so keep both names unchanged, and verify both before marking the model installed.
- **`config.json`** is read only to assert the constants in 5.2 at load time (`chunk_length`, `chunk_right_context`, `fifo_length`, `speaker_cache_update_period`, `streaming_config.*`). A mismatch raises `SortformerUnavailable`, so a future re-conversion with different settings fails safe instead of silently mis-running.

Plus the licence files of 4.6: the agreement from the QUILL assets, and the pinned NVIDIA card.

**How to pin a hash (house method):**

1. Call `GET https://huggingface.co/api/models/<repo>/tree/<commit>/<dir>`. For an LFS file, `lfs.oid` is its SHA-256.
2. Download the whole file and confirm that SHA-256 matches.
3. Record the date in a comment, as `model_catalog_speakers.py` already does.

### 5.4 onnxruntime for the apps: an important packaging fact

`onnxruntime` is **not** in the shared QuillVille runtime: `standalone/runtime/quillville-runtime.spec` excludes it. Cast, Beacon, Converter, Radio, Social, Studio and Transcribe also exclude it from their own specs. sherpa-onnx ships its **own native** ONNX Runtime library, but that has no Python API QUILL can use for a generic graph. Today onnxruntime reaches users only as a dependency of the Kokoro engine pack (`engine_install.install_kokoro_onnx`) and through the `ocr` extra (`onnxruntime==1.32.0`).

So phase 2:

- **Install the runtime with the model:** downloading "Speaker finding (Nemotron)" also installs `onnxruntime==1.32.0` (wheel only, CPU, no torch) into the engine-packs folder. Use the same mechanism and rules as `install_nemotron` and `install_kokoro_onnx`:
  - blocked in Safe Mode
  - prefers the Offline Edition's bundled wheelhouse
  - activated on `sys.path` immediately
  - raises `EngineInstallError` on failure
  
  Add an `install_onnxruntime()` beside the others, with its requirement pinned in one tuple and synced with `pyproject.toml`. If Kokoro is already installed, its onnxruntime satisfies this and no second copy is installed.
- **Make the frozen apps reach it:** the frozen apps must load it from the engine-pack path, as they load `sherpa_onnx`, not from a frozen copy. Do **not** remove onnxruntime from any spec's `excludes`, because freezing a second copy could shadow the engine pack.
- **Check the size limits:** run `check_runtime_inventory.py` and the module size and runtime size gates. Nothing new should enter any installer.
- **Stage it for the Offline Edition:** add the onnxruntime wheel to the Offline Edition wheelhouse list (`_stage_pip_wheelhouse` in `scripts/build_windows_distribution.py`), or confirm it is already there through Kokoro.

### 5.5 Speakers-first wiring: `file_transcribe.py` and `file_speakers.py`

- **New entry point:** in `file_speakers.py` add `plan_speakers(blocks, *, count, should_stop, report) -> SpeakerPlan | None`. It runs the Nemotron-3 pass and returns the per-frame `dominant` array plus `voice_spans`, or None when the model or runtime is missing.
- **Changes to `FileTranscriber._run`:**
  - **Speakers first:** when `job.find_speakers` is on and `plan_speakers` returns a plan, run it **first**, over the decoded blocks: decode everything into `kept`, then plan, then feed `kept` to the segmenter loop. Stage order: `FINDING_SPEAKERS` first, then the existing transcribing stage.
  - **Cutting into pieces:** wrap the segmenter, as `_SpeakerCuttingSegmenter(inner, dominant)`. Each `Segment` it yields is cut at speaker changes by `pieces()` (Appendix B), with the speaker number attached.
  - **Carrying the speaker:** the speaker reaches `_Writer.add(...)` as a new optional `speaker` argument, and the `Phrase` gets it directly. `label_transcript` is then not needed in this path. A small `assign_numbers` keeps the "numbered in order first heard" rule, renumbering Nemotron's slots by first appearance as `speaker_numbers` does, and paragraphs split where the speaker changes.
  - **Cloud units:** the minute-long batching path (`cloud`, for `openai:`) must not merge pieces of different speakers into one unit. Flush the unit on a speaker change.
- **Fallbacks, in order:**
  1. Nemotron-3 not installed, or `SortformerUnavailable`: today's pipeline (words, then `speaker_step`) plus the phase 1 cleanup. Add one sentence to the notice: "Speakers were found with the older speaker models. The newer Nemotron model finds them more accurately: download it in Speech Models."
  2. No speaker models at all: words only, with the existing `speakers_missing_sentence`.
  3. `SortformerFailed` during the pass: words only (recognition still runs, without cuts), with `STOPPED_WITH_ERROR`.
- **A user-given speaker count** (`speaker_count` 2 to 8):
  - Nemotron-3 takes no count.
  - If it finds **more** speakers than the count, merge the pair whose mean frame-probability profiles overlap least in time and whose `chunk_embeds` means are closest by cosine, until the count is met. The voice prints come free from the ONNX output: average `chunk_embeds` over each speaker's dominant frames.
  - If it finds **fewer**, keep its answer. Never invent a speaker.
  - Automatic (0): keep its answer.
- **One voice:** if only one speaker is found, the transcript has no labels and gets `ONE_VOICE`, as today.

### 5.6 Phase 1 cleanup (for the fallback path)

Add `fold_small_voices` and `smooth_short_flips` to `quill/core/transcription/speakers.py`, pure and strict. Appendix C is the reference.

- **Fold:** a voice with under 4 percent of total phrase time joins the voice whose mean TitaNet voice print is closest (cosine). If a voice has no usable print, fold into the voice with the most talk time. Never fold below a user-given count.
- **Smooth:** a phrase under 2.0 s whose neighbours on both sides share one other voice takes theirs.
- **Where it runs:** wire it into `find_speakers` between `diarize` and `label_transcript`.
- **Voice prints per phrase:** use sherpa-onnx's `SpeakerEmbeddingExtractor` with the installed TitaNet small, costing about 5 s per 10 minutes. If extraction fails, fold by talk time.
- **Measured effect:** on the 80-minute podcast, 6 voices became 2 for 18 s of extra time.

### 5.7 Phase 3: rename and merge speakers (user-facing; accessibility review first)

Nemotron-3's typical error is one extra speaker. The user's typical wish is real names. The model cannot know names; the person can, in two seconds.

- **Rename speaker:** "Speaker 2 is Bryce" renames every turn, the text export (`FileTranscript.text`) and the reader view.
- **Merge speakers:** "Speaker 3 is really Speaker 1" relabels every turn and joins adjacent paragraphs that now share a speaker.
- **Where:** in the transcript reader and editor of each app that shows speaker transcripts (QUILL, QUILL Lite, Cast, Transcribe), as shared code (`quill/ui/...`), never per app.
- **Optional name suggestions:** suggest names from the episode's own metadata when Cast has it, for example the feed's `podcast:person` hosts. Offer them in the rename box; never apply them silently.
- **Contracts to meet:**
  - `docs/design/family-interaction-contracts.md`
  - inline `SetHelpText` F1 help at construction (GATE-<APP>-HELP)
  - no duplicate access keys (GATE-14)
  - no announcing what the screen reader already says (GATE-13); announce only the outcome, such as "Renamed 31 turns to Bryce"
  - braille parity (GATE-BRAILLE)
  - a keyboard route on every menu item, with `_menu_label` (menu accelerator rule)
  - DPI-safe sizes (GATE-DPI)
  - modal dialogs through `_show_modal_dialog`
  - a key or a written reason for every command (family rule 8)
  - QUILL Lite never ahead of QUILL
  
  The accessibility lead reviews the dialog and menu design **before** it is written.

### 5.8 Code that goes away

**Done early, on 2026-12-17 (T11), before any release.** The plan below waited one release so that people with only the old models kept a working path. That turned out to be nobody: the old pair arrived on 2026-12-16 (#4471) and no published release ever contained it, so only test builds could have it. Jeff asked for it before the Cast build. What was removed, and the little that was kept, is in the tracker's T11 entry:

- `label_transcript` and `_filled` stayed, because speakers-first labels with them.
- A retired catalogue record stayed, so Speech Models can still remove a test build's copy.
- The Gemini overlap matcher was moved onto Nemotron.

The original plan follows, for the record.

**At first, nothing is deleted.** Phase 2 adds about 400 lines (the port, about 200; the wiring, about 120; the catalogue and installer, about 80). The old path stays as the fallback for people who already downloaded the old speaker models.

**One release after phase 2,** once telemetry-free field reports and Jeff's own use are happy, open a follow-up issue to retire the old pipeline:

- delete `build_diarizer`, `speaker_model_paths` and `SPEAKERS_ADOPTED` from `post_passes.py`
- delete `SPEAKER_FINDING`, its files and its licence pins from `model_catalog_speakers.py` (183 lines, most of it)
- delete `label_transcript`, `_filled` and the post-hoc `speaker_step` path from `file_speakers.py`
- delete the phase 1 cleanup, which only exists to patch the old pipeline
- delete `test_speaker_models_real.py` and its fixtures
- remove the 42 MB download option and its row in the Speech Models list
- remove the old notices entry, kept only while the old download can exist on disk

**Estimate: 350 to 450 lines removed, and one fewer download to explain.**

**Migration:** a person who has only the old models sees the phase 2 notice sentence until the old path is retired. After that, Find speakers asks them to download the Nemotron model, in the same way any missing model is offered today.

**Kept for good:**

- `speakers.speaker_numbers` and the numbering rules
- `transcript_speakers.py` (publisher caption names)
- all cloud speaker labelling

### 5.9 Gates and house rules this change must pass

- `quill/core` stays wx-free and mypy strict. Run `mypy quill\core quill\io`, scoped, never unscoped.
- GATE-EC: both new exceptions inherit `CodedError` with unique codes, as `class X(CodedError):`.
- Network egress: the download goes through the existing `model_store`/`download_verified` path. Extend the text of the `core/release_assets.py::_download_resumable` row in `quill/tools/network_egress_entries.py` to name the new pinned files: "…and the optional NVIDIA Nemotron-3-Diarization (onnx-community ONNX, OpenMDW-1.1) for Find speakers…". The onnxruntime wheel install goes through the engine-install path. Check whether that path's egress row names it, and extend it if not.
- Safe Mode blocks both downloads.
- Settings: phase 2 adds **no setting**. The newer model is used when installed. If a setting is ever added, GATE-SETDOC and the settings vocabulary audit apply.
- GATE-11 module size budgets: new modules stay small. Run `quill/tools/module_size_budget.py`, and add any rebaseline with a dated reason.
- Generated references: if Speech Models help text changes, regenerate `docs/f1-help-reference.md` (`build_help_reference.py`).
- Tests use `wx_session_app` and never build their own `wx.App`. Mark any test that touches machine-global state `machine_global`.
- `write_json_atomic` for any JSON written (`installed.json` already uses it).
- Mixed line endings: keep each file's existing line-ending style.
- Commits end with the attribution line from the session. Push to `main` per house practice once green.
- **No torch, anywhere, ever.** Add a test asserting `sortformer.py` never imports torch, transformers or nemo (an AST check).

---

## 6. Phases and order of work

| Phase | Ships | Size (est.) | Depends on |
|---|---|---|---|
| **2a** Port and unit tests | `sortformer.py` + fixtures + tests; no wiring | about 300 lines with tests | nothing |
| **2b** Catalogue + onnxruntime install + notices + egress | downloadable, no behaviour change yet | about 150 lines + docs | 2a |
| **2c** Speakers-first wiring + fallbacks + speaker count | the user-visible improvement | about 200 lines with tests | 2a, 2b |
| **1** Cleanup for the fallback path | fixes old-model over-counting | about 120 lines with tests | nothing (can go in parallel) |
| **3** Rename and merge | the finishing touch | UI; size after accessibility review | 2c |
| **Later** Retire the old pipeline | about 400 lines deleted | | one release after 2c |

Phases 2a and 1 can run in parallel. Ship 2a to 2c as one release, with 1 riding along.

---

## 7. Tests and acceptance

### 7.1 Unit tests (no model needed; run in CI on every shard)

- **`log_mel`:**
  - shape `(1 + n // 160, 128)`
  - zeros at and after `n // 160`
  - chunked equals whole-file (5.2)
  - the filter bank equals a pinned 257 × 128 `.npy` fixture to 1e-7. Generate the fixture once from Appendix A's `slaney_mel_bank()`, which was checked against transformers to 3.7e-9.
  - values on a 2-second synthetic signal (a sine sweep plus silence) against a pinned `.npy` produced by the Appendix A reference
- **`SpeakerCache`:**
  - `update` with no pop, with a pop, and with a pop that triggers `_compress`
  - `_frame_scores` on hand-built probabilities, covering the `> 0.5` speech gate, the minimum-positive rule and the `-inf` cases
  - `_boost` top-k
  - `_compress` keeps exactly 264 rows, keeps the order, places the silence embedding where a speaker lacks frames, and handles the sentinel
  
  Fixtures are pinned outputs of the Appendix A reference on small seeded random inputs.
- **`diarize` with a fake session** (a class with `run()` returning shaped arrays):
  - chunk boundaries for lengths of 0, 1 frame, exactly 340 frames, and 340 × 3 + 7 frames
  - look-ahead frames trimmed
  - `cached_embeds` grows, then caps at 304
  - `attention_mask` length right
  - `should_stop` honoured between chunks
  - `report` monotonic, ending at 1.0
- **`pieces()`** (Appendix B):
  - no change, giving one piece
  - one clean hand-over, giving two pieces
  - a 0.3 s interjection, which joins the previous piece
  - a 0.3 s opening, which joins the next piece
  - silence frames taking the previous speaker
  - an all-silence phrase taking the next speaker found
- **Numbering:** slots renumbered in order first heard. One voice gives no labels and `ONE_VOICE`.
- **Speaker count:** more found than asked merges the closest pair; fewer found is kept; 0 means automatic.
- **Cleanup** (Appendix C): the fold rule, never below the count, the no-print fallback, and the flicker rule.
- **Fallback order** and the exact notice sentence for each fallback.
- **Stop** during the speaker pass raises `TranscriptionCancelled` and labels nothing.
- **Imports:** an AST check that `sortformer.py` never imports torch, transformers or nemo; `quill.core` imports with numpy and onnxruntime absent (monkeypatched import).
- **Cloud unit batching** never spans two speakers.

### 7.2 Real-model tests (skipped unless the model is installed, as `test_speaker_models_real.py` is)

- **Corpus benchmark** (Appendix D construction, the corpus already in `tests/corpus/dictation`). To keep the run time sane, use all 45 pairs plus 10 triples and 10 fours. Require:
  - mean turns right ≥ 0.90 at 2 voices and ≥ 0.88 at 3 and at 4. The measured values were 0.944, 0.929 and 0.933; the floors leave headroom for the subset.
  - the speaker count within ±1 of the truth in at least 90 percent of conversations
- **Precision parity** (if the full-precision option is ever added): identical dominant speaker on at least 99.5 percent of frames against 8-bit.
- **Port fidelity against upstream** (one-time, documented): on one corpus conversation, the probabilities from this port and from NVIDIA's/transformers' torch implementation agree to a maximum absolute difference of 0.02. This needs torch, so it **cannot run in QUILL's environment**. Run it once on a throwaway cloud machine or in a separate CI job that installs transformers and torch, and commit only the resulting `.npy` reference. Until then, the benchmark numbers above are the evidence that the port is right, since a broken port could not score 93 percent.

### 7.3 Acceptance on the real podcast (Jeff runs this by hand; the MP3 is not in the repository)

Use Talking Scripture episode 400 (Micah, Nahum, Habakkuk, Zephaniah), the full 80.6 minutes, through Transcribe a Recording in QUILL Cast, with Find speakers on and automatic count:

- [ ] exactly **2** speakers, with no setting changed
- [ ] the four known hand-over phrases (0:24, 36:48, 36:55 and 39:31 into the episode) each come out as two lines, one per host
- [ ] the intro (0:03 to 0:27), where the hosts alternate quickly, is labelled turn by turn
- [ ] the speaker pass finishes in under 4 minutes on this PC, and the time is reported in the done sentence
- [ ] peak memory for the whole job under 1.5 GB
- [ ] Stop during "Finding speakers" stops within 2 seconds
- [ ] with the Nemotron model removed, the old path runs with the cleanup and gives 2 speakers, and the notice sentence tells you a better model exists

### 7.4 Repository gates (all green before merge)

```powershell
pytest -q                                    # authoritative
pytest -q -n 8 --dist loadgroup              # fast path; re-run any failure serially
ruff check . ; ruff format --check .
mypy quill\core quill\io
python -m quill.tools.platform_report
python -m quill.tools.surface_reachability_audit   # phase 3 only
```

Also run the pre-push checks the house uses: parallel grouping, wx hygiene, the global hotkeys test, and the site docs sync.

---

## 8. Risks and mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| The port drifts from upstream in a subtle way | Low (scores 93%) | Pinned fixtures, the one-off fidelity check in 7.2, and the `config.json` constant assertion |
| onnxruntime cannot be reached in a frozen app | Medium | Engine-pack install (5.4), plus the fallback to the old path with a sentence; test in a built Cast before release |
| Slower on older laptops | Medium | 8-bit default; time both precisions on an older laptop before offering full precision |
| An extra speaker (split) | Expected, sometimes | Merge speakers (phase 3); speaker count merges (5.5) |
| More than 8 speakers | Rare in podcasts and meetings | Documented limit in the help text; over 8, quality degrades but nothing crashes |
| sherpa-onnx adds Sortformer later | Possible | Swap `open_session` and `diarize` for sherpa-onnx's API and delete the port; the rest of the design is unchanged |
| A future ONNX re-conversion changes the settings | Low | Pinned commit; the `config.json` assertion fails safe |

---

## 9. Word quality: a related finding (out of scope, recorded for the next PRD)

The speaker test used Whisper tiny.en for speed, and it mangled names ("Micah" came out as "my car", "Zenos" as "Venus"). The speaker finder is independent of the speech engine, so any better engine gives better words with the **same** speaker labels. Two cheap wins for a separate change:

- **Hint words from the episode:** pass the episode title, the show name and the hosts' names from the feed as the engine's prompt (Whisper's `initial_prompt`). Cast already holds these.
- **Recognise whole speaker turns:** speakers-first gives clean single-speaker turns, so engines that benefit from context (Whisper) can recognise a whole turn at once instead of phrase by phrase, keeping phrase timings from VAD.

Section 9a records the measured result.

### 9a. Measured: better words with the same speakers (2026-12-16)

The same 65 Nemotron-3 speaker turns of the 80-minute episode were transcribed with Whisper large-v3-turbo. Settings:

- faster-whisper 1.2.1, 8-bit, 12 CPU threads, `deepdml/faster-whisper-large-v3-turbo-ct2`; the 1.6 GB `model.bin` has SHA-256 `e76620f8…18da`
- one whole speaker turn at a time
- `initial_prompt` set to "Talking Scripture, with Mike Day and Bryce Dunford. Micah, Nahum, Habakkuk, Zephaniah.", all of it from the podcast feed

| Name or word | Whisper tiny.en, phrase by phrase | large-v3-turbo, turn by turn, feed hint |
|---|---|---|
| "Micah" written as "my car" | 3 | 0 |
| Nahum, spelled right | 2 | 28 |
| Habakkuk | 6 | 41 |
| Zephaniah | 5 | 14 |
| Zenos (tiny wrote "Venus") | 0 | 3 |
| McConkie | 0 | 2 |
| "profit" for "prophet" | 10 | 1 |

Time: 19 minutes for 80 minutes of audio on this PC, 4.2 times faster than real time. Speaker turns, talk time and every speaker label are identical to the tiny.en run, because the speaker finder decides those. The result is `C:\demo\paul.txt`.

**Recommendation for the next PRD:** hint words from the feed metadata, and turn-level recognition for Whisper-family engines.

### 9b. Measured: Whisper with names against the shipped engine (T12, 2026-12-17)

Same episode, same Nemotron-3 speaker pieces, same hint ("Talking Scripture, with Mike Day and Bryce Dunford. Micah, Nahum, Habakkuk, Zephaniah."). Whisper ran through CTranslate2 4.8.2 (int8, 8 threads, beam 5, `condition_on_previous_text=False`, hint plus about 200 characters of context, no internal VAD). Parakeet Unified ran through QUILL's own loader. Counts are whole-word matches over the full text. The last column is the earlier 9a run, counted the same way.

| | Parakeet Unified (shipped) | base + hint | small, no hint | small + hint | small + hint, one voice up to 28 s | turbo, 9a run |
|---|---|---|---|---|---|---|
| "my car" for Micah | 0 | 0 | 0 | 0 | 0 | 0 |
| Micah | 35 | 36 | 36 | 37 | 36 | 36 |
| Nahum | 23 | 26 | 23 | 26 | 26 | 26 |
| Habakkuk | 37 | 37 | 34 | 38 | 39 | 39 |
| Zephaniah | 12 | 11 | 12 | 12 | 12 | 12 |
| Zenos | 0 | 0 | 0 | 0 | 0 | 3 |
| McConkie | 0 | 0 | 0 | 0 | 0 | 2 |
| "profit" for prophet | 0 | 0 | 0 | 0 | 0 | 0 |
| Minutes for 80.6 | 4.3 | 11.4 | 34.4 | 37.1 | 22.3 | 19.1 (12 threads) |
| Words differing from the turbo text | 3.5% | 5.2% | 4.2% | 4.0% | 3.6% | - |

**Not measured:** Distil-Whisper large-v3 and large-v3-turbo through QUILL's engine on the whole episode. Those runs were stopped before they finished, at the usage limit.

**Cost factors** were measured on the same two minutes on two threads, anchored to Parakeet Unified's 3.8 (the mean of a cold 12.9 s run and a warm 8.9 s run): base 14, small 49, distil 172, turbo 158.

**What the numbers say:**

- The shipped Parakeet Unified already gets nearly every name. Most of 9a's gain came from leaving tiny.en, not from the hint.
- The hint helps Whisper: small went from 23 to 26 for Nahum and from 34 to 38 for Habakkuk.
- Grouping one voice up to 28 s helps: 40 percent less time, and as good or better on every name. So it ships for these models.
- Only turbo wrote Zenos and McConkie. Neither was in the hint, so My Words and Phrases matters for names like these.

**Whole speaker turns through QUILL's own engine (issue #4614, 2026-12-17).** The columns above ran faster-whisper. This run used QUILL's engine (`whisper_ct2.py`), Whisper small with the same hint, on the same Nemotron-3 pieces: one speaker's whole turn at a time, cut at the widest pause into pieces of at most 28 s of joined speech (`whole_turns.py`). That was 240 recognitions for the 65 turns. Phrase times still come from the voice detector: each piece's words are shared over its phrases by how long each speaks.

| | small + hint, whole turns | the same, a piece cut short heard again in halves |
|---|---|---|
| Micah | 36 | 36 |
| Nahum | 26 | 26 |
| Habakkuk | 38 | 38 |
| Zephaniah | 12 | 12 |
| "profit" for prophet | 0 | 0 |
| Words in the transcript | 13,090 | 13,357 |
| Minutes for 80.6 | 12.9 | 12.5 |
| Words differing from the turbo text | 7.0% | 5.5% |

- **The names hold.** Nahum is 26 and Habakkuk 38, the same as small with the hint phrase by phrase. On Habakkuk, 38 is the phrase-by-phrase count and 39 the count with one voice up to 28 s, which settles the 38-or-39 question.
- **The time drops.** It took 12.9 minutes, against 22.3 for one voice up to 28 s and 37.1 phrase by phrase.
- **Long pieces can end early.** With whole turns, Whisper sometimes stopped at a quotation ("he says,") and left the quoted passage unwritten. That cost 540 words. faster-whisper does the same with the same audio and prompt. So a piece of 8 s or more with under 1.2 words a second is heard again in two halves, cut at the silent joint nearest the middle. The halves are kept only when they say more. That got back about half the lost words (the second column). The shipped engine halves such a piece up to twice. That version was not measured over the whole episode.
- **Not measured:** whole turns with Distil-Whisper large-v3 and large-v3-turbo, and QUILL's own engine with one voice up to 28 s. All were stopped at the deadline.

**Tiers shipped, all optional downloads:** base (150 MB), small (490 MB), Distil-Whisper large-v3 (1.5 GB, English) and large-v3-turbo (1.6 GB). The recommendation for names is turbo where the computer can take it and small otherwise. Parakeet Unified stays the suggested model.

---

## Appendix A: the complete working reference (`nemotron3_reference.py`)

This exact file produced every Nemotron-3 number in this PRD. It runs as `python nemotron3_reference.py <16 kHz mono wav> <out.json> [model_quantized|model]`, with `NEMO3_DIR` naming the folder that holds the ONNX files. It needs only numpy and onnxruntime 1.32.0. Re-run on 2026-12-16 after inlining the mel bank, it reproduced the stored probabilities exactly (largest difference 0.0005, which is the float16 rounding of the stored copy).

Port it into `quill/core/transcription/sortformer.py` as typed functions (section 5.2). Keep every constant. The only intended change is per-chunk features. Add the Apache-2.0 attribution header from section 4.2.

```python
"""NVIDIA Nemotron-3-Diarization (Streaming Sortformer, 8 speakers) on the CPU with onnxruntime + numpy.
No torch. A port of transformers 5.27.1's offline path:
  - NemotronAsrStreamingFeatureExtractor (log-mel, 128 bins, preemphasis 0.97, center=True)
  - Nemotron3DiarizationForAudioFrameClassification.forward, offline mode (chunks of 340 encoder frames,
    40 look-ahead, FIFO 40, cache update period 300)
  - Nemotron3DiarizationSpeakerCache (AOSC: update/_compress/_get_frame_scores/_boost_scores)
The ONNX graph (onnx-community/Nemotron-3-Diarization-ONNX) holds the network: features of one chunk +
cached embeds -> logits (cached+chunk, 10 ms rate), the chunk's embeds, the silence embedding.
Usage: python nemo3_run.py <wav> <out.json> [model_quantized|model|model_fp16]
"""
import json, math, os, sys, time, wave
import numpy as np
import onnxruntime as ort

HERE = os.path.dirname(os.path.abspath(__file__))
SR, N_FFT, HOP, WIN, NMEL, SUB = 16000, 512, 160, 400, 128, 8
CHUNK, RIGHT, FIFO_LEN, UPDATE = 340, 40, 40, 300           # offline config.json
CACHE_LEN, N_SIL, THR, LATEST_BOOST, NSPK = 264, 1, 0.25, 0.05, 8
_budget = CACHE_LEN // NSPK - N_SIL
MIN_POS, N_STRONG, N_WEAK = math.floor(_budget * 0.5), math.floor(_budget * 0.75), math.floor(_budget * 1.5)


# ------------------------------------------------------------------ features
def slaney_mel_bank(n_freqs=257, n_mels=128, sr=16000):
    """128 triangular filters on the Slaney mel scale, Slaney area-normalised: (257, 128).
    Equals transformers.audio_utils.mel_filter_bank(..., norm="slaney", mel_scale="slaney")
    to within 4e-9."""
    lin_end, logstep = 1000.0 / (200.0 / 3), np.log(6.4) / 27.0

    def hz_to_mel(f):
        f = np.asarray(f, dtype=np.float64)
        return np.where(f >= 1000.0, lin_end + np.log(np.maximum(f, 1e-10) / 1000.0) / logstep, f / (200.0 / 3))

    def mel_to_hz(m):
        m = np.asarray(m, dtype=np.float64)
        return np.where(m >= lin_end, 1000.0 * np.exp(logstep * (m - lin_end)), m * (200.0 / 3))

    fft_f = np.linspace(0, sr / 2, n_freqs)
    mel_f = mel_to_hz(np.linspace(hz_to_mel(0.0), hz_to_mel(sr / 2), n_mels + 2))
    fdiff = np.diff(mel_f)
    slopes = mel_f[None, :] - fft_f[:, None]
    fb = np.maximum(0, np.minimum(-slopes[:, :-2] / fdiff[:-1], slopes[:, 2:] / fdiff[1:]))
    fb *= (2.0 / (mel_f[2:n_mels + 2] - mel_f[:n_mels]))[None, :]
    return fb.astype(np.float32)


_MEL = slaney_mel_bank()
_n = np.arange(WIN)
_hann = (0.5 - 0.5 * np.cos(2 * np.pi * _n / (WIN - 1))).astype(np.float32)   # periodic=False
_WINDOW = np.zeros(N_FFT, np.float32)
_WINDOW[(N_FFT - WIN) // 2:(N_FFT - WIN) // 2 + WIN] = _hann                    # torch.stft centres it


def features(x):
    """(frames, 128) log-mel, as torch.stft(center=True, pad_mode='constant') + slaney mel + log(+2^-24)."""
    y = np.concatenate([x[:1], x[1:] - 0.97 * x[:-1]]).astype(np.float32)
    n_frames = 1 + len(y) // HOP
    y = np.pad(y, (N_FFT // 2, N_FFT // 2))
    out = np.empty((n_frames, NMEL), np.float32)
    for b in range(0, n_frames, 20000):
        idx = np.arange(b, min(b + 20000, n_frames))[:, None] * HOP + np.arange(N_FFT)[None]
        spec = np.fft.rfft(y[idx] * _WINDOW, axis=1)
        power = (spec.real ** 2 + spec.imag ** 2).astype(np.float32)
        out[b:b + len(idx)] = np.log(power @ _MEL + 2.0 ** -24)
    valid = len(x) // HOP                       # features_lengths for center=True
    out[valid:] = 0.0
    return out


# ------------------------------------------------------------------ speaker cache (AOSC)
def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


class SpeakerCache:
    def __init__(self, fifo_length=FIFO_LEN, update_period=UPDATE):
        self.fifo_length, self.update_period = fifo_length, update_period
        self.embeds = np.zeros((0, 512), np.float32)
        self.probs = np.zeros((0, NSPK), np.float32)
        self.fifo = np.zeros((0, 512), np.float32)
        self.compressed = False

    def get_embeds(self):
        return np.concatenate([self.embeds, self.fifo], 0)

    @staticmethod
    def _pool(logits):
        p = _sigmoid(logits)
        t = p.shape[0] // SUB
        return p[: t * SUB].reshape(t, SUB, NSPK).mean(1)

    def update(self, input_embeds, logits, silence, n_chunk):
        n_cache, n_fifo = len(self.embeds), len(self.fifo)
        probs = self._pool(logits)
        start = n_cache + n_fifo
        chunk = input_embeds[start:start + n_chunk]
        fifo = np.concatenate([self.fifo, chunk], 0)
        n = len(fifo)
        popped = 0 if n <= self.fifo_length else min(max(self.update_period, n - self.fifo_length), n)
        if popped:
            fifo_probs = np.concatenate([probs[n_cache:n_cache + n_fifo], probs[start:start + n_chunk]], 0)
            stored = self.probs if self.compressed else probs[:n_cache]
            c_emb = np.concatenate([self.embeds, fifo[:popped]], 0)
            c_prob = np.concatenate([stored, fifo_probs[:popped]], 0)
            fifo = fifo[popped:]
            if len(c_emb) > CACHE_LEN:
                c_emb, c_prob = self._compress(c_emb, c_prob, silence)
                self.compressed = True
            self.embeds, self.probs = c_emb, c_prob
        self.fifo = fifo

    @staticmethod
    def _frame_scores(p):
        lp = np.log(np.maximum(p, THR))
        lc = np.log(np.maximum(1.0 - p, THR))
        s = lp - lc + lc.sum(-1, keepdims=True) - math.log(0.5)
        speech = p > 0.5
        s = np.where(speech, s, -np.inf)
        pos = s > 0
        enough = pos.sum(0, keepdims=True) >= MIN_POS
        return np.where(~pos & speech & enough, -np.inf, s)

    @staticmethod
    def _boost(s, k, boost):
        k = min(k, s.shape[0])
        idx = np.argpartition(-s, k - 1, axis=0)[:k]          # top-k frames per speaker
        out = s.copy()
        for spk in range(s.shape[1]):
            out[idx[:, spk], spk] += boost
        return out

    def _compress(self, emb, prob, silence):
        n, S = prob.shape
        s = self._frame_scores(prob)
        s[CACHE_LEN:] += LATEST_BOOST
        s = self._boost(s, N_STRONG, -2.0 * math.log(0.5))
        s = self._boost(s, N_WEAK, -math.log(0.5))
        s = np.concatenate([s, np.full((N_SIL, S), np.inf)], 0)
        emb = np.concatenate([emb, silence[None]], 0)
        prob = np.concatenate([prob, np.zeros((1, S), prob.dtype)], 0)
        n_scored = n + N_SIL
        sentinel = n_scored * S
        flat = s.T.reshape(-1)
        top = np.argpartition(-flat, CACHE_LEN - 1)[:CACHE_LEN]
        top = np.where(flat[top] == -np.inf, sentinel, top)
        top = np.sort(top)
        frames = np.where(top == sentinel, n, np.minimum(top % n_scored, n))
        return emb[frames], prob[frames]


# ------------------------------------------------------------------ offline forward
def diarize(x, session):
    F = features(x)
    M = F.shape[0]
    n_embeds = -(-M // SUB)
    cache = SpeakerCache()
    out = []
    for start in range(0, n_embeds, CHUNK):
        end = min(start + CHUNK, n_embeds)
        stop = min(end + RIGHT, n_embeds)
        chunk_feats = F[start * SUB: stop * SUB][None]
        cached = cache.get_embeds()
        n_in = len(cached) + (stop - start)
        logits, chunk_embeds, silence = session.run(None, {
            "input_features": chunk_feats,
            "cached_embeds": cached[None].astype(np.float32),
            "attention_mask": np.ones((1, n_in), np.int64)})
        logits, chunk_embeds = logits[0], chunk_embeds[0]
        cache.update(np.concatenate([cached, chunk_embeds], 0), logits, silence, end - start)
        a = len(cached) * SUB
        out.append(logits[a:a + (end - start) * SUB])
    return _sigmoid(np.concatenate(out, 0)[:M])     # (frames at 10 ms, 8)


def segments(probs, threshold=0.5):
    """[[start_s, end_s, speaker]] per speaker run above threshold (speakers in arrival order)."""
    active = (probs > threshold).astype(np.int8)
    pad = np.zeros((1, NSPK), np.int8)
    d = np.diff(np.concatenate([pad, active, pad], 0), axis=0)
    segs = []
    for spk in range(NSPK):
        for s, e in zip(np.where(d[:, spk] == 1)[0], np.where(d[:, spk] == -1)[0]):
            segs.append([round(s * HOP / SR, 2), round(e * HOP / SR, 2), spk])
    return sorted(segs)


if __name__ == "__main__":
    wav, out_path = sys.argv[1], sys.argv[2]
    variant = sys.argv[3] if len(sys.argv) > 3 else "model_quantized"
    threads = int(os.environ.get("NEMO3_THREADS", "4"))
    with wave.open(wav) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    so = ort.SessionOptions()
    so.intra_op_num_threads = threads
    t0 = time.time()
    sess = ort.InferenceSession(os.path.join(os.environ.get("NEMO3_DIR", os.path.join(HERE, "nemo3")), f"{variant}.onnx"), so, providers=["CPUExecutionProvider"])
    load_s = time.time() - t0
    t0 = time.time()
    P = diarize(x, sess)
    secs = time.time() - t0
    segs = segments(P)
    np.save(out_path.replace(".json", ".npy"), P.astype(np.float16))
    json.dump({"variant": variant, "seconds": round(secs, 1), "load_seconds": round(load_s, 1),
               "audio_seconds": round(len(x) / SR, 1), "turns": segs}, open(out_path, "w"))
    talk = {s: 0.0 for s in range(NSPK)}
    for a, b, s in segs:
        talk[s] += b - a
    print(variant, os.path.basename(wav), f"{secs:.1f}s", "speakers with talk time:",
          {s: round(t) for s, t in talk.items() if t > 0})
```

## Appendix B: speakers-first phrase cutting (`pieces`)

`p` is one voice-detected phrase (`start`, `end` in seconds). `dom` is the dominant speaker per 10 ms frame: `np.where(probs.max(1) > 0.5, probs.argmax(1), -1)`. It returns `[(start_s, end_s, speaker), ...]`. Each piece is then recognised on its own, and a phrase with one piece keeps its original recognition.

```python
MIN_PIECE = 0.4


def pieces(p, dom):
    a, b = int(p["start"] * 100), int(p["end"] * 100)
    seg = dom[a:b].copy()
    # silence frames take the speaker before them (or after, at the start)
    last = -1
    for i in range(len(seg)):
        if seg[i] < 0:
            seg[i] = last
        else:
            last = seg[i]
    nxt = next((s for s in seg if s >= 0), 0)
    seg[seg < 0] = nxt
    runs, start = [], 0
    for i in range(1, len(seg) + 1):
        if i == len(seg) or seg[i] != seg[start]:
            runs.append([start, i, int(seg[start])])
            start = i
    merged = []
    for r in runs:  # short runs join the previous run
        if merged and (r[1] - r[0]) / 100 < MIN_PIECE:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    if len(merged) > 1 and (merged[0][1] - merged[0][0]) / 100 < MIN_PIECE:
        merged[1][0] = merged[0][0]; merged.pop(0)
    out = []
    for r in merged:
        if out and out[-1][2] == r[2]:
            out[-1][1] = r[1]
        else:
            out.append(r)
    return [((a + s) / 100, (a + e) / 100, spk) for s, e, spk in out]
```

## Appendix C: the cleanup for the fallback path (phase 1)

`labels`: one voice per phrase. `ph`: phrases with `start` and `end`. `E`: one L2-normalised TitaNet voice print per phrase. `ok`: whether each print is usable (for example, the phrase is at least 0.5 s long). The production version must also refuse to fold below a user-given count.

```python
def cleanup(labels, ph, E, ok, min_share=0.04, short_s=2.0):
    """1) fold a voice with < min_share of the talk time into the nearest other voice (by mean voice
    print); 2) a phrase shorter than short_s between two phrases of one other voice takes theirs."""
    labels = list(labels)
    dur = np.array([p["end"] - p["start"] for p in ph])
    total = dur.sum()
    while True:
        voices = sorted(set(labels))
        if len(voices) <= 1:
            break
        share = {v: dur[[l == v for l in labels]].sum() / total for v in voices}
        small = min(voices, key=lambda v: share[v])
        if share[small] >= min_share:
            break
        cent = {v: E[[l == v and o for l, o in zip(labels, ok)]].mean(0) for v in voices
                if any(l == v and o for l, o in zip(labels, ok))}
        others = [v for v in voices if v != small and v in cent]
        if small in cent and others:
            target = max(others, key=lambda v: float(cent[small] @ cent[v]) / (np.linalg.norm(cent[v]) * np.linalg.norm(cent[small]) + 1e-9))
        else:
            target = max((v for v in voices if v != small), key=lambda v: share[v])
        labels = [target if l == small else l for l in labels]
    for i in range(1, len(labels) - 1):
        if labels[i - 1] == labels[i + 1] != labels[i] and dur[i] < short_s:
            labels[i] = labels[i - 1]
    return labels
```

## Appendix D: the known-answer benchmark (how section 2.1 was built and scored)

The conversations come from the repository's own corpus. `speaker_numbers` is QUILL's `quill.core.transcription.speakers.speaker_numbers`. Nemotron-3's spans come from the reference's `segments(probs)`.

```python
CORPUS = "C:/QUILL/tests/corpus/dictation"
SR = 16000
READERS = sorted(f"{lang}/{f}" for lang in ("en", "es") for f in os.listdir(f"{CORPUS}/{lang}") if f.endswith(".wav"))


def read(name):
    with wave.open(f"{CORPUS}/{name}") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def halves(clip):
    window, best, cut = 800, float("inf"), len(clip) // 2
    for at in range(int(len(clip) * 0.35), int(len(clip) * 0.65) - window, 160):
        e = float(np.mean(clip[at:at + window] ** 2))
        if e < best:
            best, cut = e, at + window // 2
    return [clip[:cut], clip[cut:]]


def conversation(names):
    clips = {n: halves(read(n)) for n in names}
    pieces, spans, truth, at = [], [], [], 0.0
    for half in (0, 1):
        for n in names:
            c = clips[n][half]
            spans.append((at, at + len(c) / SR))
            truth.append(n)
            pieces += [c, np.zeros(SR // 2, np.float32)]
            at += len(c) / SR + 0.5
    return np.concatenate(pieces), spans, truth


def accuracy(truth, labels):
    used_t, used_l, right = set(), set(), 0
    for (who, lab), n in Counter(zip(truth, labels)).most_common():
        if who in used_t or lab in used_l or lab is None:
            continue
        used_t.add(who); used_l.add(lab); right += n
    return right / len(truth)
```

Which conversations were used: all pairs, every third triple and every seventh four. With the 10 readers, that gives 45, 40 and 30 conversations.

```python
    convs = ([list(c) for c in itertools.combinations(READERS, 2)]
             + [list(c) for c in itertools.combinations(READERS, 3)][::3]
             + [list(c) for c in itertools.combinations(READERS, 4)][::7])
```

Scoring one conversation with Nemotron-3:

```python
P = diarize(audio, session)                                 # Appendix A
labels = speaker_numbers(spans, segments(P))                # each true turn -> the voice covering most of it
acc = accuracy(truth, labels)                               # best one-to-one mapping
found = len({x for x in labels if x is not None})          # number of speakers found
```

## Appendix E: the model's own configuration (pinned commit 353b6f8…)

`config.json` (1,623 bytes, SHA-256 `a758bf59…3c5`). Assert the offline values at load (section 5.3): `chunk_length` 340, `chunk_right_context` 40, `fifo_length` 40, `speaker_cache_update_period` 300. The `streaming_config` block describes NVIDIA's low-latency streaming mode, which is **not** used. In offline mode, transformers uses the top-level FIFO and update period and takes the cache length (264), the silence frames, the threshold and the boost rates from `streaming_config`.

```json
{
  "architectures": [
    "Nemotron3DiarizationForAudioFrameClassification"
  ],
  "audio_config": {
    "attention_dropout": 0.0,
    "dtype": "float32",
    "hidden_act": "gelu",
    "hidden_size": 512,
    "initializer_range": 0.02,
    "intermediate_size": 2048,
    "max_position_embeddings": 5000,
    "model_type": "nemotron3_diarization_audio",
    "num_attention_heads": 8,
    "num_hidden_layers": 31,
    "num_key_value_heads": 8,
    "num_mel_bins": 128,
    "partial_rotary_factor": 1.0,
    "rope_parameters": {
      "partial_rotary_factor": 1.0,
      "rope_theta": 10000.0,
      "rope_type": "default"
    },
    "subsampling_factor": 8
  },
  "chunk_length": 340,
  "chunk_right_context": 40,
  "dtype": "float32",
  "fifo_length": 40,
  "head_config": {
    "audio_hidden_size": 512,
    "dtype": "float32",
    "hidden_size": 192,
    "model_type": "",
    "num_speakers": 8,
    "subsampling_factor": 8
  },
  "initializer_range": 0.02,
  "model_type": "nemotron3_diarization",
  "speaker_cache_update_period": 300,
  "streaming_config": {
    "dtype": "float32",
    "fifo_length": 264,
    "latest_frames_score_boost": 0.05,
    "min_positive_scores_rate": 0.5,
    "model_type": "",
    "num_speakers": 8,
    "prediction_score_threshold": 0.25,
    "speaker_cache_length": 264,
    "speaker_cache_silence_frames_per_speaker": 1,
    "speaker_cache_update_period": 222,
    "strong_boost_rate": 0.75,
    "subsampling_factor": 8,
    "weak_boost_rate": 1.5
  },
  "transformers_version": "5.18.0.dev0",
  "transformers.js_config": {
    "dtype": "fp32",
    "use_external_data_format": true
  }
}
```

`preprocessor_config.json`:

```json
{
  "feature_extractor_type": "NemotronAsrStreamingFeatureExtractor",
  "feature_size": 128,
  "hop_length": 160,
  "n_fft": 512,
  "padding_side": "right",
  "padding_value": 0.0,
  "preemphasis": 0.97,
  "return_attention_mask": true,
  "sampling_rate": 16000,
  "win_length": 400,
  "processor_class": "Nemotron3DiarizationProcessor"
}
```

## Appendix F: sources

- **Model card:** https://huggingface.co/nvidia/Nemotron-3-Diarization (OpenMDW-1.1, released 2026-09-23, not gated). Its subcards are `privacy.md`, `safety.md`, `bias.md` and `explainability.md` in the same repository.
- **ONNX:** https://huggingface.co/onnx-community/Nemotron-3-Diarization-ONNX, commit `353b6f8ad2cac3580e982d7fbdf0a010786b0406`.
- **Licence:** https://openmdw.ai/license/1-1/ (OpenMDW-1.1, last updated 2026-05-27).
- **NVIDIA's announcement:** https://huggingface.co/blog/nvidia/nemotron-diarization.
- **Upstream logic:** Hugging Face transformers 5.27.1 (Apache-2.0):
  - `models/nemotron3_diarization/modeling_nemotron3_diarization.py` (`Nemotron3DiarizationSpeakerCache`, the offline `forward`)
  - `models/nemotron_asr_streaming/feature_extraction_nemotron_asr_streaming.py`
  - `audio_utils.py` (`mel_filter_bank`)
- **sherpa-onnx:** pull requests #4032 and #4119 add Sortformer support; they were not merged on 2026-12-16. If they land, prefer sherpa-onnx and delete the port.
