"""The two task budgets as settings (#2564): shared by both editors, reachable in both."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.ai import task_usage


def test_both_editors_carry_the_budgets_and_a_stored_value_is_cleaned() -> None:
    from quill.core.lite.settings import Settings as LiteSettings
    from quill.core.settings import Settings
    from quill.core.transcription_settings import editor_fields

    for settings in (Settings(), LiteSettings()):
        assert settings.agent_step_budget == 0 and settings.agent_request_budget == 0
    read = editor_fields({"agent_step_budget": "25", "agent_request_budget": -4})
    assert (read["agent_step_budget"], read["agent_request_budget"]) == (25, 0)
    assert editor_fields({})["agent_step_budget"] == 0  # an older file: no budget


def test_quill_reaches_the_budgets_in_settings() -> None:
    from quill.core.settings_specs import SettingSpec
    from quill.core.transcription_settings import notification_specs

    specs = {spec.key: spec for spec in notification_specs(SettingSpec)}
    for key in (task_usage.STEP_BUDGET_SETTING, task_usage.REQUEST_BUDGET_SETTING):
        assert specs[key].kind == "int" and specs[key].minimum == 0
        assert "80 percent" in specs[key].description


def test_quill_lite_reaches_them_in_preferences_with_help_on_each(wx_session_app: Any) -> None:
    wx = pytest.importorskip("wx")
    from quill.apps.lite_preferences_notify import NotifyPrefs
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    settings = SimpleNamespace(agent_step_budget=12, agent_request_budget=0)
    dialog = wx.Dialog(None)
    try:
        prefs = NotifyPrefs(dialog, wx.BoxSizer(wx.VERTICAL), settings)
        steps = prefs.budgets[task_usage.STEP_BUDGET_SETTING]
        requests = prefs.budgets[task_usage.REQUEST_BUDGET_SETTING]
        assert steps.GetValue() == 12 and requests.GetValue() == 0
        assert "0 means no budget" in steps.GetHelpText()
        assert "requests" in requests.GetHelpText()

        assert prefs.apply() is False  # nothing changed
        requests.SetValue(30)
        assert prefs.apply() is True
        assert (settings.agent_step_budget, settings.agent_request_budget) == (12, 30)
    finally:
        dialog.Destroy()


def test_a_project_task_is_given_the_persons_budgets() -> None:
    from quill.ui.project_task_commands import ProjectTaskMixin

    owner = ProjectTaskMixin.__new__(ProjectTaskMixin)
    host = SimpleNamespace(settings=SimpleNamespace(agent_step_budget=15, agent_request_budget="x"))
    owner._ai_host = lambda: host  # type: ignore[attr-defined]

    assert owner._ai_task_budgets() == {"step_budget": 15, "request_budget": 0}
