"""The catalogue check and the one shared releases listing, with no network."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from quillville_fakes import app_row, catalogue_payload

from quill.core.quillville import fetch
from quill.core.quillville.builtin import builtin_catalogue
from quill.core.quillville.catalog import app_by_key
from quill.core.quillville.fetch import (
    COULD_NOT_CHECK,
    DEFAULT_CATALOG_URL,
    app_releases,
    catalogue_url,
    check_catalogue,
    find_release_for_version,
    index_releases,
    latest_release,
    load_catalogue,
    release_notes_since,
)
from quill.core.quillville.signature import SIGNATURE_FIELD, cache_path, sign_catalogue

_DIGEST = "a" * 64


def _asset(name: str, *, digest: bool = True) -> dict[str, Any]:
    url = f"https://github.com/Community-Access/quill/releases/download/x/{name}"
    asset: dict[str, Any] = {"name": name, "browser_download_url": url}
    if digest:
        asset["digest"] = f"sha256:{_DIGEST}"
    return asset


def _release(tag: str, *names: str, prerelease: bool = False, **extra: Any) -> dict[str, Any]:
    return {
        "tag_name": tag,
        "published_at": "2026-12-01T00:00:00Z",
        "body": f"Notes for {tag}",
        "prerelease": prerelease,
        "assets": [_asset(name) for name in names],
        **extra,
    }


PAYLOAD: list[object] = [
    _release(
        "quill-radio-v3.1.0",
        "Quill-Radio-Setup-Shared-3.1.0.exe",
        "Quill-Radio-Portable-3.1.0.zip",
        "Quill-Radio-Setup-Shared-3.1.0.exe.sig",
    ),
    _release(
        "quill-radio-v3.2.0-beta.1", "Quill-Radio-Setup-Shared-3.2.0-beta.1.exe", prerelease=True
    ),
    _release("v1.0.0", "Quill-for-All-Setup-1.0.0.exe", "Quill-Portable-1.0.0.zip"),
    _release(
        "quill-radio-v3.0.4", "Quill-Radio-Setup-Shared-3.0.4.exe", "Quill-Radio-Portable-3.0.4.zip"
    ),
    _release(
        "quill-lite-v1.1.2", "QuillLite-Setup-Shared-1.1.2.exe", "QuillLite-Lite-Setup-1.1.2.exe"
    ),
    _release("quill-weather-v9.0.0", "Quill-Weather-Setup-9.0.0.exe", draft=True),
    _release(
        "quillville-v1.0.0",
        "Quill-QuillVille-Setup-1.0.0.exe",
        "Quill-QuillVille-Portable-1.0.0.zip",
    ),
    "not a release",
]


def _apps() -> tuple[Any, ...]:
    return builtin_catalogue().apps


def _app(key: str) -> Any:
    app = app_by_key(builtin_catalogue(), key)
    assert app is not None
    return app


def test_every_app_resolves_from_one_shared_payload() -> None:
    index = index_releases(_apps(), PAYLOAD, portable=False)
    assert [r.version for r in index["radio"]] == ["3.2.0-beta.1", "3.1.0", "3.0.4"]
    assert [r.asset_name for r in index["quill"]] == ["Quill-for-All-Setup-1.0.0.exe"]
    assert [r.asset_name for r in index["quillville"]] == ["Quill-QuillVille-Setup-1.0.0.exe"]
    assert index["weather"] == ()  # a draft is never offered


def test_the_longest_prefix_owns_an_asset() -> None:
    """QUILL's "Quill" prefix must not claim Quill-Radio's or Quill-QuillVille's assets."""
    quill = app_releases(_app("quill"), _apps(), PAYLOAD, portable=True)
    assert [r.asset_name for r in quill] == ["Quill-Portable-1.0.0.zip"]


def test_the_edition_decides_installer_or_zip() -> None:
    installer = app_releases(_app("radio"), _apps(), PAYLOAD, portable=False)
    portable = app_releases(_app("radio"), _apps(), PAYLOAD, portable=True)
    assert all(r.kind == "installer" and r.asset_name.endswith(".exe") for r in installer)
    assert [r.asset_name for r in portable] == [
        "Quill-Radio-Portable-3.1.0.zip",
        "Quill-Radio-Portable-3.0.4.zip",
    ]


def test_retired_thin_installers_are_never_offered() -> None:
    lite = app_releases(_app("quilllite"), _apps(), PAYLOAD, portable=False)
    assert [r.asset_name for r in lite] == ["QuillLite-Setup-Shared-1.1.2.exe"]


def test_each_release_carries_its_digest_and_notes() -> None:
    newest = latest_release(app_releases(_app("radio"), _apps(), PAYLOAD, portable=False))
    assert newest is not None
    assert newest.version == "3.1.0"
    assert newest.digest == _DIGEST
    assert newest.notes == "Notes for quill-radio-v3.1.0"
    assert newest.url.startswith("https://")


def test_prereleases_only_on_request() -> None:
    releases = app_releases(_app("radio"), _apps(), PAYLOAD, portable=False)
    assert latest_release(releases, include_prereleases=True).version == "3.2.0-beta.1"  # type: ignore[union-attr]


def test_http_assets_are_ignored() -> None:
    payload = [
        {
            "tag_name": "quill-radio-v4.0.0",
            "assets": [
                {"name": "Quill-Radio-Setup-4.0.0.exe", "browser_download_url": "http://x/y.exe"}
            ],
        }
    ]
    assert app_releases(_app("radio"), _apps(), payload, portable=False) == ()


def test_a_payload_that_is_not_a_list_is_no_releases() -> None:
    assert app_releases(_app("radio"), _apps(), {"message": "rate limited"}, portable=False) == ()


def test_whats_new_lists_every_newer_release() -> None:
    releases = app_releases(_app("radio"), _apps(), PAYLOAD, portable=False)
    assert [r.version for r in release_notes_since(releases, "3.0.4")] == ["3.1.0"]
    assert [r.version for r in release_notes_since(releases, "3.1.0")] == []
    assert len(release_notes_since(releases, "")) == 2
    assert find_release_for_version(releases, "3.0.4") is not None


def test_releases_are_fetched_once_through_the_updater(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def fake(url: str, timeout: int) -> list[object]:
        calls.append(url)
        return PAYLOAD

    from quill.core import updates

    monkeypatch.setattr(updates, "_fetch_release_json", fake)
    payload = fetch.fetch_releases_payload()
    index_releases(_apps(), payload, portable=False)
    assert calls == [updates.resolve_releases_api_url()]


# -- the catalogue check ----------------------------------------------------------


def test_the_override_is_honoured_only_in_a_dev_build(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUILL_QUILLVILLE_CATALOG_URL", "https://example.test/c.json")
    monkeypatch.setenv("QUILL_DEV_BUILD", "0")
    assert catalogue_url() == DEFAULT_CATALOG_URL
    monkeypatch.setenv("QUILL_DEV_BUILD", "1")
    assert catalogue_url() == "https://example.test/c.json"


def test_fetch_refuses_an_untrusted_or_plain_address() -> None:
    with pytest.raises(ValueError):
        fetch.fetch_catalogue_bytes("http://community-access.github.io/x.json")
    with pytest.raises(ValueError):
        fetch.fetch_catalogue_bytes("https://evil.example/x.json")


def _signed_bytes(seed: str, payload: dict[str, Any]) -> bytes:
    payload[SIGNATURE_FIELD] = sign_catalogue(payload, seed)
    return json.dumps(payload).encode()


def test_a_good_catalogue_is_verified_and_cached(
    tmp_path: Path, signing_pair: tuple[str, str], public_key: Callable[[], str]
) -> None:
    data = _signed_bytes(signing_pair[0], catalogue_payload(app_row("newapp", order=99)))
    result = check_catalogue(tmp_path, getter=lambda _url: data, public_key=public_key)
    assert result.status == "ok"
    assert cache_path(tmp_path).is_file()
    merged = load_catalogue(tmp_path, public_key=public_key)
    assert "newapp" in merged.remote_only
    assert app_by_key(merged.catalogue, "radio") is not None  # the built-in rows stay


def test_an_unsigned_catalogue_is_refused_and_the_cache_kept(
    tmp_path: Path, signing_pair: tuple[str, str], public_key: Callable[[], str]
) -> None:
    good = _signed_bytes(signing_pair[0], catalogue_payload(app_row("newapp")))
    check_catalogue(tmp_path, getter=lambda _url: good, public_key=public_key)
    before = cache_path(tmp_path).read_bytes()
    bad = json.dumps(catalogue_payload(app_row("evil"))).encode()
    result = check_catalogue(tmp_path, getter=lambda _url: bad, public_key=public_key)
    assert result.status == "invalid"
    assert result.message == COULD_NOT_CHECK
    assert cache_path(tmp_path).read_bytes() == before


def test_offline_is_said_plainly(tmp_path: Path, public_key: Callable[[], str]) -> None:
    def offline(_url: str) -> bytes:
        raise OSError("no route to host")

    result = check_catalogue(tmp_path, getter=offline, public_key=public_key)
    assert result.status == "offline"
    assert "Could not reach" in result.message
    merged = load_catalogue(tmp_path, public_key=public_key)
    assert merged.catalogue == builtin_catalogue()


def test_the_committed_unsigned_catalogue_falls_back_to_the_builtin(tmp_path: Path) -> None:
    """Published unsigned, the file is refused, and the built-in list still covers everything."""
    published = Path(__file__).resolve().parents[4] / "docs/site/updates/quillville-catalog-v1.json"
    data = published.read_bytes()
    result = check_catalogue(tmp_path, getter=lambda _url: data)
    raw = json.loads(data)
    if raw.get(SIGNATURE_FIELD):
        assert result.status == "ok"
    else:
        assert result.status == "invalid"
        assert load_catalogue(tmp_path).catalogue == builtin_catalogue()
