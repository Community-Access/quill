"""Save As Web Page sends answers only to the documented secure route (#4695 C230).

The help says "starting https://"; plain http used to be accepted without a
word, so a form's answers (names, email addresses) would travel in the clear.
Plain http stays allowed only to this computer, for testing a form locally.
"""

from __future__ import annotations

import pytest

from quill.core.forms.bfl_read import read
from quill.core.forms.interop_html import (
    FormActionRefused,
    export_html,
    form_action_problem,
)

BFL = """form "Contact"
text #name "Your name"
"""


@pytest.mark.parametrize(
    "action",
    [
        "",
        "https://example.org/send",
        "https://forms.example.org:8443/answers?id=3",
        "http://localhost:8080/send",
        "http://127.0.0.1/send",
        "http://[::1]:9000/send",
    ],
)
def test_secure_routes_are_accepted(action: str) -> None:
    assert form_action_problem(action) == ""


@pytest.mark.parametrize(
    ("action", "why"),
    [
        ("http://example.org/send", "https://"),
        ("http://192.168.1.5/send", "https://"),
        ("http://localhost.evil.example/send", "https://"),
        ("javascript:alert(1)", "not a web address"),
        ("data:text/html,<p>x</p>", "not a web address"),
        ("file://server/share/collect", "not a web address"),
        ("mailto:me@example.org", "not a web address"),
        ("example.org", "not a web address"),
        ("https://user:pass@example.org/send", "not a web address"),
        ('https://example.org/"><script>alert(1)</script>', "not a web address"),
        ("https://", "not a web address"),
    ],
)
def test_anything_else_is_refused_with_a_reason(action: str, why: str) -> None:
    assert why in form_action_problem(action)


def test_export_refuses_an_insecure_action_rather_than_writing_it() -> None:
    model = read(BFL).model
    with pytest.raises(FormActionRefused):
        export_html(model, action="http://example.org/send")
    with pytest.raises(FormActionRefused):
        export_html(model, action="javascript:alert(1)")
    assert 'action="https://example.org/send"' in export_html(
        model, action="https://example.org/send"
    )
