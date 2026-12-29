"""Suggestions from your typing, through the real keyboard hook (IW-SUG-2, IW-SUG-7).

The hook is never installed: each test feeds ``_handle_key`` (or ``_on_key``)
the keys a person types, with the foreground window, the key decoding and the
editable check replaced, then hands whatever the hook queued for the learner to
a real :class:`SuggestionLearner`. Each IW-SUG-2 case types a phrase many times
and finds nothing learned.
"""

from __future__ import annotations

import sys
import time
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.expansion.suggestions import (
    SUGGEST_AFTER,
    LearnRules,
    SuggestionLearner,
    SuggestionStore,
    TypedWord,
)

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows hook module")

_PHRASE = "thank you for your help. "


class _Rig:
    """An uninstalled hook with suggestions on, and a learner behind it."""

    def __init__(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Any,
        *,
        process: str = "notepad.exe",
        title: str = "Untitled - Notepad",
        excluded: set[str] | None = None,
        suggestions: bool = True,
    ) -> None:
        from quill.platform.windows import expansion_hook
        from quill.platform.windows.foreground import ForegroundWindow

        self.options = SimpleNamespace(
            learn_mode=False,
            near_miss_alert=False,
            autocorrect_everywhere=False,
            spelling_alert=False,
            typing_suggestions=suggestions,
        )
        library = AbbreviationLibrary(
            version=2, abbreviations=[Abbreviation(id="s", abbreviation="sig", expansion="R")]
        )
        self.hook = expansion_hook.ExpansionHook(
            lambda _match: None,
            lambda: library,
            excluded_processes=lambda: set(excluded or ()),
            get_options=lambda: self.options,
            on_notice=lambda _notice: None,
        )
        self.hook._buffer._pause = 0  # never forget mid-test
        self.hook._buffer._probe = None  # no real focus to ask; a test sets its own
        self.window = ForegroundWindow(hwnd=5, process_name=process, title=title)
        self._chars: list[str] = []
        monkeypatch.setattr(expansion_hook, "foreground_window_info", lambda: self.window)
        monkeypatch.setattr(expansion_hook, "_key_down", lambda _vk: False)
        monkeypatch.setattr(expansion_hook, "_key_to_char", lambda _vk: self._chars.pop(0))
        monkeypatch.setattr(self.hook, "_window_expands_for_itself", lambda _hwnd: False)
        monkeypatch.setattr(self.hook, "_is_editable", lambda: True)
        monkeypatch.setattr(
            expansion_hook, "_user32", SimpleNamespace(GetForegroundWindow=lambda: 5)
        )
        self.store = SuggestionStore(tmp_path / "s.json", None)
        self.learner = SuggestionLearner(
            self.store, lambda: LearnRules(enabled=True), lambda _new: None
        )

    def type(self, text: str) -> None:
        for char in text:
            self._chars.append(char)
            self.hook._handle_key(0x41)

    def typed_words(self) -> list[TypedWord]:
        from quill.platform.windows.expansion_hook_words import TYPED

        words = []
        while not self.hook._work.empty():
            item = self.hook._work.get_nowait()
            if getattr(item, "kind", "") == TYPED:
                words.append(item.payload)
        return words

    def learned(self) -> int:
        """Hand what the hook queued to the learner; how much it counted."""
        for word in self.typed_words():
            self.learner.handle(word)
        self.learner.idle()
        return self.store.scrambled_count() + len(self.store.pending())


def test_an_ordinary_window_is_learned_from(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    rig = _Rig(monkeypatch, tmp_path)
    rig.type(_PHRASE * SUGGEST_AFTER)
    assert rig.learned() > 0
    assert [c.text for c in rig.store.pending()] == ["thank you for your help."]


def test_off_the_hook_hands_nothing_over(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    rig = _Rig(monkeypatch, tmp_path, suggestions=False)
    rig.type(_PHRASE * SUGGEST_AFTER)
    assert rig.typed_words() == []


def test_a_password_box_is_never_learned_from(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    rig = _Rig(monkeypatch, tmp_path)
    rig.hook._buffer._probe = lambda: True  # the focused control is a password box
    rig.type(_PHRASE * (SUGGEST_AFTER * 2))
    assert rig.learned() == 0


@pytest.mark.parametrize(
    ("process", "title"),
    [
        ("1password.exe", "1Password"),  # a password manager
        ("credentialuibroker.exe", "Windows Security"),  # a Windows sign-in prompt
    ],
)
def test_password_managers_and_sign_in_windows_are_never_learned_from(
    monkeypatch: pytest.MonkeyPatch, tmp_path, process: str, title: str
) -> None:
    rig = _Rig(monkeypatch, tmp_path, process=process, title=title)
    rig.type(_PHRASE * (SUGGEST_AFTER * 2))
    assert rig.learned() == 0


def test_an_excluded_program_is_never_learned_from(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    rig = _Rig(monkeypatch, tmp_path, excluded={"notepad.exe"})
    rig.type(_PHRASE * (SUGGEST_AFTER * 2))
    assert rig.learned() == 0


def test_quills_own_editor_is_never_learned_from(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    rig = _Rig(monkeypatch, tmp_path, process="pythonw.exe", title="Untitled - QUILL")
    monkeypatch.setattr(rig.hook, "_window_expands_for_itself", lambda _hwnd: True)
    rig.type(_PHRASE * (SUGGEST_AFTER * 2))
    assert rig.learned() == 0


def test_what_quill_transcribe_types_while_dictating_is_never_learned_from(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """Transcribe types through the family's injector, whose keys carry Inkwell's
    own signature: the hook takes them for its own typing and ignores them."""
    from quill.platform.windows import expansion_hook

    rig = _Rig(monkeypatch, tmp_path)
    for char in _PHRASE * (SUGGEST_AFTER * 2):
        rig._chars.append(char)
        rig.hook._on_key(expansion_hook._WM_KEYDOWN, 0x41, injected=True, ours=True)
    rig._chars.clear()
    assert rig.learned() == 0


def test_the_hook_does_no_learning_work(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    """IW-SUG-7: with suggestions on, a word end costs the hook one queue.put.

    Counting, hashing and saving are forbidden while a key is being handled;
    the learner does them afterwards, on its own thread.
    """
    rig = _Rig(monkeypatch, tmp_path)
    inside = {"hook": False}

    def forbidden(*_a: object, **_k: object) -> None:
        if inside["hook"]:
            raise AssertionError("learning work ran inside the keyboard hook")

    for name in ("see", "settle", "save", "save_if_due", "prune", "key_of"):
        monkeypatch.setattr(SuggestionStore, name, forbidden)
    monkeypatch.setattr(SuggestionLearner, "handle", forbidden)
    text = _PHRASE * 40
    started = time.perf_counter()
    for char in text:
        rig._chars.append(char)
        inside["hook"] = True
        try:
            rig.hook._handle_key(0x41)
        finally:
            inside["hook"] = False
    per_key = (time.perf_counter() - started) / len(text)
    assert len(rig.typed_words()) == 5 * 40  # every word handed over, nothing more
    # Far inside Windows' LowLevelHooksTimeout (300 ms by default); generous for CI.
    assert per_key < 0.005
