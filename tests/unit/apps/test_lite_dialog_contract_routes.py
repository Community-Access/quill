"""QUILL Lite's Page Setup and Preferences font chooser go through the dialog
contract, never a bare ``ShowModal`` (#3184).

``show_modal_dialog`` is what installs F1 help, keeps bystander windows usable
and names unnamed controls; a direct ``ShowModal`` skips all of it.
"""

from __future__ import annotations

import ast
from pathlib import Path

import wx

import quill.apps.lite_printing as lite_printing

_APPS = Path(lite_printing.__file__).resolve().parent


def _direct_show_modal_calls(path: Path) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "ShowModal"
    ]


def test_page_setup_and_the_font_chooser_never_call_show_modal_directly() -> None:
    for name in ("lite_printing.py", "lite_preferences.py"):
        assert _direct_show_modal_calls(_APPS / name) == [], name


def test_page_setup_is_shown_through_the_dialog_contract(
    lite_window, fake_wx_dialog, monkeypatch
) -> None:
    for name in ("PrintData", "PageSetupDialogData", "PrintDialogData"):
        monkeypatch.setattr(wx, name, lambda value=None: value)
    fake_wx_dialog("PageSetupDialog", wx.ID_CANCEL, GetPageSetupData=object())
    shown: list[str] = []

    def _record(dialog, label, **_kwargs):
        shown.append(label)
        return dialog.ShowModal()

    monkeypatch.setattr(lite_printing, "show_modal_dialog", _record, raising=False)
    win = lite_window("hello")
    win.cmd_page_setup()
    assert shown == ["Page Setup"]
