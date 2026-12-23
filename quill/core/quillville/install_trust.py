"""Whether a downloaded installer may run: Windows says who signed it.

``qv.md`` section 3: QuillVille re-checks "the signature is valid after
download". :func:`quill.core.quillville.actions.install_app` downloads an
installer through the updater (HTTPS, trusted hosts, the published SHA-256),
then -- before running it -- asks Windows whether its Authenticode signature is
valid and who signed it (:mod:`quill.platform.windows.authenticode`, through
``WinVerifyTrust``). The signer must be the one the signs name for the app
(:func:`quill.core.quillville.signs.publisher_for`: the subject the feed
names, else the family's own).

Anything else is refused with one sentence (:func:`not_verified_sentence`) --
"QUILL Scan was not installed: the download could not be verified. Nothing on
your computer was changed." -- and the download is deleted.

**The one exception** is a Beta or Dev build that carries no signature at all:
those are never Authenticode-signed (``scripts/code_signing.py``,
``signing_refused``), so their published digest is their check. A signature
such a build does carry must still be valid and the family's.

A portable ``.zip`` has no Authenticode signature of its own; its digest is its
check, as before.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from quill.platform.windows.authenticode import SignatureCheck

__all__ = [
    "Verifier",
    "default_publisher_for",
    "default_verify",
    "installer_problem",
    "not_verified_sentence",
    "signature_problem",
]

#: ``(path) -> SignatureCheck``: Windows' answer, injectable so tests sign nothing.
Verifier = Callable[[Path], "SignatureCheck"]


class _Release(Protocol):
    @property
    def prerelease(self) -> bool: ...


def default_verify(path: Path) -> SignatureCheck:
    """Windows' own answer about *path* (never raises)."""
    from quill.platform.windows.authenticode import check_signature

    return check_signature(path)


def default_publisher_for(app_key: str) -> str:
    """Who *app_key*'s installer must be signed by, from the signs this build saw."""
    from quill.core.quillville.signs import publisher_for

    return publisher_for(app_key)


def signature_problem(check: SignatureCheck, publisher: str, *, prerelease: bool) -> str:
    """Why an installer with this signature may not run; "" when it may."""
    if check.signed_by(publisher):
        return ""
    if check.status == "unsigned" and prerelease:
        return ""  # a Beta or Dev build is never signed; its digest was checked
    if check.status == "valid":
        return f"signed by {check.signer or 'an unnamed signer'}, not {publisher}"
    return f"Authenticode {check.status}" + (f": {check.detail}" if check.detail else "")


def installer_problem(
    verify: Verifier | None,
    publisher_for: Callable[[str], str],
    app_key: str,
    path: Path,
    release: _Release,
) -> str:
    """Why the downloaded installer at *path* may not run; "" when it may.

    *verify* is None for a portable zip, which is not asked (its digest is its check).
    """
    if verify is None:
        return ""
    return signature_problem(verify(path), publisher_for(app_key), prerelease=release.prerelease)


def not_verified_sentence(name: str, verb: str) -> str:
    """The one sentence a refused installer says (``qv.md``)."""
    return (
        f"{name} was not {verb}: the download could not be verified. "
        "Nothing on your computer was changed."
    )
