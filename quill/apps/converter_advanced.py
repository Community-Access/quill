"""View > Advanced Options: the encoder settings, in the main window.

Until 2026-09-27 these lived behind an **Advanced...** button that opened the
Audio Studio's whole Convert Audio dialog -- a second window with its own
queue, its own format list and its own Convert button, which ran a different
conversion from the one the main window was set up for. Two places to set up
one job is one too many to keep in your head, and a checkbox inside a dialog
that reveals more of that dialog is a thing you have to discover by tabbing.

So the settings moved into the main window, hidden until **View > Advanced
Options** (Ctrl+Alt+V) is checked -- the Windows way to show more of a window
-- and they shape the same Convert as everything else on the page. Each
starts on its neutral choice ("use the preset"), so showing them changes
nothing until you change one; the choices are remembered with the rest.

The choice tables are the ones the Convert Audio dialog already uses
(:mod:`quill.ui.audio_studio.convert_audio_dialog`), so both surfaces offer
the same values in the same words.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.audio import exact_optilab as exact_optilab_component
from quill.core.audio.convert import Channels, ConversionSpec, OnExisting
from quill.core.audio.exact_optilab import ExactOptilab
from quill.ui.accessible_names import set_accessible_name
from quill.ui.audio_studio.convert_audio_dialog import (
    _BITRATE_CHOICES,
    _CHANNEL_CHOICES,
    _CONFLICT_CHOICES,
    _DEPTH_CHOICES,
    _EXACT_OPTILAB_CHOICES,
    _RATE_CHOICES,
    apply_advanced,
    parse_depth_choice,
)

#: (settings field, label, table, F1 sentence), in the order they appear.
_ROWS: tuple[tuple[str, str, tuple[tuple[Any, str], ...], str], ...] = (
    (
        "adv_bitrate",
        "Bit rate (si&ze and quality):",
        _BITRATE_CHOICES,
        "For compressed audio, a higher bit rate generally sounds better but "
        "makes a larger file. Auto uses the preset or format default. The encoder "
        "may adjust a rate its format, sample rate or channels cannot support. "
        "Lossless and fixed-rate formats ignore this setting.",
    ),
    (
        "adv_rate",
        "Sa&mple rate:",
        _RATE_CHOICES,
        "Samples per second. 44.1 kHz is common for music and 48 kHz for video; "
        "lower rates remove high frequencies and can suit low-bit-rate speech, "
        "but do not necessarily reduce file size at the same bit rate. Auto uses "
        "the preset or source rate. Formats with limited rates use the nearest "
        "supported rate. Higher rates cannot restore missing detail.",
    ),
    (
        "adv_channels",
        "Cha&nnels:",
        _CHANNEL_CHOICES,
        "Mono combines channels and is useful for speech; stereo keeps left and "
        "right. Mono can reduce lossless file size, but does not necessarily "
        "reduce the size of fixed-bit-rate compressed audio.",
    ),
    (
        "adv_depth",
        "Bit depth:",
        _DEPTH_CHOICES,
        "The default may reduce the source depth. 16-bit is widely compatible "
        "and smaller. Match source PCM uses the first audio track, only with "
        "supported PCM inputs and WAV, Wave64, CAF, AIFF or AU output; otherwise "
        "the file fails with an explanation. Join needs an explicit depth instead. "
        "Processing can still change sample values. "
        "24-bit is useful for editing and lossless delivery. For "
        "WAV, Wave64, CAF, AIFF and AU, 32-bit integer suits integer workflows; "
        "32-bit float keeps processing headroom, while 64-bit float is for "
        "specialist workflows and makes larger files. Check that the receiving "
        "app supports the chosen float format. The legacy 32-bit option uses float for WAV, "
        "Wave64 and CAF, integer for AIFF and AU, and 24-bit for FLAC and MKA. "
        "Other formats ignore PCM choices. More bits do not restore lost detail.",
    ),
    (
        "on_existing",
        "If a file already e&xists:",
        _CONFLICT_CHOICES,
        "What to do when a converted file would have the name of one already in "
        "the output folder: number the new one (the default, which never "
        "destroys anything), skip it, or replace it.",
    ),
    (
        "adv_polish",
        # No access key (GATE-14): every letter of its name is taken, and I went
        # to the AI menu (A&I), which outranks an option hidden by default.
        "Broadcast polish:",
        _EXACT_OPTILAB_CHOICES,
        "Runs each converted file through the OptiLab Core processing engine: "
        "Podcast Leveler for speech, Stream Polish for music, Smooth Limiter for "
        "peaks. Off by default; unavailable when this build does not include it.",
    ),
)


def build(host: Any, panel: wx.Window) -> wx.BoxSizer:
    """Create the hidden Advanced section on *panel*; controls land on *host*."""
    box = wx.BoxSizer(wx.VERTICAL)
    host._advanced_choices = {}
    settings = host._settings
    for field_name, label, table, help_text in _ROWS:
        box.Add(wx.StaticText(panel, label=label), 0, wx.LEFT | wx.TOP, 8)
        ctrl = wx.Choice(panel, choices=[text for _value, text in table])
        values = [str(value) for value, _text in table]
        saved = str(getattr(settings, field_name, ""))
        ctrl.SetSelection(values.index(saved) if saved in values else 0)
        set_accessible_name(ctrl, label)
        ctrl.SetHelpText(help_text)
        ctrl.Bind(wx.EVT_CHOICE, host._on_choice_changed)
        box.Add(ctrl, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        host._advanced_choices[field_name] = (ctrl, table)
    if not exact_optilab_component.available():
        host._advanced_choices["adv_polish"][0].Enable(False)
    host._recurse = wx.CheckBox(panel, label="Look in subfolders too")
    host._recurse.SetValue(bool(settings.recurse))
    set_accessible_name(host._recurse, "Look in subfolders too")
    host._recurse.SetHelpText(
        "When a folder is in the queue, convert the files in its subfolders as "
        "well, and rebuild the same folder layout in the output folder. On by "
        "default."
    )
    host._recurse.Bind(wx.EVT_CHECKBOX, host._on_choice_changed)
    box.Add(host._recurse, 0, wx.ALL, 8)
    return box


def value(host: Any, field_name: str) -> Any:
    """The value behind one Advanced choice (index 0 is the neutral choice)."""
    ctrl, table = host._advanced_choices[field_name]
    return table[max(0, ctrl.GetSelection())][0]


def remember(host: Any) -> None:
    """Copy the Advanced choices onto the host's settings (as plain strings)."""
    for field_name in host._advanced_choices:
        setattr(host._settings, field_name, str(value(host, field_name)))
    host._settings.recurse = bool(host._recurse.GetValue())


def apply(host: Any, spec: ConversionSpec) -> ConversionSpec:
    """Layer the Advanced choices onto *spec*; neutral choices change nothing."""
    bitrate, rate = value(host, "adv_bitrate"), value(host, "adv_rate")
    channels, depth = value(host, "adv_channels"), value(host, "adv_depth")
    depth_bits, pcm_encoding = parse_depth_choice(depth)
    polish = value(host, "adv_polish")
    return apply_advanced(
        spec,
        bitrate_kbps=int(bitrate) if bitrate else None,
        sample_rate=int(rate) if rate else None,
        channels=channels if channels is not Channels.KEEP else None,
        bit_depth=depth_bits,
        pcm_encoding=pcm_encoding,
        exact_optilab=ExactOptilab(mode=polish) if polish else None,
    )


def on_existing(host: Any) -> OnExisting:
    return OnExisting(value(host, "on_existing"))


def show(host: Any, visible: bool) -> None:
    """Show or hide the section; showing moves focus to its first choice."""
    host._main_sizer.Show(host._advanced_box, visible, recursive=True)
    host._main_panel.Layout()
    host._settings.show_advanced = bool(visible)
    if visible:
        host._advanced_choices["adv_bitrate"][0].SetFocus()


def reveal_for_navigation(host: Any) -> None:
    """Reveal advanced controls without changing the saved visibility preference."""
    host._main_sizer.Show(host._advanced_box, True, recursive=True)
    host._main_panel.Layout()
