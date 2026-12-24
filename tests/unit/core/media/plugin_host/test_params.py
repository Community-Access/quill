"""The accessible parameter editor's model, against a fake plugin (no pedalboard)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from quill.core.media.plugin_host.params import (
    ParameterEditorModel,
    ParameterInfo,
    ParameterKind,
    index_parameters,
)


class FakePlugin:
    """A ParameterSource that formats values the way a plugin would."""

    def __init__(self, params: list[ParameterInfo]) -> None:
        self.params = {p.key: p for p in params}
        self.sets: list[tuple[str, float]] = []

    def describe(self) -> list[ParameterInfo]:
        return list(self.params.values())

    def set_normalized(self, key: str, value: float) -> ParameterInfo:
        self.sets.append((key, value))
        p = self.params[key]
        if p.kind is ParameterKind.SWITCH:
            text = "On" if value >= 0.5 else "Off"
        elif p.kind is ParameterKind.CHOICE:
            text = p.choices[round(value * (p.steps - 1))]
        else:
            assert p.minimum is not None and p.maximum is not None
            text = f"{p.minimum + value * (p.maximum - p.minimum):.1f}"
        self.params[key] = replace(p, normalized=value, text=text)
        return self.params[key]


def _nova_like() -> list[ParameterInfo]:
    return [
        ParameterInfo("gain", "Band 1 Gain", 0.5, "0.0", label="dB", minimum=-18.0, maximum=18.0),
        ParameterInfo("active", "Band 1 Active", 1.0, "On", steps=2, boolean=True),
        ParameterInfo(
            "type", "Band 1 Type", 0.5, "Bell", steps=3, choices=("Low shelf", "Bell", "High shelf")
        ),
        ParameterInfo("mono", "Mono Behaviour", 0.0, "0", automatable=False),
        ParameterInfo("p7", "P007", 0.0, "0"),
        ParameterInfo("buffer_size_frames", "Buffer Size", 0.0, "512", label="frames"),
    ]


@pytest.fixture()
def model() -> ParameterEditorModel:
    return ParameterEditorModel("TDR Nova", FakePlugin(_nova_like()))


def test_kinds_follow_the_step_count() -> None:
    gain, active, kind, *_ = _nova_like()
    assert gain.kind is ParameterKind.CONTINUOUS
    assert active.kind is ParameterKind.SWITCH
    assert kind.kind is ParameterKind.CHOICE
    # JUCE reports "continuous" as a huge step count; the helper sends 0.
    assert ParameterInfo("x", "X", 0, "", steps=0).kind is ParameterKind.CONTINUOUS


def test_junk_and_host_parameters_are_hidden_until_asked(model: ParameterEditorModel) -> None:
    assert [p.key for p in model.parameters()] == ["gain", "active", "type"]
    model.show_hidden = True
    assert len(model.parameters()) == 6


def test_filter_narrows_by_every_word(model: ParameterEditorModel) -> None:
    assert [p.key for p in model.parameters("band gain")] == ["gain"]
    assert [p.key for p in model.parameters("TYPE")] == ["type"]
    assert model.parameters("reverb") == []


def test_value_words_are_the_plugins_own_with_its_unit(model: ParameterEditorModel) -> None:
    assert model.get("gain").value_words == "0.0 dB"
    assert model.get("type").value_words == "Bell"
    ratio = ParameterInfo("r", "Ratio", 0.5, "2.0", label=":1")
    assert ratio.value_words == "2.0:1"
    assert ParameterInfo("e", "Empty", 0.25, "").value_words == "25 percent"


def test_generated_help_names_the_range_and_value(model: ParameterEditorModel) -> None:
    assert model.get("gain").help_text == "Band 1 Gain: -18 dB to 18 dB, now 0.0 dB."
    assert model.get("active").help_text == "Band 1 Active: on or off, now On."
    assert model.get("type").help_text == "Band 1 Type: one of 3 choices, now Bell."
    assert "TDR Nova" in model.surface_help and "Escape" in model.surface_help


def test_continuous_steps_small_and_big_and_clamp(model: ParameterEditorModel) -> None:
    assert model.step("gain", +1).normalized == pytest.approx(0.51)
    assert model.step("gain", -1, big=True).normalized == pytest.approx(0.41)
    assert model.to_end("gain", high=True).text == "18.0"
    assert model.step("gain", +1).normalized == 1.0  # clamped, never past the end
    assert model.to_end("gain", high=False).text == "-18.0"


def test_switch_and_choice_steps(model: ParameterEditorModel) -> None:
    assert model.step("active", -1).text == "Off"
    assert model.step("active", +1).text == "On"
    assert model.step("type", +1).text == "High shelf"
    assert model.step("type", +1).text == "High shelf"  # stays at the last choice
    assert model.choose("type", 0).text == "Low shelf"


def test_escape_reverts_to_the_values_at_open(model: ParameterEditorModel) -> None:
    model.step("gain", +1, big=True)
    model.step("active", -1)
    assert model.changed
    model.revert()
    assert not model.changed
    assert model.get("gain").text == "0.0" and model.get("active").text == "On"


def test_accept_moves_the_escape_point(model: ParameterEditorModel) -> None:
    model.to_end("gain", high=True)
    model.accept()
    model.step("gain", -1, big=True)
    model.revert()
    assert model.get("gain").normalized == 1.0


def test_apply_values_reports_keys_the_plugin_lacks(model: ParameterEditorModel) -> None:
    skipped = model.apply_values({"gain": 0.25, "gone": 0.5})
    assert skipped == ["gone"]
    assert model.get("gain").text == "-9.0"


def test_from_wire_reads_the_helpers_rows_and_skips_bad_ones() -> None:
    rows = [
        {
            "key": "dry",
            "name": "Dry Level",
            "normalized": 0.8,
            "text": "80.000000",
            "label": "%",
            "min": 0.0,
            "max": 100.0,
            "steps": 0,
            "choices": [],
            "automatable": True,
            "boolean": False,
        },
        {"name": "no key"},
        {
            "key": "bypass",
            "name": "Bypass",
            "normalized": 2.0,
            "steps": 2,
            "boolean": True,
            "min": None,
        },
    ]
    params = index_parameters(rows)
    assert [p.key for p in params] == ["dry", "bypass"]
    assert params[0].value_words == "80%"  # zero padding tidied, symbol unit unspaced
    assert params[1].normalized == 1.0  # clamped
    assert params[1].minimum is None


@pytest.mark.parametrize(
    ("text", "label", "words"),
    [
        ("80.000000", "%", "80%"),
        ("0.5000", "", "0.5"),
        ("30.000002", "%", "30.000002%"),
        ("0.40", "", "0.40"),
        ("12.000000", "m", "12 m"),
        ("-6.0 dB", "dB", "-6.0 dB"),
    ],
)
def test_value_words_tidy_only_zero_padding(text: str, label: str, words: str) -> None:
    assert ParameterInfo("k", "K", 0.5, text, label=label).value_words == words


def test_range_words_space_word_units_only() -> None:
    room = ParameterInfo("d", "Dry Level", 0.8, "80.000000", label="%", minimum=0.0, maximum=100.0)
    assert room.help_text == "Dry Level: 0% to 100%, now 80%."
