"""Read-only restore preflight over actual existing synthetic checkpoints."""

import hashlib

from quill.core.ai.checkpoints import CheckpointStore
from quill.core.ai.project import Project


def setup_store(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    file = root / "file.txt"
    file.write_text("original")
    store = CheckpointStore(Project(root), tmp_path / "data")
    store.ensure_turn()
    file.write_text("first change")
    store.close_turn()
    store.ensure_turn()
    file.write_text("second change")
    new = root / "new.txt"
    new.write_text("new")
    store.close_turn()
    return store, file, new


def snapshot(folder):
    return {
        path.relative_to(folder): (path.stat().st_mtime_ns, path.read_bytes())
        for path in folder.rglob("*")
        if path.is_file()
    }


def test_preview_actual_multi_turn_and_unchanged_storage(tmp_path):
    store, file, new = setup_store(tmp_path)
    prior = snapshot(tmp_path)
    assert not store.preview_restore_before(1).ok
    result = store.preview_restore_before(1, conversation_prepared=True)
    assert result.ok
    assert result.turn_numbers == (1, 2)
    assert {candidate.path for candidate in result.candidates} == {"file.txt", "new.txt"}
    assert next(c for c in result.candidates if c.path == "new.txt").before is None
    assert snapshot(tmp_path) == prior
    assert file.read_text() == "second change" and new.read_text() == "new"


def test_refuses_user_edit_and_open_turn(tmp_path):
    store, file, _ = setup_store(tmp_path)
    file.write_text("user edit")
    prior = snapshot(tmp_path)
    refused = store.preview_restore_before(1, conversation_prepared=True)
    assert not refused.ok and "file.txt" in refused.blocked
    assert snapshot(tmp_path) == prior
    store.ensure_turn()
    assert not store.preview_restore_before(1, conversation_prepared=True).ok
    assert store.open_turn is not None


def test_refuses_missing_or_corrupt_copy(tmp_path):
    store, _file, _new = setup_store(tmp_path)
    digest = hashlib.sha256(b"original").hexdigest()
    copy = store.folder / "objects" / digest
    copy.write_text("tampered")
    prior = snapshot(tmp_path)
    refused = store.preview_restore_before(1, conversation_prepared=True)
    assert not refused.ok and "file.txt" in refused.blocked
    assert snapshot(tmp_path) == prior


def test_refuses_intervening_user_edit_and_invalid_index(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    file = root / "a.txt"
    file.write_text("initial")
    store = CheckpointStore(Project(root), tmp_path / "data")
    store.ensure_turn()
    file.write_text("agent one")
    store.close_turn()
    file.write_text("user changed between turns")
    store.ensure_turn()
    file.write_text("agent two")
    store.close_turn()
    assert not store.preview_restore_before(1, conversation_prepared=True).ok
    index = store.folder / "turns.json"
    index.write_text("{}")
    assert not store.preview_restore_before(2, conversation_prepared=True).ok


def test_uncopied_and_secret_path_record_fail_closed(tmp_path):
    import json

    store, file, _new = setup_store(tmp_path)
    index = store.folder / "turns.json"
    data = json.loads(index.read_text())
    data["turns"][0]["before"]["file.txt"] = "uncopied:99:100"
    data["turns"][0]["before"][".env"] = "a" * 64
    index.write_text(json.dumps(data))
    result = store.preview_restore_before(1, conversation_prepared=True)
    assert not result.ok
    assert "file.txt" in result.blocked and "Refused project path" in result.blocked
    assert ".env" not in result.blocked and file.read_text() == "second change"


def test_file_readiness_does_not_claim_conversation_prepared(tmp_path):
    store, _file, _new = setup_store(tmp_path)
    before = snapshot(tmp_path)
    file_preview = store.preview_files_before(1)
    assert file_preview.ok and file_preview.candidates
    full_preview = store.preview_restore_before(1)
    assert not full_preview.ok and "conversation" in full_preview.sentence
    assert store.preview_restore_before(1, conversation_prepared=True) == file_preview
    assert snapshot(tmp_path) == before
