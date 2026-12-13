"""QUILL Scan's Help > Check for Updates, Report an Issue and Email Support."""

from types import SimpleNamespace

import pytest

from quill.apps import scan_help_commands as help_commands
from quill.apps.scan_help_commands import ScanHelpCommands


class Bare(ScanHelpCommands):
    closed = False

    def __init__(self):
        self.said = []
        self.closes = 0

    def _announce(self, message):
        self.said.append(message)

    def Close(self):  # noqa: N802 - wx's name
        self.closes += 1


@pytest.fixture
def boxes(monkeypatch):
    shown = []
    monkeypatch.setattr(
        help_commands,
        "show_message_box",
        lambda message, caption, *_a, **_k: shown.append((caption, message)),
    )
    return shown


def _release(version):
    return SimpleNamespace(
        version=version,
        download_url=f"https://github.com/Community-Access/quill/releases/download/"
        f"quill-quillscan-v{version}/QuillScan-Setup-{version}-x64os.exe",
        notes="",
        prerelease=False,
        published_at="",
    )


def test_a_newer_release_is_offered_and_downloaded(monkeypatch):
    window = Bare()
    offered, downloaded = [], []
    monkeypatch.setattr(help_commands, "installed", lambda: "1.1.0+1")

    def offer(parent, **kwargs):
        offered.append((parent, kwargs["app_name"], kwargs["release"].version))
        return "update"

    monkeypatch.setattr("quill.ui.update_notice.show_update_available", offer)
    monkeypatch.setattr(
        window, "_download_update", lambda release, portable: downloaded.append(release.version)
    )
    window._offer_update([_release("1.1.0-build.1"), _release("1.1.1-build.1")], False)
    assert offered == [(window, "QUILL Scan", "1.1.1-build.1")]
    assert downloaded == ["1.1.1-build.1"]


def test_the_same_version_is_up_to_date(monkeypatch, boxes):
    window = Bare()
    monkeypatch.setattr(help_commands, "installed", lambda: "1.1.1+1")
    monkeypatch.setattr(
        "quill.ui.update_notice.show_update_available",
        lambda *_a, **_k: pytest.fail("nothing newer was offered"),
    )
    window._offer_update([_release("1.1.1-build.1")], False)
    assert [caption for caption, _message in boxes] == ["Check for Updates"]


def test_a_closed_window_is_left_alone(monkeypatch, boxes):
    window = Bare()
    window.closed = True
    window._offer_update([_release("9.0.0")], False)
    assert boxes == []


def test_check_runs_off_the_ui_thread_and_reports_failure(monkeypatch):
    window = Bare()
    calls = []

    def submit(name, func, *, on_success, on_failure):
        calls.append(name)
        on_failure(name, OSError("offline"))

    monkeypatch.setattr("quill.ui.update_download.thread_submit", submit)
    after = []
    monkeypatch.setattr(help_commands.wx, "CallAfter", lambda fn, *args: after.append((fn, args)))
    window.check_for_updates()
    assert calls == ["scan-update-check"]
    assert window.said == ["Checking for updates"]
    ((fn, args),) = after
    assert fn == window._update_message
    assert "offline" in args[0]


def test_releases_ask_for_scan_assets_only(monkeypatch):
    seen = {}

    def fetch(prefix, url, **kwargs):
        seen.update(prefix=prefix, url=url, **kwargs)
        return []

    monkeypatch.setattr("quill.core.updates.fetch_app_releases", fetch)
    help_commands.releases(True)
    assert seen == {
        "prefix": "QuillScan",
        "url": "https://api.github.com/repos/Community-Access/quill/releases",
        "prefer_portable": True,
        "match_edition": False,
    }


def test_report_an_issue_opens_the_family_support_form(monkeypatch):
    window = Bare()
    opened = []
    monkeypatch.setattr(help_commands, "installed", lambda: "1.1.1+1")
    monkeypatch.setattr(
        "quill.ui.support_dialog.open_support_message",
        lambda host, **kwargs: opened.append((host, kwargs)),
    )
    window.report_issue()
    assert opened == [(window, {"source_app": "QUILL Scan", "app_version": "1.1.1+1"})]


def test_email_support_writes_to_the_help_desk(monkeypatch, boxes):
    window = Bare()
    urls = []
    monkeypatch.setattr(help_commands, "installed", lambda: "1.1.1+1")
    monkeypatch.setattr(help_commands.webbrowser, "open", lambda url: urls.append(url) or True)
    window.email_support()
    assert urls == ["mailto:support@community-access.org?subject=QUILL%20Scan%201.1.1%2B1"]
    assert window.said == ["Opening your mail program."]
    assert boxes == []


def test_email_support_without_a_mail_program_gives_the_address(monkeypatch, boxes):
    window = Bare()
    monkeypatch.setattr(help_commands.webbrowser, "open", lambda url: False)
    window.email_support()
    ((caption, message),) = boxes
    assert caption == "Email Support"
    assert "support@community-access.org" in message
