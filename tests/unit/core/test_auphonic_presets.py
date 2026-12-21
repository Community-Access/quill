"""#2200 PR 5: multitrack presets (names, not files) and the preset client.

Run against the shared fake (tests/unit/core/auphonic_fake.py): no network, no
account. Every preset field name is UNVERIFIED against a live account; see
``PRESET_FIELD_STATUS``. The deletion policy is tested too: Quill never removes
a preset or a production from the account.
"""

# ruff: noqa: F811 -- the shared fixture is imported, then named as a parameter

from __future__ import annotations

import inspect

import pytest

from quill.core.publish import auphonic, auphonic_presets
from quill.core.publish import auphonic_preset_model as model
from quill.core.publish.auphonic_tracks import (
    MasterSettings,
    MultitrackPlan,
    TrackPlan,
    TrackSettings,
)
from tests.unit.core.auphonic_fake import FakeAuphonic, auphonic_fake  # noqa: F401


def _plan(*names: str, **settings: TrackSettings) -> MultitrackPlan:
    return MultitrackPlan(
        tuple(TrackPlan(n, settings.get(n.replace(" ", "_"), TrackSettings())) for n in names),
        MasterSettings(loudness_target=-16, normalize=True, sync_tracks=True),
    )


def _preset() -> model.MultitrackPreset:
    plan = MultitrackPlan(
        (
            TrackPlan("Host", TrackSettings(role="foreground", gain=3, offset_seconds=2.5)),
            TrackPlan("Guest", TrackSettings(role="foreground", denoise=True, denoise_amount=12)),
            TrackPlan("Music", TrackSettings(role="ducking", background_gain=-12)),
        ),
        MasterSettings(loudness_target=-16, normalize=True, sync_tracks=True),
    )
    return model.from_plan("Interview", plan, "flac")


# -- the body ---------------------------------------------------------------------------------


def test_the_saved_body_holds_names_and_settings_but_no_files_or_timing() -> None:
    body = model.to_body(_preset())
    assert body == {
        "preset_name": "Interview",
        "is_multitrack": True,
        "multi_input_files": [
            {
                "type": "multitrack",
                "id": "Host",
                "algorithms": {"backforeground": "foreground", "gain": 3},
            },
            {
                "type": "multitrack",
                "id": "Guest",
                "algorithms": {
                    "backforeground": "foreground",
                    "denoise": True,
                    "denoiseamount": 12,
                },
            },
            {
                "type": "multitrack",
                "id": "Music",
                "algorithms": {"backforeground": "ducking", "backgroundgain": -12},
            },
        ],
        "algorithms": {"normloudness": True, "loudnesstarget": -16},
        "output_files": [{"format": "flac"}],
    }
    text = repr(body)
    assert "offset" not in text and "sync_tracks" not in text
    assert "'input_file'" not in text and "'service'" not in text


def test_a_preset_that_cannot_be_sent_is_refused_with_why() -> None:
    bad = model.MultitrackPreset("", (("Only", TrackSettings()),))
    assert "Give the preset a name." in bad.problems()
    assert any("at least 2 tracks" in p for p in bad.problems())
    with pytest.raises(model.AuphonicPresetError):
        model.to_body(bad)


def test_a_duplicate_track_name_cannot_be_saved() -> None:
    dup = model.MultitrackPreset("P", (("A", TrackSettings()), ("A", TrackSettings())))
    assert any("another track already has this name" in p for p in dup.problems())


def test_a_body_round_trips_through_a_read() -> None:
    preset = _preset()
    again = model.from_detail("U1", {**model.to_body(preset)})
    assert again is not None
    assert again.tracks == preset.tracks  # timing was never saved, so nothing differs
    assert again.master == MasterSettings(loudness_target=-16, normalize=True)
    assert again.output_format == "flac"
    assert again.uuid == "U1"
    assert again.ignored == ()


def test_unknown_settings_are_set_aside_and_named_not_dropped_silently() -> None:
    data = {
        "preset_name": "Odd",
        "is_multitrack": True,
        "multi_input_files": [
            {
                "type": "multitrack",
                "id": "A",
                "algorithms": {"gain": 3, "newthing": 5, "pan": "X9"},
            },
            {"type": "multitrack", "id": "B"},
        ],
        "algorithms": {"loudnesstarget": -16, "futurefield": True},
    }
    read = model.from_detail("U", data)
    assert read is not None
    assert read.settings_for("A") == TrackSettings(gain=3)
    assert set(read.ignored) == {"newthing", "pan", "futurefield"}


def test_a_single_track_preset_is_not_a_multitrack_preset() -> None:
    assert model.from_detail("U", {"preset_name": "Solo", "algorithms": {"leveler": True}}) is None
    assert model.from_detail("U", "not a dict") is None
    assert model.from_detail("U", {"is_multitrack": True, "multi_input_files": 7}) is not None


# -- matching by name -------------------------------------------------------------------------


def test_tracks_match_by_name_only() -> None:
    match = model.match_tracks(_preset(), ["Host", "Guest", "Music"])
    assert match.complete
    assert match.matched == ("Host", "Guest", "Music")


def test_a_renamed_track_is_unmatched_and_the_old_name_is_unused() -> None:
    match = model.match_tracks(_preset(), ["Host", "Guest 2", "Music"])
    assert match.matched == ("Host", "Music")
    assert match.unmatched == ("Guest 2",)
    assert match.unused == ("Guest",)
    lines = model.match_words(_preset(), match)
    assert "Guest 2 has no saved settings in this preset, so it keeps what it has now." in lines
    assert any("a renamed track could be the reason" in line for line in lines)


def test_matching_is_exact_not_case_folded() -> None:
    assert model.match_tracks(_preset(), ["host", "Guest", "Music"]).unmatched == ("host",)


def test_a_reordered_set_still_matches_every_track() -> None:
    assert model.match_tracks(_preset(), ["Music", "Host", "Guest"]).complete


def test_one_saved_track_never_configures_two() -> None:
    match = model.match_tracks(_preset(), ["Host", "Host", "Guest"])
    assert match.matched == ("Host", "Guest")
    assert match.unmatched == ("Host",)


def test_the_preview_says_when_nothing_matches() -> None:
    lines = model.match_words(_preset(), model.match_tracks(_preset(), ["X", "Y"]))
    assert "None of the tracks match, so only the final mix settings would change." in lines


def test_the_preview_names_settings_it_will_not_change() -> None:
    odd = model.from_detail(
        "U",
        {"is_multitrack": True, "multi_input_files": [{"id": "A", "algorithms": {"zzz": 1}}]},
    )
    assert odd is not None
    lines = model.match_words(odd, model.match_tracks(odd, ["A"]))
    assert any("Quill does not show and will not change: zzz" in line for line in lines)


# -- applying and updating ----------------------------------------------------------------------


def test_applying_gives_matched_tracks_their_settings_and_leaves_the_rest() -> None:
    current = MultitrackPlan(
        (
            TrackPlan("Host", TrackSettings(offset_seconds=4.0, keep_offset=True)),
            TrackPlan("Guest 2", TrackSettings(gain=-3)),
            TrackPlan("Music"),
        ),
        MasterSettings(sync_tracks=True),
    )
    result = model.apply_preset(_preset(), current, [])
    host, guest2, music = (t.settings for t in result.tracks)
    assert host.role == "foreground" and host.gain == 3
    assert host.offset_seconds == 4.0 and host.keep_offset is True  # the recordings' own timing
    assert guest2 == TrackSettings(gain=-3)  # unmatched: exactly as it was
    assert music.role == "ducking" and music.background_gain == -12
    assert result.master.loudness_target == -16
    assert result.master.sync_tracks is True  # the plan's own choice survives
    assert result.problems() == []


def test_applying_to_no_plan_starts_from_one_default_track_per_name() -> None:
    result = model.apply_preset(_preset(), None, ["Host", "Guest", "Music"])
    assert result.ids == ["Host", "Guest", "Music"]
    assert result.tracks[0].settings.gain == 3


def test_updating_a_preset_keeps_its_tracks_and_changes_only_the_mix_and_output() -> None:
    preset = _preset()
    new_plan = MultitrackPlan(
        (TrackPlan("Other One", TrackSettings(gain=-6)), TrackPlan("Other Two")),
        MasterSettings(loudness_target=-19, normalize=True, sync_tracks=True),
    )
    updated = model.update_mix(preset, new_plan, "wav")
    assert updated.tracks == preset.tracks  # not one track name or setting moved
    assert updated.master == MasterSettings(loudness_target=-19, normalize=True)
    assert updated.output_format == "wav"
    assert updated.name == preset.name


# -- the client, against the fake ---------------------------------------------------------------


def test_create_read_and_update_a_preset_through_the_client(auphonic_fake: FakeAuphonic) -> None:
    preset = _preset()
    made = auphonic_presets.create_preset("tok", model.to_body(preset))
    assert made.name == "Interview" and made.uuid
    assert [p.name for p in auphonic.list_presets("tok")] == ["Interview"]
    detail = auphonic_presets.get_preset("tok", made.uuid)
    assert model.from_detail(made.uuid, detail) is not None
    plan = _plan("Host", "Guest", "Music")
    updated = model.update_mix(preset, plan, "wav")
    auphonic_presets.update_preset("tok", made.uuid, model.to_body(updated))
    after = model.from_detail(made.uuid, auphonic_presets.get_preset("tok", made.uuid))
    assert after is not None and after.output_format == "wav"
    assert after.tracks == preset.tracks
    assert auphonic_fake.deleted == []


def test_the_preset_algorithms_fold_a_multitrack_presets_first_track_under_the_mix() -> None:
    detail = {
        "multi_input_files": [{"id": "A", "algorithms": {"denoise": True}}],
        "algorithms": {"loudnesstarget": -16},
    }
    assert auphonic_presets.preset_algorithms(detail) == {"denoise": True, "loudnesstarget": -16}
    assert auphonic_presets.preset_algorithms({}) == {}


def test_a_preset_the_service_refuses_to_create_says_so(auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.fail("POST", r"/presets\.json", 400, "Preset name is taken.")
    with pytest.raises(auphonic.AuphonicError, match="Preset name is taken"):
        auphonic_presets.create_preset("tok", {"preset_name": "x"})


def test_single_body_lays_the_choices_over_the_preset_read() -> None:
    body = auphonic_presets.single_body(
        " Mine ",
        {"normloudness": True, "loudnesstarget": -19},
        "mp3",
        base={"leveler": True, "loudnesstarget": -16},
    )
    assert body == {
        "preset_name": "Mine",
        "algorithms": {"leveler": True, "loudnesstarget": -19, "normloudness": True},
        "output_files": [{"format": "mp3"}],
    }
    assert auphonic_presets.single_body("N", {}, "") == {"preset_name": "N"}


# -- no remote delete ----------------------------------------------------------------------------


def test_quill_has_no_way_to_delete_a_preset_or_a_production_remotely() -> None:
    for module in (auphonic_presets, model, auphonic):
        names = [n for n, _o in inspect.getmembers(module, inspect.isfunction)]
        assert not [n for n in names if "delete" in n.lower() or "remove_remote" in n.lower()]
    source = inspect.getsource(auphonic._request)
    assert "DELETE" not in source and "method=" not in source


def test_every_preset_request_is_a_get_or_a_post(auphonic_fake: FakeAuphonic) -> None:
    made = auphonic_presets.create_preset("tok", model.to_body(_preset()))
    auphonic_presets.get_preset("tok", made.uuid)
    auphonic_presets.update_preset("tok", made.uuid, model.to_body(_preset()))
    assert {r.method for r in auphonic_fake.requests} <= {"GET", "POST"}
    assert auphonic_fake.deleted == []
