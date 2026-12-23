"""Family messages for the running app: who hears what, and what is still to say."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from quill.core.notifications import load_notifications
from quill.core.quillville.catalog import NewsItem
from quill.core.quillville.messages import (
    Audience,
    MessageState,
    for_audience,
    is_message_target,
    load_messages,
    load_state,
    mark,
    message_id_from_target,
    plan_arrivals,
    record_arrivals,
    target_for,
    unseen,
)
from quill.core.quillville.news_schema import MessageTarget

_DAY = date(2026, 12, 22)


def _item(news_id: str, **kw: object) -> NewsItem:
    base: dict[str, object] = {"date": "2026-12-20", "title": news_id.title()}
    base.update(kw)
    return NewsItem(id=news_id, **base)  # type: ignore[arg-type]


def _weather(version: str = "3.0.1", channel: str = "stable", edition: str = "installed"):
    return Audience("weather", {"weather": version}, {"weather": channel}, edition)


def test_untargeted_news_reaches_every_app() -> None:
    items = [_item("a")]
    assert for_audience(items, _weather(), on=_DAY) == items
    assert for_audience(items, Audience("radio", {"radio": "4.0.0"}), on=_DAY) == items


def test_each_surface_hears_only_what_was_tagged_for_it() -> None:
    legacy = _item("legacy")  # written before show_in: Family News only
    both = _item("both", show_in=("quillville", "family_news"))
    town_only = _item("town", show_in=("quillville",))
    items = [legacy, both, town_only]
    assert for_audience(items, _weather(), on=_DAY, surface="quillville") == [both, town_only]
    assert for_audience(items, _weather(), on=_DAY, surface="family_news") == [legacy, both]
    # Without a surface, everything aimed here (the older behaviour).
    assert for_audience(items, _weather(), on=_DAY) == items


def test_the_built_in_messages_are_all_legacy_and_none_reaches_quillville() -> None:
    """At launch no message written before QuillVille is shown in it (2026-12-23)."""
    from quill.core.quillville.builtin import load_news

    town = Audience("quillville", {"quillville": "1.0.0", "weather": "3.0.1"})
    legacy = [item for item in load_news() if item.show_in == ("family_news",)]
    assert legacy, "the three messages from before show_in are still there"
    shown = {item.id for item in for_audience(load_news(), town, on=_DAY, surface="quillville")}
    assert shown.isdisjoint(item.id for item in legacy)


def test_app_targeting() -> None:
    item = _item("w", target=MessageTarget(apps=("weather",)))
    assert for_audience([item], _weather(), on=_DAY) == [item]
    assert for_audience([item], Audience("radio", {"radio": "4.0.0"}), on=_DAY) == []
    # QuillVille hears it when Weather is installed.
    town = Audience("quillville", {"quillville": "1.0.0", "weather": "3.0.1"})
    assert for_audience([item], town, on=_DAY) == [item]


def test_version_range_is_from_inclusive_below_exclusive() -> None:
    item = _item(
        "v",
        target=MessageTarget(apps=("weather",), version_from="3.0.0", version_below="3.1.1"),
    )
    assert for_audience([item], _weather("3.0.0"), on=_DAY)
    assert for_audience([item], _weather("3.1.0+4"), on=_DAY)
    assert not for_audience([item], _weather("3.1.1"), on=_DAY)
    assert not for_audience([item], _weather("2.9.9"), on=_DAY)
    assert not for_audience([item], _weather(""), on=_DAY)


def test_channel_and_edition() -> None:
    beta = _item("b", target=MessageTarget(channels=("beta",)))
    portable = _item("p", target=MessageTarget(editions=("portable",)))
    assert not for_audience([beta], _weather(), on=_DAY)
    assert for_audience([beta], _weather(channel="beta"), on=_DAY)
    assert not for_audience([portable], _weather(), on=_DAY)
    assert for_audience([portable], _weather(edition="portable"), on=_DAY)


def test_dates_are_inclusive() -> None:
    item = _item("d", starts="2026-12-22", ends="2026-12-31")
    assert for_audience([item], _weather(), on=date(2026, 12, 22))
    assert for_audience([item], _weather(), on=date(2026, 12, 31))
    assert not for_audience([item], _weather(), on=date(2026, 12, 21))
    assert not for_audience([item], _weather(), on=date(2027, 1, 1))


def test_arrivals_show_notices_once_urgent_first() -> None:
    news = _item("news", date="2026-12-21")
    notice = _item("notice", kind="notice", ends="2027-01-31", date="2026-12-21")
    urgent = _item("urgent", kind="urgent", ends="2027-01-31", date="2026-12-01")
    plan = plan_arrivals([news, notice, urgent], _weather(), MessageState(), on=_DAY)
    assert [m.id for m in plan.to_show] == ["urgent", "notice"]
    assert [m.id for m in plan.to_toast] == ["urgent"]
    assert {m.id for m in plan.to_record} == {"news", "notice", "urgent"}
    done = MessageState(seen=["urgent", "notice"], toasted=["urgent"], recorded=["news"])
    plan = plan_arrivals([news, notice, urgent], _weather(), done, on=_DAY)
    assert plan.to_show == () and plan.to_toast == ()
    assert {m.id for m in plan.to_record} == {"notice", "urgent"}


def test_old_news_is_not_recorded_on_a_first_run() -> None:
    old = _item("old", date="2026-10-01")
    plan = plan_arrivals([old], _weather(), MessageState(), on=_DAY)
    assert plan.to_record == ()


def test_unseen_counts_every_kind_for_this_audience_until_it_is_seen() -> None:
    news = _item("news", date="2026-12-21")
    notice = _item("notice", kind="notice", ends="2027-01-31", date="2026-12-21")
    old_news = _item("old", date="2026-10-01")  # older than a month: never new
    old_urgent = _item("urgent", kind="urgent", ends="2027-01-31", date="2026-10-01")
    radio_only = _item("radio", target=MessageTarget(apps=("radio",)))
    items = [news, notice, old_news, old_urgent, radio_only]
    fresh = unseen(items, _weather(), MessageState(), on=_DAY)
    assert [m.id for m in fresh] == ["news", "notice", "urgent"]
    # Shown, read or toasted elsewhere: only *seen* takes a message off the count.
    done = MessageState(seen=["news", "urgent"], toasted=["notice"], recorded=["notice"])
    assert [m.id for m in unseen(items, _weather(), done, on=_DAY)] == ["notice"]


def test_seen_in_one_place_is_seen_everywhere(tmp_path: Path) -> None:
    path = tmp_path / "family" / "quillville-messages.json"
    mark(seen=["a"], path=path)
    mark(seen=["b"], toasted=["b"], path=path)  # a second app, re-reading first
    state = load_state(path)
    assert state.seen == ["a", "b"] and state.toasted == ["b"]
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == 1


def test_a_damaged_state_file_is_a_fresh_start(tmp_path: Path) -> None:
    path = tmp_path / "quillville-messages.json"
    path.write_text("{not json", encoding="utf-8")
    assert load_state(path) == MessageState()
    path.write_text(json.dumps({"seen": "nope", "toasted": [1, "ok"]}), encoding="utf-8")
    assert load_state(path) == MessageState(toasted=["ok"])


def test_recording_writes_the_notifications_list_once(tmp_path: Path) -> None:
    notes = tmp_path / "notifications.json"
    state = tmp_path / "state.json"
    item = _item("urgent", kind="urgent", ends="2027-01-31", summary="Do this.")
    assert record_arrivals([item], notifications=notes, state=state) == 1
    assert record_arrivals([item], notifications=notes, state=state) == 0
    [entry] = load_notifications(path=notes)
    assert entry.category == "urgent" and entry.app == "QuillVille"
    assert entry.title == "Urgent" and entry.body == "Do this."
    assert is_message_target(entry.target)
    assert message_id_from_target(entry.target) == "urgent"
    assert target_for(item) == entry.target


def test_unsigned_cache_is_ignored(tmp_path: Path) -> None:
    """Signed or silent: an edited cache never adds a message."""
    from quill.core.quillville.builtin import load_news
    from quill.core.quillville.signature import CACHE_FILE

    forged = {
        "schema": 1,
        "apps": [],
        "news": [{"id": "forged", "date": "2026-12-22", "title": "Forged", "kind": "urgent"}],
    }
    (tmp_path / CACHE_FILE).write_text(json.dumps(forged), encoding="utf-8")
    ids = {item.id for item in load_messages(tmp_path)}
    assert "forged" not in ids
    assert ids == {item.id for item in load_news()}


def test_remind_me_later_shows_a_message_at_most_twice(tmp_path: Path) -> None:
    from quill.core.quillville.messages import remind_later

    state = tmp_path / "state.json"
    assert remind_later("m", path=state) is True  # once more, next time
    assert load_state(state).deferred == ["m"] and load_state(state).seen == []
    assert remind_later("m", path=state) is False  # that was its last showing
    assert load_state(state).seen == ["m"]


def test_a_tip_is_listed_but_never_counted_recorded_toasted_or_shown() -> None:
    """A tip is for reading when somebody looks: it never asks for attention."""
    tip = _item("tip", kind="tip", date="2026-12-21")
    news = _item("news", date="2026-12-21")
    items = [tip, news]
    assert for_audience(items, _weather(), on=_DAY) == items  # listed, like news
    assert [m.id for m in unseen(items, _weather(), MessageState(), on=_DAY)] == ["news"]
    plan = plan_arrivals(items, _weather(), MessageState(), on=_DAY)
    assert [m.id for m in plan.to_record] == ["news"]
    assert plan.to_toast == () and plan.to_show == ()
