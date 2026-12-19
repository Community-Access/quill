"""#4699 D107: a stored WordPress item reference only ever names that item.

The remote id becomes a path segment of a request that carries the
application password, so a stored ``../users/1`` or ``12?status=trash`` must
be refused before anything is sent -- and a valid id still goes through.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import publishing, publishing_clients
from quill.core.publishing_item_ids import is_wordpress_item_id

_PROFILE = SimpleNamespace(
    account_identifier="editor",
    site_url="https://blog.example.com",
    provider_id="wordpress",
)

_HOSTILE_IDS = [
    "../users/1",
    "12/../../users/me",
    "12?status=trash",
    "12#frag",
    "12%2F..%2Fusers",
    "-3",
    "0",
    "1e3",
    "１２",  # full-width digits pass str.isdigit()
    "12 13",
    "9" * 40,
    "",
]


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    calls: list[str] = []

    def fake_request(endpoint: str, **_kwargs: Any) -> object:
        calls.append(endpoint)
        return {"id": 12, "title": {"raw": "T"}, "content": {"raw": "<p>x</p>"}, "type": "post"}

    monkeypatch.setattr(publishing_clients, "_request_json", fake_request)
    return calls


@pytest.mark.parametrize("remote_id", _HOSTILE_IDS)
def test_load_refuses_a_reference_that_is_not_an_item_number(
    sent: list[str], remote_id: str
) -> None:
    client = publishing_clients.WordPressPublishingClient()
    ok, message, document = client.load_remote_item(
        _PROFILE, "secret", content_kind="post", remote_id=remote_id, timeout_seconds=1.0
    )
    assert (ok, document, sent) == (False, None, [])
    assert "nothing was opened or changed" in message


@pytest.mark.parametrize("remote_id", _HOSTILE_IDS)
def test_update_refuses_a_reference_that_is_not_an_item_number(
    sent: list[str], remote_id: str
) -> None:
    client = publishing_clients.WordPressPublishingClient()
    ok, _message, document = client.update_remote_item(
        _PROFILE,
        "secret",
        content_kind="post",
        remote_id=remote_id,
        title="T",
        body_html="<p>x</p>",
        timeout_seconds=1.0,
    )
    assert (ok, document, sent) == (False, None, [])


def test_a_valid_item_number_reaches_exactly_that_item(sent: list[str]) -> None:
    client = publishing_clients.WordPressPublishingClient()
    ok, _message, _document = client.load_remote_item(
        _PROFILE, "secret", content_kind="page", remote_id=" 12 ", timeout_seconds=1.0
    )
    assert ok
    assert len(sent) == 1
    assert sent[0].startswith("https://blog.example.com/wp-json/wp/v2/pages/12?")


@pytest.mark.parametrize("remote_id", _HOSTILE_IDS)
def test_only_a_positive_ascii_number_is_an_item_id(remote_id: str) -> None:
    assert not is_wordpress_item_id(remote_id)
    assert is_wordpress_item_id("12")


def test_connection_secret_file_name_stays_in_the_data_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    # Prior partial evidence (#3900): a hostile connection id maps to one
    # file inside the data folder, never a path elsewhere.
    monkeypatch.setattr(publishing, "app_data_dir", lambda: tmp_path)
    path = publishing._publishing_secret_path("../../evil\\name:1")
    assert path.parent == tmp_path
