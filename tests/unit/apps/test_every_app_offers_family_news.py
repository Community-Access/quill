"""Every app in the family has Help > Family News (qv.md, Jeff's answer to Q-N2).

A source-level check, as ``test_every_app_offers_support`` is: the failure
worth catching is a new app, or a rebuilt Help menu, quietly shipping without
the row. What the row opens is tested in ``tests/unit/ui/test_family_news.py``;
QUILL Lite's handler is called below, because GATE-LITE-COVER counts calls.
"""

from __future__ import annotations

from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[3]

#: Each app, the file its Help menu is built in, and the key it hears messages as.
_SITES: tuple[tuple[str, str, str], ...] = (
    ("quill/apps/quillville_menus.py", 'app_key="quillville"', "QuillVille"),
    ("quill/apps/radio_menu_bar.py", 'app_key="radio"', "Quill Radio"),
    ("quill/apps/podcasts_menu.py", 'app_key="cast"', "QUILL Cast"),
    ("quill/apps/weather.py", 'app_key="weather"', "Quill Weather"),
    ("quill/apps/converter_menu.py", 'app_key="converter"', "Quill Converter"),
    ("quill/apps/inkwell.py", 'app_key="inkwell"', "Quill Inkwell"),
    ("quill/apps/player_menus.py", 'app_key="player"', "QUILL Player"),
    ("quill/apps/studio.py", 'app_key="studio"', "Audio Studio"),
    ("quill/apps/transcribe_menus.py", 'app_key="transcribe"', "QUILL Transcribe"),
    ("quill/apps/social/ui/frame_menu.py", 'app_key="social"', "QUILL Social"),
    ("quill/apps/beacon/help_docs.py", 'app_key="beacon"', "QuillBeacon"),
    ("quill/apps/scan_help_commands.py", 'app_key="quillscan"', "QUILL Scan"),
    ("quill/apps/capture.py", 'app_key="capture"', "QUILL Capture"),
    ("quill/apps/quillgithub.py", 'app_key="quillgithub"', "QUILL GitHub"),
    ("quill/apps/quillpress.py", 'app_key="quillpress"', "QUILL Press"),
    ("quill/apps/lite_window_commands.py", 'app_key="quilllite"', "QUILL Lite"),
    ("quill/ui/main_frame_diagnostics.py", 'app_key="quill"', "QUILL"),
)


@pytest.mark.parametrize(("path", "needle", "app"), _SITES, ids=[s[2] for s in _SITES])
def test_the_app_offers_family_news_as_itself(path: str, needle: str, app: str) -> None:
    assert needle in (_ROOT / path).read_text(encoding="utf-8"), f"{app} has no Family News"


def test_every_catalogue_app_is_accounted_for() -> None:
    """A new app in the town fails this until its Help menu has the row."""
    from quill.core.quillville.builtin import builtin_catalogue
    from quill.core.release_catalog_external import EXTERNAL_PRODUCTS

    keys = {app.key for app in builtin_catalogue().apps}
    covered = {needle.split('"')[1] for _path, needle, _app in _SITES}
    # Apps whose code lives in their own repository (release_catalog_external)
    # build their Help menu there, out of this scan's sight; their Family News
    # row is a follow-up in that repository, named here so it stays visible.
    outside = {"perspectivemeetings"}
    assert outside == {product.key for product in EXTERNAL_PRODUCTS}, "update the outside list"
    assert keys - outside <= covered, sorted(keys - outside - covered)


def test_both_editors_share_the_command_and_the_key() -> None:
    """QUILL Lite may never be ahead of QUILL: one key, one parity row."""
    from quill.core.keymap import DEFAULT_KEYMAP
    from quill.core.lite.commands import COMMANDS
    from quill.core.lite.parity import COMMAND_EQUIVALENTS
    from quill.ui.family_news import FAMILY_NEWS_KEY

    assert DEFAULT_KEYMAP["help.family_news"] == FAMILY_NEWS_KEY
    row = next(row for row in COMMANDS if row[3] == "cmd_family_news")
    assert row[2] == FAMILY_NEWS_KEY
    assert COMMAND_EQUIVALENTS["cmd_family_news"] == "help.family_news"


def test_lite_family_news_opens_as_quill_lite(lite_window, monkeypatch) -> None:
    calls: list[tuple[object, dict]] = []
    monkeypatch.setattr(
        "quill.ui.family_news.open_family_news",
        lambda host, **kwargs: calls.append((host, kwargs)),
    )
    win = lite_window("hello")
    (lambda w: w.cmd_family_news())(win)
    assert calls == [(win, {"app_key": "quilllite"})]
