"""The Progress window's commands and status cell, the same in every app.

* **Progress...** (Ctrl+Shift+PageUp in QUILL, QUILL Lite and QUILL
  Transcribe) opens the window (:func:`open_progress_window`).
* **Say Progress** (Ctrl+Shift+PageDown in QUILL, QUILL Lite, QUILL Transcribe
  and Quill Radio) speaks, without opening anything, what the cell says, in
  full words: "Transcribing Episode 212, 42 percent, about 6 minutes left; 1
  download queued." -- or "Nothing is running in the background."
* **The Progress status cell** reads the short form ("Transcribing Episode
  212, 42%, 6 minutes left; 2 queued"), is empty when nothing runs, and Enter or a
  click on it opens the window. :func:`cell_text` is what every bar shows;
  :func:`progress_cell_spec` is Cast's and Radio's cell, built for their
  ``CellSpec`` classes.
* **Opening when work starts**: :func:`open_when_work_starts`, called by the
  transcription queue and the model downloader, opens the window with the new
  job selected -- unless the person turned that off with the window's own
  check box (the ``open_progress_on_start`` setting, QUILL's and QUILL Lite's,
  default on).

The cell is read on every status-bar refresh, which in an editor is every
pause in typing, so the shared state is read at most once a second per data
root (:func:`items_for`).
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from quill.core.work_progress import (
    KIND_TRANSCRIPTION,
    RUNNING,
    WorkItem,
    item_sentence,
    spoken_summary,
    summary,
)
from quill.ui.work_progress_sources import app_name, data_dir, say, source_for

__all__ = [
    "CELL_HELP",
    "CELL_NAME",
    "activity_lines",
    "append_progress_rows",
    "build_cell_menu",
    "cell_text",
    "coarse_key",
    "held_text",
    "items_for",
    "keep_current",
    "open_progress_window",
    "open_when_work_starts",
    "opens_on_start",
    "progress_cell_spec",
    "say_progress",
    "set_opens_on_start",
]

CELL_NAME = "Progress"
CELL_HELP = (
    "Long work running in the background: a recording being transcribed or a speech "
    "model downloading, how far it has got and the time left, and how many more wait. "
    "Empty when nothing is running. Press Enter to open the Progress window."
)
_TTL = 1.0
_CACHE: dict[Path, tuple[float, list[WorkItem]]] = {}


def items_for(host: Any, *, fresh: bool = False) -> list[WorkItem]:
    """The host's background work, read at most once a second; ``[]`` if unreadable."""
    try:
        root = data_dir(host)
    except Exception:  # noqa: BLE001 - a status cell never raises
        return []
    now = time.monotonic()
    cached = _CACHE.get(root)
    if cached is not None and not fresh and now - cached[0] < _TTL:
        return cached[1]
    try:
        items = source_for(host).items()
    except Exception:  # noqa: BLE001 - an unreadable queue lists nothing
        items = []
    _CACHE[root] = (now, items)
    return items


def cell_text(host: Any) -> str:
    """The Progress cell: everything running and waiting, or ``""`` when idle."""
    return summary(items_for(host))


def held_text(host: Any, *, focused: bool) -> str:
    """The cell's text, held still while the person is on it.

    A focused cell whose label changes is read again, so while somebody is on
    it the cell changes only for a new step or state, or another ten percent --
    not for every percent and every second of "time left". Off it, it is live.
    """
    items = items_for(host)
    key = coarse_key(items)
    shown = getattr(host, "_progress_cell_shown_text", None)
    if focused and shown is not None and key == getattr(host, "_progress_cell_key", None):
        return str(shown)
    text = summary(items)
    host._progress_cell_shown_text = text
    host._progress_cell_key = key
    return text


def coarse_key(items: list[WorkItem]) -> tuple[Any, ...]:
    """Each live job's state, step and tens of percent: what a focused cell follows."""
    return tuple(
        (
            item.id,
            item.state,
            item.pause,
            item.progress.step,
            int((item.progress.percent or 0) // 10),
        )
        for item in items
        if item.active
    )


def say_progress(host: Any) -> str:
    """Say Progress: speak (and braille) the whole sentence; returns it."""
    sentence = spoken_summary(items_for(host, fresh=True))
    say(host, sentence)
    return sentence


def open_progress_window(host: Any, *, select: str = "") -> Any:
    """Open (or bring forward) the Progress window, on the running job when no
    other is asked for."""
    from quill.ui.work_progress_window import open_progress

    if not select:
        running = [item for item in items_for(host, fresh=True) if item.state == RUNNING]
        select = running[0].id if running else ""
    return open_progress(host, select=select)


def activity_lines(host: Any) -> list[str]:
    """Activity's "Still working" for work this process's log does not hold:
    a transcription another app is running, and every download."""
    own = app_name(host)
    lines = []
    for item in items_for(host, fresh=True):
        if item.state != RUNNING:
            continue
        if item.kind == KIND_TRANSCRIPTION and item.app == own:
            continue  # this app's own run is already in the activity log
        sentence = summary([item], short=False)
        lines.append(f"{sentence} (in {item.app})" if item.app and item.app != own else sentence)
    return lines


# -- the preference -----------------------------------------------------------


def _settings(host: Any) -> tuple[Any, Any]:
    """``(settings, save)`` for the host: QUILL Lite's app settings, else QUILL's."""
    from quill.ui.transcription_queue_host import durable_host

    owner = durable_host(host)
    app = getattr(owner, "app", None)
    if hasattr(app, "frames") and getattr(app, "settings", None) is not None:
        return app.settings, getattr(app, "save_settings", None)
    for candidate in (host, owner):
        private = getattr(candidate, "_settings", None)
        if private is not None and hasattr(private, "open_progress_on_start"):
            return private, getattr(candidate, "_save", None)
        settings = getattr(candidate, "settings", None)
        if settings is not None and hasattr(settings, "open_progress_on_start"):

            def save(settings: Any = settings) -> None:
                from quill.core.settings import save_settings

                save_settings(settings)

            return settings, save
    return None, None


def has_start_setting(host: Any) -> bool:
    """Only show a preference when this host owns a place to save it."""
    return _settings(host)[0] is not None


def opens_on_start(host: Any) -> bool:
    settings, _save = _settings(host)
    return bool(getattr(settings, "open_progress_on_start", True))


def set_opens_on_start(host: Any, value: bool) -> None:
    settings, save = _settings(host)
    if settings is None:
        return
    settings.open_progress_on_start = bool(value)
    if callable(save):
        try:
            save()
        except Exception:  # noqa: BLE001 - the choice still holds for this session
            pass


def open_when_work_starts(host: Any, item_id: str) -> None:
    """Work just started: show it in the Progress window, if the person wants that.

    After the current event, so a dialog that started the work has closed and
    focus lands on the new job's row rather than going back to the dialog's
    owner afterwards.
    """
    if not item_id or not opens_on_start(host):
        return
    try:
        import wx

        if wx.GetApp() is None:
            return
        wx.CallAfter(_open_safely, host, item_id)
    except Exception:  # noqa: BLE001 - the work is queued whatever the window does
        return


def _open_safely(host: Any, item_id: str) -> None:
    try:
        if not _may_take_focus(host):
            # Another program is in front, or a dialog is waiting for an answer:
            # opening a window now would pull focus out from under the person.
            # One sentence instead, and the window stays where the key is.
            item = next(
                (entry for entry in items_for(host, fresh=True) if entry.id == item_id), None
            )
            started = item_sentence(item) if item is not None else "Background work started"
            say(host, f"{started}. Progress: Ctrl+Shift+PageUp.", quiet=True)
            return
        open_progress_window(host, select=item_id)
    except Exception:  # noqa: BLE001 - never let the window stop the work
        return


def _may_take_focus(host: Any) -> bool:
    """Whether a window of this app is in front and no modal dialog is up."""
    del host  # wx.GetActiveWindow answers for this app's own windows only
    import wx

    active = wx.GetActiveWindow()
    if active is None or not active:
        return False
    return not (isinstance(active, wx.Dialog) and active.IsModal())


# -- the cell, for Cast's and Radio's bars -------------------------------------


def build_cell_menu(host: Any, wx: Any, menu: Any) -> None:
    """The cell's context menu: open the window, or hear where things are.

    No access keys: a popup inherits the window's letters (GATE-14), and two
    rows are quicker to arrow than to remember. Each shows its key, so the
    menu teaches the way round it.
    """
    from quill.ui.menu_lifetime import popup_id

    label_for = getattr(host, "_menu_label", None)
    for label, command, action in (
        (
            "Progress...",
            "tools.windows_dictation_transcriptions",
            lambda: open_progress_window(host),
        ),
        ("Say Progress", "app.say_progress", lambda: say_progress(host)),
    ):
        item_id = popup_id(menu, wx)
        menu.Append(item_id, label_for(label, command) if callable(label_for) else label)
        menu.Bind(wx.EVT_MENU, lambda _e, run=action: run(), id=item_id)


def append_progress_rows(host: Any, menu: Any, wx: Any) -> tuple[Any, Any]:
    """Progress... and Say Progress on *menu*, on the app's own keys; their ids.

    Quill Radio's and QUILL Cast's Help menus, beside Activity (support_menu).
    The keys are the family's, Ctrl+Shift+PageUp and Ctrl+Shift+PageDown (rule
    2). Radio reserves O and E; Cast's Help menu has no free letter in either name.
    """
    radio = getattr(host, "_app_keymap_id", "") == "radio"
    rows = (
        (
            "Pr&ogress..." if radio else "Progress...",
            "tools.windows_dictation_transcriptions",
            open_progress_window,
        ),
        ("Say Progr&ess" if radio else "Say Progress", "app.say_progress", say_progress),
    )
    ids = []
    for label, command, action in rows:
        item_id = wx.NewIdRef()
        menu.Append(item_id, host._menu_label(label, command))
        host.frame.Bind(wx.EVT_MENU, lambda _e, run=action: run(host), id=item_id)
        ids.append(item_id)
    return ids[0], ids[1]


def progress_cell_spec(spec_class: Any, host: Any, wx: Any, *, bar: str = "") -> Any:
    """The Progress cell as *spec_class* (Cast's or Radio's ``CellSpec``).

    *bar* names the host attribute holding the bar; reading the cell then keeps
    it current with a one-second tick, since nothing in the app changes when
    background work moves on.
    """

    def text() -> str:
        if not bar:
            return cell_text(host)
        keep_current(host, bar)
        return held_text(host, focused=_cell_focused(getattr(host, bar, None)))

    return spec_class(
        key="progress",
        name=CELL_NAME,
        text=text,
        activate=lambda: open_progress_window(host),
        help=CELL_HELP,
        build_menu=lambda menu: build_cell_menu(host, wx, menu),
    )


def _cell_focused(bar: Any) -> bool:
    """Whether the Progress cell of *bar* (Cast's or Radio's) has the focus."""
    try:
        import wx

        focus = wx.Window.FindFocus()
    except Exception:  # noqa: BLE001 - no wx, no focus
        return False
    return focus is not None and any(
        cell.spec.key == "progress" and cell.button is focus for cell in getattr(bar, "_cells", ())
    )


def keep_current(host: Any, bar: str) -> None:
    """Refresh ``host.<bar>`` when the Progress cell's text changes; started once."""
    if getattr(host, "_progress_tick", False):
        return
    try:
        import wx

        if wx.GetApp() is None:
            return
        host._progress_tick = True
    except Exception:  # noqa: BLE001 - no tick without wx
        return
    shown = [held_text(host, focused=False)]

    def tick() -> None:
        frame = getattr(host, "frame", None)
        if frame is not None and not frame:
            return  # the app's window has been destroyed: the tick ends with it
        target = getattr(host, bar, None)
        refresh = getattr(target, "refresh", None)
        if not callable(refresh):
            return
        try:
            now = held_text(host, focused=_cell_focused(target))
            if now != shown[0]:
                shown[0] = now
                refresh()
            wx.CallLater(1000, tick)
        except RuntimeError:
            return  # the window is gone

    wx.CallLater(1000, tick)
