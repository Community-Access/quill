"""A search that finds nothing is tried once more without The, A or An (#5317)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.radio import federated_browse
from quill.core.radio.browse_nodes import leaf
from quill.core.radio.models import RadioStation
from quill.core.radio.search_article import without_article
from quill.ui.radio import browse_search_all, search_fanout

_RIDE = RadioStation(name="Ride Radio", stream_url="https://example.com/ride")


@pytest.mark.parametrize(
    ("typed", "shorter"),
    [
        ("The Ride Radio", "Ride Radio"),
        ("the   ride", "ride"),
        ("A Jazz Station", "Jazz Station"),
        ("AN Oldies Hour", "Oldies Hour"),
        ("The", ""),
        ("a ", ""),
        ("Theatre Radio", ""),
        ("Radio The Hague", ""),
        ("", ""),
    ],
)
def test_only_a_leading_article_followed_by_a_name_is_dropped(typed: str, shorter: str) -> None:
    assert without_article(typed) == shorter


def _fanout(monkeypatch, listed: str):
    asked: list[str] = []

    def run_search(_host, *, name, **_rest):
        asked.append(name)
        return ([_RIDE], []) if name == listed else ([], [])

    monkeypatch.setattr(search_fanout, "run_search", run_search)
    return asked


def _search(host, name: str):
    return search_fanout.run_search_or_shorter(host, name=name, tag="", country="", limit=5)


def test_search_stations_shows_the_shorter_name_and_says_so_once(monkeypatch) -> None:
    asked = _fanout(monkeypatch, "Ride Radio")
    host = SimpleNamespace()
    assert _search(host, "The Ride Radio") == ([_RIDE], [])
    assert asked == ["The Ride Radio", "Ride Radio"]
    # More Stations pages the name that matched.
    assert search_fanout.answered_query(host, "The Ride Radio") == "Ride Radio"
    assert search_fanout.with_note(host, "1 station found.") == (
        "Nothing matched The Ride Radio; showing results for Ride Radio. 1 station found."
    )


@pytest.mark.parametrize("typed", ["The Ride Radio", "Ride Radio", "The"])
def test_no_second_search_when_it_is_not_needed(monkeypatch, typed: str) -> None:
    asked = _fanout(monkeypatch, typed)
    host = SimpleNamespace()
    _search(host, typed)
    assert asked == [typed]
    assert search_fanout.answered_query(host, typed) == typed
    assert search_fanout.with_note(host, "said") == "said"


def test_nothing_either_way_keeps_what_was_typed(monkeypatch) -> None:
    _fanout(monkeypatch, "something else")
    host = SimpleNamespace()
    assert _search(host, "The Ride Radio") == ([], [])
    assert search_fanout.answered_query(host, "The Ride Radio") == "The Ride Radio"
    assert search_fanout.with_note(host, "said") == "said"


def test_search_all_sources_does_the_same(monkeypatch) -> None:
    asked: list[str] = []
    shown: list[tuple] = []

    def everything(query, **_kwargs):
        asked.append(query)
        rows = [leaf(_RIDE)] if query == "Ride Radio" else []
        return federated_browse.FederatedBrowse(rows=rows)

    monkeypatch.setattr(federated_browse, "search_everything", everything)
    monkeypatch.setattr(
        "quill.ui.radio.station_lookup_lane.prepend_to_federated",
        lambda _host, _query, found, **_kwargs: found,
    )
    monkeypatch.setattr(browse_search_all.browse_feedback, "start_search_notice", lambda *_a: None)
    monkeypatch.setattr(browse_search_all.browse_feedback, "stop_search_notice", lambda *_a: None)
    monkeypatch.setattr(
        browse_search_all, "show_results", lambda _h, query, _f, **kw: shown.append((query, kw))
    )

    def submit(name, work, *, on_success, on_failure=None):
        if name == "radio-search-all":
            on_success(name, work())

    host = SimpleNamespace(
        _tree=True,
        _safe_mode=False,
        _announce=lambda _text: None,
        _task_manager=SimpleNamespace(submit=submit),
    )
    browse_search_all.run(host, query="The Ride Radio")
    assert asked == ["The Ride Radio", "Ride Radio"]
    note = "Nothing matched The Ride Radio; showing results for Ride Radio. "
    assert shown == [("Ride Radio", {"note": note})]
