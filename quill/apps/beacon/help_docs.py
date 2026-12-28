"""QuillBeacon's Help menu documents: the User Guide, What's New and the Changelog.

Both open a document from ``docs`` beside the program (or this checkout's
``standalone/beacon/docs``) in the browser, through the family's one lookup in
:mod:`quill.ui.whats_new`, and say what happened through Beacon's announcer.
Beacon builds its own frame rather than sitting on the app shell, whose
``open_app_document`` the other apps' Help > User Guide uses.

Kept out of ``app.py``, which is at its size budget.
"""

from __future__ import annotations

from typing import Any

from quill.ui.whats_new import (
    CHANGELOG_MENU_LABEL,
    open_app_document,
    open_whats_new,
)
from quill.ui.whats_new import open_changelog as _open_changelog

#: Shift+F1 because F1 is context help and Ctrl+F1 is Where Am I; G because the
#: Help menu's U is Check for Updates.
USER_GUIDE_LABEL = "User &Guide\tShift+F1"

#: This version's notes, on the key every standalone QuillVille app gives them.
WHATS_NEW_LABEL = "&What's New\tCtrl+Shift+F1"

_APP = "beacon"
_NAME = "QuillBeacon"


def open_user_guide(frame: Any) -> bool:
    """Help > User Guide: ``docs/userguide.html`` in the browser."""
    return open_app_document(_APP, "userguide", f"{_NAME} User Guide", frame._announce)


def open_whats_new_page(frame: Any) -> bool:
    """Help > What's New: this version's notes in the browser."""
    return open_whats_new(_APP, _NAME, frame._announce, host=frame)


def open_changelog(frame: Any) -> bool:
    """Help > Changelog: every version's changes in the browser."""
    return _open_changelog(_APP, _NAME, frame._announce)


def append_items(frame: Any, menu: Any) -> None:
    """Family News, then the Help menu's two document rows, bound on *frame*."""
    # The family's messages for QuillBeacon (qv.md, Q-N2), beside Get Help.
    from quill.ui.family_news import family_news_label, open_family_news

    frame._add(
        menu,
        family_news_label(menu),
        lambda _e: open_family_news(frame, app_key="beacon"),
        "Read the QUILL family's news and notices for QuillBeacon",
    )
    frame._add(
        menu,
        USER_GUIDE_LABEL,
        lambda _e: open_user_guide(frame),
        "Open the QuillBeacon user guide in your browser",
    )
    frame._add(
        menu,
        WHATS_NEW_LABEL,
        lambda _e: open_whats_new_page(frame),
        "Open what is new in this version of QuillBeacon in your browser",
    )
    frame._add(
        menu,
        CHANGELOG_MENU_LABEL,
        lambda _e: open_changelog(frame),
        "Open QuillBeacon's changelog, every version's changes, in your browser",
    )
