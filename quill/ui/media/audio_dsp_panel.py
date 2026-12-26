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
(:func:`quill.ui.spoken_name.set_spoken_name`). Until 1.0.0 the names were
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
from quill.core.media.readouts import BALANCE_STEP, balance_text
from quill.core.media.sound_effects import WIDTH_RANGE, width_words
from quill.core.media.sound_memory import SoundSetup
from quill.ui.slider_keys import bind_up_means_more
from quill.ui.spoken_name import set_spoken_name
from quill.ui.time_slider_accessible import speak_time_value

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

    def __init__(
        self,
        parent: wx.Window,
        *,
        on_change: Callable[[DspSettings], None],
        on_restore: Callable[[], None] | None = None,
    ) -> None:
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
        #: N on this page: the bands set aside (flat) and back again.
        self._eq_off_gains: tuple[int, ...] | None = None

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
        if on_restore is not None:
            # No access key, for the reason Volume boost has none (GATE-14).
            restore = wx.Button(self, label="Restore Defaults")
            set_spoken_name(restore, "Restore Defaults")
            restore.SetHelpText(
                "Restore Defaults: every equalizer band back to 0 decibels, the "
                "preset to Flat, Volume boost, Normalize and Skip silence off, "
                "and every effect on the Effects page off, at once. Your volume, "
                "Balance and Mono stay as they are, and nothing remembered for a "
                "book or saved as a preset is changed. Ctrl+Alt+Shift+0 does the "
                "same from anywhere." + _BACK
            )
            restore.Bind(wx.EVT_BUTTON, lambda _e: on_restore())
            root.Add(restore, 0, wx.ALL, 6)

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

        # Balance reads as words ("20 percent left", "centre"), not -20: its
        # accessible value is the sentence. No access key: every letter of
        # "Balance" is taken here or on the menu bar (GATE-14, GATE-15).
        root.Add(wx.StaticText(self, label="Balance:"), 0, wx.ALL, 6)
        self._balance = wx.Slider(self, value=0, minValue=-100, maxValue=100)
        # The arrows move 1 percent (the scripts' fine step), Page Up and Down 10.
        self._balance.SetLineSize(1)
        self._balance.SetPageSize(BALANCE_STEP)
        speak_time_value(self._balance, "Balance", lambda: balance_text(self._balance.GetValue()))
        set_spoken_name(self._balance, "Balance")
        self._balance.SetHelpText(
            "Balance between the left and the right ear, from full left to full "
            "right: the arrows move it 1 percent and Page Up and Page Down 10. It "
            "reads as words, such as 20 percent "
            "left, or centre. The far side is turned down, never the near side up. "
            "Home is full left and End full right. On a mono recording it moves "
            "the one voice between the ears only with Mono on. "
            "Ctrl+Alt+Shift+Left and Right move it 10 percent from anywhere, "
            "Ctrl+Alt+Shift+Page Up and Page Down 1 percent, and "
            "Ctrl+Alt+Shift+Down centres it. Needs the libmpv engine." + _BACK
        )
        self._balance.Bind(wx.EVT_SLIDER, self._fire)
        bind_up_means_more(self._balance, home_is_lowest=True)  # Home left, End right
        root.Add(self._balance, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        self._mono = wx.CheckBox(self, label="Mono, both channels in each ear")
        self._mono.SetHelpText(
            "Mono: mixes the left and right channels into each ear, so nothing "
            "is lost when you listen with one ear or one earbud, or on a "
            "split-channel recording. Ctrl+Alt+Shift+M turns it on and off from "
            "anywhere. Needs the libmpv engine." + _BACK
        )
        self._mono.Bind(wx.EVT_CHECKBOX, self._fire)
        root.Add(self._mono, 0, wx.ALL, 6)

        # Stereo width, beside Mono (winamp.md part 4, item 10): from mono to
        # twice as wide, in words. No access key, for the reason Balance has none.
        root.Add(wx.StaticText(self, label="Stereo width:"), 0, wx.ALL, 6)
        low, high = WIDTH_RANGE
        self._width = wx.Slider(self, value=100, minValue=low, maxValue=high)
        self._width.SetLineSize(10)
        self._width.SetPageSize(50)
        speak_time_value(self._width, "Stereo width", lambda: width_words(self._width.GetValue()))
        set_spoken_name(self._width, "Stereo width")
        self._width.SetHelpText(
            "Stereo width: how far apart the left and the right sound, from mono "
            "(both ears alike) through as recorded to twice as wide. It reads as "
            "words, such as as recorded, or 150 percent. The arrows move it 10 "
            "percent and Page Up and Page Down 50; Home is mono and End the "
            "widest. Mono, above, puts everything in both ears whatever this "
            "says. Needs the libmpv engine." + _BACK
        )
        self._width.Bind(wx.EVT_SLIDER, self._fire)
        bind_up_means_more(self._width, home_is_lowest=True)
        root.Add(self._width, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        self.SetSizer(root)

    def settings(self) -> DspSettings:
        """The current DSP settings from the live controls."""
        gains = tuple(float(slider.GetValue()) for slider in self._band_sliders)
        return DspSettings(
            equalizer=Equalizer(gains=gains, name="custom"),
            boost_db=float(_BOOST_VALUES[max(0, self._boost.GetSelection())]),
            normalize=self._normalize.GetValue(),
            skip_silence=self._skip_silence.GetValue(),
            balance=int(self._balance.GetValue()),
            mono=self._mono.GetValue(),
        )

    def nudge_band(self, index: int, step: int) -> str:
        """Winamp's equalizer keys (1 to 0 raise, Q to P lower): move band
        *index* by *step* dB and return what to say, or "" past the end."""
        if not 0 <= index < len(self._band_sliders):
            return ""
        slider = self._band_sliders[index]
        value = max(slider.GetMin(), min(slider.GetMax(), slider.GetValue() + step))
        name = band_spoken_name(EQ_BANDS_HZ[index])
        if value == slider.GetValue():
            return f"{name} is at {_decibels(value)}, as far as it goes"
        slider.SetValue(value)
        self._eq_off_gains = None
        self._fire()
        return f"{name} {_decibels(value)}"

    # -- the keys this page adds (part 2) -------------------------------------

    def toggle_equalizer(self) -> str:
        """N: set the bands aside (flat), and N again puts them back."""
        if self._eq_off_gains is not None:
            for slider, gain in zip(self._band_sliders, self._eq_off_gains, strict=False):
                slider.SetValue(gain)
            self._eq_off_gains = None
            self._fire()
            return "Equalizer on"
        gains = tuple(int(slider.GetValue()) for slider in self._band_sliders)
        if not any(gains):
            return "The equalizer is flat already; choose a preset or move a band."
        self._eq_off_gains = gains
        for slider in self._band_sliders:
            slider.SetValue(0)
        self._fire()
        return "Equalizer off. N puts the bands back."

    def step_boost(self, step: int) -> str:
        """Backquote and Shift+Backquote: Volume boost up or down one setting."""
        index = max(0, self._boost.GetSelection())
        target = max(0, min(self._boost.GetCount() - 1, index + step))
        if target == index:
            return f"Volume boost {self._boost.GetString(index)}, as far as it goes"
        self._boost.SetSelection(target)
        self._fire()
        return f"Volume boost {self._boost.GetString(target)}"

    def summary(self) -> str:
        """Ctrl+Shift+E: the preset and every band, in words."""
        preset = self._preset.GetStringSelection() or "Custom"
        bands = ", ".join(
            f"{band_spoken_name(hz).removesuffix(' band')} {_decibels(slider.GetValue())}"
            for hz, slider in zip(EQ_BANDS_HZ, self._band_sliders, strict=False)
        )
        state = " (off)" if self._eq_off_gains is not None else ""
        boost = self._boost.GetStringSelection() or "Off"
        return (
            f"Equalizer{state}, preset {preset}: {bands}. Volume boost {boost}. "
            f"Balance {balance_text(self._balance.GetValue())}"
            f"{', mono' if self._mono.GetValue() else ''}."
        )

    def step_balance(self, step: int) -> str:
        value = max(-100, min(100, self._balance.GetValue() + step))
        self._balance.SetValue(value)
        self._fire()
        return f"Balance {balance_text(value)}"

    def centre_balance(self) -> str:
        self._balance.SetValue(0)
        self._fire()
        return "Balance centre"

    def toggle_mono(self) -> str:
        self._mono.SetValue(not self._mono.GetValue())
        self._fire()
        return "Mono on" if self._mono.GetValue() else "Mono off"

    def balance(self) -> int:
        return int(self._balance.GetValue())

    def mono(self) -> bool:
        return bool(self._mono.GetValue())

    def restore_balance(self, balance: int, mono: bool) -> None:
        """Put back the remembered balance and Mono, silently, and apply them."""
        self._balance.SetValue(max(-100, min(100, int(balance))))
        self._mono.SetValue(bool(mono))
        if balance or mono:
            self._fire()

    def width(self) -> int:
        """The stereo width, in percent (100 is as recorded)."""
        return int(self._width.GetValue())

    def setup(self) -> SoundSetup:
        """This page's part of the whole sound setup (the effects are the host's)."""
        index = max(0, self._preset.GetSelection())
        return SoundSetup(
            gains=tuple(float(slider.GetValue()) for slider in self._band_sliders),
            preset=_EQ_KEYS[index] if index < len(_EQ_KEYS) else "flat",
            boost_db=float(_BOOST_VALUES[max(0, self._boost.GetSelection())]),
            normalize=self._normalize.GetValue(),
            skip_silence=self._skip_silence.GetValue(),
        )

    def show_setup(self, setup: SoundSetup, width: int) -> None:
        """Show a remembered or saved setup, silently; the host applies it once.

        Balance and Mono are left as they are: they belong to the listener.
        """
        if setup.preset in _EQ_KEYS:
            self._preset.SetSelection(_EQ_KEYS.index(setup.preset))
        for slider, gain in zip(self._band_sliders, setup.gains, strict=False):
            slider.SetValue(int(round(gain)))
        self._eq_off_gains = None
        boost = int(round(setup.boost_db))
        self._boost.SetSelection(_BOOST_VALUES.index(boost) if boost in _BOOST_VALUES else 0)
        self._normalize.SetValue(setup.normalize)
        self._skip_silence.SetValue(setup.skip_silence)
        self._width.SetValue(max(WIDTH_RANGE[0], min(WIDTH_RANGE[1], int(width))))

    def focus_presets(self) -> None:
        """Winamp's S in the equalizer: the presets."""
        self._preset.SetFocus()

    def _on_preset(self, _event: wx.CommandEvent) -> None:
        self._eq_off_gains = None
        key = _EQ_KEYS[max(0, self._preset.GetSelection())]
        for slider, gain in zip(self._band_sliders, EQ_PRESETS[key], strict=False):
            slider.SetValue(int(gain))
        self._fire()

    def _fire(self, _event: wx.CommandEvent | None = None) -> None:
        self._on_change(self.settings())


def _decibels(value: int) -> str:
    """A gain in words: "plus 3 decibels", "minus 6 decibels", "0 decibels"."""
    if value == 0:
        return "0 decibels"
    way = "plus" if value > 0 else "minus"
    return f"{way} {abs(value)} decibel{'s' if abs(value) != 1 else ''}"


__all__ = ["AudioDspPanel", "band_label", "band_spoken_name"]
