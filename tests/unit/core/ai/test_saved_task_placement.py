"""Saved placement extends existing session JSON, never revives a task."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest

from quill.core.ai import sessions
from quill.core.ai.agent_saved_session_index import (
    edit_saved_placement,
    load_selected_chat,
    saved_chats,
    take_due_saved_snooze,
)
from quill.core.ai.saved_task_placement import PLACEMENT_KEY, SavedTaskPlacement
from quill.core.storage import StoreUnreadableError

NOW = datetime(2026, 12, 26, 20, tzinfo=UTC)
EMPTY: frozenset[str] = frozenset()


def _saved(tmp_path):
    session = sessions.record_exchange(None, "Question", "Answer", directory=tmp_path)
    assert session is not None
    return session, saved_chats(tmp_path)[0], tmp_path / f"{session.session_id}.json"


def test_metadata_attached_only_to_existing_saved_identity_and_survives_stale_turn_save(tmp_path):
    original, row, path = _saved(tmp_path)
    placement = SavedTaskPlacement(pinned=True, settled=True)
    edit_saved_placement(tmp_path, row.row_id, placement, now=NOW, approved=True, open_ids=EMPTY)
    loaded = load_selected_chat(tmp_path, row.row_id)
    assert loaded is not None and loaded.placement == placement and loaded.turns == original.turns
    assert saved_chats(tmp_path)[0].as_session().title.endswith("Settled")
    stale = sessions.record_exchange(original, "Follow-up", "Another answer", directory=tmp_path)
    actual = sessions.load_session(original.session_id, directory=tmp_path)
    assert actual is not None and stale is not None and actual.turns == stale.turns
    assert actual.placement == placement and len(list(tmp_path.glob("*.json"))) == 1
    raw = json.loads(path.read_text())
    assert set(raw[PLACEMENT_KEY]) == {"version", "pinned", "settled", "snoozed_until"}
    assert raw["session_id"] == original.session_id


def test_open_unconfirmed_missing_or_invalid_id_never_writes(tmp_path):
    original, row, path = _saved(tmp_path)
    before = path.read_bytes()
    placement = SavedTaskPlacement(pinned=True)
    with pytest.raises(PermissionError):
        edit_saved_placement(
            tmp_path, row.row_id, placement, now=NOW, approved=False, open_ids=EMPTY
        )
    with pytest.raises(PermissionError):
        edit_saved_placement(
            tmp_path,
            row.row_id,
            placement,
            now=NOW,
            approved=True,
            open_ids=frozenset({original.session_id}),
        )
    for wrong in (original.session_id, "stored-chat:../bad", "stored-chat:missing"):
        with pytest.raises(ValueError):
            edit_saved_placement(tmp_path, wrong, placement, now=NOW, approved=True, open_ids=EMPTY)
    assert path.read_bytes() == before and len(list(tmp_path.glob("*.json"))) == 1


@pytest.mark.parametrize(
    "raw",
    [
        {"version": 2, "pinned": True, "settled": False, "snoozed_until": None},
        {"version": 1, "pinned": 1, "settled": False, "snoozed_until": None},
        {"version": 1, "pinned": False, "settled": False, "snoozed_until": "2026-12-26T03:00"},
        {"version": True, "pinned": False, "settled": False, "snoozed_until": None},
        None,
    ],
)
def test_future_or_malformed_placement_preserved_not_applied(tmp_path, raw):
    original, row, path = _saved(tmp_path)
    payload = json.loads(path.read_text())
    payload[PLACEMENT_KEY] = raw
    path.write_text(json.dumps(payload))
    before = path.read_bytes()
    assert saved_chats(tmp_path)[0].placement is None
    with pytest.raises(ValueError):
        edit_saved_placement(
            tmp_path, row.row_id, SavedTaskPlacement(), now=NOW, approved=True, open_ids=EMPTY
        )
    assert path.read_bytes() == before
    sessions.record_exchange(original, "Follow-up", "Answer", directory=tmp_path)
    assert json.loads(path.read_text())[PLACEMENT_KEY] == raw


def test_snooze_due_is_opt_in_and_claimed_once_after_restart(tmp_path):
    original, row, path = _saved(tmp_path)
    due = NOW + timedelta(minutes=15)
    edit_saved_placement(
        tmp_path,
        row.row_id,
        SavedTaskPlacement(pinned=True, snoozed_until=due),
        now=NOW,
        approved=True,
        open_ids=EMPTY,
    )
    before = path.read_bytes()
    for clock, enabled, open_ids in (
        (NOW, True, EMPTY),
        (due, False, EMPTY),
        (due, True, frozenset({original.session_id})),
    ):
        assert not take_due_saved_snooze(
            tmp_path, row.row_id, now=clock, notifications_enabled=enabled, open_ids=open_ids
        )
    assert path.read_bytes() == before
    assert take_due_saved_snooze(
        tmp_path, row.row_id, now=due, notifications_enabled=True, open_ids=EMPTY
    )
    reloaded = saved_chats(tmp_path)[0]
    assert reloaded.placement == SavedTaskPlacement(pinned=True)
    assert not take_due_saved_snooze(
        tmp_path, row.row_id, now=due, notifications_enabled=True, open_ids=EMPTY
    )
    assert load_selected_chat(tmp_path, row.row_id).turns == original.turns


def test_corrupt_conversation_and_mismatched_identity_are_not_placement_targets(tmp_path):
    original, row, path = _saved(tmp_path)
    payload = json.loads(path.read_text())
    for changed in (
        "{broken",
        json.dumps({**payload, "session_id": "other"}),
        json.dumps({**payload, "schema_version": 3}),
    ):
        path.write_text(changed)
        before = path.read_bytes()
        with pytest.raises((ValueError, OSError, StoreUnreadableError)):
            edit_saved_placement(
                tmp_path,
                row.row_id,
                SavedTaskPlacement(pinned=True),
                now=NOW,
                approved=True,
                open_ids=EMPTY,
            )
        assert path.read_bytes() == before


def test_copied_conversation_does_not_inherit_placement_until_explicitly_saved(tmp_path):
    original, row, path = _saved(tmp_path)
    edit_saved_placement(
        tmp_path,
        row.row_id,
        SavedTaskPlacement(pinned=True),
        now=NOW,
        approved=True,
        open_ids=EMPTY,
    )
    copy = tmp_path / "copy.json"
    copy.write_bytes(path.read_bytes())
    loaded = sessions.load_session("copy", directory=tmp_path)
    assert loaded is not None and loaded.session_id == "copy" and loaded.placement is None
    assert (
        next(item for item in saved_chats(tmp_path) if item.session_id == "copy").placement is None
    )
    with pytest.raises(ValueError):
        edit_saved_placement(
            tmp_path,
            "stored-chat:copy",
            SavedTaskPlacement(),
            now=NOW,
            approved=True,
            open_ids=EMPTY,
        )
    assert copy.read_bytes() == path.read_bytes()
    with pytest.raises(OSError):
        sessions.save_session(loaded, directory=tmp_path)
    assert copy.read_bytes() == path.read_bytes()
