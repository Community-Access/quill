"""WeatherWatchMixin -- one poll round of the alert watch, and how it tells you.

Split from ``main_frame_weather`` (GATE-11) when the start of the watch learned
to deliver alerts nobody had been told about (2026-12-01). Reported that day:
Quill Weather started at 06:24 while a Wind Advisory had been in effect since
02:16, and the user got no notice. The first poll is a baseline; its alerts
became a count in one line ("1 active alert right now") with no event name, no
sound and no window, spoken while the main window was opening -- so the screen
reader talked over it -- and the alert was then recorded as told.

Now the baseline asks ``monitor.load_notified_ids`` (read before this session
overwrites it) which active alerts were told in an earlier session:

* an alert **never told** is delivered exactly like a newly issued one -- the
  sound and the Weather Alert window (``quill/ui/weather/alert_window.py``);
* an alert **already told** is *named* in the start summary ("Active: Wind
  Advisory until 11 AM Wednesday") instead of counted;
* and the summary waits: about a second and a half, so the main window's own
  focus is announced first, and then until the alert window is closed, so it
  never talks over the alert being read.

The user's alert choices, Settings filters, quiet hours and silenced places
still decide everything, through ``alert_delivery.plan_poll``.
"""

from __future__ import annotations

import logging
import time
from typing import Any

_log = logging.getLogger(__name__)

#: The start summary waits this long after the round ends, so the main window's
#: title and focused control are announced first.
SUMMARY_DELAY_MS = 1500
#: After an alert window closes, a held summary waits for focus to land back.
SUMMARY_AFTER_CLOSE_MS = 800
#: How long after opening the alert window to check it actually came to the front.
FOCUS_CHECK_MS = 700
#: A summary held longer than this (an alert window left open) is dropped:
#: "Weather monitoring on ..." an hour late tells nobody anything.
SUMMARY_STALE_SECONDS = 60


class WeatherWatchMixin:
    frame: Any
    _wx: Any
    _safe_mode: bool
    _task_manager: Any

    def _announce(  # provided by host
        self, message: str, *, force: bool = False, sound: str = ""
    ) -> None: ...

    # -- the round -------------------------------------------------------------------

    def _on_weather_monitor_timer(self, _event: object) -> None:
        self._weather_monitor_poll()

    def _schedule_next_monitor_poll(self, has_active_alerts: bool) -> None:
        """Arm the one-shot timer for the next poll, tightening the cadence when
        an alert is active (severe-weather mode)."""
        timer = getattr(self, "_weather_monitor_timer", None)
        config = getattr(self, "_weather_monitor_config", None)
        if timer is None or config is None:
            return  # monitoring was stopped
        timer.StartOnce(self._weather_poll_seconds(config, has_active_alerts) * 1000)  # type: ignore[attr-defined]

    def _weather_monitor_poll(self) -> None:
        locations = getattr(self, "_weather_monitor_locations", [])
        if not locations or getattr(self, "_weather_monitor_paused", False):
            return
        from quill.core.weather import alert_source_registry, alert_sources

        locations = self._weather_locations_to_poll(locations)  # type: ignore[attr-defined]
        if not locations:
            self._schedule_next_monitor_poll(False)
            return
        # One round = one fetch per watched location. The round-pending counter
        # lets the last poll to return arm the next tick exactly once (so N
        # locations never spawn N overlapping timers).
        self._weather_monitor_round_pending = len(locations)
        self._weather_monitor_round_active = False

        def _make_work(loc: Any) -> Any:
            def _work(**_kwargs: Any) -> object:
                try:
                    found = alert_sources.fetch_alerts(
                        loc.latitude,
                        loc.longitude,
                        safe_mode=self._safe_mode,
                        data_dir=self._weather_data_dir(),  # type: ignore[attr-defined]
                        zone=getattr(loc, "zone_id", ""),
                    )
                    return alert_source_registry.merge_into(found)  # Quillins' too (#3933)
                except Exception as exc:  # noqa: BLE001 - a missed poll, never the end
                    return exc

            return _work

        run = getattr(self, "_weather_monitor_run", 0)
        for location in locations:
            loc = location

            def _ok(_op: str, result: object, loc: Any = loc) -> None:
                self._wx.CallAfter(self._weather_monitor_poll_done, loc, result, run)

            # A failure still completes the round, or the next tick is never armed.
            self._task_manager.submit(
                "weather-monitor", _make_work(loc), on_success=_ok, on_failure=_ok
            )

    def _weather_monitor_poll_done(
        self, location: Any, result: object, run: int | None = None
    ) -> None:
        from quill.core.weather import alert_text, monitor

        if run is not None and run != getattr(self, "_weather_monitor_run", 0):
            return  # from a run since stopped or restarted: not this round's (#3833)

        states = getattr(self, "_weather_monitor_states", {})
        state = states.get(getattr(location, "id", None))
        if state is None:
            return  # monitoring was stopped/reconfigured while the poll was in flight
        if getattr(self, "_weather_monitor_paused", False):
            return  # paused mid-flight: stay quiet, do not re-arm
        try:
            # A failure is *never* an empty answer: it is recorded as a failure and
            # leaves the last known alerts alone, so no all-clear is spoken.
            handled = self._weather_handle_poll(location, result, state)  # type: ignore[attr-defined]
            if handled is None:
                return  # a missed poll, never the end; try again next tick
            update, plan = handled
            # Persist the union of every watched place's seen ids, so the
            # OS-scheduled background check never re-toasts an alert this window
            # already spoke (alert ids are globally unique across locations).
            seen: set[str] = set()
            for st in states.values():
                seen |= st.known_alert_ids
            monitor.save_notified_ids(self._weather_data_dir(), seen)  # type: ignore[attr-defined]
            if result:
                self._weather_monitor_round_active = True
            if update.is_baseline:
                # Each place's baseline: how many alerts it has that the user chose
                # to hear about, and their names; the combined "monitoring on"
                # line speaks once, when the last place lands.
                self._weather_monitor_baseline_counts[location.label] = plan.active_told
                self._weather_baseline_named()[location.label] = alert_text.named_phrases(
                    plan.told_alerts
                )
                self._weather_monitor_hidden += len(plan.hidden)
                # Told now: another place's baseline must not deliver it again.
                self._weather_told_before().update(d.alert.id for d in plan.sounds)
            # Alerts never told (baseline) and new ones (later polls) alike.
            self._weather_deliver(location, update, plan)  # type: ignore[attr-defined]
        finally:
            self._weather_monitor_round_pending -= 1
            if self._weather_monitor_round_pending <= 0:
                self._finish_weather_monitor_round()

    def _weather_baseline_named(self) -> dict[str, list[str]]:
        named = getattr(self, "_weather_monitor_baseline_named", None)
        if named is None:
            named = {}
            self._weather_monitor_baseline_named = named
        return named

    def _finish_weather_monitor_round(self) -> None:
        """Called once per poll round after every location has returned: say the
        one-time combined baseline summary (if this was the start round) and arm
        the next tick with a single timer."""
        from quill.core.weather import monitor

        config = getattr(self, "_weather_monitor_config", None)
        counts = self._weather_monitor_baseline_counts
        failed = dict(self._weather_monitor_unchecked)
        if (counts or failed) and config is not None:
            # Every place answered or failed its first check -> the start round.
            # Say it once; a place that could not be checked is never counted clear.
            notes = self._weather_health_unchecked_notes(failed) if failed else None  # type: ignore[attr-defined]
            named = self._weather_baseline_named()
            summary = monitor.start_summary_multi(
                dict(counts), config, notes, hidden=self._weather_monitor_hidden, named=dict(named)
            )
            self._weather_say_start_summary(summary + self._weather_not_watched_note())  # type: ignore[attr-defined]
            self._weather_monitor_hidden = 0
            self._weather_monitor_baseline_counts = {}
            named.clear()
            self._weather_monitor_unchecked = {}
        self._weather_health_round_end()  # type: ignore[attr-defined]
        self._schedule_next_monitor_poll(self._weather_monitor_round_active)

    # -- the start summary, said after the window and any alert ------------------------

    def _weather_say_start_summary(self, text: str) -> None:
        """Say the start summary a moment from now (the main window's focus is
        announced first), or when the alert window closes if one is open then.
        A timer, not the window's first idle, so it is said from the tray too."""
        self._weather_pending_summary = text
        self._weather_pending_summary_at = time.monotonic()
        call_later = getattr(getattr(self, "_wx", None), "CallLater", None)
        if call_later is None:
            self._weather_flush_start_summary()
            return
        try:
            call_later(SUMMARY_DELAY_MS, self._weather_flush_start_summary)
        except Exception:  # noqa: BLE001 - no event loop: say it now rather than never
            self._weather_flush_start_summary()

    def _weather_flush_start_summary(self) -> None:
        if self._weather_alert_window_open():
            return  # said when the alert window closes (_weather_alert_window_closed)
        text = getattr(self, "_weather_pending_summary", "")
        self._weather_pending_summary = ""
        held = time.monotonic() - getattr(self, "_weather_pending_summary_at", 0.0)
        if text and held <= SUMMARY_STALE_SECONDS:
            self._announce(text)

    # -- the alert window --------------------------------------------------------------

    def _weather_alert_window_open(self) -> bool:
        window = getattr(self, "_weather_alert_window", None)
        return window is not None and window.alive

    def _weather_open_alert_window(
        self, alerts: list[Any], place: str, *, test: bool = False, interrupt: bool = False
    ) -> bool:
        """Show *alerts* in the one Weather Alert window and bring it to the front.

        False when no window can be shown here (no wx, no display, a failure):
        the caller then falls back to the toast and the spoken line, so an alert
        is never lost to a window that did not open."""
        wx = getattr(self, "_wx", None)
        if not alerts or getattr(wx, "Frame", None) is None:
            return False
        try:
            from quill.ui.weather.alert_window import WeatherAlertWindow

            window = getattr(self, "_weather_alert_window", None)
            if window is None or not window.alive:
                window = WeatherAlertWindow(
                    wx,
                    announce=self._announce,
                    on_closed=self._weather_alert_window_closed,
                    owner=getattr(self, "frame", None),
                )
                self._weather_alert_window = window
            batch = window.in_first_batch()
            fresh = window.add(alerts, place, test=test)
            window.present(newer=None if batch else fresh, interrupt=interrupt)
        except Exception:  # noqa: BLE001 - fall back to the toast, never lose the alert
            _log.warning("could not show the weather alert window", exc_info=True)
            return False
        try:
            wx.CallLater(
                FOCUS_CHECK_MS, self._weather_alert_focus_check, alerts[0], place, test, interrupt
            )
        except Exception:  # noqa: BLE001 - no event loop (tests): nothing to check
            pass
        return True

    def _weather_alert_focus_check(
        self, alert: Any, place: str, test: bool = False, interrupt: bool = False
    ) -> None:
        """When Windows refused the window the foreground, nothing announces it:
        say so once, and show the toast too, so the alert is not sitting unseen
        behind another program and is in Windows' notification history."""
        window = getattr(self, "_weather_alert_window", None)
        if window is None or not window.alive or window.is_active():
            return
        if test:
            said = "Test weather alert."
        elif place:
            said = f"Weather alert for {place}: {alert.event}."
        else:
            said = f"Weather alert: {alert.event}."
        self._announce(
            f"{said} Its window is open behind this one; press Alt+Tab to find Weather Alert.",
            force=interrupt,
        )
        if not test:
            toast = getattr(self, "_show_weather_toast", None)
            if toast is not None:
                toast(
                    f"Weather alert: {alert.event}",
                    alert.headline or f"A {alert.event} is in effect for {place}.",
                )

    def _weather_alert_window_closed(self) -> None:
        self._weather_alert_window = None
        if getattr(self, "_weather_pending_summary", ""):
            call_later = getattr(getattr(self, "_wx", None), "CallLater", None)
            if call_later is None:
                self._weather_flush_start_summary()
            else:
                call_later(SUMMARY_AFTER_CLOSE_MS, self._weather_flush_start_summary)
