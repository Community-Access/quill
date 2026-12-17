"""A feed an OPML import finds dead for good goes to Needs Review at once (podcastfix.md item 6).

Until now it got there only after three refreshes over a week had failed. A
temporary failure (a timeout, a busy server, a host that did not resolve this
once) is still left to the refreshes. No network: the probe's connection, the
task manager and the repair search are faked.
"""

from __future__ import annotations

import socket
import urllib.error
from email.message import Message
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.podcasts import feed_problems, feed_repair_store, opml_import
from quill.core.podcasts.feed_repair import RepairFindings
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.opml import OpmlValidationResult
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import feed_repair_hooks


def _http(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://old.example/feed", code, "x", Message(), None)


def _probe_with(monkeypatch: pytest.MonkeyPatch, error: BaseException) -> OpmlValidationResult:
    def fake(_request: object, **_kwargs: object) -> Any:
        raise error

    monkeypatch.setattr(opml_import.feed_auth, "urlopen_auth_safe", fake)
    monkeypatch.setattr("quill.core.net_retry.time.sleep", lambda _s: None)
    return opml_import.probe_feed("https://old.example/feed")


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (_http(404), feed_problems.GONE),
        (_http(410), feed_problems.REMOVED),
        (_http(503), feed_problems.SERVER),
        (urllib.error.URLError(socket.gaierror(11001, "getaddrinfo")), feed_problems.NO_SUCH_HOST),
        (TimeoutError("slow"), feed_problems.TIMEOUT),
    ],
)
def test_the_import_check_keeps_why_a_feed_failed(
    monkeypatch: pytest.MonkeyPatch, error: BaseException, kind: str
) -> None:
    result = _probe_with(monkeypatch, error)
    assert not result.ok
    assert result.kind == kind
    assert result.error == feed_problems.sentence_for(kind)


def test_the_sweep_carries_the_kind_through(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        opml_import,
        "probe_feed",
        lambda url, **_k: OpmlValidationResult(url, url, False, "gone", kind=feed_problems.GONE),
    )
    results = opml_import.validate_feeds(
        [("Old Show", "https://old.example/feed")], start_interval=0
    )
    assert [(r.title, r.kind) for r in results] == [("Old Show", feed_problems.GONE)]


class _Now:
    def submit(self, _name: str, func: Any, *, on_success: Any, on_failure: Any) -> None:
        try:
            result = func()
        except Exception as error:  # noqa: BLE001
            on_failure("op", error)
        else:
            on_success("op", result)


def _host(**settings: Any) -> SimpleNamespace:
    library = PodcastLibrary(
        shows=[
            PodcastShow(id=f"s{n}", title=f"Show {n}", feed_url=f"https://old.example/{n}")
            for n in range(1, 6)
        ]
    )
    for key, value in settings.items():
        setattr(library.settings, key, value)
    spoken: list[str] = []
    return SimpleNamespace(
        _podcast_library=library,
        _safe_mode=False,
        _task_manager=_Now(),
        _save_podcast_library=lambda: None,
        _announce=lambda text, **_k: spoken.append(text),
        spoken=spoken,
    )


def _results() -> list[OpmlValidationResult]:
    url = "https://old.example/{}".format
    return [
        OpmlValidationResult("Show 1", url(1), False, "404", kind=feed_problems.GONE),
        OpmlValidationResult("Show 2", url(2), False, "410", kind=feed_problems.REMOVED),
        OpmlValidationResult("Show 3", url(3), False, "slow", kind=feed_problems.TIMEOUT),
        OpmlValidationResult("Show 4", url(4), False, "busy", kind=feed_problems.SERVER),
        OpmlValidationResult("Show 5", url(5), True),
    ]


def test_only_a_feed_gone_for_good_is_sent_to_feed_repair(monkeypatch: pytest.MonkeyPatch) -> None:
    host = _host()
    asked: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(
        feed_repair_hooks,
        "start_search",
        lambda _host, show, **kw: asked.append((show.id, kw)) or True,
    )
    assert feed_repair_hooks.queue_dead_imports(host, _results()) == 2
    assert [show_id for show_id, _ in asked] == ["s1", "s2"]  # never a timeout or a busy server
    assert all(kw["silent"] and kw["kind"] for _id, kw in asked)
    library = host._podcast_library
    assert feed_repair_store.failing_since(library, library.find_show("s1"))
    assert not feed_repair_store.failing_since(library, library.find_show("s3"))


def test_a_dead_import_waits_in_needs_review_without_a_word(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    host = _host()
    monkeypatch.setattr(
        feed_repair_hooks,
        "find_repair",
        lambda old, _sources, **kw: RepairFindings(old=old, failure_kind=kw["failure_kind"]),
    )
    monkeypatch.setattr(
        "quill.core.podcasts.feed_repair_sources.live_sources", lambda: SimpleNamespace()
    )
    assert feed_repair_hooks.queue_dead_imports(host, _results()[:1]) == 1
    library = host._podcast_library
    assert feed_repair_store.in_review(library, library.find_show("s1"))
    assert host.spoken == []  # the import says one sentence for all of them


def test_nothing_is_sent_when_the_listener_turned_it_off(monkeypatch: pytest.MonkeyPatch) -> None:
    host = _host()
    monkeypatch.setattr(feed_repair_hooks, "search_enabled", lambda _host: False)
    monkeypatch.setattr(
        feed_repair_hooks, "start_search", lambda *_a, **_k: pytest.fail("searched")
    )
    assert feed_repair_hooks.queue_dead_imports(host, _results()) == 0


def test_nothing_is_sent_in_safe_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    host = _host()
    host._safe_mode = True
    monkeypatch.setattr(
        feed_repair_hooks, "start_search", lambda *_a, **_k: pytest.fail("searched")
    )
    assert feed_repair_hooks.queue_dead_imports(host, _results()) == 0


class _Label:
    def __init__(self) -> None:
        self.text = ""

    def SetLabel(self, text: str) -> None:  # noqa: N802 - wx's name
        self.text = text

    def GetLabel(self) -> str:  # noqa: N802 - wx's name
        return self.text


class _Button:
    def Enable(self, _on: bool) -> None:  # noqa: N802 - wx's name
        pass


def test_the_import_says_how_many_went_to_needs_review(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.ui.podcasts.opml_import_dialog import OpmlImportDialog

    host = _host()
    monkeypatch.setattr(feed_repair_hooks, "start_search", lambda *_a, **_k: True)
    spoken: list[str] = []
    finished: list[bool] = []
    dialog = SimpleNamespace(
        _library=host._podcast_library,
        _host=host,
        _cancelled=False,
        _running=True,
        _results=[],
        _cancel_check_btn=_Button(),
        _status=_Label(),
        _announce=spoken.append,
        _on_library_changed=lambda: None,
        _finish=lambda: finished.append(True),
    )
    dialog._set_status = lambda text: OpmlImportDialog._set_status(dialog, text)
    dialog._queue_dead_feeds = lambda: OpmlImportDialog._queue_dead_feeds(dialog)
    OpmlImportDialog._on_validated(dialog, _results())
    assert spoken[-1] == (
        "Checked 5 feeds: 4 unreachable. 2 podcasts that are gone for good went to "
        "Needs Review, where Cast looks for the new address."
    )
    assert finished == [True]
