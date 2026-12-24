# The upgrade-path contract

Every build we have shipped must be able to reach the newest release. This
document says what that takes, rule by rule, and a gate holds the rules:
GATE-UPGRADE, `tests/unit/release/test_upgrade_paths.py`, which is also the
`upgrade-paths` row of `python -m quill.tools.platform_report`.

The owner's requirement (Jeff, 2026-12-23): "we need to be careful about older
builds and allow them to get newer versions." QuillVille launches straight to
Stable with Perspective Meetings, Quill Weather and QUILL Player. QUILL Scan,
QUILL Cast and Quill Radio follow, then Quill Converter and QUILL Transcribe.
None of those releases may strand a copy that is already installed.

Installed copies cannot be changed. When a release and an old reader disagree,
the release is wrong. That is why the gate tests today's publisher against
frozen copies of the old readers rather than against today's reader.

## What is installed today

This was captured on 2026-12-23 from the releases of `Community-Access/quill`
and the code at each tag (`git show <tag>:<path>`). The full table, with every
version, is `tests/unit/release/fixtures/shipped_update_readers.json`.

| App and versions | Where it looks | Signature | Picks | File names it needs | What it runs |
| --- | --- | --- | --- | --- | --- |
| Quill Radio 3.0.1-3.0.4 | GitHub releases API, first page (30), no paging | None. GitHub's per-asset SHA-256 when present (fail-open) | The **first** non-prerelease in listing order whose assets start `Quill-Radio` | `Quill-Radio-Setup-Shared-<v>.exe`, `Quill-Radio-Portable-<v>.zip` | Setup with `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART` (elevated), or robocopy of the zip |
| QUILL Lite 1.0.0-1.1.2 | The same reader | The same | The same, prefix `QuillLite` | `QuillLite-Setup-Shared-<v>.exe`, `QuillLite-Portable-<v>.zip` | The same |
| Quill Weather 3.0.0 build 1 to 3.2.0 build 1 | `https://community-access.github.io/quill/updates/v2/weather.json` and `.sig`. Only on HTTP 404, the paged GitHub reader | Ed25519 over the exact bytes, under the one bundled key `qg3CgfxI…ywLY=` (key id `quill-feed-2026`); fail-closed; the sequence never goes down; refused once `expires_at` has passed | The highest version listed on its channel | The feed gives full URLs. They must be `https://github.com/.../releases/download/...`, with a 64-hex `sha256` and a `size` | Setup with `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CHANNEL=<c> /LOG=...` (not elevated), then a 120-second health check; or a folder swap of the zip |
| QuillVille 1.0.0 build 1 | The same v2 reader as Weather, on `updates/v2/quillville.json` | The same | The same | The feed gives full URLs, as for Weather: `Quill-QuillVille-Setup-<v>.exe`, `Quill-QuillVille-Portable-<v>.zip` | The same as Weather |
| QUILL Scan 1.0.0-1.1.0 | Nothing: there is no update check | — | — | — | The person reinstalls by hand |
| QUILL Scan 1.1.1-1.2.0 | GitHub releases API, `per_page=100`, up to 3 pages (300). It never reads a v2 feed | GitHub's per-asset SHA-256, required for Install and restart | The highest version visible on Stable | `QuillScan-Setup-<v>-x64os.exe`, `QuillScan-Portable-<v>-amd64.zip` | Setup quietly, or the zip |
| Perspective Meetings 2.0.0, and 2.1.0 downloaded before its 2026-12-24 refresh | Nothing: there is no update check | — | — | — | The person reinstalls by hand |
| Perspective Meetings 2.1.0 (released from its own repository) | `https://community-access.github.io/quill/updates/v2/perspectivemeetings.json` and `.sig`, redirecting only to `quillforall.org`. On 404 it says no list is published yet | Ed25519 over the exact bytes under the same pinned key (`quill-feed-2026`), checked with its own code; fail-closed; the sequence never goes down; refused once `expires_at` has passed; at most 1 MiB | The highest version on **Stable**, fixed in the build, with a file of its edition's kind; an entry is used only when `revoked` is exactly `false` | Full URLs from the feed, only under `https://github.com/Community-Access/perspective-meetings-windows/releases/download/<tag>/`, tag `v<number>`, with a 64-hex `sha256` and a `size`: `Perspective-Meetings-<v>-setup.exe`, `Perspective-Meetings-<v>-portable.zip` | Nothing: the verified file is saved in Downloads and the person runs it |
| QUILL 0.1-0.9.0 Beta 3 (pre-releases) | `updates/.quill-update-feed-v1.json` (404 on the live site), then the GitHub releases API, first page only | The v1 manifest is HMAC/Ed25519 when served; nothing on the GitHub path | The highest `v<number>` tag of **any** app on the page; sibling tags read as 0.0.0 | Any `.exe` in that release | Runs the downloaded Setup |

How each one ranks versions:

- **The first-page readers** (Radio, Lite and QUILL 0.x) use the old
  `_version_tuple`. A `-build.N` suffix reads as a Beta of the same number:
  `3.2.0-build.1` is newer than `3.1.x` and older than plain `3.2.0`.
- **The first-page readers cannot read a `+` in a tag.** For example,
  `quill-radio-v3.2.0+1` reads as 0.0.0.
- **Weather and Scan** use `quill.core.versioning`, which counts build
  numbers.
- **Perspective Meetings 2.1.0** uses its own `version_key`, which orders
  dev, alpha, beta, rc and final the same way and reads a plain `v` tag. Its
  releases carry no build number.

`quill/core/versioning.py`, `quill/core/release_tags.py`,
`quill/core/updater/feed.py`, `quill/core/updater/policy.py` and
`quill/core/feed-pub.key` are byte-identical from
`quill-weather-v3.0.0-build.2` through `quill-weather-v3.2.0-build.1` and on
main. At `quill-weather-v3.2.0-build.1`, `updater/channels.py` waits longer for
its file lock and `updater/feed_fetch.py` also reports setup-only builds to a
portable copy; what either accepts, ranks or offers is unchanged, so 3.2.0 is
on the same row. QuillVille 1.0.0 build 1 runs the same shared updater
(`quill/core/updater` and `quill/ui/updates`, byte-identical at
`quill-quillville-v1.0.0-build.1`) on its own profile, so its row names the
same frozen reader rather than a copy of its own.

**The version a copy reports is not always its own.** An installed shared-runtime
app runs its code from the newest runtime on the computer, so it may report that
runtime's constant:

- Radio 3.0.x on a QUILL Lite 1.1.0 runtime says **3.1.0**.
- A portable Radio 3.0.4 says 3.0.3.

The table records the highest number each range can report (`reports_up_to`),
and the next release must be above it.

There is no installed copy yet of QUILL Player, QUILL Cast, Quill
Converter, QUILL Transcribe or QUILL Audio Studio. A Dev build in the rolling
`dev-builds` release is a developer copy and is not covered.

Perspective Meetings is released from its own repository
(`Community-Access/perspective-meetings-windows`), and QUILL lists those
releases in `updates/v2/perspectivemeetings.json` with
`publish_release.py --existing`. Its 2.1.0 copies read that feed, so the feed,
its key and the names it lists fall under this contract; its tags, installer and
file names are that repository's. Its reader is not the v2 feed reader Weather
runs: it is its own code, with a different download repository, tag shape, size
limit and comparer, so it is frozen separately.

## The rules

### 1. Every format a shipped build reads stays published, signed with the key it pins

- **The GitHub listing.** Each app's releases stay ordinary, non-draft GitHub
  releases of `Community-Access/quill` with the app's own files attached.
- **The Stable flag.** A Stable build's own release is not a prerelease. The
  rolling `dev-builds` release stays a prerelease.
- **The v2 feeds.** `updates/v2/<app>.json` and `.sig` stay at
  `https://community-access.github.io/quill/updates/v2/`.
  - Today that URL answers 301 to `quillforall.org`, which the readers follow.
    The redirect, or GitHub's own hosting, must keep working.
  - Each feed is signed with `quill-feed-2026`, the key in
    `quill/core/feed-pub.key`, over the exact bytes served.
  - Each feed stays under 4 MiB.
- **Expiry.** A v2 feed is re-signed before its 90-day `expires_at`. An expired
  list stops every Weather copy, with no fallback.
  - `scripts/feed_tool.py refresh` and the `release-feeds.yml` workflow do this.
  - `platform_report` warns 14 days ahead.
- **Sequence.** The `sequence` number only goes up.
- **One bad entry rejects the whole list.** The list is refused if any release
  in it has a version that does not parse, an asset without a 64-hex SHA-256, an
  asset URL that is not HTTPS, or a data-format value that is not a number. That
  holds even for an old or withdrawn release. `validate_feed` and GATE-FEED run
  before any feed lands.
- **No deadline yet.** These obligations last as long as a row in the table
  names the reader. No row has an end date yet, so there is no deadline. See
  rule 9.

### 2. An app's file names never change

The installer and portable names in the table are what the installed copies
search for:

- the asset prefix, matched case-insensitively at the start of the name;
- `-setup-` with `.exe`, or `-portable-` with `.zip`;
- for Scan, the machine after the version.

So for every app that has shipped:

- `OutputBaseFilename` in its `.iss` and the zip name in its
  `build_release.ps1` stay as they are.
- No other app may take a name that begins the same way. Such an app would be
  offered to those copies as their own update.
- `publish_release.py --dist` must find the files under those names.

### 3. Versions stay comparable by every shipped comparer

- A tag is `quill-<app>-v<number>-build.<N>`, or `v<number>-build.<N>` for QUILL.
  - It never contains a `+`.
  - The app key in a tag never changes, and QUILL Lite keeps `quill-lite-v`.
  - Only QUILL itself may use a bare `v<number>` tag. A sibling release under
    one would be offered to QUILL 0.x copies as a QUILL update.
- **The next release of an app must be numbered above everything its installed
  copies can report**, `reports_up_to` in the table. For Quill Radio that means
  at least 3.1.1, because of the Lite 1.1.0 runtime. Radio's source says 4.0.0.
- **A rebuild of a number already shipped is a known gap.** The first-page
  readers see `3.0.4-build.1` as older than `3.0.4`, so a rebuild (`+2`) of the
  newest number reaches copies on older numbers but not copies on that number.
  Those copies are reached by the next number, which counts as their stepping
  stone. Where a fix matters, give it a new number rather than a new build.
- **The feed's `version` equals the installer's `version_build`**, with the
  build. The update helper's health check waits for `started-<version>.ok`
  under that exact version and undoes the update when it does not appear.
- **Stable takes only final numbers.** `promotion_checks` P4 enforces this. So
  a Stable build always has a release of its own and is never only a file in
  `dev-builds`.

### 4. The newest release is always reachable from every older range

It must be reachable directly, or through one stepping-stone release that is
itself reachable directly.

- **For the first-page readers:**
  - The app's newest Stable release stays among the newest 20 releases of the
    whole repository. `feed_publish.PAGE_BUDGET` sets that number, and
    `publish_release.py` and `promote_release.py` (P14) refuse to go past it.
    Deleting superseded Beta release objects, and keeping their tags, makes
    room.
  - Nothing may create, after an app's newest Stable release, a non-prerelease
    release that carries that app's files under a lower number. These readers
    take the first Stable release in listing order, not the highest number.
- **For the paged readers:** the newest Stable release sits within
  `PAGED_BUDGET` (290) of the 300 they read.
- **For QUILL 0.x:** QUILL is deliberately not held to the one-page budget (see
  `tests/unit/scripts/test_release_page_budget.py`). A 0.x copy sees QUILL 1.0
  only while QUILL 1.0's release is among the newest 30. Publish QUILL 1.0
  before a batch of sibling releases, not after one.
- **For QUILL Scan 1.0.0 to 1.1.0,** which have no update check, reaching the
  newest release means downloading it by hand. Their reach is the download page
  and the release notes.

### 5. What an old updater runs must still install

- **The installer takes old updaters' arguments.** Every installer accepts
  `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART`, and `/CHANNEL=` and `/LOG=` when
  they are given. These are Inno Setup's own flags, plus `{param:CHANNEL|}` in
  `installer/shared-runtime.iss`.
- **A missing `/CHANNEL=` means Stable.** Radio and Lite never pass it. Their
  installer infers Stable from an `AppVersion` with no `-`, so a final build's
  `AppVersion` stays plain, with the build passed separately as `AppBuild`.
- **The installer brings its own runtime.** Every shared-runtime installer
  carries the runtime (`#include installer\shared-runtime.iss`) and installs it
  when the one present is older. No update may depend on a runtime the person
  has to install separately.
  - An old Radio 3.0.x or Weather 3.0.x copy that runs the new Setup gets the
    new runtime from the Setup itself, in `Runtime\3.14`.
  - The old `Runtime\3.13` is kept for as long as any installed app still needs
    it.
- **Each app keeps its `AppId`**, so the new Setup upgrades the old install in
  place.

### 6. A shared runtime may not move an app's version past its own Stable

The version an app reports must never be above the newest release it has been
offered, or that copy stops being offered its own updates. That can happen in
two ways:

- **The runtime carries every app's code.** A Stable installer of one app, such
  as QUILL Player, puts its sibling apps' code and version constants on every
  computer it reaches. A copy that reads its version from the runtime's constant
  then reports the source's next, unreleased number.
- **The fix is the app-own-version change,** which reads the version from the
  app's own `quill-app-version.ini`. It protects only the copies whose runtime
  already contains it. So a Stable runtime must either come from a tree where
  that change has landed, or carry no sibling version above that sibling's
  newest Stable.

`promotion_checks` P7 was written for this. It compares each version a build
carries with that app's newest build on the channel. It checks nothing yet,
because `publish_release.py` never fills in `carries`. See "Breaks and risks
found".

### 7. QuillVille's own updater follows the same rules

- **Its first public release adds a row** to the table, naming its reader.
  QuillVille 1.0.0 build 1 did: it reads the v2 feed, `updates/v2/quillville.json`,
  with the shared `v2-feed` reader.
- **Its file names fall under rule 2.** Its installer is
  `Quill-QuillVille-Setup-<v>.exe`, not `-Setup-Shared-`.
- **Its catalogue falls under rule 1.** That catalogue is
  `updates/quillville-catalog-v1.json`.
- **Its own Authenticode checks may not stop it updating.** They come from the
  QuillVille self-update trust change, and they decide what a *new* build will
  accept. Beta and Dev builds are never signed, so checks that require a
  signature on every download would leave a Beta copy unable to take the next
  Beta. They must follow the signing rule: Stable signed, Beta and Dev not.

### 8. Adding a format, rotating a key

- **A new feed format is published beside the old one, never instead of it.**
  The same release writes both, from the same data.
  - The old format keeps being written and signed until its written end date
    (rule 9).
  - A new format gets a new file name or folder, `updates/v3/`. A v2 reader
    refuses any `format` it does not know, so v3 data in `updates/v2/<app>.json`
    would stop every v2 copy.
  - Fields may be added to v2 freely. Every v2 reader ignores keys it does not
    know.
- **A key rotation overlaps.**
  - A release adds the new key to `quill/core/feed-pub.keys`, one key per line.
    That file has been read since v2 began.
  - The feeds then carry two `sig:` lines, old key and new, for as long as any
    row names a build that trusts only the old key.
  - The old key is dropped from the sidecars only on that row's end date.
  - Every shipped v2 reader accepts any one of several `sig:` lines; the gate
    tests that.
- **A file name, a tag shape or a version spelling is never changed in place.**
  A change is a new thing, added beside the old one under rule 9.

### 9. Retiring a reader needs a written end date

A row leaves the table, and its format, key, names or listing obligations end,
only after three steps:

1. A dated line is added under "End dates" below. It names the row, the reason,
   and how those copies were told: the website, the release notes, or a last
   release that moved them to a newer reader.
2. The date passes.
3. The owner signs the removal in the pull request that deletes the row.

The step from the old v1 list (`.quill-update-feed-v1.json`) to v2 for QUILL is
a planned example. Its end is described in `docs/release/RELEASE.md`, "The old
v1 list".

#### End dates

None yet.

## Breaks and risks found (2026-12-23)

**Fixed in this change:**

- **`publish_release.py --dist` could not see QUILL Scan's files.**
  `dist_files` required the version at the very end of the name, and Scan's
  names carry the machine after it (`QuillScan-Setup-1.2.0-x64os.exe`). So the
  moment Scan is released through the feed tools, its release would have been
  published without the files its installed copies look for.
  - `quill/tools/release_feed.py` now accepts `-x64os`, `-amd64` and `-arm64`
    after the version, and nothing else.

**Not broken, but held only by the gate or by care:**

- **Radio's next release must be above 3.1.0** (rule 3). It will be 4.0.0.
- **Quill Radio 3.0.4 is 17th on the listing today, and QUILL Lite 1.1.2 is
  14th.**
  - The QuillVille launch adds Weather, Player and QuillVille releases. Scan
    and Cast follow.
  - Once Radio's newest Stable is past 20, `publish_release.py` refuses every
    further release until superseded release objects are deleted.
  - Publishing Radio and Lite early in the sequence keeps the budget free.
- **Every v2 feed in the tree expires between 2027-02-23 and 2027-03-15.** Any
  feed a Weather copy reads must be refreshed before then.
- **Three stray draft releases, `v3.0.1`, `v3.1.2` and `v1.1.3`, carry Weather
  files under bare `v` tags.** Publishing one of them would make QUILL 0.x
  copies offer Weather as a QUILL update (rule 3).
  - Deleting them is recommended. Nothing here changes GitHub.
- **The v1 list `.quill-update-feed-v1.json` is in the tree but 404 on the
  site.** GitHub Pages' artifact upload leaves out dot-files.
  - QUILL 0.x copies take 404 as "no manifest" and fall through to GitHub, so
    nothing breaks.
  - The file points at a 0.9.0 Beta 1 release that no longer exists, so serving
    it now would offer a dead download.
  - `scripts/validate_legacy_pages.py` is the planned way to stage it for 1.0.

**Blockers, with proposals; not fixed here because they are outside the feed
and publish code:**

- **P7 checks nothing.** `publish_release.py` never fills a build's `carries`,
  so a Stable installer can carry sibling version constants above their Stable
  (rule 6).
  - **Proposal:** fill `carries` from the source tree's version constants of
    every shared-runtime app.
  - Then skip a sibling that has no Stable yet; today P7 would treat that as a
    failure.
  - Make P7 a hard check for siblings with installed copies, for example
    Weather on the 3.14 runtime.
- **QUILL Scan 1.1.1-1.2.0 "Install and restart" probably arms QUILL's own
  health check.** Scan is not in `runtime_apps`, so the running app key resolves
  to `quill`, and Scan never writes the started marker that check waits for.
  This is from reading the code and has not been run.
  - The likely result is that a portable copy is swapped back after two
    minutes, and that an installed copy may re-run QUILL's kept installer.
  - Until a Scan release fixes the app key, those copies should be told to
    update by hand. The next Scan release should be tested end to end from a
    1.2.0 copy.
  - The fix lives in the Scan app code, not here.
- **First-page readers before QUILL Lite 1.1.2's code probably cannot run
  "Install and restart" from a launcher.** The launcher's job object kills the
  helper. The download, its digest check and Open folder still work, and the
  person runs the Setup.
  - `docs/release/portable-update-by-hand-notice.md` already covers portable
    copies.
  - Installed copies should be covered in the same notice.
- **QUILL Scan 1.0.0-1.1.0 have no update check.** Their users can only be
  reached outside the app.

**For the two changes landing in parallel:**

- **App-own-version** must fall back to the code constant when the ini is
  missing.
  - It must report the version with its build, exactly as the feed spells it,
    because the health check matches on it (rule 3).
  - Portable zips must keep carrying the ini.
- **QuillVille self-update trust** must leave unsigned Beta and Dev downloads
  installable on those channels (rule 7).
  - It must also leave old builds alone. Old builds do not run the new checks,
    so the files offered to them must keep the names and hosts in rules 1 and 2,
    whatever new builds require.

## How the gate works

`tests/unit/release/fixtures/shipped_update_readers.json` is the table above.
`tests/unit/release/frozen_readers/` holds each reader as it shipped, copied
from the tag named in its docstring. Only the network calls were taken out and
the imports made local. Perspective Meetings' reader
(`perspective_meetings_v2_1_0.py`, from tag `v2.1.0` of its own repository) is
byte for byte below its header: it imports nothing of ours, and the gate calls
only its offline half.

For each row, the gate builds what today's tools would publish next and checks:

- **The release.** The tag comes from `release_tag`. The file names are read
  from the app's own `.iss` and `build_release.ps1`. The feed comes from
  `feed_publish.list_release`, `promote` and `revoke`, signed as `feed_tool`
  signs it.
- **Names.** The installer and zip names equal the ones the copies search for.
  `asset_kind` and `dist_files` still find them, and no other app's name begins
  the same way.
- **Versions.** The frozen comparer ranks the next tag above every version the
  range shipped, and above the highest it can report. Later builds sort in
  order. The rebuild gap is exactly the one rule 3 allows. No sibling takes a
  bare `v` tag.
- **The whole check.**
  - A first-page reader is given the listing with 19 newer releases ahead, the
    Dev release and the shipped build behind. It must take the new release and
    the right file.
  - A paged reader gets the same with 289 ahead.
  - QUILL 0.x must pick QUILL's tag over every sibling's.
- **The feed.**
  - The frozen v2 reader verifies the publisher's bytes and parses them, offers
    the new build on Stable for both installed and portable copies, and accepts
    a feed signed twice.
  - The feed published in `docs/site/updates/v2` verifies under the key the old
    builds bundle, and lists a Stable build at or above theirs.
  - The format string, the feed base URL and the site copy step have not moved.
  - Every pinned key is still trusted.
  - Perspective Meetings' frozen reader accepts what `publish_release.py
    --existing` and `promote_release.py` write for its next release, signed
    once or twice, and offers its own repository's file for each edition. The
    bytes on the site pass it on Stable or, until a release reaches Stable,
    on Beta.
- **Installers.** Each shared-runtime `.iss` includes the runtime fragment, the
  fragment reads `/CHANNEL=` and infers Stable without it, and a final build's
  `AppVersion` has no `-`.
- **The budgets.** `PAGE_BUDGET` and `PAGED_READER_REACH` stay inside what the
  frozen readers read, and every first-page app is in `ONE_PAGE_READERS` unless
  its row records the owner's exception.
- **Completeness.** Every build a published feed lists on Stable or Beta is in
  the table.

## Adding a release

1. **Publish as usual.** If a feed lists the new build, the gate fails until
   the table knows it.
2. **Append the version to its app's row** in
   `shipped_update_readers.json`. Raise `reports_up_to` if the build can report
   a higher number.
3. **If the build's update reader changed, add a new row instead.**
   - "Changed" means a different file, comparer, page reach, key or format.
   - If the reader itself is new, freeze it: copy the files from the new tag
     into `frozen_readers/` and name the tag in the docstring.
   - The first release of an app (QUILL Player, QuillVille, Cast) is always a
     new row.
4. **Never edit a frozen reader to make the gate pass.**
