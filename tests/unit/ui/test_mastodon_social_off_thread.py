"""Mastodon follow, list changes and lookups leave the UI thread (#4706 row 7).

``set_following`` and ``add_to_list`` ran inside the button handler under a busy
cursor, and both lookups were submitted with ``on_failure=None``, so anything
other than a ``MastodonError`` ended in silence. A fake task manager holds each
job until the test runs it, which is what proves the handler returned first.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.mastodon import social
from quill.core.mastodon.social import Account, MastodonList, Relationship
from quill.ui.main_frame_mastodon_social import MastodonSocialMixin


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


class _Host(MastodonSocialMixin):
    def __init__(self) -> None:
        self.frame = None
        self._wx = SimpleNamespace(CallAfter=lambda fn, *a: fn(*a))
        self._safe_mode = False
        self._task_manager = _Manager()
        self.said: list[str] = []

    def _announce_result(self, message: str) -> None:
        self.said.append(message)

    def _mastodon_creds(self) -> Any:
        return SimpleNamespace(instance_url="https://example.test"), "token"

    def _ask_handle(self, _title: str) -> str:
        return "@alice@example.test"


ALICE = Account(id="1", acct="alice", display_name="Alice")


@pytest.fixture
def profile(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Open a profile for Alice and capture the dialog's toggle callback."""
    captured: dict[str, Any] = {}

    class _Dialog:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            captured.update(kwargs)

        def show(self) -> None:
            captured["shown"] = True

    import quill.ui.mastodon_social_dialogs as dialogs

    monkeypatch.setattr(dialogs, "MastodonProfileDialog", _Dialog)
    monkeypatch.setattr(social, "lookup_account", lambda *_a: ALICE)
    monkeypatch.setattr(
        social, "relationship", lambda *_a: Relationship("1", following=False, followed_by=False)
    )
    monkeypatch.setattr(social, "account_statuses", lambda *_a: [])
    host = _Host()
    host.view_mastodon_profile()
    assert host._task_manager.run() == "mastodon-profile"
    assert captured["shown"]
    captured["host"] = host
    return captured


def test_follow_returns_before_the_request_and_finishes_later(profile, monkeypatch) -> None:
    host = profile["host"]
    calls: list[bool] = []
    now = Relationship("1", following=True, followed_by=False)

    def _set(*_a: Any, follow: bool) -> Relationship:
        calls.append(follow)
        return now

    monkeypatch.setattr(social, "set_following", _set)
    finished: list[Any] = []
    profile["on_toggle_follow"](True, finished.append)
    assert calls == [] and finished == []  # the handler returned; nothing blocked
    assert host._task_manager.run() == "mastodon-follow"
    assert calls == [True]
    assert finished == [now]


@pytest.mark.parametrize(
    "error", [social.MastodonError("server said no"), RuntimeError("socket closed")]
)
def test_a_failed_follow_says_which_action_failed_and_why(profile, monkeypatch, error) -> None:
    host = profile["host"]

    def _boom(*_a: Any, **_k: Any) -> None:
        raise error

    monkeypatch.setattr(social, "set_following", _boom)
    finished: list[Any] = []
    profile["on_toggle_follow"](False, finished.append)
    host._task_manager.run()
    assert finished == [None]
    assert host.said[-1] == f"Could not unfollow {ALICE.label}: {error}"


def test_a_lookup_that_raises_anything_is_reported(monkeypatch) -> None:
    def _boom(*_a: Any) -> None:
        raise RuntimeError("socket closed")

    monkeypatch.setattr(social, "lookup_account", _boom)
    host = _Host()
    host.view_mastodon_profile()
    host._task_manager.run()
    assert host.said[-1] == "Could not open the profile: socket closed"

    host.mastodon_add_user_to_list()
    host._task_manager.run()
    assert host.said[-1] == "Could not load your lists: socket closed"


def _choose_first(monkeypatch: pytest.MonkeyPatch) -> MastodonList:
    chosen = MastodonList(id="7", title="Friends")
    import quill.ui.mastodon_social_dialogs as dialogs

    monkeypatch.setattr(social, "lookup_account", lambda *_a: ALICE)
    monkeypatch.setattr(social, "get_lists", lambda *_a: [chosen])
    monkeypatch.setattr(dialogs, "choose_from_list", lambda *_a, **_k: chosen)
    return chosen


def test_the_list_change_runs_off_the_ui_thread_and_reports_success(monkeypatch) -> None:
    _choose_first(monkeypatch)
    added: list[Any] = []
    monkeypatch.setattr(social, "add_to_list", lambda *a: added.append(a))
    host = _Host()
    host.mastodon_add_user_to_list()
    assert host._task_manager.run() == "mastodon-add-list"
    assert added == []  # chosen, but the request has not run on the UI thread
    assert not any(m.startswith("Added") for m in host.said)
    assert host._task_manager.run() == "mastodon-list-change"
    assert len(added) == 1
    assert host.said[-1] == f"Added {ALICE.label} to Friends."


def test_a_failed_list_change_is_not_reported_as_added(monkeypatch) -> None:
    _choose_first(monkeypatch)

    error = social.MastodonError("You must follow this account first.")

    def _boom(*_a: Any) -> None:
        raise error

    monkeypatch.setattr(social, "add_to_list", _boom)
    host = _Host()
    host.mastodon_add_user_to_list()
    host._task_manager.run()
    host._task_manager.run()
    assert host.said[-1] == (f"Could not add {ALICE.label} to Friends: {error}")
    assert not any(m.startswith("Added") for m in host.said)
