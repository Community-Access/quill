"""A message box answers ``wx.YES``, never ``wx.ID_YES`` (#3791).

``wx.MessageBox`` -- and so every ``_show_message_box`` / ``show_message_box``
wrapper over it -- returns the *style* constants ``wx.YES`` (2), ``wx.NO`` (8),
``wx.OK`` (4) and ``wx.CANCEL`` (16). Only ``wx.MessageDialog.ShowModal`` returns
the ``wx.ID_*`` ids. A caller that compares a message box's answer to
``wx.ID_YES`` alone never sees Yes: Delete Current File and Infer Indentation
did nothing on Yes, and the vault, keymap, DAISY-export, list-conversion and
verbosity confirmations shared the shape. Unit tests missed it because their fake
``wx`` returned whichever constant the code compared against.

The gate reads the source: any comparison whose operand is the answer of a
message box (called directly, or the variable it was last assigned to in the
same function) must not test an ``ID_*`` constant without its style twin.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
import wx

ROOT = Path(__file__).resolve().parents[3]
_BOX_CALLS = {"_show_message_box", "show_message_box", "MessageBox"}
_TWIN = {"ID_YES": "YES", "ID_NO": "NO", "ID_OK": "OK", "ID_CANCEL": "CANCEL"}


def _call_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Attribute):
            return func.attr
        if isinstance(func, ast.Name):
            return func.id
    return None


def _wx_attrs(node: ast.AST) -> set[str]:
    return {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}


def _id_only_comparisons(path: Path, root: Path = ROOT) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[str] = []
    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        assigns: dict[str, list[tuple[int, bool]]] = {}
        for node in ast.walk(func):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        is_box = _call_name(node.value) in _BOX_CALLS
                        assigns.setdefault(target.id, []).append((node.lineno, is_box))
        for node in ast.walk(func):
            if not isinstance(node, ast.Compare):
                continue
            operands = [node.left, *node.comparators]
            from_box = any(_call_name(op) in _BOX_CALLS for op in operands)
            for op in operands:
                if isinstance(op, ast.Name) and op.id in assigns:
                    earlier = [a for a in assigns[op.id] if a[0] <= node.lineno]
                    if earlier and max(earlier)[1]:
                        from_box = True
            if not from_box:
                continue
            attrs = _wx_attrs(node)
            lonely = [
                ident for ident, twin in _TWIN.items() if ident in attrs and twin not in attrs
            ]
            if lonely:
                rel = path.relative_to(root).as_posix()
                found.append(f"{rel}:{node.lineno} compares a message box answer to {lonely}")
    return found


def test_no_message_box_answer_is_compared_to_an_id_constant_alone() -> None:
    offenders: list[str] = []
    for top in ("quill", "standalone"):
        for path in sorted((ROOT / top).rglob("*.py")):
            text = path.read_text(encoding="utf-8", errors="replace")
            # Parsing only the files that could hold the shape keeps this fast.
            if "ID_" in text and any(name in text for name in _BOX_CALLS):
                offenders.extend(_id_only_comparisons(path))
    assert offenders == [], (
        "wx.MessageBox returns wx.YES/NO/OK/CANCEL, not wx.ID_*; compare with "
        "`in (wx.YES, wx.ID_YES)`:\n" + "\n".join(offenders)
    )


def test_the_gate_sees_the_shape_it_guards(tmp_path: Path) -> None:
    sample = tmp_path / "probe.py"
    sample.write_text(
        "def ask(self, wx):\n"
        "    answer = self._show_message_box('m', 'c', wx.YES_NO)\n"
        "    if answer == wx.ID_YES:\n"
        "        return 1\n"
        "    if answer in (wx.YES, wx.ID_YES):\n"
        "        return 2\n"
        "    answer = self._ask_dialog()\n"
        "    return answer == wx.ID_YES\n",
        encoding="utf-8",
    )
    assert _id_only_comparisons(sample, tmp_path) == [
        "probe.py:3 compares a message box answer to ['ID_YES']"
    ]


def test_the_style_and_id_constants_really_differ() -> None:
    # The premise of the gate: if wx ever made these equal the gate is moot.
    assert wx.YES != wx.ID_YES
    assert wx.NO != wx.ID_NO


class _ListStudioHost:
    """Just enough host for ListStudioMixin._confirm_list_conversion."""

    _wx = wx

    def __init__(self, answer: int) -> None:
        self._answer = answer

    def _show_message_box(self, message: str, caption: str, style: int) -> int:
        return self._answer


@pytest.mark.parametrize(("answer", "expected"), [(wx.YES, True), (wx.NO, False)])
def test_list_conversion_hears_a_real_yes(answer: int, expected: bool) -> None:
    from quill.ui.main_frame_list_studio import ListStudioMixin

    host = _ListStudioHost(answer)
    assert ListStudioMixin._confirm_list_conversion(host, ["nesting"]) is expected  # type: ignore[arg-type]
