"""quill.core.mail_drafts: a mail handoff draft from an address or a mailto: link."""

from __future__ import annotations

from quill.core.mail_drafts import draft_from_mailto, draft_to
from quill.core.mail_handoff import clipboard_text


def test_draft_to_builds_the_link_from_its_parts():
    draft = draft_to("support@community-access.org", subject="QUILL Scan 1.1.1+1")
    assert draft.to == "support@community-access.org"
    assert draft.url == "mailto:support@community-access.org?subject=QUILL%20Scan%201.1.1%2B1"
    assert clipboard_text(draft) == (
        "To: support@community-access.org\nSubject: QUILL Scan 1.1.1+1\n\n"
    )


def test_draft_to_with_a_body():
    draft = draft_to("a@example.org", subject="Hi", body="Line one\nLine two & more")
    assert draft.url == "mailto:a@example.org?subject=Hi&body=Line%20one%0ALine%20two%20%26%20more"
    assert draft_from_mailto(draft.url).body == "Line one\nLine two & more"


def test_a_bare_address_needs_no_query():
    assert draft_to("a@example.org").url == "mailto:a@example.org"


def test_a_link_is_read_back_into_its_parts_and_kept_as_the_address_to_open():
    url = "mailto:support@community-access.org?subject=GitHub%20Workbench&body=Where%3A%20Runs"
    draft = draft_from_mailto(url)
    assert (draft.to, draft.subject, draft.body) == (
        "support@community-access.org",
        "GitHub Workbench",
        "Where: Runs",
    )
    assert draft.url == url


def test_a_bare_address_found_in_a_document_becomes_a_link():
    draft = draft_from_mailto("someone@example.org")
    assert draft.to == "someone@example.org"
    assert draft.url == "mailto:someone@example.org"


def test_field_names_are_read_in_any_case():
    draft = draft_from_mailto("MAILTO:x@example.org?Subject=Hello")
    assert (draft.to, draft.subject) == ("x@example.org", "Hello")
