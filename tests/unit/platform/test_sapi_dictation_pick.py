"""SAPI dictation picks the microphone the person saved, not a lookalike (#3444)."""

from __future__ import annotations

from quill.platform.windows.sapi_dictation import _pick


class _Token:
    def __init__(self, ident: str, name: str) -> None:
        self.Id = ident
        self._name = name

    def GetDescription(self) -> str:  # noqa: N802 - COM name
        return self._name


class _Tokens:
    def __init__(self, *tokens: _Token) -> None:
        self._tokens = tokens
        self.Count = len(tokens)

    def Item(self, index: int) -> _Token:  # noqa: N802 - COM name
        return self._tokens[index]


def test_a_generic_name_listed_first_does_not_beat_the_exact_one() -> None:
    generic = _Token("a", "Microphone")
    exact = _Token("b", "Microphone (Realtek Audio)")
    assert _pick(_Tokens(generic, exact), "Microphone (Realtek Audio)") is exact


def test_a_truncated_saved_name_still_finds_its_device() -> None:
    full = _Token("b", "Microphone (Realtek High Definition Audio)")
    other = _Token("a", "Headset (USB)")
    assert _pick(_Tokens(other, full), "Microphone (Realtek High Defi") is full


def test_an_ambiguous_short_prefix_picks_nothing() -> None:
    first = _Token("a", "Microphone (USB One)")
    second = _Token("b", "Microphone (USB Two)")
    assert _pick(_Tokens(first, second), "Microphone") is None
