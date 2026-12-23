"""QuillVille and the family's messages: recorded, toasted once, shown once.

``qv.md`` "Talking to the town", Jeff's answers Q-N1 and Q-N3 (2026-12-22). The
frame is the real ``QuillVilleFrame`` over the fake world of
``test_quillville_app``; the toast and the once-only dialog are replaced at
their module seams, so what is asserted is what QuillVille decided to do.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.notifications import load_notifications
from quill.core.quillville.catalog import parse_catalogue
from quill.core.quillville.messages import load_state, target_for
from tests.unit.apps import test_quillville_app as _base
from tests.unit.apps.test_quillville_app import _ROWS, World
from tests.wx_session import patch_call_after

# The frame, its fake world and its harness: test_quillville_app's own fixtures.
harness = _base.harness
make_frame = _base.make_frame
world = _base.world

wx = pytest.importorskip("wx")


@pytest.fixture(autouse=True)
def _own_family_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The shared seen-list file is per worker by default; each test gets its own."""
    monkeypatch.setenv("QUILL_FAMILY_DIR", str(tmp_path / "family"))


def _news(*items: dict[str, Any]) -> Any:
    return parse_catalogue({"schema": 1, "apps": _ROWS, "news": list(items)})


_NOTICE = {
    "id": "2026-12-20-weather-alerts",
    "kind": "notice",
    "date": "2026-12-20",
    "ends": "2099-01-31",
    "title": "Update Quill Weather",
    "summary": "Weather 3.0 can no longer read alerts.",
    "url": "https://community-access.github.io/quill/news/weather.html",
    "target": {"apps": ["weather"], "version_below": "3.1.1"},
}
_URGENT = {
    "id": "2026-12-21-pulled",
    "kind": "urgent",
    "date": "2026-12-21",
    "ends": "2099-01-31",
    "title": "A release was pulled",
    "summary": "Radio 3.0.4 can lose recordings.",
    "target": {"apps": ["radio"]},
}
_STUDIO_ONLY = {
    "id": "2026-12-19-studio",
    "kind": "notice",
    "date": "2026-12-19",
    "ends": "2099-01-31",
    "title": "For Studio users",
    "target": {"apps": ["studio"]},
}


@pytest.fixture
def toasts(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    shown: list[tuple[str, str]] = []

    def fake(title: str, body: str, **_kw: Any) -> object:
        shown.append((title, body))
        return object()

    monkeypatch.setattr("quill.ui.toast.show_toast", fake)
    return shown


def _rows(frame: Any) -> list[str]:
    lst = frame._news_list
    return [lst.GetItemText(row, 1) for row in range(lst.GetItemCount())]


def test_only_messages_for_installed_apps_reach_the_news_page(
    make_frame, world: World, toasts
) -> None:
    world.catalogue = _news(_NOTICE, _STUDIO_ONLY)
    frame = make_frame(world)
    # Weather 3.0.1 is installed; Studio is not.
    assert _rows(frame) == ["Notice: Update Quill Weather"]


def test_every_message_is_recorded_once_and_only_urgent_is_toasted_once(
    make_frame, world: World, toasts
) -> None:
    world.catalogue = _news(_NOTICE, _URGENT)
    frame = make_frame(world)
    targets = [notice.target for notice in load_notifications()]
    assert sorted(targets) == sorted([target_for(i) for i in frame._news_items])
    assert toasts == [("QuillVille urgent message: A release was pulled", _URGENT["summary"])]
    assert load_state().toasted == [_URGENT["id"]]
    frame._populate_news()  # the next refresh says nothing again
    assert len(toasts) == 1
    assert len(load_notifications()) == 2


def test_the_window_shows_each_due_message_once_urgent_first(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_NOTICE, _URGENT)
    frame = make_frame(world)
    shown: list[tuple[str, bool]] = []
    answers = ["close", "later"]

    def dialog(_host: Any, item: Any, *, can_defer: bool = True) -> str:
        shown.append((item.id, can_defer))
        return answers.pop(0)

    monkeypatch.setattr("quill.ui.family_news.show_message_dialog", dialog)
    monkeypatch.setattr(type(frame), "_window_is_open", lambda _self: True)
    frame._show_pending_messages()
    assert shown == [(_URGENT["id"], True), (_NOTICE["id"], True)]
    assert load_state().seen == [_URGENT["id"]]
    # Put off: not again while the window stays open...
    frame._show_pending_messages()
    assert len(shown) == 2
    # ...but the next time it opens, for the last time, with no reminder offered.
    frame._messages_put_off.clear()
    answers.append("later")
    frame._show_pending_messages()
    assert shown[-1] == (_NOTICE["id"], False)
    assert _NOTICE["id"] in load_state().seen


def test_nothing_is_shown_while_the_window_is_in_the_tray(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_NOTICE)
    frame = make_frame(world)
    calls: list[Any] = []
    monkeypatch.setattr(
        "quill.ui.family_news.show_message_dialog", lambda *a, **k: calls.append(a) or "close"
    )
    monkeypatch.setattr(type(frame), "_window_is_open", lambda _self: False)
    frame._show_pending_messages()
    assert calls == []
    assert load_state().seen == []


def test_help_family_news_opens_this_computers_messages(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_NOTICE, _STUDIO_ONLY)
    frame = make_frame(world)
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(
        "quill.ui.family_news.open_family_news", lambda host, **kw: calls.append(kw)
    )
    frame.open_family_news(select_id=_NOTICE["id"])
    assert [item.id for item in calls[0]["items"]] == [_NOTICE["id"]]
    assert calls[0]["select_id"] == _NOTICE["id"]


def test_the_first_start_welcome_comes_before_any_message(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_NOTICE)
    frame = make_frame(world)
    queued = patch_call_after(monkeypatch, lambda *_a, **_k: None)
    frame._settings.welcome_shown = False
    frame._queue_message_dialogs()
    assert len(queued) == 0
    frame._settings.welcome_shown = True
    frame._queue_message_dialogs()
    assert [call[0] for call in queued.calls] == [frame._show_pending_messages]
