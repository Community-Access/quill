"""Editor shortcuts are owned by the keymap, not hard-wired (#4716 R6, R7)."""

from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace

from quill.ui.main_frame import MainFrame

_SOURCE = Path(MainFrame.__init__.__code__.co_filename)


class _Event:
    """Ctrl+Shift+O as the editor's key-down handler sees it."""

    def __init__(self) -> None:
        self.skipped = False

    def ControlDown(self) -> bool:  # noqa: N802 - wx name
        return True

    def ShiftDown(self) -> bool:  # noqa: N802
        return True

    def AltDown(self) -> bool:  # noqa: N802
        return False

    def GetKeyCode(self) -> int:  # noqa: N802
        return ord("O")

    def Skip(self) -> None:  # noqa: N802
        self.skipped = True


def _host(bindings: dict[str, str]) -> SimpleNamespace:
    ran: list[str] = []
    commands = SimpleNamespace(
        list=lambda: [SimpleNamespace(id=i, keybinding=b) for i, b in bindings.items()],
        run=ran.append,
    )
    host = SimpleNamespace(
        _wx=SimpleNamespace(WXK_INSERT=-1, WXK_F8=None),
        commands=commands,
        ran=ran,
        outline_opened=0,
        _compare_session=None,
        cue_deletion_key=lambda _e: None,
        _dictation_handle_key_down=lambda _e: False,
    )
    host._run_chord_through_registry = lambda chord: MainFrame._run_chord_through_registry(
        host, chord
    )
    host.open_outline_navigator = lambda: setattr(host, "outline_opened", 1)
    return host


def test_ctrl_shift_o_runs_whatever_the_keymap_binds(monkeypatch) -> None:
    host = _host({"navigate.outline_navigator": "Ctrl+Shift+O"})
    MainFrame._on_editor_key_down(host, _Event())
    assert host.ran == ["navigate.outline_navigator"]
    assert host.outline_opened == 0  # no direct call around the registry


def test_ctrl_shift_o_does_nothing_when_the_user_unbound_it() -> None:
    host = _host({"navigate.outline_navigator": "Ctrl+Alt+L"})
    event = _Event()
    try:
        MainFrame._on_editor_key_down(host, event)
    except AttributeError:
        pass  # the rest of the handler needs a real frame; the bypass is what matters
    assert host.ran == []
    assert host.outline_opened == 0


def test_no_menu_label_is_handed_a_literal_accelerator() -> None:
    """``_menu_label`` appends the resolved chord; a literal ``\\t`` shows it twice."""
    tree = ast.parse(_SOURCE.read_text(encoding="utf-8"))
    offenders = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "_menu_label"
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
            and "\t" in node.args[0].value
        ):
            offenders.append((node.lineno, node.args[0].value))
    assert offenders == []
