"""One-shot native PhantomSDR-Plus and UberSDR listening via approved Kiwi bridges.

The published bridge returns SND frames but does not acknowledge the applied
frequency: even a real-input bridge can silently refuse requests. Do not infer
confirmation from continued audio; expose no live dial, no scan and no retune.
The initial frequency is an explicit operator-approved request, not a result.
"""

from __future__ import annotations

import contextlib
import socket
import threading
import time
from collections.abc import Iterator
from decimal import Decimal
from urllib.request import getproxies, proxy_bypass

from quill.core.net_public import address_is_public, check_url
from quill.core.radio.hf_dial import mode_profile
from quill.core.radio.receiver_adapter import PreparedReceiver, ReceiverRefused, TuneRequest
from quill.core.radio.receiver_bridge import (
    BRIDGE_MODES,
    confirmed_phantom_bridge,
    confirmed_uber_bridge,
)
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverLiveState,
    ReceiverType,
    RemoteReceiver,
)
from quill.io.fmdx_audio import ReceiverAudioRelay
from quill.io.kiwisdr_audio import KiwiAudioError, KiwiConnection, parse_msg, websocket_connect


class _BridgeConnection(KiwiConnection):
    """Same guest SND framing; no unsupported generator or AGC commands."""

    def _handle(self, frame: bytes) -> None:
        if frame.startswith(b"MSG") and any(
            key in parse_msg(frame)
            for key in ("human_check", "human_challenge", "captcha", "password_required")
        ):
            self.problem = "The bridge requires an access challenge. Use its own website."
            return
        super()._handle(frame)

    def _on_rates(self, items: dict[str, str]) -> None:
        raw = items.get("audio_rate") or items.get("sample_rate") or ""
        try:
            rate = int(float(raw))
        except (ValueError, OverflowError):
            rate = 0
        if not 4000 <= rate <= 48000:
            self.problem = "The bridge's audio sample rate is unsupported."
            return
        self.rate = rate
        if "audio_rate" in items:
            self._send(f"SET AR OK in={self.rate} out=44100")
        if "sample_rate" in items and not self._setup_sent:
            self._setup_sent = True
            self._send(self._mod_command(self._mode, self._freq_khz, self._low, self._high))
            self._send("SET compression=0")


class _UberBridgeConnection(_BridgeConnection):
    """UberSDR Kiwi SND guest path, requiring its explicit positive auth response.

    Upstream: madpsy/ka9q_ubersdr at fefd23875755bf63c26bca393318328b30668870,
    kiwi_websocket.go HandleKiwiWebSocket / handleSetCommand / sendInitMessages /
    applySetMod. Auth emits badp=0; session creation still enforces operator limits.
    applySetMod has no applied-frequency acknowledgement.
    """

    _guest_accepted = False

    def _handle(self, frame: bytes) -> None:
        if frame.startswith(b"MSG"):
            fields = parse_msg(frame)
            if fields.get("badp") == "0":
                self._guest_accepted = True
        elif frame.startswith(b"SND") and not self._setup_sent:
            self.problem = "The UberSDR bridge sent audio before guest setup."
            return
        super()._handle(frame)

    def _on_rates(self, items: dict[str, str]) -> None:
        if not self._guest_accepted:
            self.problem = "The UberSDR bridge did not explicitly accept guest access."
            return
        if "sample_rate" in items and not self._setup_sent:
            self._send("SET ident_user=QUILL%20Radio")
        super()._on_rates(items)


def _open_pinned(
    address: str,
    *,
    mode: str,
    freq_khz: Decimal,
    low_hz: int,
    high_hz: int,
    connection_type: type[_BridgeConnection] = _BridgeConnection,
) -> KiwiConnection:
    """Open just the manually supplied public HTTPS origin, pinning public DNS.

    A configured proxy must not be silently bypassed; this restricted path is
    unavailable behind one because the address cannot be pinned through it.
    """
    parts = check_url(address)
    host = parts.hostname or ""
    port = parts.port or 443
    if parts.scheme != "https" or parts.path or parts.query or parts.fragment:
        raise KiwiAudioError("Use the exact operator-published HTTPS bridge origin.")
    proxies = getproxies()
    if any(proxies.get(key) for key in ("wss", "https", "all")) and not proxy_bypass(host):
        raise KiwiAudioError("The bridge cannot be reached safely through this configured proxy.")
    responses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not responses or not all(address_is_public(str(answer[4][0])) for answer in responses):
        raise KiwiAudioError("The bridge did not resolve exclusively to public addresses.")
    if websocket_connect is None:
        raise KiwiAudioError("The WebSocket audio transport is unavailable.")
    stack = contextlib.ExitStack()
    try:
        pinned = socket.create_connection((str(responses[0][4][0]), port), timeout=15.0)
        stack.callback(pinned.close)
        url = f"wss://{parts.netloc}/{int(time.time())}/SND"
        ws = stack.enter_context(
            websocket_connect(
                url,
                sock=pinned,
                server_hostname=host,
                proxy=None,
                additional_headers={"Origin": address},
                open_timeout=15.0,
                max_size=64 * 1024,
            )
        )
        connection = connection_type(
            ws, mode=mode, freq_khz=freq_khz, low=low_hz, high=high_hz, stack=stack
        )
        connection._handshake(20.0)
        if not connection._setup_sent:
            raise KiwiAudioError("The bridge did not report a usable audio rate or receive setup.")
        connection._thread = threading.Thread(
            target=connection._run, name="receiver-kiwi-bridge", daemon=True
        )
        connection._thread.start()
        return connection
    except BaseException:
        stack.close()
        raise


class PhantomBridgeAdapter:
    receiver_type = ReceiverType.PHANTOM_SDR
    tag = "PhantomSDR-Plus bridge"
    khz_dial = True
    modes = BRIDGE_MODES
    default_mode = "am"
    per_listener = False  # No background probe or scan for an unconfirmed frequency.
    playable = True

    def _validate_request(
        self, receiver: RemoteReceiver, frequency_mhz: Decimal, mode: str
    ) -> None:
        confirmed_phantom_bridge(receiver, frequency_mhz, mode)

    def _connect(
        self, receiver: RemoteReceiver, mode: str, freq_khz: Decimal, low_hz: int, high_hz: int
    ) -> KiwiConnection:
        return _open_pinned(
            receiver.address, mode=mode, freq_khz=freq_khz, low_hz=low_hz, high_hz=high_hz
        )

    def prepare(self, receiver: RemoteReceiver) -> PreparedReceiver:
        preset = receiver.bridge_initial
        if preset is None:
            raise ReceiverRefused("This receiver has no operator-confirmed bridge request.")
        # Do not accept a fabricated/modified plan at the network boundary.
        try:
            self._validate_request(receiver, preset.frequency_mhz, preset.mode)
        except ValueError as error:
            raise ReceiverRefused(str(error)) from error
        profile = mode_profile(preset.mode)
        if profile is None:
            raise ReceiverRefused("This bridge mode is not supported.")
        try:
            connection = self._connect(
                receiver,
                mode=profile.key,
                freq_khz=preset.frequency_mhz * 1000,
                low_hz=profile.low_hz,
                high_hz=profile.high_hz,
            )
        except Exception as error:  # noqa: BLE001 - transport errors are a safe plain refusal
            raise ReceiverRefused(
                "The approved bridge did not open; use its website or try again later."
            ) from error
        opened = False
        lock = threading.Lock()

        def opener(stop: threading.Event) -> Iterator[bytes]:
            nonlocal opened
            with lock:
                if opened:
                    raise KiwiAudioError("Start a new explicit bridge session to reconnect.")
                opened = True
            try:
                yield from connection.chunks(stop)
            finally:
                connection.close()

        relay = ReceiverAudioRelay(opener, content_type="audio/wav", extension="wav")
        try:
            url = relay.start(receiver.address)
        except BaseException:
            connection.close()
            raise
        # No applied frequency can be proven from an audio frame.
        state = ReceiverLiveState(None, "", connection.signal_dbm, None, "", "dBm")
        return PreparedReceiver(
            ReceiverAccess.LISTEN_ONLY,
            state,
            None,
            url,
            relay,
            handle=connection,
            close=connection.close,
        )

    def tune(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver, request: TuneRequest
    ) -> ReceiverLiveState:
        raise ReceiverRefused(
            "This bridge does not confirm frequency changes. Use its own website to tune."
        )

    def read_state(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver
    ) -> ReceiverLiveState | None:
        signal = prepared.handle.signal_dbm if prepared.handle is not None else None
        return ReceiverLiveState(None, "", signal, None, "", "dBm") if signal is not None else None

    def probe(
        self, receiver: RemoteReceiver, request: TuneRequest, stop: threading.Event
    ) -> ReceiverLiveState:
        raise ReceiverRefused("This bridge cannot be probed automatically.")


class UberBridgeAdapter(PhantomBridgeAdapter):
    """Fixed initial native listening on the operator's dedicated Kiwi origin."""

    receiver_type = ReceiverType.UBER_SDR
    tag = "UberSDR Kiwi bridge"

    def _validate_request(
        self, receiver: RemoteReceiver, frequency_mhz: Decimal, mode: str
    ) -> None:
        confirmed_uber_bridge(receiver, frequency_mhz, mode)

    def _connect(
        self, receiver: RemoteReceiver, mode: str, freq_khz: Decimal, low_hz: int, high_hz: int
    ) -> KiwiConnection:
        return _open_pinned(
            receiver.address,
            mode=mode,
            freq_khz=freq_khz,
            low_hz=low_hz,
            high_hz=high_hz,
            connection_type=_UberBridgeConnection,
        )
