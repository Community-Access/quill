"""Native control and production entry-point smoke (display required)."""

import pytest

wx = pytest.importorskip("wx")


@pytest.mark.skipif(not wx.App.IsDisplayAvailable(), reason="Native display required")
def test_mark_dialog_and_production_dispatch(wx_session_app, quill_data_dir, monkeypatch):
    from quill.apps.player import QuillMediaPlayerFrame
    from quill.apps.player_close import stop_player_clocks
    from quill.core.media.player_playlist import track_item

    player = QuillMediaPlayerFrame()
    items = [track_item("Alpha.mp3"), track_item("Bravo.mp3"), track_item("Alpha.mp3")]
    player._replace_playlist(items, whole_book=False, current=-1)
    actions = []

    def show(dialog, label):
        assert label == "Mark Tracks"
        assert dialog.tracks.GetName() == "Tracks"
        assert dialog.tracks.GetHelpText()
        assert dialog.search.GetHelpText()
        assert dialog.summary.GetHelpText()
        dialog._bulk("all")
        assert "3 checked" in dialog.summary.GetValue()
        dialog._bulk("clear")
        dialog.search.SetValue("Alpha")
        dialog.marks.set_checked([0, 2], True)
        dialog._populate()
        assert dialog.visible == [0, 2]
        assert "2 checked" in dialog.summary.GetValue()
        dialog.search.SetValue("Bravo")
        assert "2 checked" in dialog.summary.GetValue()
        dialog.action.SetSelection(0)
        return wx.ID_OK

    monkeypatch.setattr(player, "_show_modal_dialog", show)
    monkeypatch.setattr(player, "_save_marked_tracks", actions.append)
    try:
        player._on_mark_tracks()
        assert actions == [[items[0], items[2]]]
        assert player._playlist == items
    finally:
        stop_player_clocks(player)
        player.frame.Destroy()
