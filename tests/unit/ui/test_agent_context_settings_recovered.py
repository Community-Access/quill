"""Explicit native adapter contracts, without opening real dialogs in headless CI."""

import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.ai.project import Project
from quill.core.ai.project_context import ProjectFileChoice, ProjectFileIndex
from quill.core.ai.project_context_draft import ProjectContextDraft
from quill.core.ai.project_run_choices import ProjectRunChoice
from quill.core.ai.project_run_settings import ProjectRunSettingsStore
from quill.ui import agent_context_controls, project_run_settings_dialog
from quill.ui.agent_context_controls import review_prepared_context


def test_picker_literal_only_returns_explicit_selection(monkeypatch):
    index = ProjectFileIndex(
        (ProjectFileChoice("a&b.txt", 4), ProjectFileChoice("other", 5)), False
    )

    def pick(*args, **kwargs):
        assert "literal" in kwargs["search_help"]
        assert kwargs["search_callback"]("&") == ["a&b.txt (4 bytes)"]
        return kwargs["search_callback"]("&")[0]

    monkeypatch.setattr(agent_context_controls, "choose_searchable_option", pick)
    assert agent_context_controls.pick_project_file(None, index) == "a&b.txt"
    monkeypatch.setattr(agent_context_controls, "choose_searchable_option", lambda *a, **k: None)
    assert agent_context_controls.pick_project_file(None, index) is None


def test_review_exact_payload_cancel_and_changed_draft_hold(tmp_path):
    (tmp_path / "file.txt").write_text("example")
    project = Project(tmp_path)
    draft = ProjectContextDraft(project)
    item = draft.add_file(project, "file.txt")
    preview = draft.prepare(project)
    seen = []

    def confirm(payload):
        seen.append(payload)
        return True

    assert review_prepared_context(draft, project, preview, confirm) == preview
    assert seen == [preview.preview]
    assert review_prepared_context(draft, project, preview, lambda _: False) is None

    def mutate(_payload):
        draft.pin(item.id, True)
        return True

    assert review_prepared_context(draft, project, preview, mutate) is None
    assert draft.items[0].pinned


def test_detected_picker_and_explicit_save_only(monkeypatch, tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    store = ProjectRunSettingsStore(tmp_path / "private", Project(root))
    choices = (ProjectRunChoice("test", "pytest", "pytest.ini"),)

    def pick(*args, **kwargs):
        assert kwargs["search_callback"]("PYTEST") == ["pytest (pytest.ini)"]
        return kwargs["initial_choices"][0]

    monkeypatch.setattr(project_run_settings_dialog, "choose_searchable_option", pick)
    assert project_run_settings_dialog.pick_detected_command(None, choices, "test") == "pytest"
    assert store.load().test == ""
    notices = []
    ended = []
    fake = SimpleNamespace(
        _store=store,
        _original=store.load(),
        _announce=notices.append,
        fields={
            "test": SimpleNamespace(GetValue=lambda: "git push origin main"),
            "build": SimpleNamespace(GetValue=lambda: ""),
        },
        EndModal=ended.append,
    )
    project_run_settings_dialog.ProjectRunSettingsDialog._save(fake, None)
    assert notices and not ended and store.load().test == ""
    fake.fields["test"] = SimpleNamespace(GetValue=lambda: "pytest")
    project_run_settings_dialog.ProjectRunSettingsDialog._save(fake, None)
    assert ended == [wx.ID_OK] and store.load().test == "pytest"


def test_default_picker_help_unchanged_and_literal_override():
    from quill.ui.searchable_picker import picker_search_help

    assert "& needs both" in picker_search_help()
    assert picker_search_help("Literal path only") == "Literal path only"


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx test requires display",
)
def test_native_context_and_command_preferences(wx_session_app, tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "file.txt").write_text("example")
    project = Project(root)
    draft = ProjectContextDraft(project)
    item = draft.add_file(project, "file.txt")
    frame = wx.Frame(None)
    controls = agent_context_controls.AgentContextControls(frame, draft, request_file=lambda: None)
    store = ProjectRunSettingsStore(tmp_path / "private", project)
    dialog = project_run_settings_dialog.ProjectRunSettingsDialog(
        frame, store, (), announce=lambda _text: None
    )
    try:
        controls.items.SetSelection(0)
        controls._pin(None)
        assert draft.items[0].id == item.id and draft.items[0].pinned
        assert controls.items.GetHelpText()
        dialog.fields["test"].ChangeValue("pytest")
        assert store.load().test == ""
        assert dialog.fields["test"].GetHelpText()
        controls._remove(None)
        assert not draft.items
    finally:
        dialog.Destroy()
        frame.Destroy()


def test_send_boundary_reviews_exact_payload_and_preserves_cancelled_draft():
    from quill.ui.agent_window import AgentWindow

    raw = "My instruction"
    value = [raw]
    starts = []
    submitted = []
    reviewed = []
    messages = []
    notices = []
    owner = SimpleNamespace(
        draft=SimpleNamespace(items=(object(),)),
        review=lambda text: (reviewed.append(text), None)[1],
        submitted=submitted.append,
    )
    fake = SimpleNamespace(
        instruction=SimpleNamespace(
            GetValue=lambda: value[0],
            Clear=lambda: value.__setitem__(0, ""),
            ChangeValue=lambda text: value.__setitem__(0, text),
        ),
        _plan_review_waiting=lambda: False,
        _views=None,
        _context_owner=owner,
        _running=False,
        _runner=None,
        _release_hold=lambda: None,
        _write_message=lambda speaker, text, **kw: messages.append((speaker, text, kw)),
        _hooks=SimpleNamespace(announce=notices.append),
        _start=lambda text, **kw: (starts.append((text, kw)), setattr(fake, "_running", True)),
    )
    from tests.unit.ui.agent_native_draft_fixtures import bind_draft

    bind_draft(fake)
    AgentWindow.send(fake)
    assert reviewed == [raw]
    assert value == [raw] and not starts and not messages and not submitted
    reviewed_payload = SimpleNamespace(
        preview=SimpleNamespace(text="Redacted context"), labels=("File: file.txt",)
    )
    owner.review = lambda text: reviewed_payload
    AgentWindow.send(fake)
    assert starts == [(raw, {"reviewed_context": reviewed_payload})]
    assert messages == [("You", raw, {"attachments": reviewed_payload.labels})]
    assert fake._last_instruction == raw
    assert submitted == [reviewed_payload] and value == [""]
    # The plan gate remains authoritative even if attachments exist.
    value[0] = "Do not send"
    fake._plan_review_waiting = lambda: True
    AgentWindow.send(fake)
    assert value == ["Do not send"] and len(starts) == 1 and notices


def test_send_rechecks_after_context_review_and_does_not_clear_queued_draft():
    from quill.ui.agent_window import AgentWindow

    text = ["Keep this draft"]
    reviewed = SimpleNamespace(
        preview=SimpleNamespace(text="Private context sentinel"), labels=("File: x",)
    )
    fake = SimpleNamespace(
        _plan_review_waiting=lambda: False,
        _views=None,
        _running=False,
        _runner=object(),
        instruction=SimpleNamespace(GetValue=lambda: text[0]),
        _context_owner=SimpleNamespace(draft=SimpleNamespace(items=(object(),))),
    )

    def review(_):
        # A task starts during the modal: nothing attached is queued.
        fake._running = True
        return reviewed

    fake._context_owner.review = review
    from tests.unit.ui.agent_native_draft_fixtures import bind_draft

    bind_draft(fake)
    AgentWindow.send(fake)
    assert text == ["Keep this draft"]
    assert not hasattr(fake, "_last_instruction")


def test_actual_message_model_retains_only_reviewed_attachment_labels():
    from quill.core.ai.conversation_model import ConversationModel
    from quill.ui.agent_window_replies import AgentRepliesMixin

    fake = SimpleNamespace(_model=ConversationModel(), _turn_reply="")
    AgentRepliesMixin._write_message(fake, "You", "Inspect document", attachments=("File: x",))
    turn = fake._model.turns[-1]
    assert turn.instruction == "Inspect document"
    assert turn.attachments == ("File: x",)
    assert "Reviewed attachment labels: File: x" in turn.records[0].classic_text
    assert turn.records[0].full_text == "Inspect document"


def test_held_plan_resume_only_sends_original_instruction():
    from quill.ui.agent_window import AgentWindow

    starts = []
    fake = SimpleNamespace(
        _running=False,
        _held="Original instruction",
        _last_plan_mode=True,
        _release_hold=lambda: None,
        _write=lambda _text: None,
        _hooks=SimpleNamespace(announce=lambda _text: None),
        _start=lambda text, **kw: starts.append((text, kw)),
    )
    AgentWindow.resume(fake)
    assert starts == [("Original instruction", {"planning": True})]
