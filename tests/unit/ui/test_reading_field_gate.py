"""Gate: a multi-line read-only text box is built by ``reading_field``.

A box of read-only text to read -- a report, a transcript, an answer, a log,
help -- used to be built by hand, and each one picked its own size; most
picked a small one, so a sighted helper saw three lines of what a screen
reader was arrowing through (2026-12-01). :mod:`quill.ui.read_only_text` sizes
them from the font, word-wraps them, names them and makes them grow with the
window. This gate keeps it the only way: it fails on a ``wx.TextCtrl`` built
anywhere under ``quill/`` with both ``TE_MULTILINE`` and ``TE_READONLY`` in
its style, outside that module.

The scan is an AST walk. The style is the ``style=`` argument or the sixth
positional one; when it is a plain name, every assignment to that name in the
same function counts too, so ``style = wx.TE_MULTILINE | wx.TE_READONLY``
followed by ``wx.TextCtrl(..., style=style)`` is seen.

``ALLOWED`` names the functions that may still build one, keyed
``path::Qualified.name``, each with its reason. It may only shrink: an entry
that no longer matches anything fails, and so does a longer list.
"""

from __future__ import annotations

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCAN_ROOT = REPO_ROOT / "quill"
HELPER = "quill/ui/read_only_text.py"

_OTHER_BRANCH = "being changed on another branch; migrate after merge"
_SHORT = "deliberately short status readout, not text to read at length"

#: Functions that may still build a multi-line read-only ``wx.TextCtrl`` by hand.
ALLOWED: dict[str, str] = {}

#: The most entries ``ALLOWED`` may ever hold again. Lower it when you migrate one.
_CEILING = 0


def _qualname(stack: list[ast.AST]) -> str:
    names = [
        n.name
        for n in stack
        if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    return ".".join(names) or "<module>"


def _style_text(call: ast.Call, scope: ast.AST) -> str:
    styles = [kw.value for kw in call.keywords if kw.arg == "style"]
    if len(call.args) >= 6:
        styles.append(call.args[5])
    parts: list[str] = []
    for style in styles:
        parts.append(ast.unparse(style))
        if isinstance(style, ast.Name):
            for node in ast.walk(scope):
                if isinstance(node, ast.Assign) and any(
                    isinstance(t, ast.Name) and t.id == style.id for t in node.targets
                ):
                    parts.append(ast.unparse(node.value))
                elif (
                    isinstance(node, (ast.AugAssign, ast.AnnAssign))
                    and isinstance(node.target, ast.Name)
                    and node.target.id == style.id
                    and node.value is not None
                ):
                    parts.append(ast.unparse(node.value))
    return " ".join(parts)


def find_read_only_text_ctrls(source: str) -> list[tuple[str, int]]:
    """``(qualified function name, line)`` of each hand-built reading box."""
    tree = ast.parse(source)
    hits: list[tuple[str, int]] = []

    def visit(node: ast.AST, stack: list[ast.AST]) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Call):
                func = ast.unparse(child.func)
                if func == "TextCtrl" or func.endswith(".TextCtrl"):
                    scope = next(
                        (
                            n
                            for n in reversed(stack)
                            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                        ),
                        tree,
                    )
                    text = _style_text(child, scope)
                    if "TE_MULTILINE" in text and "TE_READONLY" in text:
                        hits.append((_qualname(stack), child.lineno))
            scoped = isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            visit(child, [*stack, child] if scoped else stack)

    visit(tree, [])
    return hits


def _scan() -> dict[str, list[int]]:
    found: dict[str, list[int]] = {}
    for path in sorted(SCAN_ROOT.rglob("*.py")):
        relative = path.relative_to(REPO_ROOT).as_posix()
        if relative == HELPER:
            continue
        source = path.read_text(encoding="utf-8")
        if "TE_READONLY" not in source:
            continue
        for qualname, line in find_read_only_text_ctrls(source):
            found.setdefault(f"{relative}::{qualname}", []).append(line)
    return found


def test_every_reading_box_is_built_by_reading_field() -> None:
    found = _scan()
    offenders = [
        f"{key.split('::')[0]}:{line} ({key.split('::')[1]})"
        for key, lines in sorted(found.items())
        if key not in ALLOWED
        for line in lines
    ]
    assert not offenders, (
        "these build a multi-line read-only wx.TextCtrl by hand. Use "
        "quill.ui.read_only_text.reading_field (and add_reading_field), which "
        "sizes it from the font so it shows enough to read, word-wraps it, "
        "names it and lets it grow with the window:\n  " + "\n  ".join(offenders)
    )


def test_the_allowlist_has_no_stale_entries() -> None:
    found = _scan()
    stale = sorted(key for key in ALLOWED if key not in found)
    assert not stale, f"these ALLOWED entries match nothing any more; delete them: {stale}"


def test_the_allowlist_only_shrinks() -> None:
    assert len(ALLOWED) <= _CEILING, (
        f"ALLOWED grew to {len(ALLOWED)} (ceiling {_CEILING}). Build the new box "
        "with reading_field instead of allowlisting it."
    )
    assert all(reason.strip() for reason in ALLOWED.values()), "every entry needs a reason"


def test_the_scan_sees_each_shape_it_claims_to() -> None:
    source = (
        "import wx\n"
        "class Box:\n"
        "    def build(self, parent):\n"
        "        a = wx.TextCtrl(parent, style=wx.TE_MULTILINE | wx.TE_READONLY)\n"
        "        style = wx.TE_READONLY | wx.TE_MULTILINE | wx.TE_RICH2\n"
        "        b = wx.TextCtrl(parent, style=style)\n"
        "        c = wx.TextCtrl(parent, -1, '', wx.DefaultPosition, wx.DefaultSize,\n"
        "                        wx.TE_MULTILINE | wx.TE_READONLY)\n"
        "        d = wx.TextCtrl(parent, style=wx.TE_READONLY)\n"
        "        e = wx.TextCtrl(parent, style=wx.TE_MULTILINE)\n"
        "        return a, b, c, d, e\n"
    )
    assert find_read_only_text_ctrls(source) == [
        ("Box.build", 4),
        ("Box.build", 6),
        ("Box.build", 7),
    ]
