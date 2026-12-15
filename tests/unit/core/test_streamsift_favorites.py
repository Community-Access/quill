"""StreamSift shared snapshots preserve membership through the import command."""

import json
from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

import pytest

from quill.core.radio.favorites import RadioFavoritesStore
from quill.core.radio.models import RadioStation
from quill.core.radio.playlist_import import PlaylistFormatError, import_streamsift_shared_folder

URL = "https://example.org/stream"


def snapshot(folder, parents=(), groups=()):
    identifier = uuid4()
    path = folder / f"{identifier.hex}.json"
    path.write_text(
        json.dumps({
            "Version": 1,
            "Id": str(identifier),
            "Parents": [str(p) for p in parents],
            "Groups": [
                {
                    "Key": group,
                    "Stations": [
                        {"Name": name, "Url": url, "FoundOn": url, "Format": "mp3", "IsHls": False}
                        for name, url in stations
                    ],
                }
                for group, stations in groups
            ],
        }),
        encoding="utf-8",
    )
    return identifier, path


def test_latest_shared_snapshot_preserves_groups_without_overwriting(tmp_path):
    folder = tmp_path / "StreamSift Shared Favourites"
    folder.mkdir()
    parent, _ = snapshot(folder, groups=[("Old", [("old", URL)])])
    _, path = snapshot(
        folder,
        [parent],
        [
            ("News", [("incoming", URL)]),
            ("Favorites", [("my copy", URL)]),
            ("", [("Home", "https://example.org/home")]),
        ],
    )
    original = path.read_bytes()
    store = RadioFavoritesStore()
    store.add(RadioStation("Keep this name", URL, station_uuid="existing"), folder="News")
    assert import_streamsift_shared_folder(tmp_path, store) == 2
    assert import_streamsift_shared_folder(folder, store) == 0
    assert [(item.folder, item.station.name) for item in store.favorites] == [
        ("News", "Keep this name"),
        ("Favorites", "my copy"),
        ("", "Home"),
    ]
    assert path.read_bytes() == original


@pytest.mark.parametrize("conflict", [True, False])
def test_ambiguous_or_incomplete_history_leaves_quill_unchanged(tmp_path, conflict):
    folder = tmp_path / "StreamSift Shared Favourites"
    folder.mkdir()
    if conflict:
        snapshot(folder)
        snapshot(folder)
    else:
        snapshot(folder, [uuid4()])
    store = RadioFavoritesStore()
    with pytest.raises(PlaylistFormatError, match="Finish syncing"):
        import_streamsift_shared_folder(folder, store)
    assert not store.favorites


def test_import_stations_command_selects_streamsift_revision(tmp_path):
    pytest.importorskip("wx")
    from quill.apps.radio import RadioAppFrame

    folder = tmp_path / "StreamSift Shared Favourites"
    folder.mkdir()
    _, source = snapshot(folder, groups=[("Local", [("station", URL)])])
    said, saved = [], []
    host = SimpleNamespace(
        frame=None,
        _wx=SimpleNamespace(
            FileDialog=lambda *_args, **_kwargs: nullcontext(
                SimpleNamespace(ShowModal=lambda: 1, GetPath=lambda: str(source))
            ),
            ID_OK=1,
            FD_OPEN=2,
            FD_FILE_MUST_EXIST=4,
        ),
        _radio_favorites=RadioFavoritesStore(),
        _announce=said.append,
        _save_radio_favorites=lambda: saved.append("saved"),
        _reload_favorites_tree=lambda: saved.append("reloaded"),
    )
    RadioAppFrame.import_stations_from_playlist(host)
    RadioAppFrame.import_stations_from_playlist(host)
    assert saved == ["saved", "reloaded"]
    assert said == [
        "Added 1 StreamSift favorites, keeping named groups.",
        "No new StreamSift favorites to import.",
    ]
    assert host._radio_favorites.favorites[0].folder == "Local"
