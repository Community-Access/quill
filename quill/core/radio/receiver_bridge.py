"""Session-only operator-confirmed bridge requests; never infer a protocol from listings."""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal
from urllib.parse import urlsplit

from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverPreset,
    ReceiverType,
    RemoteReceiver,
    public_https_address,
)

BRIDGE_MODES = ("AM", "USB", "LSB", "NBFM")


def _confirmed_bridge(
    receiver: RemoteReceiver,
    frequency_mhz: Decimal,
    mode: str,
    *,
    receiver_type: ReceiverType,
    provider: str,
) -> RemoteReceiver:
    """Construct a request only for an exact, operator-published guest origin."""
    clean = public_https_address(receiver.address)
    if (
        receiver.receiver_type is not receiver_type
        or not clean
        or urlsplit(clean).path
        or receiver.access in (ReceiverAccess.DENIED, ReceiverAccess.LISTEN_ONLY)
        or receiver.source
        not in ("Manual public receiver entry", f"Manual operator-confirmed {provider} bridge")
        or receiver.offline
        or not frequency_mhz.is_finite()
        or not Decimal("0.001") <= frequency_mhz <= Decimal("1000")
        or frequency_mhz != frequency_mhz.quantize(Decimal("0.000001"))
        or mode not in BRIDGE_MODES
    ):
        raise ValueError(
            f"A public {provider} bridge origin and an approved receive "
            "frequency and mode are required."
        )
    return replace(
        receiver,
        address=clean,
        access=ReceiverAccess.UNKNOWN,
        bridge_initial=ReceiverPreset("Initial request", frequency_mhz, mode),
        source=f"Manual operator-confirmed {provider} bridge",
    )


def confirmed_phantom_bridge(
    receiver: RemoteReceiver, frequency_mhz: Decimal, mode: str
) -> RemoteReceiver:
    """The operator must publish an enabled real-input PhantomSDR-Plus Kiwi origin."""
    return _confirmed_bridge(
        receiver,
        frequency_mhz,
        mode,
        receiver_type=ReceiverType.PHANTOM_SDR,
        provider="PhantomSDR-Plus",
    )


def confirmed_uber_bridge(
    receiver: RemoteReceiver, frequency_mhz: Decimal, mode: str
) -> RemoteReceiver:
    """The operator must publish a dedicated guest-accessible UberSDR Kiwi origin."""
    return _confirmed_bridge(
        receiver,
        frequency_mhz,
        mode,
        receiver_type=ReceiverType.UBER_SDR,
        provider="UberSDR",
    )
