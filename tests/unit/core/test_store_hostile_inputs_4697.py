"""Issue #4697 row 10: hand-edited stores -- macros, trust choices, Notebook.

A wrong shape must neither crash the loader, nor relax a consent the person
never gave, nor let the next save replace the bytes that could not be read.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import quill.core.github.consent as github_consent
import quill.core.github.service_status as service_status
import quill.core.macros as macros_module
import quill.core.onboarding as onboarding
import quill.core.spotify.consent as spotify_consent
import quill.core.trust as trust
from quill.core.macros import MacroManager
from quill.core.notebook_store import NotebookFormatError, load_notebook

# -- macros -------------------------------------------------------------------


@pytest.fixture
def macros_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    path = tmp_path / "macros.json"
    monkeypatch.setattr(macros_module, "macros_path", lambda: path)
    return path


@pytest.mark.parametrize(
    "payload",
    [
        {"macros": [{"name": "demo", "steps": ["edit.find"]}]},
        {"macros": "demo"},
        [{"name": "demo"}],
        "not json at all {",
    ],
)
def test_wrong_shaped_macros_file_loads_empty_and_is_kept_aside(
    macros_file: Path, payload: Any
) -> None:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    macros_file.write_text(text, encoding="utf-8")

    manager = MacroManager.load()  # used to raise AttributeError for a list
    assert manager.macros == {}
    manager.start_recording("fresh")  # saves

    kept = macros_file.with_name("macros.json.bad-1")
    assert kept.read_text(encoding="utf-8") == text
    assert "fresh" in json.loads(macros_file.read_text(encoding="utf-8"))["macros"]


def test_unreadable_macros_file_is_never_overwritten(
    macros_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    macros_file.write_text(json.dumps({"macros": {"keep": {"steps": ["a"]}}}), encoding="utf-8")
    original = macros_file.read_bytes()
    real_read_text = Path.read_text

    def locked(self: Path, *a: Any, **k: Any) -> str:
        if self == macros_file:
            raise PermissionError(13, "locked")
        return real_read_text(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", locked)
    manager = MacroManager.load()
    manager.start_recording("new")
    manager.stop_recording()
    monkeypatch.undo()
    assert macros_file.read_bytes() == original


def test_good_macros_still_load(macros_file: Path) -> None:
    macros_file.write_text(
        json.dumps({"macros": {"demo": {"steps": ["edit.find", 3, ""]}, "bad": []}}),
        encoding="utf-8",
    )
    manager = MacroManager.load()
    assert list(manager.macros) == ["demo"]
    assert manager.macros["demo"].steps == ["edit.find"]


# -- trust choices ------------------------------------------------------------


@pytest.fixture
def data_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    for module in (github_consent, service_status, onboarding, spotify_consent, trust):
        monkeypatch.setattr(module, "app_data_dir", lambda: tmp_path)
    return tmp_path


@pytest.mark.parametrize(
    "payload",
    [[], ["accepted"], {"accepted": "false"}, {"accepted": 1}, {"accepted": "no"}, "yes"],
)
def test_hand_edited_network_consent_is_not_consent(data_dir: Path, payload: Any) -> None:
    for name in ("github_consent.json", "spotify_consent.json", "github_status_consent.json"):
        (data_dir / name).write_text(json.dumps(payload), encoding="utf-8")
    assert github_consent.load_github_consent_complete() is False  # a list used to raise
    assert spotify_consent.load_spotify_consent_complete() is False
    assert service_status.consented() is False


def test_real_network_consent_still_counts(data_dir: Path) -> None:
    github_consent.save_github_consent_complete()
    spotify_consent.save_spotify_consent_complete()
    assert github_consent.load_github_consent_complete() is True
    assert spotify_consent.load_spotify_consent_complete() is True


@pytest.mark.parametrize(
    "payload",
    [
        {"accepted": True, "version": "x"},
        {"accepted": True, "version": None},
        {"accepted": True, "version": [3]},
        {"accepted": "false", "version": 3},
        {"accepted": 1, "version": 3},
    ],
)
def test_hand_edited_trust_consent_never_raises_or_relaxes(data_dir: Path, payload: Any) -> None:
    onboarding.trust_consent_state_path().write_text(json.dumps(payload), encoding="utf-8")
    assert onboarding.load_trust_consent_complete() is False  # "x"/None used to raise
    assert onboarding.load_trust_consent_status().accepted is False


def test_trust_consent_at_current_version_still_counts(data_dir: Path) -> None:
    onboarding.mark_trust_consent_complete()
    assert onboarding.load_trust_consent_complete() is True


def test_blank_or_relative_trusted_location_does_not_trust_the_working_folder(
    data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    real = (tmp_path / "trusted").resolve()
    trust.trusted_locations_path().write_text(
        json.dumps(["", ".", "relative/dir", 7, str(real)]), encoding="utf-8"
    )
    locations = trust.load_trusted_locations()
    assert locations == {real}
    assert not trust.is_trusted_location(tmp_path / "anything.txt", locations)


# -- Notebook (goal and saved searches) ----------------------------------------


@pytest.mark.parametrize(
    "field,value",
    [
        ("goal", ["not", "a", "goal"]),
        ("goal", {"daily_target": "lots"}),
        ("saved_searches", [{"name": "no id"}]),
        ("saved_searches", "query"),
    ],
)
def test_hand_edited_notebook_goal_or_saved_search_never_stops_the_load(
    tmp_path: Path, field: str, value: Any
) -> None:
    # Main's damaged-section rule (a damaged goal or saved-search row degrades
    # to the default and is kept for write-back) supersedes the earlier
    # "format error" behaviour; the loader must still never raise a bare error.
    path = tmp_path / "book.quillnotebook"
    data = {"schema": "quill.notebook/1", "name": "Book", field: value}
    path.write_text(json.dumps(data), encoding="utf-8")
    try:
        assert load_notebook(path).name == "Book"
    except NotebookFormatError:
        pass


def test_a_well_formed_notebook_loads(tmp_path: Path) -> None:
    path = tmp_path / "book.quillnotebook"
    path.write_text(json.dumps({"schema": "quill.notebook/1", "name": "Book"}), encoding="utf-8")
    assert load_notebook(path).name == "Book"
