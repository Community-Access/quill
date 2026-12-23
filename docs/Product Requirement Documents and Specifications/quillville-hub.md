---
title: "QuillVille: the front door to every QUILL app"
subtitle: "Product requirements and design, version 1.0"
date: 2026-12-09
---

# QuillVille: the front door to every QUILL app

## 1. What it is

QuillVille is the family's own app: one window that knows every QUILL app,
whether it is on this computer, whether it is running, whether a newer version
is out, and what changed. From it a person can find an app by saying what they
want to do, install it, open it, update it, repair it or remove it, read what
is new, and back up the settings of the whole family at once.

It takes the family's name because it *is* the family: every app is a place
in town, and this is the town. Nothing else in the family is called QuillVille
on its own -- the QuillVille Runtime is an engine, not an app, and the old
QuillVille menu in each app was removed on 2026-12-01 (section 9). It is not
called a Hub because the family already has two: the AI Hub and the Quillin Hub.

## 2. The promise

1. **A new app appears without a new QuillVille.** The list of apps is data,
   published and signed, not code. When the family gains an app, its row is
   added to the published catalogue and every copy of QuillVille shows it the
   next time it checks -- with its name, what it does, and a working Install.
2. **Nothing it shows is a guess.** "Installed", "Running" and "Update
   available" are read from the computer and from the release, never assumed.
   When QuillVille cannot tell, it says it cannot tell.
3. **It is safe to trust.** A catalogue that is not signed by the family's key
   is ignored. QuillVille runs only release assets from the family's own
   repository, checked against their published digest, and only launchers it
   found inside the folder the app's own installer registered.
4. **It works offline.** The catalogue it last verified, and failing that the
   one built into it, is always there. Offline, it still opens every installed
   app and says plainly that it could not check for updates.
5. **It is quiet.** It speaks outcomes the screen reader cannot know -- an
   install finished, two updates are ready -- and nothing the screen reader
   already says (GATE-13).

## 3. Identity

| Item | Value |
|---|---|
| Display name | QuillVille |
| App key / tag key | `quillville` |
| Module | `quill.apps.quillville` (mixins `quill/apps/quillville_*.py`) |
| Core package | `quill/core/quillville/` (no `wx`, strict-typed) |
| Launcher | `QuillVille.exe`, AppUserModelID `CommunityAccess.QuillVille` |
| Release assets | `Quill-QuillVille-Setup-<ver>.exe`, `Quill-QuillVille-Portable-<ver>.zip` |
| Tag | `quill-quillville-v<ver>` (the family rule in `quill/core/release_tags.py`) |
| Single-instance slot | `quillville` |
| Packaging shell | `standalone/quillville/` (no feature code) |
| First version | 1.0.0 |

## 4. The catalogue

### 4.1 Where it lives

`https://community-access.github.io/quill/updates/quillville-catalog-v1.json`,
built by `scripts/build_quillville_catalog.py` from the release catalogue
(`quill/core/release_catalog.py`) and the authored app descriptions in
`quill/core/quillville/app_descriptions.json`, and published with the site.
It carries an Ed25519 signature made with the same key as the update feed
(`quill/core/feed-pub.key`). The site deploy (`.github/workflows/github-pages.yml`)
signs it in the protected `release-feed-signing` job whenever the committed
copy is not already signed, and refuses to publish a copy that does not verify;
every feed pull request (release-feeds, promote-release, release-feed-batch)
rebuilds and signs it, because a feed change can light or darken a house.

### 4.1a The signs (which apps are offered)

Nobody switches an app on by hand (owner decision, 2026-12-23). An app is
**lit** -- offered to everyone -- only when every sign is present, read from
the tree by `quill/core/quillville/signs.py`:

| Sign | Read from |
|---|---|
| A door | its v2 feed verifies and offers a release (Stable, else Beta) with a Setup `.exe` or portable `.zip`, each with an `https` address and a SHA-256 |
| A signed door | that release is on Stable (promotion P5: Stable is never unsigned), or every file names its Authenticode subject |
| A house number | the release's tag is the app's own for that version, not ahead of its version constant |
| A welcome mat | `docs/release/whats-new/whats-new-<app>-<ver>.md`, a user guide and a key card |
| The guest book | `docs/qa/signoffs/<app>-<ver>.md` saying `Result: pass`, with tester, screen readers and date |
| A front gate | an installer script with its own `AppId` |

The signed door also says who signs the files: each file's
`authenticode_subject` when the feed names one, otherwise the family's own
subject, `FAMILY_PUBLISHER` (`CN=Jeffrey Bishop`, `docs/code-signing.md`).
`signs.publisher_for` is what an install compares the downloaded installer's
signer with (section 6).

`wave="held"` in `release_catalog.py` is a veto only: it keeps a ready app
dark and can never light one. `scripts/build_quillville_catalog.py` writes
what it read to `quill/core/quillville/signs.json` (shipped, so the built-in
list agrees) and gives each row `lit` and, when dark, `missing_signs`;
`--check` fails the build when either file disagrees with the tree. Three
Stable releases published before the paperwork signs existed (Radio 3.0.4,
QUILL Lite 1.1.2, Weather 3.1.1) are excused that paperwork for that exact
version only, in a table that may only shrink.

#### Apps released from a repository of their own

An app whose code and releases live outside this repository (the first is
Perspective Meetings, `Community-Access/perspective-meetings-windows`) is a
row of `EXTERNAL_PRODUCTS` in `quill/core/release_catalog_external.py`, never
of `PRODUCTS`, so no family build, version or sibling gate looks for its
source here. The row names its repository, tag prefix (`v`), asset pattern
(`Perspective-Meetings-{version}-{kind}`, where kind is `setup.exe` or
`portable.zip`), checksum file (`SHA256SUMS.txt`), the version QUILL has
prepared for, its installer `AppId`, and where QUILL hosts its documents
(`docs/site/docs/perspective-meetings/`). Its signs are read by
`read_external_signs`:

| Sign | Read from |
|---|---|
| A door, a signed door | its own v2 feed, exactly as for a family app (the feed is QUILL's, listed from its repository's release) |
| A house number | the feed's tag is `v<version>`, the version is not ahead of the row's, and every file is named by the asset pattern |
| A welcome mat | the hosted `WHATS-NEW.html` names the version in a heading; the hosted `USER-GUIDE.html` and `KEYBOARD-REFERENCE.html` exist |
| The guest book | `docs/qa/signoffs/<app>-<ver>.md`, the family's own sheet |
| A front gate | the row's `AppId` is a GUID |

### 4.2 Shape

```json
{
  "schema": 1,
  "generated_at": "2026-12-09T00:00:00Z",
  "min_quillville": "1.0.0",
  "apps": [
    {
      "key": "radio",
      "name": "Quill Radio",
      "summary": "Listen to radio stations, podcasts and NOAA weather radio.",
      "description": "Longer paragraph ...",
      "tasks": ["listen to the radio", "record a station", "..."],
      "category": "Listen",
      "order": 20,
      "lit": true,
      "missing_signs": [],
      "asset_prefix": "Quill-Radio",
      "tag_key": "radio",
      "launcher_exe": "QuillRadio.exe",
      "launcher_aliases": ["Quill Radio.exe"],
      "portable_dir": "QuillRadio",
      "uninstall_display_name": "Quill Radio",
      "ipc_slot": "radio",
      "user_guide_url": "https://community-access.github.io/quill/docs/radio-userguide.html",
      "min_quillville": "1.0.0"
    },
    {
      "key": "perspectivemeetings",
      "release_repo": "Community-Access/perspective-meetings-windows",
      "asset_pattern": "Perspective-Meetings-{version}-{kind}",
      "uninstall_key": "{BCB09648-4E72-4267-85E8-06BCE475AB6C}_is1",
      "launcher_exe": "Perspective Meetings.exe",
      "portable_dir": "Perspective Meetings",
      "...": "the other fields as above; module, ipc_slot and tag_key are empty"
    }
  ],
  "news": [
    {"id": "2026-12-08-quillmas", "kind": "news", "date": "2026-12-08",
     "title": "...", "summary": "...", "body": "...

...",
     "url": "https://community-access.github.io/quill/news/2026-12-08-quillmas.html",
     "more_url": "https://...", "show_in": ["quillville", "family_news"]}
  ],
  "signature_ed25519": "<base64 over the canonical JSON without this field>"
}
```

### 4.2a Update notes

When an installed app has an update, QuillVille shows what changed in every
version newer than the installed one, up to the newest on the person's
channel for that app (Stable, or Beta when they chose it), newest first, in
one read-only box: each version is a heading line, `Version 3.2.0, released
23 December 2026`, then its notes. A version with no notes says `No notes
were published for this version.` It is shown in three places:

* the Apps page's **Update notes** box (Alt+E), for the selected app;
* **Apps > Update Notes for This App** (Ctrl+Shift+N; command id
  `quillville.app_whats_new`, kept from the old What's New for This App so a
  rebinding survives), a report window with Copy; with nothing installed it
  lists every version;
* **Update** (the button, Ctrl+U, Enter on the primary action): the same text
  in a question window with **Update** (the default) and **Cancel** before
  anything is downloaded. Cancel says "<app> was not updated." The
  close-the-running-app question comes after it, and Update All asks neither.

**The source is the signed feed, through the signed catalogue.** Each app's
v2 feed carries every build's `notes_summary` (4000 characters at most,
written by `publish_release.py` from the release notes or the changelog
roll-up). `scripts/build_quillville_catalog.py` reads each feed that verifies
against the bundled key and copies, per app, up to 30 listed, unrevoked
builds -- one per version, the build number dropped -- into the row's
`release_notes`:

```json
"release_notes": [
  {"version": "3.1.1", "published_at": "2026-12-15T14:35:14Z",
   "channels": ["beta", "stable"], "notes": "What's new since 3.1.0 ..."}
]
```

The catalogue is signed, so QuillVille makes no call of its own for notes,
and the release-feeds workflow, which rebuilds the catalogue after every feed
change, keeps them current. The built-in list carries none (they would be
stale the day it shipped). The versions themselves are still the ones
QuillVille can install for this edition (`fetch.release_notes_since` over the
releases listing); only the words come from the catalogue. The GitHub release
`body` in that listing is never shown: nothing signs it.

An app released from a repository of its own (Perspective Meetings) has the
same source: when the release-feeds workflow lists one of its releases,
`publish_release.py` downloads its files, checks them against the release's
`SHA256SUMS.txt`, GitHub's digests and the Authenticode signature, and writes
the release's text as that build's `notes_summary` in QUILL's signed feed.
Until `perspectivemeetings.json` is published there are no signed notes for
it -- and it is not lit either, since a signed feed is one of its signs.

`release_notes` is a new field in schema 1, not a new schema: every reader
ignores fields it does not know, and `tests/unit/release` proves the
2026-12-09 reader that Weather 3.0.2-3.1.1 and Scan 1.0.0-1.2.0 carry reads the
published catalogue unchanged. The What's New page keeps its own
`whats_new_from` floor (section 8); update notes are separate from it.

### 4.2b The roster in a release build

In a release build (`QUILL_DEV_BUILD` unset) an app is listed only when it is
on `roster.OFFERED` and its signs lit it, and it appears nowhere else either:
not in the list in any view, Find the Right App, the status bar counts and App
cell, What's New, or Notifications -- a message targeted at an installed dark
app does not reach QuillVille, because its audience speaks only for listed
apps. A development build lists every app with the signs it still lacks.
`test_a_release_build_shows_a_dark_app_nowhere` and
`tests/unit/core/quillville/test_quillville_roster_pins.py` pin this.

The roster is enforced when the catalogue is built, not by the client:
`signs.read_signs` makes an app off the roster dark, the builder writes that
`lit` into `signs.json` and the published catalogue, and `--check` (the
pre-commit hook, the Pages deploy and the release-feeds workflow) fails on any
disagreement with the tree. A running QuillVille takes `lit` from the verified
catalogue -- a remote row that says `lit: true` wins over the built-in `false`
in the field-by-field merge, and a remote-only row that says it is listed --
without consulting `OFFERED` again. That is what lets a new app be offered
without a new QuillVille, and it means only a catalogue signed with the
family's feed key (the protected signing job) could light an app the roster
does not name. A message not targeted at any app is authored text and is
shown whatever it names.

The roster itself is data: the sorted `offered` list in
`quill/core/quillville/offered.json`, which ships with every QuillVille.
`roster.py` loads it and refuses a key the release catalogue does not know, a
duplicate or a list out of order; so does the catalogue builder, which will
not write from such a roster.

#### How to offer an app

The owner offers an app, or withdraws one, without building a new QuillVille:

1. On GitHub, open **Actions**, then **QuillVille: offer an app**, then **Run
   workflow**.
2. Choose the app, choose **offer** (or **withdraw**), optionally type a
   reason, and run it.
3. The workflow changes `offered.json`, rebuilds the catalogue
   (`scripts/build_quillville_catalog.py`, via `scripts/quillville_offer.py`)
   and opens a pull request titled "QuillVille: offer *App*". Its description
   says whether the app will be lit or lists the signs it still lacks, so a
   house that will stay dark is visible before anything ships.
4. Merge the pull request. It is an admin merge: a pull request opened with
   the workflow's token does not run the required checks, and `main` needs a
   code owner's review, so the workflow does not ask for auto-merge.
5. The Pages deploy starts by itself. Approve its one `release-feed-signing`
   run, which signs the catalogue. Every running QuillVille reads it at its
   next check.

Withdraw is the reverse and, like offering, changes only the roster: never an
app's own update feed, release channels or Check for Updates. By hand, the same
change is the key added to (or removed from) `offered.json`, then
`python scripts/build_quillville_catalog.py`.

### 4.3 How a copy of QuillVille decides what to show

1. Fetch the published catalogue (an explicit Refresh, or the background check).
2. Verify its signature. A missing or bad signature, a `schema` it does not
   know, or malformed JSON: reject it, keep what it had, and say "The app list
   could not be checked" in the status bar.
3. Merge: the verified remote catalogue wins field by field over the built-in
   one (generated from the same sources at build time, so a fresh install
   works with no network). An app only the remote knows is shown, marked
   **New** until it has been seen once.
4. An app whose `min_quillville` is newer than this QuillVille is listed, but
   its actions say "Update QuillVille to install this app" -- never a broken
   button.
5. Dark apps (`lit: false`) are shown only in a development build, with their
   `missing_signs` in the status sentence ("Not released. Missing: a
   screen-reader sign-off for 2.0.0."). On each check QuillVille also looks at
   the signs it can see from here: a lit app whose release is gone from the
   listing, or carries no digest, goes dark. Not installed, it leaves the list;
   installed, it stays and says "Updates for Quill Radio are not offered right
   now: its download is not available. Nothing on your computer was changed."
   An explicit Refresh says that sentence once; a background check says
   nothing.
6. Cache the verified catalogue in the data folder.

### 4.3a Messages

The catalogue's `news` are the family's messages, authored in
`quill/core/quillville/news.json` (its `_about` field is the authoring note;
`quill/core/quillville/news_schema.py` is the schema, and
`tests/unit/core/quillville/test_quillville_news_authoring.py` its gate).

* **Kinds.** `news` is listed and never shown unasked. `tip` is listed and
  marked "Tip", but never counted as new, never written to the Notifications
  list and never shown unasked, and it needs no end date. `notice` is shown
  once, in a window, and `urgent` is a notice that also raises one Windows
  notification; both must end. A copy that meets a kind it does not know
  drops that one message, with a log line, and keeps the rest of the
  catalogue.
* **The whole message.** `summary` (at most 300 characters) is required,
  because copies built before `body` existed show only that. `body` is the
  whole message: plain text, at most 4000 characters, paragraphs separated by
  a blank line (`"

"` in JSON), no HTML and no `<` or `&`. Every window
  that shows a message shows its title, its date and then its body (the
  summary when there is none) in one read-only box, so the arrows read all of
  it; that includes the one-time window for a notice or an urgent message.
* **Every message is online too.** The build writes one page per message,
  `docs/site/news/<id>.html`, from the same title, date and body, and an
  index of them all, `docs/site/news/index.html`, newest first;
  `build_quillville_catalog.py --check` fails when a page differs from
  `news.json`. A message's `url` is always its own page (the author does not
  write one), so Open in Browser, Open Details and Read Online are always
  there. `more_url` is an optional second link (an app's page, a download),
  shown on the page and in the app as **More Information**; a message
  without one has no such button.
* **Where.** `show_in` (`quillville`, `family_news`) says where a message may
  be shown; an item without it is legacy, Family News only.
* **Older copies.** Their parser ignores fields it does not know and every
  kind, so a tip reads there as plain news and a message with a body shows
  its summary; `tests/unit/release/test_quillville_news_readers.py` holds a
  frozen copy of that parser to it.

### 4.4 What a catalogue can never do

Field values are validated before use. `launcher_exe` and its aliases must be a
bare file name ending `.exe` with no separator; `asset_prefix` is letters,
digits and hyphens; every URL is `https://`. A catalogue cannot name a program
to run, only a file name QuillVille then looks for inside the app's own
registered install folder or portable folder.

`release_repo` must be a repository of the `Community-Access` organisation
(`Community-Access/<name>`, no `..`); `asset_pattern` is letters, digits and
hyphens ending `-{version}-{kind}`; `uninstall_key` is a braced GUID followed
by `_is1`. A remote catalogue therefore cannot send QuillVille to a
repository outside the family, nor make it download a file whose name the
pattern does not produce, and the download is still checked against the
listing's digest and Authenticode before anything runs.

## 5. What is on this computer

For each app QuillVille resolves, in order:

* **Installed copy.** The Windows Uninstall key named `uninstall_key`, when the
  row has one (an Inno `AppId` key survives a renamed product), else the key
  whose `DisplayName` matches `uninstall_display_name` (Inno's default
  `<name> version <x>` included; HKCU then HKLM, 64- and 32-bit views): its
  `InstallLocation`, `DisplayVersion` and `UninstallString`. Then the shared
  runtime's registrations (`runtime_refs`), then a portable sibling folder next
  to QuillVille's own.
* **Launcher.** `launcher_exe` (or an alias) inside that folder, and it must
  exist. From source, `python -m <module>`.
* **Running.** Whether the app's single-instance slot is held by a live
  process -- probed without claiming it. An app released from its own
  repository may name its mutex differently: Perspective Meetings holds
  `PerspectiveMeetings-` plus the first 20 hex digits of the SHA-256 of the
  user name, which QuillVille opens but never creates.
* **Available version.** The newest release in the one shared repository with
  an asset for this app and this edition (installer or portable), from a
  single releases listing shared by every row. An app with `release_repo` is
  read from that repository's own listing instead (one request per
  repository, not per row), matching exactly the file its `asset_pattern`
  names; a repository that cannot be read leaves its apps "could not check",
  never "not offered". Its portable copy gets the family's
  `quill-app-version.ini` written beside it on install, since its own build
  writes none.

Each row resolves to one state: *Not installed*, *Installed*, *Update
available*, *Running*, *Working* (an install or update in progress), or
*Needs a newer QuillVille*.

## 6. Actions

| Action | What happens |
|---|---|
| Open | Starts the app's launcher; a running app comes to the front (its own single-instance handling). |
| Install | Resolves the asset (installer for an installed QuillVille, portable zip for a portable one), downloads it with progress over the verified path the self-updater uses, checks its digest, then runs the installer or extracts the zip beside QuillVille. Before an installer runs, Windows is asked (`WinVerifyTrust`, `quill/platform/windows/authenticode.py`) whether its Authenticode signature is valid and signed by `signs.publisher_for` the app; anything else deletes the download and says "QUILL Scan was not installed: the download could not be verified. Nothing on your computer was changed." A Beta or Dev build with no signature at all runs on its digest, because those builds are never signed (`code_signing.signing_refused`); a signature one does carry must still be valid and the family's (`quill/core/quillville/install_trust.py`). A portable zip's programs are unpacked to a staging folder beside the download and every one is asked the same question before the zip is put in place: each `.exe` and `.dll` must be the publisher's (a Microsoft-signed runtime `.dll`, and a vendor tool under `tools/copilot`, `tools/codex` or `tools/nodejs`, keep their makers' signatures), and any other program file may be unsigned but never broken (`quill/core/updater/signature_policy.py`, the same rule QuillVille's own Check for Updates uses). |
| Update | The same, for a newer version. First the update notes (section 4.2a) with Update and Cancel; then, if the app is running, "Quill Radio is open. Close it and update?" |
| Update All | Every row with an update, one after another, with one summary at the end: "Updated 3 apps. Quill Cast could not be updated: ...". |
| Repair | Reinstalls the version that is installed. |
| Uninstall | Confirms, then runs the registered uninstaller -- only an `unins*.exe` inside the registered install folder. A portable app is removed by deleting its folder after a second confirmation that names it. |
| Update Notes | The selected app's signed notes for every version newer than the one installed (section 4.2a). |
| User Guide | Opens the app's guide in the browser. |
| Start with Windows | QuillVille itself only (Options > Start QuillVille with Windows). Each app's own startup helper registers the process that calls it, so QuillVille cannot register another app's launcher; each app keeps its own setting. |

Every long action runs on the task manager, reports progress in the status bar
and the row, and ends with one spoken sentence.

## 7. Find the right app

A search field at the top of the window: "What do you want to do?". Typing
"record a podcast" or "read a scanned letter" ranks apps by their `tasks`
phrases and summaries (offline, no AI, no network) and selects the best match,
whose row says why: "Quill Studio: record and edit audio". It also filters the
list by name, so it doubles as an ordinary search.

## 8. The window

* **Menu bar:** File, View, Apps, Tools, Options, Help. Every command has a
  key (rule 8), from `APP_KEYMAPS["quillville"]`.
* **Main area:** a notebook with three pages.
  * **Apps** -- the search field, the app list (columns: Name, Status,
    Installed, Available) and, below it, the selected app's description and
    its update notes (section 4.2a), with buttons for the primary action (Open, Install or Update, whichever the
    state calls for) and User Guide. Enter opens, Delete uninstalls (after
    confirmation), Applications key / Shift+F10 gives every action.
  * **What's New** -- the releases QuillVille offers, newest first.
  * **Notifications** -- the family's messages for this computer (section
    4.3a), its tab saying how many are new; the selected message in full
    below the list, with Open in Browser and, when it has one, More
    Information.
* **Status bar:** the selected app; a download in progress; how many updates
  are ready; how many apps are installed; how many messages are new; when the
  list was last checked. F6 moves into it, Shift+F6 reads it, and View >
  Status Bar shows or hides it.
* **Tray:** QuillVille can run in the notification area to check for updates
  in the background (default every 12 hours, only when Options > Check for
  Updates Automatically is on, which it is by default). When updates are
  found the tray says so once; with Options > Install Updates Automatically
  (off by default) it installs them for apps that are not running.
* **F1:** every window answers with its authored purpose and the focused
  control's help (GATE-QUILLVILLE-HELP).

## 9. The rest of the family

* There is no "Open QuillVille" row in the other apps. The family's QuillVille
  menu was removed on 2026-12-01 (#3956) and
  `tests/unit/apps/test_no_quillville_launcher.py` keeps it removed; this spec
  does not bring it back.
* QuillVille manages its own updates like every app (Help > Check for
  Updates), and does not list itself among the apps. It has its own updater
  profile (`own_feed=True` in `release_catalog.py`, while it is still held),
  so its check reads its own signed `updates/v2/quillville.json` and falls
  back to the GitHub listing only while that feed is not published. Un-holding
  it is what lets the feed tools, Dev builds and sibling offers see it.
* Release Channel is in the Help menu, through the family's shared helper.

## 10. Family tools

* **Back Up Family Settings** writes one zip of the settings of every app in
  the data folder (not caches, logs or recordings); **Restore Family Settings**
  reads it back after confirming which apps it will touch and with every app
  closed. Secrets protected by Windows (DPAPI) are left out and the backup says
  so, because they cannot be read on another computer.
* **Check the Family** reports, per installed app, whether its launcher is
  present, its version, and whether it is registered with the shared runtime --
  as a readable report that can be copied for support.
* **Open the Data Folder.**
* **Emergency Removal** (Ctrl+Shift+X) explains the family's removal tool
  (`tools/QuillRemovalTool.ps1`, `docs/emergency-removal.md`) in a read-only
  box, then offers Run the Tool, Read the Guide and Close. QuillVille ships an
  Authenticode-signed copy in its own `tools` folder (the site's signed copy,
  `docs/site/tools/`, kept current by `scripts/sign_removal_tool.py check`).
  Run the Tool asks Windows whether that copy is signed by the family's
  publisher, refuses it in one sentence otherwise (a Dev build may run an
  unsigned copy), starts it as `powershell.exe -NoProfile -ExecutionPolicy
  RemoteSigned -File <copy>` in a console of its own through
  `safe_subprocess.start_console_safely`, and exits, because the tool may
  remove QuillVille. Check the Family's intro points to it.

## 11. Network

Three outbound calls, each an entry in the network egress audit: the catalogue
fetch (GitHub Pages), the releases listing (GitHub API, shared with the
updater; one more listing per repository an app is released from, through the
same call site) and the asset download (the updater's existing path). The background
check makes the first two only when the setting is on. QuillVille listens on
nothing.

## 12. Out of scope for 1.0

Installing apps on macOS; third-party apps in the catalogue; delta updates.
