# QUILL Repository Guide

This is the map of the whole repository: what every folder is for, where the
important documents live, what is generated versus hand-written, and which
folders are local build output that never lands in git. If you are looking for
something and do not know where it lives, start here.

Related front doors: `README.md` (the project introduction),
`CHANGELOG.md` (what shipped, release by release), and `CLAUDE.md`
(engineering invariants and commands for AI-assisted work — also the shortest
accurate summary of the architecture).

## Quick orientation

- Application source is under `quill/`, tests under `tests/`, all
  documentation under `docs/`, build and release tooling under `scripts/`.
- Release acceptance testing lives in `docs/release/acceptance/` — open
  `docs/release/acceptance/interactive/index.html` in a browser to run it.
- Anything at the root that is not listed in "Root files" below is local,
  gitignored working output (build trees, logs, caches) and safe to delete.

## Top-level folders (tracked)

### Application

- `quill/` — the application package, layered with strict import boundaries:
  - `quill/core/` — pure domain logic (documents, commands, settings, keymap,
    storage, AI sessions, recovery). No `wx` imports; strict-typed.
  - `quill/io/` — file format readers and writers (`read(path) -> Document`,
    `write(doc, path)`). No `wx`; strict-typed.
  - `quill/ui/` — the wxPython shell. `main_frame.py` plus feature mixins
    (`main_frame_vault.py`, `main_frame_speech.py`, ...). New command handlers
    go in a mixin, not in `main_frame.py`.
  - `quill/platform/` — OS bridges (Windows: screen-reader announcements via
    Prism, DPAPI, Credential Manager, SR detection; macOS app entry).
  - `quill/stability/` — runtime safety: safe subprocess, crash reports,
    secret redaction, task manager, wx heartbeat, safe mode.
  - `quill/tools/` — the internal CI gates (banned patterns, module size
    budget, network egress audit, dialog inventory and button contract,
    quillin lint, error code audit, and friends).
  - `quill/plugins/` — plugin-facing API surfaces and the Quillin (extension)
    manifest model.
  - `quill/quillins_bundled/` — the Quillin extensions that ship in the box.
  - `quill/apps/` — the QuillVille apps' source: Radio, Cast, Studio, Player,
    Weather, Inkwell, Converter, Transcribe, Scan, the QuillVille launcher,
    QUILL Lite, Beacon, Capture and the rest. Each is an entry point plus its
    mixins, sharing core/io/stability with the editor. Feature code lives here,
    never under `standalone/`.
- `tests/` — the test suite: `unit/` (mirrors the package layout),
  `stability/`, `integration/` (including live AI provider checks), `uia/`
  (CI-only screen-reader UI automation), `structure/` (repository layout
  gates).

### Build, release, and tooling

- `scripts/` — build and release tooling: Windows distribution and portable
  ZIP builds, update ZIPs, release artifact generation, braille and sound
  pack builds, macOS build/signing, docs artifact parity checks, and the
  generators for the interactive sign-off checklists
  (`gen_signoff_html.py`) and the interactive acceptance runner
  (`gen_acceptance_html.py`). The shared-runtime guardrails live here too:
  `check_build_env.py` (floor), `check_runtime_inventory.py` (ceiling),
  `check_runtime_imports.py` (runs the finished bundle and imports it),
  `StageMediaTools.ps1` (opt-in ffmpeg/libmpv staging per app declaration),
  `build_fingerprint.py` (capture/compare two build machines — see
  `docs/build-machine-sync.md`), and `build_spell_assets.py` (dictionary
  release assets from pinned LibreOffice sources).
- `installer/` — the Inno Setup installer sources (`quill.iss` is generated;
  edit the generator, not the .iss).
- `standalone/` — the packaging shell for each app: launcher, installer
  script, icon, build script and the app's own documents (`docs/` holds its
  user guide, changelog, release notes and PRD). One folder per app: `radio`,
  `radio-mac`, `cast`, `studio`, `player`, `weather`, `weather-ios`,
  `inkwell`, `converter`, `transcribe`, `quillscan`, `quillville`,
  `quilllite`, `quillpress`, `quillgithub`, `quilltasks`, `capture`,
  `beacon` and `social`, plus the shared `runtime/`. Two folders hold code of their
  own: `social/` (Quill Social is its own codebase) and `quilltasks/` (a
  local QUILL Tasks prototype).
- `packages/` — JavaScript packages, currently `@quill/api` for the Node.js
  Quillin runtime.
- `examples/` — example Quillins demonstrating the extension API.
- `vendor/` — vendored third-party artifacts (`wheels/` for offline builds).
- `tools/` — repo-level developer utilities that do not ship (key and token
  generators, speech tooling). Distinct from `quill/tools/`, which holds the
  shipped CI gates.

### Services

- `quill-ai-gateway/` — the hosted AI gateway service (Docker/Caddy deploy)
  that fronts AI providers for QUILL's free tier.
- `quillin-hub/` — the Quillin Hub service (extension publishing and
  distribution) with its worker and smoke test.

### Meta

- `.github/` — CI workflows: PR CI, Accessibility CI (the merge gate), docs
  artifact regeneration, security CI, UIA regression, Windows and macOS
  release pipelines, GitHub Pages for the site, and the release-channel
  workflows: `dev-builds.yml` (the daily unsigned Dev builds),
  `release-feeds.yml`, `release-feed-batch.yml` and `promote-release.yml`
  (which sign the update lists in the protected `release-feed-signing`
  environment). `docs/release/RELEASE.md` explains each one.
- `_fork-private/` — fork-local templates (spec template, AI handoff notes);
  not part of the product.

## docs/ — all documentation

`docs/README.md` is the in-tree index of everything below.

- `docs/` (top level) — community and governance docs (`CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, `SECURITY.md`, `GOVERNANCE.md`, `MAINTAINERS.md`,
  `ACCESSIBILITY.md` with its companions `accessibility-testing.md`,
  `accessibility-progress.md` and `accessibility-resources.md`),
  plus `CONTROL_REFERENCE.md` (generated from `quill/core/help/topics.json`
  by `python -m quill.tools.build_docs` — do not hand-edit) and `signing.md`.
- `docs/Product Requirement Documents and Specifications/` — the PRD
  (`QUILL-PRD.md`) and feature specifications. The PRD is the product's
  canonical description.
- `docs/user guide/` — the end-user guide (`userguide.md`), which also ships
  inside the app.
- `docs/release/` — everything needed to cut and verify a release:
  - `RELEASE.md` — the release checklist/runbook, including the release
    channels, the signed update lists and the one-time owner setup.
  - `whats-new/` — the What's New pages written for app releases.
  - `promotions.log` — one line for every build promoted to Beta or Stable.
  - `acceptance/` — the 1.0.0 Acceptance Test Book (see below).
  - `qa-samples/` — the sample documents the acceptance book opens.
  - `upgrade-test/` — upgrade-path regression runbooks and installers.
  - Screen-reader test plan, core-journey QA plan, UAT and regression
    runbooks, macOS signing/notarization runbooks, the clean-install script.
- `docs/qa/` — cross-release QA. `README.md` is the index: which document to
  run and how long it takes. Sign-off checklists (numbered steps, exact keys
  and URLs, check boxes) for Quill Radio (`radio-signoff.md`), QUILL Cast
  (`cast-signoff.md`), the dialog estate (`dialogs.md`), Audio Studio and
  macOS; references behind them — the long-form Radio 3.0 plan, the converter
  bake-off, UI automation notes.
- `docs/planning/` — active planning and program tracking: `roadmap.md` (the
  1.0 plan of record), `RELEASE-1.0.0-READINESS.md` (the release readiness
  ledger), consolidated specs, backlogs, and:
  - `signoff/` — the machine-generated 1.0.0 sign-off inventories (every
    command, dialog, and app surface, one line each) with
    `signoff/interactive/` — their checkbox HTML versions.
- `docs/release notes/` — per-release notes (`archived/` for old ones,
  `Github/` for the GitHub release bodies).
- `docs/site/` — the website content (docs, tutorials, podcast pages, update
  manifests) published via GitHub Pages.
- `docs/legal/` — privacy, responsible AI use, trademarks, third-party
  notices.
- `docs/engineering/` — engineering deep-dives and post-mortems.
- `docs/design/` — design notes (e.g. publishing).
- `docs/apps/` — companion app notes kept for the QUILL 1.0 sign-off
  (beacon, cast, converter, player, radio; its `README.md` explains why). Each
  app's current guide, changelog and release notes live in
  `standalone/<app>/docs/`, and `scripts/sync_site_docs.py` copies them onto
  the site.
- `docs/audio-studio/`, `docs/math/`, `docs/quillins/`, `docs/translations/`,
  `docs/tutorials/`, `docs/podcast/` — feature-area documentation; and
  `docs/superpowers/` — internal plans/specs written during AI-assisted
  development.

### Documentation conventions

- Every `docs/**/*.md` has generated `.html` and `.epub` siblings. CI
  enforces parity (`scripts/check_docs_artifacts.py`). After editing a
  Markdown file, regenerate both with the project's renderer, not plain
  Pandoc. For the `docs/` tree that is `_build_docs` in
  `scripts/release_readiness.py` (the full script also runs lint, the
  dependency audit and the tests first); for an app's own documents it is
  `standalone/<app>/scripts/render_docs.ps1` (QUILL Scan:
  `render_docs.py`). The Docs artifacts workflow can also push the
  regenerated files for same-repo pull requests. Every renderer uses `gfm+smart`, the
  accessible template in `docs/pandoc/quill-accessible.html5` (page
  language, skip link, `main` landmark) and a fixed EPUB date and
  identifier, so an unchanged file renders byte for byte the same. Then run
  `python scripts/sync_site_docs.py` to copy the app pages onto the site
  (`--check` reports drift without writing).
- The repository root allows only sanctioned Markdown (`README.md`,
  `CHANGELOG.md`, `CLAUDE.md`, this guide); everything else belongs under
  `docs/` (enforced by `tests/unit/structure/test_repo_layout.py`).

## Acceptance testing (the 1.0.0 gate)

The hand-held Acceptance Test Book is `docs/release/acceptance/` — one
scenario per feature, each with setup, exact keystrokes, projected outcome,
and a sign-off. Three ways in:

1. **Interactive runner (recommended):** open
   `docs/release/acceptance/interactive/index.html`. Progress saves in the
   browser as you go; Export/Import moves it between machines. Regenerate
   after editing the Markdown with `python scripts/gen_acceptance_html.py`.
2. **The printed book:** the Markdown files themselves, starting at
   `docs/release/acceptance/README.md` (read sections 1-5 first).
3. **The inventories:** `docs/planning/signoff/` lists every command and
   dialog one line each (`signoff/interactive/index.html` for the checkbox
   version). The book is the guided walk; the inventory is the map.

The overall release ledger is `docs/planning/RELEASE-1.0.0-READINESS.md`;
the human sign-off phase is what the acceptance run completes.

## Root files

- `README.md` — project front page. `CHANGELOG.md` — release history (read
  by release tooling; stays at root). `CLAUDE.md` — engineering invariants
  for AI-assisted work. `REPO-GUIDE.md` — this guide.
- Remaining work lives in GitHub issues, not in root files. The root
  `report.md` was retired on 2026-11-29. Historical `report.md`,
  `complete.md`, `complete2.md`, `wp_missing.md`, `how.md`, and `ear.md`
  work-list citations resolve in git history. `how.md`'s WordPress walkthrough
  is now `docs/design/wordpress-ux-walkthrough.md`.
- `in.md` — the evidence ledger for the release work tracked in issue #3842.
  `player.md` — the parked QUILL Player 1.0 plan. Both are sanctioned by the
  root layout gate (`tests/unit/structure/test_repo_layout.py`).
- `packaging/` — `RELEASE-VERIFICATION.md` (the per-installer release
  checklist) and `winget/` (the Windows Package Manager manifests and
  templates; see `docs/planning/winget.md`). `release-risk/` — the finding
  ledger behind issue #3842's risk review.
- `metadata.json` — the Azure Trusted Signing account and certificate
  profile that `scripts/code_signing.py` reads (`docs/code-signing.md`). It
  holds no secret.
- `LICENSE`, `NOTICE` — licensing.
- `pyproject.toml`, `requirements.txt`, `uv.lock` — Python packaging and
  dependency pinning.
- `build.ps1` — the build engine: one dispatcher over every product's real
  build script. It resolves the script (`standalone/<app>/scripts/build_release.ps1`,
  `standalone/runtime/build_runtime*.ps1`, or
  `scripts/build_windows_distribution.py`), runs it from the repo root, tees
  its output to `local/build-logs/<product>-<timestamp>.log`, and copies the
  finished installers and zips to `\installs`. It contains no build logic of
  its own, so the per-product scripts stay the single source of truth.
  `build.ps1 list` prints every product it knows.
- `build.cmd`, `build-<product>.cmd` — the command-line front doors:
  `build-radio`, `build-runtime`, `build-runtime-installer`, `build-quill`,
  `build-cast`, `build-weather`, `build-studio`, `build-inkwell`,
  `build-transcribe`, `build-beacon`, `build-social`, and `build-all`. Each is a shim that calls
  `build.ps1` with its product name and forwards every option
  (`-SkipSharedRuntime`, `-Offline`, `-Sign`, `-NoLog`, `-NoCopy`, ...)
  unchanged. They prefer PowerShell 7 and fall back to Windows PowerShell, so
  the same command works from `cmd.exe`, a PowerShell prompt, or a shortcut.
  `build-all` builds in the order that keeps artifacts honest — runtime,
  runtime installer, then apps — for the reason spelled out under "The build
  process" in `README.md`.
- `run-from-source.bat` / `.sh` / `.command`, `run-current-build.bat` —
  convenience launchers for QUILL itself.
- `build-quill-apps.ps1` — builds several apps one after another and
  collects their installers, portable zips, licences and checksums into one
  upload folder. It publishes nothing.
- `run-quill-<app>.bat` — the same thing for each QuillVille app, one per
  runnable module: `radio`, `cast`, `lite`, `studio`, `weather`, `inkwell`,
  `converter`, `player`, `transcribe`, `capture`, `beacon`. Each forwards its arguments to the app, and
  `--print-python` answers "which interpreter would this use?" without opening
  a window. They run the **source**; `standalone/<app>/dist/` holds a frozen
  build with its own copy of the `quill` package, which no source edit reaches.
  All but the two oldest are shims over `scripts/run_app.cmd`, which holds the
  interpreter search and the dev-build flags once — the same shape as
  `build-<product>.cmd` over `build.ps1`. (Quill Social is absent on purpose:
  it is its own codebase under `standalone/social/`, not a `quill.apps` module.)
- `installer/`-adjacent root helpers: `quill-pub.key` (the public Ed25519
  publisher key for artifact provenance, read by `quill/tools/signing.py`;
  the update lists are checked against `quill/core/feed-pub.key` instead),
  `babel.cfg` (translation extraction).
- Config: `.gitignore`, `.gitattributes`, `.pre-commit-config.yaml`,
  `.markdownlint-cli2.jsonc`.

## Local build output and scratch (untracked, safe to delete)

These folders appear at the root when you build or run; they are gitignored
and never committed.

**`dist/` is the single home for everything releasable.** Every build tool
lands its output in a `dist/` subtree:

- `dist/windows/` — the Windows distribution (`portable/` bundle +
  `installer/` with the compiled setup under `installer/Output/`), from
  `scripts/build_windows_distribution.py`.
- `dist/windows-offline/` — the offline edition of the same build
  (`--bundle-offline`), kept separate so both can coexist.
- `dist/release-artifacts/` — installers' metadata, SBOM, provenance,
  checksums, and update ZIPs, from `scripts/generate_release_artifacts.py`
  and `scripts/build_update_zip.py`.
- `dist/sound-packs/` and the braille pack ZIPs — from
  `scripts/build_sound_packs.py` and `scripts/build_braille_pack.py`.

One output location sits **outside** the repository: `\installs`, at the root
of whatever drive the checkout lives on (`S:\installs` for a checkout on `S:`).
The `build-<product>` commands copy each run's finished installers and zips
there so every product's shippable artifacts collect in one folder instead of
scattering across eleven `dist/` trees. It is a convenience, never an input:
nothing reads from it, and `-NoCopy` skips it.

The release workflows (`windows-release.yml`, `windows-test-build.yml`)
build into the same paths, so a local build and a CI build are laid out
identically.

Other locals:

- `build/` — intermediate Python build tree.
- `local/` — the scratch convention: local notes, logs, and one-off files
  you want near the repo but never in it.
- `data/` — a portable-mode data folder when running from source;
  `files/`, `liblouis/` — local asset staging (e.g. braille pack sources).
- `.venv/`, `.mypy_cache/`, `.pytest_cache/`, `.ruff_cache/`, `.history/` —
  environments and tool caches.
