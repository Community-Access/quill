"""Help > Make a Key Card... (PRD D15, GH-R-115; tracker #4719 row #2217)."""

from __future__ import annotations

from pathlib import Path

from quill.core.github.workbench_window_menu import WINDOW_MENU, WORKBENCH_KEYS
from quill.core.workbench.menus import all_rows
from quill.tools import build_github_key_card as card
from quill.ui.github_workbench_development import DEVELOPMENT_VERBS
from quill.ui.github_workbench_key_card import GitHubWorkbenchKeyCardMixin


class _Window(GitHubWorkbenchKeyCardMixin):
    def __init__(self, target: Path | None) -> None:
        self.target = target
        self.said: list[str] = []

    def _say(self, text: str) -> None:
        self.said.append(text)

    def _key_card_target(self) -> Path | None:
        return self.target


def test_the_command_is_a_menu_row_with_a_key_and_a_verb() -> None:
    rows = {row.command_id: row for _spec, row in all_rows(WINDOW_MENU)}
    row = rows["github.workbench.make_key_card"]
    assert row.key == "Alt+Shift+F2" and "&Make a Key Card" in row.label
    assert WORKBENCH_KEYS["github.workbench.make_key_card"] == "Alt+Shift+F2"
    assert "make_key_card" in DEVELOPMENT_VERBS


def test_it_writes_the_print_card_and_the_braille_file_and_says_where(tmp_path: Path) -> None:
    window = _Window(tmp_path / "mine" / "keys.html")
    window._do_make_key_card(None, None)
    page = tmp_path / "mine" / "keys.html"
    braille = tmp_path / "mine" / "keys-braille-ready.txt"
    assert page.read_text(encoding="utf-8") == card.render_html()
    assert braille.read_text(encoding="ascii") == card.render_braille()
    assert "Alt+Shift+F2" in page.read_text(encoding="utf-8")  # the new row is on the card
    assert "keys.html" in window.said[0] and "keys-braille-ready.txt" in window.said[0]


def test_cancel_writes_nothing(tmp_path: Path) -> None:
    window = _Window(None)
    window._do_make_key_card(None, None)
    assert window.said == [] and list(tmp_path.iterdir()) == []


def test_a_folder_that_cannot_be_written_is_said_not_raised(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    window = _Window(blocker / "keys.html")  # a file where a folder must be
    window._do_make_key_card(None, None)
    assert window.said and window.said[0].startswith("Could not make the key card")


def test_fits_everywhere() -> None:
    assert _Window(None)._fits_make_key_card(None) is True
