"""On-demand fetch of redistributable runtime components from QUILL's own GitHub
release assets — the controlled, pinned, SHA-256-verified store (PRD 10.2.4).

Components QUILL is licensed to redistribute are uploaded to a Community-Access
release tag and pinned here by SHA-256. The app can download + verify + unpack one
on demand (e.g. to recover a missing offline speech engine), as a **supplement**
to the installer bundling — capability never depends on a download succeeding, so
the bundled copy remains the default and this is the recovery/optional path.

Reliability (PRD 10.2.3): pinned URL + SHA-256 (moving refs / placeholder hashes
refused), HTTPS enforced, retry-with-backoff and **resumable** download (HTTP
Range), atomic verified install (download to a temp dir, verify, then copy in),
and a clean error on any failure so the caller can degrade gracefully.

GATE-9 / network-egress: the only outbound call site is ``_download_resumable``;
it runs on an explicit user action and is blocked in Safe Mode. No ``wx`` imports.
"""

from __future__ import annotations

import errno
import hashlib
import os
import shutil
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.component_install import ComponentInstallError
from quill.core.component_install import install_tree as _install_tree
from quill.core.error_codes import CodedError
from quill.core.net import verified_ssl_context
from quill.core.net_retry import is_transient

# (fraction 0.0-1.0, human message) — same shape as the speech ProgressCallback.
ProgressCallback = Callable[[float, str], None]

# Assets live on a dedicated, not-latest release tag so asset churn never touches
# the product release or the autoupdate feed (the tag does not match ``v*``).
_RELEASE_BASE = "https://github.com/Community-Access/quill/releases/download"

_CHUNK = 1024 * 1024

#: Hard ceiling on any one download. The largest real asset (a speech model) is
#: well under this; it exists so a hostile or broken server cannot fill the disk
#: before the SHA-256 check gets a chance to fail (#2405).
MAX_DOWNLOAD_BYTES = 4 * 1024 * 1024 * 1024

#: Longest Retry-After we honour on a 429; a longer one fails this source.
_MAX_RETRY_AFTER = 60.0


class ReleaseAssetError(CodedError):
    """A redistributable component could not be fetched/verified/installed."""

    code = "QUILL-RELEASE-ASSET-FAILED"


class _TooLarge(ReleaseAssetError):
    """Internal: the body overran its Content-Length or the byte ceiling."""

    code = "QUILL-RELEASE-ASSET-TOO-LARGE"


class DownloadCancelled(ReleaseAssetError):
    """The user cancelled the download. Never retried; surfaced to the caller."""


@dataclass(frozen=True, slots=True)
class ReleaseAsset:
    """One pinned, SHA-256-verified component hosted on a QUILL release tag."""

    component: str
    tag: str
    filename: str
    sha256: str
    expect_member: str = ""  # a file the unpacked archive must contain
    license: str = ""
    # Upstream version of the bundled content. Recorded so a future update check
    # can notice a newer pinned version and offer it to the user (PRD 10.2.x).
    version: str = ""
    #: Optional full HTTPS mirror URLs, tried in order after the primary release
    #: URL. Same file (same SHA-256), a different host -- so a primary-host
    #: outage never blocks a component. The SHA-256 check makes every mirror
    #: equally safe: a wrong or tampered mirror simply fails verification.
    mirrors: tuple[str, ...] = ()

    @property
    def url(self) -> str:
        return f"{_RELEASE_BASE}/{self.tag}/{self.filename}"

    @property
    def urls(self) -> tuple[str, ...]:
        """The primary GitHub-release URL first, then any mirrors."""
        return (self.url, *self.mirrors)


# Pinned manifest. Add an entry only for a component we are licensed to
# redistribute (e.g. MIT). Each is verified by SHA-256 before use, so the host is
# never blindly trusted. License-unclear components (DECtalk, eSpeak GPL) are NOT
# listed until redistribution is cleared (PRD 10.2.4 open questions).
ASSETS: dict[str, ReleaseAsset] = {
    "whispercpp": ReleaseAsset(
        component="whispercpp",
        tag="assets-v1",
        filename="whisper-bin-x64.zip",
        sha256="7d8be46ecd31828e1eb7a2ecdd0d6b314feafd82163038ab6092594b0a063539",
        expect_member="whisper-cli.exe",
        license="MIT (ggml-org/whisper.cpp v1.9.1)",
        version="v1.9.1",
    ),
    "kokoro": ReleaseAsset(
        component="kokoro",
        tag="assets-v1",
        filename="kokoro-models.zip",
        sha256="c272fd63e98eb18970b14cf1f0ff83becf84d6d874344a37bc52d697e8ddd6c0",
        expect_member="kokoro-v1.0.int8.onnx",
        license="Apache-2.0 (kokoro-onnx model-files-v1.0); already redistributed by QUILL",
        version="model-files-v1.0",
    ),
    # Vosk (Apache-2.0): the optional very-low-resource offline STT engine, hosted
    # as a pip wheel (it bundles libvosk). Unlike the other assets it is a wheel, so
    # it is fetched via fetch_file() (no unpack) and handed to `pip install --no-index`
    # (see engine_install.install_vosk). The Windows wheel is the self-hosted primary;
    # non-Windows falls back to PyPI. This is a byte-identical re-publish of the upstream
    # PyPI wheel (same SHA-256), so `pip install --no-index` of our copy equals a PyPI
    # install. To bump the version, upload the new wheel to assets-v1 and update
    # filename/sha256/version here.
    "vosk": ReleaseAsset(
        component="vosk",
        tag="assets-v1",
        filename="vosk-0.3.45-py3-none-win_amd64.whl",
        sha256="6994ddc68556c7e5730c3b6f6bad13320e3519b13ce3ed2aa25a86724e7c10ac",
        license="Apache-2.0 (alphacep/vosk-api); byte-identical re-publish of the PyPI wheel",
        version="0.3.45",
    ),
    # Braille pack (footprint unbundle): liblouis runtime (lou_translate.exe +
    # liblouis.dll), UEB/BRF translation tables, and brf_profiles.json. ~68 MB
    # uncompressed (highly compressible tables), so it is fetched on demand
    # instead of bundled. A byte-identical re-publish of QUILL's own liblouis
    # pack (LGPL-3.0/GPL-3.0; source and licenses ship inside the zip). Extracted
    # into the app-data braille dir and found by quill.core.braille_pack.
    "braille": ReleaseAsset(
        component="braille",
        tag="assets-v1",
        filename="braille-pack.zip",
        sha256="1f7ce36f0b9bd0564e83d88f7585fb843ff221b8c93d66f5bb90431235c378a4",
        expect_member="lou_translate.exe",
        license="LGPL-3.0/GPL-3.0 (liblouis); QUILL braille pack",
        version="quill-braille-pack",
    ),
    # libmpv (the mpv playback library): the Audio Studio player's optional
    # high-fidelity backend (gapless, exact seeking). Stable-anchored: the
    # shinchiro 2025-12-28 weekly (mpv git a58dd8a), the first prebuilt
    # published after the v0.41.0 stable tag — upstream publishes no DLL of
    # the exact tag, so this is the closest stable artifact (v0.41.0 + one
    # week of post-release fixes; DLL byte-identical to the upstream asset).
    # mpv is GPLv2+; the prebuilt is effectively GPLv3, so the zip ships the
    # GPL texts, mpv's Copyright, and a corresponding-source offer
    # (README-SOURCE.txt) — same posture as the GPL liblouis pack. Never
    # bundled; loaded via ctypes only when the user installs it.
    "libmpv": ReleaseAsset(
        component="libmpv",
        tag="assets-v1",
        filename="libmpv-pack.zip",
        sha256="637c9a3db848f0cb156edf2d869bf5f658ce399f98f1e31b57bda8e2f2c0db9f",
        expect_member="libmpv-2.dll",
        license="GPLv3 (mpv GPLv2+; shinchiro mpv-winbuild prebuilt); source offer in zip",
        version="mpv v0.41.0-era (git a58dd8a, 2025-12-28 weekly)",
    ),
    # Optional Hunspell spell-check dictionaries (PRD 10.2.4). English (en_US) is
    # always bundled inside pyenchant; these add other languages on demand. Each
    # zip holds <lang>.dic/.aff plus the upstream license/readme, byte-pinned to a
    # LibreOffice/dictionaries commit. Discovered at runtime via ENCHANT_CONFIG_DIR
    # (see quill/core/spellcheck.py). The GPL/LGPL/MPL terms permit redistribution
    # with a source offer; the upstream README/LICENSE ships inside each zip.
    "spell-es_ES": ReleaseAsset(
        component="spell-es_ES",
        tag="assets-v1",
        filename="spell-es_ES.zip",
        sha256="8e3a64262d4fc59d5328e6864e24004c5b5559fe9889061c3c7927169b27343c",
        expect_member="es_ES.dic",
        license="GPL-3.0/LGPL-3.0/MPL-2.0 (LibreOffice es_ES / RLA-ES)",
        version="libreoffice-dictionaries 93d537d",
    ),
    "spell-fr_FR": ReleaseAsset(
        component="spell-fr_FR",
        tag="assets-v1",
        filename="spell-fr_FR.zip",
        sha256="012e2cda35ed75b767e77be07d1ac902fb99fc02bbfc2655978baa690c0ad07f",
        expect_member="fr_FR.dic",
        license="MPL-2.0/GPL-3.0/LGPL-3.0 (LibreOffice fr_FR / Dicollecte)",
        version="libreoffice-dictionaries 93d537d",
    ),
    # MathCAT (real math speech, docs/planning/math.md step 3): daisy/MathCATForC
    # publishes prebuilt Windows DLLs, so no Rust build is needed at all -- just
    # a byte-identical re-publish of their libmathcat_c.dll (64-bit Windows) plus
    # the Rules/ speech data it needs at runtime, repackaged into one zip. Loaded
    # via ctypes only when the user installs it (quill.core.math.mathcat_engine);
    # quill.core.math.navigator's template-based reading is the fallback when it
    # is absent.
    "mathcat": ReleaseAsset(
        component="mathcat",
        tag="assets-v1",
        filename="mathcat-pack.zip",
        sha256="5ce409c8b720978f1994e0f125e26d786519d4d16eec4482d10d9380413273f8",
        expect_member="libmathcat_c.dll",
        license="MIT (daisy/MathCATForC); byte-identical re-publish",
        version="v0.7.6-beta.5",
    ),
    # Piper (rhasspy/piper 2023.11.14-2 Windows AMD64): the neural Read Aloud
    # engine, unbundled from the installer (PRD 10.2.x). A byte-identical
    # re-publish (22,477,236 bytes) of the upstream release, self-hosted here so an
    # upstream outage or removal can't break Piper; piper_install prefers this copy
    # (_maybe_fetch_hosted_piper) and falls back to the rhasspy asset. SHA-256
    # pinned and verified.
    "piper": ReleaseAsset(
        component="piper",
        tag="assets-v1",
        filename="piper_windows_amd64.zip",
        sha256="f3c58906402b24f3a96d92145f58acba6d86c9b5db896d207f78dc80811efcea",
        expect_member="piper/piper.exe",
        license="MIT (rhasspy/piper); byte-identical re-publish of the upstream release",
        version="2023.11.14-2",
    ),
    # -------------------------------------------------------------------
    # git / gh (docs/planning/github.md section 2: bundling git and the
    # GitHub CLI so local-git accessibility (quill.core.local_git) and the
    # gh-CLI bridge (quill.core.github.gh_bridge) work for a user who has
    # never installed either). quill.core.git_binaries.resolve_git/resolve_gh
    # already prefer a system install on PATH first -- these three entries
    # exist purely as the fallback for someone who has neither.
    #
    # git-windows is repackaged from upstream MinGit: the official zip spreads
    # cmd/, mingw64/, etc/, usr/ as separate top-level folders with no common
    # parent, but fetch_component() only copies expect_member's immediate
    # *parent folder* into the target (not the whole archive) -- so the raw
    # MinGit zip would silently drop mingw64/etc/usr, which cmd/git.exe needs
    # at runtime. Fixed by re-zipping the full MinGit tree under one wrapper
    # folder ("git/"). expect_member is deliberately "git/LICENSE.txt" (a
    # file that sits directly inside the wrapper, as siblings of cmd/, etc/,
    # mingw64/, usr/) rather than "git/cmd/git.exe" -- anchoring on git.exe
    # itself would resolve hits[0].parent to the "cmd/" folder and only copy
    # that, reproducing the exact bug this repackaging exists to avoid. The
    # installed layout is therefore <target>/cmd/git.exe with <target>/etc,
    # mingw64, usr as siblings -- see quill.core.git_binaries's
    # _vendor_candidate("git"), which expects the nested "cmd/git.exe" path.
    # gh-windows/gh-macos needed no such restructuring (their expect_member's
    # parent folder already contains nothing else).
    "git-windows": ReleaseAsset(
        component="git-windows",
        tag="assets-v1",
        filename="git-windows-pack.zip",
        sha256="bb601200c17139b63b7665d75a85dd2d1ac989119a468c92e972554f4b74a62e",
        expect_member="git/LICENSE.txt",
        license="GPL-2.0 (Git for Windows MinGit; portable, no installer)",
        version="v2.55.0.2",
    ),
    "gh-windows": ReleaseAsset(
        component="gh-windows",
        tag="assets-v1",
        filename="gh-windows-pack.zip",
        sha256="dcc5c3e87454c92eca40923d5a52745dd6949163003bfb8417fb9a77057a340b",
        expect_member="bin/gh.exe",
        license="MIT (cli/cli, the official GitHub CLI)",
        version="v2.96.0",
    ),
    "gh-macos": ReleaseAsset(
        component="gh-macos",
        tag="assets-v1",
        filename="gh-macos-pack.zip",
        sha256="9c1f4d6aa261a09a6f6a11188ee93249d6761d27eff838663d408835a67f245e",
        expect_member="bin/gh",
        license="MIT (cli/cli, the official GitHub CLI)",
        version="v2.96.0",
    ),
}


def is_pinned(asset: ReleaseAsset) -> bool:
    """True only when the asset is safely pinned: a real 64-hex SHA-256 and a URL
    that is not a moving ref (``latest``/``head``/``main``/``master``)."""
    sha = (asset.sha256 or "").strip().lower()
    if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        return False
    low = asset.url.lower()
    return not any(seg in low for seg in ("/latest/", "/head/", "/main/", "/master/"))


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _range_total(headers: object) -> int | None:
    """N from a 416's ``Content-Range: bytes */N``, or None when not stated."""
    getter = getattr(headers, "get", None)
    raw = str(getter("Content-Range") or "") if getter else ""
    tail = raw.strip().rpartition("/")[2]
    return int(tail) if tail.isdigit() else None


def _retry_after(headers: object) -> float | None:
    """Seconds from a ``Retry-After: <seconds>`` header, or None."""
    getter = getattr(headers, "get", None)
    raw = str(getter("Retry-After") or "").strip() if getter else ""
    return float(raw) if raw.isdigit() else None


def _wait(seconds: float, should_cancel: Callable[[], bool] | None) -> None:
    """Back off between retries, but notice a cancel within a quarter second."""
    if should_cancel is None:
        time.sleep(seconds)
        return
    deadline = time.monotonic() + seconds
    while True:
        if should_cancel():
            raise DownloadCancelled("Download cancelled.")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return
        time.sleep(min(0.25, remaining))


def _download_resumable(
    urls: Sequence[str],
    dest: Path,
    progress: ProgressCallback | None,
    *,
    retries: int = 4,
    timeout: float = 60.0,
    should_cancel: Callable[[], bool] | None = None,
    label: str = "Downloading...",
    max_bytes: int = MAX_DOWNLOAD_BYTES,
) -> None:
    """Download the first working URL in ``urls`` (primary, then mirrors) to
    ``dest``.

    Within a URL: retry with backoff, resuming a partial via HTTP Range. When a
    URL exhausts its retries, drop the partial and fall through to the next
    mirror. HTTPS-only. Raises :class:`ReleaseAssetError` only when every URL
    fails, or :class:`DownloadCancelled` immediately if ``should_cancel`` becomes
    true. The SHA-256 check the caller runs afterward makes every mirror safe.

    Only a transient failure is retried (``net_retry.is_transient``): a 404 or
    403 moves straight to the next mirror instead of sleeping 15 seconds first,
    and a 429 waits for its Retry-After. A body longer than its Content-Length
    or than *max_bytes* is refused at once and the partial deleted (#2405).

    GATE-9: this is the module's only network egress; callers gate it on an
    explicit user action and Safe Mode.
    """
    url_list = list(urls)
    if not url_list:
        raise ReleaseAssetError("No download URL for this component.")
    last_error: Exception | None = None
    for url in url_list:
        if not url.lower().startswith("https://"):
            raise ReleaseAssetError("Refusing a non-HTTPS download URL.")
        for attempt in range(retries):
            have = 0
            try:
                if should_cancel is not None and should_cancel():
                    raise DownloadCancelled("Download cancelled.")
                have = dest.stat().st_size if dest.exists() else 0
                request = urllib.request.Request(url)
                if have:
                    request.add_header("Range", f"bytes={have}-")
                with urllib.request.urlopen(  # noqa: S310 - HTTPS enforced
                    request, timeout=timeout, context=verified_ssl_context()
                ) as resp:
                    status = getattr(resp, "status", 200)
                    # If the server ignored Range (200 not 206), restart from zero.
                    append = bool(have) and status == 206
                    if not append:
                        have = 0
                    total = have + int(resp.headers.get("Content-Length") or 0)
                    if total > max_bytes:
                        raise _TooLarge(f"is {total} bytes, over the {max_bytes}-byte limit")
                    downloaded = have
                    with dest.open("ab" if append else "wb") as out:
                        while True:
                            if should_cancel is not None and should_cancel():
                                raise DownloadCancelled("Download cancelled.")
                            chunk = resp.read(_CHUNK)
                            if not chunk:
                                break
                            out.write(chunk)
                            downloaded += len(chunk)
                            if downloaded > max_bytes or (total > have and downloaded > total):
                                raise _TooLarge("sent more bytes than it announced")
                            if progress is not None and total > 0:
                                progress(min(downloaded / total, 0.99), label)
                # A clean early close ends the loop with no error: http.client
                # returns b"" for a short Content-Length body. Raise so the retry
                # resumes with Range and the partial file is kept.
                if total > 0 and downloaded < total:
                    raise OSError("connection closed early")
                return
            except DownloadCancelled:
                raise  # a cancel is never retried — surface it immediately
            except _TooLarge as exc:
                dest.unlink(missing_ok=True)
                raise ReleaseAssetError(f"The download was refused: the server {exc}.") from exc
            except urllib.error.HTTPError as exc:
                if exc.code == 416 and have:
                    # Range Not Satisfiable: the kept partial is as long as the
                    # file (closed after the last byte, before hashing) -- or
                    # longer. Do not retry the same impossible Range four times
                    # and then delete a complete download (#2741). The caller's
                    # SHA-256 check settles whether it is the whole file.
                    remote = _range_total(exc.headers)
                    if remote is None or remote == have:
                        return
                    dest.unlink(missing_ok=True)  # not the same file: start over
                last_error = exc
                if exc.code != 416 and not is_transient(exc):
                    break  # 404/403/...: a retry cannot fix it; try the next mirror
                delay: float = min(2**attempt, 8)
                if exc.code == 429:
                    asked = _retry_after(exc.headers)
                    if asked is not None:
                        if asked > _MAX_RETRY_AFTER:
                            break
                        delay = max(delay, asked)
                _wait(delay, should_cancel)
            except OSError as exc:
                if exc.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", -1)):
                    # A full disk comes back the same on every try, and the
                    # partial it would delete is not the problem.
                    raise ReleaseAssetError(
                        "There is not enough free disk space for this download. "
                        "Free some space and try again."
                    ) from exc
                last_error = exc
                _wait(min(2**attempt, 8), should_cancel)
                continue
            except Exception as exc:  # noqa: BLE001 - retry transient network errors
                last_error = exc
                _wait(min(2**attempt, 8), should_cancel)
        # This URL is exhausted; drop any partial so the next mirror starts clean.
        if dest.exists():
            dest.unlink(missing_ok=True)
    raise ReleaseAssetError(f"Download failed from all sources: {last_error}")


def fetch_component(
    component: str,
    target_dir: Path,
    *,
    progress: ProgressCallback | None = None,
    should_cancel: Callable[[], bool] | None = None,
    label: str = "Downloading...",
) -> Path:
    """Download, verify (SHA-256), and unpack ``component`` into ``target_dir``.

    Atomic: everything happens in a temp dir; the verified files are copied into
    ``target_dir`` only after the checksum passes, so a partial/failed download
    never leaves a half-installed engine. Returns ``target_dir``. Raises
    :class:`ReleaseAssetError` (Safe Mode, unknown/unpinned component, network,
    checksum mismatch, or a malformed archive), or :class:`DownloadCancelled` when
    ``should_cancel`` becomes true, so the caller can degrade cleanly.
    """
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        raise ReleaseAssetError("Downloading components is disabled in Safe Mode.")
    asset = ASSETS.get(component)
    if asset is None:
        raise ReleaseAssetError(f"Unknown component: {component!r}")
    if not is_pinned(asset):
        raise ReleaseAssetError(
            f"Refusing to fetch an unpinned/placeholder asset for {component!r}."
        )

    target = Path(target_dir)
    tmp = Path(tempfile.mkdtemp(prefix="quill-asset-"))
    try:
        archive = tmp / asset.filename
        if progress is not None:
            progress(0.0, label)
        _download_resumable(asset.urls, archive, progress, should_cancel=should_cancel, label=label)

        actual = _sha256_file(archive)
        if actual.lower() != asset.sha256.lower():
            raise ReleaseAssetError(
                f"Checksum mismatch for {asset.filename} "
                f"(expected {asset.sha256[:12]}..., got {actual[:12]}...)."
            )

        if progress is not None:
            progress(0.99, "Installing...")
        extract = tmp / "extract"
        from quill.core.safe_paths import UnsafeArchiveError, safe_extract_zip

        try:
            with zipfile.ZipFile(archive) as zf:
                safe_extract_zip(zf, extract)
        except UnsafeArchiveError as exc:
            raise ReleaseAssetError(f"{asset.filename} was refused: {exc}") from exc

        source_dir = extract
        if asset.expect_member:
            hits = list(extract.rglob(asset.expect_member))
            if not hits:
                raise ReleaseAssetError(f"{asset.filename} did not contain {asset.expect_member}.")
            source_dir = hits[0].parent

        target.mkdir(parents=True, exist_ok=True)
        try:
            _install_tree(source_dir, target)
        except ComponentInstallError as exc:
            raise ReleaseAssetError(str(exc)) from exc
        if progress is not None:
            progress(1.0, "Done.")
        return target
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def fetch_file(
    component: str,
    dest_dir: Path,
    *,
    progress: ProgressCallback | None = None,
    should_cancel: Callable[[], bool] | None = None,
    label: str = "Downloading...",
) -> Path:
    """Download + SHA-256 verify a single-file ``component`` **without** unpacking.

    For assets installed by another tool rather than extracted — a Python wheel
    handed to ``pip install --no-index``, say. Returns the verified file's path
    inside ``dest_dir``. Same pinning, Safe-Mode, checksum, atomic-temp, and
    resumable-download guarantees as :func:`fetch_component`.
    """
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        raise ReleaseAssetError("Downloading components is disabled in Safe Mode.")
    asset = ASSETS.get(component)
    if asset is None:
        raise ReleaseAssetError(f"Unknown component: {component!r}")
    if not is_pinned(asset):
        raise ReleaseAssetError(
            f"Refusing to fetch an unpinned/placeholder asset for {component!r}."
        )

    dest = Path(dest_dir)
    tmp = Path(tempfile.mkdtemp(prefix="quill-asset-"))
    try:
        archive = tmp / asset.filename
        if progress is not None:
            progress(0.0, label)
        _download_resumable(asset.urls, archive, progress, should_cancel=should_cancel, label=label)

        actual = _sha256_file(archive)
        if actual.lower() != asset.sha256.lower():
            raise ReleaseAssetError(
                f"Checksum mismatch for {asset.filename} "
                f"(expected {asset.sha256[:12]}..., got {actual[:12]}...)."
            )

        dest.mkdir(parents=True, exist_ok=True)
        final = dest / asset.filename
        shutil.copy2(archive, final)
        if progress is not None:
            progress(1.0, "Done.")
        return final
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def download_verified(
    urls: Sequence[str] | str,
    dest: Path,
    *,
    sha256: str = "",
    progress: ProgressCallback | None = None,
    should_cancel: Callable[[], bool] | None = None,
    label: str = "Downloading...",
    retries: int = 4,
    timeout: float = 60.0,
    partial: Path | None = None,
) -> Path:
    """Download a single file from *urls* (primary + mirrors) to *dest*, and --
    when *sha256* is given -- verify it. The one hardened download path every
    tool shares, for URLs that are NOT release-tag assets (an upstream vendor
    zip, an installer .exe/.msi): retry/backoff, HTTP-Range resume, mirror
    fallback, HTTPS-only, and atomic (stage in a temp dir, verify, then move
    into place). Safe-Mode gated. Returns *dest*.

    Pass ``sha256=""`` only for a source with no stable checksum (a moving
    "latest" URL); pin a SHA wherever one exists.

    *partial*, when given, is where the bytes are staged instead of a temporary
    folder, and it is **kept** when the download is cancelled or the program
    closes part-way, so the next call resumes it (HTTP Range); a checksum
    mismatch deletes it, and so does a source that fails every retry. Large
    optional downloads (dictation's speech models) use it.
    """
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        raise ReleaseAssetError("Downloading components is disabled in Safe Mode.")
    url_list = [urls] if isinstance(urls, str) else list(urls)
    dest = Path(dest)
    tmp = Path(tempfile.mkdtemp(prefix="quill-dl-"))
    try:
        staged = Path(partial) if partial is not None else tmp / (dest.name or "download.bin")
        if progress is not None:
            progress(0.0, label)
        _download_resumable(
            url_list,
            staged,
            progress,
            retries=retries,
            timeout=timeout,
            should_cancel=should_cancel,
            label=label,
        )
        if sha256:
            actual = _sha256_file(staged)
            if actual.lower() != sha256.lower():
                staged.unlink(missing_ok=True)
                raise ReleaseAssetError(
                    f"Checksum mismatch for {dest.name} "
                    f"(expected {sha256[:12]}..., got {actual[:12]}...)."
                )
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.is_file():  # a caller may pre-create the target (e.g. mkstemp)
            dest.unlink()
        shutil.move(str(staged), str(dest))
        if progress is not None:
            progress(1.0, "Done.")
        return dest
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
