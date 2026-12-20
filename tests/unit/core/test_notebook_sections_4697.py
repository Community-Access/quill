"""One damaged goal, snapshot or saved search never costs the notebook (#4697 row 10)."""

from __future__ import annotations

import json

from quill.core.notebook_store import load_notebook, save_notebook

SCHEMA = "quill.notebook/1"


def _write(tmp_path, **extra):
    path = tmp_path / "n.quillnotebook"
    body = {"schema": SCHEMA, "name": "Novel", "entries": []}
    body.update(extra)
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


def test_bad_goal_numbers_fall_back_to_defaults(tmp_path):
    path = _write(
        tmp_path,
        goal={"enabled": True, "daily_target": 1e999, "today_count": "many", "unit": "words"},
    )
    nb = load_notebook(path)
    assert nb.goal.enabled is True
    assert nb.goal.daily_target == 500
    assert nb.goal.today_count == 0


def test_goal_of_wrong_shape_is_default(tmp_path):
    nb = load_notebook(_write(tmp_path, goal=[1, 2]))
    assert nb.goal.daily_target == 500


def test_damaged_saved_search_and_snapshot_keep_the_good_ones_and_round_trip(tmp_path):
    good_search = {"id": "s1", "name": "n", "query": "q"}
    good_snap = {"id": "p1", "name": "n", "created": "c", "open_entry_ids": []}
    path = _write(
        tmp_path,
        saved_searches=[good_search, {"name": "no id"}, 7],
        snapshots=[good_snap, {"id": "x"}, "junk"],
        vocabulary=5,
    )
    nb = load_notebook(path)
    assert [s.id for s in nb.saved_searches] == ["s1"]
    assert [s.id for s in nb.snapshots] == ["p1"]
    assert nb.vocabulary == []
    save_notebook(nb, path)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert {"name": "no id"} in saved["saved_searches"]
    assert "junk" in saved["snapshots"]


def test_sections_that_are_not_lists_are_empty(tmp_path):
    nb = load_notebook(_write(tmp_path, saved_searches=5, snapshots={"a": 1}))
    assert nb.saved_searches == [] and nb.snapshots == []


def test_entry_with_wrong_typed_tags_is_counted_not_fatal(tmp_path):
    path = _write(tmp_path, entries=[{"path": "a.md", "tags": 5}, {"path": "b.md"}])
    nb = load_notebook(path)
    assert [e.path for e in nb.entries] == ["b.md"]
    assert nb.unreadable_entries == 1
