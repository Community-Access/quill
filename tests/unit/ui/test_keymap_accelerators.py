"""Every chord QUILL ships is one wx can actually bind, and nobody claims two.

The menu-accelerator gate walks Quill Radio's *menu bar*, which is the right
place to catch what a listener meets -- but it only ever walked Radio's. QUILL's
own menu bar shipped two faults that gate would have caught anywhere it looked:

* ``view.split_preview`` was ``"Ctrl+Shift+Backslash"``. ``wx`` has no name for
  that key, so it rejected the whole string ("Unrecognized accel key
  'Backslash', accel string ignored") and the View menu advertised a chord that
  could never fire. The only evidence was one line in the startup log.
* The QuillVille launcher keys (removed 2026-12-01) moved onto F-keys in
  2026-08 to get out of Quill Radio's quick-play favourites, and landed their
  third entry on ``power.count_occurrences``. In QUILL the Search menu's Count
  Occurrences and the QuillVille menu's Open Quill Inkwell claimed one key, so
  one of them never fired.

So this gate reads the *data* rather than a menu bar: every keymap, in every
app, whether or not anybody has built a window from it. It is the cheap half of
the pair -- `test_quill_menu_accelerators.py` walks QUILL's real menu bar for
what only a menu bar can show.
"""

from __future__ import annotations

import collections

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    del app


def _binds(chord: str) -> bool:
    """Whether ``wx`` can turn *chord* into a real accelerator."""
    entry = wx.AcceleratorEntry()
    with wx.LogNull():
        return bool(entry.FromString(chord))


def _single_chords(mapping: dict[str, str]) -> list[tuple[str, str]]:
    """``(command, chord)`` for the bindings wx is asked to parse.

    QUILL-key sequences ("Ctrl+Shift+Grave, V") are excluded: they are two
    keystrokes dispatched by QUILL's own chord handler, never handed to
    ``wxAcceleratorEntry``, which has no notion of a sequence.
    """
    return [
        (command, chord)
        for command, chord in sorted(mapping.items())
        if isinstance(chord, str) and chord and ", " not in chord
    ]


def _all_maps() -> list[tuple[str, dict[str, str]]]:
    from quill.core.app_keymaps import APP_KEYMAPS
    from quill.core.keymap import DEFAULT_KEYMAP

    return [("DEFAULT_KEYMAP", DEFAULT_KEYMAP), *sorted(APP_KEYMAPS.items())]


def test_every_default_chord_is_one_wx_can_bind(wx_app) -> None:
    broken = [
        f"{name}:{command} ({chord!r})"
        for name, mapping in _all_maps()
        for command, chord in _single_chords(mapping)
        if not _binds(chord)
    ]
    assert broken == [], (
        "wx drops these with a warning and leaves the menu advertising a key that "
        "does nothing: " + "; ".join(broken)
    )


def test_no_two_commands_in_one_keymap_claim_the_same_key(wx_app) -> None:
    """Compared canonically -- wx ignores the order modifiers are written in."""
    from quill.core.keymap_query import canonical_binding

    for name, mapping in _all_maps():
        claimed = collections.defaultdict(list)
        for command, chord in sorted(mapping.items()):
            if isinstance(chord, str) and chord:
                claimed[canonical_binding(chord) or chord].append(command)
        duplicated = {key: who for key, who in claimed.items() if len(who) > 1}
        assert duplicated == {}, f"{name} claims a key twice: {duplicated}"


def test_the_support_chord_keeps_its_modifiers_apart_from_bare_f2(wx_app) -> None:
    """#1703: Ctrl+Alt+F2 and F2 become two different accelerator entries.

    On the CI runner a sent Ctrl+Alt+F2 once ran Next Bookmark (F2). The
    parser that builds QUILL's accelerator table is the one place that could
    drop the modifiers, so pin what it produces for both chords.
    """
    from quill.core.keymap import DEFAULT_KEYMAP
    from quill.ui.keybinding_parse import KeybindingParseMixin

    parser = KeybindingParseMixin()
    parser._wx = wx  # type: ignore[attr-defined]
    support = parser._parse_keybinding(DEFAULT_KEYMAP["help.report_bug"])
    bookmark = parser._parse_keybinding(DEFAULT_KEYMAP["navigate.next_bookmark"])
    assert support == (wx.ACCEL_CTRL | wx.ACCEL_ALT, wx.WXK_F2)
    assert bookmark == (0, wx.WXK_F2)
