"""Batch speech setup failure releases what it made and reports why (#4699 D128).

The run's setup -- the chapter-sound folder, the sound itself and the word
count -- ran before the ``try`` whose ``finally`` closes the progress dialog,
the log and the scratch folder, so a failure there left all three behind. And
two runs started in the same second shared one scratch folder, so the first
to finish deleted the other's working files.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.unit.ui.test_batch_speech_runner import _FakeProgressDialog, _req


class _ClosingDialog(_FakeProgressDialog):
    closed = 0

    def close(self) -> None:
        type(self).closed += 1


def test_a_setup_failure_closes_progress_and_removes_its_scratch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.speech.batch_export as batch_export
    import quill.ui.ai_transcribe_dialog as ai_transcribe_dialog
    from quill.ui.batch_speech_runner import _run

    source = tmp_path / "docs"
    source.mkdir()
    (source / "a.md").write_text("# A\n\nText.\n", encoding="utf-8")
    scratch = tmp_path / "scratch"
    _ClosingDialog.closed = 0
    monkeypatch.setattr(ai_transcribe_dialog, "AIProgressDialog", _ClosingDialog)

    def _unreadable(_path: Path) -> int:
        raise PermissionError(13, "a.md is locked by another program")

    monkeypatch.setattr(batch_export, "count_document_words", _unreadable)
    failures: list[BaseException] = []

    def _background(label, work, on_success, **_kw):
        try:
            on_success(work(lambda *a: None))
        except BaseException as exc:  # what the task manager reports
            failures.append(exc)

    frame = SimpleNamespace(
        settings=SimpleNamespace(pronunciation_enabled=False),
        _wx=SimpleNamespace(CallAfter=lambda fn, *a: fn(*a)),
        _set_status=lambda _msg: None,
        _run_background_task=_background,
        _announce=lambda _msg: None,
        frame=None,
    )
    _run(frame, _req(source, temp_folder=str(scratch)))

    assert len(failures) == 1 and "locked by another program" in str(failures[0])
    assert _ClosingDialog.closed == 1
    assert scratch.is_dir() and list(scratch.iterdir()) == []


def test_two_runs_in_the_same_second_get_separate_scratch_folders(tmp_path: Path) -> None:
    from quill.ui.batch_speech_runner import _make_temp_root

    req = _req(tmp_path, temp_folder=str(tmp_path / "scratch"))
    first, second = _make_temp_root(req), _make_temp_root(req)
    assert first != second
    assert first.name.startswith("quill-batch-") and second.name.startswith("quill-batch-")
    assert first.parent == second.parent == tmp_path / "scratch"
