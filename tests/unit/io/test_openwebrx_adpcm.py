"""Offline OpenWebRX ADPCM frame decoding, including split synchronization."""

import struct

from quill.io.openwebrx_audio import OwrxConnection, _SynchronizedAdpcm


def test_adpcm_split_sync_header_and_periodic_predictor():
    codec = _SynchronizedAdpcm()
    assert codec.decode(b"noiseSY") == b""
    assert codec.decode(b"NC" + struct.pack("<hh", 0, 100)[:2]) == b""
    assert codec.decode(struct.pack("<h", 100) + b"\0") == struct.pack("<hh", 100, 100)
    assert len(codec.decode(b"\0" * 1000)) == 4000
    assert codec.decode(b"SYNC" + struct.pack("<hh", 0, -50) + b"\0") == struct.pack(
        "<hh", -50, -50
    )


def test_adpcm_invalid_header_never_reports_audio():
    codec = _SynchronizedAdpcm()
    assert codec.decode(b"SYNC" + struct.pack("<hh", 89, 0) + b"garbage") == b""
    assert codec.decode(b"SYNC" + struct.pack("<hh", 0, 2) + b"\0") == struct.pack("<hh", 2, 2)


def test_adpcm_connection_only_counts_decoded_audio():
    connection = OwrxConnection(None, mode="am", freq_mhz=None, low=-4900, high=4900)
    connection._compression = "adpcm"
    connection._handle_binary(b"\x02SYNC")
    assert connection.frames == 0
    connection._handle_binary(b"\x02" + struct.pack("<hh", 0, 2) + b"\0")
    assert connection.frames == 1
    assert connection._audio.get_nowait() == struct.pack("<hh", 2, 2)
