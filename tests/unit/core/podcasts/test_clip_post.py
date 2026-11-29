"""Posting a clip to Mastodon (Podcast PR 9); every HTTP call is mocked, nothing is sent."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.mastodon import client, media
from quill.core.podcasts import clip_post as cp
from quill.core.podcasts.clips import Clip


def _clip() -> Clip:
    return Clip("c", "s", "g", "Mail", 1_110_000, 1_155_000)


def test_the_scope_now_includes_media_and_an_old_account_is_told_apart() -> None:
    assert "write:media" in client.SCOPES.split()
    assert media.needs_media_scope("") and media.needs_media_scope("read write:statuses")
    assert not media.needs_media_scope(client.SCOPES)


def test_limits_come_from_the_instance_and_default_when_it_will_not_say(monkeypatch) -> None:
    body = {
        "configuration": {
            "media_attachments": {
                "video_size_limit": 1000,
                "description_limit": 200,
                "supported_mime_types": ["audio/mpeg"],
            }
        }
    }
    monkeypatch.setattr(client, "_http_json", lambda *a, **k: body)
    limits = media.media_limits("https://m.example")
    assert (limits.max_bytes, limits.alt_limit, limits.accepts_mp3) == (1000, 200, True)

    def fail(*_a, **_k):
        raise client.MastodonError("down")

    monkeypatch.setattr(client, "_http_json", fail)
    assert media.media_limits("https://m.example") == media.MediaLimits()


def test_a_clip_that_will_not_fit_is_found_before_anything_is_uploaded() -> None:
    small = media.MediaLimits(max_bytes=24_000 * 60)
    assert media.fits(45_000, small) and not media.fits(90_000, small)
    assert media.longest_clip_ms(small) < 60_000


def test_alt_text_is_cut_at_a_word_to_the_servers_limit() -> None:
    text = "one two three four five six"
    assert media.cut_alt_text(text, 100) == text
    cut = media.cut_alt_text(text, 14)
    assert cut.endswith("…") and len(cut) <= 14 and "thr" not in cut


def test_the_suggested_post_has_credit_and_link_and_fits_the_limit() -> None:
    long_words = "word " * 400
    text = cp.post_text(_clip(), "Pod", "Ep", long_words, "https://e.example/ep", 500)
    assert len(text) <= 500 and text.endswith("https://e.example/ep#t=1110")
    assert "(Pod, Ep, 18:30)" in text
    short = cp.post_text(_clip(), "Pod", "Ep", "hello", "", 500)
    assert short == "“hello” (Pod, Ep, 18:30)"


def test_upload_sends_a_multipart_form_with_the_alt_text(tmp_path: Path, monkeypatch) -> None:
    audio = tmp_path / "clip.mp3"
    audio.write_bytes(b"ID3data")
    seen: dict[str, object] = {}

    def fake(method, url, **kw):
        seen.update(method=method, url=url, **kw)
        return json.dumps({"id": "42"})

    monkeypatch.setattr(client, "_http_payload", fake)
    assert media.upload_media("m.example", "tok", audio, "what was said") == "42"
    assert seen["method"] == "POST" and str(seen["url"]).endswith("/api/v2/media")
    assert str(seen["content_type"]).startswith("multipart/form-data; boundary=")
    body = seen["body"]
    assert isinstance(body, bytes) and b"what was said" in body and b"ID3data" in body
    with pytest.raises(client.MastodonError):
        media.upload_media("m.example", "tok", tmp_path / "missing.mp3")


def test_waiting_polls_until_processed_and_can_be_cancelled(monkeypatch) -> None:
    answers = iter([{}, {}, {"url": "https://m.example/f.mp3"}])
    monkeypatch.setattr(client, "_http_json", lambda *a, **k: next(answers))
    slept: list[float] = []
    media.wait_for_media("m.example", "t", "1", sleep=slept.append)
    assert len(slept) == 2
    monkeypatch.setattr(client, "_http_json", lambda *a, **k: {})
    with pytest.raises(client.MastodonError, match="still processing"):
        media.wait_for_media("m.example", "t", "1", attempts=2, sleep=lambda _s: None)
    with pytest.raises(client.MastodonError, match="Cancelled"):
        media.wait_for_media("m.example", "t", "1", cancelled=lambda: True)


def test_publishing_uploads_then_waits_then_posts_with_the_attachment(tmp_path: Path) -> None:
    order: list[str] = []
    audio = tmp_path / "c.mp3"
    audio.write_bytes(b"x")

    def upload(instance, token, path, alt):
        order.append(f"upload:{alt}")
        return "9"

    def wait(instance, token, media_id, **_k):
        order.append(f"wait:{media_id}")

    def post(instance, token, text, visibility, **kw):
        order.append(f"post:{kw['media_ids']}:{kw['spoiler_text']}")
        return "https://m.example/@me/1"

    said: list[str] = []
    request = cp.PostRequest(
        "https://m.example", "tok", audio, "text", "alt", content_warning="audio"
    )
    url = cp.publish_clip(request, progress=said.append, upload=upload, wait=wait, post=post)
    assert url == "https://m.example/@me/1"
    assert order == ["upload:alt", "wait:9", "post:['9']:audio"]
    assert said == ["Uploading the audio.", "The server is processing the audio.", "Posting."]


def test_a_cancel_after_upload_posts_nothing(tmp_path: Path) -> None:
    posted: list[str] = []
    request = cp.PostRequest("https://m.example", "t", tmp_path / "c.mp3", "x", "")
    with pytest.raises(client.MastodonError, match="nothing was posted"):
        cp.publish_clip(
            request,
            cancelled=lambda: True,
            upload=lambda *a: "1",
            wait=lambda *a, **k: None,
            post=lambda *a, **k: posted.append("post") or "",
        )
    assert posted == []


def test_post_status_carries_media_ids_and_the_content_warning(monkeypatch) -> None:
    sent: dict[str, object] = {}

    def fake(method, url, *, data=None, token=None):
        sent.update(data or {})
        return {"url": "https://m.example/1"}

    monkeypatch.setattr(client, "_http_json", fake)
    client.post_status("m.example", "t", "hi", media_ids=["7"], spoiler_text=" cw ")
    assert sent["media_ids"] == ["7"] and sent["spoiler_text"] == "cw"
