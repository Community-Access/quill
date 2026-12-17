"""Find the right app, ranked offline from the real built-in catalogue."""

from __future__ import annotations

import pytest
from quillville_fakes import entry

from quill.core.quillville.builtin import builtin_catalogue
from quill.core.quillville.finder import filter_by_name, find_apps


@pytest.mark.parametrize(
    ("query", "best", "why"),
    [
        ("record a podcast", "studio", "QUILL Studio: record a podcast"),
        ("read a scanned letter", "quillscan", "QUILL Scan: read a scanned letter"),
        ("dictate an email", "transcribe", "QUILL Transcribe: dictate an email"),
        ("listen to podcasts", "cast", "QUILL Cast: listen to podcasts"),
        ("podcast", "cast", None),
        ("weather", "weather", None),
        ("radio", "radio", None),
        ("convert video to mp3", "converter", None),
        ("expand abbreviations", "inkwell", None),
        ("write a letter", "quilllite", None),
        ("post on Bluesky", "social", None),
        ("Recording a radio station", "radio", None),
    ],
)
def test_the_best_match(query: str, best: str, why: str | None) -> None:
    matches = find_apps(query, builtin_catalogue().apps)
    assert matches, query
    assert matches[0].app_key == best, [m.app_key for m in matches[:3]]
    if why is not None:
        assert matches[0].why == why


def test_nothing_matches_nonsense() -> None:
    assert find_apps("xyzzy plugh", builtin_catalogue().apps) == []


def test_an_empty_query_ranks_nothing() -> None:
    assert find_apps("   ", builtin_catalogue().apps) == []


def test_stop_words_alone_rank_nothing() -> None:
    assert find_apps("I want to do the", builtin_catalogue().apps) == []


def test_limit_keeps_the_best_few() -> None:
    assert len(find_apps("listen", builtin_catalogue().apps, limit=2)) == 2


def test_ties_keep_catalogue_order() -> None:
    apps = [entry(key="one", tasks=["do it"]), entry(key="two", tasks=["do it"])]
    assert [m.app_key for m in find_apps("do it", apps)] == ["one", "two"]


def test_filter_by_name() -> None:
    apps = builtin_catalogue().apps
    assert [a.key for a in filter_by_name("weather", apps)] == ["weather"]
    assert len(filter_by_name("", apps)) == len(apps)
    assert [a.key for a in filter_by_name("cast", apps)] == ["cast"]
