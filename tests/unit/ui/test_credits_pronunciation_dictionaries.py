"""Audiobook credits are spoken with the run's pronunciation dictionaries (#3326).

The opening and closing credits name the title, author and narrator; a
dictionary that fixes how a name is said must fix it there too, exactly as it
does in the body chapters. Driven through the batch runner's own book path with
a fake synthesizer, so the test proves the wiring, not just the helper.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest


class _FakeProgressDialog:
    def __init__(self, parent, title, message, on_cancel=None, status_fn=None, **kw):
        self.on_cancel = on_cancel

    def set_progress(self, percent, message=None):
        pass

    def update_message(self, message):
        pass

    def show(self):
        pass

    def close(self):
        pass


def _frame() -> SimpleNamespace:
    return SimpleNamespace(
        settings=SimpleNamespace(pronunciation_enabled=True),
        _wx=SimpleNamespace(CallAfter=lambda fn, *a: fn(*a)),
        _set_status=lambda _msg: None,
        _run_background_task=lambda label, work, on_success, **kw: on_success(
            work(lambda *a: None)
        ),
        _announce=lambda _msg: None,
        frame=None,
    )


def _req(folder: Path):
    from quill.ui.audio_studio.request import BatchSpeechRequest

    return BatchSpeechRequest(
        source_folder=folder,
        recursive=False,
        extensions=(".md",),
        engine="sapi5",
        voice="",
        rate=200,
        speed=1.0,
        output_format="mp3",
        sound_enabled=False,
        sound_volume=100,
        article_gap_ms=1200,
        sentence_gap_ms=0,
        tail_padding_ms=300,
        speak_headings=True,
        skip_existing=False,
        make_book=True,
        book_credits=True,
        book_title="Siobhan's Garden",
        book_author="Niamh Ó Súilleabháin",
        book_narrator="Aoife",
    )


def test_credits_use_the_same_pronunciation_dictionaries_as_the_body(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.speech.chapter_assemble as chapter_assemble
    import quill.core.speech.document_speech as document_speech
    import quill.ui.ai_transcribe_dialog as ai_transcribe_dialog
    from quill.ui import batch_speech_runner as bsr

    (tmp_path / "one.md").write_text("# One\n\nSiobhan walked.\n", encoding="utf-8")

    sentinel = [object()]  # stands in for the resolved, enabled dictionaries
    monkeypatch.setattr(bsr, "_active_pronunciation_dictionaries", lambda *a, **k: sentinel)
    monkeypatch.setattr(ai_transcribe_dialog, "AIProgressDialog", _FakeProgressDialog)

    calls: dict[str, object] = {}

    def _fake_synth(src, staged, spec, opts, *, on_progress=None, **kw):
        calls[Path(src).name] = kw.get("pronunciation_dictionaries")
        Path(staged).parent.mkdir(parents=True, exist_ok=True)
        Path(staged).write_bytes(b"fake-audio")
        return chapter_assemble.ChapterAssembleResult(
            output_path=Path(staged), chapters=[], section_count=0
        )

    monkeypatch.setattr(document_speech, "synthesize_document_to_chaptered_file", _fake_synth)

    assembled: list[list[Path]] = []

    def _fake_assemble(req, audio, log, *, plan=None, cancel_event=None):
        assembled.append(list(audio))
        return "built"

    monkeypatch.setattr(bsr, "_assemble_book", _fake_assemble)

    bsr._run(_frame(), _req(tmp_path))

    # The body chapter and both credits were synthesized...
    assert "one.md" in calls
    assert "Opening credits.txt" in calls and "Closing credits.txt" in calls
    # ...all with the one resolved dictionary set, not the credits without any.
    assert calls["one.md"] is sentinel
    assert calls["Opening credits.txt"] is sentinel
    assert calls["Closing credits.txt"] is sentinel
    # And the credits really became the book's first and last chapters.
    assert assembled and assembled[0][0].name == "Opening credits.wav"
    assert assembled[0][-1].name == "Closing credits.wav"


def test_synthesize_credit_files_forwards_dictionaries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.speech.document_speech as document_speech
    from quill.core.speech.credits import synthesize_credit_files

    seen: list[object] = []

    def _fake_synth(src, out, spec, options, **kw):
        seen.append(kw.get("pronunciation_dictionaries"))
        Path(out).write_bytes(b"x")

    monkeypatch.setattr(document_speech, "synthesize_document_to_chaptered_file", _fake_synth)
    dicts = [object()]
    synthesize_credit_files(
        "T", "A", "N", object(), object(), tmp_path, pronunciation_dictionaries=dicts
    )
    assert seen == [dicts, dicts]

    seen.clear()
    synthesize_credit_files("T", "", "", object(), object(), tmp_path / "again")
    assert seen == [None, None]  # the old call shape still works, unchanged
