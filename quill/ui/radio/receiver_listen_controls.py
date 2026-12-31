"""Listen, Stop Listening and the dial keys inside the Radio Receivers window.

Kept out of ``receiver_dialog.py`` (a growing window; GATE-11) the way the
other Radio surfaces keep a self-contained concern in a module of its own.  The
dialog owns the widgets it already had; this adds the two buttons and the
arrow-key dial on the Frequency box, and hands everything real to the shared
:class:`~quill.ui.radio.receiver_listening.ReceiverListening` session, which is
also what the Receiver Dial menu drives while this window is closed.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.radio.receivers import RemoteReceiver, preview_tuning

__all__ = ["ListenControls", "mode_choices_for"]

_FM_MODES = ("FM", "AM", "USB", "LSB", "CW", "NFM")


def mode_choices_for(receiver: RemoteReceiver) -> tuple[str, ...]:
    """The receive modes to offer for *receiver*, from its protocol's adapter."""
    from quill.io.receiver_adapters import adapter_for

    adapter = adapter_for(receiver.receiver_type)
    return adapter.modes if adapter is not None and adapter.modes else _FM_MODES


class ListenControls:
    def __init__(self, dialog: Any, panel: Any, sizer: Any, session: Any, announce: Any) -> None:
        self._dialog = dialog
        self._session = session
        self._announce = announce
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.listen = wx.Button(panel, label="&Listen")
        self.stop = wx.Button(panel, label="Sto&p Listening")
        self.listen.SetHelpText(
            "Play the highlighted FM-DX, KiwiSDR or OpenWebRX receiver inside Radio, or one "
            "explicitly operator-confirmed Phantom bridge. You are asked before connecting. "
            "Up and Down tune a supported dial; a manual bridge cannot confirm frequency."
        )
        self.stop.SetHelpText("Stop listening to the receiver and release its connection.")
        row.Add(self.listen, 0, wx.ALL, 3)
        row.Add(self.stop, 0, wx.ALL, 3)
        sizer.Add(row, 0, wx.ALIGN_LEFT | wx.LEFT | wx.RIGHT, 3)
        self.listen.Bind(wx.EVT_BUTTON, lambda _event: self._listen())
        self.stop.Bind(wx.EVT_BUTTON, lambda _event: self._session.stop())

    def bind_dial_keys(self, frequency_box: Any) -> None:
        """Up/Down step, Page Up/Down take a big step, Ctrl+Home/End the band edges."""
        self._frequency = frequency_box
        frequency_box.Bind(wx.EVT_CHAR_HOOK, self._on_key)

    def _listen(self) -> None:
        receiver = self._dialog._selected
        if receiver is None:
            self._announce("Select a receiver first.")
            return
        self._session.listen(receiver, parent=self._dialog)

    def live_for(self, receiver: RemoteReceiver | None) -> bool:
        session = self._session
        return bool(
            receiver is not None
            and session is not None
            and session.listening
            and session.receiver is not None
            and session.receiver.identity == receiver.identity
        )

    def resolved(self, receiver: RemoteReceiver) -> RemoteReceiver:
        """The receiver with the access this session found out, when listening."""
        return self._session.receiver if self.live_for(receiver) else receiver

    def apply(self, mhz: Any, mode: str | None = None) -> None:
        self._session.tune_to(mhz, mode)
        self._show_dial()

    def live_preview(self, receiver: RemoteReceiver) -> Any:
        """A preview of the live dial position, for Save Preset while listening."""
        if not self.live_for(receiver) or self._session.dial is None:
            return None
        mode = self._session.mode.upper() if self._session.mode else "FM"
        return preview_tuning(self._session.receiver, self._session.dial.frequency_mhz, mode=mode)

    def _show_dial(self) -> None:
        dial = self._session.dial
        if dial is not None:
            self._frequency.ChangeValue(self._session.dial_text())
            if self._session.khz_dial and self._session.mode:
                self._dialog._mode.SetValue(self._session.mode.upper())
            self._frequency.SetInsertionPointEnd()

    def _on_key(self, event: Any) -> None:
        code = event.GetKeyCode()
        if not self.live_for(self._dialog._selected):
            event.Skip()
            return
        if code in (wx.WXK_UP, wx.WXK_DOWN):
            self._session.step(1 if code == wx.WXK_UP else -1)
        elif code in (wx.WXK_PAGEUP, wx.WXK_PAGEDOWN):
            self._session.step(1 if code == wx.WXK_PAGEUP else -1, big=True)
        elif event.ControlDown() and code in (wx.WXK_HOME, wx.WXK_END):
            self._session.edge(high=code == wx.WXK_END)
        else:
            event.Skip()
            return
        self._show_dial()
