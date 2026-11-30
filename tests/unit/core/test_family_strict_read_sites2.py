"""More stores converted to a strict read (#3438, #3586, #2799)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.radio.my_servers import ServerStore
from quill.core.storage import StoreUnreadableError
from quill.core.windows_dictation.correction_learning import add_learned_correction
from quill.core.windows_dictation.words_file import load_words_strict


def _lock(monkeypatch: pytest.MonkeyPatch, target: Path) -> None:
    real_open = Path.read_text

    def locked(self: Path, *args: object, **kwargs: object) -> str:
        if self == target:
            raise PermissionError(13, "sharing violation")
        return real_open(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", locked)


def test_my_words_is_not_overwritten_when_it_cannot_be_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "words.md"
    path.write_text("## Corrections\n\n- teh => the\n", encoding="utf-8")
    before = path.read_bytes()
    _lock(monkeypatch, path)
    with pytest.raises(StoreUnreadableError):
        load_words_strict(path)
    said = add_learned_correction(path, "recieve", "receive")
    monkeypatch.undo()
    assert "nothing was changed" in said
    assert path.read_bytes() == before


def test_a_missing_words_file_is_an_empty_list(tmp_path: Path) -> None:
    assert load_words_strict(tmp_path / "none.md").entries() == []


def test_my_servers_keeps_the_list_when_the_file_is_torn(tmp_path: Path) -> None:
    store = ServerStore(tmp_path)
    assert store.add("https://radio.example.org", "Radio") is not None
    path = tmp_path / "my_servers.json"
    files = [p for p in tmp_path.iterdir() if p.suffix == ".json"]
    assert files, "server list file was not written"
    path = files[0]
    path.write_bytes(path.read_bytes()[:-6])  # torn
    torn = path.read_bytes()
    assert store.add("https://other.example.org") is None
    store.remove("https://radio.example.org")
    assert path.read_bytes() == torn
