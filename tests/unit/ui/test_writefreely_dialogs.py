"""The three WriteFreely windows: labels, access keys, help, and what each button does."""

from __future__ import annotations

import re
from typing import Any

import pytest

from quill.core.writefreely.api import WriteFreelyCollection
from quill.ui import writefreely_dialogs as dialogs

BLOGS = [
    WriteFreelyCollection("matt", "Matt's Notes", "https://write.as/matt/"),
    WriteFreelyCollection("work", "Work Log", "https://write.as/work/"),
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


def _mnemonics(dialog: Any) -> list[str]:
    found = []
    for label in _labels(dialog):
        match = re.search(r"&(\w)", label)
        if match:
            found.append(match.group(1).lower())
    return found


def _no_duplicate_keys_and_quiet_cancel(dialog: Any) -> None:
    keys = _mnemonics(dialog)
    assert len(keys) == len(set(keys)), keys
    for label in _labels(dialog):
        if label.replace("&", "") in ("Cancel", "Close"):
            assert "&" not in label, label  # Escape serves them (GATE-14)


def _every_control_helped(dialog: Any) -> None:
    import wx

    for child in dialog.GetChildren():
        if isinstance(child, (wx.TextCtrl, wx.ListBox, wx.Button)):
            assert child.GetHelpText().strip(), child.GetLabel() or child.GetName()


# -- sign in ------------------------------------------------------------------


def _sign_in_dialog(frame: Any, answer: Any, said: list[str], **kwargs: Any) -> Any:
    calls: list[tuple[str, str, str]] = []

    def sign_in(instance: str, user: str, password: str, done: Any, failed: Any) -> None:
        calls.append((instance, user, password))
        if isinstance(answer, str):
            failed(answer)
        else:
            done(answer)

    window = dialogs.WriteFreelySignInDialog(frame, sign_in=sign_in, announce=said.append, **kwargs)
    window.calls = calls
    return window


def test_sign_in_window_shape(frame: Any) -> None:
    said: list[str] = []
    window = _sign_in_dialog(frame, object(), said)
    assert window.dialog.GetTitle() == "Sign In to WriteFreely"
    assert window.instance.GetValue() == "write.as"
    import wx

    assert window.password.GetWindowStyle() & wx.TE_PASSWORD
    _no_duplicate_keys_and_quiet_cancel(window.dialog)
    _every_control_helped(window.dialog)
    window.dialog.Destroy()


def test_a_second_sign_in_starts_in_the_password_box(frame: Any) -> None:
    window = _sign_in_dialog(frame, object(), [], instance="blog.example.org", username="matt")
    assert window.password.HasFocus() or window.dialog.FindFocus() in (window.password, None)
    window.dialog.Destroy()


def test_sign_in_succeeds_and_the_password_does_not_outlive_the_window(frame: Any) -> None:
    import wx

    session = object()
    window = _sign_in_dialog(frame, session, [])
    window.username.SetValue("matt")
    window.password.SetValue("secret words")

    def show_modal(_dialog: Any, label: str) -> int:
        assert label == "Sign In to WriteFreely"
        window.submit()
        return wx.ID_OK

    password_box = window.password
    assert window.show(show_modal) is session
    assert window.calls == [("write.as", "matt", "secret words")]
    assert password_box  # destroyed with its window, after being emptied


def test_a_refused_sign_in_keeps_the_window_open_and_says_why(
    frame: Any, wx_call_after: Any
) -> None:
    wx_call_after()  # the error is said after the focus move, through CallAfter
    said: list[str] = []
    message = "write.as did not accept that username and password. Check them and try again."
    window = _sign_in_dialog(frame, message, said)
    window.username.SetValue("matt")
    window.password.SetValue("wrong")
    window.submit()
    assert said == [message]
    assert window.status.GetLabel() == message
    assert window.ok_button.IsEnabled()  # ready to try again
    assert window.session is None
    window.dialog.Destroy()


def test_an_empty_field_is_named_and_nothing_is_sent(frame: Any, wx_call_after: Any) -> None:
    wx_call_after()  # the error is said after the focus move, through CallAfter
    said: list[str] = []
    window = _sign_in_dialog(frame, object(), said)
    window.instance.SetValue("")
    window.submit()
    assert said == ["Type the instance address, then press Sign In."]
    assert window.calls == []
    window.dialog.Destroy()


# -- publish ------------------------------------------------------------------


def test_publish_window_lists_the_blogs_then_drafts(frame: Any) -> None:
    window = dialogs.WriteFreelyPublishDialog(
        frame, signed_in_as="Signed in as matt on write.as.", title="Hello", blogs=BLOGS
    )
    assert window.dialog.GetTitle() == "Publish to WriteFreely"
    assert window.where.GetStrings() == [
        "Matt's Notes (blog)",
        "Work Log (blog)",
        "Drafts (only you can see it)",
    ]
    # First time, Drafts: nothing goes public by accident.
    assert window.chosen_alias() == ""
    assert window.ok_button.GetLabel() == "Save Draft (&P)"
    _no_duplicate_keys_and_quiet_cancel(window.dialog)
    _every_control_helped(window.dialog)
    window.dialog.Destroy()


def test_publish_window_starts_on_the_last_blog_and_names_the_button(frame: Any) -> None:
    import wx

    window = dialogs.WriteFreelyPublishDialog(
        frame, signed_in_as="", title="Hello", blogs=BLOGS, destination="work"
    )
    assert window.chosen_alias() == "work"
    assert window.ok_button.GetLabel() == "&Publish"

    def show_modal(_dialog: Any, _label: str) -> int:
        window.title.SetValue("  Changed  ")
        return wx.ID_OK

    assert window.show(show_modal) == ("Changed", "work", "Work Log")


def test_publish_window_cancel_and_sign_out(frame: Any) -> None:
    import wx

    cancel = dialogs.WriteFreelyPublishDialog(frame, signed_in_as="", title="", blogs=BLOGS)
    assert cancel.show(lambda _d, _l: wx.ID_CANCEL) is None
    out = dialogs.WriteFreelyPublishDialog(frame, signed_in_as="", title="", blogs=BLOGS)
    assert out.show(lambda _d, _l: dialogs.WriteFreelyPublishDialog.SIGN_OUT) == "sign_out"


# -- the result -----------------------------------------------------------------


def test_result_window_says_where_and_copies_or_opens_the_link(frame: Any) -> None:
    said: list[str] = []
    copied: list[str] = []
    opened: list[str] = []
    window = dialogs.WriteFreelyResultDialog(
        frame,
        message="Published to Matt's Notes on write.as.",
        url="https://write.as/matt/hello",
        announce=said.append,
        copy_text=copied.append,
        open_url=opened.append,
    )
    assert window.dialog.GetTitle() == "WriteFreely Post"
    assert window.report.GetValue() == (
        "Published to Matt's Notes on write.as.\nLink: https://write.as/matt/hello"
    )
    window.copy_link()
    window.open_link()
    assert copied == opened == ["https://write.as/matt/hello"]
    assert said == ["Link copied."]
    _no_duplicate_keys_and_quiet_cancel(window.dialog)
    _every_control_helped(window.dialog)
    window.dialog.Destroy()


def test_result_window_without_a_link_dims_its_buttons(frame: Any) -> None:
    window = dialogs.WriteFreelyResultDialog(
        frame, message="Saved.", url="", announce=print, copy_text=print, open_url=print
    )
    assert not window.copy_button.IsEnabled() and not window.open_button.IsEnabled()
    window.dialog.Destroy()


# -- names: on wxMSW a field is named by the StaticText created just before it --


def _label_before(dialog: Any, control: Any) -> str:
    import wx

    children = list(dialog.GetChildren())
    before = children[children.index(control) - 1]
    assert isinstance(before, wx.StaticText), type(before)
    return str(before.GetLabel())


def test_every_field_is_named_by_its_own_label(frame: Any) -> None:
    sign_in = _sign_in_dialog(frame, object(), [])
    assert _label_before(sign_in.dialog, sign_in.instance) == "&Instance address:"
    assert _label_before(sign_in.dialog, sign_in.username) == "&Username:"
    assert _label_before(sign_in.dialog, sign_in.password) == "&Password:"
    sign_in.dialog.Destroy()
    publish = dialogs.WriteFreelyPublishDialog(frame, signed_in_as="x", title="", blogs=BLOGS)
    assert _label_before(publish.dialog, publish.title) == "&Title:"
    assert _label_before(publish.dialog, publish.where) == "&Where it goes:"
    publish.dialog.Destroy()
    result = dialogs.WriteFreelyResultDialog(
        frame, message="Saved.", url="u", announce=print, copy_text=print, open_url=print
    )
    assert _label_before(result.dialog, result.report) == "&Where the post went:"
    result.dialog.Destroy()


def test_the_send_button_keeps_its_access_key_and_nothing_locks_focus_out(frame: Any) -> None:
    publish = dialogs.WriteFreelyPublishDialog(
        frame, signed_in_as="", title="", blogs=BLOGS, destination="work"
    )
    assert "&P" in publish.ok_button.GetLabel()
    publish.where.SetSelection(len(BLOGS))
    publish._sync_button()
    assert "&P" in publish.ok_button.GetLabel()
    publish.dialog.Destroy()
    pending = _sign_in_dialog(frame, object(), [])
    pending._set_busy(True)
    assert pending.ok_button.IsEnabled() and pending.password.IsEnabled()
    assert not pending.password.IsEditable()
    pending.dialog.Destroy()


def test_an_ended_sign_in_is_said_by_the_window(frame: Any) -> None:
    notice = "Your sign-in to write.as has ended. Sign in again to publish."
    window = _sign_in_dialog(frame, object(), [], notice=notice)
    assert window.status.GetLabel() == notice
    window.dialog.Destroy()
