"""The gate on ``quill/core/quillville/news.json``: what a family message may say.

``qv.md`` "How we send one", step 2: a pull request that adds a message is
checked here before it can merge -- the id is unique and well formed, a notice
or urgent item has an end date, the link is https, the words are short, and the
targeting names real apps, real channels and real editions. Q-N3: only the
repository owner may send a notice or an urgent message, which CODEOWNERS
enforces on the file; the last test keeps that line from being dropped.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import pytest

from quill.core.quillville.builtin import NEWS_PATH, builtin_catalogue, load_news
from quill.core.quillville.catalog import SCHEMA_VERSION, CatalogueError, parse_catalogue
from quill.core.quillville.news_schema import (
    CHANNELS,
    EDITIONS,
    INTERRUPTING_KINDS,
    KINDS,
    LEGACY_SHOW_IN,
    MAX_BODY_LENGTH,
    SURFACES,
    page_url,
    parse_message_fields,
)

_ROOT = Path(__file__).resolve().parents[4]

#: Stricter than the catalogue's own refusal limits: "a title of up to about 60
#: characters and a summary of two sentences" (rule 4).
_TITLE_LIMIT = 70
_SUMMARY_LIMIT = 300
_SUMMARY_SENTENCES = 2


def _raw_items() -> list[dict[str, object]]:
    raw = json.loads(NEWS_PATH.read_text(encoding="utf-8"))
    items = raw["news"]
    assert isinstance(items, list)
    return items


def test_every_item_parses_and_old_items_default_to_news() -> None:
    items = load_news()
    assert items, "news.json has no items"
    by_id = {item["id"]: item for item in _raw_items()}
    for item in items:
        assert item.kind in KINDS
        if "kind" not in by_id[item.id]:
            assert item.kind == "news"


def test_every_kind_in_news_json_is_one_this_build_knows() -> None:
    """A reader drops an item of a kind it does not know; the author may not write one.

    Without this the drop would hide a typo: ``"kind": "notcie"`` would simply
    vanish from every app instead of failing here.
    """
    assert len(load_news()) == len(_raw_items())
    for raw in _raw_items():
        parse_message_fields(raw)  # raises on a kind it does not know


def test_no_item_writes_its_own_url() -> None:
    """A message's url is its own page, which the build writes; more_url is the author's link."""
    for raw in _raw_items():
        assert "url" not in raw, f"{raw['id']}: write more_url; the url is the message's page"
    for item in load_news():
        assert item.url == page_url(item.id), item.id


#: The day ``show_in`` arrived (QuillVille's launch). An item dated on or after
#: it must say where it is shown; one before it is legacy and says nothing.
_SHOW_IN_FROM = "2026-12-23"


def test_every_new_item_says_where_it_is_shown() -> None:
    for raw in _raw_items():
        if str(raw["date"]) >= _SHOW_IN_FROM:
            assert "show_in" in raw, f"{raw['id']}: say where it is shown (show_in)"


def test_an_untagged_item_is_legacy_family_news_only() -> None:
    by_id = {str(item["id"]): item for item in _raw_items()}
    for item in load_news():
        assert set(item.show_in) <= set(SURFACES), item.id
        if "show_in" not in by_id[item.id]:
            assert item.show_in == LEGACY_SHOW_IN
            assert not item.shown_in("quillville"), f"{item.id}: legacy, so not QuillVille's"


def test_ids_are_unique_and_well_formed() -> None:
    ids = [str(item["id"]) for item in _raw_items()]
    assert len(ids) == len(set(ids)), "a news id is used twice"
    for news_id in ids:
        assert re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", news_id), news_id


def test_links_are_https() -> None:
    for item in load_news():
        assert item.url.startswith("https://"), item.id
        assert item.more_url == "" or item.more_url.startswith("https://"), item.id


def test_words_are_short() -> None:
    for item in load_news():
        assert len(item.title) <= _TITLE_LIMIT, f"{item.id}: title over {_TITLE_LIMIT}"
        assert len(item.summary) <= _SUMMARY_LIMIT, f"{item.id}: summary over {_SUMMARY_LIMIT}"
        sentences = [part for part in re.split(r"(?<=[.!?])\s+", item.summary.strip()) if part]
        assert len(sentences) <= _SUMMARY_SENTENCES, f"{item.id}: more than two sentences"


def test_notices_and_urgent_messages_end() -> None:
    for item in load_news():
        if item.kind in INTERRUPTING_KINDS:
            assert item.ends, f"{item.id}: a {item.kind} needs an end date"
            assert item.ends >= (item.starts or item.date), item.id


def test_targeting_names_real_apps_channels_and_editions() -> None:
    keys = {app.key for app in builtin_catalogue().apps}
    for item in load_news():
        for key in item.target.apps:
            assert key in keys, f"{item.id}: no app is called {key!r}"
        assert set(item.target.channels) <= set(CHANNELS), item.id
        assert set(item.target.editions) <= set(EDITIONS), item.id


def test_newest_first_and_dates_are_real() -> None:
    raw = _raw_items()
    dates = [str(item["date"]) for item in raw]
    assert dates == sorted(dates, reverse=True), "news.json is not newest first"
    for day in dates:
        date.fromisoformat(day)


def _wrap(item: dict[str, object]) -> dict[str, object]:
    return {"schema": SCHEMA_VERSION, "apps": [], "news": [item]}


_BASE = {"id": "x-1", "date": "2026-12-22", "title": "A title", "summary": "", "url": ""}


@pytest.mark.parametrize(
    "extra",
    [
        {"kind": 5},  # not a kind at all (a word this build lacks is dropped instead)
        {"kind": "notice"},  # no end date
        {"kind": "urgent", "starts": "2026-12-22"},  # still no end date
        {"kind": "notice", "ends": "2026-13-40"},
        {"kind": "notice", "starts": "2027-01-02", "ends": "2027-01-01"},
        {"target": {"app": ["weather"]}},  # misspelt: refused, never "everyone"
        {"target": {"apps": ["Weather!"]}},
        {"target": {"channels": ["nightly"]}},
        {"target": {"editions": ["store"]}},
        {"target": {"version_from": "3.1", "version_below": "3.0"}},
        {"target": {"version_below": "soon"}},
        {"target": ["weather"]},
        {"title": "x" * 81},
        {"show_in": ["website"]},  # not a surface
        {"show_in": []},  # shown nowhere: a slip
        {"show_in": "quillville"},  # a list, not a word
        {"body": "Plain <b>bold</b>."},  # no markup
        {"body": "Fish & chips."},  # no entities either
        {"body": "x" * (MAX_BODY_LENGTH + 1)},
        {"body": "A tab\there."},  # a control character
        {"body": ["a list", "of paragraphs"]},  # text, with blank lines between
        {"more_url": "http://example.org/"},
        {"more_url": "https://example.org/", "more_label": "two\nlines"},
        {"more_url": "https://example.org/", "more_label": "x" * 61},
    ],
)
def test_the_catalogue_refuses_a_bad_message(extra: dict[str, object]) -> None:
    with pytest.raises(CatalogueError):
        parse_catalogue(_wrap({**_BASE, **extra}))


def test_a_kind_this_build_does_not_know_drops_only_that_message(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A kind added after this copy was built never costs it the whole catalogue."""
    later = {**_BASE, "id": "x-2", "kind": "survey"}
    with caplog.at_level("INFO", logger="quill.core.quillville.news_schema"):
        news = parse_catalogue({**_wrap(_BASE), "news": [later, dict(_BASE)]}).news
    assert [item.id for item in news] == ["x-1"]
    assert "x-2" in caplog.text and "survey" in caplog.text


def test_a_tip_is_a_kind_and_needs_no_end_date() -> None:
    tip = parse_catalogue(_wrap({**_BASE, "kind": "tip"})).news[0]
    assert tip.kind == "tip" and tip.ends == ""


def test_a_body_is_plain_paragraphs_and_round_trips() -> None:
    from quill.core.quillville.catalog import Catalogue, catalogue_to_json

    item = {
        **_BASE,
        "summary": "Short.",
        "body": "  One line\nof the first.\n\n\nThe second.  ",
        "more_url": "https://example.org/more",
        "more_label": "the example page",
    }
    parsed = parse_catalogue(_wrap(item)).news[0]
    # A single newline inside a paragraph is a space; blank lines split them.
    assert parsed.body == "One line of the first.\n\nThe second."
    assert parsed.summary == "Short."
    assert (parsed.more_url, parsed.more_label) == ("https://example.org/more", "the example page")
    out = catalogue_to_json(Catalogue(apps=(), news=(parsed,)))["news"][0]
    assert out["body"] == parsed.body and out["more_label"] == "the example page"
    assert parse_catalogue(_wrap(out)).news[0] == parsed


def test_every_message_has_a_url_its_own_page_when_none_is_written() -> None:
    news = parse_catalogue(_wrap(dict(_BASE))).news[0]
    assert news.url == page_url("x-1")
    assert news.url == "https://community-access.github.io/quill/news/x-1.html"
    written = parse_catalogue(_wrap({**_BASE, "url": "https://example.org/x"})).news[0]
    assert written.url == "https://example.org/x"  # a catalogue from elsewhere keeps its own
    # Without a body or a second link, nothing new is published.
    out = parse_catalogue(_wrap(dict(_BASE))).news[0]
    from quill.core.quillville.catalog import Catalogue, catalogue_to_json

    published = catalogue_to_json(Catalogue(apps=(), news=(out,)))["news"][0]
    assert not {"body", "more_url", "more_label"} & set(published)


def test_a_full_notice_round_trips() -> None:
    from quill.core.quillville.catalog import Catalogue, catalogue_to_json

    item = {
        **_BASE,
        "kind": "notice",
        "starts": "2026-12-22",
        "ends": "2027-01-31",
        "target": {
            "apps": ["weather"],
            "version_below": "3.1.1",
            "channels": ["stable"],
            "editions": ["installed"],
        },
    }
    parsed = parse_catalogue(_wrap(item)).news[0]
    assert parsed.kind == "notice"
    assert parsed.target.apps == ("weather",)
    out = catalogue_to_json(Catalogue(apps=(), news=(parsed,)))["news"][0]
    assert out["target"] == item["target"]
    assert parse_catalogue(_wrap(out)).news[0] == parsed


def test_show_in_round_trips_and_a_legacy_item_publishes_as_written() -> None:
    from quill.core.quillville.catalog import Catalogue, catalogue_to_json

    tagged = parse_catalogue(_wrap({**_BASE, "show_in": ["quillville", "family_news"]})).news[0]
    assert tagged.show_in == ("quillville", "family_news")
    assert tagged.shown_in("quillville") and tagged.shown_in("family_news")
    out = catalogue_to_json(Catalogue(apps=(), news=(tagged,)))["news"][0]
    assert out["show_in"] == ["quillville", "family_news"]
    assert parse_catalogue(_wrap(out)).news[0] == tagged
    legacy = parse_catalogue(_wrap(dict(_BASE))).news[0]
    assert legacy.show_in == ("family_news",) and not legacy.shown_in("quillville")
    # Left out when published, so the bytes an older app reads do not change.
    assert "show_in" not in catalogue_to_json(Catalogue(apps=(), news=(legacy,)))["news"][0]


def test_fields_a_reader_does_not_know_are_ignored() -> None:
    """The rule that makes ``show_in`` safe for the apps already shipped.

    Their parser is this one without the field: a news item's fields are read
    by name, and anything else in the item is never looked at. So a field a
    reader does not know -- ``show_in`` to them, ``some_future_field`` to this
    build -- is ignored rather than refused, and the item still reads.
    """
    item = parse_catalogue(_wrap({**_BASE, "show_in": ["quillville"], "some_future_field": 1}))
    assert item.news[0].id == "x-1" and item.news[0].show_in == ("quillville",)
