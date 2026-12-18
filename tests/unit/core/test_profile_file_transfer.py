"""Profile and extraction JSON file-transfer failure coverage (#4533)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.reported_save import save_reported
from quill.core.storage import StoreUnreadableError, read_json_strict, write_json_atomic


@pytest.mark.parametrize("text", ["{", '{"schema_version":'])
def test_malformed_profile_json_is_reported_without_a_crash(
    tmp_path: Path,
    text: str,
) -> None:
    source = tmp_path / "profile.json"
    source.write_text(text, encoding="utf-8")

    with pytest.raises(StoreUnreadableError) as caught:
        read_json_strict(source, None)

    assert caught.value.damaged is True


def test_unreadable_profile_json_is_reported_without_a_reset(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "profile.json"
    source.write_text("{}", encoding="utf-8")
    real_read_text = Path.read_text

    def denied(self: Path, *args: object, **kwargs: object) -> str:
        if self == source:
            raise PermissionError(13, "file is locked")
        return real_read_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", denied)

    with pytest.raises(StoreUnreadableError) as caught:
        read_json_strict(source, None)

    assert caught.value.damaged is False
    assert "could not be read" in str(caught.value)


def test_failed_atomic_export_preserves_the_previous_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = tmp_path / "profile.json"
    target.write_text('{"old": true}\n', encoding="utf-8")

    def rejected(*args: object, **kwargs: object) -> None:
        raise PermissionError(13, "destination is locked")

    monkeypatch.setattr("quill.core.storage._atomic_replace", rejected)

    assert not save_reported(
        "QUILL feature profile",
        target,
        lambda: write_json_atomic(target, {"new": True}),
    )
    assert json.loads(target.read_text(encoding="utf-8")) == {"old": True}
