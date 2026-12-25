"""Give a test the features QUILL no longer ships (2026-12-25).

GitHub, WordPress and Forms are ``released=False``: a public build of QUILL --
which is what the test session is, since nothing sets ``QUILL_DEV_BUILD`` --
has none of them. The code is still in the tree for Quill GitHub and
QuillPress, and a test of QUILL's own adapters for it (Workbench Mode, the
WordPress rows of the menu bar) needs them on.

``QUILL_DEV_BUILD=1`` is the wrong tool for that: it also turns on the embedded
radio, podcasts and Book Library, and those bring menu rows no gate has ever
walked. :func:`unlock_pulled_out_features` opens exactly these four, by the one
sanctioned way past the release gate -- the set a redeemed unlock code fills.
"""

from __future__ import annotations

import pytest

PULLED_OUT_FEATURES: frozenset[str] = frozenset({
    "core.github_remote",
    "core.wordpress",
    "core.forms",
    "core.forms_payments",
})


GITHUB_ONLY: frozenset[str] = frozenset({"core.github_remote"})


def unlock_pulled_out_features(
    monkeypatch: pytest.MonkeyPatch, features: frozenset[str] = PULLED_OUT_FEATURES
) -> None:
    """Every ``FeatureManager.load()`` from here on has *features* unlocked.

    An unlocked feature is on whatever the profile says, so name only the ones
    the test is about: all four at once put more rows in File than it has
    letters for.
    """
    from quill.core.features import FeatureManager

    assert features <= PULLED_OUT_FEATURES
    monkeypatch.setattr(
        FeatureManager, "_load_unlocked_feature_ids", staticmethod(lambda: features)
    )
