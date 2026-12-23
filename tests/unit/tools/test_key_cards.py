"""GATE-KEYCARD: every app's key card is generated from its keys, never written (#2217).

``quill/tools/build_key_cards.py`` makes ``standalone/<app>/docs/key-card.md``
from the curated rows in ``quill/tools/key_cards.json`` and the keys the app
itself binds (``APP_KEYMAPS``, or its own ``"&Label<TAB>Key"`` menu strings).
A key that moves, or a row that disappears, fails here until the cards are
regenerated -- the GATE-KEYREF discipline, applied to the one-page summary.
The rendered HTML is checked too, because the HTML is what Help > Key Card
opens and what the site serves.
"""

from __future__ import annotations

import html
import re

import pytest

from quill.tools import build_key_cards


@pytest.fixture(scope="module")
def cards() -> list[build_key_cards.AppCard]:
    return build_key_cards.cards()


def test_the_committed_cards_match_the_keys(cards: list[build_key_cards.AppCard]) -> None:
    stale = [
        card.path.name + f" ({card.app})"
        for card in cards
        if not card.path.is_file()
        or card.path.read_text(encoding="utf-8") != build_key_cards.render_markdown(card)
    ]
    assert stale == [], (
        f"key cards have drifted: {stale}. "
        "Regenerate with: python -m quill.tools.build_key_cards --render"
    )


def test_every_app_in_scope_has_a_card(cards: list[build_key_cards.AppCard]) -> None:
    """The owner's scope (2026-12-22): nine apps and the launcher; the editors are held."""
    assert {card.app for card in cards} == {
        "radio",
        "cast",
        "studio",
        "player",
        "weather",
        "inkwell",
        "converter",
        "transcribe",
        "scan",
        "quillville",
    }


def test_a_card_is_one_page(cards: list[build_key_cards.AppCard]) -> None:
    for card in cards:
        count = sum(len(rows) for _title, rows in card.groups)
        assert 0 < count <= build_key_cards.MAX_KEYS, (card.app, count)
        assert all(rows for _title, rows in card.groups), card.app


def test_every_card_teaches_its_own_key_card_row(cards: list[build_key_cards.AppCard]) -> None:
    from quill.ui.key_card import KEY_CARD_KEY

    for card in cards:
        keys = {row.key: row.action for _title, rows in card.groups for row in rows}
        # "Quick Key Card" in QUILL Cast, where K is another row's (wv.md Q18).
        assert keys.get(KEY_CARD_KEY, "").lower() in ("key card", "quick key card"), card.app


def test_the_shape_is_one_heading_task_groups_and_two_column_tables(
    cards: list[build_key_cards.AppCard],
) -> None:
    for card in cards:
        text = build_key_cards.render_markdown(card)
        assert len(re.findall(r"^# ", text, re.M)) == 1, card.app
        assert text.count("| Key | Action |") == len(card.groups), card.app
        assert "## More keys" in text and "](userguide.html)" in text, card.app


def test_the_rendered_html_is_the_current_card(cards: list[build_key_cards.AppCard]) -> None:
    """An edited card that was not re-rendered opens as the old one."""
    for card in cards:
        page = card.path.with_suffix(".html")
        assert page.is_file() and card.path.with_suffix(".epub").is_file(), card.app
        # Pandoc's +smart typography: curly apostrophes and real ellipses.
        shown = html.unescape(page.read_text(encoding="utf-8"))
        shown = shown.replace("’", "'").replace("…", "...")
        missing = [
            f"{row.key} {row.action}"
            for _title, rows in card.groups
            for row in rows
            if f"<strong>{row.key}</strong>" not in shown or row.action not in shown
        ]
        assert missing == [], f"{card.app}: re-render with --render: {missing}"


def test_a_row_the_app_no_longer_has_fails_the_build() -> None:
    spec = {
        "name": "Quill Radio",
        "folder": "radio",
        "modules": ["quill/apps/radio_help_docs.py"],
        "intro": "",
        "groups": [{"title": "Help", "rows": ["User Guide", "No Such Row", "radio.no_such"]}],
    }
    with pytest.raises(build_key_cards.KeyCardError) as raised:
        build_key_cards.build_card("radio", spec)
    assert "No Such Row" in str(raised.value) and "radio.no_such" in str(raised.value)


def test_the_check_mode_is_clean() -> None:
    assert build_key_cards.main(["--check"]) == 0
