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


def test_real_windows_checkbox_picker_apply_preserves_occurrence_identity(
    monkeypatch, request, tmp_path
):
    """Native wx4.4 Windows checkbox events, not direct mutation of TrackMarks."""
    if wx.Platform != "__WXMSW__":
        pytest.skip("requires native Windows wxPython 4.4")
    # The supported Windows CI target is pinned to wxPython 4.4. Don't silently
    # skip for a downgraded runtime or unavailable native checkbox support.
    assert wx.VERSION[:2] >= (4, 4)
    request.getfixturevalue("wx_session_app")
    request.getfixturevalue("quill_data_dir")
    from quill.apps.player import QuillMediaPlayerFrame
    from quill.apps.player_close import stop_player_clocks
    from quill.core.media.player_playlist import track_item

    alpha, bravo, delta, final = (
        tmp_path / name for name in ("Alpha.mp3", "Bravo.mp3", "Delta.mp3", "Final.mp3")
    )
    for path in (alpha, bravo, delta, final):
        path.write_bytes(path.name.encode())
    items = [
        track_item(str(alpha)),
        track_item(str(bravo)),
        track_item(str(alpha)),
        track_item(str(delta)),
        track_item(str(final)),
    ]
    assert items[0] == items[2] and items[0] is not items[2]

    player = QuillMediaPlayerFrame()
    player._replace_playlist(items, whole_book=False, current=-1)
    plays = []
    monkeypatch.setattr(player, "_play_row", plays.append)

    def show(dialog, label):
        assert label == "Mark Tracks"
        listing = dialog.tracks
        assert isinstance(listing, wx.ListCtrl)
        assert listing.HasCheckBoxes()
        assert listing.GetItemCount() == 5
        assert not dialog.apply.IsEnabled()

        # The two identical tracks are independent occurrences. Select and
        # focus the first without checking it; mark only the second and Final.
        listing.CheckItem(2, True)
        listing.CheckItem(4, True)
        listing.Select(0)
        listing.Focus(0)
        assert [listing.IsItemChecked(i) for i in range(5)] == [False, False, True, False, True]
        assert "2 checked" in dialog.summary.GetValue()
        assert dialog.apply.IsEnabled()

        # A filter conceals both selected occurrences. Checking/unchecking an
        # entirely different visible row must leave the hidden marks intact.
        dialog.search.SetValue("Bravo")
        assert listing.GetItemCount() == 1
        assert not listing.IsItemChecked(0)
        assert "2 checked" in dialog.summary.GetValue()
        listing.CheckItem(0, True)
        assert "3 checked" in dialog.summary.GetValue()
        listing.CheckItem(0, False)
        assert "2 checked" in dialog.summary.GetValue()
        dialog.search.SetValue("Alpha")
        assert listing.GetItemCount() == 2
        assert [listing.IsItemChecked(i) for i in range(2)] == [False, True]
        assert "2 checked" in dialog.summary.GetValue()
        assert dialog.marks.rows() == [2, 4]

        dialog.action.SetSelection(4)  # Remove references, not files.
        return wx.ID_OK

    monkeypatch.setattr(player, "_show_modal_dialog", show)
    try:
        player._on_mark_tracks()
        assert len(player._playlist) == 3
        assert player._playlist[0] is items[0]
        assert player._playlist[1] is items[1]
        assert player._playlist[2] is items[3]
        assert not plays
        assert player._playlist_index == -1
        for path in (alpha, bravo, delta, final):
            assert path.read_bytes() == path.name.encode()
    finally:
        stop_player_clocks(player)
        player.frame.Destroy()
