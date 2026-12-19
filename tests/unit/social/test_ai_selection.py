"""Social commands with fake accounts, a local picture and no external service."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.apps.social.keymap import Keymap
from quill.apps.social.model import Draft, Media, SocialItem


def test_existing_view_shortcuts_and_ai_menu_share_one_keymap():
    keys = Keymap()
    assert keys.command_for("Ctrl+6") == "goto_6"
    assert keys.command_for("Ctrl+Shift+8") == "tools.hosted_ai_chat_key"
    assert keys.command_for("Ctrl+F8") == "tools.hosted_ai_which"
    assert keys.command_for("Ctrl+Shift+F8") == "tools.hosted_ai_choose"
    assert keys.command_for("Ctrl+F5") == "social.describe"


def test_ask_uses_only_this_selection_and_this_account(monkeypatch):
    from quill.apps.social.ui.ai import SocialAiMixin
    from quill.core.ai.copilot_auth import CLIENT_IDS
    from quill.ui import hosted_ai_app_ask

    class Frame(SocialAiMixin):
        def _ai_safe_mode(self):
            return False

        def _current_item(self):
            return self._items[0]

    frame = Frame()
    assert frame._ai_host().ai_agent_name == "QUILL Social"
    assert CLIENT_IDS[frame._ai_host().ai_agent_name]
    frame._items = [
        SocialItem(account_id="a", thread_root="10", text="A robin at noon"),
        SocialItem(account_id="b", thread_root="10", text="Other profile"),
        SocialItem(account_id="a", thread_root="15", text="Unrelated"),
        SocialItem(account_id="a", thread_root="10", text="A thrush replied"),
    ]
    calls = []
    monkeypatch.setattr(hosted_ai_app_ask, "open_app_ask", lambda host, **kw: calls.append(kw))
    frame.current_scope = "home:all"
    frame.cmd_ai_chat_key()
    item = calls.pop()["facts"]
    assert item("", "").facts[0].value == "A robin at noon"
    frame.current_scope = "thread:10"
    frame.cmd_ai_chat_key()
    thread = calls.pop()["facts"]
    frame._items.clear()
    assert thread("", "").facts[0].value == "A robin at noon\n\nA thrush replied"
    assert item("", "").facts[0].value == "A robin at noon"


@pytest.mark.parametrize("action", ["publish", "schedule"])
def test_declined_review_does_not_send_or_queue(action, monkeypatch):
    import wx

    from quill.apps.social.ui import composer

    draft = Draft(text="Morning", targets=["a"], media=[Media(alt_text="A robin")])
    seen = []

    def refuse(text, title, style, parent):
        seen.append((text, style))
        return wx.NO

    monkeypatch.setattr(composer, "show_message_box", refuse)
    dialog = SimpleNamespace(
        _build_draft=lambda: draft,
        _accounts=[SimpleNamespace(account_id="a", label="Sample", network="mock")],
        schedule_date=SimpleNamespace(GetValue=lambda: "2032-01-01"),
        schedule_time=SimpleNamespace(GetValue=lambda: "10:15"),
        EndModal=lambda result: pytest.fail("declining must leave the draft editable"),
    )
    composer.ComposerDialog._finish(dialog, action)
    text, style = seen[0]
    assert style & wx.NO_DEFAULT
    assert all(s in text for s in ("Morning", "A robin", "Sample", "public"))
    assert not hasattr(dialog, "result_action")


def test_proposal_waits_for_explicit_yes_and_never_posts():
    from quill.apps.social.ui.ai import review_alt

    image = Media(alt_text="Original")
    read = []
    answer = "Two robins on a branch."
    assert not review_alt(
        [image], image, "Original", answer, lambda text: read.append(text) or False
    )
    assert answer in read[0] and image.alt_text == "Original"
    assert not review_alt([], image, "Original", answer, lambda text: True)
    assert review_alt([image], image, "Original", answer, lambda text: True)
    assert image.alt_text == answer


def test_ai_menu_uses_shared_connection_and_which_commands(monkeypatch):
    from quill.apps.social.ui.ai import SocialAiMixin
    from quill.apps.social.ui.frame_commands import SocialCommandsMixin

    spoken = []
    choices = []

    class Frame(SocialAiMixin):
        keymap = Keymap()
        announcer = SimpleNamespace(say=lambda text, level: spoken.append(text))
        _safe_mode = False

        def _command_handlers(self):
            return {k: getattr(self, method) for k, _, method in self._AI_ROWS}

    frame = Frame()
    frame._ai_host().ai_service = SimpleNamespace(which_ai=lambda: "Mock connection.")
    monkeypatch.setattr(frame, "_ai_open_choose", lambda: choices.append("choose"))
    for key in ("Ctrl+F8", "Ctrl+Shift+F8"):
        assert SocialCommandsMixin._dispatch(frame, frame.keymap.command_for(key))
    assert spoken == ["Mock connection."] and choices == ["choose"]


@pytest.mark.parametrize("outcome", ["decline", "accept", "remove", "change", "safe"])
def test_picture_request_checks_consent_and_selection_before_sending(
    outcome, monkeypatch, tmp_path, wx_call_after
):
    from quill.apps.social.ui import ai
    from quill.core.ai import picture_prep
    from quill.ui import hosted_ai_picture_consent, update_download

    calls = []
    output = []
    work = []
    photo = tmp_path / "test.png"
    photo.write_bytes(b"fixture content")
    image = Media(local_path=str(photo))
    editor = SimpleNamespace(_media=[image])

    def describe(path, prompt, **kw):
        calls.append((path, path.read_bytes()))
        kw["on_done"]("A sparrow.")

    service = SimpleNamespace(
        connection_in_use="own_key",
        own_key_provider="openai",
        capability_record=lambda key: object(),
        describe_image=describe,
    )

    class Frame(ai.SocialAiMixin):
        _closing = False
        _safe_mode = outcome == "safe"
        announcer = SimpleNamespace(say=lambda *args: None, error=lambda message: None)

        def _ai_ready(self):
            return True

        def _ai_capable(self, capability):
            return capability == "pictures"

    frame = Frame()
    frame._ai_host().ai_service = service
    monkeypatch.setattr(
        hosted_ai_picture_consent, "ask_picture_consent", lambda app, key: outcome != "decline"
    )
    wx_call_after()
    monkeypatch.setattr(
        picture_prep,
        "prepare_request",
        lambda blobs, caps: SimpleNamespace(
            images=[SimpleNamespace(mime="image/png", data=blobs[0])]
        ),
    )
    monkeypatch.setattr(
        update_download,
        "thread_submit",
        lambda name, fn, **kw: work.append(lambda: kw["on_success"](name, fn())),
    )
    frame._picture_request(image, editor, True, output.append)
    if outcome in ("decline", "safe"):
        assert not work and not calls
        return
    if outcome == "remove":
        editor._media.clear()
    if outcome == "change":
        service.own_key_provider = "gemini"
    work.pop()()
    if outcome == "accept":
        assert output == ["A sparrow."] and len(calls) == 1
        name, data = calls[0]
        assert data == b"fixture content" and not name.exists()
    else:
        assert not calls and not output


def test_feed_description_is_requested_once_with_public_media_only(monkeypatch):
    from quill.apps.social.ui import ai
    from quill.core import net_public
    from quill.ui import hosted_ai_app_ask

    item = SocialItem(media=[Media(uri="https://example.org/post.png", local_path="unused")])
    read = []
    output = []

    class Frame(ai.SocialAiMixin):
        _safe_mode = False

        def _current_item(self):
            return item

        def _picture_request(self, image, owner, local, deliver):
            assert not local
            assert ai._read_picture(image, local) == b"example"
            deliver("Songbird")

    def public(url, **options):
        read.append(url)
        return SimpleNamespace(body=b"example")

    monkeypatch.setattr(net_public, "fetch", public)
    monkeypatch.setattr(
        hosted_ai_app_ask, "show_picture_answer", lambda frame, text: output.append(text)
    )
    frame = Frame()
    monkeypatch.setattr(ai, "show_message_box", lambda *args: ai.wx.CANCEL)
    frame.cmd_describe_picture()
    assert not read
    monkeypatch.setattr(ai, "show_message_box", lambda *args: ai.wx.YES)
    frame.cmd_describe_picture()
    assert read == ["https://example.org/post.png"] and output == ["Songbird"]
