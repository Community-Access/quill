"""Which family apps the nightly Dev build (``dev-builds.yml``) makes.

Every app in :data:`quill.tools.release_feed.APPS` but those in
:data:`DEV_BUILD_EXCLUDED`. QUILL Scan is left out: it bundles its own Python
and the native PageScan wheel, which only ``quillscan-pagescan.yml`` produces,
and its build script refuses to run without it, so naming it would fail every
night. Its own ``quillscan-package.yml`` makes its unsigned test build instead.
"""

from __future__ import annotations

from quill.tools.release_feed import APPS

__all__ = ["DEV_BUILD_EXCLUDED", "dev_build_apps"]

#: Family apps on the signed feed that the nightly Dev build leaves out.
DEV_BUILD_EXCLUDED: frozenset[str] = frozenset({"quillscan"})


def dev_build_apps() -> list[str]:
    """Every family app but :data:`DEV_BUILD_EXCLUDED`, in catalogue order."""
    return [key for key in APPS if key not in DEV_BUILD_EXCLUDED]
