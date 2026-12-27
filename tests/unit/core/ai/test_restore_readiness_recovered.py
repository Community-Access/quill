"""Real synthetic checkpoint/model identity, exact bytes, and read-only refusal."""

import os
from dataclasses import replace

from quill.core.ai.change_set import ChangeSet
from quill.core.ai.checkpoints import CheckpointStore
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.core.ai.project import Project
from quill.core.ai.restore_identity import TurnAnchor, TurnRestoreEvidence
from quill.core.ai.restore_readiness import preview_project_restore, revalidate_preview


def _new_turn(model, text):
    record = model.start_turn(text)
    return TurnAnchor(model.session.id, record.id)


def _record(store, model, path, text):
    anchor = _new_turn(model, text)
    store.bind_turn(anchor)
    store.ensure_turn()
    changes = ChangeSet()
    changes.propose_edit(path.name, path.read_text(), text)
    changes.accept_all()
    report = changes.apply(Project(path.parent).resolve, capture_provenance=True)
    assert report.ok and report.provenance
    checkpoint = store.close_turn()
    assert checkpoint is not None and checkpoint.closed and checkpoint.after_complete
    evidence = TurnRestoreEvidence(
        anchor,
        checkpoint.checkpoint_id,
        True,
        store.last_bound_capture_complete,
        frontier_id=checkpoint.checkpoint_id,
        provenance=report.provenance,
    )
    return anchor, evidence


def _files(root):
    return {
        str(p.relative_to(root)): (p.stat().st_mtime_ns, p.read_bytes())
        for p in root.rglob("*")
        if p.is_file()
    }


def test_real_multiturn_bound_checkpoint_preview_never_writes_or_executes(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    path = root / "a.txt"
    path.write_text("base")
    store = CheckpointStore(Project(root), tmp_path / "data")
    model = ConversationModel()
    first, one = _record(store, model, path, "first")
    _, two = _record(store, model, path, "second")
    model.finish("done")
    before = _files(tmp_path)
    result = preview_project_restore(model, store, (one, two), first, task_idle=True)
    assert result.ok and result.files and len(result.files.candidates) == 1
    assert not result.can_execute
    assert not store.preview_restore_before(1).ok
    assert _files(tmp_path) == before
    assert revalidate_preview(result, model, store, (one, two), task_idle=True, confirmed=True)
    assert not preview_project_restore(
        model, store, (replace(one, provenance=None), two), first, task_idle=True
    ).ok
    assert not preview_project_restore(
        model, store, (replace(one, provenance=()), two), first, task_idle=True
    ).ok
    assert not revalidate_preview(result, model, store, (two, one), task_idle=True, confirmed=True)
    model.append(RecordKind.NOTE, "new note")
    assert not revalidate_preview(result, model, store, (one, two), task_idle=True, confirmed=True)
    assert _files(tmp_path) == before
    assert not preview_project_restore(
        model, store, (one, replace(two, external_effects=True)), first, task_idle=True
    ).ok
    assert not preview_project_restore(model, store, (one,), first, task_idle=True).ok
    assert not preview_project_restore(model, store, (one, two), first).ok


def test_bound_exact_capture_detects_same_size_and_mtime_change(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    path = root / "a.txt"
    path.write_text("old")
    model = ConversationModel()
    store = CheckpointStore(Project(root), tmp_path / "data")
    anchor = _new_turn(model, "change")
    store.bind_turn(anchor)
    before = path.stat()
    initial = store.ensure_turn()
    path.write_text("new")
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    record = store.close_turn()
    assert record and record.before["a.txt"] != record.after["a.txt"]
    assert initial.checkpoint_id == record.checkpoint_id
    retained = store.review_records()[0]
    assert retained.checkpoint_id == record.checkpoint_id
    assert (
        retained.session_id == model.session.id
        and retained.instruction_record_id == anchor.instruction_record_id
    )


def test_noop_bound_turn_can_preview_but_ambiguous_evidence_is_refused(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    store = CheckpointStore(Project(root), tmp_path / "data")
    model = ConversationModel()
    anchor = _new_turn(model, "Read")
    store.bind_turn(anchor)
    assert store.close_turn() is None
    evidence = TurnRestoreEvidence(
        anchor, None, True, store.last_bound_capture_complete, provenance=()
    )
    result = preview_project_restore(model, store, (evidence,), anchor, task_idle=True)
    assert result.ok and not result.can_execute and result.files is None
    assert not preview_project_restore(
        model, store, (evidence, evidence), anchor, task_idle=True
    ).ok
    model.open_request(RecordKind.APPROVAL, "Allow?")
    assert not preview_project_restore(model, store, (evidence,), anchor, task_idle=True).ok


def test_opaque_unchanged_file_in_bound_snapshot_refuses_restore(tmp_path, monkeypatch):
    from quill.core.ai import checkpoints

    root = tmp_path / "project"
    root.mkdir()
    path = root / "a.txt"
    path.write_text("base")
    (root / "large.txt").write_bytes(b"x" * 100)
    monkeypatch.setattr(checkpoints, "MAX_COPY_BYTES", 16)
    store = CheckpointStore(Project(root), tmp_path / "data")
    model = ConversationModel()
    anchor = _new_turn(model, "Edit")
    store.bind_turn(anchor)
    store.ensure_turn()
    path.write_text("new")
    record = store.close_turn()
    assert record and not store.last_bound_capture_complete
    evidence = TurnRestoreEvidence(
        anchor, record.checkpoint_id, True, True, frontier_id=record.checkpoint_id
    )
    result = preview_project_restore(model, store, (evidence,), anchor, task_idle=True)
    assert not result.ok and not result.can_execute


def test_bound_reverted_intermediate_snapshot_keeps_before_copy(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    path = root / "a.txt"
    path.write_text("base")
    store = CheckpointStore(Project(root), tmp_path / "data")
    model = ConversationModel()
    anchor = _new_turn(model, "Edit")
    store.bind_turn(anchor)
    initial = store.ensure_turn()
    path.write_text("first")
    store.record_after()
    path.write_text("base")
    store.record_after()
    assert (store.folder / "objects" / initial.before["a.txt"]).read_bytes() == b"base"
    path.write_text("second")
    record = store.close_turn()
    assert record and record.checkpoint_id == initial.checkpoint_id and record.closed
    assert store.preview_files_before(record.number).ok


def test_old_undo_may_reuse_number_but_not_bound_identity(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    path = root / "a.txt"
    path.write_text("base")
    store = CheckpointStore(Project(root), tmp_path / "data")
    model = ConversationModel()
    first, one = _record(store, model, path, "first")
    old_number = store.review_records()[0].number
    assert store.undo_last().ok
    _, two = _record(store, model, path, "second")
    assert store.review_records()[0].number == old_number
    assert one.checkpoint_id != two.checkpoint_id
    assert not preview_project_restore(model, store, (one, two), first, task_idle=True).ok


def test_redirected_descriptor_is_refused_before_read(tmp_path, monkeypatch):
    import pytest

    from quill.core.ai import checkpoint_capture

    first = tmp_path / "first"
    second = tmp_path / "second"
    first.write_bytes(b"test")
    second.write_bytes(b"else")
    actual_open = os.open
    read = []
    monkeypatch.setattr(
        checkpoint_capture.os, "open", lambda _path, flags: actual_open(second, flags)
    )
    monkeypatch.setattr(checkpoint_capture.os, "read", lambda *args: read.append(args) or b"")
    with pytest.raises(ValueError, match="changed before opening"):
        checkpoint_capture.read_exact_bytes(first, 10)
    assert not read


def test_capture_windows_distinct_stat_ctime_keeps_exact_bytes(tmp_path, monkeypatch):
    """Path and open-handle ctime can differ; each observation must stay stable."""
    from types import SimpleNamespace

    from quill.core.ai import checkpoint_capture

    first = (tmp_path / "first").resolve()
    first.write_bytes(b"real")
    actual_fstat = os.fstat

    def handle_observation(fd):
        info = actual_fstat(fd)
        return SimpleNamespace(
            st_mode=info.st_mode,
            st_dev=info.st_dev,
            st_ino=info.st_ino,
            st_size=info.st_size,
            st_mtime_ns=info.st_mtime_ns,
            st_ctime_ns=info.st_ctime_ns + 123,
            st_birthtime_ns=getattr(info, "st_birthtime_ns", None),
        )

    monkeypatch.setattr(checkpoint_capture, "_WINDOWS", True)
    monkeypatch.setattr(checkpoint_capture.os, "fstat", handle_observation)
    assert checkpoint_capture.read_exact_bytes(first, 10) == b"real"

    # Changing the actual open-handle metadata during the read is still refusal.
    import pytest

    reads = 0

    def changed_handle(fd):
        nonlocal reads
        reads += 1
        info = handle_observation(fd)
        info.st_ctime_ns += reads
        return info

    monkeypatch.setattr(checkpoint_capture.os, "fstat", changed_handle)
    with pytest.raises(ValueError, match="changed during capture"):
        checkpoint_capture.read_exact_bytes(first, 10)
