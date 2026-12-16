"""The Progress window: every long background job on this computer, in every app.

Transcription plan section 6 (R-STATUS), widened on 15 December 2026 to all
long background work: transcriptions and speech-model downloads to start with.
It replaces "Transcriptions on This Computer" and keeps its key,
Ctrl+Shift+PageUp, in QUILL, QUILL Lite and QUILL Transcribe; QUILL Cast and
Quill Radio reach it from their Progress status cell.

**What kind of window.** A modeless top-level ``wx.Frame`` titled "Progress -
<app>", so it is in the Alt+Tab list (and the Window menu of an app that has
one) and stays open while you work. One per app: asking again brings the open
one forward. F1 answers from every app's catalogue by the "Progress - " prefix
(:mod:`quill.core.windows_dictation.surface_help`).

**What it holds.** A list of jobs -- running first, then queued in turn order,
then the last fifty finished -- with each one's title and kind, state,
percentage, time taken, time left and engine; a labelled gauge for the selected
job; and a read-only box with the job's whole story
(:func:`quill.core.work_progress.detail_lines`). With nothing to show, the list
holds one row that says so.

**Focus.** A button never takes focus with it when it is disabled: wxMSW moves
focus somewhere of its own choosing and the reader cuts off whatever was being
said. So an action puts focus on the list row first and speaks after, and the
once-a-second refresh moves focus to the selected row before it disables the
button that has it.

**Hiding it.** Minimize to Status Bar (Hide in an app with no Progress cell),
and Escape, hide it and give focus back to the window that was in front when it
opened; the work goes on. The first hide while something is running says, once,
how to hear where the work has got. Close closes it, and the work goes on there
too.

**What it speaks** (GATE-13). Nothing the reader already says: the list is
updated in place about once a second, only cells whose text changed are
rewritten, and the selection never moves under you. On its own it says only that
a job finished in *another* app, and only when that app can no longer say it
(it has closed) or this window is the one in front -- and never for a job this
window just acted on. That news takes the quiet path, which Quiet Mode and
Meeting Mode may hold back.

Every route to speech goes through the host's announcement service, which
brailles too (GATE-BRAILLE).
"""

from __future__ import annotations

import os
from typing import Any

import wx

from quill.core.work_progress import (
    DONE,
    FAILED,
    FINISHED,
    QUEUED,
    RUNNING,
    WorkItem,
    detail_lines,
    duration_words,
    gauge_name,
    item_sentence,
    summary,
)
from quill.ui.dialog_contract import bind_close_button
from quill.ui.dpi import dip_size
from quill.ui.work_progress_sources import WorkSource, app_name, say, source_for

__all__ = ["TITLE", "WorkProgressWindow", "open_progress", "process_running"]

TITLE = "Progress"
_REFRESH_MS = 1000
_PAD = 8
_STILL_WORKING = "Still working. Say Progress, Ctrl+Shift+PageDown, tells you where it has got."
_NOTHING = "Nothing is running in the background."
#: Owners that have already heard the hide sentence this session.
_TOLD: set[int] = set()


def _ordinal(number: int) -> str:
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def process_running(pid: int) -> bool:
    """Whether process *pid* is still alive (``True`` when it cannot be told)."""
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if os.name == "nt":
        import ctypes

        kernel = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
                return True
            return code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def _row(item: WorkItem) -> tuple[str, ...]:
    """The six cells, each saying what it is: "3 minutes taken", "about 6 minutes left"."""
    progress = item.progress
    state = item.step_words() if item.state == RUNNING and progress.step else item.state_words
    percent = (
        ""
        if progress.percent is None or item.state not in {RUNNING, DONE}
        else f"{int(progress.percent)}%"
    )
    elapsed = (
        f"{duration_words(progress.elapsed_seconds)} taken" if progress.elapsed_seconds else ""
    )
    left = (
        f"about {duration_words(progress.remaining_seconds)} left"
        if item.state == RUNNING and progress.remaining_seconds is not None
        else ""
    )
    return (
        f"{item.kind_word.capitalize()}: {item.title}",
        state,
        percent,
        elapsed,
        left,
        progress.engine,
    )


def has_progress_cell(host: Any) -> bool:
    """Whether the app shows a Progress cell to minimize to (QUILL Transcribe has none)."""
    return bool(getattr(host, "has_progress_cell", True))


class WorkProgressWindow(wx.Frame):
    """Watch, stop, retry, reorder and open every long background job."""

    def __init__(self, parent: Any, host: Any) -> None:
        self._app = app_name(host)
        title = f"{TITLE} - {self._app}" if self._app else TITLE
        super().__init__(parent, title=title, style=wx.DEFAULT_FRAME_STYLE)
        self._host = host
        self._items: list[WorkItem] = []
        self._states: dict[str, str] = {}
        #: Jobs this window just stopped, retried or forgot: their end is not news.
        self._acted: set[str] = set()
        self._cache_owner: Any = None
        #: The window that was in front when this one opened; hiding returns there.
        self.return_to: Any = None
        panel = wx.Panel(self)
        self.panel = panel

        self.summary = wx.StaticText(panel, label="Reading background work...")
        jobs_label = wx.StaticText(panel, label="&Jobs:")
        self.list = wx.ListCtrl(panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.SetName("Jobs")
        self.list.SetHelpText(
            "Every long job in the background: running first, then waiting in turn, "
            "then the last fifty finished. Each row says the kind of job and its title, "
            "its state, how far it has got, the time taken, the time left and the "
            "engine. The list updates in place about once a second and never moves "
            "your place. Enter opens a finished transcript. With nothing to show, "
            "it holds one row that says so."
        )
        for index, (label, width) in enumerate((
            ("Job", 260),
            ("State", 150),
            ("Percent", 70),
            ("Taken", 130),
            ("Left", 150),
            ("Engine", 170),
        )):
            self.list.InsertColumn(index, label, width=self.FromDIP(width))

        # A gauge's name is not read on wxMSW, so a visible label says what it is.
        gauge_label = wx.StaticText(panel, label="Selected job's progress:")
        self.gauge = wx.Gauge(panel, range=100, style=wx.GA_HORIZONTAL)
        self.gauge.SetName(gauge_name(None))
        self.gauge.SetHelpText(
            "How far the selected job has got, as a bar. The Percent column and "
            "Details say the same in words."
        )
        details_label = wx.StaticText(panel, label="&Details:")
        self.details = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.details.SetName("Details")
        self.details.SetHelpText(
            "The selected job's whole story, a line a fact: the step it is on, how "
            "much audio has been heard or how much has downloaded, phrases and "
            "speakers found, speed, time taken and left, engine, model and language, "
            "where the result goes, any warnings, and for a failure why and what to "
            "try. Read only."
        )
        self.details.SetMinSize(dip_size(self, -1, 140))

        actions = wx.BoxSizer(wx.HORIZONTAL)
        files = wx.BoxSizer(wx.HORIZONTAL)
        if has_progress_cell(host):
            hide_label = "&Minimize to Status Bar"
            hide_help = (
                "Hides this window. The work carries on, and the Progress cell on the "
                "status bar keeps showing it; press Enter on that cell to bring this "
                "window back. Escape does the same."
            )
        else:
            hide_label = "H&ide"  # S&how owns H here (GATE-14)
            hide_help = (
                "Hides this window. The work carries on; Say Progress "
                "(Ctrl+Shift+PageDown) tells you where it has got, and "
                "Ctrl+Shift+PageUp brings this window back. Escape does the same."
            )
        self.minimize_button = self._button(
            actions, hide_label, hide_help, self.minimize_to_status_bar
        )
        self.stop_button = self._button(
            actions,
            "&Stop",
            "Stops the selected job. A waiting job comes out of the queue; a running "
            "transcription keeps nothing; a stopped download keeps what arrived, so "
            "Retry carries on.",
            self._stop,
        )
        self.retry_button = self._button(
            actions, "&Retry", "Starts a failed or stopped job again.", self._retry
        )
        self.up_button = self._button(
            actions,
            "Move &Up",
            "Moves the selected waiting job one place sooner in its turn.",
            lambda: self._move(-1),
        )
        self.down_button = self._button(
            actions,
            "Move Do&wn",
            "Moves the selected waiting job one place later in its turn.",
            lambda: self._move(1),
        )
        self.open_button = self._button(
            files,
            "&Open Result",
            "Opens the finished transcript, without changing any document first.",
            self._open,
        )
        self.folder_button = self._button(
            files,
            "Open &Folder",
            "Opens the folder in File Explorer: where the result is, or for a download, "
            "where the model is kept.",
            self._open_folder,
        )
        self.copy_button = self._button(
            files,
            "&Copy Details",
            "Copies the selected job's details as text, for a support message.",
            self._copy,
        )
        self.forget_button = self._button(
            files,
            "For&get",
            "Removes the selected finished job from this list. It deletes no transcript or model.",
            self._forget,
        )
        self.open_on_start = wx.CheckBox(panel, label="S&how this window when work starts")
        self.open_on_start.SetHelpText(
            "When checked, starting a transcription or a model download opens this "
            "window with the new job selected. Uncheck it to follow work with Say "
            "Progress, or on the status bar, alone."
        )
        from quill.ui.work_progress_commands import opens_on_start, set_opens_on_start

        self.open_on_start.SetValue(opens_on_start(host))
        self.open_on_start.Bind(
            wx.EVT_CHECKBOX,
            lambda _e: set_opens_on_start(self._host, self.open_on_start.GetValue()),
        )
        self.close_button = wx.Button(panel, wx.ID_CLOSE, label="Close")
        self.close_button.SetHelpText("Closes this window. Running and waiting work carries on.")
        bind_close_button(self, self.close_button, modeless=True)

        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(self.summary, 0, wx.EXPAND | wx.ALL, _PAD)
        root.Add(jobs_label, 0, wx.LEFT | wx.RIGHT, _PAD)
        root.Add(self.list, 1, wx.EXPAND | wx.ALL, _PAD)
        root.Add(gauge_label, 0, wx.LEFT | wx.RIGHT, _PAD)
        root.Add(self.gauge, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, _PAD)
        root.Add(details_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self.details, 0, wx.EXPAND | wx.ALL, _PAD)
        root.Add(actions, 0, wx.LEFT | wx.RIGHT, _PAD)
        root.Add(files, 0, wx.ALL, _PAD)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(self.open_on_start, 1, wx.ALIGN_CENTER_VERTICAL)
        bottom.Add(self.close_button, 0)
        root.Add(bottom, 0, wx.EXPAND | wx.ALL, _PAD)
        panel.SetSizer(root)
        self.SetInitialSize(dip_size(self, 900, 600))
        self.SetMinSize(dip_size(self, 700, 480))

        self._buttons = (
            self.stop_button,
            self.retry_button,
            self.up_button,
            self.down_button,
            self.open_button,
            self.folder_button,
            self.copy_button,
            self.forget_button,
        )
        self.list.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _e: self._sync_selected())
        self.list.Bind(wx.EVT_LIST_ITEM_DESELECTED, lambda _e: self._sync_selected())
        self.list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self._open())
        self.details.Bind(wx.EVT_KILL_FOCUS, self._on_details_blur)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroy)
        # F1: the window's purpose, then the focused control's own help. Bound
        # after Escape's hook, so it is asked first and passes every other key on.
        from quill.ui import app_context_help

        app_context_help.ensure_help_provider(wx)
        app_context_help.install(self, wx)
        self._timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda _e: self.refresh(), self._timer)
        self.refresh(first=True)
        self._timer.Start(_REFRESH_MS)
        # The app's window going away takes this one with it, later: stop the
        # tick now, before a pending delete leaves it firing into a dead frame.
        if parent is not None:
            parent.Bind(wx.EVT_WINDOW_DESTROY, self._on_parent_destroy)

    def Destroy(self) -> bool:  # noqa: N802 - wx's name
        """Stop the tick first: a frame's destroy is deferred, its timer is not."""
        self._stop_timer()
        return bool(super().Destroy())

    def _on_parent_destroy(self, event: Any) -> None:
        event.Skip()
        if event.GetEventObject() is self.GetParent():
            self._stop_timer()

    def _button(self, row: wx.BoxSizer, label: str, help_text: str, action: Any) -> wx.Button:
        button = wx.Button(self.panel, label=label)
        button.SetHelpText(help_text)
        button.Bind(wx.EVT_BUTTON, lambda _event: action())
        row.Add(button, 0, wx.RIGHT, 6)
        return button

    # -- reading ------------------------------------------------------------

    def _source(self) -> WorkSource:
        return source_for(self._host)

    def selected_id(self) -> str:
        index = self.list.GetFirstSelected()
        return self._items[index].id if 0 <= index < len(self._items) else ""

    def selected(self) -> WorkItem | None:
        index = self.list.GetFirstSelected()
        return self._items[index] if 0 <= index < len(self._items) else None

    def select(self, item_id: str) -> bool:
        """Select and focus the row for *item_id*; whether it was there."""
        self.refresh()
        for index, item in enumerate(self._items):
            if item.id == item_id:
                self._select_index(index)
                self._sync_selected()
                return True
        return False

    def _select_index(self, index: int) -> None:
        self.list.Select(index, True)
        self.list.Focus(index)
        self.list.EnsureVisible(index)

    def focus_list(self) -> None:
        """Put focus on the selected row (the first, when none is selected)."""
        if self.list.GetItemCount() and self.list.GetFirstSelected() < 0:
            self._select_index(0)
        self.list.SetFocus()

    def refresh(self, *, first: bool = False) -> None:
        """Re-read the shared state and update the list in place."""
        try:
            items = self._source().items()
        except OSError as error:
            self.summary.SetLabel(f"Background work could not be read: {error.strerror or error}.")
            return
        self._announce_finished(items, first=first)
        selected = self.selected_id()
        old_index = self.list.GetFirstSelected()
        placeholder = not self._items and self.list.GetItemCount() == 1
        if [item.id for item in items] != [item.id for item in self._items] or (
            placeholder and items
        ):
            self._rebuild(items, selected, old_index)
        else:
            self._items = items
            for index, item in enumerate(items):
                for column, text in enumerate(_row(item)):
                    if self.list.GetItemText(index, column) != text:
                        self.list.SetItem(index, column, text)
            if not items and self.list.GetItemCount() == 0:
                self._rebuild(items, selected, old_index)
        text = summary(items)
        finished = sum(item.state in FINISHED for item in items)
        if not text:
            text = _NOTHING
        if finished:
            text += f" {finished} finished."
        if self.summary.GetLabel() != text:
            self.summary.SetLabel(text)
        self._sync_selected()

    def _rebuild(self, items: list[WorkItem], selected: str, old_index: int) -> None:
        had_focus = self.list.HasFocus()
        self.list.Freeze()
        try:
            self.list.DeleteAllItems()
            self._items = items
            if not items:
                # One row that says so, rather than an empty list a reader calls
                # "list, 0 items" -- or calls nothing at all.
                self.list.InsertItem(0, _NOTHING)
                self.list.Select(0, True)
                self.list.Focus(0)
                return
            keep = -1
            for index, item in enumerate(items):
                row = _row(item)
                self.list.InsertItem(index, row[0])
                for column, text in enumerate(row[1:], start=1):
                    self.list.SetItem(index, column, text)
                if item.id == selected:
                    keep = index
            if keep < 0:
                # The selected row went away: take the row now where it was.
                keep = min(max(old_index, 0), len(items) - 1)
            self.list.Select(keep, True)
            self.list.Focus(keep)
        finally:
            self.list.Thaw()
            if had_focus:
                self.list.SetFocus()

    def _announce_finished(self, items: list[WorkItem], *, first: bool) -> None:
        """One sentence for a job another app finished, when no one else will say it."""
        for item in items:
            before = self._states.get(item.id)
            if (
                not first
                and before in {QUEUED, RUNNING}
                and item.state in FINISHED
                and item.id not in self._acted
                and not self._ran_here(item)
                and self.IsShown()
                and (not process_running(item.pid) or self.IsActive())
            ):
                say(self._host, item_sentence(item, short=False) + ".", quiet=item.state != FAILED)
        self._states = {item.id: item.state for item in items}

    def _ran_here(self, item: WorkItem) -> bool:
        """Whether this app ran *item*, and so has said how it ended already."""
        if item.pid:
            return item.pid == os.getpid()
        return bool(self._app) and item.app == self._app

    def _sync_selected(self) -> None:
        item = self.selected()
        source = WorkSource
        name = gauge_name(item)
        value = 0 if item is None or item.progress.percent is None else int(item.progress.percent)
        if item is not None and item.state == DONE:
            value = 100
        if self.gauge.GetValue() != value:
            self.gauge.SetValue(value)
        if self.gauge.GetName() != name:
            self.gauge.SetName(name)
        text = "\n".join(detail_lines(item)) if item is not None else ""
        if not self.details.HasFocus() and self.details.GetValue() != text:
            self.details.SetValue(text)
        movable = item is not None and source.can_move(item)
        waiting = [entry for entry in self._items if entry.state == QUEUED]
        wanted = {
            self.stop_button: item is not None and source.can_stop(item),
            self.retry_button: item is not None and source.can_retry(item),
            self.forget_button: item is not None and source.can_forget(item),
            self.up_button: movable and bool(waiting) and waiting[0] is not item,
            self.down_button: movable and bool(waiting) and waiting[-1] is not item,
            self.open_button: item is not None and source.result_path(item) is not None,
            self.folder_button: item is not None and source.folder(item) is not None,
            self.copy_button: item is not None,
        }
        focused = wx.Window.FindFocus()
        if focused in wanted and not wanted[focused] and focused.IsEnabled():
            # Disabling the focused button lets Windows put focus anywhere; put
            # it on the job's row first, where the reader says what changed.
            self.focus_list()
        for button, enabled in wanted.items():
            if button.IsEnabled() != enabled:
                button.Enable(enabled)

    def _on_details_blur(self, event: Any) -> None:
        event.Skip()
        wx.CallAfter(self._sync_selected)

    # -- actions ------------------------------------------------------------

    def _act(self, item: WorkItem, sentence: str) -> None:
        """After an action: focus the row, bring the list up to date, then speak."""
        self._acted.add(item.id)
        self.focus_list()
        self.refresh()
        if sentence:
            say(self._host, sentence)

    def _stop(self) -> None:
        item = self.selected()
        if item is not None:
            self._act(item, self._source().stop(item))

    def _retry(self) -> None:
        item = self.selected()
        if item is not None:
            self._act(item, self._source().retry(item))

    def _forget(self) -> None:
        item = self.selected()
        if item is not None:
            self._act(item, self._source().forget(item))

    def _move(self, offset: int) -> None:
        item = self.selected()
        if item is None:
            return
        direction = "up" if offset < 0 else "down"
        self.focus_list()
        if not self._source().move(item, offset):
            say(self._host, f"{item.title} cannot move {direction}.")
            return
        self.select(item.id)  # the moved row, where it now is, keeps the focus
        waiting = [entry.id for entry in self._items if entry.state == QUEUED]
        place = waiting.index(item.id) + 1 if item.id in waiting else 0
        where = f"; {_ordinal(place)} of {len(waiting)} waiting" if place else ""
        say(self._host, f"Moved {item.title} {direction}{where}.")

    def _open(self) -> None:
        item = self.selected()
        if item is None:
            return
        if WorkSource.result_path(item) is not None:
            said = self._source().open_result(item)
            if said:
                say(self._host, said)
            return
        if item.state in {QUEUED, RUNNING}:
            doing = item.step_words().lower() if item.state == RUNNING else "waiting"
            say(self._host, f"{item.title} is still {doing}; nothing to open yet.")
        elif item.state == FAILED:
            say(self._host, f"{item.title} did not finish, so there is nothing to open.")

    def _open_folder(self) -> None:
        item = self.selected()
        folder = WorkSource.folder(item) if item is not None else None
        if folder is None:
            return
        from quill.ui.persistence_reporting import open_folder_action

        open_folder_action(folder, announce=lambda text: say(self._host, text))()

    def _copy(self) -> None:
        item = self.selected()
        if item is None:
            return
        from quill.ui.say_commands import set_clipboard_text

        copied = set_clipboard_text("\n".join(detail_lines(item)))
        say(self._host, "Details copied." if copied else "The details could not be copied.")

    def minimize_to_status_bar(self) -> None:
        """Hide; the work goes on. Said once a session, and only while working."""
        owner = id(self._cache_owner if self._cache_owner is not None else self)
        working = any(item.active for item in self._items)
        self.Hide()
        back = self.return_to
        if not _usable(back):
            back = self.GetParent()
        if _usable(back) and back.IsShown():
            back.Raise()
        if working and owner not in _TOLD:
            _TOLD.add(owner)
            say(self._host, _STILL_WORKING)

    def _on_char_hook(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_ESCAPE and not event.HasAnyModifiers():
            self.minimize_to_status_bar()
            return
        event.Skip()

    def _on_close(self, _event: Any) -> None:
        self._stop_timer()
        self._forget_cached_window()
        self.Destroy()

    def _on_destroy(self, event: Any) -> None:
        event.Skip()
        if event.GetEventObject() is not self:
            return
        self._stop_timer()
        self._forget_cached_window()

    def _forget_cached_window(self) -> None:
        owner = self._cache_owner
        if owner is None:
            return
        if getattr(owner, "_work_progress_window", None) is self:
            owner._work_progress_window = None
        windows = getattr(owner, "_windows", None)
        unregister = getattr(windows, "unregister", None)
        if callable(unregister):
            try:
                unregister(self)
            except Exception:  # noqa: BLE001 - a closing window list is not our failure
                pass

    def _stop_timer(self) -> None:
        timer = getattr(self, "_timer", None)
        if timer is not None and timer.IsRunning():
            timer.Stop()


def _usable(window: Any) -> bool:
    """A live top-level window (a destroyed wx window is falsy)."""
    try:
        return bool(window) and isinstance(window, wx.TopLevelWindow)
    except RuntimeError:
        return False


def _cache_owner(host: Any) -> Any:
    app = getattr(host, "app", None)
    return app if hasattr(app, "frames") else host


def _parent_for(host: Any) -> Any:
    app = getattr(host, "app", None)
    if hasattr(app, "frames"):
        return getattr(app, "shell", None)
    parent = getattr(host, "_dictation_parent", None)
    if callable(parent):
        return parent()
    frame = getattr(host, "frame", None)
    if isinstance(frame, wx.Window):
        return frame
    return host if isinstance(host, wx.Window) else None


def open_progress(host: Any, *, select: str = "") -> WorkProgressWindow:
    """Show this app's one Progress window, with *select*'s row chosen and focused."""
    owner = _cache_owner(host)
    active = wx.GetActiveWindow()
    found = getattr(owner, "_work_progress_window", None)
    if found is not None:
        try:
            found._host = host
            if found.IsIconized():
                found.Iconize(False)
            found.Show()
            found.Raise()
        except RuntimeError:
            found = None
    if found is None:
        found = WorkProgressWindow(_parent_for(host), host)
        found._cache_owner = owner
        owner._work_progress_window = found
        windows = getattr(owner, "_windows", None)
        register = getattr(windows, "register", None)
        if callable(register):
            register(found, found.GetTitle(), focus=found.focus_list, on_show=found.refresh)
        found.Show()
        found.Raise()
    if _usable(active) and active is not found:
        found.return_to = active
    if not (select and found.select(select)):
        found.refresh()
    found.focus_list()
    return found
