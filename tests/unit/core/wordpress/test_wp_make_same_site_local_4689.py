"""#4689 row 45: Make Them the Same copies shared settings, never a site's identity."""

from __future__ import annotations

import pytest

from quill.core.wordpress.workbench_across_ops import (
    SITE_LOCAL_SETTINGS,
    make_same_edits,
    site_local_reason,
)

PLAN = [("Shop", "differs"), ("Blog", "already the same")]


def _edits(name: str, winner_value: object, mine_value: object):
    objects = {"Shop": {"value": mine_value}, "Blog": {"value": winner_value}}
    return make_same_edits("settings", name, PLAN, objects, {"value": winner_value})


@pytest.mark.parametrize(
    ("name", "winner", "mine"),
    [
        ("url", "https://blog.example", "https://shop.example"),
        ("email", "owner@blog.example", "owner@shop.example"),
        ("title", "The Blog", "The Shop"),
        ("description", "Words", "Wares"),
        ("page_on_front", 12, 40),
        ("page_for_posts", 13, 0),
        ("default_category", 4, 1),
        ("site_logo", 91, 17),
        ("site_icon", 92, 18),
    ],
)
def test_a_site_local_setting_is_never_sent_to_another_site(name, winner, mine) -> None:
    edits, refused = _edits(name, winner, mine)
    assert edits == []
    assert [o.site for o in refused] == ["Shop"] and not refused[0].ok
    assert "not copied" in refused[0].line and "stays as it is on every site" in refused[0].line


@pytest.mark.parametrize(
    ("name", "winner", "mine"),
    [
        ("timezone", "Europe/London", "UTC"),
        ("date_format", "j F Y", "F j, Y"),
        ("posts_per_page", 20, 10),
        ("default_comment_status", "closed", "open"),
        ("start_of_week", 1, 0),
    ],
)
def test_a_shared_setting_is_still_copied_with_its_undo(name, winner, mine) -> None:
    edits, refused = _edits(name, winner, mine)
    assert refused == []
    assert [(e.site, e.route, e.body, e.before) for e in edits] == [
        ("Shop", "wp/v2/settings", {name: winner}, {name: mine})
    ]


def test_the_reason_names_the_setting_and_ignores_case() -> None:
    assert "URL is the site's own address" in site_local_reason("URL")
    assert site_local_reason("timezone") == ""
    assert {"url", "email", "title"} <= set(SITE_LOCAL_SETTINGS)
