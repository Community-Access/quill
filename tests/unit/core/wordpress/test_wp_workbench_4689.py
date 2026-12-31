"""WordPress Workbench correctness fixes from #4689 (rows 4 and 45 to 57).

Every site here is a fake that answers as WordPress, Gravity Forms or QUILL
Accessible Forms do; nothing touches the network. Each test fails on the code
before its fix.
"""

from __future__ import annotations

import csv
import http.client
import io
import json
from pathlib import Path
from typing import Any

import pytest

from quill.core.wordpress import query as wq
from quill.core.wordpress import site_media, workbench_filter
from quill.core.wordpress import workbench_gravity_submit as submitting
from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.dotorg import DotorgError, _get
from quill.core.wordpress.site import SiteInfo
from quill.core.wordpress.workbench_across_ops import make_same_edits
from quill.core.wordpress.workbench_edit import run_batch
from quill.core.wordpress.workbench_fleet import fleet_fact, fleet_rows
from quill.core.wordpress.workbench_forms import (
    _checkbox_input_number,
    load_forms,
    plan_gravity_field_type_change,
)
from quill.core.wordpress.workbench_listing import page_limit
from quill.core.wordpress.workbench_load import SiteContext, load_media
from quill.core.wordpress.workbench_plain_batch import BatchRequest, resolve
from quill.core.wordpress.workbench_redirect_files import export_csv
from quill.core.wordpress.workbench_rows import item_row
from quill.core.wordpress.workbench_sheet_words import term_ids
from quill.core.wordpress.workbench_site_copy import CopyLine, CopyPlan, _copy_one, rewrite_links
from quill.core.wordpress.workbench_snapshot import restore_plan
from quill.core.wordpress.workbench_watches import WatchState, check
from quill.core.wordpress.workbench_watches_more import WatchContext
from quill.core.workbench.export import export_rows, sheet_safe

# -- row 55: a term's own name beats digits read as an id ---------------------------------


def test_a_numeric_looking_term_name_is_that_term_not_an_id() -> None:
    names = {"2024": 3, "Top (5)": 9, "News": 12}
    ids, unknown = term_ids(["2024", "Top (5)", "News (12)", "7", "Nope"], names)
    assert ids == [3, 9, 12, 7] and unknown == ["Nope"]


# -- row 56: Copy to Site rewrites the whole source address only ---------------------------


def test_copy_to_site_rewrites_only_the_exact_source_address() -> None:
    text = (
        'a="https://ex.com/x" b="https://ex.community/y" c="https://ex.com.evil.net/z" '
        'd="https:\\/\\/ex.com\\/q" e="http://ex.com" f="https://ex.com:8080/p"'
    )
    out = rewrite_links(text, "https://ex.com", "https://new.org")
    assert 'a="https://new.org/x"' in out
    assert 'b="https://ex.community/y"' in out
    assert 'c="https://ex.com.evil.net/z"' in out
    assert 'd="https:\\/\\/new.org\\/q"' in out
    assert 'e="https://new.org"' in out
    assert 'f="https://ex.com:8080/p"' in out
    sub = rewrite_links("https://ex.com/blog/a https://ex.com/blog2/b", "https://ex.com/blog", "X")
    assert sub == "X/a https://ex.com/blog2/b"


# -- row 57: a passing certificate failure does not use up the day --------------------------


class _Address:
    wpcom_site = ""
    is_wpcom = False

    def __init__(self, url: str) -> None:
        self.site_url = url


class _Site:
    def __init__(self) -> None:
        self.address = _Address("https://shop.example")

    def get(self, route: str, **_params: Any) -> Any:
        return []

    def iter_collection(self, route: str, params: Any = None, **_kw: Any):
        yield from ()


def test_the_certificate_watch_tries_again_after_a_passing_failure_the_same_day() -> None:
    from datetime import datetime

    from quill.core.wordpress.site_certificate import CertificateError

    now = datetime(2026, 11, 10, 9, 0).timestamp()
    answers: list[Any] = [CertificateError("Could not read the certificate (timed out)."), now]

    def reader(_host: str, _port: int) -> float:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return float(answer + 5 * 86400)

    site, state, ctx = _Site(), WatchState(), WatchContext(cert_reader=reader)
    check([("Shop", site, ["wp/v2"])], state, ["certificate"], now=lambda: now, context=ctx)
    check([("Shop", site, ["wp/v2"])], state, ["certificate"], now=lambda: now + 60, context=ctx)
    assert answers == [], "the second round the same day read the certificate again"
    assert state.extra["certificate"]["Shop"] == now + 5 * 86400


# -- row 48: a full page of waiting comments is a floor, not a count ------------------------


class _Comments:
    def __init__(self, count: int) -> None:
        self.count = count

    def get(self, route: str, **_params: Any) -> Any:
        return {}

    def iter_collection(self, route: str, params: Any = None, **kw: Any):
        yield from ({"id": i} for i in range(min(self.count, kw.get("per_page", 100))))


def test_the_fleet_labels_a_capped_count_of_waiting_comments() -> None:
    capped = fleet_fact(_Comments(250), "6.9", ["wp/v2"], now=0.0)  # type: ignore[arg-type]
    exact = fleet_fact(_Comments(4), "6.9", ["wp/v2"], now=0.0)  # type: ignore[arg-type]
    rows = fleet_rows([("A", capped), ("B", exact)], now=0.0)
    assert "100 or more comments waiting" in rows[0].cell("state")
    assert "4 comments waiting" in rows[1].cell("state")
    assert "or more" not in rows[1].cell("state")


# -- row 47: a term filter needs the exact term ---------------------------------------------


class _Terms:
    def __init__(self, terms: list[dict[str, Any]]) -> None:
        self.terms = terms

    def get(self, route: str, **params: Any) -> Any:
        if "slug" in params:
            return [t for t in self.terms if t["slug"] == params["slug"]]
        word = str(params.get("search", "")).casefold()
        return [t for t in self.terms if word in t["name"].casefold()]


def test_a_term_filter_takes_the_exact_term_never_the_first_fuzzy_hit(monkeypatch) -> None:
    monkeypatch.setattr(workbench_filter.tx, "cached_taxonomies", lambda _api: {})
    api = _Terms([
        {"id": 1, "name": "Old News", "slug": "old-news"},
        {"id": 2, "name": "News", "slug": "news-2"},
        {"id": 5, "name": "2024", "slug": "year-2024"},
        {"id": 6, "name": "Sport", "slug": "sport"},
        {"id": 7, "name": "Sport", "slug": "sport-2"},
    ])
    resolve_terms = workbench_filter.resolve_terms(api)  # type: ignore[arg-type]
    assert resolve_terms("tags", ["News"]) == ["2"]
    assert resolve_terms("tags", ["2024"]) == ["5"], "a tag called 2024 is that tag"
    assert resolve_terms("tags", ["17"]) == ["17"], "digits with no such term are an id"
    with pytest.raises(wq.QueryError, match="More than one"):
        resolve_terms("tags", ["Sport"])
    with pytest.raises(wq.QueryError, match="no tags called Ne"):
        resolve_terms("tags", ["Ne"])


# -- row 53: No Alt Text reads past the first pages -----------------------------------------


class _Media:
    def __init__(self, pictures: list[dict[str, Any]]) -> None:
        self.pictures = pictures
        self.pages = 0

    def iter_collection(self, route: str, params: Any = None, **kw: Any):
        per, most = kw.get("per_page", 100), kw.get("max_pages", 1000)
        for start in range(0, len(self.pictures), per):
            if start // per >= most:
                return
            self.pages += 1
            yield from self.pictures[start : start + per]


def test_no_alt_text_finds_pictures_past_the_first_three_hundred() -> None:
    pictures = [
        {"id": i, "alt_text": "" if i > 350 else "described", "mime_type": "image/png"}
        for i in range(1, 401)
    ]
    rows = load_media(SiteContext("Radio", _Media(pictures)), "no_alt", {})  # type: ignore[arg-type]
    assert [int(r.key) for r in rows] == list(range(351, 401))


def test_no_alt_text_stops_at_a_full_list_so_the_window_says_more() -> None:
    api = _Media([{"id": i, "alt_text": "", "mime_type": "image/png"} for i in range(1, 1001)])
    rows = load_media(SiteContext("Radio", api), "no_alt", {})  # type: ignore[arg-type]
    assert len(rows) == 300 and api.pages == 3


# -- rows 49 and 51: form responses reach Load More and sort before the cut -----------------


class _Forms:
    def __init__(self, routes: dict[str, Any]) -> None:
        self.routes = routes

    def get(self, route: str, **params: Any) -> Any:
        found = self.routes[route]
        return found(params) if callable(found) else found

    def iter_collection(self, route: str, params: Any = None, **kw: Any):
        rows = self.routes[route](dict(params or {}))
        yield from rows[: kw.get("max_pages", 1000) * kw.get("per_page", 100)]


def _ctx(api: Any, namespaces: tuple[str, ...]) -> SiteContext:
    info = SiteInfo("Radio", "", "https://radio.example", "7.1", namespaces, "")
    return SiteContext("Radio", api, url="https://radio.example", info=info)


def test_gravity_responses_read_more_than_one_page_without_a_filter() -> None:
    entries = [
        {
            "id": str(i),
            "form_id": "1",
            "status": "active",
            "date_created": f"2026-11-{i % 28 + 1:02d}",
        }
        for i in range(1, 151)
    ]

    def page(params: dict[str, Any]) -> dict[str, Any]:
        number = int(params["paging[current_page]"])
        return {"total_count": 150, "entries": entries[(number - 1) * 100 : number * 100]}

    api = _Forms({"gf/v2/forms": {"1": {"id": "1", "title": "Signup"}}, "gf/v2/entries": page})
    assert len(load_forms(_ctx(api, ("gf/v2",)), "entries")) == 150


def test_qaf_responses_are_sorted_across_forms_before_the_list_is_cut() -> None:
    def entries(params: dict[str, Any]) -> list[dict[str, Any]]:
        if params["form_id"] == 1:  # three hundred old answers
            return [
                {"id": i, "form_id": 1, "status": "active", "created_at": "2025-01-01 10:00:00"}
                for i in range(1, 301)
            ]
        return [
            {"id": 1000 + i, "form_id": 2, "status": "active", "created_at": "2026-11-09 10:00:00"}
            for i in range(10)
        ]

    api = _Forms({
        "qaf/v1/forms": lambda _p: [
            {"id": 1, "title": "Old", "entry_count": 300},
            {"id": 2, "title": "New", "entry_count": 10},
        ],
        "qaf/v1/entries": entries,
    })
    rows = load_forms(_ctx(api, ("qaf/v1",)), "entries")
    assert len(rows) == 300, "one list's worth, so the window says the first 300 are shown"
    assert {int(r.key) for r in rows[:10]} == set(range(1000, 1010)), "the newest are kept"
    with page_limit(1):
        assert len(load_forms(_ctx(api, ("qaf/v1",)), "entries")) == 100


# -- row 50: Gravity Forms checkbox input ids skip multiples of ten -------------------------


def test_checkbox_conversion_skips_the_input_ids_gravity_forms_never_uses() -> None:
    numbers = [_checkbox_input_number(n) for n in range(1, 21)]
    assert 10 not in numbers and 20 not in numbers and numbers[9] == 11 and numbers[-1] == 22
    form = {
        "fields": [
            {
                "id": 4,
                "type": "radio",
                "label": "Pick",
                "choices": [{"text": f"C{n}", "value": f"c{n}"} for n in range(1, 13)],
            }
        ]
    }
    plan = plan_gravity_field_type_change(form, "4", "checkbox")
    ids = [i["id"] for i in plan.form["fields"][0]["inputs"]]
    assert "4.10" not in ids and ids[9] == "4.11" and len(set(ids)) == 12


# -- row 52: Test This Form's undo is only ever the test's own entry ------------------------


class _Gf:
    def __init__(self, before: list[dict[str, Any]], after: list[dict[str, Any]]) -> None:
        self.answers = [before, after]

    def get(self, route: str, **_params: Any) -> Any:
        return {"entries": self.answers.pop(0)}

    def post(self, route: str, body: Any = None, **_p: Any) -> Any:
        return {"is_valid": True, "confirmation_message": "Thanks!"}


def test_a_test_submission_never_claims_a_visitors_entry() -> None:
    values = {"input_1": "QUILL test", "input_2": "quill-test@example.org", "input_3": "11/20/2026"}
    visitor = {"id": "9", "1": "Ann Visitor", "2": "ann@example.net", "3": "2026-11-20"}
    mine = {"id": "10", "1": "QUILL test", "2": "quill-test@example.org", "3": "2026-11-20"}
    api = _Gf([{"id": "8"}], [mine, visitor])
    assert submitting.submit(api, "1", values, validate_only=False).entry_id == "10"
    only_visitor = _Gf([{"id": "8"}], [visitor])
    assert submitting.submit(only_visitor, "1", values, validate_only=False).entry_id == ""


# -- row 54: the plain-language batch reads every page and refuses an ambiguous name --------


class _People:
    def __init__(self, users: list[dict[str, Any]]) -> None:
        self.users = users
        self.address = _Address("https://radio.example")

    def get(self, route: str, **params: Any) -> Any:
        if route != "wp/v2/users":
            return []
        page = int(params.get("page", 1))
        return self.users[(page - 1) * 100 : page * 100]

    def iter_collection(self, route: str, params: Any = None, **_kw: Any):
        yield from ()


def _request(author: str) -> BatchRequest:
    return BatchRequest("count", "", author=author)


def test_an_author_past_the_first_hundred_is_found_and_a_shared_name_refused() -> None:
    crowd = [{"id": i, "name": f"Sam {i}"} for i in range(1, 101)]
    api = _People([*crowd, {"id": 500, "name": "Robin"}])
    plan = resolve(_request("Robin"), "Radio", api)  # type: ignore[arg-type]
    assert plan.problem == "" and plan.count == 0
    twins = _People([{"id": 1, "name": "Alex"}, {"id": 2, "name": "alex"}])
    plan = resolve(_request("Alex"), "Radio", twins)  # type: ignore[arg-type]
    assert "more than one is called Alex" in plan.problem


# -- row 46: a batch never overwrites a row changed since it was read -----------------------


class _Posts:
    def __init__(self) -> None:
        self.posts = {
            1: {"id": 1, "modified_gmt": "A1", "status": "draft"},
            2: {"id": 2, "modified_gmt": "B1", "status": "draft"},
        }
        self.writes: list[str] = []
        self.clock = 0
        self._quill_no_batch = True

    def get(self, route: str, **_params: Any) -> Any:
        return dict(self.posts[int(route.rsplit("/", 1)[1])])

    def post(self, route: str, body: Any = None, **_params: Any) -> Any:
        ident = int(route.rsplit("/", 1)[1])
        self.writes.append(route)
        self.clock += 1
        self.posts[ident].update({**(body or {}), "modified_gmt": f"W{self.clock}"})
        return dict(self.posts[ident])


def test_a_batch_skips_a_row_changed_since_it_was_read_and_its_undo_still_works() -> None:
    api = _Posts()
    rows = [item_row(dict(api.posts[i]), "post", "Radio") for i in (1, 2)]
    api.posts[2]["modified_gmt"] = "B2"  # somebody else saved post 2 meanwhile
    results = run_batch(api, rows, [{"status": "publish"}] * 2)  # type: ignore[arg-type]
    assert [r.ok for r in results] == [True, False]
    assert "changed on Radio after it was read" in results[1].sentence
    assert api.writes == ["wp/v2/posts/1"]
    undo = run_batch(api, [rows[0]], [{"status": "draft"}])  # type: ignore[arg-type]
    assert undo[0].ok and api.posts[1]["status"] == "draft"
    api.posts[1]["modified_gmt"] = "Z"  # edited after the batch: its undo is refused
    again = run_batch(api, [rows[0]], [{"status": "publish"}])  # type: ignore[arg-type]
    assert not again[0].ok and api.posts[1]["status"] == "draft"


# -- row 45: Make Them the Same never copies a site's own identity --------------------------


def test_make_them_the_same_refuses_site_local_settings() -> None:
    for name in ("title", "url", "email", "page_on_front", "default_category"):
        edits, refused = make_same_edits(
            "settings", name, [("Shop", "differs")], {"Shop": {"value": "x"}}, {"value": "y"}
        )
        assert edits == [] and "this site's own" in refused[0].words
    edits, refused = make_same_edits(
        "settings", "timezone_string", [("Shop", "differs")], {"Shop": {"value": "UTC"}},
        {"value": "Europe/London"},
    )  # fmt: skip
    assert refused == [] and edits[0].body == {"timezone_string": "Europe/London"}


# -- row 4: duplicate upload, status preservation, restore duplicates, safe export ----------


class _Upload:
    def upload(self, *_a: Any) -> Any:
        return {"id": 77, "source_url": "https://r.example/a.png", "media_details": {}}

    def post(self, route: str, body: Any = None, **_p: Any) -> Any:
        raise WordPressApiError("refused", status=500)


def test_row4_duplicate_upload_keeps_the_uploaded_id_when_details_fail() -> None:
    with pytest.raises(site_media.MediaDetailsNotSaved) as caught:
        site_media.upload_media(_Upload(), "a.png", b"x", "image/png", alt_text="A")  # type: ignore[arg-type]
    assert caught.value.item.id == 77 and "rather than uploading it again" in caught.value.plain


def test_row4_duplicate_upload_does_not_take_a_longer_name_for_the_same_file(monkeypatch) -> None:
    found = [
        site_media.MediaItem(1, "", "image", "", "", "", "", "", 0, 0, 0, "", 0, "photograph.jpg"),
        site_media.MediaItem(2, "", "image", "", "", "", "", "", 0, 0, 9, "", 0, "photo-1.jpg"),
    ]
    monkeypatch.setattr(site_media, "list_media", lambda _api, search="": iter(found))
    assert site_media.find_duplicate_media(None, "photo.jpg", 0) is None  # type: ignore[arg-type]
    assert site_media.find_duplicate_media(None, "photo.jpg", 9).id == 2  # type: ignore[arg-type, union-attr]


class _Target:
    def __init__(self) -> None:
        self.posts: list[tuple[str, Any]] = []

    def get(self, route: str, **_p: Any) -> Any:
        raise WordPressApiError("missing", status=404)

    def post(self, route: str, body: Any = None, **_p: Any) -> Any:
        self.posts.append((route, body))
        return {"id": 7}


def _copy(line: CopyLine, target: _Target) -> None:
    plan = CopyPlan("Radio", "Shop", [line])
    _copy_one(target, target, plan, line, "https://a.example", "https://b.example", {}, {}, None)  # type: ignore[arg-type]


def test_row4_status_preservation_on_copy_to_site() -> None:
    target = _Target()
    raw = {"title": {"raw": "P"}, "content": {"raw": "x"}}
    _copy(CopyLine("replace", "pattern", "P", target_id=7, source=raw), target)
    assert target.posts[-1] == ("wp/v2/blocks/7", {"title": "P", "content": "x"})
    _copy(CopyLine("create", "pattern", "P", source=raw), target)
    assert target.posts[-1][1]["status"] == "publish"
    item = {"title": {"raw": "T"}, "content": {"raw": ""}, "slug": "t", "categories": [5]}
    _copy(CopyLine("replace", "item", "T", target_id=9, source=item, subkind="post"), target)
    assert "categories" not in target.posts[-1][1], "no match there keeps the target's own"


class _Restore:
    def __init__(self) -> None:
        self.trash = [{"id": 1, "status": "trash", "title": {"raw": "Hi"}, "content": {"raw": ""}}]

    def iter_collection(self, route: str, params: Any = None, **_kw: Any):
        if route == "wp/v2/posts" and (params or {}).get("status") == "trash":
            yield from self.trash


def test_row4_restore_puts_back_a_trashed_post_instead_of_making_a_duplicate(
    tmp_path: Path,
) -> None:
    saved = [
        {"id": 1, "status": "publish", "title": {"raw": "Hi"}, "content": {"raw": ""}},
        {"id": 2, "status": "future", "date": "2027-01-01T09:00:00", "title": {"raw": "Soon"}},
    ]
    (tmp_path / "posts.json").write_text(json.dumps(saved), encoding="utf-8")
    lines = restore_plan(_Restore(), tmp_path)  # type: ignore[arg-type]
    assert [(line.action, line.route) for line in lines] == [
        ("put back", "wp/v2/posts/1"),
        ("make again", "wp/v2/posts"),
    ]
    assert lines[0].body["status"] == "publish"
    assert lines[1].body["date"] == "2027-01-01T09:00:00"


def test_row4_safe_export_keeps_site_text_from_running_as_a_formula(tmp_path: Path) -> None:
    assert sheet_safe("=HYPERLINK(1)") == "'=HYPERLINK(1)" and sheet_safe("@x") == "'@x"
    assert sheet_safe("-3") == "-3" and sheet_safe("+1.5") == "+1.5" and sheet_safe("ok") == "ok"
    path = tmp_path / "list.csv"
    export_rows(path, ["title"], [["=cmd|' /C calc'!A0"], ["Plain"]])
    rows = list(csv.reader(io.StringIO(path.read_text(encoding="utf-8-sig"))))
    assert rows[1] == ["'=cmd|' /C calc'!A0"] and rows[2] == ["Plain"]
    text = export_csv([{"url": "/old", "action_data": {"url": "/new"}, "title": "+SUM(1)"}])
    assert "'+SUM(1)" in text and "/old" in text


def test_row4_safe_export_xlsx_keeps_a_formula_looking_cell_as_text(tmp_path: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    path = tmp_path / "list.xlsx"
    export_rows(path, ["title"], [["=1+1"]])
    cell = openpyxl.load_workbook(str(path)).active["A2"]
    assert cell.data_type == "s" and cell.value == "=1+1"


def test_row4_a_reply_cut_short_from_wordpress_org_is_a_dotorg_error() -> None:
    def opener(_request: Any, timeout: float = 0) -> Any:
        raise http.client.IncompleteRead(b"")

    with pytest.raises(DotorgError, match="Could not reach WordPress.org"):
        _get("https://api.wordpress.org/plugins/info/1.2/?action=x", opener)
