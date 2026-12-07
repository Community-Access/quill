"""A rebuilt menu bar does not bind its frame-level handlers again (#3151).

QUILL Cast builds its menu bar again on every Advanced Features or Customize
Features switch, and Quill Radio on every key rebind. ``Bind`` adds a handler;
it does not replace one. So the two shared helpers every rebuild goes through
-- ``WindowManager.install`` and ``support_menu.append_support_items`` -- each
left one more ``EVT_MENU_OPEN`` handler on the frame per rebuild, and the
window manager one more handler per traversal key as well. Nothing broke; every
menu that opened simply did the same work N times, in a session that can run
for days.

Faked wx throughout: what is under test is how many handlers reach ``Bind``,
and which menu the one that is left answers for.
"""

from __future__ import annotations

from collections import Counter
from types import SimpleNamespace
from typing import Any

from quill.ui import support_menu
from quill.ui.window_menu import WindowManager


class _Wx:
    ACCEL_CTRL = 1
    ACCEL_SHIFT = 2
    WXK_TAB = 9
    ID_ANY = -1
    ITEM_CHECK = 1
    EVT_MENU = "EVT_MENU"
    EVT_MENU_OPEN = "EVT_MENU_OPEN"

    def __init__(self) -> None:
        self._next = 1000

    def NewIdRef(self) -> int:  # noqa: N802 - wx shape
        self._next += 1
        return self._next

    def Menu(self) -> _Menu:  # noqa: N802
        return _Menu()

    def AcceleratorEntry(self, *args: Any) -> tuple[Any, ...]:  # noqa: N802
        return args

    def AcceleratorTable(self, entries: Any) -> Any:  # noqa: N802
        return entries


class _Item:
    def __init__(self, item_id: int, label: str) -> None:
        self._id = item_id
        self.label = label

    def GetId(self) -> int:  # noqa: N802
        return self._id

    def Check(self, _value: bool = True) -> None:  # noqa: N802
        pass


class _Menu:
    def __init__(self) -> None:
        self.items: list[_Item] = []
        self.labels: dict[int, str] = {}

    def GetMenuItems(self) -> list[_Item]:  # noqa: N802
        return list(self.items)

    def Delete(self, item: _Item) -> None:  # noqa: N802
        self.items.remove(item)

    def Append(self, item_id: Any, label: str, *_rest: Any) -> _Item:  # noqa: N802
        item = _Item(7000 + len(self.items) if item_id == -1 else int(item_id), label)
        self.items.append(item)
        return item

    def SetLabel(self, item_id: int, label: str) -> None:  # noqa: N802
        self.labels[item_id] = label


class _Bar:
    def Append(self, _menu: _Menu, _title: str) -> None:  # noqa: N802
        pass


class _Frame:
    """Counts every ``Bind``, and can fire what was bound."""

    def __init__(self, frame_id: int = 1) -> None:
        self._id = frame_id
        self.bound: list[tuple[str, Any, Any]] = []
        self.tables = 0

    def GetId(self) -> int:  # noqa: N802
        return self._id

    def SetAcceleratorTable(self, _table: Any) -> None:  # noqa: N802
        self.tables += 1

    def Bind(self, event: str, handler: Any, id: Any = None) -> None:  # noqa: N802, A002
        self.bound.append((event, id, handler))

    def count(self, event: str) -> Counter[Any]:
        return Counter(bound_id for name, bound_id, _h in self.bound if name == event)

    def fire(self, event: str, payload: Any) -> None:
        for name, _id, handler in list(self.bound):
            if name == event:
                handler(payload)


class _MenuOpen:
    def __init__(self, menu: _Menu) -> None:
        self._menu = menu

    def GetMenu(self) -> _Menu:  # noqa: N802
        return self._menu

    def Skip(self) -> None:  # noqa: N802
        pass


# -- the Window menu ---------------------------------------------------------


def test_installing_the_window_menu_again_binds_nothing_more() -> None:
    manager, frame = WindowManager(_Wx()), _Frame()
    manager.register(frame, "QUILL Cast")
    manager.install(frame, _Bar())
    once = list(frame.bound)

    for _rebuild in range(5):
        manager.install(frame, _Bar())

    assert frame.bound == once
    assert frame.count("EVT_MENU_OPEN") == {None: 1}
    # Ctrl+Tab, Ctrl+Shift+Tab and Ctrl+1..9: one handler each, not six.
    assert sorted(frame.count("EVT_MENU").values()) == [1] * 11


def test_the_one_handler_answers_for_the_rebuilt_window_menu() -> None:
    """Binding once must not leave the handler holding the first bar's menu."""
    manager, frame = WindowManager(_Wx()), _Frame()
    manager.register(frame, "QUILL Cast")
    manager.install(frame, _Bar())
    first = manager._window_menus[manager.key_for(frame)]
    manager.install(frame, _Bar())
    second = manager._window_menus[manager.key_for(frame)]
    assert second is not first

    frame.fire("EVT_MENU_OPEN", _MenuOpen(second))

    assert [item.label for item in second.items] == ["&1 QUILL Cast\tCtrl+1"]
    assert first.items == []  # the menu that left with the old bar is not rebuilt


def test_a_rebuild_still_sets_the_accelerator_table() -> None:
    """The table is replaced, not added to, so it is safe -- and needed -- each time."""
    manager, frame = WindowManager(_Wx()), _Frame()
    manager.install(frame, _Bar())
    manager.install(frame, _Bar())
    assert frame.tables == 2


def test_every_frame_is_bound_and_a_reused_window_id_is_not_mistaken_for_it() -> None:
    manager = WindowManager(_Wx())
    main, peer = _Frame(1), _Frame(2)
    manager.install(main, _Bar())
    manager.install(peer, _Bar())
    assert main.count("EVT_MENU_OPEN") == {None: 1}
    assert peer.count("EVT_MENU_OPEN") == {None: 1}
    # wx hands a closed window's id to a later one. The later window is a
    # different frame and must get its handlers.
    manager.unregister(peer)
    reborn = _Frame(2)
    manager.install(reborn, _Bar())
    assert reborn.count("EVT_MENU_OPEN") == {None: 1}


def test_two_managers_each_bind_their_own_handlers_on_one_frame() -> None:
    frame = _Frame()
    WindowManager(_Wx()).install(frame, _Bar())
    WindowManager(_Wx()).install(frame, _Bar())
    assert frame.count("EVT_MENU_OPEN") == {None: 2}


# -- the shared Help rows ----------------------------------------------------


def _host(frame: _Frame) -> SimpleNamespace:
    host = SimpleNamespace(
        frame=frame,
        _menu_label=lambda title, _command: title,
        _keep_menu_ids=lambda *_ids: None,
    )
    for opener in (
        "open_recent_problems",
        "open_activity",
        "repeat_last_result",
        "open_notifications",
        "open_quiet_hours",
        "open_bookmarks",
        "export_my_setup",
        "import_my_setup",
    ):
        setattr(host, opener, lambda: None)
    return host


def test_appending_the_help_rows_again_binds_one_menu_open_handler(monkeypatch) -> None:
    monkeypatch.setattr(support_menu, "unread_notices", lambda: 0)
    frame = _Frame()
    host = _host(frame)

    for _rebuild in range(4):
        support_menu.append_support_items(host, _Menu(), _Wx())

    assert frame.count("EVT_MENU_OPEN") == {None: 1}


def test_the_one_help_handler_refreshes_the_help_menu_now_on_the_bar(monkeypatch) -> None:
    monkeypatch.setattr(support_menu, "unread_notices", lambda: 0)
    frame = _Frame()
    host = _host(frame)
    first, second = _Menu(), _Menu()
    support_menu.append_support_items(host, first, _Wx())
    support_menu.append_support_items(host, second, _Wx())

    monkeypatch.setattr(support_menu, "unread_notices", lambda: 3)
    frame.fire("EVT_MENU_OPEN", _MenuOpen(second))

    assert second.labels == {int(host._notices_menu_id): "&Notifications (3 new)..."}
    assert first.labels == {}


def test_a_new_frame_for_the_same_host_is_bound() -> None:
    host = _host(_Frame())
    support_menu.append_support_items(host, _Menu(), _Wx())
    host.frame = _Frame()
    support_menu.append_support_items(host, _Menu(), _Wx())
    assert host.frame.count("EVT_MENU_OPEN") == {None: 1}


# -- shared rows give up a letter the host's menu needs (#3147) ---------------


def test_a_shared_help_row_goes_without_a_letter_the_host_reserved(monkeypatch) -> None:
    monkeypatch.setattr(support_menu, "unread_notices", lambda: 0)
    menu = _Menu()
    support_menu.append_support_items(_host(_Frame()), menu, _Wx(), reserved_keys="pu")
    labels = [item.label for item in menu.items]
    assert "Recent Problems..." in labels
    assert "Repeat Last Result" in labels
    # The rest keep theirs, and so does the label that is rewritten on open.
    assert {"Activit&y...", "&Notifications...", "&Quiet Hours...", "&Bookmarks..."} <= set(labels)


def test_with_nothing_reserved_every_shared_row_keeps_its_letter(monkeypatch) -> None:
    monkeypatch.setattr(support_menu, "unread_notices", lambda: 0)
    menu = _Menu()
    support_menu.append_support_items(_host(_Frame()), menu, _Wx())
    assert [item.label for item in menu.items] == [
        "Recent &Problems...",
        "Activit&y...",
        "Repeat Last Res&ult",
        "&Notifications...",
        "&Quiet Hours...",
        "&Bookmarks...",
        "E&xport My Setup...",
        "&Import My Setup...",
    ]


def test_the_notifications_label_stays_without_its_letter_when_it_is_refreshed() -> None:
    host = _host(_Frame())
    host._support_reserved_keys = "n"
    assert support_menu.notifications_label(host, 2) == "Notifications (2 new)..."
    assert support_menu.notifications_label(host, 0) == "Notifications..."
