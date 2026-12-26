from dataclasses import replace
from pathlib import Path

import pytest

from quill.core.capture_documents import DOCUMENTS, document_candidates
from quill.core.capture_updates import APP_KEY, capture_offer, load_capture_releases
from quill.core.quillville.signs import is_lit
from quill.core.release_catalog import product, version_parts
from quill.core.updater.feed import FeedAsset, FeedRelease, ReleaseFeed
from quill.core.updater.feed_fetch import FeedCheckFailed, FeedOffer, FeedResult

TAG = "quill-capture-v1.0.0"
PREFIX = "https://github.com/Community-Access/quill/releases/download"
HASH = "b" * 64


def feed(app="capture", *, name="QuillCapture-Setup-1.0.0-x64os.exe", channel="stable", tag=TAG):
    release = FeedRelease(
        "1.0.0",
        tag,
        (channel,),
        (FeedAsset("installer", name, f"{PREFIX}/{tag}/{name}", 500, HASH),),
    )
    return ReleaseFeed(
        app=app, app_name=app, sequence=1, generated_at="", expires_at="", releases=(release,)
    )


def test_capture_has_own_held_catalogue_identity_and_real_version():
    capture = product(APP_KEY)
    assert capture.changelog == "standalone/capture/CHANGELOG.md"
    assert capture.tag_prefix == "quill-capture-v"
    assert capture.asset_prefix == "QuillCapture"
    assert not capture.shared_runtime
    assert capture.wave == "held"
    assert not is_lit(APP_KEY)  # no signed release yet: its house is dark
    assert version_parts(APP_KEY) == ("1.0.0", 1)


def test_help_opens_packaged_html_before_source_markdown():
    paths = document_candidates(
        "userguide", app_roots=(Path("/installed"),), repo_root=Path("/repo")
    )
    assert paths == [
        Path("/installed/docs/userguide.html"),
        Path("/installed/docs/userguide.md"),
        Path("/repo/standalone/capture/docs/userguide.html"),
        Path("/repo/standalone/capture/docs/userguide.md"),
    ]


@pytest.mark.parametrize("stem", [entry[0] for entry in DOCUMENTS])
def test_menu_help_targets_exist_and_render_as_local_html(stem):
    from quill.core.browser_preview import render_preview_html

    root = Path(__file__).resolve().parents[3]
    path = next(
        entry
        for entry in document_candidates(stem, app_roots=(), repo_root=root)
        if entry.is_file()
    )
    source = path.read_text(encoding="utf-8")
    html = (
        source
        if path.suffix == ".html"
        else render_preview_html("QUILL Capture", source, "markdown")
    )
    assert "<h1" in html
    assert "QUILL Capture" in html


def test_unknown_help_stem_cannot_point_outside_app():
    with pytest.raises(ValueError, match="Unknown"):
        document_candidates("../other", app_roots=(), repo_root=Path("/repo"))


def test_load_uses_only_capture_feed_and_returns_compatible_stable_offer():
    checked = []

    def fake_fetch(key):
        checked.append(key)
        return FeedResult("ok", feed())

    offers = load_capture_releases(False, fetch=fake_fetch)
    assert checked == [APP_KEY]
    assert [offer.tag for offer in offers] == [TAG]
    assert offers[0].download_digest == HASH
    assert offers[0].size == 500


@pytest.mark.parametrize(
    ("status", "fragment"),
    [
        ("missing", "No signed QUILL Capture release"),
        ("offline", "offline"),
        ("invalid", "could not be verified"),
        ("unreachable", "could not be verified"),
    ],
)
def test_no_fallback_on_missing_offline_or_unverified_feed(status, fragment):
    with pytest.raises(FeedCheckFailed, match=fragment):
        load_capture_releases(False, fetch=lambda _key: FeedResult(status))


def test_rejects_wrong_app_tag_artifact_and_channel():
    for wrong in (
        feed(app="studio"),
        feed(tag="quill-studio-v1.0.0"),
        feed(name="QuillScan-Setup-1.0.0-x64os.exe"),
        feed(name="QuillCapture-Setup-1.0.0-arm64.exe"),
        feed(channel="beta"),
    ):
        with pytest.raises(FeedCheckFailed):
            load_capture_releases(False, fetch=lambda _key, wrong=wrong: FeedResult("ok", wrong))


def test_rejects_bad_digest_size_foreign_repo_and_wrong_edition():
    correct = FeedOffer(
        "1.0.0",
        f"{PREFIX}/{TAG}/QuillCapture-Portable-1.0.0-amd64.zip",
        "",
        "",
        False,
        ("stable",),
        HASH,
        800,
        TAG,
    )
    assert capture_offer(correct, portable=True)
    assert not capture_offer(correct, portable=False)
    assert not capture_offer(replace(correct, size=0), portable=True)
    assert not capture_offer(replace(correct, download_digest="wrong"), portable=True)
    assert not capture_offer(
        replace(
            correct, download_url=correct.download_url.replace("Community-Access", "somewhere-else")
        ),
        portable=True,
    )
