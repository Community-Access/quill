"""Exercise the diagnostics save entry point without a real archive or wx controls."""

from types import SimpleNamespace

import pytest

from quill.core.document import Document
from quill.ui import main_frame_diagnostics as diagnostics


def test_save_diagnostics_returns_before_write_and_failure_is_a_task_failure(monkeypatch, tmp_path):
    target = tmp_path / "mock-only.zip"
    submitted = []
    writes = []
    notices = []
    statuses = []

    class FileDialog:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def GetPath(self):
            return str(target)

    def fail_write(path, **kwargs):
        writes.append((path, kwargs))
        raise PermissionError("mock write refused")

    monkeypatch.setattr(diagnostics, "write_diagnostics_bundle", fail_write)
    monkeypatch.setattr(diagnostics, "detect_screen_reader", lambda: SimpleNamespace(name="Fake"))
    host = SimpleNamespace(
        _wx=SimpleNamespace(
            FileDialog=FileDialog, ID_OK=1, FD_SAVE=2, FD_OVERWRITE_PROMPT=4, version=lambda: "fake"
        ),
        _review_diagnostics_export=lambda: False,
        _show_modal_dialog=lambda _dialog, _title: 1,
        _run_background_task=lambda *args, **kw: submitted.append((args, kw)),
        _record_notification=lambda *args: notices.append(args),
        _set_status=statuses.append,
        _announcement_engine=SimpleNamespace(diagnostics_environment=lambda: {}),
        _bw_diagnostics_snapshot=lambda: {},
        frame=None,
        settings={"mode": "before"},
        keymap={"save": "key"},
        document=Document(text="not part of diagnostics", source_metadata={"tag": "before"}),
        _notifications=[],
    )

    diagnostics.DiagnosticsMixin.save_diagnostics_bundle(host)

    # The recovery click loop can reopen the modal before any write is tried.
    assert writes == []
    (label, write, _saved), options = submitted[0]
    assert label == "Saving diagnostics bundle"
    assert options["protect_on_close"]
    host.document.source_metadata["tag"] = "after"
    host.settings["mode"] = "after"
    # A real task runner catches this worker-side error and sends the
    # ordinary failed-write report instead of invoking the success callback.
    with pytest.raises(PermissionError, match="mock write refused"):
        write(lambda *_args: None)
    assert notices == []
    assert statuses == []
    assert writes[0][0] == target
    written = writes[0][1]
    assert written["settings"] == {"mode": "before"}
    assert written["current_document"].source_metadata == {"tag": "before"}
    assert written["current_document"].text == ""
    assert not target.exists()
