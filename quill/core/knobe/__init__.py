"""KNOBE document provenance: one shared, UI-independent implementation (#4155).

QUILL and QUILL Lite both read ``.knobe.md`` files through this package, so
the same file produces the same result and the same words in both. Three
operations, kept apart: :func:`inspect_bytes` (verify a file's bytes),
:func:`create_knobe` (a new v1 file) and :func:`derive_knobe` (a linked
adaptation). Design and compatibility notes: ``docs/design/knobe-provenance.md``.
"""

from __future__ import annotations

from quill.core.knobe.author import (
    ADAPTATION_TYPES,
    KnobeAuthoringError,
    KnobeFile,
    ambiguous_body_line,
    create_knobe,
    derive_knobe,
    source_needs_acknowledgement,
)
from quill.core.knobe.describe import (
    KNOBE_SUFFIX,
    WHAT_THE_CHECKS_COVER,
    integrity_sentence,
    is_knobe_path,
    provenance_text,
    source_links,
)
from quill.core.knobe.reader import KnobeOpened, read_knobe
from quill.core.knobe.verify import KnobeReport, inspect_bytes, safe_text

__all__ = [
    "ADAPTATION_TYPES",
    "KNOBE_SUFFIX",
    "WHAT_THE_CHECKS_COVER",
    "KnobeAuthoringError",
    "KnobeFile",
    "KnobeOpened",
    "KnobeReport",
    "ambiguous_body_line",
    "create_knobe",
    "derive_knobe",
    "inspect_bytes",
    "integrity_sentence",
    "is_knobe_path",
    "provenance_text",
    "read_knobe",
    "safe_text",
    "source_links",
    "source_needs_acknowledgement",
]
