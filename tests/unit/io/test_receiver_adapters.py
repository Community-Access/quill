"""The receiver adapters: FM-DX unchanged, KiwiSDR new, both against loopback fakes."""

from decimal import Decimal as D

import pytest

from quill.core.radio.receiver_adapter import ReceiverRefused, TuneRequest
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverBand,
    ReceiverType,
    RemoteReceiver,
)
from quill.io.receiver_adapters import (
    FmDxAdapter,
    KiwiAdapter,
    OpenWebRxAdapter,
    WebSdrAdapter,
    adapter_for,
)
from tests.unit.io.fmdx_fixture import FakeFmDx
from tests.unit.io.kiwi_fixture import FakeKiwi
from tests.unit.io.owrx_fixture import FakeOpenWebRx


def _receiver(address, kind, **kw):
    return RemoteReceiver(address, "Hill", "", "", kind, address, address, "test", **kw)


def test_only_the_protocols_with_an_adapter_are_playable():
    assert isinstance(adapter_for(ReceiverType.FM_DX), FmDxAdapter)
    assert isinstance(adapter_for(ReceiverType.KIWI_SDR), KiwiAdapter)
    assert isinstance(adapter_for(ReceiverType.OPENWEBRX), OpenWebRxAdapter)
    assert isinstance(adapter_for(ReceiverType.WEBSDR), WebSdrAdapter)
    assert not adapter_for(ReceiverType.WEBSDR).playable


def test_fm_dx_adapter_prepares_and_tunes_as_before():
    fake = FakeFmDx()
    address = fake.start()
    try:
        adapter = adapter_for(ReceiverType.FM_DX)
        receiver = _receiver(address, ReceiverType.FM_DX)
        prepared = adapter.prepare(receiver)
        try:
            assert prepared.access is ReceiverAccess.ALLOWED
            assert prepared.url.endswith("/receiver.mp3") and prepared.handle is None
            state = adapter.tune(receiver, prepared, TuneRequest(D("99.0")))
            assert state.frequency_mhz == D("99.0")
        finally:
            prepared.release()
        assert not prepared.relay.active
    finally:
        fake.stop()


def test_kiwi_adapter_opens_one_slot_and_release_frees_it():
    fake = FakeKiwi()
    address = fake.start()
    try:
        adapter = adapter_for(ReceiverType.KIWI_SDR)
        band = ReceiverBand(D("0.01"), D("30"), ("AM",))
        prepared = adapter.prepare(_receiver(address, ReceiverType.KIWI_SDR, band=band))
        assert prepared.access is ReceiverAccess.ALLOWED
        assert prepared.url.endswith("/receiver.wav")
        assert prepared.state.mode == "am" and prepared.state.signal_unit == "dBm"
        assert fake.open_sockets == 1  # opened to report a refusal early, not yet read
        state = adapter.tune(
            _receiver(address, ReceiverType.KIWI_SDR), prepared, TuneRequest(D("14.2"), "usb")
        )
        assert state.mode == "usb" and state.frequency_mhz == D("14.2")
        prepared.release()
        prepared.release()  # twice is safe
        assert fake.wait_closed()
    finally:
        fake.stop()


@pytest.mark.parametrize(("refuse", "words"), [("busy", "busy"), ("password", "password")])
def test_kiwi_refusals_are_plain_reasons_not_tracebacks(refuse, words):
    fake = FakeKiwi(refuse=refuse)
    address = fake.start()
    try:
        with pytest.raises(ReceiverRefused) as caught:
            adapter_for(ReceiverType.KIWI_SDR).prepare(_receiver(address, ReceiverType.KIWI_SDR))
        assert words in str(caught.value) and "[QUILL" not in str(caught.value)
        assert fake.wait_closed()
    finally:
        fake.stop()


def test_a_kiwi_asked_for_a_mode_it_does_not_have_refuses_in_words():
    fake = FakeKiwi()
    address = fake.start()
    try:
        adapter = adapter_for(ReceiverType.KIWI_SDR)
        receiver = _receiver(address, ReceiverType.KIWI_SDR)
        prepared = adapter.prepare(receiver)
        try:
            with pytest.raises(ReceiverRefused, match="not a mode"):
                adapter.tune(receiver, prepared, TuneRequest(D("7.2"), "wfm"))
        finally:
            prepared.release()
    finally:
        fake.stop()


# -- OpenWebRX, WebSDR, the passive read and the probe ----------------------


def test_openwebrx_adapter_starts_where_the_receiver_starts_and_tunes_inside_its_slice():
    fake = FakeOpenWebRx()
    address = fake.start()
    try:
        adapter = adapter_for(ReceiverType.OPENWEBRX)
        receiver = _receiver(address, ReceiverType.OPENWEBRX)
        prepared = adapter.prepare(receiver)
        try:
            assert prepared.access is ReceiverAccess.ALLOWED
            assert prepared.url.endswith("/receiver.wav")
            assert prepared.state.frequency_mhz == D("7.2")  # start_freq of the fake
            assert prepared.band.minimum_mhz == D("5.95") and prepared.band.maximum_mhz == D("8.35")
            state = adapter.tune(receiver, prepared, TuneRequest(D("7.1"), "usb"))
            assert state.mode == "usb" and state.signal_unit == "dB"
            assert fake.params["mod"] == "usb" and fake.params["offset_freq"] == -50_000
            with pytest.raises(
                ReceiverRefused, match="outside what this receiver is streaming"
            ) as exc:
                adapter.tune(receiver, prepared, TuneRequest(D("14.2"), "am"))
            assert "Open Receiver Website" in str(exc.value)
            assert "operator permits" in str(exc.value)
            assert not any(
                isinstance(message, dict) and message.get("type") == "selectprofile"
                for message in fake.messages
            )
        finally:
            prepared.release()
        assert fake.wait_closed()
    finally:
        fake.stop()


@pytest.mark.parametrize(
    ("kwargs", "words"),
    [
        ({"refuse": "full"}, "full or busy"),
        ({"refuse": "nosdr"}, "no radio available"),
        ({"compression": "unsupported"}, "compressed audio"),
    ],
)
def test_openwebrx_refusals_are_plain_reasons_and_free_the_slot(kwargs, words):
    fake = FakeOpenWebRx(**kwargs)
    address = fake.start()
    try:
        with pytest.raises(ReceiverRefused) as caught:
            adapter_for(ReceiverType.OPENWEBRX).prepare(_receiver(address, ReceiverType.OPENWEBRX))
        assert words in str(caught.value) and "[QUILL" not in str(caught.value)
        assert fake.wait_closed()
    finally:
        fake.stop()


@pytest.mark.parametrize("compression", ["none", "adpcm"])
def test_openwebrx_audio_is_a_streaming_wav_through_the_relay(compression):
    import httpx

    fake = FakeOpenWebRx(compression=compression)
    address = fake.start()
    try:
        adapter = adapter_for(ReceiverType.OPENWEBRX)
        prepared = adapter.prepare(_receiver(address, ReceiverType.OPENWEBRX))
        try:
            with httpx.stream("GET", prepared.url, timeout=10) as response:
                assert response.status_code == 200
                body = b""
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > 44 + 2000:
                        break
            assert body[:4] == b"RIFF" and len(body) > 44
        finally:
            prepared.release()
    finally:
        fake.stop()


def test_websdr_adapter_says_why_and_opens_nothing():
    adapter = adapter_for(ReceiverType.WEBSDR)
    assert "own website" in adapter.unplayable_reason
    with pytest.raises(ReceiverRefused, match="own website"):
        adapter.prepare(_receiver("https://x.example", ReceiverType.WEBSDR))


def test_read_state_is_passive_for_a_kiwi_and_an_openwebrx():
    for fake, kind, unit in (
        (FakeKiwi(signal_dbm=-60.0), ReceiverType.KIWI_SDR, "dBm"),
        (FakeOpenWebRx(signal_db=-40.0), ReceiverType.OPENWEBRX, "dB"),
    ):
        address = fake.start()
        try:
            adapter = adapter_for(kind)
            prepared = adapter.prepare(_receiver(address, kind))
            try:
                import time

                end = time.monotonic() + 3
                state = adapter.read_state(_receiver(address, kind), prepared)
                while state is None and time.monotonic() < end:
                    time.sleep(0.05)
                    state = adapter.read_state(_receiver(address, kind), prepared)
                assert state is not None and state.signal_unit == unit
                assert state.signal_dbm is not None
            finally:
                prepared.release()
        finally:
            fake.stop()


def test_probe_opens_one_short_session_and_closes_it():
    import threading

    for fake, kind in (
        (FakeKiwi(signal_dbm=-61.0), ReceiverType.KIWI_SDR),
        (FakeOpenWebRx(signal_db=-42.0), ReceiverType.OPENWEBRX),
    ):
        address = fake.start()
        try:
            adapter = adapter_for(kind)
            stop = threading.Event()
            state = adapter.probe(_receiver(address, kind), TuneRequest(D("7.2"), "am"), stop)
            assert state.frequency_mhz == D("7.2") and state.signal_dbm is not None
            assert fake.wait_closed()
            assert fake.connections == 1
        finally:
            fake.stop()


def test_an_fm_dx_receiver_is_never_probed_or_scanned():
    import threading

    adapter = adapter_for(ReceiverType.FM_DX)
    assert adapter.per_listener is False
    with pytest.raises(ReceiverRefused, match="one tuner for everybody"):
        adapter.probe(
            _receiver("https://x.example", ReceiverType.FM_DX),
            TuneRequest(D("99.0")),
            threading.Event(),
        )
