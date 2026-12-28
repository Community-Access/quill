"""The keys an expansion may press, as the injector presses them (IW-TPL-15)."""

from __future__ import annotations

import pytest

from quill.core.expansion.keys import KEY_NAMES
from quill.platform.windows import text_injector
from quill.platform.windows.text_injector import EXPANSION_KEY_VKS, key_press_sequence

_TAB, _SHIFT, _CTRL = 0x09, 0x10, 0x11


def test_every_key_the_template_language_allows_can_be_pressed() -> None:
    assert set(KEY_NAMES.values()) == set(EXPANSION_KEY_VKS)


def test_a_key_alone_is_down_then_up() -> None:
    assert key_press_sequence("Tab") == [(_TAB, False), (_TAB, True)]


def test_modifiers_are_held_around_the_key_and_always_let_go() -> None:
    assert key_press_sequence("Tab", ("Ctrl", "Shift")) == [
        (_CTRL, False),
        (_SHIFT, False),
        (_TAB, False),
        (_TAB, True),
        (_SHIFT, True),
        (_CTRL, True),
    ]


@pytest.mark.parametrize(("key", "modifiers"), [("F4", ()), ("Tab", ("Alt",)), ("Tab", ("Win",))])
def test_anything_else_is_never_pressed(
    monkeypatch: pytest.MonkeyPatch, key: str, modifiers: tuple[str, ...]
) -> None:
    sent: list[object] = []
    monkeypatch.setattr(text_injector, "_send", sent.append)
    assert key_press_sequence(key, modifiers) == []
    result = text_injector.send_key_checked(key, modifiers)
    assert not result.complete
    assert sent == []
