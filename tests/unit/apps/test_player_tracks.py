"""Choose described audio through Player and verify the track in a saved clip."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, Mock

import pytest
import wx

from quill.core.media.listening_item import ListeningItem
from quill.core.media.player_clip_probe import audio_info
from quill.core.media.player_library import PlayerLibrary
from quill.core.media.player_sound import ListeningChoices
from quill.core.media.player_tracks import clip_index, read_options, switch
from tests.unit.apps.test_player_clips import deck as deck
from tests.unit.apps.test_player_clips import mark
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press
from tests.unit.apps.test_player_resume_policy import _book, _loaded
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening
from tests.unit.core.media.test_player_clip_export import sample


def _tracks(client):
    # MPV track IDs, track list order and FFmpeg stream order all differ.
    values = {"track-list/count": "5", "aid": "9"}
    for index, row in enumerate([
        {"type": "video"},
        {
            "type": "audio",
            "id": "11",
            "ff-index": "3",
            "lang": "eng",
            "title": "A guide",
            "visual-impaired": True,
            "demux-channels": "stereo",
        },
        {"type": "sub"},
        {"type": "audio", "id": "9", "ff-index": "1", "lang": "fr", "title": "Studio\noriginal"},
        {"type": "audio", "id": "15", "external": True},
    ]):
        values.update({f"track-list/{index}/{key}": val for key, val in row.items()})
    client.get_str.side_effect = values.get
    client.get_flag.side_effect = values.get

    def write(key, value):
        if key == "aid":
            values[key] = value
        return 0

    client.set_str.side_effect = write
    return values


@pytest.fixture
def talk(deck, monkeypatch):
    app = deck
    app.mpv = app.engine._mpv
    app.properties = _tracks(app.mpv)
    app.pick = MagicMock()
    app.pick.__enter__.return_value = app.pick
    app.pick.GetSelection.return_value = 0
    app.chooser = Mock(return_value=app.pick)
    monkeypatch.setattr(wx, "SingleChoiceDialog", app.chooser)
    return app


def test_menu_puts_described_first_tracks_current_and_reopens_only_for_this_file(
    talk, quill_data_dir, monkeypatch
):
    labels, actions = {}, {}
    monkeypatch.setattr(wx, "NewIdRef", iter(range(1, 100)).__next__)
    monkeypatch.setattr(
        wx,
        "Menu",
        lambda: Mock(Append=lambda key, label: labels.setdefault(label.replace("&", ""), key)),
    )
    talk.frame.Bind.side_effect = lambda _, fn, id: actions.update({id: fn})
    talk._keep_menu_ids = Mock()
    talk._sound_menu(wx.Menu())
    actions[labels["Audio Track..."]](None)
    assert talk.chooser.call_args.args[3] == [
        "English, A guide, described audio, stereo, Track 2",
        "French, Studio original, Track 1 (selected)",
        "Automatic. Forget this file's choice.",
    ]
    talk.pick.SetSelection.assert_called_once_with(1)
    assert "A guide" in talk.said[-1] and talk.properties["aid"] == "11"
    saved = PlayerLibrary(quill_data_dir).sound
    assert saved.track_for(str(talk.file)) == read_options(talk.mpv)[1].token
    encoded = json.dumps(saved.data())
    assert "A guide" not in encoded and talk.file.name not in encoded

    other = _book(quill_data_dir, "B.mp3")
    assert talk._open_launch_arguments([str(other)])
    _loaded(talk, 4000)
    assert talk.properties["aid"] == "auto"
    assert talk._open_launch_arguments([str(talk.file)])
    _loaded(talk, 4000)
    assert talk.properties["aid"] == "11"
    talk.pick.GetSelection.return_value = 2
    talk._on_audio_track()
    assert talk.properties["aid"] == "auto"
    assert not PlayerLibrary(quill_data_dir).sound.track_for(str(talk.file))


def test_cancel_change_and_refusal_cannot_persist(talk):
    talk._show_modal_dialog.return_value = wx.ID_CANCEL
    talk._on_audio_track()
    assert talk.properties["aid"] == "9"
    talk._show_modal_dialog.return_value = wx.ID_OK
    talk.mpv.set_str.side_effect = lambda *_: -1
    talk._on_audio_track()
    assert "could not switch" in talk.said[-1]

    def changed(*args):
        talk._player.item = ListeningItem("B.mp3", "B")
        return wx.ID_OK

    talk._show_modal_dialog.side_effect = changed
    talk._on_audio_track()
    assert "file changed" in talk.said[-1]
    assert not talk._sound_state.tracks


def test_id_reuse_cannot_apply_an_unrelated_track(talk):
    talk._on_audio_track()
    assert talk.properties["aid"] == "11"
    talk.properties["track-list/1/title"] = "Director commentary"
    talk._restore_track(talk._player.item, talk.engine)
    assert talk.properties["aid"] == "auto"
    assert "unavailable" in talk.said[-1]


def test_use_radio_rules_no_duplicate_external_and_recheck_before_switch(talk):
    talk.properties["track-list/1/visual-impaired"] = False
    talk.properties["track-list/1/title"] = "Audio Description"
    first, second = read_options(talk.mpv)
    assert second.described and not first.described
    assert second.index == 1 and clip_index(talk.mpv) == 0
    talk.properties["track-list/1/lang"] = "spa"
    with pytest.raises(ValueError, match="changed"):
        switch(talk.mpv, second)
    talk.properties["track-list/4/selected"] = True
    with pytest.raises(ValueError, match="external"):
        clip_index(talk.mpv)


def test_clip_through_deck_uses_the_selected_stream(talk, quill_data_dir):
    source = sample(quill_data_dir, ".mka", True)
    assert talk._open_launch_arguments([str(source)])
    _loaded(talk, 4000)
    assert audio_info(source).rate == 48000
    talk._on_audio_track()
    mark(talk)
    dest = quill_data_dir / "Described.mka"
    talk.dialog.__enter__.return_value.GetPath.return_value = str(dest)
    press(talk, "M", ctrl=True, alt=True, shift=True)
    assert dest.exists(), talk.said
    assert audio_info(dest).rate == 44100
    with pytest.raises(ValueError):
        audio_info(dest, 1)


@pytest.mark.parametrize(
    "key,value,error",
    [
        ("aid", "no", "Select an audio track"),
        ("track-list/count", "99999", "large"),
        ("track-list/1/id", "9", "identifiers"),
        ("track-list/1/id", "0", "identifiers"),
        ("track-list/1/id", "2; stop", "identifiers"),
    ],
)
def test_malformed_or_ambiguous_tracks_rejected(talk, key, value, error):
    talk.properties[key] = value
    with pytest.raises(ValueError, match=error):
        clip_index(talk.mpv)


def test_no_track_single_track_unknown_label_and_web(talk):
    talk.properties["track-list/count"] = "0"
    talk._on_audio_track()
    assert "does not report" in talk.said[-1]
    talk.properties.update({
        "track-list/count": "2",
        "track-list/1/lang": "und",
        "track-list/1/title": "",
        "track-list/1/visual-impaired": False,
    })
    talk._on_audio_track()
    assert "one audio track" in talk.said[-1] and "unavailable" in talk.said[-1]
    talk._player.item = ListeningItem("https://example.org/live", "Live")
    talk._on_audio_track()
    assert "local file" in talk.said[-1]
    talk.chooser.assert_not_called()


def test_ignore_bad_settings_and_never_save_urls():
    saved = ListeningChoices({
        "tracks": {"x" * 64: "1" * 64, "4" * 64: "https://example.org", "a" * 64: 2}
    })
    assert not saved.tracks
    for path, value in [("https://example.org", "1" * 64), ("A.mp3", "foo")]:
        with pytest.raises(ValueError):
            saved.set_track(path, value)


def test_ambiguous_stream_order_blocks_export_but_keeps_audition(talk):
    talk.properties.pop("track-list/1/ff-index")
    talk._on_audio_track()
    assert talk.properties["aid"] == "11"
    with pytest.raises(ValueError, match="order"):
        clip_index(talk.mpv)


def test_inoperative_write_and_bad_layout_do_not_leak_a_choice(talk):
    talk.mpv.set_str.side_effect = None
    talk.mpv.set_str.return_value = 0
    talk._on_audio_track()
    assert "could not switch" in talk.said[-1] and not talk._sound_state.tracks
    talk.properties = _tracks(talk.mpv)
    talk._on_audio_track()
    assert talk.properties["aid"] == "11"
    talk.properties["track-list/1/id"] = "9"
    talk._restore_track(talk._player.item, talk.engine)
    assert talk.properties["aid"] == "auto" and "Could not restore" in talk.said[-1]
