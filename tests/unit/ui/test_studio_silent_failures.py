"""Studio, Player and media windows that lost data or failed silently (family #3827).

Each test drives the real method on a bare namespace standing in for the
window, so no widget is built and no input is sent.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from tests.wx_session import patch_call_after


def test_feed_dialog_close_saves_the_show_settings(monkeypatch) -> None:
    from quill.ui.audio_studio import feed_dialog

    saved: list[object] = []
    monkeypatch.setattr(feed_dialog, "save_feed_config", lambda folder, cfg: saved.append(cfg))
    cfg = object()
    skipped: list[bool] = []
    dlg = SimpleNamespace(_folder="f", collect_config=lambda: cfg)
    dlg._save = lambda: feed_dialog.FolderFeedDialog._save(dlg)
    feed_dialog.FolderFeedDialog._on_close_button(
        dlg, SimpleNamespace(Skip=lambda: skipped.append(True))
    )
    assert saved == [cfg]
    assert skipped == [True]


def test_feed_dialog_save_failure_is_reported(monkeypatch) -> None:
    from quill.ui.audio_studio import feed_dialog

    def boom(folder, cfg):
        raise PermissionError("read-only folder")

    monkeypatch.setattr(feed_dialog, "save_feed_config", boom)
    messages: list[tuple[str, bool]] = []
    dlg = SimpleNamespace(
        _folder="f",
        collect_config=lambda: object(),
        _message=lambda text, *, error=False: messages.append((text, error)),
    )
    assert feed_dialog.FolderFeedDialog._save(dlg) is False
    assert len(messages) == 1
    assert messages[0][1] is True
    assert "read-only folder" in messages[0][0]


def test_tag_editor_does_not_open_blank_when_the_tags_cannot_be_read(monkeypatch, tmp_path) -> None:
    import quill.core.speech.audio_tags as audio_tags
    from quill.ui.audio_studio import tag_editor

    def boom(path):
        raise audio_tags.TagReadError("Could not read tags: corrupt frame")

    boxes: list[str] = []
    monkeypatch.setattr(audio_tags, "read_tags", boom)
    monkeypatch.setattr(audio_tags, "write_tags", lambda *a: pytest.fail("must not write"))
    monkeypatch.setattr(tag_editor, "show_message_box", lambda text, *a, **k: boxes.append(text))
    monkeypatch.setattr(
        tag_editor, "TagEditorDialog", lambda *a, **k: pytest.fail("must not open blank")
    )
    tag_editor.open_tags_in_editor(SimpleNamespace(), tmp_path / "a.mp3")
    assert len(boxes) == 1
    assert "corrupt frame" in boxes[0]


def test_book_output_name_with_a_dot_keeps_its_whole_name() -> None:
    from pathlib import Path

    from quill.ui.audio_studio.pages_shared import with_book_suffix

    assert with_book_suffix(Path(r"D:\Books\Volume 1.5"), "m4b") == Path(r"D:\Books\Volume 1.5.m4b")
    assert with_book_suffix(Path(r"D:\Books\Volume 1.5.m4b"), "mp3") == Path(
        r"D:\Books\Volume 1.5.mp3"
    )
    assert with_book_suffix(Path(r"D:\Books\Story"), "mp3") == Path(r"D:\Books\Story.mp3")


def test_ducking_a_muted_player_leaves_it_silent() -> None:
    from quill.ui.audio_studio.player_volume import PlayerVolumeMixin

    levels: list[int] = []
    player = SimpleNamespace(
        _engine=SimpleNamespace(set_volume=levels.append),
        _volume=SimpleNamespace(GetValue=lambda: 80),
        _muted=True,
    )
    PlayerVolumeMixin.duck(player)
    assert levels == []

    player._muted = False
    PlayerVolumeMixin.duck(player)
    assert levels == [20]


def test_studio_ai_off_switch_stays_off_when_the_setting_cannot_be_read(monkeypatch) -> None:
    import quill.core.ai.model_manager as model_manager
    from quill.ui.audio_studio.studio_ai_host import StudioAiHost

    def unreadable() -> bool:
        raise OSError("settings file locked")

    monkeypatch.setattr(model_manager, "load_ai_enabled", unreadable)
    assert StudioAiHost.feature_enabled(SimpleNamespace(), "narrate") is False


def test_a_failed_document_count_replaces_counting_with_the_reason(monkeypatch, tmp_path) -> None:
    import quill.core.speech.batch_export as batch_export
    from quill.ui.audio_studio import background, pages_documents

    def boom(*a, **k):
        raise PermissionError("access denied")

    labels: list[str] = []
    said: list[str] = []
    monkeypatch.setattr(batch_export, "discover_files", boom)
    monkeypatch.setattr(background, "run_one_shot", lambda fn, name: fn())
    patch_call_after(monkeypatch)
    monkeypatch.setattr(pages_documents, "spin_value", lambda c: 10)
    page = SimpleNamespace(
        source=SimpleNamespace(GetValue=lambda: str(tmp_path)),
        include=SimpleNamespace(GetValue=lambda: ""),
        exclude=SimpleNamespace(GetValue=lambda: ""),
        recursive=SimpleNamespace(GetValue=lambda: True),
        max_mb=object(),
        selected_extensions=lambda: (".txt",),
        _count_generation=0,
        _count_label=SimpleNamespace(SetLabel=lambda text: labels.append(str(text))),
        _announce_cb=lambda text: said.append(text),
        IsShown=lambda: True,
        __bool__=lambda self: True,
    )
    pages_documents.DocSourcePage.start_count(page)
    assert labels[0] == "Counting..."
    assert "access denied" in labels[-1]
    assert said and "access denied" in said[-1]


def test_try_a_sample_survives_a_temp_folder_that_no_longer_exists(monkeypatch, tmp_path) -> None:
    import tempfile

    from quill.ui import batch_speech_runner
    from quill.ui.audio_studio import try_sample

    made: list[object] = []
    real_mkdtemp = tempfile.mkdtemp

    def mkdtemp(prefix="", dir=None):
        made.append(dir)
        return real_mkdtemp(prefix=prefix, dir=dir)

    monkeypatch.setattr(batch_speech_runner, "_engine_available", lambda host: {})
    monkeypatch.setattr(try_sample.tempfile, "mkdtemp", mkdtemp)
    monkeypatch.setattr(
        try_sample.threading, "Thread", lambda **k: SimpleNamespace(start=lambda: None)
    )
    controls = SimpleNamespace(
        _req=SimpleNamespace(engine="x", temp_folder=str(tmp_path / "removed-drive")),
        _host=None,
        _folders=[],
        _stop=None,
        button=SimpleNamespace(SetLabel=lambda text: None),
        _set_text=lambda text: None,
        _say=lambda text: None,
    )
    try_sample.SampleControls.start(controls)
    assert made == [None]
    assert len(controls._folders) == 1


def test_a_clip_that_ffmpeg_fails_to_make_is_removed(monkeypatch, tmp_path) -> None:
    import os
    import subprocess

    import quill.core.speech.ffmpeg as ffmpeg_mod
    import quill.stability.safe_subprocess as safe
    from quill.ui.media import recap_actions

    made: list[str] = []
    real_mkstemp = recap_actions.tempfile.mkstemp

    def mkstemp(**kwargs):
        handle, name = real_mkstemp(dir=str(tmp_path), **kwargs)
        made.append(name)
        return handle, name

    monkeypatch.setattr(ffmpeg_mod, "find_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(recap_actions.tempfile, "mkstemp", mkstemp)

    def timeout(*a, **k):
        raise subprocess.TimeoutExpired("ffmpeg", 180)

    monkeypatch.setattr(safe, "run_subprocess_safely", timeout)
    with pytest.raises(subprocess.TimeoutExpired):
        recap_actions._clip_audio("a.mp3", 0, 1000)
    assert made and not os.path.exists(made[0])

    monkeypatch.setattr(
        safe,
        "run_subprocess_safely",
        lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "bad input"),
    )
    with pytest.raises(RuntimeError):
        recap_actions._clip_audio("a.mp3", 0, 1000)
    assert not os.path.exists(made[-1])


def test_feed_dialog_cancel_button_event_saves_the_show_settings(
    monkeypatch, tmp_path, wx_session_app
) -> None:
    """Close, Escape and the title-bar X reach the real dialog as ID_CANCEL.

    The test above calls the handler directly, so it cannot tell whether the
    dialog is wired to it; this one builds the dialog and sends the event.
    """
    import wx

    from quill.ui.audio_studio import feed_dialog

    saved: list[object] = []
    monkeypatch.setattr(feed_dialog, "save_feed_config", lambda folder, cfg: saved.append(cfg))
    dlg = feed_dialog.FolderFeedDialog(None, tmp_path)
    try:
        saved.clear()  # building the dialog may save once; only Close is under test
        event = wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_CANCEL)
        event.SetEventObject(dlg)
        dlg.ProcessEvent(event)
        assert len(saved) == 1
    finally:
        dlg.Destroy()
