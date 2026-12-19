"""The staged v1 transition uses disposable keys and a synthetic local feed."""

import base64
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

from nacl.signing import SigningKey

from quill.core import updates
from quill.core.updater import channels, feed_fetch
from quill.ui import main_frame_updates as ui
from scripts import generate_update_feed as publisher


def test_required_publication_round_trips_before_replacing_output(tmp_path, monkeypatch):
    key = SigningKey.generate()
    monkeypatch.setattr(
        updates, "_feed_public_key_b64", lambda: base64.b64encode(bytes(key.verify_key)).decode()
    )
    monkeypatch.delenv("QUILL_UPDATE_MANIFEST_KEY", raising=False)
    output = tmp_path / "synthetic.json"
    output.write_text("previous", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "generate_update_feed",
            "--version",
            "9.8.7",
            "--output",
            str(output),
            "--download-url",
            "https://github.com/Community-Access/quill/releases/download/v9.8.7/fixture.exe",
            "--require-ed25519",
        ],
    )
    for seed in ("", base64.b64encode(bytes(SigningKey.generate())).decode()):
        monkeypatch.setenv("QUILL_FEED_SIGNING_KEY", seed)
        assert publisher.main() != 0
        assert output.read_text(encoding="utf-8") == "previous"
    monkeypatch.setenv("QUILL_FEED_SIGNING_KEY", base64.b64encode(bytes(key)).decode())
    assert publisher.main() == 0
    monkeypatch.setenv("QUILL_REQUIRE_SIGNED_FEED", "1")
    manifest = updates.parse_update_manifest(output.read_text(encoding="utf-8"))
    assert updates.verify_manifest_ed25519(manifest) is True


def test_required_check_refuses_unsigned_fallback_when_manifest_is_missing(monkeypatch):
    monkeypatch.setenv("QUILL_REQUIRE_SIGNED_FEED", "1")
    frame = Mock(
        _wx=SimpleNamespace(),
        settings=SimpleNamespace(),
        _updates=SimpleNamespace(current_version="1.2.3"),
        _update_check_in_progress=False,
    )
    frame._run_held_update_offer.return_value = False
    with (
        patch.object(ui, "save_settings"),
        patch.object(channels, "load_channels", return_value=channels.ChannelsFile()),
        patch.object(updates, "fetch_update_manifest", side_effect=ValueError("not verified")),
        patch.object(updates, "fetch_releases", return_value=[]) as fallback,
        patch.object(updates, "running_portable", return_value=False),
        patch.object(feed_fetch, "fetch_feed", return_value=SimpleNamespace(status="missing")),
    ):
        ui.UpdatesMixin.check_for_updates(frame)
    fallback.assert_not_called()
    manifest, releases, error = frame._on_update_fetch_done.call_args.args[:3]
    assert manifest is None and not releases and error


def test_environment_cannot_disable_later_release_policy(monkeypatch):
    monkeypatch.setattr(updates, "_REQUIRE_SIGNED_MANIFEST", True)
    monkeypatch.setenv("QUILL_REQUIRE_SIGNED_FEED", "0")
    assert updates.signed_manifest_required()


def test_feed_job_prepares_signing_dependency_before_release():
    from pathlib import Path

    text = (
        Path(__file__).resolve().parents[3] / ".github/workflows/windows-release.yml"
    ).read_text(encoding="utf-8")
    job = text.split("\n  release:\n", 1)[1].split("\n  build:", 1)[0]
    assert job.index("pip install PyNaCl==") < job.index("Create GitHub release")
    assert job.index("Create GitHub release") < job.index(
        "generate_update_feed.py --require-ed25519"
    )
