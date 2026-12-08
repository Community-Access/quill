"""Batch > Receive from phone over Wi-Fi (qs.md Part 7.2, Route B).

The window shows, and puts focus on, the address to open on the phone; the
screen reader reads it there, so Scan does not say it again. Pages that arrive
are added and read like any other picture -- held a moment if Scan is busy,
never dropped -- and a sentence says how many came. The receiver runs only
while this window is open, and closes itself after ten minutes with nothing
sent. The listening itself is ``quill.io.scanning.phone_receiver``.
"""

import io
import os
import sys
from pathlib import Path
from tempfile import gettempdir

import wx

from quill.io.scanning.inbox import check_picture
from quill.io.scanning.phone_receiver import Receiver
from quill.stability.safe_mode import should_enable_safe_mode
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size

#: How often the window adds waiting pages and checks for ten idle minutes.
TICK = 2_000

INTRO = (
    "On your phone, connected to the same Wi-Fi as this computer, open this address "
    "in Safari or Chrome, or point the phone's camera at the QR code below it. Then "
    "choose Take photo or choose files, and Send."
)

#: Said by F1 on the QR code, and its accessible name.
QR_HELP = (
    "A QR code holding the address above. Point your phone's camera at the screen and "
    "open the link it offers; with VoiceOver or TalkBack the camera says when it sees "
    "the code."
)


def qr_image(address, scale):
    """A wx.Image of *address* as a QR code, or None when segno is missing."""
    try:
        import segno
    except ImportError:
        return None
    data = io.BytesIO()
    segno.make(address, error="m").save(data, kind="png", scale=scale, border=4)
    data.seek(0)
    image = wx.Image(data, wx.BITMAP_TYPE_PNG)
    return image if image.IsOk() else None


class ReceiveDialog(wx.Dialog):
    def __init__(self, parent, receiver=None):
        super().__init__(parent, title="Receive from phone")
        self.scan = parent
        self.pending = []
        self.receiver = receiver or Receiver(
            Path(gettempdir()) / "quill-scan-phone",
            lambda paths: wx.CallAfter(self.arrived, paths),
            lambda reason: wx.CallAfter(self.closed_by_receiver, reason),
            check=check_picture,
        )
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(self, label=INTRO)
        intro.Wrap(dip_size(self, 380, 0)[0])
        root.Add(intro, 0, wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Address:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.address = wx.TextCtrl(self, style=wx.TE_READONLY, size=dip_size(self, 380, -1))
        self.address.SetHelpText(
            "The address to type into your phone's browser. The six digits at the end are a "
            "code that changes every time this window opens."
        )
        root.Add(self.address, 0, wx.EXPAND | wx.ALL, 8)
        # Filled in by start(), once the address (and its code) is known.
        self.qr = wx.StaticBitmap(self, name="QR code for the address")
        self.qr.SetHelpText(QR_HELP)
        self.qr.Hide()
        root.Add(self.qr, 0, wx.ALIGN_CENTER_HORIZONTAL | wx.ALL, 8)
        self.status = wx.StaticText(self, label="Nothing received yet.")
        root.Add(self.status, 0, wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        copy = wx.Button(self, label="&Copy address")
        copy.SetHelpText("Put the address on the clipboard, to send to your phone another way.")
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText(
            "Stop receiving. Your phone can no longer send until you open this again."
        )
        buttons.Add(copy, 0, wx.RIGHT, 6)
        buttons.Add(close, 0)
        root.Add(buttons, 0, wx.ALL, 8)
        self.SetSizerAndFit(root)
        apply_modal_ids(self, affirmative_id=wx.ID_CANCEL, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        copy.Bind(wx.EVT_BUTTON, lambda _e: self.copy_address())
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda _e: self.tick(), self.timer)
        self.Bind(wx.EVT_WINDOW_DESTROY, self.on_destroy)
        self.error = ""

    def start(self):
        """Start listening; False (and the reason in ``error``) when it cannot."""
        try:
            self.address.SetValue(self.receiver.start())
        except OSError as error:
            self.error = f"Receive from phone could not start: {error}"
            return False
        self.show_qr(self.address.GetValue())
        self.timer.Start(TICK)
        self.address.SetFocus()
        self.address.SelectAll()
        return True

    def show_qr(self, address):
        """Draw *address* as a QR code under it; without segno the address alone serves."""
        scale = max(4, round(5 * self.GetDPIScaleFactor()))
        image = qr_image(address, scale)
        if image is None:
            return
        self.qr.SetBitmap(wx.Bitmap(image))
        self.qr.Show()
        self.Fit()

    def copy_address(self):
        if wx.TheClipboard.Open():
            try:
                wx.TheClipboard.SetData(wx.TextDataObject(self.address.GetValue()))
            finally:
                wx.TheClipboard.Close()
            self.scan.say("Address copied.")

    def arrived(self, paths):
        if not self:
            return
        self.pending.extend(paths)
        count = self.receiver.received
        self.status.SetLabel(f"{count} page{'s' if count != 1 else ''} received.")
        self.add_waiting()

    def add_waiting(self):
        if not self.pending or self.scan.busy:
            return
        paths, self.pending = self.pending, []

        def tidy():
            for path in paths:
                path.unlink(missing_ok=True)

        self.scan.add_pictures(paths, "from your phone", tidy)

    def tick(self):
        self.add_waiting()
        if self.receiver.idle():
            self.receiver.stop()
            self.scan.say("Receive from phone closed after ten minutes with nothing sent.")
            self.EndModal(wx.ID_CANCEL)

    def closed_by_receiver(self, reason):
        if not self:
            return
        self.scan.say(reason)
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)

    def finish(self):
        """Stop listening and add anything still waiting. Safe to call twice."""
        self.timer.Stop()
        self.receiver.stop()
        if self.pending and not self.scan.busy:
            self.add_waiting()

    def on_destroy(self, event):
        if event.GetEventObject() is self:
            self.finish()
        event.Skip()


class ScanPhoneWifi:
    def phone_wifi_commands(self):
        return [("receive_phone", "Receive from phone over Wi-&Fi...", self.receive_from_phone)]

    def receive_from_phone(self):
        if should_enable_safe_mode(sys.argv[1:], os.environ):
            self.say("Receive from phone is off in Safe Mode.")
            return
        with ReceiveDialog(self) as dialog:
            if not dialog.start():
                self.say(dialog.error)
                return
            try:
                show_modal_dialog(dialog, "Receive from phone")
            finally:
                dialog.finish()
