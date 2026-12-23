"""Pure validation of Auphonic responses and authenticated request targets."""

from __future__ import annotations

import math

_RESULT_HOST = "auphonic.com"


def credit_number(value: object) -> float | None:
    """A reported nonnegative finite number, or unknown (not zero)."""
    if value is None or isinstance(value, bool) or value == "":
        return None
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number >= 0 else None


def status_number(value: object) -> int:
    """Preserve zero (draft); never coerce malformed numbers into Done."""
    if isinstance(value, bool):
        return -1
    try:
        number: int = int(value)  # type: ignore[call-overload]
    except (TypeError, ValueError, OverflowError):
        return -1
    if isinstance(value, float) and value != number:
        return -1
    return number


def is_result_url(url: str) -> bool:
    """True for an HTTPS address on Auphonic's own host -- the only place
    Quill Converter downloads a result from."""
    from urllib.parse import urlsplit

    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError:
        return False
    return (
        parts.scheme == "https"
        and parts.username is None
        and parts.password is None
        and port in (None, 443)
        and (host == _RESULT_HOST or host.endswith("." + _RESULT_HOST))
    )


def wire_url(url: str) -> str:
    """*url* with its path percent-encoded, as a request line needs it.

    Auphonic's ``download_url`` carries the output file name as it is, spaces
    and all (``.../QUILL pan test.mp3``, seen live 2026-12-22, #2200), which
    ``http.client`` refuses. What is already encoded stays as it is.
    """
    from urllib.parse import quote, urlsplit, urlunsplit

    parts = urlsplit(url)
    path = quote(parts.path, safe="/%:@!$&'()*+,;=~")
    query = quote(parts.query, safe="=&%:/+,;@!$'()*~")
    return urlunsplit((parts.scheme, parts.netloc, path, query, parts.fragment))


def form_errors(errors: object) -> str:
    """Auphonic's ``form_errors`` (``{"field": ["why", ...]}``) as one sentence.

    A refused production body carries its reason only here, with an empty
    ``error_message`` (seen live: ``{"ending": ["Select a valid ending choice.
    txt is not one of the available choices."]}``).
    """
    if not isinstance(errors, dict):
        return ""
    said: list[str] = []
    for field_name, reasons in errors.items():
        items = reasons if isinstance(reasons, list) else [reasons]
        text = " ".join(str(r).strip() for r in items if str(r).strip())
        if text:
            said.append(f"{field_name}: {text}")
    return "; ".join(said)
