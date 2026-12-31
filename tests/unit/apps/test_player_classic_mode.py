"""Real wx Player smoke and timing instrumentation; Windows/AT acceptance separate."""

from time import perf_counter

import pytest

wx = pytest.importorskip("wx")
pytestmark = pytest.mark.skipif(not wx.App.IsDisplayAvailable(), reason="Native display required")


@pytest.mark.parametrize("start_classic", [False, True])
def test_classic_startup_auxiliary_restore_and_time_to_usable(
    wx_session_app, quill_data_dir, monkeypatch, start_classic
):
    from quill.apps.player import QuillMediaPlayerFrame
    from quill.apps.player_close import stop_player_clocks
    from quill.apps.player_transport import save_deck_pref
    from quill.core.media.player_classic_commands import EQ, PLAYLIST
    from quill.core.media.player_playlist import track_item

    save_deck_pref("classic_startup", "on" if start_classic else "off")
    save_deck_pref("startup_session", "fresh")
    started = perf_counter()
    player = QuillMediaPlayerFrame()
    try:
        player.frame.Show()
        wx.YieldIfNeeded()
        print(f"startup classic={start_classic}: {(perf_counter() - started) * 1000:.1f} ms")
        assert player._classic_active is start_classic
        if start_classic:
            assert player._playlist_view is None
            assert player._advanced_panel is None
            assert not getattr(player, "_ai_text", None)
        else:
            assert player.frame.GetMenuBar() is not None
            assert player._playlist_view is not None
            player._on_toggle_classic()
        assert player.frame.GetMenuBar() is None
        assert all(c is player._deck or not c.IsShown() for c in player._main_panel.GetChildren())
        player._replace_playlist([track_item("A.mp3"), track_item("B.mp3")], whole_book=False)
        engine = player._player
        start = perf_counter()
        player._toggle_classic_window(PLAYLIST)
        wx.YieldIfNeeded()
        print(f"first Playlist: {(perf_counter() - start) * 1000:.1f} ms")
        assert player._playlist_view.GetItemCount() == 2
        assert player._playlist_view.IsShownOnScreen()
        assert not player._notebook.IsShown()
        start = perf_counter()
        player._toggle_classic_window(EQ)
        wx.YieldIfNeeded()
        print(f"first EQ: {(perf_counter() - start) * 1000:.1f} ms")
        old = player._dsp_panel._band_sliders[0].GetValue()
        player._run_classic_mode("eq_up_0", EQ)
        assert player._dsp_panel._band_sliders[0].GetValue() == old + 1
        assert not player._notebook.IsShown()
        from quill.ui.app_preferences_dialog import PreferencesDialog

        original_modal = player._show_modal_dialog

        def timed_help(dialog, label, **kwargs):
            assert dialog.results.GetCount() > 20
            wx.CallAfter(
                lambda: (
                    print(f"first F1: {(perf_counter() - started) * 1000:.1f} ms"),
                    dialog.EndModal(wx.ID_CANCEL),
                )
            )
            return original_modal(dialog, label, **kwargs)

        started = perf_counter()
        with monkeypatch.context() as patch:
            patch.setattr(player, "_show_modal_dialog", timed_help)
            player._classic_help(EQ)
        assert player.frame.GetMenuBar() is None
        assert not player._notebook.IsShown()

        original_show = PreferencesDialog.show

        def timed_preferences(dialog):
            wx.CallAfter(
                lambda: (
                    print(f"first Preferences: {(perf_counter() - started) * 1000:.1f} ms"),
                    dialog.dialog.EndModal(wx.ID_CANCEL),
                )
            )
            return original_show(dialog)

        started = perf_counter()
        with monkeypatch.context() as patch:
            patch.setattr(PreferencesDialog, "show", timed_preferences)
            player._classic_open_preferences(EQ)
        assert player.frame.GetMenuBar() is None
        assert not player._notebook.IsShown()
        player._close_classic_window(EQ)
        player._close_classic_window(PLAYLIST)
        started = perf_counter()
        player._leave_classic()
        wx.YieldIfNeeded()
        print(f"first normal expansion: {(perf_counter() - started) * 1000:.1f} ms")
        assert player.frame.GetMenuBar() is not None
        assert player._player is engine
        assert len(player._playlist) == 2
        assert player._playlist_view is not None
        player._on_toggle_classic()
        player._leave_classic()
        assert player._player is engine
    finally:
        stop_player_clocks(player)
        player.frame.Destroy()
