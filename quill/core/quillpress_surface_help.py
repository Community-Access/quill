"""What every QuillPress window is *for* -- the F1 help's closing paragraph.

The same shape as every other family app's catalogue (Quill Weather's and
QUILL Transcribe's are the templates): wx-free, keyed by **window title**
because the title is what a window already announces and what a person quotes
back, and composed by :mod:`quill.ui.app_context_help` -- the focused
control's own help first, then the purpose of the window.

Gated (GATE-QUILLPRESS-HELP, ``quill/tools/quillpress_help_audit.py``): every
window title constructed in ``quill/apps/quillpress*.py`` and in the
QuillPress-only workflows (``quill/ui/wordpress_press_*.py``) must resolve
here. Most of what QuillPress opens is the WordPress and Forms engine it
shares with QUILL (``quill/ui/wordpress_*``, ``quill/ui/forms_*``); those
windows answer from the shared catalogue,
:mod:`quill.core.wordpress.surface_help` (GATE-WORDPRESS-HELP), which this
one consults rather than copies -- so QUILL and QuillPress say the same thing
about the same window.

Wording: one to three sentences, to the person, no key-by-key tours.
"""

from __future__ import annotations

from quill.core.family_backup_help import family_backup_purposes
from quill.core.wordpress import surface_help as _shared

__all__ = [
    "GENERIC_PURPOSE",
    "PREFIX_PURPOSES",
    "PURPOSES",
    "is_known_title",
    "purpose_for_title",
]

#: QuillPress's own windows, by exact title. The shared WordPress and Forms
#: windows are in :data:`quill.core.wordpress.surface_help.PURPOSES`.
PURPOSES: dict[str, str] = {
    # -- the window --------------------------------------------------------------
    "QuillPress": (
        "QuillPress writes and publishes WordPress pages and posts. Document holds the "
        "text you are working on, kept on this computer until you choose Save Draft to "
        "Site or Publish; the File and WordPress menus open, save and publish, and Forms "
        "builds forms. Waiting sends, when it shows, lists what is still to reach a site."
    ),
    # -- QuillPress's own windows --------------------------------------------------
    "Check Before Publishing": (
        "The automatic check found something to fix before this page goes out. Fix goes "
        "to the first issue, Publish Anyway goes on to the confirmation, and Cancel or "
        "Escape publishes nothing."
    ),
    "Open Document as Page": (
        "Turn a Word or Rich Text document into a draft page on one of your sites: choose "
        "the site, then the file. You are shown what the page will hold before anything "
        "is sent, and its pictures go to the Media Library."
    ),
    "Undo Page Import": (
        "Take back the draft page you just made from a document: it moves to the site's "
        "Trash. The pictures it uploaded stay in the Media Library."
    ),
    "Undo Publish Time": (
        "How long after publishing Ctrl+Z undoes the publish in this window, rather than "
        "your typing. After that time, or with Off, Ctrl+Z always undoes text."
    ),
    "Restore as Draft": (
        "Confirm bringing the chosen page or post back from the Trash as a draft, which "
        "only people who can edit the site see."
    ),
    "Command Palette": (
        "Find and run a QuillPress command by typing part of its name; the list "
        "narrows as you type, and Enter runs the selected command."
    ),
    "About QuillPress": ("Which version of QuillPress this is."),
    "Family News": (
        "Messages from the QUILL family about QuillPress: new releases, changes and "
        "notices. Read one with the arrow keys."
    ),
    "Ask": (
        "A conversation with whichever AI is in use about the document you are writing. "
        "Type in Your message and send it with Enter, or Control+Enter if you chose that; the "
        "reply is read aloud and added above."
    ),
    "Choose Your AI": (
        "Choose where QuillPress's AI comes from: QUILL's free AI, your ChatGPT plan or "
        "your own key. The list says which is in use; Enter uses the selected one or "
        "signs in to it."
    ),
    **family_backup_purposes(
        "QuillPress's list of sites",
        "The pages and posts you keep on this computer are left out too.",
    ),
}

#: QuillPress's own purposes by title prefix. The shared ones ("Open from ",
#: "Publish on ", "New "...) are in the shared catalogue.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        "Help:",
        "This is the help window itself: the control you were on first, then what "
        "the window you were in is for. Escape returns you to it.",
    ),
)

#: The honest fallback for a surface neither catalogue knows. The gate keeps
#: it from being reachable from any window QuillPress builds itself.
GENERIC_PURPOSE = (
    "A QuillPress window. Tab moves between its controls, Escape closes it, and F1 "
    "on any control explains that control."
)


def _own_prefix(title: str) -> str:
    for prefix, purpose in PREFIX_PURPOSES:
        if title.startswith(prefix):
            return purpose
    return ""


def purpose_for_title(title: str) -> str:
    """The purpose paragraph for a window titled *title* (never empty).

    QuillPress's own exact titles first, then the shared WordPress and Forms
    catalogue (exact titles before its prefixes, so "New Form" is not taken
    by "New "), then QuillPress's own prefixes, then the generic floor.
    """
    stripped = title.strip()
    return (
        PURPOSES.get(stripped)
        or _shared.shared_purpose(stripped)
        or _own_prefix(stripped)
        or GENERIC_PURPOSE
    )


def is_known_title(title: str) -> bool:
    """True when *title* resolves to an authored purpose (the gate's check)."""
    return purpose_for_title(title) != GENERIC_PURPOSE
