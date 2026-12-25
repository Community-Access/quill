"""List the copyleft components a release ships, and where their source is.

Every GPL, AGPL or LGPL component in a QuillVille release owes its exact
Corresponding Source (GPLv3/AGPLv3 section 6, LGPL's source terms). The
licensing review of 2026-11-01 settled the mechanism: one source bundle per
release, published beside the binaries. This script is the first half of
that bundle. Given the runtime build folder it:

* lists every GPL/AGPL/LGPL component from the notice catalogue
  (``quill/data/third_party/components.json``) that ships in the product,
  with its exact version -- read from the build's own ``*.dist-info`` folders
  and bundled licence files where it can, from the catalogue otherwise, and
  says which;
* names the matching source archive for each one: the PyPI sdist for a
  Python package, the upstream tag archive for a native library (libmpv,
  x265, libheif, libde265, the MSYS2 GCC runtime, FFmpeg, eSpeak NG and the
  rest), and ``git archive`` of QUILL itself at the release commit;
* writes ``copyleft-sources.json`` (the manifest) and ``copyleft-sources.txt``
  (the same list as plain text, with the commands to fetch each archive).

It never touches the network unless ``--download`` is given; then it fetches
every archive it can into ``<out>/sources``. Build-only tools (PyInstaller,
the Pandoc that renders the docs) are not distributed and are left out.

Usage::

    python scripts/collect_copyleft_sources.py --product radio \\
        --build-dir standalone/runtime/dist/QuillVilleRuntime --out dist/sources
    python scripts/collect_copyleft_sources.py --product quill --out dist/sources --download
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from quill.core.third_party_notices import Catalogue, Component, load_catalogue  # noqa: E402

#: The licences whose terms require us to offer source.
COPYLEFT = frozenset({"GPL-2.0", "GPL-3.0", "AGPL-3.0", "LGPL-2.1", "LGPL-3.0"})

#: Not distributed: used on the build machine only.
_NOT_SHIPPED = frozenset({"build-only"})

MANIFEST_JSON = "copyleft-sources.json"
MANIFEST_TXT = "copyleft-sources.txt"


@dataclass
class Source:
    """One archive to fetch: a PyPI sdist (``pypi``) or a URL (``url``)."""

    label: str
    version: str
    kind: str  # "pypi" | "url" | "git-archive" | "note"
    url: str = ""
    command: str = ""
    sha256: str = ""
    version_from: str = "catalogue"


@dataclass
class Entry:
    id: str
    name: str
    licences: list[str]
    delivery: str
    version: str
    version_from: str
    sources: list[Source] = field(default_factory=list)


# -- what the build folder can tell us -------------------------------------------


def build_versions(build_dir: Path | None) -> dict[str, str]:
    """Distribution name (normalised) -> version, from ``*.dist-info`` folders."""
    found: dict[str, str] = {}
    if build_dir is None or not build_dir.is_dir():
        return found
    for info in build_dir.rglob("*.dist-info"):
        match = re.match(r"^(.+?)-([^-]+)\.dist-info$", info.name)
        if match:
            found[_norm(match.group(1))] = match.group(2)
    return found


def bundled_heif_sources(build_dir: Path | None) -> dict[str, str]:
    """libheif/libde265/x265 -> their "Source code:" URL, from pillow-heif's own list."""
    sources: dict[str, str] = {}
    if build_dir is None or not build_dir.is_dir():
        return sources
    for path in build_dir.rglob("LICENSES_bundled.txt"):
        name = ""
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("Name:"):
                name = line.split(":", 1)[1].strip()
            elif "Source code:" in line and name:
                sources[name] = line.split("Source code:", 1)[1].strip()
        if sources:
            break
    return sources


def gcc_versions(build_dir: Path | None) -> list[str]:
    """Every GCC version stamped in the bundled libgcc/libstdc++ DLLs (sorted)."""
    versions: set[str] = set()
    if build_dir is None or not build_dir.is_dir():
        return []
    for pattern in ("libstdc++*.dll", "libgcc_s_seh*.dll"):
        for dll in build_dir.rglob(pattern):
            data = dll.read_bytes()
            for match in re.finditer(rb"GCC: \([^)]*\) (\d+\.\d+\.\d+)", data):
                versions.add(match.group(1).decode("ascii"))
    return sorted(versions)


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


# -- where each component's source lives -------------------------------------------


def _pypi(name: str, version: str, version_from: str, *, url: str = "", sha: str = "") -> Source:
    return Source(
        label=f"{name} {version} (PyPI sdist)",
        version=version,
        kind="pypi",
        url=url or f"https://pypi.org/project/{name}/{version}/#files",
        command=f"python -m pip download --no-deps --no-binary :all: {name}=={version}",
        sha256=sha,
        version_from=version_from,
    )


def _url(label: str, version: str, url: str, version_from: str = "catalogue") -> Source:
    return Source(label=label, version=version, kind="url", url=url, version_from=version_from)


def _note(label: str, text: str) -> Source:
    return Source(label=label, version="", kind="note", command=text)


def native_sources(item: Component, build_dir: Path | None) -> list[Source]:
    """Upstream source archives for the native (non-PyPI) copyleft components."""
    heif = bundled_heif_sources(build_dir)
    if item.id == "pillow-heif":
        out = []
        for name, default in (
            ("libheif", "https://github.com/strukturag/libheif/tree/v1.23.6"),
            ("libde265", "https://github.com/strukturag/libde265/tree/v1.1.3"),
            ("x265", "https://github.com/Multicorewareinc/x265/tree/4.3"),
        ):
            url = heif.get(name, default)
            tag = url.rstrip("/").rsplit("/", 1)[-1]
            repo = url.split("/tree/", 1)[0]
            out.append(
                _url(
                    f"{name} {tag} (bundled in pillow-heif)",
                    tag,
                    f"{repo}/archive/refs/tags/{tag}.tar.gz",
                    "build" if name in heif else "catalogue",
                )
            )
        return out
    if item.id == "mingw-runtime":
        found = gcc_versions(build_dir)
        versions = found or ["16.2.0", "13.1.0", "12.2.0"]
        return [
            _url(
                f"MSYS2 mingw-w64-gcc {v} source package (libgcc, libstdc++)",
                v,
                "https://repo.msys2.org/mingw/sources/",
                "build" if found else "catalogue",
            )
            for v in versions
        ]
    table: dict[str, list[Source]] = {
        "libmpv": [
            _url(
                "mpv at commit a58dd8a (the shinchiro mpv-winbuild-cmake build of 2025-12-28)",
                "a58dd8a",
                "https://github.com/mpv-player/mpv/archive/a58dd8a.tar.gz",
            ),
            _note(
                "mpv-winbuild-cmake and its pinned dependencies",
                "Add the shinchiro mpv-winbuild-cmake commit used for this libmpv and the "
                "source tarballs that build fetched (FFmpeg, libass and the rest).",
            ),
        ],
        "ffmpeg": [
            _url("FFmpeg 8.1.2", "8.1.2", "https://ffmpeg.org/releases/ffmpeg-8.1.2.tar.xz")
        ],
        "espeak-ng": [
            _url(
                "eSpeak NG 1.52.0",
                "1.52.0",
                "https://github.com/espeak-ng/espeak-ng/archive/refs/tags/1.52.0.tar.gz",
            )
        ],
        "kokoro": [
            _pypi("phonemizer", "3.4.0", "catalogue"),
            _pypi("espeakng-loader", "0.2.4", "catalogue"),
        ],
        "pandoc": [
            _url(
                "Pandoc 3.10", "3.10", "https://github.com/jgm/pandoc/archive/refs/tags/3.10.tar.gz"
            )
        ],
        "liblouis": [
            _url(
                "liblouis 3.38.0",
                "3.38.0",
                "https://github.com/liblouis/liblouis/releases/download/v3.38.0/liblouis-3.38.0.tar.gz",
            )
        ],
        "git-gh": [
            _url(
                "Git for Windows 2.55.0.windows.2 (MinGit)",
                "2.55.0.windows.2",
                "https://github.com/git-for-windows/git/archive/refs/tags/v2.55.0.windows.2.tar.gz",
            )
        ],
        "hunspell-dictionaries": [
            _url(
                "LibreOffice dictionaries at commit 93d537d",
                "93d537d",
                "https://github.com/LibreOffice/dictionaries/archive/93d537d.tar.gz",
            )
        ],
        "th-en-us": [
            _note("English thesaurus data", "Carried in the QUILL source archive (quill/data).")
        ],
        # The Practice Site. The npm packages ship as readable JavaScript, but
        # @php-wasm/node-8-3 carries a compiled .wasm: its source is the
        # Playground monorepo at the same tag, which builds every package.
        "wp-playground-cli": [
            _url(
                "WordPress Playground v3.1.64 (the CLI and every @wp-playground package)",
                "3.1.64",
                "https://github.com/WordPress/wordpress-playground/archive/refs/tags/v3.1.64.tar.gz",
            )
        ],
        "php-wasm": [
            _url(
                "WordPress Playground v3.1.64 (@php-wasm/node-8-3 and its PHP build scripts)",
                "3.1.64",
                "https://github.com/WordPress/wordpress-playground/archive/refs/tags/v3.1.64.tar.gz",
            )
        ],
        "wordpress-core-practice-site": [
            _url(
                "WordPress 7.1.4",
                "7.1.4",
                "https://wordpress.org/wordpress-7.1.4.zip",
            )
        ],
    }
    return table.get(item.id, [_note(item.name, "No source archive is known; add one here.")])


#: pedalboard v0.9.26's git submodules, at the commits that tag pins (read from
#: the GitHub tree on 2026-12-24). A GitHub tag archive leaves submodules out, and
#: pedalboard has never published an sdist, so each is fetched on its own. FFTW,
#: libFLAC and dr_wav are vendored in-tree and arrive with the tag archive.
PEDALBOARD_SUBMODULES: tuple[tuple[str, str, str], ...] = (
    (
        "JUCE 6 (with the VST3 SDK)",
        "juce-framework/JUCE",
        "ddaa09110392a4419fecbb6d3022bede89b7e841",
    ),
    ("Rubber Band", "BreakfastQuay/Rubberband", "2be46b0dffb13273a67396c77bc9278736bb03d2"),
    ("LAME", "lameproject/lame", "1f5cc9487284d5950343aa5d4f70de433468070a"),
    ("libgsm", "timothytylee/libgsm", "98f1708fb5e06a0dfebd58a3b40d610823db9715"),
    ("pybind11", "pybind/pybind11", "0c69e1eb2177fa8f8580632c7b1f97fdb606ce8f"),
)


def pedalboard_sources(version: str, origin: str) -> list[Source]:
    """pedalboard's tag archive and each submodule archive it builds from."""
    out = [
        _url(
            f"pedalboard v{version} (tag archive; vendors FFTW, libFLAC and dr_wav in-tree)",
            version,
            f"https://github.com/spotify/pedalboard/archive/refs/tags/v{version}.tar.gz",
            origin,
        )
    ]
    for label, repo, commit in PEDALBOARD_SUBMODULES:
        out.append(
            _url(
                f"{label} at commit {commit[:9]} (pedalboard v{version} submodule)",
                commit[:9],
                f"https://github.com/{repo}/archive/{commit}.tar.gz",
            )
        )
    return out


def pyav_ffmpeg_sources() -> list[Source]:
    """The FFmpeg build inside PyAV 19.0.1's Windows wheel (av.libs).

    PyAV 19.0.1 pins pyav-ffmpeg release 9.0.2-1 (its scripts/ffmpeg-latest.json);
    that repository's scripts/pkg.py names every upstream tarball, and its
    patches/ffmpeg.patch is the configure change that links x264 and x265 into
    an FFmpeg that reports itself LGPL-3.0.
    """
    return [
        _url(
            "pyav-ffmpeg 9.0.2-1 (the build scripts and patches for PyAV's FFmpeg)",
            "9.0.2-1",
            "https://github.com/PyAV-Org/pyav-ffmpeg/archive/refs/tags/9.0.2-1.tar.gz",
        ),
        _url("FFmpeg 9.0.2 (in PyAV)", "9.0.2", "https://ffmpeg.org/releases/ffmpeg-9.0.2.tar.xz"),
        _url(
            "x264 at commit b35605ace (in PyAV)",
            "b35605ace",
            "https://code.videolan.org/videolan/x264/-/archive/"
            "b35605ace3ddf7c1a5d67a2eb553f034aef41d55/"
            "x264-b35605ace3ddf7c1a5d67a2eb553f034aef41d55.tar.bz2",
        ),
        _url(
            "x265 4.3 (in PyAV)",
            "4.3",
            "https://github.com/Multicorewareinc/x265/releases/download/4.3/x265_4.3.tar.gz",
        ),
        _url(
            "lamer 3.101.0, a LAME fork (in PyAV)",
            "3.101.0",
            "https://github.com/basswood-io/lamer/archive/refs/tags/v3.101.0.tar.gz",
        ),
        _note(
            "libiconv and the MinGW-w64 runtime in PyAV's av.libs",
            "Copied from the MinGW-w64 toolchain on PyAV's Windows build runner "
            "(pyav-ffmpeg scripts/build-ffmpeg.py); use the MSYS2 source packages "
            "(https://repo.msys2.org/mingw/sources/) matching libiconv-2.dll and the GCC runtime.",
        ),
    ]


def python_sources(item: Component, versions: dict[str, str]) -> list[Source]:
    built = versions.get(_norm(item.pypi))
    version = built or item.version
    origin = "build" if built else "catalogue"
    if item.id == "pywin32":  # no sdist on PyPI; the tag archive is the source
        return [
            _url(
                f"pywin32 build {version}",
                version,
                f"https://github.com/mhammond/pywin32/archive/refs/tags/b{version}.tar.gz",
                origin,
            )
        ]
    if item.id == "pedalboard":  # no sdist on PyPI: the tag, plus the submodules it pins
        return pedalboard_sources(version, origin)
    url = item.source_url if item.source_url and version in item.source_url else ""
    sha = item.source_sha256 if url else ""
    out = [_pypi(item.pypi, version, origin, url=url, sha=sha)]
    if item.id == "pyav":  # the sdist is PyAV's Cython only; FFmpeg comes from pyav-ffmpeg
        out += pyav_ffmpeg_sources()
    if item.id == "pyenchant":
        out.append(
            _note(
                "PyEnchant payload libraries",
                "Enchant, GLib, libiconv, gettext (libintl), Hunspell and PCRE2 from the MSYS2 "
                "source packages (https://repo.msys2.org/mingw/sources/) matching the DLLs in "
                "enchant/data/mingw64/bin.",
            )
        )
    return out


def quill_source(commit: str) -> Source:
    return Source(
        label=f"QUILL at {commit}, with uv.lock and vendor/wheels",
        version=commit,
        kind="git-archive",
        url="https://github.com/Community-Access/quill",
        command=f"git archive --format=zip -o quill-{commit}-source.zip {commit}",
    )


def release_commit() -> str:
    try:
        done = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return "<release commit>"
    return done.stdout.strip() or "<release commit>"


# -- the manifest ---------------------------------------------------------------


def collect(
    catalogue: Catalogue, product: str | None, build_dir: Path | None = None
) -> list[Entry]:
    """Every copyleft component that ships in *product* (None: the whole family)."""
    versions = build_versions(build_dir)
    entries: list[Entry] = []
    for item in catalogue.for_product(product):
        copyleft = [key for key in item.licenses if key in COPYLEFT]
        if not copyleft or item.delivery in _NOT_SHIPPED:
            continue
        sources = python_sources(item, versions) if item.pypi else native_sources(item, build_dir)
        if item.id == "pillow-heif":  # the wheel's GPL/LGPL libraries have their own sources
            sources += native_sources(item, build_dir)
        first = next((s for s in sources if s.kind != "note"), None)
        built = bool(item.pypi and versions.get(_norm(item.pypi)))
        entries.append(
            Entry(
                id=item.id,
                name=item.name,
                licences=list(item.licenses),
                delivery=item.delivery,
                version=first.version if (first and built) else item.version,
                version_from="build" if built else "catalogue",
                sources=sources,
            )
        )
    return entries


def manifest(
    entries: list[Entry], *, product: str | None, commit: str, build_dir: Path | None
) -> dict[str, object]:
    return {
        "product": product or "all",
        "quill_commit": commit,
        "build_dir": str(build_dir) if build_dir else "",
        "quill_source": asdict(quill_source(commit)),
        "components": [asdict(entry) for entry in entries],
    }


def render_text(data: dict[str, object]) -> str:
    lines = [
        f"Copyleft components and their source, product: {data['product']}",
        f"QUILL commit: {data['quill_commit']}",
        "",
        "Versions marked (build) were read from the build folder; (catalogue) from",
        "quill/data/third_party/components.json. Check every (catalogue) one against",
        "what shipped before publishing the source bundle.",
        "",
        "QUILL itself:",
    ]
    quill = data["quill_source"]
    assert isinstance(quill, dict)
    lines.append(f"- {quill['label']}: {quill['command']}")
    components = data["components"]
    assert isinstance(components, list)
    for entry in components:
        lines.append("")
        lines.append(
            f"{entry['name']} {entry['version']} ({entry['version_from']}), "
            f"licences {', '.join(entry['licences'])}, {entry['delivery']}:"
        )
        for source in entry["sources"]:
            if source["kind"] == "note":
                lines.append(f"- {source['label']}: {source['command']}")
                continue
            line = f"- {source['label']}: {source['url']}"
            if source["command"]:
                line += f"  ({source['command']})"
            if source["sha256"]:
                line += f"  sha256 {source['sha256']}"
            lines.append(line)
    return "\n".join(lines) + "\n"


def write(data: dict[str, object], out: Path) -> tuple[Path, Path]:
    out.mkdir(parents=True, exist_ok=True)
    as_json = out / MANIFEST_JSON
    as_text = out / MANIFEST_TXT
    as_json.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    as_text.write_text(render_text(data), encoding="utf-8", newline="\n")
    return as_json, as_text


#: Seconds a stalled archive host may stay silent before the transfer fails.
#: A socket timeout, so a slow download that is still moving completes.
DOWNLOAD_TIMEOUT = 60

#: Seconds one ``pip download`` may take in all, sdist resolution included.
PIP_TIMEOUT = 600


class ChecksumMismatch(Exception):
    """A fetched archive is not the one the manifest records."""


def _verify(path: Path, expected: str) -> None:
    """Raise unless *path* hashes to *expected* (nothing to check when none is recorded)."""
    if not expected:
        return
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual.lower() != expected.lower():
        raise ChecksumMismatch(f"sha256 {actual} does not match the recorded {expected}")


def _fetch_url(url: str, target: Path, sha256: str) -> None:
    """Fetch *url* to a temporary file beside *target*, verify it, then replace.

    A stalled host times out, and a failed or mismatched transfer leaves an
    archive already at *target* exactly as it was, with no partial file beside it.
    """
    handle, temp_name = tempfile.mkstemp(
        dir=target.parent, prefix=f".{target.name}.", suffix=".part"
    )
    temp = Path(temp_name)
    try:
        with os.fdopen(handle, "wb") as sink:
            with urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT) as response:  # noqa: S310 - https only
                shutil.copyfileobj(response, sink, 1 << 20)
        _verify(temp, sha256)
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


def _fetch_pypi(name_version: str, folder: Path, sha256: str) -> str:
    """``pip download`` one sdist into a scratch folder, verify it, then replace."""
    scratch = Path(tempfile.mkdtemp(dir=folder, prefix=".pip-"))
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "download", "--no-deps"]
            + ["--timeout", str(DOWNLOAD_TIMEOUT), "--no-binary", ":all:", name_version]
            + ["-d", str(scratch)],
            check=True,
            timeout=PIP_TIMEOUT,
        )
        fetched = [path for path in scratch.iterdir() if path.is_file()]
        if len(fetched) != 1:
            raise RuntimeError(f"pip download produced {len(fetched)} files, expected one")
        _verify(fetched[0], sha256)
        os.replace(fetched[0], folder / fetched[0].name)
        return fetched[0].name
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def download(data: dict[str, object], out: Path) -> int:
    """Fetch every archive into ``out/sources``; return how many failed."""
    folder = out / "sources"
    folder.mkdir(parents=True, exist_ok=True)
    failed = 0
    components = data["components"]
    assert isinstance(components, list)
    for entry in components:
        for source in entry["sources"]:
            try:
                if source["kind"] == "pypi":
                    name_version = source["command"].rsplit(" ", 1)[-1]
                    name = _fetch_pypi(name_version, folder, source.get("sha256", ""))
                    print(f"  fetched {name}")
                elif source["kind"] == "url" and not source["url"].endswith("/"):
                    target = folder / source["url"].rsplit("/", 1)[-1]
                    _fetch_url(source["url"], target, source.get("sha256", ""))
                    print(f"  fetched {target.name}")
            except Exception as error:  # noqa: BLE001 - report every miss, keep going
                failed += 1
                print(f"  FAILED {source['label']}: {error}", file=sys.stderr)
    return failed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--product", default="", help="catalogue product key (default: all)")
    parser.add_argument("--build-dir", type=Path, help="the runtime or app build folder")
    parser.add_argument("--out", type=Path, required=True, help="where to write the manifest")
    parser.add_argument("--commit", default="", help="QUILL release commit (default: HEAD)")
    parser.add_argument(
        "--download", action="store_true", help="also fetch every source archive (network)"
    )
    args = parser.parse_args(argv)
    catalogue = load_catalogue()
    product = args.product or None
    if product and product not in catalogue.products:
        print(f"Unknown product {product!r}; choose from {', '.join(catalogue.products)}.")
        return 2
    if args.build_dir is not None and not args.build_dir.is_dir():
        print(f"No build folder at {args.build_dir}; versions come from the catalogue.")
    entries = collect(catalogue, product, args.build_dir)
    data = manifest(
        entries, product=product, commit=args.commit or release_commit(), build_dir=args.build_dir
    )
    as_json, as_text = write(data, args.out)
    print(f"{len(entries)} copyleft components; manifest {as_json}; list {as_text}")
    if args.download:
        failed = download(data, args.out)
        if failed:
            print(f"{failed} archive(s) could not be fetched; see above.")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
