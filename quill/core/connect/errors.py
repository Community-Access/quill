"""Every way Perspective Connect can fail, as coded errors.

:attr:`ConnectError.message` is a plain sentence fit to speak; ``str(error)``
adds the QUILL code in brackets (the :class:`~quill.core.error_codes.CodedError`
contract), which belongs in Copy Details and the log, never in speech. The
server's own ``{"error": "..."}`` text is kept in :attr:`ConnectError.detail`
for support; it is not spoken, because it is written for developers.

wx-free.
"""

from __future__ import annotations

from quill.core.error_codes import CodedError

GENERIC_MESSAGE = "Something went wrong with Perspective Connect. Please try again."
NOT_SET_UP_MESSAGE = "Perspective Connect is not set up in this build yet."
SIGNED_OUT_MESSAGE = "Your Perspective Connect sign-in has ended. Sign in again to continue."
OFFLINE_MESSAGE = "Couldn't reach Perspective Connect. Check your connection and try again."
PLAN_MESSAGE = (
    "This workspace needs a Perspective Connect plan before it can be used. "
    "Someone who manages the workspace can subscribe on the Perspective Connect website."
)
FORBIDDEN_MESSAGE = "Perspective Connect did not allow that."
NOT_FOUND_MESSAGE = "That job is no longer there, or it is not yours."
CONFLICT_MESSAGE = "That job has changed since it was last checked. Check your jobs again."
CLAIMED_MESSAGE = "Another device already took that job, so it was skipped."
BUSY_MESSAGE = "Perspective Connect is busy. Wait a minute and try again."
UNAVAILABLE_MESSAGE = "Perspective Connect is not available right now. Try again later."
INSECURE_MESSAGE = "Perspective Connect must be reached over a secure (HTTPS) address."


class ConnectError(CodedError):
    """A Perspective Connect failure with a sentence fit to say."""

    code = "QUILL-CONNECT-API-FAILED"

    def __init__(
        self, message: str = GENERIC_MESSAGE, *, status: int = 0, detail: str = ""
    ) -> None:
        super().__init__(message)
        self.message = message or GENERIC_MESSAGE
        #: The HTTP status, when the failure was an answer from the server.
        self.status = status
        #: The server's own error text, for support; never spoken.
        self.detail = detail


class ConnectNotSetUpError(ConnectError):
    """The build has no client ID for this app."""

    code = "QUILL-CONNECT-SETUP-NO-CLIENT"


class ConnectSignInError(ConnectError):
    """Not signed in, the sign-in ended (``invalid_grant``), or it was refused."""

    code = "QUILL-CONNECT-AUTH-SIGNIN"


class ConnectSignInLocalError(ConnectError):
    """The loopback port for the sign-in redirect could not be opened."""

    code = "QUILL-CONNECT-AUTH-LOCAL"


class ConnectOfflineError(ConnectError):
    """The network dropped, or the service could not be reached."""

    code = "QUILL-CONNECT-NET-OFFLINE"


class ConnectInsecureError(ConnectError):
    """An address that is not HTTPS (plain HTTP is allowed only to this computer)."""

    code = "QUILL-CONNECT-NET-INSECURE"


class ConnectPlanError(ConnectError):
    """402: the workspace needs a paid plan."""

    code = "QUILL-CONNECT-API-PLAN"


class ConnectForbiddenError(ConnectError):
    """403: not allowed, e.g. claiming with another app's sign-in."""

    code = "QUILL-CONNECT-API-FORBIDDEN"


class ConnectNotFoundError(ConnectError):
    """404: the job does not exist or is not visible to this person."""

    code = "QUILL-CONNECT-API-NOT-FOUND"


class ConnectConflictError(ConnectError):
    """409: a stale state (the job is no longer in the state the call needs)."""

    code = "QUILL-CONNECT-API-CONFLICT"


class ConnectAlreadyClaimedError(ConnectConflictError):
    """409 on claim: another device has the job. Skip it; not a failure to report."""

    code = "QUILL-CONNECT-JOB-CLAIMED"


class ConnectBusyError(ConnectError):
    """429: too many requests."""

    code = "QUILL-CONNECT-API-BUSY"


class ConnectUnavailableError(ConnectError):
    """503: the service is temporarily unavailable."""

    code = "QUILL-CONNECT-API-UNAVAILABLE"


class ConnectFileError(ConnectError):
    """A job file could not be read, saved, or is over the size limit."""

    code = "QUILL-CONNECT-FILE-FAILED"


class ConnectCancelled(ConnectError):
    """The person stopped a download or upload."""

    code = "QUILL-CONNECT-FILE-CANCELLED"


def error_for_status(status: int, detail: str = "") -> ConnectError:
    """The coded error for an HTTP error *status* (the API's conventions)."""
    if status == 401:
        return ConnectSignInError(SIGNED_OUT_MESSAGE, status=status, detail=detail)
    if status == 402:
        return ConnectPlanError(PLAN_MESSAGE, status=status, detail=detail)
    if status == 403:
        return ConnectForbiddenError(FORBIDDEN_MESSAGE, status=status, detail=detail)
    if status == 404:
        return ConnectNotFoundError(NOT_FOUND_MESSAGE, status=status, detail=detail)
    if status == 409:
        return ConnectConflictError(CONFLICT_MESSAGE, status=status, detail=detail)
    if status == 429:
        return ConnectBusyError(BUSY_MESSAGE, status=status, detail=detail)
    if status in (502, 503, 504):
        return ConnectUnavailableError(UNAVAILABLE_MESSAGE, status=status, detail=detail)
    return ConnectError(GENERIC_MESSAGE, status=status, detail=detail)


__all__ = [
    "CLAIMED_MESSAGE",
    "GENERIC_MESSAGE",
    "NOT_SET_UP_MESSAGE",
    "OFFLINE_MESSAGE",
    "PLAN_MESSAGE",
    "SIGNED_OUT_MESSAGE",
    "ConnectAlreadyClaimedError",
    "ConnectBusyError",
    "ConnectCancelled",
    "ConnectConflictError",
    "ConnectError",
    "ConnectFileError",
    "ConnectForbiddenError",
    "ConnectInsecureError",
    "ConnectNotFoundError",
    "ConnectNotSetUpError",
    "ConnectOfflineError",
    "ConnectPlanError",
    "ConnectSignInError",
    "ConnectSignInLocalError",
    "ConnectUnavailableError",
    "error_for_status",
]
