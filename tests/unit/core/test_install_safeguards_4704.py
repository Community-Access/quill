"""Source safeguards from #4704 Row 13.

Damaged Notebook rows survive an unrelated save, a truncated Pandoc extraction
never looks installed, and corrupt-file copies never prune away the real
migration backups. Fakes and temporary folders only.
"""

from __future__ import annotations

import io
import json
import os
import zipfile
from pathlib import Path

import pytest

from quill.core import migration_backup, pandoc_install
from quill.core.notebook_store import NotebookEntry, load_notebook, save_notebook


def test_a_damaged_notebook_row_survives_an_unrelated_save(tmp_path: Path) -> None:
    good = NotebookEntry.create("chapter1.md", title="One").to_dict()
    damaged = {"title": "no id or path"}
    path = tmp_path / "book.quillnb"
    path.write_text(
        json.dumps({"schema": "quill.notebook/1", "name": "Book", "entries": [good, damaged]}),
        encoding="utf-8",
    )
    nb = load_notebook(path)
    assert nb.unreadable_entries == 1
    nb.vocabulary.append("quill")
    save_notebook(nb, path)
    entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
    assert damaged in entries and len(entries) == 2


def _pandoc_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("pandoc-3.10/pandoc.exe", b"NEW-PANDOC" * 100)
    return buf.getvalue()


def test_a_failed_pandoc_extraction_never_leaves_a_truncated_exe(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.core import release_assets

    monkeypatch.setattr(pandoc_install, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(pandoc_install, "pandoc_install_supported", lambda: True)
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    payload = _pandoc_zip()

    def _ok(_urls: object, dest: Path, **_kwargs: object) -> Path:
        Path(dest).write_bytes(payload)
        return Path(dest)

    def _half_then_fail(src: io.BufferedIOBase, dst: io.BufferedIOBase, *_args: object) -> int:
        dst.write(src.read(10))
        raise OSError("disk full")

    monkeypatch.setattr(release_assets, "download_verified", _ok)
    # The staged install (#4699 D106) streams each member through _copy_bounded.
    monkeypatch.setattr(pandoc_install, "_copy_bounded", _half_then_fail)
    with pytest.raises((OSError, pandoc_install.PandocInstallError)):
        pandoc_install.install_pandoc()
    assert pandoc_install.managed_pandoc_executable() is None
    assert not (tmp_path / "tools" / "pandoc" / "pandoc.exe").exists()


def test_corrupt_copies_never_prune_the_real_migration_backups(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(migration_backup, "app_data_dir", lambda: tmp_path)
    migration_backup.backup_before_migration("settings", {"a": 1}, version_tag="3")
    real = list(migration_backup.migration_backups_dir().glob("settings-v*.json"))
    assert len(real) == 1
    os.utime(real[0], (1, 1))  # the oldest file in the folder
    bad = tmp_path / "settings.json"
    bad.write_bytes(b"{not json")
    for _ in range(migration_backup._KEEP + 3):
        migration_backup.backup_corrupt_file("settings", bad)
    folder = migration_backup.migration_backups_dir()
    assert real[0].exists()
    assert len(list(folder.glob("settings-corrupt-*.json"))) == migration_backup._KEEP
