"""GATE-SCAN-HELP: F1 help ships with every QUILL Scan surface and control.

The mirror of ``test_weather_help_audit`` -- the same three facts, judged
against QUILL Scan's own catalogue (:mod:`quill.io.scanning.surface_help`,
authored 2026-12-23) and its own inventory:

1. **Every window title resolves to a purpose.** A new ``wx.Frame`` /
   ``wx.Dialog`` in ``quill/apps/scan*.py`` whose title has no entry fails
   here, so a window cannot ship without saying what it is for.
2. **Every helpable control is accounted for.** The committed inventory
   classifies every construction site; a brand-new site is ``missing`` until
   a human either authors help or classifies it -- and ``missing`` fails.
3. **The wiring cannot silently disappear.** Scan activates the shared engine
   with its own resolver; activating it bare is what left every Scan window
   answering F1 with the generic paragraph until 2026-12-23.
"""

from __future__ import annotations

from pathlib import Path

from quill.io.scanning import surface_help
from quill.tools import scan_help_audit

REPO = Path(__file__).resolve().parents[3]


def test_every_scan_window_title_has_an_authored_purpose() -> None:
    _sites, violations = scan_help_audit.scan()
    assert violations == [], "\n".join(
        f"{v.key}:{v.line}: {v.title!r} -- {v.reason}" for v in violations
    )


def test_control_inventory_matches_source_with_nothing_missing() -> None:
    sites, _violations = scan_help_audit.scan()
    committed = scan_help_audit.load_snapshot()
    live = scan_help_audit.build_snapshot(sites, committed)
    assert live == committed, (
        "Helpable-control sites changed. Run "
        "'python -m quill.tools.scan_help_audit --write', then author "
        "SetHelpText for each new site (or classify it deliberately) -- a "
        "control without help is a question F1 cannot answer."
    )
    missing = sorted(key for key, status in committed.items() if status == "missing")
    assert missing == [], (
        "These controls have no help and no reviewed classification: " + ", ".join(missing)
    )
    assert set(committed.values()) <= scan_help_audit.STATUSES


def test_every_scan_control_is_helped_inline() -> None:
    """Scan was brought to full inline coverage; no classification stands in for it."""
    committed = scan_help_audit.load_snapshot()
    assert committed, "the Scan inventory is empty -- the scan found nothing"
    assert set(committed.values()) == {"helped"}


def test_the_f1_wiring_is_in_place() -> None:
    scan_app = (REPO / "quill" / "apps" / "scan.py").read_text(encoding="utf-8")
    assert "app_context_help.activate(surface_help.purpose_for_title)" in scan_app


def test_the_exempt_titles_still_resolve_to_their_purposes() -> None:
    """The titles the scan cannot read are the ones its exemptions promise."""
    for title in (
        "Page 3 information",
        "Check this PC",
        "Ask About This Page, page 2",
        "Explain Handwriting, Chart or Diagram, page 2",
        "Compare OCR models, page 4",
        "Review online OCR request",
        "Compare online OCR",
        "Review AI quality check",
        "Edit scanner profile: Letters",
    ):
        assert surface_help.is_known_title(title), title
        assert surface_help.purpose_for_title(title) != surface_help.GENERIC_PURPOSE, title


def test_the_generic_purpose_is_the_floor_not_a_ceiling() -> None:
    assert surface_help.purpose_for_title("Some Quillin Window") == surface_help.GENERIC_PURPOSE
    assert not surface_help.is_known_title("Some Quillin Window")
    assert surface_help.purpose_for_title("QUILL Scan") != surface_help.GENERIC_PURPOSE
    assert surface_help.purpose_for_title("Help: QUILL Scan").startswith(
        "This is the help window itself"
    )
