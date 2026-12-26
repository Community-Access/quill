"""Every email the family opens goes through the one mail handoff.

A ``mailto:`` address is a request, not a delivery: Windows reports success
when its mail handler points at a program that is gone, and nothing opens
(qv2.md, Send Mail). :mod:`quill.ui.mail_handoff` puts the address, the
subject and the message on the clipboard before it asks, and says one
sentence covering both. A door that opens a ``mailto:`` by itself skips all
of that, so this gate fails on any such open anywhere in ``quill/``.

What counts as opening a ``mailto:``: a call to a browser or shell opener
(``webbrowser.open``, ``wx.LaunchDefaultBrowser``, ``os.startfile``, the
family's ``open_external_url`` / ``open_with_notice`` / ``open_in_browser``
...) whose address is a ``mailto:`` literal or f-string, the result of a
function with ``mailto`` in its name, a name assigned from either in the same
function, or a name the enclosing ``if`` tests with ``.startswith("mailto:")``.
Generic openers that may be handed any address from data (a site's link) are
not mail doors and are not flagged.
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / "quill"

#: The handoff itself is the one place allowed to open a mailto: address.
ALLOWED = {"quill/ui/mail_handoff.py"}

_OPENERS = frozenset({
    "open",
    "open_new",
    "open_new_tab",
    "LaunchDefaultBrowser",
    "startfile",
    "open_external_url",
    "open_with_notice",
    "open_in_browser",
    "open_checked",
    "open_destination",
    "ShellExecute",
    "ShellExecuteW",
})


def _is_opener(call: ast.Call) -> bool:
    func = call.func
    if isinstance(func, ast.Attribute):
        if func.attr == "open":
            return isinstance(func.value, ast.Name) and func.value.id == "webbrowser"
        return func.attr in _OPENERS
    if isinstance(func, ast.Name):
        return func.id in _OPENERS - {"open"}
    return False


def _mailto_literal(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and (node.value.lower().startswith("mailto:"))
    )


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


def _mailto_valued(node: ast.AST, names: set[str]) -> bool:
    """Whether *node* evaluates to a mailto: address, as far as the source says."""
    if _mailto_literal(node):
        return True
    if isinstance(node, ast.JoinedStr):
        return bool(node.values) and _mailto_literal(node.values[0])
    if isinstance(node, ast.Call):
        if "mailto" in _call_name(node).lower():
            return True
        return False
    if isinstance(node, ast.Name):
        return node.id in names
    if isinstance(node, ast.IfExp):
        return _mailto_valued(node.body, names) or _mailto_valued(node.orelse, names)
    if isinstance(node, ast.BinOp):
        return _mailto_valued(node.left, names)
    return False


def _startswith_mailto_names(test: ast.AST) -> set[str]:
    """Names an ``if`` test checks with ``.startswith("mailto:")``."""
    found: set[str] = set()
    for node in ast.walk(test):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "startswith"
            and any(_mailto_literal(arg) for arg in node.args)
        ):
            base = node.func.value
            if isinstance(base, ast.Name):
                found.add(base.id)
            elif isinstance(base, ast.Attribute):
                found.add(base.attr)
    return found


def _arg_names(node: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} | {
        n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)
    }


def _scan_function(func: ast.AST) -> list[int]:
    names: set[str] = set()
    for node in ast.walk(func):
        if isinstance(node, ast.Assign) and _mailto_valued(node.value, names):
            for target in node.targets:
                for leaf in ast.walk(target):
                    if isinstance(leaf, ast.Name):
                        names.add(leaf.id)
    hits: list[int] = []

    def visit(node: ast.AST, guarded: set[str]) -> None:
        if isinstance(node, ast.If):
            inner = guarded | _startswith_mailto_names(node.test)
            visit(node.test, guarded)  # ``if webbrowser.open(...):`` opens in the test
            for child in node.body:
                visit(child, inner)
            for child in node.orelse:
                visit(child, guarded)
            return
        if isinstance(node, ast.Call) and _is_opener(node) and node.args:
            address = node.args[0]
            if _mailto_valued(address, names) or (_arg_names(address) & guarded):
                hits.append(node.lineno)
        for child in ast.iter_child_nodes(node):
            visit(child, guarded)

    for child in ast.iter_child_nodes(func):
        visit(child, set())
    return hits


def raw_mailto_opens(source: str) -> list[int]:
    """Line numbers in *source* where a mailto: address is opened directly."""
    tree = ast.parse(source)
    hits: set[int] = set()
    scopes = [tree] + [
        n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    for scope in scopes:
        hits.update(_scan_function(scope))
    return sorted(hits)


def test_no_mail_door_opens_a_mailto_address_by_itself():
    found: list[str] = []
    for path in sorted(ROOT.rglob("*.py")):
        rel = path.relative_to(ROOT.parent).as_posix()
        if rel in ALLOWED:
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "mailto" not in source.lower():
            continue
        found.extend(f"{rel}:{line}" for line in raw_mailto_opens(source))
    assert not found, (
        "These open a mailto: address without the family's mail handoff; use "
        "quill.ui.mail_handoff.send_mail (quill.core.mail_drafts builds the draft): "
        + ", ".join(found)
    )


# --------------------------------------------------------------------------- #
# The detector itself: every shape a raw open has taken in this tree
# --------------------------------------------------------------------------- #


def test_detects_an_fstring_address():
    src = 'import webbrowser\ndef f(a):\n    webbrowser.open(f"mailto:{a}?subject=x")\n'
    assert raw_mailto_opens(src) == [3]


def test_detects_an_open_inside_an_if_test():
    src = (
        "import webbrowser\n"
        "def f(self, target):\n"
        '    if webbrowser.open(f"mailto:{target}"):\n'
        "        pass\n"
        '    if target.startswith("mailto:"):\n'
        "        if not webbrowser.open(target):\n"
        "            pass\n"
        "    link = help_report_mailto(target)\n"
        "    if not webbrowser.open(link):\n"
        "        pass\n"
    )
    assert raw_mailto_opens(src) == [3, 6, 9]


def test_detects_a_literal_through_wx():
    src = 'import wx\ndef f():\n    wx.LaunchDefaultBrowser("mailto:someone@example.org")\n'
    assert raw_mailto_opens(src) == [3]


def test_detects_a_builder_result_kept_in_a_name():
    src = (
        "import webbrowser\n"
        "def f(frag):\n"
        "    url, short = build_mailto_within_limit(frag)\n"
        "    webbrowser.open(url)\n"
    )
    assert raw_mailto_opens(src) == [4]


def test_detects_a_row_tested_for_mailto():
    src = (
        "def f(self, target):\n"
        '    if target.startswith("mailto:"):\n'
        "        self.commands.host.open_in_browser(target)\n"
    )
    assert raw_mailto_opens(src) == [3]


def test_detects_a_conditional_address():
    src = (
        "import webbrowser\n"
        "def f(v):\n"
        '    address = v if v.startswith("mailto:") else f"mailto:{v}"\n'
        "    webbrowser.open(address)\n"
    )
    assert raw_mailto_opens(src) == [4]


def test_a_web_page_and_a_generic_opener_are_not_mail_doors():
    src = (
        "import webbrowser\n"
        "def f(url, page):\n"
        '    webbrowser.open("https://quillforall.org/")\n'
        "    webbrowser.open(url)\n"
        '    if page.startswith("mailto:"):\n'
        "        send_mail(host, draft_from_mailto(page))\n"
    )
    assert raw_mailto_opens(src) == []
