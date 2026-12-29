"""Offline fixtures based on the documented public directory wire formats."""

from decimal import Decimal

from quill.core.radio.receiver_public_directories import (
    parse_phantomsdr_payload,
    parse_ubersdr_payload,
)
from quill.core.radio.receivers import ReceiverAccess, ReceiverType, filter_receivers


def test_uber_metadata_and_operator_policy():
    item = {
        "name": "High Desert",
        "public_url": "https://uber.example.org/",
        "callsign": "W7TEST",
        "location": "Tucson",
        "country": "United States",
        "available_clients": 2,
        "max_clients": 3,
        "max_session_time": 120,
        "human_check": True,
        "bypassed_users_only": True,
        "tuning_range": {"min_frequency": 10000, "max_frequency": 30000000},
        "email": "private@example.test",
    }
    (receiver,) = parse_ubersdr_payload({"instances": [item]})
    assert receiver.receiver_type is ReceiverType.UBER_SDR
    assert receiver.access is ReceiverAccess.UNKNOWN
    assert receiver.band is not None and receiver.band.maximum_mhz == Decimal("30")
    assert receiver.band.modes == ()
    assert "W7TEST" in receiver.operator_notes
    assert "private@example.test" not in receiver.operator_notes
    assert "2 of 3" in receiver.session_limit and "human check" in receiver.session_limit
    assert "approved users" in receiver.session_limit
    assert filter_receivers([receiver], query="W7TEST Tucson", receiver_type="UberSDR") == (
        receiver,
    )


def test_phantom_metadata_and_range():
    (receiver,) = parse_phantomsdr_payload([
        {
            "name": "Phantom high desert",
            "url": "https://phantom.example.org",
            "hardware": "RX-888",
            "antenna": "Long wire",
            "remarks": "By appointment",
            "description": "Public receiver",
            "base_frequency": 7000000,
            "bandwidth": 200000,
            "users": 5,
        }
    ])
    assert receiver.receiver_type is ReceiverType.PHANTOM_SDR
    assert receiver.access is ReceiverAccess.UNKNOWN
    assert receiver.band is not None
    assert receiver.band.minimum_mhz == Decimal("7")
    assert receiver.band.maximum_mhz == Decimal("7.2")
    assert "RX-888" in receiver.operator_notes and "Long wire" in receiver.operator_notes
    assert "5 listeners" in receiver.session_limit
    assert filter_receivers([receiver], query="long wire", receiver_type="PhantomSDR") == (
        receiver,
    )


def test_unsafe_addresses_and_malformed_rows_do_not_create_listings():
    addresses = [
        "https://localhost",
        "https://192.168.1.1",
        "https://user:secret@example.org",
        "https://example.org?secret=token",
        "https://example.org#token",
        "http://example.org",
        "https://example.org:bad",
    ]
    assert parse_ubersdr_payload([{"name": "x", "public_url": url} for url in addresses]) == ()
    assert parse_phantomsdr_payload([{"name": "x", "url": url} for url in addresses]) == ()
    assert parse_ubersdr_payload({"instances": "bad"}) == ()
    assert parse_phantomsdr_payload([None, 10, {}]) == ()
    (row,) = parse_phantomsdr_payload([
        {
            "name": "safe",
            "url": "https://example.org",
            "base_frequency": -1,
            "bandwidth": float("nan"),
            "remarks": "x\x00y",
        }
    ])
    assert row.band is None
    assert row.operator_notes == "Remarks: x y"
