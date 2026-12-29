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


def confirmed_phantom_bridge(
    receiver: RemoteReceiver, frequency_mhz: Decimal, mode: str
) -> RemoteReceiver:
    """Construct a single listen request after the operator's public authorization.

    PhantomSDR-Plus real-input Kiwi emulation is opt-in. The operator must have
    explicitly published the exact HTTPS bridge endpoint and permission to
    request this start frequency/mode as a guest. The caller's explicit dialog
    establishes this; directory records must never invoke this function.
    """
    clean = public_https_address(receiver.address)
    if (
        receiver.receiver_type is not ReceiverType.PHANTOM_SDR
        or not clean
        or urlsplit(clean).path
        or receiver.access in (ReceiverAccess.DENIED, ReceiverAccess.LISTEN_ONLY)
        or receiver.source
        not in ("Manual public receiver entry", "Manual operator-confirmed PhantomSDR-Plus bridge")
        or receiver.offline
        or not frequency_mhz.is_finite()
        or not Decimal("0.001") <= frequency_mhz <= Decimal("1000")
        or frequency_mhz != frequency_mhz.quantize(Decimal("0.000001"))
        or mode not in BRIDGE_MODES
    ):
        raise ValueError(
            "A public PhantomSDR-Plus bridge origin and an approved receive "
            "frequency and mode are required."
        )
    return replace(
        receiver,
        address=clean,
        access=ReceiverAccess.UNKNOWN,
        bridge_initial=ReceiverPreset("Initial request", frequency_mhz, mode),
        source="Manual operator-confirmed PhantomSDR-Plus bridge",
    )
