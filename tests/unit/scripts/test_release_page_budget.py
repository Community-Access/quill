"""GATE-RELEASE-PAGE: the release page budget (release-channels plan 9.2).

Installed Quill Radio 3.0.x and QUILL Lite 1.0-1.1 read only GitHub's first
page of 30 releases, newest created first, and ignore prereleases. Every Beta
published to ``Community-Access/quill`` pushes their newest Stable release one
place further down; past the page it vanishes, and those copies stop seeing
updates without saying so. ``publish_release.py`` refuses to publish once
*those apps'* newest Stable would be more than 20 releases down, and Dev builds
never go to that repository at all.

Every other app's copies page through the listing (100 a page, up to 300), so
for them the limit is 290 -- and the publishing scripts themselves read every
page, so a Stable release on page two is still found (2026-12-22, wv.md Q11).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

from quill.core import updates
from quill.core.error_codes import CodedError
from quill.core.updater.feed_publish import (
    ONE_PAGE_READERS,
    PAGE_BUDGET,
    PAGED_BUDGET,
    PAGED_READER_REACH,
    ListedRelease,
    page_budget_problems,
    promotion_page_problems,
)
from quill.tools import release_feed as rf

REPO = Path(__file__).resolve().parents[3]


def _listing(betas_after_stable: int, app: str = "radio") -> list[ListedRelease]:
    rows = [ListedRelease(f"quill-{app}-v3.2.0", "3.2.0", app, False, "2026-10-01T00:00:00Z")]
    for n in range(betas_after_stable):
        rows.append(
            ListedRelease(
                f"quill-cast-v2.1.0-beta.{n}",
                f"2.1.0-beta.{n}",
                "cast",
                True,
                f"2026-10-02T{n // 60:02d}:{n % 60:02d}:00Z",
            )
        )
    return rows


def test_budget_is_twenty_with_room_left_on_the_page() -> None:
    assert PAGE_BUDGET == 20
    assert PAGE_BUDGET < 30


def test_only_the_apps_that_shipped_a_one_page_reader_get_the_small_budget() -> None:
    """Radio 3.0.x and Lite 1.0-1.1 are every Stable copy made before 2026-10-04."""
    assert dict(ONE_PAGE_READERS) == {"radio": "3.0.4", "quilllite": "1.1.2"}


def test_the_paged_budget_stays_inside_what_the_updater_reads() -> None:
    reach = updates._RELEASES_PER_PAGE * updates._MAX_RELEASE_PAGES
    assert PAGED_READER_REACH == reach
    assert PAGED_BUDGET == PAGED_READER_REACH - 10


def test_a_paging_app_is_not_held_to_the_one_page_budget() -> None:
    """The refusal that turned Weather and QUILL dark is gone for them."""
    assert page_budget_problems(_listing(40, app="weather"), adding=1) == []
    assert page_budget_problems(_listing(40, app="quill"), adding=1) == []


def test_a_paging_app_is_refused_past_its_own_deliberate_limit() -> None:
    assert page_budget_problems(_listing(PAGED_BUDGET - 1, app="weather"), adding=1) == []
    problems = page_budget_problems(_listing(PAGED_BUDGET, app="weather"), adding=1)
    assert len(problems) == 1
    assert "weather" in problems[0] and "first 300" in problems[0]
    assert "keep their tags" in problems[0]


def test_lite_keeps_the_one_page_budget() -> None:
    assert page_budget_problems(_listing(18, app="quilllite"), adding=1) == []
    problems = page_budget_problems(_listing(20, app="quilllite"), adding=1)
    assert len(problems) == 1 and "up to 1.1.2" in problems[0]


def test_within_budget_is_allowed() -> None:
    assert page_budget_problems(_listing(18), adding=1) == []


def test_over_budget_is_refused_and_says_what_to_do() -> None:
    problems = page_budget_problems(_listing(20), adding=1)
    assert len(problems) == 1
    assert "radio" in problems[0]
    assert "keep their tags" in problems[0]


def test_an_app_with_no_stable_release_is_not_counted() -> None:
    rows = [
        ListedRelease(f"quill-cast-v2.0.0-beta.{n}", "", "cast", True, f"{n}") for n in range(40)
    ]
    assert page_budget_problems(rows) == []


def _promotion_listing(ahead: int) -> list[ListedRelease]:
    rows = [
        ListedRelease(
            "quill-radio-v4.0.0-build.1", "4.0.0+1", "radio", True, "2026-12-01T00:00:00Z"
        )
    ]
    return rows + [
        ListedRelease(
            f"quill-weather-v3.2.{n}", f"3.2.{n}", "weather", False, f"2026-12-02T00:{n:02d}"
        )
        for n in range(ahead)
    ]


def test_promoting_a_one_page_app_checks_the_betas_own_place() -> None:
    tag = "quill-radio-v4.0.0-build.1"
    assert promotion_page_problems(_promotion_listing(20), "radio", tag) == []
    problems = promotion_page_problems(_promotion_listing(21), "radio", tag)
    assert len(problems) == 1
    assert "21 releases down" in problems[0] and "up to 3.0.4" in problems[0]
    missing = promotion_page_problems(_promotion_listing(0), "radio", "quill-radio-v9")
    assert missing and "not on the release listing" in missing[0]


def test_promoting_a_paging_app_is_not_limited_by_the_first_page() -> None:
    rows = [
        ListedRelease("quill-weather-v4.0.0", "4.0.0", "weather", True, "2026-12-01T00:00:00Z"),
        *(
            ListedRelease(
                f"quill-cast-v2.1.{n}", f"2.1.{n}", "cast", True, f"2026-12-02T00:{n:02d}"
            )
            for n in range(60)
        ),
    ]
    assert promotion_page_problems(rows, "weather", "quill-weather-v4.0.0") == []


def _page(start: int, count: int, *, stable_tag: str = "") -> list[dict[str, object]]:
    rows: list[dict[str, object]] = [
        {
            "tag_name": f"quill-cast-v2.1.0-beta.{n}",
            "prerelease": True,
            "created_at": f"2026-12-{20 - n // 100:02d}T00:00:{n % 60:02d}Z",
        }
        for n in range(start, start + count)
    ]
    if stable_tag:
        rows.append({
            "tag_name": stable_tag,
            "prerelease": False,
            "created_at": "2026-01-01T00:00:00Z",
        })
    return rows


def test_the_listing_reads_every_page_and_finds_a_stable_on_page_two() -> None:
    """``gh api --paginate --slurp`` answers with one array per page."""
    pages = [_page(0, 100), _page(100, 5, stable_tag="quill-weather-v3.1.1-build.1")]
    calls: list[list[str]] = []

    def gh(args):
        calls.append(list(args))
        return json.dumps(pages)

    listing = rf.release_listing(gh)
    assert calls == [
        ["api", f"repos/{rf.MAIN_REPO}/releases?per_page=100", "--paginate", "--slurp"]
    ]
    assert len(listing) == 106
    stable = [r for r in listing if not r.prerelease]
    assert [(r.app, r.version) for r in stable] == [("weather", "3.1.1-build.1")]
    # 105 ahead of it: inside the paged budget, so Weather may still publish.
    assert page_budget_problems(listing, adding=1) == []


def test_a_one_page_app_whose_stable_is_on_page_two_is_still_refused() -> None:
    pages = [_page(0, 100), _page(100, 1, stable_tag="quill-radio-v3.0.4")]
    listing = rf.release_listing(lambda _args: json.dumps(pages))
    problems = page_budget_problems(listing, adding=1)
    assert len(problems) == 1 and problems[0].startswith("radio's newest Stable")


def test_drafts_are_left_out_and_a_bare_array_still_reads() -> None:
    rows = _page(0, 2) + [{"tag_name": "v9.0.0", "draft": True, "created_at": "2026-12-30"}]
    listing = rf.release_listing(lambda _args: json.dumps(rows))
    assert [r.tag for r in listing] == ["quill-cast-v2.1.0-beta.0", "quill-cast-v2.1.0-beta.1"]


def test_a_listing_past_the_maximum_is_a_coded_plain_refusal() -> None:
    pages = [_page(n * 100, 100) for n in range(rf.MAX_LISTED_RELEASES // 100)] + [_page(0, 1)]
    with pytest.raises(rf.ReleaseListingTooLong) as raised:
        rf.release_listing(lambda _args: json.dumps(pages))
    assert isinstance(raised.value, CodedError)
    assert raised.value.code == "QUILL-RELEASE-LISTING-TOO-LONG"
    assert "nothing was published" in str(raised.value)


def _load_publish():
    spec = importlib.util.spec_from_file_location(
        "publish_release", REPO / "scripts" / "publish_release.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["publish_release"] = module
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def test_publish_release_refuses_before_creating_anything(tmp_path: Path) -> None:
    publish = _load_publish()
    listing = [
        {
            "tag_name": "quill-radio-v3.2.0",
            "prerelease": False,
            "created_at": "2026-10-01T00:00:00Z",
        }
    ] + [
        {
            "tag_name": f"quill-lite-v1.3.0-beta.{n}",
            "prerelease": True,
            "created_at": f"2026-10-02T00:{n:02d}:00Z",
        }
        for n in range(20)
    ]
    calls: list[list[str]] = []

    def gh(args):
        calls.append(list(args))
        if args[0] == "api":
            return json.dumps(listing)
        raise AssertionError(f"nothing may be created when over budget: {args}")

    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "Quill-Cast-Setup-Shared-2.1.0-beta.1.exe").write_bytes(b"x")
    out: list[str] = []
    code = publish.run(
        ["--app", "cast", "--version", "2.1.0-beta.1", "--channel", "beta", "--dist", str(dist)],
        gh=gh,
        root=tmp_path,
        now=datetime(2026, 10, 3, tzinfo=UTC),
        seed_reader=lambda _p: pytest.fail("no signing when refused"),
        out=out.append,
    )
    assert code == 1
    assert any(line.startswith("Refused:") for line in out)
    assert [c[0] for c in calls] == ["api"]


def test_dev_builds_never_take_a_release_of_their_own_on_the_page() -> None:
    """Every Dev build is files in ONE rolling release, so it takes one place.

    A release per build, for eleven apps a day, would push installed Radio 3.0.4
    and Lite 1.1.2's newest Stable build off the 30 they read.
    """
    publish = _load_publish()
    calls: list[list[str]] = []

    def gh(args):
        calls.append(list(args))
        raise AssertionError(f"nothing may reach GitHub: {args}")

    out: list[str] = []
    code = publish.run(
        [
            "--app",
            "radio",
            "--version",
            "3.3.0-dev.20261003.1",
            "--channel",
            "dev",
            "--dist",
            "unused",
        ],
        gh=gh,
        out=out.append,
    )
    assert code == 2 and not calls
    assert "rolling dev-builds release" in out[0]
    assert rf.DEV_TAG == "dev-builds"
