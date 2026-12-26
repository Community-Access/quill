"""Help > About recommends QuillVille, in every app, when it is not installed.

Owner decision 2026-12-25: nobody has to install QuillVille, but every app's
About window offers it when this computer does not have it. So the offer is
one line and one button in About -- never a prompt at launch, never a
requirement, and nothing at all once QuillVille is installed. Every app's
About reaches this one module (``quill.ui.about_notices.add_quillville_offer``
builds the controls), so QUILL Lite cannot offer it differently from QUILL.

Whether QuillVille is installed is the family's existing answer:
:func:`quill.core.runtime_apps.installed_launcher` for its ``RuntimeApp`` --
the Uninstall entry its installer writes, with ``QuillVille.exe`` in it -- the
same reading :func:`quill.core.release_catalog.installed_version` makes for
a sibling. No new probe. wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

__all__ = [
    "GET_BUTTON_LABEL",
    "OFFER_LINE",
    "QUILLVILLE_KEY",
    "QUILLVILLE_PAGE",
    "open_quillville_page",
    "quillville_installed",
    "should_offer",
]

#: QuillVille's own key in the release catalogue and the runtime's app table.
QUILLVILLE_KEY = "quillville"

#: The download section of QuillVille's page on the QUILL site.
QUILLVILLE_PAGE = "https://quillforall.org/quillville/#download"

#: The one line About shows when QuillVille is not installed.
OFFER_LINE = "QuillVille installs and updates the whole QUILL family in one place."

#: The button. G is free in every About window in the family (GATE-14): the
#: shared About has D and L, QUILL's has none, QUILL Lite's has T and L, and
#: QUILL Scan's links and OK carry none.
GET_BUTTON_LABEL = "&Get QuillVille"


def _find_launcher() -> Path | None:
    from quill.core.runtime_apps import RUNTIME_APPS, installed_launcher

    app = next((entry for entry in RUNTIME_APPS if entry.ref_id == QUILLVILLE_KEY), None)
    return installed_launcher(app) if app is not None else None


def quillville_installed(*, find_launcher: Callable[[], Path | None] | None = None) -> bool:
    """True when this computer has an installed QuillVille. Never raises.

    An unreadable registry counts as installed: an offer nobody can act on
    is better left out than shown on a guess.
    """
    try:
        return (find_launcher or _find_launcher)() is not None
    except Exception:  # noqa: BLE001 - About must open whatever the registry says
        return True


def should_offer(app_key: str, *, find_launcher: Callable[[], Path | None] | None = None) -> bool:
    """Whether *app_key*'s About window shows the QuillVille line and button.

    Never in QuillVille's own About, and never once QuillVille is installed.
    """
    if app_key == QUILLVILLE_KEY:
        return False
    return not quillville_installed(find_launcher=find_launcher)


def open_quillville_page(
    announce: Callable[[str], object],
    *,
    opener: Callable[[str], object] | None = None,
) -> bool:
    """Open QuillVille's download page in the browser; True when it opened.

    Through :func:`quill.core.safe_url.open_external_url`, the family's one
    gate for opening an address. Success is the browser taking focus, which
    the reader already says; only a failure is spoken, with the address, so
    it can still be typed (GATE-13).
    """
    from quill.core.safe_url import open_external_url

    try:
        opened = open_external_url(QUILLVILLE_PAGE, opener=opener)
    except Exception:  # noqa: BLE001 - a browser that will not start is a spoken failure
        opened = False
    if not opened:
        announce(f"The browser did not open. QuillVille's page is {QUILLVILLE_PAGE}")
    return opened
