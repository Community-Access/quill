# QUILL release work log

Updated 2026-12-12 UTC. Starting point on main was `8faee30`. This log supplements
[the master plan](https://github.com/Community-Access/quill/issues/2273) and
[the release program](https://github.com/Community-Access/quill/issues/2262).
GitHub issues remain the record of decisions and verified exits.

## P0 first, 2026-12-12

Follow [#4164, Phase 1](https://github.com/Community-Access/quill/issues/4164)
in this order. Parallel checks do not change the critical path.

1. **Update, installer, runtime and recovery** (#3964, #3850). Verify the real
   3.0.4 installed and portable editions, restart, isolation and rollback first.
   This is the release blocker. See the Windows checkpoints below.
2. **Library preservation** (#3843, #3844). Verify stale writes, failed reads,
   shared schedules, recording moves and backups.
3. **Network, privacy and secrets.** Review feed credentials and destinations,
   export safety and the announcement path before any release.
4. **Shared UI lifetime and blocking.** Check shutdown, delayed callbacks,
   stale responses and long operations.

Work on Cast and Radio takes priority, followed by Capture blockers, then
severe Weather and Scan regressions. Keep #4170 and general documentation
paused. The release plan still prefers Radio Beta before Cast. No publication.

## Windows upgrade checkpoints for #3964

[PR #4175](https://github.com/Community-Access/quill/pull/4175) uses read-only
permissions on disposable GitHub-hosted Windows 2022. The
[first run](https://github.com/Community-Access/quill/actions/runs/48922925533)
and the [expanded run](https://github.com/Community-Access/quill/actions/runs/48923099691)
were queued. Await actual results. Head 072c9eae includes the following checks.

- Verify all four public SHA-256 digests pinned in the test. Use the official
  3.0.4 and existing 3.0.5-dev.20261208.1 installer and portable packages.
  The Dev package predates the fixes. Repeat with a new candidate later.
- Seed separate profiles. Compare station identity, folder, nickname, station
  and global volume, close behavior, podcast subscription, manual polling and
  a 123-second resume point. Open actual Radio windows using the launchers.
- With a missing installer, expect the helper to report failure and restart
  the original app. Verify the old executable and profile before proceeding.
  A missing PowerShell process result must not turn into a successful update.
- Apply Dev with the checked-out update helper, then update the portable copy
  alongside the installation. Return each to 3.0.4. Check launcher identity,
  profiles after each restart, and preservation after uninstall.
- Separate evidence still needed for the old download UI, standard-account
  elevation behavior, automatic failed-start rollback, actual new candidate
  and hardware. The smoke test does not change a feed or upload artifacts.
  Linux passed the synthetic profile checks and rejected a non-hosted run.
  The broad helper run passed 141, skipped 12 and failed four Windows-specific
  assertions on paths, cmd.exe and platform asset choice. Require Windows CI.

## Verified checklist changes on main

Three previously unchecked [#3807](https://github.com/Community-Access/quill/issues/3807)
rows from [#3911](https://github.com/Community-Access/quill/commit/16448ab99dfd3286a2d225c8056e6b3e0c439759)
were checked on main 2ac3a636. Twenty remain open. No family issue closed.

| Row | Focused verification |
| --- | --- |
| Review Chapters, chapter_review_dialog.py 137 and 159–164 | Thirty selection callbacks emitted no duplicate announcement. |
| Save Transcript and Open in Editor, transcript_actions.py 166–244 | Empty and whitespace completions preserved existing content, skipped editor handoff and announced no text. |
| More Stations, search_paging.py 61–64 | Failure announced once with retry enabled. |

Fifteen pagination, refresh and date checks passed. The #3808 background
refresh row from [#4107](https://github.com/Community-Access/quill/commit/c36065e07c6dc3498fa7f8489c6e00b00818471e)
was already checked. It covers reloading before save after a fetch.
[#4110](https://github.com/Community-Access/quill/commit/4495fd11fe67139afc595eee22da5133ec3362f2)
changed Inbox sorting. A valid RFC 2822 date still returned no timestamp from
the age check in inbox.py, so #3859 row #3240 stays open. Queue #3526 and
unheard #3177 await #4167. Closed child references do not count again.

## P0 risk matrix

Jeff deferred code signing, certificate work and hands-on screen reader
sessions. Use unsigned test packages for upgrade and rollback validation
where available. This does not authorize a public build, release or feed change.

| User risk | Reproduction or evidence | Fix and checks | Still required |
| --- | --- | --- | --- |
| Radio Preferences or stale Cast save loses library edits | Change the schedule and save an older Cast window, also test a failed read | #4166, both save orders, error reporting and safe startup migration at e61eaa4 | Fresh CI, Windows upgrade and timing |
| Portable Radio loses profile data or routes a later station to the wrong device | Start with a partial file or interrupt a copy. Stop or change output mid-retry | #4168, ten reproduced failures, 72 passed including synthetic 3.0.4 backup and restore | Real installation and output devices |
| Cancelled alarm still plays, or alarms stop after a write error | Cancel while a watcher is preparing to play. Make a profile busy for one write | #4168 now checks the saved alarm while locked and retries transient failures. 48 focused tests passed | Test actual concurrent processes and audio |
| Listening history overwritten or spreadsheet export unsafe | Append to an unreadable log and export formula-like titles | #4167, 157 initial checks and 137 after adding Radio Stop, locked saves and clear failure paths | Verify the refreshed branch after #4169 |
| Move removes recordings before library save | Import two subfolders, block the second destination or fail the save | #4173, seven regressions before the fix. Verify saved path, digest and original before cleanup | Windows locks, network drives, concurrent changes and shutdown |
| Personal or application secret reaches announcements | Synthetic credentials in the Podcast Index command | #4173, two failures before the fix. Personal values only, report length only | Windows storage checks with disposable values |
| Studio handoff callback survives shutdown | Timer and ownership CI failures on main | #4169 includes stop, guard and typed values. All four workflows passed | Merged at 2ac3a636. Verify dependent branches |
| Upgrade breaks Radio launch or removes required runtime | Legacy shortcut and startup reference tests | #4174, 228 checks passed. Guard against malformed registrations, stale uninstall and missed Unicode or variable paths | Unsigned Inno and Radio launcher run pending. Full Windows upgrade, rollback and profiles remain open |
| Scan discards a marked page before OCR | Five synthetic cases lost through the reading command | #4172, full-resolution check, 143 passed, barcode and camera imports skipped | Windows version gate passed. Verify the rebuilt installer, scanner and real recognition |
| Weather report navigation misses the alert | Two failed command checks with a supplementary character | #4171, 106 focused checks passed, 3 Windows skips and 23 deselected | Native EDIT check. No hands-on reader claim |

## P0 follow-up on December 12, 2026

**Landed on main.** [#4169](https://github.com/Community-Access/quill/pull/4169)
merged as [2ac3a636](https://github.com/Community-Access/quill/commit/2ac3a636e1d7ba426bfeec76a6db239f9f696b04)
from tested head `d41becb56cdbcdb2e6e66560a59bb1154ccff747`, based on
`8faee30665896df271bc5a6fcd273f71e5e478e4`. PR CI, Security CI,
Accessibility CI and Windows Capture packaging all passed. No discussion,
review findings or unresolved threads appeared. Kelly Ford had been requested.
Jeff then authorized merging fully verified fixes with a formal approval still
pending. GitHub accepted the normal merge with the expected head specified.
The fetched main tree matched the tested tree exactly. No self-review.
The remaining Audio Sources features in #4163 are outside this P0 fix.

**Dependent verification.** Main was merged into the existing PR branches
using the actual common parent, preserving their individual changes. The
11-file incoming change matched the local Git merge tree for every branch.
New CI must be green on the current head before each merge. Earlier failures
and retries are retained below for diagnosis.

| PR | Refreshed head | What must pass |
| --- | --- | --- |
| [#4166](https://github.com/Community-Access/quill/pull/4166) | 980623ce | Shared edits and migration |
| [#4167](https://github.com/Community-Access/quill/pull/4167) | 2e8ca67f | History and exports, including prior Node timeouts |
| [#4173](https://github.com/Community-Access/quill/pull/4173) | e3329923 | Watched folder recovery, credential privacy and full tests |
| [#4168](https://github.com/Community-Access/quill/pull/4168) | cb9bb34c | Portable startup, device routing and wake-up timer |
| [#4174](https://github.com/Community-Access/quill/pull/4174) | 660d37c2 | Runtime references, Inno setup and launcher |
| [#4171](https://github.com/Community-Access/quill/pull/4171) | 407e5d70 | Alert placement on a native control |
| [#4172](https://github.com/Community-Access/quill/pull/4172) | c1801e0e | Blank-page detection and unsigned Windows package |

No issues closed in this pass. The last open rows of #3809 and #3813
require landed evidence from #4167 and #4173 respectively. Six underlying
issues (#2888, #3617, #3259, #3526, #3177 and #3266) were already closed
and remain represented by family checklists. Record the matching rows only
after each fix lands.

**Combined verification.** On main plus #4165 at b07b09d, #4166 at e61eaa4,
#4167 at 69453f7, #4168 at 687b8b9, #4169 at d41becb, #4171 at 04a23d8,
#4172 at 18dd65d, #4173 at fd7e90d and #4174 at e540727, the local Linux
run passed 2,235 tests in 80 seconds, skipped 59 and excluded one native
spin test. The test worktree excluded #4170. The results cover the six
Capture and Studio regressions, library and history saves, alarm and output
routing, portable recovery, installer contracts, alerts and page handling.
Individual GitHub branch checks and Windows hardware validation remain open.

- **Cast.** The [Windows rerun](https://github.com/Community-Access/quill/actions/runs/48918916275/job/150459855159)
  passed all five WordPress loopback cases on #4173. All five passed locally
  with Node 24.24.0. The shard still failed Capture persistence. On #4167
  [two Node word-count checks](https://github.com/Community-Access/quill/actions/runs/48919456437/job/150454715157)
  timed out. All 13 tests in that module passed locally. Keep the checks.
- **Radio.** A failed Windows wake test on #4173 prompted review. Its original
  timing failure remains unexplained. Separately reproduced two faults on
  #4168. A stale watcher could overwrite an alarm cancellation and start
  playback. A failed write could stop all future wake-ups. At 687b8b9 the
  watcher compares the file under lock before acting. The dialog warns if
  disabling a timer fails. Tests wait for observed events on a fixed clock.
- **Shared installer.** A surviving version marker could conceal a missing
  executable. At e540727 on #4174, a same-build reinstall repairs that file
  and an older sibling leaves a newer build intact. Uninstall ignores
  unfamiliar slots before constructing a path. Two checks failed before
  repair. The focused run passed 124, with 31 native skips. [Windows PR CI](https://github.com/Community-Access/quill/actions/runs/48922157176)
  initially queued the Inno fragment test. The current test exercises setup, a synthetic 3.0.4 layout and the built
  Radio launcher with a process recorder. It checks Stable, Beta, repair,
  return to Stable and two profile files. The actual 3.0.4 installer,
  real Radio UI, full rollback and concurrent uninstall still need testing.
- **Scan.** On #4172 the unsigned Dev package checks all apps with no release
  declared. A stale source still fails. A release must advance Scan.
  [The Windows version check passed](https://github.com/Community-Access/quill/actions/runs/48921115164/job/150460876831)
  with 1.0.1 build 1. The next failure was a missing truststore import
  in the host Python. At 18dd65d the verified FFmpeg download uses the
  pinned builder environment. All 25 local build checks passed.
  [Windows package run](https://github.com/Community-Access/quill/actions/runs/48921750161)
  must confirm installation, both launches and uninstall.

## Earlier integration runs

Local integration of #4166, #4167, #4168 and #4169 passed 1,645 tests, with
23 skips and one native spin test excluded. This includes the shared save
failure reporting contract and the six failing checks observed on #4167.
This combination exists only in a test worktree. No owner approval, merge,
issue closure, deployment or Windows upgrade is implied.

A second local run also included #4171 through #4174 and the updated #4167.
It passed 2,124 checks, skipped 41 and excluded one native spin test.
It predates the latest output routing and portable migration work in #4168.
The 76 checks specific to #4173 include a failed save, an interrupted batch,
a changed original, a damaged copy and masked credential handling. The Scan
package stopped at GATE-SIBVER. Source already matches a published version.
The gate is intact and the version and release channels are unchanged.

## Initial P0 verification before the first merge

Local integration against main `8faee30` combined the work log with these
review heads on 2026-12-12. The PR commits use the same trees as the local
branches. No changes were made to release channels. #4170 remains separate.

| Review | Head | Evidence |
| --- | --- | --- |
| [Library](https://github.com/Community-Access/quill/pull/4166) | e61eaa4 | An older Radio schedule must not undo a manual choice. Four migration failures reproduced before the change. 1,596 checks passed with two skips, then 12 shared-edit checks passed including a late migration. |
| [History](https://github.com/Community-Access/quill/pull/4167) | 69453f7 | Both apps serialize history changes. Stop preserves unreadable Radio data. When the lock stays busy a statistics entry can be missed. |
| [Radio setup and routing](https://github.com/Community-Access/quill/pull/4168) | 926a52d | The portable offer stages files and installs favorites last. An interrupted device retry cannot change the next station's preference. |
| [Capture and Studio](https://github.com/Community-Access/quill/pull/4169) | d41becb | The four workflows are green. Review was pending at this point. |
| [Weather](https://github.com/Community-Access/quill/pull/4171) | 04a23d8 | Correct Unicode offsets in Active Alerts. The plain EDIT change was already on main. |
| [Scan](https://github.com/Community-Access/quill/pull/4172) | cc98877 | Five examples now reach recognition. Dust can cause extra OCR. |
| [Cast safety](https://github.com/Community-Access/quill/pull/4173) | fd7e90d | Original removal waits for a saved local episode and matching content. Alt+R reports secret length. Concurrent filesystem changes at final removal still need review. |
| [Runtime](https://github.com/Community-Access/quill/pull/4174) | dd1d84c | Unregister requires proof of the last matching departure. A damaged reference map blocks cleanup. The uninstaller acts after the Python process returns. Test concurrent setup on Windows. |

- **Integrated checks.** 2,191 passed, 41 skipped and one native spin test
  excluded in 83 seconds on Linux. Another 110 focused checks passed for URL
  rules, private-feed credentials, transport, Radio Browser and iHeart fixtures.
  This does not establish third-party authorization or initial destination
  policy for all sources. No live service checks.
- **Large library.** A synthetic 20,001-episode library occupied 13,950,871
  bytes. The Radio interval write took 0.322 seconds, the Cast resave 0.562
  seconds and reopen 0.190 seconds. All episodes and the interval survived.
  These are individual local measurements, not Windows launch timings.
- **Migration.** Compared the published Radio 3.0.4 source at `73a20cb8` with
  main. The installer AppId stayed the same. The shared Python moved from
  3.13.15 to 3.14.8. The synthetic 3.0.4 profile retained station identity,
  folder, nickname, per-station and global volume, output device, close action
  and sort order through portable startup, save, reopen, backup and restore.
  The original profile stayed unchanged. The 13 [compiled Inno channel checks](https://github.com/Community-Access/quill/actions/runs/48916862684/job/150445902237)
  passed on #4169. That harness stops before installation. Real unsigned
  installed and portable upgrade, launch, rollback, profile comparison and
  uninstall are still open. Signing and manual reader sessions are deferred.
- **Landing.** Obtain required owner review for #4169 and confirm it lands
  before rechecking branches affected by its six baseline failures. Verify
  each PR head, required checks and review separately. See the follow-up above for Scan.
  No issue closure yet.

## Earlier work order and evidence

1. **Cast** under [the joint review](https://github.com/Community-Access/quill/issues/4164).
   Check shared library preservation, feed dates, scheduling, download destinations,
   private feed credentials, watched folders and exports. Test follow, refresh,
   download, play, resume and lineup transfer. Record results in
   [Cast 2.0](https://github.com/Community-Access/quill/issues/2250).
   Earshot sync remains Michael's follow-up outside the Beta gate.
2. **Radio** shares that library. Initial inspection found a non-strict load before
   writing the check interval in radio_preferences_load.py. Test unreadable data,
   interrupted writes and concurrent edits first. Then test Find Streams, tuning,
   device changes, recording stop and restart. Record upgrade evidence in
   [Radio 4.0](https://github.com/Community-Access/quill/issues/2249).
3. **Capture** under [Audio Sources](https://github.com/Community-Access/quill/issues/4163).
   Main already has multi-app selection, levels, mute and separate tracks through
   8faee30. Recheck before editing. Outstanding areas include system audio with
   disclosure, early inclusion, verified presets, pan by source or track, tests,
   live rehearsal, original samples and comparison with undo.
4. **Weather** needs automated plain-control and alert navigation coverage.
5. **Scan** needs blank-page tests against faint and sparse originals. Never
   discard a page on uncertain evidence.

## Open gates

- Preserve the Weather, Converter, Radio, Cast release sequence. Radio receives
  Cast lineups. A joint announcement and narrower scope require owner decisions.
  The live review families #3806 through #3814 have 96 unchecked rows across
  nine issues. Reconcile by cause against #3843 through #3869. Closed consolidated
  children do not prove a fix. Coordinate with open PRs #4145, #4147 and #4148
  on secrets and shortcuts. Keep unrelated product and deferred work open.
- Resolve iHeart authorization (#3955) and verify the #3813 privacy fix.
  Check redirects, credential scope, redacted errors and safe recovery. Complete
  audits, app issues, green checks and documentation (#2222 and #2223).
- Windows verification outstanding (#3964, #2257 and #2258). Record exact merged
  commit, hashes, runtime inventory, feed dry run, launch time,
  installed and portable clean launch, persistence and clean exit including tray.
  Upgrade real Radio 3.0.4, compare stations, favorites and settings, recover
  after failure, and check coexistence and uninstall. Check shared channel data
  and separate runtime slots. A shared runtime defect holds both promotions.
- Real audio devices, scanner hardware and approved live integrations remain untested.
  Each app needs a separate week of Beta observation, staggered entry and its
  own exit evidence. No builds or channel changes are authorized by this log.

## Review results on 2026-12-12

These are branch checks. Merge, Windows checks and any outstanding reviews
are separate decisions. The Linux tests used Python 3.13 with wxPython
4.2.3 where needed. Native Windows controls and reader speech remain unverified.

### Cast and the shared library

- [Shared save changes](https://github.com/Community-Access/quill/pull/4166)
  reproduced six failures. Radio Preferences now writes only a changed interval
  and reports failure. Cast keeps that interval on a later snapshot. A stale
  whole-library write is refused. Preserve pending work before reopening.
  Two processes tested both save orders. Tests also cover interrupted writes,
  lock release, unreadable data and another Radio subscription. The initial
  extended run passed 1,559 tests with two skips for synthetic tags and local
  Downcast data. The follow-up moved revision state outside the stored model.
  All 21 format, module-size and transaction checks then passed. A Linux mypy
  run reported errors in Windows and other dependencies. Measure large libraries
  and real lock contention on Windows. Backup restore and old binaries need
  separate tests.
- [Listening history and exports](https://github.com/Community-Access/quill/pull/4167)
  passed 157 tests. Selected queue rows and unheard picks compare RSS and Atom
  dates as instants. A broken log blocks appending. Spreadsheet-sensitive text
  is prefixed with an apostrophe and embedded line breaks remain in their cells.
  An export releases both event bindings. Feed Check already binds its menu
  locally and destroys it. Confirm repeated saves and cancellation in Windows.
  The alternate enclosure gets its own authorization check on main (#3012).
  Initial network destination policy, schedule time zones, watched-folder moves
  and collision-safe chapter exports still need review.

### Radio

[Search and setup guidance](https://github.com/Community-Access/quill/pull/4168)
reproduced old results replacing a new search and results returning after
clearing. Only the current request can now update the tree and announcements.
The 76 checks included search, mute, scrobbling and site links. The Stable
page offered 3.0.4 but linked into 4.0 preview instructions. Updated chapters
1 and 16, rendered HTML and EPUB and checked the site copy. Test the real
older updater before promising automatic migration. No web publication here.

### Capture and Studio

[Audio controls and handoff](https://github.com/Community-Access/quill/pull/4169)
addresses failures on main in typed levels and tracks, accessible names,
persistence classification and Studio timer shutdown. The local run passed
49 tests, skipped 21 and excluded one display-dependent spin test. Seven
track tests passed with FFmpeg, including offset pulses on two grouped
sources, a separate opposite-polarity source, silent intervals and gain.
Zero percent means a gain of minus 60 decibels. Use mute for silence.
The remaining #4163 controls and actual Windows device tests are open.

[System audio](https://github.com/Community-Access/quill/pull/4170)
adds a separate opt-in with a default-No privacy confirmation. Choose either
the full mix or selected apps. Recording the full mix can capture other apps,
alerts and screen reader speech. The microphone stays independent. Test the
Windows loopback device, microphone-only capture and actual recorded files
on hardware. The 121 local checks used substituted controls where needed.
The updated guide and PRD include HTML and EPUB. The Capture package workflow
passed on #4169, which does not include this second change.

## Deferred manual matrix

On 2026-12-12 Jeff deferred hands-on screen reader testing. These sessions have
not run here and do not hold otherwise verified fixes or related issue closure.
Keep automated accessibility checks in CI. For each row, later record the
Windows build, app version, JAWS, NVDA or Narrator version, display and result.

| App | Keyboard and focus | Speech and braille |
| --- | --- | --- |
| Cast | Follow, queue, export and transfer | Selected episode and failures |
| Radio | Accept lineup, search, tune and restart | Current station and status |
| Capture | Change source, mute and start | Privacy prompt and recorded sources |
| Weather | Open long reports and jump to alerts | Read lines and track caret on a display |
| Scan | Review a page, skip and undo | Page number, text and recovery |
