"""Offline Pages checks. Neither signing key leaves this synthetic fixture."""

import base64
import hashlib
import json
from dataclasses import replace

import pytest
from nacl.signing import SigningKey

from quill.core import updates
from quill.core.updater import feed
from scripts import generate_update_feed


def test_only_approved_signed_full_editor_candidate_passes_offline(tmp_path, monkeypatch):
    from scripts.validate_legacy_pages import Approval, main, validate

    legacy = SigningKey.generate()
    catalog = SigningKey.generate()
    monkeypatch.setattr(
        updates, "_feed_public_key_b64", lambda: base64.b64encode(bytes(legacy.verify_key)).decode()
    )
    monkeypatch.setattr(feed, "trusted_feed_keys", lambda: [bytes(catalog.verify_key)])
    monkeypatch.delenv("QUILL_UPDATE_MANIFEST_KEY", raising=False)
    monkeypatch.setenv("QUILL_FEED_SIGNING_KEY", base64.b64encode(bytes(legacy)).decode())
    url = (
        "https://github.com/Community-Access/quill/releases/download/v1.0.0/"
        "Quill-for-All-Setup-1.0.0.exe"
    )
    candidate = generate_update_feed.build_payload(version="1.0.0", download_url=url)
    root = tmp_path / "site" / "updates"
    v2 = root / "v2"
    v2.mkdir(parents=True)
    path = root / ".quill-update-feed-v1.json"

    def write_candidate(payload):
        path.write_text(json.dumps(payload), encoding="utf-8")
        return hashlib.sha256(path.read_bytes()).hexdigest()

    installer = tmp_path / "Quill-for-All-Setup-1.0.0.exe"
    installer.write_bytes(b"synthetic installer")
    approved_hash = hashlib.sha256(installer.read_bytes()).hexdigest()
    staged = tmp_path / "site"

    def listing(
        asset_url=url,
        app="quill",
        channel="stable",
        version="1.0.0",
        size=19,
        expires="2099-01-01T00:00:00Z",
    ):
        data = json.dumps({
            "format": feed.FEED_FORMAT,
            "app": app,
            "sequence": 1,
            "expires_at": expires,
            "releases": [
                {
                    "version": version,
                    "channels": [channel],
                    "assets": [
                        {
                            "url": asset_url,
                            "kind": "installer",
                            "name": "Quill-for-All-Setup-1.0.0.exe",
                            "size": size,
                            "sha256": approved_hash,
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
    expected = Approval("1.0.0", "stable", url, approved_hash, digest)
    main([
        str(staged),
        str(installer),
        "--version",
        "1.0.0",
        "--channel",
        "stable",
        "--url",
        url,
        "--installer-sha256",
        approved_hash,
        "--manifest-sha256",
        digest,
    ])
    for mismatch in (
        {"channel": "beta"},
        {"version": "0.9.0 Beta 2"},
        {"url": url + ".other"},
        {"installer_sha256": "0" * 64},
    ):
        with pytest.raises(ValueError):
            validate(staged, installer, replace(expected, **mismatch))
    installer.write_bytes(b"incorrect installer")
    with pytest.raises(ValueError):
        validate(staged, installer, expected)
    installer.write_bytes(b"synthetic installer")
    for approval in ("", "0" * 64):
        with pytest.raises(ValueError):
            validate(staged, installer, replace(expected, manifest_sha256=approval))
    for bad in (
        dict(candidate, signature_ed25519=""),
        dict(candidate, signature_ed25519="invalid"),
    ):
        with pytest.raises(ValueError):
            validate(staged, installer, replace(expected, manifest_sha256=write_candidate(bad)))
    digest = write_candidate(candidate)
    for changes in (
        {"asset_url": url + ".other"},
        {"channel": "dev"},
        {"app": "scan"},
        {"version": "0.9.0-beta.2"},
        {"size": 18},
        {"expires": "2000-01-01T00:00:00Z"},
    ):
        listing(**changes)
        with pytest.raises(ValueError):
            validate(staged, installer, expected)
    listing()
    (v2 / "quill.json.sig").write_text("missing", encoding="ascii")
    with pytest.raises(ValueError):
        validate(staged, installer, expected)
    listing()
    (staged / ".other").write_text("unrelated", encoding="ascii")
    with pytest.raises(ValueError):
        validate(staged, installer, expected)
