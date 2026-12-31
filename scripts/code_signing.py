"""Authenticode code signing for QUILL Windows builds (Azure Trusted Signing).

This is *operating-system code signing* -- the Authenticode signature Windows
checks on an .exe/.dll and on the installer's SmartScreen prompt. It is a
DIFFERENT thing from ``quill/tools/signing.py``, which is Ed25519 *provenance*
signing (minisign sidecars) for Quillins and other Hub artifacts. Neither
replaces the other; see ``docs/code-signing.md``.

Signing is done through **Azure Trusted Signing** (formerly Azure Code
Signing). There is no PFX or private key on disk: ``signtool.exe`` calls a
Microsoft-supplied signing dlib (``Azure.CodeSigning.Dlib.dll``) that submits a
digest to the account's ``wus2.codesigning.azure.net`` endpoint and gets back a
short-lived certificate. Authentication is the ambient Azure credential -- an
``az login`` session on a dev box, or a workload identity / service principal in
CI (``DefaultAzureCredential``). The account + certificate profile live in a
small ``metadata.json``::

    {
      "Endpoint": "https://wus2.codesigning.azure.net/",
      "CodeSigningAccountName": "JeffBishopSigningCert",
      "CertificateProfileName": "QUILL"
    }

Design rules:

* **Opt-in.** A build signs only when ``QUILL_SIGN=1`` (or ``--require`` / an
  explicit ``sign_paths(...)`` call). A plain build is byte-for-byte unchanged,
  so CI, offline builds, and contributor clones never need the cert.
* **Fail-open by default, fail-closed on request.** When signing *is* requested
  but the toolchain or credential is unavailable, the build logs a warning and
  continues -- UNLESS ``QUILL_SIGN_REQUIRED=1``, which turns any signing failure
  into a hard error (use this in the release pipeline).
* **Never a Beta or Dev build.** Only a final-numbered version (``3.2.0``,
  ``3.2.0+2``) is signed; ``-dev``, ``-alpha``, ``-beta`` and ``-rc`` versions
  and Dev builds never are, and nothing can force it (owner decision,
  2026-10-04; :func:`build_decision`).
* **No shell.** ``signtool`` is always invoked with an argv list via
  ``subprocess``. Passing ``/fd``-style switches through a shell (notably Git
  Bash / MSYS) mangles them into paths and yields the misleading "No file digest
  algorithm specified" error.

CLI::

    python scripts/code_signing.py doctor                 # check the toolchain
    python scripts/code_signing.py ensure-dlib            # stage the signing dlib
    python scripts/code_signing.py sign a.exe b.dll       # sign specific files
    python scripts/code_signing.py sign-tree dist\\portable   # sign every exe/dll under a tree
    python scripts/code_signing.py verify a.exe           # verify an Authenticode signature
    python scripts/code_signing.py build-decision --version 3.3.0-beta.1   # sign or skip?
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from quill.platform.windows.authenticode import SignatureCheck as SignatureCheckLike
else:
    SignatureCheckLike = Any

_REPO_ROOT = Path(__file__).resolve().parent.parent

# The signing account + certificate profile. The repo ships a metadata.json at
# its root; a build may point elsewhere with QUILL_SIGN_METADATA.
DEFAULT_METADATA_PATH = _REPO_ROOT / "metadata.json"

# Microsoft's public timestamp authority for Trusted Signing. Timestamping means
# a signature stays valid after the short-lived signing certificate expires.
DEFAULT_TIMESTAMP_URL = "http://timestamp.acs.microsoft.com"

# Pinned Microsoft.Trusted.Signing.Client NuGet package. It carries the
# Azure.CodeSigning.Dlib.dll that signtool loads via /dlib. Pinned + SHA-256
# verified exactly like every other build dependency (fetch_build_deps.py): the
# build fails loudly rather than loading an unverified signing shim.
TRUSTED_SIGNING_CLIENT_VERSION = "1.0.95"
TRUSTED_SIGNING_CLIENT_URL = (
    "https://api.nuget.org/v3-flatcontainer/microsoft.trusted.signing.client/"
    f"{TRUSTED_SIGNING_CLIENT_VERSION}/"
    f"microsoft.trusted.signing.client.{TRUSTED_SIGNING_CLIENT_VERSION}.nupkg"
)
TRUSTED_SIGNING_CLIENT_SHA256 = "3bfcf1e0a3cb42af1692f0a8ed45c15de070c2de86f28a59b2795d904d8a920f"

# A separate Azure CLI login for signing, under the user's home folder. See
# signing_login_dir().
AZURE_CONFIG_ENV = "AZURE_CONFIG_DIR"
SIGNING_LOGIN_DIR_NAME = ".azure-signing"

# File types worth signing when signing a whole tree. Authenticode applies to PE
# binaries; catalogs and scripts are out of scope here.
DEFAULT_SIGN_PATTERNS = ("*.exe", "*.dll")

# Third-party binaries that arrive already Authenticode-signed by their vendor
# and must ship byte-for-byte as staged: ``tools/<name>/`` under any tree we
# walk, at any depth and whatever the extension. The Copilot SDK native runtime may be
# redistributed only unmodified: runtime.node is pinned in
# quill.core.ai.copilot_runtime and vendor-signed by GitHub, Inc. The
# OpenAI Codex app-server (signed by OpenAI) is checked against its pinned
# SHA-256 before every launch (quill.core.ai.codex_binary); its code-mode
# helper, codex-code-mode-host.exe, also signed by OpenAI, sits in the same folder.
# Re-signing any of
# them would change its bytes and replace the vendor's signature with ours. The
# skip is by directory, not by pattern, so a .node file -- a PE DLL that a
# wider pattern list could reach -- is covered as well as the exes. We never re-sign a third-party
# binary that carries its maker's signature. (ffmpeg and libmpv ship unsigned
# upstream and are signed with the rest of the payload; deno is signed by Deno
# Land Inc. and is, for now, still re-signed -- a candidate for this list.)
VENDOR_SIGNED_TOOL_DIRS = ("copilot", "codex", "nodejs")
# nodejs: node.exe is signed by the OpenJS Foundation and SHA-256 pinned
# (scripts/fetch_language_servers.py); ripgrep ships unsigned upstream and is
# signed with the rest of the payload.


def is_vendor_signed(path: Path) -> bool:
    """True when *path* sits in a ``tools/<vendor>`` dir we never re-sign."""
    parts = [part.casefold() for part in Path(path).parts]
    return any(
        parts[i] == "tools" and parts[i + 1] in VENDOR_SIGNED_TOOL_DIRS
        for i in range(len(parts) - 1)
    )


# A verification is over the embedded Authenticode signature only. signtool's
# /pa uses the Default Authentication Policy, which is what SmartScreen and the
# UAC prompt evaluate.


class SigningError(RuntimeError):
    """A signing or verification step failed."""


@dataclass(frozen=True)
class SigningConfig:
    """Everything a signtool invocation needs, resolved once per build."""

    signtool: Path
    dlib: Path
    metadata: Path
    timestamp_url: str = DEFAULT_TIMESTAMP_URL
    extra_args: tuple[str, ...] = field(default_factory=tuple)


# -- which builds may be signed (owner decision, 2026-10-04) --------------------
#
# "Beta and developer builds should not be digitally signed." Only a
# final-numbered build (3.2.0, 3.2.0+2) is signed: it is a Stable candidate, and
# Stable takes the very files that were on Beta, so a candidate has to be signed
# when it is built (an Inno Setup.exe carries its payload compressed inside it,
# so nothing can be signed later without rebuilding). Anything with a
# pre-release part (-dev, -alpha, -beta, -rc) and every Dev build is never
# signed, and neither QUILL_SIGN nor QUILL_SIGN_REQUIRED nor --require can force
# it. See docs/code-signing.md, "Which builds are signed".

UNSIGNED_BUILD_MESSAGE = "Beta and Dev builds are not code-signed; signing skipped."

# Set by the build (scripts/BuildEnv.ps1 Resolve-QuillSigning) so every later
# signing call in the same build -- sign-build, and the `sign` command Inno runs
# for Setup.exe -- knows which version it is signing and can refuse.
VERSION_ENV = "QUILL_SIGN_VERSION"
DEV_ENV = "QUILL_SIGN_DEV"


def version_may_be_signed(version: str, *, dev: bool = False) -> bool:
    """True only for a final-numbered, non-Dev version.

    ``3.2.0`` and ``3.2.0+2`` (a build number) may be signed; ``3.3.0-beta.2``,
    ``1.0.0-rc.1``, ``3.3.0-alpha.1``, ``3.3.0-dev.20261003.2``, the display
    forms ("1.0.0 Beta 1", "1.0.0 Dev") and anything that does not parse may
    not. ``dev=True`` (a Dev build) is never signed, whatever its number says.
    """
    if dev:
        return False
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))
    from quill.core.versioning import ReleaseVersion

    parsed = ReleaseVersion.try_parse(version.strip()) if version.strip() else None
    return parsed is not None and not parsed.is_prerelease


def build_version_from_env() -> tuple[str, bool]:
    """The version this build declared (``QUILL_SIGN_VERSION``) and whether it is Dev."""
    return os.environ.get(VERSION_ENV, "").strip(), _env_flag(DEV_ENV)


def signing_refused(version: str | None = None, *, dev: bool | None = None) -> bool:
    """True when this build's version must never be signed.

    *version* / *dev* default to what the build declared in the environment. A
    caller that declares no version at all (a person running ``sign a.exe`` by
    hand) is not refused: the rule is about builds, and a build always declares.
    """
    env_version, env_dev = build_version_from_env()
    version = env_version if version is None else version
    dev = env_dev if dev is None else dev
    if dev:
        return True
    if not version:
        return False
    return not version_may_be_signed(version)


def build_decision(version: str, *, dev: bool = False, out: Callable[[str], None] = print) -> bool:
    """Whether a build of *version* signs; says so in one plain line when it does not.

    The one helper every build asks (``build_release.ps1`` through
    ``Resolve-QuillSigning``, ``build_windows_distribution.py`` directly). It
    returns False for a Beta, Release Candidate, Alpha or Dev version even when
    signing was requested or required, and True for a final-numbered build
    only when signing was requested (``QUILL_SIGN``), exactly as before.
    """
    if not version_may_be_signed(version, dev=dev):
        out(UNSIGNED_BUILD_MESSAGE)
        return False
    return signing_requested()


def signing_requested() -> bool:
    """True when the environment asks builds to sign (``QUILL_SIGN=1``)."""
    return _env_flag("QUILL_SIGN")


def signing_required() -> bool:
    """True when a signing failure must abort the build (``QUILL_SIGN_REQUIRED=1``)."""
    return _env_flag("QUILL_SIGN_REQUIRED")


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def metadata_path() -> Path:
    override = os.environ.get("QUILL_SIGN_METADATA", "").strip()
    return Path(override) if override else DEFAULT_METADATA_PATH


def deps_root() -> Path:
    """Cache dir for staged signing tooling, shared with fetch_build_deps.py."""
    override = os.environ.get("QUILL_BUILD_DEPS_DIR", "").strip()
    root = Path(override) if override else _REPO_ROOT / "build" / "deps"
    return root / "trusted-signing"


def default_patterns() -> tuple[str, ...]:
    """File globs a tree-sign covers, overridable with ``QUILL_SIGN_PATTERNS``.

    ``QUILL_SIGN_PATTERNS`` is a comma/semicolon-separated list, e.g.
    ``*.exe,*.dll,*.pyd``. Widening it to every PE (including CPython extension
    modules) is thorough but costs one remote signing round-trip per file, so the
    default stays ``*.exe, *.dll``.
    """
    raw = os.environ.get("QUILL_SIGN_PATTERNS", "").strip()
    if not raw:
        return DEFAULT_SIGN_PATTERNS
    parts = [p.strip() for p in raw.replace(";", ",").split(",") if p.strip()]
    return tuple(parts) or DEFAULT_SIGN_PATTERNS


# -- toolchain discovery ------------------------------------------------------


def _windows_kits_roots() -> list[Path]:
    roots: list[Path] = []
    for var in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432"):
        value = os.environ.get(var, "").strip()
        if value:
            roots.append(Path(value) / "Windows Kits" / "10" / "bin")
    roots.append(Path(r"C:\Program Files (x86)\Windows Kits\10\bin"))
    roots.append(Path(r"C:\Program Files\Windows Kits\10\bin"))
    seen: set[str] = set()
    unique: list[Path] = []
    for root in roots:
        key = str(root).lower()
        if key not in seen:
            seen.add(key)
            unique.append(root)
    return unique


def find_signtool() -> Path | None:
    """Locate signtool.exe -- newest Windows SDK build first, then PATH.

    The Windows Kits layout is ``bin\\<sdk-version>\\x64\\signtool.exe``; there
    can be several SDK versions installed side by side, so prefer the highest.
    """
    best: tuple[tuple[int, ...], Path] | None = None
    for kits_bin in _windows_kits_roots():
        if not kits_bin.is_dir():
            continue
        for version_dir in kits_bin.iterdir():
            candidate = version_dir / "x64" / "signtool.exe"
            if candidate.is_file():
                key = _version_key(version_dir.name)
                if best is None or key > best[0]:
                    best = (key, candidate)
    if best is not None:
        return best[1]
    discovered = shutil.which("signtool") or shutil.which("signtool.exe")
    return Path(discovered) if discovered else None


def _version_key(name: str) -> tuple[int, ...]:
    parts: list[int] = []
    for chunk in name.split("."):
        try:
            parts.append(int(chunk))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def _download_verified(url: str, dest: Path, *, sha256: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    hasher = hashlib.sha256()
    tmp = dest.with_suffix(dest.suffix + ".part")
    # Trusted host (api.nuget.org); this mirrors scripts/build_windows_distribution.py
    # and scripts/fetch_build_deps.py, and is build-time only (never shipped).
    with urllib.request.urlopen(url) as response, tmp.open("wb") as handle:  # noqa: S310
        while True:
            block = response.read(1 << 16)
            if not block:
                break
            hasher.update(block)
            handle.write(block)
    actual = hasher.hexdigest()
    if actual != sha256:
        tmp.unlink(missing_ok=True)
        raise SigningError(f"SHA-256 mismatch for {url}\n  expected {sha256}\n  got      {actual}")
    tmp.replace(dest)


def _dlib_path() -> Path:
    """Expected on-disk path of the extracted x64 signing dlib."""
    return (
        deps_root() / TRUSTED_SIGNING_CLIENT_VERSION / "bin" / "x64" / "Azure.CodeSigning.Dlib.dll"
    )


def ensure_dlib(*, force: bool = False) -> Path:
    """Return the path to Azure.CodeSigning.Dlib.dll, staging it if needed.

    Downloads and SHA-256-verifies the pinned Microsoft.Trusted.Signing.Client
    NuGet package (a zip) into ``build/deps/trusted-signing/`` and extracts the
    x64 dlib. Re-running is cheap: an already-extracted dlib is reused.
    """
    cache = deps_root()
    dlib = _dlib_path()
    if dlib.is_file() and not force:
        return dlib
    nupkg = cache / f"microsoft.trusted.signing.client.{TRUSTED_SIGNING_CLIENT_VERSION}.nupkg"
    _download_verified(TRUSTED_SIGNING_CLIENT_URL, nupkg, sha256=TRUSTED_SIGNING_CLIENT_SHA256)
    extract_root = cache / TRUSTED_SIGNING_CLIENT_VERSION
    if extract_root.exists():
        shutil.rmtree(extract_root)
    with zipfile.ZipFile(nupkg) as archive:
        # Extract only the bin/ tree we need (the package also carries nuspec,
        # docs, and other-arch dlls we do not load).
        for member in archive.namelist():
            normalized = member.replace("\\", "/")
            if normalized.startswith("bin/") and not normalized.endswith("/"):
                archive.extract(member, extract_root)
    if not dlib.is_file():
        raise SigningError(f"Azure.CodeSigning.Dlib.dll not found in {nupkg} after extraction.")
    return dlib


def signing_login_dir() -> Path | None:
    """The Azure CLI profile that signs, or None for the CLI's normal one.

    ``AZURE_CONFIG_DIR`` wins when it is set. Otherwise ``~/.azure-signing`` is
    used if someone has signed in to it, so the signing account can stay apart
    from the everyday ``az login``, which may be a different account.
    """
    override = os.environ.get(AZURE_CONFIG_ENV, "").strip()
    if override:
        return Path(override)
    candidate = Path.home() / SIGNING_LOGIN_DIR_NAME
    return candidate if (candidate / "azureProfile.json").is_file() else None


def _signing_env() -> dict[str, str]:
    """The environment for ``az`` and ``signtool``, pointed at the signing login."""
    env = dict(os.environ)
    login = signing_login_dir()
    if login is not None:
        env[AZURE_CONFIG_ENV] = str(login)
    return env


def azure_credential_available() -> bool:
    """Best-effort check that an Azure credential is present (``az account show``).

    Not authoritative -- CI may use a workload identity that ``az`` cannot see --
    so it never blocks on its own; it only sharpens the ``doctor`` report and the
    warning message when signing is skipped.
    """
    az = shutil.which("az")
    if not az:
        return False
    try:
        result = subprocess.run(
            [az, "account", "show", "--output", "none"],
            capture_output=True,
            timeout=30,
            check=False,
            env=_signing_env(),
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


# -- configuration ------------------------------------------------------------


def resolve_config(
    *,
    metadata: Path | None = None,
    timestamp_url: str = DEFAULT_TIMESTAMP_URL,
    stage_dlib: bool = True,
) -> SigningConfig:
    """Build a :class:`SigningConfig`, staging the dlib and locating signtool.

    Raises :class:`SigningError` with an actionable message when a prerequisite
    is missing; callers that want fail-open behaviour use :func:`sign_paths`,
    which catches this.
    """
    signtool = find_signtool()
    if signtool is None:
        raise SigningError(
            "signtool.exe not found. Install the Windows 10/11 SDK "
            "(Windows Kits\\10\\bin\\<version>\\x64\\signtool.exe) or put it on PATH."
        )
    meta = metadata or metadata_path()
    if not meta.is_file():
        raise SigningError(
            f"Signing metadata not found at {meta}. Create metadata.json with the "
            "Trusted Signing Endpoint, CodeSigningAccountName, and "
            "CertificateProfileName, or set QUILL_SIGN_METADATA."
        )
    dlib = ensure_dlib() if stage_dlib else _dlib_path()
    if not dlib.is_file():
        raise SigningError(
            "Azure.CodeSigning.Dlib.dll is not staged. Run "
            "`python scripts/code_signing.py ensure-dlib`."
        )
    return SigningConfig(signtool=signtool, dlib=dlib, metadata=meta, timestamp_url=timestamp_url)


# -- signing + verification ---------------------------------------------------


def _sanitize_pe_for_signing(path: Path) -> None:
    """Zero a dangling Certificate Table data directory before signing.

    rcedit (which stamps the launcher's VERSIONINFO) rewrites a PE copied from
    an already-signed binary -- the embeddable ``pythonw.exe`` -> ``quill.exe``
    -- but leaves the optional header's Certificate Table entry
    (IMAGE_DIRECTORY_ENTRY_SECURITY, index 4) pointing at the old signature it
    removed: an offset at or past EOF. ``signtool`` then fails with 0x800700C1
    (badexeformat) trying to parse a certificate that is not there.

    A genuine signature sits fully *inside* the file and is left untouched --
    signtool replaces it. Only an entry that points outside the file (rva >=
    size, or rva + size > size) is zeroed. Best-effort: any parse problem is
    swallowed so signtool, not this helper, reports real errors.
    """
    try:
        data = bytearray(path.read_bytes())
        if data[:2] != b"MZ":
            return
        e_lfanew = int.from_bytes(data[0x3C:0x40], "little")
        if data[e_lfanew : e_lfanew + 4] != b"PE\x00\x00":
            return
        opt = e_lfanew + 24  # PE signature (4) + COFF header (20)
        magic = int.from_bytes(data[opt : opt + 2], "little")
        ddir = opt + (112 if magic == 0x20B else 96)  # PE32+ vs PE32 data-dir offset
        cert = ddir + 4 * 8  # index 4, 8 bytes per entry
        rva = int.from_bytes(data[cert : cert + 4], "little")
        size = int.from_bytes(data[cert + 4 : cert + 8], "little")
        if rva and (rva >= len(data) or rva + size > len(data)):
            data[cert : cert + 8] = b"\x00" * 8
            path.write_bytes(bytes(data))
    except (OSError, IndexError, ValueError):
        return


def _sign_command(config: SigningConfig, files: Sequence[Path]) -> list[str]:
    return [
        str(config.signtool),
        "sign",
        "/v",
        "/fd",
        "SHA256",
        "/tr",
        config.timestamp_url,
        "/td",
        "SHA256",
        "/dlib",
        str(config.dlib),
        "/dmdf",
        str(config.metadata),
        *config.extra_args,
        *(str(f) for f in files),
    ]


def sign_files(files: Iterable[Path], config: SigningConfig, *, batch: int = 50) -> list[Path]:
    """Authenticode-sign each file. Returns the list actually signed.

    signtool accepts many files per call; batching keeps one huge command line
    from overflowing while still amortising process startup. Each file still
    gets its own remote digest submission inside the dlib.
    """
    resolved = [Path(f) for f in files]
    missing = [f for f in resolved if not f.is_file()]
    if missing:
        raise SigningError(f"Cannot sign missing files: {', '.join(map(str, missing))}")
    if not resolved:
        return []
    for f in resolved:
        _sanitize_pe_for_signing(f)
    for start in range(0, len(resolved), batch):
        chunk = resolved[start : start + batch]
        command = _sign_command(config, chunk)
        result = subprocess.run(
            command, capture_output=True, text=True, check=False, env=_signing_env()
        )
        if result.returncode != 0:
            raise SigningError(
                "signtool sign failed (exit "
                f"{result.returncode}).\n{_tail(result.stdout)}\n{_tail(result.stderr)}"
            )
    return resolved


def collect_files(root: Path, patterns: Sequence[str] = DEFAULT_SIGN_PATTERNS) -> list[Path]:
    """Every file under *root* matching any of *patterns* (recursive, sorted).

    Vendor-signed tools (:data:`VENDOR_SIGNED_TOOL_DIRS`) are left out: they
    ship exactly as their maker signed them.
    """
    found: set[Path] = set()
    for pattern in patterns:
        found.update(p for p in root.rglob(pattern) if p.is_file() and not is_vendor_signed(p))
    return sorted(found)


def sign_tree(
    root: Path, config: SigningConfig, *, patterns: Sequence[str] = DEFAULT_SIGN_PATTERNS
) -> list[Path]:
    """Sign every matching binary under *root*."""
    files = collect_files(root, patterns)
    return sign_files(files, config)


def verify_file(path: Path) -> bool:
    """True when *path* carries a valid embedded Authenticode signature."""
    signtool = find_signtool()
    if signtool is None:
        raise SigningError("signtool.exe not found; cannot verify.")
    result = subprocess.run(
        [str(signtool), "verify", "/pa", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def _tail(text: str, lines: int = 12) -> str:
    return "\n".join((text or "").strip().splitlines()[-lines:])


# -- build-facing convenience -------------------------------------------------


def sign_paths(
    paths: Iterable[Path],
    *,
    label: str = "artifacts",
    patterns: Sequence[str] | None = None,
    require: bool | None = None,
    version: str | None = None,
    dev: bool | None = None,
) -> list[Path]:
    """Sign files and/or trees, honouring the opt-in / fail-open contract.

    This is the function build scripts call. Behaviour:

    * First, a Beta, Release Candidate, Alpha or Dev build is never signed:
      *version* / *dev* (or, left out, ``QUILL_SIGN_VERSION`` /
      ``QUILL_SIGN_DEV`` from the build) name a version that may not be signed,
      so nothing happens and ``[]`` comes back -- whatever ``QUILL_SIGN``,
      ``QUILL_SIGN_REQUIRED`` or *require* say. The build's one line saying so
      came from :func:`build_decision`; this is the backstop, and it is quiet.
    * When signing is not requested (``QUILL_SIGN`` unset and ``require`` not
      True), do nothing and return ``[]`` -- a plain build is unchanged.
    * When requested, sign every path (directories are walked with *patterns*).
    * On any failure, re-raise if signing is required (``require=True`` or
      ``QUILL_SIGN_REQUIRED=1``); otherwise log a warning and return what was
      signed so far.

    Passing ``require=True`` forces signing on even without ``QUILL_SIGN`` -- the
    CLI's ``--require`` and an explicit release step use this.
    """
    if signing_refused(version, dev=dev):
        return []
    force = bool(require)
    if not force and not signing_requested():
        print(f"[sign] skipped ({label}): set QUILL_SIGN=1 to enable code signing.")
        return []
    effective_patterns = tuple(patterns) if patterns is not None else default_patterns()
    must_succeed = force or signing_required()
    try:
        config = resolve_config()
    except SigningError as exc:
        return _handle_failure(exc, must_succeed, label)

    targets: list[Path] = []
    for path in paths:
        path = Path(path)
        if path.is_dir():
            targets.extend(collect_files(path, effective_patterns))
        elif path.is_file():
            if is_vendor_signed(path):
                print(f"[sign] not re-signing vendor-signed {path} ({label}).")
                continue
            targets.append(path)
        else:
            msg = SigningError(f"Nothing to sign at {path}")
            if must_succeed:
                raise msg
            print(f"[sign] warning ({label}): {msg}")
    targets = sorted(set(targets))
    if not targets:
        print(f"[sign] nothing to sign ({label}).")
        return []
    try:
        signed = sign_files(targets, config)
    except SigningError as exc:
        return _handle_failure(exc, must_succeed, label)
    print(f"[sign] signed {len(signed)} file(s) ({label}).")
    return signed


def _handle_failure(exc: SigningError, must_succeed: bool, label: str) -> list[Path]:
    if must_succeed:
        raise exc
    hint = ""
    if not azure_credential_available():
        hint = " (no Azure credential found -- run `az login`)"
    print(f"[sign] warning ({label}): signing skipped -- {exc}{hint}")
    return []


# -- is a released file signed? (publish and promotion checks) ---------------------


def has_embedded_signature(data: bytes) -> bool:
    """True when a PE image carries an embedded Authenticode signature.

    Structural only: the optional header's Certificate Table (data directory 4)
    points at a ``WIN_CERTIFICATE`` of type PKCS#7 that lies inside the file.
    It runs anywhere -- the promote workflow is on Linux, with no signtool --
    and it is what tells a signed build from an unsigned one; whether the
    signature is *valid* is :func:`verify_file`'s question, asked when
    signtool is there.
    """
    try:
        if data[:2] != b"MZ":
            return False
        e_lfanew = int.from_bytes(data[0x3C:0x40], "little")
        if data[e_lfanew : e_lfanew + 4] != b"PE\x00\x00":
            return False
        opt = e_lfanew + 24
        magic = int.from_bytes(data[opt : opt + 2], "little")
        if magic not in (0x10B, 0x20B):
            return False
        cert = opt + (112 if magic == 0x20B else 96) + 4 * 8
        offset = int.from_bytes(data[cert : cert + 4], "little")
        size = int.from_bytes(data[cert + 4 : cert + 8], "little")
        if not offset or size < 8 or offset + size > len(data):
            return False
        length = int.from_bytes(data[offset : offset + 4], "little")
        cert_type = int.from_bytes(data[offset + 6 : offset + 8], "little")
        return 8 < length <= size and cert_type == 0x0002  # WIN_CERT_TYPE_PKCS_SIGNED_DATA
    except (IndexError, ValueError):
        return False


def _embedded_signature_blob(data: bytes) -> bytes | None:
    """The PKCS#7 ``SignedData`` a PE image embeds, trimmed to its DER length; else None."""
    if not has_embedded_signature(data):
        return None
    e_lfanew = int.from_bytes(data[0x3C:0x40], "little")
    opt = e_lfanew + 24
    magic = int.from_bytes(data[opt : opt + 2], "little")
    cert = opt + (112 if magic == 0x20B else 96) + 4 * 8
    offset = int.from_bytes(data[cert : cert + 4], "little")
    length = int.from_bytes(data[offset : offset + 4], "little")
    blob = data[offset + 8 : offset + length]
    if len(blob) >= 4 and blob[0] == 0x30 and blob[1] == 0x82:  # drop the 8-byte padding
        blob = blob[: 4 + int.from_bytes(blob[2:4], "big")]
    return blob


def embedded_signature_check(path: Path) -> SignatureCheckLike:
    """Who signed *path*, read from the file itself: the release tools' check off Windows.

    The promote workflow runs on Linux, where ``WinVerifyTrust`` is not there to
    ask. This reads the embedded Authenticode certificates and names the code
    signing certificate's subject (its CN), so the shared rule
    (:mod:`quill.core.updater.signature_policy`) judges the same signer names
    QuillVille does. It cannot check the chain or the file's digest, so a
    signature it finds is reported ``valid``; the digest the feed carries is
    what ties the bytes to the release, and on Windows :func:`release_verifier`
    asks Windows instead. Unreadable certificates are ``invalid``.
    """
    from quill.platform.windows.authenticode import SignatureCheck

    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        return SignatureCheck("unavailable", detail=repr(exc))
    blob = _embedded_signature_blob(data)
    if blob is None:
        return SignatureCheck("unsigned")
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives.serialization import pkcs7
        from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

        certificates = pkcs7.load_der_pkcs7_certificates(blob)
    except Exception as exc:  # noqa: BLE001 - certificates that cannot be read are not a pass
        return SignatureCheck("invalid", detail=f"unreadable certificates: {exc}")
    for certificate in certificates:
        try:
            usages = certificate.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
        except x509.ExtensionNotFound:
            continue
        if ExtendedKeyUsageOID.CODE_SIGNING not in usages:
            continue
        names = certificate.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
        signer = str(names[0].value) if names else ""
        return SignatureCheck("valid", signer=signer, detail="read from the file")
    return SignatureCheck("invalid", detail="no code-signing certificate")


def release_verifier() -> Callable[[Path], SignatureCheckLike]:
    """Windows' own answer where there is one (``WinVerifyTrust``), else the file's."""
    from quill.core.updater.signature_policy import default_verify

    return default_verify if sys.platform == "win32" else embedded_signature_check


def asset_problem(
    path: Path,
    app_key: str = "",
    *,
    verify: Callable[[Path], SignatureCheckLike] | None = None,
) -> str:
    """Why a release file may not be Stable, by the rule QuillVille installs by; "" when fine.

    The same :func:`quill.core.updater.signature_policy.download_problem` that
    QuillVille, Check for Updates and a companion install ask, with the
    publisher the app's signs name and, for an app released from its own
    repository, its libraries judged as their makers shipped them. So a file
    QuillVille would refuse is never promoted, and one it would install is never
    held back (qv2.md: the two rules once disagreed, and Perspective Meetings
    2.1.1's portable zip reached Stable and then could not be installed).
    """
    _quill_importable()
    from quill.core.quillville.signs import FAMILY_PUBLISHER, publisher_for
    from quill.core.updater.signature_policy import built_by_family, download_problem

    suffix = path.suffix.lower()
    if suffix not in (".exe", ".zip"):
        return f"{path.name}: not an installer or a portable zip"
    if suffix == ".zip" and not zipfile.is_zipfile(path):
        return f"{path.name}: not a zip"
    publisher = publisher_for(app_key) if app_key else FAMILY_PUBLISHER
    return download_problem(
        path,
        publisher,
        prerelease=False,
        verify=verify or release_verifier(),
        own_build=built_by_family(app_key),
    )


def asset_is_signed(path: Path, app_key: str = "") -> bool:
    """True when a release file passes :func:`asset_problem` (publish and promotion checks)."""
    problem = asset_problem(path, app_key)
    if problem:
        print(f"[sign] {path.name}: {problem}")
    return not problem


def _quill_importable() -> None:
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))


# -- CLI ----------------------------------------------------------------------


def _cmd_doctor(_: argparse.Namespace) -> int:
    signtool = find_signtool()
    meta = metadata_path()
    dlib = _dlib_path()
    az_state = "present" if azure_credential_available() else "not found (az login)"
    print("Authenticode signing toolchain:")
    print(f"  signtool.exe   : {signtool or 'NOT FOUND (install the Windows SDK)'}")
    print(f"  metadata.json  : {meta} {'OK' if meta.is_file() else 'MISSING'}")
    print(f"  signing dlib   : {dlib if dlib.is_file() else 'not staged (run ensure-dlib)'}")
    print(f"  az credential  : {az_state}")
    print(f"  az login folder: {signing_login_dir() or 'default (~/.azure)'}")
    print(f"  QUILL_SIGN     : {'on' if signing_requested() else 'off'}")
    print(f"  QUILL_SIGN_REQUIRED: {'on' if signing_required() else 'off'}")
    ready = bool(signtool) and meta.is_file()
    print("Ready to sign." if ready else "Not ready -- resolve the items marked above.")
    return 0 if ready else 1


def _cmd_ensure_dlib(args: argparse.Namespace) -> int:
    dlib = ensure_dlib(force=args.force)
    print(dlib)
    return 0


def _refuse_declared_prerelease() -> None:
    """``sign`` / ``sign-tree`` inside a Beta or Dev build is an error, not a skip.

    Inno only runs ``sign`` when the build passed ``/DSign``, which a Beta or Dev
    build never does; reaching here with such a version declared is a wiring
    bug, and failing the compile is the honest answer to it.
    """
    if signing_refused():
        version, _dev = build_version_from_env()
        raise SigningError(f"{UNSIGNED_BUILD_MESSAGE} (this build is {version or 'Dev'})")


def _cmd_sign(args: argparse.Namespace) -> int:
    _refuse_declared_prerelease()
    config = resolve_config()
    signed = sign_files([Path(p) for p in args.paths], config)
    for path in signed:
        print(f"signed: {path}")
    return 0


def _cmd_sign_tree(args: argparse.Namespace) -> int:
    _refuse_declared_prerelease()
    config = resolve_config()
    patterns = tuple(args.pattern) if args.pattern else default_patterns()
    signed = sign_tree(Path(args.root), config, patterns=patterns)
    print(f"signed {len(signed)} file(s) under {args.root}")
    for path in signed:
        print(f"  {path}")
    return 0


def _cmd_sign_build(args: argparse.Namespace) -> int:
    """Opt-in / fail-open signing for build scripts.

    Unlike ``sign`` / ``sign-tree`` (which fail closed), this honours the
    ``QUILL_SIGN`` opt-in and the ``QUILL_SIGN_REQUIRED`` / ``--require``
    fail-closed switch, so a release script can call it unconditionally: it is a
    no-op on a plain build and only aborts when signing was demanded and failed.
    Accepts files and directories (directories are walked with the default
    patterns / ``QUILL_SIGN_PATTERNS``).
    """
    sign_paths(
        [Path(p) for p in args.paths],
        label=args.label,
        require=args.require or None,
    )
    return 0


def _cmd_build_decision(args: argparse.Namespace) -> int:
    """Print the one plain line (when skipping), then ``sign`` or ``skip`` last.

    ``scripts/BuildEnv.ps1`` ``Resolve-QuillSigning`` reads the last line.
    """
    print("sign" if build_decision(args.version, dev=args.dev) else "skip")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    ok = True
    for raw in args.paths:
        path = Path(raw)
        good = verify_file(path)
        ok = ok and good
        print(f"{'valid  ' if good else 'INVALID'}: {path}")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python scripts/code_signing.py",
        description="Authenticode code signing via Azure Trusted Signing.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Report toolchain/credential readiness.")

    p_dlib = sub.add_parser("ensure-dlib", help="Download + stage the signing dlib.")
    p_dlib.add_argument("--force", action="store_true", help="Re-download even if present.")

    p_sign = sub.add_parser("sign", help="Sign specific files.")
    p_sign.add_argument("paths", nargs="+", help="Files to sign.")

    p_tree = sub.add_parser("sign-tree", help="Sign every matching binary under a directory.")
    p_tree.add_argument("root", help="Directory to walk.")
    p_tree.add_argument(
        "--pattern", action="append", help="Glob to sign (repeatable; default *.exe, *.dll)."
    )

    p_build = sub.add_parser(
        "sign-build", help="Opt-in/fail-open signing of files+dirs for build scripts."
    )
    p_build.add_argument("paths", nargs="+", help="Files or directories to sign.")
    p_build.add_argument("--label", default="build", help="Label used in log lines.")
    p_build.add_argument(
        "--require",
        action="store_true",
        help="Force signing on and fail the build if it cannot sign.",
    )

    p_decide = sub.add_parser(
        "build-decision",
        help="Say whether a build of this version signs (last line: sign or skip).",
    )
    p_decide.add_argument("--version", required=True, help="The version being built.")
    p_decide.add_argument("--dev", action="store_true", help="This is a Dev build.")

    p_verify = sub.add_parser("verify", help="Verify an Authenticode signature.")
    p_verify.add_argument("paths", nargs="+", help="Files to verify.")

    args = parser.parse_args(argv)
    handlers = {
        "doctor": _cmd_doctor,
        "ensure-dlib": _cmd_ensure_dlib,
        "sign": _cmd_sign,
        "sign-tree": _cmd_sign_tree,
        "sign-build": _cmd_sign_build,
        "build-decision": _cmd_build_decision,
        "verify": _cmd_verify,
    }
    try:
        return handlers[args.command](args)
    except SigningError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
