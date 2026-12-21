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
from quill.io.receiver_adapters import FmDxAdapter, KiwiAdapter, adapter_for
from tests.unit.io.fmdx_fixture import FakeFmDx
from tests.unit.io.kiwi_fixture import FakeKiwi


def _receiver(address, kind, **kw):
    return RemoteReceiver(address, "Hill", "", "", kind, address, address, "test", **kw)


def test_only_the_protocols_with_an_adapter_are_playable():
    assert isinstance(adapter_for(ReceiverType.FM_DX), FmDxAdapter)
    assert isinstance(adapter_for(ReceiverType.KIWI_SDR), KiwiAdapter)
    assert adapter_for(ReceiverType.OPENWEBRX) is None
    assert adapter_for(ReceiverType.WEBSDR) is None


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
