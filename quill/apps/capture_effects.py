"""Effects for one source in QUILL Capture (Mix and Rehearse, Effects…).

Two groups, said plainly because they behave differently
(quill.core.capture_source_effects):

* **Heard while rehearsing and recording** -- compression, the gate, bass cut
  and the limiter. Rehearse the Mix plays them as you change them.
* **Applied when the recording is saved** -- equalization, the de-esser, noise
  reduction, hum removal and loudness. They are not heard while rehearsing;
  loudness in particular measures the whole take.

Each group is a real group box (``wx.StaticBoxSizer``) and its controls are
children of the box, not of the dialog. That is what makes JAWS and NVDA say
the group's name as Tab moves into it ("Heard while rehearsing and recording,
grouping, Compression, combo box"). Until 2026-12-14 the two names were plain
text above the controls, which a reader never says on Tab, so nothing told a
listener which half of the window a control was in -- and the halves behave
differently.

Every caption is built just before its control, inside the same box, which is
what names a control for a Windows screen reader, and every name carries its
unit. The access keys are unique in the window; OK and Cancel carry none
(GATE-14).
"""

from __future__ import annotations

import wx

from quill.core.capture_source_effects import (
    COMPRESSION_CHOICES,
    EQ_CHOICES,
    LOUDNESS_CHOICES,
    SourceEffects,
)
from quill.core.mic_processing import FIELD_BY_KEY
from quill.ui.app_context_help import ensure_help_provider
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.spin_value import spin_value
from quill.ui.spoken_name import set_spoken_name

__all__ = ["EffectsDialog", "effects_title"]

#: The Compression choice: Off, the presets, then Custom, always all of them, so
#: the list never changes under a reader while it is being arrowed.
_KEYS_AND_NAMES = (*COMPRESSION_CHOICES, ("custom", "Custom"))
_KEYS = [key for key, _name in _KEYS_AND_NAMES]


def effects_title(label: str) -> str:
    return f"Effects for {label}"


class EffectsDialog(wx.Dialog):
    """Choose one source's effects. Cancel leaves them exactly as they were."""

    def __init__(self, parent: wx.Window | None, label: str, effects: SourceEffects) -> None:
        ensure_help_provider()
        super().__init__(parent, title=effects_title(label))
        self.SetHelpText(
            f"Effects for {label} alone, before it is mixed with the other sources and "
            "before its own track file. Compression, gate, bass cut and limiter are heard "
            "while you rehearse and are recorded as they sound. Equalization, de-esser, "
            "noise reduction, hum removal and loudness are applied when the recording "
            "is saved, and are not heard while rehearsing."
        )
        self._effects = effects
        # Your own threshold and ratio, kept while you arrow through the presets
        # so choosing Custom again brings them back.
        self._custom = (effects.threshold_db, effects.ratio)
        #: The two group boxes, in order: heard live, then applied on save.
        self.groups: list[wx.StaticBox] = []
        self._layout = wx.BoxSizer(wx.VERTICAL)
        self._group("Heard while rehearsing and recording")
        self.compression = self._choice(
            "&Compression",
            [name for _key, name in _KEYS_AND_NAMES],
            "Evens out loud and quiet moments. Gentle, Voice and Strong are ready-made; "
            "the threshold and ratio below show what each does, and changing either "
            "makes your own setting.",
        )
        self.threshold = self._number(
            "Compression &threshold, decibels",
            "threshold_db",
            effects.threshold_db,
            "Sound louder than this is turned down, from -60 to 0 decibels. Lower means "
            "more of the sound is compressed.",
        )
        self.ratio = self._number(
            "Compression &ratio, to 1",
            "ratio",
            effects.ratio,
            "How hard sound over the threshold is turned down, from 1 to 20. At 3, "
            "every 3 decibels over becomes 1.",
        )
        self.gate = self._switch(
            "&Gate: turn the sound down between phrases",
            effects.gate,
            "Turns the sound down, never off, when it falls quiet, so room noise and "
            "breaths between phrases are softer.",
        )
        self.bass_cut = self._switch(
            "&Bass cut: take out rumble below 80 hertz",
            effects.bass_cut,
            "Takes out rumble, desk thumps and air-conditioning hum without touching a voice.",
        )
        self.limiter = self._switch(
            "&Limiter: keep peaks below -1 decibel",
            effects.limiter,
            "A ceiling the sound never crosses, so a sudden loud moment does not distort.",
        )
        self._group("Applied when the recording is saved, not heard while rehearsing")
        self.eq = self._choice(
            "&Equalization",
            [name for _key, name in EQ_CHOICES],
            "Shapes the tone. Voice clarity lifts speech and lowers boom; Podcast voice "
            "is a fuller speech curve; Warmth adds low end; Brightness adds treble. "
            "Applied when the recording is saved.",
        )
        self.eq.SetSelection([key for key, _name in EQ_CHOICES].index(effects.eq))
        self.deesser = self._switch(
            "&De-esser: soften harsh s sounds",
            effects.deesser,
            "Softens sharp s and sh sounds in speech. Applied when the recording is saved.",
        )
        self.noise = self._switch(
            "&Noise reduction: steady hiss and fan noise",
            effects.noise_reduction,
            "Lowers steady background hiss and fan noise. Applied when the recording is saved.",
        )
        self.hum = self._switch(
            "Remove &hum: 50 and 60 hertz mains hum",
            effects.remove_hum,
            "Takes out electrical hum from the mains and its first harmonic. Applied when "
            "the recording is saved.",
        )
        self.loudness = self._choice(
            "Lo&udness",
            [name for _key, name in LOUDNESS_CHOICES],
            "Evens this source out to a loudness target when the recording is saved: "
            "-16 LUFS for podcasts, -14 for streaming, -20 for audiobooks, -23 for "
            "broadcast. Its level still sets its balance against the other sources. "
            "Not heard while rehearsing, because loudness is measured over the whole take.",
        )
        self.loudness.SetSelection([key for key, _name in LOUDNESS_CHOICES].index(effects.loudness))
        buttons = wx.StdDialogButtonSizer()
        ok = wx.Button(self, wx.ID_OK)
        ok.SetHelpText("Keep these effects.")
        cancel = wx.Button(self, wx.ID_CANCEL)
        cancel.SetHelpText("Leave the effects as they were.")
        buttons.AddButton(ok)
        buttons.AddButton(cancel)
        buttons.Realize()
        self._layout.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self._show_compression()
        self.compression.Bind(wx.EVT_CHOICE, self._compression_chosen)
        for spin in (self.threshold, self.ratio):
            spin.Bind(wx.EVT_SPINCTRLDOUBLE, lambda _e: self._show_compression(typed=True))
        self.SetSizerAndFit(self._layout)
        self.compression.SetFocus()

    # -- building -----------------------------------------------------------------

    def _group(self, text: str) -> None:
        """Start a group box; the controls built after this live inside it.

        The controls are parented to the box itself (wx 3.1+), so on Windows
        they are child windows of the group box and a screen reader names the
        group as focus enters it. A heading above sibling controls is not
        enough: it is never read on Tab.
        """
        sizer = wx.StaticBoxSizer(wx.VERTICAL, self, text)
        self.groups.append(sizer.GetStaticBox())
        self._layout.Add(sizer, 0, wx.EXPAND | wx.ALL, 8)
        self._box, self._in_box = sizer.GetStaticBox(), sizer

    def _caption(self, text: str) -> None:
        # Built immediately before its control: that is the control's spoken name.
        self._in_box.Add(wx.StaticText(self._box, label=text), 0, wx.LEFT | wx.TOP, 8)

    def _choice(self, text: str, choices: list[str], help_text: str) -> wx.Choice:
        self._caption(text)
        choice = wx.Choice(self._box, choices=choices)
        set_spoken_name(choice, text)
        choice.SetHelpText(help_text)
        choice.SetSelection(0)
        self._in_box.Add(choice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        return choice

    def _number(self, text: str, key: str, value: float, help_text: str) -> wx.SpinCtrlDouble:
        spec = FIELD_BY_KEY[key]
        self._caption(text)
        spin = wx.SpinCtrlDouble(
            self._box, min=spec.low, max=spec.high, initial=value, inc=spec.step
        )
        spin.SetDigits(1)
        set_spoken_name(spin, text)
        spin.SetHelpText(help_text)
        self._in_box.Add(spin, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        return spin

    def _switch(self, text: str, value: bool, help_text: str) -> wx.CheckBox:
        box = wx.CheckBox(self._box, label=text)
        box.SetValue(value)
        box.SetHelpText(help_text)
        self._in_box.Add(box, 0, wx.LEFT | wx.TOP, 8)
        return box

    # -- compression --------------------------------------------------------------

    def _show_compression(self, *, typed: bool = False) -> None:
        """Choice, threshold and ratio agree; typed numbers make a custom setting."""
        if typed:
            effects = self.value()
            if effects.compressor:
                effects = SourceEffects(
                    compressor=True, threshold_db=effects.threshold_db, ratio=effects.ratio
                )
                if effects.compression == "custom":
                    self._custom = (effects.threshold_db, effects.ratio)
        else:
            effects = self._effects
        self.compression.SetSelection(_KEYS.index(effects.compression))
        self.threshold.Enable(effects.compressor)
        self.ratio.Enable(effects.compressor)

    def _compression_chosen(self, _event: wx.CommandEvent | None = None) -> None:
        index = self.compression.GetSelection()
        if not 0 <= index < len(_KEYS):
            return
        key = _KEYS[index]
        on = key != "off"
        if key == "custom":
            threshold, ratio = self._custom
        else:
            preset = SourceEffects().with_compression(key)
            threshold, ratio = preset.threshold_db, preset.ratio
        if on:
            self.threshold.SetValue(threshold)
            self.ratio.SetValue(ratio)
        self.threshold.Enable(on)
        self.ratio.Enable(on)

    # -- result -------------------------------------------------------------------

    def value(self) -> SourceEffects:
        """The effects as the window shows them now."""
        index = self.compression.GetSelection()
        compressor = 0 <= index < len(_KEYS) and _KEYS[index] != "off"
        return SourceEffects(
            compressor=compressor,
            threshold_db=float(spin_value(self.threshold)),
            ratio=float(spin_value(self.ratio)),
            gate=self.gate.GetValue(),
            bass_cut=self.bass_cut.GetValue(),
            limiter=self.limiter.GetValue(),
            eq=EQ_CHOICES[max(0, self.eq.GetSelection())][0],
            loudness=LOUDNESS_CHOICES[max(0, self.loudness.GetSelection())][0],
            deesser=self.deesser.GetValue(),
            noise_reduction=self.noise.GetValue(),
            remove_hum=self.hum.GetValue(),
        )
