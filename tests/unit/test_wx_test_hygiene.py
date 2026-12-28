"""Gate: one ``wx.App`` per process; ``wx.CallAfter`` and the help provider changed one way.

Three crash and flake sources, all process-wide; the first two were found by
the 2026-10 P3 review, the third by PR CI on 2026-12-28:

* **Test files building their own ``wx.App``** (230 of them, until 2026-10-17).
  wx supports one App per process; files that made and destroyed their own
  left the next file in the same xdist worker holding an App whose C++ half
  was gone, decided by which files happened to share a worker. Use the
  ``wx_session_app`` fixture or ``tests.wx_session.shared_wx_app()``.
* **Test files replacing ``wx.CallAfter`` by hand** (33 files). The attribute
  is the wx module's, so the replacement is global; written as
  ``monkeypatch.setattr(some_module.wx, "CallAfter", ...)`` it does not look
  global. Use the ``wx_call_after`` fixture or
  ``tests.wx_session.patch_call_after(monkeypatch, ...)``, which is always
  test-scoped and records every call.
* **Test files calling ``wx.HelpProvider.Set`` by hand.** ``Set`` hands
  ownership of the provider it replaces back to Python, so ``Set()`` of the
  provider already installed leaves wx pointing at an object Python then
  frees: a worker crash in a later, unrelated test
  (``tests/unit/test_help_provider_hygiene.py`` has the story). Use
  ``tests.wx_session.set_help_provider``.

The scan is an AST walk, not a grep: a ``wx.App()`` inside a string (a
generated probe file, a docstring) is not a call and is not flagged. Only a
call on a name bound to the wx module counts, including
``wx = pytest.importorskip("wx")``.

``ALLOWED`` names the files that may still do it, each with its reason. It may
only shrink.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parents[1]

#: path (relative to tests/, forward slashes) -> why it may build an App or
#: patch CallAfter itself.
ALLOWED: dict[str, str] = {
    "wx_session.py": "the one sanctioned home of both",
    "ui_live/conftest.py": "drives a real, visible app session; never run by unit CI",
    "integration/test_cast_native_storage_budget.py": (
        "integration test against real windows; not run under the overnight "
        "no-real-desktop rule, so left unmigrated rather than changed blind"
    ),
    "unit/ui/test_mac_open_file_app.py": (
        "constructs MacOpenFileApp with wx.App.__init__ patched out, so no second "
        "App is made: what it tests is the subclass's Python"
    ),
    "integration/test_cast_native_transport.py": (
        "integration test that plays through a real native window; same reason"
    ),
}


def _app_subclasses(root: Path) -> frozenset[str]:
    """Names of the classes under ``quill/`` that subclass ``wx.App``.

    Building one is building a second App just as surely as ``wx.App()`` is:
    ``MacOpenFileApp(False)`` in a test made one, its Destroy left none, and
    every later window in that worker failed (CI shard 4, 2026-10-17).
    """
    names: set[str] = set()
    for path in root.rglob("*.py"):
        source = path.read_text(encoding="utf-8", errors="replace")
        if "wx.App)" not in source and "wx.App," not in source:
            continue
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.ClassDef) and any(
                isinstance(base, ast.Attribute) and base.attr == "App" for base in node.bases
            ):
                names.add(node.name)
    return frozenset(names)


APP_SUBCLASSES = _app_subclasses(TESTS.parent / "quill")

#: Only files that mention one of these can offend, so only they are parsed.
_NEEDLES = (
    ".App(",
    "PySimpleApp",
    "CallAfter",
    "HelpProvider.Set",
    *(f"{name}(" for name in APP_SUBCLASSES),
)


def _wx_names(tree: ast.Module) -> set[str]:
    names = {"wx"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.asname or a.name for a in node.names if a.name == "wx")
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            func = node.value.func
            args = node.value.args
            if (
                isinstance(func, ast.Attribute)
                and func.attr == "importorskip"
                and args
                and isinstance(args[0], ast.Constant)
                and args[0].value == "wx"
            ):
                names.update(t.id for t in node.targets if isinstance(t, ast.Name))
    return names


def _is_wx(node: ast.AST, names: set[str]) -> bool:
    if isinstance(node, ast.Name):
        return node.id in names
    return isinstance(node, ast.Attribute) and node.attr == "wx"


def offences(source: str) -> list[str]:
    """Each place *source* builds a wx.App, patches wx.CallAfter or sets the help provider."""
    tree = ast.parse(source)
    names = _wx_names(tree)
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if (
                isinstance(func, ast.Attribute)
                and func.attr in {"App", "PySimpleApp"}
                and isinstance(func.value, ast.Name)
                and func.value.id in names
            ):
                found.append(f"line {node.lineno}: builds its own wx.{func.attr}")
            if (
                isinstance(func, ast.Attribute)
                and func.attr == "Set"
                and isinstance(func.value, ast.Attribute)
                and func.value.attr == "HelpProvider"
            ):
                found.append(f"line {node.lineno}: sets wx.HelpProvider by hand")
            called = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if called in APP_SUBCLASSES:
                found.append(f"line {node.lineno}: builds a second App ({called})")
            if (
                isinstance(func, ast.Attribute)
                and func.attr == "setattr"
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and node.args[1].value == "CallAfter"
                and _is_wx(node.args[0], names)
            ):
                found.append(f"line {node.lineno}: patches wx.CallAfter by hand")
            if (
                isinstance(func, ast.Attribute)
                and func.attr in {"patch", "object"}
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and node.args[0].value == "wx.CallAfter"
            ):
                found.append(f"line {node.lineno}: patches wx.CallAfter by hand")
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Attribute)
                    and target.attr == "CallAfter"
                    and isinstance(target.value, ast.Name)
                    and target.value.id in names
                ):
                    found.append(f"line {node.lineno}: assigns wx.CallAfter")
    return found


# Reading the test tree is I/O, and on a busy machine it took 11 s of the
# suite's 30 s per-test ceiling when there were ~2,300 files; the parse itself
# is a fraction of a second. On 2026-12-25 there were 4,779, and with seven
# sessions running tests on one machine the reads alone took 154 s, so the
# 120 s this had was a failure about the disk, not about any test.
@pytest.mark.timeout(600)
def test_no_test_file_builds_its_own_app_or_patches_call_after() -> None:
    problems: list[str] = []
    for path in sorted(TESTS.rglob("*.py")):
        relative = path.relative_to(TESTS).as_posix()
        if relative in ALLOWED:
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if not any(needle in source for needle in _NEEDLES):
            continue
        problems.extend(f"tests/{relative} {issue}" for issue in offences(source))
    assert not problems, (
        "Use the wx_session_app / wx_call_after fixtures or set_help_provider "
        "(tests/wx_session.py) instead:\n" + "\n".join(problems)
    )


def test_the_allowlist_has_no_stale_rows() -> None:
    """A row for a file that no longer offends (or no longer exists) must go."""
    stale = [
        name
        for name in ALLOWED
        if name != "wx_session.py"
        and (
            not (TESTS / name).exists() or not offences((TESTS / name).read_text(encoding="utf-8"))
        )
    ]
    assert not stale, f"remove from ALLOWED: {stale}"


def test_the_scan_sees_each_shape_and_ignores_strings() -> None:
    assert offences("import wx\napp = wx.App()\n")
    assert offences("import wx as w\napp = w.App(False)\n")
    assert offences('import pytest\nwx = pytest.importorskip("wx")\nwx.App()\n')
    assert offences(
        'import mod\ndef t(monkeypatch):\n    monkeypatch.setattr(mod.wx, "CallAfter", f)\n'
    )
    assert offences('from unittest import mock\nmock.patch("wx.CallAfter")\n')
    assert offences("import wx\nwx.CallAfter = print\n")
    assert offences("import wx\nwx.HelpProvider.Set(wx.SimpleHelpProvider())\n")
    assert offences("import wx\nprevious = wx.HelpProvider.Set(None)\n")
    assert not offences("import wx\nwx.HelpProvider.Get()\n")
    assert not offences('PROBE = "wx.HelpProvider.Set(previous)"\n')
    assert not offences('PROBE = "app = wx.App()"\n')
    assert not offences("fake = object()\nfake.CallAfter = print\n")


def test_the_shared_app_survives_a_test_destroying_it() -> None:
    from tests.wx_session import shared_wx_app

    app = shared_wx_app()
    if type(app).__name__ != "_SessionApp":
        pytest.skip("another test's own App class is the live one in this worker")
    app.Destroy()
    assert shared_wx_app() is app
    assert app.GetAppName() is not None


def test_patch_call_after_is_test_scoped_and_records(monkeypatch) -> None:
    import wx

    from tests.wx_session import patch_call_after

    original = wx.CallAfter
    ran: list[int] = []
    capture = patch_call_after(monkeypatch, None)
    wx.CallAfter(ran.append, 1)
    assert ran == [1]
    assert len(capture) == 1
    monkeypatch.undo()
    assert wx.CallAfter is original


def test_every_app_handed_out_is_kept_alive() -> None:
    """A wx.App's destructor clears wx's global App pointer even when a newer
    App holds it, so an App collected late killed the live one (CI shard 4,
    2026-10-17). shared_wx_app keeps a reference to every App it hands out."""
    from tests import wx_session

    app = wx_session.shared_wx_app()
    assert any(kept is app for kept in wx_session._KEEP)
