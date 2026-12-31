"""Build QUILL Player's plugin support download: pedalboard and PyAV in one zip.

The portable Player does not carry the two packages; it offers this zip when
plugins are turned on (``quill/core/media/plugin_host/support.py``)::

    python scripts/build_plugin_support.py
        # downloads the two pinned wheels and writes dist/plugin-support/<name>.zip
    python scripts/build_plugin_support.py --wheels FOLDER
        # the same from wheels already on disk, with no network
    python scripts/build_plugin_support.py --url https://github.com/.../<name>.zip
        # after publishing: also writes the address, checksum and size to support.json

The versions come from ``pyproject.toml`` and the Python version from
``support.json``. The same wheels always give the same zip, byte for byte. This
script publishes nothing: upload the zip to a QUILL GitHub release yourself,
then run it again with ``--url``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from quill.core.media.plugin_host.support import parse_manifest  # noqa: E402

MANIFEST = REPO_ROOT / "quill" / "data" / "player_plugins" / "support.json"
#: A fixed file date, so that a rebuild is the same file.
_DATE = (2026, 1, 1, 0, 0, 0)


def pinned(names: tuple[str, ...], pyproject: Path = REPO_ROOT / "pyproject.toml") -> list[str]:
    """``["pedalboard==0.9.26", "av==19.0.2"]``, as ``pyproject.toml`` pins them."""
    text = pyproject.read_text(encoding="utf-8")
    pins = []
    for name in names:
        found = re.search(rf'"({re.escape(name)}==[0-9][^";\s]*)', text)
        if found is None:
            raise SystemExit(f"pyproject.toml does not pin {name}.")
        pins.append(found.group(1))
    return pins


def download(pins: list[str], python: str, platform: str, folder: Path) -> None:
    subprocess.run(  # noqa: S603 - our own interpreter and pinned names
        [sys.executable, "-m", "pip", "download", "--quiet", "--no-deps"]
        + ["--only-binary", ":all:", "--python-version", python, "--platform", platform]
        + ["--dest", str(folder), *pins],
        check=True,
    )


def wheel_for(pin: str, folder: Path) -> Path:
    name, _, version = pin.partition("==")
    found = sorted(folder.glob(f"{name}-{version}-*.whl"))
    if len(found) != 1:
        raise SystemExit(f"Expected one wheel for {pin} in {folder}; found {len(found)}.")
    return found[0]


def build_zip(wheels: list[Path], output: Path) -> Path:
    """Every file of *wheels*, sorted and dated alike, in one zip."""
    output.parent.mkdir(parents=True, exist_ok=True)
    files: dict[str, bytes] = {}
    for wheel in wheels:
        with zipfile.ZipFile(wheel) as source:
            for info in source.infolist():
                if info.is_dir():
                    continue
                if ".data/" in info.filename or info.filename in files:
                    raise SystemExit(f"{wheel.name}: cannot place {info.filename}.")
                files[info.filename] = source.read(info)
    with zipfile.ZipFile(output, "w") as target:
        for name in sorted(files):
            entry = zipfile.ZipInfo(name, date_time=_DATE)
            entry.compress_type = zipfile.ZIP_DEFLATED
            target.writestr(entry, files[name], compresslevel=9)
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--wheels", type=Path, help="a folder of wheels, instead of downloading")
    parser.add_argument("--output", type=Path, default=REPO_ROOT / "dist" / "plugin-support")
    parser.add_argument("--url", default="", help="where the zip was published; fills support.json")
    args = parser.parse_args(argv)
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    package = parse_manifest(payload)[0]
    pins = pinned(package.provides)
    name = (
        f"quill-player-plugin-support-{package.version}"
        f"-py{package.python.replace('.', '')}-{package.platform}.zip"
    )
    with tempfile.TemporaryDirectory(prefix="quill-plugin-support-") as scratch:
        folder = args.wheels or Path(scratch)
        if args.wheels is None:
            download(pins, package.python, package.platform, folder)
        built = build_zip([wheel_for(pin, folder) for pin in pins], args.output / name)
    data = built.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    print(f"{built}\nsize {len(data)}\nsha256 {digest}")
    if args.url:
        payload["packages"][0].update(url=args.url, sha256=digest, size=len(data))
        parse_manifest(payload)  # refuses an address Player would refuse
        MANIFEST.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"Updated {MANIFEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
