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
from quill.core.quillville.news_schema import CHANNELS, EDITIONS, INTERRUPTING_KINDS, KINDS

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


def test_ids_are_unique_and_well_formed() -> None:
    ids = [str(item["id"]) for item in _raw_items()]
    assert len(ids) == len(set(ids)), "a news id is used twice"
    for news_id in ids:
        assert re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", news_id), news_id


def test_links_are_https() -> None:
    for item in load_news():
        assert item.url == "" or item.url.startswith("https://"), item.id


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
        {"kind": "advert"},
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
    ],
)
def test_the_catalogue_refuses_a_bad_message(extra: dict[str, object]) -> None:
    with pytest.raises(CatalogueError):
        parse_catalogue(_wrap({**_BASE, **extra}))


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


def test_only_the_owner_may_change_the_message_list() -> None:
    lines = (_ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8").splitlines()
    rules = [line.split() for line in lines if line.strip() and not line.startswith("#")]
    matching = [rule for rule in rules if rule[0] == "/quill/core/quillville/news.json"]
    assert matching == [["/quill/core/quillville/news.json", "@accesswatch"]]
    # The last rule that matches wins, so nothing after it may cover the file.
    index = rules.index(matching[0])
    for rule in rules[index + 1 :]:
        assert not "/quill/core/quillville/news.json".startswith(rule[0].rstrip("*")), rule
