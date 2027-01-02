"""QUILL Lite's Help > Open User Guide, as the menu runs it."""

from __future__ import annotations

import pytest

pytest.importorskip("wx")

from quill.ui import guide_opener  # noqa: E402


@pytest.fixture
def opened(monkeypatch) -> list[str]:
    urls: list[str] = []
    monkeypatch.setattr(guide_opener.webbrowser, "open", lambda url: urls.append(url) or True)
    return urls


def test_open_user_guide_renders_quill_lites_guide(lite_window, monkeypatch, tmp_path, opened):
    monkeypatch.setenv("QUILL_LITE_DATA_DIR", str(tmp_path / "data"))
    source = tmp_path / "docs" / "userguide.md"
    source.parent.mkdir()
    source.write_text("# QUILL Lite User Guide\n\nHello.\n", encoding="utf-8")
    asked: list[tuple[str, str]] = []

    def fake_find(product, guide, **_kw):
        asked.append((product, guide))
        return source

    monkeypatch.setattr(guide_opener, "find_guide", fake_find)
    win = lite_window("text")
    win.cmd_user_guide()
    assert asked == [("quilllite", "user")]
    assert opened == [(tmp_path / "data" / "user-guide" / "userguide.html").as_uri()]
    assert win.app.voice.said[-1] == "Opened user guide in browser"


def test_open_user_guide_opens_the_website_when_there_is_none(
    lite_window, monkeypatch, opened
) -> None:
    monkeypatch.setattr(guide_opener, "find_guide", lambda *_a, **_k: None)
    win = lite_window("text")
    win.cmd_user_guide()
    assert opened == ["https://quillforall.org/docs/quilllite-userguide.html"]
    assert "is not in this copy, so it opened online" in win.app.voice.said[-1]


def test_user_guide_is_on_the_help_menu_with_quills_key() -> None:
    from quill.core.keymap import DEFAULT_KEYMAP
    from quill.core.lite.commands_help import HELP_ROWS
    from quill.core.lite.parity import COMMAND_EQUIVALENTS

    rows = {handler: (label, key) for _menu, label, key, handler, _kind in HELP_ROWS}
    assert rows["cmd_user_guide"] == ("&Open User Guide", "Ctrl+Shift+F1")
    assert DEFAULT_KEYMAP[COMMAND_EQUIVALENTS["cmd_user_guide"]] == "Ctrl+Shift+F1"


def test_the_empty_window_reaches_the_user_guide() -> None:
    from quill.apps.lite_shell_menu import NO_DOCUMENT_COMMANDS

    assert "cmd_user_guide" in NO_DOCUMENT_COMMANDS


def test_lite_startup_does_not_register_removed_github_guide() -> None:
    from pathlib import Path

    source = Path(__file__).resolve().parents[3] / "quill" / "apps" / "lite.py"
    text = source.read_text(encoding="utf-8")
    assert "register_lite_github_guide_help" not in text
