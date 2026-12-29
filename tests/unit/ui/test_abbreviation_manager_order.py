"""Manage Abbreviations: each move is said with its new neighbour (IW-TXT-1)."""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary  # noqa: E402
from quill.core.expansion import library_order  # noqa: E402


def _entry(trigger: str, category: str = "") -> Abbreviation:
    return Abbreviation(
        id=trigger, abbreviation=trigger, expansion=f"{trigger} text", category=category
    )


def _ids(entries: list[Any]) -> list[str]:
    return [e.id for e in entries]


# -- the rules ------------------------------------------------------------------ #


def test_a_move_swaps_with_the_visible_neighbour_and_names_it() -> None:
    entries = [_entry("addr"), _entry("btw", "Work"), _entry("sig")]
    visible = ["addr", "sig"]  # btw is filtered out of view
    assert library_order.move(entries, "addr", visible, 1) == "Moved addr below sig."
    assert _ids(entries) == ["sig", "btw", "addr"]
    assert library_order.move(entries, "addr", ["sig", "addr"], 1) == "addr is already last."
    assert library_order.move(entries, "sig", ["sig", "addr"], -1) == "sig is already first."
    assert library_order.move(entries, "addr", ["sig", "addr"], -1) == "Moved addr above sig."


def test_sort_and_insert_in_order() -> None:
    entries = [_entry("zed"), _entry("addr"), _entry("mid")]
    library_order.insert_in_order(entries, _entry("b"))
    assert _ids(entries) == ["b", "zed", "addr", "mid"]  # before the first that sorts after
    assert library_order.sort_a_to_z(entries) == "Sorted 4 abbreviations A to Z."
    assert _ids(entries) == ["addr", "b", "mid", "zed"]


def test_move_to_category_says_where() -> None:
    entry = _entry("sig")
    assert library_order.move_to_category(entry, "Work") == "Moved sig to Work."
    assert library_order.move_to_category(entry, "Work") == "sig is already in Work."
    assert library_order.move_to_category(entry, "") == "Moved sig to Uncategorised."


# -- the manager ---------------------------------------------------------------- #


class _Host:
    def __init__(self) -> None:
        self.said: list[str] = []
        self.answer = wx.ID_OK
        self.pick = "Work"

    def _announce(self, message: str, **_kw: Any) -> None:
        self.said.append(message)

    def _show_modal_dialog(self, dialog: Any, _label: str) -> int:
        dialog.SetSelection(1)  # Work
        return self.answer


def test_the_category_question_goes_through_the_hosts_wrapper(manager) -> None:
    dlg, host = manager
    _select(dlg, "addr")
    assert dlg.move_to_category() == "Moved addr to Work."
    host.answer = wx.ID_CANCEL
    assert dlg.move_to_category() == ""


@pytest.fixture
def manager(wx_session_app: Any, monkeypatch, tmp_path):
    from quill.ui import abbreviation_manager_dialog as mod

    saved: list[int] = []
    monkeypatch.setattr(mod, "save_abbreviation_library", lambda *_a, **_k: saved.append(1))
    parent = wx.Frame(None)
    library = AbbreviationLibrary(
        version=2,
        abbreviations=[_entry("addr"), _entry("btw", "Work"), _entry("sig")],
    )
    host = _Host()
    dlg = mod.AbbreviationManagerDialog(parent, library, host)
    dlg.saved = saved
    yield dlg, host
    dlg.close()
    parent.Destroy()


def _select(dlg: Any, trigger: str) -> None:
    dlg._select_id(trigger)


def test_move_down_and_up_are_said_and_saved(manager) -> None:
    dlg, host = manager
    _select(dlg, "addr")
    dlg.move_selected(1)
    assert host.said[-1] == "Moved addr below btw."
    assert _ids(dlg._library.abbreviations) == ["btw", "addr", "sig"]
    assert dlg._selected_abbreviation().id == "addr"  # the selection follows it
    dlg.move_selected(-1)
    assert host.said[-1] == "Moved addr above btw."
    assert dlg.saved


def test_the_keys_on_the_list_reach_each_command(manager, monkeypatch) -> None:
    dlg, host = manager
    _select(dlg, "sig")
    assert dlg.order_key(wx.WXK_UP, wx.MOD_ALT)
    assert host.said[-1] == "Moved sig above btw."
    assert dlg.order_key(ord("S"), wx.MOD_CONTROL | wx.MOD_SHIFT)
    assert host.said[-1] == "Sorted 3 abbreviations A to Z."
    asked: list[str] = []
    monkeypatch.setattr(dlg, "_ask_category", lambda abbr: asked.append(abbr.id) or "Work")
    assert dlg.order_key(ord("M"), wx.MOD_CONTROL | wx.MOD_SHIFT)
    assert asked == ["sig"] and host.said[-1] == "Moved sig to Work."
    assert not dlg.order_key(ord("Q"), wx.MOD_CONTROL)


def test_move_to_category_cancelled_changes_nothing(manager, monkeypatch) -> None:
    dlg, host = manager
    _select(dlg, "addr")
    monkeypatch.setattr(dlg, "_ask_category", lambda _abbr: None)
    assert dlg.move_to_category() == ""
    assert dlg._library.abbreviations[0].category == ""


def test_the_context_menu_has_the_four_rows(manager) -> None:
    dlg, _host = manager
    _select(dlg, "addr")
    labels = [row.label for row in dlg.context_rows()]
    for label in ("Move U&p", "Move Do&wn", "Move to Categor&y...", "Sort &A to Z"):
        assert label in labels
    assert dlg.category_choices() == ["Uncategorised", "Work"]
