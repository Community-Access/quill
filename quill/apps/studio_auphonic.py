"""QUILL Studio's door to Auphonic: Process with Auphonic in Quill Converter (#2189).

An adapter with no Auphonic code of its own. Studio makes the recording or the
mix; **Book Tools > Process with Auphonic in Quill Converter...** (Alt+Shift+Q)
asks which finished files to hand over and passes them to
:func:`quill.core.auphonic_handoff.hand_to_converter`, the same code Quill
Radio and QUILL Cast run. Nothing is uploaded from here: the files are queued
in Quill Converter, whose own confirmation asks before every upload.

Safe Mode and a switched-off Auphonic (beta) are answered before the file
picker opens, so nobody chooses files for a command that will decline.
"""

from __future__ import annotations

from typing import Any

from quill.core import auphonic_handoff as handoff

__all__ = ["COMMAND_ROW", "MENU_LABEL", "PICKER_TITLE", "menu_row", "process_with_auphonic"]

#: (command id, palette title). Literal, because the keyboard reference reads
#: titles from the source (build_keymap_reference); a test holds the id to
#: ``auphonic_handoff.STUDIO_COMMAND``.
COMMAND_ROW = ("studio.process_with_auphonic", "Process with Auphonic in Quill Converter...")

#: C is free on the Book Tools menu (P, M, A, T, U and Q are taken).
MENU_LABEL = "Process with Auphonic in Quill &Converter..."
PICKER_TITLE = "Choose the finished files for Quill Converter"


def menu_row(app: Any) -> tuple[str, str]:
    """The row's label, with whatever key is bound, and its help line."""
    return app._menu_label(MENU_LABEL, handoff.STUDIO_COMMAND), handoff.MENU_HELP


def process_with_auphonic(app: Any) -> bool:
    """Book Tools > Process with Auphonic in Quill Converter...; True when handed over."""
    from quill.ui import wordpress_listen_dialogs as ldlg

    if getattr(app, "_safe_mode", False):
        app._announce(handoff.SAFE_MODE)
        return False
    if not handoff.beta_enabled():
        app._announce(handoff.BETA_OFF)
        return False
    book = app._selected_book()
    paths = ldlg.pick_files(
        app.frame,
        app._show_modal_dialog,
        title=PICKER_TITLE,
        wildcard=handoff.wildcard(),
        folder=book.parent if book is not None else None,
    )
    if not paths:
        return False  # cancelled: the picker closing is the answer
    result = handoff.hand_to_converter(paths, safe_mode=False, beta=lambda: True)
    app._announce(result.message)
    return result.sent
