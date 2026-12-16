"""Exercise completion from the actual command and transfer boundaries, offline."""

from __future__ import annotations

import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core import activity, model_download_work, notifications
from quill.core.work_progress import DONE, FAILED, KIND_MODEL_DOWNLOAD, STOPPED, WorkItem
from quill.core.work_progress_store import WorkStore
from quill.ui import model_transfer_progress as transfer
from quill.ui import transcription_notify as notify
from quill.ui import work_progress_commands as commands
from quill.ui.activity_downloads import download_key, recent_activity
from quill.ui.transcription_queue_notices import _NOTICE_WRITER


@pytest.fixture
def host(tmp_path, monkeypatch):
    from quill.core import paths
    from quill.ui import quiet_hours_ui, toast

    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(model_download_work, "work_root", lambda: tmp_path)
    monkeypatch.setattr(transfer, "work_root", lambda: tmp_path)
    monkeypatch.setattr(transfer, "show_transfer", lambda *args: None)
    monkeypatch.setattr(activity, "LOG", activity.ActivityLog())
    monkeypatch.setattr(notify, "_RUNNER", None)
    monkeypatch.setattr(notify, "_accepts_notifications", lambda: True)
    monkeypatch.setattr(quiet_hours_ui, "held_back", lambda *_: False)
    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    monkeypatch.setattr(notify, "_blocker", lambda host: None)
    monkeypatch.setattr(commands, "open_when_work_starts", Mock())
    monkeypatch.setattr(commands, "open_progress_window", Mock())
    monkeypatch.setattr(wx, "CallAfter", lambda fn, *a, **kw: fn(*a, **kw))
    shown = []
    monkeypatch.setattr(
        toast,
        "show_toast",
        lambda title, body, **kw: (
            shown.append(SimpleNamespace(title=title, body=body, **kw)) or True
        ),
    )
    owner = SimpleNamespace(
        _wx=wx,
        frame=None,
        _app_sounds_id="studio",
        _app_sounds_name="QUILL Studio",
        settings=SimpleNamespace(toasts_enabled=True, notify_transcription_finished=True),
        _announce=Mock(),
        _show_message_box=Mock(return_value=wx.YES),
        shown=shown,
    )
    yield owner
    _NOTICE_WRITER.submit(lambda: None).result(timeout=5)


def notices(root):
    _NOTICE_WRITER.submit(lambda: None).result(timeout=5)
    return notifications.load_notifications(path=notifications.notifications_path(root))


@pytest.mark.parametrize("outcome", [DONE, FAILED, STOPPED])
def test_phonon_offer_to_progress_and_notification_click(host, tmp_path, monkeypatch, outcome):
    from quill.core import net_metered
    from quill.core.release_assets import DownloadCancelled
    from quill.core.speech import phonon_language_packs as packs
    from quill.core.speech import phonon_tts
    from quill.ui import phonon_download

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(packs, "refusal", lambda: "")
    monkeypatch.setattr(phonon_tts, "phonon_engine_ready", lambda: False)
    monkeypatch.setattr(net_metered, "connection_cost", lambda: None)
    original = SimpleNamespace(_announce=Mock())
    notify.remember_runner(original)

    def fetch(*, progress, cancelled):
        assert packs.downloading()
        progress(250, "voices.jsonl", 2)
        assert commands.items_for(host, fresh=True)[0].app == "QUILL Studio"
        if outcome == FAILED:
            raise packs.PackDownloadError("The bad file was deleted. Retry in Progress.")
        if outcome == STOPPED:
            raise DownloadCancelled("Stop.")
        return tmp_path

    def inline(*, target, args, **_):
        return SimpleNamespace(start=lambda: target(*args))

    monkeypatch.setattr(phonon_download, "threading", SimpleNamespace(Thread=inline))
    monkeypatch.setattr(packs, "download_pack", fetch)
    phonon_download.offer(host)
    [row] = WorkStore(tmp_path).items()
    assert row.state == outcome
    assert notify.runner() is original
    original._announce.assert_not_called()
    if outcome == STOPPED:
        assert not host.shown and not notices(tmp_path)
        host._announce.assert_called_once()
        return

    host._announce.assert_not_called()
    [popup] = host.shown
    [notice] = notices(tmp_path)
    assert notice.target == f"model-download:{row.id}"
    assert notice.app == row.app == "QUILL Studio"
    assert popup.title == ("Download failed" if outcome == FAILED else "Download finished")
    if outcome == FAILED:
        assert "deleted" in popup.body and "Retry" in popup.body
    popup.on_click()
    commands.open_progress_window.assert_called_once_with(host, select=row.id)


@pytest.mark.parametrize(
    ("background", "success", "quiet", "allows", "delivery"),
    [
        (False, True, True, True, "spoken"),
        (False, False, False, True, "spoken"),
        (True, True, False, True, "toast"),
        (True, True, True, True, "held"),
        (True, True, False, False, "spoken"),
        (True, False, True, False, "spoken"),
        (True, False, True, True, "toast"),
    ],
)
def test_exactly_one_result_across_quiet_hours_and_both_switches(
    host, monkeypatch, tmp_path, background, success, quiet, allows, delivery
):
    monkeypatch.setattr(notify, "app_in_front", lambda: not background)
    monkeypatch.setattr(notify, "_held_back", lambda kind: quiet)
    host.settings.toasts_enabled = allows
    host.settings.notify_transcription_finished = success
    outcome = notify.model_download_ended(
        "test", "Test", "" if success else "Check free space.", host=host, item_id="job-1"
    )
    assert outcome == delivery
    assert host._announce.call_count == int(delivery == "spoken")
    assert len(host.shown) == int(delivery == "toast")
    assert len(notices(tmp_path)) == 1
    if not success:
        words = host._announce.call_args.args[0] if delivery == "spoken" else host.shown[0].body
        assert "Retry" in words


def test_rejected_os_toast_falls_back_without_a_second_popup(tmp_path, monkeypatch):
    import wx.adv

    class Refused:
        Timeout_Auto = 10

        def __init__(self, *args):
            pass

        def Show(self, **kwargs):  # noqa: N802
            return False

    monkeypatch.setattr(wx.adv, "NotificationMessage", Refused)
    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    monkeypatch.setattr(notify, "_accepts_notifications", lambda: True)
    monkeypatch.setattr(notify, "_held_back", lambda kind: False)
    owner = SimpleNamespace(_dictation_say_background=Mock(), _dictation_say=Mock())
    from quill.core.transcription_notify import transcription_failed

    assert notify.tell(owner, transcription_failed("Example"), "Try again.") == "spoken"
    owner._dictation_say_background.assert_called_once_with("Try again.")
    owner._dictation_say.assert_not_called()


def test_activity_history_reopens_without_replaying_or_copying_raw_errors(
    host, tmp_path, monkeypatch
):
    clock = [1_780_000_000.0]
    store = WorkStore(tmp_path, clock=lambda: clock[0])
    failed = store.begin(KIND_MODEL_DOWNLOAD, "Example")
    failed.finish(FAILED, failure="private path and server details")
    notify.model_download_ended(
        "example", "Example", "Check free space.", host=host, item_id=failed.item_id
    )
    clock[0] += 10
    retried = store.begin(KIND_MODEL_DOWNLOAD, "Example")
    retried.finish(DONE)
    notify.model_download_ended("example", "Example", host=host, item_id=retried.item_id)
    store.begin("unrelated", "A different task").finish(DONE)
    # A second attempt at the same model must not collapse into the first.
    assert len(recent_activity(host)) == 2
    monkeypatch.setattr(activity, "LOG", activity.ActivityLog())
    first, second = recent_activity(host)
    assert first.operation_id == download_key(retried.item_id)
    assert second.operation_id == download_key(failed.item_id)
    assert first.when > second.when
    assert second.is_problem and "Progress" in second.reason
    assert "private" not in second.details_text()
    assert not activity.LOG.recent() and len(host.shown) == 2
    isolated = SimpleNamespace(_dictation_data_dir=lambda: tmp_path / "other-profile")
    assert recent_activity(isolated) == []
    assert store.remove(failed.item_id)
    assert recent_activity(host) == [first]


@pytest.mark.parametrize("stamp", [0, -1, float("nan"), float("inf"), 1e60])
def test_invalid_history_date_never_breaks_activity(stamp):
    from quill.ui.activity_downloads import _result

    item = WorkItem("x", KIND_MODEL_DOWNLOAD, "Test", state=DONE, finished_at=stamp)
    assert _result(item) is None


@pytest.mark.parametrize("fail", [False, True])
def test_kokoro_never_reports_ready_before_its_engine_is_available(
    host, tmp_path, monkeypatch, fail
):
    from quill.core import read_aloud, release_assets
    from quill.core.speech import engine_install

    def setup(*, progress):
        assert not host.shown
        if fail:
            raise RuntimeError("private details")
        progress(1.0, "ready")

    monkeypatch.setattr(release_assets, "fetch_component", lambda *a, **kw: None)
    monkeypatch.setattr(engine_install, "is_kokoro_onnx_available", lambda: False)
    monkeypatch.setattr(engine_install, "install_kokoro_onnx", setup)
    monkeypatch.setattr(read_aloud, "kokoro_onnx_ready", lambda target: True)

    def start():
        transfer.kokoro_transfer(
            host, tmp_path, lambda *_: None, fetch_models=True, cancel=threading.Event()
        )

    if fail:
        with pytest.raises(RuntimeError):
            start()
    else:
        start()
    [item] = WorkStore(tmp_path).items()
    assert item.state == (FAILED if fail else DONE)
    [popup] = host.shown
    assert popup.title == ("Download failed" if fail else "Download finished")
    assert "private" not in popup.body
    assert len(notices(tmp_path)) == 1
    host._announce.assert_not_called()
