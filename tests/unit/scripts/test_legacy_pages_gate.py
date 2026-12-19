"""Offline Pages checks. Neither signing key leaves this synthetic fixture."""

import base64
import hashlib
import json
from pathlib import Path

import pytest
from nacl.signing import SigningKey

from quill.core import updates
from quill.core.updater import feed
from scripts import generate_update_feed


def test_only_reviewed_dual_signed_feed_can_enable_hidden_path(tmp_path, monkeypatch):
    from scripts.validate_legacy_pages import validate

    legacy = SigningKey.generate()
    catalog = SigningKey.generate()
    monkeypatch.setattr(
        updates, "_feed_public_key_b64", lambda: base64.b64encode(bytes(legacy.verify_key)).decode()
    )
    monkeypatch.setattr(feed, "trusted_feed_keys", lambda: [bytes(catalog.verify_key)])
    monkeypatch.delenv("QUILL_UPDATE_MANIFEST_KEY", raising=False)
    monkeypatch.setenv("QUILL_FEED_SIGNING_KEY", base64.b64encode(bytes(legacy)).decode())
    url = "https://github.com/Community-Access/quill/releases/download/v9.9.0-beta.2/fixture.exe"
    candidate = generate_update_feed.build_payload(version="9.9.0 Beta 2", download_url=url)
    root = tmp_path / "updates"
    v2 = root / "v2"
    v2.mkdir(parents=True)
    path = root / ".quill-update-feed-v1.json"

    def write_candidate(payload):
        path.write_text(json.dumps(payload), encoding="utf-8")
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def listing(asset_url=url, app="quill", channel="beta", expires="2099-01-01T00:00:00Z"):
        data = json.dumps({
            "format": feed.FEED_FORMAT,
            "app": app,
            "sequence": 1,
            "expires_at": expires,
            "releases": [
                {
                    "version": "9.9.0-beta.2",
                    "channels": [channel],
                    "assets": [
                        {
                            "url": asset_url,
                            "kind": "installer",
                            "name": "fixture.exe",
                            "size": 8,
                            "sha256": "a" * 64,
                        }
                    ],
                }
            ],
        }).encode()
        (v2 / "quill.json").write_bytes(data)
        (v2 / "quill.json.sig").write_text(
            "sig: " + base64.b64encode(catalog.sign(data).signature).decode(), encoding="ascii"
        )

    digest = write_candidate(candidate)
    listing()
    validate(tmp_path, digest)
    for approval in ("", "0" * 64):
        with pytest.raises(ValueError):
            validate(tmp_path, approval)
    for bad in (
        dict(candidate, signature_ed25519=""),
        dict(candidate, signature_ed25519="invalid"),
    ):
        with pytest.raises(ValueError):
            validate(tmp_path, write_candidate(bad))
    digest = write_candidate(candidate)
    for changes in (
        {"asset_url": url + ".other"},
        {"channel": "dev"},
        {"expires": "2000-01-01T00:00:00Z"},
    ):
        listing(**changes)
        with pytest.raises(ValueError):
            validate(tmp_path, digest)
    listing()
    (v2 / "quill.json.sig").write_text("missing", encoding="ascii")
    with pytest.raises(ValueError):
        validate(tmp_path, digest)
    listing()
    (root / ".other").write_text("unrelated", encoding="ascii")
    with pytest.raises(ValueError):
        validate(tmp_path, digest)


def test_pages_keeps_hidden_files_disabled_without_approval():
    text = (Path(__file__).resolve().parents[3] / ".github/workflows/github-pages.yml").read_text(
        encoding="utf-8"
    )
    assert "vars.QUILL_APPROVED_V1_SHA256 != ''" in text
    assert "include-hidden-files: ${{ steps.legacy_feed.outcome == 'success' }}" in text
    assert text.index("python -m scripts.validate_legacy_pages") < text.index(
        "actions/upload-pages-artifact"
    )
