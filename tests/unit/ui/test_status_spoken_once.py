"""A command's result is handed to the announcer once, not twice (#3835 rows 5, 8).

``_set_status`` already speaks (it ends in ``announce``, whose handler is the
frame's ``_announce``), and ``_announce`` already writes the status bar. Calling
both with the same sentence -- or ``_set_status`` followed by the module-level
``announce`` -- put every Format result, every document switch and the Speak
Title / Full Path / Status Summary commands through the speech channel twice.
Speech has no dedupe window (``quill.core.announce.policy.DEDUPE_SECONDS``), so
the listener heard each one twice.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest


def _recording_host(**extra: object) -> SimpleNamespace:
    host = SimpleNamespace(spoken=[], **extra)
    host._announce = lambda message, **_kw: host.spoken.append(("announce", message))
    host._set_status = lambda message: host.spoken.append(("status", message))
    return host


@pytest.fixture
def module_announce(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    import quill.ui.main_frame_format_codes as format_codes

    calls: list[str] = []
    monkeypatch.setattr(format_codes, "announce", calls.append)
    return calls


def test_toggle_formatting_on_move_speaks_once(
    module_announce: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.settings as settings_module
    from quill.ui.main_frame_format_codes import FormatCodesMixin

    monkeypatch.setattr(settings_module, "save_settings", lambda _s: None)
    host = _recording_host(settings=SimpleNamespace(announce_formatting_on_move=False))
    FormatCodesMixin.toggle_announce_formatting_on_move(host)  # type: ignore[arg-type]

    assert len(host.spoken) + len(module_announce) == 1


def test_describe_formatting_speaks_once(module_announce: list[str]) -> None:
    from quill.ui.main_frame_format_codes import FormatCodesMixin

    host = _recording_host(describe_caret_formatting_rich=lambda: "Arial, 14 point, bold")
    FormatCodesMixin.describe_formatting_at_cursor(host)  # type: ignore[arg-type]

    assert len(host.spoken) + len(module_announce) == 1


@pytest.mark.parametrize(
    "command", ["speak_window_title", "speak_full_path", "speak_status_summary"]
)
def test_speak_commands_speak_once(command: str) -> None:
    from quill.ui.main_frame import MainFrame

    host = _recording_host(
        frame=SimpleNamespace(GetTitle=lambda: "notes.txt - QUILL"),
        document=SimpleNamespace(
            name="notes.txt", path=Path("C:/tmp/notes.txt"), modified=False, encoding="UTF-8"
        ),
    )
    getattr(MainFrame, command)(host)

    assert len(host.spoken) == 1


def test_switch_document_with_one_tab_speaks_once() -> None:
    from quill.ui.main_frame import MainFrame

    host = _recording_host(_document_tabs=[object()])
    MainFrame._switch_document(host, False)  # type: ignore[arg-type]

    assert len(host.spoken) == 1


def test_braille_say_speaks_once() -> None:
    from quill.ui.main_frame_braille import BrailleCommandsMixin

    host = _recording_host()
    BrailleCommandsMixin._say(host, "Braille page 3 of 9.")  # type: ignore[arg-type]

    assert host.spoken == [("announce", "Braille page 3 of 9.")]
