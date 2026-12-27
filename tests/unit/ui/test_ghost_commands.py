"""The Ghost windows and the shared Ghost commands, over fake windows and a fake host."""

from __future__ import annotations

import re
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.ghost import account, api
from quill.ui import ghost_dialogs as dialogs
from quill.ui.ghost_commands import GhostCommandsMixin


@pytest.fixture
def frame(wx_session_app: Any) -> Any:
    import wx

    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    window = wx.Frame(None)
    yield window
    window.Destroy()


def _contract(dialog: Any) -> None:
    import wx

    keys = []
    for child in dialog.GetChildren():
        label = child.GetLabel()
        match = re.search(r"&(\w)", label or "")
        if match:
            keys.append(match.group(1).lower())
        if label.replace("&", "") in ("Cancel", "Close"):
            assert "&" not in label
        if isinstance(child, (wx.TextCtrl, wx.ListBox, wx.Button)):
            assert child.GetHelpText().strip(), label or child.GetName()
    assert len(keys) == len(set(keys)), keys


def _label_before(dialog: Any, control: Any) -> str:
    children = list(dialog.GetChildren())
    return str(children[children.index(control) - 1].GetLabel())


def test_sign_in_window(frame: Any, wx_call_after: Any) -> None:
    import wx

    wx_call_after()
    said: list[str] = []
    calls: list[tuple[str, str]] = []

    def sign_in(site: str, key: str, done: Any, failed: Any) -> None:
        calls.append((site, key))
        failed("example.com did not accept that Admin API key. Copy it again.")

    window = dialogs.GhostSignInDialog(frame, sign_in=sign_in, announce=said.append)
    assert window.dialog.GetTitle() == "Sign In to Ghost"
    assert "Settings, then Integrations" in window.intro.GetLabel()
    assert window.key.GetWindowStyle() & wx.TE_PASSWORD
    assert _label_before(window.dialog, window.site) == "Site &address:"
    assert _label_before(window.dialog, window.key) == "Admin API &key:"
    _contract(window.dialog)
    window.submit()
    assert said == ["Type your site's address, then press Sign In."] and calls == []
    window.site.SetValue("example.com")
    window.key.SetValue("id:00")
    window.submit()
    assert calls == [("example.com", "id:00")]
    assert said[-1].startswith("example.com did not accept that Admin API key")
    assert window._field_for(said[-1]) is window.key
    assert window._field_for("That address starts with http, which would send your key") is (
        window.site
    )
    # A host that contains "key" does not send a timeout to the key box.
    assert window._field_for("keystone.ghost.io took too long to answer.") is window.site
    assert window._field_for("That looks like a Content API key, which can only read.") is (
        window.key
    )
    assert window._field_for("monkey.blog does not let this key publish posts.") is window.key
    key_box = window.key
    window.show(lambda _d, _l: wx.ID_CANCEL)
    assert key_box  # emptied, then destroyed with its window


def test_places_and_the_publish_window(frame: Any) -> None:
    import wx

    places = dialogs.ghost_places("Matt's Ghost")
    assert [p.label for p in places] == [
        "Matt's Ghost, publish now",
        "Drafts on Matt's Ghost, only you can see it",
    ]
    window = dialogs.GhostPublishDialog(
        frame, signed_in_as="Signed in to Matt's Ghost.", title="Hi", places=places
    )
    assert window.dialog.GetTitle() == "Publish to Ghost"
    assert window.chosen_place() == places[1]  # first time: a draft
    _contract(window.dialog)
    assert window.ask(lambda _d, _l: wx.ID_OK) == ("Hi", places[1])
    again = dialogs.GhostPublishDialog(
        frame, signed_in_as="", title="", places=places, chosen="publish"
    )
    assert again.chosen_place() == places[0] and again.ok_button.GetLabel() == "&Publish"
    again.dialog.Destroy()


def test_result_window(frame: Any) -> None:
    window = dialogs.GhostResultDialog(
        frame,
        message="Published.",
        url="https://e/1",
        announce=print,
        copy_text=print,
        open_url=print,
    )
    assert window.dialog.GetTitle() == "Ghost Post"
    _contract(window.dialog)
    window.dialog.Destroy()


# -- the commands -------------------------------------------------------------------


class _Manager:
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


class _Host(GhostCommandsMixin):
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
        raise AssertionError("fakes stand in for every window")

    def _blog_post_source(self) -> tuple[str, str] | None:
        return self.source


def _session(destination: str = "") -> account.GhostSession:
    profile = SimpleNamespace(
        id="pub-ghost",
        site_url="https://example.com",
        account_identifier="Matt's Ghost",
        destination=destination,
        provider_id="ghost",
    )
    return account.GhostSession(profile, "id:00")  # type: ignore[arg-type]


@pytest.fixture
def windows(monkeypatch: pytest.MonkeyPatch, wx_call_after: Any) -> dict[str, Any]:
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
            return answer(seen["publish"][-1]["places"]) if callable(answer) else answer

    class Result:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen["result"].append(kwargs)

        def show(self, _show_modal: Any) -> None:
            return None

    monkeypatch.setattr(dialogs, "GhostSignInDialog", SignIn)
    monkeypatch.setattr(dialogs, "GhostPublishDialog", Publish)
    monkeypatch.setattr(dialogs, "GhostResultDialog", Result)
    monkeypatch.setattr(account, "saved_account", lambda: None)
    monkeypatch.setattr(account, "remember_destination", lambda p, k: setattr(p, "destination", k))
    return seen


def test_publish_and_draft(windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session())
    sent: list[dict[str, Any]] = []

    def create(profile: Any, key: str, **kwargs: Any) -> Any:
        sent.append({**kwargs, "key": key})
        return True, "Published on example.com.", SimpleNamespace(remote_url="https://e/p/")

    monkeypatch.setattr(publishing, "create_publishing_remote_item", create)
    windows["answer"] = lambda places: ("Hello", places[0])
    host = _Host()
    host.publish_to_ghost()
    assert windows["publish"][0]["signed_in_as"] == "Signed in to Matt's Ghost (example.com)."
    assert sent[0]["status"] == "publish" and sent[0]["key"] == "id:00"
    assert sent[0]["document_text"] == "Some *words*."
    assert windows["result"][0]["url"] == "https://e/p/"
    assert host.said == ["Sending the post to Matt's Ghost."]
    windows["answer"] = lambda places: ("Hello", places[1])
    host.publish_to_ghost()
    assert sent[1]["status"] == "draft"
    assert host.said[-1] == "Sending the post to your drafts on Matt's Ghost."
    assert host._task_manager.names == ["ghost-publish", "ghost-publish"]


def test_first_publish_signs_in_then_carries_on(windows: dict[str, Any], monkeypatch) -> None:
    monkeypatch.setattr(account, "saved_session", lambda: None)
    windows["signed_in"] = _session()
    host = _Host()
    host.publish_to_ghost()
    assert len(windows["sign_in"]) == 1 and len(windows["publish"]) == 1
    signed: list[Any] = []
    monkeypatch.setattr(account, "sign_in", lambda site, key: ("session", site, key))
    windows["sign_in"][0]["sign_in"]("https://example.com/", "id:00", signed.append, print)
    assert signed == [("session", "https://example.com/", "id:00")]
    assert host.said[-1] == "Signing in to example.com."


def test_a_refused_key_at_send_time_asks_to_sign_in_again(
    windows: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session())
    forgotten: list[Any] = []
    monkeypatch.setattr(account, "forget_key", forgotten.append)
    refused = f"example.com {api.KEY_REFUSED}. Sign in again."
    monkeypatch.setattr(
        publishing, "create_publishing_remote_item", lambda *_a, **_k: (False, refused, None)
    )
    # Send once with an edited title; cancel the second Publish window.
    windows["answer"] = lambda places: (
        ("My edited title", places[0]) if len(windows["publish"]) == 1 else None
    )
    windows["signed_in"] = _session()
    host = _Host()
    host.publish_to_ghost()
    assert len(forgotten) >= 1
    # Signing in again opens the Publish window on the title the user had edited.
    assert windows["publish"][1]["title"] == "My edited title"
    assert windows["sign_in"][0]["notice"] == (
        "example.com no longer accepts your Admin API key. Sign in again to publish."
    )


def test_a_failed_publish_says_ghosts_sentence(windows: dict[str, Any], monkeypatch) -> None:
    import quill.core.publishing as publishing

    monkeypatch.setattr(account, "saved_session", lambda: _session())
    monkeypatch.setattr(
        publishing,
        "create_publishing_remote_item",
        lambda *_a, **_k: (False, "example.com turned the post down: Validation error.", None),
    )
    windows["answer"] = lambda places: ("t", places[0])
    host = _Host()
    host.publish_to_ghost()
    assert host.said[-1] == "example.com turned the post down: Validation error."


def test_sign_out_and_safe_mode(windows: dict[str, Any], monkeypatch) -> None:
    monkeypatch.setattr(account, "sign_out", lambda _s: None)
    monkeypatch.setattr(account, "saved_session", lambda: _session())
    host = _Host()
    host.ghost_sign_out()
    assert host.said == [
        "Signed out of Matt's Ghost on this computer. The key still works until you "
        "delete the integration in Ghost Admin, under Settings, then Integrations."
    ]
    windows["answer"] = "sign_out"
    host.publish_to_ghost()
    assert len(host.said) == 2
    monkeypatch.setattr(account, "saved_session", lambda: None)
    host.ghost_sign_out()
    assert host.said[-1] == "You are not signed in to a Ghost site."
    safe = _Host()
    safe._safe_mode = True
    safe.publish_to_ghost()
    safe.ghost_sign_out()
    assert safe.said == ["Ghost publishing is off in Safe Mode."] * 2
