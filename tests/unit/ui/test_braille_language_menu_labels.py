"""Braille More Languages menu: literal names, one access key each (#4690 row 19)."""

from __future__ import annotations

import itertools
from types import SimpleNamespace

import pytest

from quill.core.menu_text import literal_keyed_labels
from quill.ui.main_frame_braille import BrailleCommandsMixin


class _Menu:
    def __init__(self) -> None:
        self.rows: list[tuple[str, object]] = []

    def Append(self, _id, label):  # noqa: ANN001, N802
        self.rows.append((label, None))

    def __getattr__(self, _name):  # noqa: ANN001
        return lambda *a, **k: None

    def AppendSubMenu(self, sub, label):  # noqa: ANN001, N802
        self.rows.append((label, sub))


def test_literal_keyed_labels() -> None:
    assert literal_keyed_labels(["French", "Finnish", "R&D Code"]) == [
        "&French",
        "F&innish",
        "&R&&D Code",
    ]


def test_symbol_first_name_gets_no_key() -> None:
    assert literal_keyed_labels(["&&x"]) == ["&&&&x"]


def test_menu_built_from_profiles(monkeypatch: pytest.MonkeyPatch) -> None:
    profiles = [
        {
            "id": "a",
            "name": "Fran&cais",
            "language": "French",
            "category": "Other languages",
            "language_code": "xx",
        },
        {
            "id": "b",
            "name": "Finnish",
            "language": "Finnish",
            "category": "Other languages",
            "language_code": "xx",
        },
        {
            "id": "c",
            "name": "Welsh A",
            "language": "Welsh",
            "category": "Other languages",
            "language_code": "xx",
        },
        {
            "id": "d",
            "name": "Welsh B",
            "language": "Welsh",
            "category": "Other languages",
            "language_code": "xx",
        },
    ]
    monkeypatch.setattr("quill.core.braille_pack.get_brf_profiles", lambda: profiles)
    ids = itertools.count(1)
    wx = SimpleNamespace(Menu=_Menu, NewIdRef=lambda: next(ids))
    translation = _Menu()
    frame = SimpleNamespace(
        _wx=wx,
        _menu_label=lambda label, _cid: label,
    )
    # Only the "More Languages" part is under test: build it through the real method.
    frame_menu = BrailleCommandsMixin._build_translation_menu(frame)
    more = next(sub for label, sub in frame_menu.rows if "More Languages" in label)
    labels = [label for label, _sub in more.rows]
    # "Fran&cais" shows its ampersand (&&) and takes C, because F is Finnish's.
    assert "Fran&&&cais" in labels
    letters = [lab[lab.index("&") + 1] for lab in labels if "&" in lab.replace("&&", "")]
    assert len(letters) == len(set(letters))
    assert translation.rows == []
