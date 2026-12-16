"""Transcription and model-download notifications: the family's decisions (R-NOTIFY)."""

from __future__ import annotations

from datetime import time

import pytest

from quill.core import notification_targets as targets
from quill.core import transcription_notify as tn
from quill.core.quiet_hours import SILENCEABLE_KINDS, Kind, QuietHours, silences

_QUIET = QuietHours(enabled=True, start="22:00", end="07:00")
_NIGHT = time(3, 0)
_TID = "0123456789abcdef0123456789abcdef"


def test_a_finished_transcription_is_held_back_in_quiet_hours() -> None:
    assert Kind.TRANSCRIPTION_FINISHED in SILENCEABLE_KINDS
    assert silences(_QUIET, Kind.TRANSCRIPTION_FINISHED, _NIGHT)
    assert not silences(_QUIET, Kind.TRANSCRIPTION_FINISHED, time(12, 0))


def test_a_failed_transcription_always_gets_through_quiet_hours() -> None:
    assert Kind.TRANSCRIPTION_FAILED not in SILENCEABLE_KINDS
    assert not silences(_QUIET, Kind.TRANSCRIPTION_FAILED, _NIGHT)


def test_each_notice_names_its_quiet_hours_kind() -> None:
    assert tn.quiet_kind(tn.transcription_finished("a")) == Kind.TRANSCRIPTION_FINISHED
    assert tn.quiet_kind(tn.transcription_failed("a")) == Kind.TRANSCRIPTION_FAILED
    # A download reuses DOWNLOAD; its failure is URGENT, never held back.
    assert tn.quiet_kind(tn.download_finished("Parakeet")) == Kind.DOWNLOAD
    assert tn.quiet_kind(tn.download_failed("Parakeet")) == Kind.URGENT
    assert not silences(_QUIET, tn.quiet_kind(tn.download_failed("P")), _NIGHT)


def test_the_toast_text_leaves_out_what_is_not_known() -> None:
    full = tn.transcription_finished("Episode 212", minutes=58, speakers=3)
    assert full.sentence == "Transcript ready: Episode 212, 58 minutes, 3 speakers"
    assert tn.transcription_finished("Episode 212").body == "Episode 212"
    # One speaker is no news: only two or more are counted.
    one = tn.transcription_finished("Memo", minutes=1, speakers=1)
    assert one.body == "Memo, 1 minute"
    assert tn.download_finished("Parakeet Ultra").sentence == (
        "Download finished: Parakeet Ultra is ready to use"
    )
    assert tn.transcription_failed("a.mp3", "No sound.").failed


def test_a_toast_says_its_outcome_once_title_then_details() -> None:
    """A toast reads its title and its body: the outcome belongs in one of them."""
    for notice in (
        tn.transcription_finished("Episode 212", minutes=58, speakers=3),
        tn.transcription_failed("a.mp3", "No sound."),
        tn.download_finished("Parakeet Ultra"),
        tn.download_failed("Parakeet Ultra", "No connection."),
    ):
        assert notice.title not in notice.body
        assert notice.sentence == f"{notice.title}: {notice.body}"
    assert tn.transcription_failed("a.mp3", "No sound.").body == "a.mp3. No sound."


def _decide(notice: tn.Notice, **overrides: bool) -> bool:
    values = {
        "in_front": False,
        "ran_here": True,
        "notify_on": True,
        "toasts_on": True,
        "held_back": False,
    }
    values.update(overrides)
    return tn.should_toast(notice, **values)


def test_a_toast_only_when_the_app_is_not_in_front() -> None:
    done = tn.transcription_finished("a")
    assert _decide(done)
    assert not _decide(done, in_front=True)
    assert not _decide(tn.transcription_failed("a"), in_front=True)


def test_only_the_runner_raises_the_toast() -> None:
    assert not _decide(tn.transcription_finished("a"), ran_here=False)
    assert not _decide(tn.transcription_failed("a"), ran_here=False)


@pytest.mark.parametrize("switch", ["notify_on", "toasts_on"])
def test_a_switch_off_means_no_success_toast(switch: str) -> None:
    assert not _decide(tn.transcription_finished("a"), **{switch: False})


def test_the_notify_switch_and_quiet_hours_never_hide_a_failure() -> None:
    failed = tn.transcription_failed("a")
    assert _decide(failed, notify_on=False, held_back=True)
    # The app's toast switch is the last word on any toast.
    assert not _decide(failed, toasts_on=False)


def test_quiet_hours_hold_back_a_success_toast() -> None:
    assert not _decide(tn.transcription_finished("a"), held_back=True)


def test_targets_name_the_job_and_where_the_result_went() -> None:
    target = targets.for_transcript(_TID.upper(), "job-1")
    assert targets.parse(target) == (targets.KIND_TRANSCRIPT, f"{_TID}?job=job-1")
    assert targets.transcript_parts(target) == (_TID, "job-1")
    # A notice written before the job was named still opens.
    assert targets.transcript_parts(f"dictation-transcript:{_TID}") == (_TID, "")
    assert targets.transcript_parts("dictation-transcript:../../evil") == ("", "")
    assert targets.parse(targets.for_transcription_job("j")) == (
        targets.KIND_TRANSCRIPTION_JOB,
        "j",
    )
    assert targets.parse(targets.for_model_download("m")) == (targets.KIND_MODEL_DOWNLOAD, "m")
    assert targets.for_transcript("") == targets.for_transcription_job("") == ""


def test_switches_default_on_in_every_app() -> None:
    from quill.core.lite.settings import Settings as LiteSettings
    from quill.core.podcasts.history import PodcastHistory
    from quill.core.podcasts.notices import KIND_LABELS, SWITCH_FIELDS, TRANSCRIPTION_FINISHED
    from quill.core.settings import Settings
    from quill.core.transcribe.settings import TranscribeSettings

    for settings in (Settings(), LiteSettings(), TranscribeSettings()):
        assert getattr(settings, tn.NOTIFY_SETTING) is True
        assert getattr(settings, tn.TOASTS_SETTING) is True
    history = PodcastHistory()
    assert SWITCH_FIELDS[TRANSCRIPTION_FINISHED] == tn.NOTIFY_SETTING
    assert history.notify_transcription_finished is True
    assert KIND_LABELS[TRANSCRIPTION_FINISHED] == "A transcription finished"
    assert Settings.from_dict({}).notify_transcription_finished is True
    assert Settings.from_dict({"toasts_enabled": False}).toasts_enabled is False


def test_transcribe_keeps_its_switches(tmp_path) -> None:
    from quill.core.transcribe.settings import load_settings, save_settings

    settings = load_settings(tmp_path)
    settings.notify_transcription_finished = False
    save_settings(tmp_path, settings)
    back = load_settings(tmp_path)
    assert back.notify_transcription_finished is False
    assert back.toasts_enabled is True


def test_cast_keeps_its_switch(tmp_path) -> None:
    from quill.core.podcasts import history as history_module

    history = history_module.PodcastHistory(notify_transcription_finished=False)
    history_module.save_history(tmp_path, history)
    assert history_module.load_history(tmp_path).notify_transcription_finished is False
