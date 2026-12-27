"""Help > What's New: an app's changelog, opened as HTML in the browser.

One module for the whole family, because the question is the same everywhere --
"what changed in this app?" -- and so is the answer: the ``CHANGELOG`` every app
already renders to HTML beside its user guide. Ten copies of the lookup would be
ten chances for one of them to look in the wrong folder, which is how Quill
Radio 3.0 lost its User Guide (``quill.core.app_folders``).

Where a changelog is looked for, in order:

* a packaged build's own ``docs\\`` beside the program (the launcher's folder,
  never the shared runtime's, which holds no documents);
* this checkout's ``standalone/<app>/docs`` -- or, for QUILL itself, the
  repository root, where QUILL's own changelog lives.

HTML is preferred because that is what a browser shows properly. A Markdown
changelog is the fallback, rendered through the same preview renderer the app
shells use and cached in the data folder, so a dev run is not empty-handed.

When no copy is on disk at all, What's New opens the app's changelog on
quillforall.org instead (:data:`ONLINE_CHANGELOGS`) and says so. Until Quill
Radio 4.0.1 it said "was not found in this build" and stopped: a dead end for a
listener whose copy was installed without its documentation (the installers'
Compact type, or a Custom install with Documentation unticked, which an upgrade
then remembers), or who started the app from another QuillVille app, which
handed it that app's folder (``quill.core.app_launcher.sibling_environment``).
Since 4.0.1 the installers also put the changelog in the required component, so
the online page is the last resort rather than the usual answer.

The same lookup opens an app's other bundled documents by file stem
(:func:`open_app_document`): QuillBeacon's Help > User Guide is the first, as
its frame is not on the app shell whose ``open_app_document`` the others use.

Callers pass their own ``announce``, so the result -- opened, or why not -- is
spoken the way each app speaks. Only :func:`append_whats_new_item`, the
one-line menu row for an app shell, touches wx, and imports it when called.
"""

from __future__ import annotations

import os
import webbrowser
from collections.abc import Callable
from pathlib import Path
from typing import Any

__all__ = [
    "APP_MENU_LABEL",
    "ONLINE_CHANGELOGS",
    "ONLINE_DOCS_INDEX",
    "append_whats_new_item",
    "changelog_candidates",
    "doc_candidates",
    "find_changelog",
    "find_doc",
    "online_changelog",
    "open_app_document",
    "open_whats_new",
]

#: The row in a standalone app's Help menu, on the key every one of them gives
#: it. The two editors are keyless instead (keymap.py's help.whats_new), and
#: Quill Radio writes What's &New because its What Is This? owns W.
APP_MENU_LABEL = "&What's New\tCtrl+Shift+F1"

#: The repository root (``quill/ui/whats_new.py`` -> two levels up).
_REPO_ROOT = Path(__file__).resolve().parents[2]

#: QUILL itself keeps its changelog at the repository root, not under standalone/.
_QUILL_APP = "quill"

#: The family's documentation page on quillforall.org (docs/site/docs.html).
ONLINE_DOCS_INDEX = "https://quillforall.org/docs.html"

#: Each app's published changelog (docs/site/docs/<slug>-changelog.html), the
#: page What's New opens when this copy carries none. An app with no changelog
#: page of its own gets the documentation page, which links every app's.
#: tests/unit/ui/test_whats_new_changelog.py fails when an entry names a page
#: the site does not have, or an app with What's New has no entry.
ONLINE_CHANGELOGS: dict[str, str] = {
    "radio": "https://quillforall.org/docs/radio-changelog.html",
    "cast": "https://quillforall.org/docs/cast-changelog.html",
    "converter": "https://quillforall.org/docs/converter-changelog.html",
    "player": "https://quillforall.org/docs/player-changelog.html",
    "quilllite": "https://quillforall.org/docs/quilllite-changelog.html",
    "quillville": "https://quillforall.org/docs/quillville-changelog.html",
    "transcribe": "https://quillforall.org/docs/transcribe-changelog.html",
    "weather": "https://quillforall.org/docs/weather-changelog.html",
    "beacon": ONLINE_DOCS_INDEX,
    "inkwell": ONLINE_DOCS_INDEX,
    "studio": ONLINE_DOCS_INDEX,
    _QUILL_APP: ONLINE_DOCS_INDEX,
}


def online_changelog(app: str) -> str:
    """The web page that holds *app*'s changelog: its own, else the docs page."""
    return ONLINE_CHANGELOGS.get(app, ONLINE_DOCS_INDEX)


def changelog_candidates(app: str, *, folders: list[Path] | None = None) -> list[Path]:
    """Every place *app*'s changelog may be, most specific first.

    *app* is the folder name under ``standalone/`` (``"radio"``, ``"quilllite"``),
    or ``"quill"`` for QUILL itself. *folders* overrides
    :func:`quill.core.app_folders.app_folders`, for tests.
    """
    return doc_candidates(app, "CHANGELOG", folders=folders)


def doc_candidates(app: str, stem: str, *, folders: list[Path] | None = None) -> list[Path]:
    """Every place *app*'s document *stem* (``"CHANGELOG"``, ``"userguide"``) may be."""
    if folders is None:
        from quill.core.app_folders import app_folders

        folders = app_folders()
    roots = [folder / "docs" for folder in folders]
    if app == _QUILL_APP:
        roots.extend([_REPO_ROOT, _REPO_ROOT / "docs"])
    else:
        roots.append(_REPO_ROOT / "standalone" / app / "docs")
        roots.append(_REPO_ROOT / "standalone" / app)
    return [root / f"{stem}{suffix}" for root in roots for suffix in (".html", ".md")]


def find_changelog(app: str, *, folders: list[Path] | None = None) -> Path | None:
    """The first changelog that exists for *app*, or None."""
    return find_doc(app, "CHANGELOG", folders=folders)


def find_doc(app: str, stem: str, *, folders: list[Path] | None = None) -> Path | None:
    """The first copy of *app*'s document *stem* that exists, or None."""
    for candidate in doc_candidates(app, stem, folders=folders):
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def _rendered(path: Path, title: str, app: str, stem: str = "CHANGELOG") -> Path:
    """*path* itself when it is HTML; otherwise a rendered copy in the data folder.

    The copy is named for *app*, never for the changelog's folder: every
    standalone app keeps its Markdown changelog in a folder called ``docs``, so
    a folder-named cache was one file all of them overwrote, and the apps took
    turns showing each other's history.
    """
    if path.suffix.lower() == ".html":
        return path
    from quill.core.browser_preview import render_preview_html
    from quill.core.paths import app_data_dir

    html = render_preview_html(title, path.read_text(encoding="utf-8"), "markdown")
    target_dir = app_data_dir() / "whats-new"
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_app = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in app) or "app"
    target = target_dir / f"{safe_app}-{stem}.html"
    temp = target.with_suffix(".tmp")
    temp.write_text(html, encoding="utf-8")
    os.replace(temp, target)
    return target


def open_whats_new(
    app: str,
    app_name: str,
    announce: Callable[[str], object],
    *,
    folders: list[Path] | None = None,
    open_url: Callable[[str], bool] = webbrowser.open,
) -> bool:
    """Open *app*'s changelog in the browser; True when it opened.

    Every outcome is spoken through *announce*, because the browser taking focus
    is the only other sign anything happened. A copy with no changelog on disk
    opens the published one (:func:`online_changelog`) and says that it did,
    rather than ending at "not found".
    """
    title = f"What's New in {app_name}"
    if find_doc(app, "CHANGELOG", folders=folders) is None:
        url = online_changelog(app)
        if open_url(url):
            announce(f"{title} is not in this copy, so it opened online in your browser")
            return True
        announce(f"{title} is not in this copy. Read it online at {url}")
        return False
    return open_app_document(
        app,
        "CHANGELOG",
        title,
        announce,
        folders=folders,
        open_url=open_url,
    )


def open_app_document(
    app: str,
    stem: str,
    title: str,
    announce: Callable[[str], object],
    *,
    folders: list[Path] | None = None,
    open_url: Callable[[str], bool] = webbrowser.open,
) -> bool:
    """Open *app*'s bundled document *stem* in the browser as *title*; True when it opened."""
    found = find_doc(app, stem, folders=folders)
    if found is None:
        announce(f"{title} was not found in this build.")
        return False
    try:
        target = _rendered(found, title, app, stem)
    except (OSError, UnicodeDecodeError) as error:
        # A changelog saved in another encoding is a file that cannot be
        # shown, said as such -- not a traceback out of a Help menu row.
        announce(f"Could not open {title}: {error}")
        return False
    if open_url(target.as_uri()):
        announce(f"Opened {title} in your browser")
        return True
    announce(f"{title} is at {target}")
    return False


def append_whats_new_item(
    host: Any, menu: Any, app: str, app_name: str, *, label: str = APP_MENU_LABEL
) -> Any:
    """Append Help > What's New to *menu*, bound on *host*'s frame; returns its id.

    For the app-shell family (a ``frame``, an ``_announce`` and, where it has
    one, ``_keep_menu_ids`` -- a ``wx.NewIdRef`` nothing holds is recycled, and a
    recycled id is a row that stops firing).
    """
    import wx

    item_id = wx.NewIdRef()
    menu.Append(item_id, label)
    host.frame.Bind(
        wx.EVT_MENU, lambda _e: open_whats_new(app, app_name, host._announce), id=item_id
    )
    keep = getattr(host, "_keep_menu_ids", None)
    if callable(keep):
        keep(item_id)
    return item_id
