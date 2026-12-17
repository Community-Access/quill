"""Build the chapter-finding corpus from podcasts that publish their own chapters.

A **developer measurement tool, run by a person, never by the app**. It reads a
list of podcast feeds, keeps the episodes that carry both a Podcasting 2.0
``<podcast:chapters>`` document and a timed ``<podcast:transcript>`` (WebVTT,
SRT or JSON), and writes one case per episode for
``python -m quill.tools.chapter_eval``. See ``docs/design/chapter-eval.md``.

It reaches the network, so it only ever runs when somebody types it. Feeds,
chapters and transcripts are fetched through Cast's own reviewed fetchers
(:func:`feed_reader.fetch_and_parse_feed`, :func:`chapters.fetch_and_parse_chapters`,
:func:`transcripts.fetch_transcript_cues`), so this tool writes no parser of its
own. The one fetch it does itself is the optional audio download behind
``--with-audio``, for the silence tier; that is its entry in the network egress
audit.

Transcripts are other people's copyrighted work, so the corpus is written
**outside the repository** (default: ``%LOCALAPPDATA%\\QuillVille\\dev\\chapter-eval``).
Only the feed list is committed. Everything downloaded is data: parsed, never
executed.

Usage::

    python -m quill.tools.chapter_eval_corpus probe --feeds quill/tools/chapter_eval_feeds.json
    python -m quill.tools.chapter_eval_corpus build --feeds quill/tools/chapter_eval_feeds.json
        [--out DIR] [--per-feed 3] [--min-chapters 3] [--scan 25] [--with-audio]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from quill.core.podcasts.chapter_eval import Mark
from quill.core.podcasts.chapter_eval_cases import EvalCase, default_corpus_dir, save_case

#: The committed feed list: show names and feed addresses, nothing else.
DEFAULT_FEEDS = Path(__file__).with_name("chapter_eval_feeds.json")

#: An audio file larger than this is not downloaded.
_MAX_AUDIO_BYTES = 400_000_000
_AUDIO_TIMEOUT_SECONDS = 60.0


@dataclass(frozen=True, slots=True)
class FeedEntry:
    show: str
    feed_url: str


def read_feed_list(path: Path) -> list[FeedEntry]:
    """``[{"show": ..., "feed_url": ...}, ...]`` from *path*. Bad rows are skipped."""
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("feeds", []) if isinstance(data, dict) else data
    feeds: list[FeedEntry] = []
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and str(row.get("feed_url", "")).startswith("https://"):
            feeds.append(FeedEntry(str(row.get("show", "")), str(row["feed_url"])))
    return feeds


def slug(text: str, *, limit: int = 60) -> str:
    """A file-name-safe slug (lowercase ASCII words joined by hyphens)."""
    words = re.findall(r"[a-z0-9]+", text.casefold())
    out = "-".join(words)[:limit].strip("-")
    return out or "untitled"


def case_path(out_dir: Path, show: str, episode_title: str, guid: str) -> Path:
    digest = hashlib.sha256(guid.encode("utf-8")).hexdigest()[:10]
    return out_dir / slug(show) / f"{slug(episode_title, limit=50)}-{digest}.json"


def _download_audio(url: str, dest: Path) -> bool:
    """Stream one episode's audio to *dest* (the ``--with-audio`` egress site).

    HTTPS or HTTP only, never a private address, size-capped, written to a
    ``.part`` file and renamed only when complete. Returns whether it worked.
    """
    import shutil
    import urllib.error
    import urllib.parse
    import urllib.request

    from quill.core import http_client
    from quill.core.net import verified_ssl_context
    from quill.core.net_public import host_is_private
    from quill.core.podcasts import transport

    if not transport.is_allowed(url):
        return False
    if host_is_private(urllib.parse.urlsplit(url).hostname or ""):
        return False
    request = urllib.request.Request(url, headers={"User-Agent": http_client.podcast_user_agent()})
    partial = dest.with_suffix(dest.suffix + ".part")
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with (
            urllib.request.urlopen(
                request, timeout=_AUDIO_TIMEOUT_SECONDS, context=verified_ssl_context()
            ) as resp,
            partial.open("wb") as handle,
        ):
            written = 0
            while chunk := resp.read(1 << 20):
                written += len(chunk)
                if written > _MAX_AUDIO_BYTES:
                    raise OSError("audio file is larger than the corpus accepts")
                handle.write(chunk)
        shutil.move(str(partial), str(dest))
        return True
    except (urllib.error.URLError, TimeoutError, OSError):
        partial.unlink(missing_ok=True)
        return False


def _audio_suffix(url: str) -> str:
    match = re.search(r"\.(mp3|m4a|aac|ogg|opus|mp4)(?:$|\?)", url.casefold())
    return f".{match.group(1)}" if match else ".mp3"


@dataclass(slots=True)
class FeedReport:
    show: str
    feed_url: str
    episodes_seen: int = 0
    with_both: int = 0
    with_chapters: int = 0
    with_transcript: int = 0
    kept: int = 0
    notes: str = ""


def _feed_episodes(entry: FeedEntry) -> tuple[str, list[object]]:
    from quill.core.podcasts.feed_reader import fetch_and_parse_feed

    info = fetch_and_parse_feed(entry.feed_url)
    return info.title, list(info.episodes)


def _has_both(episode: object) -> bool:
    from quill.core.podcasts import transcript_choice

    chapters_url = str(getattr(episode, "chapters_url", ""))
    transcript_url = str(getattr(episode, "transcript_url", ""))
    transcript_type = str(getattr(episode, "transcript_type", ""))
    return bool(
        chapters_url
        and transcript_url
        and transcript_choice.carries_timings(transcript_type, transcript_url)
    )


def probe(feeds: Sequence[FeedEntry], *, scan: int) -> list[FeedReport]:
    """How many of each feed's newest *scan* episodes carry both tags. No transcripts read."""
    reports: list[FeedReport] = []
    for entry in feeds:
        report = FeedReport(entry.show, entry.feed_url)
        try:
            _, episodes = _feed_episodes(entry)
        except Exception as error:  # noqa: BLE001 - report, keep going
            report.notes = f"feed failed: {error}"
            reports.append(report)
            continue
        recent = episodes[:scan]
        report.episodes_seen = len(recent)
        report.with_both = sum(1 for e in recent if _has_both(e))
        report.with_chapters = sum(1 for e in recent if getattr(e, "chapters_url", ""))
        report.with_transcript = sum(1 for e in recent if getattr(e, "transcript_url", ""))
        reports.append(report)
    return reports


def build(
    feeds: Sequence[FeedEntry],
    out_dir: Path,
    *,
    per_feed: int = 3,
    min_chapters: int = 3,
    scan: int = 25,
    with_audio: bool = False,
    log: TextIO | None = None,
) -> list[FeedReport]:
    """Collect up to *per_feed* cases from each feed into *out_dir*."""
    from quill.core.podcasts.chapters import fetch_and_parse_chapters
    from quill.core.podcasts.transcripts import fetch_transcript_cues

    def say(text: str) -> None:
        print(text, file=log or sys.stderr)

    reports: list[FeedReport] = []
    for entry in feeds:
        report = FeedReport(entry.show, entry.feed_url)
        reports.append(report)
        try:
            feed_title, episodes = _feed_episodes(entry)
        except Exception as error:  # noqa: BLE001
            report.notes = f"feed failed: {error}"
            say(f"{entry.show}: {report.notes}")
            continue
        show = entry.show or feed_title
        reasons: dict[str, int] = {}
        for episode in episodes[:scan]:
            if report.kept >= per_feed:
                break
            report.episodes_seen += 1
            if not _has_both(episode):
                continue
            report.with_both += 1
            title = str(getattr(episode, "title", ""))
            guid = str(getattr(episode, "guid", ""))
            try:
                chapters = fetch_and_parse_chapters(str(getattr(episode, "chapters_url", "")))
            except Exception:  # noqa: BLE001
                reasons["chapters unreadable"] = reasons.get("chapters unreadable", 0) + 1
                continue
            if len(chapters) < min_chapters:
                reasons["too few chapters"] = reasons.get("too few chapters", 0) + 1
                continue
            try:
                cues = fetch_transcript_cues(
                    str(getattr(episode, "transcript_url", "")),
                    str(getattr(episode, "transcript_type", "")),
                )
            except Exception:  # noqa: BLE001
                reasons["transcript unreadable"] = reasons.get("transcript unreadable", 0) + 1
                continue
            cues = [c for c in cues if c.text.strip()]
            if len(cues) < 20:
                reasons["transcript too short"] = reasons.get("transcript too short", 0) + 1
                continue
            duration_ms = int(getattr(episode, "duration_seconds", 0) or 0) * 1000
            last_cue = max(c.end_ms for c in cues)
            if duration_ms <= 0 or duration_ms < last_cue:
                duration_ms = max(duration_ms, last_cue)
            marks = tuple(Mark(c.start_ms, c.title) for c in chapters)
            if marks[-1].start_ms >= duration_ms:
                reasons["chapters past the end"] = reasons.get("chapters past the end", 0) + 1
                continue
            path = case_path(out_dir, show, title, guid or title)
            audio_path: Path | None = None
            if with_audio:
                audio_url = str(getattr(episode, "audio_url", ""))
                target = path.with_suffix(_audio_suffix(audio_url))
                if target.is_file() or _download_audio(audio_url, target):
                    audio_path = target
            save_case(
                EvalCase(
                    episode_id=guid,
                    show_title=show,
                    duration_ms=duration_ms,
                    chapters=marks,
                    cues=tuple(cues),
                    episode_title=title,
                    feed_url=entry.feed_url,
                    audio_path=audio_path,
                ),
                path,
            )
            report.kept += 1
            say(f"{show}: kept {title!r} ({len(marks)} chapters, {len(cues)} cues)")
        report.notes = ", ".join(f"{k}: {v}" for k, v in sorted(reasons.items()))
    return reports


def _print_reports(reports: Sequence[FeedReport], *, verb: str) -> None:
    for r in reports:
        line = f"{r.show}: {r.episodes_seen} episodes looked at, {r.with_both} with both tags"
        if verb == "probe":
            line += f" ({r.with_chapters} with chapters, {r.with_transcript} with a transcript)"
        if verb == "build":
            line += f", {r.kept} kept"
        if r.notes:
            line += f". {r.notes}"
        print(line)
    if verb == "build":
        kept = sum(r.kept for r in reports)
        shows = sum(1 for r in reports if r.kept)
        print(f"Total: {kept} episodes from {shows} podcasts.")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m quill.tools.chapter_eval_corpus",
        description="Build the chapter-finding corpus (needs the network; developer use only).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("probe", "build"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--feeds", type=Path, default=DEFAULT_FEEDS)
        cmd.add_argument("--scan", type=int, default=25, help="newest episodes to look at")
        if name == "build":
            cmd.add_argument("--out", type=Path, default=None)
            cmd.add_argument("--per-feed", type=int, default=3)
            cmd.add_argument("--min-chapters", type=int, default=3)
            cmd.add_argument("--with-audio", action="store_true")
    args = parser.parse_args(argv)
    feeds = read_feed_list(args.feeds)
    if not feeds:
        print(f"No feeds in {args.feeds}.")
        return 2
    if args.command == "probe":
        _print_reports(probe(feeds, scan=args.scan), verb="probe")
        return 0
    out_dir: Path = args.out or default_corpus_dir()
    reports = build(
        feeds,
        out_dir,
        per_feed=args.per_feed,
        min_chapters=args.min_chapters,
        scan=args.scan,
        with_audio=args.with_audio,
    )
    from quill.core.storage import write_json_atomic

    write_json_atomic(
        out_dir / "_manifest.json",
        {
            "feeds": [
                {"show": r.show, "feed_url": r.feed_url, "kept": r.kept, "notes": r.notes}
                for r in reports
            ]
        },
    )
    _print_reports(reports, verb="build")
    print(f"Corpus written to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
