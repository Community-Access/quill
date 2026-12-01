"""Cast context menus bind their rows on the menu, not on the long-lived frame (#3809).

Binding on the frame added a new handler per popup that nothing ever removed,
so every right-click left a closure (and the row it captured) alive and, with
recycled ids, a stale handler waiting to fire the wrong command.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import quill.ui.podcasts as podcasts

_FILES = (
    "add_podcast_actions.py",
    "chapter_list_window.py",
    "clips_window.py",
    "feed_check_dialog.py",
)


@pytest.mark.parametrize("name", _FILES)
def test_menu_rows_are_not_bound_on_the_frame(name: str) -> None:
    text = (Path(podcasts.__file__).parent / name).read_text(encoding="utf-8")
    assert not re.search(r"frame\.Bind\(\s*wx\.EVT_MENU", text)
    assert re.search(r"menu\.Bind\(\s*wx\.EVT_MENU", text)
