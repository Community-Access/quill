"""Listening to and tuning an OpenWebRX receiver through the real session (loopback fake only)."""

import time
from dataclasses import replace
from decimal import Decimal as D

import pytest

from quill.core.radio.receivers import ReceiverType
from tests.unit.io.owrx_fixture import FakeOpenWebRx
from tests.unit.ui.radio.test_receiver_listening_kiwi import _fire, _rig


@pytest.fixture
def rig(tmp_path, wx_call_after):
    wx_call_after()
    made = _rig(tmp_path, FakeOpenWebRx())
    made.receiver = replace(made.receiver, receiver_type=ReceiverType.OPENWEBRX, band=None)
    yield made
    made.session.shutdown()
    made.fake.stop()


def _wait(predicate):
    end = time.monotonic() + 3
    while not predicate() and time.monotonic() < end:
        time.sleep(0.01)
    assert predicate()


def test_listen_starts_where_the_receiver_starts_and_asks_consent_first(rig):
    assert rig.session.listen(rig.receiver)
    assert rig.asked == [rig.receiver.identity]
    station = rig.host._radio_controller.played[0]
    assert "OpenWebRX" in station.tags and station.stream_url.endswith("/receiver.wav")
    assert rig.said[1].startswith("Listening to Hilltop. 7200 kHz, AM, signal strength")
    assert rig.session.khz_dial
    # The dial is bounded by the slice the receiver streams, not by a guess.
    assert rig.session.dial.minimum_mhz == D("5.95") and rig.session.dial.maximum_mhz == D("8.35")


def test_a_tune_outside_the_slice_is_refused_in_words_before_anything_is_sent(rig):
    rig.session.listen(rig.receiver)
    before = len(rig.fake.messages)
    assert not rig.session.tune_to(D("14.2"))
    assert "outside" in rig.said[-1]
    assert len(rig.fake.messages) == before


def test_typed_tune_and_mode_reach_the_receiver_in_its_own_words(rig):
    rig.session.listen(rig.receiver)
    assert rig.session.tune_to(D("7.1"), "usb")
    _wait(lambda: rig.fake.params.get("mod") == "usb")
    assert rig.fake.params["offset_freq"] == -50_000
    assert rig.fake.params["low_cut"] == 300 and rig.fake.params["high_cut"] == 2700


def test_the_mode_ring_skips_modes_openwebrx_does_not_have(rig):
    rig.session.listen(rig.receiver)
    seen = []
    for _ in range(5):
        rig.session.mode_step(1)
        seen.append(rig.session.mode)
    assert seen == ["usb", "lsb", "cw", "nbfm", "am"]  # no amn, sam or cwn
    _fire(rig)


def test_stop_listening_releases_the_slot(rig):
    rig.session.listen(rig.receiver)
    rig.session.stop()
    assert rig.fake.wait_closed()
