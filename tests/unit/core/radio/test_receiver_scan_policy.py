"""Scan and find-elsewhere policy: what is looked at, in what order, and how it is said."""

from decimal import Decimal as D

from quill.core.radio.receiver_presets import StoredReceiverPreset
from quill.core.radio.receiver_scan import (
    FIND_MAX_RECEIVERS,
    CooldownLedger,
    Reading,
    Sighting,
    find_candidates,
    find_sentences,
    parse_find_query,
    scan_signal_threshold,
    scan_targets,
)
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverBand,
    ReceiverType,
    RemoteReceiver,
)
from quill.io.receiver_adapters import adapter_for


def _preset(name, mhz, mode="AM", receiver="a"):
    return StoredReceiverPreset(receiver, name, D(mhz), mode)


def _receiver(identity, kind=ReceiverType.KIWI_SDR, **kw):
    return RemoteReceiver(identity, identity.upper(), "", "", kind, identity, identity, "t", **kw)


def test_thresholds_exist_only_for_units_the_scan_understands():
    assert scan_signal_threshold("dBm") == D(-85)
    assert scan_signal_threshold("dB") is not None
    assert scan_signal_threshold("") is None


def test_scan_targets_are_this_receivers_presets_inside_its_band_and_bounded():
    band = ReceiverBand(D("5"), D("10"))
    presets = [
        _preset("one", "6.0"),
        _preset("other", "7.0", receiver="b"),
        _preset("high", "14.0"),
        _preset("two", "9.7"),
    ]
    assert [p.name for p in scan_targets(presets, "a", band)] == ["one", "two"]
    many = [_preset(f"p{n}", "6.0") for n in range(50)]
    assert len(scan_targets(many, "a", band)) == 32


def test_the_cooldown_blocks_a_receiver_looked_at_a_moment_ago():
    now = [100.0]
    ledger = CooldownLedger(60, clock=lambda: now[0])
    assert ledger.allowed("a")
    ledger.mark("a")
    now[0] = 130
    assert not ledger.allowed("a") and ledger.allowed("b")
    now[0] = 161
    assert ledger.allowed("a")


def test_candidates_are_only_consented_per_listener_receivers_that_cover_the_frequency():
    band = ReceiverBand(D("0.01"), D("30"))
    everyone = [
        _receiver("kiwi", band=band),
        _receiver("owrx", ReceiverType.OPENWEBRX),
        _receiver("fm", ReceiverType.FM_DX),
        _receiver("web", ReceiverType.WEBSDR),
        _receiver("stranger", band=band),  # never consented
        _receiver("narrow", band=ReceiverBand(D("1"), D("2"))),
        _receiver("denied", band=band, access=ReceiverAccess.DENIED),
        _receiver("off", band=band, offline=True),
        _receiver("here", band=band),
    ]
    consented = {"kiwi", "owrx", "fm", "web", "narrow", "denied", "off", "here"}
    found = find_candidates(
        everyone,
        consented=consented,
        adapter_for=adapter_for,
        frequency_mhz=D("7.2"),
        mode="am",
        exclude="here",
    )
    assert [r.identity for r in found] == ["kiwi", "owrx"]


def test_candidates_are_capped_and_respect_the_cooldown():
    many = [_receiver(f"k{n}") for n in range(20)]
    kw = {
        "consented": {r.identity for r in many},
        "adapter_for": adapter_for,
        "frequency_mhz": D("7.2"),
        "mode": "am",
    }
    assert len(find_candidates(many, **kw)) == FIND_MAX_RECEIVERS
    ledger = CooldownLedger(60, clock=lambda: 0.0)
    ledger.mark("k0")
    first = find_candidates(many, ledger=ledger, **kw)
    assert "k0" not in [r.identity for r in first]


def test_a_query_is_a_saved_preset_name_or_a_frequency_with_an_optional_mode():
    presets = [_preset("BBC World Service", "5.975", "AM")]
    assert parse_find_query("bbc world", presets) == (D("5.975"), "am", "BBC World Service")
    assert parse_find_query("7200 lsb", presets) == (D("7.2"), "lsb", "")
    assert parse_find_query("9.7 MHz", presets) == (D("9.7"), "am", "")
    assert parse_find_query("", presets) is None
    assert parse_find_query("nonsense", presets) is None


def test_sentences_name_the_best_first_and_compare_only_the_same_unit():
    a = Sighting(_receiver("a"), Reading(D("7.2"), "am", D("-80"), "dBm"))
    b = Sighting(_receiver("b"), Reading(D("7.2"), "am", D("-65"), "dBm"))
    c = Sighting(_receiver("c"), Reading(D("7.2"), "am", D("-40"), "dB"))
    d = Sighting(_receiver("d"), Reading(D("7.2"), "am", D("-90"), "dBm"))
    here = Reading(D("7.2"), "am", D("-75"), "dBm")
    lines = find_sentences([a, b, c, d], here=here)
    assert lines[0] == "B: 7200 kHz AM, minus 65 dBm, 10 better than here."
    assert lines[1] == "A: 7200 kHz AM, minus 80 dBm, 5 weaker than here."
    assert lines[2].startswith("D: ")
    assert lines[3] == "1 more heard it too."
    assert "better" not in find_sentences([c], here=here)[0]  # dB is not dBm
    assert find_sentences([], here=None) == []


def test_band_scan_uses_current_mode_grid_and_never_wraps():
    from quill.core.radio.receiver_dial import FrequencyDial
    from quill.core.radio.receiver_scan import band_scan_targets

    dial = FrequencyDial(D("7.201"), D("7.2"), D("7.21"), D("0.005"))
    found = band_scan_targets(dial, "receiver-a", "am")
    assert [item.frequency_mhz for item in found] == [D("7.205"), D("7.210")]
    assert all(item.receiver_identity == "receiver-a" and item.mode == "am" for item in found)
    assert band_scan_targets(dial.edge(high=True), "receiver-a", "am") == ()
    assert (
        len(band_scan_targets(FrequencyDial(D("1"), D("1"), D("100")), "a", "am", limit=999)) == 32
    )
