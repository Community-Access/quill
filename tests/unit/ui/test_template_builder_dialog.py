"""The Template Builder window: adding, changing and moving pieces, the preview, and Finish."""

from __future__ import annotations

import datetime
from collections.abc import Callable
from typing import Any

import pytest
import wx

from quill.core.expansion import dates, field_memory
from quill.ui import template_builder_dialog as tbd
from quill.ui import template_builder_steps as steps

NOW = datetime.datetime(2026, 12, 28, 21, 5)


@pytest.fixture(autouse=True)
def _fixed(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    monkeypatch.setattr(dates, "region_provider", lambda _name: "")
    path = tmp_path / field_memory.FILE_NAME
    monkeypatch.setattr(field_memory, "memory_path", lambda data_dir=None: path)


def _children(window: wx.Window) -> list[wx.Window]:
    found: list[wx.Window] = []
    for child in window.GetChildren():
        found.append(child)
        found.extend(_children(child))
    return found


def _of(window: wx.Window, kind: type) -> list[Any]:
    return [c for c in _children(window) if type(c) is kind]


def _step_answering(**values: Any) -> Callable[[wx.Dialog], int]:
    """A step answered by setting its controls, found by their spoken names."""

    def answer(dialog: wx.Dialog) -> int:
        from quill.ui.spoken_name import spoken_name

        for control in _children(dialog):
            name = spoken_name(control) or (
                control.GetLabel() if isinstance(control, wx.CheckBox) else ""
            )
            for label, value in values.items():
                if name.lower().startswith(label.lower()):
                    if isinstance(control, wx.Choice) and not isinstance(control, wx.ComboBox):
                        control.SetStringSelection(value)
                        _fire(control, wx.EVT_CHOICE)
                    else:
                        control.SetValue(value)
        return wx.ID_OK

    return answer


def _fire(control: wx.Window, event_type: Any) -> None:
    event = wx.CommandEvent(event_type.typeId, control.GetId())
    event.SetEventObject(control)
    control.GetEventHandler().ProcessEvent(event)


class Host:
    """A modal runner that answers each window by its title, and records them."""

    def __init__(self, **answers: Callable[[wx.Dialog], int]) -> None:
        self.answers = answers
        self.titles: list[str] = []
        self.dialogs: dict[str, wx.Dialog] = {}

    def __call__(self, dialog: wx.Dialog, title: str) -> int:
        self.titles.append(title)
        assert dialog.GetTitle() == title
        for control in _children(dialog):
            if not isinstance(control, (wx.StaticText, wx.Panel)) and control.IsShown():
                assert control.GetHelpText() or isinstance(control, wx.Button), (title, control)
        answer = self.answers.get(title.replace(" ", "_"))
        return answer(dialog) if answer else wx.ID_CANCEL


def _builder(text: str = "", host: Host | None = None) -> tbd.TemplateBuilderDialog:
    return tbd.TemplateBuilderDialog(None, text, lookup=None, show_modal=host or Host(), now=NOW)


def test_a_question_goes_in_at_the_cursor_and_the_preview_follows(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    host = Host(Question_to_Ask=_step_answering(question="Customer name"))
    window = _builder("Line one\nDear ,", host)
    try:
        text = window._text
        text.SetInsertionPoint(tbd._native(text, len("Line one\nDear ")))
        assert window.add_piece("question")
        assert window.template == "Line one\nDear ${field:Customer name},"
        assert text.GetValue() == "Line one\nDear [Question: Customer name],"
        assert tbd._index(text, text.GetInsertionPoint()) == len(
            "Line one\nDear [Question: Customer name]"
        )
        assert window._preview.GetValue() == "Line one\nDear (Customer name),"
        assert window._summary.GetValue() == "2 lines, 1 field: Customer name"
        assert window._pieces.GetStrings() == ["Question: Customer name, one line"]
        assert window._problems.GetValue() == "No problems."
    finally:
        window.close()


def test_the_kind_list_offers_every_kind_with_an_example(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    def choose_date(dialog: wx.Dialog) -> int:
        (listbox,) = _of(dialog, wx.ListBox)
        assert listbox.GetCount() == 10
        assert listbox.GetString(0).startswith("A question to answer: Inkwell asks you")
        listbox.SetSelection(1)
        _fire(listbox, wx.EVT_LISTBOX)
        (example,) = _of(dialog, wx.TextCtrl)
        assert "January 04, 2027" in example.GetValue()
        return wx.ID_OK

    host = Host(
        Add_Something_That_Changes=choose_date,
        Date_or_Time=_step_answering(**{
            "write it": "24-hour time, as 21:05",
            "put in": "The time",
        }),
    )
    window = _builder("At ", host)
    try:
        window._text.SetInsertionPointEnd()
        assert window.add_piece()
        assert window.template == "At ${time:HH:mm}"
        assert window._preview.GetValue() == "At 21:05"
    finally:
        window.close()


def test_a_step_shows_only_what_its_kind_needs_and_refuses_a_wrong_answer(
    wx_session_app, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    said: list[str] = []
    monkeypatch.setattr(steps, "show_message_box", lambda message, *_a, **_k: said.append(message))
    form = steps.builder.step_form("question", (), NOW)
    step = steps.StepDialog(None, form, steps.builder.starting_answers("question"))
    try:
        assert step.control("default").IsShown()
        assert not step.control("options").IsShown()
        step.control("style").SetSelection(4)  # One choice from a list
        _fire(step.control("style"), wx.EVT_CHOICE)
        assert step.control("options").IsShown()
        assert not step.control("default").IsShown()
        event = wx.CommandEvent(wx.EVT_BUTTON.typeId, wx.ID_OK)
        step._on_ok(event)
        assert said == ["Give the question a name."]
        assert not event.GetSkipped()
        step.control("label").SetValue("Tone")
        step.control("options").SetValue("Formal\nFriendly")
        step._on_ok(event)
        assert event.GetSkipped()
        assert step.piece.options == ("Formal", "Friendly")
    finally:
        step.close()


def test_changing_moving_and_removing_pieces(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    host = Host(Question_to_Ask=_step_answering(question="Full name"))
    window = _builder("${field:Name} and ${date}", host)
    try:
        window._pieces.SetSelection(0)
        assert window.edit_piece()
        assert window.template == "${field:Full name} and ${date}"
        assert window._pieces.GetSelection() == 0
        assert window._down.IsEnabled() and not window._up.IsEnabled()
        assert window.move(1)
        assert window.template == "${date} and ${field:Full name}"
        assert window._pieces.GetSelection() == 1
        rows = [row.label for row in window._context_rows()]
        assert rows == ["&Edit...", "Move &Up", "Move &Down", "&Remove"]
        assert window.remove()
        assert window.template == "${date} and "
        assert window._text.GetValue() == "[Today's date] and "
    finally:
        window.close()


def test_typing_around_the_words_keeps_the_template(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    window = _builder("Hi ${field:Name}.")
    try:
        assert window._text.GetValue() == "Hi [Question: Name]."
        window._text.SetValue("Hello [Question: Name], welcome.")
        assert window.template == "Hello ${field:Name}, welcome."
        assert window._preview.GetValue() == "Hello (Name), welcome."
    finally:
        window.close()


def test_trying_with_my_own_answers_shows_the_real_result(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    seen: list[str] = []

    def answer(dialog: wx.Dialog) -> int:
        (box,) = _of(dialog, wx.TextCtrl)
        box.SetValue("Ana")
        return wx.ID_OK

    def read(dialog: wx.Dialog) -> int:
        seen.append(_of(dialog, wx.TextCtrl)[0].GetValue())
        return wx.ID_CANCEL

    host = Host(Try_With_My_Own_Answers=answer, Result_With_Your_Answers=read)
    window = _builder("Dear ${field:Name; remember},", host)
    try:
        assert window.try_own_answers() == "Dear Ana,"
        assert seen == ["Dear Ana,"]
        assert not field_memory.memory_path().exists()
    finally:
        window.close()


def test_finish_shows_everything_and_returns_the_template(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    shown: dict[str, list[str]] = {}

    def use(dialog: wx.Dialog) -> int:
        shown["boxes"] = [box.GetValue() for box in _of(dialog, wx.TextCtrl)]
        labels = [b.GetLabel() for b in _of(dialog, wx.Button)]
        assert "Use This Template" in labels and "Back" in labels
        return wx.ID_OK

    def press_finish(dialog: wx.Dialog) -> int:
        _fire(next(b for b in _of(dialog, wx.Button) if b.GetId() == wx.ID_OK), wx.EVT_BUTTON)
        return wx.ID_CANCEL

    host = Host(Template_Builder=press_finish, Finish_the_Template=use)
    result = tbd.run_template_builder(None, initial_text="Dear ${field:Name},", show_modal=host)
    assert result == "Dear ${field:Name},"
    assert host.titles == ["Template Builder", "Finish the Template"]
    summary, typed, reading, problems, code = shown["boxes"]
    assert summary == "1 line, 1 field: Name"
    assert typed == "Dear (Name),"
    assert reading == "Dear (a box for Name),"
    assert problems == "No problems."
    assert code == "Dear ${field:Name},"


def test_cancelling_a_changed_template_asks_first(
    wx_session_app, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    answers = [wx.NO, wx.YES]
    asked: list[str] = []

    def ask(message: str, *_args: Any, **_kwargs: Any) -> int:
        asked.append(message)
        return answers.pop(0)

    monkeypatch.setattr(tbd, "show_message_box", ask)
    window = _builder("Hi")
    try:
        assert window.cancel()  # unchanged: leaves without asking
        assert asked == []
        window._text.SetValue("Hi there")
        assert not window.cancel()
        assert window.cancel()
        assert len(asked) == 2
    finally:
        window.close()
    assert tbd.run_template_builder(None, show_modal=Host()) is None


def test_delete_and_alt_arrows_work_on_the_pieces_list(
    wx_session_app, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    window = _builder("${field:A} ${field:B}")
    try:
        # Focus is not reliably given to a window in a test session; the hook
        # asks wx where the focus is, so say it is on the list.
        monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: window._pieces))
        window._pieces.SetSelection(1)
        key = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        key.SetKeyCode(wx.WXK_UP)
        key.SetAltDown(True)
        window._on_key(key)
        assert window.template == "${field:B} ${field:A}"
        assert window._pieces.GetSelection() == 0
        delete = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        delete.SetKeyCode(wx.WXK_DELETE)
        window._on_key(delete)
        assert window.template == " ${field:A}"
        other = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        other.SetKeyCode(ord("A"))
        window._on_key(other)
        assert other.GetSkipped()
    finally:
        window.close()


def test_every_kind_of_step_builds_with_help_on_every_question(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    questions = steps.builder.questions_in("${number:Qty} ${choice:Tone|Formal|Friendly}")
    for kind, title in steps.builder.TITLES.items():
        form = steps.builder.step_form(kind, questions, NOW)
        start = steps.builder.starting_answers(kind, None, questions)
        step = steps.StepDialog(None, form, start)
        try:
            assert step.dialog.GetTitle() == title
            shown = [ask for ask in form.asks if ask.control != "note" and ask.is_shown(start)]
            for ask in shown:
                control = step.control(ask.name)
                assert control is not None and control.IsShown(), (kind, ask.name)
                assert control.GetHelpText() == ask.help
            assert set(step.answers) >= {ask.name for ask in shown}
        finally:
            step.close()
