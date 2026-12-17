from dataclasses import replace

from quill.core.weather.alert_revisions import nws_references, summarize_revisions
from quill.core.weather.models import WeatherAlert

OLD = WeatherAlert(
    "one",
    "Flood Warning",
    ends="2026-07-04T13:00:00-07:00",
    expires="2026-07-04T13:00:00-07:00",
    sent="2026-07-04T12:00:00-07:00",
)
NEW = replace(OLD, id="two", references=("one",), sent="2026-07-04T12:15:00-07:00")


def test_extension_is_based_on_hazard_end_not_cap_expiry():
    extended = replace(NEW, ends="2026-07-04T15:00:00-07:00")
    assert (
        "Extended until July 04 at 03:00 PM MST."
        in summarize_revisions(
            [OLD],
            [extended],
            "America/Phoenix",
        )["two"]
    )
    assert not summarize_revisions([OLD], [replace(NEW, expires=extended.ends)])


def test_baselines_unrelated_events_and_duplicates_are_silent():
    shortened = replace(NEW, ends="2026-07-04T12:45:00-07:00")
    assert not summarize_revisions([], [shortened])
    assert not summarize_revisions([OLD], [])
    assert not summarize_revisions([OLD], [replace(shortened, references=())])
    assert not summarize_revisions([OLD], [replace(shortened, event="Tornado Warning")])
    assert not summarize_revisions([shortened], [shortened])


def test_full_url_reference_and_instruction_change():
    updated = replace(
        NEW,
        references=("https://api.weather.gov/alerts/one",),
        instruction="Move to higher ground.",
    )
    assert summarize_revisions([OLD], [updated]) == {
        "two": "Alert update: Official instructions changed.",
    }
    assert not summarize_revisions([OLD], [replace(updated, sent=OLD.sent)])


def test_nws_reference_objects_use_identifier():
    assert nws_references([{"identifier": "one"}, {"@id": "other"}, None]) == ("one",)
    assert nws_references("one") == ()
