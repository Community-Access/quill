"""The Microphone sound window: gain, high-pass, gate, compressor, limiter (drop.md G1).

Shared by the family. One standard control per setting, built from
:data:`quill.core.mic_processing.FIELDS`, so a screen reader reads every name
and value by itself and nothing here has to be announced: a check box for each
part of the chain, a spin box for each number, each in its part's order. A
number belongs to a part that is off is greyed until the part is switched on.

Changes are **live**: every change is handed to ``on_change`` at once, so a
microphone that is already recording or on air is heard with it straight
away. Cancel (or Escape) hands back the settings the window opened with; OK
keeps the new ones, and saving them is the caller's job.
"""

from __future__ import annotations

from collections.abc import Callable

import wx

from quill.core.mic_processing import FIELDS, Field, MicProcessing
from quill.ui.app_context_help import ensure_help_provider
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip
from quill.ui.spin_value import spin_value
from quill.ui.spoken_name import set_spoken_name

__all__ = ["MicSoundDialog"]

#: Each setting's help, at the construction site (GATE-<APP>-HELP reads these).
_HELP = {
    "gain_db": "Turns the microphone up or down before anything else, in decibels.",
    "high_pass": "Takes out rumble, desk thumps and hum below 80 hertz. A voice is not touched.",
    "gate": "Turns the sound down, never off, when you are not speaking, so breaths "
    "and room noise between phrases are quieter.",
    "gate_threshold_db": "Sound quieter than this counts as not speaking.",
    "gate_reduction_db": "How far the gate turns the sound down between phrases.",
    "gate_release_ms": "How slowly the gate turns down after you stop speaking.",
    "compressor": "Evens out loud and quiet speech, so listeners need not keep adjusting.",
    "threshold_db": "Speech louder than this is turned down by the ratio.",
    "ratio": "How strongly speech above the threshold is evened out. 3 to 1 is gentle.",
    "attack_ms": "How quickly the compressor reacts to a louder word.",
    "release_ms": "How quickly the compressor lets go after a louder word.",
    "makeup_db": "Turns everything back up after compressing.",
    "limiter": "A ceiling the microphone never crosses, so a shout or a cough cannot "
    "distort. It adds no delay.",
    "ceiling_db": "The loudest the microphone can ever be, in decibels below full scale.",
}

#: Access keys: unique in this window; OK and Cancel carry none (GATE-14).
_KEYS = {
    "gain_db": "G&ain",
    "high_pass": "&Take out rumble below 80 hertz",
    "gate": "&Gate: turn the sound down between phrases",
    "compressor": "&Compressor",
    "limiter": "&Limiter",
}

_UNITS = {"db": "decibels", "ms": "milliseconds", "ratio": "to 1"}


def _belongs(spec: Field) -> str:
    """The help's last sentence: which part a number belongs to, or what follows a part."""
    if spec.switch:
        part = next(f.label for f in FIELDS if f.key == spec.switch).split(":")[0].lower()
        return f" Used while the {part} is on."
    following = sum(1 for f in FIELDS if f.switch == spec.key)
    if following:
        return f" Its {following} settings follow, used while it is on."
    return ""


class MicSoundDialog(wx.Dialog):
    """Edit one microphone's sound, live."""

    def __init__(
        self,
        parent: wx.Window | None,
        processing: MicProcessing | None,
        *,
        on_change: Callable[[MicProcessing], None] | None = None,
        device_label: str = "",
        announce: Callable[[str], None] | None = None,
    ) -> None:
        ensure_help_provider()
        super().__init__(
            parent,
            title="Microphone sound",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.SetHelpText(
            "Gain, rumble filter, gate, compressor and limiter for the microphone. "
            "Changes are heard at once, even while recording or live. OK keeps them; "
            "Cancel puts back what was there when this window opened."
        )
        self.original = processing or MicProcessing()
        self.value = self.original
        self._on_change = on_change
        self._announce = announce
        self._controls: dict[str, wx.Window] = {}
        self._building = True
        outer = wx.BoxSizer(wx.VERTICAL)
        if device_label:
            heading = wx.StaticText(self, label=f"Microphone: {device_label}")
            outer.Add(heading, 0, wx.ALL, 8)
        grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        grid.AddGrowableCol(1)
        for spec in FIELDS:
            self._add(spec, grid)
        outer.Add(grid, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        reset = wx.Button(self, label="&Reset to the defaults")
        reset.SetHelpText(
            "Puts every setting back to its default: rumble filter and limiter on, "
            "everything else off."
        )
        reset.Bind(wx.EVT_BUTTON, lambda _event: self._reset())
        outer.Add(reset, 0, wx.ALL, 8)
        buttons = wx.StdDialogButtonSizer()
        ok = wx.Button(self, wx.ID_OK, label="OK")
        ok.SetHelpText("Keep these settings for the microphone.")
        cancel = wx.Button(self, wx.ID_CANCEL, label="Cancel")
        cancel.SetHelpText("Put back the settings this window opened with.")
        buttons.AddButton(ok)
        buttons.AddButton(cancel)
        buttons.Realize()
        outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.Bind(wx.EVT_BUTTON, self._on_cancel, id=wx.ID_CANCEL)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.SetSizerAndFit(outer)
        self.SetMinSize(wx.Size(dip(self, 380), self.GetSize().height))
        self._building = False
        self._refresh_enabled()

    # -- building -------------------------------------------------------------------

    def _add(self, spec: Field, grid: wx.FlexGridSizer) -> None:
        value = getattr(self.value, spec.key)
        if spec.kind == "switch":
            label = _KEYS.get(spec.key, spec.label)
            control: wx.Window = wx.CheckBox(self, label=label)
            control.SetValue(bool(value))
            control.Bind(wx.EVT_CHECKBOX, lambda _event, key=spec.key: self._changed(key))
            grid.Add((0, 0))
            grid.Add(control, 0, wx.TOP, 6)
            name = spec.label
        else:
            unit = _UNITS[spec.kind]
            caption = wx.StaticText(self, label=_KEYS.get(spec.key, spec.label))
            spin = wx.SpinCtrlDouble(
                self,
                min=spec.low,
                max=spec.high,
                initial=float(value),
                inc=spec.step,
                style=wx.SP_ARROW_KEYS,
            )
            spin.SetDigits(1 if spec.step < 1 else 0)
            spin.Bind(wx.EVT_SPINCTRLDOUBLE, lambda _event, key=spec.key: self._changed(key))
            spin.Bind(wx.EVT_TEXT, lambda _event, key=spec.key: self._changed(key))
            spin.Bind(wx.EVT_CHAR_HOOK, lambda event, s=spec: self._big_step(event, s))
            grid.Add(caption, 0, wx.ALIGN_CENTER_VERTICAL)
            grid.Add(spin, 0, wx.EXPAND)
            control = spin
            # "Compressor ratio, to 1" says nothing; name what the number is.
            name = f"{spec.label}, amount to 1" if spec.kind == "ratio" else f"{spec.label}, {unit}"
        control.SetName(name)
        set_spoken_name(control, name)
        control.SetHelpText(_HELP[spec.key] + _belongs(spec))
        self._controls[spec.key] = control

    # -- behaviour ------------------------------------------------------------------

    def _read(self, key: str) -> object:
        control = self._controls[key]
        if isinstance(control, wx.CheckBox):
            return control.GetValue()
        return float(spin_value(control))

    def _changed(self, key: str) -> None:
        if self._building:
            return
        updated = self.value.with_value(key, self._read(key))
        if updated == self.value:
            return
        self.value = updated
        self._refresh_enabled()
        if self._on_change is not None:
            self._on_change(updated)

    def _big_step(self, event: wx.KeyEvent, spec: Field) -> None:
        """Shift with Up or Down moves a number in big steps."""
        code = event.GetKeyCode()
        if event.ShiftDown() and code in (wx.WXK_UP, wx.WXK_DOWN):
            spin = self._controls[spec.key]
            delta = spec.big_step if code == wx.WXK_UP else -spec.big_step
            spin.SetValue(spec.clamp(float(spin_value(spin)) + delta))  # type: ignore[attr-defined]
            self._changed(spec.key)
            return
        event.Skip()

    def _refresh_enabled(self) -> None:
        """Every row stays enabled, so Tab reaches it (a disabled control is skipped):
        a number whose part is off says so in its help, and does nothing until the
        part is on."""

    def set_value(self, processing: MicProcessing) -> None:
        """Show *processing* in every control and hand it on."""
        self._building = True
        try:
            for spec in FIELDS:
                control = self._controls[spec.key]
                control.SetValue(getattr(processing, spec.key))  # type: ignore[attr-defined]
        finally:
            self._building = False
        changed = processing != self.value
        self.value = processing
        self._refresh_enabled()
        if changed and self._on_change is not None:
            self._on_change(processing)

    def _reset(self) -> None:
        self.set_value(MicProcessing())
        if self._announce is not None:  # 14 values changed, focus did not: say so
            self._announce("Every setting is back to its default.")

    def revert(self) -> None:
        """Hand back what the window opened with (Cancel, Escape, close)."""
        if self.value != self.original:
            self.value = self.original
            if self._on_change is not None:
                self._on_change(self.original)

    def _on_cancel(self, event: wx.CommandEvent) -> None:
        self.revert()
        event.Skip()

    def _on_close(self, event: wx.CloseEvent) -> None:
        self.revert()
        event.Skip()
