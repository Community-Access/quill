"""The offline reader worksheet must cover the same keys as the Workbench."""

from pathlib import Path

from quill.core.github.issue_tree_keys import TREE_KEYS
from quill.core.github.workbench_help import REFERENCE_SECTIONS
from quill.core.github.workbench_help_text import PLAN_HELP


def test_reader_help_covers_tree_keys_and_records_all_six_passes():
    assert set(TREE_KEYS) <= set(PLAN_HELP)
    assert "Work a plan from the keyboard" in dict(REFERENCE_SECTIONS)
    root = Path(__file__).resolve().parents[4]
    words = (root / "docs/github/issue-plan-reader-check.md").read_text(encoding="utf-8")
    for key in TREE_KEYS.values():
        assert key in words
    for product in ("QUILL", "QUILL Lite"):
        for reader in ("NVDA", "JAWS", "Narrator"):
            assert "| " + product + " | " + reader + " |" in words
    assert "Not run" in words
    assert "2296" in words
