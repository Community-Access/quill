"""#2200 PR 5: Save as Preset -- what would be written, and the consent text.

Run against the shared fake. Creating or updating a preset is the only account
write beyond a requested production, and it is never a delete.
"""

# ruff: noqa: F811 -- the shared fixture is imported, then named as a parameter

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.publish import auphonic_preset_model as model
from quill.core.publish import auphonic_preset_save as save
from quill.core.publish import auphonic_presets
from quill.core.publish.auphonic_fields import SET, FieldChoice, FieldPlan
from quill.core.publish.auphonic_plan import FIELDS, MULTITRACK, QUICK_CLEANUP, AuphonicChoices
from quill.core.publish.auphonic_tracks import (
    MasterSettings,
    MultitrackPlan,
    TrackPlan,
    TrackSettings,
)
from tests.unit.core.auphonic_fake import FakeAuphonic, auphonic_fake  # noqa: F401

FILES = [Path("host.wav"), Path("guest.wav")]


def _multi(**kwargs: object) -> AuphonicChoices:
    plan = MultitrackPlan(
        (TrackPlan("host", TrackSettings(gain=3)), TrackPlan("guest")),
        MasterSettings(loudness_target=-16, normalize=True, sync_tracks=True),
    )
    return AuphonicChoices(mode=MULTITRACK, title="Panel", tracks=plan, **kwargs)  # type: ignore[arg-type]


def test_a_new_single_track_preset_holds_only_what_was_chosen() -> None:
    choices = AuphonicChoices(
        processing=FIELDS,
        output_format="mp3",
        fields=FieldPlan().with_choice("loudness", FieldChoice(SET, -19)),
    )
    request = save.plan_save(choices, FILES[:1], name=" My loudness ")
    assert request.kind == save.CREATE and request.name == "My loudness"
    assert request.body == {
        "preset_name": "My loudness",
        "algorithms": {"normloudness": True, "loudnesstarget": -19},
        "output_files": [{"format": "mp3"}],
    }
    assert "loudnesstarget: -19" in request.holds


def test_programme_info_and_art_are_never_saved_in_a_preset() -> None:
    choices = AuphonicChoices(
        processing=QUICK_CLEANUP,
        artist="Somebody",
        album="Album",
        cover="cover.png",
        chapters=((0.0, "One"),),
    )
    text = repr(save.plan_save(choices, FILES[:1], name="Clean").body)
    assert "Somebody" not in text and "cover" not in text and "chapters" not in text


def test_updating_a_single_track_preset_keeps_its_other_settings() -> None:
    choices = AuphonicChoices(
        processing=FIELDS, fields=FieldPlan().with_choice("loudness", FieldChoice(SET, -19))
    )
    detail = {"preset_name": "Old", "algorithms": {"leveler": True, "loudnesstarget": -16}}
    request = save.plan_save(choices, FILES[:1], name="ignored", update_uuid="U1", detail=detail)
    assert request.kind == save.UPDATE and request.uuid == "U1"
    assert request.body["algorithms"] == {
        "leveler": True,
        "loudnesstarget": -19,
        "normloudness": True,
    }


def test_nothing_chosen_is_nothing_to_save() -> None:
    with pytest.raises(save.AuphonicPresetSaveError, match="nothing to save"):
        save.plan_save(AuphonicChoices(), FILES[:1], name="Empty")


def test_a_nameless_preset_is_refused() -> None:
    with pytest.raises(save.AuphonicPresetSaveError, match="Give the preset a name"):
        save.plan_save(_multi(), FILES, name="  ")


def test_a_new_multitrack_preset_saves_names_and_settings_without_timing() -> None:
    request = save.plan_save(_multi(output_format="flac"), FILES, name="Panel")
    body = request.body
    assert body["is_multitrack"] is True
    assert [e["id"] for e in body["multi_input_files"]] == ["host", "guest"]  # type: ignore[union-attr]
    assert "sync_tracks" not in repr(body)


def test_a_multitrack_production_with_no_editor_work_saves_its_file_names() -> None:
    plain = AuphonicChoices(mode=MULTITRACK, title="Panel")
    request = save.plan_save(plain, FILES, name="Plain")
    assert [e["id"] for e in request.body["multi_input_files"]] == ["host", "guest"]  # type: ignore[union-attr]


def test_updating_a_multitrack_preset_keeps_its_tracks() -> None:
    saved = model.from_plan(
        "Old",
        MultitrackPlan((
            TrackPlan("A", TrackSettings(gain=-3)),
            TrackPlan("B", TrackSettings(role="background")),
        )),
        "mp3",
        "U9",
    )
    detail = model.to_body(saved)
    request = save.plan_save(
        _multi(output_format="wav"), FILES, name="x", update_uuid="U9", detail=detail
    )
    assert request.name == "Old"  # an update never renames
    entries = request.body["multi_input_files"]
    assert [e["id"] for e in entries] == ["A", "B"]  # type: ignore[union-attr]
    assert entries[0]["algorithms"] == {"gain": -3}  # type: ignore[index]
    assert request.body["algorithms"] == {"normloudness": True, "loudnesstarget": -16}
    assert request.body["output_files"] == [{"format": "wav"}]
    assert request.holds[0].startswith("Only the final mix and the output format change.")


def test_a_single_track_preset_cannot_be_updated_from_a_multitrack_production() -> None:
    detail = {"preset_name": "Solo", "algorithms": {"leveler": True}}
    with pytest.raises(save.AuphonicPresetSaveError, match="not a multitrack preset"):
        save.plan_save(_multi(), FILES, name="x", update_uuid="U1", detail=detail)


def test_a_plan_with_a_problem_is_a_sentence_not_a_bad_request() -> None:
    bad = MultitrackPlan((TrackPlan("only"),))
    with pytest.raises(save.AuphonicPresetSaveError, match="at least 2 tracks"):
        save.plan_save(AuphonicChoices(mode=MULTITRACK, title="P", tracks=bad), FILES, name="n")


def test_the_consent_says_what_is_stored_and_what_is_not() -> None:
    request = save.plan_save(_multi(), FILES, name="Panel")
    text = save.consent_text(request, account="fake-user", multitrack=True)
    assert "writes to your Auphonic account (fake-user)" in text
    assert "create a new preset called 'Panel'" in text
    assert "No audio, tags, cover art or chapter marks" in text
    assert "start offset and the Sync Tracks choice are not saved" in text
    assert "uses no credit" in text
    assert "never deletes a preset or a production" in text
    assert "Nothing is saved until you choose Save to Account." in text


def test_the_consent_for_an_update_says_it_replaces_the_settings() -> None:
    choices = AuphonicChoices(processing=QUICK_CLEANUP)
    request = save.plan_save(choices, FILES[:1], name="Old", update_uuid="U1", detail={})
    text = save.consent_text(request)
    assert "update your preset 'Old', replacing the settings it holds now" in text


def test_a_save_round_trips_through_the_fake_account(auphonic_fake: FakeAuphonic) -> None:
    request = save.plan_save(_multi(output_format="flac"), FILES, name="Panel")
    made = auphonic_presets.create_preset("tok", request.body)
    detail = auphonic_presets.get_preset("tok", made.uuid)
    assert detail["preset_name"] == "Panel"
    again = save.plan_save(
        _multi(output_format="wav"), FILES, name="Panel", update_uuid=made.uuid, detail=detail
    )
    auphonic_presets.update_preset("tok", made.uuid, again.body)
    final = model.from_detail(made.uuid, auphonic_presets.get_preset("tok", made.uuid))
    assert final is not None and final.output_format == "wav"
    assert final.names == ["host", "guest"]
    assert auphonic_fake.deleted == []
