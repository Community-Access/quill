"""Export as KNOBE and Save as KNOBE Adaptation: the form and the file (#4155).

What QUILL's two authoring commands share, kept free of wx so every rule is
tested without a window:

* :class:`KnobeForm` is what the author typed, as plain strings. Nothing in it
  has a default an author did not see: the license and the privacy label start
  empty and stay required (:mod:`quill.core.knobe.author` refuses them empty).
* :func:`build_from_form` turns a form into a finished, self-verified
  :class:`~quill.core.knobe.author.KnobeFile` -- a new original, or a linked
  adaptation of a verified source.
* :func:`review_text` is the review step: the exact destination and every
  value that will be written, before anything is.
* :func:`write_knobe_file` writes beside the destination, reads the bytes back,
  verifies them, and only then replaces the destination. A failure leaves the
  existing file as it was.

wx-free, strict-typed.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.knobe.author import (
    ADAPTATION_TYPES,
    KnobeAuthoringError,
    KnobeFile,
    create_knobe,
    derive_knobe,
    source_needs_acknowledgement,
)
from quill.core.knobe.describe import KNOBE_SUFFIX, integrity_sentence, provenance_text
from quill.core.knobe.verify import KnobeReport, inspect_bytes

__all__ = [
    "ADAPTATION_LABELS",
    "EXPORT_TITLE",
    "PRIVACY_LABELS",
    "PRIVACY_WARNING",
    "SAVE_ADAPTATION_TITLE",
    "KnobeForm",
    "build_from_form",
    "default_title",
    "fields_from_form",
    "form_for_adaptation",
    "knobe_destination",
    "review_text",
    "source_terms_text",
    "suggested_file_name",
    "written_sentence",
    "write_knobe_file",
]

EXPORT_TITLE = "Export as KNOBE"
SAVE_ADAPTATION_TITLE = "Save as KNOBE Adaptation"

#: The privacy labels, as stored and as shown. No row is chosen for the author.
PRIVACY_LABELS: tuple[tuple[str, str], ...] = (
    ("public", "Public: anyone may read it"),
    ("internal", "Internal: for the author's organization"),
    ("sensitive", "Sensitive: handle with care"),
    ("restricted", "Restricted: only the people it was meant for"),
)

#: The upstream adaptation types, as stored and as shown.
ADAPTATION_LABELS: tuple[tuple[str, str], ...] = tuple(
    (kind, kind.replace("-", " ").capitalize()) for kind in ADAPTATION_TYPES
)

PRIVACY_WARNING = (
    "The privacy label travels with the document as a request to whoever receives "
    "it. It does not lock the file or restrict who can open it."
)

_ISO_DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_HEADING = re.compile(r"^#{1,6}[ \t]+(.+?)[ \t#]*$")


@dataclass(frozen=True, slots=True)
class KnobeForm:
    """What the author typed, field by field, as text."""

    title: str = ""
    summary: str = ""
    #: One contributor a line: a name, or a name, a colon and what they did.
    contributors: str = ""
    #: One AI tool a line: the tool, a colon and what it did. Optional.
    ai_contributions: str = ""
    license: str = ""
    license_url: str = ""
    #: A key of :data:`PRIVACY_LABELS`, or empty when not chosen.
    privacy_level: str = ""
    use_conditions: str = ""
    consent_notes: str = ""
    fidelity_limits: str = ""
    #: One web address a line. Optional.
    source_links: str = ""
    # -- an adaptation only --
    adaptation_type: str = ""
    adaptation_contributor: str = ""
    adaptation_note: str = ""
    review_date: str = ""
    acknowledged: bool = False


def default_title(body: str, fallback: str) -> str:
    """The first Markdown heading of *body*, else *fallback*."""
    for line in body.splitlines()[:200]:
        match = _HEADING.match(line.strip())
        if match:
            return match.group(1).strip()
    return fallback


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _people(text: str, *, ai: bool) -> list[dict[str, Any]]:
    people: list[dict[str, Any]] = []
    for line in _lines(text):
        name, sep, did = line.partition(":")
        if not sep or not name.strip():
            name, did = line, ""
        entry: dict[str, Any] = {"author": name.strip()}
        if did.strip():
            entry["contribution"] = did.strip()
        if ai:
            entry["contribution"] = "AI assistance" + (f": {did.strip()}" if did.strip() else "")
            entry["rights_bearing"] = False
        people.append(entry)
    return people


def fields_from_form(form: KnobeForm) -> dict[str, Any]:
    """The payload fields *form* states. Raises :class:`KnobeAuthoringError`.

    Only what the author filled in is carried; an empty optional field is left
    out rather than written as an empty value.
    """
    if form.privacy_level and form.privacy_level not in dict(PRIVACY_LABELS):
        raise KnobeAuthoringError(f"{form.privacy_level} is not a KNOBE privacy label.")
    sources = _people(form.contributors, ai=False) + _people(form.ai_contributions, ai=True)
    fields: dict[str, Any] = {
        "title": form.title.strip(),
        "summary": " ".join(form.summary.split()),
        "license": form.license.strip(),
        "privacy_level": form.privacy_level,
        "attribution": {"sources": sources},
    }
    if not _lines(form.contributors):
        raise KnobeAuthoringError(
            "Contributors is required: at least one person or role who made this document. "
            "An AI tool is listed under AI tools, not instead of a person."
        )
    if form.license_url.strip():
        url = form.license_url.strip()
        if not url.lower().startswith(("http://", "https://")):
            raise KnobeAuthoringError(
                "The license link must be a web address starting with http:// or https://."
            )
        fields["license_url"] = url
    conditions: dict[str, str] = {}
    if form.use_conditions.strip():
        conditions["conditions"] = form.use_conditions.strip()
    if form.consent_notes.strip():
        conditions["consent_notes"] = form.consent_notes.strip()
    if conditions:
        fields["use_conditions"] = conditions
    if form.fidelity_limits.strip():
        fields["fidelity_limits"] = form.fidelity_limits.strip()
    links = _lines(form.source_links)
    for number, link in enumerate(links, 1):
        if not link.lower().startswith(("http://", "https://")) or " " in link:
            raise KnobeAuthoringError(
                f"Line {number} of Source links is not a web address starting with "
                "http:// or https://. Put one address on each line."
            )
    if links:
        fields["source_links"] = links
    return fields


def build_from_form(
    form: KnobeForm,
    body: str,
    *,
    source: KnobeReport | None = None,
    today: datetime.date | None = None,
) -> KnobeFile:
    """A finished file from *form* and *body*: an original, or an adaptation of *source*.

    Raises :class:`KnobeAuthoringError` with a sentence saying what to change.
    """
    fields = fields_from_form(form)
    if source is None:
        return create_knobe(fields, body, today=today)
    if form.adaptation_type not in ADAPTATION_TYPES:
        raise KnobeAuthoringError("Choose the kind of adaptation.")
    review_date = form.review_date.strip()
    if review_date and not _ISO_DATE.match(review_date):
        raise KnobeAuthoringError(
            "The review date must be written year-month-day, such as 2026-12-25, or left empty."
        )
    return derive_knobe(
        source,
        fields,
        body,
        adaptation_type=form.adaptation_type,
        contributor=form.adaptation_contributor,
        note=form.adaptation_note,
        review_date=review_date,
        acknowledged=form.acknowledged,
        today=today,
    )


def _declared(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if isinstance(value, dict):
        return "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in value.items())
    return str(value) if isinstance(value, (str, int)) and str(value) else ""


def source_terms_text(source: KnobeReport, *, name: str) -> str:
    """The source's own terms and status, shown before the author sets the adaptation's."""
    payload = source.payload or {}
    lines = [f"Source: {name}"]
    title = payload.get("title")
    if isinstance(title, str):
        lines.append(f"Title: {title}")
    for key, label in (
        ("license", "License"),
        ("privacy_level", "Privacy label"),
        ("use_conditions", "Use conditions"),
        ("fidelity_limits", "Fidelity limits"),
    ):
        value = _declared(payload, key)
        if value:
            lines.append(f"{label}: {value}")
    caution = source_needs_acknowledgement(source)
    lines.append(caution or "The source's metadata and document text are verified.")
    lines.append(
        "These are the source author's declarations. The adaptation states its own "
        "license and privacy label below; neither is copied for you."
    )
    return "\n".join(lines)


def form_for_adaptation(source: KnobeReport) -> KnobeForm:
    """A form prefilled from *source* for review: its contributors and its use conditions.

    The license and the privacy label are left empty: the adaptation's terms are
    the author's to state, after reading the source's.
    """
    payload = source.payload or {}
    people: list[str] = []
    attribution = payload.get("attribution")
    sources = attribution.get("sources") if isinstance(attribution, dict) else None
    for entry in sources if isinstance(sources, list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("author"), str):
            did = entry.get("contribution")
            people.append(entry["author"] + (f": {did}" if isinstance(did, str) and did else ""))
    conditions = payload.get("use_conditions")
    use = ""
    consent = ""
    if isinstance(conditions, str):
        use = conditions
    elif isinstance(conditions, dict):
        consent = str(conditions.get("consent_notes", "") or "")
        rest = {k: v for k, v in conditions.items() if k != "consent_notes"}
        if list(rest) == ["conditions"]:
            use = str(rest["conditions"])
        elif rest:
            use = "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in rest.items())
    title = payload.get("title")
    return KnobeForm(
        title=f"{title} (adaptation)" if isinstance(title, str) and title else "",
        contributors="\n".join(people),
        use_conditions=use,
        consent_notes=consent,
    )


def suggested_file_name(title: str, fallback: str = "Untitled") -> str:
    """A file name for *title* ending ``.knobe.md``, with no character Windows refuses."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", title).strip(" .")
    cleaned = " ".join(cleaned.split())[:80].strip(" .") or fallback
    return cleaned + KNOBE_SUFFIX


def knobe_destination(path: Path) -> Path:
    """*path* named as a KNOBE: ``notes`` and ``notes.md`` both become ``notes.knobe.md``."""
    name = path.name
    if name.lower().endswith(KNOBE_SUFFIX):
        return path
    if name.lower().endswith(".md"):
        name = name[:-3]
    return path.with_name(name + KNOBE_SUFFIX)


def review_text(knobe: KnobeFile, destination: Path, *, exists: bool) -> str:
    """Everything that will be written, and where, for the author to read first."""
    body = knobe.report.body_text or ""
    lines = [
        "REVIEW BEFORE SAVING",
        f"Destination: {destination}",
        (
            "A file with this name already exists. Saving replaces it."
            if exists
            else "This is a new file."
        ),
        "Nothing is saved until you choose Save. Cancel leaves your document as it is.",
        PRIVACY_WARNING,
        (
            f"Document text: {len(body.splitlines())} lines, {len(body)} characters, written "
            "exactly as it is in the editor and sealed so a reader can check it."
        ),
        "",
        "WHAT A READER WILL SEE",
        provenance_text(knobe.report, name=destination.name).rstrip("\n"),
        "",
        "THE SEALED RECORD, EXACTLY AS STORED (laid out for reading, before Base64 encoding)",
        json.dumps(knobe.payload, ensure_ascii=False, indent=2, sort_keys=True),
    ]
    return "\n".join(lines) + "\n"


def write_knobe_file(path: Path, knobe: KnobeFile) -> None:
    """Write *knobe* to *path*, verified, replacing any file there only at the end.

    The bytes go to a temporary file in the same folder, are read back and
    checked, and only then take the destination's place. Raises ``OSError`` or
    :class:`KnobeAuthoringError`; either way the destination is unchanged.
    """
    path = Path(path)
    data = knobe.data
    fd, raw = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=f".{uuid.uuid4().hex}.tmp", dir=path.parent
    )
    temp = Path(raw)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        written = temp.read_bytes()
        report = inspect_bytes(written)
        if (
            written != data
            or report.integrity != "verified"
            or report.body != knobe.report.body
            or report.stored_hash != knobe.payload_hash
        ):
            raise KnobeAuthoringError(
                "The file read back from the disk did not match what was sealed, so it "
                "was not saved. The existing file, if any, is unchanged."
            )
        os.replace(temp, path)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def written_sentence(knobe: KnobeFile, destination: Path, *, adaptation: bool) -> str:
    """What is said once the file is on disk."""
    kind = "the KNOBE adaptation" if adaptation else "the KNOBE file"
    return (
        f"Saved {kind} {destination.name} in {destination.parent.name or destination.parent}. "
        f"{integrity_sentence(knobe.report)} Your document is unchanged."
    )
