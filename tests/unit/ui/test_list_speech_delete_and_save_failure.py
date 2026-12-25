"""List Speech Templates: Delete asks first, and a failed save changes nothing (#4705 row 16).

Delete Template removed the saved template at once, and every action moved the
window on to its new state before writing the file -- so a write that failed
left the window showing templates the disk did not have.
"""

from __future__ import annotations

import pytest

from quill.core.list_speech.store import load_library

wx = pytest.importorskip("wx")


@pytest.fixture
def rig(wx_session_app, tmp_path, monkeypatch):
    from quill.core.list_speech import store
    from quill.ui import list_speech_dialog as mod

    path = tmp_path / "t.json"
    state = {"answer": wx.YES, "asked": [], "fail": False}

    def save(library) -> None:
        if state["fail"]:
            raise OSError("the disk is full")
        store.save_library(library, path)

    def ask(message, caption, _style, _parent=None, **_kw) -> int:
        state["asked"].append((caption, message))
        return state["answer"]

    monkeypatch.setattr(store, "library_path", lambda: path)
    monkeypatch.setattr(mod, "load_library", lambda: store.load_library(path))
    monkeypatch.setattr(mod, "save_library", save)
    monkeypatch.setattr(mod, "show_message_box", ask)
    said: list[str] = []
    window = mod.ListSpeechDialog(None, list_type="github_issues", announce_cb=said.append)
    # One saved template to work on, chosen as the current source.
    monkeypatch.setattr(window, "_ask_name", lambda _title, _default: "Mine")
    window._save_as()
    assert said[-1].startswith("Saved") and _names(path) == ["Mine"]
    yield window, said, path, state
    window.dialog.Destroy()


def _names(path) -> list[str]:
    library, _notice = load_library(path)
    return [template.name for template in library.templates]


def test_delete_asks_first_and_no_keeps_the_template(rig) -> None:
    window, said, path, state = rig
    state["answer"] = wx.NO

    window._delete_saved()

    assert state["asked"] and state["asked"][0][0] == "Delete Template"
    assert '"Mine"' in state["asked"][0][1]
    assert _names(path) == ["Mine"]
    assert said[-1] == "Nothing was deleted."


def test_delete_after_yes_removes_it_and_says_so(rig) -> None:
    window, said, path, _state = rig

    window._delete_saved()

    assert _names(path) == []
    assert said[-1].startswith("Deleted Mine.")


def test_delete_with_no_saved_template_chosen_asks_nothing(rig) -> None:
    window, said, _path, state = rig
    window._source.SetSelection(window._sources.index("builtin:brief"))
    window._on_source(None)

    window._delete_saved()

    assert state["asked"] == []
    assert said[-1] == "Only a saved template can be deleted."


def test_a_failed_save_keeps_the_template_on_disk_and_in_the_window(rig) -> None:
    window, said, path, state = rig
    before = window._state
    state["fail"] = True

    window._delete_saved()

    assert window._state is before, "the window did not move on to a state the file refused"
    assert said[-1] == "Could not save the templates: the disk is full. Nothing was changed."
    state["fail"] = False
    assert _names(path) == ["Mine"]


def test_a_failed_rename_leaves_the_old_name(rig, monkeypatch) -> None:
    window, said, path, state = rig
    monkeypatch.setattr(window, "_ask_name", lambda _title, _default: "Renamed")
    state["fail"] = True

    window._rename_saved()

    assert said[-1].startswith("Could not save the templates")
    assert window._state.draft.name == "Mine"
    state["fail"] = False
    assert _names(path) == ["Mine"]
