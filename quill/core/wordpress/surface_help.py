"""What the shared WordPress and Forms windows are *for* -- F1's closing paragraph.

QUILL's editor and QuillPress open the same WordPress and Forms windows
(``quill/ui/wordpress_*.py``, ``quill/ui/forms_*.py``), so they answer F1 from
this one catalogue: QUILL's resolver
(:func:`quill.ui.context_help.quill_window_purpose`) and QuillPress's
(:mod:`quill.core.quillpress_surface_help`) both consult it, and both products
say the same thing about the same window. The wording is therefore
product-neutral: it never names the editor it is running in.

Gated (GATE-WORDPRESS-HELP, ``quill/tools/wordpress_help_audit.py``): every
window title the shared modules construct must resolve here, or be listed in
the gate's ``TITLE_EXEMPT``. Those exemptions are the generic dialogs
(``ask_choice``, ``show_list``, ``show_report``...) whose title comes from the
caller: each caller passes its own purpose, the dialog sets it with
``SetHelpText`` on itself, and F1 speaks that when no catalogue knows the
title (:func:`quill.ui.app_context_help.topics_for`). The windows people
reach most are also named here, so their purpose is published in
``docs/f1-help-reference.md``.

Wx-free. Wording: one to three sentences, to the person, no key-by-key tours.
"""

from __future__ import annotations

from quill.core.wordpress.workbench_help_topics import PURPOSE as _WORKBENCH_PURPOSE

__all__ = [
    "GENERIC_PURPOSE",
    "PREFIX_PURPOSES",
    "PURPOSES",
    "is_known_title",
    "purpose_for_title",
    "shared_purpose",
]

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    # -- connecting a site ---------------------------------------------------
    "Connect a WordPress Site": (
        "Connect a WordPress site so you can write, open and publish its pages and posts. "
        "You approve the connection in your browser, on the site itself; you can connect "
        "as many sites as you like."
    ),
    "Paste the Application Password": (
        "WordPress is showing a new application password in your browser. Copy it there, "
        "come back, and paste it here to finish connecting the site."
    ),
    "Your WordPress Username": (
        "The username you approved the connection with in the browser, so the connection "
        "signs in as you."
    ),
    "WordPress Sites": (
        "Your connected WordPress sites. The default site is where New and Open start; "
        "every document stays with the site it came from."
    ),
    # -- opening and saving ----------------------------------------------------
    "Open Page or Post": (
        "Choose what kind of item to open: posts are dated articles, pages are lasting "
        "pages such as About or Contact, and any other kinds are the site's own."
    ),
    "Open Local Draft": (
        "Your WordPress working copies on this computer, newest first. Open one to carry "
        "on where you left off; nothing is sent to the site by opening it."
    ),
    "Open by Web Address": (
        "Paste or type the address of any page or post on one of your connected sites to "
        "open it for editing."
    ),
    "Save Draft to Site": (
        "This item is already published. Update keeps it on the site with your changes; a "
        "draft takes it off the site, where only people who can edit it see it."
    ),
    "Schedule Publish": (
        "Choose when this page or post publishes on its site. Nothing is sent until you confirm."
    ),
    "Undo Publish": (
        "Confirm taking back the publish you just made: an update puts the previous text "
        "back on the site, and a first publish returns the item to a draft."
    ),
    "Previous Versions": (
        "Earlier versions of this document, newest first: the ones kept on this computer "
        "and the site's own history. Each row says when, the title, and why it was kept."
    ),
    "Undo Site Fix": (
        "Fixes and replacements made across a site, newest first. Undo puts each page back "
        "as it was, except pages changed on the site since."
    ),
    "Move to Trash": (
        "Confirm moving the chosen page or post to its site's Trash. WordPress keeps "
        "trashed items for a while, and Restore as Draft brings one back."
    ),
    # -- forms -------------------------------------------------------------------
    "New Form": (
        "Start a form from a template. It is written as plain text in the QAF form "
        "language, saved and opened, and you can change anything afterwards."
    ),
    "Check This Form": (
        "What to fix in this form, most serious first. Go to It takes you to the line; "
        "Check Again after you change it."
    ),
    "Form Properties": "Everything about this form that is not a question.",
}

#: Surface purposes by title prefix, for titles that carry live data (a site's
#: name, a picture's file name, a form's title). Longest prefixes first where
#: one starts another.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        # "Open from My Blog".
        "Open from ",
        "The pages and posts on this site. Filter by type and status, then press Enter on an "
        "item to open it; from here you can also move one to the Trash or restore it.",
    ),
    (
        # "Publish on My Blog".
        "Publish on ",
        "Confirm publishing this page or post on the site named in the title, where everyone "
        "can see it.",
    ),
    (
        # "Update on My Blog".
        "Update on ",
        "Confirm updating the published page or post on the site named in the title with "
        "your changes.",
    ),
    (
        # "New Post", "New Page".
        "New ",
        "Start a new page or post: its title and the details WordPress keeps with it. Nothing "
        "is sent to the site until you choose Save Draft to Site or Publish.",
    ),
    (
        # "Picture: harbour.jpg".
        "Picture: ",
        "Everything about one picture on this page: what it says to someone who cannot see "
        "it, its caption, how wide it shows, and whether it represents the page.",
    ),
    (
        # "Upload: harbour.jpg".
        "Upload: ",
        "What the site's Media Library keeps with this file. Upload sends the file and these "
        "details; Cancel skips this file and the others carry on.",
    ),
    (
        # "Play: Episode 12".
        "Play: ",
        "Plays this audio or video from its site, streamed over HTTPS; nothing is saved on "
        "this computer. Closing the window stops playback.",
    ),
    (
        # "REST Console - My Blog".
        "REST Console - ",
        "Send any request to this site's REST API. Reads go at once; a write shows a preview "
        "first and goes to Change History. The answer is a tree below.",
    ),
    (
        # "Fill It In Yourself: Contact us".
        "Fill It In Yourself: ",
        "Your form as a visitor meets it. Tab through the questions and answer them; rules "
        "show and hide questions as you go. Submit sends nothing: it shows what would have "
        "been sent.",
    ),
    (
        "WordPress Workbench",
        _WORKBENCH_PURPOSE,
    ),
)

#: The honest fallback for a title this catalogue does not know.
GENERIC_PURPOSE = (
    "A WordPress or Forms window. Tab moves between its controls, Escape closes it, and F1 "
    "on any control explains that control."
)


def shared_purpose(title: str) -> str:
    """The authored purpose for *title*, or ``""`` when this catalogue does not know it.

    What QUILL's and QuillPress's resolvers call, so each can fall through to
    its own catalogue and then to the window's own help.
    """
    stripped = title.strip()
    exact = PURPOSES.get(stripped)
    if exact:
        return exact
    for prefix, purpose in PREFIX_PURPOSES:
        if stripped.startswith(prefix):
            return purpose
    return ""


def purpose_for_title(title: str) -> str:
    """The purpose paragraph for a window titled *title* (never empty)."""
    return shared_purpose(title) or GENERIC_PURPOSE


def is_known_title(title: str) -> bool:
    """True when *title* resolves to an authored purpose (the gate's check)."""
    return bool(shared_purpose(title))
