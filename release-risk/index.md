# Shared QUILL risk review

## [#3842 evidence ledger](https://github.com/Community-Access/quill/issues/3842)

[Distinct findings](findings.tsv) as of 18:57 UTC on 12 December 2026. Source positions use issue number and one-based body line separated by a dot. Zero means a standalone report. Use the original member number, location, title and source URL if a later issue edit moves the line. Keep the finding ID fixed when updating a result. For a joined record, read every referenced criterion before checking any source row. Queue numbers are historical cross-references, with 82 and 83 represented by the source trackers. The TSV is plain tab-separated UTF-8 without CSV quoting.

The 1,734 positions include the original 1,451 checklist lines, nine November rows carried forward to #3972, 163 Cast and Radio review rows, 78 #3865 members, 22 #4164 conditions, packages and concrete findings, seven #4163 audio requirements and four standalone reports. The nine carry-forwards link directly to #1729. December retains distinct acceptance. Where source wording or reachability differs, keep the unmatched item independent. Similar code locations alone prove nothing.

The 1,704 records include 269 verified with run evidence, 207 checked by the source without fresh verification, 45 pending verification, 831 unresolved, 329 excluded at inventory, 9 deferred, two publication holds and 12 composite release gates. These statuses describe evidence, not authorization. The current product restriction in [the work log](../in.md) applies to every row, including historical and unresolved entries. The original 83-ticket index below covers issues without checklists as well. Do not add the separate 83-entry app view.

- #4164 source lines 323–325 decompose into linked tests for scheduling, ordering, CSV, read-back, clip posting, note actions and filtered filing. Line 322 has separate device and search outcomes.
- #3843 member #2800 retains separate programme parsing and viewing-history recovery. #3845 member #3425 and #3865 member #3616 share the ICY status condition only. Redirect policy and the read deadline remain separate.
- Keep failed library reads separate from concurrent write protection, Radio refresh retry and watched-file retention. A PR can cover more than one distinct defect.
- The 34 records with multiple source positions include the November carry-forward. The single references that remain are provisional wherever equivalence has not been established. This inventory neither verifies every reported behavior nor authorizes closing a partial tracker.

- #3851 member #3381 and #3865 member #3564 share the Browse ID round trip. Retain the member-3381 record for both. Within #3852, member #3631 covers the channel-save part of #3528. Other store failures remain under member-3528.
- #3865 member #3590 shares nested calendar fields with #3859 member #3416. Per-event isolation is independent. #3865 member #3022 shares numeric transcript cue loss with #3856 member #3211. Its earlier short-timestamp fix remains a separate test.

- #3844 member #3503 shares the failure counter with #3621. The source preference reset has a separate regression under member-3503.

- member-3030 now resolves to issue-3810-005. Both describe the duration probe at playback and enhancement changes. The row preserves both URLs and the original queue number. The Window menu reports retain separate checks for reinstall, repeated opening and label numbering.

### Shared work outside the 13 priorities

[The scope table](shared-scope.tsv) assigns a disposition to each of 890 pending, unresolved, held and composite records at [bfee9bf5](https://github.com/Community-Access/quill/commit/bfee9bf5fbd0d7a4c2e6a2dc91df1ce810157caa) on 12 December at 18:57 UTC. Join on finding_id in [the findings table](findings.tsv) for the original issue links and evidence. Count unique shared_key values where disposition is shared. Never add the Radio and Cast view.

**70 distinct shared findings outside the 13 priorities remain.** 40 require investigation and 30 need verification or integration. This is a work count. It includes actions that may already work but lack proof. The criteria are two in-scope app routes or a common build, runtime or test service. Import edges identify candidates. Confirm the affected operation before calling it a bug. Absence of a known shared caller leaves the source open for its owner.

- Of the previous 76 shared findings, main verification cleared #3267 and #2730. #3502 concerns a different function than the companion About command. Its separate handoff stays in the inventory. A further check of #3535 confirmed that neither app opens notes using the reported parser. This left 72 shared work items before Jeff deferred the two macOS-only items. #3848 member #3400 and #3852 member #3394 remain in findings.tsv with their source links. No closure or fix is implied. See the assignments in [the ledger](../in.md).
- Of the previous 68, #4259 verified the transcript condition under #3211. Of 19 older source checkmarks, 18 now have fresh evidence. #2413 returned to the queue after five controlled failures.
- The previous 83 uncertain records now have dispositions. Eight shared items concern profile migration (#2470), announcements (#2433), link extraction (#3114), two distinct Markdown export problems (#2941 and #2944), episode filtering (#3240), library loading (#3246) and release checks (#2885). The remaining 75 include app actions, overlaps and checks outside active scope. No claim that all 83 reproduced.
- Three partial references point to shared work already counted. Use #3272 for #2771 protocol output, #2490 for the #2711 grant check and #2413 for #2491 cache replacement. Other criteria remain in their own source reports. The prior joins for Retry-After and the failed-player timer remain in the findings table.
- The remaining 817 consist of 77 app records, 23 original priority records, 41 program or dependency records, four human-dependent checks and 672 other inventory records. No issue was closed by classification.

[Shared routes](shared-routes.tsv) record 138 paths or path sets. Of these, 62 are active or pending, 38 verified and 38 outside the confirmed shared set. The other eight shared findings are common infrastructure. The first pass traced entry points at 367eda4f and the second followed imports from product modules at db0989f3. This revision also checks which action consumes the imported component. For example Radio reads quiet-hours status but does not own the stop-and-restore routine in #3415.

### Check the snapshot from the repository root

```python
from collections import Counter
import csv
from pathlib import Path
root=Path("release-risk")
source_ranges="""
1693=27-30
1694=21-23
1703=17-18
1729=13-21
2232=9-20
2246=8-20
2262=12-16,19-28
3806=4-34
3807=4-32
3808=4-28
3809=4-26
3810=4-26
3811=4-20
3812=4-9
3813=4-8
3814=4-7
3816=4-64
3817=4-48
3818=4-44
3819=4-41
3820=4-30
3821=4-17
3822=4-16
3823=4-8
3824=4-8
3825=4-6
3832=4-39
3833=4-35
3834=4-28
3835=4-26
3836=4-24
3837=4-17
3838=4-11
3839=4-7
3840=4-7
3841=4-7
3843=34-51,54-71
3844=34-51,54-68
3845=34-51,54-71,74-91,94-95
3846=34-51,54-71,74-91,94-111,114-131,134-142
3847=34-51,54-71,74-87
3848=34-51,54-68
3849=34-51,54-71,74-75
3850=34-51,54-71,74-91,94-111,114-115
3851=34-51,54-71,74-77
3852=34-51,54-71,74-91,94-111,114-131,134-139
3853=34-51,54-63
3854=34-51,54-71,74-79
3855=34-51,54-68
3856=34-51,54-71,74-91,94-107
3857=34-51,54-71,74-91,94-111,114-131,134-135
3858=34-51,54-61
3859=34-42
3860=34-51,54
3861=34-51,54
3862=34-36
3865=34-51,54-71,74-91,94-111,114-119
3869=34-51,54-71,74-91,94-99
3964=13-19
3972=13-21,30-38
3983=0
4025=0
4156=0
4157=0
4163=7-13
4164=208-212,278-284,317-326
"""
expected=set()
for item in source_ranges.split():
    ticket,spans=item.split("=")
    for span in spans.split(","):
        limits=span.split("-")
        expected.update(f"{ticket}.{i}" for i in range(int(limits[0]),int(limits[-1])+1))
with (root/"findings.tsv").open(encoding="utf-8") as stream:
    rows=list(csv.DictReader(stream,delimiter="\t",quoting=csv.QUOTE_NONE))
assert len(rows)==len({r["finding_id"] for r in rows})==1704
def all_refs(key):
    return [part for r in rows for part in r[key].split(',') if part]
assert set(all_refs("source_rows")+all_refs("also_covers"))==expected
assert sorted(map(int,all_refs("queue")))==list(range(1,82))
assert {i for i,v in Counter(all_refs("source_rows")).items() if v>1}=={"3843.60","3844.44","4164.322","3845.59","3865.65","3852.36","3859.39","3865.48"}
for r in rows:
    assert None not in r and r["severity"] and r["finding"] and r["evidence_or_remaining_check"]
    assert all("/issues/"+ref.split(".")[0] in r["source_urls"] for ref in r["source_rows"].split(","))
    if r["state"]=="verified":
        assert "/actions/runs/" in r["evidence_or_remaining_check"]
assert sum(',' in row['source_rows'] for row in rows)==34
assert sum(row['state']=='verified' for row in rows)==269
assert sum(len(r['queue'].split(',')) for r in rows if r['queue'] and r['state']=='verified')==75
with (root/"shared-routes.tsv").open(encoding="utf-8") as stream:
    shared=list(csv.DictReader(stream,delimiter="\t",quoting=csv.QUOTE_NONE))
by_id={row['finding_id']:row for row in rows}
assert len(shared)==len({r['finding_id'] for r in shared})==138
assert Counter(r['scope_status'] for r in shared)==dict(active=37,pending=25,verified=38,unclassified=38)
for route in shared:
    source=by_id[route['finding_id']]
    assert route['source_rows']==source['source_rows']
    assert sum(route[k].endswith(route['module']) for k in ['cast_imports','radio_imports','capture_imports'])>=2
    if route['scope_status']!='unclassified':
        assert not source['queue']
        assert source['state']=={'active':'unresolved','pending':'pending','verified':'verified','recheck':'source-checked'}[route['scope_status']]
with (root/"shared-scope.tsv").open(encoding="utf-8") as stream:
    scope=list(csv.DictReader(stream,delimiter="\t",quoting=csv.QUOTE_NONE))
assert all(None not in r and None not in r.values() for batch in (rows,shared,scope) for r in batch)
outstanding={r['finding_id'] for r in rows if r['state'] in ('pending','gate','unresolved','held')}
assert len(scope)==len(outstanding)==890
assert {r['finding_id'] for r in scope}==outstanding
assert Counter(r['disposition'] for r in scope)==dict(shared=70,other=672,app=77,program=41,priority=23,human=4,overlap=3)
unique={r['shared_key'] for r in scope if r['disposition']=='shared'}
assert len(unique)==70
assert Counter(by_id[k]['state'] for k in unique)==dict(unresolved=40,pending=30)
assert all(by_id[key]['state']=='deferred' and key not in unique for key in ('member-3400','member-3394'))
for r in scope:
    assert r['source_rows']==by_id[r['finding_id']]['source_rows']
    if r['disposition']=='overlap':
        assert r['shared_key'] in unique
assert all(r['finding_id'] in unique for r in shared if r['scope_status'] in ('pending','active'))
print(len(expected),"source rows",len(rows),"records",len(unique),"shared outstanding",Counter(r["state"] for r in rows))
```

## Historical shared inventory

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
- **Limits.** Only Cast, Radio, Capture and genuinely shared paths are eligible. Earlier app coverage is historical. Hands-on screen readers and signing are deferred. Preserve required automated checks. Do not publish a build, website or catalog on the strength of this inventory.

## Ticket index

### Fix families — data integrity, safety and reliability (21)

| Ticket | Source rows | Disposition |
|---|---:|---|
| [#3843](https://github.com/Community-Access/quill/issues/3843) A failed or partial read is treated as empty, then the next save wipes the store | 26 / 36 | Priority preservation. #4200 and #4186 landed. #4259 covers a slow note save. Radio history recovery and XMLTV are distinct parts of #2800. |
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
| [#4056](https://github.com/Community-Access/quill/issues/4056) QUILL Scan, Converter, and Studio: complete release docs and the QUILLMas story | — | Outside current scope. #4172 supplied historical Scan evidence. Do not close the mixed parent. |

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
