"""Listening to and tuning an FM-DX receiver, driven through the real session.

The only server is the loopback fake in ``tests/unit/io/fmdx_fixture.py``.
"""

from dataclasses import replace
from decimal import Decimal as D
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from quill.core.radio.receiver_presets import StoredReceiverPreset, save_preset
from quill.core.radio.receivers import ReceiverAccess, ReceiverType, RemoteReceiver
from quill.ui.radio.receiver_listening import ReceiverListening
from tests.unit.io.fmdx_fixture import FakeFmDx


class _Tasks:
    """Runs work inline, or queues it so a test can interleave a Stop."""

    def __init__(self, *, queued: bool = False) -> None:
        self.queued = queued
        self.pending: list[Any] = []

    def submit(self, name, work, *, on_success=None, on_failure=None, **_kw):
        def run():
            try:
                result = work()
            except Exception as error:  # noqa: BLE001
                if on_failure:
                    on_failure(name, error)
                return
            if on_success:
                on_success(name, result)

        if self.queued:
            self.pending.append(run)
        else:
            run()

    def drain(self):
        while self.pending:
            self.pending.pop(0)()


class _Controller:
    def __init__(self) -> None:
        self.played: list[Any] = []
        self.stops = 0
        self.state = SimpleNamespace(station=None, state=SimpleNamespace(name="STOPPED"))

    def play_station(self, station) -> None:
        self.played.append(station)
        self.state = SimpleNamespace(station=station, state=SimpleNamespace(name="PLAYING"))

    def stop(self) -> None:
        self.stops += 1
        self.state = SimpleNamespace(station=None, state=SimpleNamespace(name="STOPPED"))


class _Timer:
    def __init__(self, fn):
        self.fn = fn
        self.stopped = False

    def Stop(self):  # noqa: N802 - wx's name
        self.stopped = True


@pytest.fixture
def rig(tmp_path, wx_call_after):
    wx_call_after()
    fake = FakeFmDx()
    address = fake.start()
    said: list[str] = []
    timers: list[_Timer] = []
    consent_asked: list[str] = []
    answers = {"go": True, "remember": False}
    host = SimpleNamespace(
        _announce=said.append,
        _task_manager=_Tasks(),
        _radio_controller=_Controller(),
        _safe_mode=False,
        frame=None,
    )

    def ask(_parent, receiver):
        consent_asked.append(receiver.identity)
        return answers["go"], answers["remember"]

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
        receiver_type=ReceiverType.FM_DX,
        address=address,
        website=address,
        source="test",
    )
    yield SimpleNamespace(
        fake=fake,
        host=host,
        said=said,
        timers=timers,
        session=session,
        receiver=receiver,
        asked=consent_asked,
        answers=answers,
        data_dir=tmp_path,
    )
    session.shutdown()
    fake.stop()


def _fire(rig) -> None:
    """Let the settle timer run, the way wx would once the key is left alone."""
    live = [timer for timer in rig.timers if not timer.stopped]
    assert live, "no settle timer was pending"
    live[-1].fn()


def test_without_consent_nothing_is_contacted(rig):
    rig.answers["go"] = False
    assert rig.session.listen(rig.receiver) is False
    assert rig.said == ["No connection was made."]
    assert rig.fake.requests == []
    assert rig.host._radio_controller.played == []


def test_consent_then_the_audio_plays_through_the_ordinary_player(rig):
    assert rig.session.listen(rig.receiver)
    played = rig.host._radio_controller.played
    assert len(played) == 1
    station = played[0]
    assert station.name == "Hilltop"
    assert station.stream_url.startswith("http://127.0.0.1:")
    assert station.source == "Remote receiver"
    assert rig.said[0] == "Connecting to Hilltop..."
    assert rig.said[1] == "Listening to Hilltop. 98.5 MHz, KTEST, signal strength 45."
    assert rig.session.listening
    # The player is handed a loopback URL; reading it returns the receiver's audio.
    assert httpx.get(station.stream_url, timeout=10).content == b"".join(rig.fake.audio)


def test_a_yes_is_remembered_only_when_asked_to_and_then_not_asked_again(rig):
    rig.session.listen(rig.receiver)
    rig.session.stop()
    rig.session.listen(rig.receiver)
    assert rig.asked == [rig.receiver.identity] * 2  # not remembered: asked each time
    rig.session.stop()
    rig.answers["remember"] = True
    rig.session.listen(rig.receiver)
    rig.session.stop()
    rig.session.listen(rig.receiver)
    assert rig.asked == [rig.receiver.identity] * 3  # the third yes was remembered
    other = replace(rig.receiver, identity="https://other.example")
    rig.session.stop()
    rig.session.listen(other)
    assert rig.asked[-1] == "https://other.example"


def test_safe_mode_makes_no_connection(rig):
    rig.host._safe_mode = True
    assert rig.session.listen(rig.receiver) is False
    assert "Safe Mode" in rig.said[-1]
    assert rig.asked == [] and rig.fake.requests == []


def test_a_denied_receiver_neither_plays_nor_asks(rig):
    denied = replace(rig.receiver, access=ReceiverAccess.DENIED)
    assert rig.session.listen(denied) is False
    assert rig.asked == [] and rig.fake.requests == []


def test_other_receiver_types_say_so_instead_of_connecting(rig):
    other = replace(rig.receiver, receiver_type=ReceiverType.WEBSDR)
    assert rig.session.listen(other) is False
    assert "own website" in rig.said[-1]  # said before any consent question
    assert rig.fake.requests == []


def test_a_listen_only_receiver_plays_and_never_gets_a_tune(rig):
    rig.fake.tuning_allowed = False
    assert rig.session.listen(rig.receiver)
    assert rig.session.receiver.access is ReceiverAccess.LISTEN_ONLY
    assert any("only plays" in line for line in rig.said)
    rig.session.step(1)
    assert "only plays" in rig.said[-1]
    assert rig.timers == [] and rig.fake.commands == []


def test_a_held_arrow_sends_one_command_and_one_announcement(rig):
    rig.session.listen(rig.receiver)
    before = len(rig.said)
    for _ in range(5):
        rig.session.step(1)
    assert len(rig.said) == before  # moving the dial says nothing
    assert len([t for t in rig.timers if not t.stopped]) == 1  # each press reset the timer
    assert rig.fake.commands == []
    _fire(rig)
    assert rig.fake.commands == ["T99000"]  # 98.5 + five steps of 0.1
    assert rig.said[before:] == ["99.0 MHz, KTEST, signal strength 45."]


def test_big_steps_and_band_edges(rig):
    rig.session.listen(rig.receiver)
    rig.session.step(1, big=True)
    _fire(rig)
    assert rig.fake.commands[-1] == "T99000"
    rig.session.edge(high=True)
    _fire(rig)
    assert rig.fake.commands[-1] == "T108000"
    rig.session.step(1)
    assert rig.said[-1] == "Top of the band, 108.0 MHz."
    assert len(rig.fake.commands) == 2  # the refused step sent nothing


def test_band_limits_come_from_the_servers_own_data(rig):
    rig.fake.static = {"tuningLimit": True, "tuningLowerLimit": "64", "tuningUpperLimit": "74"}
    rig.fake.freq = "70.0"
    rig.session.listen(rig.receiver)
    assert rig.session.dial.maximum_mhz == D("74")
    assert rig.session.tune_to(D("98.5")) is False
    assert "outside this receiver's advertised band" in rig.said[-1]
    assert rig.fake.commands == []


def test_typed_frequency_is_sent_at_once(rig):
    rig.session.listen(rig.receiver)
    assert rig.session.tune_to(D("101.1"))
    assert rig.fake.commands == ["T101100"]
    assert rig.said[-1].startswith("101.1 MHz")


def test_a_typed_frequency_outside_the_band_is_refused_with_the_reason(rig):
    rig.session.listen(rig.receiver)
    assert rig.session.tune_to(D("200")) is False
    assert "outside" in rig.said[-1]
    assert rig.fake.commands == []


def test_presets_recall_in_order_and_name_themselves(rig):
    for name, mhz in (("News", "88.5"), ("Jazz", "91.1")):
        save_preset(
            rig.data_dir,
            StoredReceiverPreset(rig.receiver.identity, name, D(mhz), "FM"),
        )
    rig.session.listen(rig.receiver)
    rig.session.preset_step(1)
    _fire(rig)
    assert rig.fake.commands[-1] == "T91100"  # sorted by name: Jazz, then News
    assert rig.said[-1].startswith("Preset Jazz: 91.1 MHz")
    rig.session.preset_step(1)
    _fire(rig)
    assert rig.fake.commands[-1] == "T88500"
    rig.session.preset_step(-1)
    _fire(rig)
    assert rig.fake.commands[-1] == "T91100"


def test_no_presets_says_so(rig):
    rig.session.listen(rig.receiver)
    rig.session.preset_step(1)
    assert "no saved presets" in rig.said[-1]


def test_tuning_when_not_listening_says_what_to_do(rig):
    rig.session.step(1)
    rig.session.tune_to(D("98.5"))
    rig.session.edge(high=True)
    assert rig.said == ["Listen to a receiver first. Choose one in Radio Receivers."] * 3


def test_stop_releases_the_relay_and_the_player(rig):
    rig.session.listen(rig.receiver)
    url = rig.host._radio_controller.played[0].stream_url
    rig.session.stop()
    assert rig.host._radio_controller.stops == 1
    assert rig.said[-1] == "Stopped listening to Hilltop."
    assert not rig.session.listening
    with pytest.raises(httpx.HTTPError):
        httpx.get(url, timeout=3)


def test_an_answer_that_arrives_after_stop_is_dropped_and_its_relay_closed(rig):
    rig.host._task_manager = _Tasks(queued=True)
    rig.session.listen(rig.receiver)
    rig.session.stop()  # nothing playing yet, but the session moves on
    rig.host._task_manager.drain()
    assert rig.host._radio_controller.played == []


def test_an_unreachable_receiver_is_reported_with_a_next_step(rig):
    dead = replace(rig.receiver, address="http://127.0.0.1:9")
    assert rig.session.listen(dead)
    assert rig.said[-1].startswith("Could not listen:")
    assert "another receiver" in rig.said[-1]
    assert rig.host._radio_controller.played == []
