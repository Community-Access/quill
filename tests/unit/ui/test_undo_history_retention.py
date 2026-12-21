"""The real Undo entry points keep 200 steps, in memory, and write nothing (#4713 Row 30)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.retention_limits import MAX_UNDO_STEPS
from quill.ui.main_frame_undo import PersistentUndoMixin

MARKER = "UNDO-HISTORY-MARKER"


class _Editor:
    def __init__(self) -> None:
        self.value = ""

    def ChangeValue(self, text: str) -> None:  # noqa: N802 - wx name
        self.value = text


class _Host(PersistentUndoMixin):
    def __init__(self, path: Path) -> None:
        self.settings = SimpleNamespace(persistent_undo=True)
        self.document = SimpleNamespace(path=path, text="", set_text=self._set_text)
        self.editor = _Editor()
        self.status: list[str] = []
        self._persistent_undo_history = [""]
        self._persistent_undo_index = 0
        self._suspend_persistent_undo = False
        tab = SimpleNamespace(document=self.document, undo_stash=None)
        self._document_tabs = [tab]
        self._active_tab_index = 0

    def _set_text(self, text: str) -> None:
        self.document.text = text

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def _refresh_title(self) -> None:
        pass


@pytest.fixture
def data_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("QUILL_DATA_DIR", str(data))
    return data


def _all_files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*") if p.is_file()]


def test_two_hundred_undos_work_and_the_next_does_not(data_dir: Path, tmp_path: Path) -> None:
    doc = tmp_path / "note.md"
    doc.write_text("", encoding="utf-8")
    host: Any = _Host(doc)
    host._load_persistent_undo_state(doc, "")
    for n in range(250):
        host._record_persistent_undo_state(f"{MARKER} edit {n}")
    assert len(host._persistent_undo_history) == MAX_UNDO_STEPS + 1

    for _ in range(MAX_UNDO_STEPS):
        host._step_persistent_undo(-1)
    assert host.status[-1] == "Undo"
    assert host.editor.value == f"{MARKER} edit 49"  # 250 edits, 200 steps back

    host.status.clear()
    host._step_persistent_undo(-1)  # the 201st
    assert host.status == ["Nothing to undo"]
    assert host.editor.value == f"{MARKER} edit 49"


def test_redo_still_walks_forward_after_undo(data_dir: Path, tmp_path: Path) -> None:
    doc = tmp_path / "note.md"
    host: Any = _Host(doc)
    host._load_persistent_undo_state(doc, "")
    for n in range(5):
        host._record_persistent_undo_state(f"v{n}")
    host._step_persistent_undo(-1)
    host._step_persistent_undo(-1)
    assert host.editor.value == "v2"
    host._step_persistent_undo(1)
    assert host.editor.value == "v3"


def test_no_undo_text_reaches_any_file(data_dir: Path, tmp_path: Path) -> None:
    doc = tmp_path / "note.md"
    host: Any = _Host(doc)
    host._load_persistent_undo_state(doc, "")
    for n in range(30):
        host._record_persistent_undo_state(f"{MARKER} {n}")
    host.flush_persistent_undo()  # the save/close hook
    host._step_persistent_undo(-1)
    for path in _all_files(data_dir) + _all_files(tmp_path):
        assert MARKER.encode() not in path.read_bytes(), path


def test_an_old_builds_history_file_is_removed_on_open(data_dir: Path, tmp_path: Path) -> None:
    from quill.core.undo_store import _legacy_undo_path

    doc = tmp_path / "note.md"
    doc.write_text("x", encoding="utf-8")
    legacy = _legacy_undo_path(doc)
    legacy.parent.mkdir(parents=True)
    legacy.write_text(f'["{MARKER}"]', encoding="utf-8")
    host: Any = _Host(doc)
    host._load_persistent_undo_state(doc, "x")
    assert not legacy.exists()
    assert host._persistent_undo_history == ["x"]  # the old text is not resurrected


def test_each_tab_keeps_its_own_history(data_dir: Path, tmp_path: Path) -> None:
    first, second = tmp_path / "a.md", tmp_path / "b.md"
    host: Any = _Host(first)
    host._load_persistent_undo_state(first, "")
    host._record_persistent_undo_state("a1")
    host._record_persistent_undo_state("a2")
    host.flush_persistent_undo()
    # Switch to a second tab, the way _activate_tab does.
    other_doc = SimpleNamespace(path=second, text="")
    host._document_tabs.append(SimpleNamespace(document=other_doc, undo_stash=None))
    host._active_tab_index = 1
    host.document = other_doc
    host._load_persistent_undo_state(second, "b0")
    assert host._persistent_undo_history == ["b0"]
    # And back: the first tab's steps are still there.
    host._active_tab_index = 0
    host.document = host._document_tabs[0].document
    host._load_persistent_undo_state(first, "a2")
    assert host._persistent_undo_history == ["", "a1", "a2"]
