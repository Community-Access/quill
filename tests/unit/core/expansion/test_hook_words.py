"""The keyboard hook's word-end extras, driven key by key (IW-TPL-19, IW-SR-5,
IW-SR-6, IW-SPELL-2, IW-SPELL-3).

The hook is never installed: each test feeds ``_handle_key`` the characters a
person types, with the foreground window, the key decoding and the editable
check replaced, and reads what reached the worker queue.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows hook module")


def _lib(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _e(trigger: str, text: str, **kw: object) -> Abbreviation:
    return Abbreviation(id=trigger, abbreviation=trigger, expansion=text, **kw)  # type: ignore[arg-type]


class _Rig:
    """An uninstalled hook, a foreground window, and a way to type."""

    def __init__(
        self, monkeypatch: pytest.MonkeyPatch, library: AbbreviationLibrary, **options: bool
    ) -> None:
        from quill.platform.windows import expansion_hook
        from quill.platform.windows.foreground import ForegroundWindow

        self.notices: list[Any] = []
        self.options = SimpleNamespace(
            learn_mode=False,
            near_miss_alert=False,
            near_miss_speak=False,
            autocorrect_everywhere=False,
            spelling_alert=False,
        )
        for name, value in options.items():
            setattr(self.options, name, value)
        self.hook = expansion_hook.ExpansionHook(
            lambda _match: None,
            lambda: library,
            get_options=lambda: self.options,
            on_notice=self.notices.append,
        )
        self.hook._buffer._pause = 0  # never forget mid-test
        window = ForegroundWindow(hwnd=5, process_name="notepad.exe", title="Untitled")
        self._chars: list[str] = []
        self._ctrl = False
        monkeypatch.setattr(expansion_hook, "foreground_window_info", lambda: window)
        monkeypatch.setattr(expansion_hook, "_key_down", lambda vk: self._ctrl and vk == 0x11)
        monkeypatch.setattr(expansion_hook, "_key_to_char", lambda _vk: self._chars.pop(0))
        monkeypatch.setattr(self.hook, "_window_expands_for_itself", lambda _hwnd: False)
        monkeypatch.setattr(self.hook, "_is_editable", lambda: True)
        monkeypatch.setattr(
            expansion_hook, "_user32", SimpleNamespace(GetForegroundWindow=lambda: 5)
        )

    def type(self, text: str) -> list[bool]:
        """Type *text*; whether each key was swallowed."""
        swallowed = []
        for char in text:
            self._chars.append(char)
            swallowed.append(self.hook._handle_key(0x41))
        return swallowed

    def chord(self) -> None:
        """A Ctrl chord, such as the Expand Word key."""
        self._ctrl = True
        self._chars.append("e")
        self.hook._handle_key(0x45)
        self._ctrl = False

    def queued(self) -> list[Any]:
        found = []
        while not self.hook._work.empty():
            found.append(self.hook._work.get_nowait())
        return found


def test_an_immediate_entry_expands_on_its_last_letter(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _Rig(monkeypatch, _lib(_e(";sig", "Regards", immediate=True)))
    assert rig.type(";sig") == [False, False, False, True]  # the last letter is swallowed
    (match,) = rig.queued()
    assert match.text == "Regards" and match.backspace_count == 3 and match.trigger_char == ""


def test_an_ordinary_entry_still_waits_for_its_ending_key(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _Rig(monkeypatch, _lib(_e(";sig", "Regards")))
    assert rig.type(";sig") == [False] * 4
    assert rig.queued() == []
    assert rig.type(" ") == [True]


def test_learn_mode_describes_and_types_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows.expansion_hook_words import LEARN, Notice

    rig = _Rig(monkeypatch, _lib(_e("sig", "Regards")), learn_mode=True)
    assert rig.type("sig ") == [False] * 4  # the space reaches the program; nothing erased
    (notice,) = rig.queued()
    assert isinstance(notice, Notice) and notice.kind == LEARN
    assert notice.payload.text == "Regards"


def test_a_near_miss_tones_and_the_expand_word_key_expands_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.platform.windows.expansion_hook_words import NEAR_MISS

    rig = _Rig(monkeypatch, _lib(_e("sig", "Regards")), near_miss_alert=True)
    assert rig.type("sgi ") == [False] * 4
    (notice,) = rig.queued()
    assert notice.kind == NEAR_MISS and notice.payload.trigger == "sig"
    rig.chord()  # the Expand Word key is a chord, and the chord keeps the near miss
    assert rig.hook.expand_now() is True
    (match,) = rig.queued()
    # "sgi" and the space both reached the program: both go, and the space comes back.
    assert match.text == "Regards" and match.backspace_count == 4 and match.trigger_char == " "


def test_typing_on_forgets_the_near_miss(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _Rig(monkeypatch, _lib(_e("sig", "Regards")), near_miss_alert=True)
    rig.type("sgi x")
    rig.queued()
    assert rig.hook.expand_now() is False


def test_near_misses_are_off_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _Rig(monkeypatch, _lib(_e("sig", "Regards")))
    rig.type("sgi ")
    assert rig.queued() == []


def test_the_expand_word_key_sees_the_word_its_own_chord_cleared(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rig = _Rig(monkeypatch, _lib(_e("sig", "Regards", triggers="manual")))
    rig.type("sig")
    rig.chord()
    assert rig.hook.expand_now() is True
    (match,) = rig.queued()
    assert match.text == "Regards"


def test_autocorrect_everywhere_fixes_a_typo_and_never_twice_after_backspace(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rig = _Rig(monkeypatch, _lib(), autocorrect_everywhere=True)
    assert rig.type("Teh ")[-1] is True
    (fix,) = rig.queued()
    assert fix.kind == "correction" and fix.text == "The" and fix.backspace_count == 3
    rig.hook.decline_correction("Teh")
    assert rig.type("Teh ")[-1] is False
    assert rig.queued() == []


def test_autocorrect_is_off_by_default_and_in_learn_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _Rig(monkeypatch, _lib())
    assert rig.type("teh ")[-1] is False
    learning = _Rig(monkeypatch, _lib(), autocorrect_everywhere=True, learn_mode=True)
    assert learning.type("teh ")[-1] is False
    assert rig.queued() == [] and learning.queued() == []


def test_an_abbreviation_wins_over_a_correction(monkeypatch: pytest.MonkeyPatch) -> None:
    rig = _Rig(monkeypatch, _lib(_e("teh", "Tehran")), autocorrect_everywhere=True)
    rig.type("teh ")
    (match,) = rig.queued()
    assert match.kind == "" and match.text == "Tehran"


def test_the_spelling_alert_sends_each_finished_word_once(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows.expansion_hook_words import SPELLING

    rig = _Rig(monkeypatch, _lib(), spelling_alert=True)
    rig.type("wrold, ")
    notices = rig.queued()
    assert [(n.kind, n.payload) for n in notices] == [(SPELLING, "wrold")]


def test_the_worker_hands_a_notice_to_the_caller(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows.expansion_hook_words import Notice

    rig = _Rig(monkeypatch, _lib())
    rig.hook._dispatch_notice(Notice("spelling", "wrold"))
    assert [n.payload for n in rig.notices] == ["wrold"]
