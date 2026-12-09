"""Shared fixtures for QuillVille's core: a signing key, catalogues, fake computers."""

from __future__ import annotations

import base64
from collections.abc import Callable
from pathlib import Path

import pytest
from quillville_fakes import FakeComputer, entry

from quill.core.quillville.catalog import AppEntry


@pytest.fixture
def signing_pair() -> tuple[str, str]:
    """A fresh (seed_b64, public_b64) Ed25519 pair -- never the family's real key."""
    from nacl import signing

    key = signing.SigningKey.generate()
    seed = base64.b64encode(bytes(key)).decode("ascii")
    public = base64.b64encode(bytes(key.verify_key)).decode("ascii")
    return seed, public


@pytest.fixture
def public_key(signing_pair: tuple[str, str]) -> Callable[[], str]:
    return lambda: signing_pair[1]


@pytest.fixture
def radio() -> AppEntry:
    return entry()


@pytest.fixture
def computer(tmp_path: Path) -> FakeComputer:
    return FakeComputer(quillville_dir=tmp_path / "apps" / "QuillVille")
