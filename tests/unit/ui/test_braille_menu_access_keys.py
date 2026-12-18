"""Assembled Braille menu: one access key per sibling (#4549, GATE-14).

The Braille menu is composed by four mixins in MainFrame's MRO order, so a
per-method scan cannot see two files appending to one submenu. This builds
the real composition against a recording stand-in for ``wx.Menu`` and checks
every sibling list, submenu titles included.
"""

from __future__ import annotations

from collections import Counter
from types import SimpleNamespace

from quill.tools.check_access_keys import mnemonic_of
from quill.ui.main_frame_braille import BrailleCommandsMixin
from quill.ui.main_frame_braille_phase2 import BraillePhase2CommandsMixin
from quill.ui.main_frame_braille_phase3 import BrailleProofingCommandsMixin
from quill.ui.main_frame_braille_repair import BrailleRepairMixin


class _Menu:
    def __init__(self) -> None:
        self.entries: list[tuple[str, object]] = []

    def Append(self, _item_id, label, *_args, **_kwargs):  # noqa: N802 - wx API
        self.entries.append((label, None))

    def AppendSubMenu(self, submenu, label, *_args, **_kwargs):  # noqa: N802 - wx API
        self.entries.append((label, submenu))

    def AppendSeparator(self):  # noqa: N802 - wx API
        return None

    def AppendCheckItem(self, _item_id, label, *_args, **_kwargs):  # noqa: N802 - wx API
        self.entries.append((label, None))

    AppendRadioItem = AppendCheckItem


_ids = iter(range(10_000, 20_000))
_fake_wx = SimpleNamespace(
    Menu=_Menu,
    NewIdRef=lambda: next(_ids),
    EVT_MENU=object(),
    ITEM_NORMAL=0,
    ITEM_CHECK=1,
)


class _Frame(
    BrailleProofingCommandsMixin,
    BraillePhase2CommandsMixin,
    BrailleRepairMixin,
    BrailleCommandsMixin,
):
    _wx = _fake_wx
    frame = SimpleNamespace(Bind=lambda *_a, **_k: None)

    def _menu_label(self, title: str, _command_id: str) -> str:
        return title

    def _is_braille_pack_available(self) -> bool:
        return True

    def __getattr__(self, name: str):
        # Handlers referenced while building are only bound, never run.
        if name.startswith("_id_") or name.startswith("__"):
            raise AttributeError(name)
        return lambda *_a, **_k: None


def _walk(menu: _Menu, path: str):
    yield path, menu
    for label, submenu in menu.entries:
        if submenu is not None:
            yield from _walk(submenu, f"{path} > {label}")


def test_every_assembled_braille_menu_has_distinct_access_keys() -> None:
    root = _Frame()._build_braille_menu_with_repair()
    problems = []
    for path, menu in _walk(root, "Braille"):
        keys = Counter(mnemonic_of(label) for label, _ in menu.entries)
        for key, count in keys.items():
            if key and count > 1:
                labels = [label for label, _ in menu.entries if mnemonic_of(label) == key]
                problems.append(f"{path}: {key} on {labels}")
    assert problems == []


def test_navigation_and_repair_keep_their_commands_reachable() -> None:
    root = _Frame()._build_braille_menu_with_repair()
    menus = dict(_walk(root, "Braille"))
    navigation = [label for label, _ in menus["Braille > &Navigation"].entries]
    repair = [label for label, _ in menus["Braille > &Repair"].entries]
    assert [mnemonic_of(label) for label in navigation] == ["G", "N", "P", "R", "H", "A"]
    assert [mnemonic_of(label) for label in repair] == ["M", "L", "P", "N", "T"]
