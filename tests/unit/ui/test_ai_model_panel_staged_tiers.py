"""#4708 row 33: AI Model tier changes stay staged until Save; Close discards them."""

from __future__ import annotations

import types

import pytest

from quill.ui import ai_model_panel
from quill.ui.ai_model_panel import AIModelDialog


class _Choice:
    def __init__(self, selection: int) -> None:
        self.selection = selection

    def GetSelection(self) -> int:  # noqa: N802 - wx's name
        return self.selection


class _Label:
    def __init__(self) -> None:
        self.label = ""

    def SetLabel(self, text: str) -> None:  # noqa: N802 - wx's name
        self.label = text


def _dialog(spoken: list[str]) -> types.SimpleNamespace:
    fake = types.SimpleNamespace(
        tier_choice=_Choice(0),
        tier_model_choices={"fast": _Choice(0), "strong": _Choice(0)},
        tier_status=_Label(),
        _tier_order=("fast", "strong"),
        _tier_model_ids=["auto", "model-a"],
        _saved_tier="fast",
        _saved_tier_models={"fast": "auto", "strong": "auto"},
        _announce=spoken.append,
    )
    for name in ("_staged_tier_changes", "_stage_note", "_commit_tiers"):
        method = getattr(AIModelDialog, name)
        setattr(fake, name, lambda *a, _m=method, **k: _m(fake, *a, **k))
    return fake


@pytest.fixture
def writes(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    seen: list[tuple] = []
    monkeypatch.setattr(ai_model_panel, "assign_model_to_tier", lambda t, m: seen.append((t, m)))
    monkeypatch.setattr(
        ai_model_panel, "switch_active_tier", lambda t: seen.append(("switch", t)) or f"On {t}."
    )
    return seen


def test_choosing_a_tier_only_stages_it(writes: list[tuple]) -> None:
    spoken: list[str] = []
    fake = _dialog(spoken)
    fake.tier_choice.selection = 1

    AIModelDialog._on_tier_change(fake, None)

    assert writes == []  # nothing persisted or switched yet
    assert "Not saved yet" in fake.tier_status.label
    assert spoken == [fake.tier_status.label]


def test_changing_back_clears_the_staged_note(writes: list[tuple]) -> None:
    fake = _dialog([])
    fake.tier_choice.selection = 1
    AIModelDialog._on_tier_change(fake, None)
    fake.tier_choice.selection = 0
    AIModelDialog._on_tier_change(fake, None)
    assert fake.tier_status.label == ""
    assert writes == []


def test_save_commits_the_staged_models_and_tier_once(writes: list[tuple]) -> None:
    fake = _dialog([])
    fake.tier_choice.selection = 1
    fake.tier_model_choices["strong"].selection = 1

    message = AIModelDialog._commit_tiers(fake)

    assert message == "On strong."
    assert ("strong", "model-a") in writes and ("switch", "strong") in writes
    assert fake._saved_tier == "strong"
    assert AIModelDialog._commit_tiers(fake) == ""  # nothing left to commit


def test_nothing_staged_commits_nothing(writes: list[tuple]) -> None:
    fake = _dialog([])
    assert AIModelDialog._commit_tiers(fake) == ""
    assert writes == []
