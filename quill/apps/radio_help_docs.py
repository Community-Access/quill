"""The Help menu's documents, and the guided tutorials. Thin wiring.

Extracted from ``quill/apps/radio.py`` under GATE-11 (extract, never
rebaseline) when Help > Tutorials... arrived. Both halves are "a door on the
Help menu to something written down": one opens a rendered document in the
browser, the other opens the tutorial window. Keeping them together means the
app shell keeps two one-line methods rather than two bodies.
"""

from __future__ import annotations

from typing import Any

from quill.ui.key_card import KEY_CARD_HELP, open_shell_key_card
from quill.ui.whats_new import CHANGELOG_MENU_LABEL

#: Which document each Help-menu item opens, by its file stem.
DOC_TITLES: dict[str, str] = {
    "userguide": "Quill Radio User Guide",
    "release-notes-4.1": "Quill Radio Release Notes",
    "prd": "Quill Radio Product Requirements",
    "tutorials": "Quill Radio Tutorials",
}


def open_doc(host: Any, stem: str) -> None:
    """Open the rendered document *stem* in the listener's browser."""
    host.open_app_document(
        host._doc_candidates("quill-radio", stem),
        title=DOC_TITLES.get(stem, stem),
        cache_name="app-docs",
    )


def open_key_card(host: Any) -> None:
    """Help > Key Card: Quill Radio's one-page key card in the browser."""
    open_shell_key_card(host, "radio", "Quill Radio")


def open_whats_new(host: Any) -> None:
    """Help > What's New: this version's notes, as HTML in the browser."""
    from quill.ui.whats_new import open_whats_new as open_page

    open_page("radio", "Quill Radio", host._announce, host=host)


def open_changelog(host: Any) -> None:
    """Help > Changelog: every version's changes, as HTML in the browser."""
    from quill.ui.whats_new import open_changelog as open_all

    open_all("radio", "Quill Radio", host._announce)


def open_tutorials(host: Any, slug: str = "") -> None:
    """Open the Tutorials window, optionally straight into one lesson."""
    from quill.ui.radio.tutorials import open_tutorials as show

    show(host, slug=slug)


def install_help_items(host: Any, help_menu: Any, wx: Any) -> list[Any]:
    """Append What Is This?, Tutorials and the three documents. Returns the ids.

    The keys are a family, and the family is ordered by how often somebody
    reaches for the door. **F1** is context help for the control you are on --
    QUILL's editor convention, which is why the guide gave that key up. **Ctrl+F1**
    is the guide. **Shift+F1** is the release notes -- one document since
    2026-09-26, when the narrative and its in-depth companion were merged into
    it, which freed Ctrl+Shift+F1.

    **Ctrl+Alt+F1 is Tutorials** as of 2026-08-27, and the **PRD moved out one
    notch to Alt+Shift+F1** -- the same reasoning that put the PRD on Ctrl+Alt+F1
    in the first place, applied again now there is something newer that is
    reached for far more often. Ctrl+Alt+Shift+F1 was not available: it was
    then a QuillVille launcher.

    **Ctrl+Shift+F1 is What's New** (2026-10-25): since 2026-12-27 this
    version's notes, beside **Changelog (Alt+Shift+F12)**, every version's --
    the keys every standalone QuillVille app gives them
    (:mod:`quill.ui.whats_new`). N rather than W, which What Is This? owns.

    The returned ids are the caller's to keep alive: ``wx.NewIdRef`` ids are
    recycled once nothing references them, and a recycled id is a menu item
    that stops firing.
    """
    ids = {
        name: wx.NewIdRef()
        for name in (
            "what_is_this",
            "tutorials",
            "guide",
            "card",
            "notes",
            "whats_new",
            "changelog",
            "prd",
        )
    }
    help_menu.Append(ids["what_is_this"], "&What Is This?\tF1")
    help_menu.Append(ids["tutorials"], host._menu_label("&Tutorials...", "radio.tutorials"))
    help_menu.Append(ids["guide"], "&User Guide\tCtrl+F1")
    # Help > Key Card (#2217): the one-page card beside the guide. Every letter
    # of "Key Card" is already a row's on this menu, so K is shared: pressing it
    # again moves on, which this menu allows (test_menu_accelerators), while a
    # row with no letter at all is unreachable one key at a time.
    help_menu.Append(ids["card"], host._menu_label("&Key Card", "app.key_card"), KEY_CARD_HELP)
    help_menu.Append(ids["notes"], "&Release Notes\tShift+F1")
    help_menu.Append(ids["whats_new"], "What's &New\tCtrl+Shift+F1")
    help_menu.Append(ids["changelog"], CHANGELOG_MENU_LABEL)
    help_menu.Append(ids["prd"], "Produ&ct Requirements...\tAlt+Shift+F1")

    frame = host.frame
    frame.Bind(wx.EVT_MENU, lambda _e: host._radio_show_context_help(), id=ids["what_is_this"])
    frame.Bind(wx.EVT_MENU, lambda _e: host.open_radio_tutorials(), id=ids["tutorials"])
    frame.Bind(wx.EVT_MENU, lambda _e: open_whats_new(host), id=ids["whats_new"])
    frame.Bind(wx.EVT_MENU, lambda _e: open_changelog(host), id=ids["changelog"])
    frame.Bind(wx.EVT_MENU, lambda _e: open_key_card(host), id=ids["card"])
    for name, stem in (
        ("guide", "userguide"),
        ("notes", "release-notes-4.1"),
        ("prd", "prd"),
    ):
        frame.Bind(wx.EVT_MENU, lambda _e, s=stem: open_doc(host, s), id=ids[name])
    return list(ids.values())
