"""Every app that opens a window also writes quill.log.

Quill Cast shipped without one until 2026-12-06: its downloader logged a full
account of every failed download ("Podcast download stopped: host=... error=..."),
and the line went nowhere, so a tester whose downloads kept timing out had
nothing to send. An app's log is set up in its ``main()`` by
``quill.stability.logging_config.configure_logging``; this finds every module
under ``quill/apps`` that builds a ``wx.App`` and checks that it does.
"""

from __future__ import annotations

import ast
from pathlib import Path

APPS = Path(__file__).resolve().parents[3] / "quill" / "apps"

#: Apps that still start without a log. This list may only shrink: fix one by
#: calling configure_logging in its main(), then remove it here.
NO_LOG_YET = {
    "beacon/app.py",
    "lite_check.py",  # a short diagnostic run, not an app a user keeps open
    "quillgithub.py",
    "quillpress.py",
    "scan.py",  # left until the open Scan pull requests have merged
}


def _calls(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute):
                names.add(func.attr)
            elif isinstance(func, ast.Name):
                names.add(func.id)
    return names


def _app_modules() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for path in sorted(APPS.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        calls = _calls(tree)
        source = path.read_text(encoding="utf-8")
        if "wx.App(" in source and "App" in calls:
            found[path.relative_to(APPS).as_posix()] = calls
    return found


def test_every_app_writes_a_log() -> None:
    missing = sorted(
        name
        for name, calls in _app_modules().items()
        if "configure_logging" not in calls and name not in NO_LOG_YET
    )
    assert not missing, f"These apps open a window but never set up quill.log: {missing}"


def test_cast_writes_a_log() -> None:
    assert "configure_logging" in _app_modules()["podcasts.py"]


def test_the_exemption_list_only_names_apps_still_without_a_log() -> None:
    modules = _app_modules()
    stale = sorted(
        name for name in NO_LOG_YET if name not in modules or "configure_logging" in modules[name]
    )
    assert not stale, f"Remove these from NO_LOG_YET, they now log or are gone: {stale}"
