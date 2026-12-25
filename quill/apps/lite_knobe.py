"""QUILL Lite's half of KNOBE document provenance (#4155).

The same command, window and sentences as QUILL (``quill.ui.knobe_provenance``);
this module only says how QUILL Lite opens a new untitled document. Kept out of
the window mixins so no budgeted module grows.
"""

from __future__ import annotations

from typing import Any

__all__ = ["show_provenance"]


def _open_text(window: Any, text: str, sentence: str) -> None:
    """Put *text* in a new untitled plain window; the KNOBE's window is untouched."""
    from quill.core.lite.open_prepare import PLAIN

    fresh = window.app.new_window(PLAIN)
    fresh.control.SetValue(text)
    fresh._set_modified(True)
    fresh._touch_status()
    fresh._announce(sentence)


def show_provenance(window: Any) -> None:
    """File > Document Provenance for the document in *window*."""
    from quill.ui.knobe_provenance import run_provenance

    run_provenance(
        window,
        getattr(window, "path", None),
        say=window._announce,
        open_text=lambda text, sentence: _open_text(window, text, sentence),
    )
