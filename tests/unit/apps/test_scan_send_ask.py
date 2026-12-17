"""Ask before sending to AI, with a box to stop asking (2026-12-08)."""

from types import SimpleNamespace

import wx

from quill.apps import scan_send_ask
from quill.io.scanning.options import ScanOptions


class Question:
    """Stands in for wx.RichMessageDialog: answers *answer*, box ticked or not."""

    shown: list = []

    def __init__(self, answer, ticked):
        self.answer, self.ticked, self.box = answer, ticked, ""

    def __call__(self, parent, message, caption, style):
        Question.shown.append((message, caption, style))
        self.style = style
        return self

    def SetExtendedMessage(self, text):  # noqa: N802 - wx's name
        self.details = text

    def SetOKCancelLabels(self, ok, cancel):  # noqa: N802
        self.labels = (ok, cancel)

    def ShowCheckBox(self, label):  # noqa: N802 - wx's name
        self.box = label

    def IsCheckBoxChecked(self):  # noqa: N802
        return self.ticked

    def Destroy(self):  # noqa: N802
        pass


def frame(tmp_path, ask=True):
    said = []
    window = SimpleNamespace(
        options=ScanOptions(ask_before_ai=ask),
        options_path=tmp_path / "options.json",
        say=said.append,
        show_toggles=lambda: None,
    )
    return window, said


def ask_with(monkeypatch, answer, ticked):
    question = Question(answer, ticked)
    Question.shown = []
    monkeypatch.setattr(scan_send_ask.wx, "RichMessageDialog", question)
    monkeypatch.setattr(scan_send_ask, "apply_modal_ids", lambda *a, **k: None)
    monkeypatch.setattr(scan_send_ask, "show_modal_dialog", lambda dialog, label: dialog.answer)
    return question


def test_yes_with_the_box_ticked_stops_asking_and_says_how_to_undo(tmp_path, monkeypatch):
    window, said = frame(tmp_path)
    question = ask_with(monkeypatch, wx.ID_OK, True)
    message = "Send page 1?\n\nWhat is sent: text."
    assert scan_send_ask.confirm_ai_send(window, message, "Compare")
    assert question.box == scan_send_ask.DONT_ASK
    assert Question.shown[-1][0] == "Send page 1?" and question.details == "What is sent: text."
    assert question.labels == ("Send", "Don't send")
    # Enter is Don't send, and Escape works: a Yes/No box without Cancel ignores it.
    assert question.style & wx.CANCEL and question.style & wx.CANCEL_DEFAULT
    assert window.options.ask_before_ai is False
    assert ScanOptions.load(window.options_path).ask_before_ai is False
    assert said and scan_send_ask.TURN_BACK in said[-1]


def test_then_nothing_is_asked(tmp_path, monkeypatch):
    window, _said = frame(tmp_path, ask=False)
    ask_with(monkeypatch, wx.ID_NO, False)
    assert scan_send_ask.confirm_ai_send(window, "Send page 1?", "Compare")
    assert Question.shown == []


def test_dont_send_sends_nothing_and_never_remembers_the_box(tmp_path, monkeypatch):
    window, said = frame(tmp_path)
    ask_with(monkeypatch, wx.ID_CANCEL, True)
    assert not scan_send_ask.confirm_ai_send(window, "Send page 1?", "Compare")
    assert window.options.ask_before_ai is True and said == []


def test_yes_without_the_box_asks_again_next_time(tmp_path, monkeypatch):
    window, _said = frame(tmp_path)
    ask_with(monkeypatch, wx.ID_OK, False)
    assert scan_send_ask.confirm_ai_send(window, "Send page 1?", "Compare")
    assert window.options.ask_before_ai is True


def test_the_shared_picture_questions_use_scans_question():
    """Describe, alternative text, Ask About This Page and Revise ask through
    the host's _confirm_ai_send when it has one; both Scan hosts do."""
    from quill.apps.scan_alt_text import ScanAltHost
    from quill.apps.scan_revise import ScanRevisionHost

    assert callable(getattr(ScanAltHost, "_confirm_ai_send", None))
    assert callable(getattr(ScanRevisionHost, "_confirm_ai_send", None))
