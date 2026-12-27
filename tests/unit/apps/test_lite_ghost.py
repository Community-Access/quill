"""Ghost in QUILL Lite: QUILL's two commands, run from a QUILL Lite window."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.ghost import account
from quill.ui import ghost_dialogs as dialogs


class _Manager:
    def submit(self, name: str, func: Any, *, on_success: Any, on_failure: Any) -> None:
        try:
            result = func()
        except Exception as error:  # noqa: BLE001 - the task manager catches all
            on_failure(name, error)
        else:
            on_success(name, result)


def _session() -> account.GhostSession:
    profile = SimpleNamespace(
        id="pub-ghost", site_url="https://example.com", account_identifier="Notes", destination=""
    )
    return account.GhostSession(profile, "id:00")  # type: ignore[arg-type]


@pytest.fixture
def publishing(monkeypatch: pytest.MonkeyPatch, wx_call_after: Any) -> dict[str, Any]:
    import quill.core.publishing as core

    wx_call_after()
    seen: dict[str, Any] = {"publish": [], "sent": [], "result": []}

    class Publish:
        SIGN_OUT = 2

        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen["publish"].append(kwargs)

        def ask(self, _show_modal: Any) -> Any:
            index = seen.get("pick")
            if index is None:
                return None
            return seen["publish"][-1]["title"], seen["publish"][-1]["places"][index]

    class Result:
        def __init__(self, parent: Any, **kwargs: Any) -> None:
            seen["result"].append({**kwargs, "parent": parent})

        def show(self, _show_modal: Any) -> None:
            return None

    def create(_profile: Any, _key: str, **kwargs: Any) -> Any:
        seen["sent"].append(kwargs)
        return True, "Published on example.com.", SimpleNamespace(remote_url="https://e/1/")

    monkeypatch.setattr(dialogs, "GhostPublishDialog", Publish)
    monkeypatch.setattr(dialogs, "GhostResultDialog", Result)
    monkeypatch.setattr(account, "saved_session", _session)
    monkeypatch.setattr(account, "remember_destination", lambda *_a: None)
    monkeypatch.setattr(core, "create_publishing_remote_item", create)
    return seen


def _window(lite_window: Any, text: str, **kwargs: Any) -> Any:
    win = lite_window(text, **kwargs)
    win.app.task_manager = _Manager()
    win.announcements.clear()
    return win


def test_publish_sends_the_document_with_its_heading_as_the_title(
    lite_window: Any, publishing: dict[str, Any]
) -> None:
    publishing["pick"] = 0
    win = _window(lite_window, "# My Post\n\nSome *words*.", name="draft.md")
    win.cmd_publish_to_ghost()
    assert publishing["publish"][0]["title"] == "My Post"
    assert publishing["sent"][0]["document_text"] == "Some *words*."
    assert publishing["sent"][0]["status"] == "publish"
    assert publishing["result"][0]["parent"] is win
    assert win.announcements == ["Sending the post to Notes."]


def test_a_draft_from_an_html_document(lite_window: Any, publishing: dict[str, Any]) -> None:
    publishing["pick"] = 1
    win = _window(lite_window, "<p>Some <strong>bold</strong> words.</p>", name="page.html")
    win.cmd_publish_to_ghost()
    assert publishing["publish"][0]["title"] == "page"
    assert publishing["sent"][0]["status"] == "draft"


def test_cancel_sends_nothing(lite_window: Any, publishing: dict[str, Any]) -> None:
    win = _window(lite_window, "text")
    win.cmd_publish_to_ghost()
    assert publishing["sent"] == []


def test_sign_out(lite_window: Any, publishing: dict[str, Any], monkeypatch: Any) -> None:
    monkeypatch.setattr(account, "sign_out", lambda _s: None)
    win = _window(lite_window, "text")
    win.cmd_ghost_sign_out()
    assert win.announcements == [
        "Signed out of Notes on this computer. The key still works until you delete "
        "the integration in Ghost Admin, under Settings, then Integrations."
    ]
