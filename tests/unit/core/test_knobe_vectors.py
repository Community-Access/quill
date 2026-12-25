"""The shared KNOBE verifier against the upstream v1 vectors (#4155).

Expected results are transcribed from the upstream READMEs at the pinned
commit (``tests/unit/core/fixtures/knobe/README.md``). Reproducing the nine
core results is the upstream bar for "canonically compatible"; the adversarial
and interpretation sets hold the verifier to the published errata as well.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

from quill.core.knobe import inspect_bytes, integrity_sentence
from quill.core.knobe import verify as verify_mod

FIXTURES = Path(__file__).parent / "fixtures" / "knobe"
VECTORS = FIXTURES / "vectors"

# (file, status, body_verified, conformance)
CORE = [
    ("minimal-valid", "verified", "omitted", "valid"),
    ("full-valid", "verified", "yes", "valid"),
    ("body-modified", "verified-body-modified", "modified", "valid"),
    ("payload-modified", "failed", "omitted", "valid"),
    ("unreadable", "unreadable", "omitted", "invalid"),
    ("unicode-valid", "verified", "yes", "valid"),
    ("numeric-violation", "verified", "yes", "invalid"),
    ("omitted-body-hash", "verified", "omitted", "valid"),
    ("multi-block", "verified", "omitted", "warnings"),
]
ADVERSARIAL = [
    ("bad-attribution-sources-type", "verified", "omitted", "invalid"),
    ("bad-body-hash-format", "verified-body-modified", "modified", "invalid"),
    ("bad-created-date", "verified", "omitted", "invalid"),
    ("bidi-title", "failed", "omitted", "invalid"),
    ("bigint-payload", "failed", "omitted", "invalid"),
    ("control-character-title", "verified", "omitted", "valid"),
    ("duplicate-key", "unreadable", "omitted", "invalid"),
    ("float-overflow", "unreadable", "omitted", "invalid"),
    ("lone-surrogate", "unreadable", "omitted", "invalid"),
    ("multi-block-warning", "verified", "omitted", "warnings"),
    ("nested-payload-hash", "verified", "omitted", "valid"),
    ("nfc-key-collision", "unreadable", "omitted", "invalid"),
    ("no-frontmatter-valid-payload", "verified", "omitted", "invalid"),
    ("null-payload-hash", "failed", "omitted", "invalid"),
    ("payload-array", "unreadable", "omitted", "invalid"),
    ("spec-version-array", "unreadable", "omitted", "invalid"),
    ("unsupported-spec-version", "unreadable", "omitted", "invalid"),
]
INTERPRETATION = [
    ("boolean-null-values", "verified", "omitted", "valid"),
    ("spec-version-frontmatter-mismatch", "verified", "omitted", "warnings"),
    ("begin-marker-mid-line", "verified", "yes", "valid"),
    ("base64-unpadded", "unreadable", "omitted", "invalid"),
    ("attribution-missing", "verified", "omitted", "invalid"),
    ("astral-unicode-literal", "verified", "omitted", "valid"),
    ("nel-block-whitespace", "unreadable", "omitted", "invalid"),
]
ALL = (
    [("", *row) for row in CORE]
    + [("adversarial", *row) for row in ADVERSARIAL]
    + [("interpretation", *row) for row in INTERPRETATION]
)


def _read(folder: str, name: str) -> bytes:
    return (VECTORS / folder / f"{name}.knobe.md").read_bytes()


def test_every_published_vector_has_an_expected_result() -> None:
    on_disk = {p.relative_to(VECTORS).as_posix() for p in VECTORS.rglob("*.knobe.md")}
    listed = {f"{folder}/{name}.knobe.md".lstrip("/") for folder, name, *_ in ALL}
    assert on_disk == listed
    assert len(CORE) == 9 and len(ADVERSARIAL) == 17 and len(INTERPRETATION) == 7


@pytest.mark.parametrize(("folder", "name", "status", "body", "conformance"), ALL)
def test_vector_verdict(folder: str, name: str, status: str, body: str, conformance: str) -> None:
    report = inspect_bytes(_read(folder, name))
    assert (report.state, report.body_verified, report.conformance) == (status, body, conformance)
    assert integrity_sentence(report)  # every outcome has words


def test_the_upstream_sample_verifies_with_its_text() -> None:
    report = inspect_bytes((FIXTURES / "knobe-demo.knobe.md").read_bytes())
    assert (report.integrity, report.body, report.conformance) == ("verified", "match", "valid")
    assert report.payload is not None and report.payload["title"] == "A KNOBE you can test"
    assert report.body_text is not None
    assert "BEGIN KNOBE" not in report.body_text  # the payload stays out of the reading flow
    assert not report.body_text.lstrip().startswith("---")  # and so does the frontmatter
    assert integrity_sentence(report) == "Metadata and document text verified."


def test_the_three_dimensions_are_reported_independently() -> None:
    numeric = inspect_bytes(_read("", "numeric-violation"))
    assert (numeric.integrity, numeric.body, numeric.conformance) == (
        "verified",
        "match",
        "invalid",
    )
    assert integrity_sentence(numeric) == (
        "Metadata seal matches. File format is invalid. Document text verified."
    )
    assert not numeric.can_be_parent  # a nonconforming source is never verified lineage

    tampered = inspect_bytes(_read("", "payload-modified"))
    assert (tampered.integrity, tampered.conformance) == ("failed", "valid")  # erratum E4
    assert tampered.payload is not None and not tampered.payload_trusted
    assert integrity_sentence(tampered) == "Metadata seal does not match. Document text unchecked."

    modified = inspect_bytes(_read("", "body-modified"))
    assert integrity_sentence(modified) == (
        "Metadata verified. Document text differs from its seal."
    )
    omitted = inspect_bytes(_read("", "omitted-body-hash"))
    assert omitted.body == "no_seal"
    assert integrity_sentence(omitted) == "Metadata verified. No document text seal."


def test_multiple_blocks_name_the_block_and_withhold_the_body() -> None:
    report = inspect_bytes(_read("", "multi-block"))
    assert (report.block_count, report.block_used) == (2, 2)
    assert report.body == "unchecked" and report.body_text is None  # original view only
    assert integrity_sentence(report) == (
        "Multiple metadata blocks. Checked block 2 of 2. Metadata verified. "
        "Document text unchecked."
    )
    assert any("multiple payload blocks" in issue for issue in report.issues)


def test_unreadable_files_keep_their_original_and_say_why() -> None:
    version = inspect_bytes(_read("adversarial", "unsupported-spec-version"))
    assert version.unsupported_version == "2.0"
    assert "version 2.0" in integrity_sentence(version)
    assert version.original_text is not None and not version.can_be_parent

    broken = inspect_bytes(_read("", "unreadable"))
    assert broken.original_text is not None
    assert integrity_sentence(broken).endswith("Nothing was verified.")

    binary = inspect_bytes(b"\xff\xfe not text")
    assert binary.integrity == "unreadable" and binary.original_text is None

    plain = inspect_bytes(b"# Just Markdown\n\nNo seal here.\n")
    assert plain.block_count == 0
    assert integrity_sentence(plain).startswith("No KNOBE metadata was found")


def test_sealed_spec_version_outranks_the_frontmatter() -> None:
    report = inspect_bytes(_read("interpretation", "spec-version-frontmatter-mismatch"))
    assert report.payload is not None and report.payload["spec_version"] == "1.0"
    assert report.frontmatter["spec_version"] == "1.1"
    assert report.issues == (
        "frontmatter spec_version '1.1' does not match sealed payload spec_version '1.0'",
    )


def test_a_missing_attribution_is_one_issue() -> None:
    report = inspect_bytes(_read("interpretation", "attribution-missing"))
    assert report.issues == ("required field missing: attribution",)  # erratum E9


# -- development checks named in #4155 ---------------------------------------


def test_crlf_at_the_payload_markers_is_not_a_block() -> None:
    """Upstream issue #32: the reference requires a bare LF after each marker.

    QUILL reads such a file as the reference does -- no payload block -- and
    keeps the original readable; QUILL's own output always uses LF.
    """
    lf = _read("", "minimal-valid")
    report = inspect_bytes(lf.replace(b"\n", b"\r\n"))
    assert report.integrity == "unreadable" and report.block_count == 0
    assert report.original_text is not None


def test_keys_sort_by_code_point_not_utf16_unit() -> None:
    """Upstream issue #53: U+FF5E must sort before U+1F600 in the canonical form."""
    canon = verify_mod.canonical_json({"\U0001f600": "b", "\uff5e": "a"})
    assert canon == '{"\uff5e":"a","\U0001f600":"b"}'


def test_canonical_form_is_nfc_literal_utf8_with_no_whitespace() -> None:
    canon = verify_mod.canonical_json({"b": ["e\u0301", True, None], "a": {"z": "1", "y": "\t"}})
    assert canon == '{"a":{"y":"\\t","z":"1"},"b":["\u00e9",true,null]}'


def test_the_unicode_database_version_is_recorded() -> None:
    """Upstream issue #33: NFC depends on the Unicode tables, so the version in
    use is on record. A file using a code point this version does not define is
    refused at authoring (test_knobe_author), not silently sealed."""
    major = int(unicodedata.unidata_version.split(".")[0])
    assert major >= 15, unicodedata.unidata_version


def test_proposed_e13_e14_are_not_adopted() -> None:
    """Upstream PR #52 proposes two further rulings. Until upstream publishes
    them, the adopted rule set is E1 to E12 and the pinned vectors: this fails
    when the fixture folder is re-pinned to a corpus that adds vectors, which
    is the moment to read the new rulings."""
    assert len(list(VECTORS.rglob("*.knobe.md"))) == 33


# -- limits ------------------------------------------------------------------


def test_an_oversized_file_is_refused_before_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verify_mod, "MAX_FILE_BYTES", 10)
    report = inspect_bytes(_read("", "minimal-valid"))
    assert report.integrity == "unreadable" and "larger than" in report.reason


def test_an_oversized_payload_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verify_mod, "MAX_PAYLOAD_BYTES", 10)
    report = inspect_bytes(_read("", "minimal-valid"))
    assert report.integrity == "unreadable" and "larger than" in report.reason
    assert report.original_text is not None


def test_deep_nesting_is_refused_without_a_traceback() -> None:
    import base64

    deep = "[" * 5000 + "]" * 5000
    block = base64.b64encode(deep.encode()).decode()
    head = '---\nspec_version: "1.0"\n---\nbody\n\n'
    data = f"{head}-----BEGIN KNOBE B64-----\n{block}\n-----END KNOBE B64-----\n"
    report = inspect_bytes(data.encode())
    assert report.integrity == "unreadable" and "nested too deeply" in report.reason


def test_diagnostics_and_values_are_bounded_and_escaped() -> None:
    assert verify_mod.safe_text("ok\u202egnikcol") == "ok\\u202egnikcol"
    assert verify_mod.safe_text("a\x1b[2Jb\n") == "a\\x1b[2Jb\\x0a"
    assert len(verify_mod.safe_text("x" * 5000)) <= verify_mod.MAX_DIAGNOSTIC_CHARS + 3
    report = inspect_bytes(_read("adversarial", "bidi-title"))
    assert all("\u202e" not in issue for issue in report.issues)
