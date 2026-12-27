"""Speed for the book player panel: the choice's handler and voice commands.

Extracted from ``player_panel.py`` on 2026-12-15, when the family's one speed
scale (:mod:`quill.core.media.speed_scale`) took the panel over its GATE-11
ceiling. The Speed choice itself is built in the panel, beside its F1 help;
these methods own what choosing a speed does, and the two ways a voice command
reaches it (:mod:`quill.ui.media.voice_control`).

Mixed into :class:`quill.ui.audio_studio.player_panel.PlayerPanel`, which
supplies ``_engine``, ``_rate`` (the choice), ``_rates`` (the speeds it lists)
and ``_announce``.
"""

from __future__ import annotations

from typing import Any

from quill.core.media.speed_scale import list_speeds, speed_phrase

__all__ = ["PLAYBACK_RATES", "PlayerSpeedMixin"]

#: The speeds on offer at the family's default Fastest speed: the twenty quarter
#: steps from 0.25 to 5 (:func:`quill.core.media.speed_scale.list_speeds`). Well
#: past 2x on purpose -- getting through a long book at 3x is a normal way to
#: listen -- and down to 0.25x, which is how a fast reader becomes followable.
#: A listener with a higher Fastest speed is offered whole numbers above 5 too.
PLAYBACK_RATES: tuple[float, ...] = list_speeds()


class PlayerSpeedMixin:
    _engine: Any
    _rate: Any
    _announce: Any

    def _listed_rates(self) -> tuple[float, ...]:
        return tuple(getattr(self, "_rates", PLAYBACK_RATES))

    def _reach_fastest(self) -> tuple[float, ...]:
        """The choice's speeds, extended to a Fastest speed raised since it was built.

        The list is read once, when the panel is made; a listener who raised
        Fastest Speed afterwards found voice commands stopping at the old top
        (2026-12-26: "speed 8" snapped to 5, "faster" said it was at the fastest).
        """
        from quill.ui.speed_prefs import fastest

        rates = self._listed_rates()
        missing = [r for r in list_speeds(fastest()) if r > rates[-1] + 1e-9] if rates else []
        if missing:
            for rate in missing:
                self._rate.Append(f"{rate:g}x")
            rates = rates + tuple(missing)
            self._rates = rates
        return rates

    def _on_rate(self) -> None:
        idx = self._rate.GetSelection()
        rates = self._listed_rates()
        if self._engine is not None and 0 <= idx < len(rates):
            self._engine.set_rate(rates[idx])
            from quill.ui.speed_prefs import engine_limit_note

            # "Speed 1.75" -- and, on the Windows engine, how far it really goes.
            self._announce(speed_phrase(rates[idx]) + engine_limit_note(self._engine, rates[idx]))

    def set_speed(self, rate: float) -> float:
        """Play at the listed speed nearest *rate*, select it, and return it.

        For voice commands ("speed 2.5"): the speed choice lists the family's
        scale up to the Fastest speed, so the speed set is always one the choice
        can show.
        """
        rates = self._reach_fastest()
        index = min(range(len(rates)), key=lambda i: abs(rates[i] - float(rate)))
        self._rate.SetSelection(index)
        if self._engine is not None:
            self._engine.set_rate(rates[index])
        return rates[index]

    def current_speed(self) -> float:
        """The speed the choice shows (1 when it shows none)."""
        rates = self._listed_rates()
        index = self._rate.GetSelection()
        return rates[index] if 0 <= index < len(rates) else 1.0

    def play_at(self, rate: float) -> float:
        """Play at exactly *rate* and show it in the choice; return it.

        For the speed keys and Set Speed (QUILL Player 1.0): a speed reached
        by a fine step, such as 1.35, is kept as it is rather than snapped to
        the nearest quarter, so it is added to this panel's choice as a row of
        its own (player.md 7). :meth:`set_speed` keeps snapping, for voice.
        """
        rate = round(float(rate), 2)
        rates = list(self._listed_rates())
        index = next((i for i, r in enumerate(rates) if abs(r - rate) < 1e-9), -1)
        if index < 0:
            index = sum(1 for r in rates if r < rate)
            rates.insert(index, rate)
            self._rates = tuple(rates)
            self._rate.Insert(f"{rate:g}x", index)
        self._rate.SetSelection(index)
        if self._engine is not None:
            self._engine.set_rate(rate)
        return rate

    def step_speed(self, direction: int) -> float | None:
        """One row faster (*direction* > 0) or slower on the speed choice; None at an end."""
        rates = self._reach_fastest()
        index = self._rate.GetSelection() + (1 if direction > 0 else -1)
        if not 0 <= index < len(rates):
            return None
        return self.set_speed(rates[index])
