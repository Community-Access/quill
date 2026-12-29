"""The community-library signer writes what Inkwell's verifier accepts.

``scripts/sign_community_libraries.py`` runs only in the protected
release-feeds job, so the only place its output meets Inkwell's
``fetch_signed`` before a person subscribes is here: sign with a throwaway key,
then verify with the app's own ``verify_feed_bytes`` under that key.
"""

from __future__ import annotations

import base64
import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

pytest.importorskip("nacl", reason="PyNaCl is needed to sign or verify anything")

from nacl.signing import SigningKey  # noqa: E402

_ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = _ROOT / "scripts" / "sign_community_libraries.py"
_FOLDER = _ROOT / "docs" / "site" / "libraries"
_SEED = bytes(range(1, 33))
_PUBLIC = bytes(SigningKey(_SEED).verify_key)


def _module():
    spec = importlib.util.spec_from_file_location("_sign_libraries_under_test", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    target = tmp_path / "libraries"
    target.mkdir()
    for name in ("index.json", "typography.inkwell-library.json", "emoji.inkwell-library.json"):
        shutil.copyfile(_FOLDER / name, target / name)
    return target


@pytest.fixture
def trust_test_key(monkeypatch) -> None:
    from quill.core.updater import feed

    monkeypatch.setattr(feed, "trusted_feed_keys", lambda folder=None: [_PUBLIC])


def test_signs_every_file_in_the_format_fetch_signed_accepts(
    folder: Path, trust_test_key, monkeypatch
) -> None:
    from quill.core.expansion.libraries.web import fetch_signed

    module = _module()
    monkeypatch.setenv(module.ENV_KEY, base64.b64encode(_SEED).decode("ascii"))
    assert module.main(["--folder", str(folder)]) == 0
    files = sorted(folder.glob("*.json"))
    assert sorted(folder.glob("*.sig")) == [f.with_name(f.name + ".sig") for f in files]
    for path in files:
        served = {"https://x.test/f": path.read_bytes()}
        served["https://x.test/f.sig"] = (folder / (path.name + ".sig")).read_bytes()
        assert fetch_signed("https://x.test/f", served.__getitem__) == path.read_bytes()
    assert module.main(["--folder", str(folder), "--verify", "--require"]) == 0
    first = {p.name: p.read_bytes() for p in folder.glob("*.sig")}
    assert module.main(["--folder", str(folder)]) == 0
    assert {p.name: p.read_bytes() for p in folder.glob("*.sig")} == first, "not deterministic"


def test_without_the_secret_nothing_is_signed(folder: Path, monkeypatch) -> None:
    module = _module()
    monkeypatch.delenv(module.ENV_KEY, raising=False)
    assert module.main(["--folder", str(folder)]) == 1
    assert list(folder.glob("*.sig")) == []


def test_a_key_the_app_does_not_trust_writes_nothing(folder: Path, monkeypatch) -> None:
    from quill.core.updater import feed

    other = bytes(SigningKey(bytes(32)).verify_key)
    monkeypatch.setattr(feed, "trusted_feed_keys", lambda folder=None: [other])
    module = _module()
    monkeypatch.setenv(module.ENV_KEY, base64.b64encode(_SEED).decode("ascii"))
    with pytest.raises(SystemExit):
        module.main(["--folder", str(folder)])
    assert list(folder.glob("*.sig")) == []


def test_verify_tells_missing_from_wrong(folder: Path, trust_test_key, monkeypatch) -> None:
    module = _module()
    # Nothing signed yet: fine for --verify, not for --verify --require.
    assert module.main(["--folder", str(folder), "--verify"]) == 0
    assert module.main(["--folder", str(folder), "--verify", "--require"]) == 1
    monkeypatch.setenv(module.ENV_KEY, base64.b64encode(_SEED).decode("ascii"))
    assert module.main(["--folder", str(folder)]) == 0
    # A changed file under its old signature fails either way.
    index = folder / "index.json"
    index.write_bytes(index.read_bytes().replace(b"1.0.0", b"1.0.1", 1))
    assert module.problems(folder, require=False) == ["index.json: the signature does not verify"]
    # So does a signature left behind by a removed library.
    index.with_name("index.json.sig").write_bytes(b"")
    (folder / "emoji.inkwell-library.json").unlink()
    found = module.problems(folder, require=False)
    assert "emoji.inkwell-library.json.sig: a signature for a file that is not there" in found


def test_the_published_folder_signatures_verify_when_present() -> None:
    # The real signatures are made by the release-feeds workflow; any committed
    # one must verify under the bundled public key.
    module = _module()
    stale = [p for p in module.problems(_FOLDER, require=False) if "does not verify" in p]
    assert stale == []
