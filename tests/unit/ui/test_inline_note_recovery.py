"""Run the private note commands with the two host persistence implementations."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import inline_notes
from quill.ui.inline_notes_commands import InlineNotesCommandsMixin
from quill.ui.main_frame_inline_notes import InlineNotesMixin


@pytest.mark.parametrize("host_class", [InlineNotesMixin, InlineNotesCommandsMixin])
@pytest.mark.parametrize("action", ["add", "edit", "delete", "all"])
def test_failed_write_preserves_prior_notes_and_offers_the_draft(
    host_class, action, tmp_path, monkeypatch
):
    host = host_class()
    path = tmp_path / "sample.txt"
    host.document = SimpleNamespace(path=path)
    host.path = path
    vault = inline_notes.InlineNoteVault(path=tmp_path / "vault.json")
    host._inline_note_vault = vault
    key = vault.key_for(path)
    old = inline_notes.make_inline_note("original", "example", 0, 3)
    vault.set_notes(key, [old])
    before = vault.path.read_bytes()
    tab = SimpleNamespace(inline_notes=[old])
    host._active_tab = lambda: tab
    host._inline_notes = [old]
    control = Mock()
    control.GetValue.return_value = "example"
    control.GetSelection.return_value = (0, 3)
    control.GetInsertionPoint.return_value = 0
    host._host_control = lambda: control
    host._host_kind = lambda: "plain"
    host._host_parent = lambda: None
    host._host_ask_yes_no = lambda *_: True
    heard = []
    host._host_say = heard.append
    host._notes_in_file_default = lambda *_: False
    prompts = []

    def dialog(*args, **kwargs):
        prompts.append(kwargs)
        if len(prompts) == 1:
            return "save", "my draft", False
        return "cancel", "", False

    monkeypatch.setattr("quill.ui.inline_note_dialog.show_inline_note_dialog", dialog)
    with monkeypatch.context() as context:
        context.setattr(inline_notes, "write_json_atomic", Mock(side_effect=OSError("full")))
        if action == "add":
            host.cmd_add_inline_note()
        elif action == "edit":
            host._edit_note_row(host._note_rows()[0])
        elif action == "delete":
            host.cmd_delete_inline_note()
        else:
            assert host._remove_all_notes() == 0
    assert vault.path.read_bytes() == before
    assert vault.notes_for(key) == host._inline_notes == tab.inline_notes == [old]
    assert any("not saved" in line.lower() for line in heard)
    assert not any(
        word in line for line in heard for word in ("added", "updated", "deleted", "removed")
    )
    if action in {"add", "edit"}:
        assert prompts[1]["initial"] == "my draft"
    else:
        host.cmd_delete_inline_note()
        assert not inline_notes.InlineNoteVault.load(vault.path).notes_for(key)
