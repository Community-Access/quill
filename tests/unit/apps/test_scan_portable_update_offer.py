"""Scan update offers must respect the packaged edition."""

from types import SimpleNamespace

import pytest

from quill.apps import scan_help_commands
from quill.core.updates import GitHubRelease
from quill.ui import update_notice


def _release(version, edition):
    extension = "zip" if edition == "Portable" else "exe"
    url = (
        f"https://github.com/Community-Access/quill/releases/download/quillscan-{version}/"
        f"QuillScan-{edition}-{version}-amd64.{extension}"
    )
    return GitHubRelease(
        version=version, download_url=url, published_at="", notes="", prerelease=False
    )


@pytest.mark.parametrize(
    ("portable", "include_zip", "expected"),
    [(True, False, None), (True, True, "2.0.0"), (False, False, "3.0.0")],
)
def test_scan_offers_only_usable_updates(monkeypatch, portable, include_zip, expected):
    monkeypatch.setattr(scan_help_commands, "installed", lambda: "1.0.0")
    releases = [_release("3.0.0", "Setup")]
    if include_zip:
        releases.append(_release("2.0.0", "Portable"))

    messages = []
    offers = []
    downloads = []

    def offer(_host, *, release, **_kwargs):
        offers.append(release.version)
        return "update"

    monkeypatch.setattr(update_notice, "show_update_available", offer)
    host = SimpleNamespace(
        _announce=lambda _text: None,
        _update_message=messages.append,
        _download_update=lambda release, edition: downloads.append((release.version, edition)),
    )
    scan_help_commands.ScanHelpCommands._offer_update(host, releases, portable)

    if expected is None:
        assert offers == downloads == []
        assert len(messages) == 1
        assert "version 3.0.0" in messages[0] and "no portable download" in messages[0]
    else:
        assert offers == [expected]
        assert downloads == [(expected, portable)]
        assert not messages
