"""Manage Stashes: Apply and Drop are named, confirmed, off the UI thread, reported.

#4706 row 6. Git is a fake that records what it was asked; no repository is
touched and no stash exists anywhere.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

import quill.core.local_git as local_git
from quill.core.local_git import LocalGitError, StashEntry
from quill.ui.main_frame_local_git import LocalGitMixin

ID_OK, YES, NO, ID_YES = 5100, 2, 8, 5103
YES_NO, NO_DEFAULT, ICON_WARNING, ICON_ERROR, OK = 0x0A, 0x80, 0x100, 0x200, 0x04

STASHES = [StashEntry(ref="stash@{0}", message="WIP on main"), StashEntry("stash@{1}", "older")]


class _Tasks:
    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, name: str, func: Any, *, on_success=None, on_failure=None, **_kw: Any):
        self.jobs.append((name, func, on_success, on_failure))

    def finish(self) -> None:
        name, func, on_success, on_failure = self.jobs.pop(0)
        try:
            result = func(cancellation_token=None, operation_id=name, progress_callback=None)
        except Exception as error:  # noqa: BLE001 - delivered as the manager does
            on_failure(name, error)
            return
        on_success(name, result)


class _Menu:
    """A popup menu that 'presses' the item whose label starts with *press*."""

    press: str | None = None
    last: _Menu | None = None

    def __init__(self) -> None:
        self.items: list[tuple[int, str]] = []
        self.handler: Any = None
        self.destroyed = False
        _Menu.last = self

    def Append(self, item_id: int, label: str) -> None:
        self.items.append((int(item_id), label))

    def Bind(self, _event: Any, handler: Any) -> None:
        self.handler = handler

    def Destroy(self) -> None:
        self.destroyed = True


class _ChoiceDialog:
    selection = 0

    def __init__(self, _parent: Any, _message: str, _title: str, labels: list[str]) -> None:
        self.labels = labels

    def __enter__(self) -> _ChoiceDialog:
        return self

    def __exit__(self, *_a: Any) -> None:
        return None

    def GetSelection(self) -> int:
        return type(self).selection


class _Frame:
    def PopupMenu(self, menu: _Menu) -> None:
        if _Menu.press is None:
            return  # Escape
        for item_id, label in menu.items:
            if label.replace("&", "").startswith(_Menu.press):
                menu.handler(SimpleNamespace(GetId=lambda item_id=item_id: item_id))


class _Host(LocalGitMixin):
    def __init__(self, answer: int = YES) -> None:
        ids = iter(range(100, 200))
        self._wx = SimpleNamespace(
            Menu=_Menu,
            NewIdRef=lambda: next(ids),
            EVT_MENU=object(),
            SingleChoiceDialog=_ChoiceDialog,
            ID_OK=ID_OK,
            YES=YES,
            ID_YES=ID_YES,
            YES_NO=YES_NO,
            NO_DEFAULT=NO_DEFAULT,
            ICON_WARNING=ICON_WARNING,
            ICON_ERROR=ICON_ERROR,
            OK=OK,
        )
        self.frame = _Frame()
        self._task_manager = _Tasks()
        self.answer = answer
        self.statuses: list[str] = []
        self.boxes: list[tuple[str, str, int]] = []

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _show_modal_dialog(self, _dialog: Any, _title: str) -> int:
        return ID_OK

    def _show_message_box(self, message: str, title: str, style: int) -> int:
        self.boxes.append((message, title, style))
        return self.answer

    def _local_git_runner(self) -> str:
        return "fake-runner"


@pytest.fixture
def git(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str, str]]:
    calls: list[tuple[str, str, str, str]] = []
    monkeypatch.setattr(
        local_git,
        "stash_apply",
        lambda root, ref, *, runner: calls.append(("apply", root, ref, runner)),
    )
    monkeypatch.setattr(
        local_git,
        "stash_drop",
        lambda root, ref, *, runner: calls.append(("drop", root, ref, runner)),
    )
    _Menu.press = None
    _ChoiceDialog.selection = 0
    return calls


def test_the_menu_items_have_access_keys(git) -> None:
    host = _Host()

    host._on_local_git_stashes("repo", STASHES)

    menu = _Menu.last
    assert menu is not None and menu.destroyed
    assert [label for _id, label in menu.items] == ["&Apply", "&Drop..."]
    keys = [label[label.index("&") + 1].lower() for _id, label in menu.items]
    assert keys == ["a", "d"], "each item has its own letter"
    assert git == [] and host.statuses == [], "Escape from the menu does nothing"


def test_apply_runs_off_the_ui_thread_and_reports(git) -> None:
    host = _Host()
    _Menu.press = "Apply"
    _ChoiceDialog.selection = 1

    host._on_local_git_stashes("repo", STASHES)

    assert git == [], "git must not run on the UI thread"
    assert host.statuses == ["Applying stash@{1}..."]
    assert host.boxes == [], "Apply asks nothing"
    assert [job[0] for job in host._task_manager.jobs] == ["git-stash-apply"]

    host._task_manager.finish()

    assert git == [("apply", "repo", "stash@{1}", "fake-runner")]
    assert host.statuses[-1] == "Applied stash@{1}"


def test_drop_asks_first_and_no_is_the_default(git) -> None:
    host = _Host(answer=NO)
    _Menu.press = "Drop"

    host._on_local_git_stashes("repo", STASHES)

    assert len(host.boxes) == 1
    message, title, style = host.boxes[0]
    assert message.startswith("Drop stash@{0}: WIP on main?")
    assert "cannot be undone" in message
    assert title == "Drop Stash"
    assert style & YES_NO and style & NO_DEFAULT and style & ICON_WARNING
    assert host._task_manager.jobs == [] and git == [], "No drops nothing"
    assert host.statuses == ["Drop cancelled"]


@pytest.mark.parametrize("yes", [YES, ID_YES])
def test_a_confirmed_drop_runs_off_the_ui_thread_and_reports(git, yes) -> None:
    host = _Host(answer=yes)
    _Menu.press = "Drop"

    host._on_local_git_stashes("repo", STASHES)

    assert git == [], "git must not run on the UI thread"
    assert host.statuses == ["Dropping stash@{0}..."]

    host._task_manager.finish()

    assert git == [("drop", "repo", "stash@{0}", "fake-runner")]
    assert host.statuses[-1] == "Dropped stash@{0}"
    assert len(host.boxes) == 1, "only the confirmation; success is not a second dialog"


@pytest.mark.parametrize(
    ("press", "name", "verb"), [("Apply", "stash_apply", "apply"), ("Drop", "stash_drop", "drop")]
)
def test_a_git_failure_is_said_and_shown(git, monkeypatch, press, name, verb) -> None:
    error = LocalGitError("error: Your local changes would be overwritten")

    def boom(_root: str, _ref: str, *, runner: Any) -> None:
        raise error

    monkeypatch.setattr(local_git, name, boom)
    host = _Host(answer=YES)
    _Menu.press = press

    host._on_local_git_stashes("repo", STASHES)
    host._task_manager.finish()

    message = f"Could not {verb} stash@{{0}}: {error}"
    assert "would be overwritten" in message
    assert host.statuses[-1] == message
    assert host.boxes[-1] == (message, "Manage Stashes", ICON_ERROR | OK)
    assert not any(status.startswith(("Applied", "Dropped")) for status in host.statuses)


def test_no_stashes_says_so_and_shows_no_menu(git) -> None:
    host = _Host()
    _Menu.last = None

    host._on_local_git_stashes("repo", [])

    assert host.statuses == ["No stashes"] and _Menu.last is None
