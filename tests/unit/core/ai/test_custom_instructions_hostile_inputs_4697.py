"""Issue #4697 row 16: a non-object ai_custom_instructions.json must not crash loading."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import quill.core.ai.custom_instructions as ci


@pytest.mark.parametrize("payload", ["[1, 2, 3]", '"text"', "42", "null", "true"])
def test_non_object_file_loads_every_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, payload: str
) -> None:
    target = tmp_path / "inst.json"
    target.write_text(payload, encoding="utf-8")
    monkeypatch.setattr(ci, "_instructions_path", lambda: target)

    loaded = ci.load_instructions()

    defaults = {inst.task_id for inst in ci._DEFAULT_INSTRUCTIONS}
    assert set(loaded) == defaults
    assert all(not inst.user_prompt for inst in loaded.values())
    # Loading never rewrites the file the person may still want to recover.
    assert target.read_text(encoding="utf-8") == payload


def test_valid_object_file_is_unchanged_by_the_fix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "inst.json"
    target.write_text(
        json.dumps({"spell_check": {"user_prompt": "Mine."}, "grammar_check": "junk"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(ci, "_instructions_path", lambda: target)

    loaded = ci.load_instructions()

    assert loaded["spell_check"].user_prompt == "Mine."
    assert not loaded["grammar_check"].user_prompt
