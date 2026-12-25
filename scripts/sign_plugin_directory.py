"""Sign QUILL Player's plugin directory with the family's feed key.

The directory (``quill/data/player_plugins/directory.json``) carries its own
``signature_ed25519`` field, made over the same canonical JSON as the
QuillVille catalogue (:func:`quill.core.quillville.signature.canonical_bytes`)
with the same key: ``QUILL_FEED_SIGNING_KEY``, the base64 Ed25519 seed held as
a repository secret. Without it this script signs nothing and exits 1, so it
can never write a signature the shipped key will not verify.

Re-run it whenever the directory changes: a changed directory with an old
signature is refused by Player (``quill.core.media.plugin_host.directory``).

Usage::

    QUILL_FEED_SIGNING_KEY=<base64 seed> python scripts/sign_plugin_directory.py --require
    python scripts/sign_plugin_directory.py --verify   # check, sign nothing

``--require`` also sets ``BUNDLED_SIGNATURE_REQUIRED = True`` in
``quill/core/media/plugin_host/directory.py``, so a signed directory is one
Player insists on. The key lives only in the ``release-feed-signing``
environment; ``.github/workflows/release-feeds.yml``'s sign job runs this there.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))

TARGET = _ROOT / "quill" / "data" / "player_plugins" / "directory.json"
PIN = _ROOT / "quill" / "core" / "media" / "plugin_host" / "directory.py"
PIN_OFF = "BUNDLED_SIGNATURE_REQUIRED = False"
PIN_ON = "BUNDLED_SIGNATURE_REQUIRED = True"
ENV_KEY = "QUILL_FEED_SIGNING_KEY"


def main(argv: list[str] | None = None) -> int:
    from quill.core.media.plugin_host.directory import SIGNATURE_FIELD, verify_directory_text
    from quill.core.quillville.signature import sign_catalogue

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="check the signature only")
    parser.add_argument(
        "--require", action="store_true", help="also make Player insist on the signature"
    )
    args = parser.parse_args(argv)
    text = TARGET.read_text(encoding="utf-8")
    if args.verify:
        directory = verify_directory_text(text, bundled=False)
        print(f"Signed and verified: {len(directory.entries)} plugins.")
        return 0
    seed = os.environ.get(ENV_KEY, "").strip()
    if not seed:
        print(f"{ENV_KEY} is not set; nothing was signed.", file=sys.stderr)
        return 1
    payload = json.loads(text)
    payload.pop(SIGNATURE_FIELD, None)
    payload[SIGNATURE_FIELD] = sign_catalogue(payload, seed)
    TARGET.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    verify_directory_text(TARGET.read_text(encoding="utf-8"), bundled=False)
    print(f"Signed {TARGET.relative_to(_ROOT)}.")
    if args.require:
        raw = PIN.read_bytes()
        if PIN_OFF.encode() in raw:
            PIN.write_bytes(raw.replace(PIN_OFF.encode(), PIN_ON.encode(), 1))
            print("Player now requires the directory's signature.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
