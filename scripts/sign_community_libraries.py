"""Sign Inkwell's community libraries with the family's feed key.

Inkwell fetches ``docs/site/libraries/index.json`` and each library it lists
together with ``<file>.sig``, and uses a file only when
:func:`quill.core.updater.feed.verify_feed_bytes` accepts that signature
under the update feeds' public key
(:func:`quill.core.expansion.libraries.web.fetch_signed`). So every
``.json`` file in that folder gets a detached, minisign-shaped ``.sig``
sidecar made by :func:`quill.core.updater.feed_publish.sign_bytes` over the
file's exact bytes, the same format as the v2 release feeds.

The seed is ``QUILL_FEED_SIGNING_KEY``, held only as a secret of the
``release-feed-signing`` environment; ``.github/workflows/release-feeds.yml``'s
sign job runs this there (input ``sign_libraries``, or whenever a library is
not signed). Without the secret this script signs nothing and exits 1, and it
refuses to keep a signature the bundled public key does not verify, so it can
never publish one Inkwell would reject. Ed25519 signatures are deterministic,
so re-signing an unchanged file writes the same ``.sig``.

Usage::

    QUILL_FEED_SIGNING_KEY=<base64 seed> python scripts/sign_community_libraries.py
    python scripts/sign_community_libraries.py --verify            # present signatures verify
    python scripts/sign_community_libraries.py --verify --require  # and every file has one
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))

LIBRARIES = _ROOT / "docs" / "site" / "libraries"
ENV_KEY = "QUILL_FEED_SIGNING_KEY"


def signed_files(folder: Path = LIBRARIES) -> list[Path]:
    """The files that need a signature: the index and every library."""
    return sorted(p for p in folder.glob("*.json") if p.is_file())


def problems(
    folder: Path = LIBRARIES, *, require: bool, keys: Sequence[bytes] | None = None
) -> list[str]:
    """What is wrong with the folder's signatures; empty when all is well."""
    from quill.core.updater.feed import verify_feed_bytes

    found: list[str] = []
    files = signed_files(folder)
    if not files:
        found.append(f"{folder.name}: no library files")
    for path in files:
        sig = path.with_name(path.name + ".sig")
        if not sig.is_file():
            if require:
                found.append(f"{path.name}: not signed")
            continue
        if not verify_feed_bytes(path.read_bytes(), sig.read_text(encoding="ascii"), keys):
            found.append(f"{path.name}: the signature does not verify")
    names = {p.name for p in files}
    for sig in sorted(folder.glob("*.sig")):
        if sig.name.removesuffix(".sig") not in names:
            found.append(f"{sig.name}: a signature for a file that is not there")
    return found


def sign_all(folder: Path, seed: bytes, *, keys: Sequence[bytes] | None = None) -> int:
    """Sign every file in *folder*; refuse (and write nothing) if a signature would not verify."""
    from quill.core.updater.feed import verify_feed_bytes
    from quill.core.updater.feed_publish import sign_bytes

    made: dict[Path, str] = {}
    for path in signed_files(folder):
        data = path.read_bytes()
        text = sign_bytes(data, seed)
        if not verify_feed_bytes(data, text, keys):
            raise SystemExit(
                f"The signing key does not match the public key Inkwell carries; "
                f"nothing was written ({path.name})."
            )
        made[path.with_name(path.name + ".sig")] = text
    for sig, text in made.items():
        sig.write_bytes(text.encode("ascii"))
    return len(made)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="check the signatures only")
    parser.add_argument(
        "--require", action="store_true", help="with --verify: every file must be signed"
    )
    parser.add_argument("--folder", type=Path, default=LIBRARIES, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    folder: Path = args.folder
    if args.verify:
        found = problems(folder, require=args.require)
        for line in found:
            print(line, file=sys.stderr)
        if found:
            return 1
        print(f"Verified the signatures in {folder.name}: {len(signed_files(folder))} files.")
        return 0
    secret = os.environ.get(ENV_KEY, "").strip()
    if not secret:
        print(f"{ENV_KEY} is not set; nothing was signed.", file=sys.stderr)
        return 1
    from quill.core.updater.feed_publish import load_seed

    count = sign_all(folder, load_seed(secret))
    found = problems(folder, require=True)
    for line in found:
        print(line, file=sys.stderr)
    if found:
        return 1
    print(f"Signed {count} files in {folder.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
