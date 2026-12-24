"""What every QuillPress window is *for* -- the F1 help's closing paragraph.

The same shape as every other family app's catalogue (Quill Weather's and
QUILL Transcribe's are the templates): wx-free, keyed by **window title**
because the title is what a window already announces and what a person quotes
back, and composed by :mod:`quill.ui.app_context_help` -- the focused
control's own help first, then the purpose of the window.

Gated (GATE-QUILLPRESS-HELP, ``quill/tools/quillpress_help_audit.py``): every
window title constructed in ``quill/apps/quillpress*.py`` and in the
QuillPress-only workflows (``quill/ui/wordpress_press_*.py``) must resolve
here. Most of what QuillPress opens is QUILL's shared WordPress and Forms
engine (``quill/ui/wordpress_*``, ``quill/ui/forms_*``); the windows reached
straight from QuillPress's menus are listed too, so F1 in them says what they
are for *here*.

Wording: one to three sentences, to the person, no key-by-key tours.
"""

from __future__ import annotations

from quill.core.wordpress.workbench_help_topics import PURPOSE as _WORKBENCH_PURPOSE

__all__ = [
    "GENERIC_PURPOSE",
    "PREFIX_PURPOSES",
    "PURPOSES",
    "is_known_title",
    "purpose_for_title",
]

#: Surface purposes by exact window title.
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
    "Move to Trash": (
        "Confirm moving the chosen page or post to its site's Trash. WordPress keeps "
        "trashed items for a while, and Restore as Draft brings one back."
    ),
    "Restore as Draft": (
        "Confirm bringing the chosen page or post back from the Trash as a draft, which "
        "only people who can edit the site see."
    ),
    # -- the shared WordPress and Forms windows QuillPress's menus open ------------
    "Connect a WordPress Site": (
        "Connect QuillPress to a WordPress site so you can write, open and publish its "
        "pages and posts. You approve the connection in your browser, on the site "
        "itself; you can connect as many sites as you like."
    ),
    "Paste the Application Password": (
        "WordPress is showing a new application password in your browser. Copy it there, "
        "come back, and paste it here to finish connecting the site."
    ),
    "Your WordPress Username": (
        "The username you approved QuillPress with in the browser, so the connection "
        "signs in as you."
    ),
    "Open Page or Post": (
        "Choose what kind of item to open: posts are dated articles, pages are lasting "
        "pages such as About or Contact, and any other kinds are the site's own."
    ),
    "Open Local Draft": (
        "Your WordPress working copies on this computer, newest first. Open one to "
        "carry on where you left off; nothing is sent to the site by opening it."
    ),
    "Open by Web Address": (
        "Paste or type the address of any page or post on one of your connected sites "
        "to open it for editing."
    ),
    "Save Draft to Site": (
        "This item is already published. Update keeps it on the site with your changes; "
        "a draft takes it off the site, where only people who can edit it see it."
    ),
    "Schedule Publish": (
        "Choose when this page or post publishes on its site. Nothing is sent until you confirm."
    ),
    "Undo Publish": (
        "Confirm taking back the publish you just made: an update puts the previous "
        "text back on the site, and a first publish returns the item to a draft."
    ),
    "Previous Versions": (
        "Earlier versions of this document, newest first: the ones QuillPress kept and "
        "the site's own history. Each row says when, the title, and why it was kept."
    ),
    "Undo Site Fix": (
        "Fixes and replacements made across a site, newest first. Undo puts each page "
        "back as it was, except pages changed on the site since."
    ),
    "WordPress Sites": (
        "Your connected WordPress sites. The default site is where New and Open start; "
        "every document stays with the site it came from."
    ),
    "New Form": (
        "Start a form from a template. It is written as plain text in the QAF form "
        "language, saved and opened, and you can change anything afterwards."
    ),
    "Check This Form": (
        "What to fix in this form, most serious first. Go to It takes you to the line; "
        "Check Again after you change it."
    ),
    "Form Properties": ("Everything about this form that is not a question."),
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
        "Type in Your message and press Enter; the reply is read aloud and added above."
    ),
    "Choose Your AI": (
        "Choose where QuillPress's AI comes from: QUILL's free AI, your ChatGPT plan or "
        "your own key. The list says which is in use; Enter uses the selected one or "
        "signs in to it."
    ),
}

#: Surface purposes by title prefix, for titles that carry a name.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        # "Open from My Blog".
        "Open from ",
        "The pages and posts on this site. Filter by type and status, then press Enter on "
        "an item to open it; from here you can also move one to the Trash or restore it.",
    ),
    (
        # "Publish on My Blog", "Update on My Blog".
        "Publish on ",
        "Confirm publishing this page or post on the site named in the title, where "
        "everyone can see it.",
    ),
    (
        "Update on ",
        "Confirm updating the published page or post on the site named in the title "
        "with your changes.",
    ),
    (
        # "New Post", "New Page".
        "New ",
        "Start a new page or post: its title and the details WordPress keeps with it. "
        "Nothing is sent to the site until you choose Save Draft to Site or Publish.",
    ),
    (
        # "Picture: harbour.jpg".
        "Picture: ",
        "Everything about one picture on this page: what it says to someone who cannot "
        "see it, its caption, how wide it shows, and whether it represents the page.",
    ),
    (
        # "Upload: harbour.jpg".
        "Upload: ",
        "What the site's Media Library keeps with this file. Upload sends the file and "
        "these details; Cancel skips this file and the others carry on.",
    ),
    (
        "WordPress Workbench",
        _WORKBENCH_PURPOSE,
    ),
    (
        "Help:",
        "This is the help window itself: the control you were on first, then what "
        "the window you were in is for. Escape returns you to it.",
    ),
)

#: The honest fallback for a surface the catalogue does not know. The gate
#: keeps it from being reachable from any window QuillPress builds itself.
GENERIC_PURPOSE = (
    "A QuillPress window. Tab moves between its controls, Escape closes it, and F1 "
    "on any control explains that control."
)


def purpose_for_title(title: str) -> str:
    """The purpose paragraph for a window titled *title* (never empty)."""
    stripped = title.strip()
    exact = PURPOSES.get(stripped)
    if exact:
        return exact
    for prefix, purpose in PREFIX_PURPOSES:
        if stripped.startswith(prefix):
            return purpose
    return GENERIC_PURPOSE


def is_known_title(title: str) -> bool:
    """True when *title* resolves to an authored purpose (the gate's check)."""
    stripped = title.strip()
    if stripped in PURPOSES:
        return True
    return any(stripped.startswith(prefix) for prefix, _p in PREFIX_PURPOSES)
