"""Opening saved podcast data with unavailable timestamps or filter values."""

import json

import pytest

from quill.core.podcasts import episode_notes, subscriptions
from quill.core.podcasts.models_filters import EpisodeFilterConfiguration, EpisodeFilterRule


@pytest.mark.parametrize("position", [float("inf"), float("-inf"), float("nan")])
def test_open_and_append_keep_note_text_and_other_positions(tmp_path, monkeypatch, position):
    path = tmp_path / "episode-notes.json"
    monkeypatch.setattr(episode_notes, "episode_notes_path", lambda: path)
    original = {
        "note_id": "opening",
        "show_id": "one",
        "episode_guid": "e",
        "position_ms": position,
        "text": "Remember the guest",
        "future": 15,
    }
    later = {**original, "note_id": "later", "text": "Closing theme", "position_ms": 4210}
    path.write_text(json.dumps([later, original]), encoding="utf-8")
    before = path.read_bytes()
    opened = episode_notes.notes_for_episode(episode_notes.load_episode_notes(), "one", "e")
    assert path.read_bytes() == before
    assert [(n.text, n.position_ms) for n in opened] == [
        ("Remember the guest", 0),
        ("Closing theme", 4210),
    ]
    episode_notes.add_episode_note("one", "e", 50, "Start")
    assert [n.text for n in episode_notes.load_episode_notes()] == [
        "Closing theme",
        "Remember the guest",
        "Start",
    ]
    assert json.loads(path.read_text(encoding="utf-8"))[1]["future"] == 15


@pytest.mark.parametrize("number", [float("inf"), "inf", float("nan"), "-Infinity"])
def test_reopening_shared_filter_keeps_the_rule_and_show(tmp_path, number):
    path = tmp_path / "podcasts_library.json"
    config = EpisodeFilterConfiguration(
        rules=[EpisodeFilterRule(name="Brief", min_duration_minutes=5)]
    )
    saved = config.to_dict()
    saved["rules"][0]["min_duration_minutes"] = number
    show = {"id": "one", "title": "Show", "feed_url": "https://example.org/feed"}
    path.write_text(
        json.dumps({"shows": [show], "episode_filters": {"one": saved}}), encoding="utf-8"
    )
    before = path.read_bytes()
    library = subscriptions.load_library(tmp_path, strict=True)
    assert path.read_bytes() == before
    assert library.find_show("one").title == "Show"
    rule = library.episode_filters["one"].rules[0]
    assert rule.name == "Brief" and rule.min_duration_minutes == 0
