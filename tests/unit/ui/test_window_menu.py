"""Tests for WindowManager's navigation logic (wx calls faked)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.window_menu import WindowManager


class _FakeWx:
    """Just enough wx for WindowManager (ids, menus, accelerators)."""

    def __init__(self) -> None:
        self._n = 1000
        self.ACCEL_CTRL = 1
        self.ACCEL_SHIFT = 2
        self.WXK_TAB = 9
        self.ID_ANY = -1
        self.ITEM_CHECK = 1
        self.EVT_MENU = "EVT_MENU"
        self.EVT_MENU_OPEN = "EVT_MENU_OPEN"

    def NewIdRef(self):  # noqa: N802 - wx shape
        self._n += 1
        return self._n

    def Menu(self):  # noqa: N802
        return _FakeMenu()

    def AcceleratorEntry(self, *args):  # noqa: N802
        return args

    def AcceleratorTable(self, entries):  # noqa: N802
        return entries


class _FakeMenuItem:
    def __init__(self, item_id: int, label: str) -> None:
        self._id = item_id
        self.label = label
        self.checked = False

    def GetId(self) -> int:  # noqa: N802
        return self._id

    def Check(self, value: bool = True) -> None:  # noqa: N802
        self.checked = value


class _FakeMenu:
    """A wx.Menu: popup menus keep the empty default title."""

    def __init__(self, title: str = "") -> None:
        self._title = title
        self.handlers = []
        self._next_item_id = 5000
        self.items: list[_FakeMenuItem] = []

    def Bind(self, event, handler) -> None:  # noqa: N802
        assert event == "EVT_MENU"
        self.handlers.append(handler)

    def GetTitle(self) -> str:  # noqa: N802
        return self._title

    def GetMenuItems(self):  # noqa: N802
        return list(self.items)

    def Delete(self, item: _FakeMenuItem) -> None:  # noqa: N802
        self.items.remove(item)

    def Append(self, _item_id, label, _help="", _kind=None):  # noqa: N802
        self._next_item_id += 1
        item = _FakeMenuItem(self._next_item_id, label)
        self.items.append(item)
        return item


class _FakeMenuBar:
    def __init__(self) -> None:
        self.menus: list[tuple[_FakeMenu, str]] = []

    def Append(self, menu: _FakeMenu, title: str) -> None:  # noqa: N802
        self.menus.append((menu, title))


class _FakeMenuOpenEvent:
    def __init__(self, menu: _FakeMenu) -> None:
        self._menu = menu
        self.skipped = False

    def GetMenu(self) -> _FakeMenu:  # noqa: N802
        return self._menu

    def Skip(self) -> None:  # noqa: N802
        self.skipped = True


class _FakeFrame:
    def __init__(self, frame_id: int) -> None:
        self._id = frame_id
        self.calls: list[str] = []
        self.bindings = []
        self.menu_open_handler = None

    def GetId(self) -> int:  # noqa: N802 - wx shape
        return self._id

    def Show(self) -> None:  # noqa: N802
        self.calls.append("Show")

    def Hide(self) -> None:  # noqa: N802
        self.calls.append("Hide")

    def Destroy(self) -> None:  # noqa: N802
        self.calls.append("Destroy")

    def Raise(self) -> None:  # noqa: N802
        self.calls.append("Raise")

    def SetFocus(self) -> None:  # noqa: N802
        self.calls.append("SetFocus")

    def SetAcceleratorTable(self, table) -> None:  # noqa: N802
        pass

    def Bind(self, event, handler, id=None) -> None:  # noqa: N802, A002
        self.bindings.append((event, id, handler))
        if event == "EVT_MENU_OPEN":
            self.menu_open_handler = handler


def _wm_with(*frames: _FakeFrame) -> WindowManager:
    wm = WindowManager(_FakeWx())
    titles = ["Main", "Browse", "Weather", "Manager"]
    for frame, title in zip(frames, titles, strict=False):
        wm.register(frame, title)
    return wm


def test_register_tracks_and_activates() -> None:
    a, b, c = _FakeFrame(1), _FakeFrame(2), _FakeFrame(3)
    wm = _wm_with(a, b, c)
    assert len(wm) == 3
    assert wm.activate("2") is b
    assert b.calls == ["Show", "Raise", "SetFocus"]  # raised, shown, focused


class _IconizedFrame(_FakeFrame):
    """A wx.Frame the listener minimized (Windows+M, the taskbar, or Windows+D)."""

    def __init__(self, frame_id: int) -> None:
        super().__init__(frame_id)
        self.iconized = True

    def IsIconized(self) -> bool:  # noqa: N802
        return self.iconized

    def Iconize(self, iconize: bool = True) -> None:  # noqa: N802
        self.calls.append(f"Iconize({iconize})")
        self.iconized = iconize


def test_activate_restores_a_minimized_window() -> None:
    """Recordings... on a minimized Radio Recordings window must bring it
    back, not answer "already open" and leave it in the taskbar.

    Show() is a no-op on a shown-but-iconized frame and Raise() does not
    restore one on Windows, so the opener's "already open means come to the
    front" guard fired, returned None, and nothing happened -- the menu item
    and Ctrl+Shift+R both went silent (reported 2026-09-28).
    """
    a, b = _FakeFrame(1), _IconizedFrame(2)
    wm = _wm_with(a, b)
    assert wm.activate_title("Browse") is b
    assert b.iconized is False
    assert "Iconize(False)" in b.calls
    assert b.calls.index("Iconize(False)") < b.calls.index("Raise")


def test_next_previous_cycle() -> None:
    a, b, c = _FakeFrame(1), _FakeFrame(2), _FakeFrame(3)
    wm = _wm_with(a, b, c)
    assert wm.activate_next(a) is b
    assert wm.activate_next(c) is a  # wraps to the first
    assert wm.activate_previous(a) is c  # wraps to the last
    assert wm.activate_previous(b) is a


def test_activate_number_is_one_based_and_bounded() -> None:
    a, b, c = _FakeFrame(1), _FakeFrame(2), _FakeFrame(3)
    wm = _wm_with(a, b, c)
    assert wm.activate_number(1) is a
    assert wm.activate_number(3) is c
    assert wm.activate_number(0) is None
    assert wm.activate_number(4) is None


def test_unregister_renumbers_and_previous_key_for_close() -> None:
    a, b, c = _FakeFrame(1), _FakeFrame(2), _FakeFrame(3)
    wm = _wm_with(a, b, c)
    # Closing b: the window to fall back to is the one before it (a).
    assert wm.previous_key(b) == "1"
    wm.unregister(b)
    assert len(wm) == 2
    assert wm.activate_number(2) is c  # c renumbered from position 3 to 2
    assert wm.activate("3") is c  # its stable key is unchanged
    assert wm.activate("2") is None  # b's key is gone


def test_activate_unknown_key_is_safe() -> None:
    wm = _wm_with(_FakeFrame(1))
    assert wm.activate("999") is None


def test_activate_title_raises_the_open_window_and_refuses_unknown() -> None:
    # "Already open means come to the front, not a second copy": every open_*
    # method asks by title before building a new surface.
    a, b = _FakeFrame(1), _FakeFrame(2)
    wm = _wm_with(a, b)  # registered as Main, Browse
    assert wm.activate_title("Browse") is b
    assert b.calls == ["Show", "Raise", "SetFocus"]
    assert wm.activate_title("Not Open") is None


def test_hide_all_hides_every_registered_window() -> None:
    # Send to Tray tucks the whole app away: the peer frames have no parent,
    # so hiding only the main window would leave them on the taskbar.
    a, b, c = _FakeFrame(1), _FakeFrame(2), _FakeFrame(3)
    wm = _wm_with(a, b, c)
    wm.hide_all()
    assert a.calls == ["Hide"] and b.calls == ["Hide"] and c.calls == ["Hide"]


def test_destroy_all_except_spares_the_kept_frame_and_unregisters_the_rest() -> None:
    # App shutdown: parentless peers left alive would keep the process running
    # after Exit. Everything but the main window is destroyed and unregistered.
    a, b, c = _FakeFrame(1), _FakeFrame(2), _FakeFrame(3)
    wm = _wm_with(a, b, c)
    wm.destroy_all_except(a)
    assert a.calls == []
    assert b.calls == ["Destroy"] and c.calls == ["Destroy"]
    assert len(wm) == 1
    assert wm.activate("1") is a


class _FocusableControl:
    """A child control that records SetFocus (a live wx window is truthy)."""

    def __init__(self) -> None:
        self.focused = 0

    def SetFocus(self) -> None:  # noqa: N802 - wx shape
        self.focused += 1


def test_activate_lands_on_the_default_control_then_the_remembered_one() -> None:
    # 2026-08-23: "when using ctrl+tab ... the default control sometimes does
    # not take focus or the control the user was last in does not take focus."
    # First visit -> the registered default control; afterwards -> whatever
    # control the user left the window on. Never the bare frame.
    wm = WindowManager(_FakeWx())
    frame = _FakeFrame(1)
    landed: list[str] = []
    wm.register(frame, "Main", focus=lambda: landed.append("default"))

    wm.activate("1")
    assert landed == ["default"], "first visit lands on the default control"
    assert "SetFocus" not in frame.calls, "focus goes to a control, not the bare frame"

    remembered = _FocusableControl()
    wm._last_focus["1"] = remembered
    wm.activate("1")
    assert remembered.focused == 1, "a remembered control wins over the default"
    assert landed == ["default"], "the default is not re-run once there is a memory"


def test_activate_drops_a_dead_remembered_control_and_falls_back() -> None:
    class _DeadControl:
        def __bool__(self) -> bool:  # a destroyed wx window is falsy
            return False

        def SetFocus(self) -> None:  # noqa: N802 - must not be reached
            raise AssertionError("a dead control must never be focused")

    wm = WindowManager(_FakeWx())
    frame = _FakeFrame(1)
    landed: list[str] = []
    wm.register(frame, "Main", focus=lambda: landed.append("default"))
    wm._last_focus["1"] = _DeadControl()
    wm.activate("1")
    assert landed == ["default"], "a dead memory falls back to the default control"
    assert "1" not in wm._last_focus, "the dead memory is forgotten"


def test_accelerator_entries_cover_traversal_and_are_reusable() -> None:
    # Ctrl+Tab, Ctrl+Shift+Tab, and Ctrl+1..9 -- eleven rows a surface folds
    # into its own accelerator table (setting a table replaces the last one,
    # so the transport table must carry these or traversal dies there).
    wm = WindowManager(_FakeWx())
    entries = wm.accelerator_entries()
    assert len(entries) == 11
    assert entries == wm.accelerator_entries(), "stable ids: the rows can be rebuilt anywhere"


def _installed_manager() -> tuple[WindowManager, _FakeFrame, _FakeMenuBar]:
    wm = WindowManager(_FakeWx())
    frame = _FakeFrame(1)
    wm.register(frame, "Quill Radio")
    bar = _FakeMenuBar()
    wm.install(frame, bar)
    assert frame.menu_open_handler is not None
    return wm, frame, bar


def test_menu_open_rebuilds_only_the_window_menu() -> None:
    _wm, frame, bar = _installed_manager()
    window_menu = bar.menus[0][0]
    event = _FakeMenuOpenEvent(window_menu)
    frame.menu_open_handler(event)
    assert [item.label for item in window_menu.items] == ["&1 Quill Radio\tCtrl+1"]
    assert window_menu.items[0].checked  # the current window is checked
    assert event.skipped


def test_reinstall_keeps_one_set_of_frame_bindings_and_targets_only_the_current_bar():
    wm, frame, bar = _installed_manager()
    original = list(frame.bindings)
    for _ in range(20):
        new_bar = _FakeMenuBar()
        wm.install(frame, new_bar)
    assert frame.bindings == original
    old = bar.menus[0][0]
    new = new_bar.menus[0][0]
    frame.menu_open_handler(_FakeMenuOpenEvent(old))
    assert old.items == []
    frame.menu_open_handler(_FakeMenuOpenEvent(new))
    assert len(new.items) == 1


def test_opening_window_menu_many_times_keeps_only_current_targets():
    wm, frame, bar = _installed_manager()
    second = _FakeFrame(2)
    wm.register(second, "Cast")
    menu = bar.menus[0][0]
    initial = len(frame.bindings)
    frame.menu_open_handler(_FakeMenuOpenEvent(menu))
    old_id = menu.items[1].GetId()
    for _ in range(200):
        frame.menu_open_handler(_FakeMenuOpenEvent(menu))
    assert len(frame.bindings) == initial
    assert len(menu.handlers) == 1
    skipped = []
    menu.handlers[0](SimpleNamespace(GetId=lambda: old_id, Skip=lambda: skipped.append(True)))
    assert skipped == [True]
    assert not second.calls
    menu.handlers[0](SimpleNamespace(GetId=menu.items[1].GetId))
    assert second.calls == ["Show", "Raise", "SetFocus"]


def test_only_single_digit_window_numbers_get_access_keys_and_titles_are_escaped():
    wm, frame, bar = _installed_manager()
    for number in range(2, 12):
        wm.register(_FakeFrame(number), "Rock & Roll")
    menu = bar.menus[0][0]
    frame.menu_open_handler(_FakeMenuOpenEvent(menu))
    assert menu.items[8].label == "&9 Rock && Roll\tCtrl+9"
    assert menu.items[9].label == "10 Rock && Roll"
    assert menu.items[10].label == "11 Rock && Roll"


def test_native_window_menu_dispatches_once_after_reinstall(monkeypatch):
    import wx

    from tests.wx_session import shared_wx_app

    shared_wx_app()
    wm = WindowManager(wx)
    frame, second = wx.Frame(None), wx.Frame(None)
    try:
        wm.register(frame, "Cast")
        wm.register(second, "Now Playing")
        calls = []
        monkeypatch.setattr(wm, "activate", calls.append)
        bar = wx.MenuBar()
        wm.install(frame, bar)
        frame.SetMenuBar(bar)
        replacement = wx.MenuBar()
        wm.install(frame, replacement)
        frame.SetMenuBar(replacement)
        menu = replacement.GetMenu(0)
        for _ in range(3):
            frame.GetEventHandler().ProcessEvent(wx.MenuEvent(wx.EVT_MENU_OPEN.typeId, 0, menu))
        assert menu.GetMenuItemCount() == 2
        selection = menu.FindItemByPosition(1)
        menu.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId, selection.GetId()))
        assert calls == [wm.key_for(second)]
    finally:
        second.Destroy()
        frame.Destroy()


def test_menu_open_leaves_popup_context_menus_alone() -> None:
    # Regression: popup context menus report an empty title, and the old
    # title-based match ("Window" or "") rebuilt them too -- Shift+F10 on the
    # favorites tree showed the numbered window list instead of Play/Remove/....
    _wm, frame, _bar = _installed_manager()
    popup = _FakeMenu()  # a context menu: empty title, its own items
    popup.Append(-1, "&Play")
    popup.Append(-1, "&Remove...\tDelete")
    event = _FakeMenuOpenEvent(popup)
    frame.menu_open_handler(event)
    assert [item.label for item in popup.items] == ["&Play", "&Remove...\tDelete"]
    assert event.skipped


def test_activating_a_window_tries_the_focus_again_once_it_has_settled() -> None:
    """Ctrl+Tab landing on a bare frame was the report (2026-08-23).

    On wxMSW, raising a window that is not already the foreground one hands it
    the focus *after* ``Raise`` returns, so a ``SetFocus`` made inline is
    overwritten a moment later -- and the listener lands on a frame, which
    reads as silence. The deferred second pass is what makes it stick.
    """
    deferred: list[tuple] = []

    class _Wx(_FakeWx):
        Window = None

        @staticmethod
        def CallAfter(fn, *args):  # noqa: N802 - wx's own casing
            deferred.append((fn, args))

    class _Control:
        def __init__(self) -> None:
            self.focused = 0

        def SetFocus(self) -> None:  # noqa: N802
            self.focused += 1

    manager = WindowManager(wx=_Wx())
    frame = _FakeFrame(7)
    control = _Control()
    manager.register(frame, "Browse Stations", focus=control.SetFocus)

    manager.activate(manager.key_for(frame))

    assert control.focused == 1
    # ...and the same landing is queued for after the activation settles.
    assert len(deferred) == 1
    deferred[0][0](*deferred[0][1])
    assert control.focused == 2


def test_the_deferred_focus_gives_up_on_a_window_that_has_gone() -> None:
    """Closing the window between the two passes must not raise."""

    class _Wx(_FakeWx):
        Window = None

        @staticmethod
        def CallAfter(fn, *args):  # noqa: N802
            return None

    class _Dead:
        def __bool__(self) -> bool:
            return False

    manager = WindowManager(wx=_Wx())
    manager._focus_into("gone", _Dead())  # must not raise
