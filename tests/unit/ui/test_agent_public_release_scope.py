"""The public native surfaces cannot invoke held previews even by direct entry."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

from quill.core.ai import agent_release_scope
from quill.core.github.item_actions import GITHUB_ACTIONS, TREE_ACTIONS
from quill.ui import agent_fork_draft_owner, agent_text_relay_dialog, independent_fork_review
from quill.ui.github_workbench_repair_setup import begin_local_repair_setup, repair_setup_available
from quill.ui.project_restore_review import begin_restore_review


def forbidden(*_args, **_kwargs):
    pytest.fail(
        "Unreleased UI must not call an engine, ask permission, launch a worker or show review."
    )


def test_public_scope_has_no_developer_mode_override(monkeypatch):
    monkeypatch.setenv("QUILL_DEV_BUILD", "1")
    assert all(
        not agent_release_scope.released(feature) for feature in agent_release_scope.PreviewFeature
    )
    assert "github.workbench.review_local_repair_setup" not in GITHUB_ACTIONS.commands()
    assert "github.workbench.review_local_repair_setup" not in TREE_ACTIONS.commands()
    assert "github.workbench.watch_pull_request" in GITHUB_ACTIONS.commands()
    assert "github.workbench.inspect_watched_failure_log" in GITHUB_ACTIONS.commands()


def test_direct_held_preview_entry_points_never_reach_owner_or_provider():
    notes = []
    window = SimpleNamespace(_hooks=SimpleNamespace(announce=notes.append))
    assert not agent_fork_draft_owner.begin_fork_draft(
        object(),
        object(),
        "selected",
        forbidden,
        scope=forbidden,
        service=object(),
        consent=forbidden,
        review=forbidden,
        open_draft=forbidden,
    )
    agent_fork_draft_owner.bind_fork_draft(object(), object())
    begin_restore_review(
        window, "selected", forbidden, submit=forbidden, post=forbidden, show=forbidden
    )
    assert notes and "not available" in notes[-1]
    agent_text_relay_dialog.open_text_relay(object(), object(), object(), forbidden, notes.append)
    independent_fork_review.compare_live_forks(
        object(), announce=notes.append, choose=forbidden, show=forbidden
    )
    assert not repair_setup_available(object(), object())
    begin_local_repair_setup(object(), object())


def test_public_fork_frame_refuses_construction_and_direct_send():
    from quill.ui.agent_fork_draft_frame import ForkDraftFrame

    # The default public policy must refuse before a native frame, owner or
    # provider is touched, including a direct call to its retained Send route.
    with pytest.raises(ValueError, match="not released"):
        ForkDraftFrame(object(), object(), object(), "Draft", consent=forbidden, announce=forbidden)
    ForkDraftFrame._send(object())
    ForkDraftFrame._send(object(), continuous=True)


def test_retired_pr_repair_command_refuses_even_after_actual_watch(monkeypatch):
    from tests.unit.ui.test_github_workbench_pr_watch import PREFIX, PULL, REF, Window, ui

    monkeypatch.setattr(ui, "should_enable_safe_mode", lambda *_: False)
    window = Window()
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    window.finish()
    assert window.supports(PREFIX + "review_watched_failures")
    assert not window.supports(PREFIX + "review_local_repair_setup")
    assert not window.run_action(PREFIX + "review_local_repair_setup", REF, PULL)
    assert not window.jobs and len(window.api.reads) == 1


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="Native agent reader display"
)
@pytest.mark.parametrize("surface", ["guided", "answer_list"])
def test_public_native_reader_hides_restore_even_if_callback_attempts_install(
    wx_session_app, surface
):
    import wx

    from quill.core.ai.conversation_model import ConversationModel
    from quill.ui.agent_answer_list_panel import AgentAnswerListPanel
    from quill.ui.agent_guided_panel import AgentGuidedPanel

    frame = wx.Frame(None)
    model = ConversationModel()
    notices = []
    try:
        if surface == "guided":
            panel = AgentGuidedPanel(frame, model, composer=lambda: None, announce=notices.append)
            panel.install_restore_review(forbidden, forbidden)
            assert not panel.restore_button.IsShown() and not panel.restore_button.IsEnabled()
            assert "restore readiness" not in panel.outcome_button.GetHelpText().casefold()
            panel.review_restore()
            assert notices and "not available" in notices[-1]
        else:
            panel = AgentAnswerListPanel(
                frame,
                model,
                composer=lambda: None,
                announce=notices.append,
                sessions=lambda: (),
                open_session=forbidden,
            )
            panel.set_restore_review(forbidden)
            panel.set_fork_draft(forbidden)
            assert panel._restore_review is None and panel._fork_draft is None
            assert "Restore Readiness" not in panel.messages.GetHelpText()
            assert "F reviews fork context locally" in panel.messages.GetHelpText()
    finally:
        frame.Destroy()
        wx.Yield()
