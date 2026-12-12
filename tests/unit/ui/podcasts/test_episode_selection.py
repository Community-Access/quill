"""Select All and Invert Selection on the episode list (earshot.md E5)."""

from __future__ import annotations

from contextlib import nullcontext
from typing import Any

import pytest
import wx

from quill.ui.podcasts import episode_selection
from quill.ui.podcasts.episode_selection import invert_selection, select_all, selection_key
from tests.wx_session import patch_call_after


@pytest.fixture(autouse=True)
def event_blocker(monkeypatch):
    monkeypatch.setattr(wx, "EventBlocker", lambda *args: nullcontext())


class _List:
    def __init__(self, count: int, selected: set[int] | None = None) -> None:
        self.count = count
        self.selected = set(selected or ())

    def GetItemCount(self) -> int:  # noqa: N802 - wx's name
        return self.count

    def Select(self, index: int, on: bool = True) -> None:  # noqa: N802
        (self.selected.add if on else self.selected.discard)(index)

    def GetSelectedItemCount(self):  # noqa: N802
        return len(self.selected)

    def SetItemState(self, index, state, mask):  # noqa: N802
        assert mask == wx.LIST_STATE_SELECTED
        if index == -1:
            self.selected = set(range(self.count)) if state else set()
        else:
            self.Select(index, bool(state))
        return True

    def GetFirstSelected(self) -> int:  # noqa: N802
        return min(self.selected) if self.selected else -1

    def GetNextSelected(self, index: int) -> int:  # noqa: N802
        later = sorted(i for i in self.selected if i > index)
        return later[0] if later else -1


class _Host:
    def __init__(self, episodes: _List) -> None:
        self._episodes = episodes
        self.said: list[str] = []

    def _announce(self, text: str) -> None:
        self.said.append(text)


class _Key:
    def __init__(
        self, code: int, *, ctrl: bool = True, shift: bool = False, alt: bool = False
    ) -> None:
        self.code, self.ctrl, self.shift, self.alt = code, ctrl, shift, alt

    def GetKeyCode(self) -> int:  # noqa: N802
        return self.code

    def ControlDown(self) -> bool:  # noqa: N802
        return self.ctrl

    def ShiftDown(self) -> bool:  # noqa: N802
        return self.shift

    def AltDown(self) -> bool:  # noqa: N802
        return self.alt


def test_select_all_selects_every_row_and_says_how_many() -> None:
    host = _Host(_List(412, {3}))
    select_all(host)
    assert host._episodes.selected == set(range(412))
    assert host.said == ["All 412 episodes selected."]


def test_select_all_announces_the_actual_count_after_the_host_refresh() -> None:
    host = _Host(_List(4))
    host._on_episode_selected = lambda event: host._episodes.Select(0, False)
    select_all(host)
    assert host._episodes.selected == {1, 2, 3}
    assert host.said == [
        "The selection changed. 3 of 4 episodes selected. Check before continuing."
    ]


def test_invert_selects_the_exceptions() -> None:
    host = _Host(_List(5, {0, 1, 2}))
    invert_selection(host)
    assert host._episodes.selected == {3, 4}
    assert host.said == ["2 of 5 episodes selected."]


def test_an_empty_list_says_so() -> None:
    host = _Host(_List(0))
    select_all(host)
    assert host.said == ["There are no episodes here to select."]


def test_the_keys_only_belong_to_the_focused_list(monkeypatch: Any) -> None:
    host = _Host(_List(3))
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: host._episodes))
    assert selection_key(host, _Key(ord("A"))) is True
    assert host._episodes.selected == {0, 1, 2}
    assert selection_key(host, _Key(ord("I"), shift=True)) is False  # Ctrl+Shift+I is the Inbox
    assert selection_key(host, _Key(ord("I"), ctrl=False, shift=True, alt=True)) is True
    assert host._episodes.selected == set()
    assert selection_key(host, _Key(ord("A"), ctrl=False)) is False
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: object()))  # the search box
    assert selection_key(host, _Key(ord("A"))) is False


def test_the_module_names_its_two_commands() -> None:
    assert set(episode_selection.__all__) == {"invert_selection", "select_all", "selection_key"}


class _LargeList(_List):
    def __init__(self, count, selected):
        super().__init__(count, selected)
        self.state_writes = []
        self.probes = 0
        self.alive = True
        self.enabled = True

    def SetItemState(self, index, state, mask):  # noqa: N802
        assert self.alive
        assert mask == wx.LIST_STATE_SELECTED
        self.state_writes.append(index)
        if index == -1:
            self.selected = set(range(self.count)) if state else set()
        else:
            super().Select(index, bool(state))
        return True

    def Select(self, index, on=True):  # noqa: N802
        self.SetItemState(index, wx.LIST_STATE_SELECTED if on else 0, wx.LIST_STATE_SELECTED)

    def IsSelected(self, index):  # noqa: N802
        self.probes += 1
        return index in self.selected

    def GetSelectedItemCount(self):  # noqa: N802
        return len(self.selected)

    def GetTopLevelParent(self):  # noqa: N802
        return self

    def IsBeingDeleted(self):  # noqa: N802
        return not self.alive

    def Disable(self):  # noqa: N802
        self.enabled = False
        return True

    def Enable(self):  # noqa: N802
        self.enabled = True

    def SetFocus(self):  # noqa: N802
        assert self.enabled


def _large_host(monkeypatch, selected):
    host = _Host(_LargeList(20_000, selected))
    host._current_episodes = []
    pending = []
    patch_call_after(monkeypatch, pending.append)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: host._episodes))
    return host, pending


def test_20k_select_all_then_invert_use_one_native_operation_each(monkeypatch):
    from quill.apps.podcasts_extensions import CastExtensionsMixin

    host, pending = _large_host(monkeypatch, {20})
    assert CastExtensionsMixin._cast_extension_key(host, _Key(ord("A")))
    assert host._episodes.state_writes == [-1]
    assert host._episodes.selected == set(range(20_000))
    assert CastExtensionsMixin._cast_extension_key(
        host, _Key(ord("I"), ctrl=False, shift=True, alt=True)
    )
    assert host._episodes.state_writes == [-1, -1]
    assert not host._episodes.selected
    assert not pending
    assert host.said == ["All 20000 episodes selected.", "No episodes selected."]


def test_20k_invert_few_exceptions_does_not_walk_the_whole_list(monkeypatch):
    host, pending = _large_host(monkeypatch, {2, 88})
    invert_selection(host)
    assert not pending
    assert host._episodes.state_writes == [-1, 2, 88]
    assert host._episodes.selected == set(range(20_000)) - {2, 88}
    assert host.said == ["19998 of 20000 episodes selected."]


def test_20k_mixed_selection_yields_and_announces_only_the_final_state(monkeypatch):
    host, pending = _large_host(monkeypatch, set(range(0, 20_000, 2)))
    box = host._episodes
    invert_selection(host)
    assert pending and not host.said
    assert not box.enabled
    previous = 0
    while pending:
        work = len(box.state_writes) + box.probes
        assert work - previous <= 513
        previous = work
        pending.pop(0)()
    assert box.enabled
    assert box.selected == set(range(1, 20_000, 2))
    assert host.said == ["10000 of 20000 episodes selected."]


def test_replacement_with_same_count_cancels_pending_work(monkeypatch):
    host, pending = _large_host(monkeypatch, set(range(0, 20_000, 2)))
    invert_selection(host)
    assert pending
    host._current_episodes = []
    host._episodes.selected = {8}
    pending.pop(0)()
    assert not pending and host._episodes.enabled
    assert host._episodes.selected == {8}
    assert not host.said


def test_menu_inverts_dense_selection_and_refreshes_just_once(monkeypatch):
    from unittest.mock import Mock

    from quill.ui.podcasts.context_menus import _append_selection_items

    host, pending = _large_host(monkeypatch, set(range(20_000)) - {5, 30})
    host._wx = wx
    host._on_episode_selected = Mock()
    menu = Mock()
    _append_selection_items(host, menu, 19_998)
    menu.Bind.call_args.args[1](None)
    while pending:
        pending.pop(0)()
    assert host._episodes.selected == {5, 30}
    assert host._episodes.state_writes == [-1, 30, 5]
    assert host.said == ["2 of 20000 episodes selected."]
    host._on_episode_selected.assert_called_once()


def test_mid_update_failure_releases_window_and_clears_partial_selection(monkeypatch):
    host, pending = _large_host(monkeypatch, set(range(10_000)))
    box = host._episodes
    original = box.SetItemState

    def fail_one_write(index, state, mask):
        if index >= 0:
            raise RuntimeError("list unavailable")
        return original(index, state, mask)

    monkeypatch.setattr(box, "SetItemState", fail_one_write)
    invert_selection(host)
    while pending:
        pending.pop(0)()
    assert box.enabled and not box.selected
    assert len(host.said) == 1 and "Could not invert" in host.said[0]


def test_closed_view_stops_pending_work_and_duplicate_commands_are_ignored(monkeypatch):
    host, pending = _large_host(monkeypatch, set(range(0, 20_000, 2)))
    invert_selection(host)
    select_all(host)
    invert_selection(host)
    assert len(pending) == 1
    host._episodes.alive = False
    pending.pop(0)()
    assert not pending and not host.said
    assert not host._episodes.state_writes
