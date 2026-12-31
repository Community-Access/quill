"""What every QuillVille window is *for* -- the F1 help's closing paragraph.

The same shape as every other family app's catalogue (QUILL Transcribe's is
the template): wx-free, keyed by **window title** because the title is what a
window already announces and what a person quotes back, and composed by
:mod:`quill.ui.app_context_help` -- the focused control's own help first,
then the purpose of the window.

Gated (GATE-QUILLVILLE-HELP, ``quill/tools/quillville_help_audit.py``): every
window title constructed in ``quill/apps/quillville*.py`` must resolve here.
The shared windows QuillVille opens (Release Channel, Find a Setting or
Command, the update offer) are listed too, so F1 in them says what they are
for *here*.

Wording: one to three sentences, to the person, no key-by-key tours.
"""

from __future__ import annotations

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
    "QuillVille": (
        "QuillVille knows every QUILL app: whether it is on this computer, whether it "
        "is running, and whether a newer version is out. On the Apps page, type what "
        "you want to do to find an app, then open, install or update it with the "
        "button or the Apps menu. The What's New page lists the new releases of the "
        "apps QuillVille offers, and the Notifications page the family's messages. "
        "F6 reaches the status bar."
    ),
    # -- its own windows ---------------------------------------------------------
    "Check the Family": (
        "A report on every QUILL app installed here: whether its program is where it "
        "should be, its version, and whether it is registered with the shared runtime. "
        "Copy puts the whole report on the clipboard, ready to send to support."
    ),
    "Emergency Removal": (
        "What the QUILL Emergency Removal Tool does and when to use it: it removes every "
        "QUILL product, QuillVille included, when the normal Uninstall does not work or "
        "leaves things behind. Run the Tool closes QuillVille and starts it in a PowerShell "
        "window of its own; it changes nothing until you confirm. Read the Guide opens its "
        "guide in your browser."
    ),
    "Back Up Family Settings": (
        "Choose where to save one zip file with the settings of every QUILL app. "
        "Caches, logs and recordings are left out, and so are passwords and keys."
    ),
    "Restore Family Settings": (
        "Choose a family settings backup to read back. QuillVille then says which "
        "apps it will change and asks you to close them first; nothing is written "
        "until you agree."
    ),
    # -- the welcome, shown once (qv.md 1a); titles from core.quillville.welcome --
    "Welcome to QuillVille (1 of 4)": (
        "The welcome QuillVille shows the first time it opens: four short pages. "
        "Next moves on, Back goes back, and Skip or Escape closes it at any point. "
        "Help, Welcome Again brings it back."
    ),
    "Installed or Portable? (2 of 4)": (
        "Choose what every app QuillVille downloads will be. Installed apps go in "
        "Program Files, appear in Start and update themselves. Portable apps go in a "
        "folder you choose and write nothing to Windows. One app can still differ "
        "later, with Install with Installer or Install as Portable on the Apps menu."
    ),
    "Updates (3 of 4)": (
        "Choose whether QuillVille installs updates for apps that are closed, or asks "
        "you first, and whether new apps follow Stable releases or Beta test builds."
    ),
    "Your First Apps (4 of 4)": (
        "Check any app you would like now; Finish installs the checked ones with the "
        "choices you made. Finish with nothing checked just opens the list."
    ),
    "Folder for Portable Apps": (
        "Choose the folder portable apps go in, for example one on a USB stick. "
        "Each app gets its own folder inside it."
    ),
    "Find a Setting or Command": (
        "Every menu command in QuillVille, searchable by name. Type part of a name; "
        "Down moves into the matches; Enter does the highlighted one."
    ),
    "Update downloaded": (
        "A new QuillVille is on disk and ready. Install and restart applies it and "
        "relaunches -- your settings are kept -- or Open folder shows the installer."
    ),
}

_DOWNLOAD_PURPOSE = (
    "What each download QuillVille is doing, in words: one line per app, saying how "
    "much has arrived and about how long is left, then checking the download and "
    "starting the installer, and at the end the result, with a bar beside it. "
    "QuillVille's main window stays usable; Alt+Tab goes between them. Cancel, or "
    "Escape, stops every download still going and deletes what had arrived."
)

_UPDATE_PURPOSE = (
    "What an app's update is doing after the app closed for it: one line saying what "
    "is happening, and a bar beside it. Cancel stops the update before anything is "
    "changed, and is offered only while that is safe. Close, or Escape, closes this "
    "window only: the update keeps going, and the app opens again by itself and says "
    "how it went."
)

#: Purposes for windows whose titles carry live data, matched by prefix.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    # The download window (quill/apps/quillville_progress.py): "Downloading QUILL
    # Scan 1.3.0", "Downloading 2 apps", then "Finished downloading ...".
    ("Downloading", _DOWNLOAD_PURPOSE),
    ("Finished downloading", _DOWNLOAD_PURPOSE),
    # The update window (quill/apps/quillville_update_window.py): "Updating Quill
    # Radio", then "Finished updating Quill Radio".
    ("Updating ", _UPDATE_PURPOSE),
    ("Finished updating ", _UPDATE_PURPOSE),
    # The window itself, while its title says how many notifications are new
    # ("QuillVille, 2 new notifications", quill/apps/quillville_messages.py).
    ("QuillVille, ", PURPOSES["QuillVille"]),
    # A status bar cell's Help for This Cell (quill/apps/quillville_status.py).
    (
        "Status bar help: ",
        "What one cell of the status bar shows, and what Enter does on it. F6 "
        "reaches the status bar; Left and Right move between its cells.",
    ),
    # Apps > Update Notes for This App (quillville-hub.md 4.2a).
    (
        "Update Notes for ",
        "What changed in this app in every version newer than the one on this "
        "computer, newest first, each under a line naming the version and when it "
        "was released, to read with the arrow keys. Copy puts them on the clipboard.",
    ),
    # The question Update asks first, with the same notes ("Update Quill Radio").
    (
        "Update ",
        "Whether to update this app, with what the update changes: every version "
        "newer than the one on this computer, newest first. Update downloads and "
        "installs it; Cancel, or Escape, changes nothing. Copy puts the notes on the "
        "clipboard.",
    ),
    (
        "Help:",
        "This is the help window itself: the control you were on first, then "
        "what the window you were in is for. Escape returns you to it.",
    ),
)

GENERIC_PURPOSE = (
    "A QuillVille window. Tab moves between its controls, Escape closes it, "
    "and F1 on any control explains that control."
)

# Release channels (joined 2026-10-24): the shared windows (quill/ui/updates)
# take their titles and purposes from one place, so a title can never ship
# without its F1 paragraph.
from quill.core.updater.wording import window_titles as _channel_windows  # noqa: E402

PURPOSES.update(_channel_windows("QuillVille"))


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
