"""Auphonic production reports, with no live account or network."""

from __future__ import annotations

import threading

from quill.apps import converter_auphonic, converter_auphonic_history
from quill.core.publish import auphonic
from quill.core.publish.auphonic_history import HistoryEntry
from quill.core.publish.auphonic_plan import PendingProduction
from quill.core.publish.auphonic_report import production_report
from quill.core.publish.auphonic_run import FAILED, Outcome, Runner, RunResult
from quill.ui.converter_auphonic_history_dialog import AuphonicHistoryDialog
from tests.wx_session import patch_call_after


def test_documented_response_and_missing_data(monkeypatch):
    payload = {
        "status": 3,
        "status_string": "Done",
        "length": 0,
        "warning_message": "",
        "output_files": [{"filename": "voice.mp3"}],
        "statistics": {
            "levels": {
                "input": {"loudness": [-17.71, "LUFS"], "lra": [0, "LU"]},
                "output": {"loudness": [-16, "LUFS"], "peak": [-1, "dBTP"]},
            }
        },
    }
    monkeypatch.setattr(auphonic, "_json", lambda *args, **kwargs: {"data": payload})
    status = auphonic.production_status("token", "abc")
    assert "Output length: 0 seconds" in status.report
    assert "Warning: None" in status.report
    assert "voice.mp3" in status.report
    assert "Loudness: -17.71 LUFS" in status.report
    assert "Loudness: -16 LUFS" in status.report
    assert "Loudness range: 0 LU" in status.report
    assert "True peak: -1 dBTP" in status.report
    missing = production_report({
        "statistics": {"levels": {"input": {"loudness": [False, "LUFS"]}}}
    })
    assert "Warning: Unavailable" in missing
    assert "Output files: Unavailable" in missing
    assert "Input levels:\n  Unavailable" in missing
    assert "Processing time: Not provided" in missing
    assert "Status: Unavailable" in missing


def test_existing_conversion_report_includes_available_production_details():
    result = RunResult([
        Outcome("voice", FAILED, "Failed", report="Output levels:\n  Loudness: -16 LUFS")
    ])
    assert "    Loudness: -16 LUFS" in result.report_lines()


def test_processing_carries_returned_report_into_conversion_report(tmp_path):
    class Client:
        def production_status(self, token, uuid):
            return auphonic.ProductionStatus(
                uuid,
                3,
                "Done",
                [{"filename": "voice.mp3"}],
                report="Output levels:\n  Loudness: -16 LUFS",
            )

        def audio_results(self, status):
            return status, 0

        def download_results(self, token, status, folder, **kwargs):
            return [folder / "voice.mp3"]

    record = PendingProduction(
        uuid="U1", mode="separate", title="Talk", inputs=[], preset_label="", out_dir=str(tmp_path)
    )
    result = Runner("token", tmp_path / "pending.json", client=Client()).resume([record])
    assert result.outcomes[0].state == "saved"
    assert "Loudness: -16 LUFS" in "\n".join(result.report_lines())


def test_history_report_worker_and_no_token(monkeypatch):
    calls = []
    done = threading.Event()
    queued = []
    patch_call_after(monkeypatch, lambda fn, *args: (queued.append((fn, args)), done.set()))
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "secret")

    def fetch(token, uuid):
        calls.append((threading.current_thread(), token, uuid))
        return auphonic.ProductionStatus(uuid, 3, "Done", report="Measurements")

    monkeypatch.setattr(auphonic, "production_status", fetch)
    answers = []
    converter_auphonic_history.start_production_report(
        HistoryEntry("U1", "First"), lambda *args: answers.append(args)
    )
    assert done.wait(5)
    assert calls[0][0] is not threading.current_thread()
    assert calls[0][1:] == ("secret", "U1")
    assert not answers
    fn, args = queued.pop()
    fn(*args)
    assert answers == [("Measurements", "")]
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "")
    converter_auphonic_history.start_production_report(
        HistoryEntry("U1", "First"), lambda *args: answers.append(args)
    )
    assert answers[-1][0] is None
    assert "Sign in" in answers[-1][1]


def test_history_report_selection_and_close_invalidate_results(wx_session_app):
    answers = []
    spoken = []
    dialog = AuphonicHistoryDialog(
        None,
        [HistoryEntry("U1", "First"), HistoryEntry("U2", "Second")],
        refresh=lambda callback: None,
        report=lambda entry, callback: answers.append(callback),
        open_folder=lambda entry: "",
        remove=lambda entry: None,
        announce=spoken.append,
    )
    try:
        dialog.request_report()
        answers[-1]("Loudness: -16 LUFS", "")
        assert "Loudness: -16 LUFS" in dialog._details.GetValue()
        assert spoken[-1] == "Production report ready in Details."
        dialog.request_report()
        dialog._list.SetSelection(1)
        dialog._show_details()
        answers[-1]("stale", "")
        assert "stale" not in dialog._details.GetValue()
        dialog.request_report()
        callback = answers[-1]
        dialog.request_report()
        newest = answers[-1]
        callback("old answer", "")
        assert "old answer" not in dialog._details.GetValue()
        callback = newest
    finally:
        dialog.Destroy()
    callback("late", "")
    assert spoken[-1] == "Asking Auphonic for the production report."
