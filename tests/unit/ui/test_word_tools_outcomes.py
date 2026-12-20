"""Word tools say what really happened (#4705 rows 11 and 15, #4712 rows 6, 22 and 23).

- Use This Word honours a refusal: after the Read-Only Guard says no, the
  answer window stays open and does not promise an undo that does not exist.
- Look Up says when the online half fails, instead of ending on "Looking up
  online." with nothing after it.
- The thesaurus and dictionary replace the word you are on after an emoji: the
  control counts UTF-16 units, the text counts code points.
- The context menu shows the key the Is This the Right Word command is bound
  to, and the Gravity Forms button's F1 help is written for the user.
"""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.lexical import Definition, LexicalResult  # noqa: E402
from quill.core.word_lookup import WordSpan  # noqa: E402
from tests.wx_session import patch_call_after  # noqa: E402

EMOJI = "\U0001f600"
SENTENCE = f"{EMOJI} She was running fast. Then she stopped."


class _Control:
    """A text control that counts positions the way wxMSW does: UTF-16 units."""

    def __init__(self, text: str, caret_index: int) -> None:
        self.text = text
        self.caret = self._units(text[:caret_index])
        self.selection = (self.caret, self.caret)
        self.writes: list[tuple[int, int, str]] = []
        self.editable = True

    @staticmethod
    def _units(text: str) -> int:
        return len(text.encode("utf-16-le")) // 2

    def _index(self, units: int) -> int:
        encoded = self.text.encode("utf-16-le")[: units * 2]
        return len(encoded.decode("utf-16-le"))

    def GetValue(self) -> str:  # noqa: N802 - wx shape
        return self.text

    def GetInsertionPoint(self) -> int:  # noqa: N802
        return self.caret

    def SetInsertionPoint(self, pos: int) -> None:  # noqa: N802
        self.caret = pos
        self.selection = (pos, pos)

    def GetSelection(self) -> tuple[int, int]:  # noqa: N802
        return self.selection

    def SetSelection(self, start: int, end: int) -> None:  # noqa: N802
        self.selection = (start, end)

    def WriteText(self, text: str) -> None:  # noqa: N802
        start, end = self.selection
        self.writes.append((start, end, text))
        a, b = self._index(start), self._index(end)
        self.text = self.text[:a] + text + self.text[b:]
        self.caret = start + self._units(text)
        self.selection = (self.caret, self.caret)


class _Host:
    """The smallest WordToolsMixin host: one control, one announcer."""

    def __new__(cls, control: _Control) -> Any:
        from quill.ui.word_tools_commands import WordToolsMixin

        host_cls = type("Host", (WordToolsMixin,), {})
        host = object.__new__(host_cls)
        host.control = control
        host.said = []
        host._ai_control = lambda: control
        host._announce = host.said.append
        host._read_only_guard_active = False
        return host


@pytest.fixture(autouse=True)
def _windows_units(monkeypatch: pytest.MonkeyPatch) -> None:
    """Count as wxMSW does, whatever machine runs the test."""
    import quill.core.text_units as units

    real_native, real_index = units.native_offset, units.text_index
    monkeypatch.setattr(
        units, "native_offset", lambda t, i, platform=None: real_native(t, i, platform="win32")
    )
    monkeypatch.setattr(
        units, "text_index", lambda t, p, platform=None: real_index(t, p, platform="win32")
    )
    import quill.ui.word_tools_commands as commands

    monkeypatch.setattr(commands, "native_offset", units.native_offset, raising=False)
    monkeypatch.setattr(commands, "text_index", units.text_index, raising=False)


def _guard(monkeypatch: pytest.MonkeyPatch, refuse: bool) -> list[str]:
    import quill.ui.word_tools_commands as commands

    refused: list[str] = []

    def guard(host: Any) -> bool:
        if refuse:
            refused.append("refused")
        return refuse

    monkeypatch.setattr(commands, "refuse_if_guarded", guard)
    return refused


# -- #4712 row 6: native offsets after an astral character ------------------ #


def test_the_word_after_an_emoji_is_found_and_replaced_whole(monkeypatch) -> None:
    _guard(monkeypatch, refuse=False)
    control = _Control(SENTENCE, SENTENCE.index("running") + 2)
    host = _Host(control)

    _text, span = host._current_word()
    assert span is not None and span.word == "running"
    assert host._replace_word(span, "sprinting") is True

    assert control.text == SENTENCE.replace("running", "sprinting")
    # The write went to the control's own positions, one unit on per emoji.
    start = SENTENCE.index("running") + 1
    assert control.writes == [(start, start + len("running"), "sprinting")]
    assert control.caret == start + len("sprinting")


def test_a_selected_word_after_an_emoji_is_the_word_used(monkeypatch) -> None:
    _guard(monkeypatch, refuse=False)
    control = _Control(SENTENCE, 0)
    start = SENTENCE.index("stopped") + 1  # native units
    control.selection = (start, start + len("stopped"))

    _text, span = _Host(control)._current_word()
    assert span is not None and span.word == "stopped"


def test_inserting_at_the_cursor_after_an_emoji_lands_at_the_cursor(monkeypatch) -> None:
    _guard(monkeypatch, refuse=False)
    at = SENTENCE.index("Then")
    control = _Control(SENTENCE, at)
    host = _Host(control)

    assert host._insert_at_caret("Weary. ") is True
    assert control.text == SENTENCE[:at] + "Weary. " + SENTENCE[at:]


def test_the_context_menu_finds_the_word_from_the_controls_positions(
    wx_session_app, monkeypatch
) -> None:
    _guard(monkeypatch, refuse=False)
    control = _Control(SENTENCE, SENTENCE.index("running") + 2)
    host = _Host(control)
    spans: list[WordSpan] = []
    host._dictionary_enabled = lambda: True
    host._append_thesaurus_submenu = lambda _menu, span: spans.append(span)
    host._append_dictionary_submenu = lambda _menu, span, **_kw: spans.append(span)
    host._ai_host = lambda: type("App", (), {"feature_enabled": lambda self, _a: True})()
    import quill.ui.word_tools_commands as commands

    monkeypatch.setattr(commands.thesaurus_engine, "is_available", lambda: True)
    menu = wx.Menu()
    native = SENTENCE.index("stopped") + 1  # the control's units: one on per emoji
    try:
        added = host.append_word_submenus(menu, control.text, 0, (native, native + len("stopped")))
    finally:
        menu.Destroy()
    assert added is True
    assert spans and all(s.word == "stopped" for s in spans)
    assert spans[0].start == SENTENCE.index("stopped")


# -- #4705 row 11: Use This Word after a refusal ---------------------------- #


def test_a_refused_use_of_a_word_changes_nothing_and_says_no_undo(monkeypatch) -> None:
    refused = _guard(monkeypatch, refuse=True)
    control = _Control(SENTENCE, SENTENCE.index("running") + 2)
    host = _Host(control)
    _text, span = host._current_word()

    assert host._replace_word(span, "sprinting") is False
    assert host._insert_at_caret("x") is False
    assert control.text == SENTENCE and refused == ["refused", "refused"]


def _answer_window(on_use: Any) -> Any:
    from quill.core.ai.word_tools import WordChoice
    from quill.ui.word_tools_window import WordAnswerFrame

    window = WordAnswerFrame.__new__(WordAnswerFrame)
    window._choices = [WordChoice("sprinting", "faster")]
    window._list = type("List", (), {"GetSelection": lambda self: 0})()
    window._on_use = on_use
    window.said = []
    window._announce = window.said.append
    window.closed = False

    def close() -> None:
        window.closed = True

    window.Close = close
    return window


def test_use_this_word_stays_open_and_promises_nothing_when_refused() -> None:
    used: list[str] = []
    window = _answer_window(lambda chosen: used.append(chosen) or False)

    window._use_selected()

    assert used == ["sprinting"]
    assert window.closed is False
    assert not any("Control Z" in said for said in window.said)


def test_use_this_word_closes_and_offers_undo_when_it_wrote() -> None:
    window = _answer_window(lambda chosen: True)

    window._use_selected()

    assert window.closed is True
    assert window.said == ["sprinting. Press Control Z to undo."]


# -- #4712 rows 22 and 23: the bound key, and user-facing F1 help ----------- #


def test_the_right_word_row_shows_the_key_its_handler_is_bound_to(
    wx_session_app, monkeypatch
) -> None:
    control = _Control("She was running fast.", 9)
    host = _Host(control)
    asked: list[str] = []

    def label(text: str, handler: str) -> str:
        asked.append(handler)
        return text

    host._context_label = label
    host._ai_direct = lambda: True
    menu = wx.Menu()
    try:
        host._append_dictionary_submenu(menu, WordSpan("running", 8, 15), look_up=False, ai=True)
    finally:
        menu.Destroy()
    assert "cmd_word_right" in asked
    assert "cmd_word_right_word" not in asked
    assert all(callable(getattr(host, name, None)) for name in asked)


def test_gravity_other_notifications_help_has_no_developer_reference() -> None:
    from pathlib import Path

    import quill.ui.wordpress_gravity_editor as gravity

    source = Path(gravity.__file__).read_text(encoding="utf-8")
    assert "complete.md" not in source
    assert "other notification emails and confirmation" in source


# -- #4705 row 15: Look Up says when the online lookup fails --------------- #


class _Service:
    def lookup(self, word: str, *, online: bool) -> LexicalResult:
        if online:
            raise OSError("no network")
        return LexicalResult(word=word, definitions=(Definition("noun", "A test."),))


def test_look_up_says_when_the_online_lookup_fails(wx_session_app, monkeypatch) -> None:
    import quill.ui.lookup_window as lookup

    def submit(name: str, func: Any, *, on_success: Any = None, on_failure: Any = None) -> None:
        try:
            result = func()
        except Exception as error:  # noqa: BLE001 - mirrors thread_submit
            on_failure(name, error)
            return
        on_success(name, result)

    monkeypatch.setattr(lookup, "thread_submit", submit)
    patch_call_after(monkeypatch)
    said: list[str] = []
    frame = wx.Frame(None)
    try:
        lookup.show_lookup(
            frame,
            "test",
            service=_Service(),
            online=True,
            set_online=lambda _flag: None,
            replace=None,
            teach=None,
            announce=said.append,
            show_modal=lambda _dialog, _title: wx.ID_CLOSE,
        )
    finally:
        frame.Destroy()
    assert said == ["Looking up online.", lookup.ONLINE_FAILED]
