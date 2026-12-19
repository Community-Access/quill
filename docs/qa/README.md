# QA documents -- what to run, and when

Two kinds of document live here. **Sign-off checklists** are for a human at a
keyboard with a screen reader, checking boxes: numbered steps, exact keys, exact
URLs, one line saying what decides pass or fail. **References** are the longer
documents behind them -- why a test exists, what a bake-off measured, what the
automated suites already cover.

Start with the checklist. Reach for the reference only when a step fails and
you want the background.

## Sign-off checklists

| Document | Covers | Full run | Short run |
| --- | --- | --- | --- |
| [radio-signoff.md](radio-signoff.md) | Quill Radio, all of it | about 90 min | 20 min (ten tests, named at the top) |
| [cast-signoff.md](cast-signoff.md) | QUILL Cast, all of it | about 2 hours | 20 min (ten tests, named at the top) |
| [quilllite-signoff.md](quilllite-signoff.md) | QUILL Lite, all of it | about 90 min | 15 min (seventeen tests, named at the top) |
| [screen-reader-checks-2026-10.md](screen-reader-checks-2026-10.md) | Everything new in Cast, Radio, Lite and QUILL from late September and early October 2026 | a few hours | one section at a time |
| [windows-checks-from-4450.md](windows-checks-from-4450.md) | Windows-only checks moved out of the backlog tracker #4450: screen reader, scaling, live services, release candidates, updates | several sessions | one section at a time |
| [dialogs.md](dialogs.md) | Every QUILL dialog: opens, keyboard, Escape, focus return | about 2 hours | one section at a time |
| [audio-studio-validation.md](audio-studio-validation.md) | Audio Studio: what only a human with a screen reader can confirm | about 45 min | -- |
| [macos-platform-validation.md](macos-platform-validation.md) | macOS-specific behaviour | about 90 min | -- |

Both app checklists end in a sign-off block: build, date, screen reader,
Windows version, blocks run, and a ship / ship-with-findings / do-not-ship
line. Fill it in and keep it with the release.

**Reporting a failure takes three things**: the test id (`R-57`, `C-71`), what
was said **word for word**, and what you expected to hear. A step that did
nothing at all is the most serious kind of failure -- report it even when
nothing looks broken.

## References

- [scribe-live-regression.md](scribe-live-regression.md) -- Scribe for Documents in
  every app with one command (`python -m quill.tools.scribe_check`, offline), and
  the live regression run on Jeff's Scribe account: what it sends, what it costs,
  where its files go and how to read its comparison.
- [transcribe-targets.json](transcribe-targets.json) -- the results of QUILL
  Transcribe's tested-programs harness (`tests/integration/test_transcribe_targets.py`),
  which `scripts/build_transcribe_compatibility.py` turns into the table in
  Transcribe's user guide. The manual half is the "QUILL Transcribe Into Other
  Programs" section of `screen-reader-checks-2026-10.md`.
- [radio-3.0-test-plan.md](radio-3.0-test-plan.md) -- the long-form Radio plan:
  every verified URL, the described-audio investigation, the three bugs that
  probing found. `radio-signoff.md` is its fast run.
- [converter-bakeoff.md](converter-bakeoff.md) -- the Word conversion engine
  evidence (MarkItDown, Pandoc, python-docx, and why pydocx is retired).
- [github-regression-testing.md](github-regression-testing.md) -- the GitHub
  Workbench against two real test repositories: every list, every properties
  sheet (each field changed, read back and put back) and every write command,
  run by `github-live-run.py`, which writes its results into the document.
  `tests/unit/docs/test_github_live_run_coverage.py` fails when a command or
  sheet is added without a scenario or a reason in the run.
- [github-journeys.md](github-journeys.md) -- the GitHub roadmap's journeys
- [github-help-sessions.md](github-help-sessions.md) -- the timed find-the-answer-in-help sessions with people (GH-R-119)
  GX01 to GX08: each as a person walks it, the failure it must survive, the
  tests that show it, and the steps still to check with a screen reader.
- [wordpress-regression-testing.md](wordpress-regression-testing.md) -- the
  same for WordPress and Forms, against the test site, run by
  `wordpress-live-run.py`.
- [ui-automation.md](ui-automation.md) -- the `tests/uia` pywinauto suite:
  what it covers mechanically, and why it never runs on a live screen-reader
  desktop.

## What the machine already checks

Do not spend a manual pass on these; they fail the build on their own.

```powershell
pytest -m smoke -q                      # fast core checks, seconds
pytest tests/accessibility/ -q          # announcements, SR detection, grammar
python -m quill.tools.platform_report   # every gate, as one scorecard
```

The authoritative dialog inventory is generated, not hand-kept:
`python -m quill.tools.dialog_inventory --write`.

## Release-day plans elsewhere

`docs/release/` holds the release-day documents: `qa-core-journeys.md`,
`screen-reader-test-plan.md`, the fresh-install and upgrade-path regressions,
and the acceptance book in `docs/release/acceptance/`.
