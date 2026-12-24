"""The Audio / DSP page: equalizer, boost, normalize, skip-silence (PRD 7.4-7.6).

A self-contained ``wx.Panel`` so the media player frame stays under its size
budget and the same panel can be reused by the in-QUILL player later. It exposes
:meth:`settings` (the current :class:`~quill.core.media.DspSettings`) and calls
an injected ``on_change`` whenever the user adjusts anything, so the host can
compile filters via :func:`quill.core.media.build_audio_filters` and apply them.

Accessibility: each of the ten band sliders is a ``wx.Slider`` whose value
**is** the gain in dB (range -12..+12), so a screen reader speaks a meaningful
number, and moving one is silent otherwise: the reader says the new value
(GATE-13). Every control carries a spoken name of its own
(:func:`quill.ui.spoken_name.set_spoken_name`). Until 2.0.0 the names were
only window names, which Windows screen readers never read, so each slider
was named by whatever label Windows guessed for it (owner report,
2026-12-23). The band names are spoken in words, "31 hertz", "1 kilohertz",
rather than "Hz", which readers spell out.
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.core.media import EQ_BANDS_HZ, EQ_PRESETS, DspSettings, Equalizer
from quill.core.media.dsp import EQ_PRESET_ORDER
from quill.ui.slider_keys import bind_up_means_more
from quill.ui.spoken_name import set_spoken_name

_EQ_KEYS = tuple(key for key, _label in EQ_PRESET_ORDER)
_BOOST_VALUES = (0, 3, 6)

#: Said once more in every control's help: the way out of the Audio page.
_BACK = " Escape (or Ctrl+Alt+P) goes back to the Deck."


def band_label(hz: int) -> str:
    """The band as shown: ``31 Hz``, ``1 kHz``."""
    return f"{hz} Hz" if hz < 1000 else f"{hz // 1000} kHz"


def band_spoken_name(hz: int) -> str:
    """The band as spoken: ``31 hertz band``, ``1 kilohertz band``."""
    return f"{hz} hertz band" if hz < 1000 else f"{hz // 1000} kilohertz band"


class AudioDspPanel(wx.Panel):
    """Equalizer + effects controls, reporting changes through ``on_change``."""

    def __init__(self, parent: wx.Window, *, on_change: Callable[[DspSettings], None]) -> None:
        super().__init__(parent)
        self.SetName("Audio")
        self._on_change = on_change

        root = wx.BoxSizer(wx.VERTICAL)

        # Q, not E: Alt+E shows and hides the Playlist and Alt+G comes here, as in
        # Winamp (player.md 5); Alt+S is the Sound menu and Alt+L the Book Library,
        # so Normalize moves to Z and Skip silence, every letter of it taken,
        # keeps none (GATE-14: none rather than a duplicate).
        root.Add(wx.StaticText(self, label="E&qualizer preset:"), 0, wx.ALL, 6)
        self._preset = wx.Choice(self, choices=[label for _key, label in EQ_PRESET_ORDER])
        self._preset.SetSelection(0)
        set_spoken_name(self._preset, "Equalizer preset")
        self._preset.SetHelpText(
            "A ready-made shape for the ten band sliders below, in groups: "
            "Flat; bass (subtle, boost, deep, sub-bass, cut); mids and voice; "
            "treble (subtle, boost, de-ess, smooth highs); speech (spoken word, "
            "audiobook, podcast, voice clarity, dialogue, loudness at low "
            "volume); hearing (high-frequency lift); where you listen (small "
            "speakers, laptop, earbuds, headphones, car, large room); music "
            "by kind; and late night. Choosing one sets the sliders; move any "
            "slider afterwards to fine-tune. Flat changes nothing." + _BACK
        )
        self._preset.Bind(wx.EVT_CHOICE, self._on_preset)
        root.Add(self._preset, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        # Ten band sliders; the slider value is the gain in dB.
        bands = wx.FlexGridSizer(rows=len(EQ_BANDS_HZ), cols=2, vgap=2, hgap=8)
        bands.AddGrowableCol(1, 1)
        self._band_sliders: list[wx.Slider] = []
        for hz in EQ_BANDS_HZ:
            label = band_label(hz)
            bands.Add(wx.StaticText(self, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            slider = wx.Slider(self, value=0, minValue=-12, maxValue=12, style=wx.SL_HORIZONTAL)
            set_spoken_name(slider, band_spoken_name(hz))
            slider.SetHelpText(
                f"The {label} band: how much to raise or cut it, in decibels, "
                "from -12 to +12; its value is the gain. Zero leaves the band "
                "unchanged. Up raises it and Down lowers it, and it takes "
                "effect as you move it; audio effects need the libmpv "
                "engine." + _BACK
            )
            slider.Bind(wx.EVT_SLIDER, self._fire)
            bind_up_means_more(slider)  # Up is more gain, family rule (2026-09-28)
            bands.Add(slider, 1, wx.EXPAND)
            self._band_sliders.append(slider)
        root.Add(bands, 0, wx.EXPAND | wx.ALL, 6)

        # No access key: QUILL Player's Bookmarks menu has Alt+B, a menu wins over
        # a control (GATE-15), and every other letter here is taken (GATE-14).
        root.Add(wx.StaticText(self, label="Volume boost:"), 0, wx.ALL, 6)
        self._boost = wx.Choice(self, choices=["Off", "+3 dB", "+6 dB"])
        self._boost.SetSelection(0)
        set_spoken_name(self._boost, "Volume boost")
        self._boost.SetHelpText(
            "Extra gain on top of the volume control, for a quiet recording: "
            "Off, +3 dB, or +6 dB. Off is the default. Like the equalizer, "
            "it needs the libmpv engine." + _BACK
        )
        self._boost.Bind(wx.EVT_CHOICE, self._fire)
        root.Add(self._boost, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        self._normalize = wx.CheckBox(self, label="Normali&ze loudness")
        self._normalize.SetHelpText(
            "Normalize loudness: evens out quiet and loud passages, so a "
            "recording that drifts does not need the volume keys. Needs the "
            "libmpv engine." + _BACK
        )
        self._skip_silence = wx.CheckBox(self, label="Skip silence")
        self._skip_silence.SetHelpText(
            "Skip silence: plays straight through pauses longer than a second, "
            "which shortens a slow reader's book. Needs the libmpv engine." + _BACK
        )
        for check in (self._normalize, self._skip_silence):
            check.Bind(wx.EVT_CHECKBOX, self._fire)
            root.Add(check, 0, wx.ALL, 6)

        self.SetSizer(root)

    def settings(self) -> DspSettings:
        """The current DSP settings from the live controls."""
        gains = tuple(float(slider.GetValue()) for slider in self._band_sliders)
        return DspSettings(
            equalizer=Equalizer(gains=gains, name="custom"),
            boost_db=float(_BOOST_VALUES[max(0, self._boost.GetSelection())]),
            normalize=self._normalize.GetValue(),
            skip_silence=self._skip_silence.GetValue(),
        )

    def nudge_band(self, index: int, step: int) -> str:
        """Winamp's equalizer keys (1 to 0 raise, Q to P lower): move band
        *index* by *step* dB and return what to say, or "" past the end."""
        if not 0 <= index < len(self._band_sliders):
            return ""
        slider = self._band_sliders[index]
        value = max(slider.GetMin(), min(slider.GetMax(), slider.GetValue() + step))
        label = band_label(EQ_BANDS_HZ[index])
        if value == slider.GetValue():
            return f"{label} is at {value:+d} dB, as far as it goes"
        slider.SetValue(value)
        self._fire()
        return f"{label} {value:+d} dB"

    def focus_presets(self) -> None:
        """Winamp's S in the equalizer: the presets."""
        self._preset.SetFocus()

    def _on_preset(self, _event: wx.CommandEvent) -> None:
        key = _EQ_KEYS[max(0, self._preset.GetSelection())]
        for slider, gain in zip(self._band_sliders, EQ_PRESETS[key], strict=False):
            slider.SetValue(int(gain))
        self._fire()

    def _fire(self, _event: wx.CommandEvent | None = None) -> None:
        self._on_change(self.settings())


__all__ = ["AudioDspPanel", "band_label", "band_spoken_name"]
