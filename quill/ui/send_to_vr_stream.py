"""One keyboard dialog for selecting a card, reviewing local files and sending."""

from __future__ import annotations

import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from typing import Any

import wx

from quill.core.devices import vr_audio, vr_transfer
from quill.core.devices.vr_stream import CardInfo, SendItem, Shelf
from quill.core.podcasts.audio_export import POLL_SECONDS
from quill.core.volume_info import format_capacity
from quill.platform.windows import removable_watch as drives
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip
from quill.ui.spoken_progress import MilestoneSpeaker

TITLE = "Send to Victor Reader Stream"


@dataclass(frozen=True)
class LocalSource:
    prepare: Callable[[Path], SendItem]
    eligible: Callable[[], bool]


Ready = Callable[[float], list[SendItem] | LocalSource | None]


def watch_cards(host: Any) -> None:
    if sys.platform != "win32":
        return
    timer = wx.Timer(host.frame)
    host._stream_timer = timer
    previous: list[CardInfo] = []
    busy = False

    def found(_: str, current: list[CardInfo]) -> None:
        nonlocal previous, busy
        busy = False
        if host.frame and not getattr(host, "_cast_closing", False):
            for card in drives.arrivals(previous, current):
                host._announce("Victor Reader card found in drive " + card.description())
        previous = current

    def tick(event: Any) -> None:
        nonlocal busy
        if not busy and not getattr(host, "_cast_closing", False):
            busy = True
            host._task_manager.submit(
                "stream-cards",
                lambda **kw: drives.cards(),
                on_success=found,
                on_failure=lambda *_: found("", previous),
            )

    host.frame.Bind(wx.EVT_TIMER, tick, source=timer)
    timer.Start(2000)


class Sender(wx.Dialog):
    def __init__(
        self, host: Any, count: int, start: Callable[[], None], ready: Ready, scratch: Path
    ):
        super().__init__(host.frame, title=TITLE)
        self.host = host
        self.start = start
        self.ready = ready
        self.scratch = scratch
        self.stop = Event()
        self.busy = False
        self.local: LocalSource | None = None
        self.jobs: list[vr_transfer.Job] = []
        self.result = ""
        self.count = count
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.poll, source=self.timer)
        panel = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(self, label="Stream &V3 card in a Windows reader")
        self.choice = wx.Choice(self)
        self.choice.SetName("Stream V3 card in a Windows reader")
        self.choice.SetHelpText("Choose your Stream V3 SD card. Cable connections are unavailable.")
        self.details = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE, size=(dip(self, 440), dip(self, 150))
        )
        self.details.SetName("Transfer details")
        self.details.SetHelpText(
            "Review the destination, space and conversion details before sending."
        )
        self.details.ChangeValue("Looking for a Victor Reader card.")
        self.eject = wx.CheckBox(self, label="&Eject when done")
        self.eject.SetValue(True)
        self.eject.SetHelpText(
            "Request eject after a successful transfer. Wait for Windows to confirm safe removal."
        )
        self.action = wx.Button(self, wx.ID_OK, "&Prepare")
        self.action.SetHelpText("Prepare local copies. Review the summary, then choose Send.")
        self.action.SetDefault()
        self.action.Disable()
        cancel = wx.Button(self, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Stop sending. Complete files stay on the card. Downloads can continue.")
        bind_close_button(self, cancel, modeless=False)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.Bind(wx.EVT_CLOSE, lambda event: self.EndModal(wx.ID_CANCEL))
        self.action.Bind(wx.EVT_BUTTON, self.advance)
        for control in (label, self.choice, self.details, self.eject, self.action, cancel):
            panel.Add(control, 0, wx.EXPAND | wx.ALL, dip(self, 5))
        self.SetSizerAndFit(panel)
        self.CentreOnParent()
        self.choice.SetFocus()
        wx.CallAfter(self.scan)

    def EndModal(self, code: int) -> None:
        if self.busy and code == wx.ID_CANCEL:
            self.stop.set()
            self.status("Stopping the transfer.")
            return
        if code == wx.ID_CANCEL:
            self.result = "Cancelled before sending."
        self.timer.Stop()
        super().EndModal(code)

    def status(self, message: str) -> None:
        self.details.ChangeValue(message)
        self.host._announce(message)

    def run(self, work: Callable[..., Any], done: Callable[..., None]) -> None:
        self.busy = True
        self.action.Disable()

        def completed(_: str, result: Any) -> None:
            self.busy = False
            if self.stop.is_set() and not self.jobs:
                self.finish("Cancelled before sending.")
                return
            done(result)

        def failed(_: str, exc: BaseException) -> None:
            self.busy = False
            self.finish(f"Transfer stopped. {exc}")

        def progress(_: str, message: str) -> None:
            if self and self.busy and not self.stop.is_set():
                self.status(message)

        try:
            self.host._task_manager.submit(
                "send-stream", work, on_success=completed, on_failure=failed, on_progress=progress
            )
        except RuntimeError as exc:
            failed("", exc)

    def scan(self) -> None:
        if self and self.IsModal():
            self.run(lambda **kw: drives.cards(), self.found)

    def found(self, cards: list[CardInfo]) -> None:
        if not cards:
            self.finish("No card found. Insert a Stream V3 card in a Windows reader and try again.")
            return
        self.cards = cards
        self.choice.SetItems([c.description() for c in cards])
        self.choice.SetSelection(0)
        self.action.Enable()
        self.status(
            f"{self.count} selected. Choose the Stream V3 card. "
            "Prepare makes a local copy. Cast downloads missing episodes if needed. "
            "Nothing goes on the card until you choose Send."
        )

    def advance(self, event: Any) -> None:
        self.action.Disable()
        if self.jobs:
            local = getattr(self, "local", None)
            if local and not local.eligible():
                self.finish("The selection changed. Review it again. Nothing sent.")
                return
            self.eject.Disable()
            eject = self.eject.GetValue()

            def copy(cancellation_token: Any, progress_callback: Any, **kw: Any) -> str:
                stop = vr_audio.Stop(
                    lambda: self.stop.is_set() or cancellation_token.is_cancelled()
                )

                def check() -> None:
                    stop.check()
                    drives.verify(self.card)

                speaker = MilestoneSpeaker(label="Sending")

                def update(percent: int) -> None:
                    phrase = speaker.phrase_for(percent)
                    if phrase:
                        progress_callback(phrase)

                return vr_transfer.transfer(
                    self.card,
                    self.jobs,
                    check=check,
                    progress=update,
                    eject=(lambda: drives.eject(self.card)) if eject else None,
                    converted=self.converted,
                )

            self.status("Sending files. Press Escape to cancel.")
            self.run(copy, self.finish)
            return
        self.card = self.cards[self.choice.GetSelection()]
        self.choice.Disable()
        self.status("Preparing files. Press Escape to stop waiting. Queued downloads can continue.")
        self.started = time.monotonic()
        try:
            self.start()
        except Exception as exc:
            self.finish(f"Could not prepare files. {exc}")
            return
        self.poll(None)

    def poll(self, event: Any) -> None:
        try:
            items = self.ready(time.monotonic() - self.started)
        except Exception as exc:
            self.finish(f"Could not prepare files. {exc}")
            return
        if items is None:
            self.timer.StartOnce(int(POLL_SECONDS * 1000))
            return

        if isinstance(items, LocalSource):
            self.local = items
            if not items.eligible():
                self.finish("The selection changed. Review it again. Nothing sent.")
                return

        def prepare(cancellation_token: Any, progress_callback: Any, **kw: Any) -> Any:
            stop = vr_audio.Stop(lambda: self.stop.is_set() or cancellation_token.is_cancelled())
            drives.verify(self.card)
            results = []
            speaker = MilestoneSpeaker(label="Preparing")
            stop.check()
            sources = [items.prepare(self.scratch)] if isinstance(items, LocalSource) else items
            for i, item in enumerate(sources):
                stop.check()
                phrase = speaker.phrase_for(i * 100 // len(sources))
                if phrase:
                    progress_callback(phrase)
                results.append(
                    vr_audio.prepare(item, self.scratch / str(i), stop)
                    if item.shelf == Shelf.PODCASTS
                    else (item, "")
                )
            jobs = vr_transfer.plan([item for item, _ in results], self.card)
            return jobs, [codec for _, codec in results if codec]

        self.run(prepare, self.review)

    def review(self, value: Any) -> None:
        self.jobs, codecs = value
        self.converted = len(codecs)
        size = sum(job.size for job in self.jobs)
        folders = sorted({j.relative.parent.name for j in self.jobs})
        shelf = "Saved Podcasts" if self.jobs[0].relative.parts[0] == Shelf.PODCASTS else "Text"
        message = (
            f"{shelf}, {', '.join(folders)}. {len(self.jobs)} files. "
            f"{format_capacity(size)}. {self.card.description()}. "
            f"About {(self.card.free - size) / 2**30:.2f} GB left after sending."
        )
        if getattr(self, "local", None):
            message = f"{self.jobs[0].relative.name}. {message}"
        if codecs:
            message += f" Converted {len(codecs)} to MP3 ({', '.join(sorted(set(codecs)))})."
        if self.card.filesystem.upper() == "EXFAT":
            message += " Check that your player reads this exFAT card."
        self.action.SetLabel("&Send")
        self.action.Enable()
        self.action.SetFocus()
        self.status(
            message + " Adding files may reset positions or bookmarks. Enter sends. Escape cancels."
        )

    def finish(self, result: str) -> None:
        self.result = result
        self.EndModal(wx.ID_OK)


def show_sender(host: Any, count: int, start: Callable[[], None], ready: Ready) -> None:
    with tempfile.TemporaryDirectory() as temp:
        dialog = Sender(host, count, start, ready, Path(temp))
        try:
            show_modal_dialog(dialog, TITLE)
            result = dialog.result
        finally:
            dialog.Destroy()
    if result:
        host._announce(result)


def send_local(
    parent: Any,
    announce: Callable[[str], None],
    prepare: Callable[[Path], SendItem],
    eligible: Callable[[], bool],
) -> None:
    """Prepare a reviewed selection off thread and recheck it on the Send action."""
    from quill.ui.off_thread import shared_task_manager

    host = SimpleNamespace(frame=parent, _announce=announce, _task_manager=shared_task_manager())
    show_sender(host, 1, lambda: None, lambda _: LocalSource(prepare, eligible))
