from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from quill.core.commands import CommandRegistry
from quill.ui.palette import CommandPaletteDialog


@pytest.fixture(autouse=True, scope="module")
def _restore_real_wx_after_fake_install():
    """``_install_fake_wx`` swaps ``sys.modules['wx']`` for a ``SimpleNamespace``
    stand-in and never puts the real module back. That leak is invisible inside
    this module (every test re-installs the fake via ``_build_dialog``), but it
    poisons later test modules that ``import wx`` at call time instead of at
    module load -- notably ``test_voice_browser_dialog``, whose in-function
    ``import wx`` then raises ``'SimpleNamespace' has no attribute 'Frame'`` in
    the full suite (and in CI). Snapshot the real module and restore it once
    this module's tests are done.
    """
    saved = sys.modules.get("wx")
    saved_present = "wx" in sys.modules
    yield
    if saved_present:
        sys.modules["wx"] = saved
    else:
        sys.modules.pop("wx", None)


class _Event:
    def __init__(self, key_code: int) -> None:
        self._key_code = key_code
        self.skipped = False

    def GetKeyCode(self) -> int:
        return self._key_code

    def Skip(self) -> None:
        self.skipped = True


class _Dialog:
    def __init__(self, *_args: object, **_kwargs: object) -> None:
        self._result = 0
        self.ended_with: int | None = None

    def SetName(self, _name: str) -> None:
        return

    def SetSize(self, _size: tuple[int, int]) -> None:
        return

    def SetSizer(self, _sizer: object) -> None:
        return

    def Bind(self, *_args: object, **_kwargs: object) -> None:
        return

    def CentreOnParent(self) -> None:
        return

    def ShowModal(self) -> int:
        return self._result

    def EndModal(self, result: int) -> None:
        self._result = result
        self.ended_with = result

    def Destroy(self) -> None:
        return


class _BoxSizer:
    def __init__(self, *_args: object) -> None:
        return

    def Add(self, *_args: object, **_kwargs: object) -> None:
        return


class _SearchCtrl:
    def __init__(self, *_args: object, **_kwargs: object) -> None:
        self._value = ""

    def SetName(self, _name: str) -> None:
        return

    def ShowSearchButton(self, _enabled: bool) -> None:
        return

    def ShowCancelButton(self, _enabled: bool) -> None:
        return

    def SetDescriptiveText(self, _text: str) -> None:
        return

    def SetHint(self, _text: str) -> None:
        return

    def SetHelpText(self, _text: str) -> None:
        return

    def Bind(self, *_args: object, **_kwargs: object) -> None:
        return

    def GetValue(self) -> str:
        return self._value

    def SetValue(self, value: str) -> None:
        self._value = value

    def Clear(self) -> None:
        self._value = ""


class _StaticText:
    def __init__(self, *_args: object, label: str = "", **_kwargs: object) -> None:
        self.label = label

    def SetName(self, _name: str) -> None:
        return

    def SetLabel(self, value: str) -> None:
        self.label = value


class _ListBox:
    def __init__(self, *_args: object, **_kwargs: object) -> None:
        self._items: list[str] = []
        self._selection = -1
        self.focused = False

    def SetName(self, _name: str) -> None:
        return

    def Bind(self, *_args: object, **_kwargs: object) -> None:
        return

    def Set(self, items: list[str]) -> None:
        self._items = list(items)
        self._selection = -1 if not items else 0

    def SetSelection(self, selection: int) -> None:
        self._selection = selection

    def GetSelection(self) -> int:
        return self._selection

    def GetCount(self) -> int:
        return len(self._items)

    def SetFocus(self) -> None:
        self.focused = True
        _FOCUS["window"] = self


#: Which fake control holds keyboard focus; the palette asks wx.Window.FindFocus.
_FOCUS: dict[str, object] = {"window": None}


class _Window:
    @staticmethod
    def FindFocus() -> object:
        return _FOCUS["window"]


def _install_fake_wx() -> None:
    _FOCUS["window"] = None
    fake = SimpleNamespace(
        Window=_Window,
        Dialog=_Dialog,
        BoxSizer=_BoxSizer,
        SearchCtrl=_SearchCtrl,
        StaticText=_StaticText,
        ListBox=_ListBox,
        # quill.ui.dpi.dip_size builds its result with wx.Size (#1702).
        Size=lambda width, height: (width, height),
        DEFAULT_DIALOG_STYLE=0,
        RESIZE_BORDER=0,
        TE_PROCESS_ENTER=0,
        VERTICAL=0,
        EXPAND=0,
        ALL=0,
        LEFT=0,
        RIGHT=0,
        BOTTOM=0,
        ID_OK=1,
        ID_CANCEL=0,
        NOT_FOUND=-1,
        WXK_ESCAPE=27,
        WXK_RETURN=13,
        WXK_NUMPAD_ENTER=13,
        WXK_DOWN=40,
        WXK_UP=38,
        EVT_TEXT=object(),
        EVT_TEXT_ENTER=object(),
        EVT_SEARCHCTRL_CANCEL_BTN=object(),
        EVT_LISTBOX_DCLICK=object(),
        EVT_LISTBOX=object(),
        EVT_CHAR_HOOK=object(),
    )
    sys.modules["wx"] = fake


def _build_dialog() -> CommandPaletteDialog:
    _install_fake_wx()
    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None, "Ctrl+F")
    registry.register("edit.replace", "Replace", lambda: None, "Ctrl+H")
    return CommandPaletteDialog(parent=object(), command_registry=registry)


def test_palette_reports_count_and_top_match() -> None:
    dialog = _build_dialog()

    assert "Top match:" in dialog.status.label
    assert dialog.results.GetCount() == 2


def test_palette_arrow_keys_move_from_search_to_results() -> None:
    dialog = _build_dialog()

    # _refresh_results auto-selects the first item on init.
    assert dialog.results.GetSelection() == 0

    down = _Event(dialog._wx.WXK_DOWN)  # noqa: SLF001
    dialog._on_char_hook(down)  # noqa: SLF001
    assert dialog.results.GetSelection() == 1
    assert dialog.results.focused is True
    # _announce_at() shows title plus shortcut in the status line; the reader
    # hears the same from the focused row's own text.
    assert dialog.status.label == "Replace, Ctrl+H"

    # Back in Search, Up steps the selection back and returns to the list.
    # (Inside the list the arrows are the list's own -- see the GATE-13 tests.)
    _FOCUS["window"] = dialog.search
    up = _Event(dialog._wx.WXK_UP)  # noqa: SLF001
    dialog._on_char_hook(up)  # noqa: SLF001
    assert dialog.results.GetSelection() == 0
    assert dialog.status.label == "Find, Ctrl+F"


def test_palette_escape_closes_buttonless_dialog() -> None:
    # The palette has no buttons by design. Per the wxWidgets SetEscapeId
    # contract, native Escape handling maps Escape to the *click* of a Cancel
    # (or affirmative) button; with no such button there is nothing to activate,
    # so Escape is inert and the dialog becomes a keyboard trap (WCAG 2.1.2,
    # the #124 bug class). The palette therefore intercepts Escape and ends the
    # modal itself rather than skipping to native handling.
    dialog = _build_dialog()

    escape = _Event(dialog._wx.WXK_ESCAPE)  # noqa: SLF001
    dialog._on_char_hook(escape)  # noqa: SLF001

    assert escape.skipped is False
    assert dialog.dialog.ended_with == dialog._wx.ID_CANCEL  # noqa: SLF001


def test_palette_speaks_why_a_command_is_unavailable() -> None:
    # Error specificity: a locked command's row and refusal both carry the
    # reason sentence from the registry's availability probe, not a bare
    # "(unavailable)".
    _install_fake_wx()
    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None, "Ctrl+F")
    registry.register("net.sync", "Sync Notes", lambda: None)
    registry.set_availability_probe(
        lambda cid: "Turned off by a safety update: sync bug." if cid == "net.sync" else ""
    )
    dialog = CommandPaletteDialog(parent=object(), command_registry=registry)

    dialog.search.SetValue("sync")
    dialog._on_search_changed(None)  # noqa: SLF001
    assert dialog._filtered_commands[0].id == "net.sync"  # noqa: SLF001
    dialog._announce_at(0)  # noqa: SLF001
    assert "unavailable: Turned off by a safety update: sync bug." in dialog.status.label

    dialog.results.SetSelection(0)
    dialog._run_selected()  # noqa: SLF001
    assert "Turned off by a safety update: sync bug." in dialog.status.label


def test_palette_shows_a_key_the_registry_never_carried() -> None:
    """Reported 2026-08-24: Quill Radio's palette listed everything with no key.

    A command carries a binding only when whoever registered it passed one, and
    the companion apps register most of theirs with a title and a handler
    alone. The keys are in the keymap the menus are built from, so the palette
    asks for them the same way -- and the row, the status line and the spoken
    announcement all have to say it, because a palette that teaches the
    keystroke only to whoever can see the list teaches half its audience
    nothing.
    """
    _install_fake_wx()
    registry = CommandRegistry()
    registry.register("radio.acb_calendar", "ACB Media Schedule...", lambda: None)
    dialog = CommandPaletteDialog(
        parent=object(),
        command_registry=registry,
        binding_for=lambda cid: "Ctrl+Shift+N" if cid == "radio.acb_calendar" else None,
    )

    assert dialog.results._items == ["ACB Media Schedule... [Ctrl+Shift+N]"]
    assert "Ctrl+Shift+N" in dialog.status.label

    dialog._announce_at(0)  # noqa: SLF001
    assert "Ctrl+Shift+N" in dialog.status.label


def test_palette_prefers_the_live_keymap_over_the_registered_key() -> None:
    """A rebind has to reach the palette. The keymap is what a rebind writes."""
    _install_fake_wx()
    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None, "Ctrl+F")
    dialog = CommandPaletteDialog(
        parent=object(),
        command_registry=registry,
        binding_for=lambda _cid: "F3",
    )

    assert dialog.results._items == ["Find [F3]"]


def test_palette_falls_back_when_the_keymap_lookup_fails() -> None:
    """A broken resolver must cost a keystroke, never the list."""
    _install_fake_wx()
    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None, "Ctrl+F")

    def _boom(_cid: str) -> str:
        raise RuntimeError("no keymap")

    dialog = CommandPaletteDialog(parent=object(), command_registry=registry, binding_for=_boom)

    assert dialog.results._items == ["Find [Ctrl+F]"]


def test_go_to_anything_shows_the_keystroke_from_the_keymap() -> None:
    """The second front door has to agree with the first about what to press.

    ``GoToAnythingDialog`` had no keymap lookup at all until 2026-09-08: it read
    only the key a registration happened to carry, so in QUILL -- where most
    registrations carry none -- it listed commands bare while the Command
    Palette and the menus beside it showed every key correctly. Two surfaces
    offering the same command must not teach different answers.
    """
    _install_fake_wx()
    from quill.ui.palette import GoToAnythingDialog

    registry = CommandRegistry()
    registry.register("edit.sort_lines", "Sort Lines", lambda: None)
    dialog = GoToAnythingDialog(
        parent=object(),
        command_registry=registry,
        binding_for=lambda cid: "Ctrl+Alt+S" if cid == "edit.sort_lines" else None,
    )

    # "  > " is the prefix that marks a command row apart from a heading row.
    assert dialog.results._items == ["  > Sort Lines [Ctrl+Alt+S]"]


def test_go_to_anything_prefers_the_live_keymap_over_the_registered_key() -> None:
    """A rebind reaches this list too, not only the Command Palette's."""
    _install_fake_wx()
    from quill.ui.palette import GoToAnythingDialog

    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None, "Ctrl+F")
    dialog = GoToAnythingDialog(
        parent=object(),
        command_registry=registry,
        binding_for=lambda _cid: "F3",
    )

    assert dialog.results._items == ["  > Find [F3]"]


def _build_announcing_palette() -> tuple[CommandPaletteDialog, list[str]]:
    _install_fake_wx()
    spoken: list[str] = []
    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None, "Ctrl+F")
    registry.register("edit.replace", "Replace", lambda: None, "Ctrl+H")
    registry.register("edit.find_next", "Find Next", lambda: None, "F3")
    dialog = CommandPaletteDialog(
        parent=object(), command_registry=registry, announce_fn=spoken.append
    )
    spoken.clear()  # the opening count is not what these tests are about
    return dialog, spoken


def _build_announcing_go_to() -> tuple[object, list[str]]:
    _install_fake_wx()
    from quill.ui.palette import GoToAnythingDialog

    spoken: list[str] = []
    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None, "Ctrl+F")
    registry.register("edit.replace", "Replace", lambda: None, "Ctrl+H")
    dialog = GoToAnythingDialog(
        parent=object(),
        command_registry=registry,
        headings=[("Introduction", 1), ("Summary", 9)],
        announce_fn=spoken.append,
    )
    spoken.clear()
    return dialog, spoken


def test_palette_arrowing_the_focused_list_announces_nothing() -> None:
    """GATE-13 (#3819): the list speaks its own selection; the palette must not.

    With focus already in the results list, Down and Up are the native list's
    keys. The palette used to swallow them, move the selection itself and then
    announce the row -- which the screen reader had already said, so every
    arrow press was heard twice.
    """
    dialog, spoken = _build_announcing_palette()
    dialog.results.SetFocus()

    down = _Event(dialog._wx.WXK_DOWN)  # noqa: SLF001
    dialog._on_char_hook(down)  # noqa: SLF001
    up = _Event(dialog._wx.WXK_UP)  # noqa: SLF001
    dialog._on_char_hook(up)  # noqa: SLF001

    assert spoken == []
    # The native list handles its own arrows.
    assert down.skipped is True
    assert up.skipped is True


def test_palette_list_selection_change_announces_nothing() -> None:
    """EVT_LISTBOX is the reader's news, not ours: update the label silently."""
    dialog, spoken = _build_announcing_palette()
    dialog.results.SetFocus()
    dialog.results.SetSelection(1)

    dialog._on_result_selected(None)  # noqa: SLF001

    assert spoken == []
    assert dialog.status.label.startswith("Selected: ")


def test_palette_down_from_search_moves_focus_without_speaking() -> None:
    """Down in Search still lands in the list; the focus move does the talking."""
    dialog, spoken = _build_announcing_palette()

    down = _Event(dialog._wx.WXK_DOWN)  # noqa: SLF001
    dialog._on_char_hook(down)  # noqa: SLF001

    assert dialog.results.focused is True
    assert dialog.results.GetSelection() == 1
    assert down.skipped is False
    assert spoken == []


def test_palette_typing_in_search_announces_the_result_once() -> None:
    """Focus stays in Search while typing, so the reader says nothing -- we do."""
    dialog, spoken = _build_announcing_palette()

    dialog.search.SetValue("find")
    dialog._on_search_changed(None)  # noqa: SLF001

    assert len(spoken) == 1
    assert "Top match: Find" in spoken[0]

    spoken.clear()
    dialog.search.SetValue("zzzz-nothing")
    dialog._on_search_changed(None)  # noqa: SLF001
    assert spoken == ["No matching commands"]


def test_palette_keyboard_flow_survives_the_quiet_list() -> None:
    """Type, Down into the list, Enter runs; Escape still closes."""
    dialog, _spoken = _build_announcing_palette()
    dialog.search.SetValue("find")
    dialog._on_search_changed(None)  # noqa: SLF001

    dialog._on_char_hook(_Event(dialog._wx.WXK_DOWN))  # noqa: SLF001
    assert dialog.results.focused is True

    enter = _Event(dialog._wx.WXK_RETURN)  # noqa: SLF001
    dialog._on_char_hook(enter)  # noqa: SLF001
    assert dialog.dialog.ended_with == dialog._wx.ID_OK  # noqa: SLF001

    dialog, _spoken = _build_announcing_palette()
    dialog.results.SetFocus()
    escape = _Event(dialog._wx.WXK_ESCAPE)  # noqa: SLF001
    dialog._on_char_hook(escape)  # noqa: SLF001
    assert dialog.dialog.ended_with == dialog._wx.ID_CANCEL  # noqa: SLF001


def test_palette_row_carries_the_unavailable_reason() -> None:
    """Nothing speaks the row but the reader now, so the reason is in its text."""
    _install_fake_wx()
    registry = CommandRegistry()
    registry.register("net.sync", "Sync Notes", lambda: None)
    registry.set_availability_probe(lambda cid: "Turned off by a safety update: sync bug.")
    dialog = CommandPaletteDialog(parent=object(), command_registry=registry)

    assert dialog.results._items == [
        "Sync Notes (unavailable: Turned off by a safety update: sync bug.)"
    ]


def test_go_to_anything_arrowing_the_focused_list_announces_nothing() -> None:
    dialog, spoken = _build_announcing_go_to()
    dialog.results.SetFocus()

    down = _Event(dialog._wx.WXK_DOWN)  # noqa: SLF001
    dialog._on_char_hook(down)  # noqa: SLF001
    dialog._on_result_selected(None)  # noqa: SLF001

    assert spoken == []
    assert down.skipped is True


def test_go_to_anything_down_from_search_moves_focus_without_speaking() -> None:
    dialog, spoken = _build_announcing_go_to()

    down = _Event(dialog._wx.WXK_DOWN)  # noqa: SLF001
    dialog._on_char_hook(down)  # noqa: SLF001

    assert dialog.results.focused is True
    assert dialog.results.GetSelection() == 1
    assert spoken == []


def test_go_to_anything_typing_in_search_announces_once() -> None:
    dialog, spoken = _build_announcing_go_to()

    dialog.search.SetValue("#intro")
    dialog._on_search_changed(None)  # noqa: SLF001

    assert len(spoken) == 1
    assert "Top: [heading] Introduction" in spoken[0]


def test_go_to_anything_falls_back_when_the_keymap_lookup_fails() -> None:
    """A broken resolver must cost a keystroke, never the list."""
    _install_fake_wx()
    from quill.ui.palette import GoToAnythingDialog

    registry = CommandRegistry()
    registry.register("edit.find", "Find", lambda: None, "Ctrl+F")

    def _boom(_cid: str) -> str:
        raise RuntimeError("no keymap")

    dialog = GoToAnythingDialog(parent=object(), command_registry=registry, binding_for=_boom)

    assert dialog.results._items == ["  > Find [Ctrl+F]"]
