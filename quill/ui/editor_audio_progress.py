"""A short-lived, cancelable worker owned by an accessible modal dialog."""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable
from typing import Any

import wx

from quill.stability.task_manager import TaskManager
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name, show_modal_dialog


def run_audio_job(
    parent: wx.Window,
    title: str,
    work: Callable[[threading.Event, Callable[[int, int], None]], Any],
) -> Any:
    """Run without touching wx from the worker; wait for a truthful terminal outcome."""
    cancel = threading.Event()
    results: queue.Queue[tuple[bool, Any]] = queue.Queue(maxsize=1)
    progress: queue.SimpleQueue[tuple[int, int]] = queue.SimpleQueue()
    dialog = wx.Dialog(parent, title="Speech audio progress")
    layout = wx.BoxSizer(wx.VERTICAL)
    label = wx.StaticText(dialog, label=f"{title}. Cancel requests a safe stop.")
    gauge = wx.Gauge(dialog, range=100)
    set_accessible_name(gauge, "Progress")
    gauge.SetHelpText("Progress for the current operation. Cancel stops at a safe boundary.")
    stop = wx.Button(dialog, wx.ID_CANCEL, "Cancel")
    stop.SetHelpText("Request a stop. The window stays open until the worker has stopped.")
    layout.Add(label, 0, wx.ALL, 10)
    layout.Add(gauge, 0, wx.EXPAND | wx.ALL, 10)
    layout.Add(stop, 0, wx.ALL | wx.EXPAND, 10)
    dialog.SetSizerAndFit(layout)
    dialog.SetMinSize(dialog.FromDIP((360, 120)))
    apply_modal_ids(dialog, cancel_id=wx.ID_CANCEL, escape_id=wx.ID_CANCEL)
    outcome: list[tuple[bool, Any]] = []
    timer = wx.Timer(dialog)

    def request_stop(_event: Any) -> None:
        cancel.set()
        label.SetLabel("Stopping safely. Please wait.")
        stop.Disable()

    def close(event: wx.CloseEvent) -> None:
        request_stop(event)
        if event.CanVeto():
            event.Veto()
        else:
            event.Skip()

    def tick(_event: wx.TimerEvent) -> None:
        latest = None
        while True:
            try:
                latest = progress.get_nowait()
            except queue.Empty:
                break
        if latest is not None and not cancel.is_set():
            done, total = latest
            if total > 0:
                gauge.SetValue(max(0, min(100, int(done * 100 / total))))
            else:
                gauge.Pulse()
        elif not cancel.is_set():
            gauge.Pulse()
        try:
            result = results.get_nowait()
        except queue.Empty:
            return
        outcome.append(result)
        timer.Stop()
        dialog.EndModal(wx.ID_OK)

    def worker(**_task_context: Any) -> None:
        try:
            result = work(cancel, lambda done, total: progress.put((done, total)))
        except Exception as error:  # noqa: BLE001 - present terminal result on UI thread
            results.put((False, error))
        else:
            results.put((True, result))

    stop.Bind(wx.EVT_BUTTON, request_stop)
    dialog.Bind(wx.EVT_CLOSE, close)
    dialog.Bind(wx.EVT_TIMER, tick, timer)
    manager = TaskManager(max_workers=1)
    try:
        manager.submit("Speech audio", worker)
        timer.Start(100)
        show_modal_dialog(dialog, "Speech audio progress")
    finally:
        timer.Stop()
        cancel.set()
        manager.shutdown(wait=False)
        dialog.Destroy()
    if not outcome:
        raise RuntimeError("The audio operation was interrupted.")
    ok, value = outcome[0]
    if not ok:
        raise value
    return value
