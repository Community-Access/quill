"""Build the actual Podcasts and Episode menus, including rows added by other modules."""

from itertools import count
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps.podcasts_menu import CastMenuBarMixin
from quill.apps.podcasts_routes import CastPlaceRoutesMixin
from quill.apps.podcasts_view_menu import CastViewMenuMixin
from quill.ui.main_frame_podcasts import PodcastsMixin


class _Menu:
    def __init__(self):
        self.labels = []

    def Append(self, item, label):
        self.labels.append(label.split("\t")[0])

    AppendRadioItem = AppendCheckItem = AppendSubMenu = Append

    def AppendSeparator(self):
        pass

    def Bind(self, *args, **kwargs):
        pass

    Check = Enable = Bind


class _Host(CastMenuBarMixin, CastPlaceRoutesMixin, CastViewMenuMixin):
    _wx = wx
    _append_podcast_recent_submenu = PodcastsMixin._append_podcast_recent_submenu

    def __init__(self, advanced):
        self.frame = Mock()
        self._cast_area_enabled = lambda area: True
        self._cast_shows_row = lambda row: advanced
        self._podcast_history = SimpleNamespace(
            resume_on_launch=False,
            episodes=[SimpleNamespace(episode_title="A & B", show_title="Test")],
        )
        self._keep_menu_ids = self._retain_podcast_menu_ids = Mock()
        self._menu_label = lambda label, command: label
        self._build_view_menu = self._append_scribe_rows = Mock()


@pytest.mark.parametrize("advanced", [False, True])
def test_composed_cast_menus_give_each_access_letter_one_target(monkeypatch, advanced):
    menus = {}

    class Built(Exception):
        pass

    def attach(menu, title):
        menus[title] = menu.labels
        if title == "&Episode":
            raise Built

    monkeypatch.setattr(wx, "Menu", _Menu)
    monkeypatch.setattr(wx, "MenuBar", lambda: SimpleNamespace(Append=attach))
    monkeypatch.setattr(wx, "NewIdRef", count(1).__next__)
    with pytest.raises(Built):
        _Host(advanced)._build_menu_bar()

    assert "Chapter &List..." in menus["&Episode"]
    assert "Pla&y Queue Run" in menus["&Episode"]
    assert any("Recently Played" in s.replace("&", "") for s in menus["&Episode"])
    assert ("&Back Up My Podcasts..." in menus["&Podcasts"]) == advanced
    conflicts = []
    for title, labels in menus.items():
        claims = {}
        for label in labels:
            _, _, suffix = label.replace("&&", "").partition("&")
            if suffix:
                claims.setdefault(suffix[0].lower(), []).append(label)
        conflicts.extend((title, rows) for rows in claims.values() if len(rows) > 1)
    assert not conflicts, str(conflicts)
