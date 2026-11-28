"""Station readings and forecaster text, UV and usual temperatures, the severe
storm outlook and tropical storms, and how each says "could not reach" -- all
from recorded real responses, with no live network."""

from __future__ import annotations

import urllib.error
from datetime import UTC, date, datetime
from pathlib import Path

from quill.core.weather import (
    area_sources,
    data_feed_health,
    geo,
    nws_extra,
    open_meteo_extra,
    severe_outlook,
)
from quill.core.weather.models import DailyOutlook, WeatherLocation, WeatherReport
from quill.core.weather.settings import WeatherSettings
from quill.core.weather.source_cache import SourceCache
from tests.unit.core.weather_source_fixtures import FakeGet, load_json

DULLES = WeatherLocation("Dulles", 38.9531, -77.4565, id="p1")
NOW = datetime(2026, 11, 28, 18, 5, tzinfo=UTC)


def _nws_get(observation: object | None = None) -> FakeGet:
    return FakeGet({
        "https://api.weather.gov/points/": load_json("nws_points.json"),
        "https://api.weather.gov/gridpoints/": load_json("nws_stations.json"),
        "https://api.weather.gov/stations/": observation or load_json("nws_observation_kiad.json"),
        "https://api.weather.gov/products/types/AFD/": load_json("nws_afd_list.json"),
        "https://api.weather.gov/products/types/HWO/": load_json("nws_hwo_list.json"),
        "https://api.weather.gov/products/14cadb4a": load_json("nws_hwo_product.json"),
        "https://api.weather.gov/products/": load_json("nws_afd_product.json"),
    })


# -- station readings ------------------------------------------------------------------


def test_the_reading_is_a_natural_sentence_with_its_age() -> None:
    reading = nws_extra.latest_reading(*_pt(), cache=SourceCache(), get=_nws_get())
    sentence = nws_extra.reading_sentence(
        reading, WeatherSettings(), now=datetime(2026, 11, 28, 18, 5, tzinfo=UTC)
    )
    assert sentence.startswith("Right now at ")
    assert "57 degrees" in sentence and "clear" in sentence and "wind west" in sentence
    assert "miles per hour" in sentence
    assert "As of " in sentence, "a twenty minute old reading says when it was taken"


def test_a_fresh_reading_does_not_clutter_the_sentence_with_a_time() -> None:
    reading = nws_extra.latest_reading(*_pt(), cache=SourceCache(), get=_nws_get())
    sentence = nws_extra.reading_sentence(
        reading, WeatherSettings(), now=datetime(2026, 11, 28, 17, 50, tzinfo=UTC)
    )
    assert "As of" not in sentence


def test_null_fields_are_left_out_not_invented() -> None:
    data = load_json("nws_observation_kiad.json")
    for name in ("temperature", "windSpeed", "windDirection", "windGust", "relativeHumidity"):
        data["properties"][name] = {"unitCode": "wmoUnit:degC", "value": None}
    data["properties"]["textDescription"] = "Light Rain"
    reading = nws_extra.reading_from_json(
        data, station_name="Washington/Dulles International Airport"
    )
    sentence = nws_extra.reading_sentence(reading, WeatherSettings(), now=NOW)
    assert sentence.startswith("Right now at Dulles: light rain.")
    assert "degrees" not in sentence and "wind" not in sentence


def test_a_station_that_reports_nothing_says_so_without_calling_it_calm() -> None:
    data = load_json("nws_observation_kiad.json")
    for name in ("temperature", "windSpeed", "windDirection", "windGust", "relativeHumidity"):
        data["properties"][name] = {"value": None}
    data["properties"]["textDescription"] = ""
    sentence = nws_extra.reading_sentence(
        nws_extra.reading_from_json(data, station_name="Dulles Airport"), WeatherSettings(), now=NOW
    )
    assert "sent no readings" in sentence and "not the same as calm" in sentence


def test_the_first_nearby_station_with_a_temperature_wins() -> None:
    empty = load_json("nws_observation_kiad.json")
    empty["properties"]["temperature"] = {"unitCode": "wmoUnit:degC", "value": None}
    calls: list[str] = []
    good = load_json("nws_observation_kiad.json")

    def get(url: str, **_k: object) -> object:
        calls.append(url)
        if "/stations/" in url and "observations" in url:
            return empty if len([c for c in calls if "observations" in c]) == 1 else good
        return _nws_get()(url)

    reading = nws_extra.latest_reading(*_pt(), cache=SourceCache(), get=get)
    assert reading.temperature_c == 14 and len([c for c in calls if "observations" in c]) == 2


def test_celsius_and_metric_wind_follow_the_users_settings() -> None:
    reading = nws_extra.reading_from_json(
        load_json("nws_observation_kiad.json"), station_name="Dulles"
    )
    settings = WeatherSettings(temperature_unit="C", wind_unit="km/h")
    sentence = nws_extra.reading_sentence(
        reading, settings, now=datetime(2026, 11, 28, 17, 50, tzinfo=UTC)
    )
    assert "14 degrees" in sentence and "kilometers per hour" in sentence


def test_station_names_are_shortened_the_way_a_person_would_say_them() -> None:
    assert nws_extra.short_station_name("Washington/Dulles International Airport") == "Dulles"
    assert nws_extra.short_station_name("Frederick Municipal Airport") == "Frederick"
    assert nws_extra.short_station_name("") == ""


def test_station_readings_are_remembered_for_five_minutes() -> None:
    cache = SourceCache()
    get = _nws_get()
    nws_extra.latest_reading(*_pt(), cache=cache, get=get)
    first = len(get.calls)
    nws_extra.latest_reading(*_pt(), cache=cache, get=get)
    assert len(get.calls) == first


# -- forecaster text -------------------------------------------------------------------


def test_the_discussion_is_cleaned_for_speech() -> None:
    product = nws_extra.fetch_product(nws_extra.AFD, *_pt(), cache=SourceCache(), get=_nws_get())
    text = nws_extra.product_text(product)
    assert text.startswith("Area Forecast Discussion from the National Weather Service office LWX")
    assert "&&" not in text and "FXUS61" not in text
    assert "forecast precipitation amount" in text and "QPF" not in text
    assert "35-40 knots" in text
    assert "inches" in text, '0.25" becomes inches'
    assert "Key messages." in text and "\n\n" in text


def test_directions_are_expanded_only_where_they_are_directions() -> None:
    cleaned = nws_extra.clean_product_text("Winds from the NW at 10 kt. Omaha NE gets rain.")
    assert "from the northwest" in cleaned
    assert "Omaha NE" in cleaned, "NE after a city is Nebraska, not northeast"


def test_the_hazardous_weather_outlook_is_read_the_same_way() -> None:
    product = nws_extra.fetch_product(nws_extra.HWO, *_pt(), cache=SourceCache(), get=_nws_get())
    text = nws_extra.product_text(product)
    assert text.startswith("Hazardous Weather Outlook") and "No hazardous weather" in text


def test_an_office_with_no_product_says_so() -> None:
    empty = FakeGet({
        "https://api.weather.gov/points/": load_json("nws_points.json"),
        "https://api.weather.gov/products/types/": {"@graph": []},
    })
    product = nws_extra.fetch_product(nws_extra.AFD, *_pt(), cache=SourceCache(), get=empty)
    assert "not available" in nws_extra.product_text(product)


# -- UV and usual temperatures ---------------------------------------------------------


def _uv_day(peak: list[float], clear: list[float] | None = None) -> dict:
    hours = [f"2026-11-28T{h:02d}:00" for h in range(24)]
    values = [0.0] * 24
    for hour, value in zip(range(11, 11 + len(peak)), peak, strict=False):
        values[hour] = value
    clear_values = values if clear is None else [0.0] * 11 + clear + [0.0] * (24 - 11 - len(clear))
    return {"hourly": {"time": hours, "uv_index": values, "uv_index_clear_sky": clear_values}}


def test_uv_says_how_strong_and_when() -> None:
    uv = open_meteo_extra.uv_from_json(_uv_day([3.2, 6.1, 8.2, 7.9, 4.0]))
    assert uv is not None
    assert open_meteo_extra.uv_sentence(uv) == "UV 8, very high, from 11 AM to 4 PM."


def test_uv_mentions_a_clear_sky_only_when_it_would_matter() -> None:
    uv = open_meteo_extra.uv_from_json(_uv_day([2.0, 4.0, 5.0], clear=[3.0, 7.0, 9.0]))
    assert uv is not None
    text = open_meteo_extra.uv_sentence(uv)
    assert text.startswith("UV 5, moderate") and "Under a clear sky it would reach 9." in text


def test_a_low_uv_day_needs_no_sun_protection() -> None:
    uv = open_meteo_extra.uv_from_json(_uv_day([0.2, 0.75, 1.45, 2.0, 2.2]))
    assert uv is not None
    assert "low" in open_meteo_extra.uv_sentence(uv)
    assert "no sun protection" in open_meteo_extra.uv_sentence(uv)


def test_the_recorded_open_meteo_uv_reply_is_read() -> None:
    uv = open_meteo_extra.uv_from_json(load_json("open_meteo_uv.json"))
    assert uv is not None and uv.peak == 2.2
    assert open_meteo_extra.uv_from_json({"hourly": {}}) is None


def _year_record(high: float, low: float, years: int = 3) -> dict:
    days, maxima, minima = [], [], []
    for year in range(2020, 2020 + years):
        day = date(year, 1, 1)
        while day.year == year:
            days.append(day.isoformat())
            maxima.append(high)
            minima.append(low)
            day = date.fromordinal(day.toordinal() + 1)
    return {"daily": {"time": days, "temperature_2m_max": maxima, "temperature_2m_min": minima}}


def test_the_usual_temperatures_are_worked_out_once_per_place() -> None:
    cache = SourceCache()
    get = FakeGet({"https://archive-api.open-meteo.com/": _year_record(10.0, 2.0)})
    today = date(2026, 11, 28)
    first = open_meteo_extra.fetch_normals(38.95, -77.45, today, cache=cache, get=get)
    second = open_meteo_extra.fetch_normals(38.95, -77.45, today, cache=cache, get=get)
    assert first is not None and second is not None and len(get.calls) == 1
    assert first.for_day(today) == (10.0, 2.0)
    assert first.for_day(date(2024, 2, 29)) == (10.0, 2.0), "leap day has an entry"


def test_the_long_request_is_weighted_the_way_open_meteo_counts_it() -> None:
    seen: dict[str, int] = {}

    def get(url: str, *, weight: int = 1) -> dict:
        seen["weight"] = weight
        return _year_record(10.0, 2.0)

    open_meteo_extra.fetch_normals(1.0, 2.0, date(2026, 11, 28), cache=SourceCache(), get=get)
    assert seen["weight"] > 20


def test_warmer_or_colder_is_said_only_when_it_is_worth_saying() -> None:
    normals = open_meteo_extra.normals_from_json(_year_record(10.0, 2.0))
    today = date(2026, 11, 28)
    warmer = open_meteo_extra.compare_sentence(15.0, normals, today, fahrenheit=True)
    assert warmer == "Today is about 9 degrees warmer than usual for this date."
    colder = open_meteo_extra.compare_sentence(5.0, normals, today, fahrenheit=False)
    assert colder == "Today is about 5 degrees colder than usual for this date."
    assert open_meteo_extra.compare_sentence(11.0, normals, today, fahrenheit=True) == ""
    assert open_meteo_extra.compare_sentence(None, normals, today, fahrenheit=True) == ""
    assert open_meteo_extra.compare_sentence(15.0, None, today, fahrenheit=True) == ""


# -- the severe storm outlook ----------------------------------------------------------


def _inside(name: str, label: str) -> tuple[float, float]:
    data = load_json(name)
    shape = next(f for f in data["features"] if f["properties"]["LABEL"] == label)["geometry"]
    ring = shape["coordinates"][0][0]
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    for i in range(1, 80):
        for j in range(1, 80):
            lat = min(ys) + (max(ys) - min(ys)) * j / 80
            lon = min(xs) + (max(xs) - min(xs)) * i / 80
            if geo.geometry_contains(shape, lat, lon):
                return lat, lon
    raise AssertionError("no interior point")


def test_the_highest_category_that_holds_the_point_is_the_answer() -> None:
    lat, lon = _inside("spc_day2_cat.json", "MRGL")
    day = severe_outlook.category_at(load_json("spc_day2_cat.json"), lat, lon, 2)
    assert day.label == "MRGL" and day.level == 1
    nowhere = severe_outlook.category_at(load_json("spc_day2_cat.json"), 5.0, 5.0, 2)
    assert nowhere.label == "" and nowhere.level == -1


def test_the_outlook_is_worded_as_an_outlook_never_a_warning() -> None:
    lat, lon = _inside("spc_day2_cat.json", "MRGL")
    days = [
        severe_outlook.category_at(load_json(f"spc_day{d}_cat.json"), lat, lon, d)
        for d in (1, 2, 3)
    ]
    line = severe_outlook.summary_line(days)
    assert "Day 2: marginal risk of severe storms, level 1 of 5." in line
    assert "An outlook is not a warning." in line
    assert "warning" not in line.replace("not a warning", "").lower()
    full = severe_outlook.full_text(days)
    assert "Day 1" in full and "Day 3" in full


def test_general_thunderstorms_alone_are_not_mentioned_in_the_summary() -> None:
    lat, lon = _inside("spc_day1_cat.json", "TSTM")
    day = severe_outlook.category_at(load_json("spc_day1_cat.json"), lat, lon, 1)
    assert day.level == 0
    assert severe_outlook.summary_line([day]) == ""
    assert "general thunderstorms" in severe_outlook.day_sentence(day)


def test_the_levels_read_the_way_the_storm_prediction_center_numbers_them() -> None:
    sentences = {
        "SLGT": "Day 2: slight risk of severe storms, level 2 of 5.",
        "ENH": "Day 2: enhanced risk of severe storms, level 3 of 5.",
        "HIGH": "Day 2: high risk of severe storms, level 5 of 5.",
    }
    for label, expected in sentences.items():
        assert (
            severe_outlook.day_sentence(severe_outlook.DayOutlook(day=2, label=label)) == expected
        )


# -- tropical storms --------------------------------------------------------------------

MIAMI = (25.76, -80.19)


def test_an_active_storm_is_spoken_with_distance_and_direction() -> None:
    storms = severe_outlook.storms_from_json(load_json("nhc_current_storms_sample.json"))
    assert storms and storms[0].title == "Tropical Depression Gert"
    sentence = severe_outlook.storm_sentence(storms[0], *MIAMI)
    assert sentence.startswith("Tropical Depression Gert is 1,521 miles east of you")
    assert "moving west at 9 miles per hour" in sentence


def test_no_active_storms_is_silent_in_the_summary_and_plain_in_the_command() -> None:
    assert severe_outlook.storms_summary([], *MIAMI) == ""
    text = severe_outlook.storms_full_text([], *MIAMI)
    assert "lists no active tropical storms" in text


def test_a_distant_storm_is_left_out_of_the_summary_but_listed_by_the_command() -> None:
    storms = severe_outlook.storms_from_json(load_json("nhc_current_storms_sample.json"))
    anchorage = (61.2, -149.9)
    assert severe_outlook.storms_summary(storms, *anchorage) == ""
    listed = severe_outlook.storms_full_text(storms, *anchorage)
    assert "lists 4 active storms" in listed and "not for navigation" in listed
    near = severe_outlook.storms_summary(storms, 18.0, -62.0)
    assert near.startswith("Tropical Depression Gert is") and "National Hurricane Center" in near


# -- how each source says "could not reach", and keeps quiet outside its area -------------


def _pt() -> tuple[float, float]:
    return DULLES.latitude, DULLES.longitude


def _ctx(tmp_path: Path, **gets: object) -> area_sources.Context:
    return area_sources.Context(
        data_dir=tmp_path,
        cache=SourceCache(),
        health=data_feed_health.DataFeedHealth(),
        clock=lambda: 1_800_000_000.0,
        gets=gets,
    )


def test_a_source_that_cannot_be_reached_says_so_and_is_recorded(tmp_path: Path) -> None:
    down = FakeGet({"https://": urllib.error.URLError("offline")})
    ctx = _ctx(tmp_path, spc=down, nhc=down)
    outlook = area_sources.severe_outlook_text(DULLES, ctx, always=True)
    assert outlook.failed and "could not get this from the Storm Prediction Center" in outlook.text
    assert "not the same as no data" in outlook.text
    storms = area_sources.storms_text(DULLES, WeatherSettings(), ctx, always=False)
    assert storms.failed and "National Hurricane Center" in storms.text
    assert ctx.health is not None
    assert ctx.health.tracker.places["spc_outlook"].consecutive_failures == 1
    assert ctx.health.tracker.places["nhc_storms"].consecutive_failures == 1


def test_places_outside_a_sources_area_never_ask_it_and_say_nothing(tmp_path: Path) -> None:
    never = FakeGet({})
    ctx = _ctx(tmp_path, spc=never, nhc=never, nws=never)
    bergen = WeatherLocation("Bergen", 60.39, 5.32)
    assert area_sources.severe_outlook_text(bergen, ctx, always=False).text == ""
    assert area_sources.storms_text(bergen, WeatherSettings(), ctx, always=False).text == ""
    assert never.calls == []
    assert (
        "covers the United States"
        in area_sources.severe_outlook_text(bergen, ctx, always=True).text
    )
    assert "National Weather Service" in area_sources.right_now(bergen, WeatherSettings(), ctx).text
    assert never.calls == []


def test_weather_now_lines_carry_only_what_has_something_to_say(tmp_path: Path) -> None:
    lat, lon = _inside("spc_day2_cat.json", "MRGL")
    place = WeatherLocation("Somewhere", lat, lon)
    quiet_storms = load_json("nhc_current_storms_empty.json")
    uv = _uv_day([3.2, 6.1, 8.2, 7.9, 4.0])
    normals = _year_record(10.0, 2.0)
    ctx = _ctx(
        tmp_path,
        uv=FakeGet({"https://air-quality-api.open-meteo.com/": uv}),
        normals=FakeGet({"https://archive-api.open-meteo.com/": normals}),
        spc=FakeGet({
            f"https://www.spc.noaa.gov/products/outlook/day{d}otlk": load_json(
                f"spc_day{d}_cat.json"
            )
            for d in (1, 2, 3)
        }),
        nhc=FakeGet({"https://www.nhc.noaa.gov/": quiet_storms}),
    )
    report = WeatherReport(
        location=place,
        daily=[DailyOutlook("2026-11-28", "Saturday", 59, 40, "F", "Sunny")],
    )
    lines = area_sources.report_lines(
        place, WeatherSettings(), ctx, report, today=date(2026, 11, 28)
    )
    text = " ".join(lines)
    assert "UV 8, very high" in text
    assert "warmer than usual" in text
    assert "Severe storm outlook:" in text and "An outlook is not a warning." in text
    assert "Hurricane" not in text and "Tropical" not in text


def test_the_command_for_the_comparison_always_answers(tmp_path: Path) -> None:
    ctx = _ctx(
        tmp_path, normals=FakeGet({"https://archive-api.open-meteo.com/": _year_record(10.0, 2.0)})
    )
    report = WeatherReport(
        location=DULLES, daily=[DailyOutlook("2026-11-28", "Saturday", 50, 40, "F", "Sunny")]
    )
    spoken = area_sources.compared_with_usual(
        DULLES, WeatherSettings(), ctx, report, today=date(2026, 11, 28), always=True
    )
    assert (
        "about as warm as usual" in spoken.text and "usual high for this date is 50" in spoken.text
    )
    unknown = area_sources.compared_with_usual(
        DULLES, WeatherSettings(), ctx, None, today=date(2026, 11, 28), always=True
    )
    assert "could not be had" in unknown.text
