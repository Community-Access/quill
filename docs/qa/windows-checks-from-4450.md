# Windows checks carried over from the backlog tracker (#4450)

These checks can only be confirmed by a person on real Windows hardware: a real key press, a screen reader's actual speech, a braille display, display scaling, a signed build or a live service account. The code for each is already on main. They were carried in the backlog tracker #4450, and were moved here on 2026-12-18 so that the tracker could close without losing them.

**How to use this list.**

- Check a box only after doing the check. Record the app, build, Windows version, screen reader and version, and display scale beside it.
- Use a test profile and synthetic data. Never put recordings, credentials or real announcements in a log.
- A check that fails becomes a bug report. Link it from the line.
- Release, signing and live-service checks need Jeff's go before they are run.

The code-level bugs found in the same tracker are filed as issues #4689 to #4719.

## Screen reader and keyboard

- [ ] **Nested dialogs in the Workbench.** With NVDA, open a Workbench dialog from another dialog, then close the inner one. Focus returns to the outer dialog, not the editor.
- [ ] **Ask QUILL Close.** Open the modeless Ask QUILL from the editor.
  1. Close it by keyboard with its footer Close, then again with the title-bar Close.
  2. Do the whole thing twice.

  Each time it is really closed, the menu bar answers again, and focus returns to the editor.
- [ ] **Test Chat result.** With NVDA or JAWS, run Test Chat with a mocked reply:
  - the result comes to the foreground;
  - there is one outcome announcement;
  - focus returns to Test Chat when it closes.
- [ ] **Quillin permission prompt.** In QUILL with an inert test Quillin, trigger its permission prompt. Press Escape, then the close box, then Cancel. Each one denies, and nothing runs.
- [ ] **Authored spoken names.** In the QUILL build, focus a control that only has an authored spoken name, such as a picture-only button. Record the name and role that NVDA, JAWS and Narrator speak, with the build, Windows and reader versions.

  When recorded, update the dependencies and known-limitations sections of `docs/ACCESSIBILITY.md` with the confirmed scope.
- [ ] **Hotkeys.** Assign the tray hotkey and the hold-to-talk hotkey to Ctrl+Alt+F9 and Ctrl+Alt+Home. Each fires, and releasing the hold key is detected.
- [ ] **Radio Find Streams.** Run NVDA, JAWS and Narrator through Find Streams, and record the results.
- [ ] **AI surfaces.** In both QUILL and QUILL Lite, run NVDA, JAWS and Narrator through:
  - Choose Your AI;
  - Ask;
  - Do a Document Task;
  - the 13 project-task steps.

  Record the date, build, reader and result.
- [ ] **Remaining screen-reader log.** Run and record each check still open in `docs/qa/screen-reader-checks-2026-12.md`. A missing result is not a pass.
- [ ] **Timed help sessions (GH-R-119).** Run and record the timed find-the-answer sessions, using their documented method.

## Display scaling

- [ ] **Watch Profile editor.** At 100 and 200 percent scaling, Tab through every Watch Profile row. Each scrolls into view, and nothing is clipped.

## Live services (test accounts only, with Jeff's approval)

- [ ] **Podcasts and Mastodon.** With an authorized test account, grant the Mastodon media permission again and make one test audio post. Check Clip Editor and Clips with NVDA and JAWS.
- [ ] **QUILL Lite and GitHub.** With approved GitHub test accounts, run Lite's scenarios for:
  - roles;
  - branch protection;
  - organizations;
  - secrets;
  - Copilot plans.
- [ ] **QUILL Lite and WordPress.** With an approved test site, run Lite's scenarios for the site, payments, OAuth and the packaged Practice Site. Take no live financial action.
- [ ] **QUILL Scan.** Run QUILL Scan against a real TWAIN scanner on a packaged build, and record the result.

## Scribe

- [ ] **Stale edit marker.** On a Windows build, hold a stale edit marker on a synthetic queue. Confirm the bounded error message appears, and that editing works again once it is released. Record the build and time.

## Release candidates per app (each needs a built candidate; none is published without Jeff's go)

- [ ] **Weather:**
  - first shared-runtime install;
  - braille and alert sounds;
  - tray, refresh, reopen and keyboard checks on the 3.1.2 candidate;
  - a one-week soak with no runtime or installer fault.
- [ ] **Radio:**
  - installer and portable upgrade from 3.0.4 keeps settings, stations and favourites;
  - clean install;
  - catalogue and startup;
  - menus and command dispatch on the 4.0 candidate (containing #4572);
  - a one-week soak.
- [ ] **Cast:**
  - feed checks;
  - list stability with a screen reader;
  - lineup handoff to Radio and to QUILL;
  - statistics;
  - shutdown;
  - a one-week soak.

  The joint announcement needs Jeff's approval.
- [ ] **Transcribe** (on the intended hardware):
  - model download and resume;
  - queue kept across a restart (#2075);
  - engine checks;
  - handoff when no editor is installed;
  - a one-week soak with no transcript lost.
- [ ] **QUILL Lite:**
  - recovery;
  - update from 1.1.2 through the real release path, keeping drafts and settings;
  - the Workbench journeys;
  - editor, recovery and handoff journeys with NVDA, JAWS and Narrator;
  - a two-week soak with a daily crash review.
- [ ] **Studio:**
  - recording recovery;
  - credential handling;
  - the Chapter Workbench Close prompt (#2090);
  - a one-week soak.

  No live broadcast.
- [ ] **Inkwell:** the shared app checklist, plus a one-week soak.
- [ ] **QUILL:**
  - the build route;
  - upgrades from 0.6.0 and from 0.9 Beta;
  - approved live checks for GitHub, WordPress, Scribe and Copilot;
  - a two-week soak.

## Updates and recovery across the family

- [ ] **No elevation.** Install a signed per-user build under a standard account. Updating never asks for administrator rights. Check a genuine machine-wide install separately.
- [ ] **Restart identity.** Update and restart each app from both the installed and the portable launcher, including from a path with spaces and with the installer missing. The right app comes back, not a bare runtime.
- [ ] **Data kept and kept apart.** For each app, run an upgrade, an interrupted staging, a retry, a rollback and an uninstall. Each keeps the person's:
  - settings and library;
  - favourites;
  - timers;
  - resume point.

  Installed and portable profiles stay separate.
- [ ] **Launcher matrix.** Run the whole automated upgrade-and-recovery matrix with the real installed and portable launchers against the final candidate, and record the results. This includes the Cast-to-Radio handoff sign-off.

## Release engineering (Jeff's go required at each step)

- [ ] **Signed candidate.** Build a signed Stable candidate. Check `Get-AuthenticodeSignature` on every artifact, run the release-feed dry run, and record the listing for each app.
- [ ] **Final build matrix.** Rebuild the per-app matrix from the final main commit, and record the shared-runtime inventory and gate results.
- [ ] **Smoke tests.** For each app, installed and portable:
  - first launch;
  - one useful action;
  - settings persist;
  - clean exit;
  - update check;
  - Stable, Beta and Dev coexisting.
- [ ] **Same bytes on promotion.** Record artifact hashes before and after an approved promotion. Nothing is rebuilt between Dev and Beta.
- [ ] **Startup timings.** Record installed startup time on an idle machine for each app, including a fresh QUILL Lite, and then the soak and exit.

## Deferred: macOS

- [ ] **VoiceOver.** On macOS, record what an authored-name control speaks, with the macOS and build versions. This is deferred while macOS work is paused.
