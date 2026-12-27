"""Actual local writer and service epoch, with synthetic native owner identities."""

from types import SimpleNamespace

import pytest

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.hosted_chat import Conversation
from quill.core.announce.service import AnnouncementService
from quill.ui.agent_export_privacy import (
    EXPORT_HELD,
    export_reviewed_conversation,
    hosted_export_lease,
    legacy_export_lease,
)

PAIRS = [("You", "private question"), ("AI", "private answer")]


def _host(app):
    service = AnnouncementService([])
    model = Conversation()
    model.add("user", PAIRS[0][1])
    model.add("assistant", PAIRS[1][1])
    owner = SimpleNamespace(settings=object())
    owner._frame = SimpleNamespace(_announcement_service=service, frame=object())
    binding = SimpleNamespace(
        closed=False,
        hooks=SimpleNamespace(owner=owner, settings=owner.settings, announcements=service, app=app),
    )
    view = SimpleNamespace(_voice=binding, model=model.model)
    window = SimpleNamespace(_views=view, _conversation=model)
    return window, owner, service


def _legacy():
    service = AnnouncementService([])
    owner = SimpleNamespace(settings=object(), frame=object(), _announcement_service=service)
    owner._announce_service = lambda: owner._announcement_service
    conversation = Conversation()
    chat = SimpleNamespace(
        dialog=object(),
        _presentation_owner=owner,
        _model=conversation.model,
        _transcript=list(PAIRS),
    )
    owner._ask_quill_dialog = chat
    return chat, owner, service


@pytest.mark.parametrize("app", ["quill", "lite", "legacy"])
def test_fresh_export_and_cancel(tmp_path, app):
    if app == "legacy":
        window, _, _ = _legacy()
        make_lease = legacy_export_lease
    else:
        window, _, _ = _host(app)
        make_lease = hosted_export_lease
    output = tmp_path / "chat.txt"
    said = []
    lease = make_lease(window)
    assert (
        export_reviewed_conversation(
            PAIRS, lambda: output, said.append, default_name="Chat", lease=lease
        )
        == output
    )
    assert "private answer" in output.read_text(encoding="utf-8")
    assert said == ["Exported 2 messages to chat.txt."]
    assert not lease.valid
    said.clear()
    lease = make_lease(window)
    assert (
        export_reviewed_conversation(
            PAIRS, lambda: None, said.append, default_name="Chat", lease=lease
        )
        is None
    )
    assert not lease.valid and not said


@pytest.mark.parametrize("app", ["quill", "lite", "legacy"])
@pytest.mark.parametrize("change", ["epoch", "owner", "model", "closed", "settings", "records"])
def test_modal_stale_snapshot_never_overwrites(tmp_path, app, change):
    legacy = app == "legacy"
    window, owner, service = _legacy() if legacy else _host(app)
    make_lease = legacy_export_lease if legacy else hosted_export_lease
    output = tmp_path / "chat.txt"
    output.write_text("existing", encoding="utf-8")
    said = []

    def choose():
        if change == "epoch":
            service.set_presentation_protection(Presenting(enabled=True))
            service.set_presentation_protection(None)
        elif change == "owner":
            if legacy:
                owner._ask_quill_dialog = object()
            else:
                window._views._voice.hooks.owner = object()
        elif change == "model":
            if legacy:
                window._model = Conversation().model
            else:
                window._conversation = Conversation()
        elif change == "closed":
            if legacy:
                window._closed = True
            else:
                window._views._voice.closed = True
        elif change == "settings":
            owner.settings = object()
        elif legacy:
            window._transcript.append(("AI", "new text"))
        else:
            window._conversation.add("assistant", "new text")
        return output

    lease = make_lease(window)
    assert lease.valid
    assert (
        export_reviewed_conversation(PAIRS, choose, said.append, default_name="Chat", lease=lease)
        is None
    )
    assert output.read_text(encoding="utf-8") == "existing"
    assert said == [EXPORT_HELD]


def test_unverified_or_protected_does_not_open_chooser():
    window, _, service = _host("quill")
    service.set_presentation_protection(Presenting(enabled=True))
    said = []
    for lease in (None, hosted_export_lease(window)):
        assert (
            export_reviewed_conversation(
                PAIRS,
                lambda: pytest.fail("must not open Save As"),
                said.append,
                default_name="Chat",
                lease=lease,
            )
            is None
        )
    assert said == [EXPORT_HELD, EXPORT_HELD]
