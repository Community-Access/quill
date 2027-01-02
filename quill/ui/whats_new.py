"""Help > What's New and Help > Changelog, opened as HTML in the browser.

**What's New** (:func:`open_whats_new`) is the running version's own notes,
``docs/whats-new-<MAJOR>.<MINOR>.<PATCH>.html``, the exact name the family's one
rule builds from the running version (:mod:`quill.core.whats_new_names`,
:func:`find_whats_new`). No other version's page is ever shown. When this copy
has none it asks whether to open the full changelog instead -- Yes, the
default, does; No closes quietly. **Changelog** (:func:`open_changelog`) is
every version's changes. Both rows sit side by side on every app's Help menu
(2026-12-27; until then What's New was the changelog).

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

When no changelog is on disk at all, Changelog opens the app's changelog on
quillforall.org instead (:data:`ONLINE_CHANGELOGS`) and says so. Until Quill
Radio 4.0.1 it said "was not found in this build" and stopped: a dead end for a
listener whose copy was installed without its documentation (the installers'
Compact type, or a Custom install with Documentation unchecked, which an upgrade
then remembers), or who started the app from another QuillVille app, which
handed it that app's folder (``quill.core.app_launcher.sibling_environment``).
Since 4.0.1 the installers also put the changelog in the required component, so
the online page is the last resort rather than the usual answer.

The same lookup opens an app's other bundled documents by file stem
(:func:`open_app_document`): QuillBeacon's Help > User Guide is the first, as
its frame is not on the app shell whose ``open_app_document`` the others use.

Callers pass their own ``announce``, so the result -- opened, or why not -- is
spoken the way each app speaks. Only the Yes/No question (:func:`ask_yes_no`)
and the one-line menu rows for an app shell (:func:`append_whats_new_item`,
:func:`append_changelog_item`) touch wx, and import it when called.
"""

from __future__ import annotations

import os
import webbrowser
from collections.abc import Callable
from pathlib import Path
from typing import Any

__all__ = [
    "APP_MENU_LABEL",
    "CHANGELOG_MENU_LABEL",
    "ONLINE_CHANGELOGS",
    "ONLINE_DOCS_INDEX",
    "append_changelog_item",
    "append_whats_new_item",
    "append_whats_new_rows",
    "ask_yes_no",
    "changelog_candidates",
    "doc_candidates",
    "find_changelog",
    "find_doc",
    "find_whats_new",
    "host_asker",
    "insert_whats_new_rows",
    "online_changelog",
    "open_app_document",
    "open_changelog",
    "open_whats_new",
    "running_version",
    "whats_new_candidates",
]

#: The row in a standalone app's Help menu, on the key every one of them gives
#: it. The two editors are keyless instead (keymap.py's help.whats_new), and
#: Quill Radio writes What's &New because its What Is This? owns W.
APP_MENU_LABEL = "&What's New\tCtrl+Shift+F1"

#: Help > Changelog, beside What's New in every standalone app: every version's
#: changes, where What's New is the running version's. Alt+Shift+F12 is free in
#: every standalone app, and the F-keys past F9 are where a rarely used command
#: goes (rule 9). The two editors keep it keyless, as they keep What's New
#: (keymap.py's help.changelog says why). H, not C: C is Check for Updates on
#: most of the family's Help menus.
CHANGELOG_MENU_LABEL = "C&hangelog\tAlt+Shift+F12"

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
    "quillscan": "https://quillforall.org/docs/quillscan-changelog.html",
    "quillpress": "https://quillforall.org/docs/quillpress-changelog.html",
    "quillgithub": "https://quillforall.org/docs/quillgithub-changelog.html",
    "capture": ONLINE_DOCS_INDEX,
    "social": ONLINE_DOCS_INDEX,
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


def running_version(app: str) -> str:
    """The version of the copy that is running, as its installer recorded it.

    :func:`quill.core.release_catalog.installed_version` reads the copy's own
    marker first (GATE-OWNVER), so a runtime carrying a newer sibling constant
    still asks for the notes of the version that was installed. Never raises.
    """
    try:
        from quill.core.release_catalog import installed_version

        return installed_version(app)
    except Exception:  # noqa: BLE001 - an unknown app has no version to look up
        return ""


def whats_new_candidates(
    app: str, version: str, *, folders: list[Path] | None = None
) -> list[Path]:
    """Every place *app*'s What's New page for *version* may be, most specific first.

    Named by the family's one rule (:mod:`quill.core.whats_new_names`): the
    shipped ``whats-new-<M.m.p>`` in each docs folder, then, in a checkout, the
    source ``docs/release/whats-new/whats-new-<app>-<M.m.p>``. HTML before
    Markdown in each. Empty when *version* is not a version.
    """
    from quill.core.whats_new_names import release_page, shipped_name

    if not shipped_name(version):
        return []
    roots: list[Path] = []
    for candidate in doc_candidates(app, "whats-new", folders=folders):
        if candidate.parent not in roots:
            roots.append(candidate.parent)
    found = [root / shipped_name(version, suffix) for root in roots for suffix in (".html", ".md")]
    for suffix in (".html", ".md"):
        page = release_page(_REPO_ROOT, app, version, suffix)
        if page is not None:
            found.append(page)
    return found


def find_whats_new(app: str, version: str, *, folders: list[Path] | None = None) -> Path | None:
    """*app*'s What's New page for exactly *version*, or None.

    The name comes from the rule, never from a search: no other version's page
    is ever shown (4.0.0's notes are not 4.0.1's), and without the exact page
    Help > What's New offers the changelog instead.
    """
    for candidate in whats_new_candidates(app, version, folders=folders):
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


#: Asks a Yes/No question: ``(question, title) -> True`` for Yes.
Ask = Callable[[str, str], bool]


def ask_yes_no(
    parent: Any,
    title: str,
    question: str,
    *,
    show_modal: Callable[[Any, str], int] | None = None,
    wx_module: Any = None,
) -> bool:
    """Yes, the default, is True; No, Escape and the close box are False.

    Shown through :func:`quill.ui.dialog_contract.show_modal_dialog`, or the
    host's own modal runner, so the keyboard contract is every window's.
    """
    if wx_module is None:
        import wx as wx_module
    wx = wx_module
    runner = show_modal
    if runner is None:
        from quill.ui.dialog_contract import show_modal_dialog

        def runner(dialog: Any, label: str) -> int:
            return show_modal_dialog(dialog, label)

    style = wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION
    with wx.MessageDialog(parent, question, title, style) as dialog:
        return bool(runner(dialog, title) == wx.ID_YES)


def host_asker(host: Any) -> Ask:
    """A Yes/No asker on *host*'s window, through the host's own modal runner."""
    parent = getattr(host, "frame", None) or host
    runner = getattr(host, "_show_modal_dialog", None)

    def ask(question: str, title: str) -> bool:
        show_modal: Callable[[Any, str], int] | None = None
        if callable(runner):

            def show_modal(dialog: Any, label: str) -> int:
                return int(runner(dialog, label))

        return ask_yes_no(parent, title, question, show_modal=show_modal)

    return ask


def open_whats_new(
    app: str,
    app_name: str,
    announce: Callable[[str], object],
    *,
    host: Any = None,
    ask: Ask | None = None,
    version: str | None = None,
    folders: list[Path] | None = None,
    open_url: Callable[[str], bool] = webbrowser.open,
) -> bool:
    """Help > What's New: the running version's What's New page; True when it opened.

    The page is ``docs/whats-new-<version>.html`` beside the app (QUILL's is
    ``whats-new-quill-<version>``), found by :func:`find_whats_new`. When this
    copy has none, it asks whether to open the full changelog instead. Yes, the
    default, is :func:`open_changelog`, with its online fallback; No closes and
    says nothing, because the person chose it. The question is the dialog's own
    text, which the screen reader reads, so nothing is announced beside it
    (GATE-13).

    *host* gives the question a window and a modal runner (:func:`host_asker`);
    *ask* replaces both, for tests. With neither, the changelog opens.
    """
    title = f"What's New in {app_name}"
    running = running_version(app) if version is None else version
    found = find_whats_new(app, running, folders=folders)
    if found is not None:
        return _open_found(found, title, app, found.stem, announce, open_url)
    asker = ask if ask is not None else (host_asker(host) if host is not None else None)
    if asker is not None:
        plain = running.split("+", 1)[0].strip()
        named = f"{app_name} {plain}" if plain else app_name
        question = f"What's New for {named} isn't in this copy. Open the full changelog instead?"
        if not asker(question, title):
            return False
    return open_changelog(app, app_name, announce, folders=folders, open_url=open_url)


def open_changelog(
    app: str,
    app_name: str,
    announce: Callable[[str], object],
    *,
    folders: list[Path] | None = None,
    open_url: Callable[[str], bool] = webbrowser.open,
) -> bool:
    """Help > Changelog: every version's changes, in the browser; True when it opened.

    Every outcome is spoken through *announce*, because the browser taking focus
    is the only other sign anything happened. A copy with no changelog on disk
    opens the published one (:func:`online_changelog`) and says that it did,
    rather than ending at "not found".
    """
    title = f"{app_name} Changelog"
    found = find_doc(app, "CHANGELOG", folders=folders)
    if found is None:
        url = online_changelog(app)
        if open_url(url):
            announce(f"{title} is not in this copy, so it opened online in your browser")
            return True
        announce(f"{title} is not in this copy. Read it online at {url}")
        return False
    return _open_found(found, title, app, "CHANGELOG", announce, open_url)


def _open_found(
    found: Path,
    title: str,
    app: str,
    stem: str,
    announce: Callable[[str], object],
    open_url: Callable[[str], bool],
) -> bool:
    """Open *found* (rendered first when it is Markdown) and say how it went."""
    try:
        target = _rendered(found, title, app, stem)
    except (OSError, UnicodeDecodeError) as error:
        # A document saved in another encoding is a file that cannot be
        # shown, said as such -- not a traceback out of a Help menu row.
        announce(f"Could not open {title}: {error}")
        return False
    if open_url(target.as_uri()):
        announce(f"Opened {title} in your browser")
        return True
    announce(f"{title} is at {target}")
    return False


def open_app_document(
    app: str,
    stem: str,
    title: str,
    announce: Callable[[str], object],
    *,
    folders: list[Path] | None = None,
    open_url: Callable[[str], bool] = webbrowser.open,
) -> bool:
    """Open *app*'s document *stem* in the browser as *title*; True when it opened.

    The web page opens when this copy carries none, as the changelog's does.
    """
    found = find_doc(app, stem, folders=folders)
    if found is None:
        from quill.core.online_docs import open_online

        return open_online(app, stem, title, announce, open_url)
    return _open_found(found, title, app, stem, announce, open_url)


def append_whats_new_item(
    host: Any, menu: Any, app: str, app_name: str, *, label: str = APP_MENU_LABEL
) -> Any:
    """Append Help > What's New to *menu*, bound on *host*'s frame; returns its id.

    For the app-shell family (a ``frame``, an ``_announce`` and, where it has
    one, ``_keep_menu_ids`` -- a ``wx.NewIdRef`` nothing holds is recycled, and a
    recycled id is a row that stops firing).
    """
    return _append_item(
        host, menu, label, lambda: open_whats_new(app, app_name, host._announce, host=host)
    )


def append_changelog_item(
    host: Any, menu: Any, app: str, app_name: str, *, label: str = CHANGELOG_MENU_LABEL
) -> Any:
    """Append Help > Changelog to *menu*, beside What's New; returns its id."""
    return _append_item(host, menu, label, lambda: open_changelog(app, app_name, host._announce))


def append_whats_new_rows(host: Any, menu: Any, app: str, app_name: str) -> tuple[Any, Any]:
    """Help > What's New and Help > Changelog, side by side; returns both ids."""
    return (
        append_whats_new_item(host, menu, app, app_name),
        append_changelog_item(host, menu, app, app_name),
    )


def insert_whats_new_rows(
    host: Any, menu: Any, position: int, app: str, app_name: str
) -> tuple[Any, Any]:
    """:func:`append_whats_new_rows`, inserted at *position* rather than appended."""
    return (
        _append_item(
            host,
            menu,
            APP_MENU_LABEL,
            lambda: open_whats_new(app, app_name, host._announce, host=host),
            position,
        ),
        _append_item(
            host,
            menu,
            CHANGELOG_MENU_LABEL,
            lambda: open_changelog(app, app_name, host._announce),
            position + 1,
        ),
    )


def _append_item(
    host: Any, menu: Any, label: str, run: Callable[[], object], position: int | None = None
) -> Any:
    import wx

    item_id = wx.NewIdRef()
    if position is None:
        menu.Append(item_id, label)
    else:
        menu.Insert(position, item_id, label)
    host.frame.Bind(wx.EVT_MENU, lambda _e: run(), id=item_id)
    keep = getattr(host, "_keep_menu_ids", None)
    if callable(keep):
        keep(item_id)
    return item_id
