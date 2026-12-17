"""Enter on a list inside a dialog does the list's action, not the default button's.

Chapter Review's Preview, Search Sources' on/off and the two rule editors' Edit
Test were double-click only: Enter went to the dialog's default button, which
saved (or closed) the dialog instead of acting on the row. Each now routes
Enter through ``quill.ui.list_enter_hook.bind_enter_on_list``, an
``EVT_CHAR_HOOK`` that runs before the default button. These tests press Enter
through that hook with the list focused, and with something else focused, and
watch what happens.
"""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")


class _Key:
    """Just enough of a ``wx.KeyEvent`` for the char hook."""

    def __init__(self, code: int, *, modifiers: bool = False) -> None:
        self._code = code
        self._modifiers = modifiers
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx's name
        return self._code

    def HasAnyModifiers(self) -> bool:  # noqa: N802 - wx's name
        return self._modifiers

    def Skip(self, skip: bool = True) -> None:  # noqa: N802 - wx's name
        self.skipped = skip


def _focus(monkeypatch: pytest.MonkeyPatch, control: Any) -> None:
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: control))


# -- the shared hook ----------------------------------------------------------- #


def test_the_hook_takes_enter_only_on_the_list_and_only_unmodified(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.list_enter_hook import bind_enter_on_list

    frame = wx.Frame(None)
    try:
        listing = wx.ListBox(frame, choices=["a", "b"])
        other = wx.TextCtrl(frame)
        ran: list[str] = []
        hook = bind_enter_on_list(frame, listing, lambda: ran.append("ran"))

        _focus(monkeypatch, listing)
        for code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            key = _Key(code)
            hook(key)
            assert not key.skipped  # consumed: the default button never sees it
        assert ran == ["ran", "ran"]

        shifted = _Key(wx.WXK_RETURN, modifiers=True)
        hook(shifted)
        arrow = _Key(wx.WXK_DOWN)
        hook(arrow)
        assert shifted.skipped and arrow.skipped
        _focus(monkeypatch, other)
        elsewhere = _Key(wx.WXK_RETURN)
        hook(elsewhere)
        assert elsewhere.skipped  # Enter anywhere else is the dialog's, unchanged
        assert ran == ["ran", "ran"]
    finally:
        frame.Destroy()


# -- Cast: Chapter Review ------------------------------------------------------ #


def test_enter_on_a_chapter_previews_it(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.podcasts.chapters import PodcastChapter
    from quill.ui.podcasts.chapter_review_dialog import ChapterReviewDialog

    frame = wx.Frame(None)
    played: list[tuple[int, int]] = []
    said: list[str] = []
    try:
        review = ChapterReviewDialog(
            frame,
            episode_title="Episode",
            chapters=[
                PodcastChapter(start_ms=0, title="Intro"),
                PodcastChapter(start_ms=60_000, title="Interview"),
            ],
            total_ms=600_000,
            play_range=lambda start, end: played.append((start, end)),
            announce_cb=said.append,
        )
        review._list.SetSelection(1)
        _focus(monkeypatch, review._list)
        key = _Key(wx.WXK_RETURN)
        review._list_enter_hook(key)
        assert not key.skipped
        assert len(played) == 1
        start, end = played[0]
        assert start < 60_000 < end
        assert said[-1].startswith("Playing 10 seconds either side of")

        _focus(monkeypatch, review._preview_btn)
        elsewhere = _Key(wx.WXK_RETURN)
        review._list_enter_hook(elsewhere)
        assert elsewhere.skipped and len(played) == 1
        review.dialog.Destroy()
    finally:
        frame.Destroy()


# -- Radio: Search Sources ------------------------------------------------------ #


def test_enter_on_a_search_source_turns_it_on_or_off(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    from quill.core.radio import search_sources
    from quill.ui.radio.search_sources_dialog import SearchSourcesDialog

    wx_call_after([].append)  # the opening focus move is not under test
    frame = wx.Frame(None)
    said: list[str] = []
    try:
        first = search_sources.SEARCH_SOURCES[0]
        dialog = SearchSourcesDialog(
            frame,
            enabled=search_sources.DEFAULT_ENABLED,
            show_modal_dialog=lambda *_a: wx.ID_CLOSE,
            announce=said.append,
        )
        was_on = first.id in dialog.selection()
        dialog._list.SetSelection(0)
        _focus(monkeypatch, dialog._list)
        key = _Key(wx.WXK_RETURN)
        dialog._list_enter_hook(key)
        assert not key.skipped
        assert (first.id in dialog.selection()) is not was_on
        assert said[-1] == f"{first.label} {'off' if was_on else 'on'}."
        dialog.dialog.Destroy()
    finally:
        frame.Destroy()


# -- Cast: Episode Filter rule ------------------------------------------------- #


def test_enter_on_an_episode_filter_test_edits_that_test(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.podcasts.filter_conditions import FIELD_TYPE, OP_IS, FilterCondition
    from quill.core.podcasts.models_filters import PATTERN_NONE, EpisodeFilterRule
    from quill.ui.podcasts.episode_filter_rule_dialog import EpisodeFilterRuleDialog

    frame = wx.Frame(None)
    try:
        rule = EpisodeFilterRule(
            name="Trailers",
            pattern_kind=PATTERN_NONE,
            conditions=[FilterCondition(FIELD_TYPE, OP_IS, "trailer")],
        )
        dialog = EpisodeFilterRuleDialog(frame, rule=rule, episodes=[])
        edited: list[Any] = []
        replacement = FilterCondition(FIELD_TYPE, OP_IS, "bonus")

        def _test_dialog(condition: Any) -> Any:
            edited.append(condition)
            return replacement

        monkeypatch.setattr(dialog, "_test_dialog", _test_dialog)
        dialog._tests.SetSelection(0)
        _focus(monkeypatch, dialog._tests)
        key = _Key(wx.WXK_RETURN)
        dialog._tests_enter_hook(key)
        assert not key.skipped
        assert edited == [rule.conditions[0]]
        assert dialog._drafted().conditions == [replacement]
        dialog.dialog.Destroy()
    finally:
        frame.Destroy()


# -- Lineups: Edit Rule -------------------------------------------------------- #


def test_enter_on_a_lineup_rule_test_edits_that_test(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.lineups.conditions import Condition
    from quill.core.lineups.rules import Rule
    from quill.ui.lineups import rule_edit_dialog

    frame = wx.Frame(None)
    try:
        test = Condition("name", value="news")
        editor = rule_edit_dialog.RuleEditor(
            None, frame, Rule(id="r1", kind="episode", tests=(test,)), None
        )
        edited: list[Any] = []
        replacement = Condition("name", value="sport")

        def _edit_test(_host: Any, _parent: Any, _kind: str, condition: Any) -> Any:
            edited.append(condition)
            return replacement

        monkeypatch.setattr(rule_edit_dialog, "edit_test", _edit_test)
        editor._tests.SetSelection(0)
        _focus(monkeypatch, editor._tests)
        key = _Key(wx.WXK_RETURN)
        editor._tests_enter_hook(key)
        assert not key.skipped
        assert edited == [test]
        assert editor._rule.tests == (replacement,)
        editor.dialog.Destroy()
    finally:
        frame.Destroy()
