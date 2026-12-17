"""The Trail Editor adds any bookmark, and edits the trail it was opened on.

Until 2026-12-14 "Add Selected Beacon" read the main window's selection, which
cannot change while the modal editor is open -- so every trail was one step
long -- and Trail Editor... on a trail row made a new trail instead of
editing that one.
"""

from __future__ import annotations

import tempfile

import pytest

wx = pytest.importorskip("wx")

from quill.apps.beacon import trail_editor, trails_ui  # noqa: E402
from quill.apps.beacon.model import Beacon, Resource, Trail  # noqa: E402


def _bookmark(store, title):
    res = Resource(title=title, type="web", primary_uri=f"https://x/{title}")
    b = Beacon(resource_id=res.resource_id, title=title)
    store.put_beacon(b, resource=res)
    return b


@pytest.fixture
def frame(wx_session_app, wx_call_after, monkeypatch):
    monkeypatch.setenv("QUILLBEACON_DATA", tempfile.mkdtemp())
    wx_call_after(lambda *_a, **_k: None)
    from quill.apps.beacon.app import BeaconFrame

    monkeypatch.setattr(BeaconFrame, "_start_tray", lambda self: None)
    monkeypatch.setattr(BeaconFrame, "_start_capture_bridge", lambda self: None)
    monkeypatch.setattr(BeaconFrame, "_setup_auto_sync", lambda self: None)
    f = BeaconFrame()
    said: list[str] = []
    monkeypatch.setattr(f.announcer, "say", lambda msg, *a, **k: said.append(msg))
    f.said = said
    yield f
    f.Close()
    if f:
        f.Destroy()


# -- the picker -------------------------------------------------------------------------


def test_match_choice_prefers_exact_then_prefix_then_anywhere():
    choices = [("Alpha guide", "a"), ("Beta", "b"), ("Guide", "g")]
    assert trail_editor.match_choice(choices, "guide") == 2
    assert trail_editor.match_choice(choices, "be") == 1
    assert trail_editor.match_choice(choices, "pha") == 0
    assert trail_editor.match_choice(choices, "zzz") == -1
    assert trail_editor.match_choice(choices, "  ") == -1


def test_add_step_adds_any_bookmark_in_order_with_its_note(frame):
    first = _bookmark(frame.store, "First read")
    second = _bookmark(frame.store, "Second read")
    _bookmark(frame.store, "Not chosen")
    dlg = trail_editor.TrailEditorDialog(frame, frame.store)
    try:
        assert dlg.picker.GetCount() == 3  # every bookmark, not just the selected one
        dlg.picker.SetValue("second")
        dlg.step_note.SetValue("start here")
        dlg._on_add_step(None)
        dlg.picker.SetSelection(dlg.picker.FindString("First read"))
        dlg._on_add_step(None)
        assert [s["beacon_id"] for s in dlg._steps] == [second.beacon_id, first.beacon_id]
        assert dlg._steps[0]["note"] == "start here" and dlg._steps[1]["note"] == ""
        assert dlg.step_list.GetString(0) == "1. Second read -- start here"
        assert dlg.step_list.GetSelection() == 1  # on the step just added
        dlg._move(-1)
        assert [s["beacon_id"] for s in dlg._steps] == [first.beacon_id, second.beacon_id]
        dlg._on_remove_step(None)
        assert [s["beacon_id"] for s in dlg._steps] == [second.beacon_id]
    finally:
        dlg.Destroy()


def test_add_step_with_no_match_says_so_and_adds_nothing(frame, monkeypatch):
    _bookmark(frame.store, "Only one")
    told: list[str] = []
    monkeypatch.setattr(trail_editor, "show_message_box", lambda msg, *_a, **_k: told.append(msg))
    dlg = trail_editor.TrailEditorDialog(frame, frame.store)
    try:
        dlg.picker.SetValue("nothing like it")
        dlg._on_add_step(None)
        assert dlg._steps == []
        assert told == ["No bookmark is called nothing like it."]
    finally:
        dlg.Destroy()


def test_the_picker_starts_on_the_main_windows_selection(frame, monkeypatch):
    _bookmark(frame.store, "Apple")
    chosen = _bookmark(frame.store, "Banana")
    monkeypatch.setattr(frame, "_selected_beacon", lambda: chosen)
    dlg = trail_editor.TrailEditorDialog(frame, frame.store)
    try:
        assert dlg.chosen_bookmark() == chosen.beacon_id
    finally:
        dlg.Destroy()


# -- editing the trail the row names ----------------------------------------------------


def _answer(monkeypatch, fill):
    """Run *fill* on the editor in place of the modal loop, then press Save."""

    def show(dlg, _label):
        fill(dlg)
        monkeypatch.setattr(dlg, "EndModal", lambda _code: None)
        dlg._done(None)
        return wx.ID_OK

    monkeypatch.setattr(trails_ui, "show_modal_dialog", show)


def test_trail_editor_on_a_trail_row_edits_that_trail(frame, monkeypatch):
    one = _bookmark(frame.store, "One")
    two = _bookmark(frame.store, "Two")
    trail = Trail(
        title="Learn", steps=[{"beacon_id": one.beacon_id, "note": "", "completed": True}]
    )
    frame.store.put_trail(trail)
    frame._refresh_sidebar()
    trails_ui._select_trail(frame, trail.trail_id)

    def fill(dlg):
        assert dlg.title.GetValue() == "Learn"
        assert dlg.step_list.GetString(0) == "1. [done] One"
        dlg.picker.SetValue("Two")
        dlg._on_add_step(None)

    _answer(monkeypatch, fill)
    frame.said.clear()
    frame._on_trail_editor(None)  # the row menu's Trail Editor... and Tools > Trail Editor

    trails = frame.store.list_trails()
    assert [t.trail_id for t in trails] == [trail.trail_id]  # edited, not a second trail
    saved = trails[0]
    assert [s["beacon_id"] for s in saved.steps] == [one.beacon_id, two.beacon_id]
    assert saved.steps[0]["completed"] is True  # progress survives an edit
    assert frame.said == ["Trail Learn updated: 2 steps"]
    assert trails_ui.selected_trail(frame).trail_id == trail.trail_id


def test_trail_editor_elsewhere_makes_a_new_trail(frame, monkeypatch):
    one = _bookmark(frame.store, "One")

    def fill(dlg):
        assert dlg.title.GetValue() == ""
        dlg.title.SetValue("Fresh")
        dlg.picker.SetValue("One")
        dlg._on_add_step(None)

    _answer(monkeypatch, fill)
    frame.said.clear()
    frame._on_trail_editor(None)
    trails = frame.store.list_trails()
    assert [t.title for t in trails] == ["Fresh"]
    assert [s["beacon_id"] for s in trails[0].steps] == [one.beacon_id]
    assert frame.said == ["Trail Fresh saved with one step"]


def test_cancel_changes_nothing(frame, monkeypatch):
    monkeypatch.setattr(trails_ui, "show_modal_dialog", lambda _d, _l: wx.ID_CANCEL)
    frame.said.clear()
    assert trails_ui.open_editor(frame) is False
    assert frame.store.list_trails() == [] and frame.said == []
