"""Rename Note never overwrites an open tab's edits or leaves half a rename (#4691 row 13).

Throwaway folders and a fake frame; no window. The file half is checked byte
for byte, because a rename that quietly re-lined every note it touched is its
own kind of overwrite.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.document import Document
from quill.ui import vault_note_rename as vnr
from quill.ui.main_frame_vault import VaultMixin
from quill.ui.vault_note_rename import rename_note_files

YES, NO = 1, 2


def _vault(root: Path, notes: dict[str, bytes]) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for name, data in notes.items():
        (root / name).write_bytes(data)
    return root


NOTES = {
    "Plan.md": b"# Plan\nThe plan.\n",
    "A.md": b"See [[Plan]] and [[Plan|the plan]].\n",
    "B.md": b"Windows note\r\nwith [[plan#Goals]]\r\n",
    "C.md": b"Nothing here.\n",
}


# ------------------------------------------------------------------ the files


def test_the_note_moves_and_only_the_links_change(tmp_path: Path) -> None:
    root = _vault(tmp_path, NOTES)
    result = rename_note_files(
        root, "Plan.md", root / "Roadmap.md", "Plan", "Roadmap", ["A.md", "B.md"]
    )
    assert result.ok and (result.links, result.notes) == (3, 2)
    assert not (root / "Plan.md").exists()
    assert (root / "Roadmap.md").read_bytes() == b"# Roadmap\nThe plan.\n"
    assert (root / "A.md").read_bytes() == b"See [[Roadmap]] and [[Roadmap|the plan]].\n"
    # A CRLF note keeps its CRLF; it used to come back re-lined.
    assert (root / "B.md").read_bytes() == b"Windows note\r\nwith [[Roadmap#Goals]]\r\n"
    assert (root / "C.md").read_bytes() == NOTES["C.md"]


def test_a_crlf_notes_own_heading_is_retitled(tmp_path: Path) -> None:
    root = _vault(tmp_path, {"Plan.md": b"# Plan\r\nBody\r\n"})
    assert rename_note_files(root, "Plan.md", root / "Roadmap.md", "Plan", "Roadmap", []).ok
    assert (root / "Roadmap.md").read_bytes() == b"# Roadmap\r\nBody\r\n"


def test_a_change_of_letter_case_only_is_a_rename(tmp_path: Path) -> None:
    root = _vault(tmp_path, {"plan.md": b"Body\n"})
    assert rename_note_files(root, "plan.md", root / "Plan.md", "plan", "Plan", []).ok
    assert [path.name for path in root.iterdir()] == ["Plan.md"]


def test_a_write_that_fails_half_way_puts_everything_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _vault(tmp_path, NOTES)
    real = vnr.write_text_atomic
    calls: list[str] = []

    def failing(path: Path, text: str, **kw: Any) -> None:
        calls.append(path.name)
        if len(calls) == 2:
            raise OSError("disk full")
        real(path, text, **kw)

    monkeypatch.setattr(vnr, "write_text_atomic", failing)
    result = rename_note_files(
        root, "Plan.md", root / "Roadmap.md", "Plan", "Roadmap", ["A.md", "B.md"]
    )
    assert not result.ok
    assert result.problem == "Rename failed: disk full. Nothing was changed."
    assert {name: (root / name).read_bytes() for name in NOTES} == NOTES
    assert not (root / "Roadmap.md").exists()


def test_what_could_not_be_put_back_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _vault(tmp_path, NOTES)
    real = vnr.write_text_atomic
    calls: list[str] = []

    def failing(path: Path, text: str, **kw: Any) -> None:
        calls.append(path.name)
        if len(calls) >= 2:  # the second write, and then the undo of the first
            raise OSError("disk full")
        real(path, text, **kw)

    monkeypatch.setattr(vnr, "write_text_atomic", failing)
    result = rename_note_files(
        root, "Plan.md", root / "Roadmap.md", "Plan", "Roadmap", ["A.md", "B.md"]
    )
    assert result.problem == (
        "Rename failed: disk full. The note keeps its old name, but these notes "
        "were already changed and could not be put back: A.md."
    )
    assert (root / "Plan.md").read_bytes() == NOTES["Plan.md"]


def test_a_note_that_cannot_be_read_stops_it_before_anything_is_written(tmp_path: Path) -> None:
    root = _vault(tmp_path, NOTES)
    (root / "B.md").write_bytes(b"\xff\xfe not utf-8 [[Plan]]")
    before = {path.name: path.read_bytes() for path in root.iterdir()}
    result = rename_note_files(
        root, "Plan.md", root / "Roadmap.md", "Plan", "Roadmap", ["A.md", "B.md"]
    )
    assert not result.ok and result.problem.endswith("Nothing was changed.")
    assert {path.name: path.read_bytes() for path in root.iterdir()} == before


# ------------------------------------------------------------------ the frame


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.caret = 0

    def GetValue(self) -> str:  # noqa: N802
        return self.text

    def ChangeValue(self, text: str) -> None:  # noqa: N802
        self.text = text

    def GetInsertionPoint(self) -> int:  # noqa: N802
        return self.caret

    def SetInsertionPoint(self, position: int) -> None:  # noqa: N802
        self.caret = position

    def GetLastPosition(self) -> int:  # noqa: N802
        return len(self.text)


class _Frame(VaultMixin):
    def __init__(self, root: Path, answer: int = YES, new_name: str | None = "Roadmap") -> None:
        self.root = root
        self._wx = SimpleNamespace(YES=YES, YES_NO=0, ICON_QUESTION=0)
        self._document_tabs: list[Any] = []
        self.active = 0
        self.answer = answer
        self.new_name = new_name
        self.asked: list[str] = []
        self.statuses: list[str] = []
        self.spoken: list[str] = []
        self.baselines: list[Path] = []
        self.recent: list[Path] = []
        self.saves = 0
        self.save_works = True
        self._scan()

    def _scan(self) -> None:
        texts = {
            path.name: path.read_bytes().decode("utf-8", "replace")
            for path in self.root.glob("*.md")
        }
        self._vault = SimpleNamespace(
            texts=texts,
            notes={name: SimpleNamespace(title=Path(name).stem) for name in texts},
        )

    def open(self, name: str, *, edited: str | None = None) -> Any:
        path = self.root / name
        text = path.read_text(encoding="utf-8")
        document = Document(text=edited if edited is not None else text, path=path)
        document.modified = edited is not None
        tab = SimpleNamespace(document=document, editor=_Editor(document.text))
        self._document_tabs.append(tab)
        return tab

    # -- the frame, as Rename Note uses it
    @property
    def document(self) -> Document:
        return self._document_tabs[self.active].document

    @property
    def editor(self) -> _Editor:
        return self._document_tabs[self.active].editor

    def _active_tab(self) -> Any:
        return self._document_tabs[self.active]

    def _find_tab_index(self, path: Path | None) -> int:
        for index, tab in enumerate(self._document_tabs):
            if path is not None and tab.document.path == path:
                return index
        return -1

    def _ensure_vault(self) -> Any:
        if self._vault is None:
            self._scan()
        return self._vault

    def _vault_root_path(self) -> Path:
        return self.root

    def _prompt_text(self, _question: str, **_kw: Any) -> str | None:
        return self.new_name

    def _show_message_box(self, message: str, _title: str, _style: int) -> int:
        self.asked.append(message)
        return self.answer

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _announce(self, message: str) -> None:
        self.spoken.append(message)

    def save_file(self) -> None:
        self.saves += 1
        if self.save_works:
            self.document.path.write_text(self.editor.text, encoding="utf-8", newline="")
            self.document.modified = False

    def _replace_document_text(self, text: str) -> None:
        self.editor.text = text

    def _remember_disk_baseline(self, tab: Any) -> None:
        self.baselines.append(tab.document.path)

    def _record_recent(self, path: Path) -> None:
        self.recent.append(path)

    def _noop(self) -> None:
        pass

    _stop_external_change_watcher = _start_external_change_watcher = _refresh_title = _noop


def _disk(root: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in sorted(root.iterdir())}


def test_a_linking_note_with_unsaved_edits_stops_the_rename_untouched(tmp_path: Path) -> None:
    root = _vault(tmp_path, NOTES)
    frame = _Frame(root)
    frame.open("Plan.md")
    linking = frame.open("A.md", edited="See [[Plan]] and my new unsaved paragraph.\n")
    before = _disk(root)
    frame.rename_current_note()
    assert _disk(root) == before  # nothing written underneath the open tab
    assert linking.editor.text == "See [[Plan]] and my new unsaved paragraph.\n"
    assert linking.document.modified is True
    assert frame.asked == []  # not even asked: there is nothing it could safely do
    assert frame.statuses == [
        "Rename stopped: A.md has unsaved changes and links to this note. "
        "Save or close it, then rename again. Nothing was changed."
    ]


def test_an_open_unmodified_linking_note_shows_its_new_link(tmp_path: Path) -> None:
    root = _vault(tmp_path, NOTES)
    frame = _Frame(root)
    frame.open("Plan.md")
    linking = frame.open("A.md")
    linking.editor.caret = 4
    frame.rename_current_note()
    assert linking.editor.text == "See [[Roadmap]] and [[Roadmap|the plan]].\n"
    assert linking.document.text == linking.editor.text
    assert linking.document.modified is False and linking.editor.caret == 4
    assert root / "A.md" in frame.baselines  # so its next save does not cry "changed on disk"


def test_the_renamed_note_stays_in_its_own_tab_under_the_new_name(tmp_path: Path) -> None:
    root = _vault(tmp_path, NOTES)
    frame = _Frame(root)
    tab = frame.open("Plan.md")
    frame.rename_current_note()
    assert len(frame._document_tabs) == 1  # no second tab beside a dead one
    assert tab.document.path == root / "Roadmap.md"
    assert tab.editor.text == "# Roadmap\nThe plan.\n" and tab.document.modified is False
    assert frame.recent == [root / "Roadmap.md"]
    assert frame.spoken == ["Renamed to Roadmap. Updated 3 link(s) in 2 note(s)."]
    assert frame.asked == ["Rename “Plan” to “Roadmap” and update 3 link(s) in 2 note(s)?"]


def test_unsaved_text_in_the_note_itself_is_saved_first_and_kept(tmp_path: Path) -> None:
    root = _vault(tmp_path, NOTES)
    frame = _Frame(root)
    tab = frame.open("Plan.md", edited="# Plan\nThe plan, with today's edit.\n")
    frame.rename_current_note()
    assert frame.saves == 1
    assert (root / "Roadmap.md").read_bytes() == b"# Roadmap\nThe plan, with today's edit.\n"
    assert tab.editor.text == "# Roadmap\nThe plan, with today's edit.\n"


def test_a_note_that_cannot_be_saved_first_is_not_renamed(tmp_path: Path) -> None:
    root = _vault(tmp_path, NOTES)
    frame = _Frame(root)
    frame.save_works = False
    tab = frame.open("Plan.md", edited="# Plan\nUnsaved.\n")
    before = _disk(root)
    frame.rename_current_note()
    assert _disk(root) == before and tab.document.path == root / "Plan.md"
    assert tab.editor.text == "# Plan\nUnsaved.\n"
    assert frame.statuses[-1] == "Rename stopped: this note could not be saved first."


def test_answering_no_changes_nothing(tmp_path: Path) -> None:
    root = _vault(tmp_path, NOTES)
    frame = _Frame(root, answer=NO)
    frame.open("Plan.md")
    before = _disk(root)
    frame.rename_current_note()
    assert _disk(root) == before and frame.statuses == ["Rename cancelled"]


def test_a_failed_rename_says_what_happened_and_keeps_the_tab(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _vault(tmp_path, NOTES)
    frame = _Frame(root)
    tab = frame.open("Plan.md")

    def refuse(*_a: Any, **_k: Any) -> None:
        raise OSError("access denied")

    monkeypatch.setattr(vnr, "write_text_atomic", refuse)
    before = _disk(root)
    frame.rename_current_note()
    assert _disk(root) == before and tab.document.path == root / "Plan.md"
    assert frame.statuses == ["Rename failed: access denied. Nothing was changed."]
    assert frame.spoken == []


# ------------------------------------------------------ the index, afterwards


class _Manager:
    """The frame's task manager: keeps each job until the test runs it."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, *, name: str, func: Any, on_success: Any, on_failure: Any) -> None:
        self.jobs.append((name, func, on_success, on_failure))

    def run_all(self) -> None:
        while self.jobs:
            name, func, on_success, _on_failure = self.jobs.pop(0)
            on_success(name, func())


def _loaded_frame(root: Path, new_name: str = "Roadmap") -> tuple[Any, _Manager]:
    from quill.ui.main_frame_vault_loading import VaultLoadingMixin, scan_and_index

    class _RealVaultFrame(_Frame):
        _ensure_vault = VaultLoadingMixin._ensure_vault  # the real one, not the fake scan

    frame = _RealVaultFrame(root, new_name=new_name)
    frame._vault_install(scan_and_index(root))
    manager = _Manager()
    frame._task_manager = manager
    return frame, manager


def test_the_vault_is_not_scanned_again_on_the_ui_thread(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Rename Note forgot the vault and rescanned the whole folder before it spoke."""
    from quill.ui import main_frame_vault_loading as loading

    root = _vault(tmp_path, NOTES)
    frame, manager = _loaded_frame(root)
    frame.open("Plan.md")
    before = frame._vault
    scans: list[Path] = []
    real_scan = loading.scan_and_index
    monkeypatch.setattr(
        loading, "scan_and_index", lambda folder: (scans.append(folder), real_scan(folder))[1]
    )

    frame.rename_current_note()

    assert frame.spoken == ["Renamed to Roadmap. Updated 3 link(s) in 2 note(s)."]
    assert scans == []  # nothing read the folder while the command ran
    assert frame._vault is before  # the old index serves until the worker's arrives
    assert [name for name, *_rest in manager.jobs] == ["vault-reindex"]

    manager.run_all()

    assert scans == []  # and the worker reads four notes, not the folder
    assert sorted(frame._vault.notes) == ["A.md", "B.md", "C.md", "Roadmap.md"]
    assert frame._vault.texts["A.md"] == "See [[Roadmap]] and [[Roadmap|the plan]].\n"
    assert "Roadmap.md" in frame._vault_index.reverse
    assert "Plan.md" not in frame._vault_index.reverse


def test_a_change_of_letter_case_rescans_on_a_worker_and_keeps_one_note(tmp_path: Path) -> None:
    root = _vault(tmp_path, {"plan.md": b"Body\n", "A.md": b"See [[plan]].\n"})
    frame, manager = _loaded_frame(root, new_name="Plan")
    frame.open("plan.md")

    frame.rename_current_note()

    assert frame._vault is None  # forgotten, and being read again off the UI thread
    assert [name for name, *_rest in manager.jobs] == ["vault-scan"]
    manager.run_all()
    assert sorted(frame._vault.notes) == ["A.md", "Plan.md"]
