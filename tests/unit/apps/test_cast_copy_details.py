"""QUILL Cast: Copy Details on a failed download (podcastfix.md item 10).

Every place a failed download shows offers it: the episode row's
Applications-key menu (main window and Podcast Manager) and Help > Recent
Problems. What it copies must never carry a private feed's credentials or
query token, and it says "Details copied" once. The clipboard is a fake
(tests/real_output_guard.FakeClipboard), so nothing here touches the machine.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import problem_log
from quill.core.podcasts.failure_details import COPIED
from quill.ui import problems_dialog
from quill.ui.podcasts import failure_details_copy

_SECRETS = ("listener", "s3cretpass", "tok_abcdef123456", "/private/ep7.mp3")
_URL = "https://listener:s3cretpass@Premium.Example.org/private/ep7.mp3?token=tok_abcdef123456"


@pytest.fixture
def clipboard(monkeypatch: pytest.MonkeyPatch) -> Any:
    import wx

    from tests.real_output_guard import FakeClipboard

    fake = FakeClipboard()
    monkeypatch.setattr(wx, "TheClipboard", fake)
    monkeypatch.setattr(failure_details_copy, "cast_version", lambda: "2.0.0+1")
    return fake


@pytest.fixture(autouse=True)
def _no_handlers() -> object:
    problems_dialog.clear_retries()
    yield
    problems_dialog.clear_retries()


def _failed_item(status: str = "failed") -> Any:
    return SimpleNamespace(
        status=status,
        url=_URL,
        error_message=(
            "[QUILL-PODCASTS-DOWNLOAD-REFUSED] The podcast's server refused the episode (HTTP 403)."
        ),
        error_kind="refused",
        finished_at="2026-12-14T19:03:05+00:00",
    )


def _assert_clean(text: str) -> None:
    for secret in _SECRETS:
        assert secret not in text, secret
    assert "Host: premium.example.org" in text


class _Item:
    def __init__(self, label: str) -> None:
        self.label, self.enabled, self.help, self.run = label, True, "", None

    def Enable(self, on: bool) -> None:  # noqa: N802 - wx's name
        self.enabled = on

    def SetHelp(self, text: str) -> None:  # noqa: N802 - wx's name
        self.help = text


class _Menu:
    def __init__(self) -> None:
        self.items: list[_Item] = []

    def Append(self, _id: int, label: str) -> _Item:  # noqa: N802 - wx's name
        item = _Item(label)
        self.items.append(item)
        return item

    def Bind(self, _event: Any, handler: Any, item: _Item) -> None:  # noqa: N802
        item.run = handler

    def AppendSubMenu(self, menu: _Menu, label: str) -> _Item:  # noqa: N802
        assert menu is not self and menu.items
        return self.Append(-1, label)

    def AppendSeparator(self) -> None:  # noqa: N802 - wx's name
        pass


def _host(status: str, menus: list[_Menu]) -> Any:
    from quill.core.podcasts.quick_actions import QuickActionOrders

    episode = SimpleNamespace(guid="e1", title="Episode 7", audio_url=_URL)
    show = SimpleNamespace(id="s1", title="Premium Show", feed_url="", is_local=True)
    said: list[str] = []

    def _new_menu() -> _Menu:
        menu = _Menu()
        menus.append(menu)
        return menu

    return SimpleNamespace(
        _selected_episode=lambda: (show, episode),
        _download_queue={"e1": _failed_item(status)},
        _download_item_id=lambda ep: ep.guid,
        _wx=SimpleNamespace(Menu=_new_menu, ID_ANY=-1, EVT_MENU=object()),
        _episodes=SimpleNamespace(GetSelectedItemCount=lambda: 1),
        _append_transcript_items=lambda *_a: None,
        _quick_actions=QuickActionOrders(),
        _content=SimpleNamespace(control=None),
        _announce=said.append,
        said=said,
    )


def _open_episode_menu(monkeypatch: pytest.MonkeyPatch, host: Any) -> None:
    from quill.ui.podcasts import context_menus, manager_menus

    monkeypatch.setattr(context_menus, "_append_selection_items", lambda *_a: None)
    monkeypatch.setattr(context_menus, "resolved_episode_actions", lambda _h: [])
    monkeypatch.setattr(context_menus, "popup", lambda *_a: None)
    monkeypatch.setattr(manager_menus, "build_menu", lambda *_a, **_k: None)
    context_menus.episode_row_menu(host)


def test_a_failed_downloads_row_menu_copies_its_details_and_says_so_once(
    monkeypatch: pytest.MonkeyPatch, clipboard: Any
) -> None:
    menus: list[_Menu] = []
    host = _host("failed", menus)
    _open_episode_menu(monkeypatch, host)
    rows = {item.label: item for menu in menus for item in menu.items}
    assert "Arran&ge" in rows
    assert failure_details_copy.LABEL in rows
    entry = rows[failure_details_copy.LABEL]
    assert entry.help == failure_details_copy.HELP
    entry.run(None)
    text = clipboard.text
    assert "What Cast said: The podcast's server refused the episode (HTTP 403)." in text
    assert "Podcast: Premium Show" in text
    assert "Episode: Episode 7" in text
    assert "QUILL Cast version: 2.0.0+1" in text
    assert "Error kind: refused" in text
    _assert_clean(text)
    assert host.said == [COPIED]


@pytest.mark.parametrize("status", ["downloading", "completed", "queued", "cancelled"])
def test_a_row_whose_download_did_not_fail_has_no_copy_details(
    monkeypatch: pytest.MonkeyPatch, status: str
) -> None:
    menus: list[_Menu] = []
    _open_episode_menu(monkeypatch, _host(status, menus))
    assert failure_details_copy.LABEL not in [item.label for menu in menus for item in menu.items]


def test_a_busy_clipboard_is_said_and_nothing_claims_it_was_copied(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import wx

    from tests.real_output_guard import FakeClipboard

    busy = FakeClipboard()
    monkeypatch.setattr(busy, "Open", lambda: False)
    monkeypatch.setattr(wx, "TheClipboard", busy)
    said: list[str] = []
    facts = failure_details_copy.facts_for_download(
        SimpleNamespace(title="S"), SimpleNamespace(title="E"), _failed_item()
    )
    assert failure_details_copy.copy_details(facts, said.append) is False
    assert said == ["Could not copy: the clipboard is in use by another program."]


def test_both_episode_menus_offer_it() -> None:
    """The main window's menu and the Podcast Manager's: the same verb."""
    root = Path(__file__).resolve().parents[3] / "quill" / "ui" / "podcasts"
    for name in ("context_menus.py", "manager_dialog.py"):
        assert "append_copy_details_item(" in (root / name).read_text(encoding="utf-8"), name


# -- Recent Problems ----------------------------------------------------------------


def _download_problem() -> problem_log.Problem:
    return problem_log.Problem(
        kind=problem_log.KIND_DOWNLOAD,
        subject="Episode 7 -- Premium Show",
        reason="[QUILL-PODCASTS-DOWNLOAD-FAILED] The download connection dropped: timed out",
        when="2026-12-14T19:03:05+00:00",
        target="s1" + problem_log.TARGET_SEP + "e1",
    )


def _library(*, with_episode: bool = True) -> Any:
    episode = SimpleNamespace(guid="e1", title="Episode 7", audio_url=_URL)
    show = SimpleNamespace(
        id="s1",
        title="Premium Show",
        find_episode=lambda guid: episode if with_episode and guid == "e1" else None,
    )
    return SimpleNamespace(find_show=lambda show_id: show if show_id == "s1" else None)


def test_a_download_row_in_recent_problems_copies_its_details(clipboard: Any) -> None:
    said: list[str] = []
    host = SimpleNamespace(_podcast_library=_library(), _announce=said.append)
    failure_details_copy.register(host)
    problem = _download_problem()
    assert problems_dialog.can_copy_details(problem)
    assert not problems_dialog.can_copy_details(
        problem_log.Problem(kind=problem_log.KIND_FEED, subject="x", reason="y")
    )
    assert problems_dialog.copy_row_details(problem) is True
    text = clipboard.text
    assert "Podcast: Premium Show" in text and "Episode: Episode 7" in text
    assert "Error kind: network" in text
    _assert_clean(text)
    assert said == [COPIED]


def test_a_row_whose_episode_has_gone_still_copies_its_own_words(clipboard: Any) -> None:
    said: list[str] = []
    host = SimpleNamespace(_podcast_library=_library(with_episode=False), _announce=said.append)
    host._podcast_library = SimpleNamespace(find_show=lambda _id: None)
    failure_details_copy.register(host)
    problems_dialog.copy_row_details(_download_problem())
    assert "Podcast: Premium Show" in clipboard.text
    assert "Episode: Episode 7" in clipboard.text
    assert "Host: not known" in clipboard.text
    assert said == [COPIED]


def test_cast_registers_copy_details_with_its_retries() -> None:
    root = Path(__file__).resolve().parents[3] / "quill" / "ui" / "podcasts"
    assert "failure_details_copy.register(host)" in (root / "problem_retries.py").read_text(
        encoding="utf-8"
    )


def test_the_recent_problems_button_follows_the_highlighted_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wx_session_app: Any, clipboard: Any
) -> None:
    import wx

    from quill.ui.app_context_help import ensure_help_provider
    from tests.wx_session import patch_call_after

    ensure_help_provider(wx)
    patch_call_after(monkeypatch, lambda *_a, **_k: None)
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    feed_row = problem_log.Problem(kind=problem_log.KIND_FEED, subject="A feed", reason="404")
    problem_log.save_problems(tmp_path, [feed_row, _download_problem()])
    frame = wx.Frame(None)
    said: list[str] = []
    seen: dict[str, Any] = {}

    def script(dialog: Any) -> None:
        buttons = {
            child.GetLabel().replace("&", ""): child
            for child in dialog.GetChildren()
            if isinstance(child, wx.Button)
        }
        listbox = next(c for c in dialog.GetChildren() if isinstance(c, wx.ListBox))
        details = buttons["Copy Details"]
        seen["feed"] = details.IsEnabled()
        listbox.SetSelection(1)
        event = wx.CommandEvent(wx.EVT_LISTBOX.typeId, listbox.GetId())
        event.SetEventObject(listbox)
        listbox.GetEventHandler().ProcessEvent(event)
        seen["download"] = details.IsEnabled()
        seen["help"] = details.GetHelpText()
        press = wx.CommandEvent(wx.EVT_BUTTON.typeId, details.GetId())
        press.SetEventObject(details)
        details.GetEventHandler().ProcessEvent(press)

    host = SimpleNamespace(
        frame=frame,
        _podcast_library=_library(),
        _announce=said.append,
        _show_modal_dialog=lambda dialog, _title: (script(dialog), wx.ID_CLOSE)[1],
    )
    failure_details_copy.register(host)
    try:
        problems_dialog.show_recent_problems(host)
    finally:
        frame.Destroy()
    assert seen == {"feed": False, "download": True, "help": problems_dialog.DETAILS_HELP}
    _assert_clean(clipboard.text)
    assert said == [COPIED]
