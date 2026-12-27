from __future__ import annotations

import json

from quill.core.ai.agent_look_preferences import (
    ANSWER_LIST,
    CLASSIC,
    STORE_FILE,
    LookPreference,
    load_preference,
    save_preference,
)
from quill.core.ai.classic_view_position import at_offset, spans
from quill.core.ai.conversation_model import ConversationModel, RecordKind


def test_independent_window_and_product_choices(tmp_path):
    full, lite = tmp_path / "full", tmp_path / "lite"
    assert load_preference(full, "ask") == LookPreference()
    assert not full.exists()
    assert save_preference(full, "ask", LookPreference(ANSWER_LIST, False))
    assert save_preference(full, "agent_task", LookPreference(ANSWER_LIST))
    assert save_preference(lite, "conversation", LookPreference(ANSWER_LIST))
    assert load_preference(full, "ask") == LookPreference(ANSWER_LIST, False)
    assert load_preference(full, "agent_task") == LookPreference(ANSWER_LIST)
    assert load_preference(full, "project_task") == LookPreference()
    assert load_preference(lite, "ask") == LookPreference()
    assert load_preference(lite, "conversation") == LookPreference(ANSWER_LIST)


def test_unknown_and_future_store_is_preserved(tmp_path):
    path = tmp_path / STORE_FILE
    path.write_text(
        json.dumps({
            "schema_version": 1,
            "windows": {
                "ask": {"look": "future_look", "future_flag": 42},
                "future_window": {"x": 1},
            },
        })
    )
    assert load_preference(tmp_path, "ask").look == CLASSIC
    assert save_preference(tmp_path, "agent_task", LookPreference(ANSWER_LIST))
    raw = json.loads(path.read_text())
    assert raw["windows"]["ask"] == {"look": "future_look", "future_flag": 42}
    assert raw["windows"]["future_window"] == {"x": 1}
    raw["schema_version"] = 999
    path.write_text(json.dumps(raw))
    before = path.read_bytes()
    assert not save_preference(tmp_path, "ask", LookPreference(ANSWER_LIST))
    assert path.read_bytes() == before


def test_classic_position_only_maps_verified_original_text():
    model = ConversationModel()
    first = model.append(RecordKind.ANSWER, "Snow 🎄 falls.", classic_text="AI: Snow 🎄 falls.")
    second = model.append(RecordKind.ANSWER, "Very long answer", classic_text="AI: Very long…")
    text = "AI: Snow 🎄 falls.\n\nAI: Very long…"
    rows = spans(model, text)
    assert rows[0].record_id == first.id and rows[0].body_start == 4
    assert rows[0].body_end == len("AI: Snow 🎄 falls.")
    assert rows[1].record_id == second.id and rows[1].body_start is None
    assert at_offset(rows, 6) == rows[0]
    assert at_offset(rows, len(text)) == rows[1]
    assert spans(model, "unexpected " + text) == ()


def test_first_run_default_applies_only_without_window_override(tmp_path):
    assert save_preference(tmp_path, "default", LookPreference(ANSWER_LIST))
    assert load_preference(tmp_path, "conversation") == LookPreference(ANSWER_LIST)
    assert save_preference(tmp_path, "conversation", LookPreference(CLASSIC))
    assert load_preference(tmp_path, "conversation") == LookPreference(CLASSIC)
    assert load_preference(tmp_path, "agent_task") == LookPreference(ANSWER_LIST)
