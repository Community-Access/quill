import pytest

from quill.io.scanning.library_management import (
    backup_library,
    backup_session,
    empty_trash,
    ensure_library,
    restore_library,
    restore_session,
    trash_session,
)


def test_library_backup_is_reversible_and_names_collisions(tmp_path):
    root = tmp_path / "library"
    location = ensure_library(root)
    session = root / "letter.qscan"
    session.write_bytes(b"session")

    first = backup_session(session, root)
    second = backup_session(session, root)

    assert first == location.backups / "letter.qscan"
    assert second == location.backups / "letter-2.qscan"
    assert first.read_bytes() == session.read_bytes()


def test_trash_and_restore_move_only_the_session(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    session = root / "letter.qscan"
    session.write_bytes(b"session")

    trash_item = trash_session(session, root)
    assert not session.exists()
    assert trash_item.read_bytes() == b"session"

    restored = restore_session(trash_item, root)
    assert restored == root / "letter.qscan"
    assert restored.read_bytes() == b"session"
    assert not trash_item.exists()


def test_library_rejects_non_session_files(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    note = root / "note.txt"
    note.write_text("not a session")
    with pytest.raises(FileNotFoundError):
        trash_session(note, root)


def test_whole_library_backup_restores_without_overwriting(tmp_path):
    from PIL import Image

    from quill.io.scanning.document import ScanPage
    from quill.io.scanning.session import write_session

    root = tmp_path / "library"
    root.mkdir()
    source = tmp_path / "page.png"
    Image.new("L", (10, 10), 255).save(source)
    write_session(root / "one.qscan", [ScanPage(source, corrected="one")], 0)
    backup = tmp_path / "library.zip"
    assert backup_library(root, backup) == 1

    restored_root = tmp_path / "restored"
    assert restore_library(backup, restored_root) == (1, 0)
    assert (restored_root / "one.qscan").is_file()
    assert restore_library(backup, restored_root) == (0, 1)


def test_empty_trash_only_removes_qscan_files(tmp_path):
    root = tmp_path / "library"
    location = ensure_library(root)
    (location.trash / "one.qscan").write_bytes(b"one")
    keep = location.trash / "keep.txt"
    keep.write_text("keep")
    assert empty_trash(root) == 1
    assert keep.is_file()
    assert not (location.trash / "one.qscan").exists()
