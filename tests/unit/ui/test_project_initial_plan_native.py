"""First ordinary project task through the actual native window and shared runner."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai.harness import HarnessResult  # noqa: E402
from quill.core.ai.plan_first import PlanChoice  # noqa: E402
from quill.core.ai.project import Project  # noqa: E402
from quill.ui import agent_plan_review  # noqa: E402
from quill.ui.project_task_commands import ProjectTaskMixin  # noqa: E402
from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow  # noqa: E402

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx needs display",
)


@pytest.mark.parametrize("choice", list(PlanChoice))
def test_ordinary_first_plan_native_choices_keep_draft_and_queue(
    wx_session_app, tmp_path, monkeypatch, choice
):
    project_root = tmp_path / "project"
    project_root.mkdir()
    original = project_root / "main.py"
    original.write_text("print('hello')\n", encoding="utf-8")
    project = Project(project_root)
    jobs, sessions, said = [], [], []
    owner = SimpleNamespace(
        _project_data_dir=lambda: tmp_path / "data",
        _ai_task_budgets=lambda: {},
    )

    def start_session(_agent, ctx, registry, *_args, **_kwargs):
        session = SimpleNamespace(
            run=lambda: HarnessResult("completed", "1. Inspect main.py"),
            cancel=lambda: None,
        )
        sessions.append((session, ctx, registry))
        return session

    harness = SimpleNamespace(id="test", start_tool_session=start_session)
    hooks = ProjectTaskHooks(
        announce=said.append,
        connection="fake",
        make_runner=lambda approval, ui: ProjectTaskMixin._project_runner(
            owner, harness, approval, ui, project
        ),
        make_host=lambda *_: None,
        project=project.name,
        submit=lambda name, work, **callbacks: jobs.append((name, work, callbacks)),
    )
    window = ProjectTaskWindow(None, hooks)
    try:
        window.Show()
        assert not window._plan_checkbox.GetValue()
        window.instruction.SetValue("Inspect the project")
        window.send()
        assert len(jobs) == 1 and len(sessions) == 1
        assert window._plan_protected and window._runner.planning_active
        assert "Read-only planning" in window.status.GetValue()
        assert "project.edit" not in sessions[0][2].names()
        window.instruction.SetValue("Queued follow-up")
        window.send()
        window.instruction.SetValue("Unsent draft")
        window.instruction.SetSelection(2, 6)
        _name, work, callbacks = jobs[0]
        callbacks["on_success"](_name, work())
        wx.YieldIfNeeded()
        assert window._plan_review_waiting()
        assert window.instruction.GetValue() == "Unsent draft"
        assert window.instruction.GetSelection() == (2, 6)
        assert [row.text for row in window._queue.items()] == ["Queued follow-up"]
        assert len(jobs) == 1
        assert original.read_text(encoding="utf-8") == "print('hello')\n"

        def review(dialog, _title):
            assert dialog.GetAffirmativeId() == wx.ID_NONE
            dialog.plan.ChangeValue("# Plan\n1. Preserve main.py")
            dialog.note.ChangeValue("Only inspect.")
            dialog.choice = choice
            return wx.ID_CANCEL if choice is PlanChoice.ANSWER_LATER else wx.ID_OK

        monkeypatch.setattr(agent_plan_review, "show_modal_dialog", review)
        window.review_plan()
        assert window.instruction.GetValue() == "Unsent draft"
        assert [row.text for row in window._queue.items()] == ["Queued follow-up"]
        if choice is PlanChoice.APPROVE_START:
            assert len(jobs) == 2 and len(sessions) == 2
            assert sessions[1][2].gate.supervised
            assert "# Plan\n1. Preserve main.py" in sessions[1][1].prompt
            assert not window._plan_review_waiting()
        elif choice is PlanChoice.KEEP_PLANNING:
            assert len(jobs) == 2 and len(sessions) == 2
            assert "project.edit" not in sessions[1][2].names()
            assert "Only inspect." in sessions[1][1].prompt
        else:
            assert len(jobs) == 1 and len(sessions) == 1
            assert window._plan_review_waiting() is (choice is PlanChoice.ANSWER_LATER)
            if choice is PlanChoice.ANSWER_LATER:
                window.stop()
                assert not window._plan_review_waiting()
                assert window._runner.plan_first.review is None
        assert original.read_text(encoding="utf-8") == "print('hello')\n"
    finally:
        window.Destroy()
        wx.YieldIfNeeded()
