"""Bookmarks: Go To and List Bookmarks write the memory file once, not per row (#4706 Row 17).

Re-anchoring a bookmark persisted it through ``set_bookmarks`` and then
``set_anchors`` -- two whole-file synchronous writes -- and List Bookmarks
re-anchors every row it lists, so a list of ten moved bookmarks wrote the
file twenty times on the UI thread before the list appeared.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.bookmark_anchor import capture_anchor
from quill.core.bookmarks import DocumentMemory
from tests.unit.ui.test_main_frame_navigation import _build_frame


class _CountingMemory(DocumentMemory):
    def __init__(self, path: Path) -> None:
        super().__init__(path=path, documents={})
        self.writes = 0

    def save(self) -> None:
        self.writes += 1
        super().save()


ORIGINAL = "one\ntwo\nthree\nfour\n"
#: Five characters inserted at the top move every anchored bookmark by five.
EDITED = "zero\n" + ORIGINAL


def _frame_with_moved_bookmarks(tmp_path: Path):
    frame = _build_frame(EDITED, insertion_point=0)
    frame.document.path = tmp_path / "note.md"
    memory = _CountingMemory(tmp_path / "memory.json")
    frame._doc_memory = memory
    places = {"Two": ORIGINAL.index("two"), "Three": ORIGINAL.index("three")}
    frame._bookmarks = dict(places)
    frame._bookmark_anchors = {name: capture_anchor(ORIGINAL, pos) for name, pos in places.items()}
    # An unanchored bookmark: nothing to re-anchor it by, so it must not move.
    frame._bookmarks["Plain"] = 1
    return frame, memory


def test_list_bookmarks_persists_all_re_anchoring_in_one_write(tmp_path: Path) -> None:
    frame, memory = _frame_with_moved_bookmarks(tmp_path)
    frame._show_tree_navigator = lambda **_kwargs: "Three"  # type: ignore[method-assign]

    frame.list_bookmarks()

    assert memory.writes == 1
    assert frame.editor.GetInsertionPoint() == EDITED.index("three")
    key = DocumentMemory.key_for(frame.document.path)
    stored = DocumentMemory.load(memory.path).bookmarks_for(key)
    assert stored == {"Two": EDITED.index("two"), "Three": EDITED.index("three"), "Plain": 1}


def test_list_bookmarks_writes_nothing_when_nothing_moved(tmp_path: Path) -> None:
    frame, memory = _frame_with_moved_bookmarks(tmp_path)
    frame.editor.ChangeValue(ORIGINAL)
    frame.document.text = ORIGINAL
    frame._show_tree_navigator = lambda **_kwargs: None  # type: ignore[method-assign]

    frame.list_bookmarks()

    assert memory.writes == 0


def test_go_to_a_moved_bookmark_writes_once(tmp_path: Path) -> None:
    frame, memory = _frame_with_moved_bookmarks(tmp_path)

    assert frame._resolve_bookmark_target("Two") == EDITED.index("two")
    assert memory.writes == 1
    assert frame._resolve_bookmark_target("Two") == EDITED.index("two")
    assert memory.writes == 1  # already where it is: no second write
    assert frame._bookmarks["Three"] == ORIGINAL.index("three")  # unrelated: unmoved
    assert frame._bookmarks["Plain"] == 1
