"""GATE-CAPTURE-HELP: F1 help ships with every QUILL Capture surface and control.

The mirror of ``test_quillville_help_audit`` -- the same facts, judged against
Capture's catalogue (:mod:`quill.core.capture_surface_help`) and its own
inventory: every window title resolves to a purpose, every helpable control is
accounted for, and the wiring cannot silently disappear.
"""

from __future__ import annotations

from pathlib import Path

from quill.core import capture_surface_help as surface_help
from quill.tools import capture_help_audit

REPO = Path(__file__).resolve().parents[3]


def test_every_capture_window_title_has_an_authored_purpose() -> None:
    _sites, violations = capture_help_audit.scan()
    assert violations == [], "\n".join(
        f"{v.key}:{v.line}: {v.title!r} -- {v.reason}" for v in violations
    )


def test_control_inventory_matches_source_with_every_control_helped() -> None:
    sites, _violations = capture_help_audit.scan()
    committed = capture_help_audit.load_snapshot()
    live = capture_help_audit.build_snapshot(sites, committed)
    assert live == committed, (
        "Helpable-control sites changed. Run "
        "'python -m quill.tools.capture_help_audit --write', then author "
        "SetHelpText for each new site at its construction."
    )
    missing = sorted(key for key, status in committed.items() if status == "missing")
    assert missing == [], "These controls have no help: " + ", ".join(missing)
    assert set(committed.values()) <= capture_help_audit.STATUSES
    # Every Capture control writes its sentence where it is made: nothing is
    # merely classified (2026-12-23). Keep it that way.
    assert set(committed.values()) == {"helped"}


def test_the_f1_wiring_is_in_place() -> None:
    app = (REPO / "quill" / "apps" / "capture.py").read_text(encoding="utf-8")
    assert "app_context_help.activate(capture_surface_help.purpose_for_title)" in app


def test_the_exempt_titles_resolve() -> None:
    """The two windows whose titles the scan cannot read still have purposes."""
    from quill.apps.capture_effects import effects_title
    from quill.apps.capture_review import TITLE

    for title in (effects_title("Microphone"), f"{TITLE}: demo.mp4"):
        assert surface_help.is_known_title(title), title
        assert surface_help.purpose_for_title(title) != surface_help.GENERIC_PURPOSE
    assert set(capture_help_audit.TITLE_EXEMPT) == {
        "quill/apps/capture_effects.py::EffectsDialog.__init__",
        "quill/apps/capture_review.py::RecordingReviewDialog.__init__",
    }


def test_the_windows_capture_opens_are_answered_by_the_catalogue() -> None:
    from quill.apps import capture
    from quill.core.capture_documents import TITLES

    for title in (
        capture._TITLE,
        "Guided Setup",
        "QUILL Capture Preferences",
        "Capture Device Visibility",
        "Stereo position",
        "Windows from Firefox",
        "Microphone sound",
        "Check camera framing",
        "Global Hotkeys",
        *(f"{capture._TITLE} {name}" for name in TITLES.values()),
    ):
        assert surface_help.is_known_title(title), title
    assert surface_help.is_known_title("Help: Guided Setup")


def test_the_generic_purpose_is_the_floor_not_a_ceiling() -> None:
    assert surface_help.purpose_for_title("Some Brand-New Window") == surface_help.GENERIC_PURPOSE
    assert surface_help.purpose_for_title("QUILL Capture") != surface_help.GENERIC_PURPOSE
