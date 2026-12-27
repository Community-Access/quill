"""Private local WAV staging, one-use ownership and cancellation; no audio device."""

from threading import Event, Thread
from wave import open as open_wave

import pytest

from quill.core.ai.agent_recap_export import RecapHandoff, stage_recap_wav


def synthetic_voice(_text, path, *, voice):
    assert voice == "local"
    with open_wave(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(8000)
        out.writeframes(b"\x01\x00" * 10)


def test_stage_has_no_target_until_exclusive_one_use_publication(tmp_path):
    target = tmp_path / "exact.wav"
    stage = stage_recap_wav("Reviewed", target, voice="local", synthesize=synthetic_voice)
    assert not target.exists() and len(list(tmp_path.iterdir())) == 1
    stage.publish()
    assert target.read_bytes().startswith(b"RIFF") and list(tmp_path.iterdir()) == [target]
    with pytest.raises(RuntimeError):
        stage.publish()


def test_cancel_during_real_worker_synthesis_discards_completed_stage(tmp_path):
    target = tmp_path / "exact.wav"
    handoff = RecapHandoff()
    entered, release = Event(), Event()
    errors = []

    def blocked(text, path, *, voice):
        entered.set()
        assert release.wait(5)
        synthetic_voice(text, path, voice=voice)

    def work():
        try:
            handoff.offer(stage_recap_wav("Reviewed", target, voice="local", synthesize=blocked))
        except Exception as error:
            errors.append(error)

    worker = Thread(target=work)
    worker.start()
    try:
        assert entered.wait(5)
        handoff.cancel()
        assert not target.exists()
    finally:
        release.set()
        worker.join(5)
    assert not worker.is_alive() and not errors
    assert handoff.take() is None and not list(tmp_path.iterdir())


def test_cancel_queued_stage_and_late_stage_never_publish(tmp_path):
    target = tmp_path / "exact.wav"
    handoff = RecapHandoff()
    handoff.offer(stage_recap_wav("Reviewed", target, voice="local", synthesize=synthetic_voice))
    assert not target.exists()
    handoff.cancel()
    assert handoff.take() is None and not list(tmp_path.iterdir())
    handoff.offer(stage_recap_wav("Reviewed", target, voice="local", synthesize=synthetic_voice))
    assert handoff.take() is None and not list(tmp_path.iterdir())


def test_collision_after_handoff_preserves_other_file_and_cleans_stage(tmp_path):
    target = tmp_path / "exact.wav"
    handoff = RecapHandoff()
    handoff.offer(stage_recap_wav("Reviewed", target, voice="local", synthesize=synthetic_voice))
    target.write_bytes(b"Another owner's file")
    stage = handoff.take()
    assert stage is not None and handoff.take() is None
    with pytest.raises(FileExistsError):
        stage.publish()
    assert target.read_bytes() == b"Another owner's file" and list(tmp_path.iterdir()) == [target]


def test_canceled_stage_cleanup_retries_without_recovering_publication(tmp_path, monkeypatch):
    target = tmp_path / "exact.wav"
    handoff = RecapHandoff()
    stage = stage_recap_wav("Reviewed", target, voice="local", synthesize=synthetic_voice)
    actual_close = stage.close
    attempts = []

    def locked_once():
        attempts.append(True)
        if len(attempts) == 1:
            raise OSError("temporarily locked")
        actual_close()

    monkeypatch.setattr(stage, "close", locked_once)
    handoff.offer(stage)
    with pytest.raises(OSError):
        handoff.cancel()
    assert handoff.take() is None and not target.exists()
    handoff.cancel()
    assert len(attempts) == 2 and not list(tmp_path.iterdir())
