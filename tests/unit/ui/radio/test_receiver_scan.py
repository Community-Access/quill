"""Scan and Find This Station Elsewhere, through the real session and loopback fakes only."""

from decimal import Decimal as D

import pytest

from quill.core.radio.receiver_dial import remember_consent
from quill.core.radio.receiver_presets import StoredReceiverPreset, save_preset
from quill.core.radio.receivers import ReceiverType, RemoteReceiver
from quill.ui.radio.receiver_scan import ReceiverScanner
from tests.unit.io.kiwi_fixture import FakeKiwi
from tests.unit.io.owrx_fixture import FakeOpenWebRx
from tests.unit.ui.radio.test_receiver_listening import _Tasks
from tests.unit.ui.radio.test_receiver_listening_kiwi import _rig


@pytest.fixture(autouse=True)
def _quick(monkeypatch):
    monkeypatch.setattr("quill.ui.radio.receiver_scan.SCAN_DWELL_SECONDS", 0.05)
    monkeypatch.setattr("quill.io.receiver_adapters.PROBE_DWELL_SECONDS", 0.1)


@pytest.fixture
def rig(tmp_path, wx_call_after):
    wx_call_after()
    made = _rig(tmp_path, FakeKiwi(signal_dbm=-73.0))
    made.scanner = ReceiverScanner(made.host, made.session, data_dir=tmp_path)
    yield made
    made.session.shutdown()
    made.fake.stop()


def _preset(rig, name, mhz, mode="AM"):
    save_preset(
        rig.data_dir,
        StoredReceiverPreset(rig.receiver.identity, name, D(mhz), mode),
    )


def test_scan_stops_on_the_first_strong_preset_and_seats_the_dial(rig):
    _preset(rig, "Alpha", "7.2")
    _preset(rig, "Beta", "9.7")
    rig.session.listen(rig.receiver)
    rig.said.clear()
    assert rig.scanner.scan()
    assert rig.said[0] == "Scanning 2 presets, 0.05 seconds each. Stop Scan ends it."
    assert rig.said[-1].startswith("Scan stopped on Alpha, 7200 kHz AM, signal minus 73 dBm")
    assert rig.session.dial.frequency_mhz == D("7.2")
    assert not rig.scanner.running and rig.session.scan_cancel is None
    assert rig.fake.connections == 1  # scanning opened nothing of its own


def test_scan_with_only_weak_signals_ends_with_one_plain_sentence(tmp_path, wx_call_after):
    wx_call_after()
    rig = _rig(tmp_path, FakeKiwi(signal_dbm=-110.0))
    scanner = ReceiverScanner(rig.host, rig.session, data_dir=tmp_path)
    try:
        for name, mhz in (("Alpha", "7.2"), ("Beta", "9.7")):
            save_preset(tmp_path, StoredReceiverPreset(rig.receiver.identity, name, D(mhz), "AM"))
        rig.session.listen(rig.receiver)
        rig.said.clear()
        scanner.scan()
        assert rig.said[-1] == "Scan finished. No preset had a strong signal."
        tunes = [c for c in rig.fake.commands if c.startswith("SET mod=")]
        assert len(tunes) == 3  # the opening tune and one per preset
    finally:
        rig.session.shutdown()
        rig.fake.stop()


def test_scan_needs_a_listening_receiver_and_saved_presets_and_is_off_in_safe_mode(rig):
    assert not rig.scanner.scan()
    assert "Listen to a receiver first" in rig.said[-1]
    rig.session.listen(rig.receiver)
    assert not rig.scanner.scan()
    assert "no saved presets" in rig.said[-1]
    rig.host._safe_mode = True
    assert not rig.scanner.scan()
    assert rig.said[-1] == "Remote receivers are off in Safe Mode."


def test_a_hand_on_the_dial_ends_a_running_scan(rig):
    _preset(rig, "Alpha", "7.2")
    _preset(rig, "Beta", "9.7")
    rig.session.listen(rig.receiver)
    queued = _Tasks(queued=True)
    rig.host._task_manager = queued
    rig.said.clear()
    assert rig.scanner.scan()
    assert rig.scanner.running
    rig.session.step(1)  # the listener takes over
    queued.drain()
    assert not rig.scanner.running
    assert not any(line.startswith("Scan stopped on") for line in rig.said)


def test_stop_scan_says_so_and_a_second_scan_is_refused_while_one_runs(rig):
    _preset(rig, "Alpha", "7.2")
    rig.session.listen(rig.receiver)
    rig.said.clear()
    rig.scanner.stop()
    assert rig.said[-1] == "Nothing is scanning."
    rig.host._task_manager = queued = _Tasks(queued=True)
    rig.scanner.scan()
    rig.scanner.scan()
    assert "already running" in rig.said[-1]
    rig.scanner.stop()
    assert rig.said[-1] == "Scan stopped."
    queued.drain()
    assert not rig.scanner.running


# -- find this station elsewhere -------------------------------------------


def _other(rig, fake, kind, name):
    address = fake.start()
    return address, RemoteReceiver(
        identity=address,
        name=name,
        location="",
        country="",
        receiver_type=kind,
        address=address,
        website=address,
        source="test",
    )


def test_find_looks_only_at_consented_receivers_one_at_a_time_and_never_stays(rig):
    near, far, stranger = FakeKiwi(signal_dbm=-60.0), FakeOpenWebRx(signal_db=-45.0), FakeKiwi()
    try:
        _, a = _other(rig, near, ReceiverType.KIWI_SDR, "Near Kiwi")
        _, b = _other(rig, far, ReceiverType.OPENWEBRX, "Far Webrx")
        _, c = _other(rig, stranger, ReceiverType.KIWI_SDR, "Stranger")
        rig.session.note_receivers((a, b, c))
        remember_consent(rig.data_dir, a.identity)
        remember_consent(rig.data_dir, b.identity)
        assert rig.scanner.find("7200 am")
        assert rig.said[0].startswith("Looking for 7200 kHz on 2 receivers")
        sentences = [line for line in rig.said if line.startswith(("Near", "Far"))]
        assert sentences[0].startswith("Near Kiwi: 7200 kHz AM, minus 60 dBm")
        assert sentences[1].startswith("Far Webrx: 7200 kHz AM, minus 45 dB")
        assert "better than here" not in sentences[1]  # no reading here to compare
        assert rig.said[-1].startswith("Radio did not stay connected")
        assert near.connections == 1 and far.connections == 1 and stranger.connections == 0
        assert near.wait_closed() and far.wait_closed()
        # A second run inside the cooldown looks at nobody: the operators are not hammered.
        rig.said.clear()
        assert not rig.scanner.find("7200 am")
        assert "No other receiver you have allowed" in rig.said[-1]
        assert near.connections == 1
    finally:
        for fake in (near, far, stranger):
            fake.stop()


def test_find_compares_with_the_open_receiver_when_it_is_on_that_frequency(rig):
    other = FakeKiwi(signal_dbm=-50.0)
    try:
        _, a = _other(rig, other, ReceiverType.KIWI_SDR, "Better Kiwi")
        rig.session.note_receivers((a,))
        remember_consent(rig.data_dir, a.identity)
        rig.session.listen(rig.receiver)  # the fake here reports -73 at 7200 AM
        rig.said.clear()
        rig.scanner.find("7200 am")
        line = next(item for item in rig.said if item.startswith("Better Kiwi"))
        assert line.endswith("23 better than here.")
    finally:
        other.stop()


def test_find_is_off_in_safe_mode_and_needs_a_readable_query(rig):
    rig.host._safe_mode = True
    assert not rig.scanner.find("7200")
    assert rig.said[-1] == "Remote receivers are off in Safe Mode."
    rig.host._safe_mode = False
    assert not rig.scanner.find("   ")
    assert "Enter a station name" in rig.said[-1]


def test_find_never_probes_an_fm_dx_receiver(rig):
    fm = RemoteReceiver("fm", "Tuner", "", "", ReceiverType.FM_DX, "fm", "fm", "t")
    rig.session.note_receivers((fm,))
    remember_consent(rig.data_dir, "fm")
    assert not rig.scanner.find("7200")
    assert "No other receiver you have allowed" in rig.said[-1]
