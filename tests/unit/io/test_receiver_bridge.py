"""No live network: manual Phantom compatible bridge policy and native audio boundary."""

from dataclasses import replace
from decimal import Decimal
from threading import Event
from unittest.mock import Mock

import pytest

from quill.core.radio.receiver_adapter import ReceiverRefused, TuneRequest
from quill.core.radio.receiver_bridge import confirmed_phantom_bridge
from quill.core.radio.receiver_directory_store import (
    load_receiver_directory,
    save_receiver_directory,
)
from quill.core.radio.receivers import ReceiverAccess, ReceiverCache, ReceiverType, RemoteReceiver
from quill.io import receiver_bridge as bridge
from quill.io.kiwisdr_audio import KiwiAudioError


def _receiver(address="https://phantom.example.org"):
    return RemoteReceiver(
        address,
        "Phantom",
        "Tucson",
        "US",
        ReceiverType.PHANTOM_SDR,
        address,
        address,
        "Manual public receiver entry",
    )


def _confirmed():
    return confirmed_phantom_bridge(_receiver(), Decimal("7.1"), "LSB")


def test_bridge_request_never_persists_or_accepts_directory_permission(tmp_path):
    row = _confirmed()
    assert row.bridge_initial is not None
    assert row.access is ReceiverAccess.UNKNOWN
    save_receiver_directory(tmp_path, ReceiverCache((row,)))
    assert load_receiver_directory(tmp_path).receivers == ()
    for rejected in (
        _receiver("https://private.local"),
        _receiver("https://phantom.example.org/some-path"),
        replace(_receiver(), receiver_type=ReceiverType.UBER_SDR),
        replace(_receiver(), access=ReceiverAccess.DENIED),
        replace(_receiver(), access=ReceiverAccess.LISTEN_ONLY),
        replace(_receiver(), source="PhantomSDR public server directory"),
    ):
        with pytest.raises(ValueError):
            confirmed_phantom_bridge(rejected, Decimal("7.1"), "LSB")


def test_preparation_refuses_before_contact_without_explicit_bridge(monkeypatch):
    open_pinned = Mock()
    monkeypatch.setattr(bridge, "_open_pinned", open_pinned)
    with pytest.raises(ReceiverRefused):
        bridge.PhantomBridgeAdapter().prepare(_receiver())
    open_pinned.assert_not_called()


def test_native_audio_never_claims_tune_or_reopens(monkeypatch):
    conn = Mock(signal_dbm=Decimal("-80"))
    conn.chunks.side_effect = lambda _stop: iter([b"audio"])
    opened = Mock(return_value=conn)
    monkeypatch.setattr(bridge, "_open_pinned", opened)
    relay = Mock()
    relay.start.return_value = "http://127.0.0.1/session"
    relay_factory = Mock(return_value=relay)
    monkeypatch.setattr(bridge, "ReceiverAudioRelay", relay_factory)
    row = _confirmed()
    adapter = bridge.PhantomBridgeAdapter()
    result = adapter.prepare(row)
    opened.assert_called_once_with(
        row.address, mode="lsb", freq_khz=Decimal("7100"), low_hz=-2700, high_hz=-300
    )
    assert result.access is ReceiverAccess.LISTEN_ONLY
    assert result.state is not None and result.state.frequency_mhz is None
    opener = relay_factory.call_args.args[0]
    assert list(opener(Event())) == [b"audio"]
    with pytest.raises(KiwiAudioError, match="explicit bridge session"):
        list(opener(Event()))
    with pytest.raises(ReceiverRefused, match="does not confirm"):
        adapter.tune(row, result, TuneRequest(Decimal("7.2"), "LSB"))
    with pytest.raises(ReceiverRefused, match="cannot be probed"):
        adapter.probe(row, TuneRequest(Decimal("7.2")), Event())
    result.release()
    relay.stop.assert_called_once()
    assert conn.close.called
    assert opened.call_count == 1


def test_public_dns_guard_refuses_mixed_private_answer_before_connect(monkeypatch):
    monkeypatch.setattr(bridge, "getproxies", lambda: {})
    monkeypatch.setattr(
        bridge.socket,
        "getaddrinfo",
        lambda *a, **k: [
            (2, 1, 6, "", ("8.8.8.8", 443)),
            (2, 1, 6, "", ("192.168.1.2", 443)),
        ],
    )
    connect = Mock()
    monkeypatch.setattr(bridge.socket, "create_connection", connect)
    with pytest.raises(KiwiAudioError, match="public addresses"):
        bridge._open_pinned(
            _receiver().address, mode="am", freq_khz=Decimal("7100"), low_hz=-1000, high_hz=1000
        )
    connect.assert_not_called()


def test_bridge_setup_sends_only_single_initial_request_and_refuses_challenge():
    sock = Mock()
    conn = bridge._BridgeConnection(
        sock, mode="lsb", freq_khz=Decimal("7100"), low=-2700, high=-300
    )
    conn._handle(b"MSG sample_rate=12000")
    conn._handle(b"MSG sample_rate=12000")
    commands = [item.args[0] for item in sock.send.call_args_list]
    assert commands == [
        "SET mod=lsb low_cut=-2700 high_cut=-300 freq=7100.000",
        "SET compression=0",
    ]
    conn._handle(b"MSG human_challenge=required")
    assert "access challenge" in conn.problem
