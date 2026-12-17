"""Signing, verification and the cache of the last verified catalogue."""

from __future__ import annotations

import base64
import json
from collections.abc import Callable
from pathlib import Path

import pytest
from quillville_fakes import app_row, catalogue_payload

from quill.core.quillville.catalog import CatalogueError
from quill.core.quillville.signature import (
    SIGNATURE_FIELD,
    CatalogueSignatureError,
    cache_path,
    canonical_bytes,
    load_cached_catalogue,
    save_cached_catalogue,
    sign_catalogue,
    verify_catalogue,
    verify_catalogue_text,
)


def _signed(seed: str, payload: dict[str, object] | None = None) -> dict[str, object]:
    body = payload or catalogue_payload(app_row("radio"))
    body[SIGNATURE_FIELD] = sign_catalogue(body, seed)
    return body


def test_canonical_bytes_ignore_the_signature_and_key_order() -> None:
    one = {"b": 1, "a": [1, 2], SIGNATURE_FIELD: "x"}
    two = {"a": [1, 2], "b": 1}
    assert canonical_bytes(one) == canonical_bytes(two) == b'{"a":[1,2],"b":1}'


def test_a_signed_catalogue_verifies(
    signing_pair: tuple[str, str], public_key: Callable[[], str]
) -> None:
    signed = _signed(signing_pair[0])
    assert verify_catalogue(signed, public_key=public_key)
    remote, raw = verify_catalogue_text(json.dumps(signed), public_key=public_key)
    assert remote.apps[0]["key"] == "radio"
    assert raw == signed


def test_an_unsigned_catalogue_is_refused(public_key: Callable[[], str]) -> None:
    payload = catalogue_payload()
    assert not verify_catalogue(payload, public_key=public_key)
    with pytest.raises(CatalogueSignatureError):
        verify_catalogue_text(json.dumps(payload), public_key=public_key)


def test_a_tampered_catalogue_is_refused(
    signing_pair: tuple[str, str], public_key: Callable[[], str]
) -> None:
    signed = _signed(signing_pair[0])
    apps = signed["apps"]
    assert isinstance(apps, list)
    apps[0]["launcher_exe"] = "Other.exe"
    with pytest.raises(CatalogueSignatureError):
        verify_catalogue_text(json.dumps(signed), public_key=public_key)


def test_a_catalogue_signed_by_another_key_is_refused(signing_pair: tuple[str, str]) -> None:
    from nacl import signing as nacl_signing

    stranger = base64.b64encode(bytes(nacl_signing.SigningKey.generate())).decode()
    signed = _signed(stranger, catalogue_payload())
    assert not verify_catalogue(signed, public_key=lambda: signing_pair[1])


@pytest.mark.parametrize("bad", ["not base64!", "", "   ", "AAAA"])
def test_garbage_signatures_are_refused(bad: str, public_key: Callable[[], str]) -> None:
    payload = catalogue_payload()
    payload[SIGNATURE_FIELD] = bad
    assert not verify_catalogue(payload, public_key=public_key)


def test_no_bundled_key_means_nothing_verifies(signing_pair: tuple[str, str]) -> None:
    assert not verify_catalogue(_signed(signing_pair[0]), public_key=lambda: "")


def test_a_signed_catalogue_with_an_unknown_schema_is_still_refused(
    signing_pair: tuple[str, str], public_key: Callable[[], str]
) -> None:
    signed = _signed(signing_pair[0], catalogue_payload(schema=2))
    with pytest.raises(CatalogueError, match="schema"):
        verify_catalogue_text(json.dumps(signed), public_key=public_key)


def test_malformed_json_is_refused(public_key: Callable[[], str]) -> None:
    with pytest.raises(CatalogueError):
        verify_catalogue_text("{not json", public_key=public_key)


def test_the_real_feed_key_does_not_accept_an_unsigned_or_foreign_catalogue(
    signing_pair: tuple[str, str],
) -> None:
    """With the bundled feed-pub.key, a test key's signature is a forgery."""
    assert not verify_catalogue(catalogue_payload())
    assert not verify_catalogue(_signed(signing_pair[0]))


def test_the_cache_round_trips_and_is_verified_again(
    tmp_path: Path, signing_pair: tuple[str, str], public_key: Callable[[], str]
) -> None:
    signed = _signed(signing_pair[0])
    assert save_cached_catalogue(tmp_path, signed)
    cached = load_cached_catalogue(tmp_path, public_key=public_key)
    assert cached is not None and cached.apps[0]["key"] == "radio"


def test_an_edited_cache_is_not_trusted(
    tmp_path: Path, signing_pair: tuple[str, str], public_key: Callable[[], str]
) -> None:
    signed = _signed(signing_pair[0])
    save_cached_catalogue(tmp_path, signed)
    raw = json.loads(cache_path(tmp_path).read_text(encoding="utf-8"))
    raw["apps"][0]["summary"] = "Edited on disk."
    cache_path(tmp_path).write_text(json.dumps(raw), encoding="utf-8")
    assert load_cached_catalogue(tmp_path, public_key=public_key) is None


def test_a_missing_cache_is_none(tmp_path: Path, public_key: Callable[[], str]) -> None:
    assert load_cached_catalogue(tmp_path, public_key=public_key) is None
