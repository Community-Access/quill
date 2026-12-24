"""The label engine behind GATE-14: which mnemonics a scope plants, statically.

Split out of ``check_access_keys`` (which owns the scoping rules, the
collision report and the reasons) on 2026-12-23, when the engine learnt to
follow labels through loop tables and same-file helpers and the gate would
otherwise have crossed its GATE-11 line budget. Nothing here imports wx: it
reads source with ``ast`` and nothing else.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

#: Constructions whose label plants a live mnemonic in the window.
_LABELED_CONTROLS = frozenset({"Button", "ToggleButton", "CheckBox", "RadioButton", "StaticText"})


def mnemonic_of(label: str) -> str:
    """The Alt letter *label* claims, or "" (``&&`` escapes a literal &)."""
    index = label.find("&")
    while label[index : index + 2] == "&&":
        index = label.find("&", index + 2)
    if index == -1 or index + 1 >= len(label):
        return ""
    char = label[index + 1]
    return char.upper() if char.isalnum() else ""


def _string_within(node: ast.AST) -> str | None:
    """The string literal *node* is, or the one a translation call wraps.

    Labels are written three ways in this tree and all three plant the same
    mnemonic in the same window::

        wx.Button(self, label="&Save")
        wx.Button(self, label=_("&Save"))
        wx.Button(self, label=str(_("&Save")))

    Only the first used to count. That is not a small gap: the modules that
    translate their labels are whole windows, and the gate reported them as
    clean because it could not read a single control in them. The Chapter
    Workbench had five duplicated letters and passed.

    Recursing through the call's arguments handles ``_``, ``str(_(...))``,
    ``lazy_gettext`` and anything else shaped like a wrapper, without the gate
    needing to know their names.
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Call):
        for argument in node.args:
            found = _string_within(argument)
            if found is not None:
                return found
    return None


def _label_of(node: ast.Call) -> str | None:
    for keyword in node.keywords:
        if keyword.arg == "label":
            return _string_within(keyword.value)
    # wx.Button(parent, id, "label") / wx.StaticText(parent, id, "label")
    if len(node.args) >= 3:
        return _string_within(node.args[2])
    return None


#: A helper that hands one of its arguments to a control as its label:
#: ``(positional index, keyword name)``. The index counts the arguments the
#: *caller* writes, so ``self`` / ``cls`` is already left out.
_Helper = tuple[int, str]

#: Learnt helpers, keyed ``(owning class, name)``; a module-level (or nested)
#: function is owned by ``""``. Keyed by owner because one module routinely
#: has several ``_row`` methods with different signatures -- Beacon's dialogs
#: have six -- and a name-only table would read the wrong argument.
_Helpers = dict[tuple[str, str], _Helper]

#: The owner under which ``_remember`` files a name every class agrees on, or
#: ``_AMBIGUOUS`` when two classes disagree (no class name contains a space).
_ANY_CLASS = "any class"
_AMBIGUOUS: _Helper = (-1, "")


def _remember(helpers: _Helpers, owner: str, name: str, helper: _Helper) -> None:
    helpers[(owner, name)] = helper
    if owner:
        agreed = {h for (cls, n), h in helpers.items() if n == name and cls and cls != _ANY_CLASS}
        helpers[(_ANY_CLASS, name)] = next(iter(agreed)) if len(agreed) == 1 else _AMBIGUOUS


#: Label-first builders imported from elsewhere, which no scanned file defines
#: for the scan to learn from. A helper the scanned file defines is learnt
#: (``_learn_helpers``) and wins over its entry here.
_IMPORTED_HELPERS: dict[str, _Helper] = {
    "label": (0, "label"),
    "labelled": (0, "label"),
    "_add": (0, "label"),
    "_add_field": (0, "label"),
    "_add_detail_field": (0, "label"),
    "_button": (1, "label"),
}

#: Positional index meaning "keyword-only: match by name, never by position".
_KEYWORD_ONLY = 10_000

#: Each loop variable that carries a label, mapped to every ``(line, label)``
#: the loop can bind it to.
_Bindings = dict[str, list[tuple[int, str]]]

_Tables = dict[str, ast.Tuple | ast.List]


@dataclass(frozen=True)
class _Context:
    helpers: _Helpers
    tables: _Tables
    #: The class whose ``self.<helper>(...)`` calls are being read.
    owner: str


def _call_name(node: ast.Call) -> str:
    func = node.func
    name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
    return name if isinstance(name, str) else ""


def _helper_for(node: ast.Call, helpers: _Helpers, owner: str) -> _Helper | None:
    name = _call_name(node)
    func = node.func
    if (
        isinstance(func, ast.Attribute)
        and isinstance(func.value, ast.Name)
        and func.value.id in {"self", "cls"}
    ):
        own = helpers.get((owner, name))
        if own is not None:
            return own
        # A mixin calling a helper another class in the module defines:
        # trusted only when every definition of that name agrees.
        elsewhere = helpers.get((_ANY_CLASS, name))
        if elsewhere is not None and elsewhere != _AMBIGUOUS:
            return elsewhere
    elif isinstance(func, ast.Name):
        local = helpers.get(("", name))
        if local is not None:
            return local
    return _IMPORTED_HELPERS.get(name)


def _label_expr(node: ast.Call, helpers: _Helpers, owner: str) -> ast.expr | None:
    """The expression *node* hands a control as its label, or None."""
    if _call_name(node) in _LABELED_CONTROLS:
        for keyword in node.keywords:
            if keyword.arg == "label":
                return keyword.value
        return node.args[2] if len(node.args) >= 3 else None
    helper = _helper_for(node, helpers, owner)
    if helper is None:
        return None
    index, keyword_name = helper
    for keyword in node.keywords:
        if keyword.arg == keyword_name:
            return keyword.value
    return node.args[index] if len(node.args) > index else None


def _resolve(expr: ast.AST, bindings: _Bindings) -> list[tuple[int, str]]:
    """Every ``(line, label)`` *expr* can be: a literal, a wrapped literal, or
    a loop variable bound from a literal table (wrapped or not)."""
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return [(expr.lineno, expr.value)]
    if isinstance(expr, ast.Name):
        return list(bindings.get(expr.id, ()))
    if isinstance(expr, ast.Call):
        for argument in expr.args:
            found = _resolve(argument, bindings)
            if found:
                return found
    return []


def _names_within(expr: ast.AST) -> set[str]:
    """Names *expr* passes through unchanged, bare or inside a wrapper call."""
    if isinstance(expr, ast.Name):
        return {expr.id}
    if isinstance(expr, ast.Call):
        names: set[str] = set()
        for argument in expr.args:
            names |= _names_within(argument)
        return names
    return set()


def _table_of(iterable: ast.expr, tables: _Tables) -> ast.Tuple | ast.List | None:
    if isinstance(iterable, (ast.Tuple, ast.List)):
        return iterable
    if isinstance(iterable, ast.Name):
        return tables.get(iterable.id)
    if (
        isinstance(iterable, ast.Attribute)
        and isinstance(iterable.value, ast.Name)
        and iterable.value.id in {"self", "cls"}
    ):
        return tables.get(iterable.attr)
    if (
        isinstance(iterable, ast.Call)
        and _call_name(iterable) in {"tuple", "list", "sorted", "reversed", "iter"}
        and iterable.args
    ):
        return _table_of(iterable.args[0], tables)
    return None


def _destructure(target: ast.expr, element: ast.expr, out: _Bindings) -> None:
    if isinstance(target, ast.Name):
        found = _resolve(element, {})
        if found:
            out.setdefault(target.id, []).extend(found)
        return
    if (
        isinstance(target, (ast.Tuple, ast.List))
        and isinstance(element, (ast.Tuple, ast.List))
        and len(target.elts) == len(element.elts)
        and not any(isinstance(e, ast.Starred) for e in (*target.elts, *element.elts))
    ):
        for sub_target, sub_element in zip(target.elts, element.elts, strict=True):
            _destructure(sub_target, sub_element, out)


def _bind_loop(target: ast.expr, iterable: ast.expr, tables: _Tables) -> _Bindings:
    """The label bindings ``for target in iterable`` makes from a literal table."""
    if (
        isinstance(iterable, ast.Call)
        and _call_name(iterable) == "enumerate"
        and iterable.args
        and isinstance(target, (ast.Tuple, ast.List))
        and len(target.elts) == 2
    ):
        target, iterable = target.elts[1], iterable.args[0]
    table = _table_of(iterable, tables)
    out: _Bindings = {}
    if table is not None:
        for element in table.elts:
            _destructure(target, element, out)
    return out


def _collect(
    node: ast.AST, bindings: _Bindings, ctx: _Context, out: list[tuple[int, str, str]]
) -> None:
    if isinstance(node, ast.ClassDef) and node.name != ctx.owner:
        ctx = _Context(ctx.helpers, ctx.tables, node.name)
    if isinstance(node, (ast.For, ast.AsyncFor)):
        _collect(node.iter, bindings, ctx, out)
        inner = {**bindings, **_bind_loop(node.target, node.iter, ctx.tables)}
        for child in node.body:
            _collect(child, inner, ctx, out)
        for child in node.orelse:
            _collect(child, bindings, ctx, out)
        return
    if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
        inner = bindings
        for generator in node.generators:
            _collect(generator.iter, inner, ctx, out)
            inner = {**inner, **_bind_loop(generator.target, generator.iter, ctx.tables)}
        parts = [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
        for part in parts:
            _collect(part, inner, ctx, out)
        return
    if isinstance(node, ast.Call):
        expr = _label_expr(node, ctx.helpers, ctx.owner)
        if expr is not None:
            for line, label in _resolve(expr, bindings):
                letter = mnemonic_of(label)
                if letter:
                    out.append((line, label, letter))
    for sub_node in ast.iter_child_nodes(node):
        _collect(sub_node, bindings, ctx, out)


@dataclass
class _Function:
    #: ``""`` for a module-level or nested function, else its class.
    key_owner: str
    #: The class its ``self.`` calls are read against.
    lookup_owner: str
    name: str
    positional: list[str]
    keyword_only: list[str]
    #: The calls in its own body (a nested function keeps its own).
    calls: list[ast.Call]


@dataclass
class _FileIndex:
    functions: list[_Function]
    tables: _Tables


def _index(tree: ast.Module) -> _FileIndex:
    """One pass over *tree*: its functions with their calls, and its tables.

    Every scope is walked again later, so this pass is the scan's whole extra
    cost; doing it once (rather than a walk per question asked) is what keeps
    the gate inside the test timeout on a tree of two thousand modules.
    """
    functions: list[_Function] = []
    assigned: dict[str, list[ast.expr]] = {}
    stack: list[tuple[ast.AST, str, list[ast.Call] | None]] = [(tree, "", None)]
    while stack:
        node, cls, calls = stack.pop()
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                stack.append((child, child.name, calls))
                continue
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                positional = [a.arg for a in (*child.args.posonlyargs, *child.args.args)]
                if positional and positional[0] in {"self", "cls"}:
                    positional = positional[1:]
                own: list[ast.Call] = []
                functions.append(
                    _Function(
                        cls if isinstance(node, ast.ClassDef) else "",
                        cls,
                        child.name,
                        positional,
                        [a.arg for a in child.args.kwonlyargs],
                        own,
                    )
                )
                stack.append((child, cls, own))
                continue
            if isinstance(child, ast.Call):
                if calls is not None:
                    calls.append(child)
            elif isinstance(child, ast.Assign) and len(child.targets) == 1:
                _note_assignment(assigned, child.targets[0], child.value)
            elif isinstance(child, ast.AnnAssign) and child.value is not None:
                _note_assignment(assigned, child.target, child.value)
            stack.append((child, cls, calls))
    tables: _Tables = {}
    for key, values in assigned.items():
        if len(values) == 1 and isinstance(values[0], (ast.Tuple, ast.List)):
            tables[key] = values[0]
    return _FileIndex(functions, tables)


def _note_assignment(
    assigned: dict[str, list[ast.expr]], target: ast.expr, value: ast.expr
) -> None:
    """Record ``name = value`` / ``self.name = value``; a table is a name
    assigned exactly once, to a literal tuple or list."""
    if isinstance(target, ast.Name):
        assigned.setdefault(target.id, []).append(value)
    elif isinstance(target, ast.Attribute):
        assigned.setdefault(target.attr, []).append(value)


def _learn_helpers(functions: list[_Function]) -> _Helpers:
    """Helpers that pass one of their parameters on as a control's label.

    ``def _button(self, label, handler): wx.Button(self, label=label)`` makes
    ``self._button("&Save", ...)`` a labelled construction. Learnt to a fixed
    point, so a helper that hands its label to another helper counts too.
    """
    helpers: _Helpers = {}
    candidates = [f for f in functions if f.positional or f.keyword_only]
    for _ in range(4):
        changed = False
        for function in candidates:
            passed: set[str] = set()
            for call in function.calls:
                expr = _label_expr(call, helpers, function.lookup_owner)
                if expr is not None:
                    passed |= _names_within(expr)
            if not passed:
                continue
            helper: _Helper | None = next(
                ((i, name) for i, name in enumerate(function.positional) if name in passed),
                None,
            )
            if helper is None:
                helper = next(
                    ((_KEYWORD_ONLY, name) for name in function.keyword_only if name in passed),
                    None,
                )
            if helper is not None and helpers.get((function.key_owner, function.name)) != helper:
                _remember(helpers, function.key_owner, function.name, helper)
                changed = True
        if not changed:
            break
    return helpers


def _labeled_constructions(
    scope: ast.AST,
    helpers: _Helpers | None = None,
    tables: _Tables | None = None,
    owner: str = "",
) -> list[tuple[int, str, str]]:
    """``(line, label, letter)`` for every mnemonic-bearing control in *scope*."""
    out: list[tuple[int, str, str]] = []
    ctx = _Context({} if helpers is None else helpers, {} if tables is None else tables, owner)
    _collect(scope, {}, ctx, out)
    return out
