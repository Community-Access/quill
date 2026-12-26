"""Saved chat opens via the existing hosted frame only after explicit navigation."""

from types import SimpleNamespace

from quill.core.ai import sessions
from quill.core.ai.conversation_model import ConversationModel
from quill.ui import native_agent_views as views


def test_hosted_saved_route_never_replaces_unsent_draft_or_live_reply(tmp_path, monkeypatch):
    stored = sessions.new_session("Existing chat")
    sessions.save_session(stored, directory=tmp_path)
    spoken, opened = [], []
    draft = ["My draft"]
    window = SimpleNamespace(
        _conversation=SimpleNamespace(model=ConversationModel()),
        _transcript=object(),
        _store=tmp_path,
        _session=None,
        _message=SimpleNamespace(GetValue=lambda: draft[0]),
        _busy=False,
        _announce=spoken.append,
        load_session=opened.append,
    )
    monkeypatch.setattr(views, "NativeAgentViews", lambda *args, **kwargs: kwargs)
    adapter = views.hosted_chat_views(window, object(), object(), ask=False)
    open_saved = adapter["open_saved"]
    identity = "stored-chat:" + stored.session_id
    open_saved(identity)
    assert not opened
    assert draft == ["My draft"]
    draft[0] = ""
    window._busy = True
    open_saved(identity)
    assert not opened
    window._busy = False
    open_saved(identity)
    assert opened == [stored]
    sessions.delete_session(stored.session_id, directory=tmp_path)
    open_saved(identity)
    assert opened == [stored]
    assert "no longer available" in spoken[-1]
