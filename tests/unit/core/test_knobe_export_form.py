"""Export as KNOBE and Save as KNOBE Adaptation: the form, the review and the write (#4155).

The cross-check at the end verifies QUILL-made files with an independent
reading of the v1 rules written here from the specification (canonical JSON,
SHA-256 seal, body normalization), sharing no code with ``quill.core.knobe``,
and with the upstream vectors' own verdicts through ``inspect_bytes``.
"""

from __future__ import annotations

import base64
import datetime
import hashlib
import json
import os
import unicodedata
from dataclasses import replace
from pathlib import Path

import pytest

from quill.core.knobe import KnobeAuthoringError, inspect_bytes, read_knobe
from quill.core.knobe.export import (
    KnobeForm,
    build_from_form,
    default_title,
    fields_from_form,
    form_for_adaptation,
    knobe_destination,
    review_text,
    source_terms_text,
    suggested_file_name,
    write_knobe_file,
    written_sentence,
)

FIXTURES = Path(__file__).parent / "fixtures" / "knobe"
SOURCE = FIXTURES / "knobe-v1-white-paper.knobe.md"
DAY = datetime.date(2026, 12, 25)
BODY = "# Lesson 3\n\nMake a branch.  \nSwitch to it.\n"


def _form(**extra: object) -> KnobeForm:
    values: dict[str, object] = {
        "title": "Lesson 3",
        "summary": "How to make\nand switch branches.",
        "contributors": "Ada Example: wrote the lesson\nBen Example",
        "license": "CC BY 4.0",
        "privacy_level": "public",
    }
    values.update(extra)
    return KnobeForm(**values)  # type: ignore[arg-type]


# -- the form -------------------------------------------------------------------- #


def test_the_form_becomes_the_declared_fields_and_nothing_else() -> None:
    fields = fields_from_form(
        _form(
            ai_contributions="Copilot: suggested the summary",
            use_conditions="Quote with credit.",
            consent_notes="Students agreed to be named.",
            fidelity_limits="A lesson outline, not the full course.",
            source_links="https://example.org/course\n\nhttps://example.org/notes",
            license_url="https://creativecommons.org/licenses/by/4.0/",
        )
    )
    assert fields["summary"] == "How to make and switch branches."
    assert fields["attribution"]["sources"] == [
        {"author": "Ada Example", "contribution": "wrote the lesson"},
        {"author": "Ben Example"},
        {
            "author": "Copilot",
            "contribution": "AI assistance: suggested the summary",
            "rights_bearing": False,
        },
    ]
    assert fields["use_conditions"] == {
        "conditions": "Quote with credit.",
        "consent_notes": "Students agreed to be named.",
    }
    assert fields["source_links"] == ["https://example.org/course", "https://example.org/notes"]
    plain = fields_from_form(_form())
    assert set(plain) == {"title", "summary", "license", "privacy_level", "attribution"}


@pytest.mark.parametrize(
    ("change", "says"),
    [
        ({"license": "  "}, "License is required"),
        ({"privacy_level": ""}, "Privacy level is required"),
        ({"title": ""}, "Title is required"),
        ({"summary": ""}, "Summary is required"),
        ({"contributors": "", "ai_contributions": "Copilot: wrote it"}, "Contributors is required"),
        ({"source_links": "example.org"}, "Line 1 of Source links"),
        ({"license_url": "ftp://x"}, "license link"),
        ({"privacy_level": "secret"}, "not a KNOBE privacy label"),
    ],
)
def test_nothing_about_rights_or_authorship_is_filled_in(change: dict, says: str) -> None:
    with pytest.raises(KnobeAuthoringError, match=says):
        build_from_form(_form(**change), BODY, today=DAY)


def test_the_title_comes_from_the_first_heading() -> None:
    assert default_title("intro\n## Branches ##\n# Later", "notes") == "Branches"
    assert default_title("no heading here", "notes") == "notes"


def test_file_names_are_knobe_names() -> None:
    assert suggested_file_name('Lesson 3: "Branches"?') == "Lesson 3 Branches.knobe.md"
    assert suggested_file_name("...") == "Untitled.knobe.md"
    assert knobe_destination(Path("d/notes")) == Path("d/notes.knobe.md")
    assert knobe_destination(Path("d/notes.md")) == Path("d/notes.knobe.md")
    assert knobe_destination(Path("d/Notes.KNOBE.md")) == Path("d/Notes.KNOBE.md")


# -- building, reviewing and writing ------------------------------------------- #


def test_an_export_seals_the_text_exactly_as_written() -> None:
    knobe = build_from_form(_form(), BODY, today=DAY)
    assert knobe.report.integrity == "verified" and knobe.report.body == "match"
    assert BODY in knobe.text  # written as given: the two trailing spaces survive
    assert knobe.payload["content_type"] == "original"
    assert knobe.payload["created_date"] == "2026-12-25"


def test_an_empty_document_is_still_sealed() -> None:
    knobe = build_from_form(_form(), "", today=DAY)
    assert knobe.report.body == "match" and "body_hash" in knobe.payload


def test_a_marker_line_in_the_text_is_refused_with_its_line() -> None:
    with pytest.raises(KnobeAuthoringError, match="Line 2"):
        build_from_form(_form(), "intro\n-----BEGIN KNOBE B64-----\n", today=DAY)


def test_the_review_shows_the_destination_and_every_value(tmp_path: Path) -> None:
    knobe = build_from_form(_form(consent_notes="Agreed."), BODY, today=DAY)
    target = tmp_path / "Lesson 3.knobe.md"
    text = review_text(knobe, target, exists=False)
    assert f"Destination: {target}" in text and "This is a new file." in text
    assert "does not lock the file" in text
    for value in ("Ada Example", "CC BY 4.0", "public", "Agreed.", knobe.payload_hash):
        assert value in text
    assert "Saving replaces it" in review_text(knobe, target, exists=True)


def test_writing_verifies_the_bytes_on_disk(tmp_path: Path) -> None:
    knobe = build_from_form(_form(), BODY, today=DAY)
    target = tmp_path / "lesson.knobe.md"
    write_knobe_file(target, knobe)
    assert target.read_bytes() == knobe.data
    opened = read_knobe(target)
    assert opened.report.integrity == "verified" and opened.text == BODY
    assert list(tmp_path.iterdir()) == [target]  # no temporary file left behind
    sentence = written_sentence(knobe, target, adaptation=False)
    assert sentence.startswith("Saved the KNOBE file lesson.knobe.md")
    assert "Metadata and document text verified." in sentence


def test_a_failed_write_leaves_the_existing_file(tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "lesson.knobe.md"
    target.write_bytes(b"what was there")
    knobe = build_from_form(_form(), BODY, today=DAY)

    def broken(_src: object, _dst: object) -> None:
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(os, "replace", broken)
    with pytest.raises(PermissionError):
        write_knobe_file(target, knobe)
    assert target.read_bytes() == b"what was there"
    assert list(tmp_path.iterdir()) == [target]


def test_bytes_that_read_back_wrong_are_never_put_in_place(tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "lesson.knobe.md"
    knobe = build_from_form(_form(), BODY, today=DAY)
    real = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda self: real(self).replace(b"branch", b"BRANCH"))
    with pytest.raises(KnobeAuthoringError, match="did not match"):
        write_knobe_file(target, knobe)
    assert not target.exists() and list(tmp_path.iterdir()) == []


# -- adaptations ----------------------------------------------------------------- #


def test_an_adaptation_form_shows_the_source_terms_and_copies_no_rights() -> None:
    source = inspect_bytes(SOURCE.read_bytes())
    form = form_for_adaptation(source)
    assert form.license == "" and form.privacy_level == ""
    assert "David Kyle" in form.contributors
    assert form.title.endswith("(adaptation)")
    terms = source_terms_text(source, name=SOURCE.name)
    assert "License: CC BY 4.0" in terms and "neither is copied for you" in terms


def test_an_adaptation_links_to_its_verified_source() -> None:
    source = inspect_bytes(SOURCE.read_bytes())
    form = _form(
        adaptation_type="simplification",
        adaptation_contributor="Ada Example",
        adaptation_note="Plain language; the hash rule is left out.",
        review_date="2026-12-24",
    )
    knobe = build_from_form(form, "# Plain\n\nShort.\n", source=source, today=DAY)
    assert knobe.payload["content_type"] == "adaptation"
    [parent] = knobe.payload["parents"]
    assert parent["payload_hash"] == source.stored_hash
    assert parent["relationship"] == "adaptation_of"
    [record] = knobe.payload["accessibility"]
    assert record["adaptation_type"] == "simplification"
    assert record["note"] == "Plain language; the hash rule is left out."
    assert record["review_date"] == "2026-12-24"
    assert knobe.report.integrity == "verified"


@pytest.mark.parametrize(
    ("change", "says"),
    [
        ({"adaptation_type": ""}, "kind of adaptation"),
        ({"adaptation_note": " "}, "what changed"),
        ({"adaptation_contributor": ""}, "Who made the adaptation"),
        ({"review_date": "Dec 24"}, "year-month-day"),
    ],
)
def test_an_adaptation_states_what_changed(change: dict, says: str) -> None:
    source = inspect_bytes(SOURCE.read_bytes())
    values = {
        "adaptation_type": "glossary",
        "adaptation_contributor": "Ada",
        "adaptation_note": "Terms only.",
        **change,
    }
    with pytest.raises(KnobeAuthoringError, match=f"(?i){says}"):
        build_from_form(_form(**values), "x\n", source=source, today=DAY)


def test_a_source_with_changed_text_needs_acknowledgement() -> None:
    source = inspect_bytes((FIXTURES / "vectors" / "body-modified.knobe.md").read_bytes())
    form = _form(adaptation_type="glossary", adaptation_contributor="Ada", adaptation_note="x")
    with pytest.raises(KnobeAuthoringError, match="Confirm that you have read this"):
        build_from_form(form, "x\n", source=source, today=DAY)
    knobe = build_from_form(replace(form, acknowledged=True), "x\n", source=source, today=DAY)
    assert knobe.payload["parents"][0]["payload_hash"] == source.stored_hash


def test_a_failed_source_is_never_presented_as_lineage() -> None:
    source = inspect_bytes((FIXTURES / "vectors" / "payload-modified.knobe.md").read_bytes())
    assert not source.can_be_parent
    form = _form(adaptation_type="glossary", adaptation_contributor="Ada", adaptation_note="x")
    with pytest.raises(KnobeAuthoringError, match="cannot be the verified source"):
        build_from_form(form, "x\n", source=source, today=DAY)


# -- the cross-check ------------------------------------------------------------- #


def _independent_verdict(data: bytes) -> tuple[bool, bool]:
    """(payload seal matches, body seal matches), from the v1 rules alone."""
    text = data.decode("utf-8")
    begin, end = "-----BEGIN KNOBE B64-----", "-----END KNOBE B64-----"
    lines = text.split("\n")
    start, stop = lines.index(begin), lines.index(end)
    encoded = "".join(lines[start + 1 : stop])
    payload = json.loads(base64.b64decode(encoded, validate=True).decode("utf-8"))

    def nfc(value: object) -> object:
        if isinstance(value, str):
            return unicodedata.normalize("NFC", value)
        if isinstance(value, dict):
            return {unicodedata.normalize("NFC", k): nfc(v) for k, v in value.items()}
        if isinstance(value, list):
            return [nfc(v) for v in value]
        return value

    unsealed = {k: v for k, v in payload.items() if k != "payload_hash"}
    canonical = json.dumps(nfc(unsealed), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    payload_ok = hashlib.sha256(canonical.encode("utf-8")).hexdigest() == payload["payload_hash"]
    head = "\n".join(lines[:start])
    assert head.startswith("---\n")
    body = head[head.index("\n---\n", 3) + len("\n---\n") :]
    body = body.strip().replace("\r\n", "\n").replace("\r", "\n")
    normalized = "\n".join(line.rstrip(" \t") for line in body.split("\n"))
    body_ok = hashlib.sha256(normalized.encode("utf-8")).hexdigest() == payload["body_hash"]
    return payload_ok, body_ok


@pytest.mark.parametrize(
    "body", [BODY, "", "Ünïcödé, an emoji \U0001f600 and é combining.\n", "a\r\nb\r\n"]
)
def test_quill_made_files_verify_by_the_rules_alone(body: str) -> None:
    original = build_from_form(_form(title="Café ́notes"), body, today=DAY)
    assert _independent_verdict(original.data) == (True, True)
    source = inspect_bytes(SOURCE.read_bytes())
    adapted = build_from_form(
        _form(
            adaptation_type="narration-script",
            adaptation_contributor="Ada",
            adaptation_note="Written to be read aloud.",
        ),
        body,
        source=source,
        today=DAY,
    )
    assert _independent_verdict(adapted.data) == (True, True)


def test_the_independent_check_agrees_with_the_upstream_vectors() -> None:
    """The check above is itself held to two published verdicts."""
    assert _independent_verdict((FIXTURES / "vectors" / "full-valid.knobe.md").read_bytes()) == (
        True,
        True,
    )
    assert (
        _independent_verdict((FIXTURES / "vectors" / "body-modified.knobe.md").read_bytes())[1]
        is False
    )
