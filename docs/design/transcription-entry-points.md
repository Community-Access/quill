# Where QUILL starts transcription

Phase 7 engineering review, 15 December 2026. [Work item 4466](https://github.com/Community-Access/quill/issues/4466) and [parent 4450](https://github.com/Community-Access/quill/issues/4450).

## Consolidation update for #4476, 16 December 2026

The call index below is the earlier survey for #4466. Its line numbers
belong to that snapshot. Use the following table for the recording branch.
A shared model runs one recognition pass. No caption, preview or background
client gains permission to send audio from a saved key.

| Earlier finding | Current route and evidence |
|---|---|
| Queue, preview and private review (A) | `transcription.service.recognize` builds one FileTranscriber per request. `service.transcribe` and the private save both use `recording_result.structure`. The queue still owns its leases, stage events, recovery and result path. See `test_recording_service.py` and `test_transcription_queue_runtime.py`. |
| QUILL’s separate file commands (B, C) | Superseded by #4475. The offline entry filters out cloud choices. The AI entry opens Transcribe a Recording. The old audio picker and speaker upload have been removed. The unrelated AI progress window remains. |
| Older offline providers (B) | `speech.transcribe.transcribe_audio_file` is a compatibility call. Local selection checks the network flag before availability, ranks the shared models for the language, and honours an explicit installed choice. The Sherpa adapter calls the recording engine directly. It never goes back through the provider selector. |
| Captions, Watch Folders, WordPress, probes and voice clips (B) | QUILL and Studio share `ui.recording_captions`. Both caption writers use the existing cue serializers. Watch profiles pass timing, language and model preferences. WordPress gets local phrases for review. Helpers for short clips, installed-component checks and the diagnostic probe keep their caller's format. The microphone lifecycle stays with its host. |
| Cast’s extra chapter pass | `service.chapter_pass` first tries the chapter-only Vosk model. Missing or unusable Vosk falls back to a local recording model. Stopping never tries another model. See the chapter command and cache tests in `test_recording_service.py`. |
| Unattended OpenAI and extensions (C, D) | Profile consent and host approval are separate. The 25 MB adapters use the existing OpenAI phrase transport with an invocation-local credential. They recheck authority on retry. Other REST kinds keep their reviewed adapter. See `test_transcription.py`, `test_quillin_providers.py` and `test_watch_transcription_profile.py`. |
| Two Deepgram stores and a second speaker path (C) | Speech Providers owns the live key. The optional move verifies the destination before removing the matched old key. Reading, testing, removing and saving a different key never import it. Recording speakers use the local pass from #4471. See `test_deepgram_key.py`. |
| Duplicate egress and oversized modules | The old OpenAI file POST and Deepgram diarization POST no longer exist. The network audit loses both entries. The size budgets for the editor and AI Hub are lower. |

### Retirement conditions for whisper.cpp and Faster Whisper

Keep both adapters for people who installed them. An explicit selection,
an existing model or a guided self-test must keep working. A missing model
must lead to setup or a clear error. It must never cause an upload.

1. Route new recording work through the service. Prefer a suitable shared
   model when the person has no saved preference. Keep the two older
   providers available in Manage Speech Models during the transition.
2. Before changing any saved choice, verify the replacement on Windows
   for that language and task. Include translation, labels, silence, long
   recordings, captions, stopping, CPU performance and memory. Compare the
   same synthetic material on both engines. Check portable and installed
   builds with a screen reader.
3. Offer a named replacement with its size, licence and a way back. Keep
   the previous files and choice until the person accepts. Retire a download
   or adapter only after its users have an equivalent route, installer and
   support documentation agree, and an owner approves removal.

Windows assistive technology, live capture and packaged engines remain
separate verification steps. The cross-platform checks use synthetic
phrases and mock transports.

## Read this before moving an engine

Start with the local file adapter. A change to the recording queue first would also affect the offline provider that already calls it. Moving the AI uploader first would change an extension and an unattended watch action as well as the editor. The three dependencies are visible at `core/speech/providers/sherpa_shared.py:96`, `core/speech/quillin_providers.py:206` and `core/watch_transcribe.py:302`.

**Source and limits.** Paths below start at `quill/` unless they begin with `tests/`, `standalone/` or `docs/`. Line numbers refer to the Round 2 tree through the speaker edits, on main at [3f1c2f3e](https://github.com/Community-Access/quill/tree/3f1c2f3ea2dfd50629587ec8c632695cdff4fd84). The audit used no speech service. This static map still needs a Windows walkthrough. “Not traced” marks a missing connection or shortcut. It does not mean that no binding exists.

I used ripgrep for menu text, command IDs, settings, manifest contributions, engine names and endpoint strings. I walked Python call expressions with the standard library AST, recorded enclosing functions and followed callbacks, imports and aliases by hand. The call index below includes background work and probes. I excluded image recognition, song identification, keyword detection unrelated to dictation, speech synthesis and UI messages that happen to use the same method names. Dynamic third-party extension code beyond its declared host adapter is not traced.

### Working key for the four routes

The full plan's section 2 was not in this checkout. The [parent's service description](https://github.com/Community-Access/quill/issues/4450) identifies A, and the retirement notes identify the AI upload in C. The letter for the extension path is provisional. The module and call site in each row identify the route independently of those labels.

- **A — recording and live dictation.** `core/windows_dictation/file_transcribe.py:383` runs a file job. Live phrases and streams are a separate branch of the same engine family, at `core/windows_dictation/recognizer_worker.py:284` and `core/windows_dictation/cloud/recognizer.py:154`.
- **B — speech providers.** `core/speech/transcribe.py:70–134` selects an available offline engine and calls its file method. Other clients construct a request directly. The registry is in `core/speech/service.py:50–105`.
- **C — AI file upload.** `core/ai/transcription.py:99–164` and `core/ai/diarization.py:52–67` take different paths. A request for speaker identification can bypass the ordinary transcription call altogether at `ui/main_frame.py:10830–10842`.
- **D — declared cloud providers.** The host accepts a manifest, registers an adapter in B and calls either C or a host-owned HTTP client. See `core/quillins/validation.py:628–633`, `ui/main_frame_quillins.py:236–267` and `core/speech/quillin_providers.py:183–268`. The plan's exact D designation is not traced.

## Files and recordings

### One recording command in three apps

| Entry and default key | Handler and destination |
| --- | --- |
| QUILL, Tools > Speech > Live Dictation > Transcribe a Recording, Shift+F5 | `ui/main_frame_menu.py:2241`, `ui/main_frame_windows_dictation.py:61–62,320` and `core/keymap.py:614` lead to `cmd_transcribe_audio_file`. The host opens a saved file at `ui/main_frame_windows_dictation.py:179`. |
| Lite, Tools > Dictation > Transcribe a Recording, Shift+F5 | `core/lite/commands_dictation.py:59–64` binds the same handler. Notification and private-file behavior are exercised at `tests/unit/apps/test_lite_transcribe_audio_file.py:156`. |
| Transcribe, File > Transcribe a Recording, Shift+F5 or legacy Ctrl+O. Also available from the tray. | `apps/transcribe_menus.py:62–71,225,279`, `core/transcribe/parity.py:63,83` and `apps/transcribe_files.py:133–160`. The notice opens Review Transcript with copy, save and editor actions. |
| Recording dialog, drop a file or use Try the First Minute. Separate shortcut not traced. | `ui/dictation_transcribe_dialog.py:65–89` and `ui/transcribe_first_minute.py:129`. The preview runs a clipped A job outside the full queue. |

All three use **A**. `ui/windows_dictation_transcribe.py:76–132` reads the speech language and rewrite preference, checks cloud eligibility and consent, prepares keywords and enqueues jobs. `ui/dictation_transcribe_dialog.py:71–81` records path, model, language, timestamps, spoken commands, translation, filler removal, dash preference and keywords. The worker calls the engine, saves the text and posts a notice at `ui/transcription_queue_runtime.py:355,377,398`. Its durable terminal record is separate at `ui/transcription_queue_runtime.py:446–474`.

**Model boundary.** The local list includes Moonshine tiny and Whisper tiny, installed language-compatible models and eligible OpenAI file models. Live-only entries are excluded. See `core/windows_dictation/file_models.py:191–256` and its ranking at lines 79–92. A file uses the local recognizer or the OpenAI phrase path. The latter refuses translation here. See `core/windows_dictation/file_transcribe.py:224–271,549–557`. Do not infer that all live cloud providers are selectable for a recording.

### Other ways to start from a file

| Command and key | Handler, choice and result |
| --- | --- |
| QUILL, Tools > Speech > Transcribe Audio or Video (Offline). Key not traced. | **B**. `ui/main_frame_menu.py:2243–2248` → `ui/main_frame_speech.py:211–239,268,291–302`. Chooses model, optional speakers and format. Creates a text, Markdown or HTML tab. |
| QUILL, Tools > Speech > Generate Captions (Offline). Key not traced. | **B**. `ui/main_frame_menu.py:2249–2251` → `ui/main_frame_speech.py:311–345,348–388`. Default installed model, timestamp request and a save dialog. |
| Studio, Voices > Generate Captions (Offline), Ctrl+Shift+C. Also the demo completion action. | **B**. `apps/studio.py:1041–1043,1067,1126,1715–1720` and `apps/studio_demo_finish.py:200–202` → `ui/audio_studio/captions_command.py:21–78,95,110`. Saves captions or writes beside a supplied source. Provider and default model come from `apps/studio.py:1664,1710`. |
| QUILL, AI > Transcribe Audio File. English translation is an option in that dialog. Key not traced. | **C**. `ui/main_frame_ai_menu.py:234–240` → `ui/main_frame_menu_bindings.py:613–614` → `ui/main_frame.py:10777–10806,10830–10842,10875`. OpenAI key, language, translate flag, speaker checkbox, maximum speakers and a second key when identifying speakers. The result opens for review. |
| Watch Folder Profiles, automatic when a rule matches. Key not traced. | `ui/main_frame_menu.py:2672–2684` and `ui/main_frame_watch_profile.py:201–224`. **B** uses model ID, language and output format at `core/watch_transcribe.py:153–162,197–221`. **C** checks file size and the OpenAI key, reads language and writes a free sibling path at `core/watch_transcribe.py:270–324`. Both can run outside the interactive dialog. |
| WordPress, Media > Captions for Video or Transcript for Audio. Keys not traced. | **B**. `core/wordpress/menu.py:172–173` → `ui/wordpress_listen_commands.py:59–79,123–131,227–241`. A media profile supplies the download. The local file gets a timed request and review before use. See `core/wordpress/listen_engines.py:81–84`. |
| WordPress, Post This Episode when the transcript is missing. Key not traced. | **B**. `ui/wordpress_listen_pages.py:459–497`. Confirmation can request a local transcript for the episode draft via the same listen engine. |

QUILL reads `speech_whisper_path` and `speech_provider` in `ui/main_frame_speech.py:36–52`. Offline selection rejects a network-backed provider. `speech_default_model_id` is read at `ui/main_frame_speech_models.py:78–85`. A helper call with no preferences uses installed models from the available offline providers at `core/speech/transcribe.py:70–103`. These paths can choose differently.

## Chapters, media and microphone input

| Entry and key | Handler, engine and result |
| --- | --- |
| Cast, Episode > Chapter List, Ctrl+Alt+L, then Make a Transcript of This Chapter. A chapter AI action can offer the same command. | **B**. `apps/podcasts_menu_episode.py:22`, `ui/podcasts/chapter_list_window.py:397–398`, `ui/podcasts/chapter_list_ai.py:48–56` → `ui/podcasts/chapter_list_actions.py:123–148`. `core/podcasts/chapter_audio.py:327–391` checks the chapter cache, cuts the selected interval, passes language and timestamps, shifts back to episode time and caches VTT. |
| Cast, Ctrl+Shift+P, Find Chapters in This Episode or Analyse Chapters in This Episode. | **B** when the budget permits it. `standalone/cast/docs/userguide.md:1355–1359` and `ui/main_frame_podcasts.py:557–570,1008–1010` distinguish keeping from reviewing. `ui/podcasts/chapter_cues.py:169–237` checks cached and available words first. The per-show setting falls back to Thorough at `ui/podcasts/chapter_inference_ui.py:331–342`. Deep can run the chapter provider and cache text plus timed VTT at `ui/podcasts/chapter_cues.py:116–149`. Provider choice is at `core/speech/service.py:179–204`. |
| QUILL or Studio recording chapter workbench, propose AI titles. Studio opens Find Chapters with Ctrl+Shift+R. Proposal key not traced. | **B**. `ui/main_frame_recording_chapters.py:41–51` and `apps/studio.py:947` lead to the workbench. The title action at `ui/audio_studio/chapter_workbench.py:797–801` uses offline excerpts and passes text to the title task at `core/speech/chapter_titles.py:6,107–130`. Silence detection alone does not request this text. |
| Studio, Add a spoken screenshot note. Key not traced. | **B**. `ui/studio_capture_note.py:18–58,107–136` → `core/screenshot_note.py:39–60`. Chosen microphone, local model and reviewable text stored with source hash and engine identifiers. |
| Media recap when text is missing. Exact host menu and key not traced. | **B**. `ui/media/recap_actions.py:36–40,62–83` injects a clip transcriber into `core/media/recap.py:123`. Uses an installed offline model and a recap cache. |
| Radio, Playback > Transcript, Ctrl+Shift+T. Cast, Read Transcript. | These routes can open existing text without running a speech engine. `apps/radio_video_menu.py:80–81` → `ui/radio/transcript_command.py:38–51` reads a caption track. `ui/podcasts/transcript_actions.py:22–45` reads cached or fetched material and the detail preference. Cast's direct read key is not traced. |
| Cast and Radio, Edit > Dictate Here, Ctrl+F11. | **A** via the current dictation owner or Transcribe. `core/windows_dictation/dictate_here.py:1–16,132–173` checks the destination field. This is dictated input into a field, separate from the playing media. |
| QUILL Live Dictation, Lite Tools > Dictation, and Transcribe Dictation > Start Dictation, Ctrl+F11. | **A**. `core/keymap.py:610`, `core/lite/commands_dictation.py:55`, `apps/transcribe_menus.py:85–94`, `core/transcribe/parity.py:52` and `ui/windows_dictation_commands.py:198`. Live engine settings and provider storage are listed below. |
| QUILL and Lite, Start or Stop Live Transcript, Ctrl+Alt+Shift+PageDown. | **A**. `core/keymap.py:617`, `core/lite/commands_dictation.py:80–85` and `ui/windows_dictation_extras.py:150–178`. Writes to a new document. The separate Transcribe app excludes this command at `core/transcribe/parity.py:97–98`. |
| QUILL, Tools > Speech > Locked Dictation, Ctrl+F9, or Dictate (Offline), Ctrl+Shift+Grave then Shift+D. | **B**. `core/keymap.py:554,604`, `ui/main_frame_menu.py:2174–2175,2240`. The locked session calls `core/speech/dictation/controller.py:438` → `ui/dictation_live_services.py:135` → `ui/dictation_transcription.py:35–59,148`. One-shot insertion uses `ui/main_frame_speech_voice.py:68–79`. |
| QUILL, Tools > Speech > Voice Command, Voice Conversation Mode or Listen for Hey QUILL. Default keys are empty. | **B** provider interface. `ui/main_frame_menu.py:2179–2194`, `core/keymap.py:362–364`, `ui/main_frame_speech_voice.py:173–195,434,623–673`. The results dispatch a command, conversation turn or wake decision using `ui/main_frame_speech_models.py:90–114`. |
| Assistant voice question, Ctrl+F9 in the panel, or media Listen command, key not traced. | **B** interface. `ui/assistant_panel.py:457–498` and `ui/media/listen_mixin.py:46–62,111–150` use `ui/voice_services.py:26–36,72–109` with an injected provider, model and microphone. The caller consumes the text. |

## Engine boundaries and duplicates

### Local and live engines

**B** registers whisper.cpp, Faster Whisper, Vosk and the shared Sherpa provider conditionally at `core/speech/service.py:50–105`. Their execution sites are in the call index. Shared Sherpa converts the request to an A job at `core/speech/providers/sherpa_shared.py:299–349,93–96`. A separate Moonshine adapter calls the local dictation model at `core/speech/providers/moonshine_tiny.py:83–89,216`. Its activation in the default registry is not traced. A shared service must avoid B calling A calling B recursively.

**A live** reads `windows_dictation_engine`, `windows_dictation_speech_language`, `windows_dictation_speech_providers` and `windows_dictation_speech_provider_consent` at `core/windows_dictation/settings_fields.py:91–93,149–150,171–174`. These are independent of the file job's model. See `core/windows_dictation/cloud/registry.py:46–79,92–112` and `core/windows_dictation/cloud/recognizer.py:154,173`. In the following table all paths start at `core/windows_dictation/cloud/`. The registry holds the provider list, while the provider methods read the actual settings. A model chosen on a server at runtime is not traced.

| Provider | Live or phrase implementation |
| --- | --- |
| Azure and Google | `azure.py:418,438` and `google.py:445` |
| Amazon and IBM | `amazon.py:469` and `ibm.py:202,262` |
| Deepgram, AssemblyAI and Speechmatics | `streaming_providers.py:146–165,257,391`. Deepgram defaults to nova-3. |
| ElevenLabs, Gladia and Rev AI | `streaming_more.py:182,324,466` |
| Groq and Mistral | `rest_providers.py:104–119,172–184` |
| OpenAI | `openai_provider.py:142–168`. The phrase path is also used by the file engine at `core/windows_dictation/file_transcribe.py:271`. |

### Extension and AI calls

The bundled manifests declare providers in `quillins_bundled/openai-whisper-transcription/manifest.json:12–17`, `quillins_bundled/groq-transcription/manifest.json:12–17` and `quillins_bundled/elevenlabs-transcription/manifest.json:12–17`. They contribute engines to the host. An independent transcription command or accelerator in those manifests is not traced. The generic offline helper excludes network engines at `core/speech/transcribe.py:34–36,85–89`. Registration alone cannot prove a user can choose a provider from an offline menu.

- **D to C.** The legacy OpenAI adapter name remains, but it invokes the AI implementation at `core/speech/quillin_providers.py:183–209`. The current default is gpt-transcribe. Translation follows transcription with a separate text step at `core/ai/transcription.py:99,121–164`.
- **D to REST.** The other adapter calls the host at `core/speech/quillin_providers.py:225–242`. Groq uses whisper-large-v3-turbo and ElevenLabs uses scribe_v2. Azure MAI needs its own endpoint, with the text route at `core/speech/cloud_transcribers.py:100–138,278–286`. Timed Fast and MAI clients are at `core/speech/azure_fast_transcribe.py:270–328`. A shipped UI caller of those two timed methods was not traced.
- **C speaker branch.** The dialog checks for an OpenAI key before dispatch, then separately requests Deepgram when speakers are checked. That branch precedes the translation branch at `ui/main_frame.py:10794–10842`. The file service chooses Nova-3 or an alternate local diarizer at `core/ai/diarization.py:52–67,100–114,197`. A UI path to that local alternative is not traced.
- **Two Deepgram key identities.** AI reads `QUILL_DEEPGRAM_API_KEY` at `ui/main_frame.py:10919–10929`. Dictation derives the target from the provider and field at `core/windows_dictation/cloud/credentials.py:106–111,133–154` for the provider at `core/windows_dictation/cloud/streaming_providers.py:97–118`. Test both present, only one present, different keys and explicit removal. Never move a key or copy consent automatically.
- **Separate choices for similar jobs.** Compare file model and language in `ui/dictation_transcribe_dialog.py:71–81`, the offline preferences in `ui/main_frame_speech.py:36–52` and `ui/main_frame_speech_models.py:85`, watch options in `core/watch_transcribe.py:160–162` and the chapter override at `ui/podcasts/chapter_cues.py:120–129`. Preserve each explicit selection before considering a shared default.

### Network audit after retirement

Two C rows are **conditional removal candidates**, both in `tools/network_egress_entries.py`. Neither can safely be deleted as part of this research.

1. Line 714, `core/ai/transcription.py::_post_audio`. Move the dialog, translation, cloud watch action and OpenAI Quillin first. See `ui/main_frame.py:10838–10842`, `core/ai/transcription.py:164`, `core/watch_transcribe.py:302` and `core/speech/quillin_providers.py:206`.
2. Line 722, `core/ai/diarization.py::_diarize_deepgram`. Preserve file speaker turns before removing the branch at `ui/main_frame.py:10833`. Live WebSocket recognition at `tools/network_egress_entries_speech.py:85` is a different operation.

Retain the A phrase and realtime rows at `tools/network_egress_entries.py:440,454` and the Azure and REST rows at lines 541 and 546 while the transports remain. Any new transport needs an audited replacement row before deleting the old one.

## Proposed order and tests to add first

These recommendations cite existing tests. No migration has run.

1. **Freeze the offline helper contract.** Start at `core/speech/transcribe.py:70–134`. Existing provider choice and network exclusion tests are in `tests/unit/core/speech/test_transcribe.py:70,82` and `tests/unit/core/speech/test_quillin_providers.py:175`. Add a contract matrix for missing models, explicit offline choice, cancellation, silent audio and timestamp precision. Verify that a network adapter cannot be selected by fallback.
2. **Move clip and document consumers one at a time.** Start with `core/podcasts/chapter_audio.py:374–391`, then `ui/audio_studio/captions_command.py:67–95`, `ui/main_frame_speech.py:268–302`, `core/watch_transcribe.py:205–221` and `core/wordpress/listen_engines.py:81–84`. The episode-time cache is covered at `tests/unit/core/podcasts/test_chapter_audio.py:93`. Add cross-host tests for offsets, caption languages, save paths, partial writes and transcript review. Compare clean, timed and speaker-aware output.
3. **Keep B's shared bridge one way.** Inspect `core/speech/providers/sherpa_shared.py:96,349` and `core/windows_dictation/file_transcribe.py:444–466`. Existing checks are at `tests/unit/core/speech/test_sherpa_shared_provider.py:76` and `tests/unit/core/test_windows_dictation_file_transcribe.py:123`. Add a single-execution assertion across the bridge and tests for safely cancelling a preview without cancelling an unrelated queue item.
4. **Move D and C together behind explicit consent.** Target `core/speech/quillin_providers.py:206,233`, `core/watch_transcribe.py:302` and `ui/main_frame.py:10830–10842`. Existing mocked routing tests are at `tests/unit/core/speech/test_quillin_providers.py:60,80,103`, `tests/unit/core/speech/test_cloud_transcribers.py:38` and `tests/unit/core/ai/test_transcription.py:164,179,201`. Add a mocked four-way speaker and translation matrix, separate credential and consent cases, upload refusal, retry cancellation and an assertion that the cloud watch path never silently substitutes a provider. Remove C only when its last caller has moved.
5. **Leave queue ownership and live microphone lifetimes until last.** Preserve `ui/transcription_queue_runtime.py:355–408` and `ui/windows_dictation_extras.py:150–178`. Existing coverage includes `tests/unit/ui/test_transcription_queue_runtime.py:30`, `tests/unit/ui/test_transcribe_first_minute.py:33` and `tests/unit/apps/test_lite_transcribe_audio_file.py:156`. Add Windows tests with two hosts, recovery after a crash, loss of focus, cancellation, private review, one spoken completion and one saved result per job.

## Call index

Each row names the enclosing caller and the target expression at the cited line. The letter identifies the route at that call. Intermediate calls and diagnostic probes are included so they are not accidentally deleted with an old user command. For example, the component check at `core/optional_components.py:524–546` and the timing probe at `core/footprint/live_probe.py:66–102` both run an engine.

| Route | File and line | Caller | Target |
| --- | --- | --- | --- |
| C | `core/ai/diarization.py:65` | `diarize_file` | `_diarize_deepgram` |
| C | `core/ai/diarization.py:67` | `diarize_file` | `_diarize_pyannote` |
| C | `core/ai/transcription.py:149` | `transcribe_file` | `_post_audio` |
| C | `core/ai/transcription.py:164` | `translate_file` | `transcribe_file` |
| B | `core/footprint/live_probe.py:102` | `probe_speech_provider` | `provider.transcribe_file` |
| B | `core/media/recap.py:123` | `RecapService.text_for` | `self._transcriber` |
| B | `core/optional_components.py:546` | `_verify_stt` | `transcribe_audio_file` |
| B | `core/podcasts/chapter_audio.py:374` | `transcribe_chapter` | `engine` |
| B | `core/screenshot_note.py:51` | `ScreenshotNoteSession.finish` | `transcribe_audio_file` |
| D | `core/speech/azure_fast_transcribe.py:232` | `_transcribe` | `_send` |
| D | `core/speech/azure_fast_transcribe.py:292` | `transcribe_fast` | `_transcribe` |
| D | `core/speech/azure_fast_transcribe.py:313` | `transcribe_mai` | `_transcribe` |
| D | `core/speech/azure_fast_transcribe.py:328` | `mai_text` | `_transcribe` |
| B | `core/speech/chapter_titles.py:116` | `propose_chapter_titles._default_transcribe` | `transcribe_audio_file` |
| B | `core/speech/chapter_titles.py:130` | `propose_chapter_titles` | `transcriber` |
| D | `core/speech/cloud_transcribers.py:286` | `transcribe_rest` | `mai_text` |
| B | `core/speech/dictation/controller.py:438` | `DictationController._finish` | `self._services.transcribe` |
| B | `core/speech/providers/fasterwhisper.py:255` | `FasterWhisperProvider.transcribe_file` | `model.transcribe` |
| B | `core/speech/providers/moonshine_tiny.py:89` | `_dictation_transcribe` | `transcribe` |
| B | `core/speech/providers/moonshine_tiny.py:216` | `MoonshineTinyProvider.transcribe_file` | `self._transcriber` |
| A | `core/speech/providers/sherpa_shared.py:96` | `_run_file` | `FileTranscriber` |
| B | `core/speech/providers/sherpa_shared.py:349` | `SherpaSharedProvider.transcribe_file` | `self._run_file` |
| B | `core/speech/providers/vosk.py:297` | `VoskProvider.transcribe_file` | `_recognize` |
| B | `core/speech/providers/vosk.py:348` | `_recognize` | `recognizer.AcceptWaveform` |
| B | `core/speech/providers/whispercpp.py:447` | `WhisperCppProvider.transcribe_file` | `_run_cancellable` |
| D | `core/speech/quillin_providers.py:206` | `OpenAiWhisperProvider.transcribe_file` | `transcribe_file` |
| D | `core/speech/quillin_providers.py:233` | `RestCloudProvider.transcribe_file` | `transcribe_rest` |
| B | `core/speech/transcribe.py:134` | `transcribe_audio_file` | `provider.transcribe_file` |
| B | `core/watch_transcribe.py:162` | `WhispererTranscribeAction._resolve_transcriber._default` | `transcribe_audio_file` |
| B | `core/watch_transcribe.py:205` | `WhispererTranscribeAction.run` | `transcriber` |
| C | `core/watch_transcribe.py:302` | `CloudTranscribeAction.run` | `transcribe_file` |
| A | `core/windows_dictation/chunked_offline.py:143` | `ChunkedOffline._hear` | `self._recognizer.decode_stream` |
| A | `core/windows_dictation/cloud/openai_provider.py:168` | `OpenAIProvider.phrase` | `openai_transcribe.transcribe_phrase` |
| A | `core/windows_dictation/cloud/recognizer.py:154` | `CloudDictationRecognizer._prepare_engine` | `self._provider.live` |
| A | `core/windows_dictation/cloud/recognizer.py:173` | `CloudDictationRecognizer._transcribe_healing` | `self._provider.phrase` |
| A | `core/windows_dictation/cloud/ws_base.py:152` | `SocketSession.open` | `self._send` |
| A | `core/windows_dictation/cloud/ws_base.py:173` | `SocketSession._flush` | `self._send` |
| A | `core/windows_dictation/cloud/ws_base.py:185` | `SocketSession.commit` | `self._send` |
| A | `core/windows_dictation/cloud/ws_base.py:240` | `SocketSession._keep_alive` | `self._send` |
| A | `core/windows_dictation/file_transcribe.py:251` | `local_engine` | `transcribe` |
| A | `core/windows_dictation/file_transcribe.py:271` | `openai_engine.recognise` | `transcribe_phrase` |
| A | `core/windows_dictation/file_transcribe.py:444` | `FileTranscriber._run.flush_unit` | `recognise` |
| A | `core/windows_dictation/file_transcribe.py:466` | `FileTranscriber._run.take` | `recognise` |
| A | `core/windows_dictation/local_recognizer.py:281` | `transcribe` | `recognizer.decode_stream` |
| A | `core/windows_dictation/local_recognizer.py:368` | `record_and_hear` | `transcribe` |
| A | `core/windows_dictation/model_loader.py:134` | `PhraseModeOnline.decode_stream` | `self._recognizer.decode_stream` |
| A | `core/windows_dictation/model_loader.py:184` | `StreamingSession.accept` | `self._recognizer.decode_stream` |
| A | `core/windows_dictation/model_loader.py:201` | `StreamingSession.finish` | `self._recognizer.decode_stream` |
| A | `core/windows_dictation/openai_recognizer.py:160` | `OpenAIDictationRecognizer._transcribe_healing` | `transcribe_phrase` |
| A | `core/windows_dictation/openai_transcribe.py:320` | `LiveTranscription.open` | `self._send` |
| A | `core/windows_dictation/openai_transcribe.py:340` | `LiveTranscription.append` | `self._send` |
| A | `core/windows_dictation/openai_transcribe.py:347` | `LiveTranscription.commit` | `self._send` |
| A | `core/windows_dictation/openai_transcribe.py:357` | `LiveTranscription.clear` | `self._send` |
| A | `core/windows_dictation/recognizer_worker.py:289` | `WorkerMixin._transcribe_healing` | `lr.transcribe` |
| A | `core/windows_dictation/recognizer_worker.py:293` | `WorkerMixin._transcribe_healing` | `lr.transcribe` |
| A | `core/windows_dictation/recognizer_worker.py:307` | `WorkerMixin.second_opinion.run` | `lr.transcribe` |
| A | `core/windows_dictation/speed_check.py:159` | `_time_tiny` | `recognizer.decode_stream` |
| A | `core/windows_dictation/streaming.py:82` | `NemotronLive._accept` | `self._recognizer.decode_stream` |
| B | `core/wordpress/listen_engines.py:84` | `_transcribe` | `transcribe_audio_file` |
| C | `ui/ai_transcribe_dialog.py:192` | `AITranscribeDialog._on_ok` | `self._on_transcribe` |
| B | `ui/assistant_panel.py:488` | `AskQuillChatDialog._toggle_voice_question.worker` | `self._voice.stop_and_transcribe` |
| B | `ui/audio_studio/captions_command.py:67` | `_generate_captions_with_models._work` | `provider.transcribe_file` |
| B | `ui/audio_studio/chapter_workbench.py:801` | `ChapterWorkbenchDialog._on_propose_ai_titles.work` | `propose_chapter_titles` |
| B | `ui/dictation_transcription.py:148` | `start_transcription._run` | `provider.transcribe_file` |
| C | `ui/main_frame.py:10833` | `MainFrame._ai_open_transcribe_dialog._on_transcribe._run` | `diarize_file` |
| C | `ui/main_frame.py:10838` | `MainFrame._ai_open_transcribe_dialog._on_transcribe._run` | `translate_file` |
| C | `ui/main_frame.py:10842` | `MainFrame._ai_open_transcribe_dialog._on_transcribe._run` | `transcribe_file` |
| B | `ui/main_frame_speech.py:268` | `SpeechCommandsMixin._transcribe_audio_offline_with_models._run` | `provider.transcribe_file` |
| B | `ui/main_frame_speech.py:342` | `SpeechCommandsMixin._generate_captions_with_models._work` | `provider.transcribe_file` |
| B | `ui/main_frame_speech_models.py:114` | `SpeechModelsMixin._transcribe_recording` | `provider.transcribe_file` |
| B | `ui/main_frame_speech_voice.py:79` | `VoiceInteractionMixin._stop_and_insert_dictation._work` | `self._transcribe_recording` |
| B | `ui/main_frame_speech_voice.py:184` | `VoiceInteractionMixin._stop_and_dispatch_voice_command._work` | `self._transcribe_recording` |
| B | `ui/main_frame_speech_voice.py:434` | `VoiceInteractionMixin._conv_finish_capture._work` | `self._transcribe_recording` |
| B | `ui/main_frame_speech_voice.py:645` | `VoiceInteractionMixin._wake_transcribe._work` | `self._transcribe_recording` |
| B | `ui/main_frame_speech_voice.py:663` | `VoiceInteractionMixin._wake_finish_window` | `self._wake_transcribe` |
| B | `ui/main_frame_speech_voice.py:671` | `VoiceInteractionMixin._wake_finish_command` | `self._wake_transcribe` |
| B | `ui/media/listen_mixin.py:134` | `MediaListenMixin._stop_listening._work` | `services.stop_and_transcribe` |
| B | `ui/media/recap_actions.py:76` | `_make_transcriber.transcribe` | `transcribe_audio_file` |
| B | `ui/podcasts/chapter_cues.py:129` | `_transcribe_cues` | `provider.transcribe_file` |
| B | `ui/podcasts/chapter_cues.py:234` | `_cue_source._get` | `_transcribe_cues` |
| B | `ui/podcasts/chapter_list_actions.py:135` | `make_transcript.work` | `ca.transcribe_chapter` |
| A | `ui/transcribe_first_minute.py:129` | `FirstMinute.press.work` | `FileTranscriber` |
| A | `ui/transcription_queue_runtime.py:355` | `_start_next.work` | `FileTranscriber` |
| B | `ui/voice_services.py:109` | `VoiceServices.stop_and_transcribe` | `provider.transcribe_file` |
| B | `ui/wordpress_listen_commands.py:123` | `WordPressListenCommands._choose_and_transcribe.work` | `engines.transcribe` |
| B | `ui/wordpress_listen_pages.py:497` | `WordPressListenPages.post_episode.transcribe` | `engines.transcribe` |
