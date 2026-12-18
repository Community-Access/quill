"""Cast context menus never claim one access key twice (accessibility family #3809).

A key claimed twice means one of the pair silently never fires, and nothing
announces the loss.
"""

from __future__ import annotations

import pytest

from quill.core.menu_text import unique_access_keys
from quill.ui.menu_routes import mnemonic_of
from quill.ui.podcasts.context_menus import place_menu_rows


def _letters(labels: list[str]) -> list[str]:
    return [mnemonic_of(label.partition("\t")[0]) for label in labels if label]


def test_the_first_claimant_keeps_its_key_and_a_later_one_moves() -> None:
    out = unique_access_keys(["&Pause", "Move &Up\tAlt+Shift+Up", "Choose Col&umns...", "&Places"])
    assert out[0] == "&Pause" and out[1].endswith("\tAlt+Shift+Up")
    letters = _letters(out)
    assert len(letters) == len(set(letters))


def test_a_label_with_no_free_letter_gives_its_key_up() -> None:
    assert unique_access_keys(["&A", "&Aa"]) == ["&A", "Aa"]


def test_separators_and_literal_ampersands_are_left_alone() -> None:
    out = unique_access_keys(["&Open", "", "R&&D &Open"])
    assert out[1] == "" and "R&&D" in out[2]
    assert mnemonic_of(out[2]) != "O"


def test_podcast_manager_dialog_has_distinct_composed_mnemonics() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    phase4 = (root / "quill/ui/podcasts/manager_phase4.py").read_text(encoding="utf-8")
    manager = (root / "quill/ui/podcasts/manager_dialog.py").read_text(encoding="utf-8")
    assert 'label="Epi&sodes:"' in phase4
    assert 'label="Fi&nd:"' in phase4
    assert 'label="Search Ever&ywhere..."' in phase4
    assert 'label="&New Folder..."' in manager
    assert 'label="&Import OPML..."' in manager


def test_episode_and_podcast_row_menus_reletter_collisions() -> None:
    episode = unique_access_keys(["&Play", "Mark as &Played"])
    show = unique_access_keys(["Episode &Filters...", "Un&follow"])
    assert len(_letters(episode)) == len(set(_letters(episode))), episode
    assert len(_letters(show)) == len(set(_letters(show))), show


@pytest.mark.parametrize(
    "place",
    [
        "inbox",
        "new_episodes",
        "queue",
        "downloads",
        "podcasts",
        "playlists",
        "notifications",
        "recently_expired",
        "continue_listening",
        "personal_audio",
    ],
)
def test_every_place_menu_has_distinct_access_keys(place: str) -> None:
    host = _AnyHost()
    labels = [label for label, _run in place_menu_rows(host, place)]
    letters = _letters(labels)
    assert len(letters) == len(set(letters)), labels


class _AnyHost:
    def __getattr__(self, name: str):
        return lambda *a, **k: None
