"""The Micropub windows: labels, access keys, help, the browser way in, and the places."""

from __future__ import annotations

import re
from typing import Any

import pytest

from quill.core.micropub.api import MicropubDestination
from quill.core.micropub.provider import place_key
from quill.ui import micropub_dialogs as dialogs

DESTINATIONS = [
    MicropubDestination("https://matt.micro.blog/", "matt.micro.blog"),
    MicropubDestination("https://work.example/", "Work Log"),
]


@pytest.fixture
def frame(wx_session_app: Any) -> Any:
    import wx

    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText stores nothing without one, as at activation
    window = wx.Frame(None)
    yield window
    window.Destroy()


def _labels(dialog: Any) -> list[str]:
    return [child.GetLabel() for child in dialog.GetChildren() if child.GetLabel()]


def _contract(dialog: Any) -> None:
    import wx

    keys = []
    for label in _labels(dialog):
        match = re.search(r"&(\w)", label)
        if match:
            keys.append(match.group(1).lower())
        if label.replace("&", "") in ("Cancel", "Close"):
            assert "&" not in label, label  # Escape serves them (GATE-14)
    assert len(keys) == len(set(keys)), keys
    for child in dialog.GetChildren():
        if isinstance(child, (wx.TextCtrl, wx.ListBox, wx.Button)):
            assert child.GetHelpText().strip(), child.GetLabel() or child.GetName()


def _label_before(dialog: Any, control: Any) -> str:
    import wx

    children = list(dialog.GetChildren())
    before = children[children.index(control) - 1]
    assert isinstance(before, wx.StaticText), type(before)
    return str(before.GetLabel())


def _sign_in(frame: Any, said: list[str], *, answer: Any = None, **kwargs: Any) -> Any:
    calls: dict[str, list[Any]] = {"token": [], "browser": [], "cancelled": []}

    def with_token(site: str, token: str, done: Any, failed: Any) -> None:
        calls["token"].append((site, token))
        failed(answer) if isinstance(answer, str) else done(answer)

    def with_browser(site: str, done: Any, failed: Any) -> Any:
        calls["browser"].append(site)
        return lambda: calls["cancelled"].append(site)

    window = dialogs.MicropubSignInDialog(
        frame, sign_in=with_token, browser_sign_in=with_browser, announce=said.append, **kwargs
    )
    window.calls = calls
    return window


def test_sign_in_window_shape(frame: Any) -> None:
    import wx

    window = _sign_in(frame, [])
    assert window.dialog.GetTitle() == "Sign In to Micro.blog or Micropub"
    assert window.site.GetValue() == "micro.blog"
    assert window.token.GetWindowStyle() & wx.TE_PASSWORD
    assert "Account, then App tokens" in window.intro.GetLabel()
    assert _label_before(window.dialog, window.site) == "Site &address:"
    assert _label_before(window.dialog, window.token) == "App &token:"
    assert window.browser_button.GetLabel() == "Sign In with &Browser"
    _contract(window.dialog)
    window.dialog.Destroy()


def test_a_pasted_token_signs_in_and_does_not_outlive_the_window(frame: Any) -> None:
    import wx

    session = object()
    window = _sign_in(frame, [], answer=session)
    window.token.SetValue("  tok  ")

    def show_modal(_dialog: Any, label: str) -> int:
        assert label == "Sign In to Micro.blog or Micropub"
        window.submit()
        return wx.ID_OK

    token_box = window.token
    assert window.show(show_modal) is session
    assert window.calls["token"] == [("micro.blog", "tok")]
    assert token_box


def test_a_missing_token_is_named_and_nothing_is_sent(frame: Any, wx_call_after: Any) -> None:
    wx_call_after()
    said: list[str] = []
    window = _sign_in(frame, said)
    window.submit()
    assert said == ["Type your app token, then press Sign In."]
    assert window.calls["token"] == []
    window.dialog.Destroy()


def test_a_refused_token_puts_the_caret_back_in_the_token_box(
    frame: Any, wx_call_after: Any
) -> None:
    wx_call_after()
    said: list[str] = []
    message = "micro.blog did not accept that token. Check it and try again."
    window = _sign_in(frame, said, answer=message)
    window.token.SetValue("bad")
    window.submit()
    assert said == [message] and window.status.GetLabel() == message
    assert window._field_for(message) is window.token
    assert window._field_for("Could not reach example.com.") is window.site
    http = "That address starts with http, which would send your token unprotected."
    assert window._field_for(http) is window.site
    window.dialog.Destroy()


class _Activate:
    def __init__(self, active: bool) -> None:
        self.active = active

    def GetActive(self) -> bool:  # noqa: N802 - wx's name
        return self.active

    def Skip(self) -> None:  # noqa: N802 - wx's name
        return None


def test_a_browser_answer_waits_until_the_person_comes_back(
    frame: Any, wx_call_after: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Said while the browser is in front, it would be lost; it is said on return."""
    wx_call_after()
    said: list[str] = []
    window = _sign_in(frame, said, site="example.com")
    monkeypatch.setattr(window.dialog, "IsActive", lambda: False)
    monkeypatch.setattr(window.dialog, "RequestUserAttention", lambda *_a: None)
    window.sign_in_with_browser()
    said.clear()
    window._browser_failed("You did not let QUILL post to example.com. Nothing was saved.")
    assert said == []  # not over the browser
    assert window._status_text.startswith("You did not let QUILL post")
    assert window.site.IsEditable()  # ready to try again
    window._on_activate(_Activate(True))
    assert said == ["You did not let QUILL post to example.com. Nothing was saved."]
    window._on_activate(_Activate(True))
    assert len(said) == 1  # once
    session = object()
    window.sign_in_with_browser()
    ended: list[int] = []
    monkeypatch.setattr(window.dialog, "IsModal", lambda: True)
    monkeypatch.setattr(window.dialog, "EndModal", ended.append)
    window._browser_succeeded(session)
    assert ended == [] and window.session is session
    assert window._status_text == "Signed in. Come back to QUILL to carry on."
    window._on_activate(_Activate(True))
    assert len(ended) == 1
    window.dialog.Destroy()


def test_an_ended_sign_in_is_read_before_the_intro(frame: Any) -> None:
    notice = "Your sign-in to micro.blog has ended. Sign in again to publish."
    window = _sign_in(frame, [], notice=notice)
    children = list(window.dialog.GetChildren())
    assert children.index(window.status) < children.index(window.intro)
    window.dialog.Destroy()


def test_browser_sign_in_needs_only_the_site_and_cancel_stops_it(
    frame: Any, wx_call_after: Any
) -> None:
    import wx

    wx_call_after()
    said: list[str] = []
    window = _sign_in(frame, said, site="example.com")
    window.sign_in_with_browser()
    assert window.calls["browser"] == ["example.com"]
    waiting = (
        "Waiting for you to approve QUILL in your browser. Press Escape to stop "
        "and close this window."
    )
    assert said == [waiting]
    # Pending: read-only, not disabled, and a second press starts nothing but
    # says again what it is waiting for.
    assert window.site.IsEnabled() and not window.site.IsEditable()
    window.sign_in_with_browser()
    window.submit()
    assert window.calls["browser"] == ["example.com"] and window.calls["token"] == []
    assert said == [waiting] * 3
    assert window.show(lambda _d, _l: wx.ID_CANCEL) is None
    assert window.calls["cancelled"] == ["example.com"]


def test_an_ended_sign_in_is_said_by_the_window(frame: Any) -> None:
    notice = "Your sign-in to micro.blog has ended. Sign in again to publish."
    window = _sign_in(frame, [], notice=notice)
    assert window.status.GetLabel() == notice
    window.dialog.Destroy()


# -- where it goes -----------------------------------------------------------------


def test_places_are_each_blog_then_each_blogs_drafts() -> None:
    places = dialogs.micropub_places(DESTINATIONS, "micro.blog")
    assert [p.label for p in places] == [
        "matt.micro.blog, publish now",
        "Work Log, publish now",
        "Drafts on matt.micro.blog, only you can see it",
        "Drafts on Work Log, only you can see it",
    ]
    assert places[1].key == place_key(False, "https://work.example/") and places[1].public
    assert places[3].key == place_key(True, "https://work.example/") and not places[3].public
    assert places[2].spoken == "your drafts on matt.micro.blog"


def test_a_site_without_destinations_is_one_place_twice() -> None:
    places = dialogs.micropub_places([], "example.com")
    assert [p.label for p in places] == [
        "example.com, publish now",
        "Drafts on example.com, only you can see it",
    ]


def test_publish_window_starts_on_a_draft_and_keeps_alt_p(frame: Any) -> None:
    import wx

    places = dialogs.micropub_places(DESTINATIONS, "micro.blog")
    window = dialogs.MicropubPublishDialog(
        frame, signed_in_as="Signed in to micro.blog.", title="Hello", places=places
    )
    assert window.dialog.GetTitle() == "Publish to Micro.blog or Micropub"
    assert window.chosen_place() == places[2]  # first time: a draft
    assert window.ok_button.GetLabel() == "Save Draft (&P)"
    assert _label_before(window.dialog, window.where) == "&Where it goes:"
    _contract(window.dialog)
    window.where.SetSelection(1)
    window._sync_button()
    assert window.ok_button.GetLabel() == "&Publish"
    assert window.ask(lambda _d, _l: wx.ID_OK) == ("Hello", places[1])


def test_publish_window_remembers_and_signs_out(frame: Any) -> None:
    places = dialogs.micropub_places(DESTINATIONS, "micro.blog")
    window = dialogs.MicropubPublishDialog(
        frame, signed_in_as="", title="", places=places, chosen=places[1].key
    )
    assert window.chosen_place() == places[1]
    assert window.ask(lambda _d, _l: dialogs.MicropubPublishDialog.SIGN_OUT) == "sign_out"


def test_result_window(frame: Any) -> None:
    said: list[str] = []
    copied: list[str] = []
    window = dialogs.MicropubResultDialog(
        frame,
        message="Published on matt.micro.blog.",
        url="https://matt.micro.blog/1",
        announce=said.append,
        copy_text=copied.append,
        open_url=print,
    )
    assert window.dialog.GetTitle() == "Micropub Post"
    assert _label_before(window.dialog, window.report) == "&Where the post went:"
    window.copy_link()
    assert copied == ["https://matt.micro.blog/1"] and said == ["Link copied."]
    _contract(window.dialog)
    window.dialog.Destroy()
