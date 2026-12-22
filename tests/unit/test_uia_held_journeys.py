"""Every held UIA journey row names a journey that exists.

tests/uia/conftest.py holds the nightly UIA journeys for areas the owner has
put on hold. A row that outlives a rename holds nothing and says nothing, and
the journey it meant to hold fails again under its new name -- or worse, a
reopened area is believed to run when its row was never matching at all.
"""

from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace

from tests.uia.conftest import HELD_JOURNEYS, held_area

_UIA = Path(__file__).resolve().parents[1] / "uia"


def _test_functions(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    }


def test_every_held_row_names_a_real_uia_journey() -> None:
    for key, area in HELD_JOURNEYS.items():
        assert area.strip(), f"{key}: a held row must name the held area"
        file, _, test = key.partition("::")
        path = _UIA / file
        assert path.is_file(), f"{key}: no such file under tests/uia"
        if test:
            function = test.split("[", 1)[0]
            assert function in _test_functions(path), f"{key}: no such journey in {file}"


def test_a_held_row_matches_its_file_or_its_one_journey() -> None:
    def item(file: str, name: str) -> SimpleNamespace:
        return SimpleNamespace(path=_UIA / file, name=name)

    assert held_area(item("test_core_tasks_keyboard.py", "test_core_task_3_write_and_save"))
    lite = "test_progress_settings_go_back_without_changing_accounts[lite_recording_app]"
    assert held_area(item("test_progress_accessibility.py", lite)) == "QUILL Lite"
    # The shared Progress window, reached from QUILL's editor, still runs.
    editor = "test_progress_settings_go_back_without_changing_accounts[recording_app]"
    assert held_area(item("test_progress_accessibility.py", editor)) == ""
    round_trip = "test_progress_keyboard_round_trip"
    assert held_area(item("test_progress_accessibility.py", round_trip)) == ""
