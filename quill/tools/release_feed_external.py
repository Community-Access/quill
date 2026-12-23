"""The signed feed tools' reading of an app released from a repository of its own.

Split from :mod:`quill.tools.release_feed`, which re-exports these: its release
carries a ``SHA256SUMS.txt``, its files are named by its ``asset_pattern``, and
its changelog is the rendered copy QUILL hosts.
"""

from __future__ import annotations

import re


def checksum_digests(text: str) -> dict[str, str]:
    """``{file name: sha256}`` from a ``SHA256SUMS.txt`` (``<hex>  <name>`` lines,
    the ``*`` binary marker allowed). Lines that are not a digest are skipped."""
    found: dict[str, str] = {}
    for line in text.splitlines():
        match = re.fullmatch(r"\s*([0-9A-Fa-f]{64})\s+\*?(.+?)\s*", line)
        if match is not None:
            found[match.group(2).strip()] = match.group(1).lower()
    return found


def external_asset_names(app_key: str, version: str) -> dict[str, str]:
    """``{kind: file name}`` an external app's release of *version* carries."""
    from quill.core.release_catalog import EXTERNAL_ASSET_KINDS, EXTERNAL_BY_KEY

    product = EXTERNAL_BY_KEY[app_key]
    return {kind: product.asset_name(version, kind) for kind in EXTERNAL_ASSET_KINDS}


def hosted_page_names_version(html: str, version: str) -> bool:
    """Whether a hosted page (rendered HTML) has a heading naming *version*: the
    reading QuillVille's What's New sign uses
    (:func:`quill.core.quillville.signs.page_names_version`)."""
    from quill.core.quillville.signs import page_names_version

    return page_names_version(html, version)
