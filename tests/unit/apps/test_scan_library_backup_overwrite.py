"""Back up library replaces a backup the person agreed to replace, and only whole (#5103).

The Save dialog asks before replacing an existing file. Saying yes used to end in
"Choose a new library backup filename", because ``backup_library`` refused any
existing target. Now a yes replaces the old ZIP in one step, a no leaves it
alone, and a failure part-way through keeps the old backup exactly as it was.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest
from PIL import Image

pytest.importorskip("wx")

from quill.apps import scan_session_library
from quill.io.scanning import library_management
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import write_session

OLD_BACKUP = b"the old backup, which must survive anything but a finished replacement"


@pytest.fixture
def library(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    image = tmp_path / "page.png"
    Image.new("L", (10, 10), 255).save(image)
    write_session(root / "one.qscan", [ScanPage(image, corrected="one")], 0)
    write_session(root / "two.qscan", [ScanPage(image, corrected="two")], 0)
    target = tmp_path / "QUILL Scan library-backup.zip"
    target.write_bytes(OLD_BACKUP)
    return root, target


@pytest.fixture
def dialog(wx_session_app, library):
    root, _target = library
    made = scan_session_library.SessionLibraryDialog(None, on_open=lambda _path: False, folder=root)
    try:
        yield made
    finally:
        made._closing = True
        made._pool.shutdown(wait=True, cancel_futures=True)
        made.Destroy()


def answer_save(monkeypatch, path: Path | None):
    """The Save dialog: OK with *path* (its overwrite question already said yes), or Cancel."""
    import wx

    def show(file_dialog, _title):
        if path is None:
            return wx.ID_CANCEL
        file_dialog.SetPath(str(path))
        return wx.ID_OK

    monkeypatch.setattr(scan_session_library, "show_modal_dialog", show)


def test_yes_to_replace_writes_a_new_verified_backup(dialog, library, monkeypatch):
    _root, target = library
    answer_save(monkeypatch, target)
    dialog._backup_library()
    assert dialog.status.GetLabel() == f"Backed up 2 session file(s) to {target.name}."
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        assert {"manifest.json", "sessions/one.qscan", "sessions/two.qscan"} <= set(
            archive.namelist()
        )
    assert not list(target.parent.glob(".*.part.zip")), "no staged file is left behind"


def test_no_leaves_the_old_backup_untouched(dialog, library, monkeypatch):
    _root, target = library
    # With FD_OVERWRITE_PROMPT, a no to "replace it?" keeps the Save dialog open,
    # and leaving it is Cancel: nothing is written.
    answer_save(monkeypatch, None)
    before = dialog.status.GetLabel()
    dialog._backup_library()
    assert target.read_bytes() == OLD_BACKUP
    assert dialog.status.GetLabel() == before


def test_a_failure_mid_write_keeps_the_old_backup(dialog, library, monkeypatch):
    _root, target = library
    answer_save(monkeypatch, target)
    real_write = zipfile.ZipFile.write
    written = []

    def fail_on_second(self, filename, *args, **kwargs):
        if written:
            raise OSError("The disk is full.")
        written.append(filename)
        return real_write(self, filename, *args, **kwargs)

    monkeypatch.setattr(library_management.zipfile.ZipFile, "write", fail_on_second)
    dialog._backup_library()
    assert written, "the backup had started writing sessions"
    assert target.read_bytes() == OLD_BACKUP
    assert dialog.status.GetLabel() == "Library backup failed: The disk is full."
    assert not list(target.parent.glob(".*.part.zip")), "the partial ZIP is removed"


def test_the_library_function_still_refuses_an_unagreed_replacement(library):
    root, target = library
    with pytest.raises(FileExistsError):
        library_management.backup_library(root, target)
    assert target.read_bytes() == OLD_BACKUP
