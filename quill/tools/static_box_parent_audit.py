"""GATE-BOXPARENT: a control in a ``wx.StaticBoxSizer`` is a child of its box.

Since wxWidgets 2.9.1 the controls a ``wx.StaticBoxSizer`` lays out belong
inside its ``wx.StaticBox``: created with ``sizer.GetStaticBox()`` as their
parent. Made as children of the panel instead, they still draw, but wxMSW
prints a debug warning for each one when the window is laid out (Jeff, Quill
Cast's Add Podcast window, 2026-12-26: "Element wxStaticText ("&Feed
address:") of wxStaticBoxSizer should be created as child of its wxStaticBox
and not of wxPanel"), and the window is the controls' parent rather than the
group they sit in -- which is what a screen reader's group reporting and the
tab order through the group are read from.

This audit finds, per function, every control added to a static box sizer --
directly, or through a sizer nested inside it -- whose parent argument is not
that sizer's box (``sizer.GetStaticBox()``, a name bound to it, or the
``wx.StaticBox`` the sizer was built from). The scan is source-level
(``ast``), so it needs no display and no wx.

The rest of the family still has sites built the older way; they are
snapshotted in :data:`BASELINE_PATH`, which may only shrink. Quill Cast
(:data:`STRICT`) has none and may gain none.

A helper in the same module that is handed the static box sizer is followed:
the controls it adds to that sizer are held to the same rule. Not following it
let Quill Cast's Carry My Place Between Machines ship with seven controls on
the dialog beside four on the box, and wx refuses to lay out such a mixture:
the window raised instead of opening (2026-12-31). A control a helper returns
(``create_list_box(panel, ...)``) is held to it too: handing the helper the
window the box was made in is a finding, as in QUILL's Open from Remote, which
failed the same way. Pass the helper ``sizer.GetStaticBox()``.

Usage::

    python -m quill.tools.static_box_parent_audit           # report
    python -m quill.tools.static_box_parent_audit --write   # re-snapshot
"""

from __future__ import annotations

import argparse
import ast
import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.tools.group_caption_audit import FAMILY, module_paths

REPO_ROOT = Path(__file__).resolve().parents[2]

BASELINE_PATH = REPO_ROOT / "tests" / "unit" / "tools" / "fixtures" / "static_box_parent.json"

#: Modules that may have no site at all, baseline or not.
STRICT: tuple[str, ...] = (
    "quill/ui/podcasts/",
    "quill/apps/cast",
    "quill/ui/sound_enhance_dialog.py",  # Cast's Sound Enhance window
)

#: wx names that are not windows, so never a control added to a sizer.
_NOT_WINDOWS = frozenset({"Size", "Point", "SizerFlags", "GBPosition", "GBSpan", "Font", "Colour"})


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    key: str
    problem: str


def _wx_class(func: ast.expr) -> str | None:
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        if func.value.id == "wx":
            return func.attr
    return None


def _is_sizer_class(cls: str | None) -> bool:
    return cls is not None and cls.endswith("Sizer")


def _is_window_call(node: ast.expr) -> bool:
    if not isinstance(node, ast.Call):
        return False
    cls = _wx_class(node.func)
    return bool(cls) and not _is_sizer_class(cls) and cls not in _NOT_WINDOWS


def _parent_arg(call: ast.Call) -> ast.expr | None:
    for keyword in call.keywords:
        if keyword.arg == "parent":
            return keyword.value
    return call.args[0] if call.args else None


def _box_sizer_parent(call: ast.Call) -> ast.expr | None:
    """The window a ``wx.StaticBoxSizer(...)`` call creates its box in, if any.

    ``StaticBoxSizer(orient, parent, label)`` creates a box in *parent*;
    ``StaticBoxSizer(box, orient)`` wraps one that exists already.
    """
    for keyword in call.keywords:
        if keyword.arg == "parent":
            return keyword.value
    if len(call.args) >= 2 and ast.unparse(call.args[0]) in _ORIENTATIONS:
        return call.args[1]
    return None


_ORIENTATIONS = frozenset({"wx.VERTICAL", "wx.HORIZONTAL", "orient", "orientation"})


def _scopes(tree: ast.Module) -> Iterable[tuple[str, ast.AST]]:
    yield "<module>", tree

    def walk(node: ast.AST, prefix: str) -> Iterable[tuple[str, ast.AST]]:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                yield from walk(child, f"{prefix}{child.name}.")
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = f"{prefix}{child.name}"
                yield name, child
                yield from walk(child, f"{name}.")

    yield from walk(tree, "")


def _own_nodes(scope: ast.AST) -> list[ast.AST]:
    out: list[ast.AST] = []
    stack = list(ast.iter_child_nodes(scope))
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        out.append(node)
        stack.extend(ast.iter_child_nodes(node))
    return out


def _single_target(node: ast.AST) -> tuple[str, ast.expr] | None:
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        return ast.unparse(node.targets[0]), node.value
    if isinstance(node, ast.AnnAssign) and node.value is not None:
        return ast.unparse(node.target), node.value
    return None


def _scan_scope(
    rel: str,
    qualname: str,
    nodes: list[ast.AST],
    handed: dict[str, set[str]] | None = None,
    found: dict[str, set[str]] | None = None,
) -> list[Finding]:
    """One function's findings.

    *handed* names the parameters that are static box sizers, with the names
    their boxes go by. *found* receives every box sizer the function knows.
    """
    # Names bound to a static box sizer, and what each one's box may be called.
    box_sizers: dict[str, set[str]] = {name: set(names) for name, names in (handed or {}).items()}
    sizers: set[str] = set(box_sizers)
    windows: dict[str, list[tuple[int, ast.Call]]] = {}
    made: dict[str, list[tuple[int, ast.Call]]] = {}  # what a helper returned
    box_sizer_calls: dict[str, ast.Call] = {}
    for node in nodes:
        target = _single_target(node)
        if target is None or not isinstance(target[1], ast.Call):
            continue
        name, call = target[0], target[1]
        cls = _wx_class(call.func)
        if cls == "StaticBoxSizer":
            allowed = {f"{name}.GetStaticBox()"}
            if call.args and _box_sizer_parent(call) is None:
                allowed.add(ast.unparse(call.args[0]))
            box_sizers[name] = allowed
            box_sizer_calls[name] = call
            sizers.add(name)
        elif _is_sizer_class(cls):
            sizers.add(name)
        elif _is_window_call(call):
            windows.setdefault(name, []).append((call.lineno, call))
        elif _wx_class(call.func) is None:
            made.setdefault(name, []).append((call.lineno, call))
    if not box_sizers:
        return []
    # Names bound to a box: ``box = sizer.GetStaticBox()``.
    for node in nodes:
        target = _single_target(node)
        if target is None:
            continue
        text = ast.unparse(target[1])
        for allowed in box_sizers.values():
            if text in allowed:
                allowed.add(target[0])
    if found is not None:
        found.update(box_sizers)
    # Which sizer each sizer was added to.
    adds: list[tuple[int, str, ast.expr]] = []
    for node in nodes:
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"Add", "Insert", "Prepend"}
            and ast.unparse(node.func.value) in sizers
        ):
            index = 1 if node.func.attr == "Insert" else 0
            if len(node.args) > index:
                adds.append((node.lineno, ast.unparse(node.func.value), node.args[index]))
    adds.sort(key=lambda entry: entry[0])
    container: dict[str, str] = {}
    for _line, holder, item in adds:
        if ast.unparse(item) in sizers:
            container.setdefault(ast.unparse(item), holder)

    def enclosing_box(sizer: str) -> str | None:
        seen: set[str] = set()
        current: str | None = sizer
        while current is not None and current not in seen:
            if current in box_sizers:
                return current
            seen.add(current)
            current = container.get(current)
        return None

    findings: list[Finding] = []
    counts: dict[str, int] = {}

    def check(box: str, call: ast.Call, label: str, line: int) -> None:
        parent = _parent_arg(call)
        if parent is None or ast.unparse(parent) in box_sizers[box]:
            return
        if isinstance(parent, ast.Call) and ast.unparse(parent) in box_sizers[box]:
            return
        base = f"{rel}::{qualname}::{box}::{label}"
        counts[base] = counts.get(base, 0) + 1
        key = base if counts[base] == 1 else f"{base}#{counts[base]}"
        findings.append(
            Finding(
                rel,
                line,
                key,
                f"{label} is in static box sizer {box} but is a child of "
                f"{ast.unparse(parent)}, not {box}.GetStaticBox()",
            )
        )

    def check_made(box: str, call: ast.Call, label: str) -> None:
        """A helper's control: wrong when it was handed the box's own window."""
        outer = _box_sizer_parent(box_sizer_calls[box]) if box in box_sizer_calls else None
        if outer is None:
            return
        for arg in (*call.args, *(keyword.value for keyword in call.keywords)):
            if ast.unparse(arg) == ast.unparse(outer):
                fake = ast.Call(func=call.func, args=[arg], keywords=[])
                check(box, fake, label, call.lineno)
                return

    for add_line, holder, item in adds:
        box = enclosing_box(holder)
        if box is None:
            continue
        if isinstance(item, ast.Call) and _is_window_call(item):
            check(box, item, f"wx.{_wx_class(item.func)}", item.lineno)
            continue
        if isinstance(item, ast.Call) and _wx_class(item.func) is None:
            check_made(box, item, f"{ast.unparse(item.func)}()")
            continue
        text = ast.unparse(item)
        if text in sizers:
            # A nested static box sizer's own box belongs in the outer box.
            if text in box_sizer_calls and text != box:
                inner = box_sizer_calls[text]
                inner_parent = _box_sizer_parent(inner)
                if inner_parent is not None:
                    fake = ast.Call(func=inner.func, args=[inner_parent], keywords=[])
                    check(box, fake, f"{text} (its box)", inner.lineno)
            continue
        earlier = [entry for entry in windows.get(text, []) if entry[0] <= add_line]
        if earlier:
            check(box, earlier[-1][1], text, earlier[-1][0])
            continue
        returned = [entry for entry in made.get(text, []) if entry[0] <= add_line]
        if returned:
            check_made(box, returned[-1][1], text)
    return findings


def _handed_on(
    nodes: list[ast.AST],
    boxes: dict[str, set[str]],
    owner: str,
    functions: dict[str, ast.FunctionDef | ast.AsyncFunctionDef],
) -> Iterable[tuple[str, dict[str, set[str]]]]:
    """Each same-module helper called with a static box sizer, and as what."""
    for node in nodes:
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name):
            name, bound = func.id, False
        elif isinstance(func, ast.Attribute) and ast.unparse(func.value) in {"self", "cls"}:
            name, bound = f"{owner}{func.attr}", True
        else:
            continue
        helper = functions.get(name)
        if helper is None:
            continue
        params = [arg.arg for arg in (*helper.args.posonlyargs, *helper.args.args)]
        static = any(ast.unparse(item) == "staticmethod" for item in helper.decorator_list)
        if bound and not static:
            params = params[1:]
        given = {param: ast.unparse(arg) for param, arg in zip(params, node.args, strict=False)}
        given.update({k.arg: ast.unparse(k.value) for k in node.keywords if k.arg})
        handed: dict[str, set[str]] = {}
        for param, text in given.items():
            if text in boxes:
                handed[param] = {f"{param}.GetStaticBox()"} | {
                    other for other, value in given.items() if value in boxes[text]
                }
        if handed:
            yield name, handed


def scan_source(source: str, rel: str) -> list[Finding]:
    if "StaticBoxSizer" not in source:
        return []  # nothing here can be in a static box sizer
    tree = ast.parse(source)
    scopes = list(_scopes(tree))
    functions = {
        name: scope
        for name, scope in scopes
        if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    findings: set[Finding] = set()
    visited: set[tuple[str, str]] = set()
    queue: list[tuple[str, ast.AST, dict[str, set[str]]]] = [(n, scope, {}) for n, scope in scopes]
    while queue:
        qualname, scope, handed = queue.pop()
        visit = (qualname, repr(sorted((k, sorted(v)) for k, v in handed.items())))
        if visit in visited:
            continue
        visited.add(visit)
        nodes = _own_nodes(scope)
        boxes: dict[str, set[str]] = {}
        findings.update(_scan_scope(rel, qualname, nodes, handed, boxes))
        owner = qualname.rpartition(".")[0]
        for name, passed in _handed_on(nodes, boxes, f"{owner}." if owner else "", functions):
            queue.append((name, functions[name], passed))
    return sorted(findings)


def audit(globs: Sequence[str] = FAMILY) -> list[Finding]:
    findings: list[Finding] = []
    for path in module_paths(globs):
        rel = path.relative_to(REPO_ROOT).as_posix()
        findings.extend(scan_source(path.read_text(encoding="utf-8"), rel))
    return sorted(findings)


def load_baseline() -> set[str]:
    if not BASELINE_PATH.exists():
        return set()
    data = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    return set(data.get("grandfathered", []))


def write_baseline(findings: Sequence[Finding]) -> None:
    keys = sorted({f.key for f in findings if not f.path.startswith(STRICT)})
    payload = {
        "_comment": (
            "GATE-BOXPARENT (quill/tools/static_box_parent_audit.py): controls in a "
            "wx.StaticBoxSizer created as children of the window rather than of the "
            "box. This list may only shrink; Quill Cast may have none."
        ),
        "grandfathered": keys,
    }
    BASELINE_PATH.parent.mkdir(parents=True, exist_ok=True)
    BASELINE_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")


def problems(findings: Sequence[Finding], baseline: set[str]) -> list[str]:
    """What fails the gate: a new site, a Cast site, or a stale baseline row."""
    out: list[str] = []
    keys = {f.key for f in findings}
    for finding in findings:
        if finding.path.startswith(STRICT):
            out.append(f"{finding.path}:{finding.line}: {finding.problem}")
        elif finding.key not in baseline:
            out.append(f"{finding.path}:{finding.line}: new: {finding.problem}")
    for key in sorted(baseline - keys):
        out.append(f"fixed, remove from the baseline: {key}")
    return out


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="re-snapshot the baseline")
    args = parser.parse_args(argv)
    findings = audit()
    if args.write:
        write_baseline(findings)
        print(f"Wrote {BASELINE_PATH.relative_to(REPO_ROOT).as_posix()}.")
        return 0
    failed = problems(findings, load_baseline())
    for line in failed:
        print(line)
    print(f"{len(findings)} grandfathered or failing site(s); {len(failed)} problem(s).")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
