"""Drive the actual GLOW update command with a fake worker and installer."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import glow_updates as gu
from quill.ui import ai_transcribe_dialog, off_thread
from quill.ui.main_frame_updates import UpdatesMixin


@pytest.mark.parametrize("outcome", ["success", "cancelled", "declined", "rolled-back"])
def test_glow_update_yields_to_ui_and_reports_terminal_result(monkeypatch, outcome):
    jobs = []
    monkeypatch.setattr(
        off_thread, "run_off_thread", lambda work, done, **_kw: jobs.append((work, done))
    )
    manifest = gu.GlowUpdateManifest("test", "GLOW", "", "", "", ())
    check = Mock(return_value=gu.GlowUpdateCheck("old", "test", True, manifest))
    monkeypatch.setattr(gu, "check_for_glow_update", check)

    progress = Mock()
    cancel = []

    def make_progress(*_a, on_cancel, **_kw):
        cancel.append(on_cancel)
        return progress

    monkeypatch.setattr(ai_transcribe_dialog, "AIProgressDialog", make_progress)

    def apply(manifest, _staging, *, should_cancel, begin_install, **_kwargs):
        if outcome == "cancelled":
            assert should_cancel() and not begin_install()
            return gu.GlowUpdateResult(False, manifest.version, "cancelled", cancelled=True)
        assert begin_install()
        cancel[0]()  # Too late: never interrupts the package transaction.
        assert not should_cancel()
        return gu.GlowUpdateResult(
            outcome == "success", manifest.version, outcome, rolled_back=outcome == "rolled-back"
        )

    apply_update = Mock(side_effect=apply)
    monkeypatch.setattr(gu, "apply_glow_update", apply_update)
    host = SimpleNamespace(
        _wx=SimpleNamespace(ICON_INFORMATION=1, YES_NO=2, YES=4),
        _ensure_glow_enabled=lambda: True,
        _show_message_box=Mock(return_value=0 if outcome == "declined" else 4),
        _set_status=Mock(),
        _set_status_quiet=Mock(),
        _announce=Mock(),
        _record_notification=Mock(),
        _html_info=Mock(),
        _vendored_glow_wheels_dir=lambda: None,
        frame=object(),
    )

    UpdatesMixin.check_for_glow_updates(host)
    check.assert_not_called()
    host._show_message_box.assert_not_called()
    apply_update.assert_not_called()
    work, deliver = jobs.pop(0)
    deliver(work())
    host._show_message_box.assert_called_once()
    if outcome == "declined":
        assert not jobs
        assert not host._glow_update_busy
        apply_update.assert_not_called()
        assert host._set_status.call_args.args == ("GLOW update deferred",)
        return

    apply_update.assert_not_called()
    progress.show.assert_called_once()
    if outcome == "cancelled":
        cancel[0]()
    work, deliver = jobs.pop(0)
    deliver(work())
    progress.close.assert_called_once()
    assert not host._glow_update_busy
    if outcome == "success":
        assert "Restart to apply" in host._announce.call_args.args[0]
    elif outcome == "rolled-back":
        assert "restored" in host._announce.call_args.args[0]
    else:
        assert host._set_status.call_args.args == ("GLOW update cancelled. Nothing was installed.",)
        host._html_info.assert_not_called()
