"""#4697 row 5: Community Picks parse() survives wrong-shaped lists, keeps valid entries."""

from __future__ import annotations

import pytest

from quill.core.community_picks import FORMAT, parse

_GOOD = {
    "id": "acb-media-1",
    "type": "stream",
    "title": "ACB Media 1",
    "stream_url": "https://example.com/live",
}


@pytest.mark.parametrize("bad", [5, 3.5, True, "abc", {"a": 1}])
def test_collections_of_the_wrong_shape_are_a_warning_not_a_type_error(bad: object) -> None:
    catalogue = parse({"format": FORMAT, "collections": bad})
    assert catalogue.is_empty
    assert any("not a list" in warning for warning in catalogue.warnings)


@pytest.mark.parametrize("bad", [5, "abc", {"a": 1}])
def test_one_collection_with_bad_items_does_not_cost_the_others(bad: object) -> None:
    catalogue = parse({
        "format": FORMAT,
        "collections": [
            {"id": "broken", "title": "Broken", "items": bad},
            {"id": "fine", "title": "Fine", "items": [_GOOD]},
        ],
    })
    assert [c.id for c in catalogue.collections] == ["fine"]
    assert any("broken" in warning for warning in catalogue.warnings)


@pytest.mark.parametrize("bad", [5, "abc", {"a": 1}])
def test_tags_of_the_wrong_shape_cost_only_the_tags(bad: object) -> None:
    catalogue = parse({
        "format": FORMAT,
        "collections": [{"id": "c", "items": [dict(_GOOD, tags=bad)]}],
    })
    (pick,) = catalogue.all_picks
    assert pick.title == "ACB Media 1"
    assert pick.tags == ()


def test_missing_lists_are_still_quietly_empty() -> None:
    catalogue = parse({"format": FORMAT})
    assert catalogue.is_empty and catalogue.warnings == ()
    catalogue = parse({"format": FORMAT, "collections": [{"id": "c", "items": [_GOOD]}]})
    assert catalogue.all_picks[0].tags == ()
