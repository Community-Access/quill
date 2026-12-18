"""Source-contract tests for AbbreviationManagerDialog and _AbbreviationEditDialog.

Verifies dialog-inventory registration and A11Y-4 hardening contract without
constructing wx widgets (no wx dependency in this file).
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest


def _load_inventory() -> dict[str, str]:
    inv_path = Path(__file__).parent / "fixtures" / "dialog_inventory.json"
    return json.loads(inv_path.read_text(encoding="utf-8"))


def test_abbreviation_manager_dialog_registered_in_inventory() -> None:
    inv = _load_inventory()
    key = "quill/ui/abbreviation_manager_dialog.py::AbbreviationManagerDialog.__init__::wx.Dialog"
    assert key in inv, f"Dialog surface not in inventory: {key}"
    assert inv[key] == "hardened_custom"


def test_abbreviation_edit_dialog_registered_in_inventory() -> None:
    inv = _load_inventory()
    key = "quill/ui/abbreviation_manager_dialog.py::_AbbreviationEditDialog.__init__::wx.Dialog"
    assert key in inv, f"Dialog surface not in inventory: {key}"
    assert inv[key] == "hardened_custom"


def test_abbreviation_manager_delete_dialog_registered() -> None:
    inv = _load_inventory()
    key = (
        "quill/ui/abbreviation_manager_dialog.py"
        "::AbbreviationManagerDialog._on_delete::wx.MessageDialog"
    )
    assert key in inv, f"Dialog surface not in inventory: {key}"


def test_abbreviation_manager_apply_modal_ids_called() -> None:
    source = (
        Path(__file__).parent.parent.parent.parent
        / "quill"
        / "ui"
        / "abbreviation_manager_dialog.py"
    ).read_text(encoding="utf-8")
    assert "apply_modal_ids" in source, "AbbreviationManagerDialog must call apply_modal_ids"
    assert source.count("apply_modal_ids") >= 2, "Both dialog classes must call apply_modal_ids"


def test_abbreviation_manager_exposes_show_and_close() -> None:
    source = (
        Path(__file__).parent.parent.parent.parent
        / "quill"
        / "ui"
        / "abbreviation_manager_dialog.py"
    ).read_text(encoding="utf-8")
    assert "def show(self)" in source
    assert "def close(self)" in source


def test_abbreviation_manager_has_import_export() -> None:
    source = (
        Path(__file__).parent.parent.parent.parent
        / "quill"
        / "ui"
        / "abbreviation_manager_dialog.py"
    ).read_text(encoding="utf-8")
    assert "_on_import" in source, "Import handler must be present"
    assert "_on_export" in source, "Export handler must be present"


def test_abbreviation_manager_has_search_field() -> None:
    source = (
        Path(__file__).parent.parent.parent.parent
        / "quill"
        / "ui"
        / "abbreviation_manager_dialog.py"
    ).read_text(encoding="utf-8")
    assert "_search_ctrl" in source, "Search field must be present"
    assert "_on_search" in source, "Search handler must be present"


def test_abbreviation_manager_save_failure_reloads_and_announces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pytest.importorskip("wx")
    from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
    from quill.ui import abbreviation_manager_dialog as mod

    original = Abbreviation(id="disk", abbreviation="disk", expansion="From disk")
    library = AbbreviationLibrary(
        version=1,
        abbreviations=[Abbreviation(id="memory", abbreviation="memory", expansion="Unsaved")],
    )
    reloaded = AbbreviationLibrary(version=2, abbreviations=[original])
    announcements: list[str] = []
    host = SimpleNamespace(_announce=announcements.append)
    manager = SimpleNamespace(
        _library=library,
        _host=host,
        dialog=object(),
    )

    monkeypatch.setattr(
        mod,
        "save_abbreviation_library",
        lambda _library: (_ for _ in ()).throw(OSError("sharing violation")),
    )
    monkeypatch.setattr(mod, "load_abbreviation_library", lambda: reloaded)

    assert mod.AbbreviationManagerDialog._save_library(manager) is False
    assert [item.id for item in library.abbreviations] == ["disk"]
    assert library.version == 2
    assert announcements and "could not be saved" in announcements[0]


def test_usage_count_save_failure_reloads_and_announces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
    from quill.ui import main_frame_abbreviations as mod

    disk = Abbreviation(id="disk", abbreviation="disk", expansion="Disk", usage_count=3)
    memory = Abbreviation(id="disk", abbreviation="disk", expansion="Disk", usage_count=9)
    library = AbbreviationLibrary(version=1, abbreviations=[memory])
    announcements: list[str] = []
    host = SimpleNamespace(
        _abbreviation_library=library,
        _announce=announcements.append,
    )
    monkeypatch.setattr(
        "quill.core.abbreviations_store.save_abbreviation_library",
        lambda _library, _data_dir=None: (_ for _ in ()).throw(OSError("sharing violation")),
    )
    monkeypatch.setattr(
        "quill.core.abbreviations_store.load_abbreviation_library",
        lambda _data_dir=None: AbbreviationLibrary(version=2, abbreviations=[disk]),
    )

    mod.AbbreviationsMixin.save_abbreviation_usage(host)

    assert library.abbreviations[0].usage_count == 3
    assert library.version == 2
    assert announcements == ["Abbreviation usage counts could not be saved"]
