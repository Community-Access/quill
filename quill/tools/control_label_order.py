"""GATE-CTLLABEL's second half: a caption built after its control, and spin boxes.

:mod:`quill.tools.control_label_scan` asks "is a static text built just before
this control?". Two shapes answered yes, or "spoken", and were still heard wrong
under JAWS (owner, 2026-12-14, QUILL Capture: "the capture spin buttons are not
labeled properly"). Both were measured on wxMSW 3.3.4 / wxPython 4.3.2 by reading
the MSAA ``accName`` of the window that takes focus;
``tests/unit/ui/test_control_label_order_msw.py`` repeats the measurement, so a
wx upgrade that changes any of it says so.

**A caption built after its control.** A label helper (``_label(text, widget)``,
``row(sizer, text, ctrl)``) is handed a control that Python has *already built*
-- arguments are evaluated before the call -- and then builds its caption. The
control is therefore named by the caption before it: the previous field's. The
scan used to file the helper's caption at the call's opening position, which is
correct only for a control built later by a factory (``lambda page:
wx.SpinCtrl(page)``) and exactly backwards for one passed in. Every control
handed to a label helper that does not also speak its name is ``misordered``. A
helper that calls ``set_spoken_name`` on what it is given is fine for every
control except the next one.

``MoveBeforeInTabOrder`` does not rescue a late caption: it reorders wx's tab
chain and leaves the Windows z-order, and so the name, as it was (measured).

**Spin boxes** are the exception to ``set_spoken_name``:

* ``wx.SpinCtrl``'s window is its arrows. The edit that takes focus is a
  *sibling* wxPython has no object for, and Windows names it from the static
  text just before it. ``set_spoken_name`` names the arrows and nothing a
  listener hears, so a ``wx.SpinCtrl`` is only ever named by being built right
  after its own caption.
* ``wx.SpinCtrlDouble`` is a composite; its edit is an inner child that no
  caption ever names (``accName`` is empty however the caption is placed). Only
  ``set_spoken_name``, which names the inner edit, gives it a name.

Either shape that fails is ``spin-unheard``. Both new statuses fail the build
through the same snapshot and ratchet as the rest of GATE-CTLLABEL.
"""

from __future__ import annotations

import ast
from collections.abc import Sequence
from typing import Any

#: Named only by the static text before its sibling edit; ``set_spoken_name``
#: does not reach that edit.
SIBLING_EDIT_SPINS: frozenset[str] = frozenset({"wx.SpinCtrl"})

#: Named only by ``set_spoken_name``; no caption reaches the inner edit.
INNER_EDIT_SPINS: frozenset[str] = frozenset({"wx.SpinCtrlDouble"})

MISORDERED = "misordered"
SPIN_UNHEARD = "spin-unheard"

#: Naming functions that are spoken only when imported from a given module: QUILL
#: Studio's ``set_accessible_name`` gives every part of a control (a spin's inner
#: edit too) a ``wx.Accessible``; the shared one of that name only sets the wx name.
SPEAKING_IMPORTS: frozenset[tuple[str, str]] = frozenset({
    ("quill.ui.audio_studio.pages_base", "set_accessible_name"),
})


def speaking_imports(tree: ast.Module) -> frozenset[str]:
    """The local names in *tree* bound to a naming function that speaks."""
    return frozenset(
        alias.asname or alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
        if (node.module, alias.name) in SPEAKING_IMPORTS
    )


#: The calls through which a helper gives what it was handed a spoken name.
_SPEAKING_CALLS: frozenset[str] = frozenset({"set_spoken_name", "labelled_row"})


def speaking_helpers_in(tree: ast.Module, helpers: frozenset[str] | set[str]) -> set[str]:
    """The label helpers whose body passes something to ``set_spoken_name``.

    The control such a helper is handed is spoken by name even though its
    caption comes after it -- right for every control but a ``wx.SpinCtrl``.
    """
    found: set[str] = set()
    for node in ast.walk(tree) if helpers else ():
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) or node.name not in helpers:
            continue
        params = {arg.arg for arg in (*node.args.args, *node.args.kwonlyargs)}
        for inner in ast.walk(node):
            if (
                isinstance(inner, ast.Call)
                and isinstance(inner.func, ast.Name)
                and inner.func.id in _SPEAKING_CALLS
                and inner.args
                and any(
                    isinstance(sub, ast.Name) and sub.id in params
                    for sub in ast.walk(inner.args[0])
                )
            ):
                found.add(node.name)
                break
    return found


def refine(
    kind: str,
    status: str,
    *,
    late: bool,
    voiced: bool,
    spoken: bool,
    labelled: str,
    spoken_status: str,
) -> str:
    """The status after the two rules above, given the scan's first answer.

    *late*: handed to a label helper that does not speak it. *voiced*: handed
    to one that does. *spoken*: passed to ``set_spoken_name`` in its own scope.
    """
    if kind in INNER_EDIT_SPINS:
        if spoken or voiced:
            return spoken_status
        return SPIN_UNHEARD if status in (labelled, spoken_status) or late else status
    if kind in SIBLING_EDIT_SPINS:
        if late or voiced:
            return SPIN_UNHEARD
        return SPIN_UNHEARD if status == spoken_status else status
    if voiced or (late and spoken):
        return spoken_status
    if late:
        return MISORDERED
    return status


#: Sizer calls whose item argument places a window in visual order.
_PLACING = {"Add": 0, "Prepend": 0, "Insert": 1}


def placement(node: ast.Call) -> tuple[str, tuple[str, object]] | None:
    """``(sizer, item)`` for ``sizer.Add(item, ...)``; ``None`` for any other call.

    *item* is ``("at", (line, col))`` for a window built in the call itself and
    ``("name", "self._x")`` for one built earlier.
    """
    func = node.func
    if not isinstance(func, ast.Attribute) or func.attr not in _PLACING:
        return None
    where = _PLACING[func.attr]
    if len(node.args) <= where:
        return None
    item = node.args[where]
    if isinstance(item, ast.Call):
        return ast.unparse(func.value), ("at", (item.lineno, item.col_offset))
    if isinstance(item, ast.Name | ast.Attribute):
        return ast.unparse(func.value), ("name", ast.unparse(item))
    return None


def caption_mismatches(
    events: list[tuple[int, int, str, str]],
    placed: list[tuple[tuple[int, int], str, tuple[str, object]]],
    bound: Sequence[tuple[tuple[int, int], str]] = (),
) -> set[tuple[int, int]]:
    """Controls placed right after a caption that was not built right before them.

    A sighted reader sees the caption beside the control; Windows names the
    control from whatever static text was *built* just before it. When the two
    differ -- the caption built after the control, or something built between
    -- the control speaks another field's caption, or none.
    """
    ordered = sorted(events)
    index = {(line, col): i for i, (line, col, _kind, _name) in enumerate(ordered)}

    def resolve(at: tuple[int, int], item: tuple[str, object]) -> int | None:
        how, value = item
        if how == "at":
            return index.get(value)  # type: ignore[arg-type]
        # The binding in force at the Add: if it was not a window built here
        # (a button, a parameter), the item is not one of ours.
        latest = max((where for where, name in bound if name == value and where < at), default=None)
        return index.get(latest) if latest is not None else None

    rows: dict[str, list[int | None]] = {}
    for at, sizer, item in sorted(placed):
        rows.setdefault(sizer, []).append(resolve(at, item))
    found: set[tuple[int, int]] = set()
    for row in rows.values():
        for caption, control in zip(row, row[1:], strict=False):
            if caption is None or control is None:
                continue
            between = ordered[caption + 1 : control] if caption < control else [("", "", "")]
            if all(event[2] == "<label helper>" for event in between):
                continue
            if ordered[caption][2] == "wx.StaticText" and ordered[control][2] not in (
                "wx.StaticText",
                "<label helper>",
            ):
                found.add((ordered[control][0], ordered[control][1]))
    return found


def visit_helper_call(visitor: Any, node: ast.Call, speaks: bool) -> None:
    """Visit a label helper's call the way Python runs it.

    Its arguments are built first, so a control passed in is ``late`` (or
    ``voiced``, if the helper speaks it); then the helper builds its caption,
    recorded at the call's end; then any factory (a lambda) runs inside the
    helper, after the caption, so its control is recorded after that.
    """
    key = visitor._key
    visitor.visit(node.func)
    marked = (visitor.voiced if speaks else visitor.late).setdefault(key, set())
    factories: list[ast.expr] = []
    for arg in (*node.args, *(kw.value for kw in node.keywords)):
        if isinstance(arg, ast.Lambda):
            factories.append(arg)
            continue
        before = len(visitor.events.get(key, []))
        visitor.visit(arg)
        for line, col, kind, _assigned in visitor.events.get(key, [])[before:]:
            if kind not in ("wx.StaticText", "<label helper>"):
                marked.add((line, col))
        if isinstance(arg, ast.Name | ast.Attribute):
            marked.add(ast.unparse(arg))
    end = (node.end_lineno or node.lineno, node.end_col_offset or node.col_offset)
    visitor.events.setdefault(key, []).append((*end, "<label helper>", ""))
    outer, visitor._shift = visitor._shift, end
    for factory in factories:
        visitor.visit(factory)
    visitor._shift = outer
