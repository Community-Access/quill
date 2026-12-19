"""Protected state and extension host (#4715): one regression test per item.

Each test names its item (E1-n / E2-n). Nothing here touches the network, a
real credential store or a child process.
"""

from __future__ import annotations

import json

# -- E1-9: webhook Edit keeps the secret it did not change (#3182) -------------------


def _hook_ident() -> dict[str, str]:
    raw = {
        "id": 7,
        "active": True,
        "events": ["push"],
        "config": {"url": "https://old.example/h", "content_type": "json", "secret": "********"},
    }
    return {"repo": "o/r", "id": "7", "raw_json": json.dumps(raw)}


def test_e1_9_toggling_active_sends_no_config_so_the_secret_survives():
    from quill.core.github.sheets_misc import _compose_hook

    requests = _compose_hook(_hook_ident(), {"active": False})
    assert requests == [("PATCH", "/repos/o/r/hooks/7", {"active": False})]


def test_e1_9_changing_the_address_patches_only_that_field_of_the_config():
    from quill.core.github.sheets_misc import _compose_hook

    requests = _compose_hook(_hook_ident(), {"address": "https://new.example/h"})
    assert requests == [("PATCH", "/repos/o/r/hooks/7/config", {"url": "https://new.example/h"})]
    for _method, _route, body in requests:
        assert "secret" not in json.dumps(body)


# -- E2-18: Quillin fetch connects only to the address it vetted (#2708) -------------


def test_e2_18_fetch_connects_to_the_vetted_address_not_a_rebound_one(monkeypatch):
    import urllib.request

    import pytest

    from quill.core.quillins import fetch_guard

    answers = iter([["93.184.216.34"], ["127.0.0.1"], ["127.0.0.1"]])
    monkeypatch.setattr(fetch_guard, "_resolve_addresses", lambda host: next(answers))
    dialled: list[tuple[str, int]] = []

    def connect(address, timeout=None, *args, **kwargs):
        dialled.append(address)
        raise OSError("test: nothing leaves the machine")

    monkeypatch.setattr(fetch_guard.socket, "create_connection", connect)
    opener = urllib.request.build_opener(
        *fetch_guard.pinned_handlers("https://rebind.example/x", None)
    )
    with pytest.raises(OSError):
        opener.open("https://rebind.example/x", timeout=1)
    assert dialled == [("93.184.216.34", 443)]


def test_e2_18_a_name_resolving_to_a_private_address_is_refused_before_any_connect(
    monkeypatch,
):
    import pytest

    from quill.core.quillins import fetch_guard

    monkeypatch.setattr(fetch_guard, "_resolve_addresses", lambda host: ["10.0.0.5"])
    with pytest.raises(fetch_guard.FetchRefused, match="blocked address"):
        fetch_guard.pinned_handlers("https://inside.example/", None)
    monkeypatch.setattr(fetch_guard, "_resolve_addresses", lambda host: [])
    with pytest.raises(fetch_guard.FetchRefused, match="could not be resolved"):
        fetch_guard.pinned_handlers("https://nowhere.example/", None)
