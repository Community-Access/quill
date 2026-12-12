# Shared QUILL risk review

[Work log](../in.md) · [Source index #3842](https://github.com/Community-Access/quill/issues/3842) · [All 1,451 checklist entries](members.tsv)

On 12 December 2026 at 07:08 UTC the 83 source tickets contained 1,267 open checklist lines and 184 checked lines. The two counts describe a snapshot. Later verification is recorded separately. A line with an additional checkbox in its text counts once. An updated [work log](../in.md) records later closures and owner decisions. The 83 entries in the Cast and Radio queue use independent identifiers. Track a shared cause only once even if it appears in multiple reports.

The index lists open / total source rows and includes issues with no checklist. The TSV uses the issue number, row ordinal and body line at collection, plus an original issue number or a source location where available. Preserve historical evidence by following the issue links in this index. The scan groups findings by reported paths and product names, then adds specific review and test evidence. Generic shared paths require caller tracing. A roster entry alone does not establish a bug or a launch condition.

| Member status | Count | Interpretation |
|---|---:|---|
| Map | 788 | Map the shared path to a permitted app before testing. |
| Confirmed | 10 | Observed behavior or code review establishes a concrete risk. Landing or further checks remain. |
| Prior | 181 | Checked at source. No independent retest claimed. |
| Excluded | 327 | Inventory only. Other products and paused integrations are outside the present change scope. |
| Verified | 8 | Merged or equivalent main change with focused checks. See original tracker for the test record. |
| Evidence | 110 | Product named. The reported behavior still needs evidence. |
| Needs | 14 | Specific uncertainty or follow-up described in the last column. |
| Deferred | 5 | Manual, owner-controlled or currently unavailable path. |
| Partial | 3 | Evidence covers only part of the requested behavior. |
| Active | 5 | Linked work is under review. Retain the source checkbox. |

## Findings that affect release decisions

- **Recovery and launch.** On main `1ee853349959cb3c384529f4bf7a8e95cff80e81`, legacy asset selection could change editions and the portable helper could discard a previous profile during a second attempt. Keep #3964 open for #4207 and #4216. Verify each product and both layouts. Check elevation as a standard user, restart from the correct launcher, and preserve the legacy Weather shared location. Separate the keyboard update flow from a direct helper run.
- **Windows evidence.** [Radio upgrade baseline and candidate](https://github.com/Community-Access/quill/actions/runs/48928700354) preserved folders, favorites, a subscription and a 123-second position across upgrade and rollback. [Paired test](https://github.com/Community-Access/quill/actions/runs/48933593674/job/150501514248) opened both apps twice and sent two synthetic IPC requests. After Cast removal, the expected Radio-only runtime reference check failed. [Instrumented test](https://github.com/Community-Access/quill/actions/runs/48942846994) checks the reference before removal and waits for cleanup. Both jobs passed, including the Radio-only reference and subsequent relaunch. This cannot establish real playback or a Cast menu selection.
- **Preservation.** #4200 covers a competing Radio browse refresh. #4186 covers a separate note writer race. Keep the sole-copy retention issue #4199 open until test and merge evidence agree. #4230 and #4235 address different consequences of read errors in the same #2800 report. #4233 tests owner exit for Cast statistics and Radio wake writes. Mixed-version writers and opt-in timeout behavior need separate consideration.
- **Privacy and control.** #4228 withholds private report fields. #4232 removes account details from server labels and saved addresses. #4231 reproduced four cases where a delayed Capture reconnect could survive Stop. These are synthetic results. No live broadcast or account was used. Community Picks approval integrity remains held because merging its build path can publish the catalog.
- **Responsiveness.** #4217 and #4219 cover duplicated reports of catalog rebuilds and file inspection on the UI thread. #4234 returned control in 1.74 ms while staging a synthetic 200 MiB copy, with a matching hash. USB devices and network shares remain untested. See the queue for the separate Cast and Radio Preferences and timer findings.
- **Limits.** Only Cast, Radio, Capture, Weather, Scan and necessary shared paths are eligible. Hands-on screen readers and signing are deferred. Preserve required automated checks. Do not publish a build, website or catalog on the strength of this inventory.

## Ticket index

### Fix families — data integrity, safety and reliability (21)

| Ticket | Source rows | Disposition |
|---|---:|---|
| [#3843](https://github.com/Community-Access/quill/issues/3843) A failed or partial read is treated as empty, then the next save wipes the store | 26 / 36 | Priority preservation. #4200 landed, #4186 under verification. Radio history recovery and XMLTV are distinct parts of #2800. |
| [#3844](https://github.com/Community-Access/quill/issues/3844) Non-atomic writes, overwrite-in-place and partial output left behind | 16 / 33 | Priority sole-copy loss under #4199. Seed counters are separate from user history. OAuth-gated import stays deferred. |
| [#3845](https://github.com/Community-Access/quill/issues/3845) Redirects, forwarded credentials, SSRF and URL scheme guards | 36 / 56 | Defensive review only. #4185 protects enclosures and redirect checks. Other URL entry points remain open. |
| [#3846](https://github.com/Community-Access/quill/issues/3846) Downloads and network reads: hash, timeout, size cap, short read, resume | 78 / 99 | Verify each applicable download and response independently. Digest verification does not bound every read. |
| [#3847](https://github.com/Community-Access/quill/issues/3847) Path, archive and file-name safety (zip bombs, traversal, device names, junctions) | 41 / 50 | Review managed file and recording destinations. #4211 protects chapter and clip exports only. |
| [#3848](https://github.com/Community-Access/quill/issues/3848) Secrets, logging, redaction and credential handling | 24 / 33 | Privacy priority. #3555 Radio reports and #3473 saved server names need separate fixes. No live accounts used. |
| [#3849](https://github.com/Community-Access/quill/issues/3849) Quillin and extension host: sandbox, trust, consent and worker lifecycle | 34 / 38 | Extension-only work deferred absent a direct five-app dependency. |
| [#3850](https://github.com/Community-Access/quill/issues/3850) Installer, update, release workflow and launcher hazards | 58 / 74 | Priority installer and recovery. Cross-link #3964, #4174, #4207, #4208, #4210 and #4216. Publication remains held. |
| [#3851](https://github.com/Community-Access/quill/issues/3851) Cancel, Escape and the close box treated as an answer | 26 / 40 | Require the actual cancel or close path. Shared speech and dictation modules do not imply Capture reachability. |
| [#3852](https://github.com/Community-Access/quill/issues/3852) Announcements: false success, silence, double speech and over-announcing | 68 / 96 | Verify save and playback outcomes before marking announcements correct. Defer manual reader checks. |
| [#3853](https://github.com/Community-Access/quill/issues/3853) Access keys, tab order, F1 help, DPI and direct ShowModal | 22 / 28 | Use real bindings and automated inventories. Keep overlapping key claims open until tested. |
| [#3854](https://github.com/Community-Access/quill/issues/3854) Callbacks into destroyed windows, stale results, leaked handlers and silent thread death | 40 / 42 | Check window ownership and callback identity. #4180 and #4191 establish only their specific owner lifetimes. |
| [#3855](https://github.com/Community-Access/quill/issues/3855) UI-thread blocking: synchronous network, disk and subprocess work | 27 / 33 | Check blocking I/O and overlap with #3810. #3387 maps to #4217. |
| [#3856](https://github.com/Community-Access/quill/issues/3856) Quadratic scans, ReDoS and whole-document work on every keystroke | 61 / 68 | Follow slow operations through supported apps. #3419 maps to #4219. Excluded app work stays deferred. |
| [#3857](https://github.com/Community-Access/quill/issues/3857) Hand-edited or hostile numbers and shapes crash loaders (nan, inf, int(), isdigit, wrong typ | 90 / 92 | Shape validation requires a reachable store and safe recovery on read error. No bulk loader changes. |
| [#3858](https://github.com/Community-Access/quill/issues/3858) Encoding, non-ASCII and UTF-16 offset correctness | 24 / 26 | Needs original encoding and selection-path evidence. Keep editor-specific rows separate. |
| [#3859](https://github.com/Community-Access/quill/issues/3859) Dates, time zones and RFC 2822 sorting | 5 / 9 | Local-time rows #3532 and #3268 verified at c2c2194d. Do not generalize to all time parsing. |
| [#3860](https://github.com/Community-Access/quill/issues/3860) Cross-process and cross-thread races and locks | 18 / 19 | Priority lifecycle and concurrency. #3040, #3437 and #3518 need separate owner, stop and failure tests. #2921 maps to #4219. |
| [#3861](https://github.com/Community-Access/quill/issues/3861) Dead code, unwired settings and handlers: delete or wire them in one sweep | 18 / 19 | Trace app wiring before changing defaults or removing dead code. |
| [#3862](https://github.com/Community-Access/quill/issues/3862) Flaky and weak tests | 3 / 3 | Verify test reliability with required CI intact. A green retry by itself does not close a test-quality ticket. |
| [#3869](https://github.com/Community-Access/quill/issues/3869) Shared services, sync, settings and platform batch: remaining findings | 56 / 60 | Shared settings and service paths. Require evidence of use from the scoped apps before changes. |

### Shared interface and main-frame review families (20)

| Ticket | Source rows | Disposition |
|---|---:|---|
| [#3816](https://github.com/Community-Access/quill/issues/3816) Dialogs: modal flow, Close/Cancel and focus | 61 / 61 | Needs entry-point mapping for applicable dialog lifetime paths. |
| [#3817](https://github.com/Community-Access/quill/issues/3817) UI-thread blocking, threading and races | 45 / 45 | Priority, verify disk and network work on reachable shared surfaces. |
| [#3818](https://github.com/Community-Access/quill/issues/3818) Data loss and silent failures | 41 / 41 | Priority, distinguish failed persistence from editor-specific writes. See UI review. |
| [#3819](https://github.com/Community-Access/quill/issues/3819) Announcements and braille | 38 / 38 | Retain automatic feedback checks. Manual speech and braille deferred. |
| [#3820](https://github.com/Community-Access/quill/issues/3820) Accessible names, access keys, menus and F1 help | 27 / 27 | Trace applicable names to help and shortcut inventory. Preserve required checks. |
| [#3821](https://github.com/Community-Access/quill/issues/3821) Other defects and dead code | 14 / 14 | Needs individual shared-path mapping before product changes. |
| [#3822](https://github.com/Community-Access/quill/issues/3822) Security and privacy | 13 / 13 | Privacy review. The update folder launch is distinct from the checksum gate. |
| [#3823](https://github.com/Community-Access/quill/issues/3823) Performance | 5 / 5 | Measure only when linked to an allowed product entry point. |
| [#3824](https://github.com/Community-Access/quill/issues/3824) DPI, layout and contrast | 5 / 5 | Verify native layout where relevant. Do not infer a shared defect from #4157. |
| [#3825](https://github.com/Community-Access/quill/issues/3825) Leaks and cleanup | 3 / 3 | Require owner destruction or disposal evidence. |
| [#3832](https://github.com/Community-Access/quill/issues/3832) Dialogs: modal flow, Close/Cancel and focus | 36 / 36 | Trace allowed product menus and modeless cleanup. |
| [#3833](https://github.com/Community-Access/quill/issues/3833) Data loss and silent failures | 32 / 32 | Two Weather rows reconciled in #4098. Verify delayed Cast saves independently. |
| [#3834](https://github.com/Community-Access/quill/issues/3834) UI-thread blocking, threading and races | 25 / 25 | Review Radio worker routing separately from editor actions. |
| [#3835](https://github.com/Community-Access/quill/issues/3835) Announcements and braille | 23 / 23 | Target reachable feedback via automated commands. Manual review deferred. |
| [#3836](https://github.com/Community-Access/quill/issues/3836) Accessible names, access keys, menus and F1 help | 21 / 21 | Validate names, bindings and keys in scoped products. |
| [#3837](https://github.com/Community-Access/quill/issues/3837) Other defects and dead code | 14 / 14 | Keep mixed editor findings separate. Confirm reachability before changes. |
| [#3838](https://github.com/Community-Access/quill/issues/3838) Leaks and cleanup | 8 / 8 | Check ownership and cleanup before declaring shared leaks. |
| [#3839](https://github.com/Community-Access/quill/issues/3839) DPI, layout and contrast | 4 / 4 | Native layout evidence needed for applicable views. |
| [#3840](https://github.com/Community-Access/quill/issues/3840) Security and privacy | 4 / 4 | Inventory only for excluded routes. No credential exercises. |
| [#3841](https://github.com/Community-Access/quill/issues/3841) Performance | 4 / 4 | Require measured impact and scoped product linkage. |

### Code audits and program trackers (13)

| Ticket | Source rows | Disposition |
|---|---:|---|
| [#2233](https://github.com/Community-Access/quill/issues/2233) Code audit: the shared components (core, io, stability, platform, shared UI), before any app | — | Shared code audit. Cross-reference the numbered families. Open umbrella does not establish a defect. |
| [#2246](https://github.com/Community-Access/quill/issues/2246) Major code review: shared components first, then every app (bugs, quality gates, performance | 13 / 13 | Code review program. Retain shared work and five-app scope. Program completion needs wider review. |
| [#2422](https://github.com/Community-Access/quill/issues/2422) Code audit: shared UI and platform layers, findings (part of #2233) | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#2487](https://github.com/Community-Access/quill/issues/2487) Review: shared services findings, overflow of #2233's 100 sub-issue cap | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#2499](https://github.com/Community-Access/quill/issues/2499) Review: quill/core, io, stability findings (overflow tracker for #2233) | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#3080](https://github.com/Community-Access/quill/issues/3080) Review: findings tracker 4 (full-read pass) | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#3167](https://github.com/Community-Access/quill/issues/3167) Code audit: shared UI and platform layers, findings part 2 (part of #2233) | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#3180](https://github.com/Community-Access/quill/issues/3180) Code audit (overflow 2): audio, media and packaging findings | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#3389](https://github.com/Community-Access/quill/issues/3389) Code audit: shared UI and platform layers, findings part 3 (part of #2233) | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#3483](https://github.com/Community-Access/quill/issues/3483) Review: shared services findings, overflow tracker 2 | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#3674](https://github.com/Community-Access/quill/issues/3674) Code audit: shared UI and platform layers, findings part 4 (part of #2233) | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#3779](https://github.com/Community-Access/quill/issues/3779) Code audit: shared UI and platform layers, findings part 5 (part of #2233) | — | Overflow tracker for #2233. Keep open. Linked children require separate verification. No independent defect inferred. |
| [#3842](https://github.com/Community-Access/quill/issues/3842) Review fixes: the quickest path to resolve every finding | — | Master index. This report records 83 tickets. The 83-entry Cast/Radio queue uses a separate numbering system. |

### Release, documentation and repository upkeep (10)

| Ticket | Source rows | Disposition |
|---|---:|---|
| [#2231](https://github.com/Community-Access/quill/issues/2231) Documentation: family documents, site pages and generated references | — | Scope to matching editions in #2232, Radio and Cast sections. Hold public routes. |
| [#2232](https://github.com/Community-Access/quill/issues/2232) Documentation pass: every app's guide, help, release notes and changelog, written from the c | 12 / 12 | Documentation tracker. #2221–#2230 consolidated here as duplicates. Use queue rows 80 and 81 and Scan-only #4056 for applicable material. |
| [#2245](https://github.com/Community-Access/quill/issues/2245) Code audit: document-by-document disposition of every planning and status document | — | Deferred planning inventory. No deletion or broad closeout. |
| [#2257](https://github.com/Community-Access/quill/issues/2257) Release engineering: one signed Stable-candidate build and a dry run of release-feed-batch.y | — | Deferred signing and public candidate. Unsigned checks under #3964 do not clear distribution. |
| [#2258](https://github.com/Community-Access/quill/issues/2258) Release engineering: steps 2 to 6 of the Beta promotion (runtime, smoke, promote, startup ti | — | Deferred promotion and signing. No channel changes. |
| [#2262](https://github.com/Community-Access/quill/issues/2262) Release program: Dev to Beta to Stable, one app at a time | 15 / 15 | Owner-controlled release program. #2247–#2256 are closed. #4164 technical checks continue. |
| [#2272](https://github.com/Community-Access/quill/issues/2272) Repository close-out: worktrees, branches, folders, backups and older issues | — | Outside implementation scope. Do not delete unrelated branches, backups or directories. |
| [#2273](https://github.com/Community-Access/quill/issues/2273) MASTER PLAN: finish all work, then ship each app one at a time | — | Umbrella. Preserve the original plan. Scope changes and release decisions are recorded in in.md. |
| [#3964](https://github.com/Community-Access/quill/issues/3964) [Family: updates] Preserve portable editions, exit fully, and avoid forced elevation | 6 / 7 | Active upgrade chain. #4175 baseline and initial candidate passed. #4207, #4208 and #4216 require final verification. #4208 passed the paired candidate. |
| [#4056](https://github.com/Community-Access/quill/issues/4056) QUILL Scan, Converter, and Studio: complete release docs and the QUILLMas story | — | Only Scan documentation is eligible. #4172 supplied Scan evidence. Do not close the mixed parent. |

### Individual bugs and follow-ups (10)

| Ticket | Source rows | Disposition |
|---|---:|---|
| [#2318](https://github.com/Community-Access/quill/issues/2318) Review: sync vault scrypt cost left at 2**15 | — | Needs evidence that the sync configuration is used in a permitted app. No configuration change. |
| [#2393](https://github.com/Community-Access/quill/issues/2393) Review: Misleading and misc. | — | Excluded integration. Inventory only. |
| [#2488](https://github.com/Community-Access/quill/issues/2488) Review: Sync: three-way note merge keeps difflib '?' hint lines and has no base, so one-side | — | Needs a reachable sync route and offline comparison of merged notes. No confirmed five-app loss. |
| [#2489](https://github.com/Community-Access/quill/issues/2489) Review: Sync engine: recursive commit ordering overflows the stack on long histories; one to | — | Needs reachable history-sync path and long-history evidence. Keep shared follow-up separate. |
| [#2907](https://github.com/Community-Access/quill/issues/2907) Review: Video Size "Fit" is the same as 100 percent | — | Needs evidence for the affected video window in a permitted app. |
| [#3094](https://github.com/Community-Access/quill/issues/3094) Review: Seven int settings have no bounds, so the Settings dialog gives them a 0-100 spin bo | — | Needs matching Preferences definitions. #4188 specifically covers Cast speed and revert, not all bounds. |
| [#3116](https://github.com/Community-Access/quill/issues/3116) Review: Watch folder: Clear Finished (and an app restart) makes every already-processed file | — | Needs reachability evidence. Do not infer a Cast Watched Folders defect from a different queue. |
| [#3117](https://github.com/Community-Access/quill/issues/3117) Review: Watch folder: an action's output or the post-action move destination inside the watc | — | Needs reachability evidence and synthetic copy/move checks before any change. |
| [#3703](https://github.com/Community-Access/quill/issues/3703) Review: Fill It In Yourself prints password-field answers in clear in the 'What Would Be Sen | — | Form-fill route outside the five-app work. Also listed in #3848. No separate product action. |
| [#4157](https://github.com/Community-Access/quill/issues/4157) [Quill] bug report: wxAssertionError: C++ assertion "m_hDWP" failed at ..\..\src\msw\window. | — | Targeted review authorized. #1502 guarded the reported call. Local #4255 checks pass. Keep open for Windows. See [the P0 review](../in.md). |

### Accessibility and support (9)

| Ticket | Source rows | Disposition |
|---|---:|---|
| [#1693](https://github.com/Community-Access/quill/issues/1693) Give unlabelled controls a spoken name once wxPython exposes SetAccessibleName (upstream blo | 4 / 4 | Deferred pending platform support for the identified unlabelled controls. Keep automated names gates. |
| [#1694](https://github.com/Community-Access/quill/issues/1694) Help wanted: run and record the keyboard and screen reader checks for QUILL's core tasks | 3 / 3 | Closed as not planned after the snapshot. No manual pass claimed. |
| [#1703](https://github.com/Community-Access/quill/issues/1703) Ctrl+Alt+F2 did not open Get Help from Support in the CI keyboard run | 2 / 2 | Needs evidence from a supported keyboard environment. No active installer or data loss diagnosis. |
| [#1729](https://github.com/Community-Access/quill/issues/1729) Accessibility feedback and progress, November 2026 | 9 / 9 | Keep accessibility checklist open. Automated checks apply. Hands-on testing deferred. |
| [#2261](https://github.com/Community-Access/quill/issues/2261) Human checks: screen-reader runs, Mastodon live post and one-time re-sign-in, timed help ses | — | Open. Find Streams and Clips have automated coverage. Live, manual and outreach steps remain separate. |
| [#2440](https://github.com/Community-Access/quill/issues/2440) Review: JAWS may re-read a closed dialog's static text after Alt+Tab: no test, no ordering c | — | Deferred manual reader reproduction. Automatic lifecycle checks are separate. |
| [#2443](https://github.com/Community-Access/quill/issues/2443) Review: volume-question rule for announcements is not a numbered family rule and not in the  | — | Deferred process question about announcement guidance. |
| [#3972](https://github.com/Community-Access/quill/issues/3972) Accessibility feedback and progress, December 2026 | 9 / 9 | Accessibility feedback. Keep automated evidence and deferred manual work separate. |
| [#3983](https://github.com/Community-Access/quill/issues/3983) [Quill] feature request: Not all typical text selection commands work in the issue reporting | — | Closed completed. #4092 native Windows tests and the current Help command reach the same form. See [the P0 review](../in.md). |
