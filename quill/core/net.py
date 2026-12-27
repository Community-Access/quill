"""One certificate check for every secure connection QUILL and its apps make.

Every outbound HTTPS request verifies the server's certificate the way Windows
does: against the operating-system certificate store, through ``truststore``.
That store includes the roots an organization or an antivirus product has
installed, and Windows fetches missing intermediates, so a site that opens in
Edge opens here and a site Edge refuses is refused here too.

The rule, per library
---------------------

``urllib`` (``urlopen``, ``build_opener``, ``HTTPSHandler``)
    Pass ``context=verified_ssl_context()``, or ``context=context_for(url)``
    when the same code also talks plain HTTP to a loopback or LAN service
    (Ollama, a local engine). Never build a context of your own.

``requests``, ``urllib3``, ``httpx``, ``websocket-client``
    Rely on :func:`configure_ssl_trust`. ``truststore.inject_into_ssl()``
    replaces ``ssl.SSLContext`` process-wide, so the default context those
    libraries build is already the system-store one. Never switch their
    verification off (``verify`` or ``cert_reqs``); the gate rejects both.

Media engines (mpv, ffmpeg, VLC) and yt-dlp's own downloader
    Out of Python's TLS: they do their own certificate checks and are not
    routed through here.

Every app entry point arranges :func:`configure_ssl_trust` before its first
network callback. Windowed apps defer the import and certificate-store setup
until their first window is constructed; headless commands run it
synchronously before they can touch the network.
``tests/unit/core/test_tls_one_check.py`` fails the build on a context built
anywhere else, on any switch that turns verification off, and on a urllib
call in a module that never reaches this one.

When a certificate genuinely does not verify, :func:`certificate_problem`
turns the error into the one sentence every app says about it.
"""

from __future__ import annotations

import socket
import ssl
import threading
import urllib.error
from typing import Any

__all__ = [
    "CERTIFICATE_SENTENCE",
    "certificate_fingerprint",
    "certificate_problem",
    "configure_ssl_trust",
    "context_for",
    "fetch_server_certificate",
    "http_ssl_context",
    "is_certificate_failure",
    "pinned_ssl_context",
    "ssl_trust_configured",
    "verified_ssl_context",
]

_SSL_TRUST_CONFIGURED = False
_SSL_TRUST_LOCK = threading.Lock()

#: The standard library's own context class, captured before
#: :func:`configure_ssl_trust` swaps ``ssl.SSLContext`` for truststore's. Only
#: :func:`pinned_ssl_context` uses it: a certificate the listener pinned must be
#: checked against that one certificate, not against the Windows store
#: (truststore verifies with the operating system and ignores loaded anchors).
_STDLIB_CONTEXT_CLASS: type[ssl.SSLContext] = ssl.SSLContext

#: The one sentence for a certificate that does not verify, in every app.
CERTIFICATE_SENTENCE = (
    "The site's security certificate could not be verified. Check this device's date and time, "
    "install system updates, or ask your network administrator whether security software "
    "inspects secure connections."
)

_CERTIFICATE_MARKERS = ("certificate verify failed", "certificate_verify_failed")


def configure_ssl_trust() -> None:
    """Use the operating system certificate store for app-wide HTTPS."""
    global _SSL_TRUST_CONFIGURED
    with _SSL_TRUST_LOCK:
        if _SSL_TRUST_CONFIGURED:
            return
        import truststore

        truststore.inject_into_ssl()
        _SSL_TRUST_CONFIGURED = True


def ssl_trust_configured() -> bool:
    """Whether the application installed truststore's SSL integration."""
    return _SSL_TRUST_CONFIGURED


#: Errors during a handshake that mean "this address, not this site": the
#: next address of the same name is worth a try. A certificate that does not
#: verify is never one of them -- it is the same name everywhere.
_ADDRESS_ERRORS: tuple[type[BaseException], ...] = (
    ConnectionResetError,
    ConnectionAbortedError,
    ssl.SSLEOFError,
    TimeoutError,
)
#: The most addresses of one name a handshake tries, the first included.
MAX_ADDRESS_ATTEMPTS = 4

_FAMILY_CLASS: type[ssl.SSLContext] | None = None


def _interleaved(addresses: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """IPv6 and IPv4 alternately (RFC 8305), so one bad family is not tried
    over and over before the other gets a turn."""
    six = [a for a in addresses if a[0] == socket.AF_INET6]
    four = [a for a in addresses if a[0] != socket.AF_INET6]
    out: list[tuple[int, str]] = []
    while six or four:
        if six:
            out.append(six.pop(0))
        if four:
            out.append(four.pop(0))
    return out


def _family_context_class() -> type[ssl.SSLContext]:
    """truststore's context, with the three things a browser does that a bare
    ``http.client`` handshake does not (C:\\root\\podcastfix.md items 1-4).

    1. **The name in lower case.** Host names ignore case, but ``http.client``
       sends the server name exactly as the link spells it, and some servers
       refuse a mixed-case one with a TLS "internal error":
       ``https://www.EyesOnSuccess.net/feed`` failed in QUILL Cast while curl
       and every browser read it.
    2. **ALPN ``http/1.1``** (see :func:`http_ssl_context`): WordPress.com's bot
       check answers a handshake that names no protocol with a 403 page.
    3. **The next address when one resets.** A name with several addresses
       (CloudFront, and every IPv6-and-IPv4 host) can have one that resets the
       handshake: here CloudFront's IPv6 route reset about one in two, and
       ``socket.create_connection`` moves on only when the *connection* fails,
       never when the handshake after it does. So the handshake itself tries the
       name's other addresses. Only when the socket it was given is connected
       to one of that name's own addresses: through a proxy, or on a connection
       pinned to checked addresses (:mod:`quill.core.net_public`), it never
       goes anywhere else.
    """
    global _FAMILY_CLASS
    if _FAMILY_CLASS is not None:
        return _FAMILY_CLASS
    import truststore

    class FamilySSLContext(truststore.SSLContext):  # type: ignore[misc]
        #: False on a connection that must stay on the addresses it was given.
        address_fallback = True

        def wrap_socket(  # type: ignore[override]
            self,
            sock: socket.socket,
            server_side: bool = False,
            do_handshake_on_connect: bool = True,
            suppress_ragged_eofs: bool = True,
            server_hostname: str | None = None,
            session: ssl.SSLSession | None = None,
        ) -> ssl.SSLSocket:
            name = server_hostname.lower() if isinstance(server_hostname, str) else None
            options: dict[str, Any] = {
                "server_side": server_side,
                "do_handshake_on_connect": do_handshake_on_connect,
                "suppress_ragged_eofs": suppress_ragged_eofs,
                "session": session,
            }
            try:
                peer = sock.getpeername()
                timeout = sock.gettimeout()
            except OSError:
                peer, timeout = None, None
            try:
                return super().wrap_socket(sock, server_hostname=name, **options)  # type: ignore[no-any-return]
            except ssl.SSLCertVerificationError:
                raise
            except _ADDRESS_ERRORS as error:
                if (
                    server_side
                    or not self.address_fallback
                    or not do_handshake_on_connect
                    or not name
                    or not isinstance(peer, tuple)
                ):
                    raise
                return self._next_address(name, peer, timeout, error, options)

        def _next_address(
            self,
            name: str,
            peer: tuple[object, ...],
            timeout: float | None,
            error: BaseException,
            options: dict[str, Any],
        ) -> ssl.SSLSocket:
            host, port = str(peer[0]), int(str(peer[1]))
            try:
                infos = socket.getaddrinfo(name, port, type=socket.SOCK_STREAM)
            except OSError:
                raise error from None
            listed = [(int(i[0]), str(i[4][0])) for i in infos]
            if host not in {address for _family, address in listed}:
                raise error  # a proxy or a pinned address: never go elsewhere
            others = [a for a in _interleaved(listed) if a[1] != host]
            seen: set[str] = set()
            for family, address in others[: MAX_ADDRESS_ATTEMPTS - 1]:
                if address in seen:
                    continue
                seen.add(address)
                raw = socket.socket(family, socket.SOCK_STREAM)
                try:
                    raw.settimeout(timeout)
                    raw.connect((address, port))
                    return super().wrap_socket(raw, server_hostname=name, **options)  # type: ignore[no-any-return]
                except ssl.SSLCertVerificationError:
                    raw.close()
                    raise
                except OSError:
                    raw.close()
            raise error

        def wrap_bio(  # type: ignore[override]
            self,
            incoming: ssl.MemoryBIO,
            outgoing: ssl.MemoryBIO,
            server_side: bool = False,
            server_hostname: str | None = None,
            session: ssl.SSLSession | None = None,
        ) -> ssl.SSLObject:
            name = server_hostname.lower() if isinstance(server_hostname, str) else None
            return super().wrap_bio(  # type: ignore[no-any-return]
                incoming, outgoing, server_side=server_side, server_hostname=name, session=session
            )

    _FAMILY_CLASS = FamilySSLContext
    return FamilySSLContext


def verified_ssl_context() -> ssl.SSLContext:
    """Return a native-store SSL context that always verifies certificates.

    The operating-system store can include organization-managed roots and
    retrieve missing intermediates. Certificate and hostname verification
    remain enabled. The context also handshakes the way a browser does:
    the server name in lower case, ALPN ``http/1.1``, and the name's next
    address when one resets the handshake (:func:`_family_context_class`).
    Every caller speaks HTTP/1.1 or a WebSocket upgraded from it, which is
    what makes ALPN ``http/1.1`` right for all of them; a client that wants
    HTTP/2 (httpx) sets its own protocols on the context, which replaces these.
    """
    context = _family_context_class()(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    context.set_alpn_protocols(["http/1.1"])
    return context


def http_ssl_context() -> ssl.SSLContext:
    """:func:`verified_ssl_context`, named for the HTTP/1.1 callers that asked
    for ALPN before every context had it (WordPress.com's bot check answers a
    handshake with no ALPN with a "Checking your browser" page and a 403:
    iaccessibility.net's podcast feeds failed in QUILL Cast that way)."""
    return verified_ssl_context()


def context_for(url: str) -> ssl.SSLContext | None:
    """The verified context for an ``https`` URL, ``None`` for anything else.

    For code that reaches both cloud services and a plain-HTTP local one; an
    HTTPS address always gets the verifying context, never none.
    """
    return verified_ssl_context() if url.strip().lower().startswith("https:") else None


def pinned_ssl_context(certificate_pem: str) -> ssl.SSLContext:
    """A context that trusts exactly one certificate: the one the listener pinned.

    For a home server with a self-signed or private-CA certificate, reached
    from outside (Quill Radio's Audiobookshelf servers). Verification stays
    fully on -- ``CERT_REQUIRED`` and the host name checked against the
    certificate -- but the only trust anchor is the pinned certificate, so a
    different certificate, even one a public CA signed, is refused. This is
    trust on first use, like the SSH host-key rule, never "ignore errors".
    """
    import _ssl

    context = _STDLIB_CONTEXT_CLASS(ssl.PROTOCOL_TLS_CLIENT)
    # Through the C base's own descriptor: once truststore is injected, the
    # stdlib class's Python setter recurses (it names ``ssl.SSLContext``,
    # which is then truststore's). PROTOCOL_TLS_CLIENT already requires a
    # certificate and checks the host name; these say so explicitly.
    _ssl._SSLContext.verify_mode.__set__(context, ssl.CERT_REQUIRED)  # type: ignore[attr-defined]
    context.check_hostname = True
    context.load_verify_locations(cadata=certificate_pem)
    context.set_alpn_protocols(["http/1.1"])
    return context


def fetch_server_certificate(host: str, port: int, *, timeout: float = 15.0) -> str:
    """The certificate *host* presents, as PEM, for the listener to inspect.

    Nothing is sent but the handshake: no request, no credential. The caller
    shows the fingerprint (:func:`certificate_fingerprint`) and pins it only
    when the listener says to.
    """
    return ssl.get_server_certificate((host, int(port)), timeout=timeout)


def certificate_fingerprint(certificate_pem: str) -> str:
    """The SHA-256 fingerprint of a PEM certificate: ``AB:CD:...`` (pure)."""
    import hashlib

    digest = hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate_pem)).hexdigest().upper()
    return ":".join(digest[i : i + 2] for i in range(0, len(digest), 2))


def _links(error: BaseException) -> list[BaseException]:
    """*error* and every error inside it, without loops.

    Follows ``__cause__``/``__context__``, ``URLError.reason``, a ``reason``
    attribute (urllib3's ``MaxRetryError``) and exception ``args`` (how
    ``requests.exceptions.SSLError`` carries what urllib3 raised).
    """
    seen: list[BaseException] = []
    pending: list[BaseException] = [error]
    while pending:
        current = pending.pop(0)
        if any(current is known for known in seen):
            continue
        seen.append(current)
        inner: list[object] = [current.__cause__, current.__context__]
        inner.append(getattr(current, "reason", None))
        inner.extend(current.args)
        pending.extend(item for item in inner if isinstance(item, BaseException))
    return seen


def is_certificate_failure(error: BaseException) -> bool:
    """Whether *error* is, or wraps, a certificate that did not verify."""
    for link in _links(error):
        if isinstance(link, ssl.SSLCertVerificationError):
            return True
        if isinstance(link, (ssl.SSLError, urllib.error.URLError, OSError)) or (
            type(link).__name__ in {"SSLError", "MaxRetryError", "ConnectError"}
        ):
            text = str(link).lower()
            if any(marker in text for marker in _CERTIFICATE_MARKERS):
                return True
    return False


def certificate_problem(error: BaseException) -> str | None:
    """The one plain sentence for a bad certificate, or ``None`` if it is not one."""
    return CERTIFICATE_SENTENCE if is_certificate_failure(error) else None
