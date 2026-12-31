"""QuillVille's download window: what an install or an update is doing, in words.

Jeff, 2026-12-26 (QuillVille 1.1.0): "when downloading an update or an
installer, can we show a window to show progress of the download so that users
understand what is happening?"

* **Modeless, with its own Alt+Tab entry.** It opens when Install, Update or
  Repair starts a download, and QuillVille's own window stays usable: Alt+Tab
  goes between them (it is not owned by the main window, which would hide it
  from Alt+Tab). Its title names the app and version ("Downloading QUILL Scan
  1.3.0"; "Downloading 2 apps" with two), and says "finished" at the end.
* **One row per download, in the same window** -- the choice for several at
  once, because QuillVille already runs one action per app side by side and a
  queue would make the second wait for no reason. Each row is a label naming
  the app (which is what names the box to a screen reader) and a read-only box
  saying what is happening ("Downloading the installer: 48 MB of 230 MB, about
  1 minute left", "Checking the download", "Starting the installer"), then the
  result, and a gauge beside it for anyone who can see it. The first box has
  the focus when the window opens; a row added later never takes it. A
  repaint keeps the caret where the reader left it.
* **The install, after the download (QuillVille 1.2.0).** Every setup now runs
  quietly (``quill.core.updater.setup_progress``), so the same row goes on to
  say what it is doing: "Preparing to install", "Closing programs that use the
  files being replaced", "Installing the shared runtime", "Installing Quill
  Radio: 60 percent" (an installer built with ``progress-report.isi``; an
  older one says the stage without a percentage), "Finishing", and then one
  sentence for how it ended.
* **One button, named for what it does.** Cancel (no access key: Escape is
  Cancel) closes the window and stops every download still running in it: the
  partial file is deleted and each says "Download cancelled." It is offered
  only while something is still downloading, the one part that can always be
  stopped safely. Once every download has finished -- an install still running,
  or everything done -- the button says Close and only closes the window: an
  install keeps going, and QuillVille says how it ended. A cancel names the
  app: "QUILL Scan 1.3.0: download cancelled. Nothing was installed."
* **Speech only when it is not read already** (GATE-13, GATE-12). While the
  window has the focus, the box is kept current and the reader reads it there.
  In QuillVille's main window, a quarter at a time, or every thirty seconds on
  a slow line; in another program, nothing until the result
  (:class:`quill.core.quillville.download_progress.DownloadClock`), through the
  announcement service, so braille has it too. A setup's stage change is said
  the same way, at most every thirty seconds
  (:class:`quill.core.updater.setup_progress.StageSpeech`). The result is one
  sentence at the end, always, as before ("QUILL Scan 1.3.0 is installed.").
* **Threads.** The download runs on the task manager; the worker computes the
  line and hands it over with ``wx.CallAfter`` at most four times a second.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import wx

from quill.core.quillville.download_progress import (
    PHASE_WORDS,
    DownloadCancelled,
    DownloadClock,
    Tick,
)
from quill.core.updater.setup_progress import SetupState, StageSpeech
from quill.ui.dpi import dip_size

__all__ = [
    "DownloadWindow",
    "QuillVilleProgressMixin",
    "cancelled_sentence",
    "no_phase",
    "window_title",
]

_PAD = 8

_STATUS_HELP = (
    "What this download and install are doing now, in words: how much has arrived and "
    "about how long is left, then checking the download, then what the installer is "
    "doing, such as installing the shared runtime or installing the app, and at the "
    "end whether it worked. It changes as it goes; read it again with the arrow keys."
)
_GAUGE_HELP = "How far this download, and then its install, has got, as a bar."
_CANCEL_HELP = (
    "Stops every download still running in this window and deletes what had arrived, "
    "then closes it. Escape does the same. An installer that has already started is "
    "not stopped. Once every download has finished, this button says Close."
)
_CLOSE_HELP = (
    "Closes this window. Every download in it has finished. An install still running "
    "keeps going, and QuillVille says how it ended."
)


def window_title(names: list[str], *, finished: bool = False, installing: bool = False) -> str:
    """The window's title: the one download, or how many; "Installing" once every
    download is in and a setup runs; "finished" once all are."""
    what = names[0] if len(names) == 1 else f"{len(names)} apps"
    if finished:
        return f"Finished downloading {what}"
    if installing:
        return f"Installing {what}"
    return f"Downloading {what}"


def cancelled_sentence(name: str) -> str:
    """What a cancelled download says, naming it, so two are told apart."""
    return f"{name}: download cancelled. Nothing was installed."


def no_phase(_step: str) -> None:
    """The phase callback of an action with no download window."""


@dataclass(slots=True)
class _Row:
    key: str
    name: str
    status: Any
    gauge: Any
    cancel: threading.Event = field(default_factory=threading.Event)
    #: Still downloading: the only part Cancel can stop.
    downloading: bool = True
    finished: bool = False
    speech: StageSpeech | None = None


class DownloadWindow(wx.Frame):
    """The modeless window. Built by :class:`QuillVilleProgressMixin`, never directly."""

    def __init__(self, parent: Any, on_gone: Callable[[], None]) -> None:
        # No FRAME_FLOAT_ON_PARENT: an owned window has no Alt+Tab entry of its own.
        super().__init__(parent, title="Downloading")
        self._on_gone = on_gone
        self.rows: dict[str, _Row] = {}
        self._panel = wx.Panel(self)
        self._panel.SetHelpText(
            "Each download QuillVille is doing, one line and one bar each. QuillVille's "
            "own window stays usable while it works."
        )
        self._rows_sizer = wx.BoxSizer(wx.VERTICAL)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(self._rows_sizer, 1, wx.EXPAND | wx.ALL, _PAD)
        # No access key on Cancel or Close (GATE-14): Escape already serves it.
        self.button = wx.Button(self._panel, wx.ID_CANCEL, label="Cancel")
        self.button.SetHelpText(_CANCEL_HELP)
        from quill.ui.dialog_contract import bind_close_button

        bind_close_button(self, self.button, modeless=True)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer()
        buttons.Add(self.button, 0, wx.ALL, _PAD)
        root.Add(buttons, 0, wx.EXPAND)
        self._panel.SetSizer(root)
        self.SetSize(dip_size(self, 560, 220))
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.Bind(wx.EVT_CLOSE, self._on_close)

    # -- rows ---------------------------------------------------------------- #

    def add(self, key: str, name: str) -> _Row:
        """A row for *key*'s download; the first row's box takes the focus."""
        # Windows names an edit box from the label made just before it (no "&").
        label = wx.StaticText(self._panel, label=f"{name}:")
        status = wx.TextCtrl(self._panel, style=wx.TE_READONLY)
        status.SetName(f"{name} download")
        status.SetHelpText(_STATUS_HELP)
        status.ChangeValue("Starting the download")
        gauge = wx.Gauge(self._panel, range=100)
        gauge.SetName(f"{name} progress")
        gauge.SetHelpText(_GAUGE_HELP)
        line = wx.BoxSizer(wx.HORIZONTAL)
        line.Add(label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, _PAD)
        line.Add(status, 3, wx.EXPAND | wx.RIGHT, _PAD)
        line.Add(gauge, 1, wx.ALIGN_CENTER_VERTICAL)
        self._rows_sizer.Add(line, 0, wx.EXPAND | wx.BOTTOM, _PAD)
        first = not self.rows
        row = _Row(key, name, status, gauge)
        self.rows[key] = row
        self.button.MoveAfterInTabOrder(gauge)  # Cancel stays last
        self._relabel()
        self._panel.Layout()
        if first:  # after the window's own activation, which can undo a SetFocus
            status.SetFocus()
            wx.CallAfter(_focus, status)
        return row

    def _relabel(self) -> None:
        names = [row.name for row in self.rows.values()]
        done = all(row.finished for row in self.rows.values())
        downloading = any(row.downloading and not row.finished for row in self.rows.values())
        title = window_title(names, finished=done, installing=not done and not downloading)
        if self.GetTitle() != title:
            self.SetTitle(title)  # the reader says a new title itself (GATE-13)
        # Cancel only while a download can still be stopped; then Close, which never
        # stops an install (owner, 2026-12-29: offer Cancel where it is safe).
        label = "Cancel" if downloading else "Close"
        if self.button.GetLabel() != label:
            self.button.SetLabel(label)
            self.button.SetHelpText(_CANCEL_HELP if downloading else _CLOSE_HELP)

    def show_tick(self, key: str, tick: Tick) -> None:
        row = self.rows.get(key)
        if row is None or row.finished:
            return
        _set(row.status, tick.line)
        if tick.percent >= 0:
            row.gauge.SetValue(min(100, tick.percent))
        else:
            row.gauge.Pulse()

    def show_phase(self, key: str, step: str) -> None:
        row = self.rows.get(key)
        if row is None or row.finished:
            return
        row.downloading = False
        row.gauge.SetValue(100)
        _set(row.status, PHASE_WORDS.get(step, step))
        self._relabel()

    def show_setup(self, key: str, state: SetupState) -> str:
        """Where *key*'s setup has got; returns the line, for speech."""
        row = self.rows.get(key)
        if row is None or row.finished:
            return ""
        row.downloading = False
        line = state.line(row.name)
        _set(row.status, line)
        if state.percent >= 0:
            row.gauge.SetValue(min(100, state.percent))
        else:
            row.gauge.Pulse()
        self._relabel()
        return line

    def show_result(self, key: str, sentence: str, *, ok: bool) -> None:
        row = self.rows.get(key)
        if row is None:
            return
        row.finished = True
        row.downloading = False
        row.gauge.SetValue(100 if ok else 0)
        _set(row.status, sentence)
        self._relabel()

    def has_focus_here(self) -> bool:
        """The person is in this window: its boxes are read, so nothing is said."""
        try:
            if not self.IsActive():
                return False
            focused = wx.Window.FindFocus()
            return focused is not None and wx.GetTopLevelParent(focused) is self
        except RuntimeError:
            return False

    # -- closing ----------------------------------------------------------------- #

    def cancel_downloads(self) -> int:
        """Stop every download still downloading. Returns how many."""
        count = 0
        for row in self.rows.values():
            if row.downloading and not row.finished:
                row.cancel.set()
                count += 1
        return count

    def _on_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_ESCAPE and not (
            event.ControlDown() or event.AltDown() or event.ShiftDown()
        ):
            self.Close()
            return
        event.Skip()

    def _on_close(self, event: Any) -> None:
        self.cancel_downloads()
        self._on_gone()
        event.Skip()  # the frame's own handling destroys it


def _set(box: Any, text: str) -> None:
    """Repaint *box*, leaving the caret where a reader arrowing through it left it."""
    if box.GetValue() == text:
        return
    pos = min(box.GetInsertionPoint(), len(text)) if box.HasFocus() else 0
    box.ChangeValue(text)
    box.SetInsertionPoint(pos)


def _focus(control: Any) -> None:
    try:
        control.SetFocus()
    except RuntimeError:  # the window closed first
        pass


class QuillVilleProgressMixin:
    """Mixed into ``QuillVilleFrame``: the download window and its reporters."""

    _download_window: DownloadWindow | None = None

    def _progress(self, row: Any, verb: str) -> Callable[[int, int], None]:
        """A progress callback for a worker: every 5 percent, to the Download cell."""
        last = {"shown": -1}
        name = row.app.name

        def report(done: int, total: int) -> None:
            percent = int(done * 100 / total) if total > 0 else -1
            step = percent // 5 if percent >= 0 else done // (1024 * 1024)
            if step == last["shown"]:
                return
            last["shown"] = step
            amount = f"{percent}%" if percent >= 0 else f"{done // (1024 * 1024)} MB"
            text = f"{verb.capitalize()} {name}: {amount}"
            wx.CallAfter(self._note_progress, row.key, text)  # type: ignore[attr-defined]

        return report

    def _window_for_downloads(self) -> DownloadWindow:
        window = self._download_window
        if window is None:

            def gone() -> None:
                self._download_window = None

            window = DownloadWindow(self.frame, gone)  # type: ignore[attr-defined]
            self._download_window = window
            window.Show()
        return window

    def _download_reporters(
        self,
        key: str,
        name: str,
        *,
        portable: bool,
        status_progress: Callable[[int, int], None],
    ) -> tuple[Callable[[int, int], None], Callable[[str], None], Callable[[SetupState], None]]:
        """A worker's progress, phase and setup callbacks for *key*, wired to the window.

        Built on the UI thread; the three callables run on the worker.
        """
        window = self._window_for_downloads()
        row = window.add(key, name)
        clock = DownloadClock(name, what="the portable copy" if portable else "the installer")
        row.speech = StageSpeech(name)
        cancel = row.cancel

        def progress(done: int, total: int) -> None:
            if cancel.is_set():
                raise DownloadCancelled("Download cancelled.")
            status_progress(done, total)
            tick = clock.tick(done, total)
            if tick.repaint:
                wx.CallAfter(self._show_tick, key, tick)
            if tick.spoken:
                wx.CallAfter(self._say_progress, tick.spoken)

        def phase(step: str) -> None:
            wx.CallAfter(self._show_phase, key, step)

        def setup(state: SetupState) -> None:
            wx.CallAfter(self._show_setup, key, state)

        return progress, phase, setup

    def _show_setup(self, key: str, state: SetupState) -> None:
        window = self._download_window
        if window is None:
            return
        line = window.show_setup(key, state)
        row = window.rows.get(key)
        if line and row is not None and row.speech is not None:
            spoken = row.speech.hear(line)
            if spoken:
                self._say_progress(spoken)

    def _show_tick(self, key: str, tick: Tick) -> None:
        window = self._download_window
        if window is not None:
            window.show_tick(key, tick)

    def _show_phase(self, key: str, step: str) -> None:
        window = self._download_window
        if window is not None:
            window.show_phase(key, step)

    def _main_window_active(self) -> bool:
        try:
            return bool(self.frame.IsActive())  # type: ignore[attr-defined]
        except RuntimeError:
            return False

    def _say_progress(self, text: str) -> None:
        """A quarter (or thirty seconds) passed: said only in QuillVille's main window.

        In the download window the reader reads the box; in another program the
        person is doing something else, and hears only the result.
        """
        window = self._download_window
        if window is None or window.has_focus_here() or not self._main_window_active():
            return
        self._announce(text)  # type: ignore[attr-defined]

    def _download_finished(self, key: str, sentence: str, *, ok: bool) -> None:
        window = self._download_window
        if window is not None and key in window.rows:
            window.show_result(key, sentence, ok=ok)
