"""The shortwave dial: mode grids, band plan, typed tunes and the spoken sentence."""

from decimal import Decimal as D

from quill.core.radio.hf_dial import (
    HF_BANDS,
    HF_MODES,
    bands_for,
    dial_for,
    format_khz,
    mode_profile,
    next_mode,
    parse_tune_text,
    start_frequency,
    step_band,
)
from quill.core.radio.receiver_dial import tuned_sentence
from quill.core.radio.receivers import ReceiverBand, ReceiverLiveState, parse_frequency

HF = ReceiverBand(D("0.01"), D("30"), ("AM",))


def test_broadcast_am_follows_the_regional_grid_and_snaps():
    dial = dial_for(D("7.2"), HF, "am", am_step_khz=9)
    up, _ = dial.moved(1)
    assert format_khz(up.frequency_mhz) == "7209 kHz"
    off_grid = dial_for(D("7.205"), HF, "am", am_step_khz=9)
    assert format_khz(off_grid.moved(1)[0].frequency_mhz) == "7209 kHz"  # never skips ahead
    ten = dial_for(D("7.2"), HF, "am", am_step_khz=10)
    assert format_khz(ten.moved(1)[0].frequency_mhz) == "7210 kHz"
    assert format_khz(ten.moved(1, big=True)[0].frequency_mhz) == "7300 kHz"


def test_sideband_and_cw_grids():
    assert format_khz(dial_for(D("14.2"), HF, "usb").moved(1)[0].frequency_mhz) == "14201 kHz"
    assert format_khz(dial_for(D("7.0"), HF, "cw").moved(1)[0].frequency_mhz) == "7000.1 kHz"
    assert format_khz(dial_for(D("7.0"), HF, "lsb").moved(1, big=True)[0].frequency_mhz) == (
        "7010 kHz"
    )


def test_the_dial_never_wraps_past_the_receivers_range():
    dial = dial_for(D("29.999"), HF, "usb")
    moved, at_edge = dial.moved(1)
    assert moved.frequency_mhz == D("30") and at_edge
    assert moved.moved(1)[0] == moved


def test_modes_are_named_with_passbands_and_cycle_both_ways():
    assert mode_profile("USB").low_hz == 300 and mode_profile("usb").high_hz == 2700
    assert mode_profile("LSB").high_hz == -300
    assert mode_profile("NFM") is mode_profile("nbfm")
    assert mode_profile("nope") is None
    keys = [profile.key for profile in HF_MODES]
    assert next_mode(keys[-1], 1) == keys[0] and next_mode(keys[0], -1) == keys[-1]
    assert next_mode("garbage", 1) == keys[1]


def test_the_band_plan_is_sorted_and_clipped_to_the_receiver():
    starts = [band.low_khz for band in HF_BANDS]
    assert starts == sorted(starts)
    narrow = bands_for(ReceiverBand(D("5"), D("10"), ("AM",)))
    assert narrow and all(D("5000") <= b.low_khz and b.high_khz <= D("10000") for b in narrow)
    assert bands_for(None) == HF_BANDS


def test_band_steps_land_on_starts_and_stop_at_the_ends():
    bands = bands_for(HF)
    up = step_band(D("7.2"), 1, bands)
    assert up is not None and up.low_khz > 7200
    inside = step_band(D("7.25"), -1, bands)
    assert inside is not None and inside.low_khz == D("7200")  # back to its own start first
    assert step_band(D("0.001"), -1, bands) is None
    assert step_band(D("29.9"), 1, bands) is None


def test_the_start_is_the_41_metre_band_when_covered():
    assert start_frequency(HF) == (D("7.2"), "am")
    assert start_frequency(ReceiverBand(D("14"), D("14.35"), ("AM",)))[0] == D("14")
    assert start_frequency(ReceiverBand(D("0.2"), D("0.3"), ("AM",)))[0] == D("0.2")


def test_bare_numbers_are_khz_on_a_shortwave_dial_and_units_win():
    assert parse_frequency("7200", default_khz=True) == D("7.2")
    assert parse_frequency("7200") == D("7200")
    assert parse_frequency("9.7 MHz", default_khz=True) == D("9.7")
    assert parse_frequency("7200 kHz", default_khz=True) == D("7.2")
    assert parse_tune_text("7100 lsb", khz_dial=True) == (D("7.1"), "lsb")
    assert parse_tune_text("14.2 MHz usb", khz_dial=True) == (D("14.2"), "usb")
    assert parse_tune_text("98.5", khz_dial=False) == (D("98.5"), None)
    assert parse_tune_text("banana", khz_dial=True) == (None, None)


def test_the_sentence_is_khz_mode_and_signal_with_its_unit():
    state = ReceiverLiveState(D("7.2"), "", D("-73.0"), None, "usb", "dBm")
    assert tuned_sentence(state) == "7200 kHz, USB, signal strength -73 dBm."
    assert tuned_sentence(state, receiver_name="Hill") == (
        "Listening to Hill. 7200 kHz, USB, signal strength -73 dBm."
    )
    fm = ReceiverLiveState(D("98.5"), "KQED", D("-62"))
    assert tuned_sentence(fm) == "98.5 MHz, KQED, signal strength -62."  # FM-DX unchanged
