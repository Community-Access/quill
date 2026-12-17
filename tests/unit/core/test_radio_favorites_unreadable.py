"""#3396: an unreadable favorites file is never overwritten by an empty store."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.radio.favorites import RadioFavoritesStore, load_favorites, save_favorites
from quill.core.radio.models import RadioStation

_STATION_A = RadioStation(name="A", stream_url="https://a.example.com", station_uuid="uuid-a")
_STATION_B = RadioStation(name="B", stream_url="https://b.example.com", station_uuid="uuid-b")


def _saved_names(data_dir: Path) -> list[str]:
    raw = json.loads((data_dir / "radio_favorites.json").read_text(encoding="utf-8"))
    return [entry["station"]["name"] for entry in raw["favorites"]]


def test_a_locked_file_at_launch_is_merged_not_wiped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = RadioFavoritesStore()
    store.add(_STATION_A)
    save_favorites(tmp_path, store)

    real_read_text = Path.read_text

    def locked(self: Path, *args: object, **kwargs: object) -> str:
        if self.name == "radio_favorites.json":
            raise PermissionError("locked by a sync client")
        return real_read_text(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", locked)
    loaded = load_favorites(tmp_path)
    monkeypatch.undo()
    assert loaded.read_failed and not loaded.favorites

    loaded.add(_STATION_B)
    save_favorites(tmp_path, loaded)
    assert _saved_names(tmp_path) == ["A", "B"]
    assert not loaded.read_failed
    assert [f.station.name for f in loaded.favorites] == ["A", "B"]


def test_a_file_still_locked_at_save_is_left_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = RadioFavoritesStore()
    store.add(_STATION_A)
    save_favorites(tmp_path, store)
    before = (tmp_path / "radio_favorites.json").read_bytes()

    broken = RadioFavoritesStore(read_failed=True)
    broken.add(_STATION_B)

    def locked(self: Path) -> bytes:
        raise PermissionError("still locked")

    monkeypatch.setattr(Path, "read_bytes", locked)
    save_favorites(tmp_path, broken)
    monkeypatch.undo()
    assert (tmp_path / "radio_favorites.json").read_bytes() == before
    assert broken.read_failed


def test_a_damaged_file_is_set_aside_before_the_save(tmp_path: Path) -> None:
    (tmp_path / "radio_favorites.json").write_text("{not json", encoding="utf-8")
    loaded = load_favorites(tmp_path)
    assert loaded.read_failed
    loaded.add(_STATION_A)
    save_favorites(tmp_path, loaded)
    kept = list(tmp_path.glob("radio_favorites.unreadable-*.json"))
    assert len(kept) == 1 and kept[0].read_text(encoding="utf-8") == "{not json"
    assert _saved_names(tmp_path) == ["A"]


def test_non_finite_numbers_skip_the_field_not_the_load(tmp_path: Path) -> None:
    payload = {
        "favorites": [
            {
                "station": _STATION_A.to_dict(),
                "volume_percent": float("nan"),
                "optilab_auto_adapt": "inf",
                "optilab_input_db": "-inf",
            }
        ]
    }
    (tmp_path / "radio_favorites.json").write_text(json.dumps(payload), encoding="utf-8")
    loaded = load_favorites(tmp_path)
    assert not loaded.read_failed
    [favorite] = loaded.favorites
    assert favorite.volume_percent == -1
    assert favorite.optilab_auto_adapt == 0
    assert favorite.optilab_input_db == 0.0
