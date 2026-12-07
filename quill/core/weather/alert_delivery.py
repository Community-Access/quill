"""Turn one poll's result into what to say, sound and show, under the user's
alert choices. Pure and wx-free; the UI and the headless check both use it so
they cannot disagree.

``plan_poll`` is the only place an alert can be held back from speech, and it
returns everything it held back (``hidden``), so a caller can count it, list it
and keep it in the alert list. Nothing is dropped.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import time

from quill.core.weather.alert_rules import AlertChoices, Decision, Delivery, decide
from quill.core.weather.models import WeatherAlert
from quill.core.weather.monitor import MonitorState, MonitorUpdate

#: Whether an alert clears the user's Settings filters (alert severity to show,
#: hidden events): ``WeatherSettings.alert_passes`` applied to one alert.
SettingsFilter = Callable[[WeatherAlert], bool]


def _decide(
    alert: WeatherAlert,
    place_id: str,
    choices: AlertChoices,
    at: time | None,
    silenced: str,
    passes: SettingsFilter | None,
) -> Decision:
    """``decide``, after the Settings filters: an alert the user's severity floor
    or hidden-events list excludes is held back from speech and sound exactly as
    it is hidden from Weather Now, and stays in the list."""
    if passes is not None and not passes(alert):
        return Decision(alert, Delivery.LIST, hidden=True, reason="your Settings alert filters")
    return decide(alert, place_id, choices, at, silenced)


@dataclass(slots=True)
class PollPlan:
    """What one poll of one place should do."""

    #: Alerts to speak, in order, with how.
    speak: list[Decision] = field(default_factory=list)
    #: Alerts that get the sound only.
    sound_only: list[Decision] = field(default_factory=list)
    #: Alerts the choices held back (rules, quiet hours or list-only delivery).
    hidden: list[Decision] = field(default_factory=list)
    #: Alerts that are told and active right now (for the start summary).
    active_told: int = 0
    #: Those same alerts, most severe first, so the start summary can name them.
    told_alerts: list[WeatherAlert] = field(default_factory=list)
    #: Every alert the user chose to hear about has gone and none remain.
    cleared: bool = False

    @property
    def interrupt(self) -> bool:
        return any(d.delivery is Delivery.INTERRUPT for d in self.speak)

    @property
    def sounds(self) -> list[Decision]:
        return [*self.speak, *self.sound_only]

    def spoken_update(self, is_baseline: bool) -> MonitorUpdate:
        """The update ``monitor.update_announcement`` should speak."""
        return MonitorUpdate(
            new_alerts=[d.alert for d in self.speak],
            all_cleared=self.cleared,
            is_baseline=is_baseline,
        )


def hidden_ids(
    current: list[WeatherAlert],
    place_id: str,
    choices: AlertChoices,
    at: time | None,
    silenced: str = "",
    passes: SettingsFilter | None = None,
) -> set[str]:
    """Ids of the active alerts the choices would hold back right now."""
    return {
        a.id for a in current if a.id and _decide(a, place_id, choices, at, silenced, passes).hidden
    }


def plan_poll(
    update: MonitorUpdate,
    current: list[WeatherAlert],
    state: MonitorState,
    place_id: str,
    choices: AlertChoices,
    at: time | None,
    silenced: str = "",
    passes: SettingsFilter | None = None,
) -> PollPlan:
    """Decide each alert of a successful poll. Never called for a failed one.

    A baseline's ``new_alerts`` are the active alerts never told in an earlier
    session (``monitor.apply_poll``'s ``told_before``). They are decided and
    delivered exactly as newly issued ones are, so the same choices, quiet
    hours, silenced places and Settings filters hold them back."""
    plan = PollPlan()
    decisions = {a.id: _decide(a, place_id, choices, at, silenced, passes) for a in current if a.id}
    told_now = {i for i, d in decisions.items() if not d.hidden}
    plan.active_told = len(told_now)
    plan.told_alerts = sorted(
        (d.alert for d in decisions.values() if not d.hidden), key=lambda a: a.tier_rank
    )
    plan.hidden = [d for d in decisions.values() if d.hidden]
    for alert in update.new_alerts:
        d = decisions.get(alert.id)
        if d is None or d.hidden:
            continue
        (plan.speak if d.speaks else plan.sound_only).append(d)
    if update.is_baseline:
        state.told_ids = told_now
        return plan
    # "Cleared" means everything that was told is gone, and nothing is active.
    plan.cleared = update.all_cleared and bool(state.told_ids)
    state.told_ids = (state.told_ids | told_now) & {a.id for a in current}
    return plan
