from types import SimpleNamespace

from quill.ui.podcasts.context_rows import episode_rows
from quill.ui.podcasts.main_chapter_controls import chapter_controls_key, run_for_episode


def _host(chapters=True):
    messages = []
    calls = []
    state = SimpleNamespace(state=SimpleNamespace(name="PLAYING"), show_id="show", episode_guid="a")
    host = SimpleNamespace(
        _podcast_controller=SimpleNamespace(state=state),
        _podcast_chapters_key=("show", "a"),
        _podcast_current_chapters=[object()] if chapters else [],
        _announce=messages.append,
        podcast_next_chapter=lambda: calls.append("next"),
        podcast_previous_chapter=lambda: calls.append("previous"),
    )
    return host, messages, calls


def test_episode_menu_dims_chapter_jumps_if_no_chapters_or_other_episode():
    host, _, _ = _host(chapters=False)
    show = SimpleNamespace(id="show")
    episode = SimpleNamespace(guid="a", downloaded_path="")
    rows = dict(episode_rows(host, show, episode, cross_show=False))
    assert not rows["Previous Chapter"].enabled
    assert not rows["Next Chapter"].enabled
    host._podcast_current_chapters = [object()]
    rows = dict(episode_rows(host, show, episode, cross_show=False))
    assert rows["Previous Chapter"].enabled and rows["Next Chapter"].enabled
    episode.guid = "b"
    rows = dict(episode_rows(host, show, episode, cross_show=False))
    assert not rows["Next Chapter"].enabled


def test_open_context_menu_does_not_seek_a_different_episode():
    host, messages, calls = _host()
    key = chapter_controls_key(host)
    run_for_episode(host, "podcast_next_chapter", key)
    assert calls == ["next"]
    host._podcast_controller.state.episode_guid = "b"
    run_for_episode(host, "podcast_next_chapter", key)
    assert calls == ["next"]
    assert "unavailable" in messages[-1]
    host._podcast_chapters_key = ("show", "b")
    run_for_episode(host, "podcast_next_chapter", key)
    assert calls == ["next"]


def test_paused_current_episode_can_step_but_stopped_cannot():
    host, _, _ = _host()
    host._podcast_controller.state.state.name = "PAUSED"
    assert chapter_controls_key(host) == ("show", "a")
    host._podcast_controller.state.state.name = "STOPPED"
    assert chapter_controls_key(host) is None
