"""Each app's own docs folder carries its "What's new" page, unchanged (2026-12-22).

The source is ``docs/release/whats-new/whats-new-<app>-<version>.md``, the text
the update window shows. Every standalone app keeps a byte-identical copy as
``standalone/<app>/docs/whats-new-<version>.md``, rendered with the rest of its
docs, so the folder an app ships has it too. ``scripts/sync_whats_new_copies.py``
writes the copies; this gate fails when one is missing, stale, unrendered or
left behind by a source that is gone.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = _ROOT / "scripts" / "sync_whats_new_copies.py"


def _load():
    spec = importlib.util.spec_from_file_location("sync_whats_new_copies", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_copy_matches_its_source() -> None:
    sync = _load()
    found = sync.problems()
    assert not found, "\n".join(found) + "\nRun: python scripts/sync_whats_new_copies.py"


def test_every_standalone_page_has_a_copy() -> None:
    sync = _load()
    copied = {source.name for source, _copy in sync.copies()}
    for source in sorted(sync.SOURCE_DIR.glob("whats-new-*.md")):
        app = source.name.split("-")[2]
        assert source.name in copied or app in sync.NO_COPY, source.name


def test_no_copy_lands_in_the_flattened_site_tree() -> None:
    # The Pages deploy flattens docs/**/*.html by bare basename; a copy under
    # docs/ would publish a second page of the source's name.
    sync = _load()
    for _source, copy in sync.copies():
        assert (_ROOT / "docs") not in copy.parents, copy
