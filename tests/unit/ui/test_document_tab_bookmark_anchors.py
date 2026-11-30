"""_DocumentTab is a slots dataclass: bookmark_anchors must be a declared field."""

from __future__ import annotations

from quill.ui.main_frame import _DocumentTab


def _tab() -> _DocumentTab:
    return _DocumentTab(panel=None, editor=None, document=None)  # type: ignore[arg-type]


def test_tab_accepts_bookmark_anchors() -> None:
    tab = _tab()
    assert tab.bookmark_anchors == {}
    tab.bookmark_anchors = {"a": "x"}
    assert tab.bookmark_anchors == {"a": "x"}


def test_anchor_default_not_shared() -> None:
    one = _tab()
    two = _tab()
    one.bookmark_anchors["k"] = "v"
    assert two.bookmark_anchors == {}
