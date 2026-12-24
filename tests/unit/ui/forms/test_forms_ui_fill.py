"""Fill It In Yourself: the session (what is heard) and the window (what is drawn)."""

from __future__ import annotations

from typing import Any

import pytest

from quill.ui import forms_doc as fd
from quill.ui.forms_fill import FillSession, localize

TWO_PAGES = """bfl 1
form "Club"

text #name "Your name"
  @required
radio #member "Already a member?"
  + Yes
  + No
text #number "Membership number"
  @when #member is "yes"
number #tickets "Tickets"
  @default 2
number #cost "Cost"
  @calculate #tickets * 5

page "Second"

textarea #notes "Anything else?"
"""


def _session(text: str = TWO_PAGES) -> FillSession:
    return FillSession(fd.read(text).model)


def test_a_rule_shows_and_hides_a_question_and_says_so() -> None:
    session = _session()
    assert not session.is_shown({"id": "number"})
    assert session.answer("member", "yes").sentence() == "Membership number appears."
    assert session.answer("member", "no").sentence() == "Membership number is hidden."
    assert session.answer("name", "Jo").sentence() == ""


def test_defaults_start_filled_and_calculations_follow() -> None:
    session = _session()
    assert session.answers["tickets"] == 2
    assert session.worked_out("cost") == "10"
    session.answer("tickets", "3")
    assert session.worked_out("cost") == "15"


def test_a_changed_calculation_is_said_with_its_new_value() -> None:
    # #3700 / #4708 row 37: the worked-out field is away from focus, so say it.
    session = _session()
    assert session.answer("tickets", "3").sentence() == "Cost is now 15."
    assert session.answer("tickets", "3").sentence() == ""  # unchanged: nothing said
    assert session.answer("name", "Jo").sentence() == ""


def test_next_stops_at_a_missing_answer_and_back_returns() -> None:
    session = _session()
    assert session.heading() == "Page 1 of 2"
    assert session.missing_here() == ["Your name"]
    assert not session.back_possible() and not session.is_last()
    session.answer("name", "Jo")
    assert session.missing_here() == []
    assert session.next() and session.heading() == "Page 2 of 2: Second"
    assert session.is_last() and not session.next()
    assert session.back() and session.page == 0


def test_submit_sends_nothing_and_lists_each_answer() -> None:
    session = _session()
    session.answer("member", "yes")
    summary = session.summary()
    assert summary.startswith("Nothing was sent.")
    assert "Already a member?: Yes" in summary
    assert "Membership number: no answer" in summary
    assert "Cost: 10" in summary
    assert "Still needs an answer: Your name." in summary


def test_the_report_never_reads_a_password_aloud() -> None:
    """#3703: the window masks a password, so the spoken report must too."""
    session = _session('bfl 1\nform "Login"\n\npassword #pw "Password"\ntext #who "Name"\n')
    assert "Password: no answer" in session.summary()
    session.answer("pw", "hunter2-secret")
    session.answer("who", "Ada")
    summary = session.summary()
    assert "hunter2-secret" not in summary
    assert "Password: set, hidden" in summary
    assert "Name: Ada" in summary


def test_each_translation_can_be_tried() -> None:
    model = fd.read(TWO_PAGES).model
    model["translations"] = {
        "fr": {
            "title": "Club",
            "fields": {"name": {"label": "Votre nom"}, "member": {"choices": {"yes": "Oui"}}},
        }
    }
    session = FillSession(model)
    assert session.languages() == ["en", "fr"]
    session.set_language("fr")
    labels = {i["id"]: i.get("label") for _d, i in session.page_items()}
    assert labels["name"] == "Votre nom"
    assert localize(model, "fr")["pages"][0]["items"][1]["choices"][0]["label"] == "Oui"
    assert localize(model, "en") == model


def test_a_hidden_page_is_skipped() -> None:
    text = TWO_PAGES.replace('page "Second"', 'page "Second"\n  @when #member is "yes"')
    session = _session(text)
    session.answer("name", "Jo")
    assert session.is_last()
    session.answer("member", "yes")
    assert not session.is_last()


# -- the window ---------------------------------------------------------------- #


@pytest.fixture
def window(wx_session_app: Any) -> Any:
    import wx

    from quill.ui.forms_fill_window import FillWindow

    said: list[str] = []
    frame = wx.Frame(None)
    win = FillWindow(frame, _session(), announce=said.append, show_modal=lambda d, label: 0)
    win.said = said
    yield win
    win.Destroy()
    frame.Destroy()


def test_the_window_draws_a_native_control_per_question(window: Any) -> None:
    import wx

    assert isinstance(window.first["name"], wx.TextCtrl)
    assert isinstance(window.first["member"], wx.RadioButton)
    assert isinstance(window.worked["cost"], wx.TextCtrl)
    assert window.worked["cost"].GetValue() == "10"
    assert not any(w.IsShown() for w in window.rows["number"])
    assert window.heading.GetLabel() == "Page 1 of 2"
    assert window.submit.IsEnabled() is False and window.next.IsEnabled()


def test_answering_in_the_window_shows_a_question_and_says_so(window: Any) -> None:
    window.answer("member", "yes")
    assert window.said == ["Membership number appears."]
    assert all(w.IsShown() for w in window.rows["number"])


def test_next_with_a_missing_answer_says_which(window: Any) -> None:
    window.go(1)
    assert window.said == ["1 question needs an answer: Your name."]
    assert window.session.page == 0
    window.answer("name", "Jo")
    window.go(1)
    assert window.said[-1] == "Page 2 of 2: Second"
    assert window.submit.IsEnabled()


def test_submit_shows_the_report(window: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.ui import wordpress_dialogs as dlg

    shown: list[dict[str, Any]] = []
    monkeypatch.setattr(dlg, "show_report", lambda _p, _m, **kw: shown.append(kw))
    window.on_submit()
    assert shown[0]["title"] == "What Would Be Sent"
    assert shown[0]["text"].startswith("Nothing was sent.")


def test_answering_in_the_window_says_a_changed_calculation(window: Any) -> None:
    window.answer("tickets", "4")
    assert window.said == ["Cost is now 20."]
    assert window.worked["cost"].GetValue() == "20"


# -- F1 on a question (GATE-WORDPRESS-HELP) ------------------------------------- #


def test_field_help_is_composed_from_requirement_type_and_label() -> None:
    from quill.ui.forms_fill import field_help

    assert field_help({"type": "email", "label": "Email", "required": True}) == (
        "Required. Type your email address."
    )
    assert field_help({"type": "text", "label": "Your name"}) == (
        "Optional. Type your answer to Your name."
    )
    assert field_help({"type": "consent", "label": "I agree", "required": True}) == (
        "Required. Check it to agree: I agree."
    )
    assert field_help({"type": "select", "label": "Size"}) == "Optional. Choose one answer to Size."
    assert "works only on the site" in field_help({"type": "signature", "label": "Sign"})
    assert "Worked out" in field_help({"type": "number", "label": "Cost", "calculation": "a"})


def test_field_help_keeps_the_form_authors_own_help_last() -> None:
    from quill.ui.forms_fill import field_help

    item = {"type": "phone", "label": "Phone", "help": "We only call about your order"}
    assert field_help(item) == "Optional. Type your phone number. We only call about your order."
    # A label that ends in a question mark is not given a second stop.
    assert field_help({"type": "radio", "label": "Member?"}) == (
        "Optional. Choose one answer to Member?"
    )


def test_every_question_in_the_window_answers_f1_about_itself(window: Any) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText stores nothing without one
    window.build_page()
    assert window.first["name"].GetHelpText() == "Required. Type your answer to Your name."
    assert window.worked["cost"].GetHelpText().startswith("Optional. Worked out")
    assert window.first["member"].GetHelpText() == (
        "One of the choices. Optional. Choose one answer to Already a member?"
    )
