"""Mastodon in QUILL Lite: QUILL's four commands, run from a QUILL Lite window."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.mastodon import accounts as account_store
from quill.core.mastodon import social
from quill.core.mastodon.social import Account, MastodonList, Relationship

ALICE = Account(id="1", acct="alice", display_name="Alice")


class _Manager:
    """Holds submitted work; ``run()`` plays the worker and its callback."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, name: str, func: Any, *, on_success: Any, on_failure: Any) -> None:
        self.jobs.append((name, func, on_success, on_failure))

    def run(self) -> str:
        name, func, on_success, on_failure = self.jobs.pop(0)
        try:
            result = func()
        except Exception as error:  # noqa: BLE001 - the task manager catches all
            on_failure(name, error)
        else:
            on_success(name, result)
        return name


@pytest.fixture
def signed_in(monkeypatch: pytest.MonkeyPatch, wx_call_after) -> SimpleNamespace:
    """One saved account with a token, and no network."""
    wx_call_after()  # callbacks run inline; the fake manager decides when
    account = SimpleNamespace(
        id="a1", instance_url="https://example.test", label="me", spell_check_before_post=False
    )
    monkeypatch.setattr(account_store, "list_accounts", lambda: [account])
    monkeypatch.setattr(account_store, "default_account_id", lambda: "a1")
    monkeypatch.setattr(account_store, "access_token_for", lambda _id: "token")
    return account


def _window(lite_window, text: str = "", **kwargs: Any):
    win = lite_window(text, **kwargs)
    win.app.task_manager = _Manager()
    win.announcements.clear()
    return win


def test_post_sends_the_whole_document_when_nothing_is_selected(
    lite_window, signed_in, monkeypatch
):
    seen: dict[str, Any] = {}

    class _Compose:
        posted_url = "https://example.test/@me/1"

        def __init__(self, parent: Any, **kwargs: Any) -> None:
            seen.update(kwargs, parent=parent)

        def show(self) -> int:
            import wx

            return wx.ID_OK

    import quill.ui.mastodon_dialogs as dialogs

    monkeypatch.setattr(dialogs, "MastodonComposeDialog", _Compose)
    win = _window(lite_window, "Hello from QUILL Lite")
    win.cmd_post_to_mastodon()
    assert seen["initial_text"] == "Hello from QUILL Lite"
    assert seen["parent"] is win and seen["default_account_id"] == "a1"
    assert win.announcements == ["Posted to Mastodon. https://example.test/@me/1"]


def test_post_sends_only_the_selection_when_there_is_one(lite_window, signed_in, monkeypatch):
    seen: dict[str, Any] = {}

    class _Compose:
        posted_url = ""

        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen.update(kwargs)

        def show(self) -> int:
            return 0  # cancelled

    import quill.ui.mastodon_dialogs as dialogs

    monkeypatch.setattr(dialogs, "MastodonComposeDialog", _Compose)
    win = _window(lite_window, "one two three")
    win.control.SetSelection(4, 7)
    win.cmd_post_to_mastodon()
    assert seen["initial_text"] == "two"
    assert win.announcements == []  # a cancelled post says nothing


def test_post_with_no_account_offers_the_accounts_window_first(lite_window, monkeypatch):
    opened: list[Any] = []

    class _Accounts:
        def __init__(self, parent: Any, **_kwargs: Any) -> None:
            opened.append(parent)

        def show(self) -> None:
            return None

    import quill.ui.mastodon_dialogs as dialogs

    monkeypatch.setattr(account_store, "list_accounts", lambda: [])
    monkeypatch.setattr(dialogs, "MastodonAccountsDialog", _Accounts)
    win = _window(lite_window, "text")
    win.cmd_post_to_mastodon()
    assert opened == [win]
    assert win.announcements == ["Add a Mastodon account to post."]


def test_accounts_opens_quills_accounts_window(lite_window, monkeypatch):
    opened: list[Any] = []

    class _Accounts:
        def __init__(self, parent: Any, **kwargs: Any) -> None:
            opened.append((parent, kwargs["announce"]))

        def show(self) -> None:
            return None

    import quill.ui.mastodon_dialogs as dialogs

    monkeypatch.setattr(dialogs, "MastodonAccountsDialog", _Accounts)
    win = _window(lite_window, "")
    win.cmd_mastodon_accounts()
    [(parent, announce)] = opened
    assert parent is win
    announce("Account added.")
    assert win.announcements == ["Account added."]


def test_view_profile_looks_up_off_the_ui_thread_and_opens_the_window(
    lite_window, signed_in, monkeypatch
):
    from quill.ui.mastodon_commands import MastodonCommandsMixin

    shown: dict[str, Any] = {}

    class _Profile:
        def __init__(self, parent: Any, **kwargs: Any) -> None:
            shown.update(kwargs, parent=parent)

        def show(self) -> None:
            shown["shown"] = True

    import quill.ui.mastodon_social_dialogs as dialogs

    monkeypatch.setattr(dialogs, "MastodonProfileDialog", _Profile)
    monkeypatch.setattr(MastodonCommandsMixin, "_ask_handle", lambda _s, _t: "@alice@example.test")
    monkeypatch.setattr(social, "lookup_account", lambda *_a: ALICE)
    monkeypatch.setattr(
        social, "relationship", lambda *_a: Relationship("1", following=False, followed_by=True)
    )
    monkeypatch.setattr(social, "account_statuses", lambda *_a: [])
    win = _window(lite_window, "")
    win.cmd_view_mastodon_profile()
    assert win.announcements == ["Looking up @alice@example.test..."]
    assert "shown" not in shown  # the handler returned before the lookup ran
    assert win.app.task_manager.run() == "mastodon-profile"
    assert shown["shown"] and shown["account"] is ALICE and shown["parent"] is win


def test_view_profile_without_an_account_says_what_to_do(lite_window, monkeypatch):
    monkeypatch.setattr(account_store, "list_accounts", lambda: [])
    win = _window(lite_window, "")
    win.cmd_view_mastodon_profile()
    assert win.announcements == ["Add a Mastodon account first."]


def test_add_to_list_names_the_person_and_the_list(lite_window, signed_in, monkeypatch):
    from quill.ui.mastodon_commands import MastodonCommandsMixin

    friends = MastodonList(id="9", title="Friends")
    added: list[Any] = []
    import quill.ui.mastodon_social_dialogs as dialogs

    monkeypatch.setattr(MastodonCommandsMixin, "_ask_handle", lambda _s, _t: "@alice@example.test")
    monkeypatch.setattr(social, "lookup_account", lambda *_a: ALICE)
    monkeypatch.setattr(social, "get_lists", lambda *_a: [friends])
    monkeypatch.setattr(dialogs, "choose_from_list", lambda _p, **_k: friends)
    monkeypatch.setattr(social, "add_to_list", lambda *a: added.append(a[2:]))
    win = _window(lite_window, "")
    win.cmd_mastodon_add_user_to_list()
    assert win.app.task_manager.run() == "mastodon-add-list"
    assert win.app.task_manager.run() == "mastodon-list-change"
    assert added == [("9", ["1"])]
    assert win.announcements[-1] == f"Added {ALICE.label} to Friends."


def test_add_to_list_says_why_when_the_server_refuses(lite_window, signed_in, monkeypatch):
    from quill.ui.mastodon_commands import MastodonCommandsMixin

    def _refuse(*_a: Any) -> Any:
        raise social.MastodonError("You must follow this account first.")

    monkeypatch.setattr(MastodonCommandsMixin, "_ask_handle", lambda _s, _t: "@alice@example.test")
    monkeypatch.setattr(social, "lookup_account", _refuse)
    win = _window(lite_window, "")
    win.cmd_mastodon_add_user_to_list()
    win.app.task_manager.run()
    said = win.announcements[-1]
    assert said.startswith("Could not load your lists: ")
    assert said.endswith("You must follow this account first.")
