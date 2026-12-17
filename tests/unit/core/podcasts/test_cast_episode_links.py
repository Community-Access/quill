from pathlib import Path
from subprocess import run
from sys import executable

import pytest

from quill.apps.cast_episode_handover import ACTION, SLOT, forward, last_valid_link
from quill.core.ipc import (
    OpenRequest,
    drain_open_requests,
    release_primary_instance,
    try_claim_primary_instance,
)
from quill.core.podcasts.cast_episode_links import SWITCH, launch_link, make_link, parse_link

LINK = "quillcast://episode/v1/apple/gb/52/1001"


def test_the_exact_versioned_link_round_trips():
    assert make_link("gb", "52", "1001") == LINK
    identity = parse_link(LINK)
    assert identity is not None
    assert identity.apple_url() == "https://podcasts.apple.com/gb/podcast/id52?i=1001"
    assert launch_link([SWITCH, LINK]) == (True, LINK)
    assert launch_link([LINK]) == (True, LINK)
    assert launch_link(["my-subscriptions.opml"]) == (False, "")
    assert launch_link([SWITCH, LINK, "my-subscriptions.opml"]) == (True, "")


@pytest.mark.parametrize(
    "link",
    [
        LINK + "?url=file:///C:/foo",
        LINK + "#clip",
        LINK + "\n",
        LINK + '" --safe-mode',
        LINK.replace("/v1/", "/v2/"),
        LINK.replace("/gb/", "/g%62/"),
        LINK.replace("/52/", "/../"),
        LINK.replace("/52/", "/０/"),
        LINK.replace("/52/", "/0/"),
        LINK.replace("/1001", "/" + "9" * 1000),
        LINK.replace("episode/", "user@episode/"),
    ],
)
def test_malformed_invocations_are_never_forwarded(link):
    assert parse_link(link) is None
    assert launch_link([SWITCH, link]) == (True, "")
    assert not forward(link)


def test_only_validated_requests_from_a_second_invocation_are_reviewed(monkeypatch, tmp_path):
    # The second process shares the test profile, but not Python globals.
    monkeypatch.setenv("QUILL_DEV_BUILD", "1")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path / "quill"))
    assert try_claim_primary_instance(slot=SLOT)
    try:
        run(
            [
                executable,
                "-c",
                "from quill.apps.cast_episode_handover import forward, SLOT; "
                "from quill.core.ipc import try_claim_primary_instance; "
                "import sys; assert not try_claim_primary_instance(slot=SLOT); "
                "sys.exit(0 if forward(sys.argv[1]) else 1)",
                LINK,
            ],
            check=True,
            timeout=10,
        )
        records = drain_open_requests(slot=SLOT)
        assert len(records) == 1
        assert last_valid_link(records) == LINK
        assert drain_open_requests(slot=SLOT) == []
    finally:
        release_primary_instance(slot=SLOT)
    assert not last_valid_link([OpenRequest(Path("C:/elsewhere"), action=ACTION)])
    assert not last_valid_link([OpenRequest(Path(LINK.encode().hex()), action="open")])
