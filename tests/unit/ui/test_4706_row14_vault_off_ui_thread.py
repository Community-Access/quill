"""#4706 row 14: the vault is scanned and re-indexed on a worker.

The first vault command scanned the whole folder in its handler, and every save
of a note rebuilt the entire link index before the save returned. A synthetic
vault in a temporary folder; the task manager runs nothing until told to.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.vault import backlinks
from quill.ui import main_frame_vault_loading as loading
from quill.ui.main_frame_vault import VaultMixin

ID_OK = 5100
ID_CANCEL = 5101
NOTES = 120


class _Tasks:
    """A task manager that runs nothing until the test says so."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, name: str, func: Any, *, on_success=None, on_failure=None, **_kw: Any):
        self.jobs.append((name, func, on_success, on_failure))

    def finish(self) -> None:
        name, func, on_success, on_failure = self.jobs.pop(0)
        try:
            result = func(cancellation_token=None, operation_id=name, progress_callback=None)
        except Exception as error:  # noqa: BLE001 - delivered as the manager does
            on_failure(name, error)
            return
        on_success(name, result)

    @property
    def names(self) -> list[str]:
        return [job[0] for job in self.jobs]


class _Picker:
    answer = ID_OK
    folder = ""

    def __init__(self, *_a: Any, **_k: Any) -> None:
        pass

    def GetPath(self) -> str:
        return _Picker.folder

    def Destroy(self) -> None:
        pass


class _Host(VaultMixin):
    def __init__(self, root: Path | None, *, tasks: bool = True) -> None:
        self._wx = SimpleNamespace(
            DirDialog=_Picker, DD_DEFAULT_STYLE=0, DD_DIR_MUST_EXIST=0, ID_OK=ID_OK
        )
        self.frame = object()
        self.settings = SimpleNamespace(vault_root=str(root) if root else "")
        if tasks:
            self._task_manager = _Tasks()
        self.document = SimpleNamespace(path=(root / "note-0001.md") if root else None)
        self.statuses: list[str] = []
        self.said: list[str] = []
        self.lists: list[tuple[str, list[Any]]] = []
        self.filters: list[str] = []
        self.previews = 0

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _announce(self, message: str) -> None:
        self.said.append(message)

    def _show_modal_dialog(self, dialog: Any, _title: str) -> int:
        return type(dialog).answer

    def _show_vault_list(self, heading: str, items: Any, on_activate: Any = None) -> None:
        self.lists.append((heading, list(items)))

    def _show_vault_filter(self, heading: str, **_kw: Any) -> None:
        self.filters.append(heading)

    def _refresh_side_preview(self, text: str | None = None) -> None:
        self.previews += 1


@pytest.fixture
def vault_dir(tmp_path: Path) -> Path:
    root = tmp_path / "vault"
    root.mkdir()
    for index in range(NOTES):
        nxt = (index + 1) % NOTES
        (root / f"note-{index:04d}.md").write_text(
            f"# Note {index}\n\nSee [[note-{nxt:04d}]] for more.\n", encoding="utf-8"
        )
    return root


@pytest.fixture
def scans(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """Every whole-folder scan, in order."""
    seen: list[Path] = []
    real = loading.scan_and_index

    def counting(root: Path) -> Any:
        seen.append(root)
        return real(root)

    monkeypatch.setattr(loading, "scan_and_index", counting)
    return seen


@pytest.fixture(autouse=True)
def _no_settings_write(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("quill.core.settings.save_settings", lambda _settings: None)


# -- the first scan ----------------------------------------------------------


def test_a_vault_command_does_not_scan_in_its_handler(vault_dir: Path, scans: list[Path]) -> None:
    host = _Host(vault_dir)

    host.show_backlinks()

    assert scans == []  # nothing read on the UI thread
    assert host.lists == []
    assert host.statuses == ["Scanning vault..."]
    assert host._task_manager.names == ["vault-scan"]

    host._task_manager.finish()

    assert scans == [vault_dir]
    assert host.said == ["1 notes link here."]
    assert [heading for heading, _items in host.lists] == ["Backlinks to Note 1"]


def test_a_loaded_vault_answers_at_once(vault_dir: Path, scans: list[Path]) -> None:
    host = _Host(vault_dir)
    host.show_backlinks()
    host._task_manager.finish()

    host.search_vault_notes()
    host.quick_switch_note()

    assert host.filters == ["Search Vault", "Go to Note"]
    assert host._task_manager.jobs == []
    assert scans == [vault_dir]  # scanned once


def test_commands_asked_while_scanning_share_one_scan_and_the_newest_runs(
    vault_dir: Path, scans: list[Path]
) -> None:
    host = _Host(vault_dir)

    host.show_backlinks()
    host.search_vault_notes()

    assert host._task_manager.names == ["vault-scan"]
    assert host.statuses[-1] == "Still scanning the vault..."

    host._task_manager.finish()

    assert scans == [vault_dir]
    assert host.filters == ["Search Vault"]
    assert host.lists == []


def test_a_command_is_dropped_when_the_user_moved_to_another_document(
    vault_dir: Path,
) -> None:
    host = _Host(vault_dir)

    host.show_backlinks()
    host.document = SimpleNamespace(path=vault_dir / "note-0050.md")  # switched tabs
    host._task_manager.finish()

    assert host.lists == []
    assert host.said == []
    assert host.statuses[-1] == f"Vault scanned: {NOTES} notes."
    assert host._vault is not None  # the scan itself is kept


def test_no_vault_folder_still_says_so_at_once(tmp_path: Path) -> None:
    host = _Host(None)
    host.show_backlinks()
    assert host.statuses == ["Open a vault first (Tools > Vault > Open Vault)"]
    assert host._task_manager.jobs == []


def test_a_failed_scan_says_why_and_leaves_nothing_half_built(
    vault_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(_root: Path) -> Any:
        raise PermissionError("simulated: access denied")

    monkeypatch.setattr(loading, "scan_and_index", broken)
    host = _Host(vault_dir)

    host.show_backlinks()
    host._task_manager.finish()

    assert host.statuses[-1] == "Could not scan the vault: simulated: access denied"
    assert host._vault is None
    assert host.lists == []


def test_without_a_task_manager_the_command_still_works(vault_dir: Path, scans: list[Path]) -> None:
    host = _Host(vault_dir, tasks=False)
    host.show_backlinks()
    assert scans == [vault_dir]
    assert [heading for heading, _items in host.lists] == ["Backlinks to Note 1"]


# -- Open Vault ----------------------------------------------------------------


def test_open_vault_scans_on_a_worker_then_announces_the_counts(
    vault_dir: Path, scans: list[Path]
) -> None:
    host = _Host(None)
    _Picker.answer, _Picker.folder = ID_OK, str(vault_dir)

    host.open_vault()

    assert scans == []
    assert host.said == []
    assert host.settings.vault_root == str(vault_dir)
    assert host._task_manager.names == ["vault-scan"]

    host.document = SimpleNamespace(path=None)  # Open Vault is not about one document
    host._task_manager.finish()

    assert host.said == [f"Vault vault: {NOTES} notes, {NOTES} links."]


def test_open_vault_cancelled_says_so(vault_dir: Path) -> None:
    host = _Host(None)
    _Picker.answer = ID_CANCEL
    host.open_vault()
    assert host.statuses == ["Open Vault cancelled"]
    assert host._task_manager.jobs == []


def test_open_vault_failure_is_reported(vault_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(_root: Path) -> Any:
        raise OSError("simulated")

    monkeypatch.setattr(loading, "scan_and_index", broken)
    host = _Host(None)
    _Picker.answer, _Picker.folder = ID_OK, str(vault_dir)

    host.open_vault()
    host._task_manager.finish()

    assert host.statuses[-1] == "Could not open the vault"
    assert host.said == []


def test_a_scan_of_a_replaced_folder_is_dropped(tmp_path: Path, vault_dir: Path) -> None:
    other = tmp_path / "other"
    other.mkdir()
    (other / "solo.md").write_text("# Solo\n", encoding="utf-8")
    host = _Host(vault_dir)
    host.show_backlinks()  # starts scanning the first folder

    _Picker.answer, _Picker.folder = ID_OK, str(other)
    host.open_vault()
    assert host._task_manager.names == ["vault-scan", "vault-scan"]

    host._task_manager.finish()  # the first folder's scan arrives late
    assert host._vault is None
    assert host.lists == []
    host._task_manager.finish()

    assert host._vault.root == other
    assert host.said == ["Vault other: 1 notes, 0 links."]


# -- saves ---------------------------------------------------------------------


def _loaded(vault_dir: Path) -> _Host:
    host = _Host(vault_dir)
    host.show_backlinks()
    host._task_manager.finish()
    host.lists.clear()
    host.said.clear()
    return host


def test_a_save_does_not_rebuild_the_index_before_it_returns(
    vault_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _loaded(vault_dir)
    builds: list[int] = []
    real = loading.reindex_notes

    def counting(vault: Any, rels: Any) -> Any:
        builds.append(len(rels))
        return real(vault, rels)

    monkeypatch.setattr(loading, "reindex_notes", counting)
    before = host._vault_index
    note = vault_dir / "note-0005.md"
    note.write_text("# Note 5\n\nNow links [[note-0001]].\n", encoding="utf-8")

    host._vault_on_document_saved(note)

    assert builds == []  # the save path built nothing
    assert host._vault_index is before
    assert host._task_manager.names == ["vault-reindex"]

    host._task_manager.finish()

    assert builds == [1]
    sources = {link.source_path for link in backlinks(host._vault_index, "note-0001.md")}
    assert sources == {"note-0000.md", "note-0005.md"}


def test_saves_made_while_a_reindex_runs_are_folded_into_one_more(
    vault_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _loaded(vault_dir)
    builds: list[list[str]] = []
    real = loading.reindex_notes

    def counting(vault: Any, rels: Any) -> Any:
        builds.append(list(rels))
        return real(vault, rels)

    monkeypatch.setattr(loading, "reindex_notes", counting)

    for index in (5, 6, 7, 6, 5, 8):
        note = vault_dir / f"note-{index:04d}.md"
        note.write_text(f"# Note {index}\n\n[[note-0001]]\n", encoding="utf-8")
        host._vault_on_document_saved(note)

    assert host._task_manager.names == ["vault-reindex"]  # one running, the rest wait
    host._task_manager.finish()
    assert host._task_manager.names == ["vault-reindex"]
    host._task_manager.finish()
    assert host._task_manager.jobs == []

    # Six saves, two rebuilds. Note 5 was saved again after its rebuild began,
    # so it is read again; note 6, saved twice while waiting, is read once.
    assert builds == [
        ["note-0005.md"],
        ["note-0006.md", "note-0007.md", "note-0005.md", "note-0008.md"],
    ]
    sources = {link.source_path for link in backlinks(host._vault_index, "note-0001.md")}
    assert sources == {
        "note-0000.md",
        "note-0005.md",
        "note-0006.md",
        "note-0007.md",
        "note-0008.md",
    }


def test_a_reindex_for_a_vault_since_reopened_is_dropped(vault_dir: Path) -> None:
    host = _loaded(vault_dir)
    note = vault_dir / "note-0005.md"
    host._vault_on_document_saved(note)

    replacement = loading.scan_and_index(vault_dir)
    host._vault_install(replacement)  # reopened while the worker was busy
    host._task_manager.finish()

    assert host._vault is replacement[0]
    assert host._vault_index is replacement[2]


def test_a_save_outside_the_vault_or_with_no_vault_loaded_does_nothing(
    vault_dir: Path, tmp_path: Path
) -> None:
    host = _loaded(vault_dir)
    host._vault_on_document_saved(tmp_path / "elsewhere.md")
    host._vault_on_document_saved(None)
    assert host._task_manager.jobs == []

    cold = _Host(vault_dir)
    cold._vault_on_document_saved(vault_dir / "note-0005.md")
    assert cold._task_manager.jobs == []  # no scan forced by a save


def test_a_note_saved_during_the_first_scan_is_reindexed_after_it(vault_dir: Path) -> None:
    host = _Host(vault_dir)
    host.show_backlinks()
    note = vault_dir / "note-0005.md"

    host._vault_on_document_saved(note)
    assert host._task_manager.names == ["vault-scan"]

    host._task_manager.finish()
    assert host._task_manager.names == ["vault-reindex"]


# -- notes QUILL writes itself ---------------------------------------------------


def test_creating_a_daily_note_does_not_rescan_the_vault(
    vault_dir: Path, scans: list[Path]
) -> None:
    import datetime as dt

    host = _loaded(vault_dir)
    opened: list[Path] = []
    host.open_file = lambda path, **_k: opened.append(path)  # type: ignore[attr-defined]

    host._open_daily(dt.date(2026, 12, 24))

    assert scans == [vault_dir]  # only the first scan, never a second
    assert host._task_manager.names == ["vault-reindex"]
    assert len(opened) == 1 and opened[0].exists()
    assert host.said == ["2026-12-24: created"]

    host._task_manager.finish()
    rel = opened[0].relative_to(vault_dir).as_posix()
    assert rel in host._vault.notes


# -- preview -------------------------------------------------------------------


def test_preview_does_not_scan_and_is_refreshed_when_the_scan_arrives(
    vault_dir: Path, scans: list[Path]
) -> None:
    host = _Host(vault_dir)
    text = "See [[note-0002]]."

    shown = host._vault_preview_text(text, "markdown", vault_dir / "note-0001.md")

    assert shown == text  # as written, this once
    assert scans == []
    assert host._task_manager.names == ["vault-scan"]

    host._task_manager.finish()

    assert host.previews == 1
    resolved = host._vault_preview_text(text, "markdown", vault_dir / "note-0001.md")
    assert resolved != text
    assert host._task_manager.jobs == []
