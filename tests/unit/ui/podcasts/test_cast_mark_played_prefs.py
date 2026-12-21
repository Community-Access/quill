"""The Manager and the Cast command share one Mark All as Played decision."""

from types import SimpleNamespace
from unittest.mock import Mock

from quill.core import paths
from quill.core.podcasts import ask_prefs
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.core.undo_last import UndoSlot
from quill.ui import undo_file_jobs, undo_last_ui
from quill.ui.main_frame_podcast_session import PodcastSessionMixin
from quill.ui.podcasts import manager_actions, manager_menus, mark_played_confirm_dialog


def _manager(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(undo_last_ui, "_slot", UndoSlot())
    monkeypatch.setattr(undo_last_ui, "_data_dir", tmp_path)
    monkeypatch.setattr(undo_file_jobs, "_jobs", None)
    episode = PodcastEpisode("fresh", "Intro", "https://fixture.invalid/1", position_ms=21000)
    previous = PodcastEpisode("old", "Earlier", "https://fixture.invalid/2", played=True)
    show = PodcastShow("a", "A show", "https://fixture.invalid/feed", episodes=[episode, previous])
    host = manager_actions.ManagerActionsMixin()
    host._safe_mode = False
    host.dialog = object()
    host._library = PodcastLibrary(shows=[show])
    host._current_show = show
    host._on_library_changed = Mock()
    host._fill_episodes = Mock()
    host._refresh_episode_list = Mock()
    host.refresh_tree = Mock()
    host._announce = Mock()
    return host, manager_menus.show_actions(host, show)["mark_all_played"]


def test_manager_honors_the_saved_choice_and_preserves_undo(tmp_path, monkeypatch):
    host, command = _manager(tmp_path, monkeypatch)
    question = Mock(side_effect=AssertionError("Already opted out"))
    monkeypatch.setattr(mark_played_confirm_dialog, "MarkPlayedConfirmDialog", question)
    ask_prefs.set_ask_before_mark_all_played(tmp_path, False)
    show = host._current_show
    assert command.enabled
    command.run()
    assert all(episode.played for episode in show.episodes)
    host._on_library_changed.assert_called_once()
    question.assert_not_called()
    assert not manager_menus.show_actions(host, show)["mark_all_played"].enabled
    undo_last_ui._slot.take().undo()
    assert [episode.played for episode in show.episodes] == [False, True]
    assert show.episodes[0].position_ms == 21000


def test_manager_cancel_then_confirm_once_applies_to_main_command(tmp_path, monkeypatch):
    host, command = _manager(tmp_path, monkeypatch)
    show = host._current_show
    question = Mock()
    question.return_value.show.side_effect = [(False, True), (True, True)]
    monkeypatch.setattr(mark_played_confirm_dialog, "MarkPlayedConfirmDialog", question)
    command.run()
    assert ask_prefs.ask_before_mark_all_played(tmp_path)
    host._on_library_changed.assert_not_called()
    assert not show.episodes[0].played
    assert question.call_args.args == (host.dialog,)
    message = question.call_args.kwargs["message"]
    assert "1 unplayed" in message and show.title in message and "delete" not in message
    command.run()
    assert not ask_prefs.ask_before_mark_all_played(tmp_path)
    undo_last_ui._slot.take().undo()
    main = SimpleNamespace(
        frame=object(),
        _announce=Mock(),
        _podcast_library=host._library,
        _save_podcast_library=Mock(),
    )
    PodcastSessionMixin.podcast_mark_all_played(main, show)
    assert all(episode.played for episode in show.episodes)
    main._save_podcast_library.assert_called_once()
    assert question.call_count == 2


def test_shared_choice_keeps_existing_delete_after_play_and_undo(tmp_path, monkeypatch):
    host, command = _manager(tmp_path, monkeypatch)
    ask_prefs.set_ask_before_mark_all_played(tmp_path, False)
    host._library.settings.delete_after_play = True
    audio = tmp_path / "episode.mp3"
    audio.write_bytes(b"audio")
    episode = host._current_show.episodes[0]
    episode.downloaded_path = str(audio)
    command.run()
    assert episode.played and not episode.downloaded_path and not audio.exists()
    undo_last_ui._slot.take().undo()
    assert not episode.played and episode.position_ms == 21000
    assert episode.downloaded_path == str(audio)
    assert audio.read_bytes() == b"audio"


def _press_default(monkeypatch):
    """Simulate Enter through the shared dialog's actual buttons and result handling."""
    import wx

    ids = {}
    message = Mock()
    monkeypatch.setattr(wx, "Dialog", Mock())
    monkeypatch.setattr(wx, "BoxSizer", Mock())
    monkeypatch.setattr(wx, "StaticText", message)
    checkbox = Mock()
    checkbox.GetValue.return_value = True
    monkeypatch.setattr(wx, "CheckBox", Mock(return_value=checkbox))

    def button(_parent, button_id, _text):
        action = Mock()
        action.SetDefault.side_effect = lambda: ids.update(default=button_id)
        action.SetFocus.side_effect = lambda: ids.update(focus=button_id)
        return action

    monkeypatch.setattr(wx, "Button", button)
    monkeypatch.setattr(
        mark_played_confirm_dialog,
        "show_modal_dialog",
        lambda *_args, **_kwargs: ids["default"],
    )
    return ids, message


def test_manager_and_main_cancel_download_removal_by_default(tmp_path, monkeypatch):
    import wx

    host, command = _manager(tmp_path, monkeypatch)
    ids, message = _press_default(monkeypatch)
    show = host._current_show
    episode = show.episodes[0]
    audio = tmp_path / "preserve.mp3"
    audio.write_bytes(b"original")
    episode.downloaded_path = str(audio)
    host._library.scope_overrides["show:a"] = {"delete_after_play": True}
    main = SimpleNamespace(
        frame=object(),
        _announce=Mock(),
        _podcast_library=host._library,
        _save_podcast_library=Mock(),
    )
    for run in (command.run, lambda: PodcastSessionMixin.podcast_mark_all_played(main, show)):
        ids.clear()
        run()
        assert ids == {"default": wx.ID_CANCEL, "focus": wx.ID_CANCEL}
        assert "1 downloaded copy" in message.call_args.kwargs["label"]
        assert ask_prefs.ask_before_mark_all_played(tmp_path)
        assert not episode.played and episode.position_ms == 21000
        assert episode.downloaded_path == str(audio) and audio.read_bytes() == b"original"
        host._on_library_changed.assert_not_called()
        main._save_podcast_library.assert_not_called()


def test_manager_keeps_cancel_and_no_risk_main_keeps_mark_played(tmp_path, monkeypatch):
    import wx

    host, command = _manager(tmp_path, monkeypatch)
    ids, message = _press_default(monkeypatch)
    audio = tmp_path / "kept.mp3"
    audio.write_bytes(b"retained")
    host._current_show.episodes[0].downloaded_path = str(audio)
    command.run()
    assert ids["default"] == wx.ID_CANCEL
    assert ask_prefs.ask_before_mark_all_played(tmp_path)
    ids.clear()
    main = SimpleNamespace(
        frame=object(),
        _announce=Mock(),
        _podcast_library=host._library,
        _save_podcast_library=Mock(),
    )
    PodcastSessionMixin.podcast_mark_all_played(main, host._current_show)
    assert ids["default"] == wx.ID_OK
    assert host._current_show.episodes[0].played
    assert "delete" not in message.call_args.kwargs["label"]
    assert audio.read_bytes() == b"retained"
    assert not ask_prefs.ask_before_mark_all_played(tmp_path)
