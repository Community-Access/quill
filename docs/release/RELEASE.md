# QUILL Release Process

This file documents the operational steps for cutting a QUILL release.
It is the canonical checklist referenced from `MAINTAINERS.md` and the
release notes.

WinGet distribution for the Windows app family has its own staged plan in
[`docs/planning/winget.md`](../planning/winget.md).
Keep its public package submissions separate from this repository's release
PRs: WinGet accepts one package version per manifest-only pull request.

## Pre-tag checklist

1. **Wave sign-off.** All issues in the active waves for this release are
   closed, with their PRs merged into the release branch.
2. **Quality gates green.** On the release branch head:
   - `pytest -q`
   - `ruff check .`
   - `ruff format --check .`
   - `mypy quill\core quill\io`
   - `python -m quill.tools.quillin_lint <dir> --strict`
   - `python -m quill.tools.menu_lint`
3. **Docs in sync.** `CHANGELOG.md`, `docs/release notes/release<X>.md`,
   the user guide, and `CONTROL_REFERENCE.md` agree on the closed issues,
   the menu paths, and the shipped feature set.
   When a base dependency changes, reconcile every committed
   `standalone/*/portable-inventory.json`, including Windows-only transitive
   requirements for each product's extras. Inspect the actual bundle's drift
   and dependency metadata before rebaselining with
   `python scripts\check_runtime_inventory.py <portable-dir> --layout portable
   --manifest <product-inventory> --write`; do not bypass the inventory gate.
   Pure-Python modules in the frozen shared runtime may live inside its PYZ
   archive rather than appear as directories in `_internal`, so verify
   archive contents before concluding that an absent directory means the
   dependency is missing.
   **PyMuPDF and copyleft source.** PyMuPDF (AGPL-3.0) is part of the shared
   runtime through GLOW. Every installed app edition that installs that runtime
   carries it, even where the app does not expose GLOW. Standalone portable
   builds use app-specific dependency groups and omit the GLOW extra. The
   family complies with the AGPL by publishing PyMuPDF's exact source, and that
   of every other GPL, LGPL or AGPL part, with each release; section 13 does
   not apply to the desktop apps, which offer no network service. Before each
   public release:
   - Inspect the staged shared runtime, each installer package, and each
     portable artifact. Record which contain PyMuPDF; do not infer portable
     contents from the shared-runtime inventory.
   - For every artifact that contains PyMuPDF, verify its version and binary
     hash; update the catalogue's source URL and checksum if the version changes.
   - Regenerate the notices with
     `python -m quill.tools.build_third_party_notices --write`. Confirm the
     Artifex copyright, full AGPL-3.0 text, exact source archive, and checksum
     appear in the runtime and app notices.
   - Preserve an immutable source snapshot for the build: the exact QUILL
     commit, dependency lock and vendored inputs, the PyMuPDF source archive,
     and the build instructions in
     `docs/legal/PYMUPDF-AGPL-REVIEW.md`. Publish the source location next to
     the corresponding binary release and retain it for the period required
     by the applicable licence. Moving runtime slot tags are not source
     snapshots.
   **Other GPL-family components.** Inventory the actual staged libmpv,
   mutagen, pillow-heif, FFmpeg, eSpeak NG, Pandoc and Git artifacts and their
   versions and build options. Each one is kept, and its exact source is
   published with the release the same way as PyMuPDF's; a repository link
   alone is not enough.
   - Run `python scripts\collect_copyleft_sources.py --product <app>
     --build-dir standalone\runtime\dist\QuillVilleRuntime --out <folder>`
     for each app. It lists every GPL, AGPL and LGPL component the build
     ships with its exact version (read from the build folder, or marked
     "catalogue" when it could not be) and the source archive for each, and
     writes `copyleft-sources.json` and `copyleft-sources.txt`. Add
     `--download` to fetch the archives for the release's source bundle; it
     never downloads without that flag.
   - Every app's GitHub release must carry `LICENSE.txt`,
     `THIRD-PARTY-NOTICES.txt`, `copyleft-sources.json` and
     `copyleft-sources.txt` beside its installer and portable zip.
     `build-quill-apps.ps1` puts all four in each app's upload folder (the
     manifest read from the runtime build), and `scripts/publish_release.py`
     uploads them with a new release, or adds any an `--existing` release
     lacks. Pass the app's upload folder as `--dist` so the build's manifest
     is the one published; check the release page lists all four.
   - Fetch the archives the manifest names with `--download` and attach them
     to the release as its source bundle. Never delete a release's source
     while its binaries can still be downloaded, and keep it for at least
     three years after the last download of that version.

   **Accessibility.** Before each public release:
   - Add the release's entry to `docs/accessibility-progress.md` (completed,
     open, known limitations, links) and link it from the release notes.
   - Record any keyboard, screen reader or manual runs in
     `docs/accessibility-testing.md`, and update "Known limitations" and
     "Supported environments" in `docs/ACCESSIBILITY.md` to match.
   - Credit accessibility contributions in the release notes only with each
     contributor's consent and in the form they chose; describe the work,
     never the person's disability or assistive technology. Run
     `node .github/scripts/a11y-credits.mjs --since <previous tag>` and paste
     the block it prints: items labelled `credit: yes` or `credit: anonymous`
     closed since that tag, as code and other contributions. It also warns
     about `credit: asked` items with no answer after 14 days; leave those
     contributors out, or ask them again.
4. **Translations template current.** `quill/locale/quill.pot` shows the
   target version stamp and a fresh `POT-Creation-Date`.
5. **No `.po` or `.mo` files ship.** Verified with
   `git ls-files | grep -E '\.(po|mo)$'` returning empty.
6. **Manifest regenerated.** `docs/site/updates/manifests/manifest-<X>.json`
   exists for the target version, alongside the historical `0.5.0`
   manifest that the public feed still points at during pre-release.
7. **Quillin Hub service code shipped.** `quillin-hub/` is a Flask
   service in this repo; the registry API, Submission Forge, sync
   worker, and smoke test are all in-tree. Public deployment
   (`hub.quillforall.org` -- DNS, hosting, Postgres) is a separate
   ops track and is tracked separately from the release cut. The
   Ed25519 publisher signature gate (`quill/tools/signing.py` plus
   the Submission Forge fail-closed hook) and the deployment
   runbook (`docs/release/quillin-hub-deployment.md`) are in; the
   protocol is documented in `docs/signing.md`.
8. **AI engine terms re-read.** Only for a release that ships an AI engine
   (GitHub Copilot or Codex). A person using a screen reader learns that a
   vendor changed its terms or a package name only when a sign-in breaks. So
   read each source below by hand before the tag, and write the date you read
   it in its "Last checked" line, in this file (issue #2572).
   - **The Microsoft Copilot SDK transition notice.**
     `github.blog/changelog/2026-10-28-github-copilot-sdk-is-becoming-microsoft-copilot-sdk`,
     and any newer notice on `github.blog/changelog`. Look for a new package
     name, a change to sign-in, or a change to billing.
     **Last checked:** 2026-11-02.
   - **The Sign in with ChatGPT terms.**
     `openai.com/policies/sign-in-with-chatgpt-terms/`. Open the live page in
     a browser: it refuses automated reads, and the text QUILL relies on was
     quoted from an archive copy of 2026-10-21. Look for any change to what an
     app may do with the plan.
     **Last checked:** 2026-10-31, from the archive copy. The live page has not
     yet been read by hand.
   - **The GitHub Copilot product terms for individuals.** They are linked
     from GitHub's terms of service pages. Read them in full, which has never
     been done, then look for anything that limits using Copilot from another
     app.
     **Last checked:** never read in full.

   If a source changed, write what changed in an issue before tagging, and
   decide there whether the release can go.
9. **AI platform facts re-read.** Do this together with item 8, for the same
   releases. Re-read `docs/design/ai-platform-facts.md` (issue #2594) against
   what you just read and against the engine versions this release pins.
   Correct any fact that changed, and write today's date in that document's
   "Last re-read for a release" line. If a fact that changed touches a
   decision, say so in `docs/design/ai-decisions-of-record.md` (issue #2593)
   with a dated note. When the Codex pin moves in this release, follow
   `docs/engineering/codex-pin-bump.md` as well.
   **Last re-read:** not yet recorded.

## Tag-time flip

7. **Flip the GitHub Pages update feed.** Until the 0.7.0 stable tag is
   cut, `docs/site/updates/manifests/manifest-0.5.0.json` is the public
   feed so testers checking for updates do not see a phantom bump. When
   tagging the stable release, replace the feed manifest with
   `manifest-<X>.json` and re-sign the update feed
   (`python -m quill.tools.generate_signed_feed <X>`).
8. **Verify the feed.** `python -m quill.tools.verify_update_manifest`
   confirms the signature and the version stamp.
9. **Tag and push.** `git tag -s v<X> -m "QUILL <X>"` from the release
   branch, then `git push origin v<X>`.

## Post-tag checklist

10. **GitHub Release.** Create the release on GitHub from the tag, paste
    the release notes, and attach the signed installer artifacts.
11. **Announce.** Post in the community channel and update the website.
12. **Archive old notes.** Move the prior release notes into
    `docs/release notes/archived/`.

## Channels, publishing and promotion

### One monorepo catalogue

Every Windows product is owned by
`quill.core.release_catalog`: QUILL, QUILL Lite, Radio, Cast, Transcribe,
Converter, Studio, Player, Inkwell, Weather, Social and Beacon. The catalogue
is the source of truth for version/build files, tag and asset names,
changelogs, build entries and rollout waves. `release_catalog_audit` is a
pre-commit and `platform_report` gate; it refuses a new standalone wrapper,
feed entry, sibling-version row or `build-quill-apps.ps1` table that is not in
the catalogue.

This repository is the only source repository, and it owns everything that is
released from it: unsigned Dev builds, Beta and Stable artifacts, the signed
feeds, release history and source archives. (Dev builds used to live in a
separate repository reached with a personal token; they are now files in one
rolling release here, described under Dev builds below.) A product marked `held` may wait for a build
wrapper or release evidence, but it cannot silently disappear from the
inventory. Radio-on-macOS and Weather-on-iOS are explicit platform variants,
not duplicate Windows products.

Every buildable, non-held product in the release catalogue is offered updates
from one signed list per app,
`docs/site/updates/v2/<app>.json` plus `<app>.json.sig`, served from the Pages
site. A build is made and signed once; after that only the list changes. The
design is `docs/release-channels-plan.md`.

### The feed key stays in protected signing

The lists use the existing Ed25519 seed stored as the GitHub Actions repository
secret `QUILL_FEED_SIGNING_KEY`. Only these trusted jobs receive it:

- `release-feeds.yml`, for the initial all-app bootstrap or expiry refresh;
- `promote-release.yml`, after Beta or Stable promotion approval;
- `release-feed-batch.yml`, for one owner-approved, all-app Dev-to-Beta batch;
- the compatibility v1 signing step in `windows-release.yml`.

Each job runs in an owner-approved environment. The script reads the secret in
process memory, writes only the signed JSON and `.sig` result, and verifies every
signature against `quill/core/feed-pub.key` before opening a pull request.
Neither a pull request job nor an ordinary build job receives the seed.

Run `release-feeds.yml` from `main` for the first rollout. It
creates one valid feed for every channel-enabled catalogue product, migrates
the newest existing Stable/Beta/Dev GitHub releases when present, creates an
empty signed feed for a product that has not published yet, and signs
`index.json`. Later runs may set `refresh_all=true` to renew all expiry dates
and signatures without changing their release entries.

Local signing remains available for recovery or owner-maintained releases with
`~/.config/quill/quill-feed-priv.key` or `QUILL_FEED_KEY_FILE`. Passing
`--no-sign` is an explicit emergency or diagnostic operation: it removes the
signature and GATE-FEED refuses the result. GitHub never reveals an existing
secret value, so keep the encrypted and physical backups in
`docs/signing.md`; the Actions copy limits machine loss but is not a substitute
for recovery backups.

### Build numbers

Every app's version has a build number, so the same release number can ship
more than once. If Quill Radio 3.2.0 goes out and a fix has to follow without
a new number, the fix is 3.2.0 build 2, and Check for Updates offers it to
everyone on build 1.

- **Where it lives.** Next to each app's version constant: `_BUILD` in
  `quill/apps/radio.py` (and Converter, Weather, Inkwell, Player, Studio,
  Beacon), `APP_BUILD` in `quill/core/lite/__init__.py` and
  `quill/apps/podcasts_menu.py`, `__build__` in `quill/__init__.py` (QUILL) and
  in `standalone/social/quill_social/__init__.py`. A new version starts at
  build 1.
- **How it is written.** The canonical form is `3.2.0+2` (and
  `3.3.0-beta.2+5` for a pre-release). People see "3.2.0 (build 2)" in About,
  Update History, update notices and the Release Channel window. Release notes,
  changelog headings and file names keep saying `3.2.0`.
- **Tags.** A build is tagged as a pre-release identifier, never with a plus:
  `quill-radio-v3.2.0-build.2`, `quill-lite-v2.0.0-build.1`,
  `v1.0.0-build.1`, `v1.1.0-beta.1.build.3`. Copies installed before build
  numbers read a `+` in a sibling's tag as no version at all and in QUILL's own
  tag as part of the patch number (`v1.0.0+2` was 1.0.2 to them). They read
  `-build.2` as a pre-release of 3.2.0, so a copy on an older release (3.1.1)
  still sees the rebuild as newer and takes the newest build. Tag the first
  build of a version `-build.1` too, so those copies never pick the first build
  over a later one. Tags made before build numbers stay valid; they count as
  build 0.
- **Order.** The build only breaks ties: 3.2.0-rc.1 build 40 < 3.2.0 (no
  build) < 3.2.0 build 1 < build 2 < 3.2.1. A commit after a plus
  (`+g1a2b3c4`, Dev builds) is still identity, not order. GATE-VERSORT
  (`tests/unit/core/test_release_versioning.py`) holds the table.
- **What installed copies do.** A copy that already understands builds (this
  release onwards) is offered build 2 over build 1. A copy from before build
  numbers that is on the same number (3.2.0) is not offered the rebuild of
  3.2.0; it gets it with the next release. A copy on an older release is
  offered the newest build.
- **The installer.** Each `.iss` takes `/dAppBuild=` and `/dAppFileVersion=`
  from `build_release.ps1`. Windows shows `X.Y.Z.B` (3.2.0.2) in the file's
  Details tab, and the installer writes `version_build=3.2.0+2` beside
  `version=3.2.0` in `quill-app-version.ini`. It is a separate key so older
  runtimes, which read only `version`, are not confused, and it repeats the
  version so a stale key left by a newer install is ignored.

**Shipping a rebuild:**

1. Fix the problem. Keep the version; set the build constant to the next build
   (`_BUILD = 2`).
2. Add a line under the existing version's section in the app's changelog.
   There is no new section; the build is not a new release.
3. Build: `.\standalone\radio\scripts\build_release.ps1`. Without `-Build`, the
   script asks `scripts/release_build_number.py` for the next build after the
   newest tag published for this version, and stops if the build constant
   disagrees or the build is already published. Pass `-Build 2` when the
   published releases cannot be read. A Dev build (`-DevVersion`) has no build
   number.
4. Publish: `python scripts/publish_release.py --app radio --version 3.2.0
   --channel beta --dist standalone/radio/dist`. Without `--build` it lists the
   next build (`3.2.0+2`) under the tag `quill-radio-v3.2.0-build.2`. For
   QUILL, tag `v1.0.0-build.2` and use `--existing`, which lists the newest
   build already on GitHub.
5. Promote that exact build: `python scripts/promote_release.py --app radio
   --version 3.2.0+2 --to stable`. A version without a build is refused with
   the builds it could mean.

GATE-SIBVER compares builds when both the source and the published tag carry
one, and GATE-APPVER checks that each app's build constant, its installers'
`AppBuild` and `AppFileVersion`, and its build script agree.

### Each app reports its own copy (2026-12-23)

Every app build ships the shared runtime, and the runtime carries every app's
code and version constant. Until 2026-12-23 that constant was what an app
reported, so GATE-SIBVER refused any build whose runtime carried a sibling
ahead of its newest release (the QUILL Lite 1.1.0 incident of 2026-09-29),
and no app could ship while another app's version had been bumped for its
next release.

Now every app reports the version of its own installed copy
(`quill/core/app_version.py`): the `quill-app-version.ini` that its own
installer and portable zip write beside its launcher (`[app] version=` and
`version_build=`). That is what Help > About, Check for Updates, the support
message, the diagnostic bundle's `app_version`, the User-Agent and
QuillVille's "installed" column read. A copy installed before its installer
wrote the file falls back to its Uninstall entry's `DisplayVersion`, then to
the version compiled into its launcher; only a copy with none of the three
(a dev run) uses the code's constant. Both fallbacks were written by the
build that released the copy on disk, so neither can be ahead of what was
published, and neither carries a build number, so a release of the same
version with a build is still offered. `tests/unit/core/test_app_version_sites.py`
(GATE-OWNVER) fails on any site that reports the constant directly.

So GATE-SIBVER keeps only two rules: no app's source may be behind its newest
published release (the runtime would hand its users older code), and an app
being released must be newer than its newest release (its version or, for the
same version again, its build). A sibling ahead of its release passes, and the
promotion check P7 reports such a sibling without blocking. One consequence to
know: a runtime built from main still carries every sibling's current code, so
an installed sibling runs that code until its own release; what it reports,
and what it is offered, is its own copy's version.

### A joint release of several apps (decided 2026-10-05)

When several apps release together before any of them is published, run the
check once naming every app in the release, so each one is held to "newer
than its newest release":

```powershell
python scripts/check_sibling_versions.py --releasing radio --releasing quilllite --releasing cast --releasing converter
```

If it passes, build each app with `-SkipPublishedCheck -Build 1` (or the
build being shipped). `-SkipPublishedCheck` also lets the build number go
unchecked against GitHub, so check that by hand first:
`python scripts/release_build_number.py --app radio --version 3.2.0 --build 1`
for each app. Outside a joint release, `-SkipPublishedCheck` is for Dev builds
only.

`build-quill-apps.ps1` runs that joint check for you (its "Sibling version
check" step names every app it is building) and then builds each app with
`-SkipPublishedCheck`. Every installer's `build_release.ps1` runs the check for
its own app when built on its own. The check refuses, with a sentence, an app
it has no row for in `SITES` rather than skipping it: until 2026-10-15 the
table lacked Beacon, Social and Audio Studio, so `build-quill-apps.ps1 all`
stopped at "unknown app(s)" and checked nothing.
`tests/unit/scripts/test_check_sibling_versions.py` now holds `SITES` against
`release_build_number.BUILD_CONSTANTS`, the `build-quill-apps.ps1` catalogue
and every `standalone/*/scripts/build_release.ps1`, so a new app fails there
by name.

### Code signing: Beta and Dev never, Stable always (decided 2026-10-04)

Beta and Dev builds are not code-signed, and Stable always is. The version
number decides:

- A **Beta, Release Candidate, Alpha or Dev** build (`3.3.0-beta.1`,
  `1.0.0-rc.1`, `3.3.1-dev.20261003.1`, anything built with `-DevVersion`) is
  never signed. `-Sign` and `QUILL_SIGN_REQUIRED=1` are ignored, and the build
  says so in one line: "Beta and Dev builds are not code-signed; signing
  skipped."
- A **final-numbered** build (`3.3.0`) is a Stable candidate. Build it with
  `-Sign` (or `QUILL_SIGN=1`): it is signed when it is built, listed on Beta
  for its soak, and promoted to Stable as the same files.

Why the candidate is signed at build time rather than at promotion: Stable
takes the same files that were on Beta, and an installer carries its programs
packed inside `Setup.exe`. Signing them at promotion would mean building a new
installer, which is not what was tested on Beta; signing only the outer
`Setup.exe` would put unsigned programs on Stable. A final-numbered build
waiting on Beta is a release candidate of Stable, not a Beta build, so signing
it keeps both promises.

`publish_release.py` refuses an unsigned final-numbered build (and a signed
Beta or Dev one) before creating anything, and promotion check P5 refuses
Stable for anything unsigned. If P5 fails, rebuild with `-Sign`; the rebuild
gets the next build number, goes on Beta, and is promoted from there. Details:
`docs/code-signing.md`, "Which builds are signed".

### Published notes are plain text (decided 2026-12-26)

Published notes are plain text. Every release note, update note and news item
the family publishes (the v2 feeds' `notes_summary`, the QuillVille
catalogue's `release_notes` and news) is generated by the family's one
converter, `quill.core.text_utils.plain_notes`, because every box that shows
them is a plain-text box that a screen reader reads character by character.
Write notes in Markdown as usual. The feed tooling (`refresh` and `write_feed`)
and `scripts/build_quillville_catalog.py` convert them before anything is
signed. GATE-PLAINNOTES (`python -m quill.tools.plain_notes_audit`, in
`platform_report`) enforces the rule. It fails on `#` headings, setext
underlines, `**`, backticks, `](`, `*` or `+` list markers, HTML tags, `\r`
and U+FFFD, and both publishers refuse to write text that has any of them.

### What's New pages: one name, found by rule (decided 2026-12-27)

Every version of every app has its own What's New page, and the page is found
by its name, never by searching. The rule, in `quill/core/whats_new_names.py`:

- **Source:** `docs/release/whats-new/whats-new-<appkey>-<MAJOR>.<MINOR>.<PATCH>.md`
  (QUILL's key is `quill`, QUILL Lite's `quilllite`, QUILL Scan's `quillscan`).
  It is the `--notes-file` for `publish_release.py` and `promote_release.py`,
  so it must fit the update window (`tests/unit/docs/test_whats_new_fits.py`).
- **Shipped:** `whats-new-<MAJOR>.<MINOR>.<PATCH>.md`, `.html` and `.epub` in the
  app's docs folder (`standalone/<app>/docs`), copied byte for byte from the
  source by `python scripts/sync_whats_new_copies.py` and rendered by
  `python scripts/complete_docs_folder.py standalone/<app>/docs`. QUILL renders
  its source in place and its build ships it as `docs\whats-new-<version>.*`.
- **No build number** in either name: 4.0.1 build 2 shares 4.0.1's page.

Help > What's New builds the exact name from the running version
(`installed_version`) and opens that page. There is no fallback to an older
version's page, because 4.0.0's notes are not 4.0.1's: without the exact page
it asks whether to open the full changelog instead. Help > Changelog, beside it
on every app's Help menu, opens the full changelog.

So **bumping a version means writing its page in the same change**.
`tests/unit/release/test_whats_new_ships.py` fails, naming the missing file and
the version it expected, when the current version constant of any app lacks its
source page or its shipped `.md`, `.html` or `.epub`. The installers put
`docs\whats-new-*.html` in the required component, and the portable builder
refuses to finish without `docs\whats-new-<version>.html`. No app is exempt:
an app that has never been released has its first page written ahead of its
release.

Every app's Help menu has both rows, and both go through the one shared module,
`quill/ui/whats_new.py` (`open_whats_new`, `open_changelog`, or the menu helpers
`append_whats_new_rows`, `append_whats_new_item` and `append_changelog_item`).
No app keeps its own copy of the lookup; `tests/unit/release/test_whats_new_family.py`
walks every Help menu builder in `quill/` and fails when one lacks either row,
opens a changelog or a What's New page by hand, or builds a page name anywhere
but `quill/core/whats_new_names.py`. When the exact page is missing, the
question is: "What's New for <App> <version> isn't in this copy. Open the full
changelog instead?" Yes, the default, opens the changelog, and the changelog
on quillforall.org when the copy has none, saying so; No closes and says
nothing.

An app started by another app is handed that app's `QUILL_LAUNCHER_DIR`. It
trusts the folder only when its own launcher is in it, and otherwise uses its
installed folder, its portable layout or `sys.executable`
(`quill/core/app_folders.py`, `tests/unit/core/test_app_folders_inherited.py`),
so it never opens a sibling's What's New.

### Publishing to Beta

For a step-by-step walk-through of building and publishing the QUILL Lite,
Quill Radio and QUILL Cast betas, see
[Beta builds and publishing](beta-build-and-publish.md). For the general
release of QUILL Lite 2.0, Quill Radio 3.2, QUILL Cast 2.0 and QUILL
Transcribe 1.0, from one-time setup to the website, see
[the release plan](release-plan-lite-radio-cast-transcribe.md).

A sibling app built on this computer:

```powershell
.\standalone\radio\scripts\build_release.ps1
python scripts/publish_release.py --app radio --version 3.3.0-beta.1 `
    --channel beta --dist standalone/radio/dist --notes-file notes.md
```

This hashes the files locally, creates the GitHub release as a prerelease that
is never "Latest", uploads the files, lists the build on Beta, and signs the
list. QUILL's own release is still built by `windows-release.yml` from a tag;
list it afterwards with `--existing`, which downloads and hashes the files
here rather than trusting GitHub's numbers:

```powershell
python scripts/publish_release.py --app quill --version 1.0.0-rc.1 --channel beta --existing
```

QUILL 1.0.0 becomes Stable this way: tag `v1.0.0-rc.1`, list it on Beta, then
build the final `v1.0.0` candidate, list it on Beta, and promote it. CI cannot
sign, so the `v1.0.0` candidate is built on your computer with `QUILL_SIGN=1`
and its signed installer and portable zip are uploaded over the CI files
(`gh release upload v1.0.0 <files> --clobber`) before you list it; the
release candidate stays unsigned.

**The page budget.** Installed Quill Radio 3.0.x and QUILL Lite 1.0-1.1 read
only the first 30 releases of `Community-Access/quill`; every later build of
every app reads pages of 100, up to 300. `publish_release.py` reads the whole
listing, every page, and refuses to publish when Radio's or Lite's newest
Stable release would be more than 20 releases down, or any other app's more
than 290. `promote_release.py` refuses (P14) to make a Radio or Lite Beta
Stable while its release object sits more than 20 down, because promotion
keeps the Beta's place on the list. When a newer Beta is published it deletes the older Beta
release objects (the tags stay) and drops them from the list. Pass
`--keep-superseded` to keep them. `--dry-run` shows everything without
creating or writing anything.

Commit `docs/site/updates/v2` through a pull request as usual.

### Promoting

```powershell
python scripts/promote_release.py --app radio --version 3.3.0 --to stable --dry-run
python scripts/promote_release.py --app radio --version 3.3.0 --to stable
```

Every check is printed as PASS, WARN or FAIL, and one FAIL stops it: the
release exists; every file downloads again with the size and SHA-256 in the
list; the list's signature is valid; Stable takes only a final-numbered build
that was on Beta first; for Stable, every installer and every program in the
portable zip carries an Authenticode signature (always -- Stable is never
unsigned); tag, version and file names agree; nothing the build carries is ahead of that app's own
channel; the changelog has the version; for Stable, a screen-reader sign-off
sheet at `docs/qa/signoffs/<app>-<version>.md` with `Result: pass`, `Tester:`,
`Screen readers:` and `Date:` lines; at least 7 days on Beta (1 on Dev before
Beta); and the documentation gates. A warning says when going back to the
previous Stable would need a saved copy.

A shorter soak needs a reason, and the reason is written into the build's
history in the list: `--skip-soak "fixes a crash on start in 3.2.0"`.

**Stable release notes.** A promotion to Stable rolls the notes up for you:
every changelog section after the current Stable build, up to this one, merged
into "What's new since 3.2.0". Lines marked `[beta-only]` are left out (with
anything indented under them), so are each Beta's "Known rough edges", and
"Before you update" comes first when a data format moved. `--dry-run` prints
the result; the real run makes it the GitHub release body and the feed's
summary. `--notes-file` gives your own notes instead. To see or save them
before promoting:

```powershell
python scripts/rollup_release_notes.py --app radio --from 3.2.0 --to 3.3.0
python scripts/rollup_release_notes.py --app radio --to 3.3.0 --out notes.md
python scripts/rollup_release_notes.py --app radio --to 3.3.0 --summary
```

On success the GitHub release stops being a prerelease (only QUILL's own
Stable release becomes "Latest"), its title says when it was promoted, the
list moves it to Stable with a fresh 90-day expiry, and a line goes into
`docs/release/promotions.log`.

**From GitHub instead.** Actions > promote-release runs the same script. The
checks job always runs as a dry run and uploads its report. The Stable job
runs in the GitHub Environment **stable-promotion**, so nothing reaches Stable
until you press Approve. Beta signing waits in **release-feed-signing**. Both
promotion jobs receive the existing repository seed only after their
environment review, sign the feed in process memory, verify it against the
bundled public key, and open a signed pull request on
`promote/<app>-<version>-<channel>`. The workflow passes every input to its
scripts through `env:`, never pastes it into a command, and runs only in
`Community-Access/quill`.

### Dev builds

`dev-builds.yml` runs once a day at 06:17 UTC, and only builds when `main` has
changed since the last Dev build (`scripts/dev_build_plan.py` decides; Run
workflow with **force** overrides both rules). It builds every app unsigned,
with a version like `3.3.1-dev.20261003.1`, and publishes them as files in
**one rolling prerelease of this repository, tagged `dev-builds`**, which anyone
can download without signing in: <https://github.com/Community-Access/quill/releases/tag/dev-builds>.

**Why one release, not one per build.** Installed Quill Radio 3.0.4 and QUILL
Lite 1.1.2 read only the first 30 releases of this repository, newest first
(prereleases count, though they are ignored). A release for each of eleven apps
a day would push their newest Stable build off that page within three days, and
those copies would stop seeing updates without saying so. One release takes
one place on the page for good, so the page budget below is unaffected.

**What is in it.** Each build is a few files named for its version: the
installer and portable zip, a checksums file named for the build's tag
(`<tag>.SHA256SUMS.txt`), and its licence and notices (`<tag>.LICENSE.txt`, and
so on). The release notes list one line per build naming the commit it came
from (`<tag>: Built from Community-Access/quill@<sha>.`); a build with files but
no line is not yet ready to promote. `quill/tools/dev_release.py` is the one
place that knows this shape, and gives the planner and the batch promoter back
one row per build.

- **No personal token.** The workflow's own token writes to this repository.
  Only the jobs that publish are given `contents: write`; compiling is
  read-only. No Dev-builds secret exists.
- The first job makes the release if it is missing (`scripts/dev_release_finalize.py
  --ensure`) before eleven apps upload in parallel, so they never race to make it.
- Every job builds from the one commit the first job chose. After the uploads,
  the last job writes that commit into the release notes for every build that
  arrived, so "has `main` changed since the last Dev build?" compares against
  what was really built, even when some apps failed.
- **Old builds are removed automatically.** The newest 3 builds of each app are
  kept, **plus any build a signed update feed in `main` still points at**, so a
  build promoted to Beta or Stable is never pulled from under the people
  downloading it. Promote soon after a build, and merge the signed-feed pull
  request promptly: the feed protects a build only once it is merged.
- Quill Radio's Dev build skips its catalog seed (`-SkipCatalog`, which only
  Radio's build script has) and browses live until its first refresh. QUILL
  Cast's build reads `QUILL_PODCAST_INDEX_KEY` and `QUILL_PODCAST_INDEX_SECRET`;
  without them Cast builds with no Podcast Index search.

Dev builds reach the Dev channel only when you list them, from your computer:

```powershell
python scripts/publish_release.py --app radio --version 3.3.1-dev.20261003.1 --channel dev --existing
```

That downloads only that build's files from the rolling release, hashes them,
and lists them. A Dev build is always listed with `--existing`: a release of its
own would take a place on the page. A Dev *channel* listing of an ordinary
numbered candidate (`3.3.0`) is different, and still makes its own release.

A good Dev build can go to Beta as-is: `promote_release.py --to beta`. The
rolling release itself is never promoted, retitled or marked latest; only the
feed moves a build between channels.

To move one complete catalogue-driven Dev run, identified by the exact
40-character `main` commit written into all eleven release bodies, first run
the unprotected dry-run path:

```powershell
python scripts/promote_release_batch.py --sha 0123456789abcdef0123456789abcdef01234567 --dry-run `
    --report release-feed-batch-report.md
```

The tool derives every app from the release catalogue, refuses missing,
duplicate or mismatched releases, and invokes the existing list and promotion
checks without writing a feed. The Dev release's publication time is the start
of its one-day soak. Supply `--skip-soak "reason"` only when that wait is being
deliberately bypassed; the reason is recorded in every feed history entry.

Run **release-feed-batch** from `main` for the protected write. Its unprotected
preflight has no signing key. With `dry_run=false`, the
`release-feed-signing` environment delivers `QUILL_FEED_SIGNING_KEY`, lists and
promotes the eleven apps sequentially, verifies every signed feed and the
index, and opens one pull request containing all feed updates plus
`docs/release/promotions.log`. The workflow's own token adds each build's
licence files to the rolling Dev release and opens the pull request; no personal
token is involved. No private key is restored to a workstation.

```powershell
gh workflow run release-feed-batch.yml -f sha=0123456789abcdef0123456789abcdef01234567 -f dry_run=true
gh workflow run release-feed-batch.yml -f sha=0123456789abcdef0123456789abcdef01234567 -f dry_run=false
```

### Withdrawing a build

```powershell
python scripts/revoke_release.py --app radio --version 3.4.0-beta.1 `
    --reason "can lose favorites on first start" --replacement 3.4.0-beta.2 --dry-run
python scripts/revoke_release.py --app radio --version 3.4.0-beta.1 `
    --reason "can lose favorites on first start" --replacement 3.4.0-beta.2
```

The build is marked withdrawn in the list, so it is never offered again and is
never a way back. Each channel that offered it falls back to the build before
it, and the script says which. Its GitHub release title gains "(withdrawn)".
Nothing is deleted: people who have it can still move forward or back, and the
files stay downloadable. A protected signing workflow or the local owner key
signs the list as it is written. `feed_tool.py revoke` does exactly the same;
this script is the one to use.

### Data formats (GATE-DATAFMT)

Going back to Stable is allowed only when the older build can read what the
newer one saved, and that is decided from the version numbers in
`quill/core/data_formats.py`. GATE-DATAFMT keeps them honest: it fingerprints
what each format is saved from (dataclass fields and types, QUILL's settings
groups, schema stamps, and the serializer code for stores with no dataclass)
against `tests/unit/core/fixtures/data_format_fingerprints.json`. It runs in
`tests/unit/core/test_data_formats.py` and as the data-formats row of
`platform_report`.

When it fails, decide which it is:

- **An older build would misread or lose the data.** Bump `current` (and
  `reads_up_to`) for that format in `data_formats.py`, then record it:
  `python -m quill.tools.data_format_audit --write`.
- **Older builds read it safely** (an added field they ignore):
  `python -m quill.tools.data_format_audit --write --accept radio.favorites --note "adds a station note; older builds ignore it"`.
  A field whose type changed cannot be accepted this way; that is a bump.

### Rehearsing the whole cycle

`tests/unit/scripts/test_channel_rehearsal_offline.py` runs in CI: publish on
Dev, promote to Beta and Stable, publish the next Beta, withdraw it, and go
back to Stable, with the real scripts, a fake `gh` and a throwaway key, the app
reading the lists through `QUILL_UPDATE_FEED_BASE`. Before a first real
promotion, run the same flow over HTTPS against a throwaway server:

```powershell
$env:QUILL_CHANNEL_REHEARSAL = "1"
$env:QUILL_UPDATE_FEED_BASE = "https://rehearsal.example/updates/v2/"
$env:QUILL_REHEARSAL_SERVE_DIR = "D:/rehearsal/updates/v2"
pytest tests/integration/test_channel_rehearsal.py -v
```

The server's host must be trusted (`QUILL_UPDATE_TRUSTED_HOSTS` if it is not
GitHub's). Nothing touches the real lists, your key or GitHub.

### Feed expiry and the 14-day warning

Each list expires 90 days after it was last written. A list past its date is
treated as "couldn't check" on every computer, so an expired list stops every
update. Every publish or promotion refreshes it. Between releases,
`publish_release.py`, `promote_release.py`, `feed_tool.py verify` and
`platform_report` (the release-feeds row) warn once any list is within 14 days
of expiring. The weekly `feed-expiry` workflow looks further ahead: it opens an
issue 45 days before the first date. It holds no key and signs nothing. To
refresh every list, run `release-feeds` with `refresh_all` checked, approve
`release-feed-signing`, and merge the pull request it opens. To refresh one
without a release:

```powershell
python scripts/feed_tool.py refresh --app radio
```

### Runtime slots

Beta and Dev apps run on their own copy of the shared runtime
(`Runtime\3.14-beta`, `Runtime\3.14-dev`). Publish a Stable runtime with
`build_runtime_installer.ps1 -Publish` and a Beta runtime with
`-Publish -Channel beta`. Each goes to the tag named for its slot,
`runtime-3.14` or `runtime-3.14-beta`, and each app's launcher repairs a missing
runtime from its own slot's tag. There is no Dev runtime installer: Dev
runtimes do not repair themselves.

`runtime-latest` and `runtime-beta` are frozen at the last Python 3.13 runtime
(decided 2026-10-12) and the script refuses to publish to them. Launchers built
for 3.13 have those tags compiled in. A 3.14 runtime published there would
install into `Runtime\3.14` while those launchers keep looking in
`Runtime\3.13`, so an old app that lost its runtime would never start again.

**A slot its last app has left is removed.** Every app installer, after
registering the app on its slot, runs `runtime_cli reclaim-old-slots`. Since
2026-10-15 that removes not only an older Python's slot but also a Beta or Dev
slot of this Python that no app needs any more, so when the last Beta app goes
back to Stable, `Runtime\3.14-beta` and its 335 MB go too. A slot stays while
any app is registered on it, any installed app's `quill-app-version.ini` names
it, or a shortcut runs from it; the slot being installed into and the Stable
slot are never touched.

### What has been run for real

Release channels were built in October 2026 without anything being run but
Python. These now run, on any Windows computer with the tools, and in PR CI:

| What | Test | Needs |
| --- | --- | --- |
| The native launcher, compiled from `quill/native/launcher` exactly as a release builds it, started beside an ini that names a Beta slot: only the Beta runtime starts. `runtime_resolve.c` asked every slot question, including that a missing Beta runtime never falls back to Stable's | `tests/unit/native/test_launcher_compiled.py` | Visual Studio Build Tools (C++), CMake |
| `/CHANNEL=` in `installer/shared-runtime.iss`, compiled by Inno Setup and run with each channel and version; the slot it picks matches `runtime_slots.py` | `tests/unit/structure/test_shared_runtime_channel_compiled.py` | Inno Setup 7 |
| The update helper's portable swap, health check and undo, and the installed copy's reinstall of the kept version, run against temp folders with stand-in apps and installers | `tests/unit/core/test_update_helper_runs.py` | Windows (the installer cases also need the C tools) |
| The two workflows' secrets, Environment, fork guard and that no input is pasted into a script | `tests/unit/structure/test_release_workflows.py`, plus actionlint in PR CI's `workflow-lint` | nothing |

Without the tools those tests skip; they never fail for a missing compiler.
The ones that start a built launcher or a compiled setup run only in CI, or on
your computer when you ask with `QUILL_RUN_NATIVE_PROGRAMS=1`, so a plain
`pytest` never starts a real program on your desktop.
`scripts/build_native_launcher.py` now picks CMake's generator for whichever
Visual Studio is installed (2022 or 2026), so a GitHub image that moves to the
next Visual Studio still builds the launcher.

Running them found four faults, all fixed: a portable update put your `data`
folder inside the new copy's `data` folder (`data\data`), where the app never
looks; the older in-place copy did worse, deleting what was in `data`, because
every portable zip ships a `data` folder and robocopy's mirror walked into it;
the installer's `/LOG="..."` lost its closing quote on the way through
PowerShell; and a first update's undo was never reported, because nothing knew
the version being replaced.

**Open, and yours to decide before the next portable release.** The helper is
written by the version being updated, not by the new one, so a portable copy
already released runs the old in-place copy. Given a portable zip with a
`data` folder in it, which every current zip has (it is what marks a fresh
copy as portable), that copy deletes everything of the user's in `data`
except the files the zip also carries. It only matters for a released
portable copy whose "Install and restart now" actually reaches the helper:
before the launcher let the helper leave its job (2026-09-30), the helper was
killed before it ran, which is why Quill Radio 3.0.4 and earlier update by
hand. Check QUILL Lite 1.1.2 first, then any QUILL 0.9 portable. If one is
affected, the zip it can be offered must not contain a `data` folder, which
means marking a fresh portable copy some other way, or telling those users to
update by hand. Copies from the next release on carry the fixed helper.
**Decided (Jeff, 2026-10-17): tell them to update by hand.** The notice is
drafted in `docs/release/portable-update-by-hand-notice.md` (for the website),
and a short version is in QUILL Lite's 2.0 release notes and QUILL's 1.0
release notes. Nothing has been published or sent.

### The update helper: swap, health check and undo

What happens after "Install and restart now" (`quill/core/self_update.py`,
`quill/core/updater/apply_script.py`):

- **Portable copy.** The new copy is unpacked, then swapped in: the running
  folder becomes `<folder>.previous`, the new one takes its place, and your
  `data` folder replaces the new copy's empty one. If any step fails (a file
  still open), every step already taken is undone and the copy is made in
  place instead, with both `data` folders left out.
- **Installed copy.** The installer runs quietly with `/CHANNEL=` and `/LOG=`.
  It is not started elevated: every QuillVille installer is per-user, and
  Inno Setup asks for permission itself when the copy being updated was
  installed for all users. If the installer fails, the version you had is
  started again at once and the app says, once, that the update could not be
  installed.
- **Health check.** The new version must say it started within two minutes
  (it writes `started-<version>.ok` once its window is up). If it does not,
  the helper stops whatever is still running from the app's folder, and only
  from there, and goes back: the `.previous` folder is swapped back, or the
  kept installer of the version you had is run again. An undo that cannot
  finish puts everything back as it was and says so in
  `<updates>\apply-update.log`; it never claims to have gone back.
- **Afterwards.** The version that starts reads `apply-result.json`, says
  once what happened, and records it in Help > Update History.

### One-time setup (owner)

The durable GitHub pieces and the repository secrets are:

1. **Retired.** Dev builds are files in the rolling `dev-builds` release of
   this repository, written with the workflow's own token. The separate
   Dev-builds repository and its personal-token secret are no longer used, and
   that secret is no longer in this repository's secret list. Nothing to set up.
2. **Done (2026-11-26).** The repository secrets **QUILL_PODCAST_INDEX_KEY** and
   **QUILL_PODCAST_INDEX_SECRET** are set. QUILL Cast's Dev and Beta builds read
   them to bundle Cast's Podcast Index search; without them Cast builds with no
   search. Rotate them by running `gh secret set` for each name again.
3. **Done.** **QUILL_FEED_SIGNING_KEY** is the feed's signing seed. It is
   delivered only to the protected `release-feed-signing` jobs, never to a build.
4. **Done.** **stable-promotion** and **release-feed-signing** both exist with
   the owner as required reviewer. The feed-signing environment is limited to
   `main` and trusted `v*` release tags.
5. **Done.** Actions can create and approve pull requests, and the repository
   retains `QUILL_FEED_SIGNING_KEY`.
6. **Done.** **release-feeds** created the signed v2 lists for every
   channel-enabled app (pull request #4442), and **promote-release** has since
   promoted Quill Weather builds to Stable (`docs/release/promotions.log`). An
   app with no v2 list still uses the legacy GitHub path.
7. **Still to confirm.** Run **dev-builds** once by hand with **force** and
   read each job; check that the `dev-builds` release holds eleven apps' files and
   one line per build in its notes, and that the next scheduled run says "main has
   not changed"; and update one portable copy and one installed copy by hand, reading
   `apply-update.log` in the app's `updates` folder.
8. **Owner action: delete one unused secret.** The repository still holds a
   `QUILL_FEEDBACK_GITHUB_TOKEN` secret. No workflow reads it: feedback has
   gone to support by email since 2026-09-26, and
   `scripts/check_no_credentials.py` stops any build that would ship a
   feedback token. Delete it with `gh secret delete QUILL_FEEDBACK_GITHUB_TOKEN`.

### The old v1 list and the protected Actions key

The old v1 update list (`.quill-update-feed-v1.json`) is still signed in CI by
`windows-release.yml` with the `QUILL_FEED_SIGNING_KEY` secret, because copies
from before release channels read it. Leave that alone for now. Once every
app's channel-aware release (QUILL 1.0.0, QUILL Lite 2.0.0, Quill Radio 3.2.0,
QUILL Cast 2.0.0) has been out for one full release cycle, stop the v1 signing
step. **Do not remove the secret:** v2 feed signing continues to use the same
key in protected Actions jobs.

## macOS signed/notarized DMG runbook (start to finish)

Use this when onboarding a maintainer or standing up macOS release signing for
the first time. This is the canonical operational path from fresh Apple account
to a shipped, trusted DMG.

### 1) Apple account and certificate setup (one-time)

1. Join and activate Apple Developer Program membership.
2. In Apple Developer, create a **Developer ID Application** certificate.
3. On macOS, install the certificate in Keychain Access, then export it as a
   password-protected `.p12`.
4. In App Store Connect, create an API key for notarization and download the
   `.p8` key file.
5. Record these values in your release vault:
   - Team ID
   - API Key ID
   - API Issuer ID
   - `.p12` password
   - Exact codesign identity string (example: `Developer ID Application: Team Name (TEAMID)`).

### 2) Local prerequisites

1. Install GitHub CLI (`gh`) and authenticate with repo admin/maintainer scope.
2. Ensure the target repo contains `.github/workflows/macos-release.yml`.
3. From terminal:

```powershell
cd S:\quill
gh auth status
gh repo set-default Community-Access/quill
```

### 3) Create release environment

1. Create the protected GitHub Actions environment:

```powershell
gh api --method PUT repos/Community-Access/quill/environments/macos-release
```

2. In GitHub UI, configure environment protections for `macos-release`:
   - Required reviewers for manual approval.
   - Restrict deployment branches as needed.

### 4) Upload all required secrets

1. File secrets:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\path\to\DeveloperID.p12")) | gh secret set -e macos-release BUILD_CERTIFICATE_BASE64
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\path\to\AuthKey_ABC123XYZ.p8")) | gh secret set -e macos-release APPLE_API_KEY_B64
```

2. Prompted text secrets:

```powershell
gh secret set -e macos-release P12_PASSWORD
gh secret set -e macos-release KEYCHAIN_PASSWORD
gh secret set -e macos-release MACOS_CODESIGN_IDENTITY
gh secret set -e macos-release APPLE_API_KEY_ID
gh secret set -e macos-release APPLE_API_ISSUER
gh secret set -e macos-release APPLE_TEAM_ID
```

3. Verify:

```powershell
gh secret list -e macos-release
```

### 5) Dry run on branch

1. Trigger a manual build on your working branch:

```powershell
gh workflow run macos-release.yml --ref <branch-name>
gh run list --workflow macos-release.yml --limit 5
gh run watch
```

2. Confirm artifacts exist:
   - `Quill.dmg`
   - `Quill.app` (if workflow uploads app bundle)

3. If the run fails, triage quickly:
   - Certificate import errors: re-export `.p12`, recheck `P12_PASSWORD`.
   - Identity mismatch: re-copy `MACOS_CODESIGN_IDENTITY` from Keychain.
   - Notary auth errors: verify Team ID, Issuer ID, Key ID, and `.p8` source.

### 6) Gate beta publication

1. Do not publish external beta artifacts unless macOS workflow is green.
2. Require the macOS signed/notarized workflow in PR/release policy for any
   beta that includes non-engineering testers.

### 7) Release execution

1. Complete normal release pre-tag checks from this file.
2. Push tag (`v<X>`) to trigger release workflows.
3. Verify GitHub release includes signed Windows artifacts and signed/notarized
   macOS DMG.
4. Perform clean-machine install checks on macOS:
   - Download DMG from release artifacts.
   - Install without bypass commands.
   - Launch with no unidentified-developer warnings.

### 8) Ongoing operations

1. Track certificate and API key expiry on calendar.
2. Rotate credentials before expiry and validate with a branch dry run.
3. Keep at least two maintainers with documented recovery access.

Full runbook:
`docs/release/quill-macos-signing-notarization-runbook.md`

Quick operator checklist:
`docs/release/macos-signed-notarized-release-day-checklist.md`

Command-only script:
`docs/release/macos-release-day-commands.ps1`
