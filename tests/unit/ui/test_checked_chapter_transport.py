"""Synthetic controller method tests; no network, media device or native display."""

from types import SimpleNamespace

from quill.core.media.checked_chapters import Interval, Plan
from quill.ui.audio_studio.player_panel import PlayerPanel
from quill.ui.podcasts.player_controller import PodcastPlayerController, PodcastPlayerState


class Engine:
    def __init__(self):
        self.pos = 1200
        self.playing = True
        self.seeks = []

    def seek(self, value):
        self.pos = value
        self.seeks.append(value)


class PlayerHarness:
    _checked_action = PlayerPanel._checked_action
    _checked_tick = PlayerPanel._checked_tick
    cancel_checked_chapters = PlayerPanel.cancel_checked_chapters

    def __init__(self):
        self._engine = Engine()
        self._checked_plan = Plan.build(
            (
                Interval("one", 0, 1000),
                Interval("two", 1000, 2000),
                Interval("three", 2000, 3000),
                Interval("four", 3000, 4000),
            ),
            {3},
            1200,
            finish_current=True,
        )
        self.messages = []

    def is_playing(self):
        return self._engine.playing

    def playhead_ms(self):
        return self._engine.pos

    def pause(self):
        self._engine.playing = False

    def _announce(self, message):
        self.messages.append(message)


def test_player_keeps_current_then_jumps_and_pauses_at_final():
    player = PlayerHarness()
    player._checked_tick(None)
    assert player._engine.seeks == []
    player._engine.pos = 2000
    player._checked_tick(None)
    assert player._engine.seeks == [3000]
    player._checked_tick(None)  # seek acknowledgement
    player._engine.pos = 4000
    player._checked_tick(None)
    assert not player._engine.playing
    assert player._checked_plan is None
    assert player.messages == ["Checked chapters finished."]


class CastHarness:
    _checked_action = PodcastPlayerController._checked_action
    _checked_tick = PodcastPlayerController._checked_tick
    _on_finished = PodcastPlayerController._on_finished
    cancel_checked_chapters = PodcastPlayerController.cancel_checked_chapters

    def __init__(self):
        self._engine = Engine()
        self._checked_plan = Plan((Interval("two", 1000, 2000),))
        self._state = SimpleNamespace(show_id="show", episode_guid="ep", title="Title")
        self._checked_current = lambda: True
        self.messages = []
        self._checked_announce = self.messages.append

    def position_ms(self):
        return self._engine.pos

    def is_playing(self):
        return self._engine.playing

    def toggle_play_pause(self):
        self._engine.playing = not self._engine.playing

    def _set_state(self, state):
        self._state.state = state


def test_cast_final_boundary_pauses_without_advancing():
    cast = CastHarness()
    cast._engine.pos = 2000
    cast._checked_tick(None)
    assert not cast._engine.playing
    assert cast._checked_plan is None
    assert cast._state.episode_guid == "ep"
    assert cast.messages == ["Checked chapters finished."]


def test_cast_natural_end_suppresses_episode_finished_callback():
    cast = CastHarness()
    cast._on_finished()
    assert cast._state.state is PodcastPlayerState.STOPPED
    assert cast._state.episode_guid is None
    assert cast.messages == ["Checked chapters finished."]


def test_cast_retarget_cancels_without_touching_transport():
    cast = CastHarness()
    cast._checked_current = lambda: False
    cast._engine.pos = 2500
    cast._checked_tick(None)
    assert cast._checked_plan is None
    assert cast._engine.playing
    assert cast._engine.seeks == []


def test_cast_delayed_end_after_checked_boundary_is_ignored():
    cast = CastHarness()
    cast._engine.pos = 2000
    cast._checked_tick(None)
    cast._on_finished()
    assert cast._state.episode_guid == "ep"
    assert cast.messages == ["Checked chapters finished."]


def test_player_classic_picker_configures_temporary_dialog_then_restores_deck(
    tmp_path, monkeypatch
):
    from quill.apps import player_checked_chapters

    path = tmp_path / "episode.mp3"
    path.touch()
    events = []
    panel = SimpleNamespace(has_media=lambda: True, length_ms=lambda: 1000, is_playing=lambda: True)
    host = SimpleNamespace(
        _player=panel,
        _book_path=path,
        _chapter_nodes=[("One", ("seek", 0), 1)],
        _chapters=[SimpleNamespace(title="One", start_ms=0, end_ms=1000)],
        _classic_active=True,
        _classic_modal_hook=lambda dialog, name: events.append((dialog, name)),
        _announce=events.append,
        _focus_deck=lambda: events.append("Deck"),
        frame=object(),
    )

    def choose(parent, rows, *, playing, active, configure):
        assert parent is host.frame and playing and not active
        configure("dialog")
        return None

    monkeypatch.setattr(player_checked_chapters, "choose", choose)
    player_checked_chapters.open_picker(host)
    assert events == [("dialog", "Chapters"), "Deck"]
