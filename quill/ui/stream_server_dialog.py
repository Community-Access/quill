"""One more server for a live show: add or edit it (Studio and Capture, 2026-12-10).

Opened from the Go Live window's Other servers list. A server has a name said
aloud ("Backup server"), its own address and password, and either the show's
sound quality or its own -- a low-bit-rate copy for a phone audience beside a
high-quality main stream is the usual reason to have two. The password goes to
Windows Credential Manager when the show starts, never to a settings file.
"""

from __future__ import annotations

import wx

from quill.core.streaming import (
    BITRATES,
    FORMATS,
    QUALITY_PRESETS,
    SAME_QUALITY,
    SAMPLE_RATES,
    StreamDestination,
)
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name
from quill.ui.spin_value import spin_value

# a11y: needs manual verification -- screen-reader/braille announcements,
# keyboard focus order, high contrast, and layout at increased Windows scaling.

#: The quality choices: "same as the show", then the show's own presets.
QUALITY_KEYS: tuple[str, ...] = (SAME_QUALITY, *QUALITY_PRESETS)
QUALITY_LABELS: tuple[str, ...] = (
    "Same as the show",
    *(label for label, *_rest in QUALITY_PRESETS.values()),
)


class StreamServerDialog(wx.Dialog):
    """Add or edit one extra server; :meth:`build` returns it, :attr:`password` its password."""

    def __init__(
        self,
        parent: wx.Window | None,
        destination: StreamDestination,
        password: str,
        *,
        adding: bool,
    ) -> None:
        super().__init__(parent, title="Add a server" if adding else "Edit a server")
        grid = wx.FlexGridSizer(cols=2, hgap=8, vgap=6)
        grid.AddGrowableCol(1)

        def field(text: str, make, help_text: str):
            # The label is created first, then its control (A11Y-Z-ORDER), so a
            # screen reader meets them in that order.
            grid.Add(wx.StaticText(self, label=text), 0, wx.ALIGN_CENTER_VERTICAL)
            control = make()
            set_accessible_name(control, text.replace("&", ""))
            control.SetHelpText(help_text)
            grid.Add(control, 1, wx.EXPAND)
            return control

        self.label = field(
            "&Name said aloud",
            lambda: wx.TextCtrl(self, value=destination.label),
            "A short name for this server, such as Backup or Phone stream. Status and "
            "problems start with it. Empty uses the address.",
        )
        self.kind = field(
            "Server t&ype",
            lambda: wx.Choice(self, choices=["Icecast", "SHOUTcast"]),
            "Which kind of server this host runs.",
        )
        self.kind.SetSelection(0 if destination.kind == "icecast" else 1)
        self.host = field(
            "Server &address",
            lambda: wx.TextCtrl(self, value=destination.host),
            "The server's address, without http.",
        )
        self.port = field(
            "&Port",
            lambda: wx.SpinCtrl(self, min=1, max=65535, initial=destination.port),
            "The server's port, such as 8000, or 8443 for a secure one.",
        )
        self.mount = field(
            "&Mount (Icecast)",
            lambda: wx.TextCtrl(self, value=destination.mount),
            "Icecast only: the mount point, starting with a slash. It must differ from "
            "every other server's mount on the same address and port.",
        )
        self.stream_id = field(
            "S&tream number (SHOUTcast)",
            lambda: wx.SpinCtrl(self, min=1, max=99, initial=destination.stream_id),
            "SHOUTcast only: usually 1.",
        )
        self.user = field(
            "&User name (Icecast)",
            lambda: wx.TextCtrl(self, value=destination.user),
            "Icecast only: usually source.",
        )
        self.password_field = field(
            "Pass&word",
            lambda: wx.TextCtrl(self, value=password, style=wx.TE_PASSWORD),
            "This server's own source password. It is kept in Windows Credential Manager "
            "when the show starts, never in a settings file.",
        )
        self.secure = wx.CheckBox(self, label="Use a &secure connection")
        self.secure.SetValue(destination.secure)
        self.secure.SetHelpText("Only if this server offers TLS, usually on its own port.")
        grid.AddSpacer(1)
        grid.Add(self.secure)
        self.quality = field(
            "Sound &quality",
            lambda: wx.Choice(self, choices=list(QUALITY_LABELS)),
            "Same as the show sends this server what every server gets. A preset or Custom "
            "gives it its own, such as a smaller stream for listeners on phones.",
        )
        self.quality.SetSelection(
            QUALITY_KEYS.index(destination.quality) if destination.quality in QUALITY_KEYS else 0
        )
        self.format = field(
            "&Format",
            lambda: wx.Choice(self, choices=[v[0] for v in FORMATS.values()]),
            "Custom only. SHOUTcast takes MP3 or AAC.",
        )
        self.format.SetSelection(list(FORMATS).index(destination.format))
        self.bitrate = field(
            "&Bit rate, kilobits a second",
            lambda: wx.Choice(self, choices=[str(b) for b in BITRATES]),
            "Custom only.",
        )
        self.bitrate.SetSelection(
            BITRATES.index(destination.bitrate) if destination.bitrate in BITRATES else 6
        )
        self.channels = field(
            "&Channels",
            lambda: wx.Choice(self, choices=["Stereo", "Mono"]),
            "Custom only. Mono suits a single voice.",
        )
        self.channels.SetSelection(0 if destination.channels == 2 else 1)
        self.rate = field(
            "Sample &rate, hertz",
            lambda: wx.Choice(self, choices=[str(r) for r in SAMPLE_RATES]),
            "Custom only. Opus always uses 48000.",
        )
        self.rate.SetSelection(
            SAMPLE_RATES.index(destination.sample_rate)
            if destination.sample_rate in SAMPLE_RATES
            else 2
        )
        self.on = wx.CheckBox(self, label="Send the show to this server (&on)")
        self.on.SetValue(destination.on)
        self.on.SetHelpText(
            "Off keeps the server in the list without sending to it, for the shows that "
            "do not need it."
        )
        grid.AddSpacer(1)
        grid.Add(self.on)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(grid, 1, wx.EXPAND | wx.ALL, 10)
        layout.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 10)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Add" if adding else "Save",
            cancel_id=wx.ID_CANCEL,
        )
        ok = self.FindWindow(wx.ID_OK)
        if ok is not None:
            ok.SetHelpText("Keep this server in the list. Check the show again before going live.")
        cancel = self.FindWindow(wx.ID_CANCEL)
        if cancel is not None:
            cancel.SetHelpText("Close without changing the list.")
        self.SetSizerAndFit(layout)
        self.quality.Bind(wx.EVT_CHOICE, lambda _e: self._quality_changed())
        self._quality_changed()
        (self.label if adding else self.host).SetFocus()

    def _quality_changed(self) -> None:
        custom = QUALITY_KEYS[max(0, self.quality.GetSelection())] == "custom"
        for control in (self.format, self.bitrate, self.channels, self.rate):
            control.Enable(custom)

    @property
    def password(self) -> str:
        return self.password_field.GetValue()

    def build(self) -> StreamDestination:
        quality = QUALITY_KEYS[max(0, self.quality.GetSelection())]
        format_key = list(FORMATS)[max(0, self.format.GetSelection())]
        bitrate = BITRATES[max(0, self.bitrate.GetSelection())]
        channels = 2 if self.channels.GetSelection() == 0 else 1
        rate = SAMPLE_RATES[max(0, self.rate.GetSelection())]
        if quality in QUALITY_PRESETS and quality != "custom":
            _label, format_key, bitrate, channels, rate = QUALITY_PRESETS[quality]
        return StreamDestination(
            label=self.label.GetValue().strip(),
            on=self.on.GetValue(),
            kind="icecast" if self.kind.GetSelection() == 0 else "shoutcast",
            host=self.host.GetValue().strip(),
            port=spin_value(self.port),
            mount=self.mount.GetValue().strip() or "/live",
            stream_id=spin_value(self.stream_id),
            user=self.user.GetValue().strip() or "source",
            secure=self.secure.GetValue(),
            quality=quality,
            format=format_key,  # type: ignore[arg-type]
            bitrate=bitrate,
            channels=channels,
            sample_rate=rate,
        )
