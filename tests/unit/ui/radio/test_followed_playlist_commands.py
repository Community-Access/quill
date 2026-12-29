"""Exercise the actual native Radio follow/open command boundary with fakes."""

from types import SimpleNamespace

import pytest

from quill.core.radio import followed_playlists as lists
from quill.core.radio.favorites import RadioFavoritesStore
from quill.core.radio.models import RadioStation
from quill.ui.radio import followed_playlist_commands as commands


class _TaskManager:
    def __init__(self):
        self.task = None

    def submit(self, _name, work, *, on_success, on_failure):
        self.task = (work, on_success, on_failure)


class _Dialog:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def ShowModal(self):
        return 1

    def GetValue(self):
        return self.value


def _host(values=()):
    text = iter(values)
    messages = []
    host = SimpleNamespace(
        frame=None,
        _radio_favorites=RadioFavoritesStore(),
        _safe_mode=False,
        _announce=messages.append,
        _task_manager=_TaskManager(),
        _save_radio_favorites=lambda: None,
        _reload_favorites_tree=lambda: None,
        _wx=SimpleNamespace(
            ID_OK=1,
            TextEntryDialog=lambda *_a, **_k: _Dialog(next(text)),
            CallAfter=lambda callback, *args: callback(*args),
        ),
    )
    return host, messages


def test_follow_adds_one_place_only_after_success(monkeypatch):
    monkeypatch.setattr(commands.life, "alive", lambda host: True)
    monkeypatch.setattr(commands.life, "modal", lambda host, dlg, title: dlg.ShowModal())
    url = "https://source.example.org/list.m3u"
    host, messages = _host([url, "News"])
    commands.follow(host)
    assert not host._radio_favorites.favorites
    _work, success, _failure = host._task_manager.task
    snapshot = lists.Snapshot(
        (RadioStation("Station", "https://radio.example.org/live"),),
        "2026-12-29T00:00:00+00:00",
        "Refreshed",
    )
    success("operation", snapshot)
    favorite = host._radio_favorites.favorites[0]
    assert lists.source_url(favorite.station) == url
    assert not favorite.station.stream_url
    assert any("Following News" in message for message in messages)


def test_late_open_does_not_reopen_a_removed_favorite(monkeypatch):
    monkeypatch.setattr(commands.life, "alive", lambda host: True)
    host, _messages = _host()
    host._radio_favorites.add(lists.favorite("https://source.example.org/list.m3u", "News"))
    favorite = host._radio_favorites.favorites[0]
    assert commands.open_if_followed(host, favorite)
    host._radio_favorites.remove(favorite.key)
    monkeypatch.setattr(commands, "_show", lambda *_a: (_ for _ in ()).throw(AssertionError()))
    _work, success, _failure = host._task_manager.task
    success("operation", lists.Snapshot((), "", ""))


@pytest.mark.parametrize(
    "address", ["https://radio.example.org/live", "https://radio.example.org/live/index.m3u8"]
)
def test_selected_row_reaches_guarded_controller_only_after_explicit_play(monkeypatch, address):
    monkeypatch.setattr(commands.life, "alive", lambda host: True)
    monkeypatch.setattr(commands.life, "modal", lambda host, dlg, title: 1)
    host, _messages = _host()
    source = "https://source.example.org/list.m3u"
    host._radio_favorites.add(lists.favorite(source, "News"))
    favorite = host._radio_favorites.favorites[0]
    row = lists.parse_stations(f"#EXTM3U\n#EXTINF:-1,News\n{address}", source)[0]
    calls = []

    class Choice(_Dialog):
        def GetSelection(self):
            return 0

    host._wx.SingleChoiceDialog = lambda *_args: Choice(None)
    host._radio_controller = SimpleNamespace(play_station=calls.append)
    assert commands.open_if_followed(host, favorite)
    assert not calls
    _work, success, _failure = host._task_manager.task
    success("operation", lists.Snapshot((row,), "", "Refreshed"))
    assert calls == [row]
    assert row.playlist_source_url == source


def test_save_from_playlist_and_open_through_guarded_favorite(monkeypatch):
    from quill.core.radio import guarded_favorites

    monkeypatch.setattr(commands.life, "alive", lambda host: True)
    monkeypatch.setattr(commands.life, "modal", lambda host, dlg, title: 1)
    host, messages = _host()
    source = "https://source.example.org/list.m3u"
    host._radio_favorites.add(lists.favorite(source, "News"))
    favorite = host._radio_favorites.favorites[0]
    row = lists.parse_stations("#EXTM3U\n#EXTINF:-1,News\nhttps://radio.example.org/live", source)[
        0
    ]
    calls = []
    selections = iter([0, 1])

    class Choice(_Dialog):
        def GetSelection(self):
            return next(selections)

    host._wx.SingleChoiceDialog = lambda *_args: Choice(None)
    host._radio_controller = SimpleNamespace(play_station=calls.append)
    assert commands.open_if_followed(host, favorite)
    _work, success, _failure = host._task_manager.task
    success("operation", lists.Snapshot((row,), "", "Refreshed"))
    saved = host._radio_favorites.favorites[1]
    assert not calls
    assert guarded_favorites.addresses(saved.station) == (source, row.stream_url)
    assert not saved.station.stream_url
    assert commands.open_if_followed(host, saved)
    assert len(calls) == 1
    assert calls[0].playlist_source_url == source
    assert calls[0].stream_url == row.stream_url
    host._safe_mode = True
    assert commands.open_if_followed(host, saved)
    assert len(calls) == 1
    assert any("unavailable" in message for message in messages)


def test_actual_favorite_details_offers_add_playlist_if_not_already_followed(monkeypatch):
    from quill.core.radio import guarded_favorites
    from quill.ui.radio.favorites_details import show_station_information

    monkeypatch.setattr(commands.life, "alive", lambda host: True)
    monkeypatch.setattr(commands.life, "modal", lambda host, dlg, title: 1)
    host, _messages = _host()
    source = "https://source.example.org/list.m3u"
    row = RadioStation("News", "https://radio.example.org/live", playlist_source_url=source)
    assert guarded_favorites.save(host._radio_favorites, row)
    favorite = host._radio_favorites.favorites[0]
    calls = []

    class Choice(_Dialog):
        def GetSelection(self):
            return 1

    def choose(parent, message, title, choices):
        assert "Found on playlist" in message and source in message
        assert title == "Playlist Station Information"
        calls.append(tuple(choices))
        return Choice(None)

    host._wx.SingleChoiceDialog = choose
    monkeypatch.setattr(commands, "follow", lambda host, *, source: calls.append(source))
    show_station_information(host, favorite)
    assert calls == [("Close", "Add Playlist to Favorites"), source]
    assert host._radio_favorites.add(lists.favorite(source, "New list"))
    show_station_information(host, favorite)
    assert calls[-1] == ("Close (Playlist already in Favorites)",)
