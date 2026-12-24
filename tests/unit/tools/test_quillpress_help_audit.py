"""GATE-QUILLPRESS-HELP: F1 help ships with every QuillPress surface and control.

The mirror of ``test_capture_help_audit`` -- the same facts, judged against
QuillPress's catalogue (:mod:`quill.core.quillpress_surface_help`) and its own
inventory: every window title resolves to a purpose, every helpable control is
accounted for, and the wiring cannot silently disappear.
"""

from __future__ import annotations

from pathlib import Path

from quill.core import quillpress_surface_help as surface_help
from quill.tools import quillpress_help_audit

REPO = Path(__file__).resolve().parents[3]


def test_every_quillpress_window_title_has_an_authored_purpose() -> None:
    _sites, violations = quillpress_help_audit.scan()
    assert violations == [], "\n".join(
        f"{v.key}:{v.line}: {v.title!r} -- {v.reason}" for v in violations
    )


def test_control_inventory_matches_source_with_every_control_helped() -> None:
    sites, _violations = quillpress_help_audit.scan()
    committed = quillpress_help_audit.load_snapshot()
    live = quillpress_help_audit.build_snapshot(sites, committed)
    assert live == committed, (
        "Helpable-control sites changed. Run "
        "'python -m quill.tools.quillpress_help_audit --write', then author "
        "SetHelpText for each new site at its construction."
    )
    missing = sorted(key for key, status in committed.items() if status == "missing")
    assert missing == [], "These controls have no help: " + ", ".join(missing)
    assert set(committed.values()) == {"helped"}


def test_the_f1_wiring_is_in_place() -> None:
    app = (REPO / "quill" / "apps" / "quillpress.py").read_text(encoding="utf-8")
    assert "app_context_help.activate(quillpress_surface_help.purpose_for_title)" in app


def test_the_windows_quillpress_opens_are_answered_by_the_catalogue() -> None:
    from quill.apps import quillpress

    for title in (
        quillpress._TITLE,
        "Open from My Blog",
        "Check Before Publishing",
        "Publish on My Blog",
        "Update on My Blog",
        "Open Document as Page",
        "Undo Page Import",
        "Undo Publish Time",
        "Connect a WordPress Site",
        "Paste the Application Password",
        "New Post",
        "New Form",
        "Command Palette",
    ):
        assert surface_help.is_known_title(title), title
    assert surface_help.is_known_title("Help: Check Before Publishing")
    # An exact title still wins over the "New " prefix.
    assert surface_help.purpose_for_title("New Form") != surface_help.purpose_for_title("New Post")


def test_the_generic_purpose_is_the_floor_not_a_ceiling() -> None:
    assert surface_help.purpose_for_title("Some Brand-New Window") == surface_help.GENERIC_PURPOSE
    assert surface_help.purpose_for_title("QuillPress") != surface_help.GENERIC_PURPOSE
