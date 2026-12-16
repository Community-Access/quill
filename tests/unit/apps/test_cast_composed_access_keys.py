"""Build the actual Podcasts, Episode, Playback, Transcript and Tools menus,
including rows added by other modules, and check every access letter in each.

Each menu and each submenu is its own access-key namespace (GATE-14); the stub
menus below keep their own labels, so a submenu's rows are checked as a group
of their own and its title is checked in its parent's.
"""

from itertools import count
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps.podcasts_menu import CastMenuBarMixin
from quill.apps.podcasts_routes import CastPlaceRoutesMixin
from quill.apps.podcasts_view_menu import CastViewMenuMixin
from quill.ui.main_frame_podcasts import PodcastsMixin

_ALL_MENUS: list["_Menu"] = []


class _Menu:
    def __init__(self):
        self.labels = []
        self.title = ""
        _ALL_MENUS.append(self)

    def Append(self, item, label):
        self.labels.append(label.split("\t")[0])
        return self  # stands in for the wx.MenuItem, which Cast checks directly

    AppendRadioItem = AppendCheckItem = Append

    def AppendSubMenu(self, submenu, label):
        submenu.title = label
        self.labels.append(label)

    def AppendSeparator(self):
        pass

    def GetMenuItemCount(self):
        return len(self.labels)

    def InsertSeparator(self, _position):
        pass

    def Bind(self, *args, **kwargs):
        pass

    Check = Enable = Bind


class _Host(CastMenuBarMixin, CastPlaceRoutesMixin, CastViewMenuMixin):
    _wx = wx
    _append_podcast_recent_submenu = PodcastsMixin._append_podcast_recent_submenu

    def __init__(self, advanced):
        self.frame = Mock()
        self.commands = Mock()
        self.features = Mock()
        self._safe_mode = False
        self._binding_for = lambda command: ""
        self._cast_area_enabled = lambda area: True
        self._cast_shows_row = lambda row: advanced
        self._podcast_history = SimpleNamespace(
            resume_on_launch=False,
            episodes=[SimpleNamespace(episode_title="A & B", show_title="Test")],
        )
        self._keep_menu_ids = self._retain_podcast_menu_ids = Mock()
        self._menu_label = lambda label, command: label
        self._build_view_menu = Mock()

    def _append_scribe_tools_submenu(self, menu):
        menu.AppendSubMenu(_Menu(), "&Scribe for Documents")


def _app_sounds_row(_host, menu, *, label):
    menu.AppendCheckItem(0, label)


@pytest.mark.parametrize("advanced", [False, True])
def test_composed_cast_menus_give_each_access_letter_one_target(monkeypatch, advanced):
    menus = {}

    class Built(Exception):
        pass

    def attach(menu, title):
        menus[title] = menu.labels
        if title == "&Downloads":
            raise Built

    _ALL_MENUS.clear()
    monkeypatch.setattr(wx, "Menu", _Menu)
    monkeypatch.setattr(wx, "MenuBar", lambda: SimpleNamespace(Append=attach))
    monkeypatch.setattr(wx, "NewIdRef", count(1).__next__)
    monkeypatch.setattr("quill.ui.app_sounds.append_menu_item", _app_sounds_row)
    host = _Host(advanced)
    with pytest.raises(Built):
        host._build_menu_bar()
    host._build_tools_menu(SimpleNamespace(Append=attach))

    assert "Chapter &List..." in menus["&Episode"]
    assert "&Bookmarks..." in menus["&Episode"]
    assert any("Recently Played" in s.replace("&", "") for s in menus["&Episode"])
    assert "Pla&y Queue Run" in menus["Play&back"]
    assert "&Read Transcript..." in menus["&Transcript"]
    assert "&Global Hotkeys..." in menus["T&ools"]
    assert ("&Back Up My Podcasts..." in menus["&Podcasts"]) == advanced
    groups = dict(menus)
    groups.update({menu.title: menu.labels for menu in _ALL_MENUS if menu.title})
    assert {"Sp&eed", "S&leep", "S&ound", "Pla&y Queue Run"} <= set(groups)
    conflicts = []
    for title, labels in groups.items():
        claims = {}
        for label in labels:
            _, _, suffix = label.replace("&&", "").partition("&")
            if suffix:
                claims.setdefault(suffix[0].lower(), []).append(label)
        conflicts.extend((title, rows) for rows in claims.values() if len(rows) > 1)
    assert not conflicts, str(conflicts)
