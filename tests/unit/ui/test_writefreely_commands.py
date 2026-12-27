"""The shared WriteFreely commands, end to end over a fake host and a fake instance."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.writefreely import account, api
from quill.core.writefreely.api import WriteFreelyCollection, WriteFreelySignInExpired
from quill.ui import writefreely_dialogs as dialogs
from quill.ui.writefreely_commands import WriteFreelyCommandsMixin, split_title

BLOGS = [WriteFreelyCollection("matt", "Matt's Notes", "https://write.as/matt/")]


class _Manager:
    """Runs submitted work at once, the way the task manager would, minus the thread."""

    def __init__(self) -> None:
        self.names: list[str] = []

    def submit(self, name: str, func: Any, *, on_success: Any, on_failure: Any) -> None:
        self.names.append(name)
        try:
            result = func()
        except Exception as error:  # noqa: BLE001 - the task manager catches all
            on_failure(name, error)
        else:
            on_success(name, result)


class _Host(WriteFreelyCommandsMixin):
    def __init__(self, source: tuple[str, str] | None = ("Hello", "Some *words*.")) -> None:
        import wx

        self.frame = None
        self._wx = wx
        self._safe_mode = False
        self._task_manager = _Manager()
        self.said: list[str] = []
        self.source = source

    def _announce_result(self, message: str) -> None:
        self.said.append(message)

    def _show_modal_dialog(self, dialog: Any, label: str) -> int:  # pragma: no cover
        raise AssertionError("the fakes below stand in for every window")

    def _writefreely_source(self) -> tuple[str, str] | None:
        return self.source


def _session(destination: str = "") -> account.WriteFreelySession:
    profile = SimpleNamespace(
        id="pub-wf",
        site_url="https://write.as",
        account_identifier="matt",
        destination=destination,
        provider_id="writefreely",
    )
    return account.WriteFreelySession(profile, "tok")  # type: ignore[arg-type]


@pytest.fixture
def windows(monkeypatch: pytest.MonkeyPatch, wx_call_after: Any) -> dict[str, Any]:
    """Every WriteFreely window replaced by a recorder that answers as told."""
    wx_call_after()
    seen: dict[str, Any] = {"sign_in": [], "publish": [], "result": [], "answer": None}

    class SignIn:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen["sign_in"].append(kwargs)
            self.kwargs = kwargs

        def show(self, _show_modal: Any) -> Any:
            return seen.get("signed_in")

    class Publish:
        SIGN_OUT = 2

        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen["publish"].append(kwargs)

        def show(self, _show_modal: Any) -> Any:
            return seen["answer"]

    class Result:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen["result"].append(kwargs)

        def show(self, _show_modal: Any) -> None:
            return None

    monkeypatch.setattr(dialogs, "WriteFreelySignInDialog", SignIn)
    monkeypatch.setattr(dialogs, "WriteFreelyPublishDialog", Publish)
    monkeypatch.setattr(dialogs, "WriteFreelyResultDialog", Result)
    monkeypatch.setattr(account, "saved_account", lambda: None)
    monkeypatch.setattr(account, "remember_destination", lambda p, a: setattr(p, "destination", a))
    monkeypatch.setattr(api, "list_collections", lambda _url, _token: BLOGS)
    return seen


def test_publish_to_a_blog_sends_markdown_and_shows_where_it_went(
    windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session())
    sent: dict[str, Any] = {}

    def create(profile: Any, token: str, **kwargs: Any) -> Any:
        sent.update(kwargs, token=token, destination=profile.destination)
        return (
            True,
            "Published to Matt's Notes on write.as.",
            SimpleNamespace(remote_url="https://write.as/matt/hello"),
        )

    monkeypatch.setattr(publishing, "create_publishing_remote_item", create)
    windows["answer"] = ("Hello", "matt", "Matt's Notes")
    host = _Host()
    host.publish_to_writefreely()
    assert windows["publish"][0]["title"] == "Hello"
    assert windows["publish"][0]["signed_in_as"] == "Signed in as matt on write.as."
    assert sent == {
        "content_kind": "post",
        "title": "Hello",
        "document_text": "Some *words*.",
        "authoring_surface": "markdown",
        "status": "publish",
        "token": "tok",
        "destination": "matt",
    }
    assert windows["result"][0]["message"] == "Published to Matt's Notes on write.as."
    assert windows["result"][0]["url"] == "https://write.as/matt/hello"
    assert host.said == [
        "Getting your blogs from write.as.",
        "Sending the post to Matt's Notes on write.as.",
    ]
    assert host._task_manager.names == ["writefreely-blogs", "writefreely-publish"]


def test_drafts_send_a_draft(windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session("matt"))
    statuses: list[str] = []

    def create(_profile: Any, _token: str, **kwargs: Any) -> Any:
        statuses.append(kwargs["status"])
        return True, "Saved to your Drafts on write.as.", SimpleNamespace(remote_url="u")

    monkeypatch.setattr(publishing, "create_publishing_remote_item", create)
    windows["answer"] = ("", "", "Drafts")
    host = _Host()
    host.publish_to_writefreely()
    assert statuses == ["draft"]
    assert windows["publish"][0]["destination"] == "matt"  # starts where the last post went
    assert host.said[-1] == "Sending the post to your Drafts on write.as."


def test_first_publish_asks_to_sign_in_then_carries_on(
    windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(account, "saved_session", lambda: None)
    windows["signed_in"] = _session()
    windows["answer"] = None  # cancel at the publish window
    host = _Host()
    host.publish_to_writefreely()
    assert len(windows["sign_in"]) == 1
    assert len(windows["publish"]) == 1  # reached after signing in


def test_cancelling_the_sign_in_stops_quietly(
    windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(account, "saved_session", lambda: None)
    windows["signed_in"] = None
    host = _Host()
    host.publish_to_writefreely()
    assert windows["publish"] == [] and host.said == []


def test_an_expired_sign_in_forgets_the_token_and_asks_again(
    windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(account, "saved_session", lambda: _session())
    forgotten: list[Any] = []
    monkeypatch.setattr(account, "forget_token", forgotten.append)

    def refuse(_url: str, _token: str) -> Any:
        raise WriteFreelySignInExpired("ended")

    monkeypatch.setattr(api, "list_collections", refuse)
    windows["signed_in"] = None
    host = _Host()
    host.publish_to_writefreely()
    assert len(forgotten) == 1
    # Said by the sign-in window itself, not announced over its opening.
    assert host.said == ["Getting your blogs from write.as."]
    assert len(windows["sign_in"]) == 1
    assert windows["sign_in"][0]["notice"] == (
        "Your sign-in to write.as has ended. Sign in again to publish."
    )


def test_a_failed_publish_says_the_servers_sentence(
    windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session())
    monkeypatch.setattr(
        publishing,
        "create_publishing_remote_item",
        lambda *_a, **_k: (False, "write.as is asking QUILL to slow down. Wait.", None),
    )
    windows["answer"] = ("t", "matt", "Matt's Notes")
    host = _Host()
    host.publish_to_writefreely()
    assert host.said[-1] == "write.as is asking QUILL to slow down. Wait."
    assert windows["result"] == []


def test_sign_out_from_the_publish_window(
    windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(account, "saved_session", lambda: _session())
    monkeypatch.setattr(account, "sign_out", lambda _s: True)
    windows["answer"] = "sign_out"
    host = _Host()
    host.publish_to_writefreely()
    assert host.said[-1] == "Signed out of WriteFreely on write.as."


def test_sign_out_command(windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(account, "saved_session", lambda: _session())
    monkeypatch.setattr(account, "sign_out", lambda _s: False)
    host = _Host()
    host.writefreely_sign_out()
    assert host.said == [
        "Signed out on this computer. write.as could not be reached, so its own "
        "record of the sign-in ends when it expires."
    ]
    monkeypatch.setattr(account, "saved_session", lambda: None)
    host.writefreely_sign_out()
    assert host.said[-1] == "You are not signed in to WriteFreely."


def test_safe_mode_and_an_empty_document(windows: dict[str, Any]) -> None:
    host = _Host()
    host._safe_mode = True
    host.publish_to_writefreely()
    host.writefreely_sign_out()
    assert host.said == ["WriteFreely publishing is off in Safe Mode."] * 2
    empty = _Host(source=("", "  \n"))
    empty.publish_to_writefreely()
    assert empty.said == ["This document is empty, so there is nothing to publish."]
    assert windows["sign_in"] == []


@pytest.mark.parametrize(
    ("markdown", "fallback", "expected"),
    [
        ("# My Post\n\nBody.", "notes", ("My Post", "Body.")),
        ("\n\n# Spaced #\nBody", "", ("Spaced", "Body")),
        ("## Not a title\nBody", "notes", ("notes", "## Not a title\nBody")),
        ("Plain words.", "", ("", "Plain words.")),
    ],
)
def test_split_title(markdown: str, fallback: str, expected: tuple[str, str]) -> None:
    assert split_title(markdown, fallback) == expected
