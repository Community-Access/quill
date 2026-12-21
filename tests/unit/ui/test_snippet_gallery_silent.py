"""Snippet Gallery does not repeat what the screen reader says (#4690 row 13, GATE-13)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.main_frame import MainFrame


def _entry(name: str, body: str):
    return SimpleNamespace(name=name, body=body, params=[])


def test_gallery_is_silent_before_open_and_on_selection_changes(wx_session_app) -> None:
    import wx

    spoken: list[str] = []
    entries = [("Tools", "q1", _entry("One", "first body")), ("Tools", "q2", _entry("Two", "2nd"))]
    previews: list[str] = []

    def modal(dialog, _title):  # noqa: ANN001
        assert spoken == []  # nothing was announced before the dialog is shown
        chooser = dialog.FindWindowByName("Gallery snippets")
        preview = dialog.FindWindowByName("Snippet preview")
        previews.append(preview.GetValue())
        chooser.SetSelection(1)
        chooser.ProcessEvent(wx.CommandEvent(wx.EVT_LISTBOX.typeId, chooser.GetId()))
        previews.append(preview.GetValue())
        return wx.ID_CANCEL

    host = SimpleNamespace(
        _wx=wx,
        frame=None,
        collect_snippet_gallery=lambda: entries,
        _set_status=lambda _m: None,
        _announce=spoken.append,
        _show_modal_dialog=modal,
    )
    MainFrame.open_snippet_gallery(host)
    assert previews == ["first body", "2nd"]  # the preview still follows the selection
    assert spoken == []  # the list says the selection; the app says nothing
