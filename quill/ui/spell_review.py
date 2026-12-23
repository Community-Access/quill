"""Run the F7 spelling review over an arbitrary wx text control, or any text.

``MainFrame.open_spell_check_dialog`` runs the guided spelling review against the
main editor. This helper runs the same review (``ReviewSession`` +
``SpellingReviewDialog``) against any ``wx.TextCtrl`` — e.g. the Mastodon compose
box — so corrections are applied back into that control before its text is used.
Kept out of ``main_frame`` so the compose dialog need not import the frame.

:func:`review_text` is the same review over plain text with the caller's own
``apply_fn``. QUILL Scan uses it (2026-12-22): its page text is a plain edit
control that counts a line break as two positions, so it applies corrections
to a string and writes the result back as one undo step.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def review_textctrl(
    wx: Any,
    parent: Any,
    text_ctrl: Any,
    *,
    dictionary: Any,
    announce_fn: Any,
    settings: Any,
    show_modal: Any,
    scope_label: str = "post",
    document_path: Path | None = None,
    personal_dir: Path | None = None,
    ignores: Any = None,
) -> None:
    """Spell-check ``text_ctrl`` in place via the guided review dialog.

    No-op when the control is empty or already clean. Corrections are written
    back into the control with ``Replace`` (the same call the editor path uses),
    so the caller reads the corrected value afterwards.
    """
    text = text_ctrl.GetValue()
    if not text.strip():
        # Said, not silent. A command that quietly does nothing is
        # indistinguishable, to a listener, from a key that is not bound --
        # and F7 on an empty document is exactly the moment somebody wonders
        # whether spell check is switched off (bad.md S9). QUILL's editor path
        # has always said this; the shared one returned.
        announce_fn(f"The {scope_label} is empty")
        return

    def _apply(start: int, old_end: int, replacement: str) -> None:
        text_ctrl.Replace(start, old_end, replacement)

    review_text(
        wx,
        parent,
        text,
        _apply,
        start_at=text_ctrl.GetInsertionPoint(),
        dictionary=dictionary,
        announce_fn=announce_fn,
        settings=settings,
        show_modal=show_modal,
        scope_label=scope_label,
        document_path=document_path,
        personal_dir=personal_dir,
        ignores=ignores,
    )


def review_text(
    wx: Any,
    parent: Any,
    text: str,
    apply_fn: Any,
    *,
    start_at: int,
    dictionary: Any,
    announce_fn: Any,
    settings: Any,
    show_modal: Any,
    scope_label: str = "document",
    document_path: Path | None = None,
    personal_dir: Path | None = None,
    ignores: Any = None,
) -> bool:
    """The guided review over *text*, each correction handed to *apply_fn*.

    ``apply_fn(start, old_end, replacement)`` takes indices into the text as it
    stands after the corrections before it. Returns whether the review opened:
    False when there was nothing to review, which is said.
    """
    from quill.core.spelling.session import ReviewSession
    from quill.ui.spelling_review_dialog import SpellingReviewDialog

    session = ReviewSession(
        text=text,
        dictionary=set(dictionary),
        filename=document_path,
        scope_start=0,
        scope_end=len(text),
        # The words this surface has already been told to skip. Every other
        # route honoured them and F7 did not, so a word somebody had
        # deliberately ignored was the first thing the review stopped on
        # (bad.md S6).
        ignores=ignores,
        # The caret, and the wrap that then has somewhere to happen (bad.md S7).
        start_at=start_at,
        wrap=bool(getattr(settings, "spell_review_wrap_to_beginning", True)),
        context_mode=str(getattr(settings, "spell_review_context_mode", "sentence")),
    )
    if session.is_complete():
        announce_fn("No misspellings found.")
        return False

    dlg = SpellingReviewDialog(
        parent=parent,
        session=session,
        apply_fn=apply_fn,
        announce_fn=announce_fn,
        document_path=document_path,
        project_root=Path.cwd(),
        settings=settings,
        personal_dir=personal_dir,
        scope_label=scope_label,
    )
    dlg.show(show_modal)
    return True
