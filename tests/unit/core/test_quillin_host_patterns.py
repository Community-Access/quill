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


@pytest.mark.parametrize("pattern", ["*.co.uk", "*.com.au"])
def test_wildcard_over_multi_label_public_suffix_still_passes(pattern: str) -> None:
    """Known gap, deliberately accepted: ``*.co.uk`` passes the check (#3291).

    ``host_pattern_ok`` counts labels; it does not consult the public suffix
    list, so a wildcard over a two-label public suffix covers every host
    registered under it and is still accepted. Closing that would mean shipping
    and maintaining a public-suffix list. It is accepted for now because
    third-party Quillins are locked off (``quill.plugins.third_party_plugins_enabled``,
    the SEC-8 ``core.third_party_plugins`` flag), so only bundled Quillins,
    reviewed in this repository, are validated here.

    This test pins the current behaviour so the gap stays visible. If it starts
    failing because the check was tightened, that is the fix: flip the
    assertion and move these patterns to the refused list above.
    """
    assert host_pattern_ok(pattern)
