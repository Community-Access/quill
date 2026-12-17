"""#2416: use the queue's real download entry point, with no DNS or socket traffic."""

from __future__ import annotations

import io
import threading
import urllib.error
import urllib.request
from email.message import Message
from pathlib import Path
from unittest.mock import Mock

import pytest

from quill.core import net_public
from quill.core.podcasts import download_queue as queue
from quill.core.podcasts import feed_auth


def _save(path: Path, url: str) -> str:
    return queue._fetch_chunked(
        url,
        path,
        pause_event=threading.Event(),
        cancel_event=threading.Event(),
        on_progress=lambda *_: None,
    )


class _Episode(io.BytesIO):
    headers = {"Content-Length": "5"}


@pytest.fixture
def network(monkeypatch: pytest.MonkeyPatch) -> tuple[Mock, Mock]:
    # Keep even a missing guard offline. Only synthetic hostnames and short byte strings.
    monkeypatch.setattr(net_public, "_proxy_for", lambda *_: "")
    lookup = Mock(return_value=["93.184.216.34"])
    monkeypatch.setattr(net_public, "_lookup", lookup)
    opened = Mock(return_value=_Episode(b"audio"))
    monkeypatch.setattr(urllib.request.OpenerDirector, "open", opened)
    return lookup, opened


def _move(target: str) -> urllib.error.HTTPError:
    headers = Message()
    headers["Location"] = target
    return urllib.error.HTTPError("https://media.example/show", 302, "Found", headers, io.BytesIO())


@pytest.mark.parametrize("scheme", ["http", "https"])
def test_public_episode_downloads_in_either_scheme(
    network: tuple[Mock, Mock], tmp_path: Path, scheme: str
) -> None:
    lookup, opened = network
    path = tmp_path / "episode.mp3"
    assert _save(path, f"{scheme}://media.example/show") == "completed"
    assert path.read_bytes() == b"audio"
    lookup.assert_called_once_with("media.example", 443 if scheme == "https" else 80)
    opened.assert_called_once()


def test_public_policy_refusal_does_not_retry_or_replace_the_episode(
    network: tuple[Mock, Mock], tmp_path: Path
) -> None:
    lookup, opened = network
    lookup.side_effect = net_public.NotPublicAddress("Not a public destination.")
    path = tmp_path / "episode.mp3"
    path.write_bytes(b"keep")
    with pytest.raises(queue.DownloadRefusedError):
        _save(path, "https://media.example/show")
    opened.assert_not_called()
    assert path.read_bytes() == b"keep"


def test_each_redirect_uses_a_fresh_decision(network: tuple[Mock, Mock], tmp_path: Path) -> None:
    lookup, opened = network
    lookup.side_effect = [["93.184.216.34"], net_public.NotPublicAddress("Not public.")]
    opened.side_effect = [_move("https://cdn.example/song"), _Episode(b"audio")]
    with pytest.raises(queue.DownloadRefusedError):
        _save(tmp_path / "episode.mp3", "https://media.example/show")
    assert opened.call_count == 1
    assert lookup.call_count == 2


def test_relative_then_cross_origin_redirect_preserves_resume_but_drops_auth(
    network: tuple[Mock, Mock], tmp_path: Path
) -> None:
    lookup, opened = network
    opened.side_effect = [
        _move("/next part?clip=a%20b"),
        _move("https://cdn.example/song"),
        _Episode(b"audio"),
    ]
    path = tmp_path / "episode.mp3"
    (tmp_path / "episode.mp3.part").write_bytes(b"au")
    (tmp_path / "episode.mp3.part.meta").write_text('"v1"', encoding="utf-8")
    assert (
        queue._fetch_chunked(
            "https://media.example/show",
            path,
            auth_header="Synthetic",
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda *_: None,
        )
        == "completed"
    )
    requests = [call.args[0] for call in opened.call_args_list]
    assert requests[1].full_url == "https://media.example/next%20part?clip=a%20b"
    assert [r.get_header("Authorization") for r in requests] == ["Synthetic", "Synthetic", None]
    assert all(r.get_header("Range") == "bytes=2-" for r in requests)
    assert [c.args[0] for c in lookup.call_args_list] == [
        "media.example",
        "media.example",
        "cdn.example",
    ]
    assert path.read_bytes() == b"audio"


def test_public_https_episode_may_move_to_http(network: tuple[Mock, Mock], tmp_path: Path) -> None:
    """A public episode is public audio either way: maccast.com and a voxnest
    show move https episodes to http, and curl and other apps follow."""
    _, opened = network
    opened.side_effect = [_move("http://cdn.example/song"), _Episode(b"audio")]
    assert _save(tmp_path / "episode.mp3", "https://media.example/show") == "completed"
    assert [c.args[0].full_url for c in opened.call_args_list][-1] == "http://cdn.example/song"


def test_private_https_episode_redirect_cannot_downgrade(
    network: tuple[Mock, Mock], tmp_path: Path
) -> None:
    _, opened = network
    opened.side_effect = [_move("http://media.example/song"), _Episode(b"audio")]
    with pytest.raises(queue.DownloadRefusedError):
        queue._fetch_chunked(
            "https://media.example/show",
            tmp_path / "episode.mp3",
            auth_header="Synthetic",
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda *_: None,
        )
    assert opened.call_count == 1


def test_a_long_measurement_chain_is_followed(network: tuple[Mock, Mock], tmp_path: Path) -> None:
    """Ten hops of podtrac/pdst.fm/pscrb.fm prefixes, as 130 real feeds have."""
    _, opened = network
    opened.side_effect = [*(_move(f"/hop-{i}") for i in range(10)), _Episode(b"audio")]
    assert _save(tmp_path / "episode.mp3", "https://media.example/show") == "completed"


def test_redirect_limit_is_enforced(network: tuple[Mock, Mock], tmp_path: Path) -> None:
    _, opened = network
    limit = feed_auth.EPISODE_MAX_REDIRECTS
    opened.side_effect = [_move(f"/part-{i}") for i in range(limit + 2)]
    with pytest.raises(queue.DownloadRefusedError):
        _save(tmp_path / "episode.mp3", "https://media.example/show")
    assert opened.call_count == limit + 1


def test_refusal_frees_the_worker_and_does_not_reconnect(
    network: tuple[Mock, Mock], tmp_path: Path
) -> None:
    lookup, opened = network
    lookup.side_effect = [net_public.NotPublicAddress("Not public."), ["93.184.216.34"]]
    finished = threading.Event()
    worker = queue.PodcastDownloadQueue(
        max_concurrent=1, reconnect_enabled=True, on_completed=lambda _: finished.set()
    )
    try:
        for name in ("first", "second"):
            worker.enqueue(
                name,
                show_id="show",
                episode_guid=name,
                url=f"https://media.example/{name}.mp3",
                destination=tmp_path / f"{name}.mp3",
            )
        assert finished.wait(timeout=5)
        first = worker.get("first")
        assert first is not None and first.status == "failed" and first.error_kind == "refused"
        assert first.reconnect_attempts == 0
        assert not (tmp_path / "first.mp3").exists()
        assert (tmp_path / "second.mp3").read_bytes() == b"audio"
        opened.assert_called_once()
    finally:
        worker.shutdown()


def test_the_listener_chooses_the_episode_redirect_limit() -> None:
    """Preferences: "Most redirects an episode link may follow" (5 to 50)."""
    from quill.core.podcasts import feed_auth

    try:
        assert feed_auth.episode_max_redirects() == feed_auth.EPISODE_MAX_REDIRECTS
        feed_auth.set_episode_redirect_limit(lambda: 30)
        assert feed_auth.episode_max_redirects() == 30
        feed_auth.set_episode_redirect_limit(lambda: 500)
        assert feed_auth.episode_max_redirects() == 50
        feed_auth.set_episode_redirect_limit(lambda: 1)
        assert feed_auth.episode_max_redirects() == 5
        feed_auth.set_episode_redirect_limit(lambda: "nonsense")
        assert feed_auth.episode_max_redirects() == feed_auth.EPISODE_MAX_REDIRECTS
    finally:
        feed_auth.set_episode_redirect_limit(None)


def test_the_setting_reaches_downloads_from_the_library() -> None:
    from quill.core.podcasts import feed_auth, settings_catalog
    from quill.core.podcasts.settings_resolver import set_value
    from quill.core.podcasts.settings_types import LEVEL_GLOBAL
    from quill.core.podcasts.show_policy import setting
    from quill.core.podcasts.subscriptions import PodcastLibrary

    library = PodcastLibrary()
    assert setting(library, None, "episode_max_redirects") == 15
    definition = settings_catalog.definition("episode_max_redirects")
    assert definition is not None
    set_value(library, definition, 25, level=LEVEL_GLOBAL)
    try:
        feed_auth.set_episode_redirect_limit(
            lambda: setting(library, None, "episode_max_redirects")
        )
        assert feed_auth.episode_max_redirects() == 25
    finally:
        feed_auth.set_episode_redirect_limit(None)
