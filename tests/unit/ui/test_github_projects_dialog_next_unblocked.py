"""The Next Unblocked button walks the open, unblocked work and says where it landed (GX06)."""

from __future__ import annotations

from quill.core.github.project_models import (
    GitHubIssueLink,
    GitHubProject,
    GitHubProjectBoard,
    GitHubProjectItem,
)
from quill.ui import github_projects_dialog


def _item(node: str, number: int, title: str, *, blocked: bool = False, state: str = "OPEN"):
    blockers = (
        (GitHubIssueLink("b", "o/r", 99, "Blocker", "OPEN", "https://github.com/o/r/issues/99"),)
        if blocked
        else ()
    )
    return GitHubProjectItem(
        node,
        f"c-{node}",
        "issue",
        "o/r",
        number,
        title,
        state,
        f"https://github.com/o/r/issues/{number}",
        False,
        blocked_by=blockers,
    )


class _List:
    def __init__(self) -> None:
        self.selection = -1

    def SetSelection(self, index: int) -> None:
        self.selection = index

    def GetSelection(self) -> int:
        return self.selection


class _Button:
    def __init__(self) -> None:
        self.enabled = True

    def Enable(self, value: bool = True) -> None:
        self.enabled = value


class _Text:
    def SetValue(self, _value: str) -> None:
        return None


def _dialog(items: list[GitHubProjectItem]):
    dialog = object.__new__(github_projects_dialog.GitHubProjectsDialog)
    project = GitHubProject("p", "Plan", 1, "https://github.com/o/r/projects/1")
    dialog._board = GitHubProjectBoard(project, (), tuple(items))
    dialog._items = list(items)
    dialog._list = _List()
    dialog._details = _Text()
    dialog._open_btn = _Button()
    dialog._actions_btn = _Button()
    dialog._selected_item_id = ""
    spoken: list[str] = []
    dialog._announce = spoken.append
    return dialog, spoken


def test_the_button_skips_blocked_and_closed_work_and_wraps_around() -> None:
    items = [
        _item("a", 1, "Blocked one", blocked=True),
        _item("b", 2, "First ready"),
        _item("c", 3, "Done", state="CLOSED"),
        _item("d", 4, "Second ready"),
    ]
    dialog, spoken = _dialog(items)

    dialog._next_unblocked(None)
    assert dialog._list.selection == 1
    assert dialog._selected_item_id == "b"
    dialog._next_unblocked(None)
    assert dialog._list.selection == 3
    dialog._next_unblocked(None)
    assert dialog._list.selection == 1  # wraps
    assert spoken == [
        "Selected unblocked work: First ready.",
        "Selected unblocked work: Second ready.",
        "Selected unblocked work: First ready.",
    ]


def test_the_button_says_so_when_nothing_is_unblocked() -> None:
    dialog, spoken = _dialog([_item("a", 1, "Blocked", blocked=True)])

    dialog._next_unblocked(None)

    assert dialog._list.selection == -1
    assert spoken == ["No open issue or pull request is currently unblocked."]


def test_the_button_is_disabled_for_a_board_with_no_ready_work(monkeypatch) -> None:
    dialog, _spoken = _dialog([_item("a", 1, "Blocked", blocked=True)])
    dialog._next_btn = _Button()
    dialog._status = _Text()
    dialog._status.SetLabel = lambda _v: None  # type: ignore[attr-defined]
    dialog._list.Set = lambda _v: None  # type: ignore[attr-defined]
    dialog._load_token = 1
    dialog.dialog = object()
    monkeypatch.setattr(github_projects_dialog, "dialog_alive", lambda _d: True)

    dialog._board_loaded(1, dialog._board, "")

    assert dialog._next_btn.enabled is False
