"""Whether a downloaded family build may run: its Authenticode signatures, judged once.

Every downloaded family file that is about to run passes through here first:
QuillVille's installs and updates of an app (:mod:`quill.core.quillville.actions`),
every app's own Check for Updates (:func:`quill.core.self_update.begin_self_update`,
QuillVille's included) and a sibling fetched from another app
(:mod:`quill.core.companion_install`). Each has already checked the file's
SHA-256 against the published digest; this is the second question, put to
Windows itself (:mod:`quill.platform.windows.authenticode`): is it signed, and
by whom?

**An installer** (``.exe``, ``.msi``) must carry a valid signature by the
app's publisher (:func:`signature_problem`).

**A portable zip** has no signature of its own, so every program in it
(:func:`zip_programs`: an ``.exe``, a ``.dll``, or any other PE image) is
unpacked into a staging folder and asked (:func:`programs_problem`), before
anything is put in place or launched. The rule matches what the signer
signs (``scripts/code_signing.py``) exactly, so a genuine Stable zip passes and
a tampered one does not:

* every ``.exe`` and ``.dll`` (:data:`SIGNED_SUFFIXES`, the signer's
  ``DEFAULT_SIGN_PATTERNS``) is signed by the publisher -- the signer re-signs
  every one of them, a vendor's DLL included. A ``.dll`` still carrying
  Microsoft's own signature (:data:`RUNTIME_SIGNERS`: a Visual C++ runtime
  left as Microsoft shipped it) is accepted too;
* under ``tools/copilot``, ``tools/codex`` and ``tools/nodejs``
  (:data:`VENDOR_SIGNED_TOOL_DIRS`, the signer's own list) the signer never
  re-signs, so an ``.exe`` or ``.dll`` there needs a valid signature by its
  maker, whoever that is;
* any other program file (a CPython ``.pyd``, a ``.node``) is not signed by
  the signer: unsigned is expected, and a signature it does carry (the Python
  Software Foundation's, Intel's) must be valid. The zip's digest is what ties
  those bytes to the release;
* at least one ``.exe`` is the publisher's.

**An app released from its own repository** (``own_build=False``: an
:data:`quill.core.release_catalog_external.EXTERNAL_BY_KEY` app, a catalogue
entry with a ``release_repo``) is built by a signer that signs its own
launcher and leaves the libraries beside it as their makers shipped them: the
Visual C++ runtime, the Python Software Foundation's DLLs, wx. So for one of
those a ``.dll`` is judged like a ``.pyd``: unsigned, or validly signed by
whoever made it. A broken or uncheckable signature is still refused, every
``.exe`` is still the publisher's, and at least one must be (qv2.md, Fix 1:
Perspective Meetings 2.1.1's portable zip carried 22 such DLLs and was refused).

The release tools' Stable check (``scripts/code_signing.py``,
``asset_problem``) asks this same module, so a zip QuillVille would refuse can
never be promoted, and one it would install is never held back.

**Beta and Dev** builds are never signed (``signing_refused``), so an unsigned
file in one runs on its digest alone, as before; any signature such a build
carries must still be valid. An installer's must also be the publisher's.

A check that could not be made (not Windows, ``wintrust.dll`` missing) is never
a pass. wx-free and strict-typed.
"""

from __future__ import annotations

import shutil
import zipfile
from collections.abc import Callable, Iterable
from contextlib import AbstractContextManager
from pathlib import Path, PurePath
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.platform.windows.authenticode import SignatureCheck

__all__ = [
    "CHAIN_ADVICE",
    "RUNTIME_SIGNERS",
    "SIGNED_SUFFIXES",
    "VENDOR_SIGNED_TOOL_DIRS",
    "Verifier",
    "built_by_family",
    "archive_problem",
    "default_verify",
    "download_problem",
    "file_problem",
    "is_prerelease_version",
    "not_verified_sentence",
    "programs_problem",
    "signature_problem",
    "unpacked_problem",
    "zip_programs",
]

#: ``(path) -> SignatureCheck``: Windows' answer, injectable so tests sign nothing.
Verifier = Callable[[Path], "SignatureCheck"]

#: What the signer signs in a tree (``code_signing.DEFAULT_SIGN_PATTERNS``).
SIGNED_SUFFIXES: tuple[str, ...] = (".exe", ".dll")
#: ``tools/<name>`` folders the signer never re-signs (``code_signing.VENDOR_SIGNED_TOOL_DIRS``).
VENDOR_SIGNED_TOOL_DIRS: tuple[str, ...] = ("copilot", "codex", "nodejs")
#: A DLL may still carry Microsoft's own signature (the Visual C++ runtime).
#: "Microsoft Windows Software Compatibility Publisher" is the name Microsoft signs
#: MSVCP140 and VCRUNTIME140 under in the redistributable PyInstaller copies.
RUNTIME_SIGNERS: tuple[str, ...] = (
    "Microsoft Corporation",
    "Microsoft Windows",
    "Microsoft Windows Software Compatibility Publisher",
)


def built_by_family(app_key: str) -> bool:
    """False for an app released from a repository of its own (its signer leaves DLLs as is)."""
    from quill.core.release_catalog_external import EXTERNAL_BY_KEY

    return app_key not in EXTERNAL_BY_KEY


def default_verify(path: Path) -> SignatureCheck:
    """Windows' own answer about *path* (never raises)."""
    from quill.platform.windows.authenticode import check_signature

    return check_signature(path)


def is_prerelease_version(version: str) -> bool:
    """True for a Beta or Dev version (``3.2.0-beta.1``); an unreadable one is Stable."""
    from quill.core.versioning import ReleaseVersion

    parsed = ReleaseVersion.try_parse(version.strip()) if version.strip() else None
    return parsed is not None and parsed.is_prerelease


#: What a person can do when Windows could not build the signature's chain.
CHAIN_ADVICE = (
    "Connect this computer to the internet, let Windows Update finish, and try again; "
    "if it still fails, write to support@community-access.org."
)
_CHAIN_CODES = ("0x800B0109", "0x800B010A", "0x80092012", "0x80092013")


def not_verified_sentence(name: str, verb: str, problem: str = "") -> str:
    """The sentence a refused download says (``qv.md``), and what to do when there is something.

    A *problem* that is Windows unable to build or check the signature's chain
    (no internet to fetch a certificate, revocation not reachable) adds
    :data:`CHAIN_ADVICE`; a refusal nothing can change says only the first.
    """
    sentence = (
        f"{name} was not {verb}: the download could not be verified. "
        "Nothing on your computer was changed."
    )
    if any(code in problem for code in _CHAIN_CODES):
        sentence = f"{sentence} {CHAIN_ADVICE}"
    return sentence


def _broken(check: SignatureCheck) -> str:
    return f"Authenticode {check.status}" + (f": {check.detail}" if check.detail else "")


def signature_problem(check: SignatureCheck, publisher: str, *, prerelease: bool) -> str:
    """Why an installer with this signature may not run; "" when it may."""
    if check.signed_by(publisher):
        return ""
    if check.status == "unsigned" and prerelease:
        return ""  # a Beta or Dev build is never signed; its digest was checked
    if check.status == "valid":
        return f"signed by {check.signer or 'an unnamed signer'}, not {publisher}"
    return _broken(check)


def _vendor_signed(relative: PurePath) -> bool:
    parts = [part.casefold() for part in relative.parts]
    return any(
        parts[i] == "tools" and parts[i + 1] in VENDOR_SIGNED_TOOL_DIRS
        for i in range(len(parts) - 1)
    )


def _signer_signs(relative: PurePath, own_build: bool) -> bool:
    """Whether the publisher's signer signs this file: an ``.exe`` always, a family ``.dll``."""
    suffix = relative.suffix.lower()
    if suffix == ".dll" and not own_build:
        return False
    return suffix in SIGNED_SUFFIXES


def file_problem(
    relative: PurePath,
    check: SignatureCheck,
    publisher: str,
    *,
    prerelease: bool,
    own_build: bool = True,
) -> str:
    """Why one program unpacked from a portable zip may not run; "" when it may."""
    if check.status in ("invalid", "unavailable"):
        return f"{relative}: {_broken(check)}"
    signed_by_signer = _signer_signs(relative, own_build)
    if check.status == "unsigned" and (prerelease or not signed_by_signer):
        return ""  # never signed by the signer, or a Beta or Dev build
    if check.status == "unsigned":
        return f"{relative}: not signed"
    # A valid signature from here on.
    if prerelease or not signed_by_signer or _vendor_signed(relative):
        return ""
    if check.signed_by(publisher):
        return ""
    if relative.suffix.lower() == ".dll" and any(check.signed_by(ms) for ms in RUNTIME_SIGNERS):
        return ""
    return f"{relative}: signed by {check.signer or 'an unnamed signer'}, not {publisher}"


def zip_programs(archive: zipfile.ZipFile) -> list[str]:
    """Every member of *archive* that is a program: an ``.exe`` or ``.dll``, or a PE image.

    Read from the zip itself, so the thousands of other files are never
    written out (or opened, and scanned, on the disk) just to be skipped.
    """
    names: list[str] = []
    for info in archive.infolist():
        if info.is_dir():
            continue
        if PurePath(info.filename).suffix.lower() in SIGNED_SUFFIXES:
            names.append(info.filename)
            continue
        with archive.open(info) as member:
            if member.read(2) == b"MZ":
                names.append(info.filename)
    return sorted(names)


def programs_problem(
    root: Path,
    names: Iterable[str],
    publisher: str,
    *,
    prerelease: bool,
    verify: Verifier,
    own_build: bool = True,
) -> str:
    """Why the programs *names* (zip member names), unpacked under *root*, may not run."""
    publishers_exe = False
    for name in names:
        relative = PurePath(name)
        check = verify(root / relative)
        if problem := file_problem(
            relative, check, publisher, prerelease=prerelease, own_build=own_build
        ):
            return problem
        if relative.suffix.lower() == ".exe" and check.signed_by(publisher):
            publishers_exe = True
    if not prerelease and not publishers_exe:
        return f"no program signed by {publisher}"
    return ""


def _open_update_zip(archive: Path) -> AbstractContextManager[zipfile.ZipFile]:
    from quill.core.safe_archive import open_zip
    from quill.core.updates import UPDATE_MAX_UNCOMPRESSED

    return open_zip(archive, max_total=UPDATE_MAX_UNCOMPRESSED)


def unpacked_problem(
    archive: Path,
    root: Path,
    publisher: str,
    *,
    prerelease: bool,
    verify: Verifier,
    own_build: bool = True,
) -> str:
    """Why the zip *archive*, already unpacked at *root*, may not run; "" when it may."""
    try:
        with _open_update_zip(archive) as opened:
            names = zip_programs(opened)
    except Exception as exc:  # noqa: BLE001 - a zip that cannot be read is not verified
        return f"could not be read to check: {exc}"
    return programs_problem(
        root, names, publisher, prerelease=prerelease, verify=verify, own_build=own_build
    )


def archive_problem(
    archive: Path,
    publisher: str,
    *,
    prerelease: bool,
    verify: Verifier,
    staging: Path,
    own_build: bool = True,
) -> str:
    """Unpack *archive*'s programs into *staging*, judge each, and remove *staging* again."""
    from quill.core.safe_paths import safe_extract_zip
    from quill.core.updates import UPDATE_MAX_UNCOMPRESSED

    shutil.rmtree(staging, ignore_errors=True)
    try:
        with _open_update_zip(archive) as opened:
            names = zip_programs(opened)
            safe_extract_zip(opened, staging, members=names, max_total=UPDATE_MAX_UNCOMPRESSED)
        return programs_problem(
            staging, names, publisher, prerelease=prerelease, verify=verify, own_build=own_build
        )
    except Exception as exc:  # noqa: BLE001 - a zip that cannot be unpacked is not verified
        return f"could not be unpacked to check: {exc}"
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def download_problem(
    path: Path,
    publisher: str,
    *,
    prerelease: bool,
    verify: Verifier | None = None,
    staging: Path | None = None,
    own_build: bool = True,
) -> str:
    """Why the downloaded file at *path* may not run; "" when it may.

    A ``.zip``'s programs are unpacked into *staging* (default: beside it) and
    each judged; anything else is an installer. *own_build* False is an app
    released from its own repository (see the module docstring).
    """
    verify = verify or default_verify
    if path.suffix.lower() != ".zip":
        return signature_problem(verify(path), publisher, prerelease=prerelease)
    return archive_problem(
        path,
        publisher,
        prerelease=prerelease,
        verify=verify,
        staging=staging or path.with_name(f"{path.stem}-check"),
        own_build=own_build,
    )
