"""The hosted-AI gateway override is dev-only and https-only (#4704 Row 18)."""

from __future__ import annotations

import pytest

from quill.core import paths
from quill.core.ai import gateway_session
from quill.core.ai.gateway_client import DEFAULT_BASE_URL


@pytest.mark.parametrize(
    ("dev", "override", "expected"),
    [
        (True, "https://staging.example.org/", "https://staging.example.org"),
        (True, "http://staging.example.org", DEFAULT_BASE_URL.rstrip("/")),
        (False, "https://elsewhere.example.org", DEFAULT_BASE_URL.rstrip("/")),
        (True, "", DEFAULT_BASE_URL.rstrip("/")),
    ],
)
def test_the_override_needs_a_dev_build_and_https(
    monkeypatch: pytest.MonkeyPatch, dev: bool, override: str, expected: str
) -> None:
    monkeypatch.setattr(paths, "_DEV_BUILD", dev)
    monkeypatch.setenv("QUILL_AI_GATEWAY_URL", override)
    assert gateway_session.base_url() == expected
