"""Tray-icon right-click menu: keyboard routes and literal Copy Tray text."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.main_frame import MainFrame


class _Slot:
    def __init__(self, label: str, text: str) -> None:
        self.label = label
        self._text = text

    def is_empty(self) -> bool:
        return not self._text

    def preview(self, limit: int) -> str:
        return self._text[:limit]


class _Icon:
    def __init__(self) -> None:
        self.top: list[str] = []
        self.sub: list[str] = []

    def PopupMenu(self, menu) -> None:  # noqa: N802 - wx name
        for item in menu.GetMenuItems():
            if item.IsSeparator():
                continue
            self.top.append(item.GetItemLabel())
            sub = item.GetSubMenu()
            if sub is not None:
                self.sub = [i.GetItemLabel() for i in sub.GetMenuItems() if not i.IsSeparator()]


def _popup(wx_session_app, slots):
    import wx

    icon = _Icon()
    tray = SimpleNamespace(all_slots=lambda: slots)
    host = SimpleNamespace(
        _wx=wx,
        _tray_icon=icon,
        _feature_enabled=lambda key: key in {"core.abbreviations", "core.notes"},
        _tray=lambda: tray,
    )
    MainFrame._on_tray_right_click(host, None)
    return icon


def _mnemonics(labels: list[str]) -> list[str]:
    found = []
    for label in labels:
        text = label.replace("&&", "")
        if "&" in text:
            found.append(text[text.index("&") + 1].lower())
    return found


def test_every_tray_row_has_one_distinct_access_key(wx_session_app) -> None:
    icon = _popup(wx_session_app, [(1, _Slot("", "hello"))])
    assert len(_mnemonics(icon.top)) == len(icon.top), icon.top
    assert len(set(_mnemonics(icon.top))) == len(icon.top), icon.top


def test_copy_tray_labels_and_previews_are_literal(wx_session_app) -> None:
    icon = _popup(wx_session_app, [(1, _Slot("R&D", "fish & chips"))])
    row = icon.sub[0]
    assert "R&&D" in row
    assert "fish && chips" in row
    # Only the slot number is a mnemonic; nothing the user typed is.
    assert _mnemonics([row]) == ["1"]


def test_slots_ten_and_up_do_not_reuse_the_one_key(wx_session_app) -> None:
    slots = [(n, _Slot("", f"text {n}")) for n in (1, 10, 11, 12)]
    icon = _popup(wx_session_app, slots)
    keys = _mnemonics(icon.sub[:4])
    assert len(keys) == len(set(keys))
