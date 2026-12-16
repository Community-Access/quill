"""The Progress window: every long background job on this computer, in every app.

Transcription plan section 6 (R-STATUS), widened on 15 December 2026 to all
long background work: transcriptions and speech-model downloads to start with.
It replaces "Transcriptions on This Computer" and keeps its key,
Ctrl+Shift+PageUp, in QUILL, QUILL Lite and QUILL Transcribe; QUILL Cast and
Quill Radio reach it from their Progress status cell.

**What kind of window.** A modeless top-level ``wx.Frame``, so it is in the
Alt+Tab list (and the Window menu of an app that has one) and stays open while
you work. One per app: asking again brings the open one forward.

**What it holds.** A list of jobs -- running first, then queued in turn order,
then the last fifty finished -- with each one's title and kind, state,
percentage, time taken, time left and engine; a native gauge for the selected
job, named with its percentage; and a read-only box with the job's whole story
(:func:`quill.core.work_progress.detail_lines`).

**Hiding it.** Minimize to Status Bar (and Escape) hides it; the work goes on
and the Progress cell keeps showing it. The first hide while something is
running says, once, "Still working. The status bar shows progress." Close
closes it, and the work goes on there too.

**What it speaks** (GATE-13). Nothing the reader already says: the list is
updated in place about once a second, only cells whose text changed are
rewritten, and the selection never moves under you. The one thing it says on
its own is a job finishing in *another* app while the window is open -- a job
this app ran is already announced by the app that ran it.

Every route to speech goes through the host's announcement service, which
brailles too (GATE-BRAILLE).
"""

from __future__ import annotations

import os
from typing import Any

import wx

from quill.core.work_progress import (
    FINISHED,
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

__all__ = ["TITLE", "WorkProgressWindow", "open_progress"]

TITLE = "Progress"
_REFRESH_MS = 1000
_PAD = 8
_STILL_WORKING = "Still working. The status bar shows progress."
#: Owners that have already heard the hide sentence this session.
_TOLD: set[int] = set()


def _row(item: WorkItem) -> tuple[str, ...]:
    progress = item.progress
    state = item.step_words() if item.state == RUNNING and progress.step else item.state_words
    percent = (
        ""
        if progress.percent is None or item.state not in {RUNNING, "done"}
        else (f"{int(progress.percent)}%")
    )
    elapsed = duration_words(progress.elapsed_seconds) if progress.elapsed_seconds else ""
    left = (
        duration_words(progress.remaining_seconds)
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


class WorkProgressWindow(wx.Frame):
    """Watch, stop, retry, reorder and open every long background job."""

    def __init__(self, parent: Any, host: Any) -> None:
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_FRAME_STYLE)
        self._host = host
        # The title alone, never "Progress - QUILL": F1 finds the window's purpose
        # by its title, in every app's catalogue, and Alt+Tab already says which app.
        self._app = app_name(host)
        self._items: list[WorkItem] = []
        self._states: dict[str, str] = {}
        self._cache_owner: Any = None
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
            "your place. Enter opens a finished transcript."
        )
        for index, (label, width) in enumerate((
            ("Job", 260),
            ("State", 150),
            ("Percent", 70),
            ("Elapsed", 110),
            ("Left", 110),
            ("Engine", 170),
        )):
            self.list.InsertColumn(index, label, width=self.FromDIP(width))

        self.gauge = wx.Gauge(panel, range=100, style=wx.GA_HORIZONTAL)
        self.gauge.SetName(gauge_name(None))
        self.gauge.SetHelpText("How far the selected job has got. Its name says the percentage.")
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
        self.minimize_button = self._button(
            actions,
            "&Minimize to Status Bar",
            "Hides this window. The work carries on, and the Progress cell on the "
            "status bar keeps showing it; press Enter on that cell to bring this "
            "window back. Escape does the same.",
            self.minimize_to_status_bar,
        )
        self.stop_button = self._button(
            actions,
            "&Stop",
            "Stops the selected job, running or waiting. A stopped transcription keeps "
            "nothing; a stopped download keeps what arrived, so Retry carries on.",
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
            "window with the new job selected. Uncheck it to follow work on the "
            "status bar alone."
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

        self.list.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _e: self._sync_selected())
        self.list.Bind(wx.EVT_LIST_ITEM_DESELECTED, lambda _e: self._sync_selected())
        self.list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self._open())
        self.details.Bind(wx.EVT_KILL_FOCUS, self._on_details_blur)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroy)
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
                self.list.Select(index, True)
                self.list.Focus(index)
                self.list.EnsureVisible(index)
                self._sync_selected()
                return True
        return False

    def refresh(self, *, first: bool = False) -> None:
        """Re-read the shared state and update the list in place."""
        try:
            items = self._source().items()
        except OSError as error:
            self.summary.SetLabel(f"Background work could not be read: {error.strerror or error}.")
            return
        self._announce_finished(items, first=first)
        selected = self.selected_id()
        if [item.id for item in items] != [item.id for item in self._items]:
            self._rebuild(items, selected)
        else:
            self._items = items
            for index, item in enumerate(items):
                for column, text in enumerate(_row(item)):
                    if self.list.GetItemText(index, column) != text:
                        self.list.SetItem(index, column, text)
        text = summary(items)
        finished = sum(item.state in FINISHED for item in items)
        if not text:
            text = "Nothing is running in the background."
        if finished:
            text += f" {finished} finished."
        if self.summary.GetLabel() != text:
            self.summary.SetLabel(text)
        self._sync_selected()

    def _rebuild(self, items: list[WorkItem], selected: str) -> None:
        had_focus = self.list.HasFocus()
        self.list.Freeze()
        try:
            self.list.DeleteAllItems()
            self._items = items
            keep = -1
            for index, item in enumerate(items):
                row = _row(item)
                self.list.InsertItem(index, row[0])
                for column, text in enumerate(row[1:], start=1):
                    self.list.SetItem(index, column, text)
                if item.id == selected:
                    keep = index
            if keep < 0 and items:
                keep = 0
            if keep >= 0:
                self.list.Select(keep, True)
                self.list.Focus(keep)
        finally:
            self.list.Thaw()
        if had_focus:
            self.list.SetFocus()

    def _announce_finished(self, items: list[WorkItem], *, first: bool) -> None:
        """One sentence for a job another app finished while this was open."""
        for item in items:
            before = self._states.get(item.id)
            if (
                not first
                and before in {"queued", RUNNING}
                and item.state in FINISHED
                and not self._ran_here(item)
                and self.IsShown()
            ):
                say(self._host, item_sentence(item, short=False) + ".")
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
        if item is not None and item.state == "done":
            value = 100
        if self.gauge.GetValue() != value:
            self.gauge.SetValue(value)
        if self.gauge.GetName() != name:
            self.gauge.SetName(name)
        text = "\n".join(detail_lines(item)) if item is not None else ""
        if not self.details.HasFocus() and self.details.GetValue() != text:
            self.details.SetValue(text)
        self.stop_button.Enable(item is not None and source.can_stop(item))
        self.retry_button.Enable(item is not None and source.can_retry(item))
        self.forget_button.Enable(item is not None and source.can_forget(item))
        movable = item is not None and source.can_move(item)
        waiting = [entry for entry in self._items if entry.state == "queued"]
        self.up_button.Enable(movable and bool(waiting) and waiting[0] is not item)
        self.down_button.Enable(movable and bool(waiting) and waiting[-1] is not item)
        self.open_button.Enable(item is not None and source.result_path(item) is not None)
        self.folder_button.Enable(item is not None and source.folder(item) is not None)
        self.copy_button.Enable(item is not None)

    def _on_details_blur(self, event: Any) -> None:
        event.Skip()
        wx.CallAfter(self._sync_selected)

    # -- actions ------------------------------------------------------------

    def _act(self, sentence: str) -> None:
        if sentence:
            say(self._host, sentence)
        self.refresh()

    def _stop(self) -> None:
        item = self.selected()
        if item is not None:
            self._act(self._source().stop(item))

    def _retry(self) -> None:
        item = self.selected()
        if item is not None:
            self._act(self._source().retry(item))

    def _forget(self) -> None:
        item = self.selected()
        if item is not None:
            self._act(self._source().forget(item))

    def _move(self, offset: int) -> None:
        item = self.selected()
        if item is None:
            return
        if not self._source().move(item, offset):
            say(self._host, f"{item.title} cannot move {'up' if offset < 0 else 'down'}.")
            return
        self.select(item.id)  # the reader reads the moved row where it now is

    def _open(self) -> None:
        item = self.selected()
        if item is not None and WorkSource.result_path(item) is not None:
            said = self._source().open_result(item)
            if said:
                say(self._host, said)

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
        parent = self.GetParent()
        if parent is not None and parent.IsShown():
            parent.Raise()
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
            register(found, TITLE, focus=found.list.SetFocus, on_show=found.refresh)
        found.Show()
        found.Raise()
    if not (select and found.select(select)):
        found.refresh()
    found.list.SetFocus()
    return found
