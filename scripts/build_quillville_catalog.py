"""Write the published QuillVille catalogue from the release catalogue and the authored text.

``quillville-hub.md`` section 4.1: the app list every copy of QuillVille reads is
``docs/site/updates/quillville-catalog-v1.json``, published with the site at
``https://community-access.github.io/quill/updates/quillville-catalog-v1.json``.
It is built from exactly what the built-in catalogue is built from
(:func:`quill.core.quillville.builtin.builtin_catalogue_json`), so the two
agree, plus ``quill/core/quillville/news.json``.

Signing works as ``scripts/generate_update_feed.py`` does: when
``QUILL_FEED_SIGNING_KEY`` (the base64 seed whose public half is
``quill/core/feed-pub.key``) is set, the catalogue is signed and the signature
checked against the bundled public key before anything is written. Without
the key, a signature already in the file is kept when the content it signed has
not changed, and otherwise the file is written **unsigned** -- which every
copy of QuillVille refuses, falling back to its built-in list. That is safe,
and it is also not published: sign before the site deploys.

``generated_at`` changes only when the content does, so running this twice
writes the same bytes.

    python scripts/build_quillville_catalog.py            # write
    python scripts/build_quillville_catalog.py --check    # fail on drift
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quill.core.quillville.builtin import builtin_catalogue_json  # noqa: E402
from quill.core.quillville.signature import (  # noqa: E402
    SIGNATURE_FIELD,
    sign_catalogue,
    verify_catalogue,
)

DEFAULT_OUTPUT = ROOT / "docs" / "site" / "updates" / "quillville-catalog-v1.json"
_VOLATILE = ("generated_at", SIGNATURE_FIELD)


def _content(payload: dict[str, Any]) -> dict[str, Any]:
    """What drift is judged on: everything but the stamp and the signature."""
    return {key: value for key, value in payload.items() if key not in _VOLATILE}


def _read(path: Path) -> dict[str, Any] | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return raw if isinstance(raw, dict) else None


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build(existing: dict[str, Any] | None, *, signing_key: str = "") -> tuple[dict[str, Any], str]:
    """The payload to write, and a note on how it is signed."""
    fresh = builtin_catalogue_json()
    unchanged = existing is not None and _content(existing) == _content(fresh)
    stamp = str(existing.get("generated_at", "")) if unchanged and existing else ""
    payload = {**fresh, "generated_at": stamp or _now()}
    if signing_key:
        payload[SIGNATURE_FIELD] = sign_catalogue(payload, signing_key)
        if not verify_catalogue(payload):
            raise SystemExit(
                "QUILL_FEED_SIGNING_KEY does not match quill/core/feed-pub.key; nothing written."
            )
        return payload, "signed"
    if unchanged and existing is not None and verify_catalogue(existing):
        payload[SIGNATURE_FIELD] = existing[SIGNATURE_FIELD]
        return payload, "kept the existing signature"
    return payload, "UNSIGNED (set QUILL_FEED_SIGNING_KEY): every QuillVille will refuse it"


def _render(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 when the published file's content differs from the sources",
    )
    args = parser.parse_args(argv)
    output: Path = args.output
    existing = _read(output)
    if args.check:
        fresh = builtin_catalogue_json()
        if existing is None or _content(existing) != _content(fresh):
            print(
                f"{output} is out of date. Run: python scripts/build_quillville_catalog.py",
                file=sys.stderr,
            )
            return 1
        signed = "signed" if verify_catalogue(existing) else "unsigned"
        print(f"{output} is current ({signed}).")
        return 0
    payload, how = build(existing, signing_key=os.environ.get("QUILL_FEED_SIGNING_KEY", "").strip())
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(_render(payload))
    print(f"Wrote {output} ({len(payload['apps'])} apps, {len(payload['news'])} news; {how}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
