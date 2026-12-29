"""Fields, choices and the Expand Word key in Quill Inkwell's system-wide expansion.

Three bugs, each pinned through the path a person actually takes:

* an ABBREVIATION with ``${field:...}`` or ``${choice:...}`` typed its tokens
  literally in other programs, because the match carried no template, so the
  fill-in form never opened (the editor asked; Inkwell did not);
* a SNIPPET's ``${choice:A|B|C}`` (options only) was read with the
  abbreviations' ``${choice:Label|a|b}`` rule, so its first option became the
  question and could never be chosen;
* the Expand Word key looked an entry up by trigger alone, ignoring the entry's
  applications, the typed case and fields.

Every platform call is faked; nothing is typed for real.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.expansion.fields import fill_fields, from_snippet_body, parse_fields
from quill.core.expansion.matcher import GlobalMatch, match_buffer
from quill.core.expansion.ring_buffer import RingBuffer
from quill.core.external_text import TargetSnapshot, TargetState, TextCapability
from quill.core.snippets import Snippet, SnippetLibrary
from quill.platform.windows.text_injector import InjectionResult
from quill.platform.windows.text_runtime import InkwellTextRuntime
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


def _library(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _buffer(text: str) -> RingBuffer:
    buffer = RingBuffer()
    for char in text:
        buffer.push(char)
    return buffer


class _Host(InkwellExpansionMixin, InkwellDestinationMixin):
    """Inkwell's frame, reduced to what the expansion path reaches for."""

    def __init__(self, clipboard: str = "") -> None:
        self.place: TargetSnapshot | None = _START
        self.typed: list[str] = []
        self.erased: list[int] = []
        self.said: list[str] = []
        self.expanded: list[str] = []
        self.prompted: list[str] = []
        self.clipboard_text = clipboard
        self._hook = None
        self.frame = None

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

    def _injection_mode_now(self, match: Any = None) -> str:
        return "keys"

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        self.said.append(message)

    def _copy_to_clipboard(self, text: str) -> bool:
        return True

    def _clipboard_text(self) -> str:
        return self.clipboard_text

    def _after_expansion(self, match: GlobalMatch) -> None:
        self.expanded.append(match.text)

    def _show_modal_dialog(self, _dialog: Any, _label: str) -> int:
        raise AssertionError("the form is faked in these tests")


@pytest.fixture
def form(monkeypatch: pytest.MonkeyPatch):
    """The fill-in form: records what it was asked and answers from *answers*.

    It parses the template with the real rules, so a wrong grammar shows up as
    a wrong question, exactly as it would on screen.
    """
    import quill.ui.fill_in_dialog as fill_in

    answers: dict[str, str] = {}
    asked: list[list[Any]] = []

    def prompt(_parent: Any, template: str, _show: Any, *, title: str = "") -> str:
        specs = parse_fields(template)
        asked.append(specs)
        values = {spec.key: answers.get(spec.label, spec.default) for spec in specs}
        return fill_fields(template, values)

    monkeypatch.setattr(fill_in, "prompt_for_fields", prompt)
    return answers, asked


def _expand(host: _Host, match: GlobalMatch, wx_call_after: Any) -> None:
    """Run the match the way the hook's worker does, CallAfter run inline."""
    host._on_global_match(replace(match, target_window=11))


# -- 1. an abbreviation with fields asks, in other programs too ------------- #


def test_an_abbreviation_with_a_field_asks_before_it_types(form, wx_call_after) -> None:
    wx_call_after()
    answers, asked = form
    answers["Name"] = "Sam"
    entry = Abbreviation(id="1", abbreviation="dear", expansion="Dear ${field:Name},")
    match = match_buffer(_buffer("dear "), _library(entry))
    assert match is not None
    assert match.template == "Dear ${field:Name}," and match.typed == "dear"
    host = _Host()

    _expand(host, match, wx_call_after)

    assert [spec.label for spec in asked[0]] == ["Name"]
    assert host.erased == [4]
    assert host.typed == ["Dear Sam, "]
    assert "${field" not in "".join(host.typed)


def test_an_abbreviation_with_a_labelled_choice_keeps_every_option(form, wx_call_after) -> None:
    wx_call_after()
    answers, asked = form
    answers["Reminder"] = "Second"
    entry = Abbreviation(
        id="1", abbreviation="rem", expansion="${choice:Reminder|First|Second|Final} reminder"
    )
    match = match_buffer(_buffer("rem "), _library(entry))
    host = _Host()

    _expand(host, match, wx_call_after)

    (spec,) = asked[0]
    assert spec.label == "Reminder" and spec.choices == ("First", "Second", "Final")
    assert host.typed == ["Second reminder "]


def test_the_clipboard_is_never_read_for_fields(form, wx_call_after) -> None:
    wx_call_after()
    answers, asked = form
    answers["Name"] = "Sam"
    entry = Abbreviation(id="1", abbreviation="fw", expansion="${field:Name}: ${clipboard}")
    match = match_buffer(_buffer("fw "), _library(entry), "${field:Secret}")
    host = _Host(clipboard="${field:Secret}")

    _expand(host, match, wx_call_after)

    assert [spec.label for spec in asked[0]] == ["Name"]  # never asked for Secret
    assert host.typed == ["Sam: ${field:Secret} "]


def test_the_typed_case_carries_over_and_the_cursor_still_lands(form, wx_call_after) -> None:
    wx_call_after()
    answers, _asked = form
    answers["Who"] = "sam"
    entry = Abbreviation(id="1", abbreviation="hi", expansion="hello ${field:Who}${cursor}!")
    match = match_buffer(_buffer("HI "), _library(entry))
    host = _Host()

    _expand(host, match, wx_call_after)

    assert host.typed == ["HELLO SAM! "]
    assert host.expanded == ["HELLO SAM!"]


def test_an_abbreviation_without_fields_is_typed_straight_away(form, wx_call_after) -> None:
    wx_call_after()
    _answers, asked = form
    entry = Abbreviation(id="1", abbreviation="sig", expansion="Best, Sam")
    match = match_buffer(_buffer("sig "), _library(entry))
    host = _Host()

    _expand(host, match, wx_call_after)

    assert asked == []
    assert host.typed == ["Best, Sam "]


# -- 2. a snippet's choices keep their first option ------------------------- #


def test_a_snippet_choice_becomes_a_labelled_choice_with_every_option() -> None:
    body = from_snippet_body("Screen reader: ${choice:NVDA|JAWS|Narrator}")
    (spec,) = parse_fields(body)
    assert spec.choices == ("NVDA", "JAWS", "Narrator")
    assert spec.label == "NVDA, JAWS or Narrator"
    assert spec.default == "NVDA"


def test_two_same_snippet_choices_are_asked_once_and_a_name_field_asks() -> None:
    body = from_snippet_body("${choice:Yes|No} and ${choice:Yes|No}, ${name:who}")
    assert [spec.label for spec in parse_fields(body)] == ["Yes or No", "who"]


def test_an_abbreviations_labelled_choice_is_not_rewritten_here() -> None:
    # from_snippet_body is only ever given a snippet's body; the abbreviation
    # grammar is read as it always was.
    (spec,) = parse_fields("${choice:Reminder|First|Second}")
    assert spec.label == "Reminder" and spec.choices == ("First", "Second")


def test_a_snippet_with_a_choice_asks_every_option_through_inkwell(form, wx_call_after) -> None:
    wx_call_after()
    answers, asked = form
    answers["NVDA, JAWS or Narrator"] = "NVDA"
    snippets = SnippetLibrary(
        version=1,
        snippets=[
            Snippet(
                id="s1",
                name="Test result",
                trigger=";sr",
                body="Screen reader: ${choice:NVDA|JAWS|Narrator}",
            )
        ],
    )
    match = match_buffer(_buffer(";sr "), _library(), snippet_library=snippets)
    assert match is not None and match.snippet is not None
    host = _Host()

    _expand(host, match, wx_call_after)

    (spec,) = asked[0]
    assert spec.choices == ("NVDA", "JAWS", "Narrator")  # NVDA is an option, not the question
    assert host.typed == ["Screen reader: NVDA "]


# -- 3. the Expand Word key matches the way a typed trigger does ------------ #


def _hook(monkeypatch: pytest.MonkeyPatch, library: AbbreviationLibrary, process: str):
    from quill.platform.windows import expansion_hook
    from quill.platform.windows.foreground import ForegroundWindow

    queued: list[GlobalMatch] = []
    hook = expansion_hook.ExpansionHook(lambda _m: None, lambda: library)
    hook._work.put = queued.append  # type: ignore[method-assign]
    window = ForegroundWindow(hwnd=7, process_name=process, title="Untitled")
    monkeypatch.setattr(expansion_hook, "foreground_window_info", lambda: window)
    return hook, queued


def test_expand_word_respects_the_applications_an_entry_is_for(monkeypatch) -> None:
    entry = Abbreviation(id="1", abbreviation="sig", expansion="Best, Sam", apps=("outlook",))
    hook, queued = _hook(monkeypatch, _library(entry), "notepad.exe")
    for char in "sig":
        hook._buffer.push(char)

    assert hook.expand_now() is False
    assert queued == []

    hook, queued = _hook(monkeypatch, _library(entry), "outlook.exe")
    for char in "sig":
        hook._buffer.push(char)
    assert hook.expand_now() is True
    assert [m.text for m in queued] == ["Best, Sam"]


def test_expand_word_carries_the_typed_case_and_the_fields(monkeypatch) -> None:
    entry = Abbreviation(
        id="1", abbreviation="dear", expansion="dear ${field:Name}", triggers="manual"
    )
    hook, queued = _hook(monkeypatch, _library(entry), "notepad.exe")
    for char in "Dear":
        hook._buffer.push(char)

    assert hook.expand_now() is True

    (match,) = queued
    assert match.template == "dear ${field:Name}" and match.typed == "Dear"
    assert match.target_window == 7 and match.backspace_count == 4
    assert match.trigger_char == "" and match.trailing_space is False


def test_expand_word_ignores_a_disabled_entry(monkeypatch) -> None:
    entry = Abbreviation(id="1", abbreviation="sig", expansion="Best, Sam", enabled=False)
    hook, queued = _hook(monkeypatch, _library(entry), "notepad.exe")
    for char in "sig":
        hook._buffer.push(char)

    assert hook.expand_now() is False
    assert queued == []
