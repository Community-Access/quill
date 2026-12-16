"""Structured recording agent, called directly with synthetic suggestions. No AI endpoint."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.ai.tool_gateway import ToolError
from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.transcription import reader_source, reader_store
from quill.core.transcription import recording_outline as outline
from quill.core.transcription.document import Section


@pytest.fixture
def session(monkeypatch, tmp_path):
    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    cues = [
        TranscriptCue(0, 2000, "I'm Jane Doe. Let's talk about seeds.", "Speaker 1"),
        TranscriptCue(3000, 5000, "Ava has planted tomatoes.", "Speaker 2"),
        TranscriptCue(7000, 9000, "Time to water.", "Speaker 1"),
    ]
    return reader_source.from_recording(cues, title="Gardens", key="Synthetic")


def suggestion(**changes):
    return {
        "summary": "Jane discusses seeds and watering.",
        "names": [{"speaker": "s1", "name": "Jane Doe", "turn": 1}],
        "sections": [{"title": "First seeds", "turn": 1}, {"title": "Watering", "turn": 3}],
        **changes,
    }


def context(accept=True):
    return SimpleNamespace(preview=Mock(return_value=accept), on_ui=lambda work, _fail: work())


@pytest.mark.parametrize("app", ["cast", "transcribe"])
def test_read_preview_then_apply_saves_without_replacing_any_words_or_times(session, app):
    before = session.doc
    ctx = context()
    read, change = outline.tools(app, session, ctx)
    assert read.app == change.app == app and change.mutating
    with pytest.raises(ToolError, match="Read"):
        change.handler(suggestion())
    assert "Jane Doe" in read.handler({})
    assert not ctx.preview.called
    change.handler(suggestion())
    assert ctx.preview.call_count == 1
    preview = ctx.preview.call_args.args[1]
    assert "Speaker 1 becomes Jane Doe" in preview and "Watering" in preview
    assert "I'm Jane" in preview
    after, cues = session.store.load_source()
    assert after.turns == before.turns and session.cues == cues
    assert after.meta == before.meta and after.display_name("s1") == "Jane Doe"
    assert [s.start_ms for s in after.sections] == [0, 7000]
    assert session.view.text.index("Jane discusses") < session.view.text.index("I'm Jane")
    assert "Jane Doe" in session.export("vtt")
    assert "Jane discusses" in session.export("html")
    with pytest.raises(ToolError, match="changed"):
        change.handler(suggestion())


@pytest.mark.parametrize(
    "bad",
    [
        {"names": [{"speaker": "s2", "name": "Ava", "turn": 2}]},
        {"names": [{"speaker": "s1", "name": "Jane Doe", "turn": 2}]},
        {"names": [{"speaker": "s1", "name": "Invented", "turn": 1}]},
        {"names": [{"speaker": "s1", "name": "Jane\nOther", "turn": 1}]},
        {"sections": [{"turn": 0, "title": "Early"}]},
        {"sections": [{"turn": 3, "title": "Last"}, {"turn": 2, "title": "Before"}]},
        {"sections": [{"turn": True, "title": "Not a number"}]},
        {"sections": [{"turn": 1, "title": "Bad\nHeading"}]},
        {"summary": ""},
    ],
)
def test_untrusted_proposals_cannot_silently_rewrite_words_or_identity(session, bad):
    with pytest.raises(ToolError):
        outline.proposal(session.doc, suggestion(**bad))
    assert session.store.load() is None


def test_existing_chapters_and_manual_names_are_authoritative(session):
    doc = replace(session.doc, sections=(Section("Included", 0),))
    with pytest.raises(ToolError, match="chapters"):
        outline.proposal(doc, suggestion())
    assert outline.proposal(doc, suggestion(sections=[]))[0].sections == doc.sections
    with pytest.raises(ToolError, match="unnamed"):
        outline.proposal(doc.rename_speaker("s1", "Jay"), suggestion(sections=[]))


def test_decline_and_an_edit_in_a_different_window_do_not_overwrite_a_transcript(session):
    reject = context(False)
    read, change = outline.tools("cast", session, reject)
    read.handler({})
    with pytest.raises(ToolError, match="declined"):
        change.handler(suggestion())
    assert session.store.load() is None
    other = reader_source.from_recording(session.cues, title="Gardens", key="Synthetic")
    ctx = context()
    ctx.preview.side_effect = lambda *_: other.rename("s2", "Morgan") or True
    read, change = outline.tools("cast", session, ctx)
    read.handler({})
    with pytest.raises(ToolError, match="changed"):
        change.handler(suggestion())
    assert session.store.load().display_name("s2") == "Morgan" and not session.doc.sections


def test_transcribe_recording_uses_the_shared_task_instead_of_an_unrelated_live_session(session):
    from quill.apps.transcribe_ai_features import TranscribeAiFeaturesMixin

    host = SimpleNamespace(_last_recording_session=session, _open_app_task=Mock())
    TranscribeAiFeaturesMixin.cmd_ai_task(host)
    spec, factory = host._open_app_task.call_args.args
    assert spec.app == "transcribe" and spec.title == outline.TITLE
    assert factory(context())[0].name == "transcribe.read_recording"


def test_an_already_stale_reader_cannot_offer_an_old_copy_to_ai(session):
    saved = replace(session.doc, extras=replace(session.doc.extras, summary="Already edited."))
    session.store.save(saved, cues=session.cues)
    ctx = context()
    read, _change = outline.tools("cast", session, ctx)
    with pytest.raises(ToolError, match="changed"):
        read.handler({})
    assert not ctx.preview.called and session.store.load() == saved
