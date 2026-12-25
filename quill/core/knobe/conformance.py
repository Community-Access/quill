"""KNOBE v1 conformance: is the decoded payload a well-formed record (#4155)?

Split from ``verify`` to keep each module inside the size budget. Conformance
is evaluated on the payload exactly as it stands and is independent of
integrity (upstream erratum E4): a tampered payload with every field in order
is ``failed`` and ``valid``, and both are reported. Adapted from the upstream
reference verifier ``lens.py`` (Copyright (c) 2026 David Kyle, University of
California, Davis; Apache-2.0). wx-free, strict-typed.
"""

from __future__ import annotations

import datetime
import re
from typing import Any, Final

from quill.core.knobe.canonical import clip

__all__ = ["CANONICAL_VOCAB", "REQUIRED", "check_conformance", "type_name"]

REQUIRED: Final = (
    "spec_version",
    "title",
    "summary",
    "content_type",
    "created_date",
    "license",
    "privacy_level",
    "quarantine_status",
    "attribution",
    "payload_hash",
)

STRING_FIELDS: Final = (
    "spec_version",
    "title",
    "summary",
    "content_type",
    "created_date",
    "license",
    "privacy_level",
    "quarantine_status",
)

CANONICAL_VOCAB: Final[dict[str, frozenset[str]]] = {
    "content_type": frozenset({
        "original",
        "synthesis",
        "adaptation",
        "compression",
        "annotation",
        "seed",
        "collection",
        "translation",
    }),
    "quarantine_status": frozenset({"quarantine", "trusted", "rejected"}),
    "privacy_level": frozenset({"public", "internal", "sensitive", "restricted"}),
    "identity_status": frozenset({"declared", "signed"}),
}

# \Z, not $: Python's $ also matches before a trailing newline. [0-9], not \d:
# \d matches every Unicode decimal digit (upstream erratum E12).
_ISO_DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_HEX64 = re.compile(r"^[0-9a-f]{64}\Z")


def _numeric_paths(obj: Any, path: str = "") -> list[str]:
    out: list[str] = []
    if isinstance(obj, bool):
        return out
    if isinstance(obj, (int, float)):
        out.append(path)
    elif isinstance(obj, dict):
        for key, value in obj.items():
            out.extend(_numeric_paths(value, f"{path}.{key}" if path else str(key)))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            out.extend(_numeric_paths(value, f"{path}[{index}]"))
    return out


def type_name(value: Any) -> str:
    return type(value).__name__


def check_conformance(
    payload: dict[str, Any],
    missing: list[str],
    fm_ok: bool,
    fm_reason: str,
    fm_spec: str | None,
    block_count: int,
) -> tuple[str, tuple[str, ...]]:
    errors: list[str] = []
    warnings: list[str] = []

    sealed_spec = payload.get("spec_version")
    if not fm_ok:
        errors.append(f"YAML frontmatter missing or malformed: {fm_reason}")
    elif fm_spec is not None and isinstance(sealed_spec, str) and fm_spec != sealed_spec:
        warnings.append(
            f"frontmatter spec_version {fm_spec!r} does not match "
            f"sealed payload spec_version {sealed_spec!r}"
        )

    errors.extend(f"required field missing: {name}" for name in missing)

    for name in STRING_FIELDS:
        if name in payload and not isinstance(payload[name], str):
            errors.append(f"required field {name} must be a string, got {type_name(payload[name])}")

    attribution = payload.get("attribution")
    if attribution is not None:
        if not isinstance(attribution, dict):
            errors.append(f"attribution must be an object, got {type_name(attribution)}")
        else:
            sources = attribution.get("sources")
            if sources is not None and not isinstance(sources, list):
                errors.append(f"attribution.sources must be an array, got {type_name(sources)}")
            elif isinstance(sources, list) and not sources:
                errors.append("attribution.sources must be a non-empty array")

    stored = payload.get("payload_hash")
    if stored is not None and not (isinstance(stored, str) and _HEX64.match(stored)):
        errors.append("payload_hash format invalid (must be 64 lowercase hex)")

    body_hash = payload.get("body_hash")
    if body_hash is not None and not (isinstance(body_hash, str) and _HEX64.match(body_hash)):
        errors.append("body_hash format invalid (must be 64 lowercase hex)")

    created = payload.get("created_date")
    if created is not None:
        if not (isinstance(created, str) and _ISO_DATE.match(created)):
            errors.append(f"created_date is not in YYYY-MM-DD form: {created!r}")
        else:
            try:
                datetime.date.fromisoformat(created)
            except ValueError:
                errors.append(f"created_date is not a real calendar date: {created!r}")

    numeric = _numeric_paths({k: v for k, v in payload.items() if k != "payload_hash"})
    if numeric:
        shown = numeric if len(numeric) <= 5 else [*numeric[:5], "..."]
        errors.append(
            "bare numeric value(s) in payload (spec section 5 requires strings): "
            + ", ".join(shown)
        )

    parents = payload.get("parents")
    for index, parent in enumerate(parents if isinstance(parents, list) else []):
        if isinstance(parent, dict) and "payload_hash" in parent:
            parent_hash = parent["payload_hash"]
            if not isinstance(parent_hash, str) or not _HEX64.match(parent_hash):
                errors.append(
                    f"parents[{index}].payload_hash format invalid (must be 64 lowercase hex)"
                )

    if block_count > 1:
        warnings.append(
            f"multiple payload blocks present ({block_count}); evaluated the last block"
        )

    for name, canon in CANONICAL_VOCAB.items():
        value = payload.get(name)
        if value is None or not isinstance(value, str) or value in canon:
            continue
        if ":" not in value and not value.startswith("ext-"):
            warnings.append(
                f"{name}: {value!r} is a custom vocabulary value without a namespace "
                "prefix ('ext-' or 'domain:' is recommended)"
            )

    issues = tuple(clip(issue) for issue in (errors + warnings if errors else warnings))
    if errors:
        return ("invalid", issues)
    if warnings:
        return ("warnings", issues)
    return ("valid", ())
