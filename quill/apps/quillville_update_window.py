"""The update window: what an app's Check for Updates is doing once the app has closed.

Owner, 2026-12-29: installs are quiet for everyone, with constant feedback.
Until now an app's "Install and restart" closed the app, and nothing was heard
until it came back -- or did not. Now the app starts this small window just
before it exits (:mod:`quill.core.updater.update_window_start`), and the window
follows the update in words:

* **One line, one bar, two buttons.** The line says what is happening
  ("Waiting for Quill Radio to close", "Installing the shared runtime: 40
  percent", "Starting Quill Radio 4.0.2"); the bar shows the percentage when
  the setup gives one. It is a read-only box named by the label before it, and
  it has the focus, so the reader reads it when the window opens.
* **Cancel, only while it is safe** (owner: "Be very friendly and offer Cancel
  where it is safe and makes sense"). While the app closes and the setup gets
  ready, Cancel stops the update before anything is changed and the app opens
  again as it was. Once files are being replaced it is disabled, and one plain
  sentence says why (:data:`quill.core.updater.update_watch.NOT_SAFE_NOW`).
* **Close, always** (and Escape): it closes this window only. The update keeps
  going, and the app says how it ended when it opens again ("Updated to
  4.0.2.", ``quill.core.updater.apply``).
* **Speech only for what the reader does not already say** (GATE-13). A stage
  change is said at most every thirty seconds
  (:class:`quill.core.updater.setup_progress.StageSpeech`); the ending is left
  to the app that opens again, except when nothing will open (the app was
  still open, or an undo was impossible), when the window says it. Everything
  goes through the announcement service, so braille has it too.
* **It may be closed for you.** An update that replaces the shared runtime
  makes Windows close every program using it, this window included. Only the
  words stop: the update runs from its own helper, outside the runtime, which
  is why the window watches the helper instead of running the setup itself.

Started as ``python -m quill.apps.quillville_update_window`` under the app's
own interpreter; named ``quillville_*`` so QuillVille's F1 help audit covers it.
"""

from __future__ import annotations

import argparse
import contextlib
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import wx

from quill.core.updater.setup_progress import StageSpeech
from quill.core.updater.update_watch import UpdateView, UpdateWatch
from quill.ui.dpi import dip, dip_size

__all__ = ["UpdateWindow", "main", "window_title"]

_POLL_MS = 500
#: How long a finished window stays, when the app that opens again will say how it went.
_LINGER_MS = 6000

_STATUS_HELP = (
    "What the update is doing now, in words, and at the end how it went. The app "
    "opens again by itself when the update is done."
)
_GAUGE_HELP = "How far the update has got, when the setup says; otherwise the bar moves on its own."
_CANCEL_HELP = (
    "Stops the update before anything is changed. The app opens again as it was. Offered "
    "only while stopping is safe."
)
_CLOSE_HELP = (
    "Closes this window. The update keeps going, and the app says how it went when it opens again."
)


def window_title(name: str, *, finished: bool) -> str:
    """ "Updating Quill Radio", then "Finished updating Quill Radio"."""
    return f"Finished updating {name}" if finished else f"Updating {name}"


class UpdateWindow(wx.Frame):
    """One update's line, bar, Cancel and Close."""

    def __init__(
        self,
        watch: UpdateWatch,
        *,
        announce: Callable[[str], None],
        poll_ms: int = _POLL_MS,
        speech: StageSpeech | None = None,
    ) -> None:
        super().__init__(None, title=window_title(watch.app_name, finished=False))
        self.watch = watch
        self._announce = announce
        self._speech = speech or StageSpeech(f"{watch.app_name} {watch.version}".strip())
        self.finished = False
        panel = wx.Panel(self)
        panel.SetHelpText(
            "One app's update, after the app closed for it: a line saying what is "
            "happening and a bar beside it."
        )
        # Windows names an edit box from the label made just before it (no "&").
        label = wx.StaticText(panel, label=f"{watch.app_name}:")
        self.status = wx.TextCtrl(panel, style=wx.TE_READONLY)
        self.status.SetName(f"{watch.app_name} update")
        self.status.SetHelpText(_STATUS_HELP)
        self.status.ChangeValue(f"Waiting for {watch.app_name} to close")
        self.gauge = wx.Gauge(panel, range=100)
        self.gauge.SetName(f"{watch.app_name} update progress")
        self.gauge.SetHelpText(_GAUGE_HELP)
        # No access key on Cancel or Close (GATE-14): Escape already serves Close.
        self.cancel = wx.Button(panel, wx.ID_ANY, label="Cancel")
        self.cancel.SetHelpText(_CANCEL_HELP)
        self.close = wx.Button(panel, wx.ID_CLOSE, label="Close")
        self.close.SetHelpText(_CLOSE_HELP)
        from quill.ui.dialog_contract import bind_close_button

        bind_close_button(self, self.close, modeless=True)
        self.cancel.Bind(wx.EVT_BUTTON, lambda _e: self.cancel_update())
        pad = dip(self, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, pad)
        row.Add(self.status, 1, wx.EXPAND)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer()
        buttons.Add(self.cancel, 0, wx.RIGHT, pad)
        buttons.Add(self.close, 0)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(row, 0, wx.EXPAND | wx.ALL, pad)
        root.Add(self.gauge, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, pad)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, pad)
        panel.SetSizer(root)
        self.SetSize(dip_size(self, 560, 170))
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self._timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda _e: self.refresh(), self._timer)
        self._poll_ms = poll_ms
        from quill.ui import app_context_help

        app_context_help.install(self)

    # -- what it shows ---------------------------------------------------------

    def start(self) -> None:
        self.refresh()
        self._timer.Start(self._poll_ms)

    def refresh(self) -> UpdateView:
        """Read the update's files once and repaint; returns what was shown."""
        view = self.watch.poll()
        _set(self.status, view.line)
        if view.percent >= 0:
            self.gauge.SetValue(min(100, view.percent))
        elif not view.finished:
            self.gauge.Pulse()
        self._offer_cancel(view.can_cancel and not view.finished)
        if view.cancel_gone:
            self._announce(view.cancel_gone)
            self._speech.said_elsewhere()
        if view.finished:
            self._finish(view)
        else:
            spoken = self._speech.hear(view.line)
            if spoken:
                self._announce(spoken)
            if self.watch.wizard and "own window" in view.line:
                _allow_foreground()  # the setup's wizard may come to the front
        return view

    def _offer_cancel(self, offered: bool) -> None:
        if self.cancel.IsEnabled() == offered:
            return
        if not offered and self.cancel.HasFocus():
            self.close.SetFocus()  # never strand the focus on a disabled button
        self.cancel.Enable(offered)

    def _finish(self, view: UpdateView) -> None:
        if self.finished:
            return
        self.finished = True
        self._timer.Stop()
        self.SetTitle(window_title(self.watch.app_name, finished=True))
        if not view.app_says:
            self._announce(view.line)  # nothing else will say it
            return
        # The app opens again and says how it went; this window steps aside.
        wx.CallLater(_LINGER_MS, self._close_quietly)

    def _close_quietly(self) -> None:
        with contextlib.suppress(RuntimeError):  # already gone
            self.Close()

    # -- what it does -------------------------------------------------------------

    def cancel_update(self) -> bool:
        """Cancel: ask the update to stop before anything is changed."""
        if self.watch.request_cancel():
            self._offer_cancel(False)
            _set(self.status, "Cancelling the update")
            self._announce(
                f"Cancelling. Nothing will be changed, and {self.watch.app_name} will open again."
            )
            return True
        self._offer_cancel(False)
        self._announce("It is too late to cancel: the update is replacing files. It will finish.")
        return False

    def _on_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_ESCAPE and not (
            event.ControlDown() or event.AltDown() or event.ShiftDown()
        ):
            self.Close()
            return
        event.Skip()

    def _on_close(self, event: Any) -> None:
        self._timer.Stop()  # the update itself is not touched
        event.Skip()


def _set(box: Any, text: str) -> None:
    """Repaint *box*, leaving the caret where a reader arrowing through it left it."""
    if box.GetValue() == text:
        return
    pos = min(box.GetInsertionPoint(), len(text)) if box.HasFocus() else 0
    box.ChangeValue(text)
    box.SetInsertionPoint(pos)


def _allow_foreground() -> None:
    with contextlib.suppress(Exception):
        import ctypes

        ctypes.windll.user32.AllowSetForegroundWindow(-1)  # type: ignore[attr-defined]


def parse_arguments(argv: Sequence[str]) -> UpdateWatch:
    """The watch the app's command line describes (``update_window_start.window_command``)."""
    parser = argparse.ArgumentParser(prog="quillville_update_window", add_help=False)
    parser.add_argument("--status", required=True)
    parser.add_argument("--progress", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--version", default="")
    parser.add_argument("--log", default="")
    parser.add_argument("--wizard", action="store_true")
    parser.add_argument("--no-health", action="store_true")
    args = parser.parse_args(list(argv))
    return UpdateWatch(
        status_path=Path(args.status),
        progress_path=Path(args.progress),
        setup_log=Path(args.log) if args.log else None,
        app_name=args.name,
        version=args.version,
        health_checked=not args.no_health,
        wizard=args.wizard,
    )


class _Voice:
    """The announcement service for a window with no app around it (speech and braille)."""

    def __init__(self) -> None:
        self.settings = None
        self._service: Any = None
        try:
            from quill.platform.announce_engine import AnnouncementEngine
            from quill.ui.announce_wiring import build_announcement_service

            self._announcement_engine = AnnouncementEngine()
            self._service = build_announcement_service(self)
        except Exception:  # noqa: BLE001 - a silent window still shows the words
            self._service = None

    def say(self, text: str) -> None:
        if self._service is None or not text:
            return
        from quill.ui.announce_shim import build_announcement

        with contextlib.suppress(Exception):
            self._service.announce(build_announcement(text))


def main(argv: Sequence[str] | None = None) -> int:
    """Open the window for the update the command line names; return when it closes."""
    from quill.core.net import configure_ssl_trust

    configure_ssl_trust()  # the family rule for every app, though this one stays offline
    watch = parse_arguments(sys.argv[1:] if argv is None else argv)
    from quill.core.paths import app_data_dir
    from quill.stability.logging_config import configure_logging

    # Its own folder: the app it follows writes logs/quill.log as it closes and reopens.
    log_listener = configure_logging(app_data_dir() / "logs" / "update-window")
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()  # before the first window, or Windows stretches it (#1702)
    app = wx.App()
    from quill.core.quillville import surface_help
    from quill.ui import app_context_help

    app_context_help.activate(surface_help.purpose_for_title)
    voice = _Voice()
    window = UpdateWindow(watch, announce=voice.say)
    window.Show()
    window.Raise()
    window.status.SetFocus()
    window.start()
    try:
        app.MainLoop()
    finally:
        log_listener.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
