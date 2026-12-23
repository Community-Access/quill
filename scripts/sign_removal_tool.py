"""The signed copy of the Emergency Removal Tool the family's site offers.

``tools/QuillRemovalTool.ps1`` is the source. The site serves an
Authenticode-signed copy of it at ``docs/site/tools/QuillRemovalTool.ps1``
(``https://www.quillforall.org/tools/QuillRemovalTool.ps1``), with its SHA-256
beside it in ``QuillRemovalTool.ps1.sha256``, for a person whose QuillVille is
broken or gone. QuillVille's own build ships the same signed copy
(``standalone/quillville/scripts/build_release.ps1``). There is no GitHub
release for it: a new release pushes older Radio and QUILL Lite copies' updates
off the first page of the listing they read
(``tests/unit/release/test_upgrade_paths.py``).

Two commands::

    python scripts/sign_removal_tool.py sign     # copy, sign, hash, update the docs
    python scripts/sign_removal_tool.py check    # the drift check (also a test)

``sign`` copies the source over the site copy, signs it through
``scripts/code_signing.py`` (Azure Trusted Signing; this is a deliberate
release step, so it fails closed: no ``QUILL_SIGN`` opt-in, and a failure is an
error), writes the ``.sha256`` file, and puts the new digest everywhere the
documents quote the old one (:data:`QUOTING_DOCS`).

``check`` fails when the site copy is stale or broken: its content without the
signature block differs from the source (line endings aside), it carries no
signature block, the ``.sha256`` file does not match it, or a document quoting
the digest quotes another one. ``tests/unit/scripts/test_removal_tool_site_copy.py``
runs it, so an edit to the tool cannot ship with yesterday's signed copy.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "QuillRemovalTool.ps1"
SITE_COPY = ROOT / "docs" / "site" / "tools" / "QuillRemovalTool.ps1"
SITE_HASH = SITE_COPY.with_name(SITE_COPY.name + ".sha256")
#: The documents that quote the site copy's SHA-256, kept in step by ``sign``.
QUOTING_DOCS: tuple[Path, ...] = (
    ROOT / "docs" / "emergency-removal.md",
    ROOT / "docs" / "site" / "faq.html",
)

_SIG_BEGIN = b"# SIG # Begin signature block"
_SIG_END = b"# SIG # End signature block"
_HEX64 = re.compile(r"\b[0-9a-f]{64}\b")


def unsigned_body(data: bytes) -> bytes | None:
    """*data* without its PowerShell signature block; None when it has none."""
    start = data.rfind(_SIG_BEGIN)
    if start < 0 or data.find(_SIG_END, start) < 0:
        return None
    body = data[:start]
    # signtool separates the block from the script with one CRLF.
    if body.endswith(b"\r\n"):
        body = body[:-2]
    elif body.endswith(b"\n"):
        body = body[:-1]
    return body


def _normalised(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hash_line(digest: str) -> str:
    """The ``.sha256`` file's one line, as ``sha256sum`` writes it."""
    return f"{digest}  {SITE_COPY.name}\n"


def problems(
    *,
    source: Path = SOURCE,
    site_copy: Path = SITE_COPY,
    site_hash: Path = SITE_HASH,
    docs: tuple[Path, ...] = QUOTING_DOCS,
) -> list[str]:
    """Everything wrong with the site copy; [] when it is current."""
    if not site_copy.is_file():
        return [f"{site_copy} is missing: run python scripts/sign_removal_tool.py sign"]
    data = site_copy.read_bytes()
    body = unsigned_body(data)
    found: list[str] = []
    if body is None:
        found.append(f"{site_copy} carries no signature block: it was never signed")
    elif _normalised(body) != _normalised(source.read_bytes()):
        found.append(
            f"{site_copy} is stale: its content differs from {source}. "
            "Run python scripts/sign_removal_tool.py sign"
        )
    digest = hashlib.sha256(data).hexdigest()
    if not site_hash.is_file():
        found.append(f"{site_hash} is missing")
    elif site_hash.read_text(encoding="ascii").split()[:1] != [digest]:
        found.append(f"{site_hash} does not match {site_copy.name} (it should say {digest})")
    for doc in docs:
        quoted = set(_HEX64.findall(doc.read_text(encoding="utf-8")))
        if digest not in quoted:
            found.append(f"{doc} does not quote the site copy's SHA-256 {digest}")
    return found


def _update_docs(old: str, new: str, docs: tuple[Path, ...]) -> None:
    for doc in docs:
        raw = doc.read_bytes()
        if old and old.encode() in raw:
            doc.write_bytes(raw.replace(old.encode(), new.encode()))
        elif new.encode() not in raw:
            print(f"[removal tool] {doc} quotes no digest yet: add {new} by hand")


def sign(*, require: bool = True) -> str:
    """Copy, sign and hash the site copy, and update the documents. Returns the digest."""
    sys.path.insert(0, str(ROOT))
    from scripts import code_signing

    old = SITE_HASH.read_text(encoding="ascii").split()[0] if SITE_HASH.is_file() else ""
    SITE_COPY.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE, SITE_COPY)
    signed = code_signing.sign_paths([SITE_COPY], label="removal tool (site)", require=require)
    if not signed:
        raise SystemExit(f"{SITE_COPY} was not signed.")
    digest = sha256_of(SITE_COPY)
    SITE_HASH.write_bytes(hash_line(digest).encode("ascii"))
    _update_docs(old, digest, QUOTING_DOCS)
    print(f"[removal tool] signed {SITE_COPY.relative_to(ROOT)}, SHA-256 {digest}")
    return digest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python scripts/sign_removal_tool.py")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("sign", help="Copy tools/QuillRemovalTool.ps1 to the site and sign it.")
    sub.add_parser("check", help="Fail when the signed site copy is stale.")
    args = parser.parse_args(argv)
    if args.command == "sign":
        sign()
        return 0
    found = problems()
    for line in found:
        print(f"[removal tool] {line}")
    if not found:
        print("[removal tool] the signed site copy is current.")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
