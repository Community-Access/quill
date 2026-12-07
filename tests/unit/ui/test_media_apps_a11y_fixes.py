"""Accessibility fixes in the Studio, Player, Radio and Cast windows.

Headless: each test drives one handler with a stand-in for ``self``, because
what failed was the handler's decision (what it says, which row it reads), not
a widget. No wx.App is created.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui.podcasts import search_everywhere_dialog, share_actions, stats_dialog
from quill.ui.radio import quick_actions_command, search_recents
from quill.ui.radio import stats_dialog as radio_stats

_REPO = Path(__file__).resolve().parents[3]


class _BusyClipboard:
    """A clipboard another program holds: Open() is refused."""

    def Open(self) -> bool:  # noqa: N802 - wx naming
        return False

    def SetData(self, _data: object) -> None:  # noqa: N802
        raise AssertionError("must not write to a clipboard that did not open")

    def Close(self) -> None:  # noqa: N802
        raise AssertionError("must not close a clipboard that did not open")


def test_copy_podcast_link_does_not_claim_success_on_a_busy_clipboard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import wx

    monkeypatch.setattr(wx, "TheClipboard", _BusyClipboard())
    said: list[str] = []
    show = SimpleNamespace(title="Show", feed_url="https://example.com/feed.xml")
    assert share_actions.copy_show_link(show, announce=said.append) is False
    assert said and not said[0].startswith("Copied")
    assert "clipboard" in said[0]


def test_cast_statistics_copy_reports_a_busy_clipboard() -> None:
    said: list[str] = []
    fake = SimpleNamespace(
        _wx=SimpleNamespace(TheClipboard=_BusyClipboard()),
        _announce=said.append,
        _report=SimpleNamespace(GetValue=lambda: "report"),
    )
    stats_dialog.PodcastStatsWindow._on_copy(fake, None)
    assert said == ["Could not copy: the clipboard is in use by another program."]


def test_radio_statistics_copy_reports_a_busy_clipboard() -> None:
    said: list[str] = []
    fake = SimpleNamespace(
        _wx=SimpleNamespace(TheClipboard=_BusyClipboard()),
        _announce=said.append,
        _report=SimpleNamespace(GetValue=lambda: "report"),
    )
    radio_stats.RadioStatsDialog._copy(fake)
    assert said == ["Could not copy: the clipboard is in use by another program."]


def test_radio_quick_actions_do_not_say_saved_when_the_save_failed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.quick_actions import QuickActionOrders
    from quill.core.radio.quick_actions import CONTEXTS
    from quill.ui.media import quick_actions_dialog

    edited = QuickActionOrders.defaults(CONTEXTS)

    class _Dialog:
        def __init__(self, _parent: object, **_kwargs: Any) -> None:
            pass

        def show(self) -> object:
            return edited

    def _explode(*_a: object, **_k: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(quick_actions_dialog, "QuickActionsDialog", _Dialog)
    monkeypatch.setattr("quill.core.radio.quick_actions.save_radio_quick_actions", _explode)
    said: list[str] = []
    host = SimpleNamespace(
        frame=None, _radio_quick_actions=QuickActionOrders.defaults(CONTEXTS), _announce=said.append
    )
    quick_actions_command.open_quick_actions(host)
    assert said == ["Quick Actions changed for this session, but could not be saved."]


def test_the_newest_remembered_radio_search_can_be_picked() -> None:
    """Row 0 is the newest search; ``or -1`` once read it as 'nothing picked'."""
    ran: list[str] = []
    query = SimpleNamespace(name="jazz", tag="", country="", label=lambda: "jazz")
    fake = SimpleNamespace(
        _recent_searches=[query],
        _name_ctrl=SimpleNamespace(SetValue=lambda v: ran.append(f"name:{v}")),
        _tag_ctrl=SimpleNamespace(SetValue=lambda v: None),
        _select_country=lambda c: None,
        _announce=lambda m: None,
        _on_search=lambda e: ran.append("search"),
    )
    search_recents.RecentSearchesMixin._on_recent_search_picked(
        fake, SimpleNamespace(GetSelection=lambda: 0)
    )
    assert ran == ["name:jazz", "search"]


def test_the_newest_remembered_search_everywhere_query_can_be_picked() -> None:
    ran: list[str] = []
    fake = SimpleNamespace(
        _recent=["first", "second"],
        _query_ctrl=SimpleNamespace(SetValue=lambda v: ran.append(v)),
        _announce=lambda m: None,
        _on_search_click=lambda e: ran.append("search"),
    )
    search_everywhere_dialog.SearchEverywhereDialog._on_recent_picked(
        fake, SimpleNamespace(GetSelection=lambda: 0)
    )
    assert ran == ["first", "search"]


def test_search_everywhere_go_to_with_nothing_chosen_says_so() -> None:
    said: list[str] = []
    ended: list[object] = []
    fake = SimpleNamespace(
        _list=SimpleNamespace(GetSelection=lambda: -1),
        _results=[],
        _announce=said.append,
        dialog=SimpleNamespace(EndModal=ended.append),
        _wx=SimpleNamespace(ID_OK=5100),
    )
    search_everywhere_dialog.SearchEverywhereDialog._on_go(fake, None)
    assert ended == []
    assert said == ["There are no results to go to yet."]


def _source(relative: str) -> str:
    return (_REPO / relative).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("relative", "needle"),
    [
        # Each pair below used to claim one Alt letter twice in one window.
        ("quill/ui/audio_studio/translated_speech_export.py", "&Translate with:"),
        ("quill/ui/updates/channel_risk_dialog.py", 'label="Be&fore you move:"'),
        ("quill/ui/radio/add_station_dialog.py", 'label="Te&st"'),
        # No free letter is left on this crowded surface, so the loser gets none.
        ("quill/ui/radio/player_panel.py", 'label="Add to Favorites"'),
        ("quill/ui/radio/caption_settings_dialog.py", 'wx.ID_OK, "Save"'),
    ],
)
def test_collided_access_keys_were_moved(relative: str, needle: str) -> None:
    assert needle in _source(relative)


def test_convert_audio_help_names_the_real_default() -> None:
    """The Choice preselects Rename, so the help may not call Skip the default."""
    source = _source("quill/ui/audio_studio/convert_audio_dialog.py")
    assert "skip it (the default" not in source
    assert "rename to keep both (the default" in source


def test_weather_gone_alert_timer_checks_a_real_closed_flag() -> None:
    source = _source("quill/ui/weather/weather_center_dialog.py")
    assert "if self else None" not in source
    # A destroyed wx window is falsy; the old guard tested the plain-Python
    # dialog object, which is always truthy.
    assert "if self._win else None" in source


def test_station_browser_menu_titles_do_not_share_a_letter_with_its_controls() -> None:
    """&Go vs &Genre and &Station vs Stop: the menu won, the control went dead (#3809)."""
    import re
    from pathlib import Path

    import quill.ui.radio.station_browser_dialog as module

    text = Path(module.__file__).read_text(encoding="utf-8")
    controls = set()
    for label in re.findall(r'(?:label=|SetLabel\(|\()"([^"]*&[A-Za-z][^"]*)"', text):
        if "\\t" in label or label.startswith("&Close"):
            continue
        controls.add(label[label.index("&") + 1].upper())
    menus = {"R", "A", "W"}
    assert '"&Radio"' in text and 'title="St&ation"' in text
    assert not controls & menus, controls & menus


def test_change_shortcuts_opens_the_editor_after_the_sheet_has_gone() -> None:
    """The editor was opened from inside the dying sheet's own handler (#3809)."""
    source = _source("quill/ui/radio/cheat_sheet_dialog.py")
    assert "wx.CallAfter(opener)" in source
    assert "\n            opener()" not in source
    assert "\n        opener()" not in source
