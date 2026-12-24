"""QUILL Player before anything is open (FUX-09).

The Now Playing line names the two commands that begin, with their keys, and
focus lands on it while nothing is open -- not on the Volume slider, which is
where it fell when every transport button was greyed.
"""

from __future__ import annotations

from pathlib import Path

import pytest

wx = pytest.importorskip("wx")


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app):
    from quill.apps.player import QuillMediaPlayerFrame

    frame = QuillMediaPlayerFrame()
    try:
        yield frame
    finally:
        # The window's own close path stops every clock it started (player_close).
        frame.frame.Close(force=True)


def test_a_line_before_the_deck_names_what_begins_and_its_keys(player) -> None:
    line = player._first_task_line
    assert line.shown
    assert line.text == (
        "Nothing is open yet. Open File (Ctrl+O) plays a file, or Open Folder as Book "
        "(Shift+L) plays a folder in order."
    )
    assert player._now_playing.GetValue() == "Nothing open."
    # first in the Tab order: made before the Deck, one Shift+Tab from it
    children = list(player._deck.GetParent().GetChildren())
    assert children.index(line.ctrl) < children.index(player._deck)


def test_focus_starts_on_the_deck_even_while_nothing_is_open(player, monkeypatch) -> None:
    """The Deck is home (owner, 2026-12-23), and its name says what begins."""
    focused: list[str] = []
    monkeypatch.setattr(player._first_task_line.ctrl, "SetFocus", lambda: focused.append("line"))
    monkeypatch.setattr(player._deck, "SetFocus", lambda: focused.append("deck"))
    player._focus_initial_control()
    assert focused == ["deck"]
    assert player._first_task_line.text in player._deck.describe()[0]


def test_focus_goes_to_the_deck_once_something_is_open(player, monkeypatch) -> None:
    """QUILL Player 2.0 opens on the Deck, which is the player (player.md 3.1)."""
    player._now_playing.SetValue("Garden notes")  # what opening a file does
    assert not player._first_task_line.shown
    focused: list[str] = []
    monkeypatch.setattr(player._first_task_line.ctrl, "SetFocus", lambda: focused.append("line"))
    monkeypatch.setattr(player._deck, "SetFocus", lambda: focused.append("deck"))
    player._focus_initial_control()
    assert focused == ["deck"]
