"""Help > Key Card: open an app's one-page key card in the browser (#2217).

Every QuillVille app ships ``docs/key-card.html`` beside its user guide,
generated from the app's own keys by :mod:`quill.tools.build_key_cards`. Each
app's Help menu has a **Key Card** row on the same key, Alt+Shift+/ -- the
editors' second key for the Key Cheat Sheet (``help.key_cheatsheet``), the
same idea for the same reason -- and the row opens the card through this one
function, so every app finds it, opens it and reports a missing one the same
way.

What is said: nothing, when the browser opens. The browser taking focus is
what the screen reader announces, with the page's title, and saying "opened"
on top of that is the over-announcing GATE-13 forbids. A card that is not in
this copy of the app, or a browser that would not start, is said plainly,
because nothing else would tell the listener why nothing happened.

Only :func:`append_key_card_row` touches ``wx``, and imports it when called:
the opener is plain Python, which is what lets every app's test reach it.
"""

from __future__ import annotations

import webbrowser
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

__all__ = [
    "KEY_CARD_COMMAND",
    "KEY_CARD_HELP",
    "KEY_CARD_KEY",
    "KEY_CARD_STEM",
    "append_key_card_row",
    "key_card_candidates",
    "open_key_card",
    "open_shell_key_card",
]

#: The card's file name in each app's ``docs`` folder, without ``.html``.
KEY_CARD_STEM = "key-card"

#: The row's key in every app: the editors' Key Cheat Sheet alias.
KEY_CARD_KEY = "Alt+Shift+/"

#: The command id, for the apps whose Help rows read their keys from
#: ``APP_KEYMAPS`` (Quill Radio, QUILL Cast, QuillVille).
KEY_CARD_COMMAND = "app.key_card"

#: What F1 and the status bar say about the row.
KEY_CARD_HELP = (
    "Open the key card: a one-page list of the keys you will use most, "
    "grouped by task, to read or print."
)


def key_card_candidates(app_folders: Iterable[Path], standalone_folder: str) -> list[Path]:
    """Where an app's card may be: beside the installed app, then in this checkout."""
    candidates = [folder / "docs" / f"{KEY_CARD_STEM}.html" for folder in app_folders]
    repo_root = Path(__file__).resolve().parents[2]
    candidates.append(
        repo_root / "standalone" / standalone_folder / "docs" / f"{KEY_CARD_STEM}.html"
    )
    return candidates


def open_key_card(
    candidates: Iterable[Path],
    *,
    app_name: str,
    standalone_folder: str,
    announce: Callable[[str], None],
    open_url: Callable[[str], bool] | None = None,
) -> Path | None:
    """Open the first card in *candidates* that exists; the path opened, or None.

    Silent when it opens (the reader announces the browser); a sentence when
    the card is missing and its web page opens instead, or no browser starts.
    """
    for candidate in candidates:
        try:
            if candidate.is_file():
                break
        except OSError:
            continue
    else:
        from quill.core.online_docs import open_online

        title = f"The {app_name} key card"
        open_online(standalone_folder, KEY_CARD_STEM, title, announce, open_url)
        return None
    if not (open_url or webbrowser.open)(candidate.as_uri()):
        announce(f"Could not open a browser. The {app_name} key card is at {candidate}")
        return None
    return candidate


def open_shell_key_card(shell: object, standalone_folder: str, app_name: str) -> Path | None:
    """Help > Key Card for an app built on ``AppShell``: its folders, its voice."""
    from quill.core.app_folders import app_folders

    return open_key_card(
        key_card_candidates(app_folders(), standalone_folder),
        app_name=app_name,
        standalone_folder=standalone_folder,
        announce=shell._announce,  # type: ignore[attr-defined]
    )


def append_key_card_row(
    host: Any, menu: Any, label: str, *, standalone_folder: str, app_name: str
) -> Any:
    """Append Help > Key Card to *menu* and bind it; the row's id, kept on *host*.

    *label* is the app's own literal (``"&Key Card<TAB>Alt+Shift+/"``), so the
    row's access letter is chosen against that app's Help menu, and the key
    card generator and the family chord scan both read it where the app is.
    The id is kept on ``host._key_card_id``: a ``wx.NewIdRef`` nobody holds is
    recycled, and a recycled id is a row that stops firing.
    """
    import wx

    card_id = wx.NewIdRef()
    menu.Append(card_id, label, KEY_CARD_HELP)
    host.frame.Bind(
        wx.EVT_MENU,
        lambda _event: open_shell_key_card(host, standalone_folder, app_name),
        id=card_id,
    )
    host._key_card_id = card_id
    return card_id
