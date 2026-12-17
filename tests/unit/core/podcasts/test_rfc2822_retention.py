"""#3257 / #3859: RFC 2822 dates are read as dates in every podcast decision.

Retention read only ISO dates, so every RSS download looked infinitely old and
the age limit deleted all of them on the first sweep; keep-last-N sorted the
raw strings, so "Wed, ..." beat "Mon, ..." whatever the real dates were.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from quill.core.podcasts.models import PodcastEpisode, PodcastSettings, PodcastShow
from quill.core.podcasts.published_date import parse_published, published_key
from quill.core.podcasts.retention import apply_age_limit, apply_keep_last_n
from quill.core.podcasts.sorting import _parse_published
from quill.core.podcasts.subscriptions import PodcastLibrary


def _episode(tmp_path: Path, name: str, published: str) -> PodcastEpisode:
    path = tmp_path / name
    path.write_bytes(b"audio")
    return PodcastEpisode(
        guid=name, title=name, audio_url=f"https://x/{name}", published=published,
        downloaded_path=str(path),
    )  # fmt: skip


def test_both_formats_parse_to_the_same_moment() -> None:
    rfc = parse_published("Mon, 05 Jan 2026 10:00:00 +0000")
    iso = parse_published("2026-01-05T10:00:00+00:00")
    assert rfc == iso == datetime(2026, 1, 5, 10, tzinfo=UTC)
    assert parse_published("not a date") is None
    assert published_key("") == 0.0
    assert _parse_published("2026-01-05T10:00:00Z") == iso.timestamp()  # type: ignore[union-attr]


def test_the_age_limit_keeps_a_recent_rfc2822_download(tmp_path: Path) -> None:
    recent = _episode(tmp_path, "recent.mp3", "Mon, 05 Jan 2026 10:00:00 +0000")
    old = _episode(tmp_path, "old.mp3", "Mon, 06 Oct 2025 10:00:00 +0000")
    unknown = _episode(tmp_path, "unknown.mp3", "sometime last spring")
    show = PodcastShow(id="s1", title="Show", episodes=[recent, old, unknown])
    library = PodcastLibrary(shows=[show])
    library.settings.download_retention_days = 30

    deleted = apply_age_limit(library, now=datetime(2026, 1, 20, tzinfo=UTC))

    assert [episode.guid for _show, episode, _size in deleted] == ["old.mp3"]
    assert recent.downloaded_path and unknown.downloaded_path


def test_keep_last_n_keeps_the_newest_rfc2822_episodes(tmp_path: Path) -> None:
    # String order would keep "Wed" and "Tue" (the oldest two) and drop "Mon".
    newest = _episode(tmp_path, "a.mp3", "Mon, 12 Jan 2026 10:00:00 +0000")
    middle = _episode(tmp_path, "b.mp3", "Wed, 07 Jan 2026 10:00:00 +0000")
    oldest = _episode(tmp_path, "c.mp3", "Tue, 06 Jan 2026 10:00:00 +0000")
    show = PodcastShow(id="s1", title="Show", episodes=[newest, middle, oldest])
    settings = PodcastSettings(retention="keep_last_n", retention_count=2)

    assert apply_keep_last_n(show, settings) == [oldest]
    assert newest.downloaded_path and middle.downloaded_path
