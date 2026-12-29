"""Copy Path and Copy Web Address, and their keys on the Keys page (IW-SEL-4).

The Shell and UI Automation are replaced by fakes: the tests decide what
Explorer has focused and which edit boxes a browser exposes, and check what
reaches the clipboard and what is said.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.platform.windows import focused_location


class FakeShellWindow:
    def __init__(self, hwnd: int, focused: str | None, folder: str) -> None:
        self.HWND = hwnd
        item = SimpleNamespace(Path=focused) if focused else None
        self.Document = SimpleNamespace(
            FocusedItem=item, Folder=SimpleNamespace(Self=SimpleNamespace(Path=folder))
        )


class FakeShell:
    def __init__(self, *windows: FakeShellWindow) -> None:
        self._windows = windows

    def Windows(self) -> tuple[FakeShellWindow, ...]:  # noqa: N802 - the COM name
        return self._windows


def test_the_focused_explorer_item_or_its_folder_is_the_path() -> None:
    shell = FakeShell(
        FakeShellWindow(10, None, "C:\\Other"),
        FakeShellWindow(42, "C:\\Users\\ana\\Downloads\\report.pdf", "C:\\Users\\ana\\Downloads"),
        FakeShellWindow(7, None, "D:\\Music"),
    )
    assert focused_location.explorer_item_path(42, shell) == "C:\\Users\\ana\\Downloads\\report.pdf"
    assert focused_location.explorer_item_path(7, shell) == "D:\\Music"
    assert focused_location.explorer_item_path(99, shell) is None


def test_the_address_bar_is_found_by_name_and_given_its_scheme() -> None:
    pick = focused_location.address_from_candidates
    assert pick([("Search", "cats"), ("Address and search bar", "quillforall.org/docs")]) == (
        "https://quillforall.org/docs"
    )
    assert pick([("Search or enter address", "https://e.org/a b")]) == "https://e.org/a b"
    assert pick([("Comment", "hello there"), ("", "https://e.org/x")]) == "https://e.org/x"
    assert pick([("Comment", "hello there")]) is None
    assert focused_location.with_scheme("about:blank") == "about:blank"


@pytest.fixture
def host(monkeypatch: pytest.MonkeyPatch) -> Any:
    from quill.apps.inkwell_location import InkwellLocationMixin
    from quill.ui import say_commands

    copied: list[str] = []
    monkeypatch.setattr(
        say_commands, "set_clipboard_text", lambda text: copied.append(text) or True
    )

    class Host(InkwellLocationMixin):
        def __init__(self) -> None:
            self.said: list[str] = []
            self.copied = copied
            self.front = SimpleNamespace(hwnd=42, window_class="CabinetWClass")

        def _announce(self, message: str) -> None:
            self.said.append(message)

        def _front_window(self) -> Any:
            return self.front

    return Host()


def test_copy_path_copies_and_says_it_and_refuses_outside_explorer(
    host: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(focused_location, "explorer_item_path", lambda hwnd: "C:\\a\\b.txt")
    host.copy_focused_path()
    assert host.copied == ["C:\\a\\b.txt"]
    assert host.said[-1] == "Copied the path: C:\\a\\b.txt"
    host.front = SimpleNamespace(hwnd=5, window_class="Notepad")
    host.copy_focused_path()
    assert host.copied == ["C:\\a\\b.txt"]
    assert host.said[-1].startswith("Copy Path works in File Explorer")


def test_copy_web_address_copies_the_address_or_says_there_is_none(
    host: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    answers = iter(["https://quillforall.org/", None])
    monkeypatch.setattr(focused_location, "browser_address", lambda hwnd: next(answers))
    host.copy_web_address()
    assert host.said[-1] == "Copied the web address: https://quillforall.org/"
    host.copy_web_address()
    assert host.said[-1].startswith("Copy Web Address works in a web browser")


def test_the_two_keys_are_settings_that_load_and_save(tmp_path: Path) -> None:
    from quill.core.expansion.settings import load_settings, save_settings

    settings = load_settings(tmp_path)
    assert settings.copy_path_hotkey == "" and settings.copy_address_hotkey == ""
    settings.copy_path_hotkey = "Ctrl+Alt+Shift+P"
    save_settings(tmp_path, settings)
    assert load_settings(tmp_path).copy_path_hotkey == "Ctrl+Alt+Shift+P"


def test_the_keys_page_rows_have_their_own_access_keys() -> None:
    from quill.apps.inkwell_keys import _KEYS, KEY_ROWS

    letters = [label.split("&", 1)[1][0].lower() for _f, label, _w, _d in KEY_ROWS]
    assert len(letters) == len(set(letters))
    assert _KEYS["copy_path_hotkey"][4] == "copy_focused_path"
    assert _KEYS["copy_address_hotkey"][4] == "copy_web_address"
