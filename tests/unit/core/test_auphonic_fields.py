"""#2200 PR 5: the per-field "use the preset / set it myself / turn it off" model.

Golden values: the exact algorithm entries each choice becomes, the words each
choice reads as, and the way the choice reaches a production body. Pure; no
network and no account. Every field name checked here is listed in
``FIELD_NAMES_STATUS`` in the module, which also records what is UNVERIFIED.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.publish import auphonic_fields as fields
from quill.core.publish.auphonic_fields import (
    OFF,
    SET,
    USE_PRESET,
    FieldChoice,
    FieldPlan,
)
from quill.core.publish.auphonic_plan import (
    FIELDS,
    MULTITRACK,
    AuphonicChoices,
    describe_processing,
    problem,
    production_body,
)
from quill.core.publish.auphonic_tracks import MultitrackPlan, TrackPlan


def _plan(**choices: FieldChoice) -> FieldPlan:
    plan = FieldPlan()
    for key, choice in choices.items():
        plan = plan.with_choice(key, choice)
    return plan


def test_a_new_plan_takes_over_nothing() -> None:
    plan = FieldPlan()
    assert plan.is_default
    assert plan.algorithms(multitrack=False) == ({}, {})
    assert plan.summary() == "the preset's own processing, unchanged"
    assert all(plan.choice(item.key).source == USE_PRESET for item in fields.FIELDS)


def test_choosing_the_presets_value_again_removes_the_field() -> None:
    plan = _plan(loudness=FieldChoice(SET, -19))
    assert not plan.is_default
    assert plan.with_choice("loudness", FieldChoice()).is_default


def test_a_mistyped_field_name_is_a_bug_not_a_silent_no_op() -> None:
    with pytest.raises(KeyError):
        FieldPlan().with_choice("loudnes", FieldChoice(SET, -19))


def test_one_field_replaces_only_that_field() -> None:
    plan = _plan(loudness=FieldChoice(SET, -19))
    # Golden: only the loudness entries; leveler, filtering, noise... stay the preset's.
    assert plan.algorithms(multitrack=False) == (
        {"normloudness": True, "loudnesstarget": -19},
        {},
    )


@pytest.mark.parametrize(
    ("key", "choice", "expected"),
    [
        ("leveler", FieldChoice(SET, True), {"leveler": True}),
        ("leveler", FieldChoice(OFF), {"leveler": False}),
        ("loudness", FieldChoice(SET, -16), {"normloudness": True, "loudnesstarget": -16}),
        ("loudness", FieldChoice(OFF), {"normloudness": False}),
        ("max_peak", FieldChoice(SET, -2.0), {"maxpeak": -2.0}),
        ("filtering", FieldChoice(SET, True), {"filtering": True}),
        ("filtering", FieldChoice(OFF), {"filtering": False}),
        ("noise", FieldChoice(SET, 12), {"denoise": True, "denoiseamount": 12}),
        ("noise", FieldChoice(OFF), {"denoise": False}),
        ("noise_method", FieldChoice(SET, "dynamic"), {"denoisemethod": "dynamic"}),
        ("reverb", FieldChoice(SET, 12), {"deverbamount": 12}),
        ("reverb", FieldChoice(OFF), {"deverbamount": -1}),
        ("breath", FieldChoice(SET, 6), {"debreathamount": 6}),
        ("breath", FieldChoice(OFF), {"debreathamount": -1}),
    ],
)
def test_golden_entries_for_every_choice(key: str, choice: FieldChoice, expected: dict) -> None:
    single, per_track = _plan(**{key: choice}).algorithms(multitrack=False)
    assert single == expected
    assert per_track == {}


def test_a_multitrack_production_splits_mix_fields_from_track_fields() -> None:
    plan = _plan(
        loudness=FieldChoice(SET, -16),
        max_peak=FieldChoice(SET, -1.0),
        noise=FieldChoice(SET, 6),
        filtering=FieldChoice(OFF),
    )
    master, track = plan.algorithms(multitrack=True)
    assert master == {"normloudness": True, "loudnesstarget": -16, "maxpeak": -1.0}
    assert track == {"denoise": True, "denoiseamount": 6, "filtering": False}


def test_a_field_with_no_off_refuses_off() -> None:
    plan = _plan(max_peak=FieldChoice(OFF))
    assert plan.problems() == ["Peak limit has no off; choose a value or use the preset's."]
    with pytest.raises(fields.AuphonicFieldsError):
        plan.algorithms(multitrack=False)


def test_a_value_outside_the_list_is_refused_not_guessed() -> None:
    plan = _plan(loudness=FieldChoice(SET, -17))
    assert plan.problems() == ["Loudness target: choose a value from the list."]


def test_a_noise_method_with_noise_turned_off_is_a_contradiction() -> None:
    plan = _plan(noise=FieldChoice(OFF), noise_method=FieldChoice(SET, "static"))
    assert "A noise reduction method needs noise reduction on, not off." in plan.problems()


def test_breath_needs_a_method_that_supports_it() -> None:
    plan = _plan(breath=FieldChoice(SET, 6), noise_method=FieldChoice(SET, "static"))
    assert any("Breath reduction works with a noise method" in p for p in plan.problems())
    fine = _plan(breath=FieldChoice(SET, 6), noise_method=FieldChoice(SET, "dynamic"))
    assert fine.problems() == []


def test_the_words_say_whose_value_each_field_is_and_what_it_replaces() -> None:
    plan = _plan(loudness=FieldChoice(SET, -19), filtering=FieldChoice(OFF))
    lines = plan.describe({
        "normloudness": True,
        "loudnesstarget": -16,
        "filtering": True,
        "leveler": True,
    })
    assert lines == [
        "Even out the levels: the preset's own setting (on).",
        "Loudness target: Mono podcast, -19 LUFS, set by you, replacing the preset's -16 LUFS.",
        "Peak limit: the preset's own setting (the preset does not say).",
        "Voice filtering: off, set by you, replacing the preset's on.",
        "Noise reduction strength: the preset's own setting (the preset does not say).",
        "Noise reduction method: the preset's own setting (the preset does not say).",
        "Reverb reduction: the preset's own setting (the preset does not say).",
        "Breath reduction: the preset's own setting (the preset does not say).",
        "Leveler strength: the preset's own setting (the preset does not say).",
        "Loudness measurement: the preset's own setting (the preset does not say).",
        "Hum reduction: the preset's own setting (the preset does not say).",
        "Compression method: the preset's own setting (the preset does not say).",
        "Voice filtering method: the preset's own setting (the preset does not say).",
    ]


def test_without_a_read_preset_the_words_do_not_guess_its_value() -> None:
    lines = FieldPlan().describe(None)
    assert lines[0] == "Even out the levels: the preset's own setting, not read yet."
    assert all("not read yet" in line for line in lines)


def test_the_summary_names_the_fields_taken_over() -> None:
    plan = _plan(loudness=FieldChoice(SET, -16), noise=FieldChoice(OFF), leveler=FieldChoice(OFF))
    assert plan.summary() == (
        "the preset's own processing, except even out the levels, loudness target and "
        "noise reduction strength, which you set yourself"
    )


# -- reaching a production --------------------------------------------------------------------


def test_the_body_carries_only_the_chosen_fields_for_one_file() -> None:
    choices = AuphonicChoices(
        processing=FIELDS, preset_uuid="PRE", fields=_plan(loudness=FieldChoice(SET, -19))
    )
    body = production_body(choices, title="Show")
    assert body["preset"] == "PRE"
    assert body["algorithms"] == {"normloudness": True, "loudnesstarget": -19}


def test_a_plan_that_chooses_nothing_sends_no_algorithms_at_all() -> None:
    body = production_body(AuphonicChoices(processing=FIELDS, preset_uuid="PRE"), title="Show")
    assert "algorithms" not in body


def test_a_multitrack_body_puts_mix_fields_on_the_mix_and_track_fields_on_each_track() -> None:
    choices = AuphonicChoices(
        mode=MULTITRACK,
        title="Panel",
        processing=FIELDS,
        fields=_plan(loudness=FieldChoice(SET, -16), noise=FieldChoice(SET, 12)),
    )
    body = production_body(choices, title="Panel", tracks=["A", "B"])
    assert body["algorithms"] == {"normloudness": True, "loudnesstarget": -16}
    assert body["multi_input_files"] == [
        {"type": "multitrack", "id": "A", "algorithms": {"denoise": True, "denoiseamount": 12}},
        {"type": "multitrack", "id": "B", "algorithms": {"denoise": True, "denoiseamount": 12}},
    ]


def test_fields_cannot_be_combined_with_per_track_settings() -> None:
    from quill.core.publish.auphonic_tracks import TrackSettings

    plan = MultitrackPlan(
        (TrackPlan("A", TrackSettings(gain=3)), TrackPlan("B")),
    )
    choices = AuphonicChoices(
        mode=MULTITRACK,
        title="Panel",
        processing=FIELDS,
        tracks=plan,
        fields=_plan(loudness=FieldChoice(SET, -16)),
    )
    assert "cannot be combined" in problem(choices, [Path("a.wav"), Path("b.wav")])


def test_the_confirmation_says_which_fields_are_yours() -> None:
    choices = AuphonicChoices(processing=FIELDS, fields=_plan(loudness=FieldChoice(SET, -16)))
    assert describe_processing(choices).startswith(
        "Processing: the preset's own processing, except loudness target, which you set yourself."
    )


def test_a_bad_plan_is_a_problem_before_sending() -> None:
    choices = AuphonicChoices(processing=FIELDS, fields=_plan(loudness=FieldChoice(SET, -17)))
    assert problem(choices, [Path("a.wav")]) == "Loudness target: choose a value from the list."


def test_every_field_name_sent_is_listed_with_how_it_was_checked() -> None:
    sent = set()
    for item in fields.FIELDS:
        sent.update(item.payload(item.values[0][0]))
        sent.update(item.off or {})
    assert sent <= set(fields.FIELD_NAMES_STATUS)


def test_hum_leveler_strength_and_loudness_method_send_their_own_fields() -> None:
    plan = _plan(
        hum=FieldChoice(SET, 50),
        leveler_strength=FieldChoice(SET, 80),
        loudness_method=FieldChoice(SET, "dialog"),
    )
    production, per_track = plan.algorithms(multitrack=False)
    assert production == {"dehum": 50, "levelerstrength": 80, "loudnessmethod": "dialog"}
    assert per_track == {}
    master, track = plan.algorithms(multitrack=True)
    assert master == {"loudnessmethod": "dialog"}
    assert track == {"dehum": 50, "levelerstrength": 80}
    assert "loudnesstype" not in {**master, **track}


def test_the_new_fields_read_the_presets_value_in_words() -> None:
    preset = {"dehum": 60, "levelerstrength": 40, "loudnessmethod": "rms"}
    lines = _plan(hum=FieldChoice(SET, 0)).describe(preset)
    assert "Hum reduction: Automatic, set by you, replacing the preset's 60 hertz." in lines
    assert "Leveler strength: the preset's own setting (40 percent)." in lines
    assert "Loudness measurement: the preset's own setting (rms)." in lines


def test_leveler_strength_with_the_leveler_off_is_refused() -> None:
    plan = _plan(leveler=FieldChoice(OFF), leveler_strength=FieldChoice(SET, 50))
    assert plan.problems() == ["Leveler strength needs the leveler on, not off."]


def test_hum_has_no_off_to_send() -> None:
    assert _plan(hum=FieldChoice(OFF)).problems() == [
        "Hum reduction has no off; choose a value or use the preset's."
    ]
