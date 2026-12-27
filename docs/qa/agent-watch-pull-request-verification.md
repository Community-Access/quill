# Watch This Pull Request: core and integration checks (#5206)

Watch This Pull Request is an opt-in, active-window read-only action, separate
from the existing saved general Workbench Watches. It is never offered as an
automatic repair or merge. The core policy and its existing-client adapter are tested. The native
Workbench PR list now offers Watch This Pull Request, Stop Watching This
Pull Request, Review Watched Failures and Inspect Watched Failure Log. The real owner timer and existing
TaskManager lane deliver one meaningful result via the existing F9 feedback
route. No watch starts automatically. The in-window cap is eight.

## Integration contract

- From an actual selected pull-request row in GitHub Workbench, show the
  repository and PR number and ask to watch this PR. Explain the approximately
  two-minute interval, signed-in account, and that it reads check status only
  until checks finish or the watch/window closes. Construct PullWatchTarget
  from the actual current account key (existing TokenApi.local_key), verified
  repository and number. Call start only on explicit watch selection and
  after the Workbench's GitHub network consent, signed-in and Safe Mode checks.
  Nothing automatically starts at launch or from persisted settings.
- Keep this live watch with the window, not the saved watch store. The
  Workbench owner schedules monotonic begin_poll intervals, no more frequently
  than 120 seconds per actual round; it cannot issue a second outstanding
  ticket. Schedule the existing GitHubApi worker exactly for this ticket. Its
  still_authorized callback must check that the watch and account are still
  current, the window is alive and signed in, network access is allowed and
  Safe Mode is off. Recheck just before every page; dispose of results after
  unwatch, account/consent loss, completion or window close. A read already
  in flight may finish, but must not be announced or followed by extra reads.
  Finish_poll on the Workbench UI thread rechecks the same conditions.
- The worker uses the existing merge-readiness GraphQL shape and client,
  including actual PR head OID, check rollup state, and context IDs, names,
  results and page counts. At most five checked pages of 100 contexts per
  round; check all returned pages match the same head, rollup and total.
  Refuse a terminal verdict for incomplete pages, mismatched heads, empty or
  inconsistent data. Report only meaningful changed failures once and one
  terminal state. Failures/outages keep a bounded backoff and no raw provider
  error text is shown. The watch stops on terminal completed check result or
  merged/closed PR. A new head needs fresh observation, and a completed watch
  is not restarted without an explicit new user choice.
- Use one existing announcement delivery only for a nonempty WatchNotice:
  the core announcement projection has the same text in speech and braille
  and no routine sound. The Workbench's established notification/announcement
  route should own actual delivery; don't announce from the worker or from
  every timer interval. Include a clear Unwatch action and accessible status.
- A failure offer contains the scoped account, actual PR and head plus
  opaque failed check context IDs. Enable Ask the Agent to Fix It only after
  the person explicitly chooses the action, and after obtaining a fresh
  exact-head check result and passing repair_offer_is_current against it.
  The implemented Review Watched Failures action checks the exact complete
  failed set again and displays only the redacted check names and commit in
  the existing text results dialog. Inspect Watched Failure Log resolves a
  bounded page of current commit check runs against the exact opaque check
  context IDs, then verifies up to eight candidate GitHub Actions jobs
  against their returned check-run URL, exact head, job ID, completed
  failure and workflow run ID. The URL is evidence, not a destination.
  External, stale or unmapped contexts are not guessed. The person selects
  one verified job and separately confirms a bounded 64 KB log read. Before
  and after that read, the actual PR head and failed set must still match,
  and account, consent and Safe Mode are checked. The existing log reader
  keeps credentials away from redirects. A bounded redacted tail (40 lines,
  at most 12,000 characters), with suspected private key material omitted,
  is presented as untrusted local diagnostic evidence. No agent request
  or attachment occurs. The actual supervised repair launch
  remains future integration; there is no Ask the Agent to Fix It command
  yet. The automated watch never starts an agent, fetches a log, reruns
  a check, modifies a repository or merges. Resolve actual selected
  failed check/run IDs through the existing authorized Workbench log path,
  never match redacted/display names or assume a check context is a run.
  Show the exact redacted selected log material and ask permission to attach
  it to a newly prepared supervised task. No credentials, unrelated logs or
  background log fetching. The existing task broker handles any later
  commands/edits; outward steps need their own review.

The existing network egress inventory documents this opt-in read-only path,
the 120-second minimum interval and bounded page count. The underlying
Workbench client retains its existing account-specific host, TLS, pacing and
redirect rules. This feature adds no credential handling or endpoint.

## Native and safety verification

- Keyboard and screen reader access to actual selected PR Watch/Unwatch
  controls and their local status. Verify focus is not stolen on timer
  updates, and a passing/failing result is spoken and brailled once. No
  hidden row action, no duplicate notification, no auto-start. Disabled in
  Safe Mode and without signed-in/consent state.
- Fake client: pending, partial, no checks, stale commit, multiple pages,
  one failed check changing to another, later failure reappearing, completed
  all pass/fail, PR closed or merged, and network outage. Verify exact
  account/PR/head, 120-second minimum spacing, outstanding ticket exclusion,
  bounded retries, and no later read or notice after unwatch or close.
- Repair offer: change head or selection, revoke consent or switch account,
  choose Cancel before log sharing, verify no agent launch or attachment.
  Verify only the explicitly selected log is read and no AI request is
  made. The actual supervised task attachment/launch remains unavailable. No automatic push, merge, notification-inbox
  mutation, or retry command.
- Existing merge readiness and network egress gates must stay green. Native
  full/Lite Windows and assistive-technology verification still required.
  Headless tests run actual Workbench action dispatch and the timer-owner
  lifecycle through a fake background lane and recorded GitHub API; no live
  GitHub polling or repair executed. No display available for native GUI
  testing. The existing confirmation/results dialogs are reused and no
  new controls or keyboard accelerators are introduced.
