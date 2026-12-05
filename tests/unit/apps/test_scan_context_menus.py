"""QUILL Scan's context menus stay complete and keyboard-addressable."""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

from quill.apps.scan_context_menus import ContextEntry, ScanContextMenuMixin

_ROOT = Path(__file__).resolve().parents[3]


class _Selection:
    def __init__(self, index: int = 0) -> None:
        self.index = index

    def GetSelection(self) -> int:  # noqa: N802 - wx shape
        return self.index


class _Editor:
    def __init__(self) -> None:
        self.selection = (1, 3)
        self.length = 12
        self.editable = True
        self.undo = self.redo = self.paste = True
        self.actions: list[str] = []

    def GetSelection(self) -> tuple[int, int]:  # noqa: N802
        return self.selection

    def GetLastPosition(self) -> int:  # noqa: N802
        return self.length

    def IsEditable(self) -> bool:  # noqa: N802
        return self.editable

    def CanUndo(self) -> bool:  # noqa: N802
        return self.undo

    def CanRedo(self) -> bool:  # noqa: N802
        return self.redo

    def CanPaste(self) -> bool:  # noqa: N802
        return self.paste

    def Undo(self) -> None:  # noqa: N802
        self.actions.append("undo")

    def Redo(self) -> None:  # noqa: N802
        self.actions.append("redo")

    def Cut(self) -> None:  # noqa: N802
        self.actions.append("cut")

    def Copy(self) -> None:  # noqa: N802
        self.actions.append("copy")

    def Paste(self) -> None:  # noqa: N802
        self.actions.append("paste")

    def SelectAll(self) -> None:  # noqa: N802
        self.actions.append("select-all")

    def SetFocus(self) -> None:  # noqa: N802
        self.actions.append("focus")

    def Remove(self, start: int, end: int) -> None:  # noqa: N802
        self.actions.append(f"delete:{start}:{end}")


class _Host(ScanContextMenuMixin):
    def __init__(self) -> None:
        self.scanners = _Selection()
        self.page_list = _Selection()
        self.editor = _Editor()
        self.current = SimpleNamespace()
        self.pages = [self.current]
        self.busy = False
        self.actions: list[tuple[object, ...]] = []

    def refresh(self) -> None:
        self.actions.append(("refresh",))

    def set_default(self) -> None:
        self.actions.append(("default",))

    def scan(self, recognize: bool) -> None:
        self.actions.append(("scan", recognize))

    def report(self) -> None:
        self.actions.append(("report",))

    def recognize_page(self, page: object) -> None:
        self.actions.append(("recognize", page))

    def save(self, image: bool) -> None:
        self.actions.append(("save", image))

    def session(self, saving: bool) -> None:
        self.actions.append(("session", saving))

    def open_scan_find(self) -> None:
        self.actions.append(("find",))

    def scan_another_page(self) -> None:
        self.actions.append(("scan-another",))

    def compare_ocr_models(self) -> None:
        self.actions.append(("compare",))

    def cmd_scan_ai_page(self) -> None:
        self.actions.append(("ask-page",))

    def save_all_pages_and_text(self) -> None:
        self.actions.append(("save-all",))


def _mnemonics(entries: tuple[ContextEntry, ...]) -> list[str]:
    found: list[str] = []
    for label, _enabled, _action in entries:
        if label is None:
            continue
        plain = label.split("\t", 1)[0]
        match = re.search(r"(?<!&)&(?!&)(.)", plain)
        assert match is not None, label
        found.append(match.group(1).casefold())
    return found


def test_every_context_menu_has_unique_keyboard_routes() -> None:
    host = _Host()
    for entries in (
        host._scanner_context_rows(),
        host._page_context_rows(),
        host._text_context_rows(),
    ):
        keys = _mnemonics(entries)
        assert len(keys) == len(set(keys))


def test_context_rows_follow_scanner_page_and_busy_state() -> None:
    host = _Host()
    host.scanners.index = -1
    assert [enabled for _label, enabled, _action in host._scanner_context_rows()] == [
        True,
        True,
        False,
        False,
        False,
        False,
        True,
        True,
    ]
    host.scanners.index = 0
    host.busy = True
    assert not host._scanner_context_rows()[0][1]
    recognize = next(
        enabled
        for label, enabled, _action in host._page_context_rows()
        if label and "Recog" in label
    )
    assert not recognize


def test_text_context_actions_use_the_live_editor_selection() -> None:
    host = _Host()
    host.editor.selection = (2, 7)
    host._delete_scan_selection()
    assert host.editor.actions[-1] == "delete:2:7"
    copy = next(
        action
        for label, _enabled, action in host._text_context_rows()
        if label is not None and "&Copy" in label
    )
    assert copy is not None
    copy()
    assert host.editor.actions[-1] == "copy"


def test_scan_wires_quill_family_surfaces_and_menu_order() -> None:
    app = (_ROOT / "quill" / "apps" / "scan.py").read_text(encoding="utf-8")
    menus = (_ROOT / "quill" / "apps" / "scan_menus.py").read_text(encoding="utf-8")
    scribe = (_ROOT / "quill" / "apps" / "scan_scribe_menu.py").read_text(encoding="utf-8")
    maintenance = (_ROOT / "quill" / "apps" / "scan_maintenance_menu.py").read_text(
        encoding="utf-8"
    )
    assert "_init_scan_status_bar()" in app
    assert "_build_scan_menu_bar()" in app
    assert "_bind_scan_context_menus()" in app
    assert "Scribe for Documents" in scribe
    assert "Command &Palette" in menus
    assert "Ctrl+," in menus
    assert "Ctrl+F" in menus
    assert "Ctrl+F5" in menus
    assert "Get Help from &Support" in maintenance
    assert "Check for &Updates" in maintenance
    assert "Focus &status bar\\tF6" in menus
    headings = [
        'bar.Append(file_menu, "&File")',
        'bar.Append(edit_menu, "&Edit")',
        'bar.Append(view_menu, "&View")',
        'bar.Append(scan_menu, "&Scan")',
        'bar.Append(tools_menu, "&Tools")',
        "self._append_app_ai_menu(bar)",
        "self._append_scan_help_menu(bar, wx)",
    ]
    assert [menus.index(heading) for heading in headings] == sorted(
        menus.index(heading) for heading in headings
    )
