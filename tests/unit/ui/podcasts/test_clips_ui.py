"""The clip keys, preview and the Clips window, with a fake player (Podcast PR 8)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
import wx

from quill.core.podcasts import clips as cl
from quill.ui.podcasts import clip_host, clip_keys
from tests.wx_session import shared_wx_app


@pytest.fixture
def wx_app():
    yield wx.GetApp() or shared_wx_app()


class _Controller:
    def __init__(self) -> None:
        self.position = 0
        self.playing = True
        self.seeks: list[int] = []
        self.state = SimpleNamespace(show_id="s", episode_guid="g")

    def position_ms(self) -> int:
        return self.position

    def length_ms(self) -> int:
        return 3_600_000

    def is_playing(self) -> bool:
        return self.playing

    def seek(self, ms: int) -> None:
        self.seeks.append(ms)
        self.position = ms

    def toggle_play_pause(self) -> None:
        self.playing = not self.playing


class _Host:
    def __init__(self, tmp_path) -> None:
        episode = SimpleNamespace(
            guid="g",
            title="Thursday",
            link="https://e.example/ep",
            downloaded_path="",
            duration_seconds=3600,
        )
        self.show = SimpleNamespace(id="s", title="Pod", find_episode=lambda guid: episode)
        self._podcast_library = SimpleNamespace(find_show=lambda sid: self.show)
        self._podcast_controller = _Controller()
        self.said: list[str] = []
        self._clip_store = cl.ClipStore(tmp_path / "clips.json")

    def _announce(self, text: str) -> None:
        self.said.append(text)


class _Key:
    def __init__(self, char: str, *, ctrl=False, alt=False, shift=False) -> None:
        self.char, self.ctrl, self.alt, self.shift = char, ctrl, alt, shift

    def GetUnicodeKey(self) -> int:
        return ord(self.char)

    def ControlDown(self) -> bool:
        return self.ctrl

    def AltDown(self) -> bool:
        return self.alt

    def ShiftDown(self) -> bool:
        return self.shift


def test_brackets_mark_the_edges_and_say_the_length(wx_app, tmp_path) -> None:
    host = _Host(tmp_path)
    host._podcast_controller.position = 1_110_000
    assert clip_keys.handle(host, _Key("["))
    host._podcast_controller.position = 1_155_000
    assert clip_keys.handle(host, _Key("]"))
    assert host.said == ["Clip start, 18:30", "Clip end, 19:15, clip 45 seconds"]


def test_other_keys_and_text_fields_are_left_alone(wx_app, tmp_path) -> None:
    host = _Host(tmp_path)
    assert not clip_keys.handle(host, _Key("a"))
    host._winamp_focus_is_text_entry = lambda: True
    assert not clip_keys.handle(host, _Key("["))
    assert host.said == []


def test_altgr_brackets_count_as_plain_and_alt_nudges_a_marked_edge(wx_app, tmp_path) -> None:
    host = _Host(tmp_path)
    host._podcast_controller.position = 10_000
    clip_keys.handle(host, _Key("[", ctrl=True, alt=True))  # AltGr
    assert host.said[-1] == "Clip start, 0:10"
    host._podcast_controller.position = 60_000
    clip_keys.handle(host, _Key("]"))
    clip_keys.handle(host, _Key("[", alt=True))
    assert "0.1 earlier" in host.said[-1] or "0.1 earlier" in host.said[-2]


def test_preview_plays_the_padded_range_then_returns_and_says_so(wx_app, tmp_path) -> None:
    host = _Host(tmp_path)
    ctrl = host._podcast_controller
    ctrl.position = 5_000
    clip = cl.Clip("c", "s", "g", "Mail", 100_000, 145_000)
    clip_host.preview(host, clip)
    render = clip_host.render_for(clip, ctrl.length_ms())
    assert ctrl.seeks[0] == render.start_ms == 100_000 - clip_host.PAD_MS
    ctrl.position = render.end_ms + 1
    host._clip_preview._tick(None)
    assert ctrl.seeks[-1] == 5_000
    assert host.said[-1].startswith("End of clip, 45 seconds") or "End of clip" in host.said[-1]
    assert host._clip_preview is None


def test_preview_and_save_ask_the_same_function_for_the_range(wx_app) -> None:
    import inspect

    from quill.ui.podcasts import clips_window

    assert "render_for(" in inspect.getsource(clip_host.preview)
    assert "render_for(" in inspect.getsource(clips_window.ClipsWindow.save)


def test_the_clips_window_lists_title_first_and_copies_the_quote(
    wx_app, tmp_path, monkeypatch
) -> None:
    from quill.ui.podcasts.clips_window import ClipsWindow

    host = _Host(tmp_path)
    host.frame = wx.Frame(None)
    host._clip_store.add(cl.Clip("c1", "s", "g", "Listener mail", 754_000, 799_000))
    win = ClipsWindow(host.frame, host=host)
    try:
        assert win.list.GetString(0) == "Listener mail, 12:34, 45 seconds"
        copied: list[str] = []
        win._copy = lambda text, said: copied.append(text)
        win.copy_link()
        win.copy_quote()
        assert copied[0] == "https://e.example/ep#t=754"
        assert copied[1].endswith("(Pod, Thursday, 12:34)")
        win._confirm_delete = lambda chosen: False
        win.delete()
        assert win.list.GetCount() == 1 and host.said[-1] == "Nothing deleted"
        win._confirm_delete = lambda chosen: True
        win.delete()
        assert win.list.GetCount() == 0 and host.said[-1] == "Deleted 1 clip"
    finally:
        win.frame.Destroy()
        host.frame.Destroy()
