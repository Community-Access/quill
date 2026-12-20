"""Follow Cursor keeps the selection moving without stealing focus (#4690 row 33)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.main_frame_read_aloud import ReadAloudMixin


def _host(focus):
    calls: list[tuple] = []
    editor = SimpleNamespace(
        SetSelection=lambda s, e: calls.append(("select", s, e)),
        SetFocus=lambda: calls.append(("focus",)),
    )
    host = SimpleNamespace(
        settings=SimpleNamespace(read_aloud_follow_cursor=True),
        editor=editor,
        _wx=SimpleNamespace(Window=SimpleNamespace(FindFocus=lambda: focus)),
        _set_status=lambda m: None,
    )
    return host, calls


def test_selection_follows_but_focus_stays_with_the_other_control() -> None:
    host, calls = _host(focus=object())
    ReadAloudMixin._on_read_aloud_progress(host, 3, 9)
    assert calls == [("select", 3, 9)]


def test_focus_returns_to_the_editor_only_when_nothing_has_it() -> None:
    host, calls = _host(focus=None)
    ReadAloudMixin._on_read_aloud_progress(host, 3, 9)
    assert calls == [("select", 3, 9), ("focus",)]
