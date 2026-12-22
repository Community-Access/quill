"""#2200 rows 27, 32, 35, 36: compression, voice filtering method, formats and bitrate.

Pure: the tables, what one ``output_files`` entry looks like, and the two new
fields a person can take over from the preset. No network, no wx, no files.
Every name these tests pin is UNVERIFIED against a live Auphonic production
(``OUTPUT_FIELD_STATUS``, ``FIELD_NAMES_STATUS``); what they prove is that an
unverified name is in a request only when the person chose it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.publish import auphonic, auphonic_fields, auphonic_options, auphonic_plan
from quill.core.publish import auphonic_outputs as outputs
from quill.core.publish.auphonic_audition import audition_choices
from quill.core.publish.auphonic_fields import (
    OFF,
    SET,
    STUDIO_VOICE,
    USE_PRESET,
    FieldChoice,
    FieldPlan,
)
from quill.core.publish.auphonic_plan import AuphonicChoices, production_body

# -- formats --------------------------------------------------------------------------


def test_the_seven_formats_keep_the_five_that_were_already_sent() -> None:
    assert list(outputs.OUTPUT_CHOICES) == [
        "mp3",
        "aac",
        "aac-mp4",
        "opus",
        "flac",
        "wav",
        "wav-24bit",
    ]
    for key in auphonic.OUTPUT_FORMATS:  # sent exactly as before: the format alone
        assert outputs.entry(key) == {"format": key}
    assert auphonic_options.OUTPUT_FORMATS is outputs.OUTPUT_CHOICES


@pytest.mark.parametrize(
    ("key", "sent"),
    [
        ("mp3", {"format": "mp3"}),
        ("aac", {"format": "aac"}),
        ("aac-mp4", {"format": "aac", "ending": "mp4"}),
        ("opus", {"format": "opus"}),
        ("flac", {"format": "flac"}),
        ("wav", {"format": "wav"}),
        ("wav-24bit", {"format": "wav-24bit"}),
    ],
)
def test_each_format_becomes_its_own_output_file_entry(key: str, sent: dict[str, str]) -> None:
    body = production_body(AuphonicChoices(output_format=key), title="T")
    assert body["output_files"] == [sent]
    assert auphonic_plan.problem(AuphonicChoices(output_format=key), [Path(__file__)]) == ""


def test_no_format_sends_no_output_files_so_the_preset_decides() -> None:
    assert "output_files" not in production_body(AuphonicChoices(), title="T")


def test_the_words_say_bit_depth_and_container() -> None:
    labels = outputs.OUTPUT_CHOICES
    assert labels["wav"] == "WAV, 16-bit" and labels["wav-24bit"] == "WAV, 24-bit"
    assert labels["aac"] == "AAC, in an M4A file"
    assert (
        labels["aac-mp4"].startswith("AAC, in an MP4 file") and "not a video" in labels["aac-mp4"]
    )


def test_aac_in_both_files_can_be_the_first_and_second_format() -> None:
    choices = AuphonicChoices(output_format="aac", second_format="aac-mp4")
    assert production_body(choices, title="T")["output_files"] == [
        {"format": "aac"},
        {"format": "aac", "ending": "mp4"},
    ]


# -- bitrate --------------------------------------------------------------------------


def test_the_format_default_is_first_and_sends_no_bitrate() -> None:
    for fmt in ("mp3", "aac", "aac-mp4", "opus"):
        rows = outputs.bitrate_rows(fmt)
        assert rows[0] == ("", "Use the format's default")
        assert all(words == f"{rate} kbps" for rate, words in rows[1:])
        body = production_body(AuphonicChoices(output_format=fmt, bitrate=""), title="T")
        assert all("bitrate" not in entry for entry in body["output_files"])


def test_wav_flac_and_the_presets_outputs_have_no_bitrate_to_choose() -> None:
    for fmt in ("", "wav", "wav-24bit", "flac", "video"):
        assert outputs.bitrate_rows(fmt) == ()


def test_a_chosen_bitrate_is_sent_as_text_with_the_first_format_only() -> None:
    choices = AuphonicChoices(output_format="mp3", bitrate="96", second_format="opus")
    assert production_body(choices, title="T")["output_files"] == [
        {"format": "mp3", "bitrate": "96"},
        {"format": "opus"},
    ]
    in_mp4 = AuphonicChoices(output_format="aac-mp4", bitrate="128")
    assert production_body(in_mp4, title="T")["output_files"] == [
        {"format": "aac", "ending": "mp4", "bitrate": "128"}
    ]


def test_a_bitrate_the_format_does_not_offer_is_refused_in_words() -> None:
    here = [Path(__file__)]
    wav = auphonic_plan.problem(AuphonicChoices(output_format="wav", bitrate="128"), here)
    assert (
        wav == "WAV, 16-bit has no bitrate to choose. Set Output bitrate to the format's default."
    )
    odd = auphonic_plan.problem(AuphonicChoices(output_format="opus", bitrate="320"), here)
    assert odd == "Choose a bitrate for Opus from the list."
    none = auphonic_plan.problem(AuphonicChoices(bitrate="128"), here)
    assert none.startswith("A bitrate needs an output format chosen")
    assert outputs.entry("opus", "320") == {"format": "opus"}  # never sent even if asked


def test_a_remembered_bitrate_survives_only_for_a_format_that_offers_it() -> None:
    assert outputs.kept_bitrate("mp3", "128") == "128"
    assert outputs.kept_bitrate("opus", "320") == ""
    assert outputs.kept_bitrate("wav", "128") == ""
    assert outputs.kept_bitrate("", "128") == ""


def test_the_confirmation_names_the_format_and_the_bitrate() -> None:
    said = auphonic_plan.describe_processing(AuphonicChoices(output_format="mp3", bitrate="96"))
    assert "saved as MP3 at 96 kbps instead of the preset's outputs" in said
    plain = auphonic_plan.describe_processing(AuphonicChoices(output_format="wav-24bit"))
    assert "saved as WAV, 24-bit instead of the preset's outputs" in plain
    assert "kbps" not in plain
    preset = auphonic_plan.describe_processing(AuphonicChoices())
    assert "saved in the formats the preset chooses" in preset


def test_an_audition_drops_the_bitrate_with_the_format() -> None:
    full = AuphonicChoices(output_format="mp3", bitrate="128")
    heard = audition_choices(full, [Path("a.sample.wav")], [Path("a.wav")])
    assert (heard.output_format, heard.bitrate) == ("wav", "")
    assert auphonic_plan.problem(heard, [Path(__file__)]) == ""


def test_every_new_output_name_is_marked_unverified() -> None:
    status = outputs.OUTPUT_FIELD_STATUS
    for name in (
        "output_files[format=wav-24bit]",
        "output_files[format=aac, ending=mp4]",
        "output_files[bitrate]",
        "output_files[format=wav] is 16-bit",
    ):
        assert status[name].startswith("UNVERIFIED")


# -- the two fields --------------------------------------------------------------------


def _plan(**chosen: FieldChoice) -> FieldPlan:
    plan = FieldPlan()
    for key, choice in chosen.items():
        plan = plan.with_choice(key, choice)
    return plan


def test_compression_offers_auto_soft_medium_hard_and_off_is_its_own_choice() -> None:
    item = auphonic_fields.definition("compressor")
    assert [value for value, _words in item.values] == ["auto", "soft", "medium", "hard"]
    assert item.off == {"compressor": "off"}
    assert item.label == "Compression method"


def test_voice_filtering_method_offers_the_four_methods_and_no_off() -> None:
    item = auphonic_fields.definition("filter_method")
    assert [value for value, _words in item.values] == [
        "hipfilter",
        "autoeq",
        "bwe",
        STUDIO_VOICE,
    ]
    assert item.off is None
    refused = _plan(filter_method=FieldChoice(OFF)).problems()
    assert refused == ["Voice filtering method has no off; choose a value or use the preset's."]


@pytest.mark.parametrize("key", ["compressor", "filter_method"])
def test_a_field_left_to_the_preset_sends_nothing(key: str) -> None:
    plan = _plan(**{key: FieldChoice(USE_PRESET)})
    assert plan.is_default
    assert plan.algorithms(multitrack=False) == ({}, {})
    assert "algorithms" not in production_body(AuphonicChoices(), title="T")


@pytest.mark.parametrize("value", ["auto", "soft", "medium", "hard"])
def test_a_compression_method_set_is_the_only_thing_sent(value: str) -> None:
    plan = _plan(compressor=FieldChoice(SET, value))
    assert plan.algorithms(multitrack=False) == ({"compressor": value}, {})
    # A multitrack production puts it on every track, where Track Settings puts it.
    assert plan.algorithms(multitrack=True) == ({}, {"compressor": value})


def test_compression_turned_off_sends_off_and_leaves_the_leveler_alone() -> None:
    plan = _plan(compressor=FieldChoice(OFF))
    assert plan.algorithms(multitrack=False) == ({"compressor": "off"}, {})


@pytest.mark.parametrize("value", ["hipfilter", "autoeq", "bwe", STUDIO_VOICE])
def test_a_voice_filtering_method_set_is_the_only_thing_sent(value: str) -> None:
    plan = _plan(filter_method=FieldChoice(SET, value))
    assert plan.algorithms(multitrack=False) == ({"filtermethod": value}, {})
    assert plan.algorithms(multitrack=True) == ({}, {"filtermethod": value})
    assert plan.studio_voice is (value == STUDIO_VOICE)


def test_a_method_cannot_be_set_while_its_switch_is_off() -> None:
    squeeze = _plan(leveler=FieldChoice(OFF), compressor=FieldChoice(SET, "hard"))
    assert squeeze.problems() == ["A compression method needs the leveler on, not off."]
    tone = _plan(filtering=FieldChoice(OFF), filter_method=FieldChoice(SET, "autoeq"))
    assert tone.problems() == ["A voice filtering method needs voice filtering on, not off."]
    # Compression off with the leveler off is consistent, so it is allowed.
    assert _plan(leveler=FieldChoice(OFF), compressor=FieldChoice(OFF)).problems() == []


def test_the_words_say_what_the_preset_had_for_both_fields() -> None:
    plan = _plan(compressor=FieldChoice(SET, "hard"), filter_method=FieldChoice(SET, STUDIO_VOICE))
    lines = plan.describe({"compressor": "soft", "filtermethod": "bwe"})
    assert lines[-2] == "Compression method: Hard, set by you, replacing the preset's soft."
    assert lines[-1] == (
        "Voice filtering method: Studio Voice, set by you, replacing the preset's "
        "voice autoeq with bandwidth extension."
    )
    assert plan.summary().endswith("(voice filtering by Studio Voice, a beta feature)")
    off = _plan(compressor=FieldChoice(OFF)).describe({"compressor": "auto"})
    assert off[-2] == "Compression method: off, set by you, replacing the preset's auto."


def test_the_two_names_say_they_are_unverified_on_a_single_production() -> None:
    status = auphonic_fields.FIELD_NAMES_STATUS
    assert "UNVERIFIED on a single production" in status["compressor"]
    assert "UNVERIFIED on a single production" in status["filtermethod"]
    assert status["what Studio Voice costs"].startswith("UNVERIFIED")


def test_the_studio_voice_words_name_credit_beta_and_that_no_price_is_known() -> None:
    words = auphonic_fields.STUDIO_VOICE_CONSENT
    assert "beta" in words and "credit" in words
    assert "could not confirm what Auphonic charges" in words
    assert "Nothing is sent now" in words
    assert not any(ch.isdigit() for ch in words)  # no price is invented
