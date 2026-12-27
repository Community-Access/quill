"""The shared Micropub commands, end to end over a fake host and fake windows."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.micropub import account, api
from quill.core.micropub.api import MicropubConfig, MicropubDestination, MicropubSignInExpired
from quill.core.micropub.provider import place_key
from quill.ui import micropub_dialogs as dialogs
from quill.ui.micropub_commands import MicropubCommandsMixin

CONFIG = MicropubConfig(
    media_endpoint="",
    destinations=(MicropubDestination("https://matt.micro.blog/", "matt.micro.blog"),),
    drafts_supported=True,
)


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


class _Host(MicropubCommandsMixin):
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

    def _blog_post_source(self) -> tuple[str, str] | None:
        return self.source


def _session(destination: str = "", site: str = "https://micro.blog") -> account.MicropubSession:
    profile = SimpleNamespace(
        id="pub-mp",
        site_url=api.MICRO_BLOG_ENDPOINT,
        account_identifier=site,
        destination=destination,
        provider_id="micropub",
    )
    return account.MicropubSession(profile, "tok")  # type: ignore[arg-type]


@pytest.fixture
def windows(monkeypatch: pytest.MonkeyPatch, wx_call_after: Any) -> dict[str, Any]:
    """Every Micropub window replaced by a recorder that answers as told."""
    wx_call_after()
    seen: dict[str, Any] = {"sign_in": [], "publish": [], "result": [], "answer": None}

    class SignIn:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen["sign_in"].append(kwargs)

        def show(self, _show_modal: Any) -> Any:
            return seen.get("signed_in")

    class Publish:
        SIGN_OUT = 2

        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen["publish"].append(kwargs)

        def ask(self, _show_modal: Any) -> Any:
            answer = seen["answer"]
            if callable(answer):
                return answer(seen["publish"][-1]["places"])
            return answer

    class Result:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen["result"].append(kwargs)

        def show(self, _show_modal: Any) -> None:
            return None

    monkeypatch.setattr(dialogs, "MicropubSignInDialog", SignIn)
    monkeypatch.setattr(dialogs, "MicropubPublishDialog", Publish)
    monkeypatch.setattr(dialogs, "MicropubResultDialog", Result)
    monkeypatch.setattr(account, "saved_account", lambda: None)
    monkeypatch.setattr(account, "remember_destination", lambda p, k: setattr(p, "destination", k))
    monkeypatch.setattr(api, "get_config", lambda _url, _token: CONFIG)
    return seen


def test_publish_now_sends_and_shows_where_it_went(
    windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session())
    sent: dict[str, Any] = {}

    def create(profile: Any, token: str, **kwargs: Any) -> Any:
        sent.update(kwargs, token=token, destination=profile.destination)
        return True, "Published on matt.micro.blog.", SimpleNamespace(remote_url="https://m/1")

    monkeypatch.setattr(publishing, "create_publishing_remote_item", create)
    windows["answer"] = lambda places: ("Hello", places[0])
    host = _Host()
    host.publish_to_micropub()
    assert windows["publish"][0]["signed_in_as"] == "Signed in to micro.blog."
    assert sent == {
        "content_kind": "post",
        "title": "Hello",
        "document_text": "Some *words*.",
        "authoring_surface": "markdown",
        "status": "publish",
        "token": "tok",
        "destination": place_key(False, "https://matt.micro.blog/"),
    }
    assert windows["result"][0]["url"] == "https://m/1"
    assert host.said == [
        "Getting your blogs from micro.blog.",
        "Sending the post to matt.micro.blog.",
    ]
    assert host._task_manager.names == ["micropub-config", "micropub-publish"]


def test_a_drafts_row_sends_a_draft(windows: dict[str, Any], monkeypatch: Any) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session())
    statuses: list[str] = []

    def create(_profile: Any, _token: str, **kwargs: Any) -> Any:
        statuses.append(kwargs["status"])
        return True, "Saved as a draft.", SimpleNamespace(remote_url="")

    monkeypatch.setattr(publishing, "create_publishing_remote_item", create)
    windows["answer"] = lambda places: ("", places[1])
    host = _Host()
    host.publish_to_micropub()
    assert statuses == ["draft"]
    assert host.said[-1] == "Sending the post to your drafts on matt.micro.blog."


def test_first_publish_asks_to_sign_in_then_carries_on(
    windows: dict[str, Any], monkeypatch
) -> None:
    monkeypatch.setattr(account, "saved_session", lambda: None)
    windows["signed_in"] = _session()
    host = _Host()
    host.publish_to_micropub()
    assert len(windows["sign_in"]) == 1 and len(windows["publish"]) == 1
    assert windows["sign_in"][0]["site"] == ""


def test_the_sign_in_window_gets_both_ways_in(windows: dict[str, Any], monkeypatch) -> None:
    """The token way runs on the task manager; the browser way hands back a cancel."""
    monkeypatch.setattr(account, "saved_session", lambda: None)
    windows["signed_in"] = None
    host = _Host()
    host.publish_to_micropub()
    kwargs = windows["sign_in"][0]
    signed: list[Any] = []
    failed: list[str] = []
    monkeypatch.setattr(account, "sign_in_with_token", lambda site, token: ("session", site, token))
    kwargs["sign_in"]("micro.blog", "tok", signed.append, failed.append)
    assert signed == [("session", "micro.blog", "tok")]

    class Browser:
        def __init__(self, site: str, **_kw: Any) -> None:
            self.site = site

        def run(self) -> Any:
            raise api.MicropubError("You did not let QUILL post to example.com. Nothing was saved.")

        def cancel(self) -> None:
            failed.append("cancelled")

    monkeypatch.setattr(account, "BrowserSignIn", Browser)
    cancel = kwargs["browser_sign_in"]("example.com", signed.append, failed.append)
    assert failed == ["You did not let QUILL post to example.com. Nothing was saved."]
    cancel()
    assert failed[-1] == "cancelled"
    assert "micropub-browser-sign-in" in host._task_manager.names


def test_a_refused_token_forgets_it_and_asks_again(windows: dict[str, Any], monkeypatch) -> None:
    monkeypatch.setattr(account, "saved_session", lambda: _session())
    forgotten: list[Any] = []
    monkeypatch.setattr(account, "forget_token", forgotten.append)

    def refuse(_url: str, _token: str) -> Any:
        raise MicropubSignInExpired("ended")

    monkeypatch.setattr(api, "get_config", refuse)
    windows["signed_in"] = None
    host = _Host()
    host.publish_to_micropub()
    assert len(forgotten) == 1
    assert host.said == ["Getting your blogs from micro.blog."]
    assert windows["sign_in"][0]["notice"] == (
        "Your sign-in to micro.blog has ended. Sign in again to publish."
    )


def test_a_failed_publish_says_the_servers_sentence(windows: dict[str, Any], monkeypatch) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session())
    monkeypatch.setattr(
        publishing,
        "create_publishing_remote_item",
        lambda *_a, **_k: (False, "micro.blog will not let this sign-in create posts.", None),
    )
    windows["answer"] = lambda places: ("t", places[0])
    host = _Host()
    host.publish_to_micropub()
    assert host.said[-1] == "micro.blog will not let this sign-in create posts."
    assert windows["result"] == []


def test_a_token_refused_at_send_time_asks_to_sign_in_again(
    windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session())
    forgotten: list[Any] = []
    monkeypatch.setattr(account, "forget_token", forgotten.append)
    refused = f"micro.blog {api.TOKEN_REFUSED}. Sign in again with a new one."
    monkeypatch.setattr(
        publishing, "create_publishing_remote_item", lambda *_a, **_k: (False, refused, None)
    )
    windows["answer"] = lambda places: ("t", places[0])
    windows["signed_in"] = None
    host = _Host()
    host.publish_to_micropub()
    assert len(forgotten) == 1
    assert windows["sign_in"][0]["notice"].startswith("Your sign-in to micro.blog has ended.")
    assert refused not in host.said


def test_sign_out_says_where_the_token_lives(windows: dict[str, Any], monkeypatch) -> None:
    out: list[Any] = []
    monkeypatch.setattr(account, "sign_out", out.append)
    monkeypatch.setattr(account, "saved_session", lambda: _session())
    host = _Host()
    host.micropub_sign_out()
    assert len(out) == 1
    assert host.said == [
        "Signed out of micro.blog on this computer. The token still works on the site "
        "until you delete it there, in Account, then App tokens."
    ]
    monkeypatch.setattr(account, "saved_session", lambda: _session(site="https://e.example"))
    windows["answer"] = "sign_out"
    host.publish_to_micropub()  # Sign Out from the publish window
    assert host.said[-1].endswith("in the site's settings.")
    monkeypatch.setattr(account, "saved_session", lambda: None)
    host.micropub_sign_out()
    assert host.said[-1] == "You are not signed in to Micro.blog or a Micropub site."


def test_safe_mode_and_an_empty_document(windows: dict[str, Any]) -> None:
    host = _Host()
    host._safe_mode = True
    host.publish_to_micropub()
    host.micropub_sign_out()
    assert host.said == ["Micro.blog and Micropub publishing is off in Safe Mode."] * 2
    empty = _Host(source=("", " "))
    empty.publish_to_micropub()
    assert empty.said == ["This document is empty, so there is nothing to publish."]
    assert windows["sign_in"] == []
