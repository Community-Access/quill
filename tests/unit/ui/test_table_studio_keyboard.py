"""Exercise the grid commands without a display or native UIA provider."""

from types import SimpleNamespace as NS
from unittest.mock import Mock, call

import pytest

from quill.core.table_studio import TableDocumentModel
from quill.ui import table_studio as studio


def grid():
    control = Mock()
    control._model = TableDocumentModel.from_lists(headers=["Name"], rows=[["A"], ["B"], ["C"]])
    control._active_col = 0
    control.selected = 0
    control._row_col = lambda: (control.selected, 0)
    control._move_row = lambda delta: studio.TableListCtrl._move_row(control, delta)
    control._select_row = lambda row: setattr(control, "selected", row)
    control.GetItemCount.return_value = 3
    return control


def test_repeated_alt_down_moves_same_row(monkeypatch):
    view = grid()
    keys = NS(MOD_ALT=1, MOD_CONTROL=2, MOD_SHIFT=4, WXK_UP=5, WXK_DOWN=6)
    monkeypatch.setattr(studio, "wx", keys)
    event = NS(GetKeyCode=lambda: keys.WXK_DOWN, GetModifiers=lambda: keys.MOD_ALT)
    for i in (1, 2, 2):
        studio.TableListCtrl._on_key(view, event)
        assert view.selected == i
        assert view._model.value(view.selected, 0) == "A"
    assert view._announce.call_count == 2


def test_column_width_uses_grid_scale(monkeypatch):
    view = grid()
    monkeypatch.setattr(studio, "dip", lambda window, value: 2 * value, raising=False)
    studio.TableListCtrl._setup_columns(view)
    assert view.InsertColumn.call_args.kwargs["width"] == 2 * max(
        view._model.columns[0].width_hint, 90
    )


@pytest.mark.parametrize("method", ["edit_active_cell", "rename_column_header"])
@pytest.mark.parametrize("accept", [False, True])
def test_modal_returns_to_grid(monkeypatch, method, accept):
    view = grid()
    dialog = Mock()
    dialog.__enter__ = Mock(return_value=dialog)
    dialog.__exit__ = Mock(return_value=False)
    dialog.GetValue.return_value = "Updated"
    modal = Mock(return_value=1 if accept else 0)
    monkeypatch.setattr(studio, "show_modal_dialog", modal, raising=False)
    monkeypatch.setattr(studio, "wx", NS(TextEntryDialog=Mock(return_value=dialog), ID_OK=1))
    getattr(studio.TableListCtrl, method)(view)
    modal.assert_called_once()
    view.SetFocus.assert_called_once()
    if method == "edit_active_cell":
        assert view._model.value(0, 0) == ("Updated" if accept else "A")
    else:
        assert view._model.col_header(0) == ("Updated" if accept else "Name")


def test_menu_events_belong_to_each_popup(monkeypatch):
    view = grid()
    menus = [Mock(), Mock()]
    monkeypatch.setattr(studio, "wx", NS(Menu=Mock(side_effect=menus), EVT_MENU=1, ID_ANY=-1))
    for menu in menus:
        studio.TableListCtrl.show_context_menu(view)
        menu.Destroy.assert_called_once()
        assert menu.Bind.call_count == menu.Append.call_count > 0
        menu.Bind.call_args_list[0].args[1](None)
    view.Bind.assert_not_called()
    assert view.edit_active_cell.call_args_list == [call(), call()]
