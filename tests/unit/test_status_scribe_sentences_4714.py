"""Status Scribe counts the sentences that are there (#4714 row 47)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_EXTENSION = (
    Path(__file__).resolve().parents[2]
    / "quill"
    / "quillins_bundled"
    / "status-scribe"
    / "extension.py"
)


class _Api:
    def __init__(self, text: str, mode: str) -> None:
        self._text = text
        self._mode = mode
        self.status: list[str] = []

    def get_text(self) -> str:
        return self._text

    def get_setting(self, key: str, default: object) -> object:
        return {"count_mode": self._mode}.get(key, default)

    def set_status(self, text: str) -> None:
        self.status.append(text)

    def log(self, _message: str) -> None:
        pass


@pytest.fixture
def scribe():
    spec = importlib.util.spec_from_file_location("status_scribe_under_test", _EXTENSION)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("One. Two.", 2),
        ("One. Two", 2),
        ("Really?! Yes.", 2),
        ("One sentence only.", 1),
        ("Wait... what?\n", 2),
        ("No punctuation at all", 1),
        ("...", 0),
        ("   \n", 0),
        ("", 0),
    ],
)
def test_sentence_count(scribe, text: str, expected: int) -> None:
    api = _Api(text, "sentences")

    scribe._refresh_count(api)

    assert scribe._last_count == expected


def test_the_cell_shows_the_sentence_count(scribe) -> None:
    api = _Api("One. Two.", "sentences")

    scribe._refresh_count(api)

    assert scribe._count_text(api) == "Sents: 2"


def test_words_and_characters_are_unchanged(scribe) -> None:
    words = _Api("One. Two.", "words")
    scribe._refresh_count(words)
    assert scribe._last_count == 2

    chars = _Api("One. Two.", "chars")
    scribe._refresh_count(chars)
    assert scribe._last_count == 9
