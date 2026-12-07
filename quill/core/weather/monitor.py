"""Weather monitoring -- the decision logic behind Weather Guardian's US alert
watch (QUILL Weather PRD 5.2). Automatic weather reporting announces
when the weather changes for a monitored place; this is QUILL's alert-focused
first slice: poll one US location's active watches/warnings/advisories on a
timer and speak the ones that are newly issued (and note when they all clear).
A "severe-weather mode" tightens the poll (down to the NWS 30-second courtesy
floor) while an alert is active, then relaxes back -- the free-API way to
approach push latency without a NWWS credential or an XMPP feed.

Everything here is pure and wx-free: the *scheduling* (a wx.Timer) and the
*fetch* (``nws.active_alerts`` off the task manager) live in the UI mixin, but
every decision -- what counts as new, what to say, whether to force speech --
is a testable function of the inputs. Config persists atomically like the rest
of the weather package.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from quill.core.weather.models import ALERT_TIERS, WeatherAlert

_STORE_NAME = "weather_monitor.json"
#: Background monitoring is gentle on the NWS: never poll more often than this
#: (well above the 30-second alert-poll floor). The UI clamps to it.
MONITOR_MIN_MINUTES = 5
MONITOR_MAX_MINUTES = 120
#: Severe-weather mode: when an alert is active the watch tightens its poll to
#: this many seconds for near-real-time updates, then relaxes back to the normal
#: interval when it clears. Floored at the NWS 30-second courtesy limit -- this
#: is the free-API alternative to a NWWS push feed.
MONITOR_FAST_FLOOR_SECONDS = 30
MONITOR_FAST_DEFAULT_SECONDS = 60
#: A newly-issued alert at or above this tier forces speech (interrupts), so a
#: tornado/flash-flood warning is never merely queued behind other output.
_FORCE_TIER_RANK = ALERT_TIERS.index("Urgent")


@dataclass(slots=True)
class MonitorConfig:
    """Persisted Weather Guardian settings."""

    enabled: bool = False
    #: Legacy single location to watch ("" means "the primary location"). Kept
    #: for backward compatibility; ``location_ids`` is the source of truth now.
    location_id: str = ""
    #: Every location to watch. Weather Guardian polls each one and announces
    #: alerts per place, so you can keep an eye on home, work, and family at once.
    location_ids: list[str] = field(default_factory=list)
    interval_minutes: int = 10
    #: Severe-weather mode: tighten the poll while an alert is active.
    fast_when_active: bool = True
    fast_interval_seconds: int = MONITOR_FAST_DEFAULT_SECONDS
    #: Saved places switched off (kept, just not watched). Everything else is
    #: watched, including places added later: "watch all" is the default.
    muted_ids: list[str] = field(default_factory=list)

    def places_to_watch(self, all_ids: list[str]) -> list[str]:
        """Every saved place that is switched on, in the saved order."""
        muted = set(self.muted_ids)
        return [i for i in all_ids if i not in muted]

    def watched_ids(self, *, fallback: str = "") -> list[str]:
        """The locations to actually watch, in order and de-duplicated. Uses
        ``location_ids`` when set, else the legacy single ``location_id``, else
        ``fallback`` (the app's primary location) when one is given, else []."""
        seen: set[str] = set()
        ordered: list[str] = []
        for candidate in [*self.location_ids, self.location_id, fallback]:
            cid = (candidate or "").strip()
            if cid and cid not in seen:
                seen.add(cid)
                ordered.append(cid)
        return ordered

    def normalized(self) -> MonitorConfig:
        # De-duplicate the watch list (order-preserving) and keep the legacy
        # single field pointing at the first entry so older readers still work.
        seen: set[str] = set()
        deduped: list[str] = []
        for cid in self.location_ids:
            cid = (cid or "").strip()
            if cid and cid not in seen:
                seen.add(cid)
                deduped.append(cid)
        self.location_ids = deduped
        if deduped and not self.location_id:
            self.location_id = deduped[0]
        self.interval_minutes = max(
            MONITOR_MIN_MINUTES, min(MONITOR_MAX_MINUTES, int(self.interval_minutes))
        )
        # The fast poll floors at the NWS courtesy limit and never exceeds the
        # normal interval (a "fast" cadence slower than normal is meaningless).
        self.fast_interval_seconds = max(
            MONITOR_FAST_FLOOR_SECONDS,
            min(self.interval_minutes * 60, int(self.fast_interval_seconds)),
        )
        return self

    def poll_seconds(self, has_active_alerts: bool) -> int:
        """The number of seconds until the next poll, given whether an alert is
        currently active. Severe-weather mode tightens the cadence when it is."""
        if self.fast_when_active and has_active_alerts:
            return self.fast_interval_seconds
        return self.interval_minutes * 60

    def cadence_phrase(self) -> str:
        """A spoken description of the polling cadence for the start summary."""
        normal = self.interval_minutes
        base = f"every {normal} minutes" if normal != 1 else "every minute"
        if not self.fast_when_active:
            return f"Checking {base}"
        secs = self.fast_interval_seconds
        if secs % 60:
            fast = f"every {secs} seconds"
        elif secs == 60:
            fast = "every minute"
        else:
            fast = f"every {secs // 60} minutes"
        return f"Checking {base}, or {fast} while an alert is active"


@dataclass(slots=True)
class MonitorState:
    """In-memory watch state for one session (not persisted -- a fresh start
    re-announces the current situation once, then only changes thereafter)."""

    #: Alert ids seen on the previous poll.
    known_alert_ids: set[str] = field(default_factory=set)
    #: Whether at least one poll has completed (so the first poll is a baseline,
    #: not a burst of "new" announcements for already-active alerts).
    primed: bool = False
    #: Active alerts the user's alert choices said to tell them about (the rest
    #: are held back from speech but stay in the alert list). Lets an all-clear
    #: be spoken only for alerts the user was actually told about.
    told_ids: set[str] = field(default_factory=set)


@dataclass(slots=True)
class MonitorUpdate:
    """What one poll changed, relative to the prior state."""

    #: Newly issued alerts -- and, on a baseline that was given ``told_before``,
    #: the active alerts the user has never been told about.
    new_alerts: list[WeatherAlert] = field(default_factory=list)
    all_cleared: bool = False  # there were alerts, now there are none
    is_baseline: bool = False  # the first poll of the session


def apply_poll(
    state: MonitorState, current: list[WeatherAlert], told_before: set[str] | None = None
) -> MonitorUpdate:
    """Fold a fresh alert list into the watch state and report what changed.

    The first poll of a session is a *baseline*: it records the current alerts
    without re-announcing the ones the user already heard about. ``told_before``
    is the persisted record of alerts surfaced in an earlier session, read
    before this session overwrites it. An active alert *not* in it was never
    told -- it was issued while Quill Weather was closed -- so the baseline
    reports it in ``new_alerts``, to be delivered like a new one. Without
    ``told_before`` a baseline reports nothing new (the old behaviour).
    Subsequent polls flag only alerts whose id was not seen before, and note
    when a previously-alerting location has gone quiet.
    """
    current_ids = {a.id for a in current if a.id}
    if not state.primed:
        state.known_alert_ids = current_ids
        state.primed = True
        untold: list[WeatherAlert] = []
        if told_before is not None:
            untold = [a for a in current if a.id and a.id not in told_before]
            untold.sort(key=lambda a: a.tier_rank)
        return MonitorUpdate(new_alerts=untold, is_baseline=True)
    fresh = [a for a in current if a.id and a.id not in state.known_alert_ids]
    all_cleared = bool(state.known_alert_ids) and not current_ids
    state.known_alert_ids = current_ids
    fresh.sort(key=lambda a: a.tier_rank)
    return MonitorUpdate(new_alerts=fresh, all_cleared=all_cleared)


def should_force_speech(update: MonitorUpdate) -> bool:
    """Whether an update is urgent enough to interrupt (force speech). Any newly
    issued alert at or above the Urgent tier qualifies."""
    return any(a.tier_rank <= _FORCE_TIER_RANK for a in update.new_alerts)


def start_summary(location_label: str, current: list[WeatherAlert], config: MonitorConfig) -> str:
    """The one-time spoken line when monitoring starts."""
    cadence = config.cadence_phrase()
    if not current:
        return f"Weather monitoring on for {location_label}. No active alerts right now. {cadence}."
    n = len(current)
    plural = "" if n == 1 else "s"
    top = current[0].event
    return (
        f"Weather monitoring on for {location_label}. {n} active alert{plural} right now; "
        f"the most urgent is a {top}. {cadence}."
    )


def start_summary_multi(
    active_counts: dict[str, int],
    config: MonitorConfig,
    unchecked: dict[str, str] | None = None,
    hidden: int = 0,
    named: dict[str, list[str]] | None = None,
) -> str:
    """The one-time spoken line when monitoring several places at once.

    ``active_counts`` maps each watched location's label to how many alerts it
    currently has. Names the places, says which are clear and which are not, and
    ends with the cadence -- one warm sentence, however many places you watch.

    ``named`` maps a label to the names of its active alerts ("Wind Advisory
    until 11 AM Wednesday", from ``alert_text.named_phrases``). A place given
    names is said as "Active: ..." instead of a bare count: a count tells a
    listener there is something without telling them what.

    ``unchecked`` maps the label of each place whose check *failed* to a short
    note about its last good check ("" when there was none). A failed place is
    never counted as clear: the summary says it could not be checked, and a line
    that would have said "all clear" says so only for the places that answered.
    """
    text = _start_summary_core(active_counts, config, unchecked, named or {})
    if hidden:
        plural = "" if hidden == 1 else "s"
        text += f" {hidden} alert{plural} hidden by your settings, still in the alert list."
    return text


def _named_list(names: list[str]) -> str:
    """'A', 'A and B', 'A; B; and 2 more' -- an alert name can hold a comma."""
    if len(names) <= 2:
        return " and ".join(names)
    last = names[-1] if names[-1].startswith("and ") else f"and {names[-1]}"
    return "; ".join([*names[:-1], last])


def _active_sentence(
    active_counts: dict[str, int], named: dict[str, list[str]], *, single: bool
) -> str:
    """'Active: Wind Advisory until 11 AM Wednesday.' for one place, else one
    'Active at <place>: ...' per alerting place; a place without names falls
    back to its count."""
    parts = []
    for label, count in active_counts.items():
        if count <= 0:
            continue
        names = named.get(label)
        said = _named_list(names) if names else f"{count} alert{'' if count == 1 else 's'}"
        parts.append(f"Active: {said}." if single else f"Active at {label}: {said}.")
    return " ".join(parts)


def _start_summary_core(
    active_counts: dict[str, int],
    config: MonitorConfig,
    unchecked: dict[str, str] | None,
    named: dict[str, list[str]],
) -> str:
    if unchecked:
        return _start_summary_with_failures(active_counts, config, unchecked, named)
    labels = list(active_counts)
    if not labels:
        return "Weather monitoring is on, but no locations are set to watch yet."
    if len(labels) == 1:
        # Fall back to the single-place wording (it reads more naturally).
        only = labels[0]
        cadence = config.cadence_phrase()
        if active_counts[only] == 0:
            return f"Weather monitoring on for {only}. No active alerts right now. {cadence}."
        if named.get(only):
            active = _active_sentence(active_counts, named, single=True)
            return f"Weather monitoring on for {only}. {active} {cadence}."
        n = active_counts[only]
        plural = "" if n == 1 else "s"
        return f"Weather monitoring on for {only}. {n} active alert{plural} right now. {cadence}."

    places = _join_places(labels)
    alerting = [lbl for lbl, count in active_counts.items() if count > 0]
    cadence = config.cadence_phrase()
    if not alerting:
        return (
            f"Weather monitoring on for {len(labels)} places: {places}. "
            f"No active alerts right now. {cadence}."
        )
    if any(named.get(lbl) for lbl in alerting):
        active = _active_sentence(active_counts, named, single=False)
        return f"Weather monitoring on for {len(labels)} places: {places}. {active} {cadence}."
    total = sum(active_counts.values())
    plural = "" if total == 1 else "s"
    where = _join_places(alerting)
    return (
        f"Weather monitoring on for {len(labels)} places: {places}. "
        f"{total} active alert{plural} right now, at {where}. {cadence}."
    )


def _start_summary_with_failures(
    active_counts: dict[str, int],
    config: MonitorConfig,
    unchecked: dict[str, str],
    named: dict[str, list[str]] | None = None,
) -> str:
    """The start line when at least one place could not be checked."""
    cadence = config.cadence_phrase()
    failed = list(unchecked)
    notes = " ".join(f"{note}" for note in unchecked.values() if note)
    if not active_counts:
        where = _join_places(failed)
        return (
            f"Weather monitoring is on for {where}, but Quill Weather could not reach the "
            "weather alert service, so it does not know whether there are alerts. "
            f"{notes + ' ' if notes else ''}It will keep trying and tell you if alerts may be "
            f"missing. {cadence}."
        )
    ok_labels = list(active_counts)
    total = sum(active_counts.values())
    if total and any(named and named.get(lbl) for lbl in ok_labels):
        active = _active_sentence(active_counts, named or {}, single=False)
        return (
            f"Weather monitoring is on. {active} Could not check {_join_places(failed)} "
            f"just now, so its alerts are unknown. {notes + ' ' if notes else ''}{cadence}."
        )
    if total:
        plural = "" if total == 1 else "s"
        alerting = _join_places([lbl for lbl, n in active_counts.items() if n > 0])
        state = f"{total} active alert{plural} right now, at {alerting}"
    else:
        state = "No active alerts at " + _join_places(ok_labels)
    return (
        f"Weather monitoring is on. {state}. Could not check {_join_places(failed)} just now, "
        f"so its alerts are unknown. {notes + ' ' if notes else ''}{cadence}."
    )


def _join_places(labels: list[str]) -> str:
    """'A', 'A and B', or 'A, B, and C' -- a natural spoken list."""
    if len(labels) == 1:
        return labels[0]
    if len(labels) == 2:
        return f"{labels[0]} and {labels[1]}"
    return f"{', '.join(labels[:-1])}, and {labels[-1]}"


def update_announcement(update: MonitorUpdate, location_label: str) -> str | None:
    """The spoken line for a poll's changes, or None when nothing changed.

    A baseline poll is silent (the start summary already spoke). Newly issued
    alerts are announced most-severe first; an all-clear is announced once."""
    if update.is_baseline:
        return None
    if update.new_alerts:
        if len(update.new_alerts) == 1:
            a = update.new_alerts[0]
            where = f" for {a.area_description.split(';')[0].strip()}" if a.area_description else ""
            return f"New weather alert for {location_label}: {a.event}{where}. {a.headline}".strip()
        events = ", ".join(a.event for a in update.new_alerts)
        return (
            f"{len(update.new_alerts)} new weather alerts for {location_label}: {events}. "
            f"The most urgent is a {update.new_alerts[0].event}."
        )
    if update.all_cleared:
        return f"Weather alerts for {location_label} have cleared. No active alerts now."
    return None


# -- persistence --------------------------------------------------------------


def _store_path(data_dir: Path) -> Path:
    return data_dir / _STORE_NAME


def config_exists(data_dir: Path) -> bool:
    """Whether a monitor config has ever been written. Lets a caller tell a
    first run (no file -> sensible default) from a user who deliberately turned
    monitoring off (file present, enabled False)."""
    return _store_path(data_dir).exists()


_NOTIFIED_STORE = "weather_notified.json"


def _notified_path(data_dir: Path) -> Path:
    return data_dir / _NOTIFIED_STORE


def notified_ids_exist(data_dir: Path) -> bool:
    """Whether the notified-alerts record has ever been written (first-run flag
    for the headless background check, which has no in-memory session state)."""
    return _notified_path(data_dir).exists()


def load_notified_ids(data_dir: Path) -> set[str]:
    """The set of alert ids already surfaced to the user, persisted so a
    short-lived background check (and the live in-app watch) never re-announce
    the same alert across process boundaries."""
    import json

    try:
        raw = json.loads(_notified_path(data_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    if isinstance(raw, list):
        return {str(x) for x in raw}
    return set()


def save_notified_ids(data_dir: Path, ids: set[str]) -> None:
    """Persist the notified-alerts record atomically."""
    from quill.core.storage import write_json_atomic

    write_json_atomic(_notified_path(data_dir), sorted(ids))


def load_config(data_dir: Path) -> MonitorConfig:
    """Read the monitor config (absent or broken reads as disabled defaults)."""
    import math

    from quill.core.settings_recovery import keep_damaged, read_json_keeping

    # A file that is there but is not JSON is kept beside itself and said once;
    # the next save must not silently write defaults over it (#3932).
    raw = read_json_keeping(_store_path(data_dir), app="Quill Weather", what="alert watch settings")
    if not isinstance(raw, dict):
        if raw != {}:
            keep_damaged(_store_path(data_dir), app="Quill Weather", what="alert watch settings")
        return MonitorConfig()
    config = MonitorConfig()
    if isinstance(raw.get("enabled"), bool):
        config.enabled = raw["enabled"]
    if isinstance(raw.get("location_id"), str):
        config.location_id = raw["location_id"]
    raw_ids = raw.get("location_ids")
    if isinstance(raw_ids, list):
        config.location_ids = [str(x) for x in raw_ids if isinstance(x, str) and x.strip()]
    elif config.location_id:
        # Migrate a pre-multi-location config: the single watched place becomes
        # the first entry of the new list.
        config.location_ids = [config.location_id]
    # A number that is not finite (1e309, NaN) cannot become an int: it keeps
    # its default, the file is kept aside, and Quill Weather says so once it
    # is up -- the same recovery Weather Settings has (settings.load_settings).
    damaged = False
    for key in ("interval_minutes", "fast_interval_seconds"):
        value = raw.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        if not math.isfinite(value):
            damaged = True
            continue
        setattr(config, key, int(value))
    if isinstance(raw.get("fast_when_active"), bool):
        config.fast_when_active = raw["fast_when_active"]
    if damaged:
        from quill.core.settings_recovery import keep_damaged

        keep_damaged(_store_path(data_dir), app="Quill Weather", what="alert watch settings")
    raw_muted = raw.get("muted_ids")
    if isinstance(raw_muted, list):
        config.muted_ids = [str(x) for x in raw_muted if isinstance(x, str) and x.strip()]
    return config.normalized()


def save_config(data_dir: Path, config: MonitorConfig) -> None:
    """Persist the monitor config atomically."""
    from quill.core.storage import write_json_atomic

    config.normalized()
    write_json_atomic(
        _store_path(data_dir),
        {
            "enabled": config.enabled,
            "location_id": config.location_id,
            "location_ids": config.location_ids,
            "interval_minutes": config.interval_minutes,
            "fast_when_active": config.fast_when_active,
            "fast_interval_seconds": config.fast_interval_seconds,
            "muted_ids": config.muted_ids,
        },
    )
