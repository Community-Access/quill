"""Exercise Radio's actual sync command with synthetic folders and no network."""

from types import SimpleNamespace

import pytest

from quill.core.radio.favorites import FavoriteStation, RadioFavoritesStore, save_favorites
from quill.core.radio.models import RadioStation

wx = pytest.importorskip("wx")
from quill.ui.radio import library_sync_command as command  # noqa: E402


class _Tasks:
    def submit(self, _name, work, *, on_success, on_failure, **_kwargs):
        try:
            result = work()
        except Exception as error:
            on_failure("task", error)
        else:
            on_success("task", result)


class _Choice:
    def __init__(self, *_args, **_kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def GetSelection(self):
        return 0


@pytest.mark.parametrize("guarded", (False, True))
def test_manual_radio_entry_requires_review_before_writing(tmp_path, monkeypatch, guarded):
    local, shared = tmp_path / "local", tmp_path / "shared"
    local.mkdir()
    shared.mkdir()
    station = RadioStation("Station", "https://radio.example.org/live")
    if guarded:
        from quill.core.radio.guarded_favorites import from_row

        station.playlist_source_url = "https://publisher.example.org/playlist.m3u"
        station = from_row(station)
        assert station is not None
    favorites = RadioFavoritesStore([FavoriteStation(station)])
    save_favorites(local, favorites)
    messages = []
    reviewed = []

    class Folder(_Choice):
        def GetPath(self):
            return str(shared)

    class Choice(_Choice):
        def GetSelection(self):
            return next(
                i
                for i, (name, _) in enumerate(command._CATEGORIES)
                if name == ("guarded_stations" if guarded else "stations")
            )

    monkeypatch.setattr(wx, "SingleChoiceDialog", Choice)
    monkeypatch.setattr(wx, "DirDialog", Folder)
    monkeypatch.setattr(command.modal_stack, "parent_window", lambda _host: None)
    monkeypatch.setattr(command, "show_modal_dialog", lambda *_args: wx.ID_OK)
    monkeypatch.setattr(command, "app_data_dir", lambda: local)
    monkeypatch.setattr(command, "open_family_apps", lambda **_kw: [])

    def approve(_host, review):
        reviewed.append(review.plan.changes)
        assert not list(shared.iterdir())
        return True

    host = SimpleNamespace(
        _radio_favorites=favorites,
        _task_manager=_Tasks(),
        _announce=messages.append,
        _reload_favorites_tree=lambda: None,
    )
    monkeypatch.setattr(command, "_review", lambda *_args: False)
    command.sync_radio_library(host)
    assert messages[-1].startswith("Public library sync cancelled")
    assert not list(shared.iterdir())
    monkeypatch.setattr(command, "_review", approve)
    command.sync_radio_library(host)
    assert reviewed and "Share Station" in reviewed[0][0]
    if guarded:
        assert "found on https://publisher.example.org/playlist.m3u" in reviewed[0][0]
    assert messages[-1] == "Public Radio library synced."
    assert list((shared / "QUILL Radio Library").glob("*.json"))


def test_safe_mode_does_not_open_or_read_folder(monkeypatch):
    messages = []
    host = SimpleNamespace(_safe_mode=True, _announce=messages.append)
    monkeypatch.setattr(command, "open_family_apps", lambda **_kw: pytest.fail("Do not probe apps"))
    command.sync_radio_library(host)
    assert messages == ["Public library sync is unavailable in Safe Mode."]


def test_host_closing_while_preview_pending_does_not_open_review(tmp_path, monkeypatch):
    local, shared = tmp_path / "local", tmp_path / "shared"
    local.mkdir()
    shared.mkdir()
    favorites = RadioFavoritesStore([
        FavoriteStation(RadioStation("Station", "https://radio.example.org/live"))
    ])
    save_favorites(local, favorites)
    pending = []

    class Tasks:
        def submit(self, _name, work, *, on_success, on_failure, **_kwargs):
            pending.append((work, on_success))

    class Folder(_Choice):
        def GetPath(self):
            return str(shared)

    monkeypatch.setattr(wx, "SingleChoiceDialog", _Choice)
    monkeypatch.setattr(wx, "DirDialog", Folder)
    monkeypatch.setattr(command.modal_stack, "parent_window", lambda _host: None)
    monkeypatch.setattr(command, "show_modal_dialog", lambda *_args: wx.ID_OK)
    monkeypatch.setattr(command, "app_data_dir", lambda: local)
    monkeypatch.setattr(command, "open_family_apps", lambda **_kw: [])
    monkeypatch.setattr(
        command, "_review", lambda *_args: pytest.fail("Closing host must not review")
    )
    host = SimpleNamespace(
        _radio_favorites=favorites,
        _task_manager=Tasks(),
        _announce=lambda *_: None,
        _closing_in_progress=False,
    )
    command.sync_radio_library(host)
    work, success = pending.pop()
    host._closing_in_progress = True
    success("preview", work())
    assert not host._radio_library_sync_busy
    assert not list(shared.iterdir())
