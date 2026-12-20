"""The vault respects native controls. Browser editing follows modal dismissal."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.ui import dialog_contract
from quill.ui import sticky_notes_browser as browser
from quill.ui.sticky_notes import StickyNotesVaultDialog


@pytest.mark.parametrize("in_list", [False, True])
@pytest.mark.parametrize(
    "key,action",
    [
        (13, "_edit_selected"),
        (127, "_delete_selected"),
        (67, "_copy_selected"),
        (121, "_show_context_menu"),
    ],
)
def test_only_vault_list_owns_note_shortcuts(in_list, key, action):
    vault = StickyNotesVaultDialog.__new__(StickyNotesVaultDialog)
    vault.list = Mock()
    focus = vault.list if in_list else Mock()
    vault._wx = SimpleNamespace(
        Window=SimpleNamespace(FindFocus=lambda: focus),
        WXK_RETURN=13,
        WXK_NUMPAD_ENTER=370,
        WXK_DELETE=127,
        WXK_F10=121,
    )
    callback = Mock()
    setattr(vault, action, callback)
    event = Mock()
    event.GetKeyCode.return_value = key
    event.ControlDown.return_value = key == 67
    event.ShiftDown.return_value = key == 121
    vault._on_char_hook(event)
    assert callback.call_count == int(in_list)
    assert event.Skip.call_count == int(not in_list)


@pytest.mark.parametrize("edit", [False, True])
def test_search_opens_quietly_and_edit_follows_destroy(monkeypatch, edit):
    order = []
    pending = []
    host = browser.StickyNotesBrowserDialog.__new__(browser.StickyNotesBrowserDialog)
    host._wx = SimpleNamespace(
        ID_CANCEL=2,
        ID_OK=1,
        WXK_RETURN=13,
        WXK_NUMPAD_ENTER=370,
        WXK_DOWN=317,
        CallAfter=lambda fn, key: pending.append((fn, key)),
    )
    host.dialog = Mock()
    host.dialog.Destroy.side_effect = lambda: order.append("destroyed")
    host._search = Mock()
    host._search.SetFocus.side_effect = lambda: order.append("focus")
    host._all_notes = host._visible = [SimpleNamespace(id="first")]
    host._list = Mock()
    host._list.GetSelection.return_value = 0
    host._announce = Mock()
    host._on_edit = lambda key: order.append(key)

    def show(*args, **kwargs):
        if edit:
            host._on_search_key(SimpleNamespace(GetKeyCode=lambda: 13))
            host.dialog.EndModal.assert_called_once_with(1)
            host._visible.clear()
        order.append("returned")
        return 1 if edit else 2

    monkeypatch.setattr(browser, "apply_modal_ids", Mock())
    monkeypatch.setattr(dialog_contract, "show_modal_dialog", show)
    host.show()
    assert order == ["focus", "returned", "destroyed"]
    host._announce.assert_not_called()
    assert len(pending) == int(edit)
    for fn, key in pending:
        fn(key)
    assert order == ["focus", "returned", "destroyed"] + (["first"] if edit else [])
