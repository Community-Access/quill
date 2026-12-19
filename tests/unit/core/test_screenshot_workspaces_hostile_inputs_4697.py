"""#4697 row 12: a damaged saved capture setup is refused in plain words; others still load."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core import screenshot_workspaces as ws
from quill.ui import studio_capture_options as options

_GOOD = {
    "target": {"kind": "window", "label": "Notes", "bounds": [1, 2, 3, 4]},
    "count": 1,
    "interval": 1,
    "delay": 0,
}

_DAMAGED = {
    "no target": {"count": 1},
    "target not object": {"target": 5, "count": 1, "interval": 1, "delay": 0},
    "entry is a list": [1, 2],
    "infinite bound": {
        "target": {"kind": "window", "label": "x", "bounds": [1, 2, 3, 1e400]},
        "count": 1,
        "interval": 1,
        "delay": 0,
    },
    "kind is a list": {
        "target": {"kind": ["window"], "label": "x", "bounds": [1, 2, 3, 4]},
        "count": 1,
        "interval": 1,
        "delay": 0,
    },
    "count is text": dict(_GOOD, count="many"),
}


@pytest.fixture
def setups(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    monkeypatch.setattr(ws, "app_data_dir", lambda: tmp_path)
    path = tmp_path / "studio-capture-workspaces.json"
    # json.dumps writes 1e400 as Infinity, which the reader accepts.
    path.write_text(json.dumps({"good": _GOOD, **_DAMAGED}), encoding="utf-8")
    return path


@pytest.mark.parametrize("name", sorted(_DAMAGED))
def test_damaged_setup_is_refused_with_a_plain_sentence(setups: Path, name: str) -> None:
    with pytest.raises(ValueError) as caught:
        ws.workspace_target(name)
    message = str(caught.value)
    assert "Remove it and choose a new one" in message or "Unsupported saved target" in message
    assert "Error" not in message and "'" not in message


def test_the_other_setups_still_load(setups: Path) -> None:
    for name in _DAMAGED:
        with pytest.raises(ValueError):
            ws.workspace_target(name)
    target, delay, count, interval = ws.workspace_target("good")
    assert target.label == "Notes" and (delay, count, interval) == (0, 1, 1)
    assert set(ws.load_workspaces()) == {"good", *_DAMAGED}


def test_missing_setup_is_a_plain_sentence(setups: Path) -> None:
    with pytest.raises(ValueError, match="no longer exists"):
        ws.workspace_target("gone")


def _fake_panel(spoken: list[str], name: str) -> SimpleNamespace:
    return SimpleNamespace(
        setups=SimpleNamespace(GetStringSelection=lambda: name),
        _announce=spoken.append,
    )


def test_load_setup_speaks_the_plain_message(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(_name: str) -> object:
        raise ValueError(ws.DAMAGED_SETUP)

    monkeypatch.setattr(options, "workspace_target", refuse)
    spoken: list[str] = []
    options.CaptureOptionsMixin._load_setup(_fake_panel(spoken, "x"), None)
    assert spoken == [f"Could not load this setup. {ws.DAMAGED_SETUP}"]


def test_load_setup_never_speaks_raw_exception_text(monkeypatch: pytest.MonkeyPatch) -> None:
    def explode(_name: str) -> object:
        raise KeyError("target")

    monkeypatch.setattr(options, "workspace_target", explode)
    spoken: list[str] = []
    options.CaptureOptionsMixin._load_setup(_fake_panel(spoken, "x"), None)
    assert spoken == ["Could not load this setup. Choose the source again."]
    assert "target" not in spoken[0]
