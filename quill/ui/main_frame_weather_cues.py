"""WeatherCuesMixin -- the alert cues of the Weather menu: Test Alert, the
system-tray toast, and the alert sound. Split from ``main_frame_weather`` (GATE-11)."""

from __future__ import annotations

from typing import Any

from quill.core.sound_events import SoundEvent


class WeatherCuesMixin:
    frame: Any
    _wx: Any
    #: Whether this host can play the NOAA station it finds; Quill Weather cannot (no radio
    #: engine), so it says "Find" where Radio and QUILL say "Listen".
    _NOAA_CAN_PLAY = True
    #: The Weather menu's title on the menu bar. Quill Weather, which has a
    #: Window menu on W, gives it A (GATE-14).
    _WEATHER_MENU_TITLE = "&Weather"

    def _announce(  # provided by host
        self, message: str, *, force: bool = False, sound: str = ""
    ) -> None: ...
    def _show_message_box(self, message: str, caption: str, style: int) -> int:
        return 0

    @staticmethod
    def _weather_data_dir() -> Any: ...

    # -- test alert (preview the whole experience) --------------------------

    def weather_test_alert(
        self, severity: str = "Severe", sounds: dict[str, str] | None = None
    ) -> None:
        """Weather > Test Alert: let the user preview exactly what a real alert
        does -- the sound and the Weather Alert window -- clearly marked as a
        TEST. Does not touch the network or the monitor's real state. Where no
        window can be shown, the spoken line, toast and message box stand in,
        as they do for a real alert."""
        headline = "This is a TEST of Quill Weather alerts. No action is needed."
        # 1) The sound cue (honoring the user's enable + custom-file choice, so
        #    the test reflects what they have actually configured).
        self._play_weather_alert_sound(severity, sounds)
        # The Weather Alert window, exactly as a real alert opens it (2026-12-01);
        # the screen reader reads its title and text, so nothing is spoken over it.
        opener = getattr(self, "_weather_open_alert_window", None)
        if opener is not None:
            from quill.core.weather import alert_text

            if opener([alert_text.sample_test_alert(severity)], "", test=True):
                from quill.ui.companion_cues import post_cue

                post_cue(SoundEvent.WEATHER_ALERT)
                return
        # No window here -- the fallback a real alert gets.
        # 2) Spoken, forced so it interrupts like a real urgent alert would,
        #    led by the same earcon a real new alert posts (#1302) -- the
        #    point of the preview is that it sounds exactly like the real thing.
        self._announce(
            f"Test weather alert. {headline}", force=True, sound=SoundEvent.WEATHER_ALERT
        )
        # 3) A system-tray toast, marked as a test.
        self._show_weather_toast(
            "[TEST] Weather alert", "This is a test of Quill Weather alerts. No action is needed."
        )
        # 4) The alert dialog, dismissable.
        body = (
            "TEST WEATHER ALERT\n\n"
            f"{headline}\n\n"
            f"Severity {severity}, urgency Expected, certainty Observed. (Sample values.)\n"
            "Area: your area (test).\n\n"
            "Instructions: This is only a test. When a real alert is issued, its official "
            "instructions appear here -- follow them.\n\n"
            "This preview shows how a real National Weather Service alert would be announced, "
            "sounded, shown in the system tray, and displayed. Select OK to dismiss it."
        )
        self._show_message_box(body, "Test Weather Alert", self._wx.OK | self._wx.ICON_INFORMATION)

    def _show_weather_toast(self, title: str, body: str) -> None:
        """Show a Windows notification-area toast (screen readers announce it).
        Best-effort; a toast failure never disrupts the rest of the alert."""
        from quill.ui.toast import show_toast

        show_toast(title, body, parent=self.frame, icon=self._wx.ICON_WARNING)

    def _play_weather_alert_sound(
        self, severity: str = "", sounds: dict[str, str] | None = None
    ) -> None:
        """Play the alert cue for a newly-issued alert, honoring the user's
        enable toggle and custom-sound choice. Best-effort; never raises."""
        from quill.core.weather import settings as settings_mod

        try:
            settings = settings_mod.load_settings(self._weather_data_dir())
            if not settings.alert_sound_enabled:
                return
            from quill.core.weather import alert_rules_store
            from quill.platform import alert_sound

            chosen = (
                sounds
                if sounds is not None
                else alert_rules_store.load_choices(self._weather_data_dir()).sounds
            )
            custom = chosen.get(severity)
            path = custom or settings.alert_sound_path
            alert_sound.play_alert_sound(path, settings.alert_sound_repeat)
        except Exception:  # noqa: BLE001 - a sound must never disrupt the alert
            pass
