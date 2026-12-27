"""Conservative direct-send identity and initialization guards."""

from dataclasses import dataclass

from quill.core.ai.conversation_model import ConversationModel, RecordKind, SessionState
from quill.core.ai.project import Project
from quill.core.ai.project_transcript import TurnLog

from quill.core.ai.checkpoints import CheckpointStore
from quill.core.ai.project_restore_evidence import RestoreEvidenceMixin
from quill.core.ai.restore_identity import DirectRestoreLaunch


@dataclass
class Evidence(RestoreEvidenceMixin):
    pass


def bound(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    path = root / "file.txt"
    path.write_text("before")
    owner = Evidence()
    owner.checkpoints = CheckpointStore(Project(root), tmp_path / "data")
    model = ConversationModel()
    record = model.start_turn("Edit")
    launch = DirectRestoreLaunch(model, record, model.session.id)
    anchor = launch.anchor_for("Edit")
    assert anchor is not None
    owner._bind_restore_anchor(anchor)
    return owner, model, anchor, path


def test_exact_direct_launch_refuses_other_or_compound_records():
    model = ConversationModel()
    record = model.start_turn("Edit")
    launch = DirectRestoreLaunch(model, record, model.session.id)
    assert launch.anchor_for("Edit").instruction_record_id == record.id
    assert launch.anchor_for("Else") is None
    assert DirectRestoreLaunch(model, record, "another").anchor_for("Edit") is None
    model.append(RecordKind.NOTE, "Compound stage")
    assert launch.anchor_for("Edit") is None
    attached = model.start_turn("Edit", attachments=("local.txt",))
    assert DirectRestoreLaunch(model, attached, model.session.id).anchor_for("Edit") is None
    latest = model.start_turn("Edit")
    model.set_state(SessionState.WORKING)
    assert DirectRestoreLaunch(model, latest, model.session.id).anchor_for("Edit") is None


def test_failed_unopened_initialization_keeps_incomplete_evidence_and_allows_new_turn(tmp_path):
    owner, model, anchor, path = bound(tmp_path)
    assert owner.abandon_restore_launch(anchor)
    assert path.read_text() == "before"
    assert not owner.restore_evidence[0].complete
    assert owner.checkpoints.open_turn is None
    assert not owner.abandon_restore_launch(anchor)
    record = model.start_turn("Try again")
    next_anchor = DirectRestoreLaunch(model, record, model.session.id).anchor_for("Try again")
    owner._bind_restore_anchor(next_anchor)
    assert next_anchor != anchor


def test_open_capture_never_abandoned_and_compound_evidence_refused(tmp_path):
    owner, _model, anchor, path = bound(tmp_path)
    record = owner.checkpoints.ensure_turn()
    path.write_text("changed")
    assert not owner.abandon_restore_launch(anchor)
    assert owner.checkpoints.open_turn is record
    checkpoint = owner.checkpoints.close_turn()
    owner._finish_restore_evidence(TurnLog(1, "Edit"), checkpoint, completed=True)
    assert owner.restore_evidence[0].checkpoint_id == record.checkpoint_id
    assert not owner.restore_evidence[0].complete
    assert path.read_text() == "changed"


def test_settled_binding_can_be_invalidated_by_a_later_compound_stage(tmp_path):
    owner, _model, anchor, path = bound(tmp_path)
    checkpoint = owner.checkpoints.close_turn()
    owner._finish_restore_evidence(TurnLog(1, "Edit"), checkpoint, completed=True)
    assert owner.restore_evidence[0].complete
    owner.invalidate_restore_evidence(anchor)
    assert not owner.restore_evidence[0].complete
    assert path.read_text() == "before"
