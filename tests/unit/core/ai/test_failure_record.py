"""The raw words of an AI failure reach the diagnostic bundle, never a secret (#2612)."""

from __future__ import annotations

import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from quill.core.ai import failure_record as fr
from quill.core.ai import task_failures as tf
from quill.core.ai.copilot_chat_parts import CopilotSignInEnded

SECRET = "sk-proj-" + "A1b2C3d4E5f6G7h8I9j0" * 3


def test_nothing_recorded_is_no_bundle_text(tmp_path: Path) -> None:
    assert fr.load(tmp_path) == []
    assert fr.bundle_text(tmp_path) == ""


def test_a_failure_is_kept_newest_first_and_capped(tmp_path: Path) -> None:
    for number in range(fr.KEEP + 5):
        fr.remember("Ask", "error", code=f"QUILL-AI-X-{number}", data_dir=tmp_path)
    kept = fr.load(tmp_path)
    assert len(kept) == fr.KEEP
    assert kept[0]["code"] == f"QUILL-AI-X-{fr.KEEP + 4}"


def test_a_secret_in_the_raw_words_is_never_written(tmp_path: Path) -> None:
    raw = (
        f"OpenAI refused the key.\nAuthorization: Bearer {SECRET}\nurl=https://x.test/?key={SECRET}"
    )
    fr.remember("Ask", "error", detail=raw, data_dir=tmp_path)
    on_disk = fr.record_path(tmp_path).read_text(encoding="utf-8")
    assert SECRET not in on_disk
    assert "OpenAI refused the key." in on_disk
    assert SECRET not in fr.bundle_text(tmp_path)


def test_recording_never_raises(tmp_path: Path) -> None:
    blocked = tmp_path / "file-not-folder"
    blocked.write_text("x", encoding="utf-8")
    fr.remember("Ask", "error", detail="words", data_dir=blocked)  # cannot make diagnostics/


def test_a_task_that_finished_is_not_recorded(quill_data_dir: Path) -> None:
    fr.remember_settled("Document task", tf.settle("completed", final_text="Done it.", acted=True))
    assert fr.load() == []


def test_a_task_that_failed_keeps_its_layer_code_and_raw_words(quill_data_dir: Path) -> None:
    raw = str(CopilotSignInEnded("GitHub answered 401 for the token."))
    fr.remember_settled("Document task", tf.settle("error", raw, acted=False))
    [entry] = fr.load()
    assert entry["where"] == "Document task" and entry["status"] == "error"
    assert entry["layer"] == "sign-in"
    assert entry["code"] == "QUILL-AI-COPILOT-SIGNIN-ENDED"
    assert "Your GitHub sign-in for Copilot has ended" in entry["said"]
    assert "401" in entry["detail"]  # the raw words, for whoever reads the report


def test_the_task_runners_record_what_they_settle(quill_data_dir: Path) -> None:
    from types import SimpleNamespace

    from quill.core.ai.document_task import summarize_outcome
    from quill.core.ai.harness import HarnessResult

    refused = HarnessResult("completed", "I'm sorry, but I can't help with that.")
    outcome = summarize_outcome(refused, SimpleNamespace(calls=[]))  # type: ignore[arg-type]
    assert outcome.status == "declined"
    assert fr.load()[0]["status"] == "declined"


def test_the_diagnostic_bundle_carries_the_records(quill_data_dir: Path) -> None:
    from quill.stability.crash_report import build_diagnostic_bundle

    fr.remember(
        "Project task",
        "error",
        layer="network",
        code="QUILL-AI-TASK-NETWORK",
        said="The network connection to the AI failed, so the task stopped.",
        detail=f"ConnectionResetError: reset by peer; token={SECRET}",
        now=datetime(2026, 12, 25, 9, 30, tzinfo=UTC),
    )
    bundle = build_diagnostic_bundle(output_path=quill_data_dir / "bundle.zip")
    with zipfile.ZipFile(bundle) as archive:
        text = archive.read("ai-recent-failures.txt").decode("utf-8")
        metadata = json.loads(archive.read("metadata.json"))
    assert text.startswith("Recent AI failures and declines, newest first (1)")
    assert "2026-12-25T09:30:00+00:00: Project task, error" in text
    assert "Code: QUILL-AI-TASK-NETWORK" in text
    assert "ConnectionResetError" in text or "Detail:" in text
    assert SECRET not in text
    assert "ai-recent-failures.txt" in metadata["redaction"]


def test_a_bundle_without_failures_has_no_such_file(quill_data_dir: Path) -> None:
    from quill.stability.crash_report import build_diagnostic_bundle

    bundle = build_diagnostic_bundle(output_path=quill_data_dir / "bundle.zip")
    with zipfile.ZipFile(bundle) as archive:
        assert "ai-recent-failures.txt" not in archive.namelist()
