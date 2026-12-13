"""Which host patterns a Quillin manifest may name (#3291).

``net_allowed_hosts`` and a feed-auth provider's ``match_hosts`` are the only
things that bound what a net-capable or feed-auth Quillin can reach, and the
consent text shows them as written. A one-token wildcard such as ``*.com``
reads as one site and means the whole of a top-level domain, and a literal
address or ``localhost`` points the Quillin into the listener's own network.
So a pattern is a real hostname of at least two labels, with an optional
leading ``*.`` that must still leave two labels after it (``*.example.com``,
not ``*.com``); IP literals and local names are refused.

Split from :mod:`quill.core.quillins.validation` to keep that module within its
size budget (GATE-11). wx-free, strict-typed.
"""

from __future__ import annotations

import ipaddress
import re

__all__ = ["host_pattern_ok"]

_LABEL = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?$")
_LOCAL_NAMES = frozenset({"localhost", "local", "internal", "home.arpa"})
_LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".home.arpa")


def host_pattern_ok(pattern: str) -> bool:
    """True for ``host.tld`` or ``*.host.tld``; False for anything broader."""
    # Known gap, accepted on purpose (#3291): the rule counts labels and does
    # not know the public suffix list, so a wildcard over a multi-label public
    # suffix such as ``*.co.uk`` or ``*.com.au`` still passes, and covers every
    # host registered under it. Closing it needs a public-suffix list we would
    # have to ship and keep current. It is accepted while third-party Quillins
    # are locked off (quill.plugins.third_party_plugins_enabled, the SEC-8
    # ``core.third_party_plugins`` flag): until then only bundled Quillins,
    # reviewed in this repository, reach this check. Revisit before that flag
    # can be turned on. Pinned by test_quillin_host_patterns.py.
    host = pattern[2:] if pattern.startswith("*.") else pattern
    labels = host.split(".")
    if len(labels) < 2 or not all(_LABEL.match(label) for label in labels):
        return False
    lowered = host.lower()
    if lowered in _LOCAL_NAMES or lowered.endswith(_LOCAL_SUFFIXES):
        return False
    if all(label.isdigit() for label in labels):
        return False  # 127.0.0.1 and friends
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return True
    return False
