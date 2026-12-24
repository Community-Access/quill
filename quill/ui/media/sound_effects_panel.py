"""The Effects page: every sound effect, in words (winamp.md part 4).

A ``wx.Panel`` beside the Audio page, so the equalizer page stays the size it
was. It exposes :meth:`effects` (the current
:class:`~quill.core.media.sound_effects.SoundEffects`, without the stereo
width, which sits beside Mono on the Audio page) and calls ``on_change``
whenever anything changes, so the host compiles the whole chain at once.

Each effect is a named control with its steps in words -- Off, Light, Medium,
Strong -- and the numbers behind them are on the Advanced page. Moving one says
nothing of its own: the screen reader already reads the new choice (GATE-13).
Every control has a spoken name (:func:`quill.ui.spoken_name.set_spoken_name`)
and its own F1 help, written here where it is built.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

import wx

from quill.core.media import sound_effects as fx
from quill.core.media.sound_effects import SoundEffects
from quill.ui.slider_keys import bind_up_means_more
from quill.ui.spoken_name import set_spoken_name
from quill.ui.time_slider_accessible import speak_time_value

__all__ = ["SoundEffectsPanel"]

#: Said once more in every control's help: the way out, and what it needs.
_TAIL = (
    " It needs the libmpv playback engine; without it the Player says so. "
    "Escape (or Ctrl+Alt+P) goes back to the Deck."
)
_LOUDNESS = fx.LOUDNESS_MODES
_THREE = fx.THREE_STEPS
_FOUR = fx.COMPRESSOR_STEPS


class SoundEffectsPanel(wx.Panel):
    """The effects, reporting changes through ``on_change``."""

    def __init__(
        self,
        parent: wx.Window,
        *,
        on_change: Callable[[], None],
        on_remember: Callable[[], None],
        on_presets: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self.SetName("Effects")
        self._on_change = on_change
        root = wx.BoxSizer(wx.VERTICAL)

        # The two keys first: Shift+N and Alt+Shift+0 work from anywhere, and
        # these are what they change. No access keys on this page: the menu bar
        # and the window's other controls hold nearly every letter (GATE-14,
        # GATE-15), and a duplicate advertises a key that may not work.
        self._night = wx.CheckBox(self, label="Night mode: strong compression and a limiter")
        self._night.SetHelpText(
            "Night mode: quiet passages come up and loud ones come down a long "
            "way, with a limiter after them, so you can listen softly without "
            "missing words or being startled. It takes the Compressor's place "
            "while it is on. Shift+N turns it on and off from anywhere and says "
            "which." + _TAIL
        )
        self._bypass = wx.CheckBox(self, label="Effects off, to compare")
        self._bypass.SetHelpText(
            "Effects off: every effect, the equalizer and Volume boost are set "
            "aside so you can hear the recording as it is, and nothing you chose "
            "is lost; clear it to have them back. Balance and Mono stay, so "
            "nothing moves out of the ear you listen with. Alt+Shift+0 turns it "
            "on and off from anywhere. It is never kept for next time." + _TAIL
        )
        for check in (self._night, self._bypass):
            check.Bind(wx.EVT_CHECKBOX, self._fire)
            root.Add(check, 0, wx.ALL, 6)

        self._loudness = self._choice(
            root,
            "Even loudness between tracks:",
            "Even loudness between tracks",
            [fx.LOUDNESS_WORDS[mode] for mode in _LOUDNESS],
            "Even loudness between tracks, so you do not reach for the volume at "
            "every change. ReplayGain, track, uses the loudness tag each track "
            "carries; ReplayGain, album, keeps an album's own louder and softer "
            "songs as they were mastered; Measure each track listens and brings "
            "every track to the same standard level. A track with no ReplayGain "
            "tags is measured instead. Off changes nothing.",
        )
        self._low_cut = self._choice(
            root,
            "Low-cut, for hum and rumble:",
            "Low-cut",
            [fx.step_words(s) for s in _THREE],
            "Low-cut: takes away the deepest sounds, where mains hum, traffic "
            "rumble and microphone bumps live. Light cuts below 60 hertz, "
            "Strong below 120. Off changes nothing.",
        )
        self._noise = self._choice(
            root,
            "Hiss and noise reduction:",
            "Hiss and noise reduction",
            [fx.step_words(s) for s in _THREE],
            "Hiss and noise reduction: lowers a steady hiss or hum under the "
            "voice, such as tape hiss or a fan. Strong takes away more and can "
            "make a voice sound watery; Light is gentle. Off changes nothing.",
        )
        self._bass = self._choice(
            root,
            "Bass enhancer:",
            "Bass enhancer",
            [fx.step_words(s) for s in _THREE],
            "Bass enhancer: a fuller low end for small speakers and earbuds, "
            "separate from the equalizer's bass bands. Light adds 4 decibels "
            "around 100 hertz, Strong 8. Off changes nothing.",
        )
        self._voice = wx.CheckBox(self, label="Voice clarity")
        self._voice.SetHelpText(
            "Voice clarity: one switch that cuts the low rumble under a voice, "
            "lifts the presence range where consonants are, and evens it out "
            "gently, for speech that is muffled or far from the microphone. It "
            "is separate from the equalizer's Dialogue boost preset, and the "
            "two can be used together." + _TAIL
        )
        self._voice.Bind(wx.EVT_CHECKBOX, self._fire)
        root.Add(self._voice, 0, wx.ALL, 6)
        self._deesser = self._choice(
            root,
            "De-esser, softer S sounds:",
            "De-esser",
            [fx.step_words(s) for s in _THREE],
            "De-esser: softens sharp S and SH sounds, which a bright recording "
            "or a treble boost can make piercing. Light is gentle, Strong "
            "softens them more. Off changes nothing.",
        )
        self._compressor = self._choice(
            root,
            "Compressor:",
            "Compressor",
            [fx.step_words(s) for s in _FOUR],
            "Compressor: brings loud and quiet passages closer together, so a "
            "reader who drops their voice stays audible. Light, Medium and "
            "Strong even it out more each time; Medium is the same as QUILL "
            "Cast's Balanced. Night mode takes its place while Night mode is "
            "on. Off changes nothing.",
        )

        root.Add(wx.StaticText(self, label="Pitch, the speed kept:"), 0, wx.ALL, 6)
        low, high = fx.PITCH_RANGE
        self._pitch = wx.Slider(self, value=0, minValue=low, maxValue=high)
        self._pitch.SetLineSize(1)
        self._pitch.SetPageSize(1)
        speak_time_value(self._pitch, "Pitch", lambda: fx.pitch_words(self._pitch.GetValue()))
        set_spoken_name(self._pitch, "Pitch")
        self._pitch.SetHelpText(
            "Pitch: raises or lowers the voice or the music by up to 6 "
            "semitones either way, and the speed you chose is kept. It reads "
            "as words, such as up 2 semitones, or normal. Up raises it and Down "
            "lowers it; Home is 6 semitones down and End 6 up." + _TAIL
        )
        self._pitch.Bind(wx.EVT_SLIDER, self._fire)
        bind_up_means_more(self._pitch, home_is_lowest=True)
        root.Add(self._pitch, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        self._crossfeed = self._choice(
            root,
            "Crossfeed for headphones:",
            "Crossfeed for headphones",
            [fx.step_words(s) for s in _THREE],
            "Crossfeed for headphones: lets a little of each side reach the "
            "other ear, as speakers in a room do, so an old recording with an "
            "instrument hard in one ear is easier to listen to for a long time. "
            "Strong mixes more. Off changes nothing.",
        )
        self._swap = wx.CheckBox(self, label="Swap left and right")
        self._swap.SetHelpText(
            "Swap left and right: what was in the left ear plays in the right "
            "and the other way round, for headphones worn the wrong way or a "
            "recording made backwards." + _TAIL
        )
        self._vocals = wx.CheckBox(self, label="Vocal reduction, for singing along")
        self._vocals.SetHelpText(
            "Vocal reduction: turns down the middle of the stereo picture, "
            "where most studio songs put the singer, so you can sing along. It "
            "works on many studio songs but not all: a live recording, a mono "
            "one or a singer mixed off to one side keeps the voice, and the "
            "bass and drums in the middle get quieter too." + _TAIL
        )
        for check in (self._swap, self._vocals):
            check.Bind(wx.EVT_CHECKBOX, self._fire)
            root.Add(check, 0, wx.ALL, 6)

        row = wx.BoxSizer(wx.HORIZONTAL)
        remember = wx.Button(self, label="Remember for This Item...")
        remember.SetHelpText(
            "Remember for this item: keeps the whole sound setup -- the "
            "equalizer, Volume boost and every effect -- for this book, this "
            "podcast show, or every item in this folder, and loads it whenever "
            "it opens again. Ctrl+Alt+Shift+E opens the same choice from "
            "anywhere." + _TAIL
        )
        remember.Bind(wx.EVT_BUTTON, lambda _e: on_remember())
        presets = wx.Button(self, label="Sound Presets...")
        presets.SetHelpText(
            "Sound presets: saves the whole sound setup under a name you give, "
            "and loads or deletes one you saved. Balance and Mono stay as you "
            "have them. Ctrl+Alt+Shift+P opens the same window from "
            "anywhere." + _TAIL
        )
        presets.Bind(wx.EVT_BUTTON, lambda _e: on_presets())
        row.Add(remember, 0, wx.RIGHT, 6)
        row.Add(presets, 0)
        root.Add(row, 0, wx.ALL, 6)
        self.SetSizer(root)

    def _choice(
        self, root: wx.Sizer, label: str, name: str, choices: list[str], help_text: str
    ) -> wx.Choice:
        root.Add(wx.StaticText(self, label=label), 0, wx.ALL, 6)
        choice = wx.Choice(self, choices=choices)
        choice.SetSelection(0)
        set_spoken_name(choice, name)
        choice.SetHelpText(help_text + _TAIL)
        choice.Bind(wx.EVT_CHOICE, self._fire)
        root.Add(choice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        return choice

    # -- the state ---------------------------------------------------------------

    def effects(self) -> SoundEffects:
        """Every effect as chosen here (the stereo width is the Audio page's)."""

        def step(choice: wx.Choice, steps: tuple[str, ...]) -> str:
            return steps[max(0, min(len(steps) - 1, choice.GetSelection()))]

        return SoundEffects(
            loudness=step(self._loudness, _LOUDNESS),
            compressor=step(self._compressor, _FOUR),
            night_mode=self._night.GetValue(),
            voice_clarity=self._voice.GetValue(),
            noise=step(self._noise, _THREE),
            deesser=step(self._deesser, _THREE),
            low_cut=step(self._low_cut, _THREE),
            crossfeed=step(self._crossfeed, _THREE),
            swap=self._swap.GetValue(),
            vocal_reduction=self._vocals.GetValue(),
            pitch=int(self._pitch.GetValue()),
            bass=step(self._bass, _THREE),
            bypass=self._bypass.GetValue(),
        )

    def set_effects(self, effects: SoundEffects, *, keep_bypass: bool = True) -> None:
        """Show *effects*, silently, without firing a change.

        *keep_bypass* leaves Effects off as it is: loading a remembered setup
        must not switch a comparison on or off behind the listener's back.
        """
        if keep_bypass:
            effects = replace(effects, bypass=self._bypass.GetValue())

        def show(choice: wx.Choice, steps: tuple[str, ...], value: str) -> None:
            choice.SetSelection(steps.index(value) if value in steps else 0)

        show(self._loudness, _LOUDNESS, effects.loudness)
        show(self._compressor, _FOUR, effects.compressor)
        show(self._noise, _THREE, effects.noise)
        show(self._deesser, _THREE, effects.deesser)
        show(self._low_cut, _THREE, effects.low_cut)
        show(self._crossfeed, _THREE, effects.crossfeed)
        show(self._bass, _THREE, effects.bass)
        self._night.SetValue(effects.night_mode)
        self._voice.SetValue(effects.voice_clarity)
        self._swap.SetValue(effects.swap)
        self._vocals.SetValue(effects.vocal_reduction)
        self._pitch.SetValue(effects.pitch)
        self._bypass.SetValue(effects.bypass)

    def toggle_night(self) -> bool:
        """Shift+N: Night mode flipped and applied; the new state."""
        self._night.SetValue(not self._night.GetValue())
        self._fire()
        return bool(self._night.GetValue())

    def toggle_bypass(self) -> bool:
        """Alt+Shift+0: Effects off flipped and applied; True when now off."""
        self._bypass.SetValue(not self._bypass.GetValue())
        self._fire()
        return bool(self._bypass.GetValue())

    def _fire(self, _event: wx.CommandEvent | None = None) -> None:
        self._on_change()
