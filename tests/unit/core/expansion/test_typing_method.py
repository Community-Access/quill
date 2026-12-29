"""The typing method, chosen per screen reader and per program (IW-SR-2)."""

from __future__ import annotations

import pytest

from quill.core.expansion import typing_method as tm
from quill.core.expansion.typing_method import TypingMethod, typing_method


def test_every_reader_sr_detect_names_has_a_method() -> None:
    from quill.platform.windows.sr_detect import _KNOWN_SCREEN_READERS

    for name in [*_KNOWN_SCREEN_READERS.values(), "none"]:
        assert name in tm.READER_METHODS
    assert typing_method("JAWS") is TypingMethod.KEYS  # the one field result (2026-10-12)
    assert typing_method("Some new reader") is TypingMethod.KEYS


def test_a_program_override_wins_for_its_reader_then_for_any(monkeypatch) -> None:
    monkeypatch.setattr(
        tm,
        "PROGRAM_OVERRIDES",
        {
            ("NVDA", "slack.exe"): TypingMethod.UNICODE,
            ("*", "javaw.exe"): TypingMethod.UNICODE,
        },
    )
    assert typing_method("NVDA", "Slack.exe") is TypingMethod.UNICODE
    assert typing_method("JAWS", "slack.exe") is TypingMethod.KEYS
    assert typing_method("JAWS", "javaw.exe") is TypingMethod.UNICODE
    assert typing_method("NVDA", "") is TypingMethod.KEYS


@pytest.mark.parametrize(("method", "unicode_only"), [("keys", False), ("unicode", True)])
def test_the_injector_types_the_way_it_is_told(monkeypatch, method, unicode_only) -> None:
    from quill.platform.windows import text_injector

    seen: list[str] = []
    monkeypatch.setattr(text_injector, "_unicode_inputs", lambda t: seen.append("u") or [])
    monkeypatch.setattr(text_injector, "_target_layout", lambda: (_ for _ in ()).throw(OSError()))
    text_injector._text_inputs("a", method)
    assert seen == ["u"]  # keys fell back to Unicode only because no layout answered
    seen.clear()
    monkeypatch.setattr(text_injector, "_target_layout", lambda: 0)
    monkeypatch.setattr(text_injector, "_layout_key", lambda *_a: [])
    text_injector._text_inputs("a", method)
    assert (seen == ["u"]) is unicode_only


def test_the_runtime_types_with_the_chosen_method(monkeypatch) -> None:
    from quill.platform.windows import sr_detect, text_injector

    monkeypatch.setattr(sr_detect, "cached_screen_reader_name", lambda: "NVDA")
    monkeypatch.setattr(tm, "PROGRAM_OVERRIDES", {("NVDA", "notepad.exe"): TypingMethod.UNICODE})

    class Window:
        process_name = "notepad.exe"

    import quill.platform.windows.foreground as fg

    monkeypatch.setattr(fg, "foreground_window_info", lambda: Window())
    asked: list[str] = []
    monkeypatch.setattr(
        text_injector, "send_text_checked", lambda text, method="keys": asked.append(method)
    )
    text_injector.send_text_as_chosen("x")
    assert asked == ["unicode"]
