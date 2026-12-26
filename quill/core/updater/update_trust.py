"""An app's own update is checked like any QuillVille install, before anything is staged.

Help > Check for Updates in every family app -- QuillVille's own included --
ends in :func:`quill.core.self_update.begin_self_update`, which hands the
download to a helper that runs it (an installer) or swaps it in (a portable
zip) once the app closes. :func:`verified_update` is asked first, with the same
policy as QuillVille's installs (:mod:`.signature_policy`): an installer must
be signed by the app's publisher (:func:`quill.core.quillville.signs.publisher_for`),
and a portable zip is unpacked into the staging folder and every program in it
judged there, before the helper is written. A Beta or Dev build that carries no
signature runs on its digest, as before.

On a refusal the download and the staging folder are deleted, the technical
reason is logged, and :class:`UpdateNotVerifiedError` carries the one sentence
the person hears. wx-free and strict-typed.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from quill.core.self_update import SelfUpdateError
from quill.core.updater import signature_policy

__all__ = ["UpdateNotVerifiedError", "verified_update"]

_log = logging.getLogger(__name__)


class UpdateNotVerifiedError(SelfUpdateError):
    """The download's signature is not the family's: deleted, and nothing staged."""

    code = "QUILL-UPDATE-SELF-UNVERIFIED"


def _publisher() -> str:
    from quill.core.quillville.signs import publisher_for
    from quill.core.self_update import running_app_key

    return publisher_for(running_app_key())


def _built_by_family() -> bool:
    from quill.core.self_update import running_app_key

    return signature_policy.built_by_family(running_app_key())


def verified_update(
    download: Path,
    updates_dir: Path,
    portable: bool,
    exe_path: Path,
    version: str,
    prerelease: bool | None,
) -> Path | None:
    """Check *download*; return the staged folder for a portable update, else None.

    A portable zip is unpacked into ``<updates_dir>/staging`` first and checked
    there, which is what the helper then swaps in.

    *prerelease* None means "read it from *version*" (``3.2.0-beta.1`` is Beta;
    a version that cannot be read is held to Stable's rule).
    """
    from quill.core.self_update import stage_portable_update

    staging = updates_dir / "staging"
    publisher = _publisher()
    pre = signature_policy.is_prerelease_version(version) if prerelease is None else prerelease
    verify = signature_policy.default_verify
    source: Path | None = None
    if portable:
        source = stage_portable_update(download, staging, exe_name=exe_path.name)
        problem = signature_policy.unpacked_problem(
            download,
            staging,
            publisher,
            prerelease=pre,
            verify=verify,
            own_build=_built_by_family(),
        )
    else:
        problem = signature_policy.signature_problem(verify(download), publisher, prerelease=pre)
    if not problem:
        return source
    _log.warning(
        "%s: update %s refused (%s): %s",
        UpdateNotVerifiedError.code,
        version or "?",
        download.name,
        problem,
    )
    if portable:
        shutil.rmtree(staging, ignore_errors=True)
    try:
        download.unlink(missing_ok=True)
    except OSError:
        pass
    name = f"Update {version}" if version else "The update"
    raise UpdateNotVerifiedError(signature_policy.not_verified_sentence(name, "installed", problem))
