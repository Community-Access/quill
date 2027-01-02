"""File > Show and Hide Key...: the picker's loop, driven with stand-ins (no wx
window is shown). A refused key is said in one sentence and the box comes back
holding what was typed; a key Windows will not give leaves the old one."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui import show_hide_key_picker
from quill.ui.show_hide_key_picker import (
    choose_show_hide_key,
    run_show_hide_key_command,
    run_system_key_command,
)


class _Dialog:
    answers: list[tuple[int, str]] = []
    shown: list[str] = []

    def __init__(self, _parent, prompt, _caption, value) -> None:
        self.prompt = prompt
        self.value = value
        _Dialog.shown.append(value)

    def GetValue(self) -> str:
        return self.value

    def Destroy(self) -> None:
        pass


_WX = SimpleNamespace(ID_OK=5100, ID_CANCEL=5101, OK=4, ICON_WARNING=256)


@pytest.fixture(autouse=True)
def _stand_in_key_box(monkeypatch: pytest.MonkeyPatch) -> None:
    """The key box (prompt, box, Record Key) replaced by the stand-in above."""
    monkeypatch.setattr(
        show_hide_key_picker,
        "_key_dialog",
        lambda host, wx, prompt, caption, value: _Dialog(host.frame, prompt, caption, value),
    )


class _Host:
    def __init__(self, *, registers: bool = True) -> None:
        self.frame = object()
        self.boxes: list[str] = []
        self.said: list[str] = []
        self.registered: list[str] = []
        self._registers = registers
        self._show_hide_key = ""

    def _show_modal_dialog(self, dialog, _label) -> int:
        result, typed = _Dialog.answers.pop(0)
        dialog.value = typed
        return result

    def _show_message_box(self, text, *_args) -> int:
        self.boxes.append(text)
        return _WX.OK

    def _announce(self, text, **_kw) -> None:
        self.said.append(text)

    def _replace_tray_hotkey(self, chord: str) -> bool:
        if not self._registers:
            return False
        self.registered.append(chord)
        self._show_hide_key = chord
        return True


def _answers(*pairs: tuple[int, str]) -> None:
    _Dialog.answers = list(pairs)
    _Dialog.shown = []


def test_a_refused_key_is_said_and_the_box_comes_back_with_it() -> None:
    host = _Host()
    _answers((_WX.ID_OK, "Ctrl+Alt+Shift+R"), (_WX.ID_OK, "Ctrl+Alt+PageUp"))
    chosen = choose_show_hide_key(host, _WX, app_id="weather", current="")
    assert chosen == "Ctrl+Alt+PageUp"
    assert host.boxes == ["Ctrl+Alt+Shift+R is already Quill Radio's show and hide key."]
    assert _Dialog.shown == ["", "Ctrl+Alt+Shift+R"]


def test_cancel_changes_nothing() -> None:
    host = _Host()
    _answers((_WX.ID_CANCEL, "Ctrl+Alt+PageUp"))
    assert choose_show_hide_key(host, _WX, app_id="player", current="") is None
    assert host.boxes == []


def test_an_empty_box_means_no_key() -> None:
    host = _Host()
    host._show_hide_key = "Ctrl+Alt+Shift+Left"
    kept: list[str] = []
    _answers((_WX.ID_OK, ""))
    run_show_hide_key_command(host, _WX, app_id="converter", save=kept.append)
    assert kept == [""]
    assert host.registered == [""]
    assert host.said == ["Quill Converter has no show and hide key."]


def test_a_chosen_key_is_registered_kept_and_said() -> None:
    host = _Host()
    kept: list[str] = []
    _answers((_WX.ID_OK, "Ctrl+Alt+F4"))
    run_show_hide_key_command(host, _WX, app_id="inkwell", save=kept.append)
    assert kept == ["Ctrl+Alt+F4"]
    assert host.said == ["Ctrl+Alt+F4 now shows and hides Quill Inkwell."]


def test_a_key_windows_will_not_give_is_not_kept() -> None:
    host = _Host(registers=False)
    kept: list[str] = []
    _answers((_WX.ID_OK, "Ctrl+Alt+F4"))
    run_show_hide_key_command(host, _WX, app_id="weather", save=kept.append)
    assert kept == []
    assert host.said == [
        "Another program already uses Ctrl+Alt+F4, so Quill Weather kept its old key."
    ]


class _Keys:
    """Inkwell's Quick Insert key, kept and registered by stand-ins."""

    def __init__(self, *, registers: bool = True) -> None:
        self.kept: list[str] = []
        self.registered: list[str] = []
        self._registers = registers

    def replace(self, chord: str) -> bool:
        if self._registers:
            self.registered.append(chord)
        return self._registers


def _quick_insert(host: _Host, keys: _Keys, current: str = "", own=None) -> None:
    run_system_key_command(
        host,
        _WX,
        app_id="inkwell",
        current=current,
        caption="Quick Insert Key",
        purpose="opens Quill Inkwell's Quick Insert",
        name="Quick Insert",
        replace=keys.replace,
        save=keys.kept.append,
        own=own,
    )


def test_inkwells_quick_insert_key_is_chosen_through_the_same_picker() -> None:
    host, keys = _Host(), _Keys()
    _answers((_WX.ID_OK, "ctrl+alt+pageup"))
    _quick_insert(host, keys)
    assert keys.kept == keys.registered == ["Ctrl+Alt+PageUp"]
    assert host.said == ["Ctrl+Alt+PageUp now opens Quill Inkwell's Quick Insert."]


def test_inkwells_old_key_is_refused_with_whose_it_is() -> None:
    host, keys = _Host(), _Keys()
    _answers((_WX.ID_OK, "Ctrl+Alt+Shift+X"), (_WX.ID_CANCEL, ""))
    _quick_insert(host, keys)
    assert len(host.boxes) == 1
    assert host.boxes[0].startswith("Ctrl+Alt+Shift+X is already a shortcut in ")
    assert keys.kept == []


def test_a_key_inkwell_already_uses_for_something_else_is_refused() -> None:
    host, keys = _Host(), _Keys()
    _answers((_WX.ID_OK, "Ctrl+Alt+PageDown"), (_WX.ID_OK, ""))
    _quick_insert(
        host, keys, current="Alt+Shift+PageUp", own={"Expand Word key": "Ctrl+Alt+PageDown"}
    )
    assert host.boxes == ["Ctrl+Alt+PageDown is already Quill Inkwell's Expand Word key."]
    assert keys.kept == [""]
    assert host.said == ["Quick Insert has no key."]


def test_a_quick_insert_key_without_ctrl_or_alt_is_refused() -> None:
    host, keys = _Host(), _Keys()
    _answers((_WX.ID_OK, "Shift+F9"), (_WX.ID_CANCEL, ""))
    _quick_insert(host, keys)
    assert host.boxes and "has no Ctrl or Alt" in host.boxes[0]


def test_a_quick_insert_key_windows_will_not_give_is_not_kept() -> None:
    host, keys = _Host(), _Keys(registers=False)
    _answers((_WX.ID_OK, "Ctrl+Alt+PageUp"))
    _quick_insert(host, keys)
    assert keys.kept == []
    assert host.said == [
        "Another program already uses Ctrl+Alt+PageUp, so Quick Insert kept its old key."
    ]


def test_the_quick_insert_prompt_says_what_the_key_does() -> None:
    from quill.ui.show_hide_key_picker import _prompt

    said = _prompt("inkwell", "", "opens Quill Inkwell's Quick Insert")
    assert said.startswith("Type the key that opens Quill Inkwell's Quick Insert from any program")


def test_the_prompt_says_what_the_key_is_now_and_offers_a_free_one() -> None:
    from quill.ui.show_hide_key_picker import _prompt

    said = _prompt("weather", "")
    assert "for example Ctrl+Alt+F4" in said
    assert "Leave the box empty for no key." in said
    assert "It has no key now." in said
    assert "It is Ctrl+Alt+Shift+Left now." in _prompt("weather", "Ctrl+Alt+Shift+Left")


# -- Use This Shortcut Anyway (#5242) ------------------------------------------------


class _Question:
    """Stands in for the two-button question."""

    asked: list[str] = []
    labels: list[tuple[str, str]] = []

    def __init__(self, _parent, text, _caption, style) -> None:
        self.value = ""
        assert style & _ASK.NO_DEFAULT
        _Question.asked.append(text)

    def SetYesNoLabels(self, yes, no) -> None:  # noqa: N802 - wx's name
        _Question.labels.append((yes, no))

    def Destroy(self) -> None:  # noqa: N802 - wx's name
        pass


_ASK = SimpleNamespace(
    **vars(_WX), YES_NO=10, NO_DEFAULT=128, ID_YES=5103, ID_NO=5104, MessageDialog=_Question
)


@pytest.fixture
def questions(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    from quill.ui import dialog_contract

    monkeypatch.setattr(dialog_contract, "apply_modal_ids", lambda *_a, **_k: None)
    _Question.asked, _Question.labels = [], []
    return _Question.asked


def _dictation_key(host: _Host, *, current: str = "", kept: list[str], gives: bool = True) -> None:
    run_system_key_command(
        host,
        _ASK,
        app_id="transcribe",
        current=current,
        caption="Start and Stop Key",
        purpose="starts and stops dictation",
        name="Dictation",
        replace=lambda _chord: gives,
        save=kept.append,
        own={"Command Key": "Ctrl+Alt+F4"},
        allow_override=True,
    )


def test_a_family_key_is_asked_about_and_used_anyway(questions: list[str]) -> None:
    host, kept = _Host(), []
    _answers((_ASK.ID_OK, "Ctrl+Shift+Q"), (_ASK.ID_YES, ""))
    _dictation_key(host, kept=kept)
    assert "QUILL for Quote Lines" in questions[0]
    assert _Question.labels == [("&Use This Shortcut Anyway", "&Choose Another Key")]
    assert kept == ["Ctrl+Shift+Q"] and host.boxes == []
    assert host.said == ["Ctrl+Shift+Q now starts and stops dictation."]


def test_choose_another_key_goes_back_to_the_box(questions: list[str]) -> None:
    host, kept = _Host(), []
    _answers((_ASK.ID_OK, "Ctrl+Shift+Q"), (_ASK.ID_NO, ""), (_ASK.ID_CANCEL, ""))
    _dictation_key(host, kept=kept)
    assert _Dialog.shown == ["", "Ctrl+Shift+Q"]  # the box comes back holding it
    assert kept == [] and host.boxes == [] and host.said == []


def test_a_key_windows_refuses_after_use_anyway_keeps_the_old_one(questions: list[str]) -> None:
    host, kept = _Host(), []
    _answers((_ASK.ID_OK, "Ctrl+Shift+Q"), (_ASK.ID_YES, ""))
    _dictation_key(host, current="Alt+Shift+\\", kept=kept, gives=False)
    assert kept == []
    assert host.said == [
        "Another program already uses Ctrl+Shift+Q, so Dictation kept its old key."
    ]


@pytest.mark.parametrize("chord", ["Win+D", "Insert+Q", "Ctrl+Alt+F4"])
def test_a_reserved_key_is_refused_without_the_question(chord: str, questions: list[str]) -> None:
    """Windows's, a screen reader's, and this app's own Command Key."""
    host, kept = _Host(), []
    _answers((_ASK.ID_OK, chord), (_ASK.ID_CANCEL, ""))
    _dictation_key(host, kept=kept)
    assert questions == [] and len(host.boxes) == 1 and kept == []


def test_the_key_it_already_has_is_not_asked_about_again(questions: list[str]) -> None:
    host, kept = _Host(), []
    _answers((_ASK.ID_OK, "Ctrl+Shift+Q"))
    _dictation_key(host, current="Ctrl+Shift+Q", kept=kept)
    assert questions == [] and host.boxes == [] and kept == []


def test_the_other_pickers_still_refuse_a_family_key(questions: list[str]) -> None:
    host = _Host()
    _answers((_ASK.ID_OK, "Ctrl+Shift+Q"), (_ASK.ID_CANCEL, ""))
    assert choose_show_hide_key(host, _ASK, app_id="weather", current="") is None
    assert questions == [] and "already a shortcut in" in host.boxes[0]
