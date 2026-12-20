"""Spell Check Word with no suggestions must not default to teaching a dictionary.

#4690 row 35: the first (default) row was "Add to Dictionary", so Enter on a
word with nothing to suggest stored it permanently.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui import main_frame_spellcheck as sc


class _Dialog:
    last_choices: list[str] = []
    pick: str = ""

    def __init__(self, parent, message, caption, choices):  # noqa: ANN001
        type(self).last_choices = list(choices)
        self._sel = 0

    def __enter__(self):
        return self

    def __exit__(self, *a):  # noqa: ANN002
        return False

    def SetSelection(self, i: int) -> None:
        self._sel = i

    def GetStringSelection(self) -> str:
        return type(self).last_choices[self._sel]


def _frame(monkeypatch: pytest.MonkeyPatch, suggestions: list[str]):
    monkeypatch.setattr(sc, "suggest_words", lambda word, dictionary: suggestions)
    monkeypatch.setattr(sc, "is_known_word", lambda word, dictionary: False)
    status: list[str] = []
    added: list[tuple[str, int]] = []
    wx = SimpleNamespace(SingleChoiceDialog=_Dialog, ID_OK=5100, ID_CANCEL=5101)
    editor = SimpleNamespace(
        GetValue=lambda: "zzzq",
        GetInsertionPoint=lambda: 2,
        GetSelection=lambda: (0, 0),
    )
    frame = SimpleNamespace(
        _wx=wx,
        editor=editor,
        document=SimpleNamespace(path=None),
        frame=object(),
        _spell_dictionary=lambda: object(),
        _show_modal_dialog=lambda dialog, title: wx.ID_OK,
        _set_status=status.append,
        _add_word_to_dictionary_scope=lambda w, i: added.append((w, i)),
    )
    monkeypatch.setattr(
        sc, "misspelling_at_position", lambda *a, **k: sc.Misspelling(word="zzzq", start=0, end=4)
    )
    return frame, status, added


def test_default_row_without_suggestions_adds_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    frame, status, added = _frame(monkeypatch, [])
    sc.SpellcheckCommandsMixin.spell_check_word_at_cursor(frame)
    assert _Dialog.last_choices[0] == "No suggestions (leave unchanged)"
    assert added == []
    assert status == ['"zzzq" left unchanged']
    assert "Add to Dictionary" in _Dialog.last_choices


def test_suggestions_still_lead_when_present(monkeypatch: pytest.MonkeyPatch) -> None:
    frame, _status, _added = _frame(monkeypatch, ["zzz"])
    frame.editor.Replace = lambda *a: None
    frame.editor.GetValue = lambda: "zzz"
    frame.document.set_text = lambda t: None
    sc.SpellcheckCommandsMixin.spell_check_word_at_cursor(frame)
    assert _Dialog.last_choices[0] == "zzz"
