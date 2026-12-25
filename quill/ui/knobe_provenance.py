"""Document Provenance, run the same way from either editor (#4155).

:func:`run_provenance` is the whole command: read and verify the file again,
show the record, and carry out what was chosen through four small callables the
editor supplies. QUILL (``main_frame_knobe``) and QUILL Lite (``lite_knobe``)
differ only in how each opens a new untitled document.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.knobe import is_knobe_path, provenance_text, read_knobe, source_links
from quill.core.knobe.reader import (
    COPY_OPENED,
    NOT_A_KNOBE,
    ORIGINAL_NOT_TEXT,
    ORIGINAL_OPENED,
)
from quill.core.safe_url import open_external_url
from quill.ui.knobe_provenance_dialog import (
    ACTION_COPY,
    ACTION_LINK,
    ACTION_ORIGINAL,
    choose_provenance_action,
)

__all__ = ["run_provenance"]


def run_provenance(
    parent: Any,
    path: Path | None,
    *,
    say: Callable[[str], None],
    open_text: Callable[[str, str], None],
    show: Callable[[Any, str], int] | None = None,
    choose: Callable[..., tuple[str, str]] | None = None,
    open_url: Callable[[str], bool] | None = None,
) -> str:
    """Show *path*'s provenance and do what is chosen. Returns the action taken.

    *open_text(text, sentence)* opens a new untitled document and says the
    sentence. The file is read again here, so the record is about the bytes on
    disk now and not about whatever was true when the document was opened.
    """
    if path is None or not is_knobe_path(path):
        say(NOT_A_KNOBE)
        return ""
    try:
        opened = read_knobe(Path(path))
    except OSError as error:
        say(f"Could not read {Path(path).name}: {error.strerror or error}")
        return ""
    report = opened.report
    # Resolved here, not in the signature, so a test can stand in for the window.
    choose = choose or choose_provenance_action
    open_url = open_url or open_external_url
    action, url = choose(
        parent, provenance_text(report, name=Path(path).name), source_links(report), show=show
    )
    if action == ACTION_COPY:
        open_text(opened.text, COPY_OPENED)
    elif action == ACTION_ORIGINAL:
        if report.original_text is None:
            say(ORIGINAL_NOT_TEXT)
            return ""
        open_text(report.original_text, ORIGINAL_OPENED)
    elif action == ACTION_LINK:
        if not open_url(url):
            say("That link could not be opened.")
            return ""
        say("Opened the source link in your browser.")
    return action
