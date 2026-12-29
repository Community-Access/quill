"""Quill Inkwell's chooser, outcome sounds, delivery per group, the word-end
notices and Clipman around a formatted expansion (IW-TPL-17, IW-SR-5, IW-SR-6,
IW-SR-7, IW-SPELL-2, IW-SPELL-3, IW-ORG-3, IW-CLIP-5).

Every platform call is faked; nothing is typed for real. ``wx.CallAfter`` runs
inline (``wx_call_after``).
"""

from __future__ import annotations

import contextlib
from dataclasses import replace
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.expansion.matcher import GlobalMatch, match_buffer
from quill.core.expansion.ring_buffer import RingBuffer
from quill.core.expansion.settings import InkwellSettings
from quill.core.external_text import TargetSnapshot, TargetState, TextCapability
from quill.core.sound_events import SoundEvent
from quill.platform.windows.text_injector import InjectionResult
from quill.platform.windows.text_runtime import InkwellTextRuntime
from quill.ui import inkwell_outcomes, inkwell_trigger_choice
from quill.ui.inkwell_destination import InkwellDestinationMixin
from quill.ui.inkwell_expansion import InkwellExpansionMixin

_START = TargetSnapshot(
    target_id="windows:11:22:hwnd:101",
    window_handle=11,
    process_id=22,
    control_id="hwnd:101",
    state=TargetState.SUPPORTED,
    privilege_match=True,
    capabilities=frozenset({TextCapability.INSERT_TEXT}),
)


def _lib(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _e(trigger: str, text: str, **kw: object) -> Abbreviation:
    return Abbreviation(id=trigger + text, abbreviation=trigger, expansion=text, **kw)  # type: ignore[arg-type]


def _typed(text: str) -> RingBuffer:
    buffer = RingBuffer(pause_seconds=0)
    for char in text:
        buffer.push(char)
    return buffer


class _Hook:
    def __init__(self) -> None:
        self.noted: list[str] = []
        self.declined: list[str] = []

    def note_expansion(
        self, *, abbreviation: str, expanded_text: str, trailing_space: bool
    ) -> None:
        self.noted.append(abbreviation)

    def expect_expansion(self) -> None:
        pass

    def decline_correction(self, word: str) -> None:
        self.declined.append(word)


class _Host(InkwellExpansionMixin, InkwellDestinationMixin):
    """Inkwell's frame, reduced to what these paths reach for."""

    def __init__(self, library: AbbreviationLibrary, **settings: Any) -> None:
        self.place: TargetSnapshot | None = _START
        self.typed: list[str] = []
        self.erased: list[int] = []
        self.said: list[tuple[str, str]] = []
        self.offered: list[str] = []
        self.expanded: list[str] = []
        self._hook = _Hook()
        self.frame = None
        self._library = library
        self._settings = InkwellSettings(**settings)
        self.process = "notepad.exe"

    def _current_library(self) -> AbbreviationLibrary:
        return self._library

    def _destination_now(self) -> Any:
        return self.place

    def _text_runtime(self) -> Any:
        return InkwellTextRuntime(
            target_probe=lambda: self.place,
            send_text=lambda text: self.typed.append(text) or InjectionResult(1, 1),
            send_backspaces=lambda count: self.erased.append(count) or InjectionResult(1, 1),
            move_caret=lambda _steps: InjectionResult(1, 1),
        )

    def _bring_back(self, window: int) -> None:
        pass

    def _after_focus_settles(self, action: Any) -> None:
        action()

    def _ask_held(self, offer: Any) -> str | None:
        return None

    def _offer_copy_replacement(self, held: Any) -> None:
        self.offered.append(held.text)

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        self.said.append((message, sound))

    def _copy_to_clipboard(self, text: str) -> bool:
        return True

    def _clipboard_text(self) -> str:
        return ""

    def _show_modal_dialog(self, _dialog: Any, _label: str) -> int:
        raise AssertionError("dialogs are faked in these tests")


@pytest.fixture(autouse=True)
def _inline(wx_call_after: Any) -> None:
    """``wx.CallAfter`` runs inline, as on the worker's hand-off in the app."""
    wx_call_after()


@pytest.fixture
def program(monkeypatch: pytest.MonkeyPatch) -> Any:
    """The program in front, for delivery: change ``.process_name``."""
    from quill.platform.windows import foreground

    front = SimpleNamespace(process_name="notepad.exe")
    monkeypatch.setattr(foreground, "foreground_window_info", lambda: front)
    return front


@pytest.fixture
def cues(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Sounds played alone; and every sound is 'in the pack'."""
    played: list[str] = []
    monkeypatch.setattr(inkwell_outcomes, "play_cue", played.append)
    monkeypatch.setattr(inkwell_outcomes, "_has_sound", lambda _event: True)
    return played


def _said(host: _Host) -> list[str]:
    return [message for message, _sound in host.said]


# -- IW-TPL-17: the chooser --------------------------------------------------- #


def _shared() -> tuple[AbbreviationLibrary, Abbreviation, Abbreviation]:
    work = _e("sig", "Regards, Jeff Bishop", description="Work", category="Work")
    home = _e("sig", "Cheers, Jeff")
    return _lib(work, home), work, home


def test_a_shared_trigger_asks_which_then_types_the_choice(
    monkeypatch: pytest.MonkeyPatch, wx_call_after: Any, program: Any, cues: list[str]
) -> None:
    library, _work, home = _shared()
    host = _Host(library)
    asked: list[tuple[str, int]] = []

    def choose(_parent: Any, trigger: str, entries: Any, _show: Any) -> Any:
        asked.append((trigger, len(entries)))
        return home

    monkeypatch.setattr(inkwell_trigger_choice, "choose_entry", choose)
    match = match_buffer(_typed("sig "), library)
    host._on_global_match(replace(match, target_window=11))  # type: ignore[arg-type]
    assert asked == [("sig", 2)]
    assert "".join(host.typed) == "Cheers, Jeff " and host.erased == [3]
    assert SoundEvent.INKWELL_WAITING.value in cues  # waiting on a choice: its own sound


def test_escape_in_the_chooser_types_nothing(
    monkeypatch: pytest.MonkeyPatch, wx_call_after: Any, program: Any, cues: list[str]
) -> None:
    library, _work, _home = _shared()
    host = _Host(library)
    monkeypatch.setattr(inkwell_trigger_choice, "choose_entry", lambda *_a: None)
    match = match_buffer(_typed("sig "), library)
    host._on_global_match(replace(match, target_window=11))  # type: ignore[arg-type]
    assert host.typed == [] and host.erased == []


def test_the_chooser_refuses_aloud_when_the_focus_already_moved(
    monkeypatch: pytest.MonkeyPatch, wx_call_after: Any, cues: list[str]
) -> None:
    library, _work, _home = _shared()
    host = _Host(library)
    monkeypatch.setattr(
        inkwell_trigger_choice, "choose_entry", lambda *_a: pytest.fail("asked anyway")
    )
    match = match_buffer(_typed("sig "), library)
    host._on_global_match(replace(match, target_window=99))  # type: ignore[arg-type]
    (said, sound) = host.said[-1]
    assert said.startswith("Not expanded, because") and sound == "inkwell_refused"


def test_the_chooser_window_is_titled_with_the_sentence(wx_session_app: Any) -> None:
    import wx

    library, work, home = _shared()
    frame = wx.Frame(None)
    try:
        dialog = inkwell_trigger_choice.TriggerChoiceDialog(frame, "sig", [work, home])
        try:
            assert dialog.dialog.GetTitle() == "sig: 2 choices"
            assert [dialog.list.GetString(i) for i in range(2)] == ["Work, Work", "Cheers, Jeff"]
            assert dialog.chosen is work
            dialog.list.SetSelection(1)
            assert dialog.chosen is home
        finally:
            dialog.close()
    finally:
        frame.Destroy()


# -- IW-SR-7: a sound for each outcome; failures always said ---------------- #


@pytest.mark.parametrize(
    ("mode", "spoken", "cue"),
    [
        ("both", [("Undone.", "abbreviation_deleted")], []),
        ("sound", [], ["abbreviation_deleted"]),
        ("speech", [("Undone.", "")], []),
        ("silent", [], []),
    ],
)
def test_an_outcome_that_worked_follows_the_feedback_choice(
    cues: list[str], mode: str, spoken: list[tuple[str, str]], cue: list[str]
) -> None:
    host = _Host(_lib(), action_feedback=mode)
    host._say_outcome("Undone.", SoundEvent.ABBREVIATION_DELETED.value)
    assert host.said == spoken and cues == cue


@pytest.mark.parametrize("mode", ["both", "sound", "speech", "silent"])
def test_a_failure_is_said_under_every_feedback_choice(cues: list[str], mode: str) -> None:
    host = _Host(_lib(), action_feedback=mode)
    host._say_failure("Not expanded, because the focus moved.")
    ((said, sound),) = host.said
    assert said == "Not expanded, because the focus moved."
    assert sound == ("" if mode == "silent" else "inkwell_refused")


def test_each_outcome_has_its_own_sound_event() -> None:
    outcomes = {
        "expanded": SoundEvent.ABBREVIATION_EXPANDED,
        "taken back": SoundEvent.ABBREVIATION_DELETED,
        "refused": SoundEvent.INKWELL_REFUSED,
        "waiting": SoundEvent.INKWELL_WAITING,
        "library updated": SoundEvent.INKWELL_LIBRARY_UPDATED,
        "clip pasted": SoundEvent.TEXT_PASTED,
        "corrected": SoundEvent.WORD_CORRECTED,
        "near miss": SoundEvent.INKWELL_NEAR_MISS,
    }
    assert len(set(outcomes.values())) == len(outcomes)
    import json
    from pathlib import Path

    import quill

    manifest = Path(quill.__file__).parent / "assets" / "sound_packs" / "ink" / "manifest.json"
    events = json.loads(manifest.read_text(encoding="utf-8"))["events"]
    assert all(event.value in events for event in outcomes.values())


def test_a_refused_expansion_is_said_with_the_refusal_sound(
    wx_call_after: Any, program: Any, cues: list[str]
) -> None:
    library = _lib(_e("sig", "Regards"))
    host = _Host(library)
    host.place = None  # Windows cannot name the field now
    match = match_buffer(_typed("sig "), library)
    host._inject(replace(match, target_window=11))  # type: ignore[arg-type]
    (said, sound) = host.said[-1]
    assert said.startswith("Not expanded") and sound == "inkwell_refused"
    assert host.typed == []


def test_the_library_changing_elsewhere_is_said_once_but_a_use_count_is_not(
    tmp_path: Any, wx_call_after: Any, cues: list[str]
) -> None:
    import os

    from quill.core.abbreviations import save_abbreviation_library

    library = _lib(_e("sig", "Regards"))
    save_abbreviation_library(library, tmp_path)
    host = _Host(library)
    host._data_dir = tmp_path
    host._contributed_library = _lib()
    host._reload_list = lambda: None  # type: ignore[method-assign]
    InkwellExpansionMixin._current_library(host)  # first read: nothing said
    library.abbreviations[0].usage_count = 5
    save_abbreviation_library(library, tmp_path)
    os.utime(tmp_path / "abbreviations.json", ns=(10**15, 10**15))
    InkwellExpansionMixin._current_library(host)
    assert host.said == [] and cues == []
    edited = _lib(_e("sig", "Kind regards"))
    save_abbreviation_library(edited, tmp_path)
    os.utime(tmp_path / "abbreviations.json", ns=(2 * 10**15, 2 * 10**15))
    InkwellExpansionMixin._current_library(host)
    assert host._library.abbreviations[0].expansion == "Kind regards"
    assert host.said == [("Abbreviation library updated.", "inkwell_library_updated")]


def test_a_pasted_clip_plays_its_own_sound(wx_call_after: Any, cues: list[str]) -> None:
    from quill.apps import inkwell_clipboard

    calls: list[tuple[Any, ...]] = []
    wx_call_after(lambda fn, *a: calls.append((fn, *a)))
    host = SimpleNamespace(
        _clip_service=None,
        _clipman_paused=contextlib.nullcontext,
        _text_runtime=lambda: SimpleNamespace(
            insert_text=lambda *_a, **_k: SimpleNamespace(status=_applied())
        ),
        _say_outcome=lambda *a: None,
    )
    inkwell_clipboard.InkwellClipboardMixin._paste_now(host, "text", _START)  # type: ignore[arg-type]
    assert calls and calls[0][1:] == ("", "text_pasted")


def _applied() -> Any:
    from quill.core.external_text import OperationStatus

    return OperationStatus.APPLIED


# -- IW-ORG-3: a group set to paste, in a program set to type -------------- #


def test_a_group_set_to_paste_is_offered_in_a_program_set_to_type(
    wx_call_after: Any, program: Any
) -> None:
    library = _lib(_e("sig", "Regards", category="Work"))
    library.set_delivery("Work", "paste")
    host = _Host(library, injection_mode="type")
    host._copy_replacement_queued = False
    match = match_buffer(_typed("sig "), library)
    host._inject(replace(match, target_window=11))  # type: ignore[arg-type]
    assert host.offered == ["Regards"] and host.typed == []


def test_an_entry_set_to_type_is_typed_in_a_group_set_to_paste(
    wx_call_after: Any, program: Any, cues: list[str]
) -> None:
    library = _lib(_e("sig", "Regards", category="Work", delivery="type"))
    library.set_delivery("Work", "paste")
    host = _Host(library)
    match = match_buffer(_typed("sig "), library)
    host._inject(replace(match, target_window=11))  # type: ignore[arg-type]
    assert "".join(host.typed) == "Regards " and host.offered == []


def test_a_program_on_the_paste_list_is_still_typed_for_a_group_set_to_type(
    wx_call_after: Any, program: Any, cues: list[str]
) -> None:
    library = _lib(_e("sig", "Regards", category="Work"))
    library.set_delivery("Work", "type")
    host = _Host(library, paste_processes=["notepad.exe"])
    match = match_buffer(_typed("sig "), library)
    assert host._injection_mode_now(match) == "type"


# -- IW-SPELL-2: AutoCorrect everywhere -------------------------------------- #


def _correction(text: str = "Teh ") -> GlobalMatch:
    from quill.core.expansion.word_watch import correction

    fix = correction(text, None)
    assert fix is not None
    return replace(fix, target_window=11)


def test_a_correction_is_typed_said_and_taken_back_for_good(
    wx_call_after: Any, program: Any, cues: list[str]
) -> None:
    host = _Host(_lib())
    host._inject(_correction())
    assert "".join(host.typed) == "The " and host.erased == [3]
    assert host._hook.noted == ["Teh "]  # Backspace puts back what was typed
    assert ("Corrected", "word_corrected") in host.said
    plan = SimpleNamespace(backspaces=4, text="Teh ", window_handle=11)
    assert host._on_global_undo(plan) is True
    assert host._hook.declined == ["Teh"]  # never corrected again


def test_a_correction_is_never_offered_as_a_copy(wx_call_after: Any, program: Any) -> None:
    host = _Host(_lib(), injection_mode="paste")
    host._copy_replacement_queued = False
    host._inject(_correction())
    assert host.offered == [] and host.typed == []


# -- the hook's notices: learn mode, near misses, the spelling alert ------ #


def test_learn_mode_says_what_the_trigger_would_type(wx_call_after: Any) -> None:
    from quill.platform.windows.expansion_hook_words import LEARN, Notice

    library = _lib(_e("sig", "Regards"))
    host = _Host(library)
    host._on_hook_notice(Notice(LEARN, match_buffer(_typed("sig "), library)))
    assert _said(host) == ["sig types Regards. 1 line."]
    assert host.typed == []


def test_a_near_miss_plays_its_tone_and_asks_only_when_chosen(
    wx_call_after: Any, cues: list[str]
) -> None:
    from quill.core.expansion.word_watch import near_miss
    from quill.platform.windows.expansion_hook_words import NEAR_MISS, Notice

    library = _lib(_e("sig", "Regards"))
    miss = near_miss("sgi", library)
    quiet = _Host(library, near_miss_alert=True)
    quiet._on_hook_notice(Notice(NEAR_MISS, miss))
    assert cues == ["inkwell_near_miss"] and quiet.said == []
    asking = _Host(library, near_miss_alert=True, near_miss_speak=True)
    asking._on_hook_notice(Notice(NEAR_MISS, miss))
    assert asking.said == [("Did you mean sig?", "inkwell_near_miss")]


def test_a_misspelled_word_plays_the_spelling_tone_once(
    monkeypatch: pytest.MonkeyPatch, wx_call_after: Any, cues: list[str]
) -> None:
    from quill.core.expansion import word_watch
    from quill.platform.windows.expansion_hook_words import SPELLING, Notice

    monkeypatch.setattr(word_watch, "misspelled", lambda word: word == "wrold")
    host = _Host(_lib(), spelling_alert=True)
    host._on_hook_notice(Notice(SPELLING, "wrold"))
    host._on_hook_notice(Notice(SPELLING, "world"))
    assert cues == ["spelling_alert"] and host.said == []


# -- IW-CLIP-5: Clipman paused around an expansion through the clipboard -- #


def test_a_formatted_expansion_pauses_clipman_while_it_pastes(
    wx_call_after: Any, program: Any, cues: list[str]
) -> None:
    library = _lib(_e("note", "${bold}Note:${end} closed"))
    host = _Host(library)
    events: list[str] = []

    @contextlib.contextmanager
    def paused() -> Any:
        events.append("pause")
        yield
        events.append("resume")

    host._clipman_paused = paused  # type: ignore[attr-defined]
    seen: list[dict[str, Any]] = []

    class _Runtime:
        def replace_typed_text(self, text: str, **kw: Any) -> Any:
            events.append("paste")
            seen.append(kw)
            return SimpleNamespace(status=_applied(), reason=None)

    host._text_runtime = _Runtime  # type: ignore[method-assign]
    match = match_buffer(_typed("note "), library)
    host._inject(replace(match, target_window=11))  # type: ignore[arg-type]
    assert events == ["pause", "paste", "resume"] and "html" in seen[0]


def test_a_plain_expansion_leaves_clipman_alone(
    wx_call_after: Any, program: Any, cues: list[str]
) -> None:
    library = _lib(_e("sig", "Regards"))
    host = _Host(library)
    host._clipman_paused = lambda: pytest.fail("paused for typed keys")  # type: ignore[attr-defined]
    match = match_buffer(_typed("sig "), library)
    host._inject(replace(match, target_window=11))  # type: ignore[arg-type]
    assert "".join(host.typed) == "Regards "
