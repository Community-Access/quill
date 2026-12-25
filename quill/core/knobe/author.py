"""Create a KNOBE v1 file, or a linked adaptation of one (#4155).

Two operations, both pure: text and fields in, the complete ``.knobe.md`` text
out, already checked with :func:`quill.core.knobe.verify.inspect_bytes`. A file
that would not verify is never returned.

What differs from the upstream ``createKnobe`` / ``transformKnobe`` helpers,
on purpose:

* **Nothing about rights is defaulted.** Upstream fills ``CC BY 4.0`` and
  ``public`` when the caller says nothing. Here a missing license, privacy
  level or author is an error: a public release or a Creative Commons grant is
  never inferred from an empty field.
* **The body is sealed even when it is empty**, so "the document text was
  empty when sealed" is itself checkable.
* **The body is written as it was given.** Normalization is applied only to
  compute its hash.
* **A body that would make the file ambiguous is refused** -- a line that is
  exactly a payload marker -- with the line number, so the author can find it.
* **An adaptation links only to a source that verified and conforms**, and a
  source whose own text is modified or unchecked needs the author's explicit
  acknowledgement first.

The payload is one LF-delimited Base64 block, stored in canonical form.
wx-free, strict-typed.
"""

from __future__ import annotations

import base64
import datetime
import hashlib
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.knobe.verify import (
    BEGIN_MARKER,
    CANONICAL_VOCAB,
    END_MARKER,
    KnobeReport,
    canonical_json,
    inspect_bytes,
    normalize_body,
    payload_hash_of,
)

__all__ = [
    "ADAPTATION_TYPES",
    "KnobeAuthoringError",
    "KnobeFile",
    "adaptation_fields",
    "ambiguous_body_line",
    "create_knobe",
    "derive_knobe",
    "source_needs_acknowledgement",
]

#: Adaptation types named by the upstream Accessibility Adaptation Profile.
ADAPTATION_TYPES: tuple[str, ...] = (
    "simplification",
    "narration-script",
    "glossary",
    "concept-map",
    "scaffold",
    "alternative-explanation",
)

_AUTHOR_MUST_STATE = ("title", "summary", "license", "privacy_level")
_BASE64_WIDTH = 76


class KnobeAuthoringError(CodedError):
    """The file cannot be created as asked; the message says what to change."""

    code = "QUILL-KNOBE-AUTHOR-REFUSED"


@dataclass(frozen=True, slots=True)
class KnobeFile:
    """A finished file: its text, its sealed payload and its own verification."""

    text: str
    payload: dict[str, Any]
    payload_hash: str
    report: KnobeReport

    @property
    def data(self) -> bytes:
        """The bytes to write: UTF-8, exactly as verified."""
        return self.text.encode("utf-8")


def ambiguous_body_line(body: str) -> int | None:
    """The 1-based line of *body* that is exactly a payload marker, if any.

    Such a line would read as a second metadata block, or end the real one
    early, so a file containing it cannot be told apart from a tampered one.
    """
    for number, line in enumerate(body.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        if line in (BEGIN_MARKER, END_MARKER):
            return number
    return None


def _normalize(value: Any, where: str) -> Any:
    """NFC keys and strings, numbers as strings (spec section 5), no unknown characters."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        for ch in value:
            if unicodedata.category(ch) == "Cn":
                # NFC of an unassigned code point can change in a later Unicode
                # version, so two verifiers could disagree about the seal
                # (upstream issue #33).
                raise KnobeAuthoringError(
                    f"{where} contains U+{ord(ch):04X}, a character this version of "
                    "Unicode does not define, so other programs could disagree about "
                    "the seal. Remove it and try again."
                )
            if 0xD800 <= ord(ch) <= 0xDFFF:
                raise KnobeAuthoringError(f"{where} contains a character that cannot be saved.")
        return unicodedata.normalize("NFC", value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        raise KnobeAuthoringError(f"{where} is a decimal number; write it as text instead.")
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key, item in value.items():
            name = _normalize(str(key), where)
            if name in out:
                raise KnobeAuthoringError(f"{where} names {name} twice.")
            out[name] = _normalize(item, f"{where}.{name}" if where else name)
        return out
    if isinstance(value, (list, tuple)):
        return [_normalize(item, f"{where}[{index}]") for index, item in enumerate(value)]
    raise KnobeAuthoringError(f"{where} holds a value that cannot be stored.")


def _yaml_quote(value: str) -> str:
    one_line = " ".join(value.split())
    return '"' + one_line.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _wrap_base64(text: str) -> str:
    encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
    return "\n".join(
        encoded[index : index + _BASE64_WIDTH] for index in range(0, len(encoded), _BASE64_WIDTH)
    )


def _check_author_fields(payload: dict[str, Any]) -> None:
    for name in _AUTHOR_MUST_STATE:
        value = payload.get(name)
        if not isinstance(value, str) or not value.strip():
            raise KnobeAuthoringError(
                f"{name.replace('_', ' ').capitalize()} is required and is never filled in for you."
            )
    attribution = payload.get("attribution")
    sources = attribution.get("sources") if isinstance(attribution, dict) else None
    if not isinstance(sources, list) or not sources:
        raise KnobeAuthoringError("At least one contributor is required for attribution.")
    for source in sources:
        if not isinstance(source, dict) or not str(source.get("author", "")).strip():
            raise KnobeAuthoringError("Every contributor needs a name or a role.")


def create_knobe(
    fields: Mapping[str, Any],
    body: str,
    *,
    today: datetime.date | None = None,
    seal_body: bool = True,
) -> KnobeFile:
    """Build and verify a v1 file from the author's *fields* and Markdown *body*.

    *fields* must state ``title``, ``summary``, ``license``, ``privacy_level``
    and ``attribution`` (with at least one named source). ``content_type``
    defaults to ``original``, ``created_date`` to today, ``quarantine_status``
    to ``quarantine`` (the protocol's posture for new content, and a
    declaration, not a verdict) and ``identity_status`` to ``declared``. Every
    other field is carried as given. Raises :class:`KnobeAuthoringError`.
    """
    line = ambiguous_body_line(body)
    if line is not None:
        raise KnobeAuthoringError(
            f"Line {line} of the document is exactly a KNOBE metadata marker, so the "
            "exported file could not be told apart from a damaged one. Change or indent "
            "that line and export again. Nothing was saved."
        )
    payload = _normalize(
        {k: v for k, v in fields.items() if k not in ("payload_hash", "body_hash")}, ""
    )
    payload["spec_version"] = "1.0"
    payload.setdefault("content_type", "original")
    payload.setdefault("created_date", (today or datetime.date.today()).isoformat())
    payload.setdefault("quarantine_status", "quarantine")
    payload.setdefault("identity_status", "declared")
    _check_author_fields(payload)
    for name, allowed in CANONICAL_VOCAB.items():
        value = payload.get(name)
        if isinstance(value, str) and value not in allowed and ":" not in value:
            if not value.startswith("ext-"):
                raise KnobeAuthoringError(
                    f"{value} is not a KNOBE {name.replace('_', ' ')}. Choose one of: "
                    + ", ".join(sorted(allowed))
                    + "."
                )
    if seal_body:
        payload["body_hash"] = hashlib.sha256(normalize_body(body).encode("utf-8")).hexdigest()
    payload_hash = payload_hash_of(payload)
    payload["payload_hash"] = payload_hash

    frontmatter = "\n".join([
        "---",
        f"title: {_yaml_quote(payload['title'])}",
        f"spec_version: {_yaml_quote(payload['spec_version'])}",
        f"content_type: {_yaml_quote(payload['content_type'])}",
        f"license: {_yaml_quote(payload['license'])}",
        f"created_date: {_yaml_quote(payload['created_date'])}",
        "---",
    ])
    body_section = body if body.endswith(("\n", "\r")) or not body else body + "\n"
    text = (
        frontmatter
        + "\n"
        + body_section
        + "\n"
        + BEGIN_MARKER
        + "\n"
        + _wrap_base64(canonical_json(payload))
        + "\n"
        + END_MARKER
        + "\n"
    )
    report = inspect_bytes(text.encode("utf-8"))
    body_ok = report.body == ("match" if seal_body else "no_seal")
    if (
        report.integrity != "verified"
        or not body_ok
        or report.conformance == "invalid"
        or report.stored_hash != payload_hash
    ):
        detail = "; ".join(report.issues) or report.reason or report.body_reason
        raise KnobeAuthoringError(
            "The file did not pass its own check, so nothing was saved. " + detail
        )
    return KnobeFile(text=text, payload=payload, payload_hash=payload_hash, report=report)


def source_needs_acknowledgement(source: KnobeReport) -> str:
    """Why the author must acknowledge the source's text before linking to it.

    Empty when the source's text matched its seal. Otherwise a sentence saying
    what is not established -- the metadata verified, the words did not.
    """
    if source.body == "match":
        return ""
    if source.body == "mismatch":
        return (
            "The source's metadata is verified, but its document text differs from "
            "what was sealed. The adaptation will link to the sealed record, not to "
            "the text you are reading."
        )
    if source.body == "no_seal":
        return (
            "The source's metadata is verified, but it carries no seal for its "
            "document text, so the text you are adapting cannot be checked."
        )
    return "The source's metadata is verified, but its document text was not checked. " + (
        source.body_reason
    )


def adaptation_fields(
    source: KnobeReport,
    *,
    adaptation_type: str,
    contributor: str,
    note: str,
    date: str,
    review_date: str = "",
) -> dict[str, Any]:
    """The lineage fields a linked adaptation of *source* carries.

    ``parents`` names the source by its verified payload hash, ``accessibility``
    records the adaptation, and ``transformation_history`` says who changed
    what and when. Only the source's title crosses over; its license, privacy
    level and attribution describe the source and are the author's to restate.
    """
    if not source.can_be_parent or source.payload is None or not source.stored_hash:
        raise KnobeAuthoringError(
            "This file cannot be the verified source of an adaptation: "
            + (source.reason or "its metadata seal does not match or its format is invalid")
            + ". You can still credit it by hand as an ordinary source."
        )
    title = source.payload.get("title")
    parent: dict[str, Any] = {
        "title": title if isinstance(title, str) else "Untitled",
        "payload_hash": source.stored_hash,
        "relationship": "adaptation_of",
    }
    for extra in ("id", "canonical_url"):
        value = source.payload.get(extra)
        if isinstance(value, str) and value:
            parent[extra] = value
    record: dict[str, Any] = {
        "adaptation_type": adaptation_type,
        "adaptation_contributor": contributor,
        "adapted_from": source.stored_hash,
        "note": note,
    }
    if review_date:
        record["review_date"] = review_date
    return {
        "content_type": "adaptation",
        "parents": [parent],
        "accessibility": [record],
        "transformation_history": [
            {
                "date": date,
                "who": contributor,
                "strategy": "adaptation",
                "notes": note,
                "parent_hashes": [source.stored_hash],
            }
        ],
    }


def derive_knobe(
    source: KnobeReport,
    fields: Mapping[str, Any],
    body: str,
    *,
    adaptation_type: str,
    contributor: str,
    note: str,
    review_date: str = "",
    acknowledged: bool = False,
    today: datetime.date | None = None,
) -> KnobeFile:
    """Create a separate file that is a linked adaptation of *source*.

    The source file is never touched. *fields* are the adaptation's own terms
    (title, summary, license, privacy level, attribution, and anything else).
    """
    for label, value in (
        ("The kind of adaptation", adaptation_type),
        ("Who made the adaptation", contributor),
        ("A description of what changed or was left out", note),
    ):
        if not value.strip():
            raise KnobeAuthoringError(f"{label} is required.")
    lineage = adaptation_fields(
        source,
        adaptation_type=adaptation_type.strip(),
        contributor=contributor.strip(),
        note=note.strip(),
        date=(today or datetime.date.today()).isoformat(),
        review_date=review_date.strip(),
    )
    caution = source_needs_acknowledgement(source)
    if caution and not acknowledged:
        raise KnobeAuthoringError(caution + " Confirm that you have read this to continue.")
    merged = {**fields, **lineage}
    return create_knobe(merged, body, today=today)
