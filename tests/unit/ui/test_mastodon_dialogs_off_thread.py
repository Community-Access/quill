"""Mastodon compose and account requests leave the UI thread (#4709 row 5).

The character-limit lookup, the post and the three sign-in requests ran inside
event handlers under a busy cursor. ``run_off_thread`` is replaced with a queue
the test drains, so each test can look at the window *while the server has not
answered* -- the moment that used to be a frozen window -- and can make the
fake server fail.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.mastodon import accounts, client
from quill.ui import mastodon_accounts_dialog, mastodon_dialogs
from quill.ui.mastodon_dialogs import MastodonAccountsDialog, MastodonComposeDialog


class _Queue:
    """Stands in for ``run_off_thread``: holds each request until ``run()``."""

    def __init__(self) -> None:
        self.jobs: list[dict[str, Any]] = []
        self.said: list[str] = []

    def __call__(self, work: Any, done: Any, **kwargs: Any) -> None:
        if kwargs.get("busy") and kwargs.get("announce"):
            kwargs["announce"](kwargs["busy"])
        self.jobs.append({"work": work, "done": done, **kwargs})

    def run(self) -> str:
        job = self.jobs.pop(0)
        alive, current = job.get("alive"), job.get("current")
        try:
            result = job["work"]()
        except Exception as error:  # noqa: BLE001 - the task manager catches all
            if (alive is None or alive()) and (current is None or current()):
                job["failed"](error)
        else:
            if (alive is None or alive()) and (current is None or current()):
                job["done"](result)
        return str(job.get("name", ""))


@pytest.fixture
def queue(monkeypatch: pytest.MonkeyPatch) -> _Queue:
    q = _Queue()
    monkeypatch.setattr(mastodon_dialogs, "run_off_thread", q)
    monkeypatch.setattr(mastodon_accounts_dialog, "run_off_thread", q)
    return q


# -- compose -----------------------------------------------------------------


class _Text:
    def __init__(self, value: str) -> None:
        self.value = value

    def GetValue(self) -> str:  # noqa: N802 - wx shape
        return self.value

    def SetFocus(self) -> None:  # noqa: N802 - wx shape
        pass


class _Choice:
    def __init__(self, index: int = 0) -> None:
        self.index = index

    def GetSelection(self) -> int:  # noqa: N802 - wx shape
        return self.index


class _Label:
    def __init__(self) -> None:
        self.label = ""

    def SetLabel(self, value: str) -> None:  # noqa: N802 - wx shape
        self.label = value


class _Modal:
    def __init__(self) -> None:
        self.ended: list[int] = []

    def EndModal(self, code: int) -> None:  # noqa: N802 - wx shape
        self.ended.append(code)


def _account(name: str, instance: str) -> Any:
    return SimpleNamespace(
        id=name, instance_url=instance, spell_check_before_post=False, scopes=client.SCOPES
    )


def _compose(monkeypatch: pytest.MonkeyPatch, said: list[str]) -> MastodonComposeDialog:
    from quill.ui.off_thread import LatestOnly

    d = MastodonComposeDialog.__new__(MastodonComposeDialog)
    d._wx = SimpleNamespace(ID_OK=5100, CallAfter=lambda fn, *a: fn(*a))
    d._announce = said.append
    d._spell_review = None
    d._media_path = None
    d._alt = d._warning = None
    d._accounts = [_account("one", "https://one.test"), _account("two", "https://two.test")]
    d._account_choice = _Choice(0)
    d._text = _Text("Hello world")
    d._count = _Label()
    d._visibility = _Choice(0)
    d._language = _Choice(0)
    d.dialog = _Modal()
    d.posted_url = None
    d._posting = False
    d._closed = False
    d._limit_requests = LatestOnly()
    d._character_limit = client.DEFAULT_CHARACTER_LIMIT
    monkeypatch.setattr(mastodon_dialogs.account_store, "access_token_for", lambda _id: "token")
    return d


def test_post_returns_before_the_server_answers_then_closes(queue, monkeypatch) -> None:
    said: list[str] = []
    d = _compose(monkeypatch, said)
    monkeypatch.setattr(client, "post_status", lambda *_a, **_k: "https://one.test/@me/1")
    d._on_post(None)
    assert said == ["Posting..."]
    assert d.dialog.ended == [] and d.posted_url is None  # the window is still live
    assert queue.run() == "mastodon-post"
    assert d.posted_url == "https://one.test/@me/1"
    assert d.dialog.ended == [5100]


def test_a_second_post_press_does_not_post_twice(queue, monkeypatch) -> None:
    said: list[str] = []
    d = _compose(monkeypatch, said)
    d._on_post(None)
    d._on_post(None)
    assert len(queue.jobs) == 1
    assert said == ["Posting...", "Still posting."]


@pytest.mark.parametrize(
    "error", [client.MastodonError("422 too long"), OSError("connection reset")]
)
def test_a_failed_post_says_so_and_leaves_the_window_open(queue, monkeypatch, error) -> None:
    said: list[str] = []
    d = _compose(monkeypatch, said)

    def _boom(*_a: Any, **_k: Any) -> str:
        raise error

    monkeypatch.setattr(client, "post_status", _boom)
    d._on_post(None)
    queue.run()
    assert said[-1] == f"Could not post: {error}"
    assert d.dialog.ended == [] and d.posted_url is None
    d._on_post(None)  # and Post can be tried again
    assert len(queue.jobs) == 1


def test_a_post_that_lands_after_cancel_is_still_reported(queue, monkeypatch) -> None:
    said: list[str] = []
    d = _compose(monkeypatch, said)
    monkeypatch.setattr(client, "post_status", lambda *_a, **_k: "https://one.test/@me/1")
    d._on_post(None)
    d._closed = True  # Escape while the request was out
    queue.run()
    assert d.dialog.ended == []  # nothing to close
    assert said[-1] == "Posted to Mastodon. https://one.test/@me/1"


def test_the_character_limit_arrives_later_and_a_stale_one_is_dropped(queue, monkeypatch) -> None:
    said: list[str] = []
    d = _compose(monkeypatch, said)
    limits = {"https://one.test": 9999, "https://two.test": 1000}
    monkeypatch.setattr(client, "instance_character_limit", lambda url: limits[url])
    d._refresh_character_limit()
    assert "limit 500" in d._count.label  # shown at once, before any answer
    d._account_choice.index = 1  # the person moves to the second account
    d._refresh_character_limit()
    queue.run()  # the first account's answer: superseded
    assert "limit 500" in d._count.label
    queue.run()
    assert "limit 1000" in d._count.label


def test_a_failed_limit_lookup_keeps_the_default_quietly(queue, monkeypatch) -> None:
    said: list[str] = []
    d = _compose(monkeypatch, said)

    def _boom(_url: str) -> int:
        raise OSError("no route")

    monkeypatch.setattr(client, "instance_character_limit", _boom)
    d._refresh_character_limit()
    queue.run()
    assert "limit 500" in d._count.label
    assert said == []


# -- accounts ----------------------------------------------------------------


@pytest.fixture
def store(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    secrets: dict[str, str] = {}
    monkeypatch.setattr(accounts, "save_secret", lambda n, v: secrets.__setitem__(n, v))
    monkeypatch.setattr(accounts, "load_secret", lambda n: secrets.get(n, ""))
    monkeypatch.setattr(accounts, "delete_secret", lambda n: bool(secrets.pop(n, None)))


@pytest.fixture
def adding(wx_session_app, store, queue, monkeypatch):
    """An Accounts window whose prompts answer and whose browser never opens."""
    said: list[str] = []
    dialog = MastodonAccountsDialog(None, announce=said.append)
    answers = {
        "Add Account: Server": "example.test",
        "Add Account: Nickname": "Work",
        "Add Account: Authorization Code": "code-123",
    }
    monkeypatch.setattr(dialog, "_prompt", lambda _m, caption, default="": answers[caption])
    opened: list[str] = []
    monkeypatch.setattr(mastodon_accounts_dialog.webbrowser, "open", opened.append)
    creds = SimpleNamespace(client_id="cid", client_secret="secret")
    monkeypatch.setattr(client, "register_app", lambda _i: creds)
    monkeypatch.setattr(client, "exchange_code", lambda *_a: "tok")
    monkeypatch.setattr(client, "verify_credentials", lambda *_a: "@me@example.test")
    yield SimpleNamespace(dialog=dialog, said=said, opened=opened, answers=answers)
    dialog.dialog.Destroy()


def test_add_account_runs_each_request_off_the_ui_thread(adding, queue) -> None:
    dialog = adding.dialog
    dialog._on_add()
    assert adding.said == ["Connecting to example.test..."]
    assert adding.opened == []  # the handler returned before the server answered
    assert queue.run() == "mastodon-register"
    assert len(adding.opened) == 1
    assert adding.said[-1] == "Finishing sign-in..."
    assert accounts.list_accounts() == []
    assert queue.run() == "mastodon-sign-in"
    [added] = accounts.list_accounts()
    assert adding.said[-1] == "Added @me@example.test."
    assert dialog._selected_id() == added.id


def test_add_pressed_again_while_connecting_starts_nothing(adding, queue) -> None:
    adding.dialog._on_add()
    adding.dialog._on_add()
    assert len(queue.jobs) == 1
    assert adding.said[-1] == "Still adding the last account."


def test_a_server_that_refuses_registration_is_reported(adding, queue, monkeypatch) -> None:
    def _boom(_instance: str) -> None:
        raise client.MastodonError("not a Mastodon server")

    monkeypatch.setattr(client, "register_app", _boom)
    adding.dialog._on_add()
    queue.run()
    assert adding.said[-1].startswith("Could not connect to that server:")
    assert adding.opened == [] and accounts.list_accounts() == []
    adding.dialog._on_add()  # and Add works again
    assert len(queue.jobs) == 1


def test_a_refused_code_is_authorization_failed_not_added(adding, queue, monkeypatch) -> None:
    def _boom(*_a: Any) -> str:
        raise client.MastodonError("invalid_grant")

    monkeypatch.setattr(client, "exchange_code", _boom)
    adding.dialog._on_add()
    queue.run()
    queue.run()
    assert adding.said[-1].startswith("Authorization failed:")
    assert not any(m.startswith("Added") for m in adding.said)
    assert accounts.list_accounts() == []


def test_a_failed_handle_lookup_still_adds_the_account(adding, queue, monkeypatch) -> None:
    def _boom(*_a: Any) -> str:
        raise client.MastodonError("missing read scope")

    monkeypatch.setattr(client, "verify_credentials", _boom)
    adding.dialog._on_add()
    queue.run()
    queue.run()
    assert adding.said[-1] == "Added Work."
    assert len(accounts.list_accounts()) == 1


def test_an_account_authorized_as_the_window_closed_is_kept(adding, queue) -> None:
    adding.dialog._on_add()
    queue.run()
    adding.dialog._closed = True
    queue.run()
    assert len(accounts.list_accounts()) == 1
    assert adding.said[-1] == "Added @me@example.test."
