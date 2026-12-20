"""Exercise the AI Library command with a real disposable library."""

import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.prompt_library import PromptLibrary
from quill.ui.ai_library_dialog import AILibraryDialog


def _import(lib, path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    result = []
    dialog = SimpleNamespace(
        _lib=lib,
        _ask_open=lambda *_: path,
        _error=result.append,
        reload=lambda: result.append("reload"),
        _set_status=result.append,
    )
    AILibraryDialog.prompt_import(dialog)
    return result


_FIRST = {"name": "A custom prompt", "text": "Write a poem"}
_NEXT = {"name": "Another prompt", "text": "Write a story"}


@pytest.mark.parametrize(
    "pack",
    [
        [],
        {"prompts": {}},
        {"prompts": [_FIRST, 2]},
        {"prompts": [_FIRST, {"name": "bad", "text": []}]},
    ],
)
def test_invalid_pack_never_commits_a_prefix(tmp_path, pack):
    path = tmp_path / "library.json"
    lib = PromptLibrary(path)
    lib.add("Existing", "Keep", "Custom")
    before = path.read_bytes()
    result = _import(lib, tmp_path / "pack.pqp", pack)
    assert len(result) == 1 and "prompt pack" in result[0].lower()
    assert path.read_bytes() == before
    assert lib.find_by_name(_FIRST["name"]) is None


def test_import_saves_once_and_respects_other_windows(tmp_path, monkeypatch):
    path = tmp_path / "library.json"
    lib = PromptLibrary(path)
    PromptLibrary(path).add("Existing", "Keep", "Custom")
    save = Mock(wraps=lib._save)
    monkeypatch.setattr(lib, "_save", save)
    pack = {"prompts": [_FIRST, _NEXT, _FIRST, {"name": "EXISTING", "text": "Other"}]}
    assert _import(lib, tmp_path / "pack.pqp", pack) == ["reload", "Imported 2 prompt(s)."]
    save.assert_called_once()
    reopened = PromptLibrary(path)
    assert reopened.find_by_name("Existing").text == "Keep"
    assert reopened.find_by_name(_NEXT["name"]).text == _NEXT["text"]


def test_save_failure_keeps_library(tmp_path, monkeypatch):
    path = tmp_path / "library.json"
    lib = PromptLibrary(path)
    lib.add("Existing", "Keep", "Custom")
    before = path.read_bytes()
    monkeypatch.setattr(lib, "_save", Mock(side_effect=OSError("disk full")))
    result = _import(lib, tmp_path / "pack.pqp", {"prompts": [_FIRST, _NEXT]})
    assert result == ["Import failed: disk full"]
    assert path.read_bytes() == before
    assert lib.find_by_name(_FIRST["name"]) is None
