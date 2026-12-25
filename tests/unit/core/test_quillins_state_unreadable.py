"""Saved Quillin choices that cannot be read never widen anything (#4717 A02).

``load_state`` used to answer a damaged ``state.json`` with an empty state, in
silence. Every bundled Quillin the person had turned off came back on with its
pre-granted capabilities, and the next Enable, grant or event toggle saved that
empty state over the damaged file, erasing every other choice with no copy.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.quillins import state_store
from quill.core.quillins.loader import (
    discover_bundled_extensions,
    extensions_root,
    grant_capabilities,
    load_state,
    set_enabled,
    set_event_enabled,
    state_problem,
)
from quill.core.storage import StoreUnreadableError


class _Features:
    def is_enabled(self, feature_id: str) -> bool:
        return feature_id == "core.bundled_quillins"


def _state_file(root: Path) -> Path:
    path = extensions_root(root=root) / "state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture
def data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An app-data folder of our own, which bundled discovery reads its state from."""
    monkeypatch.setattr(state_store, "app_data_dir", lambda: tmp_path)
    return tmp_path


def _bundled_enabled() -> dict[str, bool]:
    found = discover_bundled_extensions(_Features())
    assert found, "the bundled Quillins ship with the source tree"
    return {item.id: item.enabled for item in found}


def test_bundled_quillins_are_on_when_nothing_was_ever_saved(data: Path) -> None:
    assert all(_bundled_enabled().values())
    assert state_problem(root=data) == ""


def test_a_damaged_store_does_not_turn_a_disabled_quillin_back_on(data: Path) -> None:
    victim = next(iter(_bundled_enabled()))
    set_enabled(victim, False, root=data)
    assert _bundled_enabled()[victim] is False

    _state_file(data).write_text('{"extensions": {"trunc', encoding="utf-8")

    assert _bundled_enabled()[victim] is False
    # Which ones were off is no longer knowable, so none returns unasked.
    assert not any(_bundled_enabled().values())
    said = state_problem(root=data)
    assert "could not be read" in said and "Quillins Manager" in said


def test_valid_json_that_is_not_a_state_store_is_treated_as_damaged(data: Path) -> None:
    _state_file(data).write_text("[1, 2, 3]", encoding="utf-8")
    state = load_state(root=data)
    assert state.unreadable and state.damaged and state.held


def test_the_first_choice_sets_the_damaged_file_aside_and_keeps_the_rest_off(
    data: Path,
) -> None:
    ids = list(_bundled_enabled())
    wanted = ids[0]
    damaged = '{"extensions": {"trunc'
    _state_file(data).write_text(damaged, encoding="utf-8")

    set_enabled(wanted, True, root=data)

    kept = sorted(_state_file(data).parent.glob("state.json.bad-*"))
    assert [p.read_text(encoding="utf-8") for p in kept] == [damaged]
    saved = json.loads(_state_file(data).read_text(encoding="utf-8"))
    assert saved["recovered_from_damage"] is True
    now = _bundled_enabled()
    assert now[wanted] is True
    assert not any(on for ident, on in now.items() if ident != wanted)
    # The store reads normally again, so there is nothing left to report.
    assert state_problem(root=data) == ""


@pytest.mark.parametrize(
    "change",
    [
        lambda root: set_enabled("com.example.one", True, root=root),
        lambda root: grant_capabilities("com.example.one", ("editor.read",), root=root),
        lambda root: set_event_enabled("com.example.one", "document.saved", False, root=root),
    ],
)
def test_a_store_that_is_only_busy_is_never_written_over(
    data: Path, monkeypatch: pytest.MonkeyPatch, change: object
) -> None:
    set_enabled("com.example.keep", True, root=data)
    grant_capabilities("com.example.keep", ("net.fetch",), root=data)
    before = _state_file(data).read_bytes()

    def busy(*_args: object, **_kwargs: object) -> object:
        raise StoreUnreadableError("state.json could not be read right now.")

    monkeypatch.setattr(state_store, "read_json_strict", busy)
    assert load_state(root=data).held
    with pytest.raises(StoreUnreadableError):
        change(data)  # type: ignore[operator]

    assert _state_file(data).read_bytes() == before
    assert not list(_state_file(data).parent.glob("state.json.bad-*"))
    assert "Nothing was changed" in state_problem(root=data)
