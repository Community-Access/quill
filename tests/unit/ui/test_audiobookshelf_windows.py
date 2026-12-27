"""The shared Audiobookshelf windows: connect, certificate, servers.

The checks are run against the local fake server with a *synchronous* submit,
so a test can watch the whole press of Connect without a real worker thread.
The modal loops themselves are not run: ``EndModal`` is recorded instead.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from quill.core.audiobookshelf.servers import ServerStore, load_credentials
from tests.unit.core.audiobookshelf_fake import PASSWORD, TOKEN, USER, FakeAbs, _serve


@pytest.fixture
def abs_server() -> Any:
    """The local fake (tests/unit/core/audiobookshelf_fake.py), on 127.0.0.1."""
    yield from _serve(FakeAbs())


def _host(tmp_path: Path, frame: Any, spoken: list[str], *, safe_mode: bool = False) -> Any:
    from quill.ui.audiobookshelf_connect import AbsUiHost

    def submit(_name: str, work: Any, ok: Any, fail: Any) -> None:
        try:
            result = work()
        except Exception as error:  # noqa: BLE001 - the dialog's fail path is under test
            fail(error)
            return
        ok(result)

    return AbsUiHost(
        parent=frame,
        submit=submit,
        announce=spoken.append,
        data_dir=tmp_path,
        safe_mode=safe_mode,
        client_name="Quill Radio",
    )


@pytest.fixture
def frame(wx_session_app: Any) -> Any:
    import wx

    window = wx.Frame(None)
    yield window
    window.Destroy()


@pytest.fixture
def later(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """``say_later`` speaks at once here, into the list it returns."""
    import wx

    said: list[str] = []
    monkeypatch.setattr(wx, "CallLater", lambda _ms, fn, text: said.append(text))
    return said


def _dialog(host: Any, monkeypatch: pytest.MonkeyPatch, existing: Any = None) -> Any:
    from quill.ui.audiobookshelf_connect import ConnectDialog

    dialog = ConnectDialog(host, existing)
    ended: list[int] = []
    monkeypatch.setattr(dialog.dialog, "EndModal", ended.append)
    dialog.ended = ended  # type: ignore[attr-defined]
    return dialog


def test_an_empty_address_says_what_to_type(frame, tmp_path, later, monkeypatch) -> None:
    dialog = _dialog(_host(tmp_path, frame, []), monkeypatch)
    try:
        dialog._on_connect()
        assert later == ["Type the server address."]
        assert dialog._result.GetValue() == "Type the server address."
    finally:
        dialog.dialog.Destroy()


def test_the_token_choice_hides_the_password_fields(frame, tmp_path, monkeypatch) -> None:
    dialog = _dialog(_host(tmp_path, frame, []), monkeypatch)
    try:
        assert dialog._password.IsShown() and not dialog._token.IsShown()
        dialog._method.SetSelection(1)
        dialog._show_method()
        assert dialog._token.IsShown() and not dialog._password.IsShown()
        assert dialog._result.GetValue() == "Not connected yet."
    finally:
        dialog.dialog.Destroy()


def test_public_plain_http_is_refused_before_anything_is_sent(
    frame, tmp_path, later, monkeypatch
) -> None:
    from quill.core.audiobookshelf import connect as abs_connect

    monkeypatch.setattr(abs_connect, "resolves_privately", lambda _h, _p: False)
    dialog = _dialog(_host(tmp_path, frame, []), monkeypatch)
    try:
        dialog._address.ChangeValue("http://abs.example.org")
        dialog._username.ChangeValue(USER)
        dialog._password.ChangeValue(PASSWORD)
        dialog._on_connect()
        assert "https" in later[-1].lower()
        assert "reverse proxy or Tailscale" in dialog._result.GetValue()
        assert ServerStore(tmp_path).load() == []
    finally:
        dialog.dialog.Destroy()


def test_a_lan_server_connects_after_the_plain_http_warning(
    frame, tmp_path, later, monkeypatch, abs_server: FakeAbs
) -> None:
    from quill.ui import audiobookshelf_connect

    asked: list[str] = []

    def yes(message: str, caption: str, *_a: Any, **_k: Any) -> int:
        import wx

        asked.append(caption)
        return wx.YES

    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", yes)
    spoken: list[str] = []
    host = _host(tmp_path, frame, spoken)
    dialog = _dialog(host, monkeypatch)
    try:
        dialog._address.ChangeValue(f"http://127.0.0.1:{abs_server.port}")
        dialog._username.ChangeValue(USER)
        dialog._password.ChangeValue(PASSWORD)
        dialog._name.ChangeValue("Home")
        dialog._on_connect()
        assert asked == ["Connect Without Encryption?"]
        assert dialog.ended, dialog._result.GetValue()
        assert spoken[0].startswith("Connecting to 127.0.0.1")
        (server,) = ServerStore(tmp_path).load()
        assert server.name == "Home" and server.plain_http_ok
        assert load_credentials(server.id) is not None
        assert PASSWORD not in (tmp_path / "audiobookshelf" / "servers.json").read_text("utf-8")
        assert TOKEN not in json.dumps(
            json.loads((tmp_path / "audiobookshelf" / "servers.json").read_text("utf-8"))
        )
        assert host.extras["last_message"].startswith("Connected to Home as jeff. 2 libraries")
    finally:
        dialog.dialog.Destroy()
    assert audiobookshelf_connect.DELAY_MS > 0


def test_a_wrong_password_lands_on_the_password_box(
    frame, tmp_path, later, monkeypatch, abs_server: FakeAbs
) -> None:
    monkeypatch.setattr(
        "quill.ui.dialog_contract.show_message_box", lambda *_a, **_k: __import__("wx").YES
    )
    dialog = _dialog(_host(tmp_path, frame, []), monkeypatch)
    try:
        dialog._address.ChangeValue(f"http://127.0.0.1:{abs_server.port}")
        dialog._username.ChangeValue(USER)
        dialog._password.ChangeValue("wrong")
        dialog._on_connect()
        assert not dialog.ended
        assert "password" in later[-1].lower()
        assert ServerStore(tmp_path).load() == []
    finally:
        dialog.dialog.Destroy()


def test_a_second_press_while_busy_says_still_connecting(frame, tmp_path, monkeypatch) -> None:
    spoken: list[str] = []
    dialog = _dialog(_host(tmp_path, frame, spoken), monkeypatch)
    try:
        dialog._busy = True
        dialog._on_connect()
        assert spoken == ["Still connecting."]
    finally:
        dialog.dialog.Destroy()


def test_safe_mode_connects_nothing(frame, tmp_path, later, monkeypatch) -> None:
    dialog = _dialog(_host(tmp_path, frame, [], safe_mode=True), monkeypatch)
    try:
        dialog._address.ChangeValue("abs.example.org")
        dialog._on_connect()
        assert later == ["Audiobookshelf is turned off in Safe Mode."]
    finally:
        dialog.dialog.Destroy()


def test_server_rows_and_the_remove_question(tmp_path, frame) -> None:
    from quill.core.audiobookshelf.address import parse_address
    from quill.core.audiobookshelf.progress import PendingProgress, PendingStore
    from quill.core.audiobookshelf.servers import SavedServer
    from quill.ui.audiobookshelf_servers import remove_question, server_row

    address = parse_address("https://abs.example.org")
    assert address is not None
    server = SavedServer.new("Home", address, user_name="jeff")
    assert server_row(server) == "Home, signed in as jeff, https://abs.example.org"
    from dataclasses import replace

    assert "sign-in needed" in server_row(replace(server, sign_in_needed=True))
    host = _host(tmp_path, frame, [])
    PendingStore(tmp_path).add(PendingProgress(server.id, "li", "", 1.0, 2.0, False, 1))
    question = remove_question(host, server)
    assert question.startswith("Remove Home? Quill forgets this server and its sign-in")
    assert "Quill Radio and Quill Player" in question
    assert "Progress for 1 book not yet sent" in question


def test_the_servers_window_lists_and_removes(
    frame, tmp_path, later, monkeypatch, abs_server: FakeAbs
) -> None:
    import wx

    from quill.core.audiobookshelf.address import parse_address
    from quill.core.audiobookshelf.client import Credentials
    from quill.core.audiobookshelf.servers import SavedServer, save_credentials
    from quill.ui.audiobookshelf_servers import ServersDialog

    address = parse_address(f"http://127.0.0.1:{abs_server.port}")
    assert address is not None
    server = SavedServer.new("Home", address, user_name="jeff", plain_http_ok=True)
    ServerStore(tmp_path).put(server)
    save_credentials(server.id, Credentials(TOKEN))
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", lambda *_a, **_k: wx.YES)
    window = ServersDialog(_host(tmp_path, frame, []))
    try:
        assert window._list.GetStrings() == [f"Home, signed in as jeff, {server.base_url}"]
        window.remove()
        assert window._list.GetStrings() == ["No servers yet."]
        assert later == ["Removed Home."]
        assert ServerStore(tmp_path).load() == [] and load_credentials(server.id) is None
    finally:
        window.dialog.Destroy()
