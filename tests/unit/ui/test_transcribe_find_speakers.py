"""Find speakers in the shared Transcribe a Recording window, and its models'
row in Speech Models. The windows are built for real; downloads are faked."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.recording_models import bundled_speech as bundled_speech
from tests.recording_models import speech_files as speech_files
from tests.recording_models import wait_for_models
from tests.wx_session import patch_call_after, set_help_provider, shared_wx_app

wx = pytest.importorskip("wx")


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    set_help_provider(wx.SimpleHelpProvider())  # SetHelpText stores nothing without one
    yield app


@pytest.fixture
def quiet(monkeypatch, bundled_speech):
    from quill.core.windows_dictation import model_store, openai_models

    monkeypatch.setattr(model_store, "installed_models", lambda: [])
    monkeypatch.setattr(openai_models, "cloud_problem", lambda **_k: "No key.")


def _dialog(**kwargs: Any) -> Any:
    from quill.ui.dictation_transcribe_dialog import TranscribeFileDialog

    dialog = TranscribeFileDialog(
        None, load_openai=False, weak=True, warn=lambda _s: None, **kwargs
    )
    wait_for_models(dialog)
    return dialog


def _tick(option: Any, value: bool = True) -> None:
    option.box.SetValue(value)
    event = wx.CommandEvent(wx.wxEVT_CHECKBOX, option.box.GetId())
    event.SetEventObject(option.box)
    option._on_tick(event)


def test_the_box_is_off_by_default_with_its_own_key_and_help(wx_app, quiet) -> None:
    dialog = _dialog()
    try:
        box = dialog.speakers.box
        assert box.GetLabel() == "&Find speakers" and not box.GetValue()
        assert "Speaker 1:" in box.GetHelpText() and "nothing is sent" in box.GetHelpText()
        labels = [child.GetLabel() for child in dialog.GetChildren()]
        keys = [label[label.index("&") + 1].lower() for label in labels if "&" in label]
        assert keys.count("f") == keys.count("h") == 1
        assert not dialog.speakers.count.IsEnabled()
        assert dialog.speakers.count.GetName() == "How many speakers"
        assert "Not sure" in dialog.speakers.count.GetHelpText()
    finally:
        dialog.Destroy()


def test_the_remembered_choice_reaches_the_job(wx_app, quiet, tmp_path, monkeypatch) -> None:
    from quill.core.windows_dictation import post_passes
    from quill.ui.dictation_transcribe_dialog import job_for

    monkeypatch.setattr(post_passes, "speakers_ready", lambda find=None: True)

    recording = tmp_path / "talk.wav"
    recording.write_bytes(b"RIFF")
    dialog = _dialog(paths=[recording], find_speakers=True)
    try:
        assert dialog.speakers.value is True and dialog.speakers.count.IsEnabled()
        assert dialog.speakers.count.GetStringSelection() == "Not sure"
        dialog.speakers.count.SetSelection(2)
        dialog._on_ok(wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_OK))
        choice = dialog.choice()
        assert choice is not None and choice.find_speakers is True
        preferences = type("P", (), {"remove_fillers": False, "dash": "em"})()
        job = job_for(choice, recording, preferences)
        assert job.find_speakers is True
        assert dialog.current_choice().find_speakers is True
        assert dialog.current_choice().speaker_count == job.speaker_count == 3
    finally:
        dialog.Destroy()


def _option(**kwargs: Any) -> tuple[Any, Any]:
    from quill.ui.transcribe_find_speakers import FindSpeakersOption

    frame = wx.Dialog(None)
    root = wx.BoxSizer(wx.VERTICAL)
    return frame, FindSpeakersOption(frame, root, **kwargs)


def test_declining_the_offer_clears_the_box_and_says_nothing(wx_app) -> None:
    offered: list[Any] = []
    said: list[str] = []
    later: list[Any] = []
    frame, option = _option(
        ready=lambda: False,
        offer=lambda parent, announce: offered.append(parent) or "declined",
        announce=said.append,
        say_later=lambda ms, fn: later.append(fn),
    )
    try:
        _tick(option)
        assert offered == [frame] and option.value is False
        assert said == [] and later == []  # the reader already says "not checked"
    finally:
        frame.Destroy()


def test_yes_without_a_download_says_one_sentence_a_moment_later(wx_app) -> None:
    from quill.ui.transcribe_find_speakers import NOT_DOWNLOADED

    said: list[str] = []
    later: list[tuple[int, Any]] = []
    frame, option = _option(
        ready=lambda: False,
        offer=lambda parent, announce: "missing",
        announce=said.append,
        say_later=lambda ms, fn: later.append((ms, fn)),
    )
    try:
        _tick(option)
        assert option.value is False and said == []
        assert len(later) == 1 and later[0][0] >= 200
        later[0][1]()
        assert said == [NOT_DOWNLOADED]
        assert NOT_DOWNLOADED == (
            "The speaker finding model was not downloaded; download it in Dictation "
            "Settings, Speech Models."
        )
    finally:
        frame.Destroy()


def test_ticking_keeps_the_box_once_the_models_arrive(wx_app) -> None:
    changed: list[bool] = []
    frame, option = _option(
        ready=lambda: False,
        offer=lambda parent, announce: "ready",
        on_change=lambda: changed.append(True),
    )
    try:
        _tick(option)
        assert option.value is True and changed == [True]
    finally:
        frame.Destroy()


def test_remembered_on_with_the_models_gone_opens_unchecked(wx_app) -> None:
    frame, option = _option(value=True, ready=lambda: False)
    try:
        assert option.value is False  # so checking it makes the offer
    finally:
        frame.Destroy()
    frame, option = _option(value=True, ready=lambda: True)
    try:
        assert option.value is True
    finally:
        frame.Destroy()


def test_the_stored_choice_changes_only_when_the_person_changes_it() -> None:
    from quill.ui.transcribe_find_speakers import should_remember

    # Shown unchecked only because the models are gone: keep the stored "on".
    assert not should_remember(False, True, ready=lambda: False)
    # Unchecked with the models here: the person turned it off.
    assert should_remember(False, True, ready=lambda: True)
    assert should_remember(True, False, ready=lambda: False)
    assert not should_remember(True, True, ready=lambda: True)


def test_checking_it_adds_the_cost_to_the_estimate(wx_app, quiet, tmp_path, monkeypatch) -> None:
    recording = tmp_path / "talk.wav"
    recording.write_bytes(b"RIFF")
    dialog = _dialog(paths=[recording])
    try:
        dialog._durations[recording] = (True, 3600.0)
        dialog._describe()
        assert "Finding speakers adds" not in dialog.about.GetValue()
        dialog.speakers._ready = lambda: True
        _tick(dialog.speakers)
        # Nemotron's estimate: the only model Find speakers runs.
        assert "Finding speakers adds about 3 minutes." in dialog.about.GetValue()
        _tick(dialog.speakers, False)
        assert "Finding speakers adds" not in dialog.about.GetValue()
    finally:
        dialog.Destroy()


def test_the_estimate_never_promises_zero_minutes(wx_app) -> None:
    frame, option = _option(ready=lambda: True, value=True)
    try:
        assert option.estimate_lines(30.0) == ["Finding speakers adds about 1 minute."]
        assert option.estimate_lines(0.0) == []
    finally:
        frame.Destroy()


def test_ticking_with_the_models_here_asks_nothing(wx_app) -> None:
    frame, option = _option(ready=lambda: True, offer=lambda *_a: pytest.fail("asked"))
    try:
        _tick(option)
        assert option.value is True
        _tick(option, False)  # unticking never asks either
        assert option.value is False
    finally:
        frame.Destroy()


def test_the_offer_opens_speech_models_on_their_row(wx_app, monkeypatch) -> None:
    from quill.ui import dialog_contract, transcribe_find_speakers

    asked: list[str] = []
    monkeypatch.setattr(
        dialog_contract, "show_message_box", lambda m, *_a, **_k: asked.append(m) or wx.YES
    )
    opened: list[str] = []
    ready = transcribe_find_speakers.offer_speaker_models(
        None,
        None,
        ready=lambda: True,
        open_models=lambda parent, announce, select: opened.append(select),
    )
    assert ready == "ready" and opened == ["speaker_finding_nemotron"]
    assert "121 MB" in asked[0] and "never sent anywhere" in asked[0]
    assert "Keep Speech Models open until the download finishes." in asked[0]
    assert (
        transcribe_find_speakers.offer_speaker_models(
            None, None, ready=lambda: False, open_models=lambda *a, **k: None
        )
        == "missing"
    )
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *_a, **_k: wx.NO)
    opened.clear()
    outcome = transcribe_find_speakers.offer_speaker_models(
        None, None, ready=lambda: True, open_models=lambda *a, **k: opened.append("x")
    )
    assert outcome == "declined"
    assert opened == []


class _NowThread:
    def __init__(self, target, name: str = "", daemon: bool = True) -> None:
        self._target = target

    def start(self) -> None:
        self._target()


def test_speech_models_lists_and_downloads_the_speaker_row(wx_app, monkeypatch, tmp_path) -> None:
    import quill.ui.dictation_models_dialog as module
    from quill.core.windows_dictation import model_store
    from quill.core.windows_dictation.model_catalog_speakers import SPEAKER_FINDING_NEMOTRON
    from quill.core.windows_dictation.speed_check import SpeedCheck
    from quill.ui import dictation_model_text

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path / "models"))
    monkeypatch.setattr(dictation_model_text, "needs_runtime", lambda _model: False)
    monkeypatch.setattr(module.threading, "Thread", _NowThread)
    patch_call_after(monkeypatch, lambda fn, *args: fn(*args))
    monkeypatch.setattr("quill.core.net_metered.connection_cost", lambda: "unmetered")
    asked: list[str] = []
    monkeypatch.setattr(module, "show_message_box", lambda m, *_a, **_k: asked.append(m) or wx.YES)

    def fake_download(model, *, progress=None, should_cancel=None, fetch=None):
        folder = Path(model_store.model_folder(model))
        folder.mkdir(parents=True, exist_ok=True)
        for item in model.files:
            (folder / item.name).parent.mkdir(parents=True, exist_ok=True)
            (folder / item.name).write_bytes(b"\0" * item.size)
        return folder

    monkeypatch.setattr(model_store, "download", fake_download)
    said: list[str] = []
    check = SpeedCheck(tiny=0.01, cores=12, memory_gb=8.0)
    dialog = module.SpeechModelsDialog(
        None, said.append, run_check=lambda: check, select=SPEAKER_FINDING_NEMOTRON.id
    )
    try:
        assert dialog.selected() is SPEAKER_FINDING_NEMOTRON
        assert dialog.models.GetCount() - 1 == dialog.models.GetSelection()  # older row hidden
        row = dialog.models.GetString(dialog.models.GetSelection())
        assert row.startswith("Speaker finding (Nemotron): Find speakers")
        assert "Tier" not in dialog.details.GetValue()
        assert not dialog.use.IsEnabled() and dialog.download.IsEnabled()
        dialog._on_download(None)
        assert "Speaker finding (Nemotron)" in asked[-1] and "keep up" not in asked[-1]
        assert model_store.installed(SPEAKER_FINDING_NEMOTRON)
        assert (
            said[-1] == "Speaker finding (Nemotron) is downloaded. Find speakers can now be used."
        )
        assert not dialog.use.IsEnabled()  # never a dictation engine
    finally:
        dialog.Destroy()


def test_the_estimate_is_nemotrons_even_where_the_earlier_pair_is_here(
    wx_app, monkeypatch, tmp_path
) -> None:
    """Regression (T11): the retired pair's slower estimate is gone with it."""
    from quill.core.windows_dictation import model_store
    from quill.core.windows_dictation.model_catalog_speakers import EARLIER_SPEAKER_FINDING

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    folder = model_store.model_folder(EARLIER_SPEAKER_FINDING)
    folder.mkdir(parents=True)
    for item in EARLIER_SPEAKER_FINDING.files:
        (folder / item.name).write_bytes(b"\0" * item.size)
    frame, option = _option(ready=lambda: True, value=True)
    try:
        assert option.estimate_lines(3600.0) == ["Finding speakers adds about 3 minutes."]
    finally:
        frame.Destroy()


def test_find_speakers_without_nemotron_offers_nemotron_not_the_earlier_pair(
    tmp_path, monkeypatch
) -> None:
    """Regression (T11): with the earlier pair whole on disk and Nemotron
    missing, checking Find speakers offers Nemotron's download, opens Speech
    Models on Nemotron's row, and never counts the earlier pair as ready."""
    from unittest.mock import Mock

    from quill.core.windows_dictation import model_store
    from quill.core.windows_dictation.model_catalog_speakers import (
        EARLIER_SPEAKER_FINDING,
        SPEAKER_FINDING_NEMOTRON,
    )
    from quill.ui import dialog_contract
    from quill.ui.transcribe_find_speakers import _ready, offer_speaker_models

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    folder = model_store.model_folder(EARLIER_SPEAKER_FINDING)
    folder.mkdir(parents=True)
    for item in EARLIER_SPEAKER_FINDING.files:
        (folder / item.name).write_bytes(b"\0" * item.size)
    assert not _ready()
    prompt = Mock(return_value=wx.YES)
    monkeypatch.setattr(dialog_contract, "show_message_box", prompt)
    opened = Mock()
    assert offer_speaker_models(None, open_models=opened) == "missing"
    assert "121 MB" in prompt.call_args.args[0]
    assert opened.call_args.kwargs["select"] == SPEAKER_FINDING_NEMOTRON.id
