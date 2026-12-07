"""Cast URL guards from the redirect/SSRF family (#3845): #2416, #3012, #3482."""

from __future__ import annotations

import importlib.util
import sys
import types
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from quill.core.net_public import NotPublicAddress
from quill.core.podcasts import chapters, feed_auth, transcripts

# --- #2416: feed-supplied addresses stay off the home network -----------------


def _redirect(old: str, new: str) -> object:
    handler = feed_auth._AuthStrippingRedirectHandler()
    return handler.redirect_request(urllib.request.Request(old), None, 302, "Found", {}, new)


def test_redirect_from_public_into_lan_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.core.net_public as net_public

    monkeypatch.setattr(net_public, "host_is_private", lambda host: host != "feeds.example")
    with pytest.raises(NotPublicAddress):
        _redirect("https://feeds.example/c.json", "http://169.254.169.254/latest")


def test_redirect_to_ftp_refused() -> None:
    with pytest.raises(NotPublicAddress):
        _redirect("https://feeds.example/c.json", "ftp://feeds.example/c.json")


def test_redirect_within_public_internet_followed(monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.core.net_public as net_public

    monkeypatch.setattr(net_public, "host_is_private", lambda host: False)
    assert _redirect("https://feeds.example/c.json", "https://cdn.example/c.json") is not None


@pytest.mark.parametrize(
    "url", ["http://192.168.1.1/chapters.json", "http://127.0.0.1:8080/x", "http://nas.local/x"]
)
def test_chapters_and_transcripts_refuse_a_local_host(
    url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(*_a: object, **_k: object) -> object:
        raise AssertionError("nothing may be fetched")

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", boom)
    with pytest.raises(chapters.ChaptersError):
        chapters._fetch_chapters_bytes(url)
    with pytest.raises(transcripts.TranscriptError):
        transcripts._fetch_transcript_bytes(url)


# --- #3012: the header is computed for the address actually fetched ----------


def test_alternate_enclosure_gets_its_own_auth_decision(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.podcasts import show_policy
    from quill.ui.podcasts import manager_dialog, show_actions

    asked: list[str] = []

    def header_for(_show: object, url: str) -> str:
        asked.append(url)
        return "Basic secret" if url.startswith("https://feed-host/") else ""

    monkeypatch.setattr(feed_auth, "auth_header_for_url", header_for)
    monkeypatch.setattr(
        show_policy, "audio_url", lambda *_a: "https://other-cdn.example/ep-small.mp3"
    )
    monkeypatch.setattr(manager_dialog, "episode_destination", lambda *_a: Path("ep.mp3"))
    queued: dict[str, Any] = {}

    class Queue:
        def enqueue(self, _item: str, **kwargs: Any) -> None:
            queued.update(kwargs)

    show = types.SimpleNamespace(id="s1")
    episode = types.SimpleNamespace(guid="g1", audio_url="https://feed-host/ep.mp3")
    show_actions.enqueue_episode_download(
        Queue(),  # type: ignore[arg-type]
        Path("."),
        show,  # type: ignore[arg-type]
        episode,  # type: ignore[arg-type]
        library=object(),
    )
    assert queued["url"] == "https://other-cdn.example/ep-small.mp3"
    assert queued["auth_header"] == ""
    assert asked == ["https://other-cdn.example/ep-small.mp3"]


# --- #3482: the sample provider never sends a made-up token -------------------


def _sample() -> types.ModuleType:
    path = (
        Path(__file__).resolve().parents[3]
        / "quill"
        / "quillins_bundled"
        / "cast-premium-auth"
        / "extension.py"
    )
    spec = importlib.util.spec_from_file_location("cast_premium_auth_sample", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules.pop("cast_premium_auth_sample", None)
    spec.loader.exec_module(module)
    return module


class _Api:
    def __init__(self, token: object) -> None:
        self.storage: dict[str, object] = {"api_token": token}

    def get_storage(self, key: str) -> object:
        return self.storage.get(key)

    def set_storage(self, key: str, value: object) -> None:
        self.storage[key] = value


@pytest.mark.parametrize("token", [None, "", "  "])
def test_sample_sends_no_header_without_a_token(token: object) -> None:
    module = _sample()
    api = _Api(token)
    module.feed_auth_header(api, {})
    assert api.storage[module._RESULT_KEY] == ""


def test_sample_sends_the_stored_token() -> None:
    module = _sample()
    api = _Api("abc")
    module.feed_auth_header(api, {})
    assert api.storage[module._RESULT_KEY] == "Bearer abc"
