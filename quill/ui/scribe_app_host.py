"""Scribe for Documents in the family's other apps (PRD 8.3 to 8.8).

QUILL and QUILL Lite are editors, with :mod:`quill.ui.main_frame_scribe` and
:mod:`quill.apps.lite_window_scribe`. QUILL Player, Quill Converter,
QUILL Studio, QUILL Cast, Quill Beacon and QUILL Social are not, and every
one of them needs the same few things, written here once:

* :class:`AppScribeHost` -- an app's side of
  :class:`quill.ui.scribe_controller.ScribeHost`: its name, the window a
  dialog belongs to, its own announcement service, and where a result opens.
  **A result that opens in another app never opens by itself**
  (``scribe_opens_on_its_own = False``): the other app coming to the front
  would cut the one result sentence off, so the sentence ends "Open it from
  the Conversions on This Computer window." and Open Result and Next Steps open it on the person's
  command (accessibility review, 2026-11-21). The Media Player, whose results
  open in itself, says otherwise.
* :class:`AppScribeMixin` -- the shared commands on an
  :class:`~quill.ui.app_shell.AppShellFrame` app, through
  :class:`~quill.ui.scribe_entry.ScribeEntryPoints` (there is no document in
  front, so Convert This Document is not offered).
* :data:`COMMON_ROWS` and :func:`append_scribe_submenu` -- the Scribe for
  Documents submenu every app has: Conversions on This Computer, Documents in My Scribe Account,
  Scribe Status, Repeat Last Scribe Message and Options (which holds Sign In,
  Sign Out and the account). **The same keys in every app**, so a person who
  knows one knows them all: these apps show a key on every menu row, and a
  once-in-a-while command gets a key, not a short one (rule 9) -- Alt+Shift
  with F6 to F11, free in every one of these six apps, and never
  Ctrl+Alt+Shift with a letter, which AltGr+Shift would type on many keyboards
  in a text field (the Ctrl+Alt+Shift F-row is spoken for: ``app_keymaps``).
  **Not the editors' keys:** in QUILL and QUILL Lite, Alt+Shift+F6 to F11 are
  editor commands (Dictation Settings, Spelling for This Word, Extend
  Selection...), and their Scribe rows have no default key; the guides say so.
  The app's own entry point is on :data:`ENTRY_KEY` wherever it sits.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.scribe import PRODUCT_NAME
from quill.ui.scribe_entry import (
    NO_EPUB_READER,
    ScribeEntryPoints,
    browser_steps,
    ebook_steps,
    send_to_player,
)

#: The app's own Scribe command (Listen, Convert Documents, Narration, Convert
#: Linked Document, Add Documents in My Scribe Account as Places).
ENTRY_KEY = "Alt+Shift+F6"

#: (command id, label, handler on the app, key): the submenu, in order.
COMMON_ROWS: tuple[tuple[str, str, str, str], ...] = (
    (
        "scribe.conversions",
        "&Conversions on This Computer...",
        "scribe_conversions",
        "Alt+Shift+F7",
    ),
    (
        "scribe.my_documents",
        "Documents in &My Scribe Account...",
        "scribe_my_documents",
        "Alt+Shift+F8",
    ),
    ("scribe.status", "Scribe &Status", "scribe_status", "Alt+Shift+F9"),
    ("scribe.repeat", "&Repeat Last Scribe Message", "scribe_repeat", "Alt+Shift+F10"),
    ("scribe.options", "Scribe for Documents &Options...", "scribe_options", "Alt+Shift+F11"),
)

#: What an editor opens, of Scribe's formats. The accessible HTML is not one:
#: handed over on a command line, QUILL and QUILL Lite would show its markup,
#: so it opens in the browser, readable (see :func:`open_elsewhere`). EPUB only
#: QUILL reads.
_EDITOR_FORMATS = ("docx", "pdf", "epub", "brf", "mobi")
_QUILL_ONLY = ("epub",)


# -- opening a result in another app ----------------------------------------


def _lite_launcher() -> list[str] | None:
    """How to start QUILL Lite: its installed launcher, or the module from source."""
    from quill.core.runtime_apps import RUNTIME_APPS, installed_launcher

    lite = next((app for app in RUNTIME_APPS if app.ref_id == "quilllite"), None)
    if lite is None:
        return None
    found = installed_launcher(lite)
    if found is not None:
        return [str(found)]
    if not getattr(sys, "frozen", False):
        return [sys.executable, "-m", "quill.apps.lite"]
    return None


def editor_name() -> str:
    """The editor a document opens in: QUILL, else QUILL Lite, else ``""`` (8.6)."""
    from quill.core.app_launcher import build_launch_argv

    if build_launch_argv("quill") is not None:
        return "QUILL"
    return "QUILL Lite" if _lite_launcher() is not None else ""


def open_in_editor(path: Path, *, line: int | None = None) -> str:
    """Open *path* in QUILL, or in QUILL Lite when QUILL is not installed.
    Returns the editor's name, or ``""`` when neither could be started.

    *line* (1-based) puts QUILL's cursor there (its ``--line``); QUILL Lite
    has no such option and opens at the top."""
    from quill.core.app_launcher import launch_app, launch_argv

    at_line = ("--line", str(line)) if line else ()
    if launch_app("quill", extra_args=(str(path), *at_line)):
        return "QUILL"
    argv = _lite_launcher()
    if argv is None:
        return ""
    if not launch_argv([*argv, str(path)]):
        return ""
    return "QUILL Lite"


def open_elsewhere(format_id: str, path: Path, *, line: int | None = None) -> str:
    """Section 9, from an app that is not an editor: Word, HTML, EPUB and BRF in
    the editor, MP3 and DAISY in Media Player. Returns what to say, or ``""``.
    *line* puts QUILL's cursor there (a Beacon place's saved heading)."""
    from quill.core.scribe.results import default_action, opened_phrase

    action = default_action(format_id)
    if format_id == "html":
        return _html_in_browser(path)
    if format_id in _QUILL_ONLY and editor_name() != "QUILL":
        return ""  # QUILL Lite would show an EPUB's zip bytes; the sentence says so
    if action in ("editor", "braille"):
        where = open_in_editor(path, line=line) if line else open_in_editor(path)
        return opened_phrase(format_id, where) if where else ""
    if action == "player" and send_to_player(format_id, path):
        return opened_phrase(format_id, "Media Player")
    return ""


def _html_in_browser(path: Path, *, offline: bool = True) -> str:
    """The accessible HTML, readable: the offline page beside it when there is
    one and *offline* allows it (it has the pictures), else the HTML itself,
    in the browser."""
    from quill.ui import scribe_entry

    found = sorted(path.parent.glob(f"{path.stem}-offline*.html")) if offline else []
    page = found[0] if found else path
    if scribe_entry.open_in_browser(page):
        return "Opening the accessible HTML in your browser"
    return ""


def epub_note(job: Any) -> str:
    """An EPUB was made and nothing installed reads it: said once."""
    made = getattr(job, "outputs", {}) or {}
    return NO_EPUB_READER if "epub" in made and editor_name() != "QUILL" else ""


def elsewhere_steps(
    job: Any,
    ready: dict[str, Path],
    announce: Callable[[str], None],
    *,
    editor: bool = True,
    player: bool = True,
) -> list[tuple[str, Callable[[], None]]]:
    """Next Steps that open a result in another app: Open in QUILL (Word),
    Send to Media Player (MP3 audio). Each says so when it could not."""
    from quill.core.scribe.model import format_label
    from quill.core.scribe.results import open_step

    steps: list[tuple[str, Callable[[], None]]] = []
    name = editor_name() if editor else ""
    if name:
        for format_id in _EDITOR_FORMATS:
            if format_id in ready and (format_id not in _QUILL_ONLY or name == "QUILL"):

                def to_editor(path: Path = ready[format_id], name: str = name) -> None:
                    if not open_in_editor(path):
                        announce(f"{name} could not be opened. {path.name} is saved in its folder.")

                steps.append((open_step(name, format_id), to_editor))
    if "html" in ready and "offline_html" not in ready:

        def html_page(path: Path = ready["html"]) -> None:
            if not _html_in_browser(path, offline=False):
                announce(f"Your browser could not be opened. {path.name} is saved in its folder.")

        steps.append((f"Open in Your Browser ({format_label('html')})", html_page))
    from quill.ui import scribe_entry

    if player and scribe_entry.player_available():
        for format_id in ("mp3", "daisy"):
            if format_id in ready:

                def to_player(f: str = format_id, path: Path = ready[format_id]) -> None:
                    if not send_to_player(f, path):
                        announce(
                            f"Media Player could not be opened. {job.display_name} is "
                            "saved in its folder."
                        )

                steps.append((f"Send to Media Player ({format_label(format_id)})", to_player))
    if name != "QUILL":  # QUILL opens an EPUB itself; anything else would show its zip bytes
        steps += ebook_steps(ready, announce)
    return steps + browser_steps(ready, announce)  # the offline page, pictures and all (F2)


# -- the host ------------------------------------------------------------------


class AppScribeHost:
    """One app's side of :class:`quill.ui.scribe_controller.ScribeHost`."""

    #: Results open in other apps: never by themselves (see the module notes).
    scribe_opens_on_its_own = False

    def __init__(self, owner: Any, app_name: str) -> None:
        from quill.ui.scribe_after_sentence import AfterSentence

        self._owner = owner
        self.app_name = app_name
        #: The browser, held until its sentence has been said.
        self._after = AfterSentence(still_here=lambda: self.scribe_in_front())

    def scribe_parent(self) -> Any:
        import wx

        return wx.GetActiveWindow() or getattr(self._owner, "frame", None) or self._owner

    def scribe_owner_window(self) -> Any:
        """The window whose closing releases this host's controller."""
        return getattr(self._owner, "frame", None)

    def scribe_announce(self, text: str) -> None:
        self._owner._announce(text)
        self.scribe_said(text)

    def scribe_status_text(self, text: str) -> None:
        """The latest Scribe sentence in the app's status bar, not spoken."""
        show = getattr(self._owner, "_set_status", None)
        if callable(show):
            show(text)

    def scribe_said(self, text: str) -> None:
        """A sentence was said: a held window may go now. An app with its own
        ``scribe_announce`` calls this after speaking."""
        self._after.said(text)

    def scribe_hold(self, opening: Callable[[], None], phrase: str) -> None:
        """Open after the sentence carrying *phrase*, if the person is still here."""
        self._after.hold(opening, phrase)

    def scribe_in_front(self) -> bool:
        import wx

        return wx.GetActiveWindow() is not None

    def scribe_ai_off(self) -> bool:
        return False

    def scribe_open_result(self, job: Any, format_id: str, path: Path) -> str:
        if format_id == "html":  # the browser, after the sentence that says so
            phrase = "Opening the accessible HTML in your browser"

            def show() -> None:
                if not _html_in_browser(path):
                    self.scribe_announce(
                        f"Your browser could not be opened. {path.name} is saved in its folder."
                    )

            self.scribe_hold(show, phrase)
            return phrase
        return open_elsewhere(format_id, path)

    def scribe_next_steps(self, job: Any, ready: dict[str, Path]) -> list[tuple[str, Any]]:
        return elsewhere_steps(job, ready, self.scribe_announce)

    def scribe_result_note(self, job: Any) -> str:
        return epub_note(job)


# -- the menu ------------------------------------------------------------------


def append_scribe_submenu(
    owner: Any,
    menu: Any,
    wx: Any,
    *,
    title: str = "Scribe for &Documents",
    first: tuple[str, Callable[[], None]] | None = None,
    position: int | None = None,
) -> list[Any]:
    """Append the Scribe for Documents submenu to *menu*; return its ids.

    *first* is an app row that belongs in the submenu itself (Beacon's Add Documents in
    My Scribe Account as Places), on :data:`ENTRY_KEY`. Each row runs the
    owner's ``scribe_*`` command of the same name. *position* inserts the
    submenu there instead of at the end.
    """
    submenu = wx.Menu()
    ids: list[Any] = []

    frame = getattr(owner, "frame", None) or owner  # Beacon and Social are the frame

    def add(label: str, handler: Callable[[], None]) -> None:
        item_id = wx.NewIdRef()
        submenu.Append(item_id, label)
        frame.Bind(wx.EVT_MENU, lambda _e: handler(), id=item_id)
        ids.append(item_id)

    if first is not None:
        add(f"{first[0]}\t{ENTRY_KEY}", first[1])
        submenu.AppendSeparator()
    for _command_id, label, handler, key in COMMON_ROWS:
        add(f"{label}\t{key}", lambda h=handler: getattr(owner, h)())
    if position is None:
        menu.AppendSubMenu(submenu, title)
    else:
        menu.Insert(position, wx.ID_ANY, title, submenu)
    owner._scribe_menu_ready()
    return ids


class AppScribeMixin(ScribeEntryPoints):
    """The shared Scribe commands on an app window (an ``AppShellFrame``)."""

    #: The app's name in every sentence ("QUILL Player").
    scribe_app_name = "QUILL"

    def _scribe_make_host(self) -> Any:
        return AppScribeHost(self, self.scribe_app_name)

    def _scribe(self) -> Any:
        from quill.ui.scribe_controller import controller_for

        host = self.__dict__.get("_scribe_host")
        if host is None:
            host = self._scribe_make_host()
            self.__dict__["_scribe_host"] = host
        return controller_for(host)

    def _scribe_frame(self) -> Any:
        return self.frame  # type: ignore[attr-defined]

    def _scribe_modal(self, dialog: Any, title: str) -> int:
        return int(self._show_modal_dialog(dialog, title))  # type: ignore[attr-defined]

    def _scribe_say(self, text: str) -> None:
        self._announce(text)  # type: ignore[attr-defined]

    def _scribe_document(self) -> tuple[Path | None, bool, str] | None:
        return None  # no document in front: these apps have none

    def _scribe_save_document(self) -> None:
        return None

    def _scribe_menu_ready(self) -> None:
        """Once, after startup's own messages: pick up jobs left running (7.4)."""
        if self.__dict__.get("_scribe_started"):
            return
        self.__dict__["_scribe_started"] = True
        import wx

        wx.CallLater(5000, self._scribe_start)

    def _scribe_start(self) -> None:
        from quill.ui.surface_lifetime import window_is_going

        try:
            frame = self._scribe_frame()
        except (AttributeError, RuntimeError):
            frame = None
        if frame is not None and window_is_going(frame):
            # Closed inside the five seconds: building a controller now would
            # bind to a window that is being torn down.
            return
        try:
            self._scribe().start_if_jobs_waiting()
        except RuntimeError:  # the window closed before the five seconds were up
            pass

    def _scribe_pick(self, *, multiple: bool) -> list[Path]:
        """The family's picker: only the 23 types Scribe takes (3.1)."""
        import wx

        from quill.core.scribe.inputs import input_wildcard

        style = wx.FD_OPEN | wx.FD_FILE_MUST_EXIST | (wx.FD_MULTIPLE if multiple else 0)
        title = f"Choose a Document for {PRODUCT_NAME}"
        dialog = wx.FileDialog(self._scribe_frame(), title, wildcard=input_wildcard(), style=style)
        try:
            if self._scribe_modal(dialog, title) != wx.ID_OK:
                return []
            return [Path(p) for p in dialog.GetPaths()] if multiple else [Path(dialog.GetPath())]
        finally:
            dialog.Destroy()


__all__ = [
    "COMMON_ROWS",
    "ENTRY_KEY",
    "NO_EPUB_READER",
    "AppScribeHost",
    "AppScribeMixin",
    "append_scribe_submenu",
    "editor_name",
    "elsewhere_steps",
    "open_elsewhere",
    "open_in_editor",
]
