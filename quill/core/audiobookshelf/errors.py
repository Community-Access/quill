"""Everything that can go wrong talking to an Audiobookshelf server.

Each failure is its own class so the connect dialog can say the one plain
sentence that fits it (:mod:`.wording`) and put focus on the field to fix.
Every class is coded (GATE-EC).
"""

from __future__ import annotations

from quill.core.error_codes import CodedError

__all__ = [
    "AbsCertificateChangedError",
    "AbsCertificateUntrustedError",
    "AbsError",
    "AbsForbiddenError",
    "AbsNotFoundError",
    "AbsNotServerError",
    "AbsPlainHttpRefusedError",
    "AbsProxyError",
    "AbsRedirectRefusedError",
    "AbsSafeModeError",
    "AbsServerError",
    "AbsTooOldError",
    "AbsUnauthorizedError",
    "AbsUnreachableError",
    "raise_for_status",
]


class AbsError(CodedError):
    """An Audiobookshelf request did not succeed."""

    code = "QUILL-ABS-CLIENT-FAILED"


class AbsSafeModeError(AbsError):
    """Safe Mode is on: no Audiobookshelf request is made."""

    code = "QUILL-ABS-CLIENT-SAFEMODE"


class AbsPlainHttpRefusedError(AbsError):
    """Plain http aimed at a public address."""

    code = "QUILL-ABS-ADDRESS-PLAINHTTP"


class AbsUnreachableError(AbsError):
    """Nothing answered: wrong address or port, the server is off, or no network."""

    code = "QUILL-ABS-CLIENT-UNREACHABLE"

    def __init__(self, message: str = "", *, kind: str = "refused") -> None:
        super().__init__(message)
        #: ``"refused"``, ``"dns"`` (the name did not resolve) or ``"timeout"``.
        self.kind = kind


class AbsNotServerError(AbsError):
    """Something answered, but it is not Audiobookshelf."""

    code = "QUILL-ABS-CLIENT-NOTSERVER"


class AbsUnauthorizedError(AbsError):
    """401: the password or token was not accepted (or has expired)."""

    code = "QUILL-ABS-AUTH-REJECTED"


class AbsForbiddenError(AbsError):
    """403: the account is not allowed to do this, or a proxy refused it."""

    code = "QUILL-ABS-AUTH-FORBIDDEN"


class AbsNotFoundError(AbsError):
    """404: the book, episode or session is not on the server any more."""

    code = "QUILL-ABS-CLIENT-NOTFOUND"


class AbsProxyError(AbsError):
    """502, 503 or 504: a reverse proxy answered, Audiobookshelf did not."""

    code = "QUILL-ABS-PROXY-UNREACHABLE"

    def __init__(self, message: str = "", *, status: int = 502) -> None:
        super().__init__(message)
        self.status = status


class AbsServerError(AbsError):
    """Any other 5xx: Audiobookshelf itself failed."""

    code = "QUILL-ABS-SERVER-FAILED"

    def __init__(self, message: str = "", *, status: int = 500) -> None:
        super().__init__(message)
        self.status = status


class AbsTooOldError(AbsError):
    """The server is older than the API this client speaks."""

    code = "QUILL-ABS-SERVER-TOOOLD"

    def __init__(self, message: str = "", *, version: str = "") -> None:
        super().__init__(message)
        self.version = version


class AbsRedirectRefusedError(AbsError):
    """A redirect to another host, or from https down to http."""

    code = "QUILL-ABS-CLIENT-REDIRECT"

    def __init__(self, message: str = "", *, target: str = "") -> None:
        super().__init__(message)
        #: The host the redirect pointed at.
        self.target = target


class AbsCertificateUntrustedError(AbsError):
    """The certificate does not verify, and none has been pinned for this server."""

    code = "QUILL-ABS-TLS-UNTRUSTED"


class AbsCertificateChangedError(AbsError):
    """A pinned server now presents a different certificate."""

    code = "QUILL-ABS-TLS-CHANGED"


def raise_for_status(status: int, *, not_found_means_not_server: bool = False) -> None:
    """Raise the class that fits an HTTP *status*; nothing for a 2xx."""
    if 200 <= status < 300:
        return
    if status == 401:
        raise AbsUnauthorizedError("401")
    if status == 403:
        raise AbsForbiddenError("403")
    if status == 404:
        if not_found_means_not_server:
            raise AbsNotServerError("404")
        raise AbsNotFoundError("404")
    if status in (502, 503, 504):
        raise AbsProxyError(str(status), status=status)
    if status >= 500:
        raise AbsServerError(str(status), status=status)
    raise AbsNotServerError(str(status))
