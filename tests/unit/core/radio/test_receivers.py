"""Receiver discovery, access, cache, and tuning policy tests."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverBand,
    ReceiverCache,
    ReceiverType,
    RemoteReceiver,
    cache_age_text,
    filter_receivers,
    normalize_receivers,
    parse_fmdx_payload,
    parse_frequency,
    parse_kiwi_payload,
    preview_tuning,
)


def _receiver(
    name: str = "South Mountain",
    address: str = "https://example.org/",
    access: ReceiverAccess = ReceiverAccess.UNKNOWN,
) -> RemoteReceiver:
    return RemoteReceiver(
        identity=address,
        name=name,
        location="Phoenix",
        country="United States",
        receiver_type=ReceiverType.FM_DX,
        address=address,
        website=address,
        source="FM-DX server directory",
        access=access,
    )


def test_frequency_accepts_mhz_and_khz_and_rejects_bad_values() -> None:
    assert parse_frequency("88.1 MHz") == Decimal("88.1")
    assert parse_frequency("7100 kHz") == Decimal("7.1")
    assert parse_frequency("7100000 Hz") == Decimal("7.1")
    assert parse_frequency("not a frequency") is None
    assert parse_frequency("7100.0001 kHz") is None
    assert parse_frequency("Infinity") is None
    assert parse_frequency("NaN") is None
    assert parse_frequency("1e99999999 MHz") is None


def test_unknown_permission_never_allows_tuning() -> None:
    preview = preview_tuning(_receiver(), Decimal("88.1"))
    assert not preview.can_apply
    assert "unknown" in preview.reason.lower()
    assert preview_tuning(
        _receiver(access=ReceiverAccess.LISTEN_ONLY),
        Decimal("88.1"),
    ).reason


def test_range_and_mode_are_advertised_not_guessed() -> None:
    receiver = RemoteReceiver(
        identity="https://kiwi.example/",
        name="Kiwi",
        location="Dublin",
        country="Ireland",
        receiver_type=ReceiverType.KIWI_SDR,
        address="https://kiwi.example/",
        website="https://kiwi.example/",
        source="AetherSDR",
        access=ReceiverAccess.ALLOWED,
        band=ReceiverBand(Decimal("0.001"), Decimal("30"), ("AM", "USB")),
    )
    assert preview_tuning(receiver, Decimal("7.100"), mode="USB").can_apply
    assert not preview_tuning(receiver, Decimal("31"), mode="USB").can_apply
    assert not preview_tuning(receiver, Decimal("7.100"), mode="FM").can_apply


def test_directory_filter_and_normalize_preserve_distinct_addresses() -> None:
    one = _receiver("South Mountain", "https://one.example/")
    duplicate = _receiver("South Mountain alternate label", "https://one.example/")
    two = _receiver("South Mountain annex", "https://two.example/")
    normalized = normalize_receivers([one, duplicate, two])
    assert len(normalized) == 2
    found = filter_receivers(
        normalized,
        query="South Mountain",
        country="United States",
    )
    assert [item.name for item in found] == [
        "South Mountain",
        "South Mountain annex",
    ]


def test_fmdx_and_kiwi_payload_parsers() -> None:
    fm = parse_fmdx_payload({
        "dataset": [
            {
                "status": 1,
                "name": "Tucson",
                "city": "Tucson",
                "country": "US",
                "countryName": "United States",
                "url": "https://fm.example/",
            },
            {"status": 0, "name": "Hidden", "url": "https://hidden.example/"},
        ]
    })
    assert len(fm) == 1
    assert fm[0].receiver_type is ReceiverType.FM_DX

    kiwi = parse_kiwi_payload({
        "schema": 1,
        "receivers": [
            {
                "ext_api": 1,
                "offline": False,
                "flagged": False,
                "status": "active",
                "name": "Dublin Kiwi",
                "loc": "Dublin",
                "url": "https://kiwi.example/",
                "bands": [1000, 30000000],
            },
        ],
    })
    assert len(kiwi) == 1
    assert kiwi[0].band is not None
    assert kiwi[0].band.minimum_mhz == Decimal("0.001")


def test_kiwi_listed_from_zero_hz_is_kept_with_the_dial_starting_at_1_khz() -> None:
    # 685 of the 814 Kiwis in the live AetherSDR directory (2026-12-22) list
    # their range as [0, 30000000].  Rejecting a 0 Hz lower edge left Radio's
    # KiwiSDR list empty against the real feed.
    row = {
        "ext_api": 4,
        "offline": False,
        "flagged": False,
        "status": "active",
        "name": "Zero Kiwi",
        "loc": "Niendorf",
        "url": "https://kiwi.example:443",
    }
    kept = parse_kiwi_payload({"schema": 1, "receivers": [{**row, "bands": [0, 30000000]}]})
    assert len(kept) == 1
    assert kept[0].band is not None
    assert kept[0].band.minimum_mhz == Decimal("0.001")
    assert kept[0].band.maximum_mhz == Decimal("30")
    for bad in ([-1, 30000000], [0, 0], [0, 500]):
        assert parse_kiwi_payload({"schema": 1, "receivers": [{**row, "bands": bad}]}) == ()


def test_cache_age_is_honest() -> None:
    now = datetime.now(UTC)
    cache = ReceiverCache(fetched_at=now - timedelta(minutes=45), failed_sources=("KiwiSDR",))
    assert "45 minutes" in cache_age_text(cache, now)
    assert "45 minutes" in cache_age_text(cache, now)
