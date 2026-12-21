"""A Power Tools menu build resolves one handler per row, not the whole table per row."""

from __future__ import annotations

from typing import Any

from quill.ui.main_frame_power_tools_menu import PowerToolsMenuMixin


class _Menu:
    def __init__(self) -> None:
        self.rows: list[tuple[object, str]] = []

    def Append(self, item_id: object, label: str) -> None:  # noqa: N802 - wx API name
        self.rows.append((item_id, label))

    def AppendSeparator(self) -> None:  # noqa: N802 - wx API name
        return None


class _Frame:
    def __init__(self) -> None:
        self.bound: list[Any] = []

    def Bind(self, _evt: object, handler: Any, id: object) -> None:  # noqa: A002, N802
        self.bound.append((id, handler))


class _Wx:
    EVT_MENU = object()

    @staticmethod
    def NewIdRef() -> object:  # noqa: N802 - wx API name
        return object()


class _Host(PowerToolsMenuMixin):
    def __init__(self) -> None:
        self._wx = _Wx()
        self.frame = _Frame()
        self.table_builds = 0
        self.resolved: list[str] = []
        self.ran: list[str] = []

    def _menu_label(self, label: str, _command_id: str) -> str:
        return label

    def _power_tools_command_table(self) -> list:
        self.table_builds += 1
        return []

    def _resolve_power_tools_handler(self, command_id: str):
        self.resolved.append(command_id)
        return lambda: self.ran.append(command_id)


def test_group_build_resolves_each_row_once_and_never_the_whole_table() -> None:
    host = _Host()
    menu = _Menu()
    host._append_power_tools_group(menu, "edit")

    assert menu.rows, "the edit group should append rows"
    assert host.table_builds == 0
    assert len(host.resolved) == len(menu.rows) == len(set(host.resolved))


def test_each_row_runs_its_own_handler() -> None:
    host = _Host()
    menu = _Menu()
    host._append_power_tools_group(menu, "edit")
    for (_id, handler), command_id in zip(host.frame.bound, host.resolved, strict=True):
        handler(None)
        assert host.ran[-1] == command_id
