"""#3706 (#4700): Next with a missing answer focuses *that* question.

Two questions on one page are both called "Email". The first is answered and
the second, which is required, is not. Looking the control up by its name put
focus on the first -- the one that needed nothing. No responses and no site:
the form is text and the window is the real one.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.ui import forms_doc as fd
from quill.ui.forms_fill import FillSession

SAME_NAMES = """bfl 1
form "Booking"

text #your_email "Email"
  @required
text #guest_email "Email"
  @required
text #phone "Phone"
  @required

page "Second"

textarea #notes "Anything else?"
"""


def _session() -> FillSession:
    return FillSession(fd.read(SAME_NAMES).model)


def test_the_session_names_missing_questions_by_id_and_by_name_in_step() -> None:
    session = _session()
    session.answer("your_email", "me@example.org")
    assert session.missing_ids_here() == ["guest_email", "phone"]
    assert session.missing_here() == ["Email", "Phone"]


@pytest.fixture
def window(wx_session_app: Any) -> Any:
    import wx

    from quill.ui.forms_fill_window import FillWindow

    said: list[str] = []
    frame = wx.Frame(None)
    win = FillWindow(frame, _session(), announce=said.append, show_modal=lambda d, label: 0)
    win.said = said
    win.focused = []
    for item_id, control in win.first.items():
        control.SetFocus = lambda item_id=item_id: win.focused.append(item_id)
    yield win
    win.Destroy()
    frame.Destroy()


def test_focus_goes_to_the_unanswered_question_not_its_answered_namesake(window: Any) -> None:
    window.answer("your_email", "me@example.org")
    window.go(1)
    assert window.focused == ["guest_email"]
    assert window.said == ["2 questions need an answer: Email, Phone."]
    assert window.session.page == 0  # still on the page that needs the answer


def test_the_first_of_two_namesakes_is_still_reached_when_it_is_the_missing_one(
    window: Any,
) -> None:
    window.answer("guest_email", "guest@example.org")
    window.go(1)
    assert window.focused == ["your_email"]
    assert window.said == ["2 questions need an answer: Email, Phone."]


def test_once_everything_is_answered_next_moves_on_and_says_the_page(window: Any) -> None:
    for item_id in ("your_email", "guest_email", "phone"):
        window.answer(item_id, "x")
    window.go(1)
    assert window.session.page == 1
    assert window.said == ["Page 2 of 2: Second"]
