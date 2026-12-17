"""The QUILL Cast field check's results, report and comparison (podcastfix.md item 9).

Everything here is pure: what one feed's check found (:class:`FeedResult`),
the verdict that turns Cast's answer and curl's into "Cast bug" or "the
publisher's problem", the readable Markdown report, the JSON a later run
compares against, and the comparison itself. The network half is
:mod:`quill.tools.podcast_field_check`; keeping the two apart is what lets the
report and the regression logic be tested with no socket at all.

**Private feeds stay private.** A feed whose address carries a sign-in, a
secret-named query field or a known members-only host (:func:`is_private`) is
written to the report and the JSON by its host alone, and keyed by a hash, so
neither file ever holds the address. The runner also never sends one to Feed
Repair's directory searches.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

__all__ = [
    "BUG",
    "OK",
    "PATHS",
    "PUBLISHER",
    "UNREFEREED",
    "Comparison",
    "FeedResult",
    "PathResult",
    "compare",
    "feed_key",
    "is_private",
    "load_json",
    "public_label",
    "render_markdown",
    "to_json",
    "verdict",
]

#: Verdicts. A release ships with no BUG and no regression.
OK = "ok"
BUG = "cast-bug"
PUBLISHER = "publisher"
UNREFEREED = "unrefereed"

#: The three paths every feed goes through, in report order.
PATHS: tuple[tuple[str, str], ...] = (
    ("reader", "Feed reader (fetch_and_parse_feed)"),
    ("import_probe", "OPML import check (opml_import.probe_feed)"),
    ("episode", "Newest episode, downloader connection (first 4 KB)"),
)

#: Query fields whose value is a credential (the redaction helpers' list).
_SECRET_QUERY = re.compile(
    r"(?i)(?:^|&)(?:key|code|sig|sas|apikey|api_key|access_token|id_token|"
    r"refresh_token|token|signature|auth|password|secret|uid|subscriber|member)="
)
#: Hosts that serve only members' feeds.
_PRIVATE_HOSTS = (
    "patreon.com",
    "supercast.com",
    "supercast.tech",
    "supportingcast.fm",
    "memberfulcontent.com",
    "glow.fm",
    "subscribestar.com",
)
_SLOW_SECONDS = 20.0


def _host(url: str) -> str:
    try:
        return (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def is_private(url: str) -> bool:
    """Whether *url* looks like a members-only feed whose address is a secret."""
    try:
        parts = urllib.parse.urlsplit(str(url or "").strip())
    except ValueError:
        return True  # unreadable: treat as secret rather than print it
    host = (parts.hostname or "").lower()
    if parts.username or parts.password:
        return True
    if _SECRET_QUERY.search(parts.query or ""):
        return True
    if "/private/" in (parts.path or "").lower():
        return True
    return any(host == known or host.endswith("." + known) for known in _PRIVATE_HOSTS)


def feed_key(url: str) -> str:
    """A stable key for *url* across runs; a hash for a private feed."""
    text = str(url or "").strip()
    if is_private(text):
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        return f"private:{digest}"
    try:
        parts = urllib.parse.urlsplit(text)
    except ValueError:
        return text
    path = parts.path.rstrip("/") or "/"
    query = f"?{parts.query}" if parts.query else ""
    return f"{(parts.hostname or '').lower()}{path}{query}"


def public_label(url: str) -> str:
    """How a feed's address is written down: whole, or its host for a private one."""
    if is_private(url):
        return f"{_host(url) or 'unknown host'} (private feed; address withheld)"
    return str(url or "")


@dataclass(slots=True)
class PathResult:
    """What one path did. ``ok`` is None when it was not run."""

    ok: bool | None = None
    sentence: str = ""
    seconds: float = 0.0
    detail: str = ""

    @classmethod
    def from_dict(cls, raw: object) -> PathResult:
        data = raw if isinstance(raw, dict) else {}
        ok = data.get("ok")
        return cls(
            ok=ok if isinstance(ok, bool) else None,
            sentence=str(data.get("sentence") or ""),
            seconds=float(data.get("seconds") or 0.0),
            detail=str(data.get("detail") or ""),
        )


@dataclass(slots=True)
class FeedResult:
    """One feed's whole check."""

    title: str
    feed: str
    key: str
    private: bool = False
    reader: PathResult = field(default_factory=PathResult)
    import_probe: PathResult = field(default_factory=PathResult)
    episode: PathResult = field(default_factory=PathResult)
    episode_host: str = ""
    #: curl on the feed address (run when the reader or the import check failed).
    curl_feed: PathResult = field(default_factory=PathResult)
    #: curl on the episode address (run when the episode failed).
    curl_episode: PathResult = field(default_factory=PathResult)
    #: Feed Repair's findings for a dead feed: status, best, confidence, note.
    repair: dict[str, str] = field(default_factory=dict)
    #: Optional checks: "chapters", "transcript", "artwork", "ffprobe", "libmpv".
    extras: dict[str, PathResult] = field(default_factory=dict)
    verdict: str = OK

    @classmethod
    def from_dict(cls, raw: object) -> FeedResult | None:
        data = raw if isinstance(raw, dict) else {}
        key = str(data.get("key") or "")
        if not key:
            return None
        extras = data.get("extras")
        repair = data.get("repair")
        return cls(
            title=str(data.get("title") or ""),
            feed=str(data.get("feed") or ""),
            key=key,
            private=bool(data.get("private")),
            reader=PathResult.from_dict(data.get("reader")),
            import_probe=PathResult.from_dict(data.get("import_probe")),
            episode=PathResult.from_dict(data.get("episode")),
            episode_host=str(data.get("episode_host") or ""),
            curl_feed=PathResult.from_dict(data.get("curl_feed")),
            curl_episode=PathResult.from_dict(data.get("curl_episode")),
            repair={str(k): str(v) for k, v in repair.items()} if isinstance(repair, dict) else {},
            extras={
                str(k): PathResult.from_dict(v)
                for k, v in (extras.items() if isinstance(extras, dict) else [])
            },
            verdict=str(data.get("verdict") or OK),
        )

    def path(self, name: str) -> PathResult:
        result: PathResult = getattr(self, name)
        return result


def verdict(result: FeedResult) -> str:
    """Cast's answer refereed by curl's, the bar from downcast.txt lesson 2.

    A Cast path that failed where curl read the same address is a Cast bug.
    Both failing is the publisher's problem. A failure curl could not referee
    (curl missing, or a sign-in in the address) is unrefereed. The reader and
    the import check disagreeing is always worth a look (lesson 10), and is a
    bug when curl reads the feed.
    """
    feed_failed = result.reader.ok is False or result.import_probe.ok is False
    episode_failed = result.episode.ok is False
    if not feed_failed and not episode_failed:
        return OK
    curls = []
    if feed_failed:
        curls.append(result.curl_feed.ok)
    if episode_failed:
        curls.append(result.curl_episode.ok)
    if any(ok is True for ok in curls):
        return BUG
    if any(ok is None for ok in curls):
        return UNREFEREED
    return PUBLISHER


@dataclass(slots=True)
class Comparison:
    """What changed since the previous run."""

    previous_label: str = ""
    regressions: list[str] = field(default_factory=list)
    fixed: list[str] = field(default_factory=list)
    added: int = 0
    missing: int = 0


def compare(current: Sequence[FeedResult], previous: Sequence[FeedResult]) -> Comparison:
    """Every path that passed last time and fails now, and the reverse."""
    before = {result.key: result for result in previous}
    now_keys = {result.key for result in current}
    outcome = Comparison(
        added=sum(1 for r in current if r.key not in before),
        missing=sum(1 for key in before if key not in now_keys),
    )
    for result in current:
        old = before.get(result.key)
        if old is None:
            continue
        for name, label in PATHS:
            was, now = old.path(name).ok, result.path(name).ok
            if was is True and now is False:
                outcome.regressions.append(
                    f"{result.title}: {label} passed last time and now fails: "
                    f"{result.path(name).sentence or 'no reason given'}"
                )
            elif was is False and now is True:
                outcome.fixed.append(f"{result.title}: {label} failed last time and now passes.")
        if result.verdict == BUG and old.verdict != BUG:
            outcome.regressions.append(
                f"{result.title}: now a Cast bug (Cast fails where curl reads it)."
            )
    return outcome


# -- JSON ---------------------------------------------------------------------------- #


def to_json(results: Sequence[FeedResult], meta: dict[str, Any]) -> str:
    """The run as JSON, for the next run's ``--compare``."""
    return json.dumps(
        {"version": 1, "meta": meta, "feeds": [asdict(result) for result in results]},
        indent=1,
        ensure_ascii=False,
    )


def load_json(path: Path) -> list[FeedResult]:
    """A previous run's results; [] for a file that cannot be read."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = raw.get("feeds") if isinstance(raw, dict) else None
    if not isinstance(rows, list):
        return []
    return [r for r in (FeedResult.from_dict(row) for row in rows) if r is not None]


# -- Markdown ------------------------------------------------------------------------ #


def _count(results: Iterable[FeedResult], name: str) -> tuple[int, int]:
    ran = [r.path(name).ok for r in results if r.path(name).ok is not None]
    return sum(1 for ok in ran if ok), len(ran)


def _line(result: FeedResult, name: str) -> str:
    step = result.path(name)
    return f"{step.sentence or 'failed'}" + (f" ({step.detail})" if step.detail else "")


def _failures(result: FeedResult) -> str:
    parts = []
    for name, label in PATHS:
        if result.path(name).ok is False:
            parts.append(f"{label.split(' (')[0]}: {_line(result, name)}")
    curl = []
    if result.curl_feed.ok is not None:
        curl.append(
            f"curl on the feed: {'reads it' if result.curl_feed.ok else _curl(result, 'f')}"
        )
    if result.curl_episode.ok is not None:
        curl.append(
            f"curl on the episode: {'reads it' if result.curl_episode.ok else _curl(result, 'e')}"
        )
    return "; ".join(parts + curl)


def _curl(result: FeedResult, which: str) -> str:
    step = result.curl_feed if which == "f" else result.curl_episode
    return f"fails too ({step.sentence or step.detail or 'no answer'})"


def _section(lines: list[str], title: str, rows: Sequence[str], empty: str) -> None:
    lines += ["", f"## {title}", ""]
    if not rows:
        lines.append(empty)
        return
    lines += [f"- {row}" for row in rows]


def render_markdown(
    results: Sequence[FeedResult],
    meta: dict[str, Any],
    comparison: Comparison | None = None,
) -> str:
    """The readable report, in the shape of downcast.txt."""
    lines = [
        "# QUILL Cast field check",
        "",
        f"- When: {meta.get('when', '')}",
        f"- QUILL Cast: {meta.get('version', '')}",
        f"- Library: {meta.get('opml', '')} ({len(results)} feeds checked"
        + (f" of {meta['total']}" if meta.get("total") else "")
        + ")",
        f"- curl as referee: {meta.get('curl') or 'not found, so failures are unrefereed'}",
        "",
        "## Results by path",
        "",
        "| Path | Passed |",
        "| --- | --- |",
    ]
    for name, label in PATHS:
        passed, ran = _count(results, name)
        lines.append(f"| {label} | {passed} of {ran} |")
    extras = sorted({name for r in results for name in r.extras})
    for name in extras:
        ran_ok = [r.extras[name].ok for r in results if name in r.extras]
        tried = [ok for ok in ran_ok if ok is not None]
        lines.append(f"| Extra: {name} | {sum(1 for ok in tried if ok)} of {len(tried)} |")
    by_verdict = {v: [r for r in results if r.verdict == v] for v in (BUG, PUBLISHER, UNREFEREED)}
    lines += [
        "",
        f"Verdicts: {len(by_verdict[BUG])} Cast bug(s), {len(by_verdict[PUBLISHER])} "
        f"publisher problem(s), {len(by_verdict[UNREFEREED])} unrefereed.",
    ]
    if comparison is not None:
        lines += [
            "",
            f"Compared with {comparison.previous_label}: {len(comparison.regressions)} "
            f"regression(s), {len(comparison.fixed)} fixed, {comparison.added} new feed(s), "
            f"{comparison.missing} no longer in the library.",
        ]
        _section(lines, "Regressions since the last run", comparison.regressions, "None.")
        _section(lines, "Fixed since the last run", comparison.fixed, "None.")
    _section(
        lines,
        "Cast bugs: Cast failed where curl read the same address",
        [f"{r.title} ({r.feed}): {_failures(r)}" for r in by_verdict[BUG]],
        "None. This is the release bar.",
    )
    _section(
        lines,
        "Publisher problems: curl fails too",
        [f"{r.title} ({r.feed}): {_failures(r)}" for r in by_verdict[PUBLISHER]],
        "None.",
    )
    _section(
        lines,
        "Unrefereed failures (curl could not be run)",
        [f"{r.title} ({r.feed}): {_failures(r)}" for r in by_verdict[UNREFEREED]],
        "None.",
    )
    repairs = [r for r in results if r.repair]
    _section(
        lines,
        "Feed Repair on dead feeds",
        [
            f"{r.title}: {r.repair.get('status', '')}"
            + (f", best {r.repair['best']}" if r.repair.get("best") else "")
            + (f" ({r.repair['note']})" if r.repair.get("note") else "")
            for r in repairs
        ],
        "No dead feeds, or Feed Repair was not run.",
    )
    extra_rows = [
        f"{r.title}: {name}: "
        + ("works" if step.ok else f"FAILS: {step.sentence}")
        + (f" ({step.detail})" if step.detail else "")
        for r in results
        for name, step in sorted(r.extras.items())
        if step.ok is not None
    ]
    _section(lines, "Extras and streaming", extra_rows, "Not run (see --extras and --stream).")
    slow = [
        f"{r.title}: the reader took {r.reader.seconds:.0f} s"
        for r in results
        if r.reader.seconds > _SLOW_SECONDS
    ]
    _section(lines, "Slow feeds (over 20 seconds to read)", slow, "None.")
    return "\n".join(lines) + "\n"
