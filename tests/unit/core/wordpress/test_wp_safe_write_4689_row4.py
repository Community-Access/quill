"""#4689 row 4: duplicate upload, status preservation, restore duplicates, safe export.

Four separate faults that were filed as one row (the original checklist is
#2637). Each has its own assertions here, against fakes; nothing touches a site.
"""

from __future__ import annotations

import json
from http.client import IncompleteRead
from pathlib import Path
from typing import Any

import pytest

from quill.core.wordpress import dotorg, site_media
from quill.core.wordpress import workbench_site_copy as wsc
from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.workbench_redirect_files import export_csv
from quill.core.wordpress.workbench_snapshot import restore_plan, take_snapshot

UPLOADS = "https://site.example/wp-content/uploads"


def _media(ident: int, name: str, size: int = 0) -> dict[str, Any]:
    return {
        "id": ident,
        "title": {"raw": name},
        "media_type": "image",
        "mime_type": "image/png",
        "source_url": f"{UPLOADS}/{name}",
        "media_details": {"filesize": size} if size else {},
    }


# -- duplicate upload ----------------------------------------------------------


class _UploadApi:
    def __init__(self, *, refuse_details: bool) -> None:
        self.refuse_details = refuse_details
        self.uploads = 0

    def upload(self, route: str, filename: str, content: bytes, content_type: str) -> Any:
        self.uploads += 1
        return _media(41, filename, len(content))

    def post(self, route: str, body: Any = None, **_params: Any) -> Any:
        if self.refuse_details:
            raise WordPressApiError("The site took too long to answer.")
        return {**_media(41, "photo.png", 3), "alt_text": body["alt_text"]}


def test_an_upload_whose_details_fail_still_returns_the_uploaded_file() -> None:
    api = _UploadApi(refuse_details=True)
    item = site_media.upload_media(api, "photo.png", b"abc", "image/png", alt_text="A cat")
    # The id is what stops a retry from making a second copy.
    assert item.id == 41 and api.uploads == 1
    assert item.details_unsaved == "The site took too long to answer."


def test_an_upload_whose_details_save_says_nothing_was_lost() -> None:
    item = site_media.upload_media(
        _UploadApi(refuse_details=False), "photo.png", b"abc", "image/png", alt_text="A cat"
    )
    assert item.alt_text == "A cat" and item.details_unsaved == ""


class _LibraryApi:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows = rows

    def iter_collection(self, route: str, params: Any = None, **_kw: Any):
        yield from self.rows


@pytest.mark.parametrize(
    ("there", "there_size", "size", "found"),
    [
        ("logo.png", 0, 0, True),  # the same name, sizes unknown
        ("logo.png", 500, 500, True),
        ("logo.png", 500, 900, False),  # the same name, a different file
        ("logo-dark.png", 0, 0, False),  # merely starts with the stem
        ("logo-dark.png", 500, 500, False),
        ("logo2.png", 0, 0, False),
        ("logo-1.png", 500, 500, True),  # WordPress's own rename, proved by size
        ("logo-scaled.png", 500, 500, True),
        ("logo-1.png", 0, 500, False),  # a rename with nothing to prove it
        ("logo-1.jpg", 500, 500, False),  # another kind of file
    ],
)
def test_a_duplicate_is_the_same_file_never_a_similar_name(
    there: str, there_size: int, size: int, found: bool
) -> None:
    api = _LibraryApi([_media(7, there, there_size)])
    assert (site_media.find_duplicate_media(api, "logo.png", size) is not None) is found


# -- status preservation -------------------------------------------------------


class _TargetApi:
    def __init__(self) -> None:
        self.posted: list[tuple[str, dict[str, Any]]] = []

    def post(self, route: str, body: Any = None, **_params: Any) -> Any:
        self.posted.append((route, dict(body or {})))
        return {"id": 9}


def _copy_pattern(action: str, target_id: int) -> dict[str, Any]:
    target = _TargetApi()
    raw = {"id": 3, "title": {"raw": "Footer"}, "content": {"raw": "<p>Hi</p>"}, "slug": "footer"}
    line = wsc.CopyLine(action, "pattern", "Footer", target_id=target_id, source=raw)
    plan = wsc.CopyPlan("A", "B", [line])
    wsc._copy_one(  # noqa: SLF001 - the one place the body is built
        object(), target, plan, line, "https://a.example", "https://b.example", {}, {}, None
    )
    return target.posted[0][1]


def test_replacing_a_pattern_keeps_the_status_it_has_on_the_target() -> None:
    assert "status" not in _copy_pattern("replace", 12)


def test_a_new_pattern_is_still_published() -> None:
    assert _copy_pattern("create", 0)["status"] == "publish"


# -- restore duplicates --------------------------------------------------------

SAVED = {
    "id": 7,
    "title": {"raw": "Spring news"},
    "content": {"raw": "Hello"},
    "excerpt": {"raw": ""},
    "status": "publish",
    "slug": "spring-news",
}


class _SiteApi:
    """A site whose ``any`` leaves the Trash out, as WordPress's does."""

    def __init__(self, posts: list[dict[str, Any]]) -> None:
        self.posts = posts
        self.asked: list[str] = []

    def iter_collection(self, route: str, params: Any = None, **_kw: Any):
        status = str((params or {}).get("status", "publish"))
        self.asked.append(status)
        if route != "wp/v2/posts":
            return
        wanted = status.split(",")
        for post in self.posts:
            trashed = post["status"] == "trash"
            if ("trash" in wanted) if trashed else ("any" in wanted or post["status"] in wanted):
                yield post

    def get(self, route: str, **_params: Any) -> Any:
        return {}


def _snapshot(tmp_path: Path, *posts: dict[str, Any]) -> Path:
    (tmp_path / "posts.json").write_text(json.dumps(list(posts)), encoding="utf-8")
    return tmp_path


def test_a_post_trashed_since_is_put_back_not_made_a_second_time(tmp_path: Path) -> None:
    trashed = {**SAVED, "status": "trash", "slug": "spring-news__trashed"}
    lines = restore_plan(_SiteApi([trashed]), _snapshot(tmp_path, SAVED))
    assert [line.action for line in lines] == ["put back"]
    assert lines[0].route == "wp/v2/posts/7" and lines[0].body["status"] == "publish"
    assert "out of the Trash" in lines[0].sentence


def test_a_post_really_deleted_is_still_made_again_as_a_draft(tmp_path: Path) -> None:
    lines = restore_plan(_SiteApi([]), _snapshot(tmp_path, SAVED))
    assert [line.action for line in lines] == ["make again"]
    assert lines[0].body["status"] == "draft"


def test_a_post_that_was_in_the_trash_and_is_gone_is_not_resurrected(tmp_path: Path) -> None:
    was_trash = {**SAVED, "status": "trash"}
    assert restore_plan(_SiteApi([]), _snapshot(tmp_path, was_trash)) == []


def test_a_scheduled_post_goes_back_with_its_date(tmp_path: Path) -> None:
    scheduled = {**SAVED, "status": "future", "date_gmt": "2027-03-01T09:00:00"}
    now = {**scheduled, "status": "draft"}
    lines = restore_plan(_SiteApi([now]), _snapshot(tmp_path, scheduled))
    assert lines[0].body["status"] == "future"
    assert lines[0].body["date_gmt"] == "2027-03-01T09:00:00"


def test_a_snapshot_takes_the_trash_too(tmp_path: Path) -> None:
    api = _SiteApi([SAVED, {**SAVED, "id": 8, "status": "trash"}])
    where, counts = take_snapshot(api, tmp_path, site="Site")
    assert counts["posts"] == 2
    saved = json.loads((where / "posts.json").read_text(encoding="utf-8"))
    assert {post["status"] for post in saved} == {"publish", "trash"}


# -- safe export ---------------------------------------------------------------


def test_redirect_export_writes_site_text_as_words_not_formulas() -> None:
    rows = [
        {
            "url": "/old",
            "action_data": {"url": "https://site.example/new"},
            "title": '=HYPERLINK("https://evil.example","Click")',
        },
        {"url": "^/blog/(.*)", "action_data": {"url": "/news/$1"}, "title": "@SUM(A1)"},
    ]
    lines = export_csv(rows).splitlines()
    assert lines[1].startswith("/old,https://site.example/new,")
    assert "'=HYPERLINK(" in lines[1]
    assert lines[2].startswith("^/blog/(.*),/news/$1,") and ",'@SUM(A1)," in lines[2]


def test_a_connection_cut_mid_answer_is_a_plain_refusal() -> None:
    def cut(request: Any, *, timeout: float) -> Any:
        raise IncompleteRead(b"{")

    with pytest.raises(dotorg.DotorgError, match="Could not reach WordPress.org"):
        dotorg._get(f"https://{dotorg.DOTORG_HOST}/core/version-check/1.7/", cut)  # noqa: SLF001
