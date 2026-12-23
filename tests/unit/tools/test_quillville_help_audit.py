"""GATE-QUILLVILLE-HELP: F1 help ships with every QuillVille surface and control.

The mirror of ``test_transcribe_help_audit`` -- the same facts, judged against
QuillVille's catalogue (:mod:`quill.core.quillville.surface_help`) and its own
inventory: every window title resolves to a purpose, every helpable control is
accounted for, and the wiring cannot silently disappear.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.quillville import surface_help
from quill.tools import quillville_help_audit

REPO = Path(__file__).resolve().parents[3]


def test_every_quillville_window_title_has_an_authored_purpose() -> None:
    _sites, violations = quillville_help_audit.scan()
    assert violations == [], "\n".join(
        f"{v.key}:{v.line}: {v.title!r} -- {v.reason}" for v in violations
    )


def test_control_inventory_matches_source_with_nothing_missing() -> None:
    sites, _violations = quillville_help_audit.scan()
    committed = quillville_help_audit.load_snapshot()
    live = quillville_help_audit.build_snapshot(sites, committed)
    assert live == committed, (
        "Helpable-control sites changed. Run "
        "'python -m quill.tools.quillville_help_audit --write', then author "
        "SetHelpText for each new site (or classify it deliberately)."
    )
    missing = sorted(key for key, status in committed.items() if status == "missing")
    assert missing == [], "These controls have no help: " + ", ".join(missing)
    assert set(committed.values()) <= quillville_help_audit.STATUSES


def test_the_f1_wiring_is_in_place() -> None:
    app = (REPO / "quill" / "apps" / "quillville.py").read_text(encoding="utf-8")
    assert "app_context_help.activate(surface_help.purpose_for_title)" in app


def test_the_report_window_titles_its_callers_give_resolve() -> None:
    """The exempt TextReportDialog takes its title from these three callers."""
    tools = (REPO / "quill" / "apps" / "quillville_tools.py").read_text(encoding="utf-8")
    actions = (REPO / "quill" / "apps" / "quillville_actions.py").read_text(encoding="utf-8")
    assert '_FAMILY_TITLE = "Check the Family"' in tools
    assert 'f"Update Notes for {row.app.name}"' in actions
    assert 'f"Update {row.app.name}"' in actions
    assert surface_help.is_known_title("Check the Family")
    notes = surface_help.purpose_for_title("Update Notes for Quill Radio")
    question = surface_help.purpose_for_title("Update Quill Radio")
    assert notes != question != surface_help.GENERIC_PURPOSE
    assert "Cancel" in question
    # An exact title still wins over the "Update " prefix.
    assert surface_help.purpose_for_title("Update downloaded") != question


def test_the_windows_quillville_opens_are_answered_by_the_catalogue() -> None:
    for title in (
        "QuillVille",
        "Back Up Family Settings",
        "Restore Family Settings",
        "Find a Setting or Command",
        "Update downloaded",
        "Release Channel: QuillVille",
    ):
        assert surface_help.is_known_title(title), title
    assert surface_help.is_known_title("Help: Check the Family")


def test_the_generic_purpose_is_the_floor_not_a_ceiling() -> None:
    assert surface_help.purpose_for_title("Some Brand-New Window") == surface_help.GENERIC_PURPOSE
    assert surface_help.purpose_for_title("QuillVille") != surface_help.GENERIC_PURPOSE
