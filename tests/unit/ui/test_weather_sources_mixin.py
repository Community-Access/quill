"""The Weather menu's source commands: each asks its source for the primary place
and says (or shows) the answer. The host's plumbing is faked, so no window and no
network are involved."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.weather import area_sources, data_feed_health
from quill.core.weather.models import WeatherLocation
from quill.core.weather.settings import WeatherSettings
from quill.ui import main_frame_weather_sources as mod

PLACE = WeatherLocation("Home", 38.95, -77.45, id="p1")


class Host(mod.WeatherSourcesMixin):
    def __init__(self, tmp: Path, *, blocked: bool = False) -> None:
        self.said: list[str] = []
        self.shown: list[tuple[str, str]] = []
        self._blocked = blocked
        self._tmp = tmp
        self._safe_mode = blocked
        self.health = data_feed_health.DataFeedHealth()

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        self.said.append(message)

    def _weather_data_dir(self) -> Any:  # type: ignore[override]
        return self._tmp

    def _weather_blocked_in_safe_mode(self) -> bool:
        return self._blocked

    def _weather_primary_place(self) -> tuple[Any, Any] | None:
        return PLACE, WeatherSettings()

    def _weather_in_background(self, name: str, work: Any, done: Any) -> None:
        done(work())

    def _weather_data_health(self) -> Any:
        return self.health

    def _weather_data_health_save(self) -> None:
        pass

    def _weather_show_text(self, title: str, text: str) -> None:
        self.shown.append((title, text))


def _answer(monkeypatch: pytest.MonkeyPatch, name: str, text: str, failed: bool = False) -> None:
    monkeypatch.setattr(
        area_sources, name, lambda *a, **k: area_sources.Spoken(text, failed), raising=True
    )


@pytest.mark.parametrize(
    ("handler", "source", "working"),
    [
        (lambda h: h.weather_right_now(), "right_now", "Getting the latest station reading"),
        (lambda h: h.weather_uv_index(), "uv_line", "Getting the UV index"),
        (lambda h: h.weather_severe_outlook(), "severe_outlook_text", "severe storm outlook"),
        (lambda h: h.weather_tropical_storms(), "storms_text", "tropical storms near Home"),
    ],
)
def test_each_spoken_command_says_what_its_source_answered(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, handler: Any, source: str, working: str
) -> None:
    host = Host(tmp_path)
    _answer(monkeypatch, source, "The answer.")
    handler(host)
    assert working.lower() in host.said[0].lower() and "Home" in " ".join(host.said)
    assert host.said[-1] == "The answer."


def test_the_comparison_command_asks_for_an_answer_even_on_an_ordinary_day(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = Host(tmp_path)
    seen: dict[str, Any] = {}

    def fake(loc: Any, settings: Any, ctx: Any, report: Any = None, **kw: Any) -> Any:
        seen.update(kw)
        return area_sources.Spoken("About as warm as usual.")

    monkeypatch.setattr(area_sources, "compared_with_usual", fake)
    monkeypatch.setattr(area_sources, "forecast_for", lambda *a, **k: None)
    host.weather_usual_temperature()
    assert seen == {"always": True} and host.said[-1] == "About as warm as usual."


def test_the_long_forecaster_texts_open_in_a_window_not_a_spoken_wall(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = Host(tmp_path)
    _answer(monkeypatch, "forecaster_text", "Area Forecast Discussion from LWX.\n\nKey messages.")
    host.weather_forecast_discussion()
    host.weather_hazard_outlook()
    assert [t for t, _ in host.shown] == ["Area Forecast Discussion", "Hazardous Weather Outlook"]


def test_a_forecaster_text_that_could_not_be_had_is_spoken_not_shown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = Host(tmp_path)
    _answer(monkeypatch, "forecaster_text", "Could not get this.\n\nTry again.", failed=True)
    host.weather_forecast_discussion()
    assert host.shown == [] and host.said[-1].startswith("Could not get this.")


def test_safe_mode_asks_nobody(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = Host(tmp_path, blocked=True)

    def never(*_a: Any, **_k: Any) -> Any:
        raise AssertionError("must not ask a service in Safe Mode")

    monkeypatch.setattr(area_sources, "right_now", never)
    host.weather_right_now()
    assert host.said == []


def test_an_unexpected_error_is_spoken_not_lost(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = Host(tmp_path)
    host._weather_in_background = lambda name, work, done: done(RuntimeError("boom"))  # type: ignore[method-assign]
    host.weather_uv_index()
    assert "could not get that" in host.said[-1].lower() and "boom" in host.said[-1]


def test_every_menu_row_has_a_handler_a_key_and_a_command() -> None:
    from quill.core.app_keymaps_weather import WEATHER_KEYMAPS

    for command_id, label, handler in mod.SOURCE_ROWS:
        assert hasattr(mod.WeatherSourcesMixin, handler)
        assert WEATHER_KEYMAPS[command_id] in label.replace("\t", " ")
