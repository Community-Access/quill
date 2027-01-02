"""Help > Key Card in every QuillVille app opens that app's own card (#2217).

Each app is built for real over an empty data folder, the way its GATE-DOCMENU
test builds it, and the Help menu's Key Card row is pressed the way a menu
press arrives: an ``EVT_MENU`` for the row's id. The browser is a recorder.
The assertions are the behaviour a listener depends on:

- the row is on the Help menu, on Alt+Shift+/ (the editors' Key Cheat Sheet
  alias, one key for the whole family), shown in its label;
- pressing it opens *this* app's ``docs/key-card.html``, the generated card,
  and says nothing, because the browser taking focus is what the screen reader
  announces (GATE-13);
- a card that is not there is said plainly instead of failing silently.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from quill.ui import key_card
from tests.unit.apps.cast_menu_rows import every_menu
from tests.unit.apps.test_scan_menus import window  # noqa: F401 - the Scan fixture
from tests.unit.docs._app_menu_bar import real_app_shell

wx = pytest.importorskip("wx")

_ROOT = Path(__file__).resolve().parents[3]


class _Browser:
    def __init__(self) -> None:
        self.opened: list[str] = []

    def __call__(self, url: str, *_args: Any, **_kwargs: Any) -> bool:
        self.opened.append(url)
        return True


@pytest.fixture
def browser(monkeypatch: pytest.MonkeyPatch) -> _Browser:
    recorder = _Browser()
    monkeypatch.setattr(key_card.webbrowser, "open", recorder)
    monkeypatch.setattr(wx, "LaunchDefaultBrowser", recorder)
    return recorder


def _key_card_item(frame: Any) -> Any:
    bar = frame.GetMenuBar()
    help_menu = bar.GetMenu(bar.FindMenu("Help"))
    # Cast keeps its card in Help > Keyboard Help.
    rows = [
        item
        for menu in every_menu(help_menu)
        for item in menu.GetMenuItems()
        if not item.IsSeparator()
    ]
    found = [
        item
        for item in rows
        # QUILL Cast's row is "Quick Key Card": every letter of "Key Card" is
        # another row's on its Help menu (wv.md Q18, podcasts_menu.py).
        if item.GetItemLabelText().replace("...", "").strip().lower()
        in ("key card", "quick key card")
    ]
    assert len(found) == 1, [item.GetItemLabel() for item in rows]
    return found[0]


def _press(frame: Any, item: Any) -> None:
    event = wx.CommandEvent(wx.wxEVT_MENU, item.GetId())
    event.SetEventObject(frame)
    frame.GetEventHandler().ProcessEvent(event)


def _assert_opens_its_card(frame: Any, said: list[str], browser: _Browser, folder: str) -> None:
    item = _key_card_item(frame)
    assert item.GetItemLabel().split("\t")[1] == key_card.KEY_CARD_KEY
    _press(frame, item)
    card = _ROOT / "standalone" / folder / "docs" / "key-card.html"
    assert browser.opened == [card.as_uri()]
    assert card.is_file()
    assert said == [], "the browser opening is the screen reader's to announce"


@pytest.fixture
def no_card_beside_the_exe(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Only the checkout's card is found, wherever the test's Python lives."""
    monkeypatch.setattr("quill.core.app_folders.app_folders", lambda **_k: [tmp_path])


@pytest.mark.parametrize(
    ("module", "cls", "folder"),
    [
        ("quill.apps.player", "QuillMediaPlayerFrame", "player"),
        ("quill.apps.studio", "StudioAppFrame", "studio"),
        ("quill.apps.transcribe", "QuillTranscribeFrame", "transcribe"),
        ("quill.apps.quillville", "QuillVilleFrame", "quillville"),
    ],
)
def test_shell_apps_open_their_own_card(
    module: str,
    cls: str,
    folder: str,
    quill_data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
    browser: _Browser,
    no_card_beside_the_exe: None,
) -> None:
    with real_app_shell(monkeypatch, request, module, cls) as shell:
        said: list[str] = []
        monkeypatch.setattr(shell, "_announce", lambda text, *_a, **_k: said.append(text))
        _assert_opens_its_card(shell.frame, said, browser, folder)


@pytest.fixture
def radio(
    quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> Iterator[Any]:
    with real_app_shell(monkeypatch, request, "quill.apps.radio", "RadioAppFrame") as shell:
        yield shell
        shell._radio_shutdown()


def test_radio_opens_its_card(
    radio: Any, monkeypatch: pytest.MonkeyPatch, browser: _Browser, no_card_beside_the_exe: None
) -> None:
    said: list[str] = []
    monkeypatch.setattr(radio, "_announce", lambda text, *_a, **_k: said.append(text))
    _assert_opens_its_card(radio.frame, said, browser, "radio")


@pytest.fixture
def cast_frame(
    quill_data_dir: Path, wx_app: Any, quiet_cast_startup: None, close_cast: Any
) -> Iterator[Any]:
    from quill.apps.podcasts import PodcastsAppFrame
    from quill.ui.dialog_contract import set_transition_announcement_policy

    frame = PodcastsAppFrame()
    try:
        yield frame
    finally:
        set_transition_announcement_policy(None)
        close_cast(frame)


def test_cast_opens_its_card(
    cast_frame: Any,
    monkeypatch: pytest.MonkeyPatch,
    browser: _Browser,
    no_card_beside_the_exe: None,
) -> None:
    said: list[str] = []
    monkeypatch.setattr(cast_frame, "_announce", lambda text, *_a, **_k: said.append(text))
    _assert_opens_its_card(cast_frame.frame, said, browser, "cast")


@pytest.mark.parametrize(
    ("module", "cls", "folder"),
    [
        ("quill.apps.weather", "WeatherAppFrame", "weather"),
        ("quill.apps.inkwell", "QuillInkwellFrame", "inkwell"),
        ("quill.apps.converter", "QuillConverterFrame", "converter"),
    ],
)
def test_safe_mode_apps_open_their_own_card(
    module: str,
    cls: str,
    folder: str,
    quill_data_dir: Path,
    wx_session_app: Any,
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
    browser: _Browser,
    no_card_beside_the_exe: None,
) -> None:
    import importlib

    from tests.unit.docs._app_menu_bar import _stop_timers

    frame = getattr(importlib.import_module(module), cls)(safe_mode=True)
    try:
        said: list[str] = []
        monkeypatch.setattr(frame, "_announce", lambda text, *_a, **_k: said.append(text))
        _assert_opens_its_card(frame.frame, said, browser, folder)
    finally:
        _stop_timers(request)
        shutdown = getattr(frame, "_weather_app_shutdown", None)
        if shutdown is not None:
            shutdown()


@pytest.fixture
def scan_window(window: Any) -> Any:  # noqa: F811 - the imported fixture, requested
    """QUILL Scan's real menu bar on a window that owns no scanner."""
    return window


def test_scan_opens_its_card(scan_window: Any, browser: _Browser) -> None:
    _assert_opens_its_card(scan_window, scan_window.said, browser, "quillscan")


def test_scan_opens_the_web_card_when_it_has_none(
    scan_window: Any, browser: _Browser, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(type(scan_window), "_docs_folder", staticmethod(lambda: tmp_path))
    _press(scan_window, _key_card_item(scan_window))
    assert browser.opened == ["https://quillforall.org/docs/quillscan-key-card.html"]
    assert scan_window.said == [
        "The QUILL Scan key card is not in this copy, so it opened online in your browser"
    ]


def test_a_missing_card_opens_online_and_says_so(tmp_path: Path, browser: _Browser) -> None:
    said: list[str] = []
    opened = key_card.open_key_card(
        [tmp_path / "docs" / "key-card.html"],
        app_name="Quill Radio",
        standalone_folder="radio",
        announce=said.append,
    )
    assert opened is None
    assert browser.opened == ["https://quillforall.org/docs/radio-key-card.html"]
    assert said == [
        "The Quill Radio key card is not in this copy, so it opened online in your browser"
    ]


def test_a_browser_that_will_not_start_says_where_the_card_is(tmp_path: Path) -> None:
    card = tmp_path / "docs" / "key-card.html"
    card.parent.mkdir()
    card.write_text("<!DOCTYPE html>", encoding="utf-8")
    said: list[str] = []
    opened = key_card.open_key_card(
        [card],
        app_name="QUILL Cast",
        standalone_folder="cast",
        announce=said.append,
        open_url=lambda _url: False,
    )
    assert opened is None
    assert said == [f"Could not open a browser. The QUILL Cast key card is at {card}"]


def test_the_installed_card_wins_over_the_checkout(tmp_path: Path, browser: _Browser) -> None:
    installed = tmp_path / "docs" / "key-card.html"
    installed.parent.mkdir()
    installed.write_text("<!DOCTYPE html>", encoding="utf-8")
    candidates = key_card.key_card_candidates([tmp_path], "player")
    said: list[str] = []
    opened = key_card.open_key_card(
        candidates, app_name="QUILL Player", standalone_folder="player", announce=said.append
    )
    assert opened == installed
    assert browser.opened == [installed.as_uri()]
    assert said == []


def test_scan_card_promises_only_what_its_menus_show(scan_window: Any) -> None:
    """GATE-DOCMENU's check, for the one app with no documented-menus test of its own."""
    from tests.unit.docs.menu_claims import check_documents, items_from_wx_menu_bar

    card = _ROOT / "standalone" / "quillscan" / "docs" / "key-card.md"
    findings, used = check_documents([card], items_from_wx_menu_bar(scan_window.GetMenuBar()), {})
    assert findings == []
    assert used == set()
