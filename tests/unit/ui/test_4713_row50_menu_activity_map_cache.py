"""#4713 row 50 (#2737): a menu click looks its command up in a map built once
per menu bar, instead of rebuilding and inverting the whole map every click."""

from __future__ import annotations

from quill.ui import menu_lifetime
from quill.ui.main_frame import MainFrame


class _Event:
    def __init__(self, menu_id: int) -> None:
        self._menu_id = menu_id
        self.skipped = False

    def GetId(self) -> int:
        return self._menu_id

    def Skip(self) -> None:
        self.skipped = True


def _frame(mapping: dict[str, int]) -> tuple[MainFrame, list[str], list[int]]:
    frame = MainFrame.__new__(MainFrame)
    recorded: list[str] = []
    builds: list[int] = []

    def build_map() -> dict[str, int]:
        builds.append(1)
        return dict(mapping)

    frame._command_to_menu_id_map = build_map  # type: ignore[method-assign]
    frame._record_macro_step = recorded.append  # type: ignore[method-assign]
    frame._command_should_commit_extend_selection = lambda _cid: False  # type: ignore[method-assign]
    frame._bar_menu_ids = []  # what rebuilt_menu_bar leaves after a build
    return frame, recorded, builds


def test_many_menu_clicks_build_the_command_map_once() -> None:
    frame, recorded, builds = _frame({"edit.find": 100, "file.save": 101})

    for _ in range(25):
        frame._on_menu_command_activity(_Event(100))
    event = _Event(101)
    frame._on_menu_command_activity(event)
    frame._on_menu_command_activity(_Event(999))  # a dynamic row: no command

    assert recorded == ["edit.find"] * 25 + ["file.save"]
    assert event.skipped is True
    assert len(builds) == 1


def test_a_rebuilt_menu_bar_gets_a_fresh_map() -> None:
    mapping = {"edit.find": 100}
    frame, recorded, builds = _frame(mapping)
    frame._on_menu_command_activity(_Event(100))

    # The next bar reuses the number for a different command.
    mapping.clear()
    mapping["edit.replace"] = 100
    frame._bar_menu_ids = []
    frame._on_menu_command_activity(_Event(100))

    assert recorded == ["edit.find", "edit.replace"]
    assert len(builds) == 2


def test_rebuilt_menu_bar_forgets_the_old_map() -> None:
    class _Bar:
        def Destroy(self) -> None:
            pass

    class _Frame:
        def __init__(self) -> None:
            self.bar: object = _Bar()

        def GetMenuBar(self) -> object:
            return self.bar

        def Bind(self, *_args: object, **_kwargs: object) -> None:
            pass

        def Unbind(self, *_args: object, **_kwargs: object) -> bool:
            return False

    class _Host:
        def __init__(self) -> None:
            self.frame = _Frame()
            self._menu_id_refs: list[object] = []
            self.ids = {"edit.find": 100}

        def _command_to_menu_id_map(self) -> dict[str, int]:
            return dict(self.ids)

    host = _Host()

    @menu_lifetime.rebuilt_menu_bar
    def build(owner: _Host) -> None:
        owner.frame.bar = _Bar()

    build(host)
    assert menu_lifetime.command_for_menu_id(host, 100) == "edit.find"
    host.ids = {"edit.replace": 100}
    assert menu_lifetime.command_for_menu_id(host, 100) == "edit.find"  # same bar
    build(host)
    assert menu_lifetime.command_for_menu_id(host, 100) == "edit.replace"


def test_a_host_without_a_bar_generation_is_never_cached() -> None:
    frame, recorded, builds = _frame({"edit.find": 100})
    del frame._bar_menu_ids

    frame._on_menu_command_activity(_Event(100))
    frame._on_menu_command_activity(_Event(100))

    assert recorded == ["edit.find", "edit.find"]
    assert len(builds) == 2
