# Transcription plan: one shared transcription component for QUILL, QUILL Lite, QUILL Transcribe and QUILL Cast (15 December 2026)

**Status: a plan for Jeff to read. Nothing in it has been built.** The research appendices are at the bottom of this file:
- **C**: transcript structure, options and navigation, plus the shared Word, Markdown, text and HTML exporter.
- **A**: models, licences, and Microsoft's and OpenAI's services.
- **B**: the code survey, including Cast's menus, status bars and notifications.

The requirements Jeff stated (R-STATUS, R-NOTIFY, R-MENUS, R-OTHER) sit between appendices C and A. This plan answers each one.

## 1. Does this make sense? Yes, and most of the parts already exist

Everything asked for fits together, and the family is closer than it looks:

1. **The shared pipeline already exists, and three apps already share it.** "Transcribe a Recording" (Shift+F5) runs one implementation in QUILL, QUILL Lite and QUILL Transcribe.
   - Its queue keeps working in the background and survives a restart.
   - It runs one job at a time across every app on the machine.
   - It checks for cancellation after about every second of audio.
   
   Cast is the only one of the four that does not use it. **The plan extends this pipeline; it does not start a second one.**
2. **Speaker identification is already built, measured, and switched off.**
   - The code is torch-free sherpa-onnx diarization in `core/windows_dictation/post_passes.py`.
   - On 2026-10-17 it labelled 92% of turns correctly with 2 voices and 89% with 3. It used about a fifth of one thread and under 400 MB.
   - It lacks a catalogue entry for its two small models, and a switch. Both licences are permissive: MIT and CC BY 4.0.
3. **The phrase timings Cast needs are computed and then thrown away.** The pipeline knows when each phrase starts and ends, but it keeps only each paragraph's start. Keeping them is a small change, and it gives Cast the timed lines that clips, chapters, search and AI use.
4. **Licensing is fine, as Jeff thought** (appendix A.1).
   - Every model QUILL offers allows free use and redistribution with attribution.
   - The Nemotron confusion is resolved. The model was relicensed twice in June, and QUILL's copy postdates both, so it is under OpenMDW-1.1, which is permissive.
   - The restrictive licences are all on models QUILL does not use: SenseVoice, Reverb, DiariZen and one Granite variant.
5. **What is genuinely missing:**
   - a structured transcript, with speakers, sections and turns, instead of plain text;
   - the shared exporter;
   - the Progress window;
   - transcription in the status bars;
   - Windows notifications for transcriptions;
   - Cast's commands, its notices and its menu layout.

**The real risk is that there are four transcription stacks today:**

| Stack | What it is | Used by |
|---|---|---|
| **A** | The shared pipeline | Transcribe a Recording |
| **B** | An older provider layer | Cast chapters, WordPress, the Watch Folder, and QUILL's Tools > Speech > Transcribe Audio or Video (Offline) |
| **C** | AI > Transcribe Audio: OpenAI whisper-1 and Deepgram. Its pyannote branch imports torch. | QUILL |
| — | A hidden Vosk pass | Cast's chapter finder |

They choose engines by different rules, keep models in different folders, and use two separate Deepgram key stores. **The plan moves all of them onto stack A.** Otherwise "the user's choice of model" would be honoured in one place and ignored in three.

## 2. The shared component

There are two layers, following the house split: **core** (no wx, strict-typed) and **UI** (the shared windows, hosted by each app).

| Piece | Layer | What it is | Built from |
|---|---|---|---|
| **Transcription service** | core (`quill/core/transcription/`) | One entry point: `transcribe(job) -> TranscriptDocument`. It chooses the engine from the job: the user's choice, or for chapter boundaries the chapter ladder. Then it decodes, finds speech, recognises, finds speakers and tidies. | Stack A: `FileTranscriber`, `file_models`, the model store and the cloud registry. `transcribe_audio_file` becomes a thin call into it. |
| **TranscriptDocument** | core | The structured transcript: meta, speakers, sections, turns, paragraphs, phrases with start and end, summary and actions (appendix C.4) | New; replaces four text conventions |
| **Speaker finder** | core | Torch-free speaker finding after recognition. It takes a speaker count or "not sure", and gives each phrase to the speaker it overlaps most. | `post_passes.py` |
| **Exporter** | core + io | `render(doc, format, options)` to Word, Markdown, plain text or HTML, plus captions (VTT, SRT, Podcasting 2.0 JSON) | `docx_writer`, `html_page.standalone_html`, `markdown_extensions` (C.5) |
| **Progress model** | core | Jobs, steps, percentage, estimate, detail and history, written to the durable queue so **every app sees the same job** | `file_queue.py`, `activity.LOG`, `TaskManager` |
| **Transcribe dialog** | ui | Today's Shift+F5 dialog. It gains speakers, output format, show or hide speakers and timestamps, and cloud services. | `dictation_transcribe_dialog.py` |
| **Progress window** | ui | Section 6 | Grows out of "Transcriptions on This Computer" (Ctrl+Shift+PageUp), which already has Open, Retry, Stop and Forget |
| **Status cell** | ui | One shared status-bar cell with a button that opens the Progress window | Modelled on Cast's downloads cell |
| **Notification sink** | ui | Notices, a Windows toast when the app is in the background, quiet hours, and a target every app can open | `core/notifications.py`, `ui/toast.py`, `quiet_hours` |
| **Transcript reader** | ui | The shared reader, plus moving by speaker, section and time, renaming speakers, and show or hide | `ui/transcript_reader.py` (already shared by Cast and Radio) |
| **Cloud setup** | core + ui | One guided way to turn on Microsoft and OpenAI transcription (section 5) | `cloud/credentials.py`, `cloud/consent.py`, `cloud_transcribers.azure_mai` |

**Hosts:** QUILL, QUILL Lite, QUILL Transcribe and QUILL Cast, plus Radio for the reader only. Each answers the existing host hooks (`_dictation_parent`, `_dictation_say`, `_dictation_status` and the rest). Cast gains them on `PodcastsAppFrame`, with defaults where it has no dictation profile.

**Each job knows where its result goes.** An editor opens the result as a document. Cast writes it into its transcript cache, both the text and the timed VTT, and that alone makes it work everywhere Cast already reads transcripts: clips, chapter finding, library search, Search Everywhere, Summarise, Name These Chapters, Ask, What Did I Miss, and Post This Episode to WordPress.

## 3. Models: what to offer and what to suggest

Every local model runs torch-free through sherpa-onnx on the processor alone. Details, sizes and sources are in appendix A.

| Use | Recommended default | Also offered | Why |
|---|---|---|---|
| **English recordings** | **Parakeet Unified EN 0.6B** (already in the catalogue) | Nemotron 3.5, Whisper turbo, Moonshine base | The best published English accuracy QUILL has (5.91). It won QUILL's own 2026-10-22 test, and it does an hour of audio in about 2 to 4 minutes on the processor. |
| **25 European languages** | **Parakeet Ultra** (new; replaces Parakeet v3) | Nemotron 3.5 (40 locales), Whisper turbo | Same size as v3 and clearly better (25-language FLEURS 9.55 against 11.62). CC BY 4.0. |
| **Chinese, Japanese, Korean, Vietnamese, Arabic** | **Whisper turbo** | Qwen3-ASR 0.6B, FireRedASR2 (Chinese) | 99 languages, MIT. (Cohere Transcribe 2.0 Nano was removed: no released sherpa-onnx can run it.) |
| **Any other language** | Whisper turbo | Whisper base | 99 languages, MIT |
| **Fast, low-power** | Moonshine base (English) | Whisper base, built-in tiny | Small and quick |
| **Live dictation** (unchanged) | Nemotron 3.5 Streaming | — | Jeff's 2026-10-05 decision stands. Its language list widens to 40 locales. |
| **Speakers** | **sherpa-onnx speaker finding**: pyannote segmentation 3.0 (MIT) with TitaNet small (CC BY 4.0) or 3D-Speaker CAM++ (Apache-2.0) | Cloud: Microsoft (section 5) | Already built. Upgrade to **NVIDIA Nemotron-3-Diarization** (OpenMDW-1.1) when sherpa-onnx merges support for it (PR #4119): about 2 minutes per hour, and it counts the speakers itself. |

**Catalogue changes:**
- **Add:** Parakeet Ultra, and the two speaker models.
- **Optional, after a test run:** Qwen3-ASR 0.6B and distil-large-v3.5. **Rule (Jeff, 15 December 2026): a model that fails its test and cannot be recovered is removed from the list and the plan.** Cohere Nano was removed on that rule.
- **Fix:**
  - `FILE_RANK` wrongly puts Parakeet v3 first. It should be Unified for English, then Ultra.
  - Parakeet v3's pin is two re-exports behind.
  - Whisper large-v3 should name both its licences.
  - Nemotron's language list should be widened.
- **Consider dropping:** Whisper medium and large-v3, which are slow on the processor and covered by turbo. **Jeff decides.**
- **Retire:**
  - whisper.cpp tinydiarize as the way speakers are found;
  - Faster Whisper and whisper.cpp, once stack B is folded in.
- **Never:**
  - pyannote.audio, because it needs torch;
  - SenseVoice, Reverb and DiariZen, because of their licences;
  - Nemotron 3.5 Transcribe 30B, because it needs a data-centre graphics card.

**Suggest a download by need, not by default.** The first time Paul transcribes without a suitable model, the dialog says which download would suit the language, with its size and a time estimate. It downloads only if he chooses. Nothing downloads on its own.

## 4. Speaker awareness

- **In the Transcribe dialog:**
  - **Find speakers** (a checkbox): on by default in Cast and Transcribe, off in QUILL and Lite, and remembered.
  - **How many speakers**: *Not sure*, or 2 to 8. Cast fills it in from the episode's `<podcast:person>` tags when the feed has them.
  - The dialog says plainly that giving the number makes the result much better. Guessing the count is the weak point of today's models: about 35% errors when guessing, against about 8% when the count is given.
- **Labels and names:**
  - Speakers are numbered "Speaker 1", "Speaker 2" and so on, in the order they first speak.
  - **Rename Speakers...** changes every turn at once, in the reader and in every export, and the names are remembered for that recording.
  - In Cast, the names offered come from `<podcast:person>`.
- **AI naming:** Transcribe's "Speakers, Sections and Summary" (Ctrl+F3) becomes a shared action that reads the structured transcript.
  - It names speakers from what they say, and never invents a name.
  - It adds sections, and a summary at the **top**.
  - It shows its changes before applying them.
  - It needs AI, and it is a family AI row placed by `ai_menu_layout`.
- **Cloud alternative:** Microsoft's speaker labels (section 5).
- **Time cost:** about 6 minutes per hour of audio on a typical processor, shown in the estimate before Paul starts. It falls to about 2 minutes with Nemotron-3-Diarization.

## 5. Microsoft's transcription, and OpenAI's

**What is generally available** (appendix A.4):

| Service | Status | Price | Speakers | Recommendation |
|---|---|---|---|---|
| **Azure Fast Transcription, standard model** | **GA** | $0.36 per hour | Yes, 2 to 35 | **Add**: the clearly-GA fallback |
| **MAI-Transcribe-2** (Microsoft's own model) | **GA in the Foundry catalogue.** One older report said preview, so a live check confirms it before release | $0.54 per hour (list); a promotional price runs through 31 December 2026 | Yes (shorter recordings) | **Add as the recommended Microsoft choice** if the check passes. QUILL already has its definition (`azure_mai`); nothing calls it yet. |
| **MAI-Transcribe-2.5** (3 December 2026) | **Public preview** | $0.10 per hour | Yes, much better | **Not added while in preview.** A one-word change when it reaches GA; the plan keeps the slot ready. |
| Azure OpenAI gpt-transcribe | GA | $0.27 per hour | **No** | Through the OpenAI path, without speakers |
| Azure OpenAI gpt-4o-transcribe-diarize | GA, retiring 15 April 2027 | — | Yes | **Not added** (retiring) |

- **OpenAI:**
  - gpt-transcribe ($0.27 per hour) appears on its own, because QUILL reads OpenAI's model list live, and it becomes the only OpenAI transcription model QUILL offers.
  - **The deprecated models are removed now, not at their shutdown date (Jeff, 15 December 2026):**
    - gpt-4o-transcribe;
    - gpt-4o-mini-transcribe, with its dated snapshots;
    - gpt-4o-transcribe-diarize, which is already excluded;
    - whisper-1.
  - All four shut down on 26 February 2027. QUILL stops listing and calling them in phase 0:
    - the live model list filters them out;
    - a saved choice of one of them moves to gpt-transcribe and says so once;
    - stack C's whisper-1 call goes with it.
  - Paul is told plainly that OpenAI does not find speakers and Microsoft does.
- **Google Gemini (Jeff, 15 December 2026): recommended as a third cloud choice.** See section 5a and appendix D.
- **Two fixes in code that already exists:**
  - ElevenLabs moves from `scribe_v1`, reported deprecated, to `scribe_v2`.
  - The Azure size cap matches the documented limit for the API version QUILL calls: under 250 MB and 2 hours, not 300 MB.

## 5a. Google Gemini

**Recommendation: add "Google Gemini (your own key)", using `gemini-transcribe-1`** (appendix D).

- **What it is:** Google's model built for transcribing recordings, released on 10 December 2026.
- **Its status:** **labelled Stable** on its model page, and "generally available" in Google's announcement. That meets the no-preview rule.
- **Its key:** it uses the Gemini key people already save in Choose Your AI, so there is nothing new to set up for anyone who has one.

| | Gemini Transcribe 1 |
|---|---|
| **Price** | About **$0.20 per hour** on a paid key: about $0.11 for the audio plus the text it returns. **Free tier** available (300 requests a day) |
| **Length** | Up to **8 hours** per recording |
| **Speakers** | Yes, up to 8, but **only on 15 minutes or less per request** |
| **Timestamps** | Word-level; the best timing of any service tested (97% of words within 0.2 s, in one independent test) |
| **Languages** | 93, with automatic detection |
| **My Words** | Up to 1,000 terms of custom vocabulary |
| **Accuracy** | 2.2% on clean speech (Google's own figure). Independent meeting tests: 15% (headset) and 22% (far microphone), better than Whisper large-v3, though its mistakes are mostly dropped words |

**How QUILL would use it:**
- **Without speakers:** the whole file goes in one request, as a background job that QUILL checks on until it is done. Word times come back with it.
- **With speakers:**
  - QUILL cuts the recording into pieces of 14 minutes or less, at silences its own voice detection finds, with a small overlap.
  - It sends each piece separately and shifts the times back into place.
  - **It matches speakers across pieces** with the local speaker model on the overlaps, because Gemini numbers speakers afresh in each piece.
  - Above 15 minutes, Google's own model card and an independent test show speakers silently merged and words dropped. So QUILL never sends more than that with speakers on.
- **Retries** with back-off when Google says it is busy (reported on launch day).
- **Wiring:** a module of its own (`quill/core/speech/gemini_transcribe.py`), a host-only kind like `azure_mai`, a network egress row, and the Gemini key read through `load_provider_api_key("gemini")`.

**Privacy: Paul must be told every time**, because QUILL cannot tell a free key from a paid one. On the **free tier**:
- Google may use the recording and the transcript to improve its products;
- people at Google may read them;
- Google itself says to send nothing sensitive, confidential or personal.

With billing on, Google does not use them for that, but keeps them for a limited time to check for misuse. The consent text says both. It also recommends a local engine for private recordings. The free tier is never recommended in the EEA, the UK or Switzerland, where Google's terms allow only paid use.

**What is not offered:**
- **Google Cloud Chirp 3** for recordings. It is generally available, but costs about $0.96 per hour and needs a Cloud project, a service account and a storage bucket. It stays the dictation engine it already is.
- Gemini's general chat models, prompted to transcribe. They give unreliable speakers and timestamps.
- Preview Gemini models.
- **The fallback:** `gemini-3.5-transcribe` is kept in reserve only, in case Transcribe 1 proves unreliable. It is the previous generation, and it is not in preview.

**Caution, not a blocker:** the model is five days old. Re-check its price and limits before release.

**A rich way to turn it on: "Set Up Cloud Transcription..."**

One shared guided window. It is reached from:
- the Transcribe dialog's model list ("Add a cloud service...");
- AI > Accounts and Usage;
- the Progress window's Settings.

Its steps:
1. **Choose a service:** Microsoft (recommended when speakers matter), Google Gemini, or OpenAI, each with your own key. Each choice shows its price per hour, whether it finds speakers, its file limits, and that the audio leaves the computer.
2. **Connect:**
   - Microsoft: paste the Speech resource key and region, or the endpoint. A link goes straight to the Azure portal page that holds them, and Paste reads the clipboard.
   - OpenAI: the existing "Use My Own AI Key".
3. **Test:** a built-in 3-second sample is sent, and the result is spoken, for example "Microsoft MAI-Transcribe answered in 1.2 seconds".
4. **Consent:** the family's per-provider, per-version consent. Each recording is still confirmed when it is sent, as today.

How it behaves:
- The key is stored in Windows Credential Manager (`cloud/credentials.py`), never in the settings JSON.
- It is refused in Safe Mode.
- Every new network call gets a row in the egress audit.

**Through AI:**
- Ask can answer "How do I get speaker labels from Microsoft?" and offer to open the setup at the right step. That is an Ask tool: Ask opens the window and Paul does the typing.
- **Which AI Am I Using** also says which transcription engine is in use, and whether it is local or cloud.

**Cost before sending:** the dialog shows, for example, "This recording is 58 minutes: about 52 cents with Microsoft". Cloud is never the suggested choice; that rule already exists.

## 6. Background work, the status bar and the Progress window (R-STATUS)

**What exists today:**
- Jobs run on the task manager.
- The status bar shows "Transcribing X: NN percent".
- The percentage is spoken quietly at each quarter, and a sentence is spoken at the end.
- "Transcriptions on This Computer" is a modal list that refreshes every 1.5 seconds.

**What is wrong:**
- QUILL's background-tasks cell does not see transcriptions.
- Cast and Radio show nothing.
- The modal list blocks the app while it is open.
- A job run by QUILL is invisible in Cast's Activity, although the two apps share one queue.

**The design:**

- **One running job across the family, as today.** It runs in whichever app holds the machine-wide runner lock.
  - Its progress goes into the shared queue file, at most about once every 2 seconds and at every change of step, so **every app reads the same live state**.
  - QUILL, Transcribe and Cast share one data root. Lite keeps its own private queue, which is what keeps it portable.
- **The status bar, in every app.**
  - A **Transcription** cell joins QUILL's configurable cells, Lite's 12, Cast's 11 and Radio's. Transcribe moves to the same kind of cell bar.
  - It reads, for example, "Transcribing Episode 212, 42%, 6 min left", or "2 queued". It is hidden when the queue is idle.
  - F6 reaches it like any other cell. **Enter or a click opens the Progress window**: the button Jeff asked for.
  - QUILL's background-tasks cell counts transcriptions too.
- **The Progress window.**
  - **What kind of window it is:**
    - **A modeless top-level frame, not a dialog.** It is in the Alt+Tab list and on the Window menu, and it can stay open while Paul works.
    - It is "Transcriptions on This Computer", promoted. It keeps that window's key, **Ctrl+Shift+PageUp**, in every app, and is on each app's menu (section 8).
    - Close is bound through `bind_close_button`.
  - **The job list:**
    - one row per job: title, state, **percentage**, elapsed time, time left, engine;
    - the family list pattern: no checkboxes, and Move Up and Move Down reorder the queue.
  - **For the selected job,** a native progress gauge named with its percentage.
  - **A read-only detail box** with the full story:
    - the current step (decoding, finding speech, transcribing, finding speakers, formatting, saving);
    - how much audio has been heard, out of the total;
    - phrases, and speakers found so far;
    - speed, for example "4.2 times real time";
    - engine, model and language;
    - the output file and format;
    - warnings, such as "No speech in the first 2 minutes";
    - for a failure, the reason in plain words and what to try.
  - **Buttons:** Pause/Resume, Stop, Retry, Move Up, Move Down, Open Result, Open Folder, Copy Details, Settings..., Close.
  - **History:** finished jobs stay listed with their outcome, up to the last 50. Forget removes one.
  - **What it speaks:**
    - Only what the screen reader cannot know.
    - A row's text changing while it has focus is not announced; the reader already says it (GATE-13).
    - A job finishing while the window is open gets one sentence.
- **Hearing progress without opening anything.**
  - A new family command, **Say Transcription Progress**, speaks the cell's sentence and adds, for example, "and 2 queued".
  - It sits in each app's Activity group. Its key is chosen through the chord gates; it is a frequent command, so it should be an easy key.
  - Activity (Shift+F9) lists the running job in every app, including one run by another app, because it reads the shared queue.
- **The quiet spoken quarters stay**, but only when the app is in front. They follow the action-feedback setting, so "sound" plays a short tone instead of speaking.
- **Shared beyond transcription.** The progress model is generic. Cast downloads, Converter jobs, Scribe conversions and exports could later appear in the same window. That is a later, separate change: this plan builds the model so it is possible, and does not do it.

## 7. Notifications (R-NOTIFY)

**Today:**
- Transcription writes a notice into the shared store, which QUILL, Transcribe, Cast and Radio all read.
- There is **no Windows toast**, **no quiet-hours kind**, and **no sound on success**.
- **Cast shows these notices, but pressing Enter on one does nothing.**
- Lite's notification centre has no menu row; only a status cell reaches it.

**The plan:**
- **A transcription notice kind, for finished and for failed.**
  - It is added to `quiet_hours.Kind`.
  - Cast gets a **"Notify when a transcription finishes"** switch beside its six existing ones, and each app's preferences get the same.
  - Because these are new settings, they get rows in the settings-vocabulary audit and in the settings documentation.
- **A Windows toast when the app is not in front.**
  - It is gated by `toasts_enabled` (and each app's equivalent) and by quiet hours.
  - A failure uses the urgent kind, so it gets through quiet hours: "it did not work" is never held back.
  - Example: "Transcript ready: Episode 212, 58 minutes, 3 speakers."
  - Choosing it opens the result. For a failure, it opens the Progress window on that job.
- **Spoken and brailled** through each app's announcement service, never a bare speech call (GATE-BRAILLE).
  - Success follows the action-feedback setting.
  - Failures and counts are always spoken.
- **Every app can open every transcription notice.**
  - The notice names its job and where the result went.
  - Cast's `open_notification_target` gains that branch, so Enter opens the transcript in Cast's reader, or the document in QUILL.
  - Notices raised by QUILL or Transcribe work in Cast as a result.
- **Lite gets a Notifications menu row**, and QUILL gets the matching route in the same change (the Lite rule).

## 8. The commands, by app

**QUILL Cast (new):**

| Command | Where | Notes |
|---|---|---|
| **Make a Transcript of This Episode...** | Transcript menu; episode context menu | The shared dialog with Cast's defaults. The result goes into Cast's cache. |
| Make a Transcript of This Chapter... | Transcript menu; Chapter List | Uses the shared pipeline and the user's model, no longer "the first installed model" |
| **Read Transcript** | Transcript menu (today it is on the context menu only) | Published, or made by QUILL |
| **Save Transcript As...** | Transcript menu | Word, Markdown, Plain text or HTML, plus Captions (VTT, SRT, JSON) |
| Open Transcript in QUILL | Transcript menu | — |
| **Show Speakers** (on or off) and **Timestamps ▸** (None, Section Headings, Each Turn, Each Paragraph, Every N Minutes) | Transcript menu, and keys in the reader | Section C.6 |
| **Rename Speakers...** | Transcript menu; reader | — |
| **Speakers, Sections and Summary...** | AI menu | The shared AI action (section 4) |
| **Transcription Progress...** (Ctrl+Shift+PageUp) and **Say Transcription Progress** | Transcript menu; status cell | Section 6 |

- **Post This Episode to WordPress:** its "Make a Transcript" button uses the shared pipeline, and **its transcript is saved to Cast's cache**. Today it is thrown away.
- **Cast's chapter finder** keeps its fast pass for finding boundaries, but gets it from the shared service instead of calling Vosk itself.

**QUILL, QUILL Lite and QUILL Transcribe:**
- **The Shift+F5 dialog** gains: speakers and how many, output format, show speakers, timestamps, and the cloud services.
- **Where the result opens:**
  - QUILL and Lite open it as a structured document, with real headings and one paragraph per turn. Save As offers all four formats.
  - Transcribe's Review Transcript window gains the reader keys and the format choice, and saves as **Word** by default.
- **The unused "destination" option** becomes real: "Put the transcript: in a new document / at the cursor". QUILL and Lite offer it, and the default is a new document.
- **QUILL's three other transcription commands fold into this one:**
  - AI > Transcribe Audio > Transcribe Audio File... (whisper-1 and Deepgram, on a raw thread, not queued);
  - Tools > Speech > Transcribe Audio or Video (Offline)...;
  - the WordPress transcript.
  
  Each becomes the shared dialog, opened with the right defaults. Their menu rows stay where people know them for at least one release. **This also ends the only way QUILL is ahead of Lite on transcription today.**
- **QUILL's menu depth:** Transcribe a Recording is three levels deep today (Tools > Speech > Live Dictation). It becomes a direct row of **Tools > Speech**, one level shallower.
- **The Lite rule:** every command, setting and toggle lands in QUILL in the same change. That includes the command-table rows, `_ROWS`, the parity tables, the GATE-LITE-COVER tests, F1 help and the Key Describer titles.

## 9. Cast's menus reorganised (R-MENUS): a proposal for Jeff to approve

**Today:** the real menu bar of a new install, counted on 2026-12-15 (appendix B.6).

| Menu | Rows, counting submenus | Direct rows |
|---|---|---|
| Podcasts | 29 (38 with Advanced on) | 21 |
| Edit | 6 | 6 |
| View | 32 | 22 |
| **Episode** | **49** | **46** |
| Downloads | 3 (5) | 3 |
| Window | changes as windows open | — |
| **Help** | **46** (50) | 24, of which AI Features alone is 22 |

There are **no transcript rows at all**, AI is buried in Help, and Episode mixes playback, sleep, sound, bookmarks, clips, notes, WordPress and statistics.

**Proposed.** The target is no menu over about 20 direct rows, and no submenu over 10.

| # | Menu (Alt letter) | Holds | Direct rows (about) |
|---|---|---|---|
| 1 | **Podcasts** (P) | Refresh, Add, Browse, folders, Add Personal Audio, Follow ACB Media; Settings for This Podcast, Feed Check, Feed Repairs, Open Episode Link; **Spotify ▸** (Connect, Browse; moved from Help); Preferences; Send to Tray, Exit | 18 |
| 2 | **Edit** (I) | Unchanged | 6 |
| 3 | **View** (V) | Find and the views (Inbox through Places); Show ▸; Sort Episodes ▸; **Sort Podcasts ▸** (moved from Podcasts); **Library and Inbox ▸** (Hide Caught-Up, Inbox Folder Mode, Inbox Folder, Rearrange); **Lineups** (moved from Episode); the status bar, Advanced Features, Customize Features | 20 |
| 4 | **Episode** (E) | The status read-out; Chapter List; Bookmark This Moment, Bookmark with a Note, Bookmarks in This Episode, **Bookmarks...** (moved from Help); Make Clip, Clips; Add Episode Note; About This Episode; Player Information; Now Playing; Mark All as Played, Start from the Beginning, Keep This Episode; Post This Episode to WordPress; Convert Linked Document | 17 |
| 5 | **Playback** (B), **new** | Play/Pause, Stop, Mute, Volume Up and Down; Skip Forward and Back; **Speed ▸** (Up, Down, Normal, Set Speed); Go to Position, Back to Where I Was, Skip Silence; Next and Previous Chapter; Play Queue Run ▸; Stop After This Episode; **Sleep ▸** (Sleep Timer, Sleep at End, Extend 5 Minutes); **Sound ▸** (Enhancements, Output Mode, Output Device, App Sounds); Where Am I?, Time Remaining, Say Current Episode | 20 |
| 6 | **Transcript** (T), **new** | The section 8 rows | 11 |
| 7 | **Downloads** (D) | Unchanged | 3 |
| 8 | **Tools** (O), **new** | Scribe for Documents ▸ (moved from Podcasts); Watched Folders; Carry My Place Between Machines; Resume Last Episode on Launch; Listening Statistics; Global Hotkeys; Quiet Hours; Export My Setup, Import My Setup | 9 |
| 9 | **AI** (A), **new** | AI Features, moved out of Help and laid out by `ai_menu_layout` like every other app's AI menu, plus Speakers, Sections and Summary | 17 |
| 10 | **Window** (W) | Unchanged | — |
| 11 | **Help** (H) | Command Palette, Keyboard Shortcuts, Shortcuts Sheet, Go To; Support, Recent Problems, Activity, Repeat Last Result, Notifications; Tutorials, User Guide, Release Notes, What's New; Check for Updates, Release Channel; About | 17 |

**Rules for the move:**
- **No command changes its key.** Only where it is listed changes.
- **The order follows Microsoft's:** the File-like menu first, then Edit and View, then Cast's own menus, then Tools, with Help last. The AI menu sits before Window, as in QUILL.
- **Every top-level menu keeps one unique Alt letter.** Four letters are new: B, T, O and A. GATE-14 must confirm that no control in Cast's main window uses &B, &T, &O or &A, or that control moves to another letter.
- **Updated in the same change:**
  - the family menu-chords snapshot;
  - GATE-DOCMENU;
  - the Cast user guide;
  - the keyboard reference.
- **The menu-shape gate does not cover Cast or Transcribe today.** The plan adds them, so the new layout cannot drift.
- **A row-by-row before-and-after table** of every Cast row goes to Jeff before anything moves. It is generated from the real menu bar by the survey's dump script.

**Other apps were counted but are not reorganised here:**
- QUILL's Tools (286 rows), Format (180) and Edit (96) are very long.
- So are Lite's Edit (87) and Tools (63).
- Transcribe has no menu over 20.

Reorganising QUILL and Lite would be its own plan. **Only Cast is reorganised in this work, unless Jeff says otherwise.**

## 10. Recommended defaults

| Setting | Default | Notes |
|---|---|---|
| Model for recordings | Parakeet Unified (English), Parakeet Ultra (European), Whisper turbo (others); built-in Moonshine tiny if nothing is downloaded | The dialog suggests the right download |
| Live dictation model | Nemotron 3.5 (unchanged) | — |
| Find speakers | On in Cast and Transcribe; off in QUILL and Lite | Remembered per app |
| How many speakers | Not sure; in Cast, filled from `<podcast:person>` | — |
| Show speakers | On | C.6 |
| Timestamps | Section headings only | C.6 |
| Verbatim | Clean (fillers removed) | Today's `remove_fillers` preference |
| Sections | Chapters when present; otherwise AI topics if AI was run; otherwise none | — |
| Summary | At the top, when AI made one | — |
| Output format | Cast: Markdown (its cache and reader), and Save As remembers the last choice. Transcribe: Word. QUILL and Lite: open as a document | One shared picker, remembered per app |
| Where the result goes (QUILL, Lite) | A new document | "At the cursor" is offered |
| Cloud | Off, never suggested, consent for each recording | Unchanged rule |
| Status cell | Shown while a job runs or waits; hidden when idle | Cast, Lite, QUILL, Radio, Transcribe |
| Toast when done | On while the app is in the background | Respects quiet hours (failures excepted) and the app's toast switch |
| Spoken quarters | Quiet, and only when the app is in front | Follows action feedback |
| Jobs at a time | One, across the family (unchanged) | Keeps the processor free for Paul's work |

**Small changes to other apps:**
- **Radio:** the reader keys, a status cell, and opening transcription notices.
- **QUILL:**
  - three older commands fold into the shared one;
  - Transcribe a Recording moves up a level;
  - the background-tasks cell counts transcriptions;
  - every Word file gains real properties, the right language, and no empty paragraphs.
- **Lite:** a Notifications menu row.
- **Transcribe:** the cell status bar.
- **Every app:** Say Transcription Progress.

## 11. Bugs found on the way

Fixed and documented on main (30cf2ebb9, 15 December 2026): Word files' author, date, title, language and empty paragraphs; Cast's VTT speaker names; `FILE_RANK`; the HTML export's language and main landmark; ElevenLabs `scribe_v1`; OpenAI's four transcription models; the WordPress transcript; `gemini-2.5-pro`; Google dictation's global region. Still open:

1. **The Azure MAI size cap** is 300 MB, above the documented 250 MB. Fixed in phase 6, with the rest of the Azure work.
2. **`FileJob.destination`** is dead code. Picked up with the result destinations in phase 3.

## 12. Phases (reordered by Jeff, 15 December 2026: smaller pieces first, Microsoft and Azure last)

Phases overlap where the pieces do not touch the same code. Small, independent pieces go first.

| Phase | Contents | Gates and tests |
|---|---|---|
| **0. Fixes and retired models** (**done**, on main) | Section 11's fixes, and **every retired or deprecated model removed** (the list below). A saved choice of a removed model moves to its named replacement and says so once | A test for each fix. The Word test opens each produced .docx and checks: no empty paragraphs, a title, a language, headings in order, a real author. A test that each removed model id appears in no list a person can choose from |
| **1. Core**, starting alongside phase 0 with its small pieces | First: phrase start and end kept; the model catalogue (FILE_RANK, Parakeet Ultra, the Parakeet v3 pin, Nemotron's 40 locales, the Whisper licence row). Then: `TranscriptDocument`, the exporter, the speaker finder switched on with its two models catalogued, and the transcription service over stack A | mypy on core and io; a round-trip test for each format; a speaker test on a 2-voice and a 3-voice fixture; GATE-PERF on a long transcript; the egress audit for the model downloads |
| **2. Progress and notifications** | The progress model in the shared queue; the Progress window; status cells in five apps; Say Transcription Progress; the notice kind, toast and quiet hours; Cast opening transcription notices; Lite's Notifications row | wx_session_app UI tests; F1 inline help; GATE-14; GATE-13; GATE-BRAILLE; the dialog inventory and `bind_close_button`; GATE-REACH; GATE-DPI; settings vocabulary and settings documentation |
| **3. Hosts** | Cast's host hooks, result destination and Transcript commands; the dialog's new options; the reader's keys and show or hide; QUILL's three older commands folded in; Transcribe's default of Word | GATE-LITE-COVER, parity tables, the bound-command gate, documentation chords, GATE-DOCKEY, Key Describer, the keyboard and F1 references |
| **4. Cast menus** | Section 9, after Jeff approves the before-and-after table | Menu accelerators; menu shape (extended to Cast); GATE-14; the chords snapshot; GATE-DOCMENU; the Cast user guide |
| **5. Cloud: Google Gemini and OpenAI** | Set Up Cloud Transcription (Gemini and OpenAI first); Gemini Transcribe 1, with 14-minute pieces when speakers are wanted; gpt-transcribe; Ask's setup tool; Which AI Am I Using naming the engine | Network egress rows; Safe Mode refusal; consent tests; keys never in JSON |
| **6. Microsoft and Azure** (last: needs the most new wiring) | Azure Fast Transcription and MAI-Transcribe-2 with speakers, added to Set Up Cloud Transcription; the Azure size cap set to the documented 250 MB; MAI-Transcribe-2.5 when it is GA | As phase 5, plus a live check that MAI-Transcribe-2 is GA before release |
| **7. Consolidation** | Stack B's callers moved onto the service; stack C retired; the second Deepgram key store merged; whisper.cpp and Faster Whisper put on a retirement path | The egress audit loses two rows; the module size budget ratchets down |
| **Docs** | Alongside each phase: user guides, the shared help, the keyboard reference, release notes. The website only when Jeff says publish | The documentation chord gates; site links |

**Retired and deprecated models:** removed on main (30cf2ebb9). A saved choice moves to its replacement and says so once; the QUILL, Lite and Transcribe guides and the changelogs explain each one. The later sweep (Gemini read-aloud, OpenAI chat and read-aloud, Gemini and OpenAI pictures) is in the progress table at the top.

- Phase 0 is on main. Phases 1, 2, 3 (chapter measurement), 4 and 5 are under way; Microsoft's engine code (phase 6) is on main from Codex, not yet wired in.
- Nothing is released, uploaded or published without his word.

## 13. Decisions for Jeff

**Jeff approved the whole plan on 15 December 2026** ("get the entire plan done end to end"): every recommendation below now stands as decided. T5, T11 and T15 were decided individually. T4, Cohere Nano, was removed: it cannot run on any released sherpa-onnx.

| # | Question | Recommendation |
|---|---|---|
| T1 | The shared component, and moving all four stacks onto one | **Yes**. Otherwise the user's choice of model is ignored in three places |
| T2 | The default for English recordings | **Parakeet Unified**. Nemotron stays the dictation default and the suggested download for dictation |
| T3 | Parakeet Ultra in place of Parakeet v3 | **Yes**, keeping v3 for people who already have it |
| ~~T4~~ | Cohere Transcribe 2.0 Nano for Asian languages and Arabic | **Removed (Jeff, 15 December 2026):** no released sherpa-onnx can run it |
| ~~T5~~ | Drop Whisper medium and large-v3 from the catalogue | **Decided by Jeff on 15 December 2026: deprecated in phase 0.** No longer offered for download; existing copies keep working |
| T6 | Turn on local speaker finding (sherpa, already built) | **Yes**; upgrade to Nemotron-3-Diarization when sherpa supports it |
| T7 | Microsoft: Fast Transcription and MAI-Transcribe-2 now; MAI-Transcribe-2.5 when it is GA | **Yes** |
| T8 | Fold QUILL's AI > Transcribe Audio File and Tools > Speech > Transcribe Audio or Video into the shared dialog | **Yes**, keeping their menu rows for one release |
| T9 | Default output format per app: Cast Markdown, Transcribe Word, QUILL and Lite a document | As proposed |
| T10 | Find speakers on by default in Cast and Transcribe, off in QUILL and Lite | As proposed |
| ~~T11~~ | Cast's menu layout in section 9 | **Approved by Jeff on 15 December 2026**; being built |
| T12 | Section headings in plain text: "Section: Name, 3:42" or upper case | **"Section:"**, so screen readers do not shout |
| T13 | Reorganising QUILL's and Lite's menus | **A separate plan later**; this work touches only Cast's menus |
| T14 | Add Google Gemini as a cloud choice | **Yes: Gemini Transcribe 1 (Stable)**, with your own Gemini key and pieces of 14 minutes or less when speakers are wanted (section 5a) |
| ~~T15~~ | Remove OpenAI's deprecated transcription models | **Decided by Jeff on 15 December 2026: remove them now** |

---

# Transcription plan, research appendix C: transcript structure, options and navigation (15 December 2026)

Research only; nothing was changed. This appendix supports the transcription plan (the plan itself, and appendices A on models and B on the code, follow as they are finished).

## C.0 What QUILL does today

| Where | What it does | Gaps against the goal |
|---|---|---|
| `quill/core/podcasts/transcripts.py` | `TranscriptCue(start_ms, end_ms, text, speaker)`. Parses VTT, SRT, Podcasting 2.0 JSON and YouTube json3. Writes text, VTT and SRT. | **A real bug:** the VTT/SRT parser strips `<v Name>` voice tags and never fills `speaker`, so the speaker names most publishers provide (VTT is what Apple ingests and the podcast namespace recommends) are thrown away. An SRT `Name:` prefix stays in the text. `cues_to_vtt` writes `Name: text` instead of `<v Name>text`. No JSON writer. |
| `quill/core/podcasts/transcript_export.py` | Markdown: H1 title, italic show name, automatic-captions notice, one line **per cue**; detail setting speakers / timestamps / both / plain. | One line per cue: a VTT with 3-second cues becomes hundreds of fragments, the speaker repeated on each. No sections, no turn merging, no paragraphs. `**` is read aloud when the .md is opened as plain text. |
| `quill/core/podcasts/transcript_choice.py` | Ranks feed transcript types: JSON > VTT > SRT > HTML. | Fine. |
| `quill/core/windows_dictation/file_transcribe.py` | Local file transcription; paragraphs break on a pause or after long talk; optional `[00:01:23]` prefix. | No speakers; a third timestamp style. |
| `quill/core/ai/diarization.py` | Deepgram or pyannote `SpeakerTurn`s; `format_diarization(result, speaker_names=..., include_timestamps=...)` gives `Speaker 1 [00:01:05]: text`; `align_transcript_with_speakers`. | A fourth style. The `speaker_names` map is a ready base for renaming speakers. |
| `quill/apps/transcribe_ai_task.py` | AI "Speakers, Sections and Summary" (Ctrl+F3): names speakers from context (never invents), adds `#` headings, a Summary and Actions; previewed, applied as one undoable change. | Free text, not structured data; Summary and Actions go at the **end**. |
| `quill/ui/transcript_reader.py` + `quill/ui/podcasts/transcript_window.py` | Shared Cast/Radio reader: read-only text box, one cue per line; Enter plays from here, Ctrl+F finds, Ctrl+Shift+L lists links; Copy, Save As (Markdown/TXT/VTT/SRT), Open in QUILL. Rule: **playback never moves the caret** (Follow the Audio removed 2026-08-18). | No movement by speaker, section or time; no "go to what's playing now"; no speaker rename; no section list. |

**Main finding:** four different transcript text styles and **no structured model above the single cue**. The recommendation (C.4) is one shared `TranscriptDocument` that every app builds and every format renders.

## C.1 What makes a long transcript fast to move through

### How screen readers move

| Environment | Moves by | Notes |
|---|---|---|
| HTML, NVDA browse mode | H / Shift+H heading; 1–6 level; **P paragraph**; L list, I item; D landmark; Q quote; NVDA+F7 Elements List; NVDA+Ctrl+F find | [NVDA quick reference](https://download.nvaccess.org/documentation/keyCommands.html) |
| HTML, JAWS virtual cursor | H / 1–6, **P paragraph**, I, L, R region, Q main; Insert+F6 headings list | [WebAIM JAWS](https://webaim.org/resources/shortcuts/jaws), [Freedom Scientific](https://support.freedomscientific.com/content/html/jawshq/JAWS-Keystrokes.html) |
| Word (DOCX) | Ctrl+Up/Down paragraph; Navigation pane (Alt+W, K) by heading styles; NVDA browse mode in Word (NVDA+Space) gives H/1–6 and NVDA+F7; JAWS quick keys via Insert+Z | [Word shortcuts](https://support.microsoft.com/office/95ef89dd-7142-4b50-afb2-f762f663ceb2), [Word with a screen reader](https://support.microsoft.com/en-us/office/use-a-screen-reader-to-explore-and-navigate-word-a16a93f4-163f-4f48-a246-78c2573d8953) |
| Markdown | Only as good as what renders it; as raw text `**`, `#`, `>` may be spoken | QUILL renders .md in its editor, which makes headings navigable there |
| Plain text box | Lines, words, characters; no headings | The only structure is **one turn = one line**, so Down arrow is "next turn"; app keys supply section and speaker jumps |
| Braille display | Panning lines | Speaker-first lines keep who-said-what in the first cells. BANA play format: name at the start of dialogue, further paragraphs indented ([BANA 2016 §14](https://brailleauthority.org/formats/2016manual-web/section14.html)) |

### Standards and conventions

- **W3C WAI Transcripts:** identify speakers; logical paragraphs, lists and sections; combine caption lines into paragraphs; headings where they help; timestamps "only when useful"; brackets for non-speech; interactive transcripts let you go to that point ([W3C](https://www.w3.org/WAI/media/av/transcripts/)). For audio-only, a transcript is the Level A text alternative ([WCAG 1.2.1](https://www.w3.org/WAI/media/av/description/)).
- **Podcasting 2.0:** `<podcast:transcript>`; JSON `{version, segments:[{speaker,startTime,endTime,body}]}`; VTT carries speakers as `<v Name>` and is "best if you can support only one"; SRT starts a new card per speaker with `Name:`; HTML uses `<cite>`, `<time>`, `<p>` ([namespace doc](https://raw.githubusercontent.com/Podcastindex-org/podcast-namespace/main/docs/examples/transcripts/transcripts.md), [tag](https://raw.githubusercontent.com/Podcastindex-org/podcast-namespace/main/docs/tags/transcript.md)).
- **Apple Podcasts:** ingests VTT/SRT; speaker names only from VTT, shown when the speaker changes; chapters split the transcript; tap text to play; "Automatically generated" or "Provided by <Show>" ([Apple podcasters](https://podcasters.apple.com/support/5316-transcripts-on-apple-podcasts), [newsroom](https://www.apple.com/newsroom/2024/03/apple-introduces-transcripts-for-apple-podcasts/), [support](https://support.apple.com/en-ca/127831)).
- **BBC subtitles:** colour is the preferred speaker cue (useless to blind users), dashes the fallback; a transcript needs a text label at each change (secondary sources: [Limecraft](https://support.limecraft.com/support/solutions/articles/48001274236), [Kairos](https://kairos.technorhetoric.net/23.1/topoi/zdenek/typography.html); bbc.co.uk could not be fetched).
- **DCMP Captioning Key:** `>>` plus a label at a speaker change; in a transcript `>>` is noise ([JMU](https://www.jmu.edu/accessibility/digital-accessibility/guides/captioning/transcription-guidelines.shtml), [DCMP](https://www.dcmp.org/captioningkey/print)).
- **Screen-reader-friendly labels:** one label form, `Name:` then a space; no all-caps; one turn per paragraph; real headings; no `>>`, pipes, asterisks or emoji; no tables for dialogue; `[laughter]`-style tags ([GoTranscript](https://gotranscript.com/en/blog/speaker-labels-accessibility-screen-reader-friendly-transcript-formatting)).
- **EPUB 3 Media Overlays:** SMIL pairs text with audio, the standards route to a DAISY-style read-along ([EPUB MO 3.2](https://www.w3.org/publishing/epub32/epub-mediaoverlays.html)).

### Conclusions

1. **Headings for sections, not turns.** H2 per chapter or topic. A heading per turn floods H navigation (an hour has 300–600 turns).
2. **One turn = one paragraph** (P in NVDA/JAWS, Ctrl+Down in Word, Down arrow in a text box). Merge consecutive cues from one speaker; split a very long turn at pauses about every 60–90 seconds.
3. **Speaker first, as plain words:** `Dana Lee: …`. Bold in HTML/DOCX for sighted skimming (not spoken by default); no markup in text and the reader.
4. **Timestamps:** always on section headings; per turn optional (default off), placed *after* the name; never at the start of every paragraph by default.
5. **HTML landmarks:** header, nav (contents), main (transcript), a labelled Summary section, so D jumps between them.
6. **Lists only for list content** (contents, actions, highlights), never for turns.

## C.2 Options people want

| Option | Choices | Recommended default |
|---|---|---|
| Speaker labels | Names / numbers / off | Names when known, else "Speaker 1"; never invented |
| Rename speakers afterwards | "Change all Speaker 2" | Always available; renaming changes every format |
| Speaker roles | "Dana Lee, host" once near the top | On when known |
| Merge same-speaker cues | On/off | On for reading formats |
| Back-channels ("yeah", "mm-hmm") | Keep / fold in / drop | Fold in (clean); keep (full verbatim) |
| Paragraphs | By pause / every N seconds | By pause, about 90-second ceiling |
| Timestamps | None / headings only / per turn / per paragraph / every N minutes | Headings only (reading); per cue (VTT/SRT/JSON) |
| Timestamp style | `12:30` / `[00:12:30]` / words | `12:30`, hours only when needed |
| Verbatim | Clean / full | Clean ([Rev](https://www.rev.com/blog/resources/what-does-clean-verbatim-transcription-mean), [GoTranscript](https://gotranscript.com/en/blog/verbatim-transcription-explained)) |
| Non-speech tags | `[laughter]`, `[music]` / off | On |
| Sections from | Chapters / AI topics / every N minutes / none | Chapters, else AI topics if run, else none |
| Summary | Top / bottom / off | Top, when an AI summary exists |
| Contents | Auto / always / never | Word, EPUB, braille, text always; HTML/Markdown at 4+ sections |
| Actions / decisions | On/off | On for meetings |
| Highlights, keyword index | On/off | Off |
| Time links | HTML `#t=` / EPUB overlays / off | On in HTML when the audio address is known |
| Automatic notice | Always | Always |

## C.3 Moving through a transcript inside the apps

### What comparable tools do

| Tool | Good | Poor for screen readers |
|---|---|---|
| Word for the web, Transcribe | Sections per speaker turn with time; click to play; "Change all Speaker N" | Tab-only through hundreds of sections; mouse-oriented play; web only ([guide](https://support.microsoft.com/en-us/accessibility/word/use-a-screen-reader-to-record-and-transcribe-audio-in-word), [Transcribe](https://support.microsoft.com/en-us/office/transcribe-your-recordings-7fc2efec-245e-45f0-b053-2a97531ecf57)) |
| Otter.ai | Playback keys | A university review "cannot recommend" editing with a screen reader: overload, mode switching, focus problems ([DLF](https://wiki.diglib.org/Otter.ai_Accessibility), [Illinois State](https://help.illinoisstate.edu/accessibility/website-and-digital/tips-for-using-assistive-technology-with-otter-ai)) |
| Descript | Speaker detection; many shortcuts | No documented screen-reader support ([shortcuts](https://help.descript.com/descript-tour/keyboard-shortcuts), [speakers](https://help.descript.com/hc/en-us/articles/10249423506061)) |
| Teams | Speaker-attributed, Ctrl+F6 regions | Competes with other panes ([Teams](https://support.microsoft.com/office/use-a-screen-reader-to-explore-and-navigate-microsoft-teams-47614fb0-a583-49f6-84da-6872223e74a0)) |
| YouTube transcript | Activate a segment to seek | Hard to find; tiny segments; no speakers ([help](https://support.google.com/youtube/answer/189278)) |
| Apple Podcasts | Search, tap to play, chapters, speaker on change | Word highlighting is visual; no published VoiceOver detail |
| Able Player | Keyboard-enabled interactive transcript; Enter plays ([README](https://cdn.jsdelivr.net/npm/ableplayer@5.0.0/README.md), [CSUN 2018](https://staff.washington.edu/tft/talks/csun2018/CSUN-MediaPlayerA11y.pdf)) | |

**Lesson:** long lists of tiny segments and Tab-through-everything fail; prose in a text box with jump keys works, and QUILL's reader is already built that way.

### Proposed reader commands (keys are proposals; they must pass the key gates)

| Command | Proposal | Behaviour |
|---|---|---|
| Next / previous turn | Down / Up | Free, one turn per line |
| Next / previous speaker change | S / Shift+S | Skips continuation paragraphs |
| Same speaker's next / previous turn | Alt+S / Alt+Shift+S | "What else did the guest say?" |
| Next / previous section | H / Shift+H | Lands on the heading line, which says its time |
| Sections list | Ctrl+Shift+H | Like NVDA+F7; Enter goes there |
| Go to time | Ctrl+G | "10", "10:00", "1:02:30"; can also seek |
| Go to what's playing | e.g. Ctrl+period | On demand; playback still never moves the caret by itself |
| Play from here | Enter (exists) | Speaks only the outcome |
| Where am I | e.g. W | "Dana Lee, section Pricing, 12 minutes 30 seconds, turn 84 of 512" |
| Find / find next | Ctrl+F, F3 | Reports the hit's time and speaker |
| Rename speaker | F2 on a turn | "Rename Speaker 2 everywhere" |
| Filter by speaker | Optional view | One speaker's turns only |

Speaker changes are **not** announced separately (GATE-13): the line already starts with the name. An optional "repeat the speaker on every paragraph" setting covers those who want it.

## C.4 Recommendation: one shared transcript model

```
TranscriptDocument  (wx-free, quill/core)
  meta: title, show, source_url, audio_url, duration_ms, language, automatic, engine, created
  speakers: {id: Speaker(id, label="Speaker 1", name="", role="")}
  sections: [Section(title, start_ms, origin="chapter|ai|manual")]
  turns:    [Turn(speaker_id, start_ms, end_ms, paragraphs=[Paragraph(start_ms, text, cues=[...])])]
  extras:   summary, actions, highlights, keywords
  options:  TranscriptRenderOptions
```

Built from feed cues (JSON; VTT with `<v>` once the parser is fixed; SRT `Name:`), from Transcribe a Recording, from speaker identification, from Cast chapters, and from AI results returned as structured fields. One renderer per format, called by every app.

**Fix first:** parse `<v Name>` and SRT `Name:` into `speaker`; write `<v Name>` in VTT; add a Podcasting 2.0 JSON writer; merge cues into turns before writing Markdown.

### Default output, Markdown

```markdown
# Episode 212: Screen Readers at Work

*The Accessible Desk*, 58 minutes. Recorded 2026-12-10.

> This transcript was made automatically from the audio, so expect mistakes.

Speakers: Dana Lee (host), Sam Ortiz (guest), Speaker 3.

## Summary

Dana and Sam compare how NVDA and JAWS handle long documents, then answer
listener questions about braille displays at work.

## Contents

- Welcome (0:00)
- Long documents (3:42)
- Listener questions (31:05)

## Welcome (0:00)

**Dana Lee:** Welcome back to The Accessible Desk. Today I'm joined by Sam
Ortiz, who trains people on screen readers for a living.

**Sam Ortiz:** Thanks, Dana. Glad to be here. [laughter]

## Long documents (3:42)

**Dana Lee:** Let's start with the thing everybody asks about: how do you get
around a two-hundred-page report?

**Sam Ortiz:** Headings, every time. If the author used real headings, H takes
you through the whole thing in a minute.

The second thing is paragraphs. NVDA added P for text paragraphs, and that
changed how I read transcripts.

**Speaker 3:** Can I jump in there?
```

A continuation paragraph carries no repeated label. With per-turn times on: `**Sam Ortiz** (4:10): …`. "Plain labels" drops the `**`.

### Default output, HTML

```html
<header><h1>Episode 212: Screen Readers at Work</h1>
  <p><i>The Accessible Desk</i>, 58 minutes.</p>
  <p role="note">This transcript was made automatically from the audio, so expect mistakes.</p></header>
<nav aria-labelledby="toc"><h2 id="toc">Contents</h2>
  <ul><li><a href="#s2">Long documents (3:42)</a></li>…</ul></nav>
<section aria-labelledby="sum"><h2 id="sum">Summary</h2><p>…</p></section>
<main aria-labelledby="tx"><h2 id="tx" class="visually-hidden">Transcript</h2>
  <section aria-labelledby="s2">
    <h2 id="s2">Long documents <a href="episode.mp3#t=222">(3:42)</a></h2>
    <p id="t84"><strong>Dana Lee:</strong> Let's start with…</p>
    <p id="t85"><strong>Sam Ortiz:</strong> Headings, every time…</p>
    <p>The second thing is paragraphs…</p>
  </section>
</main>
```

H moves by section, P by turn, D between Summary, Contents and Transcript. Per-turn times go after the name as `<time datetime="PT4M10S">4:10</time>`, linked when the audio is linkable.

### Other formats

- **Plain text and the in-app reader:** a heading is its own line (`Long documents, 3:42`); each turn one line, `Dana Lee: …`; one blank line only before a heading.
- **Word (DOCX):** Title style, Heading 1/2 for Summary, Contents and sections, Normal paragraphs per turn with the name in bold. Ctrl+Down, the Navigation pane and browse-mode H all work. (Full Word detail: C.5, to follow.)
- **EPUB 3:** nav document, the HTML layout, accessibility metadata; later, Media Overlays for read-along.
- **Braille (BRF):** from the text view through QUILL's braille path; contents first; BANA play pattern.
- **VTT / SRT / JSON:** one cue per original cue; VTT `<v Dana Lee>`, SRT `Dana Lee:` per card, JSON per Podcasting 2.0.

### Option set and defaults

| Option | Default | Also offered |
|---|---|---|
| Speaker labels | Names, else "Speaker N" | Numbers only, off |
| Speaker list near the top | On with 2+ speakers | Off |
| Label style | Bold name and colon (HTML, Word, Markdown); plain (text, braille, reader) | Plain everywhere |
| Merge cues into turns | On | (captions keep cues) |
| Back-channels | Fold in when clean | Keep, drop |
| Paragraphs in long turns | By pause, ~90 s ceiling | Off |
| Repeat speaker on continuations | Off | On |
| Sections | Chapters, else AI topics, else none | Every N minutes, none |
| Timestamps | Section headings only | Per turn, per paragraph, every N minutes, none |
| Verbatim | Clean | Full |
| Non-speech tags | On | Off |
| Summary | Top, when available | Bottom, off |
| Actions | On when available | Off |
| Contents | Auto | Always, never |
| Highlights, keyword index | Off | On (AI) |
| Time links | On in HTML/EPUB when audio known | Off |
| Automatic notice | Always | — |

**Presets** replacing today's four-way detail setting (stored values map across): **Reading** (the defaults), **Citing** (per-turn times and links), **Just the words** (no labels or times, sections kept), **Captions** (VTT). The options window shows the preset first and "Customise…" second.

### In short

Sections as headings with their time; one paragraph or line per turn beginning with the name; no per-line timestamps; clean verbatim; summary and contents at the top; the automatic notice always. In the apps: S for speaker, H for section, Ctrl+G for time, an on-demand "go to what's playing", and Enter to play from here.

**Caveats:** BBC primary guidelines and the Freedom Scientific quick-keys page could not be fetched (secondary sources used); JAWS P is from training material quoted in search results; no published VoiceOver detail for Apple Podcasts transcripts; YouTube's "Toggle timestamps" is unsourced.

## C.5 One shared exporter: Word, Markdown, plain text and HTML

You pick the format each time; QUILL, QUILL Lite, Transcribe, Cast and Radio all call the same exporter. **No new library is needed:** the transcript is built once as QUILL Markdown and sent through the writers QUILL already has.

### C.5.1 What exists, and the gaps the transcript would expose

| Format | Existing code | Reuse it for | Gap to fix (fixing it improves every QUILL export) |
|---|---|---|---|
| **Word** | `quill/io/docx_writer.py` (`write_docx`, `rich_to_docx`, python-docx, already a base dependency); front door `quill/io/export.py` `write_docx_document(..., engine="auto")` with a Pandoc fallback; `quill/core/forms/export_word.py` already sets the title property | Real Heading 1–6 styles; Title, Subtitle, Quote, Caption; bold, italic, links; atomic writes; `word_selfcheck.py` proves Word output in frozen builds | **(a) Properties:** nothing sets them, so **every QUILL .docx today ships with author "python-docx", comments "generated by python-docx", created 2013-12-23 and no title.** **(b) Empty paragraphs:** every Markdown blank line becomes an empty Word paragraph (verified). **(c) Language:** the template hardcodes en-US. **(d)** no table-of-contents field. **(e)** no character or paragraph styles beyond the named ones. |
| **HTML** | `quill/io/html_page.py` `standalone_html(text, kind="markdown", title, lang=...)`: one self-contained file, no scripts, `<html lang>`, `<main>`, an accessible stylesheet that follows light and dark, MathML | The transcript page | Don't use `export.markdown_to_html` (hardcodes `lang="en"`, no `<main>`, no stylesheet). Add the few landmark wrappers (`<header>`, `<nav>`, labelled sections) around the rendered body. |
| **Markdown** | `transcript_export.cues_to_markdown`; `quill/core/markdown_extensions.py` has a `[TOC]` marker whose links match heading ids | The canonical source the other three come from | Replace the one-line-per-cue writer with the turn-level renderer (C.4); keep the title, the automatic notice, `safe_filename` and `timestamp()`. |
| **Plain text** | `export.markdown_to_plain_text`, `write_plain_text_document`; `transcripts.cues_to_text` | The .txt file | A generic strip makes a heading look like any line; render text directly from the model (C.5.5). |

**Shape:** a pure, strict-typed module, e.g. `quill/core/transcripts/export.py`: `render(doc, fmt in docx|md|txt|html, options)`. Markdown is the canonical renderer; HTML is `standalone_html(md, title, lang)` plus landmarks; Word is Markdown → rich document → drop empty paragraphs → tag Title, Subtitle and Speaker runs → `rich_to_docx` → properties, language, styles, contents → atomic write; text is rendered from the model. Fix (a)–(c) inside `docx_writer` itself so every Word export benefits.

### C.5.2 Word (.docx)

**Properties:** title = the episode or recording title; subject = the show; author = the person (from Windows or QUILL) or empty, never "python-docx"; comments = "Automatic transcript made by QUILL with <engine>"; created and modified = now; keywords from AI when present; language set.

**Language:** the document default (`w:lang` in the styles' defaults) set to the transcript's language (`en-GB`, `es-ES`), so NVDA and JAWS switch voice and Word proofs correctly; a known foreign-language passage gets its own language.

| Content | Word style | Notes |
|---|---|---|
| Title | **Title** | Microsoft's advice for a document title; read as ordinary text, not a heading |
| Show, date, length | **Subtitle** | |
| "Made automatically…" notice | Normal (or a "Transcript Note" style based on Normal) | Words, never colour alone |
| Speakers | Heading 1 "Speakers" + List Bullet ("Dana Lee, host") | Off with one speaker |
| Summary | Heading 1 + Normal | At the top |
| Actions | Heading 1 + List Bullet | Only when present |
| Contents | Heading 1 + a contents field | At 4+ sections |
| Transcript container | Heading 1 "Transcript" | Outline: Summary, Contents, Transcript |
| Section | **Heading 2** "Long documents (3:42)" | Time in the heading |
| Sub-topic | Heading 3 | Never skip levels |
| Speaker turn | Paragraph style **"Transcript Turn"** (Normal + 8 pt after) | One paragraph per turn; spacing from the style, never empty paragraphs |
| Continuation | **"Transcript Continuation"**, indented 0.25" | Echoes BANA; no repeated label |
| Speaker name | Character style **"Speaker"**, bold, then ": " | Restyle every name at once; bold isn't spoken |
| Per-turn time (option) | Character style **"Timestamp"** after the name | Off by default |
| Non-speech | `[laughter]` plain (optional italic "Sound" style) | |

**Contents:** a real field `TOC \o "1-2" \h \z \u \n` (links, no page numbers), written **with its result already filled in**, one link per section to a bookmark on its heading, so it works the moment the file opens and Word can still refresh it with F9. **Do not** set "update fields on open": Word would greet a screen-reader user with a modal prompt every time. python-docx has no contents API; build it with low-level elements (recipes: [chanmo](https://chanmo.github.io/blog/2023/11/25/Generate-TOC.html), [Aspose](https://kb.aspose.com/words/python/insert-a-table-of-contents-in-word-using-python/)).

**Accessibility Checker clean:** built-in Title and Heading styles in order with no skipped levels; title and language set; **no empty paragraphs or repeated spaces for spacing**; **no tables for dialogue**; descriptive links ("Play from 3:42"); no colour-only meaning; Calibri or Aptos body, no all-caps labels; no restricted access; no images. A test opens each produced .docx and checks: no empty paragraphs, title set, language set, heading levels contiguous, author not "python-docx".

**Moving through it:** Ctrl+Down/Up turn by turn; NVDA browse mode in Word (NVDA+Space) then H, 1–3 and NVDA+F7; JAWS Insert+F6 and quick keys (Insert+Z); the Navigation pane (Alt+W, K); Enter on a contents entry; Ctrl+F for a speaker's name finds all their turns.

Sources: [Make Word documents accessible](https://support.microsoft.com/en-us/office/make-your-word-documents-accessible-to-people-with-disabilities-d9bf3683-87ac-47ea-b91a-78dcacb3c66d), [Accessibility Checker rules](https://support.microsoft.com/en-us/office/rules-for-the-accessibility-checker-651e08f2-0fc3-4e10-aaca-74b4a67101c1), [Word with a screen reader](https://support.microsoft.com/en-us/office/use-a-screen-reader-to-explore-and-navigate-word-a16a93f4-163f-4f48-a246-78c2573d8953), [Word shortcuts](https://support.microsoft.com/office/95ef89dd-7142-4b50-afb2-f762f663ceb2), [NVDA](https://download.nvaccess.org/documentation/keyCommands.html), [JAWS](https://support.freedomscientific.com/content/html/jawshq/JAWS-Keystrokes.html).

### C.5.3 Markdown (.md), the canonical form

```markdown
# Episode 212: Screen Readers at Work

*The Accessible Desk* · 58 minutes · recorded 2026-12-10 · English

> This transcript was made automatically from the audio, so expect mistakes.

## Speakers

- Dana Lee, host
- Sam Ortiz, guest
- Speaker 3

## Summary

Dana and Sam compare how NVDA and JAWS handle long documents…

## Contents

[TOC]

## Transcript

### Welcome (0:00)

**Dana Lee:** Welcome back to The Accessible Desk…

**Sam Ortiz:** Thanks, Dana. Glad to be here. [laughter]

### Long documents (3:42)

**Dana Lee:** Let's start with the thing everybody asks about…

**Sam Ortiz:** Headings, every time…

The second thing is paragraphs…
```

In Word the H1 becomes Title and the italic line Subtitle, and the Markdown levels shift up one so Word's outline starts at Heading 1 with nothing skipped. `[TOC]` is the existing marker, left out at 3 or fewer sections. "Plain labels" writes `Dana Lee:` without `**` for people who read raw .md. Default: bold labels, because QUILL renders Markdown.

### C.5.4 HTML (.html)

```html
<html lang="en-GB"><head><title>Episode 212: Screen Readers at Work</title>…</head>
<body>
<header><h1>Episode 212: Screen Readers at Work</h1>
  <p><i>The Accessible Desk</i> · 58 minutes</p>
  <p>This transcript was made automatically from the audio, so expect mistakes.</p></header>
<nav aria-labelledby="toc"><h2 id="toc">Contents</h2><ul><li><a href="#long-documents">Long documents (3:42)</a></li>…</ul></nav>
<main>
  <section aria-labelledby="summary"><h2 id="summary">Summary</h2><p>…</p></section>
  <h2 id="transcript">Transcript</h2>
  <section aria-labelledby="long-documents">
    <h3 id="long-documents">Long documents <a href="episode.mp3#t=222">(3:42)</a></h3>
    <p><strong>Dana Lee:</strong> Let's start with…</p>
    <p><strong>Sam Ortiz:</strong> Headings, every time…</p>
    <p class="continued">The second thing is paragraphs…</p>
  </section>
</main></body></html>
```

H and 1–3 by section, P by turn, D/R by landmark, NVDA+F7 / Insert+F6 for the headings list. Per-turn time: `<time datetime="PT4M10S">4:10</time>` after the name, linked when the audio is known. No tables or lists for turns.

### C.5.5 Plain text (.txt), UTF-8, CRLF

```
Episode 212: Screen Readers at Work
The Accessible Desk, 58 minutes, recorded 2026-12-10.
This transcript was made automatically from the audio, so expect mistakes.

Section: Speakers
Dana Lee, host
Sam Ortiz, guest

Section: Summary
Dana and Sam compare…

Section: Contents
Welcome, 0:00
Long documents, 3:42

Section: Welcome, 0:00
Dana Lee: Welcome back to The Accessible Desk…
Sam Ortiz: Thanks, Dana. Glad to be here. [laughter]

Section: Long documents, 3:42
Dana Lee: Let's start with…
Sam Ortiz: Headings, every time…
  The second thing is paragraphs…
```

One turn per line (Down arrow is the next turn); a blank line only before a section, so on a braille display a blank line means "new section"; no `#`, `*` or `>`; continuations indented two spaces with no repeated label. Recommended heading form: the "Section:" prefix, which avoids all-caps (some readers voice capitals as shouting); upper-case headings offered as the alternative.

### C.5.6 Defaults for the four formats

| Setting | Word | Markdown | Plain text | HTML |
|---|---|---|---|---|
| Title + subtitle | Title / Subtitle styles + properties | `#` + italic line | first two lines | `<h1>` in `<header>` + `<title>` |
| Language | `w:lang` + property | — | — | `<html lang>` |
| Automatic notice | on | on | on | on |
| Speakers list | 2+ speakers | 2+ | 2+ | 2+ |
| Summary / actions | top, when present | top | top | top |
| Contents | pre-filled field, no page numbers, 4+ sections | `[TOC]`, 4+ | list, 4+ | `<nav>`, 4+ |
| Sections | Heading 1 containers, Heading 2 sections, Heading 3 sub-topics | `##` / `###` | `Section: Name, 3:42` | `<h2>` / `<h3>` |
| Section time | in the heading | in the heading | in the heading | in the heading, linked |
| Turn | Transcript Turn paragraph | paragraph | one line | `<p>` |
| Speaker name | Speaker style (bold) + colon | `**Name:**` | `Name:` | `<strong>Name:</strong>` |
| Per-turn time | off | off | off | off |
| Spacing | paragraph styles, never empty paragraphs | blank lines | blank line before sections only | CSS |
| Verbatim | clean | clean | clean | clean |

One format picker, asked once and remembered as a shared setting (extending Cast's `transcript_detail`), offers **Word, Markdown, Plain text and HTML**, with VTT, SRT and JSON under "Captions" for players. Suggested default per app: **Cast and Radio, Markdown; Transcribe, Word** (people usually transcribe meetings and interviews there); **QUILL and QUILL Lite** open the transcript as a document, with Save As offering all four.

### C.5.7 Existing defects found while checking (worth fixing regardless)

1. Every QUILL .docx carries python-docx's template metadata (author "python-docx", comments "generated by python-docx", created 2013-12-23, no title).
2. Every Markdown blank line becomes an empty Word paragraph.
3. `export.markdown_to_html` hardcodes `lang="en"` and has no `<main>`; `html_page.standalone_html` does both correctly.
4. The VTT parser drops `<v Name>` speakers, and the VTT writer doesn't write them.

## C.6 Show or hide speakers and timestamps (Jeff, 15 December 2026)

Jeff's request: the listener can choose to show or hide speakers and timestamps. This is a requirement of the plan, not just an option in the research.

- **Two independent settings, shared by every app:**
  - **Show speakers** (on by default);
  - **Show timestamps**, with a choice of where: none, section headings only (default), each speaker turn, each paragraph, or every N minutes.
  
  They replace Cast's four-way `transcript_detail` (speakers / timestamps / both / plain). Its stored values map across: speakers becomes speakers on and timestamps at headings only; timestamps becomes speakers off and timestamps per turn; both becomes both on, per turn; plain becomes both off.
- **They apply everywhere a transcript appears:** the in-app reader in Cast, Radio and Transcribe, a transcript placed into QUILL or QUILL Lite, and all four export formats (Word, Markdown, plain text, HTML).
- **Hiding never throws anything away.** Speakers and times stay in the transcript model, so turning either back on needs no new transcription. In the reader:
  - the Where Am I key still says the speaker and time;
  - S/H/Ctrl+G movement still works with both hidden;
  - only what is written changes.
- **Quick toggles in the reader**, with keys to be checked against the gates. Each toggle redraws the transcript with the caret staying on the same words, and says only the outcome ("Speakers hidden", "Timestamps shown at each turn"), because the reader cannot know that.
- **Remembered as the default** for the next transcript, and also offered in the export dialog (prefilled from the setting) so one export can differ without changing the default.
- **Captions are exempt:** VTT, SRT and JSON always keep their times, because a player needs them. Speakers in captions follow the "Show speakers" setting.
- **QUILL Lite rule:** both settings and both toggles land in QUILL in the same change.

## Transcription plan: requirements Jeff has stated (15 December 2026)

These are fixed inputs to the plan. The plan's design for them is written once the code survey, which covers how each app's status bar and notifications work today, reports back.

### R-STATUS: Status bar awareness and a shared Progress window, in every app

- **Transcription runs in the background, on its own thread** (the family task manager), so Paul can keep working in any app: editing in QUILL or QUILL Lite, listening in Cast, reviewing in Transcribe.
- **The status bar shows it, richly and briefly**, for example "Transcribing Episode 212: 42%, about 6 minutes left". It is a status field the screen reader can read on demand, and it is never spoken on every update: only the app knows this information, so the app says it when asked and when something finishes (GATE-13).
- **The status bar has a button, and choosing it opens a Progress window.** The window is its own top-level window, not a modal dialog, so Paul can Alt+Tab between it and his work and leave it open. The same window can also be reached from the keyboard: a menu command with a key, plus a Where Am I-style key that speaks the summary without opening anything.
- **What the Progress window shows**, as real controls a screen reader can read and Tab through:
  - **one row per job**, running and queued, with title, state (queued, decoding, finding speech, transcribing, finding speakers, formatting, saving), **percentage**, elapsed time, time left, engine and model, and language;
  - **a native progress bar** for the selected job, labelled with its percentage;
  - **rich detail** for the selected job:
    - the audio length and how much has been heard;
    - phrases done;
    - speakers found so far;
    - speed (for example "4.2 times real time");
    - the step it is on;
    - the output file and format;
    - any warnings, such as "No speech in the first 2 minutes";
  - **actions:**
    - Pause or Resume;
    - Cancel, which can be undone where possible and never deletes what was already done;
    - Move Up or Down in the queue (the family's reorderable-list pattern, no checkboxes);
    - Open the Result;
    - Open its Folder;
    - Copy Details;
    - Close, bound through `bind_close_button`, because the window is a frame.
  - **finished jobs stay in a short history** (this session, or the last N), with their outcome and a link to the result.
- **Shared for all apps.** One component, written once:
  - a wx-free progress model in core: job, steps, percentage and estimate, events;
  - one shared status-bar field and button;
  - one shared Progress window.
  
  QUILL, QUILL Lite, Transcribe, Cast and Radio all use it, and the other apps can adopt it for their own long jobs (downloads, conversions, exports). QUILL Lite gets nothing QUILL does not get in the same change.
- **The gates apply to all of it:**
  - inline F1 help on every control;
  - unique access keys;
  - one route for announcements that also brailles them;
  - reachability from every app's entry point;
  - DPI-aware sizes;
  - the window is in the dialog inventory.

### R-NOTIFY: Notifications

- **When a job finishes or fails, Paul hears it and gets a notification**, the way QUILL, QUILL Lite and Radio already notify. The announcement goes through the announcement service, and the notification is a Windows notification when the app is in the background.
- **Choosing the notification** opens the result, or the Progress window when the job failed.
- **If Cast lacks the family notification logic, Cast gets it** in this work. The code survey will say exactly what is missing.
- **Failures and counts are always spoken** (the family feedback rule); success follows the action-feedback setting.

### R-MENUS: Reorganise QUILL Cast's menus (Jeff, 15 December 2026)

Jeff's reminder: Cast's menu reorganisation is part of this work, not a later extra. Some of its menus are dreadfully long.

- **Count first.** The code survey counts every Cast menu: rows, submenus and their rows. Any menu over about 20 rows is a candidate to split.
- **Split long menus into new top-level menus or clear submenus.** Candidates to judge against the counts:
  - a **Transcript** menu: make, read, export, show or hide speakers and timestamps, rename speakers;
  - an **Episode** menu, separate from the **Show** menu;
  - a **Playback** menu, separate from **View**.
  
  The new transcription commands get a home here rather than lengthening an existing menu.
- **Keep the family's rules:**
  - the top-level order checked against Word, WordPad and Notepad by the menu-shape gate (File and Edit first, Help last);
  - every row shows its key;
  - no key claimed twice;
  - one Alt letter per top-level menu (fixed for Cast in 9e81a9e38, and it must stay that way);
  - the family menu-chords snapshot regenerated;
  - the user guide and the keyboard reference updated in the same change.
- **Moving a command never changes its key.** Habits survive: only where the command is listed changes.
- **The plan will give a before and after table** for each Cast menu, with row counts, so Jeff can approve the new layout before anything moves.
- **Other apps:** the same count is taken for QUILL, QUILL Lite and Transcribe where they gain transcription commands; any of their menus that is also too long is listed, but only Cast is reorganised in this work unless Jeff says otherwise.

### R-DOWNLOADS: Model downloads get the same rich experience (Jeff, 15 December 2026)

- **Downloading a model behaves exactly like making a transcript:**
  - **The Progress window opens when the download starts.** It shows bytes done of the total, speed, which file is being fetched, checking and installing.
  - **Minimize to Status Bar** hides the window while the work goes on.
  - **A notification says when it is done or has failed.**
  - **The status-bar cell reshows the window, with all activity:** every download and transcription, running, queued and finished.
- **The Progress window becomes the family's window for all long background work.** Transcriptions and model downloads come first; later, Cast downloads, conversions and exports can join it.
- **Making a transcript also opens the window when it starts,** with the same Minimize to Status Bar.
- **A preference, "Open the progress window when work starts"** (on by default), lets someone keep to the status bar alone.

### R-CHAPTERS: Better chapter finding from transcripts (Jeff, 15 December 2026)

- **Reuse the one engine.** Cast's tiered chapter finder (`quill/core/podcasts/chapter_*.py`) fills the sections of any transcript in any app. The AI-only sections in Transcribe's "Speakers, Sections and Summary" use it, rather than staying a second implementation.
- **New, cheap, offline clues:**
  - who is speaking: topic changes cluster where the host takes the floor back;
  - exact pauses, from the phrase times;
  - spoken signposts.

  A break that several clues agree on scores higher.
- **Measured first.** Podcasts that publish their own chapters are the test set: hide them, guess, compare. A clue that does not improve the score is not kept.
- **Titles without AI** name a section from its distinctive words, never only from its opening words. AI naming stays the better option where AI is on.
- **Unchanged rules:**
  - an inferred list never overwrites a published one;
  - inferred titles say they are inferred;
  - finding is something the person asks for, never automatic.
- **Not done:** a new topic model. Embedding models add size and often need torch. Revisit only if the measurement shows the cheap clues fall short.

### R-OTHER: The other stated requirements

The plan's sections will cover each of these:

- **All sensible models:** Whisper, Moonshine, Parakeet, Nemotron (VS Code's) and the latest others, with **licences verified**.
- **Microsoft's newest transcription models**, only if they are out of preview, with a rich way to enable them, also through AI, as a shared component.
- **Speaker awareness**, that is, diarization.
- **Rich, navigable formatting** (appendix C).
- **Export to Word, Markdown, plain text and HTML**, chosen by the user, through a shared exporter (C.5).
- **Show or hide speakers and timestamps** (C.6).
- **Menus reorganised** where they are too long, with new menus where that helps.
- **Recommended defaults**, accepting small changes to other apps.
- **One shared component used by QUILL, QUILL Lite, Transcribe and Cast.**

---

# Transcription plan, research appendix A: models, licences and cloud options (15 December 2026)

Research only; nothing was changed. Sources were taken in this order of preference: model cards, vendor documentation and licence texts; the Hugging Face API (commit hashes and licence metadata on 2026-12-15); and the Azure Retail Prices API. **[secondary]** marks a claim resting only on a news site, blog or aggregator. **[unverified]** marks one that could not be confirmed.

## A.0 What QUILL offers today, checked against the sources

Local models, all run through sherpa-onnx, int8 on CPU, pinned in `quill/core/windows_dictation/model_catalog.py` and `model_catalog_whisper.py`:

| QUILL id | Model | Pinned repo @ commit | Licence QUILL records | Check |
|---|---|---|---|---|
| `nemotron` | Nemotron 3.5 ASR Streaming 0.6B, 1120 ms | `csukuangfj2/sherpa-onnx-nemotron-3.5-asr-streaming-0.6b-1120ms-int8-2026-06-11` @ `cba1c96c…` | OpenMDW-1.1 | **Correct** (A.1). QUILL says "English and Spanish"; the model covers 40 locales, 32 usable without fine-tuning. |
| `parakeet_unified` | Parakeet Unified EN 0.6B | `csukuangfj2/sherpa-onnx-nemo-parakeet-unified-en-0.6b-int8-non-streaming` @ `8c3a10fb…` (still the head) | NVIDIA Open Model License | **Correct.** |
| `parakeet` | Parakeet TDT 0.6B v3 | `csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8` @ `2bda32ec…` | CC BY 4.0 | Correct, but the pin is **two re-exports behind** (2026-11-07 and 2026-12-14, new encoder hashes, reason not stated). |
| `moonshine_base` | Moonshine base EN (2026-02-27) | `csukuangfj2/sherpa-onnx-moonshine-base-en-quantized-2026-02-27` @ `8f4d6c58…` | MIT | **Correct.** Every English and streaming Moonshine model is MIT; only the legacy non-English non-streaming ones are non-commercial. |
| `whisper_*` | tiny (built in), base, base.en, small, medium, turbo, large-v3 | `csukuangfj/sherpa-onnx-whisper-*` | MIT | Minor: Hugging Face tags `whisper-large-v3` as Apache-2.0 and turbo as MIT; OpenAI's repository is MIT. Both permissive; the large-v3 row should name both. |
| built in | Moonshine tiny, Whisper tiny, Silero VAD | — | MIT | — |

Cloud, already in QUILL:
- **Azure MAI-Transcribe-2** through Fast Transcription (`cloud_transcribers.py`, `azure_mai`, api-version 2025-10-15, `max_file_mb=300`).
- **OpenAI**, with the model list read live from `/v1/models` and diarize models excluded (`openai_models.py`).
- **Groq** `whisper-large-v3-turbo`.
- **ElevenLabs** `scribe_v1`.
- **Deepgram Nova-3** for speakers (`quill/core/ai/diarization.py`).
- **whisper.cpp tinydiarize** (`small.en-tdrz`) in `quill/core/speech/catalog.py`.

## A.1 The two NVIDIA licence questions, resolved

**`nvidia/nemotron-3.5-asr-streaming-0.6b` is OpenMDW-1.1.**
- The current card (sha `ea30d66d…`) says `license_name: openmdw-1.1`: "Use of the model is governed by the OpenMDW-1.1 license" ([card](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b), [earlier revision](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b/blob/2077c5b136d3cf0b8cd51a74ecfe23d7646d700e/README.md)).
- **Why sources disagree:** the card was relicensed twice: an evaluation licence from 2026-05-15, the NVIDIA Open Model License on 2026-06-04, then OpenMDW-1.1 from 2026-06-05 ([secondary](https://github.com/JulianBeaulieu/voiced/pull/86), consistent with the card). Conversions made on 2026-06-04 still carry the old tag ([secondary](https://github.com/T0mSIlver/localvoxtral/issues/463)). QUILL's conversion is dated 2026-06-11, so OpenMDW-1.1 is right.
- **OpenMDW-1.1** permits dealing in the model "without restriction", commercial use included. A redistributor keeps the agreement and the origin notices. There are no use or output restrictions. Rights end if you sue over patent or copyright infringement ([licence](https://openmdw.ai/license/1-1/)).
- The English-only `nvidia/nemotron-speech-streaming-en-0.6b` is a different model, under the NVIDIA Open Model License.

**The NVIDIA Open Model License (2025-10-24 version):**
- "Models are commercially usable."
- Redistribution is allowed with a copy of the agreement and a Notice reading "Licensed by NVIDIA Corporation under the NVIDIA Open Model License".
- Rights end if you bypass guardrails or bring a patent or copyright suit.
- Use follows NVIDIA's Trustworthy AI terms.
- ([licence](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/))

**For QUILL:** users download these models from Hugging Face, so showing the licence name and link (as QUILL does) is enough. If QUILL ever mirrors an NVIDIA Open Model License model on its own release assets, it must ship the agreement and the Notice with it. **Jeff's belief that the licensing is OK is confirmed** for every model QUILL offers today.

## A.2 Candidate local models

WER is word error rate. "Open ASR avg" is the Hugging Face Open ASR Leaderboard's English average. Figures from different tables are not directly comparable.

| Model (date) | Languages | Size | Published accuracy | Torch-free build | Punctuation / timestamps | Licence | Fit for QUILL |
|---|---|---|---|---|---|---|---|
| **Parakeet Unified EN 0.6B** (2026-04-07) | English | 600M; int8 encoder ~624 MB | Open ASR avg **5.91**; LS-clean 1.63, LS-other 3.11, AMI 10.14, Earnings22 11.16 ([card](https://huggingface.co/nvidia/parakeet-unified-en-0.6b)) | sherpa (in QUILL); real-time factor 0.032 on 2 threads ([sherpa](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/offline-transducer/nemo-transducer-models.html)) | Yes / not stated | NVIDIA OML | **Best English choice, already in the catalogue** |
| Parakeet TDT 0.6B v2 (2025) | English | 600M | Open ASR 6.04; sherpa FLEURS-EN 6.48 vs v3's 11.16 ([sherpa README](https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8)) | `csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8` @ `84b478d541cdbf0c296a7ab5f1e20a6f8f998114` | Yes / word, segment | CC BY 4.0 | Not needed while Unified stays |
| Parakeet TDT 0.6B v3 (2025-08-14) | 25 European | 600M | Open ASR 6.34; FLEURS EN 4.85, ES 3.45; 25-language avg 11.97 ([card](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3)) | sherpa (in QUILL) | Yes / word, segment; 24 min full attention, 3 h local | CC BY 4.0 | **Superseded by Ultra** |
| **Moondream Parakeet Ultra** (2026-09) | Same 25 | 600M, same graph as v3 | Open ASR **5.80** (v3 6.26); 25-language FLEURS **9.55** (v3 11.62); TED-LIUM long-form 1.94 (v3 2.71); vendor runs on GPU ([card](https://huggingface.co/moondream/parakeet-ultra)) | `csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8` @ `402e1190ce85b9793118ee223db21fb0d12f52db`. Encoder 652,282,345 B sha256 `b43072e1…80a3`; decoder 11,845,274 B `1fab98fe…a922`; joiner 6,355,277 B `8a71aacc…24c2`; tokens.txt 93,939 B | Yes / word | CC BY 4.0 (a post-training of v3) | **Drop-in replacement for v3** |
| Nemotron 3.5 ASR Streaming 0.6B (2026-06-04) | 40 locales (19 ready, 13 broad, 8 need fine-tuning) | 600M; int8 ~680 MB | FLEURS at 1.12 s: EN 7.91, ES 4.11, DE 8.31, FR 9.03, IT 4.25, PT 5.48; 15-language avg 8.84 ([card](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b)) | sherpa (in QUILL; also 80, 160, 320, 560 ms) | Yes, plus language tag | **OpenMDW-1.1** | Keep for live dictation; widen its language list |
| Nemotron Speech Streaming EN 0.6B | English | 600M | Open ASR 6.92 at 1.12 s; 8.70 at 80 ms | `csukuangfj2/sherpa-onnx-nemotron-speech-streaming-en-0.6b-1120ms-int8-2026-04-25` @ `b0b6bae3da99ea3d81b315ba018e951501850c2c` | Yes | NVIDIA OML | Optional English streaming alternative |
| **Cohere Transcribe 2.0 Nano** (2026-12-04) | 14: en, fr, de, it, es, pt, el, nl, pl, zh, ja, ko, vi, ar | 450M; int8 encoder 754.6 MB + decoder 199.9 MB | Open ASR **5.22**; FLEURS 14-language **4.51**; long-form EN 8.20 ([Cohere](https://docs.cohere.com/docs/transcribe)) | `csukuangfj/sherpa-onnx-cohere-transcribe-2.0-nano-int8` @ `e8087fbfca7657daa7b26e19b91f4c4ce4f366ac` (2026-12-12); minimum sherpa version **[unverified]** | Not stated / via API; in sherpa **[unverified]** | Apache-2.0 | **Strongest new multilingual option** (Asian, Arabic). Very new: test first |
| Cohere Transcribe 2.0 (2B) | 14 | 2B | Open ASR 4.39; FLEURS 2.99 | No sherpa build | — | Apache-2.0 | Too large for a CPU default |
| Qwen3-ASR 0.6B / 1.7B (2026-01) | 30 + 22 Chinese dialects | 0.6B / 1.7B | No official table [secondary: 1.7B ~6.14] | `csukuangfj2/sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25` @ `68818b23…` | Timestamps via a separate aligner | Apache-2.0 | Optional |
| Whisper large-v3-turbo / large-v3 / distil-large-v3.5 | 99 / 99 / English | 809M / 1.55B / 756M | large-v3 7.44 (Cohere's table), 8.18 [secondary]; distil-v3.5 7.55 [secondary] | turbo and large-v3 in QUILL; distil `csukuangfj/sherpa-onnx-whisper-distil-large-v3.5` @ `2933155a51e982b9ebd9ca3b7fb80fc78162fa64` | Yes / segment | MIT; large-v3 Apache-2.0 on HF | Keep turbo as the any-language fallback |
| Moonshine v2 streaming tiny/small/medium (2026-02) | English and others | ~34M / 123M / 245M | medium 6.65 [secondary] ([paper](https://arxiv.org/abs/2602.12241)) | **No official sherpa package** for small/medium | Yes | MIT | Watch |
| Canary-1B-v2 | 25 European | 1B | Claims to beat Whisper large-v3 on English ([report](https://arxiv.org/abs/2509.14128)) | Community ONNX only | Separate aligner | CC BY 4.0 | Skip: Ultra covers it |
| Canary-180M-flash | en, es, de, fr | 180M | — | `csukuangfj/sherpa-onnx-nemo-canary-180m-flash-en-es-de-fr-int8` @ `9077164e…` | — | CC BY 4.0 [card not re-read] | Optional small choice |
| Canary-Qwen-2.5B | English | 2.5B | ~5.6–5.9 [secondary] | None | — | CC BY 4.0 | Skip: torch, heavy |
| Nemotron 3.5 Transcribe 30B-A4B (2026-10-28) | 40; speakers in 13, up to 8 | 34B total, ~4.3B active | 6.10 [secondary] | GGUF / NeMo-Speech.cpp; targets an H100 | Yes / word | OpenMDW-1.1 | **Not CPU-viable** |
| Granite Speech 5.0 2B / 470M TurboCTC | 6 / English | 2B / 470M | ~5.68 / 5.00 [secondary] | Transformers only | — | Apache-2.0; the TurboCTC-NC variant is CC-BY-NC-SA | Watch |
| FireRedASR2-AED (2026-02) | Chinese + English | ~1B | — | sherpa `fire-red-asr2-zh_en-int8-2026-02-26` | — | Apache-2.0 | For Chinese |
| SenseVoice Small | zh, en, ja, ko, yue | ~234M | — | sherpa | Yes | **Custom FunASR Model License**; commercial use with attribution per secondary sources **[unverified]** | Record as restrictive |
| Paraformer | Mainly Chinese | — | — | sherpa | — | FunASR family | Chinese only |
| Omnilingual ASR CTC 300M v2 (Meta) | 1,600+ | 300M | — | `csukuangfj2/sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-v2-2026-02-05` @ `18ae6735…` | No punctuation; under 40 s per call | Apache-2.0 | Niche: rare languages |
| Kyutai STT 1B / 2.6B | en-fr / en | 1B / 2.6B | 2.6B 6.40 | Rust, PyTorch, MLX; no ONNX | Yes / word | CC BY 4.0 | Skip |
| Phi-4-multimodal | Multilingual | 5.6B | 6.14 at launch | None | — | MIT | Skip: heavy |
| Voxtral Mini 4B Realtime (2026-02-04) | Multilingual | 4B, 8.87 GB | — | None | — | Apache-2.0; Voxtral Mini Transcribe 2 is API-only ([Mistral](https://mistral.ai/news/voxtral-transcribe-2)) | Skip |

**Restrictive or unusual licences to record:**
- SenseVoice and Paraformer: FunASR custom licence.
- Moonshine legacy non-English non-streaming: non-commercial.
- Granite TurboCTC-NC: CC-BY-NC-SA.
- GigaAM 2024 (Russian): non-commercial.
- DiariZen and Reverb: non-commercial (A.3).

**Operational note:** sherpa's Parakeet v3 README says long audio must be split at silences. A 184.6 s clip went from 66.5% WER decoded whole to 14.9% split into 15–20 s chunks at silences. QUILL's VAD-first pipeline already does this.

## A.3 Speaker identification (diarization), torch-free on CPU

| Option | Licence | Size | Accuracy | CPU speed | Torch-free? | Max speakers |
|---|---|---|---|---|---|---|
| **sherpa-onnx offline diarization:** pyannote segmentation-3.0 ONNX + speaker embedding + clustering | Segmentation **MIT** (gated on HF only for contact details, `pyannote/segmentation-3.0` @ `e66f3d3b…`); 3D-Speaker Apache-2.0 ([repo](https://github.com/modelscope/3D-Speaker)); TitaNet CC BY 4.0; WeSpeaker VoxCeleb weights CC BY 4.0 ([docs](https://wenet-e2e.github.io/wespeaker/pretrained.html)); sherpa Apache-2.0 | Segmentation 5.7 MB (int8 1.5 MB) + embedding ~30 MB ([models](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/models.html)) | **Weak when it must guess the number of speakers:** AMI DER 35.6% (WeSpeaker), 60.4% (3D-Speaker); the count swung from 1 to 15 on 4-speaker meetings ([evaluation](https://github.com/thatskiff33/unminute/issues/243)). **Given the count**, a CAM++ pyannote-style pipeline reports 8.1% on AMI, 7.5% on VoxConverse ([arXiv 2606.08505](https://arxiv.org/html/2606.08505)) | Real-time factor ~0.1–0.12 on 4 threads: **~6–7 min per hour** [secondary] | **Yes, already in sherpa-onnx** | No cap |
| **NVIDIA Nemotron-3-Diarization** (2026-09) | **OpenMDW-1.1**, not gated (HF @ `52a432672732425e4c19765b9fec9b5810e6f4ba`) | ~100M; Q8 GGUF 107 MB | AMI DER 20.3% strict (pyannote community-1 16.3%); AISHELL-4 10.6% (pyannote 11.7%); exact speaker count on 8 of 8 AMI meetings. Trained partly on AMI and AISHELL-4, so these may flatter it | Real-time factor **0.037 on CPU: ~2 min per hour**; 0.4–1.0 GB RAM | Through NVIDIA's **NeMo-Speech.cpp** (Apache-2.0, CPU builds for Windows, [repo](https://github.com/NVIDIA/NeMo-Speech.cpp)); **sherpa-onnx support is a draft PR, not merged** ([#4119](https://github.com/k2-fsa/sherpa-onnx/pull/4119)) | **8** |
| Streaming Sortformer 4spk v2.1 | NVIDIA OML | — | — | — | NeMo-Speech.cpp | 4; superseded |
| pyannote community-1 (2025-09) | CC BY 4.0, gated | 32.8 MB | Most accurate on AMI in the evaluation above | Real-time factor 0.48; 2.7 GB RAM | **No** (PyTorch; community ONNX ports unverified) | No cap |
| DiariZen | **CC BY-NC 4.0** [secondary] | WavLM-Large | DER 13.3% in one benchmark ([arXiv](https://arxiv.org/html/2509.26177v1)) | — | No | — |
| Reverb diarization v1 (sherpa) | **Non-commercial** | 9 MB | — | — | Yes | — |

**Recommended pipeline:**
1. Transcribe with Parakeet (Unified for English, Ultra for other languages), split at silences.
2. Run sherpa-onnx diarization: pyannote segmentation-3.0 int8, then a CAM++ or TitaNet-small embedding, then clustering.
3. **Ask how many speakers** (with "not sure" allowed) and pass it as the cluster count, because guessing the count is the documented weak point.
4. Give each phrase to the speaker turn it overlaps most.

A one-hour podcast: about 2–4 minutes to transcribe plus about 6 minutes for speakers, on CPU.

**Upgrade to Nemotron-3-Diarization when sherpa-onnx PR #4119 merges**, so everything stays in sherpa. Using NeMo-Speech.cpp now would mean shipping a native executable and widening the external-engine allowlist (`_ENGINE_EXECUTABLE_BASENAMES`), which is a deliberate change for Jeff. Retire whisper.cpp tinydiarize as the speaker path.

## A.4 Cloud transcription with speakers

### Microsoft (Azure Speech in Foundry)

| Service | Status | Price (USD, eastus, [Retail Prices API](https://prices.azure.com/api/retail/prices)) | Limits | Speakers |
|---|---|---|---|---|
| **Fast Transcription, standard model ("Azure Transcribe")** | **GA** (REST 2024-11-15, 2025-10-15) | **$0.36/h**; custom model $0.45/h | REST reference: under 2 h and 250 MB ([REST](https://learn.microsoft.com/en-us/rest/api/speechtotext/transcriptions/transcribe)); how-to says under 5 h and 500 MB ([how-to](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/fast-transcription-create)) | Yes, 2–35 speakers, mono only; not labelled preview |
| **MAI-Transcribe-2** (2026-09-03) | **Sources conflict:** Foundry catalogue says **GA** ([catalog](https://ai.azure.com/catalog/models/MAI-Transcribe-2)); a September report said preview [secondary]; Learn (updated 2026-12-03) shows no preview label in retrievable text ([Learn](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/mai-transcribe)) | **$0.54/h** list from 2026-10-01; "limited-time promotional offer through 12/31/2026"; a $0.10/h promo meter exists, its application to MAI-2 **[unverified]** | 60 languages; 200 bias keywords; 600 requests/min, 100 audio hours/day; 9 regions | Yes; "supports shorter recordings" (exact limit not extracted) |
| **MAI-Transcribe-2.5** (2026-12-03) | **Public preview** ([Microsoft blog](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/mai-transcribe-2-5-1-on-multilingual-accuracy-and-speed-at-0-10-per-hour-of-audi/4578746)); one outlet claims GA [secondary] | **$0.10/h** | 65 languages; 10,000 bias keywords; under 6 s per hour of audio | Yes; claims 66% lower word diarization error than MAI-2; 4.5% FLEURS avg over 64 languages (vendor) |
| MAI-Transcribe-1 / 1.5 | 1 retired 2026-09-15; 1.5 preview | — | — | — |
| **Azure OpenAI gpt-transcribe** (2026-07-28) | **GA**, retires 2028-02-01 ([schedule](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule)) | **$0.27/h** Global | — | **No** |
| Azure OpenAI gpt-4o-transcribe-diarize | GA, **retires 2027-04-15**; Microsoft names Azure Transcribe, LLM Speech or MAI-Transcribe-2.5 with diarization as replacements | Token-priced | — | Yes |
| Azure OpenAI gpt-live-transcribe | GA, retires 2028-02-01 | $1.02/h | — | No |

**Code finding:** QUILL's `azure_mai` cap is `max_file_mb=300`, but the api-version it calls documents under 250 MB and 2 h. Align it.

### OpenAI

| Model | Status | Price | Notes |
|---|---|---|---|
| **gpt-transcribe** | Current recommendation | **$0.27/h** | Keywords, language hints, streaming; **no speakers, no documented word timestamps** ([model](https://developers.openai.com/api/docs/models/gpt-transcribe), [guide](https://developers.openai.com/api/docs/guides/speech-to-text)) |
| gpt-live-transcribe / gpt-realtime-whisper | Live | $0.017/min | — |
| gpt-4o-transcribe | Deprecated, **shuts down 2027-02-26** | $0.006/min | — |
| gpt-4o-mini-transcribe | Deprecated, 2027-02-26 (2025-03-20 snapshot 2027-01-20) | $0.003/min | — |
| **gpt-4o-transcribe-diarize** | Deprecated, **2027-02-26** | $0.006/min | `diarized_json`, up to 4 known-speaker samples |
| whisper-1 | Deprecated, 2027-02-26 | $0.006/min | Word timestamps |

25 MB per upload ([pricing](https://developers.openai.com/api/docs/pricing), [deprecations](https://developers.openai.com/api/docs/deprecations)). **After 2027-02-26 OpenAI has no transcription model that labels speakers** ([thread](https://community.openai.com/t/gpt-4o-transcribe-diarize-deprecation-diarize-json/1407710)).

### Others (brief, mostly [secondary])

- **AssemblyAI:** ~$0.15–0.21/h plus ~$0.02/h for speakers ([dupple](https://dupple.com/learn/assemblyai-pricing)).
- **Deepgram Nova-3:** ~$0.29/h ([Gladia](https://gladia.io/blog/deepgram-pricing)).
- **ElevenLabs Scribe v2:** up to 32 speakers. **scribe_v1, which QUILL sends, is reported deprecated** ([Vercel](https://vercel.com/ai-gateway/models/scribe-v2)).
- **Google Chirp 3:** no price found.

## A.5 Recommendations from the model research

1. **English recordings default: Parakeet Unified EN 0.6B** (already in the catalogue). **Fix `FILE_RANK` in `file_models.py`:** it ranks Parakeet v3 first, with a docstring claiming the "best published accuracy"; NVIDIA's numbers and sherpa's FLEURS run both say Unified is better for English, and it won QUILL's own 2026-10-22 test.
2. **Other languages:**
   - **Parakeet Ultra** for 25 European languages: pin `csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8` @ `402e1190ce85b9793118ee223db21fb0d12f52db`, CC BY 4.0, Moondream and NVIDIA attribution.
   - ~~Cohere Transcribe 2.0 Nano~~: removed from the plan; no released sherpa-onnx can run it.
   - **Whisper turbo** for any other language.
3. **Fast:** Moonshine base (English) or Whisper base. Parakeet Unified is also fast on a capable CPU.
4. **Most accurate locally:** Parakeet Unified (English); Parakeet Ultra (European languages); Whisper turbo (other languages).
5. **Speakers:** sherpa-onnx diarization with a speaker-count question; Nemotron-3-Diarization when sherpa supports it; retire tinydiarize.
6. **Microsoft cloud:**
   - Keep MAI-Transcribe-2 (catalogue says GA; QUILL already calls it), with speakers turned on.
   - Offer standard Fast Transcription with speakers ($0.36/h) as the clearly-GA fallback.
   - Add **MAI-Transcribe-2.5** as a one-word model change **once it leaves preview** ($0.10/h, better speakers). **Per Jeff's rule, nothing in preview is added.**
   - Watch MAI-2's price after the promotion ends on 2026-12-31.
7. **OpenAI:**
   - gpt-transcribe appears automatically through the live list.
   - Make sure the retiring filter drops the four models that shut down on 2027-02-26.
   - Tell users that OpenAI's speaker labelling ends then, and that MAI-Transcribe is the cloud speaker path.
8. **Catalogue changes:**
   - Add Parakeet Ultra.
   - Optionally add Qwen3-ASR-0.6B and distil-large-v3.5 (Cohere Nano removed).
   - Widen Nemotron's language list to 40 locales, and name both licences on Whisper large-v3.
   - Consider dropping Whisper medium and large-v3 (slow on CPU; turbo covers any language).
   - Update ElevenLabs to `scribe_v2`.
   - Align the Azure size cap.

**Not verified:**
- the exact MAI-Transcribe speaker duration limit;
- whether Fast Transcription speakers were ever preview;
- (Cohere Nano: resolved. No released sherpa-onnx supports it, so it was removed.)
- why sherpa re-exported Parakeet v3 in November and December.

Several leaderboard figures come from secondary sites and differ between snapshots.

---

# Transcription plan, research appendix B: the code survey (15 December 2026)

A read-only survey: nothing was changed. Line numbers are from the tree on 15 December.

## B.1 Transcribe a Recording today

| App | Menu path | Key | Where it is wired |
|---|---|---|---|
| QUILL | Tools > Speech > Live Dictation > Transcribe a Recording... | Shift+F5 | `main_frame_windows_dictation.py:58-63`; `keymap.py:614` |
| QUILL | ... > Transcriptions on This Computer... | Ctrl+Shift+PageUp | `:64-69`; `keymap.py:615` |
| Lite | Tools > Dictation > Transcribe a Recording... / Transcriptions on This Computer... | Shift+F5 / Ctrl+Shift+PageUp | `core/lite/commands_dictation.py:59-72`; `parity.py:320-321` |
| Transcribe | File > Transcribe a Recording... / Transcriptions on This Computer... / Notifications... | Shift+F5 / Ctrl+Shift+PageUp / Ctrl+Shift+N | `apps/transcribe_menus.py:71-77`; tray `:279-280` |

All three apps run one implementation, `DictationTranscribeMixin` (`ui/windows_dictation_transcribe.py:57`).
- QUILL reaches it through an adapter that only supplies hooks.
- Transcribe reaches it through `TranscribeFilesMixin` (`apps/transcribe_files.py:93`).

**QUILL has three other paths:**
- **AI > Transcribe Audio > Transcribe Audio File...** (`main_frame.py:10788-10900`): whisper-1 or Deepgram, run on a raw thread with a progress dialog, and not queued.
- **Tools > Speech > Transcribe Audio or Video (Offline)...** (`main_frame_speech.py:211-307`): stack B, a choice of format, a diarize option, and a raw thread.
- **Generate Captions (Offline)**, and **WordPress > More Media > Transcript for Audio**.

**The dialog** (`ui/dictation_transcribe_dialog.py:96`):
- recordings: Browse, drag and drop, several at once;
- Language;
- Speech model, ranked by `FILE_RANK`. OpenAI appears only with the user's own key and outside Safe Mode;
- an "about this model" box with a time estimate;
- Add timestamps; Obey spoken punctuation and commands; Translate into English;
- Try the First Minute;
- Stop Transcribing.

Removing fillers and the dash style come from the dictation preferences.

**The queue** (`core/windows_dictation/file_queue.py:142`):
- Durable: `<data_dir>/dictation/transcription-queue.json`, written atomically and locked across processes.
- **One job at a time on the machine**, through a runner lock (`transcription-runner.json`, stale after 20 s).
- QUILL, Transcribe and Cast share one data root; Lite's is private.
- States: queued, transcribing, done, failed, stopped. Unknown keys are kept in `_extra`.

**The runtime** (`ui/transcription_queue_runtime.py`):
- Enqueue, stop, retry, cancel, resume and suspend.
- One job per process, with a 10 s heartbeat. A job that cannot run waits with the message "Another QUILL app is running it".
- `resume()` recovers interrupted jobs. A cloud job resumes only if it was approved and Safe Mode is off.

**Threads:** the host's `TaskManager` (QUILL has 4 workers, Lite 2, Transcribe uses the app shell's). Cancellation is checked about once per second of audio.

**Progress reporting:**
- `FileTranscriber` reports each whole percent.
- The queue entry and the notice are updated at 25, 50 and 75%.
- On the UI thread: `activity.LOG` is updated, the status text reads "Transcribing X: NN percent", and the quarters are spoken quietly (`ProgressAnnouncer`).
- One sentence is spoken at the start and one at the end, for example "Transcribed X: 12 minutes, 1,804 words, in 3 minutes. Open Notifications to read the transcript."
- An error tone plays on failure.
- **There is no toast.**

**The result:**
- `FileTranscript.paragraphs` holds `Paragraph(start, text)`, with **no end times**. A paragraph breaks at a pause of 2 s or more, or after 120 s.
- **Phrase start and end times exist** (`Segment.end`, `take()`) **but are dropped** by `writer.add(text, start)`.
- OpenAI audio is sent in units of up to 60 s. There are no word times.

**Output:**
- The transcript is saved privately as `<data_dir>/dictation/transcripts/<id>.txt`, with a notice.
- **Nothing is inserted into a document.** The notice opens it:
  - as a tab in QUILL and Lite;
  - in Review Transcript in Transcribe (Type into a Field, Copy All, Save As, Open in QUILL).
- `FileJob.destination` is unused.

**What has no wx, and what is UI:**
- **No wx:** `file_transcribe.py`, `file_models.py`, `file_queue.py`, `audio_file.py`.
- **UI:**
  - the dialog;
  - Try the First Minute;
  - the `transcription_queue_*` modules. The runtime needs wx only for timers, so it could move to core.
- **Editor-specific parts to abstract for Cast:** detecting Lite, the dictation preferences and profile, opening the result, and the 15 host hooks.

## B.2 Cast's transcript code today

- **The cue:** `TranscriptCue(start_ms, end_ms, text, speaker)` (`core/podcasts/transcripts.py:89`).
- **Formats:** VTT, SRT and JSON parsers (JSON can carry speakers); writers for text, VTT and SRT.
- **Fetching:** one egress point, refused in Safe Mode and for private hosts.
- **The cache:** `app_data_dir()/podcast-transcripts/`, holding `<hash>.txt` and `<hash>.vtt` for each episode.

**Four ways to get a transcript:**
1. **Published by the feed:** Read, Save As and Open in Editor. These are **only on the episode context menu**.
2. **One chapter:** Chapter List > Make Transcript. It cuts the chapter with ffmpeg, then calls `transcribe_audio_file`, which uses the **first installed model**.
3. **The whole episode, hidden:** the chapter finder's Deep setting transcribes with Vosk and drops speakers.
4. **WordPress Make a Transcript:** the result goes **into the post only, never into the cache**.

**The reader:** `ui/transcript_reader.py`, shared with Radio.
- Buttons: Play from Here, Find, Copy, Links, Save As (Markdown, text, VTT, SRT), Open in QUILL, Close.
- Markdown detail: speakers, timestamps, both, or plain (`transcript_detail`).

**What reads transcripts:**
- chapter finding;
- Chapter List's Copy and Make;
- chapter AI;
- clips (snapping to a word, edge words);
- the library transcript index;
- Search Everywhere;
- Summarise;
- Name These Chapters;
- Ask and What Did I Miss;
- WordPress.

**All of them read the cache.** A pipeline that writes the cache reaches every one of them.

## B.3 The engine stacks

| Stack | Pieces | Used by |
|---|---|---|
| **A** windows_dictation | sherpa-onnx models from the shared store; Silero voice detection; the composer; `FileTranscriber`; OpenAI by phrase; 13 cloud providers (`cloud/registry.py`) | Live Dictation and Transcribe a Recording in three apps |
| **B** speech providers | whisper.cpp (its own models; `-tdrz` for speakers); Faster Whisper; Vosk; `SherpaSharedProvider` (**a wrapper around stack A**); Quillin REST cloud | QUILL's offline transcribe, captions, Locked Dictation, Cast chapters, WordPress, the Watch Folder, screenshot notes, recaps |
| **C** AI file transcription | `core/ai/transcription.py` (whisper-1, whole file, 25 MB); `core/ai/diarization.py` (Deepgram; **its pyannote path imports torch**) | QUILL's AI > Transcribe Audio File |

`transcribe_audio_file` picks **the first registered provider with an installed model**. The engine therefore depends on the order providers were registered, not on the user's choice or `FILE_RANK`.

**Conflicts between the stacks:**
- two model folders;
- two ways of sending a file to OpenAI;
- **two Deepgram key stores** (AI Hub and Speech Providers);
- three ways of finding speakers;
- three rules for choosing an engine.

**Recommendation: consolidate on A.** Keep the provider interface only as an adapter, retire C, and never adopt pyannote.audio.

## B.4 Status bars and background work

| App | Status bar | What it shows of background work |
|---|---|---|
| QUILL | Configurable cells (`main_frame_statusbar.py`); F6 and Shift+F6 | The `background_tasks` cell **counts only `_run_background_task` jobs, not transcriptions**. Activating it opens Notifications |
| Lite | 12 cells (`lite_status_cells.py`); F6 | The message cell shows the transcription percentage |
| Radio | 8 cells | Recording and notifications |
| Cast | 11 cells (`ui/podcasts/status_bar_cells.py`): play/pause, mute, volume, speed, queue, inbox, downloads, notifications, sleep timer, clock, AI | The downloads cell, with counts and its own menu, is **the model for a transcription cell**. There is no message cell |
| Transcribe | One plain field | Text only |

**What is already shared:**
- `TaskManager` (progress and cancellation);
- `activity.LOG` and `ProgressAnnouncer`;
- the Activity window (Shift+F9), which lists what is "Still working";
- Repeat Last Result (F9);
- the status-bar helpers.

Only four places call `activity.LOG.begin`. **There is no family command to hear background progress.** Dictation Status, Speak Status Summary and Where Am I? say nothing about the transcription queue.

## B.5 Notifications

The shared pieces:
- **The store:** `core/notifications.py`. QUILL, Transcribe, Cast and Radio share one file; Lite has its own.
- **Toasts:** `ui/toast.py`.
- **Quiet hours:** `core/quiet_hours.py`, with five notice kinds: the timer kind, NEW_EPISODE, DOWNLOAD, REMINDER and URGENT.

| App | Notification list | Toasts | Settings |
|---|---|---|---|
| QUILL | A Notifications dialog that opens each notice's target | Podcasts and downloads only | — |
| Lite | The shared centre, **reachable only from a status cell** | None | None |
| Transcribe | File > Notifications (Ctrl+Shift+N) | None | None |
| Radio | A status cell; opens its own targets | Podcast refresh, reminders, YouTube | Quiet hours |
| Cast | View > Notifications (Ctrl+Shift+N); Help > Notifications... (a modeless window); a status cell; a digest at launch | Yes (`toasts_enabled`, `download_notify`) | Six kinds, each with a switch; quiet hours |

**The transcription queue today** writes notices of four kinds: progress, success, error and warning. But it sends **no toast**, has **no quiet-hours kind**, and makes **no sound on success**.

**Gaps for Cast:**
1. There is no transcription kind or switch.
2. `open_notification_target` opens only show targets. A transcription notice written by QUILL appears in Cast **but cannot be opened**.
3. There is no toast and no quiet-hours kind.
4. There is no status cell for transcription.
5. Activity misses jobs that another app is running.
6. The speech and sound hooks need mapping to Cast's `_announce` and its app sounds.

## B.6 Menus

The counts are from the real menu bars of a new install, captured while the GATE-DOCMENU tests ran. Lite's come from its command table. A submenu counts as one row, plus its own rows.

**Cast:**

| Menu | Rows | Direct |
|---|---|---|
| Podcasts | 29 (38 with Advanced on) | 21 |
| Edit | 6 | 6 |
| View | 32 | 22 |
| Episode | **49** | 46 |
| Downloads | 3 (5) | 3 |
| Window | changes as windows open | — |
| Help | **46** (50) | 24 |
| **Total** | **165** (181) | |

Help > AI Features alone has 22 rows. There are no transcript rows anywhere on the menu bar.

**Totals for the other apps:**

| App | Total rows | Menus (rows) |
|---|---|---|
| Transcribe | 56 | File 11, Dictation 15, Model 4, Options 6, AI 9, Help 11, Window (placed after Help) |
| Lite | 303 (367 with everything on) | File 18, Edit 87, View 16, Insert 9, Format 37, Navigate 55, Tools 63 (Dictation 12), Window 5, Help 13 |
| QUILL | 879 (1,093 with everything on) | File 87, Edit 96, View 23, Insert 48, Format 180, Navigate 84, Tools 286 (Speech 35), AI 38, Window 8, Help 29 |

**Gates and size limits:**
- The menu-shape gate covers only QUILL and Lite. It requires File, Edit, View, Insert, Format, Tools and Help in that relative order, with Help last of the seven.
- **Modules at their size ceiling**, so new wiring goes in new mixins:
  - `main_frame_menu.py`: 3,176 of 3,176 lines;
  - `main_frame.py`: 14,311 of 14,314;
  - `main_frame_speech.py`: 469 of 469;
  - `transcription_queue_runtime.py`: 600 of 600.

## B.7 Existing speaker and AI features

- **Transcribe's "Speakers, Sections and Summary"** (Ctrl+F3) works from text alone. It names speakers from what they say, adds headings, a summary and actions, and previews before applying. It does not analyse the audio.
- **QUILL's AI > Transcribe Audio** finds speakers through Deepgram, or through a pyannote path that needs torch. Transcript Actions offers Minutes, Action Items, Clean Up and Draft.
- **Local speaker finding is built but switched off**, in `core/windows_dictation/post_passes.py`.
  - It uses sherpa-onnx `OfflineSpeakerDiarization` with pyannote segmentation 3.0 and TitaNet small.
  - It is off: `SPEAKERS_ADOPTED = False`, and its models are not in the catalogue.
  - Measured on 17 October: 92% and 89% of turns right for 2 and 3 voices, using about a fifth of a thread and under 400 MB.
- **Cloud speaker finding:**
  - Deepgram and Speechmatics do it, but only in live dictation.
  - The Azure AI Speech provider reports no speaker finding.
  - **Azure MAI-Transcribe's spec supports it, but nothing calls it.**
  - ElevenLabs has a diarize field.
  - OpenAI's diarize model is deliberately excluded.
- **Cast's AI features** use the cached transcript; none of them uses speakers.

## B.8 The QUILL Lite rule

**The pattern already in place:**
- Commands live in the shared mixin, and Lite mixes it in.
- QUILL reaches the same commands through an adapter that only supplies hooks.
- A test forbids that adapter from having commands of its own.

**Every new command needs:**
- a Lite row and a QUILL row;
- parity rows;
- a key, or a written reason for having none;
- a GATE-LITE-COVER test, with the snapshot regenerated;
- F1 help;
- a Key Describer title;
- the generated references;
- settings-vocabulary rows on both sides.

QUILL is ahead of Lite on transcription today: AI Transcribe Audio File, the offline transcribe with its formats and speakers, and captions. The rule allows that, but folding those into the shared component removes the divergence.

## B.9 Cloud plumbing

**OpenAI:**
- The key is "Use My Own AI Key".
- `cloud_problem()` refuses in Safe Mode, or when there is no key.
- **Consent is asked for every recording**, with No as the default. Approval is stored as `cloud_approved`, so the job can resume.
- Audio goes to `/v1/audio/transcriptions` in pieces of up to 60 s.

**The other 13 providers:**
- Credentials are kept in Credential Manager, and consent is per provider and per version.
- **Transcribe a Recording does not offer them yet**, although their `phrase()` call would fit directly.

**Microsoft:**
- **Azure AI Speech** (`cloud/azure.py`) uses the user's key with a region or an endpoint, and no SDK. Its fast transcription uses API version 2024-11-15 and has no speaker finding.
- **MAI-Transcribe** (`cloud_transcribers.azure_mai`) supports speakers and word times, at API version 2025-10-15. It is host-only, because its endpoint comes from settings, and it is **never called**.

**The network egress audit** already has entries for:
- the OpenAI calls;
- generic REST;
- AI transcription and Deepgram;
- every speech provider;
- Cast's transcript fetch.

**New or reworded entries are needed for:**
- whole-file Azure calls (Fast Transcription or MAI);
- any OpenAI call that finds speakers;
- sending files through the other providers' `phrase()`;
- downloading the speaker models.

Retiring stack C removes two entries.

---

# Transcription plan, research appendix D: Google Gemini (15 December 2026)

Research only; nothing was changed. **[secondary]** marks a claim that rests on a non-Google source.

## D.1 What QUILL already has for Google

| File | What it does |
|---|---|
| `core/windows_dictation/cloud/google.py` | Google Cloud Speech-to-Text v2 for **dictation**. It uses the person's service-account JSON (no SDK), sends one phrase at a time, and defaults to `chirp_3`. It has no speakers. |
| `cloud/registry.py:53` | Registers `google:GoogleSpeech` as a dictation provider. |
| `cloud/credentials.py` | Stores the service-account file. It is too large for one Credential Manager entry. |
| `core/speech/cloud_transcribers.py` | File transcription for OpenAI, Groq, ElevenLabs and `azure_mai`. **There is nothing for Gemini.** |
| `core/ai/own_key_providers.py`, `own_key.py` | `GEMINI` is an own-key provider in Choose Your AI. The key is in Credential Manager (or encrypted in the portable copy), shared by QUILL and Lite, and read by `assistant_ai.load_provider_api_key("gemini")`. |
| `core/ai/own_key_gemini.py` | Gemini chat streaming. The key goes in the `x-goog-api-key` header, never the address, and a bad key becomes a plain sentence. **This is the request style to copy.** |
| `core/ai/own_key_models.py` | The Gemini model list and price notes. It already warns that a free-tier key may let Google use content. |

**Conclusion:** the Gemini key is already stored and consented to for chat. Reuse it. Chirp 3's service-account route is far harder for Paul.

## D.2 Which Gemini models are out of preview

| Model | Status | For recordings |
|---|---|---|
| **`gemini-transcribe-1`** | **Stable**, 10 December 2026, no shutdown date | **Purpose-built. Recommended** |
| `gemini-transcribe-live-1` | 10 December 2026, Live API | Live use, not files |
| `gemini-3.5-transcribe` | Previous generation (August 2026), no shutdown date | Up to 1 hour; 30 minutes with speakers or timestamps. Speakers for 3 or more people are experimental. Kept as a fallback only |
| `gemini-3.5-flash-lite`, `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.1-flash-lite` | Stable, general purpose | They can transcribe when prompted, but speakers and timestamps are unreliable |
| `gemini-2.5-flash`, `gemini-2.5-pro` | **Shut down 1 December 2026**, requests rerouted | Avoid |
| `gemini-3-flash-preview`, `gemini-3.1-pro-preview` | Preview | Excluded by the no-preview rule |

Sources: [models](https://aistudio.google.com/docs/models), [Transcribe 1 ("Stable: gemini-transcribe-1")](https://aistudio.google.com/docs/models/gemini-transcribe-1), [deprecations](https://aistudio.google.com/docs/deprecations), [3.5 Transcribe](https://aistudio.google.com/docs/models/gemini-3.5-transcribe). The `ai.google.dev/gemini-api/docs/*` pages now redirect to `aistudio.google.com/docs/*`.

## D.3 How Transcribe 1 works ([transcribe guide](https://aistudio.google.com/docs/transcribe))

- **The call:** `POST https://generativelanguage.googleapis.com/v1beta/interactions` (the Interactions API), with `generation_config.transcription_config`.
- **Audio in:**
  - Ways to send it: upload through the Files API, inline base64, an HTTP or signed address (up to 15 MB), or a Cloud Storage address (up to 2 GB).
  - Formats: WAV, MP3, AIFF, AAC, OGG, FLAC, M4A, PCM, Opus, WebM.
  - For long files, `background=True` with polling.
- **Limits:**
  - **8 hours** per request with word timestamps.
  - **15 minutes per request with speakers on**, up to 8 speakers. Google's advice for longer audio is to "split recordings into segments of 15 minutes or less."
- **Timestamps:** word-level `word_info` with start and end offsets. **The text positions count UTF-8 bytes, not characters.**
- **Modes:** `verbatim` (the default) is required for timestamps and speakers. `smart` tidies the text, but cannot be combined with either.
- **93 languages,** with auto-detection, optional BCP-47 hints, and up to 1,000 custom vocabulary terms.
- **Not supported:** Batch API, caching, flex or priority inference. 1,048,576 input and 262,144 output tokens per request.

The older route, `generateContent` with audio, allows up to 9.5 hours at 32 tokens per second of audio, with speakers and timestamps only by prompt ([audio guide](https://aistudio.google.com/docs/audio)).

## D.4 Price, limits and data use

| Model | Audio input (paid) | Per hour | Free tier | Used to improve Google's products |
|---|---|---|---|---|
| **gemini-transcribe-1** | $1.25 per million audio tokens (about $0.0019 a minute) | **about $0.11 audio; about $0.19 to $0.21 with text output** | Yes | **Free: yes. Paid: no** |
| gemini-transcribe-live-1 | $2.50 per million | about $0.23 plus output | Yes | Free: yes. Paid: no |
| gemini-3.5-transcribe | $2.00 per million | about $0.18 plus output | Yes | Free: yes. Paid: no |
| gemini-3.5-flash-lite (prompted) | $0.30 per million | about $0.035 plus output ($2.50 per million) | Yes | Free: yes. Paid: no |

Sources: [pricing](https://aistudio.google.com/docs/pricing). Notes on the figures:
- Google's per-minute figures assume 25 tokens a second; the audio guide says 32. The two Google pages disagree.
- The output price for Transcribe 1 is $7.50 per million tokens ([llmreference](https://www.llmreference.com/model/gemini-transcribe-1/gcp-vertex-ai) [secondary]).
- One hands-on test measured **$0.198 per audio hour** ([computingforgeeks](https://computingforgeeks.com/gemini-transcribe-1-api-test/) [secondary]).

**Rate limits for Transcribe 1** ([rate limits](https://aistudio.google.com/docs/rate-limits)):
- free: 30 requests a minute and **300 a day**;
- Tier 1 (billing or a $5 prepayment): 150 a minute and 1,500 a day.

**Data use** ([terms](https://aistudio.google.com/docs/terms)):
- **Free tier:** Google uses inputs and outputs to "provide, improve, and develop" its products, and "human reviewers may read, annotate, and process" them. Google says: "**Do not submit sensitive, confidential, or personal information to the Unpaid Services.**"
- **Paid:** not used for improvement; kept for a limited time for abuse detection only; may be stored in any country.
- **EEA, UK and Switzerland:** apps offered there "may use only Paid Services."

## D.5 Google Cloud Chirp 3

| Item | Fact |
|---|---|
| Status | **GA since 13 October 2025** ([release notes](https://docs.cloud.google.com/speech-to-text/v2/docs/release-notes)) |
| Speakers | GA in Recognize and BatchRecognize, not in streaming ([Chirp 3](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3)) |
| Length | Recognize under 1 minute. BatchRecognize 1 minute to 1 hour, but **20 minutes with word timestamps**, and it needs a storage bucket |
| Endpoint | Regional only. **Not available on `global`**, which conflicts with QUILL's dictation default |
| Price ([pricing](https://cloud.google.com/speech-to-text/pricing)) | **$0.016 a minute (about $0.96 an hour)** standard; $0.003 a minute (about $0.18 an hour) dynamic batch; no free tier |
| Setup | A Cloud project, a service account and billing |

**Verdict:** not offered for recordings. It costs about 5 times as much as Transcribe 1, and its setup is hard. It stays the dictation engine.

## D.6 Known problems

- **Speakers beyond 15 minutes fail silently.**
  - The model card says longer recordings "may experience truncation, speaker over-splitting, or timestamp drift" ([model card](https://deepmind.google/models/model-cards/gemini-transcribe-1)).
  - In one independent test, a 17.5-minute, 4-speaker meeting came back with 3 speakers, one person's 217 words were lost, and no error was raised [secondary]. A 10-minute slice got 97.9% of words on the right speaker.
  - A single narrator with speakers turned on came back as 5 speakers. **Leave speakers off for one voice.**
- **Accuracy:**
  - Google's figure is 2.2% on clean speech ([blog](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-transcribe-1/)).
  - Independent meeting tests: 15.4% with a headset and 22.5% from a far microphone. Whisper large-v3 scored 21.2% and 29.9% [secondary].
  - Most of Gemini's errors are **dropped words**. Repeated runs gave the same result.
- **Timing:** 97.4% of words within 200 ms, against 73.6% for Whisper; median drift 40 ms [secondary].
- **Hallucinations, timeouts, and weaker results on noisy audio or rare dialects** are listed on the model card.
- **Busy errors:** 4 of 14 requests on launch day returned 429; backing off and retrying worked [secondary].
- **A new model:** five days old. Vertex AI had no price row at launch [secondary]. Use the Gemini API, not Vertex.

## D.7 Recommendation

1. **Add "Google Gemini (your own key)" with `gemini-transcribe-1`**, reusing the Choose Your AI key.
2. **Without speakers:** send the whole file in one verbatim request with word timestamps, in background mode with polling. This works up to 8 hours.
3. **With speakers:**
   - Cut the recording into pieces of 14 minutes or less at silences that QUILL's voice detection finds, with an overlap.
   - Send each piece with `diarization_mode: "speaker"` and shift its times back into place.
   - Match speakers across pieces with the local speaker model on the overlaps.
   - Never send more than 15 minutes with speakers on.
4. **My Words** become `custom_vocabulary`. The language hint comes from the dialog's language; otherwise Google auto-detects.
5. **Retry** 429s with back-off. On the free tier, each piece counts against the 300-a-day limit.
6. **Convert UTF-8 byte offsets** to character positions before mapping words.
7. **Cost:** about $0.20 per hour on a paid key, or nothing on the free tier, subject to the privacy notice.
8. **Consent text** (drafted from the terms):

   > "Google Gemini transcribes this recording on Google's servers using your Gemini key. If your key is on Google's **free tier**, Google may use the recording and transcript to improve its products, and people at Google may read them. Google asks that nothing sensitive, confidential, or personal be sent on the free tier. With billing turned on for your key, Google does not use them to improve its products, but keeps them for a limited time to check for misuse. For private recordings, choose a local engine."

9. **Wiring:** a module of its own (`quill/core/speech/gemini_transcribe.py`), a host-only kind like `azure_mai`, and a network egress row. It is refused in Safe Mode and is never the suggested choice.
10. **Re-check before release:** the price and rate limits, and whether Google's documentation has settled. Keep `gemini-3.5-transcribe` as the fallback.

**Two existing-code findings:**
- QUILL still offers `gemini-2.5-pro` for chat, although Google shut it down on 1 December 2026 and now reroutes those requests. Also check that `gemini-3.5-flash` is still current.
- QUILL's dictation allows the `global` region with `chirp_3`, which Google does not serve there.

---

# Transcription plan: executive summary of every change (15 December 2026)

This is the whole plan on one page. Details are in the plan above (sections 1 to 13) and appendices A to C. Nothing here has been built.

## Top recommendations and conclusions

**The bottom line:**
- **Build one transcription component on the pipeline QUILL already has.** Do not build a new one.
- **Use Parakeet Unified for English and Parakeet Ultra for other languages, all on the computer.**
- **Switch on the speaker finder that is already built.**
- **Add Microsoft as the cloud choice that finds speakers.**
- **Drop OpenAI's deprecated models now.**

Every model's licence allows what QUILL does.

### Conclusions on models (local, free, on the processor, no torch)

| Question | Answer | Evidence |
|---|---|---|
| **Best model for English recordings?** | **Parakeet Unified EN 0.6B** | Best published English accuracy of any CPU model with a sherpa build (5.91% word errors on the Open ASR average). It won QUILL's own 2026-10-22 test. About 2 to 4 minutes per hour of audio. Already in the catalogue |
| **Best for European languages?** | **Parakeet Ultra** (new) | 25 languages. 9.55% against v3's 11.62% on 25-language FLEURS; 5.80 on English. Same size as v3 (about 670 MB). CC BY 4.0 |
| **Best for Asian languages and Arabic?** | **Whisper turbo** | 99 languages, MIT. Cohere Transcribe 2.0 Nano was tested and removed: no released sherpa-onnx can run it |
| **Any language at all?** | **Whisper turbo** | 99 languages, MIT. The fallback for everything |
| **Fastest, for an old or low-power computer?** | **Moonshine base** (English); Whisper base (others) | Small and quick; less accurate |
| **Live dictation?** | **Nemotron 3.5 Streaming, unchanged** | Built for streaming and 40 locales. It is VS Code's model, and its licence is OpenMDW-1.1, which is permissive |
| **Is Nemotron good for files too?** | **Offered, but not suggested for files** | Parakeet Unified is more accurate on English recordings (Nemotron is 7.91% on English FLEURS) |
| **What to stop offering?** | Whisper medium and large-v3 for new downloads | Slow on the processor, and turbo matches them |
| **Are the licences OK?** | **Yes, for every model QUILL offers or would add** | MIT, Apache-2.0, CC BY 4.0, OpenMDW-1.1, NVIDIA Open Model License: all allow free use and redistribution with attribution. The Nemotron confusion was two relicences in June; QUILL's copy postdates both |

### Conclusions on speakers

| Question | Answer |
|---|---|
| **Can QUILL find speakers on the computer?** | **Yes. It is already built and measured:** 92% of turns right with 2 voices and 89% with 3. It needs two small downloads, MIT and CC BY 4.0 |
| **How long does it take?** | About 6 minutes per hour of audio, on top of transcription. About 2 minutes after the Nemotron-3-Diarization upgrade |
| **Its weak point?** | **Guessing how many people spoke.** About 35% errors when it must guess, against about 8% when told. **Recommendation: ask how many speakers** ("Not sure" allowed), and pre-fill the number from the podcast feed |
| **Can it name them?** | Not by voice. It finds "Speaker 1" and "Speaker 2". **Names come from Paul (Rename Speakers), from the podcast feed, or from AI**, which reads what they say and never invents a name |
| **The best cloud option for speakers?** | **Microsoft MAI-Transcribe-2** ($0.54 per hour, generally available) or **Azure Fast Transcription** ($0.36 per hour). **OpenAI no longer finds speakers** once its deprecated models are removed |

### Conclusions on the cloud

| Question | Answer |
|---|---|
| **Is cloud needed?** | **No.** Local models match or beat cloud accuracy for English and European languages, cost nothing, and keep the audio on the computer. Cloud is optional, with Paul's own key, and never suggested |
| **Recommended Microsoft model?** | **MAI-Transcribe-2**: 60 languages, finds speakers, $0.54 per hour (promotional pricing through 31 December 2026). **Fast Transcription** ($0.36 per hour) is the generally available fallback. **MAI-Transcribe-2.5** ($0.10 per hour, better at finding speakers) is added the day it leaves preview |
| **OpenAI?** | **gpt-transcribe only** ($0.27 per hour, no speakers). The four deprecated models are removed now |
| **Google Gemini?** | **Yes: Gemini Transcribe 1**, labelled Stable. About $0.20 per hour, a free tier, 93 languages, 8-hour files, and the best word timing tested. Speakers only on 15-minute pieces, so QUILL cuts and stitches. **Privacy caveat:** on the free tier, Google may read and use the audio |
| **Cheapest cloud per hour?** | Google Gemini Transcribe 1 (about $0.20, or free on the free tier), then OpenAI gpt-transcribe ($0.27), then Azure Fast Transcription ($0.36); later MAI-Transcribe-2.5 ($0.10) |
| **Which cloud for which job?** | **Speakers in a long recording:** Microsoft. **Cheapest, or the longest files, or precise word times:** Google Gemini. **Already have an OpenAI key and don't need speakers:** OpenAI |

### Conclusions on the experience

| Question | Answer |
|---|---|
| **Can Paul keep working while it runs?** | **Yes.** It already runs in the background, one job at a time across the whole family. The plan adds a status-bar cell, a Progress window that stays open, a key that speaks progress, and notifications |
| **The best transcript format to move through?** | **Headings for sections** (with their time), **one paragraph per speaker turn** beginning with the name, **no timestamp on every line**, clean verbatim, and the summary at the top. In the reader: S for the next speaker, H for the next section, Ctrl+G to go to a time |
| **Which file format?** | Paul picks. The defaults are **Word** in Transcribe, **Markdown** in Cast, and a document in QUILL and Lite. Word output passes Word's Accessibility Checker |
| **The most valuable single change for Cast?** | **Writing finished transcripts into Cast's cache.** Clips, chapters, search, every AI feature and WordPress then use them with no further work |
| **The biggest risk?** | **The four separate transcription stacks.** Until they become one, Paul's choice of model is ignored in three places. Phase 6 removes the risk |

### Final outcome in one line per app

- **Cast:** makes its own transcripts with speakers, reads and exports them richly, shows progress and notifications, and has menus Paul can get through.
- **QUILL:** one way to transcribe instead of four, a level shallower in the menus, with correct Word files.
- **Lite:** everything QUILL gets, in the same change.
- **Transcribe:** Word by default, speakers found from the audio, and a status bar.
- **Radio:** the better reader, and the progress cell.

## What Paul gets

- **One transcription component in every app.** QUILL, QUILL Lite, QUILL Transcribe and QUILL Cast use the same code, models, options, Progress window, notifications and export formats. Radio shares the reader.
- **Every sensible model:**
  - local, torch-free and on the processor: Parakeet, Nemotron, Whisper, Moonshine and others;
  - cloud, with his own key: Microsoft, Google Gemini and OpenAI.
  
  The licences have been checked, and all are fine.
- **Speakers:** who said what, found on the computer, named by him or by AI.
- **Transcripts that are quick to move through:**
  - sections as headings;
  - one paragraph per speaker turn;
  - speakers and timestamps he can show or hide;
  - keys to jump by speaker, by section or to a time.
- **His choice of Word, Markdown, plain text or HTML,** plus caption files.
- **Work goes on in the background while he keeps working:**
  - a status-bar cell that opens a Progress window with the percentage and full detail;
  - a key that speaks the progress;
  - notifications when a job finishes or fails.
- **Cast's menus reorganised,** from 4 long menus to 11 shorter ones.

## Models

| Change | Detail |
|---|---|
| **English default for recordings** | Parakeet Unified EN (already offered). Fixes `FILE_RANK`, which wrongly favoured Parakeet v3 |
| **New: Parakeet Ultra** | 25 European languages, better than v3 at the same size. CC BY 4.0. Replaces v3 for new downloads |
| **New: speaker models** | pyannote segmentation 3.0 (MIT) and TitaNet small (CC BY 4.0). Switches on the speaker finder that is already built |
| **Later, after testing** | Possibly Qwen3-ASR and distil-large-v3.5. A model that fails its test and cannot be recovered is dropped (Cohere Nano was) |
| **Upgrade path** | NVIDIA Nemotron-3-Diarization, when sherpa-onnx supports it: faster, and it counts the speakers itself |
| **Updated** | Nemotron's language list (40 locales); Parakeet v3's pin; the Whisper large-v3 licence row |
| **Proposed for removal from new downloads** | Whisper medium and large-v3 (Jeff decides) |
| **Retired** | whisper.cpp tinydiarize for speakers; later, whisper.cpp and Faster Whisper themselves |
| **Unchanged** | Nemotron 3.5 stays the live-dictation default |
| **Never adopted** | pyannote.audio (it needs torch); SenseVoice, Reverb and DiariZen (restrictive licences) |

## Cloud services

| Service | Change |
|---|---|
| **Microsoft Azure Fast Transcription** (GA, $0.36/h, finds speakers) | **Added** |
| **Microsoft MAI-Transcribe-2** (GA in the catalogue, $0.54/h list, finds speakers) | **Added as the recommended cloud choice**, once a live check confirms GA. The code exists; nothing calls it yet |
| Microsoft MAI-Transcribe-2.5 (preview, $0.10/h) | **Not added until it is GA**; a one-word change then |
| **OpenAI gpt-transcribe** ($0.27/h, no speakers) | The only OpenAI transcription model offered |
| **OpenAI gpt-4o-transcribe, gpt-4o-mini-transcribe, gpt-4o-transcribe-diarize, whisper-1** | **Removed now** (Jeff). Saved choices move to gpt-transcribe |
| **Google Gemini Transcribe 1** (Stable, about $0.20/h, free tier, 8-hour files, speakers on pieces of 15 minutes or less) | **Added** if Jeff agrees (T14), using the Gemini key from Choose Your AI. Free-tier privacy is spelled out at every send. Chirp 3 is not offered for recordings |
| ElevenLabs | `scribe_v1` updated to `scribe_v2` |
| Azure size cap | 300 MB lowered to the documented 250 MB |
| **New: Set Up Cloud Transcription...** | One guided window in every app: choose a service, connect, test, give consent. Reached from the dialog, from AI > Accounts and Usage, and through Ask. Keys stay in Credential Manager; refused in Safe Mode; per-recording consent and a cost estimate before sending |

## New and changed windows

| Window | Change |
|---|---|
| **Transcribe dialog** (Shift+F5, every app) | Gains Find speakers, How many speakers, output format, Show speakers, Timestamps, "Put the transcript in a new document or at the cursor", and cloud services |
| **Progress window** (Ctrl+Shift+PageUp, every app) | Replaces the modal "Transcriptions on This Computer". It is its own window and stays open. It shows each job's percentage, a progress bar, rich detail and history, with Pause, Stop, Retry, Move Up and Down, Open Result, Open Folder and Copy Details |
| **Transcript reader** (Cast, Radio, Transcribe) | Moves by speaker (S), by section (H), and to a time (Ctrl+G). Adds Where Am I, "go to what is playing", Rename Speakers, and show or hide speakers and timestamps |
| **Set Up Cloud Transcription** | New (see Cloud services above) |
| **Rename Speakers** | New |

## Settings (new or changed)

| Setting | Default | Apps |
|---|---|---|
| Find speakers | On in Cast and Transcribe; off in QUILL and Lite | All four |
| How many speakers | Not sure (Cast pre-fills it from the feed) | All four |
| Show speakers | On | All four, and the reader |
| Timestamps | Section headings only (also: none, each turn, each paragraph, every N minutes) | All four, and the reader |
| Transcript format | Cast: Markdown. Transcribe: Word. QUILL and Lite: open as a document | All four |
| Where the transcript goes | A new document | QUILL and Lite |
| Verbatim | Clean | All four |
| Notify when a transcription finishes | On (toast only while the app is in the background) | All four, Radio |
| Quiet hours | Gains a transcription kind; failures still get through | All |
| Status-bar Transcription cell | Shown while a job runs or waits | QUILL, Lite, Transcribe, Cast, Radio |
| Cast's `transcript_detail` | **Replaced** by Show speakers and Timestamps; the old values carry over | Cast |

Every new setting gets rows in the settings-vocabulary audit and in the settings documentation.

## New commands

| Command | Apps |
|---|---|
| Make a Transcript of This Episode... | Cast |
| Read Transcript, Save Transcript As..., Open Transcript in QUILL (moved onto the menu bar) | Cast |
| Show Speakers, Timestamps ▸, Rename Speakers... | Every app with a transcript |
| Speakers, Sections and Summary... (AI; until now only in Transcribe) | All four |
| Transcription Progress... (Ctrl+Shift+PageUp) | All, including Cast and Radio |
| Say Transcription Progress (key to be chosen through the gates) | All |
| Set Up Cloud Transcription... | All four |
| Notifications (a menu row) | Lite, with QUILL's matching route |

## Changes across the apps

| App | What changes |
|---|---|
| **QUILL Cast** | Joins the shared pipeline. A Transcript menu, transcripts it makes itself (with speakers), cache-backed results that clips, chapters, search, AI and WordPress all use, the Progress window and status cell, transcription notices and toasts, notices it can open, and **11 menus instead of 7** |
| **QUILL** | Transcribe a Recording moves up a level, to Tools > Speech. Three older transcription commands fold into it. The background-tasks cell counts transcriptions. Every Word file gets correct properties, the right language and no empty paragraphs. Plus the Progress window and notifications |
| **QUILL Lite** | The same dialog, reader, formats, Progress window and status cell, and a Notifications menu row. QUILL gets everything Lite gets, in the same change |
| **QUILL Transcribe** | Saves as Word by default. A cell status bar. The reader keys in Review Transcript. AI speaker naming now reads the structured transcript |
| **Quill Radio** | The reader keys, a status cell, and opening transcription notices |
| **Other apps** | Nothing now. The Progress window is built so downloads, conversions and exports could join it later |

## Menus

| App | Change |
|---|---|
| **Cast** | **Podcasts** (21 to 18 direct rows), Edit (unchanged), **View** (20), **Episode** (46 to 17), **Playback** (new, 20), **Transcript** (new, 11), Downloads, **Tools** (new, 9), **AI** (new, 17; moved out of Help), Window, **Help** (24 to 17). No key changes. A row-by-row before-and-after table goes to Jeff before anything moves. The menu-shape gate is extended to Cast and Transcribe |
| **QUILL** | Transcribe a Recording moves up a level, to Tools > Speech; the three folded commands keep their rows for one release. QUILL's very long Tools, Format and Edit menus are listed for a later, separate plan |
| **Lite** | A Notifications row. Its long Edit and Tools menus are listed for the same later plan |
| **Transcribe** | Gains Rename Speakers and the show or hide toggles. No menu is over 20 rows |

## Bugs fixed first (phase 0)

1. Word files: author "python-docx", a 2013 creation date, no title, hard-coded en-US, and empty paragraphs.
2. Cast discards speaker names in VTT transcripts, and does not write them.
3. `FILE_RANK` favoured the wrong Parakeet.
4. The HTML export hard-codes English and has no main landmark.
5. The Azure size cap.
6. ElevenLabs' deprecated model.
7. OpenAI's deprecated models, removed now.
8. WordPress throws its transcript away.
9. The dead `destination` option.
10. The retired `gemini-2.5-pro` still listed for chat.
11. Google dictation's `global` region paired with `chirp_3`.

## Under the hood

- **Four transcription stacks become one.** The shared pipeline (stack A) takes over:
  - Cast's chapters, WordPress and the Watch Folder;
  - captions, Locked Dictation and recaps;
  - QUILL's offline and AI transcription.
  
  A second Deepgram key store is merged, and two network egress entries go away.
- **One structured transcript model,** `TranscriptDocument`, replaces four text conventions. One exporter writes every format.
- **Progress is written to the shared queue,** so every app sees the job that is running, whichever app is running it.

## Phases

| Phase | What |
|---|---|
| 0 | The bug fixes, and **every retired or deprecated model removed** (OpenAI's four, gemini-2.5-pro and -flash, ElevenLabs scribe_v1, MAI-Transcribe-1), plus Whisper medium and large-v3 deprecated for new downloads |
| 1 | Core, started alongside phase 0 with the small pieces first: phrase times and the catalogue, then the transcript model, the exporter, speakers and the service |
| 2 | The Progress window, status cells and notifications |
| 3 | The commands and dialogs in every app |
| 4 | Cast's menus, after approval |
| 5 | Cloud: Google Gemini and OpenAI |
| 6 | **Microsoft and Azure, last**, because they need the most new wiring |
| 7 | Consolidation onto one stack |
| — | Documentation throughout; the website only when Jeff says publish |

## Waiting on Jeff

- T1 to T14 in section 13 (T14, Gemini, is recommended yes). T15 is decided.
- The Cast menu table.
- A go to start phases 0 and 1.
