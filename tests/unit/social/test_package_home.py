"""The standalone launcher must use the package covered by the shared gates."""

import runpy
import sys
from pathlib import Path


def test_launcher_calls_in_tree_package(monkeypatch):
    from quill.apps import social

    root = Path(__file__).resolve().parents[3]
    assert Path(social.__file__).resolve() == root / "quill/apps/social/__init__.py"
    monkeypatch.setattr(social, "main", lambda: 37)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    launcher = runpy.run_path(str(root / "standalone/social/launcher.py"))
    assert launcher["main"]() == 37


def test_social_delivers_one_announcement_and_status(monkeypatch):
    from types import SimpleNamespace

    from quill.apps.social.ui.announce import Announcer

    notices = []
    status = []
    monkeypatch.setattr(
        Announcer, "_make_speaker", lambda self: SimpleNamespace(announce=notices.append)
    )
    host = SimpleNamespace(GetStatusBar=lambda: True, SetStatusText=status.append)
    Announcer(host)._emit("Draft saved.", False)
    assert [event.text for event in notices] == status == ["Draft saved."]


def test_dialog_help_uses_static_purpose_without_private_feed_name():
    from quill.apps.social.surface_help import purpose_for_title

    assert "account" in purpose_for_title("Compose")
    assert purpose_for_title("Feed settings: Local example") == (
        "Set the refresh interval and article rules for this feed."
    )
    assert purpose_for_title("Unknown dialog") == ""


def test_all_social_help_sites_and_variable_dialog_titles():
    from quill.apps.social import __title__, surface_help
    from quill.tools import social_help_audit as audit

    sites, violations = audit.scan()
    assert not violations
    assert sites and all(site.helped_inline for site in sites)
    assert audit.build_snapshot(sites) == audit.load_snapshot()
    for title in (
        __title__,
        "Reply",
        "Compose",
        "New Smart Folder",
        "Edit Smart Folder",
        "New Filter",
        "Edit Filter",
        "Accessibility check",
        "Summary",
        "Insights",
        "Send to QUILL",
    ):
        assert surface_help.purpose_for_title(title), title
