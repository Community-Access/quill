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

A portable ``.zip`` has no Authenticode signature of its own, so it is unpacked
into a staging folder beside the download and every program in it is asked
the same question before anything is put in place
(:func:`quill.core.updater.signature_policy.programs_problem`, which has the
rule file by file). An app released from a repository of its own
(``AppEntry.release_repo``) is judged with ``own_build=False``: its libraries
may carry their makers' signatures, or none, and a broken one is still refused.

The policy itself is :mod:`quill.core.updater.signature_policy`, shared with
every app's own Check for Updates; this module is QuillVille's door to it.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from quill.core.updater import signature_policy
from quill.core.updater.signature_policy import (
    Verifier,
    default_verify,
    not_verified_sentence,
    signature_problem,
)

__all__ = [
    "Verifier",
    "default_publisher_for",
    "default_verify",
    "download_problem",
    "installer_problem",
    "not_verified_sentence",
    "signature_problem",
]


class _Release(Protocol):
    @property
    def prerelease(self) -> bool: ...


class _Environment(Protocol):
    @property
    def verify_signature(self) -> Verifier: ...
    @property
    def publisher_for(self) -> Callable[[str], str]: ...


def default_publisher_for(app_key: str) -> str:
    """Who *app_key*'s installer must be signed by, from the signs this build saw."""
    from quill.core.quillville.signs import publisher_for

    return publisher_for(app_key)


def installer_problem(
    verify: Verifier,
    publisher_for: Callable[[str], str],
    app_key: str,
    path: Path,
    release: _Release,
    *,
    own_build: bool = True,
) -> str:
    """Why the download at *path* may not run or be unpacked; "" when it may.

    An installer is asked for its signature; a portable ``.zip``'s programs are
    unpacked into a staging folder beside it and each is asked, and the staging
    folder is removed again either way.
    """
    return signature_policy.download_problem(
        path,
        publisher_for(app_key),
        prerelease=release.prerelease,
        verify=verify,
        own_build=own_build,
    )


def download_problem(
    env: _Environment, app_key: str, path: Path, release: _Release, *, own_build: bool = True
) -> str:
    """:func:`installer_problem` with the action environment's own verifier."""
    return installer_problem(
        env.verify_signature, env.publisher_for, app_key, path, release, own_build=own_build
    )
