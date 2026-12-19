"""Issue #4697 row 47: the dictation history file, hand-edited or unreadable.

``float(str(row["at"]))`` was unguarded, so one edited timestamp raised out of
every history method; and a failed read returned ``[]``, after which
``remember()`` rewrote the file with only the new phrase.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from quill.core.windows_dictation.rescue import DictationKeep

NOW = 1_000_000.0


def _keep(tmp_path: Path) -> DictationKeep:
    return DictationKeep(tmp_path, "quill", seal=lambda t: t, unseal=lambda t: t, clock=lambda: NOW)


def _write(keep: DictationKeep, rows: list[Any]) -> None:
    keep.history_path.write_text(json.dumps({"schema": 1, "phrases": rows}), encoding="utf-8")


@pytest.mark.parametrize("bad_at", ["yesterday", "nan", "inf", None, [1]])
def test_a_hand_edited_timestamp_skips_that_row_only(tmp_path: Path, bad_at: Any) -> None:
    keep = _keep(tmp_path)
    _write(keep, [{"at": bad_at, "text": "edited"}, {"at": NOW - 10, "text": "good"}])

    shown = keep.history(7)  # used to raise ValueError
    assert [kept.text for kept in shown] == ["good"]

    keep.remember("new words", 7)
    texts = [row["text"] for row in json.loads(keep.history_path.read_text("utf-8"))["phrases"]]
    assert texts == ["edited", "good", "new words"]  # the edited row is not thrown away

    keep.forget(shown[0])
    texts = [row["text"] for row in json.loads(keep.history_path.read_text("utf-8"))["phrases"]]
    assert texts == ["edited", "new words"]


@pytest.mark.parametrize(
    "text",
    ["{not json", json.dumps(["a", "list"]), json.dumps({"phrases": "nope"})],
)
def test_an_unreadable_history_is_never_rewritten(tmp_path: Path, text: str) -> None:
    keep = _keep(tmp_path)
    keep.history_path.write_text(text, encoding="utf-8")

    keep.remember("new words", 7)
    assert keep.history(7) == []
    assert keep.history_path.read_text(encoding="utf-8") == text


def test_a_locked_history_is_never_rewritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    keep = _keep(tmp_path)
    _write(keep, [{"at": NOW - 10, "text": "good"}])
    original = keep.history_path.read_bytes()
    real_read_text = Path.read_text

    def locked(self: Path, *a: Any, **k: Any) -> str:
        if self == keep.history_path:
            raise PermissionError(13, "locked")
        return real_read_text(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", locked)
    keep.remember("new words", 7)
    monkeypatch.undo()
    assert keep.history_path.read_bytes() == original


def test_a_missing_history_still_starts_one(tmp_path: Path) -> None:
    keep = _keep(tmp_path)
    keep.remember("first words", 7)
    assert [kept.text for kept in keep.history(7, earlier_only=False)] == ["first words"]


def test_stale_rows_are_still_pruned(tmp_path: Path) -> None:
    keep = _keep(tmp_path)
    _write(keep, [{"at": 0, "text": "ancient"}, {"at": NOW - 10, "text": "good"}])
    assert [kept.text for kept in keep.history(7)] == ["good"]
    rows = json.loads(keep.history_path.read_text("utf-8"))["phrases"]
    assert [row["text"] for row in rows] == ["good"]
