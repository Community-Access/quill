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
    *,
    text: str | None = None,
) -> None:
    """Apply one expansion through undo, feedback, usage and Quillin hooks.

    *text* is the editor's value the expansion was resolved against and
    *new_caret* an index into *new_text*. Only the span that changed -- the
    abbreviation and its trigger -- is rewritten, as one undo step (#4526):
    ``ChangeValue`` of the whole buffer scaled with the document, flattened
    rich formatting outside the phrase and skipped the edit bookkeeping that
    keeps numbered bookmarks on their text (#4543).
    """
    rewrite_editor_text(surface, new_text, new_caret, before=text)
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


def rewrite_editor_text(surface: Any, new_text: str, caret: int, *, before: str | None) -> None:
    """Turn the editor's text into *new_text* narrowly, caret at index *caret*.

    Guarded so the edit cannot set off another expansion of its own, and then
    the same bookkeeping an ordinary edit gets: the document mirror and the
    numbered bookmarks re-anchored to where their text now is.
    """
    from quill.core.text_units import native_offset
    from quill.ui.atomic_edit import replace_changed_text

    editor = surface.editor
    if before is None:
        before = str(editor.GetValue())
    guards = ("_abbreviation_expansion_guard", "_snippet_expansion_guard")
    saved = {name: getattr(surface, name, False) for name in guards}
    for name in guards:
        setattr(surface, name, True)
    try:
        replace_changed_text(editor, before, new_text)
        position = native_offset(new_text, caret)
        editor.SetInsertionPoint(position)
        editor.SetSelection(position, position)
    finally:
        for name, value in saved.items():
            setattr(surface, name, value)
    surface.document.set_text(new_text)
    reanchor = getattr(surface, "reanchor_numbered_bookmarks", None)
    if callable(reanchor):
        reanchor(new_text)
