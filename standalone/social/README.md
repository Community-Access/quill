# QUILL Social

QUILL Social reads your Mastodon and Bluesky timelines, Lemmy servers and news
feeds in one window, with one set of keys. It is a free Windows app from Community
Access, made for people who use a screen reader and a keyboard.

- It starts with a demo timeline, so you can try it before you add an account.
- Left and Right read one part of a post at a time.
- It reads RSS, Atom and JSON feeds, and can read your unread articles aloud.
- You can write, schedule and save plain text posts.

Version 0.3.0 is the first release and has not been published yet. Some parts are
early: pictures and polls are not sent, and the Safety Center does not hide or
block anything. The [release notes](docs/release-notes-0.3.md) list every limit.

When it is released, get it from the
[QUILL download page](https://www.quillforall.org).

- [User guide](docs/USER_GUIDE.md)
- [What's new](docs/whats-new-0.3.0.md)
- [Keyboard reference](docs/KEYMAP_SPEC.md)
- [Changelog](CHANGELOG.md)

For help, write to **support@community-access.org**.

## For developers

The code is in `quill/apps/social`. Some of the services below have code and tests
but are not connected to the window yet; the user guide says which.

### What the code contains

- **Accessible three-pane shell** — navigation tree, item list, details. Up/Down move between posts; Left/Right read the configured fields of the focused post; Enter opens details. Focus is never stolen by a refresh. Command center, Where Am I, context help, remappable keymap.
- **Capability-driven architecture** — the UI adapts to what each account supports instead of assuming every network is the same. Mastodon, Bluesky, and GitHub ship as capability descriptors with a live-probe path; deterministic mock backends make everything runnable.
- **Intelligent thread splitting** — paragraph/sentence/word boundaries, never breaks links/mentions/hashtags/Markdown/code, `1/n` numbering reserved out of the limit, Mastodon URL/mention weighting.
- **Publishing studio** — scheduler + thread publisher state machines (pause-on-failure, repair/resume, idempotency, backoff), DST-correct queue schedules, accessible agenda/calendar with conflict detection, approvals with a role matrix and audit trail, recurring content with safeguards, CSV/TSV/JSON/Markdown bulk import, and optimal-time suggestions.
- **Local-first SQLite** — WAL, FTS5 search, a generic document store, and re-fetch that preserves local read/flag/folder state. Pruning never touches drafts, notes, schedules, folders, or bookmarks.
- **Moderation & safety** — local filters (text/regex/author/domain/…), mutes, blocks, reports that exclude private notes, and a slur-to-placeholder helper.
- **Notifications** — categories, per-account/category policies, duplicate grouping, quiet hours, focus modes, and plain-language digests.
- **AI assistance** (optional, never publishes) — provider gateway with disclosure and a deterministic mock provider, prompt-injection defense, writing tools that return drafts, source-cited summaries, and a heuristic accessibility assistant.
- **Media & ecosystem** — media engine interface (mpv boundary) with a null backend, transcripts (SRT/VTT/TXT/MD), the QUILL/Radio/Cast/Audio Studio/Beacon bridge as inspectable intents, and QUILL Longform (safe Markdown→HTML, teaser threads).
- **GitHub** — issues, PRs, discussions, releases, notifications, plus social↔GitHub (issue drafts with attribution and no private notes, releases→campaigns).
- **Analytics** — measured metrics as accessible data tables with CSV/Markdown export and period comparison.
- **Resilience & extensibility** — offline outbox that never silently publishes expired posts, circuit breaker, plugin system (manifest validation, permissions, safe mode, crash isolation), credential store that persists references not tokens, and redacted diagnostics.
- **Headless CLI** — `quill-social-cli` for `accounts`, `refresh`, `search`, and `split`.

### Live network sign-in

The Mastodon, Bluesky, and GitHub adapters have real dual-mode implementations. Add an account with an access token / app password (stored in the OS credential vault via `keyring` — the database only holds a reference) and, when the network's client library is installed, the adapter calls the live service and maps responses into the domain model. With no client or credential it keeps a clear "not enabled" boundary and the app runs on the mock backends. The local scheduler runs on a timer while the app is open.

### Remaining documented boundaries

Implemented as interfaces with deterministic defaults and an `available()` probe — wiring the real dependency changes no schema or UI: a real AI provider, libmpv playback, and QUILL Cloud scheduling. See [docs/PHASES.md](docs/PHASES.md).

## Running from source

Requires Python 3.13+ and wxPython.

```
pip install -e .
quill-social            # launch the accessible shell
run-quill-social.bat    # Windows: launch with a portable data folder
```

The first launch seeds a demo account so the timeline is immediately usable. Use **File > Add Account** to register a Mastodon or Bluesky account (live sign-in lights up when the `networks` extra is installed).

### Headless CLI

```
quill-social-cli accounts
quill-social-cli refresh
quill-social-cli search accessibility
quill-social-cli split "a long post..." --limit 300
```

## Development

```
pip install -e ".[dev]"
pytest          # 363 tests, wx-free domain + guarded UI smoke
ruff check .
```

Architecture notes live in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## License

MIT. See [LICENSE](LICENSE).
