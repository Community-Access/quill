"""QUILL Cast's real-feed field check: a release step, not a CI gate (podcastfix.md item 9).

    python -m quill.tools.podcast_field_check <library.opml> [--out report.md]
        [--compare previous.json] [--sample N] [--extras] [--stream]

Lesson 1 of the December 2026 Downcast check: every bug it found had passing
unit tests, because the tests used synthetic hosts that behave. So this runs a
real listener's library through **Cast's own code**, every path a feed takes:

1. the **feed reader** (``feed_reader.fetch_and_parse_feed``);
2. the **OPML import check** (``opml_import.probe_feed``), a third path to the
   same feeds that once had every bug the other two had lost (lesson 10);
3. the newest episode through the **downloader's connection**
   (``feed_auth.urlopen_auth_safe`` with ``enclosure=True``), reading only the
   first 4 KB -- never a whole episode.

Whenever Cast fails, **curl referees** (lesson 2): if curl, run through
``safe_subprocess`` with an argument list and no shell, reads the same address,
it is a Cast bug; if it fails too, it is the publisher's. A dead feed then goes
through **Feed Repair's** search -- public feeds only: a private feed's address
is never sent to any directory, and is written down by its host alone.

``--extras`` also fetches the newest chapters, transcript and artwork through
Cast's own fetches, and ``--stream`` opens the newest episode the way the
player streams it (``podcast_field_check_stream``). Both are item 12's checks.

The report is Markdown, like ``downcast.txt``, with a JSON twin; ``--compare``
reads a previous JSON so a regression stands out. The exit status is 1 when
there is a Cast bug or a regression, so the release checklist can say "it
passes". It uses the network, so it is never a CI gate; its tests use fakes.
The OPML file, and the reports, stay outside the repository.

Politeness: at most two feeds of one site are read at once, every request is
an ordinary read (a feed, an import check's first few kilobytes, an episode's
first 4 KB), and ``--sample`` checks part of a library.
"""

from __future__ import annotations

import argparse
import random
import sys
import threading
import time
import urllib.parse
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from quill.tools.podcast_field_check_report import (
    BUG,
    FeedResult,
    PathResult,
    compare,
    feed_key,
    is_private,
    load_json,
    public_label,
    render_markdown,
    to_json,
    verdict,
)

__all__ = ["Feed", "Probes", "check_feed", "live_probes", "main", "run_all"]

_EPISODE_BYTES = 4096
_TIMEOUT = 20.0
_PER_SITE = 2


@dataclass(frozen=True, slots=True)
class Feed:
    """One subscription from the OPML file."""

    title: str
    url: str
    homepage: str = ""


@dataclass(frozen=True, slots=True)
class Probes:
    """The network, behind questions a test can answer.

    ``read_feed`` returns ``(feed info, permanent new address or "")`` and
    raises on failure; ``import_probe`` returns ``(ok, sentence, new address)``;
    ``open_episode`` and ``curl`` return ``(ok, sentence)`` -- ``curl`` answers
    ``None`` for ok when it could not be run; ``repair`` returns Feed Repair's
    findings as words; ``extras`` returns named optional checks.
    """

    read_feed: Callable[[str], tuple[Any, str]]
    import_probe: Callable[[str], tuple[bool, str, str]]
    open_episode: Callable[[str], tuple[bool, str]]
    curl: Callable[[str, bool], tuple[bool | None, str]]
    repair: Callable[[Feed, str], dict[str, str]] | None = None
    extras: Callable[[Feed, Any, str], dict[str, PathResult]] | None = None


def _plain(error: BaseException) -> str:
    """An error as the sentence Cast says, without its code."""
    return (str(error) or type(error).__name__).split("] ", 1)[-1]


def _timed(call: Callable[[], Any]) -> tuple[Any, BaseException | None, float]:
    started = time.monotonic()
    try:
        return call(), None, time.monotonic() - started
    except Exception as error:  # noqa: BLE001 - every failure is a finding
        return None, error, time.monotonic() - started


def _newest_audio(info: Any) -> Any:
    episodes = [e for e in getattr(info, "episodes", []) or [] if getattr(e, "audio_url", "")]
    return episodes[0] if episodes else None


def check_feed(
    feed: Feed, probes: Probes, *, repair: bool = True, extras: bool = False
) -> FeedResult:
    """Every path for one feed, refereed by curl where Cast failed."""
    private = is_private(feed.url)
    result = FeedResult(
        title=feed.title, feed=public_label(feed.url), key=feed_key(feed.url), private=private
    )
    value, error, seconds = _timed(lambda: probes.read_feed(feed.url))
    info = None
    if error is None:
        info, moved = value
        count = len(getattr(info, "episodes", []) or [])
        detail = f"{count} episode(s)"
        if moved:
            detail += f"; moved permanently to {public_label(moved)}"
        result.reader = PathResult(True, "", seconds, detail)
    else:
        result.reader = PathResult(False, _plain(error), seconds)
    value, error, seconds = _timed(lambda: probes.import_probe(feed.url))
    if error is None:
        ok, sentence, moved = value
        result.import_probe = PathResult(
            bool(ok), sentence, seconds, f"moved to {public_label(moved)}" if moved else ""
        )
    else:
        result.import_probe = PathResult(False, _plain(error), seconds)
    newest = _newest_audio(info) if info is not None else None
    if newest is not None:
        url = str(newest.audio_url)
        result.episode_host = (urllib.parse.urlsplit(url).hostname or "").lower()
        value, error, seconds = _timed(lambda: probes.open_episode(url))
        ok, sentence = value if error is None else (False, _plain(error))
        result.episode = PathResult(bool(ok), sentence, seconds, result.episode_host)
        if not ok:
            curl_ok, said = probes.curl(url, False)
            result.curl_episode = PathResult(curl_ok, said)
    if result.reader.ok is False or result.import_probe.ok is False:
        curl_ok, said = probes.curl(feed.url, True)
        result.curl_feed = PathResult(curl_ok, said)
    if result.reader.ok is False and repair and probes.repair is not None:
        if private:
            result.repair = {"status": "not searched", "note": "a private feed is never sent"}
        else:
            found, error, _s = _timed(lambda: probes.repair(feed, result.reader.sentence))  # type: ignore[misc]
            result.repair = found if error is None else {"status": "error", "note": _plain(error)}
    if extras and info is not None and probes.extras is not None:
        found, error, _s = _timed(lambda: probes.extras(feed, info, result.episode_host))  # type: ignore[misc]
        result.extras = found if error is None else {"extras": PathResult(False, _plain(error))}
    result.verdict = verdict(result)
    return result


def _site(url: str) -> str:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return ".".join(host.split(".")[-2:])


def run_all(
    feeds: Sequence[Feed],
    probes: Probes,
    *,
    workers: int = 6,
    repair: bool = True,
    extras: bool = False,
    progress: Callable[[str], None] | None = None,
) -> list[FeedResult]:
    """Check *feeds* on *workers* threads, at most two of one site at a time."""
    gates: dict[str, threading.Semaphore] = {}
    lock = threading.Lock()
    done = [0]

    def one(feed: Feed) -> FeedResult:
        with lock:
            gate = gates.setdefault(_site(feed.url), threading.Semaphore(_PER_SITE))
        with gate:
            result = check_feed(feed, probes, repair=repair, extras=extras)
        with lock:
            done[0] += 1
            if progress is not None:
                progress(f"[{done[0]}/{len(feeds)}] {result.title}: {result.verdict}")
        return result

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        return list(pool.map(one, feeds))


# -- the live network -------------------------------------------------------------- #


def _live_read_feed(url: str) -> tuple[Any, str]:
    from quill.core.podcasts.feed_reader import fetch_and_parse_feed

    moved: list[str] = []
    info = fetch_and_parse_feed(url, redirected_to=moved)
    return info, (moved[0] if moved else "")


def _live_import_probe(url: str) -> tuple[bool, str, str]:
    from quill.core.podcasts.opml_import import probe_feed

    found = probe_feed(url)
    return found.ok, found.error, found.corrected_url


def _episode_words(error: BaseException) -> str:
    """What the downloader would say about *error* (download_queue's wording)."""
    import urllib.error

    from quill.core import net_public
    from quill.core.podcasts.download_support import reason

    if isinstance(error, urllib.error.HTTPError):
        if error.code in (404, 410):
            return f"This episode is no longer on the publisher's server (HTTP {error.code})."
        if error.code in (408, 425, 429, 500, 502, 503, 504):
            return f"The podcast's server was busy or failed (HTTP {error.code})."
        return f"The podcast's server refused the episode (HTTP {error.code})."
    if isinstance(error, net_public.RefusedAddress):
        return str(error)
    from quill.core.podcasts import feed_problems

    if feed_problems.classify(error).kind == feed_problems.CERTIFICATE:
        return feed_problems.sentence_for(feed_problems.CERTIFICATE)
    return f"The download connection dropped: {reason(error)}"


def _live_open_episode(url: str) -> tuple[bool, str]:
    """The newest episode's first 4 KB, through the downloader's connection.

    The reviewed egress site: the same checked episode connection Cast's
    downloads and Feed Repair use (public addresses, every hop checked, the
    episode redirect limit), with a Range header so nothing more is fetched.
    """
    import urllib.request

    from quill.core import http_client
    from quill.core.podcasts import feed_auth

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": http_client.podcast_user_agent(),
            "Range": f"bytes=0-{_EPISODE_BYTES - 1}",
        },
    )
    try:
        with feed_auth.urlopen_auth_safe(request, timeout=_TIMEOUT, enclosure=True) as response:
            data = response.read(_EPISODE_BYTES)
    except Exception as error:  # noqa: BLE001 - every failure is a finding
        return False, _episode_words(error)
    return (True, "") if data else (False, "The episode answered with no audio.")


def _curl_path() -> str:
    import shutil

    return shutil.which("curl") or ""


def _live_curl(url: str, is_feed: bool) -> tuple[bool | None, str]:
    """curl, the referee: Windows' own TLS stack on the same address.

    Argument list, no shell, through ``safe_subprocess``. An address with a
    user name or password in it is not handed to curl (it would sit on a
    command line), so that failure stays unrefereed.
    """
    import os
    import subprocess

    from quill.core import http_client
    from quill.stability.safe_subprocess import run_subprocess_safely

    curl = _curl_path()
    if not curl:
        return None, "curl is not on PATH"
    parts = urllib.parse.urlsplit(url)
    if parts.username or parts.password:
        return None, "not run: the address carries a sign-in"
    span = "0-65535" if is_feed else f"0-{_EPISODE_BYTES - 1}"
    # A feed's body is kept and looked at the way Cast looks at it: a 200 that
    # is a web page or an empty feed fails for curl too (the December run
    # called eight such publisher problems Cast bugs).
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".body", delete=False) as handle:
        body = handle.name
    args = [
        curl,
        "--silent",
        "--show-error",
        "--location",
        "--max-redirs",
        "30",
        "--max-time",
        "40",
        "--user-agent",
        http_client.podcast_user_agent(),
        "--range",
        span,
        "--output",
        body if is_feed else os.devnull,
        "--write-out",
        "%{http_code} %{num_redirects}",
        url,
    ]
    try:
        done = run_subprocess_safely(args, timeout_seconds=50)
        head = Path(body).read_bytes()[:65536] if is_feed else b""
    except (OSError, subprocess.TimeoutExpired) as error:
        return None, f"curl could not be run: {error}"
    finally:
        Path(body).unlink(missing_ok=True)
    code, _sep, hops = (done.stdout or "").strip().partition(" ")
    if done.returncode == 0 and code.startswith("2"):
        from quill.core.podcasts.feed_problems import sentence_for
        from quill.core.podcasts.opml_import import sniff

        verdict = sniff(head) if is_feed else ""
        if verdict:
            return False, f"HTTP {code}, but curl gets this too: {sentence_for(verdict)}"
        return True, f"HTTP {code}, {hops or 0} redirect(s)"
    said = (done.stderr or "").strip().splitlines()
    return False, (said[-1] if said else f"HTTP {code or 'none'}")


def _live_repair(feed: Feed, sentence: str) -> dict[str, str]:
    from quill.core.podcasts.feed_repair import OldShow, find_repair
    from quill.core.podcasts.feed_repair_sources import live_sources

    findings = find_repair(
        OldShow(feed_url=feed.url, title=feed.title, homepage=feed.homepage),
        live_sources(),
        failure_sentence=sentence,
    )
    best = findings.best
    words = {"status": findings.status}
    if best is not None:
        words["best"] = best.feed_url
        words["note"] = f"{best.confidence}; from {', '.join(best.sources)}"
    if findings.unanswered:
        words["note"] = (words.get("note", "") + " " + " ".join(findings.unanswered)).strip()
    return words


def live_probes(*, stream: bool = False, libmpv: str = "") -> Probes:
    """The real network, through Cast's own code."""
    from quill.tools.podcast_field_check_stream import extras_probe

    return Probes(
        read_feed=_live_read_feed,
        import_probe=_live_import_probe,
        open_episode=_live_open_episode,
        curl=_live_curl,
        repair=_live_repair,
        extras=extras_probe(stream=stream, libmpv=libmpv),
    )


# -- the command ----------------------------------------------------------------------- #


def read_opml(path: Path) -> list[Feed]:
    """Every subscription in *path*, through Cast's own OPML reader."""
    from quill.core.podcasts.opml import decode_opml_bytes, parse_opml

    shows = parse_opml(decode_opml_bytes(path.read_bytes()))
    return [Feed(title=s.title, url=s.feed_url, homepage=s.homepage) for s in shows]


def _version() -> str:
    try:
        from quill.core.release_catalog import installed_version

        return installed_version("cast")
    except Exception:  # noqa: BLE001 - the report says so rather than failing
        return "unknown"


def _choose(feeds: list[Feed], args: argparse.Namespace) -> list[Feed]:
    if args.match:
        feeds = [f for f in feeds if args.match.lower() in f.title.lower()]
    if args.sample and args.sample < len(feeds):
        feeds = random.Random(args.seed).sample(feeds, args.sample)
    if args.limit:
        feeds = feeds[: args.limit]
    return feeds


def main(argv: Sequence[str] | None = None, *, probes: Probes | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m quill.tools.podcast_field_check",
        description="Run a podcast library through QUILL Cast's own feed, import and "
        "episode code, with curl as the referee. Uses the network.",
    )
    parser.add_argument("opml", type=Path, help="the library (kept outside the repository)")
    parser.add_argument("--out", type=Path, help="the Markdown report (JSON beside it)")
    parser.add_argument("--compare", type=Path, help="a previous run's JSON")
    parser.add_argument("--sample", type=int, default=0, help="check N feeds chosen at random")
    parser.add_argument("--seed", type=int, default=2026, help="the sample's seed")
    parser.add_argument("--limit", type=int, default=0, help="check at most N feeds")
    parser.add_argument("--match", default="", help="only feeds whose title contains this")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--no-repair", action="store_true", help="skip Feed Repair")
    parser.add_argument("--extras", action="store_true", help="chapters, transcript, artwork")
    parser.add_argument("--stream", action="store_true", help="open episodes as the player does")
    parser.add_argument("--libmpv", default="", help="libmpv-2.dll for --stream")
    args = parser.parse_args(argv)
    try:
        everything = read_opml(args.opml)
    except Exception as error:  # noqa: BLE001 - say why, plainly
        print(f"Could not read {args.opml.name}: {error}", file=sys.stderr)
        return 2
    feeds = _choose(everything, args)
    if probes is None:
        probes = live_probes(stream=args.stream, libmpv=args.libmpv)
    results = run_all(
        feeds,
        probes,
        workers=args.workers,
        repair=not args.no_repair,
        extras=args.extras or args.stream,
        progress=lambda line: print(line, file=sys.stderr, flush=True),
    )
    now = datetime.now(UTC)
    meta = {
        "when": now.isoformat(timespec="seconds"),
        "version": _version(),
        "opml": args.opml.name,
        "total": len(everything),
        "curl": _curl_path(),
    }
    comparison = None
    if args.compare is not None:
        comparison = compare(results, load_json(args.compare))
        comparison.previous_label = args.compare.name
    out = args.out or Path(f"podcast-field-check-{now:%Y%m%d-%H%M}.md")
    out.write_text(render_markdown(results, meta, comparison), encoding="utf-8")
    out.with_suffix(".json").write_text(to_json(results, meta), encoding="utf-8")
    bugs = sum(1 for r in results if r.verdict == BUG)
    regressions = len(comparison.regressions) if comparison is not None else 0
    print(
        f"Checked {len(results)} feeds: {bugs} Cast bug(s), {regressions} regression(s). "
        f"Report: {out}",
        file=sys.stderr,
    )
    return 1 if bugs or regressions else 0


if __name__ == "__main__":
    raise SystemExit(main())
