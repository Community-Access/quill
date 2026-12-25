"""Where a late AI result may land: only on the text it was asked about.

AI Spell Check, AI Grammar Check and AI Translate send the document away and
get an answer seconds later. By then the user may have switched tabs or kept
typing. These helpers are the one rule the three share (#4691 row 2): the
answer goes back into the editor it was asked about, and only while the text
it was computed from is still there. Otherwise nothing is touched and the
status line says why, because "no fixes applied" about a document that was
never offered the fixes is not true.
"""

from __future__ import annotations

from typing import Any

from quill.ui.atomic_edit import replace_as_one_undo, replace_changed_text

__all__ = [
    "TRANSLATION_APPLIED",
    "apply_translation",
    "changed_message",
    "moved_message",
    "still_in_front",
]

TRANSLATION_APPLIED = "Translation applied."


def still_in_front(frame: Any, editor: object) -> bool:
    """True when *editor*, captured at request time, is still the active editor.

    ``None`` means the caller did not capture one (an older call site), which
    is treated as "the active one".
    """
    return editor is None or getattr(frame, "editor", None) is editor


def moved_message(label: str) -> str:
    return (
        f"{label} finished, but you have moved to another document, so nothing "
        "was changed. Go back to that document and run it again."
    )


def changed_message(label: str) -> str:
    return (
        f"{label}: the text changed while it was being checked, so nothing was "
        "changed. Run it again."
    )


def apply_translation(
    frame: Any, editor: Any, source: str, translated: str, *, selection_only: bool
) -> str:
    """Put *translated* where *source* was, as one undo step; return the status.

    Refuses, touching nothing, when *editor* is no longer in front or when the
    selection (or the whole document) no longer holds *source*.
    """
    if not still_in_front(frame, editor):
        return moved_message("Translation")
    target = editor if editor is not None else frame.editor
    if selection_only:
        start, end = target.GetSelection()
        if start == end or str(target.GetStringSelection()) != source:
            return (
                "The selection changed since the translation was made, so it was "
                "not replaced. Use Open in New Document to keep the translation."
            )
        replace_as_one_undo(target, start, end, translated)
        return TRANSLATION_APPLIED
    if str(target.GetValue()) != source:
        return (
            "The document changed since the translation was made, so it was not "
            "replaced. Use Open in New Document to keep the translation."
        )
    replace_changed_text(target, source, translated)
    return TRANSLATION_APPLIED
