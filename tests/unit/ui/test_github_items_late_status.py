"""A late run, workflow, branch or batch answer never touches a closed GitHub Items window.

#4704 Row 29: the worker posted ``_set_status`` through ``wx.CallAfter`` with no
liveness check, so an answer arriving after Close reached destroyed controls.
Fakes only.
"""

from __future__ import annotations

from typing import Any

from quill.ui.github_items_dialog_run_actions import GitHubRunActionsUiMixin


class _Dialog:
    def __init__(self, closing: bool) -> None:
        self.closing = closing

    def IsBeingDeleted(self) -> bool:  # noqa: N802 - wx shape
        return self.closing


class _Window(GitHubRunActionsUiMixin):
    def __init__(self, closing: bool) -> None:
        self.dialog: Any = _Dialog(closing)
        self.said: list[str] = []
        self.reloads = 0

    def _set_status(self, message: str, **_kw: Any) -> None:
        self.said.append(message)

    def _reload(self) -> None:
        self.reloads += 1


def test_a_late_result_for_a_closed_window_is_dropped() -> None:
    window = _Window(closing=True)
    window._run_action_done("Run cancelled", True)
    window._late_status("GitHub said no")
    assert window.said == [] and window.reloads == 0


def test_a_result_for_an_open_window_is_said_and_reloads() -> None:
    window = _Window(closing=False)
    window._run_action_done("Run cancelled", True)
    window._late_status("GitHub said no")
    assert window.said == ["Run cancelled", "GitHub said no"] and window.reloads == 1
