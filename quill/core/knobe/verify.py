"""Inspect the bytes of a ``.knobe.md`` file: KNOBE Protocol v1 verification (#4155).

A KNOBE is one file holding YAML frontmatter, a Markdown body and a sealed,
Base64-encoded JSON payload of provenance. This module answers three
independent questions about such a file and never mixes them up:

* **payload integrity** -- does the payload match the hash sealed inside it?
* **body** -- does the Markdown body match the payload's optional ``body_hash``?
* **conformance** -- is the payload a well-formed v1 record?

A match proves the file is consistent with its seal. It does not prove who
wrote it, that it is true, or that its license claim is right; those stay the
author's assertions, and the editors say so.

The verification logic is adapted from the upstream reference verifier
``lens.py`` (KNOBE Protocol v1, Copyright (c) 2026 David Kyle, University of
California, Davis; Apache-2.0), pinned at commit
``61c36b2a4212622973e7da81de0ec7c70148a7e6``. What changed for QUILL: the
input is bounded in-memory bytes instead of a path, the result is a typed
:class:`KnobeReport` instead of a dict for a CLI, the displayable body and the
unsealed frontmatter come back with it, and size, nesting and diagnostic
limits are applied before anything is parsed or rendered. The canonical hash
rule (spec section 5) and every verdict are the reference's; the upstream
conformance vectors in ``tests/unit/core/fixtures/knobe`` hold that to account.

Nothing here opens a file, follows a link, resolves a parent hash or talks to
a network: bytes in, a report out. wx-free, strict-typed.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import math
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Final

from quill.core.error_codes import CodedError
from quill.core.knobe.canonical import (
    MAX_DIAGNOSTIC_CHARS,
    canonical_json,
    clip,
    normalize_body,
    payload_hash_of,
    safe_text,
)
from quill.core.knobe.conformance import (
    CANONICAL_VOCAB,
    REQUIRED,
    check_conformance,
    type_name,
)

__all__ = [
    "BEGIN_MARKER",
    "END_MARKER",
    "CANONICAL_VOCAB",
    "MAX_DIAGNOSTIC_CHARS",
    "MAX_FILE_BYTES",
    "MAX_NESTING",
    "MAX_PAYLOAD_BYTES",
    "SUPPORTED_SPEC_VERSIONS",
    "KnobeReport",
    "canonical_json",
    "inspect_bytes",
    "normalize_body",
    "payload_hash_of",
    "safe_text",
]

SUPPORTED_SPEC_VERSIONS: Final = frozenset({"1.0"})

BEGIN_MARKER: Final = "-----BEGIN KNOBE B64-----"
END_MARKER: Final = "-----END KNOBE B64-----"

#: Input limits, applied before parsing. A provenance record is a few
#: kilobytes; these only stop a hostile file from costing memory or time.
MAX_FILE_BYTES: Final = 32 * 1024 * 1024
MAX_PAYLOAD_BYTES: Final = 1024 * 1024
MAX_NESTING: Final = 64

# Markers are line-anchored (erratum E2). The text is matched as decoded, with
# no newline translation, so a CRLF after a marker is not a marker line: the
# reference reads such a file as having no payload block (upstream issue #32).
_BLOCK = re.compile(r"(?:^|\n)-----BEGIN KNOBE B64-----\n(.*?)\n-----END KNOBE B64-----", re.DOTALL)
_BLOCK_WHITESPACE = re.compile(r"[ \t\r\n]")
_FRONTMATTER_FIELD = re.compile(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*?)\s*\Z")


class _DuplicateKey(CodedError):
    """A JSON object names the same key twice (ambiguous; refused)."""

    code = "QUILL-KNOBE-PAYLOAD-DUPLICATE-KEY"


class _NonJsonConstant(CodedError):
    """NaN, Infinity, or a float that overflows: no canonical form."""

    code = "QUILL-KNOBE-PAYLOAD-NON-JSON-NUMBER"


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    seen: dict[str, Any] = {}
    for key, value in pairs:
        if key in seen:
            raise _DuplicateKey(key)
        seen[key] = value
    return seen


def _reject_constant(token: str) -> Any:
    raise _NonJsonConstant(token)


def _finite_float(lexeme: str) -> float:
    value = float(lexeme)
    if math.isinf(value):
        raise _NonJsonConstant(lexeme)
    return value


def _has_lone_surrogate(obj: Any) -> bool:
    if isinstance(obj, str):
        return any(0xD800 <= ord(ch) <= 0xDFFF for ch in obj)
    if isinstance(obj, dict):
        return any(_has_lone_surrogate(k) or _has_lone_surrogate(v) for k, v in obj.items())
    if isinstance(obj, list):
        return any(_has_lone_surrogate(v) for v in obj)
    return False


def _too_deep(text: str) -> bool:
    """Whether the JSON text nests past :data:`MAX_NESTING` (checked before parsing)."""
    depth = 0
    in_string = escaped = False
    for ch in text:
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch in "[{":
            depth += 1
            if depth > MAX_NESTING:
                return True
        elif ch in "]}":
            depth -= 1
    return False


@dataclass(frozen=True, slots=True)
class KnobeReport:
    """Everything one inspection found, as three independent dimensions.

    ``integrity`` is ``verified``, ``failed`` or ``unreadable`` and speaks only
    for the sealed payload. ``body`` is ``match``, ``mismatch``, ``no_seal``
    (the payload carries no ``body_hash``) or ``unchecked`` (it could not be
    checked: ``body_reason`` says why). ``conformance`` is ``valid``,
    ``warnings`` or ``invalid`` with its ``issues``.

    ``payload`` is the decoded record whenever it could be decoded, including
    when its seal failed -- callers must show it as unverified then, which
    :attr:`payload_trusted` answers. ``body_text`` is the Markdown body where
    it is unambiguous and ``None`` otherwise (several blocks, no block): the
    original view is the honest fallback. ``original_text`` is the whole file
    decoded, or ``None`` when it is not UTF-8. ``frontmatter`` holds the
    unsealed top-of-file values, for display beside the sealed ones.
    """

    integrity: str
    body: str = "unchecked"
    body_reason: str = ""
    conformance: str = "invalid"
    issues: tuple[str, ...] = ()
    reason: str = ""
    payload: dict[str, Any] | None = None
    stored_hash: str | None = None
    computed_hash: str | None = None
    computed_body_hash: str | None = None
    block_count: int = 0
    block_used: int = 0
    body_text: str | None = None
    original_text: str | None = None
    frontmatter: dict[str, str] = field(default_factory=dict)
    unsupported_version: str = ""

    @property
    def state(self) -> str:
        """The upstream four-value status, for comparison with the reference tools."""
        if self.integrity == "verified" and self.body == "mismatch":
            return "verified-body-modified"
        return self.integrity

    @property
    def body_verified(self) -> str:
        """The upstream ``body_verified`` value: ``yes``, ``modified`` or ``omitted``."""
        return {"match": "yes", "mismatch": "modified"}.get(self.body, "omitted")

    @property
    def payload_trusted(self) -> bool:
        """Whether the shown provenance is consistent with its seal."""
        return self.integrity == "verified"

    @property
    def multiple_blocks(self) -> bool:
        return self.block_count > 1

    @property
    def can_be_parent(self) -> bool:
        """Whether a linked adaptation may name this file as its verified source."""
        return self.integrity == "verified" and self.conformance != "invalid"


def _parse_frontmatter(raw: str) -> tuple[bool, dict[str, str], str]:
    """``(ok, fields, reason)``: ok only when the first line is exactly ``---``
    and a later line is exactly ``---``. *fields* are the simple ``key: value``
    lines found before the closing delimiter, unquoted; they are unsealed."""
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    lines = raw.split("\n")
    if not lines or lines[0].rstrip("\r") != "---":
        return (False, {}, "missing opening '---' frontmatter delimiter")
    fields: dict[str, str] = {}
    for line in lines[1:]:
        line = line.rstrip("\r")
        if line == "---":
            return (True, fields, "")
        match = _FRONTMATTER_FIELD.match(line)
        if match and match.group(1) not in fields:
            fields[match.group(1)] = match.group(2).strip().strip("\"'")
    return (False, fields, "missing closing '---' frontmatter delimiter")


def _find_body_start(pre: str) -> int | None:
    """Offset just past the closing ``---`` line of the frontmatter, line-exact."""
    if not (pre.startswith("---\n") or pre.startswith("---\r\n")):
        return None
    idx = pre.index("\n") + 1
    while True:
        nl = pre.find("\n", idx)
        line = pre[idx:nl] if nl != -1 else pre[idx:]
        if line.rstrip("\r") == "---":
            return (nl + 1) if nl != -1 else len(pre)
        if nl == -1:
            return None
        idx = nl + 1


def _nfc_collisions(obj: Any, path: str = "") -> list[str]:
    out: list[str] = []
    if isinstance(obj, dict):
        seen: dict[str, str] = {}
        for key in obj:
            normal = unicodedata.normalize("NFC", key)
            if normal in seen and seen[normal] != key:
                where = f"{path}.{key}" if path else str(key)
                out.append(f"{where!r} collides with {seen[normal]!r} under NFC")
            else:
                seen.setdefault(normal, key)
        for key, value in obj.items():
            out.extend(_nfc_collisions(value, f"{path}.{key}" if path else str(key)))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            out.extend(_nfc_collisions(value, f"{path}[{index}]"))
    return out


def _unreadable(
    reason: str,
    *,
    blocks: int = 0,
    payload: dict[str, Any] | None = None,
    original: str | None = None,
    frontmatter: dict[str, str] | None = None,
    body_text: str | None = None,
    issue: str = "",
    unsupported_version: str = "",
) -> KnobeReport:
    reason = clip(reason)
    return KnobeReport(
        integrity="unreadable",
        body="unchecked",
        body_reason="The metadata could not be read, so the document text was not checked.",
        conformance="invalid",
        issues=(clip(issue) if issue else reason,),
        reason=reason,
        payload=payload,
        block_count=blocks,
        block_used=blocks,
        body_text=body_text,
        original_text=original,
        frontmatter=frontmatter or {},
        unsupported_version=unsupported_version,
    )


def _display_body(raw: str, block_count: int) -> str | None:
    """The Markdown body for reading, where exactly one block makes it unambiguous."""
    if block_count != 1:
        return None
    marker = raw.rfind("\n" + BEGIN_MARKER + "\n")
    if marker == -1:
        return None  # the file opens with the marker: there is no body
    pre = raw[:marker]
    start = _find_body_start(pre[1:] if pre.startswith("\ufeff") else pre)
    if start is None:
        return pre.lstrip("\ufeff")
    if pre.startswith("\ufeff"):
        start += 1
    return pre[start:]


def inspect_bytes(data: bytes) -> KnobeReport:
    """Verify one file's bytes. Never raises: every outcome is a report."""
    try:
        return _inspect(data)
    except RecursionError:
        return _unreadable("The metadata is nested too deeply to read safely.")
    except Exception as error:  # noqa: BLE001 - hostile input must never traceback
        return _unreadable(f"The file could not be checked ({type(error).__name__}).")


def _inspect(data: bytes) -> KnobeReport:
    if len(data) > MAX_FILE_BYTES:
        return _unreadable(
            f"The file is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB, so it was not checked."
        )
    try:
        raw = data.decode("utf-8")
    except UnicodeDecodeError:
        return _unreadable("The file is not valid UTF-8 text.")

    fm_ok, frontmatter, fm_reason = _parse_frontmatter(raw)
    blocks: list[str] = _BLOCK.findall(raw)
    count = len(blocks)
    if not blocks:
        return _unreadable("no payload block found", original=raw, frontmatter=frontmatter)
    body_text = _display_body(raw, count)

    def unreadable(reason: str, **extra: Any) -> KnobeReport:
        return _unreadable(
            reason,
            blocks=count,
            original=raw,
            frontmatter=frontmatter,
            body_text=body_text,
            **extra,
        )

    try:
        # Only ASCII whitespace may wrap a block (erratum E12), and padding is
        # required (erratum E7).
        decoded = base64.b64decode(_BLOCK_WHITESPACE.sub("", blocks[-1]), validate=True)
    except (binascii.Error, ValueError):
        return unreadable("payload could not be decoded or parsed")
    if len(decoded) > MAX_PAYLOAD_BYTES:
        return unreadable(
            f"The metadata is larger than {MAX_PAYLOAD_BYTES // 1024} KB, so it was not read."
        )
    try:
        text = decoded.decode("utf-8")
    except UnicodeDecodeError:
        return unreadable("payload could not be decoded or parsed")
    if _too_deep(text):
        return unreadable("The metadata is nested too deeply to read safely.")
    try:
        payload = json.loads(
            text,
            object_pairs_hook=_no_duplicate_keys,
            parse_constant=_reject_constant,
            parse_float=_finite_float,
        )
    except _DuplicateKey as error:
        key = safe_text(str(error.args[0]))
        return unreadable(f"payload contains duplicate JSON key: {key} (ambiguous; rejected)")
    except _NonJsonConstant:
        return unreadable("payload contains a non-JSON numeric constant (NaN/Infinity); rejected")
    except ValueError:
        return unreadable("payload could not be decoded or parsed")

    if not isinstance(payload, dict):
        return unreadable(f"payload is not a JSON object (got {type_name(payload)})")
    if _has_lone_surrogate(payload):
        return unreadable(
            "payload contains characters that cannot be UTF-8 encoded "
            "(e.g. an unpaired surrogate); rejected"
        )
    collisions = _nfc_collisions(payload)
    if collisions:
        return unreadable(
            "payload keys collide under NFC normalization: " + "; ".join(collisions[:5])
        )

    # The sealed spec_version decides which rules apply; a v1 verifier refuses
    # another version rather than guess its semantics.
    spec = payload.get("spec_version")
    if spec is not None and not (isinstance(spec, str) and spec in SUPPORTED_SPEC_VERSIONS):
        shown = safe_text(str(spec), 40)
        return unreadable(
            f"unsupported spec_version: {shown}",
            payload=payload,
            issue=f"unsupported spec_version: {shown} "
            f"(this verifier supports {sorted(SUPPORTED_SPEC_VERSIONS)})",
            unsupported_version=shown,
        )

    stored_raw = payload.get("payload_hash", "")
    stored = stored_raw if isinstance(stored_raw, str) else None
    computed = payload_hash_of(payload)

    missing = [name for name in REQUIRED if name not in payload]
    attribution = payload.get("attribution")
    if "attribution" in payload and not (
        isinstance(attribution, dict) and attribution.get("sources")
    ):
        missing.append("attribution.sources")

    integrity = "verified" if stored is not None and computed == stored else "failed"

    body = "unchecked"
    body_reason = ""
    computed_body: str | None = None
    if integrity != "verified":
        body_reason = "The metadata seal does not match, so the document text was not checked."
    elif count > 1:
        body_reason = (
            "The file holds more than one metadata block, so which text is the "
            "document is ambiguous and it was not checked."
        )
    elif "body_hash" not in payload:
        body = "no_seal"
        body_reason = "The metadata carries no seal for the document text."
    else:
        marker = raw.rfind("\n" + BEGIN_MARKER + "\n")
        pre = raw[:marker] if marker != -1 else ""
        start = _find_body_start(pre)
        if start is None:
            return unreadable(
                "body_hash present but YAML frontmatter delimiters not found", payload=payload
            )
        computed_body = hashlib.sha256(normalize_body(pre[start:]).encode("utf-8")).hexdigest()
        body = "match" if computed_body == payload["body_hash"] else "mismatch"

    conformance, issues = check_conformance(
        payload, missing, fm_ok, fm_reason, frontmatter.get("spec_version") or None, count
    )
    return KnobeReport(
        integrity=integrity,
        body=body,
        body_reason=body_reason,
        conformance=conformance,
        issues=issues,
        payload=payload,
        stored_hash=stored,
        computed_hash=computed,
        computed_body_hash=computed_body,
        block_count=count,
        block_used=count,
        body_text=body_text,
        original_text=raw,
        frontmatter=frontmatter,
    )
