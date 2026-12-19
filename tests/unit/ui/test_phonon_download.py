"""Exercise both real Speech Hub handlers and the Read Aloud entry point without a GUI."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import model_download_work, net_metered, read_aloud
from quill.core.speech import phonon_language_packs as packs
from quill.core.speech import phonon_tts as engine
from quill.core.work_progress import DONE, FAILED, STOPPED
from quill.core.work_progress_store import WorkStore
from quill.ui import phonon_download as jobs
from quill.ui import voice_browser_settings, work_progress_commands
from quill.ui.main_frame_read_aloud import ReadAloudMixin
from quill.ui.voice_browser_dialog import VoiceBrowserDialog, VoiceBrowserResult
from quill.ui.work_progress_sources import WorkSource

wx = pytest.importorskip("wx")


@pytest.fixture
def host(quill_data_dir, monkeypatch, wx_call_after):
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    # Studio imports app_data_dir by name. A patched function would outlive this fixture.
    monkeypatch.setattr(model_download_work, "work_root", lambda: quill_data_dir)
    monkeypatch.setattr(engine, "_candidate_dirs", lambda: [packs.pack_dir()])
    monkeypatch.setattr(engine, "cpu_supported", lambda: True)
    monkeypatch.setattr(engine, "ptts_importable", lambda: True)
    monkeypatch.setattr(net_metered, "connection_cost", lambda: net_metered.METERED)
    wx_call_after()
    monkeypatch.setattr(packs, "download_pack", Mock(side_effect=AssertionError("no live fetch")))
    progress = Mock()
    monkeypatch.setattr(work_progress_commands, "open_when_work_starts", progress)
    return SimpleNamespace(
        _wx=wx,
        frame=None,
        _announce=Mock(),
        _show_message_box=Mock(return_value=wx.NO),
        _show_modal_dialog=Mock(),
        _get_elevenlabs_api_key=lambda: "",
        _preview_voice=Mock(),
        _stop_active_voice_preview=Mock(),
        _speech_registry=lambda: SimpleNamespace(all=list),
        _configured_speech_provider=lambda registry: SimpleNamespace(id="whispercpp"),
        _read_aloud=SimpleNamespace(state="idle", start=Mock()),
        editor=SimpleNamespace(GetValue=lambda: "Private text", GetSelection=lambda: (0, 4)),
        progress=progress,
        open_speech_hub=Mock(),
        settings=SimpleNamespace(
            read_aloud_engine="sapi5",
            read_aloud_dectalk_executable="",
            read_aloud_espeak_executable="",
        ),
    )


@pytest.mark.parametrize("app", ["quill", "studio"])
@pytest.mark.parametrize("action", ["download", "select", "export"])
def test_either_hub_asks_and_decline_keeps_the_current_voice(host, monkeypatch, app, action):
    from quill.apps.studio import StudioAppFrame
    from quill.core.speech import engine_install, ffmpeg, service
    from quill.core.speech.providers import whispercpp
    from quill.ui import speech_hub_dialog
    from quill.ui.main_frame_speech_hub import SpeechHubMixin

    for name in (
        "discover_dectalk_executable",
        "discover_piper_executable",
        "discover_espeak_executable",
    ):
        monkeypatch.setattr(read_aloud, name, lambda *_: None)
    for name in ("kokoro_engine_ready", "macos_say_available"):
        monkeypatch.setattr(read_aloud, name, lambda: False)
    for name in (
        "is_faster_whisper_available",
        "is_kokoro_onnx_available",
        "kokoro_onnx_install_supported",
    ):
        monkeypatch.setattr(engine_install, name, lambda: False)
    monkeypatch.setattr(ffmpeg, "ffmpeg_available", lambda: False)
    monkeypatch.setattr(whispercpp, "resolve_whisper_executable", lambda: None)
    monkeypatch.setattr(service, "describe_models", lambda *_: [])
    monkeypatch.setattr(service, "detect_total_ram_gb", lambda: 8)
    monkeypatch.setattr(service, "detect_has_gpu", lambda: False)
    prompt = Mock()
    prompt.return_value.show.return_value = (VoiceBrowserResult(action, "phonon", "default"), None)
    monkeypatch.setattr(speech_hub_dialog, "SpeechHubDialog", prompt)
    handler = StudioAppFrame if app == "studio" else SpeechHubMixin
    handler.open_speech_hub(host)
    assert (
        prompt.call_args.kwargs["read_aloud_offline_kwargs"]["engine_available"]["phonon"] is False
    )
    question, title, style = host._show_message_box.call_args.args
    assert title == "Download Phonon English"
    assert style & wx.NO_DEFAULT and style & wx.YES_NO and style & wx.CANCEL
    for part in (
        "metered",
        "one-time",
        "75 MB",
        "37 English",
        "Apache 2.0",
        "huggingface.co",
        str(packs.pack_dir()),
    ):
        assert part in question
    assert "Private text" not in question
    assert host.settings.read_aloud_engine == "sapi5"
    assert not packs.download_pack.called and not host.progress.called


def test_saved_voice_read_aloud_asks_before_starting_and_says_downloading_once(host, tmp_path):
    from quill.core.work_progress import KIND_MODEL_DOWNLOAD

    host.settings.read_aloud_engine = "phonon"
    ReadAloudMixin.toggle_read_aloud(host)
    host._show_message_box.assert_called_once()
    work = WorkStore(tmp_path).begin(
        KIND_MODEL_DOWNLOAD, packs.PACK_NAME, extra={"model_id": packs.PACK_ID}
    )
    ReadAloudMixin.toggle_read_aloud(host)
    host._show_message_box.assert_called_once()
    assert not host._read_aloud.start.called
    host._announce.assert_called_once()
    assert "Phonon is downloading" in host._announce.call_args.args[0]
    work.finish(STOPPED)


def test_enter_on_missing_voice_requests_the_offer_instead_of_a_silent_preview(host):
    stub = SimpleNamespace(
        _previewing=False,
        _wx=wx,
        _voice_lb=SimpleNamespace(GetSelection=lambda: 0),
        _current_engine_id=lambda: "phonon",
        _displayed_voices=engine.voice_options(),
        _voice_is_ready=lambda *_: False,
        _has_preview_sample=lambda *_: True,
        _do_download=Mock(),
    )
    stub._do_preview = lambda **kwargs: VoiceBrowserDialog._do_preview(stub, **kwargs)
    VoiceBrowserDialog._on_voice_key_down(stub, SimpleNamespace(GetKeyCode=lambda: wx.WXK_RETURN))
    stub._do_download.assert_called_once()
    labels = voice_browser_settings.row_labels("phonon", stub._displayed_voices)
    assert "75 MB" in labels[0] and "Enter" in labels[0]
    assert not packs.download_pack.called


@pytest.mark.parametrize("reason", ["Safe Mode", "AVX2", "already"])
def test_denied_or_already_installed_is_not_offered(host, monkeypatch, reason):
    if reason == "Safe Mode":
        host._safe_mode = True
    elif reason == "AVX2":
        monkeypatch.setattr(engine, "cpu_supported", lambda: False)
    else:
        monkeypatch.setattr(engine, "phonon_engine_ready", lambda: True)
        assert not jobs.handle_selection(host, VoiceBrowserResult("select", "phonon", "default"))
    jobs.offer(host)
    assert reason in host._announce.call_args.args[0]
    assert not host._show_message_box.called and not host.progress.called


@pytest.mark.parametrize("outcome", [DONE, STOPPED, FAILED])
def test_confirmed_work_in_progress_and_retry_rechecks_consent(
    host, tmp_path, monkeypatch, outcome
):
    from quill.core.release_assets import DownloadCancelled

    def run(*, progress, cancelled):
        assert engine.phonon_status() == "downloading"
        assert host.progress.call_count == 1
        progress(45_000_000, "model.q8.gguf", 1)
        assert "Phonon English" in work_progress_commands.say_progress(host)
        host._announce.reset_mock()
        if outcome == STOPPED:
            item = WorkStore(tmp_path).items()[0]
            assert WorkSource(host).stop(item).startswith("Stopping")
            assert cancelled()
            raise DownloadCancelled("Stopped.")
        if outcome == FAILED:
            raise packs.PackDownloadError("Bad file. Retry in Progress.")
        return tmp_path

    def inline(*, target, args, **_):
        return SimpleNamespace(start=lambda: target(*args))

    monkeypatch.setattr(jobs, "threading", SimpleNamespace(Thread=inline))
    monkeypatch.setattr(packs, "download_pack", run)
    host._show_message_box.return_value = wx.YES
    jobs.offer(host)
    [item] = WorkStore(tmp_path).items()
    assert item.id == host.progress.call_args.args[-1]
    assert item.state == outcome
    assert item.progress.file_count == 43
    host._announce.assert_called_once()
    if outcome != DONE:
        host._show_message_box.return_value = wx.NO
        WorkSource(host).retry(item)
        assert host._show_message_box.call_count == 2
        assert host.progress.call_count == 1


def test_studio_progress_keeps_narration_and_can_open_shared_window(host, monkeypatch):
    from quill.ui.audio_studio import status_bar

    host._status_bar = SimpleNamespace(_cells=[])
    host.studio_progress_text = lambda: "40% - Narrating"
    host.studio_progress_details = lambda: "Chapter 2."
    monkeypatch.setattr(work_progress_commands, "keep_current", Mock())
    monkeypatch.setattr(work_progress_commands, "held_text", lambda *_a, **_k: "Downloading Phonon")
    monkeypatch.setattr(work_progress_commands, "cell_text", lambda _: "Downloading Phonon")
    opened = Mock()
    monkeypatch.setattr(work_progress_commands, "open_progress_window", opened)
    text = status_bar._progress_text(host)
    assert "Narrating" in text and "Downloading Phonon" in text
    status_bar._progress_action(host)
    opened.assert_called_once_with(host)
    monkeypatch.setattr(work_progress_commands, "cell_text", lambda _: "")
    status_bar._progress_action(host)
    host._announce.assert_called_once_with("Chapter 2.")


def test_importing_studio_in_a_voice_test_does_not_pin_its_data_folder(host, tmp_path, monkeypatch):
    """A later book must save to its own profile on the same worker."""
    from quill.apps.studio import StudioAppFrame
    from quill.core.audio_studio.book_prefs import get_prefs, load_prefs

    other = tmp_path / "next-profile"
    other.mkdir()
    monkeypatch.setenv("QUILL_DATA_DIR", str(other))
    book = str(other / "book.m4b")
    frame = SimpleNamespace(_book_prefs_store=load_prefs(other))
    StudioAppFrame._on_book_volume(frame, book, 37)
    StudioAppFrame._on_book_mute(frame, book, True)
    prefs = get_prefs(load_prefs(other), book)
    assert prefs.volume_percent == 37
    assert prefs.muted
    assert get_prefs(load_prefs(tmp_path), book).volume_percent == -1
