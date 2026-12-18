"""read_json_strict / update_json_atomic: a failed read never becomes an empty store (#2799)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.storage import (
    StoreUnreadableError,
    read_json_or_default,
    read_json_strict,
    update_json_atomic,
)


def test_missing_file_is_the_default(tmp_path: Path) -> None:
    assert read_json_strict(tmp_path / "a.json", {"x": 1}) == {"x": 1}


def test_a_good_file_reads(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    path.write_text(json.dumps({"k": 2}), encoding="utf-8")
    assert read_json_strict(path, {}) == {"k": 2}


def test_read_json_or_default_is_explicitly_lenient(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    path.write_bytes(b"{truncated")
    assert read_json_or_default(path, {"fallback": True}) == {"fallback": True}


def test_strict_read_rejects_a_wrong_top_level_shape(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    path.write_text("[]", encoding="utf-8")
    assert read_json_strict(path, {}) == []
    with pytest.raises(StoreUnreadableError) as caught:
        read_json_strict(path, {}, expected_type=dict)
    assert caught.value.damaged
    assert path.read_text(encoding="utf-8") == "[]"


def test_strict_read_accepts_an_explicit_expected_shape(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    path.write_text("42", encoding="utf-8")
    assert read_json_strict(path, None, expected_type=int) == 42


@pytest.mark.parametrize("raw", [b"{not json", b"", b"\xff\xfe\x00bad"])
def test_a_damaged_file_raises_and_is_flagged_damaged(tmp_path: Path, raw: bytes) -> None:
    path = tmp_path / "a.json"
    path.write_bytes(raw)
    with pytest.raises(StoreUnreadableError) as caught:
        read_json_strict(path, {})
    assert caught.value.damaged
    assert path.read_bytes() == raw  # untouched


def test_a_locked_file_raises_and_is_not_flagged_damaged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "a.json"
    path.write_text("{}", encoding="utf-8")
    real = Path.read_text

    def locked(self: Path, *args: object, **kwargs: object) -> str:
        if self == path:
            raise PermissionError(13, "sharing violation")
        return real(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", locked)
    with pytest.raises(StoreUnreadableError) as caught:
        read_json_strict(path, {})
    assert not caught.value.damaged


def test_update_json_atomic_refuses_to_overwrite_an_unreadable_store(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    path.write_bytes(b"{truncated")
    with pytest.raises(StoreUnreadableError):
        update_json_atomic(path, {}, lambda data: {**data, "new": 1})
    assert path.read_bytes() == b"{truncated"


def test_update_json_atomic_creates_and_updates(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    update_json_atomic(path, {}, lambda data: {**data, "a": 1})
    update_json_atomic(path, {}, lambda data: {**data, "b": 2})
    assert json.loads(path.read_text(encoding="utf-8")) == {"a": 1, "b": 2}


def test_quarantine_keeps_the_damaged_bytes(tmp_path: Path) -> None:
    from quill.core.storage import quarantine_damaged

    path = tmp_path / "a.json"
    path.write_bytes(b"junk")
    kept = quarantine_damaged(path)
    assert kept is not None and kept.read_bytes() == b"junk"
    assert kept.name.startswith("a.json.bad-")
    assert not path.exists()
    path.write_bytes(b"more junk")
    second = quarantine_damaged(path)
    assert second is not None and second != kept
