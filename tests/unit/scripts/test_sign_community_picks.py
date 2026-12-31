"""The Community Picks signature must be one a released Quill Radio can check.

The first version was signed with a key that was never put in GitHub, and checked
against ``quill-pub.key``, which is outside the ``quill`` package and so was in no
released build. Every part passed its own tests and the online list never worked
(#5352). So: sign, then verify with the app's own check, and hold the public key
inside the package that ships.
"""

from __future__ import annotations

import base64
import importlib.util
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("nacl", reason="PyNaCl is needed to sign or verify anything")

from nacl.signing import SigningKey  # noqa: E402

from quill.core import community_picks as picks  # noqa: E402
from quill.core.updater import feed  # noqa: E402

_ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = _ROOT / "scripts" / "sign_community_picks.py"
_KEY = SigningKey(bytes(range(1, 33)))
_SECRET = base64.b64encode(bytes(_KEY)).decode()


@pytest.fixture
def signer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The script, aimed at a temporary list, with a throwaway trusted key."""
    spec = importlib.util.spec_from_file_location("_sign_picks_under_test", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    target = tmp_path / "picks.json"
    target.write_bytes(json.dumps({"format": picks.FORMAT, "collections": []}).encode())
    monkeypatch.setattr(module, "TARGET", target)
    monkeypatch.setattr(module.problem, "__defaults__", (target,))
    monkeypatch.setattr(module.sign, "__defaults__", (target,))
    monkeypatch.setattr(feed, "trusted_feed_keys", lambda folder=None: [bytes(_KEY.verify_key)])
    return module


def test_the_app_accepts_what_the_script_signs(signer) -> None:
    sidecar = signer.sign(_SECRET)

    assert picks.PICKS_SIGNATURE_URL.rsplit("/", 1)[1] == sidecar.name
    assert picks.verify(signer.TARGET.read_bytes(), sidecar.read_bytes()) == (True, "")


def test_a_changed_list_is_refused(signer) -> None:
    sidecar = signer.sign(_SECRET)

    trusted, why = picks.verify(signer.TARGET.read_bytes() + b" ", sidecar.read_bytes())
    assert not trusted
    assert why


@pytest.mark.parametrize("signature", [b"", b"<html>404</html>", b"sig: ???", b"\xff\xfe"])
def test_something_that_is_not_a_signature_is_refused(signer, signature: bytes) -> None:
    assert picks.verify(signer.TARGET.read_bytes(), signature)[0] is False


@pytest.mark.parametrize(
    "secret", [base64.b64encode(bytes(range(32))).decode(), "AAAA", "not base64!"]
)
def test_a_wrong_key_writes_nothing(signer, secret: str) -> None:
    with pytest.raises(SystemExit) as stopped:
        signer.sign(secret)

    assert signer.ENV_KEY in str(stopped.value)
    assert secret not in str(stopped.value)
    assert not signer.TARGET.with_name("picks.json.sig").exists()


def test_no_key_signs_nothing_and_fails(signer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(signer.ENV_KEY, raising=False)

    assert signer.main([]) == 1
    assert signer.main(["--verify"]) == 1


def test_the_key_the_app_checks_with_ships_inside_the_package() -> None:
    package = Path(picks.__file__).resolve().parents[1]
    key = Path(feed.__file__).resolve().parents[1] / "feed-pub.key"

    assert key.is_file()
    assert key.is_relative_to(package)
    assert feed.trusted_feed_keys()


def test_a_published_signature_matches_the_published_list() -> None:
    published = _ROOT / "docs" / "site" / "picks" / "v1" / "picks.json"
    sidecar = published.with_name("picks.json.sig")
    if not sidecar.is_file():
        pytest.skip("the list has not been signed yet")

    assert picks.verify(published.read_bytes(), sidecar.read_bytes()) == (True, "")
