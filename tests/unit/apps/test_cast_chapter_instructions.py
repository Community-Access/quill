"""Verify the bundled Cast instructions against the commands a listener reaches."""

from __future__ import annotations

import itertools
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

DOCS = Path(__file__).resolve().parents[3] / "standalone" / "cast" / "docs"


def _text(stem: str) -> str:
    return " ".join((DOCS / f"{stem}.md").read_text(encoding="utf-8").split())


def test_cast_lessons_keep_letter_navigation_and_use_unambiguous_menus():
    lessons = _text("tutorials")
    assert "its letters work in every list" not in lessons
    assert "Winamp letters in Now Playing" in lessons
    assert "Skip Nothing" not in lessons
    assert "Stop Skipping Any" in lessons
    for chord in ("Ctrl+Alt+L ", "Ctrl+Alt+Shift+M ", "Ctrl+Alt+Shift+P "):
        assert f"Keys: {chord}" not in lessons


def test_episode_menu_reaches_the_actions_named_in_the_books(monkeypatch):
    wx = pytest.importorskip("wx")
    from quill.apps.podcasts_menu_episode import CastEpisodeMenuMixin

    monkeypatch.setattr(wx, "NewIdRef", itertools.count(100).__next__)
    monkeypatch.setattr(wx, "Menu", Mock)
    host = Mock()
    host._podcast_history.episodes = []
    host._clip_store.clips = []
    CastEpisodeMenuMixin._build_episode_menu(host, Mock())
    handlers = {call.kwargs["id"]: call.args[1] for call in host.frame.Bind.call_args_list}
    rows = {
        call.args[3].split("\t")[0].replace("&", ""): call.args[2]
        for call in host._area_row.call_args_list
        if isinstance(call.args[3], str)  # the rest are labelled by _menu_label
    }
    for label, action in (
        ("Chapter List...", host.open_podcast_chapter_list),
        ("Make Clip...", host.podcast_make_clip),
        ("Clips...", host.open_podcast_clips),
    ):
        handlers[rows[label]](None)
        action.assert_called_once_with()
        for stem in ("tutorials", "userguide", "release-notes-2.0", "CHANGELOG"):
            assert label.rstrip(".") in _text(stem)


def test_chapter_menu_marks_toggle_and_clear_as_described(monkeypatch):
    wx = pytest.importorskip("wx")
    from quill.core.podcasts.chapter_skip import ChapterSkipState
    from quill.ui.podcasts.chapter_list_window import ChapterListWindow

    class Menu:
        def __init__(self):
            self.items = {}

        def Append(self, _id, label):
            return SimpleNamespace(label=label.replace("&", ""), Enable=Mock())

        def Bind(self, _event, command, item):
            self.items[item.label] = command

        def AppendSubMenu(self, child, label):
            self.items[label.replace("&", "")] = child.items

    monkeypatch.setattr(wx, "Menu", Menu)
    state = ChapterSkipState()
    state.retarget("show", "first")
    window = object.__new__(ChapterListWindow)
    announcements = []
    window._source = SimpleNamespace(
        skip_state=state, announce=announcements.append, ai_on=lambda: False
    )
    window.selected_rows = lambda: [SimpleNamespace(index=1, title="Intro")]
    skip = window.build_menu().items["Skip"]
    skip["Skip While Playing"](None)
    assert state.skipped == {1}
    skip["Skip While Playing"](None)
    assert not state.skipped
    skip["Skip While Playing"](None)
    skip["Stop Skipping Any"](None)
    assert not state.skipped
    assert announcements == [
        "Skipping Intro",
        "No longer skipping Intro",
        "Skipping Intro",
        "No chapters are being skipped",
    ]
    skip["Skip While Playing"](None)
    state.retarget("show", "second")
    assert not state.skipped
    for stem in ("userguide", "tutorials", "release-notes-2.0", "CHANGELOG"):
        assert "Skip While Playing" in _text(stem)
        assert "Stop Skipping Any" in _text(stem)


def test_now_playing_uses_c_outside_text_when_enabled():
    pytest.importorskip("wx")
    from quill.ui.podcasts.now_playing_window import NowPlayingWindow
    from quill.ui.podcasts.player_controller import PodcastPlayerState
    from quill.ui.podcasts.winamp_mixin import CastWinampKeysMixin

    host = CastWinampKeysMixin()
    controller = Mock()
    controller.state.state = PodcastPlayerState.PLAYING
    controller.toggle_play_pause.side_effect = lambda: setattr(
        controller.state, "state", PodcastPlayerState.PAUSED
    )
    host._winamp_controller = lambda: controller
    host._announce = Mock()
    window = SimpleNamespace(_host=host)
    event = Mock()
    event.GetKeyCode.return_value = event.GetUnicodeKey.return_value = ord("C")
    event.ControlDown.return_value = event.ShiftDown.return_value = event.AltDown.return_value = (
        False
    )
    for text, enabled in ((True, True), (False, False), (False, True)):
        host._winamp_keys_enabled = Mock(return_value=enabled)
        host._winamp_focus_is_text_entry = Mock(return_value=text)
        NowPlayingWindow._on_player_key(window, event)
    assert event.Skip.call_count == 2
    controller.toggle_play_pause.assert_called_once_with()
    host._announce.assert_called_once_with("Paused")


@pytest.mark.parametrize(
    "stem", ["CHANGELOG", "tutorials", "userguide", "release-notes-2.0", "prd"]
)
def test_bundled_cast_books_contain_current_chapter_instructions(stem):
    from xml.etree import ElementTree
    from zipfile import ZipFile

    html = (DOCS / f"{stem}.html").read_text(encoding="utf-8")
    assert 'lang="en"' in html and "<main" in html
    with ZipFile(DOCS / f"{stem}.epub") as epub:
        assert epub.read("mimetype") == b"application/epub+zip"
        pages = [
            ElementTree.fromstring(epub.read(name))
            for name in epub.namelist()
            if name.endswith(".xhtml")
        ]
        book = " ".join(text for page in pages for text in page.itertext())
    for phrase in ("Skip While Playing", "Stop Skipping Any"):
        assert phrase in " ".join(html.split())
        assert phrase in " ".join(book.split())


def test_new_install_uses_episode_menu_for_now_playing():
    for book in ("userguide", "release-notes-2.0", "tutorials"):
        text = _text(book)
        assert "Window > Now Playing" not in text
        assert "Episode > Now Playing" in text
