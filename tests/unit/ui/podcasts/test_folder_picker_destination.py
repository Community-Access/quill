"""Drive Cast's real filing command and picker with a synthetic tree."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui import dialog_contract
from quill.ui.podcasts import folder_picker_dialog, show_filing
from quill.ui.podcasts.folder_picker_dialog import FolderPickerDialog, FolderPickerResult


def _item(label):
    return SimpleNamespace(IsOk=lambda: True, label=label)


@pytest.fixture
def picker(monkeypatch):
    library = PodcastLibrary()
    source = library.add_folder("Current")
    news = library.add_folder("News")
    library.add_folder("Politics", parent_folder_id=news.id)
    library.shows.append(PodcastShow(id="show", title="Today", folder_id=source.id))

    dialog = FolderPickerDialog.__new__(FolderPickerDialog)
    dialog._library = library
    dialog._scope = "library"
    dialog._folders_provider = None
    dialog._purpose = "Move to Folder"
    dialog._top_level_label = "Library (top level)"
    dialog._result = FolderPickerResult(False)
    dialog._item_folder = {}
    dialog._announce = Mock()
    dialog.dialog = Mock()
    dialog._wx = SimpleNamespace(ID_OK=1, ID_CANCEL=2)
    dialog._move_btn = Mock()
    dialog._rename_btn = Mock()
    dialog._delete_btn = Mock()
    dialog._search_ctrl = Mock()
    dialog._search_ctrl.GetValue.return_value = ""
    dialog._tree = Mock()
    # Retain all items until deletion, as the native tree does.
    items = []

    def append_item(label):
        item = _item(label)
        items.append(item)
        return item

    def select_item(item):
        dialog._tree.GetSelection.return_value = item

    dialog._tree.DeleteAllItems.side_effect = items.clear
    dialog._tree.AddRoot.side_effect = append_item
    dialog._tree.AppendItem.side_effect = lambda parent, label: append_item(label)
    dialog._tree.SelectItem.side_effect = select_item
    dialog._rebuild_tree()
    monkeypatch.setattr(folder_picker_dialog, "apply_modal_ids", Mock())
    monkeypatch.setattr(show_filing, "FolderPickerDialog", lambda *a, **kw: dialog)
    return dialog


def _filter(picker, text):
    picker._search_ctrl.GetValue.return_value = text
    picker._on_search_changed(None)


def _file(picker, monkeypatch, *, copy=False):
    # Exercise wx's modal ID_OK route, which can bypass the button callback.
    monkeypatch.setattr(dialog_contract, "show_modal_dialog", lambda *a, **kw: picker._wx.ID_OK)
    show = picker._library.shows[0]
    return show_filing.file_show(
        None, picker._library, show, source_folder_id=show.folder_id, copy=copy, announce=Mock()
    )


def test_filtered_enter_targets_named_child_instead_of_root_or_ancestor(picker, monkeypatch):
    _filter(picker, "  PoLi ")
    assert _file(picker, monkeypatch)
    library = picker._library
    assert library.find_folder(library.shows[0].folder_id).name == "Politics"


@pytest.mark.parametrize("copy", [True, False])
def test_no_match_cannot_file_at_root(picker, monkeypatch, copy):
    _filter(picker, "Politics")
    _filter(picker, "Nothing here")
    picker._on_search_enter(None)
    picker._tree.SetFocus.assert_not_called()
    picker._announce.assert_called_once()
    picker._on_move(None)
    picker.dialog.EndModal.assert_not_called()
    picker._move_btn.Enable.assert_called_with(False)
    assert not _file(picker, monkeypatch, copy=copy)
    library = picker._library
    assert library.find_folder(library.shows[0].folder_id).name == "Current"
    assert not library.show_folder_copies


def test_unmapped_selection_cannot_become_top_level(picker, monkeypatch):
    picker._tree.GetSelection.return_value = _item("Stale")
    assert not _file(picker, monkeypatch)


def test_top_level_still_available_with_filter_cleared(picker, monkeypatch):
    _filter(picker, "Nothing here")
    _filter(picker, "")
    picker._on_move(None)
    assert _file(picker, monkeypatch)
    assert picker._library.shows[0].folder_id is None


def test_enter_in_search_focuses_match_for_review_then_tree_action_files(picker, monkeypatch):
    _filter(picker, "News")
    assert picker._tree.GetSelection().label == "News"
    _filter(picker, "Pol")
    picker._on_search_enter(None)
    picker._tree.SetFocus.assert_called_once()
    picker.dialog.EndModal.assert_not_called()
    assert picker._tree.GetSelection().label == "Politics"
    picker._on_move(None)
    picker.dialog.EndModal.assert_called_once_with(picker._wx.ID_OK)
    assert _file(picker, monkeypatch)
    library = picker._library
    assert library.find_folder(library.shows[0].folder_id).name == "Politics"


def test_expanding_filter_keeps_existing_matching_selection(picker):
    picker._library.add_folder("Policy")
    _filter(picker, "Politics")
    _filter(picker, "Pol")
    assert picker._tree.GetSelection().label == "Politics"
