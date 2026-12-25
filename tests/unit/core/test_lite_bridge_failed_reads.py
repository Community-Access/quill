"""Bring from QUILL Lite after an incomplete or failed read (#4714 row 24).

A file that is there but locked, damaged or cut short used to be read as
*empty*. For QUILL's own store that meant QUILL Lite's entries were written
over everything QUILL had held; for QUILL Lite's ``settings.json`` it meant the
file was saved back holding two sharing switches and nothing else. Only a file
that does not exist is empty. Everything else is left exactly as it is, named,
and never built on.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.lite_bridge import (
    apply_bring_plan,
    describe_not_merged,
    describe_plan,
    enable_lite_sharing,
    merge_json_store,
    plan_bring_from_lite,
)
from quill.core.storage import StoreUnreadableError


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_a_quill_store_that_cannot_be_read_is_never_replaced(tmp_path: Path) -> None:
    lite = tmp_path / "lite" / "abbreviations.json"
    quill = tmp_path / "quill" / "abbreviations.json"
    _write(lite, {"abbreviations": [{"abbreviation": "btw"}]})
    quill.parent.mkdir(parents=True)
    half_written = '{"abbreviations": [{"abbreviation": "addr", "expansion": "12 Hi'
    quill.write_text(half_written, encoding="utf-8")

    with pytest.raises(StoreUnreadableError):
        merge_json_store(lite, quill)

    assert quill.read_text(encoding="utf-8") == half_written


def test_a_quilllite_store_that_cannot_be_read_changes_nothing(tmp_path: Path) -> None:
    lite = tmp_path / "lite"
    quill = tmp_path / "quill"
    (lite / "dictionaries").mkdir(parents=True)
    (lite / "dictionaries" / "personal.json").write_text('["colour", ', encoding="utf-8")
    _write(lite / "abbreviations.json", {"abbreviations": [{"abbreviation": "btw"}]})
    _write(quill / "dictionaries" / "personal.json", ["honour"])
    _write(lite / "settings.json", {"word_wrap": True})

    plan = plan_bring_from_lite(lite)
    added = apply_bring_plan(plan, quill)

    # The store that could be merged was; the other is named and untouched.
    assert added == {"abbreviations": 1}
    assert list(plan.not_merged) == ["dictionary"]
    assert json.loads((quill / "dictionaries" / "personal.json").read_text("utf-8")) == ["honour"]
    assert (lite / "dictionaries" / "personal.json").read_text("utf-8") == '["colour", '
    # QUILL Lite is not pointed at a copy its own words never reached.
    assert enable_lite_sharing(plan) == ("share_quill_abbreviations",)
    raw = json.loads((lite / "settings.json").read_text(encoding="utf-8"))
    assert "share_quill_dictionary" not in raw
    assert describe_not_merged(plan).startswith("Not brought: Personal dictionary.")


def test_a_clean_import_has_nothing_left_to_report(tmp_path: Path) -> None:
    lite = tmp_path / "lite"
    _write(lite / "abbreviations.json", {"abbreviations": [{"abbreviation": "btw"}]})
    plan = plan_bring_from_lite(lite)
    apply_bring_plan(plan, tmp_path / "quill")
    assert plan.not_merged == {}
    assert describe_not_merged(plan) == ""


def test_quilllite_settings_that_cannot_be_read_are_never_written_over(tmp_path: Path) -> None:
    lite = tmp_path / "lite"
    lite.mkdir()
    damaged = '{"word_wrap": true, "autosave_minutes": '
    (lite / "settings.json").write_text(damaged, encoding="utf-8")
    _write(lite / "abbreviations.json", {"abbreviations": []})

    plan = plan_bring_from_lite(lite)

    assert plan.unreadable == ("settings.json",)
    assert "settings.json" in describe_plan(plan)
    assert enable_lite_sharing(plan) == ()
    assert (lite / "settings.json").read_text(encoding="utf-8") == damaged


def test_unreadable_settings_alone_are_not_called_an_empty_setup(tmp_path: Path) -> None:
    lite = tmp_path / "lite"
    lite.mkdir()
    (lite / "keymap.json").write_text("{", encoding="utf-8")

    plan = plan_bring_from_lite(lite)

    assert plan.is_empty
    said = describe_plan(plan)
    assert "keymap.json" in said
    assert "holds nothing to bring" not in said


def test_stores_of_different_shapes_do_not_switch_sharing_on(tmp_path: Path) -> None:
    lite = tmp_path / "lite"
    quill = tmp_path / "quill"
    _write(lite / "settings.json", {})
    _write(lite / "abbreviations.json", [{"abbreviation": "btw"}])
    _write(quill / "abbreviations.json", {"abbreviations": [{"abbreviation": "addr"}]})

    plan = plan_bring_from_lite(lite)

    assert apply_bring_plan(plan, quill) == {}
    assert "abbreviations" in plan.not_merged
    assert enable_lite_sharing(plan) == ()
    assert json.loads((lite / "settings.json").read_text("utf-8")) == {}
