"""The limits on what QUILL keeps, in one place (#4713 Row 30).

Jeff's decision (2026-12-21): undo is kept **in memory only**, 200 steps per
document, and undo text is never written to disk -- not to a history file, not
to recovery or session files, not to a diagnostics bundle. A Vault note keeps
at most 50 saved versions; the oldest go first and the note's current content
is never one of them. Vault embed expansion has a depth, a count and a size
ceiling so a hostile or accidental tangle of notes cannot run unbounded.

Every number lives here so a reviewer can read the whole retention policy in
one screen. wx-free.
"""

from __future__ import annotations

__all__ = [
    "EMBED_LIMIT_NOTICE",
    "MAX_EMBED_DEPTH",
    "MAX_EMBED_EXPANSIONS",
    "MAX_EMBED_OUTPUT_CHARS",
    "MAX_UNDO_STEPS",
    "MAX_VAULT_NOTE_VERSIONS",
    "VERSION_TRIM_NOTICE",
]

#: Undo steps kept per open document. Oldest entries beyond this are discarded.
MAX_UNDO_STEPS = 200

#: Saved versions kept per Vault note (its current content included).
MAX_VAULT_NOTE_VERSIONS = 50

#: How many notes deep one embed may reach (A embeds B embeds C ...).
MAX_EMBED_DEPTH = 8

#: Embeds expanded in one expansion run, across every level.
MAX_EMBED_EXPANSIONS = 200

#: Characters one expansion may produce before it stops inlining more.
MAX_EMBED_OUTPUT_CHARS = 2_000_000

#: Said (and shown in the version list) when a Vault note's history was trimmed.
VERSION_TRIM_NOTICE = (
    f"Vault notes keep their newest {MAX_VAULT_NOTE_VERSIONS} versions; "
    "older versions have been removed. The note's current text is always kept."
)

#: Placed where an embed was not expanded because a limit was reached.
EMBED_LIMIT_NOTICE = "[embed not expanded: limit reached]"
