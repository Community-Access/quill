"""Shared application and feedback for resolved abbreviations."""

from __future__ import annotations

from typing import Any


def apply_abbreviation_expansion(
    surface: Any,
    match: object,
    new_text: str,
    new_caret: int,
    token_start: int,
    original_abbr: str,
) -> None:
    """Apply one expansion through undo, feedback, usage and Quillin hooks."""
    surface._abbreviation_expansion_guard = True
    try:
        surface.editor.ChangeValue(new_text)
        surface.editor.SetInsertionPoint(new_caret)
        surface.editor.SetSelection(new_caret, new_caret)
    finally:
        surface._abbreviation_expansion_guard = False
    surface.document.set_text(new_text)
    surface._pending_undo = (new_text, new_caret, token_start, original_abbr)

    entry = getattr(match, "abbreviation", None)
    if entry is None or entry.sound != "off":
        surface._play_abbreviation_sound()
    resolved_text = str(getattr(match, "resolved_text", ""))
    preview = resolved_text[:40] + ("..." if len(resolved_text) > 40 else "")
    if entry is not None and entry.speak_mode == "name":
        surface._announce(entry.abbreviation)
    elif entry is not None and entry.speak_mode == "expansion":
        surface._announce(resolved_text)
    else:
        surface._announce(f"Expanded: {preview}")
    if entry is not None:
        surface._record_abbreviation_use(entry.id)
    fire = getattr(surface, "_fire_quillin_event", None)
    if callable(fire):
        fire("abbreviation.expanded", {"trigger": original_abbr})
