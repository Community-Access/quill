"""#4694 row 67: the Download Queue's Open Containing Folder goes through the
shared launcher (``file_manager.reveal_in_file_manager``, which runs under
``safe_subprocess``) and says what actually happened."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.core import file_manager
from quill.core.radio.download_queue import DONE
from quill.ui.radio.download_queue_dialog import DownloadQueueDialog


def _dialog(path: Path) -> tuple[DownloadQueueDialog, list[str]]:
    spoken: list[str] = []
    dlg = DownloadQueueDialog.__new__(DownloadQueueDialog)
    dlg._open_folder = None
    dlg._announce = spoken.append
    item = SimpleNamespace(state=DONE, path=str(path), name="Chapter 1")
    dlg.selected = lambda: item  # type: ignore[method-assign]
    return dlg, spoken


def test_show_in_folder_uses_the_shared_launcher(monkeypatch, tmp_path: Path) -> None:
    saved = tmp_path / "Chapter 1.mp3"
    saved.write_bytes(b"audio")
    revealed: list[str] = []
    monkeypatch.setattr(file_manager, "reveal_in_file_manager", revealed.append)
    monkeypatch.setattr(
        "subprocess.Popen",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("a bare Popen")),
    )
    dlg, spoken = _dialog(saved)
    assert dlg.open_selected() is True
    assert revealed == [str(saved)]
    assert spoken == [f"Showing Chapter 1 in {tmp_path}."]


def test_a_launch_failure_is_reported(monkeypatch, tmp_path: Path) -> None:
    saved = tmp_path / "Chapter 1.mp3"
    saved.write_bytes(b"audio")

    def _fail(_path):
        raise OSError("no explorer")

    monkeypatch.setattr(file_manager, "reveal_in_file_manager", _fail)
    dlg, spoken = _dialog(saved)
    assert dlg.open_selected() is False
    assert spoken == ["That folder could not be opened."]


def test_a_file_that_is_gone_is_not_claimed_shown(monkeypatch, tmp_path: Path) -> None:
    revealed: list[str] = []
    monkeypatch.setattr(file_manager, "reveal_in_file_manager", revealed.append)
    dlg, spoken = _dialog(tmp_path / "moved away.mp3")
    assert dlg.open_selected() is False
    assert revealed == []
    assert spoken == [f"Chapter 1 is no longer in {tmp_path}."]
