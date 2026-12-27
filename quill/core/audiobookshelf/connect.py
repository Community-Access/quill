"""Connecting a server: the check the connect dialog runs, and its certificate step.

Split from :mod:`.client` (GATE-11). :func:`probe` answers "does this address,
with these credentials, reach an Audiobookshelf server, and what is on it?";
:func:`fetch_certificate` reads a certificate Windows does not recognize so
the listener can decide whether to trust it; :func:`resolves_privately` is the
split-horizon DNS question plain http asks.

wx-free, strict-typed.
"""

from __future__ import annotations

import socket
import ssl
from dataclasses import dataclass

from quill.core.audiobookshelf.address import ServerAddress
from quill.core.audiobookshelf.client import (
    CONNECT_TIMEOUT_SECONDS,
    Credentials,
    ServerClient,
)
from quill.core.audiobookshelf.errors import AbsSafeModeError, AbsUnreachableError
from quill.core.audiobookshelf.models import Library, ServerInfo
from quill.core.net import certificate_fingerprint, fetch_server_certificate

__all__ = [
    "CertificateInfo",
    "ConnectResult",
    "describe_certificate",
    "fetch_certificate",
    "probe",
    "resolves_privately",
]


@dataclass(frozen=True, slots=True)
class CertificateInfo:
    """A certificate the listener is asked to trust, described as text."""

    pem: str
    fingerprint: str
    subject: str = ""
    issuer: str = ""
    expires: str = ""
    self_signed: bool = False
    expired: bool = False

    @property
    def fingerprint_tail(self) -> str:
        """The last four pairs, spaced: the part a listener can check by ear."""
        return " ".join(self.fingerprint.split(":")[-4:])


@dataclass(frozen=True, slots=True)
class ConnectResult:
    """What a successful connection check learned."""

    address: ServerAddress
    info: ServerInfo
    credentials: Credentials
    libraries: tuple[Library, ...]
    #: True when an http address was moved to https on the same host.
    upgraded_to_https: bool = False


def probe(
    address: ServerAddress,
    *,
    username: str = "",
    password: str = "",
    token: str = "",
    pinned_pem: str = "",
    safe_mode: bool = False,
    client_name: str = "",
) -> ConnectResult:
    """The connect dialog's check: answer, sign in, count libraries.

    Raises the :mod:`.errors` class that fits; the dialog turns it into one
    sentence (:func:`quill.core.audiobookshelf.wording.connect_failure`).
    """
    client = ServerClient(
        address,
        credentials=Credentials(token.strip()) if token.strip() else None,
        pinned_pem=pinned_pem,
        safe_mode=safe_mode,
        timeout=CONNECT_TIMEOUT_SECONDS,
    )
    if client_name:
        client.client_name = client_name
    original_scheme = address.scheme
    client.ping()
    if token.strip():
        info = client.authorize()
    else:
        info = client.login(username, password)
    libraries = tuple(client.libraries())
    assert client.credentials is not None  # login or the pasted token set it
    return ConnectResult(
        address=client.address,
        info=info,
        credentials=client.credentials,
        libraries=libraries,
        upgraded_to_https=original_scheme == "http" and client.address.scheme == "https",
    )


def resolves_privately(host: str, port: int) -> bool:
    """Whether every address *host* resolves to is on the listener's own network.

    For plain http to a name the name rules cannot place -- split-horizon home
    DNS, where ``abs.example.org`` means 192.168.1.20 at home. Asked only when
    the listener presses Connect, and only for plain http; one DNS lookup, no
    request. An answer that mixes private and public addresses is public.
    """
    from quill.core.audiobookshelf.address import host_is_private

    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError:
        return False
    found = {str(info[4][0]) for info in infos}
    return bool(found) and all(host_is_private(address) for address in found)


def fetch_certificate(
    address: ServerAddress, *, safe_mode: bool = False, timeout: float = CONNECT_TIMEOUT_SECONDS
) -> CertificateInfo:
    """The certificate *address* presents, for the listener to decide on.

    Only the TLS handshake: no request and no credential is sent. Refused in
    Safe Mode like every other call here.
    """
    if safe_mode:
        raise AbsSafeModeError("Audiobookshelf is turned off in Safe Mode.")
    try:
        pem = fetch_server_certificate(address.host, address.port, timeout=timeout)
    except (OSError, ssl.SSLError, ValueError) as error:
        raise AbsUnreachableError(address.host) from error
    return describe_certificate(pem)


def describe_certificate(pem: str) -> CertificateInfo:
    """Subject, issuer, expiry and fingerprint of a PEM certificate (pure)."""
    fingerprint = certificate_fingerprint(pem)
    subject = issuer = expires = ""
    self_signed = expired = False
    try:
        import datetime

        from cryptography import x509
        from cryptography.x509.oid import NameOID

        cert = x509.load_pem_x509_certificate(pem.encode("ascii"))

        def _name(name: x509.Name) -> str:
            found = name.get_attributes_for_oid(NameOID.COMMON_NAME)
            return str(found[0].value) if found else name.rfc4514_string()

        subject = _name(cert.subject)
        issuer = _name(cert.issuer)
        self_signed = cert.subject == cert.issuer
        ends = cert.not_valid_after_utc
        expires = f"{ends.day} {ends:%B %Y}"
        expired = ends < datetime.datetime.now(datetime.UTC)
    except Exception:  # noqa: BLE001 - a description is a courtesy; the fingerprint is the fact
        pass
    return CertificateInfo(
        pem=pem,
        fingerprint=fingerprint,
        subject=subject,
        issuer=issuer,
        expires=expires,
        self_signed=self_signed,
        expired=expired,
    )
