"""An article already open in the editor follows a change to its Read-Only Guard.

Both editors decide a document's guard when it loads, and opening a file that is
already open only brings it forward. So a SwiftLetter article whose account lost
(or gained) edit rights since kept its old state until the tab or window closed.
Each host now reads the guard again once the article is in front.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from quill.apps.lite_window_wordpress_host import LiteWordPressHost
from quill.ui.main_frame_wordpress import QuillWordPressHost


def _quill(path: Path, guarded: dict[Path, bool]) -> tuple[Any, Any]:
    document = SimpleNamespace(path=str(path), source_metadata={"read_only_guard": False})
    frame = SimpleNamespace(document=document, editable=[])

    def refresh() -> None:
        flag = document.source_metadata.get("read_only_guard")
        read_only = flag if flag is not None else guarded.get(path, False)
        document.source_metadata["read_only_guard"] = read_only
        frame.editable.append(not read_only)

    frame.open_file = lambda _path: None  # already open: only switches to its tab
    frame._refresh_read_only_state = refresh
    return QuillWordPressHost(frame), frame


def test_quill_reads_the_guard_again_for_an_article_already_open(tmp_path):
    path = tmp_path / "garden.md"
    guarded = {path: True}  # the guard set since the tab opened
    host, frame = _quill(path, guarded)
    host.open_path(path)
    assert frame.document.source_metadata["read_only_guard"] is True
    assert frame.editable == [False]


def test_quill_leaves_another_document_alone(tmp_path):
    host, frame = _quill(tmp_path / "other.md", {})
    host.open_path(tmp_path / "garden.md")
    assert frame.document.source_metadata == {"read_only_guard": False}
    assert frame.editable == []


def test_quill_lite_reapplies_the_guard_in_the_window_that_has_it(tmp_path):
    path = tmp_path / "garden.md"
    calls: list[Any] = []
    window = SimpleNamespace(
        apply_read_only_guard=lambda p: calls.append(("guard", p)),
        _sync_check_items=lambda: calls.append("menu"),
    )
    app = SimpleNamespace(
        open_path=lambda _p: True,
        _frame_for=lambda p: window if p == path else None,
    )
    host = LiteWordPressHost(SimpleNamespace(app=app))
    host.open_path(path)
    assert calls == [("guard", path), "menu"]


def test_quill_lite_with_no_window_for_the_file_does_nothing_more(tmp_path):
    app = SimpleNamespace(open_path=lambda _p: True, _frame_for=lambda _p: None)
    LiteWordPressHost(SimpleNamespace(app=app)).open_path(tmp_path / "garden.md")
