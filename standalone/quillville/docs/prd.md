# QuillVille -- Product Requirements

Version 1.0.0 (build 1). Status, 2026-12-09: being built; not yet released, and
not in `RELEASED_APPS`, so only a developer build lists it.

The full product requirements are in the repository at
`docs/Product Requirement Documents and Specifications/quillville-hub.md`.
This page records the identity version 1.0 ships with and what waits for a
later version.

## Identity

1. **Name.** QuillVille; app key, tag key and single-instance slot
   `quillville`; module `quill.apps.quillville`, with its wx-free half in
   `quill/core/quillville/`. It takes the family's name because it is the
   family: the town every app lives in. It is not called a hub, because the family already
   has two (the AI Hub and the Quillin Hub).
2. **Launcher and identity.** `QuillVille.exe`, AppUserModelID
   `CommunityAccess.QuillVille`, on the shared QuillVille Runtime like every
   sibling app.
3. **Release files.** `Quill-QuillVille-Setup-<version>.exe` and
   `Quill-QuillVille-Portable-<version>.zip`, tagged
   `quill-quillville-v<version>`: the family's tag convention
   (`quill/core/release_tags.py`). The full PRD's `quillville-v` is not a tag
   the updater can read, so a copy of QuillVille could never see its own
   updates under it.
4. **Icon.** Three houses, the middle one taller and amber: a town. Its tile
   is jade, a colour and lightness no other app uses.
5. **Packaging.** `standalone/quillville/` holds only the launcher, the
   installer, the icon and these documents; no feature code lives there.

## What version 1.0 does

- Lists every app from a signed, published catalogue, falling back to the one
  it last verified and then to the one built into it, so a new app needs no
  new QuillVille (PRD sections 2 and 4).
- Reads, never guesses, whether each app is installed, running, or has an
  update (section 5).
- Opens, installs, updates, repairs and uninstalls apps, one at a time or with
  Update All (section 6).
- Finds the right app from a plain description of a task, offline and without
  AI (section 7).
- Backs up and restores the whole family's settings, and checks that every
  installed app is where it should be (section 10).
- Makes three outbound calls, each in the network egress audit, and listens on
  nothing (section 11).

## Decided while building 1.0 (2026-12-09)

- **No "Open QuillVille" row in the other apps.** The full PRD (section 9)
  asks for it as the first row of every app's QuillVille menu, but that menu
  was removed from the whole family on 2026-12-01 (#3956), and
  `tests/unit/apps/test_no_quillville_launcher.py` keeps it removed.
  QuillVille is opened from the Start menu or its own shortcut.
- **No per-app Start with Windows.** Each app's startup helper builds its
  Run-key command from the process that calls it, so called from QuillVille
  it would write QuillVille's runtime rather than the app's own launcher.
  Each app keeps the setting in its own Options; QuillVille offers Start
  QuillVille with Windows for itself.
- **QuillVille does not list itself.** It updates itself from Help > Check for
  Updates, as every app does.
- **Closing keeps it in the tray** while Check for Updates Automatically is on
  and Windows has a notification area, so the background check can run;
  File > Exit closes it.
- **It offers six apps: QUILL Cast, Perspective Meetings, QUILL Player, QUILL
  Scan, Quill Radio and Quill Weather.** It began with three (owner decision,
  2026-12-23): "QuillVille
  should only offer Perspective Meetings and Weather initially", and QUILL
  Player joined them the same day. The others are added back one at a time,
  after the owner has tested each in QuillVille: QUILL Scan (`quillscan`);
  then Quill Cast (`cast`) and Quill Radio (`radio`); then Quill Converter
  (`converter`) and Quill Transcribe (`transcribe`). Quill Social, Quill
  Beacon, QUILL Press and the QUILL Workbench for GitHub are delayed. The
  lever is the owner's roster, `quill/core/quillville/offered.json` (read by
  `roster.py` as `OFFERED`): an app not on it is dark and says "held by its owner", like `wave="held"`, but unlike
  held it changes nothing outside QuillVille -- the app's own update feed,
  Check for Updates, Release Channel window and `publish_release` are
  untouched. Being on the roster lights nothing by itself; every sign is still
  needed. To offer an app, the owner runs the **QuillVille: offer an app**
  workflow on GitHub (Actions, choose the app, then offer or withdraw), merges
  the pull request it opens, which says which signs the app still lacks, and
  approves the Pages deploy's one `release-feed-signing` run. No new
  QuillVille is built (the hub PRD, section 4.2b, "How to offer an app").

## Waiting for a later version

- Installing apps on macOS.
- Third-party apps in the catalogue.
- Delta updates.
