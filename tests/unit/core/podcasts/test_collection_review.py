"""What's New tracks only the public collection snapshots the listener reviewed."""

from quill.core.net_public import HttpReply
from quill.core.podcasts import collection_review as review
from quill.core.podcasts import followed_collections as collections

URL = "https://directory.example.org/list.opml"
A = "https://audio.example.org/a.xml"
B = "https://audio.example.org/b.xml"


def _opml(*rows):
    body = "".join(f'<outline text="{name}" xmlUrl="{url}"/>' for name, url in rows)
    return f"<opml><head><ownerName>NewsCo</ownerName></head><body>{body}</body></opml>".encode()


def test_review_does_not_mark_unseen_newer_changes(tmp_path, monkeypatch):
    payload = _opml(("News", A))
    monkeypatch.setattr(collections, "robots_allow", lambda url: True)
    monkeypatch.setattr(
        collections.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, payload, URL)
    )
    collections.change(tmp_path, collections.Collection("News", URL))
    collections.refresh(tmp_path, URL)
    first = review.review_changes(tmp_path)[0]
    assert [row.url for row in first.added] == [A]
    payload = _opml(("New name", A), ("Second", B))
    collections.refresh(tmp_path, URL)
    assert review.mark_reviewed(tmp_path, {URL: first.snapshot}) == 1
    second = review.review_changes(tmp_path)[0]
    assert [row.url for row in second.added] == [B]
    assert second.renamed[0][1].title == "New name"
    assert review.mark_reviewed(tmp_path, {URL: second.snapshot}) == 1
    assert review.review_changes(tmp_path) == ()
    payload = _opml(("Second", B))
    collections.refresh(tmp_path, URL)
    assert [row.url for row in review.review_changes(tmp_path)[0].removed] == [A]


def test_cached_search_info_refresh_all_and_failure_status(tmp_path, monkeypatch):
    payload = _opml(("News", A))
    monkeypatch.setattr(collections, "robots_allow", lambda url: True)
    monkeypatch.setattr(
        collections.net_public, "fetch", lambda *a, **k: HttpReply(200, {}, payload, URL)
    )
    row = collections.Collection("News", URL)
    collections.change(tmp_path, row)
    summary = review.refresh_all(tmp_path)
    assert summary.checked == summary.fresh == summary.added == 1
    assert review.search_collections(tmp_path, "newsco news")[0].feed.url == A
    info = review.collection_information(tmp_path, collections.load(tmp_path)[0])
    assert "Publisher: NewsCo" in info and "Last successful refresh" in info
    payload = b"invalid"
    summary = review.refresh_all(tmp_path)
    assert summary.stale == 1 and summary.fresh == 0
    info = review.collection_information(tmp_path, collections.load(tmp_path)[0])
    assert "failed; last good list retained" in info
    assert review.refresh_all(tmp_path, is_cancelled=lambda: True).remaining == 1
