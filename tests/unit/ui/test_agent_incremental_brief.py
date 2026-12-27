"""Brief Me reads only actual live, same-owner conversation snapshots.

The focused tests use the real registry, model and briefing action and fake
native window/audio endpoints. No provider, microphone or display is needed.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.agent_voice_brief import BriefCursor
from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    Session,
    SessionState,
)
from quill.ui.agent_brief_host import AgentBriefActions
from quill.ui.agent_views_host import (
    LIVE_AGENT_VIEWS,
    register_live_agent_view,
    unregister_live_agent_view,
)


def _model(title: str, answer: str) -> ConversationModel:
    model = ConversationModel(Session(title=title))
    model.start_turn("Read a local document")
    model.set_state(SessionState.WORKING)
    model.append(RecordKind.ANSWER, answer)
    return model


def test_incremental_brief_tracks_state_and_request_identity() -> None:
    model = _model("Working task", "Initial result.")
    cursor = BriefCursor()
    first = cursor.prepare([model], redact=str)
    assert "Initial result." in first.text
    # Preparing without acknowledgment does not move the cursor.
    assert "Initial result." in cursor.prepare([model], redact=str).text
    cursor.acknowledge(first)
    second = cursor.prepare([model], redact=str)
    assert "No new recorded activity" in second.text
    assert "1 active conversation has" in second.text
    assert "Initial result" not in second.text
    question = model.open_request(RecordKind.QUESTION, "Which library?")
    third = cursor.prepare([model], redact=str)
    assert "Which library?" in third.text
    cursor.acknowledge(third)
    model.resolve_request(question.id, accepted=True)
    model.finish("done")
    settled = cursor.prepare([model], redact=str)
    assert "Working task. Done." in settled.text
    assert "Which library?" not in settled.text
    assert "Initial result" not in settled.text
    cursor.acknowledge(settled)
    assert "No new recorded activity" in cursor.prepare([model], redact=str).text


def test_omitted_rows_and_newer_snapshot_are_not_acknowledged() -> None:
    models = [_model(f"Job {index}", f"Answer {index}") for index in range(21)]
    cursor = BriefCursor()
    first = cursor.prepare(models, redact=str)
    assert "1 more conversation remains" in first.text
    included = {identity for identity, _ in first.seen}
    omitted = next(model for model in models if model.session.id not in included)
    shown = next(model for model in models if model.session.id in included)
    shown.append(RecordKind.ANSWER, "Late answer.")
    cursor.acknowledge(first)
    next_report = cursor.prepare(models, redact=str)
    assert len(next_report.seen) == 2
    assert omitted.session.title in next_report.text
    assert "Late answer." in next_report.text
    cursor.acknowledge(next_report)
    assert "No new recorded activity" in cursor.prepare(models, redact=str).text


def test_stale_or_foreign_report_cannot_rewind_cursor() -> None:
    model = _model("Task", "First.")
    cursor = BriefCursor()
    older = cursor.prepare([model], redact=str)
    model.append(RecordKind.ANSWER, "Newer.")
    newer = cursor.prepare([model], redact=str)
    other = BriefCursor()
    other.acknowledge(newer)
    assert "Newer." in other.prepare([model], redact=str).text
    cursor.acknowledge(newer)
    cursor.acknowledge(older)
    assert "No new recorded activity" in cursor.prepare([model], redact=str).text


class _Window:
    def __init__(self) -> None:
        self.deleting = False
        self._presentation_policy = Presenting()

    def IsBeingDeleted(self) -> bool:
        return self.deleting


class _View:
    def __init__(self, owner, model) -> None:
        self.model = model
        self.window = _Window()
        self._closed = False
        self.words: list[str] = []
        self.hooks = SimpleNamespace(owner=owner, settings=owner.settings)
        self._voice = SimpleNamespace(
            hooks=self.hooks,
            panel=SimpleNamespace(capture=SimpleNamespace(active=False)),
            continuous=None,
            deliver_reply=lambda *_args, **_kwargs: False,
        )

    def _announce(self, message: str) -> None:
        self.words.append(message)


def test_actual_action_filters_exact_owner_and_protection_and_shares_cursor() -> None:
    owner = SimpleNamespace(settings=object())
    # Deliberate equality trap: Same settings, different owner.
    foreign_owner = SimpleNamespace(settings=owner.settings)
    assert owner == foreign_owner and owner is not foreign_owner
    current = _View(owner, _model("Current", "Current result."))
    settled = _View(owner, _model("Settled", "Settled result."))
    settled.model.finish("done")
    foreign = _View(foreign_owner, _model("FOREIGN", "FOREIGN ANSWER"))
    masked = _View(owner, _model("MASKED", "MASKED ANSWER"))
    masked.window._presentation_policy = Presenting(enabled=True)
    deleting = _View(owner, _model("DELETING", "DELETING ANSWER"))
    deleting.window.deleting = True
    closed = _View(owner, _model("CLOSED", "CLOSED ANSWER"))
    closed._closed = True
    views = [current, settled, foreign, masked, deleting, closed]
    try:
        for view in views:
            register_live_agent_view(view)
        actions = AgentBriefActions(current, current.hooks)
        actions.brief()
        first = current.words[-1]
        assert "Current result." in first and "Settled result." in first
        assert "Closed or archived conversations are not included." in first
        assert all(name not in first for name in ("FOREIGN", "MASKED", "DELETING", "CLOSED"))
        AgentBriefActions(settled, settled.hooks).brief()
        assert "No new recorded activity" in settled.words[-1]
        assert "Current result" not in settled.words[-1]
        assert "Settled result" not in settled.words[-1]
        # A protected conversation wasn't silently marked seen.
        masked.window._presentation_policy = Presenting()
        actions.brief()
        assert "MASKED ANSWER" in current.words[-1]
        # Origin protection prevents even inspecting another visible model.
        current.window._presentation_policy = Presenting(enabled=True)
        settled.model.append(RecordKind.ANSWER, "Private new result.")
        actions.brief()
        assert current.words[-1].startswith("Exit Presenting")
        current.window._presentation_policy = Presenting()
        current._voice.continuous = SimpleNamespace(active=True)
        actions.brief()
        assert current.words[-1].startswith("Stop continuous")
        current._voice.continuous = None
        actions.brief()
        assert "Private new result." in current.words[-1]
        # Settings replacement invalidates prior hooks and their read scope.
        owner.settings = object()
        actions.brief()
        assert current.words[-1].startswith("The active settings changed")
    finally:
        for view in views:
            unregister_live_agent_view(view)
        assert all(view.model.session.id not in LIVE_AGENT_VIEWS for view in views)


def test_brief_uses_local_narrator_and_does_not_acknowledge_failed_delivery() -> None:
    from quill.core.ai.agent_voice_scope import LOCAL_NARRATOR_ROLE

    owner = SimpleNamespace(settings=object())
    view = _View(owner, _model("Task", "Result should not be lost."))
    roles = []

    def refused(text, fallback_text, **kwargs):
        assert text == fallback_text
        roles.append(kwargs["role"])
        return False

    view._voice.deliver_reply = refused
    register_live_agent_view(view)
    try:
        actions = AgentBriefActions(view, view.hooks)
        original_announce = view._announce

        def unavailable(_text):
            raise RuntimeError("announcement endpoint unavailable")

        view._announce = unavailable
        with pytest.raises(RuntimeError):
            actions.brief()
        view._announce = original_announce
        actions.brief()
        assert "Result should not be lost." in view.words[-1]
        assert roles == [LOCAL_NARRATOR_ROLE, LOCAL_NARRATOR_ROLE]
        actions.brief()
        assert "No new recorded activity" in view.words[-1]
    finally:
        unregister_live_agent_view(view)


def test_brief_never_scans_or_loads_unowned_persisted_history(tmp_path, monkeypatch) -> None:
    from quill.core.ai import agent_saved_session_index, sessions
    from quill.core.ai.agent_voice_scope import LOCAL_NARRATOR_ROLE
    from quill.core.ai.project_transcript import TurnLog, render_markdown

    # Populate the actual pre-existing application chat store, not a mock
    # history index. A completed exchange is not a settled task identity.
    chat_dir = tmp_path / sessions.SESSIONS_FOLDER
    saved = sessions.record_exchange(
        None, "PRIVATE_SAVED_CHAT_TITLE", "PRIVATE_SAVED_CHAT_ANSWER", directory=chat_dir
    )
    assert saved is not None
    assert (chat_dir / f"{saved.session_id}.json").exists()

    # The project transcript is one human-readable document per project.
    # A new task can reuse turn number 1 and overwrite this path.
    project_dir = tmp_path / "project-data" / "fixture"
    project_dir.mkdir(parents=True)
    history = project_dir / "task-history.md"
    history.write_text(
        render_markdown("Fixture", [TurnLog(1, "PRIVATE_OLD_TASK", result="Done.")]),
        encoding="utf-8",
    )
    history.write_text(
        render_markdown("Fixture", [TurnLog(1, "PRIVATE_NEW_TASK", result="Done.")]),
        encoding="utf-8",
    )
    assert "PRIVATE_NEW_TASK" in history.read_text(encoding="utf-8")

    def forbidden(*_args, **_kwargs):
        pytest.fail("Brief Me must not enumerate or deserialize the saved chat store")

    monkeypatch.setattr(sessions, "list_sessions", forbidden)
    monkeypatch.setattr(sessions, "load_session", forbidden)
    monkeypatch.setattr(agent_saved_session_index, "saved_chats", forbidden)

    # Guard both listing and raw reads beneath this synthetic app directory.
    # The existing explicit Saved Conversations UI has a separate contract.
    for name in ("open", "read_text", "read_bytes", "glob", "rglob", "iterdir"):
        original = getattr(Path, name)

        def guard(path, *args, _method=original, **kwargs):
            if path.absolute().is_relative_to(tmp_path):
                pytest.fail("Brief Me must not scan or read persisted app history")
            return _method(path, *args, **kwargs)

        monkeypatch.setattr(Path, name, guard)

    owner = SimpleNamespace(settings=object(), data_dir=tmp_path)
    view = _View(owner, _model("Live task", "Only current live results."))
    roles = []

    def local_delivery(_text, _fallback_text, **kwargs):
        roles.append(kwargs["role"])
        return False  # ordinary screen-reader fallback, no local audio

    view._voice.deliver_reply = local_delivery
    register_live_agent_view(view)
    try:
        actions = AgentBriefActions(view, view.hooks)
        actions.brief()
        assert roles == [LOCAL_NARRATOR_ROLE]
        assert "Only current live results." in view.words[-1]
        assert "Closed or archived conversations are not included." in view.words[-1]
        assert "PRIVATE_" not in view.words[-1]
        actions.brief()
        assert "No new recorded activity" in view.words[-1]
        assert "Only current live results." not in view.words[-1]
    finally:
        unregister_live_agent_view(view)
