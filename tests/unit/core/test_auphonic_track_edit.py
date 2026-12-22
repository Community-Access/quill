"""#2200: the multitrack editor's model and a track plan sent end to end, no network.

The window is a thin shell over :mod:`quill.core.publish.auphonic_track_edit`, so
the list work, the multi-edit rule and the plain-words summary are proved here;
the run goes through the real client against :mod:`tests.unit.core.auphonic_fake`.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from quill.core.publish.auphonic_plan import (
    MULTITRACK,
    QUICK_CLEANUP,
    AuphonicChoices,
    confirmation_text,
    problem,
    tracks_choose_settings,
)
from quill.core.publish.auphonic_run import SAVED, Runner
from quill.core.publish.auphonic_track_edit import FIELDS, TrackEditor, parse_offset
from quill.core.publish.auphonic_tracks import MasterSettings, TrackSettings
from tests.unit.core.auphonic_fake import FakeAuphonic


def _files(folder: Path, *names: str) -> list[Path]:
    out = []
    for name in names:
        path = folder / name
        path.write_bytes(b"x" * 8)
        out.append(path)
    return out


def _editor(tmp_path: Path, *names: str) -> TrackEditor:
    return TrackEditor.from_files(_files(tmp_path, *names))


def _ids(editor: TrackEditor) -> list[str]:
    return [p.track_id for p in editor.plans]


# -- the list --------------------------------------------------------------------


def test_tracks_start_named_after_their_files_in_queue_order(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "Host.wav", "Guest.wav", "Music.wav")
    assert _ids(editor) == ["Host", "Guest", "Music"]
    assert editor.labels()[0] == "1. Host: preset or default settings"


def test_move_up_and_down_keep_files_and_settings_together(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav", "c.wav")
    editor.apply_changes([2], {"gain": -3})
    assert editor.move([2], -1) == [1]
    assert _ids(editor) == ["a", "c", "b"]
    assert [p.name for p in editor.paths] == ["a.wav", "c.wav", "b.wav"]
    assert editor.plans[1].settings.gain == -3  # the settings travelled with "c"
    assert editor.move([1], 1) == [2]
    assert _ids(editor) == ["a", "b", "c"]


def test_a_selection_moves_as_a_block_and_stops_at_the_edge(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav", "c.wav", "d.wav")
    assert editor.move([1, 2], -1) == [0, 1]
    assert _ids(editor) == ["b", "c", "a", "d"]
    assert editor.move([0, 1], -1) == [0, 1]  # already first: nothing shuffles
    assert _ids(editor) == ["b", "c", "a", "d"]
    assert editor.move([2, 3], 1) == [2, 3]
    assert editor.move([], 1) == []


def test_rename_refuses_empty_reserved_and_duplicate_names(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav")
    assert editor.rename(0, "Host") == ""
    assert _ids(editor) == ["Host", "b"]
    assert "needs a name" in editor.rename(0, "   ")
    assert "already called b" in editor.rename(0, "b")
    assert "reserved" in editor.rename(0, "image")
    assert editor.rename(0, 'He said "hi"') == ""
    assert '"' not in editor.plans[0].track_id
    assert _ids(editor)[1] == "b"


def test_remove_takes_tracks_out_but_never_touches_the_files(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav", "c.wav")
    assert editor.remove([0, 2]) == ["a", "c"]
    assert _ids(editor) == ["b"]
    assert (tmp_path / "a.wav").exists() and (tmp_path / "c.wav").exists()


def test_added_files_become_last_tracks_with_unique_names(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav")
    sub = tmp_path / "more"
    sub.mkdir()
    (sub / "a.wav").write_bytes(b"x")
    assert editor.add([sub / "a.wav", tmp_path / "a.wav"]) == ["a (2)"]  # the repeat is ignored
    assert _ids(editor) == ["a", "b", "a (2)"]


# -- the multi-edit rule ---------------------------------------------------------


def test_the_window_shows_the_first_selected_tracks_values(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav")
    editor.apply_changes([0], {"role": "foreground", "gain": 3})
    editor.apply_changes([1], {"role": "background", "gain": -6})
    shown = editor.shown_values([1, 0])
    assert shown["role"] == "background" and shown["gain"] == -6


def test_only_changed_controls_are_applied_to_every_selected_track(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav", "c.wav")
    editor.apply_changes([0], {"gain": 3, "compressor": "hard"})
    editor.apply_changes([1], {"gain": -6, "compressor": "soft"})
    editor.apply_changes([2], {"gain": 0})
    assert editor.apply_changes([0, 1, 2], {"role": "foreground"}) == 3
    gains = [p.settings.gain for p in editor.plans]
    assert gains == [3, -6, 0]  # untouched controls kept each track's own value
    assert [p.settings.compressor for p in editor.plans] == ["hard", "soft", None]
    assert {p.settings.role for p in editor.plans} == {"foreground"}


def test_choosing_not_chosen_clears_a_setting_on_every_selected_track(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav")
    editor.apply_changes([0, 1], {"pan": "L25", "gain": 2})
    editor.apply_changes([0, 1], {"pan": None})
    assert [p.settings.pan for p in editor.plans] == [None, None]
    assert [p.settings.gain for p in editor.plans] == [2, 2]


def test_denoising_is_one_control_over_two_settings(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav")
    editor.apply_changes([0], {"denoise": "dynamic"})
    assert editor.plans[0].settings.denoise is True
    assert editor.plans[0].settings.denoise_method == "dynamic"
    assert editor.shown_values([0])["denoise"] == "dynamic"
    editor.apply_changes([0], {"denoise": "off"})
    assert editor.plans[0].settings.denoise is False
    assert editor.shown_values([0])["denoise"] == "off"
    editor.apply_changes([0], {"denoise": None})
    assert editor.plans[0].settings == TrackSettings()


def test_every_field_offers_only_values_the_data_model_accepts(tmp_path: Path) -> None:
    for item in FIELDS:
        if item.choices is None:
            continue
        for value, _words in item.choices:
            editor = _editor(tmp_path, "a.wav", "b.wav")
            editor.apply_changes([0], {"role": "ducking"})  # so background-only fields apply
            if item.key in {"denoise_amount", "breath_amount", "hum_frequency", "hum_amount"}:
                editor.apply_changes([0], {"denoise": "dynamic"})
            editor.apply_changes([0], {item.key: value})
            if item.key == "denoise":
                continue  # a method without a name is checked below
            assert editor.plans[0].settings.problems(sync_tracks=True) == [], (item.key, value)
            assert item.read(editor.plans[0].settings) == value


def test_offsets_are_parsed_in_words() -> None:
    assert parse_offset("") is None
    assert parse_offset(" 12,5 ") == 12.5
    with pytest.raises(ValueError, match="number of seconds"):
        parse_offset("soon")
    with pytest.raises(ValueError, match="zero or a positive"):
        parse_offset("-3")
    with pytest.raises(ValueError, match="zero or a positive"):
        parse_offset("nan")


# -- the summary -----------------------------------------------------------------


def test_the_summary_names_every_track_in_order_with_what_it_gets(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "Host.wav", "Music.wav")
    editor.rename(1, "Theme")
    editor.apply_changes([0], {"role": "foreground", "gain": 3})
    editor.apply_changes([1], {"role": "ducking", "pan": "L25"})
    editor.master = MasterSettings(loudness_target=-16, loudness_method="program")
    text = editor.summary()
    assert "2 tracks will be sent to Auphonic, in this order" in text
    assert "Track 1: file Host.wav: foreground role, gain +3 decibels." in text
    assert "Track 2: file Music.wav, called Theme: ducking background role" in text
    assert "pan left 25 percent" in text
    assert "Final mix: loudness -16 LUFS (program loudness)." in text
    assert "must already start together" in text  # timing is said, not assumed
    assert "Not ready" not in text


def test_the_summary_says_what_stops_the_mix(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav")
    assert "Not ready to send yet" in editor.summary()
    assert "at least 2 tracks" in editor.summary()
    editor.add(_files(tmp_path, "b.wav"))
    editor.apply_changes([0], {"background_gain": -6})  # not a background track
    assert "Background gain only applies" in editor.summary()
    assert "No tracks" in TrackEditor().summary()


# -- end to end against the fake ---------------------------------------------------


def _runner(tmp_path: Path) -> Runner:
    return Runner("tok", tmp_path / "pending.json", sleep=lambda _s: None, poll_seconds=1.0)


def _edited(tmp_path: Path) -> tuple[TrackEditor, AuphonicChoices]:
    editor = _editor(tmp_path, "Host.wav", "Guest.wav", "Music.wav")
    editor.move([2], -1)  # Music before Guest
    editor.rename(0, "Presenter")
    editor.apply_changes([0], {"role": "foreground", "gain": -3, "denoise": "dynamic"})
    editor.apply_changes([1], {"role": "ducking", "background_gain": -12, "pan": "R25"})
    editor.master = MasterSettings(loudness_target=-16, loudness_method="dialog", sync_tracks=False)
    choices = AuphonicChoices(
        mode=MULTITRACK,
        title="Interview",
        tracks=editor.plan(),
        track_files=tuple(editor.paths),
    )
    return editor, choices


def test_an_edited_plan_is_sent_in_its_order_with_its_names_and_settings(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    editor, choices = _edited(tmp_path)
    result = _runner(tmp_path).send(choices, list(editor.paths), tmp_path / "out")
    assert [o.state for o in result.outcomes] == [SAVED]
    (production,) = auphonic_fake.productions.values()
    body = production.body
    assert [e["id"] for e in body["multi_input_files"]] == ["Presenter", "Music", "Guest"]
    first = body["multi_input_files"][0]["algorithms"]
    assert first == {
        "backforeground": "foreground",
        "gain": -3,
        "denoise": True,
        "denoisemethod": "dynamic",
    }
    assert "algorithms" not in body["multi_input_files"][2]  # Guest was given nothing
    assert body["multi_input_files"][1]["algorithms"] == {
        "backforeground": "ducking",
        "backgroundgain": -12,
        "pan": "R25",
    }
    assert body["algorithms"] == {
        "loudnesstarget": -16,
        "loudnessmethod": "dialog",
        "sync_tracks": False,
    }
    assert "loudnesstype" not in str(body)
    # Every track is uploaded under its edited name, in the edited order.
    assert production.uploads == ["Presenter", "Music", "Guest"]


def test_nothing_is_uploaded_until_the_run_and_the_plan_is_the_one_confirmed(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    editor, choices = _edited(tmp_path)
    text = confirmation_text(
        choices,
        list(editor.paths),
        [],
        tmp_path / "out",
        track_plan=choices.tracks if tracks_choose_settings(choices.tracks) else None,
    )
    assert auphonic_fake.requests == []  # reading the confirmation contacts nobody
    order = [text.index(name) for name in ("Presenter", "Music", "Guest")]
    assert order == sorted(order)
    assert "foreground role, gain -3 decibels" in text
    assert "Final mix:" in text and "-16 LUFS" in text


def test_a_rename_only_plan_still_combines_with_quick_cleanup(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav")
    editor.rename(0, "Host")
    choices = AuphonicChoices(
        mode=MULTITRACK,
        title="Talk",
        processing=QUICK_CLEANUP,
        tracks=editor.plan(),
        track_files=tuple(editor.paths),
    )
    assert not tracks_choose_settings(choices.tracks)
    assert problem(choices, list(editor.paths)) == ""
    _runner(tmp_path).send(choices, list(editor.paths), tmp_path / "out")
    (production,) = auphonic_fake.productions.values()
    ids = [e["id"] for e in production.body["multi_input_files"]]
    assert ids == ["Host", "b"]
    assert production.body["multi_input_files"][0]["algorithms"]["filtering"] is True


def test_track_settings_cannot_be_combined_with_quick_cleanup(tmp_path: Path) -> None:
    editor, choices = _edited(tmp_path)
    mixed = replace(choices, processing=QUICK_CLEANUP)
    assert "cannot be combined" in problem(mixed, list(editor.paths))


def test_a_plan_with_problems_is_refused_before_anything_is_sent(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav")
    editor.apply_changes([0], {"ducking_fade_ms": 500})  # not a ducking track
    choices = AuphonicChoices(
        mode=MULTITRACK, title="T", tracks=editor.plan(), track_files=tuple(editor.paths)
    )
    assert "Ducking fade time only applies" in problem(choices, list(editor.paths))
    assert auphonic_fake.posts() == []


def test_removing_a_track_to_one_is_refused_in_words(tmp_path: Path) -> None:
    editor = _editor(tmp_path, "a.wav", "b.wav")
    editor.remove([1])
    choices = AuphonicChoices(
        mode=MULTITRACK, title="T", tracks=editor.plan(), track_files=tuple(editor.paths)
    )
    assert "at least 2" in problem(choices, list(editor.paths))


def test_without_an_editor_the_old_multitrack_path_is_unchanged(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    files = _files(tmp_path, "a.wav", "b.wav")
    choices = AuphonicChoices(mode=MULTITRACK, title="Talk")
    _runner(tmp_path).send(choices, files, tmp_path / "out")
    (production,) = auphonic_fake.productions.values()
    assert production.body["multi_input_files"] == [
        {"type": "multitrack", "id": "a"},
        {"type": "multitrack", "id": "b"},
    ]


def test_advanced_track_fields_are_independent_and_sent(tmp_path):
    editor = _editor(tmp_path, "a.wav", "b.wav")
    editor.apply_changes(
        [0],
        {
            "denoise": "dynamic",
            "breath_amount": 12,
            "hum_frequency": 60,
            "hum_amount": 9,
            "denoise_amount": 6,
        },
    )
    editor.apply_changes([1], {"filtering": True, "filter_method": "hipfilter", "loop_trim": True})
    first, second = [p.settings.algorithms() for p in editor.plans]
    assert first["debreathamount"] == 12 and first["dehum"] == 60
    assert first["dehumamount"] == 9 and first["denoiseamount"] == 6
    assert second["filtering"] is True and second["filtermethod"] == "hipfilter"
    assert second["loop_trim"] is True and "dehum" not in second
    editor.apply_changes([0, 1], {"gain": -3})
    assert editor.plans[0].settings.breath_amount == 12
    assert editor.plans[1].settings.filter_method == "hipfilter"
