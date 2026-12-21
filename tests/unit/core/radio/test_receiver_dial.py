"""The dial of a remote receiver: steps, band edges, access policy, consent."""

from decimal import Decimal as D

from quill.core.radio.receiver_dial import (
    FM_BAND,
    FrequencyDial,
    band_from_static_data,
    forget_consent,
    format_frequency,
    is_consent_remembered,
    listen_policy,
    remember_consent,
    tuned_sentence,
)
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverLiveState,
    ReceiverType,
    RemoteReceiver,
)


def _receiver(access: ReceiverAccess, *, offline: bool = False) -> RemoteReceiver:
    return RemoteReceiver(
        identity="https://r.example",
        name="R",
        location="",
        country="",
        receiver_type=ReceiverType.FM_DX,
        address="https://r.example",
        website="https://r.example",
        source="t",
        access=access,
        offline=offline,
    )


def test_steps_follow_the_band_grid_in_both_directions():
    dial = FrequencyDial(D("98.5"))
    assert dial.moved(1)[0].frequency_mhz == D("98.6")
    assert dial.moved(-1)[0].frequency_mhz == D("98.4")
    assert dial.moved(1, big=True)[0].frequency_mhz == D("99")
    assert dial.moved(-1, big=True)[0].frequency_mhz == D("98")


def test_an_off_grid_frequency_snaps_in_the_direction_of_travel():
    dial = FrequencyDial(D("98.55"))
    assert dial.moved(1)[0].frequency_mhz == D("98.6")
    assert dial.moved(-1)[0].frequency_mhz == D("98.5")


def test_the_dial_stops_at_the_edges_and_never_wraps():
    top = FrequencyDial(FM_BAND.maximum_mhz)
    moved, at_edge = top.moved(1)
    assert moved == top and at_edge
    bottom = FrequencyDial(FM_BAND.minimum_mhz)
    assert bottom.moved(-1)[0] == bottom
    assert FrequencyDial(D("98.5")).edge(high=True).frequency_mhz == FM_BAND.maximum_mhz
    assert FrequencyDial(D("98.5")).edge(high=False).frequency_mhz == FM_BAND.minimum_mhz


def test_a_big_step_past_the_edge_lands_on_the_edge():
    near = FrequencyDial(D("107.5"))
    assert near.moved(1, big=True)[0].frequency_mhz == D("108")
    assert FrequencyDial(D("108.0")).moved(1, big=True)[1] is True


def test_refusal_names_the_band():
    reason = FrequencyDial(D("98.5")).refusal(D("200"))
    assert "outside this receiver's band" in reason
    assert "87.5 MHz" in reason and "108.0 MHz" in reason
    assert FrequencyDial(D("98.5")).refusal(D("101.1")) == ""


def test_band_limits_come_from_the_servers_own_data_when_stated():
    band = band_from_static_data({
        "tuningLimit": True,
        "tuningLowerLimit": "64",
        "tuningUpperLimit": "108",
    })
    assert band is not None and band.minimum_mhz == D("64") and band.maximum_mhz == D("108")


def test_nonsense_band_data_is_ignored():
    for payload in (
        None,
        [],
        {},
        {"tuningLimit": False, "tuningLowerLimit": 64, "tuningUpperLimit": 108},
        {"tuningLimit": True, "tuningLowerLimit": 108, "tuningUpperLimit": 64},
        {"tuningLimit": True, "tuningLowerLimit": "x", "tuningUpperLimit": 108},
        {"tuningLimit": True, "tuningLowerLimit": 0, "tuningUpperLimit": 9999},
        {"tuningLimit": True},
    ):
        assert band_from_static_data(payload) is None


def test_access_decides_play_and_tune():
    assert listen_policy(_receiver(ReceiverAccess.ALLOWED))[:2] == (True, True)
    listen_only = listen_policy(_receiver(ReceiverAccess.LISTEN_ONLY))
    assert listen_only[:2] == (True, False) and "listening" in listen_only[2]
    unknown = listen_policy(_receiver(ReceiverAccess.UNKNOWN))
    assert unknown[:2] == (True, False)
    assert listen_policy(_receiver(ReceiverAccess.DENIED))[:2] == (False, False)
    assert listen_policy(_receiver(ReceiverAccess.ALLOWED, offline=True))[:2] == (False, False)


def test_spoken_tune_is_frequency_then_station_then_signal():
    state = ReceiverLiveState(D("98.50"), "KQED", D("-62"))
    assert tuned_sentence(state) == "98.5 MHz, KQED, signal strength -62."
    assert tuned_sentence(ReceiverLiveState(D("101.1"))) == "101.1 MHz."
    first = tuned_sentence(state, receiver_name="Hill")
    assert first.startswith("Listening to Hill. 98.5 MHz")
    assert "did not report" in tuned_sentence(ReceiverLiveState(None))


def test_format_frequency_never_uses_an_exponent():
    assert format_frequency(D("1E+2")) == "100.0 MHz"
    assert format_frequency(D("9.580")) == "9.58 MHz"


def test_consent_is_remembered_only_for_the_receiver_asked_about(tmp_path):
    assert not is_consent_remembered(tmp_path, "https://a.example")
    assert remember_consent(tmp_path, "https://a.example")
    assert is_consent_remembered(tmp_path, "https://a.example")
    assert not is_consent_remembered(tmp_path, "https://b.example")
    assert forget_consent(tmp_path, "https://a.example")
    assert not is_consent_remembered(tmp_path, "https://a.example")
    assert not remember_consent(tmp_path, "")


def test_a_corrupt_consent_file_means_no_consent(tmp_path):
    (tmp_path / "radio_receiver_consent.json").write_text("{not json", encoding="utf-8")
    assert not is_consent_remembered(tmp_path, "https://a.example")
