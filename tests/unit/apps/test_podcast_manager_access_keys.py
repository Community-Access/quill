"""Podcast Manager composed access-key regressions."""

from pathlib import Path


def test_manager_mnemonics_remove_known_collisions():
    root = Path(__file__).parents[3]
    phase4 = (root / "quill" / "ui" / "podcasts" / "manager_phase4.py").read_text(encoding="utf-8")
    menus = (root / "quill" / "ui" / "podcasts" / "manager_menus.py").read_text(encoding="utf-8")
    assert "Search Every&where" in phase4
    assert "Episod&es:" in phase4
    assert "Mark as Unpla&yed" in menus
    assert "Mark as Pla&yed" in menus
