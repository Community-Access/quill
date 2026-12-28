"""Actual read-only checkpoint worker, exact owner and selected record lifecycle."""

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.change_set import ChangeSet
from quill.core.ai.checkpoints import CheckpointStore
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.core.ai.project import Project
from quill.core.ai.restore_identity import TurnAnchor, TurnRestoreEvidence
from quill.core.ai.restore_readiness import RestoreModelSnapshot, preview_project_restore
from quill.ui.project_restore_review import begin_restore_review

pytestmark = pytest.mark.usefixtures("preview_agent_features")


class Owner:
    _running = False
    _held = ""
    _runtime_key = "live-owner"

    def IsActive(self):
        return True

    def IsBeingDeleted(self):
        return False

    def _plan_review_waiting(self):
        return False


def fixture(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    path = root / "a.txt"
    path.write_text("before")
    model = ConversationModel()
    user = model.start_turn("Edit")
    anchor = TurnAnchor(model.session.id, user.id)
    project = Project(root)
    store = CheckpointStore(project, tmp_path / "data")
    store.bind_turn(anchor)
    store.ensure_turn()
    changes = ChangeSet()
    changes.propose_edit("a.txt", "before", "after")
    changes.accept_all()
    report = changes.apply(project.resolve, capture_provenance=True)
    assert report.ok and report.provenance
    checkpoint = store.close_turn()
    model.append(RecordKind.ANSWER, "Edited.")
    model.finish("done")
    evidence = TurnRestoreEvidence(
        anchor,
        checkpoint.checkpoint_id,
        True,
        True,
        frontier_id=checkpoint.checkpoint_id,
        provenance=report.provenance,
    )
    owner = Owner()
    owner._model = model
    owner._runner = SimpleNamespace(
        project=project, checkpoints=store, restore_evidence=(evidence,)
    )
    owner._project_hooks = SimpleNamespace(current_project=lambda: project)
    owner._runtime_owner = object()
    owner.notices = []
    owner._hooks = SimpleNamespace(announce=owner.notices.append)
    return owner, path, user.id, anchor


def invoke(owner, record):
    pending, posted, shown = [], [], []
    selected = [True]

    def submit(_name, work, *, on_success, on_failure):
        pending.append((work, on_success, on_failure))

    def post(fn, result):
        posted.append((fn, result))

    begin_restore_review(
        owner, record, lambda: selected[0], submit=submit, post=post, show=shown.append
    )
    return pending, posted, shown, selected


def run(pending, posted):
    work, success, _failure = pending.pop()
    with ThreadPoolExecutor(max_workers=1) as workers:
        result = workers.submit(work).result()
    success("readonly", result)
    fn, answer = posted.pop()
    fn(answer)
    return result


def test_real_readonly_worker_and_exact_selection(tmp_path):
    owner, path, record, _anchor = fixture(tmp_path)
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in tmp_path.rglob("*") if p.is_file()}
    pending, posted, shown, _selected = invoke(owner, record)
    assert len(pending) == 1 and not shown
    result = run(pending, posted)
    assert result.ok and not result.can_execute
    assert "a.txt" in shown[0] and "Restore is not available" in shown[0]
    after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in tmp_path.rglob("*") if p.is_file()}
    assert before == after and path.read_text() == "after"


def test_worker_snapshot_survives_model_change_but_stale_result_is_never_shown(tmp_path):
    owner, _path, record, _anchor = fixture(tmp_path)
    pending, posted, shown, _selected = invoke(owner, record)
    owner._model.start_turn("New")
    assert run(pending, posted).ok  # immutable snapshot, not the new model
    assert not shown and owner._restore_review_pending is None


def test_switch_selection_project_runtime_or_presenting_withholds_result(tmp_path):
    owner, _path, record, _anchor = fixture(tmp_path)
    pending, posted, shown, selected = invoke(owner, record)
    selected[0] = False
    run(pending, posted)
    assert not shown
    pending, posted, shown, _ = invoke(owner, record)
    old = owner._project_hooks.current_project
    owner._project_hooks.current_project = lambda: None
    run(pending, posted)
    assert not shown
    owner._project_hooks.current_project = old
    pending, posted, shown, _ = invoke(owner, record)
    owner._runtime_key = "other"
    run(pending, posted)
    assert not shown
    pending, posted, shown, _ = invoke(owner, record)
    owner._presentation_policy = Presenting(enabled=True)
    run(pending, posted)
    assert not shown


def test_late_file_change_blocks_without_mutation(tmp_path):
    owner, path, record, _anchor = fixture(tmp_path)
    pending, posted, shown, _ = invoke(owner, record)
    path.write_text("person edited")
    result = run(pending, posted)
    assert not result.ok and not result.can_execute
    assert "not safe" in shown[0]
    assert path.read_text() == "person edited"


def test_snapshot_read_view_exact_current_noop_and_bounded_refusal(tmp_path, monkeypatch):
    owner, _path, record, anchor = fixture(tmp_path)
    store = owner._runner.checkpoints
    snapshot = RestoreModelSnapshot.capture(owner._model)
    view = store.read_view()
    assert snapshot == RestoreModelSnapshot.capture(owner._model)
    result = preview_project_restore(
        snapshot, view, owner._runner.restore_evidence, anchor, task_idle=True
    )
    assert result.ok and not result.can_execute
    # Reuse the real implementation with a smaller test bound; no file is read.
    from quill.core.ai import checkpoint_preview

    original = checkpoint_preview.preview_files_before

    def bounded(*args, **kwargs):
        kwargs["max_paths"] = 0
        return original(*args, **kwargs)

    monkeypatch.setattr(checkpoint_preview, "preview_files_before", bounded)
    pending, posted, shown, _ = invoke(owner, record)
    result = run(pending, posted)
    assert not result.ok and "Too many affected files" in shown[0]


def test_index_changed_between_scan_and_recheck_is_blocked(tmp_path, monkeypatch):
    import json

    from quill.core.ai import checkpoint_preview

    owner, path, record, _anchor = fixture(tmp_path)
    index = owner._runner.checkpoints.folder / "turns.json"
    original = checkpoint_preview.preview_files_before

    def change_index(*args, **kwargs):
        result = original(*args, **kwargs)
        payload = json.loads(index.read_text())
        payload["turns"][0]["started"] += 1
        index.write_text(json.dumps(payload))
        return result

    monkeypatch.setattr(checkpoint_preview, "preview_files_before", change_index)
    pending, posted, shown, _ = invoke(owner, record)
    result = run(pending, posted)
    assert not result.ok and "index changed" in shown[0]
    assert path.read_text() == "after"
