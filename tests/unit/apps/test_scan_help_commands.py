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


def test_check_runs_off_the_ui_thread_and_reports_failure(monkeypatch, wx_call_after):
    window = Bare()
    calls = []

    def submit(name, func, *, on_success, on_failure):
        calls.append(name)
        on_failure(name, OSError("offline"))

    monkeypatch.setattr("quill.ui.update_download.thread_submit", submit)
    after = wx_call_after(lambda *args, **kwargs: None)
    window.check_for_updates()
    assert calls == ["scan-update-check"]
    assert window.said == ["Checking for updates"]
    ((fn, args, kwargs),) = after.calls
    assert fn == window._update_message
    assert "offline" in args[0]
    assert not kwargs


def test_releases_ask_for_scan_assets_only(monkeypatch):
    """With no signed list published, the GitHub listing, Scan's assets only."""
    seen = {}

    def fetch(prefix, url, **kwargs):
        seen.update(prefix=prefix, url=url, **kwargs)
        return []

    monkeypatch.setattr(
        "quill.core.updater.feed_fetch.fetch_feed",
        lambda *_a, **_k: SimpleNamespace(status="missing", usable=False, feed=None, reason=""),
    )
    monkeypatch.setattr("quill.core.updates.fetch_app_releases", fetch)
    help_commands.releases(True)
    assert seen == {
        "prefix": "QuillScan",
        "url": "https://api.github.com/repos/Community-Access/quill/releases",
        "prefer_portable": True,
        "match_edition": False,
    }


def test_releases_read_scans_signed_list_like_every_family_app(monkeypatch):
    """Scan is on the signed v2 feed from 1.3.0: the check reads its list
    (``releases_for_check``), and a portable copy also hears of installer-only
    builds, after its own, so it can say a newer version has only an installer."""
    seen = {}
    portable_offer, setup_offer = _release("1.4.0-build.1"), _release("1.5.0-build.1")

    def check(app_key, legacy, *, portable, setup_only=None):
        seen.update(app_key=app_key, portable=portable, collects=setup_only is not None)
        if setup_only is not None:
            setup_only.append(setup_offer)
        return [portable_offer]

    monkeypatch.setattr("quill.core.updater.feed_fetch.releases_for_check", check)
    assert help_commands.releases(True) == [portable_offer, setup_offer]
    assert seen == {"app_key": "quillscan", "portable": True, "collects": True}
    assert help_commands.releases(False) == [portable_offer]
    assert seen == {"app_key": "quillscan", "portable": False, "collects": False}


def test_scan_has_an_updater_profile_for_its_release_channel():
    from quill.core.updater.profiles import PROFILES

    profile = PROFILES[help_commands.APP_KEY]
    assert profile.display_name == "QUILL Scan"
    assert not profile.uses_shared_runtime  # Scan bundles its own Python


def test_the_release_channel_window_installs_through_scans_own_download(monkeypatch):
    window = Bare()
    taken = []
    monkeypatch.setattr(help_commands, "_portable", lambda: True)
    monkeypatch.setattr(
        window, "_download_update", lambda release, portable: taken.append((release, portable))
    )
    release = _release("1.4.0-build.1")
    window._download_app_update(release)
    assert taken == [(release, True)]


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


@pytest.fixture
def mail(monkeypatch):
    """The family's mail handoff with no real clipboard and no real mail program."""
    from quill.ui import mail_handoff

    seen = {"copied": [], "opened": [], "answer": True, "boxes": []}
    monkeypatch.setattr(
        mail_handoff,
        "copy_to_clipboard",
        lambda _host, text: seen["copied"].append(text) or True,
    )
    monkeypatch.setattr(
        mail_handoff,
        "launch_address",
        lambda url: seen["opened"].append(url) or seen["answer"],
    )
    monkeypatch.setattr(
        mail_handoff, "_box", lambda _host, text, title: seen["boxes"].append((title, text))
    )
    return seen


def test_email_support_writes_to_the_help_desk(monkeypatch, mail):
    window = Bare()
    monkeypatch.setattr(help_commands, "installed", lambda: "1.1.1+1")
    window.email_support()
    assert mail["opened"] == [
        "mailto:support@community-access.org?subject=QUILL%20Scan%201.1.1%2B1"
    ]
    # The clipboard first, whatever the mail program does (quill.ui.mail_handoff).
    assert mail["copied"] == ["To: support@community-access.org\nSubject: QUILL Scan 1.1.1+1\n\n"]
    (said,) = window.said
    assert "clipboard" in said
    assert mail["boxes"] == []


def test_email_support_without_a_mail_program_gives_the_address(monkeypatch, mail):
    window = Bare()
    monkeypatch.setattr(help_commands, "installed", lambda: "1.1.1+1")
    mail["answer"] = False
    window.email_support()
    ((caption, message),) = mail["boxes"]
    assert caption == "Email Support"
    assert "support@community-access.org" in message
    assert mail["copied"]  # copied before Windows was asked
