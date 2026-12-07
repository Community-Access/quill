"""Quillin host patterns cannot cover a whole TLD or a local address (#3291)."""

from __future__ import annotations

import pytest

from quill.core.quillins.host_patterns import host_pattern_ok


@pytest.mark.parametrize(
    "pattern", ["example.com", "*.example.com", "api.premium.example.com", "a-b.co.uk"]
)
def test_real_hosts_accepted(pattern: str) -> None:
    assert host_pattern_ok(pattern)


@pytest.mark.parametrize(
    "pattern",
    [
        "*.com",
        "com",
        "*",
        "127.0.0.1",
        "10.0.0.5",
        "localhost",
        "printer.local",
        "nas.home.arpa",
        "a..b",
        "-bad.com",
        "*.*.example.com",
    ],
)
def test_broad_or_local_patterns_refused(pattern: str) -> None:
    assert not host_pattern_ok(pattern)
