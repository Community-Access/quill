"""No live network: manual Phantom compatible bridge policy and native audio boundary."""

from dataclasses import replace
from decimal import Decimal
from threading import Event
from unittest.mock import Mock
from urllib.parse import urlsplit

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


def _uber():
    return replace(_receiver("https://uber.example.org"), receiver_type=ReceiverType.UBER_SDR)


def test_uber_bridge_requires_explicit_manual_origin_and_is_not_saved(tmp_path):
    from quill.core.radio.receiver_bridge import confirmed_uber_bridge

    row = confirmed_uber_bridge(_uber(), Decimal("7.1"), "LSB")
    assert row.bridge_initial is not None
    assert row.source == "Manual operator-confirmed UberSDR bridge"
    assert row.access is ReceiverAccess.UNKNOWN
    save_receiver_directory(tmp_path, ReceiverCache((row,)))
    assert load_receiver_directory(tmp_path).receivers == ()
    for invalid in (
        _receiver(),
        replace(_uber(), source="UberSDR public instance directory"),
        replace(_uber(), access=ReceiverAccess.DENIED),
        replace(_uber(), address="https://uber.example.org/path"),
    ):
        with pytest.raises(ValueError):
            confirmed_uber_bridge(invalid, Decimal("7.1"), "LSB")


def test_uber_bridge_requires_badp_success_before_tuning():
    for response in (b"MSG sample_rate=12000", b"MSG badp=2", b"MSG human_challenge=required"):
        sock = Mock()
        conn = bridge._UberBridgeConnection(
            sock, mode="lsb", freq_khz=Decimal("7100"), low=-2700, high=-300
        )
        conn._handle(response)
        assert conn.problem
        sock.send.assert_not_called()
        assert not conn._setup_sent


def test_uber_guest_setup_sends_one_initial_request_with_truthful_identity():
    sock = Mock()
    conn = bridge._UberBridgeConnection(
        sock, mode="lsb", freq_khz=Decimal("7100"), low=-2700, high=-300
    )
    conn._handle(b"MSG badp=0")
    conn._handle(b"MSG sample_rate=12000")
    conn._handle(b"MSG audio_init=0 audio_rate=12000")
    conn._handle(b"MSG sample_rate=12000")
    assert not conn.problem
    assert conn._setup_sent
    commands = [item.args[0] for item in sock.send.call_args_list]
    assert commands == [
        "SET ident_user=QUILL%20Radio",
        "SET mod=lsb low_cut=-2700 high_cut=-300 freq=7100.000",
        "SET compression=0",
        "SET AR OK in=12000 out=44100",
    ]


def test_uber_adapter_uses_strict_guest_transport_no_retune(monkeypatch):
    from quill.core.radio.receiver_bridge import confirmed_uber_bridge

    conn = Mock(signal_dbm=Decimal("-70"))
    conn.chunks.side_effect = lambda _stop: iter([b"audio"])
    opened = Mock(return_value=conn)
    monkeypatch.setattr(bridge, "_open_pinned", opened)
    relay = Mock()
    relay.start.return_value = "http://127.0.0.1/opaque"
    relay_factory = Mock(return_value=relay)
    monkeypatch.setattr(bridge, "ReceiverAudioRelay", relay_factory)
    adapter = bridge.UberBridgeAdapter()
    with pytest.raises(ReceiverRefused):
        adapter.prepare(_uber())
    opened.assert_not_called()
    row = confirmed_uber_bridge(_uber(), Decimal("7.1"), "LSB")
    result = adapter.prepare(row)
    assert opened.call_args.kwargs["connection_type"] is bridge._UberBridgeConnection
    assert result.access is ReceiverAccess.LISTEN_ONLY
    assert result.state is not None and result.state.frequency_mhz is None
    opener = relay_factory.call_args.args[0]
    assert list(opener(Event())) == [b"audio"]
    with pytest.raises(KiwiAudioError, match="explicit bridge session"):
        list(opener(Event()))
    with pytest.raises(ReceiverRefused, match="does not confirm"):
        adapter.tune(row, result, TuneRequest(Decimal("7.2"), "LSB"))
    result.release()
    assert conn.close.called
    assert opened.call_count == 1


def test_uber_pinned_origin_tls_and_real_guest_handshake_with_fake_socket(monkeypatch):
    sock = Mock()
    sock.recv.side_effect = [
        b"MSG badp=0",
        b"MSG sample_rate=12000",
        b"MSG audio_init=0 audio_rate=12000",
        b"SND\x00\x01\x00\x00\x00\x00\x00\x01\x02",
    ]
    context = Mock()
    context.__enter__ = Mock(return_value=sock)
    context.__exit__ = Mock(return_value=None)
    transport = Mock(return_value=context)
    pinned = Mock()
    connect = Mock(return_value=pinned)
    monkeypatch.setattr(bridge, "getproxies", lambda: {})
    monkeypatch.setattr(
        bridge.socket,
        "getaddrinfo",
        lambda *a, **k: [(2, 1, 6, "", ("8.8.8.8", 443))],
    )
    monkeypatch.setattr(bridge.socket, "create_connection", connect)
    monkeypatch.setattr(bridge, "websocket_connect", transport)
    monkeypatch.setattr(bridge.threading, "Thread", Mock())
    conn = bridge._open_pinned(
        _uber().address,
        mode="lsb",
        freq_khz=Decimal("7100"),
        low_hz=-2700,
        high_hz=-300,
        connection_type=bridge._UberBridgeConnection,
    )
    assert conn._setup_sent
    assert conn.frames == 1
    assert sock.send.call_args_list[0].args == ("SET auth t=kiwi p=#",)
    connect.assert_called_once_with(("8.8.8.8", 443), timeout=15.0)
    opened = urlsplit(transport.call_args.args[0])
    assert (opened.scheme, opened.hostname) == ("wss", "uber.example.org")
    assert opened.path.endswith("/SND")
    assert transport.call_args.kwargs["server_hostname"] == "uber.example.org"
    assert transport.call_args.kwargs["sock"] is pinned
    assert transport.call_args.kwargs["proxy"] is None
    conn.close()
