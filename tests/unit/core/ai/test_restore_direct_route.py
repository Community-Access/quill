"""Actual launch marker is accepted only by a known single-stage runner."""

from quill.core.ai.conversation_model import ConversationModel
from quill.core.ai.project_restore_evidence import RestoreEvidenceMixin
from quill.core.ai.restore_identity import DirectRestoreLaunch


def test_missing_plan_contract_is_unavailable():
    model = ConversationModel()
    record = model.start_turn("Edit")
    launch = DirectRestoreLaunch(model, record, model.session.id)
    runner = RestoreEvidenceMixin()
    assert runner.direct_restore_anchor(launch, "Edit", coach=False) is None


class Ordinary(RestoreEvidenceMixin):
    def requires_initial_plan(self, *, coach):
        return False


class Planned(RestoreEvidenceMixin):
    def requires_initial_plan(self, *, coach):
        return True


def test_actual_restore_branch_only_accepts_exact_ordinary_direct_launch():
    model = ConversationModel()
    record = model.start_turn("Edit")
    launch = DirectRestoreLaunch(model, record, model.session.id)
    ordinary = Ordinary()
    assert (
        ordinary.direct_restore_anchor(launch, "Edit", coach=False).instruction_record_id
        == record.id
    )
    assert ordinary.direct_restore_anchor(launch, "Edit", coach=True) is None
    assert ordinary.direct_restore_anchor(launch, "Other", coach=False) is None
    assert Planned().direct_restore_anchor(launch, "Edit", coach=False) is None
    model.start_turn("Later")
    assert ordinary.direct_restore_anchor(launch, "Edit", coach=False) is None


def test_project_window_direct_launch_and_accepted_steer_use_same_identity():
    from quill.ui.project_restore_window import ProjectRestoreWindowMixin

    class Base:
        accepted = False

        def _steer_text(self, text):
            return self.accepted

    class Host(ProjectRestoreWindowMixin, Base):
        def __init__(self):
            self._model = ConversationModel()
            self._runner = Ordinary()
            self.launch = None

        def _start(self, instruction, **kwargs):
            self.launch = kwargs["direct_restore"]
            self._direct_restore_anchor = self._runner.direct_restore_anchor(
                self.launch, instruction, coach=False
            )

    host = Host()
    record = host._model.start_turn("Edit")
    host._start_direct_restore("Edit", record)
    anchor = host._direct_restore_anchor
    assert anchor is not None and anchor.instruction_record_id == record.id
    assert host.launch.record is record
    host._runner._restore_anchor = anchor
    assert not host._steer_text("No")
    assert not host._runner._restore_incomplete
    assert host._direct_restore_anchor == anchor
    host.accepted = True
    assert host._steer_text("Accepted")
    assert host._runner._restore_incomplete
    assert host._direct_restore_anchor is None
