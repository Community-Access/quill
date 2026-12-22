# Quill Converter + Auphonic Integration -- MVP Product Requirements

**Status:** MVP built 2026-10-15, post-MVP backlog built 2026-10-17, both
unreleased; see section 13, As built, and section 14, The backlog  
**Date:** October 5, 2026  
**Scope:** Optional, multi-file audio post-production through the user's own
Auphonic account

## 1. Product summary

Add a small, explicit Auphonic workflow to Quill Converter. A user selects
local audio files and chooses whether to process them as separate productions
(one per file) or as one multitrack production (one file per track, in queue
order). The user chooses the account's default settings or a saved preset,
reviews one confirmation for the whole submission, and lets Auphonic process
the files. Quill Converter reports progress and saves the resulting audio
file or files locally without changing the sources.

This is an opt-in online service, separate from the existing local Convert
workflow. Local conversion remains the default and continues to work without an
account or network connection. Nothing is uploaded by opening the app, checking
an account, selecting a preset, or adding a file to the queue.

The first release intentionally exposes the Auphonic service's existing
account presets rather than inventing a new processing interface. Named QUILL
recipes, custom signal-processing controls, and content-generation features
are future work.

## 2. Repository context and implementation direction

- The released Converter is a local-first app with an explicit requirement that
  conversion does not upload media. Its existing behavior and packaging are
  described in [the Converter product requirements](../../standalone/converter/docs/prd.md).
- QUILL already has a wx-free Auphonic simple-API client in
  [`quill/core/publish/auphonic.py`](../../quill/core/publish/auphonic.py).
  It supports account and preset lookup, a single-file upload, production
  status polling, and result downloads.
- The Audio Studio's Publish dialog already provides a user-entered Auphonic
  API token, account/preset lookup, an upload confirmation, background
  progress, cancellation, and result downloads in
  [`quill/ui/audio_studio/publish_dialog.py`](../../quill/ui/audio_studio/publish_dialog.py).
- The API token is stored in Windows Credential Manager using the existing
  `CREDENTIAL_TARGET`; it is not a QUILL setting. The Converter integration
  should reuse this credential and client rather than add a second token store,
  duplicate HTTP implementation, SDK, OAuth flow, or OAuth broker.
- The Auphonic call site is already documented in the network-egress inventory.
  Any new or moved call site must remain covered by that audit.
- The existing client currently starts a production with one uploaded file.
  Multitrack mode requires extending that same service client and verifying
  Auphonic's supported multitrack API contract; it must not be approximated by
  submitting the tracks as separate jobs.
- The Simple API also exposes a limited set of processing options directly,
  including adaptive filtering, leveling, loudness normalization, noise
  reduction, and automatic cutters. The JSON API supports explicit output-file
  configuration and multitrack algorithms. The MVP should expose only a small
  plain-language subset of these capabilities.

This proposal is a scoped exception to the released Converter's
no-media-upload requirement, not a change to the existing conversion behavior.
Until this feature is implemented and released, the shipped app remains exactly
as currently specified: local conversion only.

## 3. Users and problem

The target user has one or more audio recordings that would benefit from
Auphonic post-production and wants to submit them without navigating a
visually complex web workflow. The user may rely on a keyboard and screen
reader and needs to know exactly what will be sent, which account, preset, and
basic processing choices will be used, how each job is progressing, and where
results were saved.

## 4. Goals

1. Offer a straightforward, accessible path from selected queued audio files
   to either separate Auphonic productions or one multitrack production.
2. Reuse the user's own Auphonic account, saved credentials, and saved presets.
3. Make every media upload an informed, explicit user action.
4. Keep processing and downloads off the UI thread, cancellable where the
   service permits, and understandable by screen reader.
5. Save results as new local files; never replace, modify, or delete the source.
6. Keep the first implementation narrow enough to build on the current client.

## 5. MVP scope

### 5.1 Entry point and input

- Add a keyboard-reachable **Process with Auphonic...** command to the
  Converter, available from the selected queue items and an appropriate menu
  or command-search surface.
- Accept one or more queued, existing audio files when no other Converter task
  is running. Reject video files and files containing video streams, even if
  they also contain audio. Use the existing media probe and audio format
  knowledge where possible.
- If a selection contains unsupported or ineligible files, skip those entries
  and identify them before confirmation; process the eligible audio files.
  Block submission if no eligible files remain.
- Let the user choose one of two modes:
  - **Separate productions:** create one production per eligible input file,
    using the same selected preset for every file in the batch.
  - **One multitrack production:** make each eligible file one track. Track
    names default to the filenames, and track order follows the Converter
    queue. Use one preset for the multitrack production.
- Multitrack mode requires the minimum number and types of tracks accepted by
  Auphonic. Validate these constraints before upload and explain any
  ineligible selection.
- In multitrack mode, default the production title and result-folder name to
  the first eligible track's filename; allow the user to edit the title before
  submission.
- Finalize the accepted input-format list against Auphonic's current API
  behavior during implementation. Unsupported, unreadable, or zero-length
  inputs must fail before upload with a speakable explanation.
- Do not accept folders, playlists, URLs, or video/multitrack source projects
  in this first release. Multitrack mode means multiple ordinary audio files
  submitted as separate tracks.

### 5.2 Account and preset

- Use the existing Auphonic API-token credential. If it is not available,
  provide a secure password-style token entry with a link or plain-language
  direction to obtain the token from Auphonic.
- Allow the user to check the account and load its saved presets without
  uploading media.
- Offer the account's default preset and the user's saved presets. A separate
  production batch uses one preset for all its jobs; multitrack mode has its
  own single preset choice. Show the account name and available credits when
  returned by the API; do not imply that QUILL can estimate the final charge
  unless Auphonic supplies a reliable estimate.
- Reuse the existing Windows Credential Manager target. Never write the token
  into `converter.json`, another settings file, a log, a report, or a
  diagnostics bundle. Follow the existing credential-save behavior and make
  any decision to remember a newly entered token clear to the user.
- Preset/account errors must be visible and actionable. Do not silently use a
  default preset after a failed lookup.

### 5.3 Basic processing and output

- Keep the default workflow small and plain-language: preset, a compact
  **Basic processing** group, and one output-format choice. Do not display
  raw API fields, LUFS values, or DSP terminology on the main surface.
- Offer two processing modes:
  - **Use preset settings** (default): use the selected Auphonic preset as-is.
  - **Quick cleanup**: enable Auphonic adaptive filtering, adaptive leveling,
    and loudness normalization using Auphonic's service defaults.
- In Quick cleanup, provide an optional **Reduce background noise** switch,
  off by default. Use automatic noise reduction; do not expose reduction
  amounts or individual denoising algorithms in the MVP. Explain that it may
  change quiet background sounds.
- Allow one output-format choice per production: **Use preset outputs**
  (default) or one verified format. Initial candidates are MP3, WAV, FLAC,
  AAC, and Opus; finalize the list against Auphonic and the result downloader.
  Multiple custom formats, bitrate, sample rate, and multitrack stem export
  are out of scope for the first implementation.
- When a format is selected, request it explicitly through Auphonic's
  production API. For multitrack, download the final mixdown only.
- For separate-file productions, pass through source title, basic available
  tags, and chapter marks where the input reader and Auphonic API support
  them. Do not add metadata or chapter-editing controls to the basic surface.
  In multitrack mode, use the editable production title and do not combine
  chapter marks or other metadata from separate tracks.
- Keep processing mode, noise-reduction choice, output format, and metadata
  behavior clear in the batch confirmation. Any override of the selected
  preset must be stated plainly.

### 5.4 Confirmation and upload

- Show one accessible confirmation for the entire submission naming:
  - Auphonic as the external service;
  - the eligible files and any skipped files;
  - whether this will create separate productions or one multitrack production;
  - the selected account preset(s) or account default;
  - the processing mode, optional noise reduction, and output format(s);
  - for multitrack, track names/order and the production title;
  - that the media will be uploaded and processed using the user's Auphonic
    account and credits;
  - the destination folder for downloaded results.
- Canceling this confirmation makes no upload request for any selected file.
- Do not upload the file as part of account checks or preset loading.
- Use HTTPS with normal certificate verification, bounded timeouts, and the
  existing Auphonic client. No credentials or media content may be written to
  logs.
- Auphonic processing is unavailable in Safe Mode.

### 5.5 Progress, cancellation, and failures

- Run account calls, upload, status polling, and downloads on the existing
  background-task infrastructure; all widget changes return to the UI thread.
- Run separate productions sequentially, one at a time; do not submit the
  whole batch concurrently.
- Show and announce the current filename or production, overall batch progress,
  upload progress, Auphonic processing, result download, per-item outcome,
  final summary, cancellation, and failure. Keep progress available in the
  Converter status surface while the window is minimized.
- Poll production status at a polite interval with an overall timeout. A
  failure for one separate production must be recorded and reported, then the
  batch continues with the remaining files. Report a service-reported failure
  as a failure, not as an empty successful result.
- Stopping during upload aborts the current upload when possible and prevents
  later files from being submitted. For any production already accepted by
  Auphonic, stop local polling/download and explain that the remote production
  may continue. Keep its minimal job record so the user can resume it later.
- A timeout or network failure must identify the phase that failed and tell
  the user whether the upload or remote production may already have started.
  Do not offer a blind retry that could create a duplicate production.
- Keep the UI responsive throughout. Do not block shutdown without an explicit
  user-facing choice.

### 5.6 Results and local files

- Save returned audio results under the Converter's selected output directory;
  when none is set, use its normal default destination. For separate jobs, put
  each file's results in its own source-named subfolder. For multitrack, use a
  folder named after the editable production title.
- Never overwrite an existing file, the source, or files outside the chosen
  output location. Validate returned filenames and download destinations
  before writing. Use safe, collision-resistant names and clean up incomplete
  downloads after cancellation or failure.
- The MVP downloads supported audio result files only. If the service returns
  other artifact types, leave them out and say how many were not downloaded;
  do not imply that transcripts, captions, or reports were saved.
- On success, announce the number and location of files and offer to open the
  output folder using the Converter's existing behavior. The final batch
  summary lists each input's outcome and any skipped items.
- Persist only the minimum local state required to resume accepted productions
  after Converter exits. Store the Auphonic production ID, mode, input display
  names/track order, preset label, output location, and enough batch state to
  report outcomes. Do not persist credentials or media contents. Use the
  repository's atomic-write and recovery conventions.
- On the next launch, show pending Auphonic work and offer an explicit
  **Resume** action. Do not contact Auphonic automatically at startup.
- Remove a pending record after its result has been downloaded and reported,
  or after the user explicitly dismisses it. Do not build a full completed-job
  history in the MVP.

## 6. Accessibility and interaction requirements

- Every new control has an explicit accessible name and useful F1 help.
- All functions, including account setup, preset selection, confirmation,
  progress, cancellation, and result review, are usable by keyboard.
- Every menu item follows Converter's menu-accelerator policy: show a working,
  non-conflicting keyboard route, and make the route discoverable in Keyboard
  Shortcuts and command search.
- Modal surfaces use the Converter host's accessible dialog contract, with
  explicit affirmative/cancel actions, Escape behavior, deterministic focus,
  and focus return.
- Announce action outcomes and meaningful background state changes only; do
  not repeat control names, focus announcements, or other information the
  screen reader already supplies.
- Show long status and error details in a reviewable text surface rather than
  relying only on transient speech or visual progress.

## 7. Privacy, security, and network policy

- Local conversion remains local. Auphonic is a distinct, optional network
  operation initiated by an explicit command and confirmed for each
  batch or multitrack production.
- Disclose that the selected media is sent to Auphonic, is processed under the
  user's Auphonic account, and is subject to Auphonic's own handling and
  retention terms. QUILL must not promise deletion or retention behavior it
  cannot control.
- Do not contact Auphonic automatically at startup, on queue insertion, or
  while a dialog opens. An account check is a separate, user-initiated request
  and must never upload media.
- Pending jobs discovered at startup are displayed without network access.
  Polling or downloading resumes only after the user chooses **Resume**.
- Use the existing credential store and reviewed network client. Never include
  the API token, authorization header, media bytes, or sensitive file content
  in logs or support diagnostics.
- Restrict result URLs and filenames to the expected HTTPS/API response
  contract; reject unsafe schemes, unexpected hosts, path traversal, and
  writes outside the output directory.
- Keep the existing three network paths and privacy statements accurate by
  updating the Converter requirements, network-egress audit, Safe Mode tests,
  and user-facing disclosure when implementation begins.
- No telemetry, QUILL-hosted proxy, QUILL-paid processing, or third-party
  account creation is part of this feature.

## 8. Explicit non-goals for the MVP

- OAuth, browser sign-in, client secrets, or a QUILL OAuth broker.
- Advanced processing controls such as custom LUFS/true-peak targets,
  denoising strength/method, reverb or breath reduction, speech isolation,
  per-track algorithm settings, and preview-before-upload.
- Automatic silence, filler, cough, or music cutting; these can remove or
  alter source content and need a separate accessible review design.
- Transcription, captions, translation, diarization, generated chapters,
  show notes, audiograms, publishing, and QUILL Cast workflows.
- Video input/processing, URL input, folder recursion, multitrack stem export,
  and multiple custom output formats per production.
- Completed-production history, webhooks, or notifications after the app has
  closed. Minimal active-job persistence and explicit resume are in scope.
- A new HTTP dependency, generalized online-services framework, or changes to
  the local FFmpeg conversion engine.

These capabilities may be considered after the MVP is shipped and evaluated;
they are not implied by acceptance of this PRD.

## 9. Acceptance criteria

1. Multiple eligible audio files can be submitted either as sequential
    one-production-per-file jobs with one shared preset, or as one multitrack
    production with filename-based track names and queue order. The account
    default and saved presets are available.
2. Account and preset checks work without uploading a media file.
3. One confirmation covers all eligible files, skipped files, mode, preset,
    and destination; canceling it produces no upload request.
4. The existing token is reused across the Audio Studio and Converter, and a
   new token is never written to Converter settings or logs.
5. Separate productions run sequentially; a failed file does not prevent
    remaining eligible files from processing, and the final report identifies
    every success, failure, and skipped file.
6. Upload, remote processing, and download run without freezing the UI and
    expose accessible per-job and overall progress and outcomes.
7. Stopping prevents unsubmitted files from starting and clearly explains that
    an accepted Auphonic production may continue remotely.
8. Accepted jobs survive app restart as minimal local records. Startup does not
    contact Auphonic; choosing **Resume** does. Successful resume downloads the
    result and clears the pending record.
9. Successful jobs save only supported audio result files to their designated
    output folders, never overwrite existing files, and leave the sources
    unchanged.
10. Failed, timed-out, malformed, or cancelled operations are reported as
     such; incomplete output files are not presented as successful results.
11. Ineligible selected files are skipped and identified before confirmation;
     no upload proceeds if there are no eligible files or the multitrack
     selection is invalid.
12. Users can retain the selected preset's processing or choose Quick cleanup;
     the optional noise-reduction switch is off by default. A verified output
     format can override the preset outputs, and the confirmation describes
     those choices.
13. Separate-file productions pass through available basic source metadata
     and chapter marks where supported; multitrack productions do not merge
     metadata from their tracks.
14. The feature is unavailable in Safe Mode, and no Auphonic request occurs
     without the corresponding explicit user action.
15. Keyboard-only and screen-reader acceptance covers account setup, both
     modes, queue-order track review, preset choice, batch confirmation,
     upload, waiting, stop, restart/resume, error, success, and opening the
     result folder.
16. Tests cover single-file and multitrack client workflows, basic processing
     and output selection, metadata/chapter pass-through, batch sequencing and
     continue-on-failure, egress/audit registration, token and job-state
     persistence boundaries, confirmation-before-upload, safe result paths,
     explicit resume, and Converter UI behavior without live credentials.

## 10. Success measures

- A first-time user can complete either a separate-file batch or a multitrack
  production, choose basic processing and output options, and save results
  without using Auphonic's web interface or a mouse.
- A returning user can reuse the saved credential and preset choice without
  re-entering a token.
- In usability testing, participants can tell before upload which file,
  account, preset, and credit source will be used, and after processing where
  the results were saved.
- No network call is made by local conversion or by merely opening/checking
  the Auphonic UI.

Do not add product telemetry to measure these outcomes.

## 11. Delivery sequence

1. **Contract and safety:** verify Auphonic's separate-file and multitrack API
   behavior, basic algorithm overrides, supported output formats, metadata
   and chapter pass-through, track limits, result metadata, polling,
   cancellation, restart behavior, and download URLs; update the egress
   inventory and define safe result-file handling.
2. **Account and selection:** reuse the existing credential, account check,
   saved-preset list, queue-order track model, and audio eligibility rules.
3. **Production lifecycle:** implement one batch confirmation, basic
   processing/output choices, sequential separate jobs, multitrack
   submission, continue-on-failure reporting, metadata/chapter pass-through,
   minimal atomic job persistence, explicit resume, result downloads, and
   accessible progress/errors.
4. **Release readiness:** update the Converter's product requirements,
   user guide, help text, Safe Mode, persistence, and network tests, plus
   packaging/release notes; verify manually with NVDA or JAWS and a real
   Auphonic test account.

Do not begin later-phase features until these acceptance criteria pass and the
MVP has been evaluated.

## 12. References

- [Initial Auphonic integration proposal](quill-auphonic-integration-proposal.md)
- [Current Quill Converter product requirements](../../standalone/converter/docs/prd.md)
- [Existing Auphonic API client](../../quill/core/publish/auphonic.py)
- [Existing Audio Studio Auphonic workflow](../../quill/ui/audio_studio/publish_dialog.py)
- [Auphonic Simple API](https://auphonic.com/help/api/simple_api.html)
- [Auphonic JSON API production details](https://auphonic.com/help/api/details.html)
- [Auphonic multitrack API](https://auphonic.com/help/api/multitrack.html)

## 13. As built (2026-10-15)

The four steps of section 11, as they landed (Jeff's todo P2 #29). Everything
below is unreleased until a Converter build ships it.

### Step 1, contract and safety: done, with one deviation

- **One flow for both modes.** The simple API cannot choose an output format
  or hold tracks, so the Converter uses the JSON API for every production:
  `POST /api/productions.json` (settings, nothing charged), a streamed
  multipart `POST /api/production/{uuid}/upload.json` per file (field
  `input_file`, or the track id in a multitrack production), then
  `POST /api/production/{uuid}/start.json`. These are new functions in the
  shared client (`create_production`, `upload_input`, `start_created`), not a
  fork; the Audio Studio keeps the simple API. Every request still goes
  through `_request`, the one egress site already in `network_egress_audit`,
  whose rationale now names the Converter.
- **Formats.** Output: `mp3`, `aac`, `opus`, `flac`, `wav` (Auphonic's names).
  Input: MP3, WAV, FLAC, Ogg, Opus, M4A, M4B, AAC, AIFF; everything else in
  the queue is skipped with a reason before the confirmation.
- **Results.** Only sound formats (`mp3`, `mp3-vbr`, `vorbis`, `opus`, `aac`,
  `flac`, `alac`, `wav`, `wav-24bit`, or those endings) whose download URL is
  HTTPS on `auphonic.com` or a subdomain; the rest are counted and named as
  not downloaded. The client's tonight-added stream-to-`.part`,
  never-overwrite and bare-file-name download is reused unchanged.
- **Cancellation.** Auphonic documents no stop endpoint, so a started
  production is never stopped remotely; Stop ends local waiting and says the
  production continues. A production stopped mid-upload was created but never
  started (no credits used); the message says it may be listed, unstarted.
- **Deviation:** the contract was verified against Auphonic's published API
  pages (simple API, JSON API details, multitrack), not against a live
  account; the tests use fakes and no network. The production-status
  strings Auphonic returns are spoken as given.
- **Tested by** `tests/unit/core/test_auphonic_converter_core.py`: the three
  calls' URLs, methods, JSON and multipart bodies against a fake `urlopen`;
  the track field name; an unsafe production id refused before any request;
  cancel mid-upload; the result filter (format, ending, host, scheme).

### Step 2, account and selection: done

- The token is the family's one credential-store entry, `CREDENTIAL_TARGET`
  (`quill:publish:auphonic`), read and written exactly as the Audio Studio
  does; a **Remember the token on this computer** checkbox (on) makes saving a
  newly entered token an explicit choice, and it is saved only after the
  confirmation. Never in `converter.json`, logs or reports.
- **Check Account and Load Presets** is one background request pair
  (`user.json`, `presets.json`) that uploads nothing; a failure is shown and
  spoken and leaves the preset list alone (no silent default). Credits are
  shown as Auphonic reports them, in hours; no cost estimate is offered.
- The account default plus saved presets; the last preset choice (uuid and
  name) is remembered in `converter.json` and offered before a check.
- Eligibility runs off the UI thread with ffprobe: a moving-picture stream
  makes a file ineligible, a cover image does not; folders, missing, empty
  and unreadable files are skipped with reasons. Track order is queue order;
  track names are file names, made unique and header-safe.
- **Tested by** the plan tests (eligibility reasons, multitrack minimum and
  title, track names) and `tests/unit/apps/test_converter_auphonic.py` (token
  read and written under the shared target; an unremembered token used and not
  stored; the account check filling presets; a failed check changing nothing;
  a check without a token asking for one; ffprobe-based inspection).

### Step 3, production lifecycle: done

- One window (**Process with Auphonic**, Ctrl+Shift+A): files, mode, title,
  token, account check, preset, Use the preset's settings or Quick cleanup
  (`filtering`, `leveler`, `normloudness`; `denoise` off unless chosen;
  multitrack puts filtering and denoise per track and leveler and loudness on
  the master), and one output format or the preset's outputs. Review refuses,
  in words, choices that cannot be sent. One read-only confirmation (**Send
  to Auphonic?**) names everything section 5.4 lists; Cancel makes no request.
- Separate productions run strictly in sequence; a failure is recorded and the
  batch continues. Separate productions pass title, artist, album and chapter
  marks from ffprobe; a multitrack production passes only its title.
- After `start` succeeds, the minimal record (id, mode, title, input names,
  preset label, output folder, time) is written atomically to
  `<data>/converter/auphonic_pending.json` (schema 1, `versioned` in
  `persistence_audit`) before waiting. It is removed when the result is
  saved, or when Auphonic reports an error. Stop, three consecutive failed
  polls, a four-hour timeout, a cancelled or failed download all keep it.
  A `start` whose outcome is unknown is reported as such and never retried.
- **Auphonic Work Waiting** (Ctrl+Alt+A) reads that file without the network;
  Resume contacts Auphonic; Dismiss forgets one locally. At launch the
  Converter says, once, that work is waiting, from the file alone.
- Progress uses the Converter's own job surface: the bar, the status line and
  tray tooltip (upload percent, Auphonic's status, download percent, "n of
  m"), the existing 25/50/75 percent announcements, the per-file outcome
  spoken only in a batch of more than one, one summary at the end, and the
  whole story in the Conversion Report (Ctrl+R), including the confirmation
  that was agreed to. Progress callbacks are throttled so a block-by-block
  upload cannot flood the UI thread. Stop is Ctrl+Enter, as for every job.
- Results go to a folder per source (separate) or per title (multitrack)
  under the output folder, never overwriting; Open Output Folder When Done is
  honoured; Ctrl+Shift+F opens the result folder.
- **Tested by** the run tests against a fake client (sequence and order;
  continue-on-failure; stop during upload starting nothing more; stop while
  waiting keeping a record that a later Resume completes and clears; a
  service failure; a result with no sound file; lost polling; the timeout; a
  failed download; an ambiguous start; multitrack uploads into one
  production; progress never flooded) and the app tests (Safe Mode, busy,
  empty queue, cancel at either window sends nothing, the confirmed run, the
  multitrack run, skipped files, resume, the launch notice, every control's
  F1 text, the confirmation and waiting windows).

### Step 4, release readiness: partly done

- Done: the Converter's user guide (a new Chapter 7), changelog and PRD;
  F1 purposes for the three new windows and inline help on every control
  (GATE-CONVERTER-HELP now scans the new dialog module); Safe Mode refusal;
  persistence and egress audits; the keyboard reference in the guide.
- **Not done, needs Jeff:** manual verification with NVDA or JAWS and a real
  Auphonic test account (no account or network was used tonight), and a
  Converter release build. Until then the shipped Converter is unchanged.

## 14. The backlog, as built (2026-10-17)

Section 11 said not to begin later-phase work until the MVP was evaluated;
Jeff asked for the backlog to be built ahead of that evaluation, against
recorded fakes, so it is ready for the same live check. Three items were
named directly -- Production History, the account view, and metadata with
cover art -- and then section 8's later work in its own order, as far as it
can be built without a live account. Everything here is unreleased.

### Production History (section 8, "completed-production history")

- **Convert > Auphonic Production History...** (Ctrl+Alt+H;
  `quill/apps/converter_auphonic_history.py`,
  `quill/ui/converter_auphonic_history_dialog.py`, wx-free
  `quill/core/publish/auphonic_history.py`). Every production the Converter
  starts is recorded in `<data>/converter/auphonic_history.json` (schema 1,
  `versioned` in `persistence_audit`, at most 200 entries, newest first)
  when Auphonic starts it, and its outcome (saved with file paths, failed,
  still at Auphonic) when it ends. A start whose outcome is unknown is
  recorded as failed with the words that say it may have started, so
  Refresh can settle it. Never the token or the media.
- Opening reads the file only. **Refresh from Auphonic** is one
  `GET /api/productions.json?limit=50`; known productions take Auphonic's
  status (3 done, not fetched; 2 failed; anything else processing), and
  unknown ones are added with a results folder named after their title
  under the output folder. Saved files and outcomes are never dropped.
- **Download Again** (the default button) runs the Resume path on the
  entry -- poll, then download -- as an ordinary Converter job; files are
  numbered, never overwritten; the history records the new files.
  **Open Folder** opens the results folder locally; **Remove from List**
  forgets the entry here only. Deleting a production at Auphonic is not
  offered (destructive, remote, and nobody asked for it).

### The account view (sections 5.2 and 8)

- **Convert > Auphonic Account...** (Ctrl+Alt+Shift+A;
  `quill/core/publish/auphonic_account.py`). Sign-in state is whether the
  family credential (`quill:publish:auphonic`) holds a token -- read
  locally. **Check Account** is `GET /api/user.json`: username, email,
  `credits`, and when present `onetime_credits`, `recurring_credits`,
  `recharge_recurring_credits` and `recharge_date`, from which the plan is
  said in words ("A recurring plan: 9 hours each month, next added on
  ..."; "one-time credits only"; or that Auphonic did not say). **Sign In**
  checks a typed token with the same call and stores it only on success;
  **Sign Out** deletes the credential after a Yes/No question. No cost
  estimate is offered (section 5.2).

### Metadata and cover art (section 5.3's deferred controls)

- **Tags, Cover and Chapter Marks** (a button in Process with Auphonic):
  typed artist and album replace each source's tags (`metadata.artist`,
  `metadata.album`) in both modes -- typed values are not tags merged from
  tracks, so section 5.3's multitrack rule still holds; a JPEG or PNG cover
  up to 10 MB, uploaded into each production as multipart field `image`
  after its sound (a track named "image" becomes "image track" so the field
  cannot collide); chapter marks typed `H:MM:SS Title`, one production
  only, replacing the source's (an empty edited list sends none).

### Section 8's later work, in its order

1. **OAuth or browser sign-in: not built.** It needs a registered Auphonic
   OAuth client and a decision about holding a client secret in a desktop
   app (section 8 also rules out a QUILL broker). Token sign-in is in the
   account view. Needs Jeff.
2. **Advanced processing: built in part.** A third Processing choice,
   **Custom processing**, set in **More Options**: `loudnesstarget` (-14,
   -16, -18, -19, -20, -23, -24 LUFS), `maxpeak` (-1, -2, -3 dBTP),
   `leveler`, `filtering`, `denoise` with `denoiseamount` (0 automatic, 6,
   12, 18, 100) and `denoisemethod` (`static`, `dynamic`,
   `speech_isolation`). A multitrack production levels and normalizes the
   master and filters and denoises each track. Not built: per-track
   settings (a per-track editor needs its own accessible design), reverb and
   breath reduction (their API fields could not be confirmed from the
   published pages), and preview before upload (Auphonic offers no preview).
3. **Automatic cutting (silence, filler, cough, music): not built.**
   Section 8 requires a separate accessible review design for anything that
   removes content; that is a product decision, not a missing account.
4. **Transcription and captions: built; the rest not.** **Make captions and
   a transcript** sends `speech_recognition: {"type": "auphonic",
   "language": ...}` (seven languages) and asks for `subtitle`/`srt` and
   `transcript`/`txt` outputs; the result filter now keeps `subtitle` and
   `transcript` files ending .srt, .vtt, .txt or .html, still only from
   https://auphonic.com. Translation, diarization, generated chapters, show
   notes, audiograms, publishing and Cast workflows are not built: each is
   either a separate product surface or a Cast feature.
5. **Formats: a second output format built.** **Also save as** adds one more
   `output_files` entry. Because a production's `output_files` replaces the
   preset's, a second format or a transcript needs an output format chosen;
   Review refuses otherwise, in words. Video input and output were not built
   here (the path was sound only by design); they were added on 2026-12-21,
   see "Video input (2026-12-21)" at the end. Not built: URL input,
   folder recursion (the queue already expands folders), and multitrack stem
   export.
6. **Webhooks or notifications after the app has closed: not built.** They
   need a server to receive them, which section 8 rules out.

### Tested by

`tests/unit/core/test_auphonic_backlog_core.py` (custom-processing JSON and
words, value lists enforced, chapter parsing, cover limits, extras problems,
bodies with typed tags, chapters, custom processing, second format and
transcript, the confirmation lines, reserved track names, `user.json` and
`productions.json` against a recorded fake `urlopen` -- GET, bearer token,
no body -- plan words, the caption/transcript filter, the history's
round trip, damage, cap, merge and Download Again record, the cover uploaded
as `image` and not counted as a track, an ambiguous start recorded, and no
HTTP in the new modules) and `tests/unit/apps/test_converter_auphonic_backlog.py`
(Safe Mode; opening the history contacts nobody; Download Again as a job
that never overwrites; no token or a busy app; Refresh off the UI thread;
Sign Out removes only the family credential; the history, account, tags and
more-options windows built in memory, including Sign In storing nothing on a
refusal, Sign Out asking first, bad covers and chapter lines refused in
words, and F1 text on every new control).

### Needs Jeff's live check

With NVDA or JAWS and a real Auphonic account (the manual checks are listed,
not yet checked, in `docs/qa/screen-reader-checks-2026-10.md`):

- `user.json`'s credit and plan fields, and that the plan sentence is right
  for a free account and a recurring one.
- `productions.json?limit=50`: the list shape, `creation_time`, and that
  Refresh's statuses match the website.
- The cover upload: field `image` on `upload.json`, and the cover in the
  downloaded MP3/M4A.
- Custom processing's field names and values (`loudnesstarget`, `maxpeak`,
  `denoiseamount`, `denoisemethod` including `speech_isolation`), and that a
  production with them starts rather than failing validation.
- Speech recognition's request shape (`type: auphonic`) and that the
  `subtitle`/`srt` and `transcript`/`txt` outputs arrive and download.
- Download Again on a production a week old (Auphonic's retention).

### Reverb, breath, chapters and show notes (2026-11-26)

Field names checked against Auphonic's published API on 2026-11-26
(`auphonic.com/help/api/details.html` and `/api/info/algorithms.json`), not
guessed:

- **Reverb reduction:** `deverbamount` in dB, with `denoisemethod` `static`,
  `dynamic` or `speech_isolation`. `0` (full) is Auphonic's default with those
  methods, so the default choice sends nothing.
- **Breath reduction:** `debreathamount` in dB (`-1`, off, is the default),
  with `dynamic` or `speech_isolation`.
- **Generated chapters and show notes:** `"shownotes": true` in
  `speech_recognition`, for paying accounts. The results are the production's
  `chapters` (also written into the files' metadata) and
  `shownotes.summaries.{long,brief,subtitle}` and `shownotes.tags`. A `chaps`
  output (`chapters.txt`) is requested, and the show notes are saved as
  `<title> show notes.txt`.
- **A correction to Custom processing:** `denoiseamount` `0` is "Auto" only
  for the classic method. With `static`, `dynamic` and `speech_isolation` it is
  full strength, so the choice is relabelled "Auphonic's default".

Still in the live check (below): a production with each of these.

### Ported to main (2026-11-07)

The paused branch was ported onto current main as one change, with three
fixes it did not have:

- A failed credential save or delete is never reported as success.
  `save_token` returns `False` when `save_generic_credential` raises, and
  `forget_token` returns `False` when the delete raises or a token can still
  be read back afterwards. The account window then says the token was not
  stored, or not removed, and whether you are signed in.
- Slow answers never land over newer state. The account window numbers each
  request, and Sign Out bumps the number, so a sign-in answer arriving after
  Sign Out cannot store its token. Refresh from Auphonic reads on the worker
  but merges and writes on the UI thread, only for the newest refresh.
- The `_request` egress entry names every new request. The branch had also
  renamed an unrelated egress key by mistake; that was not ported.

The windows also gained DPI-safe sizes, labels created before their
controls, and Enter, a double-click or Delete in the history list.

### Video input (2026-12-21)

The owner's decision, from the Accessible Auphonic comparison (#2200): Quill
Converter processes the **full video**, as that program does for one file and
for a batch. This replaces the first release's rule above ("Reject video files
and files containing video streams").

- A video file (MP4, M4V, MOV, MKV, WebM or AVI, or any accepted file in which
  ffprobe finds a moving picture) is eligible for a **separate** production and
  is uploaded whole through the same `upload.json` request, streamed in blocks.
  A multitrack production still takes sound files only, as Accessible Auphonic's
  guide says; Review refuses a video track in words.
- **Output format** gains "Video, with the processed sound" when a video is
  queued. It sends `{"format": "video"}` and nothing else: no ending, bit rate
  or other video setting is guessed. A sound format returns sound only, and the
  preset's own outputs return whatever the preset makes.
- The one confirmation, whose default button is Cancel, says that the video
  itself is uploaded, each video's size and least credit (ffprobe's length,
  never under three minutes), what comes back, and that Auphonic's terms decide
  how long the video is kept.
- A file over 8 GB is refused before any request, and again just before a
  production is created. The number is Quill Converter's own.
- Pending work and Production History record whether a production was a video,
  so a resumed one saves its video result; a sound production keeps leaving a
  video result out, as before.
- Code: `quill/core/publish/auphonic_video.py`. No new egress site; the
  `_request` entry's text names the video upload.

Unverified against a live account, and to be added to the live check: that
`upload.json` takes a video in `input_file`; the accepted video endings; the
`video` output format name and how a finished production lists a video result;
and any upload limit of Auphonic's own.

### Compression, voice filtering method, formats and bitrate (2026-12-21)

Rows 27, 32, 35, 36 and N5 of the Accessible Auphonic comparison (#2200).

- **Presets and Audition** gains two fields a single file or a batch can take
  over from the preset, as a multitrack track already could: **Compression
  method** (`compressor`: auto, soft, medium, hard; "Turn it off" sends `off`)
  and **Voice filtering method** (`filtermethod`: hipfilter, autoeq, bwe,
  studiovoice; no off of its own). Left as the preset's, nothing is sent. A
  multitrack production puts both on every track.
- Choosing **Studio Voice (beta)** opens **Use Studio Voice (Beta)?**, the
  shared consent window: read-only words in the focused box, default Cancel.
  It names beta status and that the production uses the account's credit. It
  names **no price**, because none could be confirmed, and says so.
- **Output format** offers seven rows: MP3; AAC in an M4A file; AAC in an MP4
  file; Opus; FLAC; WAV, 16-bit; WAV, 24-bit. **Output bitrate** offers rates
  for MP3, AAC and Opus with "Use the format's default" first, which sends no
  `bitrate`. The bitrate belongs to the first format only and is remembered
  with it (`auphonic_bitrate`); it is not saved in a preset.
- Code: `quill/core/publish/auphonic_outputs.py` (formats, bitrate, one
  `output_files` entry), `quill/core/publish/auphonic_fields.py` (the two
  fields and the Studio Voice words), `quill/ui/converter_auphonic_output.py`
  and `quill/ui/converter_auphonic_studio_voice.py`. No new egress site.

Unverified against a live account, sent only when the person chose them, and to
be added to the live check: `compressor` and `filtermethod` on a single
production (both are read from Auphonic's algorithm list and the multitrack
page, per track); that `off` is the compressor's off value; the `wav-24bit`
format name; that `{"format": "aac", "ending": "mp4"}` returns AAC in an MP4
file; that plain `wav` is 16-bit; the `bitrate` key, its text form (`"96"`) and
every offered rate; and what Auphonic charges for Studio Voice.
