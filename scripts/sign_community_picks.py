"""Sign the published Community Picks catalogue with the family's feed key.

Quill Radio fetches ``docs/site/picks/v1/picks.json`` with ``picks.json.sig``
and uses the list only when :func:`quill.core.community_picks.verify` accepts
that signature under the update feeds' public key, ``quill/core/feed-pub.key``.
The catalogue adds stations and follows podcasts, so an unsigned one is refused.

The seed is ``QUILL_FEED_SIGNING_KEY``, given only to the owner-approved
``sign`` job of ``.github/workflows/picks-build.yml``. Without it this script
signs nothing and exits 1. It writes nothing the app would refuse. Ed25519 is
deterministic, so re-signing an unchanged file writes the same ``.sig``.

Usage::

    QUILL_FEED_SIGNING_KEY=<base64 seed> python scripts/sign_community_picks.py
    python scripts/sign_community_picks.py --verify   # check, sign nothing
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))

TARGET = _ROOT / "docs" / "site" / "picks" / "v1" / "picks.json"
ENV_KEY = "QUILL_FEED_SIGNING_KEY"


def problem(target: Path = TARGET) -> str:
    """Why the app would refuse *target*, or "" when it would accept it."""
    from quill.core.community_picks import verify

    sidecar = target.with_name(target.name + ".sig")
    if not sidecar.is_file():
        return "it is not signed"
    return verify(target.read_bytes(), sidecar.read_bytes())[1]


def sign(secret: str, target: Path = TARGET) -> Path:
    """Write the signature beside *target*, or exit having written nothing."""
    from quill.core.community_picks import verify
    from quill.core.updater.feed_publish import load_seed, sign_bytes

    try:
        seed = load_seed(secret)
    except ValueError as error:
        raise SystemExit(f"{ENV_KEY} is not a usable key: {error}") from None
    data = target.read_bytes()
    text = sign_bytes(data, seed).encode("ascii")
    trusted, why = verify(data, text)
    if not trusted:
        raise SystemExit(
            f"{ENV_KEY} does not match the public key Quill Radio carries "
            f"(quill/core/feed-pub.key); nothing was written ({why})."
        )
    sidecar = target.with_name(target.name + ".sig")
    sidecar.write_bytes(text)
    return sidecar


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="check the signature, sign nothing")
    args = parser.parse_args(argv)
    if not args.verify:
        secret = os.environ.get(ENV_KEY, "").strip()
        if not secret:
            print(f"{ENV_KEY} is not set; nothing was signed.", file=sys.stderr)
            return 1
        print(f"Signed {TARGET.name}: wrote {sign(secret).name}.")
    why = problem()
    if why:
        print(f"{TARGET.name} would be refused: {why}.", file=sys.stderr)
        return 1
    print(f"{TARGET.name}: the signature verifies.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
