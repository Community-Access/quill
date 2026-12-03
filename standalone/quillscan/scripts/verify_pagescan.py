"""Verify the locked PageScan Windows wheel before packaging or installation."""

import argparse
import hashlib
import struct
from pathlib import Path
from zipfile import ZipFile

X64_HASH = "9233cf62e66c81c40c6ce3e79bfccb983d21627c4dbadc43247096e27530f6e9"
MACHINES = {"amd64": 0x8664, "arm64": 0xAA64}
DIST_INFO = "pneuma_pagescan-0.1.0.dist-info"
NOTICES = {
    "LICENSE": "68454a35d512bf61ddc4747a371ad8db9a2f8c0afd28aabcaa07f7f5b2900363",
    "THIRD-PARTY-LICENSES.html": "a476f8c1d190b129263f6d01a897ea5ad8686f0a14470c3042ba3bea9e39219e",
}


def verify(wheel: Path, arch: str) -> str:
    tag = f"cp39-abi3-win_{arch}"
    if wheel.name != f"pneuma_pagescan-0.1.0-{tag}.whl":
        raise ValueError("Unexpected wheel name or architecture tag")
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if arch == "amd64" and digest != X64_HASH:
        raise ValueError("Wheel differs from published x64 SHA-256")
    with ZipFile(wheel) as archive:
        tags = archive.read(f"{DIST_INFO}/WHEEL").decode().splitlines()
        if f"Tag: {tag}" not in tags:
            raise ValueError("Incompatible internal wheel tag")
        for name, expected in NOTICES.items():
            notice = archive.read(f"{DIST_INFO}/licenses/{name}")
            if hashlib.sha256(notice.replace(b"\r\n", b"\n")).hexdigest() != expected:
                raise ValueError(f"Unexpected license notice: {name}")
        native = archive.read("pagescan/_native.pyd")
        if native[:2] != b"MZ" or len(native) < 64:
            raise ValueError("Invalid Windows extension")
        offset = struct.unpack_from("<I", native, 60)[0]
        if native[offset : offset + 6] != b"PE\0\0" + struct.pack("<H", MACHINES[arch]):
            raise ValueError("Extension machine type differs from target architecture")
    return digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arch", choices=MACHINES)
    parser.add_argument("wheel", type=Path)
    args = parser.parse_args()
    print(verify(args.wheel, args.arch))
