# Transcription handoff: finish transcription, the window-ID leak and QUILL Cast 2.0.0

Written 15 December 2026 (late night) by Claude, handing off because the
weekly Claude usage is nearly spent. Everything you need is in this repository: this file, the plan in
`docs/design/transcription-plan.md`, `CLAUDE.md`, and the issues. This replaces the earlier brief; rounds 1
and 2 (#4451 to #4463 and #4466) are all done, landed and closed.

## The driver

**#4450** is the driver: https://github.com/Community-Access/quill/issues/4450.
Every piece of remaining work is a sub-issue of it. Work from the parent and its
sub-issues; close each sub-issue when its work is on main and CI is green;
close #4450 when all of them are closed.

**Done means:** every sub-issue closed, main green on PR CI, Accessibility CI,
Security CI, Docs artifacts and github-pages, and a signed QUILL Cast 2.0.0
build in `C:\demo\Cast`. **Nothing is uploaded, released, tagged or put in a
feed.** Jeff says publish.

## State of main

- `origin/main` is **`e3a9b2a5e`**, last known fully green.
- Local `C:\QUILL` is 12 commits behind it. Run `git pull` first. The local
  working tree has Jeff's own untracked notes at the root (`*.md`, `*.json`);
  leave them alone and never commit them.

## Open sub-issues, in landing order

| # | Work | Where it starts |
|---|---|---|
| #4469 | Progress window and status cells (phase 2). **Lands first**: it owns the stage wiring and `open_progress_window` | branch `wip/progress-window` |
| #4470 | Notifications, told once (phase 2). Lands after Progress, pointed at it | `wip/notifications` |
| #4471 | Speaker finding on (phase 1) | `wip/speaker-finding` |
| #4464, #4465 | Chapter finding and titles without AI, measured | `wip/chapters-4464-4465` |
| #4472 | Cast menus reorganised (section 9, approved). **Needed for Cast 2.0.0** | `wip/cast-menus` |
| #4473 | Set Up Cloud Transcription: Gemini, OpenAI, Microsoft wired in; Azure cap 250 MB | `wip/cloud-transcription-setup` |
| #4474 | Transcript reader keys in QUILL and Lite | `wip/reader-keys` (3 core files only) |
| #4467 | QUILL Lite spell-check language | `wip/lite-spell-language-4467` |
| #4468 | **Out of window IDs** (Jeff saw it closing Weather; likely shared) | nothing yet: measure first, see below |
| #4475 | Phase 3 hosts: Cast Transcript commands, dialog options, older commands folded in, chapters in every app | not started |
| #4476 | Shared transcription service and phase 7 consolidation | not started; map in `docs/design/transcription-entry-points.md` |
| #4477 | All CI green after every landing; closes last | n/a |
| #4479 | Quill Converter 1.0.0 signed demo build, Auphonic (beta) switch tested | any time |
| #4480 | **Every open issue and PR to zero, across all apps**: verify each (many listed problems may be fixed or never real), fix, test, document per app. Start the umbrellas with #3842 (69 review findings, roster in #4370) | whenever the transcription pieces are blocked, and after them; closes last but for #4477 and #4478 |
| #4478 | QUILL Cast 2.0.0 signed build in `C:\demo\Cast`. **Transcription ships in 2.0.0** (Jeff: a must); the current demo build is stale | **last**: after #4464 to #4476 land and main is green |

#4468, #4467 and #4474 touch different files and can land whenever ready.

### About the `wip/` branches

They are snapshots of Claude's agent worktrees, pushed to origin tonight. The
**last commit on each titled "WIP ... snapshot for Codex handoff" was never
tested**; earlier commits on the branch were. Branches with no such commit
(`wip/speaker-finding`, `wip/cloud-transcription-setup`) were already clean.
Each issue lists the review findings (B = blocker, S = should-fix, N = nit)
still to confirm. If a finding list is too thin to act on, run a fresh
accessibility review of that screen rather than guessing.
`wip/player-up-next-PARKED` is for later: QUILL Player (`player.md`, its Up
Next first) comes only after #4480 reaches zero; see #4480.

The worktrees are still on disk under `C:\QUILL\.claude\worktrees\agent-<id>`,
but the branches are the source of truth now.

### #4468, the window-ID leak: what is and is not known

The agent that was measuring this left no code. The theory was that
`quill/ui/app_shell.py:290` `_keep_menu_ids` only ever appends to
`self._menu_id_refs`, so every dynamic-menu rebuild pins more IDs until the
per-process pool (about 32,000) runs out. That is true of the code, but
**Weather builds its menu bar only once** (`quill/apps/weather.py:103`), so it
does not by itself explain Weather. Other candidates are listed in the issue
(the tray popup at `weather.py:327`, the `home_*` rows under
`quill/ui/weather/`, and any `wx.ID_ANY` window or timer created per refresh
and never destroyed). **Measure before fixing**, fix in shared code, keep the
"About opens at random" fix (the reason pinning exists), and add a bounded-ID
test.

## How to land (what has worked)

1. Rebase the branch onto `origin/main`.
2. In a worktree, set `PYTHONPATH` to the worktree; otherwise Python imports
   `C:\QUILL`.
3. Checks: `ruff check .`, `ruff format --check .`, `mypy quill\core quill\io`
   (0 errors), `python -m quill.tools.platform_report` (all pass), focused
   pytest, then `tests/unit/test_parallel_grouping.py`,
   `tests/unit/test_wx_test_hygiene.py`, the global-hotkey tests and the site
   docs sync check (`sync_site_docs --check`).
4. Generated files: regenerate with the tool's `--write`, never by hand
   (keyboard reference, F1 reference, surface reachability, settings
   vocabulary, Lite command coverage, dialog inventory).
5. Push straight to main (branch protection is bypassed on purpose).
6. Watch CI until **PR CI itself** completes; the first runs listed are
   skipped helpers. A parallel-run failure is re-run serially before it is
   believed.
7. Comment on the issue with the landing commit and what was verified, then
   close it.

Gotchas:
- Mixed line endings per file (`core.autocrlf=false`): preserve each file's
  existing endings or a small edit becomes a whole-file diff. Never run a
  line-ending script over `.epub` files.
- Docs: each `.md` user guide has rendered `.html` and `.epub` siblings and a
  copy under `docs/site/docs/`. Render with pandoc and the template
  `docs/pandoc/quill-accessible.html5`; revert files whose only change is the
  pandoc generator line.
- `CLAUDE.md` in the repo root has every gate and invariant. Read it.
- Every new screen gets an accessibility review (keyboard, screen-reader
  names, F1 help, access keys, announce once) before landing.
- No venvs: system Python only. Local speech engines must never need torch.

## Testing: what "done and tested" means for every sub-issue

Passing gates is necessary, not sufficient. Before closing any sub-issue:

1. **Behavioural tests, not shape tests.** A test calls the handler and checks
   what the person gets (the text, the focus, the spoken line, the file). Use
   the `wx_session_app` fixture and `wx_call_after` from `tests/wx_session.py`;
   reach commands behind a modal with `lite_dialogs` / `fake_wx_dialog`
   (`tests/unit/apps/conftest.py`), which answer **cancel** by default: test
   both branches. Parametrize over lambdas, not handler names (see
   GATE-LITE-COVER in `CLAUDE.md`). Failure paths get tests too: no network,
   bad key, cancelled job, missing model, a file that is not audio.
2. **Real output, opened and checked.** A Word, HTML, SRT, VTT or Markdown
   transcript is written to disk and read back (`tests/docx_checks.py` for
   Word: title, language, author, headings in order, no empty paragraphs).
3. **The full suite, serially,** `pytest -q`, before closing #4469, #4470,
   #4473, #4475 and #4476, and before the Cast build (#4478). The parallel run
   is a fast path only.
4. **The real app, driven by UI Automation,** on this Windows desktop, for
   every new or changed window:
   `$env:QUILL_UIA_TESTS = "1"; pytest -m uia tests/uia -q` and
   `$env:QUILL_RUN_LIVE_UI = "1"; pytest tests/ui_live -q`. Add a UIA test for
   each new window, following `tests/uia/test_dialog_accessibility.py` and
   `tests/uia/a11y_scan.py`: every control has a name and a role, Tab reaches
   every control in visual order, Escape closes, focus lands somewhere sensible
   on open and returns where it was on close.
5. **An accessibility review of every screen,** written into the issue as a
   checklist, item by item, against `docs/design/family-interaction-contracts.md`
   and the `CLAUDE.md` invariants:
   - every control labelled; Tab order matches the visual order;
   - F1 answers, with inline `SetHelpText` at the construction site;
   - no duplicate access keys (GATE-14); OK, Cancel and Close carry none;
   - Close bound with `dialog_contract.bind_close_button`; every modal goes
     through `_show_modal_dialog`;
   - every menu item shows its key; no key claimed twice;
   - **focus is never lost**: disabling the focused button, rebuilding a status
     bar or a list, or closing a window must leave focus on a real control
     (the #4470 blockers B1 and B2 are this kind of bug);
   - speak only what the screen reader does not already say (GATE-13); what is
     spoken is also brailled (GATE-BRAILLE); a result is told **once**;
   - nothing is announced on a timer while the person is typing;
   - sizes go through `FromDIP` (GATE-DPI); readable at 200 percent;
   - QUILL Lite is never ahead of QUILL: a command added to one is reachable
     in the other in the same change.
6. **Self-review the diff before pushing**, as a reviewer who did not write it:
   look for a swallowed exception, a widget touched off the UI thread (always
   `wx.CallAfter`), an unbounded list, a network call without consent and an
   egress-audit row, a key stored in JSON, and docs that teach a key nothing
   binds.
7. **Docs in the same change:** the user guide, release notes, F1 help and the
   keyboard reference (regenerated), each rendered to `.html` and `.epub` and
   synced to `docs/site/docs/`.

**If you are running in a cloud sandbox rather than on Jeff's Windows
desktop,** the UI Automation runs (item 4), the signed build and the install
check below cannot happen there. Do everything else, then say in the issue
exactly which of those steps are still owed, and leave the issue open for a
local run. Never mark a step done that did not run.

### Cast 2.0.0 acceptance (#4478)

After the signed build: install it on this machine from `C:\demo\Cast`, launch
the installed copy, and walk it by keyboard only: subscribe to a feed, play
and seek, transcribe a short episode with Find speakers on, watch it in the
Progress window, open the transcript, walk every top-level menu (every item
shows its key), press F1 in the main window and in two dialogs, and close with
Alt+F4 while playing (it must close: never `ShowModal` from inside
`EVT_CLOSE`). Uninstall, then install over it once. Record what was checked in
#4478.

## What finishing this does and does not guarantee

If every sub-issue is closed this way, the code is on main, green on all five
workflows, covered by behavioural and UI Automation tests, reviewed against the
accessibility contract and documented, and Cast 2.0.0 is built and signed.
That is **ready for Jeff's sign-off**, not shipped. Three things only Jeff can
do:

- **A real screen-reader pass** with NVDA and JAWS on each new screen. Codex
  cannot hear what a reader says. For every new or changed screen, add the
  checks to `docs/qa/screen-reader-checks-2026-12.md` (create it, following
  `docs/qa/screen-reader-checks-2026-10.md`), so Jeff has one list to work
  through.
- **Live cloud checks with real keys** (Gemini, OpenAI, Microsoft), with
  prices and GA status re-confirmed.
- **The word "publish".**

## QUILL Cast 2.0.0 (#4478)

Build with `standalone/cast/scripts/build_release.ps1 -Sign`, with
`QUILL_SIGN_REQUIRED=1` so an unsigned build fails instead of passing quietly.
Signing uses Azure Trusted Signing (runbook `docs/code-signing.md`). Jeff's
`az login` is already active on this machine (checked 15 December, 21:33);
confirm with `az account get-access-token --resource https://codesigning.azure.net`. Check every `.exe`, `.dll` and `Setup.exe` with
`Get-AuthenticodeSignature`. Copy the installer and portable to
`C:\demo\Cast`. Only if that check fails, stop and say so in the issue; Jeff will log in. Release notes: no "Unreleased" sections, everything
goes under 2.0.0.

## Reference

- The plan of record, with every phase, decision (T1 to T15, all approved by
  Jeff on 15 December) and research appendices A to D:
  `docs/design/transcription-plan.md`. Section numbers cited in issues
  ("section 9", "appendix C.3") are that file's.
- Where everything stood on 15 December, in full: "Where we are" below.
- Things only Jeff can do (not Codex's): before 18 December, read aloud with
  Gemini 3.8 Flash and the Kore voice and one AI Voice export to WAV; redeploy
  the AI gateway for its search model; a live Microsoft transcription check
  with a real key before any release.
- Open decision for Jeff, not to be acted on: rename QUILL Transcribe to
  QUILL Dictate after phase 7.

## Where we are: Jeff's status file as of 15 December 2026, late night

Copied whole from Jeff's own status file so nothing is lost. Where it
disagrees with the issues above, the issues win.

### Release status: Cast, Capture, Transcribe and Converter (15 December 2026, afternoon)

Checked against main at 0ed5a6931 on the afternoon of 15 December. CI on main
is green: Accessibility CI and Security CI passed on d5d962558, and PR CI is
running on the newest commit. Quill Weather 3.1.1 went to Stable and the
website on 15 December and is off this list. Nothing else is published until
you say publish.

| App | Version in code | Last published | Code | Docs | Demo build in `C:\demo` |
|---|---|---|---|---|---|
| QUILL Cast | 2.0.0 | never as a GitHub release (only the `podcast-v1` audio) | Transcription still landing | Current to 15 Dec | **Stale**: built 12:12 on 15 Dec, before #4438 and all transcription; #4478 rebuilds it last |
| QUILL Capture | 0.1.0 (development preview) | never | Done | Current | Current |
| QUILL Transcribe | 1.0.0 | never | Done | Current | Current |
| Quill Converter | 1.0.0 | never | Done: Auphonic is behind a beta switch (bc5da1270) | Current | **Out of date**: rebuild to include the Auphonic switch |

#### Where we left off (15 December 2026, late night): read this first to resume
**Handed to Codex (15 December, late night):** every in-flight piece below is now a pushed `wip/` branch and a sub-issue of #4450 (#4464, #4465, #4467 to #4478, including the window-ID leak #4468 and the signed Cast 2.0.0 build #4478). The brief is this file.


**Main is `e3a9b2a5e` and fully green**: PR CI, Accessibility CI, Security CI, Docs artifacts and github-pages all pass. Nothing is published, and nothing waits on a release.

**Landed tonight:**
- `0131f1619`: CI fixes for the retired models.
- `e3a9b2a5e`: Codex round 2.
  - #4457 to #4463 and #4466 are reviewed, commented and closed.
  - Three of them carry review fixes: caption cards with no end time, previous-section, and entry-point citations.
  - Parent #4450 **stays open** as the driver.
  - Codex's #4464 and #4465 (chapters) were taken over by Claude and are still in flight; see below.
- **Filed:** #4467, QUILL Lite has no spell-check language, so its new rich Word files say US English.

**In flight.** (Since this was written, each is a pushed `wip/` branch and an issue; see the table at the top of this file. The worktree ids below match the old local worktrees.)

| Piece | Worktree id | Head | State and next step |
|---|---|---|---|
| Speaker finding: a "Find speakers" check box, pyannote 3.0 and TitaNet, 42 MB | a92ff521470337c46 | 31ba3933a (3 ahead) | Review: **B1**, the "Finding speakers" stage is never shown; it is being wired in the Progress branch below. Fixes S1 to S10 and N1, N3, N5 were sent to the agent; they may be partly in. **Next:** confirm S1 (ten readers), S2 (the honest three-voice wording) and S4 to S9 are committed, then rebase and land. |
| Notifications when a transcription finishes | a8059d60962b61976 | fe9b6c71b (2 ahead) | Review blockers B1 (focus jumps when the focused button is disabled) and B2 (status-bar rebuild destroys the focused cell), plus S1 to S9. The rule is **told once**: spoken and brailled in the app, or a Windows notification when you are elsewhere, never both. The head commit's title "Always speak" is the old rule, so check the fix commits came after it. Route every failure and download notice through one `_open_job_progress`; once Progress lands, point that at `open_progress_window`. |
| Progress window and status cells | a1da598b438ec62b2 | 8c018e0ee (1 ahead) | Review blockers B1 to B4 (B3: the Transcribe field is rewritten under the caret; B4: F1 not wired) and S1 to S13. Also: persist `find_speakers` in `file_queue`, and pass `stage=` from `transcription_queue_runtime.py` so "Finding speakers in {name}" reaches the status bar and Progress, announced once and quietly. |
| Cast menus (R-MENUS, section 9) | a1c070822fffd1c47 | 846047cb8 (3 ahead) | All 62 platform gates pass. Accessibility review: no blocker. Should-fixes S1 to S10 and nits N1 to N4 were sent to the agent: Show notes gets Alt+N, Find drops its letter, the guide's "Stop is Alt+T" corrected, "Where did it go?" rows for the three main-window keys, letters for Restore, Follow ACB, Preferences, Get FFmpeg and Product Requirements, Podcasts Advanced grouping. **Next:** check those are in, then land. |
| Chapters #4464 and #4465 | a8b3eeffad4202bbe | 7c8e49e47 (1 ahead) | Finished, waiting on its own test run; no report yet. **Next:** read the report, check against the chapter measurement, land, then comment on and close #4464 and #4465. |
| Set Up Cloud Transcription (phases 5 and 6) | a4e3d8e5d595e5b8e | d384687e2 (3 ahead) | Waiting on its own test run; no report yet. **Needs an accessibility review before landing.** |
| Transcript reader keys (phase 3) | a115e3177d73ab42d | not started committing | Being built from appendix C.3, in QUILL and Lite together. Its report says which rows Cast's Transcript menu should gain. Accessibility review before landing. |
| #4467: QUILL Lite spell-check language | a3d122374a0090288 | not started committing | Being built. Accessibility review of its Preferences control before landing. |
| "Out of window IDs" (Jeff saw it closing Weather) | a0f00e32bd3c518a0 | not started committing | Likely shared cause: `quill/ui/app_shell.py:290` `_keep_menu_ids` only ever appends `NewIdRef`s, so every menu rebuild pins more IDs until the per-process pool (about 32,000) runs out. That hits every app; tray apps that run for days show it first. Being measured, then fixed in shared code with a bounded-ID test and a gate. Keep the old "About opens at random" fix intact. |

**Landing recipe** (what has worked):
- Rebase onto `origin/main`.
- Run the checks with `PYTHONPATH` set to the worktree. A worktree otherwise imports `C:\QUILL`.
- Check `ruff`, `mypy quill\core quill\io` (0 errors), `platform_report` (all), focused pytest, then `test_parallel_grouping`, `test_wx_test_hygiene` and `sync_site_docs --check`.
- Push straight to main.
- Watch CI until **PR CI** itself completes: the first runs listed are skipped helpers, so don't stop there.
- Re-run parallel failures serially before believing them.
- Never run the line-ending script over `.epub` files.
- Re-render docs with pandoc 3.12.1 and `docs/pandoc/quill-accessible.html5`.

**Landing order:** Progress first (it owns the stage wiring and `open_progress_window`), then notifications (pointed at it), speaker finding, chapters, Cast menus, cloud setup, reader keys, #4467 and the window-ID fix. Any of the last four can go earlier if they're ready first; they touch different files.

**Not started:**
1. Phase 3 rest: Cast's Transcript commands and where results go; the Transcribe a Recording dialog options; QUILL's three older transcribe commands folded in; Transcribe saving Word by default; chapter finding in every app.
2. The shared transcription service over stack A.
3. Phase 7: one entry path per app. Codex's map is `docs/design/transcription-entry-points.md`.

Each screen gets an accessibility review before landing. Trim this file only once a feature's docs are complete.

**Open decision for Jeff:** rename QUILL Transcribe to **QUILL Dictate**? Its main job is system-wide dictation; transcribing recordings is shared by every app.
- Claude recommends renaming, keeping the internal id `transcribe` so settings and updates carry over. Not a second app.
- Do it after phase 7, so the docs are written once.

**Jeff's own checks:**
- **Before 18 December:** Gemini read-aloud with Gemini 3.8 Flash and the Kore voice, plus one AI Voice export to WAV.
- **Optional:** a gpt-6-luna chat and an OpenAI picture.
- The AI gateway needs a redeploy for its search model.
- The Microsoft cloud engine needs a live check with a real key before any release.

**Phonon** (asked tonight): on main since 2 November (#1747). It ships with QUILL and is picked in the voice browser for Read Aloud and Studio narration. It is in no published installer yet.

#### Transcription work: in progress (started 15 December 2026, afternoon)

The plan is the "Transcription plan" section further down; its executive summary is the last thing in this file. **Landed on main on 15 December 2026 (30cf2ebb9), docs complete:** the retired models removed (and saved choices moved); Word and HTML files fixed; Cast transcripts keep their speakers and the WordPress transcript; the model catalogue (Parakeet Ultra in; Whisper medium, large-v3 and Parakeet v3 no longer offered, explained in the QUILL, Lite and Transcribe guides); phrase start and end times; the shared transcript model with Markdown and text output. The table below is what is still in flight.

**CI on main is green** (0131f1619, 15 December 2026, night): PR CI, Accessibility CI and Security CI pass. The fix brought five stale tests in line with the retired models, classified the chapter-measurement stores, and added beautifulsoup4 to the dev extra.

| Piece | Phase | State |
|---|---|---|
| Other soon-retired models: Gemini read-aloud (shuts down 18 December), OpenAI chat to gpt-6-luna (lowest thinking effort, room to answer, never a silent empty reply), OpenAI read-aloud removed (no successor on its endpoint), OpenAI pictures to gpt-image-2.6-flare, Gemini pictures, the AI gateway's search model | 0 | **On main (3f1c2f3ea), docs done.** Gemini read-aloud now uses Google's Interactions API, the only one documented for the 3.8 voices. **Jeff, before 18 December:** read a short passage aloud with Gemini 3.8 Flash and the Kore voice, and try one AI Voice export to WAV. The gateway's search model change needs a redeploy, and its per-search cost allowance should be checked before web search is turned on |
| Cast's menus reorganised (section 9, approved by Jeff) | 4 | Being built |
| Progress window, now the window for **all activity** (transcriptions and model downloads): opens when work starts, **Minimize to Status Bar**, the status-bar cell reshows it; status-bar cells in five apps; a key that speaks all activity | 2 | **Built** (one Progress window per app, status cells, Say Progress on Ctrl+Shift+PageDown, Pro&gress on Ctrl+Shift+PageUp, model downloads with Stop and Retry; 62 of 62 gates). In accessibility review. Not yet: Pause, Cast's menu rows, the other model downloaders |
| Notifications for transcriptions **and model downloads**: toasts, quiet hours, Cast opening notices, Lite's Notifications row | 2 | **Built; accessibility review asked for fixes (in progress).** Two blockers: the result was told twice when you are in another program (spoken and as a Windows notification, which screen readers also read), and QUILL read Cast's switches when podcasts were on. Rule now: the result is told **once**, spoken in the app or as a Windows notification when you are elsewhere (spoken if the notification can't show). Plus nine smaller fixes (failure says what to do next and opens on the failed job, Quiet Hours respected, no interrupting, plain labels, a Lite access key). Then: failures open the Progress window once it lands; Cast and Radio open a window for failed jobs; Activity keeps download history across sessions |
| Speaker finder switched on, with its two models catalogued | 1 | Next, after the catalogue piece lands |
| Google Gemini Transcribe 1 engine (core: the call, 14-minute pieces with speakers, matching speakers across pieces, retries, consent text) | 5 | **On main (3f1c2f3ea)**; was: Built (47 tests, no network); joins the next batch to main. Still to do: register `gemini` as a file-transcription kind and dispatch to it, with Set Up Cloud Transcription. Re-check price, rate limits and the REST name of the background flag before release |
| Cohere Transcribe 2.0 Nano | — | **Removed from the plan (Jeff, 15 December 2026).** It cannot run on any released sherpa-onnx, so it fails and cannot be recovered now. Whisper turbo covers Chinese, Japanese, Korean, Vietnamese and Arabic |
| Chapter finding, measured: 27 episodes from 9 podcasts that publish their own chapters (460 breaks), scored by breaks within 30 s | 3 | **On main (3f1c2f3ea).** Codex wires the gains in (#4464, #4465). Today's finder is weak: F1 20.1 at 30 s, below equal slices (27.9). **Kept:** depth-ordered thinning (+2.8) and the pause clue on it (+6.4). **Dropped for now:** signposts (within noise, worse with pauses). **Not measured:** speakers (2 shows mark them) and silence (no audio) |
| Chapter finding for every app: Cast's engine fills `TranscriptDocument` sections in QUILL, Lite and Transcribe (one engine, not two); depth-ordered thinning and the pause clue (both measured as gains); speaker changes to be measured once speaker finding is on; signposts left out (no measured gain); better titles without AI from a section's distinctive words | 3 | Queued: starts when the measurement and speaker finding land |
| **Codex round 1 landed (1d0422440); round 2** (#4457 to #4466 under #4450): 8 done and in Claude's review; #4464 and #4465 (chapters) taken over by Claude on 15 December at Jeff's request. Round 1 was: GitHub issue #4450 with sub-issues #4451 to #4456 (tracked in this file); branch `codex/transcription` off `transcription-base`; Claude reviews and lands the best: Word and HTML output for transcripts; three small fixes (one-speaker SRT, rich-mode HTML and Word language); the 16 type-check errors in `quill/io/scanning/`; Microsoft Fast Transcription and MAI-Transcribe-2, code side only against mocks | 1, 6 | With Codex |
