"""Listening to and tuning a KiwiSDR, driven through the real session.

The only server is the loopback fake in ``tests/unit/io/kiwi_fixture.py``.
"""

from decimal import Decimal as D
from types import SimpleNamespace

import pytest

from quill.core.radio.receiver_presets import StoredReceiverPreset, save_preset
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverBand,
    ReceiverType,
    RemoteReceiver,
)
from quill.ui.radio.receiver_listening import ReceiverListening
from tests.unit.io.kiwi_fixture import FakeKiwi
from tests.unit.ui.radio.test_receiver_listening import _Controller, _Tasks, _Timer

_BAND = ReceiverBand(D("0.01"), D("30"), ("AM", "AMN", "SAM", "USB", "LSB", "CW", "CWN", "NBFM"))


def _rig(tmp_path, fake):
    address = fake.start()
    said: list[str] = []
    timers: list[_Timer] = []
    asked: list[str] = []
    host = SimpleNamespace(
        _announce=said.append,
        _task_manager=_Tasks(),
        _radio_controller=_Controller(),
        _safe_mode=False,
        frame=None,
    )

    def ask(_parent, receiver):
        asked.append(receiver.identity)
        return True, False

    def schedule(_ms, fn):
        timer = _Timer(fn)
        timers.append(timer)
        return timer

    session = ReceiverListening(host, ask_consent=ask, schedule=schedule, data_dir=tmp_path)
    receiver = RemoteReceiver(
        identity=address,
        name="Hilltop",
        location="",
        country="",
        receiver_type=ReceiverType.KIWI_SDR,
        address=address,
        website=address,
        source="test",
        band=_BAND,
    )
    return SimpleNamespace(
        fake=fake,
        host=host,
        said=said,
        timers=timers,
        session=session,
        receiver=receiver,
        asked=asked,
        data_dir=tmp_path,
    )


@pytest.fixture
def rig(tmp_path, wx_call_after):
    wx_call_after()
    made = _rig(tmp_path, FakeKiwi())
    yield made
    made.session.shutdown()
    made.fake.stop()


def _fire(rig) -> None:
    live = [timer for timer in rig.timers if not timer.stopped]
    assert live, "no settle timer was pending"
    live[-1].fn()


def _wait_mod(rig, text: str) -> None:
    """Wait until the *latest* tune the fake received contains *text*."""
    import time

    def last() -> str:
        mods = [c for c in rig.fake.commands if c.startswith("SET mod=")]
        return mods[-1] if mods else ""

    end = time.monotonic() + 3
    while text not in last() and time.monotonic() < end:
        time.sleep(0.01)
    assert text in last(), rig.fake.commands


def test_listen_plays_streaming_wav_and_says_one_sentence(rig):
    assert rig.session.listen(rig.receiver)
    station = rig.host._radio_controller.played[0]
    assert station.stream_url.endswith("/receiver.wav")
    assert "KiwiSDR" in station.tags
    assert rig.said[0] == "Connecting to Hilltop..."
    assert rig.said[1] == "Listening to Hilltop. 7200 kHz, AM, signal strength -73 dBm."
    assert rig.session.khz_dial and rig.session.dial_text() == "7200"
    assert rig.session.receiver.access is ReceiverAccess.ALLOWED
    assert rig.fake.commands[0] == "SET auth t=kiwi p=#"  # a guest: no credentials


def test_a_held_arrow_is_one_command_on_the_am_grid(rig):
    rig.session.listen(rig.receiver)
    before = len(rig.said)
    rig.session.step(1)
    rig.session.step(1)  # 7200 -> 7209 -> 7218 on the 9 kHz grid
    assert len(rig.said) == before
    assert len([t for t in rig.timers if not t.stopped]) == 1
    _fire(rig)
    _wait_mod(rig, "freq=7218.000")
    assert rig.said[before:] == ["7218 kHz, AM, signal strength -73 dBm."]


def test_the_am_step_can_be_ten_kilohertz(rig):
    rig.session.listen(rig.receiver)
    rig.session.toggle_am_step()
    assert rig.said[-1] == "AM steps are 10 kilohertz."
    rig.session.step(1)
    _fire(rig)
    _wait_mod(rig, "freq=7210.000")
    rig.session.toggle_am_step()
    assert rig.said[-1] == "AM steps are 9 kilohertz."


def test_mode_steps_change_mode_and_grid(rig):
    rig.session.listen(rig.receiver)
    for _ in range(3):  # am -> amn -> sam -> usb
        rig.session.mode_step(1)
    _fire(rig)
    _wait_mod(rig, "SET mod=usb low_cut=300 high_cut=2700 freq=7200.000")
    assert rig.said[-1].startswith("7200 kHz, USB")
    rig.session.step(1)
    _fire(rig)
    _wait_mod(rig, "freq=7201.000")  # sideband steps by 1 kHz
    rig.session.mode_step(-1)
    assert rig.session.mode == "sam"


def test_band_steps_jump_to_the_next_and_previous_band_with_its_mode(rig):
    rig.session.listen(rig.receiver)
    rig.session.band_step(1)
    _fire(rig)
    _wait_mod(rig, "SET mod=am low_cut=-4900 high_cut=4900 freq=9400.000")
    assert rig.said[-1].startswith("31 metre broadcast: 9400 kHz, AM")
    rig.session.band_step(-1)
    _fire(rig)
    _wait_mod(rig, "freq=7200.000")  # back to the 41 metre start (not a start above)
    assert rig.said[-1].startswith("41 metre broadcast")
    rig.session.band_step(-1)
    _fire(rig)
    _wait_mod(rig, "SET mod=lsb low_cut=-2700 high_cut=-300 freq=7000.000")
    assert rig.said[-1].startswith("40 metre amateur: 7000 kHz, LSB")


def test_typed_kilohertz_and_mode(rig):
    rig.session.listen(rig.receiver)
    assert rig.session.tune_to(D("7.1"), "lsb")
    _wait_mod(rig, "SET mod=lsb low_cut=-2700 high_cut=-300 freq=7100.000")
    assert rig.said[-1].startswith("7100 kHz, LSB")
    assert rig.session.tune_to(D("45")) is False  # outside nothing: 45 MHz is above 30
    assert "outside" in rig.said[-1]


def test_presets_carry_their_mode(rig):
    save_preset(
        rig.data_dir,
        StoredReceiverPreset(rig.receiver.identity, "Hams", D("14.2"), "usb"),
    )
    rig.session.listen(rig.receiver)
    rig.session.preset_step(1)
    _fire(rig)
    _wait_mod(rig, "SET mod=usb low_cut=300 high_cut=2700 freq=14200.000")
    assert rig.said[-1].startswith("Preset Hams: 14200 kHz, USB")


def test_a_busy_receiver_is_a_plain_reason_and_nothing_plays(tmp_path, wx_call_after):
    wx_call_after()
    made = _rig(tmp_path, FakeKiwi(refuse="busy"))
    try:
        assert made.session.listen(made.receiver)
        assert made.host._radio_controller.played == []
        assert made.said[-1] == (
            "Could not listen: All 4 listener slots on this receiver are busy. "
            "Try another receiver."
        )
        assert made.fake.wait_closed()
        assert not made.session.listening
    finally:
        made.session.shutdown()
        made.fake.stop()


def test_stop_releases_the_operators_slot(rig):
    rig.session.listen(rig.receiver)
    assert rig.fake.open_sockets == 1
    rig.session.stop()
    assert rig.fake.wait_closed()
    assert rig.said[-1] == "Stopped listening to Hilltop."


def test_a_listen_only_kiwi_plays_and_never_gets_a_tune(rig):
    from dataclasses import replace

    limited = replace(rig.receiver, access=ReceiverAccess.LISTEN_ONLY)
    rig.session.listen(limited)
    rig.session.step(1)
    assert "only plays" in rig.said[-1]
    assert rig.timers == []


def test_safe_mode_connects_to_no_kiwi(rig):
    rig.host._safe_mode = True
    assert rig.session.listen(rig.receiver) is False
    assert rig.fake.connections == 0 and rig.asked == []


def test_a_fm_receiver_has_one_mode_and_no_bands(tmp_path, wx_call_after):
    # The FM-DX adapter keeps its behaviour: mode and band commands say so.
    from tests.unit.io.fmdx_fixture import FakeFmDx

    wx_call_after()
    fm = FakeFmDx()
    address = fm.start()
    made = _rig(tmp_path, FakeKiwi())
    try:
        receiver = RemoteReceiver(
            address, "Hill", "", "", ReceiverType.FM_DX, address, address, "test"
        )
        made.session.listen(receiver)
        made.session.mode_step(1)
        assert made.said[-1] == "This receiver has a single mode."
        made.session.band_step(1)
        assert made.said[-1] == "Band jumps are for shortwave receivers."
    finally:
        made.session.shutdown()
        made.fake.stop()
        fm.stop()
