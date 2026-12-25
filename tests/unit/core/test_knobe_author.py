"""Creating a KNOBE and a linked adaptation (#4155).

Every file created here is checked with the upstream reference verifier's own
rules through ``inspect_bytes`` (which the vector tests hold to the reference),
and the tests cover what QUILL does differently from the upstream helpers on
purpose: nothing about rights is defaulted, the body is sealed even when empty,
and lineage is only ever claimed from a source that verified.
"""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

import pytest

from quill.core.knobe import (
    KnobeAuthoringError,
    ambiguous_body_line,
    create_knobe,
    derive_knobe,
    inspect_bytes,
    provenance_text,
    source_links,
    source_needs_acknowledgement,
)

FIXTURES = Path(__file__).parent / "fixtures" / "knobe"
DAY = datetime.date(2026, 12, 25)


def _fields(**extra: Any) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "title": "Lesson 3: Branches",
        "summary": "How to make and switch branches.",
        "license": "CC BY 4.0",
        "privacy_level": "public",
        "attribution": {"sources": [{"author": "Ada Example", "contribution": "author"}]},
    }
    fields.update(extra)
    return fields


def test_an_export_verifies_metadata_and_text() -> None:
    body = "# Branches\n\nA branch is a line of work.\n"
    made = create_knobe(_fields(), body, today=DAY)
    report = inspect_bytes(made.data)
    assert (report.integrity, report.body, report.conformance) == ("verified", "match", "valid")
    assert report.body_text is not None and report.body_text.strip() == body.strip()
    assert made.payload["created_date"] == "2026-12-25"
    assert made.payload["quarantine_status"] == "quarantine"
    assert made.payload["spec_version"] == "1.0"
    assert made.text.count("-----BEGIN KNOBE B64-----\n") == 1
    assert "\r" not in made.text.split("-----BEGIN KNOBE B64-----")[1]  # LF-delimited block
    assert made.text.startswith('---\ntitle: "Lesson 3: Branches"\nspec_version: "1.0"\n')


@pytest.mark.parametrize("missing", ["title", "summary", "license", "privacy_level", "attribution"])
def test_nothing_about_rights_or_authorship_is_filled_in(missing: str) -> None:
    fields = _fields()
    del fields[missing]
    with pytest.raises(KnobeAuthoringError):
        create_knobe(fields, "text", today=DAY)


def test_a_blank_license_is_not_a_license() -> None:
    with pytest.raises(KnobeAuthoringError, match="License is required"):
        create_knobe(_fields(license="  "), "text", today=DAY)


def test_an_unknown_privacy_label_is_refused_but_a_namespaced_one_is_kept() -> None:
    with pytest.raises(KnobeAuthoringError, match="privacy level"):
        create_knobe(_fields(privacy_level="secret"), "text", today=DAY)
    made = create_knobe(_fields(privacy_level="ext-course-only"), "text", today=DAY)
    assert made.report.integrity == "verified"


def test_an_empty_document_is_still_sealed_and_verifies() -> None:
    made = create_knobe(_fields(), "", today=DAY)
    assert "body_hash" in made.payload
    assert inspect_bytes(made.data).body == "match"


@pytest.mark.parametrize(
    "body",
    [
        "line one  \n\n\n   indented code\n\ttabbed\n",
        "windows\r\nline endings\r\n",
        "no trailing newline",
        "\n\nleading blank lines\n",
        "caf\u00e9 and cafe\u0301 and \U0001f600\n",
        "a rule\n\n---\n\nmore text\n",
        "mid-line -----BEGIN KNOBE B64----- is only text\n",
    ],
)
def test_whitespace_sensitive_text_is_kept_exactly(body: str) -> None:
    made = create_knobe(_fields(), body, today=DAY)
    report = inspect_bytes(made.data)
    assert report.body == "match"
    assert report.body_text is not None
    assert report.body_text.startswith(body)  # the author's bytes, not the normalized form
    assert report.body_text[len(body) :].strip() == ""


@pytest.mark.parametrize("marker", ["-----BEGIN KNOBE B64-----", "-----END KNOBE B64-----"])
def test_a_marker_line_in_the_document_is_refused_with_its_line(marker: str) -> None:
    body = f"intro\n\n{marker}\nmore\n"
    assert ambiguous_body_line(body) == 3
    with pytest.raises(KnobeAuthoringError, match="Line 3"):
        create_knobe(_fields(), body, today=DAY)


def test_numbers_become_strings_and_opaque_fields_survive() -> None:
    extra = {"assignment_context": {"week": 6, "ok": True, "notes": None, "tags": ["a", 2]}}
    made = create_knobe(_fields(**extra), "text", today=DAY)
    kept = inspect_bytes(made.data).payload
    assert kept is not None
    assert kept["assignment_context"] == {
        "week": "6",
        "ok": True,
        "notes": None,
        "tags": ["a", "2"],
    }
    assert inspect_bytes(made.data).conformance == "valid"


def test_an_undefined_character_is_refused() -> None:
    with pytest.raises(KnobeAuthoringError, match="U\\+0378"):
        create_knobe(_fields(title="bad \u0378 title"), "text", today=DAY)


def test_a_stale_seal_passed_in_is_never_reused() -> None:
    made = create_knobe(_fields(payload_hash="0" * 64, body_hash="1" * 64), "text", today=DAY)
    assert made.payload_hash != "0" * 64 and made.payload["body_hash"] != "1" * 64


# -- adaptations --------------------------------------------------------------


def _derive(source, **kwargs: Any):
    options: dict[str, Any] = {
        "adaptation_type": "simplification",
        "contributor": "Ben Example",
        "note": "Plain-language version. Omits the section on rebasing.",
        "today": DAY,
    }
    options.update(kwargs)
    fields = _fields(title="Lesson 3 in plain language", summary="A simpler version.")
    return derive_knobe(source, fields, "# Branches, simply\n", **options)


def test_an_adaptation_points_at_its_verified_parent() -> None:
    source_file = create_knobe(_fields(), "# Branches\n", today=DAY)
    source_before = source_file.data
    source = inspect_bytes(source_before)
    made = _derive(source, review_date="2026-12-26")
    report = inspect_bytes(made.data)
    assert (report.integrity, report.body, report.conformance) == ("verified", "match", "valid")
    payload = made.payload
    assert payload["content_type"] == "adaptation"
    assert payload["parents"] == [
        {
            "title": "Lesson 3: Branches",
            "payload_hash": source_file.payload_hash,
            "relationship": "adaptation_of",
        }
    ]
    [record] = payload["accessibility"]
    assert record["adapted_from"] == source_file.payload_hash
    assert record["adaptation_type"] == "simplification"
    assert record["review_date"] == "2026-12-26"
    [change] = payload["transformation_history"]
    assert change["who"] == "Ben Example" and change["date"] == "2026-12-25"
    assert change["parent_hashes"] == [source_file.payload_hash]
    assert source_file.data == source_before  # the source is never touched
    shown = provenance_text(report)
    assert "Omits the section on rebasing." in shown
    assert source_file.payload_hash in shown


def test_the_sources_terms_do_not_cross_over_unasked() -> None:
    source = inspect_bytes(
        create_knobe(
            _fields(license="All rights reserved", privacy_level="internal"), "x", today=DAY
        ).data
    )
    made = _derive(source)
    assert made.payload["license"] == "CC BY 4.0"  # the adapter's own stated terms
    assert made.payload["privacy_level"] == "public"


@pytest.mark.parametrize("vector", ["payload-modified", "numeric-violation", "unreadable"])
def test_a_failed_or_nonconforming_source_is_never_verified_lineage(vector: str) -> None:
    source = inspect_bytes((FIXTURES / "vectors" / f"{vector}.knobe.md").read_bytes())
    with pytest.raises(KnobeAuthoringError, match="cannot be the verified source"):
        _derive(source, acknowledged=True)


@pytest.mark.parametrize("vector", ["body-modified", "omitted-body-hash", "multi-block"])
def test_a_source_whose_text_is_not_established_needs_acknowledgement(vector: str) -> None:
    source = inspect_bytes((FIXTURES / "vectors" / f"{vector}.knobe.md").read_bytes())
    assert source_needs_acknowledgement(source)
    with pytest.raises(KnobeAuthoringError, match="Confirm that you have read this"):
        _derive(source)
    made = _derive(source, acknowledged=True)
    assert made.payload["parents"][0]["payload_hash"] == source.stored_hash


def test_a_matching_source_needs_no_acknowledgement() -> None:
    source = inspect_bytes((FIXTURES / "knobe-demo.knobe.md").read_bytes())
    assert source_needs_acknowledgement(source) == ""
    assert _derive(source).report.integrity == "verified"


@pytest.mark.parametrize("blank", ["adaptation_type", "contributor", "note"])
def test_an_adaptation_must_say_what_who_and_what_changed(blank: str) -> None:
    source = inspect_bytes((FIXTURES / "knobe-demo.knobe.md").read_bytes())
    with pytest.raises(KnobeAuthoringError, match="is required"):
        _derive(source, **{blank: "  "})


# -- what the reader is shown --------------------------------------------------


def test_provenance_text_shows_the_upstream_adaptation_record() -> None:
    report = inspect_bytes((FIXTURES / "knobe-v1-plain-language-summary.knobe.md").read_bytes())
    assert report.integrity == "verified"
    shown = provenance_text(report, name="summary.knobe.md")
    for expected in (
        "INTEGRITY",
        "CONTRIBUTORS AND SOURCES (declared)",
        "David Kyle",
        "License: CC BY 4.0",
        "Privacy label: public",
        "FIDELITY LIMITS",
        "ADAPTATION AND HISTORY",
        "Adaptation type: simplification",
        "UNSEALED FRONTMATTER",
        "It does not prove who wrote it",
    ):
        assert expected in shown, expected
    assert "BEGIN KNOBE" not in shown


def test_an_unverified_record_is_labelled_unverified() -> None:
    report = inspect_bytes((FIXTURES / "vectors" / "payload-modified.knobe.md").read_bytes())
    shown = provenance_text(report)
    assert "UNVERIFIED." in shown and "Metadata seal does not match." in shown


def test_a_crafted_title_cannot_fake_a_line_of_the_report() -> None:
    path = FIXTURES / "vectors" / "adversarial" / "control-character-title.knobe.md"
    shown = provenance_text(inspect_bytes(path.read_bytes()))
    assert "\x1b" not in shown
    lines = shown.splitlines()
    assert not any(line.startswith("status:") for line in lines)  # the spoofed line
    sealed_title = next(line for line in lines if line.startswith("Title:"))
    assert r"\x1b" in sealed_title and r"\x0astatus:" in sealed_title


def test_links_are_listed_for_explicit_opening_only() -> None:
    report = inspect_bytes((FIXTURES / "knobe-v1-plain-language-summary.knobe.md").read_bytes())
    urls = [url for _label, url in source_links(report)]
    assert "https://knobe.org/white-paper" in urls
    assert all(url.startswith(("http://", "https://")) for url in urls)
    made = create_knobe(_fields(canonical_url="javascript:alert(1)", see="file:///c:/x"), "t")
    assert source_links(inspect_bytes(made.data)) == []
