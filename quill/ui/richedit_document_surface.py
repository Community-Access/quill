"""Build the document-scale Rich Edit control, with the braille settings on it.

Moved out of ``richedit_editing.py`` on 2026-12-07, when QUILL Lite's editor
gained the two braille settings QUILL's editor is built with. Both are on by
default in QUILL (``main_frame.py``, #616/#813), and QUILL Lite built the same
control without either (Kelly Ford, 2026-12-07):

* **No border.** A visible border pushes braille output out of cell 1.
* **System-edit emulation** (``SES_EMULATESYSEDIT``): text from cell 1 and the
  selection on dots 7 and 8. The style is set-once, so it goes on before the
  mode is set, the order QUILL uses.

Neither has been checked on a braille display in QUILL Lite yet.
"""

from __future__ import annotations

from typing import Any

from quill.ui.richedit_editing import PLAIN, RichEditDocument

__all__ = ["create_braille_ready_document", "create_richedit_document"]


def create_richedit_document(
    wx_module: Any,
    parent: Any,
    style: int,
    mode: str = PLAIN,
    *,
    emulate_system_edit: bool = False,
) -> Any:
    """Build a document-scale Rich Edit surface wrapped in :class:`RichEditDocument`.

    Mirrors :func:`~quill.ui.richedit_rtf_surface.create_richedit_rtf` -- the same
    control, the same fallback, the same ``surface_kind`` tag -- and additionally
    puts the control into *mode* before returning it. The wrapper is attached at
    ``quill_richedit``, exactly where the base factory puts it, so anything that
    already talks to a QUILL rich surface talks to this one unchanged.
    """
    from quill.ui.richedit_rtf_surface import SURFACE_KIND

    try:
        surface = wx_module.TextCtrl(
            parent, style=style | wx_module.TE_RICH2 | wx_module.TE_NOHIDESEL
        )
    except Exception:  # noqa: BLE001 - hosting is best effort; fall back to wx
        surface = wx_module.TextCtrl(parent, style=style)
    try:
        from quill.ui.richedit_neutral_class import apply_if_wanted

        apply_if_wanted(surface)  # experiment: a class JAWS does not special-case
        surface.surface_kind = SURFACE_KIND
        wrapper = RichEditDocument(surface, mode)
        surface.quill_richedit = wrapper
        if emulate_system_edit:
            wrapper.set_emulate_system_edit(True)
        wrapper.set_text_mode(mode)
    except Exception:  # noqa: BLE001 - tagging is best effort; the control works
        pass
    return surface


def create_braille_ready_document(
    wx_module: Any, parent: Any, style: int, mode: str = PLAIN
) -> Any:
    """The editor a person writes in: borderless, with system-edit emulation."""
    return create_richedit_document(
        wx_module, parent, style | wx_module.BORDER_NONE, mode, emulate_system_edit=True
    )
