"""No mixin's "the host provides this" stub may shadow the host's real method.

QUILL Player listed ``NoteCuesMixin`` ahead of ``AppShellFrame``, and the mixin
declared ``def _announce(...): raise NotImplementedError  # host provides``. A
method in an earlier base wins the MRO, so the stub *was* the Player's
``_announce`` and every announcement the Player made -- Rewind first, found by
the owner on 2026-12-23 -- raised instead of speaking. Tests never saw it,
because nearly every test replaces ``app._announce`` on the instance.

This walks every app window class and resolves each attribute the way Python
does. A method whose whole body is ``raise NotImplementedError`` is allowed on
a class only when nothing later in the MRO has a real one to hide -- that is,
when it really is abstract. Declare what a host provides as an annotation
(``_announce: Callable[..., None]``), which leaves no attribute at runtime.
"""

from __future__ import annotations

import ast
import importlib
import inspect
import textwrap
from typing import Any

import pytest

pytest.importorskip("wx")

#: Every module that defines one of the family's top-level windows: each app
#: built on AppShellFrame, QUILL Lite's DocumentFrame, Scan, Beacon, and QUILL's
#: MainFrame. A new app window belongs here.
_WINDOW_MODULES = (
    "quill.apps.capture",
    "quill.apps.converter",
    "quill.apps.inkwell",
    "quill.apps.player",
    "quill.apps.podcasts",
    "quill.apps.quillgithub",
    "quill.apps.quillpress",
    "quill.apps.quillville",
    "quill.apps.radio",
    "quill.apps.studio",
    "quill.apps.transcribe",
    "quill.apps.weather",
    "quill.apps.lite_window",
    "quill.apps.scan",
    "quill.apps.beacon.app",
    "quill.ui.main_frame",
)


def _is_raising_stub(function: Any) -> bool:
    function = inspect.unwrap(function)
    code = getattr(function, "__code__", None)
    if code is None or "NotImplementedError" not in code.co_names:
        return False  # the cheap test first: reading source for every method is slow
    try:
        source = textwrap.dedent(inspect.getsource(function))
        node = ast.parse(source).body[0]
    except (OSError, TypeError, SyntaxError, IndexError):
        return False
    if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
        return False
    body = [
        statement
        for statement in node.body
        if not (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant))
    ]
    return (
        len(body) == 1
        and isinstance(body[0], ast.Raise)
        and "NotImplementedError" in ast.unparse(body[0])
    )


def _function(value: Any) -> Any:
    return value.__func__ if isinstance(value, staticmethod | classmethod) else value


def _window_classes() -> list[type]:
    classes: list[type] = []
    for name in _WINDOW_MODULES:
        module = importlib.import_module(name)
        for value in vars(module).values():
            if (
                inspect.isclass(value)
                and value.__module__ == module.__name__
                and len(value.__mro__) > 3  # composed of mixins: where shadowing lives
            ):
                classes.append(value)
    return classes


def shadowing(classes: list[type]) -> list[str]:
    found: list[str] = []
    for cls in classes:
        for name in dir(cls):
            owner = next((k for k in cls.__mro__ if name in vars(k)), None)
            if owner is None:
                continue
            resolved = _function(vars(owner)[name])
            if not inspect.isfunction(resolved) or not _is_raising_stub(resolved):
                continue
            later = cls.__mro__[cls.__mro__.index(owner) + 1 :]
            hidden = [
                k.__qualname__
                for k in later
                if name in vars(k)
                and inspect.isfunction(_function(vars(k)[name]))
                and not _is_raising_stub(_function(vars(k)[name]))
            ]
            if hidden:
                found.append(
                    f"{cls.__module__}.{cls.__qualname__}.{name}: the raising stub on "
                    f"{owner.__qualname__} hides {', '.join(hidden)}"
                )
    return found


@pytest.mark.timeout(300)  # imports every app window, QUILL's MainFrame included
def test_no_app_window_resolves_a_method_to_a_raising_host_stub() -> None:
    assert shadowing(_window_classes()) == []


def test_the_check_catches_the_player_bug_it_was_written_for() -> None:
    class _Host:
        def _announce(self, message: str) -> None:
            self.said = message

    class _Mixin:
        def _announce(self, message: str) -> None:  # host provides
            raise NotImplementedError

    class _Window(_Mixin, _Host):
        pass

    class _Deeper(_Window):
        pass

    assert shadowing([_Deeper]) != []


def test_the_player_announces_through_the_app_shell() -> None:
    from quill.apps.player import QuillMediaPlayerFrame
    from quill.ui.app_shell import AppShellFrame

    assert QuillMediaPlayerFrame._announce is AppShellFrame._announce
