"""Headless tests for translated_speech_runner (no wx app needed)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import quill.ui.batch_speech_runner as batch
import quill.ui.translated_speech_runner as tsr
from quill.ui.translated_speech_export_dialog import TranslatedSpeechRequest


def _frame(tmp_path: Path, modified: bool = False) -> SimpleNamespace:
    captured: dict = {}

    def _run_bg(label, work, on_success, **kw):
        captured["label"] = label
        result = work(lambda *a, **k: None)
        on_success(result)
        captured["result"] = result

    return SimpleNamespace(
        document=SimpleNamespace(path=tmp_path / "doc.md", modified=modified),
        settings=SimpleNamespace(
            read_aloud_rate=200,
            read_aloud_kokoro_speed=1.0,
            batch_speech_article_gap_ms=1200,
            batch_speech_sentence_gap_ms=0,
            batch_speech_tail_padding_ms=300,
            pronunciation_enabled=False,
            pronunciation_enabled_dictionary_ids=[],
        ),
        frame=object(),
        _wx=SimpleNamespace(ICON_INFORMATION=0, OK=0, ICON_QUESTION=0, YES_NO=0, CANCEL=2, YES=1),
        _show_message_box=lambda *a, **k: 0,
        _set_status=lambda _m: None,
        _run_background_task=_run_bg,
        _captured=captured,
    )


def test_unsaved_empty_buffer_warns(tmp_path: Path) -> None:
    # Unsaved document with an empty buffer: warn instead of exporting nothing.
    # (A non-empty unsaved buffer now exports without forcing a save.)
    frame = _frame(tmp_path)
    frame.document.path = None
    frame.editor = SimpleNamespace(GetValue=lambda: "   ")
    msgs: list[str] = []
    frame._show_message_box = lambda msg, *a, **k: msgs.append(msg) or 0
    tsr.run_translated_speech_export(frame)
    assert msgs and "nothing to export" in msgs[0].lower()


def test_run_invokes_export_translations(tmp_path: Path, monkeypatch) -> None:
    src = tmp_path / "doc.md"
    src.write_text("# Hi\n\nbody\n", encoding="utf-8")
    frame = _frame(tmp_path)

    seen: dict = {}

    def _fake_export(frame_, req, source, base_final, suffix, sound, opts_fn, for_lang, bl):
        seen["targets"] = req.translation_targets
        seen["suffix"] = suffix
        seen["source"] = source
        return 3

    monkeypatch.setattr(batch, "_export_translations", _fake_export)
    monkeypatch.setattr(batch, "_build_translator", lambda req: lambda name: lambda t: t)
    monkeypatch.setattr(batch, "confirm_cloud_cost", lambda *a, **k: True)

    request = TranslatedSpeechRequest(targets=(("es", "espeak", "es"),), output_format="mp3")
    tsr._run(
        frame,
        request,
        read_source=src,
        out_dir=src.parent,
        stem=src.stem,
        cleanup_source=False,
    )
    assert seen["targets"] == (("es", "espeak", "es"),)
    assert seen["suffix"] == ".mp3" and seen["source"] == src
    assert frame._captured["result"] == 3


def _unsaved_frame_declining(tmp_path: Path, monkeypatch, *, decline: str) -> tuple:
    """An unsaved buffer driven through the menu entry point, declined at *decline*."""
    import quill.ui.translation_destination as destination

    frame = _frame(tmp_path)
    frame.document.path = None
    frame.editor = SimpleNamespace(GetValue=lambda: "Private unsaved draft.")
    frame._show_modal_dialog = lambda *_a, **_k: 0
    request = TranslatedSpeechRequest(targets=(("es", "espeak", "es"),), output_format="mp3")

    class _Dialog:
        open_studio_requested = False

        def __init__(self, *_a, **_k) -> None:
            pass

        def show(self, _show_modal):
            return request

    written: list[Path] = []
    real_write = tsr._write_temp_source

    def _spy_write(text: str) -> Path:
        path = real_write(text)
        written.append(path)
        return path

    monkeypatch.setattr(tsr, "TranslatedSpeechExportDialog", _Dialog)
    monkeypatch.setattr(tsr, "_prompt_output_folder", lambda _f: tmp_path)
    monkeypatch.setattr(tsr, "_write_temp_source", _spy_write)
    monkeypatch.setattr(
        destination, "confirm_translation_destination", lambda *_a: decline != "destination"
    )
    monkeypatch.setattr(batch, "_build_translator", lambda req: lambda name: lambda t: t)
    monkeypatch.setattr(batch, "confirm_cloud_cost", lambda *a, **k: decline != "cost")
    exported: list[object] = []
    monkeypatch.setattr(batch, "_export_translations", lambda *a: exported.append(a) or 1)
    statuses: list[str] = []
    frame._set_status = statuses.append
    return frame, written, exported, statuses


def test_declining_the_cost_prompt_removes_the_unsaved_temp_source(
    tmp_path: Path, monkeypatch
) -> None:
    # #4705 row 9: the buffer is written to %TEMP% before the cost prompt; saying
    # No there must not leave the unsaved text behind.
    frame, written, exported, statuses = _unsaved_frame_declining(
        tmp_path, monkeypatch, decline="cost"
    )
    tsr.run_translated_speech_export(frame)
    assert written, "the entry point should have staged the buffer"
    assert not written[0].exists() and not written[0].parent.exists()
    assert exported == [] and "label" not in frame._captured
    assert statuses == ["Translated speech export cancelled"]


def test_declining_the_destination_removes_the_unsaved_temp_source(
    tmp_path: Path, monkeypatch
) -> None:
    frame, written, exported, _statuses = _unsaved_frame_declining(
        tmp_path, monkeypatch, decline="destination"
    )
    tsr.run_translated_speech_export(frame)
    assert written and not written[0].parent.exists()
    assert exported == []


def test_accepted_unsaved_export_still_runs_and_then_cleans_up(tmp_path: Path, monkeypatch) -> None:
    frame, written, exported, _statuses = _unsaved_frame_declining(
        tmp_path, monkeypatch, decline="nothing"
    )
    tsr.run_translated_speech_export(frame)
    assert len(exported) == 1
    assert written and not written[0].parent.exists()


def test_declining_keeps_a_saved_documents_own_file(tmp_path: Path, monkeypatch) -> None:
    src = tmp_path / "doc.md"
    src.write_text("# Hi\n", encoding="utf-8")
    frame = _frame(tmp_path)
    monkeypatch.setattr(batch, "_build_translator", lambda req: lambda name: lambda t: t)
    monkeypatch.setattr(batch, "confirm_cloud_cost", lambda *a, **k: False)
    request = TranslatedSpeechRequest(targets=(("es", "espeak", "es"),), output_format="mp3")
    tsr._run(frame, request, read_source=src, out_dir=tmp_path, stem="doc", cleanup_source=False)
    assert src.exists()
